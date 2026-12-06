"""The position of the phone for the station search (static/stations.js), tried in a real browser: the search around the phone uses the position the browser gives;
where the browser refuses, or the page may not ask at all (a connection that is not secure - plain http on another host -, a frame that does not allow it: the
Home Assistant panel when it is shown by an address without https), the field for an ADDRESS opens instead and says why; and where the car has no position either, the
bar of the two tabs goes away and the field stands alone. Needs a real browser (tools/cdp.py); skipped without one.

The browser under test is a current Chromium: what the phone would answer (a position, a refusal) is stood in for by a script that runs before the page, so nothing
asks a real position and no station service is asked (the form is caught before it is sent)."""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

POSITION_OK = """(function () {
  window.__asked = 0;
  var geo = { getCurrentPosition: function (ok) { window.__asked += 1; setTimeout(function () { ok({ coords: { latitude: 50.1, longitude: 8.2 } }); }, 10); } };
  Object.defineProperty(navigator, 'geolocation', { get: function () { return geo; }, configurable: true });
})()"""
POSITION_REFUSED = """(function () {
  window.__asked = 0;
  var geo = { getCurrentPosition: function (ok, fail) { window.__asked += 1; setTimeout(function () { fail({ code: 1 }); }, 10); } };
  Object.defineProperty(navigator, 'geolocation', { get: function () { return geo; }, configurable: true });
})()"""
NOT_SECURE = """(function () {  /* plain http on another host: the browser does not let the page ask */
  window.__asked = 0;
  var geo = { getCurrentPosition: function () { window.__asked += 1; } };
  Object.defineProperty(navigator, 'geolocation', { get: function () { return geo; }, configurable: true });
  Object.defineProperty(window, 'isSecureContext', { get: function () { return false; }, configurable: true });
})()"""
FRAME_MAY_NOT_ASK = """(function () {  /* a frame without the permission (allow="geolocation" is missing) */
  window.__asked = 0;
  var geo = { getCurrentPosition: function () { window.__asked += 1; } };
  Object.defineProperty(navigator, 'geolocation', { get: function () { return geo; }, configurable: true });
  Object.defineProperty(document, 'permissionsPolicy', { get: function () { return { allowsFeature: function () { return false; } }; }, configurable: true });
})()"""
CATCH_SUBMIT = """(function () {  /* the search is not sent (the script submits with form.submit(), which fires no event): the test only looks at what would be sent */
  var form = document.getElementById('stform');
  form.submit = function () {
    window.__sent = [document.getElementById('st-lat').value, document.getElementById('st-lon').value, document.getElementById('st-addr-in').value];
  };
})()"""
STATE = """JSON.stringify((function () {
  var msg = document.getElementById('st-msg'), bar = document.getElementById('st-bar'), addr = document.getElementById('st-addr'), me = document.getElementById('st-me');
  var shown = function (el) { return !!el && !el.hidden && el.getClientRects().length > 0; };
  return { addr: shown(addr), bar: shown(bar), msg: shown(msg) ? msg.textContent.trim() : '', meOff: me.classList.contains('off'), asked: window.__asked, sent: window.__sent || null };
})())"""


def _station_page(base, slug):
    return f"{base}/v/{slug}/e/fuel"


def _car_without_position(base):
    """A car the plugin never reported a position for (the demo cars have one): made like the form does; the redirect leads to its pages."""
    data = urllib.parse.urlencode(
        {"name": "Quiet Car", "fuel_type": "diesel", "odometer": "1000", "plate": "B-QU 1", "fuel2_type": ""}
    ).encode()
    with urllib.request.urlopen(urllib.request.Request(f"{base}/vehicles", data=data)) as r:
        return r.geturl().split("/v/")[1].split("/")[0].split("?")[0]


def _try(b, url, stand_in, until=None):
    """Open the page with the stand-in for the phone, press *Around me*, and tell what the page shows afterwards (``until``: what to wait for in the page, where
    the answer of the stand-in comes a moment later - a slow machine must not make the test flaky)."""
    script = b.call("Page.addScriptToEvaluateOnNewDocument", source=stand_in)
    try:
        b.open(url, 390, 900, 1, settle=0.6)
        b.run(CATCH_SUBMIT)
        before = json.loads(b.run(STATE))
        b.run("document.getElementById('st-me').click()")
        if until:
            b.wait_for(until, 15)
        return before, json.loads(b.run(STATE))
    finally:
        b.call("Page.removeScriptToEvaluateOnNewDocument", identifier=script["identifier"])


SENT = "window.__sent"
ANSWERED = "window.__asked > 0 && !document.getElementById('st-msg').hidden"


@pytest.fixture(scope="module")
def pages():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        yield b, _station_page(base, slug), _station_page(base, _car_without_position(base))


def test_the_position_the_browser_gives_is_the_place_of_the_search(pages):
    b, with_pos, _without = pages
    before, after = _try(b, with_pos, POSITION_OK, SENT)
    assert before["bar"] and not before["addr"], "the car has a position: the two tabs, the field waits"
    assert after["asked"] == 1 and after["sent"] == ["50.10000", "8.20000", ""], (
        "the search is sent with the position of the phone",
        after,
    )


def test_a_refused_position_opens_the_address_and_says_so(pages):
    b, with_pos, _without = pages
    _before, after = _try(b, with_pos, POSITION_REFUSED, ANSWERED)
    assert after["asked"] == 1 and after["sent"] is None, after
    assert after["addr"] and after["bar"], "the field opens next to the tabs"
    assert "Allow location access" in after["msg"] and "type an address" in after["msg"], after
    assert not after["meOff"], "the button can be pressed again (after the permission was given)"


@pytest.mark.parametrize("stand_in", [NOT_SECURE, FRAME_MAY_NOT_ASK], ids=["connection-not-secure", "frame-may-not-ask"])
def test_where_the_page_may_not_ask_the_address_is_there_at_once_and_nothing_is_asked(pages, stand_in):
    b, with_pos, _without = pages
    before, after = _try(b, with_pos, stand_in)
    assert before["addr"], ("the field is open before anything is pressed", before)
    assert after["asked"] == 0 and after["sent"] is None, ("the browser is not asked", after)
    assert "cannot be read here" in after["msg"] and "Type an address instead" in after["msg"], after


@pytest.mark.parametrize("stand_in", [NOT_SECURE, FRAME_MAY_NOT_ASK], ids=["connection-not-secure", "frame-may-not-ask"])
def test_a_car_without_a_position_that_may_not_ask_has_the_field_alone(pages, stand_in):
    """Neither the car nor the phone can tell a position: the bar of the two tabs has nothing to offer, the page says it, the address stands there alone."""
    b, _with, without = pages
    script = b.call("Page.addScriptToEvaluateOnNewDocument", source=stand_in)
    try:
        b.open(without, 390, 900, 1, settle=0.6)
        got = json.loads(b.run(STATE))
        text = b.run("document.getElementById('st-nocar').textContent.trim()")
    finally:
        b.call("Page.removeScriptToEvaluateOnNewDocument", identifier=script["identifier"])
    assert got["addr"] and not got["bar"], got
    assert "cannot tell its own here" in text and "type an address" in text, text


def test_a_car_without_a_position_keeps_both_ways_where_the_page_may_ask(pages):
    b, _with, without = pages
    before, after = _try(b, without, POSITION_OK, SENT)
    assert before["bar"] and before["addr"], ("the tabs AND the field: the phone may still tell its position", before)
    assert after["asked"] == 1 and after["sent"] == ["50.10000", "8.20000", ""], after
