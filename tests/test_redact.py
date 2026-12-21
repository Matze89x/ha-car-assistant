"""No vehicle identification number in logs and histories (redact.py); the car's own pages keep it."""

import json

from tests.test_web import create_vehicle

from carassistant import addons, cleanup, connectors, db, linkmap, redact

NUMBER = "EXAMPLEVN00123456"  # a made-up number of the right shape


def test_what_is_and_is_not_a_vin():
    for text in (f"vin {NUMBER} read", f'{{"vin":"{NUMBER}"}}', NUMBER.lower(), f"car_{NUMBER}_x"):
        assert redact.MARK in redact.vin(text) and NUMBER.lower() not in redact.vin(text).lower(), text
    for text in ("20261221103000123", "12345678901234567", "a" * 17, f"X{NUMBER}", "3f2b9c1e-7a4d-4a1b-9c1e-2f0a1b2c3d4e", "short"):
        assert redact.vin(text) == text, text
    assert redact.vin(5) == 5 and redact.vin(None) is None
    hexed = " ".join(f"{b:02X}" for b in b"ABC12345")
    assert redact.vin(f"62 F1 90 {hexed} 00", "abc12345") == f"62 F1 90 {redact.MARK} 00"
    assert redact.vin("chassis abc12345.", "ABC12345") == f"chassis {redact.MARK}."


def test_no_log_history_or_data_point_keeps_it(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = 'ABC12345' WHERE id = ?", (vid,))
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        manifest = addons.parse_package(json.dumps({"id": "teller", "kind": "plugin", "name": "Teller", "version": "1"}).encode())
        pk = addons.add(conn, vid, manifest, source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    head = {"Authorization": f"Bearer {token}"}
    client.post(f"/v/{vid}/plugins/{pk}/debug", data={"on": "1"})
    said = f"read {NUMBER} and ABC12345"
    got = client.post(f"/api/v1/vehicles/{vid}/logs", json={"lines": [{"message": said}]}, headers=head)
    assert got.status_code == 200, got.text
    got = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"teller.note": said}}, headers=head)
    assert got.status_code == 200, got.text
    with db.tx() as conn:
        connectors.app_log(conn, vid, "teller", "info", "app", said)
        for table in ("vehicle_logs", "vehicle_traffic", "plugin_state", "signal_state", "signal_history"):
            rows = str([tuple(r) for r in conn.execute(f"SELECT * FROM {table}")])
            assert NUMBER not in rows and "ABC12345" not in rows, table
        assert redact.MARK in str([tuple(r) for r in conn.execute("SELECT message FROM vehicle_logs")])
        assert conn.execute("SELECT value FROM vehicle_signals WHERE name = 'teller.note'").fetchone()[0] == said  # the DATA keeps it
    assert linkmap._raw({"vin": NUMBER}) == f'{{"vin":"{redact.MARK}"}}'


def test_older_lines_are_cleaned_once(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_logs(vehicle_id, addon_id, ts, level, source, message, added) VALUES(?, 'x', '2026-01-01', 'info', 'app', ?, '2026-01-01')",
            (vid, f"vin={NUMBER}"),
        )
        db.set_setting(conn, cleanup.VIN_DONE, None)
        db.set_setting(conn, cleanup.AUTO, "0")  # (the weekly run is off: the old lines are cleaned all the same)
    cleanup.tick()
    with db.tx() as conn:
        assert conn.execute("SELECT message FROM vehicle_logs WHERE addon_id = 'x'").fetchone()[0] == f"vin={redact.MARK}"
