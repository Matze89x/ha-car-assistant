"""Tabs, in the dark and the light design (needs a real browser, tools/cdp.py; skipped without one):

* the two tabs of the search place BEFORE anything is chosen look like the light buttons - the same recipe as ``.button`` (glass gradient on the card colour, a fine edge,
  a light edge on top) in the size of a tab: not an empty bar, not green. The lit tab is green.
* a tab that is not chosen gets a faint tint under the mouse - lighter in the dark design, darker in the light one; the chosen tab does not change.
"""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

PAGE = (
    '<!doctype html><html data-theme="{scheme}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style>'
    '<body><main><div class="card"><nav class="seg-tabs idle" id="idle"><a>One</a><a>Two</a></nav>'
    '<nav class="seg-tabs" id="lit"><a class="on">One</a><a>Two</a></nav><button class="button small" id="btn">Edit</button></div></main></body></html>'
)
LOOK = r"""JSON.stringify((function () {
  function look(e) { var s = getComputedStyle(e); return {image: s.backgroundImage, color: s.backgroundColor, edge: s.borderTopColor, shadow: s.boxShadow}; }
  var tabs = document.querySelectorAll('#idle a'), lit = document.querySelectorAll('#lit a');
  return {tab1: look(tabs[0]), tab2: look(tabs[1]), btn: look(document.getElementById('btn')), on: look(lit[0])};
})())"""
CENTER = "JSON.stringify((function () { var r = document.querySelectorAll('%s')[%d].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })())"
BG = "getComputedStyle(document.querySelectorAll('%s')[%d]).backgroundColor"


def _channels(css_color):
    parts = [float(x) for x in css_color[css_color.index("(") + 1 : css_color.index(")")].replace("/", " ").replace(",", " ").split()]
    return parts if len(parts) == 4 else [*parts, 1.0]


def _open(b, tmp_path, scheme):
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    if scheme == "light":
        css += (STATIC / "themes" / "light.css").read_text(encoding="utf-8")
    page = tmp_path / f"tabs-{scheme}.html"
    page.write_text(PAGE.format(css=css, scheme=scheme))
    b.open(page.as_uri(), 600, 300, 1, settle=0.3)


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_tabs_before_a_choice_look_like_the_light_buttons_and_the_lit_one_is_green(tmp_path, scheme):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with Browser() as b:
        _open(b, tmp_path, scheme)
        got = json.loads(b.run(LOOK))
    for tab in (got["tab1"], got["tab2"]):
        assert tab["image"].count("linear-gradient(") == 2, tab  # the glass of a button on a layer of the card colour ...
        assert tab == got["btn"], (
            tab,
            got["btn"],
        )  # ... and in every detail the button's own: gradient, card colour under it, edge, light edge on top
    r, g, bl, _a = _channels(got["on"]["color"])
    assert g > r and g > bl, got["on"]  # the lit tab is green


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_a_tab_that_is_not_chosen_gets_a_faint_tint_under_the_mouse(tmp_path, scheme):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with Browser() as b:
        _open(b, tmp_path, scheme)
        if not b.run("matchMedia('(hover: hover)').matches"):
            pytest.skip("this browser has no hovering pointer")
        before = _channels(b.run(BG % ("#lit a", 1)))
        x, y = json.loads(b.run(CENTER % ("#lit a", 1)))
        b.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
        time.sleep(0.5)  # (the tint comes in by a short transition)
        after = _channels(b.run(BG % ("#lit a", 1)))
        on_x, on_y = json.loads(b.run(CENTER % ("#lit a", 0)))
        b.call("Input.dispatchMouseEvent", type="mouseMoved", x=on_x, y=on_y)
        time.sleep(0.5)
        chosen = _channels(b.run(BG % ("#lit a", 0)))
    assert before[3] == 0, before  # nothing at rest
    assert 0.03 <= after[3] <= 0.15, after  # faint
    if scheme == "dark":
        assert min(after[:3]) >= 200, after  # the colour of the text (light) over the dark bar: lighter
    else:
        assert max(after[:3]) <= 60, after  # the colour of the text (dark) over the light bar: darker
    assert chosen[1] > chosen[0] and chosen[1] > chosen[2] and chosen[3] > 0.1, chosen  # the chosen tab stays green under the mouse
