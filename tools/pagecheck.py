"""One place that opens every page of the app in a headless Chrome and hands a script's answer back - the base of the browser checks
(``check_alignment.py``, ``check_headings.py``, ``check_ui.py``).

A temporary demo installation (``make_screenshots.seed``) is started on a free port; the pages are those of ``check_alignment.page_list`` (every page of
the More list of a car with much data and one with little, settings, plugins ...). ``OPEN_ALL`` opens what is folded or hidden (cards, edit forms)
so that the controls inside are measured, too.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

BARE_CAR = "bare-car"  # the address of a car that has no data at all: its dashboard shows the first steps instead of tiles
BARE_PAGES = (  # the lists of the car without data: what each page shows when there is nothing in it (add_bare_car makes the car before any of them is opened)
    "/service",
    "/maintenance",
    "/parts",
    "/mods",
    "/tires",
    "/appointments",
    "/fuel",
    "/trips",
    "/trips?tab=counters",
    "/trips?tab=odometer",
    "/fixed",
    "/files",
    "/manual",
    "/costs",
)


def bundle_pages() -> list:
    """The pages of every group that has tabs (the Workshop, the Costs, the Documents) - from the app itself, so a new tab is looked at without anybody remembering it."""
    sys.path.insert(0, str(ROOT / "carassistant" / "app"))
    from carassistant import modules

    return [page for _name, pages in modules.BUNDLES for page in pages]


def add_bare_car(base: str) -> str:
    """Puts a car without any data into the running installation and returns the address of its dashboard (the demo cars all have data, so none of
    them ever shows the first steps of an empty dashboard)."""
    form = urllib.parse.urlencode({"name": "Bare car", "fuel_type": "diesel", "fuel2_type": "", "odometer": "1000"}).encode()
    urllib.request.urlopen(urllib.request.Request(f"{base}/vehicles", data=form), timeout=20).read()  # noqa: S310 (the app of this check, on this machine)
    return f"/v/{BARE_CAR}"

# what is folded away until somebody taps it: the add form, the edit form of a card, the Edit window of a maintenance card (Done + the form of the job), the panel of a new entry
OPEN_ALL = (
    "document.querySelectorAll('details').forEach(function (d) { d.open = true; });"
    "document.querySelectorAll('[data-rec-edit]').forEach(function (c) { c.classList.add('editing'); });"
    "document.querySelectorAll('.za-edit[hidden]').forEach(function (e) { e.hidden = false; });"
    "document.querySelectorAll('.tp-add[hidden], .tp-add .tp-form[hidden]').forEach(function (e) { e.hidden = false; });"  # the form of a new entry
)


FUELIO_DEMO = (
    '"Data","Odo (km)","Fuel (litres)","Full","Price (optional)","l/100km (optional)","latitude (optional)","longitude (optional)","City (optional)",'
    '"Notes (optional)","Missed","TankNumber","FuelType","VolumePrice"\n'
    '"2024-09-16 15:39","36633.0","37.17","1","59.43","5.86","0.0","0.0","","Example","0","1","110","1.599"\n'
    '"2024-09-05 21:00","35999.0","38.0","1","58.0","6.51","0.0","0.0","","Example","0","1","110","1.526"\n'
)


TRIPS_DEMO = (
    "Date;Start time;End time;From;To;Start odometer;End odometer;Distance;Category;Purpose\n"
    "2024-09-16;08:05;08:40;Example town;Other town;12000;12035;35,2;Business;Client\n"
    "2024-09-17;17:10;17:45;Other town;Example town;12035;12071;;Private;\n"
)


def _import_flow(base: str, car: str, path: str, text: str, filename: str, mapping: dict, options: dict) -> list[str]:
    """The pages of an import from a CSV file: the file, the columns of a file that was chosen, the check. The file is uploaded the way a browser does
    it; nothing is written (the last page is only asked for)."""
    import urllib.parse
    import urllib.request
    import uuid

    boundary = uuid.uuid4().hex
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: text/csv\r\n\r\n{text}\r\n--{boundary}--\r\n'
    ).encode()
    request = urllib.request.Request(
        f"{base}/v/{car}/{path}", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=20) as answer:  # noqa: S310 - the app on this machine
        columns = urllib.parse.urlparse(answer.geturl()).path
    form = urllib.parse.urlencode({**mapping, **options}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"{base}{columns}", data=form, method="POST"), timeout=20):  # noqa: S310
        pass
    return [f"/v/{car}/{path}", columns, f"{columns}/check"]


def import_pages(base: str, car: str) -> list[str]:
    """The pages of the import of fill-ups (fuelimport_web.py)."""
    mapping = {
        "col_date": 0,
        "col_amount": 2,
        "col_odometer_km": 1,
        "col_price_total": 4,
        "col_price_per_unit": 13,
        "col_full_tank": 3,
        "col_notes": 9,
    }
    return _import_flow(
        base, car, "fuel/import", FUELIO_DEMO, "fuelio.csv", mapping, {"order": "auto", "dist": "km", "vol": "l", "skip": "1"}
    )


def trip_import_pages(base: str, car: str) -> list[str]:
    """The pages of the import of trips (tripimport_web.py)."""
    mapping = {
        "col_date": 0,
        "col_start_time": 1,
        "col_end_time": 2,
        "col_start_place": 3,
        "col_end_place": 4,
        "col_start_km": 5,
        "col_end_km": 6,
        "col_distance_km": 7,
        "col_category": 8,
        "col_purpose": 9,
    }
    return _import_flow(base, car, "trips-csv", TRIPS_DEMO, "trips.csv", mapping, {"order": "auto", "dist": "km", "skip": "1"})


FONTS_READY = (  # the measuring waits for the REAL font: with the stand-in font (font-display: swap) every word is a different width
    "Promise.all(['400 15px \"Space Grotesk\"', '600 15px \"Space Grotesk\"', '700 15px \"Space Grotesk\"', '400 12px \"Space Mono\"', '700 12px \"Space Mono\"']"
    ".map(function (f) { return document.fonts.load(f).catch(function () { return null; }); })).then(function () { return document.fonts.ready; }).then(function () { return true; })"
)


# The app as somebody sees it who signed in over the own port. The development mode never asks anybody to sign in, so this one runs WITHOUT it: the port is
# told to be mapped, and the browser carries the cookie of a session that is written into the demo database (no password is typed anywhere).
SIGNED_IN_SERVER = "import runpy, carassistant.ha as ha; ha.network_port = lambda: (True, 8321); runpy.run_module('carassistant', run_name='__main__')"
SIGNED_IN_PAGES = ("/settings/user",)  # the pages that show more to a person who signed in (sign out, the passcode, passkeys, the other people)


def _sign_in(db_path: Path) -> str:
    """A session of the demo administrator, and what only then has rows to show: a second person, a passcode and a passkey."""
    import sqlite3

    from carassistant import accounts

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        uid = conn.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()["id"]
        conn.execute(
            "INSERT INTO users(username, display_name, is_admin, created_at) SELECT 'second', 'Second', 0, created_at FROM users WHERE id = ?",
            (uid,),
        )
        conn.execute("UPDATE users SET pin_hash = 'not-a-code' WHERE id = ?", (uid,))  # a passcode is set: its row and buttons are drawn
        conn.execute(
            "INSERT INTO passkeys(user_id, credential_id, public_key, label, rp_id, created_at) "
            "VALUES(?, 'demo', x'00', 'Phone', 'car.example.com', '2026-01-02T10:00:00')",
            (uid,),
        )
        return accounts.create_session(conn, uid)


def sweep(
    script: str,
    *,
    width: int = 1200,
    lang: str = "en",
    open_all: bool = False,
    height: int = 900,
    theme: str = "",
    accent: str = "",
    home: bool = False,
    signed_in: bool = False,
) -> Iterator[tuple[str, object]]:
    """``(page, answer)`` for every page: ``script`` is run in the page and must return a JSON text (``JSON.stringify(...)``).
    ``theme`` / ``accent`` set the design of the whole installation (``light``, ``custom-dark`` ...), ``""`` is the classic one;
    ``home`` adds the dashboards of the two demo cars (they are not in the More list) and of a car without data (its first steps), the login page and the error page;
    ``signed_in`` adds, last, the pages of a person who signed in over the own port (their address ends in ``#signed-in``)."""
    import check_alignment
    import make_screenshots as ms
    from cdp import Browser

    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        check_alignment._seed(data, lang)
        if theme:
            import sqlite3

            db = sqlite3.connect(data / "carassistant.db")
            db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('ui.theme', ?)", (theme,))
            if accent:
                db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('ui.accent', ?)", (accent,))
            db.commit()
            db.close()
        port = ms.free_port()
        env = {
            **os.environ,
            "CARASSISTANT_DATA": str(data),
            "CARASSISTANT_DEV": "1",
            "CARASSISTANT_PORT": str(port),
            "CARASSISTANT_DEV_NETWORK_PORT": "8321",
        }  # a host port is "mapped": the pages that need one are checked too
        env["PYTHONPATH"] = str(ROOT / "carassistant" / "app")
        server = subprocess.Popen([sys.executable, "-m", "carassistant"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = f"http://127.0.0.1:{port}"
            ms.wait_for(base + "/healthz")
            import sqlite3

            import demo_data

            with sqlite3.connect(data / "carassistant.db") as conn:  # the electric car stands at its wallbox: the card of the Charging page and its tile on Home are checked, too
                conn.row_factory = sqlite3.Row
                demo_data.wallbox_live(conn, conn.execute("SELECT id FROM vehicles WHERE slug = ?", (ms.EV,)).fetchone()["id"])
            with Browser() as b:
                pages = (
                    check_alignment.page_list(b, base, ms)
                    + [
                        f"/v/{ms.EV}/fuel"
                    ]  # the charging page of an electric car (a main tab, not a page of the More list): charging points, filters, the cog
                    + [
                        f"/v/{ms.PHEV}/fuel",  # a plug-in hybrid has two energies: a tab for the fuel ...
                        f"/v/{ms.PHEV}/fuel?kind=second",  # ... and one for the charging (its wallbox figures, the charging points, the charges in kWh)
                        f"/v/{ms.PHEV}/costs",  # the money of each energy: two categories, the sixth colour
                        f"/v/{ms.PHEV}/vehicle",  # the passport of a car with two energies: the warning levels of the second one
                        "/vehicles/new",  # the form that adds a car: the three demo cars as tiles, the odometer with its camera
                        f"/settings/user?car={ms.PHEV}",  # the messages of a car with two energies (Settings -> User -> Notifications)
                        f"/v/{ms.DIESEL}/trips",
                        f"/v/{ms.DIESEL}/trips?tab=counters",  # the counters with their edit forms (two fields to a row in a narrow card)
                        f"/v/{ms.DIESEL}/fuel",
                        f"/v/{ms.DIESEL}/invoices/{ms.INVOICE_OPEN}",
                        f"/v/{ms.DIESEL}/service?invoice={ms.INVOICE_OPEN}",
                        *import_pages(base, ms.DIESEL),
                        *trip_import_pages(base, ms.DIESEL),
                    ]  # the main tabs of a car: trips (a card per trip) and the fill-ups; the papers that wait (one open) and an entry being booked
                    + ([f"/v/{ms.DIESEL}", f"/v/{ms.PHEV}", f"/v/{ms.COMPACT}", add_bare_car(base), "/login", "/page-that-does-not-exist"] if home else [])  # (a car without data: its first steps; the login and the error page)
                    + ([f"/v/{BARE_CAR}{page}" for page in BARE_PAGES] if home else [])  # (and every list of it, EMPTY: the empty state of each page)
                    + [f"/v/{car}{page.path}" for car in (ms.DIESEL, ms.COMPACT) for page in bundle_pages()]  # (every tab of every group of pages, FILLED and nearly empty: the More list names only the first)
                )
                if os.environ.get("CA_CHECK_BLOCK_FONTS"):  # to see what a machine without the web fonts would see
                    b.call("Network.setBlockedURLs", urls=["*.woff2"])
                for page in dict.fromkeys(pages):
                    b.open(base + page, width, height, 1, settle=0.35)
                    # the measuring waits for the REAL font: with the stand-in font (font-display: swap) every word is a different width. fonts.ready alone is not
                    # enough - it is done at once when the page has not asked for a font yet (a slow machine) - so the faces are asked for by name first.
                    b.run(FONTS_READY)
                    if open_all:
                        b.run(OPEN_ALL)
                    yield page, json.loads(b.run(script))
        finally:
            server.terminate()
            server.wait(timeout=10)
        if not signed_in:
            return
        sys.path.insert(0, str(ROOT / "carassistant" / "app"))
        token = _sign_in(data / "carassistant.db")
        env = {k: v for k, v in env.items() if k not in ("CARASSISTANT_DEV", "CARASSISTANT_DEV_NETWORK_PORT")}
        server = subprocess.Popen([sys.executable, "-c", SIGNED_IN_SERVER], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            ms.wait_for(base + "/healthz")
            with Browser() as b:
                b.call("Network.setCookie", name="ca_session", value=token, url=base)
                for page in SIGNED_IN_PAGES:
                    b.open(base + page, width, height, 1, settle=0.35)
                    b.run(FONTS_READY)
                    if not b.run("!!document.querySelector('form[action$=\\'/logout\\']')"):
                        raise RuntimeError(f"{page}: the browser of the check is not signed in")
                    if open_all:
                        b.run(OPEN_ALL)
                    yield page + "#signed-in", json.loads(b.run(script))
        finally:
            server.terminate()
            server.wait(timeout=10)
