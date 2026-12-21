"""The route of an older drive as ONE packed record (routes.py): every page and file says the same as with rows, late positions still move a start back."""

import json
import re
import sqlite3

import pytest
from tests.test_api_late_data import _batch, _drive, car  # noqa: F401 (the fixture)
from tests.test_web import slug

from carassistant import aliases, db, routes, vehiclebackup

ODD = [
    (48.1234567, 11.5, "2026-05-01T10:00:00+00:00"),
    (48.2, 11.6000000001, "2026-05-01T12:00:05.500+02:00"),
    (48.3, -0.5, None),
    (0.0, 0.0, "x"),
]
USUAL = [(48.0 + i * 0.00013, 11.5 - i * 0.0001, f"2026-05-01T10:{i // 60:02d}:{i % 60:02d}+00:00") for i in range(900)]
ZULU = [(48.0, 11.5, "2026-05-01T10:00:00Z"), (48.001, 11.5, "2026-05-01T10:00:05Z")]


@pytest.mark.parametrize("points", [ODD, USUAL, ZULU, [(1.5, 2.5, None)], []])
def test_unpacking_gives_back_exactly_what_was_packed(points):
    assert routes.unpacked(routes.pack(points)) == points


def test_a_usual_route_needs_a_fraction_of_the_room():
    assert len(routes.pack(USUAL)) < 6 * len(USUAL)


def _seen(client, vid, trip):
    """Everything that shows a route."""
    name = slug(vid)
    marker = re.compile(
        r' data-live-v="[0-9a-f]+"'
    )  # (it also changes when the name of the car's place arrives from the background: not the route)
    out = [
        marker.sub("", client.get(f"/v/{name}/trips").text),
        marker.sub("", client.get(f"/v/{name}/trips/{trip}").text),
        client.get(f"/v/{name}/trips/{trip}/track.json").text,
    ]
    out += [client.get(f"/v/{name}/trips/{trip}/track.gpx").text, marker.sub("", client.get(f"/v/{name}/trips?tab=analysis").text)]
    with db.tx() as conn:
        out.append(json.dumps(routes.points(conn, trip)))
        out.append(json.dumps(aliases.ends(conn, [trip]), sort_keys=True))
    return out


def test_a_packed_drive_reads_the_same_everywhere_and_grows_at_the_front_as_before(car):  # noqa: F811
    client, vid, h, _pk = car
    points = _drive(h, client, vid, 9 * 24 * 60, 40)
    late, rest = points[:5], points[5:]
    _batch(client, vid, h, {"track": rest})
    with db.tx() as conn:
        trip = conn.execute("SELECT id FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()["id"]
    before = _seen(client, vid, trip)
    blob = client.post(f"/v/{slug(vid)}/backup.zip", data={"trips": "1"}).content
    assert routes.pack_old() == 1 and routes.pack_old() == 0
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trip_points").fetchone()[0] == 0
        assert conn.execute("SELECT n FROM trip_packed WHERE trip_id = ?", (trip,)).fetchone()["n"] == 35
        with pytest.raises(sqlite3.IntegrityError):  # rows and record never side by side
            conn.execute("INSERT INTO trip_points(trip_id, seq, lat, lon) VALUES(?, 99, 1, 2)", (trip,))
    assert _seen(client, vid, trip) == before
    with db.tx() as conn:  # the backup of a packed car carries the same rows, and restores
        copy = vehiclebackup.restore(conn, blob, "")
        again = client.post(f"/v/{slug(vid)}/backup.zip", data={"trips": "1"}).content
        twin = vehiclebackup.restore(conn, again, "")
        for one in (copy, twin):
            ids = [r[0] for r in conn.execute("SELECT id FROM trips WHERE vehicle_id = ?", (one,))]
            assert [(p["seq"], p["lat"], p["lon"], p["ts"]) for p in routes.points(conn, ids[0])] == [
                (p["seq"], p["lat"], p["lon"], p["ts"]) for p in routes.points(conn, trip)
            ]
    _batch(client, vid, h, {"seq": 1, "track": late})  # what the car collected while offline arrives after the drive was packed
    with db.tx() as conn:
        got = routes.points(conn, trip)
        assert len(got) == 40 and [p["seq"] for p in got] == list(range(40)) and got[0]["ts"] == late[0][0]
        assert conn.execute("SELECT COUNT(*) FROM trip_packed WHERE trip_id = ?", (trip,)).fetchone()[0] == 0
    assert routes.pack_old() >= 1
    with db.tx() as conn:
        conn.execute("DELETE FROM trips WHERE id = ?", (trip,))
        assert conn.execute("SELECT COUNT(*) FROM trip_packed WHERE trip_id = ?", (trip,)).fetchone()[0] == 0


def test_a_fresh_drive_keeps_its_rows(car):  # noqa: F811
    client, vid, h, _pk = car
    _batch(client, vid, h, {"track": _drive(h, client, vid, 120, 20)})
    assert routes.pack_old() == 0


def test_a_drive_of_an_older_version_that_counts_from_one_is_packed_with_its_numbers(car):  # noqa: F811
    client, vid, h, _pk = car
    _batch(client, vid, h, {"track": _drive(h, client, vid, 9 * 24 * 60, 20)})
    with db.tx() as conn:
        trip = conn.execute("SELECT id FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()["id"]
        conn.execute("UPDATE trip_points SET seq = seq + 1000 WHERE trip_id = ?", (trip,))  # (in two steps: the key must stay free)
        conn.execute("UPDATE trip_points SET seq = seq - 999 WHERE trip_id = ?", (trip,))
        before = routes.points(conn, trip)
    assert before[0]["seq"] == 1 and routes.pack_old() == 1
    with db.tx() as conn:
        assert routes.points(conn, trip) == before
        routes.unpack(conn, trip)
        assert routes.points(conn, trip) == before
