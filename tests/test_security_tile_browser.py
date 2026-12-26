"""The Overview of the Security page is a COCKPIT: the words on top in the middle, the car big under them, and left and right of it one small tile per fact the car
reports (locking, alarm system, doors, windows, ignition, messages ...), from 560 px on joined to the car by a short line; the open parts are chips under the words.
The diagnostic scan is its partner (`.sec-pair`): under it, from 1280 px beside it. Nothing sticks out of the page or of a fact tile, and the design rules of every
page (tools/check_ui.py) hold. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

# the first demo car: one door and one window open, unlocked, the alarm system off watch, a scan with four fault codes
STATE = (
    "import sys, datetime; from carassistant import connectors, db, scans\n"
    "shut = dict.fromkeys(('front_left', 'front_right', 'rear_left', 'rear_right'), False)\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    connectors.ingest(conn, vid, {'doors': {**shut, 'front_left': True, 'trunk': False, 'hood': False}, 'windows': {**shut, 'rear_right': True},\n"
    "                                  'locked': False, 'alarm_state': 'disarmed', 'ignition': False, 'warnings': {}}, 'test')\n"
    "    scans.ingest(conn, vid, {'ts': datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),\n"
    "                             'units': [{'id': '7E0', 'name': 'Engine', 'codes': ['P0420', 'P0171', 'P0300', 'P0301']}]}, 'test')\n"
)

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); }, mid = function (e) { var b = r(e); return (b.left + b.right) / 2; }, rd = function (x) { return Math.round(x * 10) / 10; };
  var box = function (e) { var b = r(e); return {left: rd(b.left), right: rd(b.right), top: rd(b.top), bottom: rd(b.bottom), width: rd(b.width)}; };
  var t = document.querySelector('.sec-pair > .sh-cockpit'), s = document.querySelector('.sec-pair > .sh-scan');
  var art = t.querySelector('.sh-art'), car = art.querySelector('.car-top'), title = t.querySelector('.sh-title');
  var facts = [].slice.call(t.querySelectorAll('.sh-fact')), chips = [].slice.call(t.querySelectorAll('.sh-chip'));
  var tops = chips.map(function (c) { return Math.round(r(c).top); });
  var out = function (row) { var b = r(row); return [].slice.call(row.querySelectorAll('small, b, .sh-fact-ic')).filter(function (x) {
    return r(x).left < b.left - 0.5 || r(x).right > b.right + 0.5 || x.scrollWidth > x.clientWidth + 1; })
    .map(function (x) { return [x.textContent, x.scrollWidth, x.clientWidth, rd(b.width)]; }); };
  return {head: box(document.querySelector('.page-head')), tile: box(t), scan: box(s), art: box(art),
    carOff: rd(Math.abs(mid(car) - mid(t))), titleOff: rd(Math.abs(mid(title) - mid(t))), carBelow: r(car).top >= r(title).bottom,
    facts: facts.map(box), sticking: [].concat.apply([], facts.map(out)), lines: facts.filter(function (f) { return getComputedStyle(f, '::after').content !== 'none'; }).length,
    chips: chips.length, oneRow: chips.length ? Math.max.apply(null, tops) - Math.min.apply(null, tops) <= 2 : true,
    codes: s.querySelectorAll('.sh-code').length, over: document.documentElement.scrollWidth - innerWidth,
    rowsLead: [].slice.call(s.querySelectorAll('.sh-code b')).every(function (x) { x.scrollIntoView({block: 'center', behavior: 'instant'});  /* (the page scrolls smoothly on its own) */ var b = r(x);
      var hit = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2); return !!hit && hit.matches('a.sh-tap'); })};
})())"""


@pytest.mark.parametrize(
    ("width", "lang"),
    [(320, "de"), (360, "pl"), (390, "en"), (600, "en"), (768, "de"), (914, "fr"), (1100, "de"), (1280, "de"), (1600, "en")],
)
def test_the_car_stands_in_the_middle_of_its_facts_and_the_diagnosis_is_its_partner(width, lang):
    import urllib.parse
    import urllib.request

    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None, prepare=STATE) as (base, slug, _pk), Browser() as b:
        data = urllib.parse.urlencode({"language": lang}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=data))
        b.open(f"{base}/v/{slug}/security", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        slips = json.loads(b.run(rules))
        assert not slips, (lang, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert got["over"] <= 0, ("nothing sticks out of the page", got)
        assert got["carOff"] <= 1.5 and got["titleOff"] <= 1.5 and got["carBelow"], (
            "the words on top, the car under them, both in the middle",
            got,
        )
        assert len(got["facts"]) >= 6, ("locking, alarm system, doors, windows, ignition, messages", got)
        for n, fact in enumerate(got["facts"]):
            if n % 2 == 0:
                assert fact["right"] <= got["art"]["left"] + 0.5, ("the 1st, 3rd ... stand left of the car", n, got)
            else:
                assert fact["left"] >= got["art"]["right"] - 0.5, ("the 2nd, 4th ... stand right of the car", n, got)
        assert not got["sticking"], ("a label or a value does not fit its fact tile", got["sticking"])
        assert got["lines"] == (len(got["facts"]) if width >= 560 else 0), ("lines to the car from 560 px, none on a phone", got)
        assert got["chips"] == 2 and (width < 560 or got["oneRow"]), ("the two open parts are chips under the words", got)
        assert got["codes"] == 3, ("the first three fault codes, the rest as a number", got)
        assert got["rowsLead"], ("a tap on a fault code of the tile leads to the tab Diagnosis like the rest of the tile", got)
        tile, scan, head = got["tile"], got["scan"], got["head"]
        if width < 1280:  # one under the other, each as wide as the page, one window distance (14 px) between them
            for one in (tile, scan):
                assert abs(one["left"] - head["left"]) <= 1 and abs(one["right"] - head["right"]) <= 1, (
                    "a tile is as wide as the page",
                    got,
                )
            assert 9 <= scan["top"] - tile["bottom"] <= 11, ("one window distance between the two tiles", got)
        else:  # a wide screen: side by side, the pair as wide as the page, both as tall as one another, the car's tile the wider one
            assert abs(tile["left"] - head["left"]) <= 1 and abs(scan["right"] - head["right"]) <= 1, (
                "the pair is as wide as the page",
                got,
            )
            assert abs(tile["top"] - scan["top"]) <= 1 and abs(tile["bottom"] - scan["bottom"]) <= 1, ("as tall as one another", got)
            assert 9 <= scan["left"] - tile["right"] <= 11 and tile["width"] > scan["width"], ("the car first and wider", got)
