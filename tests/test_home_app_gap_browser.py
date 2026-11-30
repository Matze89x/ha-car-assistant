"""Home in the installed web app (iPhone home-screen app): the hero above <main> clears the status bar with its own top padding, so the tiles under it must keep the
distance of a browser. Before, `html.is-app main` added the status bar height a SECOND time (30 px + the safe area of about 47-59 px): a gap of about 100 pt between the range
and the tiles (Chrome in a tab showed 18 px, the web app 89). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

PAGE = (
    '<!doctype html><html class="{cls}" style="{style}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style>'
    '<body><div class="vpage vhome"><div class="vehicle-hero"><h1>Example</h1><div class="range-block">Range</div></div>'
    '<main><div class="wgrid">Tiles</div></main></div></body></html>'
)
MEASURE = """JSON.stringify((function () {
  var hero = document.querySelector('.vehicle-hero'), first = document.querySelector('main > .wgrid');
  return {gap: Math.round(first.getBoundingClientRect().top - hero.getBoundingClientRect().bottom), hero_pad: parseFloat(getComputedStyle(hero).paddingTop)};
})())"""


def _measure(tmp_path, width, cls, safe_top):
    from cdp import Browser

    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    page = tmp_path / f"home-{width}-{cls or 'tab'}.html"
    page.write_text(PAGE.format(cls=cls, style=f"--safe-top:{safe_top}px", css=css))
    with Browser() as b:
        b.open(page.as_uri(), width, 800, 1, settle=0.3)
        return json.loads(b.run(MEASURE))


@pytest.mark.parametrize("safe_top", [47, 59])
def test_the_tiles_under_the_hero_keep_the_distance_of_a_browser_in_the_installed_app(tmp_path, safe_top):
    from cdp import find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    tab = _measure(tmp_path, 393, "", 0)  # a browser tab: no safe area, no installed-app class
    app = _measure(tmp_path, 393, "is-app", safe_top)
    assert tab["gap"] == 18, tab
    assert app["gap"] == tab["gap"], (tab, app)  # not 30 + the status bar a second time
    assert app["hero_pad"] == 30 + safe_top, app  # the hero itself still starts below the status bar
