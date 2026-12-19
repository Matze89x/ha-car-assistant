"""The sign that changes the car (two arrows: on Home under the car's name, under every page title, in the car card of More) on a real browser.

It is there whenever there are two cars or more and it opens the list of cars - in a browser tab, in an installed app (display mode *standalone*, which Home
Assistant can be itself) and on a device that once opened ``/app/<car>`` in a tab and kept its cookie. It goes away ONLY in the web app of one car: an
installed app (``html.is-app``) that was started at ``/app/<car>`` (``html.car-app``). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# every sign of the page (More and the car card have one more for the other layout, a wide screen or a narrow one): is it on the screen (a real size, not hidden by a rule), and does a tap open the list of cars?
SIGNS = """JSON.stringify((function () {
  var out = [];
  Array.prototype.forEach.call(document.querySelectorAll('.cur-switch'), function (b) {
    var r = b.getBoundingClientRect(), cs = getComputedStyle(b);
    out.push({where: b.parentElement.className, shown: cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 14 && r.height >= 14 && r.right <= innerWidth + 1 && r.left >= -1});
  });
  var cars = document.querySelectorAll('#vsw .vsw-card, #vsw a').length;
  return {signs: out, cars: cars, cls: document.documentElement.className, noSideways: document.documentElement.scrollWidth <= innerWidth + 1};
})())"""

OPEN = """(function () {
  var b = Array.prototype.filter.call(document.querySelectorAll('.cur-switch'), function (x) { return getComputedStyle(x).display !== 'none'; })[0];
  if (!b) { return 'no sign'; }
  b.click();
  return document.getElementById('vsw').open ? 'open' : 'closed';
})()"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        yield b, base, slug


def _tap(b):
    """Tap the sign and wait for the list of cars to open. A tap on a page whose scripts have not run (yet) does nothing, so it is tried again for a short while."""
    end = time.time() + 6
    got = b.run(OPEN)
    while got == "closed" and time.time() < end:
        time.sleep(0.3)
        got = b.run(OPEN)
    return got


def _state(b):
    """What the page was - for the message of a failed assertion (a failure that does not repeat has to tell what it saw)."""
    return b.run(
        "location.pathname + ' ' + document.readyState + ' vsw.open=' + (document.getElementById('vsw') ? document.getElementById('vsw').open : 'none')"
    ), b.drain()[:5]


def _wait(b, js, seconds=30):
    """Wait for the EFFECT (a condition of the page), not for a fixed time. A script that fails while the page is being swapped (no context for a moment)
    is tried again."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            if b.run(f"!!({js})"):
                return
        except RuntimeError:
            pass
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for: {js}")


def _look(b, url, width):
    b.open(url, width, 900, 1, settle=0.8)
    # On a wide screen (1000 px and more) /more is only a way station: more.js sends the tab on to the vehicle passport (/edit) as soon as it has run.
    # Wait for the page that STAYS - loaded to its end (its deferred scripts have run, so a tap is heard) and with the list of cars closed (the page
    # before was left with it open). A fixed time is no answer: on a slow machine the second page arrives long after the first one has "settled", and
    # a tap on a page whose scripts have not run does nothing.
    stays = "/vehicle" if url.endswith("/more") and width >= 1000 else ""
    _wait(
        b,
        f"document.readyState === 'complete' && location.pathname.endsWith('{stays}') && !!document.getElementById('vsw') && !document.getElementById('vsw').open",
    )
    return json.loads(b.run(SIGNS))


@pytest.mark.parametrize("width", [320, 390, 768, 1200])
@pytest.mark.parametrize("path", ["", "/more", "/fuel", "/vehicle"])
def test_the_car_can_be_changed_on_every_page_in_a_browser_tab(app, width, path):
    b, base, slug = app
    got = _look(b, f"{base}/v/{slug}{path}", width)
    assert any(s["shown"] for s in got["signs"]), got
    assert got["cars"] >= 2 and got["noSideways"], got
    assert _tap(b) == "open", _state(b)  # a tap opens the list of cars
    time.sleep(0.2)


@pytest.mark.parametrize("path", ["", "/more", "/fuel"])
def test_an_installed_app_of_all_cars_keeps_the_sign(app, path):
    """Display mode standalone alone (Home Assistant installed as an app, the system's own web app) is NOT the web app of one car."""
    b, base, slug = app
    b.open(f"{base}/v/{slug}{path}", 390, 900, 1, settle=0.6)
    b.run("document.documentElement.classList.add('is-app')")
    time.sleep(0.2)
    got = json.loads(b.run(SIGNS))
    assert any(s["shown"] for s in got["signs"]), got
    assert _tap(b) == "open", _state(b)


@pytest.mark.parametrize("path", ["", "/more", "/fuel"])
def test_a_cookie_left_by_a_tab_does_not_take_the_sign_away(app, path):
    """Somebody opened ``/app/<car>`` in a normal tab (the web-app card of the settings has a link to it): the cookie stays for a year. In a tab - no
    installed app - every car is still there to choose."""
    b, base, slug = app
    b.open(f"{base}/app/{slug}", 390, 900, 1, settle=0.6)  # sets the cookie of the single-car mode
    got = _look(b, f"{base}/v/{slug}{path}", 390)
    assert "car-app" in got["cls"] and "is-app" not in got["cls"], got
    assert any(s["shown"] for s in got["signs"]) and got["cars"] >= 2, got
    assert _tap(b) == "open", _state(b)


def test_only_the_web_app_of_one_car_drops_the_sign(app):
    b, base, slug = app
    b.open(f"{base}/app/{slug}", 390, 900, 1, settle=0.6)
    b.run("document.documentElement.classList.add('is-app')")  # what the display mode does in the installed app
    time.sleep(0.2)
    for path in ("", "/more", "/fuel"):
        b.open(f"{base}/v/{slug}{path}", 390, 900, 1, settle=0.6)
        b.run("document.documentElement.classList.add('is-app')")
        time.sleep(0.2)
        got = json.loads(b.run(SIGNS))
        assert "car-app" in got["cls"], got
        assert not any(s["shown"] for s in got["signs"]), (path, got)  # every car has its own app
    b.open(f"{base}/app-all", 390, 900, 1, settle=0.6)  # (the way back: leave the cookie for the next tests)


CARD = """JSON.stringify((function () {
  var out = [];
  Array.prototype.forEach.call(document.querySelectorAll('.cur-top'), function (c) {
    var r = c.getBoundingClientRect();
    if (!r.width) { return; }  // (the other layout: the More list beside the page is hidden on a phone and the other way round)
    var pass = c.querySelector('.cur-pass').getBoundingClientRect(), name = c.querySelector('.cur-name').getBoundingClientRect(), sw = c.querySelector('.cur-switch');
    var s = sw ? sw.getBoundingClientRect() : null;
    out.push({card: Math.round(r.width), passH: Math.round(pass.height), nameH: Math.round(name.height), inside: !s || (s.right <= r.right + 0.5 && s.left >= r.left - 0.5), txtInside: pass.right <= r.right + 0.5});
  });
  return out;
})())"""


@pytest.mark.parametrize("width", [320, 360, 390, 768, 1000, 1100, 1200, 1440])
def test_the_car_card_of_more_keeps_the_passport_on_one_line_beside_the_sign(app, width):
    """The card of the car (icon, name, *Vehicle passport*, the sign to change the car) is narrow in the More list beside a page (about 280 px) and on a small phone:
    the line under the name does not break into two."""
    b, base, slug = app
    b.open(f"{base}/v/{slug}/vehicle" if width >= 1000 else f"{base}/v/{slug}/more", width, 900, 1, settle=0.8)
    cards = json.loads(b.run(CARD))
    assert cards, width
    for c in cards:
        assert c["passH"] <= 26 and c["nameH"] <= 30, (width, c)  # one line each (a line is 22-24 px high)
        assert c["inside"] and c["txtInside"], (width, c)
