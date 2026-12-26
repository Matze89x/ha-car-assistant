"""Odd, wrong and hostile input to the Plugin API: the answer is a clean refusal (4xx) or a result, never a server error and never a crash.

A plugin is code of somebody else: whatever it sends - the wrong type, a huge number, a nested list, text where a number belongs, a missing body -
must not bring a page down. The inputs are made from a fixed seed, so the same run is repeated every time."""

import copy
import json
import os
import random
import time
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import upload
from tests.test_connectors import hdr, setup
from tests.test_pagemods import PKG, _install
from tests.test_web import create_vehicle, slug

from carassistant import addons, db, pagemods, regional


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False, raise_server_exceptions=False)


ODD = [
    None, True, False, 0, -1, 1, 3.14, -0.0, 10**30, -(10**30), float("1e308"), "", " ", "x" * 5000, "\u0000", "🚗", "<script>alert(1)</script>",
    "'; DROP TABLE vehicles; --", "../../etc/passwd", "NaN", "Infinity", [], [None], [[[[1]]]], {}, {"a": {"b": {"c": [1, 2, {"d": None}]}}}, [{"lat": 1}], {"lat": "x", "lon": []},
]  # fmt: skip

FIELDS = ["odometer_km", "vin", "position", "ignition", "doors", "windows", "lights", "locked", "warnings", "tyre_pressure_bar", "fuel_level_pct", "range_km", "speed_kmh",
          "battery_pct", "charging", "plugged", "service_due_days", "measured_at", "nope", "__proto__", "a.b", ""]  # fmt: skip


def _body(rnd: random.Random):
    kind = rnd.random()
    if kind < 0.1:
        return rnd.choice(ODD)
    return {rnd.choice(FIELDS): rnd.choice(ODD) for _ in range(rnd.randint(0, 5))}


def test_the_plugin_api_never_answers_with_a_server_error(api):
    token = setup(api)
    rnd = random.Random(20261124)
    posts = ["data", "track", "events", "trip-summary", "refuel", "signals", "logs", "plugin-settings"]
    gets = ["", "data", "track", "events", "signals", "control", "plugin-settings", "modules/none/page"]
    bad: list[str] = []
    for _ in range(260):
        what = rnd.choice(posts)
        body = _body(rnd)
        if what == "track" and isinstance(body, dict) and rnd.random() < 0.5:
            body = {"points": [rnd.choice(ODD) for _ in range(rnd.randint(0, 4))]}
        if what == "logs" and isinstance(body, dict) and rnd.random() < 0.5:
            body = {"lines": [rnd.choice(ODD) for _ in range(rnd.randint(0, 4))]}
        if what == "signals" and isinstance(body, dict) and rnd.random() < 0.5:
            body = {"signals": body}
        try:
            raw = json.dumps(body, allow_nan=True)
        except (TypeError, ValueError):
            continue
        r = api.post(
            f"/api/v1/vehicles/1/{what}",
            headers={**hdr(token), "Content-Type": "application/json"},
            content=raw.encode("utf-8", "surrogatepass"),
        )
        if r.status_code >= 500 and r.status_code != 501:
            bad.append(f"POST {what} {raw[:120]} -> {r.status_code}")
    for what in gets:
        for _ in range(3):
            r = api.get(f"/api/v1/vehicles/1/{what}".rstrip("/") if what else "/api/v1/vehicles", headers=hdr(token))
            if r.status_code >= 500 and r.status_code != 501:
                bad.append(f"GET {what} -> {r.status_code}")
    for path in (
        "/api/v1/vehicles/999999/data",
        "/api/v1/vehicles/abc/data",
        "/api/v1/vehicles/-1/track",
        "/api/v1/vehicles/1/data%00",
        "/api/v1/vehicles/1//data",
    ):
        for method in ("get", "post"):
            r = api.get(path, headers=hdr(token)) if method == "get" else api.post(path, headers=hdr(token), json={})
            if r.status_code >= 500 and r.status_code != 501:
                bad.append(f"{method.upper()} {path} -> {r.status_code}")
    for content in (b"", b"not json", b"{", b"\xff\xfe\x00", b"[" * 5000, b"[" * 100_000, b'{"a":' * 500):
        for what in ("data", "track", "events", "signals"):
            r = api.post(f"/api/v1/vehicles/1/{what}", headers={**hdr(token), "Content-Type": "application/json"}, content=content)
            if r.status_code >= 500 and r.status_code != 501:
                bad.append(f"POST {what} raw {content[:20]!r} -> {r.status_code}")
    assert not bad, "\n".join(bad[:15])
    page = api.get("/v/1/plugins/connections")  # whatever came in, the pages that show it still work
    assert page.status_code == 200
    assert api.get("/v/1/plugins/connections/zoom.json").status_code == 200


# ------------------------------------------------------------------ values that are valid JSON and still cannot be kept

PLUGIN = {
    "id": "odd-plugin",
    "kind": "plugin",
    "name": "Odd",
    "settings": [
        {"key": "mode", "label": "Mode", "type": "text", "service_writable": True},
        {"key": "out", "label": "Out", "type": "textarea", "readonly": True, "service_writable": True, "rows": 5},
    ],
}
HALF = "cut \ud83d"  # half of an emoji: what a text limited in the middle of a character sends


@pytest.fixture()
def car(client):
    """A car with a plugin and a package with a page a plugin may write; ``(client, vehicle id, headers)``."""
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(PLUGIN).encode())
    _install(client, vid, PKG)
    with db.tx() as conn:
        addon = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == "odd-plugin")
        token = addons.new_token(conn, vid, addon)
    return client, vid, {"Authorization": f"Bearer {token}"}


def _pages(client, vid):
    """Every page that shows what a plugin sent, and the backup of the car."""
    name = slug(vid)
    return [
        client.get(path).status_code
        for path in (
            f"/v/{name}",
            f"/v/{name}/plugins/odd-plugin/settings",
            f"/v/{name}/log/odd-plugin",
            f"/v/{name}/plugins/odd-plugin/logs.txt",
            f"/v/{name}/plugins/connections",
            f"/v/{name}/pages/coding-demo",
            f"/v/{name}/pages/coding-demo/units",
            f"/v/{name}/security",
            f"/v/{name}/trips",
            f"/v/{name}/map",
            f"/v/{name}/backup.zip",
        )
    ]


def _send(client, vid, h, what, body, method="POST"):
    raw = json.dumps(body)  # (half a character goes out as \udxxx, as a plugin's JSON library writes it)
    return client.request(method, f"/api/v1/vehicles/{vid}/{what}", headers={**h, "Content-Type": "application/json"}, content=raw)


def test_half_a_character_is_kept_as_a_question_mark_and_no_page_breaks(car):
    client, vid, h = car
    assert _send(client, vid, h, "plugin-settings", {"values": {"out": HALF}}, "PUT").status_code == 200
    row = {"values": {"addr": "01", "name": HALF}}
    assert _send(client, vid, h, "modules/coding-demo/units", {"rows": [row]}).status_code == 200
    batch = {
        "data": {"position": {"lat": 1, "lon": 2, "place": HALF}},
        "signals": {"odd_plugin.a": HALF},
        "events": [{"type": "x", "text": HALF}],
    }
    assert _send(client, vid, h, "batch", batch).json()["parts"] == {"data": 200, "signals": 200, "events": 200}
    assert client.get(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h).json()["settings"]["out"] == "cut ?"
    assert client.get(f"/api/v1/vehicles/{vid}/modules/coding-demo/units", headers=h).json()["rows"][0]["name"] == "cut ?"
    assert client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]["odd_plugin.a"]["value"] == "cut ?"
    assert set(_pages(client, vid)) == {200}
    # the same as raw bytes (CESU-8) and in UTF-16; a whole emoji stays what it is
    for encoding in ("utf-8", "utf-16"):
        r = client.post(
            f"/api/v1/vehicles/{vid}/signals",
            headers={**h, "Content-Type": "application/json"},
            content=json.dumps({"signals": {"odd_plugin.b": HALF}}, ensure_ascii=False).encode(encoding, "surrogatepass"),
        )
        assert r.status_code == 200, (encoding, r.text)
    assert _send(client, vid, h, "signals", {"signals": {"odd_plugin.c": "car \U0001f697 \ud55c"}}).status_code == 200
    got = client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]
    assert got["odd_plugin.b"]["value"] == "cut ?" and got["odd_plugin.c"]["value"] == "car \U0001f697 \ud55c"


def test_a_time_or_a_number_out_of_all_range_is_refused_not_a_server_error(car):
    client, vid, h = car
    far = "0001-01-01T00:00:00+05:00"  # (in UTC that is before the calendar begins)
    refused = lambda what, body: _send(client, vid, h, what, body).status_code  # noqa: E731
    for when in (far, "9999-12-31T23:59:59-05:00"):
        assert refused("data", {"measured_at": when, "range_km": 1}) == 422
        assert refused("track", {"points": [{"ts": when, "lat": 1, "lon": 2}]}) == 422
        assert refused("events", {"events": [{"type": "x", "ts": when}]}) == 422
        assert refused("trip-summary", {"ts": when, "distance_km": 3}) == 422
        assert refused("scan", {"ts": when, "units": [{"id": "01", "codes": []}]}) == 422
    batch = {"t": far, "history": [[far, "odd_plugin.a", 1]], "signals": {"odd_plugin.b": 2}}
    parts = _send(client, vid, h, "batch", batch).json()["parts"]
    assert parts == {"t": 422, "history": 422, "signals": 200}  # one bad part blocks nothing
    r = _send(client, vid, h, "series", {"samples": [{"series": "odd_plugin.s", "t": int(time.time()), "v": v} for v in (10**400, 5)]})
    assert r.status_code == 200 and r.json()["stored"] == 1
    huge = 10**30
    assert refused("modules/coding-demo/units", {"rows": [{"id": huge, "values": {"name": "n"}}]}) == 422
    assert _send(client, vid, h, "modules/coding-demo/units", {"delete": [huge, -huge]}).json()["deleted"] == 0
    with db.tx() as conn:
        assert pagemods.get(conn, vid, "coding-demo", huge) is None
    r = client.post(f"/api/v1/vehicles/{vid}/signals", headers=h, content=b"[" * 100_000)
    assert r.status_code == 400 and r.json()["error"] == "invalid_json"


@pytest.fixture()
def zone():
    """The pages in the time zone a test names (the app's own setting); the machine's zone comes back afterwards."""

    def use(name):
        with db.tx() as conn:
            db.set_setting(conn, regional.TZ_SETTING, name)
        regional.apply()

    before = os.environ.get("TZ")
    yield use
    use(None)
    if os.environ.get("TZ") != before:
        os.environ.pop("TZ", None) if before is None else os.environ.__setitem__("TZ", before)
    time.tzset()


@pytest.mark.parametrize("name", ["Pacific/Auckland", "America/Los_Angeles"])
def test_a_time_at_the_edge_of_the_calendar_brings_no_page_down(car, zone, name):
    client, vid, h = car
    zone(name)
    for when in ("0001-01-01T00:00:00Z", "9999-12-31T23:59:59Z"):  # ("zero time" and "never" of some languages)
        assert _send(client, vid, h, "logs", {"lines": [{"message": "m", "ts": when, "kind": "traffic"}]}).status_code == 200
        assert _send(client, vid, h, "data", {"measured_at": when, "odometer_km": 60000, "range_km": 1}).status_code == 200
        assert _send(client, vid, h, "events", {"events": [{"type": "x", "ts": when}]}).status_code == 200
        assert _send(client, vid, h, "trip-summary", {"ts": when, "distance_km": 3}).status_code == 200
    assert set(_pages(client, vid)) == {200}


def _leaves(node, path=()):
    if path:
        yield path
    for key, value in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
        yield from _leaves(value, (*path, key))


def test_an_odd_value_anywhere_in_a_delivery_never_gives_a_server_error(car, api):
    _client, vid, h = car
    now = datetime.now(UTC).isoformat(timespec="seconds")
    event = {"type": "x", "ts": now, "text": "t", "value": 1, "lat": 1, "lon": 2}
    unit = {
        "id": "01",
        "name": "Engine",
        "codes": [{"code": "P0001", "num": "1A", "text": "t", "count": 1, "freeze": {"a": 1}}],
        "info": {"k": "v"},
    }
    bodies = {
        "data": {"measured_at": now, "odometer_km": 51000, "position": {"lat": 1, "lon": 2, "place": "p"}, "warnings": ["w"], "doors": {"fl": "open"}},
        "track": {"points": [{"ts": now, "lat": 1, "lon": 2, "speed_kmh": 3}]},
        "events": {"events": [event]},
        "trip-summary": {"ts": now, "distance_km": 3, "minutes": 4},
        "signals": {"signals": {"odd_plugin.a": 1}},
        "logs": {"lines": [{"message": "m", "ts": now, "kind": "traffic"}]},
        "series": {"samples": [{"series": "odd_plugin.s", "t": int(time.time()), "v": 1, "drive": 1}]},
        "scan": {"ts": now, "odometer_km": 51000, "units": [unit], "values": {"a": 1}, "note": "n"},
        "scan-state": {"state": "waiting", "expected_in_s": 1, "units": [{"id": "01", "name": "Engine"}]},
        "diag-ready": {"reachable": True, "ignition": "on", "ts": now, "ttl_s": 60},
        "fault-catalog": {"version": "1", "entries": [{"unit": "01", "num": "1A", "code": "P0001", "en": "e"}]},
        "plugin-settings": {"values": {"mode": "a", "out": "o"}},
        "batch": {"t": now, "data": {"range_km": 1}, "signals": {"odd_plugin.b": 1}, "settings": {"mode": "b"}, "events": [event],
                  "track": [[now, 1, 2, 3]], "history": [[now, "range_km", 2]]},
        "modules/coding-demo/units": {"rows": [{"id": 1, "values": {"addr": "01", "name": "n"}}], "delete": [9]},
    }  # fmt: skip
    deep = "[" * 12_000 + "]" * 12_000
    odd = [HALF, 10**400, -(10**30), "0001-01-01T00:00:00+05:00", "9999-12-31T23:59:59Z", "0001-01-01T00:00:00Z", "__deep__"]
    bad: list[str] = []
    for what, body in bodies.items():
        for path in _leaves(body):
            for value in odd:
                new = copy.deepcopy(body)
                node = new
                for step in path[:-1]:
                    node = node[step]
                node[path[-1]] = value
                raw = json.dumps(new).replace('"__deep__"', deep)
                method = "PUT" if what == "plugin-settings" else "POST"
                r = api.request(method, f"/api/v1/vehicles/{vid}/{what}", headers={**h, "Content-Type": "application/json"}, content=raw)
                if r.status_code >= 500:
                    bad.append(f"{what} {path} {str(value)[:20]!r} -> {r.status_code}")
        from carassistant import connectors_web

        connectors_web._setting_calls.clear()  # (the limit of 30 writes a minute is not what is tested here)
    assert not bad, f"{len(bad)}: " + "; ".join(bad[:15])
    pages = TestClient(api.app, client=("172.30.32.2", 1), raise_server_exceptions=False)
    assert {pages.get(path).status_code for path in (f"/v/{slug(vid)}/pages/coding-demo", f"/v/{slug(vid)}/log/odd-plugin")} == {200}
    assert set(_pages(_client, vid)) == {200}
