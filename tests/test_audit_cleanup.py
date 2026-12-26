"""Small leftovers of the system check: what a removed thing leaves behind."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle

from carassistant import cardata, db, i18n, mqtt_ha, pluginsvc


def test_an_old_speed_is_not_shown_and_a_standstill_is(env):
    t = i18n.translator("en")
    old, now = datetime.now(UTC) - timedelta(days=40), datetime.now(UTC)
    assert cardata._Sheet({"speed_kmh": ("50", old)}, t, "petrol").speed_now() is None
    assert cardata._Sheet({"speed_kmh": ("50", now)}, t, "petrol").speed_now() == 50
    assert cardata._Sheet({"speed_kmh": ("0", old)}, t, "petrol").speed_now() == 0


def test_a_factory_reset_takes_the_cars_out_of_home_assistant(client, monkeypatch):
    create_vehicle(client, name="Gone Car")
    with db.tx() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM vehicles")]
    removed = []
    monkeypatch.setattr(mqtt_ha.publisher, "vehicle_deleted", removed.append)
    r = client.post("/settings/reset", data={"confirm": "RESET"}, headers={"Origin": "http://testserver"})
    assert r.status_code == 303 and removed == ids


def test_the_developer_add_on_has_a_client_id_of_its_own(env, monkeypatch):
    released = mqtt_ha.Publisher._client_id()
    monkeypatch.setenv("CARASSISTANT_INSTANCE", "dev")
    assert mqtt_ha.Publisher._client_id() == f"{released}-dev"


def test_a_service_of_an_archived_car_is_not_wanted(client, monkeypatch):
    create_vehicle(client, name="Put Away")
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, status, created_at) "
            "VALUES(?, 'example', 'plugin', '{\"service\": {}}', 'configured', '2026-01-01')",
            (vid,),
        )
    seen = []
    monkeypatch.setattr(pluginsvc.addons, "get", lambda conn, v, pk: seen.append(pk))
    pluginsvc.progress()
    assert seen  # listed while the car is in use
    seen.clear()
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET archived = 1")
    pluginsvc.progress()
    assert not seen
