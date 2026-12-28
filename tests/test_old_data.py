"""Old data: what an older backup carries in a shape the app no longer has, and what a deleted car or person left behind (migration 115)."""

import io
import json
import zipfile
from pathlib import Path

import pytest
from tests.test_nothing_left_behind import PREFIXES, PREFIXES_AT_74
from tests.test_web import create_vehicle, slug

from carassistant import accounts, addons, db, ha_legacy, habridge, mcp, notify, vehiclebackup

GOLDEN = Path(__file__).parent / "fixtures" / "backups"


def _with(data: bytes, change) -> bytes:
    """A copy of a backup file with its data changed by ``change``."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(out, "w") as new:
        doc = json.loads(old.read("vehicle.json"))
        change(doc)
        for name in old.namelist():
            new.writestr(name, json.dumps(doc) if name == "vehicle.json" else old.read(name))
    return out.getvalue()


def _export(vid: int) -> bytes:
    with db.tx() as conn:
        return vehiclebackup.export(conn, vid)


def _restore(data: bytes) -> int:
    with db.tx() as conn:
        return vehiclebackup.restore(conn, data)


def _update() -> None:
    """Migration 115, on the data put into the database just before."""
    script = (db.SCHEMA_DIR / "migrations_115.sql").read_text(encoding="utf-8")
    assert db.MIGRATIONS[114] == script  # (it is the 115th)
    with db.tx() as conn:
        conn.executescript(script)


# ------------------------------------------------------------------ tyre fields that are gone


def _tyres(vid: int) -> dict:
    with db.tx() as conn:
        return {r["name"]: (r["notes"], r["dot"], r["rear_name"]) for r in conn.execute("SELECT * FROM tires WHERE vehicle_id = ?", (vid,))}


@pytest.mark.parametrize("n", [1, 2, 3])
def test_the_tyre_fields_of_an_old_backup_go_into_the_notes(client, n):
    def own_note(doc):
        next(t for t in doc["tables"]["tires"] if t["name"] == "Winter set")["notes"] = "7 mm left"

    data = (GOLDEN / f"vehicle-format{n}.zip").read_bytes()
    facts = json.loads((GOLDEN / f"expected-format{n}.json").read_text(encoding="utf-8"))
    with db.tx() as conn:
        vid = vehiclebackup.restore(conn, _with(data, own_note), facts.get("passphrase", ""))
    tyres = _tyres(vid)
    assert tyres["Summer set"] == ("Rear: Rear axle: wider tyre\nDOT 2423", None, None)  # as migration 54 wrote it
    assert tyres["Winter set"] == ("DOT 3921\n7 mm left", None, None)
    assert tyres["All-season set"] == ("DOT 1224", None, None)


def test_the_update_moves_tyre_fields_an_earlier_restore_brought_back(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO tires(vehicle_id, name, season, dot, rear_name, notes) VALUES(?, 'Old', 'summer', '2423', 'wide', 'x')", (vid,)
        )
        conn.execute("INSERT INTO tires(vehicle_id, name, season, notes) VALUES(?, 'New', 'winter', 'kept as it is')", (vid,))
    _update()
    assert _tyres(vid) == {"Old": ("Rear: wide\nDOT 2423\nx", None, None), "New": ("kept as it is", None, None)}


# ------------------------------------------------------------------ charges of deleted fill-up entries


def test_an_old_backup_does_not_bring_back_the_charge_of_a_deleted_entry(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        entry = conn.execute("INSERT INTO fuel(vehicle_id, date, amount) VALUES(?, '2026-05-01', 30)", (vid,)).lastrowid
        for started, fuel_id in (("2026-05-01T08:00:00", entry), ("2026-05-02T08:00:00", None), ("2026-05-03T08:00:00", entry)):
            conn.execute("INSERT INTO charge_sessions(vehicle_id, started, fuel_id) VALUES(?,?,?)", (vid, started, fuel_id))

    def deleted_entry(doc):  # what a backup from before migration 87 can hold: a charge naming an entry that is not there
        doc["tables"]["charge_sessions"][2]["fuel_id"] = 987654

    new = _restore(_with(_export(vid), deleted_entry))
    with db.tx() as conn:
        fuel = conn.execute("SELECT id FROM fuel WHERE vehicle_id = ?", (new,)).fetchone()["id"]
        charges = [
            tuple(r) for r in conn.execute("SELECT started, fuel_id FROM charge_sessions WHERE vehicle_id = ? ORDER BY started", (new,))
        ]
    assert charges == [("2026-05-01T08:00:00", fuel), ("2026-05-02T08:00:00", None)]  # the linked one and the one entered by hand


# ------------------------------------------------------------------ what was already told


def _told(*keys: str) -> None:
    with db.tx() as conn:
        conn.executemany("INSERT INTO notify_state(key, last_sent) VALUES(?, '2026-11-01T00:00:00+00:00')", [(k,) for k in keys])


def _marks() -> set[str]:
    with db.tx() as conn:
        return {r["key"] for r in conn.execute("SELECT key FROM notify_state")}


def _car_marks(vid: int) -> list[str]:
    return [
        f"u1:trip:{vid}:429",
        f"ha:alarm:{vid}",
        f"u1:open:{vid}",
        f"u1:car:{vid}:a text: with colons",
        f"u12:maint:{vid}:3:2026-12-01/:soon",
        f"ha:energy:{vid}:low",
    ]


def test_deleting_a_car_takes_what_was_told_about_it_along(client):
    keep = create_vehicle(client, "Keeper")
    gone = create_vehicle(client, "Gone")
    others = [*_car_marks(keep), f"u1:trip:{keep}:{gone}", f"u1:upd:{gone}:1.2", "u1:upd:some-plugin:2.0"]
    _told(*_car_marks(gone), *others)
    assert client.post(f"/v/{gone}/delete").status_code == 303
    assert _marks() == set(others)
    fresh = create_vehicle(client, "Fresh")
    assert fresh == gone  # (the number is given again)
    with db.tx() as conn:
        assert not notify._energy_fired(conn, 0, fresh)  # the new car has not been told about yet


def test_deleting_a_person_takes_what_they_were_told_along(client):
    create_vehicle(client)
    with db.tx() as conn:
        uid = accounts.create_user(conn, "alice", "correct horse battery staple", admin=False)
    others = [f"u{uid}0:open:1", "ha:open:1"]
    _told(f"u{uid}:open:1", f"u{uid}:upd:some-plugin:2.0", *others)
    with db.tx() as conn:
        accounts.delete_user(conn, uid, None)
    assert _marks() == set(others)


def test_the_update_removes_what_was_told_about_cars_and_people_that_are_gone(client):
    car = create_vehicle(client, "Stays")
    with db.tx() as conn:
        uid = accounts.create_user(conn, "carol", "yet another long passphrase", admin=False)
    stays = [
        f"u{uid}:trip:{car}:990",
        f"ha:alarm:{car}",
        f"u{uid}:car:{car}:code: 990",
        f"u{uid}:tyres:{car}:front,rear",
        f"u{uid}:upd:some-plugin:990",
        "u0:open:" + str(car),
        "a key of another shape",
    ]
    goes = ["ha:alarm:990", "ha:trip:990:1", f"u{uid}:car:990:a: b", f"u990:open:{car}", "u990:upd:some-plugin:2.0"]
    _told(*stays, *goes)
    _update()
    assert _marks() == set(stays)


# ------------------------------------------------------------------ settings of cars that are gone


def test_the_update_removes_the_settings_of_cars_that_are_gone(client):
    car = create_vehicle(client, "Stays")
    since_115 = (
        "driver_default",
        "category_default",
        "demo.drivers",
    )  # (came after migration 115: taken along by a delete from their first day, nothing to clean up)
    later = [p for p in PREFIXES if p not in (*PREFIXES_AT_74, *since_115)]  # (the keys that came after migration 74)
    script = (db.SCHEMA_DIR / "migrations_115.sql").read_text(encoding="utf-8")
    for prefix in later:
        assert f"'{prefix}.[0-9]*'" in script, prefix
    with db.tx() as conn:
        for vid in (car, 990):
            for prefix in PREFIXES:
                db.set_setting(conn, f"{prefix}.{vid}", "x")
            db.set_setting(conn, f"batchseq.{vid}.7.plugin", "x")
        db.set_setting(conn, "ui.page_size", "10")
        before = {r["key"] for r in conn.execute("SELECT key FROM settings")}
    _update()
    with db.tx() as conn:
        after = {r["key"] for r in conn.execute("SELECT key FROM settings")}
    assert before - after == {f"{p}.990" for p in later} | {"batchseq.990.7.plugin"}


# ------------------------------------------------------------------ documents over MCP


def test_the_document_list_shows_what_can_be_written(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO documents(vehicle_id, category, title, filename, doc_date, valid_until, notes) "
            "VALUES(?, 'insurance', 'Policy', 'policy.pdf', '2026-01-05', '2027-01-04', 'paid yearly')",
            (vid,),
        )
        doc = mcp.t_list_documents(conn, {"vehicle": slug(vid)})[0]
    assert (doc["doc_date"], doc["valid_until"], doc["notes"]) == ("2026-01-05", "2027-01-04", "paid yearly")
    assert doc["title"] == "Policy" and "extract" not in doc


# ------------------------------------------------------------------ the Home Assistant entities of an old backup


def _old_car(client, with_plugin: bool) -> bytes:
    """The backup of a car that still has two of the four old entities (and, ``with_plugin``, the Home Assistant plugin with one binding)."""
    vid = create_vehicle(client, "Old car")
    with db.tx() as conn:
        if with_plugin:
            manifest = {"id": "home-assistant", "kind": "plugin", "name": "Home Assistant", "version": "1", "settings": []}
            manifest["bridge"] = {"type": "home_assistant"}
            pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
            conn.execute("INSERT INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?, 'odometer_km', 'sensor.bound', '{}')", (pk,))
        conn.execute("UPDATE vehicles SET bind_odometer = 'sensor.car_odo', bind_range = 'sensor.car_range' WHERE id = ?", (vid,))
    return _export(vid)


def test_the_entities_of_an_old_backup_are_taken_over_at_once(client):
    new = _restore(_old_car(client, with_plugin=False))
    with db.tx() as conn:
        assert [entity for _label, entity in ha_legacy.pending(conn, new)] == ["sensor.car_odo", "sensor.car_range"]
        car = conn.execute("SELECT bind_odometer, bind_range FROM vehicles WHERE id = ?", (new,)).fetchone()
    assert tuple(car) == (None, None)


def test_the_entities_of_an_old_backup_become_bindings_of_the_restored_plugin(client):
    new = _restore(_old_car(client, with_plugin=True))
    with db.tx() as conn:
        pk = conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ?", (new,)).fetchone()["id"]
        bound = {slot: b["entity"] for slot, b in habridge.bindings(conn, pk).items()}
        held = {r["field"] for r in conn.execute("SELECT field FROM field_claims WHERE addon_pk = ?", (pk,))}
        assert ha_legacy.pending(conn, new) == []
    assert bound == {"odometer_km": "sensor.bound", "range_km": "sensor.car_range"}  # what the file had bound wins
    assert "range_km" in held
