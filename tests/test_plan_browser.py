"""The plan page of the additive integration in a real browser (tools/cdp.py): the stops as tiles (a long name breaks at its gaps inside the tile), tapping one
asks before it becomes the next refuel, the (i) in the header opens the window "How it works", the editor is three windows (stops, additives, reminder) that
add a stop and rename an additive and save them, the question after a refuel is answered on the fuel page, and the page fits every screen.
Needs Chrome: skipped without it."""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PACKAGE = json.loads((ROOT / "carassistant/app/carassistant/stdsource/integrations/additive/plugin.json").read_text(encoding="utf-8"))
READ = """JSON.stringify((function () {
  var tiles = [].map.call(document.querySelectorAll('[data-track] .pl-tile'), function (li) {
    var l = li.querySelector('.pl-l'), s = li.querySelector('select[data-stop]');
    return {on: li.classList.contains('on'), dose: li.classList.contains('dose'), label: l ? l.textContent.trim() : '', pick: s ? s.value : null};
  });
  var root = document.querySelector('[data-plan]');
  return {tiles: tiles, ask: !!document.querySelector('.pl-q-btns'), editing: root.classList.contains('is-editing'),
          over: document.documentElement.scrollWidth - innerWidth};
})())"""


@pytest.fixture(scope="module")
def plan():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PACKAGE) as (base, slug, _pk), Browser() as b:
        yield b, base, slug


def _post(base, slug, path, data):
    return httpx.post(f"{base}/v/{slug}/{path}", data=data, follow_redirects=False, timeout=30)


def _make(base, slug, stops="0,1,0,2", on="1"):
    done = _post(
        base,
        slug,
        "reminders/additive/additive/plan",
        {
            "save": "1",
            "stops": stops,
            "cn1": "Example Cleaner",
            "ca1": "250",
            "cu1": "ml",
            "cn2": "Sample Booster",
            "ca2": "0,15",
            "cu2": "l",
            "on": on,
            "range": "200",
        },
    )
    assert done.status_code == 303


def _refuel(base, slug):
    day = datetime.now(UTC).date().isoformat()
    _post(base, slug, "e/fuel", {"date": day, "amount": "40", "price_total": "60", "odometer_km": str(60000 + int(time.time()) % 1000)})


def _open(b, base, slug, width=390, path="m/additive"):
    b.open(f"{base}/v/{slug}/{path}", width, 1800, 1, settle=1.0)


def _state(b):
    return json.loads(b.run(READ))


def test_the_stops_are_tiles_and_the_next_one_is_marked(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    got = _state(b)
    assert [t["label"] for t in got["tiles"]] == ["Clean", "Example Cleaner", "Clean", "Sample Booster"]
    assert (
        [t["dose"] for t in got["tiles"]] == [False, True, False, True] and got["tiles"][0]["on"] and not got["editing"] and not got["ask"]
    )


def test_tapping_a_stop_asks_before_it_becomes_the_next_refuel(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    b.run("document.querySelectorAll('[data-track] button.pl-view')[1].click()")  # the third tile
    b.wait_for("document.getElementById('cdlg') && document.getElementById('cdlg').open")
    assert "Make stop 3" in b.run("document.getElementById('cdlg-m').textContent")
    b.run("document.querySelector('#cdlg [data-cancel]').click()")  # not now: nothing changed
    assert _state(b)["tiles"][0]["on"]
    b.run("document.querySelectorAll('[data-track] button.pl-view')[1].click()")
    b.wait_for("document.getElementById('cdlg').open")
    b.run("document.getElementById('cdlg-ok').click()")
    b.wait_for("location.search.indexOf('saved') >= 0 && document.readyState === 'complete' && document.querySelector('[data-plan]')")
    assert _state(b)["tiles"][2]["on"]  # now stop 3 is the next refuel


def test_the_editor_adds_a_stop_and_an_additive_and_saves_them(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    b.run("document.querySelector('[data-plan-edit]').click()")
    assert _state(b)["editing"]
    b.run("document.querySelector('[data-add-stop]').click()")  # a fifth stop ...
    b.run(
        "(function(){var s=document.querySelectorAll('[data-track] .pl-tile select[data-stop]'); s[s.length-1].value='2';"
        "var n=document.querySelector('[data-row=\"1\"] [data-name]'); n.value='Cleaner Plus'; n.dispatchEvent(new Event('input',{bubbles:true}));})()"
    )  # ... that is additive 2, and additive 1 gets a new name
    assert _state(b)["tiles"][-1]["pick"] == "2"
    b.run("document.querySelector('[data-plan-form] .form-bar .primary').click()")
    b.wait_for("location.search.indexOf('saved') >= 0 && document.readyState === 'complete' && document.querySelector('[data-plan]')")
    got = _state(b)
    assert [t["label"] for t in got["tiles"]] == ["Clean", "Cleaner Plus", "Clean", "Sample Booster", "Sample Booster"]


def test_removing_an_additive_turns_its_stops_into_plain_refuels_and_renumbers_the_rest(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    b.run("document.querySelector('[data-plan-edit]').click()")
    b.run("document.querySelector('[data-row=\"1\"] [data-remove-row]').click()")  # additive 1 is gone, additive 2 moves up to its place
    picks = [t["pick"] for t in _state(b)["tiles"]]
    assert picks == ["0", "0", "0", "1"]  # the stop that used additive 1 is a plain refuel now; the one with additive 2 uses number 1
    assert b.run("document.querySelector('[data-row=\"1\"] [data-name]').value") == "Sample Booster"
    assert b.run("document.querySelector('[data-row=\"2\"]').hidden") is True


def test_the_question_after_a_refuel_stays_until_it_is_answered_yes(plan):
    b, base, slug = plan
    _make(base, slug, stops="1,0")
    _post(base, slug, "reminders/additive/additive/plan", {"step": "0"})
    _refuel(base, slug)  # a refuel at the stop with the additive
    _open(b, base, slug, path="e/fuel")
    assert _state_on_fuel(b) is True  # the question stands on top of the fuel page
    b.run("document.querySelector('.pl-q-btns button[value=no]').click()")
    b.wait_for("document.readyState === 'complete' && location.pathname.indexOf('/e/fuel') > 0 && !document.querySelector('.pl-q-btns')")
    _refuel(base, slug)  # the next refuel: asked again, the plan did not move on
    _open(b, base, slug, path="e/fuel")
    assert _state_on_fuel(b) is True
    b.run("document.querySelector('.pl-q-btns button[value=yes]').click()")
    b.wait_for("document.readyState === 'complete' && location.pathname.indexOf('/e/fuel') > 0 && !document.querySelector('.pl-q-btns')")
    _open(b, base, slug)
    assert _state(b)["tiles"][1]["on"]  # only now the plan went on to stop 2


def _state_on_fuel(b):
    return bool(b.run("!!document.querySelector('.pl-q-btns')"))


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_page_fits_the_screen_in_both_modes(plan, width):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug, width=width)
    assert _state(b)["over"] <= 0
    b.run("document.querySelector('[data-plan-edit]').click()")
    b.run(
        "document.querySelector('[data-add-row]') && !document.querySelector('[data-add-row]').hidden && document.querySelector('[data-add-row]').click()"
    )
    assert _state(b)["over"] <= 0  # nothing sticks out, with the editor open and a third additive row


def test_the_info_in_the_header_opens_the_window_how_it_works(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    assert b.run("!!document.querySelector('.pl-howto')") is False  # (no card of its own any more)
    assert b.run("document.getElementById('plan-info').open") is False
    b.run("document.querySelector('.page-head [data-open=\"plan-info\"]').click()")
    assert b.run("document.getElementById('plan-info').open") is True
    assert b.run("document.querySelectorAll('#plan-info li').length") == 4
    b.run("document.querySelector('#plan-info .form-bar [data-close]').click()")
    assert b.run("document.getElementById('plan-info').open") is False


def test_the_other_two_windows_and_the_bar_show_only_while_the_plan_is_made(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    shown = "JSON.stringify(['.pl-adds', '.pl-rem', '.pl-bar'].map(function (q) { return getComputedStyle(document.querySelector(q)).display !== 'none'; }))"
    assert json.loads(b.run(shown)) == [False, False, False]
    b.run("document.querySelector('[data-plan-edit]').click()")
    assert json.loads(b.run(shown)) == [True, True, True]
    bar = json.loads(
        b.run(
            "JSON.stringify((function () { var r = document.querySelector('.pl-bar').getBoundingClientRect(); var c = document.querySelector('.pl-rem').getBoundingClientRect(); return {right: Math.round(r.right), card: Math.round(c.right), save: Math.round(document.querySelector('.pl-bar .primary').getBoundingClientRect().right)}; })())"
        )
    )
    assert abs(bar["save"] - bar["card"]) <= 2  # the buttons end at the right edge of the windows


@pytest.mark.parametrize("width", [320, 390, 760])
def test_a_long_name_breaks_at_its_gaps_inside_the_tile(plan, width):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug, width=width)
    got = json.loads(
        b.run(
            """JSON.stringify([].map.call(document.querySelectorAll('[data-track] .pl-tile .pl-view'), function (v) {
  var r = v.getBoundingClientRect(), l = v.querySelector('.pl-l'), q = l.getBoundingClientRect();
  return {t: l.textContent.trim(), inside: q.left >= r.left - 1 && q.right <= r.right + 1 && l.scrollWidth <= l.clientWidth + 1, h: Math.round(r.height)};
}))"""
        )
    )
    assert all(x["inside"] for x in got), got  # nothing runs out of its tile
    assert (
        len({x["h"] for x in got if x["t"] in ("Clean", "Example Cleaner")}) == 1 or width < 400
    )  # (the tiles of one row are as high as the highest)
