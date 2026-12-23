"""A drive that goes on after a stop (the shopping trip: there, twenty minutes in the shop, back): both legs are trips of the log book, however few
positions the tracker gave for the short one. A leg is never thrown away only because it has two positions or because the ignition said "off" a moment too
early; only a hop that is really tiny (under 300 m) or has no positions to speak of is left out."""

from datetime import UTC, datetime, timedelta

from carassistant import trips

BASE = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)


def _track(conn, vid: int, start: datetime, lat0: float, count: int, step_s: int, dlat: float = 0.002) -> datetime:
    """``count`` positions, ``step_s`` seconds apart, ``dlat`` degrees of latitude per step (0.002 is about 220 m). Returns the time of the last one."""
    when = start
    for i in range(count):
        when = start + timedelta(seconds=i * step_s)
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,?)",
            (vid, when.isoformat(timespec="seconds"), lat0 + i * dlat, 13.4, 40),
        )
    return when


def _all(conn, vid: int):
    return conn.execute(
        "SELECT start_time, end_time, distance_km, source FROM trips WHERE vehicle_id = ? ORDER BY date, start_time", (vid,)
    ).fetchall()


def test_both_legs_of_a_shopping_trip_are_trips(conn, vehicle):
    there_end = _track(conn, vehicle, BASE, 52.50, 12, 30)  # the way to the shop: a point every half minute
    back_start = there_end + timedelta(minutes=20)  # twenty minutes in the shop
    back_end = _track(conn, vehicle, back_start, 52.52, 4, 90, dlat=-0.003)  # the way back: a point every minute and a half
    later = back_end + timedelta(minutes=11)
    assert trips.from_track(conn, vehicle, later) == 2
    rows = _all(conn, vehicle)
    assert len(rows) == 2 and all(r["source"] == "track" for r in rows)
    assert rows[1]["distance_km"] > 0.9  # (3 steps of about 330 m)


def test_a_leg_with_only_two_positions_is_a_trip(conn, vehicle):
    """A tracker that reports now and then: the start and the arrival are all there is of a short leg - still a drive of 2 km."""
    there_end = _track(conn, vehicle, BASE, 52.50, 10, 30)
    back_start = there_end + timedelta(minutes=20)
    _track(conn, vehicle, back_start, 52.52, 2, 240, dlat=-0.018)  # two reports, four minutes apart, 2 km
    assert trips.from_track(conn, vehicle, back_start + timedelta(minutes=15)) == 2
    last = _all(conn, vehicle)[-1]
    assert 1.8 < last["distance_km"] < 2.2


def test_a_tiny_hop_is_still_left_out(conn, vehicle):
    _track(conn, vehicle, BASE, 52.50, 2, 30)  # two positions 220 m apart: the car moved a few doors
    assert trips.from_track(conn, vehicle, BASE + timedelta(minutes=30)) == 0
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = 0").fetchone()[0] == 2
    assert _all(conn, vehicle) == []


def test_a_single_position_is_no_drive(conn, vehicle):
    _track(conn, vehicle, BASE, 52.50, 1, 30)
    assert trips.from_track(conn, vehicle, BASE + timedelta(minutes=30)) == 0
    assert _all(conn, vehicle) == []


def test_an_early_ignition_off_does_not_throw_the_first_positions_away(conn, vehicle):
    """The ignition says "off" a moment after the first positions of the drive home (the car has set off, the signal comes late): those positions are not dropped
    with a "too short" - they wait, and the positions that follow make ONE trip with them."""
    there_end = _track(conn, vehicle, BASE, 52.50, 12, 30)
    back_start = there_end + timedelta(minutes=20)
    first_end = _track(conn, vehicle, back_start, 52.52, 2, 20, dlat=-0.001)  # the first moments: two positions, 110 m
    conn.execute(
        "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', ?)",
        (vehicle, (first_end + timedelta(seconds=5)).isoformat(timespec="seconds")),
    )
    assert trips.from_track(conn, vehicle, first_end + timedelta(seconds=10)) == 1  # the way there
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = 0").fetchone()[0] == 0  # nothing was thrown away
    rest_end = _track(conn, vehicle, first_end + timedelta(seconds=20), 52.519, 6, 30, dlat=-0.002)  # the drive goes on
    conn.execute(
        "UPDATE live SET value = 'on', updated = ? WHERE vehicle_id = ? AND key = 'ignition'",
        (rest_end.isoformat(timespec="seconds"), vehicle),
    )
    assert trips.from_track(conn, vehicle, rest_end + timedelta(minutes=11)) == 1
    rows = _all(conn, vehicle)
    assert len(rows) == 2 and rows[1]["distance_km"] > 1.0  # the first moments are part of the way back


def test_what_a_parked_car_still_says_is_not_the_start_of_the_next_drive(conn, vehicle):
    """Arrived, two more reports from the car park, then silence, seven minutes later the next drive: it begins when the car sets off again."""
    there_end = _track(conn, vehicle, BASE, 52.50, 12, 30)
    conn.execute(
        "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', ?)",
        (vehicle, (there_end + timedelta(seconds=10)).isoformat(timespec="seconds")),
    )
    assert trips.from_track(conn, vehicle, there_end + timedelta(seconds=30)) == 1
    spot = 52.50 + 11 * 0.002
    _track(conn, vehicle, there_end + timedelta(seconds=90), spot, 2, 30, dlat=0.0)  # still the car park
    sets_off = there_end + timedelta(minutes=8)
    back_end = _track(conn, vehicle, sets_off, spot, 8, 30)
    assert trips.from_track(conn, vehicle, back_end + timedelta(minutes=11)) == 1
    assert _all(conn, vehicle)[-1]["start_time"] == sets_off.astimezone().strftime("%H:%M")
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = -1").fetchone()[0] == 2


def test_a_slow_start_after_the_silence_is_kept_when_the_positions_come_one_by_one(conn, vehicle):
    """The log book is looked at after every report: what was cut as parking must not go on eating the slow first minutes of the drive."""
    there_end = _track(conn, vehicle, BASE, 52.50, 12, 30)
    conn.execute(
        "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', ?)",
        (vehicle, (there_end + timedelta(seconds=10)).isoformat(timespec="seconds")),
    )
    assert trips.from_track(conn, vehicle, there_end + timedelta(seconds=30)) == 1
    spot = 52.50 + 11 * 0.002
    _track(conn, vehicle, there_end + timedelta(seconds=90), spot, 2, 30, dlat=0.0)
    sets_off = there_end + timedelta(minutes=8)
    conn.execute("UPDATE live SET value = 'on', updated = ? WHERE vehicle_id = ?", (sets_off.isoformat(timespec="seconds"), vehicle))
    for i in range(30):  # 60 m every half minute: the queue at the exit of the car park
        when = _track(conn, vehicle, sets_off + timedelta(seconds=30 * i), spot + i * 0.00054, 1, 30)
        trips.from_track(conn, vehicle, when + timedelta(seconds=1))
    assert trips.from_track(conn, vehicle, when + timedelta(minutes=11)) == 1
    assert _all(conn, vehicle)[-1]["start_time"] == sets_off.astimezone().strftime("%H:%M")
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id IN (0, -1)").fetchone()[0] == 2


def test_a_silence_during_which_the_car_moved_is_not_cut_off(conn, vehicle):
    """The first reports after a drive, then a gap, and the car is somewhere else: it has driven - nothing of it is dropped."""
    there_end = _track(conn, vehicle, BASE, 52.50, 12, 30)
    conn.execute(
        "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', ?)",
        (vehicle, (there_end + timedelta(seconds=10)).isoformat(timespec="seconds")),
    )
    assert trips.from_track(conn, vehicle, there_end + timedelta(seconds=30)) == 1
    spot = 52.50 + 11 * 0.002
    left = there_end + timedelta(seconds=90)
    _track(conn, vehicle, left, spot, 2, 30, dlat=0.0)
    back_end = _track(conn, vehicle, there_end + timedelta(minutes=8), spot + 0.02, 6, 30)  # 2 km further on
    assert trips.from_track(conn, vehicle, back_end + timedelta(minutes=11)) == 1
    assert _all(conn, vehicle)[-1]["start_time"] == left.astimezone().strftime("%H:%M")
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = 0").fetchone()[0] == 0
