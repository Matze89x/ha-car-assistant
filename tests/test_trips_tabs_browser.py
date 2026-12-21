"""The trips page on a real browser: one group at a time (tabs); the plus of the counters tab opens its form; the magnifier in the header opens the search box and
puts the cursor there; nothing runs out of the screen. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

STATE = """JSON.stringify((function () {
  var tabs = [].map.call(document.querySelectorAll('.seg-tabs a'), function (a) { return a.getAttribute('href'); });
  var panel = document.getElementById('trip-search'), btn = document.querySelector('.page-head [data-toggle-panel="#trip-search"]');
  var sum = document.querySelector('.tp-sum');
  return {
    tabs: tabs, hasSearchButton: !!btn, searchHidden: panel ? panel.hidden : null,
    typing: document.activeElement && document.activeElement.name === 'q',
    sumHeight: sum ? sum.getBoundingClientRect().height : 0,
    spills: sum ? [].filter.call(sum.children, function (c) { return c.scrollWidth > c.clientWidth + 1; }).length : 0,
    noSideScroll: document.documentElement.scrollWidth <= window.innerWidth + 1
  };
})())"""


@pytest.fixture(scope="module")
def trips():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/v/{slug}/trips"


@pytest.mark.parametrize("width", [320, 390, 768])
def test_the_magnifier_opens_the_search_and_the_last_30_days_stay_one_slim_row(trips, width):
    b, page = trips
    b.open(page, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.seg-tabs')", seconds=15)
    got = json.loads(b.run(STATE))
    assert len(got["tabs"]) == 4 and got["noSideScroll"], got  # the groups of the page, nothing runs out of the screen
    assert got["hasSearchButton"] and got["searchHidden"] is True, (
        got
    )  # the search is a magnifier in the header: no box until it is asked for
    assert 0 < got["sumHeight"] < 64, got  # the last 30 days: one slim bar, not three tiles
    # long figures (a year of a taxi) stay inside their part
    b.run(
        "var v = document.querySelectorAll('.tp-sum b'); if (v.length === 3) { v[0].textContent = '1.234'; v[1].textContent = '123.456'; v[2].textContent = '1245:40'; }"
    )
    got = json.loads(b.run(STATE))
    assert got["spills"] == 0 and got["noSideScroll"] and got["sumHeight"] < 64, got
    b.run("document.querySelector('.page-head [data-toggle-panel=\"#trip-search\"]').click()")
    time.sleep(0.4)
    got = json.loads(b.run(STATE))
    assert got["searchHidden"] is False and got["typing"], got  # the box opened and the cursor is in it


@pytest.mark.parametrize("width", [320, 390, 768])
def test_the_plus_of_the_counters_tab_opens_its_form(trips, width):
    b, page = trips
    b.open(page + "?tab=counters", width, 900, 1, settle=1.0)
    b.wait_for("document.getElementById('counters')", seconds=15)
    assert b.run("document.getElementById('counter-add').hidden") is True
    b.run("document.querySelector('.page-head [data-toggle-panel=\"#counter-add\"]').click()")
    time.sleep(0.4)
    assert b.run("document.getElementById('counter-add').hidden") is False
    assert b.run("!!document.querySelector('#counter-add [name=start_date]').value") is True  # a start date is there
    assert b.run("document.documentElement.scrollWidth <= window.innerWidth + 1") is True


@pytest.mark.parametrize("old, tab", [("#analysis", "analysis"), ("#counters", "counters"), ("#odo-readings", "odometer")])
def test_an_old_address_with_the_id_of_a_former_window_leads_to_its_tab(trips, old, tab):
    """The parts of the trips page were folded windows before they became tabs: a bookmark or a link that still ends in their id lands on the right tab."""
    b, page = trips
    # A person opens a bookmark in a fresh page. From the SAME page, only the part after # would change - Chrome keeps the page then and its scripts do not run
    # again (the redirect would never happen): so the test always starts from an empty page, whatever test ran before it on this browser.
    b.open("about:blank", 390, 900, 1, settle=0)
    b.open(page + old, 390, 900, 1, settle=1.5)
    b.wait_for(f"location.search.indexOf('tab={tab}') >= 0", seconds=15)
    assert b.run("location.pathname.endsWith('/trips')") is True
