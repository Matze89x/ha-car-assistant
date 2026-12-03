# ruff: noqa: F811  (a fixture imported from another test file is named again by every test that asks for it)
"""A stop between two drives: the way there and the way back are two trips, however the tracker behaves in between (carassistant/trips.py, habridge.py).

Found with a matrix of tracker behaviours for a shopping stop: a phone that is taken into the shop keeps reporting and made ONE endless drive of the way there,
the time in the shop and the way back; a tracker that reports every few minutes lost the way back when it was longer than three kilometres (the first report
after the stop is further from the shop than that)."""

from datetime import UTC, datetime, timedelta

import pytest
from tests.test_habridge import _route, _story, home, state  # noqa: F401  (the fixture ``home`` of the Home Assistant tests)

from carassistant import db, trips


def _finish(vid, clock, minutes=30):
    clock["now"] = clock["now"] + timedelta(minutes=minutes)
    with db.tx() as conn:
        trips.from_track(conn, vid)
    return sorted(_route(vid)[1], key=lambda r: r["start_time"])


def _desc(made):
    return [(r["start_time"], r["end_time"], r["distance_km"]) for r in made]


def _there(moves, ways=3):
    """Home, then the way there in `ways` reports (two kilometres): returns (latitude of the shop, minute of the arrival)."""
    moves(52.5200, 13.4050, 0)
    lat, minute = 52.5200, 0
    for _ in range(ways):
        minute += 2
        lat += 0.006 / ways * 3
        moves(lat, 13.4050, minute)
    return lat, minute


def _in_the_shop(moves, shop, minute, reports, every=3):
    """A phone that walks about in the shop: a report every `every` minutes, 70 to 100 m from the last one."""
    for i in range(reports):
        minute += every
        moves(shop + (0.0008 if i % 2 else -0.0003), 13.4050 + (0.0006 if i % 3 else 0), minute)
    return minute


# ------------------------------------------------------------------ a phone that is taken into the shop


def test_a_phone_in_the_shop_makes_two_trips_and_the_standing_around_is_in_neither(client, home, monkeypatch):
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    shop, minute = _there(moves)
    minute = _in_the_shop(moves, shop, minute, 8)  # 24 minutes in the shop
    for i in range(1, 4):  # the way back
        minute += 2
        moves(shop - 0.006 * i, 13.4050, minute)
    made = _finish(vid, clock)
    assert len(made) == 2, _desc(made)
    there, back = made

    def local(minute):  # the trips show the local time of the machine
        return (datetime(2026, 11, 26, 8, 0, tzinfo=UTC) + timedelta(minutes=minute)).astimezone().strftime("%H:%M")

    assert there["end_time"] == local(6)  # the arrival, not the end of the time in the shop
    assert back["start_time"] == local(30)  # the last report from the shop, when the car set off
    assert 1.8 < there["distance_km"] < 2.3 and 1.8 < back["distance_km"] < 2.5  # no walking about in the distance
    points, _made = _route(vid)
    assert sum(1 for p in points if p["trip_id"] is None) == 0  # nothing is left over
    assert sum(1 for p in points if p["trip_id"] == 0) >= 4  # the reports of the standing around were dropped


def test_the_way_there_is_a_trip_while_the_phone_is_still_in_the_shop(client, home, monkeypatch):
    """Not only when the way back is over: a quarter of an hour of standing around ends the drive before it."""
    vid, moves, _clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    shop, minute = _there(moves)
    _in_the_shop(moves, shop, minute, 4)  # twelve minutes: a short stop, still one run
    with db.tx() as conn:
        assert trips.from_track(conn, vid) == 0
    _in_the_shop(moves, shop, minute + 12, 2)  # now it has been in the shop for more than a quarter of an hour
    made = sorted(_route(vid)[1], key=lambda r: r["start_time"])
    assert len(made) == 1 and 1.8 < made[0]["distance_km"] < 2.3, _desc(made)


def test_a_stop_of_ten_minutes_does_not_cut_a_drive(client, home, monkeypatch):
    """A short errand (a parcel, a bakery): one trip with a pause in it, as before."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    shop, minute = _there(moves)
    minute = _in_the_shop(moves, shop, minute, 3)  # nine minutes
    for i in range(1, 4):
        minute += 2
        moves(shop - 0.006 * i, 13.4050, minute)
    made = _finish(vid, clock)
    assert len(made) == 1, _desc(made)


def test_without_a_call_during_the_stop_the_whole_run_is_cut_when_it_is_over(client, home, monkeypatch):
    """The same story told to the database at once (the way a run read from the history of Home Assistant arrives)."""
    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        story = [(0, 52.5200), (2, 52.5230), (4, 52.5260), (6, 52.5290)]  # the way there
        story += [(9 + 3 * i, 52.5290 + (0.0008 if i % 2 else -0.0003)) for i in range(8)]  # 24 minutes in the shop
        story += [(32, 52.5260), (34, 52.5230), (36, 52.5200)]  # the way back
        for minute, lat in story:
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,0)",
                (vid, (base + timedelta(minutes=minute)).isoformat(timespec="seconds"), lat, 13.4050),
            )
        assert trips.from_track(conn, vid, base + timedelta(minutes=60)) == 2
        rows = conn.execute("SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? ORDER BY ts", (vid,)).fetchall()
    assert [r["trip_id"] for r in rows].count(None) == 0


def test_a_standing_tracker_that_keeps_reporting_makes_no_trip_and_no_endless_run(client, home, monkeypatch):
    """A car that stands (an engine that runs, a tracker that never rests) reports from one place for hours: nothing becomes a trip and nothing stays open."""
    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        for minute in range(0, 180, 5):
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,0)",
                (vid, (base + timedelta(minutes=minute)).isoformat(timespec="seconds"), 52.5 + (minute % 3) * 0.0002, 13.4),
            )
        assert trips.from_track(conn, vid, base + timedelta(minutes=181)) == 0
        open_rows = conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL", (vid,)).fetchone()[0]
    assert open_rows <= 1


# ------------------------------------------------------------------ the pure parts and the cost


def test_stops_are_found_only_where_the_reports_keep_coming_from_one_place():
    def at(minute, lat):
        return (lat, 13.4, (datetime(2026, 12, 3, 9, 0, tzinfo=UTC) + timedelta(minutes=minute)).isoformat(timespec="seconds"))

    drive = [at(m, 52.5 + 0.003 * m) for m in range(0, 30)]  # a drive: a report every minute, 330 m apart
    assert trips.find_stops(drive) == []
    standing = [at(m, 52.5 + 0.0001 * (m % 4)) for m in range(0, 20, 2)]  # eighteen minutes in one place
    assert trips.find_stops(standing) == [(0, 9)]
    short = [at(m, 52.5) for m in range(0, 12, 2)]
    assert trips.find_stops(short) == []  # (ten minutes is no stop)
    legs, dropped = trips._legs(30, [(5, 15)])
    assert legs == [list(range(0, 6)), list(range(15, 30))] and dropped == list(range(6, 15))


def test_a_drive_that_goes_on_is_not_read_again_at_every_report(client, home, monkeypatch):
    """Only the end of an open run is looked at (the last quarter of an hour), never its thousands of positions."""
    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    sizes = []
    real = trips._load
    monkeypatch.setattr(trips, "_load", lambda conn, ids: (sizes.append(len(ids)), real(conn, ids))[1])
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        for second in range(0, 3 * 3600, 10):  # three hours, a report every ten seconds
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,0)",
                (vid, (base + timedelta(seconds=second)).isoformat(timespec="seconds"), 52.5 + second * 0.00002, 13.4),
            )
        assert trips.from_track(conn, vid, base + timedelta(hours=3, seconds=5)) == 0  # still driving
    assert sizes and max(sizes) <= 60


# ------------------------------------------------------------------ a tracker that reports now and then


@pytest.mark.parametrize("lag", [0, 1, 3, 8])
def test_an_ignition_that_comes_late_on_the_way_back_does_not_lose_it(client, home, monkeypatch, lag):
    home.states["binary_sensor.ignition"] = state("binary_sensor.ignition", "on")
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on", "e.ignition": "binary_sensor.ignition"})
    shop, minute = _there(moves)
    home.states["binary_sensor.ignition"] = state("binary_sensor.ignition", "off")
    moves(shop, 13.4050, minute + 1)
    minute += 25
    for i in range(1, 4):  # the way back every two minutes; the ignition turns on `lag` minutes after the first report
        minute += 2
        if i * 2 > lag:
            home.states["binary_sensor.ignition"] = state("binary_sensor.ignition", "on")
        moves(shop - 0.006 * i, 13.4050, minute)
    made = _finish(vid, clock)
    assert len(made) == 2, _desc(made)


@pytest.mark.parametrize("km", [2, 5, 9])
@pytest.mark.parametrize("every", [4, 6, 8])
def test_a_tracker_that_reports_every_few_minutes_keeps_the_way_back_of_any_length(client, home, monkeypatch, km, every):
    """The way back of `km` kilometres at about 50 km/h: with a report every 6 or 8 minutes there is ONE report on it, and it is further from the shop than
    three kilometres - the car arrived where it stood, so the drive began there."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    degrees_per_minute = 0.0075 * 0.83
    minutes = round(km / 50 * 60)
    moves(52.5200, 13.4050, 0)

    def leg(start_lat, direction, begin):
        pos, t = start_lat, 0
        while t + every <= minutes:
            t += every
            pos += direction * degrees_per_minute * every
            moves(pos, 13.4050, begin + t)
        if t < minutes:
            pos += direction * degrees_per_minute * (minutes - t)
            moves(pos, 13.4050, begin + minutes)
        return pos

    shop = leg(52.5200, 1, 0)
    leg(shop, -1, minutes + 25)
    made = _finish(vid, clock)
    assert len(made) == 2, _desc(made)
    assert made[1]["distance_km"] > minutes * 0.692 * 0.8  # (0.0062 degrees of latitude a minute: about 0.7 km)


def test_a_car_that_never_arrived_where_it_stood_is_no_drive_after_a_silence(client, home, monkeypatch):
    """Nothing says how it got there: one report, half an hour later, five kilometres away. (And the night is still not a drive.)"""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    moves(52.5200, 13.4050, 0)
    moves(52.5650, 13.4050, 30)
    assert _finish(vid, clock) == []


@pytest.mark.parametrize("km", [12, 17])
def test_one_report_far_away_after_an_arrival_is_still_one_drive(client, home, monkeypatch, km):
    """The two points of such a start (where the car stood, and the report) must stay ONE run: with the time of the start guessed from the distance the
    first of them was more than ten minutes before the second for 10 km and more - and both were left out as single points."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    shop, minute = _there(moves)
    moves(shop + km / 111.2, 13.4050, minute + 30)  # half an hour later, ONE report, `km` kilometres away
    made = _finish(vid, clock)
    assert len(made) == 2, _desc(made)
    assert km * 0.9 < made[1]["distance_km"] < km * 1.1
