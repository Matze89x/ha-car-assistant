"""A Security page of a car with nothing to report: the messages of the car (dates and appointments are not shown on Security) are a calm tile - a ring with a check above the
words - and it stands in a PAIR with the tile of the doors (`.sec-pair`): one under the other on a phone, each as wide as the page; side by side from a tablet on, the pair as
wide as the page, both tiles as tall as the taller one, each a picture above its words, all in the middle and bigger than a tile that stands alone. The design rules of every
page (tools/check_ui.py) hold on it. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); }, mid = function (e) { var b = r(e); return (b.left + b.right) / 2; }, rd = function (x) { return Math.round(x * 10) / 10; };
  var head = r(document.querySelector('.page-head'));
  return {pair: !!document.querySelector('.sec-pair'), calm: document.querySelectorAll('.sh-calm').length, headLeft: Math.round(head.left), headRight: Math.round(head.right),
    tiles: Array.prototype.slice.call(document.querySelectorAll('.sec-pair > .sh')).map(function (t) {
      var b = r(t), pic = t.querySelector('.car-top, .sh-ring'), art = t.querySelector('.sh-art'), title = t.querySelector('.sh-title');
      return {calm: t.classList.contains('sh-calm'), left: Math.round(b.left), right: Math.round(b.right), top: Math.round(b.top), bottom: Math.round(b.bottom),
        pic: Math.round(r(pic).width), picOff: rd(Math.abs(mid(pic) - mid(t))), titleOff: rd(Math.abs(mid(title) - mid(t))), above: r(art).bottom <= r(title).top + 1,
        check: !!t.querySelector('.sh-ring .sh-check'), stage: Math.round(r(art).height)};
    })};
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (768, "de"), (1000, "de"), (1200, "en")])
def test_the_calm_messages_tile_and_the_doors_tile_are_one_pair(width, lang):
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
    with running_app(None, quiet=True) as (base, slug, _pk), Browser() as b:
        data = urllib.parse.urlencode({"language": lang}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=data))
        b.open(f"{base}/v/{slug}/security?tab=security", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        slips = json.loads(b.run(rules))
        assert not slips, (lang, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert got["pair"] and got["calm"] == 1 and len(got["tiles"]) == 2, (
            got
        )  # the doors and the messages of the car: calm (what is due is not on this page)
        doors, calm = got["tiles"]
        assert not doors["calm"] and calm["calm"], ("the doors first, the calm tile after them", got)
        assert calm["check"] and calm["above"], ("the ring with its check stands above the words", calm)
        assert calm["picOff"] <= 1.5 and calm["titleOff"] <= 1.5, ("ring and words are not in the middle of the tile", calm)
        if width < 700:  # a phone: one under the other, each as wide as the page, one window distance (14 px) between them
            for tile in (doors, calm):
                assert abs(tile["left"] - got["headLeft"]) <= 1 and abs(tile["right"] - got["headRight"]) <= 1, (
                    "a tile is as wide as the page",
                    tile,
                )
            assert 13 <= calm["top"] - doors["bottom"] <= 15, ("one window distance between the two tiles", got)
        else:  # a tablet and a wide screen: side by side, the pair as wide as the page, both as tall as the taller one, each a picture above its words
            assert abs(doors["left"] - got["headLeft"]) <= 1 and abs(calm["right"] - got["headRight"]) <= 1, (
                "the pair is as wide as the page",
                got,
            )
            assert abs(doors["top"] - calm["top"]) <= 1 and abs(doors["bottom"] - calm["bottom"]) <= 1, (
                "the two tiles are as tall as one another",
                got,
            )
            assert 13 <= calm["left"] - doors["right"] <= 15, ("one window distance between the two tiles", got)
            assert doors["above"] and doors["picOff"] <= 1.5 and doors["titleOff"] <= 1.5, (
                "the car stands above its words, in the middle",
                doors,
            )
            stage = (
                224 if width < 900 else 256 if width < 1100 else 288
            )  # ONE number sizes the pictures (`--pair-art`) - bigger than a tile that stands alone (96 px car, 96 px ring)
            assert doors["stage"] == calm["stage"] == stage, ("the pictures stand in a stage of one height", got)
            assert abs(doors["pic"] - stage / 1.6) <= 1 and abs(calm["pic"] - stage * 11 / 16) <= 1, (
                "the car and the ring follow the stage",
                got,
            )
