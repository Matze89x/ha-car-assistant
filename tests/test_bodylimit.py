"""A request body has a ceiling that is counted while it arrives (carassistant/bodylimit.py).

Home Assistant's ingress refused every body larger than 16 MiB ("Maximum request body size 16777216 exceeded") - a backup of 300 MB could not be restored. The
add-on asks the Supervisor for streaming now (``ingress_stream: true``), which sends a POST body in chunks and WITHOUT a Content-Length: these tests send bodies
that way and check that they come in, and that a body that grows too large is refused whether or not it announced its size."""

from pathlib import Path

import pytest
import yaml
from tests.test_web import create_vehicle

from carassistant import backup, bodylimit, db, manual, media, receipt, vehiclebackup
from carassistant import web as web_mod

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY = "----carassistant-test-boundary"


def chunked(data: bytes, size: int = 64 * 1024):
    """The body the way the Supervisor streams it: a generator, so no Content-Length is sent (``Transfer-Encoding: chunked``)."""
    for start in range(0, len(data), size):
        yield data[start : start + size]


def multipart(field: str, filename: str, content: bytes, **fields: str) -> bytes:
    parts = [f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode() for name, value in fields.items()]
    parts.append(
        f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\nContent-Type: application/zip\r\n\r\n'.encode()
        + content
        + b"\r\n"
    )
    return b"".join(parts) + f"--{BOUNDARY}--\r\n".encode()


FORM = {"content-type": f"multipart/form-data; boundary={BOUNDARY}"}


def test_the_ceiling_is_by_what_the_body_is():
    assert bodylimit.limit_for("application/json") == bodylimit.MAX_PLAIN
    assert bodylimit.limit_for("application/x-www-form-urlencoded; charset=UTF-8") == bodylimit.MAX_PLAIN
    assert bodylimit.limit_for("") == bodylimit.MAX_PLAIN
    assert bodylimit.limit_for("image/jpeg") == bodylimit.MAX_RAW  # a photo or a PDF as the whole body (the scans)
    assert bodylimit.limit_for("application/pdf") == bodylimit.MAX_RAW
    assert bodylimit.limit_for(f"multipart/form-data; boundary={BOUNDARY}") == bodylimit.MAX_MULTIPART  # a form with files


def test_the_ceiling_for_files_is_above_every_limit_a_page_sets():
    """A page keeps its own, finer limit; this ceiling must never be the one that refuses a file the page would take."""
    from carassistant import invoice_web
    from carassistant import receipt as receipt_mod

    biggest_form = max(
        backup.MAX_RESTORE_BYTES,
        vehiclebackup.MAX_BYTES,
        manual.MAX_BYTES,
        media.MAX_VIDEO,
        media.MAX_PHOTO_UPLOAD,
        web_mod.MAX_DOC * invoice_web.MAX_FILES,  # the invoices take several files in one request
    )
    assert biggest_form + 8 * 1024 * 1024 <= bodylimit.MAX_MULTIPART
    assert bodylimit.MAX_RAW >= receipt_mod.MAX_BYTES + 1024 * 1024
    assert bodylimit.MAX_PLAIN >= 1024 * 1024


def test_the_addon_asks_the_supervisor_to_stream_what_is_posted_through_home_assistant():
    """Without ``ingress_stream`` the Supervisor reads a POST body into memory first and refuses more than 16 MiB: the restore of a large backup, a manual of 40 MB
    or a video could not come in. Both add-ons (the release and the Developer one) say it."""
    import release

    for folder in ("carassistant", release.DEV_DIR):
        config = yaml.safe_load((ROOT / folder / "config.yaml").read_text(encoding="utf-8"))
        assert config["ingress"] is True
        assert config.get("ingress_stream") is True, folder


def test_a_streamed_form_comes_in_like_any_other_without_a_content_length(client):
    r = client.post(
        "/vehicles",
        content=chunked(b"name=Chunked+Car&fuel_type=petrol&fuel2_type="),
        headers={"content-type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles WHERE name = 'Chunked Car'").fetchone()[0] == 1


def test_a_streamed_upload_larger_than_the_16_mib_of_the_ingress_is_taken_and_restored(client, monkeypatch):
    """The case the owner met: a backup that does not fit into 16 MiB, in chunks, without a Content-Length. (The made-up car of the test installation is the content.)"""
    import io
    import zipfile

    create_vehicle(client, "Before")
    system_backup = backup.create()
    padded = io.BytesIO(system_backup)
    with zipfile.ZipFile(padded, "a", zipfile.ZIP_STORED) as zf:
        zf.writestr("files/padding.bin", bytes(17 * 1024 * 1024))  # (a plain file in the files folder: it comes back with the restore)
    body = multipart("backup", "big.zip", padded.getvalue(), confirm="1", no_secrets="1")
    assert len(body) > 16 * 1024 * 1024
    create_vehicle(client, "Added after the backup")  # (the restore takes this car away again)
    r = client.post("/settings/restore", content=chunked(body, 1024 * 1024), headers=FORM)
    assert r.status_code == 303 and r.headers["location"].split("?")[0] == "/", r.headers
    with db.tx() as conn:
        names = {row["name"] for row in conn.execute("SELECT name FROM vehicles")}
    assert names == {"Before"}  # the backup was restored


def test_a_body_that_grows_past_its_ceiling_is_cut_off_with_or_without_a_content_length(client, monkeypatch):
    monkeypatch.setattr(bodylimit, "MAX_MULTIPART", 200_000)
    body = multipart("backup", "big.zip", bytes(300_000), confirm="1")
    announced = client.post("/settings/restore", content=body, headers=FORM)  # httpx2 sends the length
    streamed = client.post("/settings/restore", content=chunked(body), headers=FORM)  # no length: counted while it comes
    assert announced.status_code == 413 and streamed.status_code == 413
    monkeypatch.setattr(bodylimit, "MAX_PLAIN", 1000)
    huge = b"name=" + b"x" * 5000
    assert client.post("/vehicles", content=huge, headers={"content-type": "application/x-www-form-urlencoded"}).status_code == 413
    assert (
        client.post("/vehicles", content=chunked(huge, 1000), headers={"content-type": "application/x-www-form-urlencoded"}).status_code
        == 413
    )
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0  # nothing was made of it


@pytest.mark.parametrize("path", ["/v/{vid}/fuel/scan", "/v/{vid}/odometer/scan", "/odometer/scan", "/registration/scan"])
def test_a_scan_photo_is_counted_while_it_arrives_not_by_its_content_length(client, monkeypatch, path):
    """The three scans used to look at the Content-Length header; a streamed photo has none, and the whole body was read first."""
    from carassistant import registration

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(receipt, "MAX_BYTES", 1000)
    monkeypatch.setattr(registration, "MAX_BYTES", 1000)
    vid = create_vehicle(client)
    url = path.format(vid=vid)
    photo = bytes(5000)
    assert client.post(url, content=photo, headers={"content-type": "image/jpeg"}).status_code == 413  # announced
    assert client.post(url, content=chunked(photo, 1000), headers={"content-type": "image/jpeg"}).status_code == 413  # streamed, no length


def test_the_refusal_speaks_the_language_the_browser_asks_for(client, monkeypatch):
    monkeypatch.setattr(bodylimit, "MAX_PLAIN", 1000)
    huge = b"name=" + b"x" * 5000
    form = {"content-type": "application/x-www-form-urlencoded"}
    english = client.post("/vehicles", content=huge, headers={**form, "accept-language": "en-GB,en;q=0.9"})
    german = client.post("/vehicles", content=huge, headers={**form, "accept-language": "de-DE,de;q=0.9,en;q=0.5"})
    assert english.status_code == german.status_code == 413
    assert "too large" in english.text and "zu groß" in german.text
    assert bodylimit.too_large("") == "The request body is too large." and bodylimit.too_large("fr") == bodylimit.too_large("en")
