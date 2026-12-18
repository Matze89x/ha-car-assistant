"""MCP part 2: hardened base (audit, retention, rate per message, threadpool, redaction) and the tools for traffic, interfaces, debug, diagnosis, trips,
plugin settings and health."""
# ruff: noqa: F811

import json

import pytest
from tests.test_mcp import _key, _ready, call, ing, program, rpc  # noqa: F401

NEW_READS = (
    "get_traffic",
    "list_plugin_traffic",
    "get_plugin_interfaces",
    "get_plugin_debug",
    "get_scan_status",
    "get_scan_history",
    "list_trips",
    "get_plugin_settings",
    "get_health",
    "get_update_state",
    "get_server_settings",
)
NEW_WRITES = ("set_plugin_debug", "discard_scan_request", "set_plugin_settings", "set_plugin_active")

PLUGIN = {
    "id": "demo-int",
    "kind": "integration",
    "name": "Demo",
    "version": "1",
    "icon": "memory",
    "settings": [
        {"key": "title", "type": "text", "label": "Title"},
        {"key": "count", "type": "number", "label": "Count", "min": 1, "max": 10},
        {"key": "flag", "type": "bool", "label": "Flag"},
        {"key": "pw", "type": "password", "label": "Password"},
        {"key": "api_token", "type": "text", "label": "Token"},
        {"key": "mode", "type": "select", "label": "Mode", "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]},
        {"key": "many", "type": "multiselect", "label": "Many", "options": [{"value": "x", "label": "X"}]},
    ],
}


@pytest.fixture()
def car(ing, program, monkeypatch):
    from carassistant import db

    _ready(ing, monkeypatch, "write")
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES('Test Car', 'test-car', 'petrol')").lastrowid
    ing.post(f"/v/{vid}/integrations/upload", files={"package": ("plugin.json", json.dumps(PLUGIN), "application/json")})
    with db.tx() as conn:
        pk = conn.execute("SELECT id FROM vehicle_addons WHERE addon_id = 'demo-int'").fetchone()["id"]
    ing.post(f"/v/{vid}/integrations/{pk}/active", data={"active": "1"})
    return {"vid": vid, "pk": pk, "key": _key(ing)}


def test_every_new_tool_is_declared_and_refuses_unknown_arguments_and_the_writes_need_write_access(car, program, ing):
    from carassistant import mcp

    names = {t[0]: t for t in mcp.TOOLS}
    assert all(n in names and not names[n][3] for n in NEW_READS) and all(n in names and names[n][3] for n in NEW_WRITES)
    key = car["key"]
    for name in (*NEW_READS, *NEW_WRITES):
        error, answer = call(
            program, key, name, vehicle="test-car", plugin="demo-int", on=True, active=True, values={"title": "x"}, bogus=1
        )
        assert error and "Unknown argument" in answer["error"] and "bogus" in answer["error"], name
    ing.post("/settings/mcp/level", data={"level": "read", "path_key": "1"})
    listed = {t["name"] for t in rpc(program, key, "tools/list").json()["result"]["tools"]}
    assert set(NEW_READS) <= listed and not listed & set(NEW_WRITES)
    for name in NEW_WRITES:
        error, answer = call(program, key, name, vehicle="test-car", plugin="demo-int", on=True, active=False, values={"title": "x"})
        assert error and "read access" in answer["error"], name


def test_a_write_leaves_an_audit_line_with_names_but_no_values_and_reads_cannot_flush_it(car, program, monkeypatch):
    from carassistant import db, mcp

    key = car["key"]
    call(
        program, key, "add_entry", vehicle="test-car", kind="service", values={"date": "2026-11-20", "title": "SecretOilTitle", "cost": 123}
    )
    with db.tx() as conn:
        row = conn.execute("SELECT detail FROM mcp_log WHERE tool = 'add_entry'").fetchone()
    assert "kind=service" in row["detail"] and "fields=" not in row["detail"] and "values=cost,date,title" in row["detail"]
    assert "SecretOilTitle" not in row["detail"] and "new_id=" in row["detail"]
    monkeypatch.setattr(mcp, "READ_KEEP", 5)
    for _ in range(12):
        call(program, key, "app_info")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM mcp_log WHERE tool = 'app_info'").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM mcp_log WHERE tool = 'add_entry'").fetchone()[0] == 1  # the write trail stays


def test_a_batch_counts_every_message_for_the_rate_and_writes_have_a_limit(car, program, monkeypatch):
    from carassistant import mcp

    key, ping = car["key"], {"jsonrpc": "2.0", "id": 1, "method": "ping"}
    monkeypatch.setattr(mcp, "RATE_PER_MINUTE", 5)
    mcp._calls.clear()
    assert program.post("/mcp", json=[ping] * 4, headers={"Authorization": f"Bearer {key}"}).status_code == 200
    assert program.post("/mcp", json=[ping] * 4, headers={"Authorization": f"Bearer {key}"}).status_code == 429
    monkeypatch.setattr(mcp, "RATE_PER_MINUTE", 120)
    monkeypatch.setattr(mcp, "WRITE_PER_MINUTE", 1)
    mcp._calls.clear()
    mcp._writes.clear()
    args = {"vehicle": "test-car", "plugin": "demo-int", "on": True}
    assert not call(program, key, "set_plugin_debug", **args)[0]
    error, answer = call(program, key, "set_plugin_debug", **args)
    assert error and "Too many changes" in answer["error"]


def test_the_endpoint_runs_the_work_in_a_thread(car, program, monkeypatch):
    import threading

    from carassistant import mcp

    seen = []
    real = mcp.process
    monkeypatch.setattr(mcp, "process", lambda k, m: (seen.append(threading.current_thread() is threading.main_thread()), real(k, m))[1])
    assert rpc(program, car["key"], "ping").status_code == 200
    assert seen == [False]


def test_redact_removes_keys_tokens_and_passwords_and_cleans_raw_output():
    from carassistant import mcp

    text = (
        "login password=hunter2 token: abc123 Authorization: Bearer abcdefghijkl cam_abcdefghijklmnop https://u:p4ss@host/x?api_key=zzz\x00\x1b "
        + "a" * 60
    )
    out = mcp.redact(text)
    for leak in ("hunter2", "abc123", "abcdefghijkl", "cam_abcdef", "p4ss", "zzz", "\x00", "a" * 40):
        assert leak not in out, leak
    assert mcp.redact("ab " * 300).endswith("...") and len(mcp.redact("ab " * 300)) <= 504


def test_get_logs_filters_and_never_shows_secrets(car, program):
    from carassistant import connectors, db

    vid = car["vid"]
    with db.tx() as conn:
        connectors.write_logs(
            conn,
            vid,
            "demo-int",
            [
                ("2026-12-01T08:00:00Z", "info", "svc", "started ok"),
                ("2026-12-01T08:30:00Z", "error", "svc", "login failed password=hunter2 for 100% user_1"),
                ("2026-12-02T09:00:00Z", "warn", "svc", "slow"),
            ],
        )
        connectors.write_logs(conn, vid, "other", [("2026-12-01T08:10:00Z", "error", "svc", "other plugin")])
    key = car["key"]
    _e, rows = call(program, key, "get_logs", vehicle="test-car", plugin="demo-int")
    assert len(rows) == 3 and all(r["addon_id"] == "demo-int" and "id" in r for r in rows) and "hunter2" not in json.dumps(rows)
    assert [r["level"] for r in call(program, key, "get_logs", plugin="demo-int", level="problems")[1]] == ["warn", "error"]
    assert [r["level"] for r in call(program, key, "get_logs", plugin="demo-int", level="error")[1]] == ["error"]
    assert len(call(program, key, "get_logs", plugin="demo-int", since="2026-12-01T08:15:00", until="2026-12-02")[1]) == 1
    assert [r["message"][:5] for r in call(program, key, "get_logs", plugin="demo-int", contains="100%")[1]] == ["login"]
    assert call(program, key, "get_logs", plugin="demo-int", contains="%")[1][0]["message"].startswith("login")
    assert call(program, key, "get_logs", plugin="demo-int", order="asc", limit=1)[1][0]["message"] == "started ok"
    assert call(program, key, "get_logs", level="loud")[0] and call(program, key, "get_logs", since="yesterday-ish")[0]


def test_the_plugin_debug_switch_can_be_read_and_set_with_a_trail(car, program):
    from carassistant import db

    key = car["key"]
    where = {"vehicle": "test-car", "plugin": "demo-int"}
    assert call(program, key, "get_plugin_debug", **where)[1]["on"] is False
    error, answer = call(program, key, "set_plugin_debug", **where, on=True, days=3)
    assert not error and answer["on"] and answer["days"] == 3
    state = call(program, key, "get_plugin_debug", **where)[1]
    assert state["on"] and state["days"] == 3 and state["until"]
    assert call(program, key, "set_plugin_debug", **where, on=True, days=2)[0]
    assert call(program, key, "set_plugin_debug", **where, on="yes")[0]
    assert call(program, key, "get_plugin_debug", vehicle="test-car", plugin="nope")[0]
    assert not call(program, key, "set_plugin_debug", **where, on=False)[0] and not call(program, key, "get_plugin_debug", **where)[1]["on"]
    with db.tx() as conn:
        assert (
            conn.execute("SELECT detail FROM mcp_log WHERE tool = 'set_plugin_debug' ORDER BY id LIMIT 1")
            .fetchone()["detail"]
            .startswith("plugin=demo-int debug=on")
        )
        assert (
            conn.execute("SELECT COUNT(*) FROM vehicle_logs WHERE source = 'mcp'").fetchone()[0] == 2
        )  # a line in the log of the plugin, too


def test_traffic_per_channel_plugin_usage_and_interfaces(car, program):
    from datetime import UTC, datetime

    from carassistant import claims, db

    vid, key = car["vid"], car["key"]
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    from carassistant import traffic

    traffic.forget_pending()  # what the fixture's own calls counted must not leak into the numbers
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic WHERE vehicle_id = ?", (vid,))
        conn.execute("INSERT INTO api_traffic VALUES(?,?,?,?,?,?)", (vid, today, "api", 1000, 500, 10))
        conn.execute("INSERT INTO api_traffic VALUES(?,?,?,?,?,?)", (vid, today, "connector", 200, 50, 2))
        conn.execute(
            "INSERT INTO plugin_usage VALUES(?,?,?,?,?,?,?)",
            (vid, "demo-int", "POST", "/api/v1/vehicles/1/data", "speed_kmh, soc_pct", 7, "2026-12-01T10:00:00Z"),
        )
        claims.register(conn, vid, car["pk"], ["speed_kmh"])
    error, t = call(program, key, "get_traffic", vehicle="test-car", days=3)
    assert not error and t["channels"] == ["api", "connector"] and t["today"]["channels"]["api"]["total"] == 1500 and len(t["days"]) == 3
    assert t["by_route"] == []  # nothing counted per call yet
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?,?)",
            (vid, today, "POST /data", "api", 900, 400, 9),
        )
    assert call(program, key, "get_traffic", vehicle="test-car")[1]["by_route"][0] == {
        "route": "POST /data",
        "channel": "api",
        "bytes_in": 900,
        "bytes_out": 400,
        "calls": 9,
    }
    _e, used = call(program, key, "list_plugin_traffic", vehicle="test-car", plugin="demo-int")
    assert used["total"] == 1 and used["rows"][0]["fields"] == ["speed_kmh", "soc_pct"] and used["rows"][0]["hits"] == 7
    assert call(program, key, "list_plugin_traffic", vehicle="test-car", since="2027-01-01")[1]["total"] == 0
    _e, ifc = call(program, key, "get_plugin_interfaces", vehicle="test-car")
    assert ifc["plugins"] == [] or all("claimed" in p for p in ifc["plugins"])  # (the demo is an integration: no plugin rows)
    error, one = call(program, key, "get_plugin_interfaces", vehicle="test-car", plugin="demo-int")
    assert not error and one["plugins"][0]["claimed"] == ["speed_kmh"] and "speed_kmh" in one["holders"]


def test_diagnosis_status_history_and_discarding_a_request(car, program):
    from carassistant import db, scans

    vid, key = car["vid"], car["key"]
    assert call(program, key, "get_scan_status", vehicle="test-car")[1]["phase"] == "none"
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_scans(vehicle_id, ts, source, n_units, n_codes, report) VALUES(?,?,?,?,?,?)",
            (vid, "2026-12-01T10:00:00Z", "plug 1", 3, 2, json.dumps({"units": [{"id": "01", "codes": [{"code": "P0001"}]}]})),
        )
        scans.ask(conn, vid)
    error, status = call(program, key, "get_scan_status", vehicle="test-car")
    assert not error and status["phase"] == "waiting" and status["asked"]["kind"] == "scan" and status["newest"][0]["n_codes"] == 2
    assert not status.get("requests") and "P0001" not in json.dumps(status)
    _e, hist = call(program, key, "get_scan_history", vehicle="test-car")
    assert hist["total"] == 1 and hist["scans"][0]["n_units"] == 3 and "report" not in hist["scans"][0]
    with db.tx() as conn:
        conn.execute("INSERT INTO scan_requests(vehicle_id, requested_at, kind) VALUES(?,?,?)", (vid, "2026-12-17T08:00:00Z", "full"))
    assert call(program, key, "get_scan_status", vehicle="test-car")[1]["requests"][0]["kind"] == "full"
    error, done = call(program, key, "discard_scan_request", vehicle="test-car")
    assert not error and done["had_request"] is True
    assert call(program, key, "get_scan_status", vehicle="test-car")[1]["phase"] == "ready"
    assert call(program, key, "discard_scan_request", vehicle="test-car")[1]["had_request"] is False


def test_trips_with_a_track_summary_and_coordinates_only_on_request(car, program):
    from carassistant import db

    vid, key = car["vid"], car["key"]
    with db.tx() as conn:
        tid = conn.execute(
            "INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(?,?,?,?)", (vid, "2026-12-01", 5.0, "private")
        ).lastrowid
        conn.execute("INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(?,?,?,?)", (vid, "2026-11-01", 2.0, "private"))
        for i, ts in enumerate(("2026-12-01T10:00:00Z", "2026-12-01T10:01:00Z", "2026-12-01T10:30:00Z")):
            conn.execute("INSERT INTO trip_points VALUES(?,?,?,?,?)", (tid, i, 50.0 + i * 0.01, 8.0, ts))
    error, plain = call(program, key, "list_trips", vehicle="test-car")
    assert not error and plain["total"] == 2 and "track" not in plain["rows"][0] and plain["rows"][0]["distance_km"] == 5.0
    _e, summary = call(program, key, "list_trips", vehicle="test-car", include_track=True)
    track = summary["rows"][0]["track"]
    assert track["points"] == 3 and track["gaps"]["count"] == 1 and track["gaps"]["longest_min"] == 29 and track["max_kmh"]
    assert summary["rows"][1]["track"] is None and "points_lat_lon_kmh" not in track and "50.0" not in json.dumps(summary)
    _e, full = call(program, key, "list_trips", vehicle="test-car", include_points=True, max_points=2)
    assert len(full["rows"][0]["track"]["points_lat_lon_kmh"]) <= 2
    assert call(program, key, "list_trips", vehicle="test-car", since="2026-12-01")[1]["total"] == 1
    assert call(program, key, "list_trips", vehicle="test-car", since="soon")[0]
    assert call(program, key, "list_trips", vehicle="test-car", include_track="yes")[0]


def test_plugin_settings_are_masked_checked_like_the_page_and_secrets_are_refused(car, program, monkeypatch):
    from carassistant import db, pluginsvc

    key, where = car["key"], {"vehicle": "test-car", "plugin": "demo-int"}
    with db.tx() as conn:
        raw = json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (car["pk"],)).fetchone()["settings"] or "{}")
        raw.update(title="Hello", pw="enc", api_token="topsecret-value")
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(raw), car["pk"]))
    error, got = call(program, key, "get_plugin_settings", **where)
    by = {f["key"]: f for f in got["settings"]}
    assert not error and by["title"]["value"] == "Hello" and by["title"]["settable"]
    assert by["pw"]["value"] == "***" and by["api_token"]["value"] == "***" and not by["pw"]["settable"] and not by["api_token"]["settable"]
    assert "topsecret" not in json.dumps(got) and "enc" not in json.dumps([f["value"] for f in got["settings"] if f["key"] == "pw"])
    restarts = []
    monkeypatch.setattr(pluginsvc, "restart", lambda pk: restarts.append(pk))
    error, done = call(program, key, "set_plugin_settings", **where, values={"title": "New title", "count": 4, "flag": True, "mode": "b"})
    assert not error and done["changed"] == ["count", "flag", "mode", "title"]
    after = {f["key"]: f["value"] for f in call(program, key, "get_plugin_settings", **where)[1]["settings"]}
    assert after["title"] == "New title" and float(after["count"]) == 4 and after["flag"] == "1" and after["mode"] == "b"
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM api_tokens").fetchone()[0] == 0  # no token was made
        detail = conn.execute("SELECT detail FROM mcp_log WHERE tool = 'set_plugin_settings'").fetchone()["detail"]
    assert "count,flag,mode,title" in detail and "New title" not in detail
    for bad, needle in (
        ({"pw": "x"}, "secret"),
        ({"api_token": "x"}, "secret"),
        ({"many": "x"}, "multiselect"),
        ({"nope": "x"}, "Unknown setting"),
        ({"count": "abc"}, "Not saved"),
        ({"mode": "zzz"}, "Not saved"),
        ({"flag": "yes"}, "true or false"),
        ({"title": ["a"]}, "text or a number"),
    ):
        error, answer = call(program, key, "set_plugin_settings", **where, values=bad)
        assert error and needle in answer["error"], (bad, answer)
    assert call(program, key, "set_plugin_settings", **where, values={})[0]
    assert call(program, key, "set_plugin_settings", vehicle="test-car", plugin="nope", values={"title": "x"})[0]
    assert {f["key"]: f["value"] for f in call(program, key, "get_plugin_settings", **where)[1]["settings"]}["title"] == "New title"


def test_a_plugin_can_be_switched_on_and_off(car, program):
    from carassistant import db

    key = car["key"]
    where = {"vehicle": "test-car", "plugin": "demo-int"}
    assert not call(program, key, "set_plugin_active", **where, active=False)[0]
    with db.tx() as conn:
        assert conn.execute("SELECT active FROM vehicle_addons WHERE id = ?", (car["pk"],)).fetchone()["active"] == 0
    assert call(program, key, "set_plugin_active", **where, active=True)[1]["active"] is True
    assert call(program, key, "set_plugin_active", **where, active="on")[0]


def test_health_update_state_and_server_settings_show_no_secrets(car, program):
    key = car["key"]
    error, health = call(program, key, "get_health")
    assert not error and health["schema"] == health["schema_expected"] and health["database_bytes"] > 0 and health["disk_free_bytes"] > 0
    assert health["uptime_s"] >= 0 and health["plugins"][0]["plugin"] == "demo-int" and health["vehicles"] == 1
    error, update = call(program, key, "get_update_state")
    assert not error and "enabled" in update and update["plugin_updates"] == []
    error, server = call(program, key, "get_server_settings")
    assert (
        not error
        and server["external_address_set"] is True
        and set(server)
        == {
            "language",
            "units",
            "currency",
            "update_check",
            "auto_update_plugins",
            "log_lines_per_plugin",
            "external_address_set",
            "sources",
        }
    )
    everything = json.dumps([health, update, server])
    assert "car.example.com" not in everything and key not in everything
