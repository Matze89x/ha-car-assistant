"""How values of channels are taken in, kept and handed on: the units of the Home Assistant bridge, every digit of a stored number, the names of the
connection map, what Home Assistant (MQTT) is told about an old speed and a deleted car, and the words of ``ignition`` / ``locked`` in a resend."""

from datetime import UTC, datetime, timedelta

from tests.test_api_writes import _ago, car  # noqa: F401  (the fixture)
from tests.test_habridge import one, state
from tests.test_mqtt_where import Broker

from carassistant import (
    cardata,
    config,
    connectors,
    db,
    habridge,
    habridge_jinja,
    habridge_rows,
    i18n,
    linkmap_zoom,
    mqtt_ha,
    status,
    worker,
)
from carassistant import habridge_slots as cat

# ------------------------------------------------------------------ the units of the Home Assistant bridge


def test_the_electric_consumption_is_written_as_kwh_and_an_older_unit_option_stays_valid(env):
    slot = cat.BY_KEY["consumption_kwh_100km"]
    reading = one("consumption_kwh_100km", state("sensor.use", "18.5", "kWh/100km"))
    assert reading.ok and reading.value == 18.5 and not reading.converted
    assert habridge.describe(slot, reading, i18n.translator("en"))["text"].endswith(" kWh/100km")
    assert one("consumption_kwh_100km", state("sensor.use", "185", "Wh/km")).value == 18.5
    for unit in ("l/100km", "kWh/100km", "Wh/km", "km/l", "mpg", "mi/kWh"):
        assert habridge.parse_options({"x.unit": unit}, "x.", slot) == ({"unit": unit}, "")
    assert one("consumption_kwh_100km", state("sensor.use", "18.5"), unit="l/100km").value == 18.5


def test_natural_gas_in_kg_is_an_amount_in_the_tank_and_nothing_else(env):
    amount, since = cat.BY_KEY["fuel_amount"], cat.BY_KEY["dpf_regen_l_since"]
    assert one("fuel_amount", state("sensor.gas", "14.2", "kg")).value == 14.2
    assert one("dpf_regen_l_since", state("sensor.gas", "14.2", "kg")).problem == "unit"  # (litres of diesel)
    assert habridge.parse_options({"x.unit": "kg"}, "x.", amount) == ({"unit": "kg"}, "")
    assert habridge.parse_options({"x.unit": "kg"}, "x.", since)[1] == "hab.err_unit"
    assert "kg" in habridge_rows.options_of(amount)["units"] and "kg" not in habridge_rows.options_of(since)["units"]
    assert habridge_jinja._number(amount, state("sensor.gas", "14.2"), {"unit": "kg"}, "value") == "value | float"


# ------------------------------------------------------------------ every digit of a number


def test_a_counter_keeps_every_digit_it_was_sent_with(conn, vehicle):
    for sent in (12345.678, 1234567.8):
        connectors.ingest(conn, vehicle, {"charge_total_kwh": sent}, "test")
        stored = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'charge_total_kwh'", (vehicle,)).fetchone()[0]
        assert stored == str(sent)
    rows = cardata.rows({"charge_total_kwh": ("1234567.8", None)}, i18n.translator("en"), chosen="all")
    assert next(r["value"] for r in rows if r["id"] == "charge_total_kwh") == "1234567.8 kWh"


def test_the_connection_map_names_the_pairs_differently_in_every_language(monkeypatch):
    pairs = (
        ("service_due_days", "service_due_km"),
        ("oil_change_due_days", "oil_change_due_km"),
        ("dpf_regen_km_since", "dpf_regen_h_since"),
    )
    seen = set()
    for lang in ("en", "de", "pl", "fr"):
        monkeypatch.setattr(config, "language", lambda lang=lang: lang)  # (the label follows the language of the app)
        t = i18n.translator(lang)
        for one_field, other in pairs:
            assert linkmap_zoom.field_label(one_field, t) != linkmap_zoom.field_label(other, t), (lang, one_field)
        seen.add(linkmap_zoom.field_label("service_due_days", t))
    assert len(seen) == 4  # (each language was really asked)


# ------------------------------------------------------------------ an old speed is no current one


def _car(conn, vehicle):
    return conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()


def _age(conn, vehicle, seconds: int) -> None:
    stamp = (datetime.now(UTC) - timedelta(seconds=seconds)).isoformat(timespec="seconds")
    conn.execute("UPDATE live SET updated = ? WHERE vehicle_id = ? AND key = 'speed_kmh'", (stamp, vehicle))


def test_home_assistant_is_not_told_an_old_speed_as_the_current_one(conn, vehicle):
    connectors.ingest(conn, vehicle, {"position": {"lat": 48.5, "lon": 9.25}, "speed_kmh": 50}, "test")
    row = _car(conn, vehicle)
    assert mqtt_ha.compute_values(conn, row)["speed_kmh"] == "50"
    assert mqtt_ha.position_attributes(conn, row)["speed"] == 50
    _age(conn, vehicle, status.LIVE_SECONDS + 60)
    values = mqtt_ha.compute_values(conn, row)
    assert values["speed_kmh"] == "None"
    assert "speed_kmh" in {s.key for s in mqtt_ha.wanted_sensors(row, values)}  # (the entity stays)
    assert "speed" not in mqtt_ha.position_attributes(conn, row)
    connectors.ingest(conn, vehicle, {"speed_kmh": 0}, "test")
    _age(conn, vehicle, 3600)
    assert mqtt_ha.compute_values(conn, row)["speed_kmh"] == "0"  # (a parked car stands until it says otherwise)
    assert mqtt_ha.position_attributes(conn, row)["speed"] == 0


def test_the_worker_publishes_again_as_soon_as_a_speed_has_grown_old(conn, vehicle, monkeypatch):
    connectors.ingest(conn, vehicle, {"speed_kmh": 50}, "test")
    pub = mqtt_ha.Publisher()
    pub._client, row = Broker(), _car(conn, vehicle)
    pub._connected.set()
    pub.publish_all(conn)
    assert pub._client.retained[mqtt_ha.state_topic(vehicle, "speed_kmh")] == "50" and not pub.speed_due()
    pub._speed_ends = datetime.now(UTC) - timedelta(seconds=1)
    assert pub.speed_due()
    _age(conn, row["id"], status.LIVE_SECONDS + 60)
    pub.publish_all(conn)
    assert pub._client.retained[mqtt_ha.state_topic(vehicle, "speed_kmh")] == "None" and not pub.speed_due()
    conn.commit()
    published: list = []
    monkeypatch.setattr(worker.publisher, "publish_all", lambda c: published.append(1))
    monkeypatch.setattr(worker.publisher, "speed_due", lambda: True)
    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: True)
    worker.events.dirty.clear()
    now = 1000.0
    worker.run_once({"publish": now, "notify": now, "maintain": now, "cleanup": now}, now)
    assert published == [1]


# ------------------------------------------------------------------ a car deleted while the broker is away


def test_a_car_deleted_while_the_broker_is_away_leaves_it_after_the_reconnect(client):
    from carassistant import web

    with db.tx() as conn:
        first, second = (conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES(?, 'petrol')", (n,)).lastrowid for n in "AB")
        connectors.ingest(conn, first, {"position": {"lat": 48.5, "lon": 9.25}}, "test")
    broker, pub = Broker(), mqtt_ha.publisher
    saved, pub._client = pub._client, broker
    try:
        pub._connected.set()
        pub._sent.clear()
        with db.tx() as conn:
            pub.publish_all(conn)
        assert broker.alive(f"carassistant_{first}/") and broker.alive(f"carassistant/{first}/position")
        pub._connected.clear()  # the broker goes away, then the car is deleted
        web.remove_vehicle(first)
        assert mqtt_ha.gone_vehicles() == [first] and broker.alive(f"carassistant/{first}/position")
        pub._connected.set()
        pub._sent.clear()
        with db.tx() as conn:
            pub.publish_all(conn)
        assert not broker.alive(f"carassistant_{first}/") and not broker.alive(f"carassistant/{first}/")
        assert broker.alive(f"carassistant_{second}/") and mqtt_ha.gone_vehicles() == []
    finally:
        pub._client = saved
        pub._connected.clear()


def test_a_number_that_a_new_car_has_is_left_alone_and_nothing_is_noted_without_the_sensors(conn, vehicle, monkeypatch):
    pub = mqtt_ha.Publisher()
    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: False)
    pub.vehicle_deleted(77)
    assert mqtt_ha.gone_vehicles() == []
    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: True)
    pub.vehicle_deleted(vehicle)  # (noted, and then the number is in use)
    assert mqtt_ha.gone_vehicles() == [vehicle]
    pub._client = Broker()
    pub._connected.set()
    removed: list = []
    monkeypatch.setattr(pub, "remove_vehicle", removed.append)
    pub.publish_all(conn)
    assert removed == [] and mqtt_ha.gone_vehicles() == []


# ------------------------------------------------------------------ the words of ignition and locked in a resend


def _flags(vid) -> dict:
    with db.tx() as conn:
        rows = conn.execute("SELECT key, value FROM live WHERE vehicle_id = ? AND key IN ('ignition', 'locked')", (vid,))
        return {r["key"]: r["value"] for r in rows}


def test_a_resend_may_say_ignition_and_locked_in_words(car):  # noqa: F811
    client, vid, _pk, h = car
    url = f"/api/v1/vehicles/{vid}/batch"
    at = _ago(minutes=20)
    history = [[at, "ignition", " On "], [at, "locked", "unlocked"], [_ago(minutes=10), "ignition", "off"]]
    answer = client.post(url, headers=h, json={"history": history}).json()
    assert answer["history"]["entries"] == 3 and not answer["history"]["rejected"]
    assert _flags(vid) == {"ignition": "off", "locked": "unlocked"}
    answer = client.post(url, headers=h, json={"history": [[_ago(minutes=5), "locked", "maybe"]]}).json()
    assert answer["history"]["rejected"] == 1
    # (the plain POST is as strict as before)
    assert client.post(f"/api/v1/vehicles/{vid}/data", headers=h, json={"ignition": "on"}).status_code == 422
