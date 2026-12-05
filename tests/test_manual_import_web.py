"""The import of a manual through the page (manual_web.py): a text file and a ready-made package, an unknown kind, and a car that does not exist.
The work runs in a thread of its own so it does not hold up the other pages - the answers stay what they were."""

import io

from tests.test_web import _dummy_package

from carassistant import db, manual


def _car(client, name="Manual Car"):
    client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "petrol"})
    with db.tx() as conn:
        return conn.execute("SELECT id, slug FROM vehicles WHERE name = ?", (name,)).fetchone()


def test_a_text_file_becomes_the_manual(client):
    car = _car(client)
    page = client.post(
        f"/v/{car['id']}/manual/import",
        files={"file": ("handbook.txt", io.BytesIO(b"# Start\nHello\n\f# Second\nWorld\n"), "text/plain")},
        follow_redirects=False,
    )
    assert page.status_code in (302, 303)
    with db.tx() as conn:
        assert manual.info(conn, car["id"]) is not None


def test_a_package_becomes_the_manual(client):
    car = _car(client, "Package Car")
    page = client.post(
        f"/v/{car['id']}/manual/import",
        files={"file": ("pack.zip", io.BytesIO(_dummy_package()), "application/zip")},
        follow_redirects=False,
    )
    assert page.status_code in (302, 303)
    with db.tx() as conn:
        assert manual.info(conn, car["id"])["images"] == 4


def test_an_unknown_kind_is_refused_and_a_missing_car_is_a_404(client):
    car = _car(client, "Kind Car")
    page = client.post(
        f"/v/{car['id']}/manual/import", files={"file": ("x.exe", io.BytesIO(b"MZ"), "application/octet-stream")}, follow_redirects=False
    )
    assert page.status_code in (302, 303)
    with db.tx() as conn:
        assert manual.info(conn, car["id"]) is None
    assert (
        client.post("/v/99999/manual/import", files={"file": ("a.txt", io.BytesIO(b"x"), "text/plain")}, follow_redirects=False).status_code
        == 404
    )
