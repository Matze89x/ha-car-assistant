"""A row that is deleted and a plugin that is removed leave nothing behind (forget.py, rowsio.forget_signals)."""

import json

from tests.test_web import create_vehicle, slug

from carassistant import addons, db, items, linkmap, rawdata, transform

KEY = "rows"
SETTING = {
    "key": KEY,
    "type": "items",
    "label": "Rows",
    "custom": {"label": "Own", "fields": [{"key": "channel", "type": "interface", "single": True}]},
}


def _plugin(client, vid, addon_id):
    manifest = {"id": addon_id, "kind": "plugin", "name": addon_id, "version": "1", "settings": [SETTING]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    return pk, {"Authorization": f"Bearer {token}"}


def _save(client, vid, pk, rows):
    form = {f"{KEY}__items": "1"}
    for n, own in enumerate(rows):
        form |= {f"{KEY}__~{n}__{k}": v for k, v in own.items()}
    got = client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form, follow_redirects=False)
    assert got.status_code == 303, got.text[:300]


def _held(table, addon_id=None, pk=None):
    with db.tx() as conn:
        if addon_id is None:
            return sorted(r[0] for r in conn.execute(f"SELECT field FROM {table} WHERE addon_pk = ?", (pk,)))
        return sorted({r[0] for r in conn.execute(f"SELECT name FROM {table} WHERE addon_id = ?", (addon_id,))})


def _live(vid):
    with db.tx() as conn:
        return {r["key"] for r in conn.execute("SELECT key FROM live WHERE vehicle_id = ?", (vid,))}


def test_a_deleted_row_takes_everything_it_delivered(client):
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, "rows-a")
    _save(client, vid, pk, [{"id": "oil", "channel": "oil_temp_c"}, {"id": "boost"}])
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90, "odometer_km": 5000}, headers=head).status_code == 200
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"boost": "1580"}}, headers=head).status_code == 200
    with db.tx() as conn:
        transform.merge(conn, pk, {"oil_temp_c": "value + 1", "row.boost": "value"})
        conn.execute("INSERT INTO series_samples(vehicle_id, series, t, v) VALUES(?, 'boost', 1, 2.0)", (vid,))
        rows = items.parse(addons.get(conn, vid, pk)["vals"][KEY])[items.CUSTOM]
        assert [r["id"] for r in rows] == ["oil", "boost"] and "oil_temp_c" in rawdata.read(conn, pk)
    assert "oil_temp_c" in _live(vid) and "oil_temp_c" in _held("field_claims", pk=pk)

    _save(client, vid, pk, [])  # both rows deleted
    assert _held("field_claims", pk=pk) == []
    assert "oil_temp_c" not in _live(vid)
    with db.tx() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM odometer WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1
        )  # (a history of its own: stays)
    assert "oil_temp_c" not in _held("plugin_state", "rows-a") and "boost" not in _held("plugin_state", "rows-a")
    for table in ("signal_state", "signal_history"):
        assert not {"oil_temp_c", "signals.boost"} & set(_held(table, "rows-a")), table
    with db.tx() as conn:
        assert "oil_temp_c" not in rawdata.read(conn, pk) and transform.read(conn, pk) == {}
        assert conn.execute("SELECT COUNT(*) FROM vehicle_signals WHERE name = 'boost'").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM series_samples WHERE series = 'boost'").fetchone()[0] == 0


def test_another_channel_for_a_row_gives_the_old_one_up_and_a_second_sender_keeps_the_value(client):
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, "rows-a")
    _other, head2 = _plugin(client, vid, "rows-b")
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 80}, headers=head2).status_code == 200
    _save(client, vid, pk, [{"id": "one", "channel": "oil_temp_c"}])
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 91}, headers=head).status_code == 200
    _save(client, vid, pk, [{"id": "one", "channel": "coolant_temp_c"}])
    assert "oil_temp_c" not in _held("signal_state", "rows-a") and "oil_temp_c" in _held("signal_state", "rows-b")
    assert "oil_temp_c" in _live(vid)  # (the other plugin sent it too: the car keeps the value)


def test_a_removed_plugin_leaves_nothing_in_any_table(client):
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, "rows-a")
    _save(client, vid, pk, [{"id": "oil", "channel": "oil_temp_c"}, {"id": "boost"}])
    client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90, "coolant_temp_c": 70}, headers=head)
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"boost": "1", "rows_a.own": "2"}}, headers=head)
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert not {"oil_temp_c", "coolant_temp_c"} & _live(vid)
    with db.tx() as conn:
        for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
            columns = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
            for column, value in (("addon_id", "rows-a"), ("addon_pk", pk)):
                if column in columns and table not in ("traffic_log", "traffic_plugin"):  # (how much data went: kept numbers, no content)
                    assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {column} = ?", (value,)).fetchone()[0] == 0, table
        assert conn.execute("SELECT COUNT(*) FROM vehicle_signals WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0


def test_a_deleted_car_and_a_factory_reset_leave_no_service_folder(client):
    from carassistant import pluginsvc

    vid = create_vehicle(client)
    manifest = {
        "id": "svc-demo",
        "kind": "plugin",
        "name": "Service",
        "version": "1",
        "service": {"entry": "main.py", "routes": [{"prefix": "/s/"}]},
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
    folder = pluginsvc.run_dir("svc-demo", vid)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "session.db").write_text("own data")
    assert client.post(f"/v/{slug(vid)}/delete", follow_redirects=False).status_code == 303
    assert not folder.exists()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.json").write_text('{"password": "x"}')
    assert client.post("/settings/reset", data={"confirm": "RESET"}, follow_redirects=False).status_code == 303
    assert not folder.exists() and pluginsvc.root().is_dir()


def test_an_update_that_drops_a_row_takes_its_value_along(client):
    vid = create_vehicle(client)
    catalog = [{"id": "stays", "label": "A"}, {"id": "dropped_row", "label": "B"}]
    manifest = {
        "id": "upd",
        "kind": "plugin",
        "name": "Upd",
        "version": "1",
        "settings": [{"key": KEY, "type": "items", "catalog": catalog, "fields": []}],
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        for name in ("stays", "dropped_row"):
            conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,'1','2026-01-01')", (vid, name))
        conn.execute(
            "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, 'upd', 'settings', ?, 'line', '2026-01-01')",
            (vid, f"{KEY}.dropped_row.last"),
        )
        manifest["settings"][0]["catalog"] = catalog[:1]
        addons.update_manifest(conn, addons.get(conn, vid, pk), addons.parse_package(json.dumps(manifest).encode()))
        assert [r[0] for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = ?", (vid,))] == ["stays"]
        assert conn.execute("SELECT COUNT(*) FROM plugin_state WHERE addon_id = 'upd'").fetchone()[0] == 0


def test_a_restore_keeps_a_large_package_and_a_long_list(client):
    from carassistant import vehiclebackup

    vid = create_vehicle(client)
    fields = [{"key": "stations", "type": "list", "label": "Stations", "value_max": 400}]
    # near the limit of an upload: the stored form, with every default written out, is larger than the file
    fields += [{"key": f"f{n}", "type": "text", "label": "Ü" * 40, "help": "ä" * 200} for n in range(170)]
    manifest = {"id": "big", "kind": "plugin", "name": "Big", "version": "1", "settings": fields}
    raw = json.dumps(manifest, ensure_ascii=False).encode()
    assert len(raw) < addons.MAX_PACKAGE
    stored = addons.parse_package(raw)
    assert len(json.dumps(stored).encode()) > addons.MAX_PACKAGE
    stations = "\n".join(f"Station {n} | http://radio.example.com/{'x' * 90}/{n}" for n in range(25))
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, stored, source, None)
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"stations": stations}), pk))
    blob = client.post(f"/v/{slug(vid)}/backup.zip", data={"plugins": "1", "settings": "1"}).content
    with db.tx() as conn:
        copy = vehiclebackup.restore(conn, blob, "")
        row = conn.execute("SELECT settings FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = 'big'", (copy,)).fetchone()
        assert row is not None, "the package is missing on the restored car"
        assert json.loads(row["settings"])["stations"] == stations


def _install(vid, manifest):
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    return pk, {"Authorization": f"Bearer {token}"}


def _update(vid, pk, manifest):
    with db.tx() as conn:
        addons.update_manifest(conn, addons.get(conn, vid, pk), addons.parse_package(json.dumps(manifest).encode()))


def _oil_kept(vid, pk, addon_id):
    assert "oil_temp_c" in _live(vid), "the last value of the car is gone"
    for table in ("signal_state", "signal_history", "plugin_state"):
        assert "oil_temp_c" in _held(table, addon_id), table
    with db.tx() as conn:
        assert "oil_temp_c" in rawdata.read(conn, pk)


def _oil_row(row_id, default=True):
    row = {"id": row_id, "label": "Oil", "interface": "oil_temp_c", "default": default}
    return {"settings": [{"key": KEY, "type": "items", "catalog": [row], "fields": []}]}


def test_an_update_that_only_changes_how_a_channel_is_taken_keeps_what_it_delivered(client):
    base = {"kind": "plugin", "name": "Upd", "version": "1"}
    takes = {"claims": ["oil_temp_c"]}
    sends = {"interfaces": [{"direction": "sends", "name": "Values", "fields": ["oil_temp_c"]}]}  # becomes a menu nobody answered yet
    for n, (old, new, held) in enumerate(
        (
            (takes, _oil_row("oil"), ["oil_temp_c"]),  # a fixed claim becomes a default row
            (_oil_row("oil"), _oil_row("engine_oil"), ["oil_temp_c"]),  # that row gets another id
            (_oil_row("oil"), _oil_row("engine_oil", default=False), []),  # ... and is not on from the start
            (takes, sends, []),  # a fixed claim becomes a menu
        )
    ):
        vid = create_vehicle(client, name=f"Car {n}")
        pk, head = _install(vid, {**base, "id": f"upd-{n}", **old})
        assert client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90}, headers=head).status_code == 200
        assert _held("field_claims", pk=pk) == ["oil_temp_c"]
        _update(vid, pk, {**base, "id": f"upd-{n}", **new})
        assert _held("field_claims", pk=pk) == held, n
        _oil_kept(vid, pk, f"upd-{n}")


def test_an_update_that_gives_a_channel_up_takes_its_value_along(client):
    vid = create_vehicle(client)
    base = {"id": "upd", "kind": "plugin", "name": "Upd", "version": "1"}
    pk, head = _install(vid, {**base, "claims": ["oil_temp_c"]})
    client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90}, headers=head)
    _update(vid, pk, base)
    assert _held("field_claims", pk=pk) == [] and "oil_temp_c" not in _live(vid)
    assert "oil_temp_c" not in _held("signal_state", "upd")


def test_a_removed_plugin_keeps_the_chart_of_a_series_named_like_a_channel(client):
    vid = create_vehicle(client)
    catalog = [{"id": "coolant_temp_c", "label": "A"}, {"id": "boost", "label": "B"}]
    manifest = {"id": "upd", "kind": "plugin", "name": "Upd", "version": "1"}
    pk, _head = _install(vid, {**manifest, "settings": [{"key": KEY, "type": "items", "catalog": catalog, "fields": []}]})
    with db.tx() as conn:  # (a series names no sender: another one may post under the official name)
        for series in ("coolant_temp_c", "boost"):
            conn.execute("INSERT INTO series_samples(vehicle_id, series, t, v) VALUES(?,?,1,2.0)", (vid, series))
        addons.remove(conn, addons.get(conn, vid, pk))
        assert [r[0] for r in conn.execute("SELECT series FROM series_samples WHERE vehicle_id = ?", (vid,))] == ["coolant_temp_c"]


def test_a_dropped_row_and_a_removed_plugin_keep_what_another_plugin_sent_under_that_name(client):
    linkmap._seen.clear()  # (the map remembers in memory what was said "a moment ago": every test starts on a fresh database)
    vid = create_vehicle(client)
    catalog = [{"id": "boost", "label": "A"}, {"id": "lean", "label": "B"}]  # listed, never switched on
    base = {"id": "lists-it", "kind": "plugin", "name": "Lists", "version": "1"}
    pk, head = _install(vid, {**base, "settings": [{"key": KEY, "type": "items", "catalog": catalog, "fields": []}]})
    _other, head2 = _install(vid, {"id": "sends-it", "kind": "plugin", "name": "Sends", "version": "1"})
    signals = {"signals": {"boost": "1580", "lean": "1"}}
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json=signals, headers=head2).status_code == 200
    samples = {"samples": [{"series": name, "t": 1_767_000_000, "v": 1.5} for name in ("boost", "lean")]}
    assert client.post(f"/api/v1/vehicles/{vid}/series", json=samples, headers=head2).status_code == 200
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"boost": "7"}}, headers=head).status_code == 200

    def kept():
        with db.tx() as conn:
            found = [r[0] for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name", (vid,))]
            charts = [r[0] for r in conn.execute("SELECT series FROM series_samples WHERE vehicle_id = ? ORDER BY series", (vid,))]
        return found, charts

    both = (["boost", "lean"], ["boost", "lean"])
    _update(vid, pk, {**base, "settings": [{"key": KEY, "type": "items", "catalog": catalog[:1], "fields": []}]})
    assert kept() == both, "an update that drops a row"
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert kept() == both, "the removal of the plugin"
    assert _held("signal_state", "lists-it") == [] and "signals.boost" in _held("signal_state", "sends-it")


def test_a_removed_plugin_keeps_a_value_that_a_script_wrote_later(client):
    from carassistant import connectors

    vid = create_vehicle(client)
    pk, head = _install(vid, {"id": "old-sender", "kind": "plugin", "name": "Old", "version": "1"})
    client.post(f"/api/v1/vehicles/{vid}/data", json={"fuel_level_pct": 40, "oil_temp_c": 90}, headers=head)
    long_ago = "2026-01-01T00:00:00+00:00"
    with db.tx() as conn:  # all of that was long ago ...
        conn.execute("UPDATE signal_state SET last_ts = ? WHERE vehicle_id = ?", (long_ago, vid))
        conn.execute("UPDATE live SET updated = ? WHERE vehicle_id = ?", (long_ago, vid))
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (pk,))
        script = {"Authorization": f"Bearer {connectors.create_token(conn, 'script', vid)}"}
    # ... then a script with a token of its own took the fuel level over
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"fuel_level_pct": 55}, headers=script).status_code == 200
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert "fuel_level" in _live(vid) and "oil_temp_c" not in _live(vid)


def test_a_removed_plugin_takes_the_speed_that_its_own_track_wrote(client):
    vid = create_vehicle(client)
    pk, head = _install(vid, {"id": "tracker", "kind": "plugin", "name": "Tracker", "version": "1"})
    client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 10}, headers=head)
    with db.tx() as conn:  # the field came long ago, the track of the same plugin goes on
        conn.execute("UPDATE signal_state SET last_ts = '2026-01-01T00:00:00+00:00' WHERE vehicle_id = ?", (vid,))
    points = {"points": [{"lat": 50, "lon": 8, "speed_kmh": 33}]}
    assert client.post(f"/api/v1/vehicles/{vid}/track", json=points, headers=head).status_code == 200
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert "speed_kmh" not in _live(vid)


def test_an_update_that_moves_a_fixed_claim_into_an_answered_menu_keeps_what_it_delivered(client):
    vid = create_vehicle(client)
    base = {"id": "upd", "kind": "plugin", "name": "Upd", "version": "1"}

    def menu(*offers):
        return [{"key": "what", "type": "interfaces", "label": "What", "offers": list(offers)}]

    pk, head = _install(vid, {**base, "claims": ["oil_temp_c"], "settings": menu("coolant_temp_c")})
    client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90}, headers=head)
    _update(vid, pk, {**base, "settings": menu("coolant_temp_c", "oil_temp_c")})  # nobody was ever asked about the oil
    assert _held("field_claims", pk=pk) == ["coolant_temp_c"]
    _oil_kept(vid, pk, "upd")
