"""The delete window of a plugin's log page (owner, 2026-12-22): the person ticks WHAT goes. Log lines and traffic, data points and history, raw data and the
connection map, the car's values only this plugin sent, the plugin's settings - each part takes only its own, of this one plugin."""

import json

from tests.test_forget import KEY, _held, _install, _live, _plugin, _save
from tests.test_web import create_vehicle, slug

from carassistant import addons, claims, connectors, db, forget, items, linkmap, rawdata, transform


def _filled(client, vid):
    """Two plugins of one car that both delivered something; plugin-a alone sends the oil temperature and the free signal ``boost``, both send the speed."""
    linkmap._seen.clear()  # (the map remembers in memory what was said "a moment ago": every test starts on a fresh database)
    pk, head = _plugin(client, vid, "wipe-a")
    other, head2 = _plugin(client, vid, "wipe-b")
    _save(client, vid, pk, [{"id": "boost"}, {"id": "oil", "channel": "oil_temp_c"}])
    assert (
        client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90, "speed_kmh": 50, "odometer_km": 5000}, headers=head).status_code
        == 200
    )
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 60}, headers=head2).status_code == 200
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"boost": "1580"}}, headers=head).status_code == 200
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "wipe-a", [("2026-11-24T10:00:00+00:00", "info", "a", "line of a")])
        connectors.write_logs(conn, vid, "wipe-b", [("2026-11-24T10:00:00+00:00", "info", "b", "line of b")])
        connectors.record_traffic(conn, vid, "wipe-a", "api", "GET", "/api/v1/x", 200, 10, 5, "call of a")
        conn.execute("INSERT INTO series_samples(vehicle_id, series, t, v) VALUES(?, 'boost', 1, 2.0)", (vid,))
    return pk, other


def _count(vid, table, pid):
    with db.tx() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ? AND addon_id = ?", (vid, pid)).fetchone()[0]


def _wipe(client, vid, pk, *parts):
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/wipe", data={p: "1" for p in parts}, follow_redirects=False)
    assert r.status_code == 303 and "/logs" in r.headers["location"], r.text[:200]
    return r.headers["location"]


def _state(vid, pk):
    with db.tx() as conn:
        return {
            "points": _count_of(conn, vid, "plugin_state"),
            "log": _count_of(conn, vid, "vehicle_logs"),
            "traffic": _count_of(conn, vid, "vehicle_traffic"),
            "map": _count_of(conn, vid, "signal_state"),
            "raw": bool(rawdata.read(conn, pk)),
            "settings": conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()[0],
        }


def _count_of(conn, vid, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ? AND addon_id = 'wipe-a'", (vid,)).fetchone()[0]


def _signal(vid, name):
    with db.tx() as conn:
        return conn.execute("SELECT value FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vid, name)).fetchone()


def test_only_the_log_part_takes_the_lines_and_the_calls_of_this_plugin(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    before = _state(vid, pk)
    assert before["log"] == 1 and before["traffic"] >= 1
    _wipe(client, vid, pk, "log")
    after = _state(vid, pk)
    assert after["log"] == 0 and after["traffic"] == 0
    assert {k: after[k] for k in ("points", "map", "raw", "settings")} == {k: before[k] for k in ("points", "map", "raw", "settings")}
    assert _count(vid, "vehicle_logs", "wipe-b") == 1  # the other plugin keeps everything
    assert "oil_temp_c" in _live(vid) and _signal(vid, "boost") is not None


def test_the_points_part_takes_data_points_and_history_but_not_the_map(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    others = _count(vid, "plugin_state", "wipe-b")
    _wipe(client, vid, pk, "points")
    after = _state(vid, pk)
    assert after["points"] == 0 and _count(vid, "signal_history", "wipe-a") == 0
    assert after["map"] > 0 and after["raw"] and after["log"] == 1
    assert _count(vid, "plugin_state", "wipe-b") == others
    assert "oil_temp_c" in _live(vid)


def test_the_raw_part_takes_the_raw_data_and_the_connection_map(client):
    vid = create_vehicle(client)
    pk, _other = _filled(client, vid)
    _wipe(client, vid, pk, "raw")
    after = _state(vid, pk)
    assert not after["raw"] and after["map"] == 0 and after["points"] > 0 and after["log"] == 1
    assert _count(vid, "signal_state", "wipe-b") > 0
    assert "oil_temp_c" in _live(vid)  # the car keeps its values


def test_the_values_part_takes_only_what_this_plugin_alone_sent(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    with db.tx() as conn:
        keys, names = forget.own_values(conn, vid, "wipe-a")
    assert "oil_temp_c" in keys and "boost" in names
    assert "speed_kmh" not in keys  # the other plugin sent the speed too
    _wipe(client, vid, pk, "values")
    live = _live(vid)
    assert "oil_temp_c" not in live and "speed_kmh" in live
    assert _signal(vid, "boost") is None
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM series_samples WHERE vehicle_id = ? AND series = 'boost'", (vid,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM odometer WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1  # a history of its own stays
    after = _state(vid, pk)
    assert after["log"] == 1 and after["points"] > 0 and after["map"] > 0  # nothing else was ticked


def test_a_value_somebody_else_wrote_later_stays(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    with db.tx() as conn:  # a script with a token of its own wrote it long after the plugin
        conn.execute("UPDATE signal_state SET last_ts = '2026-11-24T10:00:00+00:00' WHERE vehicle_id = ? AND addon_id = 'wipe-a'", (vid,))
    _wipe(client, vid, pk, "values")
    assert "oil_temp_c" in _live(vid)


def test_the_settings_part_brings_the_plugin_back_to_its_start_and_keeps_the_connection(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    with db.tx() as conn:
        token_id = addons.get(conn, vid, pk)["token_id"]
        assert items.parse(addons.get(conn, vid, pk)["vals"][KEY])[items.CUSTOM]
    _wipe(client, vid, pk, "settings")
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        assert not items.parse(addon["vals"].get(KEY, "")).get(items.CUSTOM)  # the own rows are gone
        assert addon["token_id"] == token_id  # the plugin stays connected
        assert not conn.execute("SELECT field FROM field_claims WHERE addon_pk = ?", (pk,)).fetchall()  # what it took is free again
    assert _signal(vid, "boost") is None and "oil_temp_c" not in _live(vid)  # what the own rows delivered goes with them
    assert "speed_kmh" in _live(vid)  # and nothing else
    assert _state(vid, pk)["log"] == 1


def test_the_settings_part_alone_switches_the_default_rows_on_again_and_keeps_their_values(client):
    linkmap._seen.clear()
    vid = create_vehicle(client)
    catalog = [
        {"id": "oil", "label": "Oil", "interface": "oil_temp_c", "default": True},
        {"id": "water", "label": "Water", "interface": "coolant_temp_c", "default": True},
        {"id": "outside", "label": "Outside", "interface": "outside_temp_c"},
    ]
    sends = [{"direction": "sends", "name": "Values", "fields": ["fuel_level_pct"]}]  # (the app adds the menu of interfaces for it)
    settings = [{"key": KEY, "type": "items", "catalog": catalog, "fields": []}]
    manifest = {"id": "wipe-c", "kind": "plugin", "name": "C", "version": "1", "interfaces": sends, "settings": settings}
    pk, head = _install(vid, manifest)
    start = _held("field_claims", pk=pk)
    assert start == ["coolant_temp_c", "fuel_level_pct", "oil_temp_c"]
    form = {f"{KEY}__items": "1", f"{addons.MENU_KEY}__fuel_level_pct": "1"} | {f"{KEY}__{row['id']}__on": "1" for row in catalog}
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form, follow_redirects=False).status_code == 303
    data = {"oil_temp_c": 90, "coolant_temp_c": 70, "outside_temp_c": 5, "fuel_level_pct": 40}
    assert client.post(f"/api/v1/vehicles/{vid}/data", json=data, headers=head).status_code == 200
    with db.tx() as conn:
        transform.merge(conn, pk, {"oil_temp_c": "value + 1"})

    _wipe(client, vid, pk, "settings")

    assert _held("field_claims", pk=pk) == start  # as after a new install
    live = _live(vid)
    assert {"oil_temp_c", "coolant_temp_c", "fuel_level"} <= live, "the car values were not ticked"
    assert "outside_temp_c" not in live  # the row the person had switched on is off again and takes its value along
    for table in ("signal_state", "signal_history", "plugin_state"):
        names = set(_held(table, "wipe-c"))
        assert {"oil_temp_c", "coolant_temp_c", "fuel_level_pct"} <= names and "outside_temp_c" not in names, table
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        rows = items.parse(addon["vals"][KEY])
        assert rows["oil"]["on"] and rows["water"]["on"] and "outside" not in rows
        assert addon["vals"][addons.MENU_KEY] == "fuel_level_pct"
        assert transform.read(conn, pk) == {}
        raw = rawdata.read(conn, pk)
        assert "oil_temp_c" in raw and "outside_temp_c" not in raw


def test_the_values_part_counts_a_chart_series_of_the_plugin_that_was_never_a_signal(client):
    linkmap._seen.clear()
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, "wipe-c")
    _other, head2 = _plugin(client, vid, "wipe-cx")  # (a prefix that only starts alike)
    for name, sender in (("wipe_c.temp", head), ("wipe_cx.temp", head2)):
        body = {"samples": [{"series": name, "t": 1_767_000_000 + n, "v": 20.0} for n in range(3)]}
        assert client.post(f"/api/v1/vehicles/{vid}/series", json=body, headers=sender).status_code == 200
    with db.tx() as conn:
        assert forget.own_values(conn, vid, "wipe-c") == ([], ["wipe_c.temp"])
        assert forget.wipe_counts(conn, addons.get(conn, vid, pk))["values"] == 1
    _wipe(client, vid, pk, "values")
    with db.tx() as conn:
        left = [r[0] for r in conn.execute("SELECT DISTINCT series FROM series_samples WHERE vehicle_id = ?", (vid,))]
    assert left == ["wipe_cx.temp"]


def test_nothing_ticked_deletes_nothing(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    before = _state(vid, pk)
    assert "wipe_none" in _wipe(client, vid, pk)
    assert _state(vid, pk) == before


def test_the_log_page_offers_the_window_with_counts_and_only_the_log_ticked(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    html = client.get(f"/v/{slug(vid)}/plugins/{pk}/logs").text
    assert 'data-open="wipe-dlg"' in html and f"/v/{slug(vid)}/plugins/{pk}/wipe" in html
    ticked = {p: f'name="{p}" value="1" checked' in html for p in forget.PARTS}
    assert ticked == {"log": True, "points": False, "raw": False, "values": False, "settings": False}
    with db.tx() as conn:
        counts = forget.wipe_counts(conn, addons.get(conn, vid, pk))
    assert counts["log"] >= 2 and counts["points"] > 0 and counts["values"] >= 2 and counts["settings"] >= 1


def test_the_window_of_an_unknown_plugin_changes_nothing(client):
    vid = create_vehicle(client)
    pk, _ = _filled(client, vid)
    before = _state(vid, pk)
    r = client.post(f"/v/{slug(vid)}/plugins/999999/wipe", data={"log": "1", "settings": "1"}, follow_redirects=False)
    assert r.status_code == 303 and "/plugins" in r.headers["location"]
    assert _state(vid, pk) == before


def test_a_bridge_keeps_what_it_binds_when_its_settings_are_reset(client):
    vid = create_vehicle(client)
    manifest = {"id": "bridge-a", "kind": "plugin", "name": "Bridge A", "version": "1", "bridge": {"type": "home_assistant"}}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        assert addons.get(conn, vid, pk)["m"]["bridge"]
        claims.register(conn, vid, pk, ["speed_kmh"])
        conn.execute("INSERT INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?, 'speed_kmh', 'sensor.example', '{}')", (pk,))
    _wipe(client, vid, pk, "settings")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM ha_bindings WHERE addon_pk = ?", (pk,)).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM field_claims WHERE addon_pk = ?", (pk,)).fetchone()[0] == 1
