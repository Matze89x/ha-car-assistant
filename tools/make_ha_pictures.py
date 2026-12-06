#!/usr/bin/env python3
"""The three pictures of docs/home-assistant.md, in English and German: the odometer row of the Home Assistant plugin, and the tracker row while the drives are
recorded and when the car moves but the ignition entity says off.

They are taken from the real page against a made-up Home Assistant (tools/fake_ha.py) - the entities, the tracker and its ignition are told to the app as a
Home Assistant tells them, the route and the trips made so far are written to a fresh database - so a change of the page can be followed by running this again:

    python tools/make_ha_pictures.py [FOLDER]      (default: docs/screenshots; needs Chrome / Chromium, see tools/cdp.py)

Nothing of a real car or installation is in them: the names are neutral (``device_tracker.ca_car``) and every value is made up here."""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for part in (ROOT / "tools", ROOT / "tests", ROOT / "carassistant" / "app", ROOT):
    sys.path.insert(0, str(part))

SEED = """
import sys
from datetime import UTC, datetime, timedelta
from carassistant import db

with db.tx() as conn:  # a week of drives that were recorded already: thirteen trips, and the points of the last day
    vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (sys.argv[1],)).fetchone()["id"]
    now = datetime.now(UTC)
    for n in range(13):
        day = (now - timedelta(days=n // 2 + 1)).date().isoformat()
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_place, end_place, category, source, distance_km) VALUES(?,?,?,?,?,?,?,?,?)",
            (vid, day, "08:10", "08:42", "52.45120, 13.43010", "52.48120, 13.46720", "private", "track", 6.0 + n),
        )
    trip = conn.execute("SELECT MAX(id) FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    for n in range(126):  # the last point is where the tracker stands now
        ts = (now - timedelta(minutes=(126 - n) * 3)).isoformat(timespec="seconds")
        k = n / 125
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?,?,?,?,?)",
            (vid, ts, 52.45120 + 0.0300 * k, 13.43010 + 0.0371 * k, trip),
        )
"""

ROW = (
    "(function (slot) { var r = document.querySelector('[data-hb-slot=' + slot + ']').getBoundingClientRect(); "
    "return JSON.stringify({x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height}); })('%s')"
)
SAVE = """(function () {
  var f = document.querySelector('[data-hb-form]');
  f.querySelector('[name="e.odometer_km"]').value = 'input_number.car_odometer';
  f.querySelector('[name="e.position"]').value = 'device_tracker.ca_car';
  f.querySelector('[name="e.ignition"]').value = 'input_boolean.car_ignition';
  var box = f.querySelector('input[type=checkbox][name="o.position.track"]');
  if (box && !box.checked) { box.click(); }
  f.requestSubmit();
})()"""
OPEN_GROUPS = (
    "document.querySelectorAll('details.hb-group').forEach(function (d) { d.open = true; })"  # (a row inside a closed fold has no size)
)
OPEN_OPTIONS = "document.querySelectorAll('[data-hb-slot=position] details.hb-more').forEach(function (d) { d.open = true; })"


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def main() -> int:
    from cdp import Browser, find_chrome
    from fake_ha import FakeHA, demo
    from tests.test_habridge import BRIDGE

    from browser_app import running_app

    if find_chrome() is None:
        print("no Chrome / Chromium installed")
        return 1
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots"
    fake = FakeHA().start()
    demo(fake)
    fake.set("input_number.car_odometer", "86000", "km", friendly_name="Car odometer")
    fake.set("input_boolean.car_ignition", "on", friendly_name="Car ignition")
    lat, lon = 52.48120, 13.46720  # (where the last point of the seeded route is)
    fake.set("device_tracker.ca_car", "not_home", latitude=lat, longitude=lon, gps_accuracy=8, friendly_name="Car", at_time=_now())

    def move(metres_north: float, ignition: str) -> None:
        """One report of the tracker with the ignition as given: far enough from the last one to count as a drive, and - eight seconds after the one before -
        at the speed of a car (10 m/s)."""
        nonlocal lat
        fake.set("input_boolean.car_ignition", ignition, friendly_name="Car ignition", at_time=_now())
        lat += metres_north / 111_000
        fake.set(
            "device_tracker.ca_car", "not_home", latitude=round(lat, 5), longitude=lon, gps_accuracy=8, friendly_name="Car", at_time=_now()
        )
        time.sleep(8)  # (the app reads it from the live connection)

    try:
        with (
            running_app(BRIDGE, {"CARASSISTANT_HA_API": fake.api, "SUPERVISOR_TOKEN": fake.token}, prepare=SEED) as (base, slug, pk),
            Browser() as b,
        ):
            address = f"{base}/v/{slug}/integrations/{pk}/settings"

            def open_page() -> None:
                b.open(address, 1200, 6000, 1, settle=1.5)  # (tall: the whole page is in the window, a row far down is cut out of it)
                b.wait_for("document.querySelector('[data-hb-form]')", seconds=20)
                b.run(OPEN_GROUPS)

            def picture(name: str, slot: str) -> None:
                b.run(OPEN_OPTIONS if slot == "position" else "0")
                time.sleep(0.4)
                got = json.loads(b.run(ROW % slot))
                b.shot(out / name, clip=(got["x"], got["y"], got["w"], got["h"] + 2), scale=2)
                print(f"  {name}")

            open_page()
            b.run(SAVE)
            b.wait_for("location.search.indexOf('m=saved') > -1", seconds=20)

            def say(lang: str) -> None:
                urllib.request.urlopen(
                    urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
                )

            def wait_trip_line(level: str) -> None:
                b.wait_for(
                    f"document.querySelector('[data-hb-trip]') && document.querySelector('[data-hb-trip]').getAttribute('data-level') === '{level}'",
                    seconds=30,
                )

            print("the drives are recorded")
            move(80, "on")  # the car drives: kept as a point
            move(80, "on")
            for lang in ("en", "de"):
                say(lang)
                open_page()
                b.wait_for(
                    "document.querySelector('[data-hb-slot=odometer_km] [data-hb-status]').getAttribute('data-level') === 'ok'", seconds=30
                )
                wait_trip_line("ok")
                picture(f"{lang}/ha-odometer.png", "odometer_km")
                picture(f"{lang}/ha-trips-recording.png", "position")
            print("the car moves, the ignition entity says off")
            move(80, "off")  # (an ignition that goes off is only believed after IGNITION_HOLD seconds: the drive may go on)
            time.sleep(100)
            for _ in range(4):
                move(80, "off")
            for lang in ("de", "en"):
                say(lang)
                open_page()
                wait_trip_line("warn")
                picture(f"{lang}/ha-trips-warning.png", "position")
    finally:
        fake.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
