"""Settings -> User for administrators (users_web.py): the switch *rights per person*, the page of one person, and the own password at the first sign-in."""

import pytest
from fastapi.testclient import TestClient

BOSS, GUEST = "a" * 32, "b" * 32
PANEL = "/api/hassio_ingress/abc123"
HEAD = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": BOSS}
OTHER = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": GUEST}
PW = "correct horse battery staple"
NEW = "another long pass phrase 77"


def _rows(sql, *args):
    from carassistant import db

    with db.tx() as conn:
        return [dict(r) for r in conn.execute(sql, args)]


@pytest.fixture()
def panel(env, monkeypatch):
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import halive, hausers, web

    people = [
        {"id": BOSS, "name": "Boss", "username": "boss", "admin": True, "owner": True, "active": True},
        {"id": GUEST, "name": "Guest", "username": "guest", "admin": False, "owner": False, "active": True},
    ]
    monkeypatch.setattr(halive, "users", lambda *a, **k: list(people))
    monkeypatch.setattr(hausers, "_asked", 0.0)
    client = TestClient(web.app, client=("172.30.32.2", 5000), follow_redirects=False)
    client.people = people
    assert client.post("/vehicles", data={"name": "Alpha Wagon", "fuel_type": "petrol", "fuel2_type": ""}, headers=HEAD).status_code == 303
    return client


def post(client, url, data=None, headers=HEAD):
    return client.post(url, data=data or {}, headers=headers)


def uid_of(ha_id):
    return _rows("SELECT id FROM users WHERE ha_id = ?", ha_id)[0]["id"]


def test_switching_on_links_the_one_who_switches_and_lists_the_others(panel):
    assert post(panel, "/account/create", {"username": "chief", "password": PW, "password2": PW}).status_code == 303
    r = post(panel, "/account/rights", {"on": "1", "me": "1"})
    assert r.status_code == 303 and "m=saved" in r.headers["location"]
    assert _rows("SELECT ha_id, ha_admin FROM users WHERE username = 'chief'") == [{"ha_id": BOSS, "ha_admin": 1}]
    page = panel.get("/settings/system", headers=HEAD).text
    assert "Guest" in page and "/account/users/ha" in page  # not added as a user by switching on
    assert _rows("SELECT is_admin FROM users") == [{"is_admin": 1}]  # who was a user is an administrator
    post(panel, "/account/users/ha", {"ha": GUEST})
    assert _rows("SELECT is_admin, outside, pw_hash IS NOT NULL AS pw, all_cars FROM users WHERE ha_id = ?", GUEST) == [
        {"is_admin": 0, "outside": 0, "pw": 0, "all_cars": None}
    ]
    assert panel.get(f"/settings/users/{uid_of(GUEST)}", headers=HEAD).status_code == 200


def make_user(panel, ha_id=GUEST):
    """The one of Home Assistant as an ordinary user: added if they are none yet, and no administrator."""
    if not _rows("SELECT 1 FROM users WHERE ha_id = ?", ha_id):
        post(panel, "/account/users/ha", {"ha": ha_id})
    uid = uid_of(ha_id)
    assert post(panel, f"/account/users/{uid}/access", {"admin_shown": "1"}).status_code == 303
    return uid


def test_switching_on_needs_the_list_of_home_assistant(panel, monkeypatch):
    from carassistant import halive

    monkeypatch.setattr(halive, "users", lambda *a, **k: None)
    r = post(panel, "/account/rights", {"on": "1"})
    assert "m=acct.ha_list" in r.headers["location"]
    assert _rows("SELECT value FROM settings WHERE key = 'rights.on'") == []


def test_without_rights_per_person_anybody_switches_them_on_and_is_then_an_administrator(panel):
    assert post(panel, "/account/rights", {"on": "1"}, headers=OTHER).status_code == 303
    assert _rows("SELECT value FROM settings WHERE key = 'rights.on'") == [{"value": "1"}]
    assert _rows("SELECT is_admin FROM users WHERE ha_id = ?", GUEST) == [{"is_admin": 1}]  # (nobody locks themselves out)


def test_switching_on_needs_to_know_who_switches(panel):
    """A panel that names nobody: with the rights on, nobody who comes through it could be told apart - that would lock everybody out."""
    r = post(panel, "/account/rights", {"on": "1"}, headers={"X-Ingress-Path": PANEL})
    assert "m=acct.ha_list" in r.headers["location"]
    assert _rows("SELECT value FROM settings WHERE key = 'rights.on'") == []


def test_the_rights_of_a_person_are_saved_and_hold(panel):
    post(panel, "/account/rights", {"on": "1"})
    uid = make_user(panel)
    car = _rows("SELECT id FROM vehicles")[0]["id"]
    assert panel.get(f"/v/{car}", headers=OTHER).status_code == 404  # added after switching on: no car yet
    form = {"all": "hidden", f"car-{car}": "view", f"a-{car}-fuel": "edit", f"a-{car}-trips": "hidden", f"a-{car}-overview": "hidden"}
    assert post(panel, f"/account/users/{uid}/rights", form).status_code == 303
    assert _rows("SELECT area, level FROM user_areas ORDER BY area") == [
        {"area": "fuel", "level": "edit"},
        {"area": "trips", "level": "hidden"},
    ]
    assert panel.get(f"/v/{car}", headers=OTHER).status_code == 200
    assert panel.get(f"/v/{car}/trips", headers=OTHER).status_code == 403
    page = panel.get(f"/settings/users/{uid}", headers=HEAD).text
    assert f'name="a-{car}-fuel"' in page
    # nobody gives themselves more
    assert post(panel, f"/account/users/{uid}/rights", {"all": "edit"}, headers=OTHER).status_code == 403
    assert panel.get(f"/settings/users/{uid}", headers=OTHER).status_code == 403
    assert post(panel, f"/account/users/{uid}/access", {"admin_shown": "1", "admin": "1"}, headers=OTHER).status_code == 403


def test_more_administrators_but_never_none(panel):
    post(panel, "/account/rights", {"on": "1"})
    post(panel, "/account/users/ha", {"ha": GUEST})
    uid = uid_of(GUEST)
    post(panel, f"/account/users/{uid}/access", {"admin_shown": "1", "admin": "1"})
    assert _rows("SELECT is_admin FROM users WHERE id = ?", uid) == [{"is_admin": 1}]
    assert panel.get("/settings/system", headers=OTHER).status_code == 200
    post(panel, f"/account/users/{uid}/access", {"admin_shown": "1"})
    assert _rows("SELECT is_admin FROM users WHERE id = ?", uid) == [{"is_admin": 0}]


def test_a_password_set_by_somebody_else_is_changed_at_the_first_sign_in_from_outside(panel):
    from carassistant import web

    post(panel, "/account/create", {"username": "chief", "password": PW, "password2": PW})
    post(panel, "/account/users/add", {"username": "guest", "password": PW, "outside": "1"})
    assert _rows("SELECT must_change FROM users WHERE username = 'guest'") == [{"must_change": 1}]
    out = TestClient(web.app, client=("203.0.113.7", 5000), follow_redirects=False)
    site = {"Origin": "http://testserver"}
    assert out.post("/login", data={"username": "guest", "password": PW}, headers=site).status_code == 303
    for url in ("/", "/settings/user", "/vehicles"):
        r = out.get(url)
        assert r.status_code == 303 and r.headers["location"].endswith("/password"), url
    assert out.post("/settings/haptics", data={}, headers=site).status_code == 403
    assert out.get("/password").status_code == 200
    assert out.post("/password", data={"new": PW, "new2": PW}, headers=site).status_code == 400  # never the same again
    assert out.post("/password", data={"new": NEW, "new2": NEW}, headers=site).status_code == 303
    assert out.get("/").status_code in (200, 303) and _rows("SELECT must_change FROM users WHERE username = 'guest'") == [
        {"must_change": 0}
    ]
    assert not out.get("/").headers.get("location", "").endswith("/password")


def test_outside_is_only_switched_with_an_own_password(panel):
    post(panel, "/account/rights", {"on": "1"})
    post(panel, "/account/users/ha", {"ha": GUEST})
    uid = uid_of(GUEST)
    post(panel, f"/account/users/{uid}/access", {"outside_shown": "1", "outside": "1"})
    from carassistant import accounts, db

    with db.tx() as conn:
        assert not accounts.may_enter(conn, uid)  # no password, no way in - whatever the switch says
    post(panel, f"/account/users/{uid}/password", {"new": PW})
    with db.tx() as conn:
        assert accounts.may_enter(conn, uid)
    post(panel, f"/account/users/{uid}/access", {"outside_shown": "1"})
    with db.tx() as conn:
        assert not accounts.may_enter(conn, uid)


def test_a_new_person_starts_with_nothing_once_people_are_told_apart(panel):
    post(panel, "/account/create", {"username": "chief", "password": PW, "password2": PW})
    post(panel, "/account/rights", {"on": "1"})
    r = post(panel, "/account/users/add", {"username": "newone", "password": PW})
    row = _rows("SELECT id, outside, all_cars, must_change FROM users WHERE username = 'newone'")[0]
    assert (row["outside"], row["all_cars"], row["must_change"]) == (0, None, 1)
    assert r.headers["location"].split("?")[0].endswith(f"/settings/users/{row['id']}")


def test_the_role_of_a_new_user_is_chosen_only_with_rights_per_person(panel):
    post(panel, "/account/create", {"username": "chief", "password": PW, "password2": PW})
    assert 'name="role"' not in panel.get("/settings/system", headers=HEAD).text
    post(panel, "/account/users/add", {"username": "before", "password": PW, "role": "admin"})
    assert _rows("SELECT is_admin FROM users WHERE username = 'before'") == [
        {"is_admin": 0}
    ]  # no roles to choose: no administrator by a form field
    post(panel, "/account/rights", {"on": "1"})
    assert 'name="role"' in panel.get("/settings/system", headers=HEAD).text
    r = post(panel, "/account/users/add", {"username": "boss2", "password": PW, "role": "admin"})
    assert r.headers["location"].split("?")[0].endswith("/settings/system")
    assert _rows("SELECT is_admin, outside, must_change FROM users WHERE username = 'boss2'") == [
        {"is_admin": 1, "outside": 0, "must_change": 1}
    ]
    post(panel, "/account/users/add", {"username": "plain", "password": PW, "role": "user"})
    assert _rows("SELECT is_admin, all_cars FROM users WHERE username = 'plain'") == [{"is_admin": 0, "all_cars": None}]


def test_an_ordinary_person_chooses_their_own_password_before_anybody_can_sign_in_from_outside(panel):
    """Nobody can sign in from outside yet: a normal person is not shown the form for the FIRST account (it would refuse them) but one for their own
    password. The password alone opens nothing: an administrator switches the way in from outside on."""
    post(panel, "/account/rights", {"on": "1"})
    uid = make_user(panel)
    car = _rows("SELECT id FROM vehicles")[0]["id"]
    post(panel, f"/account/users/{uid}/rights", {"all": "hidden", f"car-{car}": "view"})
    page = panel.get("/settings/user", headers=OTHER).text
    assert "/account/password" in page and "/account/create" not in page
    r = post(panel, "/account/password", {"new": PW, "new2": PW}, headers=OTHER)
    assert "m=pw_changed" in r.headers["location"]
    assert _rows("SELECT outside, pw_hash IS NOT NULL AS pw FROM users WHERE id = ?", uid) == [{"outside": 0, "pw": 1}]
    assert "/account/create" in panel.get("/settings/user", headers=HEAD).text  # the administrator still sets up the own way in here
