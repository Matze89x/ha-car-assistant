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
        if page == "/setup/functions" or page.endswith("/setup"):
            # the extras of the official source (at least Home Assistant, Coding, the additive) at the very bottom: two side by side from a tablet on, one under the other on a phone
            assert len(got["extras"]) >= 3, got["extras"]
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
        post(base, "/vehicles", name="Guide Car", fuel_type="petrol", fuel2_type="")  # the first car, as the page of the first car sends it
        for page in AFTER_THE_CAR:
            measure(b, base, page)
        post(
            base, "/vehicles", name="Second Car", fuel_type="petrol", fuel2_type=""
        )  # a further car goes through the same step (no Back, no Skip)
        measure(b, base, "/v/second-car/setup")
        bar = json.loads(b.run(MEASURE))["bars"][0]
        assert bar["back"] and abs(bar["left"]) <= 1.5, "the step of a further car has its Cancel flush left (next to the way on)"
    assert len(set(seen)) >= 4, (
        seen
    )  # (the access step may lead on to the next one when somebody can sign in already: enough other steps are measured)


ACCESS = """JSON.stringify((function () {
  var rows = [].slice.call(document.querySelectorAll('.fn-list.one > label.fn-row'));
  return rows.map(function (r) {
    var rb = r.getBoundingClientRect(), t = r.querySelector('.fn-t'), radio = r.querySelector('.radio'), chip = r.querySelector('.mi-ic');
    var tb = t.getBoundingClientRect(), qb = radio.getBoundingClientRect(), cb = chip.getBoundingClientRect();
    return {
      cut: Math.max(t.scrollWidth - t.clientWidth, 0),  /* the title is never cut off: it wraps */
      between: tb.left >= cb.right - 0.5 && tb.right <= qb.left + 0.5,  /* chip, title, radio: one after the other */
      radioRight: Math.round((rb.right - qb.right) * 10) / 10,
      radioMid: Math.round(Math.abs((qb.top + qb.bottom) / 2 - (rb.top + rb.bottom) / 2) * 10) / 10,
      checked: r.querySelector('input').checked,
      bg: getComputedStyle(r).backgroundColor,
    };
  });
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_the_access_step_is_two_rows_like_the_function_list_with_a_radio_at_the_right(width, lang):
    """Step 5 (who may open Car Assistant?) was two stacked boxes whose title was cut off on a phone. It is built like the function list of step 4 now: a chip, the
    title with its small line, a round radio at the right; the chosen row is tinted."""
    import urllib.parse
    import urllib.request

    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, guide="empty") as (base, _slug, _pk), Browser() as b:
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=urllib.parse.urlencode({"language": lang}).encode()))
        urllib.request.urlopen(
            urllib.request.Request(
                f"{base}/vehicles", data=urllib.parse.urlencode({"name": "Access Car", "fuel_type": "petrol", "fuel2_type": ""}).encode()
            )
        )
        b.open(f"{base}/setup/access", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        rows = json.loads(b.run(ACCESS))
        assert len(rows) == 2, rows
        for row in rows:
            assert row["cut"] <= 1 and row["between"], ("the title of a row is cut off or runs into its radio", row)
            assert 8 <= row["radioRight"] <= 24, ("the radio is not at the right edge of its row", row)
            assert row["radioMid"] <= 3, ("the radio is not in the middle of its row", row)
        assert [r["checked"] for r in rows] == [True, False]
        assert rows[0]["bg"] != rows[1]["bg"], ("the chosen row is not tinted", rows)


GRID = """JSON.stringify((function () {
  function textLeft(el) {
    var w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim()) { continue; }
      var at = n.textContent.search(/\\S/), r = document.createRange();
      r.setStart(n, at); r.setEnd(n, at + 1);
      return r.getBoundingClientRect().left;
    }
    return null;
  }
  return [].slice.call(document.querySelectorAll('main .notice')).map(function (n) {
    var next = n.nextElementSibling, list = next && next.matches('.fn-list') ? next : document.querySelector('main .fn-list'), row = list.querySelector('.fn-row');
    var ic = n.querySelector('svg').getBoundingClientRect(), chip = row.querySelector('.mi-ic').getBoundingClientRect();
    return {
      where: n.closest('.notice-slot') ? 'introduction' : 'extras',
      symbolOff: Math.round(((ic.left + ic.right) / 2 - (chip.left + chip.right) / 2) * 10) / 10,
      textOff: Math.round((textLeft(n.querySelector('span:last-child')) - textLeft(row.querySelector('.fn-t'))) * 10) / 10,
    };
  });
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_an_explanation_above_the_list_stands_on_the_grid_of_its_rows(width, lang):
    """The owner: the text of the info tile sat a few pixels left of the titles of the rows under it, and the explanation of the extras was a bare line. Both are
    the SAME info tile now and stand on the grid of the rows (design book, "Explanation above a list"): the symbol centred over the chips, the text beginning where
    the titles begin - on step 4 (introduction AND extras) and on step 5."""
    import urllib.parse
    import urllib.request

    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, guide="empty") as (base, _slug, _pk), Browser() as b:
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=urllib.parse.urlencode({"language": lang}).encode()))
        urllib.request.urlopen(
            urllib.request.Request(
                f"{base}/vehicles", data=urllib.parse.urlencode({"name": "Grid Car", "fuel_type": "petrol", "fuel2_type": ""}).encode()
            )
        )
        for page, wanted in (("/setup/functions", {"introduction", "extras"}), ("/setup/access", {"introduction"})):
            b.open(f"{base}{page}", width, 900, 1, settle=0.8)
            b.run(pagecheck.FONTS_READY)
            tiles = json.loads(b.run(GRID))
            assert {tile["where"] for tile in tiles} >= wanted, (page, "an explanation is not the info tile", tiles)
            for tile in tiles:
                assert abs(tile["symbolOff"]) <= 1.5 and abs(tile["textOff"]) <= 1.5, (page, width, "not on the grid of the rows", tile)
