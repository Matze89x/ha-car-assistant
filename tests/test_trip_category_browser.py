"""The category of a trip in a real browser: a choice with the pencil inside the field, whose window adds, renames and takes off categories by itself. A
built-in keeps its value and only changes its name, in every choice of the page; what was typed into the form behind the window stays; a drive saved with a
category that is deleted keeps it in its field. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

# one category of one's own, and a drive saved with it
PREPARED = (
    "from carassistant import db, tripnames\nwith db.tx() as conn:\n    tripnames.add(conn, 'category', 'Club')\n"
    '    conn.execute("INSERT INTO trips(id, vehicle_id, date, category, source) '
    "SELECT 9002, MIN(id), '2026-01-05', 'Club', 'manual' FROM vehicles\")\n"
)

STATE = """JSON.stringify((function () {
  var sel = document.getElementById('tn-f-category'), btn = document.querySelector('[data-tn-open="tn-f-category"]'), field = btn.closest('.fld');
  var win = document.getElementById('tn-category'), ask = document.getElementById('cdlg'), f = field.getBoundingClientRect(), b = btn.getBoundingClientRect();
  var box = win.getBoundingClientRect(), typed = document.querySelector('#trip-add input[name=start_place]'), was = document.querySelector('input[name=was_category]');
  var pairs = function (s) { return s ? Array.prototype.map.call(s.options, function (o) { return [o.value, o.textContent]; }) : null; };
  return {
    url: location.pathname + location.search, open: win.open, asking: !!(ask && ask.open), message: win.querySelector('.tn-msg').textContent,
    chosen: sel.value, options: pairs(sel), gpx: pairs(document.querySelector('#trip-export select[name=category]')), was: was && was.value,
    names: Array.prototype.map.call(win.querySelectorAll('.tn-list > li'), function (li) { return li.getAttribute('data-name'); }),
    typed: typed && typed.value,
    inField: b.right <= f.right + 0.5 && f.right - b.right < 4 && b.left > f.left && b.top >= f.top - 0.5 && b.bottom <= f.bottom + 0.5,
    fits: document.documentElement.scrollWidth <= window.innerWidth, inside: !win.open || (box.left >= 0 && box.right <= window.innerWidth + 0.5)
  };
})())"""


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


def _rename(b, value: str, name: str) -> None:
    from browser_app import click

    click(b, f'#tn-category li[data-value="{value}"] [data-tn-rename]')
    b.run(f"document.querySelector('#tn-category .tn-edit input').value = {json.dumps(name)}")
    click(b, "#tn-category .tn-edit button:not([data-tn-cancel])")


def _delete(b, value: str) -> None:
    from browser_app import click

    click(b, f'#tn-category li[data-value="{value}"] [data-tn-delete]')
    _wait(b, lambda s: s["asking"])
    click(b, "#cdlg-ok")


def test_the_window_of_the_categories_in_the_new_trip_form():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=PREPARED) as (base, slug, _pk), Browser() as b:
        page = f"/v/{slug}/trips"
        b.open(base + page, 375, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        click(b, '[data-toggle-panel="#trip-add"]')
        b.run("document.querySelector('#trip-add input[name=start_place]').value = 'Typed before'")
        first = _state(b)
        assert first["inField"] and first["fits"], ("the button is built into the field and the page does not scroll sideways", first)
        start = [["private", "Private"], ["business", "Business"], ["commute", "Commute"], ["Club", "Club"]]
        assert first["options"] == start and first["gpx"] == start and first["chosen"] == "private"
        b.drain()

        click(b, '#trip-add [data-tn-open="tn-f-category"]')
        got = _wait(b, lambda s: s["open"])
        assert got["inside"] and got["names"] == ["Private", "Business", "Commute", "Club"], got
        b.run("document.querySelector('#tn-category .tn-add input[name=name]').value = 'Allotment'")
        click(b, "#tn-category .tn-add .fld-act")
        got = _wait(b, lambda s: s["chosen"] == "Allotment")
        assert [v for v, _n in got["options"]] == ["private", "business", "commute", "Allotment", "Club"], ("at its place", got)
        assert got["typed"] == "Typed before" and got["url"] == page and got["gpx"] == got["options"], got

        _rename(b, "private", "Family")
        got = _wait(b, lambda s: s["names"][:1] == ["Family"])
        assert got["options"][0] == ["private", "Family"] and got["gpx"][0] == ["private", "Family"] and got["chosen"] == "Allotment", got

        _rename(b, "Allotment", "Garden")
        got = _wait(b, lambda s: "Garden" in s["names"])
        assert got["chosen"] == "Garden" and ["Garden", "Garden"] in got["options"], got

        _delete(b, "Garden")  # chosen in a form that is not saved yet: the choice goes back to what a new drive is
        got = _wait(b, lambda s: "Garden" not in s["names"] and not s["asking"])
        assert got["chosen"] == "private" and [v for v, _n in got["options"]] == ["private", "business", "commute", "Club"], got

        _delete(b, "private")
        got = _wait(b, lambda s: "Family" not in s["names"] and not s["asking"])
        assert got["chosen"] == "business", got
        for value in ("business", "commute"):
            _delete(b, value)
            _wait(b, lambda s, value=value: value not in [v for v, _n in s["options"]] and not s["asking"])
        early = [e for e in b.drain() if e["kind"] in ("exception", "console", "csp", "failed", "http")]
        assert not early, early
        _delete(b, "Club")
        got = _wait(b, lambda s: s["message"] == "The last category cannot be deleted.")
        assert got["names"] == ["Club"] and got["chosen"] == "Club" and got["typed"] == "Typed before", got

        click(b, "#tn-category .vsw-x")
        _wait(b, lambda s: not s["open"])
        bad = [e for e in b.drain() if e["kind"] in ("exception", "csp")]  # (the refusal itself is a 400, which the browser notes)
        assert not bad, bad


def test_the_category_a_drive_was_saved_with_stays_in_its_field():
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(prepare=PREPARED) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/trips/9002", 900, 900, 1, settle=0.8)
        assert _state(b)["chosen"] == "Club"
        click(b, '[data-tn-open="tn-f-category"]')
        _wait(b, lambda s: s["open"])
        _rename(b, "Club", "Sports club")  # the drives are renamed, the untouched field stays untouched
        got = _wait(b, lambda s: s["chosen"] == "Sports club")
        assert got["was"] == "Sports club", got
        b.run("document.getElementById('tn-f-category').value = 'commute'")  # another one is chosen, nothing saved yet
        _delete(b, "Sports club")
        got = _wait(b, lambda s: "Sports club" not in s["names"] and not s["asking"])
        assert got["chosen"] == "commute" and ["Sports club", "Sports club"] in got["options"], ("it can still be chosen back", got)
        click(b, "#tn-category .vsw-x")
        b.run("document.getElementById('tn-f-category').value = 'Sports club'")
        click(b, "#trip-when .form-bar .primary")
        end = time.monotonic() + 8
        while "ok=" not in b.run("location.search") and b.run("!!document.querySelector('.flash.err')") is False and time.monotonic() < end:
            time.sleep(0.15)
        time.sleep(0.5)
        got = _state(b)
        assert got["chosen"] == "Sports club" and not b.run("!!document.querySelector('.flash.err')"), got
