"""The plan page of the additive integration in a real browser (tools/cdp.py): the stops as tiles (a long name breaks at its gaps inside the tile), tapping one
asks before it becomes the next refuel, the (i) in the header opens the window "How it works", the editor is three windows (stops, additives, reminder) that
add a stop and rename an additive and save them, each window by itself, the question after a refuel is answered on the fuel page, and the page fits every screen.
Needs Chrome: skipped without it."""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx2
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
  return {tiles: tiles, ask: !!document.querySelector('.pl-q-btns'), editing: !!document.querySelector('.pl-win.is-editing'),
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
    return httpx2.post(f"{base}/v/{slug}/{path}", data=data, follow_redirects=False, timeout=30)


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


def _saved(b):
    """Waits for the page the server sends back after a save - not for the old one: its address says ``saved`` after the first save already, so a marker
    put on the page before the click (``_mark``) tells the old page from the new one."""
    b.wait_for(
        "!window.__old_page && location.search.indexOf('saved') >= 0 && document.readyState === 'complete' && document.querySelector('[data-plan]')"
    )


def _mark(b):
    b.run("window.__old_page = true")


def test_each_window_is_made_and_saved_by_itself(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    b.run("document.querySelector('[data-win=\"adds\"] [data-win-edit]').click()")  # the additives first: additive 1 gets a new name
    assert _state(b)["editing"]
    b.run(
        "(function(){var n=document.querySelector('[data-row=\"1\"] [data-name]'); n.value='Cleaner Plus'; n.dispatchEvent(new Event('input',{bubbles:true}));})()"
    )
    _mark(b)
    b.run("document.querySelector('[data-win=\"adds\"] .pl-bar .primary').click()")
    _saved(b)
    assert [t["label"] for t in _state(b)["tiles"]] == [
        "Clean",
        "Cleaner Plus",
        "Clean",
        "Sample Booster",
    ]  # the stops follow the name; nothing else changed
    b.run("document.querySelector('[data-win=\"stops\"] [data-win-edit]').click()")  # then the stops: a fifth one with additive 2
    b.run("document.querySelector('[data-add-stop]').click()")
    b.run("(function(){var s=document.querySelectorAll('[data-track] .pl-tile select[data-stop]'); s[s.length-1].value='2';})()")
    assert _state(b)["tiles"][-1]["pick"] == "2"
    _mark(b)
    b.run("document.querySelector('[data-win=\"stops\"] .pl-bar .primary').click()")
    _saved(b)
    assert [t["label"] for t in _state(b)["tiles"]] == ["Clean", "Cleaner Plus", "Clean", "Sample Booster", "Sample Booster"]
    b.run("document.querySelector('[data-win=\"rem\"] [data-win-edit]').click()")  # and the reminder
    b.run("document.querySelector('[data-win=\"rem\"] select[name=range]').value='300'")
    _mark(b)
    b.run("document.querySelector('[data-win=\"rem\"] .pl-bar .primary').click()")
    _saved(b)
    assert "300" in b.run("document.querySelector('.pl-remview').textContent")
    assert len(_state(b)["tiles"]) == 5  # (saving the reminder left the stops alone)


def test_removing_an_additive_turns_its_stops_into_plain_refuels_and_renumbers_the_rest(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    b.run("document.querySelector('[data-win=\"adds\"] [data-win-edit]').click()")
    b.run("document.querySelector('[data-row=\"1\"] [data-remove-row]').click()")  # additive 1 is gone, additive 2 moves up to its place
    picks = [t["pick"] for t in _state(b)["tiles"]]
    assert picks == ["0", "0", "0", "1"]  # the stop that used additive 1 is a plain refuel now; the one with additive 2 uses number 1
    assert b.run("document.querySelector('[data-row=\"1\"] [data-name]').value") == "Sample Booster"
    assert b.run("document.querySelector('[data-row=\"2\"]').hidden") is True
    b.run(
        "document.querySelector('[data-win=\"adds\"] .pl-bar .primary').click()"
    )  # saved: the stops that were saved follow the additives (nobody pressed Save on them)
    _saved(b)
    assert [t["label"] for t in _state(b)["tiles"]] == ["Clean", "Clean", "Clean", "Sample Booster"]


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
    b.run(
        "[].forEach.call(document.querySelectorAll('[data-win-edit]'), function (e) { e.click(); })"
    )  # every window open at once: the widest case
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


def test_only_the_window_that_is_made_shows_its_editor_and_its_bar(plan):
    b, base, slug = plan
    _make(base, slug)
    _open(b, base, slug)
    shown = "JSON.stringify(['adds', 'stops', 'rem'].map(function (k) { var w = document.querySelector('[data-win=' + k + ']'); return [getComputedStyle(w.querySelector('.pl-bar')).display !== 'none', getComputedStyle(w.querySelector('[data-win-edit]')).display !== 'none']; }))"
    assert json.loads(b.run(shown)) == [[False, True], [False, True], [False, True]]  # looking: three Edit buttons, no bar
    b.run("document.querySelector('[data-win=\"rem\"] [data-win-edit]').click()")
    assert json.loads(b.run(shown)) == [
        [False, False],
        [False, False],
        [True, False],
    ]  # the reminder is made: only its bar; the others wait
    bar = json.loads(
        b.run(
            "JSON.stringify((function () { var r = document.querySelector('[data-win=rem] .pl-bar .primary').getBoundingClientRect(); var c = document.querySelector('[data-win=rem]').getBoundingClientRect(); return {save: Math.round(r.right), card: Math.round(c.right)}; })())"
        )
    )
    assert 0 <= bar["card"] - bar["save"] <= 24  # the buttons end at the right edge of their window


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


def test_the_ring_draws_every_stop_and_the_next_one_is_big(plan):
    b, base, slug = plan
    _make(base, slug)
    _post(base, slug, "reminders/additive/additive/plan", {"step": "0"})
    _open(b, base, slug, width=1200)
    got = json.loads(
        b.run(
            """JSON.stringify((function(){var r=document.querySelector('.pl-ring'), box=r.getBoundingClientRect(),
  now=r.querySelector('.pl-r-node.now .pl-r-dot').getBoundingClientRect(), other=r.querySelector('.pl-r-node.later .pl-r-dot').getBoundingClientRect();
  return {nodes: r.querySelectorAll('.pl-r-node').length, square: Math.abs(box.width - box.height) <= 1, bigger: now.width > other.width, centre: r.querySelector('.pl-ring-c b').textContent};})())"""
        )
    )
    assert got == {"nodes": 4, "square": True, "bigger": True, "centre": "1"}


@pytest.mark.parametrize("width", [390, 1000, 1200])
def test_the_stops_share_the_whole_row_and_scroll_only_when_it_is_too_narrow(plan, width):
    b, base, slug = plan
    _make(base, slug)  # four stops
    _open(b, base, slug, width=width)
    got = json.loads(
        b.run(
            """JSON.stringify((function(){var t=document.querySelector('[data-track]'), r=t.getBoundingClientRect(), tiles=[].slice.call(t.querySelectorAll('.pl-tile')),
  cap=t.querySelector('.pl-cap').getBoundingClientRect();
  return {scroll: t.scrollWidth > t.clientWidth + 1, gap: Math.round(r.right - cap.right), widths: tiles.map(function(x){return Math.round(x.getBoundingClientRect().width);}),
          over: document.documentElement.scrollWidth - innerWidth};})())"""
        )
    )
    assert got["over"] <= 0
    if got["scroll"]:  # too narrow for the stops: the row scrolls and no tile is squeezed
        assert min(got["widths"]) >= 126
    else:  # they fit: they share the whole width, and the sign at the end stands at the end of the row
        assert got["gap"] <= 2 and max(got["widths"]) - min(got["widths"]) <= 1
    if width == 390:
        assert got["scroll"]  # a phone scrolls ...
    if width == 1200:
        assert not got["scroll"]  # ... a wide screen shows every stop (in between it depends on the room beside More)


def test_a_long_round_scrolls_and_brings_the_next_stop_into_view(plan):
    b, base, slug = plan
    _make(base, slug, stops="0,1,0,2,0,1,0,2,0,1")  # ten stops
    _post(base, slug, "reminders/additive/additive/plan", {"step": "8"})
    _open(b, base, slug, width=390)
    got = json.loads(
        b.run(
            """JSON.stringify((function(){var t=document.querySelector('[data-track]'), r=t.getBoundingClientRect(), on=t.querySelector('.pl-tile.on').getBoundingClientRect();
  return {scrolls: t.scrollWidth > t.clientWidth + 1, moved: t.scrollLeft > 0, inside: on.left >= r.left - 1 && on.right <= r.right + 1, over: document.documentElement.scrollWidth - innerWidth};})())"""
        )
    )
    assert got["scrolls"] and got["moved"] and got["inside"] and got["over"] <= 0


@pytest.mark.parametrize("width", [320, 390, 1100])
def test_the_number_and_the_label_of_the_next_tile_sit_in_one_row_without_touching(plan, width):
    b, base, slug = plan
    _make(base, slug, stops="0,1,0,2")
    _open(b, base, slug, width)
    b.wait_for("document.querySelector('.pl-tile.on .pl-hd')", seconds=15)
    got = json.loads(
        b.run(
            """JSON.stringify((function () {
      var hd = document.querySelector('.pl-tile.on .pl-hd'), nb = hd.querySelector('.pl-n'), st = hd.querySelector('.pl-st');
      var n = nb.getBoundingClientRect(), s = st.getBoundingClientRect(), t = hd.closest('.pl-tile').getBoundingClientRect();
      return {gap: s.left - n.right, inside: n.left >= t.left && s.right <= t.right + 0.5, clipped: st.scrollWidth > st.clientWidth + 1};
    })())"""
        )
    )
    assert got["gap"] >= 2 and got["inside"] and not got["clipped"], got  # the number, then the word: no overlap, nothing cut off


PICKS = (
    "JSON.stringify([].map.call(document.querySelectorAll('[data-track] .pl-tile select[data-stop]'), function (s) { return s.value; }))"
)
GRIPS = "JSON.stringify([].map.call(document.querySelectorAll('[data-track] .pl-tile [data-grip]'), function (g) { var r = g.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }))"


def _mouse(b, kind, x, y, buttons=0):
    b.call(
        "Input.dispatchMouseEvent",
        type=kind,
        x=x,
        y=y,
        button="left" if buttons or kind != "mouseMoved" else "none",
        buttons=buttons,
        clickCount=1 if kind in ("mousePressed", "mouseReleased") else 0,
    )


def test_a_stop_is_moved_by_grabbing_its_number_and_by_the_arrow_keys(plan):
    b, base, slug = plan
    _make(base, slug, stops="0,1,0,2")
    _open(b, base, slug, 1100)
    b.run("document.querySelector('[data-win=stops] [data-win-edit]').click()")
    time.sleep(0.4)
    assert json.loads(b.run(PICKS)) == ["0", "1", "0", "2"]
    (x1, y1) = json.loads(b.run(GRIPS))[1]  # grab the number of stop 2 ...
    first = json.loads(
        b.run(
            "var r = document.querySelector('[data-track] .pl-tile').getBoundingClientRect(); JSON.stringify([r.left, r.top, r.width, r.height])"
        )
    )
    to_x, to_y = first[0] + 14, first[1] + first[3] / 2  # ... and let go over the left half of stop 1
    _mouse(b, "mouseMoved", x1, y1)
    _mouse(b, "mousePressed", x1, y1, buttons=1)
    for step in range(1, 9):
        _mouse(b, "mouseMoved", x1 + (to_x - x1) * step / 8, y1 + (to_y - y1) * step / 8, buttons=1)
        time.sleep(0.04)
    assert b.run("!!document.querySelector('.pl-drop')") is True  # a bar says where it will land
    _mouse(b, "mouseReleased", to_x, to_y)
    time.sleep(0.3)
    assert json.loads(b.run(PICKS)) == ["1", "0", "0", "2"]  # the stop moved from place 2 to place 1
    assert b.run("!!document.querySelector('.pl-drop, .pl-tile.is-dragging')") is False  # (nothing of the dragging is left)
    assert (
        b.run(
            "[].map.call(document.querySelectorAll('[data-track] .pl-tile'), function (li) { return li.classList.contains('on'); }).indexOf(true)"
        )
        == 0
    )  # the position that is next stays on its number
    b.run(
        "var g = document.querySelector('[data-track] .pl-tile [data-grip]'); g.focus(); g.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true}))"
    )
    assert json.loads(b.run(PICKS)) == ["0", "1", "0", "2"]  # the arrow keys: one place later
    numbers = "JSON.stringify([].map.call(document.querySelectorAll('[data-track] .pl-tile [data-grip]'), function (g) { return g.textContent; }))"
    assert json.loads(b.run(numbers)) == ["1", "2", "3", "4"]  # the numbers follow the places
    b.run("document.querySelector('[data-win=stops] .primary').click()")  # saved in the order shown
    time.sleep(1.2)
    _open(b, base, slug, 1100)
    assert json.loads(
        b.run(
            "JSON.stringify([].map.call(document.querySelectorAll('[data-track] .pl-tile'), function (li) { var s = li.querySelector('select[data-stop]'); return s ? s.value : null; }))"
        )
    ) == ["0", "1", "0", "2"]
