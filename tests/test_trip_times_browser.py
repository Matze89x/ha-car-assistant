"""The suggested start of a trip on a real browser: seen on the closed card, one tap takes it; on a phone the two buttons stay on one line inside the card, and
the two time fields of the form fit. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# the newest trip of the first demo car gets a suggestion five minutes before its start; prints the trip
SUGGEST = (
    "from datetime import datetime, timedelta; import sys; from carassistant import db\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    t = conn.execute('SELECT id, date, start_time FROM trips WHERE vehicle_id = ? AND start_time IS NOT NULL "
    "AND date < ? ORDER BY date DESC, id DESC LIMIT 1', (vid, datetime.now().date().isoformat())).fetchone()\n"  # (before 07:45 today's demo trip is still ahead)
    "    began = datetime.fromisoformat(t['date'] + 'T' + t['start_time']).astimezone() - timedelta(minutes=5)\n"
    "    conn.execute('UPDATE trips SET start_est = ? WHERE id = ?', (began.isoformat(), t['id']))\n"
    "    conn.execute('DELETE FROM trip_summaries WHERE vehicle_id = ?', (vid,))\n"  # (else the worker attaches one and estimates anew)
    "    print(t['id'])\n"
)

LOOK = """JSON.stringify((function (tid) {
  var form = document.querySelector('form[action$="/trips/' + tid + '/start-estimate"]');
  var card = form ? form.closest('.rec, .card') : null, badge = card ? card.querySelector('.trip-when .badge') : null;
  var box = function (e) { return e.getBoundingClientRect(); };
  var inside = function (e) { return box(e).left >= box(card).left - 0.5 && box(e).right <= box(card).right + 0.5; };
  var buttons = form ? [].slice.call(form.querySelectorAll('button')) : [];
  return {
    form: !!form, badge: badge ? inside(badge) && box(badge).height > 0 : false,
    oneLine: buttons.length === 2 && Math.abs(box(buttons[0]).top - box(buttons[1]).top) < 1,
    buttonsInside: buttons.every(inside), cut: buttons.filter(function (b) { return b.scrollWidth > b.clientWidth + 1; }).length,
    right: buttons.length === 2 ? Math.round(box(form).right - box(buttons[1]).right) : null,
    badgeHigh: badge ? Math.round(box(card.querySelector('.trip-when')).height) : 0,
    plainWrap: [].map.call(document.querySelectorAll('.trip-when'), function (e) { return e.querySelector('.badge') ? '' : getComputedStyle(e).flexWrap; }).join(''),
    noSideScroll: document.documentElement.scrollWidth <= window.innerWidth + 1
  };
})(%d))"""


FORM = """JSON.stringify((function () {
  var card = document.querySelector('#trip-when'), box = card.getBoundingClientRect();
  var times = [].slice.call(card.querySelectorAll('input[type=time]'));
  return {
    times: times.length,
    inside: times.every(function (e) { var r = e.getBoundingClientRect(); return r.width > 0 && r.left >= box.left - 0.5 && r.right <= box.right + 0.5; }),
    noSideScroll: document.documentElement.scrollWidth <= window.innerWidth + 1
  };
})())"""


@pytest.fixture(scope="module")
def late():
    import make_screenshots as ms
    from cdp import Browser, find_chrome

    from browser_app import serving

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "app"
        data.mkdir()
        env = {
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(ROOT / "carassistant" / "app"), str(ROOT / "tools"), str(ROOT)]),
            "CARASSISTANT_DATA": str(data),
            "CARASSISTANT_DEV": "1",
        }
        seed = "import sys; from pathlib import Path; import make_screenshots as ms; ms.seed(Path(sys.argv[1]), 'en')"
        subprocess.run([sys.executable, "-c", seed, str(data)], check=True, env=env, capture_output=True, timeout=120)
        done = subprocess.run([sys.executable, "-c", SUGGEST, ms.DIESEL], check=True, env=env, capture_output=True, timeout=60, text=True)
        with serving(env) as base, Browser() as b:
            yield b, f"{base}/v/{ms.DIESEL}/trips", int(done.stdout.split()[-1])


def test_the_suggestion_fits_a_phone_and_one_tap_takes_it(late):
    from browser_app import click

    b, page, tid = late
    form = f"document.querySelector('form[action$=\\\"/trips/{tid}/start-estimate\\\"]')"
    shots = os.environ.get("TRIP_SHOTS")
    for width in (320, 390, 1280):
        b.open(page, width, 900, 1, settle=1.0)
        b.wait_for("document.querySelector('.trip-card')", seconds=15)
        got = json.loads(b.run(LOOK % tid))
        assert got["form"] and got["badge"] and got["noSideScroll"], (width, got)  # seen on the closed card
        assert got["badgeHigh"] <= 72, (width, got)  # at most: the date on two lines (320 px) and the badge under it, never a narrow column
        assert got["plainWrap"] and not got["plainWrap"].replace("nowrap", ""), (width, got)  # a card without a badge is as before
        b.run(f"{form}.closest('details').open = true")
        got = json.loads(b.run(LOOK % tid))
        assert got["oneLine"] and got["buttonsInside"] and got["cut"] == 0 and got["noSideScroll"], (width, got)
        assert 0 <= got["right"] <= 20, (width, got)  # bottom right
        if shots:
            b.shot(Path(shots) / f"suggestion-{width}.png")
        b.open(f"{page}/{tid}", width, 900, 1, settle=1.0)  # the whole form stands on the page of the trip
        got = json.loads(b.run(FORM))
        assert got == {"times": 2, "inside": True, "noSideScroll": True}, (width, got)
        if shots:
            b.run("document.querySelector('input[type=time][name=start_time]').scrollIntoView({block: 'center'})")
            b.shot(Path(shots) / f"form-{width}.png")
    b.open(page, 390, 900, 1, settle=1.0)
    b.run(f"{form}.closest('details').open = true")
    click(b, f'form[action$="/trips/{tid}/start-estimate"] button[value="1"]')
    b.wait_for(f"location.search.indexOf('open={tid}') >= 0 && !document.querySelector('.tp-est')", seconds=15)
    assert b.run("!document.querySelector('.trip-when .badge')") is True
    b.open(f"{page}/{tid}", 320, 900, 1, settle=1.0)
    assert b.run("!document.querySelector('.tp-est') && document.documentElement.scrollWidth <= window.innerWidth + 1") is True


# types into the form of a trip's page and says what it answers: [Save is grey, the lines above it]
TYPE = """JSON.stringify((function (values) {
  var form = document.querySelector('#trip-when form');
  for (var name in values) { form.elements[name].value = values[name]; form.elements[name].dispatchEvent(new Event('input', {bubbles: true})); }
  var note = form.querySelector('[data-trip-note]');
  return [form.querySelector('.form-bar button.primary').disabled, note.hidden ? [] : [].map.call(note.children, function (p) { return p.textContent; })];
})(%s))"""


def test_what_cannot_be_is_said_while_typing_and_nothing_is_sent(late):
    b, page, tid = late
    b.open(f"{page}/{tid}", 390, 900, 1, settle=1.0)

    def typed(**values):
        return json.loads(b.run(TYPE % json.dumps(values)))

    assert typed() == [False, []]
    assert typed(start_km="500", end_km="400") == [True, ["The end odometer is lower than the start."]]
    b.run("""var f = document.querySelector('#trip-when form').elements.end_km; f.focus();
             f.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true})); window.stayed = 1""")
    b.wait_for("document.readyState === 'complete'", seconds=5)
    assert (
        b.run("window.stayed") == 1 and b.run("document.querySelector('#trip-when input[name=end_km]').value") == "400"
    )  # nothing was sent
    assert typed(start_km="", end_km="", date="2099-01-05")[0] is True
    assert typed(date="2024-01-05", end_date="2024-01-04") == [True, ["The end is before the start."]]
    grey, lines = typed(end_date="2024-01-07", start_time="08:00", end_time="09:00")
    assert grey is False and lines == ["Longer than a day - is that right?"], lines  # unlikely is only a hint
    assert typed(end_date="2024-01-05", start_km="1000", end_km="1900")[1] == ["That would be 900 km/h on average - please check."]
