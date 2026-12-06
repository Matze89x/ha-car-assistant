"""The page Documents is gone; its files live in the folder Documents of the explorer (docfiles.py): a paper from before moves there at the next start, with the
title a person gave it, an invoice goes there when it is uploaded, the switch and the place in the bar of the old page go to the group that is left, and the
page Files and the Invoices agree about what is there."""

import io
import json

from tests.test_web import create_vehicle, slug

from carassistant import config, db, docfiles, filestore


def _legacy_paper(conn, vid, name="old-invoice.pdf", data=b"%PDF-old", title="Old invoice", category="invoice", with_file=True):
    """A paper the way versions before the explorer stored it: its file as ``files/<car>/<id><ending>``."""
    doc = conn.execute(
        "INSERT INTO documents(vehicle_id, category, title, filename, mime, size, valid_until, notes) VALUES(?,?,?,?,?,?,?,?)",
        (vid, category, title, name, "application/pdf", len(data), "2027-05-01", "kept in the glove box"),
    ).lastrowid
    folder = config.files_dir() / str(vid)
    folder.mkdir(parents=True, exist_ok=True)
    if with_file:
        (folder / f"{doc}.pdf").write_bytes(data)
    return doc


def _invoice(client, vid, name, data=b"%PDF-1"):
    return client.post(f"/v/{slug(vid)}/invoices", files={"file": (name, data, "application/pdf")}, follow_redirects=False)


def test_a_paper_from_before_moves_into_the_folder_documents_and_nothing_is_copied(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        first = _legacy_paper(
            conn, vid, "scan0001.pdf", b"%PDF-old", title="Insurance policy 2026", category="insurance"
        )  # (a title of its own)
        second = _legacy_paper(
            conn, vid, "old-invoice.pdf", b"%PDF-again", title="old-invoice.pdf"
        )  # (the title is the file name: the name stays)
        third = _legacy_paper(
            conn, vid, "old-invoice.pdf", b"%PDF-more", title="old-invoice.pdf"
        )  # (the same name again: it gets a number)
        lost = _legacy_paper(conn, vid, "gone.pdf", with_file=False)
        assert len(list((config.files_dir() / str(vid)).glob("*.pdf"))) == 3
        assert docfiles.adopt(conn) == 3
        rows = {r["id"]: r for r in conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (vid,))}
        assert rows[lost]["file_id"] is None  # no file at the old place: nothing to move
        folders = conn.execute("SELECT id, name, parent_id FROM file_folders WHERE vehicle_id = ?", (vid,)).fetchall()
        assert [(f["name"], f["parent_id"]) for f in folders] == [("Documents", None)]
        names = sorted(r["name"] for r in conn.execute("SELECT name FROM file_items WHERE folder_id = ?", (folders[0]["id"],)))
        assert names == ["Insurance policy 2026.pdf", "old-invoice (2).pdf", "old-invoice.pdf"]
        assert (
            docfiles.path(vid, rows[first]).read_bytes() == b"%PDF-old" and docfiles.path(vid, rows[second]).read_bytes() == b"%PDF-again"
        )
        assert docfiles.path(vid, rows[third]).read_bytes() == b"%PDF-more"
        assert not list((config.files_dir() / str(vid)).glob("*.pdf"))  # moved, not copied
        assert docfiles.adopt(conn) == 0  # (and a second start has nothing to do)
        kept = conn.execute("SELECT valid_until, notes FROM documents WHERE id = ?", (first,)).fetchone()
        assert (kept["valid_until"], kept["notes"]) == ("2027-05-01", "kept in the glove box")  # nothing of a paper is thrown away


def test_an_invoice_is_a_file_in_the_folder_documents_and_follows_its_folder(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    assert _invoice(client, vid, "garage.pdf").status_code == 303
    with db.tx() as conn:
        paper = conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()
        assert paper["file_id"] and paper["filename"] == "garage.pdf" and paper["sha256"]
        folder = conn.execute("SELECT id, name FROM file_folders WHERE vehicle_id = ?", (vid,)).fetchone()
        assert folder["name"] == "Documents"
    assert (
        "garage.pdf" in client.get(f"{base}/files", params={"d": folder["id"]}).text
    )  # the file is in the folder Documents of the explorer

    client.post(f"{base}/files/rename", data={"sel": f"d{folder['id']}", "name": "Papers"})  # the folder is the person's: another name ...
    _invoice(client, vid, "second.pdf", b"%PDF-2")
    with db.tx() as conn:
        assert [f["name"] for f in conn.execute("SELECT name FROM file_folders WHERE vehicle_id = ?", (vid,))] == [
            "Papers"
        ]  # ... no second Documents


def test_deleting_the_file_in_the_explorer_deletes_the_paper_and_deleting_the_paper_removes_the_file(client):
    """A paper IS its file: whichever of the two is deleted, the other goes with it (owner 2026-12-06: delete completely, not half)."""
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _invoice(client, vid, "a.pdf", b"%PDF-a")
    _invoice(client, vid, "b.pdf", b"%PDF-b")
    _invoice(client, vid, "c.pdf", b"%PDF-c")
    with db.tx() as conn:
        a, b, c = conn.execute("SELECT * FROM documents WHERE vehicle_id = ? ORDER BY id", (vid,)).fetchall()
    client.post(f"{base}/files/delete", data={"sel": f"f{a['file_id']}"})
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM documents WHERE id = ?", (a["id"],)).fetchone() is None  # the paper went with its file
        assert conn.execute("SELECT COUNT(*) FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 2  # the others are untouched
    kept = filestore.path_of(vid, b["file_id"])
    assert kept.is_file()
    client.post(f"{base}/invoices/{b['id']}/delete")
    assert not kept.exists()
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM file_items WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1
        folder = conn.execute("SELECT id FROM file_folders WHERE vehicle_id = ?", (vid,)).fetchone()["id"]
    client.post(f"{base}/files/delete", data={"sel": f"d{folder}"})  # the whole folder Documents: every paper in it goes
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM file_items WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0
    assert not filestore.path_of(vid, c["file_id"]).exists()


def test_a_file_called_documents_at_the_top_does_not_block_the_folder(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tmp, size, digest = filestore.receive(vid, io.BytesIO(b"x"))
        filestore.place(conn, vid, None, "documents", tmp, size, digest)
        assert (
            conn.execute("SELECT name FROM file_folders WHERE id = ?", (docfiles.folder_id(conn, vid),)).fetchone()["name"]
            == "Documents (2)"
        )


def test_the_old_address_leads_to_the_files_and_the_switch_and_the_bar_of_the_old_page_stay(client):
    vid = create_vehicle(client)
    got = client.get(f"/v/{slug(vid)}/docs")
    assert got.status_code == 303 and got.headers["location"].endswith(f"/v/{slug(vid)}/files")
    with (
        db.tx() as conn
    ):  # a car whose Documents were switched off (the manual and the papers were one switch) and that had them in the bar
        conn.execute("INSERT INTO settings(key, value) VALUES(?,?)", (f"modules.off.{vid}", "docs,manual"))
        conn.execute(
            "INSERT INTO settings(key, value) VALUES(?,?)",
            (f"nav.slots.{vid}", json.dumps([{"m": "docs", "i": "docs"}, {"m": "fuel", "i": ""}, {"m": "manual", "i": ""}])),
        )
        docfiles.retire_page(conn)
        assert conn.execute("SELECT value FROM settings WHERE key = ?", (f"modules.off.{vid}",)).fetchone()["value"] == "files,manual"
        slots = json.loads(conn.execute("SELECT value FROM settings WHERE key = ?", (f"nav.slots.{vid}",)).fetchone()["value"])
        assert [d["m"] for d in slots] == ["manual", "fuel"]  # (the entry of the group; not twice)
        docfiles.retire_page(conn)  # safe to run again
        from carassistant import modules

        assert {"manual", "files"} <= modules.disabled(conn, vid)  # the group stays off
