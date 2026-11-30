"""One button looks the same on every surface (dark and light design; needs a real browser, tools/cdp.py; skipped without one). The glass of a button is a gradient of
the text colour at a low strength - on its own see-through, so the same button was darker (and a little purple) in the page header than on a card. The card colour under
the gradient makes the round button of the header, the button on a card and a tab of the search place one and the same thing."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

PAGE = (
    '<!doctype html><html data-theme="{scheme}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}'
    "body {{ background: radial-gradient(circle at 80% 0, rgba(var(--accent-rgb), .35), transparent 60%), var(--bg); }}</style>"  # the header glow behind the round buttons
    '<body><header style="padding:12px"><button class="icon-btn" id="round" aria-label="x"><svg class="ico" width="18" height="18" viewBox="0 0 24 24"><path d="M0 0h24v24H0z"/></svg></button></header>'
    '<main><div class="card"><button class="button small" id="card-btn">Edit</button><nav class="seg-tabs idle" id="bar"><a>One</a><a>Two</a></nav></div></main></body></html>'
)
LOOK = r"""JSON.stringify(['#round', '#card-btn', '#bar a'].map(function (sel) {
  var s = getComputedStyle(document.querySelector(sel));
  return {image: s.backgroundImage, color: s.backgroundColor, edge: s.borderTopColor, shadow: s.boxShadow};
}))"""


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_the_round_button_the_card_button_and_a_tab_look_the_same(tmp_path, scheme):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    if scheme == "light":
        css += (STATIC / "themes" / "light.css").read_text(encoding="utf-8")
    page = tmp_path / f"buttons-{scheme}.html"
    page.write_text(PAGE.format(css=css, scheme=scheme))
    with Browser() as b:
        b.open(page.as_uri(), 600, 300, 1, settle=0.3)
        round_btn, card_btn, tab = json.loads(b.run(LOOK))
    assert round_btn == card_btn == tab, (round_btn, card_btn, tab)
    assert card_btn["image"].count("linear-gradient(") == 2, (
        card_btn
    )  # the glass AND a layer of the card colour under it: what lies behind does not shine through
