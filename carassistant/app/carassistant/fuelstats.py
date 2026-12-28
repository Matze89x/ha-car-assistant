"""Fuel statistics. The odometer is the key; nothing is ever estimated.

Consumption is computed from *full-tank intervals*: from one full fill-up to the next, all amounts in between (including
partial fills) are added up and divided by the distance. Intervals with a missing amount or odometer are skipped.
"""

from __future__ import annotations

import calendar
import sqlite3
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import rights


@dataclass
class Interval:
    end_date: str
    km: int
    amount: float
    cost: float | None  # None unless every fill in the interval has a price

    @property
    def per_100(self) -> float:
        return self.amount / self.km * 100

    @property
    def cost_per_100(self) -> float | None:
        return None if self.cost is None else self.cost / self.km * 100


def _off(conn: sqlite3.Connection, vehicle_id: int) -> set[str]:
    """The sources of money and readings that are not there for the person who looks (rights.py): their names are those of the functions. None away from
    a request."""
    return rights.hidden_modules(conn, vehicle_id)


def intervals(conn: sqlite3.Connection, vehicle_id: int, kind: str = "main") -> list[Interval]:
    """The full-tank intervals of ONE fuel (a bi-fuel car has two: ``main`` and ``second``; the fill-ups of the other fuel are not part of it)."""
    if "fuel" in _off(conn, vehicle_id):
        return []
    rows = conn.execute(
        "SELECT * FROM fuel WHERE vehicle_id = ? AND odometer_km IS NOT NULL AND COALESCE(fuel_kind, 'main') = ?"
        " ORDER BY odometer_km ASC, date ASC, id ASC",
        (vehicle_id, kind),
    ).fetchall()
    result: list[Interval] = []
    prev_full = None
    amount_sum = 0.0
    cost_sum = 0.0
    amount_ok = cost_ok = True
    for row in rows:
        if prev_full is not None:
            if row["amount"] is None:
                amount_ok = False
            else:
                amount_sum += row["amount"]
            if row["price_total"] is None:
                cost_ok = False
            else:
                cost_sum += row["price_total"]
        if row["full_tank"]:
            if prev_full is not None and amount_ok and amount_sum > 0:
                km = row["odometer_km"] - prev_full["odometer_km"]
                if km > 0:
                    result.append(Interval(row["date"], km, amount_sum, cost_sum if cost_ok else None))
            prev_full, amount_sum, cost_sum, amount_ok, cost_ok = row, 0.0, 0.0, True, True
    return result


@dataclass
class Month:
    month: str
    km: int = 0
    amount: float = 0.0
    cost: float = 0.0
    cost_km: int = 0
    spent: float = 0.0  # actual money spent on fuel that month (all fills with a price)
    intervals: list[Interval] = field(default_factory=list)

    @property
    def per_100(self) -> float | None:
        return self.amount / self.km * 100 if self.km else None

    @property
    def cost_per_100(self) -> float | None:
        return self.cost / self.cost_km * 100 if self.cost_km else None


def monthly(conn: sqlite3.Connection, vehicle_id: int) -> list[Month]:
    months: dict[str, Month] = {}
    for iv in intervals(conn, vehicle_id):
        m = months.setdefault(iv.end_date[:7], Month(iv.end_date[:7]))
        m.km += iv.km
        m.amount += iv.amount
        m.intervals.append(iv)
        if iv.cost is not None:
            m.cost += iv.cost
            m.cost_km += iv.km
    for row in conn.execute(
        "SELECT substr(date, 1, 7) AS m, SUM(price_total) AS s FROM fuel WHERE vehicle_id = ? AND price_total IS NOT NULL GROUP BY m",
        (None if "fuel" in _off(conn, vehicle_id) else vehicle_id,),
    ):
        months.setdefault(row["m"], Month(row["m"])).spent = row["s"]
    return sorted(months.values(), key=lambda m: m.month, reverse=True)


# the period filter of the report: how many periods can be chosen per grouping - short spans as well as long ones (a day or three, a week or two, a month)
PERIODS = {"day": (1, 3, 7, 14, 30, 60, 90), "week": (1, 2, 4, 8, 12, 26, 52), "month": (1, 3, 6, 12, 24, 36, 60)}
DEFAULT_COUNT = {"day": 30, "week": 4, "month": 6}  # what a grouping opens with when nothing was chosen (the MCP tool uses the same)
UNIT_DAYS = {"day": 1.0, "week": 7.0, "month": 30.4375}  # the length of a period, to carry a span from one grouping to another


def same_span(count: int, group: str, to: str) -> int:
    """The choice of grouping ``to`` that covers about the time ``count`` periods of ``group`` do (30 days -> 4 weeks -> 1 month): switching the grouping keeps
    the span instead of starting again at the first choice. The longest span a grouping offers is the limit (more than 90 days is a matter of weeks / months)."""
    span = count * UNIT_DAYS[group]
    return min(PERIODS[to], key=lambda c: (abs(c * UNIT_DAYS[to] - span), c))


def default_months(conn: sqlite3.Connection, vehicle_id: int, today: date | None = None) -> int:
    """What the report opens on when nothing was chosen: the shortest of 3, 6 and 12 months that holds ALL the entries with a price (a car that is two months in
    the book is not shown on six months with four empty ones); no entry at all: the usual six."""
    today = today or date.today()
    firsts = []
    off = _off(conn, vehicle_id)
    for name, sql in COST_PARTS:
        if name in off:
            continue
        row = conn.execute(f"SELECT MIN(date) FROM ({sql})", (vehicle_id,)).fetchone()
        firsts.append(row[0])
    firsts.append(conn.execute("SELECT MIN(start_date) FROM fixed_costs WHERE vehicle_id = ?", (vehicle_id,)).fetchone()[0])
    dates = []
    for first in firsts:
        try:
            dates.append(date.fromisoformat(str(first)[:10]))
        except ValueError:
            continue
    if not dates:
        return DEFAULT_COUNT["month"]
    first = min(dates)
    months = (today.year * 12 + today.month) - (first.year * 12 + first.month) + 1
    return next((c for c in (3, 6, 12) if c >= months), 12)


def period_key(day: date, group: str) -> str:
    if group == "day":
        return day.isoformat()
    if group == "week":
        year, week, _ = day.isocalendar()
        return f"{year}-W{week:02d}"
    return day.isoformat()[:7]


def period_start(group: str, count: int, today: date) -> date:
    """First day of the window that shows `count` periods ending with the current one."""
    if group == "day":
        return today - timedelta(days=count - 1)
    if group == "week":
        return today - timedelta(weeks=count - 1)
    total = today.year * 12 + today.month - 1 - (count - 1)
    return date(total // 12, total % 12 + 1, 1)


def periods(conn: sqlite3.Connection, vehicle_id: int, group: str, count: int, today: date | None = None) -> list[Month]:
    """Consumption and money per day / week / month, newest first, only the last `count` periods."""
    today = today or date.today()
    first = period_key(period_start(group, count, today), group)
    found: dict[str, Month] = {}
    for iv in intervals(conn, vehicle_id):
        key = period_key(date.fromisoformat(iv.end_date[:10]), group)
        if key < first:
            continue
        m = found.setdefault(key, Month(key))
        m.km += iv.km
        m.amount += iv.amount
        m.intervals.append(iv)
        if iv.cost is not None:
            m.cost += iv.cost
            m.cost_km += iv.km
    sql = "SELECT date, price_total FROM fuel WHERE vehicle_id = ? AND price_total IS NOT NULL"
    for row in conn.execute(sql, (None if "fuel" in _off(conn, vehicle_id) else vehicle_id,)):
        key = period_key(date.fromisoformat(row["date"][:10]), group)
        if key >= first:
            found.setdefault(key, Month(key)).spent += row["price_total"]
    return sorted(found.values(), key=lambda m: m.month, reverse=True)


def overall(conn: sqlite3.Connection, vehicle_id: int, kind: str = "main", ivs: list[Interval] | None = None) -> dict:
    """The figures of ONE fuel. ``ivs``: its intervals, when the caller has them already (one pass over the fill-ups then serves the figures and the chart)."""
    ivs = intervals(conn, vehicle_id, kind) if ivs is None else ivs
    km = sum(i.km for i in ivs)
    amount = sum(i.amount for i in ivs)
    priced = [i for i in ivs if i.cost is not None]
    price_km = sum(i.km for i in priced)
    totals = conn.execute(
        "SELECT COUNT(*) AS n, SUM(amount) AS amount, SUM(price_total) AS spent FROM fuel WHERE vehicle_id = ? AND COALESCE(fuel_kind, 'main') = ?",
        (None if "fuel" in _off(conn, vehicle_id) else vehicle_id, kind),
    ).fetchone()
    return {
        "fills": totals["n"],
        "total_amount": totals["amount"],
        "total_spent": totals["spent"],
        "intervals": len(ivs),
        "avg_per_100": amount / km * 100 if km else None,
        "last_per_100": ivs[-1].per_100 if ivs else None,
        "cost_per_100": sum(i.cost for i in priced) / price_km * 100 if price_km else None,
    }


def consumption_series(conn: sqlite3.Connection, vehicle_id: int) -> list[tuple[str, float]]:
    return [(i.end_date, i.per_100) for i in intervals(conn, vehicle_id)]


def month_spent(conn: sqlite3.Connection, vehicle_id: int, month: str) -> float:
    row = conn.execute(
        "SELECT SUM(price_total) AS s FROM fuel WHERE vehicle_id = ? AND substr(date, 1, 7) = ?",
        (None if "fuel" in _off(conn, vehicle_id) else vehicle_id, month),
    ).fetchone()
    return float(row["s"] or 0)


def estimate_range(conn: sqlite3.Connection, vehicle) -> dict | None:
    """Rough remaining range from the refuelling history (only when the car reports none).

    Base is the last full-tank refuel, the consumption is the average of the last five
    full-to-full intervals. Without a tank size, two full tanks or a full tank as base
    nothing is returned - no invented number.
    """
    if vehicle["fuel_type"] == "electric" or not vehicle["tank_l"]:
        return None
    ivs = intervals(conn, vehicle["id"])[-5:]
    km_sum = sum(i.km for i in ivs)
    if not ivs or km_sum <= 0:
        return None
    per100 = sum(i.amount for i in ivs) / km_sum * 100
    if per100 <= 0:
        return None
    row = conn.execute(
        "SELECT odometer_km FROM fuel WHERE vehicle_id = ? AND full_tank = 1 AND COALESCE(fuel_kind, 'main') = 'main' AND odometer_km IS NOT NULL ORDER BY odometer_km DESC LIMIT 1",
        (vehicle["id"],),
    ).fetchone()
    if row is None:
        return None
    from . import summary

    now = summary.current_odometer(conn, vehicle["id"])
    since = max(0, (now or row["odometer_km"]) - row["odometer_km"])
    full = vehicle["tank_l"] / per100 * 100  # (how far a full tank goes)
    km = max(0, round(full - since))
    return {"km": km, "per100": per100, "since": since, "pct": min(100, round(km / full * 100)), "liters": round(km * per100 / 100, 1)}


def windows(group: str, count: int, today: date | None = None) -> list[tuple[str, date, date]]:
    """The last `count` periods (oldest first) as (key, first day, last day) - empty periods included, so a chart has no holes."""
    today = today or date.today()
    out: list[tuple[str, date, date]] = []
    if group == "day":
        for i in range(count - 1, -1, -1):
            d = today - timedelta(days=i)
            out.append((period_key(d, group), d, d))
    elif group == "week":
        monday = today - timedelta(days=today.weekday())
        for i in range(count - 1, -1, -1):
            start = monday - timedelta(weeks=i)
            out.append((period_key(start, group), start, start + timedelta(days=6)))
    else:
        total = today.year * 12 + today.month - 1
        for i in range(count - 1, -1, -1):
            y, m = divmod(total - i, 12)
            start = date(y, m + 1, 1)
            nxt = date(y + (m + 1) // 12, (m + 1) % 12 + 1, 1)
            out.append((period_key(start, group), start, nxt - timedelta(days=1)))
    return out


FUEL_COST_SQL = "SELECT date, price_total AS c FROM fuel WHERE vehicle_id = ? AND price_total IS NOT NULL"
SECOND_ENERGY = "fuel2"  # the category of the money for the SECOND energy of a car with two (the electricity of a plug-in hybrid)
COST_PARTS = (
    ("fuel", FUEL_COST_SQL),
    ("service", "SELECT date, cost AS c FROM service WHERE vehicle_id = ? AND cost IS NOT NULL"),
    ("mods", "SELECT date, cost AS c FROM mods WHERE vehicle_id = ? AND cost IS NOT NULL"),
    ("parts", "SELECT date, cost AS c FROM parts WHERE vehicle_id = ? AND cost IS NOT NULL"),
)


EVERY_MONTHS = {
    "month": 1,
    "quarter": 3,
    "halfyear": 6,
    "year": 12,
}  # months between two payments; anything else ("once") is a single payment


def add_months(day: date, months: int) -> date:
    """The same day ``months`` later; a day that the month does not have (the 31st) becomes its last day."""
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def fixed_payments(conn: sqlite3.Connection, vehicle_id: int, first: date, last: date) -> list[dict]:
    """Every payment of the fixed costs (tax, insurance, ...) that falls due from ``first`` to ``last`` (both included), oldest first.

    A cost is paid on its first due date and then every month / quarter / half year / year (on the same day of the month, as far as the month has it)
    until its end date; ``once`` is one payment. A payment counts on the day it is due, never before.
    """
    out: list[dict] = []
    if last < first:
        return out
    for r in conn.execute("SELECT * FROM fixed_costs WHERE vehicle_id = ?", (vehicle_id,)):
        try:
            start = date.fromisoformat((r["start_date"] or "")[:10])
        except ValueError:
            continue
        try:
            end = date.fromisoformat(r["end_date"][:10]) if r["end_date"] else None
        except ValueError:
            end = None
        step = EVERY_MONTHS.get(r["every"])
        days: list[date] = []
        if step is None:
            if first <= start <= last:  # a single payment has no end date
                days.append(start)
        else:
            behind = (
                (first.year - start.year) * 12 + first.month - start.month
            )  # months from the start to the window: skip what is long past
            i = max(0, behind // step - 1)
            while i < 100_000:
                due = add_months(start, i * step)
                if due > last or (end is not None and due > end):
                    break
                if due >= first:
                    days.append(due)
                i += 1
        for due in days:
            out.append(
                {
                    "id": r["id"],
                    "date": due.isoformat(),
                    "title": r["title"],
                    "cost_kind": r["cost_kind"],
                    "every": r["every"],
                    "cost": float(r["cost"]),
                }
            )
    out.sort(key=lambda p: (p["date"], p["id"]))
    return out


def has_second(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """The car has a second energy: its money is told apart (``fuel`` is the first energy, ``fuel2`` the second)."""
    row = conn.execute("SELECT fuel2_type FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    return bool(row and row["fuel2_type"])


def kinds_of(conn: sqlite3.Connection, vehicle_id: int) -> tuple[str, ...]:
    """The categories of the cost page of this car, in the order shown: the first energy, (the second energy,) service, modifications, parts, fixed costs."""
    kinds = ("fuel", SECOND_ENERGY, *KINDS[1:]) if has_second(conn, vehicle_id) else KINDS
    off = _off(conn, vehicle_id)
    return tuple(k for k in kinds if ("fuel" if k == SECOND_ENERGY else k) not in off)


def costs(conn: sqlite3.Connection, vehicle_id: int, group: str, count: int, today: date | None = None) -> list[dict]:
    """Money per period split into fuel, service, modifications, parts and fixed costs (oldest first). A car with two energies has the money of the second
    one apart in ``fuel2`` (``fuel`` is then the first energy's alone); for any other car it is 0."""
    today = today or date.today()
    wins = windows(group, count, today)
    rows = {key: {"key": key, "fuel": 0.0, "fuel2": 0.0, "service": 0.0, "mods": 0.0, "parts": 0.0, "fixed": 0.0} for key, _a, _b in wins}
    parts = list(COST_PARTS)
    if has_second(conn, vehicle_id):
        parts[0] = ("fuel", FUEL_COST_SQL + " AND COALESCE(fuel_kind, 'main') = 'main'")
        parts.append((SECOND_ENERGY, FUEL_COST_SQL + " AND COALESCE(fuel_kind, 'main') = 'second'"))
    off = _off(conn, vehicle_id)
    for name, sql in parts:
        if ("fuel" if name == SECOND_ENERGY else name) in off:
            continue
        for r in conn.execute(sql, (vehicle_id,)):
            try:
                key = period_key(date.fromisoformat(r["date"][:10]), group)
            except ValueError:
                continue
            if key in rows:
                rows[key][name] += r["c"]
    for p in fixed_payments(conn, vehicle_id, wins[0][1], min(wins[-1][2], today)):
        key = period_key(date.fromisoformat(p["date"]), group)
        if key in rows:
            rows[key]["fixed"] += p["cost"]
    return [rows[key] for key, _a, _b in wins]


EXPENSE_SQL = (
    (
        "fuel",
        "SELECT id, date, station AS title, amount AS qty, price_total AS c, odometer_km AS km, COALESCE(fuel_kind, 'main') AS energy FROM fuel WHERE vehicle_id = ? AND price_total IS NOT NULL",
    ),
    (
        "service",
        "SELECT id, date, title, workshop AS sub, cost AS c, odometer_km AS km FROM service WHERE vehicle_id = ? AND cost IS NOT NULL",
    ),
    ("mods", "SELECT id, date, title, cost AS c, odometer_km AS km FROM mods WHERE vehicle_id = ? AND cost IS NOT NULL"),
    (
        "parts",
        "SELECT id, date, name AS title, shop AS sub, quantity AS qty, cost AS c FROM parts WHERE vehicle_id = ? AND cost IS NOT NULL",
    ),
)


KINDS = (*(n for n, _ in EXPENSE_SQL), "fixed")  # the categories of the cost page, in the order shown


def expenses(conn: sqlite3.Connection, vehicle_id: int, group: str, count: int, kind: str = "", today: date | None = None) -> list[dict]:
    """Every entry with a price inside the shown window, newest first: ``kind`` (fuel / service / mods / parts), date, title, money, km.

    ``kind`` (fuel / service / mods / parts / fixed) limits the list to one category; an unknown or empty value lists all of them.
    A fixed cost appears once for every payment that fell due in the window (``every`` tells how often it is paid).
    """
    wins = windows(group, count, today)
    first, last = wins[0][1].isoformat(), wins[-1][2].isoformat()
    two = has_second(conn, vehicle_id)
    out: list[dict] = []
    off = _off(conn, vehicle_id)
    for name, sql in EXPENSE_SQL:
        if name in off:
            continue
        if kind in (*KINDS, SECOND_ENERGY) and kind != name and not (name == "fuel" and kind == SECOND_ENERGY):
            continue
        for r in conn.execute(sql, (vehicle_id,)):
            row = dict(r)
            day = (row["date"] or "")[:10]
            if not first <= day <= last:
                continue
            what = SECOND_ENERGY if two and row.get("energy") == "second" else name  # a fill-up of the second energy is its own category
            if kind in (*KINDS, SECOND_ENERGY) and kind != what:
                continue
            out.append(
                {
                    "kind": what,
                    "id": row["id"],
                    "date": day,
                    "title": row.get("title") or "",
                    "sub": row.get("sub") or "",
                    "qty": row.get("qty"),
                    "cost": float(row["c"]),
                    "km": row.get("km"),
                }
            )
    if kind in ("", "fixed") or kind not in (*KINDS, SECOND_ENERGY):
        for p in fixed_payments(conn, vehicle_id, wins[0][1], min(wins[-1][2], today or date.today())):
            out.append(
                {
                    "kind": "fixed",
                    "id": p["id"],
                    "date": p["date"],
                    "title": p["title"],
                    "sub": "",
                    "every": p["every"],
                    "qty": None,
                    "cost": p["cost"],
                    "km": None,
                }
            )
    out.sort(key=lambda e: (e["date"], e["id"]), reverse=True)
    return out


def kilometres(
    conn: sqlite3.Connection, vehicle_id: int, group: str, count: int, today: date | None = None
) -> list[tuple[str, float | None]]:
    """Kilometres driven per period (oldest first), from the highest odometer value known up to the end of each period, or the sum of the
    recorded trips of the period where that is more (a car that sends no odometer); None = not known."""
    points: list[tuple[str, int]] = []
    for sql in (
        "SELECT date, odometer_km AS k FROM odometer WHERE vehicle_id = ?",
        "SELECT date, odometer_km AS k FROM fuel WHERE vehicle_id = ? AND odometer_km IS NOT NULL",
        "SELECT date, odometer_km AS k FROM service WHERE vehicle_id = ? AND odometer_km IS NOT NULL",
        "SELECT date, end_km AS k FROM trips WHERE vehicle_id = ? AND end_km IS NOT NULL",  # (the start day, as trip_km counts the drive)
    ):
        points += [(r["date"][:10], r["k"]) for r in conn.execute(sql, (vehicle_id,)) if r["date"] and r["k"] is not None]
    points.sort()
    days = [when for when, _km in points]
    # the highest value up to each point: one pass, then every period is a binary search (a car with years of readings)
    highest: list[int] = []
    for _when, km in points:
        highest.append(km if not highest else max(highest[-1], km))

    def odo_until(day: date) -> int | None:
        n = bisect_right(days, day.isoformat())
        return highest[n - 1] if n else None

    wins = windows(group, count, today)
    prev = odo_until(wins[0][1] - timedelta(days=1)) if wins else None

    def trip_km(first: str, last: str) -> float:
        return float(
            conn.execute(
                "SELECT COALESCE(SUM(COALESCE(distance_km, end_km - start_km)), 0) FROM trips WHERE vehicle_id = ? AND date BETWEEN ? AND ?",
                (vehicle_id, first, last),
            ).fetchone()[0]
        )

    # trip kilometres already shown since the last odometer step: the next step contains them
    counted = 0.0
    if wins and prev is not None:
        n = bisect_left(highest, prev)
        counted = max(
            0.0, trip_km((date.fromisoformat(days[n]) + timedelta(days=1)).isoformat(), (wins[0][1] - timedelta(days=1)).isoformat())
        )
    out: list[tuple[str, float | None]] = []
    for key, _a, end in wins:
        now = odo_until(end)
        read = float(now - prev) if now is not None and prev is not None and now >= prev else None
        driven = max(0.0, trip_km(_a.isoformat(), end.isoformat()))
        if read is not None and now > prev:
            read, counted = max(0.0, read - counted), 0.0
        else:
            counted += driven
        out.append((key, max(read or 0.0, round(driven, 1)) if driven else read))
        if now is not None:
            prev = now
    return out


def price_series(conn: sqlite3.Connection, vehicle_id: int, since: str = "", kind: str = "main") -> list[tuple[str, float]]:
    """Price per litre / kWh of every refuel of ONE fuel with a price (oldest first): the gas of a bi-fuel car (``kind`` "second") has a price per unit of its own
    (a litre of LPG, a kilogram of CNG), so the two never share a line."""
    out = []
    for r in conn.execute(
        "SELECT date, price_per_unit AS p, price_total AS t, amount AS a FROM fuel WHERE vehicle_id = ? AND COALESCE(fuel_kind, 'main') = ? ORDER BY date, odometer_km",
        (None if "fuel" in _off(conn, vehicle_id) else vehicle_id, kind),
    ):
        price = r["p"] if r["p"] else (r["t"] / r["a"] if r["t"] and r["a"] else None)
        if price and r["date"][:10] >= since:
            out.append((r["date"][:10], float(price)))
    return out
