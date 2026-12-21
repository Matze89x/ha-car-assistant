"""The soft tap on an iPhone: a real, invisible system switch lies over every tab of the bottom bar and over the button that tries it. The finger must hit
THAT switch and it must keep its system look - the general look of the checkboxes once shrank it to a 22 px box in a corner, and no iPhone ever tapped."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
MEASURE = """JSON.stringify([...document.querySelectorAll('#tabbar .tab, [data-haptic-test]')].filter(h => h.getBoundingClientRect().width > 0).map(h => {
  h.scrollIntoView({ block: 'center', behavior: 'instant' });
  const s = h.querySelector('input.hx'), a = h.getBoundingClientRect();
  if (!s) { return { test: h.matches('[data-haptic-test]'), missing: true }; }
  const b = s.getBoundingClientRect();
  return { test: h.matches('[data-haptic-test]'), host: [Math.round(a.width), Math.round(a.height)], sw: [Math.round(b.width), Math.round(b.height)],
    look: getComputedStyle(s).appearance, hit: document.elementFromPoint(a.left + a.width / 2, a.top + a.height / 2) === s };
}))"""


def test_the_finger_meets_the_system_switch_over_the_whole_tab_and_button():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, _slug, _pk), Browser() as b:
        b.call("Network.setUserAgentOverride", userAgent=IPHONE, platform="iPhone")
        b.open(f"{base}/settings/user", 390, 844, 1, settle=1.0)
        b.wait_for("document.querySelector('[data-haptic-test] input.hx')", seconds=15)
        time.sleep(0.3)
        got = json.loads(b.run(MEASURE))
        # a try saves NOTHING: the button stands in the form of the personal settings, which saves every change by itself
        b.run(
            "window.__saved = 0; var send = window.caSend; window.caSend = function () { window.__saved++; return send.apply(this, arguments); };"
        )
        b.run("document.querySelector('[data-haptic-test] input.hx').click()")
        time.sleep(0.5)
        assert b.run("window.__saved") == 0 and b.run("document.querySelector('[data-haptic-test]').classList.contains('hx-buzz')")
    assert any(g["test"] for g in got) and len(got) >= 5, got
    for g in got:
        assert not g.get("missing") and g["sw"] == g["host"] and g["look"] != "none" and g["hit"], got
