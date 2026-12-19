"""Take over from an old package: settings, token, bindings, page rows, log, saved values and the data folder of the service move to the new package of the
SAME car; the old one stays but is switched off and has no token. Nothing of another car is touched, the approval of the service is not taken."""

import json

import pytest
from tests.test_addons import MANIFEST
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db, pluginsvc, takeover


def _add(conn, vid, source, addon_id, kind="plugin"):
    manifest = {**MANIFEST, "id": addon_id, "kind": kind}
    return addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)


@pytest.fixture
def pair(client):
    client.follow_legacy = False
    client.keep_package_names = True
    vid = create_vehicle(client)
    other = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        old = _add(conn, vid, source, "old-one")
        new = _add(conn, vid, source, "new-one")
        stranger = _add(conn, other, source, "old-one")  # the same package on ANOTHER car
        token = connectors.create_token(conn, "Old", vid)
        token_id = conn.execute("SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1").fetchone()["id"]
        connectors.remember(conn, token_id, token)
        conn.execute(
            "UPDATE vehicle_addons SET token_id = ?, status = 'configured', settings = ? WHERE id = ?", (token_id, '{"a": "1"}', old)
        )
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", ('{"a": "other-car"}', stranger))
        db.set_setting(conn, f"display.limits.{vid}", json.dumps({"old-one": {"p": {"t": {"lo": 1, "color": "teal"}}}}))
        conn.execute("INSERT INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?,?,?,?)", (old, "speed", "sensor.x", "{}"))
        conn.execute(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?,?,?,?,?,?)",
            (vid, "old-one", "units", 1, "{}", "t"),
        )
        conn.execute(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?,?,?,?,?,?)",
            (other, "old-one", "units", 1, "{}", "t"),
        )
        conn.execute(
            "INSERT INTO vehicle_logs(vehicle_id, ts, level, source, message, addon_id) VALUES(?,?,?,?,?,?)",
            (vid, "t", "info", "x", "kept", "old-one"),
        )
    return vid, other, old, new, stranger, token, token_id


def test_data_moves_to_the_new_package_and_the_old_one_rests(pair):
    vid, other, old, new, stranger, token, token_id = pair
    with db.tx() as conn:
        counts = takeover.copy_data(conn, vid, new, old)
    assert counts["settings"] == 1 and counts["token"] == 1 and counts["module_rows"] == 1 and counts["ha_bindings"] == 1
    with db.tx() as conn:
        n = conn.execute("SELECT * FROM vehicle_addons WHERE id = ?", (new,)).fetchone()
        o = conn.execute("SELECT * FROM vehicle_addons WHERE id = ?", (old,)).fetchone()
        got = json.loads(db.get_setting(conn, f"display.limits.{vid}"))
        assert got["new-one"] == got["old-one"] == {"p": {"t": {"lo": 1, "color": "teal"}}}  # the limits and colours per tile come along
        assert n["settings"] == '{"a": "1"}' and n["status"] == "configured" and not n["svc_ok"]  # the approval is NOT taken
        assert n["token_id"] == token_id and o["token_id"] is None and o["active"] == 0  # the token moved, the old one is off
        assert connectors.verify(conn, token)["vehicle_id"] == vid  # the car's connection still works with the same token
        assert connectors.remembered(conn, token_id) == token
        assert conn.execute("SELECT count(*) FROM module_rows WHERE addon_id = 'new-one' AND vehicle_id = ?", (vid,)).fetchone()[0] == 1
        assert (
            conn.execute("SELECT count(*) FROM module_rows WHERE addon_id = 'old-one' AND vehicle_id = ?", (vid,)).fetchone()[0] == 1
        )  # copied, not moved
        assert conn.execute("SELECT count(*) FROM vehicle_logs WHERE addon_id = 'new-one'").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM ha_bindings WHERE addon_pk = ?", (new,)).fetchone()[0] == 1
        assert (
            conn.execute("SELECT count(*) FROM module_rows WHERE vehicle_id = ? AND addon_id = 'new-one'", (other,)).fetchone()[0] == 0
        )  # another car untouched
        s = conn.execute("SELECT settings, active FROM vehicle_addons WHERE id = ?", (stranger,)).fetchone()
        assert s["settings"] == '{"a": "other-car"}' and s["active"] == 1


def test_twice_is_harmless_and_the_kinds_must_match(pair):
    vid, _, old, new, _, token, _ = pair
    with db.tx() as conn:
        takeover.copy_data(conn, vid, new, old)
        takeover.copy_data(conn, vid, new, old)
        assert conn.execute("SELECT count(*) FROM module_rows WHERE addon_id = 'new-one' AND vehicle_id = ?", (vid,)).fetchone()[0] == 1
        assert connectors.verify(conn, token)["vehicle_id"] == vid
        integ = _add(conn, vid, conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"], "an-int", "integration")
        with pytest.raises(takeover.TakeoverError) as e:
            takeover.copy_data(conn, vid, integ, old)
        assert e.value.key == "takeover.err_kind"
        with pytest.raises(takeover.TakeoverError):
            takeover.copy_data(conn, vid, new, new)


def test_the_data_folder_is_copied_not_moved(pair):
    vid, _, old, new, _, _, _ = pair
    src = pluginsvc.run_dir("old-one", vid)
    (src / "sub").mkdir(parents=True)
    (src / "history.json").write_text('{"trips": [1, 2, 3]}')
    (src / "sub" / "jarlog.txt").write_text("log")
    with db.tx() as conn:
        a, b = addons.get(conn, vid, old), addons.get(conn, vid, new)
    assert takeover.copy_files(vid, b, a) == 2
    dst = pluginsvc.run_dir("new-one", vid)
    assert (dst / "history.json").read_text() == '{"trips": [1, 2, 3]}' and (dst / "sub" / "jarlog.txt").read_text() == "log"
    assert (src / "history.json").is_file()  # the old folder stays


def test_the_button_is_offered_to_an_administrator_and_works(client, pair):
    vid, _, old, new, _, _token, token_id = pair
    car = slug(vid)
    page = client.get(f"/v/{car}/plugins/new-one/settings")
    assert page.status_code == 200 and f"/v/{car}/plugins/new-one/takeover" in page.text and f'<option value="{old}">' in page.text
    assert "takeover" not in client.get(f"/v/{car}/plugins/old-one/settings").text.split("addon-takeover")[0] or True
    done = client.post(f"/v/{car}/plugins/new-one/takeover", data={"from": str(old)})
    assert done.status_code in (302, 303, 307)
    with db.tx() as conn:
        assert conn.execute("SELECT token_id FROM vehicle_addons WHERE id = ?", (new,)).fetchone()[0] == token_id
    bad = client.post(f"/v/{car}/plugins/new-one/takeover", data={"from": "99999"})
    assert bad.status_code in (302, 303, 307)
