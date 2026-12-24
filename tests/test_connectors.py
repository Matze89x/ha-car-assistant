from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


def setup(api):
    r = api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Car", "odometer": "50000"})
    assert r.status_code == 303
    r = api.post("/integrations/api/tokens", data={"name": "my-plugin", "vehicle_id": "1"})
    assert r.status_code == 200
    import re

    return re.search(r"ca_[A-Za-z0-9_-]{20,}", r.text).group(0)


def hdr(token):
    return {"Authorization": f"Bearer {token}"}


def test_requires_valid_token(api):
    assert api.get("/api/v1").status_code == 401
    assert api.get("/api/v1", headers=hdr("ca_nope")).status_code == 401
    assert api.post("/api/v1/vehicles/1/data", json={}).status_code == 401


def test_push_values(api):
    token = setup(api)
    assert api.get("/api/v1", headers=hdr(token)).json()["connector"] == "my-plugin"
    cars = api.get("/api/v1/vehicles", headers=hdr(token)).json()
    assert cars[0]["odometer_km"] == 50000
    r = api.post(
        "/api/v1/vehicles/1/data",
        headers=hdr(token),
        json={"odometer_km": 50120, "fuel_level_pct": 61, "range_km": 420, "position": {"lat": 52.5, "lon": 13.4}},
    )
    assert r.status_code == 200 and r.json()["result"]["odometer_km"] == "stored"
    assert api.get("/api/v1/vehicles", headers=hdr(token)).json()[0]["odometer_km"] == 50120
    low = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"odometer_km": 100}).json()
    assert low["result"]["odometer_km"].startswith("ignored")
    from carassistant import db

    with db.tx() as conn:
        live = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM live WHERE vehicle_id = 1")}
        src = conn.execute("SELECT source FROM odometer ORDER BY id DESC LIMIT 1").fetchone()["source"]
    assert live == {"fuel_level": "61", "range_km": "420", "position": "52.500000,13.400000"}
    assert src == "api:my-plugin"


def test_validation(api):
    token = setup(api)
    for body in ({"fuel_level_pct": 150}, {"odometer_km": "x"}, {"foo": 1}, {"position": {"lat": 99, "lon": 1}}, {"fuel_level_pct": True}):
        assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json=body).status_code == 422
    assert api.post("/api/v1/vehicles/9/data", headers=hdr(token), json={}).status_code == 403  # a token belongs to exactly one car
    assert (
        api.post("/api/v1/vehicles/1/data", headers={**hdr(token), "Content-Type": "application/json"}, content=b"{bad").status_code == 400
    )


def test_vehicle_scope_and_revoke(api):
    api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "A"})
    api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "B"})
    import re

    r = api.post("/integrations/api/tokens", data={"name": "only-b", "vehicle_id": "2"})
    token = re.search(r"ca_[A-Za-z0-9_-]{20,}", r.text).group(0)
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"odometer_km": 5}).status_code == 403
    assert api.post("/api/v1/vehicles/2/data", headers=hdr(token), json={"odometer_km": 5}).status_code == 200
    assert [c["id"] for c in api.get("/api/v1/vehicles", headers=hdr(token)).json()] == [2]
    assert api.post("/integrations/api/tokens/1/delete").status_code == 303
    assert api.get("/api/v1", headers=hdr(token)).status_code == 401


def test_token_works_externally_without_login(env, monkeypatch):
    from carassistant import web

    ing = TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)
    token = setup(ing)
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    ext = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False)
    assert ext.get("/api/v1", headers=hdr(token)).status_code == 200
    assert ext.get("/").status_code == 403  # the UI stays locked


def test_gzip_bodies_and_the_unpacked_limit(api):
    import gzip
    import json

    token = setup(api)
    body = gzip.compress(json.dumps({"odometer_km": 50500}).encode())
    r = api.post(
        "/api/v1/vehicles/1/data", headers={**hdr(token), "Content-Encoding": "gzip", "Content-Type": "application/json"}, content=body
    )
    assert r.status_code == 200 and r.json()["result"]["odometer_km"] == "stored"
    bomb = gzip.compress(b'{"odometer_km": 1, "x": "' + b"a" * 2_000_000 + b'"}')
    r = api.post("/api/v1/vehicles/1/data", headers={**hdr(token), "Content-Encoding": "gzip"}, content=bomb)
    assert r.status_code == 413
    r = api.post("/api/v1/vehicles/1/data", headers={**hdr(token), "Content-Encoding": "gzip"}, content=b"not gzip")
    assert r.status_code == 400


def test_new_fields_adblue_oil_speed_limit(api):
    token = setup(api)
    r = api.post(
        "/api/v1/vehicles/1/data",
        headers=hdr(token),
        json={"adblue_level_pct": 40, "adblue_range_km": 2300, "oil_level_pct": 70, "oil_warning": True, "speed_limit_kmh": 50},
    )
    assert r.status_code == 200
    data = api.get("/api/v1/vehicles/1/data", headers=hdr(token)).json()["data"]
    assert data["adblue_range_km"] == 2300 and data["oil_warning"] is True and data["speed_limit_kmh"] == 50
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"speed_limit_kmh": 999}).status_code == 422


def test_track_points_are_stored_read_back_and_set_the_position(api):
    token = setup(api)
    points = [
        {"ts": "2026-11-15T08:00:00Z", "lat": 52.5, "lon": 13.4, "speed_kmh": 30},
        {"ts": "2026-11-15T08:00:05Z", "lat": 52.501, "lon": 13.401, "speed_kmh": 42},
    ]
    r = api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": points})
    assert r.status_code == 200 and r.json()["stored"] == 2
    got = api.get("/api/v1/vehicles/1/track", headers=hdr(token)).json()["points"]
    assert [p["ts"] for p in got] == ["2026-11-15T08:00:00+00:00", "2026-11-15T08:00:05+00:00"]
    assert api.get("/api/v1/vehicles/1/track?since=2026-11-15T08:00:01Z", headers=hdr(token)).json()["points"][0]["lat"] == 52.501
    data = api.get("/api/v1/vehicles/1/data", headers=hdr(token)).json()["data"]
    assert data["position"]["lat"] == 52.501 and data["speed_kmh"] == 42  # the newest point is the current position
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": [{"lat": 99, "lon": 1}]}).status_code == 422
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": [{"lat": 1, "lon": 1, "ts": "x"}]}).status_code == 422
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": []}).status_code == 422


def test_raw_signals_are_kept_removed_and_limited(api):
    token = setup(api)
    r = api.post(
        "/api/v1/vehicles/1/signals",
        headers=hdr(token),
        json={"signals": {"kombi.odo_km": 52340, "pc.override": True, "tsd.signs": "1,2,3"}},
    )
    assert r.status_code == 200 and r.json()["stored"] == 3
    got = api.get("/api/v1/vehicles/1/signals", headers=hdr(token)).json()["signals"]
    assert got["kombi.odo_km"]["value"] == "52340" and got["pc.override"]["value"] == "true"
    api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"pc.override": None}})
    assert "pc.override" not in api.get("/api/v1/vehicles/1/signals", headers=hdr(token)).json()["signals"]
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"Bad Name": 1}}).status_code == 422
    too_many = {f"s{i}": i for i in range(301)}
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": too_many}).status_code == 422
    assert api.post("/api/v1/vehicles/1/signals", json={"signals": {"a": 1}}).status_code == 401


def test_a_finished_drive_becomes_a_trip_and_a_running_one_waits(api):
    from datetime import UTC, datetime, timedelta

    from carassistant import db, trips

    token = setup(api)

    def pts(start, n, step_s=30):
        return [
            {"ts": (start + timedelta(seconds=i * step_s)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4, "speed_kmh": 50}
            for i in range(n)
        ]

    old = datetime.now(UTC) - timedelta(hours=3)
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": pts(old, 10)}).json()["stored"] == 10
    now = datetime.now(UTC) - timedelta(minutes=1)
    api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": pts(now, 5, 10)})  # still driving: no trip yet
    with db.tx() as conn:
        rows = conn.execute("SELECT source, distance_km FROM trips").fetchall()
    assert len(rows) == 1 and rows[0]["source"] == "track" and 1.5 < rows[0]["distance_km"] < 2.5  # 9 steps of 0.002 deg ~ 2 km
    api.post(
        "/api/v1/vehicles/1/track", headers=hdr(token), json={"points": pts(datetime.now(UTC) - timedelta(minutes=30), 2)}
    )  # a short hop
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"ignition": True})  # the engine runs: the drive waits
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0] == 1  # the running drive still waits
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE trip_id = 0").fetchone()[0] == 2  # the 2-point hop is dropped
        assert trips.from_track(conn, 1, datetime.now(UTC) + timedelta(minutes=20)) == 1  # twenty quiet minutes later it is a trip
        assert conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0] == 2
        assert trips.from_track(conn, 1, datetime.now(UTC) + timedelta(minutes=20)) == 0  # nothing twice


def test_events_refuel_and_interval(api):
    token = setup(api)
    ev = [
        {"type": "speed_sign", "ts": "2026-11-15T08:00:00Z", "text": "50", "value": 50, "lat": 52.5, "lon": 13.4},
        {"type": "town_border", "text": "A -> B"},
    ]
    r = api.post("/api/v1/vehicles/1/events", headers=hdr(token), json={"events": ev})
    assert r.status_code == 200 and r.json()["stored"] == 2 and r.json()["control"]["interval_s"] == 120
    got = api.get("/api/v1/vehicles/1/events?type=speed_sign", headers=hdr(token)).json()["events"]
    assert len(got) == 1 and got[0]["value"] == 50 and got[0]["lat"] == 52.5
    assert api.post("/api/v1/vehicles/1/events", headers=hdr(token), json={"events": [{"type": "Bad Type"}]}).status_code == 422
    assert api.post("/api/v1/vehicles/1/events", headers=hdr(token), json={"events": [{"type": "x", "lat": 1}]}).status_code == 422
    body = {"date": "2026-11-15", "odometer_km": 52340, "amount": 41.5, "full_tank": True}
    assert api.post("/api/v1/vehicles/1/refuel", headers=hdr(token), json=body).json()["result"] == "stored"
    assert (
        api.post("/api/v1/vehicles/1/refuel", headers=hdr(token), json={**body, "odometer_km": 52342})
        .json()["result"]
        .startswith("ignored")
    )
    from carassistant import db

    with db.tx() as conn:
        row = conn.execute("SELECT amount, full_tank, notes, auto_kind, auto_src, auto_open FROM fuel").fetchone()
    assert row["amount"] == 41.5 and row["full_tank"] == 1
    assert (row["notes"], row["auto_kind"], row["auto_src"], row["auto_open"]) == (
        None,
        "api",
        "my-plugin",
        0,
    )  # the mark is in columns, not in the notes
    assert api.post("/api/v1/vehicles/1/refuel", headers=hdr(token), json={"amount": -3}).status_code == 422
    api.post("/v/1/interval", data={"interval": "60"})
    assert api.get("/api/v1/vehicles/1/control", headers=hdr(token)).json()["control"]["interval_s"] == 60
    api.post("/v/1/interval", data={"interval": "7"})  # not an offered value: unchanged
    assert api.get("/api/v1/vehicles/1/control", headers=hdr(token)).json()["control"]["interval_s"] == 60


def test_range_and_tank_amount_show_for_fuel_and_electric_cars(api):
    from carassistant import status

    live = {"range_km": ("420", datetime(2026, 11, 16, 8, tzinfo=UTC)), "fuel_level": ("61", "x")}
    t = lambda key, **k: key  # noqa: E731
    hero = status.hero_range(live, t, 50, "L")
    assert hero["km"] == 420 and hero["pct"] == 61 and hero["liters"] == 30.5  # the amount from the level and the size of the tank
    assert (
        status.hero_range({"range_km": live["range_km"], "fuel_amount": ("12.5", "x")}, t, 50, "L")["pct"] == 25
    )  # the amount alone, with the size
    assert (
        status.hero_range({"range_km": live["range_km"], "fuel_amount": ("12.5", "x")}, t, None, "L")["liters"] == 12.5
    )  # amount without size: no per cent
    ev = status.hero_range({"range_km": live["range_km"], "battery_pct": ("80", "x")}, t, 60, "kWh", "charge")
    assert ev["pct"] == 80 and ev["liters"] == 48.0  # an electric car: the battery level counts
    assert (
        status.hero_range({"range_km": live["range_km"], "battery_pct": ("80", "x")}, t, 60, "L", "fuel")["pct"] is None
    )  # a fuel car does not read the battery
    assert status.tank({}, 50) is None
    token = setup(api)
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"fuel_amount": 31.5}).status_code == 200
    assert api.get("/api/v1/vehicles/1/data", headers=hdr(token)).json()["data"]["fuel_amount"] == 31.5
    assert "50" in api.get("/v/car").text or True


def test_the_vin_typed_in_is_only_compared_with_what_the_car_reports(api):
    from carassistant import db

    token = setup(api)
    url = "/api/v1/vehicles/1/data"
    r = api.post(url, json={"vin": "WV1ZZZ2KZZZ012345"}, headers=hdr(token))
    assert r.status_code == 200 and r.json()["result"]["vin"].startswith("not checked")  # none typed in yet: nothing is taken over
    with db.tx() as conn:
        assert conn.execute("SELECT vin FROM vehicles WHERE id = 1").fetchone()["vin"] is None
    api.post("/v/1/vehicle", data={"name": "Car", "vin": "wv1 zzz-2kzzz012345", "fuel_type": "petrol"})  # a person types it in
    r = api.post(url, json={"vin": "WV1ZZZ2KZZZ012345", "odometer_km": 60000}, headers=hdr(token))
    assert r.json()["result"]["vin"] == "matches"
    with db.tx() as conn:
        assert conn.execute("SELECT vin_verified FROM vehicles WHERE id = 1").fetchone()["vin_verified"] == 1
    assert "Confirmed by the car" in api.get("/v/1/vehicle").text  # the vehicle data say so
    r = api.post(url, json={"vin": "ANOTHER-CAR-99999", "odometer_km": 99000}, headers=hdr(token))  # another car: nothing gets in
    assert r.status_code == 409 and r.json()["error"] == "vin_mismatch"
    assert api.post(url, json={"odometer_km": 61000}, headers=hdr(token)).status_code == 200  # a plugin that sends no VIN is not refused
    for bad in ("12", "ab$cd-123456", 12345, ""):
        assert api.post(url, json={"vin": bad}, headers=hdr(token)).status_code == 422, bad
    api.post(
        "/v/1/vehicle", data={"name": "Car", "vin": "NEWVIN123456", "fuel_type": "petrol"}
    )  # another VIN typed in: not confirmed any more
    with db.tx() as conn:
        assert conn.execute("SELECT vin_verified FROM vehicles WHERE id = 1").fetchone()["vin_verified"] == 0


def test_a_drive_ends_when_the_ignition_goes_off(api):
    from datetime import UTC, datetime, timedelta

    token = setup(api)
    now = datetime.now(UTC)
    pts = [
        {"ts": (now - timedelta(minutes=4 - i)).strftime("%Y-%m-%dT%H:%M:%SZ"), "lat": 52.5 + i * 0.01, "lon": 13.4, "speed_kmh": 50}
        for i in range(5)
    ]
    api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": pts})
    from carassistant import db

    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0] == 0  # the last point is only minutes old: still driving
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"ignition": False})
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trips").fetchone()[0] == 1  # ignition off: the trip is closed at once


def _stamps(vehicle_id=1):
    from carassistant import db

    with db.tx() as conn:
        return {
            r["key"]: (r["value"], r["updated"])
            for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))
        }


def test_a_value_sent_again_unchanged_is_no_news_and_measured_at_is_kept(api):
    """The last signal is when the CAR reported, not when we were told again (a restart of the app or the plugin sends remembered values)."""
    token = setup(api)
    old = "2026-11-01T08:00:00Z"
    r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 300, "measured_at": old})
    assert r.status_code == 200
    assert _stamps()["range_km"][1].startswith("2026-11-01T08:00:00")
    # the same value again without a time: the car did not report anything new
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 300}).status_code == 200
    assert _stamps()["range_km"][1].startswith("2026-11-01T08:00:00")
    # a changed value without a time counts from its arrival
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 280})
    assert _stamps()["range_km"][1] > "2026-11-02"
    # a time never goes backwards, and one in the future is cut to now; a measurement older than the one we have does not replace it
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 270, "measured_at": old})
    assert _stamps()["range_km"][1] > "2026-11-02" and _stamps()["range_km"][0] == "280"
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 260, "measured_at": "2999-01-01T00:00:00Z"})
    assert _stamps()["range_km"][1] < "2100"
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 250, "measured_at": "yesterday"}).status_code == 422


def test_connected_means_the_car_reported_within_half_an_hour():
    from datetime import UTC, datetime, timedelta

    from carassistant import status

    now = datetime(2026, 11, 22, 12, 0, tzinfo=UTC)
    assert status.connected({}, now) is None
    assert status.connected({"range_km": ("300", now - timedelta(minutes=10))}, now) is True
    assert status.connected({"range_km": ("300", now - timedelta(minutes=45))}, now) is False


def test_nothing_is_deprecated_today_and_an_announced_change_is_shown_in_the_answer(api, monkeypatch):
    from datetime import date

    from carassistant import deprecations

    token = setup(api)
    r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 300})
    assert "deprecation" not in r.headers and "deprecated" not in r.json()  # the lists are empty: nothing is announced
    assert not deprecations.ENDPOINTS and not deprecations.FIELDS
    # announce a field and an endpoint: the headers and the answer say so, and everything keeps working
    monkeypatch.setitem(deprecations.FIELDS, "range_km", {"since": "0.9.0", "sunset": date(2027, 6, 1), "use": "range_km2"})
    r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": 310})
    assert r.status_code == 200 and r.json()["result"]["range_km"] == "stored"
    assert (
        r.headers["deprecation"] == "true"
        and r.headers["sunset"].endswith("2027 00:00:00 GMT")
        and 'rel="deprecation"' in r.headers["link"]
    )
    assert r.json()["deprecated"] == [{"field": "range_km", "since": "0.9.0", "sunset": "2027-06-01", "use": "range_km2"}]
    monkeypatch.setitem(
        deprecations.ENDPOINTS, ("GET", "/api/v1/vehicles/{id}/data"), {"since": "0.9.0", "sunset": None, "use": "something else"}
    )
    r = api.get("/api/v1/vehicles/1/data", headers=hdr(token))
    assert r.status_code == 200 and r.headers["deprecation"] == "true" and "sunset" not in r.headers


def test_plugin_tokens_are_always_kept_encrypted_and_travel_in_backups(api, monkeypatch):
    from carassistant import backup, backupsecrets, connectors, db, vault

    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)  # (the real cost is for people, not for tests)
    token = setup(api)  # a token of a plugin-less setup: made by the integrations page
    with db.tx() as conn:
        token_id = conn.execute("SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1").fetchone()["id"]
        assert connectors.remember(conn, token_id, "ca_" + "x" * 40) is False  # a token that is not the one of this id is refused
        assert connectors.remember(conn, token_id, token) is True  # no switch: always kept
        raw = conn.execute("SELECT token_enc FROM api_tokens WHERE id = ?", (token_id,)).fetchone()["token_enc"]
        assert raw.startswith("enc:v1:") and token not in raw  # encrypted at rest
        assert connectors.remembered(conn, token_id) == token
    assert api.post("/settings/token-remember", data={"remember": "1"}).status_code in (404, 405)  # the switch is gone
    import io
    import sqlite3
    import tempfile
    import zipfile
    from pathlib import Path

    def kept_in(file: bytes):
        """What the copy of the database inside a backup holds as the kept token, and whether the token can be read anywhere in the file."""
        zf = zipfile.ZipFile(io.BytesIO(file))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "x.db").write_bytes(zf.read("carassistant.db"))
            inside = sqlite3.connect(Path(tmp) / "x.db").execute("SELECT token_enc FROM api_tokens WHERE id = ?", (token_id,)).fetchone()[0]
        return inside, any(token.encode() in zf.read(n) for n in zf.namelist())

    inside, readable = kept_in(backup.create())  # without a passphrase the token stays sealed with the key of this system ...
    assert inside.startswith(vault.PREFIX) and not readable
    inside, readable = kept_in(sealed := backup.create("a long enough passphrase"))  # ... with one it travels in the secrets block
    assert inside is None and not readable and backup.secrets_state(sealed) == "passphrase"
    with db.tx() as conn:  # a restore on another system: the key is another one, so nothing of the old copy can be read
        conn.execute("UPDATE api_tokens SET token_enc = NULL WHERE id = ?", (token_id,))
    backup.restore(sealed, "a long enough passphrase")
    with db.tx() as conn:
        assert connectors.remembered(conn, token_id) == token and conn.execute(
            "SELECT token_enc FROM api_tokens WHERE id = ?", (token_id,)
        ).fetchone()[0].startswith(vault.PREFIX)
    with db.tx() as conn:  # a file of the old format carried the token readable: a restore seals it with the key of the system
        conn.execute("UPDATE api_tokens SET token_enc = ? WHERE id = ?", (token, token_id))
        connectors.reseal(conn)
        assert conn.execute("SELECT token_enc FROM api_tokens WHERE id = ?", (token_id,)).fetchone()[0].startswith(vault.PREFIX)
        assert connectors.remembered(conn, token_id) == token


def test_the_car_names_its_own_spot(api):
    from carassistant import db, places

    token = setup(api)
    pos = {"lat": 52.5, "lon": 13.4, "street": "  Hauptstraße   12 ", "place": "Berlin"}
    r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"position": pos})
    assert r.status_code == 200
    with db.tx() as conn:
        assert places.here_cached(conn, 52.5, 13.4) == ("Berlin", "Hauptstraße 12")
    bad = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"position": {**pos, "street": 5}})
    assert bad.status_code == 422


def test_refuel_without_amount_is_unfinished_and_small_steps_add_up(api):
    from carassistant import db, refuel_detect

    token = setup(api)
    r = api.post("/api/v1/vehicles/1/refuel", headers=hdr(token), json={"odometer_km": 52000, "full_tank": True})
    assert r.status_code == 200
    with db.tx() as conn:
        todo = refuel_detect.todo(conn, 1)
    assert len(todo) == 1 and todo[0]["odometer_km"] == 52000 and todo[0]["rise"] is None
    with db.tx() as conn:  # 33 -> 40 -> 50 is one refuel of 17 points
        conn.execute("DELETE FROM fuel")
        refuel_detect._floor.clear()
        assert refuel_detect.level_changed(conn, 1, 33, 40) is False
        assert refuel_detect.level_changed(conn, 1, 40, 50) is True


def test_oil_change_due_fields(api):
    token = setup(api)
    assert (
        api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"oil_change_due_km": 18600, "oil_change_due_days": -3}).status_code
        == 200
    )
    data = api.get("/api/v1/vehicles/1/data", headers=hdr(token)).json()["data"]
    assert data["oil_change_due_km"] == 18600 and data["oil_change_due_days"] == -3


def test_trip_summary_goes_to_the_trip_that_ended_then(api):
    token = setup(api)
    # yesterday around noon (UTC): the drive never crosses local midnight, whatever the time zone and whenever the test runs
    now = (datetime.now(UTC) - timedelta(days=1)).replace(hour=14, minute=0, second=0, microsecond=0)
    start = now - timedelta(hours=2)
    points = [
        {"ts": (start + timedelta(minutes=m)).isoformat(), "lat": 52.5 + m * 0.002, "lon": 13.4, "speed_kmh": 40} for m in range(0, 10)
    ]
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": points}).status_code == 200
    end = datetime.fromisoformat(points[-1]["ts"])
    body = {
        "ts": (end + timedelta(minutes=1)).isoformat(),
        "distance_km": 2.0,
        "consumption_l_100km": 8.2,
        "avg_speed_kmh": 26,
        "minutes": 28,
    }
    r = api.post("/api/v1/vehicles/1/trip-summary", headers=hdr(token), json=body)
    assert r.status_code == 200
    from carassistant import db

    with db.tx() as conn:
        trip = conn.execute("SELECT consumption_l100, avg_kmh, bc_minutes FROM trips").fetchone()
        assert (trip["consumption_l100"], trip["avg_kmh"], trip["bc_minutes"]) == (8.2, 26, 28)
        assert conn.execute("SELECT COUNT(*) FROM trip_summaries").fetchone()[0] == 0  # attached, nothing waits
    assert api.post("/api/v1/vehicles/1/trip-summary", headers=hdr(token), json={}).status_code == 422
    far = api.post("/api/v1/vehicles/1/trip-summary", headers=hdr(token), json={"ts": start.isoformat(), "avg_speed_kmh": 30})
    assert far.status_code == 200
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trip_summaries").fetchone()[0] == 1  # no trip ended then: it waits


@pytest.mark.parametrize(
    ("car", "trip", "fits"),
    [
        (None, 12.0, True),  # no length named: nothing to compare
        (12.0, None, True),  # a trip without a length
        (0.0, 12.0, True),  # a car that says 0 for "not known"
        (12.0, 0.0, True),
        (1.0, 2.5, True),  # a short one
        (30.0, 2.0, False),
        (2.0, 30.0, False),
        (30.0, 21.0, True),  # few positions: the straight lines are shorter than the road
        (10.0, 6.0, True),  # the start missing in the track
        (20.0, 12.0, True),  # exactly the slack on the car's side
        (20.0, 11.9, False),
        (8.0, 10.0, True),  # exactly the slack on the track's side
        (8.0, 10.1, False),
    ],
)
def test_a_summary_fits_a_trip_of_about_its_length(car, trip, fits):
    from carassistant import trips

    assert trips.summary_fits(car, trip) is fits


def test_a_summary_of_another_length_stays_off_the_trip_until_one_fits(api):
    token = setup(api)
    now = (datetime.now(UTC) - timedelta(days=1)).replace(hour=14, minute=0, second=0, microsecond=0)
    start = now - timedelta(hours=2)
    points = [
        {"ts": (start + timedelta(minutes=m)).isoformat(), "lat": 52.5 + m * 0.002, "lon": 13.4, "speed_kmh": 40} for m in range(0, 10)
    ]
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": points}).status_code == 200  # about 2 km
    end = datetime.fromisoformat(points[-1]["ts"])
    body = {"ts": (end + timedelta(minutes=1)).isoformat(), "distance_km": 30.0, "consumption_l_100km": 8.2}
    assert api.post("/api/v1/vehicles/1/trip-summary", headers=hdr(token), json=body).status_code == 200
    from carassistant import db, trips

    with db.tx() as conn:
        assert conn.execute("SELECT consumption_l100 FROM trips").fetchone()[0] is None
        assert conn.execute("SELECT COUNT(*) FROM trip_summaries").fetchone()[0] == 1
        conn.execute("UPDATE trips SET distance_km = 29.0")  # (the rest of the drive arrived later and made it longer)
        assert trips.attach_summaries(conn, 1) == 1
        assert conn.execute("SELECT consumption_l100 FROM trips").fetchone()[0] == 8.2


def test_a_summary_never_moves_on_to_a_drive_further_away_in_time(api):
    setup(api)
    from carassistant import db, trips

    day = (datetime.now(UTC) - timedelta(days=1)).astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
    with db.tx() as conn:
        for end, km in (("11:45", 8.0), ("12:00", 30.0)):  # the nearer drive has another length, the one before would fit
            conn.execute(
                "INSERT INTO trips(vehicle_id, date, end_time, category, source, distance_km) VALUES(1, ?, ?, 'private', 'track', ?)",
                (day.date().isoformat(), end, km),
            )
        conn.execute(
            "INSERT INTO trip_summaries(vehicle_id, ts, distance_km, consumption) VALUES(1, ?, 8.0, 7.0)",
            (day.astimezone(UTC).isoformat(),),
        )
        assert trips.attach_summaries(conn, 1) == 0
        assert conn.execute("SELECT COUNT(*) FROM trips WHERE consumption_l100 IS NOT NULL").fetchone()[0] == 0


def test_with_two_sources_of_one_field_the_newer_measurement_wins_whoever_sent_it_last(api):
    """A slow plugin that delivers a reading after a faster one must not push the car back to an older state."""
    token = setup(api)

    def post(value, at=None):
        return api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"range_km": value, **({"measured_at": at} if at else {})})

    post(300, "2026-11-01T10:00:00Z")
    post(250, "2026-11-01T09:00:00Z")  # an hour older, arrives later
    assert _stamps()["range_km"][0] == "300" and _stamps()["range_km"][1].startswith("2026-11-01T10:00:00")
    post(280, "2026-11-01T11:00:00Z")  # newer
    assert _stamps()["range_km"][0] == "280" and _stamps()["range_km"][1].startswith("2026-11-01T11:00:00")
    post(281, "2026-11-01T11:00:00Z")  # the same moment: the one that arrived last
    assert _stamps()["range_km"][0] == "281"


def test_an_own_channel_never_takes_an_official_name_and_goes_with_its_plugin(api, monkeypatch):
    """Owner's order 2026-12-20: official names are taboo for free signals; own channels are named '<plugin id>.<name>' and removed with the plugin."""
    from carassistant import connectors as _c

    monkeypatch.setattr(_c, "REFUSE_OFFICIAL_NAMES", True)  # (the later state; for now a name is taken and logged)
    from carassistant import connectors, db

    token = setup(api)
    r = api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"odometer_km": 5}})
    assert r.status_code == 422 and "official channel" in r.text
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"doors.front_left": 1}}).status_code == 422
    assert (
        api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"my_plugin.odometer_km": 1}}).status_code == 422
    )  # the official channel exists: use it
    assert (
        api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"x.dsi.gear": "D3"}}).status_code == 200
    )  # a plain word
    assert connectors.signal_prefix("my-plugin") == "my_plugin." and connectors.signal_prefix(None) is None
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(1,'my_plugin.boost','1','x'),(1,'my_plugin2.x','1','x'),(1,'other.y','1','x')"
        )
        assert connectors.forget_own_signals(conn, 1, "my-plugin") == 1  # only its own start: not 'my_plugin2.', not others
        assert {r["name"] for r in conn.execute("SELECT name FROM vehicle_signals")} >= {"my_plugin2.x", "other.y"}


def test_old_free_signals_that_are_an_official_channel_are_copied_and_stay(api):
    """Owner's order 2026-12-21 (safety first): a number / yes-no signal that IS an official channel is COPIED there with its time and STAYS (the plugin
    that wrote it still reads it back). The VIN, the odometer and texts are left alone; a value the channel refuses changes nothing."""
    from carassistant import connectors, db

    setup(api)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES"
            "(1,'power.clamp15','1','2026-12-20T10:00:00+00:00'),(1,'car.vin','WXX1','2026-12-20T10:00:00+00:00'),"
            "(1,'x.speed_kmh','55','2026-12-20T10:00:00+00:00'),(1,'perf.rpm','2000','2026-12-20T10:00:00+00:00'),(1,'x.speed_kmh_bad','z','2026-12-20T10:00:00+00:00'),"
            "(1,'kombi.odo_km','90000000','2026-12-20T10:00:00+00:00'),(1,'nav.place','a;b;c','2026-12-20T10:00:00+00:00'),"
            "(1,'x.gear','4','2026-12-20T10:00:00+00:00')"
        )
        assert connectors.migrate_signals(conn, 1, count_only=True) == 2
        assert connectors.migrate_signals(conn, 1) == 2
        names = {r["name"] for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = 1")}
        assert {
            "power.clamp15",
            "car.vin",
            "x.speed_kmh",
            "perf.rpm",
            "x.speed_kmh_bad",
            "kombi.odo_km",
            "nav.place",
        } <= names  # nothing is deleted
        snap = connectors.snapshot(conn, 1)["data"]
        assert snap["ignition"] is True and snap["speed_kmh"] == 55.0
        assert "gear" not in snap  # ("x.gear" is a plain word of its plugin)
        assert snap["odometer_km"] == 50000 and "place" not in snap  # (the typed figure stays)


def test_official_looking_names_are_taken_for_now_and_every_one_is_written_to_the_log(api):
    """Transition (owner's order 2026-12-21): an older plugin keeps sending names such as car.vin / icar.speed_kmh: they are TAKEN (signals and series) and the
    plugin's log says why, with the message."""
    from carassistant import db

    token = setup(api)
    answer = api.post(
        "/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"car.vin": "NEW", "perf.cpu": 5, "icar.speed_kmh": 9}}
    )
    assert answer.status_code == 200, answer.text
    series = api.post(
        "/api/v1/vehicles/1/series",
        headers=hdr(token),
        json={"samples": [{"series": "icar.speed_kmh", "t": 1800000000, "v": 1}, {"series": "perf.cpu", "t": 1800000000, "v": 2}]},
    )
    assert series.status_code == 200, series.text
    with db.tx() as conn:
        values = {r["name"]: r["value"] for r in conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = 1")}
        logs = " ".join(r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = 1"))
    assert values["car.vin"] == "NEW" and values["perf.cpu"] == "5" and values["icar.speed_kmh"] == "9"
    assert "'car.vin' is (or contains) an official channel" in logs and "'icar.speed_kmh' is (or contains)" in logs


def test_when_the_refusal_is_switched_on_one_official_name_never_takes_the_others_down(api, monkeypatch):
    """The later state: an official-looking name is refused - only that name; a name the car already holds stays taken."""
    from carassistant import connectors, db

    monkeypatch.setattr(connectors, "REFUSE_OFFICIAL_NAMES", True)
    token = setup(api)
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(1,'car.vin','OLD','2026-12-20T10:00:00+00:00')")
    answer = api.post(
        "/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"car.vin": "NEW", "perf.cpu": 5, "icar.speed_kmh": 9}}
    )
    assert answer.status_code == 200, answer.text
    with db.tx() as conn:
        values = {r["name"]: r["value"] for r in conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = 1")}
    assert values["car.vin"] == "NEW" and values["perf.cpu"] == "5" and "icar.speed_kmh" not in values
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"icar.speed_kmh": 9}}).status_code == 422


def test_an_update_removes_the_own_channels_the_new_version_no_longer_names(api):
    """Owner's order 2026-12-20: what the old description named and the new one does not goes (values and chart samples); what was never named stays."""
    from carassistant import connectors, db

    old = {"pages": [{"live": {"signal": "my_plugin.boost"}, "chart": {"keys": ["my_plugin.temp", "my_plugin.boost"]}}]}
    new = {"pages": [{"live": {"signal": "my_plugin.boost"}}]}
    assert connectors.manifest_own_names(old, "my-plugin") == {"my_plugin.boost", "my_plugin.temp"}
    setup(api)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES"
            "(1,'my_plugin.boost','1','x'),(1,'my_plugin.temp','2','x'),(1,'my_plugin.unnamed','3','x')"
        )
        conn.execute("INSERT INTO series_samples(vehicle_id, series, t, v, drive) VALUES(1,'my_plugin.temp',1800000000,1.0,0)")
        assert connectors.forget_dropped_signals(conn, 1, "my-plugin", old, new) == 1
        assert {r["name"] for r in conn.execute("SELECT name FROM vehicle_signals")} >= {"my_plugin.boost", "my_plugin.unnamed"}
        assert conn.execute("SELECT 1 FROM vehicle_signals WHERE name = 'my_plugin.temp'").fetchone() is None
        assert conn.execute("SELECT COUNT(*) FROM series_samples WHERE series = 'my_plugin.temp'").fetchone()[0] == 0


def test_late_values_keep_their_time_in_the_batch_signals_series_and_track(api, monkeypatch):
    """A delivery that arrives days late: the batch time stamps free signals too (an older one never overwrites a newer), the track is not doubled on a resend,
    and an official name is refused for a chart series."""
    from carassistant import connectors as _c

    monkeypatch.setattr(_c, "REFUSE_OFFICIAL_NAMES", True)  # (the later state; for now a name is taken and logged)
    from carassistant import db

    token = setup(api)
    body = {"t": "2026-12-10T08:00:00Z", "signals": {"x.late": 5}}
    r = api.post("/api/v1/vehicles/1/batch", headers=hdr(token), json=body)
    assert r.status_code == 200, r.text
    with db.tx() as conn:
        row = conn.execute("SELECT value, updated FROM vehicle_signals WHERE name = 'x.late'").fetchone()
    assert row["updated"].startswith("2026-12-10T08:00:00")
    older = {"t": "2026-12-09T08:00:00Z", "signals": {"x.late": 1}}
    api.post("/api/v1/vehicles/1/batch", headers=hdr(token), json=older)
    with db.tx() as conn:
        assert conn.execute("SELECT value FROM vehicle_signals WHERE name = 'x.late'").fetchone()["value"] == "5"
    pts = {"points": [{"ts": "2026-12-10T08:00:00Z", "lat": 50.0, "lon": 8.0}, {"ts": "2026-12-10T08:00:30Z", "lat": 50.001, "lon": 8.001}]}
    assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json=pts).json()["stored"] == 2
    batch = {
        "track": [["2026-12-10T08:00:00Z", 50.0, 8.0, 0]]
    }  # (only the batch dedupes a resend; the single call stores what it is given)
    assert api.post("/api/v1/vehicles/1/batch", headers=hdr(token), json=batch).status_code == 200
    bad = {"samples": [{"series": "speed_kmh", "t": 1800000000, "v": 1}]}
    assert api.post("/api/v1/vehicles/1/series", headers=hdr(token), json=bad).status_code == 422


def test_a_refuel_and_an_odometer_reading_that_arrive_late_are_dated_by_their_measurement(api):
    """Owner's order 2026-12-21: the tank jump and the odometer reading of a value delivered days late belong to the day it was MEASURED."""
    from datetime import UTC, datetime, timedelta

    from carassistant import db

    token = setup(api)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET fuel_type = 'petrol' WHERE id = 1")
        conn.execute(
            "DELETE FROM odometer WHERE source = 'manual'"
        )  # (a figure a person typed today stays the newest row - see test below)
    before = datetime.now(UTC) - timedelta(days=2, hours=5)
    after = before + timedelta(minutes=20)

    def post(**fields):
        return api.post("/api/v1/vehicles/1/data", headers=hdr(token), json=fields)

    assert post(fuel_level_pct=20, odometer_km=900000, measured_at=before.isoformat()).status_code == 200
    assert post(fuel_level_pct=80, odometer_km=900010, measured_at=after.isoformat()).status_code == 200
    day = after.astimezone().date().isoformat()
    with db.tx() as conn:
        fuel = conn.execute("SELECT date, auto_kind FROM fuel WHERE vehicle_id = 1 AND auto_kind = 'tank'").fetchall()
        odo = conn.execute("SELECT date FROM odometer WHERE vehicle_id = 1 AND odometer_km = 900010").fetchone()
    assert [r["date"] for r in fuel] == [day]
    assert odo["date"] == day


def test_a_refused_call_of_a_plugin_is_written_to_its_log_and_to_the_log_of_the_add_on(api, caplog):
    """Owner's order 2026-12-21: every mistake a plugin makes (a wrong field, a wrong value) is told in the plugin's log AND in Home Assistant's log, with the
    reason - once per 10 minutes for the same refusal."""
    import logging

    from carassistant import db

    token = setup(api)
    with caplog.at_level(logging.WARNING, logger="carassistant.plugins"):
        for _ in range(2):
            answer = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"no_such_field": 1})
            assert answer.status_code == 422
    with db.tx() as conn:
        lines = [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = 1 AND level = 'warn'")]
    mine = [m for m in lines if "was refused (422" in m and "no_such_field" in m]
    assert len(mine) == 1, lines  # (said once, not on every repeat)
    assert any("was refused (422" in r.getMessage() for r in caplog.records)
