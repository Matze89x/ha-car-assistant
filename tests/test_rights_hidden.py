# ruff: noqa: F811  (the fixture ``world`` comes from the tests of the table and is named again by every test that asks for it)
"""What belongs to the whole app is not shown to an ordinary person: the notes about updates, the server's figures and the installed packages on About, the way
to the online services, the settings tabs - and, on a page one may only look at, no words that ask for an entry."""

import json
import re

from test_rights_table import HOME, get, give, world  # noqa: F401  (``world`` is a fixture)

PENDING = {
    "app": "99.0.0",
    "plugins": 1,
    "plugin_list": "Example",
    "plugins_car": "",
    "plugins_n": 1,
    "plugins_kind_car": "",
    "plugins_one": 0,
    "integrations_n": 0,
    "integrations_one": 0,
    "integrations_car": "",
    "new": 0,
}


def test_update_notes_and_the_servers_facts_are_for_administrators(world, monkeypatch):
    from carassistant import appupdate

    monkeypatch.setattr(appupdate, "pending", lambda: PENDING)
    give(world.a, "edit")
    mine, boss = get(world, "/about"), world.get("/about", headers=world.boss)
    assert mine.status_code == 200 and boss.status_code == 200
    for mark in ('class="sb-upd"', "about-glance", "about-inst", "/about/data"):
        assert mark in boss.text, mark
        assert mark not in mine.text, mark
    assert mine.text.count('class="ab-col"') == 2  # (still two columns)


def test_the_settings_of_the_car_and_the_app_have_no_tab(world):
    give(world.a, "edit")
    page = get(world, "/settings/user").text
    assert "/settings/system" not in page and "/settings/car" not in page
    assert "/settings/system" in world.get("/settings/user", headers=world.boss).text


def _outside(follow=False):
    """An account that signs in from outside and is stored as no administrator, with rights per person switched off."""
    from fastapi.testclient import TestClient

    from carassistant import accounts, auth_web, db, rights, web

    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, None)
        accounts.create_user(conn, "boss-outside", "Outside-Boss-2026!", admin=True)
        uid = accounts.create_user(conn, "family", "Family-Of-Four-2026!")
        token = accounts.create_session(conn, uid)
    client = TestClient(web.app, client=("203.0.113.9", 4000), follow_redirects=follow)
    client.cookies.set(auth_web.COOKIE, token)
    return client


def test_without_rights_per_person_every_signed_in_account_may_everything(world, monkeypatch):
    """The owner's rule: rights per person off = there are no administrators and no users. Whoever is signed in is offered everything and may do it."""
    from carassistant import addons, appupdate, db
    from test_table_page_extras import PKG

    monkeypatch.setattr(appupdate, "pending", lambda: PENDING)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        addons.add(conn, world.a, addons.parse_package(json.dumps(PKG).encode()), source, "0" * 64)
    outside = _outside(follow=True)
    page = outside.get("/settings/user").text
    assert "/settings/system" in page and 'class="sb-upd"' in page
    for url in ("/settings/system", "/settings/car", "/integrations", "/vehicles", "/about", "/settings/region"):
        answer = outside.get(url)
        assert answer.status_code == 200 and "data-view-only" not in answer.text and "data-limited" not in answer.text, url
    assert "#vbackup-dlg" in outside.get("/vehicles").text
    assert "/integrations/tbl-extras/active" in outside.get(f"/v/{world.a}/integrations").text
    for path in ("/settings/backup.zip", "/settings/pre-update.db"):
        assert outside.get(path).status_code == 200, path
    origin = {"Origin": "http://testserver"}
    for path, data in (
        ("/settings/units", {"units": "us"}),
        ("/settings/timezone", {"tz": "Asia/Tokyo"}),
        ("/settings/external-url/ack", {}),
    ):
        assert outside.post(path, data=data, headers=origin).status_code == 200, path
    assert outside.post(f"/v/{world.a}/delete", data={"back": "vehicles"}, headers=origin).status_code == 200
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (world.a,)).fetchone() is None


def test_without_rights_per_person_nobody_gets_in_without_signing_in(world):
    """No roles does not mean no door: from outside everything still asks for a sign-in."""
    from fastapi.testclient import TestClient

    from carassistant import db, web

    _outside()
    nobody = TestClient(web.app, client=("203.0.113.9", 4000), follow_redirects=False)
    for url in ("/", "/settings/system", "/settings/backup.zip", "/settings/pre-update.db", "/vehicles", f"/v/{world.a}"):
        answer = nobody.get(url)
        assert answer.status_code == 303 and answer.headers["location"].startswith("/login"), url
    origin = {"Origin": "http://testserver"}
    for url in ("/settings/reset", "/settings/units", f"/v/{world.a}/delete", "/account/users/add", "/account/rights"):
        assert nobody.post(url, data={"confirm": "RESET"}, headers=origin).status_code == 401, url
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (world.a,)).fetchone() is not None


def test_without_rights_per_person_no_role_is_shown(world):
    from carassistant import accounts, db

    outside = _outside(follow=True)
    with db.tx() as conn:
        boss = conn.execute("SELECT id FROM users WHERE username = 'boss-outside'").fetchone()[0]
    people = outside.get("/settings/system").text
    assert 'id="users"' in people and ">Admin</span>" not in people
    assert 'value="Administrator"' not in outside.get("/settings/user").text and 'value="User"' not in outside.get("/settings/user").text
    theirs = outside.get(f"/settings/users/{boss}").text
    assert 'name="admin"' not in theirs and "Administrators see and change everything" not in theirs
    assert 'name="all"' in theirs  # (the rights can be prepared; they count once switched on)
    assert accounts  # (the accounts above)


def test_who_only_looks_is_not_asked_to_enter_anything(world):
    give(world.a, "view")
    page = get(world, f"/v/{world.a}/appointments", follow_redirects=True).text
    assert "add one" not in page and "anzulegen" not in page
    assert "/fuel/import" not in get(world, f"/v/{world.a}/fuel", follow_redirects=True).text
    assert "/settings/system#online" not in get(world, f"/v/{world.a}/map", follow_redirects=True).text
    assert HOME  # (the person comes through the panel)


def test_the_get_started_list_asks_only_for_what_the_person_may_do(world):
    give(world.a, "view")
    assert "/start/" not in get(world, f"/v/{world.a}", follow_redirects=True).text
    give(world.a, "edit")
    page = get(world, f"/v/{world.a}", follow_redirects=True).text
    assert "/start/odometer" in page and "/start/connect" not in page  # (connecting a car is for administrators)
    assert "/start/connect" in world.get(f"/v/{world.a}", headers=world.boss, follow_redirects=True).text


def test_who_only_looks_keeps_the_export_of_the_trips(world):
    give(world.a, "view")
    page = get(world, f"/v/{world.a}/trips", follow_redirects=True).text
    assert "trips-export.csv" in page and "trips-export.pdf" in page
    assert "trips-import" not in page and "trips-csv" not in page


def test_a_switched_off_function_offers_the_switch_to_administrators_only(world):
    from carassistant import db, modules

    give(world.a, "edit")
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, world.a, "fuel", False)
    mine = get(world, f"/v/{world.a}/fuel", follow_redirects=True).text
    boss = world.get(f"/v/{world.a}/fuel", headers=world.boss, follow_redirects=True).text
    assert "An administrator can switch it on again" in mine and "/integrations" not in mine.split("<main", 1)[1]
    assert "/integrations" in boss.split("<main", 1)[1]


def test_the_way_to_the_cars_own_system_is_offered_to_who_may_send_it(world, monkeypatch):
    from carassistant import db, navproviders
    from carassistant import status as vehicle_status

    with db.tx() as conn:
        db.set_setting(conn, vehicle_status.MAP_SETTING, "1")
    rows = [{"key": "plugin:1", "name": "Own Navigation", "plugin": True}]
    monkeypatch.setattr(navproviders, "options", lambda *a, **k: (rows, "plugin:1"))
    give(world.a, "edit")
    assert "Own Navigation" not in get(world, f"/v/{world.a}/map", follow_redirects=True).text
    assert "Own Navigation" in world.get(f"/v/{world.a}/map", headers=world.boss, follow_redirects=True).text


def test_the_buttons_on_the_rows_of_a_package_are_for_administrators(world, monkeypatch):
    from carassistant import addons, db, pagemods, pluginsvc
    from test_table_page_extras import PKG, ROWS

    give(world.a, "edit")
    manifest = addons.parse_package(json.dumps(PKG).encode())
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, world.a, manifest, source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        for addr, name, faults, symbol in ROWS:
            pagemods.add(conn, world.a, "tbl-extras", manifest["pages"][0], {"addr": addr, "name": name, "n": faults, "symbol": symbol})
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    url = f"/v/{world.a}/pages/tbl-extras/scan"
    mine = get(world, url, follow_redirects=True)
    boss = world.get(url, headers=world.boss, follow_redirects=True)
    assert mine.status_code == 200 and "Gearbox" in mine.text
    assert "button/clear" in boss.text and "button/clear" not in mine.text


def test_who_only_looks_can_still_open_a_drive(world):
    from carassistant import db

    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km, source) VALUES(?, '2026-01-05', '07:00', '07:30', 12, 'manual')",
            (world.a,),
        )
        trip = conn.execute("SELECT max(id) FROM trips").fetchone()[0]
    give(world.a, "view")
    assert f'/trips/{trip}"' in get(world, f"/v/{world.a}/trips", follow_redirects=True).text


def test_the_passport_links_go_by_the_right_on_the_passport(world):
    give(world.a, "view", passport="edit")
    assert "mode=form" in get(world, f"/v/{world.a}/vehicle", follow_redirects=True).text
    give(world.a, "edit", passport="view")
    assert "mode=form" not in get(world, f"/v/{world.a}/vehicle", follow_redirects=True).text


def test_the_app_of_the_cars_own_system_is_not_chosen_for_who_may_not_send(world, monkeypatch):
    from carassistant import map_web, navproviders, rights

    rows = [{"key": "plugin:1", "name": "Own Navigation", "plugin": True}, {"key": "google", "name": "Google Maps", "plugin": False}]
    monkeypatch.setattr(navproviders, "options", lambda *a, **k: (rows, "plugin:1"))
    monkeypatch.setattr(rights, "limited_now", lambda: True)
    offered, first = map_web._providers(None, world.a)
    assert [r["key"] for r in offered] == ["google"] and first == "google"


def test_a_link_to_edit_something_leads_who_only_looks_to_the_page(world):
    give(world.a, "view")
    for page in (f"/v/{world.a}/fuel?edit=1&kind=second", f"/v/{world.a}/appointments?edit=1", f"/v/{world.a}/tires?edit=1&ps=summer"):
        answer = get(world, page, follow_redirects=False)
        assert answer.status_code == 303, page
        assert (
            answer.headers["location"].startswith(HOME["X-Ingress-Path"] + "/v/alpha-wagon/") and "edit=" not in answer.headers["location"]
        )
    give(world.a, "edit")
    assert get(world, f"/v/{world.a}/appointments?edit=1", follow_redirects=False).status_code == 200


def test_what_stood_only_in_an_edit_form_is_said_to_who_only_looks(world):
    from carassistant import db

    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, amount, notes) VALUES(?, '2026-01-05', 40, 'Note of a fill-up')", (world.a,))
        conn.execute("INSERT INTO parts(vehicle_id, date, name, notes) VALUES(?, '2026-01-05', 'Wiper', 'Note of a part')", (world.a,))
        conn.execute(
            "INSERT INTO counters(vehicle_id, name, kind, start_date, start_km, end_km) VALUES(?, 'Holiday', 'private', '2026-01-05', 1111, 2222)",
            (world.a,),
        )
        conn.execute(
            "INSERT INTO fixed_costs(vehicle_id, start_date, title, cost, cost_kind, tariff, parking) VALUES(?, '2026-01-05', 'Cover', 300, 'insurance', 'Basic tariff', 'Own garage')",
            (world.a,),
        )
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_km, end_km, distance_km, source) VALUES(?, '2026-01-05', '07:00', '07:30', 3333, 3345, 12, 'manual')",
            (world.a,),
        )
        trip = conn.execute("SELECT max(id) FROM trips").fetchone()[0]
    give(world.a, "view")
    for url, words in (
        ("/fuel", ("Note of a fill-up",)),
        ("/parts", ("Note of a part",)),
        ("/trips?tab=counters", ("1,111", "2,222")),
        ("/fixed", ("Basic tariff", "Own garage")),
        (f"/trips/{trip}", ("3,333", "3,345")),
    ):
        page = get(world, f"/v/{world.a}{url}", follow_redirects=True).text.split("<main", 1)[1]
        page = re.sub(
            r"<form\b.*?</form>", "", page, flags=re.S
        )  # (a form is not there for who only looks: the values in its fields do not count)
        for word in words:
            assert word in page, (url, word)


def test_a_refused_post_is_not_turned_into_a_page_and_the_note_is_the_administrators(world):
    from carassistant import db, rights

    give(world.a, "view")
    answer = world.post(f"/v/{world.a}/fuel?edit=1", headers=HOME, data={"date": "2026-01-05", "amount": "1"}, follow_redirects=False)
    assert answer.status_code == 403
    outside = _outside()
    with db.tx() as conn:  # (with rights per person the note is the administrators' to put away)
        db.set_setting(conn, rights.SWITCH, "1")
    origin = {"Origin": "http://testserver"}
    assert outside.post("/settings/external-url/ack", headers=origin).status_code == 403
