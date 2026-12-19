"""The import window of the Coding pages on a real browser, at the width of a small phone, a phone and a tablet: the field for the log (chosen or dropped), the
three steps, the note for a log nobody can read yet, the bar, the end and the message on the page. Needs a real browser (tools/cdp.py); skipped without one.
The log is the made-up one of tests/test_coding_import.py."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

from tests.test_coding_import import PKG, SCAN  # noqa: E402

# a file put into the hidden field the way the file dialog of the browser does: the window reads it at once (there is no button to press)
PICK = """(function () {
  var f = new File([__TEXT__], "Log-test.txt", { type: "text/plain" }), dt = new DataTransfer();
  dt.items.add(f);
  var input = document.querySelector('#cimp input[type=file]');
  input.files = dt.files;
  input.dispatchEvent(new Event('change', { bubbles: true }));
  return input.files.length;
})()""".replace("__TEXT__", json.dumps(SCAN))

# a file dropped on the window: it lights up while the file is over it, and the file is read when it is let go
DROP = """(function (text, name) {
  var f = new File([text], name, { type: "text/plain" }), dt = new DataTransfer();
  dt.items.add(f);
  var d = document.getElementById('cimp');
  d.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true }));
  var lit = d.querySelector('[data-imp-drop]').classList.contains('on');
  d.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
  return lit;
})"""

MEASURE = """JSON.stringify((function () {
  var d = document.getElementById('cimp'), r = d.getBoundingClientRect(), out = [];
  Array.prototype.forEach.call(d.querySelectorAll('*'), function (e) {
    var b = e.getBoundingClientRect();
    if (b.width && !e.hidden && e.closest('[hidden]') === null && (b.right > r.right + 0.5 || b.left < r.left - 0.5)) { out.push((e.className || e.tagName) + ' ' + Math.round(b.right - r.right)); }
  });
  var small = [];
  Array.prototype.forEach.call(d.querySelectorAll('input[type=text]'), function (e) { if (parseFloat(getComputedStyle(e).fontSize) < 16) { small.push(e.name); } });
  var bar = Array.prototype.map.call(d.querySelectorAll('[data-imp-step]:not([hidden]) .form-bar > *'), function (e) { var b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom), Math.round(b.right)]; });
  return {
    open: d.open, outside: out, small: small, pageScrolls: document.documentElement.scrollWidth > window.innerWidth + 1,
    dialogScrollsSideways: d.scrollWidth > d.clientWidth + 1,
    barOneLine: bar.length >= 1 && bar.every(function (x) { return Math.abs(x[0] - bar[0][0]) <= 2 && Math.abs(x[1] - bar[0][1]) <= 2; }),
    barInside: bar.every(function (x) { return x[2] <= r.right + 1; }),
    step: Array.prototype.map.call(d.querySelectorAll('[data-imp-step]'), function (s) { return s.hidden ? 0 : 1; }).join('')
  };
})())"""


@pytest.fixture(scope="module")
def coding():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PKG) as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/v/{slug}/pages/coding/units"


def _open(b, page, width):
    b.open(page, width, 900, 1, settle=0.8)
    b.wait_for("document.querySelector('[data-open=cimp]')", seconds=15)
    b.run("document.querySelector('[data-open=cimp]').click()")
    time.sleep(0.3)


def _open_check(b, page, width):
    _open(b, page, width)
    assert b.run(PICK) == 1
    b.wait_for("document.querySelector('#cimp [data-imp=check] form')", seconds=15)
    time.sleep(0.3)


@pytest.mark.parametrize("width", [320, 390, 768])
def test_the_first_and_the_second_step_fit_the_screen(coding, width):
    b, page = coding
    _open(b, page, width)
    first = json.loads(b.run(MEASURE))
    assert first["open"] and first["step"] == "100", first
    assert not first["outside"] and not first["pageScrolls"] and not first["dialogScrollsSideways"], first
    assert first["barOneLine"] and first["barInside"], first  # Cancel stands inside the window
    assert b.run("document.querySelectorAll('#cimp [data-imp-step=\"1\"] input[type=radio]').length") == 0  # nothing to choose
    _open_check(b, page, width)
    second = json.loads(b.run(MEASURE))
    assert second["step"] == "010", second
    assert not second["outside"] and not second["pageScrolls"] and not second["dialogScrollsSideways"], second
    assert not second["small"], second  # a field below 16 px makes iPhone Safari zoom in when it is touched
    assert second["barOneLine"] and second["barInside"], second


def test_the_whole_way_ends_with_a_message_on_the_page(coding):
    b, page = coding
    _open_check(b, page, 390)
    assert b.run("document.querySelectorAll('#cimp .imp-units li').length") == 5
    assert (
        b.run("document.querySelector('#cimp .imp-units li.st-unreachable input').disabled") is True
    )  # the one that did not answer cannot be ticked
    b.run("document.querySelector('#cimp form[data-imp-run] button.primary').click()")
    b.wait_for("document.querySelector('#cimp [data-imp=done]')", seconds=20)
    got = json.loads(b.run(MEASURE))
    assert got["step"] == "001" and not got["outside"] and not got["pageScrolls"], got
    assert b.run("document.querySelector('#cimp [data-imp=done]').getAttribute('data-ok')") == "1"
    assert b.run("document.querySelector('#cimp .imp-prog').hidden") is True  # the bar has done its work
    b.run("document.querySelector('#cimp [data-imp-close]').click()")
    b.wait_for("document.querySelector('.notice.ok')", seconds=15)
    assert "import is finished" in b.run("document.querySelector('.notice.ok').textContent")
    b.wait_for("document.querySelector('.pm-unit')", seconds=15)
    assert "Motorelektronik" in b.run("document.getElementById('pm-list').textContent")


def test_a_log_dropped_on_the_window_is_read_at_once(coding):
    b, page = coding
    _open(b, page, 390)
    assert b.run(f"({DROP})({json.dumps(SCAN)}, 'Log-dropped.txt')") is True  # the field lit up while the file was over the window
    b.wait_for("document.querySelector('#cimp [data-imp=check] form')", seconds=15)
    assert json.loads(b.run(MEASURE))["step"] == "010"
    assert "Log-dropped.txt" in b.run("document.querySelector('#cimp .imp-from').textContent")
    b.run("document.querySelector('#cimp [data-imp-back]').click()")  # back to the field: it is empty again
    assert json.loads(b.run(MEASURE))["step"] == "100"
    assert "Drop the log" in b.run("document.querySelector('#cimp [data-imp-fname]').textContent")
    assert b.run("document.querySelector('#cimp [data-imp-drop]').classList.contains('on')") is False
    assert b.run("document.querySelector('#cimp .imp-unknown').hidden") is True


@pytest.mark.parametrize("width", [320, 390, 768])
def test_a_log_nobody_can_read_yet_shows_the_note_and_nothing_else(coding, width):
    b, page = coding
    _open(b, page, width)
    text = "HelloScan Version: 3.1\nFahrzeug-Ident.-Nr.: WXY12345678901234\nrow 1: 4711 4712\n"
    b.run(f"({DROP})({json.dumps(text)}, 'other.txt')")
    b.wait_for("document.querySelector('#cimp .imp-unknown [data-imp=unknown]')", seconds=15)
    got = json.loads(b.run(MEASURE))
    assert got["step"] == "100" and not got["outside"] and not got["pageScrolls"] and not got["dialogScrollsSideways"], (
        got
    )  # still the first step
    assert got["barOneLine"] and got["barInside"], got
    shown = b.run("document.querySelector('#cimp .imp-excerpt').textContent")
    assert "WXY12345678901234" not in shown and "4711" not in shown and "row 0: 0000 0000" in shown
    link = json.loads(
        b.run(
            "JSON.stringify({h: document.querySelector('#cimp .imp-unknown a').href, t: document.querySelector('#cimp .imp-unknown a').target})"
        )
    )
    assert link["h"].startswith("https://github.com/Matze89x/ha-car-assistant/issues/new?template=log_import.yml") and link["t"] == "_blank"
    assert "WXY12345678901234" not in link["h"]
    b.run(
        f"({DROP})({json.dumps(SCAN)}, 'Log-after.txt')"
    )  # a log it knows, dropped after that one: it goes on to step 2 and the note is gone
    b.wait_for("document.querySelector('#cimp [data-imp=check] form')", seconds=15)
    assert json.loads(b.run(MEASURE))["step"] == "010"
    assert b.run("document.querySelector('#cimp .imp-unknown').hidden") is True


FORM = """JSON.stringify((function () {
  var card = document.getElementById('addcard'), r = card.getBoundingClientRect(), out = [], cols = 0, tops = [];
  Array.prototype.forEach.call(card.querySelectorAll('*'), function (e) {
    var b = e.getBoundingClientRect();
    if (b.width && (b.right > r.right + 0.5 || b.left < r.left - 0.5)) { out.push((e.className || e.tagName) + ' ' + Math.round(b.right - r.right)); }
  });
  Array.prototype.forEach.call(card.querySelectorAll('.pm-fields'), function (g) {
    var lefts = {};
    Array.prototype.forEach.call(g.children, function (c) { lefts[Math.round(c.getBoundingClientRect().left)] = 1; });
    cols = Math.max(cols, Object.keys(lefts).length);
    // the two fields of a row start at the same height (a help line under one of them does not push the other)
    var rows = {};
    Array.prototype.forEach.call(g.querySelectorAll(':scope > label:not(.wide) > :is(input, select, textarea)'), function (i) {
      var top = Math.round(i.getBoundingClientRect().top), l = Math.round(i.getBoundingClientRect().left);
      (rows[top] = rows[top] || []).push(l);
    });
    tops.push(Object.keys(rows).length);
  });
  var first = card.querySelector('.sub-card'), bar = card.querySelector('.form-bar > *:last-child');
  return {
    open: card.open, bands: card.querySelectorAll('.sub-card > .sub-h').length, cols: cols, outside: out,
    pageScrolls: document.documentElement.scrollWidth > window.innerWidth + 1,
    gapAbove: first ? Math.round(first.getBoundingClientRect().top - r.top) : -1,
    barRight: bar ? Math.round(r.right - bar.getBoundingClientRect().right) : -1, looseHeadings: card.querySelectorAll('.vd-group-h').length
  };
})())"""


@pytest.mark.parametrize("width", [320, 390, 768, 1200])
def test_the_form_of_a_new_control_unit_is_in_sub_windows_never_more_than_two_columns(coding, width):
    b, page = coding
    b.open(page, width, 900, 1, settle=0.8)
    b.wait_for("document.querySelector('[data-add-toggle=addcard]')", seconds=15)
    b.run("document.querySelector('[data-add-toggle=addcard]').click()")
    time.sleep(0.4)
    got = json.loads(b.run(FORM))
    assert got["open"] and got["bands"] == 5, got  # five groups, each a sub-window with its header band (design book 4c)
    assert got["looseHeadings"] == 0, got  # no loose sub-headings in a card
    assert 1 <= got["cols"] <= 2, got
    if width >= 480:
        assert got["cols"] == 2, got
    assert not got["outside"] and not got["pageScrolls"], got
    assert got["gapAbove"] <= 24, got  # the first window begins right under the edge of the card, not after an empty strip
    assert 0 <= got["barRight"] <= 24, got  # Save at the bottom right
