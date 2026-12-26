#!/usr/bin/env python3
"""UPGRADE CHECK: what does an update do to the data of people who already use the app?

  python tools/upgrade_check.py [--old origin/main] [--big] [--keep]

The OLD release (default ``origin/main`` = what is published) is checked out in a temporary worktree and makes a data folder with ITS OWN code: made-up cars full of data,
a bi-fuel car, jobs (one without reminders), the old recommended Workshop start on one car and mixed Workshop switches on another, a customised bar / More order, a
customised dashboard, list size 5, a token of the Plugin API, a backup of a car and a backup of the whole system. The folder is copied and the NEW code (this checkout)
starts on the copy. Then it looks at:

  a  the migrations apply, the database is sound, and nothing is lost (every table has the rows it had; only what a migration drops on purpose goes) - also timed;
  b  every page of every car renders in German and in English (no server error, nothing missing), the old addresses still work;
  c  what is stored differently, and what a person SEES afterwards (the pages of the Workshop, the bar) - the list of what people will notice;
  d  the backups made by the old release restore in the new code (a car and the whole system), and the pages render after that;
  e  the Plugin API is only extended: every field of the old release is still there, a token of the old release still works.

``--big`` adds some hundred thousand rows to one car to time the migrations on a big database. ``--keep`` keeps the temporary folder (printed at the end).
Exit code 1 when a check fails. Run it before every bigger release (docs/maintaining.md).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INTENDED = {  # what an update changes ON PURPOSE (migrations 70 and 71, the once-marks): those rows are left out of the row-by-row comparison and looked at on their own
    "settings": "WHERE key NOT LIKE 'nav.slots%' AND key <> 'ui.page_size' AND key NOT LIKE 'migr.%'",
    "user_prefs": "WHERE key <> 'page_size'",
}
CHOICE_TABLES = ("user_notify", "user_notify_vehicle")  # their column ``events`` is the list of the messages somebody chose
ALARM_SCHEMA = 110  # this migration switches the new alarm message on in every saved choice


def put(conn, table: str, **values) -> int:
    """INSERT one made-up row: what is not given and has no default gets a plain value, so the same call works with the schema of any release."""
    row = dict(values)
    for _cid, name, kind, notnull, default, pk in conn.execute(f"PRAGMA table_info({table})").fetchall():
        if name in row or default is not None or (pk and kind.upper() == "INTEGER"):
            continue
        if notnull:
            row[name] = 0 if kind.upper().startswith(("INT", "REAL", "NUM")) else ""
    marks = ", ".join("?" for _ in row)
    return conn.execute(f"INSERT INTO {table}({', '.join(row)}) VALUES ({marks})", list(row.values())).lastrowid


def choices(text, without: str | None = None):
    """A list of chosen messages, written one way (SQLite writes JSON without blanks); ``without``: the choice the update adds on purpose."""
    try:
        got = json.loads(text)
    except (TypeError, ValueError):
        return text
    return json.dumps([c for c in got if c != without]) if isinstance(got, list) else text


def tyre_notes(row: tuple, columns: list[str]) -> tuple:
    """What the update does to a tyre set ON PURPOSE (migration 115): DOT and rear axle name, fields that no longer exist, move into the notes."""
    got = dict(zip(columns, row, strict=True))
    for column, word in (("dot", "DOT "), ("rear_name", "Rear: ")):
        if got.get(column):
            got["notes"] = (word + str(got[column]) + ("\n" + got["notes"] if got.get("notes") else "")).strip(" ")
    got.update({k: None for k in ("dot", "rear_name") if k in got})
    return tuple(got[c] for c in columns)


def table_digest(con, table: str, columns: list[str], added: str | None = None) -> str:
    """A short fingerprint of what a table holds in the GIVEN columns (the same columns before and after an update: a column that is new does not count).
    ``added``: a message the update switches on in the saved choices (``CHOICE_TABLES``), left out of the comparison."""
    found = [tuple(r) for r in con.execute(f"SELECT {', '.join(columns)} FROM {table} {INTENDED.get(table, '')}")]
    if table in CHOICE_TABLES and "events" in columns:
        at = columns.index("events")
        found = [(*r[:at], choices(r[at], added), *r[at + 1 :]) for r in found]
    if table == "tires" and "notes" in columns:
        found = [tyre_notes(r, columns) for r in found]
    rows = sorted(repr(r) for r in found)
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()[:16]


def new_marks(before: dict, after: dict) -> list[str]:
    """The marks the start of the new code left for what it does ONCE (``db.migrate``: ``migr.<name>``): new settings on purpose."""
    return sorted(k for k in after if k.startswith("migr.") and k not in before)


# ---------------------------------------------------------------------------------------------------------------- the old release makes the data


def seed(data: str, out: str, big: bool) -> int:
    """Runs with the OLD code on the path: a data folder like the one of a person who has used the app for a while."""
    os.environ.update(CARASSISTANT_DATA=data, CARASSISTANT_DEV="1")
    import demo_data
    from fastapi.testclient import TestClient

    from carassistant import __version__, backup, connectors, db, modules, navigation, vehiclebackup, widgets
    from carassistant.web import app

    db.migrate()
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    info: dict = {"old_version": __version__, "schema": len(db.MIGRATIONS), "cars": {}}
    with db.tx() as conn:
        db.set_setting(conn, "setup.language", "1")
        db.set_setting(conn, "language", "de")
        db.set_setting(conn, "ui.page_size", "5")  # the old default: five cards per batch
        one = demo_data.create(conn)
        two = demo_data.create(conn, electric=True)
        gas = conn.execute(
            "INSERT INTO vehicles(name, slug, fuel_type, fuel2_type) VALUES('Gas car', 'gas-car', 'petrol', 'lpg')"
        ).lastrowid
        for day, km, amount, kind in (
            ("2026-01-02", 1000, 40.0, "main"),
            ("2026-01-10", 1300, 25.0, "second"),
            ("2026-02-01", 1600, 38.0, "main"),
        ):
            conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, fuel_kind) VALUES (?,?,?,?,1.5,?,1,?)",
                (gas, day, km, amount, round(amount * 1.5, 2), kind),
            )
        for title, muted in (("Oil change", 0), ("Cabin filter", 0), ("Wipers", 1)):
            conn.execute(
                "INSERT INTO tasks(vehicle_id, title, interval_km, interval_months, last_date, last_km, keywords, muted) VALUES (?,?,15000,12,'2025-06-01',900,?,?)",
                (gas, title, title.split()[0].lower(), muted),
            )
        if hasattr(modules, "apply_recommended"):  # (0.6.0 starts with everything on: no recommended start any more)
            modules.apply_recommended(conn, one)  # the old recommended start: only the Service of the Workshop on
        modules.set_vehicle_enabled(conn, two, "tasks", False)  # mixed Workshop switches
        modules.set_vehicle_enabled(conn, two, "mods", False)
        counter_car = conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES('Counter car', 'counter-car', 'petrol')").lastrowid
        db.set_setting(  # someone who switched on the km counters for the tax year but never the Trips: an older version gave the counters a switch of their own
            conn, f"modules.off.{counter_car}", "manual,map,mods,parts,stations,tasks,tires,trips"
        )
        for name, start, end in (("Tax year", 1000, 9000), ("Holiday", 9000, 9800), ("Leasing", 9800, None)):
            put(conn, "counters", vehicle_id=counter_car, name=name, kind="tax", start_date="2026-01-01", start_km=start, end_km=end)
        for day, km in (("2026-01-01", 1000), ("2026-06-01", 9000), ("2026-11-01", 9800)):
            put(conn, "odometer", vehicle_id=counter_car, date=day, odometer_km=km)
        put(conn, "service", vehicle_id=counter_car, date="2026-05-05", odometer_km=5000, title="Inspection", cost=250.0)
        # two people: their preferences and the notification matrix (the tables the migrations of the update touch)
        alice = put(conn, "users", username="alice", display_name="Alice", is_admin=1, created_at="2026-01-01T00:00:00+00:00")
        bob = put(conn, "users", username="bob", display_name="Bob", is_admin=0, created_at="2026-01-02T00:00:00+00:00")
        for uid, key, value in ((alice, "page_size", "5"), (alice, "language", "de"), (bob, "page_size", "25")):
            put(conn, "user_prefs", user_id=uid, key=key, value=value)
        put(conn, "user_notify", user_id=alice, service="push", energy_pct=20, energy_km=60)
        put(conn, "user_notify", user_id=bob, service="", general='["warnings"]')
        put(conn, "user_notify_vehicle", user_id=alice, vehicle_id=one, events='["service"]', energy_pct=15)
        put(conn, "user_notify_vehicle", user_id=bob, vehicle_id=two, events="[]", enabled=0)
        put(conn, "notify_energy", user_id=bob, vehicle_id=two, fired="low", at="2026-11-01T08:00:00+00:00")
        navigation.save_order(conn, list(reversed(navigation.order(conn, one))), one)  # a customised bar and More order
        keys = [w.key for w in widgets.layout(conn, one)]
        widgets.save(conn, one, list(reversed(keys)), {}, set(keys[1:]))  # a customised dashboard (the first widget hidden)
        conn.execute(
            "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'warnings', '{\"p0420\": \"Catalyst efficiency\"}', '2026-11-20T08:00:00+00:00')",
            (one,),
        )
        token = connectors.create_token(conn, "Plugin", one)
        if big:  # a big database: tens of thousands of readings and a long track
            conn.executemany(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES (?,?,?,?,?)",
                (
                    (one, (datetime(2025, 1, 1, tzinfo=UTC) + timedelta(hours=i)).isoformat(), 50.0 + i * 1e-6, 8.0, 40)
                    for i in range(200_000)
                ),  # (real timestamps, an hour apart: no run of points becomes a trip)
            )
            conn.executemany(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_total, full_tank) VALUES (?,?,?,?,?,1)",
                ((one, f"2024-{1 + i % 12:02d}-{1 + i % 27:02d}", 5000 + i, 40.0, 60.0) for i in range(30_000)),
            )
        if not hasattr(
            modules, "fold_system_level"
        ):  # (a release from 0.7.0 on folded the list at its first start: its database can never hold it)
            db.set_setting(
                conn, "modules.disabled", "tires"
            )  # up to 0.6.1 a function could be switched off for ALL cars (a page that is gone): that list becomes the cars' own
        for vid in (one, two, gas, counter_car):
            info["cars"][str(vid)] = {
                "slug": conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()[0],
                "off": sorted(
                    modules.disabled(conn, vid)
                ),  # (what the car shows: its own list and, in the old release, the one for all cars)
                "bar": [k for k, _icon in navigation.slots(conn, vid)],
            }
        car_backup = vehiclebackup.export(conn, one)
    (out_dir / "car-backup.zip").write_bytes(car_backup)
    (out_dir / "system-backup.zip").write_bytes(backup.create())
    client = TestClient(app)
    api = client.get("/api/v1", headers={"Authorization": f"Bearer {token}"}).json()
    info.update(token=token, api_fields=api.get("fields", []), api_features=api.get("features", []), main_car=one)
    con = sqlite3.connect(Path(data) / "carassistant.db")
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    info["counts"] = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    info["settings"] = dict(con.execute("SELECT key, value FROM settings"))
    info["user_prefs"] = [list(r) for r in con.execute("SELECT user_id, key, value FROM user_prefs")]
    info["columns"] = {t: [r[1] for r in con.execute(f"PRAGMA table_info({t})")] for t in tables}
    info["digests"] = {t: table_digest(con, t, info["columns"][t]) for t in tables}
    con.close()
    (out_dir / "info.json").write_text(json.dumps(info, indent=1))
    print(f"seeded with {info['old_version']} (schema {info['schema']}): {sum(info['counts'].values())} rows in {len(tables)} tables")
    return 0


# ---------------------------------------------------------------------------------------------------------------- the new code starts on the copy

DROPPED = {"push_device_cars", "recovery_codes"}  # tables an update drops ON PURPOSE (migration 74: unused and empty)
KNOWN_UNUSED: dict[str, str] = {  # a table or column nothing reads or writes any more that is kept on purpose: what it is and why it stays
    "tires.rear_name": "the name of the rear axle of a set of tyres (migration 40): no field shows it since migration 54, what was typed there moved into the notes; the column stays, unused",
}
LISTS = (  # (function, table, page, the opening of a card of its list, whether the page loads in batches): every entry of these must be on a page
    ("service", "service", "/service", '<article class="rec', True),
    ("tasks", "tasks", "/maintenance", '<article class="card za-card', False),
    ("parts", "parts", "/parts", '<article class="rec rcpt', True),
    ("mods", "mods", "/mods", '<article class="rec rcpt md-card', False),
    ("appointments", "appointments", "/appointments", '<article class="rec ap-row', True),
)


def schema_of(con) -> dict[str, str]:
    """``{"table x": its CREATE text}`` of every table and index: what a database LOOKS like, not what is in it."""
    return {
        f"{kind} {name}": re.sub(r"\s+", " ", sql).strip()
        for kind, name, sql in con.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL")
    }


def code_text() -> str:
    """The code of the app (Python, templates, scripts) - without the two modules that list every table for the backups."""
    parts = []
    repo = Path(
        os.environ.get("UPGRADE_CHECK_ROOT") or ROOT
    )  # (the script runs from a copy elsewhere: the folder of the repository is handed over)
    for path in (repo / "carassistant" / "app" / "carassistant").rglob("*"):
        skip = path.name in ("vehiclebackup.py", "backup.py") or {"stdsource", "locales"} & set(path.parts)
        if path.suffix in (".py", ".html", ".js") and not skip:
            parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(parts)


PAGES = (  # per car: what a person opens (and the old addresses of the Workshop and the Trips)
    "",
    "/security",
    "/map",
    "/trips",
    "/trips?tab=analysis",
    "/trips?tab=counters",
    "/trips?tab=odometer",
    "/fuel",
    "/service",
    "/maintenance",
    "/parts",
    "/mods",
    "/tires",
    "/appointments",
    "/costs",
    "/docs",
    "/manual",
    "/fixed",
    "/invoices",
    "/vehicle",
    "/integrations",
    "/plugins",
    "/counters",  # old address: the km counters were a page of their own
    "/odometer",  # old address: the odometer readings
    "/trips?ap=2",  # old: the page of the appointments list
    "/trips?opage=2",  # old: the page of the readings list
)
SHARED = ("/", "/vehicles", "/more", "/about", "/settings/car", "/settings/user", "/settings/system", "/integrations")


def _request(client, path: str):
    res = client.get(path, follow_redirects=False)
    hops = 0
    while res.status_code in (301, 302, 303, 307, 308) and hops < 3:
        res = client.get(res.headers["location"], follow_redirects=False)
        hops += 1
    return res


def fresh(data: str, out: str) -> int:
    """Runs with the NEW code on an empty data folder: what a fresh installation of it looks like (the database to compare the updated ones with)."""
    os.environ.update(CARASSISTANT_DATA=data, CARASSISTANT_DEV="1")
    from carassistant import db

    db.migrate()
    con = sqlite3.connect(Path(data) / "carassistant.db")
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "fresh-schema.json").write_text(json.dumps(schema_of(con)))
    con.close()
    return 0


def verify(data: str, out: str) -> int:
    """Runs with the NEW code on the path, on a copy of the old data."""
    os.environ.update(CARASSISTANT_DATA=data, CARASSISTANT_DEV="1")
    from fastapi.testclient import TestClient

    from carassistant import __version__, backup, config, db, modules, navigation, vehiclebackup
    from carassistant.web import app

    info = json.loads((Path(out) / "info.json").read_text())
    failures: list[str] = []
    notes: list[str] = []

    def check(ok: bool, text: str) -> None:
        print(("  ok    " if ok else "  FAIL  ") + text)
        if not ok:
            failures.append(text)

    print(f"A. the migrations ({info['old_version']} -> {__version__})")
    before = time.perf_counter()
    db.migrate()
    took = time.perf_counter() - before
    con = sqlite3.connect(Path(data) / "carassistant.db")
    migrated_schema = schema_of(con)  # (before anything else touches the database)
    schema = con.execute("PRAGMA user_version").fetchone()[0]
    check(schema == len(db.MIGRATIONS), f"schema {info['schema']} -> {schema} (the new code knows {len(db.MIGRATIONS)}), {took:.2f} s")
    check(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "integrity_check ok")
    check(not con.execute("PRAGMA foreign_key_check").fetchall(), "foreign_key_check: no row without its car")
    dropped = [
        k for k in info["settings"] if (k == "nav.slots" or k.startswith("nav.slots.")) and info["schema"] < 70
    ]  # (migration 70 runs only for a database older than it)
    # an old release could switch a function off for ALL cars (a page that is gone): the new code folds that list into every car (modules.fold_system_level)
    folded = (
        {f"modules.off.{vid}": ",".join(car["off"]) for vid, car in info["cars"].items()}
        if info["settings"].get("modules.disabled")
        else {}
    )
    added = [k for k, v in folded.items() if v and k not in info["settings"]]  # cars that had no list of their own get one
    new_settings = dict(con.execute("SELECT key, value FROM settings"))
    marks = new_marks(info["settings"], new_settings)
    for table, old_n in info["counts"].items():
        if table in DROPPED:
            gone = not con.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
            check(old_n == 0 and gone, f"{table}: dropped on purpose (migration 74), it held {old_n} rows")
            continue
        new_n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        wanted = old_n - (len(dropped) if table == "settings" else 0) + ((len(added) - 1) if table == "settings" and folded else 0)
        wanted += len(marks) if table == "settings" else 0
        check(
            new_n == wanted,
            f"{table}: {old_n} rows before, {new_n} after"
            + (f" ({len(dropped)} stored navigation orders are dropped on purpose)" if table == "settings" and dropped else "")
            + (f" (the list 'off for all cars' is folded into the cars: -1, +{len(added)})" if table == "settings" and folded else "")
            + (f" (new marks of what the start does once: {', '.join(marks)})" if table == "settings" and marks else ""),
        )
    for key, value in sorted(info["settings"].items()):
        if key.startswith("nav.slots") and info["schema"] < 70:
            check(key not in new_settings, f"{key}: dropped on purpose (migration 70: the standard order, once)")
        elif folded and key == "modules.disabled":
            check(key not in new_settings, f"{key}: {value!r} folded into the cars, the list is gone")
        elif key in folded:
            check(
                new_settings.get(key) == folded[key],
                f"{key}: {value!r} -> {new_settings.get(key)!r} (what the car showed: its own list and the one for all cars)",
            )
        elif key == "ui.page_size" and info["schema"] < 71:
            wanted = "10" if value == "5" else value
            check(new_settings.get(key) == wanted, f"{key}: {value!r} -> {new_settings.get(key)!r} (migration 71: a stored 5 becomes 10)")
        else:
            check(
                new_settings.get(key) == value,
                f"setting {key} is as it was"
                if new_settings.get(key) == value
                else f"setting {key}: {value!r} -> {new_settings.get(key)!r}",
            )
    for key in added:
        check(new_settings.get(key) == folded[key], f"{key}: new, {folded[key]!r} (the list for all cars, in a car that had none)")
    prefs = {(u, k): v for u, k, v in con.execute("SELECT user_id, key, value FROM user_prefs")}
    for uid, key, value in info["user_prefs"]:
        wanted = "10" if (key == "page_size" and value == "5" and info["schema"] < 71) else value
        check(prefs.get((uid, key)) == wanted, f"preference {key} of user {uid}: {value!r} -> {prefs.get((uid, key))!r}")
    alarm_is_new = info["schema"] < ALARM_SCHEMA
    changed = [
        t
        for t, cols in info["columns"].items()
        if t not in DROPPED
        and not (t == "settings" and folded)
        and table_digest(con, t, cols, "alarm" if alarm_is_new else None) != info["digests"][t]
    ]  # (the settings table changes on purpose when a list is folded: every key was compared above)
    filled = sum(1 for n in info["counts"].values() if n)
    check(
        not changed,
        f"every value of every row is as it was ({filled} tables hold rows, {len(info['columns'])} tables compared)"
        + (f"; CHANGED: {changed}" if changed else ""),
    )
    for table in CHOICE_TABLES if alarm_is_new else ():
        saved = [r[0] for r in con.execute(f"SELECT events FROM {table}") if r[0] is not None]
        check(
            all('"alarm"' in events for events in saved),
            f"{table}: the alarm message is on in every saved choice (migration {ALARM_SCHEMA}, {len(saved)} rows)",
        )
    con.close()

    print("B. every page of every car, German and English, and the old addresses")
    client = TestClient(app)
    with db.tx() as conn:
        off_now = {
            int(vid): modules.vehicle_off(conn, int(vid)) for vid in info["cars"]
        }  # a function a car has switched off answers "not found" - by design
    for lang in ("de", "en"):
        with db.tx() as conn:
            db.set_setting(conn, "language", lang)
        config.forget_settings()
        bad, hidden = [], 0
        paths = [(None, p) for p in SHARED] + [(int(vid), f"/v/{car['slug']}{page}") for vid, car in info["cars"].items() for page in PAGES]
        for vid, path in paths:
            res = _request(client, path)
            rest = path.split("/", 3)[3].split("?")[0] if vid and path.count("/") > 2 else ""
            key = (
                modules.module_for_path(f"/v/{vid}/{rest}") if rest else None
            )  # (the module of a page is found by the numeric address of the car)
            if res.status_code == 404 and key and key in off_now[vid]:
                hidden += 1
            elif res.status_code != 200:
                bad.append(f"{path} -> {res.status_code}")
            elif "Traceback" in res.text or "{{" in res.text or "{%" in res.text:
                bad.append(f"{path} shows an error or a raw template")
        check(
            not bad,
            f"{len(paths)} pages in '{lang}' ({hidden} of a function the car has switched off: not found, as designed)"
            + (": " + "; ".join(bad[:6]) if bad else ""),
        )

    print("C. what is stored differently, and what a person sees")
    with db.tx() as conn:
        for vid, car in info["cars"].items():
            off_new = sorted(modules.vehicle_off(conn, int(vid)))
            bar_new = [k for k, _i in navigation.slots(conn, int(vid))]
            workshop = ("service", "tasks", "parts", "mods")
            notes.append(
                f"{car['slug']}: Workshop pages off before {[k for k in workshop if k in car['off']]} -> now {[k for k in workshop if k in off_new]}; "
                f"bar before {car['bar']} -> now {bar_new}"
            )
    for line in notes:
        print("  note  " + line)

    print("D. nothing is left behind, nothing is hidden")
    con = sqlite3.connect(Path(data) / "carassistant.db")
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    fresh = json.loads((Path(out) / "fresh-schema.json").read_text())
    drift = sorted(k for k in set(fresh) | set(migrated_schema) if fresh.get(k) != migrated_schema.get(k))
    check(
        not drift,
        f"the database looks like a fresh installation of the new release ({len(fresh)} tables and indexes)"
        + (f"; DIFFERENT: {drift[:8]}" if drift else ""),
    )
    orphans = {}
    for table in tables:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
        if "vehicle_id" in cols:
            n = con.execute(
                f"SELECT COUNT(*) FROM {table} WHERE vehicle_id IS NOT NULL AND vehicle_id NOT IN (SELECT id FROM vehicles)"
            ).fetchone()[0]
            if n:
                orphans[f"{table}.vehicle_id"] = n
        if (
            "user_id" in cols and table != "auth_challenges"
        ):  # (user 0 is the notification of Home Assistant itself; an auth challenge lives for minutes)
            n = con.execute(
                f"SELECT COUNT(*) FROM {table} WHERE user_id IS NOT NULL AND user_id <> 0 AND user_id NOT IN (SELECT id FROM users)"
            ).fetchone()[0]
            if n:
                orphans[f"{table}.user_id"] = n
    check(not orphans, "no row points at a car or a person that does not exist" + (f": {orphans}" if orphans else ""))
    code = code_text()
    dead_tables = [t for t in tables if not re.search(r"\b%s\b" % re.escape(t), code) and t not in KNOWN_UNUSED]
    dead_columns = [
        f"{t}.{c}"
        for t in tables
        if t not in KNOWN_UNUSED
        for c in (r[1] for r in con.execute(f"PRAGMA table_info({t})"))
        if not re.search(r"\b%s\b" % re.escape(c), code) and f"{t}.{c}" not in KNOWN_UNUSED
    ]
    check(
        not dead_tables and not dead_columns,
        f"every table and column is used by the code ({len(tables)} tables)"
        + (f"; UNUSED: {dead_tables + dead_columns}" if dead_tables or dead_columns else ""),
    )
    for name in (k for k in KNOWN_UNUSED if "." not in k):
        n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        check(n == 0, f"{name}: kept on purpose, nothing reads it - and it holds no data ({n} rows)")
    with db.tx() as conn:
        for vid, car in info["cars"].items():
            gone = sorted(modules.vehicle_off(conn, int(vid)) - set(car["off"]))
            check(
                not gone,
                f"{car['slug']}: no function that was on is off now" + (f" - OFF NOW: {gone}: their pages are hidden" if gone else ""),
            )
        check(db.get_setting(conn, modules.SETTING) is None, "the old list 'off for all cars' is folded into the cars (nothing left of it)")
        db.set_setting(
            conn, "ui.page_size", "100"
        )  # (a batch of the biggest size: the pages that load in batches show everything in the first ones)
        off_now = {int(vid): modules.vehicle_off(conn, int(vid)) for vid in info["cars"]}
    config.forget_settings()
    shown_client = TestClient(app)
    mismatches, counted = [], 0
    for vid, car in info["cars"].items():
        for function, table, page, card, batches in LISTS:
            if function in off_now[int(vid)]:
                continue
            first = _request(
                shown_client, f"/v/{car['slug']}{page}"
            )  # (a page may make an entry first - trips from a track - so the count is taken after)
            n = con.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (int(vid),)).fetchone()[0]
            shown = first.text.count(card) if first.status_code == 200 else None
            for number in range(2, (-(-n // 100) + 1) if batches else 1):
                shown += _request(shown_client, f"/v/{car['slug']}{page}?page={number}").text.count(card)
            counted += n
            if shown != n:
                mismatches.append(f"{car['slug']} {page}: {n} entries, {shown} shown")
    check(
        not mismatches,
        f"every entry of the lists of the Workshop and the appointments is on a page ({counted} entries of {len(info['cars'])} cars)"
        + (f"; {'; '.join(mismatches[:6])}" if mismatches else ""),
    )
    con.close()

    print("E. backups of the old release restore in the new code")
    with db.tx() as conn:
        cars_before = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        try:
            new_id = vehiclebackup.restore(conn, (Path(out) / "car-backup.zip").read_bytes(), "")
            check(
                new_id is not None and conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == cars_before + 1,
                "a car backup of the old release comes back as a car",
            )
            slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (new_id,)).fetchone()[0]
        except Exception as exc:
            check(False, f"car backup restore failed: {exc!r}")
            slug = None
    if slug:
        res = _request(client, f"/v/{slug}/service")
        check(res.status_code == 200, f"the restored car opens ({res.status_code})")
    try:
        backup.restore((Path(out) / "system-backup.zip").read_bytes(), "")
        check(True, "the system backup of the old release restores")
        with db.tx() as conn:
            slugs = [r[0] for r in conn.execute("SELECT slug FROM vehicles")]
        bad = [s for s in slugs if _request(client, f"/v/{s}").status_code != 200]
        check(not bad and len(slugs) >= 3, f"{len(slugs)} cars open after the system restore" + (f" (not: {bad})" if bad else ""))
    except Exception as exc:
        check(False, f"system backup restore failed: {exc!r}")

    print("F. the Plugin API is only extended")
    headers = {"Authorization": f"Bearer {info['token']}"}
    root = client.get("/api/v1", headers=headers)
    check(root.status_code == 200, "a token of the old release still works")
    if root.status_code == 200:
        fields = set(root.json().get("fields", []))
        lost = sorted(set(info["api_fields"]) - fields)
        check(
            not lost,
            f"every field of the old release is still there ({len(info['api_fields'])} -> {len(fields)})"
            + (f"; missing: {lost}" if lost else ""),
        )
        features = set(root.json().get("features", []))
        check(
            set(info["api_features"]) <= features,
            f"every feature name is still there ({len(info['api_features'])} -> {len(features)}); new: {sorted(features - set(info['api_features']))}",
        )
        snap = client.get(f"/api/v1/vehicles/{info['main_car']}/data", headers=headers)
        check(snap.status_code == 200, "the data of the car can be read by the old token")

    print(
        f"\n{'FAILED: ' + str(len(failures)) + ' check(s)' if failures else 'all checks passed'} (new {__version__}, old {info['old_version']})"
    )
    return 1 if failures else 0


# ---------------------------------------------------------------------------------------------------------------- the orchestration


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", default="origin/main", help="the old release: a git ref (default origin/main)")
    ap.add_argument("--big", action="store_true", help="add a big amount of rows to time the migrations")
    ap.add_argument("--keep", action="store_true", help="keep the temporary folder")
    ap.add_argument("--mode", choices=("seed", "fresh", "verify"), help=argparse.SUPPRESS)
    ap.add_argument("--data", help=argparse.SUPPRESS)
    ap.add_argument("--out", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.mode == "seed":
        return seed(args.data, args.out, args.big)
    if args.mode == "fresh":
        return fresh(args.data, args.out)
    if args.mode == "verify":
        return verify(args.data, args.out)

    tmp = Path(tempfile.mkdtemp(prefix="upgrade-check-"))
    old_tree, old_data, new_data, out = tmp / "old", tmp / "old-data", tmp / "new-data", tmp / "out"
    script = (
        tmp / "upgrade_check_run.py"
    )  # a copy elsewhere: the folder of the script is on the path of Python, and it must not be the new tools folder
    shutil.copy(Path(__file__), script)
    code = 1
    try:
        subprocess.run(["git", "worktree", "add", "--detach", str(old_tree), args.old], cwd=ROOT, check=True, capture_output=True)
        env_old = {
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(old_tree / "carassistant" / "app"), str(old_tree / "tools")]),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        env_new = {
            **os.environ,
            "UPGRADE_CHECK_ROOT": str(ROOT),
            "PYTHONPATH": os.pathsep.join([str(ROOT / "carassistant" / "app"), str(ROOT / "tools")]),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        seed_cmd = [
            sys.executable,
            str(script),
            "--mode",
            "seed",
            "--data",
            str(old_data),
            "--out",
            str(out),
            *(["--big"] if args.big else []),
        ]
        subprocess.run(seed_cmd, cwd=old_tree, env=env_old, check=True)
        subprocess.run(  # a fresh installation of the NEW code: the schema the updated database must have as well
            [sys.executable, str(script), "--mode", "fresh", "--data", str(tmp / "fresh-data"), "--out", str(out)],
            cwd=ROOT,
            env=env_new,
            check=True,
            capture_output=True,
        )
        shutil.copytree(old_data, new_data)  # the update works on a copy: the old folder stays as it was
        code = subprocess.run(
            [sys.executable, str(script), "--mode", "verify", "--data", str(new_data), "--out", str(out)], cwd=ROOT, env=env_new
        ).returncode
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(old_tree)], cwd=ROOT, capture_output=True)
        if args.keep:
            print(f"kept: {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
