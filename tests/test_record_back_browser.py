"""A card that is tapped open (the entries of the cost page, the workshop, the fuel page ...) turns into its form in place - and the header of the page then has
a Back arrow that closes it again: on the phone, on the tablet and on a wide screen, and wherever the page is scrolled to (the open card of a long list is far
below the header, so the header stays at the top while a card is open). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

OPEN = """JSON.stringify((function () {
  var cards = [].slice.call(document.querySelectorAll('[data-rec-edit]'));
  var card = cards[cards.length - 1];
  var arrow = document.querySelector('[data-rec-back]');
  if (!card || !arrow) { return {cards: cards.length, arrow: !!arrow}; }
  card.click();
  return {cards: cards.length, arrow: true, editing: card.classList.contains('editing')};
})())"""
MEASURE = """JSON.stringify((function () {
  var arrow = document.querySelector('[data-rec-back]'), head = arrow.closest('.page-head'), r = arrow.getBoundingClientRect();
  var to_more = head.querySelector(':scope > a.back-btn');
  return {shown: getComputedStyle(arrow).display !== 'none' && r.width > 0, top: head.getBoundingClientRect().top, y: window.scrollY,
          more_hidden: !to_more || getComputedStyle(to_more).display === 'none', inside: r.top >= 0 && r.bottom <= window.innerHeight};
})())"""
# the jobs of the maintenance page open their own window with the Edit button (not a tap on the card)
OPEN_JOB = """JSON.stringify((function () {
  var buttons = [].slice.call(document.querySelectorAll('[data-za-edit]')), button = buttons[buttons.length - 1];
  if (!button || !document.querySelector('[data-rec-back]')) { return {cards: buttons.length, arrow: !!document.querySelector('[data-rec-back]')}; }
  button.click();
  return {cards: buttons.length, arrow: true, editing: !button.closest('.za-card').querySelector('.za-edit').hidden};
})())"""
CLOSE = """document.querySelector('[data-rec-back]').click(); JSON.stringify({editing: document.querySelectorAll('[data-rec-edit].editing, .za-edit:not([hidden])').length,
  shown: getComputedStyle(document.querySelector('[data-rec-back]')).display !== 'none'})"""


@pytest.mark.parametrize("width", [390, 768, 1280])
@pytest.mark.parametrize(("page", "opener"), [("e/fixed", OPEN), ("e/tasks", OPEN_JOB)])
def test_an_open_card_has_a_back_arrow_at_the_top_that_closes_it(width, page, opener):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.open(f"{base}/v/{slug}/{page}", width, 800, 1, settle=1.0)
        before = json.loads(b.run(MEASURE))
        assert not before["shown"], before  # no card is open: no arrow of this kind
        got = json.loads(b.run(opener))
        assert got["arrow"] and got["editing"] and got["cards"] >= 1, got
        b.run("window.scrollTo(0, document.body.scrollHeight)")  # wherever the page is scrolled to ...
        opened = json.loads(b.run(MEASURE))
        assert opened["shown"] and opened["more_hidden"] and opened["inside"] and abs(opened["top"]) <= 1.5, (
            opened
        )  # ... the arrow is at the top
        closed = json.loads(b.run(CLOSE))
        assert closed == {"editing": 0, "shown": False}, closed
