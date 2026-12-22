"""The settings of the type ``items`` on a real browser: a row shows its note and fields only while it says Yes (a click on its switch), own rows are added and taken
away (the fields are numbered again), a row another plugin holds is locked, and at the width of a phone nothing runs out of the screen. Needs a real browser
(tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

ITEMS = {
    "id": "items-demo",
    "kind": "plugin",
    "name": "Items demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": "alpha",
                    "label": "Alpha",
                    "group": "First",
                    "help": "The first reading.",
                    "default": True,
                    "fields": [
                        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
                        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
                    ],
                },
                {
                    "id": "beta",
                    "label": "Beta with a rather long name that has to wrap on a phone and not push the switch out of the window",
                    "group": "Second",
                    "help": "The second reading.",
                    "fields": [
                        {
                            "key": "kind",
                            "type": "select",
                            "label": "Kind",
                            "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
                        }
                    ],
                },
            ],
            "custom": {"label": "Own rows", "max_rows": 3, "fields": [{"key": "address", "type": "text", "label": "Address"}]},
        }
    ],
}

STATE = """JSON.stringify((function () {
  var rows = {};
  Array.prototype.forEach.call(document.querySelectorAll('[data-it-row]'), function (r) {
    var f = r.querySelector('.it-in'), h = r.querySelector('.it-help'), s = r.querySelector('.it-sw input');
    rows[r.querySelector('.it-h b').textContent.slice(0, 5)] = {on: !!s && s.checked, fields: !!f && getComputedStyle(f).display !== 'none', note: !!h && getComputedStyle(h).display !== 'none'};
  });
  var wide = Array.prototype.filter.call(document.querySelectorAll('.it-row, .it-in, .it-f, .it-top'), function (e) {
    var r = e.getBoundingClientRect(); return r.width && (r.right > window.innerWidth + 1 || r.left < -1);
  }).length;
  return {rows: rows, sideScroll: document.documentElement.scrollWidth > window.innerWidth + 1, outside: wide};
})())"""

OWN = """JSON.stringify({
  n: document.querySelectorAll('[data-it-own]').length,
  names: Array.prototype.map.call(document.querySelectorAll('[data-it-own] [name]'), function (e) { return e.name; }),
  count: document.querySelector('.it-add').getAttribute('data-n')
})"""


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(ITEMS) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


@pytest.fixture(scope="module")
def page_pick():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PICK) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


@pytest.mark.parametrize("width", [320, 390, 1000])
def test_a_row_shows_its_note_and_fields_only_while_it_says_yes_and_nothing_runs_out_of_the_screen(page, width):
    from browser_app import click

    b, address = page
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-items]')", seconds=15)
    got = json.loads(b.run(STATE))
    assert got["rows"]["Alpha"] == {"on": True, "fields": True, "note": True}, got  # default: true - on from the start of a new install
    assert got["rows"]["Beta "] == {"on": False, "fields": False, "note": False}, got  # No: neither note nor field
    assert not got["sideScroll"] and got["outside"] == 0, got
    click(b, 'label.it-sw:has(input[name="queries__beta__on"])')  # a real click on the switch
    got = json.loads(b.run(STATE))
    assert got["rows"]["Beta "] == {"on": True, "fields": True, "note": True}, got
    assert not got["sideScroll"] and got["outside"] == 0, got
    click(b, 'label.it-sw:has(input[name="queries__alpha__on"])')
    got = json.loads(b.run(STATE))
    assert got["rows"]["Alpha"] == {"on": False, "fields": False, "note": False}, got


def test_own_rows_are_added_and_taken_away_and_the_fields_are_numbered_again(page):
    from browser_app import click

    b, address = page
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    for _ in range(5):  # the plus stops at the limit of the package (max_rows 3)
        click(b, ".it-add")
    got = json.loads(b.run(OWN))
    assert got["n"] == 3 and got["count"] == "3", got
    assert got["names"] == [f"queries__~{n}__{k}" for n in range(3) for k in ("id", "name", "address")], got
    b.run("document.querySelectorAll('[data-it-own] [data-it-id]')[2].value = 'last'")
    click(b, "[data-it-own] .it-del")  # the first one goes
    click(b, "#cdlg-ok")  # ... after the question
    got = json.loads(b.run(OWN))
    assert got["n"] == 2 and got["count"] == "2", got
    assert got["names"] == [f"queries__~{n}__{k}" for n in range(2) for k in ("id", "name", "address")], got
    assert (
        b.run("document.querySelectorAll('[data-it-own] [data-it-id]')[1].value") == "last"
    )  # the row keeps its text, only its number changed


PICK = {
    "id": "pick-demo",
    "kind": "plugin",
    "name": "Pick demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": "alpha",
                    "label": "Alpha row",
                    "default": True,
                    "interface": "speed_kmh",
                    "fields": [{"key": "address", "type": "text", "label": "Address"}],
                }
            ],
            "custom": {
                "label": "Own rows",
                "max_rows": 3,
                "fields": [{"key": "address", "type": "text", "label": "Address"}, {"key": "target", "type": "interface", "label": "x"}],
            },
        }
    ],
}

PICKSTATE = """JSON.stringify((function () {
  var pop = document.querySelector('.ifp-pop'), r = pop.getBoundingClientRect(), taken = document.querySelector('.ifp-row[data-v="speed_kmh"]');
  return {rows: document.querySelectorAll('.ifp-row').length, open: !pop.hidden, inside: r.left >= -1 && r.right <= window.innerWidth + 1, where: [Math.round(r.left), Math.round(r.right), window.innerWidth],
    sideScroll: document.documentElement.scrollWidth > window.innerWidth + 1, value: document.querySelector('select[data-pick]').value,
    takenOff: taken.disabled, takenTag: (taken.querySelector(".ifp-l i") || {}).textContent, shown: document.querySelector('.ifp-btn').textContent,
    groups: document.querySelectorAll('.ifp-grp').length,
    tallest: Math.max.apply(null, Array.prototype.map.call(document.querySelectorAll('.ifp-row'), function (e) { return e.getBoundingClientRect().height; })),
    chosenTag: (document.querySelector('.ifp-row.is-sel .ifp-tag') || {}).textContent || ''};
})())"""


def test_the_list_of_plugin_api_channels_opens_under_its_field_a_taken_one_cannot_be_picked(page_pick):
    from browser_app import click

    b, address = page_pick
    b.open(address, 390, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-items]')", seconds=15)
    click(b, ".it-add")
    b.wait_for("document.querySelector('.ifp-btn')", seconds=10)
    click(b, ".ifp-btn")
    got = json.loads(b.run(PICKSTATE))
    assert got["open"] and got["inside"] and not got["sideScroll"] and got["rows"] > 20 and 3 < got["groups"] < 12, (
        got
    )  # a heading per group, once
    assert got["takenOff"] and "Occupied by" in got["takenTag"], got  # greyed out, with who holds it
    assert got["tallest"] < 52, got  # chip and name in one line (a taken one has a second line: who holds it)
    b.run("document.querySelector('.ifp-row[data-v=\"speed_kmh\"]').click()")  # a click on a taken one changes nothing
    assert json.loads(b.run(PICKSTATE))["value"] == ""
    b.run("document.querySelector('.ifp-row[data-v=\"battery_pct\"]').click()")
    got = json.loads(b.run(PICKSTATE))
    assert got["value"] == "battery_pct" and not got["open"] and got["shown"], got
    click(b, ".ifp-btn")
    assert json.loads(b.run(PICKSTATE))["chosenTag"] == "\u2713 Connected"  # the row that is chosen says so; the free ones say nothing
    click(b, ".ifp-x")  # the window closes; the cross of the field then takes the channel away
    click(b, ".ifp-clear")
    assert json.loads(b.run(PICKSTATE))["value"] == ""


def test_the_channel_field_keeps_its_chevron_its_contour_and_its_size_when_the_mouse_is_over_it(page_pick):
    """The generic hover of a button writes the whole ``background`` (the chevron of the field is a background image: it would vanish or jump) and draws a darker
    contour; a picker that looks like a field keeps both - hover only tints it, like every field (docs/design.md: hover never recolours a contour)."""
    from browser_app import click

    b, address = page_pick
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-items]')", seconds=15)
    click(b, ".it-add")
    b.wait_for("document.querySelector('.ifp-btn')", seconds=10)
    click(b, ".ifp-btn")
    b.run(
        "document.querySelector('.ifp-row[data-v=\"battery_pct\"]').click()"
    )  # a channel is chosen: its name, the cross and the chevron stand in the field
    look = (
        "(function () { var e = document.querySelector('.ifp-btn'), s = getComputedStyle(e), r = e.getBoundingClientRect();"
        " return JSON.stringify([s.backgroundImage.slice(0, 40), s.backgroundPositionX, s.backgroundPositionY, s.backgroundRepeat, s.borderTopColor,"
        " s.borderRightColor, s.borderBottomColor, s.borderLeftColor, Math.round(r.width), Math.round(r.height), s.transform]); })()"
    )
    centre = json.loads(
        b.run(
            "(function () { var e = document.querySelector('.ifp-btn'); e.scrollIntoView({block: 'center', behavior: 'instant'});"
            " var r = e.getBoundingClientRect(); return JSON.stringify({x: r.left + 40, y: r.top + r.height / 2}); })()"
        )
    )
    b.call("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)
    b.run("new Promise(r => setTimeout(r, 400))")
    at_rest = b.run(look)
    assert "url(" in at_rest, ("the field has no chevron at rest", at_rest)
    b.call("Input.dispatchMouseEvent", type="mouseMoved", x=centre["x"], y=centre["y"])
    b.run("new Promise(r => setTimeout(r, 400))")
    hovered = b.run(look)
    b.call("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)
    assert hovered == at_rest, ("the chevron, the contour or the size of the field change with the mouse", at_rest, hovered)


LINES = {
    "id": "lines-demo",
    "kind": "plugin",
    "name": "Lines demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": "alpha",
                    "label": "Alpha",
                    "default": True,
                    "fields": [
                        {"key": "address", "type": "text", "label": "Address"},
                        {
                            "key": "source",
                            "type": "value",
                            "label": "Today",
                            "default": "from the car, a text that is long enough to wrap on a narrow phone screen",
                        },
                        {"key": "last", "type": "value", "label": "Last value received"},
                    ],
                },
                {"id": "beta", "label": "Beta", "fields": [{"key": "note", "type": "value", "default": "Only a note"}]},
            ],
            "custom": {
                "label": "Own rows",
                "name": False,
                "max_rows": 3,
                "fields": [
                    {"key": "address", "type": "text", "label": "Address"},
                    {"key": "last", "type": "value", "label": "Last value received"},
                ],
            },
        }
    ],
}

LINE_STATE = """JSON.stringify((function () {
  var row = document.querySelector('[data-it-row]'), input = row.querySelector('input[name="queries__alpha__address"]').getBoundingClientRect();
  var lines = Array.prototype.map.call(row.querySelectorAll('.it-ro'), function (e) { var r = e.getBoundingClientRect(); return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, text: e.textContent.trim()}; });
  var own = document.querySelector('[data-it-own]'), hid = own && own.querySelector('input[type=hidden][data-it-id]');
  return {input: {bottom: input.bottom, left: input.left}, lines: lines, shown: lines.length && getComputedStyle(row.querySelector('.it-ro')).display !== 'none',
          ownHidden: !!hid, ownNameField: !!(own && own.querySelector('input[type=text][data-it-id]')), ownLines: own ? own.querySelectorAll('.it-ro').length : -1,
          sideScroll: document.documentElement.scrollWidth > window.innerWidth + 1, outside: Array.prototype.filter.call(document.querySelectorAll('.it-ro, .it-row'), function (e) { var r = e.getBoundingClientRect(); return r.right > window.innerWidth + 1; }).length};
})())"""


@pytest.fixture(scope="module")
def page_lines():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(LINES) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


@pytest.mark.parametrize("width", [320, 1000])
def test_a_line_to_read_stands_below_the_input_and_an_own_row_without_a_name_has_no_name_field(page_lines, width):
    from browser_app import click

    b, address = page_lines
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    click(b, ".it-add")
    got = json.loads(b.run(LINE_STATE))
    assert got["lines"][0]["text"].startswith("Today") and got["lines"][1]["text"].endswith("–"), got  # no value yet: a dash
    assert got["lines"][0]["top"] >= got["input"]["bottom"] and got["lines"][1]["top"] >= got["lines"][0]["bottom"], (
        got
    )  # in the order of the fields
    assert got["shown"] and got["ownHidden"] and not got["ownNameField"] and got["ownLines"] == 1, got
    assert not got["sideScroll"] and got["outside"] == 0, got


HEADS = {
    "id": "heads-demo",
    "kind": "plugin",
    "name": "Heads demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "sortable": True,
            "catalog": [{"id": "alpha", "label": "Alpha", "fields": [{"key": "address", "type": "text", "label": "Address"}]}],
            "custom": {
                "label": "Add row",
                "name": False,
                "max_rows": 5,
                "fields": [{"key": "address", "type": "text", "label": "Address"}],
            },
            "headers": {"label": "Add category", "fields": [{"key": "title", "type": "text", "label": "Title"}]},
        }
    ],
}

HEADSTATE = """JSON.stringify((function () {
  var names = [];
  Array.prototype.forEach.call(document.querySelectorAll('[data-it-own]'), function (r) {
    names.push(Array.prototype.map.call(r.querySelectorAll('[name]'), function (e) { return e.name.replace('queries__', ''); }).join(','));
  });
  var adds = document.querySelectorAll('.it-adds .it-add'), a = adds[0].getBoundingClientRect(), b = adds[1].getBoundingClientRect();
  return {names: names, buttons: adds.length, side: Math.abs(a.top - b.top) < 2 && b.left > a.left, count: document.querySelectorAll('[data-it-own]').length,
    sideScroll: document.documentElement.scrollWidth > window.innerWidth + 1};
})())"""


@pytest.fixture(scope="module")
def page_heads():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(HEADS) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


@pytest.mark.parametrize("width", [390, 1000])
def test_a_heading_is_added_beside_a_row_and_the_handle_puts_own_entries_in_order(page_heads, width):
    from browser_app import click

    b, address = page_heads
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-adds')", seconds=15)
    click(b, ".it-adds .it-add:first-child")  # a row
    click(b, '.it-add[data-tpl="header"]')  # a heading
    got = json.loads(b.run(HEADSTATE))
    assert got["buttons"] == 2 and got["side"] and got["count"] == 2 and not got["sideScroll"], got
    assert got["names"] == ["~0__id,~0__address", "~1__id,~1__kind,~1__title"], got
    # the keyboard does what the finger does: the handle of the heading goes up one place, the rows are numbered again
    b.run(
        "var g = document.querySelectorAll('[data-it-own] .grip')[1]; g.focus();"
        "g.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowUp', bubbles: true, cancelable: true}))"
    )
    got = json.loads(b.run(HEADSTATE))
    assert got["names"] == ["~0__id,~0__kind,~0__title", "~1__id,~1__address"], got


def test_the_colour_of_the_entries_follows_the_heading_above_also_after_the_handle_moved_one(page_heads):
    from browser_app import click

    b, address = page_heads
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-adds')", seconds=15)
    click(b, ".it-add[data-tpl='header']")
    click(b, ".it-adds .it-add:first-child")
    tones = "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('[data-it-own]'), function (r) { return r.getAttribute('data-tone'); }))"
    assert json.loads(b.run(tones)) == ["1", "1"]  # the row under the heading has the colour of the heading
    b.run(
        "var g = document.querySelectorAll('[data-it-own] .grip')[1]; g.focus();"
        "g.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowUp', bubbles: true, cancelable: true}))"
    )
    assert json.loads(b.run(tones)) == ["5", "1"]  # the row moved above the heading: grey


SHARED = {
    "id": "shared-demo",
    "kind": "plugin",
    "name": "Shared demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "q",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": f"r{n}",
                    "label": f"Row {n}",
                    "default": True,
                    "fields": [{"key": "channel", "type": "interface", "label": "Channel"}],
                }
                for n in range(10)
            ],
        }
    ],
}


def test_a_long_list_of_rows_shares_one_list_and_each_row_still_shows_what_the_others_hold():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    names = ["speed_kmh", "rpm", "coolant_temp_c", "battery_pct", "heading_deg", "ignition", "odometer_km", "outside_temp_c"]
    with running_app(SHARED) as (base, slug, pk), Browser() as b:
        address = f"{base}/v/{slug}/plugins/{pk}/settings"
        b.open(address, 1000, 900, 1, settle=1.0)
        b.wait_for("document.querySelectorAll('select[data-pick]').length === 10", seconds=15)
        offered = json.loads(
            b.run(
                "JSON.stringify(Array.prototype.map.call(document.querySelector('select[data-pick]').options, function (o) { return o.value; }))"
            )
        )
        if len(offered) < 2:  # (the list is carried once already: read it from the template)
            offered = json.loads(
                b.run(
                    "JSON.stringify(Array.prototype.map.call(document.querySelector('template[data-opts-list]').content.querySelectorAll('option'), function (o) { return o.value; }))"
                )
            )
        wanted = [n for n in names if n in offered]
        assert len(wanted) >= 4, offered
        fill = "; ".join(
            f"(function (s) {{ var t = document.querySelector('template[data-opts-list]'); if (s.options.length < 2 && t) {{ s.innerHTML = t.innerHTML; }} s.value = '{c}'; }})(document.querySelector('[name=\"q__r{n}__channel\"]'))"
            for n, c in enumerate(wanted)
        )
        b.run("window.caBefore = 1; " + fill)
        b.run("document.querySelector('[name=\"q__r0__channel\"]').form.requestSubmit()")
        b.wait_for("!window.caBefore && document.readyState === 'complete'", seconds=15)  # (the first save answers with the token)
        b.open(address, 1000, 900, 1, settle=1.0)
        b.wait_for("document.querySelectorAll('.ifp-btn').length === 10", seconds=15)
        stored = b.run(
            "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('select[data-pick]'), function (s) { return s.value; }))"
        )
        assert json.loads(stored)[: len(wanted)] == wanted, (stored, b.run("document.body.innerText.slice(0, 600)"))
        assert b.run("document.querySelectorAll('template[data-opts-list]').length") == 1
        assert b.run("document.querySelector('[name=\"q__r1__channel\"]').options.length") == 1  # the list is not in the field
        click(b, "[data-it-row]:nth-of-type(2) .ifp-btn")
        got = json.loads(
            b.run(
                f"""JSON.stringify((function () {{
  var s = document.querySelector('[name="q__r1__channel"]'), pop = Array.prototype.filter.call(document.querySelectorAll('.ifp-pop'), function (p) {{ return !p.hidden; }})[0];
  var other = pop.querySelector('.ifp-row[data-v="{wanted[0]}"]'), own = pop.querySelector('.ifp-row[data-v="{wanted[1]}"]');
  return {{value: s.value, rows: pop.querySelectorAll('.ifp-row').length, otherOff: other.disabled, why: (other.querySelector('.ifp-l i') || {{}}).textContent,
    ownOff: own.disabled, ownSel: own.classList.contains('is-sel'), taken: pop.querySelectorAll('.ifp-row.is-off').length}};
}})())"""
            )
        )
        assert got["value"] == wanted[1] and got["rows"] == len(offered), got
        assert got["otherOff"] and "Occupied by Row 0" in got["why"], got
        assert not got["ownOff"] and got["ownSel"], got  # its own channel stays free to it
        assert got["taken"] == len(wanted) - 1, got
