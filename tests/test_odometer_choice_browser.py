"""The unsure photo of the odometer on a real browser: the likely numbers stand as buttons at every place the photo can be taken (the plate of the dashboard,
the list of readings, the form of a new car), a tap or the Enter key puts one into the field and nothing is saved by it, and they fit a phone. The reading is
a fake (the server is started with one); needs Chrome (tools/cdp.py), skipped without."""

import contextlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

BOOT = """
import runpy
from carassistant import odometer_scan, receipt

def fake(data, last=None, progress=None, unit="km"):  # the "photo" ends in the count of numbers that are likely; after an "m" it shows miles
    miles = data.endswith(b"m")
    base, count = last or 80000, data[:-1 if miles else None][-1] - 48
    numbers = [base + 20 + 60 * k for k in range(count)]
    stands = [{"value": round(n / 1.609344), "unit": "mi"} for n in numbers]
    if count == 1:  # one number, and it is sure
        got = {"value": numbers[0], "plausible": True, "candidates": numbers}
        return {**got, "photo": stands[0], "candidates_photo": stands} if miles else got
    return {"value": None, "plausible": False, "candidates": numbers, **({"candidates_photo": stands} if miles else {})}

odometer_scan.read = fake
receipt.available = lambda: True
runpy.run_module("carassistant", run_name="__main__", alter_sys=True)
"""

LOOK = """(function (box) {
  var root = document.querySelector(box), group = root.querySelector('.odo-choice'), field = document.querySelector(box + ' input[name=odometer]');
  var r = function (e) { var q = e.getBoundingClientRect(); return { l: q.left, r: q.right, t: q.top, b: q.bottom, w: q.width, h: q.height }; };
  var buttons = Array.prototype.slice.call(group.querySelectorAll('button'));
  return JSON.stringify({
    question: group.parentNode.firstChild.textContent, label: group.getAttribute('aria-label'), field: field.value,
    text: buttons.map(function (b) { return b.textContent; }), pressed: buttons.map(function (b) { return b.getAttribute('aria-pressed'); }),
    boxes: buttons.map(r), cut: buttons.filter(function (b) { return b.scrollWidth > b.clientWidth + 1; }).length,
    focus: buttons.indexOf(document.activeElement), wide: document.documentElement.scrollWidth - document.documentElement.clientWidth
  });
})(%s)"""


@pytest.fixture(scope="module")
def app():
    import make_screenshots as ms
    from cdp import Browser, find_chrome

    import browser_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "app"
        data.mkdir()
        env = {
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(ROOT / "carassistant" / "app"), str(ROOT / "tools"), str(ROOT)]),
            "CARASSISTANT_DATA": str(data),
            "CARASSISTANT_DEV": "1",
        }
        browser_app._seed(data, env, False, None)
        subprocess.run([sys.executable, "-c", browser_app.NO_DAILY_LOOK], check=True, env=env, capture_output=True, timeout=60, cwd=ROOT)
        with browser_app.serving(env, command=[sys.executable, "-c", BOOT]) as base, Browser() as b:
            yield b, base, ms.DIESEL, data / "carassistant.db"


PLACES = [  # the address, the box that holds the photo, what opens it
    ("/v/{slug}", ".odo-flip", ".odo-front[data-odo-open]"),
    ("/v/{slug}/trips?tab=odometer", ".odo-add", None),
    ("/vehicles/new", ".vf-odo", None),
]


def _photo(b, base, slug, url, box, opener, count, width):
    from cdp import upload_script

    b.open(base + url.format(slug=slug), width, 1600, 1, settle=1.0)
    b.wait_for(f"document.querySelector('{box} [data-scan-file]')", seconds=15)
    if opener:
        b.run(f"document.querySelector('{opener}').click()")
        time.sleep(1.2)  # the plate turns over
    b.run(f"document.querySelector('{box} [data-scan-btn]').focus()")  # where a click on the camera leaves the keyboard
    b.run(upload_script(f"{box} [data-scan-file]", b"\xff\xd8\xff" + str(count).encode(), "odometer.jpg", "image/jpeg"))
    b.wait_for(f"document.querySelector('{box} .odo-choice button')", seconds=60)
    time.sleep(0.6)  # the room under the plate grows with a transition


def _look(b, box):
    return json.loads(b.run(LOOK % json.dumps(box)))


@pytest.mark.parametrize("width", [320, 375, 1200])
@pytest.mark.parametrize(("url", "box", "opener"), PLACES, ids=["plate", "list-of-readings", "new-car"])
def test_the_likely_numbers_are_buttons_a_tap_fills_the_field_and_nothing_is_saved(app, url, box, opener, width):
    from browser_app import click

    b, base, slug, _db = app
    _photo(b, base, slug, url, box, opener, 4, width)
    got = _look(b, box)
    assert got["question"] == "Not sure about the number. Which one is it?" == got["label"]
    assert len(got["text"]) == 4 and all(t.endswith("\u00a0km") and "," in t for t in got["text"]), got["text"]
    assert got["field"] == "" and got["focus"] == 0 and got["pressed"] == ["false"] * 4
    assert got["wide"] <= 0 and got["cut"] == 0, got
    for a in got["boxes"]:
        assert a["l"] >= 0 and a["r"] <= width and a["h"] <= 40, got["boxes"]  # inside the screen, the words on one line
    address = b.run("location.href")
    click(b, f"{box} .odo-choice button:nth-child(2)")  # a real tap: it must also not turn the plate back
    time.sleep(0.3)
    after = _look(b, box)
    number = got["text"][1].split("\u00a0")[0].replace(",", "")
    assert after["field"] == number and after["pressed"] == ["false", "true", "false", "false"]
    assert b.run("location.href") == address  # (nothing was sent: the person saves)
    if opener:
        assert b.run("!!document.querySelector('.odo-flip.open')")
    under = b.run(  # nothing that follows lies on the buttons: each one is what a finger would hit
        f"Array.prototype.filter.call(document.querySelectorAll('{box} .odo-choice button'), function (e) {{ e.scrollIntoView({{block: 'center', behavior: 'instant'}});"
        " var q = e.getBoundingClientRect(), at = document.elementFromPoint(q.left + q.width / 2, q.bottom - 4); return at !== e; }).length"
    )
    assert under == 0


@pytest.mark.parametrize("width", [320, 375, 1200])
@pytest.mark.parametrize(("url", "box", "opener"), PLACES, ids=["plate", "list-of-readings", "new-car"])
def test_a_converted_number_says_both_on_its_button(app, url, box, opener, width):
    from browser_app import click

    b, base, slug, _db = app
    _photo(b, base, slug, url, box, opener, "3m", width)
    got = _look(b, box)
    for text in got["text"]:
        assert re.fullmatch("[0-9,]+\u00a0mi = [0-9,]+\u00a0km", text), got["text"]
    assert got["wide"] <= 0 and got["cut"] == 0, got
    for a in got["boxes"]:
        assert a["l"] >= 0 and a["r"] <= width and a["h"] <= 40, got["boxes"]
    click(b, f"{box} .odo-choice button:nth-child(2)")
    time.sleep(0.3)
    after = _look(b, box)
    assert after["field"] == got["text"][1].split(" = ")[1].split("\u00a0")[0].replace(",", "")  # the number in the unit of the app


@pytest.mark.parametrize(("url", "box", "opener"), PLACES, ids=["plate", "list-of-readings", "new-car"])
def test_a_converted_number_in_the_field_is_said_under_it(app, url, box, opener):
    from cdp import upload_script

    b, base, slug, _db = app
    b.open(base + url.format(slug=slug), 375, 1600, 1, settle=1.0)
    b.wait_for(f"document.querySelector('{box} [data-scan-file]')", seconds=15)
    if opener:
        b.run(f"document.querySelector('{opener}').click()")
        time.sleep(1.2)
    b.run(upload_script(f"{box} [data-scan-file]", b"\xff\xd8\xff1m", "odometer.jpg", "image/jpeg"))
    field = f"document.querySelector('{box} input[name=odometer]').value"
    b.wait_for(f"{field} !== ''", seconds=60)
    b.wait_for(f"/Photo:/.test(document.querySelector('{box}').textContent)", seconds=20)
    text = b.run(f"document.querySelector('{box}').textContent")
    value = int(b.run(field))
    said = f"Photo: {round(value / 1.609344):,}\u00a0mi = {value:,}\u00a0km. "
    assert said in text, text
    assert not b.run(f"document.querySelector('{box} .odo-choice')")


def test_the_keyboard_chooses_and_typing_over_it_lets_go(app):
    b, base, slug, _db = app
    url, box, opener = PLACES[1]
    _photo(b, base, slug, url, box, opener, 3, 375)
    for kind in ("keyDown", "keyUp"):  # Enter on the first button, which has the focus
        b.call("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
    time.sleep(0.3)
    got = _look(b, box)
    assert got["pressed"][0] == "true" and got["field"] == got["text"][0].split("\u00a0")[0].replace(",", "")
    boxes = got["boxes"]  # three: two side by side, the last one over the whole row
    assert boxes[0]["t"] == boxes[1]["t"] and boxes[2]["t"] > boxes[0]["b"] and boxes[2]["w"] > boxes[0]["w"] * 1.8, boxes
    b.run(
        f"var f = document.querySelector('{box} input[name=odometer]'); f.value = '1'; f.dispatchEvent(new Event('input', {{bubbles: true}}))"
    )
    assert _look(b, box)["pressed"] == ["false"] * 3


def test_somebody_who_types_elsewhere_while_the_photo_is_read_keeps_the_keyboard(app):
    from cdp import upload_script

    b, base, _slug, _db = app
    b.open(f"{base}/vehicles/new", 375, 1600, 1, settle=1.0)
    b.wait_for("document.querySelector('.vf-odo [data-scan-file]')", seconds=15)
    b.run(upload_script(".vf-odo [data-scan-file]", b"\xff\xd8\xff2", "odometer.jpg", "image/jpeg"))
    b.run("var n = document.querySelector('input[name=name]'); n.focus(); n.value = 'Example'")
    b.wait_for("document.querySelector('.vf-odo .odo-choice button')", seconds=60)
    assert b.run("document.activeElement.name") == "name"


def test_an_unsure_second_photo_takes_the_first_ones_number_out_of_the_field(app):
    from cdp import upload_script

    b, base, slug, _db = app
    url, box, _opener = PLACES[1]
    b.open(base + url.format(slug=slug), 375, 1600, 1, settle=1.0)
    b.wait_for(f"document.querySelector('{box} [data-scan-file]')", seconds=15)
    field = f"document.querySelector('{box} input[name=odometer]').value"
    b.run(upload_script(f"{box} [data-scan-file]", b"\xff\xd8\xff1", "odometer.jpg", "image/jpeg"))
    b.wait_for(f"{field} !== ''", seconds=60)
    time.sleep(1.0)  # the job is over and the button is free again
    b.run(upload_script(f"{box} [data-scan-file]", b"\xff\xd8\xff3", "odometer.jpg", "image/jpeg"))
    b.wait_for(f"document.querySelector('{box} .odo-choice button')", seconds=60)
    assert b.run(field) == "", "the number of the earlier photo must not be saved as this one's"


def test_an_open_box_with_nothing_in_it_does_not_stop_the_live_values(app):
    b, base, slug, database = app
    url, _box, opener = PLACES[0]
    b.open(base + url.format(slug=slug), 375, 1600, 1, settle=1.0)
    b.run(f"document.querySelector('{opener}').click()")
    time.sleep(1.2)
    b.run("document.activeElement.blur()")
    with contextlib.closing(sqlite3.connect(database, timeout=10)) as db, db:
        vid = db.execute("SELECT id FROM vehicles WHERE slug = ?", (slug,)).fetchone()[0]
        db.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, date('now'), 998500, 'manual')", (vid,))
    b.wait_for("document.querySelector('.odo-front .odo-drum').getAttribute('data-odo') === '998500'", seconds=20)


def test_a_car_with_live_values_does_not_redraw_the_buttons_away(app):
    b, base, slug, database = app
    url, box, opener = PLACES[0]
    _photo(b, base, slug, url, box, opener, 2, 375)
    b.run("document.activeElement.blur()")  # (nothing has the keyboard: the page would be free to redraw itself)
    with contextlib.closing(sqlite3.connect(database, timeout=10)) as db, db:
        vid = db.execute("SELECT id FROM vehicles WHERE slug = ?", (slug,)).fetchone()[0]
        db.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, date('now'), 999000, 'manual')", (vid,))
    time.sleep(9)  # two looks of the live poll (every 4 s)
    assert b.run(f"document.querySelectorAll('{box} .odo-choice button').length") == 2
    b.run("document.querySelector('h1, .page-head, body').click()")  # the plate turns back: now the page catches up
    b.wait_for("document.querySelector('.odo-front .odo-drum').getAttribute('data-odo') === '999000'", seconds=20)
