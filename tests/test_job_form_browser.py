"""The form of a job (Extra work) in a real browser: the lines of its switch row run through the WHOLE window - the panel of a new job and the edit form of a card (they
stopped short of the edge, or reached past the edit form's own box) - and the symbol picker in front of the title opens, offers many symbols and takes a choice.
Needs a real browser (tools/cdp.py); skipped without one."""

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
  return {add: lines(add.querySelector('form'), add), edit: lines(edit, edit)};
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
        urllib.request.urlopen(urllib.request.Request(f"{base}/v/{slug}/e/tasks", data=job))
        b.open(f"{base}/v/{slug}/e/tasks", width, 900, 1, settle=0.8)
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
