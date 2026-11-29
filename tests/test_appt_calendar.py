"""The calendar of the appointments page (appt_calendar.py, templates/_appointments_calendar.html): a month as a grid of whole weeks that begin on Monday, the
appointments on their days with their state, the ones that name only the month above the grid, the day that was tapped and a new appointment on it."""

from datetime import date, timedelta

from tests.test_plan_editable import _car

from carassistant import appt_calendar, db, i18n, regional

T = i18n.translator("en")
TODAY = date(2026, 11, 29)  # a Sunday


def _add(conn, vid, title, due, kind="service", month_only=0, done=0):
    conn.execute(
        "INSERT INTO appointments(vehicle_id, kind, title, due_date, month_only, done) VALUES(?,?,?,?,?,?)",
        (vid, kind, title, due, month_only, done),
    )


def _month(vid, month=None, day=None, today=TODAY):
    with db.tx() as conn:
        return appt_calendar.build(conn, vid, month, day, "en", T, today)


def test_the_grid_is_whole_weeks_that_begin_on_a_monday(client):
    vid, _slug = _car(client)
    cal = _month(vid)  # November 2026 begins on a Sunday
    assert cal["title"] == "November 2026" and cal["month"] == "2026-11" and cal["now"] is True
    assert cal["weekdays"] == ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
    assert len(cal["weeks"]) == 6 and all(len(week) == 7 for week in cal["weeks"])
    assert cal["weeks"][0][0]["iso"] == "2026-10-26" and cal["weeks"][-1][-1]["iso"] == "2026-12-06"
    assert [d["in_month"] for d in cal["weeks"][0]] == [False] * 6 + [True]  # the days of the other months are there, marked
    assert [d["iso"] for week in cal["weeks"] for d in week if d["today"]] == ["2026-11-29"]
    assert len(_month(vid, "2027-02")["weeks"]) == 4  # February 2027 is exactly four weeks (Monday to Sunday)


def test_months_before_and_after_and_a_nonsense_month(client):
    vid, _slug = _car(client)
    assert (_month(vid, "2026-01")["prev"], _month(vid, "2026-01")["next"]) == ("2025-12", "2026-02")
    assert _month(vid, "2026-12")["next"] == "2027-01" and _month(vid, "2026-12")["now"] is False
    for nonsense in ("abc", "2026-13", "0001-01", "9999-01", "", None):
        assert _month(vid, nonsense)["month"] == "2026-11", nonsense  # this month, never an error


def test_the_appointments_stand_on_their_days_with_their_state(client):
    vid, _slug = _car(client)
    other, _other_slug = _car(client)
    with db.tx() as conn:
        _add(conn, vid, "Tyre swap", "2026-11-24")  # five days ago: overdue
        _add(conn, vid, "Car wash", "2026-12-07")  # in 8 days: soon
        _add(conn, vid, "Annual service", "2027-02-12")  # far away: ok
        _add(conn, vid, "Old one", "2026-11-10", done=1)
        _add(conn, vid, "Of another car", "2026-11-12")
        conn.execute("UPDATE appointments SET vehicle_id = ? WHERE title = 'Of another car'", (other,))
    days = {d["iso"]: d for week in _month(vid)["weeks"] for d in week}
    assert [(i["title"], i["status"]) for i in days["2026-11-24"]["items"]] == [("Tyre swap", "overdue")]
    assert [i["status"] for i in days["2026-11-10"]["items"]] == ["done"] and days["2026-11-12"][
        "items"
    ] == []  # (the other car's is not here)
    december = {d["iso"]: d for week in _month(vid, "2026-12")["weeks"] for d in week}
    assert [(i["title"], i["status"]) for i in december["2026-12-07"]["items"]] == [("Car wash", "soon")]
    far = {d["iso"]: d for week in _month(vid, "2027-02")["weeks"] for d in week}
    assert [i["status"] for i in far["2027-02-12"]["items"]] == ["ok"]


def test_an_appointment_that_names_only_the_month_stands_above_the_grid(client):
    vid, _slug = _car(client)
    with db.tx() as conn:
        _add(conn, vid, "Roadworthiness test", "2026-12-31", kind="inspection", month_only=1)  # stored as the last day of its month
    december = _month(vid, "2026-12")
    assert [i["title"] for i in december["month_items"]] == ["Roadworthiness test"]
    assert not [d for week in december["weeks"] for d in week if d["items"]]  # it is on no day of the grid
    assert _month(vid, "2026-11")["month_items"] == []  # and not in the month before, although its grid reaches into December


def test_a_chosen_day_shows_its_appointments_and_a_day_outside_the_grid_is_ignored(client):
    vid, _slug = _car(client)
    with db.tx() as conn:
        _add(conn, vid, "Car wash", "2026-12-07")
    got = _month(vid, "2026-12", "2026-12-07")["day"]
    assert got["iso"] == "2026-12-07" and got["weekday"] == "Mo" and [i["title"] for i in got["items"]] == ["Car wash"]
    assert _month(vid, "2026-12", "2026-12-08")["day"]["items"] == []  # a day without an appointment: an empty panel with the button
    for bad in ("2026-02-01", "nonsense", "2026-12-32", ""):
        assert _month(vid, "2026-12", bad)["day"] is None, bad


def test_the_page_has_the_calendar_the_day_and_the_new_appointment_on_it(client):
    vid, slug = _car(client)
    soon = date.today() + timedelta(days=3)
    with db.tx() as conn:
        _add(conn, vid, "Brake check", soon.isoformat())
    page = client.get(f"/v/{slug}/e/appointments").text
    assert 'class="card cal"' in page and "cal-grid" in page and 'class="cal-dot' in page and "Brake check" in page and "Tap a day" in page
    assert "?month=" in page and "?m=" not in page  # (?m= is the message of the app: the calendar has a month of its own)
    chosen = client.get(f"/v/{slug}/e/appointments?month={soon:%Y-%m}&day={soon.isoformat()}").text
    assert 'class="cal-day"' in chosen and "Brake check" in chosen.split('class="cal-day"')[1] and "add=1" in chosen
    assert "Tap a day" not in chosen  # (the hint is for the calendar before a day is chosen)
    add = client.get(f"/v/{slug}/e/appointments?month={soon:%Y-%m}&day={soon.isoformat()}&add=1").text
    assert 'id="addcard" open>' in add and f'value="{regional.field_value(soon.isoformat())}"' in add
    assert 'id="addcard" open' not in page  # without ?add=1 the form stays closed
