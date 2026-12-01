"""The four entities of the removed Home Assistant card of the Car tab (ha_legacy.py): with the plugin installed they become its bindings, otherwise a note
tells the person once what to enter in the plugin; the old columns are empty afterwards."""

import json

from tests.test_web import create_vehicle

from carassistant import addons, db, ha_legacy, habridge

OLD = {
    "bind_odometer": "sensor.car_odo",
    "bind_fuel_level": "sensor.car_fuel",
    "bind_range": "sensor.car_range",
    "bind_tracker": "device_tracker.car",
}


def _old_entities(conn, vid):
    sets = ", ".join(f"{col} = ?" for col in OLD)
    conn.execute(f"UPDATE vehicles SET {sets} WHERE id = ?", (*OLD.values(), vid))


def _empty(conn, vid):
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    return not any(row[col] for col in OLD)


def _install_plugin(conn, vid):
    manifest = {
        "id": "home-assistant",
        "kind": "plugin",
        "name": "Home Assistant",
        "version": "1",
        "settings": [],
        "bridge": {"type": "home_assistant"},
    }
    source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
    pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
    conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    return pk


def test_without_the_plugin_the_entities_wait_in_a_note_until_it_is_read(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _old_entities(conn, vid)
        ha_legacy.migrate(conn)
        assert _empty(conn, vid)
        notes = ha_legacy.pending(conn, vid)
    assert [entity for _label, entity in notes] == list(OLD.values())  # in the order of the old card
    page = client.get(f"/settings/car?car={vid}").text
    assert 'id="ha-moved"' in page and "sensor.car_odo" in page and "/legacy-ha/ack" in page
    assert client.post(f"/v/{vid}/legacy-ha/ack").status_code == 303
    with db.tx() as conn:
        assert ha_legacy.pending(conn, vid) == []
    assert 'id="ha-moved"' not in client.get(f"/settings/car?car={vid}").text


def test_with_the_plugin_the_entities_become_its_bindings(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        pk = _install_plugin(conn, vid)
        habridge_row = ("odometer_km", "sensor.already_there")
        conn.execute("INSERT INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?,?,?,'{}')", (pk, *habridge_row))
        _old_entities(conn, vid)
        ha_legacy.migrate(conn)
        bound = {slot: b["entity"] for slot, b in habridge.bindings(conn, pk).items()}
        assert _empty(conn, vid) and ha_legacy.pending(conn, vid) == []  # nothing to tell: it is all in the plugin
        held = {r["field"] for r in conn.execute("SELECT field FROM field_claims WHERE addon_pk = ?", (pk,))}
    assert bound == {
        "odometer_km": "sensor.already_there",  # a binding the plugin had stays
        "fuel_level_pct": "sensor.car_fuel",
        "range_km": "sensor.car_range",
        "position": "device_tracker.car",
    }
    assert {"fuel_level_pct", "range_km", "position"} <= held


def test_a_car_without_old_entities_is_left_alone(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        ha_legacy.migrate(conn)
        assert ha_legacy.pending(conn, vid) == []
