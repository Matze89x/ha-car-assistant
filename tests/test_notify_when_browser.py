"""Settings > User > Notifications, in a real browser: the first message before an appointment or maintenance is due is ONE select per car (and one for the cars added
later), the hour of the day ONE select for the person. Both save by themselves (the form is live) and are still there when the page is loaded again; the select of a
car is shown only while its switch for appointments or for maintenance is on. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

PANEL = "#nm-form .nm-panel:not([hidden])"
STATE = """JSON.stringify((function () {
  var panel = document.querySelector('__PANEL__'), lead = panel.querySelector('select[name^="lead_"]'), block = panel.querySelector('.nm-lead'),
      hour = document.querySelector('#nm-form select[name="at_hour"]');
  return {
    lead: lead && lead.value, hour: hour && hour.value, shown: !!block && getComputedStyle(block).display !== 'none',
    options: lead ? [].map.call(lead.options, function (o) { return o.textContent; }) : [],
    hours: hour ? [].map.call(hour.options, function (o) { return o.textContent; }) : [],
    wide: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  };
})())""".replace("__PANEL__", PANEL)
CHOOSE = """(function (selector, value) {
  var select = document.querySelector(selector);
  select.value = value;
  select.dispatchEvent(new Event('change', {bubbles: true}));
  return select.value;
})(__SELECTOR__, __VALUE__)"""
SWITCH = """(function (key) { return document.querySelector('__PANEL__ .sw-row input[value="' + key + '"]').checked; })(__KEY__)""".replace(
    "__PANEL__", PANEL
)


def _state(b) -> dict:
    return json.loads(b.run(STATE))


def _switch(b, key: str, on: bool) -> None:
    from browser_app import click

    if b.run(SWITCH.replace("__KEY__", json.dumps(key))) != on:
        click(b, f'{PANEL} .sw-row:has(input[value="{key}"])')
        assert b.run(SWITCH.replace("__KEY__", json.dumps(key))) == on


@pytest.mark.parametrize("width", [393, 1100])
def test_the_choices_save_by_themselves_and_the_one_of_a_car_shows_only_while_a_switch_for_it_is_on(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        b.open(f"{base}/settings/user", width, 1400, 1, settle=0.8)
        first = _state(b)
        assert first["lead"] == "30" and first["hour"] == "8", first  # what has always counted as coming; 8 o'clock
        assert first["options"] == ["1 day before", "3 days before", "1 week before", "2 weeks before", "30 days before"], first
        assert first["hours"][0] == "06:00" and first["hours"][-1] == "22:00" and len(first["hours"]) == 17, first
        assert not first["wide"], first
        _switch(b, "appointment", True)
        assert _state(b)["shown"]
        for selector, value in ((f'{PANEL} select[name^="lead_"]', "7"), ('#nm-form select[name="at_hour"]', "18")):
            b.run(CHOOSE.replace("__SELECTOR__", json.dumps(selector)).replace("__VALUE__", json.dumps(value)))
        got = {}
        for _ in range(30):  # the form saves in the background: load the page again until it shows what was chosen
            time.sleep(0.4)
            b.open(f"{base}/settings/user", width, 1400, 1, settle=0.5)
            got = _state(b)
            if got["lead"] == "7" and got["hour"] == "18":
                break
        assert got["lead"] == "7" and got["hour"] == "18", got  # saved without a button, and still there after the reload
        _switch(b, "appointment", False)
        _switch(b, "maint_due", True)
        assert _state(b)["shown"]  # the switch of maintenance is enough
        _switch(b, "maint_due", False)
        assert not _state(b)["shown"]  # no date and no job asked for: nothing to choose
        _switch(b, "appointment", True)
        assert _state(b)["shown"]
