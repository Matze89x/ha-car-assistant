"""Who may do what: a guest (a signed-in person who is not the administrator) sets up a car without packages and sees no data of a plugin that is meant
for administrators, a locked device is locked for the routes of a package service too, the way back after a sign-in never leaves the app, and a
service is told who is asking (``X-CA-Vehicle``, ``X-CA-User``) - by the app alone."""

import json
import re
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from tests.test_car_setup_step import official  # noqa: F401  (the fixture: the official source as a dict)
from tests.test_web import create_vehicle

from carassistant import accounts, addons, auth_web, connectors, db, modules, pluginsvc, proxy, web
from carassistant.proxy import PluginProxy

HOME_ASSISTANT = "172.30.32.2"


def _people() -> dict[str, tuple[int, str]]:
    """The administrator and a guest, both signed in: ``{who: (id, session token)}``."""
    out = {}
    with db.tx() as conn:
        for who, admin in (("owner", True), ("guest", False)):
            uid = accounts.create_user(conn, who, "a-long-pass-123", who.title(), admin)
            out[who] = (uid, accounts.create_session(conn, uid))
    return out


def _outside(app=None) -> TestClient:
    return TestClient(
        app or web.app, base_url="https://car.example.com", follow_redirects=False, headers={"Origin": "https://car.example.com"}
    )


def _as(token: str) -> dict:
    return {"cookie": f"{auth_web.COOKIE}={token}"}


# ------------------------------------------------------------------ the car setup step: packages are for the administrator


def _installed(slug: str) -> set[str]:
    with db.tx() as conn:
        rows = conn.execute(
            "SELECT a.addon_id FROM vehicle_addons a JOIN vehicles v ON v.id = a.vehicle_id WHERE v.slug = ?", (slug,)
        ).fetchall()
    return {r["addon_id"] for r in rows}


def test_a_guest_sets_up_a_car_without_the_packages_part(client, official, monkeypatch):  # noqa: F811
    create_vehicle(client, "First Car")
    who = _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    outside, guest = _outside(), _as(who["guest"][1])
    r = outside.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Second Car"}, headers=guest)
    assert r.status_code == 303 and r.headers["location"].endswith("/v/second-car/setup")  # the step itself stays
    page = outside.get("/v/second-car/setup", headers=guest)
    assert page.status_code == 200 and 'name="on" value="tires" checked' in page.text  # the functions can be chosen
    assert 'name="pkg"' not in page.text and "Extras" not in page.text
    assert official["seen"] == []  # (nothing is asked online for a list the guest is not shown)
    for slug in ("second-car", "first-car"):  # the guest's new car and the administrator's: the same form, sent by hand
        r = outside.post(f"/v/{slug}/setup", data={"on": ["fuel"], "pkg": ["integration:emergency"]}, headers=guest)
        assert r.status_code == 303 and r.headers["location"].endswith(f"/v/{slug}?m=acct.need_admin"), slug
        assert _installed(slug) == set(), slug
    assert official["seen"] == []
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = 'second-car'").fetchone()["id"]
        off = modules.vehicle_off(conn, vid)
    assert "tires" in off and "fuel" not in off  # what the guest chose about the functions is applied
    r = outside.post("/v/second-car/setup", data={"on": ["fuel"]}, headers=guest)
    assert r.headers["location"].endswith("/v/second-car?m=saved")  # without a package: nothing to refuse


def test_the_administrator_from_outside_and_home_assistant_still_add_packages_there(client, official, monkeypatch):  # noqa: F811
    create_vehicle(client, "First Car")
    who = _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    outside, owner = _outside(), _as(who["owner"][1])
    assert 'value="integration:emergency"' in outside.get("/v/first-car/setup", headers=owner).text
    r = outside.post("/v/first-car/setup", data={"on": ["fuel"], "pkg": ["integration:emergency"]}, headers=owner)
    assert r.headers["location"].endswith("/v/first-car?m=saved") and _installed("first-car") == {"emergency"}
    panel = TestClient(web.app, client=(HOME_ASSISTANT, 5000), follow_redirects=False)
    assert 'value="integration:brand-new"' in panel.get("/v/first-car/setup").text
    panel.post("/v/first-car/setup", data={"on": ["fuel"], "pkg": ["integration:brand-new"]})
    assert _installed("first-car") == {"emergency", "brand-new"}


# ------------------------------------------------------------------ the routes of a package service


@pytest.fixture
def service(monkeypatch):
    """A real little service on this machine with a page route and a public route: ``seen`` holds the headers of what reached it."""
    seen: list[list[tuple[str, str]]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append([(k.lower(), v) for k, v in self.headers.items()])
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

        do_POST = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    table = {
        "/svc/": {"port": port, "public": False, "pk": 0, "token_header": ""},
        "/car/": {"port": port, "public": True, "pk": 0, "token_header": ""},
    }
    monkeypatch.setattr(pluginsvc, "_routes", table)
    yield seen
    server.shutdown()
    server.server_close()
    thread.join(5)


def _idle(token: str, since: str | None) -> None:
    with db.tx() as conn:
        conn.execute("UPDATE sessions SET unlocked_at = ? WHERE token_hash = ?", (since, accounts._token_hash(token)))


PAGE = {"accept": "text/html,application/xhtml+xml"}
FRAME = {"x-requested-with": "frame"}


def test_a_locked_device_does_not_reach_the_pages_of_a_service(client, service, monkeypatch):
    who = _people()
    uid, token = who["owner"]
    with db.tx() as conn:
        accounts.set_passcode(conn, uid, "482913", 15)
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    edge, me = _outside(PluginProxy(web.app)), _as(token)
    assert edge.get("/svc/page", headers=me).status_code == 200 and len(service) == 1
    for since in (None, "2000-01-01T00:00:00+00:00"):  # "Lock now" and idle for too long
        _idle(token, since)
        r = edge.get("/svc/page?tab=1", headers={**me, **PAGE})
        assert r.status_code == 303 and r.headers["location"] == "/unlock?next=/svc/page%3Ftab%3D1", since
        assert edge.get("/svc/data", headers=me).status_code == 401
        assert edge.post("/svc/do", headers={**me, **FRAME}).status_code == 401
        assert len(service) == 1, "nothing reached the service"
    assert edge.get("/car/ping", headers=me).status_code == 200  # a public route asks nobody to sign in
    panel = TestClient(PluginProxy(web.app), client=(HOME_ASSISTANT, 5000))
    assert panel.get("/svc/page", headers=me).status_code == 200  # the Home Assistant panel has no passcode lock


def _open_for_14_minutes(client, monkeypatch) -> tuple[TestClient, str, str]:
    """A device with a passcode that was last used 14 of its 15 minutes ago: ``(browser, session token, that time)``."""
    uid, token = _people()["owner"]
    with db.tx() as conn:
        accounts.set_passcode(conn, uid, "482913", 15)
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    before = accounts._iso(accounts._now() - timedelta(minutes=14))
    _idle(token, before)
    return _outside(PluginProxy(web.app)), token, before


def _last_used(token: str) -> str:
    with db.tx() as conn:
        return accounts.session_user(conn, token)["unlocked_at"]


@pytest.mark.parametrize("method, headers", [("GET", PAGE), ("POST", FRAME)])
def test_using_the_page_of_a_service_keeps_the_device_open(client, service, monkeypatch, method, headers):
    edge, token, before = _open_for_14_minutes(client, monkeypatch)
    assert edge.request(method, "/svc/data", headers={**_as(token), **headers}).status_code == 200
    assert _last_used(token) > before  # opening a page or changing something there: the idle time starts again


def test_what_a_page_of_a_service_asks_by_itself_does_not_keep_the_device_open(client, service, monkeypatch):
    edge, token, before = _open_for_14_minutes(client, monkeypatch)
    for headers in ({}, FRAME, {"accept": "application/json"}):  # a status poll, in a tab nobody looks at, too
        assert edge.get("/svc/status", headers={**_as(token), **headers}).status_code == 200
    assert _last_used(token) == before  # else a page that polls would hold the whole app open for good


def _values(headers: list[tuple[str, str]], name: str) -> list[str]:
    """What a service reads under this name - also the way a WSGI service reads it ("-" and "_" are one)."""
    return [v for k, v in headers if k.replace("_", "-") == name]


def test_a_service_is_told_who_asks_and_only_by_the_app(client, service, monkeypatch):
    vid = create_vehicle(client, "First Car")
    who = _people()
    uid, token = who["guest"]
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    edge = _outside(PluginProxy(web.app))
    forged = {"X-CA-Vehicle": "999", "X-CA-User": "999", "x_ca_vehicle": "998", "X_CA_User": "998", "X-Demo": "kept"}
    assert edge.get(f"/svc/page?car={vid}", headers={**_as(token), **forged}).status_code == 200
    got = service[-1]
    assert _values(got, "x-ca-vehicle") == [str(vid)] and _values(got, "x-ca-user") == [str(uid)]
    assert _values(got, "x-demo") == ["kept"] and not _values(got, "cookie")
    edge.post("/svc/do", headers={**_as(token), **forged, **FRAME})  # (no car in the address: no car is named)
    assert _values(service[-1], "x-ca-vehicle") == [] and _values(service[-1], "x-ca-user") == [str(uid)]
    assert edge.get("/car/ping", headers=forged).status_code == 200  # a public route: nobody is named, whatever the caller says
    assert _values(service[-1], "x-ca-vehicle") == [] and _values(service[-1], "x-ca-user") == [] and _values(service[-1], "x-demo")
    panel = TestClient(PluginProxy(web.app), client=(HOME_ASSISTANT, 5000))
    panel.get(f"/svc/page?car={vid}", headers=forged)
    assert _values(service[-1], "x-ca-vehicle") == [str(vid)] and _values(service[-1], "x-ca-user") == ["ha"]


# ------------------------------------------------------------------ the way back after a sign-in


@pytest.mark.parametrize("char", ["\t", "\n", "\r", "\x00", "\x0b", "\x1f", "\x7f"])
def test_the_way_back_refuses_control_characters(char):
    # a browser takes a tab or a line break out of an address: "/<tab>/host" becomes "//host", another site
    assert auth_web._safe_next(f"/{char}/foreign.example/x") == "/"


def test_the_way_back_stays_for_an_ordinary_address():
    for good in ("/", "/v/first-car?tab=1#account", "/v/a%20b/trips", "/settings/system#online"):
        assert auth_web._safe_next(good) == good


def test_the_sign_in_page_never_carries_a_foreign_way_back(client, monkeypatch):
    _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    page = _outside().get("/login?next=%2F%09%2Fforeign.example%2Fx").text
    assert 'data-next="/"' in page and "foreign.example" not in page


# ------------------------------------------------------------------ the data of a plugin on its Log page and on the Debug page


def _plugin_with_data(vid: int) -> None:
    manifest = {"id": "demo-plug", "kind": "plugin", "name": "Demo Plug", "version": "1.0", "description": "For the test."}
    with db.tx() as conn:
        aid = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
        now = "2026-01-02T10:00:00+00:00"
        conn.execute("INSERT INTO plugin_state VALUES (?, 'demo-plug', 'signals', 'planted_point', 'RAW-POINT-VALUE', ?)", (vid, now))
        conn.execute("INSERT INTO vehicle_signals VALUES (?, 'planted_signal', 'RAW-SIGNAL-VALUE', ?)", (vid, now))
        connectors.record_traffic(conn, vid, "demo-plug", "api", "POST", "/api/v1/vehicles/1/data", 200, 10, 3, "fuel", "RAW-BODY-VALUE")
        connectors.write_logs(conn, vid, "demo-plug", [(now, "info", "demo", "a line of the log")])
    assert aid


SECRETS = ("RAW-POINT-VALUE", "RAW-SIGNAL-VALUE", "RAW-BODY-VALUE")
CONTROLS = ("points.txt", "traffic.txt", "logs.txt", "/points/clear", "/traffic/clear", "/wipe", "/debug/clear")


def test_a_guest_sees_names_but_no_values_no_downloads_and_no_clear_buttons(client, monkeypatch):
    vid = create_vehicle(client, "First Car")
    _plugin_with_data(vid)
    who = _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    outside, guest = _outside(), _as(who["guest"][1])
    log = "/v/first-car/plugins/demo-plug/logs"
    for path in (log, f"{log}?part=log", f"{log}?level=problems", f"/v/{vid}/debug"):
        r = outside.get(path, headers=guest)
        assert r.status_code == 200, path
        assert [s for s in SECRETS if s in r.text] == [], path
        assert [c for c in CONTROLS if c in r.text] == [], path
    page = outside.get(log, headers=guest).text
    assert "planted_point" in page and "a line of the log" in page and "/api/v1/vehicles/1/data" in page  # names and times stay
    assert "Values are shown to administrators only." in page
    debug = outside.get(f"/v/{vid}/debug", headers=guest).text
    assert "planted_signal" in debug and "Values are shown to administrators only." in debug


@pytest.mark.parametrize("who_asks", ["owner", "panel"])
def test_the_administrator_still_sees_values_downloads_and_clear_buttons(client, monkeypatch, who_asks):
    vid = create_vehicle(client, "First Car")
    _plugin_with_data(vid)
    who = _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    if who_asks == "owner":
        browser, headers = _outside(), _as(who["owner"][1])
    else:
        browser, headers = TestClient(web.app, client=(HOME_ASSISTANT, 5000)), {}
    page = browser.get("/v/first-car/plugins/demo-plug/logs", headers=headers).text
    assert "RAW-POINT-VALUE" in page and "RAW-BODY-VALUE" in page
    assert all(c in page for c in CONTROLS if c != "/debug/clear")
    debug = browser.get(f"/v/{vid}/debug", headers=headers).text
    assert "RAW-SIGNAL-VALUE" in debug and "/debug/clear" in debug


def test_the_proxy_names_what_it_sets_itself():
    assert proxy.OWN_HEADERS <= proxy.DROP_REQUEST


# ------------------------------------------------------------------ the same data on the Raw data page and in the rows of the settings page


def _plugin_with_a_row(client, vid: int) -> None:
    """A plugin with one row of its own catalogue, bound to the speed channel, that has sent a value."""
    row = {"id": "spd", "label": "Speed row", "interface": "speed_kmh", "icon": "speedometer"}
    setting = {"key": "readings", "type": "items", "label": "Readings", "catalog": [row]}
    manifest = {"id": "demo-rows", "kind": "plugin", "name": "Demo Rows", "version": "1", "settings": [setting]}
    with db.tx() as conn:
        aid = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
        token = addons.new_token(conn, vid, addons.get(conn, vid, aid))
    sent = client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 137}, headers={"Authorization": f"Bearer {token}"})
    assert sent.status_code == 200


@pytest.mark.parametrize("who_asks", ["guest", "owner"])
def test_what_a_plugin_sent_is_in_its_raw_data_boxes_only_for_the_administrator(client, monkeypatch, who_asks):
    vid = create_vehicle(client, "First Car")
    _plugin_with_a_row(client, vid)
    who = _people()
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    outside, headers = _outside(), _as(who[who_asks][1])
    for page in ("raw", "settings"):
        r = outside.get(f"/v/first-car/plugins/demo-rows/{page}", headers=headers)
        assert r.status_code == 200, page
        text = r.text.replace("\xa0", " ")  # (a value and its unit are held together on the page)
        boxes = re.findall(r'class="raw-val raw-(?:in-v|made)">([^<]*)<', text)  # "Input" and "Output"
        assert boxes == (["137", "137 km/h"] if who_asks == "owner" else ["–", "–"]), page
        assert ("137 km/h" in text) == (who_asks == "owner"), page
    raw = outside.get("/v/first-car/plugins/demo-rows/raw", headers=headers).text
    assert ("Values are shown to administrators only." in raw) == (who_asks == "guest")
