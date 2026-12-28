"""The scenario player: lets a plugin that comes from a SOURCE play a made-up drive, as if a real car were connected.

A package never runs code. A plugin may carry a ``simulation`` scenario in its plugin.json (places, drive cycle, rates, faults); this generic player
plays it - and sends every report through the SAME HTTP interface a real connector uses (``POST /api/v1/vehicles/<id>/data`` with the plugin's
bearer token), so the token check, the validation, the debug lines and the display are tested exactly like with a real car.

Rules (docs/plugins.md):
- Only a plugin installed from a source (``source_id`` set) is played; an uploaded package never is.
- It runs while the plugin is switched ON (*Start / Stop* on the plugin card). Switched off = the car is parked for good: nothing is sent.
- Every 5 seconds (``interval_s``) one report: parked, get in, start, drive (position moves, odometer and level change), stop, get out; sometimes a
  fault that goes away again; an electric car plugs in when its battery is low.
- A scenario with a ``scan`` part also delivers a diagnostic scan (``POST /api/v1/vehicles/<id>/scan``) at the end of every few drives: the control units
  that answer and what each of them finds in THIS scan - a fault that appears, stays, goes away again - so the Security page has something to show.
"""

from __future__ import annotations

import json
import logging
import random
import sqlite3
import threading
import time
import urllib.request

from . import addons, config, connectors, db, events, scans, summary, trips

log = logging.getLogger(__name__)

DEFAULT_CYCLE = (("parked", 3), ("enter", 1), ("start", 1), ("drive", 8), ("stop", 1), ("leave", 1))
PHASES = {p for p, _ in DEFAULT_CYCLE}
CLOSURES = {
    "doors": ["front_right", "rear_left", "rear_right", "trunk", "hood"],
    "windows": ["front_left", "front_right", "rear_left", "rear_right"],
}
_state: dict[int, dict] = {}
REFERENCE_KWH = (
    64.0  # the scenario's electric rates are made for a car of about this battery; a smaller battery fills and empties faster in percent
)
FLOOR_PCT = 5.0  # a car with two energies drives on the battery down to here, then its engine takes over
EV_FLOOR_PCT = 12.0  # an electric car never drives below this (a demo that ran down to 1 % told a wrong story)
KWH_PER_100KM = 20.0  # ... what it needs on the battery (mixed driving)
PLUG_KW = 3.7  # ... and the plug it charges at (the charger on board of a plug-in hybrid)
SCAN_UNITS = 12  # control units of a scan scenario
SCAN_ROUNDS = 8  # scans a unit's script runs through before it starts again
SCAN_CODES = 6  # fault codes of one unit in one scan


def _num(value, low: float, high: float, default: float) -> float:
    try:
        return min(high, max(low, float(value)))
    except (TypeError, ValueError):
        return default


def _clean_scan(raw) -> dict | None:
    """The cleaned ``scan`` part of a scenario, or None: how often the car is scanned and what each control unit finds, scan after scan.

    ``units`` is a list of ``{"id", "name", "info", "only", "script"}``; ``script`` is a list with one entry per scan - the fault codes the unit reports in that
    scan, ``[]`` for a clean one - and it starts again after the last. ``only`` (``"fuel"`` or ``"electric"``) keeps a unit for that kind of car: an electric car
    has a drive instead of an engine. Every script entry goes through the rules of a real scan (``scans.clean``), so the player never sends what the interface
    would refuse; a unit that does not pass is left out."""
    if not isinstance(raw, dict):
        return None
    units = []
    for item in (raw.get("units") if isinstance(raw.get("units"), list) else [])[:SCAN_UNITS]:
        script = item.get("script") if isinstance(item, dict) and isinstance(item.get("script"), list) and item["script"] else [[]]
        try:
            rounds = [
                scans.clean(
                    {
                        "units": [
                            {
                                "id": item.get("id"),
                                "name": item.get("name"),
                                "info": item.get("info"),
                                "codes": codes[:SCAN_CODES] if isinstance(codes, list) else [],
                            }
                        ]
                    }
                )["report"]["units"][0]
                for codes in script[:SCAN_ROUNDS]
            ]
        except (AttributeError, connectors.ApiError):  # (not an object, or an id / a code that is no id / no code)
            continue
        unit = {
            "id": rounds[0]["id"],
            "name": rounds[0].get("name", ""),
            "info": rounds[0].get("info", {}),
            "script": [r["codes"] for r in rounds],
        }
        if item.get("only") in ("fuel", "electric"):
            unit["only"] = item["only"]
        units.append(unit)
    return {"every": int(_num(raw.get("every"), 1, 50, 6)), "units": units} if units else None


def clean_scenario(raw) -> dict | None:
    """The cleaned ``simulation`` part of a plugin.json, or None. Everything is bounded; unknown keys are dropped."""
    if not isinstance(raw, dict):
        return None
    places = []
    for p in (raw.get("places") if isinstance(raw.get("places"), list) else [])[:12]:
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            lat, lon = _num(p.get("lat"), -90, 90, 999), _num(p.get("lon"), -180, 180, 999)
            if lat != 999 and lon != 999:
                places.append({"name": p["name"][:40], "lat": lat, "lon": lon})
    if len(places) < 2:
        return None  # a drive needs a start and a destination
    cycle = [
        [c[0], int(_num(c[1], 1, 60, 1))]
        for c in (raw.get("cycle") if isinstance(raw.get("cycle"), list) else [])[:12]
        if isinstance(c, list | tuple) and len(c) == 2 and c[0] in PHASES
    ] or [list(c) for c in DEFAULT_CYCLE]
    fuel = raw.get("fuel") if isinstance(raw.get("fuel"), dict) else {}
    ev = raw.get("electric") if isinstance(raw.get("electric"), dict) else {}
    warnings = [
        {"code": w["code"][:40], "text": w["text"][:120]}
        for w in (raw.get("warnings") if isinstance(raw.get("warnings"), list) else [])[:12]
        if isinstance(w, dict) and isinstance(w.get("code"), str) and isinstance(w.get("text"), str)
    ]
    scenario = {
        "interval_s": int(_num(raw.get("interval_s"), 1, 60, 5)),
        "timelapse": _num(raw.get("timelapse"), 1, 100, 12),  # a drive covers this many times the route length in odometer and level
        "places": places,
        "cycle": cycle,
        "fuel": {"pct_per_km": _num(fuel.get("pct_per_km"), 0.01, 2, 0.1), "km_per_pct": _num(fuel.get("km_per_pct"), 1, 50, 10)},
        "electric": {
            "pct_per_km": _num(ev.get("pct_per_km"), 0.01, 2, 0.27),
            "km_per_pct": _num(ev.get("km_per_pct"), 1, 20, 5.2),
            "charge_below_pct": _num(ev.get("charge_below_pct"), 5, 90, 40),
            "charge_step_pct": _num(ev.get("charge_step_pct"), 1, 30, 9),
            "charge_limit_pct": _num(ev.get("charge_limit_pct"), 50, 100, 80),
            "charge_kw": _num(ev.get("charge_kw"), 1, 350, 11),
        },
        "warnings": warnings,
    }
    if scan := _clean_scan(raw.get("scan")):  # (a scenario without it plays as before)
        scenario["scan"] = scan
    return scenario


def energies(conn: sqlite3.Connection, vid: int) -> tuple[bool, bool, float]:
    """(an electric car, a car with an electric AND a fuel energy, the kWh of its battery).

    A car with TWO energies - a plug-in hybrid, a range extender - is played with its tank and its battery on their own: the battery is used first, the
    engine takes over below ``FLOOR_PCT``, and the battery is charged at a plug when it is low. An electric car has one level (the battery)."""
    car = conn.execute("SELECT fuel_type, fuel2_type, battery_kwh FROM vehicles WHERE id = ?", (vid,)).fetchone()
    first, second = ((car["fuel_type"] or ""), (car["fuel2_type"] or "")) if car else ("", "")
    both = bool(first and second and first != second and "electric" in (first, second))
    return first == "electric" and not both, both, float((car["battery_kwh"] if car else 0) or 14)


def _size(conn: sqlite3.Connection, vid: int, electric: bool) -> float:
    """What the car holds when full: the litres of its tank, the kWh of an electric car's battery; 0 when the car does not say."""
    car = conn.execute("SELECT tank_l, battery_kwh FROM vehicles WHERE id = ?", (vid,)).fetchone()
    return float((car["battery_kwh"] if electric else car["tank_l"]) or 0) if car else 0.0


def _live(conn: sqlite3.Connection, vid: int, key: str) -> str | None:
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vid, key)).fetchone()
    return row["value"] if row else None


def _scan_body(scan: dict, st: dict, electric: bool, data: dict, rnd: random.Random) -> dict | None:
    """The diagnostic scan the car delivers at the end of every ``every``-th drive (the first drive is one), or None between two scans: the control units that
    answer - an electric car has a drive where another has an engine - each with what its script finds in THIS scan, and a few live values of the moment."""
    drive = st.get("drives", 0)
    st["drives"] = drive + 1
    if drive % scan["every"]:
        return None
    k = st.get("scans", 0)  # the number of this scan: the script of every unit moves on by one
    st["scans"] = k + 1
    units: list[dict] = []
    for u in scan["units"]:
        if any(done["id"] == u["id"] for done in units) or ("only" in u and (u["only"] == "electric") != electric):
            continue
        units.append(
            {
                "id": u["id"],
                **({"name": u["name"]} if u["name"] else {}),
                **({"info": u["info"]} if u["info"] else {}),
                "codes": u["script"][k % len(u["script"])],
            }
        )
    if not units:
        return None
    values = {"battery_12v_v": 13.9, "speed_kmh": data["speed_kmh"]}
    if "coolant_temp_c" in data:  # (an electric car reports none)
        values["coolant_temp_c"] = data["coolant_temp_c"]
    if not electric:
        values["rpm"] = round(rnd.uniform(1700, 2100), -1)
    return {"odometer_km": data["odometer_km"], "units": units, "values": values}


def step(conn: sqlite3.Connection, vid: int, scn: dict, rnd: random.Random | None = None) -> tuple[str, dict]:
    """Advance one car by one step; returns (phase, the report a connector would send). Reads the car's current values, writes nothing.
    A diagnostic scan that falls due in this step (``_scan_body``) is left in the car's memory as ``_state[vid]["scan"]`` for the player to send."""
    rnd = rnd or random.Random()  # noqa: S311 (made-up data, not a secret)
    st = _state.setdefault(vid, {"i": 0, "n": 0})
    cycle = scn["cycle"]
    st["i"] %= len(cycle)
    phase, length = cycle[st["i"]]
    n = st["n"]
    places = [(p["name"], p["lat"], p["lon"]) for p in scn["places"]]
    ev, duo, kwh = energies(conn, vid)
    rates = scn["electric"] if ev else scn["fuel"]
    per_km, per_pct = rates["pct_per_km"], rates["km_per_pct"]
    level = float(_live(conn, vid, "fuel_level") or 60)  # the one level of the car - of a car with two energies: its tank
    charge = float(_live(conn, vid, "battery_pct") or 60)  # (a car with two energies) its battery
    ev_per_km = KWH_PER_100KM / kwh  # % of the battery one km takes (a car with two energies)
    ev_range = charge * kwh / KWH_PER_100KM  # km on the battery alone
    pos = (_live(conn, vid, "position") or f"{places[0][1]},{places[0][2]}").split(",")
    lat, lon = float(pos[0]), float(pos[1])
    km = summary.current_odometer(conn, vid) or 0
    data: dict = {}
    battery = charge if duo else level  # where the battery stands: an electric car has one level, a car with two energies its battery
    if phase == "parked" and (ev or duo) and (st.get("charging") or (n == 0 and battery < scn["electric"]["charge_below_pct"])):
        st["charging"] = True  # plugged, charging, power, minutes left, unplugged
        limit = 100.0 if duo else scn["electric"]["charge_limit_pct"]
        step_pct = min(30.0, scn["electric"]["charge_step_pct"] * (REFERENCE_KWH / kwh if duo else 1))
        if ev:  # an electric car is full up to its limit when it leaves again: else drive after drive would empty it
            step_pct = max(step_pct, (limit - battery) / max(1, length - n))
        new = min(limit, battery + step_pct)
        done = n >= length - 1
        data.update(
            plugged=not done,
            charging=not done,
            charge_power_kw=0 if done else (min(PLUG_KW, scn["electric"]["charge_kw"]) if duo else scn["electric"]["charge_kw"]),
            charge_limit_pct=limit,
            charge_minutes_left=0 if done else (length - 1 - n) * 20,
            battery_pct=new,
        )
        if duo:  # the tank is not touched; the range is the tank's and the battery's
            data.update(electric_range_km=round(new * kwh / KWH_PER_100KM), range_km=round(level * per_pct + new * kwh / KWH_PER_100KM))
        else:
            data.update(fuel_level_pct=new, range_km=new * per_pct)
        if done:
            st["charging"] = False
    elif phase == "parked":
        opened = st.setdefault("open", {})
        if opened:  # whatever was opened gets closed again
            kind, name = opened.popitem()[0]
            data[kind] = {name: False}
        elif n < 2:  # someone opens a door or a window
            kind = rnd.choice(["doors", "windows"])
            name = rnd.choice(CLOSURES[kind])
            opened[(kind, name)] = True
            data[kind] = {name: True}
    elif phase == "enter":
        data.update(locked=False, doors={"front_left": True})
    elif phase == "start":
        a = min(places, key=lambda p: trips.haversine_km(lat, lon, p[1], p[2]))
        b = rnd.choice([p for p in places if p[0] != a[0]])
        st["route"] = {"a": a, "b": b, "odo": float(km)}
        data.update(doors={"front_left": False}, ignition=True, battery_12v_v=13.9)
        data.update(lights={"low_beam": True}, climate_on=True, target_temp_c=21, cabin_temp_c=14)
        data["tyre_pressure_bar"] = {w: round(rnd.uniform(2.3, 2.6), 1) for w in ("fl", "fr", "rl", "rr")}
    elif phase == "drive":
        r = st.get("route")
        if r is None:  # the server restarted mid-drive: park and start again
            st["i"], st["n"] = 0, 0
            return "parked", {}
        f = (n + 1) / length
        la = r["a"][1] + (r["b"][1] - r["a"][1]) * f + 0.004 * f * (1 - f)
        lo = r["a"][2] + (r["b"][2] - r["a"][2]) * f
        moved = trips.haversine_km(lat, lon, la, lo) * scn["timelapse"]
        r["odo"] += moved
        consumption: dict = {}
        if duo:  # the battery first, the engine when it is down to the floor - both levels are reported, each on its own
            used = min(max(0.0, charge - FLOOR_PCT), moved * ev_per_km)
            charge -= used
            engine_km = max(0.0, moved - used / ev_per_km)
            level = max(1.0, level - engine_km * per_km)
            ev_range = charge * kwh / KWH_PER_100KM
            if used > 0:
                consumption["consumption_kwh_100km"] = round(rnd.uniform(14.5, 19.5), 1)
            if engine_km > 0.05:
                consumption["consumption_l_100km"] = round(rnd.uniform(5.2, 6.8), 1)
            data.update(battery_pct=charge, electric_range_km=round(ev_range), range_km=round(level * per_pct + ev_range))
        else:
            level = max(
                min(level, EV_FLOOR_PCT, scn["electric"]["charge_below_pct"] - 1) if ev else 1.0, level - moved * per_km
            )  # (an electric car never runs down to nothing)
            data["range_km"] = level * per_pct
            if ev:
                data["battery_pct"] = level
        data.update(position={"lat": la, "lon": lo}, odometer_km=round(r["odo"]), fuel_level_pct=level)
        data.update(speed_kmh=round(rnd.uniform(35, 115)), outside_temp_c=round(8 + rnd.uniform(-0.6, 0.6), 1))
        if not duo:
            consumption["consumption_l_100km"] = round(rnd.uniform(14.5, 19.5), 1) if ev else round(rnd.uniform(5.2, 6.8), 1)
        data.update(cabin_temp_c=min(21, 14 + n), **consumption)
        if not ev:  # an electric car has no engine: no coolant and no oil temperature, no gear and no revs
            data.update(coolant_temp_c=min(92, 55 + n * 6), oil_temp_c=min(98, 50 + n * 6))
            data.update(gear=min(6, 2 + n), engine_rpm=1500 + 100 * (n % 4) * 3, boost_bar=round(0.3 + 0.2 * (n % 3), 1))
        # the car arrives and its ignition is still on: this is when a diagnostic dongle reads the control units (the player sends the scan with the
        # report of this step and takes it from the memory of the car)
        if scn.get("scan") and n == length - 1 and (scan := _scan_body(scn["scan"], st, ev, data, rnd)):
            st["scan"] = scan
    elif phase == "stop":
        data.update(
            ignition=False,
            doors={"front_left": True},
            speed_kmh=0,
            battery_12v_v=12.6,
            climate_on=False,
            parking_brake=True,
            alarm_state="disarmed",
        )
        data["lights"] = {"low_beam": False}
        st.pop("route", None)
        if not ev:
            data.update(gear=0, engine_rpm=0, boost_bar=0)
        if level < 15 and not ev:  # "refuelled": the car simply reports a full tank again
            data["fuel_level_pct"], data["range_km"] = 90, round(90 * per_pct + (ev_range if duo else 0))
    elif phase == "leave":
        data.update(doors={"front_left": False}, locked=True, parking_brake=True, alarm_state="armed")
    if phase == "drive" and n == 2 and not st.get("warn") and scn["warnings"]:  # the car reports a fault
        w = rnd.choice(scn["warnings"])
        st["warn"] = w["code"]
        data["warnings"] = {w["code"]: w["text"]}
    elif phase == "leave" and st.get("warn"):  # ... and it goes away again
        data["warnings"] = {st.pop("warn"): None}
    if "fuel_level_pct" in data and (
        size := _size(conn, vid, ev)
    ):  # the amount left goes with the level, or it would stay what it once was
        data["fuel_amount"] = round(data["fuel_level_pct"] * size / 100, 1)
    st["n"] += 1
    if st["n"] >= length:
        st["i"], st["n"] = (st["i"] + 1) % len(cycle), 0
    return phase, data


# ------------------------------------------------------------------ who is played, and how the reports are sent


# plugin row -> (the manifest it was read from, its scenario): the player asks every second what it may play
_scenarios: dict[int, tuple[str, dict | None]] = {}


def _scenario(row: sqlite3.Row) -> dict | None:
    """The scenario of an installed plugin, cleaned once per manifest (cleaning the scripts of a scan is more than a glance)."""
    known = _scenarios.get(row["id"])
    if known is None or known[0] != row["manifest"]:
        known = _scenarios[row["id"]] = (row["manifest"], clean_scenario(json.loads(row["manifest"]).get("simulation")))
    return known[1]


def playing(conn: sqlite3.Connection) -> list[tuple[int, dict, dict]]:
    """(vehicle id, the plugin's row, its scenario) for every plugin that may be played: from a source, switched on, with a scenario."""
    out = []
    for r in conn.execute(
        "SELECT a.vehicle_id, a.id, a.manifest FROM vehicle_addons a JOIN vehicles v ON v.id = a.vehicle_id "
        "WHERE a.kind = 'plugin' AND a.active = 1 AND a.source_id IS NOT NULL AND a.status != 'missing' AND v.archived = 0"
    ):
        scn = _scenario(r)
        if scn:
            out.append((r["vehicle_id"], dict(r), scn))
    return out


def is_playable(addon: dict) -> bool:
    """Would this installed plugin be played when switched on? (shown on its card)"""
    return addon.get("source_id") is not None and clean_scenario(addon["m"].get("simulation")) is not None


def _token(conn: sqlite3.Connection, vid: int, addon_row: dict) -> str:
    """The plugin's own bearer token. The server keeps only its fingerprint, so the player remembers the one it created."""
    saved = db.get_setting(conn, f"sim.token.{vid}", "") or ""
    token_row = conn.execute(
        "SELECT token_hash FROM api_tokens WHERE id = (SELECT token_id FROM vehicle_addons WHERE id = ?)", (addon_row["id"],)
    ).fetchone()
    if saved and token_row and connectors._hash(saved) == token_row["token_hash"]:
        return saved
    addon = addons.get(conn, vid, addon_row["id"])
    raw = addons.new_token(conn, vid, addon)
    db.set_setting(conn, f"sim.token.{vid}", raw)
    conn.execute("UPDATE vehicle_addons SET status = 'configured' WHERE id = ?", (addon_row["id"],))
    return raw


_last_error: list = [""]  # why the last report was not accepted (for the log)


def _post(vid: int, token: str, data: dict, path: str = "data") -> dict | None:
    """Send one report exactly like a real plugin: POST /api/v1/vehicles/<id>/data with the bearer token."""
    req = urllib.request.Request(
        f"http://127.0.0.1:{config.port()}/api/v1/vehicles/{vid}/{path}",
        data=json.dumps(data).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    for attempt in (1, 2):  # right after the start the web server may not listen yet: ask once more after a short wait
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310 (fixed local http address)
                return json.loads(resp.read() or b"{}") if resp.status == 200 else None
        except Exception as err:  # the reason goes to the log line of the caller (a status such as 401, or a time-out)
            _last_error[0] = getattr(err, "code", None) or type(err).__name__
            if attempt == 1 and getattr(err, "code", None) is None:
                time.sleep(4)
    return None


def _debug_lines(data: dict) -> list[dict]:
    lines = [{"level": "debug", "message": f"report sent: {', '.join(sorted(data))}"}]
    if "speed_kmh" in data:
        lines.append({"level": "info", "message": f"driving, {data['speed_kmh']} km/h"})
    if "warnings" in data:
        lines.append({"level": "warn", "message": f"vehicle message changed: {data['warnings']}"})
    if "tyre_pressure_bar" in data:
        lines.append({"level": "info", "message": "tyre pressures read from the sensors"})
    return lines


def _scan_lines(scan: dict) -> list[dict]:
    units = scan["units"]
    return [{"level": "info", "message": f"scan sent: {len(units)} control units, {sum(len(u['codes']) for u in units)} fault codes"}]


def deliver(vid: int, token: str, data: dict, scan: dict | None = None) -> None:
    """Send what one step produced the way a real plugin does: the report, and - at the end of some drives - the diagnostic scan."""
    if data:
        answer = _post(vid, token, data)
        if answer is None:
            log.warning("Scenario report for vehicle %s was not accepted (%s)", vid, _last_error[0])
        elif (answer.get("control") or {}).get("debug"):
            _post(vid, token, {"lines": _debug_lines(data)}, "logs")
    if scan:
        answer = _post(vid, token, scan, "scan")
        if answer is None:
            log.warning("Scenario scan for vehicle %s was not accepted (%s)", vid, _last_error[0])
        elif (answer.get("control") or {}).get("debug"):
            _post(vid, token, {"lines": _scan_lines(scan)}, "logs")


def loop() -> None:
    due: dict[int, float] = {}
    clock = 0.0
    while not events.stop.wait(1.0):
        clock += 1.0
        try:
            work: list[tuple[int, str, dict, dict | None]] = []
            with db.tx() as conn:
                alive = set()
                for vid, row, scn in playing(conn):
                    alive.add(vid)
                    if clock < due.get(vid, 0.0):
                        continue
                    due[vid] = clock + scn["interval_s"]
                    _, data = step(conn, vid, scn)
                    scan = _state[vid].pop("scan", None)
                    if data or scan:
                        work.append((vid, _token(conn, vid, row), data, scan))
                for gone in set(_state) - alive:  # switched off: the car is parked, its drive is forgotten
                    _state.pop(gone, None)
                    due.pop(gone, None)
            for vid, token, data, scan in work:  # after the commit: the server writes with its own connection
                deliver(vid, token, data, scan)
        except Exception:  # keep the player running whatever one step does
            log.exception("Scenario step failed")


def start() -> threading.Thread:
    thread = threading.Thread(target=loop, name="scenario-player", daemon=True)
    thread.start()
    return thread
