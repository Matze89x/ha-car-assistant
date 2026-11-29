"""A backup can be restored from a FILE as well as from bytes (carassistant/zipsource.py): an upload that the web server keeps on disk is read member by member,
so that a backup of 300 MB does not need 300 MB of memory on top of everything else."""

import zipfile

import pytest
from tests.test_web import create_vehicle

from carassistant import backup, config, db, vehiclebackup, zipsource


def test_a_source_is_bytes_a_path_or_a_file(tmp_path):
    raw = b"x" * 1000
    path = tmp_path / "a.bin"
    path.write_bytes(raw)
    with path.open("rb") as handle:
        handle.seek(10)
        assert zipsource.size_of(raw) == zipsource.size_of(path) == zipsource.size_of(str(path)) == zipsource.size_of(handle) == 1000
        assert handle.tell() == 10  # (asking for the size does not move the reader)
    kept = tmp_path / "kept.bin"
    with path.open("rb") as handle:
        handle.seek(500)
        zipsource.keep(handle, kept)  # the whole file, from its start
    assert kept.read_bytes() == raw
    zipsource.keep(raw, tmp_path / "b.bin")
    zipsource.keep(path, tmp_path / "c.bin")
    assert (tmp_path / "b.bin").read_bytes() == (tmp_path / "c.bin").read_bytes() == raw
    with pytest.raises(zipfile.BadZipFile):
        zipsource.open_zip(raw)


def test_a_system_backup_is_restored_from_a_file_like_from_bytes(client, tmp_path):
    create_vehicle(client, "Kept")
    raw = backup.create()
    path = tmp_path / "backup.zip"
    path.write_bytes(raw)
    create_vehicle(client, "Added later")
    with path.open("rb") as handle:
        assert backup.secrets_state(handle) == "none"
        backup.restore(handle)
    with db.tx() as conn:
        assert {r["name"] for r in conn.execute("SELECT name FROM vehicles")} == {"Kept"}
    create_vehicle(client, "Added again")
    backup.restore(path)  # a path works as well
    with db.tx() as conn:
        assert {r["name"] for r in conn.execute("SELECT name FROM vehicles")} == {"Kept"}


def test_a_vehicle_backup_is_read_and_restored_from_a_file_like_from_bytes(client, tmp_path):
    vid = create_vehicle(client, "Travelling")
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
    path = tmp_path / "car.zip"
    path.write_bytes(raw)
    with path.open("rb") as handle, db.tx() as conn:
        data, zf = vehiclebackup.read(handle)
        zf.close()
        assert data["vehicle"]["name"] == "Travelling"
        copy = vehiclebackup.restore(conn, handle)  # the same open file again: nothing was left behind in it
        assert copy != vid
    with db.tx() as conn:
        again = vehiclebackup.restore(conn, path)
        assert again not in (vid, copy)


def test_a_backup_that_is_too_large_is_told_so_whatever_it_is_given_as(client, tmp_path, monkeypatch):
    create_vehicle(client)
    raw = backup.create()
    path = tmp_path / "backup.zip"
    path.write_bytes(raw)
    monkeypatch.setattr(backup, "MAX_RESTORE_BYTES", len(raw) - 1)
    for source in (raw, path):
        with pytest.raises(backup.BackupError, match=r"err\.backup_big"):
            backup.restore(source)
    with path.open("rb") as handle, pytest.raises(backup.BackupError, match=r"err\.backup_big"):
        backup.restore(handle)


def test_the_upload_handlers_hand_over_the_file_on_disk_they_never_read_all_of_it_into_memory(client, monkeypatch):
    """Both restores (the system and the car) used to ``await upload.read(...)``: the whole upload as one block of bytes. Now the file is read member by member -
    here reading the upload as a whole is made impossible, and both restores must still work."""
    from starlette.datastructures import UploadFile

    vid = create_vehicle(client, "Kept")
    with db.tx() as conn:
        car_backup = vehiclebackup.export(conn, vid)
    system_backup = backup.create()

    async def never(self, size=-1):
        raise AssertionError("the whole upload was read into memory")

    monkeypatch.setattr(UploadFile, "read", never)
    create_vehicle(client, "Added later")
    r = client.post(
        "/settings/restore", files={"backup": ("system.zip", system_backup, "application/zip")}, data={"confirm": "1", "no_secrets": "1"}
    )
    assert r.status_code == 303
    with db.tx() as conn:
        assert {row["name"] for row in conn.execute("SELECT name FROM vehicles")} == {"Kept"}  # the system backup was restored
    r = client.post("/vehicles/restore", files={"backup": ("car.zip", car_backup, "application/zip")})
    assert (
        r.status_code == 200 and 'name="token"' in r.text
    )  # the car is here already: the page asks what to do, the file waits on disk for the answer
    assert list((config.data_dir() / "pending").glob("restore-*.zip")) or list(config.data_dir().rglob("restore-*.zip"))
