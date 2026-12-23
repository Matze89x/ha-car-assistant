"""The settings of the type ``items`` on a real browser: a row shows its note and fields only while it says Yes (a click on its switch), own rows are added and taken
away (the fields are numbered again), a row another plugin holds is locked, and at the width of a phone nothing runs out of the screen. Needs a real browser
(tools/cdp.py); skipped without one."""

import copy
import json
import sys
import time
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


ADDRESS = {"key": "address", "type": "text", "label": "Address"}
LAST = {"key": "last", "type": "value", "label": "Last"}
MODE = {
    "key": "mode",
    "type": "select",
    "label": "Mode",
    "default": "a",
    "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
}
FOLD = {
    "id": "fold-demo",
    "kind": "plugin",
    "name": "Fold demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": rid,
                    "label": rid.title(),
                    "icon": "puzzle",
                    "default": True,
                    "fields": [{"key": "target", "type": "interface", "label": "Channel"}, ADDRESS, LAST],
                }
                for rid in ("alpha", "beta", "gamma")
            ]
            + [{"id": "delta", "label": "Delta", "icon": "puzzle", "interface": "range_km", "fields": [ADDRESS, LAST]}],
            "custom": {
                "label": "Own rows",
                "icon": "puzzle",
                "max_rows": 6,
                "fields": [
                    {"key": "target", "type": "interface", "label": "Channel"},
                    MODE,
                    {**ADDRESS, "show_if": {"key": "mode", "equals": "b"}},
                    LAST,
                ],
            },
        }
    ],
}

FOLDSTATE = """JSON.stringify({
  open: Array.prototype.map.call(document.querySelectorAll('.it-row.it-c.is-open'), function (r) { return r.querySelector('.it-h b').textContent; }),
  built: document.querySelectorAll('.it-row.it-c .ifp').length,
  sent: Array.prototype.map.call(new FormData(document.querySelector('.set-form')).entries().toArray(), function (p) { return p[0] + '=' + p[1]; }).filter(function (x) { return x.indexOf('queries__') === 0; })
})"""


@pytest.fixture(scope="module")
def page_fold():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(FOLD) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


def _more(row: str) -> str:
    return f'.it-row:has([name="queries__{row}__address"]) .it-more'


def test_one_row_is_open_at_a_time_and_closing_loses_nothing(page_fold):
    from browser_app import click

    b, address = page_fold
    b.open(address, 390, 500, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    before = json.loads(b.run(FOLDSTATE))
    assert before["open"] == [] and before["built"] == 0, before  # the picker of a folded row is not built ...
    assert "queries__alpha__target=" in before["sent"], before  # ... its field is in the form all the same
    click(b, _more("alpha"))
    got = json.loads(b.run(FOLDSTATE))
    assert got["open"] == ["Alpha"] and got["built"] == 1, got
    b.run("document.querySelector('[name=\"queries__alpha__address\"]').value = 'typed'")
    top = "document.querySelector('.it-row:has([name=\"queries__gamma__address\"])').getBoundingClientRect().top"
    b.run(f"scrollTo(0, scrollY + {top} - 200)")
    was = b.run(top)
    b.run(f"document.querySelector('{_more('gamma')}').click()")
    got = json.loads(b.run(FOLDSTATE))
    assert got["open"] == ["Gamma"], got
    assert abs(b.run(top) - was) <= 1, (was, b.run(top))  # the row that was tapped stays where it was
    assert "queries__alpha__address=typed" in got["sent"], got
    click(b, _more("gamma"))  # closing it opens nothing
    assert json.loads(b.run(FOLDSTATE))["open"] == []


def test_a_row_with_an_error_stays_open_when_another_is_opened(page_fold):
    from browser_app import click

    b, address = page_fold
    b.open(address, 390, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    click(b, _more("alpha"))
    b.run("document.querySelector('[name=\"queries__alpha__address\"]').closest('label').classList.add('has-err')")
    click(b, _more("beta"))
    assert json.loads(b.run(FOLDSTATE))["open"] == ["Alpha", "Beta"]


def test_new_rows_close_the_others_and_conditions_still_follow_after_a_row_is_taken_away(page_fold):
    from browser_app import click

    b, address = page_fold
    b.open(address, 1000, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    click(b, _more("alpha"))
    for _ in range(3):
        click(b, ".it-add")
    assert b.run("document.querySelectorAll('.it-row.it-c.is-open').length") == 1
    hidden = "Array.prototype.map.call(document.querySelectorAll('[data-it-own]'), function (r) { return r.querySelector('[name$=\"__address\"]').closest('label').hidden; }).join()"
    assert b.run(hidden) == "true,true,true"
    b.run(
        "(function () { var s = document.querySelector('[name=\"queries__~2__mode\"]'); s.value = 'b'; s.dispatchEvent(new Event('change', {bubbles: true})); })()"
    )
    assert b.run(hidden) == "true,true,false"
    click(b, "[data-it-own] .it-del")  # the first one goes, the others are numbered again
    click(b, "#cdlg-ok")
    assert b.run(hidden) == "true,false"
    b.run(
        "(function () { var s = document.querySelector('[name=\"queries__~0__mode\"]'); s.value = 'b'; s.dispatchEvent(new Event('change', {bubbles: true})); })()"
    )
    assert b.run(hidden) == "false,false"


def _label(row: int) -> str:
    return f"(function () {{ var b = document.querySelectorAll('[data-it-own]')[{row}].querySelector('.it-save button span'); return b ? b.textContent : ''; }})()"


def _channels(select: str, *values: str) -> str:
    """Opens the channel list of the field ``select`` and says for each channel whether it is free; closes it again."""
    return f"""JSON.stringify((function () {{
      var s = document.querySelector('[name="{select}"]'), btn = s.closest('.ifp').querySelector('.ifp-btn'); btn.click();
      var pop = document.querySelector('.ifp-pop[open]'), out = {{}};
      {json.dumps(list(values))}.forEach(function (v) {{
        var r = pop.querySelector('.ifp-row[data-v="' + v + '"]'), why = r.querySelector('.ifp-l i');
        out[v] = r.disabled ? (why && !why.hidden ? why.textContent : 'off') : 'free';
      }});
      pop.querySelector(".ifp-x").click(); return out; }})())"""


def _set(name: str, value: str) -> str:
    return f"(function () {{ var s = document.querySelector('[name=\"{name}\"]'); s.value = '{value}'; s.dispatchEvent(new Event('change', {{bubbles: true}})); }})()"


def _set_up(b, address: str) -> None:
    """The first save of a new install answers with the page of its token: done once, so that every later save comes back to the settings."""
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.set-form')", seconds=15)
    b.run("window.__old = 1; document.querySelector('.set-form > .form-bar button.primary').click()")
    b.wait_for("!window.__old && document.readyState === 'complete'", seconds=20)


def _save_here(b, selector: str) -> None:
    """Clicks the Save of a row and waits for the page that comes back (a mark on the old one tells the two apart)."""
    b.run(f"window.__old = 1; document.querySelector('{selector}').click()")  # (no mouse: nothing scrolls before the click)
    b.wait_for(
        "!window.__old && document.readyState === 'complete' && document.querySelector('.set-form .it-row.is-open .it-save')", seconds=20
    )


def test_an_opened_row_has_its_save_a_new_one_says_add_and_the_page_comes_back_to_it(page_fold):
    from browser_app import click

    b, address = page_fold
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    assert b.run("document.querySelectorAll('.it-save').length") == 0  # made when a row is opened
    click(b, _more("alpha"))
    assert b.run("document.querySelector('.it-row.is-open .it-save button span').textContent") == "Save"
    click(b, ".it-add")
    assert b.run(_label(0)) == "Add"
    assert (
        b.run(
            "Array.prototype.filter.call(document.querySelectorAll('.it-save'), function (e) { return e.getBoundingClientRect().height; }).length"
        )
        == 1
    )
    b.run(_set("queries__~0__mode", "b"))
    b.run("document.querySelector('[name=\"queries__~0__name\"]').value = 'extra'")
    b.run("document.querySelector('[name=\"queries__~0__address\"]').value = '22F40D'")
    top = "document.querySelector('[data-it-own]').getBoundingClientRect().top"
    b.run("document.querySelector('[data-it-own] .it-save').scrollIntoView({block: 'center', behavior: 'instant'})")
    was = b.run(top)
    _save_here(b, "[data-it-own] .it-save button")
    assert b.run("document.querySelector('[name=\"queries__~0__address\"]').value") == "22F40D"  # saved
    assert b.run(_label(0)) == "Save"  # it is no new row any more
    b.wait_for(f"Math.abs({top} - ({was})) <= 2", seconds=5)  # the page stands at the row again


def test_a_channel_shows_as_occupied_or_free_as_the_page_stands_also_before_saving(page_fold):
    from browser_app import click

    b, address = page_fold
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    click(b, ".it-add")
    last = "document.querySelectorAll('[data-it-own]').length - 1"
    n = b.run(last)
    mine = f"queries__~{n}__target"
    click(b, _more("alpha"))
    b.run(_set("queries__alpha__target", "speed_kmh"))  # picked, not saved
    b.run(f"document.querySelectorAll('[data-it-own]')[{n}].querySelector('.it-more').click()")
    got = json.loads(b.run(_channels(mine, "speed_kmh", "battery_pct", "range_km")))
    assert got["speed_kmh"].endswith("Alpha") and got["battery_pct"] == "free" and got["range_km"] == "free", got
    b.run("document.querySelector('[name=\"queries__delta__on\"]').click()")  # the row with a channel of its own says Yes
    assert json.loads(b.run(_channels(mine, "range_km")))["range_km"].endswith("Delta")
    b.run("document.querySelector('[name=\"queries__delta__on\"]').click()")
    b.run(_set("queries__alpha__target", "battery_pct"))  # changed again: the first one is free, the other occupied
    got = json.loads(b.run(_channels(mine, "speed_kmh", "battery_pct", "range_km")))
    assert got["speed_kmh"] == "free" and got["battery_pct"].endswith("Alpha") and got["range_km"] == "free", got


def test_a_channel_a_saved_row_lets_go_of_is_free_at_once_and_is_sent(page_fold):
    from browser_app import click

    b, address = page_fold
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    click(b, _more("alpha"))
    b.run(_set("queries__alpha__target", "gear"))
    _save_here(b, ".it-row.is-open .it-save button")
    assert b.run("document.querySelector('[name=\"queries__alpha__target\"]').value") == "gear"
    click(b, _more("beta"))
    assert json.loads(b.run(_channels("queries__beta__target", "gear")))["gear"].endswith("Alpha")  # the server says so
    click(b, _more("alpha"))
    b.run(_set("queries__alpha__target", "engine_rpm"))
    click(b, _more("beta"))
    assert json.loads(b.run(_channels("queries__beta__target", "gear")))["gear"] == "free"
    b.run(
        "(function () { var s = document.querySelector('[name=\"queries__beta__target\"]'); s.closest('.ifp').querySelector('.ifp-btn').click(); document.querySelector('.ifp-pop[open] .ifp-row[data-v=\"gear\"]').click(); })()"
    )
    assert (
        b.run("new FormData(document.querySelector('.set-form')).get('queries__beta__target')") == "gear"
    )  # a choice once greyed out is sent


CARDS = {
    "id": "cards-demo",
    "kind": "plugin",
    "name": "Cards demo",
    "version": "1.0.0",
    "settings": [
        {"type": "tab", "id": "data", "label": "Data", "cards": True},
        {"type": "section", "label": "First"},
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": rid,
                    "label": rid.title(),
                    "icon": "puzzle",
                    "default": True,
                    "fields": [{"key": "target", "type": "interface", "label": "Channel"}, ADDRESS, LAST],
                }
                for rid in ("alpha", "beta")
            ],
            "custom": {
                "label": "Own rows",
                "icon": "puzzle",
                "max_rows": 6,
                "fields": [{"key": "target", "type": "interface", "label": "Channel"}, ADDRESS, LAST],
            },
        },
        {"type": "section", "label": "Second"},
        {"key": "note", "type": "text", "label": "Note"},
        {"type": "tab", "id": "other", "label": "Other"},
        {"key": "host", "type": "text", "label": "Host"},
    ],
}

# which Save buttons are to be seen: below the sections ("cards": one per card, "bottom") and in the rows ("rows")
BARS = """JSON.stringify((function () {
  function seen(e) { return e.checkVisibility() && e.getClientRects().length > 0; }  // (a closed group keeps the boxes of what it holds)
  var f = document.querySelector('.set-form');
  return { cards: Array.prototype.map.call(f.querySelectorAll('.set-card > .form-bar'), seen).map(Number).join(''),
           bottom: Number(seen(f.querySelector(':scope > .form-bar'))), rows: Array.prototype.filter.call(f.querySelectorAll('.it-save'), seen).length };
})())"""


@pytest.fixture()
def page_cards():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(CARDS) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


def _bars(b) -> dict:
    time.sleep(0.15)  # (the page looks again after the change)
    return json.loads(b.run(BARS))


def test_below_the_sections_save_shows_only_for_what_no_open_row_carries(page_cards):
    from browser_app import click

    b, address = page_cards
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.set-form')", seconds=15)
    assert _bars(b) == {"cards": "11", "bottom": 0, "rows": 0}  # never saved: there as before
    b.run("window.__old = 1; document.querySelector('.set-card > .form-bar button.primary').click()")
    b.wait_for("!window.__old && document.readyState === 'complete'", seconds=20)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 0}  # saved, nothing changed: no Save at the foot of the sections
    click(b, _more("alpha"))
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 1}
    b.run(
        "(function () { var i = document.querySelector('[name=\"queries__alpha__address\"]'); i.value = '22F40D'; i.dispatchEvent(new Event('input', {bubbles: true})); })()"
    )
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 1}  # the open row saves it
    click(b, _more("alpha"))
    assert _bars(b) == {"cards": "10", "bottom": 0, "rows": 0}  # closed with something unsaved: its section says so
    click(b, "[data-set-tabs] a[data-tab=other]")
    assert _bars(b)["bottom"] == 1  # a tab without such rows keeps its Save
    click(b, "[data-set-tabs] a[data-tab=data]")
    assert _bars(b) == {"cards": "10", "bottom": 0, "rows": 0}


def test_a_switch_a_row_taken_away_and_a_field_beside_the_list_bring_the_save_back(page_cards):
    from browser_app import click

    b, address = page_cards
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 0}
    b.run("document.querySelector('[name=\"queries__beta__on\"]').click()")
    assert _bars(b) == {"cards": "10", "bottom": 0, "rows": 0}
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    b.run(
        "(function () { var i = document.querySelector('[name=\"note\"]'); i.value = 'x'; i.dispatchEvent(new Event('input', {bubbles: true})); })()"
    )
    assert _bars(b) == {"cards": "01", "bottom": 0, "rows": 0}
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    click(b, ".it-add")
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 1}  # the new row carries it ("Add")
    b.run("document.querySelector('[data-it-own] .it-del').click(); document.getElementById('cdlg-ok').click()")
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 0}  # it was never saved: nothing is different from the page as it came
    # a row that IS saved, taken away
    click(b, ".it-add")
    b.run("document.querySelector('[data-it-own] [name$=__name]').value = 'mine'")
    b.run("document.querySelector('[data-it-own] .it-save').scrollIntoView({block: 'center', behavior: 'instant'})")
    _save_here(b, "[data-it-own] .it-save button")
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-it-own] .it-del')", seconds=15)
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 0}
    b.run("document.querySelector('[data-it-own] .it-del').click(); document.getElementById('cdlg-ok').click()")
    assert _bars(b) == {"cards": "10", "bottom": 0, "rows": 0}


def test_a_change_beside_an_open_row_shows_the_save_below_until_it_is_undone(page_cards):
    from browser_app import click

    b, address = page_cards
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    click(b, _more("alpha"))
    typed = "(function () {{ var i = document.querySelector('[name=\"note\"]'); i.value = '{}'; i.dispatchEvent(new Event('input', {{bubbles: true}})); }})()"
    b.run(typed.format("x"))
    assert _bars(b) == {"cards": "01", "bottom": 0, "rows": 1}  # the open row is far from that field: its section keeps a Save of its own
    b.run(typed.format(""))
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 1}
    b.run("document.querySelector('[name=\"queries__beta__on\"]').click()")  # another row, closed
    assert _bars(b) == {"cards": "10", "bottom": 0, "rows": 1}
    b.run("document.querySelector('[name=\"queries__beta__on\"]').click()")
    assert _bars(b) == {"cards": "00", "bottom": 0, "rows": 1}


GROUPED = {
    "id": "grouped-demo",
    "kind": "plugin",
    "name": "Grouped demo",
    "version": "1.0.0",
    "settings": [
        {"key": "note", "type": "text", "label": "Note"},
        {"type": "group", "label": "More"},
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [{"id": "alpha", "label": "Alpha", "icon": "puzzle", "default": True, "fields": [ADDRESS, LAST]}],
        },
        {
            "key": "feeds",
            "type": "list",
            "label": "Feeds",
            "name_label": "Name",
            "value_label": "Value",
            "templates": [{"name": "Ready", "value": "r"}],
            "default": [{"name": "One", "value": "1"}, {"name": "Two", "value": "2"}],
        },
    ],
}


def test_a_list_row_added_or_removed_and_a_closed_group_bring_the_save():
    from browser_app import click

    app, Browser = _app(GROUPED)
    with app as (base, slug, pk), Browser() as b:
        address = f"{base}/v/{slug}/plugins/{pk}/settings"
        _set_up(b, address)
        group = "document.querySelector('form#aform details').open = {}"

        def fresh():
            b.open(address, 390, 800, 1, settle=1.0)
            b.wait_for("document.querySelector('.it-more')", seconds=15)
            b.run(group.format("true"))
            assert _bars(b) == {"cards": "", "bottom": 0, "rows": 0}

        fresh()
        b.run("document.querySelector('.lf-row .lf-del').click()")
        assert _bars(b) == {"cards": "", "bottom": 1, "rows": 0}
        fresh()
        b.run("document.querySelector('.lf-addtpl').click()")
        assert _bars(b) == {"cards": "", "bottom": 1, "rows": 0}
        fresh()
        click(b, _more("alpha"))
        b.run(
            "var i = document.querySelector('[name=\"queries__alpha__address\"]'); i.value = '22F40D'; i.dispatchEvent(new Event('input', {bubbles: true}))"
        )
        assert _bars(b) == {"cards": "", "bottom": 0, "rows": 1}
        b.run(group.format("false"))  # the row, and its Save, are out of sight
        assert _bars(b) == {"cards": "", "bottom": 1, "rows": 0}


def test_a_channel_let_go_of_in_a_list_that_was_hidden_when_the_page_came_is_free():
    from browser_app import click

    package = {
        "id": "late-demo",
        "kind": "plugin",
        "name": "Late demo",
        "version": "1.0.0",
        "settings": [
            {"key": "extra", "type": "bool", "label": "Extra"},
            {
                "key": "queries",
                "type": "items",
                "label": "Readings",
                "show_if": {"key": "extra", "equals": "1"},
                "catalog": [
                    {
                        "id": rid,
                        "label": rid.title(),
                        "default": True,
                        "fields": [{"key": "target", "type": "interface", "label": "Channel"}, LAST],
                    }
                    for rid in ("alpha", "beta")
                ],
            },
        ],
    }
    app, Browser = _app(package)
    with app as (base, slug, pk), Browser() as b:
        address = f"{base}/v/{slug}/plugins/{pk}/settings"
        _set_up(b, address)
        b.open(address, 390, 800, 1, settle=1.0)
        b.run("document.querySelector('[name=extra]').click()")
        click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
        b.run(_set("queries__alpha__target", "gear"))
        _save_here(b, ".it-row.is-open .it-save button")
        b.open(address, 390, 800, 1, settle=1.0)
        b.run("document.querySelector('[name=extra]').click()")  # switched off and saved: the list is hidden when the page comes
        b.run("window.__old = 1; document.querySelector('.set-form > .form-bar button.primary').click()")
        b.wait_for("!window.__old && document.readyState === 'complete'", seconds=20)
        b.open(address, 390, 800, 1, settle=1.0)
        b.run("document.querySelector('[name=extra]').click()")
        click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
        b.run(_set("queries__alpha__target", ""))
        click(b, '.it-row:has([name="queries__beta__target"]) .it-more')
        assert json.loads(b.run(_channels("queries__beta__target", "gear")))["gear"] == "free"


def test_free_and_occupied_are_asked_again_when_a_row_or_a_list_opens(page_cards):
    from browser_app import click

    b, address = page_cards
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    # another plugin takes a channel while the page is open: the answer of the server says so
    b.run(
        "window.__taken = {gear: 'Other plugin'}; window.__asked = 0; window.fetch = function () { window.__asked += 1; var t = window.__taken; return Promise.resolve({ ok: true, json: function () { return Promise.resolve({ taken: t }); } }); }"
    )
    click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
    assert b.run("window.__asked") >= 1
    got = json.loads(b.run(_channels("queries__alpha__target", "gear", "speed_kmh")))
    assert got["gear"].endswith("Other plugin") and got["speed_kmh"] == "free", got
    b.run("document.querySelector('.ifp-pop[open] .ifp-x') && document.querySelector('.ifp-pop[open] .ifp-x').click()")
    b.run("window.__taken = {range_km: 'Other plugin'}")
    b.run("document.querySelector('[name=\"queries__alpha__target\"]').closest('.ifp').querySelector('.ifp-btn').click()")
    b.wait_for("document.querySelector('.ifp-pop[open] .ifp-row[data-v=range_km] i').textContent.indexOf('Other plugin') > 0", seconds=5)
    b.run("document.querySelector('.ifp-pop[open] .ifp-x').click()")
    b.run("window.__taken = {speed_kmh: 'Other plugin'}")  # meanwhile: the first one is free again, another is taken
    b.run("document.querySelector('[name=\"queries__alpha__target\"]').closest('.ifp').querySelector('.ifp-btn').click()")
    b.wait_for("document.querySelector('.ifp-pop[open] .ifp-row[data-v=speed_kmh]').disabled", seconds=5)
    assert b.run("document.querySelector('.ifp-pop[open] .ifp-row[data-v=gear]').disabled") is False
    b.run("document.querySelector('.ifp-pop[open] .ifp-row[data-v=gear]').click()")
    b.run("window.__taken = {gear: 'Other plugin'}")
    click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
    click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
    b.wait_for(
        "document.querySelector('.it-row.is-open .ifp-held')", seconds=5
    )  # what this row has chosen is held elsewhere now: said, and kept
    assert b.run("new FormData(document.querySelector('.set-form')).get('queries__alpha__target')") == "gear"


def _enter(b) -> None:
    for kind in ("keyDown", "keyUp"):
        b.call(
            "Input.dispatchKeyEvent",
            type=kind,
            key="Enter",
            code="Enter",
            windowsVirtualKeyCode=13,
            **({"text": "\r"} if kind == "keyDown" else {}),
        )


def _app(package):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    return running_app(package), Browser


def test_enter_still_saves_after_a_row_was_opened(page_fold):
    from browser_app import click

    b, address = page_fold
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    click(b, '.it-row:has([name="queries__alpha__target"]) .it-more')
    b.run("window.__old = 1; var i = document.querySelector('[name=\"queries__alpha__address\"]'); i.value = '22F40D'; i.focus()")
    _enter(b)
    b.wait_for("!window.__old && document.readyState === 'complete'", seconds=20)
    assert b.run("document.querySelector('[name=\"queries__alpha__address\"]').value") == "22F40D"


def test_a_row_is_found_again_after_a_refused_save(page_fold):
    from browser_app import click

    b, address = page_fold
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-add')", seconds=15)
    click(b, ".it-add")  # no name: the save is refused
    b.run("window.__old = 1; document.querySelector('[data-it-own] .it-save button').click()")
    b.wait_for(
        "!window.__old && document.readyState === 'complete' && document.querySelector('[data-it-own].is-open .it-save')", seconds=20
    )
    assert b.run(
        "document.querySelector('[data-it-own]').getBoundingClientRect().top < innerHeight"
    )  # the fault is in it: the page stands there
    b.run("document.querySelector('[name=\"queries__~0__name\"]').value = 'extra'")
    b.run("document.querySelector('[data-it-own] .it-save').scrollIntoView({block: 'center', behavior: 'instant'})")
    _save_here(b, "[data-it-own] .it-save button")
    assert b.run("document.querySelector('[data-it-own] .it-save').getBoundingClientRect().top < innerHeight")


RANGE = {
    "id": "range-demo",
    "kind": "plugin",
    "name": "Range demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "catalog": [
                {
                    "id": rid,
                    "label": rid.title(),
                    "icon": "puzzle",
                    "default": True,
                    "fields": [{"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 10}, LAST],
                }
                for rid in ("alpha", "beta")
            ],
        }
    ],
}


def test_a_number_the_browser_refuses_opens_its_row_instead_of_doing_nothing():
    from browser_app import click

    app, Browser = _app(RANGE)
    with app as (base, slug, pk), Browser() as b:
        b.open(f"{base}/v/{slug}/plugins/{pk}/settings", 390, 800, 1, settle=1.0)
        click(b, '.it-row:has([name="queries__alpha__factor"]) .it-more')
        b.run("window.__old = 1; var i = document.querySelector('[name=\"queries__alpha__factor\"]'); i.value = '99'")
        click(b, '.it-row:has([name="queries__beta__factor"]) .it-more')
        assert b.run("document.querySelectorAll('.it-row.is-open').length") == 2  # a row with a refused value stays open
        click(b, '.it-row:has([name="queries__alpha__factor"]) .it-more')  # closed by hand
        b.run("document.querySelector('.it-row.is-open .it-save button').click()")
        b.wait_for("document.querySelector('.it-row:has([name=\"queries__alpha__factor\"]).is-open')", seconds=5)
        assert b.run("window.__old") == 1  # nothing was sent


GUIDE = {
    "id": "guide-demo",
    "kind": "plugin",
    "name": "Guide demo",
    "version": "1.0.0",
    "setup": {"steps": [{"id": "a", "title": "Set", "settings": ["queries"]}]},
    "settings": [
        {
            "key": "queries",
            "type": "items",
            "label": "Readings",
            "custom": {
                "label": "Own rows",
                "icon": "puzzle",
                "max_rows": 6,
                "fields": [
                    {"key": "target", "type": "interface", "label": "Channel"},
                    MODE,
                    {**ADDRESS, "show_if": {"key": "mode", "equals": "b"}},
                ],
            },
        }
    ],
}


def test_in_the_guide_a_new_row_obeys_its_conditions_and_a_row_without_a_line_is_named():
    from browser_app import click

    app, Browser = _app(GUIDE)
    with app as (base, slug, pk), Browser() as b:
        b.open(f"{base}/v/{slug}/plugins/{pk}/guide?step=2", 390, 800, 1, settle=1.0)
        b.wait_for("document.querySelector('.it-add')", seconds=15)
        click(b, ".it-add")
        address = "document.querySelector('[name=\"queries__~0__address\"]').closest('[data-rowif]').hidden"
        assert b.run(address) is True  # mode "a": no address
        assert b.run("document.querySelectorAll('.it-save').length") == 0  # the guide has its own buttons
        b.run("document.querySelector('[name=\"queries__~0__name\"]').value = 'Engine row'")
        b.run(_set("queries__~0__target", "gear"))
        click(b, ".it-add")
        got = json.loads(b.run(_channels("queries__~1__target", "gear")))
        assert got["gear"].startswith("\U0001f512") and got["gear"].endswith("Occupied by Engine row"), got


def test_a_list_a_condition_hides_takes_no_channel():
    from browser_app import click

    rows = lambda key, value: {  # noqa: E731
        "key": key,
        "type": "items",
        "label": key.title(),
        "show_if": {"key": "which", "equals": value},
        "catalog": [
            {
                "id": f"{key}1",
                "label": f"{key.title()} row",
                "default": True,
                "fields": [{"key": "target", "type": "interface", "label": "Channel"}, LAST],
            }
        ],
    }
    package = {
        "id": "two-demo",
        "kind": "plugin",
        "name": "Two demo",
        "version": "1.0.0",
        "settings": [
            {
                "key": "which",
                "type": "select",
                "label": "Which",
                "default": "a",
                "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
            },
            rows("one", "a"),
            rows("two", "b"),
        ],
    }
    app, Browser = _app(package)
    with app as (base, slug, pk), Browser() as b:
        b.open(f"{base}/v/{slug}/plugins/{pk}/settings", 390, 800, 1, settle=1.0)
        b.wait_for("document.querySelector('.it-more')", seconds=15)
        click(b, '.it-row:has([name="one__one1__target"]) .it-more')
        b.run(_set("one__one1__target", "gear"))
        b.run(_set("which", "b"))
        click(b, '.it-row:has([name="two__two1__target"]) .it-more')
        assert json.loads(b.run(_channels("two__two1__target", "gear")))["gear"] == "free"


def test_a_row_moved_with_its_handle_brings_the_save_back():
    from browser_app import click
    from test_joined_lists_browser import PACKAGE  # rows that fold AND are moved with a handle (a list drawn inside another one)

    package = copy.deepcopy(PACKAGE)
    package["settings"][0]["fields"].append({"key": "factor", "type": "number", "label": "Factor"})  # something to open the row for
    app, Browser = _app(package)
    with app as (base, slug, pk), Browser() as b:
        address = f"{base}/v/{slug}/plugins/{pk}/settings"
        _set_up(b, address)
        b.open(address, 390, 800, 1, settle=1.0)
        b.wait_for("document.querySelector('.it-row.it-c[data-sort-item] .grip')", seconds=15)
        assert _bars(b) == {"cards": "", "bottom": 0, "rows": 0}
        b.run("document.querySelector('.it-row.it-c[data-sort-item] .grip').focus()")
        for kind in ("keyDown", "keyUp"):
            b.call("Input.dispatchKeyEvent", type=kind, key="ArrowDown", code="ArrowDown", windowsVirtualKeyCode=40)
        assert _bars(b) == {"cards": "", "bottom": 1, "rows": 0}
        click(b, '.it-row:has([name="official__km__factor"]) .it-more')  # the row that is switched on
        assert _bars(b) == {"cards": "", "bottom": 1, "rows": 1}  # an open row does not speak for the order of the whole list


def test_a_card_a_condition_hides_does_not_keep_the_save_to_itself():
    from browser_app import click

    package = {
        "id": "hidden-card-demo",
        "kind": "plugin",
        "name": "Hidden card demo",
        "version": "1.0.0",
        "settings": [
            {"type": "tab", "id": "main", "label": "Main"},
            {
                "key": "mode",
                "type": "select",
                "label": "Mode",
                "default": "cloud",
                "options": [{"value": "cloud", "label": "Cloud"}, {"value": "local", "label": "Local"}],
            },
            {"type": "tab", "id": "data", "label": "Data", "cards": True},
            {"type": "section", "label": "Readings"},
            {
                "key": "queries",
                "type": "items",
                "label": "Readings",
                "catalog": [{"id": "alpha", "label": "Alpha", "icon": "puzzle", "default": True, "fields": [ADDRESS, LAST]}],
            },
            {"type": "section", "label": "Login", "show_if": {"key": "mode", "equals": "cloud"}},
            {"key": "user", "type": "text", "label": "User"},
            {"type": "section", "label": "Misc"},
            {"key": "note", "type": "text", "label": "Note"},
        ],
    }
    app, Browser = _app(package)
    with app as (base, slug, pk), Browser() as b:
        address = f"{base}/v/{slug}/plugins/{pk}/settings"
        _set_up(b, address)
        b.open(address, 390, 800, 1, settle=1.0)
        b.wait_for("document.querySelector('.set-form')", seconds=15)
        click(b, "[data-set-tabs] a[data-tab=data]")
        b.run("var u = document.querySelector('[name=user]'); u.value = 'me'; u.dispatchEvent(new Event('input', {bubbles: true}))")
        click(b, "[data-set-tabs] a[data-tab=main]")
        b.run("var m = document.querySelector('[name=mode]'); m.value = 'local'; m.dispatchEvent(new Event('change', {bubbles: true}))")
        click(b, "[data-set-tabs] a[data-tab=data]")
        assert "1" in _bars(b)["cards"]


def test_a_value_the_browser_puts_back_late_is_seen(page_cards):
    b, address = page_cards
    _set_up(b, address)
    b.open(address, 390, 800, 1, settle=1.0)
    b.wait_for("document.querySelector('.it-more')", seconds=15)
    b.run("document.querySelector('[name=\"queries__beta__on\"]').checked = false")  # (as a browser does after "back": no event)
    b.run("window.dispatchEvent(new Event('pageshow'))")
    assert _bars(b)["cards"] == "10"
