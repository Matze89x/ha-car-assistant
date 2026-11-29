"""The back arrow in the header of a page sits in the vertical middle of the header - exactly where the buttons at the right sit (the design rule for EVERY page:
one centre line, the arrow never higher than the buttons). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PAGES = (
    "e/tires",
    "e/tasks",
    "e/mods",
    "e/parts",
    "e/trips",
    "e/service",
    "report",
    "docs",
    "manual",
    "stations",
    "plugins",
    "integrations",
    "widgets",
    "media",
    "edit",
)
MEASURE = """JSON.stringify((function () {
  var head = [].slice.call(document.querySelectorAll('.page-head')).filter(function (h) { return !h.closest('.more-pane') && h.getBoundingClientRect().height > 0; })[0];
  var back = head && head.querySelector(':scope > .back-btn');
  if (!back || getComputedStyle(back).display === 'none') { return {back: false}; }
  var mid = function (el) { var r = el.getBoundingClientRect(); return (r.top + r.bottom) / 2; };
  var act = head.querySelector(':scope > .actions > *'), h = head.getBoundingClientRect();
  return {back: true, middle: Math.abs(mid(back) - (h.top + h.bottom) / 2), actions: act ? Math.abs(mid(back) - mid(act)) : 0};
})())"""


@pytest.mark.parametrize("width", [390, 768])
def test_the_back_arrow_sits_in_the_middle_of_the_header_like_the_buttons_at_the_right(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    checked = []
    with running_app(None) as (base, slug, _pk), Browser() as b:
        for page in PAGES:
            b.open(f"{base}/v/{slug}/{page}", width, 900, 1, settle=0.8)
            got = json.loads(b.run(MEASURE))
            if not got["back"]:
                continue
            checked.append(page)
            assert got["middle"] <= 1.5 and got["actions"] <= 1.5, (page, got)
    assert len(checked) >= 3, checked  # (pages that are in the bar have no arrow: enough others have one)
