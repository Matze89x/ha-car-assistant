"""The sort of the station search (a small tab bar in the head of the card): it always sits at the TOP RIGHT of the head, next to a title of one short word (Tankstellen,
Ladesäulen / Fuel stations, Charging stations) - on a wide screen with symbol AND word, on a phone with the symbol alone (the word stays as the tooltip and for a screen
reader). Nothing runs out of the card, the title keeps its room. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

ICON = '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M0 0h24v24H0z"/></svg>'
PAGE = (
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style><main>'
    '<section class="stn-card card"><div class="card-head"><span class="mi-ic c6">{icon}</span>'
    '<div class="card-ht"><h2>{title}</h2><small>15 km</small></div>'
    '<nav class="seg-tabs sort"><a class="on" title="{first}">{icon}<span>{first}</span></a><a title="{second}">{icon}<span>{second}</span></a></nav></div></section></main>'
)
VARIANTS = {  # the title and the two words of the bar: the fuel search and the charging search, in both languages
    "fuel-de": ("Tankstellen", "Preis", "Entfernung"),
    "charge-de": ("Ladesäulen", "Entfernung", "Leistung"),
    "fuel-en": ("Fuel stations", "Price", "Distance"),
    "charge-en": ("Charging stations", "Distance", "Power"),
}
MEASURE = r"""JSON.stringify((function () {
  var card = document.querySelector('.stn-card').getBoundingClientRect(), bar = document.querySelector('.seg-tabs.sort'), b = bar.getBoundingClientRect();
  var title = document.querySelector('.card-ht').getBoundingClientRect(), h2 = document.querySelector('.card-ht h2').getBoundingClientRect();
  var words = [].map.call(bar.querySelectorAll('a > span'), function (s) { return s.getBoundingClientRect().width; });
  var whole = [].every.call(bar.querySelectorAll('a > span'), function (s) { return s.scrollWidth <= s.clientWidth + 0.5; });
  return {inside: b.left >= card.left - 0.5 && b.right <= card.right + 0.5, scroll: bar.scrollWidth > bar.clientWidth + 0.5, wordsWhole: whole,
          wordWidth: Math.min.apply(null, words), sameRow: b.top < title.bottom && b.bottom > title.top, topRight: card.right - b.right <= 26 && b.top - card.top <= 26,
          titleWidth: h2.width, page: document.documentElement.scrollWidth > innerWidth};
})())"""


@pytest.mark.parametrize("variant", sorted(VARIANTS))
@pytest.mark.parametrize("width", [320, 360, 393, 1100])
def test_the_sort_bar_sits_at_the_top_right_in_every_variant(tmp_path, width, variant):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    title, first, second = VARIANTS[variant]
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    page = tmp_path / f"sort-{variant}-{width}.html"
    page.write_text(PAGE.format(css=css, icon=ICON, title=title, first=first, second=second))
    with Browser() as b:
        b.open(page.as_uri(), width, 700, 1, settle=0.3)
        m = json.loads(b.run(MEASURE))
    assert m["inside"] and not m["scroll"] and not m["page"], m  # nothing cut off, nothing sideways
    assert m["sameRow"] and m["topRight"], m  # at the top right of the head, beside the title - on every width
    assert m["titleWidth"] > 60, m  # the title keeps its room
    if width <= 520:
        assert m["wordWidth"] <= 1.5, m  # a phone: the symbol alone (the word is for the tooltip and a screen reader)
    else:
        assert m["wordsWhole"] and m["wordWidth"] > 20, m  # wide: symbol AND word, every word whole
