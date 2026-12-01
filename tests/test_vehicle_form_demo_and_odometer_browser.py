"""The top and the odometer of the form that adds a car, in a real browser (tools/cdp.py; skipped without one).

- "Just want to look around?" offers the three demo cars - combustion, electric, plug-in hybrid - as three tiles of one row, each as wide as the others, each word
  whole, at every width; a tile sends the form with its kind (the question that goes online comes next).
- The odometer of a new car has its camera inside the field: a photo of the cluster (a made-up one from tools/practice_photos.py, read by the real text
  recognition - skipped without Tesseract) fills the field, marks it, and the mark goes when the person types over it."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

TILES = """(function () {
  var card = document.querySelector('.vf-demo').getBoundingClientRect();
  var tiles = [].map.call(document.querySelectorAll('.vf-demo-pick .sp'), function (b) {
    var r = b.getBoundingClientRect(), t = b.querySelector('b'), s = b.querySelector('span').getBoundingClientRect();
    var range = document.createRange(); range.selectNodeContents(t);
    return {kind: b.value, x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), right: Math.round(r.right), text: t.textContent.trim(),
            lines: range.getClientRects().length, cut: t.scrollWidth > t.clientWidth + 1, inner: Math.round(s.width), icon: !!b.querySelector('svg')};
  });
  return JSON.stringify({tiles: tiles, card: [Math.round(card.left), Math.round(card.right)], over: document.documentElement.scrollWidth - innerWidth});
})()"""

FIELD = """(function () {
  var fld = document.querySelector('.vf-odo .fld').getBoundingClientRect(), btn = document.querySelector('.vf-odo .fld-act').getBoundingClientRect();
  var name = document.querySelector('input[name="name"]').getBoundingClientRect();
  return JSON.stringify({fld: [Math.round(fld.left), Math.round(fld.right), Math.round(fld.top), Math.round(fld.bottom)],
                         btn: [Math.round(btn.left), Math.round(btn.right), Math.round(btn.top), Math.round(btn.bottom)],
                         name: [Math.round(name.left), Math.round(name.right)], over: document.documentElement.scrollWidth - innerWidth});
})()"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        yield b, base


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_three_demo_cars_are_three_whole_tiles_in_one_row(app, width):
    b, base = app
    b.open(f"{base}/vehicles/new", width, 1400, 1, settle=1.0)
    got = json.loads(b.run(TILES))
    tiles = got["tiles"]
    assert [t["kind"] for t in tiles] == ["combustion", "electric", "hybrid"], tiles
    assert [t["text"] for t in tiles] == ["Combustion", "Electric", "Hybrid"], tiles
    assert len({t["y"] for t in tiles}) == 1, tiles  # one row ...
    assert max(t["w"] for t in tiles) - min(t["w"] for t in tiles) <= 2, tiles  # ... of equal tiles ...
    assert tiles[0]["x"] > got["card"][0] and tiles[-1]["right"] < got["card"][1], (tiles, got["card"])  # ... inside the card
    assert all(t["lines"] == 1 and not t["cut"] and t["icon"] for t in tiles), tiles  # every word whole, every tile has its symbol
    assert got["over"] <= 0, got  # nothing sticks out of the page


def test_a_tile_asks_for_its_kind_of_demo_car(app):
    b, base = app
    b.open(f"{base}/vehicles/new", 390, 1400, 1, settle=1.0)
    b.run("document.querySelector('.vf-demo-pick .sp[value=\"hybrid\"]').click()")
    b.wait_for(
        'document.querySelector(\'input[name="kind"][value="hybrid"]\')', seconds=15
    )  # the question (it goes online only after the yes)
    assert "/vehicles/demo/load" in b.run("document.querySelector('form.demo-bar, form[action$=\"/vehicles/demo/load\"]').action")


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_camera_sits_inside_the_odometer_field_which_is_as_wide_as_the_name(app, width):
    from carassistant import receipt

    if not receipt.available():
        pytest.skip("Tesseract is not installed (the camera is only offered with it)")
    b, base = app
    b.open(f"{base}/vehicles/new", width, 1400, 1, settle=1.0)
    got = json.loads(b.run(FIELD))
    fld, btn, name = got["fld"], got["btn"], got["name"]
    assert fld[0] <= btn[0] and btn[1] <= fld[1] + 1 and fld[2] <= btn[2] and btn[3] <= fld[3] + 1, (
        got
    )  # the button is inside the field ...
    assert btn[1] >= fld[1] - 2, got  # ... at its right end
    assert abs(fld[0] - name[0]) <= 2 and abs(fld[1] - name[1]) <= 2, got  # the field is as wide as the name above it
    assert got["over"] <= 0, got


def test_a_photo_of_the_cluster_fills_the_odometer_of_a_new_car_and_the_mark_goes_when_it_is_typed_over(app):
    from cdp import upload_script

    from carassistant import receipt

    if not receipt.available():
        pytest.skip("Tesseract is not installed")
    import practice_photos as pp

    photo = pp.cluster("digital", 86_020, 24.5, "km", "plain", seed=9)  # (the case of the practice set that is read right every time)
    b, base = app
    b.open(f"{base}/vehicles/new", 390, 1400, 1, settle=1.0)
    b.run(upload_script("[data-scan-file]", photo, "cluster.jpg", "image/jpeg"))
    b.wait_for(
        "(function(){var n=document.querySelector('[data-scan-note]');return n && !n.hidden && !n.classList.contains('busy');})()",
        seconds=150,
    )
    got = json.loads(
        b.run(
            "JSON.stringify({value: document.getElementById('vform').elements['odometer'].value, "
            "mark: !!document.querySelector('.vf-odo .fld input.scan-hit'), frame: getComputedStyle(document.querySelector('.vf-odo .fld')).borderTopColor, "
            "note: document.querySelector('[data-scan-note]').textContent, tone: document.querySelector('[data-scan-note]').className, "
            "off: document.querySelector('.vf-odo .fld-act').disabled})"
        )
    )
    assert got["value"] == "86020" and got["mark"], got
    assert "Read from the photo" in got["note"] and got["tone"].split()[-1] == "ok" and not got["off"], got
    b.run(
        "(function(){var e=document.getElementById('vform').elements['odometer'];e.value='86021';e.dispatchEvent(new Event('input',{bubbles:true}));})()"
    )
    assert b.run("!!document.querySelector('.vf-odo .fld input.scan-hit')") is False  # typed over: it is the person's number again
