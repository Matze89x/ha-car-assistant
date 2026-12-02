"""The Files under strain and the static files for good: two uploads of one name at the same time, a photo the app cannot read, the leftovers of an upload that
was cut off, downloads that are not packed twice, and files of the app that are kept by the browser for good - and only when their address says which build they are."""

import io
import os
import threading
import time
from pathlib import Path

from PIL import Image
from tests.test_web import create_vehicle, slug

from carassistant import config, db, filestore


def _upload(client, vid, name, data):
    return client.post(f"/v/{slug(vid)}/files/upload", files={"file": (name, data)}, headers={"X-Requested-With": "fetch"})


def test_two_uploads_of_the_same_name_at_the_same_time_both_arrive(client):
    from fastapi.testclient import TestClient

    from carassistant.web import app

    vid = create_vehicle(client)
    got, errors = [], []

    def send(n):
        try:
            with TestClient(app, follow_redirects=False) as own:
                got.append(_upload(own, vid, "same.txt", f"upload {n}".encode()))
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=send, args=(n,)) for n in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert not errors and len(got) == 6 and all(r.status_code == 200 and r.json()["ok"] for r in got), [
        r.text for r in got if r.status_code != 200
    ]
    with db.tx() as conn:
        names = sorted(r["name"] for r in conn.execute("SELECT name FROM file_items WHERE vehicle_id = ?", (vid,)))
    assert names == [
        "same (2).txt",
        "same (3).txt",
        "same (4).txt",
        "same (5).txt",
        "same (6).txt",
        "same.txt",
    ]  # none lost, none overwritten


def test_a_photo_that_cannot_be_read_is_tried_once_and_a_big_one_is_made_small_quickly(client, monkeypatch):
    vid = create_vehicle(client)
    assert _upload(client, vid, "iphone.heic", b"not a picture at all").json()["ok"]
    big = io.BytesIO()
    Image.new("RGB", (4000, 3000), "red").save(big, "JPEG", quality=90)
    assert _upload(client, vid, "big.jpg", big.getvalue()).json()["ok"]
    with db.tx() as conn:
        heic, jpg = (conn.execute("SELECT id FROM file_items WHERE name = ?", (n,)).fetchone()["id"] for n in ("iphone.heic", "big.jpg"))
    assert client.get(f"/v/{slug(vid)}/files/f/{heic}/thumb").status_code == 404
    from PIL import Image as PilImage

    def boom(*a, **k):
        raise AssertionError("the picture was opened again")

    with monkeypatch.context() as patched:
        patched.setattr(PilImage, "open", boom)
        assert client.get(f"/v/{slug(vid)}/files/f/{heic}/thumb").status_code == 404  # (no second attempt: the answer was remembered)
    started = time.perf_counter()
    got = client.get(f"/v/{slug(vid)}/files/f/{jpg}/thumb")
    assert got.status_code == 200 and time.perf_counter() - started < 3
    assert max(Image.open(io.BytesIO(got.content)).size) <= filestore.THUMB
    filestore.remove_files(vid, [heic, jpg])
    assert not filestore.thumb_path(vid, jpg).exists() and not filestore.thumb_path(vid, heic).with_suffix(".none").exists()


def test_the_leftovers_of_a_cut_off_upload_are_cleaned_at_the_next_start(env):
    folder = config.files_dir() / "7" / "explorer"
    folder.mkdir(parents=True)
    old, fresh, kept = folder / ".up-old.part", folder / ".up-fresh.part", folder / "12"
    for f in (old, fresh, kept):
        f.write_bytes(b"x")
    os.utime(old, (time.time() - 7 * 3600,) * 2)
    assert filestore.clean_partials() == 1
    assert not old.exists() and fresh.exists() and kept.exists()  # (what is being received now and every real file stay)


def test_a_download_that_is_packed_already_is_not_packed_again(client):
    vid = create_vehicle(client)
    payload = b"A" * 50_000  # (it would shrink to nothing: the answer shows whether the app tried)
    assert _upload(client, vid, "archive.bin", payload).json()["ok"] and _upload(client, vid, "notes.txt", payload).json()["ok"]
    with db.tx() as conn:
        binary, text = (
            conn.execute("SELECT id FROM file_items WHERE name = ?", (n,)).fetchone()["id"] for n in ("archive.bin", "notes.txt")
        )
    raw = client.get(f"/v/{slug(vid)}/files/f/{binary}?dl=1", headers={"Accept-Encoding": "gzip"})
    assert "content-encoding" not in raw.headers and len(raw.content) == 50_000  # a download of a file of any kind: as it is
    assert (
        client.get(f"/v/{slug(vid)}/files/f/{text}", headers={"Accept-Encoding": "gzip"}).headers.get("content-encoding") == "gzip"
    )  # a text: packed
    assert client.get(f"/v/{slug(vid)}/files", headers={"Accept-Encoding": "gzip"}).headers.get("content-encoding") == "gzip"  # and a page


def test_static_files_are_kept_for_good_only_with_their_fingerprint_and_never_while_developing(monkeypatch):
    from starlette.testclient import TestClient

    from carassistant import web

    static = TestClient(web._FreshStatic(directory=Path(web.__file__).parent / "static"))
    monkeypatch.setattr(config, "dev_mode", lambda: False)
    assert static.get("/app.css?v=0.7.3-abc123").headers["cache-control"] == "public, max-age=31536000, immutable"
    assert static.get("/app.css").headers["cache-control"] == "no-cache"  # (no fingerprint: asked for every time)
    assert static.get("/fonts/space-grotesk-variable.woff2").headers["cache-control"] == "public, max-age=604800"
    monkeypatch.setattr(config, "dev_mode", lambda: True)
    assert static.get("/app.css?v=0.7.3-abc123").headers["cache-control"] == "no-cache"  # while developing: a changed style shows at once


def test_the_fingerprint_changes_with_any_change_in_any_static_file(tmp_path, monkeypatch):
    from carassistant import web

    root = tmp_path / "static"
    (root / "themes").mkdir(parents=True)
    (root / "app.css").write_text("a { color: red }")
    (root / "themes" / "x.css").write_text("b { color: blue }")
    monkeypatch.setattr(web, "HERE", tmp_path)
    before = web._asset_version()
    assert web._asset_version() == before  # (the same files: the same address)
    (root / "themes" / "x.css").write_text("b { color: green }")  # a file of a design, same size
    assert web._asset_version() != before


def test_a_refused_upload_leaves_no_bytes_behind(client):
    vid = create_vehicle(client)
    deep = "/".join(f"level{n}" for n in range(filestore.MAX_DEPTH + 3)) + "/a.txt"  # (more folders than the tree may have)
    refused = client.post(
        f"/v/{slug(vid)}/files/upload",
        files={"file": ("a.txt", b"x" * 1000)},
        data={"relpath": deep},
        headers={"X-Requested-With": "fetch"},
    )
    assert refused.status_code == 400 and refused.json()["error"]
    assert not list(config.files_dir().glob("*/explorer/*")) and not list(
        config.files_dir().glob("*/explorer/.up-*")
    )  # (not a half-entered file, no temporary one)
