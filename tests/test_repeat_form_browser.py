"""A repeating appointment in a real browser (tools/cdp.py): the fields behind "Repeat" appear only once a rhythm is chosen and name the unit that was chosen,
every form decides for itself (the add form and the form of a card), the rows of the list - with their new check button - stay inside their box on a small phone
(also with the longer German words), and the real clicks of a person add a repeating appointment and mark it done, which makes the next one.
Needs Chrome: skipped without it."""

import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

UNITS = ("day", "week", "month", "year")
TODAY = date.today()

# "shown" = drawn at all: a field inside something that is not displayed has no box
ADD_STATE = """JSON.stringify((function () {
  var form = document.querySelector('#addcard form'), shown = function (el) { return el.getClientRects().length > 0; }, words = {}, box = document.getElementById('addcard').getBoundingClientRect(), out = [];
  ['day', 'week', 'month', 'year'].forEach(function (u) { words[u] = shown(form.querySelector('.rep-u-' + u)); });
  [].forEach.call(form.querySelectorAll('input, select, label'), function (el) {
    var r = el.getBoundingClientRect();
    if (r.width && (r.right > box.right + 0.5 || r.left < box.left - 0.5)) { out.push(el.name || el.className || el.tagName); }
  });
  return {unit: form.querySelector('select[name=repeat_unit]').value, more: [].map.call(form.querySelectorAll('.rep-more'), shown), words: words,
          outside: out, over: document.documentElement.scrollWidth - innerWidth};
})())"""

CHOOSE = """(function (form, unit) {
  var sel = document.querySelector(form + ' select[name=repeat_unit]');
  sel.value = unit;
  sel.dispatchEvent(new Event('input', {bubbles: true}));
  sel.dispatchEvent(new Event('change', {bubbles: true}));
  return sel.value === unit;
})(%s, %s)"""

# the edit form of the card with this title: its selector is set on it, so the next calls can name it
OPEN_CARD = """(function (title) {
  var card = [].filter.call(document.querySelectorAll('.ap-row'), function (c) { return c.querySelector('.rec-title').textContent.trim() === title; })[0];
  if (!card) { return false; }
  card.querySelector('[data-rec-open]').click();
  var old = document.getElementById('tmp-edit');
  if (old) { old.removeAttribute('id'); }
  card.querySelector('form.grid').id = 'tmp-edit';
  return card.classList.contains('editing');
})(%s)"""

CARD_STATE = """JSON.stringify((function () {
  var form = document.getElementById('tmp-edit'), shown = function (el) { return el.getClientRects().length > 0; }, words = {};
  ['day', 'week', 'month', 'year'].forEach(function (u) { words[u] = shown(form.querySelector('.rep-u-' + u)); });
  return {unit: form.querySelector('select[name=repeat_unit]').value, every: form.querySelector('input[name=repeat_every]').value,
          until: form.querySelector('input[name=repeat_until]').value, more: [].map.call(form.querySelectorAll('.rep-more'), shown), words: words};
})())"""

ROWS = """JSON.stringify((function () {
  var out = [], titles = [];
  [].forEach.call(document.querySelectorAll('.ap-row'), function (row) {
    var box = row.getBoundingClientRect(), title = row.querySelector('.rec-title').textContent.trim();
    titles.push(title);
    [].forEach.call(row.querySelectorAll('.ap-top *'), function (el) {
      var r = el.getBoundingClientRect();
      if (r.width && (r.right > box.right + 0.5 || r.left < box.left - 0.5)) { out.push(title + ': ' + el.tagName + '.' + String(el.className.baseVal === undefined ? el.className : '')); }
    });
  });
  var btn = document.querySelector('.ap-row .ap-done button'), b = btn && btn.getBoundingClientRect();
  return {rows: titles, outside: out, over: document.documentElement.scrollWidth - innerWidth, check: !!b && b.width > 20 && b.height > 20};
})())"""

OPEN_ROW = """(function (title) {
  var row = [].filter.call(document.querySelectorAll('.ap-row:not(.muted-row)'), function (c) { return c.querySelector('.rec-title').textContent.trim() === title; })[0];
  if (!row) { return null; }
  var old = document.getElementById('tmp-row'), rep = row.querySelector('.ap-rep');
  if (old) { old.removeAttribute('id'); }
  row.id = 'tmp-row';
  return {day: row.getAttribute('data-cal-day'), rule: rep ? rep.textContent.trim() : ''};
})(%s)"""

ARTICLE = re.compile(r'<article class="rec ap-row ([^"]*)"[^>]*?data-cal-day="([^"]*)".*?<h3 class="rec-title">(.*?)</h3>', re.S)


def _series(base, slug, title):
    """(day, done) of every appointment with this title - over ALL pages of the list - the oldest first."""
    found: set[tuple[str, bool]] = set()
    for page in range(1, 15):
        html = httpx2.get(f"{base}/v/{slug}/e/appointments?page={page}", timeout=30).text
        before = len(found)
        found |= {(day, "muted-row" in classes) for classes, day, name in ARTICLE.findall(html) if name.strip() == title}
        if page > 1 and len(ARTICLE.findall(html)) == 0:
            break
        if before == len(found) and page >= 8:
            break
    return sorted(found)


def _add(base, slug, **fields):
    done = httpx2.post(f"{base}/v/{slug}/e/appointments", data=fields, follow_redirects=False, timeout=30)
    assert done.status_code == 303, done.text[:300]


def _language(base, lang):
    urllib.request.urlopen(urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode()))


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        _add(
            base,
            slug,
            kind="other",
            title="Car wash",
            due_date=(TODAY + timedelta(days=2)).isoformat(),
            repeat_unit="week",
            repeat_every="2",
        )
        _add(
            base,
            slug,
            kind="insurance",
            title="Insurance with a rather long name that has to wrap",
            due_date=(TODAY + timedelta(days=40)).isoformat(),
            repeat_unit="month",
            repeat_every="12",
            repeat_until=(TODAY + timedelta(days=800)).isoformat(),
            repeat_from_done="1",
        )
        _add(base, slug, kind="service", title="Brake check", due_date=(TODAY + timedelta(days=9)).isoformat())
        yield b, base, slug


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_fields_after_repeat_appear_with_a_rhythm_and_say_its_unit(app, width):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/e/appointments", width, 1400, 1, settle=1.0)
    b.run("document.getElementById('addcard').open = true")
    start = json.loads(b.run(ADD_STATE))
    # "Never" is chosen: nothing of the rule is drawn, no unit word is shown
    assert start["unit"] == "" and start["more"] == [False, False, False] and not any(start["words"].values()), start
    for unit in UNITS:
        assert b.run(CHOOSE % (json.dumps("#addcard form"), json.dumps(unit))) is True
        got = json.loads(b.run(ADD_STATE))
        assert got["unit"] == unit and got["more"] == [True, True, True], got  # the number, the end and the switch appear ...
        assert got["words"] == {u: u == unit for u in UNITS}, got  # ... with the word of THIS unit only
        assert got["outside"] == [] and got["over"] <= 0, (
            got
        )  # nothing pokes out of the window of the form, the page does not scroll sideways
    assert b.run(CHOOSE % (json.dumps("#addcard form"), json.dumps(""))) is True
    back = json.loads(b.run(ADD_STATE))
    assert back["more"] == [False, False, False] and not any(back["words"].values()), back  # back to Never: gone again


def test_every_form_decides_for_itself(app):
    """The form of a card takes the rule that is stored (a repetition shows its fields at once), a card without one stays closed - and neither is moved by
    what is chosen in the add form."""
    b, base, slug = app
    b.open(f"{base}/v/{slug}/e/appointments", 390, 1600, 1, settle=1.0)
    b.run("document.getElementById('addcard').open = true")
    assert b.run(CHOOSE % (json.dumps("#addcard form"), json.dumps("year"))) is True  # the add form repeats yearly ...
    assert b.run(OPEN_CARD % json.dumps("Brake check")) is True
    plain = json.loads(b.run(CARD_STATE))
    assert plain["unit"] == "" and plain["more"] == [False, False, False] and not any(plain["words"].values()), (
        plain
    )  # ... a card without a rule does not
    assert b.run(OPEN_CARD % json.dumps("Car wash")) is True
    wash = json.loads(b.run(CARD_STATE))
    assert wash["unit"] == "week" and wash["every"] == "2" and wash["until"] == "", wash
    assert wash["more"] == [True, True, True] and wash["words"] == {u: u == "week" for u in UNITS}, wash  # its own rule: every 2 weeks
    assert b.run(OPEN_CARD % json.dumps("Insurance with a rather long name that has to wrap")) is True
    insurance = json.loads(b.run(CARD_STATE))
    assert (
        insurance["unit"] == "month" and insurance["every"] == "12" and insurance["until"] == (TODAY + timedelta(days=800)).isoformat()
    ), insurance
    assert b.run("document.querySelector('#tmp-edit input[name=repeat_from_done]').checked") is True  # the switch keeps its state, too
    assert json.loads(b.run(ADD_STATE))["unit"] == "year"  # and the add form is still as it was left


@pytest.mark.parametrize("lang", ["en", "de"])
@pytest.mark.parametrize("width", [320, 390, 521, 640, 820, 1200])
def test_the_rows_of_the_list_stay_inside_their_box_with_the_check_button(app, width, lang):
    b, base, slug = app
    _language(base, lang)
    try:
        b.open(f"{base}/v/{slug}/e/appointments", width, 1800, 1, settle=1.0)
        got = json.loads(b.run(ROWS))
    finally:
        _language(base, "en")
    assert {"Car wash", "Brake check"} <= set(got["rows"]), got
    assert got["check"], got  # an open appointment has its check button ...
    assert got["outside"] == [] and got["over"] <= 0, (
        got
    )  # ... and nothing of a row reaches past its box (the page does not scroll sideways, either)


def test_a_person_adds_a_repeating_appointment_and_marks_it_done_with_real_clicks(app):
    from browser_app import click

    b, base, slug = app
    due = TODAY + timedelta(days=3)
    b.open(f"{base}/v/{slug}/e/appointments", 390, 1600, 1, settle=1.0)
    click(b, "[data-add-toggle=addcard]")
    b.wait_for("document.getElementById('addcard').open")
    b.run(
        "(function (day) { var f = document.querySelector('#addcard form'); f.querySelector('input[name=title]').value = 'Wiper blades';"
        " f.querySelector('input[name=due_date]').value = day; })(" + json.dumps(due.isoformat()) + ")"
    )
    assert b.run(CHOOSE % (json.dumps("#addcard form"), json.dumps("week"))) is True
    b.run("document.querySelector('#addcard input[name=repeat_every]').value = '3'")
    click(b, "#addcard form .form-bar button.primary")
    b.wait_for(OPEN_ROW % json.dumps("Wiper blades"))
    saved = b.run(OPEN_ROW % json.dumps("Wiper blades"))
    assert saved == {"day": due.isoformat(), "rule": "Every 3 weeks"}, saved  # saved with the day and the rhythm that were typed
    click(b, "#tmp-row .ap-done button")  # the check button of the row
    nxt = (due + timedelta(days=21)).isoformat()
    b.wait_for(f"({OPEN_ROW % json.dumps('Wiper blades')}) && document.getElementById('tmp-row').getAttribute('data-cal-day') === '{nxt}'")
    # the one that is done stays as history (on the page of the completed ones), the next one - three weeks on - is open
    assert _series(base, slug, "Wiper blades") == [(due.isoformat(), True), (nxt, False)]
