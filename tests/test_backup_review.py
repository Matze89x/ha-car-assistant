"""Found by a review of the backups (docs/backup.md): access codes that stayed readable in a file without a passphrase, restored notification choices
that told nobody anything, and a *start with this car* that outlived its car."""

import io
import json
import zipfile

import pytest
from tests.test_addons import upload
from tests.test_web import create_vehicle

from carassistant import addons, backup, backupsecrets, config, db, notify, pagemods, userprefs, vehiclebackup

PASSPHRASE = "correct horse battery"
PAGE = {
    "id": "units",
    "title": "Units",
    "item": "Unit",
    "fields": [{"key": "name", "label": "Name", "type": "text", "role": "title"}, {"key": "code", "label": "Code", "type": "secret"}],
}
CODE = "4711-made-up-code"


@pytest.fixture(autouse=True)
def quick_scrypt(monkeypatch):
    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)


def _everything(raw: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        return b"".join(zf.read(n) for n in zf.namelist())


def _car_with_a_code(client, kind: str) -> int:
    vid = create_vehicle(client)
    manifest = {"id": "codes-demo", "kind": kind, "name": "Codes", "version": "1", "pages": [PAGE]}
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        pagemods.add(conn, vid, "codes-demo", PAGE, {"name": "Door", "code": CODE})
    return vid


def _codes(vid) -> list:
    with db.tx() as conn:
        return [json.loads(r["data"]).get("code") for r in conn.execute("SELECT data FROM module_rows WHERE vehicle_id = ?", (vid,))]


@pytest.mark.parametrize(("kind", "removed"), [("plugin", False), ("integration", True), ("plugin", True)])
def test_no_access_code_is_readable_without_a_passphrase(client, monkeypatch, tmp_path, kind, removed):
    """The codes of the pages of a plugin, and the codes in the entries that stay when a package is removed."""
    vid = _car_with_a_code(client, kind)
    if removed:
        with db.tx() as conn:
            addons.remove(conn, addons.list_for(conn, vid)[0])
    with db.tx() as conn:
        car, sealed = vehiclebackup.export(conn, vid), vehiclebackup.export(conn, vid, passphrase=PASSPHRASE)
    system, system_sealed = backup.create(), backup.create(PASSPHRASE)
    for raw in (car, sealed, system, system_sealed):
        assert CODE.encode() not in _everything(raw)

    with db.tx() as conn:  # with the passphrase the code comes back, also in a copy of the car - and stays protected there
        copy = vehiclebackup.restore(conn, sealed, PASSPHRASE)
    assert _codes(copy) == [CODE]
    with db.tx() as conn:
        assert CODE.encode() not in _everything(vehiclebackup.export(conn, copy))
    backup.restore(system)  # the same system opens what it sealed
    assert _codes(vid) == [CODE]

    folder = tmp_path / "new-system"
    folder.mkdir()
    monkeypatch.setenv("CARASSISTANT_DATA", str(folder))
    config.forget_settings()
    db.migrate()
    backup.restore(system_sealed, PASSPHRASE)
    assert _codes(vid) == [CODE]


def test_restored_notification_choices_are_sent(client):
    """A person who has none yet (a new system) gets the choices of the car AND the line the sender goes by."""
    vid = create_vehicle(client)
    with db.tx() as conn:
        uid = conn.execute("INSERT INTO users(username, created_at) VALUES('Driver-One', '2026-01-01')").lastrowid
        notify.save_service(conn, uid, "notify.made_up_phone")
        conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id, events) VALUES(?, ?, '[\"maint_due\"]')", (uid, vid))
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM user_notify")
        conn.execute("DELETE FROM user_notify_vehicle")
        copy = vehiclebackup.restore(conn, raw)
        assert notify.prefs(conn, uid, copy)["events"] == ["maint_due"]
        assert notify.prefs(conn, uid)["events"] == ["alarm"]  # nothing else is switched on by it


def test_a_deleted_car_takes_the_start_choice_with_it(client):
    create_vehicle(client)
    gone = create_vehicle(client, name="Gone Car")
    with db.tx() as conn:
        uid = conn.execute("INSERT INTO users(username, created_at) VALUES('Driver-One', '2026-01-01')").lastrowid
        userprefs.put(conn, uid, "start_car", str(gone))
    client.post(f"/v/{gone}/delete")
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "start_car") is None  # the next car may get this number
