"""The tiles of the energy choice in the form of a new car sit as many as there are, never more than three in a row: the five first energies in three columns, the
second energies (what the chosen first allows, and "none": two or four tiles) in two columns - never a lone tile in a last row, and nothing sticks out at any width.
Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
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
      .map(function (i) { var r = i.closest('label').getBoundingClientRect(); return {x: Math.round(r.left), y: Math.round(r.top), right: Math.round(r.right)}; });
  }
  var box = document.querySelector('.vf-fuel2').getBoundingClientRect();
  return JSON.stringify({first: tiles('fuel_type'), second: tiles('fuel2_type'), box: Math.round(box.right), over: document.documentElement.scrollWidth - innerWidth});
})"""


def _columns(tiles):
    return len({t["x"] for t in tiles})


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
            assert len(got["first"]) == len(entities.FUEL_CHOICES) and _columns(got["first"]) == 3, (first, got["first"])
            assert len(got["second"]) == len(entities.SECOND_OF[first]) + 1, (first, got["second"])  # what the first allows, and "none"
            assert _columns(got["second"]) == _wanted(len(got["second"])), (first, got["second"])
            rows: dict[int, int] = {}
            for tile in got["second"]:
                rows[tile["y"]] = rows.get(tile["y"], 0) + 1
            assert len(set(rows.values())) == 1, (first, rows)  # every row is full: no lone tile
            assert all(tile["right"] <= got["box"] + 1 for tile in got["first"] + got["second"]), (first, got)  # nothing sticks out
            assert got["over"] <= 0, got
