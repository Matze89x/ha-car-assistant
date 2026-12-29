#!/usr/bin/env python3
"""Make every picture of docs/screenshots/<lang>/ again, from the made-up demo cars, with a headless Chrome.

  python tools/make_screenshots.py [--only name,name] [--langs en,de] [--out docs/screenshots] [--hybrid]

``--hybrid`` makes only the pictures of the plug-in hybrid (a THIRD demo car: the other pictures are made from two cars and keep that look).

Needs Google Chrome (or set CHROME=/path/to/chrome). Runs the app itself on a free port with an empty temporary data folder, fills it with the two
demo cars of tools/demo_data.py and takes the pictures; nothing of a real installation is read. Desktop pictures are 1200 px wide, phone pictures
500 px wide at double density (Chrome never makes a window narrower than 500 px; the pages use their phone layout up to 520 px).
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "carassistant" / "app"))
sys.path.insert(0, str(ROOT / "tools"))

CHROME = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
DIESEL, EV, PHEV = (
    "demo-diesel",
    "demo-electric",
    "demo-hybrid",
)  # (the plug-in hybrid exists only where seed() is asked for it: the design checks do)
INVOICE_OPEN = 1  # the first of the two papers that wait to be booked in the first demo car (the papers of tools/demo_data.py are plain files)
COMPACT = "demo-compact"  # a plain car with no data from the car: its dashboard shows the odometer plate you can turn over and type on
SCENES = (
    "odometer-photo",
    "fuel-scan",
    "registration-scan",
    "invoice-window",
    "connections-map",
    "coding",
    "additive-plan",
    "appointments-calendar",
    "design-variants",
    "design-pages",
    "plugin-settings",
    "update-window",
    "wallbox",
    "mobile-wallbox",
)  # pictures that need a tap and a photo first (tools/cdp.py)

HYBRID = (
    "dashboard-hybrid",
    "fuel-hybrid",
)  # the pictures of the plug-in hybrid: they need the third demo car (``--hybrid``), no other picture does

# name, path, width, height (desktop pictures; the height cuts the page where it is still worth looking at)
DESKTOP = (
    ("dashboard-hybrid", f"/v/{PHEV}", 1200, 1250),  # tank and battery
    ("fuel-hybrid", f"/v/{PHEV}/fuel?kind=second", 1200, 1500),  # the Charging tab of the plug-in hybrid
    ("dashboard", f"/v/{DIESEL}", 1200, 1250),
    ("dashboard-map", f"/v/{DIESEL}", 1200, 2100),
    ("dashboard-ev", f"/v/{EV}", 1200, 1250),
    ("fuel", f"/v/{DIESEL}/fuel", 1200, 1300),
    (
        "charging",
        f"/v/{EV}/fuel?go=1",
        1200,
        1500,
    ),  # the Charging page of the electric car with a search done (made-up charging points: tools/demo_server.py)
    ("trips", f"/v/{DIESEL}/trips", 1200, 1500),  # the trips by month with the last 30 days as one slim bar; the other groups are tabs
    ("trip-analysis", f"/v/{DIESEL}/trips?tab=analysis&ap=all", 1200, 2200),  # the tab Analysis, the whole page: figures, driving style, short trips, the charts
    (
        "trip-odometer",
        f"/v/{DIESEL}/trips?tab=odometer",
        1200,
        1500,
    ),  # the tab Odometer readings: month by month, a plugin reports the odometer of the demo car
    (
        "trip-map",
        f"/v/{DIESEL}/trips?open=1",
        1200,
        2000,
        (240, 1240),
    ),  # the first trip of the demo car is open: its route on the map, coloured by speed
    ("service", f"/v/{DIESEL}/service", 1200, 1300),
    ("tires", f"/v/{DIESEL}/tires", 1200, 1300),
    ("mods", f"/v/{DIESEL}/mods", 1200, 1100),
    (
        "notice",
        f"/v/{DIESEL}/docs?m=err.required",
        1200,
        800,
    ),  # the one notice tile under the page header: an error message (red) above the page introduction
    ("tasks", f"/v/{DIESEL}/maintenance", 1200, 1300),
    ("appointments", f"/v/{DIESEL}/appointments", 1200, 1000),
    ("parts", f"/v/{DIESEL}/parts", 1200, 1000),
    ("report", f"/v/{DIESEL}/costs?g=month&n=12", 1200, 2000),
    ("invoice", f"/v/{DIESEL}/invoices/{INVOICE_OPEN}", 1200, 820),  # a paper, step 1 of 3: what was read from it, to look at
    ("invoice-category", f"/v/{DIESEL}/invoices/{INVOICE_OPEN}/category", 1200, 900),  # step 2: the category it is saved in
    ("invoice-save", f"/v/{DIESEL}/service?invoice={INVOICE_OPEN}", 1200, 830),  # step 3: the form of that entry, filled in from the paper
    ("files", f"/v/{DIESEL}/files", 1200, 900),
    ("security", f"/v/{DIESEL}/security", 1200, 1122),  # the tab Overview: the car in its cockpit and, under it, the tile of the scan
    ("passport", f"/v/{DIESEL}/vehicle", 1200, 1700),
    ("more", f"/v/{DIESEL}/more", 1200, 900),
    ("plugins", f"/v/{DIESEL}/plugins", 1200, 900),
    ("about", "/about", 1200, 1200),
    ("settings-user", "/settings/user", 1200, 1700),
    ("settings-car", f"/settings/car?car={DIESEL}", 1200, 2300),
    ("settings-system", "/settings/system", 1200, 3300),
)
MOBILE = (
    ("mobile-dashboard", f"/v/{DIESEL}", 500, 844),
    ("mobile-fuel", f"/v/{DIESEL}/fuel", 500, 844),
    ("mobile-welcome", "/setup/welcome", 500, 1700),  # step 2 of the first start: the six places
    ("mobile-start-done", f"/setup/done?next=/v/{DIESEL}", 500, 1100),  # the finish of the first start: the first steps
    ("mobile-trips", f"/v/{DIESEL}/trips", 500, 1500),
    ("mobile-trip-map", f"/v/{DIESEL}/trips?open=1", 500, 2400, (300, 1500)),
    ("mobile-tires", f"/v/{DIESEL}/tires", 500, 1100),
    ("mobile-invoice", f"/v/{DIESEL}/invoices/{INVOICE_OPEN}", 500, 760),
    ("mobile-invoice-category", f"/v/{DIESEL}/invoices/{INVOICE_OPEN}/category", 500, 1380),
    ("mobile-invoice-save", f"/v/{DIESEL}/service?invoice={INVOICE_OPEN}", 500, 940),
    ("mobile-report", f"/v/{DIESEL}/costs?g=month&n=12", 500, 1500),
    ("mobile-more", f"/v/{DIESEL}/more", 500, 844),
    ("mobile-settings-car", f"/settings/car?car={DIESEL}", 500, 1500),
)
# the same dashboard in every design: (picture, theme of the car, its colour)
DESIGNS = (
    ("design-classic", "", None),
    ("design-light", "custom-light", "#2f8cff"),
    ("design-dark", "custom-dark", "#3ddc84"),
    ("design-auto", "custom-auto", "#a855f7"),
)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _demo_plugins(conn, vid: int) -> None:
    """Two installed plugins, so that the checks and the pictures measure the TILE of a plugin: one with a service and three free buttons (the widest
    bar there is: Uninstall, Logs, Settings, three own buttons and the main button), one plain plugin that still has to be set up."""
    import json

    from carassistant import addons

    source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
    gateway = {
        "id": "demo-gateway",
        "kind": "plugin",
        "name": "Demo gateway",
        "version": "1.0",
        "author": "Example",
        "icon": "plug",
        "description": "A made-up plugin with a service, three buttons of its own and a log - it only exists to show the tile of a plugin.",
        "settings": [
            {"key": "account", "label": "Account", "type": "value"},
            {"key": "car_files", "label": "Files on the car", "type": "value"},
            {"type": "tab", "id": "connection", "label": "Connection"},
            {"key": "host", "label": "Address", "type": "text"},
            {"type": "tab", "id": "radio", "label": "Radio stations"},
            {
                "key": "stations",
                "label": "Stations",
                "type": "list",
                "name_label": "Name",
                "value_label": "Stream address",
                "columns": [{"key": "second", "label": "Second line"}, {"key": "logo", "label": "Logo address"}],
                "default": [
                    {"name": "Radio A", "value": "https://a.example/stream", "second": "News", "logo": "https://a.example/logo.png"}
                ],
            },
        ],
        "service": {
            "entry": "service/main.py",
            "python": ">=3.9",
            "requirements": [],
            "routes": [{"prefix": "/demo/", "public": False}],
        },
        "pages": [{"id": "docs", "kind": "frame", "title": "Documentation", "icon": "file-document-outline", "route": "/demo/docs/"}],
        "buttons": [
            {"id": "docs", "label": "Documentation", "icon": "file-document-outline", "page": "docs"},
            {"id": "wake", "label": "Wake the car", "icon": "power", "action": "/demo/wake"},
            {"id": "sync", "label": "Sync now", "icon": "refresh", "action": "/demo/sync", "confirm": "Fetch everything again?"},
            {
                "id": "logout",
                "label": "Log out",
                "icon": "lock-open-variant",
                "action": "/demo/logout",
                "place": "settings",
                "confirm": "Log out of the account?",
                "when": {"key": "account", "set": True},
            },
            {"id": "relogin", "label": "Change the login", "icon": "account", "page": "docs", "place": "settings"},
        ],
        "downloads": [
            {"label": "Car log", "path": "/demo/car.log"},
            {"label": "Signal data", "path": "/demo/signals.zip"},
            {"label": "Full export of everything the plugin keeps", "path": "/demo/export.zip", "place": "settings"},
        ],
        "bundles": [
            {
                "name": "install.zip",
                "label": "Update for the car",
                "note": "Replaces the program on the card.",
                "version": "1.4",
                "installed": "car_files",
                "entries": [{"from": "a.txt", "to": "mod/a.txt"}],
            },
            {
                "name": "uninstall.zip",
                "label": "Remove from the car",
                "version": "1.4",
                "installed": "car_files",
                "entries": [{"from": "b.txt", "to": "mod/b.txt"}],
            },
        ],
    }
    pk = addons.add(conn, vid, addons.parse_package(json.dumps(gateway).encode()), source, "0" * 64)
    conn.execute(  # logged in, and the car still holds an older version than the one on offer
        "UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"account": "Example account", "car_files": "1.2"}), pk)
    )
    cloud = {
        "id": "demo-cloud",
        "kind": "plugin",
        "name": "Demo cloud",
        "version": "1.0",
        "author": "Example",
        "icon": "cloud",
        "description": "A made-up plugin that logs in to an account; it still has to be set up.",
        "settings": [{"key": "user", "label": "User name", "type": "text"}, {"key": "password", "label": "Password", "type": "password"}],
        "setup": {
            "title": "Connect the account",
            "flow": [
                {
                    "id": "intro",
                    "type": "text",
                    "title": "Welcome",
                    "text": "Log in with the account you use in the car app.\n\n- Your details stay on this server.\n- Nothing is sent anywhere else.",
                },
                {"id": "login", "type": "form", "title": "Your account", "settings": ["user", "password"]},
                {"id": "needs", "type": "requirements", "requires": ["external_https"], "filled": ["user"]},
                {"id": "token", "type": "token", "text": "The token lets the plugin talk to Car Assistant."},
            ],
            "done_when": [{"token": True}, {"key": "user", "set": True}],
            "settings_after": True,
        },
        "buttons": [{"id": "login", "label": "Change the login", "icon": "account", "step": "login", "place": "settings"}],
    }
    addons.add(conn, vid, addons.parse_package(json.dumps(cloud).encode()))


# the made-up control units of the picture of the Coding page: address, component, software, hardware, revision, factory coding, current coding (the names
# and the notes are in the language of the picture)
CODING_UNITS = (
    ("09", "EX-1001-SW", "EX-1001-HW", "H04", "00 14 20 41 08 8C 00 50 3C 01 00 22", "00 14 20 45 08 8C 00 58 3C 01 00 22"),
    ("17", "EX-2002-SW", "EX-2002-HW", "H01", "0A 21 05 80 00 3F 12 04", "0A 21 05 80 00 3F 12 04"),
    ("5F", "EX-3003-SW", "EX-3003-HW", "H12", "04 00 7F 10 22 01", "04 00 7F 10 22 01"),
    ("A5", "EX-4004-SW", "EX-4004-HW", "H02", "01 03 00 FF 20 00 18", "01 03 00 FF 20 00 18"),
)  # fmt: skip
CODING_TEXT = {
    "en": {
        "units": (
            ("Central electronics", "Body control module"),
            ("Instrument cluster", "Display unit"),
            ("Information electronics", "Head unit"),
            ("Front sensors", "Driver assistance"),
        ),
        "notes": {"3.0": "Daytime running lights", "3.6": "Cornering light"},
        "group": "Comfort blinking (number of flashes)",
    },
    "de": {
        "units": (
            ("Zentralelektrik", "Bordnetzsteuergerät"),
            ("Kombiinstrument", "Anzeigeeinheit"),
            ("Infotainment", "Bedieneinheit"),
            ("Frontsensoren", "Fahrerassistenz"),
        ),
        "notes": {"3.0": "Tagfahrlicht", "3.6": "Abbiegelicht"},
        "group": "Komfortblinken (Anzahl der Blinkzyklen)",
    },
}


def _demo_coding(conn, vid: int, lang: str) -> None:
    """The integration *Coding* (the one of the standard source) on the electric car, with made-up control units: a coding as plain bytes, one of them
    changed in two bytes, a note on some bits and a group of two bits - what the picture of the Coding page shows."""
    from carassistant import addons, pagemods

    manifest = json.loads(
        (ROOT / "carassistant" / "app" / "carassistant" / "stdsource" / "integrations" / "coding" / "plugin.json").read_text(
            encoding="utf-8"
        )
    )
    source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
    pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
    conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    page = pagemods.page_of(pagemods.module(conn, vid, "coding"), "units")
    text = CODING_TEXT.get(lang, CODING_TEXT["en"])
    for n, ((addr, sw, hw, revision, old, new), (name, component)) in enumerate(zip(CODING_UNITS, text["units"], strict=True)):
        form = {
            "addr": addr,
            "name": name,
            "component": component,
            "sw": sw,
            "hw": hw,
            "revision": revision,
            "coding_old": old,
            "coding_new": new,
        }
        if n == 0:
            form["bitnotes"] = json.dumps({"coding_new": text["notes"]})
            form["bitgroups"] = json.dumps({"coding_new": {"3": [{"m": 12, "l": text["group"]}]}})
        pagemods.add(conn, vid, "coding", page, pagemods.parse(page, form))


def seed(data: Path, lang: str, phev: bool = False) -> None:
    """The demo cars, a user and an MCP key (so the settings pages show their full cards), in the language of the pictures."""
    os.environ["CARASSISTANT_DATA"] = str(data)
    os.environ["CARASSISTANT_DEV"] = "1"
    import demo_data

    from carassistant import accounts, config, db, docfiles, mcp, slugs, summary

    config.forget_external()  # a second language in the same process must not inherit the first one's address (the password rules are strict with one)
    config.forget_settings()
    db.migrate()
    with db.tx() as conn:
        db.set_setting(conn, "setup.language", "1")
        db.set_setting(conn, "language", lang)
        for electric, name in ((False, "Demo Diesel"), (True, "Demo Electric"), *((("phev", "Demo Hybrid"),) if phev else ())):
            vid = demo_data.create(conn, electric=electric is True, phev=electric == "phev")
            conn.execute("UPDATE vehicles SET name = ?, slug = ? WHERE id = ?", (name, slugs.unique(conn, name, vid), vid))
            for n, (number, day_ago, total, work) in enumerate(
                (("2026-0042", 12, 184.50, "inspection"), ("2026-0017", 40, 96.80, "oil")), start=1
            ):
                found = {  # what the reading of an invoice would have found (the invoice page and the list show it)
                    "date": (date.today() - timedelta(days=day_ago)).isoformat(), "amount": total, "net": round(total / 1.19, 2),
                    "vat": round(total - total / 1.19, 2), "checked": True, "guess": False, "vendor": "Example Garage GmbH", "number": number,
                    "odometer": None, "kind": "service", "fixed_kind": "other", "every": "once", "work": work, "doc_type": None, "fuel": None,
                    "found": ["date", "amount", "vendor", "number"], "how": "pdf",
                }  # fmt: skip
                docfiles.add(
                    conn, vid, "invoice.txt", ("Example invoice.\n" * 6).encode("utf-8"), category="invoice", title=f"Example Garage GmbH {number}",
                    mime="text/plain", doc_date=found["date"], amount=total, extract=json.dumps(found),
                )  # fmt: skip
            conn.execute(  # a refuel the car noticed and that waits for its receipt: the reminder on the fuel page and an entry that is still unfinished
                "INSERT INTO fuel(vehicle_id, date, odometer_km, full_tank, auto_kind, auto_rise, auto_at, auto_open) VALUES(?,?,?,1,?,62,?,1)",
                (
                    vid,
                    date.today().isoformat(),
                    # a reading that does not fit, on purpose (the odometer plate then asks to look); on the diesel it lies after the last demo refuel,
                    # else the next one would span a few kilometres and the consumption tile would show thousands of litres
                    summary.current_odometer(conn, vid) - 400 if electric is False else 85_100,
                    "charge" if electric is True else "tank",
                    datetime.now().strftime("%Y-%m-%dT%H:%M"),
                ),
            )
        vid = conn.execute(
            "INSERT INTO vehicles (name, make, model, fuel_type, plate) VALUES ('Demo Compact', 'Example', 'Compact', 'diesel', 'EF-GH 456')"
        ).lastrowid
        conn.execute("UPDATE vehicles SET slug = ? WHERE id = ?", (slugs.unique(conn, "Demo Compact", vid), vid))
        today = date.today()
        for days, km in ((70, 84_200), (35, 84_900), (3, 85_640)):  # the last reading is a little below what the photo of the cluster shows
            conn.execute(
                "INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, ?, ?, 'manual')",
                (vid, (today - timedelta(days=days)).isoformat(), km),
            )
        for days, km, litres in ((36, 84_250, 41.2), (12, 85_150, 39.8)):
            conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station) VALUES (?, ?, ?, ?, 1.659, ?, 1, 'Example Fuel')",
                (vid, (today - timedelta(days=days)).isoformat(), km, litres, round(litres * 1.659, 2)),
            )
        accounts.create_user(conn, "demo", "correct horse battery staple", admin=True)
        _demo_plugins(conn, conn.execute("SELECT id FROM vehicles WHERE name = 'Demo Diesel'").fetchone()[0])
        _demo_coding(conn, conn.execute("SELECT id FROM vehicles WHERE name = 'Demo Electric'").fetchone()[0], lang)
        db.set_setting(conn, "ext.url", "https://car.example.com")
        db.set_setting(conn, "map.tiles", "1")  # the maps of the trips and the position show real map tiles in the pictures
    config.forget_external()
    config.forget_settings()
    with db.tx() as conn:
        mcp.set_level(conn, "read")
        mcp.renew_key(conn)


def wait_for(url: str, seconds: float = 90) -> None:
    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=2).read()
            return
        except Exception:
            time.sleep(0.5)
    raise SystemExit(f"the app did not start: {url}")


def shot(base: str, path: str, out: Path, width: int, height: int, scale: int, crop: tuple[int, int] | None = None) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        f"--force-device-scale-factor={scale}",
        f"--window-size={width},{height}",
        "--virtual-time-budget=6000",
        f"--screenshot={out}",
        base + path,
    ]
    subprocess.run(cmd, check=True, capture_output=True, timeout=90)
    if (
        crop
    ):  # a tall picture of which only a band is worth showing (the open trip with its map); needs Pillow, else the whole picture stays
        try:
            from PIL import Image

            with Image.open(out) as im:
                im.crop((0, crop[0] * scale, im.width, min(im.height, crop[1] * scale))).save(out)
        except ImportError:
            pass


def first_start_functions(base: str, data: Path, out: Path, out_extras: Path) -> None:
    """Step 4 of the first start - *What do you want to use?* - the way a NEW installation sees it: every function on, at the very bottom the block *Extras*
    (Home Assistant and Coding, both off). The demo data has an account and a finished guide (the other pictures need them), so for these two pictures the guide
    is "still going on" for a moment - nobody has an account, the finish flag is gone - and both come back afterwards: the top of the page, then its bottom."""
    from cdp import Browser

    with sqlite3.connect(data / "carassistant.db") as conn:
        conn.row_factory = sqlite3.Row
        users = conn.execute("SELECT * FROM users").fetchall()
        done = conn.execute("SELECT value FROM settings WHERE key = 'setup.access_done'").fetchone()
        conn.execute("DELETE FROM users")
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    try:
        shot(base, "/setup/functions", out, 500, 844, 2)
        with Browser() as b:
            b.open(base + "/setup/functions", 500, 3000, 2, settle=1.0)  # a window as tall as the page: the clip below lies inside it
            height = b.run(
                "Math.ceil(Math.max.apply(null, [].map.call(document.querySelectorAll('.content > *, main > *'), function (e) { var r = e.getBoundingClientRect(); return r.height ? r.bottom + scrollY : 0; }).concat([300]))) + 24"
            )
            b.shot(out_extras, clip=(0, max(0, height - 844), 500, 844), scale=1)  # the last screen of the page: the extras and the buttons
    finally:
        with sqlite3.connect(data / "carassistant.db") as conn:
            for row in users:
                names = ", ".join(row.keys())
                conn.execute(f"INSERT INTO users ({names}) VALUES ({', '.join('?' for _ in row.keys())})", tuple(row))
            if done is not None:
                conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('setup.access_done', ?)", (done[0],))


UPDATE_PACKAGE = {  # a made-up package for the picture of the update window: installed in 1.0.0, offered in 1.2.0
    "id": "example-weather",
    "kind": "plugin",
    "name": "Weather tile",
    "version": "1.0.0",
    "description": "A small weather tile for the dashboard.",
    "author": "Example",
    "settings": [],
    "l10n": {"de": {"name": "Wetterkachel", "description": "Eine kleine Wetterkachel für die Startseite."}},
}
UPDATE_CHANGELOG = {
    "": """# Changelog

## 1.2.0 - 2026-11-27
### Added
- A forecast for the next **three days** on the tile
- New setting `units`: show °C or °F

### Fixed
- The tile showed the wrong day around midnight

## 1.1.0 - 2026-10-30
- Wind speed on the tile
- Fewer requests: the weather is read once an hour

## 1.0.0 - 2026-09-14
- First version
""",
    ".de": """# Änderungen

## 1.2.0 - 2026-11-27
### Neu
- Eine Vorhersage für die **nächsten drei Tage** auf der Kachel
- Neue Einstellung `units`: °C oder °F anzeigen

### Behoben
- Die Kachel zeigte um Mitternacht den falschen Tag

## 1.1.0 - 2026-10-30
- Windgeschwindigkeit auf der Kachel
- Weniger Anfragen: das Wetter wird einmal pro Stunde gelesen

## 1.0.0 - 2026-09-14
- Erste Version
""",
}


def update_window(b, base: str, out: Path) -> None:
    """The window that opens on *Update available*: both versions and the changelog of the package. A made-up package is installed on the first demo car, its
    source offers a newer version and keeps the changelog (as if it had been read a minute ago: nothing goes online); everything is taken away again."""
    import json

    from carassistant import addons, db

    pid = UPDATE_PACKAGE["id"]
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()["id"]
        source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(UPDATE_PACKAGE).encode()), source)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        conn.execute(
            "INSERT INTO source_packages(source_id, kind, pkg_id, name, description, version, icon) VALUES(?,?,?,?,?,?,?)",
            (source, "plugin", pid, UPDATE_PACKAGE["name"], "", "1.2.0", ""),
        )
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        for suffix, text in UPDATE_CHANGELOG.items():
            conn.execute(
                "INSERT INTO source_cache(source_id, path, etag, body, checked_at) VALUES(?,?,?,?,?)",
                (source, f"plugins/{pid}/CHANGELOG{suffix}.md", "demo", text.encode(), now),
            )
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        b.open(f"{base}/v/{DIESEL}/plugins", 500, 900, 2, settle=1.0)
        b.run("document.querySelector('button.addon-status.upd').click()")
        b.wait_for("document.querySelector('dialog.upd-dlg .upd-log[data-state=done]')")
        time.sleep(0.8)
        x, y, w, h = b.run(
            "(function(){var r=document.querySelector('dialog.upd-dlg').getBoundingClientRect();return [r.left,r.top,r.width,r.height];})()"
        )
        b.shot(
            out, clip=(max(0, x - 14), max(0, y - 14), min(500, w + 28), h + 28), scale=1
        )  # the window with a little of the dimmed page around it
    finally:
        with db.tx() as conn:
            conn.execute("DELETE FROM vehicle_addons WHERE id = ?", (pk,))
            conn.execute("DELETE FROM source_packages WHERE source_id = ? AND pkg_id = ?", (source, pid))
            conn.execute("DELETE FROM source_cache WHERE source_id = ? AND path LIKE ?", (source, f"plugins/{pid}/%"))


def wallbox_card(b, base: str, out_root: Path, lang: str, only: set[str]) -> None:
    """The wallbox card of the Charging page: the electric demo car stands at its wallbox two hours into a charge (made-up values, tools/demo_data.py); what the
    car said before comes back afterwards."""
    import demo_data

    from carassistant import db

    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (EV,)).fetchone()["id"]
        before = [tuple(r) for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vid,))]
        demo_data.wallbox_live(conn, vid)
    try:
        for name, width, height, scale in (("wallbox", 1000, 1300, 1), ("mobile-wallbox", 500, 1500, 2)):
            if only and name not in only:
                continue
            b.open(f"{base}/v/{EV}/fuel", width, height, scale, settle=1.5)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('wb').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            out = out_root / lang / f"{name}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            b.shot(out, clip=(max(0, x - 8), max(0, y - 8), min(width, w + 16), h + 16), scale=1)
            print(lang, name, flush=True)
    finally:
        with db.tx() as conn:
            conn.execute("DELETE FROM live WHERE vehicle_id = ?", (vid,))
            conn.executemany("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", [(vid, *row) for row in before])
            conn.execute("DELETE FROM charge_sessions WHERE vehicle_id = ? AND ended IS NULL", (vid,))


def compose(photo: bytes, screen: Path, out: Path, photo_height: int | None = 760) -> None:
    """The photo on the left, an arrow, the picture of the app on the right: what the person holds up and what the app makes of it."""
    import io

    from PIL import Image, ImageDraw

    left = Image.open(io.BytesIO(photo)).convert("RGB")
    right = Image.open(screen).convert("RGB")
    photo_height = photo_height or right.height  # None: the photo is as tall as the picture of the app
    left = left.resize((round(left.width * photo_height / left.height), photo_height), Image.LANCZOS)
    if right.height > photo_height:  # the picture of the app is never taller than the photo
        right = right.crop((0, 0, right.width, photo_height))
    gap = 110
    height = max(left.height, right.height) + 60
    sheet = Image.new("RGB", (left.width + gap + right.width + 80, height), (13, 16, 22))
    sheet.paste(left, (30, (height - left.height) // 2))
    sheet.paste(right, (30 + left.width + gap, (height - right.height) // 2))
    d = ImageDraw.Draw(sheet)
    x0, x1, y = 30 + left.width + 24, 30 + left.width + gap - 24, height // 2
    d.line((x0, y, x1, y), fill=(226, 0, 26), width=8)
    d.polygon([(x1 + 12, y), (x1 - 14, y - 22), (x1 - 14, y + 22)], fill=(226, 0, 26))
    if sheet.width > 1800:  # the pictures of the documentation are not wider than they are shown
        sheet = sheet.resize((1800, round(sheet.height * 1800 / sheet.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)


def _demo_additive() -> None:
    """The integration *Additive* (the one of the standard source) on the first car with a plan that is made up: two made-up additives, five stops, three
    refuels that went by (one with the additive, answered yes) and a fourth that has left the question open - what the pictures of the Additive plan show.
    In this process: the data folder of ``seed``."""
    import json
    from datetime import UTC, datetime

    from carassistant import addons, config, db, reminders, summary

    config.forget_settings()
    manifest = json.loads(
        (ROOT / "carassistant" / "app" / "carassistant" / "stdsource" / "integrations" / "additive" / "plugin.json").read_text(
            encoding="utf-8"
        )
    )
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
        source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        reminders.status(conn, vid)  # the first look: the count starts now
        reminders.plan_save(
            conn,
            vid,
            "additive",
            "additive",
            stops="0,1,0,2,0",
            choices=[
                {"name": "Example Cleaner", "amount": "250", "unit": "ml"},
                {"name": "Sample Booster", "amount": "0.15", "unit": "l"},
                {},
                {},
            ],
            on=True,
            range_km=200,
        )
        today = datetime.now(UTC).date()
        reading = summary.current_odometer(conn, vid) or 86_000  # (once: every refuel added here would move it)
        for step, days in enumerate((21, 14, 7, 0)):
            odometer = reading - days * 40
            before = conn.execute("SELECT MAX(odometer_km) FROM fuel WHERE vehicle_id = ? AND odometer_km < ?", (vid, odometer)).fetchone()[0]
            litres = round((odometer - before) * 0.055, 1) if before else 45  # (as much as the car burns since the refuel before)
            conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, full_tank) VALUES(?,?,?,?,1)",
                (vid, (today - timedelta(days=days)).isoformat(), odometer, litres),
            )
            reminders.status(conn, vid)
            if step == 1:  # the refuel with the first additive: the answer is yes
                reminders.plan_answer(conn, vid, "additive", "additive", True)
        row_id, state = reminders._state_row(
            conn, vid, "additive"
        )  # the answer was given on the day of the refuel (not a minute ago): the picture reads right
        for line in state["additive"]["hist"]:
            line["at"] = f"{line['date']}T17:40:00+00:00"
            if line.get("answered"):
                line["answered"] = f"{line['date']}T17:42:00+00:00"
        reminders._save_state(conn, vid, "additive", row_id, state)
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'range_km', '170', ?) ON CONFLICT(vehicle_id, key) DO UPDATE SET value = excluded.value",
            (vid, datetime.now(UTC).isoformat()),
        )


def connect_demo_plugins() -> None:
    """Two made-up plugins that have talked to the Plugin API (in this process: the data folder of ``seed``), so that the connection map has lines."""
    import json

    from carassistant import db, linkmap

    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
        for addon_id, name, icon in (("demo-connector", "Demo connector", "plug"), ("cloud-account", "Cloud account", "cloud")):
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at, active) VALUES(?, 'plugin', ?, ?, 'configured', '{}', '2026-01-01', 1)",
                (vid, addon_id, json.dumps({"id": addon_id, "kind": "plugin", "name": name, "version": "1", "icon": icon})),
            )
        pre = ["", "api", "v1", "vehicles", str(vid)]

        def call(addon: str, method: str, what: str, body=None) -> None:
            linkmap.record(conn, vid, addon, method, pre + [what], body)

        for km, ign, fuel in ((86020, "on", 42), (86031, "off", 41), (86044, "off", 40)):
            linkmap._seen.clear()
            call(
                "demo-connector",
                "POST",
                "data",
                {"odometer_km": km, "ignition": ign, "fuel_level_pct": fuel, "range_km": 520 - (42 - fuel) * 12},
            )
        linkmap._seen.clear()
        call(
            "demo-connector",
            "POST",
            "data",
            {
                "position": {"lat": 52.52, "lon": 13.405},
                "speed_kmh": 0,
                "doors": {"fl": "closed", "fr": "closed"},
                "tyre_pressure_bar": {"fl": 2.4, "fr": 2.4, "rl": 2.5, "rr": 2.5},
            },
        )
        call("demo-connector", "GET", "control")
        call("demo-connector", "POST", "logs", {"lines": ["connected", "reading"]})
        call("cloud-account", "POST", "data", {"battery_12v_v": 12.6, "outside_temp_c": 7.5, "service_due_km": 4200})
        call("cloud-account", "GET", "data")
        call("cloud-account", "POST", "track", {"points": [{"lat": 52.5, "lon": 13.4}]})
        call("cloud-account", "POST", "refuel", {"amount": 41.2, "price_per_unit": 1.659})
        conn.execute(
            "UPDATE signal_state SET last_ts = ? WHERE addon_id = 'cloud-account' AND name = 'service_due_km'",
            ((date.today() - timedelta(days=3)).isoformat() + "T10:00:00+00:00",),
        )


def scenes(base: str, out_root: Path, lang: str, only: set[str]) -> None:
    """The pictures that show a tap and a photo: the odometer plate turned over with a photo of the cluster read, the fill-up form with a receipt read."""
    import demo_photos
    from cdp import Browser, upload_script

    note = "(function(){var n=document.querySelector('%s');return !!n && !n.hidden && !n.classList.contains('busy');})()"
    with Browser() as b, tempfile.TemporaryDirectory() as tmp:
        if not only or "odometer-photo" in only:
            b.open(f"{base}/v/{COMPACT}", 520, 900, 2)
            b.run("document.querySelector('.odo-front').click()")  # a tap on the odometer turns it over to the entry
            time.sleep(1.2)
            photo = demo_photos.cluster_photo(odometer=86_020, trip=24.5)
            b.run(upload_script(".odo-flip [data-scan-file]", photo, "cluster.jpg", "image/jpeg"))
            b.wait_for(note % ".odo-flip [data-scan-note]")
            time.sleep(1.0)
            x, y, w, h = b.run(
                "(function(){var f=document.querySelector('.odo-flip').getBoundingClientRect(),n=document.querySelector('.odo-flip [data-scan-note]').getBoundingClientRect();"
                "return [f.left+scrollX,f.top+scrollY,f.width,Math.max(f.bottom,n.bottom)-f.top];})()"
            )
            screen = Path(tmp) / "odo.png"
            b.shot(screen, clip=(max(0, x - 18), max(0, y - 6), min(520, w + 36), h + 10), scale=2)
            compose(photo, screen, out_root / lang / "odometer-photo.png")
            print(lang, "odometer-photo", flush=True)
        if not only or "connections-map" in only:
            connect_demo_plugins()
            b.open(f"{base}/v/{DIESEL}/plugins/connections", 1800, 1500, 1, settle=1.0)  # a wide window: the whole map fits and reads well
            b.wait_for("document.getElementById('lmz').classList.contains('ready')")
            time.sleep(0.4)
            b.run(
                "document.querySelector('.lmz-ch[data-id=\"odometer_km\"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))"
            )  # a click opens everything about it below
            b.wait_for("document.querySelectorAll('.lmz-sig').length > 0")
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('lmz').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            screen = Path(tmp) / "map.png"
            b.shot(screen, clip=(x - 8, y - 8, w + 16, h + 16), scale=1)
            out = out_root / lang / "connections-map.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            screen.replace(out)
            print(lang, "connections-map", flush=True)
        if not only or "fuel-scan" in only:
            b.open(f"{base}/v/{COMPACT}/fuel#fuel-add", 520, 1000, 2, settle=3.5)  # the link opens the form of a new fill-up
            photo = demo_photos.receipt_photo(lang=lang, odometer=86_020)
            b.run(upload_script("#fuel-add [data-scan-file]", photo, "receipt.jpg", "image/jpeg"))
            b.wait_for(note % "#fuel-add [data-scan-note]")
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('fuel-add').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            screen = Path(tmp) / "fuel.png"
            b.shot(screen, clip=(max(0, x - 10), max(0, y - 10), min(520, w + 20), h + 20), scale=2)
            compose(photo, screen, out_root / lang / "fuel-scan.png", photo_height=None)
            print(lang, "fuel-scan", flush=True)
        if not only or "registration-scan" in only:
            # the vehicle passport of a plain car after a (made-up) registration certificate was read (a new car asks for the basics only - the scan is in the passport): the scan card, the basics and the first open group - and the certificate itself
            import practice_registration

            sample = practice_registration.samples()[0]  # the made-up diesel station wagon: every value of it is invented
            sheet = out_root / lang / "registration-sample.jpg"
            sheet.parent.mkdir(parents=True, exist_ok=True)
            sheet.write_bytes(practice_registration.for_docs(sample.data))
            b.open(
                f"{base}/v/{COMPACT}/vehicle?mode=form", 1200, 2700, 1, settle=1.0
            )  # (tall: the picture reaches below the hero of the page; the plain car has empty fields, so the certificate fills them)
            b.run(upload_script('[data-reg-file="file"]', sample.data, "certificate.jpg", "image/jpeg"))
            b.wait_for(note % "[data-reg-note]")  # (the window opened by itself when the reading was over)
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('regdlg').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(
                out_root / lang / "registration-window.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1
            )  # the window with its answer
            b.run("document.querySelector('#regdlg .form-bar [data-close]').click()")
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var c=document.querySelector('.vform').getBoundingClientRect(),g=document.querySelector('input[name=vin]').closest('label').getBoundingClientRect();"
                "return [c.left+scrollX,c.top+scrollY,c.width,g.bottom-c.top];})()"
            )
            b.shot(
                out_root / lang / "registration-scan.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 30), scale=1
            )  # the form behind it: the marked fields (down to the VIN with its hint)
            print(lang, "registration-scan", flush=True)
        if not only or "invoice-window" in only:
            # the window of the button Scan (top right of the fixed costs): what happens to a document, and the two ways in
            b.open(f"{base}/v/{DIESEL}/fixed", 1200, 900, 1, settle=1.0)
            b.run("document.querySelector('[data-open=invdlg]').click()")
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('invdlg').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(out_root / lang / "invoice-window.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            print(lang, "invoice-window", flush=True)
        if not only or "coding" in only:
            # the Coding page: the first control unit is opened and its first changed byte chosen (the window ends right below the list of the changes)
            b.open(f"{base}/v/{EV}/pages/coding", 1200, 1470, 1, settle=1.0)
            b.wait_for("document.querySelector('.pm-unit .pm-byte')", seconds=15)
            b.run("document.querySelector('.pm-unit').open = true")
            time.sleep(0.6)  # opening a unit chooses its first byte (after the event) ...
            b.run(
                "(function(){var c=document.querySelector('.pm-unit').querySelectorAll('.pm-byte.ch');if(c.length){c[0].click();}})()"
            )  # ... then the changed one
            time.sleep(0.8)
            out = out_root / lang / "coding.png"
            b.shot(out)  # the window as it is
            print(lang, "coding", flush=True)
        if not only or "additive-plan" in only:
            # the Additive plan: the window with the question open, then the editor (the stops as rows, the additives, the reminder)
            _demo_additive()
            b.open(f"{base}/v/{DIESEL}/pages/additive", 1200, 1230, 1, settle=1.0)
            b.wait_for("document.querySelector('[data-plan]')", seconds=15)
            time.sleep(0.5)
            b.shot(out_root / lang / "additive-plan.png")
            b.run(
                "document.querySelector('.page-head [data-open=\"plan-info\"]').click()"
            )  # the (i) at the top right: the window "How it works"
            time.sleep(0.6)
            x, y, w, h = b.run(
                "(function(){var r=document.getElementById('plan-info').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(out_root / lang / "additive-plan-info.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            b.open(f"{base}/v/{DIESEL}/pages/additive", 1200, 2300, 1, settle=1.0)
            b.run("[].forEach.call(document.querySelectorAll('[data-win-edit]'), function (e) { e.click(); })")
            time.sleep(0.6)
            b.shot(out_root / lang / "additive-plan-edit.png")
            b.open(f"{base}/v/{DIESEL}", 1200, 1300, 1, settle=1.0)  # the widget on Home: it stands first and shows the open question
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.querySelector('[data-k=\"x-additive-additive\"]').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(out_root / lang / "additive-widget.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            print(lang, "additive-plan", flush=True)
        if not only or "appointments-calendar" in only:
            # the calendar of the appointments: the month of the next open appointment with its day chosen (the appointments of the day and the button that adds one)
            from datetime import date as _date

            from carassistant import db

            with db.tx() as conn:
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
                row = conn.execute(
                    "SELECT due_date FROM appointments WHERE vehicle_id = ? AND done = 0 AND month_only = 0 AND due_date >= ? ORDER BY due_date LIMIT 1",
                    (vid, _date.today().isoformat()),
                ).fetchone()
            day = row[0] if row else _date.today().isoformat()
            b.open(f"{base}/v/{DIESEL}/appointments?month={day[:7]}&day={day}", 1200, 1500, 1, settle=1.0)
            x, y, w, h = b.run(
                "(function(){var r=document.querySelector('.cal').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(out_root / lang / "appointments-calendar.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            print(lang, "appointments-calendar", flush=True)
        if not only or "design-variants" in only:
            # the page patterns for plugin authors (tools/design_variants.py): every kind of setting and of row field, one picture per tab
            import json as _json

            import design_variants

            from carassistant import addons, db

            with db.tx() as conn:
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
                source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
                pk = addons.add(
                    conn, vid, addons.parse_package(_json.dumps(design_variants.manifest()).encode()), source, "0" * 64
                )
                conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
            for tab in ("fields", "choices", "switches", "two", "status", "rows"):
                b.open(f"{base}/v/{DIESEL}/plugins/{pk}/settings", 1000, 3400, 1, settle=1.0)
                b.run(f"document.querySelector('[data-tab=\"{tab}\"]').click()")
                time.sleep(0.6)
                x, y, w, h = b.run(
                    "(function(){var p=document.querySelector('[data-tab-panel]:not([hidden])'),c=p.closest('section,.card')||p,"
                    "r=c.getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
                )
                b.shot(out_root / lang / f"pattern-{tab}.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, min(h, 2300) + 20), scale=1)
                if tab == "rows":  # the rows that fold get a picture of their own: the whole tab is too long for one
                    x, y, w, h = b.run(
                        "(function(){var r=document.querySelector('[data-items=\\\"folding\\\"]').getBoundingClientRect();"
                        "return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
                    )
                    b.shot(out_root / lang / "pattern-folding.png", clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            with db.tx() as conn:
                conn.execute("DELETE FROM vehicle_addons WHERE id = ?", (pk,))
            print(lang, "design-variants", flush=True)
        if not only or "design-pages" in only:
            # the pages an integration can have (tools/design_pages.py), filled with made-up values
            import json as _json

            import design_pages

            from carassistant import addons, db

            with db.tx() as conn:
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
                source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
                package = _json.dumps(design_pages.manifest("integration")).encode()
                pk = addons.add(conn, vid, addons.parse_package(package), source, "0" * 64)
                conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
                design_pages.seed(conn, vid)
            shots = {"rings": "diagrams?g=rings", "bars": "diagrams?g=bars", "numbers": "diagrams?g=numbers", "tiles": "tiles", "table": "table", "chart": "chart"}
            shots |= {"entries": "entries", "values": "values", "manual": "manual"}  # (docs/plugin-gallery.md)
            for name, path in shots.items():
                b.open(f"{base}/v/{DIESEL}/pages/design-pages-integration/{path}", 1000, 1200, 1, settle=1.8)
                x, y, w, h = b.run(
                    "(function(){var m=document.querySelector('main'),k=[...m.children].filter(e=>e.offsetHeight),a=m.getBoundingClientRect(),"
                    "z=k[k.length-1].getBoundingClientRect();return [a.left+scrollX,a.top+scrollY,a.width,z.bottom-a.top];})()"
                )
                b.shot(out_root / lang / f"pages-{name}.png", clip=(x, y, w, h + 12), scale=1)
            with db.tx() as conn:
                conn.execute("DELETE FROM vehicle_addons WHERE id = ?", (pk,))
                for table in ("module_rows", "vehicle_signals", "series_samples"):
                    column = "addon_id = 'design-pages-integration'" if table == "module_rows" else f"{'name' if table == 'vehicle_signals' else 'series'} LIKE 'design_pages_integration.%'"
                    conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ? AND {column}", (vid,))
            print(lang, "design-pages", flush=True)
        if not only or "plugin-settings" in only:
            # the settings page of a plugin (the demo connector): the log card with the log on for three days, the uninstall card and the question it asks
            import json as _json

            from carassistant import addons, connectors, db

            manifest = _json.loads(
                (ROOT / "carassistant" / "app" / "carassistant" / "stdsource" / "plugins" / "demo-connector" / "plugin.json").read_text(
                    encoding="utf-8"
                )
            )
            with db.tx() as conn:
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (DIESEL,)).fetchone()[0]
                source = conn.execute("SELECT id FROM sources ORDER BY id LIMIT 1").fetchone()[0]
                pk = addons.add(conn, vid, addons.parse_package(_json.dumps(manifest).encode()), source, "0" * 64)
                conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
                connectors.set_plugin_debug(conn, vid, manifest["id"], True, 3)
            b.open(f"{base}/v/{DIESEL}/plugins/{pk}/settings", 1200, 1700, 1, settle=1.0)
            for path, card, name in (("settings", ".addon-danger", "plugin-uninstall.png"), ("log", ".addon-log-set", "plugin-log.png")):
                if path == "log":
                    b.open(f"{base}/v/{DIESEL}/log/{manifest['id']}", 1200, 1700, 1, settle=1.0)
                x, y, w, h = b.run(
                    "(function(){var r=document.querySelector('%s').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
                    % card
                )
                b.shot(out_root / lang / name, clip=(max(0, x - 10), max(0, y - 10), w + 20, h + 20), scale=1)
            b.open(f"{base}/v/{DIESEL}/plugins/{pk}/settings", 1200, 1700, 1, settle=1.0)  # (the dialog opens from the settings, not from the log page)
            b.run("document.querySelector('.addon-danger button.danger').click()")
            time.sleep(0.8)
            x, y, w, h = b.run(
                "(function(){var r=document.querySelector('#cdlg .cdlg-card').getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.width,r.height];})()"
            )
            b.shot(out_root / lang / "plugin-uninstall-dialog.png", clip=(max(0, x - 14), max(0, y - 14), w + 28, h + 28), scale=1)
            print(lang, "plugin-settings", flush=True)
        if not only or "update-window" in only:
            update_window(b, base, out_root / lang / "update-window.png")
            print(lang, "update-window", flush=True)
        if not only or only & {"wallbox", "mobile-wallbox"}:
            wallbox_card(b, base, out_root, lang, only)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--langs", default="en,de")
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--hybrid", action="store_true", help="only the pictures of the plug-in hybrid (a third demo car)")
    args = ap.parse_args()
    only = {n for n in args.only.split(",") if n} or (set(HYBRID) if args.hybrid else set())
    out_root = Path(args.out)
    for lang in args.langs.split(","):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            seed(data, lang, phev=args.hybrid)
            port = free_port()
            env = {**os.environ, "CARASSISTANT_DATA": str(data), "CARASSISTANT_DEV": "1", "CARASSISTANT_PORT": str(port)}
            env["PYTHONPATH"] = str(ROOT / "carassistant" / "app")
            server = subprocess.Popen(  # the app as ``-m carassistant`` starts it, with a made-up list of charging points (no Overpass request, no real operator)
                [sys.executable, str(ROOT / "tools" / "demo_server.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            try:
                base = f"http://127.0.0.1:{port}"
                wait_for(base + "/healthz")
                for name, path, w, h, *crop in DESKTOP:
                    if (not only or name in only) and (args.hybrid or name not in HYBRID):
                        shot(base, path, out_root / lang / f"{name}.png", w, h, 1, *crop)
                        print(lang, name, flush=True)
                for name, path, w, h, *crop in MOBILE:
                    if not only or name in only:
                        shot(base, path, out_root / lang / f"{name}.png", w, h, 2, *crop)
                        print(lang, name, flush=True)
                if not only or only & {"mobile-functions", "mobile-functions-extras"}:
                    first_start_functions(
                        base, data, out_root / lang / "mobile-functions.png", out_root / lang / "mobile-functions-extras.png"
                    )
                    print(lang, "mobile-functions", "mobile-functions-extras", flush=True)
                if not only or only & {
                    "import-columns",
                    "import-check",
                }:  # the import of fill-ups: a file was chosen (the way a browser sends it), the columns are set
                    import pagecheck

                    _, columns, check = pagecheck.import_pages(base, DIESEL)
                    for name, path, w, h in (("import-columns", columns, 1200, 1150), ("import-check", check, 1200, 560)):
                        if not only or name in only:
                            shot(base, path, out_root / lang / f"{name}.png", w, h, 1)
                            print(lang, name, flush=True)
                if not only or only & set(SCENES):
                    scenes(base, out_root, lang, only)
                db = sqlite3.connect(data / "carassistant.db")
                for name, theme, accent in DESIGNS:
                    if only and name not in only:
                        continue
                    db.execute("UPDATE vehicles SET theme = ?, accent = ? WHERE slug = ?", (theme or None, accent, DIESEL))
                    db.commit()
                    shot(base, f"/v/{DIESEL}", out_root / lang / f"{name}.png", 1200, 1250, 1)
                    print(lang, name, flush=True)
                db.execute("UPDATE vehicles SET theme = NULL, accent = NULL WHERE slug = ?", (DIESEL,))
                db.commit()
                db.close()
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    main()
