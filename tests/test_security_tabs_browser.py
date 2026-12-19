"""The page Security in its three tabs (Overview, Security, Diagnosis) in a real browser: the design rules of every page hold on each tab at phone, tablet and
computer widths with every window of the Diagnosis tab opened (the units, the codes with their explanations, the Archive), nothing sticks out of the page, the steps
of a diagnosis never leave one step alone in a row, the description of a code is as wide as the window that holds it, and the two columns of an opened explanation are
equal. The Diagnosis tab is looked at in both states that have something to show: before a diagnosis was begun (the steps and the tile) and with its result. Needs a
real browser (tools/cdp.py); skipped without one."""

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

OPEN_ALL = "document.querySelectorAll('details.fc-more, details.dg-fault, details.dg-unit, details.dg-foot').forEach(function (d) { d.open = true; }); 1"

DONE = (  # a diagnosis was begun before every scan the demo car has: the result is what the tab shows (scans.phase)
    "import sys; from carassistant import db\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    db.set_setting(conn, f'scan.asked.{vid}', '2026-12-01T00:00:00+00:00|0|scan')\n"
)

CALM = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  var calm = Array.prototype.map.call(document.querySelectorAll('.dg-unit > .empty-state'), function (es) {
    var p = es.querySelector('p'), mid = (r(es.firstElementChild).top + r(p).bottom) / 2, band = es.previousElementSibling || es.parentElement.querySelector('.sub-h'), after = es.nextElementSibling;
    return Math.abs((mid - r(band).bottom) - ((after ? r(after).top : r(es.parentElement).bottom - 1) - mid));
  });
  var more = document.querySelector('.dg-card > .sh-more, .dg-hist + .sh-more'), off = null;
  if (more) { var rg = document.createRange(); rg.selectNodeContents(more); var t = rg.getBoundingClientRect(), c = r(more.closest('.card')); off = Math.abs((t.left + t.right) / 2 - (c.left + c.right) / 2); }
  return {calm: calm, moreOff: off};
})())"""  # the calm sentence of a clean unit (the symbol above it) stands in the middle between the band above it and what is under it; the note "4 older scans" in the middle of its card (docs/design.md, 4f)

MEASURE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  var steps = document.querySelector('.dg-steps'), parts = document.querySelector('.dg-fault[open] .fc-parts'), desc = document.querySelector('.dg-fault[open] .dg-expl > .fc-desc');
  var cols = function (e) { return getComputedStyle(e).gridTemplateColumns.split(' ').filter(function (c) { return c !== 'none'; }).map(parseFloat); };
  var body = desc ? desc.closest('.dg-f-body') : null, bs = body ? getComputedStyle(body) : null;
  return {
    over: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
    steps: steps ? {n: steps.children.length, cols: cols(steps).length} : null,
    descOff: desc ? Math.max(Math.abs(r(desc).left - (r(body).left + parseFloat(bs.paddingLeft))), Math.abs(r(desc).right - (r(body).right - parseFloat(bs.paddingRight)))) : null,
    parts: parts ? cols(parts) : null,
    twoUp: parts ? parts.classList.contains('fc-two') : null,
    units: document.querySelectorAll('.sub-card.dg-unit').length,
    folds: document.querySelectorAll('.dg-card details').length
  };
})())"""


def _package():
    from test_addons import MANIFEST
    from test_commands import SERVICE

    buttons = [
        {"id": "scan", "label": "Scan", "action": "/priv/scan", "command": "scan"},
        {"id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults"},
    ]
    return {**MANIFEST, "id": "scan-demo", "service": SERVICE, "buttons": buttons}


@pytest.mark.parametrize("width", [320, 390, 768, 1000, 1400])
@pytest.mark.parametrize(("tab", "state"), [("", "ready"), ("security", "ready"), ("diagnosis", "ready"), ("diagnosis", "done")])
def test_every_tab_of_the_security_page_keeps_the_design_rules_and_its_columns(tab, state, width):
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with (
        running_app(_package(), quiet=True, prepare=DONE if state == "done" else None) as (base, slug, _pk),
        Browser() as b,
    ):
        b.open(f"{base}/v/{slug}/security?tab={tab}", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        if tab == "diagnosis" and state == "done":  # (as the person sees it: the data of the units open)
            b.run(
                "document.querySelectorAll('.dg-unit.dg-clean').forEach(function (d) { d.open = true; })"
            )  # (a clean unit is folded until the person opens it)
            calm = json.loads(b.run(CALM))
            assert calm["calm"] and max(calm["calm"]) <= 1.5, ("the calm sentence of a clean unit stands in the middle of its window", calm)
            assert calm["moreOff"] is None or calm["moreOff"] <= 1.5, ("the note about the older scans stands in the middle", calm)
        b.run(OPEN_ALL)
        slips = json.loads(b.run(rules))
        assert not slips, (tab, state, width, slips)  # the design rules of every page
        got = json.loads(b.run(MEASURE))
        assert got["over"] == 0, ("nothing sticks out of the page", got)
        if tab != "diagnosis":
            return
        if state == "ready":
            steps = got["steps"]
            assert steps and steps["n"] == 4, ("the steps stand on top and show four steps (the plug-in can clear)", got)
            assert steps["cols"] == 1 or steps["n"] % steps["cols"] == 0, ("no step stands alone in a row", got)
            assert got["units"] == 0 and got["folds"] == 0, (
                "nothing of the old scan is passed off as the state of the car; nothing folds",
                got,
            )
            return
        assert got["steps"] is None and got["units"] >= 4, ("the result has no steps and a window for every control unit", got)
        assert got["descOff"] is not None and got["descOff"] <= 1.5, ("the description is as wide as the window that holds it", got)
        if width >= 900:
            assert got["twoUp"] and len(got["parts"]) == 2 and abs(got["parts"][0] - got["parts"][1]) <= 1.5, ("two equal columns", got)
        else:
            assert len(got["parts"]) == 1, ("one column below 900 px", got)


# ------------------------------------------------------------------------------------ while the plug-in says how far the diagnosis is (scans.put_state)

WAIT_UNITS = [
    {"id": "7E0", "name": "Engine", "state": "read", "codes": 4},
    {"id": "7E1", "name": "Transmission", "state": "read", "codes": 1},
    {"id": "7E2", "name": "Climate", "state": "read", "codes": 0},
    {"id": "7E3", "name": "A rather long name of a control unit that goes on and on", "state": "read", "codes": 12},
    {"id": "7E4", "name": "Brakes", "state": "failed"},
    {"id": "7E5", "name": "Instruments", "state": "reading"},
]
WAIT_STATES = {  # what the plug-in says a moment after the person began the diagnosis
    "clock": {"state": "waiting", "expected_in_s": 90, "interval_s": 120},
    "reading": {"state": "reading", "phase": "dtc", "n": "5/11", "units": WAIT_UNITS},
    "ended": {"state": "refused"},  # (the longest of the four ends)
}
BEGUN = (  # the diagnosis was begun now (the request is written down) and the plug-in has said ``__SAID__`` since
    "import sys; from carassistant import db, scans\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    scans.ask(conn, vid, 'scan')\n"
    "    scans.put_state(conn, vid, __SAID__)\n"
)

WAITING = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  var clock = document.querySelector('b.dg-clock'), ring = clock ? clock.closest('.sh-ring') : null, rows = Array.prototype.slice.call(document.querySelectorAll('.dg-now .dg-row'));
  var out = {over: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth), clock: null, rows: [], tile: null, steps: !!document.querySelector('.dg-steps'),
             spin: !!document.querySelector('.sh-spin'), act: document.querySelectorAll('.sh-do button, .sh-do a').length};
  if (clock) {
    var c = r(clock), g = r(ring.querySelector('svg'));
    out.clock = {text: clock.textContent, inside: c.left >= g.left - 0.5 && c.right <= g.right + 0.5 && c.top >= g.top - 0.5 && c.bottom <= g.bottom + 0.5,
                 off: Math.hypot((c.left + c.right) / 2 - (g.left + g.right) / 2, (c.top + c.bottom) / 2 - (g.top + g.bottom) / 2), size: getComputedStyle(clock).fontSize};
  }
  rows.forEach(function (row) {
    var t = row.querySelector('.sh-li-t'), b = row.querySelector('.badge'), i = row.querySelector('svg'), rr = r(row);
    out.rows.push({
      fits: row.scrollWidth <= row.clientWidth + 1 && t.scrollWidth <= t.clientWidth + 1,
      text: t.textContent.trim(), badge: b ? b.textContent.trim() : null,
      badgeRight: b ? Math.round((rr.right - r(b).right) * 10) / 10 : null, badgeClear: b ? (r(t).right <= r(b).left + 0.5 || r(b).top >= r(t).bottom - 0.5) : true,  /* beside the name - or, when there is no room, under it */
      iconLeft: Math.round((r(i).left - rr.left) * 10) / 10, titleLeft: Math.round((r(t).left - rr.left) * 10) / 10,
      height: Math.round(rr.height * 10) / 10
    });
  });
  var t = document.querySelector('section.card.sh');
  if (t) { var tr = r(t); out.tile = {h: Math.round(tr.height), w: Math.round(tr.width), kids: Array.prototype.every.call(t.querySelectorAll('.sh-eyebrow, .sh-title, .sh-sub, .sh-do'), function (e) { return e.scrollWidth <= e.clientWidth + 1; })}; }
  return out;
})())"""


@pytest.mark.parametrize(
    ("state", "width", "lang"),
    [(s, w, "en") for s in WAIT_STATES for w in (320, 390, 1000)] + [(s, 320, lang) for s in WAIT_STATES for lang in ("de", "pl")],
)
def test_the_diagnosis_tab_keeps_its_layout_while_the_plugin_says_how_far_it_is(state, width, lang):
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
    with (
        running_app(_package(), quiet=True, prepare=BEGUN.replace("__SAID__", repr(WAIT_STATES[state]))) as (base, slug, _pk),
        Browser() as b,
    ):
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        b.open(f"{base}/v/{slug}/security?tab=diagnosis", width, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        slips = json.loads(b.run(rules))
        assert not slips, (
            state,
            width,
            lang,
            slips,
        )  # the design rules of every page - the distance of the units card to the tile among them
        got = json.loads(b.run(WAITING))
        assert got["over"] == 0, ("nothing sticks out of the page", got)
        assert got["tile"] and got["tile"]["kids"], ("every line of the tile fits its box", got)
        if state == "clock":
            assert got["clock"] and got["clock"]["inside"] and got["clock"]["off"] <= 1.5, (
                "the clock stands in the middle of the ring",
                got,
            )
            assert re.fullmatch(r"\d:\d\d", got["clock"]["text"]) and got["rows"] == [] and got["act"] == 0, (
                "a clock, no list and no button",
                got,
            )
            assert not got["steps"], ("the steps are gone while the diagnosis runs", got)
        elif state == "reading":
            rows = got["rows"]
            assert got["clock"] is None and got["spin"] and got["act"] == 0 and not got["steps"], got
            assert len(rows) == len(WAIT_UNITS), ("a row for every unit the plug-in found", got)
            assert all(row["fits"] and row["badgeClear"] for row in rows), ("no row sticks out and no name runs into its badge", rows)
            assert {row["badgeRight"] for row in rows} == {0.0} or max(row["badgeRight"] for row in rows) - min(
                row["badgeRight"] for row in rows
            ) <= 1.5, (
                "the words of the units stand at the same right edge",
                rows,
            )
            assert max(row["titleLeft"] for row in rows) - min(row["titleLeft"] for row in rows) <= 1.5, (
                "the names start in one column",
                rows,
            )
        else:
            assert got["clock"] is None and not got["spin"] and got["act"] == 1 and got["steps"], (
                "an end: no ring, the button again, the steps above",
                got,
            )
