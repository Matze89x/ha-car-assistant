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
        yield b, f"{base}/v/{slug}/integrations/{pk}/settings"


@pytest.fixture(scope="module")
def page_pick():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PICK) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/integrations/{pk}/settings"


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
    assert got["names"] == [f"queries__~{n}__{k}" for n in range(3) for k in ("id", "address")], got
    b.run("document.querySelectorAll('[data-it-own] [data-it-id]')[2].value = 'last'")
    click(b, "[data-it-own] .it-del")  # the first one goes
    got = json.loads(b.run(OWN))
    assert got["n"] == 2 and got["count"] == "2", got
    assert got["names"] == [f"queries__~{n}__{k}" for n in range(2) for k in ("id", "address")], got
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
    takenOff: taken.disabled, takenTag: taken.querySelector('.ifp-tag').textContent, shown: document.querySelector('.ifp-btn').textContent,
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
    assert got["takenOff"] and got["takenTag"] == "Occupied", got  # greyed out, only "Occupied" (who holds it is the tooltip)
    assert got["tallest"] < 40, (
        got
    )  # ONE line per channel: the name, after it its own name in small letters (cut with "..." when it is too long)
    b.run("document.querySelector('.ifp-row[data-v=\"speed_kmh\"]').click()")  # a click on a taken one changes nothing
    assert json.loads(b.run(PICKSTATE))["value"] == ""
    b.run("document.querySelector('.ifp-row[data-v=\"battery_pct\"]').click()")
    got = json.loads(b.run(PICKSTATE))
    assert got["value"] == "battery_pct" and not got["open"] and got["shown"], got
    click(b, ".ifp-btn")
    assert json.loads(b.run(PICKSTATE))["chosenTag"] == "Connected"  # the row that is chosen says so; the others say Open / Occupied
    click(b, ".ifp-clear")
    assert json.loads(b.run(PICKSTATE))["value"] == ""
