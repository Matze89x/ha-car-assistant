"""The page of the Home Assistant plugin on a real browser, against a made-up Home Assistant (tools/fake_ha.py): the list of entities opens at a click, a click on
an entity fills the field and the line under it says what the entity delivers, the options come once an entity is chosen, the field Attribute lists the attributes
of that entity, a row can be added, a save sticks - and at the width of a phone nothing runs out of the screen. Needs a real browser (tools/cdp.py); skipped
without one."""

import json
import sys
import time
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# (a page that is not the focused window of a headless browser does not fire the focus events by itself: they are sent here)
OPEN = "(function (slot) { var i = document.querySelector('[data-hb-slot=' + slot + '] [data-hb-entity]'); i.focus(); i.dispatchEvent(new FocusEvent('focusin', {bubbles: true})); })('%s')"

# (a window that is in front fires focusin when a script focuses a field; the page of a headless browser does not - here it does, as in life)
FOCUS_FIRES = (
    "(function () { var f = HTMLElement.prototype.focus; "
    "HTMLElement.prototype.focus = function () { f.apply(this, arguments); this.dispatchEvent(new FocusEvent('focusin', {bubbles: true})); }; })()"
)
# (typing: the field is in front, the value changes, the page hears "input" - the "change" of a field comes when it is left, not while words are typed)
TYPE_INTO = (
    "(function (sel, text) { var i = document.querySelector(sel); i.focus(); i.value = text; "
    "i.dispatchEvent(new Event('input', {bubbles: true})); })(%s, %s)"
)

STATE = """JSON.stringify((function () {
  var box = document.querySelector('[data-hb-slot="odometer_km"]'), input = box.querySelector('[data-hb-entity]');
  var line = box.querySelector('[data-hb-status]'), panel = document.querySelector('[data-hb-panel]');
  var wide = Array.prototype.filter.call(document.querySelectorAll('.hb-row, .hb-lrow, .hb-fld, .hb-panel'), function (e) {
    var r = e.getBoundingClientRect(); return r.width && (r.right > window.innerWidth + 1 || r.left < -1);
  }).length;
  return {
    value: input.value, level: line.getAttribute('data-level'), text: line.textContent.trim(),
    options: !box.querySelector('.hb-opts').hidden, panel: !panel.hidden, choices: panel.querySelectorAll('.hb-opt').length,
    first: panel.querySelector('.hb-opt') ? panel.querySelector('.hb-opt').textContent : '',
    sideScroll: document.documentElement.scrollWidth > window.innerWidth + 1, outside: wide,
    groups: document.querySelectorAll('.hb-group').length
  };
})())"""


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome
    from fake_ha import FakeHA, demo
    from tests.test_habridge import BRIDGE

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    fake = FakeHA().start()
    demo(fake)
    # a GPS tracker as such integrations make it: the odometer (in metres), the voltage and the ignition are attributes of the ONE entity
    fake.set(
        "device_tracker.family_car",
        "not_home",
        latitude=52.52,
        longitude=13.405,
        gps_accuracy=8,
        friendly_name="Family car",
        total_distance=48210500.0,
        power=12.4,
        ignition=True,
        motion=False,
    )
    try:
        with running_app(BRIDGE, {"CARASSISTANT_HA_API": fake.api, "SUPERVISOR_TOKEN": fake.token}) as (base, slug, _pk), Browser() as b:
            address = f"{base}/v/{slug}/plugins/home-assistant/settings"
            end = time.time() + 20
            while (
                time.time() < end and "Live connection to Home Assistant" not in httpx2.get(address, timeout=20, follow_redirects=True).text
            ):
                time.sleep(0.3)  # the app builds up its live connection a moment after it starts
            yield b, address
    finally:
        fake.stop()


@pytest.mark.parametrize("width", [320, 390, 1000])
def test_the_page_fits_the_screen_and_says_the_connection_is_live(page, width):
    b, address = page
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-hb-form]')", seconds=15)
    got = json.loads(b.run(STATE))
    # the demo car is a diesel: the nine groups of the page minus the wallbox, which only an electric car has - not one of its rows is drawn
    assert got["groups"] == 8 and not got["sideScroll"] and got["outside"] == 0, got
    assert b.run("document.querySelector('[data-hb-slot=charge_state]') === null") is True
    assert b.run("document.querySelector('.hb-live').getAttribute('data-live')") == "1"  # the live connection stands


def test_choosing_an_entity_from_the_list(page):
    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-hb-form]')", seconds=15)
    _switch_on(b, "odometer_km")
    _switch_on(b, "range_km")
    b.run(OPEN % "odometer_km")
    b.wait_for("document.querySelectorAll('[data-hb-panel] .hb-opt').length > 0", seconds=10)
    got = json.loads(b.run(STATE))
    assert got["panel"] and got["choices"] > 3 and "odometer" in got["first"].lower() and got["value"] == "", got  # the likeliest first
    b.run("document.querySelector('[data-hb-panel] .hb-opt').click()")  # a click on the first
    b.wait_for("document.querySelector('[data-hb-slot=odometer_km] [data-hb-status]').getAttribute('data-level') === 'ok'", seconds=10)
    got = json.loads(b.run(STATE))
    assert got["value"] == "sensor.family_car_odometer" and not got["panel"] and got["options"], got
    assert got["text"] == "48210.5 km", got  # what Home Assistant says, converted if need be
    # the words typed are looked for in the device and the area, too (the wallbox of the demo stands in the garage; the demo car is a diesel and has
    # no charging fields, so the words go into the field of the range, which every car has)
    b.run(
        "var i = document.querySelector('[data-hb-slot=range_km] [data-hb-entity]'); i.focus(); i.value = 'garage'; i.dispatchEvent(new Event('input', {bubbles: true}))"
    )
    b.wait_for("document.querySelectorAll('[data-hb-panel] .hb-opt').length === 2", seconds=10)
    assert "Wallbox" in b.run("document.querySelector('[data-hb-panel]').textContent") and "Garage" in b.run(
        "document.querySelector('[data-hb-panel]').textContent"
    )
    assert (
        b.run("document.querySelector('[data-hb-slot=range_km] [data-hb-status]').getAttribute('data-level')") == "idle"
    )  # words for the list: no error for them


def test_a_row_more_in_a_list_and_a_save_that_sticks(page):
    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-hb-form]')", seconds=15)
    _switch_on(b, "range_km")
    _switch_on(b, "doors")
    before = b.run("document.querySelectorAll('[data-hb-list=doors] [data-hb-lrow]').length")
    b.run("document.querySelector('[data-hb-slot=doors] [data-hb-add]').click()")
    assert b.run("document.querySelectorAll('[data-hb-list=doors] [data-hb-lrow]').length") == before + 1
    b.run(
        "var f = document.querySelector('[data-hb-form]');"
        "f.querySelector('[name=\"e.range_km\"]').value = 'sensor.family_car_range';"
        "f.querySelector('[name=\"l.doors.0.n\"]').value = 'front_left';"
        "f.querySelector('[name=\"l.doors.0.e\"]').value = 'binary_sensor.family_car_door_front_left';"
        "f.requestSubmit()"
    )
    b.wait_for("location.search.indexOf('m=saved') > -1", seconds=15)
    saved = httpx2.get(address, timeout=20, follow_redirects=True).text
    assert (
        'value="sensor.family_car_range"' in saved
        and 'value="binary_sensor.family_car_door_front_left"' in saved
        and 'value="front_left"' in saved
    )
    b.wait_for("document.querySelector('[data-hb-slot=range_km] [data-hb-status]').getAttribute('data-level') === 'ok'", seconds=10)
    assert (
        b.run("document.querySelector('[data-hb-slot=range_km] [data-hb-status]').textContent.replace(/\\u00a0/g, ' ').trim()") == "281 km"
    )


def _status(slot):
    return f"document.querySelector('[data-hb-slot={slot}] [data-hb-status]')"


# what the page looks like when a wait ran out (a red run on a slow machine says WHERE the list went)
WHERE = """JSON.stringify((function () {
  var p = document.querySelector('[data-hb-panel]'), a = document.activeElement;
  return {panelHidden: p.hidden, panelIn: p.parentElement.className, panelText: p.textContent.slice(0, 200),
    active: a ? a.tagName + '.' + a.className + '[' + (a.name || a.getAttribute('aria-label') || '') + ']' : null,
    entities: Array.prototype.map.call(document.querySelectorAll('[data-hb-entity]'), function (i) { return i.name + '=' + i.value; }).filter(function (x) { return !/=$/.test(x); })};
})())"""


IN_THE_LIST = "document.querySelector('[data-hb-panel]').textContent.indexOf('device_tracker.family_car') > -1"


@pytest.fixture(autouse=True)
def _nothing_saved(request):
    """The page saves by itself, so a test that chooses an entity leaves it saved: every test starts from a plugin with every switch on No."""
    if "page" in request.fixturenames:
        _b, address = request.getfixturevalue("page")
        httpx2.post(
            address.rsplit("/settings", 1)[0] + "/bridge",
            data={"menu": "1", "auto": "1"},
            headers={"x-requested-with": "fetch"},
            timeout=20,
        )


def _wait(b, js, seconds=10):
    """``b.wait_for`` that says what the page looked like when it ran out."""
    try:
        b.wait_for(js, seconds=seconds)
    except RuntimeError as exc:
        raise RuntimeError(f"{exc}\n{b.run(WHERE)}") from None


def _switch_on(b, slot):
    """An interface is No until a person says Yes: only then its field for the entity is there. (The state of the switch, without the click that moves the
    focus into the field: the tests that type into the field do their own focusing.)"""
    b.run(f"var i = document.querySelector('[data-hb-slot={slot}] [data-hb-on]'); i.checked = true")


def _open_group(b, slot):
    """A group of the page is closed while nothing in it is chosen and something is chosen elsewhere: a person opens it, and switches the interface on, before
    using a row of it."""
    b.run(f"document.querySelector('[data-hb-slot={slot}]').closest('details').open = true")
    _switch_on(b, slot)


def test_the_attribute_of_a_tracker_is_chosen_from_the_list_it_offers(page):
    """The forum request: a GPS tracker keeps its odometer as an attribute of ONE entity. The tracker is typed into the odometer row, its state is no number -
    the line says where to look; the field Attribute lists what the tracker has; the figure is in metres and an attribute has no unit - the unit comes next."""
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    _open_group(b, "odometer_km")
    b.run(TYPE_INTO % (json.dumps("[data-hb-slot=odometer_km] [data-hb-entity]"), json.dumps("device_tracker.family_car")))
    _wait(b, _status("odometer_km") + ".getAttribute('data-level') === 'bad'", seconds=10)
    got = json.loads(b.run(STATE))
    assert got["options"] and "is not a number. Maybe the value is in an attribute of the entity" in got["text"], got
    # the tracker is in the list although a tracker is no odometer: its id was typed in full (and the list is drawn - it moves what stands under it)
    _wait(b, IN_THE_LIST)
    # the button of the field Attribute lists the attributes of the tracker, with what each says now
    click(b, "[data-hb-slot=odometer_km] .hb-attr [data-hb-pick]")
    _wait(b, "document.querySelectorAll('[data-hb-panel] .hb-opt[data-id=total_distance]').length === 1", seconds=10)
    items = json.loads(
        b.run(
            "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('[data-hb-panel] .hb-opt'), "
            "function (o) { return [o.getAttribute('data-id'), o.querySelector('i').textContent]; }))"
        )
    )
    assert ["total_distance", "48210500.0"] in items and ["ignition", "true"] in items and ["power", "12.4"] in items, items
    assert "friendly_name" not in [name for name, _ in items]  # (what every entity carries is no value)
    assert b.run("document.querySelector('[data-hb-panel] .hb-all') === null") is True  # (all of them are there: no "all" to show)
    # the list stands under the field Attribute, not under the entity
    under = "document.querySelector('[data-hb-slot=odometer_km] .hb-attr .hb-fld').nextElementSibling === document.querySelector('[data-hb-panel]')"
    assert b.run(under) is True
    # words typed narrow the list; the row says nothing about a name that is not complete yet
    b.run(TYPE_INTO % (json.dumps("[data-hb-slot=odometer_km] [data-hb-attr]"), json.dumps("total")))
    _wait(b, "document.querySelectorAll('[data-hb-panel] .hb-opt').length === 1", seconds=10)
    _wait(b, _status("odometer_km") + ".getAttribute('data-level') === 'idle'", seconds=10)
    # the name taken from the list: the figure is in metres, an attribute has no unit - the line says so
    click(b, "[data-hb-panel] .hb-opt")
    _wait(b, _status("odometer_km") + ".textContent.indexOf('has no unit of its own') > -1", seconds=10)
    assert b.run("document.querySelector('[data-hb-slot=odometer_km] [data-hb-attr]').value") == "total_distance"
    assert b.run("document.querySelector('[data-hb-panel]').hidden") is True
    assert "48210500 (1 … 2000000): outside what this interface takes" in b.run(_status("odometer_km") + ".textContent")
    # the unit, and the row reads the odometer
    b.run(
        "var s = document.querySelector('[name=\"o.odometer_km.unit\"]'); s.value = 'm'; s.dispatchEvent(new Event('change', {bubbles: true}))"
    )
    _wait(b, _status("odometer_km") + ".getAttribute('data-level') === 'ok'", seconds=10)
    assert b.run(_status("odometer_km") + ".textContent.trim()").startswith("48210.5 km")


def test_the_button_of_a_field_opens_its_list_and_closes_it_again(page):
    """The focus a script gives the field may open the list by itself - the button must look before, or it closes what it has just opened."""
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    _open_group(b, "speed_kmh")
    button = "[data-hb-slot=speed_kmh] [data-hb-pick]"
    click(b, button)
    _wait(
        b,
        "!document.querySelector('[data-hb-panel]').hidden && document.querySelectorAll('[data-hb-panel] .hb-opt').length > 0",
        seconds=10,
    )
    click(b, button)
    _wait(b, "document.querySelector('[data-hb-panel]').hidden", seconds=5)
    click(b, button)  # (and again)
    _wait(b, "!document.querySelector('[data-hb-panel]').hidden", seconds=5)


@pytest.mark.parametrize("width", [320, 390, 1000])
def test_the_field_attribute_and_its_list_fit_the_screen(page, width):
    from browser_app import click

    b, address = page
    b.open(address, width, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    _open_group(b, "odometer_km")
    b.run(TYPE_INTO % (json.dumps("[data-hb-slot=odometer_km] [data-hb-entity]"), json.dumps("device_tracker.family_car")))
    _wait(b, _status("odometer_km") + ".getAttribute('data-level') === 'bad'", seconds=10)
    _wait(b, IN_THE_LIST)  # (the list of entities is drawn: nothing moves under the mouse any more)
    click(b, "[data-hb-slot=odometer_km] .hb-attr [data-hb-pick]")
    _wait(b, "document.querySelectorAll('[data-hb-panel] .hb-opt[data-id=total_distance]').length === 1", seconds=10)
    got = json.loads(b.run(STATE))
    assert got["options"] and got["panel"] and not got["sideScroll"] and got["outside"] == 0, got
    # the line that says where to look may be long: it breaks, it does not run out of its column
    assert b.run(_status("odometer_km") + ".getBoundingClientRect().right <= window.innerWidth") is True


def test_a_row_more_in_a_list_has_a_field_attribute_that_works(page):
    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    _open_group(b, "doors")
    b.run("document.querySelector('[data-hb-slot=doors] [data-hb-add]').click()")
    rows = int(b.run("document.querySelectorAll('[data-hb-list=doors] [data-hb-lrow]').length"))
    last = f"[data-hb-list=doors] [data-hb-lrow]:nth-of-type({rows})"
    mark = json.loads(
        b.run(
            f"(function () {{ var r = document.querySelector({json.dumps(last)}), a = r.querySelector('[data-hb-attr]'), l = r.querySelector('.hb-attr > label'); "
            "return JSON.stringify({id: a.id, name: a.name, label: l.getAttribute('for')}); })()"
        )
    )
    assert mark["id"] == mark["label"] and mark["id"].startswith("hb-at-l.doors.") and "#" not in mark["id"] + mark["name"], (
        mark
    )  # (the number of the row is in it)
    assert mark["name"] == mark["id"][len("hb-at-") :] + "attribute", mark
    b.run(TYPE_INTO % (json.dumps(last + " [data-hb-entity]"), json.dumps("device_tracker.family_car")))
    _wait(b, f"!document.querySelector({json.dumps(last + ' .hb-opts')}).hidden", seconds=10)
    _wait(b, IN_THE_LIST)
    # (the button is pressed by the page's own script: this row has no status line to wait for, and a mouse aimed at the place where the field stood
    # before the list of entities was drawn under the entity would hit an entity of that list)
    b.run(f"document.querySelector({json.dumps(last + ' .hb-attr [data-hb-pick]')}).click()")
    _wait(b, "document.querySelectorAll('[data-hb-panel] .hb-opt[data-id=power]').length === 1", seconds=10)
    assert (
        b.run(f"document.querySelector({json.dumps(last)}).contains(document.querySelector('[data-hb-panel]'))") is True
    )  # (under its own field)


def test_a_switch_says_yes_opens_the_field_and_asks_for_the_sensor(page):
    """The switch of an interface: No hides the field (nothing is read), Yes shows it and puts the person in it, the list of entities opens."""
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    b.run("document.querySelector('[data-hb-slot=heading_deg]').closest('details').open = true")
    shown = "getComputedStyle(document.querySelector('[data-hb-slot=heading_deg] .hb-in')).display !== 'none'"
    assert b.run(shown) is False and b.run("document.querySelector('[data-hb-slot=heading_deg] [data-hb-on]').checked") is False
    click(b, "[data-hb-slot=heading_deg] .hb-sw")
    _wait(b, shown, seconds=5)
    _wait(b, "document.activeElement && document.activeElement.name === 'e.heading_deg'", seconds=5)  # the sensor is asked for
    _wait(b, "!document.querySelector('[data-hb-panel]').hidden", seconds=10)
    assert "Connected" in b.run("document.querySelector('[data-hb-slot=heading_deg] .hb-sw .y').textContent")
    click(b, "[data-hb-slot=heading_deg] .hb-sw")
    _wait(b, "!(" + shown + ")", seconds=5)


def test_the_note_of_an_interface_shows_only_while_its_switch_says_yes(page):
    """No: the row is the name and the switch, nothing else. Yes: the note under the name, then the field."""
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run("document.querySelector('[data-hb-slot=service_due_days]').closest('details').open = true")
    note = "(function(){var h=document.querySelector('[data-hb-slot=service_due_days] > .hb-help'); return !!h && getComputedStyle(h).display !== 'none'})()"
    assert b.run("!!document.querySelector('[data-hb-slot=service_due_days] > .hb-help')") is True  # the slot has a note at all
    assert b.run(note) is False
    click(b, "[data-hb-slot=service_due_days] .hb-sw")
    _wait(b, note, seconds=5)
    click(b, "[data-hb-slot=service_due_days] .hb-sw")
    _wait(b, "!(" + note + ")", seconds=5)


def test_the_page_saves_by_itself_and_says_so_only_when_something_was_saved(page):
    """Yes and a sensor that exists: saved at once, the row says *Saved* for a moment. Yes without a sensor, or a sensor that is not there: nothing is saved
    and nothing is said. No: saved at once, the interface is free again."""
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    _wait(b, "document.querySelector('[data-hb-form]')", seconds=15)
    b.run(FOCUS_FIRES)
    b.run("document.querySelector('[data-hb-slot=heading_deg]').closest('details').open = true")
    word = "document.querySelector('[data-hb-slot=heading_deg] [data-hb-saved]').textContent.trim()"
    assert b.run(word) == ""
    click(b, "[data-hb-slot=heading_deg] .hb-sw")  # Yes, no sensor yet
    time.sleep(1.0)
    assert b.run(word) == ""
    b.run(TYPE_INTO % (json.dumps("[name='e.heading_deg']"), json.dumps("sensor.nowhere")))  # a sensor that is not there
    b.run("document.querySelector('[name=\"e.heading_deg\"]').dispatchEvent(new Event('change', {bubbles: true}))")
    time.sleep(1.2)
    assert b.run(word) == ""
    assert "sensor.nowhere" not in httpx2.get(address, timeout=20, follow_redirects=True).text  # nothing was saved
    b.run(TYPE_INTO % (json.dumps("[name='e.heading_deg']"), json.dumps("sensor.family_car_battery")))
    _wait(b, "!document.querySelector('[data-hb-panel]').hidden", seconds=10)
    _wait(b, "document.querySelector('[data-hb-panel] .hb-opt[data-id=\"sensor.family_car_battery\"]')", seconds=10)
    b.run("document.querySelector('[data-hb-panel] .hb-opt[data-id=\"sensor.family_car_battery\"]').click()")  # chosen from the list
    _wait(b, f"{word} === 'Saved'", seconds=10)
    assert (
        'value="sensor.family_car_battery"' in httpx2.get(address, timeout=20, follow_redirects=True).text
    )  # saved without pressing *Save*
    _wait(b, f"{word} === ''", seconds=10)  # and the word goes by itself
    click(b, "[data-hb-slot=heading_deg] .hb-sw")  # No: free again
    _wait(b, f"{word} === 'Saved'", seconds=10)
    assert 'value="sensor.family_car_battery"' not in httpx2.get(address, timeout=20, follow_redirects=True).text
