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


def test_switched_off_anybody_makes_an_own_account_and_the_role_follows_home_assistant(panel):
    assert "m=acct_created" in _create(panel, BOSS).headers["location"]
    data = {"username": "second", "password": PW, "password2": PW, "outside_shown": "1", "outside": "1"}
    assert "m=acct_created" in panel.as_person(GUEST, "POST", "/account/create", data=data).headers["location"]
    assert _rows("SELECT is_admin, outside FROM users WHERE ha_id = ?", GUEST) == [
        {"is_admin": 0, "outside": 1}
    ]  # (counts once rights are on)
    assert 'id="users"' in panel.as_person(GUEST, "GET", "/settings/system").text


@pytest.mark.parametrize("first_way", ["switched_on_and_off", "account_with_the_way_from_outside_closed"])
def test_switched_off_an_account_made_beside_an_administrator_stores_no_role(panel, first_way):
    """Nobody can sign in from outside yet - but an administrator is there: the next account is not stored as one, so it is none when the rights come on."""
    if first_way == "switched_on_and_off":
        panel.as_person(BOSS, "POST", "/account/rights", data={"on": "1"})
        panel.as_person(BOSS, "POST", "/account/rights", data={})
    else:
        data = {"username": "chief", "password": PW, "password2": PW, "outside_shown": "1"}
        panel.as_person(BOSS, "POST", "/account/create", data=data)
    assert _rows("SELECT is_admin, outside FROM users WHERE ha_id = ?", BOSS)[0]["is_admin"] == 1
    assert "m=acct_created" in _create(panel, GUEST, "second").headers["location"]
    assert _rows("SELECT is_admin FROM users WHERE ha_id = ?", GUEST) == [{"is_admin": 0}]
    if first_way == "switched_on_and_off":  # (the very first switch-on makes everybody there an administrator, whatever is stored)
        panel.as_person(BOSS, "POST", "/account/rights", data={"on": "1"})
        assert panel.as_person(GUEST, "GET", "/settings/backup.zip").status_code == 403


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


def test_the_reset_option_gives_everybody_their_rights_back_once(panel, monkeypatch):
    from carassistant import db, rights

    _switch_on()
    _create(panel, BOSS)
    assert panel.as_person(GUEST, "GET", "/").status_code == 200
    with db.tx() as conn:
        conn.execute("UPDATE users SET outside = 1 WHERE ha_id = ?", (GUEST,))
        assert not rights.reset_from_option(conn)  # (not asked for)
    monkeypatch.setenv("CARASSISTANT_RIGHTS_RESET", "true")
    with db.tx() as conn:
        assert rights.reset_from_option(conn)
    assert _rows("SELECT is_admin, outside, all_cars FROM users ORDER BY ha_owner DESC") == [
        {"is_admin": 1, "outside": 1, "all_cars": "edit"},  # the owner of Home Assistant keeps the way in from outside
        {"is_admin": 1, "outside": 0, "all_cars": "edit"},
    ]
    with db.tx() as conn:
        assert not rights.enabled(conn)
        db.set_setting(conn, rights.SWITCH, "1")
        assert not rights.reset_from_option(conn) and rights.enabled(conn)  # once: the option may stay on
    monkeypatch.setenv("CARASSISTANT_RIGHTS_RESET", "false")
    with db.tx() as conn:
        rights.reset_from_option(conn)
    monkeypatch.setenv("CARASSISTANT_RIGHTS_RESET", "true")
    with db.tx() as conn:
        assert rights.reset_from_option(conn)  # off and on again: it counts again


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
        db.set_setting(conn, "rights.on", "1")  # (roles exist only with rights per person)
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


# ------------------------------------------------------------------ the people of Home Assistant are listed before anybody switches anything


def test_the_people_are_listed_and_stay_current_with_the_switch_off(panel, monkeypatch):
    from carassistant import halive, hausers, worker

    worker.run_once({"publish": 0.0, "notify": 0.0}, 0.0)
    page = panel.as_person(BOSS, "GET", "/settings/system").text
    assert "Guest Example" in page
    assert f'name="ha" value="{BOSS}"' not in page  # "other people": the one who looks is not among them

    people = [*_people(), {"id": "c" * 32, "name": "Newcomer Example", "username": "new", "admin": False, "owner": False, "active": True}]
    monkeypatch.setattr(halive, "users", lambda *a, **k: people)
    monkeypatch.setattr(hausers, "_asked", 0.0)  # (some seconds later)
    assert "Newcomer Example" in panel.as_person(BOSS, "GET", "/settings/system").text  # opening the page asks


def test_a_rename_and_a_removal_in_home_assistant_show_beside_the_account(panel, monkeypatch):
    from carassistant import halive, hausers

    _switch_on()
    assert panel.as_person(GUEST, "GET", "/").status_code == 200  # the guest's account
    people = _people()
    people[1]["name"] = "Renamed Example"
    monkeypatch.setattr(halive, "users", lambda *a, **k: people)
    monkeypatch.setattr(hausers, "_asked", 0.0)
    page = panel.as_person(BOSS, "GET", "/settings/system").text
    assert "Home Assistant: Renamed Example" in page
    assert (
        _rows("SELECT display_name FROM users WHERE ha_id = ?", GUEST)[0]["display_name"] == "Guest Example"
    )  # the account keeps its name

    monkeypatch.setattr(halive, "users", lambda *a, **k: [_people()[0]])
    monkeypatch.setattr(hausers, "_asked", 0.0)
    assert "Home Assistant: not active there any more" in panel.as_person(BOSS, "GET", "/settings/system").text


def test_asking_again_writes_nothing_when_nothing_changed(env):
    from carassistant import db, hausers

    with db.tx() as conn:
        hausers.apply(conn, _people())
        hausers.create(conn, GUEST)
    with db.tx() as conn:
        before = conn.total_changes
        hausers.apply(conn, _people())
        assert conn.total_changes == before


def test_an_administrator_sets_the_own_password_on_the_own_card(panel, outside):
    _switch_on()
    assert panel.as_person(BOSS, "GET", "/").status_code == 200
    (boss,) = _rows("SELECT id FROM users")
    page = panel.as_person(BOSS, "GET", "/settings/user").text
    assert "/account/create" in page and 'value="boss"' in page  # the name is there, only the password is typed
    back = panel.as_person(BOSS, "GET", f"/settings/users/{boss['id']}")
    assert back.status_code == 303 and back.headers["location"].endswith("/settings/user#account")  # one place for the own account
    other = panel.as_person(BOSS, "POST", "/account/create", data={"username": "chief", "password": PW, "password2": PW + "x"})
    assert "pw_mismatch" in other.headers["location"]
    assert _create(panel, BOSS).status_code == 303
    (now,) = _rows("SELECT id, username, outside, pw_hash FROM users")
    assert (now["id"], now["username"], now["outside"]) == (boss["id"], "chief", 1) and now["pw_hash"]
    assert outside.post("/login", data={"username": "chief", "password": PW, "next": "/"}).status_code == 303
    page = panel.as_person(BOSS, "GET", "/settings/user").text
    assert "/account/create" not in page and "acct-pw-dlg" in page and 'id="users"' not in page  # (managing is under System)


def test_the_owner_of_home_assistant_stays_as_they_are(panel):
    second = "c" * 32
    _switch_on()
    assert _create(panel, BOSS).status_code == 303
    assert panel.as_person(GUEST, "GET", "/").status_code == 200
    boss = _rows("SELECT id FROM users WHERE ha_id = ?", BOSS)[0]["id"]
    guest = _rows("SELECT id FROM users WHERE ha_id = ?", GUEST)[0]["id"]
    made = panel.as_person(BOSS, "POST", f"/account/users/{guest}/access", data={"admin_shown": "1", "admin": "1"})
    assert made.status_code == 303 and second  # the guest is an administrator now
    before = _rows("SELECT * FROM users WHERE id = ?", boss)
    for url, data in (
        (f"/account/users/{boss}/access", {"admin_shown": "1"}),
        (f"/account/users/{boss}/access", {"outside_shown": "1"}),
        (f"/account/users/{boss}/access", {"ha": ""}),
        (f"/account/users/{boss}/password", {"new": PW + "-other"}),
        (f"/account/users/{boss}/passkeys/clear", {}),
        (f"/account/users/{boss}/delete", {}),
    ):
        r = panel.as_person(GUEST, "POST", url, data=data)
        assert "owner_fixed" in r.headers["location"], (url, data, r.headers["location"])
    assert _rows("SELECT * FROM users WHERE id = ?", boss) == before


def test_the_first_password_goes_to_the_account_one_already_has_with_the_switch_off_too(panel):
    from carassistant import db, hausers

    with db.tx() as conn:
        hausers.apply(conn, _people())
        uid = hausers.create(conn, BOSS)  # (made with the switch on, or with Create; the switch is off now)
    assert _create(panel, BOSS).status_code == 303
    assert _rows("SELECT id, username, outside FROM users") == [{"id": uid, "username": "chief", "outside": 1}]


def test_with_the_rights_off_home_assistant_is_asked_about_its_users_only_hourly(panel, monkeypatch):
    from carassistant import db, hausers, rights, worker

    age = lambda: _with(hausers.background_age)  # noqa: E731
    assert age() == hausers.FRESH_S  # no answer yet (Home Assistant may be starting): soon again
    _with(lambda conn: hausers.apply(conn, _people()))
    assert age() == hausers.IDLE_S
    _switch_on()
    assert age() == hausers.FRESH_S
    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, None)
        conn.execute("DELETE FROM users")
    assert age() == hausers.IDLE_S
    asked = []
    monkeypatch.setattr(hausers, "refresh", lambda max_age=hausers.FRESH_S: asked.append(max_age))
    worker.run_once({"publish": 0.0, "notify": 0.0}, 1.0)
    assert asked == [hausers.IDLE_S]


def test_a_person_with_a_way_of_their_own_is_still_checked_every_minute_with_the_rights_off(panel):
    from carassistant import db, hausers

    with db.tx() as conn:
        hausers.apply(conn, _people())
        uid = hausers.create(conn, "guest-id", "Guest")
    assert _with(hausers.background_age) == hausers.IDLE_S  # an account nobody can come in with from outside
    with db.tx() as conn:
        conn.execute("UPDATE users SET pw_hash = 'x', ha_owner = 0 WHERE id = ?", (uid,))
    assert _with(hausers.background_age) == hausers.FRESH_S  # deleted in Home Assistant: the way in closes within a minute
    with db.tx() as conn:
        conn.execute("UPDATE users SET ha_owner = 1 WHERE id = ?", (uid,))
    assert _with(hausers.background_age) == hausers.IDLE_S  # the owner of Home Assistant cannot be deleted there


def test_a_person_home_assistant_added_a_moment_ago_cannot_change_an_account(panel, outside, monkeypatch):
    """Rights on, an administrator user linked to nobody, and a user Home Assistant added after its list was last asked for: they are no administrator
    there, so they manage nobody - whatever the old list says."""
    import time

    from carassistant import accounts, db, halive, hausers

    with db.tx() as conn:
        hausers.apply(conn, _people())
        accounts.create_user(conn, "chief", PW, admin=True)
        db.set_setting(conn, "rights.on", "1")  # (roles exist only with rights per person)
    uid = _rows("SELECT id FROM users")[0]["id"]
    kid = "c" * 32
    more = [*_people(), {"id": kid, "name": "Kid Example", "username": "kid", "admin": False, "owner": False, "active": True}]
    monkeypatch.setattr(halive, "users", lambda *a, **k: more)
    monkeypatch.setattr(hausers, "_asked", time.monotonic())  # asked a moment ago: only a change may ask again at once
    new = "Another-Horse-9-Battery"
    panel.as_person(kid, "POST", f"/account/users/{uid}/password", data={"new": new})
    monkeypatch.setattr(hausers, "_asked", time.monotonic())
    panel.as_person(kid, "POST", "/account/password", data={"new": new, "new2": new})
    assert outside.post("/login", data={"username": "chief", "password": new, "next": "/"}).status_code != 303
    assert outside.post("/login", data={"username": "chief", "password": PW, "next": "/"}).status_code == 303


def _with(call):
    from carassistant import db

    with db.tx() as conn:
        return call(conn)


def test_without_rights_per_person_no_account_is_kept_for_being_an_administrator(env):
    from carassistant import accounts, db

    with db.tx() as conn:
        boss = accounts.create_user(conn, "boss", PW, admin=True, outside=True)
        other = accounts.create_user(conn, "other", PW)
        db.set_setting(conn, "rights.on", "1")
        with pytest.raises(accounts.AccountError):  # (with them one administrator who can get in stays)
            accounts.set_outside(conn, boss, False)
        with pytest.raises(accounts.AccountError):
            accounts.delete_user(conn, boss, other)
        db.set_setting(conn, "rights.on", None)
        accounts.set_outside(conn, boss, False)
        accounts.delete_user(conn, boss, other)
        assert accounts.get_user(conn, boss) is None
