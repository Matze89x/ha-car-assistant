"""Charging sessions noticed from the readings: when a car starts charging the app opens a session (time, battery level, odometer); the power seen
and the level at the end are kept while it runs; when charging stops, the session is closed and a fuel-log entry is added. Without a wallbox that counts
the energy, the entry is unfinished (energy and price are missing - the energy is only estimated from the battery size, never stored as a fact). When
the wallbox says how much energy it gave (``charge_session_kwh``, or its counter ``charge_total_kwh``), that is a fact: the entry gets the exact kWh and,
with the home price, the cost - nothing to type. Only for cars with a battery."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta

from . import db, refuel_detect, summary
from .energy import electric_kind

MIN_MINUTES = 3  # shorter than this is a plug contact, not a session
MAX_MINUTES = 36 * 60  # longer than this: the "stopped" message never came - not a real session, nothing is kept
MIN_PCT = 2.0  # less than this is not worth an entry
MIN_KWH = 0.2  # a wallbox that counted less than this gave nothing worth an entry
SAMPLE_EVERY = 50  # seconds between two points of the power curve
KEEP_SAMPLES_DAYS = 14  # the curve of a finished charge is kept this long
MAX_SAMPLES = 1500  # points of one charge (a day of minutes)


def _num(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _now() -> datetime:
    return datetime.now(UTC)


def _moment(at) -> datetime:
    """The time a reading was MEASURED (``at``: an ISO text or a moment), else now - a value that arrives days late is dated by its measurement."""
    if isinstance(at, datetime):
        return at if at.tzinfo else at.replace(tzinfo=UTC)
    if isinstance(at, str) and at:
        try:
            return _parse(at)
        except ValueError:
            pass
    return _now()


def _parse(stamp: str) -> datetime:
    value = datetime.fromisoformat(stamp)
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _open(conn: sqlite3.Connection, vehicle_id: int):
    return conn.execute(
        "SELECT * FROM charge_sessions WHERE vehicle_id = ? AND ended IS NULL ORDER BY id DESC LIMIT 1", (vehicle_id,)
    ).fetchone()


def _level(conn: sqlite3.Connection, vehicle_id: int) -> float | None:
    return _live(conn, vehicle_id, "battery_pct")


def _live(conn: sqlite3.Connection, vehicle_id: int, key: str) -> float | None:
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
    return _num(row["value"]) if row else None


def _sample(conn: sqlite3.Connection, session, kw: float, at=None) -> None:
    """One point of the power curve of the running charge - about one a minute, however often the power is reported."""
    now = _moment(at)
    last = conn.execute("SELECT at FROM charge_samples WHERE session_id = ? ORDER BY at DESC LIMIT 1", (session["id"],)).fetchone()
    if last and (now - _parse(last["at"])).total_seconds() < SAMPLE_EVERY:
        return
    count = conn.execute("SELECT COUNT(*) FROM charge_samples WHERE session_id = ?", (session["id"],)).fetchone()[0]
    if count < MAX_SAMPLES:
        conn.execute(
            "INSERT OR IGNORE INTO charge_samples(session_id, at, kw) VALUES(?,?,?)", (session["id"], now.isoformat(timespec="seconds"), kw)
        )


def seen(conn: sqlite3.Connection, vehicle_id: int, key: str, before, after, at=None) -> bool:
    """A charging-related reading changed. True when a session was finished and an entry added (the person should be told)."""
    vehicle = conn.execute("SELECT fuel_type, fuel2_type, battery_kwh FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    kind = electric_kind(vehicle) if vehicle is not None else None
    if kind is None:  # a car that cannot be charged (a plug-in hybrid can: its electricity is the second energy)
        return False
    session = _open(conn, vehicle_id)
    if key == "charging":
        if str(after) == "yes" and session is None:
            conn.execute(
                "INSERT INTO charge_sessions(vehicle_id, started, start_pct, end_pct, odometer_km, counter_start) VALUES(?,?,?,?,?,?)",
                (
                    vehicle_id,
                    _moment(at).isoformat(timespec="seconds"),
                    _level(conn, vehicle_id),
                    _level(conn, vehicle_id),
                    summary.recent_odometer(conn, vehicle_id, _moment(at)),
                    _live(conn, vehicle_id, "charge_total_kwh"),
                ),
            )
            started = _open(conn, vehicle_id)
            kw = _live(conn, vehicle_id, "charge_power_kw")
            if started is not None and kw is not None and kw > 0:
                _sample(conn, started, kw, at)  # the first point of the curve (the power came in before the word "charging")
        elif str(after) == "no" and session is not None:
            return _close(conn, vehicle_id, session, vehicle["battery_kwh"], kind, at)
        return False
    if session is None:
        return False
    if key == "battery_pct" and _num(after) is not None:
        conn.execute("UPDATE charge_sessions SET end_pct = ? WHERE id = ?", (_num(after), session["id"]))
    elif key == "charge_power_kw":
        kw = _num(after)
        if kw is not None and kw > (session["max_kw"] or 0):
            conn.execute("UPDATE charge_sessions SET max_kw = ? WHERE id = ?", (kw, session["id"]))
        if kw is not None:
            _sample(conn, session, kw, at)
    elif key == "charge_session_kwh":
        kwh = _num(after)  # the most the wallbox said for this charge: some of them count from 0 again as soon as the car is unplugged
        if kwh is not None and kwh > (session["energy_kwh"] or 0):
            conn.execute("UPDATE charge_sessions SET energy_kwh = ? WHERE id = ?", (kwh, session["id"]))
    if key in ("charge_session_kwh", "battery_pct"):  # a power that stays the same is reported once: the energy and the level keep coming
        kw = _live(conn, vehicle_id, "charge_power_kw")
        if kw is not None and kw > 0:
            _sample(conn, session, kw, at)
    return False


def _close(conn: sqlite3.Connection, vehicle_id: int, session, battery_kwh, kind: str = "main", at=None) -> bool:
    ended = max(_moment(at), _parse(session["started"]))  # (the measured end; never before the start)
    end_pct = _level(conn, vehicle_id)
    if end_pct is None:
        end_pct = session["end_pct"]
    minutes = (ended - _parse(session["started"])).total_seconds() / 60
    start_pct = session["start_pct"]
    rise = (end_pct - start_pct) if end_pct is not None and start_pct is not None else None
    energy = session["energy_kwh"]  # what the wallbox counted - else the difference of its counter since the charge began
    total = _live(conn, vehicle_id, "charge_total_kwh")
    if not energy and total is not None and session["counter_start"] is not None and total >= session["counter_start"]:
        energy = round(total - session["counter_start"], 3)
    counted = bool(energy and energy >= MIN_KWH)
    conn.execute(
        "UPDATE charge_sessions SET ended = ?, end_pct = ?, energy_kwh = ? WHERE id = ?",
        (ended.isoformat(timespec="seconds"), end_pct, energy if counted else None, session["id"]),
    )
    conn.execute(
        "DELETE FROM charge_samples WHERE session_id IN (SELECT id FROM charge_sessions WHERE ended < ?)",
        ((ended - timedelta(days=KEEP_SAMPLES_DAYS)).isoformat(timespec="seconds"),),
    )
    if minutes < MIN_MINUTES or minutes > MAX_MINUTES or (not counted and (rise is None or rise < MIN_PCT)):
        conn.execute("DELETE FROM charge_sessions WHERE id = ?", (session["id"],))  # a plug contact: not worth keeping
        return False
    day = ended.astimezone().date().isoformat()
    km = session["odometer_km"]
    own_entry = conn.execute("SELECT 1 FROM fuel WHERE vehicle_id = ? AND date = ? AND auto_kind IS NOT NULL", (vehicle_id, day)).fetchone()
    for row in conn.execute(
        "SELECT odometer_km FROM fuel WHERE vehicle_id = ? AND date = ? AND COALESCE(fuel_kind, 'main') = ?", (vehicle_id, day, kind)
    ):
        if (km is None or row["odometer_km"] is None or abs(row["odometer_km"] - km) <= 5) and own_entry is None:
            return False  # the person logged this charge already
    price = home_price(conn, vehicle_id) if counted else None  # the wallbox knows the energy; the person's price at home makes it money
    cost = round(energy * price, 2) if counted and price else None
    cur = conn.execute(
        "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, auto_kind, auto_rise, auto_at, auto_open, fuel_kind) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            vehicle_id,
            day,
            session["odometer_km"],
            round(energy, 2) if counted else None,
            price if cost else None,
            cost,
            1 if end_pct is not None and end_pct >= 95 else 0,
            "charge",
            round(rise) if rise is not None else None,
            ended.astimezone().strftime(refuel_detect.STAMP),
            0 if cost else 1,  # with the energy and the price nothing is left to type
            kind,  # which of the car's energies this was: the electricity of a plug-in hybrid is its second one
        ),
    )
    conn.execute("UPDATE charge_sessions SET fuel_id = ? WHERE id = ?", (cur.lastrowid, session["id"]))
    waits = "an entry waits for its receipt" if not cost else "entered with the price at home"
    from . import connectors

    connectors.write_logs(conn, vehicle_id, None, [(connectors._now(), "info", "app", f"A charge was noticed: {waits}.")])
    return True


FAST_KW = 25  # a session whose strongest power was at least this is counted as fast charging (DC), the rest as slow (home, wallbox, AC)


def _rows(conn: sqlite3.Connection, vehicle_id: int, since: str | None, limit: int | None):
    sql = (
        "SELECT s.*, f.amount AS bill_kwh, f.price_total AS bill_cost FROM charge_sessions s LEFT JOIN fuel f ON f.id = s.fuel_id "
        "WHERE s.vehicle_id = ? AND s.ended IS NOT NULL"
        + (" AND s.started >= ?" if since else "")
        + " ORDER BY s.id DESC"
        + (" LIMIT ?" if limit else "")
    )
    args = [vehicle_id, *([since] if since else []), *([limit] if limit else [])]
    return conn.execute(sql, args).fetchall()


def home_price(conn: sqlite3.Connection, vehicle_id: int) -> float | None:
    """The person's price per kWh at home (Settings of the charging page): used to estimate the cost of slow charging without a bill."""
    raw = db.get_setting(conn, f"charge.home_price.{vehicle_id}", "") or ""
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if 0 < value <= 10 else None


def set_home_price(conn: sqlite3.Connection, vehicle_id: int, value: float | None) -> None:
    db.set_setting(conn, f"charge.home_price.{vehicle_id}", None if value is None else f"{value:g}")


def _one(r, battery_kwh, price=None) -> dict:
    start = _parse(r["started"]).astimezone()
    end = _parse(r["ended"]).astimezone()
    rise = (r["end_pct"] - r["start_pct"]) if r["end_pct"] is not None and r["start_pct"] is not None else None
    gained = battery_kwh * rise / 100 if battery_kwh and rise else None  # what reached the battery (an estimate)
    bill = r["bill_kwh"] or r["energy_kwh"]  # what the bill says (the person's entry), when completed - or what the wallbox counted
    cost = r["bill_cost"]
    fast = bool(r["max_kw"] and r["max_kw"] >= FAST_KW)
    est_cost = (
        round(gained * price, 2) if price and gained and not bill and not fast else None
    )  # slow charging without a bill: at the home price
    loss = (1 - gained / bill) * 100 if gained and bill and bill >= gained * 0.8 else None  # the share that did not reach the battery
    if loss is not None and loss < 0:
        loss = None  # more reached the battery than the bill says: the battery size is only an estimate, no loss to show
    return {
        "id": r["id"],
        "date": start.date().isoformat(),
        "from": start.strftime("%H:%M"),
        "to": end.strftime("%H:%M"),
        "minutes": round((end - start).total_seconds() / 60),
        "start_pct": round(r["start_pct"]) if r["start_pct"] is not None else None,
        "end_pct": round(r["end_pct"]) if r["end_pct"] is not None else None,
        "max_kw": round(r["max_kw"]) if r["max_kw"] else None,
        "fast": fast,
        "kwh": round(bill, 1) if bill else (round(gained, 1) if gained else None),
        "kwh_billed": bool(bill),
        "gained_kwh": gained,
        "cost": cost if cost else est_cost,
        "cost_estimated": bool(not cost and est_cost),
        "per_kwh": (cost / bill) if cost and bill else None,
        "loss_pct": loss,
        "fuel_id": r["fuel_id"],
    }


def sessions(conn: sqlite3.Connection, vehicle_id: int, limit: int = 10) -> list[dict]:
    """The last finished sessions for the page: when, how long, levels, strongest power, energy (from the bill when completed, else an estimate from the
    battery size), cost, price per kWh and the share lost on the way."""
    battery = conn.execute("SELECT battery_kwh FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    kwh = battery["battery_kwh"] if battery and battery["battery_kwh"] else None
    price = home_price(conn, vehicle_id)
    return [_one(r, kwh, price) for r in _rows(conn, vehicle_id, None, limit)]


def by_entry(conn: sqlite3.Connection, vehicle_id: int, fuel_ids: list[int]) -> dict[int, dict]:
    """The session behind each entry of the log that it was booked from (``{entry id: session}``): when, how long, the levels and the strongest power. One
    list of charges: the entry says what it cost, the session what the car saw."""
    ids = [i for i in fuel_ids if i is not None]
    if not ids:
        return {}
    battery = conn.execute("SELECT battery_kwh FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    kwh = battery["battery_kwh"] if battery and battery["battery_kwh"] else None
    price = home_price(conn, vehicle_id)
    rows = conn.execute(
        "SELECT s.*, f.amount AS bill_kwh, f.price_total AS bill_cost FROM charge_sessions s LEFT JOIN fuel f ON f.id = s.fuel_id "
        f"WHERE s.vehicle_id = ? AND s.ended IS NOT NULL AND s.fuel_id IN ({','.join('?' * len(ids))})",
        [vehicle_id, *ids],
    ).fetchall()
    return {r["fuel_id"]: _one(r, kwh, price) for r in rows}


def stats(conn: sqlite3.Connection, vehicle_id: int, days: int | None = None) -> dict | None:
    """What the sessions add up to - all of them, or those of the last ``days`` days: count, energy, cost, average price per kWh, average strongest power,
    fast / slow split and the average loss. None without a session."""
    from datetime import timedelta

    battery = conn.execute("SELECT battery_kwh FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    kwh = battery["battery_kwh"] if battery and battery["battery_kwh"] else None
    since = (_now() - timedelta(days=days)).isoformat(timespec="seconds") if days else None
    price = home_price(conn, vehicle_id)
    items = [_one(r, kwh, price) for r in _rows(conn, vehicle_id, since, None)]
    if not items:
        return None
    billed = [s for s in items if s["kwh_billed"]]
    priced = [s for s in items if s["cost"] and s["kwh_billed"]]
    estimated = [s for s in items if s["cost_estimated"]]
    powers = [s["max_kw"] for s in items if s["max_kw"]]
    losses = [s["loss_pct"] for s in items if s["loss_pct"] is not None]
    energy = sum(s["kwh"] for s in items if s["kwh"])
    billed_cost = sum(s["cost"] for s in priced)
    cost = billed_cost + sum(s["cost"] for s in estimated)
    return {
        "days": days,
        "n": len(items),
        "kwh": energy,
        "kwh_estimated": len(billed) < len(items),  # some energy is an estimate: the bills are not all in yet
        "cost": cost if (priced or estimated) else None,
        "cost_estimated": bool(estimated),  # some of the cost is the home price times the energy that reached the battery
        "per_kwh": billed_cost / sum(s["kwh"] for s in priced) if priced and sum(s["kwh"] for s in priced) else None,  # of the bills only
        "avg_kw": sum(powers) / len(powers) if powers else None,
        "fast": sum(1 for s in items if s["fast"]),
        "slow": sum(1 for s in items if not s["fast"]),
        "loss_pct": sum(losses) / len(losses) if losses else None,
        "minutes": sum(s["minutes"] for s in items),
    }
