"""When a person is told about a date or a job (notify.py): the first message ``lead`` days before it is due (the person's choice, per car), one on the day, one
when it is a week late - each ONCE, never repeated every few days, however long it stays open; the hour of the day the person chose holds the dates back (the
regular check of the worker says ``scheduled``); a repeating date that comes sooner than the lead time is told on the day only; a job in kilometres is counted
in days at the pace of the car; the choice is made on the settings page per person and car."""

import json
from datetime import date, datetime, timedelta

from starlette.datastructures import FormData
from tests.test_user_notify import _admin
from tests.test_web import create_vehicle

from carassistant import accounts, db, ha, notify, summary, trips

TODAY = date(2026, 12, 4)


def at(hour: int, day: int = 0) -> datetime:
    """A moment of the day ``day`` days after TODAY at ``hour`` o'clock in the zone of the machine (the check reads the hour of the day in the zone of the system)."""
    return (datetime(2026, 12, 4, hour, 30) + timedelta(days=day)).astimezone()


def _person(conn, monkeypatch, events=("appointment", "maint_due")):
    """A person who is told through a Home Assistant notify service; the messages that reach it are collected in ``told``."""
    uid = accounts.create_user(conn, "owner", "correct horse battery staple", admin=True)
    notify.save_service(conn, uid, "mobile_app_x")
    conn.execute("UPDATE user_notify SET events = ? WHERE user_id = ?", (json.dumps(list(events)), uid))
    told: list[str] = []
    monkeypatch.setattr(ha, "network_port", lambda: (True, None))  # no port: the Home Assistant service
    monkeypatch.setattr(notify.ha, "call_service", lambda domain, service, payload: told.append(payload["message"]) or (True, ""))
    return uid, told


def _day(monkeypatch, n: int) -> None:
    """Today is ``n`` days after TODAY (the dates are read against it)."""
    monkeypatch.setattr(summary, "today", lambda: TODAY + timedelta(days=n))


def _appointment(conn, vehicle, title: str, days: int, **more) -> int:
    cols = ["vehicle_id", "title", "due_date", *more]
    marks = ",".join("?" * len(cols))
    return conn.execute(
        f"INSERT INTO appointments({','.join(cols)}) VALUES({marks})",
        (vehicle, title, (TODAY + timedelta(days=days)).isoformat(), *more.values()),
    ).lastrowid


def _told_on(conn, monkeypatch, told: list[str], days: range, hour: int = 12, **kw) -> list[tuple[int, str]]:
    """Go through the days one by one and collect (day, message) of everything that was told."""
    out = []
    for n in days:
        _day(monkeypatch, n)
        notify._recent.clear()
        before = len(told)
        notify.check_all(conn, at(hour, n), **kw)
        out += [(n, m) for m in told[before:]]
    return out


def test_a_date_is_told_once_before_once_on_the_day_and_once_a_week_late_and_never_again(conn, vehicle, monkeypatch):
    _uid, told = _person(conn, monkeypatch)
    _appointment(conn, vehicle, "Fire extinguisher", 40)
    got = _told_on(conn, monkeypatch, told, range(0, 120))
    assert got == [  # the usual lead time is 30 days; the stages are told once each - months of being late bring nothing more
        (10, "Fire extinguisher: due in 30 days"),
        (40, "Fire extinguisher: due today"),
        (47, "Fire extinguisher: 7 days overdue"),
    ]


def test_what_is_seen_for_the_first_time_already_late_is_told_once_not_three_times(conn, vehicle, monkeypatch):
    _uid, told = _person(conn, monkeypatch)
    _appointment(conn, vehicle, "First aid kit", -60)
    got = _told_on(conn, monkeypatch, told, range(0, 40))
    assert got == [(0, "First aid kit: 60 days overdue")]


def test_a_date_that_is_moved_is_a_new_occasion_and_told_again(conn, vehicle, monkeypatch):
    """What was told is remembered by the date it was told FOR: the same appointment moved to another day (or a deleted one whose number comes back) has its stages again."""
    _uid, told = _person(conn, monkeypatch)
    appointment = _appointment(conn, vehicle, "Inspection", 10)
    _day(monkeypatch, 0)
    assert notify.check_all(conn, at(12)) == 1 and told == ["Inspection: due in 10 days"]
    assert notify.check_all(conn, at(13)) == 0
    conn.execute(
        "UPDATE appointments SET due_date = ? WHERE id = ?", ((TODAY + timedelta(days=45)).isoformat(), appointment)
    )  # moved to a later day
    assert _told_on(conn, monkeypatch, told, range(0, 40)) == [(15, "Inspection: due in 30 days")]  # told again when it is 30 days away
    conn.execute("DELETE FROM appointments WHERE id = ?", (appointment,))
    again = _appointment(conn, vehicle, "Inspection", 45)  # the number of a deleted row is used again
    assert again == appointment
    assert _told_on(conn, monkeypatch, told, range(0, 20)) == []  # (the same date, the same occasion: told already)


def test_a_job_that_is_done_again_is_told_again_when_it_is_next_due(conn, vehicle, monkeypatch):
    _uid, told = _person(conn, monkeypatch, events=("maint_due",))
    job = conn.execute(
        "INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, 'Oil', 12, ?)",
        (vehicle, (TODAY - timedelta(days=345)).isoformat()),
    ).lastrowid
    assert _told_on(conn, monkeypatch, told, range(0, 27)) == [
        (0, "Oil: due in 20 days"),
        (20, "Oil: due today"),
    ]  # (a week late would be the third stage: day 27)
    conn.execute(
        "UPDATE tasks SET last_date = ? WHERE id = ?", ((TODAY + timedelta(days=20)).isoformat(), job)
    )  # done on the day: the next one is a year away
    got = _told_on(conn, monkeypatch, told, range(20, 390))
    assert got == [
        (355, "Oil: due in 30 days"),
        (385, "Oil: due today"),
    ]  # 30 days before the next year, and on its day: each stage once more


def test_the_lead_time_is_chosen_per_person_and_car_and_the_usual_is_30_days(conn, vehicle, monkeypatch):
    uid, told = _person(conn, monkeypatch)
    other = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Other Car', 'petrol')").lastrowid
    assert notify.lead_days(conn, uid, vehicle) == 30 and notify.lead_days(conn, None, vehicle) == 30
    form = FormData(
        [
            (f"ev_{vehicle}", "appointment"),
            (f"ev_{other}", "appointment"),
            ("ev_new", "appointment"),
            (f"lead_{vehicle}", "7"),
            (f"lead_{other}", "14"),
        ]
    )
    notify.save_matrix(conn, uid, form)
    assert (notify.lead_days(conn, uid, vehicle), notify.lead_days(conn, uid, other)) == (7, 14)  # each car has its own
    assert notify.lead_days(conn, uid + 1, vehicle) == 30  # (somebody else keeps the usual)
    _appointment(conn, vehicle, "Insurance", 12)
    other_date = conn.execute(
        "INSERT INTO appointments(vehicle_id, title, due_date) VALUES(?, 'Inspection', ?)",
        (other, (TODAY + timedelta(days=12)).isoformat()),
    ).lastrowid
    assert other_date
    _day(monkeypatch, 0)
    notify.check_all(conn, at(12))
    assert told == ["Inspection: due in 12 days"]  # 12 days ahead is inside the 14 days of one car, not inside the 7 days of the other


def test_a_car_added_later_starts_with_the_choice_for_new_cars_and_a_wrong_value_is_no_choice(conn, vehicle):
    uid = accounts.create_user(conn, "owner", "correct horse battery staple", admin=True)
    notify.save_service(conn, uid, "mobile_app_x")
    notify.save_matrix(conn, uid, FormData([("lead_new", "3")]))
    later = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Later Car', 'petrol')").lastrowid
    assert notify.lead_days(conn, uid, later) == 3  # no row of its own yet: what the person chose for the cars added later
    for wrong in ("5", "0", "-1", "abc", "", "1000"):
        notify.save_matrix(conn, uid, FormData([(f"lead_{vehicle}", wrong), ("lead_new", wrong), ("at_hour", wrong)]))
        assert notify.lead_days(conn, uid, vehicle) == 30 and notify.lead_days(conn, uid, later) == 30 and notify.at_hour(conn, uid) == 8, (
            wrong
        )
    notify.save_matrix(conn, uid, FormData([(f"lead_{vehicle}", "1")]))
    matrix = notify.matrix(conn, uid)
    assert [c["lead"] for c in matrix["cars"] if c["id"] == vehicle] == [1] and matrix["leads"] == (1, 3, 7, 14, 30)


def test_the_dates_wait_for_the_hour_of_the_person_but_what_happens_now_does_not(conn, vehicle, monkeypatch):
    _uid, told = _person(conn, monkeypatch, events=("appointment", "trip_end"))
    _day(monkeypatch, 0)
    _appointment(conn, vehicle, "Inspection", 0)
    day = TODAY.isoformat()
    for i in range(8):  # a drive of a few kilometres, long ago enough to count as finished
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon) VALUES(?, ?, ?, 8.0)",
            (vehicle, f"{day}T10:{i:02d}:00+00:00", 50.0 + i * 0.01),
        )
    assert trips.from_track(conn, vehicle, datetime.fromisoformat(f"{day}T12:00:00+00:00")) == 1
    assert notify.check_all(conn, at(7), scheduled=True) == 1  # 7:30 - the usual hour is 8: the trip is told, the date is not
    assert len(told) == 1 and "Inspection" not in told[0]
    assert notify.check_all(conn, at(8), scheduled=True) == 1  # 8:30
    assert told[-1] == "Inspection: due today"
    assert notify.check_all(conn, at(9), scheduled=True) == 0  # (once)


def test_a_person_who_chose_the_evening_is_told_in_the_evening_and_everything_is_told_when_nobody_says_scheduled(
    conn, vehicle, monkeypatch
):
    uid, told = _person(conn, monkeypatch)
    conn.execute("UPDATE user_notify SET at_hour = 18 WHERE user_id = ?", (uid,))
    _day(monkeypatch, 0)
    _appointment(conn, vehicle, "Inspection", 0)
    assert notify.check_all(conn, at(17), scheduled=True) == 0 and notify.check_all(conn, at(9), scheduled=True) == 0
    assert notify.check_all(conn, at(18), scheduled=True) == 1 and told == ["Inspection: due today"]
    conn.execute("DELETE FROM notify_state")
    notify._recent.clear()
    assert notify.check_all(conn, at(3)) == 1  # a test or a button: no hour to wait for


def test_the_sensor_of_home_assistant_waits_for_the_usual_hour_too(conn, vehicle, monkeypatch):
    from tests.test_mqtt import _publisher

    from carassistant import mqtt_ha

    monkeypatch.setenv("MQTT_SENSORS", "1")
    monkeypatch.setattr(mqtt_ha, "publisher", _publisher())
    _day(monkeypatch, 0)
    _appointment(conn, vehicle, "Inspection", 0)
    assert (
        notify.check_all(conn, at(7), scheduled=True) == 0 and db.get_setting(conn, f"mqtt.notice.{vehicle}") is None
    )  # (nobody is signed up: only the sensor)
    assert notify.check_all(conn, at(8), scheduled=True) == 1
    assert json.loads(db.get_setting(conn, f"mqtt.notice.{vehicle}"))["text"] == "Inspection: due today"


def test_a_repeating_date_that_comes_sooner_than_the_lead_time_is_told_on_the_day_only(conn, vehicle, monkeypatch):
    _uid, told = _person(conn, monkeypatch)
    _appointment(conn, vehicle, "Car wash", 7, repeat_unit="week", repeat_every=1)
    got = _told_on(conn, monkeypatch, told, range(0, 10))
    assert got == [(7, "Car wash: due today")]  # a week ahead would only say what the last one said


def test_a_repeating_date_that_comes_less_often_than_the_lead_time_is_told_before_as_well(conn, vehicle, monkeypatch):
    uid, told = _person(conn, monkeypatch)
    _appointment(conn, vehicle, "Inspection", 40, repeat_unit="year", repeat_every=1)
    _appointment(
        conn, vehicle, "Oil level", 40, repeat_unit="month", repeat_every=1
    )  # a month is 30 days: not further away than the 30 of the lead time
    got = _told_on(conn, monkeypatch, told, range(0, 41))
    assert got == [
        (10, "Inspection: due in 30 days"),
        (40, "Inspection: due today\nOil level: due today"),
    ]  # (one message for a car lists what is due)
    conn.execute("UPDATE user_notify SET lead_days = 7 WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM notify_state")
    told.clear()
    got = _told_on(conn, monkeypatch, told, range(0, 41))
    assert (
        33,
        "Inspection: due in 7 days\nOil level: due in 7 days",
    ) in got  # with a shorter lead time the month is longer than it: the early message is told


def test_every_date_of_a_series_is_told_on_its_own(conn, vehicle, monkeypatch):
    """Marking a date as done makes the next one with a number of its own: it has its own stages."""
    _uid, told = _person(conn, monkeypatch)
    first = _appointment(conn, vehicle, "Car wash", 0, repeat_unit="week", repeat_every=1)
    _day(monkeypatch, 0)
    assert notify.check_all(conn, at(12)) == 1 and told == ["Car wash: due today"]
    conn.execute("UPDATE appointments SET done = 1 WHERE id = ?", (first,))
    second = _appointment(conn, vehicle, "Car wash", 7, repeat_unit="week", repeat_every=1)
    assert second != first
    got = _told_on(conn, monkeypatch, told, range(1, 10))
    assert got == [(7, "Car wash: due today")]


def test_a_job_in_kilometres_is_counted_in_days_at_the_pace_of_the_car(conn, vehicle, monkeypatch):
    """The car has no pace of its own yet: the ordinary 40 km a day (summary.DEFAULT_KM_PER_DAY), as the tile Workshop counts."""
    uid, told = _person(conn, monkeypatch, events=("maint_due",))
    conn.execute("UPDATE user_notify SET lead_days = 7 WHERE user_id = ?", (uid,))
    conn.execute("INSERT INTO tasks(vehicle_id, title, interval_km, last_km) VALUES(?, 'Oil', 15000, 0)", (vehicle,))
    _day(monkeypatch, 0)
    out = []
    for km in (
        14000,
        14500,
        14800,
        14900,
        15100,
        15250,
        15400,
    ):  # 25 days away, 12 days, 5 days, 2 days, 100 km late, 250 km late (6 days), 400 km late (10 days)
        conn.execute(
            "INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES(?, ?, ?, 'manual')", (vehicle, TODAY.isoformat(), km)
        )
        notify._recent.clear()
        before = len(told)
        notify.check_all(conn, at(12))
        out += [(km, m) for m in told[before:]]
    assert [km for km, _m in out] == [
        14800,
        15100,
        15400,
    ]  # inside the 7 days (5 days left); on the day (late); a week late (400 km = 10 days)
    assert out[0][1].startswith("Oil: ") and "200" in out[0][1]


def test_the_person_chooses_on_the_settings_page_and_a_wrong_value_is_no_choice(client):
    uid = _admin(client)
    vid = create_vehicle(client, "Choice Car")
    page = client.get("/settings/user").text
    assert f'name="lead_{vid}"' in page and 'name="lead_new"' in page and 'name="at_hour"' in page
    assert f'<select name="lead_{vid}"><option value="1" >1 day before</option>' in page.replace(
        "\n", " "
    )  # the choices, in this order ...
    assert (
        '<option value="30" selected>30 days before</option>' in page and '<option value="8" selected>08:00</option>' in page
    )  # ... the usual is chosen
    r = client.post(
        "/settings/notifications/matrix",
        data={f"ev_{vid}": ["appointment"], f"lead_{vid}": "7", "lead_new": "3", "at_hour": "18"},
    )
    assert r.status_code == 303
    with db.tx() as conn:
        assert (notify.lead_days(conn, uid, vid), notify.at_hour(conn, uid)) == (7, 18)
        assert notify.matrix(conn, uid)["lead"] == 3
    page = client.get("/settings/user").text
    assert '<option value="7" selected>1 week before</option>' in page and '<option value="18" selected>18:00</option>' in page
    assert '<option value="3" selected>3 days before</option>' in page  # (the choice for the cars added later)
    client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["appointment"], f"lead_{vid}": "6", "at_hour": "99"})
    with db.tx() as conn:
        assert (notify.lead_days(conn, uid, vid), notify.at_hour(conn, uid)) == (30, 8)  # not one of the choices: the usual


def test_the_messages_say_today_and_one_day_in_the_words_of_the_language():
    from carassistant import i18n

    en, de = i18n.translator("en"), i18n.translator("de")
    assert [en("notify.in_days", n=n) for n in (0, 1, 3)] == ["due today", "due in 1 day", "due in 3 days"]
    assert [de("notify.in_days", n=n) for n in (0, 1, 3)] == ["heute fällig", "in 1 Tag fällig", "in 3 Tagen fällig"]
    assert [en("notify.overdue_days", n=n) for n in (1, 7)] == ["1 day overdue", "7 days overdue"]
    assert [de("notify.overdue_days", n=n) for n in (1, 7)] == ["1 Tag überfällig", "7 Tage überfällig"]
