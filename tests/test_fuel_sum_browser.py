"""The three numbers of a fill-up on a real browser: two of amount, price per unit and total give the third while they are typed (static/fuelsum.js). What a person
typed is never written over; a worked-out number follows its two and goes with them. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/fuel", 390, 900, 1, settle=1.0)
        b.wait_for("document.querySelector('#fuel-add form.fuel-form')", seconds=15)
        yield b


def _type(b, steps):
    """Type into the form for a new fill-up, one field after the other; the state of the three fields afterwards: [value, worked out?]."""
    script = """(function () {
      var f = document.querySelector('#fuel-add form.fuel-form'); f.reset();
      var names = ['amount', 'price_per_unit', 'price_total'];
      names.forEach(function (n) { var e = f.elements[n]; delete e.dataset.calc; e.classList.remove('scan-hit'); e.value = ''; });
      %s.forEach(function (s) { var e = f.elements[s[0]]; e.value = s[1]; e.dispatchEvent(new Event('input', {bubbles: true})); });
      return JSON.stringify(names.map(function (n) { var e = f.elements[n]; return [e.value, !!e.dataset.calc && e.classList.contains('scan-hit')]; }));
    })()"""
    return json.loads(b.run(script % json.dumps(steps)))


def test_the_third_number_is_worked_out_from_the_other_two(page):
    amount, price, total = _type(page, [["price_total", "64"], ["price_per_unit", "1.6"]])
    assert amount == ["40.00", True] and price == ["1.6", False] and total == ["64", False]
    assert _type(page, [["amount", "40"], ["price_per_unit", "1,6"]])[2] == ["64.00", True]
    assert _type(page, [["amount", "40"], ["price_total", "64"]])[1] == ["1.600", True]
    assert _type(page, [["price_total", "1.200,00"], ["price_per_unit", "1,6"]])[0] == ["750.00", True]  # thousands, as money is read


def test_a_worked_out_number_follows_and_a_typed_one_stays(page):
    start = [["price_total", "64"], ["price_per_unit", "1.6"]]
    assert _type(page, [*start, ["price_total", "80"]])[0] == ["50.00", True]  # a corrected total: the amount follows
    assert _type(page, [*start, ["price_total", ""]])[0] == ["", False]  # the total taken away: nothing to work out from
    assert _type(page, [*start, ["price_total", ""], ["price_total", "80"]])[0] == ["50.00", True]
    amount, price, total = _type(page, [*start, ["amount", "39"]])  # typed over: it is theirs, nothing else moves
    assert amount == ["39", False] and price == ["1.6", False] and total == ["64", False]
    assert _type(page, [*start, ["amount", "39"], ["price_total", "70"]])[0] == ["39", False]
    assert _type(page, [*start, ["amount", ""]])[0] == ["", False]  # deleted: it stays empty while nothing else changes
    assert _type(page, [["price_total", "64"]])[0] == ["", False]  # one number says nothing


def test_a_sum_the_reader_worked_out_is_not_worked_out_a_second_time(page):
    """``receipt.js`` fills the three fields (here by hand, as it does): what agrees with the other two within its rounding stays as it was read."""
    total = page.run("""(function () {
      var f = document.querySelector('#fuel-add form.fuel-form'); f.reset();
      var set = function (n, v, calc) { var e = f.elements[n]; delete e.dataset.calc; e.value = v; if (calc) e.dataset.calc = '1'; };
      set('amount', '10.57'); set('price_per_unit', '6.356'); set('price_total', '67.16', true);
      f.dispatchEvent(new CustomEvent('ca:filled', {bubbles: true}));
      return f.elements.price_total.value;
    })()""")
    assert total == "67.16"


def test_a_worked_out_number_is_still_one_after_a_refused_save(page):
    _type(page, [["price_total", "64"], ["price_per_unit", "1.6"]])
    page.run("""(function () {
      var f = document.querySelector('#fuel-add form.fuel-form'); f.noValidate = true; f.elements.odometer_km.value = 'abc';
      window.__before = 1; f.requestSubmit(); return 1;
    })()""")
    again = "document.querySelector('#fuel-add form.fuel-form')"  # the page that came back, with its scripts run
    page.wait_for(
        f"!window.__before && document.readyState === 'complete' && {again} && {again}.elements.odometer_km.value === 'abc'", seconds=15
    )
    state = json.loads(
        page.run("""(function () {
      var f = document.querySelector('#fuel-add form.fuel-form');
      f.elements.price_total.value = '80'; f.elements.price_total.dispatchEvent(new Event('input', {bubbles: true}));
      return JSON.stringify([f.elements.amount.value, f.elements.price_total.value]);
    })()""")
    )
    assert state == ["50.00", "80"]


def test_it_works_after_a_page_change_without_a_reload(page):
    """The script of the fuel page arrives with the page (static/softnav.js), from a page that does not have it - and only once, also the second time."""
    base = page.run("location.href.split('/fuel')[0]")
    page.open(base, 390, 900, 1, settle=1.0)
    for _round in (1, 2):
        page.run(
            "window.__same = 1; var a = document.createElement('a'); a.href = location.pathname.replace(/[/]$/, '') + '/fuel'; document.querySelector('.shell').appendChild(a); a.click(); 1"
        )
        page.wait_for(
            "window.__same === 1 && document.querySelector('#fuel-add form.fuel-form') && document.querySelector('script[src*=\"fuelsum.js\"]')",
            seconds=15,
        )
        page.wait_for(
            """(function () { var f = document.querySelector('#fuel-add form.fuel-form'); f.reset();
          delete f.elements.amount.dataset.calc; f.elements.price_total.value = '64'; f.elements.price_per_unit.value = '1.6';
          f.elements.price_per_unit.dispatchEvent(new Event('input', {bubbles: true})); return f.elements.amount.value === '40.00'; })()""",
            seconds=15,
        )
        assert page.run("window.__ca.listeners.filter(function (l) { return l[1] === 'ca:filled'; }).length") == 1
        page.run(
            "var b = document.createElement('a'); b.href = location.pathname.replace(/[/]fuel$/, ''); document.querySelector('.shell').appendChild(b); b.click(); 1"
        )
        page.wait_for("window.__same === 1 && !document.querySelector('form.fuel-form')", seconds=15)
