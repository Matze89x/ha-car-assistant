"""The two tabs of the search place (the station search) before anything is chosen: not an empty bar and not green - both have the shape of the lit tab in a GREY tone
(a flat surface like a field, with a fine edge); the lit one stays green. Dark and light design. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

PAGE = (
    '<!doctype html><html data-theme="{scheme}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style>'
    '<body><main><div class="card"><nav class="seg-tabs idle" id="idle"><a>One</a><a>Two</a></nav>'
    '<nav class="seg-tabs" id="lit"><a class="on">One</a><a>Two</a></nav></div></main></body></html>'
)
MEASURE = r"""JSON.stringify(['#idle', '#lit'].map(function (id) {
  var a = document.querySelectorAll(id + ' a');
  function rgba(e, p) { var m = getComputedStyle(e)[p].match(/[\d.]+/g).map(Number); return {r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1}; }
  return {first: rgba(a[0], 'backgroundColor'), second: rgba(a[1], 'backgroundColor'), text: rgba(a[0], 'color')};
}))"""


def _grey(c, spread=15):
    return max(c["r"], c["g"], c["b"]) - min(c["r"], c["g"], c["b"]) <= spread  # a grey tone: the three channels (almost) equal


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_tabs_before_a_choice_are_grey_both_and_the_lit_one_is_green(tmp_path, scheme):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    if scheme == "light":
        css += (STATIC / "themes" / "light.css").read_text(encoding="utf-8")
    page = tmp_path / f"idle-{scheme}.html"
    page.write_text(PAGE.format(css=css, scheme=scheme))
    with Browser() as b:
        b.open(page.as_uri(), 600, 300, 1, settle=0.3)
        idle, lit = json.loads(b.run(MEASURE))
    for tab in (idle["first"], idle["second"]):  # BOTH tabs: a visible background in a grey tone
        assert tab["a"] >= 0.1 and _grey(tab), idle
    assert idle["first"] == idle["second"], idle  # the same for both
    assert _grey(idle["text"]), idle  # the label is grey too, not green
    assert lit["first"]["g"] > lit["first"]["r"] and lit["first"]["g"] > lit["first"]["b"], lit  # the lit tab is green
    assert lit["second"]["a"] == 0, lit  # and the other tab of a lit bar stays flat
