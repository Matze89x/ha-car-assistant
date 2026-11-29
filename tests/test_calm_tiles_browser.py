"""A Security page with nothing to report: the two empty lists (messages of the car, maintenance and appointments) are calm tiles - a ring with a check above the
words - and stand side by side from a tablet on, one under the other on a phone. The design rules of every page (tools/check_ui.py) hold on it. Needs a real browser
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
  return tiles.map(function (t) {
    var r = t.getBoundingClientRect(), ring = t.querySelector('.sh-ring'), title = t.querySelector('.sh-title');
    return {left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width),
      ringOff: Math.round(Math.abs(mid(ring) - mid(t)) * 10) / 10, titleOff: Math.round(Math.abs(mid(title) - mid(t)) * 10) / 10,
      ringAbove: ring.getBoundingClientRect().bottom <= title.getBoundingClientRect().top + 1, check: !!ring.querySelector('.sh-ring-c .ico')};
  });
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_two_calm_tiles_side_by_side_on_a_wide_screen_and_one_under_the_other_on_a_phone(width, lang):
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
        assert len(tiles) == 2, tiles  # the messages of the car and what is due: both calm
        for tile in tiles:
            assert tile["check"] and tile["ringAbove"], ("the ring with its check stands above the words", tile)
            assert tile["ringOff"] <= 1.5 and tile["titleOff"] <= 1.5, ("ring and words are not in the middle of the tile", tile)
        first, second = tiles
        if width >= 640:  # a tablet or a wide screen: side by side, the same height of the page
            assert abs(first["top"] - second["top"]) <= 1 and second["left"] > first["left"], tiles
        else:  # a phone: one under the other, each over the whole width
            assert second["top"] > first["top"] and abs(first["left"] - second["left"]) <= 1, tiles
