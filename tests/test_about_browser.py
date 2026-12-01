"""The About page keeps the distances of the design: its hero (logo, name, sentence, badges) is spaced by ONE distance and padded the same all round; ONE distance
(the label distance, 28 px) above every section label of the left column (on a phone the right one follows the left, with the 14 px of two cards); what is installed
is ONE window - it starts on the line of the hero, is padded the same above and below, and its sections (a car, the services of the app) are separated by a line that
runs through the whole window, the same distance above and below it; and the closing card has its note and its button in ONE row (the note at the left, the button at
the right; on a phone the button drops below and stays at the right). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

MEASURE = """JSON.stringify((function () {
  var r = function (e) { var b = e.getBoundingClientRect(); return {t: b.top, b: b.bottom, l: b.left, r: b.right}; };
  var page = document.querySelector('.about-page'), cols = getComputedStyle(page).gridTemplateColumns.split(' ').filter(Boolean).length;
  var labels = [].slice.call(page.querySelectorAll('.vd-group-h')).map(function (h) {
    var prev = h.previousElementSibling || h.parentElement.previousElementSibling && h.parentElement.previousElementSibling.lastElementChild;  /* the card above it - in the column before when the label starts a column */
    return {text: h.textContent.trim(), above: prev ? Math.round((r(h).t - r(prev).b) * 10) / 10 : null, startsColumn: !h.previousElementSibling};
  });
  var note = document.querySelector('.note-act'), hint = note.querySelector('.hint'), button = note.querySelector('.button'), card = note.closest('.card');
  var win = document.querySelector('.about-inst'), wb = r(win), secs = [].slice.call(win.querySelectorAll(':scope > .about-car'));
  var lastRow = [].slice.call(win.querySelectorAll('.about-row')).pop(), hint0 = win.querySelector(':scope > .hint');
  var lines = secs.slice(1).map(function (s, i) {  /* the line is the top edge of the heading of every section but the first */
    var h = s.querySelector(':scope > h3'), hb = r(h), prev = secs[i], pb = r(prev.lastElementChild);
    return {left: Math.round((hb.l - wb.l) * 10) / 10, right: Math.round((wb.r - hb.r) * 10) / 10, above: Math.round((hb.t - pb.b) * 10) / 10, below: parseFloat(getComputedStyle(h).paddingTop), border: getComputedStyle(h).borderTopWidth};
  });
  var pad = function (e) { return parseFloat(getComputedStyle(card).paddingRight) || 0; };
  var hero = document.querySelector('.about-hero'), hb = r(hero), id = hero.querySelector('.about-id'), logo = id.querySelector('.about-logo, .brand-mark'), name = id.querySelector('h2');
  var tag = hero.querySelector('.about-tag'), links = hero.querySelector('.about-links'), rd = function (x) { return Math.round(x * 10) / 10; };
  return {
    hero: {top: rd(r(logo).t - hb.t - 1), bottom: rd(hb.b - 1 - r(links).b), logoToName: rd(r(name).t - r(logo).b), lockToTag: rd(r(tag).t - r(id).b), tagToLinks: rd(r(links).t - r(tag).b)},
    cols: cols,
    labels: labels,
    sideBySide: r(button).l >= r(hint).r - 0.5 && Math.abs(r(button).t - r(hint).t) < 30,
    buttonRight: Math.round((r(card).r - 1 - pad() - r(button).r) * 10) / 10,
    win: {top: Math.round((r(hint0).t - wb.t - 1) * 10) / 10, bottom: Math.round((wb.b - 1 - r(lastRow).b) * 10) / 10, level: Math.round((wb.t - hb.t) * 10) / 10, sections: secs.length, labelsInside: win.querySelectorAll('.vd-group-h').length, lines: lines},
  };
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (790, "de"), (1300, "en")])
def test_the_about_page_keeps_one_distance_above_its_labels_and_pairs_the_note_with_its_button(width, lang):
    import urllib.parse
    import urllib.request

    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        b.open(f"{base}/about", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        got = json.loads(b.run(MEASURE))
        for label in got["labels"]:
            if label["above"] is None or (got["cols"] > 1 and label["startsColumn"]):
                continue  # (the first thing of a column starts on the line of the first thing of the other)
            assert abs(label["above"] - 28) <= 1.5, ("a label is not 28 px under the card above it", label, got["cols"])
        hero = got[
            "hero"
        ]  # the hero card: the padding of a card all round, ONE distance (--sp-col, 14 px) between logo and name, the lockup and the sentence, the sentence and the badges
        assert abs(hero["top"] - 18) <= 0.6 and abs(hero["bottom"] - 18) <= 0.6, ("the hero is not padded the same above and below", hero)
        for gap in ("logoToName", "lockToTag", "tagToLinks"):
            assert abs(hero[gap] - 14) <= 0.6, ("the parts of the hero are not one distance apart", gap, hero)
        win = got[
            "win"
        ]  # what is installed: ONE window, padded the same above and below (the padding of a card), no label above or inside it
        assert abs(win["top"] - 18) <= 1.5 and abs(win["bottom"] - 18) <= 1.5, (
            "the window of the installed things is not padded the same above and below",
            win,
        )
        assert win["labelsInside"] == 0 and win["sections"] >= 2, ("one window with sections - the label above it is gone", win)
        if got["cols"] > 1:
            assert abs(win["level"]) <= 1, ("the window of the installed things does not start on the line of the hero card", win)
        for line in win["lines"]:  # a line between two sections runs through the whole window and stands the same distance above and below
            assert line["border"] == "1px" and abs(line["left"] - 1) <= 1 and abs(line["right"] - 1) <= 1.5, (
                "a line between two sections stops short of the window",
                line,
            )
            assert abs(line["above"] - 14) <= 1.5 and abs(line["below"] - 14) <= 1.5, (
                "the line between two sections is not 14 px from what is above and below it",
                line,
            )
        assert abs(got["buttonRight"]) <= 1.5, ("the button of the closing card is not at the right edge of its card", got)
        assert got["sideBySide"] == (width >= 400), (
            "the note and the button are one row from a wide card on, one under the other on a phone",
            width,
            got,
        )
