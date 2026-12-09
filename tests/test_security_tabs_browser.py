"""The page Security in its three tabs (Overview, Security, Diagnosis) in a real browser: the design rules of every page hold on each tab at phone, tablet and
computer widths with every explanation of a fault code opened, nothing sticks out of the page, the steps of the diagnosis never leave one step alone in a row, the
description of a code is as wide as the row that opened it, and the two columns of an opened explanation are equal. Needs a real browser (tools/cdp.py); skipped without
one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

OPEN_ALL = "document.querySelectorAll('details.fc-more').forEach(function (d) { d.open = true; }); 1"

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  var steps = document.querySelector('.dg-steps'), parts = document.querySelector('.rec-more.fc-more[open] .fc-parts'), desc = document.querySelector('.rec-more.fc-more[open] > .fc-desc');
  var cols = function (e) { return getComputedStyle(e).gridTemplateColumns.split(' ').filter(function (c) { return c !== 'none'; }).map(parseFloat); };
  return {
    over: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
    steps: steps ? {n: steps.children.length, cols: cols(steps).length} : null,
    descOff: desc ? Math.max(Math.abs(r(desc).left - r(desc.parentElement.querySelector('summary')).left), Math.abs(r(desc).right - r(desc.parentElement.querySelector('summary')).right)) : null,
    parts: parts ? cols(parts) : null,
    twoUp: parts ? parts.classList.contains('fc-two') : null
  };
})())"""


def _package():
    from test_addons import MANIFEST
    from test_commands import SERVICE

    buttons = [
        {"id": "scan", "label": "Scan", "action": "/priv/scan", "command": "scan"},
        {"id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults"},
    ]
    return {**MANIFEST, "id": "scan-demo", "service": SERVICE, "buttons": buttons}


@pytest.mark.parametrize("width", [320, 390, 768, 1000, 1400])
@pytest.mark.parametrize("tab", ["", "security", "diagnosis"])
def test_every_tab_of_the_security_page_keeps_the_design_rules_and_its_columns(tab, width):
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(_package(), quiet=True) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/security?tab={tab}", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        b.run(OPEN_ALL)
        slips = json.loads(b.run(rules))
        assert not slips, (tab, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert got["over"] == 0, ("nothing sticks out of the page", got)
        if tab != "diagnosis":
            return
        steps = got["steps"]
        assert steps and steps["n"] == 4, ("the start card shows four steps (the plug-in can clear)", got)
        assert steps["cols"] == 1 or steps["n"] % steps["cols"] == 0, ("no step stands alone in a row", got)
        assert got["descOff"] is not None and got["descOff"] <= 1.5, ("the description is as wide as the row that opened it", got)
        if width >= 900:
            assert got["twoUp"] and len(got["parts"]) == 2 and abs(got["parts"][0] - got["parts"][1]) <= 1.5, ("two equal columns", got)
        else:
            assert len(got["parts"]) == 1, ("one column below 900 px", got)
