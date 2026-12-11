"""The settings page of a plugin in a real browser (tools/cdp.py): the days chosen while the log is off wait for its switch, the uninstall button asks with the
name of the plugin and a red button and does nothing on Cancel, and the page fits every screen with the word on the button. Needs Chrome: skipped without it."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PLUGIN = {
    "id": "plug-demo",
    "kind": "plugin",
    "name": "Plug demo",
    "version": "1",
    "settings": [{"key": "a", "label": "Setting A", "type": "text"}],
}


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PLUGIN) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/integrations/{pk}/settings"


def _reloads(b, click, then):
    """Click, then wait until the page was REALLY read again (a marker on the old page is gone) and ``then`` holds. Waiting only for a state that the old page
    already has (a radio that is chosen, a hint that is there) answers before the answer of the server came - and the next click lands on a page that is being
    replaced (a slow machine, the CI)."""
    b.run("window.__old = 1; " + click)
    b.wait_for("!window.__old && document.readyState === 'complete' && (" + then + ")")


def test_the_days_show_only_while_the_log_is_on_and_the_choice_is_kept(page):
    b, url = page
    b.open(url, 390, 1800, 1, settle=1.0)
    shown = "(function () { var d = document.querySelector('.als-days'); return !!d && d.getBoundingClientRect().height > 0 && getComputedStyle(d).visibility !== 'hidden' && !d.closest('[hidden]'); })()"
    assert b.run(shown) is False  # the switch says No: no 1 / 3 / 7 days to see
    _reloads(
        b, "document.querySelector('.addon-log-set input[name=on]').click()", "!!document.querySelector('.als-left')"
    )  # Yes: the page is read again ...
    assert b.run(shown) is True  # ... and the three big tabs are there
    tabs = json.loads(
        b.run(
            "JSON.stringify([...document.querySelectorAll('.als-days .sp span')].map(function (e) { var r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }))"
        )
    )
    assert len(tabs) == 3 and all(w > 90 and h >= 48 for w, h in tabs), tabs  # big tabs across the card
    _reloads(
        b,
        "document.querySelector('.als-days input[value=\"7\"]').click()",
        "document.querySelector('.als-days input:checked').value === '7' && !!document.querySelector('.als-left')",
    )  # a change while it is on goes at once and is saved
    _reloads(
        b, "document.querySelector('.addon-log-set input[name=on]').click()", "!document.querySelector('.als-left')"
    )  # off again (the state stays clean for the next test)
    assert b.run(shown) is False


def test_uninstall_asks_with_the_name_and_a_red_button_and_cancel_changes_nothing(page):
    b, url = page
    b.open(url, 390, 1800, 1, settle=1.0)
    b.run("document.querySelector('.addon-danger button.danger').click()")
    b.wait_for("document.getElementById('cdlg').open")
    got = json.loads(
        b.run(
            "JSON.stringify({title: document.getElementById('cdlg-title').textContent, msg: document.getElementById('cdlg-m').textContent, ok: document.getElementById('cdlg-ok').textContent, red: document.getElementById('cdlg-ok').classList.contains('danger')})"
        )
    )
    assert (
        got["title"] == "Uninstall Plug demo?"
        and got["msg"].startswith("Plug demo is removed from this car for good")
        and got["ok"] == "Uninstall"
        and got["red"]
    )
    b.run("document.querySelector('#cdlg [data-cancel]').click()")
    assert b.run("document.getElementById('cdlg').open") is False
    assert b.run(
        "!!document.querySelector('.addon-danger') && location.pathname.endsWith('/settings')"
    )  # nothing was removed, the page is still the page


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_page_fits_and_the_uninstall_button_keeps_its_word(page, width):
    b, url = page
    b.open(url, width, 1800, 1, settle=1.0)
    got = json.loads(
        b.run(
            """JSON.stringify((function(){var btn=document.querySelector('.addon-danger button.danger'), w=btn.querySelector('span'), c=document.querySelector('.addon-danger').getBoundingClientRect(), r=btn.getBoundingClientRect(),
  days=[].map.call(document.querySelectorAll('.als-days .sp'), function(x){return Math.round(x.getBoundingClientRect().width);});
  return {over: document.documentElement.scrollWidth - innerWidth, word: getComputedStyle(w).display !== 'none', right: Math.round(c.right - r.right), days: days};})())"""
        )
    )
    assert got["over"] <= 0 and got["word"]  # nothing sticks out; the button says what it does, also on a phone
    assert 0 <= got["right"] <= 24  # bottom right of its card
    assert max(got["days"]) < 160  # the three days are small choices, not a field across the card
