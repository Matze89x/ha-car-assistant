"""The browser of the tests gives a page the width it asked for. A phone has no scrollbar that takes room from the page; the Chrome of the CI (Linux) showed one of
15 px although ``--hide-scrollbars`` was given, so every layout was measured 15 px narrower there than on a Mac (a 375 px phone as 360) and the same test failed
only in the CI. ``tools/cdp.py`` hides the scrollbars for real. Needs a real browser (tools/cdp.py); skipped without one."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

LONG_PAGE = "data:text/html,<!doctype html><body style='margin:0'><div style='height:4000px'></div>"


@pytest.mark.parametrize("width", [320, 375, 1200])
def test_a_long_page_has_the_full_width_it_was_opened_with(width):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with Browser() as b:
        b.open(LONG_PAGE, width, 600, 1, settle=0.2)
        assert b.run("document.documentElement.scrollHeight") > 600  # (the page needs a scrollbar: this is the case that lost 15 px)
        assert b.run("document.documentElement.clientWidth") == width
