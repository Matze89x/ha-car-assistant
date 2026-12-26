"""The name of the spot and the speed come and go with the position: their entities in Home Assistant stay."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from carassistant import mqtt_ha


class FakeClient:
    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def publish(self, topic, payload=None, retain=False):
        self.sent.append((topic, payload))


def _publisher():
    pub = mqtt_ha.Publisher()
    pub._client = FakeClient()
    pub._connected.set()
    return pub


def _set(conn, vehicle, key, value):
    conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = ?", (vehicle, key))
    if value is not None:
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vehicle, key, value, stamp))


def _publish(pub, conn, vehicle):
    pub._client.sent.clear()
    pub.publish_vehicle(conn, conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone())
    return dict(pub._client.sent)


def _topics(vehicle, key):
    sensor = mqtt_ha.BY_KEY[key]
    return mqtt_ha.discovery_topic(vehicle, sensor), mqtt_ha.state_topic(vehicle, key)


def test_a_car_that_moves_keeps_its_place_and_street(conn, vehicle, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(mqtt_ha.time, "monotonic", lambda: now[0])
    pub = _publisher()
    for key, value in (("position", "48.100000,11.500000"), ("place", "Example town"), ("street", "Example street 1"), ("speed_kmh", "30")):
        _set(conn, vehicle, key, value)
    _publish(pub, conn, vehicle)
    for key in ("position", "place", "street", "speed_kmh"):  # moved on: no name and no speed for the new spot yet
        _set(conn, vehicle, key, "48.200000,11.600000" if key == "position" else None)
    sent = _publish(pub, conn, vehicle)
    for key in ("place", "street", "speed_kmh"):
        discovery, _state = _topics(vehicle, key)
        assert discovery not in sent  # the entity is not taken away
    assert _topics(vehicle, "place")[1] not in sent and _topics(vehicle, "street")[1] not in sent  # it keeps the last name
    ends = pub._speed_ends  # the worker comes back when the name's time is up, without another word from the car
    assert ends is not None and ends <= datetime.now(UTC) + timedelta(seconds=mqtt_ha.NAME_GRACE_SECONDS)
    assert sent[_topics(vehicle, "speed_kmh")[1]] == "None"  # an old speed is not the car's speed
    now[0] += mqtt_ha.NAME_GRACE_SECONDS + 1
    sent = _publish(pub, conn, vehicle)
    assert sent[_topics(vehicle, "place")[1]] == "None" and _topics(vehicle, "place")[0] not in sent  # no name came: unknown
    _set(conn, vehicle, "place", "Other town")
    assert _publish(pub, conn, vehicle)[_topics(vehicle, "place")[1]] == "Other town"


def test_without_a_position_or_with_the_position_off_the_entity_goes(conn, vehicle, monkeypatch):
    pub = _publisher()
    _set(conn, vehicle, "position", "48.100000,11.500000")
    _set(conn, vehicle, "place", "Example town")
    _publish(pub, conn, vehicle)
    monkeypatch.setattr(mqtt_ha.config, "ha_groups_off", lambda: {"position"})
    assert _publish(pub, conn, vehicle)[_topics(vehicle, "place")[0]] == ""
    monkeypatch.undo()
    _set(conn, vehicle, "position", None)
    _set(conn, vehicle, "place", None)
    pub._sent.clear()
    assert _publish(pub, conn, vehicle)[_topics(vehicle, "place")[0]] == ""
