"""The scan of the vehicle pass (registration.js) and the ENERGY of a car - in a real browser, but without OCR and without a server: the answer of the scan is canned.

* The energy of a car is chosen once and then locked (the tiles are disabled): a certificate that says another one - or a second one the car does not have - only NAMES it.
  Nothing is filled into the tiles and the button that takes the values over does not offer them (there is nothing it could do).
* Every other field that differs is still offered, and the button takes it over - without touching the energy.
* A car whose energy was never chosen (the tiles are open, nothing is chosen) gets the energy from the certificate, marked like any other field.

Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
APP = ROOT / "carassistant" / "app" / "carassistant"

CANNED = {
    "found": ["fuel_type", "fuel2_type", "vin", "make"],
    "fields": {"fuel_type": "petrol", "fuel2_type": "lpg", "vin": "WAB1234567890", "make": "Newmake"},
    "unsure": [],
    "inspection": "",
}
SETTLED = (
    "document.querySelector('[data-reg-note]') && !document.querySelector('[data-reg-note]').hidden"
    " && !document.querySelector('[data-reg-note]').classList.contains('busy')"
)
READ = """JSON.stringify((function () {
  var f = document.getElementById('vform');
  var tile = function (name) { var r = f.querySelector('input[name="' + name + '"]:checked'); return r && r.nextElementSibling ? r.nextElementSibling.className : null; };
  return {
    first: f.elements['fuel_type'].value, second: f.elements['fuel2_type'].value,
    firstChecked: !!f.querySelector('input[name="fuel_type"]:checked'), secondChecked: !!f.querySelector('input[name="fuel2_type"]:checked'),
    vin: f.elements['vin'].value, make: f.elements['make'].value,
    marked: [].map.call(document.querySelectorAll('.scan-hit'), function (e) { return e.name || e.className; }),
    tileMarks: [tile('fuel_type'), tile('fuel2_type')],
    disabled: f.querySelectorAll('input[name^="fuel"]:disabled').length,
    note: document.querySelector('[data-reg-note]').textContent, apply: !document.querySelector('[data-reg-apply]').hidden
  };
})())"""


def _page(js: str, locked: bool, canned: dict = CANNED) -> str:
    """The pieces of the form of the vehicle pass that the script touches, as templates/vehicle_form.html writes them: the tiles of a locked car are disabled and carry
    what the car has (petrol, no second energy); an open car has nothing chosen."""
    dis = " disabled" if locked else ""

    def radio(name: str, value: str, checked: bool) -> str:
        return f'<label class="sp"><input type="radio" name="{name}" value="{value}"{" checked" if checked else ""}{dis}><span>{value or "none"}</span></label>'

    if locked:  # the compact card: ONE disabled, checked radio per energy (the choice it was made from is not offered again)
        firsts, seconds = radio("fuel_type", "petrol", True), radio("fuel2_type", "", True)
    else:
        firsts = "".join(radio("fuel_type", v, False) for v in ("petrol", "diesel"))
        seconds = radio("fuel2_type", "", False) + "".join(radio("fuel2_type", v, False) for v in ("lpg", "electric"))
    answer = json.dumps(canned)
    return (
        '<!doctype html><meta charset="utf-8">'
        '<div data-regscan="/scan" data-t-ok="filled {n}" data-t-same="same" data-t-diff="differs: {list} - not changed" data-t-applied="applied" data-t-none="nothing"'
        ' data-t-busy="busy" data-t-err="error" data-t-unsure="unsure">'
        '<p data-reg-note hidden></p><button type="button" data-reg-apply hidden>apply</button>'
        '<button type="button" data-reg-btn="file">file</button><input type="file" data-reg-file="file" hidden></div>'
        '<form id="vform">'
        '<label>Make<input name="make" value="Oldmake"></label><label>VIN<input name="vin" value=""></label>'
        f'<div class="tf-field"><span class="tf-l">First energy *</span>{firsts}</div>'
        f'<div class="tf-field"><span class="tf-l">Second energy *</span>{seconds}</div></form>'
        f"<script>window.fetch = function () {{ return Promise.resolve({{ok: true, json: function () {{ return Promise.resolve({answer}); }}}}); }};</script>"
        f"<script>{js}</script>"
    )


@contextmanager
def _scanned(tmp_path, locked: bool, canned: dict = CANNED):
    """Opens the page, lets a certificate be read (a PDF: nothing is scaled; the answer of the scan is canned) and yields the browser and what the form says afterwards."""
    from cdp import Browser, find_chrome, upload_script

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    page = tmp_path / "scan.html"
    page.write_text(_page((APP / "static" / "registration.js").read_text(encoding="utf-8"), locked, canned))
    with Browser() as b:
        b.open(page.as_uri(), 600, 500, 1, settle=0.3)
        b.run(upload_script('[data-reg-file="file"]', b"%PDF-1.4 a made-up certificate", "certificate.pdf", "application/pdf"))
        b.wait_for(SETTLED, seconds=10)
        yield b, json.loads(b.run(READ))


def test_a_locked_energy_is_only_named_and_nothing_is_offered_for_it(tmp_path):
    says_diesel = {
        "found": ["fuel_type", "fuel2_type", "vin"],
        "fields": {**CANNED["fields"], "fuel_type": "diesel"},
        "unsure": [],
        "inspection": "",
    }
    with _scanned(tmp_path, locked=True, canned=says_diesel) as (_b, got):
        assert (got["first"], got["second"]) == (
            "petrol",
            "",
        )  # the car has petrol and no second energy; the certificate says diesel and lpg: nothing moved
        assert (
            got["disabled"] == 2 and got["firstChecked"] and got["secondChecked"]
        )  # (the two tiles are still locked and still show their choice)
        assert "scan-hit" not in got["tileMarks"][0] and "scan-hit" not in got["tileMarks"][1]
        assert got["vin"] == "WAB1234567890" and "vin" in got["marked"]  # the empty field next to them is filled as always
        assert "First energy" in got["note"] and "Second energy" in got["note"] and "not changed" in got["note"]  # both are named ...
        assert got["apply"] is False  # ... and there is nothing the button could take over


def test_the_button_takes_over_the_other_values_and_leaves_the_energy_alone(tmp_path):
    with _scanned(tmp_path, locked=True) as (b, got):  # (the car has a make of its own that the certificate contradicts)
        assert got["apply"] is True and got["make"] == "Oldmake"  # the one value that differs and can be taken over is offered
        b.run("document.querySelector('[data-reg-apply]').click()")
        after = json.loads(b.run(READ))
        assert after["make"] == "Newmake" and after["apply"] is False
        assert (after["first"], after["second"]) == ("petrol", "") and after["disabled"] == 2  # the energy was never part of it


def test_a_car_whose_energy_was_never_chosen_gets_it_from_the_certificate(tmp_path):
    with _scanned(tmp_path, locked=False) as (_b, got):
        assert (got["first"], got["second"]) == ("petrol", "lpg")  # a bi-fuel car: both are filled in ...
        assert "scan-hit" in got["tileMarks"][0] and "scan-hit" in got["tileMarks"][1]  # ... and marked like every other field
        assert got["disabled"] == 0
