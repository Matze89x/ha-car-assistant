"""The tile on top of the Security page (the car from above and what is open): a picture and its words are ONE pair - in the middle of the tile on a tablet and a wide
screen, side by side on a phone - and what is open and the state of the central locking stand in ONE row of chips UNDER the words (not far to the right in an empty
half of the tile). The tile is as tall as the taller of picture and words, nothing sticks out, no label of a chip wraps (down to a small phone), and the design rules
of every page (tools/check_ui.py) hold. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); }, t = document.querySelector('.sh'), cs = getComputedStyle(t);
  var art = t.querySelector('.sh-art'), main = t.querySelector('.sh-main'), sub = main.querySelector('.sh-sub'), chips = [].slice.call(t.querySelectorAll('.sh-chip'));
  var tb = r(t), padL = parseFloat(cs.paddingLeft) + 1, padR = parseFloat(cs.paddingRight) + 1, padV = parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom) + 2;
  var lines = function (c) { var range = document.createRange(); range.selectNodeContents(c.querySelector('span')); return range.getClientRects().length; };
  var tops = chips.map(function (c) { return Math.round(r(c).top); });
  return {
    width: Math.round(tb.width), height: Math.round(tb.height), hasBody: !!t.querySelector('.sh-body') || t.classList.contains('has-body'),
    freeLeft: Math.round((r(art).left - (tb.left + padL)) * 10) / 10, freeRight: Math.round(((tb.right - padR) - r(main).right) * 10) / 10,
    chips: chips.length, chipsInMain: chips.every(function (c) { return main.contains(c); }), oneRow: Math.max.apply(null, tops) - Math.min.apply(null, tops) <= 2,
    wrapped: chips.filter(function (c) { return lines(c) > 1; }).length, belowWords: chips.every(function (c) { return r(c).top >= r(sub).bottom - 1; }),
    extra: Math.round((tb.height - padV - Math.max(r(art).height, r(main).height)) * 10) / 10, over: document.documentElement.scrollWidth - innerWidth,
    artH: Math.round(r(art).height), mainH: Math.round(r(main).height),
  };
})())"""


@pytest.mark.parametrize(
    ("width", "lang"),
    [(320, "de"), (360, "de"), (375, "en"), (600, "en"), (768, "de"), (914, "en"), (1100, "de"), (1400, "en")],
)
def test_the_car_and_its_words_are_one_pair_and_the_chips_stand_in_one_row_under_the_words(width, lang):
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
    with running_app(None, phev=True) as (base, _slug, _pk), Browser() as b:
        data = urllib.parse.urlencode({"language": lang}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=data))
        b.open(f"{base}/v/demo-hybrid/security?tab=security", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        slips = json.loads(b.run(rules))
        assert not slips, (lang, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert not got["hasBody"], ("no list beside the pair: the tile is a picture and its words", got)
        assert got["chips"] >= 3 and got["chipsInMain"], ("what is open and the locking are chips under the words", got)
        assert got["belowWords"], ("the chips stand under the words", got)
        assert got["over"] <= 0, ("nothing sticks out of the page", got)
        assert abs(got["extra"]) <= 1.5, ("the tile is as tall as the taller of picture and words - no row of its own below them", got)
        if width >= 360:
            assert got["wrapped"] == 0, ("the label of a chip wraps", got)
        assert abs(got["freeLeft"] - got["freeRight"]) <= 2, (
            "the pair is not in the middle of the tile",
            got,
        )  # (on a phone it fills the width: both are 0)
        if width >= 700:  # a tablet and a wide screen: air beside the pair, the chips in ONE row
            assert got["oneRow"], ("the chips do not stand in one row", got)
            assert got["freeLeft"] >= 20, ("no air beside the pair", got)
        if width < 400:  # a phone: the picture at the left, the words and the chips beside it, using the whole width of the tile
            assert got["freeLeft"] <= 2 and got["freeRight"] <= 2, ("on a phone the pair uses the whole width of the tile", got)
