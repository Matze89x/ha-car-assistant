"""The Diagnosis tab follows what the plug-in says while it waits - in a real browser, the real way round: the words of the plug-in go to
``POST /api/v1/vehicles/<id>/scan-state`` of a running app, and the page that is open counts the clock down, swaps in the reading and the control units by itself
(the live poll of static/livepoll.js, ten times as fast here), stops waiting when the plug-in says that nothing will come, and shows the result when the scan
arrives - without anybody touching the page. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import re
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

FAST = "(function () { var every = window.setInterval; window.setInterval = function (f, ms) { return every.call(window, f, ms === 4000 ? 40 : ms); }; })();"
TOKEN = "ca_" + "t" * 43  # (the shape of a token of the app; the plug-in of the test car holds it)
BEGUN = (  # the diagnosis was begun a moment ago, the plug-in has said nothing yet - and it holds the token of its car (the page polls for a car with a live source)
    "import sys; from carassistant import connectors, db, scans\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    f"    connectors.adopt_token(conn, 'scan-demo', vid, {TOKEN!r})\n"
    "    scans.ask(conn, vid, 'scan')\n"
)
TITLE = "(document.querySelector('section.card.sh .sh-title') || {textContent: ''}).textContent"
CLOCK = "(document.querySelector('b.dg-clock') || {textContent: ''}).textContent"


def _package():
    from test_addons import MANIFEST
    from test_commands import SERVICE

    buttons = [
        {"id": "scan", "label": "Scan", "action": "/priv/scan", "command": "scan"},
        {"id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults"},
    ]
    return {**MANIFEST, "id": "scan-demo", "service": SERVICE, "buttons": buttons}


def _post(base: str, vid: int, path: str, body: dict) -> dict:
    request = urllib.request.Request(
        f"{base}/api/v1/vehicles/{vid}/{path}",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as answer:
        return json.loads(answer.read())


def _seconds(text: str) -> int:
    minutes, seconds = text.split(":")
    return int(minutes) * 60 + int(seconds)


def test_the_open_page_follows_the_words_of_the_plugin_from_the_clock_to_the_result():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(_package(), quiet=True, prepare=BEGUN) as (base, slug, _pk), Browser() as b:
        b.call("Page.addScriptToEvaluateOnNewDocument", source=FAST)
        b.open(f"{base}/v/{slug}/security?tab=diagnosis", 900, 900, settle=0.8)
        vid = int(re.search(r"/v/(\d+)/live-state", b.run("document.body.dataset.livePoll")).group(1))
        assert b.run("!!document.querySelector('.sh-spin')") and not b.run("!!document.querySelector('b.dg-clock')"), (
            "the plug-in said nothing: the plain ring"
        )
        assert b.run(f"{TITLE}.trim()") == "Diagnosis running ..."

        # the plug-in says that it waits for the car: the clock appears - and runs down in the browser, without a request
        assert _post(base, vid, "scan-state", {"state": "waiting", "expected_in_s": 90}) == {"ok": True}
        b.wait_for(f"/^\\d:\\d\\d$/.test({CLOCK})", 10)
        assert b.run(TITLE).strip() == "Waiting for the car"
        before, started = _seconds(b.run(CLOCK)), time.time()
        # (a clock that a poll brought in starts to count with the next beat of the browser's timer: how soon depends on the machine - ten seconds are given for a loaded one)
        b.wait_for(f"(function (t) {{ return +t[0] * 60 + +t[1] < {before}; }})({CLOCK}.split(':'))", 10)
        spent = time.time() - started
        assert 1 <= before - _seconds(b.run(CLOCK)) <= spent + 2, (
            "the clock counts down in the browser, second by second",
            before,
            b.run(CLOCK),
            spent,
        )
        _post(base, vid, "scan-state", {"state": "waiting", "expected_in_s": 2})  # (a new word: the clock begins again at the new figure)
        b.wait_for(f"{CLOCK} === '\\u2026'", 10)  # ... and when it is down, it shows dots - it never goes below nought

        # the car took the job: the clock is gone, the step and the units appear as they are found
        _post(
            base,
            vid,
            "scan-state",
            {"state": "reading", "phase": "dtc", "n": "1/3", "units": [{"id": "7E0", "name": "Engine", "state": "read", "codes": 2}]},
        )
        b.wait_for("document.querySelectorAll('.dg-now .dg-row').length === 1", 10)
        assert not b.run("!!document.querySelector('b.dg-clock')") and b.run(TITLE).strip() == "Diagnosis running ..."
        assert "Reading fault codes" in b.run("document.querySelector('section.card.sh .sh-sub').textContent")
        _post(
            base,
            vid,
            "scan-state",
            {
                "state": "reading",
                "phase": "dtc",
                "n": "2/3",
                "units": [
                    {"id": "7E0", "name": "Engine", "state": "read", "codes": 2},
                    {"id": "7E1", "name": "Brakes", "state": "reading"},
                ],
            },
        )
        b.wait_for("document.querySelectorAll('.dg-now .dg-row').length === 2", 10)
        assert b.run(
            "[].map.call(document.querySelectorAll('.dg-now .dg-row'), function (r) { return r.querySelector('.sh-li-t').textContent.trim() + ' ' + r.querySelector('.badge').textContent.trim(); }).join('|')"
        ) == ("Engine 2 codes|Brakes Reading ...")

        # the plug-in says that nothing will come: the page stops waiting at once, says why and offers the button again
        _post(base, vid, "scan-state", {"state": "no_contact"})
        b.wait_for(f"{TITLE}.trim() === 'No contact to the car'", 10)
        assert b.run("document.querySelectorAll('.sh-do button').length") == 1 and not b.run("!!document.querySelector('.sh-spin')")
        assert b.run("!!document.querySelector('.dg-steps')") and not b.run("!!document.querySelector('.dg-now')")

        # the scan arrives after all (the report always ends the wait): the page shows the result
        scan = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), "units": [{"id": "7E0", "name": "Engine", "codes": ["P0420"]}]}
        assert _post(base, vid, "scan", scan)["result"] == "stored"
        b.wait_for("document.querySelectorAll('.sub-card.dg-unit').length === 1", 10)
        assert "fault code" in b.run(TITLE).lower() and not b.run("!!document.querySelector('.sh-spin')")
