"""The choice of the design: a miniature page per design (tabs, a window, Save), two side by side on a phone. Needs a real browser; skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

MEASURE = """JSON.stringify((function () {
  var tiles = Array.prototype.slice.call(document.querySelectorAll('.theme-pick > .sp'));
  return {
    n: tiles.length,
    cols: new Set(tiles.map(function (t) { return Math.round(t.getBoundingClientRect().left); })).size,
    parts: tiles.every(function (t) { return t.querySelector('.theme-sw u') && t.querySelector('.theme-sw s em').getBoundingClientRect().width > 12; }),
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
  };
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/settings/car?car={slug}"


@pytest.mark.parametrize("width", [320, 390, 520])
def test_two_designs_side_by_side_on_a_phone(app, width):
    b, car = app
    b.open(car, width, 800, 1, settle=0.5)
    got = json.loads(b.run(MEASURE))
    assert got["n"] >= 4 and got["cols"] == 2 and got["parts"] and not got["wide"], got
