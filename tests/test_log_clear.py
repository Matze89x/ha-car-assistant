"""The Leeren buttons of a plugin's settings page (owner, 2026-12-22): the log card clears ONLY the log lines of its plugin, the raw card ONLY the raw data
of its plugin. Its data points, the values of the car and every other plugin stay. Both ask first (data-confirm on the form)."""

import json

from tests.test_addons import MANIFEST
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db, rawdata


def _two_plugins(client, kind="plugin"):
    vid = create_vehicle(client)
    ids = {}
    with db.tx() as conn:
        for pid, name in (("plugin-a", "Plugin A"), ("plugin-b", "Plugin B")):
            ids[pid] = addons.add(conn, vid, addons.parse_package(json.dumps({**MANIFEST, "id": pid, "name": name, "kind": kind}).encode()))
    return vid, ids


def _count(conn, table, vid, pid):
    return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ? AND addon_id = ?", (vid, pid)).fetchone()[0]


def _car_speed(conn, vid):
    return conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'speed'", (vid,)).fetchone()["value"]


def test_the_log_card_clears_the_log_lines_of_its_plugin_and_nothing_else(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
        connectors.write_logs(conn, vid, "plugin-b", [("2026-11-24T10:00:00+00:00", "info", "b", "line of b")])
        connectors.record_traffic(conn, vid, "plugin-a", "api", "GET", "/api/v1/x", 200, 10, 5, "call of a")
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'speed', '42', '2026-11-24T10:00:00+00:00')", (vid,))
    r = client.post(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/logs/clear", follow_redirects=False)
    assert r.status_code == 303 and "/log/" in r.headers["location"]
    with db.tx() as conn:
        assert _count(conn, "vehicle_logs", vid, "plugin-a") == 0
        assert _count(conn, "vehicle_logs", vid, "plugin-b") == 1  # the other plugin keeps its lines
        assert _count(conn, "vehicle_traffic", vid, "plugin-a") == 1  # the watched calls are not log lines: they stay
        assert _car_speed(conn, vid) == "42"  # the values of the car stay


def test_the_raw_card_clears_the_raw_data_of_its_plugin_and_nothing_else(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        rawdata.record(conn, ids["plugin-a"], {"speed": 42}, {"speed": "stored"})
        rawdata.record(conn, ids["plugin-b"], {"speed": 7}, {"speed": "stored"})
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'speed', '42', '2026-11-24T10:00:00+00:00')", (vid,))
    r = client.post(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/raw/clear", follow_redirects=False)
    assert r.status_code == 303 and "/settings" in r.headers["location"]
    with db.tx() as conn:
        assert rawdata.read(conn, ids["plugin-a"]) == {}  # its raw data is gone ...
        assert "speed" in rawdata.read(conn, ids["plugin-b"])  # ... the other plugin's is not
        assert _car_speed(conn, vid) == "42"  # and the values of the car stay


def test_an_integration_clears_its_own_parts_the_same_way(client):
    vid, ids = _two_plugins(client, kind="integration")
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
        rawdata.record(conn, ids["plugin-a"], {"speed": 42}, {"speed": "stored"})
    assert client.post(f"/v/{slug(vid)}/integrations/{ids['plugin-a']}/logs/clear", follow_redirects=False).status_code == 303
    assert client.post(f"/v/{slug(vid)}/integrations/{ids['plugin-a']}/raw/clear", follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert _count(conn, "vehicle_logs", vid, "plugin-a") == 0
        assert rawdata.read(conn, ids["plugin-a"]) == {}


def test_a_clear_of_an_unknown_plugin_changes_nothing(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
        rawdata.record(conn, ids["plugin-a"], {"speed": 42}, {"speed": "stored"})
    for path in ("logs/clear", "raw/clear"):
        r = client.post(f"/v/{slug(vid)}/plugins/999999/{path}", follow_redirects=False)
        assert r.status_code == 303 and "/plugins" in r.headers["location"]
    with db.tx() as conn:
        assert _count(conn, "vehicle_logs", vid, "plugin-a") == 1
        assert "speed" in rawdata.read(conn, ids["plugin-a"])


def test_the_settings_page_of_a_plugin_offers_the_log_clear_with_its_question(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
    html = client.get(f"/v/{slug(vid)}/log/{ids['plugin-a']}").text
    assert f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/logs/clear" in html
    assert 'data-confirm="' in html  # the Leeren button asks first


def test_the_points_card_clears_the_data_points_of_its_plugin_and_nothing_else(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        for pid in ("plugin-a", "plugin-b"):
            conn.execute(
                "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, ?, 'data', 'speed', '42', '2026-11-24T10:00:00+00:00')",
                (vid, pid),
            )
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
    r = client.post(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/points/clear", follow_redirects=False)
    assert r.status_code == 303 and "/log/" in r.headers["location"]
    with db.tx() as conn:
        assert _count(conn, "plugin_state", vid, "plugin-a") == 0  # its data points are gone ...
        assert _count(conn, "plugin_state", vid, "plugin-b") == 1  # ... the other plugin's are not
        assert _count(conn, "vehicle_logs", vid, "plugin-a") == 1  # its log stays


def test_the_traffic_card_clears_the_watched_calls_of_its_plugin_and_nothing_else(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        connectors.record_traffic(conn, vid, "plugin-a", "api", "GET", "/api/v1/x", 200, 10, 5, "call of a")
        connectors.record_traffic(conn, vid, "plugin-b", "api", "GET", "/api/v1/y", 200, 10, 5, "call of b")
    r = client.post(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/traffic/clear", follow_redirects=False)
    assert r.status_code == 303 and "/log/" in r.headers["location"]
    with db.tx() as conn:
        assert _count(conn, "vehicle_traffic", vid, "plugin-a") == 0
        assert _count(conn, "vehicle_traffic", vid, "plugin-b") == 1


def test_the_downloads_of_the_two_cards_are_plain_text_of_their_own_plugin(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, 'plugin-a', 'data', 'speed', '42', '2026-11-24T10:00:00+00:00')",
            (vid,),
        )
        connectors.record_traffic(conn, vid, "plugin-a", "api", "GET", "/api/v1/only-a", 200, 10, 5, "call of a")
        connectors.record_traffic(conn, vid, "plugin-b", "api", "GET", "/api/v1/only-b", 200, 10, 5, "call of b")
    points = client.get(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/points.txt")
    traffic = client.get(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/traffic.txt")
    assert points.status_code == 200 and "speed" in points.text and "42" in points.text
    assert traffic.status_code == 200 and "/api/v1/only-a" in traffic.text and "/api/v1/only-b" not in traffic.text
    assert "attachment" in points.headers["content-disposition"] and "attachment" in traffic.headers["content-disposition"]


def test_the_log_page_shows_the_two_bars_with_their_words_and_the_question(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, 'plugin-a', 'data', 'speed', '42', '2026-11-24T10:00:00+00:00')",
            (vid,),
        )
        connectors.record_traffic(conn, vid, "plugin-a", "api", "GET", "/api/v1/x", 200, 10, 5, "call of a")
    html = client.get(f"/v/{slug(vid)}/log/{ids['plugin-a']}").text
    assert f"/plugins/{ids['plugin-a']}/points/clear" in html
    assert f"/plugins/{ids['plugin-a']}/traffic/clear" in html
    assert f"/plugins/{ids['plugin-a']}/points.txt" in html and f"/plugins/{ids['plugin-a']}/traffic.txt" in html


def test_the_raw_card_downloads_the_raw_data_of_its_plugin_as_text(client):
    vid, ids = _two_plugins(client)
    with db.tx() as conn:
        rawdata.record(conn, ids["plugin-a"], {"speed": 42}, None)
        rawdata.record(conn, ids["plugin-b"], {"other": 7}, None)
    r = client.get(f"/v/{slug(vid)}/plugins/{ids['plugin-a']}/raw.txt")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert '"raw": "42"' in r.text and '"other"' not in r.text
