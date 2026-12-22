"""The form of a job (Maintenance) in a real browser: the lines of its switch row run through the WHOLE window - the panel of a new job and the edit form of a card (they
stopped short of the edge, or reached past the edit form's own box) - and the symbol picker in front of the title opens, offers many symbols and takes a choice.
Needs a real browser (tools/cdp.py); skipped without one."""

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

LINES = """JSON.stringify((function () {
  function lines(form, win) {
    var row = form.querySelector('label.nm-row'), r = row.getBoundingClientRect(), w = win.getBoundingClientRect(), cs = getComputedStyle(win), rs = getComputedStyle(row);
    return {
      left: Math.round((r.left - w.left - (parseFloat(cs.borderLeftWidth) || 0)) * 10) / 10,  /* from the edge of the window (inside its border) */
      right: Math.round((w.right - (parseFloat(cs.borderRightWidth) || 0) - r.right) * 10) / 10,
      above: parseFloat(rs.borderTopWidth), below: parseFloat(rs.borderBottomWidth),
    };
  }
  var add = document.getElementById('task-add'), edit = document.querySelector('.za-edit form.eq-edit');
  return {add: lines(add.querySelector('form'), add), edit: lines(edit, edit.closest('.za-card'))};  // (the form of a job stands in the card itself: no box of its own)
})())"""

OPEN_BOTH = """(function () {
  document.querySelector('[data-toggle-panel="#task-add"]').click();
  document.querySelector('[data-za-edit]').click();
  return true;
})()"""


@pytest.mark.parametrize(("width", "lang"), [(390, "de"), (1200, "en")])
def test_the_lines_of_the_switch_row_run_through_the_window_and_the_symbol_picker_works(width, lang):
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        job = urllib.parse.urlencode({"title": "Test job", "interval_months": "6", "muted": ["1", "0"]}, doseq=True).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/v/{slug}/maintenance", data=job))
        b.open(f"{base}/v/{slug}/maintenance", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        b.run(OPEN_BOTH)
        got = json.loads(b.run(LINES))
        for where in ("add", "edit"):  # a line above and below the row, each from edge to edge of ITS window
            line = got[where]
            assert line["above"] > 0 and line["below"] > 0, (where, line)
            assert abs(line["left"]) <= 1.5 and abs(line["right"]) <= 1.5, (
                where,
                "the line stops short of the edge of its window or reaches past it",
                line,
            )
        # the picker: it opens, offers the symbols, takes a choice into the hidden field and the chip, and closes
        opened = json.loads(
            b.run(
                "(function () { document.querySelector('#task-add [data-pick-open]').click(); var p = document.getElementById('jp-new');"
                " return JSON.stringify({open: !p.hidden, cells: p.querySelectorAll('input').length, expanded: document.querySelector('#task-add [data-pick-open]').getAttribute('aria-expanded')}); })()"
            )
        )
        assert opened["open"] and opened["cells"] >= 100 and opened["expanded"] == "true", opened
        chosen = json.loads(
            b.run(
                "(function () { document.querySelector('#jp-new input[value=\"car-battery\"]').click();"
                " var f = document.querySelector('#task-add input[name=icon]'), c = document.querySelector('#task-add [data-pick-open]');"
                " return JSON.stringify({value: f.value, path: c.querySelector('path').getAttribute('d'), hidden: document.getElementById('jp-new').hidden, expanded: c.getAttribute('aria-expanded')}); })()"
            )
        )
        assert chosen["value"] == "car-battery" and chosen["path"] == ICONS["car-battery"], (
            chosen
        )  # the choice is in the field that is posted and in the chip
        assert chosen["hidden"] and chosen["expanded"] == "false", chosen  # ... and the grid closed


CLICK_AT = """new Promise(function (resolve) {
  var el = document.querySelector(%s);
  if (!el) { resolve(null); return; }
  el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});  /* (the page scrolls smoothly otherwise: the position would still be the old one) */
  requestAnimationFrame(function () { requestAnimationFrame(function () {  /* two frames later the new position can be tapped (a slow machine needs them) */
    var r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, top = document.elementFromPoint(x, y);
    resolve(JSON.stringify({x: x, y: y, hit: !!top && (top === el || el.contains(top)), on: top ? top.tagName + '.' + String(top.className).slice(0, 40) : null}));
  }); });
})"""

TAG_CARD = """(function (title) {
  var card = Array.prototype.filter.call(document.querySelectorAll('.za-card'), function (c) { var b = c.querySelector('b'); return b && b.textContent.trim() === title; })[0];
  if (!card) { return false; }
  card.querySelector('[data-za-edit]').id = 'tmp-edit';
  card.querySelector('.za-edit form.eq-edit').id = 'tmp-edit-form';
  return true;
})(%s)"""

CARD_ICON = """(function (title) {
  var card = Array.prototype.filter.call(document.querySelectorAll('.za-card'), function (c) { return c.querySelector('b').textContent.trim() === title; })[0];
  return card.querySelector('svg path').getAttribute('d');
})(%s)"""

HAS_CARD = """Array.prototype.some.call(document.querySelectorAll('.za-card b'), function (e) { return e.textContent.trim() === %s; })"""


def _click(b, selector):
    """A real click with the mouse at the middle of the element - what a person does - once nothing covers it (a slow machine needs a moment after the page scrolled)."""
    got = last = None
    for _ in range(25):
        raw = b.run(CLICK_AT % json.dumps(selector))
        assert raw, f"{selector}: not on the page"
        got = json.loads(raw)
        if got["hit"] and last == (
            got["x"],
            got["y"],
        ):  # (and it stands still: a list that is just closing moves the button away under the click)
            break
        last = (got["x"], got["y"])
        time.sleep(0.2)
    assert got and got["hit"], f"{selector}: something else is in the way ({got and got['on']}) - it could not be tapped"
    for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
        b.call("Input.dispatchMouseEvent", type=kind, x=got["x"], y=got["y"], button="left", clickCount=1)


def _type(b, selector, text):
    """Click into a field, select what is in it and type the text (the keyboard of a phone: the text arrives as typed)."""
    _click(b, selector)
    b.run("document.activeElement && document.activeElement.select && document.activeElement.select()")
    b.call("Input.insertText", text=text)


@pytest.mark.parametrize(("width", "lang"), [(390, "de"), (1200, "en")])
def test_a_job_can_be_added_with_a_symbol_changed_and_saved_with_real_clicks(width, lang):
    """The complaint "you cannot save" (2026-11-29): add a job with a typed title and a symbol from the list, save with a click, see its card; open the card, change the
    title, save again - all with real mouse clicks in a real browser, the way a person does it, on a phone and on a wide screen."""
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    first, second = "Zahnriemen Test", "Zahnriemen geändert"
    with running_app(None) as (base, slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        b.open(f"{base}/v/{slug}/maintenance", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        jobs = b.run("document.querySelectorAll('.za-card').length")  # (the demo car has some jobs already)
        _click(b, '[data-toggle-panel="#task-add"]')  # the + opens the panel of a new job
        b.wait_for("!document.getElementById('task-add').hidden")
        _type(b, '#task-add input[name="title"]', first)
        _click(b, "#task-add [data-pick-open]")  # the chip in front of the title opens the symbols ...
        b.wait_for("!document.getElementById('jp-new').hidden")
        _click(b, '#jp-new label:has(input[value="car-battery"])')  # ... one of them is chosen
        b.wait_for("document.getElementById('jp-new').hidden")
        assert b.run("document.querySelector('#task-add input[name=icon]').value") == "car-battery"
        _click(b, "#task-add .form-bar .primary")  # save
        b.wait_for(HAS_CARD % json.dumps(first))  # the page comes back with the card of the new job
        chip = b.run(CARD_ICON % json.dumps(first))
        assert chip == ICONS["car-battery"], "the chosen symbol is on the card"
        assert b.run(TAG_CARD % json.dumps(first)) is True
        _click(b, "#tmp-edit")  # the pencil of the card opens its form ...
        b.wait_for(
            "document.getElementById('tmp-edit-form').getBoundingClientRect().height > 0"
        )  # (shown: its box opens - the form's own hidden attribute is overridden by the CSS)
        _type(b, '#tmp-edit-form input[name="title"]', second)  # ... the title is changed ...
        _click(b, "#tmp-edit-form .form-bar .primary")  # ... and saved
        b.wait_for(HAS_CARD % json.dumps(second))
        assert b.run(HAS_CARD % json.dumps(first)) is False  # the card has the new title
        assert b.run("document.querySelectorAll('.za-card').length") == jobs + 1  # one job more than before: changed, not added twice
        page = urllib.request.urlopen(f"{base}/v/{slug}/maintenance").read().decode()
        assert second in page and first not in page  # (and it is in the data, not only on the screen)
