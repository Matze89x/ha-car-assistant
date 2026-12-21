"""What a tile of due things shows first: what is coming, then what was missed a short time ago, then the rest - and what has been late for a long time last
(summary.due_tier / due_order, appointment_outlook, workshop_outlook, rank_attention), and the pace of the car that puts days and kilometres in one order."""

from datetime import date, timedelta

from carassistant import modules, summary

REF = date(2026, 12, 4)


def _day(n: int) -> str:
    return (REF + timedelta(days=n)).isoformat()


def _appointments(conn, vehicle, *items, kind="other"):
    for title, n in items:
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, ?, ?, ?)", (vehicle, title, _day(n), kind))


def _readings(conn, vehicle, *items):
    """Odometer readings (days from REF, km)."""
    for n, km in items:
        summary.add_odometer(conn, vehicle, km, _day(n))


def test_where_a_due_thing_stands():
    tier = summary.due_tier
    item = summary.DueItem
    assert tier(item(1, "a", "soon", 5)) == 0  # coming: the next days
    assert tier(item(1, "a", "ok", 25.0)) == 0  # a job in kilometres that the pace of the car brings within a month counts as coming
    assert tier(item(1, "a", "overdue", -3)) == 1  # just missed
    assert tier(item(1, "a", "overdue", -30)) == 1  # (the limit itself is still "not for long")
    assert tier(item(1, "a", "ok", 120)) == 2  # further ahead
    assert tier(item(1, "a", "overdue", -31)) == 3  # late for long: set back


def test_what_is_coming_comes_first_and_what_has_been_late_for_long_comes_last(conn, vehicle):
    _appointments(conn, vehicle, ("First aid kit", -55), ("Insurance", 120), ("Inspection", 12), ("Tyres", -4), ("Tax", 200))
    out = summary.appointment_outlook(conn, vehicle, REF)
    assert [i.title for i in out["shown"]] == ["Inspection", "Tyres", "Insurance"]  # coming, just missed, further ahead: three at most
    assert out["more"] == 1 and out["more_late"] == 1  # what was left out: one more to come (Tax) and one long late (the kit)


def test_a_date_that_is_late_for_long_is_set_back_but_never_hidden(conn, vehicle):
    _appointments(conn, vehicle, ("First aid kit", -55))
    out = summary.appointment_outlook(conn, vehicle, REF)
    assert [i.title for i in out["shown"]] == ["First aid kit"] and out["more"] == 0 and out["more_late"] == 0
    _appointments(conn, vehicle, ("Inspection", 12), ("Insurance", 120), ("Tax", 200))
    out = summary.appointment_outlook(conn, vehicle, REF)
    assert [i.title for i in out["shown"]] == ["Inspection", "Insurance", "Tax"]  # three come before it ...
    assert out["more"] == 0 and out["more_late"] == 1  # ... it is still counted


def test_of_the_dates_that_are_late_for_long_the_least_late_comes_first(conn, vehicle):
    _appointments(conn, vehicle, ("Very old", -400), ("Old", -60), ("Older", -90))
    assert [i.title for i in summary.appointment_outlook(conn, vehicle, REF)["shown"]] == ["Old", "Older", "Very old"]


def test_a_done_date_is_not_in_the_tile_and_only_dates_are(conn, vehicle):
    _appointments(conn, vehicle, ("Done", 3), ("Open", 9))
    conn.execute("UPDATE appointments SET done = 1 WHERE title = 'Done'")
    conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, 'Oil', 12, ?)", (vehicle, _day(-400)))
    assert [i.title for i in summary.appointment_outlook(conn, vehicle, REF)["shown"]] == ["Open"]  # a job of the plan is no date


def test_the_pace_of_the_car_from_its_readings(conn, vehicle):
    assert summary.km_per_day(conn, vehicle, REF) is None  # no reading
    _readings(conn, vehicle, (-100, 19500), (0, 24500))
    assert summary.km_per_day(conn, vehicle, REF) == 50.0
    _readings(conn, vehicle, (-50, 240000))  # a typo in the middle does not make the car fast
    assert summary.km_per_day(conn, vehicle, REF) == 50.0


def test_no_pace_from_readings_that_are_too_close_or_show_no_driving(conn, vehicle):
    _readings(conn, vehicle, (-5, 20000), (0, 20400))  # five days say nothing about a pace
    assert summary.km_per_day(conn, vehicle, REF) is None
    conn.execute("DELETE FROM odometer")
    _readings(conn, vehicle, (-100, 20000), (0, 20000))  # the car has not moved
    assert summary.km_per_day(conn, vehicle, REF) is None
    conn.execute("DELETE FROM odometer")
    _readings(conn, vehicle, (-300, 10000), (-200, 12000), (0, 12100))  # only the past half year counts: one reading in it, no pace
    assert summary.km_per_day(conn, vehicle, REF) is None


def _task(conn, vehicle, title, *, km=None, months=None, last_date=None, last_km=None):
    conn.execute(
        "INSERT INTO tasks(vehicle_id, title, interval_km, interval_months, last_date, last_km) VALUES(?, ?, ?, ?, ?, ?)",
        (vehicle, title, km, months, last_date, last_km),
    )


def _plan(conn, vehicle):
    """A plan: oil (500 km to go), wipers (16 days), brake fluid (41 days), belt (far away) - and a job that was never done."""
    _task(conn, vehicle, "Oil", km=15000, last_km=10000)
    _task(conn, vehicle, "Wipers", months=12, last_date="2025-12-20")
    _task(conn, vehicle, "Brake fluid", months=24, last_date="2025-01-14")
    _task(conn, vehicle, "Belt", km=100000, last_km=0)
    _task(conn, vehicle, "Never done", months=12)


def test_the_workshop_shows_the_job_that_comes_first_and_those_near_their_limit(conn, vehicle):
    _readings(conn, vehicle, (-100, 19500), (0, 24500))  # 50 km a day: the 500 km of the oil are ten days
    _plan(conn, vehicle)
    out = summary.workshop_outlook(conn, vehicle, 24500, REF)
    assert [i.title for i in out["shown"]] == ["Oil", "Wipers"] and out[
        "more"
    ] == 0  # brake fluid and belt are far from their limit: not shown
    oil = out["shown"][0]
    assert oil.status == "soon" and oil.km_left == 500 and oil.lead == "km" and round(oil.when) == 10 and oil.pct == 97


def test_days_and_kilometres_stand_in_one_order_at_the_pace_of_the_car(conn, vehicle):
    _readings(
        conn, vehicle, (-100, 23500), (0, 24500)
    )  # a slow car: 10 km a day - the 500 km of the oil are fifty days, the wipers come first
    _plan(conn, vehicle)
    out = summary.workshop_outlook(conn, vehicle, 24500, REF)
    assert [i.title for i in out["shown"]] == ["Wipers", "Oil"]
    assert out["shown"][0].lead == "days" and out["shown"][1].lead == "km"


def test_the_workshop_without_a_pace_counts_with_an_ordinary_one(conn, vehicle):
    summary.add_odometer(conn, vehicle, 24500, _day(0))  # one reading: no pace yet
    _plan(conn, vehicle)
    out = summary.workshop_outlook(conn, vehicle, 24500, REF)
    assert [i.title for i in out["shown"]] == ["Oil", "Wipers"]  # 500 km at 40 a day: twelve days


def test_the_workshop_shows_at_most_two_near_jobs_after_the_first_and_counts_the_rest(conn, vehicle):
    for n, title in enumerate(("A", "B", "C", "D", "E")):
        _task(conn, vehicle, title, months=12, last_date=summary.add_months(REF + timedelta(days=5 + n), -12).isoformat())
    _task(conn, vehicle, "Far", months=12, last_date=summary.add_months(REF + timedelta(days=200), -12).isoformat())
    out = summary.workshop_outlook(conn, vehicle, None, REF)
    assert [i.title for i in out["shown"]] == ["A", "B", "C"] and out[
        "more"
    ] == 2  # D and E are near, too; "Far" is no business of the tile


def test_a_job_that_is_overdue_for_long_does_not_cover_what_is_coming(conn, vehicle):
    _task(conn, vehicle, "Forgotten", months=12, last_date=summary.add_months(REF - timedelta(days=90), -12).isoformat())
    _task(conn, vehicle, "Soon", months=12, last_date=summary.add_months(REF + timedelta(days=9), -12).isoformat())
    out = summary.workshop_outlook(conn, vehicle, None, REF)
    assert [i.title for i in out["shown"]] == ["Soon", "Forgotten"] and out["shown"][1].status == "overdue"


def test_a_muted_job_and_a_plan_that_is_switched_off_show_nothing(conn, vehicle):
    _task(conn, vehicle, "Soon", months=12, last_date=summary.add_months(REF + timedelta(days=9), -12).isoformat())
    conn.execute("UPDATE tasks SET muted = 1")
    soonest = {"late": False, "days_min": None, "kms_min": None}
    nothing = {"shown": [], "more": 0, "deep": [], "deep_more": 0, **soonest, "rest": soonest}
    assert summary.workshop_outlook(conn, vehicle, None, REF) == nothing
    conn.execute("UPDATE tasks SET muted = 0")
    assert [i.title for i in summary.workshop_outlook(conn, vehicle, None, REF)["shown"]] == ["Soon"]
    modules.set_vehicle_enabled(conn, vehicle, "tasks", False)
    assert summary.workshop_outlook(conn, vehicle, None, REF) == nothing


def test_the_list_of_what_needs_attention_follows_the_same_order(conn, vehicle):
    _appointments(conn, vehicle, ("First aid kit", -55), ("Inspection", 12), ("Insurance", -4))
    _task(conn, vehicle, "Wipers", months=12, last_date=summary.add_months(REF + timedelta(days=3), -12).isoformat())
    items = summary.attention_items(conn, vehicle, REF)
    assert [a.title for a in items][:2] == ["First aid kit", "Insurance"]  # the plain list (reminders, interfaces): overdue first
    ranked = summary.rank_attention(conn, vehicle, items, REF)
    assert [a.title for a in ranked] == [
        "Wipers",
        "Inspection",
        "Insurance",
        "First aid kit",
    ]  # the list on Home: coming first, late for long last


def test_every_kind_of_due_thing_has_one_home_in_the_summary(conn, vehicle):
    _appointments(conn, vehicle, ("HU", 12), kind="inspection")
    _appointments(conn, vehicle, ("First aid kit", -55), ("Insurance", 9))
    _task(conn, vehicle, "Overdue job", months=12, last_date=summary.add_months(REF - timedelta(days=5), -12).isoformat())
    _task(conn, vehicle, "Soon job", months=12, last_date=summary.add_months(REF + timedelta(days=5), -12).isoformat())
    car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    s = summary.vehicle_summary(conn, car, REF)
    assert s["tasks_overdue"] == 1 and s["tasks_soon"] == 1  # the jobs of the plan, and only they, count as jobs
    assert "safety_due" not in s  # no date belongs to the Security page - the inspection is an appointment like the others
    assert s["overdue"] == 2 and s["soon"] == 3 and len(s["attention"]) == 5  # the list of everything stays whole (reminders, interfaces)
