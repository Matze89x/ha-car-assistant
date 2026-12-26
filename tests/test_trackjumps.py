"""Jumps of a recorded track (trackjumps.py): a position that is wrong or late gives no top speed and no hard braking, a real fast run stays as it is."""

import math
from datetime import UTC, datetime, timedelta

from carassistant import drivestyle, trackjumps, trips

T0 = datetime(2026, 11, 20, 7, 0, tzinfo=UTC)
M_PER_DEG = 111_195.0


def track(legs, times=True):
    """A track going north from an invented place. ``legs``: ``(seconds, metres)``; a negative way goes back south."""
    north, t = 0.0, T0
    out = [(50.0, 8.0, t if times else None)]
    for seconds, metres in legs:
        north, t = north + metres, t + timedelta(seconds=seconds)
        out.append((50.0 + north / M_PER_DEG, 8.0, t if times else None))
    return out


def at(kmh, seconds=1, n=1):
    """``n`` legs at ``kmh``."""
    return [(seconds, kmh / 3.6 * seconds)] * n


def rows(points):
    return [{"lat": lat, "lon": lon, "ts": when.isoformat() if when else None} for lat, lon, when in points]


def test_a_spike_out_and_back_is_left_out():
    points = track([*at(50, n=10), (1, 200), (3, -186), *at(50, n=10)])
    assert trackjumps.jumps(points) == {11, 12}
    found = trips.stats(rows(points))
    assert found["max_kmh"] == 50.0 and found["hard_brakes"] == 0 and abs(found["acc"]) < 0.5 and abs(found["dec"]) < 0.5
    assert [p[2] for p in found["points"][10:14]] == [50.0, 50.0, 50.0, 50.0]  # drawn with the speed before the spike
    assert drivestyle.measure(points)["top_kmh"] <= 50.1


def test_a_spike_under_the_hard_limit_is_left_out_too():
    """Neither leg is near 250 km/h: it is the turning round that no car does."""
    points = track([*at(30, seconds=2, n=8), (2, -60), (2, 110), *at(45, seconds=4, n=8)])
    assert {9, 10} <= trackjumps.jumps(points)
    assert trips.stats(rows(points))["max_kmh"] == 45.0


def test_one_leap_after_a_long_stand_is_left_out():
    points = track([(340, 38), (3, 193), *at(37, seconds=14, n=2), *at(20, seconds=4, n=4)])
    assert trackjumps.jumps(points) == {2}
    assert trips.stats(rows(points))["max_kmh"] == 37.0


def test_a_leap_at_the_very_start_or_end_is_left_out():
    drive = at(20, seconds=3, n=10)
    assert trackjumps.jumps(track([(1, 65), *drive])) == {1}
    assert trackjumps.jumps(track([*drive, (1, 65)])) == {11}


def test_two_leaps_in_a_row_are_left_out():
    points = track([*at(20, n=8), *at(200, n=2), *at(20, n=8)])
    assert trackjumps.jumps(points) == {9, 10}


def test_a_position_that_catches_up_after_a_gap_is_left_out():
    points = track([*at(30, seconds=14, n=3), (106, 789), (7, 280), *at(42, seconds=5, n=3)])
    assert trackjumps.jumps(points) == {5}


def test_a_fast_run_on_the_motorway_stays():
    speeds = [*range(0, 221, 10), *[225] * 60, 215, 230, 220, *range(220, -1, -20)]  # up, 220-230 km/h with some scatter, off again
    points = track([leg for kmh in speeds for leg in at(kmh)])
    assert trackjumps.jumps(points) == set()
    assert trips.stats(rows(points))["max_kmh"] == 230.0
    assert drivestyle.measure(points)["top_kmh"] > 220


def test_a_short_fast_peak_between_fast_legs_stays():
    points = track([*at(80, seconds=12, n=3), (4, 153), *at(124, seconds=21, n=3)])  # 137 km/h for a moment, then 124 goes on
    assert trackjumps.jumps(points) == set()


def test_sparse_positions_every_30_seconds_stay():
    speeds = [30, 45, 100, 180, 210, 210, 190, 90, 40, 30]
    points = track([leg for kmh in speeds for leg in at(kmh, seconds=30)])
    assert trackjumps.jumps(points) == set()
    assert trips.stats(rows(points))["max_kmh"] == 210.0


def test_faster_than_any_road_car_is_always_a_jump():
    assert trackjumps.jumps(track(at(260, seconds=30, n=4))) == {1, 2, 3, 4}


def test_a_track_without_time_stamps_is_not_judged():
    points = track([*at(50, n=5), (1, 500), *at(50, n=5)], times=False)
    assert trackjumps.jumps(points) == set()
    found = trips.stats(rows(points))
    assert found["max_kmh"] is None and found["km"] > 0.5


def test_very_short_tracks():
    assert trackjumps.jumps([]) == set()
    assert trackjumps.jumps(track([])) == set()
    assert trackjumps.jumps(track(at(50))) == set()  # one leg: nothing to judge it against
    assert trackjumps.jumps(track(at(400))) == {1}
    assert trackjumps.jumps(track([*at(5, seconds=3), *at(30, seconds=3)])) == set()  # pulling away
    assert trackjumps.jumps(track([(0, 10), *at(30, n=2)])) == set()  # the same moment twice: no speed, no judgement
    assert trips.stats(rows(track(at(50))))["max_kmh"] == 50.0


def test_a_standing_car_whose_position_wanders_is_no_jump():
    points = track([(1, 5), (1, -5), (1, 6), (1, -6)] * 5)
    assert trackjumps.jumps(points) == set()


def test_the_stored_points_are_not_touched():
    stored = rows(track([*at(50, n=4), (1, 200), (1, -186), *at(50, n=4)]))
    before = [dict(r) for r in stored]
    found = trips.stats(stored)
    assert stored == before and found["n"] == len(before)


def cruise(kmh, step=1, n=30, aside=()):
    """North at ``kmh``; ``aside``: ``(position, metres east)`` for single positions off the way."""
    off = dict(aside)
    per_deg_east = M_PER_DEG * math.cos(math.radians(50))
    return [
        (50.0 + i * step * kmh / 3.6 / M_PER_DEG, 8.0 + off.get(i, 0) / per_deg_east, T0 + timedelta(seconds=i * step)) for i in range(n)
    ]


def test_one_position_off_to_the_side_is_left_out():
    """The two legs to and from it are alike: neither may stand as the proof that the other is real."""
    for kmh, metres, step in ((50, 24, 1), (70, 33, 1), (90, 42, 1), (110, 45, 1), (50, 70, 3), (90, 150, 5)):
        points = cruise(kmh, step, aside=[(15, metres)])
        assert trackjumps.jumps(points) == {15, 16}, (kmh, metres, step)
        found = trips.stats(rows(points))
        assert found["max_kmh"] == kmh and found["hard_brakes"] == 0 and abs(found["acc"]) < 0.5 and abs(found["dec"]) < 0.5
        assert drivestyle.measure(points)["top_kmh"] <= kmh + 0.1


def test_a_wrong_position_to_the_side_at_the_start_or_end_is_left_out():
    assert trackjumps.jumps(cruise(50, aside=[(1, 30)])) == {1, 2}
    assert trackjumps.jumps(cruise(50, aside=[(28, 30)])) == {28, 29}


def test_several_wrong_positions_in_a_ramp_are_left_out():
    """A standing car whose position creeps away and snaps back: the legs in the middle hide each other on the first look."""
    points = track([*at(0, n=10), (1, 35), (1, 35), (1, 35), (1, -105), *at(0, n=8)])
    assert trackjumps.jumps(points) == {11, 12, 13, 14}
    found = trips.stats(rows(points))
    assert found["max_kmh"] is None and found["acc"] == 0.0 and found["dec"] == 0.0


def test_a_sharp_corner_and_a_hard_start_stay():
    north = [(50.0 + i * 8 / M_PER_DEG, 8.0, T0 + timedelta(seconds=i)) for i in range(10)]
    east = [(north[-1][0], 8.0 + i * 8 / (M_PER_DEG * math.cos(math.radians(50))), T0 + timedelta(seconds=9 + i)) for i in range(1, 10)]
    assert trackjumps.jumps([*north, *east]) == set()  # turning off at 29 km/h, seen as one sharp corner
    start = [leg for kmh in (0, 0, 20, 45, 65, 80, 90, 60, 30, 0, 0) for leg in at(kmh)]
    assert trackjumps.jumps(track(start)) == set()


def test_times_with_and_without_a_zone_can_be_mixed():
    """A GPX import keeps the time texts as they are written."""
    points = track([*at(50, n=5), (1, 200), (1, -186), *at(50, n=5)])
    mixed = [(lat, lon, when.astimezone().replace(tzinfo=None) if i % 2 else when) for i, (lat, lon, when) in enumerate(points)]
    assert trackjumps.jumps(mixed) == {6, 7}
    assert drivestyle.measure(mixed)["top_kmh"] <= 50.1


def test_one_wrong_position_in_a_sparse_track_is_left_out():
    """A position every 30 seconds: between such legs no change is out of reach of the time, but out and back AND off the way is no drive."""
    points = cruise(50, step=30, aside=[(15, 2040)])
    assert trackjumps.jumps(points) == {15, 16}
    assert trips.stats(rows(points))["max_kmh"] == 50.0 and drivestyle.measure(points)["top_kmh"] <= 50.1


def test_a_sparse_drive_to_a_dead_end_and_back_stays():
    there = at(100, seconds=30, n=6)
    points = track([*there, *[(seconds, -metres) for seconds, metres in there]])
    assert trackjumps.jumps(points) == set()


def sampled(kmh, every, n=400, noise=0.0):
    """A steady drive north, a position every ``every`` seconds, the times cut to whole seconds as the Plugin API stores them."""
    out = []
    for i in range(n):
        seconds = i * every
        wobble = noise * ((i * 7919 % 11) - 5) / 5  # (fixed, not random)
        out.append((50.0 + (seconds * kmh / 3.6 + wobble) / M_PER_DEG, 8.0, T0 + timedelta(seconds=int(seconds))))
    return out


def test_times_cut_to_whole_seconds_make_no_jumps():
    """Every 1.5 s gives legs of 1 and 2 seconds in turn: the short ones look much faster, the car was not."""
    for every in (1.1, 1.2, 1.3, 1.5, 1.7, 2.3, 2.5, 3.5):
        for kmh in (80, 100, 130, 160):
            for noise in (0.0, 0.3):
                points = sampled(kmh, every, noise=noise)
                assert trackjumps.jumps(points) == set(), (every, kmh, noise)
                found = drivestyle.measure(points)
                assert found["km"] > 0.99 * kmh / 3600 * 399 * every, (every, kmh, noise)
                assert trips.stats(rows(points))["max_kmh"] >= 0.8 * kmh, (every, kmh, noise)  # (a leg no car could drive is left out)


def test_a_wrong_position_is_still_found_where_the_times_are_cut():
    for every in (1.5, 2.5):
        points = sampled(50, every, n=60)
        lat, lon, when = points[30]
        points[30] = (lat + 250 / M_PER_DEG, lon, when)  # 250 m ahead for one position
        assert {30, 31} <= trackjumps.jumps(points), every
        assert drivestyle.measure(points)["top_kmh"] < 110, every


def test_an_uneven_sender_keeps_its_kilometres():
    """Intervals that wander around the second, and more than one position a second: the drive is still counted."""
    for every, wander in ((0.7, 0.2), (1.0, 0.05), (1.5, 0.4), (2.0, 0.5)):
        seconds, points = 0.0, []
        for i in range(400):
            points.append((50.0 + seconds * 100 / 3.6 / M_PER_DEG, 8.0, T0 + timedelta(seconds=int(seconds))))
            seconds += every + wander * ((i * 7919 % 11) - 5) / 5
        assert drivestyle.measure(points)["km"] > 0.97 * 100 / 3600 * seconds, (every, wander)


def test_a_spike_that_shares_its_second_counts_neither_way():
    """Two positions in one second, the first of them wrong: the way there and the way back are both left out."""
    for every in (0.5, 0.95):
        points = sampled(50, every, n=300)
        for k in range(100, 140):
            lat, lon, when = points[k]
            spoiled = [*points[:k], (lat + 250 / M_PER_DEG, lon, when), *points[k + 1 :]]
            assert drivestyle.measure(spoiled)["top_kmh"] < 140, (every, k)
            assert trips.stats(rows(spoiled))["max_kmh"] < 250, (every, k)


def test_cut_times_give_no_speed_no_car_has():
    for every, kmh in ((1.5, 200), (1.5, 230), (0.9, 230)):
        points = sampled(kmh, every)
        assert (trips.stats(rows(points))["max_kmh"] or 0) < 250, (every, kmh)
        assert (drivestyle.measure(points)["top_kmh"] or 0) < 250, (every, kmh)
