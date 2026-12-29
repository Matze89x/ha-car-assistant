"""What somebody who reaches the app from outside must not get (found by an attack on a copy, 2026-12-29)."""

from datetime import timedelta

from fastapi.testclient import TestClient
from tests.test_web import create_vehicle

from carassistant import accounts, db

PW = "Correct-Horse-7-Battery"
HOME = "https://car.example.com"


def _outside():
    from carassistant import web

    return TestClient(web.app, base_url=HOME, follow_redirects=False, headers={"Origin": HOME})


def _setup(client, monkeypatch) -> int:
    create_vehicle(client)  # "B-XY 1" is its plate
    with db.tx() as conn:
        uid = accounts.create_user(conn, "chief", PW, admin=True)
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    return uid


def test_a_stranger_learns_nothing_from_a_missing_page(client, monkeypatch):
    _setup(client, monkeypatch)
    out = _outside()
    for path in ("/static/x", "/static/", "/icon/99999.png", "/.well-known/x"):
        r = out.get(path)
        assert r.status_code == 404 and "B-XY 1" not in r.text, path


def test_an_origin_without_an_address_is_refused(client, monkeypatch):
    _setup(client, monkeypatch)
    out = _outside()
    assert out.post("/login", data={"username": "chief", "password": PW, "next": "/"}).status_code == 303
    for origin in ("null", "file://", "data:text/html,x"):
        assert out.post("/account/signout-all", headers={"Origin": origin}).status_code == 403, origin
    assert out.get("/vehicles").status_code == 200  # still signed in: nothing was done


def test_somebody_not_signed_in_may_send_only_a_little(client, monkeypatch):
    _setup(client, monkeypatch)
    big = b"x" * (200 * 1024)
    for path in ("/login", "/login/passkey/verify"):
        r = _outside().post(path, content=big, headers={"Content-Type": "multipart/form-data; boundary=a"})
        assert r.status_code == 413, path


def test_what_a_page_asks_by_itself_does_not_keep_the_device_open(client, monkeypatch):
    _setup(client, monkeypatch)
    seen = []
    monkeypatch.setattr(accounts, "mark_active", lambda *a, **k: seen.append(1))
    out = _outside()
    out.post("/login", data={"username": "chief", "password": PW, "next": "/"})
    with db.tx() as conn:
        conn.execute("UPDATE users SET pin_hash = 'x', lock_minutes = 5")
        conn.execute("UPDATE sessions SET unlocked_at = ?", (accounts._iso(accounts._now()),))
    out.get("/", headers={"Accept": "*/*"})
    assert not seen
    out.get("/", headers={"Accept": "text/html"})
    assert seen


def test_a_passkey_can_be_added_only_right_after_signing_in(client, monkeypatch):
    uid = _setup(client, monkeypatch)
    out = _outside()
    out.post("/login", data={"username": "chief", "password": PW, "next": "/"})
    assert out.post("/account/passkey/options").json()["ok"]
    with db.tx() as conn:
        conn.execute("UPDATE sessions SET created_at = ?", (accounts._iso(accounts._now() - timedelta(hours=1)),))
    assert out.post("/account/passkey/options").status_code == 400
    assert out.post("/account/passkey/register", json={}).status_code == 400
    with db.tx() as conn:  # a password somebody else sets closes the passkeys too
        conn.execute(
            "INSERT INTO passkeys (user_id, credential_id, public_key, label, created_at, rp_id) VALUES (?, 'c', 'k', 'l', '2026', 'x')",
            (uid,),
        )
        accounts.admin_set_password(conn, uid, "Another-Horse-9-Battery", must_change=True)
        assert conn.execute("SELECT count(*) FROM passkeys").fetchone()[0] == 0
