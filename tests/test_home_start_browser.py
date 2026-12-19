"""The first steps on the dashboard of a car that has no data yet - its Home shows a section label and a list of rows instead of tiles.

The list stands directly under its label (``--sp-label-bottom``) with no line of explanation in between: the owner took the info line away on 2026-12-04, and how the
list works is written in the user guide. The design crawl (tools/check_ui.py) has nothing to say about the page - and it does catch the old form: a bare line of text
over such a list. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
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
  var label = start.querySelector(':scope > .vd-group-h'), list = start.querySelector(':scope > .mgroup');
  if (!label || !list) { return {start: true, label: !!label, list: !!list}; }
  var rd = function (x) { return Math.round(x * 10) / 10; }, lb = list.getBoundingClientRect(), ab = label.getBoundingClientRect(), ls = getComputedStyle(label),
      px = function (token) { var d = document.createElement('div'); d.style.cssText = 'position:absolute;visibility:hidden;margin-top:var(' + token + ')'; document.body.appendChild(d); var v = parseFloat(getComputedStyle(d).marginTop); d.remove(); return v; };  /* a token may be a calc(): ask what it is worth */
  return {
    start: true, label: true, list: true,
    rows: list.querySelectorAll('.mi').length,
    parts: start.children.length,  /* the label and the list - no line of explanation in between */
    labelToList: rd(lb.top - ab.bottom), labelGap: px('--sp-label-bottom'),
    labelSize: ls.fontSize, labelCase: ls.textTransform,
  };
})())"""

BARE_LINE = """(function () {  /* the old form: a bare line of text with the info symbol over the list */
  var list = document.querySelector('.wd-start > .mgroup'), p = document.createElement('p');
  p.className = 'hint';
  p.innerHTML = '<svg class="ico" viewBox="0 0 24 24" width="14" height="14"><path d="__INFO_PATH__"></path></svg> Tiles appear as soon as there is something to show.';
  list.before(p);
  return true;
})()"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_the_first_steps_of_a_car_without_data_are_a_label_over_a_list_of_rows(width, lang):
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
        assert got.get("list"), got  # the first steps are there: label and list
        assert got["rows"] >= 3 and got["parts"] == 2, got  # a label and the rows - no line of explanation
        assert abs(got["labelToList"] - got["labelGap"]) <= 1, ("the list does not stand --sp-label-bottom under its label", got)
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
        urllib.request.urlopen(urllib.request.Request(f"{base}{page}/fuel", data=urllib.parse.urlencode(fill_up).encode()))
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


ROW_KEYS = """JSON.stringify([].map.call(document.querySelectorAll('.wd-start a.mi[data-start]'), function (a) { return a.getAttribute('data-start'); }))"""

STAY = """(function () {  /* nothing may navigate: these checks look at the page only (the addresses of the rows are tested on their own, with the server) */
  [].forEach.call(document.querySelectorAll('.wd-start a.mi[data-start]'), function (a) { a.setAttribute('href', '#'); a.removeAttribute('target'); });
  return true;
})()"""

AUX = """(function (key, button) {  /* another button than the first: the middle one opens a link in a new tab, the right one only asks for the menu */
  document.querySelector('.wd-start a.mi[data-start=' + key + ']').dispatchEvent(new MouseEvent('auxclick', {bubbles: true, cancelable: true, button: button}));
  return true;
})(%s, %s)"""

TEACH = ("plugin-ai", "guide")  # the two rows that open the manual: they are no steps


def _keys(b):
    return json.loads(b.run(ROW_KEYS))


def _until(b, check, what, seconds=15):
    """Waits until ``check()`` holds. The page may be in the middle of a navigation: a script that cannot run yet counts as "not yet"."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            if check():
                return
        except RuntimeError:
            pass
        time.sleep(0.2)
    raise AssertionError(f"timed out: {what}")


def test_a_click_takes_a_row_off_the_page_at_once_and_the_list_goes_with_its_last_step():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", 390, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        keys = _keys(b)
        steps = [k for k in keys if k not in TEACH]
        assert len(steps) >= 3 and tuple(keys[-2:]) == TEACH, keys
        b.run(STAY)
        click(b, ".wd-start a.mi[data-start=guide]")  # a row that teaches: gone at its click, the steps and the other row stay
        _until(b, lambda: _keys(b) == [*steps, "plugin-ai"], "the row of the guide left the list")
        for i, key in enumerate(steps):
            time.sleep(0.4)  # the page has just lost a row: let it come to rest before the next one is aimed at (a slow machine missed it)
            click(b, f".wd-start a.mi[data-start={key}]")
            left = steps[i + 1 :]
            if left:
                _until(b, lambda left=left: _keys(b) == [*left, "plugin-ai"], f"{key} left the list")
            else:  # the last step: the list goes with it, the row of the manual that nobody opened included
                _until(b, lambda: b.run("!document.querySelector('.wd-start')"), "the list went with its last step")
        assert b.run("document.querySelectorAll('.wd-start a.mi').length") == 0

        def read_again():  # the server was told with every click, the way it is when the page is left at once - on a busy machine it may still be at the last ones
            b.open(f"{base}{page}", 390, 900, 1, settle=0.8)
            return b.run("!document.querySelector('.wd-start')") is True

        _until(b, read_again, "read again, nothing of the list is there - none of the steps is done, all were opened", seconds=30)


def test_a_middle_click_takes_a_row_off_the_page_too_and_a_click_of_the_right_button_does_not():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", 390, 900, 1, settle=0.8)
        keys = _keys(b)
        b.run(STAY)
        assert b.run(AUX % (json.dumps(keys[0]), 2)) is True  # the right button
        time.sleep(0.4)
        assert _keys(b) == keys  # nothing left
        assert b.run(AUX % (json.dumps(keys[0]), 1)) is True  # the middle button
        _until(b, lambda: _keys(b) == keys[1:], "the row left with a middle click")


def test_a_real_click_leads_to_the_page_of_the_row_and_the_row_is_not_there_when_the_person_comes_back():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        page = pagecheck.add_bare_car(base)
        b.open(f"{base}{page}", 1200, 900, 1, settle=0.8)
        keys = _keys(b)
        assert "passport" in keys
        click(b, ".wd-start a.mi[data-start=passport]")  # nothing is changed in the page: the link is followed, as it is
        _until(b, lambda: b.run("location.pathname") == f"{page}/vehicle", "the page of the vehicle passport opened")
        b.run("history.back()")
        _until(b, lambda: b.run("location.pathname") == page and "passport" not in _keys(b), "the row is still on the page that came back")
        b.open(f"{base}{page}", 1200, 900, 1, settle=0.8)  # and the server agrees: read again, the row is not there, the others are
        assert _keys(b) == [k for k in keys if k != "passport"]
