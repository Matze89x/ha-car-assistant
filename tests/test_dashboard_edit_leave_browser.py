"""Editing the dashboard ends when the page is left: after going to another page and back by the app's own page changes, nothing still looks like the editor, and
*Customise dashboard* and *Done* work again. Skipped without a Chrome / Chromium."""

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

EDITING = "[document.body.classList.contains('page-editing'), document.getElementById('wgrid').classList.contains('editing')]"


def test_leaving_the_page_ends_the_editing():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        b.open(f"{base}/v/demo-diesel", 390, 800, 1, settle=1.0)
        b.run("window.__same_page = 1; document.getElementById('wd-toggle').click(); 1")
        assert b.run(EDITING) == [True, True]
        b.run("document.querySelector('#tabbar .tab[href$=\"/trips\"]').click(); 1")
        b.wait_for("!document.getElementById('wgrid')", seconds=15)
        assert b.run("document.body.classList.contains('page-editing')") is False
        b.run("document.querySelector('#tabbar .tab[href$=\"/v/demo-diesel\"]').click(); 1")
        b.wait_for("document.getElementById('wgrid')", seconds=15)
        time.sleep(1.0)  # the page's scripts run again after the swap
        assert b.run("window.__same_page") == 1, "the app changed the page itself, without a reload"
        assert b.run(EDITING) == [False, False]
        b.run("document.getElementById('wd-toggle').click(); 1")
        assert b.run(EDITING) == [True, True]
        b.run("document.getElementById('wd-done-top').click(); 1")
        assert b.run(EDITING) == [False, False]
