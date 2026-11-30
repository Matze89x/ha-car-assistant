"""The calendar above the appointments follows the appointment that is opened: a link with ``?edit=`` shows the calendar on its day (on its month, for an
appointment that names only the month), and the rows carry the day for the script (static/app.js, calJump), which puts the calendar on it when a row is opened."""

import re

from tests.test_web import create_vehicle, slug

from carassistant import db


def _add(client, base, title, due, month_only=False):
    data = {"title": title, "kind": "other", "due_date": due}
    assert client.post(base, data=data, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        return conn.execute("SELECT id, due_date, month_only FROM appointments WHERE title = ?", (title,)).fetchone()


def _selected(page: str) -> str | None:
    found = re.search(r'<a class="cal-d[^"]*\bsel\b[^"]*" href="[^"]*day=(\d{4}-\d{2}-\d{2})', page)
    return found.group(1) if found else None


def test_an_opened_appointment_puts_the_calendar_on_its_day(client):
    vid = create_vehicle(client, "Calendar Car")
    base = f"/v/{slug(vid)}/e/appointments"
    far = _add(client, base, "Far away", "2027-03-15")  # another month than the calendar shows to begin with
    plain = client.get(base).text
    assert _selected(plain) is None and "2027-03" not in plain.split('id="cal"')[1].split("</section>")[0].replace("2027-03-15", "")
    opened = client.get(f"{base}?edit={far['id']}").text
    assert _selected(opened) == "2027-03-15"  # the calendar is on the day of the appointment, in its month
    assert re.search(r"<b>[^<]*15\.03\.2027|<b>[^<]*2027-03-15", opened.split('id="cal-day"')[1])  # and the day panel names it
    assert 'data-cal-day="2027-03-15"' in opened and 'data-cal-month="2027-03"' in opened  # the row carries its day for the script


def test_a_day_that_is_asked_for_wins_over_the_day_of_the_opened_appointment(client):
    vid = create_vehicle(client, "Calendar Car")
    base = f"/v/{slug(vid)}/e/appointments"
    row = _add(client, base, "Appointment", "2027-03-15")
    page = client.get(f"{base}?edit={row['id']}&month=2027-03&day=2027-03-20").text
    assert _selected(page) == "2027-03-20"


def test_an_appointment_that_names_only_the_month_puts_the_calendar_on_its_month(client):
    vid = create_vehicle(client, "Calendar Car")
    base = f"/v/{slug(vid)}/e/appointments"
    assert client.post(base, data={"title": "Some time", "kind": "other", "due_date": "2027-05"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT id, month_only FROM appointments WHERE title = 'Some time'").fetchone()
    assert row["month_only"] == 1
    page = client.get(f"{base}?edit={row['id']}").text
    assert (
        _selected(page) is None and "Some time" in page.split('id="cal"')[1].split("</section>")[0]
    )  # no day, but the month with its chip
    assert 'data-cal-month="2027-05"' in page and 'data-cal-day="2027-05' not in page
