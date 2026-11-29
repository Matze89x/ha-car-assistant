"""The pages of the first-start guide keep the design book: the main button of the step bar sits at the bottom RIGHT (the back button at the left), nothing
reaches out of the screen - on a phone (320 / 390 px, in German with its long words) as well as wide - and every rule of the design crawl (tools/check_ui.py:
buttons on one line, tap size, explanations at the top, spacing) holds on them, too. The guide is not in the crawl of the other pages: it only exists on a REALLY
fresh installation (no car, no account) - the page of the first car is another page than "Add vehicle" once a car exists. Needs a real browser (tools/cdp.py);
skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

BEFORE_THE_CAR = (  # the steps up to the first car (nothing exists yet: the page of the first car is the guide's own)
    "/setup/language",
    "/setup/welcome",
    "/vehicles/new",
)
AFTER_THE_CAR = (  # the first car was made: the rest of the guide, and "Add vehicle" as it is for a second car
    "/setup/functions",
    "/setup/access",
    "/setup/done",
    "/vehicles/new",
)
MEASURE = """JSON.stringify((function () {
  var de = document.documentElement, bars = [].slice.call(document.querySelectorAll('.step-nav')).filter(function (b) { return b.getBoundingClientRect().height > 0; });
  return {
    path: location.pathname,
    extras: [].slice.call(document.querySelectorAll('.fn-list.cols > .fn-row')).map(function (r) { var b = r.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top)]; }),
    overflow: de.scrollWidth - de.clientWidth,
    bars: bars.map(function (bar) {
      var br = bar.getBoundingClientRect(), main = bar.querySelector(':scope > .primary'), first = bar.firstElementChild.getBoundingClientRect();
      var mr = main ? main.getBoundingClientRect() : null;
      return {main: !!main, back: bar.firstElementChild !== main, right: mr ? Math.round((br.right - mr.right) * 10) / 10 : null, left: Math.round((first.left - br.left) * 10) / 10, tall: mr ? mr.height : 0, inside: mr ? mr.right <= de.clientWidth + 1 && mr.left >= -1 : false};
    }),
  };
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_the_main_button_of_every_guide_step_sits_bottom_right_and_nothing_runs_out_of_the_screen(width, lang):
    import urllib.parse
    import urllib.request

    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    seen = []

    def post(base, path, **fields):
        urllib.request.urlopen(urllib.request.Request(f"{base}{path}", data=urllib.parse.urlencode(fields).encode()))

    def measure(b, base, page):
        b.open(f"{base}{page}", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)  # (a machine that is slower than this one measures with the stand-in font otherwise)
        slips = json.loads(b.run(rules))
        assert not slips, (page, lang, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert got["overflow"] <= 1, (page, "reaches out of the screen by", got["overflow"], "px")
        if (
            page == "/setup/functions"
        ):  # the three extras (Home Assistant, Coding, the additive) at the very bottom: two side by side from a tablet on, one under the other on a phone
            assert len(got["extras"]) == 3, got["extras"]
            (left_a, top_a), (left_b, top_b) = got["extras"][:2]
            assert (abs(top_a - top_b) <= 1 and left_b > left_a) == (width >= 640), (width, got["extras"])
        for bar in got["bars"]:
            assert bar["main"], (page, "the step bar has no main button")
            assert bar["right"] is not None and abs(bar["right"]) <= 1.5, (page, "the main button is not flush with the right edge", bar)
            assert bar["inside"] and bar["tall"] >= 30, (page, "the main button is cut off or too small to tap", bar)
            assert not bar["back"] or abs(bar["left"]) <= 1.5, (
                page,
                "the back button is not at the left edge",
                bar,
            )  # (a step without a back button has only the main one)
            seen.append(got["path"])

    with running_app(None, guide="empty") as (base, _slug, _pk), Browser() as b:
        post(base, "/setup/language", language=lang)  # the language of the guide (step 1 does the same)
        for page in BEFORE_THE_CAR:
            measure(b, base, page)
        b.open(f"{base}/vehicles/new", width, 900, 1, settle=0.8)
        assert b.run(
            "!!document.querySelector('.steps') && !document.querySelector('details.fgroup')"
        )  # the guide's page: step dots, the basics only
        post(base, "/vehicles", name="Guide Car", fuel_type="petrol")  # the first car, as the page of the first car sends it
        for page in AFTER_THE_CAR:
            measure(b, base, page)
    assert len(set(seen)) >= 4, (
        seen
    )  # (the access step may lead on to the next one when somebody can sign in already: enough other steps are measured)
