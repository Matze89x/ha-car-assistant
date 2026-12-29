"""The list widgets of Home (the messages of the car, Everything due): their columns follow the width of the TILE, not that of the screen. A widget the person made
one column of the grid (size S) stays ONE column on a wide screen - two columns of 85 px broke every word into single letters (found by the owner in a screenshot).
A wide tile (size M) shows two. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

LISTS = """JSON.stringify([].slice.call(document.querySelectorAll('.wd-slot')).filter(function (s) { return s.querySelector('.wd-list .wd-li'); }).map(function (slot) {
  slot.classList.remove('off');  /* the list of everything due is off on a new dashboard: here it is on, as the person can make it */
  var list = slot.querySelector('.wd-list'), cols = function () { return getComputedStyle(list).gridTemplateColumns.split(' ').filter(Boolean).length; };
  var wide = {w: Math.round(slot.getBoundingClientRect().width), cols: cols(), gap: parseFloat(getComputedStyle(list).columnGap) || 0, items: list.querySelectorAll('.wd-li').length};
  var was = slot.className;
  slot.classList.remove('m'); slot.classList.add('s');  /* the person made the widget ONE column of the grid */
  var narrow = {w: Math.round(slot.getBoundingClientRect().width), cols: cols(), text: Math.round(list.querySelector('.wd-li-t').getBoundingClientRect().width)};
  slot.className = was;
  return {wide: wide, narrow: narrow};
}))"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        yield b, base


@pytest.mark.parametrize("width", [900, 1000, 1280])
def test_a_list_widget_of_one_grid_column_keeps_one_column_on_a_wide_screen(app, width):
    b, base = app
    b.open(f"{base}/v/demo-diesel", width, 1100, 1, settle=1.0)
    got = json.loads(b.run(LISTS))
    assert len(got) >= 2, ("the messages and the due jobs are list widgets of this car", got)
    for item in got:
        assert item["narrow"]["cols"] == 1 and item["narrow"]["text"] >= 60, (
            "a one-column widget must not split its list in two",
            width,
            item,
        )
        if item["wide"]["w"] >= 420 and item["wide"]["items"] >= 2:
            assert item["wide"]["cols"] == 2, ("a wide tile shows its list in two columns", width, item)
            assert item["wide"]["gap"] >= 16, ("the chip of the left column must not touch the text of the right one", width, item)


ROWS = """[].slice.call(document.querySelectorAll('.wd-slot')).forEach(function (slot) {
  if (slot.querySelector('.wd-list .wd-li')) { slot.classList.remove('off', 'm'); slot.classList.add('s'); }  /* the person switched the widget on and made it ONE column of the grid (the half tile of a phone) */
  if (slot.hasAttribute('data-opt-detail')) { slot.setAttribute('data-opt-detail', 'detailed'); }  /* ... and chose the detailed level: every row is there to look at */
});
JSON.stringify([].slice.call(document.querySelectorAll('.wd-slot .wd-list .wd-li')).filter(function (row) { return row.offsetParent !== null; }).map(function (row) {
  var t = row.querySelector('.wd-li-t'), b = row.querySelector('.badge'), strong = t.querySelector('strong');
  return {text: strong.textContent.trim().slice(0, 40), width: Math.round(t.getBoundingClientRect().width), tile: Math.round(row.closest('.wd-slot').getBoundingClientRect().width),
    beside: !!b && b.getBoundingClientRect().top < t.getBoundingClientRect().bottom - 2, cut: strong.scrollWidth > strong.clientWidth + 1};
}))"""


def _say(base, language):
    import urllib.parse
    import urllib.request

    request = urllib.request.Request(
        f"{base}/settings/language", data=urllib.parse.urlencode({"language": language}).encode(), method="POST"
    )
    urllib.request.urlopen(request, timeout=20).read()  # (the demo installation has no sign-in)


@pytest.mark.parametrize("language", ["en", "de"])
@pytest.mark.parametrize("width", [360, 390, 430, 475, 768, 1280])
def test_a_row_of_a_list_widget_is_never_squeezed_by_its_chip(app, width, language):
    """Found by the owner in a screenshot (iPhone, German): "Sporadisch" - the chip of a message - took all but 56 px of a half tile, so the text beside it broke in
    the middle of its words ("batte-ry volta-ge low"). The text keeps a width it can be read in; a chip that does not fit beside it moves under it."""
    b, base = app
    _say(base, language)
    try:
        b.open(f"{base}/v/demo-diesel", width, 1200, 1, settle=1.0)
        rows = json.loads(b.run(ROWS))
        assert len(rows) >= 3, ("the messages and the due jobs of this car are lists", rows)
        for row in rows:
            assert row["width"] >= min(100, row["tile"] - 40), ("a row squeezed beside its chip", width, language, row)
            assert not row["cut"], ("a title that runs out of its row", width, language, row)
            if row["beside"]:
                assert row["width"] >= 100, ("the chip stays beside the text only while the text keeps its room", width, language, row)
    finally:
        _say(base, "en")
