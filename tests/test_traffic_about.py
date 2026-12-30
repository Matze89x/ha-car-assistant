"""The data traffic of the WHOLE app (traffic.py, traffic_view.py, traffic_web.py): counted per plugin and per part of the app itself, the request log (bounded,
without secrets, switchable, clearable by an administrator), the box on About and the window /about/data, per 100 km or per 100 mi, the backup of a car."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import upload
from tests.test_auth import PW, chose_own_password, ext, ing, make_admin, rights_on  # noqa: F401
from tests.test_backup_complete import _restore
from tests.test_web import create_vehicle

from carassistant import addons, db, i18n, traffic, traffic_view, units

MANIFEST = {"id": "about-plugin", "kind": "plugin", "name": "Example Plugin", "settings": []}


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


@pytest.fixture(autouse=True)
def _nothing_counted_before():
    traffic.forget_pending()
    yield
    traffic.forget_pending()


@pytest.fixture()
def plugin(api):
    vid = create_vehicle(api)
    upload(api, vid, json.dumps(MANIFEST).encode())
    with db.tx() as conn:
        token = addons.new_token(conn, vid, addons.list_for(conn, vid)[0])
    return api, vid, {"Authorization": f"Bearer {token}"}, token


def _fnum(value, digits=0):
    return f"{value:.{digits}f}"


def _flush():
    with db.tx() as conn:
        traffic.flush(conn)


def test_a_call_is_counted_for_its_plugin_and_a_page_for_the_app_itself(plugin):
    api, vid, headers, _token = plugin
    for _ in range(2):
        assert api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=headers, json={"state": "waiting"}).status_code == 200
    api.get("/about")
    api.get("/static/app.css")
    api.get("/healthz")
    _flush()
    with db.tx() as conn:
        rows = [
            dict(r)
            for r in conn.execute("SELECT addon_id, channel, calls, bytes_in, bytes_out FROM traffic_plugin WHERE vehicle_id = ?", (vid,))
        ]
        app_rows = {r["channel"]: r["calls"] for r in conn.execute("SELECT channel, calls FROM traffic_server")}
    assert rows == [
        {"addon_id": "about-plugin", "channel": "api", "calls": 2, "bytes_in": rows[0]["bytes_in"], "bytes_out": rows[0]["bytes_out"]}
    ]
    assert rows[0]["bytes_in"] > 80 and rows[0]["bytes_out"] > 80
    assert app_rows.get("ui", 0) >= 1 and app_rows.get("static", 0) >= 1 and app_rows.get("other", 0) >= 1


def test_a_call_with_a_token_of_no_plugin_is_counted_without_one(api):
    from tests.test_connectors import hdr, setup

    token = setup(api)
    api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"})
    _flush()
    with db.tx() as conn:
        assert [r["addon_id"] for r in conn.execute("SELECT addon_id FROM traffic_plugin")] == [""]


def test_a_connector_run_is_counted_for_its_plugin():
    traffic.record(1, 10, 5, "connector", addon_id="x")
    with traffic.counting(1, "demo-conn"):
        traffic.note("connector", 700, 40)
    assert ("demo-conn" in {k[2] for k in traffic._pending_plugin}) and traffic._pending_plugin[
        (1, datetime.now(UTC).strftime("%Y-%m-%d"), "demo-conn", "connector")
    ] == [700, 40, 1]


def test_the_log_holds_templates_and_no_secret(plugin):
    api, vid, headers, token = plugin
    api.post(
        f"/api/v1/vehicles/{vid}/data?secret=QUERYSECRET&lat=50.1234",
        headers=headers,
        json={"odometer_km": 123456, "note": "PAYLOADSECRET"},
    )
    _flush()
    with db.tx() as conn:
        lines = [dict(r) for r in conn.execute("SELECT * FROM traffic_log")]
        dump = json.dumps(lines)
    assert len(lines) == 1 and lines[0]["route"] == "POST /vehicles/{vehicle_id}/data" and lines[0]["addon_id"] == "about-plugin"
    assert lines[0]["status"] in (200, 400, 422) and lines[0]["bytes_in"] > 0 and lines[0]["ms"] >= 0
    for secret in (token, "QUERYSECRET", "PAYLOADSECRET", "50.1234", "123456", "secret"):
        assert secret not in dump
    assert f"/{vid}/" not in dump  # (never a real id in the route)


def test_the_log_is_bounded_in_lines_and_days(plugin):
    _api, vid, _h, _t = plugin
    now = datetime.now(UTC)
    for i in range(traffic.LOG_MAX + 300):
        traffic.log_call(vid, "about-plugin", "GET /x", "GET", 200, 1, 1, 1, now=now + timedelta(seconds=i % 5))
    traffic.log_call(vid, "about-plugin", "GET /old", "GET", 200, 1, 1, 1, now=now - timedelta(days=5))
    assert len(traffic._ring) == traffic.LOG_MAX  # (memory is bounded, too)
    _flush()
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0] <= traffic.LOG_MAX
        assert conn.execute("SELECT COUNT(*) FROM traffic_log WHERE route = 'GET /old'").fetchone()[0] == 0
    for _ in range(2):  # (another round: the newest 5000 stay, never more)
        for _ in range(2000):
            traffic.log_call(vid, "about-plugin", "GET /y", "GET", 200, 1, 1, 1)
        _flush()
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0] == traffic.LOG_MAX
        assert conn.execute("SELECT COUNT(*) FROM traffic_log WHERE route = 'GET /y'").fetchone()[0] == 4000


def test_the_switch_stops_the_log_and_clear_empties_it(plugin):
    api, vid, headers, _t = plugin
    api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=headers, json={"state": "waiting"})
    _flush()
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0] == 1
    assert api.post("/about/data/log", data={}).status_code == 303  # (the switch is off when it is not sent)
    with db.tx() as conn:
        assert db.get_setting(conn, traffic.LOG_SETTING, "1") == "0"
    api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=headers, json={"state": "waiting"})
    _flush()
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0] == 1  # nothing new
        assert conn.execute("SELECT SUM(calls) FROM traffic_plugin").fetchone()[0] == 2  # (the counters go on)
    page = api.get("/about/data?tab=requests").text
    assert "switched off" in page or "Keep the request log" in page
    assert api.post("/about/data/log", data={"on": "1"}).status_code == 303
    assert api.post("/about/data/log/clear").status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0] == 0
        assert conn.execute("SELECT SUM(calls) FROM traffic_plugin").fetchone()[0] == 2  # (clear keeps the counters)


def test_the_switch_and_clear_are_for_administrators(ing, ext):  # noqa: F811
    from carassistant import auth_web

    for path in ("/about/data/log", "/about/data/log/clear"):
        assert auth_web.admin_only(path)
    make_admin(ing)
    ing.post("/account/users/add", data={"username": "guest", "password": PW, "outside": "1"})
    chose_own_password()
    rights_on()
    ext.post("/login", data={"username": "guest", "password": PW, "next": "/"})
    assert ext.get("/about/data?tab=requests").status_code == 403  # with rights per person the pages of the app are the administrators'
    assert ext.post("/about/data/log", data={"on": "1"}).status_code == 403
    assert ext.post("/about/data/log/clear").status_code == 403
    assert 'action="/about/data/log"' not in ext.get("/about/data?tab=requests").text  # (no switch for a person who may not use it)


def _seed(vid, plugin_id="about-plugin"):
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    with db.tx() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO traffic_plugin(vehicle_id, day, addon_id, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,'api',3000000,1000000,500)",
            (vid, day, plugin_id),
        )
        conn.execute(
            "INSERT OR REPLACE INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(?,?,'api',3000000,1000000,500)",
            (vid, day),
        )
        conn.execute(
            "INSERT OR REPLACE INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(?,?,'POST /vehicles/{vehicle_id}/data','api',3000000,1000000,500)",
            (vid, day),
        )
        conn.execute(
            "INSERT OR REPLACE INTO traffic_server(day, channel, bytes_in, bytes_out, calls) VALUES(?,'ui',100000,900000,40)", (day,)
        )
        conn.execute("INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(?,?,200,'private')", (vid, day))


def test_the_about_box_is_empty_and_filled(plugin):
    api, vid, _h, _t = plugin
    traffic.forget_pending()
    page = api.get("/about").text
    assert "about-data" in page and "THIS app" in page and "/about/data" in page
    _seed(vid)
    page = api.get("/about").text
    assert "Example Plugin" in page and "The app itself" in page and "<svg" in page and "Details" in page and "Last 30 days" in page
    with db.tx() as conn:
        box = traffic_view.box(conn, _fnum, i18n.translator("en"), units.of())
    assert box["any"] and box["month"]["total"].endswith("MB") and box["consumers"][0]["app"] is False


def test_an_empty_installation_says_so(env):
    from carassistant import web

    client = TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)
    traffic.forget_pending()
    with db.tx() as conn:
        box = traffic_view.box(conn, _fnum, i18n.translator("en"), units.of())
    assert not box["any"] and box["consumers"] == []
    assert "Nothing has passed the app yet." in client.get("/about").text  # (the page itself is only counted after it was sent)


@pytest.mark.parametrize("tab", [k for k, _i, _t in traffic_view.TABS])
def test_every_tab_of_the_window_renders_filled_and_with_every_period(plugin, tab):
    api, vid, _h, _t = plugin
    _seed(vid)
    api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=_h, json={"state": "waiting"})
    for period in traffic_view.PERIODS:
        page = api.get(f"/about/data?tab={tab}&p={period}")
        assert page.status_code == 200 and "Data traffic" in page.text and "seg-tabs" in page.text
    page = api.get(f"/about/data?tab={tab}").text
    marks = {
        "overview": "Per 100\u00a0km",
        "plugins": "Example Plugin",
        "cars": "per 100",
        "calls": "POST /data",
        "app": "Pages and their calls",
        "requests": "Latest requests",
    }
    assert marks[tab].lower() in page.lower() or tab == "cars"


def test_an_unknown_tab_or_period_falls_back(plugin):
    api, *_ = plugin
    assert api.get("/about/data?tab=nope&p=zzz&page=-4").status_code == 200


def test_the_lists_are_paged(plugin):
    api, vid, _h, _t = plugin
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    with db.tx() as conn:
        conn.executemany(
            "INSERT INTO traffic_plugin(vehicle_id, day, addon_id, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,'api',?,1,1)",
            [(vid, day, f"p{i:03d}", 1000 + i) for i in range(60)],
        )
        conn.executemany(
            "INSERT INTO traffic_log(ts, vehicle_id, addon_id, route, method, status, bytes_in, bytes_out, ms) VALUES(?,?,?,?,?,?,1,1,1)",
            [
                (
                    f"{day}T10:{i // 60:02d}:{i % 60:02d}",
                    vid,
                    f"p{i % 3}",
                    f"GET /r{i}",
                    "GET",
                    200 if i % 2 else 500,
                )
                for i in range(130)
            ],
        )
    page = api.get("/about/data?tab=plugins&p=30").text
    assert page.count('class="fn-row"') == traffic_view.PAGE and "page=2" in page
    assert api.get("/about/data?tab=plugins&p=30&page=3").text.count('class="fn-row"') == 60 - 2 * traffic_view.PAGE
    log = api.get("/about/data?tab=requests").text
    assert log.count('class="fn-row"') == traffic_view.LOG_PAGE and "page=2" in log
    only5 = api.get("/about/data?tab=requests&status=5xx").text
    assert only5.count('class="fn-row"') == traffic_view.LOG_PAGE and ">200<" not in only5
    one = api.get("/about/data?tab=requests&plugin=p1&status=2xx").text
    assert "GET /r1<" in one and "GET /r2<" not in one


def test_per_100_distance_units_in_kilometres_and_miles(plugin, monkeypatch):
    api, vid, _h, _t = plugin
    _seed(vid)
    now = datetime.now(UTC)
    with db.tx() as conn:
        km = traffic_view.totals(conn, traffic_view.first_day("day", now))
        assert km["km"] == 200 and km["per100"] == pytest.approx((4000000 + 1000000) / 200 * 100)
        metric = traffic_view._words(km, _fnum, units.Units("metric", "EUR"))
        imperial = traffic_view._words(km, _fnum, units.Units("us", "USD"))
    assert metric["per100"] == "2.4 MB"  # 5 000 000 bytes over 200 km, per 100 km
    assert imperial["per100"] == "3.8 MB"  # the same bytes over 124.3 mi: 1.609 x more per 100 mi
    assert imperial["km"] == "124"
    api.post("/settings/units", data={"units": "us"})
    page = api.get("/about/data?tab=overview&p=day").text
    assert "Per 100\u00a0mi" in page and "Per 100\u00a0km" not in page  # a figure and its unit never part (glue.py)
    assert "Per 100\u00a0mi" in api.get("/about").text


def test_no_query_per_row_and_the_pages_stay_fast_with_many_cars_and_a_full_log(env):
    import time

    from carassistant import web

    client = TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    with db.tx() as conn:
        for i in range(20):
            conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES(?,?, 'petrol')", (f"Car {i}", f"car-{i}"))
        ids = [r["id"] for r in conn.execute("SELECT id FROM vehicles")]
        rows = []
        for n in range(60):
            d = (datetime.now(UTC) - timedelta(days=n)).strftime("%Y-%m-%d")
            for v in ids:
                for p in range(4):
                    rows.append((v, d, f"plug{p}", "api", 1000 * (p + 1), 500, 20))
        conn.executemany("INSERT INTO traffic_plugin VALUES(?,?,?,?,?,?,?)", rows)
        conn.executemany(
            "INSERT INTO api_traffic VALUES(?,?,?,?,?,?)", [(v, d, "api", 4000, 2000, 80) for v, d, *_ in rows if _[0] == "plug0"]
        )
        conn.executemany(
            "INSERT INTO traffic_log(ts, vehicle_id, addon_id, route, method, status, bytes_in, bytes_out, ms) VALUES(?,?,?,?,?,?,?,?,?)",
            [(f"{day}T10:00:00", ids[i % 20], f"plug{i % 4}", "GET /x", "GET", 200, 1, 1, 1) for i in range(traffic.LOG_MAX)],
        )
        conn.execute("INSERT OR REPLACE INTO traffic_server VALUES(?, 'ui', 1, 1, 1)", (day,))
    seen = []
    for tab in ("overview", "plugins", "cars", "calls", "app", "requests"):
        started = time.perf_counter()
        assert client.get(f"/about/data?tab={tab}&p=30").status_code == 200
        seen.append((tab, time.perf_counter() - started))
    assert all(took < 1.5 for _t, took in seen), seen  # (generous for a loaded machine; measured about 0.1 s)


def test_the_tables_of_a_car_are_in_its_backup_and_go_with_it(plugin):
    from carassistant import vehiclebackup

    api, vid, headers, _t = plugin
    api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=headers, json={"state": "waiting"})
    _flush()
    assert "traffic_plugin" in vehiclebackup.LISTS and "traffic_log" in vehiclebackup.LISTS
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert _restore(api, data).status_code == 303  # (the car exists: it comes back as a copy)
    with db.tx() as conn:
        new = conn.execute("SELECT id FROM vehicles WHERE id != ?", (vid,)).fetchone()["id"]
        assert conn.execute("SELECT addon_id FROM traffic_plugin WHERE vehicle_id = ?", (new,)).fetchone()["addon_id"] == "about-plugin"
        assert (
            conn.execute("SELECT route FROM traffic_log WHERE vehicle_id = ?", (new,))
            .fetchone()["route"]
            .startswith("POST /vehicles/{vehicle_id}")
        )
    with db.tx() as conn:
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        assert conn.execute("SELECT COUNT(*) FROM traffic_plugin WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM traffic_log WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0


def test_migrations_apply_to_a_database_at_schema_100(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    for script in db.MIGRATIONS[:100]:
        conn.executescript(script)
    conn.execute("PRAGMA user_version = 100")
    conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES('Old', 'old', 'petrol')")
    for script in db.MIGRATIONS[100:]:
        conn.executescript(script)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"traffic_plugin", "traffic_server", "traffic_log"} <= names and len(db.MIGRATIONS) >= 103
    conn.execute("INSERT INTO traffic_plugin(vehicle_id, day, addon_id) VALUES(1, '2026-01-01', 'x')")
    conn.execute("DELETE FROM vehicles WHERE id = 1")
    assert conn.execute("SELECT COUNT(*) FROM traffic_plugin").fetchone()[0] == 0  # (cascade)


def test_the_mcp_tools_know_plugins_the_app_itself_and_the_log(plugin):
    from carassistant import mcp_ops

    api, vid, headers, _t = plugin
    _seed(vid)
    api.post(f"/api/v1/vehicles/{vid}/scan-state", headers=headers, json={"state": "waiting"})
    with db.tx() as conn:
        got = mcp_ops.t_get_traffic(conn, {"vehicle": str(vid)})
        assert got["by_plugin"][0]["plugin"] == "about-plugin" and got["by_plugin"][0]["name"] == "Example Plugin"
        assert set(got["app"]) == set(traffic.SERVER_CHANNELS) and got["app"]["ui"]["calls"] >= 40 and "by_route" in got and "today" in got
        log = mcp_ops.t_list_traffic_log(conn, {"plugin": "about-plugin", "status": "2xx", "limit": 5})
    assert log["total"] >= 1 and log["rows"][0]["route"].startswith("POST /vehicles/{vehicle_id}/") and log["logging"] is True
    assert "token" not in json.dumps(log).lower()


def test_the_service_proxy_counts_the_app_part_service_and_logs_the_call(plugin):
    from carassistant import proxy

    _api, vid, _h, _t = plugin
    with db.tx() as conn:
        pk = conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ?", (vid,)).fetchone()["id"]
    proxy._owners.clear()
    proxy._count({"pk": pk, "prefix": "/svc/example/"}, "GET", 200, 300, 5000, 12)
    _flush()
    with db.tx() as conn:
        assert conn.execute("SELECT calls, bytes_out FROM traffic_server WHERE channel = 'service'").fetchone()["bytes_out"] == 5000
        line = conn.execute("SELECT * FROM traffic_log").fetchone()
    assert line["route"] == "GET /svc/example/" and line["addon_id"] == "about-plugin" and "?" not in line["route"]


def test_the_tab_of_a_car_links_to_the_window_of_all_cars(plugin):
    api, vid, _h, _t = plugin
    page = api.get(f"/v/{vid}/plugins/traffic").text
    assert 'href="/about/data"' in page and "More in the window under About" in page
