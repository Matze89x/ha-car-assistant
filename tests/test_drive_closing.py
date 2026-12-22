"""A drive ends by time alone: the worker closes it although the parked car sends nothing more (worker.close_drives)."""

from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle

from carassistant import db, notify, trips, worker


def _points(vid: int, ago: int) -> None:
    last = datetime.now(UTC) - timedelta(minutes=ago)
    with db.tx() as conn:
        for i in range(6):
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, lat, lon, ts) VALUES (?,?,?,?)",
                (vid, 48.0 + i * 0.005, 11.0, (last - timedelta(minutes=5 - i)).isoformat(timespec="seconds")),
            )


def _trips(vid: int) -> int:
    with db.tx() as conn:
        return conn.execute("SELECT COUNT(*) FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()[0]


def test_a_drive_of_a_parked_car_becomes_a_trip_without_a_delivery(client):
    vid = create_vehicle(client)
    trips._LOOKED.clear()
    notify.take_trip_flag()
    _points(vid, 12)  # nothing new for twelve minutes
    worker.close_drives()
    assert _trips(vid) == 1
    assert notify.take_trip_flag()  # the message "trip finished" goes out in the same pass
    worker.close_drives()
    assert _trips(vid) == 1


def test_a_drive_that_still_goes_on_stays_open(client):
    vid = create_vehicle(client)
    trips._LOOKED.clear()
    _points(vid, 2)
    worker.close_drives()
    assert _trips(vid) == 0


def test_a_last_position_just_after_the_ignition_went_off_still_ends_the_drive(client):
    """A real car: "off" at 07:06:47, its place once more at 07:06:48 - the drive must not wait and melt into the next one."""
    vid = create_vehicle(client)
    trips._LOOKED.clear()
    _points(vid, 1)
    with db.tx() as conn:
        last = conn.execute("SELECT MAX(ts) AS t FROM vehicle_track WHERE vehicle_id = ?", (vid,)).fetchone()["t"]
        off = (datetime.fromisoformat(last) - timedelta(seconds=1)).isoformat(timespec="seconds")
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES (?, 'ignition', 'off', ?)", (vid, off))
    worker.close_drives()
    assert _trips(vid) == 1


def _ignition(vid: int, value: str, ago: int) -> None:
    at = (datetime.now(UTC) - timedelta(minutes=ago)).isoformat(timespec="seconds")
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'ignition', ?, ?)", (vid, value, at))


def _buffered(vid: int, after_ago: int, count: int) -> None:
    """Positions that arrive now although they were taken right after the last one delivered (``after_ago`` minutes back), one a minute."""
    last = datetime.now(UTC) - timedelta(minutes=after_ago)
    with db.tx() as conn:
        for i in range(1, count + 1):
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, lat, lon, ts) VALUES (?,?,?,?)",
                (vid, 48.025 + i * 0.005, 11.0, (last + timedelta(minutes=i)).isoformat(timespec="seconds")),
            )


def _rows(vid: int) -> list:
    with db.tx() as conn:
        return conn.execute("SELECT id, distance_km FROM trips WHERE vehicle_id = ? ORDER BY id", (vid,)).fetchall()


def test_points_that_come_after_a_dead_zone_join_the_same_drive(client):
    vid = create_vehicle(client)
    trips._LOOKED.clear()
    _points(vid, 30)
    _ignition(vid, "on", 40)
    worker.close_drives()
    before = _rows(vid)
    assert len(before) == 1
    notify.take_trip_flag()
    _buffered(vid, 30, 10)  # by their own times they follow at once; the last is 20 minutes old now
    trips._LOOKED.clear()
    worker.close_drives()
    after = _rows(vid)
    assert [r["id"] for r in after] == [before[0]["id"]]
    assert after[0]["distance_km"] > before[0]["distance_km"] + 4
    assert notify.take_trip_flag()  # the right message follows
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id IS NULL").fetchone()[0] == 0


def test_after_the_ignition_went_off_the_next_drive_is_its_own(client):
    vid = create_vehicle(client)
    trips._LOOKED.clear()
    _points(vid, 30)
    _ignition(vid, "off", 29)
    worker.close_drives()
    _buffered(vid, 29, 10)
    trips._LOOKED.clear()
    worker.close_drives()
    assert len(_rows(vid)) == 2


def _ignition(vid: int, value: str, ago: int) -> None:
    at = (datetime.now(UTC) - timedelta(minutes=ago)).isoformat(timespec="seconds")
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'ignition', ?, ?)", (vid, value, at))
