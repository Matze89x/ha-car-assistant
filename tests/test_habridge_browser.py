"""The page of the Home Assistant plugin on a real browser, against a made-up Home Assistant (tools/fake_ha.py): a row is added, gets a name, an entity from the
list, a correction and a channel; Save waits until nothing is missing; a saved row opens again and can be deleted; at the width of a phone nothing runs out of the
screen. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import re
import sys
import time
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))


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


ROW = "[data-hb-rows] [data-hb-row].is-open"
ROW_JINJA = "document.querySelector('[data-hb-rows] [data-hb-row].is-open [data-hb-jinjaf]')"
SET = (
    "(function (sel, value, kind) { var i = document.querySelector(sel); i.value = value; "
    "i.dispatchEvent(new Event(kind, {bubbles: true})); })(%s, %s, %s)"
)


def _set(b, field, value, kind="input"):
    b.run(SET % (json.dumps(f"{ROW} {field}"), json.dumps(value), json.dumps(kind)))


def _text(b, field):
    return b.run(f"document.querySelector({json.dumps(f'{ROW} {field}')}).textContent.replace(/\\u00a0/g, ' ').trim()")


def _disabled(b):
    return b.run(f"document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).disabled")


def _open(b, address, width=1000):
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-hb]')", seconds=15)


def _add(b):
    b.run("document.querySelector('[data-hb-add]').click()")
    b.wait_for(f"document.querySelector({json.dumps(ROW)})", seconds=10)


@pytest.fixture(autouse=True)
def _no_rows(request):
    """Every test starts from a plugin without a row."""
    if "page" in request.fixturenames:
        _b, address = request.getfixturevalue("page")
        html = httpx2.get(address, timeout=20, follow_redirects=True).text.split("<template")[0]
        for key in re.findall(r'data-hb-row="([^"]+)"', html):
            httpx2.post(
                address.rsplit("/settings", 1)[0] + "/bridge/row/delete",
                data={"old": key},
                headers={"x-requested-with": "fetch"},
                timeout=20,
            )


def test_a_row_is_added_step_by_step_and_save_waits_until_nothing_is_missing(page):
    b, address = page
    _open(b, address)
    _add(b)
    assert (
        b.run(f"document.querySelector({json.dumps(ROW + ' input[name=jinja]')}).getBoundingClientRect().height > 20") is True
    )  # the row is open
    assert _disabled(b) is True
    _set(b, 'input[name="name"]', "Range")
    b.run(f"document.querySelector({json.dumps(ROW + ' [data-hb-pick]')}).click()")
    b.wait_for("document.querySelectorAll('[data-hb-panel] .hb-opt').length > 3", seconds=10)  # every entity: the channel comes later
    _set(b, "[data-hb-entity]", "range")
    b.wait_for("document.querySelector('[data-hb-panel] .hb-opt[data-id=\"sensor.family_car_range\"]')", seconds=10)
    b.run("document.querySelector('[data-hb-panel] .hb-opt[data-id=\"sensor.family_car_range\"]').click()")
    b.wait_for(f"document.querySelector({json.dumps(ROW + ' [data-hb-raw]')}).textContent.indexOf('281') > -1", seconds=10)
    assert _disabled(b) is True and "Choose a channel" in _text(b, "[data-hb-note]")  # grey until a channel is chosen
    _set(b, "[data-hb-channel]", "range_km", "change")
    b.wait_for(f"!document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).disabled", seconds=10)
    _set(b, "input[name=jinja]", "value | float * 2")
    b.wait_for(f"document.querySelector({json.dumps(ROW + ' [data-hb-out]')}).textContent.indexOf('562') > -1", seconds=10)
    _set(b, "input[name=jinja]", "value +")
    b.wait_for(f"document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).disabled", seconds=10)
    _set(b, "input[name=jinja]", "value | float * 2")
    b.wait_for(f"!document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).disabled", seconds=10)
    b.run(f"document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).click()")
    b.wait_for(  # the page loads again after saving: its script must have run before a row can be opened
        "document.readyState === 'complete' && document.querySelector('[data-hb-rows] [data-hb-row=range_km]')"
        " && !document.querySelector('[data-hb-row].is-open')",
        seconds=15,
    )
    assert "562 km" in b.run("document.querySelector('[data-hb-row=range_km] [data-hb-status]').textContent.replace(/\\u00a0/g, ' ')")
    # opened again: nothing changed, nothing to save; its channel cannot be taken by a second row
    b.run("document.querySelector('[data-hb-row=range_km] [data-hb-head]').click()")
    assert _disabled(b) is True
    _add(b)
    assert b.run(f"document.querySelector({json.dumps(ROW + ' option[value=range_km]')}).disabled") is True
    assert b.run("document.querySelectorAll('[data-hb-row].is-open').length") == 1  # one row is open
    b.run("document.querySelector('[data-hb-row=range_km] [data-hb-head]').click()")
    assert b.run("document.querySelectorAll('[data-hb-rows] [data-hb-row]').length") == 1  # the unfinished one is gone


@pytest.mark.parametrize("width", [320, 390, 1000])
def test_an_open_row_and_its_list_fit_the_screen(page, width):
    b, address = page
    _open(b, address, width)
    _add(b)
    _set(b, 'input[name="name"]', "Odometer")
    _set(b, "[data-hb-channel]", "odometer_km", "change")
    b.run(f"document.querySelector({json.dumps(ROW + ' [data-hb-pick]')}).click()")
    b.wait_for("document.querySelectorAll('[data-hb-panel] .hb-opt').length > 0", seconds=10)
    wide = (
        "Array.prototype.filter.call(document.querySelectorAll('.hb-row, .hb-fld, .hb-panel, .hb-acts > *'), function (e) "
        "{ var r = e.getBoundingClientRect(); return r.width && (r.right > window.innerWidth + 1 || r.left < -1); }).length"
    )
    assert b.run(wide) == 0 and b.run("document.documentElement.scrollWidth <= window.innerWidth + 1") is True
    assert b.run("document.querySelector('.hb-live').getAttribute('data-live')") == "1"


def test_the_arrow_opens_and_closes_a_row_and_another_channel_and_back_loses_nothing(page):
    from browser_app import click

    b, address = page
    _open(b, address)
    _add(b)
    _set(b, 'input[name="name"]', "Odometer")
    _set(b, "[data-hb-entity]", "device_tracker.family_car")
    _set(b, "[data-hb-channel]", "odometer_km", "change")
    _set(b, "input[name=jinja]", "attr['total_distance'] | float / 1000")
    b.wait_for(f"!document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).disabled", seconds=10)
    b.run(f"document.querySelector({json.dumps(ROW + ' [data-hb-save]')}).click()")
    b.wait_for(
        "document.readyState === 'complete' && document.querySelector('[data-hb-rows] [data-hb-row=odometer_km]')"
        " && !document.querySelector('[data-hb-row].is-open')",
        seconds=15,
    )
    # the one window distance between the last row and the button below it
    gap = "document.querySelector('[data-hb-add]').getBoundingClientRect().top - document.querySelector('[data-hb-rows]').getBoundingClientRect().bottom"
    assert round(b.run(gap)) == 10
    arrow = "[data-hb-row=odometer_km] .it-more"
    click(b, arrow)
    b.wait_for("document.querySelector('[data-hb-row=odometer_km].is-open')", seconds=5)
    jinja = "document.querySelector('[data-hb-row=odometer_km] input[name=jinja]').value"
    _set(b, "[data-hb-channel]", "position", "change")
    b.wait_for(ROW_JINJA + ".hidden", seconds=10)
    _set(b, "[data-hb-channel]", "range_km", "change")
    b.wait_for(f"!{ROW_JINJA}.hidden", seconds=10)
    _set(b, "[data-hb-channel]", "position", "change")
    click(b, arrow)  # closed without saving: as it was saved
    b.wait_for("!document.querySelector('[data-hb-row].is-open')", seconds=5)
    click(b, arrow)
    b.wait_for("document.querySelector('[data-hb-row=odometer_km].is-open')", seconds=5)
    assert b.run(f"!{ROW_JINJA}.hidden && {jinja} === \"attr['total_distance'] | float / 1000\"") is True
    # a disconnected row cannot be saved
    _set(b, "[data-hb-channel]", "", "change")
    b.wait_for("document.querySelector('[data-hb-row=odometer_km].is-open [data-hb-save]').disabled", seconds=10)
    _set(b, "[data-hb-channel]", "odometer_km", "change")
    # an emptied entity that is not saved: opened again, the fields under it are back
    _set(b, "[data-hb-entity]", "")
    click(b, arrow)
    click(b, arrow)
    b.wait_for("document.querySelector('[data-hb-row=odometer_km].is-open')", seconds=5)
    assert b.run("document.querySelector('[data-hb-row=odometer_km] .hb-opts').hidden") is False


def test_an_example_is_put_in_with_a_tap_and_deleting_always_asks(page):
    from browser_app import click

    b, address = page
    _open(b, address, 390)
    before = b.run("document.querySelectorAll('[data-hb-rows] [data-hb-row]').length")  # (rows other tests saved)
    _add(b)
    _set(b, "[data-hb-entity]", "device_tracker.family_car")
    field = "document.querySelector('[data-hb-row].is-open input[name=jinja]').value"
    b.wait_for("document.querySelector('[data-hb-row].is-open [data-hb-add-attr=total_distance]')", seconds=10)
    click(b, "[data-hb-row].is-open [data-hb-add-attr=total_distance]")
    assert b.run(field) == "attr['total_distance']"
    click(b, "[data-hb-row].is-open .jin-open")
    click(b, "dialog.jin-list[open] [data-add='/ 1000']")
    assert b.run(field) == "attr['total_distance'] / 1000"
    click(b, "dialog.jin-list[open] [data-jin-close]")
    # both buttons in one line, on a phone too
    tops = "Array.prototype.map.call(document.querySelectorAll('[data-hb-row].is-open .hb-acts > button'), function (e) { return Math.round(e.getBoundingClientRect().top); })"
    assert len(set(b.run(tops))) == 1
    # Delete stands at the left edge of the fields, Save at the right one
    assert (
        b.run(
            "(function () { var r = document.querySelector('[data-hb-row].is-open'), f = r.querySelector('.hb-fld').getBoundingClientRect(), d = r.querySelector('[data-hb-del]').getBoundingClientRect(), s = r.querySelector('[data-hb-save]').getBoundingClientRect(); return Math.abs(d.left - f.left) <= 1 && Math.abs(s.right - f.right) <= 1; })()"
        )
        is True
    )
    # a line through the whole row where options begin, the one distance above and below
    for_opts = "(function () { var r = document.querySelector('[data-hb-row].is-open'), o = r.querySelector('.hb-opts'); if (!o || !o.getBoundingClientRect().height) { return true; } var s = getComputedStyle(o), a = r.querySelector('.hb-what').getBoundingClientRect(), box = o.getBoundingClientRect(), row = r.getBoundingClientRect(); return s.borderTopWidth === '1px' && s.paddingTop === '14px' && Math.round(box.top - a.bottom) === 14 && Math.abs(box.width - row.width) <= 2; })()"
    assert b.run(for_opts) is True
    # both buttons show their sign (a name the icon set does not have would draw an empty one)
    assert (
        b.run(
            "Array.prototype.every.call(document.querySelectorAll('[data-hb-row].is-open .hb-acts .ico path'), function (p) { return p.getAttribute('d').length > 5; })"
        )
        is True
    )
    # every box is 48 px, and nothing doubles the distance above the buttons
    assert (
        b.run(
            "Array.prototype.every.call(document.querySelectorAll('[data-hb-row].is-open .hb-fld, [data-hb-row].is-open .jin'), function (e) { var h = e.getBoundingClientRect().height; return !h || Math.round(h) === 48; })"
        )
        is True
    )
    above = "(function () { var r = document.querySelector('[data-hb-row].is-open'), form = r.querySelector('.hb-edit'), acts = r.querySelector('.hb-acts'), kids = Array.prototype.filter.call(form.children, function (e) { return e !== acts && e.getBoundingClientRect().height > 0; }); return Math.round(acts.getBoundingClientRect().top - Math.max.apply(null, kids.map(function (e) { return e.getBoundingClientRect().bottom; }))); })()"
    assert b.run(above) == 14
    click(b, "[data-hb-row].is-open [data-hb-del]")
    b.wait_for("document.getElementById('cdlg').open", seconds=5)
    click(b, "#cdlg-ok")
    b.wait_for(f"document.querySelectorAll('[data-hb-rows] [data-hb-row]').length === {before}", seconds=5)


# every line of an open row: what stands above and below it is the one distance away (what a person sees, not the boxes of the layout)
GAPS = r"""(function () {
  var row = document.querySelector('[data-hb-row].is-open'), form = row.querySelector('.hb-edit'), ink = [], lines = [];
  var seen = function (r) { return r.width > 0.5 && r.height > 0.5; };
  form.querySelectorAll('*').forEach(function (e) {
    var s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (s.visibility === 'hidden' || !seen(r)) { return; }
    if (e.matches('.hb-fld, .jin, button, input:not([type=hidden]):not([type=checkbox]), textarea, .switch > span, svg, .ifp, .pick-btn')) { ink.push([r.top, r.bottom, e.className.baseVal === undefined ? e.className : 'svg']); }
    Array.prototype.forEach.call(e.childNodes, function (n) {
      if (n.nodeType !== 3 || !n.textContent.trim() || e.closest('option, select, .jin, .hb-fld')) { return; }
      var g = document.createRange(); g.selectNodeContents(n);
      Array.prototype.forEach.call(g.getClientRects(), function (q) { if (seen(q)) { var lead = Math.max(0, (parseFloat(s.lineHeight) || q.height) - q.height) / 2; ink.push([q.top - lead, q.bottom + lead, n.textContent.trim().slice(0, 18)]); } });
    });
    if (parseFloat(s.borderTopWidth) > 0 && r.width > row.getBoundingClientRect().width - 6) { lines.push([r.top, e.className || e.tagName]); }
  });
  return lines.sort(function (a, b) { return a[0] - b[0]; }).map(function (l) {
    var above = ink.filter(function (i) { return i[1] <= l[0] + 1; }).sort(function (a, b) { return b[1] - a[1]; })[0];
    var below = ink.filter(function (i) { return i[0] >= l[0] - 1; }).sort(function (a, b) { return a[0] - b[0]; })[0];
    return { line: String(l[1]).slice(0, 22), above: above ? Math.round(l[0] - above[1]) : null, above_is: above && above[2].slice(0, 18), below: below ? Math.round(below[0] - l[0] - 1) : null, below_is: below && below[2].slice(0, 18) };
  });
})()
"""


@pytest.mark.parametrize(
    ("entity", "channel"),
    [
        ("binary_sensor.example_ignition", "ignition"),  # no options, no attributes
        ("device_tracker.family_car", "position"),  # options: the switch
        ("device_tracker.family_car", "ignition"),  # attributes
        ("binary_sensor.example_door", "warnings.+"),  # options: a text field
    ],
)
def test_every_line_of_a_row_has_the_one_distance(page, entity, channel):
    import time

    b, address = page
    _open(b, address, 390)
    _add(b)
    _set(b, 'input[name="name"]', "")
    _set(b, "[data-hb-entity]", entity)
    b.run("document.body.click()")
    change = "var s = document.querySelector('[data-hb-row].is-open [data-hb-channel]'); s.value = '%s'; s.dispatchEvent(new Event('change', {bubbles: true}));"
    b.run("(function () { " + change % channel + " })()")
    time.sleep(1.5)
    b.run("document.querySelector('[data-hb-row].is-open [data-hb-note]').textContent = ''")  # (a saved row has no note)
    for line in b.run(GAPS):
        assert abs(line["above"] - 14) <= 2 and abs(line["below"] - 14) <= 2, line
    head = "(function () { var r = document.querySelector('[data-hb-row].is-open'), f = r.querySelector('.hb-edit'); return parseFloat(getComputedStyle(f).paddingTop) + ',' + Math.round(f.getBoundingClientRect().top - r.querySelector('.it-top').getBoundingClientRect().bottom); })()"
    assert b.run(head).startswith("14,")
