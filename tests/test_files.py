"""The page Files, an explorer of the car's files (filestore.py, files_web.py): clean names, the tree (new folder, rename, move, delete), what the browser may
show and what it may only download, the zip, and that one car never reaches the files of another."""

import io
import zipfile

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import config, db, filestore
from carassistant.filestore import FileError


def put(conn, vid, name, data=b"x", folder=None):
    """A file the way an upload makes it: bytes received, then entered in a folder."""
    tmp, size, digest = filestore.receive(vid, io.BytesIO(data))
    return filestore.place(conn, vid, folder, name, tmp, size, digest)


# ------------------------------------------------------------------ names


def test_a_name_is_clean_wherever_it_lands():
    assert filestore.clean_name('a/b\\c:d*e?f"g<h>i|j.txt') == "a_b_c_d_e_f_g_h_i_j.txt"
    assert filestore.clean_name("..") == "file" and filestore.clean_name(" . ", "x") == "x"
    assert filestore.clean_name("‮gnp.exe") == "gnp.exe"  # the sign that turns a name round is dropped
    assert filestore.clean_name("bad\x00name\n.txt") == "badname.txt"
    long = filestore.clean_name("x" * 400 + ".log")
    assert len(long) <= filestore.MAX_NAME and long.endswith(".log")  # the ending survives the cut
    assert filestore.clean_name("Übersicht (2026).pdf") == "Übersicht (2026).pdf"  # no sign of a language is lost


def test_the_same_name_gets_a_number_not_an_overwrite(env, conn, vehicle):
    first, name1 = put(conn, vehicle, "log.csv", b"one")
    second, name2 = put(conn, vehicle, "LOG.csv", b"two")  # (upper and lower case are the same name)
    _third, name3 = put(conn, vehicle, "log.csv", b"three")
    assert (name1, name2, name3) == ("log.csv", "LOG (2).csv", "log (3).csv")
    assert filestore.path_of(vehicle, first).read_bytes() == b"one" and filestore.path_of(vehicle, second).read_bytes() == b"two"


# ------------------------------------------------------------------ the tree


def test_folders_rename_move_and_delete(env, conn, vehicle):
    photos = filestore.create_folder(conn, vehicle, None, "Photos")
    year = filestore.create_folder(conn, vehicle, photos, "2026")
    with pytest.raises(FileError) as taken:
        filestore.create_folder(conn, vehicle, None, "photos")
    assert taken.value.key == "files.err_taken"
    with pytest.raises(FileError) as empty:
        filestore.create_folder(conn, vehicle, None, " .. ")
    assert empty.value.key == "files.err_name"
    a, _ = put(conn, vehicle, "a.jpg", b"A", year)
    b, _ = put(conn, vehicle, "b.jpg", b"B", photos)

    assert filestore.rename(conn, vehicle, f"f{a}", "front/left.jpg") == "front_left.jpg"  # (a clean name, not a path)
    put(conn, vehicle, "other.jpg", b"O", photos)
    with pytest.raises(FileError) as clash:
        filestore.rename(conn, vehicle, f"f{b}", "OTHER.jpg")
    assert clash.value.key == "files.err_taken"

    with pytest.raises(FileError) as itself:  # a folder never goes into itself or below itself
        filestore.move(conn, vehicle, [f"d{photos}"], year)
    assert itself.value.key == "files.err_into_itself"
    assert filestore.move(conn, vehicle, [f"f{a}", f"f{b}"], None) == 2  # both to the top
    assert {r["name"] for r in filestore.listing(conn, vehicle, None)[0]} == {"Photos", "front_left.jpg", "b.jpg"}
    c, _ = put(conn, vehicle, "b.jpg", b"C", photos)
    filestore.move(conn, vehicle, [f"f{c}"], None)  # a name that is taken at the target: it gets a number
    assert "b (2).jpg" in {r["name"] for r in filestore.listing(conn, vehicle, None)[0]}

    gone = filestore.delete(conn, vehicle, [f"d{photos}"])  # the folder, the one below it and every file inside
    assert filestore.folder(conn, vehicle, year) is None
    assert filestore.item(conn, vehicle, a) is not None and len(gone) == 1  # (the file of the folder; the two that were moved out stay)
    assert conn.execute("SELECT COUNT(*) FROM file_folders").fetchone()[0] == 0
    filestore.remove_files(vehicle, gone)
    assert all(not filestore.path_of(vehicle, i).exists() for i in gone)


def test_the_tree_is_not_nested_without_end(env, conn, vehicle):
    parent = None
    for n in range(filestore.MAX_DEPTH):
        parent = filestore.create_folder(conn, vehicle, parent, f"level {n}")
    with pytest.raises(FileError) as deep:
        filestore.create_folder(conn, vehicle, parent, "one too many")
    assert deep.value.key == "files.err_depth"
    side = filestore.create_folder(conn, vehicle, None, "side")
    with pytest.raises(FileError) as moved:  # a whole branch that would stick out of the tree
        filestore.move(conn, vehicle, [f"d{side}"], parent)
    assert moved.value.key == "files.err_depth"


def test_a_dropped_folder_keeps_its_shape(env, conn, vehicle):
    leaf = filestore.ensure_path(conn, vehicle, None, ["Scans", "2026", ".."])  # ("..": no folder of its own)
    assert [f["name"] for f in filestore.trail(conn, vehicle, leaf)] == ["Scans", "2026"]
    again = filestore.ensure_path(conn, vehicle, None, ["scans", "2026"])
    assert again == leaf and conn.execute("SELECT COUNT(*) FROM file_folders").fetchone()[0] == 2


def test_the_list_has_folders_first_then_by_name_and_has_a_count(env, conn, vehicle):
    folder = filestore.create_folder(conn, vehicle, None, "Zeta")
    put(conn, vehicle, "alpha.txt", b"12345", folder)
    put(conn, vehicle, "beta.txt", b"1")
    put(conn, vehicle, "Gamma_100%.txt", b"123")
    rows, total = filestore.listing(conn, vehicle, None)
    assert total == 3 and [r["name"] for r in rows] == ["Zeta", "beta.txt", "Gamma_100%.txt"] and rows[0]["n"] == 1
    assert filestore.usage(conn, vehicle) == (3, 1, 9)


# ------------------------------------------------------------------ the zip


def test_the_zip_holds_every_folder_and_file_under_one_top_folder(env, conn, vehicle):
    docs = filestore.create_folder(conn, vehicle, None, "Docs")
    filestore.create_folder(conn, vehicle, docs, "Empty")
    put(conn, vehicle, "paper.txt", b"hello " * 100, docs)
    put(conn, vehicle, "scan.png", b"\x89PNG-data", None)
    entries = filestore.zip_entries(conn, vehicle, None, None, "My Car")
    blob = b"".join(filestore.zip_stream(entries))
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        assert zf.testzip() is None
        assert sorted(zf.namelist()) == ["My Car/", "My Car/Docs/", "My Car/Docs/Empty/", "My Car/Docs/paper.txt", "My Car/scan.png"]
        assert zf.read("My Car/Docs/paper.txt") == b"hello " * 100 and zf.read("My Car/scan.png") == b"\x89PNG-data"
    chosen = filestore.zip_entries(conn, vehicle, [f"d{docs}"], None, "x")
    assert [n for n, _ in chosen][:2] == ["x/", "x/Docs/"]


# ------------------------------------------------------------------ the pages


def _upload(client, vid, name, data, **fields):
    return client.post(f"/v/{slug(vid)}/files/upload", files={"file": (name, data)}, data=fields, headers={"X-Requested-With": "fetch"})


def test_the_page_lists_what_was_uploaded_and_opens_it_safely(client):
    vid = create_vehicle(client)
    empty = client.get(f"/v/{slug(vid)}/files")
    assert empty.status_code == 200 and "Drop files here" in empty.text
    assert _upload(client, vid, "notes.txt", b"hello").json() == {"ok": True, "saved": ["notes.txt"]}
    assert _upload(client, vid, "page.html", b"<script>alert(1)</script>").json()["ok"]
    assert _upload(client, vid, "logo.svg", b"<svg onload=alert(1)/>").json()["ok"]
    assert _upload(client, vid, "scan.png", b"\x89PNG\r\n\x1a\n").json()["ok"]
    page = client.get(f"/v/{slug(vid)}/files")
    for name in ("notes.txt", "page.html", "logo.svg", "scan.png"):
        assert name in page.text
    ids = {r["name"]: r["id"] for r in _rows(vid)}

    text = client.get(f"/v/{slug(vid)}/files/f/{ids['notes.txt']}")  # plain text is shown, as text
    assert text.headers["content-type"].startswith("text/plain") and text.headers["content-disposition"].startswith("inline")
    assert text.headers["x-content-type-options"] == "nosniff" and "sandbox" in text.headers["content-security-policy"]
    assert client.get(f"/v/{slug(vid)}/files/f/{ids['notes.txt']}?dl=1").headers["content-disposition"].startswith("attachment")
    for risky in ("page.html", "logo.svg"):  # a web page or a vector graphic is NEVER shown by the app: it could run in its origin
        got = client.get(f"/v/{slug(vid)}/files/f/{ids[risky]}")
        assert got.headers["content-disposition"].startswith("attachment") and got.headers["content-type"] == "application/octet-stream"
    assert client.get(f"/v/{slug(vid)}/files/f/{ids['scan.png']}").headers["content-type"] == "image/png"


def _rows(vid):
    with db.tx() as conn:
        return conn.execute("SELECT id, name FROM file_items WHERE vehicle_id = ?", (vid,)).fetchall()


def test_a_windows_log_is_shown_in_its_own_code_page(client):
    vid = create_vehicle(client)
    _upload(client, vid, "scan.log", "Geschwindigkeit über 100".encode("cp1252"))
    got = client.get(f"/v/{slug(vid)}/files/f/{_rows(vid)[0]['id']}")
    assert "windows-1252" in got.headers["content-type"]


def test_folders_by_the_pages_and_a_dropped_folder_by_its_path(client):
    vid = create_vehicle(client)
    assert client.post(f"/v/{slug(vid)}/files/folder", data={"name": "Papers"}).status_code == 303
    again = client.post(f"/v/{slug(vid)}/files/folder", data={"name": "papers"}, headers={"X-Requested-With": "fetch"})
    assert again.status_code == 400 and again.json()["ok"] is False  # (the message is in the language of the app)
    assert _upload(client, vid, "a.jpg", b"1", relpath="Photos/2026/a.jpg").json()["saved"] == ["a.jpg"]
    assert _upload(client, vid, "evil", b"1", relpath="../../outside/evil.txt").json()["saved"] == ["evil.txt"]  # ("..": no way out)
    with db.tx() as conn:
        names = [r["name"] for r in conn.execute("SELECT name FROM file_folders ORDER BY id")]
    assert names == ["Papers", "Photos", "2026", "outside"]
    assert not list(config.files_dir().glob("*/explorer/*evil*"))
    deep = client.get(f"/v/{slug(vid)}/files", params={"d": 3})
    assert "a.jpg" in deep.text and "Photos" in deep.text  # (the path to the folder is on the page)


def test_zip_download_of_a_folder_and_of_a_choice(client):
    vid = create_vehicle(client)
    _upload(client, vid, "a.txt", b"AAA", relpath="Box/a.txt")
    _upload(client, vid, "b.txt", b"BBB")
    with db.tx() as conn:
        box = conn.execute("SELECT id FROM file_folders").fetchone()["id"]
        top = conn.execute("SELECT id FROM file_items WHERE name = 'b.txt'").fetchone()["id"]
    got = client.get(f"/v/{slug(vid)}/files/zip", params={"d": box})
    assert got.headers["content-type"] == "application/zip" and "Box.zip" in got.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(got.content)) as zf:
        assert zf.namelist() == ["Box/", "Box/a.txt"]
    chosen = client.post(f"/v/{slug(vid)}/files/zip", data={"sel": [f"d{box}", f"f{top}"]})
    with zipfile.ZipFile(io.BytesIO(chosen.content)) as zf:
        assert sorted(zf.namelist()) == ["My Car/", "My Car/Box/", "My Car/Box/a.txt", "My Car/b.txt"]
    everything = client.get(f"/v/{slug(vid)}/files/zip")
    with zipfile.ZipFile(io.BytesIO(everything.content)) as zf:
        assert "My Car/b.txt" in zf.namelist()
    assert client.post(f"/v/{slug(vid)}/files/zip", data={"sel": ["x1"]}, headers={"X-Requested-With": "fetch"}).status_code == 400


def test_move_rename_delete_by_the_pages(client):
    vid = create_vehicle(client)
    client.post(f"/v/{slug(vid)}/files/folder", data={"name": "Target"})
    _upload(client, vid, "old.txt", b"1")
    with db.tx() as conn:
        target = conn.execute("SELECT id FROM file_folders").fetchone()["id"]
        item = conn.execute("SELECT id FROM file_items").fetchone()["id"]
    assert client.post(f"/v/{slug(vid)}/files/rename", data={"sel": f"f{item}", "name": "new.txt"}).status_code == 303
    assert client.post(f"/v/{slug(vid)}/files/move", data={"sel": f"f{item}", "to": target}).status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT name, folder_id FROM file_items").fetchone()
    assert (row["name"], row["folder_id"]) == ("new.txt", target)
    tree = client.get(f"/v/{slug(vid)}/files/tree").json()["folders"]
    assert [f["name"] for f in tree] == ["Target"]
    assert client.get(f"/v/{slug(vid)}/files/tree", params={"skip": f"d{target}"}).json()["folders"] == []
    assert client.post(f"/v/{slug(vid)}/files/delete", data={"sel": f"d{target}"}).status_code == 303
    assert _rows(vid) == [] and not list(config.files_dir().glob("*/explorer/[0-9]*"))


def test_one_car_never_reaches_the_files_of_another(client):
    one, two = create_vehicle(client, "One"), create_vehicle(client, "Two")
    _upload(client, one, "secret.txt", b"mine")
    item = _rows(one)[0]["id"]
    assert client.get(f"/v/{slug(one)}/files/f/{item}").status_code == 200
    assert client.get(f"/v/{slug(two)}/files/f/{item}").status_code == 404
    client.post(f"/v/{slug(two)}/files/delete", data={"sel": f"f{item}"})  # (a delete through the other car does nothing)
    client.post(f"/v/{slug(two)}/files/rename", data={"sel": f"f{item}", "name": "taken.txt"})
    assert [r["name"] for r in _rows(one)] == ["secret.txt"]
    assert "secret.txt" not in client.get(f"/v/{slug(two)}/files").text
    assert client.get(f"/v/{slug(two)}/files/zip").content.count(b"secret.txt") == 0


def test_a_file_that_does_not_fit_leaves_nothing_behind(client, monkeypatch):
    vid = create_vehicle(client)
    monkeypatch.setattr(filestore, "MAX_FILE", 10)
    big = _upload(client, vid, "big.bin", b"x" * 50)
    assert big.status_code == 400 and big.json()["error"]
    monkeypatch.setattr(filestore, "MAX_FILE", 10**6)
    monkeypatch.setattr(filestore, "RESERVE", 10**18)  # (more than any disk has)
    assert _upload(client, vid, "full.bin", b"x").status_code == 400
    assert _rows(vid) == [] and not list(config.files_dir().glob("*/explorer/*"))  # not a row, not a half-written file


def test_the_files_page_is_a_tab_of_the_documents(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}/manual").text
    assert f"/v/{slug(vid)}/files" in page  # the tab next to the manual
    de = client.get(f"/v/{slug(vid)}/files")
    assert "seg-tabs" in de.text and de.text.count('aria-current="page"') >= 1


def test_every_symbol_of_the_group_and_of_the_page_exists(client):
    """The entry of the group in More had no symbol once (its key was renamed and the lookup found nothing): every bundle symbol is a real one, and no page
    of the group draws an empty one."""
    from carassistant import icons, modules

    assert all(key in icons.ICONS for key in modules.BUNDLE_ICON.values()) and all(
        page.icon in icons.ICONS for _, pages in modules.BUNDLES for page in pages
    )
    vid = create_vehicle(client)
    for path in ("more", "files", "manual"):
        assert '<path d=""' not in client.get(f"/v/{slug(vid)}/{path}").text, path
