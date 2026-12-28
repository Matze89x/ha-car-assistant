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


def test_what_one_may_only_look_at_says_so_and_offers_nothing_to_change(world):
    give(world.a, "view", fuel="edit")
    looked = get(world, f"/v/{world.a}/service").text
    assert 'data-view-only="1"' in looked and 'data-limited="1"' in looked
    assert 'data-view-only="1"' not in get(world, f"/v/{world.a}/fuel").text  # here the person may write
    boss = world.get(f"/v/{world.a}/service", headers=world.boss).text
    assert "data-view-only" not in boss and "data-limited" not in boss


def test_the_menu_leads_nowhere_that_would_only_refuse(world):
    give(world.a, "view")
    page = get(world, f"/v/{world.a}/more").text
    for gone in ('/log"', '/plugins"', '/integrations"', "/settings/car"):
        assert gone not in page, gone
    assert "/settings/user" in page
    assert get(world, "/settings").headers["location"].endswith("/settings/user")
    assert 'href="' + PANEL + '/settings/system"' not in get(world, "/settings/user").text  # no System tab


def test_a_hidden_function_has_no_tile(world):
    from carassistant import db, rights, widgets

    uid = give(world.a, "view", map="hidden", security="hidden")
    rights.use(rights.Who(uid=uid, on=True))
    try:
        with db.tx() as conn:
            keys = {w.key for w in widgets.registry(conn, world.a)}
    finally:
        rights.use(rights.NOBODY)
    assert not keys & {"location", "messages", "security"} and {"fuel", "odometer"} <= keys


def test_the_pages_of_a_plugin_service_ask_the_same(world, monkeypatch):
    from carassistant import db, pluginsvc, proxy, rights, web

    seen = []

    def forward(port, method, target, headers, body):
        seen.append({k.lower(): v for k, v in headers})
        return 200, [("content-type", "text/plain")], b"ok"

    routes = {
        "/svc/": {"port": 1, "public": False, "pk": 77, "token_header": ""},
        "/open/": {"port": 1, "public": True, "pk": 77, "token_header": ""},
    }
    monkeypatch.setattr(pluginsvc, "_routes", routes)
    monkeypatch.setattr(proxy, "_forward", forward)
    monkeypatch.setattr(proxy, "_owner", lambda pk: (world.a, "echo-svc"))
    panel = TestClient(proxy.PluginProxy(web.app), client=("172.30.32.2", 5000))
    frame = {"X-Requested-With": "frame"}
    world.get(
        "/more", headers=world.boss
    )  # (a page of the plugin stands inside the app: who opens it has visited the app, and has an account)

    def ask(method="GET", url="/svc/page", who=HOME):
        return panel.request(method, url, headers={**who, **frame}).status_code

    assert ask() == 403  # no car given
    give(world.a, "view")
    assert ask() == 200 and ask("POST") == 403
    assert ask(url=f"/svc/page?car={world.a}") == 200 and ask(url=f"/svc/page?car={world.a}&car={world.b}") == 403
    give(world.a, "view", **{"pkg:echo-svc": "edit"})
    assert ask("POST") == 200
    give(world.a, "edit", **{"pkg:echo-svc": "hidden"})
    assert ask() == 403
    assert ask(who=world.boss) == 200 and ask("POST", who=world.boss) == 200
    assert ask(who={"X-Remote-User-Id": GUEST}) == 403  # (not through the panel: nobody)

    seen.clear()  # who somebody is in Home Assistant only Home Assistant says
    edge = TestClient(proxy.PluginProxy(web.app), client=("8.8.8.8", 1))
    assert edge.get("/open/x", headers=HOME).status_code == 200 and "x-remote-user-id" not in seen[-1]
    assert panel.get("/open/x", headers=HOME).status_code == 200 and seen[-1]["x-remote-user-id"] == GUEST

    with db.tx() as conn:  # rights per person off: as before
        db.set_setting(conn, rights.SWITCH, "0")
    assert ask() == 200 and ask("POST") == 200


def test_the_values_of_a_hidden_function_reach_no_page(world):
    from carassistant import db, rights, status

    with db.tx() as conn:
        for key, value in (("position", "50.0,8.0"), ("place", "Exampletown"), ("doors", '{"trunk": true}'), ("speed_kmh", "0")):
            conn.execute(
                "INSERT INTO live (vehicle_id, key, value, updated) VALUES (?, ?, ?, '2026-01-01T00:00:00+00:00')", (world.a, key, value)
            )
    uid = give(world.a, "view", map="hidden", security="hidden")
    rights.use(rights.Who(uid=uid, on=True))
    try:
        with db.tx() as conn:
            assert set(status.rows(conn, world.a)) == {"speed_kmh"}
    finally:
        rights.use(rights.NOBODY)
    with db.tx() as conn:  # away from a request (entities, messages of the car): everything
        rights.use(rights.Who(admin=True))
        assert {"position", "place", "doors", "speed_kmh"} <= set(status.rows(conn, world.a))
    assert "Exampletown" not in get(world, f"/v/{world.a}").text
    assert "Exampletown" in world.get(f"/v/{world.a}", headers=world.boss).text


def test_every_tile_and_function_says_which_area_it_belongs_to(env):
    from carassistant import modules, rights, widgets

    for tile in widgets.REGISTRY:
        said = tile.module or widgets.AREA_OF_TILE.get(tile.key)
        assert said or tile.key in widgets.TILES_OF_THE_CAR, f"a new tile: say in widgets.py which function {tile.key} belongs to"
        assert not said or said in rights.MODULE_AREA, (tile.key, said)
    for key in modules.BY_KEY:
        assert key in rights.MODULE_AREA, f"a new function: say in rights.py which area {key} belongs to"
    assert set(rights.MODULE_AREA.values()) == set(rights.AREAS)
