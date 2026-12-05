"""The details of an insurance (insurer, cover, excess, no-claims class, term, notice ...) show in the form of a fixed cost only while the type says Insurance, the contract of a
leasing, a financing and a rent (provider, number, kilometres, price of an extra kilometre, down and final payment, end) only while it says one of those:
the form decides (CSS :has), no script - for the form of a new entry and for the form that opens on a card. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

STATE = """(function (kind) {
  var form = document.querySelector('#addcard form'), select = form.querySelector('select[name="cost_kind"]');
  document.getElementById('addcard').open = true;
  select.value = kind;
  select.dispatchEvent(new Event('change', {bubbles: true}));
  function shown(el) { var r = el.getBoundingClientRect(); return getComputedStyle(el).display !== 'none' && r.width > 0 && r.height > 0; }
  var names = ['provider', 'cover', 'sf_class', 'annual_km', 'contract_end', 'workshop_tie', 'protected'];
  var contract_names = ['lessor', 'lease_no', 'lease_km', 'excess_km_price', 'down_payment', 'final_payment', 'lease_end'];
  return JSON.stringify({
    kind: select.value,
    fields: names.map(function (n) { var el = form.querySelector('[name="' + n + '"]'); return shown(el.closest('label, .sw-row, .wide') || el); }),
    head: shown(form.querySelector('.fx-insurance > .sub-h')),
    contract: contract_names.map(function (n) { var el = form.querySelector('[name="' + n + '"]'); return shown(el.closest('label, .sw-row, .wide') || el); }),
    contract_head: shown(form.querySelector('.fx-contract > .sub-h')),
    always: shown(form.querySelector('[name="cost"]')) && shown(form.querySelector('[name="start_date"]')),
    over: document.documentElement.scrollWidth - innerWidth
  });
})"""


@pytest.mark.parametrize("width", [375, 1200])
def test_the_insurance_details_show_only_for_an_insurance(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/e/fixed", width, 1400, 1, settle=1.0)
        for kind in ("insurance", "parking", "leasing", "tax", "rent", "finance", "insurance"):
            got = json.loads(b.run(f"({STATE})({json.dumps(kind)})"))
            assert got["kind"] == kind and got["always"] and got["over"] <= 0, got
            wanted = kind == "insurance"
            assert got["head"] == wanted and got["fields"] == [wanted] * 7, (kind, got)
            contract = kind in ("leasing", "finance", "rent")  # the contract of a leasing, a financing, a rent: a block of its own
            assert got["contract_head"] == contract and got["contract"] == [contract] * 7, (kind, got)
