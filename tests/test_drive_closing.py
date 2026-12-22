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
