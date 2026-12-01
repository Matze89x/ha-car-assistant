"""The backup of one car carries the files of the page Files (format 3) - with a choice to leave them out - and a restore never takes files it was not given
(vehiclebackup.py)."""

import io
import zipfile

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, docfiles, filestore, vehiclebackup


def _put(conn, vid, folder, name, data):
    tmp, size, digest = filestore.receive(vid, io.BytesIO(data))
    return filestore.place(conn, vid, folder, name, tmp, size, digest)[0]


def _tree(conn, vid):
    """The files of a car as {path: bytes}."""
    out = {}
    for row in conn.execute("SELECT id, folder_id, name FROM file_items WHERE vehicle_id = ?", (vid,)):
        path = "/".join([f["name"] for f in filestore.trail(conn, vid, row["folder_id"])] + [row["name"]])
        out[path] = filestore.path_of(vid, row["id"]).read_bytes()
    return out


@pytest.fixture()
def car(client):
    vid = create_vehicle(client, "Files Car")
    with db.tx() as conn:
        scans = filestore.ensure_path(conn, vid, None, ["Diagnostics", "Scans"])
        _put(conn, vid, scans, "report.txt", b"fine")
        _put(conn, vid, None, "photo.jpg", b"\xff\xd8jpeg")
    return vid


def test_the_files_travel_in_the_backup_and_come_back_in_their_folders(client, car):
    with db.tx() as conn:
        data = vehiclebackup.export(conn, car)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert sum(n.startswith("files/explorer/") for n in zf.namelist()) == 2
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, data)
        assert new != car
        assert _tree(conn, new) == {"Diagnostics/Scans/report.txt": b"fine", "photo.jpg": b"\xff\xd8jpeg"}
        assert _tree(conn, car) == _tree(conn, new)  # (the car it came from is untouched)


def test_a_backup_without_files_has_none_and_a_restore_of_it_leaves_the_files_that_are_there(client, car):
    with db.tx() as conn:
        data = vehiclebackup.export(conn, car, files=False)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert not any(n.startswith("files/explorer/") for n in zf.namelist())
    with db.tx() as conn:
        assert _tree(conn, vehiclebackup.restore(conn, data)) == {}  # (a copy: nothing was given)
        _put(conn, car, None, "later.txt", b"after the backup")
        vehiclebackup.replace(conn, data, car)  # the car gets its data back - and keeps every file it has
        assert set(_tree(conn, car)) == {"Diagnostics/Scans/report.txt", "photo.jpg", "later.txt"}


def test_a_restore_with_files_replaces_the_files_of_the_car(client, car):
    with db.tx() as conn:
        data = vehiclebackup.export(conn, car)
        _put(conn, car, None, "later.txt", b"after the backup")
        vehiclebackup.replace(conn, data, car)
        assert set(_tree(conn, car)) == {"Diagnostics/Scans/report.txt", "photo.jpg"}  # the car is as it was in the backup
        assert not (filestore.root(car) / "later.txt").exists()


def test_a_file_of_an_invoice_comes_back_as_the_file_of_the_invoice(client, car):
    with db.tx() as conn:
        paper = docfiles.add(conn, car, "garage.pdf", b"%PDF-1", category="invoice", title="Garage")
        data = vehiclebackup.export(conn, car)
        new = vehiclebackup.restore(conn, data)
        row = conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (new,)).fetchone()
        assert paper and row["file_id"] and docfiles.path(new, row).read_bytes() == b"%PDF-1"
        assert filestore.item(conn, new, row["file_id"])["name"] == "garage.pdf"  # (its own file, in the folder of the new car)
        assert docfiles.path(car, conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (car,)).fetchone()).is_file()


def test_files_larger_than_a_backup_are_refused_with_a_way_out(client, car, monkeypatch):
    monkeypatch.setattr(vehiclebackup, "MAX_BYTES", vehiclebackup.FILES_ROOM + 3)  # (room for 3 bytes of files)
    with db.tx() as conn:
        with pytest.raises(vehiclebackup.VehicleBackupError) as refused:
            vehiclebackup.export(conn, car)
        assert str(refused.value) == "err.vb_files_big"
        assert vehiclebackup.export(conn, car, files=False)  # without the files it is a small backup
    got = client.post(f"/v/{slug(car)}/backup.zip", data={"files": "1"})  # the page says what to do instead of an error page
    assert got.status_code == 303 and "err.vb_files_big" in got.headers["location"]
    assert client.post(f"/v/{slug(car)}/backup.zip", data={"files": "0"}).status_code == 200


def test_a_restore_that_would_take_files_without_a_copy_of_them_is_refused(client, car, monkeypatch):
    with db.tx() as conn:
        data = vehiclebackup.export(conn, car)
    monkeypatch.setattr(vehiclebackup, "MAX_BYTES", vehiclebackup.FILES_ROOM + 3)
    with db.tx() as conn, pytest.raises(vehiclebackup.VehicleBackupError):
        vehiclebackup.replace(conn, data, car)  # the safety copy cannot hold the files that would be replaced
    with db.tx() as conn:
        assert set(_tree(conn, car)) == {"Diagnostics/Scans/report.txt", "photo.jpg"}  # nothing was touched
