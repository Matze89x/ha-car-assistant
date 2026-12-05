"""The tiles of the energy choice. The FIRST energy: petrol and diesel - the two fuels almost every car has - as a row of two, the other three (gas, natural gas,
electricity) together as a row of three (an older car that is still a "hybrid" has a sixth tile in a row of its own). The SECOND energy (what the chosen first allows, and
"none": two or four tiles) sits as many as there are, never more than three in a row - in two columns, never a lone tile in a last row. Nothing sticks out at any width.
Needs a real browser (tools/cdp.py); skipped without one."""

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


def test_an_older_hybrid_has_a_sixth_tile_in_a_row_of_its_own():
    """A car that was entered as *Hybrid* keeps that choice and is shown it: the five tiles stay as they are, the sixth takes a row of its own."""
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        form = urllib.parse.urlencode({"name": "Old hybrid", "fuel_type": "hybrid", "fuel2_type": ""}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/vehicles", data=form), timeout=20).read()
        b.open(f"{base}/v/old-hybrid/edit?mode=form", 390, 1400, 1, settle=1.0)
        got = json.loads(b.run(f"({MEASURE})('hybrid')"))
        rows = _rows(got["first"])
        assert [len(r) for r in rows] == [2, 3, 1] and rows[2][0]["v"] == "hybrid", got["first"]
        assert rows[2][0]["x"] == rows[0][0]["x"] and rows[2][0]["right"] == rows[0][-1]["right"], got[
            "first"
        ]  # the lone tile is as wide as the card
