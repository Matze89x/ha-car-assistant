"""The pages of the first-start guide keep the design book: the main button of the step bar sits at the bottom RIGHT (the back button at the left), and nothing
reaches out of the screen - on a phone (320 / 390 px) as well as wide. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PAGES = (  # the steps in their order; the connect and the access step stand aside (to the next step) when there is nothing to offer / somebody can sign in already
    "/setup/language",
    "/setup/welcome",
    "/vehicles/new",
    "/setup/functions",
    "/setup/connect",
    "/setup/access",
    "/setup/done",
)
MEASURE = """JSON.stringify((function () {
  var de = document.documentElement, bars = [].slice.call(document.querySelectorAll('.step-nav')).filter(function (b) { return b.getBoundingClientRect().height > 0; });
  return {
    path: location.pathname,
    overflow: de.scrollWidth - de.clientWidth,
    bars: bars.map(function (bar) {
      var br = bar.getBoundingClientRect(), main = bar.querySelector(':scope > .primary'), first = bar.firstElementChild.getBoundingClientRect();
      var mr = main ? main.getBoundingClientRect() : null;
      return {main: !!main, back: bar.firstElementChild !== main, right: mr ? Math.round((br.right - mr.right) * 10) / 10 : null, left: Math.round((first.left - br.left) * 10) / 10, tall: mr ? mr.height : 0, inside: mr ? mr.right <= de.clientWidth + 1 && mr.left >= -1 : false};
    }),
  };
})())"""


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_main_button_of_every_guide_step_sits_bottom_right_and_nothing_runs_out_of_the_screen(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    seen = []
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        for page in PAGES:
            b.open(f"{base}{page}", width, 900, 1, settle=0.8)
            got = json.loads(b.run(MEASURE))
            assert got["overflow"] <= 1, (page, "reaches out of the screen by", got["overflow"], "px")
            for bar in got["bars"]:
                assert bar["main"], (page, "the step bar has no main button")
                assert bar["right"] is not None and abs(bar["right"]) <= 1.5, (
                    page,
                    "the main button is not flush with the right edge",
                    bar,
                )
                assert bar["inside"] and bar["tall"] >= 30, (page, "the main button is cut off or too small to tap", bar)
                assert not bar["back"] or abs(bar["left"]) <= 1.5, (
                    page,
                    "the back button is not at the left edge",
                    bar,
                )  # (a step without a back button has only the main one)
                seen.append(got["path"])
    assert len(set(seen)) >= 4, seen  # (the connect and the access step may lead on to the next one: enough other steps are measured)
