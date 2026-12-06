"""What the car measured for an entry goes when the entry is deleted (owner 2026-12-06: 'Wenn ich lösche dann komplett und nicht halbes!', and 'Ja, auch weg' for the
measured charges and the raw positions): a deleted charge entry takes the charge the car measured for it (and its power curve), a deleted trip takes the
positions it was made from. A measurement that belongs to nothing else stays. The numbers of deleted rows are given out again, so a leftover that still named a
deleted entry would later belong to a NEW entry that has nothing to do with it."""

from tests.test_vehicle_backup import _car, _restore
from tests.test_web import create_vehicle, slug

from carassistant import charge_detect, db, vehiclebackup


def test_deleting_a_charge_entry_takes_the_charge_the_car_measured_for_it(client):
    vid = create_vehicle(client, "Plug Car", fuel="electric")
    with db.tx() as conn:

        def entry(day: str, km: int) -> int:
            return conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, auto_kind) VALUES(?,?,?,?,?)", (vid, day, km, 12.5, "charge")
            ).lastrowid

        def session(fuel_id: int | None, day: str) -> int:
            sid = conn.execute(
                "INSERT INTO charge_sessions(vehicle_id, started, ended, start_pct, end_pct, max_kw, fuel_id) VALUES(?,?,?,?,?,?,?)",
                (vid, f"{day}T18:00:00+00:00", f"{day}T20:00:00+00:00", 30, 80, 11, fuel_id),
            ).lastrowid
            conn.execute("INSERT INTO charge_samples(session_id, at, kw) VALUES(?,?,?)", (sid, f"{day}T18:30:00+00:00", 7.4))
            return sid

        mine, other = entry("2026-12-04", 50800), entry("2026-12-05", 51000)
        kept, free = session(mine, "2026-12-03"), session(None, "2026-12-02")  # (its own entry; a charge that has no entry at all)
        gone = session(other, "2026-12-05")
        assert charge_detect.stats(conn, vid)["n"] == 3
    done = client.post(f"/v/{slug(vid)}/e/fuel/{other}/delete", follow_redirects=False)
    assert done.status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM fuel WHERE id = ?", (other,)).fetchone() is None
        left = [r["id"] for r in conn.execute("SELECT id FROM charge_sessions WHERE vehicle_id = ? ORDER BY id", (vid,))]
        assert left == [kept, free], left  # the charge of the deleted entry is gone, the others stay
        assert conn.execute("SELECT COUNT(*) FROM charge_samples WHERE session_id = ?", (gone,)).fetchone()[0] == 0  # with its power curve
        assert conn.execute("SELECT COUNT(*) FROM charge_samples").fetchone()[0] == 2
        assert charge_detect.stats(conn, vid)["n"] == 2  # and the page of the charges does not count it any more
        assert [s["id"] for s in charge_detect.sessions(conn, vid)] == [free, kept]
        # the number of the deleted entry comes again for a new one: the new entry has no charge behind it
        again = conn.execute("INSERT INTO fuel(vehicle_id, date, amount) VALUES(?,?,?)", (vid, "2026-12-06", 5)).lastrowid
        assert again == other
        assert charge_detect.by_entry(conn, vid, [again]) == {}


def test_deleting_a_trip_takes_the_positions_it_was_made_from_with_it(client):
    vid = create_vehicle(client, "Drive Car")
    with db.tx() as conn:

        def trip(day: str) -> int:
            return conn.execute(
                "INSERT INTO trips(vehicle_id, date, start_km, end_km, source) VALUES(?,?,?,?,?)", (vid, day, 100, 110, "track")
            ).lastrowid

        def positions(trip_id: int | None, count: int, minute: int) -> None:
            for i in range(count):
                conn.execute(
                    "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?,?,?,?,?)",
                    (vid, f"2026-12-05T10:{minute + i:02d}:00+00:00", 52.5 + i / 1000, 13.4, trip_id),
                )

        kept, gone = trip("2026-12-04"), trip("2026-12-05")  # (the one that goes is the newest: its number comes again)
        positions(kept, 2, 10)
        positions(gone, 3, 0)
        positions(0, 1, 20)  # a report of a car that stood around: no trip
        positions(None, 1, 30)  # a report that has not become a trip yet
        for seq in range(3):  # the route that the trip shows
            conn.execute("INSERT INTO trip_points(trip_id, seq, lat, lon) VALUES(?,?,?,?)", (gone, seq, 52.5, 13.4))
    done = client.post(f"/v/{slug(vid)}/e/trips/{gone}/delete", follow_redirects=False)
    assert done.status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM trips WHERE id = ?", (gone,)).fetchone() is None
        left = [r["trip_id"] for r in conn.execute("SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? ORDER BY ts", (vid,))]
        assert left == [kept, kept, 0, None], left  # the positions of the deleted trip are gone, nothing else
        assert conn.execute("SELECT COUNT(*) FROM trip_points WHERE trip_id = ?", (gone,)).fetchone()[0] == 0
        again = trip("2026-12-06")  # the number of the deleted trip comes again: no old position may attach to the new trip
        assert again == gone
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = ?", (again,)).fetchone()[0] == 0


def test_a_restored_car_keeps_each_position_with_the_new_number_of_its_trip(client):
    """The trips of a restored car have new numbers; a position that still carried the old one would belong to another trip (or to none) - and deleting that
    trip would take the wrong positions with it."""
    car = _car(client)
    vid = car["id"]
    with db.tx() as conn:

        def trip(day: str) -> int:
            return conn.execute(
                "INSERT INTO trips(vehicle_id, date, start_km, end_km, source) VALUES(?,?,?,?,?)", (vid, day, 100, 110, "track")
            ).lastrowid

        def positions(trip_id: int | None, count: int, day: int) -> None:
            for i in range(count):
                conn.execute(
                    "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?,?,?,?,?)",
                    (vid, f"2026-12-0{day}T10:0{i}:00+00:00", 52.5 + i / 1000, 13.4, trip_id),
                )

        first, second = trip("2026-12-01"), trip("2026-12-02")
        positions(first, 2, 1)
        positions(second, 3, 2)
        positions(0, 1, 3)  # a report of a car that stood around
        positions(None, 1, 4)  # a report that has not become a trip yet
        positions(99, 1, 5)  # a trip that is gone from the backup: an older version left its position behind
        data = vehiclebackup.export(conn, vid)
    assert _restore(client, data).status_code == 303
    with db.tx() as conn:
        new = conn.execute("SELECT id, slug FROM vehicles WHERE id != ?", (vid,)).fetchone()
        mine = {r["date"]: r["id"] for r in conn.execute("SELECT id, date FROM trips WHERE vehicle_id = ?", (new["id"],))}
        n1, n2 = mine["2026-12-01"], mine["2026-12-02"]
        assert n1 not in (first, second) and n2 not in (first, second)  # (the first car is still here: its trips keep their numbers)
        left = [r["trip_id"] for r in conn.execute("SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? ORDER BY ts", (new["id"],))]
        # each position follows its trip; standing around and 'not yet a trip' stay as they are; the one of a trip that is gone is never made into a trip
        assert left == [n1, n1, n2, n2, n2, 0, None, 0], left
    done = client.post(f"/v/{new['slug']}/e/trips/{n2}/delete", follow_redirects=False)
    assert done.status_code == 303
    with db.tx() as conn:
        left = [r["trip_id"] for r in conn.execute("SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? ORDER BY ts", (new["id"],))]
        assert left == [n1, n1, 0, None, 0], left  # the positions of that trip are gone with it, the others stay
        untouched = conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (vid,)).fetchone()[0]
        assert untouched == 8  # and the first car is untouched


def test_the_update_removes_what_older_versions_left_behind_of_deleted_entries(client):
    """Older versions took the entry and left the measurements behind: a charge that still named a deleted entry kept showing in the charges and counting in their
    totals, the positions of a deleted trip stayed in the raw track. The update removes exactly those - nothing that names an entry that is there, or none at all."""
    mine = create_vehicle(client, "Plug Car", fuel="electric")
    other = create_vehicle(client, "Other Car", fuel="electric")
    with db.tx() as conn:

        def entry(vid: int, day: str) -> int:
            return conn.execute("INSERT INTO fuel(vehicle_id, date, amount, auto_kind) VALUES(?,?,?,?)", (vid, day, 10, "charge")).lastrowid

        def session(vid: int, fuel_id: int | None, day: str) -> int:
            sid = conn.execute(
                "INSERT INTO charge_sessions(vehicle_id, started, ended, fuel_id) VALUES(?,?,?,?)",
                (vid, f"{day}T18:00:00+00:00", f"{day}T20:00:00+00:00", fuel_id),
            ).lastrowid
            conn.execute("INSERT INTO charge_samples(session_id, at, kw) VALUES(?,?,?)", (sid, f"{day}T18:30:00+00:00", 7.4))
            return sid

        def trip(vid: int, day: str) -> int:
            return conn.execute(
                "INSERT INTO trips(vehicle_id, date, start_km, end_km, source) VALUES(?,?,?,?,?)", (vid, day, 100, 110, "track")
            ).lastrowid

        def point(vid: int, trip_id: int | None, minute: int) -> None:
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?,?,?,?,?)",
                (vid, f"2026-12-05T10:{minute:02d}:00+00:00", 52.5, 13.4, trip_id),
            )

        there, deleted, theirs = entry(mine, "2026-12-01"), entry(mine, "2026-12-02"), entry(other, "2026-12-03")
        conn.execute("DELETE FROM fuel WHERE id = ?", (deleted,))  # (what an older version did: the entry goes, the charge stays)
        # (its entry is there; a charge that has no entry at all) - and (an entry that is gone; an entry of ANOTHER car)
        kept = [session(mine, there, "2026-12-01"), session(mine, None, "2026-12-04")]
        gone = [session(mine, deleted, "2026-12-02"), session(mine, theirs, "2026-12-03")]
        assert gone  # (nothing to remove would test nothing)
        a, b, lost = trip(mine, "2026-12-04"), trip(other, "2026-12-04"), trip(mine, "2026-12-05")
        conn.execute("DELETE FROM trips WHERE id = ?", (lost,))
        # its trip; standing around; not a trip yet; a trip that is gone; a trip of ANOTHER car
        for minute, trip_id in ((1, a), (2, 0), (3, None), (4, lost), (5, b)):
            point(mine, trip_id, minute)
    script = (db.SCHEMA_DIR / "migrations_87.sql").read_text(encoding="utf-8")
    assert script in db.MIGRATIONS  # (it is part of the update, not only a file)
    conn = db.connect()
    try:
        conn.executescript(f"BEGIN IMMEDIATE;\n{script}\n;\nCOMMIT;")  # (as db.migrate runs it)
    finally:
        conn.close()
    with db.tx() as conn:
        assert [r["id"] for r in conn.execute("SELECT id FROM charge_sessions WHERE vehicle_id = ? ORDER BY id", (mine,))] == kept
        assert conn.execute("SELECT COUNT(*) FROM charge_samples").fetchone()[0] == len(kept)  # the power curve goes with its charge
        left = [r["trip_id"] for r in conn.execute("SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? ORDER BY ts", (mine,))]
        assert left == [a, 0, None], left
