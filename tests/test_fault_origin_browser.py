"""The faults of the Diagnosis tab say where their words come from (a badge *Plugin code*, only for a text of the plugin) - on a phone too: the badges stand UNDER the code,
never over it, and nothing sticks out of the page. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

PREPARE = (
    "import sys, datetime; from carassistant import db, faultcatalog, scans\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    conn.execute('DELETE FROM vehicle_scans WHERE vehicle_id = ?', (vid,))\n"
    "    db.set_setting(conn, f'scan.asked.{vid}', '2026-12-01T00:00:00+00:00|0|scan')\n"
    "    faultcatalog.put(conn, vid, {'version': '1', 'entries': [{'unit': '01', 'num': '12AB34', 'code': 'B1630-02', 'en': 'Short circuit to ground', 'de': 'Kurzschluss nach Masse'}]}, None)\n"
    "    ts = (datetime.datetime.now(datetime.UTC) - datetime.timedelta(minutes=1)).isoformat(timespec='seconds')\n"
    "    scans.ingest(conn, vid, {'ts': ts, 'units': [{'id': '01', 'name': 'Engine', 'codes': [{'code': 'B1630-02', 'num': '12AB34', 'status': 'static'}, {'code': 'P0420', 'status': 'pending'}, {'code': 'P1ZZZ', 'text': 'Own words'}]}]}, 'my-plugin 1.0')\n"
)

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  var rows = [].slice.call(document.querySelectorAll('.dg-codes .dg-fault')).map(function (f) {
    var code = f.querySelector('.dg-f-code'), badges = f.querySelector('.dg-f-badges'), cb = r(code), bb = r(badges);
    var across = bb.width > 0 && !(bb.left >= cb.right - 1 || bb.top >= cb.bottom - 1 || bb.bottom <= cb.top + 1 || bb.right <= cb.left + 1);
    return { code: code.textContent, across: across, badges: badges.textContent.replace(/\\s+/g, ' ').trim() };
  });
  return { rows: rows, over: document.documentElement.scrollWidth - innerWidth };
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    from test_security_tabs_browser import _package  # (the app runs prepare only with a package installed)

    with running_app(_package(), quiet=True, prepare=PREPARE) as (base, slug, _pk), Browser() as b:
        yield b, base, slug


@pytest.mark.parametrize("width", [320, 375, 520, 768, 1100])
def test_the_badges_of_a_fault_never_cover_its_code(app, width):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/security?tab=diagnosis", width, 900, 1, settle=0.8)
    got = json.loads(b.run(MEASURE))
    assert len(got["rows"]) == 3, got
    assert not [x for x in got["rows"] if x["across"]], ("a badge covers the code", got)
    assert got["over"] <= 0, ("nothing sticks out of the page", got)
    by_code = {x["code"]: x["badges"] for x in got["rows"]}
    assert "Plugin code" in by_code["B1630-02"] and "OBDex" not in by_code["P0420"], (
        got
    )  # (only a text from the plugin gets a badge, and it does not name the plugin)
