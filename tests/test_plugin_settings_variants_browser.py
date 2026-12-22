"""Every way the settings page of a plugin can be laid out (``tools/design_variants.py``: tabs, one and two columns, every kind of field, runs of switches, menus of
switches, sections, folds, a list, the catalogue of rows with its own rows, very long words) goes through the rules of the design (``tools/check_ui.py``) at the width
of a phone and wide - and through the rules for the lines of such a page (docs/design.md, 4c): ONE line between two rows, drawn ONCE (two lines on one pixel add up
to a darker one), one at the beginning and one at the end of a run; in ONE column a line runs through the whole window, in TWO columns every column has lines of
its own with one clean gap in the middle and none reaches the edge of the window. The strip of the sort handle keeps its contour when the mouse is over it.
Needs a real browser (tools/cdp.py); skipped without one."""

import itertools
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

WIDTHS = (320, 390, 768, 1280)

# the rows of the run of switches in the shown tab: where they stand and which of their borders draw a line (and in which colour)
ROWS = """JSON.stringify((function () {
  var card = document.querySelector('.card.addon-set').getBoundingClientRect();
  var rows = Array.prototype.map.call(document.querySelectorAll('.set-panel:not([hidden]) > .set-swgrid > .addon-field:not([hidden]) > label.nm-row.sw-row'), function (r) {
    var b = r.getBoundingClientRect(), s = getComputedStyle(r);
    return {left: b.left, right: b.right, top: b.top, bottom: b.bottom, bt: parseFloat(s.borderTopWidth), bb: parseFloat(s.borderBottomWidth), ct: s.borderTopColor, cb: s.borderBottomColor};
  });
  return {card: {left: card.left, right: card.right}, rows: rows};
})())"""


def _open(b, base, slug, pk, tab, width):
    import pagecheck

    b.open(f"{base}/v/{slug}/plugins/{pk}/settings", width, 900, 1, settle=0.8)
    b.run(pagecheck.FONTS_READY)  # (a machine that is slower than this one measures with the stand-in font otherwise)
    b.run("(function(){var t=document.querySelector('[data-tab=\"" + tab + "\"]'); if(t){t.click();}})()")


def _lines_once(column, top=0):
    """The rows of ONE column at the top of a window, top to bottom: ONE line between two of them (the bottom of the one OR the top of the next - never
    both, they would lie on one pixel and show darker), NONE above the first row (lines stand between things, never at the edges), one below the last row
    (the buttons follow), and every line in the same colour."""
    assert column, "no rows"
    assert column[0]["bt"] == top, ("no line at the top edge of a window, one under what stands above the run", column[0])
    assert column[-1]["bb"] == 1, ("a run ends with a line", column[-1])
    for above, below in itertools.pairwise(column):
        assert abs(below["top"] - above["bottom"]) <= 0.01, ("two rows are parted by a gap (two lines, or a strip of air)", above, below)
        assert above["bb"] + below["bt"] == 1, ("between two rows there is not exactly ONE line", above, below)
    colours = {r["ct"] for r in column if r["bt"]} | {r["cb"] for r in column if r["bb"]}
    assert len(colours) == 1, ("the lines of a run have different colours", colours)


def _manifest():
    import design_variants

    return design_variants.manifest()


@pytest.fixture(scope="module")
def app():
    from cdp import find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(_manifest()) as started:
        yield started


@pytest.fixture
def browser():
    from cdp import Browser

    with Browser() as b:
        yield b


def test_every_tab_of_the_design_variants_keeps_the_rules_of_the_design(app, browser):
    import check_ui

    from carassistant.icons import ICONS

    base, slug, pk = app
    manifest = _manifest()
    tabs = [f["id"] for f in manifest["settings"] if f["type"] == "tab"]
    assert len(tabs) == 7, tabs
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    for width in WIDTHS:
        for tab in tabs:
            _open(browser, base, slug, pk, tab, width)
            shown = browser.run(
                "[...document.querySelectorAll('[data-tab-panel]')].filter(e => !e.hidden).map(e => e.dataset.tabPanel).join()"
            )
            assert shown == tab, (tab, width, "the tab did not open", shown)
            slips = json.loads(browser.run(rules))
            assert not slips, (tab, width, slips)
            assert browser.run("document.documentElement.scrollWidth <= window.innerWidth + 1"), (tab, width, "the page scrolls sideways")


@pytest.mark.parametrize("width", [320, 390, 768, 1280])
def test_a_run_of_switches_in_one_column_has_one_line_between_rows_and_reaches_both_edges(app, browser, width):
    base, slug, pk = app
    _open(browser, base, slug, pk, "switches", width)
    got = json.loads(browser.run(ROWS))
    rows, card = got["rows"], got["card"]
    assert len(rows) == 6, rows  # (five switches and the one that shows while the first is on)
    _lines_once(rows)
    assert all(abs(r["left"] - card["left"]) <= 2 and abs(card["right"] - r["right"]) <= 2 for r in rows), (
        "the lines of one column run through the whole window",
        rows,
        card,
    )


def test_a_switch_that_is_hidden_leaves_no_second_line_and_the_run_still_ends_with_one(app, browser):
    base, slug, pk = app
    _open(browser, base, slug, pk, "switches", 390)
    browser.run("document.querySelector('input[name=\"s1\"]').click()")  # (the first switch off: the sixth one hides)
    browser.run("new Promise(r => setTimeout(r, 200))")
    rows = json.loads(browser.run(ROWS))["rows"]
    assert len(rows) == 5, rows
    _lines_once(rows)
    browser.run("document.querySelector('input[name=\"s1\"]').click()")  # (on again: it is back, the run is whole again)
    browser.run("new Promise(r => setTimeout(r, 200))")
    rows = json.loads(browser.run(ROWS))["rows"]
    assert len(rows) == 6, rows
    _lines_once(rows)


@pytest.mark.parametrize("width", [768, 1280])
def test_two_columns_have_lines_of_their_own_and_none_runs_through_the_window(app, browser, width):
    base, slug, pk = app
    _open(browser, base, slug, pk, "two", width)
    got = json.loads(browser.run(ROWS))
    rows, card = got["rows"], got["card"]
    assert len(rows) == 5, rows
    middle = (card["left"] + card["right"]) / 2
    left = [r for r in rows if r["left"] < middle]
    right = [r for r in rows if r["left"] >= middle]
    assert len(left) == 3 and len(right) == 2, rows
    assert all(r["left"] - card["left"] > 14 and card["right"] - r["right"] > 14 for r in rows), (
        "a line reaches the edge of the window",
        rows,
        card,
    )  # two columns: no line through the window
    gap = min(r["left"] for r in right) - max(r["right"] for r in left)
    assert 20 <= gap <= 40, ("one clean gap in the middle", gap)
    _lines_once(left, top=1)  # (every column has the lines of its own, each one drawn once; fields stand above the run here)
    _lines_once(right, top=1)
    # the lines of the two columns stand on the same pixel: the rows side by side end at the same height, the closing line of the shorter column too
    for a, c in zip(left, right, strict=False):
        assert abs(a["bottom"] - c["bottom"]) <= 0.01, ("the lines of the two columns are not at the same height", a, c)


@pytest.mark.parametrize("where", ["list", "navigation"])
def test_the_sort_handle_keeps_its_contour_when_the_mouse_is_over_it(app, browser, where):
    """Hover tints the strip; its contour (the line along its right edge) stays the one of the row - the generic hover of a button draws a darker one."""
    base, slug, pk = app
    if where == "list":
        _open(browser, base, slug, pk, "rows", 1000)
        selector = ".lf-row .grip"
    else:
        browser.open(f"{base}/v/{slug}/integrations", 1000, 900, 1, settle=0.8)
        selector = "[data-sort-item] .grip"
    pick = json.dumps(selector)
    centre = browser.run(
        "(function (sel) { var g = document.querySelector(sel); if (!g) { return 'null'; } g.scrollIntoView({block: 'center', behavior: 'instant'});"
        " var r = g.getBoundingClientRect(); return JSON.stringify({x: r.left + r.width / 2, y: r.top + r.height / 2}); })(" + pick + ")"
    )
    assert centre != "null", f"no sort handle ({selector})"
    centre = json.loads(centre)
    look = (
        "(function (sel) { var s = getComputedStyle(document.querySelector(sel)); return [s.borderRightColor, s.borderRightWidth].join(' '); })("
        + pick
        + ")"
    )
    at_rest = browser.run(look)
    browser.call("Input.dispatchMouseEvent", type="mouseMoved", x=centre["x"], y=centre["y"])
    browser.run("new Promise(r => setTimeout(r, 300))")
    hovered = browser.run(look)
    browser.call("Input.dispatchMouseEvent", type="mouseMoved", x=1, y=1)
    assert hovered == at_rest, ("the contour of the sort handle changes with the mouse", at_rest, hovered)


def test_the_check_sees_two_lines_on_one_pixel(app, browser):
    """The sweep itself catches the double line the owner saw: the bottom of one row over the top of the next shows darker than one line."""
    import check_ui

    from carassistant.icons import ICONS

    base, slug, pk = app
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    _open(browser, base, slug, pk, "switches", 1000)
    assert not [s for s in json.loads(browser.run(rules)) if "on one pixel" in s]
    browser.run(
        "(function () { var st = document.createElement('style'); st.textContent = '.set-swgrid > .addon-field > label.nm-row.sw-row { border-top: 1px solid var(--glass-b) !important; }"
        " .set-swgrid > .addon-field + .addon-field { margin-top: -1px; }'; document.head.appendChild(st); })()"
    )  # (the bug: every row draws both of its lines and the rows overlap by one pixel)
    assert [s for s in json.loads(browser.run(rules)) if "two lines on one pixel" in s], "the check does not see two lines on one pixel"


def test_the_sort_handle_is_as_high_as_its_row_and_a_row_that_folds_stays_shut(app, browser):
    base, slug, pk = app
    for width in (320, 1000):
        _open(browser, base, slug, pk, "rows", width)
        gaps = json.loads(
            browser.run(
                "JSON.stringify([...document.querySelectorAll('.it-nav')].map(r => r.getBoundingClientRect().height - r.querySelector(':scope > .grip').getBoundingClientRect().height))"
            )
        )
        assert len(gaps) >= 6 and all(0 <= g <= 2.01 for g in gaps), (width, gaps)  # (the two borders of the row)
        shut = browser.run("[...document.querySelectorAll('.it-row.it-c:not(.it-own):not(.is-open)')].length")
        assert shut >= 3, (width, shut)
        colours = browser.run(
            "new Set([...document.querySelectorAll('.it-nav > .grip')].map(g => getComputedStyle(g).backgroundColor)).size"
        )
        assert colours >= 6, (width, colours)  # each row's handle in its own colour
