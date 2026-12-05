"""Done on the card of a job (Maintenance) in a real browser, with real clicks - on a phone and on a wide screen: Done stands next to Edit, bottom right, in ONE line, without
opening anything first; a tap on it opens the little form (the odometer, the switch for the service book - on) and shuts the form of the job (one of the two is open at a time);
Done in the little form resets the job and writes the line into the service book - with the switch off the book stays as it was.
Needs a real browser (tools/cdp.py); skipped without one."""

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

TAG = """(function (title) {
  var card = Array.prototype.filter.call(document.querySelectorAll('.za-card'), function (c) { var b = c.querySelector('b'); return b && b.textContent.trim() === title; })[0];
  if (!card) { return false; }
  card.id = 'tmp-card';
  card.querySelector('[data-za-done]').id = 'tmp-done';
  card.querySelector('[data-za-edit]').id = 'tmp-edit';
  card.querySelector('.za-done').id = 'tmp-done-box';
  card.querySelector('.za-edit').id = 'tmp-edit-box';
  card.querySelector('.za-done form').id = 'tmp-done-form';
  return true;
})(%s)"""

LAYOUT = """JSON.stringify((function () {
  function box(id) { var r = document.getElementById(id).getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, height: r.height}; }
  return {done: box('tmp-done'), edit: box('tmp-edit'), card: box('tmp-card')};
})())"""

STATE = """JSON.stringify({
  done_open: !document.getElementById('tmp-done-box').hidden, edit_open: !document.getElementById('tmp-edit-box').hidden,
  done_exp: document.getElementById('tmp-done').getAttribute('aria-expanded'), edit_exp: document.getElementById('tmp-edit').getAttribute('aria-expanded'),
  km: document.querySelector('#tmp-done-form input[name=km]').value, book: document.querySelector('#tmp-done-form input[name=book]').checked
})"""

LINES = """JSON.stringify((function () {
  var form = document.getElementById('tmp-done-form'), row = form.querySelector('label.nm-row'), r = row.getBoundingClientRect(), w = form.getBoundingClientRect();
  var cs = getComputedStyle(form), rs = getComputedStyle(row);
  return {
    left: Math.round((r.left - w.left - (parseFloat(cs.borderLeftWidth) || 0)) * 10) / 10,  /* from the edge of the little window (inside its border) */
    right: Math.round((w.right - (parseFloat(cs.borderRightWidth) || 0) - r.right) * 10) / 10,
    above: parseFloat(rs.borderTopWidth), below: parseFloat(rs.borderBottomWidth),
  };
})())"""

# the last completion of a job on its card, once the page has come back from the post: "last 123,456 km - 2026-12-05"
LAST_KM = """(function (title, digits) {
  return Array.prototype.some.call(document.querySelectorAll('.za-card'), function (c) {
    var b = c.querySelector('b'), f = c.querySelector('.za-facts span');
    return !!b && !!f && b.textContent.trim() === title && f.textContent.replace(/[^0-9]/g, '').indexOf(digits) > -1;
  });
})(%s, %s)"""


def _state(b):
    return json.loads(b.run(STATE))


@pytest.mark.parametrize(("width", "lang"), [(390, "de"), (1200, "en")])
def test_done_on_the_card_opens_a_little_form_and_writes_the_job_and_the_service_book(width, lang):
    import pagecheck
    from cdp import Browser, find_chrome
    from tests.test_job_form_browser import _click, _type  # a real mouse click; typing into a field

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        for title in ("Done test", "Off test"):
            job = urllib.parse.urlencode({"title": title, "interval_months": "6", "muted": ["1", "0"]}, doseq=True).encode()
            urllib.request.urlopen(urllib.request.Request(f"{base}/v/{slug}/e/tasks", data=job))
        b.open(f"{base}/v/{slug}/e/tasks", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        assert b.run(TAG % json.dumps("Done test")) is True

        # Done and Edit: both there at once, in ONE line, at the bottom right of the card - nothing has to be opened first
        b.run("document.getElementById('tmp-done').scrollIntoView({block: 'center', behavior: 'instant'})")
        got = json.loads(b.run(LAYOUT))
        done, edit, card = got["done"], got["edit"], got["card"]
        assert done["height"] > 0 and edit["height"] > 0, got
        assert abs(done["top"] - edit["top"]) <= 2, ("one line", got)
        assert done["right"] <= edit["left"] and edit["left"] - done["right"] <= 16, ("Done in front of Edit", got)
        assert 0 <= card["right"] - edit["right"] <= 40, ("at the right edge of the card", got)
        state = _state(b)
        assert not state["done_open"] and not state["edit_open"] and state["done_exp"] == "false" and state["edit_exp"] == "false", state

        # a tap on Done: the little form opens with the odometer in it and the switch on; the form of the job stays shut
        _click(b, "#tmp-done")
        b.wait_for("!document.getElementById('tmp-done-box').hidden")
        state = _state(b)
        assert state["done_open"] and not state["edit_open"] and state["done_exp"] == "true", state
        assert re.fullmatch(r"\d+", state["km"]) and state["book"] is True, state  # (the odometer of the car; "yes, also into the book")
        lines = json.loads(b.run(LINES))  # the lines of the switch row run through the window, like in every form
        assert lines["above"] > 0 and lines["below"] > 0 and abs(lines["left"]) <= 1.5 and abs(lines["right"]) <= 1.5, lines

        # Edit shuts it and opens the form of the job; Done again turns it round - one of the two at a time
        _click(b, "#tmp-edit")
        b.wait_for("!document.getElementById('tmp-edit-box').hidden")
        state = _state(b)
        assert state["edit_open"] and not state["done_open"] and state["edit_exp"] == "true" and state["done_exp"] == "false", state
        _click(b, "#tmp-done")
        b.wait_for("!document.getElementById('tmp-done-box').hidden")
        state = _state(b)
        assert state["done_open"] and not state["edit_open"] and state["done_exp"] == "true" and state["edit_exp"] == "false", state

        # a typed odometer and Done: the card says it, and the line is in the service book
        _type(b, "#tmp-done-form input[name=km]", "123456")
        _click(b, "#tmp-done-form .eq-acts button")
        b.wait_for(LAST_KM % (json.dumps("Done test"), json.dumps("123456")))
        service = urllib.request.urlopen(f"{base}/v/{slug}/e/service").read().decode()
        assert "Done test" in service and re.search(r"123[.,   ]?456", service), "the line is in the service book"

        # the switch off: the job is done, the book is left alone
        b.run("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        assert b.run(TAG % json.dumps("Off test")) is True
        _click(b, "#tmp-done")
        b.wait_for("!document.getElementById('tmp-done-box').hidden")
        _click(b, "#tmp-done-form label.nm-row")  # the switch: no
        b.wait_for("!document.querySelector('#tmp-done-form input[name=book]').checked")
        _type(b, "#tmp-done-form input[name=km]", "124000")
        _click(b, "#tmp-done-form .eq-acts button")
        b.wait_for(LAST_KM % (json.dumps("Off test"), json.dumps("124000")))
        service = urllib.request.urlopen(f"{base}/v/{slug}/e/service").read().decode()
        assert "Off test" not in service and "Done test" in service
