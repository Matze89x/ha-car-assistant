"""Repeating appointments end to end (repeat.py, entities.py, appointments page, calendar, file for a calendar app, backup): the rule is saved with the
appointment, one that is marked done makes the next one - from the form, from the button on the row, from any caller of ``entities.update`` (the assistant
tools, too) - and everything that reads the open rows keeps working. The day is fixed: Friday 4 December 2026."""

import io
import json
import zipfile
from datetime import date

import pytest
from tests.test_vehicle_backup import _restore
from tests.test_web import create_vehicle, slug

from carassistant import appt_calendar, calendar_ics, db, entities, i18n, summary, vehiclebackup

TODAY = date(2026, 12, 4)  # a Friday: the Saturday after it is 5 December
T = i18n.translator("en")


@pytest.fixture(autouse=True)
def _frozen_day(monkeypatch):
    monkeypatch.setattr(summary, "today", lambda: TODAY)


def _car(client, name="Wash Car"):
    vid = create_vehicle(client, name)
    return vid, slug(vid)


def _rows(vid):
    with db.tx() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? ORDER BY id", (vid,))]


def _add(client, vid, **fields):
    """A new appointment through the form of the page (a Saturday car wash unless said otherwise); returns its row."""
    before = {r["id"] for r in _rows(vid)}
    data = {"kind": "other", "title": "Car wash", "due_date": "2026-12-05", **fields}
    sent = client.post(f"/v/{slug(vid)}/e/appointments", data=data, follow_redirects=False)
    assert sent.status_code == 303, sent.text
    (new,) = [r for r in _rows(vid) if r["id"] not in before]
    return new


def _form(row, **changes):
    """What the edit form of that row sends (every field, as the page does), with ``changes`` on top."""
    data = {
        "kind": row["kind"],
        "title": row["title"],
        "due_date": row["due_date"][:7] if row["month_only"] else row["due_date"],
        "notes": row["notes"] or "",
        "repeat_unit": row["repeat_unit"] or "",
        "repeat_every": str(row["repeat_every"] or ""),
        "repeat_until": row["repeat_until"] or "",
    }
    if row["repeat_from_done"]:
        data["repeat_from_done"] = "1"
    if row["done"]:
        data["done"] = "1"
    return {**data, **changes}


def _edit(client, vid, row, **changes):
    sent = client.post(f"/v/{slug(vid)}/e/appointments/{row['id']}", data=_form(row, **changes), follow_redirects=False)
    assert sent.status_code == 303, sent.text


def _row(vid, row_id):
    return next(r for r in _rows(vid) if r["id"] == row_id)


# ---------------------------------------------------------------- the rule is saved


def test_a_repeating_appointment_keeps_its_rule_and_names_its_series(client):
    vid, _ = _car(client)
    row = _add(client, vid, repeat_unit="week", repeat_every="2", repeat_until="2027-06-30", repeat_from_done="1")
    assert (row["repeat_unit"], row["repeat_every"], row["repeat_until"], row["repeat_from_done"]) == ("week", 2, "2027-06-30", 1)
    assert row["series_id"] == row["id"] and row["done"] == 0  # the first one of a series is the series


def test_without_a_repetition_nothing_of_the_rule_stays(client):
    vid, _ = _car(client)
    # leftovers of a form that was set back to Never
    row = _add(client, vid, repeat_unit="", repeat_every="5", repeat_until="2027-01-01", repeat_from_done="1")
    assert (row["repeat_unit"], row["repeat_every"], row["repeat_until"], row["repeat_from_done"], row["series_id"]) == (
        None,
        None,
        None,
        0,
        None,
    )
    plain = _add(client, vid)  # a form that never knew the fields (an older client, the assistant tools)
    assert plain["repeat_unit"] is None and plain["series_id"] is None


def test_an_appointment_can_get_a_rule_later_and_lose_it_again(client):
    vid, _ = _car(client)
    row = _add(client, vid)
    _edit(client, vid, row, repeat_unit="month", repeat_every="3")
    row = _row(vid, row["id"])
    assert (row["repeat_unit"], row["repeat_every"], row["series_id"]) == ("month", 3, row["id"])
    _edit(client, vid, row, repeat_unit="")
    row = _row(vid, row["id"])
    assert (row["repeat_unit"], row["repeat_every"]) == (None, None)
    _edit(client, vid, row, done="1")
    assert len(_rows(vid)) == 1  # no rule: done is just done


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"repeat_unit": "week", "repeat_every": "0"}, "whole number from 1 to 99"),
        ({"repeat_unit": "week", "repeat_every": "100"}, "whole number from 1 to 99"),
        ({"repeat_unit": "week", "repeat_every": "-1"}, "Must not be negative"),
        ({"repeat_unit": "week", "repeat_until": "2026-12-01"}, "before the appointment"),
        ({"repeat_unit": "week", "due_date": "2026-12"}, "needs a day, not only a month"),
        ({"repeat_unit": "day", "due_date": "2026-12"}, "needs a day, not only a month"),
        ({"repeat_unit": "fortnight"}, "Invalid choice"),
    ],
)
def test_a_rule_that_makes_no_sense_is_refused_with_the_form_back(client, fields, message):
    vid, _ = _car(client)
    sent = client.post(f"/v/{slug(vid)}/e/appointments", data={"kind": "other", "title": "Car wash", "due_date": "2026-12-05", **fields})
    assert sent.status_code == 400 and message in sent.text, sent.text[:300]
    assert _rows(vid) == []  # nothing was saved


def test_a_month_may_repeat_by_months_and_years(client):
    vid, _ = _car(client)
    assert _add(client, vid, due_date="2026-12", repeat_unit="month")["month_only"] == 1
    assert _add(client, vid, due_date="2026-12", repeat_unit="year")["repeat_unit"] == "year"


# ---------------------------------------------------------------- done makes the next one


def test_marking_it_done_in_the_form_makes_the_next_appointment(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week", notes="Hand wash, not the machine")
    _edit(client, vid, first, done="1")
    old, new = _rows(vid)
    assert old["done"] == 1 and old["due_date"] == "2026-12-05"  # the one that is done stays, as history
    assert new["done"] == 0 and new["due_date"] == "2026-12-12"  # the rhythm stays: done on Friday, the next Saturday after that
    assert (new["title"], new["kind"], new["notes"], new["month_only"]) == ("Car wash", "other", "Hand wash, not the machine", 0)
    assert (new["repeat_unit"], new["repeat_every"], new["series_id"]) == ("week", 1, first["id"])  # the same rule, the same series


def test_the_button_on_the_row_does_the_same_and_pressing_it_twice_makes_only_one(client):
    vid, current = _car(client)
    first = _add(client, vid, repeat_unit="week")
    for _ in range(2):
        sent = client.post(f"/v/{current}/e/appointments/{first['id']}/done", follow_redirects=False)
        assert sent.status_code == 303
    assert [(r["done"], r["due_date"]) for r in _rows(vid)] == [(1, "2026-12-05"), (0, "2026-12-12")]


def test_the_button_on_an_appointment_that_does_not_repeat_only_marks_it_done(client):
    vid, current = _car(client)
    first = _add(client, vid)
    client.post(f"/v/{current}/e/appointments/{first['id']}/done")
    assert [(r["done"], r["series_id"]) for r in _rows(vid)] == [(1, None)]
    other = create_vehicle(client, "Other Car")
    client.post(f"/v/{slug(other)}/e/appointments/{first['id']}/done")  # the number of ANOTHER car's appointment: nothing happens
    assert len(_rows(vid)) == 1


def test_saving_one_that_is_done_again_makes_nothing_more(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week")
    _edit(client, vid, first, done="1")
    _edit(client, vid, _row(vid, first["id"]), notes="Changed my mind about the notes")  # the same row saved again, still done
    assert len(_rows(vid)) == 2


def test_ticking_it_off_again_and_on_again_does_not_make_a_second_open_one(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week")
    _edit(client, vid, first, done="1")
    _edit(client, vid, _row(vid, first["id"]), done="")  # un-ticked: it is open again - and so is the next one ...
    _edit(client, vid, _row(vid, first["id"]), done="1")  # ... done once more: the series already has an open appointment
    assert [(r["done"], r["due_date"]) for r in _rows(vid)] == [(1, "2026-12-05"), (0, "2026-12-12")]


def test_every_other_week_and_every_three_months(client):
    vid, _ = _car(client)
    fortnight = _add(client, vid, repeat_unit="week", repeat_every="2")
    quarter = _add(client, vid, title="Check the tyres", due_date="2026-12-20", repeat_unit="month", repeat_every="3")
    _edit(client, vid, fortnight, done="1")
    _edit(client, vid, quarter, done="1")
    due = {r["title"]: r["due_date"] for r in _rows(vid) if not r["done"]}
    assert due == {"Car wash": "2026-12-19", "Check the tyres": "2027-03-20"}


def test_a_series_that_is_behind_goes_on_after_today_without_piling_up(client):
    vid, _ = _car(client)
    first = _add(client, vid, due_date="2026-11-07", repeat_unit="week")  # four Saturdays ago
    _edit(client, vid, first, done="1")
    assert [(r["done"], r["due_date"]) for r in _rows(vid)] == [(1, "2026-11-07"), (0, "2026-12-05")]  # ONE new one, the next Saturday


def test_counted_from_the_day_it_was_done(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week", repeat_from_done="1")
    _edit(client, vid, first, done="1")
    new = _rows(vid)[1]
    assert new["due_date"] == "2026-12-11" and new["repeat_from_done"] == 1  # seven days from today, not from the Saturday that was planned


def test_the_end_date_ends_the_series(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week", repeat_until="2026-12-11")
    _edit(client, vid, first, done="1")
    assert len(_rows(vid)) == 1  # 12 December would be after the end
    second = _add(client, vid, title="Wash again", repeat_unit="week", repeat_until="2026-12-12")
    _edit(client, vid, second, done="1")
    # the end date itself is still in
    assert [r["due_date"] for r in _rows(vid) if r["title"] == "Wash again" and not r["done"]] == ["2026-12-12"]


def test_the_day_of_the_month_the_series_began_on_is_kept(client):
    vid, current = _car(client)
    row = _add(client, vid, title="Insurance check", due_date="2026-01-31", repeat_unit="month")
    seen = []
    for _ in range(3):
        client.post(f"/v/{current}/e/appointments/{row['id']}/done")
        row = next(r for r in _rows(vid) if not r["done"])
        seen.append(row["due_date"])
        assert row["series_id"] is not None
    assert seen == ["2026-12-31", "2027-01-31", "2027-02-28"]  # (behind: the first one after today) - the 31st again after a short month


def test_an_appointment_that_names_only_a_month_stays_in_its_month_end(client):
    vid, _ = _car(client)
    first = _add(client, vid, title="Oil", due_date="2026-12", repeat_unit="month")
    _edit(client, vid, first, done="1")
    new = _rows(vid)[1]
    assert (new["due_date"], new["month_only"]) == ("2027-01-31", 1)


def test_one_made_by_a_program_is_done_the_same_way(client):
    """The assistant tools and every other caller go through entities.insert / entities.update: the same hook."""
    vid, _ = _car(client)
    with db.tx() as conn:
        first = entities.insert(
            conn,
            entities.APPOINTMENTS,
            vid,
            entities.parse_form(entities.APPOINTMENTS, {"kind": "other", "title": "Wash", "due_date": "2026-12-05", "repeat_unit": "week"}),
        )
        entities.update(conn, entities.APPOINTMENTS, vid, first, {"done": 1})
        done_now = entities.insert(
            conn,
            entities.APPOINTMENTS,
            vid,
            entities.parse_form(
                entities.APPOINTMENTS, {"kind": "other", "title": "Walk", "due_date": "2026-12-01", "repeat_unit": "day", "done": "1"}
            ),
        )  # a new one that comes done (a log of what was done today)
    assert done_now
    open_rows = [(r["title"], r["due_date"]) for r in _rows(vid) if not r["done"]]
    assert open_rows == [("Wash", "2026-12-12"), ("Walk", "2026-12-05")]


# ---------------------------------------------------------------- the page


def test_the_list_says_how_it_repeats_and_has_a_check_button_for_every_open_one(client):
    vid, current = _car(client)
    weekly = _add(client, vid, repeat_unit="week")
    single = _add(client, vid, title="Insurance", due_date="2027-02-01")
    page = client.get(f"/v/{current}/e/appointments").text
    assert "Every week" in page and "Every 2 weeks" not in page
    assert f"/e/appointments/{weekly['id']}/done" in page and f"/e/appointments/{single['id']}/done" in page
    assert page.count('class="ap-rep"') == 1  # only the one that repeats says so
    _edit(client, vid, weekly, done="1")
    page = client.get(f"/v/{current}/e/appointments").text
    assert f"/e/appointments/{weekly['id']}/done" not in page  # one that is done has no check button
    assert page.count('class="ap-rep"') == 1  # the NEW one says it; the one that is done does not


def test_the_forms_offer_the_repetition_and_the_edit_form_shows_what_was_saved(client):
    vid, current = _car(client)
    first = _add(client, vid, repeat_unit="month", repeat_every="3", repeat_until="2028-01-01", repeat_from_done="1")
    page = client.get(f"/v/{current}/e/appointments").text
    assert page.count('name="repeat_unit"') == 2  # the form that adds one, and the form of the one that exists
    assert (
        '<option value="month" selected>' in page
        and 'name="repeat_every" value="3"' in page
        and 'name="repeat_until" value="2028-01-01"' in page
    )
    assert 'name="repeat_from_done" value="1" checked' in page
    for unit in ("day", "week", "month", "year"):
        assert f'<option value="{unit}"' in page
    assert first["id"]
    de = client.get(f"/v/{current}/e/appointments", headers={"Accept-Language": "de"}).text
    assert "rep-more" in de  # (the German words are in the catalog; the language of the page is the choice of the installation)


def test_a_refused_form_comes_back_with_what_was_typed_in_the_repetition(client):
    _vid, current = _car(client)
    sent = client.post(
        f"/v/{current}/e/appointments",
        data={
            "kind": "other",
            "title": "Car wash",
            "due_date": "2026-12-05",
            "repeat_unit": "week",
            "repeat_every": "100",
            "repeat_until": "2027-01-01",
        },
    )
    assert sent.status_code == 400
    assert (
        '<option value="week" selected>' in sent.text
        and 'name="repeat_every" value="100"' in sent.text
        and 'value="2027-01-01"' in sent.text
    )


# ---------------------------------------------------------------- the calendar of the page


def _items(cal, iso):
    return [it for week in cal["weeks"] for d in week if d["iso"] == iso for it in d["items"]]


def _month(vid, month="2026-12"):
    with db.tx() as conn:
        return appt_calendar.build(conn, vid, month, None, "en", T, TODAY)


def test_the_dates_that_follow_an_open_repeating_appointment_are_drawn_as_later(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week")
    cal = _month(vid)
    assert [it["status"] for it in _items(cal, "2026-12-05")] == ["soon"]  # the appointment itself, as it was
    for iso in (
        "2026-12-12",
        "2026-12-19",
        "2026-12-26",
        "2027-01-02",
    ):  # the days of the grid that belong to the next month are drawn, too
        assert [(it["id"], it["title"], it["status"]) for it in _items(cal, iso)] == [(first["id"], "Car wash", "later")], iso
    assert _items(cal, "2026-12-13") == [] and _items(cal, "2026-12-04") == []
    assert [it["status"] for it in _items(_month(vid, "2027-01"), "2027-01-09")] == ["later"]  # and in the month after


def test_nothing_is_drawn_for_the_past_for_one_that_counts_from_done_for_one_that_is_done_or_for_one_that_ends(client):
    vid, _ = _car(client)
    behind = _add(client, vid, title="Behind", due_date="2026-11-07", repeat_unit="week")
    from_done = _add(client, vid, title="From done", due_date="2026-12-08", repeat_unit="week", repeat_from_done="1")
    ending = _add(client, vid, title="Ending", due_date="2026-12-06", repeat_unit="week", repeat_until="2026-12-14")
    done = _add(client, vid, title="Done", due_date="2026-12-09", repeat_unit="week")
    with db.tx() as conn:
        conn.execute(
            "UPDATE appointments SET done = 1 WHERE id = ?", (done["id"],)
        )  # (done without the button: nothing is made, so nothing follows it)
    nov, dec = _month(vid, "2026-11"), _month(vid, "2026-12")
    assert (
        [it["status"] for it in _items(nov, "2026-11-07")] == ["overdue"]
        and _items(nov, "2026-11-14") == []
        and _items(nov, "2026-11-28") == []
    )
    assert [it["title"] for it in _items(dec, "2026-12-05")] == ["Behind"]  # the first Saturday after today: where the series would go on
    assert [it["title"] for it in _items(dec, "2026-12-12")] == ["Behind"]
    assert [it["title"] for it in _items(dec, "2026-12-08")] == ["From done"] and _items(
        dec, "2026-12-15"
    ) == []  # its own date only: its future cannot be told
    # nothing after the end date (14 December)
    assert [it["title"] for it in _items(dec, "2026-12-13")] == ["Ending"] and _items(dec, "2026-12-20") == []
    assert [(it["title"], it["status"]) for it in _items(dec, "2026-12-09")] == [("Done", "done")] and _items(dec, "2026-12-16") == []
    assert behind["id"] and from_done["id"] and ending["id"]


def test_a_month_that_repeats_is_drawn_above_the_grid_of_the_months_after(client):
    vid, _ = _car(client)
    row = _add(client, vid, title="Oil", due_date="2026-12", repeat_unit="month")
    assert [(it["id"], it["status"]) for it in _month(vid, "2027-02")["month_items"]] == [(row["id"], "later")]
    assert [it["status"] for it in _month(vid, "2026-12")["month_items"]] == ["soon"]


# ---------------------------------------------------------------- the file for a calendar app


def _ics(vid):
    with db.tx() as conn:
        return calendar_ics.build(conn, vid).decode()


def test_the_calendar_file_carries_the_rule_where_it_says_the_same_as_the_app(client):
    vid, _ = _car(client)
    _add(client, vid, title="Weekly", repeat_unit="week")
    _add(client, vid, title="Fortnight", due_date="2026-12-20", repeat_unit="week", repeat_every="2", repeat_until="2027-06-30")
    _add(client, vid, title="Monthly", due_date="2026-12-15", repeat_unit="month")
    _add(client, vid, title="Yearly", due_date="2027-03-02", repeat_unit="year", repeat_every="2")
    _add(client, vid, title="Daily", due_date="2026-12-06", repeat_unit="day")
    text = _ics(vid)
    rules = {}
    for block in text.split("BEGIN:VEVENT")[1:]:
        title = next(line for line in block.splitlines() if line.startswith("SUMMARY:")).split(": ", 1)[1]
        rules[title] = next((line for line in block.splitlines() if line.startswith("RRULE:")), None)
    assert rules == {
        "Weekly": "RRULE:FREQ=WEEKLY;INTERVAL=1",
        "Fortnight": "RRULE:FREQ=WEEKLY;INTERVAL=2;UNTIL=20270630",
        "Monthly": "RRULE:FREQ=MONTHLY;INTERVAL=1",
        "Yearly": "RRULE:FREQ=YEARLY;INTERVAL=2",
        "Daily": "RRULE:FREQ=DAILY;INTERVAL=1",
    }


def test_the_calendar_file_has_no_rule_where_it_would_say_something_else(client):
    vid, _ = _car(client)
    _add(client, vid, title="From done", repeat_unit="week", repeat_from_done="1")  # its dates depend on the day it is done
    _add(client, vid, title="Month only", due_date="2026-12", repeat_unit="month")
    # a calendar app would skip the months without a 31st
    _add(client, vid, title="End of month", due_date="2026-12-31", repeat_unit="month")
    _add(client, vid, title="Plain", due_date="2026-12-08")
    done = _add(client, vid, title="Done", due_date="2026-12-09", repeat_unit="week")
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET done = 1 WHERE id = ?", (done["id"],))
        single = calendar_ics.one(conn, vid, done["id"])
    assert "RRULE" not in _ics(vid)
    assert single is not None and b"RRULE" not in single[0]


def test_the_file_of_one_open_appointment_carries_its_rule_too(client):
    vid, _ = _car(client)
    row = _add(client, vid, repeat_unit="week")
    with db.tx() as conn:
        made = calendar_ics.one(conn, vid, row["id"])
    assert made is not None and b"RRULE:FREQ=WEEKLY;INTERVAL=1\r\n" in made[0]


# ---------------------------------------------------------------- the backup of the car


def test_a_restored_car_keeps_its_series_together_under_the_new_numbers(client):
    vid, current = _car(client)
    first = _add(client, vid, repeat_unit="week")
    client.post(f"/v/{current}/e/appointments/{first['id']}/done")  # the first one is done, the second one is open: one series
    _add(client, vid, title="Single", due_date="2027-01-01")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert _restore(client, data).status_code == 303
    with db.tx() as conn:
        copy = conn.execute("SELECT id FROM vehicles WHERE id != ?", (vid,)).fetchone()["id"]
        rows = [dict(r) for r in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? ORDER BY id", (copy,))]
    series = [r for r in rows if r["repeat_unit"]]
    assert len(rows) == 3 and len(series) == 2
    assert {r["series_id"] for r in series} == {series[0]["id"]}  # both point at the NEW number of the first one
    assert series[0]["id"] not in {first["id"]} and next(r for r in rows if r["title"] == "Single")["series_id"] is None
    assert [(r["done"], r["due_date"], r["repeat_unit"]) for r in series] == [(1, "2026-12-05", "week"), (0, "2026-12-12", "week")]


def test_a_backup_from_before_repeating_appointments_restores_without_a_rule(client):
    vid, _ = _car(client)
    _add(client, vid, title="Single", due_date="2027-01-01")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    doc = json.loads(zipfile.ZipFile(io.BytesIO(data)).read("vehicle.json"))
    for row in doc["tables"]["appointments"]:
        for column in ("repeat_unit", "repeat_every", "repeat_until", "repeat_from_done", "series_id"):
            row.pop(column, None)  # the columns did not exist yet
    old = io.BytesIO()
    with zipfile.ZipFile(old, "w") as z:
        z.writestr("vehicle.json", json.dumps(doc))
    assert _restore(client, old.getvalue()).status_code == 303
    with db.tx() as conn:
        rows = conn.execute("SELECT repeat_unit, repeat_from_done, series_id FROM appointments ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [(None, 0, None), (None, 0, None)]  # the car and its copy: no rule


# ---------------------------------------------------------------- what reads the open rows is unchanged


def test_the_reminders_and_the_dashboard_see_only_the_open_appointment_of_a_series(client):
    vid, _ = _car(client)
    first = _add(client, vid, repeat_unit="week")
    _edit(client, vid, first, done="1")
    with db.tx() as conn:
        items = summary.attention_items(conn, vid, TODAY)
    # a NEW row: a new message, not a silenced old one
    assert [(a.kind, a.title, a.item_id) for a in items] == [("appointment", "Car wash", _rows(vid)[1]["id"])]
