"""The sort of the station search (a small tab bar with a symbol AND a word, in the head of the card): every word is written out, nothing runs out of the card, and on a phone
the bar takes a row of its own under the title instead of squeezing it. Needs a real browser (tools/cdp.py); skipped without one."""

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
    '<div class="card-ht"><h2>Ladesäulensuche</h2><small>15 km</small></div>'
    '<nav class="seg-tabs sort"><a class="on">{icon}<span>Entfernung</span></a><a>{icon}<span>Leistung</span></a></nav></div></section></main>'
)
MEASURE = r"""JSON.stringify((function () {
  var card = document.querySelector('.stn-card').getBoundingClientRect(), bar = document.querySelector('.seg-tabs.sort'), b = bar.getBoundingClientRect();
  var title = document.querySelector('.card-ht').getBoundingClientRect();
  var spans = [].map.call(bar.querySelectorAll('a > span'), function (s) { return s.scrollWidth <= s.clientWidth + 0.5; });
  return {inside: b.left >= card.left - 0.5 && b.right <= card.right + 0.5, scroll: bar.scrollWidth > bar.clientWidth + 0.5, wordsWhole: spans.every(Boolean),
          ownRow: b.top >= title.bottom - 0.5, sameRow: b.top < title.bottom, page: document.documentElement.scrollWidth > innerWidth};
})())"""


@pytest.mark.parametrize("width", [320, 360, 393, 1100])
def test_the_sort_bar_fits_and_takes_a_row_of_its_own_on_a_phone(tmp_path, width):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    page = tmp_path / f"sort-{width}.html"
    page.write_text(PAGE.format(css=css, icon=ICON))
    with Browser() as b:
        b.open(page.as_uri(), width, 700, 1, settle=0.3)
        m = json.loads(b.run(MEASURE))
    assert m["inside"] and not m["scroll"] and m["wordsWhole"] and not m["page"], m  # nothing cut off, nothing sideways
    if width <= 520:
        assert m["ownRow"], m  # a phone: a row of its own under the title
    else:
        assert m["sameRow"], m  # wide: at the right of the title
