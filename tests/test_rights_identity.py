"""Who is who: the switch *rights per person*, the users of Home Assistant and their accounts, and the way in from outside (rights.py, hausers.py)."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

PW = "Correct-Horse-7-Battery"
BOSS, GUEST = "a" * 32, "b" * 32
PANEL = "/api/hassio_ingress/abc123"


def _people(boss_admin=True, guest_active=True):
    return [
        {"id": BOSS, "name": "Boss Example", "username": "boss", "admin": boss_admin, "owner": True, "active": True},
        {"id": GUEST, "name": "Guest Example", "username": "guest", "admin": False, "owner": False, "active": guest_active},
    ]


@pytest.fixture()
def panel(env, monkeypatch):
    """The Home Assistant panel as in the add-on: no dev mode, the Supervisor's gateway, Home Assistant names the person."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import auth_web, halive, hausers, web

    auth_web._failures.clear()
    auth_web._name_failures.clear()
    monkeypatch.setattr(halive, "users", lambda *a, **k: _people())
    monkeypatch.setattr(hausers, "_asked", 0.0)
    client = TestClient(web.app, client=("172.30.32.2", 5000), follow_redirects=False)

    def as_person(ha_id, method, url, **kw):
        headers = {"X-Ingress-Path": PANEL, **({"X-Remote-User-Id": ha_id} if ha_id else {}), **kw.pop("headers", {})}
        return client.request(method, url, headers=headers, **kw)

    client.as_person = as_person
    return client


@pytest.fixture()
def outside(env, monkeypatch):
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import web

    return TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers={"Origin": "https://car.example.com"})


def _switch_on():
    from carassistant import db, hausers, rights

    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, "1")
        hausers.apply(conn, _people())


def _rows(sql, *args):
    from carassistant import db

    with db.tx() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _create(panel, ha_id, name="chief"):
    return panel.as_person(ha_id, "POST", "/account/create", data={"username": name, "password": PW, "password2": PW})


def test_switched_off_everybody_in_the_panel_is_the_administrator_as_before(panel):
    assert _create(panel, GUEST).headers["location"].startswith(f"{PANEL}/settings/user")
    assert [u["is_admin"] for u in _rows("SELECT is_admin FROM users")] == [1]
    assert _rows("SELECT count(*) AS n FROM users WHERE ha_id IS NOT NULL")[0]["n"] == 0  # nobody is linked behind their back


def test_a_new_person_of_home_assistant_gets_an_account_with_nothing(panel, outside):
    _switch_on()
    assert panel.as_person(GUEST, "GET", "/").status_code == 200
    (guest,) = _rows("SELECT * FROM users")
    assert (guest["ha_id"], guest["is_admin"], guest["ha_admin"], guest["pw_hash"], guest["outside"], guest["all_cars"]) == (
        GUEST, 0, 0, None, 0, None,
    )  # fmt: skip
    assert guest["username"] == "guest" and guest["display_name"] == "Guest Example"
    assert outside.get("/").status_code == 403  # no account can sign in from outside: the direct address stays locked
    panel.as_person(GUEST, "GET", "/")
    assert len(_rows("SELECT id FROM users")) == 1  # the same account every time


def test_a_normal_person_cannot_give_themselves_a_way_in_from_outside(panel):
    _switch_on()
    _create(panel, GUEST)
    assert _rows("SELECT count(*) AS n FROM users WHERE pw_hash IS NOT NULL")[0]["n"] == 0
    panel.as_person(GUEST, "POST", "/setup/access", data={"choice": "external", "username": "sneaky", "password": PW, "password2": PW})
    assert _rows("SELECT count(*) AS n FROM users WHERE pw_hash IS NOT NULL")[0]["n"] == 0


def test_an_administrator_of_home_assistant_sets_up_the_own_account(panel, outside):
    _switch_on()
    _create(panel, BOSS)
    (boss,) = _rows("SELECT * FROM users")
    assert boss["ha_id"] == BOSS and boss["ha_admin"] == 1 and boss["outside"] == 1 and boss["username"] == "chief"
    ok = outside.post("/login", data={"username": "chief", "password": PW, "next": "/"})
    assert ok.status_code == 303 and "ca_session" in outside.cookies
    assert outside.get("/").status_code == 200


@pytest.mark.parametrize("ha_id", ["", "not an id", "x" * 200])
def test_nobody_is_administrator_just_because_they_cannot_be_told_apart(panel, ha_id):
    _switch_on()
    _create(panel, ha_id)
    assert _rows("SELECT count(*) AS n FROM users")[0]["n"] == 0


def test_a_header_added_a_second_time_names_nobody(panel):
    _switch_on()
    r = panel.post(
        "/account/create",
        data={"username": "chief", "password": PW, "password2": PW},
        headers=[("X-Ingress-Path", PANEL), ("X-Remote-User-Id", BOSS), ("x-remote-user-id", GUEST)],
    )
    assert r.status_code == 403 and _rows("SELECT count(*) AS n FROM users")[0]["n"] == 0


def test_the_name_header_is_no_word_from_outside(panel, outside):
    _switch_on()
    _create(panel, BOSS)
    r = outside.get("/settings/user", headers={"X-Remote-User-Id": BOSS, "X-Ingress-Path": PANEL})
    assert r.status_code == 303 and "/login" in r.headers["location"]


def test_the_emergency_switch_makes_everybody_of_home_assistant_an_administrator(panel, monkeypatch):
    _switch_on()
    monkeypatch.setenv("CARASSISTANT_HA_ALL_ADMINS", "true")
    _create(panel, GUEST)
    assert _rows("SELECT count(*) AS n FROM users WHERE pw_hash IS NOT NULL")[0]["n"] == 1


def test_outside_switched_off_ends_the_session_and_the_sign_in(panel, outside):
    from carassistant import accounts, db

    _switch_on()
    _create(panel, BOSS)
    with db.tx() as conn:
        uid = accounts.create_user(conn, "friend", PW, outside=True, all_cars=None)
    assert outside.post("/login", data={"username": "friend", "password": PW, "next": "/"}).status_code == 303
    with db.tx() as conn:
        accounts.set_outside(conn, uid, False)
    assert outside.get("/").status_code == 303
    assert outside.post("/login", data={"username": "friend", "password": PW, "next": "/"}).status_code == 401


def test_an_account_without_outside_access_never_gets_in(panel, outside):
    from carassistant import accounts, db

    _switch_on()
    _create(panel, BOSS)
    with db.tx() as conn:
        uid = accounts.create_user(conn, "indoor", PW, outside=False, all_cars=None)
        token = accounts.create_session(conn, uid)  # even a session that somehow exists opens nothing
        assert accounts.session_user(conn, token) is None
        assert accounts.authenticate(conn, "indoor", PW) is None


def test_who_is_gone_from_home_assistant_loses_admin_and_outside(panel, outside):
    from carassistant import accounts, db, hausers

    _switch_on()
    panel.as_person(GUEST, "GET", "/")
    (guest,) = _rows("SELECT id FROM users")
    with db.tx() as conn:
        accounts.admin_set_password(conn, guest["id"], PW)
        accounts.set_outside(conn, guest["id"], True)
        token = accounts.create_session(conn, guest["id"])
        hausers.apply(conn, _people(guest_active=False))
        assert accounts.session_user(conn, token) is None
        assert not accounts.may_enter(conn, guest["id"])


def test_who_stops_being_administrator_in_home_assistant_stops_being_one_here(panel):
    from carassistant import db, hausers

    _switch_on()
    panel.as_person(BOSS, "GET", "/")
    with db.tx() as conn:
        hausers.apply(conn, _people(boss_admin=False))
    assert _rows("SELECT ha_admin FROM users") == [{"ha_admin": 0}]


def test_a_list_without_an_owner_takes_nobodys_rights(env, monkeypatch):
    from carassistant import halive, hausers

    _switch_on()
    monkeypatch.setattr(halive, "users", lambda *a, **k: [dict(_people()[1])])
    monkeypatch.setattr(hausers, "_asked", 0.0)
    assert hausers.refresh() is False


def test_one_administrator_always_stays(env):
    from carassistant import accounts, db

    with db.tx() as conn:
        first = accounts.create_user(conn, "first", PW, admin=True)
        second = accounts.create_user(conn, "second", PW)
        with pytest.raises(accounts.AccountError):
            accounts.set_admin(conn, first, False)
        with pytest.raises(accounts.AccountError):
            accounts.set_outside(conn, first, False)
        accounts.set_admin(conn, second, True)
        accounts.set_admin(conn, first, False)
        assert accounts.usable_admins(conn) == 1
        with pytest.raises(accounts.AccountError):
            accounts.delete_user(conn, second, first)


def test_accounts_that_exist_keep_every_car_and_the_way_from_outside(env, monkeypatch):
    from carassistant import config, db

    everything = db.MIGRATIONS
    monkeypatch.setattr(db, "MIGRATIONS", everything[:118])
    config.db_path().unlink(missing_ok=True)
    db.migrate()
    raw = sqlite3.connect(config.db_path())
    raw.execute("INSERT INTO users (username, pw_salt, pw_iter, pw_hash, is_admin, created_at) VALUES ('old', 'aa', 1, 'bb', 1, 'x')")
    raw.commit()
    raw.close()
    monkeypatch.setattr(db, "MIGRATIONS", everything)
    db.migrate()
    assert _rows("SELECT outside, all_cars, ha_id FROM users") == [{"outside": 1, "all_cars": "edit", "ha_id": None}]
