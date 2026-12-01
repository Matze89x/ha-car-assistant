"""The warning levels of the SECOND energy (the vehicle passport, group Energy) are asked only of a car that has a second energy - a car with one energy is not asked for
levels of an energy it does not have. The radios of the second energy sit in another group than the fields: the rule reads the choice with :has() on <main>. Needs a real
browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

PAGE = (
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style><main>'
    '<div class="tf-field wide">'
    '<label><input type="radio" name="fuel2_type" value="" checked>none</label><label><input type="radio" name="fuel2_type" value="electric">electric</label>'
    '<label><input type="radio" name="fuel2_type" value="petrol">petrol</label><label><input type="radio" name="fuel2_type" value="lpg">lpg</label></div>'
    '<div class="grid"><label>Yellow<input name="warn_pct"></label><div class="tf-field wide vf-second"><span class="tf-l">Levels</span></div>'
    '<label class="vf-second">Second yellow<input name="warn2_pct"></label><label class="vf-second">Second red<input name="crit2_pct"></label></div></main>'
)
MEASURE = """(function (second) {
  document.querySelector('input[name="fuel2_type"][value="' + second + '"]').checked = true;
  return JSON.stringify({
    levels: [].map.call(document.querySelectorAll('.vf-second'), function (e) { return getComputedStyle(e).display !== 'none'; }),
    first: getComputedStyle(document.querySelector('input[name="warn_pct"]').closest('label')).display !== 'none'
  });
})"""


@pytest.mark.parametrize(("second", "shown"), [("", False), ("electric", True), ("petrol", True), ("lpg", True)])
def test_the_levels_of_the_second_energy_are_asked_only_when_there_is_one(tmp_path, second, shown):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(encoding="utf-8")
    page = tmp_path / "levels.html"
    page.write_text(PAGE.format(css=css))
    with Browser() as b:
        b.open(page.as_uri(), 393, 800, 1, settle=0.3)
        seen = json.loads(b.run(f"({MEASURE})({json.dumps(second)})"))
    assert seen["levels"] == [shown] * 3 and seen["first"] is True, seen  # the levels of the first energy are every car's
