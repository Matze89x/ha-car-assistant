"""Opening an appointment in the list puts the calendar above it on that day (static/app.js, calJump), without a reload: the page stays as it is, the form stays open.
Skipped without a browser (tools/cdp.py)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

OPEN_LAST = """(function () {
  var rows = Array.prototype.filter.call(document.querySelectorAll('.ap-row[data-cal-day]'), function (r) { return r.getAttribute('data-cal-day'); });
  var sel = document.querySelector('#cal .cal-d.sel'), have = sel ? sel.getAttribute('href') : '';
  var target = rows.filter(function (r) { return have.indexOf('day=' + r.getAttribute('data-cal-day')) < 0; }).pop();
  window.__mark = 'kept'; window.__form = target ? target.querySelector('.rec-inline') : null;
  if (!target) { return JSON.stringify({ day: null }); }
  target.querySelector('[data-rec-open]').click();
  return JSON.stringify({ day: target.getAttribute('data-cal-day') });
})()"""

WAIT = """(async function (day) {
  var end = Date.now() + 6000;
  while (Date.now() < end) {
    var sel = document.querySelector('#cal .cal-d.sel');
    if (sel && String(sel.getAttribute('href')).indexOf('day=' + day) > -1) {
      var open = document.querySelector('.ap-row.editing');
      return JSON.stringify({ ok: true, kept: window.__mark === 'kept', editing: !!open, panel: (document.querySelector('#cal-day .cal-day-h b') || {}).textContent || '' });
    }
    await new Promise(function (r) { setTimeout(r, 40); });
  }
  return JSON.stringify({ ok: false, href: (document.querySelector('#cal .cal-d.sel') || {}).href || null });
})(DAY)"""


def test_a_row_that_is_opened_puts_the_calendar_on_its_day():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/e/appointments", 1200, 900, 1, settle=0.6)
        started = json.loads(b.run(OPEN_LAST))
        assert started["day"], "the demo car has appointments on several days"
        seen = json.loads(b.run(WAIT.replace("DAY", json.dumps(started["day"]))))
        assert seen["ok"], seen
        assert seen["kept"] and seen["editing"], seen  # no reload: the page is the same one and the row is still open
        assert seen["panel"], seen  # the panel under the calendar names the day
