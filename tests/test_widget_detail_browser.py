"""The amount of information of a tile (Security, Workshop, Appointments, Everything due) in a real browser: the level hides the rows it does not show - at once,
when it is chosen in the widget's settings window, and it is still there after the page is loaded again. Skipped without a Chrome / Chromium."""

import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# how many rows of each tile are there to see
ROWS = """JSON.stringify((function () {
  var out = {};
  ['security', 'service', 'appointments', 'attention'].forEach(function (k) {
    var slot = document.querySelector('.wd-slot[data-k="' + k + '"]');
    if (!slot) { return; }
    out[k] = Array.prototype.filter.call(slot.querySelectorAll('.wd-next, .wd-li'), function (e) { for (; e !== slot; e = e.parentNode) { if (getComputedStyle(e).display === 'none') { return false; } } return true; }).length;  // (a row may be hidden by the box around it)
  });
  return out;
})())"""


def _level(b, key: str, level: str) -> None:
    """What the settings window does when a level is chosen: the slot takes it, the stylesheet does the rest."""
    b.run(f"document.querySelector('.wd-slot[data-k=\"{key}\"]').setAttribute('data-opt-detail', '{level}')")


@pytest.fixture(scope="module")
def home():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk):
        with httpx2.Client(follow_redirects=False, timeout=30) as c:
            for n in range(8):  # enough dates for the tile to have more than its standard rows
                day = (date.today() + timedelta(days=2 + n * 3)).isoformat()
                r = c.post(f"{base}/v/{slug}/appointments", data={"title": f"Date {n}", "due_date": day, "kind": "other"})
                assert r.status_code == 303, r.status_code
        with Browser() as b:
            yield b, f"{base}/v/{slug}"


def _open(b, page: str) -> None:
    b.open(page, 1280, 1800, 1, settle=1.0)
    b.wait_for("document.querySelector('.wd-slot[data-k=\"appointments\"] .wd-v')", seconds=15)


def test_the_level_hides_the_rows_it_does_not_show(home):
    b, page = home
    _open(b, page)
    seen = {}
    for level in ("simple", "normal", "detailed"):
        for key in ("security", "service", "appointments", "attention"):
            _level(b, key, level)
        seen[level] = json.loads(b.run(ROWS))
    for key in ("security", "service", "appointments"):
        assert seen["simple"][key] == 0, seen  # the essentials only: no row
        assert seen["normal"][key] == 0, seen  # standard says the rest in one line, not in rows
    assert seen["detailed"]["appointments"] >= 3, seen  # detailed: the dates as rows
    assert (
        seen["simple"]["attention"] == 2
        and 2 < seen["normal"]["attention"] <= 4
        and seen["detailed"]["attention"] > seen["normal"]["attention"]
    ), seen


DIALOG = "document.getElementById('wopt')"
LEVEL = "document.querySelector('.wd-slot[data-k=\"appointments\"]').getAttribute('data-opt-detail')"
# every request that changes the arrangement is counted: nothing may be sent before *Save*
SPY = "window.sent = 0; var real = window.fetch; window.fetch = function (u, o) { if (o && o.method === 'POST') { window.sent++; } return real.apply(this, arguments); }; 1"


def _settings(b, key: str) -> None:
    b.run("document.getElementById('wd-toggle').click()")  # Customise dashboard ...
    b.run(f"document.querySelector('.wd-slot[data-k=\"{key}\"] .wd-edit-btn').click()")  # ... the pencil of the tile
    assert b.run(f"{DIALOG}.open") is True


def _choose(b, value: str) -> None:
    b.run(
        f"var s = document.querySelector('#wopt-body select'); s.value = '{value}'; s.dispatchEvent(new Event('change', {{ bubbles: true }})); 1"
    )


@pytest.mark.parametrize(
    "way_out", [f"{DIALOG}.querySelector('.vsw-x').click()", f"{DIALOG}.querySelector('.form-bar .button').click()", f"{DIALOG}.close()"]
)
def test_cancel_puts_back_what_was_there_and_stores_nothing(home, way_out):
    """The x, *Cancel* and the ways a phone closes a window (Escape, a tap outside = ``close()``): the choice shows at once on the tile and is gone again."""
    b, page = home
    _open(b, page)
    before, rows = b.run(LEVEL), json.loads(b.run(ROWS))["appointments"]
    b.run(SPY)
    _settings(b, "appointments")
    _choose(b, "detailed")
    assert json.loads(b.run(ROWS))["appointments"] != rows  # seen at once
    b.run(way_out)
    time.sleep(1.0)
    assert b.run(f"{DIALOG}.open") is False
    assert b.run(LEVEL) == before and json.loads(b.run(ROWS))["appointments"] == rows
    assert b.run("window.sent") == 0


def test_save_stores_the_choice(home):
    b, page = home
    _open(b, page)
    before, rows = b.run(LEVEL), json.loads(b.run(ROWS))["appointments"]
    b.run(SPY)
    _settings(b, "appointments")
    _choose(b, "detailed")
    time.sleep(0.6)
    assert b.run("window.sent") == 0  # not before the press
    b.run("window.said = []; window.caSaved = function (ok) { window.said.push(ok); }; 1")
    b.run(f"{DIALOG}.querySelector('[data-wopt-save]').click()")
    b.wait_for("window.said.length > 0", seconds=10)
    assert b.run("window.said[0]") is True and b.run("window.sent") == 1
    _open(b, page)
    assert b.run(LEVEL) == "detailed" and json.loads(b.run(ROWS))["appointments"] > rows
    _settings(b, "appointments")  # (put back for the tests after this one)
    _choose(b, before)
    b.run(f"{DIALOG}.querySelector('[data-wopt-save]').click()")
    time.sleep(1.0)


def test_the_values_are_ticked_and_saved_without_buttons_for_all_or_automatic(home):
    b, page = home
    _open(b, page)
    _settings(b, "car_data")
    assert b.run(f"{DIALOG}.querySelectorAll('.wopt-btns, #wopt-body button').length") == 0
    assert b.run(f"{DIALOG}.querySelector('[data-wopt-save]').classList.contains('primary')") is True
    b.run("var t = document.querySelector('#wopt-body .wopt-tick input:checked'); t.click(); window.gone = t.value; 1")
    gone = b.run("window.gone")
    hidden = f'document.querySelector(\'.wd-slot[data-k="car_data"] [data-ch="{gone}"]\').hidden'
    b.run(f"{DIALOG}.querySelector('.form-bar .button').click()")  # Cancel
    time.sleep(0.5)
    assert b.run(hidden) is False
    _settings_again = "document.querySelector('.wd-slot[data-k=\"car_data\"] .wd-edit-btn').click()"
    b.run(_settings_again)
    assert b.run(f"document.querySelector('#wopt-body .wopt-tick input[value=\"{gone}\"]').checked") is True
    b.run(f"document.querySelector('#wopt-body .wopt-tick input[value=\"{gone}\"]').click()")
    b.run(f"{DIALOG}.querySelector('[data-wopt-save]').click()")
    time.sleep(1.0)
    _open(b, page)
    assert b.run(hidden) is True


def test_the_head_and_the_buttons_stay_while_the_list_scrolls(home):
    b, page = home
    _open(b, page)
    _settings(b, "car_data")
    b.run(f"{DIALOG}.style.maxHeight = '320px'; 1")  # a list longer than the window
    where = (
        "var d = document.getElementById('wopt'), l = document.getElementById('wopt-body'), o = d.getBoundingClientRect();"
        " l.scrollTop = TOP; var x = d.querySelector('.vsw-x').getBoundingClientRect(), s = d.querySelector('[data-wopt-save]').getBoundingClientRect();"
        " JSON.stringify({ scrolls: l.scrollHeight > l.clientHeight + 20, win: d.scrollTop, x: Math.round(x.top - o.top), s: Math.round(o.bottom - s.bottom),"
        " cancel: d.querySelector('.form-bar .button').getBoundingClientRect().bottom <= o.bottom })"
    )
    top = json.loads(b.run(where.replace("TOP", "0")))
    end = json.loads(b.run(where.replace("TOP", "100000")))
    assert top["scrolls"] and top["cancel"] and end["cancel"], (top, end)
    assert top["x"] == end["x"] and 0 <= end["x"] < 60, (top, end)  # the x stands still at the top ...
    assert top["s"] == end["s"] and 0 <= end["s"] < 60 and end["win"] == 0, (top, end)  # ... and Save at the bottom; only the list moves


# a tap as the finger makes it: down and click on whatever lies at that point of the screen
TAP = (
    "var e = document.elementFromPoint(@x, @y), o = { bubbles: true, clientX: @x, clientY: @y };"
    " e.dispatchEvent(new PointerEvent('pointerdown', o)); e.dispatchEvent(new MouseEvent('click', o)); (e.id || e.tagName)"
)


def test_a_tap_on_the_edge_or_a_gap_of_the_window_keeps_it_open(home):
    """A tap BESIDE the window cancels it; a tap inside, on its own padding or between head, list and buttons, is no such tap (it threw the choices away)."""
    b, page = home
    _open(b, page)
    _settings(b, "car_data")
    spots = json.loads(
        b.run(
            f"var r = {DIALOG}.getBoundingClientRect(), bar = {DIALOG}.querySelector('.form-bar').getBoundingClientRect(), x = r.left + r.width / 2;"
            " JSON.stringify([[x, r.bottom - 3], [x, bar.top - 3], [r.left + 4, r.top + r.height / 2]].map(function (p) { return p.map(Math.round); }))"
        )
    )
    for x, y in spots:
        assert b.run(TAP.replace("@x", str(x)).replace("@y", str(y))) == "wopt", (x, y)  # (the window itself lies there)
        assert b.run(f"{DIALOG}.open") is True, (x, y)
    b.run(TAP.replace("@x", "3").replace("@y", "3"))
    assert b.run(f"{DIALOG}.open") is False


def test_a_refresh_of_live_values_leaves_the_open_window_alone(home):
    """The page reads itself again while values change (static/livepoll.js). An answer that was already on its way when the window opened waits: it must not take
    the window's settings away (and *Save* would then keep the old choice)."""
    b, page = home
    _open(b, page)
    assert b.run("!!document.body.getAttribute('data-live-poll')") is True
    b.run(
        "var real = window.fetch, poll = document.body.getAttribute('data-live-poll'), n = 0; window.release = null; window.fetch = function (u, o) {"
        " if (String(u) === poll) { return Promise.resolve(new Response(JSON.stringify({ v: 'changed' + (++n) }))); }"
        " if (!o || o.method !== 'POST') { return new Promise(function (done) { window.release = function () { real(u, o).then(done); }; }); }"
        " return real.apply(this, arguments); }; 1"
    )
    b.wait_for("!!window.release", seconds=15)  # the page is on its way ...
    b.run("window.slot = document.querySelector('.wd-slot[data-k=\"appointments\"]'); 1")
    _settings(b, "appointments")  # ... and only now the window opens
    b.run("window.release(); 1")
    time.sleep(1.5)
    assert b.run(f"{DIALOG}.open") is True and b.run("document.querySelectorAll('#wopt-body select').length") > 0
    assert b.run("window.slot.isConnected") is True
    b.run(f"{DIALOG}.close()")


def test_the_ring_of_the_last_setting_has_room(home):
    b, page = home
    _open(b, page)
    _settings(b, "appointments")
    room = b.run(
        "var l = document.getElementById('wopt-body'), s = l.querySelectorAll('select'); l.scrollTop = 100000;"
        " Math.round(l.getBoundingClientRect().bottom - s[s.length - 1].getBoundingClientRect().bottom)"
    )
    assert room >= 3, room
    b.run(f"{DIALOG}.close()")


def test_a_value_ticked_off_and_on_again_keeps_the_automatic_choice(home):
    """There is no button back to the automatic choice: a window that looks as before must store nothing else than before."""
    b, page = home
    _open(b, page)
    stored = "document.querySelector('.wd-slot[data-k=\"car_data\"]').getAttribute('data-opt-channels')"
    b.run("document.querySelector('.wd-slot[data-k=\"car_data\"]').setAttribute('data-opt-channels', 'auto'); 1")
    b.run(SPY)
    _settings(b, "car_data")
    b.run("var t = document.querySelector('#wopt-body .wopt-tick input:checked'); t.click(); window.one = t; 1")
    assert b.run(stored) != "auto"
    b.run("window.one.click(); 1")
    assert b.run(stored) == "auto"
    b.run(f"{DIALOG}.querySelector('[data-wopt-save]').click()")
    time.sleep(0.6)
    assert b.run("window.sent") == 0


def test_a_late_answer_does_not_draw_the_page_again_over_the_next_window(home):
    """After a save the page may be read again (a failed save, or what the server works out). A window opened meanwhile holds unsaved choices: the page waits."""
    b, page = home
    _open(b, page)
    b.run(
        "window.stay = 1; var real = window.fetch; window.fetch = function (u, o) {"
        " if (o && o.method === 'POST') { return new Promise(function (done) { window.fail = function () { done(new Response('', { status: 500 })); }; }); }"
        " return real.apply(this, arguments); }; 1"
    )
    _settings(b, "appointments")
    _choose(b, "detailed")
    b.run(f"{DIALOG}.querySelector('[data-wopt-save]').click()")
    b.wait_for("!!window.fail", seconds=10)  # the save is on its way
    b.run("document.querySelector('.wd-slot[data-k=\"security\"] .wd-edit-btn').click()")  # the next window, before the answer
    b.run("window.fail(); 1")
    time.sleep(2.5)
    assert b.run("window.stay === 1") is True and b.run(f"{DIALOG}.open") is True
    b.run(f"{DIALOG}.close()")
    b.wait_for("!window.stay", seconds=10)  # now the page is read again
