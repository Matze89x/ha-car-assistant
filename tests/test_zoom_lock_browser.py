"""Zoom in a real browser: a phone-sized Chrome with touch, a real pinch gesture. Needs Chrome (tools/cdp.py); skipped without one.

The pages stay at 100 % until a person allows zoom: the pinch does nothing. The switch under Settings -> User works at once (no reload), the server keeps it, and an
instant page change (softnav.js) brings the state of the next page along - in both directions (another device may have changed the choice meanwhile)."""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

STATE = """JSON.stringify({meta: document.querySelector('meta[name=viewport]').content, nozoom: document.body.hasAttribute('data-nozoom'),
  touch: getComputedStyle(document.body).touchAction, scale: window.visualViewport.scale})"""
GO = "window.__marker = %d; Array.from(document.querySelectorAll('a')).find(function (a) { return a.pathname.endsWith('%s'); }).click(); true"


def _until(check, what, seconds=20):
    """Waits until ``check()`` holds. The page may be in the middle of a navigation: a script that cannot run yet counts as "not yet"."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            if check():
                return
        except RuntimeError:
            pass
        time.sleep(0.2)
    raise AssertionError(f"timed out: {what}")


def _state(b) -> dict:
    return json.loads(b.run(STATE))


def _open(b, url):
    b.call("Page.navigate", url=url)
    time.sleep(0.4)
    _until(
        lambda: b.run("document.readyState") == "complete" and b.run("!!document.querySelector('input[name=zoom], #tabbar')"),
        "the page is there",
    )
    time.sleep(0.8)  # the scripts


def _pinch(b) -> float:
    """Two fingers spread apart: the scale of the page afterwards (1 = nothing happened)."""
    b.call("Input.synthesizePinchGesture", x=195, y=420, scaleFactor=2.2, relativeSpeed=400, gestureSourceType="touch")
    time.sleep(0.8)
    return _state(b)["scale"]


def _locked(s: dict) -> bool:
    return s["nozoom"] and "user-scalable=no" in s["meta"] and "maximum-scale=1" in s["meta"] and s["touch"] == "pan-x pan-y"


def _free(s: dict) -> bool:
    return not s["nozoom"] and "user-scalable" not in s["meta"] and "maximum-scale" not in s["meta"] and s["touch"] == "auto"


def test_the_pinch_does_nothing_until_a_person_allows_zoom_and_the_switch_works_at_once():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        b.call("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=3, mobile=True)
        b.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        user = f"{base}/settings/user"

        def server_locked() -> bool:
            return 'data-nozoom="1"' in urllib.request.urlopen(user, timeout=20).read().decode()

        def other_device(allow: bool) -> None:  # somebody else (or another tab) saves the switch: this page does not know yet
            data = {"zoom_set": "1", **({"zoom": "1"} if allow else {})}
            urllib.request.urlopen(
                urllib.request.Request(f"{base}/settings/prefs", data=urllib.parse.urlencode(data).encode()), timeout=20
            ).read()

        _open(b, user)  # the default: locked
        assert _locked(_state(b)) and _pinch(b) == pytest.approx(1)

        b.run("document.querySelector('input[name=zoom]').click()")  # the switch: the page follows at once, without a reload
        _until(lambda: _free(_state(b)), "the page is free at once")
        _until(lambda: not server_locked(), "the server keeps the choice")
        if _pinch(b) < 1.5:  # the control: a free page must zoom, or this Chrome cannot synthesize a pinch and the rest proves nothing
            pytest.skip("this Chrome does not zoom on a synthetic pinch")

        _open(b, user)  # a fresh load: the server says the same
        assert _free(_state(b)) and _pinch(b) > 1.5

        _open(b, user)  # back: the switch off locks the page at once
        b.run("document.querySelector('input[name=zoom]').click()")
        _until(lambda: _locked(_state(b)), "the page is locked at once")
        _until(server_locked, "the server keeps the choice")

        other_device(True)  # an instant page change brings the state of the next page along ...
        b.run(GO % (1, "/settings/system"))
        _until(lambda: b.run("location.pathname.endsWith('/settings/system') && window.__marker === 1"), "an instant change to System")
        assert _free(_state(b))
        other_device(False)  # ... in the other direction too, and the pinch really does nothing afterwards
        b.run(GO % (2, "/settings/user"))
        _until(lambda: b.run("location.pathname.endsWith('/settings/user') && window.__marker === 2"), "an instant change to User")
        assert _locked(_state(b)) and _pinch(b) == pytest.approx(1)
