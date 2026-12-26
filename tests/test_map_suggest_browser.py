"""The suggestions of the map search in a real browser at phone width: they appear while typing, the arrow keys and a tap choose, Enter without a choice
still sends the search as before. The app has no way out to the internet here (the map pictures stay empty). Needs Chrome (tools/cdp.py)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

OFFLINE = {"HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9", "NO_PROXY": "127.0.0.1,localhost"}

SPOTS = """import sys
from carassistant import aliases, db
with db.tx() as conn:
    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']
    aliases.save(conn, vid, 52.51, 13.39, 'Poolside', 25)
    tid = conn.execute("INSERT INTO trips(vehicle_id, date, start_place, end_place, start_street, end_street, category, source) "
                       "VALUES(?, '2026-11-01', 'Northtown', 'Southtown', 'Poplar Road 1', 'Mill Lane', 'private', 'track')", (vid,)).lastrowid
    for seq, (lat, lon) in enumerate(((52.50, 13.40), (52.40, 13.30))):
        conn.execute('INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,NULL)', (tid, seq, lat, lon))
"""

SPY = """(function () {  // the page's own requests are written down; the search that is SENT is answered here (no service is there)
  window.__asked = [];
  var real = window.fetch;
  window.fetch = function (url, opts) {
    window.__asked.push(String(url));
    if (String(url).indexOf('/map/search') >= 0) return Promise.resolve(new Response(JSON.stringify({results: [{name: 'Sent result', address: 'x', lat: 52, lon: 13}]})));
    return real.apply(this, arguments);
  };
})()"""

STATE = """JSON.stringify((function () {
  var box = document.querySelector('.map-sug'), input = document.querySelector('.map-search input');
  var rows = [].slice.call(box.querySelectorAll('[role=option]'));
  return {open: !box.hidden, expanded: input.getAttribute('aria-expanded'), active: input.getAttribute('aria-activedescendant'),
    focus: document.activeElement === input, value: input.value,
    rows: rows.map(function (r) { return [r.querySelector('span').textContent, r.querySelector('small').textContent]; }),
    selected: rows.filter(function (r) { return r.getAttribute('aria-selected') === 'true'; }).map(function (r) { return r.id; }),
    heights: rows.map(function (r) { return Math.round(r.getBoundingClientRect().height); }),
    spill: rows.some(function (r) { var a = r.getBoundingClientRect(); return a.left < 0 || a.right > window.innerWidth; }),
    results: !document.querySelector('.map-results').hidden, sheet: document.querySelector('.map-sheet').hidden ? '' : document.querySelector('.ms-t').textContent};
})())"""

KEYS = {"ArrowDown": 40, "ArrowUp": 38, "Enter": 13, "Escape": 27}


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, extra_env=OFFLINE, prepare=SPOTS) as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/v/{slug}/map"


def _key(b, key):
    extra = {"text": "\r", "unmodifiedText": "\r"} if key == "Enter" else {}
    b.call("Input.dispatchKeyEvent", type="keyDown", key=key, code=key, windowsVirtualKeyCode=KEYS[key], **extra)
    b.call("Input.dispatchKeyEvent", type="keyUp", key=key, code=key, windowsVirtualKeyCode=KEYS[key])


def _state(b):
    return json.loads(b.run(STATE))


def _type(b, text):
    from browser_app import click

    b.run("document.querySelector('.map-search input').blur(); document.querySelector('.map-search input').value = ''")
    click(b, ".map-search input")
    b.call("Input.insertText", text=text)


def test_suggestions_appear_and_the_keyboard_and_a_tap_choose(app):
    from browser_app import click

    b, page = app
    b.open(page, 390, 800, 1, settle=1.0)
    b.wait_for("window.L && document.querySelector('.leaflet-tile-pane')", seconds=20)
    b.run(SPY)
    _type(b, "po")
    b.wait_for("document.querySelectorAll('.map-sug [role=option]').length >= 2", seconds=15)
    got = _state(b)
    assert got["open"] and got["expanded"] == "true" and got["active"] is None and got["selected"] == []
    assert got["rows"][0] == ["Poolside", "Own place"] and got["rows"][1] == ["Poplar Road 1", "Visited · Northtown"]
    b.call("Input.insertText", text="t")  # "pot": now the towns of the list too
    b.wait_for(
        "[].some.call(document.querySelectorAll('.map-sug small'), function (s) { return s.textContent.indexOf('Town') === 0; })",
        seconds=15,
    )
    got = _state(b)
    town = next(r for r in got["rows"] if r[0] == "Potsdam")
    assert town[1].startswith("Town · ") and town[1].endswith(" km")
    assert not got["spill"] and min(got["heights"]) >= 40, "rows are big enough to tap and stay on the screen"
    _key(b, "ArrowDown")
    got = _state(b)
    assert got["active"] == "map-sug-0" and got["selected"] == ["map-sug-0"] and got["focus"]
    _key(b, "ArrowUp")
    assert _state(b)["active"] is None  # back in the field
    _key(b, "ArrowUp")
    assert _state(b)["active"] == f"map-sug-{len(got['rows']) - 1}"
    _key(b, "Escape")
    got = _state(b)
    assert not got["open"] and got["expanded"] == "false" and got["value"] == "pot"
    _key(b, "ArrowDown")  # opens it again
    b.wait_for("!document.querySelector('.map-sug').hidden", seconds=10)

    _type(b, "pop")
    b.wait_for("document.querySelector('.map-sug [role=option]')", seconds=15)
    _key(b, "ArrowDown")
    _key(b, "Enter")  # a chosen row: the place, not a search
    got = _state(b)
    assert got["sheet"] == "Poplar Road 1" and got["value"] == "Poplar Road 1" and not got["open"] and not got["focus"]

    _type(b, "pool")
    b.wait_for("document.querySelector('.map-sug [role=option]')", seconds=15)
    click(b, ".map-sug [role=option]")
    got = _state(b)
    assert got["sheet"] == "Poolside" and not got["open"]
    assert not [u for u in json.loads(b.run("JSON.stringify(window.__asked)")) if "/map/search" in u], "typing sends no search"


def test_enter_without_a_choice_sends_the_search_as_before(app):
    b, page = app
    b.open(page, 390, 800, 1, settle=1.0)
    b.wait_for("window.L && document.querySelector('.leaflet-tile-pane')", seconds=20)
    b.run(SPY)
    _type(b, "potsd")
    b.wait_for("document.querySelector('.map-sug [role=option]')", seconds=15)
    _key(b, "Enter")
    b.wait_for("!document.querySelector('.map-results').hidden", seconds=10)
    b.wait_for("new Promise(function (r) { setTimeout(function () { r(true); }, 700); })", seconds=5)  # no late suggestion over the results
    got = _state(b)
    assert got["results"] and not got["open"]
    asked = [u for u in json.loads(b.run("JSON.stringify(window.__asked)")) if "/map/search" in u]
    assert len(asked) == 1 and "q=potsd&bbox=" in asked[0]
