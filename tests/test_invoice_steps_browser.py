"""The three steps of a paper in a real browser: on every step Cancel stands at the left and Next (at the end Save) at the right of ONE row - at every width,
nothing sticks out -, the way through works with real clicks (Next, Next, the arrow of the header steps back and keeps the choice), and Cancel asks first.
Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

BAR = """JSON.stringify((function () {
  var bar = document.querySelector('.step-nav');
  if (!bar) { return {bar: false}; }
  var cancel = bar.querySelector('button[form="inv-cancel"]'), main = bar.querySelector('.primary'), r = function (el) { return el.getBoundingClientRect(); };
  var b = r(bar), c = r(cancel), m = r(main), text = function (el) { return el.textContent.trim(); }, dots = document.querySelectorAll('nav.steps i');
  return {
    bar: true, cancel: text(cancel), main: text(main), steps: (document.querySelector('nav.steps span') || {}).textContent || '', dots: dots.length,
    cancelAtLeft: Math.round(c.left - b.left), mainAtRight: Math.round(b.right - m.right), apart: Math.round(m.left - c.right),
    sameRow: Math.abs(c.top - m.top) <= 1 && Math.abs(c.bottom - m.bottom) <= 1, rows: Math.round(b.height),
    over: document.documentElement.scrollWidth - document.documentElement.clientWidth, inside: b.left >= 0 && b.right <= document.documentElement.clientWidth + 1
  };
})())"""

SHOWN = """JSON.stringify((function (names) {
  var form = document.querySelector('main form.grid, main form.tp-form') || document.querySelector('main form[action*="/v/"]'), out = {};
  names.forEach(function (n) {
    var el = form && form.querySelector('[name="' + n + '"]'), box = el && (el.closest('label, .sw-row, .wide') || el), r = box && box.getBoundingClientRect();
    out[n] = !!r && getComputedStyle(box).display !== 'none' && r.width > 0 && r.height > 0;
  });
  var sel = form && form.querySelector('select[name="cost_kind"]');
  out.locked = !!sel && sel.disabled && sel.value, out.hidden = !!form.querySelector('input[type=hidden][name="cost_kind"]');
  return out;
})(%s))"""


def _chrome():
    from cdp import find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")


@pytest.mark.parametrize("width", [320, 375, 1200])
def test_cancel_is_at_the_left_and_next_at_the_right_of_one_row_on_every_step(width):
    import make_screenshots as ms
    from cdp import Browser

    from browser_app import running_app

    _chrome()
    doc = ms.INVOICE_OPEN
    with running_app(None) as (base, slug, _pk), Browser() as b:
        for path, steps, main in (
            (f"/invoices/{doc}", "Step 1 of 3", "Next"),
            (f"/invoices/{doc}/category", "Step 2 of 3", "Next"),
            (f"/service?invoice={doc}", "Step 3 of 3", "Save"),
        ):
            b.open(f"{base}/v/{slug}{path}", width, 1400, 1, settle=1.0)
            got = json.loads(b.run(BAR))
            assert got["bar"] and (got["steps"], got["dots"], got["cancel"], got["main"]) == (steps, 3, "Cancel", main), (path, got)
            assert got["sameRow"] and got["cancelAtLeft"] <= 1 and got["mainAtRight"] <= 1 and got["apart"] > 0, (
                path,
                got,
            )  # Cancel at the left edge, Next at the right
            assert got["over"] <= 0 and got["inside"], (path, got)  # nothing sticks out of the screen


FIT = """JSON.stringify((function () {
  var bar = document.querySelector('.step-nav');
  if (!bar) { return {bar: false}; }
  var b = bar.getBoundingClientRect(), tops = {}, inside = true, names = [], words = [], de = document.documentElement;
  bar.querySelectorAll('button, a.button').forEach(function (el) {
    var r = el.getBoundingClientRect(), span = el.querySelector('span');
    if (r.left < b.left - 0.5 || r.right > b.right + 0.5) { inside = false; }
    tops[Math.round(r.top)] = 1;
    names.push((el.getAttribute('aria-label') || el.textContent).trim());
    words.push(!!span && span.getBoundingClientRect().width > 0);
  });
  return {bar: true, over: bar.scrollWidth - bar.clientWidth, inside: inside, rows: Object.keys(tops).length, names: names, words: words, page: de.scrollWidth - de.clientWidth};
})())"""


@pytest.mark.parametrize("width", [320, 349, 350, 360, 375, 1200])
def test_the_bar_stays_in_its_card_in_german_on_every_step(width):
    """German has the longest words ("Abbrechen", "Speichern"): with the two buttons side by side the row was 299 px wide in a card that has 250 px on a 320 px
    phone, and "Speichern" stuck out of the card (and, on a 340 px phone, out of the screen). A phone brings the buttons closer; below 350 px Cancel shows its cross
    only (and keeps its name) so that the main button keeps its word. Never a button outside the bar, never two rows, never a page that scrolls sideways."""
    import httpx2
    import make_screenshots as ms
    from cdp import Browser

    from browser_app import running_app

    _chrome()
    doc = ms.INVOICE_OPEN
    with running_app(None) as (base, slug, _pk), Browser() as b:
        assert httpx2.post(f"{base}/settings/language", data={"language": "de"}, follow_redirects=False).status_code == 303
        for path, main in (
            (f"/invoices/{doc}", "Weiter"),
            (f"/invoices/{doc}/category", "Weiter"),
            (f"/service?invoice={doc}", "Speichern"),
        ):
            b.open(f"{base}/v/{slug}{path}", width, 1400, 1, settle=1.0)
            got = json.loads(b.run(FIT))
            assert got["bar"] and got["names"] == ["Abbrechen", main], (
                width,
                path,
                got,
            )  # (the cross keeps its name for the screen reader)
            assert got["over"] <= 0 and got["inside"] and got["rows"] == 1 and got["page"] <= 0, (width, path, got)
            assert got["words"] == [width >= 350, True], (
                width,
                path,
                got,
            )  # the main button always shows its word; Cancel its cross only on the smallest phones


def test_the_question_before_deleting_is_there_before_the_page_scripts_have_run_again():
    import make_screenshots as ms
    from cdp import Browser

    from browser_app import click, running_app

    _chrome()
    with running_app(None) as (base, slug, _pk), Browser() as b:
        mine = f"{base}/v/{slug}/invoices/{ms.INVOICE_OPEN}"
        b.open(mine, 1200, 1400, 1, settle=1.0)
        b.run("window.__ca.reset()")  # what an instant page change does first; the scripts of the new page load after it
        click(b, '.step-nav button[form="inv-cancel"]')
        b.wait_for("document.getElementById('cdlg').open")
        assert urllib.request.urlopen(mine).status == 200  # nothing was thrown away


def test_the_way_through_the_steps_with_real_clicks_and_cancel_asks_first():
    import make_screenshots as ms
    from cdp import Browser

    from browser_app import click, running_app

    _chrome()
    doc = ms.INVOICE_OPEN
    with running_app(None) as (base, slug, _pk), Browser() as b:
        mine = f"{base}/v/{slug}/invoices/{doc}"
        b.open(mine, 1200, 1400, 1, settle=1.0)
        assert b.run("document.querySelectorAll('main .inv-doc dl.rec-facts dt').length") >= 6  # what was read is shown ...
        assert (
            b.run("document.querySelectorAll('main .inv-doc input, main .inv-doc select, main .inv-doc textarea').length") == 0
        )  # ... nothing to type
        click(b, ".step-nav .primary")  # Next (a link here) ...
        b.wait_for("location.pathname.endsWith('/category')")
        click(b, 'label.fn-row:has(input[value="fixed:leasing"])')  # ... choose the leasing among the fixed costs ...
        assert b.run("document.querySelector('input[name=choice]:checked').value") == "fixed:leasing"
        click(b, ".step-nav .primary")  # ... Next ...
        b.wait_for(
            "location.pathname.endsWith('/fixed') && location.search.indexOf('kind=leasing') > 0 && document.readyState === 'complete'"
        )
        got = json.loads(b.run(SHOWN % json.dumps(["cost", "lessor", "lease_km", "provider", "sf_class"])))
        assert got["locked"] == "leasing" and got["hidden"], got  # the kind that was chosen is shown, not asked again
        assert got["cost"] and got["lessor"] and got["lease_km"] and not got["provider"] and not got["sf_class"], (
            got
        )  # a leasing's fields, no insurance's
        assert (
            b.run("document.querySelectorAll('main form input.scan-hit').length") >= 3
        )  # what the paper said is framed, in the fields to check
        click(b, "main .page-head a.back-btn")  # the arrow of the header steps back to the second step ...
        b.wait_for("location.pathname.endsWith('/category')")
        assert b.run("document.querySelector('input[name=choice]:checked').value") == "fixed:leasing"  # ... and the choice is still there
        click(b, "main .page-head a.back-btn")  # the arrow of the second step goes to the first
        b.wait_for(f"location.pathname.endsWith('/invoices/{doc}')")
        # Cancel asks first; "Cancel" of the question keeps the paper
        click(b, '.step-nav button[form="inv-cancel"]')
        b.wait_for("document.getElementById('cdlg').open")
        assert b.run("document.getElementById('cdlg-m').textContent") == "Throw the paper away? Nothing is saved."
        assert b.run("document.getElementById('cdlg-ok').textContent") == "Throw away" and b.run(
            "document.getElementById('cdlg-ok').classList.contains('danger')"
        )
        click(b, "#cdlg [data-cancel]")
        b.wait_for("!document.getElementById('cdlg').open")
        assert b.run("location.pathname").endswith(f"/invoices/{doc}")
        assert urllib.request.urlopen(mine).status == 200  # still there
        # ... and the red button throws it away
        click(b, '.step-nav button[form="inv-cancel"]')
        b.wait_for("document.getElementById('cdlg').open")
        click(b, "#cdlg-ok")
        b.wait_for("location.pathname.endsWith('/fixed')")  # the page the papers wait on, and it says what happened
        b.wait_for("document.body.textContent.indexOf('Deleted.') >= 0")
        with pytest.raises(urllib.error.HTTPError) as gone:
            urllib.request.urlopen(mine)
        assert gone.value.code == 404
