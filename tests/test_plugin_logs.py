"""Every plugin has ITS OWN log: lines, watched calls and what it used belong to one plugin of one car, are cut down per plugin and go with it - and only it."""

import json

from tests.test_addons import MANIFEST
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db


def _two_plugins(client):
    vid = create_vehicle(client)
    ids = {}
    with db.tx() as conn:
        for pid, name in (("plugin-a", "Plugin A"), ("plugin-b", "Plugin B")):
            ids[pid] = addons.add(conn, vid, addons.parse_package(json.dumps({**MANIFEST, "id": pid, "name": name}).encode()))
    return vid, ids


def _count(conn, table, vid, pid):
    return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ? AND addon_id = ?", (vid, pid)).fetchone()[0]


def test_a_chatty_plugin_cannot_push_the_lines_or_the_calls_of_another_out(client):
    vid, _ids = _two_plugins(client)
    with db.tx() as conn:
        keep = min(connectors.LOG_KEEP_CHOICES)
        connectors.set_log_keep(conn, keep)
        connectors.write_logs(conn, vid, "plugin-b", [("2026-11-24T10:00:00+00:00", "info", "b", "quiet one")])
        connectors.record_traffic(conn, vid, "plugin-b", "api", "GET", "/api/v1/x", 200, 10, 5, "once")
        for i in range(keep * 3):  # A says a lot, more than the limit
            connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:01:00+00:00", "info", "a", f"line {i}")])
            connectors.record_traffic(conn, vid, "plugin-a", "api", "POST", "/api/v1/data", 200, 10, 5, f"call {i}")
        assert _count(conn, "vehicle_logs", vid, "plugin-a") == keep  # cut down per plugin ...
        assert _count(conn, "vehicle_traffic", vid, "plugin-a") == keep
        assert _count(conn, "vehicle_logs", vid, "plugin-b") == 1  # ... and the other plugin keeps everything it has
        assert _count(conn, "vehicle_traffic", vid, "plugin-b") == 1


def test_the_log_page_of_a_plugin_shows_only_its_own_lines(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "only for a")])
        connectors.write_logs(conn, vid, "plugin-b", [("2026-11-24T10:00:00+00:00", "error", "b", "only for b")])
    a = client.get(f"/v/{slug(vid)}/integrations/{ids['plugin-a']}/logs").text
    b = client.get(f"/v/{slug(vid)}/integrations/{ids['plugin-b']}/logs").text
    assert "only for a" in a and "only for b" not in a
    assert "only for b" in b and "only for a" not in b
    assert "only for a" not in client.get(f"/v/{slug(vid)}/integrations/{ids['plugin-b']}/logs.txt").text


def test_uninstalling_a_plugin_takes_its_own_log_with_it_and_nothing_of_the_others(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        for pid in ("plugin-a", "plugin-b"):
            connectors.write_logs(conn, vid, pid, [("2026-11-24T10:00:00+00:00", "warn", pid, "a line of " + pid)])
            connectors.record_traffic(conn, vid, pid, "api", "GET", "/api/v1/x", 200, 10, 5, pid)
            connectors.note_usage(conn, vid, pid, "GET", "/api/v1/vehicles/1/control", "debug")
            connectors.set_plugin_debug(conn, vid, pid, True)
    assert client.post(f"/v/{slug(vid)}/integrations/{ids['plugin-a']}/delete").status_code == 303
    with db.tx() as conn:
        for table in ("vehicle_logs", "vehicle_traffic", "plugin_usage"):
            assert _count(conn, table, vid, "plugin-a") == 0, table  # all of A is gone ...
            assert _count(conn, table, vid, "plugin-b") == 1, table  # ... all of B is still there
        assert connectors.plugin_debug(conn, vid, "plugin-a") is False and connectors.plugin_debug(conn, vid, "plugin-b") is True
    assert "a line of plugin-b" in client.get(f"/v/{slug(vid)}/integrations/{ids['plugin-b']}/logs").text


def test_the_log_switch_of_a_plugin_runs_out_by_itself_and_starts_again_with_a_new_time(conn, vehicle):
    from datetime import UTC, datetime, timedelta

    from carassistant import db

    vid = vehicle
    assert connectors.plugin_debug_state(conn, vid, "p") is None
    connectors.set_plugin_debug(conn, vid, "p", True, 3)
    days, until = connectors.plugin_debug_state(conn, vid, "p")
    assert days == 3 and timedelta(days=2, hours=23) < until - datetime.now(UTC) <= timedelta(days=3)  # counted from now
    connectors.set_plugin_debug(conn, vid, "p", True, 9)  # not an offered time: one day
    assert connectors.plugin_debug_state(conn, vid, "p")[0] == 1
    db.set_setting(conn, f"debug.{vid}.p", f"1|{(datetime.now(UTC) - timedelta(minutes=1)).isoformat(timespec='seconds')}")
    assert connectors.plugin_debug(conn, vid, "p") is False  # its time has run out: off, without anybody switching it
    connectors.expire_debug(conn)
    assert db.get_setting(conn, f"debug.{vid}.p", "") == ""  # and forgotten
    db.set_setting(conn, f"debug.{vid}.p", "1")  # the old form had no end: it counts as off
    assert connectors.plugin_debug(conn, vid, "p") is False


def test_the_log_keeps_what_a_plugin_sent_with_values_masks_secrets_and_shows_the_state():
    from carassistant import connectors

    text = connectors.mask_body(
        {"signals": {"a.b": "1,5", "api_token": "xyz"}, "vin": "ABCDEFGH12345678", "rows": [{"password": "p", "v": "x" * 3000}]}
    )
    assert '"a.b": "1,5"' in text and "xyz" not in text and '"api_token": "***"' in text and "ABCDEFGH" not in text and "…5678" in text
    assert "x" * 3000 in text and '"password": "***"' in text  # a long value is not cut


def test_the_standing_picture_has_every_name_with_its_last_value():
    from carassistant import connectors

    got = connectors.state_entries(["signals"], {"signals": {"a.b": 1, "c": "x"}})
    assert ("signals", "a.b", "1") in got and ("signals", "c", "x") in got
    rows = {
        "rows": [
            {"values": {"key": "r1", "label": "Soot", "group_title": "DPF", "value": "3,6", "unit": "g"}},
            {"values": {"name": "Scan", "state": "ok", "faults": ""}},
        ]
    }
    page = connectors.state_entries(["modules", "x", "obd2"], rows)
    assert ("page:obd2|DPF", "Soot", "3,6 g") in page and ("page:obd2", "Scan · state", "ok") in page
    assert connectors.state_entries(["events"], {"events": [{}]}) == []  # a history is not a standing value
    assert ("settings", "k", '{"a": 1}') in connectors.state_entries(
        ["plugin-settings"], {"values": {"k": {"a": 1}}}
    )  # nothing is left out
