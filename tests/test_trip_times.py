"""The start and end time of a trip: both can be typed (new and edit), a time set by hand is never written over by positions that arrive late, a drive over
midnight keeps its duration everywhere, and a recording that began late gets a SUGGESTED start that a person takes or dismisses (never a silent change)."""

import os
import time
from datetime import UTC, date, datetime, timedelta

import pytest

from carassistant import db, entities, mcp, trips, tripstats, vehiclebackup

BASE = datetime(2026, 12, 3, 6, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def tz_utc():
    old = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    time.tzset()
    yield
    if old is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = old
    time.tzset()


def _track(conn, vid: int, start: datetime, lat0: float, count: int, step_s: int = 60, dlat: float = 0.009) -> datetime:
    """``count`` positions, one a minute and about 1 km apart (0.009 degrees of latitude); the time of the last one."""
    when = start
    for i in range(count):
        when = start + timedelta(seconds=i * step_s)
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon) VALUES(?,?,?,?)",
            (vid, when.isoformat(timespec="seconds"), round(lat0 + i * dlat, 6), 13.4),
        )
    return when


def _trip(conn, vid: int):
    """The newest trip of the car (by its number)."""
    return conn.execute("SELECT * FROM trips WHERE vehicle_id = ? ORDER BY id DESC LIMIT 1", (vid,)).fetchone()


def _parked_at_52_50(conn, vid: int, day: datetime = BASE) -> None:
    """A first drive that ends at 52.50 at 08:00: where the car was last seen."""
    end = _track(conn, vid, day + timedelta(hours=1, minutes=49), 52.401, 12)  # 07:49 .. 08:00
    assert trips.from_track(conn, vid, end + timedelta(minutes=30)) == 1


def _late_recording(conn, vid: int, at: datetime, lat0: float = 52.52, count: int = 10):
    """A drive whose first position is at ``lat0`` (52.52 is about 2.2 km from where the car stood)."""
    end = _track(conn, vid, at, lat0, count)
    assert trips.from_track(conn, vid, end + timedelta(minutes=30)) == 1
    return _trip(conn, vid)


def _save(conn, vid: int, row, **changed) -> None:
    """Saves a trip the way the form does: every field of the form, with ``changed`` on top."""
    form = {f.name: "" if row[f.name] is None else str(row[f.name]) for f in entities.TRIPS.fields}
    form.update(changed)
    entities.update(conn, entities.TRIPS, vid, row["id"], entities.parse_form(entities.TRIPS, form))


NOON = BASE + timedelta(hours=6)  # 12:00


# ------------------------------------------------------------------ over midnight


@pytest.mark.parametrize(
    "start, end, minutes",
    [
        ("23:50", "00:20", 30),
        ("08:00", "08:45", 45),
        ("08:00", "08:00", 0),
        ("00:00", "23:59", 1439),
        (None, "08:00", None),
        ("8", "9", None),
    ],
)
def test_the_minutes_of_a_trip_count_over_midnight(start, end, minutes):
    assert trips.minutes_between(start, end) == minutes


def test_the_analysis_counts_a_drive_over_midnight(conn, vehicle):
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km) VALUES(?, ?, '23:40', '00:10', 30)",
        (vehicle, (date.today() - timedelta(days=1)).isoformat()),
    )
    got = tripstats.analyse(conn, vehicle, "30", lambda km: km)
    assert got["minutes"] == 30 and got["avg_kmh"] == 60


def test_the_values_of_the_trip_computer_find_a_drive_over_midnight(conn, vehicle):
    """The date of a trip is that of its START: the car's own values, told at the end (after midnight), still belong to it."""
    end = BASE.replace(hour=0, minute=20) + timedelta(days=1)
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km) VALUES(?, ?, '23:50', '00:20', 20)",
        (vehicle, BASE.date().isoformat()),
    )
    conn.execute(
        "INSERT INTO trip_summaries(vehicle_id, ts, distance_km, avg_kmh) VALUES(?, ?, 20, 40)",
        (vehicle, end.isoformat(timespec="seconds")),
    )
    assert trips.attach_summaries(conn, vehicle, end) == 1
    assert _trip(conn, vehicle)["avg_kmh"] == 40


# ------------------------------------------------------------------ times set by hand


def test_a_changed_time_is_marked_and_other_changes_are_not(conn, vehicle):
    _late_recording(conn, vehicle, NOON)
    row = _trip(conn, vehicle)
    _save(conn, vehicle, row, purpose="Shop", category="business")
    assert (_trip(conn, vehicle)["start_manual"], _trip(conn, vehicle)["end_manual"]) == (0, 0)
    _save(conn, vehicle, _trip(conn, vehicle), start_time="11:40")
    assert (_trip(conn, vehicle)["start_manual"], _trip(conn, vehicle)["end_manual"]) == (1, 0)
    _save(conn, vehicle, _trip(conn, vehicle), end_time="12:30")
    assert (_trip(conn, vehicle)["start_manual"], _trip(conn, vehicle)["end_manual"]) == (1, 1)


def test_a_changed_date_counts_as_a_changed_start(conn, vehicle):
    _late_recording(conn, vehicle, NOON)
    _save(conn, vehicle, _trip(conn, vehicle), date="2026-12-02")
    assert _trip(conn, vehicle)["start_manual"] == 1


def test_a_time_changed_through_the_assistant_tools_is_marked_too(conn, vehicle):
    _late_recording(conn, vehicle, NOON)
    mcp.t_update_entry(conn, {"vehicle": vehicle, "kind": "trips", "id": _trip(conn, vehicle)["id"], "values": {"end_time": "12:45"}})
    assert (_trip(conn, vehicle)["start_manual"], _trip(conn, vehicle)["end_manual"]) == (0, 1)


@pytest.mark.parametrize("by_hand", [False, True])
def test_late_start_positions_leave_a_start_set_by_hand(conn, vehicle, by_hand):
    _late_recording(conn, vehicle, NOON)
    if by_hand:
        _save(conn, vehicle, _trip(conn, vehicle), start_time="11:30")
    before = _trip(conn, vehicle)
    _track(conn, vehicle, NOON - timedelta(minutes=4), 52.484, 4)  # the first minutes arrive late: 11:56 .. 11:59
    trips.from_track(conn, vehicle, NOON + timedelta(hours=1))
    after = _trip(conn, vehicle)
    assert after["id"] == before["id"] and after["distance_km"] > before["distance_km"] and after["start_place"] != before["start_place"]
    assert after["start_time"] == ("11:30" if by_hand else "11:56")


@pytest.mark.parametrize("by_hand", [False, True])
def test_a_drive_that_goes_on_leaves_an_end_set_by_hand(conn, vehicle, by_hand):
    end = _track(conn, vehicle, NOON, 52.50, 10)  # 12:00 .. 12:09
    assert trips.from_track(conn, vehicle, end + timedelta(minutes=11)) == 1  # closed by silence
    if by_hand:
        _save(conn, vehicle, _trip(conn, vehicle), end_time="12:12")
    before = _trip(conn, vehicle)
    rest = _track(conn, vehicle, end + timedelta(minutes=8), 52.60, 5)  # 12:17 .. 12:21: the rest of the same drive
    assert trips.from_track(conn, vehicle, rest + timedelta(minutes=11)) == 0
    after = _trip(conn, vehicle)
    assert after["distance_km"] > before["distance_km"] and after["end_place"] != before["end_place"]
    assert after["end_time"] == ("12:12" if by_hand else "12:21")


# ------------------------------------------------------------------ the suggested start


def test_a_recording_that_began_late_gets_a_suggestion_and_stays_as_it_is(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    row = _late_recording(conn, vehicle, NOON)
    assert row["start_time"] == "12:00" and row["start_manual"] == 0
    assert trips.suggested_start(row) == {"date": "2026-12-03", "time": "11:57"}  # 2.2 km at the drive's own 60 km/h


def test_taking_the_suggestion_takes_the_time_only(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    before = _late_recording(conn, vehicle, NOON)
    assert trips.answer_estimate(conn, vehicle, before["id"], True)
    after = _trip(conn, vehicle)
    assert (after["date"], after["start_time"], after["start_manual"], after["start_est"]) == ("2026-12-03", "11:57", 1, None)
    for column in ("end_time", "start_place", "end_place", "distance_km", "end_manual"):
        assert after[column] == before[column], column
    assert trips.answer_estimate(conn, vehicle, before["id"], True) and _trip(conn, vehicle)["start_time"] == "11:57"


def test_dismissing_the_suggestion_changes_nothing(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    before = _late_recording(conn, vehicle, NOON)
    assert trips.answer_estimate(conn, vehicle, before["id"], False)
    after = _trip(conn, vehicle)
    assert dict(after) == {**dict(before), "start_est": None}
    assert not trips.answer_estimate(conn, vehicle + 1, before["id"], True)  # not a trip of another car


def test_a_time_typed_by_hand_ends_the_suggestion(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    _late_recording(conn, vehicle, NOON)
    _save(conn, vehicle, _trip(conn, vehicle), purpose="Shop")
    assert _trip(conn, vehicle)["start_est"]  # (other changes leave it)
    _save(conn, vehicle, _trip(conn, vehicle), start_time="11:50")
    assert _trip(conn, vehicle)["start_est"] is None


@pytest.mark.parametrize("lat0", [52.501, 52.504, 52.70])  # the parking spot, 450 m from it, 22 km from it
def test_no_suggestion_without_a_clear_gap_or_from_too_far(conn, vehicle, lat0):
    _parked_at_52_50(conn, vehicle)
    assert _late_recording(conn, vehicle, NOON, lat0)["start_est"] is None


def test_the_first_drive_of_a_car_gets_no_suggestion(conn, vehicle):
    assert _late_recording(conn, vehicle, NOON)["start_est"] is None


def test_the_suggestion_is_never_before_the_car_was_last_seen(conn, vehicle):
    end = _track(conn, vehicle, NOON - timedelta(minutes=26), 52.401, 12)  # arrives at 52.50 at 11:45
    assert end == NOON - timedelta(minutes=15) and trips.from_track(conn, vehicle, NOON) == 1
    row = _late_recording(conn, vehicle, NOON, 52.65)  # 16.7 km at 60 km/h would be 11:43
    assert trips.suggested_start(row)["time"] == "11:46"


def test_the_cars_own_longer_duration_makes_the_suggestion_more_exact(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    row = _late_recording(conn, vehicle, NOON)  # 12:00 .. 12:09
    conn.execute(
        "INSERT INTO trip_summaries(vehicle_id, ts, distance_km, minutes) VALUES(?, ?, 11, 14)",
        (vehicle, (NOON + timedelta(minutes=10)).isoformat(timespec="seconds")),
    )
    assert trips.attach_summaries(conn, vehicle, NOON + timedelta(minutes=12)) == 1
    after = _trip(conn, vehicle)
    assert after["bc_minutes"] == 14 and after["start_time"] == row["start_time"]
    assert trips.suggested_start(after)["time"] == "11:55"  # 14 minutes before the end


@pytest.mark.parametrize("minutes", [5, 600])  # shorter than what was recorded; longer than the car can have been on the way
def test_a_duration_that_cannot_be_right_leaves_the_estimate(conn, vehicle, minutes):
    _parked_at_52_50(conn, vehicle)
    row = _late_recording(conn, vehicle, NOON)
    conn.execute("UPDATE trips SET bc_minutes = ? WHERE id = ?", (minutes, row["id"]))
    trips.estimate_start(conn, vehicle, row["id"])
    assert trips.suggested_start(_trip(conn, vehicle))["time"] == "11:57"


def test_the_real_start_arriving_late_ends_the_suggestion(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    _late_recording(conn, vehicle, NOON)
    _track(conn, vehicle, NOON - timedelta(minutes=4), 52.502, 4, dlat=0.004)  # 11:56 .. 11:59, from the parking spot
    trips.from_track(conn, vehicle, NOON + timedelta(hours=1))
    row = _trip(conn, vehicle)
    assert (row["start_time"], row["start_est"]) == ("11:56", None)


def test_a_late_drive_before_it_makes_the_suggestion_anew(conn, vehicle):
    """An earlier drive that arrives afterwards shows the car somewhere newer: here it ended at the very place the next one begins."""
    _parked_at_52_50(conn, vehicle)
    later = _late_recording(conn, vehicle, NOON)
    assert later["start_est"]
    end = _track(conn, vehicle, NOON - timedelta(minutes=20), 52.475, 6)  # 11:40 .. 11:45, ends at 52.52
    assert trips.from_track(conn, vehicle, end + timedelta(hours=2)) == 1
    assert conn.execute("SELECT start_est FROM trips WHERE id = ?", (later["id"],)).fetchone()[0] is None


def test_a_suggestion_before_midnight_moves_the_date_too(conn, vehicle):
    _parked_at_52_50(conn, vehicle, BASE - timedelta(days=1))
    midnight = BASE.replace(hour=0, minute=1)
    row = _late_recording(conn, vehicle, midnight)
    assert (row["date"], row["start_time"]) == ("2026-12-03", "00:01")
    assert trips.suggested_start(row) == {"date": "2026-12-02", "time": "23:58"}
    trips.answer_estimate(conn, vehicle, row["id"], True)
    after = _trip(conn, vehicle)
    assert (after["date"], after["start_time"], after["end_time"]) == ("2026-12-02", "23:58", "00:10")
    assert trips.minutes_between(after["start_time"], after["end_time"]) == 12


# ------------------------------------------------------------------ the pages


def _car(client) -> tuple[int, str]:
    assert client.post("/vehicles", data={"fuel2_type": "", "name": "Example Car", "fuel_type": "petrol"}).status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles").fetchone()
    return row["id"], row["slug"]


def test_start_and_end_time_are_typed_on_the_form_of_a_new_trip_and_of_an_edit(client):
    vid, slug = _car(client)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    page = client.get(f"/v/{slug}/trips").text
    assert 'type="time" name="start_time"' in page and 'type="time" name="end_time"' in page
    form = {"date": yesterday, "category": "private", "start_time": "23:40", "end_time": "00:10", "start_place": "A", "end_place": "B"}
    assert client.post(f"/v/{vid}/trips", data=form).status_code == 303
    with db.tx() as conn:
        row = _trip(conn, vid)
    assert (row["start_time"], row["end_time"], row["start_manual"], row["end_manual"]) == ("23:40", "00:10", 0, 0)
    one = client.get(f"/v/{slug}/trips/{row['id']}").text  # a trip is edited on its own page
    assert 'name="start_time" value="23:40"' in one and 'name="end_time" value="00:10"' in one
    page = client.get(f"/v/{slug}/trips").text
    assert "<b>0:30</b><small>h</small>" in page  # over midnight: the card of the trip and the last 30 days
    assert page.count("<b>0:30</b><small>h</small>") == 2
    assert client.post(f"/v/{vid}/trips/{row['id']}", data={**form, "start_time": "23:30"}).status_code == 303
    with db.tx() as conn:
        row = _trip(conn, vid)
    assert (row["start_time"], row["start_manual"], row["end_manual"]) == ("23:30", 1, 0)


def test_the_suggestion_is_on_the_closed_card_in_it_and_on_the_trip_page(client):
    vid, slug = _car(client)
    with db.tx() as conn:
        _parked_at_52_50(conn, vid)
        row = _late_recording(conn, vid, NOON)
    tid = row["id"]
    action = f'action="/v/{slug}/trips/{tid}/start-estimate"'
    page = client.get(f"/v/{slug}/trips").text
    assert page.count("Earlier start?") == 1 and action in page and "Estimated start: 11:57." in page
    assert page.index("Earlier start?") < page.index("</summary>", page.index("Earlier start?")) < page.index(action)
    one = client.get(f"/v/{slug}/trips/{tid}").text
    assert action in one and 'name="back" value="trip"' in one
    assert client.post(f"/v/{vid}/trips/{tid}/start-estimate", data={"use": "2"}).status_code == 400
    assert client.post(f"/v/{vid}/trips/{tid + 99}/start-estimate", data={"use": "1"}).status_code == 404
    taken = client.post(f"/v/{vid}/trips/{tid}/start-estimate", data={"use": "1", "back": "list"})
    assert taken.status_code == 303 and taken.headers["location"] == f"/v/{slug}/trips?open={tid}&m=saved"
    with db.tx() as conn:
        assert _trip(conn, vid)["start_time"] == "11:57"
    page = client.get(f"/v/{slug}/trips").text
    assert "Earlier start?" not in page and action not in page
    assert action not in client.get(f"/v/{slug}/trips/{tid}").text


def test_dismissing_from_the_trip_page_comes_back_to_it(client):
    vid, slug = _car(client)
    with db.tx() as conn:
        _parked_at_52_50(conn, vid)
        tid = _late_recording(conn, vid, NOON)["id"]
    gone = client.post(f"/v/{vid}/trips/{tid}/start-estimate", data={"use": "0", "back": "trip"})
    assert gone.status_code == 303 and gone.headers["location"] == f"/v/{slug}/trips/{tid}?m=saved"
    with db.tx() as conn:
        row = _trip(conn, vid)
    assert (row["start_time"], row["start_est"], row["start_manual"]) == ("12:00", None, 0)


# ------------------------------------------------------------------ backup


def test_the_marks_and_the_suggestion_come_back_with_the_backup_of_the_car(conn, vehicle):
    _parked_at_52_50(conn, vehicle)
    row = _late_recording(conn, vehicle, NOON)
    _save(conn, vehicle, row, end_time="12:20")
    before = _trip(conn, vehicle)
    assert before["start_est"] and before["end_manual"] == 1
    conn.execute("UPDATE trips SET start_manual = 1 WHERE id = ?", (before["id"],))
    copy = vehiclebackup.restore(conn, vehiclebackup.export(conn, vehicle))
    after = _trip(conn, copy)
    assert (after["start_manual"], after["end_manual"], after["start_est"]) == (1, 1, before["start_est"])
