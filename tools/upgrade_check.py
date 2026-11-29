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
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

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
        modules.apply_recommended(conn, one)  # the old recommended start: only the Service of the Workshop on
        modules.set_vehicle_enabled(conn, two, "tasks", False)  # mixed Workshop switches
        modules.set_vehicle_enabled(conn, two, "mods", False)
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
                ((one, f"2025-01-01T00:{(i // 60) % 60:02d}:{i % 60:02d}+00:00#{i}", 50.0 + i * 1e-6, 8.0, 40) for i in range(200_000)),
            )
            conn.executemany(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_total, full_tank) VALUES (?,?,?,?,?,1)",
                ((one, f"2024-{1 + i % 12:02d}-{1 + i % 27:02d}", 5000 + i, 40.0, 60.0) for i in range(30_000)),
            )
        for vid in (one, two, gas):
            info["cars"][str(vid)] = {
                "slug": conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()[0],
                "off": sorted(modules.vehicle_off(conn, vid)),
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
    info["counts"] = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}  # noqa: S608 (names from the schema)
    info["settings"] = dict(con.execute("SELECT key, value FROM settings"))
    con.close()
    (out_dir / "info.json").write_text(json.dumps(info, indent=1))
    print(f"seeded with {info['old_version']} (schema {info['schema']}): {sum(info['counts'].values())} rows in {len(tables)} tables")
    return 0


# ---------------------------------------------------------------------------------------------------------------- the new code starts on the copy

PAGES = (  # per car: what a person opens (and the old addresses of the Workshop and the Trips)
    "",
    "/security",
    "/map",
    "/e/trips",
    "/e/trips?tab=analysis",
    "/e/trips?tab=counters",
    "/e/trips?tab=odometer",
    "/e/fuel",
    "/e/service",
    "/e/tasks",
    "/e/parts",
    "/e/mods",
    "/e/tires",
    "/e/appointments",
    "/report",
    "/docs",
    "/manual",
    "/e/fixed",
    "/invoices",
    "/edit",
    "/integrations",
    "/plugins",
    "/e/counters",  # old address: the km counters were a page of their own
    "/odometer",  # old address: the odometer readings
    "/e/trips?ap=2",  # old: the page of the appointments list
    "/e/trips?opage=2",  # old: the page of the readings list
)
SHARED = ("/", "/vehicles", "/more", "/about", "/settings/car", "/settings/user", "/settings/system", "/integrations")


def _request(client, path: str):
    res = client.get(path, follow_redirects=False)
    hops = 0
    while res.status_code in (301, 302, 303, 307, 308) and hops < 3:
        res = client.get(res.headers["location"], follow_redirects=False)
        hops += 1
    return res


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
    schema = con.execute("PRAGMA user_version").fetchone()[0]
    check(schema == len(db.MIGRATIONS), f"schema {info['schema']} -> {schema} (the new code knows {len(db.MIGRATIONS)}), {took:.2f} s")
    check(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "integrity_check ok")
    check(not con.execute("PRAGMA foreign_key_check").fetchall(), "foreign_key_check: no row without its car")
    dropped = [k for k in info["settings"] if k == "nav.slots" or k.startswith("nav.slots.")]
    for table, old_n in info["counts"].items():
        new_n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # noqa: S608 (names from the schema)
        wanted = old_n - (len(dropped) if table == "settings" else 0)
        check(
            new_n == wanted,
            f"{table}: {old_n} rows before, {new_n} after"
            + (f" ({len(dropped)} stored navigation orders are dropped on purpose)" if table == "settings" and dropped else ""),
        )
    new_settings = dict(con.execute("SELECT key, value FROM settings"))
    for key, value in sorted(info["settings"].items()):
        if key not in new_settings:
            notes.append(f"setting dropped: {key}")
        elif new_settings[key] != value:
            notes.append(f"setting changed: {key}: {value!r} -> {new_settings[key]!r}")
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

    print("D. backups of the old release restore in the new code")
    with db.tx() as conn:
        cars_before = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        try:
            new_id = vehiclebackup.restore(conn, (Path(out) / "car-backup.zip").read_bytes(), "")
            check(
                new_id is not None and conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == cars_before + 1,
                "a car backup of the old release comes back as a car",
            )
            slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (new_id,)).fetchone()[0]
        except Exception as exc:  # noqa: BLE001 (a failure of the check is the answer)
            check(False, f"car backup restore failed: {exc!r}")
            slug = None
    if slug:
        res = _request(client, f"/v/{slug}/e/service")
        check(res.status_code == 200, f"the restored car opens ({res.status_code})")
    try:
        backup.restore((Path(out) / "system-backup.zip").read_bytes(), "")
        check(True, "the system backup of the old release restores")
        with db.tx() as conn:
            slugs = [r[0] for r in conn.execute("SELECT slug FROM vehicles")]
        bad = [s for s in slugs if _request(client, f"/v/{s}").status_code != 200]
        check(not bad and len(slugs) >= 3, f"{len(slugs)} cars open after the system restore" + (f" (not: {bad})" if bad else ""))
    except Exception as exc:  # noqa: BLE001
        check(False, f"system backup restore failed: {exc!r}")

    print("E. the Plugin API is only extended")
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
    ap.add_argument("--mode", choices=("seed", "verify"), help=argparse.SUPPRESS)
    ap.add_argument("--data", help=argparse.SUPPRESS)
    ap.add_argument("--out", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.mode == "seed":
        return seed(args.data, args.out, args.big)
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
