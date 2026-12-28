"""The stars of the two lists in a real browser (static/tripnames.js, the confirm window of static/app.js): choosing asks once with three answers in one row,
the star of the chosen entry is filled, the field behind follows, and after "all of them" the list behind is drawn anew when the window closes. Needs a real browser
(tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

PREPARE = (
    "from carassistant import db, tripnames\nwith db.tx() as conn:\n"
    "    conn.execute(\"DELETE FROM trip_names WHERE name = 'demo'\")\n    tripnames.add(conn, 'driver', 'Driver A')\n    tripnames.add(conn, 'driver', 'Driver B')\n"
    "    conn.execute('DELETE FROM trips')\n"
    '    conn.execute("INSERT INTO trips(id, vehicle_id, date, category, driver, source) '
    "SELECT 9100, MIN(id), '2026-01-05', 'business', 'Driver B', 'manual' FROM vehicles\")\n"
)

STATE = """JSON.stringify((function () {
  var ask = document.getElementById('cdlg'), no = document.getElementById('cdlg-no');
  var out = { url: location.pathname + location.hash, asking: !!(ask && ask.open), fits: document.documentElement.scrollWidth <= window.innerWidth };
  ['driver', 'category'].forEach(function (kind) {
    var win = document.getElementById('tn-' + kind), sel = document.getElementById('tn-f-' + kind);
    out[kind] = {
      open: !!(win && win.open), chosen: sel && sel.value,
      stars: Array.prototype.filter.call(win.querySelectorAll('.tn-list > li'), function (li) { return li.querySelector('[data-tn-star]').getAttribute('aria-pressed') === 'true'; })
        .map(function (li) { return li.getAttribute('data-value'); })
    };
  });
  if (out.asking) {
    var buttons = Array.prototype.filter.call(ask.querySelectorAll('.cdlg-actions button'), function (b) { return b.offsetParent !== null; });
    out.answers = buttons.map(function (b) { return b.textContent.trim(); });
    out.oneRow = new Set(buttons.map(function (b) { return Math.round(b.getBoundingClientRect().top); })).size === 1;
    out.text = document.getElementById('cdlg-m').textContent;
  }
  out.list = Array.prototype.map.call(document.querySelectorAll('.rec-facts dd'), function (d) { return d.textContent.trim(); });
  return out;
})())"""


def _state(b) -> dict:
    return json.loads(b.run(STATE))


def _wait(b, ok, seconds: float = 8.0) -> dict:
    end = time.monotonic() + seconds
    while True:
        try:
            got = _state(b)
            if ok(got):
                return got
        except Exception:  # (the page is being drawn anew)
            got = None
        assert time.monotonic() < end, got
        time.sleep(0.15)


@pytest.mark.parametrize("width", [375, 900])
def test_the_star_asks_once_fills_and_the_field_follows(width):
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=PREPARE) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips", width, 800, 1, settle=0.8)
        click(b, '[data-toggle-panel="#trip-add"]')
        click(b, '[data-tn-open="tn-f-driver"]')
        star = '#tn-driver li[data-value="Driver A"] [data-tn-star]'
        click(b, star)
        got = _wait(b, lambda s: s["asking"])
        assert len(got["answers"]) == 3 and got["oneRow"] and got["fits"], got
        assert got["driver"]["stars"] == [], "nothing is chosen before the answer"
        click(b, "#cdlg-no")  # new drives only
        got = _wait(b, lambda s: not s["asking"] and s["driver"]["stars"] == ["Driver A"])
        assert got["driver"] == {"open": True, "chosen": "Driver A", "stars": ["Driver A"]}
        click(b, star)  # taken back: no question
        got = _wait(b, lambda s: s["driver"]["stars"] == [])
        assert not got["asking"]
        click(b, star)
        _wait(b, lambda s: s["asking"])
        click(b, "#cdlg-ok")  # all of them
        _wait(b, lambda s: not s["asking"] and s["driver"]["stars"] == ["Driver A"])
        click(b, "#tn-driver [data-close]")
        got = _wait(b, lambda s: not s["driver"]["open"] and "Driver A" in s["list"] and "Driver B" not in s["list"])
        assert got["url"].endswith("#trip-add"), "the open form of a new drive opens again"
        assert got["driver"]["chosen"] == "Driver A"


def test_the_categories_have_the_same_star_and_cancel_changes_nothing():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=PREPARE) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips/9100", 375, 800, 1, settle=0.8)
        click(b, '[data-tn-open="tn-f-category"]')
        star = '#tn-category li[data-value="commute"] [data-tn-star]'
        click(b, star)
        got = _wait(b, lambda s: s["asking"])
        assert len(got["answers"]) == 3 and got["oneRow"]
        click(b, "#cdlg [data-cancel]")
        got = _wait(b, lambda s: not s["asking"])
        assert got["category"]["stars"] == [] and got["category"]["chosen"] == "business"
        click(b, star)
        _wait(b, lambda s: s["asking"])
        click(b, "#cdlg-ok")
        got = _wait(b, lambda s: not s["asking"] and s["category"]["stars"] == ["commute"])
        assert got["category"]["chosen"] == "commute", "the drive on this page was written too"
        assert b.run("document.querySelector('input[name=was_category]').value") == "commute"
        # the ordinary confirm window has two answers again afterwards
        click(b, '#tn-category li[data-value="private"] [data-tn-delete]')
        got = _wait(b, lambda s: s["asking"])
        assert len(got["answers"]) == 2
