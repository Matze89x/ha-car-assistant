"""The calm settings page of a plugin in a real browser (tools/cdp.py): the token and the new token side by side with room and one under the other on a phone, the status
lines in two columns with room and in one list with lines on a phone (their values at the same place, with and without help), a tap on a line opens its help, a file for
the car with its marks beside the title and its button bottom right, and nothing sticks out at 320 / 390 / 1200 px. Needs Chrome: skipped without it."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PLUGIN = {
    "id": "calm-plug",
    "kind": "plugin",
    "name": "Calm plug",
    "version": "2",
    "settings": [
        {
            "key": "state",
            "type": "value",
            "label": "Connection",
            "help": "Whether the plugin reaches the provider right now. It checks every minute and tells you here.",
            "state": {"ok": ["connected"], "bad": ["offline"]},
        },
        {"key": "car", "type": "value", "label": "Version on the car", "help": "The version the car reported last time it was online."},
        {"key": "seen", "type": "value", "label": "Last message", "format": "datetime", "help": "When the car last sent something."},
        {"key": "plain", "type": "value", "label": "Without help"},
        {"key": "count", "type": "value", "label": "Stations", "help": "How many stations the plugin knows right now."},
    ],
    "files": [
        {
            "name": "app.jar",
            "path": "assets/app.jar",
            "label": "Program for the car",
            "note": "Put it on the card first.",
            "sha256": "a" * 64,
            "size": 123456,
            "version": "8",
            "installed": "car",
        }
    ],
    "bundles": [
        {
            "name": "install.zip",
            "label": "Data package",
            "version": "1.4",
            "installed": "car",
            "entries": [{"from": "assets/app.jar", "to": "mod/app.jar"}],
        }
    ],
}
PREPARE = """
import json, sys
from carassistant import addons, assets, db, pluginsvc
with db.tx() as conn:
    vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (sys.argv[1],)).fetchone()["id"]
    pk = int(sys.argv[2])
    addons.new_token(conn, vid, addons.get(conn, vid, pk))
    addons.set_up(conn, vid, addons.get(conn, vid, pk), {})
    conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"state": "connected", "car": "6", "seen": "2026-12-04T18:30:00+00:00", "plain": "yes", "count": "412"}), pk))
    assert pluginsvc.approve(conn, addons.get(conn, vid, pk)) is None
    assets.record_delivery(conn, addons.get(conn, vid, pk), "install.zip")
"""


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PLUGIN, prepare=PREPARE) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


def _look(b, js):
    return json.loads(b.run(f"JSON.stringify({js})"))


RECT = "function(e){var r=e.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom};}"


def test_the_token_and_the_new_token_side_by_side_with_room_and_one_under_the_other_on_a_phone(page):
    b, url = page
    b.open(url, 1200, 1900, 1, settle=1.0)
    got = _look(
        b,
        f"(function(){{var R={RECT}, w=document.querySelector('.tok-win'), f=w.querySelector('.fld'), n=w.querySelector('.tok-new button'); return {{field:R(f), btn:R(n), cols:getComputedStyle(w.querySelector('.tok-cols')).gridTemplateColumns.split(' ').length, n:document.querySelectorAll('.tok-win').length}};}})()",
    )
    assert got["n"] == 1 and got["cols"] == 2  # ONE window, two columns
    assert (
        got["btn"]["l"] >= got["field"]["r"]
        and abs((got["btn"]["t"] + got["btn"]["b"]) / 2 - (got["field"]["t"] + got["field"]["b"]) / 2) < 6
    )  # side by side, in the same row
    b.open(url, 390, 2600, 1, settle=1.0)
    got = _look(
        b,
        f"(function(){{var R={RECT}, w=document.querySelector('.tok-win'), f=w.querySelector('.fld'), n=w.querySelector('.tok-new button'); return {{field:R(f), btn:R(n), cols:getComputedStyle(w.querySelector('.tok-cols')).gridTemplateColumns.split(' ').length}};}})()",
    )
    assert got["cols"] == 1 and got["btn"]["t"] >= got["field"]["b"]  # one under the other
    assert abs(got["btn"]["r"] - got["field"]["r"]) <= 2  # the button at the right


def test_status_lines_are_two_columns_with_room_and_one_list_with_lines_on_a_phone(page):
    b, url = page
    rows = "[].slice.call(document.querySelectorAll('.set-form .addon-value')).map(function(x){var r=x.getBoundingClientRect(), v=x.querySelector('.av-v').getBoundingClientRect(), cs=getComputedStyle(x); return {l:r.left, t:r.top, vr:v.right, line:parseFloat(cs.borderTopWidth)};})"
    b.open(url, 1200, 1900, 1, settle=1.0)
    wide = _look(b, rows)
    assert len(wide) == 5 and wide[0]["t"] == wide[1]["t"] and wide[1]["l"] > wide[0]["l"]  # two beside each other ...
    assert wide[2]["t"] > wide[0]["t"] and wide[2]["l"] == wide[0]["l"]  # ... and the next two under them
    assert all(r["line"] == 0 for r in wide)  # beside each other, so a line under each would not run through the window: none
    assert (
        abs(wide[2]["vr"] - wide[0]["vr"]) < 1.5
    )  # the value of a line without help stands where the others do (the chevron's room is kept)
    b.open(url, 390, 2600, 1, settle=1.0)
    narrow = _look(b, rows)
    assert len({r["l"] for r in narrow}) == 1 and [r["t"] for r in narrow] == sorted(r["t"] for r in narrow)  # one list
    assert all(r["line"] >= 1 for r in narrow[1:]) and narrow[0]["line"] == 0  # a line between the rows, none above the first
    assert max(r["vr"] for r in narrow) - min(r["vr"] for r in narrow) < 1.5  # all the values end at the same place


def test_a_tap_on_a_status_line_opens_its_help_and_the_next_tap_closes_it(page):
    b, url = page
    b.open(url, 390, 2600, 1, settle=1.0)
    # (the height of the whole line is what is looked at: a closed fold keeps its text laid out for scripts, so the height of the text itself says nothing)
    look = "JSON.stringify((function(){var d=document.querySelector('.addon-value.av-fold'), h=d.querySelector('.addon-help'); return {open:d.open, height:d.getBoundingClientRect().height, text:h.textContent.trim().slice(0, 20), symbol:!!d.querySelector('.addon-help .ico')};})())"
    closed = json.loads(b.run(look))
    assert closed["open"] is False and closed["text"] == "Whether the plugin r"
    assert closed["symbol"] is False  # folded; no info symbol on a line
    b.run("document.querySelector('.addon-value.av-fold summary').click()")
    opened = json.loads(b.run(look))
    assert opened["open"] is True and opened["height"] > closed["height"] + 8  # the help shows: the line grows by its text
    b.run("document.querySelector('.addon-value.av-fold summary').click()")
    again = json.loads(b.run(look))
    assert again["open"] is False and abs(again["height"] - closed["height"]) < 1  # the next tap folds it away again


def test_a_file_for_the_car_has_its_marks_beside_the_title_and_its_button_bottom_right(page):
    b, url = page
    b.open(url, 1200, 1900, 1, settle=1.0)
    got = _look(
        b,
        f"(function(){{var R={RECT}, row=document.querySelector('.ifc-row.cp'), c=row.closest('.card').getBoundingClientRect(), h=row.querySelector('.ifc-head'), m=row.querySelector('.ifc-st'), btn=row.querySelector('.pk-btn'); return {{row:R(row), head:R(h), mark:R(m), btn:R(btn), card:{{r:c.right}}, facts:row.querySelectorAll('.av-list.grp').length, text:btn.textContent.trim()}};}})()",
    )
    assert got["facts"] == 1 and got["text"] == "Download"  # ONE group of facts; the first time the plain word
    assert got["mark"]["t"] >= got["head"]["t"] - 1 and got["mark"]["b"] <= got["head"]["b"] + 1  # the mark stands in the row of the title
    assert got["card"]["r"] - got["btn"]["r"] < 30 and got["btn"]["t"] > got["head"]["b"]  # the button: below, at the right end of the card


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_nothing_sticks_out_of_the_calm_page(page, width):
    b, url = page
    b.open(url, width, 2600, 1, settle=1.0)
    assert b.run("document.documentElement.scrollWidth - innerWidth") <= 0
    over = b.run(
        "[].slice.call(document.querySelectorAll('.tok-win, .ifc-row, .addon-value, .av-list')).filter(function(e){var r=e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1;}).length"
    )
    assert over == 0
