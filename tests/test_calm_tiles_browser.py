"""A Security page with nothing to report: the one list it has (the messages of the car - dates and appointments are not shown on Security) is a calm tile - a ring with
a check above the words - over the whole width of the page, like every window. The design rules of every page (tools/check_ui.py) hold on it. Needs a real browser
(tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

MEASURE = """JSON.stringify((function () {
  var tiles = Array.prototype.slice.call(document.querySelectorAll('.sh-calm')), mid = function (e) { var r = e.getBoundingClientRect(); return (r.left + r.right) / 2; };
  var head = document.querySelector('.page-head').getBoundingClientRect();
  return tiles.map(function (t) {
    var r = t.getBoundingClientRect(), ring = t.querySelector('.sh-ring'), title = t.querySelector('.sh-title');
    return {left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width), headLeft: Math.round(head.left), headRight: Math.round(head.right), right: Math.round(r.right),
      ringOff: Math.round(Math.abs(mid(ring) - mid(t)) * 10) / 10, titleOff: Math.round(Math.abs(mid(title) - mid(t)) * 10) / 10,
      ringAbove: ring.getBoundingClientRect().bottom <= title.getBoundingClientRect().top + 1, check: !!ring.querySelector('.sh-ring-c .ico')};
  });
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_the_one_calm_tile_stands_over_the_whole_width_of_the_page(width, lang):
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
        b.open(f"{base}/v/{slug}/security", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        slips = json.loads(b.run(rules))
        assert not slips, (lang, width, slips)  # the design rules of every page
        tiles = json.loads(b.run(MEASURE))
        assert len(tiles) == 1, tiles  # the messages of the car: calm (what is due is not on this page)
        tile = tiles[0]
        assert tile["check"] and tile["ringAbove"], ("the ring with its check stands above the words", tile)
        assert tile["ringOff"] <= 1.5 and tile["titleOff"] <= 1.5, ("ring and words are not in the middle of the tile", tile)
        assert abs(tile["left"] - tile["headLeft"]) <= 1 and abs(tile["right"] - tile["headRight"]) <= 1, (
            "the tile is as wide as the page",
            tile,
        )
