"""Small leftovers of a review: dates at the ends of the calendar, the write lock of the set-up flow and of MCP, a page delivery that is all or nothing,
and the chart of a series named like an official channel when a plugin is removed."""
# ruff: noqa: F811

import json
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import upload
from tests.test_mcp import _key, _ready, call, ing, program, rpc  # noqa: F401
from tests.test_pagemods import PKG, _install
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db, pluginsvc, regional

# ------------------------------------------------------------------ year 1 and 9999 in the zone of the system


@pytest.fixture()
def zone(env):
    def use(name):
        with db.tx() as conn:
            db.set_setting(conn, regional.TZ_SETTING, name)
        regional.apply()

    yield use
    use(None)


EDGES = [("America/New_York", "0001-01-01T00:00:00Z"), ("Europe/Berlin", "9999-12-31T23:30:00Z")]


@pytest.mark.parametrize(("name", "stamp"), EDGES)
def test_a_time_with_no_room_in_the_local_zone_is_shown_as_it_is(zone, name, stamp):
    zone(name)
    assert regional.fdatetime(stamp) == stamp and regional.flog(stamp) == stamp
    moment = datetime.fromisoformat(stamp)
    assert regional.fshort(moment) == str(moment)


def _plugin(client, vid, manifest):
    """Install a plugin, switch it on and give it a token: ``(its number, the headers of its calls)``."""
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        addon = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == manifest["id"])
        token = addons.new_token(conn, vid, addon)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (addon["id"],))
    return addon["id"], {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(("name", "stamp"), EDGES)
def test_a_value_setting_with_such_a_time_does_not_break_the_settings_page(client, zone, name, stamp):
    vid = create_vehicle(client)
    manifest = {
        "id": "edge-time",
        "kind": "plugin",
        "name": "Edge",
        "settings": [{"key": "seen", "label": "Seen", "type": "value", "format": "datetime"}],
    }
    pk, head = _plugin(client, vid, manifest)
    assert client.put(f"/api/v1/vehicles/{vid}/plugin-settings", headers=head, json={"values": {"seen": stamp}}).status_code == 200
    zone(name)
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings")
    assert page.status_code == 200 and stamp in page.text


# ------------------------------------------------------------------ the write lock comes before the read

SAVER = {
    "id": "lock-demo",
    "kind": "plugin",
    "name": "Lock demo",
    "settings": [{"key": "user", "label": "User name", "type": "text"}, {"key": "status", "label": "Status", "type": "value"}],
}


def _while_saving(monkeypatch, name, vid, head):
    """``addons.<name>`` of the person's save: before it runs - the settings are read by then - the plugin writes. It has to wait, not to slip in between."""
    from carassistant import connectors_web, web

    connectors_web._setting_calls.clear()  # (the limit of the settings writes is memory of the process)
    answers: list = []

    def write():
        other = TestClient(web.app, client=("172.30.32.2", 1))  # (a caller of its own, on a thread of its own)
        answers.append(
            other.put(f"/api/v1/vehicles/{vid}/plugin-settings", headers=head, json={"values": {"status": "Running"}}).status_code
        )

    writer = threading.Thread(target=write)
    real = getattr(addons, name)

    def held(*args, **kwargs):
        if writer.ident is None:  # (the plugin's own write passes here, too)
            writer.start()
            writer.join(timeout=1.5)  # (long enough for a write that does not wait for us)
        return real(*args, **kwargs)

    monkeypatch.setattr(addons, name, held)

    def done():
        writer.join(timeout=30)
        assert answers == [200]

    return done


def _values(vid, pk) -> dict:
    with db.tx() as conn:
        return addons.get(conn, vid, pk)["vals"]


@pytest.mark.parametrize(("step", "do", "name"), [("1", "next", "save_flow_values"), ("2", "finish", "set_up")])
def test_the_set_up_flow_does_not_undo_what_the_plugin_writes(client, monkeypatch, step, do, name):
    monkeypatch.setattr(pluginsvc, "restart", lambda pk: None)
    vid = create_vehicle(client)
    flow = [{"id": "who", "type": "form", "settings": ["user"]}, {"id": "bye", "type": "text", "text": "Done."}]
    pk, head = _plugin(client, vid, {**SAVER, "setup": {"title": "Set up", "flow": flow}})
    done = _while_saving(monkeypatch, name, vid, head)
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/guide/flow", data={"step": step, "do": do, "user": "max"})
    assert r.status_code in (200, 303)
    done()
    assert _values(vid, pk)["status"] == "Running"


@pytest.fixture()
def mcp_car(ing, program, monkeypatch):
    _ready(ing, monkeypatch, "write")
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES('Test Car', 'test-car', 'petrol')").lastrowid
    upload(ing, vid, json.dumps(SAVER).encode())
    with db.tx() as conn:
        addon = addons.list_for(conn, vid)[0]
        token = addons.new_token(conn, vid, addon)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (addon["id"],))
    return {"vid": vid, "pk": addon["id"], "key": _key(ing), "head": {"Authorization": f"Bearer {token}"}}


def test_a_settings_write_through_mcp_does_not_undo_what_the_plugin_writes(mcp_car, program, monkeypatch):
    done = _while_saving(monkeypatch, "guide_form", mcp_car["vid"], mcp_car["head"])
    error, got = call(program, mcp_car["key"], "set_plugin_settings", vehicle="test-car", plugin="lock-demo", values={"user": "max"})
    assert not error, got
    done()
    assert _values(mcp_car["vid"], mcp_car["pk"]) == {"user": "max", "status": "Running"}


def test_two_settings_writes_in_one_mcp_batch_are_both_stored(mcp_car, program):
    def message(n, value):
        arguments = {"vehicle": "test-car", "plugin": "lock-demo", "values": {"user": value}}
        return {"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": {"name": "set_plugin_settings", "arguments": arguments}}

    head = {"Authorization": f"Bearer {mcp_car['key']}"}
    answers = program.post("/mcp", json=[message(1, "first"), message(2, "second")], headers=head).json()
    assert [a["result"]["isError"] for a in answers] == [False, False]
    assert _values(mcp_car["vid"], mcp_car["pk"])["user"] == "second"


# ------------------------------------------------------------------ a page delivery is all or nothing


def test_a_wrong_row_later_in_a_page_delivery_stores_nothing(client):
    vid = create_vehicle(client)
    _install(client, vid, PKG)
    with db.tx() as conn:
        head = {"Authorization": f"Bearer {connectors.create_token(conn, 'writer', vid)}"}
    url = f"/api/v1/vehicles/{vid}/modules/coding-demo/units"
    good = {"addr": "09", "name": "Central", "old": "0A0B", "new": "0A0C"}
    bad = {"values": {"addr": "zz", "name": "Bad"}}
    assert client.post(url, headers=head, json={"rows": [{"values": good}, bad]}).status_code == 422
    assert client.get(url, headers=head).json()["rows"] == []
    rid = client.post(url, headers=head, json={"rows": [{"values": good}]}).json()["added"][0]
    assert client.post(url, headers=head, json={"rows": [{"id": rid, "values": {"new": "FFFF"}}, bad]}).status_code == 422
    assert [r["new"] for r in client.get(url, headers=head).json()["rows"]] == ["0A0C"]


# ------------------------------------------------------------------ the chart of a series named like an official channel

ROWS = [{"key": "rows", "type": "items", "label": "Rows", "catalog": [{"id": "coolant_temp_c", "label": "A"}], "fields": []}]


def _chart_left(client, addon_id, others=lambda vid, head: None) -> bool:
    """A plugin sends the signal ``coolant_temp_c`` and its chart, ``others`` act, the plugin is removed: is the chart still there?"""
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, {"id": addon_id, "kind": "plugin", "name": addon_id, "settings": ROWS})
    base = f"/api/v1/vehicles/{vid}"
    assert client.post(f"{base}/signals", json={"signals": {"coolant_temp_c": "90"}}, headers=head).status_code == 200
    samples = [{"series": "coolant_temp_c", "t": int(time.time()), "v": 90.0}]
    assert client.post(f"{base}/series", json={"samples": samples}, headers=head).json()["stored"] == 1
    others(vid, head)
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
        return conn.execute("SELECT COUNT(*) FROM series_samples WHERE series = 'coolant_temp_c'").fetchone()[0] == 1


def test_a_removed_plugin_takes_the_chart_of_a_channel_name_that_only_it_sent(client):
    assert not _chart_left(client, "only-sender")


@pytest.mark.parametrize(
    ("route", "body"), [("signals", {"signals": {"coolant_temp_c": "70"}}), ("data", {"coolant_temp_c": 70})], ids=["signal", "channel"]
)
def test_a_second_sender_of_the_name_keeps_the_chart(client, route, body):
    def second(vid, _head):
        _pk, head = _plugin(client, vid, {"id": f"second-{route}", "kind": "plugin", "name": "Second"})
        assert client.post(f"/api/v1/vehicles/{vid}/{route}", json=body, headers=head).status_code == 200

    assert _chart_left(client, f"first-{route}", second)


def test_a_signal_that_a_script_wrote_later_keeps_the_chart(client):
    def script(vid, _head):  # (a token made by hand: what it sends is noted nowhere, only the value is newer than what the plugin said)
        with db.tx() as conn:
            long_ago = (datetime.now(UTC) - timedelta(days=1)).isoformat(timespec="seconds")
            conn.execute("UPDATE signal_state SET last_ts = ? WHERE vehicle_id = ?", (long_ago, vid))
            head = {"Authorization": f"Bearer {connectors.create_token(conn, 'script', vid)}"}
        assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"coolant_temp_c": "70"}}, headers=head).status_code == 200

    assert _chart_left(client, "before-script", script)
