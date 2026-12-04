"""The first steps on the dashboard of a car that has no data yet - its Home shows a section label, the info tile and a list of four rows instead of tiles.

The explanation above the list is the info tile of the design book (never a bare line of text with a symbol), standing on the grid of the rows under it: its symbol is
centred over their chips and its text begins where their titles begin; it stands ``--sp-block`` above the list and the label ``--sp-label-bottom`` above it. The design
crawl (tools/check_ui.py) has nothing to say about the page - and it does catch the old form: a bare line of text over such a list. Needs a real browser (tools/cdp.py);
skipped without one."""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

MEASURE = """JSON.stringify((function () {
  var start = document.querySelector('.wd-start');
  if (!start) { return {start: false}; }
  var label = start.querySelector(':scope > .vd-group-h'), tile = start.querySelector(':scope > .notice.info'), list = start.querySelector(':scope > .mgroup');
  if (!label || !tile || !list) { return {start: true, label: !!label, tile: !!tile, list: !!list}; }
  var row = list.querySelector('.mi'), icon = tile.querySelector('svg.ico'), chip = row.querySelector('.mi-ic'), title = row.querySelector('.mi-t');
  function textLeft(host) {
    var w = document.createTreeWalker(host, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (!n.textContent.trim()) { continue; }
      var at = n.textContent.search(/\\S/), r = document.createRange();
      r.setStart(n, at); r.setEnd(n, at + 1);
      var q = r.getBoundingClientRect();
      if (q.width > 0) { return q.left; }
    }
    return null;
  }
  var rd = function (x) { return Math.round(x * 10) / 10; }, ib = icon.getBoundingClientRect(), cb = chip.getBoundingClientRect(), tb = tile.getBoundingClientRect(),
      lb = list.getBoundingClientRect(), ab = label.getBoundingClientRect(), ls = getComputedStyle(label),
      px = function (token) { var d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;margin-top:var(' + token + ')'; document.body.appendChild(d); var v = parseFloat(getComputedStyle(d).marginTop); d.remove(); return v; };  /* a token may be a calc(): ask what it is worth */
  return {
    start: true, label: true, tile: true, list: true,
    rows: list.querySelectorAll('.mi').length,
    oldForm: !!start.querySelector(':scope > h2, :scope > p.hint'),
    symbolOff: rd((ib.left + ib.right) / 2 - (cb.left + cb.right) / 2),  /* the symbol is centred over the chips of the rows */
    textOff: rd(textLeft(tile) - textLeft(title)),  /* ... and the text begins where their titles begin */
    tileToList: rd(lb.top - tb.bottom), labelToTile: rd(tb.top - ab.bottom),
    leftOff: rd(tb.left - lb.left), rightOff: rd(tb.right - lb.right),  /* the tile is as wide as the list */
    blockGap: px('--sp-block'), labelGap: px('--sp-label-bottom'),
    labelSize: ls.fontSize, labelCase: ls.textTransform,
  };
})())"""

BARE_LINE = """(function () {  /* the old form: a bare line of text with the info symbol over the list */
  var tile = document.querySelector('.wd-start > .notice.info'), p = document.createElement('p');
  p.className = 'hint';
  p.innerHTML = '<svg class="ico" viewBox="0 0 24 24" width="14" height="14"><path d="__INFO_PATH__"></path></svg> Tiles appear as soon as there is something to show.';
  tile.replaceWith(p);
  return true;
})()"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_the_first_steps_of_a_car_without_data_stand_on_the_grid_of_their_rows(width, lang):
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        got = json.loads(b.run(MEASURE))
        assert got.get("list"), got  # the first steps are there: label, info tile and list
        assert got["rows"] >= 3 and not got["oldForm"], got  # (and not a title with a bare line of text)
        assert abs(got["symbolOff"]) <= 1.5 and abs(got["textOff"]) <= 1.5, ("the info tile is not on the grid of the rows under it", got)
        assert abs(got["tileToList"] - got["blockGap"]) <= 1 and abs(got["labelToTile"] - got["labelGap"]) <= 1, ("distances", got)
        assert abs(got["leftOff"]) <= 1 and abs(got["rightOff"]) <= 1, ("the tile is not as wide as the list", got)
        assert got["labelSize"] == "11px" and got["labelCase"] == "uppercase", ("the label is a section label", got)
        slips = json.loads(b.run(rules))
        assert not slips, (lang, width, slips)  # the design rules of every page


UNDER_TILE = """JSON.stringify((function () {
  var start = document.querySelector('.wd-start');
  if (!start) { return {start: false}; }
  var shown = Array.prototype.filter.call(document.querySelectorAll('.wd-slot'), function (el) { return el.getClientRects().length > 0; }), tile = shown[shown.length - 1],
      label = start.querySelector(':scope > .vd-group-h'),
      d = document.createElement('div');
  d.style.cssText = 'position:absolute;visibility:hidden;margin-top:var(--sp-label-top)';
  document.body.appendChild(d);
  var want = parseFloat(getComputedStyle(d).marginTop);
  d.remove();
  if (!tile || !label) { return {start: true, tiles: shown.length}; }
  return {start: true, tiles: shown.length, gap: Math.round((label.getBoundingClientRect().top - tile.getBoundingClientRect().bottom) * 10) / 10, want: want,
          wide: Math.abs(start.getBoundingClientRect().width - document.getElementById('wgrid').getBoundingClientRect().width) <= 1};
})())"""


@pytest.mark.parametrize("width", [390, 1200])
def test_the_list_that_stays_under_the_tiles_keeps_the_distance_of_a_section_label(width):
    """A step is still open (the passport) while Home already has a tile: the list stands under it, its label the same 28 px under the window above it as every other
    section label - the 12 px row gap of the tile grid is part of that distance, not on top of it - and it is as wide as the grid."""
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        fill_up = {"date": "2026-12-01", "amount": "40", "price_total": "60", "odometer_km": "42000"}
        urllib.request.urlopen(urllib.request.Request(f"{base}{page}/e/fuel", data=urllib.parse.urlencode(fill_up).encode()))
        b.open(f"{base}{page}", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        got = json.loads(b.run(UNDER_TILE))
        assert got.get("start") and got.get("tiles", 0) >= 1 and "gap" in got, got  # a tile and the list under it
        assert abs(got["gap"] - got["want"]) <= 1 and got["wide"], ("the label of the list is not --sp-label-top under the tile", got)
        assert not json.loads(b.run(rules))  # the design rules of every page


def test_the_design_crawl_catches_a_bare_line_of_text_over_a_list_of_rows():
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", 390, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        assert not json.loads(b.run(rules))  # as built: nothing to say
        b.run(BARE_LINE.replace("__INFO_PATH__", ICONS["info"]))
        slips = json.loads(b.run(rules))
        assert any("bare line of text explains a list of rows" in s for s in slips), slips


INLINE_LINE = """(function () {  /* the old look: a symbol in the line, the text of the second line under it */
  var main = document.querySelector('main'), box = document.createElement('div');
  box.style.cssText = 'width:220px; font-size:14px; margin:12px 0;';
  box.innerHTML = '<svg class="ico" viewBox="0 0 24 24" width="14" height="14"><path d="__INFO_PATH__"></path></svg> The tiles appear as soon as there is something to show. A good first step:';
  main.prepend(box);
  return true;
})()"""


def test_the_design_crawl_catches_a_line_of_text_that_runs_under_its_symbol():
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", 390, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        assert not json.loads(b.run(rules))  # as built: no line runs under a symbol on the page
        b.run(INLINE_LINE.replace("__INFO_PATH__", ICONS["info"]))
        slips = json.loads(b.run(rules))
        assert any("runs under the symbol in front of it" in s for s in slips), slips
        b.run(
            (
                "document.querySelector('main > div').remove();"
                "var h = document.createElement('div'); h.style.cssText = 'display:flex; align-items:center; gap:10px; width:220px; font-size:14px; margin:12px 0;';"
                'h.innerHTML = \'<svg class="ico" viewBox="0 0 24 24" width="18" height="18"><path d="__INFO_PATH__"></path></svg><a href="#">A long name of a car that wraps</a> <small>180 entries of it</small>\';'
                "document.querySelector('main').prepend(h);"
            ).replace("__INFO_PATH__", ICONS["info"])
        )  # a heading in a row of its own (flex, the symbol a column of its own): what wraps wraps beside the symbol - no slip
        assert not any("runs under the symbol in front of it" in s for s in json.loads(b.run(rules)))
