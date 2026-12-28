"""The one check in front of every route (rights.require, rights_table.py): no route is open by accident, a person only reaches the cars and areas they were
given, and another car's name is on no page, in no list and in no message."""

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

BOSS, GUEST = "a" * 32, "b" * 32
PANEL = "/api/hassio_ingress/abc123"
HOME = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": GUEST}


def _routes():
    from carassistant import web

    def walk(routes):
        for r in routes:
            yield r
            inner = getattr(r, "routes", None) or getattr(getattr(r, "original_router", None), "routes", None)
            if inner:
                yield from walk(inner)

    return {(m, r.path) for r in walk(web.app.routes) if isinstance(r, APIRoute) for m in r.methods - {"HEAD"}}


def test_every_route_is_named_in_the_table_and_every_line_has_its_route(env):
    from carassistant import rights_table

    there = _routes()
    assert len(there) > 400  # (the walk found the app, not a corner of it)
    assert there - set(rights_table.RULES) == set(), "a new route: say in rights_table.py what it asks of a person"
    assert set(rights_table.RULES) - there == set(), "lines of routes that are gone"


def test_the_words_of_the_table(env):
    from carassistant import rights, rights_table

    plain = {"public", "token", "signed", "admin"}
    for key, rule in rights_table.RULES.items():
        if rule in plain:
            continue
        area, _, level = rule.partition(":")
        assert area in (*rights.AREAS, "car", "package", "entry") and level in ("view", "edit"), key
        assert "{vid}" in key[1] or key == ("GET", "/app/{token}"), f"{key} asks for a right on a car the path does not name"


@pytest.fixture()
def world(env, monkeypatch):
    """Rights per person on; two cars; the guest comes through the panel."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import db, halive, hausers, rights, web

    people = [
        {"id": BOSS, "name": "Boss", "username": "boss", "admin": True, "owner": True, "active": True},
        {"id": GUEST, "name": "Guest", "username": "guest", "admin": False, "owner": False, "active": True},
    ]
    monkeypatch.setattr(halive, "users", lambda *a, **k: people)
    monkeypatch.setattr(hausers, "_asked", 0.0)
    client = TestClient(web.app, client=("172.30.32.2", 5000), follow_redirects=False)
    boss = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": BOSS}
    cars = []
    for name in ("Alpha Wagon", "Bravo Coupe"):
        assert client.post("/vehicles", data={"name": name, "fuel_type": "petrol", "fuel2_type": ""}, headers=boss).status_code == 303
    with db.tx() as conn:
        cars = [r["id"] for r in conn.execute("SELECT id FROM vehicles ORDER BY id")]
        db.set_setting(conn, rights.SWITCH, "1")
        hausers.apply(conn, people)
    assert client.get("/more", headers=HOME).status_code in (200, 403)  # (the guest's account is made at the first visit)
    client.a, client.b = cars
    client.boss = boss
    return client


def give(car, level=None, **areas):
    """The guest's rights on one car."""
    from carassistant import db

    with db.tx() as conn:
        uid = conn.execute("SELECT id FROM users WHERE ha_id = ?", (GUEST,)).fetchone()["id"]
        conn.execute("DELETE FROM user_cars WHERE user_id = ? AND vehicle_id = ?", (uid, car))
        conn.execute("DELETE FROM user_areas WHERE user_id = ? AND vehicle_id = ?", (uid, car))
        if level:
            conn.execute("INSERT INTO user_cars VALUES (?, ?, ?)", (uid, car, level))
        for area, value in areas.items():
            conn.execute("INSERT INTO user_areas VALUES (?, ?, ?, ?)", (uid, car, area, value))
    return uid


def get(world, url, **kw):
    return world.get(url, headers=HOME, **kw)


def post(world, url, data=None):
    return world.post(url, data=data or {}, headers=HOME)


def test_without_a_car_there_is_nothing(world):
    assert get(world, f"/v/{world.a}").status_code == 404
    assert get(world, f"/v/{world.a}/fuel").status_code == 404
    assert post(world, f"/v/{world.a}/fuel", {"date": "2026-01-01"}).status_code == 404
    for page in ("/", "/vehicles", "/more", "/settings/user", "/about"):
        r = get(world, page)
        assert r.status_code in (200, 303)
        assert "Alpha Wagon" not in r.text and "Bravo Coupe" not in r.text, page


def test_one_car_to_look_at(world):
    give(world.a, "view")
    for page in ("", "/fuel", "/trips", "/vehicle", "/service", "/costs", "/security", "/map", "/files", "/more"):
        r = get(world, f"/v/{world.a}{page}")
        assert r.status_code in (200, 303), (page, r.status_code)
        assert "Bravo Coupe" not in r.text, page
    assert get(world, f"/v/{world.b}/fuel").status_code == 404
    assert post(world, f"/v/{world.a}/fuel", {"date": "2026-01-01"}).status_code == 403
    assert post(world, f"/v/{world.a}/odometer", {"km": "100"}).status_code == 403


def test_one_area_to_edit_and_one_hidden(world):
    give(world.a, "view", fuel="edit", trips="hidden")
    r = post(world, f"/v/{world.a}/fuel", {"date": "2026-01-02", "liters": "10", "odometer": "100"})
    assert r.status_code == 303
    assert post(world, f"/v/{world.a}/service", {"date": "2026-01-02", "title": "x"}).status_code == 403
    assert get(world, f"/v/{world.a}/trips").status_code == 403
    home = get(world, f"/v/{world.a}").text
    assert '/v/alpha-wagon/trips"' not in home and "/trips?" not in home  # no tile and no menu entry leads there


@pytest.mark.parametrize(
    "url",
    [
        "/v/{a}/delete",
        "/v/{a}/archive",
        "/v/{a}/theme",
        "/v/{a}/icon",
        "/vehicles",
        "/settings/units",
        "/settings/language",
        "/settings/restore",
        "/account/create",
        "/account/users/add",
        "/sources",
    ],
)
def test_what_stays_the_administrators(world, url):
    give(world.a, "edit")
    r = post(world, url.format(a=world.a))
    assert r.status_code in (403, 404), (url, r.status_code)


def test_the_names_of_drivers_can_only_be_added_to(world):
    give(world.a, "edit")
    assert post(world, "/trip-names/driver", {"action": "add", "name": "Someone"}).status_code == 200
    assert post(world, "/trip-names/driver", {"action": "delete", "name": "Someone"}).status_code == 403
    give(world.a, "view")
    assert post(world, "/trip-names/driver", {"action": "add", "name": "Other"}).status_code == 403


def test_switched_off_nothing_is_checked(world):
    from carassistant import db, rights

    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, None)
    assert get(world, f"/v/{world.b}/fuel").status_code == 200
    assert "Bravo Coupe" in get(world, "/vehicles").text


def test_a_message_about_a_car_goes_only_to_who_may_see_it(world):
    from carassistant import db, notify

    uid = give(world.a, "view")
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO user_notify(user_id, service, events) VALUES (?, '', ?)", (uid, '["alarm","refuel"]'))
        assert notify.prefs(conn, uid, world.a)["events"] == ["alarm", "refuel"]
        assert notify.prefs(conn, uid, world.b)["events"] == []
    give(world.a, "view", security="hidden")
    with db.tx() as conn:
        assert notify.prefs(conn, uid, world.a)["events"] == ["refuel"]
