"""The tiles of the energy choice (of a car that has none yet) and the small card of a car that has it. The FIRST energy: petrol and diesel - the two fuels almost every car has - as a row of two, the other three (gas, natural gas,
electricity) together as a row of three. The SECOND energy (what the chosen first allows, and
"none": two or four tiles) sits as many as there are, never more than three in a row - in two columns, never a lone tile in a last row. Nothing sticks out at any width.
A car that has its energy shows two small columns with one tile each (below). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

from carassistant import entities  # noqa: E402

MEASURE = """(function (first) {
  document.querySelector('input[name="fuel_type"][value="' + first + '"]').click();
  function tiles(name) {
    return [].filter.call(document.querySelectorAll('input[name="' + name + '"]'), function (i) { return getComputedStyle(i.closest('label')).display !== 'none'; })
      .map(function (i) { var r = i.closest('label').getBoundingClientRect(); return {v: i.value, x: Math.round(r.left), y: Math.round(r.top), right: Math.round(r.right)}; });
  }
  var box = document.querySelector('.vf-fuel2').getBoundingClientRect();
  return JSON.stringify({first: tiles('fuel_type'), second: tiles('fuel2_type'), box: Math.round(box.right), left: Math.round(box.left), over: document.documentElement.scrollWidth - innerWidth});
})"""


def _columns(tiles):
    return len({t["x"] for t in tiles})


def _rows(tiles):
    """The tiles as rows, from the top, each from the left: ``[[tile, ...], ...]``."""
    found: dict[int, list] = {}
    for tile in tiles:
        found.setdefault(tile["y"], []).append(tile)
    return [sorted(row, key=lambda t: t["x"]) for _y, row in sorted(found.items())]


def _wanted(count):
    """Two or four tiles sit in two columns (no lone tile in a last row), one alone in one, any other number in three."""
    return {1: 1, 2: 2, 4: 2}.get(count, 3)


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_tiles_of_the_energy_choice_sit_as_many_as_there_are(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        b.open(f"{base}/vehicles/new", width, 1400, 1, settle=1.0)
        for first in entities.FUEL_CHOICES:
            got = json.loads(b.run(f"({MEASURE})({json.dumps(first)})"))
            assert len(got["first"]) == len(entities.FUEL_CHOICES), (first, got["first"])
            two, three = _rows(got["first"])  # petrol and diesel as a row of two, the others together as a row of three
            assert [t["v"] for t in two] == ["petrol", "diesel"] and [t["v"] for t in three] == ["lpg", "cng", "electric"], got["first"]
            wide, narrow = [t["right"] - t["x"] for t in two], [t["right"] - t["x"] for t in three]
            assert abs(wide[0] - wide[1]) <= 2 and max(narrow) - min(narrow) <= 2, (wide, narrow)  # each row shares its width evenly
            assert 1.4 < wide[0] / narrow[0] < 1.7, (wide, narrow)  # three of six columns against two of six
            assert two[0]["x"] == three[0]["x"] and three[-1]["right"] == two[-1]["right"], got[
                "first"
            ]  # both rows are as wide as the card
            assert len(got["second"]) == len(entities.SECOND_OF[first]) + 1, (first, got["second"])  # what the first allows, and "none"
            assert _columns(got["second"]) == _wanted(len(got["second"])), (first, got["second"])
            rows: dict[int, int] = {}
            for tile in got["second"]:
                rows[tile["y"]] = rows.get(tile["y"], 0) + 1
            assert len(set(rows.values())) == 1, (first, rows)  # every row is full: no lone tile
            assert all(tile["right"] <= got["box"] + 1 for tile in got["first"] + got["second"]), (first, got)  # nothing sticks out
            assert got["over"] <= 0, got


CARD = """(function () {
  var card = document.querySelector('.energy-card'), cols = card.querySelectorAll('.energy-cols > .tf-field'), folded = card.tagName === 'DETAILS' && !card.open;
  if (card.tagName === 'DETAILS') card.open = true; /* a locked energy is folded like "Identification": opened to measure the tiles */
  var rect = function (e) { var b = e.getBoundingClientRect(); return {x: Math.round(b.left), y: Math.round(b.top), right: Math.round(b.right), h: Math.round(b.height)}; };
  return JSON.stringify({
    folded: folded, card: rect(card), over: document.documentElement.scrollWidth - innerWidth,
    tiles: [].filter.call(card.querySelectorAll('.sp'), function (l) { return l.offsetParent !== null; }).length,
    cols: [].map.call(cols, function (f) {
      var tile = f.querySelector('.sp span'), name = tile.querySelector('b');
      return {head: f.querySelector('.tf-l').textContent.trim(), shown: name.textContent.trim(), tile: rect(tile), name: rect(name), lines: Math.round(name.getBoundingClientRect().height / parseFloat(getComputedStyle(name).lineHeight))};
    })
  });
})()"""


def _car(base, name, fuel, second=""):
    form = urllib.parse.urlencode({"name": name, "fuel_type": fuel, "fuel2_type": second}).encode()
    urllib.request.urlopen(urllib.request.Request(f"{base}/vehicles", data=form), timeout=20).read()


@pytest.mark.parametrize("width", [320, 390, 768, 1200])
def test_the_energy_of_a_locked_car_is_a_small_card_with_one_tile_per_column(width):
    """A car that has its energy shows a SMALL card: "First energy" and "Second energy", one tile under each - side by side on a tablet and on the web, one under the other
    on a phone (two columns looked squeezed there). The name stays inside its tile, nothing sticks out, the two tiles are equally high, and an older "hybrid" shows as such."""
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        _car(base, "Plug-in hybrid", "petrol", "electric")  # the longest names: "Electricity (plug)"
        _car(base, "Old hybrid", "hybrid")
        for slug, first, second in (("plug-in-hybrid", "Petrol", "Electricity (plug)"), ("old-hybrid", "Hybrid", "None")):
            b.open(f"{base}/v/{slug}/vehicle?mode=form", width, 1400, 1, settle=1.0)
            got = json.loads(b.run(CARD))
            assert got["folded"], got  # the energy of a car that has it is folded away like the identification
            assert got["tiles"] == 2 and [c["head"] for c in got["cols"]] == ["First energy", "Second energy"], (
                got
            )  # one tile per column, not the whole choice
            assert [c["shown"] for c in got["cols"]] == [first, second], got
            one, two = (c["tile"] for c in got["cols"])
            if width > 520:  # side by side, in the same height
                assert one["y"] == two["y"] and one["right"] < two["x"] and one["h"] == two["h"], got
                assert got["card"]["h"] < 230, got  # the whole card, heading and note included (the open choice is several times as high)
            else:  # one under the other
                assert one["x"] == two["x"] and one["right"] == two["right"] and one["y"] < two["y"], got
                assert got["card"]["h"] < 340, got
            for col in got["cols"]:
                assert col["tile"]["x"] <= col["name"]["x"] and col["name"]["right"] <= col["tile"]["right"], (
                    got
                )  # the name stays inside its tile
                assert col["lines"] <= 2, got
            assert two["right"] <= got["card"]["right"] and got["over"] <= 0, got
            span, inner = two["right"] - one["x"], got["card"]["right"] - got["card"]["x"]
            wide = one["right"] - one["x"] if width <= 520 else span
            assert wide > 0.8 * inner, got  # the tiles use the width of the card (two columns of a third each would leave a third empty)
            if width > 520:
                assert abs((one["right"] - one["x"]) - (two["right"] - two["x"])) <= 1, got  # two equal columns
    with running_app(None) as (base, _slug, _pk), Browser() as b:  # a long name that wraps in one tile: both tiles stay equally high
        _car(base, "Plug-in hybrid", "petrol", "electric")
        b.open(f"{base}/v/plug-in-hybrid/vehicle?mode=form", 1200, 1400, 1, settle=1.0)
        b.run("document.querySelector('.energy-cols').style.width = '250px'")
        got = json.loads(b.run(CARD))
        one, two = (c["tile"] for c in got["cols"])
        assert got["cols"][1]["lines"] >= 2 and one["h"] == two["h"], got
