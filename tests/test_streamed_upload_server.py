"""The real thing, end to end on a real server (uvicorn on a free port): a backup that does not fit into the 16 MiB of Home Assistant's ingress, sent the way the
Supervisor streams a POST once the add-on says ``ingress_stream: true`` - in chunks (``Transfer-Encoding: chunked``), without a Content-Length - is taken and
restored. The tests with the test client (tests/test_bodylimit.py) cover the app; this one covers the web server in front of it, too."""

import errno
import http.client
import io
import time
import urllib.error
import urllib.request
import zipfile
from urllib.parse import urlsplit

BOUNDARY = "----carassistant-streamed-upload"


def _send(connection: http.client.HTTPConnection, data: bytes) -> None:
    """``send`` that waits a moment when the machine has no socket buffer to spare (macOS answers ``ENOBUFS`` under load - not a fault of the server)."""
    for _ in range(200):
        try:
            connection.send(data)
            return
        except OSError as error:
            if error.errno not in (errno.ENOBUFS, errno.EAGAIN):
                raise
            time.sleep(0.05)
    raise TimeoutError("the socket stayed full")


def _chunked_post(base: str, path: str, content_type: str, body: bytes, piece: int = 256 * 1024) -> http.client.HTTPResponse:
    address = urlsplit(base)
    connection = http.client.HTTPConnection(address.hostname, address.port, timeout=180)
    connection.putrequest("POST", path)
    connection.putheader("Content-Type", content_type)
    connection.putheader("Transfer-Encoding", "chunked")
    connection.endheaders()
    for start in range(0, len(body), piece):
        chunk = body[start : start + piece]
        _send(connection, f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
    _send(connection, b"0\r\n\r\n")
    return connection.getresponse()


def test_a_real_server_takes_and_restores_a_chunked_backup_of_more_than_16_mib():
    from browser_app import running_app

    with running_app(None) as (base, slug, _pk):
        with urllib.request.urlopen(base + "/settings/backup.zip") as answer:
            system_backup = answer.read()
        urllib.request.urlopen(
            urllib.request.Request(base + "/vehicles", data=b"name=Added+after+the+backup&fuel_type=petrol&fuel2_type=")
        )  # (the restore takes it away)
        with urllib.request.urlopen(base + "/v/added-after-the-backup") as page:
            assert page.status == 200
        padded = io.BytesIO(system_backup)
        with zipfile.ZipFile(padded, "a", zipfile.ZIP_STORED) as zf:
            zf.writestr("files/padding.bin", bytes(20 * 1024 * 1024))  # (a plain file of the files folder: it is restored with the rest)
        fields = (
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="confirm"\r\n\r\n1\r\n'
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="no_secrets"\r\n\r\n1\r\n'
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="backup"; filename="big.zip"\r\nContent-Type: application/zip\r\n\r\n'
        ).encode()
        body = fields + padded.getvalue() + f"\r\n--{BOUNDARY}--\r\n".encode()
        assert len(body) > 16 * 1024 * 1024  # more than the ingress would take
        answer = _chunked_post(base, "/settings/restore", f"multipart/form-data; boundary={BOUNDARY}", body)
        assert answer.status == 303, (answer.status, answer.read()[:300])
        assert answer.getheader("Location", "").split("?")[0].endswith("/")  # restored: on to the start page
        with urllib.request.urlopen(f"{base}/v/{slug}") as page:  # the car of the backup is there ...
            assert page.status == 200
        try:
            urllib.request.urlopen(f"{base}/v/added-after-the-backup")
            raise AssertionError("the car made after the backup is still there - the backup was not restored")
        except urllib.error.HTTPError as gone:  # ... and the one made after it is gone
            assert gone.code == 404
