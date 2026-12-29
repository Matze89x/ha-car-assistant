"""Made-up demo data for the sources repository (used by make_demo_vehicles.py; the app itself has no demo code any more).

A demo vehicle: a made-up car with two years of believable data, so every page can be tried with real-looking content.

Everything is invented and neutral (no brand, no real place of a person). Dates are relative to today, so the demo always looks current.
"""

from __future__ import annotations

import json
import math
import random
import secrets
import sqlite3
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from carassistant import aliases, db, entities, filestore, scans, slugs, soot, summary, tripnames

DEMO_NAME = "Demo Car"
DEMO_CONNECTOR = "Demo connector"
START_KM = 61_200
KM_PER_DAY = 34.0
DAYS = 730

# a made-up street for every place
STREETS = {
    "Home": "Example Street 1", "Office": "Market Square 4", "Supermarket": "Mill Road 12", "Lake": "Shore Lane 3",
    "Airport": "Terminal Way 2", "Garden centre": "Nursery Road 8", "Sports club": "Stadium Avenue 5",
}  # fmt: skip
# an electric car has no engine oil: what the history of the other cars calls it
ELECTRIC_WORDS = {
    "Oil & filter service": "Annual inspection",
    "Oil 5W-30 and oil filter": "Brake fluid and software checked",
    "Oil, filters, brake check": "Filters and brake check",
    "Oil filter": "Pollen filter",
    "OF-220": "PF-220",
    "Invoice oil service (example)": "Invoice annual inspection (example)",
    "Oil and filter service": "Annual inspection",
}


def _say(text: str, electric: bool) -> str:
    return ELECTRIC_WORDS.get(text, text) if electric else text


# (place, lat, lon) - generic, spread around one neutral region
PLACES = (
    ("Home", 52.5200, 13.4050),
    ("Office", 52.5008, 13.4380),
    ("Supermarket", 52.5120, 13.3890),
    ("Lake", 52.4350, 13.6430),
    ("Airport", 52.3667, 13.5033),
    ("Garden centre", 52.5560, 13.3250),
    ("Sports club", 52.4870, 13.3540),
)
CHARGERS = ("Home wallbox", "City charger", "Motorway fast charger", "Supermarket charger")
DRIVERS = ("Alex", "Sam")  # who drives the demo cars (made up); the first one is the usual driver
EV_KWH_PER_KM = 0.17  # what the electric demo car needs: the charges are made from the kilometres driven, so its consumption is believable
STATIONS = ("Example Fuel", "City Station", "Motorway Services", "Corner Pump")
EV_SKIP = ("Engine oil & filter", "Spark plugs", "Gearbox oil", "Timing belt")  # service items an electric car does not have


DEMO_TASKS = (
    ("Engine oil & filter", 15000, 12, "oil,öl,ölwechsel"),
    ("Brake fluid", None, 24, "brake fluid,bremsflüssigkeit"),
    ("Coolant", None, 60, "coolant,kühlmittel,kühlflüssigkeit"),
    ("Cabin air filter", 20000, 12, "cabin filter,innenraumfilter,pollenfilter"),
    ("Air filter", 30000, 24, "air filter,luftfilter"),
    ("Spark plugs", 60000, 48, "spark plug,zündkerze"),
    ("Gearbox oil", 60000, 60, "gearbox oil,getriebeöl,dsg"),
    ("Timing belt", 120000, 60, "timing belt,zahnriemen"),
    ("Battery check", None, 24, "battery,batterie"),
    ("Brake pads / discs", 40000, None, "brake pad,bremsbelag,bremsbeläge,bremsscheibe"),
)


def _recorded_drive(a: tuple, b: tuple, leave: datetime, dist_km: float, temper: float, seed: int) -> list[tuple[float, float, str]]:
    """The positions of a drive of ``dist_km`` kilometres from place ``a`` towards place ``b`` (a position every two seconds, as a phone would send them), with a
    speed that fits the ``temper`` of the drive: 0.6 is a calm driver, 1.0 a normal one, 1.6 a hard one. Its own random generator: the rest of the demo does not move."""
    rnd = random.Random(seed)
    north, east = (b[1] - a[1]) * 111_195, (b[2] - a[2]) * 111_195 * math.cos(math.radians(a[1]))
    length = math.hypot(north, east) or 1.0
    un, ue = north / length, east / length
    s = v = 0.0  # metres done, m/s now
    target, hold = 0.0, 0
    points = []
    for step in range(3000):
        if hold <= 0:  # a new aim every half minute or so: a stop at a light, a town road, a country road, a fast road
            target = rnd.choices((0.0, 11.0, 17.0, 24.0, 31.0), weights=(2, 3, 3, 3, 1.5 if temper > 1.1 else 0.7))[0] * min(
                1.2, 0.85 + temper * 0.2
            )
            hold = rnd.randint(8, 30)
        hold -= 1
        accel = temper * 1.5 * rnd.uniform(0.7, 1.15) * (1.5 if rnd.random() < 0.05 * temper else 1.0)
        brake = temper * 1.5 * rnd.uniform(0.9, 1.5) * (2.0 if rnd.random() < 0.04 * temper else 1.0)
        v = min(target, v + accel * 2) if v < target else max(target, v - brake * 2)
        if v > 1:
            v = max(0.0, v + rnd.gauss(0, 0.4))  # a foot is never quite still
        if s / 1000 > dist_km - 0.15:  # the last stretch: roll out and stop
            v = max(0.0, v - 1.2 * 2)
        s += v * 2
        weave = 140 * math.sin(s / 650.0) + 20 * math.sin(s / 80.0)  # the road is not straight: long curves and now and then a bend
        lat = a[1] + (s * un - weave * ue) / 111_195
        lon = a[2] + (s * ue + weave * un) / (111_195 * math.cos(math.radians(a[1])))
        points.append((lat, lon, (leave + timedelta(seconds=step * 2)).isoformat(timespec="seconds")))
        if s / 1000 >= dist_km - 0.01 and v == 0.0:
            break
    return points


def _d(days_ago: int) -> date:
    return summary.today() - timedelta(days=days_ago)


def _km_at(day: date) -> int:
    return round(START_KM + KM_PER_DAY * (DAYS - (summary.today() - day).days))


def _store(conn: sqlite3.Connection, vid: int, key: str, value: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
        (vid, key, value, (datetime.now(UTC) - timedelta(minutes=12)).isoformat(timespec="seconds")),
    )


def wallbox_live(conn: sqlite3.Connection, vid: int) -> None:
    """The electric demo car at its wallbox, two hours into a charge: what a wallbox integration of Home Assistant would bring (made up), an open charge with its
    power curve. Not part of ``create``: the pictures and the checks that want a wallbox card ask for it (tools/make_screenshots.py, tools/pagecheck.py)."""
    now = datetime.now(UTC)
    values = {
        "charge_state": "charging", "charging": "yes", "plugged": "yes", "charge_power_kw": "7.4", "battery_pct": "40", "charge_limit_pct": "80",
        "charge_session_kwh": "14.8", "charge_session_minutes": "125", "charge_voltage_v": "231", "charge_current_a": "10.7", "charge_phases": "3",
        "charge_current_limit_a": "16", "charge_total_kwh": "4225.2", "charge_temp_c": "31", "charge_mode": "Solar",
    }  # fmt: skip
    for key, value in values.items():
        conn.execute(
            "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
            (vid, key, value, (now - timedelta(seconds=40)).isoformat(timespec="seconds")),
        )
    conn.execute("DELETE FROM charge_sessions WHERE vehicle_id = ? AND ended IS NULL", (vid,))
    started = now - timedelta(minutes=125)
    sid = conn.execute(
        "INSERT INTO charge_sessions(vehicle_id, started, start_pct, end_pct, max_kw, energy_kwh, counter_start) VALUES(?,?,?,?,?,?,?)",
        (vid, started.isoformat(timespec="seconds"), 18, 40, 7.4, 14.8, 4210.4),
    ).lastrowid
    rnd = random.Random(3)  # noqa: S311 (a made-up curve, not a secret)
    for n in range(13):
        kw = (1.2, 3.4, 5.6, 7.1)[n] if n < 4 else round(7.3 + rnd.random() * 0.15, 2)
        conn.execute(
            "INSERT INTO charge_samples(session_id, at, kw) VALUES(?,?,?)",
            (sid, (started + timedelta(minutes=n * 10)).isoformat(timespec="seconds"), kw),
        )


def _wallbox_at_rest(conn: sqlite3.Connection, vid: int) -> None:
    """Every charging channel of a car that can be plugged in: what a wallbox says between two charges."""
    for key, value in (
        ("charge_state", "unplugged"),
        ("charge_minutes_left", "0"),
        ("charge_current_a", "0"),
        ("charge_voltage_v", "231"),
        ("charge_phases", "3"),
        ("charge_current_limit_a", "16"),
        ("charge_session_kwh", "14.8"),
        ("charge_session_minutes", "125"),
        ("charge_total_kwh", "4225.2"),
        ("charge_temp_c", "21"),
        ("charge_mode", "Solar"),
        ("charge_fault", ""),
    ):
        conn.execute(
            "INSERT OR IGNORE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
            (vid, key, value, datetime.now(UTC).isoformat(timespec="seconds")),
        )


def create(conn: sqlite3.Connection, electric: bool = False, phev: bool = False) -> int:
    """Insert the demo vehicle with data in every module and return its id. ``phev``: a plug-in hybrid - petrol AND electricity (kWh) from a socket."""
    rnd = random.Random(7)  # noqa: S311 (fixed seed: the demo looks the same every time, not a secret)
    today = summary.today()
    km_now = _km_at(today)

    vid = conn.execute(
        "INSERT INTO vehicles (name, make, model, variant, year, plate, vin, fuel_type, tank_l, color, notes, build_date, model_type, "
        "engine, power_kw, displacement_ccm, drivetrain, transmission, body_type, engine_code, gearbox_code, battery, paint_code, "
        "hsn, tsn, key_numbers) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            DEMO_NAME,
            "Example",
            "Tourer",
            "2.0 Diesel Comfort",
            today.year - 7,
            "AB-CD 123",
            "EXAMPL3DEMO000001",
            "diesel",
            55.0,
            "Grey metallic",
            "Demo vehicle with made-up data. Delete it any time.\nWiper blades 650/475 mm, H7 low beam, cabin filter F-1234",
            f"{today.year - 7}-03-14",
            "T5",
            "2.0 TDI",
            110,
            1968,
            "fwd",
            "dct",
            "wagon",
            "EX20D",
            "DCT7",
            "AGM 70 Ah, fitted 2 years ago",
            "GM7",
            "0000",
            "ABC",
            "2 keys, 1 spare in the drawer",
        ),
    ).lastrowid
    name = "Demo EV" if electric else ("Demo Hybrid" if phev else DEMO_NAME)
    if phev:
        conn.execute(
            "UPDATE vehicles SET name = ?, model = ?, variant = ?, plate = ?, vin = ?, fuel_type = 'petrol', fuel2_type = 'electric', tank_l = 40, battery_kwh = 14.1, "
            "engine = ?, power_kw = 160, displacement_ccm = 1498, engine_code = 'EX15H', gearbox_code = 'DHT6', drivetrain = 'fwd', transmission = 'dct', "
            "body_type = 'suv', plug_ac = 'type2', plug_dc = NULL, battery = ? WHERE id = ?",
            (
                name,
                "Hybra",
                "1.5 Plug-in Hybrid",
                "IJ-KL 789",
                "EXAMPL3DEMO000003",
                "1.5 petrol + electric motor",
                "AGM 60 Ah (03/2023)",
                vid,
            ),
        )
    if electric:
        conn.execute(
            "UPDATE vehicles SET name = ?, model = ?, variant = ?, plate = ?, vin = ?, fuel_type = 'electric', tank_l = NULL, battery_kwh = 64, "
            "engine = ?, power_kw = 150, displacement_ccm = NULL, engine_code = NULL, gearbox_code = NULL, drivetrain = 'rwd', "
            "transmission = 'automatic', body_type = 'hatchback', plug_ac = 'type2', plug_dc = 'ccs', battery = ? WHERE id = ?",
            (
                name,
                "Voltra",
                "64 kWh Long Range",
                "EF-GH 456",
                "EXAMPL3DEMO000002",
                "Electric motor 150 kW",
                "AGM 60 Ah (06/2022)",
                vid,
            ),
        )
    conn.execute("UPDATE vehicles SET slug = ? WHERE id = ?", (slugs.unique(conn, name, vid), vid))

    # odometer history: roughly monthly readings
    for days_ago in range(DAYS, 0, -30):
        summary.add_odometer(conn, vid, _km_at(_d(days_ago)), _d(days_ago).isoformat())
    summary.add_odometer(conn, vid, km_now)

    # fuel: a full tank about every 800 km (a plug-in hybrid: petrol about every 1000 km AND a charge - the second energy, in kWh - about every 3 days)
    if phev:
        for kind, every, low, high, p_low, p_high, places in (
            ("main", 1000 / KM_PER_DAY, 27, 36, 1.60, 1.78, STATIONS),
            ("second", 3.2, 6.5, 11.5, 0.27, 0.46, CHARGERS),
        ):
            day = _d(DAYS - 3)
            while day < today - timedelta(days=2):
                amount, price = round(rnd.uniform(low, high), 1), round(rnd.uniform(p_low, p_high), 3)
                conn.execute(
                    "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station, fuel_kind) VALUES(?,?,?,?,?,?,?,?,?)",
                    (vid, day.isoformat(), _km_at(day), amount, price, round(amount * price, 2), 1, rnd.choice(places), kind),
                )
                day += timedelta(days=max(1, round(every * rnd.uniform(0.85, 1.15))))
    day = _d(DAYS - 3)
    every_km = 250 if electric else 800  # a full tank about every 800 km, a charge about every 250 km
    before = _km_at(day) - every_km
    while day < today - timedelta(days=2 if electric else 25) and not phev:  # (the diesel stands at 12 %: its last full tank is weeks back)
        litres = round((_km_at(day) - before) * EV_KWH_PER_KM * rnd.uniform(0.92, 1.08) if electric else rnd.uniform(38, 50), 1)
        price = round(rnd.uniform(0.28, 0.55), 3) if electric else round(rnd.uniform(1.52, 1.78), 3)
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station) VALUES(?,?,?,?,?,?,?,?)",
            (vid, day.isoformat(), _km_at(day), litres, price, round(litres * price, 2), 1, rnd.choice(CHARGERS if electric else STATIONS)),
        )
        before = _km_at(day)
        day += timedelta(days=round(every_km / KM_PER_DAY * rnd.uniform(0.85, 1.15)))

    # service history
    for days_ago, title, shop, cost, notes in (
        (610, "Oil & filter service", "Example Garage", 189.90, "Oil 5W-30 and oil filter"),
        (420, "Inspection", "Example Garage", 349.00, "Brake system checked"),
        (300, "Brake pads front", "City Workshop", 276.50, "Pads and discs"),
        (200, "Tyre change", "City Workshop", 49.90, "Winter to summer"),
        (95, "Oil & filter service", "Example Garage", 205.40, "Cabin filter included"),
        (30, "Battery check", "City Workshop", 0.0, "All values fine"),
        (700, "First inspection", "Example Garage", 289.00, "Oil, filters, brake check"),
        (520, "Wiper blades", "Parts shop", 24.90, "Front pair"),
        (360, "Air conditioning service", "City Workshop", 95.00, "Refilled and cleaned"),
        (150, "Headlight bulb", "Example Garage", 38.50, "Left low beam"),
        (60, "Tyre pressure check", "City Workshop", 0.0, "Adjusted to the recommended values"),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO service(vehicle_id, date, odometer_km, title, workshop, cost, notes) VALUES(?,?,?,?,?,?,?)",
            (vid, d.isoformat(), _km_at(d), _say(title, electric), shop, cost or None, _say(notes, electric)),
        )

    # appointments: one overdue, one soon, one later, one done
    for kind, title, due, month_only, done in (
        ("other", "Tyre swap", today - timedelta(days=5), 0, 0),
        ("inspection", "Roadworthiness test", today + timedelta(days=19), 1, 0),
        ("service", "Annual service", today + timedelta(days=75), 0, 0),
        ("insurance", "Insurance renewal", today + timedelta(days=245), 0, 0),
        ("other", "Car wash and interior cleaning", today + timedelta(days=8), 0, 0),
        ("service", "Winter tyre swap", today + timedelta(days=190), 1, 0),
        ("insurance", "Insurance renewal (last year)", today - timedelta(days=120), 0, 1),
        ("inspection", "Emissions test", today - timedelta(days=200), 1, 1),
    ):
        conn.execute(
            "INSERT INTO appointments(vehicle_id, kind, title, due_date, month_only, done) VALUES(?,?,?,?,?,?)",
            (vid, kind, title, due.isoformat(), month_only, done),
        )

    # recurring tasks with different states (ok / soon / overdue)
    for title, km, months, keywords in DEMO_TASKS:
        conn.execute(
            "INSERT INTO tasks(vehicle_id, title, interval_km, interval_months, keywords) VALUES(?,?,?,?,?)",
            (vid, title, km, months, keywords),
        )
    states = {
        "Engine oil & filter": (95, 8),  # ok
        "Brake fluid": (780, 780),  # overdue by date
        "Coolant": (1800, 1800),  # due within a month (60 months)
        "Cabin air filter": (95, 95),
        "Air filter": (705, 705),  # due soon (24 months)
        "Spark plugs": None,
        "Gearbox oil": (900, 900),
        "Timing belt": None,
        "Battery check": (30, 30),
        "Brake pads / discs": (300, 300),
    }
    for title, state in states.items():
        if state is None or (electric and title in EV_SKIP):
            conn.execute("UPDATE tasks SET muted = 1 WHERE vehicle_id = ? AND title = ?", (vid, title))  # not applicable to this drivetrain
            continue
        d = _d(state[0])
        conn.execute(
            "UPDATE tasks SET last_date = ?, last_km = ? WHERE vehicle_id = ? AND title = ?",
            (d.isoformat(), _km_at(d), vid, title),
        )

    # modifications and parts
    for days_ago, title, cost, notes in (
        (500, "Roof rails", 240.0, "Fitted by me"),
        (260, "Dash camera", 119.0, "Hard-wired, SD card 64 GB"),
        (400, "Floor mats", 79.0, "All-weather, set of four"),
        (140, "Phone holder", 29.9, "Vent clip"),
        (45, "Tow bar", 690.0, "Detachable, fitted by the garage"),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO mods(vehicle_id, date, odometer_km, title, cost, notes) VALUES(?,?,?,?,?,?)",
            (vid, d.isoformat(), _km_at(d), title, cost, notes),
        )
    for days_ago, name, pn, maker, shop, qty, cost, installed in (
        (300, "Brake pads front", "BP-1042", "Example Parts", "Parts shop", 1, 74.90, 1),
        (95, "Oil filter", "OF-220", "Example Parts", "Parts shop", 2, 18.40, 1),
        (20, "Wiper blades", "WB-650", "Example Parts", "Online", 1, 24.90, 0),
        (150, "Headlight bulb H7", "HB-H7", "Example Parts", "Parts shop", 2, 16.80, 1),
        (520, "Cabin filter", "CF-1234", "Example Parts", "Online", 1, 21.50, 1),
        (360, "Air conditioning cleaner", "AC-77", "Example Parts", "Online", 1, 12.90, 1),
        (60, "Key fob battery", "KB-2032", "Example Parts", "Pharmacy", 2, 5.40, 1),
        (10, "Valve caps (set)", "VC-04", "Example Parts", "Online", 1, 6.20, 0),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO parts(vehicle_id, date, name, part_number, manufacturer, shop, quantity, cost, installed, installed_km) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                vid,
                d.isoformat(),
                _say(name, electric),
                _say(pn, electric),
                maker,
                shop,
                qty,
                cost,
                installed,
                _km_at(d) if installed else None,
            ),
        )

    # tyre sets
    summer, winter = _d(200), _d(200 + 180)
    conn.execute(
        "INSERT INTO tires(vehicle_id, name, season, size, dot, storage, mounted, mounted_date, mounted_km) VALUES(?,?,?,?,?,?,?,?,?)",
        (vid, "Summer set", "summer", "225/45 R17", "2423", "Garage shelf", 1, summer.isoformat(), _km_at(summer)),
    )
    conn.execute(
        "INSERT INTO tires(vehicle_id, name, season, size, dot, storage, mounted, mounted_date, mounted_km) VALUES(?,?,?,?,?,?,?,?,?)",
        (vid, "Winter set", "winter", "205/55 R16", "3921", "Cellar", 0, winter.isoformat(), _km_at(winter)),
    )
    conn.execute(
        "INSERT INTO tires(vehicle_id, name, season, size, dot, storage, mounted) VALUES(?,?,?,?,?,?,?)",
        (vid, "All-season set", "allseason", "225/45 R17", "1224", "Garage", 0),
    )  # every season that shows pressures has a set with a name

    # counters (tax year and a business-trip counter)
    year_start = date(today.year, 1, 1)
    conn.execute(
        "INSERT INTO counters(vehicle_id, name, kind, start_date, start_km) VALUES(?,?,?,?,?)",
        (vid, f"Tax {today.year}", "tax", year_start.isoformat(), _km_at(year_start)),
    )
    conn.execute(
        "INSERT INTO counters(vehicle_id, name, kind, start_date, start_km, end_date, end_km) VALUES(?,?,?,?,?,?,?)",
        (vid, "Summer holiday", "private", _d(150).isoformat(), _km_at(_d(150)), _d(136).isoformat(), _km_at(_d(136))),
    )

    # trips: the last weeks, three of them with a recorded track
    categories = ("commute", "commute", "private", "business", "private")
    day = today
    for n in range(40):
        a, b = rnd.sample(PLACES, 2)
        dist = round(
            rnd.uniform(6, 30), 1
        )  # (less than a day's kilometres: the counter of one drive never reaches back into the drive before)
        end_km = _km_at(day)
        start_km = end_km - round(dist)
        category = categories[n % len(categories)]
        trip_id = conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_km, end_km, start_place, end_place, category, purpose, "
            "source, distance_km) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                vid,
                day.isoformat(),
                "07:45",
                "08:30",
                start_km,
                end_km,
                a[0],
                b[0],
                category,
                "Client visit" if category == "business" else None,
                "gps" if n < 8 else "manual",
                dist,
            ),
        ).lastrowid
        if n < 8:
            leave = datetime.combine(day, time(7, 45), tzinfo=UTC)
            temper = (1.1, 1.25, 1.35, 1.1, 1.7, 1.3, 1.15, 1.25)[n]  # mostly calm, one hard drive: the driving style has something to say
            conn.executemany(
                "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
                [(trip_id, seq, lat, lon, ts) for seq, (lat, lon, ts) in enumerate(_recorded_drive(a, b, leave, dist, temper, 9000 + n))],
            )  # (with times: the speeds and the driving style can be worked out)
        day -= timedelta(days=rnd.choice((1, 2, 3, 4)))

    # live values, as a connector would deliver them. The two demo cars are set up so that every kind of message has something to say
    # (low tank / battery, a tyre too soft, a door or the boot open, a car warning, a service coming up, a trip that just ended).
    _store(conn, vid, "fuel_level", "16" if electric else ("48" if phev else "12"))
    _store(conn, vid, "range_km", "61" if electric else ("540" if phev else "85"))
    _store(conn, vid, "fuel_amount", "10.2" if electric else ("19.2" if phev else "6.6"))
    if electric:
        _store(conn, vid, "battery_pct", "16")
        _store(conn, vid, "plugged", "no")
        _store(conn, vid, "charging", "no")
        _store(conn, vid, "charge_power_kw", "0")
        _store(conn, vid, "charge_limit_pct", "80")
        _store(conn, vid, "target_temp_c", "21")
        _store(conn, vid, "climate_on", "no")
    elif phev:
        _store(conn, vid, "battery_pct", "72")  # the high-voltage battery: the second tank
        _store(conn, vid, "electric_range_km", "38")  # the range on the battery alone
        _store(conn, vid, "consumption_kwh", "14.2")  # the electric consumption of the trip computer (the fuel's is "consumption")
        _store(conn, vid, "plugged", "no")
        _store(conn, vid, "charging", "no")
        _store(conn, vid, "charge_power_kw", "0")
        _store(conn, vid, "charge_limit_pct", "100")
        _store(conn, vid, "oil_level_pct", "70")
        _store(conn, vid, "oil_temp_c", "21")
        _store(conn, vid, "gearbox_oil_temp_c", "21")
        _store(conn, vid, "clutch_temp_c", "21")
        _store(conn, vid, "gear", "0")
        _store(conn, vid, "engine_rpm", "0")
        _store(conn, vid, "boost_bar", "0")
        _store(conn, vid, "rail_pressure_bar", "0")
        _store(conn, vid, "air_mass_g_s", "0")
        _store(conn, vid, "exhaust_temp_c", "23")
        _store(conn, vid, "coolant_temp_c", "22")
        _store(conn, vid, "oil_warning", "no")
    else:
        _store(conn, vid, "adblue_level_pct", "38")
        _store(conn, vid, "adblue_range_km", "2400")
        _store(conn, vid, "additive_level_pct", "45")
        _store(
            conn, vid, "dpf_soot_g", "15.8"
        )  # the soot filter of the demo diesel (the figures of a real drive: a car that burnt its filter clean 170 km ago)
        _store(conn, vid, "dpf_regen_km_since", "169.7")
        _store(conn, vid, "dpf_regen_h_since", "3.6")
        _store(conn, vid, "dpf_regen_aborted", "0")
        _store(conn, vid, "oil_ash_g", "4.7")
        _store(conn, vid, "dpf_soot_warn_g", "40")  # the limits the car itself reports for its filter
        _store(conn, vid, "dpf_soot_max_g", "50")
        _store(conn, vid, "oil_ash_max_g", "80")
        _store(conn, vid, "nox_ppm", "0")
        _store(conn, vid, "dpf_temp_before_c", "22")
        _store(conn, vid, "dpf_temp_after_c", "22")
        _store(conn, vid, "dpf_pressure_hpa", "0")
        _store(conn, vid, "dpf_regen_l_since", "9.8")
        _store(conn, vid, "oil_level_pct", "70")
        _store(conn, vid, "oil_temp_c", "21")
        _store(conn, vid, "gearbox_oil_temp_c", "21")
        _store(conn, vid, "clutch_temp_c", "21")
        _store(conn, vid, "gear", "0")
        _store(conn, vid, "engine_rpm", "0")
        _store(conn, vid, "boost_bar", "0")
        _store(conn, vid, "rail_pressure_bar", "0")
        _store(conn, vid, "air_mass_g_s", "0")
        _store(conn, vid, "exhaust_temp_c", "23")
        _store(conn, vid, "coolant_temp_c", "22")
        _store(conn, vid, "oil_warning", "no")
    _store(conn, vid, "position", "52.512000,13.389000")
    _store(conn, vid, "place", "Example town")
    _store(conn, vid, "street", STREETS["Home"])
    _store(conn, vid, "heading_deg", "135")
    _store(conn, vid, "speed_kmh", "0")
    _store(conn, vid, "speed_limit_kmh", "50")
    _store(conn, vid, "driver", "Alex")
    _store(conn, vid, "outside_temp_c", "7.5")
    _store(conn, vid, "cabin_temp_c", "14")
    _store(conn, vid, "battery_12v_v", "12.6")
    _store(conn, vid, "battery_12v_pct", "86")
    for back, (volts, pct) in enumerate(((12.6, 86), (12.5, 82), (12.6, 85), (12.3, 71), (12.4, 77), (12.6, 84), (12.7, 88))):  # the last seven days
        conn.execute(
            "INSERT OR REPLACE INTO battery12_days(vehicle_id, day, volts, pct) VALUES(?,?,?,?)",
            (vid, (date.today() - timedelta(days=back)).isoformat(), volts, pct),
        )
    _store(conn, vid, "washer_low", "no")  # every car: the washer fluid is fine, the brake pads are fine
    _store(conn, vid, "brake_pad_warning", "no")
    _store(conn, vid, "coolant_low", "no")
    _store(conn, vid, "brake_fluid_low", "no")
    _store(conn, vid, "consumption", "16.8" if electric else ("2.6" if phev else "5.4"))
    _store(conn, vid, "parking_brake", "yes")
    _store(conn, vid, "alarm_state", "armed")
    _store(conn, vid, "service_due_days", "25" if electric else "12")
    if not electric:
        _store(conn, vid, "service_due_km", "850")
    _store(conn, vid, "measured_at", (datetime.now(UTC) - timedelta(minutes=12)).isoformat(timespec="seconds"))
    _store(conn, vid, "vin", "EXAMPL3DEMO000002" if electric else ("EXAMPL3DEMO000003" if phev else "EXAMPL3DEMO000001"))
    if electric:
        _store(conn, vid, "charge_minutes_left", "0")
        _store(conn, vid, "charge_state", "unplugged")
    else:
        _store(conn, vid, "oil_change_due_days", "85")
        _store(conn, vid, "oil_change_due_km", "4200")
        _store(conn, vid, "climate_on", "no")
        _store(conn, vid, "target_temp_c", "21")
    _store(conn, vid, "locked", "locked")
    _store(conn, vid, "ignition", "off")
    _store(conn, vid, "car.diag.state", "closed")
    _store(conn, vid, "car.diag.adapter", "ELM327 v2.3")
    _store(conn, vid, "car.diag.address", "plug.example.com")
    _store(conn, vid, "car.diag.firmware", "1.4")
    _store(conn, vid, "car.diag.protocol", "CAN 500")
    _store(conn, vid, "car.diag.error", "no answer from the plug")
    _store(conn, vid, "lights", json.dumps({"low_beam": False, "high_beam": False, "hazard": False, "parking": False, "fog": False}))
    _store(
        conn,
        vid,
        "doors",
        json.dumps(
            {
                "front_left": False,
                "front_right": False,
                "rear_left": False,
                "rear_right": electric,
                "trunk": not electric,
                "hood": False,
            }
        ),
    )
    _store(
        conn,
        vid,
        "windows",
        json.dumps(
            {
                "front_left": False,
                "front_right": False,
                "rear_left": False,
                "rear_right": not electric,
                **({"sunroof": False} if electric else {}),  # the electric car has a glass roof, the diesel does not
            }
        ),
    )
    _store(conn, vid, "warnings", json.dumps({"software": "Software update available"} if electric else {"washer": "Washer fluid low"}))
    # one tyre clearly too soft (more than 0.3 bar under the recommendation): the tyre message fires
    _store(
        conn,
        vid,
        "tyre_pressure_bar",
        json.dumps({"fl": 2.4, "fr": 2.0, "rl": 2.6, "rr": 2.5} if electric else {"fl": 2.4, "fr": 2.4, "rl": 2.1, "rr": 2.5}),
    )
    # the rest of the vehicle data, so no field of the demo is empty
    conn.execute(
        "UPDATE vehicles SET first_reg = ?, seats = 5, gross_weight_kg = ?, oil_spec = ?, oil_l = ? WHERE id = ?",
        (
            "2022-06-15" if electric else "2021-03-10",
            2150 if electric else 1950,
            None if electric else "5W-30 (ACEA C3)",
            None if electric else 4.3,
            vid,
        ),
    )
    for season, front, rear in (("summer", 2.4, 2.6), ("winter", 2.6, 2.8), ("allseason", 2.5, 2.7)):
        conn.execute("INSERT INTO tire_pressure(vehicle_id, season, front_bar, rear_bar) VALUES (?,?,?,?)", (vid, season, front, rear))
    conn.execute(
        "UPDATE tire_pressure SET load_front_bar = ROUND(front_bar + 0.3, 1), load_rear_bar = ROUND(rear_bar + 0.4, 1) WHERE vehicle_id = ?",
        (vid,),
    )
    conn.execute(
        "UPDATE tires SET rear_size = '255/40 R18 99Y' WHERE vehicle_id = ? AND season = 'summer'",
        (vid,),
    )
    _equipment(conn, vid, electric)
    _more_history(conn, vid, electric)
    _documents(conn, vid, electric)
    _fixed_costs(conn, vid)
    _manual(conn, vid, electric)
    _photos(conn, vid)
    _summaries_events_logs(conn, vid, electric, rnd, phev)
    _scans(conn, vid, electric)
    if electric or phev:
        _wallbox_at_rest(conn, vid)
        _charging(conn, vid, rnd, phev=phev)
        _last_charge(conn, vid)
    _icon(vid)
    return vid


def dress(conn: sqlite3.Connection, vid: int, electric: bool = False, phev: bool = False) -> None:
    """What the demo cars of "Just have a look" have on top (tools/make_demo_vehicles.py): drivers, streets, own place names, contracts, appointments that come
    again, notes on fill-ups and - the diesel - the regenerations seen. Not part of ``create``, like ``wallbox_live``: the tests start from the plain car."""
    _drivers(conn, vid)
    _names_and_places(conn, vid)
    _contracts(conn, vid, electric)
    _repeating(conn, vid)
    _fill_notes(conn, vid)
    if not electric and not phev:
        _regenerations(conn, vid)


def _drivers(conn: sqlite3.Connection, vid: int) -> None:
    """Who drove, a stop on the way with the streets of both ends on two drives, and one drive past midnight."""
    drives = conn.execute("SELECT id, date, start_place, end_place FROM trips WHERE vehicle_id = ? ORDER BY id", (vid,)).fetchall()
    for n, row in enumerate(drives):
        conn.execute("UPDATE trips SET driver = ? WHERE id = ?", (DRIVERS[1] if n % 4 == 2 else DRIVERS[0], row["id"]))
        if n in (2, 9):
            stop = next(p[0] for p in PLACES if p[0] not in (row["start_place"], row["end_place"]))
            conn.execute(
                "UPDATE trips SET via = ?, start_street = ?, end_street = ? WHERE id = ?",
                (stop, STREETS[row["start_place"]], STREETS[row["end_place"]], row["id"]),
            )
        if n == 12:
            conn.execute(
                "UPDATE trips SET start_time = '23:40', end_time = '00:25', end_date = ? WHERE id = ?",
                ((date.fromisoformat(row["date"]) + timedelta(days=1)).isoformat(), row["id"]),
            )


def _icon(vid: int) -> None:
    """The demo car's own icon (home screen, More): its picture on a dark tile. Only demo cars get one."""
    import io
    from pathlib import Path

    from PIL import Image

    from carassistant import appicon

    car = Image.open(
        Path(__file__).resolve().parent.parent / "carassistant" / "app" / "carassistant" / "static" / "car-default.webp"
    ).convert("RGBA")
    side = 1024  # the largest an icon can be (the app keeps at most 1024 px); the picture goes in at its own pixel size, never scaled up
    tile = Image.new("RGBA", (side, side), (13, 16, 22, 255))
    if car.width > side:
        car = car.resize((side, round(car.height * side / car.width)), Image.LANCZOS)
    tile.alpha_composite(car, ((side - car.width) // 2, (side - car.height) // 2))
    buf = io.BytesIO()
    tile.convert("RGB").save(buf, "PNG")
    appicon.save_custom(buf.getvalue(), vid)


def _more_history(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    """More to look at in the lists: older and smaller entries in service, parts, modifications and appointments."""
    for days_ago, title, shop, cost, notes in (
        (640, "Tyre rotation", "City Workshop", 29.90, "Front to rear"),
        (560, "Coolant top-up", "Example Garage", 14.50, "0.5 l"),
        (470, "Software update", "Example Garage", 0.0, "Control units updated"),
        (240, "Wheel alignment", "City Workshop", 69.00, "Both axles"),
        (120, "Windscreen chip repair", "Glass Service", 59.00, "Small chip, repaired in 30 minutes"),
        (15, "Washer fluid refill", "Self", 0.0, "Winter mix"),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO service(vehicle_id, date, odometer_km, title, workshop, cost, notes) VALUES(?,?,?,?,?,?,?)",
            (vid, d.isoformat(), _km_at(d), title, shop, cost or None, notes),
        )
    for days_ago, name, pn, maker, shop, qty, cost, installed in (
        (240, "Alignment shims", "AS-12", "Example Parts", "Parts shop", 4, 3.20, 1),
        (200, "Valve stems", "VS-55", "Example Parts", "Online", 4, 2.80, 1),
        (90, "Wiper washer nozzles", "WN-02", "Example Parts", "Online", 2, 7.40, 0),
        (35, "Bulb set H7 + W5W", "BS-770", "Example Parts", "Parts shop", 1, 19.90, 0),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO parts(vehicle_id, date, name, part_number, manufacturer, shop, quantity, cost, installed, installed_km) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (vid, d.isoformat(), name, pn, maker, shop, qty, cost, installed, _km_at(d) if installed else None),
        )
    for days_ago, title, cost, notes in (
        (320, "Mudflaps", 39.0, "Front and rear"),
        (210, "Cargo net", 24.5, "Boot, four hooks"),
        (75, "USB-C charging port", 18.0, "Fitted in the centre console"),
    ):
        d = _d(days_ago)
        conn.execute(
            "INSERT INTO mods(vehicle_id, date, odometer_km, title, cost, notes) VALUES(?,?,?,?,?,?)",
            (vid, d.isoformat(), _km_at(d), title, cost, notes),
        )
    today = summary.today()
    for kind, title, due, month_only, done in (
        ("insurance", "Roadside assistance renewal", today + timedelta(days=305), 0, 0),
        ("other", "Wheel alignment check", today + timedelta(days=100), 0, 0),
        ("tax", "Vehicle tax", today + timedelta(days=330), 0, 0),
        ("other", "Software update (garage)", today - timedelta(days=40), 0, 1),
    ):
        conn.execute(
            "INSERT INTO appointments(vehicle_id, kind, title, due_date, month_only, done) VALUES(?,?,?,?,?,?)",
            (vid, kind, title, due.isoformat(), month_only, done),
        )


def _pdf(lines: list[str]) -> bytes:
    """A one-page PDF with a few lines of text - small, valid, without any library (plain ASCII)."""

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 12 Tf 56 770 Td 18 TL " + " ".join(f"({esc(line)}) Tj T*" for line in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    return out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


def _documents(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    """Papers as small real PDFs in the folder Documents of the explorer (the invoices too: the Costs only READ a paper, whoever keeps one puts it there)."""
    import io

    from carassistant import docfiles, filestore

    plate = "EF-GH 456" if electric else "AB-CD 123"
    papers = [  # (title, lines)
        ("Registration certificate (example)", [
            "Registration certificate - example", f"Plate: {plate}", "Holder: Example Owner, 1 Example Street", "Make / model: Example Tourer"]),
        ("Insurance policy (example)", [
            "Insurance policy - example", "Comprehensive cover, excess 300", "Annual premium: 612.00 EUR", "No-claims class: SF 12"]),
        ("Roadworthiness report (example)", [
            "Roadworthiness report - example", "Result: passed, no defects", "Next inspection due in about three weeks"]),
        ("Invoice oil service (example)", ["Invoice - example", "Example Garage", "Oil and filter service", "Total: 205.40 EUR"]),
        ("Invoice brake pads (example)", ["Invoice - example", "City Workshop", "Brake pads and discs, front axle", "Total: 276.50 EUR"]),
        ("Invoice tyre change (example)", ["Invoice - example", "City Workshop", "Tyre change, four wheels", "Total: 49.90 EUR"]),
        ("Quick guide (example)", [
            "Quick guide - example vehicle", "Start: press the brake and the start button.", "Service: every 15,000 km or once a year."]),
        ("Warranty card (example)", ["Warranty card - example", "Two years from the first registration"]),
    ]  # fmt: skip
    for title, lines in papers:
        tmp, size, digest = filestore.receive(vid, io.BytesIO(_pdf([_say(line, electric) for line in lines])))
        filestore.place(conn, vid, docfiles.folder_id(conn, vid), _say(title, electric) + ".pdf", tmp, size, digest)
    _files(conn, vid)


def _files(conn: sqlite3.Connection, vid: int) -> None:
    """A few made-up files in folders of their own next to the papers (the page Files): a diagnostics folder with a text report and a log, a photo folder, a note."""
    import io

    def put(folder: int | None, name: str, text: str) -> None:
        tmp, size, digest = filestore.receive(vid, io.BytesIO(text.encode("utf-8")))
        filestore.place(conn, vid, folder, name, tmp, size, digest)

    scans = filestore.ensure_path(conn, vid, None, ["Diagnostics", "Scans"])
    put(scans, "scan-report.txt", "Example scan report\nControl unit 01: no fault found\nControl unit 08: no fault found\n")
    put(scans, "drive-log-example.csv", "Time,Speed,Boost\n0.0,0,1.0\n0.5,32,1.3\n1.0,58,1.5\n")
    put(None, "notes.txt", "Example notes about the car.\n")
    _trip_photo(conn, vid, filestore.ensure_path(conn, vid, None, ["Photos", "Trips"]))


def _trip_photo(conn: sqlite3.Connection, vid: int, folder: int) -> None:
    """A made-up picture of an outing (sky, hills, a road) in the folder of the trip photos."""
    import io

    from PIL import Image, ImageDraw

    image = Image.new("RGB", (640, 400), (120, 170, 220))
    draw = ImageDraw.Draw(image)
    draw.ellipse((480, 50, 550, 120), fill=(250, 220, 120))
    draw.polygon(((0, 260), (170, 150), (340, 270)), fill=(70, 120, 90))
    draw.polygon(((200, 280), (430, 140), (640, 280)), fill=(55, 100, 75))
    draw.rectangle((0, 260, 640, 400), fill=(80, 140, 80))
    draw.polygon(((250, 400), (310, 260), (340, 260), (430, 400)), fill=(70, 72, 80))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=80)
    out.seek(0)
    tmp, size, digest = filestore.receive(vid, out)
    filestore.place(conn, vid, folder, "lake-outing.jpg", tmp, size, digest)


def _fixed_costs(conn: sqlite3.Connection, vid: int) -> None:
    """The costs that come round by themselves: tax, insurance, parking, a club, a toll sticker - one of them already ended."""
    for title, kind, cost, every, start, end, notes in (
        ("Vehicle tax", "tax", 168.0, "year", _d(400), None, "Paid by direct debit"),
        ("Insurance", "insurance", 612.0, "year", _d(120), None, "Comprehensive cover"),
        ("Previous insurance", "insurance", 548.0, "year", _d(900), _d(121), "Until the change of provider"),
        ("Residents' parking permit", "parking", 30.7, "year", _d(200), None, ""),
        ("Garage space", "parking", 85.0, "month", _d(540), None, "Rent, paid monthly"),
        ("Roadside assistance club", "club", 59.0, "year", _d(60), None, "Membership"),
        ("Toll sticker", "toll", 96.0, "year", _d(300), None, "Neighbouring country"),
    ):
        conn.execute(
            "INSERT INTO fixed_costs(vehicle_id, title, cost_kind, cost, every, start_date, end_date, notes) VALUES(?,?,?,?,?,?,?,?)",
            (vid, title, kind, cost, every, start.isoformat(), end.isoformat() if end else None, notes),
        )


MANUAL = """# Getting started
## Starting and stopping
Press the brake pedal and the start button. The instruments light up and the car is ready to drive. To stop, bring the car to a standstill, apply the parking brake and press the start button once.

## Seats and mirrors
Adjust the seat first, then the mirrors, then the steering wheel. Check that you can reach every pedal and see the whole rear window.

# Driving
## Gears and the parking brake
Select D to drive and R to reverse. The parking brake releases itself when you pull away; apply it by pulling the switch.

## Driver assistance
The assistance systems help, they do not drive for you. Keep your hands on the wheel and watch the road at all times.

# Tyres and wheels
## Tyre pressure
Check the pressure once a month on cold tyres. The recommended values are on the door pillar and in the Car Assistant page Tyres.

## Changing a wheel
Use the jack points marked on the sill. Loosen the bolts before lifting the car and tighten them crosswise afterwards.

# Care and service
## Fluids
Check oil, coolant and washer fluid regularly. Use only fluids that match the specification in the vehicle data.

## Service intervals
Service every 15,000 km or once a year, whichever comes first. Brake fluid every two years.

# In an emergency
## Fuses and bulbs
The fuse box is under the dashboard on the driver's side. Replace a blown fuse only with one of the same rating.

## Breakdown
Switch on the hazard lights, put on a high-visibility vest, set up the warning triangle and call your breakdown service.
"""


def _manual(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    """A short made-up manual, imported the way a person imports a file: chapters, pages, search."""
    from carassistant import manual

    text = MANUAL.replace(
        "Press the brake pedal and the start button.",
        "Press the brake pedal and the power button." if electric else "Press the brake pedal and the start button.",
    )
    manual.import_file(conn, vid, "Quick guide (example).md", text.encode("utf-8"))


def _photos(conn: sqlite3.Connection, vid: int) -> None:
    """Three made-up pictures in the gallery (not chosen for the dashboard, which keeps its own picture): the car, the car in blue, a dashboard of gauges."""
    from PIL import Image, ImageDraw, ImageEnhance

    from carassistant import media

    car = Image.open(
        Path(__file__).resolve().parent.parent / "carassistant" / "app" / "carassistant" / "static" / "car-default.webp"
    ).convert("RGBA")
    car.thumbnail((560, 360))

    def tile(background: tuple[int, int, int]) -> Image.Image:
        image = Image.new("RGB", (640, 400), background)
        image.paste(car, ((640 - car.width) // 2, (400 - car.height) // 2), car)
        return image

    blue = ImageEnhance.Color(tile((14, 22, 40))).enhance(0.6)
    dash = Image.new("RGB", (640, 400), (16, 18, 24))
    draw = ImageDraw.Draw(dash)
    for cx in (200, 440):
        draw.ellipse((cx - 110, 90, cx + 110, 310), outline=(226, 0, 26), width=6)
        draw.ellipse((cx - 8, 192, cx + 8, 208), fill=(235, 236, 240))
        draw.line((cx, 200, cx + 70, 140), fill=(235, 236, 240), width=5)
    folder = media.folder(vid)
    for image in (tile((20, 24, 32)), blue, dash):
        name = f"{secrets.token_hex(8)}.jpg"
        image.save(folder / name, "JPEG", quality=78)
        conn.execute(
            "INSERT INTO vehicle_media(vehicle_id, kind, file, mime, size, created_at) VALUES(?,?,?,?,?,?)",
            (vid, "photo", name, "image/jpeg", (folder / name).stat().st_size, datetime.now(UTC).isoformat(timespec="seconds")),
        )


def _summaries_events_logs(conn: sqlite3.Connection, vid: int, electric: bool, rnd: random.Random, phev: bool = False) -> None:
    """Trip summaries, the events a plugin reported and the lines of its log - what the plugin pages and the activity lists show. A plug-in hybrid's trip computer
    says two consumptions: the fuel's (little: it drives on electricity first) and the electric one."""
    now = datetime.now(UTC)
    for n in range(12):
        day = datetime.combine(summary.today() - timedelta(days=n), time(8, 30), tzinfo=UTC)
        kwh = round(rnd.uniform(9, 17), 1) if phev else None
        conn.execute(
            "INSERT INTO trip_summaries(vehicle_id, ts, distance_km, consumption, consumption_kwh, avg_kmh, minutes) VALUES(?,?,?,?,?,?,?)",
            (
                vid,
                day.isoformat(timespec="seconds"),
                round(rnd.uniform(6, 48), 1),
                round(rnd.uniform(15, 19) if electric else rnd.uniform(1.2, 3.4) if phev else rnd.uniform(4.8, 6.4), 1),
                kwh,
                round(rnd.uniform(24, 61)),
                rnd.choice((22, 31, 38, 45, 52)),
            ),
        )
    home, office = PLACES[0], PLACES[1]
    for n in range(14):
        day = summary.today() - timedelta(days=n)
        for kind, text, at, place in (
            ("ignition_on", "Ignition on", time(7, 45), home),
            ("door_open", "Door opened", time(7, 44), home),
            ("ignition_off", "Ignition off", time(8, 30), office),
            ("ignition_on", "Ignition on", time(17, 30), office),
            ("ignition_off", "Ignition off", time(18, 15), home),
        ):
            conn.execute(
                "INSERT INTO vehicle_events(vehicle_id, ts, type, text, value, lat, lon) VALUES(?,?,?,?,?,?,?)",
                (vid, datetime.combine(day, at, tzinfo=UTC).isoformat(timespec="seconds"), kind, text, None, place[1], place[2]),
            )
    if electric:
        for n in range(7, 22, 5):  # (the charges of the last weeks)
            started = datetime.combine(summary.today() - timedelta(days=n), time(19, 0), tzinfo=UTC)
            conn.execute(
                "INSERT INTO vehicle_events(vehicle_id, ts, type, text, value, lat, lon) VALUES(?,?,?,?,?,?,?)",
                (vid, started.isoformat(timespec="seconds"), "charge_start", "Charging started", 7.4, home[1], home[2]),
            )
    lines = (
        ("info", "Report accepted: position, speed, doors"),
        ("info", "Report accepted: fuel level, range"),
        ("info", "Trip recorded: Home to Office, 24.5 km"),
        ("warn", "Tyre pressure low: rear left 2.1 bar"),
        ("info", "Report accepted: windows, lights"),
        ("error", "Request timed out, trying again in 30 s"),
        ("info", "Connection restored"),
        ("info", "Report accepted: battery 12 V, outside temperature"),
        ("warn", "Washer fluid low"),
        ("info", "Report accepted: service due in 12 days"),
    )
    for n in range(24):
        level, message = lines[n % len(lines)]
        at = now - timedelta(minutes=17 * n + 3)
        conn.execute(
            "INSERT INTO vehicle_logs(vehicle_id, ts, level, source, message, addon_id, added) VALUES(?,?,?,?,?,?,?)",
            (vid, at.isoformat(timespec="seconds"), level, "plugin", message, "demo-connector", at.isoformat(timespec="seconds")),
        )


def _scans(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    """Two diagnostic scans the demo plugin delivered (scans.py): the first finds a few codes, the second - after a visit to the garage - fewer and new ones.
    Most codes come WITHOUT a text on purpose: the app explains them itself (faultcodes.py); one code is a code of a manufacturer (made up), which the app
    shows with its code and area only; one carries a fault type as its text, the way a plug-in adds it."""
    now = datetime.now(UTC)
    drive = "Drive" if electric else "Engine"
    facts = {  # what the demo plugin read from each control unit (made up)
        "01": {
            "model": "EX-DRV 400" if electric else "EX-ECM 4200",
            "part_number": "EX 906 018 A",
            "software": "SW 0042",
            "hardware": "HW 03",
            "odx": "EX_ECU_0042",
            "protocol": "CAN 500 kbit/s",
        },
        "03": {
            "model": "EX-ABS 21",
            "part_number": "EX 614 517 C",
            "software": "SW 0310",
            "hardware": "HW 01",
            "odx": "EX_ABS_0310",
            "protocol": "CAN 500 kbit/s",
        },
        "08": {
            "model": "EX-CLM 7",
            "part_number": "EX 907 044 B",
            "software": "SW 1105",
            "hardware": "HW 02",
            "odx": "EX_CLM_1105",
            "protocol": "CAN 500 kbit/s",
        },
        "17": {
            "model": "EX-CLU 9",
            "part_number": "EX 920 880 D",
            "software": "SW 0714",
            "hardware": "HW 05",
            "odx": "EX_CLU_0714",
            "protocol": "CAN 500 kbit/s",
        },
    }
    for days, units in (
        (
            23,
            [
                {
                    "id": "01",
                    "name": drive,
                    "codes": [
                        {"code": "P0A80" if electric else "P0420", "status": "permanent", "count": 4},
                        {
                            "code": "P0AFA" if electric else "P0171",
                            "text": "Voltage 11.9 V" if electric else "Fuel trim +22 %",
                            "status": "stored",
                            "freeze": {"voltage_v": 11.9, "speed_kmh": 0}
                            if electric
                            else {"rpm": 2050, "coolant_temp_c": 86, "load_pct": 41},
                        },
                    ],
                },
                {"id": "03", "name": "Brakes", "codes": [{"code": "C0035", "status": "stored"}]},
                {"id": "08", "name": "Climate", "codes": []},
                {"id": "17", "name": "Instruments", "codes": []},
            ],
        ),
        (
            3,
            [
                {
                    "id": "01",
                    "name": drive,
                    "codes": [
                        {
                            "code": "P0A80" if electric else "P0171",
                            "text": "" if electric else "Fuel trim +25 %",
                            "status": "pending",
                            "count": 2,
                            "freeze": {"voltage_v": 12.1, "speed_kmh": 0}
                            if electric
                            else {"rpm": 2210, "coolant_temp_c": 91, "load_pct": 38, "speed_kmh": 82},
                        },
                        {"code": "P0AA6" if electric else "P0300", "status": "sporadic", "count": 5},
                        {
                            "code": "P1A2B-00",
                            "status": "stored",
                        },  # a code of a manufacturer (made up): the app shows its code and area, nothing guessed
                    ],
                },
                {"id": "03", "name": "Brakes", "codes": []},
                {"id": "08", "name": "Climate", "codes": []},
                {"id": "17", "name": "Instruments", "codes": [{"code": "U0121-87", "status": "sporadic", "count": 1}]},
            ],
        ),
    ):
        when = (now - timedelta(days=days, hours=2)).isoformat(timespec="seconds")
        for unit in units:
            unit["info"] = facts[unit["id"]]
        scans.ingest(
            conn,
            vid,
            {
                "ts": when,
                "odometer_km": _km_at(summary.today() - timedelta(days=days)),
                "units": units,
                "values": {"battery_12v_v": 12.6, "rpm": 0, "coolant_temp_c": 24},
            },
            "Demo connector",
        )


def _charging(conn: sqlite3.Connection, vid: int, rnd: random.Random, phev: bool = False) -> None:
    """A history of charging sessions of the electric car: AC at home and on the road, a few fast charges, each with the power curve the wallbox reported.
    A plug-in hybrid (``phev``): a small battery, AC only."""
    counter = 3900.0
    battery_kwh = 14.1 if phev else 64
    # every charge of the car is booked as an entry of the log, as the detection of the app does it (the entry says what it cost, the session what the car saw):
    # for the time of the sessions they replace what the log had made up before
    window = (summary.today() - timedelta(days=102)).isoformat()
    conn.execute("DELETE FROM fuel WHERE vehicle_id = ? AND date >= ?" + (" AND fuel_kind = 'second'" if phev else ""), (vid, window))
    last = conn.execute("SELECT MAX(odometer_km) AS km FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()["km"]
    level, before = (
        100,
        last,
    )  # the electric car: what is left in the battery and the counter at the last charge (the one before these sessions filled it)
    for n in range(30 if phev else 20):
        jitter = rnd.choice((0, 1, 2))
        day = summary.today() - timedelta(days=100 - n * 3 - jitter if phev else 7 + (19 - n) * 5 - (jitter if n < 19 else 0))
        fast = n % 5 == 4 and n < 19 and not phev
        public = n % 3 == 2 and not fast
        if phev:
            start_pct, end_pct = rnd.randint(0, 25), 100
        else:  # from where the drives since the last charge left it, up to 80 % - every other time up to 100 %
            start_pct = max(5, round(level - (_km_at(day) - before) * EV_KWH_PER_KM / battery_kwh * 100))
            end_pct = 80 if fast or n % 2 else 100
            level, before = end_pct, _km_at(day)
        energy = round((end_pct - start_pct) / 100 * battery_kwh * 0.95, 1)
        max_kw = rnd.choice((62.0, 75.0, 92.0)) if fast else ((3.7 if not public else 7.4) if phev else (11.0 if public else 7.4))
        minutes = round(energy / (max_kw * (0.6 if fast else 0.95)) * 60)
        started = datetime.combine(day, time(19, 10) if not fast else time(13, 20), tzinfo=UTC)
        sid = conn.execute(
            "INSERT INTO charge_sessions(vehicle_id, started, ended, start_pct, end_pct, max_kw, odometer_km, energy_kwh, counter_start) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                vid,
                started.isoformat(timespec="seconds"),
                (started + timedelta(minutes=minutes)).isoformat(timespec="seconds"),
                start_pct,
                end_pct,
                max_kw,
                _km_at(day),
                energy,
                None if fast or public else round(counter, 1),
            ),
        ).lastrowid
        if not (fast or public):
            counter += energy
        away = fast or public
        price = round(rnd.uniform(0.29, 0.55) if away else rnd.uniform(0.27, 0.34), 3)
        booked = (vid, day.isoformat(), _km_at(day), energy, price, round(energy * price, 2), 1 if end_pct >= 95 else 0)
        station = "Motorway fast charger" if fast else (rnd.choice(("City charger", "Supermarket charger")) if away else "Home wallbox")
        if phev:  # the electricity of a plug-in hybrid is its second energy
            entry = conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station, fuel_kind) VALUES(?,?,?,?,?,?,?,?,'second')",
                (*booked, station),
            ).lastrowid
        else:
            entry = conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station) VALUES(?,?,?,?,?,?,?,?)",
                (*booked, station),
            ).lastrowid
        conn.execute("UPDATE charge_sessions SET fuel_id = ? WHERE id = ?", (entry, sid))
        curve = (0.55, 0.9, 1.0, 1.0, 0.85, 0.65, 0.45, 0.3) if fast else (0.7, 0.98, 1.0, 1.0, 1.0, 0.99, 0.98, 0.5)
        for i, share in enumerate(curve):
            conn.execute(
                "INSERT INTO charge_samples(session_id, at, kw) VALUES(?,?,?)",
                (
                    sid,
                    (started + timedelta(minutes=minutes * i / (len(curve) - 1))).isoformat(timespec="seconds"),
                    round(max_kw * share, 1),
                ),
            )


def _names_and_places(conn: sqlite3.Connection, vid: int) -> None:
    """The two made-up drivers on the list, the usual driver and category of this car, and own names for three places."""
    for name in DRIVERS:
        tripnames.add(conn, "driver", name)
    tripnames.set_usual(conn, vid, "driver", DRIVERS[0])
    tripnames.set_usual(conn, vid, "category", "commute")
    for name, place in (("Grandma's", PLACES[3]), ("Holiday parking", PLACES[4]), ("Football training", PLACES[6])):
        aliases.save(conn, vid, place[1], place[2], name, aliases.DEFAULT_RADIUS)


def _contracts(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    """The details of the insurance, with the last day to give notice as an appointment; the electric car is leased."""
    today = summary.today()
    conn.execute(
        "UPDATE fixed_costs SET provider = ?, contract_no = ?, cover = 'full', deductible_partial = 150, deductible_full = 300, sf_class = 'SF 12', "
        "annual_km = 12000, contract_end = ?, notice_months = 1, tariff = 'Comfort', parking = 'Garage', usage = 'Private and commuting', "
        "workshop_tie = 1, remind = 1 WHERE vehicle_id = ? AND title = 'Insurance'",
        ("Example Insurance", "EX-2041-7788", (today + timedelta(days=245)).isoformat(), vid),
    )
    if electric:
        conn.execute(
            "INSERT INTO fixed_costs(vehicle_id, title, cost_kind, cost, every, start_date, lessor, lease_no, lease_end, lease_km, excess_km_price, "
            "down_payment, remind) VALUES(?, 'Leasing', 'leasing', 329.0, 'month', ?, 'Example Leasing', 'L-55120', ?, 15000, 0.12, 1500.0, 1)",
            (vid, _d(420).isoformat(), (today + timedelta(days=675)).isoformat()),
        )
    for row in conn.execute("SELECT id FROM fixed_costs WHERE vehicle_id = ? AND remind = 1", (vid,)).fetchall():
        entities.sync_end_appointment(conn, vid, row["id"])


def _repeating(conn: sqlite3.Connection, vid: int) -> None:
    """A few appointments that come again, and notes on them."""
    for title, unit, every, notes in (
        ("Annual service", "year", 1, "Ask for the brake fluid at the same visit"),
        ("Car wash and interior cleaning", "week", 6, ""),
        ("Vehicle tax", "year", 1, "Paid by direct debit"),
        ("Roadworthiness test", "year", 2, "Bring the registration certificate"),
    ):
        conn.execute(
            "UPDATE appointments SET repeat_unit = ?, repeat_every = ?, notes = ?, series_id = id WHERE vehicle_id = ? AND title = ? AND done = 0",
            (unit, every, notes or None, vid, title),
        )


def _fill_notes(conn: sqlite3.Connection, vid: int) -> None:
    """A note on one fill-up (or charge) and one paid abroad, in another currency."""
    rows = conn.execute("SELECT id, price_total FROM fuel WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 12", (vid,)).fetchall()
    conn.execute("UPDATE fuel SET notes = 'Holiday trip' WHERE id = ?", (rows[4]["id"],))
    conn.execute(
        "UPDATE fuel SET notes = 'Paid abroad', paid_total = ?, paid_cur = 'CHF' WHERE id = ?",
        (round(rows[5]["price_total"] * 0.94, 2), rows[5]["id"]),
    )


def _regenerations(conn: sqlite3.Connection, vid: int) -> None:
    """The regenerations of the diesel's soot filter the app has seen: from these it estimates the next one. The last one was 170 km ago (the live value)."""
    ago, seen = 169.7, []
    for km, hours in ((455, 14.1), (398, 12.7), (430, 13.0), (372, 11.9), (441, 13.6)):  # newest first
        at = datetime.now(UTC) - timedelta(days=ago / KM_PER_DAY)
        seen.append({"at": at.isoformat(timespec="seconds"), "km": km, "h": hours})
        ago += km
    db.set_setting(conn, f"{soot.REGENS}.{vid}", json.dumps(seen[::-1], separators=(",", ":")))


def _last_charge(conn: sqlite3.Connection, vid: int) -> None:
    """What the wallbox says of the last charge is what the list of charges says of it."""
    row = conn.execute(
        "SELECT started, ended, energy_kwh FROM charge_sessions WHERE vehicle_id = ? AND ended IS NOT NULL ORDER BY started DESC LIMIT 1",
        (vid,),
    ).fetchone()
    minutes = round((datetime.fromisoformat(row["ended"]) - datetime.fromisoformat(row["started"])).total_seconds() / 60)
    for key, value in (("charge_session_kwh", row["energy_kwh"]), ("charge_session_minutes", minutes)):
        conn.execute("UPDATE live SET value = ? WHERE vehicle_id = ? AND key = ?", (str(value), vid, key))


# (area key, [(title, status, code, note)]): made-up equipment in every area and with every status - standard, special, retrofitted, not fitted
EQUIPMENT = {
    "comfort": [
        ("Automatic climate control", "series", "9AQ", ""),
        ("Keyless entry", "option", "GZ2", "Also starts the engine without a key"),
        ("Auxiliary heater", "retrofit", "", "Fitted by a workshop in 2024"),
        ("Electric tailgate", "missing", "4E7", ""),
        ("Cruise control", "series", "8T1", ""),
    ],
    "seats": [
        ("Cloth seats", "series", "N4X", ""),
        ("Heated front seats", "option", "4A3", ""),
        ("Seat covers", "retrofit", "", "Waterproof, for the dog"),
        ("Electric seat adjustment", "missing", "3L4", ""),
    ],
    "controls": [
        ("Multifunction steering wheel", "series", "2ZB", ""),
        ("Paddle shifters", "option", "GH1", ""),
        ("Gear knob in leather", "retrofit", "", ""),
        ("Heated steering wheel", "missing", "1ZW", ""),
    ],
    "lights": [
        ("Halogen headlights", "series", "8G1", ""),
        ("LED rear lights", "option", "8SL", ""),
        ("Ambient lighting", "retrofit", "QQ2", "Added with a kit, 3 colours"),
        ("Matrix headlights", "missing", "PXC", ""),
    ],
    "packages": [
        ("Comfort line", "series", "WCL", ""),
        ("Sport package", "option", "WSP", ""),
        ("Winter package", "retrofit", "", "Heated mirrors and nozzles, fitted later"),
        ("Black edition", "missing", "WBE", ""),
    ],
    "interior": [
        ("Floor mats", "series", "0TD", ""),
        ("Piano-black inlays", "option", "5TG", ""),
        ("Boot liner", "retrofit", "", "Custom fit"),
        ("Aluminium inlays", "missing", "5MH", ""),
    ],
    "wheels": [
        ("16-inch steel wheels", "series", "C16", ""),
        ("17-inch alloy wheels", "option", "CJ2", "Second set on steel wheels for winter"),
        ("Wheel spacers", "retrofit", "", ""),
        ("Space-saver spare wheel", "missing", "1G9", ""),
    ],
    "tech": [
        ("Electronic stability control", "series", "1AS", ""),
        ("Start-stop system", "option", "7L6", ""),
        ("Dashcam", "retrofit", "", "Wired to the fuse box"),
        ("Rain and light sensor", "missing", "4L6", ""),
    ],
    "exterior": [
        ("Body-coloured bumpers", "series", "", ""),
        ("Roof rails", "option", "3S1", ""),
        ("Tow bar", "retrofit", "1D7", "Detachable, fitted in 2023"),
        ("Panoramic roof", "missing", "3FU", ""),
    ],
    "media": [
        ("Radio with 6 speakers", "series", "7UH", ""),
        ("Navigation", "option", "PNQ", ""),
        ("Smartphone wireless charging", "retrofit", "", ""),
        ("Premium sound system", "missing", "9VS", ""),
    ],
    "assist": [
        ("Front assist (emergency braking)", "series", "6K2", ""),
        ("Lane assist", "option", "7Y1", ""),
        ("Reversing camera", "retrofit", "KA2", "Plug-in kit"),
        ("Blind spot warning", "missing", "7Y4", ""),
    ],
    "roof": [
        ("Tinted rear windows", "series", "4KF", ""),
        ("Acoustic windscreen", "option", "VW1", ""),
        ("Sun blinds", "retrofit", "", "Rear side windows"),
        ("Sunroof", "missing", "3FE", ""),
    ],
}


def _equipment(conn: sqlite3.Connection, vid: int, electric: bool) -> None:
    n = 0
    for key, items in EQUIPMENT.items():
        for title, status, code, note in items:
            if electric and title in ("Auxiliary heater", "Start-stop system"):
                title = "Heat pump" if title == "Auxiliary heater" else "One-pedal driving"
            if electric and title == "Sunroof":
                title, status, code = "Glass roof", "series", "3FE"
            n += 1
            conn.execute(
                "INSERT INTO equipment(vehicle_id, category, icon, title, code, status, note, sort) VALUES(?,?,?,?,?,?,?,?)",
                (vid, key, "", title, code, status, note, n),
            )
