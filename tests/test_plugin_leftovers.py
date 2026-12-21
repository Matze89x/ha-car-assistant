"""What is removed leaves no trace (signals sent as null, a removed plugin); an output box is written nowhere else."""

import json

from tests.test_web import create_vehicle

from carassistant import addons, connectors, db, linkmap


def test_the_map_and_the_data_points_skip_removed_signals():
    body = {"signals": {"a": None, "b": "2", "c": None}}
    parts = ["", "api", "v1", "vehicles", "1", "signals"]
    assert [n for _, n, _, _ in linkmap.entries("POST", parts, body)] == ["signals.b"]
    assert [n for _, n, _ in connectors.state_entries(["signals"], body)] == ["b"]


def test_an_output_box_is_taken_whole_and_written_nowhere_else(client):
    manifest = {
        "id": "boxed",
        "kind": "plugin",
        "name": "Boxed",
        "version": "1",
        "service": {"entry": "main.py", "routes": [{"prefix": "/b/"}]},
        "settings": [{"key": "listing", "type": "textarea", "readonly": True, "max_length": 60000}],
    }
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    text = "SECRETLINE\n" * 4000
    got = client.put(
        f"/api/v1/vehicles/{vid}/plugin-settings", json={"values": {"listing": text}}, headers={"Authorization": f"Bearer {token}"}
    )
    assert got.status_code == 200, got.text
    with db.tx() as conn:
        assert addons.get(conn, vid, pk)["vals"]["listing"].count("SECRETLINE") == 4000
        for table in ("plugin_state", "signal_state", "signal_history", "vehicle_logs", "traffic_log"):
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (table,)).fetchone():
                assert "SECRETLINE" not in str([tuple(r) for r in conn.execute(f"SELECT * FROM {table}")]), table


def test_removing_a_signal_takes_its_traces_and_only_its_own(client):
    manifest = {"id": "lister", "kind": "plugin", "name": "Lister", "version": "1", "settings": []}
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
        conn.execute(
            "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?,?,?,?,?,?)",
            (vid, "someone-else", "signals", "lister.old", "7", "2026-01-01T00:00:00+00:00"),
        )
    head = {"Authorization": f"Bearer {token}"}

    def send(value):
        got = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"lister.old": value, "lister.kept": "1"}}, headers=head)
        assert got.status_code == 200, got.text

    def left(table):
        with db.tx() as conn:
            return sorted(
                (r["addon_id"], r["name"]) for r in conn.execute(f"SELECT addon_id, name FROM {table} WHERE vehicle_id = ?", (vid,))
            )

    send("5")
    assert ("lister", "signals.lister.old") in left("signal_history") and ("lister", "lister.old") in left("plugin_state")
    send(None)
    for table in ("signal_state", "signal_history"):
        assert ("lister", "signals.lister.old") not in left(table) and ("lister", "signals.lister.kept") in left(table)
    assert ("lister", "lister.old") not in left("plugin_state") and ("someone-else", "lister.old") in left("plugin_state")
    send("5")  # the same value right again: it is new, not "the same a moment ago"
    assert ("lister", "signals.lister.old") in left("signal_history")


def test_the_update_cleans_what_older_versions_left(client):
    vid = create_vehicle(client)
    script = (db.SCHEMA_DIR / "migrations_108.sql").read_text(encoding="utf-8")
    assert script == db.MIGRATIONS[107]
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        addons.add(
            conn,
            vid,
            addons.parse_package(json.dumps({"id": "here", "kind": "plugin", "name": "Here", "version": "1"}).encode()),
            source,
            None,
        )
        conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?, 'here.alive', '1', '2026-01-01')", (vid,))
        for addon, name in (("here", "here.alive"), ("here", "old.removed"), ("gone", "here.alive")):
            conn.execute(
                "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?,?,'signals',?,'','2026-01-01')",
                (vid, addon, name),
            )
            for table, extra in (("signal_history", ""), ("signal_state", ", area, hits")):
                columns = (
                    "vehicle_id, addon_id, direction, name"
                    + extra
                    + (", ts, value" if table == "signal_history" else ", last_ts, last_value")
                )
                marks = "?,?,'set',?" + (",'signals',1" if extra else "") + ",'2026-01-01',''"
                conn.execute(f"INSERT INTO {table}({columns}) VALUES({marks})", (vid, addon, f"signals.{name}"))
        conn.executescript(script)
        for table, name in (
            ("plugin_state", "here.alive"),
            ("signal_state", "signals.here.alive"),
            ("signal_history", "signals.here.alive"),
        ):
            assert [(r["addon_id"], r["name"]) for r in conn.execute(f"SELECT addon_id, name FROM {table}")] == [("here", name)], table
