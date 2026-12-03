# ruff: noqa: F811  (a fixture imported from another test file is named again by every test that asks for it)
"""A short errand - five minutes there, three minutes standing with the engine running, five minutes back - is recorded, whatever the tracker and the
ignition entity do on the way there (carassistant/habridge.py ``_track_step``).

A user's way there was missing from the log book while the way back was in it. Found with these cases: an ignition entity that says on only a few minutes after the
drive began (a cloud) made the app drop the positions of the way there; a tracker that says nothing at the start and reports first at the petrol station (more than
three kilometres from where the car stood, after hours of rest) made the app take that report for a car that jumped."""

from datetime import UTC, datetime, timedelta

import pytest
from tests.test_habridge import _route, _story, home, state  # noqa: F401  (the fixture ``home`` of the Home Assistant tests)
from tests.test_trips_stops import _desc, _finish

from carassistant import db

STEP = 0.0072  # degrees of latitude per minute: about 48 km/h
T0 = 300  # the minute of the start: the car stood for hours before


def _minutes(clock_text: str) -> int:
    hours, minutes = clock_text.split(":")
    return int(hours) * 60 + int(minutes)


def _local_minute(minute: int) -> int:  # the trips show the local time of the machine
    return _minutes((datetime(2026, 11, 26, 8, 0, tzinfo=UTC) + timedelta(minutes=minute)).astimezone().strftime("%H:%M"))


def _ignition(home, value, minute):
    at = (datetime(2026, 11, 26, 8, 0, tzinfo=UTC) + timedelta(minutes=minute)).isoformat()
    home.states["binary_sensor.ignition"] = state("binary_sensor.ignition", value, at=at)


def _stood_at_home(vid):
    """The route of an earlier drive ended here (so the car ARRIVED where it stood)."""
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?, '2026-11-26T05:00:00+00:00', 52.5200, 13.4050, 0)",
            (vid,),
        )


def _errand(moves, first_report=1, on_the_way=lambda minute: None):
    """Home, then (after hours) the way there with a report a minute from minute `first_report` on, three minutes at the pump, the way back."""
    moves(52.5200, 13.4050, 0)
    lat = 52.5200
    for m in range(1, 6):
        lat += STEP
        on_the_way(m)
        if m >= first_report:
            moves(lat, 13.4050, T0 + m)
    for m in range(6, 9):  # the engine runs, the phone jitters by a few metres
        moves(lat + 0.00005 * (m % 2), 13.4050, T0 + m)
    for m in range(9, 14):
        lat -= STEP
        moves(lat, 13.4050, T0 + m)


# ------------------------------------------------------------------ an ignition entity that is late


@pytest.mark.parametrize("late", [0, 2, 5])
def test_an_ignition_that_says_on_a_few_minutes_late_does_not_lose_the_way_there(client, home, monkeypatch, late):
    _ignition(home, "off", T0 - 200)
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on", "e.ignition": "binary_sensor.ignition"})
    _errand(moves, on_the_way=lambda m: _ignition(home, "on", T0 + m) if m == max(1, late) else None)
    _ignition(home, "off", T0 + 14)
    made = _finish(vid, clock)
    assert len(made) == 1, _desc(made)  # (three minutes at the pump are no stop: it is ONE drive)
    assert 7.5 < made[0]["distance_km"] < 8.5, _desc(made)  # there AND back
    assert abs(_minutes(made[0]["start_time"]) - _local_minute(T0)) <= 2, _desc(made)  # it began where the car set off


def test_an_ignition_that_stays_off_makes_no_trip_of_a_phone_on_a_bus(client, home, monkeypatch):
    _ignition(home, "off", T0 - 200)
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on", "e.ignition": "binary_sensor.ignition"})
    _errand(moves)
    made = _finish(vid, clock)
    points, _made = _route(vid)
    assert made == [] and [p for p in points if p["ts"] > "2026-11-26T12:00"] == []  # nothing of it was kept


# ------------------------------------------------------------------ a tracker that says nothing at the start


@pytest.mark.parametrize("first_report", [1, 3, 5])
def test_a_first_report_far_away_after_hours_is_the_way_there_when_the_car_drives_on(client, home, monkeypatch, first_report):
    """The first report comes at the petrol station (5 minutes, 3.6 km): the car stood where its route ended and drives on from there - it DROVE there."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    _stood_at_home(vid)
    _errand(moves, first_report=first_report)
    made = _finish(vid, clock)
    assert len(made) == 1, _desc(made)
    assert 7.5 < made[0]["distance_km"] < 8.5, _desc(made)


def test_a_single_far_report_is_no_trip(client, home, monkeypatch):
    """Nothing follows: a phone that was switched on elsewhere (a train, a plane) is no drive of the car."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    _stood_at_home(vid)
    moves(52.5200, 13.4050, 0)
    moves(52.5200 + 5 * STEP, 13.4050, T0 + 5)
    made = _finish(vid, clock, minutes=120)
    assert made == [] and _route(vid)[0][-1]["trip_id"] == 0  # (the stored point of the earlier drive; nothing was added)
    assert len(_route(vid)[0]) == 1


def test_a_far_report_is_forgotten_after_an_hour(client, home, monkeypatch):
    """The car drives on from that place only after more than an hour: the report was something else, the way there is not made up."""
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    _stood_at_home(vid)
    moves(52.5200, 13.4050, 0)
    far = 52.5200 + 5 * STEP
    moves(far, 13.4050, T0 + 5)
    later = T0 + 5 + 90
    moves(far, 13.4050, later - 1)  # (still there)
    lat = far
    for m in range(1, 5):
        lat -= STEP
        moves(lat, 13.4050, later + m)
    made = _finish(vid, clock)
    assert len(made) == 1 and made[0]["distance_km"] < 4.5, _desc(made)  # only the way back


def test_a_far_report_is_not_the_way_there_when_the_car_drives_on_from_somewhere_else(client, home, monkeypatch):
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    _stood_at_home(vid)
    moves(52.5200, 13.4050, 0)
    moves(52.5200 + 5 * STEP, 13.4050, T0 + 5)  # a far report ...
    lat = 52.5200 + 40 * STEP  # ... and eleven minutes later the car is somewhere else and drives on from THERE
    moves(lat, 13.4050, T0 + 16)
    for m in range(1, 5):
        lat += STEP
        moves(lat, 13.4050, T0 + 16 + m)
    made = _finish(vid, clock)
    assert len(made) == 1 and made[0]["distance_km"] < 4.5, _desc(made)
