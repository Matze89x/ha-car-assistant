from datetime import UTC, datetime, timedelta

from carassistant import status, trips


def _live(ignition="on", age=10, speed=None):
    at = datetime.now(UTC) - timedelta(seconds=age)
    live = {"ignition": (ignition, at), "position": ("49.3,7.1", at)}
    if speed is not None:
        live["speed_kmh"] = (str(speed), at)
    return live


def test_live_only_while_driving_and_not_silent():
    assert status.live_age(_live()) == 10
    assert status.live_age(_live(ignition="off")) is None
    assert status.live_age(_live(age=status.LIVE_SECONDS + 5)) is None
    assert status.live_age({}) is None


def test_speed_without_ignition_counts():
    at = datetime.now(UTC)
    assert status.live_age({"speed_kmh": ("40", at)}) == 0
    assert status.live_age({"speed_kmh": ("0", at)}) is None


def test_running_drive_starts_after_the_last_gap(tmp_path):
    import sqlite3

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE vehicle_track(id INTEGER PRIMARY KEY, vehicle_id INT, ts TEXT, lat REAL, lon REAL, trip_id INT)")
    now = datetime.now(UTC)
    for minutes, lat in ((60, 49.0), (59, 49.01), (4, 49.30), (2, 49.31), (0, 49.32)):
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon) VALUES(1,?,?,7.1)", ((now - timedelta(minutes=minutes)).isoformat(), lat)
        )
    drive = trips.running(conn, 1, now)
    assert drive["start"] == (49.30, 7.1)
    assert 2 < drive["km"] < 2.4
    assert trips.running(conn, 1, now + timedelta(minutes=20)) is None
    assert trips.running(conn, 2, now) is None


def test_another_source_does_not_make_a_silent_car_live():
    live = _live(age=status.LIVE_SECONDS + 60)
    live["outside_temp_c"] = ("5", datetime.now(UTC))
    assert status.live_age(live) is None
