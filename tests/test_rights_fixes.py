"""What the review before the release found about people and their accounts: one test each, so it does not come back."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PW = "Correct-Horse-7-Battery"
BOSS, GUEST, THIRD = "a" * 32, "b" * 32, "c" * 32
PANEL = "/api/hassio_ingress/abc123"


def _rows(sql, *args):
    from carassistant import db

    with db.tx() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _run(sql, *args):
    from carassistant import db

    with db.tx() as conn:
        conn.execute(sql, args)


@pytest.fixture()
def panel(env, monkeypatch):
    """The Home Assistant panel with an owner, a second person and a third one."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import auth_web, halive, hausers, web

    auth_web._failures.clear()
    auth_web._name_failures.clear()
    people = [
        {"id": BOSS, "name": "Boss", "username": "boss", "admin": True, "owner": True, "active": True},
        {"id": GUEST, "name": "Guest", "username": "guest", "admin": False, "owner": False, "active": True},
        {"id": THIRD, "name": "Third", "username": "third", "admin": True, "owner": False, "active": True},
    ]
    monkeypatch.setattr(halive, "users", lambda *a, **k: [dict(p) for p in people])
    monkeypatch.setattr(hausers, "_asked", 0.0)
    client = TestClient(web.app, client=("172.30.32.2", 5000), follow_redirects=False)

    def as_person(ha_id, method, url, **kw):
        headers = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": ha_id, **kw.pop("headers", {})}
        return client.request(method, url, headers=headers, **kw)

    client.as_person = as_person
    client.post_as = lambda ha_id, url, data=None: as_person(ha_id, "POST", url, data=data or {})
    client.people = people
    return client


def _rights_on():
    """Roles exist only with rights per person switched on."""
    from carassistant import db, rights

    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, "1")


def _boss(panel):
    panel.post_as(BOSS, "/account/create", {"username": "chief", "password": PW, "password2": PW})
    return _rows("SELECT id FROM users WHERE ha_id = ?", BOSS)[0]["id"]


def _add(panel, name):
    panel.post_as(BOSS, "/account/users/add", {"username": name, "password": PW, "outside": "1"})
    return _rows("SELECT id FROM users WHERE username = ?", name)[0]["id"]


def _account(uid):
    return _rows("SELECT ha_id, is_admin, outside, pw_hash IS NOT NULL AS pw FROM users WHERE id = ?", uid)[0]


def test_an_account_that_stood_alone_in_between_still_loses_its_ways_in_at_the_next_person(panel):
    _boss(panel)
    uid = _add(panel, "walker")
    for ha in (GUEST, "", GUEST):  # away and back to the SAME person: the password stays
        panel.post_as(BOSS, f"/account/users/{uid}/access", {"ha": ha})
    assert _account(uid) == {"ha_id": GUEST, "is_admin": 0, "outside": 1, "pw": 1}
    for ha in ("", THIRD):  # away and to SOMEBODY ELSE: nothing of the first one stays
        panel.post_as(BOSS, f"/account/users/{uid}/access", {"ha": ha})
    assert _account(uid) == {"ha_id": THIRD, "is_admin": 0, "outside": 0, "pw": 0}


def test_a_page_that_is_out_of_date_moves_nothing_it_did_not_touch(panel):
    _boss(panel)
    uid = _add(panel, "walker")
    _rights_on()  # (a role is moved only where roles exist)
    _run("UPDATE users SET outside = 0 WHERE id = ?", uid)  # switched off meanwhile, by somebody else
    old = {"admin_shown": "1", "was_admin": "0", "outside_shown": "1", "was_outside": "1", "outside": "1", "admin": "1"}
    panel.post_as(BOSS, f"/account/users/{uid}/access", old)
    assert _account(uid)["is_admin"] == 1 and _account(uid)["outside"] == 0


def test_a_car_right_that_was_not_touched_is_not_written(panel):
    _boss(panel)
    uid = _add(panel, "walker")
    _run("UPDATE users SET all_cars = 'edit' WHERE id = ?", uid)  # given meanwhile, by somebody else
    panel.post_as(BOSS, f"/account/users/{uid}/rights", {"was-all": "hidden", "all": "hidden"})
    assert _rows("SELECT all_cars FROM users WHERE id = ?", uid) == [{"all_cars": "edit"}]


def test_after_the_reset_there_are_no_roles_and_the_panel_may_open_a_way_in(panel, monkeypatch):
    from carassistant import db, rights

    _boss(panel)
    panel.post_as(BOSS, "/account/users/ha", {"ha": GUEST})
    monkeypatch.setenv("CARASSISTANT_RIGHTS_RESET", "true")
    with db.tx() as conn:
        assert rights.reset_from_option(conn)
    data = {"username": "second", "password": PW, "password2": PW, "outside_shown": "1", "outside": "1"}
    assert "acct_created" in panel.post_as(GUEST, "/account/create", data).headers["location"]
    assert _rows("SELECT outside, pw_hash IS NOT NULL AS pw FROM users WHERE ha_id = ?", GUEST) == [{"outside": 1, "pw": 1}]


def test_who_switches_the_rights_on_stays_an_administrator(panel):
    _boss(panel)
    panel.post_as(BOSS, "/account/users/ha", {"ha": THIRD})
    panel.post_as(BOSS, "/account/rights", {"on": "1"})
    uid = _rows("SELECT id FROM users WHERE ha_id = ?", THIRD)[0]["id"]
    panel.post_as(BOSS, f"/account/users/{uid}/access", {"admin_shown": "1"})
    panel.post_as(BOSS, "/account/rights", {})
    assert "m=saved" in panel.post_as(THIRD, "/account/rights", {"on": "1"}).headers["location"]
    assert panel.as_person(THIRD, "GET", "/settings/system").status_code == 200


def test_the_own_link_is_not_changed_from_under_ones_own_feet(panel):
    me = _boss(panel)
    _run("UPDATE users SET ha_owner = 0 WHERE id = ?", me)
    panel.people[0]["owner"] = False
    panel.people[2]["owner"] = True  # (a list without an owner is not taken over)
    panel.post_as(BOSS, "/account/rights", {"on": "1"})
    r = panel.post_as(BOSS, f"/account/users/{me}/access", {"ha": "", "back": "account"})
    assert "m=acct.own_link" in r.headers["location"]
    assert _account(me)["ha_id"] == BOSS


def test_while_the_rights_are_off_a_person_saves_their_own_settings(panel):
    _boss(panel)
    uid = _add(panel, "second")
    panel.post_as(BOSS, f"/account/users/{uid}/access", {"ha": THIRD})
    assert panel.post_as(THIRD, "/settings/notifications", {"service": "mobile_app_third"}).status_code == 303
    assert _rows("SELECT user_id FROM user_notify WHERE service = 'mobile_app_third'") == [{"user_id": uid}]  # not the first administrator


def test_the_links_of_a_backup_from_another_home_assistant_are_dropped_and_nothing_else(panel):
    from carassistant import db, hausers

    me = _boss(panel)
    elsewhere = [{"id": "f" * 32, "name": "New", "username": "new", "admin": True, "owner": True, "active": True}]
    with db.tx() as conn:
        db.set_setting(conn, hausers.RELINK, "1")  # (what a restore sets)
        hausers.apply(conn, elsewhere)
    assert _account(me) == {"ha_id": None, "is_admin": 1, "outside": 1, "pw": 1}


def test_a_restore_does_not_make_the_reset_happen_again(env, monkeypatch):
    from carassistant import backup, db, rights

    db.migrate()
    monkeypatch.setenv("CARASSISTANT_RIGHTS_RESET", "true")
    made = backup.create()
    backup.restore(made)
    with db.tx() as conn:
        assert rights.reset_from_option(conn) is False


def test_the_proxy_reads_the_car_the_way_the_service_does(env, monkeypatch):
    from carassistant import db, proxy

    db.migrate()
    _run("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Alpha', 'alpha', 'petrol')")
    assert proxy.identity([], "%63ar=1", "172.30.32.2")[0] == ("X-CA-Vehicle", "1")


def test_the_password_of_a_new_user_has_its_length(panel):
    _boss(panel)
    page = panel.as_person(BOSS, "GET", "/settings/system").text
    assert 'minlength=""' not in page


def test_a_person_who_is_gone_in_home_assistant_has_no_switches(panel):
    from carassistant import hausers

    _boss(panel)
    uid = _add(panel, "walker")
    panel.post_as(BOSS, f"/account/users/{uid}/access", {"ha": GUEST})
    panel.people.pop(1)
    hausers.forget()
    page = panel.as_person(BOSS, "GET", f"/settings/users/{uid}").text
    assert 'name="admin"' not in page and 'name="outside"' not in page and 'name="ha"' in page


def test_who_an_account_belonged_to_is_in_the_system_backup(env):
    from carassistant import accounts, backup, db

    db.migrate()
    with db.tx() as conn:
        uid = accounts.create_user(conn, "walker", PW)
        conn.execute("UPDATE users SET ha_was = ?, ha_owner = 1 WHERE id = ?", (GUEST, uid))
    made = backup.create()
    _run("UPDATE users SET ha_was = NULL, ha_owner = 0")
    backup.restore(made)
    assert _rows("SELECT ha_was, ha_owner FROM users WHERE id = ?", uid) == [{"ha_was": GUEST, "ha_owner": 1}]


def test_nobody_moves_themselves_from_their_account_onto_another_one(panel):
    _boss(panel)
    other = _add(panel, "walker")
    panel.post_as(BOSS, "/account/rights", {"on": "1"})
    third = panel.as_person(THIRD, "GET", "/")  # (a second administrator of Home Assistant arrives: an empty account)
    assert third.status_code in (200, 303, 404)
    held = _rows("SELECT id FROM users WHERE ha_id = ?", THIRD)[0]["id"]
    _run("UPDATE users SET is_admin = 1 WHERE username = 'walker'")
    _run("UPDATE users SET ha_id = ?, is_admin = 1 WHERE id = ?", GUEST, other)
    panel.post_as(BOSS, "/account/users/add", {"username": "spare", "password": PW})
    spare = _rows("SELECT id FROM users WHERE username = 'spare'")[0]["id"]
    assert f'value="{BOSS}"' not in panel.as_person(BOSS, "GET", f"/settings/users/{spare}").text
    r = panel.post_as(BOSS, f"/account/users/{spare}/access", {"ha": BOSS})
    assert "m=acct.ha_taken" in r.headers["location"]
    assert _rows("SELECT ha_id FROM users WHERE id = ?", spare) == [{"ha_id": None}]
    assert held


def test_the_page_of_the_owner_offers_exactly_what_can_be_saved(panel):
    from carassistant import db

    me = _boss(panel)
    panel.post_as(BOSS, "/account/users/ha", {"ha": THIRD})
    page = panel.as_person(THIRD, "GET", f"/settings/users/{me}").text  # (no rights per person: no roles - the way in is offered and saved)
    assert 'name="outside"' in page and 'name="admin"' not in page
    r = panel.post_as(THIRD, f"/account/users/{me}/access", {"outside_shown": "1", "was_outside": "1"})
    assert "m=saved" in r.headers["location"] and _rows("SELECT outside FROM users WHERE id = ?", me) == [{"outside": 0}]
    _rights_on()
    with db.tx() as conn:
        conn.execute("UPDATE users SET is_admin = 1 WHERE ha_id = ?", (THIRD,))
    page = panel.as_person(
        THIRD, "GET", f"/settings/users/{me}"
    ).text  # (with them the owner of Home Assistant keeps their account to themselves)
    assert 'name="outside"' not in page and 'name="admin"' not in page


def test_an_account_that_was_somebody_elses_is_not_taken_for_ones_own(panel):
    _boss(panel)
    me = _rows("SELECT id FROM users WHERE ha_id = ?", BOSS)[0]["id"]
    _run("UPDATE users SET ha_id = NULL, ha_owner = 0, ha_was = ? WHERE id = ?", THIRD, me)
    panel.post_as(BOSS, "/account/rights", {"on": "1"})
    assert _account(me)["pw"] == 1 and _account(me)["ha_id"] is None
    assert _rows("SELECT count(*) AS n FROM users WHERE ha_id = ?", BOSS) == [{"n": 1}]


# the update with users that were made by hand: nothing is guessed by a name, no second user is made unasked, and a user is claimed with its password


def _hand(name, admin=True):
    """A user as the released app made one by hand: a password, sign-in from outside, no person of Home Assistant."""
    from carassistant import accounts, db

    with db.tx() as conn:
        uid = accounts.create_user(conn, name, PW, outside=True)
        conn.execute("UPDATE users SET is_admin = ?, all_cars = 'edit' WHERE id = ?", (int(admin), uid))
    return uid


def _linked_to(ha_id):
    return [r["username"] for r in _rows("SELECT username FROM users WHERE ha_id = ?", ha_id)]


def _on(panel, ha_id):
    return panel.post_as(ha_id, "/account/rights", {"on": "1"}).headers["location"]


def _claim(panel, ha_id, name, password=PW):
    data = {"username": name, "password": password, "password2": password}
    return panel.post_as(ha_id, "/account/create", data).headers["location"]


def _count():
    return _rows("SELECT count(*) AS n FROM users")[0]["n"]


def _asked_home_assistant(panel):
    panel.as_person(THIRD, "GET", "/settings/user")


def test_nothing_is_guessed_by_a_name_and_no_second_user_is_made_unasked(panel):
    uid = _hand("third")  # (it carries a person's name - and still is nobody's)
    for ha_id in (THIRD, BOSS):
        assert "m=acct.ha_whose" in _on(panel, ha_id)
    assert _count() == 1 and _account(uid)["ha_id"] is None


def test_the_only_administrator_keeps_the_only_user_whatever_it_is_called(panel):
    panel.people[2]["admin"] = False
    _hand("walker")
    assert "m=saved" in _on(panel, BOSS)
    assert _linked_to(BOSS) == ["walker"] and _count() == 1


def test_a_user_is_claimed_with_its_name_and_password(panel):
    uid = _hand("Walker")
    _asked_home_assistant(panel)
    page = panel.as_person(THIRD, "GET", "/settings/user").text
    assert 'name="username" value=""' in page and "data-confirm=" in page
    assert "m=acct.claim_pw" in _claim(panel, THIRD, "walker", PW + "x")
    assert _count() == 1 and _account(uid)["ha_id"] is None
    assert "m=acct_created" in _claim(panel, THIRD, "walker")
    assert _linked_to(THIRD) == ["Walker"] and _count() == 1
    assert "m=saved" in _on(panel, THIRD)


def test_an_ordinary_person_of_home_assistant_claims_nothing(panel):
    uid = _hand("walker")
    _asked_home_assistant(panel)
    _rights_on()
    r = panel.post_as(GUEST, "/account/create", {"username": "walker", "password": PW, "password2": PW})
    assert r.status_code == 403 or "m=acct.need_admin" in r.headers["location"]
    assert _account(uid)["ha_id"] is None


def test_the_user_nobody_set_up_makes_way_for_the_claimed_one_and_its_settings_move(panel):
    hand = _hand("walker", admin=False)
    _asked_home_assistant(panel)
    panel.post_as(THIRD, "/account/users/ha", {"ha": BOSS})  # the + made an empty user for the owner
    empty = _rows("SELECT id FROM users WHERE ha_id = ?", BOSS)[0]["id"]
    _run("UPDATE users SET is_admin = 1, all_cars = 'edit' WHERE id = ?", empty)  # as the first switch-on leaves it
    _run("INSERT INTO user_prefs (user_id, key, value) VALUES (?, 'page_size', '100')", empty)
    assert "m=acct_created" in _claim(panel, BOSS, "walker")
    assert _linked_to(BOSS) == ["walker"] and _count() == 1
    assert _account(hand)["is_admin"] == 1 and _account(hand)["pw"] == 1
    assert _rows("SELECT user_id, value FROM user_prefs WHERE key = 'page_size'") == [{"user_id": hand, "value": "100"}]


def test_a_second_user_with_a_password_of_ones_own_stays_when_the_first_is_claimed(panel):
    old = _hand("walker")
    _asked_home_assistant(panel)
    assert "m=acct_created" in _claim(panel, BOSS, "newname")  # (a new name: a new user, also the owner's)
    made = _rows("SELECT id FROM users WHERE ha_id = ?", BOSS)[0]["id"]
    assert made != old and "m=acct_created" in _claim(panel, BOSS, "walker")  # ... and it can still be put right
    assert _linked_to(BOSS) == ["walker"] and _account(made)["ha_id"] is None and _account(made)["pw"] == 1


def test_from_outside_the_rights_are_not_switched_on_for_a_user_of_nobody(panel):
    from carassistant import db, hausers, web

    _hand("walker")
    with db.tx() as conn:
        hausers.apply(conn, [dict(p) for p in panel.people])
    out = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers={"Origin": "https://car.example.com"})
    out.post("/login", data={"username": "walker", "password": PW, "next": "/"})
    assert "m=acct.ha_inside" in out.post("/account/rights", data={"on": "1"}).headers["location"]
    assert _rows("SELECT count(*) AS n FROM settings WHERE key = 'rights.on'") == [{"n": 0}]


def test_a_refused_quick_change_is_never_shown_as_saved():
    """A switch saves on its own: the script must read every refusal of an account as one, else it says *Saved* and the reason is never shown."""
    script = (Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static" / "app.js").read_text()
    found = re.search(r"var ok = r\.ok && !/(.+?)/\.test\(r\.url", script)
    refused = re.compile(found.group(1))
    for key in ("acct.ha_whose", "acct.ha_inside", "acct.ha_list", "acct.pw_weak", "err.value"):
        assert refused.search(f"/settings/system?m={key}#users"), key
    assert not refused.search("/settings/system?m=saved#users") and not refused.search("/settings/user?m=acct_created")


def test_a_mistyped_name_can_be_put_right_from_ones_own_card(panel):
    hand = _hand("walker")
    _asked_home_assistant(panel)
    assert "m=acct_created" in _claim(panel, BOSS, "walkr")  # a slip: a new user
    page = panel.as_person(BOSS, "GET", "/settings/user").text
    assert 'data-open="acct-claim-dlg"' in page and 'action="/api/hassio_ingress/abc123/account/claim"' in page
    wrong = panel.post_as(BOSS, "/account/claim", {"username": "walker", "password": PW + "x"}).headers["location"]
    assert "m=acct.claim_pw" in wrong and _account(hand)["ha_id"] is None
    assert "m=saved" in panel.post_as(BOSS, "/account/claim", {"username": "walker", "password": PW}).headers["location"]
    assert _linked_to(BOSS) == ["walker"]
    slip = _rows("SELECT id FROM users WHERE username = 'walkr'")[0]["id"]  # it stays, as a user of nobody, until it is deleted
    panel.post_as(BOSS, f"/account/users/{slip}/delete")
    assert _count() == 1 and 'data-open="acct-claim-dlg"' not in panel.as_person(BOSS, "GET", "/settings/user").text


def test_an_empty_user_beside_an_administrator_is_no_dead_end(panel):
    _hand("walker")
    _asked_home_assistant(panel)
    panel.post_as(BOSS, "/account/users/ha", {"ha": THIRD})  # the + made an empty ordinary user for the second administrator
    assert "m=acct.ha_whose" in _on(panel, THIRD)
    assert 'data-open="acct-claim-dlg"' in panel.as_person(THIRD, "GET", "/settings/user").text
    panel.post_as(THIRD, "/account/claim", {"username": "walker", "password": PW})
    assert _linked_to(THIRD) == ["walker"] and _count() == 1 and "m=saved" in _on(panel, THIRD)


def test_claiming_closes_the_way_in_when_asked_and_never_opens_one(panel):
    hand = _hand("walker")
    _asked_home_assistant(panel)
    data = {"username": "walker", "password": PW, "password2": PW, "outside_shown": "1"}
    panel.post_as(BOSS, "/account/create", data)  # the switch off
    assert _account(hand)["ha_id"] == BOSS and _account(hand)["outside"] == 0


def test_an_ordinary_person_takes_over_nobody(panel):
    hand = _hand("walker")
    _asked_home_assistant(panel)
    _rights_on()
    r = panel.post_as(GUEST, "/account/claim", {"username": "walker", "password": PW})
    assert _account(hand)["ha_id"] is None and ("m=acct.claim_pw" in r.headers.get("location", "") or r.status_code == 403)


def test_without_rights_per_person_somebody_with_no_account_looks_after_the_others(panel):
    me = _boss(panel)
    _add(panel, "walker")
    other = _rows("SELECT id FROM users WHERE username = 'walker'")[0]["id"]
    r = panel.post_as(GUEST, f"/account/users/{other}/password", {"new": "another long pass phrase 77"})
    assert "m=pw_changed" in r.headers["location"]
    assert "m=user_deleted" in panel.post_as(GUEST, f"/account/users/{other}/delete").headers["location"]
    page = panel.as_person(GUEST, "GET", f"/settings/users/{me}").text
    assert 'id="ud"' not in page and "/delete" not in page.split("<main", 1)[1]  # (the owner's account is deleted by nobody: not offered)


def test_a_role_nobody_is_shown_is_not_changed_without_rights_per_person(panel):
    _boss(panel)
    hand = _hand("walker")
    panel.post_as(BOSS, f"/account/users/{hand}/access", {"admin_shown": "1", "was_admin": "1"})
    assert _rows("SELECT is_admin FROM users WHERE id = ?", hand) == [{"is_admin": 1}]
