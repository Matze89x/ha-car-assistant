"""The released app and the Developer add-on next to it share ONE MQTT broker, and each has its OWN cars, numbered 1, 2, ... They used to publish under the same
topics, the same IDs and the same availability topic, so whenever one of them held a sensor for stale, a car for archived or its sensors for switched off
(an empty retained message), the other one's entities vanished from Home Assistant - and a restart of one told Home Assistant that the other was offline.
Now the Developer add-on (``CARASSISTANT_INSTANCE=dev`` in its Dockerfile) has names of its own; the released app keeps exactly the names it always had."""

from pathlib import Path

from carassistant import mqtt_ha, summary


class Broker:
    """What a broker keeps: the last RETAINED message of every topic (an empty one takes the topic away)."""

    def __init__(self):
        self.retained: dict[str, str] = {}

    def alive(self) -> dict[str, str]:
        return {topic: payload for topic, payload in self.retained.items() if payload}


class Client:
    def __init__(self, broker: Broker):
        self.broker = broker

    def publish(self, topic, payload=None, retain=False):
        if retain:
            self.broker.retained[topic] = payload

        class _R:
            def wait_for_publish(self, *_a):
                return True

        return _R()


def _app(broker: Broker):
    pub = mqtt_ha.Publisher()
    pub._client = Client(broker)
    pub._connected.set()
    return pub


def _released(monkeypatch):
    monkeypatch.delenv("CARASSISTANT_INSTANCE", raising=False)


def _developer(monkeypatch):
    monkeypatch.setenv("CARASSISTANT_INSTANCE", "dev")


def test_the_released_app_keeps_the_names_it_always_had(conn, vehicle, monkeypatch):
    _released(monkeypatch)
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    sensor = next(s for s in mqtt_ha.SENSORS if s.key == "odometer")
    assert mqtt_ha.discovery_topic(vehicle, sensor) == f"homeassistant/sensor/carassistant_{vehicle}/odometer/config"
    assert mqtt_ha.state_topic(vehicle, "odometer") == f"carassistant/{vehicle}/odometer/state"
    assert mqtt_ha.availability_topic() == "carassistant/status"
    payload = mqtt_ha.discovery_payload(row, sensor)
    assert payload["unique_id"] == f"carassistant_{vehicle}_odometer" and payload["availability_topic"] == "carassistant/status"
    assert payload["device"]["identifiers"] == [f"carassistant_{vehicle}"] and payload["device"]["name"] == row["name"]
    assert payload["origin"]["name"] == "Car Assistant"


def test_the_developer_addon_has_names_of_its_own(conn, vehicle, monkeypatch):
    _developer(monkeypatch)
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    sensor = next(s for s in mqtt_ha.SENSORS if s.key == "odometer")
    assert mqtt_ha.discovery_topic(vehicle, sensor) == f"homeassistant/sensor/carassistant_dev_{vehicle}/odometer/config"
    assert mqtt_ha.state_topic(vehicle, "odometer") == f"carassistant_dev/{vehicle}/odometer/state"
    assert mqtt_ha.tracker_topic(vehicle) == f"homeassistant/device_tracker/carassistant_dev_{vehicle}/position/config"
    assert mqtt_ha.availability_topic() == "carassistant_dev/status"
    payload = mqtt_ha.discovery_payload(row, sensor)
    assert payload["unique_id"] == f"carassistant_dev_{vehicle}_odometer" and payload["availability_topic"] == "carassistant_dev/status"
    assert payload["device"]["identifiers"] == [f"carassistant_dev_{vehicle}"]
    assert payload["device"]["name"] == f"{row['name']} (Developer)"  # the two devices of one car can be told apart in Home Assistant
    assert payload["origin"]["name"] == "Car Assistant Developer"
    assert mqtt_ha.tracker_payload(row)["unique_id"] == f"carassistant_dev_{vehicle}_position_tracker"


def test_the_developer_addon_never_touches_the_entities_of_the_released_app(conn, vehicle, monkeypatch):
    summary.add_odometer(conn, vehicle, 12345)
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    broker = Broker()
    released, developer = _app(broker), _app(broker)

    _released(monkeypatch)
    released.publish_vehicle(conn, row)
    released._client.publish(mqtt_ha.availability_topic(), "online", retain=True)  # (what it says when it connects)
    mine = broker.alive()
    assert any(t.startswith("homeassistant/sensor/carassistant_") for t in mine) and mine["carassistant/status"] == "online"

    _developer(monkeypatch)  # the Developer add-on has a car with the SAME number - and does everything that takes entities away
    developer.publish_vehicle(conn, row)
    developer.remove_vehicle(vehicle)  # a car archived over there, or a stale sensor
    developer.rebuild([vehicle], wait=0.05)
    developer.remove_all(conn)  # its sensors switched off (this also tells its own availability topic: offline)
    developer._client.publish(mqtt_ha.availability_topic(), "offline", retain=True)  # (its will, when it restarts)

    assert {t: broker.retained.get(t) for t in mine} == mine  # every topic of the released app is as it was, the availability too
    assert broker.retained["carassistant_dev/status"] == "offline"  # while the Developer add-on's own went offline


def test_the_two_apps_use_no_topic_in_common(conn, vehicle, monkeypatch):
    summary.add_odometer(conn, vehicle, 12345)
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    broker = Broker()
    _released(monkeypatch)
    _app(broker).publish_vehicle(conn, row)
    released_topics = set(broker.retained)
    broker.retained.clear()
    _developer(monkeypatch)
    _app(broker).publish_vehicle(conn, row)
    assert released_topics and broker.retained and not released_topics & set(broker.retained)


def test_the_developer_dockerfile_marks_the_developer_addon():
    import release

    dockerfile = (Path(__file__).resolve().parents[1] / release.DEV_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "ENV CARASSISTANT_INSTANCE=dev" in dockerfile
    released = (Path(__file__).resolve().parents[1] / "carassistant" / "Dockerfile").read_text(encoding="utf-8")
    assert "CARASSISTANT_INSTANCE" not in released  # the released app keeps its names
