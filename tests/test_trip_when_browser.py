"""The end date of a trip follows its start date and times until it is typed itself. Needs a real browser; skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# types into the form for a new trip, field by field, and notes the end date after each step
TYPE = """JSON.stringify((function () {
  var form = document.querySelector('#trip-add form'), seen = [];
  function type(name, value) {
    form.elements[name].value = value;
    form.elements[name].dispatchEvent(new Event('input', { bubbles: true }));
    seen.push(form.elements.end_date.value);
  }
  type('date', '2026-03-09'); type('start_time', '23:50'); type('end_time', '00:20'); type('end_time', '23:58'); type('date', '2026-02-28');
  type('end_date', '2026-03-05'); type('date', '2026-03-01');
  return { seen: seen, fields: ['date', 'start_time', 'end_date', 'end_time'].map(function (n) { return form.elements[n].type; }) };
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/v/{slug}/trips"


def test_the_end_date_follows_until_it_is_typed(app):
    b, trips = app
    b.open(trips, 390, 800, 1, settle=0.5)
    got = json.loads(b.run(TYPE))
    assert got["fields"] == ["date", "time", "date", "time"], got
    assert got["seen"][:5] == ["2026-03-09", "2026-03-09", "2026-03-10", "2026-03-09", "2026-02-28"], got
    assert got["seen"][5:] == ["2026-03-05", "2026-03-05"], got


# saves a trip with the form for a new one (its pencil is in the list then)
SAVE = """(async function () {
  var form = document.querySelector('#trip-add form');
  form.elements.start_time.value = '08:00';
  form.elements.end_time.value = '08:30';
  await fetch(form.action, { method: 'POST', body: new URLSearchParams(new FormData(form)) });
  return 'saved';
})()"""
WHERE = """JSON.stringify((function () {
  var card = document.getElementById('trip-when');
  var box = card && card.getBoundingClientRect();
  return { hash: location.hash, seen: !!box && box.height > 0 && box.top >= 0 && box.top < window.innerHeight / 2 };
})())"""


def test_the_pencil_of_a_trip_jumps_to_the_card_of_the_times(app):
    b, trips = app
    b.open(trips, 390, 800, 1, settle=0.5)
    assert b.run(SAVE) == "saved"
    b.open(trips, 390, 800, 1, settle=0.5)
    b.run("setTimeout(function () { document.querySelector('.trip-card .trip-pen').click(); }, 0); 1")
    time.sleep(1.5)
    got = json.loads(b.run(WHERE))
    assert got["hash"] == "#trip-when" and got["seen"], got
