"""With the location off nothing that says where the car is goes to the broker; and what is switched off - a group, a car, the sensors as a whole - leaves no
retained value behind (mqtt_ha.py)."""

from datetime import UTC, datetime

import pytest

from carassistant import config, connectors, db, i18n, mqtt_ha, notify

SPOT = ("48.5", "9.25", "Sampletown", "Example Road")


class Broker:
    """What a broker keeps: the last retained message of every topic; an empty one takes the topic away."""

    def __init__(self):
        self.retained: dict[str, str] = {}

    def publish(self, topic, payload=None, retain=False):
        if retain:
            self.retained[topic] = payload

        class _R:
            def wait_for_publish(self, *_a):
                return True

        return _R()

    def alive(self, part: str = "") -> dict[str, str]:
        return {t: p for t, p in self.retained.items() if p and part in t}

    def says(self, *words: str) -> list[str]:
        """The topics whose message holds one of these words."""
        return sorted(t for t, p in self.alive().items() if any(w in p for w in words))


def _publisher(broker: Broker) -> mqtt_ha.Publisher:
    pub = mqtt_ha.Publisher()
    pub._client = broker
    pub._connected.set()
    return pub


def _set(conn, **settings):
    for key, value in settings.items():
        db.set_setting(conn, f"int.mqtt.group.{key}", value)
    conn.commit()
    config.forget_settings()


def _row(conn, vid):
    return conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()


def _drive(conn, vid):
    """A car that says where it is in every way the app knows."""
    connectors.ingest(
        conn,
        vid,
        {
            "position": {"lat": 48.5, "lon": 9.25, "place": "Sampletown", "street": "Example Road"},
            "speed_kmh": 30,
            "doors": {"front_left": True},
        },
        "test",
    )
    connectors.ingest_signals(conn, vid, {"signals": {"plug.street": "Another Lane", "plug.nav": "near Sampletown", "plug.boost": "1.2"}})
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_place, end_place, category, source, distance_km) "
        "VALUES(?, '2026-11-20', '08:00', '08:30', 'Startville', 'Sampletown', 'private', 'track', 12.5)",
        (vid,),
    )
    lines = [mqtt_ha.Placed("Trip finished: 12 km Sampletown", "Trip finished: 12 km")]
    mqtt_ha.add_notice(conn, vid, lines, datetime(2026, 11, 20, tzinfo=UTC))


def test_location_off_withholds_everything_that_says_where(conn, vehicle):
    _set(conn, stats="1")
    _drive(conn, vehicle)
    broker = Broker()
    pub = _publisher(broker)
    pub.publish_vehicle(conn, _row(conn, vehicle))
    assert broker.says(*SPOT, "Startville", "Another Lane") and broker.alive("/position/attributes")

    _set(conn, position="0")
    pub.resend()
    pub.publish_vehicle(conn, _row(conn, vehicle))
    assert broker.says(*SPOT, "Startville", "Another Lane") == []  # tracker, place, street, last trip, notice and history, own values
    assert not broker.alive("/place/") and not broker.alive("/street/") and not broker.alive("/position/")
    assert broker.retained[f"carassistant/{vehicle}/speed_kmh/state"] == "30"  # the values of the car stay
    assert broker.retained[f"carassistant/{vehicle}/own_plug__boost/state"] == "1.2"
    assert broker.retained[f"carassistant/{vehicle}/last_notification/state"] == "Trip finished: 12 km"
    assert '"date": "2026-11-20"' in broker.retained[f"carassistant/{vehicle}/last_trip_km/attributes"]


def test_a_notice_from_before_the_wording_without_places_is_withheld(conn, vehicle):
    db.set_setting(
        conn, f"mqtt.notice.{vehicle}", '{"n": 1, "time": "t", "text": "Trip finished: Sampletown", "lines": ["x"], "history": []}'
    )
    broker = Broker()
    pub = _publisher(broker)
    pub.publish_vehicle(conn, _row(conn, vehicle))
    assert broker.says("Sampletown")
    _set(conn, position="0")
    pub.resend()
    pub.publish_vehicle(conn, _row(conn, vehicle))
    assert broker.says("Sampletown") == [] and broker.retained[f"carassistant/{vehicle}/last_notification/attributes"] == "{}"


def test_the_message_of_a_finished_trip_knows_its_wording_without_the_place(conn, vehicle):
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_place, end_place, category, source, distance_km) "
        "VALUES(?, ?, '08:00', '08:30', 'Startville', 'Sampletown', 'private', 'track', 12)",
        (vehicle, datetime.now(UTC).date().isoformat()),
    )
    lines, _keys, _pages = notify._lines_for(conn, _row(conn, vehicle), {"trip_end"}, datetime.now(UTC), "ha", i18n.translator("en"))
    assert "Sampletown" in lines[0] and "Sampletown" not in lines[0].nowhere and lines[0].nowhere.startswith("Trip finished")


@pytest.mark.parametrize("how", ["group", "car", "sensors"])
def test_nothing_retained_is_left_behind(conn, vehicle, how):
    _set(conn, stats="1")
    _drive(conn, vehicle)
    broker = Broker()
    _publisher(broker).publish_vehicle(conn, _row(conn, vehicle))
    assert broker.alive("/state") and broker.alive("/attributes")
    pub = _publisher(broker)  # (after a restart: nothing is remembered of what the broker holds)
    if how == "group":
        _set(conn, live="0", position="0", stats="0")
        pub.publish_vehicle(conn, _row(conn, vehicle))
        for key in ("speed_kmh", "doors_front_left", "own_plug__boost", "last_trip_km"):
            assert not broker.alive(f"/{key}/"), key
        assert not broker.alive("/position/")
    elif how == "car":
        conn.execute("UPDATE vehicles SET archived = 1 WHERE id = ?", (vehicle,))
        pub.publish_all(conn)
        assert broker.alive() == {}
    else:
        pub.remove_all(conn)
        assert broker.alive() == {"carassistant/status": "offline"}
