"""The window of the drivers in a real browser (the categories: test_trip_category_browser.py): the button sits inside the field at its right edge, the window adds, renames and takes off names by
itself, what was typed into the trip form behind it stays, the new name is chosen, and everything fits a small phone. Needs a real browser (tools/cdp.py);
skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

STATE = """JSON.stringify((function () {
  var sel = document.getElementById('tn-f-driver'), btn = document.querySelector('[data-tn-open="tn-f-driver"]'), field = btn.closest('.fld');
  var win = document.getElementById('tn-driver'), ask = document.getElementById('cdlg'), f = field.getBoundingClientRect(), b = btn.getBoundingClientRect();
  var box = win.getBoundingClientRect();
  return {
    url: location.pathname + location.search, open: win.open, asking: !!(ask && ask.open),
    chosen: sel.value, options: Array.prototype.map.call(sel.options, function (o) { return o.value; }),
    names: Array.prototype.map.call(win.querySelectorAll('.tn-list > li'), function (li) { return li.getAttribute('data-name'); }),
    typed: document.querySelector('#trip-add input[name=start_place]').value,
    inField: b.right <= f.right + 0.5 && f.right - b.right < 4 && b.left > f.left && b.top >= f.top - 0.5 && b.bottom <= f.bottom + 0.5,
    fits: document.documentElement.scrollWidth <= window.innerWidth, inside: !win.open || (box.left >= 0 && box.right <= window.innerWidth + 0.5)
  };
})())"""


# the account of the demo data is on the list of drivers like every account; the tests of the window below look at their own names only
NO_ACCOUNT = "    conn.execute(\"DELETE FROM trip_names WHERE name = 'demo'\")\n"

NAMES = "from carassistant import db, tripnames\nwith db.tx() as conn:\n    tripnames.add(conn, 'driver', 'Driver A')\n" + NO_ACCOUNT


def _state(b) -> dict:
    return json.loads(b.run(STATE))


def _wait(b, ok, seconds: float = 8.0) -> dict:
    got = _state(b)
    end = time.monotonic() + seconds
    while not ok(got) and time.monotonic() < end:
        time.sleep(0.15)
        got = _state(b)
    assert ok(got), got
    return got


# a driver as an import or a plugin could leave it (two blanks), on a list entry written with one
BLANKS = (
    "from carassistant import db, tripnames\nwith db.tx() as conn:\n    tripnames.add(conn, 'driver', 'Driver A')\n"
    '    conn.execute("INSERT INTO trips(id, vehicle_id, date, category, driver, source) '
    "SELECT 9000, MIN(id), '2026-01-05', 'private', 'Driver  A', 'manual' FROM vehicles\")\n"
)


def test_a_rename_in_the_window_reaches_a_name_written_with_double_blanks():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=BLANKS) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips/9000", 900, 900, 1, settle=0.8)
        chosen = "document.getElementById('tn-f-driver').value"
        assert b.run(chosen) == "Driver  A"
        click(b, '[data-tn-open="tn-f-driver"]')
        click(b, '#tn-driver li[data-name="Driver A"] [data-tn-rename]')
        b.run("document.querySelector('#tn-driver .tn-edit input').value = 'Driver B'")
        click(b, "#tn-driver .tn-edit button:not([data-tn-cancel])")
        end = time.monotonic() + 8
        while b.run(chosen) != "Driver B" and time.monotonic() < end:
            time.sleep(0.15)
        assert b.run(chosen) == "Driver B", "saving the form now keeps the new name"
        assert b.run("document.querySelector('input[name=was_driver]').value") == "Driver B"


# a drive saved with a driver who is then taken off the list
SAVED = (
    "from carassistant import db, tripnames\nwith db.tx() as conn:\n    tripnames.add(conn, 'driver', 'Driver A')\n    tripnames.add(conn, 'driver', 'Driver X')\n"
    '    conn.execute("INSERT INTO trips(id, vehicle_id, date, category, driver, source) '
    "SELECT 9001, MIN(id), '2026-01-05', 'private', 'Driver X', 'manual' FROM vehicles\")\n" + NO_ACCOUNT
)


def test_the_saved_driver_stays_in_the_field_until_another_one_is_saved():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=SAVED) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips/9001", 900, 900, 1, settle=0.8)
        offered = (
            "JSON.stringify(Array.prototype.map.call(document.getElementById('tn-f-driver').options, function (o) { return o.value; }))"
        )
        b.run("document.getElementById('tn-f-driver').value = 'Driver A'")  # another one is chosen, nothing saved yet
        click(b, '[data-tn-open="tn-f-driver"]')
        click(b, '#tn-driver li[data-name="Driver X"] [data-tn-delete]')
        end = time.monotonic() + 8
        while not b.run("!!(document.getElementById('cdlg') || {}).open") and time.monotonic() < end:
            time.sleep(0.15)
        click(b, "#cdlg-ok")
        while b.run("!!document.querySelector('#tn-driver li[data-name=\\'Driver X\\']')") and time.monotonic() < end:
            time.sleep(0.15)
        assert json.loads(b.run(offered)) == ["", "Driver A", "Driver X"], "what the drive was saved with can still be chosen back"


def test_the_window_in_the_field_adds_renames_and_deletes_without_losing_the_form():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=NAMES) as (base, slug, _pk), Browser() as b:
        page = f"/v/{slug}/trips"
        b.open(base + page, 375, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        click(b, '[data-toggle-panel="#trip-add"]')
        b.run("document.querySelector('#trip-add input[name=start_place]').value = 'Typed before'")
        first = _state(b)
        assert first["inField"] and first["fits"], ("the button is built into the field and the page does not scroll sideways", first)
        assert first["options"] == ["", "Driver A"] and first["chosen"] == ""
        b.drain()

        click(b, '#trip-add [data-tn-open="tn-f-driver"]')
        got = _wait(b, lambda s: s["open"])
        assert got["inside"] and got["names"] == ["Driver A"], got
        air = json.loads(
            b.run(
                "JSON.stringify((function () { var d = document.getElementById('tn-driver'), q = function (s) { return d.querySelector(s); },"
                " r = function (s) { return q(s).getBoundingClientRect(); }, row = q('.tn-list > li');"
                " return {above: r('.hint').top - r('.vsw-head').bottom, below: r('.tn-list > li').top - r('.hint').bottom,"
                " line: parseFloat(getComputedStyle(row).borderTopWidth), foot: d.getBoundingClientRect().bottom - r('.tn-add').bottom}; })())"
            )
        )
        assert air["line"] >= 1, ("the list of names begins with a line", air)
        assert air["above"] <= 11 and air["below"] <= 15 and air["foot"] <= 19, (
            "no more air than the design says around the explanation",
            air,
        )

        b.run("document.querySelector('#tn-driver .tn-add input[name=name]').value = 'Driver B'")
        click(b, "#tn-driver .tn-add .fld-act")
        got = _wait(b, lambda s: "Driver B" in s["names"])
        assert got["open"] and got["chosen"] == "Driver B" and got["typed"] == "Typed before" and got["url"] == page, got

        click(b, '#tn-driver li[data-name="Driver B"] [data-tn-rename]')
        wide = b.run(
            "(function () { var d = document.getElementById('tn-driver'), f = d.querySelector('.tn-edit .fld'), a = d.querySelector('.tn-add .fld'); return f.getBoundingClientRect().right - a.getBoundingClientRect().right; })()"
        )
        assert wide <= 0.5, ("the name being changed stays inside the window", wide)
        b.run("document.querySelector('#tn-driver .tn-edit input').value = 'Driver C'")
        click(b, "#tn-driver .tn-edit button:not([data-tn-cancel])")
        got = _wait(b, lambda s: "Driver C" in s["names"])
        assert (
            got["names"] == ["Driver A", "Driver C"] and got["chosen"] == "Driver C" and got["options"] == ["", "Driver A", "Driver C"]
        ), got

        click(b, '#tn-driver li[data-name="Driver C"] [data-tn-delete]')
        _wait(b, lambda s: s["asking"])
        click(b, "#cdlg-ok")
        got = _wait(b, lambda s: s["names"] == ["Driver A"] and not s["asking"])
        assert got["open"] and got["chosen"] == "Driver C", ("off the list, the field keeps what it has chosen", got)

        click(b, "#tn-driver .vsw-x")
        got = _wait(b, lambda s: not s["open"])
        assert got["typed"] == "Typed before" and got["url"] == page, got
        bad = [e for e in b.drain() if e["kind"] in ("exception", "console", "csp", "failed", "http")]
        assert not bad, bad


# two drives with a driver each, for the choice "who drove"
DRIVEN = (
    "from carassistant import db\nwith db.tx() as conn:\n"
    "    conn.execute(\"UPDATE trips SET driver = CASE WHEN id % 2 = 0 THEN 'Driver A' ELSE 'Driver B' END\")\n"
)


def test_the_choice_of_the_driver_counts_at_once_also_after_an_instant_page_change():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=DRIVEN) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips", 900, 900, 1, settle=0.8)

        def until(script):
            end = time.monotonic() + 8
            while not b.run(script) and time.monotonic() < end:
                time.sleep(0.15)
            assert b.run(script), (script, b.run("location.search"))

        def choose(name):
            until("!!document.querySelector('select[data-who]')")
            b.run(
                "var p = document.getElementById('trip-search'); if (p.hidden) { document.querySelector('[data-toggle-panel=\"#trip-search\"]').click(); }"
            )
            there = f"location.search.indexOf('who={name.replace(' ', '+')}') >= 0 && !!document.querySelector('.tp-who .fld-act')"
            pick = f"var s = document.querySelector('select[data-who]'); if (s) {{ s.value = '{name}'; s.dispatchEvent(new Event('change', {{bubbles: true}})) }}"
            end = time.monotonic() + 8
            while not b.run(there) and time.monotonic() < end:  # (the page's scripts run a moment after the new body stands)
                b.run(pick)
                time.sleep(0.6)
            assert b.run(there), (there, b.run("location.search"))

        b.run("window.__stayed = true")
        click(b, 'a[href$="tab=analysis"]')  # an instant page change: the document stays
        until("location.search.indexOf('tab=analysis') >= 0 && !!document.querySelector('select[data-who]')")
        assert b.run("window.__stayed === true"), "the test is about the instant page change"
        choose("Driver A")
        click(b, ".tp-who .fld-act")  # the cross, again an instant page change
        until("!document.querySelector('.tp-who .fld-act')")
        choose("Driver B")
