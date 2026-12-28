"""Settings -> User, the card *Users*: you stand on top, everybody else (with or without an account) is folded under one row that opens. A line stands between
any two people, the buttons of the rows are one column, and on a phone *Manage* is the pencil while *Create* keeps its word. On a real browser; skipped
without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

SEED = """
import json
from carassistant import accounts, db
people = [{"id": c * 32, "name": n, "username": n.lower().replace(" ", ""), "admin": False, "owner": False, "active": True}
          for c, n in (("c", "Third Person With A Long Name"), ("d", "Fourth"), ("e", "Voiceassistantaccount"))]
with db.tx() as conn:
    accounts.create_user(conn, "first", "a long enough phrase 77", admin=True)
    accounts.create_user(conn, "second", "another long phrase 88", admin=False)
    db.set_setting(conn, "rights.ha_users", json.dumps(people))
"""

MEASURE = """JSON.stringify((function () {
  var fold = document.querySelector('details.acct-more');
  var rows = Array.prototype.filter.call(document.querySelectorAll('.acct-users > li'), function (li) { return li.checkVisibility(); });
  var box = function (li) {
    var b = li.querySelector('.ar-edit > *'), r = b.getBoundingClientRect(), span = b.querySelector('span');
    var head = fold.open ? parseFloat(getComputedStyle(fold.querySelector('.acct-users')).borderTopWidth) : 0;
    return { line: parseFloat(getComputedStyle(li).borderTopWidth) || (li === fold.querySelector('li') ? head : 0), width: Math.round(r.width), right: Math.round(r.right), link: b.tagName === 'A',
             word: !!span && getComputedStyle(span).display !== 'none', under: Array.prototype.some.call(li.querySelectorAll('.ar-v > *'), function (e) {
               var q = e.getBoundingClientRect(); return q.width && q.right > r.left + 1 && q.left < r.right - 1 && q.bottom > r.top + 1 && q.top < r.bottom - 1; }) };
  };
  return { open: fold.open, people: document.querySelectorAll('.acct-users > li').length, summary: fold.querySelector('summary').innerText.replace(/\\s+/g, ' ').trim(), rows: rows.map(box),
           over: document.documentElement.scrollWidth - window.innerWidth };
})())"""


@pytest.fixture(scope="module")
def users():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, prepare=SEED) as (base, _slug, _pk), Browser() as b:
        yield b, f"{base}/settings/user"


@pytest.mark.parametrize("width", [390, 800])
def test_everybody_but_you_is_folded_away_and_the_rows_stand_in_one_column(users, width):
    b, page = users
    b.open(page, width, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('details.acct-more')", seconds=20)
    closed = json.loads(b.run(MEASURE))
    assert not closed["open"] and len(closed["rows"]) == 1, closed  # only you
    assert closed["summary"].startswith("Other people in the system") and closed["summary"].endswith(str(closed["people"] - 1)), closed
    assert closed["people"] >= 5, closed  # the second account and three from Home Assistant, at least
    b.run("document.querySelector('details.acct-more > summary').click()")
    b.wait_for("document.querySelector('details.acct-more').open", seconds=10)
    got = json.loads(b.run(MEASURE))
    rows = got["rows"]
    assert len(rows) == got["people"], got
    assert got["over"] <= 0 and not any(r["under"] for r in rows), got  # no name runs under its button
    assert [r["line"] for r in rows] == [0] + [1] * (len(rows) - 1), got  # a line between any two people, none above the first
    assert len({r["right"] for r in rows}) == 1, got  # one column of buttons
    if width == 800:
        assert len({r["width"] for r in rows}) == 1 and all(r["word"] for r in rows), got
    else:
        assert [r["word"] for r in rows] == [not r["link"] for r in rows], got  # Manage is the pencil, Create keeps its word
