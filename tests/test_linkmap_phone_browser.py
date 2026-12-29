"""The connections page on a phone in a real browser: a tap on a result of the search opens the window of the signals, narrowed to the channel that
was searched for, with its date and time. A text inside a value stays as it was sent, and the window does not stay behind when the page gets wide.
Skipped without a Chrome / Chromium."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PLUGIN = {"id": "search-test", "kind": "plugin", "name": "Search Test", "version": "1.0.0"}

# what the plugin has sent: eight values of its own (enough for the search field of the window), one of them looked for
SENT = """
import sys
from carassistant import db, linkmap
with db.tx() as conn:
    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']
    names = ['box.needle'] + [f'box.value{n}' for n in range(8)]
    for name in names:
        conn.execute("INSERT OR REPLACE INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?, ?, '7', datetime('now'))", (vid, name))
    linkmap.record(conn, vid, 'search-test', 'POST', ['', 'api', 'v1', 'vehicles', str(vid), 'signals'], {'signals': {name: 7 for name in names}})
"""


def _tap(b, selector: str) -> None:
    """A finger on the middle of the element (touch events, so the field loses the focus as on a phone)."""
    x, y = json.loads(
        b.run(
            f"(function () {{ var r = document.querySelector('{selector}').getBoundingClientRect(); return JSON.stringify([r.x + r.width / 2, r.y + r.height / 2]); }})()"
        )
    )
    b.call("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    b.call("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


def test_a_tap_on_a_result_of_the_search_opens_that_signal(tmp_path):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PLUGIN, prepare=SENT) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/plugins/connections", 390, 844, 2, settle=1.0)
        b.call("Emulation.setTouchEmulationEnabled", enabled=True)
        _tap(b, "#lm-q")
        b.call("Input.insertText", text="box.needle")
        b.wait_for("!document.getElementById('lm-hits').hidden", seconds=10)
        time.sleep(0.3)
        _tap(b, "#lm-hits li")
        b.wait_for("document.getElementById('lm-detail').open && document.querySelectorAll('#lm-rows .lm-rowbtn').length", seconds=10)
        assert b.run("document.getElementById('lm-dq').value") == "box.needle"
        assert b.run("document.querySelectorAll('#lm-rows .lm-rowbtn').length") == 1
        row = b.run("document.querySelector('#lm-rows .lm-rowbtn').innerText")
        assert "needle" in row and ":" in row, row  # the name and the time of the day it came
        assert b.run("document.documentElement.scrollWidth <= window.innerWidth") is True


def test_a_turned_phone_is_not_left_with_a_window_nobody_sees(tmp_path):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    sent = (
        SENT
        + """
    linkmap.record(conn, vid, 'search-test', 'POST', ['', 'api', 'v1', 'vehicles', str(vid), 'trip-summary'], {'start_time': '2026-12-29T09:30:00+00:00', 'from': 'Here, there'})
"""
    )
    with running_app(PLUGIN, prepare=sent) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/plugins/connections", 390, 844, 2, settle=1.0)
        b.run("document.getElementById('lm').caOpen('search-test', '', '')")
        b.wait_for("document.getElementById('lm-detail').open && document.querySelectorAll('#lm-rows .lm-rowbtn').length", seconds=10)
        text = b.run("document.getElementById('lm-rows').textContent")
        assert "2026-12-29T09:30:00+00:00" in text and "Here, there" in text, text  # not "09: 30", not "Here · there"
        b.call("Emulation.setDeviceMetricsOverride", width=932, height=430, deviceScaleFactor=2, mobile=True)
        b.wait_for("!document.getElementById('lm-detail').open", seconds=10)
