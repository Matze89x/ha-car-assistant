"""The calendar of the appointments in a real browser (tools/cdp.py): seven equal columns on every screen, dots on a phone and names on a wide screen, today
marked, the month in the address is no message of the app, a tap on a day shows its appointments and the button there opens the form with that day. Needs
Chrome: skipped without it."""

import json
import sys
from datetime import date
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

READ = """JSON.stringify((function () {
  var g = document.querySelector('.cal-grid'), cells = [].slice.call(g.querySelectorAll('.cal-d')),
      widths = cells.map(function (c) { return Math.round(c.getBoundingClientRect().width); }),
      pill = document.querySelector('.cal-t'), dots = document.querySelector('.cal-m'), slot = document.querySelector('.notice-slot');
  return {n: cells.length, spread: Math.max.apply(null, widths) - Math.min.apply(null, widths), over: document.documentElement.scrollWidth - innerWidth,
          pill: !!pill && getComputedStyle(pill).display !== 'none', dots: !!dots && getComputedStyle(dots).display !== 'none',
          today: !!document.querySelector('.cal-d.today[aria-current=date]'), notice: !!slot && slot.children.length > 0};
})())"""


@pytest.fixture(scope="module")
def cal():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        done = httpx2.post(
            f"{base}/v/{slug}/e/appointments",
            data={"kind": "service", "title": "Brake check", "due_date": date.today().isoformat()},
            follow_redirects=False,
            timeout=30,
        )
        assert done.status_code == 303
        yield b, base, slug


@pytest.mark.parametrize("width", [320, 390, 820, 1200])
def test_seven_equal_columns_dots_on_a_phone_names_on_a_wide_screen(cal, width):
    b, base, slug = cal
    b.open(f"{base}/v/{slug}/e/appointments?month={date.today():%Y-%m}", width, 1800, 1, settle=1.0)
    got = json.loads(b.run(READ))
    assert got["n"] % 7 == 0 and got["n"] >= 28 and got["spread"] <= 1 and got["over"] <= 0, got
    assert got["today"] and not got["notice"]  # today is marked; the month in the address is no message of the app
    if width < 760:
        assert got["dots"] and not got["pill"]  # a phone: a dot for every appointment ...
    else:
        assert got["pill"] and not got["dots"]  # ... a wide screen: its name


def test_a_tap_on_a_day_shows_its_appointments_and_starts_a_new_one_on_it(cal):
    b, base, slug = cal
    b.open(f"{base}/v/{slug}/e/appointments", 390, 1800, 1, settle=1.0)
    b.run("document.querySelector('.cal-d.today').click()")
    b.wait_for("!!document.querySelector('.cal-day') && document.readyState === 'complete'")
    panel = json.loads(
        b.run(
            "JSON.stringify({items: [].map.call(document.querySelectorAll('.cal-it span'), function (s) { return s.textContent; }), sel: document.querySelectorAll('.cal-d.sel').length, open: document.getElementById('addcard').open})"
        )
    )
    assert panel == {"items": ["Brake check"], "sel": 1, "open": False}
    b.run("document.querySelector('.cal-day-h a').click()")
    b.wait_for("document.getElementById('addcard').open && document.readyState === 'complete'")
    assert b.run("document.querySelector('#addcard input[name=due_date]').value !== ''") is True  # the day is in the form
