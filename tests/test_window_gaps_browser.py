"""The windows of a page stand --sp-block (20 px) apart where they are blocks of their own: the hero and the windows of the cost report (it had 16 and 14), the card that
adds a source under the list of sources, the message under the map of the plugin connections of a car without plugins, the upload card of the invoices of a car without
invoices (the 14 px of a stack were between them) - at a phone width and a wide one. Needs a real browser (tools/cdp.py); skipped without one."""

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
  var gap = function (a, b) { a = q(a); b = q(b); if (!a || !b) { return null; } var ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); return rb.height ? Math.round((rb.top - ra.bottom) * 10) / 10 : null; };
  var cards = [].slice.call(main.querySelectorAll('.rp-hero ~ section.card'));  /* the windows of the report (a message card of the car stands above its hero) */
  var between = cards.slice(1).map(function (c, i) { return Math.round((c.getBoundingClientRect().top - cards[i].getBoundingClientRect().bottom) * 10) / 10; });
  return {hero: gap('.rp-hero', '.rp-hero ~ section.card'), cards: between, sources: gap('.pk-grid.one', '#addcard'), connections: gap('#lmz', '.empty-state.blk'), invoices: gap('.inv-up', '.empty-state'),
          over: document.documentElement.scrollWidth - innerWidth};
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        yield b, base


def _gaps(app, path, width):
    b, base = app
    b.open(f"{base}{path}", width, 1100, 1, settle=0.8)
    return json.loads(b.run(GAPS))


@pytest.mark.parametrize("width", [375, 900])
def test_the_report_stands_its_hero_and_every_window_20_px_apart(app, width):
    got = _gaps(app, "/v/demo-diesel/report", width)
    assert got["hero"] is not None and abs(got["hero"] - 20) <= 1.5, got  # the hero and the first window (it was 16)
    assert len(got["cards"]) >= 3 and all(abs(gap - 20) <= 1.5 for gap in got["cards"]), got  # the windows one under the other (it was 14)
    assert got["over"] <= 0, got


@pytest.mark.parametrize("width", [375, 900])
def test_the_card_that_adds_a_source_stands_20_px_under_the_list(app, width):
    got = _gaps(app, "/v/demo-diesel/plugins/sources", width)
    assert got["sources"] is not None and abs(got["sources"] - 20) <= 1.5, got


def test_the_message_under_the_map_of_the_connections_stands_20_px_from_it(app):
    got = _gaps(app, "/v/demo-compact/plugins/connections", 900)  # (a wide screen shows the map; the car has no plugin)
    assert got["connections"] is not None and abs(got["connections"] - 20) <= 1.5, got


@pytest.mark.parametrize("width", [375, 900])
def test_the_upload_card_of_the_invoices_stands_20_px_from_the_empty_state_under_it(app, width):
    got = _gaps(app, "/v/demo-compact/invoices", width)
    assert got["invoices"] is not None and abs(got["invoices"] - 20) <= 1.5, got
