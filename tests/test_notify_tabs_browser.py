"""Settings > User > Notifications: paging through the car tabs must not move the content. The first line of EVERY panel starts at the same height under the tab
bar (the car panels began with a hint that had 6 px above it, the last tab's hint had none: the content jumped 4 px up when the last tab was opened).
Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

HINT = '<p class="hint {cls}">Example hint line</p>'
ROW = '<label class="nm-row sw-row"><span class="nm-t">Example message</span><span class="switch"><input type="checkbox"><span></span></span></label>'
PANELS = (
    f'<div class="nm-panel" data-panel="a">{HINT.format(cls="nm-later")}{ROW}{ROW}</div>'  # a car that cannot tell everything yet: the hint first
    f'<div class="nm-panel" data-panel="b" hidden>{ROW}{ROW}{ROW}</div>'  # a car that tells everything: no hint
    f'<div class="nm-panel" data-panel="c" hidden>{HINT.format(cls="nm-new-hint")}{ROW}{ROW}{ROW}{ROW}</div>'  # the cars added later
)
MEASURE = """JSON.stringify([].map.call(document.querySelectorAll('.nm-panel'), function (p) {
  document.querySelectorAll('.nm-panel').forEach(function (q) { q.hidden = q !== p; });
  var bar = document.querySelector('.nm-tabs').getBoundingClientRect(), first = p.firstElementChild.getBoundingClientRect();
  return Math.round((first.top - bar.bottom) * 10) / 10;
}))"""


@pytest.mark.parametrize("width", [393, 1100])
def test_every_panel_of_the_notification_tabs_starts_at_the_same_height(tmp_path, width):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(
        encoding="utf-8"
    )  # the tokens first, as on the page
    page = tmp_path / "notify.html"
    page.write_text(
        f'<!doctype html><meta charset="utf-8"><style>{css}</style><div style="padding:16px"><div class="card"><div class="sub-card">'
        '<nav class="seg-tabs nm-tabs"><a class="on">Example Car</a><a>More cars</a></nav>'
        f'<div id="nm-panels">{PANELS}</div></div></div></div>'
    )
    with Browser() as b:
        b.open(page.as_uri(), width, 800, 1, settle=0.3)
        gaps = json.loads(b.run(MEASURE))
    assert len(gaps) == 3 and max(gaps) - min(gaps) < 0.6, gaps  # the distance bar -> first line is the same in all three panels
