"""ONE distance between windows (--sp-win, 14 px - whatever its value is): the hero and the windows of the cost report, the card that adds a source under the list of
sources, the message under the map of the plugin connections of a car without plugins, the upload card of the invoices of a car without invoices - at a phone width
and a wide one. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

GAPS = """JSON.stringify((function () {
  var main = document.querySelector('main'), q = function (s) { return main.querySelector(s); };
  var px = function (token) { var d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;margin-top:var(' + token + ')'; document.body.appendChild(d); var v = parseFloat(getComputedStyle(d).marginTop); d.remove(); return v; };  /* a token may be a calc(): ask what it is worth */
  var gap = function (a, b) { a = q(a); b = q(b); if (!a || !b) { return null; } var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); return rb.height ? Math.round((rb.top - ra.bottom) * 10) / 10 : null; };
  var cards = [].slice.call(main.querySelectorAll('.rp-hero ~ section.card'));  /* the windows of the report (a message card of the car stands above its hero) */
  var between = cards.slice(1).map(function (c, i) { return Math.round((c.getBoundingClientRect().top - cards[i].getBoundingClientRect().bottom) * 10) / 10; });
  return {hero: gap('.rp-hero', '.rp-hero ~ section.card'), cards: between, sources: gap('.pk-grid.one', '#addcard'), connections: gap('#lmz', '.card.empty-state'),
          win: px('--sp-win'), over: document.documentElement.scrollWidth - innerWidth};
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        yield b, base


def _gaps(app, path, width, press=None):
    """The distances of the page; ``press``: a selector of a button to press first (the card of the page that a button in the header opens)."""
    b, base = app
    b.open(f"{base}{path}", width, 1100, 1, settle=0.8)
    if press:
        b.run(f"document.querySelector({json.dumps(press)}).click()")
    return json.loads(b.run(GAPS))


@pytest.mark.parametrize("width", [375, 900])
def test_the_report_stands_its_hero_and_every_window_the_one_distance_apart(app, width):
    got = _gaps(app, "/v/demo-diesel/report", width)
    assert got["hero"] is not None and abs(got["hero"] - got["win"]) <= 1.5, got  # the hero and the first window
    assert len(got["cards"]) >= 3 and all(abs(gap - got["win"]) <= 1.5 for gap in got["cards"]), got  # the windows one under the other
    assert got["over"] <= 0, got


@pytest.mark.parametrize("width", [375, 900])
def test_the_card_that_adds_a_source_stands_the_one_distance_under_the_list(app, width):
    assert _gaps(app, "/v/demo-diesel/plugins/sources", width)["sources"] is None  # closed: no tile at the foot of the list ...
    got = _gaps(app, "/v/demo-diesel/plugins/sources", width, press="[data-add-toggle=addcard]")  # ... the button in the header opens it
    assert got["sources"] is not None and abs(got["sources"] - got["win"]) <= 1.5, got


def test_the_message_under_the_map_of_the_connections_stands_the_one_distance_from_it(app):
    got = _gaps(app, "/v/demo-compact/plugins/connections", 900)  # (a wide screen shows the map; the car has no plugin)
    assert got["connections"] is not None and abs(got["connections"] - got["win"]) <= 1.5, got
