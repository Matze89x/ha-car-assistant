"""The energy group of the vehicle passport asks only for what the chosen fuel has: a tank for everything but an electric car, the battery for an electric car and a hybrid,
the plugs for an electric car - and for a car that has electricity as its SECOND energy, a plug-in hybrid (nobody is asked for the litres of a tank that an electric car does not have). The radios of the fuel sit in another group than the fields: the
rule reads the choice with :has() on <main>. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

FUELS = ("petrol", "diesel", "lpg", "cng", "hybrid", "electric")
PAGE = (
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style><main>'
    '<details class="card fgroup" open><summary>Vehicle</summary><div class="grid"><div class="tf-field wide">{radios}</div>'
    '<div class="tf-field wide"><label><input type="radio" name="fuel2_type" value="" checked>none</label><label><input type="radio" name="fuel2_type" value="electric">electric</label></div></div></details>'
    '<details class="card fgroup" open><summary>Energy</summary><div class="grid">'
    '<label class="vf-tank">Tank<input name="tank_l"></label><label class="vf-battery">Battery<input name="battery_kwh"></label>'
    '<label class="vf-plug">AC<select name="plug_ac"><option>-</option></select></label><label class="vf-plug">DC<select name="plug_dc"><option>-</option></select></label>'
    '<label class="wide">12 V<input name="battery"></label></div></details></main>'
)
MEASURE = """(function (fuel, second) {
  var r = document.querySelector('input[name="fuel_type"][value="' + fuel + '"]'); r.checked = true;
  document.querySelector('input[name="fuel2_type"][value="' + second + '"]').checked = true;
  var shown = function (sel) { return [].map.call(document.querySelectorAll(sel), function (e) { return getComputedStyle(e).display !== 'none'; }); };
  return JSON.stringify({tank: shown('.vf-tank'), battery: shown('.vf-battery'), plugs: shown('.vf-plug'), twelve: shown('label.wide')});
})"""


@pytest.mark.parametrize(
    ("fuel", "second", "tank", "battery", "plugs"),
    [
        ("petrol", "", True, False, False),
        ("diesel", "", True, False, False),
        ("lpg", "", True, False, False),
        ("cng", "", True, False, False),
        ("hybrid", "", True, True, False),
        ("electric", "", False, True, True),
        ("petrol", "electric", True, True, True),  # a plug-in hybrid: electricity as the second energy - tank, battery AND the plugs
        ("diesel", "electric", True, True, True),
        ("hybrid", "electric", True, True, True),
    ],
)
def test_the_energy_group_shows_only_the_fields_of_the_chosen_fuel(tmp_path, fuel, second, tank, battery, plugs):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "app.css").read_text(encoding="utf-8") + (STATIC / "pc-core.css").read_text(encoding="utf-8")
    radios = "".join(
        f'<label><input type="radio" name="fuel_type" value="{f}" {"checked" if f == "petrol" else ""}>{f}</label>' for f in FUELS
    )
    page = tmp_path / "energy.html"
    page.write_text(PAGE.format(css=css, radios=radios))
    with Browser() as b:
        b.open(page.as_uri(), 393, 800, 1, settle=0.3)
        seen = json.loads(b.run(f"({MEASURE})({json.dumps(fuel)}, {json.dumps(second)})"))
    assert seen["tank"] == [tank] and seen["battery"] == [battery] and seen["plugs"] == [plugs, plugs], seen
    assert seen["twelve"] == [True]  # the 12 V battery is every car's
