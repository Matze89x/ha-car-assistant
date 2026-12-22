"""A restored car brings the routes of old drives as rows: the worker packs them at once, not at the next hourly round."""

import time
from datetime import datetime, timedelta

from tests.test_web import create_vehicle

from carassistant import db, routes, worker


def test_the_drives_of_a_restored_car_are_packed_at_the_next_pass(client):
    vid = create_vehicle(client)
    day = (datetime.now() - timedelta(days=30)).date().isoformat()
    with db.tx() as conn:
        trip = conn.execute("INSERT INTO trips(vehicle_id, date, distance_km) VALUES(?, ?, 3)", (vid, day)).lastrowid
        conn.executemany(
            "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?, ?, ?, ?, ?)",
            [(trip, n, 50.0 + n / 1000, 8.0, f"{day}T10:0{n}:00+00:00") for n in range(5)],
        )
    held = client.get(f"/v/{vid}/backup.zip").content
    routes.take_asked()
    r = client.post("/vehicles/restore", files={"backup": ("car.zip", held, "application/zip")}, follow_redirects=False)
    assert r.status_code == 200, r.headers.get("location", r.text[:200])  # (the car is here already: it asks)
    token = r.text.split('name="token" value="')[1].split('"')[0]
    r = client.post("/vehicles/restore/confirm", data={"token": token, "mode": "copy"}, follow_redirects=False)
    assert r.status_code == 303, r.text[:200]
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trip_packed").fetchone()[0] == 0
    state = {"publish": time.monotonic(), "notify": time.monotonic(), "cleanup": time.monotonic()}
    worker.run_once(state, time.monotonic())
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trip_packed").fetchone()[0] == 2  # the car and its copy
    assert not routes.take_asked()
