"""The amount of information of a tile (Security, Workshop, Appointments, Everything due) in a real browser: the level hides the rows it does not show - at once,
when it is chosen in the widget's settings window, and it is still there after the page is loaded again. Skipped without a Chrome / Chromium."""

import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# how many rows of each tile are there to see (a row hidden by the level is `display: none` itself)
ROWS = """JSON.stringify((function () {
  var out = {};
  ['security', 'service', 'appointments', 'attention'].forEach(function (k) {
    var slot = document.querySelector('.wd-slot[data-k="' + k + '"]');
    if (!slot) { return; }
    out[k] = Array.prototype.filter.call(slot.querySelectorAll('.wd-next, .wd-li'), function (e) { return getComputedStyle(e).display !== 'none'; }).length;
  });
  return out;
})())"""


def _level(b, key: str, level: str) -> None:
    """What the settings window does when a level is chosen: the slot takes it, the stylesheet does the rest."""
    b.run(f"document.querySelector('.wd-slot[data-k=\"{key}\"]').setAttribute('data-opt-detail', '{level}')")


@pytest.fixture(scope="module")
def home():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk):
        with httpx2.Client(follow_redirects=False, timeout=30) as c:
            for n in range(8):  # enough dates for the tile to have more than its standard rows
                day = (date.today() + timedelta(days=2 + n * 3)).isoformat()
                r = c.post(f"{base}/v/{slug}/e/appointments", data={"title": f"Date {n}", "due_date": day, "kind": "other"})
                assert r.status_code == 303, r.status_code
        with Browser() as b:
            yield b, f"{base}/v/{slug}"


def _open(b, page: str) -> None:
    b.open(page, 1280, 1800, 1, settle=1.0)
    b.wait_for("document.querySelector('.wd-slot[data-k=\"appointments\"] .wd-v')", seconds=15)


def test_the_level_hides_the_rows_it_does_not_show(home):
    b, page = home
    _open(b, page)
    seen = {}
    for level in ("simple", "normal", "detailed"):
        for key in ("security", "service", "appointments", "attention"):
            _level(b, key, level)
        seen[level] = json.loads(b.run(ROWS))
    for key in ("security", "service", "appointments"):
        assert seen["simple"][key] == 0, seen  # the essentials only: no row
        assert seen["detailed"][key] >= seen["normal"][key], seen
    assert 2 <= seen["normal"]["appointments"] <= 3 and seen["detailed"]["appointments"] > seen["normal"]["appointments"], (
        seen
    )  # two more dates under the next one (and a line "n overdue" when something is late)
    assert (
        seen["simple"]["attention"] == 2
        and 2 < seen["normal"]["attention"] <= 4
        and seen["detailed"]["attention"] > seen["normal"]["attention"]
    ), seen


def test_the_level_chosen_in_the_settings_window_shows_at_once_and_stays(home):
    b, page = home
    _open(b, page)
    assert b.run("document.querySelector('.wd-slot[data-k=\"appointments\"]').getAttribute('data-opt-detail')") == "normal"
    before = json.loads(b.run(ROWS))["appointments"]
    b.run("document.getElementById('wd-toggle').click()")  # Customise dashboard ...
    b.run("document.querySelector('.wd-slot[data-k=\"appointments\"] .wd-edit-btn').click()")  # ... the pencil of the tile
    assert b.run("document.getElementById('wopt').open") is True
    b.run(
        "var s = document.querySelector('#wopt-body select'); s.value = 'detailed'; s.dispatchEvent(new Event('change', { bubbles: true })); 1"
    )
    assert json.loads(b.run(ROWS))["appointments"] > before  # no new page: the rows are there at once
    time.sleep(1.0)  # (saved a moment after the change)
    _open(b, page)
    assert b.run("document.querySelector('.wd-slot[data-k=\"appointments\"]').getAttribute('data-opt-detail')") == "detailed"
    assert json.loads(b.run(ROWS))["appointments"] > before  # still so after the page is loaded again
