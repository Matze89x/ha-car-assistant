"""Where a drive of a tracker begins: at the place the car STOOD, however densely the tracker reports while it pulls away (GitHub issue 34). The rules of a
drive (``habridge._track_step``) are asked directly, report by report, as the live connection and the history replay ask them."""

import itertools
import math
import random
from datetime import UTC, datetime, timedelta

import pytest

from carassistant import habridge, trips

HOME = (52.5200, 13.4050)  # where the car stands
METRE = 1 / 111_320  # one metre of latitude
T0 = datetime(2026, 11, 26, 8, 0, tzinfo=UTC)


class Car:
    """A tracker: ``at(second, metres north of home)`` is one report; what the rules keep is collected in ``kept``."""

    def __init__(self):
        self.st: dict = {}
        self.kept: list[dict] = []

    def at(self, second, metres, parked=False, accuracy=8, running=False):
        points, track, note = habridge._track_step(
            self.st, HOME[0] + metres * METRE, HOME[1], T0 + timedelta(seconds=second), accuracy, parked, running
        )
        if points:
            self.kept += points
            self.st["track"] = track
        return note

    def parked(self, until=600, every=30, jitter=0, **kw):
        for i, second in enumerate(range(0, until + 1, every)):
            self.at(second, jitter * (i % 3 - 1), **kw)

    def pulls_away(self, since, step, vmax_kmh, seconds=180, accel=1.0, **kw):
        """Reports every ``step`` seconds while the car accelerates from standstill; returns the last (second, metres)."""
        metres, speed, second = 0.0, 0.0, 0
        while second < seconds:
            for _ in range(step):
                speed = min(vmax_kmh / 3.6, speed + accel)
                metres += speed
            second += step
            self.at(since + second, metres, **kw)
        return since + second, metres

    def start(self) -> int:
        """How far from the parking place the drive begins (metres)."""
        return round((self.kept[0]["lat"] - HOME[0]) / METRE)

    def began(self) -> int:
        """When the drive begins (seconds after T0)."""
        return int((datetime.fromisoformat(self.kept[0]["ts"]) - T0).total_seconds())


@pytest.mark.parametrize(("every", "vmax"), [(1, 50), (1, 100), (2, 50), (5, 25), (5, 28), (5, 50), (10, 15), (10, 30), (30, 30), (60, 30)])
def test_the_drive_begins_where_the_car_stood_however_dense_the_reports_are(every, vmax):
    car = Car()
    car.parked()
    car.pulls_away(600, every, vmax)
    assert car.kept, "no drive at all was recorded"
    assert car.start() == 0, car.kept[:3]
    assert 600 <= car.began() <= 600 + max(every, 10)  # (the last moment it was still there, not the time it was parked)


@pytest.mark.parametrize(("slow", "stops"), [(120, False), (300, False), (480, True)])
def test_a_slow_way_out_keeps_its_start_while_the_ignition_says_on(slow, stops):
    car = Car()
    car.parked(parked=True)
    metres = 0.0
    for i in range(1, slow // 5 + 1):  # walking pace in a car park, then a queue (stopping now and then)
        metres += 0 if stops and i % 8 in (6, 7) else 7.5
        car.at(600 + i * 5, metres, running=True)
    for i in range(1, 13):  # then the road
        car.at(600 + slow + i * 5, metres + i * 70, running=True)
    assert car.start() == 0, car.kept[:3]


def test_a_short_way_out_keeps_its_start_without_an_ignition_entity_too():
    car = Car()
    car.parked()
    for i in range(1, 11):  # 75 m at walking pace
        car.at(600 + i * 5, i * 7.5)
    for i in range(1, 13):
        car.at(650 + i * 5, 75 + i * 70)
    assert car.start() == 0, car.kept[:3]


@pytest.mark.parametrize("back_from", [200, 800])
def test_walking_back_to_the_car_and_driving_off_at_once_starts_at_the_car(back_from):
    car = Car()
    car.parked()
    second, metres = 600, 0.0
    while metres < back_from:  # to the shop ...
        second, metres = second + 5, metres + 7
        car.at(second, metres)
    for _ in range(30):  # ... fifteen minutes there ...
        second += 30
        car.at(second, metres)
    while metres > 0:  # ... and back
        second, metres = second + 5, max(0.0, metres - 7)
        car.at(second, metres)
    assert car.kept == []
    for i in range(1, 30):  # in and off: the car drives the other way
        car.at(second + 10 + i, -min(i * i / 2, 14 * i - 98))
    assert car.kept and abs(car.start()) <= 40, car.start()


@pytest.mark.parametrize(("every", "sigma"), [(1, 3), (1, 5), (5, 5), (2, 4)])
def test_walking_with_the_usual_noise_of_a_phone_is_no_drive(every, sigma):
    for seed in range(5):
        noise = random.Random(seed)
        car = Car()
        car.parked()
        for second in range(every, 601, every):
            car.at(600 + second, 1.4 * second + noise.gauss(0, sigma))
        assert car.kept == [], (seed, car.kept[:3])


@pytest.mark.parametrize("sigma", [8, 12, 15])
def test_a_parked_tracker_with_a_noisy_fix_every_second_makes_no_drive(sigma):
    for seed in range(10):
        noise = random.Random(seed)
        car = Car()
        off, keep = 0.0, math.exp(-1 / 15)  # (the error of a receiver wanders: it is much the same a second later)
        for second in range(0, 600):
            off = off * keep + noise.gauss(0, sigma * math.sqrt(1 - keep * keep))
            car.at(second, off)
        assert car.kept == [], (seed, car.kept[:3])


def test_slow_driving_after_the_ignition_was_off_for_a_moment_is_not_lost():
    car = Car()
    car.parked()
    second, metres = car.pulls_away(600, 3, 50, running=True)
    car.at(second + 120, metres, parked=True)  # one report while the ignition says off
    for i in range(1, 261):  # then a queue at 3 m/s for thirteen minutes
        car.at(second + 120 + i * 3, metres + i * 9, running=True)
    ends = [datetime.fromisoformat(p["ts"]) for p in car.kept]
    assert max(b - a for a, b in itertools.pairwise(ends)) < trips.TRIP_GAP  # one drive, no hole
    assert round((car.kept[-1]["lat"] - HOME[0]) / METRE) > metres + 2200


def test_a_report_after_the_night_forgets_that_the_car_stood():
    car = Car()
    car.parked()
    second, metres = car.pulls_away(600, 5, 50, running=True)
    car.at(second + 30, metres, parked=True)
    car.kept = []
    car.at(40_000, metres + 60, running=True)
    for i in range(1, 100):  # slowly on
        car.at(40_000 + i * 5, metres + 60 + i * 10, running=True)
    assert len(car.kept) > 20 and round((car.kept[0]["lat"] - HOME[0]) / METRE) == round(metres)


def test_a_piece_of_history_read_again_begins_where_the_car_stood_then():
    car = Car()
    car.at(0, 0)
    car.at(1800, 4000)  # a live report from the destination, the history could not be had yet
    car.at(0, 0)  # the retry: the history is older than what was seen
    car.at(30, 0)
    for i in range(1, 41):
        car.at(30 + i * 10, i * 100)
    assert car.kept and car.start() == 0, car.kept[:3]


def test_a_wobble_on_the_way_back_to_the_car_is_not_the_start_of_a_late_ignition():
    car = Car()
    car.parked(parked=True)
    metres, second = -420.0, 600
    for i in range(1, 61):  # walking back to the car, ignition off; three fixes jump ahead
        second, metres = second + 5, metres + 7
        car.at(second, metres + {10: 20, 11: 40, 12: 20}.get(i, 0), parked=True)
    car.at(second + 20, 0, parked=True)
    for i in range(1, 20):
        car.at(second + 20 + i * 5, i * 40, running=True)
    assert car.kept and abs(car.start()) <= 45, car.start()


@pytest.mark.parametrize("every", [1, 5, 10, 20])
def test_walking_about_with_the_tracker_is_no_drive(every):
    car = Car()
    car.parked()
    for second in range(every, 901, every):  # fifteen minutes on foot, 1.4 m/s
        car.at(600 + second, 1.4 * second)
    assert car.kept == []


@pytest.mark.parametrize("every", [1, 5])
def test_a_drive_after_a_long_walk_does_not_begin_at_home(every):
    car = Car()
    car.parked()
    for second in range(every, 601, every):  # ten minutes on foot (840 m) ...
        car.at(600 + second, 1.4 * second)
    for i in range(1, 25):  # ... and then a car or a bus from there, without a stop
        car.at(1200 + i * 5, 840 + i * 60)
    assert car.kept and car.start() > 500, car.start()


@pytest.mark.parametrize(("every", "jitter"), [(1, 12), (30, 15), (300, 10)])
def test_a_parked_tracker_that_jitters_makes_no_drive(every, jitter):
    car = Car()
    car.parked(until=7200, every=every, jitter=jitter)
    assert car.kept == []


def test_a_parked_tracker_that_drifts_slowly_makes_no_drive():
    car = Car()
    for minute in range(120):  # 3 m a minute: 360 m in two hours
        car.at(minute * 60, 3 * minute)
    assert car.kept == []


def test_a_tracker_that_says_nothing_while_parked_starts_where_it_last_was():
    car = Car()
    car.at(0, 0)
    for i in range(1, 30):  # silent for five minutes, then dense reports of the car pulling away
        car.at(300 + i, i * i / 2 if i < 14 else 98 + (i - 14) * 14)
    assert car.kept and car.start() == 0 and 295 <= car.began() <= 310, (car.start(), car.began())


def test_an_ignition_that_was_off_for_a_short_stop_starts_the_next_drive_at_the_parking_place():
    car = Car()
    car.parked()
    last_second, last_metres = car.pulls_away(600, 5, 50)
    for i in range(1, 9):  # the ignition is off for four minutes (less than the ten that end a drive by silence)
        car.at(last_second + i * 30, last_metres, parked=True)
    car.kept = []
    off_until = last_second + 240
    for i in range(1, 40):  # and on again: the car pulls away in dense reports
        car.at(off_until + i, last_metres + min(i * i / 2, 14 * i))
    assert car.kept, "the second drive was not recorded"
    assert round((car.kept[0]["lat"] - HOME[0]) / METRE) == round(last_metres), car.kept[:2]


@pytest.mark.parametrize("every", [1, 5, 30])
def test_a_late_ignition_keeps_the_parking_place_as_the_start(every):
    car = Car()
    car.parked(parked=True)
    metres, second = 0.0, 600
    while second < 720:  # the car drives at 30 km/h while the ignition entity still says off
        second += every
        metres += every * 30 / 3.6
        car.at(second, metres, parked=True)
    for _ in range(3):  # ... and then it turns on
        second += max(every, 5)
        metres += max(every, 5) * 30 / 3.6
        car.at(second, metres)
    assert car.kept and car.start() == 0, car.kept[:3]


def test_a_walk_with_the_ignition_off_is_no_part_of_the_drive():
    car = Car()
    car.parked(parked=True)
    for second in range(5, 601, 5):  # on foot, the ignition says off
        car.at(600 + second, 1.4 * second, parked=True)
    for i in range(1, 20):  # the drive starts where the person got in
        car.at(1200 + i * 5, 840 + i * 40)
    assert car.kept and abs(car.start() - 840) <= 45, car.start()


def test_a_fix_that_jumps_is_never_the_place_where_the_car_stood():
    car = Car()
    car.parked()
    car.at(601, 12_000)  # a bad fix, twelve kilometres away a second later
    car.at(602, 0)
    car.pulls_away(603, 5, 50)
    assert car.kept and all(-50 < (p["lat"] - HOME[0]) / METRE < 5000 for p in car.kept), car.kept[:3]
    assert car.start() == 0


def test_the_start_is_never_so_old_that_the_drive_would_be_cut_from_it():
    car = Car()
    car.parked()
    car.pulls_away(600, 5, 50)
    first, second = (datetime.fromisoformat(p["ts"]) for p in car.kept[:2])
    assert timedelta(0) < second - first < trips.TRIP_GAP


def test_the_drive_after_a_short_errand_begins_at_the_car_when_the_way_back_was_silent():
    car = Car()
    car.parked()
    second, metres = car.pulls_away(600, 10, 50, running=True)
    for i, away in enumerate((40, 120, 240, 350), 1):  # the ignition is off and the phone goes to the shop, the way back is not reported
        car.at(second + i * 60, metres + away, parked=True)
    car.kept = []
    for i in range(1, 12):  # in the car again, driving on the other way
        car.at(second + 460 + i * 15, metres - 40 - i * 100, running=True)
    assert car.kept and abs((car.kept[0]["lat"] - HOME[0]) / METRE - metres) < 1, car.kept[:2]


@pytest.mark.parametrize("queue", [200, 240])
def test_a_late_ignition_keeps_its_start_through_a_queue(queue):
    car = Car()
    car.parked(parked=True)
    second, metres = 600, 0.0
    for _ in range(6):  # off, but driving
        second, metres = second + 10, metres + 140
        car.at(second, metres, parked=True)
    for _ in range(queue // 10):  # a queue, the engine runs
        second, metres = second + 10, metres + 3
        car.at(second, metres, parked=True)
    for _ in range(8):  # on, and at last the entity says so
        second, metres = second + 10, metres + 140
        car.at(second, metres, parked=second < 600 + queue + 120)
    assert car.kept and car.start() == 0, car.kept[:3]


def test_a_late_ignition_keeps_its_start_with_a_tracker_that_reports_every_four_minutes():
    car = Car()
    car.parked(parked=True, every=240, until=480)
    for second, metres in ((720, 1500), (960, 1900)):
        car.at(second, metres, parked=True)
    for second, metres in ((1020, 2500), (1080, 3400), (1320, 5000)):
        car.at(second, metres, running=True)
    assert car.kept and car.start() == 0, car.kept[:3]
