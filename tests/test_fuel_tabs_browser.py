"""The fuel page of a plug-in hybrid on a real browser: a tab for the fuel and one for the charging, side by side, whole words, nothing out of the screen; the tab that is
open stays open when an entry is added; the form has the words and the unit of the energy that is open. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

STATE = """JSON.stringify((function () {
  var nav = document.querySelector('main > nav.seg-tabs');
  var tabs = nav ? [].map.call(nav.querySelectorAll('a'), function (a) {
    var r = a.getBoundingClientRect(), s = a.querySelector('span');
    return {href: a.getAttribute('href'), on: a.classList.contains('on'), text: s.textContent.trim(), top: Math.round(r.top), left: Math.round(r.left), right: Math.round(r.right),
            height: Math.round(r.height), cut: s.scrollWidth > s.clientWidth + 1};
  }) : [];
  var label = function (name) { var i = document.querySelector('#fuel-add [name="' + name + '"]'); return i && i.closest('label') ? i.closest('label').textContent.replace(/\\s+/g, ' ').trim() : null; };
  return {tabs: tabs, title: document.querySelector('main h1').textContent.trim(), over: document.documentElement.scrollWidth - innerWidth, amount: label('amount'),
          kind: (document.querySelector('#fuel-add [name="fuel_kind"]') || {}).value || null, path: location.pathname + location.search,
          first: (document.querySelector('[data-viewpane="entries"] .fuel-grid .rcpt-line h3') || {}).textContent || null};
})())"""


@pytest.fixture(scope="module")
def hybrid():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, phev=True) as (base, _slug, _pk), Browser() as b:
        yield b, f"{base}/v/demo-hybrid/e/fuel"


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_tabs_stand_side_by_side_with_whole_words_and_nothing_sticks_out(hybrid, width):
    b, page = hybrid
    for suffix, open_tab in (("", 0), ("?kind=second", 1)):
        b.open(page + suffix, width, 900, 1, settle=1.0)
        b.wait_for("document.querySelector('main > nav.seg-tabs a')", seconds=15)
        got = json.loads(b.run(STATE))
        tabs = got["tabs"]
        assert [t["text"] for t in tabs] == ["Fuel", "Charging"] and [t["on"] for t in tabs] == [open_tab == 0, open_tab == 1], got
        assert tabs[0]["top"] == tabs[1]["top"] and tabs[0]["right"] <= tabs[1]["left"] + 1, got  # side by side
        assert all(t["height"] >= 36 and t["right"] <= width and not t["cut"] for t in tabs), (
            got
        )  # a tap area, in the screen, the words whole
        assert got["over"] <= 0 and got["title"] == "Fuel & charging", got


def test_the_form_has_the_words_and_the_unit_of_the_tab_that_is_open(hybrid):
    b, page = hybrid
    b.open(page, 390, 900, 1, settle=1.0)
    first = json.loads(b.run(STATE))
    b.open(page + "?kind=second", 390, 900, 1, settle=1.0)
    second = json.loads(b.run(STATE))
    assert first["amount"].startswith("Amount (L)") and first["kind"] == "main", first
    assert second["amount"].startswith("Energy (kWh)") and second["kind"] == "second", second
    assert "kWh" in second["first"] and "kWh" not in first["first"], (
        first,
        second,
    )  # the list: kilowatt hours on the one, litres on the other


def test_a_charge_that_is_added_stays_on_the_charging_tab(hybrid):
    b, page = hybrid
    b.open(page + "?kind=second", 390, 900, 1, settle=1.0)
    b.run("document.querySelector('.page-head [data-toggle-panel=\"#fuel-add\"]').click()")
    b.run(
        "(function () { var f = document.querySelector('#fuel-add form'); f.querySelector('[name=date]').value = '2026-12-01'; f.querySelector('[name=odometer_km]').value = '86000';"
        " f.querySelector('[name=amount]').value = '9,5'; f.querySelector('[name=price_total]').value = '3,10'; f.requestSubmit(); })()"
    )
    b.wait_for("/kind=second/.test(location.search) && /saved/.test(location.search)", seconds=20)
    got = json.loads(b.run(STATE))
    assert got["tabs"][1]["on"] and got["first"] == "9.5 kWh", got  # back on the tab it was typed on, the new entry on top, in kWh
