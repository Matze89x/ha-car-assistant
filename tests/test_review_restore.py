"""Restores that lost something without a word: the history of a car backup of 0.9.1 made without the plugins, the secrets of a system backup that another system
cannot open, and the notification defaults of a person whose choice for one car is restored."""

import io
import json
import zipfile

import pytest
from tests.test_backup_car_gaps import _export, _history, _install, _kept, _restored
from tests.test_vehicle_backup import _car, _restore

from carassistant import addons, backup, backupsecrets, config, db, notify, push, rowsio, vault, vehiclebackup

PASSPHRASE = "correct horse battery"


# ------------------------------------------------------------------------------------------------ the history of an older car backup


def _as_0_9_1(data: bytes) -> bytes:
    """A backup without the plugins as 0.9.1 wrote it: no ``history_addons`` that names the packages of its history."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        members = {name: zf.read(name) for name in zf.namelist()}
    doc = json.loads(members["vehicle.json"])
    del doc["history_addons"]
    members["vehicle.json"] = json.dumps(doc).encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zf:
        for name, raw in members.items():
            zf.writestr(name, raw)
    return out.getvalue()


def test_a_backup_of_0_9_1_without_the_plugins_keeps_its_history(client):
    vid = _car(client)["id"]
    _install(vid, settings={"mode": "secret-mode"})
    _history(vid)
    data = _as_0_9_1(_export(vid, parts=frozenset({"history", "settings"})))
    copy = _restored(data)  # a new car (or a new system): nothing there names the package
    assert _kept(copy) == [1, 1, 1]
    with db.tx() as conn:
        item = addons.list_for(conn, copy)[0]
        assert item["addon_id"] == "sim-plugin" and item["missing"] and item["vals"] == {} and item["token_id"] is None
        conn.execute("DELETE FROM vehicle_addons WHERE vehicle_id = ?", (vid,))  # a replace into a car without the package
    assert _restore(client, data, "replace").status_code == 303
    assert _kept(vid) == [1, 1, 1]


# ------------------------------------------------------------------------------------------------ secrets of a system backup


def _sql(statement, *secrets):
    with db.tx() as conn:
        assert conn.execute(statement, tuple(vault.encrypt(s) for s in secrets)).rowcount


SECRETS = {
    "kept token": lambda vid: _sql("INSERT INTO api_tokens(name, token_hash, token_enc, created_at) VALUES('t', 'h', ?, '')", "made-up"),
    "key of a source": lambda vid: _sql("UPDATE sources SET token = ?", "made-up"),
    "login with an account": lambda vid: _sql(
        "INSERT INTO connections(plugin, step, secret, state, error, updated) VALUES('p', 's', ?, 'ok', '', '2026-01-01')", "{}"
    ),
    "sealed setting": lambda vid: _sql("INSERT INTO settings(key, value) VALUES('int.mqtt.password', ?)", "made-up"),
    "password of a plugin": lambda vid: _install(vid, settings={"mode": "eco", "account_pw": vault.encrypt("made-up")}),
}


def _other_system():
    """Another secret.key: what the old one sealed cannot be opened."""
    (config.data_dir() / "secret.key").unlink(missing_ok=True)
    vault._fernet = vault._path = None


@pytest.mark.parametrize("kind", list(SECRETS))
def test_a_system_restore_says_when_a_secret_cannot_be_read(client, monkeypatch, kind):
    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)
    SECRETS[kind](_car(client)["id"])
    plain, sealed = backup.create(), backup.create(PASSPHRASE)
    assert backup.restore(plain) is False  # this system opens what it sealed
    _other_system()
    assert backup.restore(sealed, PASSPHRASE) is False  # the block brought it along
    _other_system()
    assert backup.restore(plain) is True


def test_the_push_key_without_a_phone_is_nothing_to_set_up_again(client):
    with db.tx() as conn:
        push.public_key(conn)
    plain = backup.create()
    _other_system()
    assert backup.restore(plain) is False


# ------------------------------------------------------------------------------------------------ the notification defaults


def test_a_restored_choice_for_one_car_leaves_the_defaults_for_the_rest(client):
    vid = _car(client)["id"]
    with db.tx() as conn:
        uid = conn.execute("INSERT INTO users(username, created_at) VALUES('Driver-One', '2026-01-01')").lastrowid
        conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id, events) VALUES(?, ?, '[\"maint_due\"]')", (uid, vid))
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM user_notify_vehicle")
        copy = vehiclebackup.restore(conn, raw)
        assert notify.prefs(conn, uid, copy)["events"] == ["maint_due"]
        assert notify.prefs(conn, uid)["events"] == ["alarm"]  # as before the restore: on by default
        conn.execute("UPDATE user_notify SET events = '[]' WHERE user_id = ?", (uid,))  # a choice of their own ...
        vehiclebackup.restore(conn, raw)
        assert notify.prefs(conn, uid)["events"] == []  # ... is not touched


def test_an_integration_installed_over_a_bare_place_is_a_new_install(client):
    vid = _car(client)["id"]
    row = {"id": "coolant_temp_c", "label": "Coolant", "default": True, "fields": [{"key": "scale", "type": "text", "label": "Scale"}]}
    manifest = {
        "id": "sim-integration",
        "kind": "integration",
        "name": "Sim",
        "version": "1",
        "settings": [{"key": "values", "type": "items", "label": "Values", "catalog": [row]}],
    }
    with db.tx() as conn:  # the place a 0.9.1 file leaves: it cannot say what kind the package was
        addons.restore_all(conn, vid, [{"addon_id": "sim-integration", "bare": True}], {})
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        item = addons.get(conn, vid, pk)
    assert item["kind"] == "integration"
    assert "coolant_temp_c" in {r["id"] for r in rowsio.rows(item)}  # its default row is on, as with a fresh install


def test_a_car_backup_from_before_the_alarm_message_gets_it_switched_on_once(client):
    vid = _car(client)["id"]
    with db.tx() as conn:
        uid = conn.execute("INSERT INTO users(username, created_at) VALUES('Driver-Two', '2026-01-01')").lastrowid
        conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id, events) VALUES(?, ?, '[\"maint_due\"]')", (uid, vid))
        raw = vehiclebackup.export(conn, vid)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        members = {name: zf.read(name) for name in zf.namelist()}
    doc = json.loads(members["vehicle.json"])
    del doc["people"]["v"]  # as 0.9.1 wrote it
    members["vehicle.json"] = json.dumps(doc).encode()
    old = io.BytesIO()
    with zipfile.ZipFile(old, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    with db.tx() as conn:
        conn.execute("DELETE FROM user_notify_vehicle")
        copy = vehiclebackup.restore(conn, old.getvalue())
        assert notify.prefs(conn, uid, copy)["events"] == ["maint_due", "alarm"]


def test_a_bare_place_that_is_backed_up_again_is_still_a_new_install(client):
    vid = _car(client)["id"]
    row = {"id": "coolant_temp_c", "label": "Coolant", "default": True, "fields": [{"key": "scale", "type": "text", "label": "Scale"}]}
    manifest = {
        "id": "sim-again",
        "kind": "plugin",
        "name": "Sim",
        "version": "1",
        "settings": [{"key": "values", "type": "items", "label": "Values", "catalog": [row]}],
    }
    with db.tx() as conn:
        addons.restore_all(conn, vid, [{"addon_id": "sim-again", "bare": True}], {})
        copy = vehiclebackup.restore(conn, vehiclebackup.export(conn, vid))
        assert addons.list_for(conn, copy)[0]["missing"]
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, copy, addons.parse_package(json.dumps(manifest).encode()), source, None)
        item = addons.get(conn, copy, pk)
    assert "coolant_temp_c" in {r["id"] for r in rowsio.rows(item)}
