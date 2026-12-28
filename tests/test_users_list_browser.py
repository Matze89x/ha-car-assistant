"""Settings -> System, the card *User management*: the users of the app stand in front (you first), who Home Assistant knows but is no user is folded under one
row that opens. A line stands between any two people, the buttons of the rows are one column, and on a phone *Manage* is the pencil while *Create* keeps its word.
On a real browser; skipped without one."""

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
  var ul = document.querySelector('#users > .acct-users').getBoundingClientRect(), btn = document.querySelector('#users > .form-bar button').getBoundingClientRect(),
      f = fold.getBoundingClientRect(), sw = document.querySelector('#users > #rights').getBoundingClientRect();
  return { gap: f.top - ul.bottom, above: btn.top - f.bottom, below: sw.top - btn.bottom, open: fold.open, people: document.querySelectorAll('.acct-users > li').length, summary: fold.querySelector('summary').innerText.replace(/\\s+/g, ' ').trim(), rows: rows.map(box),
           over: document.documentElement.scrollWidth - window.innerWidth };
})())"""


@pytest.fixture(scope="module")
def users():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, prepare=SEED) as (base, _slug, _pk), Browser() as b:
        yield b, f"{base}/settings/system"


@pytest.mark.parametrize("width", [390, 800])
def test_the_users_stand_in_front_and_the_rows_in_one_column(users, width):
    b, page = users
    b.open(page, width, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('details.acct-more')", seconds=20)
    closed = json.loads(b.run(MEASURE))
    assert not closed["open"] and len(closed["rows"]) >= 2, closed  # in front: the users of the app (you first)
    assert closed["summary"] == "Not added as users", closed  # (no count)
    assert abs(closed["gap"]) < 1 and abs(closed["above"] - closed["below"]) < 1, (
        closed
    )  # no extra air under the list; the button stands in the middle
    assert closed["people"] - len(closed["rows"]) == 3, closed  # the three of Home Assistant without an account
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


def test_a_choice_put_back_on_the_person_page_is_saved_too(users):
    """The page does not reload after a right is chosen: what it says it showed must move along, or the way back is taken as "not touched"."""
    b, page = users
    person = page.replace("/settings/system", "/settings/users/2")
    b.open(person, 800, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('#rights select[name=all]')", seconds=20)
    b.run(
        "window.caSaved = function (ok) { document.body.setAttribute('data-saved', String((+document.body.getAttribute('data-saved') || 0) + (ok ? 1 : 100))); }"
    )
    choose = "(function () { var s = document.querySelector('#rights select[name=all]'); s.value = '%s'; s.dispatchEvent(new Event('change', {bubbles: true})); })()"
    shown = b.run("document.querySelector('#rights select[name=all]').value")
    other = "view" if shown != "view" else "hidden"
    b.run(choose % other)
    b.run(choose % shown)  # (back to what the page came with, at once, before the first one has answered)
    b.wait_for("document.body.getAttribute('data-saved') === '2'", seconds=20)
    b.open(person, 800, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('#rights select[name=all]')", seconds=20)
    assert b.run("document.querySelector('#rights select[name=all]').value") == shown


NOBODY_LEFT = """JSON.stringify((function () {
  var ul = document.querySelector('#users > .acct-users'), bar = document.querySelector('#users > .form-bar'), btn = bar.querySelector('button').getBoundingClientRect();
  return { fold: !!document.querySelector('#users .acct-more'), line: parseFloat(getComputedStyle(ul).borderBottomWidth), above: btn.top - ul.getBoundingClientRect().bottom,
           below: document.querySelector('#users > #rights').getBoundingClientRect().top - btn.bottom };
})())"""


def test_the_row_of_the_others_is_left_out_when_nobody_is_left_to_add():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with (
        running_app(None, prepare=SEED.replace('db.set_setting(conn, "rights.ha_users", json.dumps(people))', "pass")) as (
            base,
            _slug,
            _pk,
        ),
        Browser() as b,
    ):
        b.open(f"{base}/settings/system", 800, 1500, 1, settle=1.0)
        b.wait_for("document.querySelector('#users > .acct-users')", seconds=20)
        got = json.loads(b.run(NOBODY_LEFT))
    assert not got["fold"] and got["line"] >= 0.5 and abs(got["above"] - got["below"]) < 1, (
        got
    )  # one line, then the button, with the same air


DELETE = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); }, q = function (s) { return document.querySelector(s); };
  var pw = q('#access .sub-card button'), del = q('#access > .form-bar button.danger'), card = q('#access');
  var icon = function (b) { return Math.round(r(b.querySelector('.ico')).width); };
  return { words: [pw.innerText.trim(), del.innerText.trim()], height: [r(pw).height, r(del).height], icon: [icon(pw), icon(del)],
           above: r(del).top - r(q('#access > .sub-card')).bottom, edge: r(card).right - parseFloat(getComputedStyle(card).paddingRight) - parseFloat(getComputedStyle(card).borderRightWidth) - r(del).right };
})())"""


@pytest.mark.parametrize("width", [360, 800])
def test_deleting_a_user_is_the_standard_button_under_the_password_window(users, width):
    b, page = users
    b.open(page.replace("/settings/system", "/settings/users/2"), width, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('#access > .form-bar button.danger')", seconds=20)
    got = json.loads(b.run(DELETE))
    assert got["words"] == ["Create password", "Delete user"], got
    assert got["icon"][0] == got["icon"][1] and abs(got["height"][0] - got["height"][1]) < 1, got  # built like the button over it
    assert abs(got["above"] - 10) < 1 and abs(got["edge"]) < 1.5, (
        got
    )  # THE distance of the design, at the right edge of the window like every button


FIELD_LINES = """JSON.stringify(Array.prototype.map.call(document.querySelectorAll('%s'), function (l) {
  var s = getComputedStyle(l), c = l.querySelector('select, input').getBoundingClientRect();
  return { line: Math.round(parseFloat(s.borderTopWidth)), above: Math.round(parseFloat(s.marginTop)), below: Math.round(parseFloat(s.paddingTop)) };
}))"""


def test_fields_under_each_other_have_one_line_between_them(users):
    b, page = users
    for path, sel, gap in (("/settings/user", "#prefs form > label:not(.nm-row)", 10), ("/settings/system", "#security form > label", 0)):
        b.open(page.replace("/settings/system", path), 800, 2000, 1, settle=1.0)
        b.wait_for(f"document.querySelectorAll('{sel}').length > 1", seconds=20)
        got = json.loads(b.run(FIELD_LINES % sel))
        assert got[0]["line"] == 0, (path, got)  # none above the first one
        assert all(f["line"] >= 0 and f["below"] == 10 and f["above"] == gap for f in got[1:]), (
            path,
            got,
        )  # (in a grid the gap is the air above)
        assert b.run(
            f"Array.prototype.every.call(document.querySelectorAll('{sel}'), function (l, i) {{ return !i || getComputedStyle(l).borderTopStyle === 'solid'; }})"
        )
