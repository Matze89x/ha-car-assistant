"""A long list loads its next batch while you scroll - and keeps doing so inside a frame, the way Home Assistant shows the app.

An observer alone did not see the end of a list that was still a screen away inside such a frame: after every batch the list stopped and waited until the person
had scrolled to its very end (and a batch was only 5 cards). The list now looks at where its end is on the screen, fetches ahead of the person, and the count under
it is the number of ENTRIES (the headings between the cards were counted too). Needs a real browser (tools/cdp.py); skipped without one."""

import contextlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

# The page of the list in a frame of its own (an iframe as high as a phone screen), as the add-on shows up in Home Assistant; the script waits until it is loaded.
FRAME = """(async function () {
  document.body.innerHTML = '<iframe id="fr" src="%s" style="position:fixed;left:0;top:0;width:100vw;height:100vh;border:0;pointer-events:none"></iframe>';
  var fr = document.getElementById("fr");
  await new Promise(function (done) { fr.addEventListener("load", function () { setTimeout(done, 1500); }); });
  return true;
})()"""

# What the person sees in the frame: the cards (entries only), the pager's count and whether it still has a next batch.
STATE = """JSON.stringify((function () {
  var w = document.getElementById("fr").contentWindow, d = w.document, nav = d.querySelector("nav.pager");
  var list = d.querySelector(nav ? nav.getAttribute("data-into") : ".rec-grid");
  return {
    cards: list ? list.querySelectorAll(":scope > article").length : -1,
    children: list ? list.children.length : -1,
    more: !!(nav && nav.getAttribute("data-more")),
    count: nav ? nav.querySelector(".pg-count").textContent : "",
    live: !!(nav && nav.classList.contains("live")),
    navTop: nav ? Math.round(nav.getBoundingClientRect().top) : -1,
    height: w.innerHeight
  };
})())"""

SCROLL_ON = """(async function () {  /* the person scrolls on by one screen */
  var w = document.getElementById("fr").contentWindow;
  w.scrollBy(0, w.innerHeight);
  await new Promise(function (done) { setTimeout(done, 600); });
  return true;
})()"""

AHEAD = 600  # the end of the list stays at least this far below the screen while more is coming (the list looks 900 px ahead)

# True once the list has done what it does after a scroll: the end of it lies AHEAD below the screen again, or nothing more is coming. How long a batch needs
# depends on the machine (a busy one answers after the old fixed 600 ms), so the test waits for that state - a list that never fetches ahead never gets there.
SETTLED = """(function () {
  var w = document.getElementById("fr").contentWindow, d = w.document, nav = d.querySelector("nav.pager");
  return !nav || !nav.getAttribute("data-more") || nav.getBoundingClientRect().top - w.innerHeight >= AHEAD_PX;
})()""".replace("AHEAD_PX", str(AHEAD))


def _numbers(text: str) -> tuple[int, int]:
    """The two numbers of "20 of 40 entries" / "20 von 40 Einträgen"."""
    found = re.findall(r"\d+", text)
    return int(found[0]), int(found[1])


@pytest.mark.parametrize(("width", "height"), [(375, 700), (1100, 800)])
def test_a_list_in_a_frame_loads_ahead_of_the_person_and_counts_its_entries(width, height):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}", width, height, 1, settle=0.5)
        b.run(FRAME % f"{base}/v/{slug}/e/fuel")
        b.wait_for(SETTLED, seconds=20)
        state = json.loads(b.run(STATE))
        assert state["live"], state  # the script took the pager over (the Next button is the fallback without it)
        assert state["more"], ("the whole list came at once - the test needs more entries than that", state)
        shown, total = _numbers(state["count"])
        assert shown == state["cards"], ("the count is not the number of entries", state)  # headings between the cards are no entries
        assert state["children"] > state["cards"], ("the list has no headings: the count is not tested against them", state)
        for _ in range(40):  # the person scrolls on, one screen at a time, to the end of the list
            assert state["navTop"] - state["height"] >= AHEAD, ("the end of the list is on the screen: nothing was fetched ahead", state)
            b.run(SCROLL_ON)
            with contextlib.suppress(RuntimeError):  # (the state below says what the list was doing)
                b.wait_for(SETTLED, seconds=20)
            state = json.loads(b.run(STATE))
            assert _numbers(state["count"])[0] == state["cards"], ("the count is not the number of entries", state)
            if not state["more"]:
                break
        assert not state["more"], ("the list stopped before its end", state)
        assert state["cards"] == total, ("not every entry was loaded", state)
        assert _numbers(state["count"]) == (total, total), state
