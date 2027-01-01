"""The data diet of the Plugin API: silent no-op settings writes, traffic per route, minimal answers, ``batch``, ETag / 304."""

import gzip
import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import upload
from tests.test_connectors import hdr, setup
from tests.test_web import create_vehicle

from carassistant import addons, db, traffic


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


@pytest.fixture(autouse=True)
def _nothing_counted_before():
    traffic.forget_pending()
    from carassistant import web as _web  # noqa: F401  (the routes load first: connectors_web alone is a circular import)
    from carassistant import connectors_web  # isort: skip

    connectors_web._setting_calls.clear()  # (the rate limit of the settings writes is global memory, too)
    yield
    traffic.forget_pending()


MANIFEST = {
    "id": "diet-plugin",
    "kind": "plugin",
    "name": "Diet",
    "settings": [
        {
            "key": "mode",
            "label": "Mode",
            "type": "select",
            "options": [{"value": "eco", "label": "Eco"}, {"value": "fast", "label": "Fast"}],
            "service_writable": True,
        },
        {"key": "status", "label": "Status", "type": "value"},
        {"key": "owner_only", "label": "Owner only", "type": "text"},
    ],
}


@pytest.fixture()
def plugin(client):
    """A plugin of car 1 with writable settings; returns (client, headers)."""
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(MANIFEST).encode())
    with db.tx() as conn:
        token = addons.new_token(conn, vid, addons.list_for(conn, vid)[0])
    return client, vid, {"Authorization": f"Bearer {token}"}


def _logs(vid):
    with db.tx() as conn:
        return [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ?", (vid,))]


# ------------------------------------------------------------------ R1: a write that changes nothing is silent


def test_the_same_settings_written_again_leave_no_log_line_no_refresh_and_no_write(plugin, monkeypatch):
    client, vid, h = plugin
    url = f"/api/v1/vehicles/{vid}/plugin-settings"
    first = client.put(url, headers=h, json={"values": {"mode": "fast", "status": "Running"}})
    assert first.json() == {"ok": True, "changed": ["mode", "status"]}
    assert sum("settings changed by the plugin" in m for m in _logs(vid)) == 1
    from carassistant import events

    seen = []
    monkeypatch.setattr(events, "changed", lambda: seen.append(1))
    with db.tx() as conn:
        before = conn.execute("SELECT settings FROM vehicle_addons").fetchone()["settings"]
        conn.execute("UPDATE vehicle_addons SET settings = settings || ' '")  # (a write would put the text back as it was)
    again = client.put(url, headers=h, json={"values": {"mode": "fast", "status": "Running"}})
    assert again.status_code == 200 and again.json() == {
        "ok": True,
        "changed": ["mode", "status"],
        "unchanged": True,
    }  # (the old answer, one key more)
    assert sum("settings changed by the plugin" in m for m in _logs(vid)) == 1 and seen == []
    with db.tx() as conn:
        assert conn.execute("SELECT settings FROM vehicle_addons").fetchone()["settings"] == before + " "  # untouched
    real = client.put(url, headers=h, json={"values": {"mode": "eco"}})
    assert real.json() == {"ok": True, "changed": ["mode"]} and seen == [1]
    assert sum("settings changed by the plugin" in m for m in _logs(vid)) == 2
    assert client.get(url, headers=h).json()["settings"]["mode"] == "eco"
    # what the service only shows (a status line) is no change of a setting: it says nothing, however often it moves
    assert client.put(url, headers=h, json={"values": {"mode": "eco", "status": "2 hours ago"}}).json()["ok"] and seen == [1, 1]
    assert sum("settings changed by the plugin" in m for m in _logs(vid)) == 2
    assert not any("2 hours ago" in m for m in _logs(vid))


# ------------------------------------------------------------------ R2: traffic per route


def test_every_call_is_counted_under_the_route_template_and_never_the_real_id(api):
    token = setup(api)
    for _ in range(3):
        api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"})
    api.get("/api/v1/vehicles/1/control", headers=hdr(token))
    api.get("/api/v1/vehicles/1/nothing-here", headers=hdr(token))  # no route matches
    with db.tx() as conn:
        got = traffic.view(conn, 1)
        rows = {r["route"]: r for r in conn.execute("SELECT * FROM api_traffic_route WHERE vehicle_id = 1")}
    assert set(rows) == {"POST /vehicles/{vehicle_id}/scan-state", "GET /vehicles/{vehicle_id}/control", "(other)"}
    assert rows["POST /vehicles/{vehicle_id}/scan-state"]["calls"] == 3 and all(
        "1" not in r.replace("{vehicle_id}", "") for r in rows if r != "(other)"
    )
    top = got["routes"]["top"]
    assert [r["total"] for r in top] == sorted((r["total"] for r in top), reverse=True)
    assert next(r for r in top if r["route"].startswith("POST"))["calls"] == 3
    assert got["routes"]["total"]["calls"] == 5 == got["month"]["calls"]  # (the same calls as the per-day counters)
    assert sum(r["share"] for r in top) in range(98, 103)


def test_the_routes_are_sorted_by_size_cut_to_eight_and_have_a_share_and_a_value_per_100_km(api):
    setup(api)
    now = datetime.now(UTC)
    today = now.strftime("%Y-%m-%d")
    with db.tx() as conn:
        for n in range(10):
            conn.execute(
                "INSERT INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(1, ?, ?, 'api', ?, 0, 1)",
                (today, f"POST /vehicles/{{vehicle_id}}/r{n}", 1000 * (n + 1)),
            )
        conn.execute("INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(1, ?, 200, 'private')", (today,))
        got = traffic.view(conn, 1)
    top = got["routes"]["top"]
    assert len(top) == 8 and top[0]["route"].endswith("/r9") and top[-1]["route"].endswith("/r2")
    assert got["routes"]["total"]["total"] == 55000 and top[0]["share"] == 18 and round(top[0]["per100"]) == 5000
    shown = traffic.present(got, lambda v, d=0: f"{v:.{d}f}")
    assert shown["routes"]["top"][0]["name"] == "POST /r9" and shown["routes"]["total"]["total"] == "54 KB"


def test_the_route_numbers_are_written_with_the_counters_pruned_and_kept_in_the_car_backup(api):
    setup(api)
    now = datetime.now(UTC)
    traffic.record(1, 10, 20, route="POST /vehicles/{vehicle_id}/data")
    traffic.record(1, 10, 20, route="POST /vehicles/{vehicle_id}/data")
    traffic.record(999, 1, 1, route="POST /vehicles/{vehicle_id}/data")  # (no such car)
    with db.tx() as conn:
        conn.execute("INSERT INTO api_traffic_route(vehicle_id, day, route, channel, calls) VALUES(1, '2020-01-01', 'GET /x', 'api', 1)")
        traffic.flush(conn, now)
        row = conn.execute("SELECT bytes_in, bytes_out, calls FROM api_traffic_route WHERE route LIKE 'POST%'").fetchall()
        assert [tuple(r) for r in row] == [(20, 40, 2)]
        assert conn.execute("SELECT COUNT(*) AS n FROM api_traffic_route WHERE day = '2020-01-01' OR vehicle_id = 999").fetchone()["n"] == 0
    from carassistant import vehiclebackup

    assert "api_traffic_route" in vehiclebackup.LISTS
    assert traffic.route_name("post", "/api/v1/vehicles/{vehicle_id}/data") == "POST /vehicles/{vehicle_id}/data"
    assert traffic.route_name("GET", None) == "(other)" and traffic.route_name("GET", "/healthz") == "(other)"


def test_the_tab_lists_the_calls_that_cost_the_most(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"})
    page = api.get("/v/1/plugins/traffic").text
    assert "By call" in page and "POST /scan-state" in page and "All calls together" in page and "% of the calls" in page
    api2 = TestClient(api.app, client=("172.30.32.2", 1), follow_redirects=False)
    assert "By call" in api2.get("/v/1/plugins/traffic").text


def test_the_tab_has_no_by_call_card_before_anything_was_counted(api):
    setup(api)
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic_route")
    assert "By call" not in api.get("/v/1/plugins/traffic").text


# ------------------------------------------------------------------ R3: minimal answers


@pytest.mark.parametrize(
    "ask",
    [{"headers": {"Prefer": "return=minimal"}}, {"headers": {"Prefer": "respond-async, return = minimal"}}, {"params": {"compact": "1"}}],
)
def test_minimal_answers_are_204_with_the_control_in_a_header(api, ask):
    token = setup(api)
    h = {**hdr(token), **ask.get("headers", {})}
    params = ask.get("params")
    calls = [
        ("/data", {"battery_pct": 50}),
        ("/track", {"points": [{"lat": 48.1, "lon": 11.5, "speed_kmh": 10}]}),
        ("/events", {"events": [{"type": "speed_sign", "value": 50}]}),
        ("/signals", {"signals": {"a.b": 1}}),
        ("/scan-state", {"state": "waiting"}),
    ]
    for path, body in calls:
        r = api.post(f"/api/v1/vehicles/1{path}", headers=h, params=params, json=body)
        assert r.status_code == 204 and r.content == b"" and r.headers["preference-applied"] == "return=minimal", path
    r = api.post("/api/v1/vehicles/1/data", headers=h, params=params, json={"battery_pct": 51})
    assert r.headers["x-control"] == "interval_s=120; debug=0"


def test_without_the_request_the_answers_are_as_they_always_were_and_errors_keep_their_body(api):
    token = setup(api)
    full = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"battery_pct": 50}).json()
    assert full["ok"] is True and full["result"] and full["control"]["interval_s"] == 120
    bad = api.post("/api/v1/vehicles/1/data", headers={**hdr(token), "Prefer": "return=minimal"}, json={"nonsense_field": 1})
    assert bad.status_code == 422 and bad.json()["error"] == "unknown_field"
    other = api.post("/api/v1/vehicles/1/data", headers={**hdr(token), "Prefer": "return=representation"}, json={"battery_pct": 50})
    assert other.status_code == 200 and other.json()["ok"] is True


def test_a_minimal_settings_write_is_204_too_and_an_error_is_not(plugin):
    client, vid, h = plugin
    url = f"/api/v1/vehicles/{vid}/plugin-settings"
    ok = client.put(url, headers={**h, "Prefer": "return=minimal"}, json={"values": {"mode": "fast"}})
    assert ok.status_code == 204 and client.get(url, headers=h).json()["settings"]["mode"] == "fast"
    refused = client.put(url, headers={**h, "Prefer": "return=minimal"}, json={"values": {"owner_only": "x"}})
    assert refused.status_code == 403 and refused.json()["error"] == "not_writable"


# ------------------------------------------------------------------ R4: batch


def _batch(client, vid, h, body, **kw):
    return client.post(f"/api/v1/vehicles/{vid}/batch", headers=h, json=body, **kw)


def test_the_features_announce_the_new_things(api):
    token = setup(api)
    feats = api.get("/api/v1", headers=hdr(token)).json()["features"]
    assert {"batch", "batch-1", "minimal-answers", "etag"} <= set(feats)


def test_a_batch_delivers_all_parts_through_the_single_functions(plugin):
    client, vid, h = plugin
    r = _batch(
        client,
        vid,
        h,
        {
            "seq": 7,
            "t": "2026-12-01T08:00:00Z",
            "data": {"battery_pct": 40, "odometer_km": 51000},
            "signals": {"kombi.odo": 51000, "gone": None},
            "settings": {"mode": "fast", "status": "ok"},
            "events": [{"type": "speed_sign", "value": 50}],
            "track": [["2026-12-01T07:59:00Z", 48.1, 11.5, 30], [None, 48.2, 11.6]],
        },
    )
    assert r.status_code == 200 and r.json() == {
        "ok": True,
        "seq": 7,
        "parts": {"data": 200, "signals": 200, "settings": 200, "events": 200, "track": 200},
    }
    assert r.headers["x-control"] == "interval_s=120; debug=0"
    got = client.get(f"/api/v1/vehicles/{vid}/data", headers=h).json()
    assert got["data"]["battery_pct"] == 40 and got["updated"]["battery_pct"].startswith(
        "2026-12-01T08:00"
    )  # (t = when the values were true)
    assert client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]["kombi.odo"]
    assert client.get(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h).json()["settings"]["mode"] == "fast"
    assert len(client.get(f"/api/v1/vehicles/{vid}/events", headers=h).json()["events"]) == 1
    assert len(client.get(f"/api/v1/vehicles/{vid}/track", headers=h).json()["points"]) == 2


def test_one_bad_part_blocks_nothing(plugin):
    client, vid, h = plugin
    r = _batch(
        client,
        vid,
        h,
        {
            "seq": 1,
            "data": {"no_such_field": 1},
            "settings": {"owner_only": "x"},
            "signals": {"BAD NAME": 1},
            "events": [{"type": "speed_sign", "value": 30}],
            "track": [[None, 999, 11.5]],
            "extra": {"a": 1},
        },
    )
    body = r.json()
    assert r.status_code == 200 and body["ok"] is True and body["seq"] == 1
    assert body["parts"] == {"extra": 422, "data": 422, "signals": 422, "settings": 403, "events": 200, "track": 422}
    assert (
        body["errors"]["data"]["error"] == "unknown_field"
        and body["errors"]["settings"]["error"] == "not_writable"
        and body["errors"]["extra"]["error"] == "unknown_part"
    )
    assert len(client.get(f"/api/v1/vehicles/{vid}/events", headers=h).json()["events"]) == 1
    assert client.get(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h).json()["settings"]["owner_only"] == ""


def test_a_batch_takes_a_gzip_body_and_has_a_limit(plugin):
    client, vid, h = plugin
    raw = json.dumps({"seq": 2, "data": {"battery_pct": 33}, "settings": {"mode": "eco"}}).encode()
    r = client.post(
        f"/api/v1/vehicles/{vid}/batch",
        headers={**h, "Content-Encoding": "gzip", "Content-Type": "application/json"},
        content=gzip.compress(raw),
    )
    assert r.status_code == 200 and r.json()["parts"] == {"data": 200, "settings": 200}
    assert client.post(f"/api/v1/vehicles/{vid}/batch", headers={**h, "Content-Encoding": "gzip"}, content=b"not gzip").status_code == 400
    too_big = json.dumps({"track": [[None, 48.1, 11.5, 1]] * 20000}).encode()
    assert len(too_big) > 400_000
    assert (
        client.post(f"/api/v1/vehicles/{vid}/batch", headers={**h, "Content-Encoding": "gzip"}, content=gzip.compress(too_big)).status_code
        == 413
    )  # (counts unpacked)
    many = _batch(client, vid, h, {"track": [[None, 48.1, 11.5, 1]] * 501})
    assert many.json()["parts"] == {"track": 422}


def test_a_batch_answers_204_when_asked_and_everything_went_through(plugin):
    client, vid, h = plugin
    ok = _batch(client, vid, {**h, "Prefer": "return=minimal"}, {"seq": 5, "data": {"battery_pct": 20}})
    assert ok.status_code == 204 and ok.headers["x-seq"] == "5" and ok.headers["x-control"].startswith("interval_s=")
    part_failed = _batch(client, vid, {**h, "Prefer": "return=minimal"}, {"seq": 6, "data": {"bad": 1}})
    assert part_failed.status_code == 200 and part_failed.json()["parts"] == {"data": 422}  # (the plugin must read what failed)


def test_a_batch_part_that_changes_nothing_in_the_settings_is_silent_and_empty_parts_are_skipped(plugin):
    client, vid, h = plugin
    _batch(client, vid, h, {"settings": {"mode": "fast"}})
    r = _batch(client, vid, h, {"settings": {"mode": "fast"}, "data": {}, "events": [], "track": None})
    assert r.json()["parts"] == {"data": 204, "settings": 200, "events": 204, "track": 204}
    assert sum("settings changed by the plugin" in m for m in _logs(vid)) == 1


def test_a_batch_keeps_the_rules_of_the_single_calls(api, plugin):
    client, vid, h = plugin
    assert _batch(client, vid, h, {"seq": "x"}).status_code == 422
    assert client.post(f"/api/v1/vehicles/{vid}/batch", headers=h, content=b"{").status_code == 400
    assert client.post(f"/api/v1/vehicles/{vid}/batch", headers=h, json=[1]).status_code == 422
    assert client.post(f"/api/v1/vehicles/{vid}/batch", json={}).status_code == 401  # (a token is needed)
    assert _batch(client, vid, h, {"t": "nonsense", "data": {"battery_pct": 10}}).json()["parts"] == {"t": 422, "data": 200}
    for _ in range(30):
        _batch(client, vid, h, {"settings": {"mode": "eco"}})
    assert _batch(client, vid, h, {"settings": {"mode": "eco"}, "data": {"battery_pct": 11}}).json()["parts"] == {
        "data": 200,
        "settings": 429,
    }


def test_a_token_of_another_car_or_without_a_plugin_is_refused_part_by_part(api):
    token = setup(api)  # a plain token (no plugin): the data goes, the settings cannot
    r = _batch(api, 1, hdr(token), {"data": {"battery_pct": 10}, "settings": {"mode": "fast"}})
    assert r.json()["parts"] == {"data": 200, "settings": 404} and r.json()["errors"]["settings"]["error"] == "no_plugin"
    api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Second", "odometer": "1"})
    api.post("/integrations/api/tokens", data={"name": "only-two", "vehicle_id": "2"})
    import re

    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) AS n FROM vehicles").fetchone()["n"] == 2
    page = api.post("/integrations/api/tokens", data={"name": "scoped", "vehicle_id": "2"}).text
    other = re.search(r"ca_[A-Za-z0-9_-]{20,}", page).group(0)
    denied = _batch(api, 1, hdr(other), {"data": {"battery_pct": 10}})
    assert denied.status_code == 403 and denied.json()["error"] == "forbidden"
    assert _batch(api, 99, hdr(token), {}).status_code in (403, 404)


def test_a_field_another_plugin_has_taken_is_refused_in_a_batch_like_in_a_single_call(plugin):
    client, vid, h = plugin
    upload(client, vid, json.dumps({"id": "other-plugin", "kind": "plugin", "name": "Other"}).encode())
    with db.tx() as conn:
        other = conn.execute("SELECT id FROM vehicle_addons WHERE addon_id = 'other-plugin'").fetchone()["id"]
        conn.execute(
            "INSERT INTO field_claims(vehicle_id, field, addon_pk, created) VALUES(?, 'battery_pct', ?, '2026-12-01')", (vid, other)
        )
    single = client.post(f"/api/v1/vehicles/{vid}/data", headers=h, json={"battery_pct": 10}).json()["result"]
    assert "taken by" in single["battery_pct"]
    r = _batch(client, vid, h, {"data": {"battery_pct": 10}})
    assert r.json()["parts"] == {"data": 200}
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM live WHERE key = 'battery_pct'").fetchone() is None  # (not stored by either way)


def test_a_batch_is_counted_under_its_route_template(api):
    token = setup(api)
    _batch(api, 1, hdr(token), {"data": {"battery_pct": 10}})
    with db.tx() as conn:
        traffic.flush(conn)
        routes = [r["route"] for r in conn.execute("SELECT route FROM api_traffic_route")]
    assert routes == ["POST /vehicles/{vehicle_id}/batch"]


def test_the_connection_map_notes_each_part_of_a_batch(plugin):
    client, vid, h = plugin
    _batch(client, vid, h, {"data": {"battery_pct": 77}, "signals": {"x.y": 3}})
    with db.tx() as conn:
        names = {r["name"] for r in conn.execute("SELECT name FROM signal_state WHERE vehicle_id = ?", (vid,))}
    assert "battery_pct" in names and "signals.x.y" in names


# ------------------------------------------------------------------ R5: ETag


@pytest.mark.parametrize("path", ["control", "plugin-settings", "rows", "data"])
def test_the_polled_reads_have_an_etag_and_answer_304(plugin, path):
    client, vid, h = plugin
    url = f"/api/v1/vehicles/{vid}/{path}"
    first = client.get(url, headers=h)
    tag = first.headers["etag"]
    assert first.status_code == 200 and tag.startswith('W/"') and first.headers["cache-control"] == "no-cache"
    again = client.get(url, headers={**h, "If-None-Match": tag})
    assert again.status_code == 304 and again.content == b"" and again.headers["etag"] == tag
    assert client.get(url, headers={**h, "If-None-Match": tag.removeprefix("W/")}).status_code == 304  # (weak comparison)
    assert client.get(url, headers={**h, "If-None-Match": f'"other", {tag}'}).status_code == 304
    assert client.get(url, headers={**h, "If-None-Match": '"other"'}).status_code == 200
    assert client.get(url, headers={**h, "If-None-Match": "*"}).status_code == 304


def test_the_etag_changes_with_the_answer_and_not_without_a_token(plugin):
    client, vid, h = plugin
    url = f"/api/v1/vehicles/{vid}/plugin-settings"
    tag = client.get(url, headers=h).headers["etag"]
    client.put(url, headers=h, json={"values": {"mode": "fast"}})
    now = client.get(url, headers={**h, "If-None-Match": tag})
    assert now.status_code == 200 and now.headers["etag"] != tag and now.json()["settings"]["mode"] == "fast"
    assert client.get(url, headers={"If-None-Match": tag}).status_code == 401  # (the token is checked first)


def test_answers_that_are_not_polled_or_hold_a_secret_have_no_etag(api):
    token = setup(api)
    for path in ("/api/v1/vehicles", "/api/v1/vehicles/1/track", "/api/v1/vehicles/1/events"):
        r = api.get(path, headers=hdr(token))
        assert "etag" not in r.headers and r.headers["cache-control"] == "no-store", path
    assert "etag" not in api.get("/api/v1/vehicles/1/connection", headers=hdr(token)).headers
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"battery_pct": 5}).headers["cache-control"] == "no-store"


def test_a_304_is_counted_like_any_call(plugin):
    client, vid, h = plugin
    url = f"/api/v1/vehicles/{vid}/control"
    tag = client.get(url, headers=h).headers["etag"]
    client.get(url, headers={**h, "If-None-Match": tag})
    with db.tx() as conn:
        traffic.flush(conn)
        n = conn.execute("SELECT calls FROM api_traffic_route WHERE route = 'GET /vehicles/{vehicle_id}/control'").fetchone()["calls"]
    assert n == 2
    assert timedelta(0) == timedelta(0)
