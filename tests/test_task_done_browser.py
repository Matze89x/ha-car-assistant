"""Done of a job (Maintenance) in a real browser, with real clicks - on a phone and on a wide screen: the line of the card holds the Edit button only (owner's order
2026-12-05: a Done next to Edit said Done twice); Done stands ONCE, at the top of the window of Edit (the odometer and one button, no switch - the service book always
gets its line), above the form of the job; Done there resets the job and writes the line into the service book.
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
  card.querySelector('[data-za-edit]').id = 'tmp-edit';
  card.querySelector('.za-edit').id = 'tmp-edit-box';
  card.querySelector('.za-edit .za-reset').id = 'tmp-done-form';
  card.querySelector('.za-edit form.eq-edit').id = 'tmp-job-form';
  return true;
})(%s)"""

LAYOUT = """JSON.stringify((function () {
  function box(id) { var r = document.getElementById(id).getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, height: r.height}; }
  return {edit: box('tmp-edit'), card: box('tmp-card'), acts_buttons: document.querySelectorAll('#tmp-card .za-acts button').length};
})())"""

# the buttons of the card that say Done: how many there are, and how many are in view (a button in a shut window has no size)
DONE_BUTTONS = """JSON.stringify((function () {
  var all = Array.prototype.filter.call(document.querySelectorAll('#tmp-card button'), function (b) { return /^(Done|Erledigt)$/.test(b.textContent.trim()); });
  var shown = all.filter(function (b) { var r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; });
  return {all: all.length, shown: shown.length};
})())"""

STATE = """JSON.stringify({
  edit_open: !document.getElementById('tmp-edit-box').hidden, edit_exp: document.getElementById('tmp-edit').getAttribute('aria-expanded'),
  km: document.querySelector('#tmp-done-form input[name=km]').value,
  fields: document.querySelectorAll('#tmp-done-form input, #tmp-done-form select, #tmp-done-form textarea').length,
  done_above_form: document.getElementById('tmp-done-form').getBoundingClientRect().top < document.getElementById('tmp-job-form').getBoundingClientRect().top
})"""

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
def test_done_stands_once_in_the_window_of_edit_and_writes_the_job_and_the_service_book(width, lang):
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
        job = urllib.parse.urlencode({"title": "Done test", "interval_months": "6", "muted": "0"}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/v/{slug}/maintenance", data=job))
        b.open(f"{base}/v/{slug}/maintenance", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        assert b.run(TAG % json.dumps("Done test")) is True

        # the line of the card: the Edit button only, at the bottom right; Done is not in view (it sits in the window of Edit, which is shut) - but it exists, once
        b.run("document.getElementById('tmp-edit').scrollIntoView({block: 'center', behavior: 'instant'})")
        got = json.loads(b.run(LAYOUT))
        edit, card = got["edit"], got["card"]
        assert edit["height"] > 0 and 0 <= card["right"] - edit["right"] <= 40, ("Edit at the right edge of the card", got)
        assert got["acts_buttons"] == 1, ("the line of the card holds one button", got)
        assert json.loads(b.run(DONE_BUTTONS)) == {"all": 1, "shown": 0}, "one Done on the card, and none in view while the window is shut"
        state = _state(b)
        assert not state["edit_open"] and state["edit_exp"] == "false", state

        # a tap on Edit: the window opens, Done on top (the odometer of the car in it - the only field), the form of the job below it; Done is in view ONCE
        _click(b, "#tmp-edit")
        b.wait_for("!document.getElementById('tmp-edit-box').hidden")
        state = _state(b)
        assert state["edit_open"] and state["edit_exp"] == "true", state
        assert re.fullmatch(r"[\d.,]+", state["km"]) and state["fields"] == 1, state
        assert state["done_above_form"], state
        assert json.loads(b.run(DONE_BUTTONS)) == {"all": 1, "shown": 1}, "ONE Done in view - not two"

        # editing takes the card's place (the pencil is gone meanwhile): Cancel in the window shuts it
        _click(b, "#tmp-job-form [data-eqe-cancel]")
        b.wait_for("document.getElementById('tmp-edit-box').hidden")
        assert _state(b)["edit_exp"] == "false"

        # open it again, a typed odometer and Done: the card says it, and the line is in the service book
        _click(b, "#tmp-edit")
        b.wait_for("!document.getElementById('tmp-edit-box').hidden")
        _type(b, "#tmp-done-form input[name=km]", "123456")
        _click(b, "#tmp-done-form button")
        b.wait_for("document.getElementById('cdlg').open")  # the question first: what the reset means, from the typed km
        assert re.search(r"123[.,\s]?456", b.run("document.getElementById('cdlg-m').textContent")), b.run(
            "document.getElementById('cdlg-m').textContent"
        )
        _click(b, "#cdlg-ok")
        b.wait_for(LAST_KM % (json.dumps("Done test"), json.dumps("123456")))
        service = urllib.request.urlopen(f"{base}/v/{slug}/service").read().decode()
        assert "Done test" in service and re.search(r"123[.,   ]?456", service), "the line is in the service book"
