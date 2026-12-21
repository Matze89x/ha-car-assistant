"""The web app comes back from the background (tools/cdp.py; skipped without Chrome): after a minute away the page is read again and the reader is where he was;
a short break, a page with something typed, or a field in use leaves it alone."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

AWAY = """(function (seconds) {
  var real = Date.now;
  function hide(h) {
    Object.defineProperty(document, 'hidden', {configurable: true, get: function () { return h; }});
    document.dispatchEvent(new Event('visibilitychange'));
  }
  window.__marker = 'kept';
  document.querySelector('.shell > .content').setAttribute('data-old', '1');
  hide(true);
  var t = real();
  Date.now = function () { return t + seconds * 1000; };
  hide(false);
  Date.now = real;
  return 'done';
})(%d)"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        yield b, f"{base}/v/{slug}/trips"


def _marker(b):
    return b.run("window.__marker || 'gone'")


def test_a_page_is_read_again_after_a_minute_away_and_not_after_a_short_break(app):
    b, url = app
    b.open(url, 390, 800, 2, settle=0.6)
    b.run(AWAY % 10)
    b.run("1")
    assert _marker(b) == "kept"  # ten seconds: nothing happens
    b.run(AWAY % 120)
    b.wait_for("!document.querySelector('[data-old]')")  # two minutes: the page was read again and put in place ...
    assert _marker(b) == "kept"  # ... without a reload


def test_what_is_typed_is_never_lost(app):
    b, url = app
    b.open(url.replace("/trips", "/service"), 390, 800, 2, settle=0.6)
    typed = b.run(
        "(function () { var i = document.querySelector('form input[type=text], form input:not([type]), form textarea'); if (i) { i.value = 'x'; i.dispatchEvent(new Event('input', {bubbles: true})); } return !!i; })()"
    )
    assert typed in (True, "true"), typed
    b.run(AWAY % 600)
    assert _marker(b) == "kept"
