"""Car Assistant against a REAL Home Assistant (tools/real_ha.py): the odometer and the trips that come from it - the things people ask about in the forum - with real
helpers (``input_number``, ``input_boolean``), a template sensor and a state machine that stamps its states the way Home Assistant does.

Opt-in: these tests need a test Home Assistant that answers (``python tools/real_ha.py setup`` once, then ``python tools/real_ha.py start``); without one they are
skipped. They share ONE Home Assistant, so a parallel run takes turns. The app itself runs in this process (the bridge and its live connection are the real code);
what is made up is only the car."""

import fcntl
import sys
import time
import urllib.error
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from tests.test_habridge import install

from carassistant import db, ha, habridge, halive, summary, trips

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import real_ha  # noqa: E402

pytest.importorskip("websocket")
pytestmark = pytest.mark.skipif(not real_ha.running(), reason="no test Home Assistant answers (python tools/real_ha.py start)")


@pytest.fixture(autouse=True)
def one_at_a_time():
    """The tests share one Home Assistant and its helpers: the workers of a parallel run take turns."""
    real_ha.HOME.mkdir(parents=True, exist_ok=True)
    with (real_ha.HOME / "tests.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


class Car:
    """A car whose Home Assistant plugin reads the real Home Assistant; the test asks and pushes time forward with ``pump``."""

    def __init__(self, client, vid, pk, link=None):
        self.client, self.vid, self.pk, self.link = client, vid, pk, link

    def bind(self, every=None, **rows):
        """``slot=entity`` or ``slot=(entity, {option: value})`` - the form of the plugin; the plugin reads at once. ``every``: the interval in seconds."""
        form = {} if every is None else {"every": str(every)}
        for slot, spec in rows.items():
            entity, options = (spec, {}) if isinstance(spec, str) else spec
            form[f"e.{slot}"] = entity
            form.update({f"o.{slot}.{name}": value for name, value in options.items()})
        assert self.client.post(f"/v/{self.vid}/integrations/{self.pk}/bridge", data=form).status_code == 303

    def pump(self, check, seconds=10.0):
        """What the loop of the app does: read whatever is due, again and again, until ``check()`` holds."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            habridge.tick(time.monotonic())
            if check():
                return True
            time.sleep(0.05)
        return False

    def wait_live(self, entity, seconds=30.0):
        """Until the live subscription really follows ``entity`` - a fixed pause was not enough on a busy machine (a change made before that is only found by the
        safety net that is minutes away)."""
        assert self.pump(lambda: entity in self.link.following(), seconds), f"the live connection does not follow {entity}"

    def odometer(self):
        with db.tx() as conn:
            return summary.current_odometer(conn, self.vid)

    def typed(self, km):
        with db.tx() as conn:
            summary.add_odometer(conn, self.vid, km, summary.today().isoformat(), "typed")

    def untyped(self):
        """The figure somebody typed is taken away again (a typo found)."""
        with db.tx() as conn:
            conn.execute("DELETE FROM odometer WHERE vehicle_id = ? AND source = 'typed'", (self.vid,))

    def log(self):
        with db.tx() as conn:
            return [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ? ORDER BY id", (self.vid,))]

    def trips(self):
        """``([distance of every trip], number of points of the route that are kept)``."""
        with db.tx() as conn:
            rows = conn.execute("SELECT distance_km FROM trips WHERE vehicle_id = ?", (self.vid,)).fetchall()
            points = conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (self.vid,)).fetchone()[0]
        return [r["distance_km"] for r in rows], points


@pytest.fixture()
def car(client, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_HA_API", real_ha.url() + "/api")
    monkeypatch.setenv("SUPERVISOR_TOKEN", real_ha.token())
    monkeypatch.setattr(
        habridge, "IGNITION_HOLD", 2.0
    )  # (an ignition that goes off is believed after 90 seconds: a test cannot wait that long)
    ha._cache.clear()
    habridge._state.clear()
    real_ha.api(
        "GET", "/api/states", timeout=60
    )  # (a Home Assistant that has been left alone for a while answers its first request slowly: not what the waits below are about)
    real_ha.call("input_number", "set_value", entity_id="input_number.car_odometer", value=86000)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    link = halive.Link()
    habridge.attach(link)
    link.start()
    vid, pk = install(client)
    client.post(f"/v/{vid}/modules/trips", data={"enabled": "1"})
    try:
        yield Car(client, vid, pk, link)
    finally:
        link.stop()
        habridge.attach(None)
        habridge._state.clear()


def set_helper(entity, value):
    real_ha.call("input_number", "set_value", entity_id=f"input_number.{entity}", value=value)


# ------------------------------------------------------------------ the odometer


def test_an_odometer_helper_arrives_within_seconds_and_the_next_change_too(car):
    car.bind(odometer_km="input_number.car_odometer")
    assert car.pump(lambda: car.odometer() == 86000)
    car.wait_live("input_number.car_odometer")  # the live subscription is up
    set_helper("car_odometer", 86010.5)
    assert car.pump(lambda: car.odometer() == 86010, 20)  # an event, not the safety net that is minutes away
    set_helper("car_odometer", 86123.4)
    assert car.pump(lambda: car.odometer() == 86123, 20)


def test_a_change_right_after_saving_is_not_lost(car):
    """Found with a real Home Assistant: a change in the first moment after saving (before the live subscription was made) was seen only by the safety net."""
    car.bind(odometer_km="input_number.car_odometer")
    assert car.pump(lambda: car.odometer() == 86000)
    set_helper("car_odometer", 86050)  # at once - nothing follows the helper yet
    assert car.pump(lambda: car.odometer() == 86050, 20)


def test_a_figure_that_was_typed_higher_holds_back_the_reading_and_the_log_says_so_once(car):
    car.typed(87000)  # a fill-up, a service ... somebody typed more than the helper says
    car.bind(odometer_km="input_number.car_odometer")
    assert car.pump(lambda: any("less than the odometer" in line for line in car.log()))
    assert car.odometer() == 87000
    set_helper("car_odometer", 86200)
    car.pump(lambda: False, 2)
    assert sum("less than the odometer" in line for line in car.log()) == 1 and car.odometer() == 87000  # said once, not at every change
    set_helper("car_odometer", 87100)
    assert car.pump(lambda: car.odometer() == 87100, 20)  # it counts again as soon as it is higher


def test_a_typo_that_is_corrected_lets_the_reading_that_was_held_back_count_again(car):
    """Found with a real Home Assistant: after the correction the odometer stayed where it was until the car drove on (a parked car's helper does not change)."""
    car.bind(odometer_km="input_number.car_odometer", every=10)
    assert car.pump(lambda: car.odometer() == 86000)
    car.wait_live("input_number.car_odometer")
    car.typed(186000)  # one digit too many
    set_helper("car_odometer", 86010)
    car.pump(lambda: False, 2.5)
    assert car.odometer() == 186000  # held back
    car.untyped()
    assert car.pump(lambda: car.odometer() == 86010, 25)  # Home Assistant changed nothing: the figure that was held back is offered again


def test_miles_are_turned_into_kilometres_and_a_helper_without_a_unit_counts_as_kilometres(car):
    real_ha.call("input_number", "set_value", entity_id="input_number.car_odometer_miles", value=53600)
    car.bind(odometer_km="input_number.car_odometer_miles")
    assert car.pump(lambda: car.odometer() == 86261)  # 53,600 mi
    set_helper("car_odometer_nounit", 86400)
    car.bind(odometer_km="input_number.car_odometer_nounit")
    assert car.pump(lambda: car.odometer() == 86400)


def test_a_template_sensor_follows_its_helper(car):
    car.bind(odometer_km="sensor.car_odometer_sensor")
    assert car.pump(lambda: car.odometer() == 86000)
    car.wait_live("sensor.car_odometer_sensor")
    set_helper("car_odometer", 86500)
    assert car.pump(lambda: car.odometer() == 86500, 20)


def test_unavailable_and_unknown_leave_the_last_value_where_it_was(car):
    attributes = {"unit_of_measurement": "km", "device_class": "distance", "state_class": "total_increasing"}
    real_ha.set_state("sensor.fake_car_odometer", "86600", **attributes)
    car.bind(odometer_km="sensor.fake_car_odometer")
    assert car.pump(lambda: car.odometer() == 86600)
    car.wait_live("sensor.fake_car_odometer")
    for state in ("unavailable", "unknown"):
        real_ha.set_state("sensor.fake_car_odometer", state, **attributes)
        car.pump(lambda: False, 1.5)
        assert car.odometer() == 86600
    real_ha.set_state("sensor.fake_car_odometer", "86650.7", **attributes)
    assert car.pump(lambda: car.odometer() == 86651, 20)


def test_a_helper_made_with_the_default_maximum_cannot_hold_an_odometer(car):
    """Not our doing, but the question comes up: ``input_number`` has a maximum (100 unless set), Home Assistant refuses a higher value."""
    with pytest.raises(urllib.error.HTTPError) as refused:
        real_ha.call("input_number", "set_value", entity_id="input_number.car_odometer_default_max", value=86020)
    assert refused.value.code == 400


# ------------------------------------------------------------------ trips from a tracker


def park(entity, lat, lon, accuracy=8):
    """The tracker stands here (before the plugin is told to read it: the first thing it sees is where the car stands)."""
    real_ha.set_state(entity, "home", latitude=lat, longitude=lon, gps_accuracy=accuracy)


def drive(car, entity, steps, dlat, dlon, accuracy=8, pause=1.05):
    """From where the tracker is now it moves ``steps`` times, once a second (the time of a reading is the second Home Assistant stamped on the state)."""
    here = real_ha.api("GET", f"/api/states/{entity}")["attributes"]
    car.pump(lambda: False, 1.0)  # (the reading of the place it stood)
    for i in range(1, steps + 1):
        real_ha.set_state(
            entity,
            "not_home",
            latitude=round(here["latitude"] + i * dlat, 6),
            longitude=round(here["longitude"] + i * dlon, 6),
            gps_accuracy=accuracy,
        )
        car.pump(lambda: False, pause)


def test_a_drive_with_a_tracker_and_the_ignition_becomes_a_trip_when_the_ignition_goes_off(car):
    park("device_tracker.ca_car", 52.5, 13.4)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 10, 0.0010, 0.0006)  # about 1.5 km
    assert car.trips()[0] == [] and car.trips()[1] >= 8  # the points are kept, the drive is not over
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: car.trips()[0], 10)
    (distance,) = car.trips()[0]
    assert 0.9 < distance < 1.6  # (10 steps of about 120 m)


def test_an_ignition_that_drops_for_a_moment_does_not_cut_the_drive(car):
    """A Bluetooth connection that drops and comes back is no end of the drive: the ignition has to stay off for the hold time (2 s here, 90 s in the app)."""
    park("device_tracker.ca_car", 52.5, 13.4)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 5, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 0.6)  # a moment ...
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")  # ... and it is back
    assert not car.pump(lambda: car.trips()[0], 4)  # more than the hold passes: the drive goes on
    drive(car, "device_tracker.ca_car", 5, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: car.trips()[0], 12)  # it stayed off: now the drive is over
    (distance,) = car.trips()[0]  # ONE trip, not two
    assert 0.9 < distance < 1.6


def test_a_person_entity_makes_trips_like_a_tracker(car):
    park("person.ca_test", 52.8, 13.7)
    car.bind(position=("person.ca_test", {"track": "1"}), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "person.ca_test", 8, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: car.trips()[0], 10)


@pytest.mark.parametrize(
    ("options", "accuracy", "dlat", "why"),
    [
        ({}, 8, 0.0010, "the option *Record trips* is off (the default)"),
        ({"track": "1"}, 150, 0.0010, "the tracker calls its fix inexact (over 100 m)"),
    ],
)
def test_no_route_is_kept_when(car, options, accuracy, dlat, why):
    park("device_tracker.ca_car", 52.6, 13.5)
    car.bind(position=("device_tracker.ca_car", options), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, dlat, 0.0006, accuracy=accuracy)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 2)
    assert car.trips() == ([], 0), why


def test_a_tracker_that_only_jitters_keeps_no_points_and_the_ignition_off_keeps_none_either(car):
    park("device_tracker.ca_car", 52.9, 13.8)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)  # the ignition is off
    drive(car, "device_tracker.ca_car", 6, 0.0010, 0.0006)  # it moves, but the ignition says the car is off: nothing is kept
    assert car.trips() == ([], 0)
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, 0.0000, 0.00002)  # from where it stands now: a few metres of jitter
    assert car.trips() == ([], 0)


def has_a_recorder():
    """Does this test Home Assistant keep a history (the ``recorder:`` and ``history:`` of the configuration of tools/real_ha.py)?"""
    start = (datetime.now(UTC) - timedelta(minutes=1)).isoformat().replace("+", "%2B")
    try:
        real_ha.api("GET", f"/api/history/period/{start}?filter_entity_id=input_boolean.car_ignition")
    except urllib.error.HTTPError:
        return False
    return True


@pytest.mark.skipif(
    not real_ha.running() or not has_a_recorder(),
    reason="this test Home Assistant keeps no history (restart it: python tools/real_ha.py stop; start)",
)
def test_a_drive_the_app_did_not_see_is_read_from_the_history_of_home_assistant(car, monkeypatch):
    """The app looks away (an update, a restart): the car drives, the ignition goes on and off, and when the app looks again the tracker stands somewhere else
    and nothing was seen on the way. Home Assistant's recorder has all of it - the drive becomes a trip."""
    monkeypatch.setattr(trips, "TRIP_GAP", timedelta(seconds=6))  # (a test cannot wait ten minutes for a silence in the reports)
    park("device_tracker.ca_car", 52.45, 13.45)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    assert car.pump(lambda: habridge._state[car.pk].get("seen"))
    with db.tx() as conn:  # (a car whose drives were recorded before)
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?, ?, 52.45, 13.45, 0)",
            (car.vid, "2020-01-01T00:00:00+00:00"),
        )
    # the app does not look from here on: nothing is pumped
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    time.sleep(1.1)
    for i in range(1, 9):
        real_ha.set_state(
            "device_tracker.ca_car",
            "not_home",
            latitude=round(52.45 + i * 0.0010, 6),
            longitude=round(13.45 + i * 0.0006, 6),
            gps_accuracy=8,
        )
        time.sleep(1.05)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    time.sleep(6.5)  # the recorder writes to its database every five seconds
    assert car.trips() == ([], 1)  # (the point put there by hand, nothing else)
    assert car.pump(lambda: car.trips()[0], 20)
    (distance,) = car.trips()[0]
    assert 0.7 < distance < 1.3  # (8 steps of about 120 m)
    assert any(line.startswith("caught up from the history of Home Assistant") for line in car.log())


# ------------------------------------------------------------------ a stop between two drives (a shop)


def walk(car, entity, steps, accuracy=8, pause=1.05):
    """A phone that is taken into a shop keeps reporting: a few steps (55 m) this way and that around the place where it is now."""
    here = real_ha.api("GET", f"/api/states/{entity}")["attributes"]
    for i in range(1, steps + 1):
        real_ha.set_state(
            entity,
            "not_home",
            latitude=round(here["latitude"] + (0.0005 if i % 2 else 0), 6),
            longitude=here["longitude"],
            gps_accuracy=accuracy,
        )
        car.pump(lambda: False, pause)


@pytest.fixture()
def quick(monkeypatch):
    """The rules of a drive in seconds instead of minutes: a silence of six seconds ends a drive, five seconds within 100 m are a stop (and walking is slower than
    70 m a second - the steps of these tests are 55 m and about a second apart)."""
    monkeypatch.setattr(trips, "TRIP_GAP", timedelta(seconds=6))
    monkeypatch.setattr(trips, "STOP_MIN", timedelta(seconds=5))
    monkeypatch.setattr(trips, "WALK_MS", 70.0)
    monkeypatch.setattr(trips, "STOP_RADIUS_M", 100.0)  # (and "one place" is 100 m, not 250: the steps of a drive here are 118 m a second)


def close_the_drive(car, seconds=7.5):
    """Nothing new for longer than the silence that ends a drive; then whatever the loop of the app does at its next look."""
    car.pump(lambda: False, seconds)
    with db.tx() as conn:
        trips.from_track(conn, car.vid)


def test_a_phone_in_a_shop_makes_the_way_there_and_the_way_back_two_trips(car, quick):
    """The phone has no ignition entity: it reports all the time it is in the shop. Before, the way there, the shop and the way back were ONE drive."""
    park("device_tracker.ca_car", 52.3, 13.2)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}))
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, 0.0010, 0.0006)  # the way there: about 0.7 km
    walk(car, "device_tracker.ca_car", 9)  # in the shop
    assert car.pump(lambda: len(car.trips()[0]) == 1, 6)  # the way there is a trip while the phone is still in the shop
    drive(car, "device_tracker.ca_car", 6, -0.0010, -0.0006)  # the way back
    close_the_drive(car)
    distances, _points = car.trips()
    assert len(distances) == 2 and all(0.45 < d < 0.9 for d in distances), distances
    with db.tx() as conn:
        open_rows = conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL", (car.vid,)).fetchone()[0]
    assert open_rows == 0


def test_with_an_ignition_entity_the_stop_is_the_ignition_and_nothing_changes(car, quick):
    park("device_tracker.ca_car", 52.4, 13.3)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: len(car.trips()[0]) == 1, 10)  # the ignition ends the way there at once
    walk(car, "device_tracker.ca_car", 6)  # the ignition is off: nothing of the walking is kept
    assert car.trips()[1] <= 8
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, -0.0010, -0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: len(car.trips()[0]) == 2, 10)
    assert all(0.45 < d < 0.9 for d in car.trips()[0]), car.trips()[0]


def test_an_ignition_that_says_on_late_does_not_lose_the_way_there(car, quick, monkeypatch):
    """A cloud entity says ON some minutes (seconds here) after the car set off: what the car did while the entity still read off is kept for a while and is the
    start of the drive. Before, the way there was dropped and only the rest of the drive was a trip."""
    monkeypatch.setattr(habridge, "HOLD_S", 8.0)  # (six minutes in the app)
    park("device_tracker.ca_car", 52.45, 13.45)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    car.pump(lambda: False, 2.5)  # (the ignition has been off for longer than the hold: the car stands)
    drive(car, "device_tracker.ca_car", 3, 0.0010, 0.0006)  # the car sets off, the entity still says off
    assert car.trips()[1] == 0  # (nothing is stored yet)
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.2)
    drive(car, "device_tracker.ca_car", 4, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: car.trips()[0], 10)
    (distance,) = car.trips()[0]
    # seven steps of about 118 m: the way there is in it (the four after the ignition alone are 0.47 km)
    assert 0.7 < distance < 1.0, distance


def test_a_tracker_that_reports_once_on_the_way_back_keeps_a_way_back_of_four_kilometres(car, quick):
    """A car integration that reports now and then: ONE report on the way back, more than three kilometres from the shop. The car had arrived at the shop, so
    that report is the end of a drive from there."""
    park("device_tracker.ca_car", 52.5, 13.5)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}))
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 6, 0.0010, 0.0006)  # the way there
    car.pump(lambda: False, 7.5)  # the stop: nothing reported, longer than the silence that ends a drive
    here = real_ha.api("GET", "/api/states/device_tracker.ca_car")["attributes"]
    real_ha.set_state(
        "device_tracker.ca_car", "not_home", latitude=round(here["latitude"] + 0.036, 6), longitude=here["longitude"], gps_accuracy=8
    )
    car.pump(lambda: False, 1.5)
    close_the_drive(car)
    distances, _points = car.trips()
    assert len(distances) == 2 and 3.5 < distances[1] < 4.5, distances


def test_a_tracker_that_is_unavailable_for_a_moment_does_not_cut_the_drive(car, quick):
    park("device_tracker.ca_car", 52.55, 13.55)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}), ignition="input_boolean.car_ignition")
    real_ha.call("input_boolean", "turn_on", entity_id="input_boolean.car_ignition")
    car.pump(lambda: False, 1.5)
    drive(car, "device_tracker.ca_car", 4, 0.0010, 0.0006)
    here = real_ha.api("GET", "/api/states/device_tracker.ca_car")["attributes"]
    real_ha.set_state("device_tracker.ca_car", "unavailable")  # the phone loses its connection ...
    car.pump(lambda: False, 2.0)
    real_ha.set_state(
        "device_tracker.ca_car", "not_home", latitude=here["latitude"] + 0.0010, longitude=here["longitude"] + 0.0006, gps_accuracy=8
    )
    car.pump(lambda: False, 1.0)  # ... and is back
    drive(car, "device_tracker.ca_car", 4, 0.0010, 0.0006)
    real_ha.call("input_boolean", "turn_off", entity_id="input_boolean.car_ignition")
    assert car.pump(lambda: car.trips()[0], 10)
    distances, _points = car.trips()
    assert len(distances) == 1 and 0.7 < distances[0] < 1.5, distances


@pytest.mark.skipif(
    not real_ha.running() or not has_a_recorder(),
    reason="this test Home Assistant keeps no history (restart it: python tools/real_ha.py stop; start)",
)
def test_a_shopping_trip_the_app_did_not_see_is_read_from_the_history_as_two_trips(car, quick):
    """The app looks away (an update, a restart) for the whole of it: the way there, the shop, the way back. The recorder has every report."""
    park("device_tracker.ca_car", 52.35, 13.35)
    car.bind(position=("device_tracker.ca_car", {"track": "1"}))
    assert car.pump(lambda: habridge._state[car.pk].get("seen"))
    with db.tx() as conn:  # (a car whose drives were recorded before)
        conn.execute(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?, ?, 52.35, 13.35, 0)",
            (car.vid, "2020-01-01T00:00:00+00:00"),
        )
    # the app does not look from here on: nothing is pumped
    time.sleep(1.1)
    entity = "device_tracker.ca_car"
    for i in range(1, 7):  # the way there
        real_ha.set_state(entity, "not_home", latitude=round(52.35 + i * 0.0010, 6), longitude=round(13.35 + i * 0.0006, 6), gps_accuracy=8)
        time.sleep(1.05)
    for i in range(1, 10):  # the shop
        real_ha.set_state(entity, "not_home", latitude=round(52.356 + (0.0005 if i % 2 else 0), 6), longitude=13.3536, gps_accuracy=8)
        time.sleep(1.05)
    for i in range(1, 7):  # the way back
        real_ha.set_state(
            entity, "not_home", latitude=round(52.356 - i * 0.0010, 6), longitude=round(13.3536 - i * 0.0006, 6), gps_accuracy=8
        )
        time.sleep(1.05)
    time.sleep(6.5)  # the recorder writes to its database every five seconds
    assert car.trips() == ([], 1)  # (the point put there by hand, nothing else)
    assert car.pump(lambda: car.trips()[0], 20)
    close_the_drive(car)
    distances, _points = car.trips()
    assert len(distances) == 2 and all(0.45 < d < 0.9 for d in distances), distances
    assert any(line.startswith("caught up from the history of Home Assistant") for line in car.log())
