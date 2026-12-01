"""The list widgets of Home (the messages of the car, the due jobs): their columns follow the width of the TILE, not that of the screen. A widget the person made
one column of the grid (size S) stays ONE column on a wide screen - two columns of 85 px broke every word into single letters (found by the owner in a screenshot).
A wide tile (size M) shows two. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

LISTS = """JSON.stringify([].slice.call(document.querySelectorAll('.wd-slot')).filter(function (s) { return s.querySelector('.wd-list .wd-li'); }).map(function (slot) {
  var list = slot.querySelector('.wd-list'), cols = function () { return getComputedStyle(list).gridTemplateColumns.split(' ').filter(Boolean).length; };
  var wide = {w: Math.round(slot.getBoundingClientRect().width), cols: cols(), items: list.querySelectorAll('.wd-li').length};
  var was = slot.className;
  slot.classList.remove('m'); slot.classList.add('s');  /* the person made the widget ONE column of the grid */
  var narrow = {w: Math.round(slot.getBoundingClientRect().width), cols: cols(), text: Math.round(list.querySelector('.wd-li-t').getBoundingClientRect().width)};
  slot.className = was;
  return {wide: wide, narrow: narrow};
}))"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        yield b, base


@pytest.mark.parametrize("width", [900, 1000, 1280])
def test_a_list_widget_of_one_grid_column_keeps_one_column_on_a_wide_screen(app, width):
    b, base = app
    b.open(f"{base}/v/demo-diesel", width, 1100, 1, settle=1.0)
    got = json.loads(b.run(LISTS))
    assert len(got) >= 2, ("the messages and the due jobs are list widgets of this car", got)
    for item in got:
        assert item["narrow"]["cols"] == 1 and item["narrow"]["text"] >= 60, (
            "a one-column widget must not split its list in two",
            width,
            item,
        )
        if item["wide"]["w"] >= 420 and item["wide"]["items"] >= 2:
            assert item["wide"]["cols"] == 2, ("a wide tile shows its list in two columns", width, item)
