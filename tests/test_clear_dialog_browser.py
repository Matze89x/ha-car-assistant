"""The warning before the fault memory of a control unit is cleared, in a real browser (docs/design.md, 4f): a tap on *Clear fault memory* opens a window that names the unit and its codes, *Cancel* has the
focus, the button that clears counts 3, 2, 1 before it can be pressed, *Cancel* closes the window and sends nothing, and the button that clears - once it counts no more - sends the form WITH the
confirmation (the page that comes back is the result of the command, not the question again). Needs a real browser (tools/cdp.py); skipped without one."""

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
  var d = document.getElementById('cmdlg');
  if (!d || !d.open) { return {open: false, url: location.pathname + location.search}; }
  var yes = d.querySelector('[data-yes]'), no = d.querySelector('[data-cancel]'), box = d.getBoundingClientRect();
  return {
    open: true, url: location.pathname + location.search,
    title: (d.querySelector('.cmd-h') || {}).textContent, unit: (d.querySelector('.cmd-un') || {}).textContent, codes: d.querySelectorAll('.cmd-codes li').length,
    lines: d.querySelectorAll('.cmd-list li').length, yes: yes ? {text: yes.textContent, disabled: yes.disabled} : null,
    cancelFocused: document.activeElement === no, inside: box.left >= 0 && box.right <= window.innerWidth + 0.5
  };
})())"""


def _state(b) -> dict:
    return json.loads(b.run(STATE))


def _wait(b, ok, seconds: float = 6.0) -> dict:
    """The state of the window once ``ok(state)`` holds (polled), else the last one."""
    got = _state(b)
    end = time.monotonic() + seconds
    while not ok(got) and time.monotonic() < end:
        time.sleep(0.15)
        got = _state(b)
    return got


def test_the_warning_window_counts_three_seconds_cancel_sends_nothing_and_yes_sends_the_confirmation():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import click, running_app
    from test_security_tabs_browser import DONE, _package

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(_package(), quiet=True, prepare=DONE) as (base, slug, _pk), Browser() as b:
        page = f"/v/{slug}/security?tab=diagnosis"
        b.open(base + page, 390, 900, 1, settle=0.8)
        b.run(pagecheck.FONTS_READY)
        assert not _state(b)["open"], "no window until the button is pressed"

        click(b, "form[data-cmd-dialog] button")  # the first control unit with fault codes
        win = _wait(b, lambda s: s["open"])
        assert win["open"], ("a tap opens the warning window", win)
        assert win["unit"] and win["codes"] >= 1 and win["lines"] == 4, ("it names the unit with its codes and says what happens", win)
        assert win["inside"], ("the window stays on the screen", win)
        assert win["cancelFocused"], ("Cancel has the focus, not the button that clears", win)
        assert win["yes"] and win["yes"]["disabled"] and "(" in win["yes"]["text"], (
            "the button that clears counts and cannot be pressed yet",
            win,
        )

        win = _wait(b, lambda s: s["yes"] and not s["yes"]["disabled"], 6.0)
        assert win["yes"] and not win["yes"]["disabled"] and "(" not in win["yes"]["text"], (
            "after the count the button can be pressed",
            win,
        )

        click(b, "#cmdlg [data-cancel]")
        win = _wait(b, lambda s: not s["open"], 3.0)
        assert not win["open"] and win["url"] == page, ("Cancel closes the window and goes nowhere", win)

        click(b, "form[data-cmd-dialog] button")  # asked again: the count begins again
        win = _wait(b, lambda s: s["open"])
        assert win["yes"] and win["yes"]["disabled"], ("the second time it counts again", win)
        _wait(b, lambda s: s["yes"] and not s["yes"]["disabled"], 6.0)
        click(b, "#cmdlg [data-yes]")
        end = time.monotonic() + 8
        while time.monotonic() < end and "/button/clear_faults" not in _state(b)["url"]:
            time.sleep(0.2)
        where = _state(b)["url"]
        assert "/button/clear_faults" in where, ("the form was sent to the command", where)
        assert b.run("document.querySelector('.cmd-q') ? 'question' : 'result'") == "result", (
            "the page that comes back is the result, not the question again"
        )
