"""What Home Assistant shows of a new car: a short list, everything else is announced switched off. A car from before keeps what it had."""

from __future__ import annotations

import io
import json
import zipfile

from carassistant import config, connectors, db, mqtt_ha, vehiclebackup


def _row(conn, vid):
    return conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()


def _on(row, sensor):
    return "enabled_by_default" not in mqtt_ha.discovery_payload(row, sensor)


def _trip(conn, vid, day="2026-11-20", start="Start street 1, Town", end="Goal street 2, City"):
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_place, end_place, distance_km) VALUES(?,?,?,?,?,?,?)",
        (vid, day, "08:00", "08:30", start, end, 23.4),
    )


def test_ten_sensors_and_six_diagnostics_are_switched_on(conn, vehicle):
    row = _row(conn, vehicle)
    plug = {"battery_pct", "charging", "plugged", "electric_range_km", "last_notification"}
    on = {s.key: mqtt_ha.discovery_payload(row, s).get("entity_category") for s in mqtt_ha.SENSORS if _on(row, s) and s.key not in plug}
    sensors = sorted(k for k, category in on.items() if category is None)
    assert sensors == sorted(
        ["last_trip", "odometer", "fuel_level", "range_km", "locked", "doors", "windows", "ignition", "alarm_state"]
    )  # and the tracker (Position) as the tenth
    assert sorted(k for k, category in on.items() if category == "diagnostic") == sorted(
        ["attention", "warnings", "service_due_days", "inspection_days", "battery_12v_v", "battery_12v_pct"]
    )
    assert "enabled_by_default" not in mqtt_ha.tracker_payload(row)
    assert {s.key for s in mqtt_ha.SENSORS} >= mqtt_ha.SHOWN  # no name in the list that no sensor has


def test_own_channels_of_a_plugin_come_switched_off(conn, vehicle):
    own = {"slot": "own_example__pressure", "name": "Example: Pressure", "value": "1", "unit": "bar"}
    assert mqtt_ha.own_payload(_row(conn, vehicle), own)["enabled_by_default"] is False


def test_the_last_trip_says_from_where_to_where(conn, vehicle):
    _trip(conn, vehicle, "2026-11-19", "Old", "Older")
    _trip(conn, vehicle)
    row = _row(conn, vehicle)
    values = mqtt_ha.compute_values(conn, row)
    assert values["last_trip"] == "Start street 1, Town → Goal street 2, City"
    assert "last_trip" in {s.key for s in mqtt_ha.wanted_sensors(row, values)}  # also with the statistics off, as a new app has them
    attrs = mqtt_ha.sensor_attributes(conn, row, "last_trip")
    assert attrs["from"] == "Start street 1, Town" and attrs["to"] == "Goal street 2, City" and attrs["distance_km"] == 23.4


def test_the_last_trip_names_no_place_with_the_position_off(conn, vehicle, monkeypatch):
    _trip(conn, vehicle)
    monkeypatch.setattr(config, "ha_groups_off", lambda: {"position"})
    row = _row(conn, vehicle)
    assert mqtt_ha.compute_values(conn, row)["last_trip"] == "2026-11-20"
    attrs = mqtt_ha.sensor_attributes(conn, row, "last_trip")
    assert "from" not in attrs and "to" not in attrs


def test_without_a_trip_there_is_no_entity(conn, vehicle):
    row = _row(conn, vehicle)
    connectors.ingest(conn, vehicle, {"ignition": True}, "test")
    keys = {s.key for s in mqtt_ha.wanted_sensors(row, mqtt_ha.compute_values(conn, row))}
    assert "last_trip" not in keys and "ignition" in keys
    assert db.get_setting(conn, "int.mqtt.groups_off") is None


def _without_the_flag(data: bytes) -> bytes:
    """A backup as an older version wrote it: the car row has no ``ha_full``."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w") as zout:
        for item in zin.infolist():
            raw = zin.read(item.filename)
            if item.filename == "vehicle.json":
                doc = json.loads(raw)
                doc["vehicle"].pop("ha_full")
                raw = json.dumps(doc).encode()
            zout.writestr(item, raw)
    return out.getvalue()


def test_a_car_from_before_the_short_list_shows_what_it_always_did(conn, vehicle):
    conn.execute("UPDATE vehicles SET ha_full = 1 WHERE id = ?", (vehicle,))
    row = _row(conn, vehicle)
    off = {s.key for s in mqtt_ha.SENSORS if not _on(row, s)}
    assert off == {s.key for s in mqtt_ha.SENSORS if not s.enabled}
    assert "outside_temp_c" not in off and "speed_kmh" in off
    assert "entity_category" not in mqtt_ha.discovery_payload(row, mqtt_ha.BY_KEY["attention"])
    own = {"slot": "own_example__pressure", "name": "Example: Pressure", "value": "1", "unit": "bar"}
    assert "enabled_by_default" not in mqtt_ha.own_payload(row, own)


def test_the_update_marks_every_car_that_is_there(env):
    script = (db.SCHEMA_DIR / "migrations_116.sql").read_text(encoding="utf-8")
    assert db.MIGRATIONS[115] == script
    with db.tx() as conn:
        conn.execute("ALTER TABLE vehicles DROP COLUMN ha_full")  # as the database was before
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Old Car', 'petrol')").lastrowid
        for statement in "".join(x for x in script.splitlines(True) if not x.startswith("--")).split(";"):
            if statement.strip():
                conn.execute(statement)
        new = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('New Car', 'petrol')").lastrowid
        assert _row(conn, vid)["ha_full"] == 1 and _row(conn, new)["ha_full"] == 0


def test_a_backup_keeps_which_list_the_car_has(conn, vehicle):
    for flag in (0, 1):
        conn.execute("UPDATE vehicles SET ha_full = ? WHERE id = ?", (flag, vehicle))
        data = vehiclebackup.export(conn, vehicle)
        assert _row(conn, vehiclebackup.restore(conn, data))["ha_full"] == flag
    old = _without_the_flag(vehiclebackup.export(conn, vehicle))
    assert _row(conn, vehiclebackup.restore(conn, old))["ha_full"] == 1  # it showed everything when the file was written


def test_a_drive_without_named_places_shows_its_date(conn, vehicle):
    _trip(conn, vehicle, start="48.12345, 11.56789", end="48.54321, 11.98765")
    assert mqtt_ha.compute_values(conn, _row(conn, vehicle))["last_trip"] == "2026-11-20"


def test_the_check_counts_only_what_is_switched_on(conn, vehicle):
    row = _row(conn, vehicle)
    assert mqtt_ha.switched_on(row, mqtt_ha.BY_KEY["odometer"]) and not mqtt_ha.switched_on(row, mqtt_ha.BY_KEY["outside_temp_c"])
    conn.execute("UPDATE vehicles SET ha_full = 1 WHERE id = ?", (vehicle,))
    assert mqtt_ha.switched_on(_row(conn, vehicle), mqtt_ha.BY_KEY["outside_temp_c"])
