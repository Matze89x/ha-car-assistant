"""How the deliveries of the Plugin API are written: off the event loop, one after the other with a person's save, and without doing the same work twice."""

import asyncio
import json
import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import upload
from tests.test_pagemods import PKG, _install
from tests.test_web import create_vehicle

from carassistant import addons, db, pagemods, trips

MANIFEST = {
    "id": "writes-plugin",
    "kind": "plugin",
    "name": "Writes",
    "settings": [
        {"key": "flag", "label": "Flag", "type": "bool"},
        {"key": "status", "label": "Status", "type": "value"},
    ],
    "setup": {"steps": [{"id": "files", "title": "Set up", "text": "Do it."}]},
}


@pytest.fixture()
def car(client):
    """``(client, vehicle id, the plugin's number, headers)``."""
    from carassistant import connectors_web

    connectors_web._setting_calls.clear()  # (the limit of the settings writes is memory of the process)
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(MANIFEST).encode())
    with db.tx() as conn:
        addon = addons.list_for(conn, vid)[0]
        token = addons.new_token(conn, vid, addon)
    client.post(f"/v/{vid}/integrations/{addon['id']}/active", data={"active": "1"})
    return client, vid, addon["id"], {"Authorization": f"Bearer {token}"}


def _values(vid, pk) -> dict:
    with db.tx() as conn:
        return addons.get(conn, vid, pk)["vals"]


def test_a_page_entry_is_written_on_a_worker_thread_one_delivery_after_the_other(car, monkeypatch):
    from carassistant import connectors_web

    client, vid, _pk, h = car
    _install(client, vid, PKG)
    seen = []
    real = pagemods.api_write

    def spy(*args):
        try:
            asyncio.get_running_loop()
            seen.append("on the event loop")
        except RuntimeError:  # (no loop here: a worker thread)
            seen.append(connectors_web._INTAKE_LOCK.locked())
        return real(*args)

    monkeypatch.setattr(pagemods, "api_write", spy)
    url = f"/api/v1/vehicles/{vid}/modules/coding-demo/units"
    r = client.post(url, headers=h, json={"rows": [{"values": {"addr": "01", "name": "n"}}]})
    assert r.json() == {"ok": True, "added": [r.json()["added"][0]], "changed": 0, "deleted": 0} and seen == [True]


def _person(client, vid, pk, way):
    if way == "switch on a page":
        return client.post(f"/v/{vid}/integrations/{pk}/rowswitch", data={"setting": "flag", "on": "1"})
    if way == "settings page":
        return client.post(f"/v/{vid}/integrations/{pk}/setup", data={"flag": "1"})
    return client.post(f"/v/{vid}/integrations/{pk}/guide/next", data={"flag": "1"})


def _plugin_write(client, vid, h, way):
    from carassistant import web

    other = TestClient(web.app, client=("172.30.32.2", 1))  # (a caller of its own, on a thread of its own)
    if way == "batch":
        return other.post(f"/api/v1/vehicles/{vid}/batch", headers=h, json={"settings": {"status": "Running"}})
    return other.put(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h, json={"values": {"status": "Running"}})


@pytest.mark.parametrize("plugin_way", ["put", "batch"])
@pytest.mark.parametrize("person_way", ["switch on a page", "settings page", "set-up guide"])
def test_a_persons_save_and_the_plugins_write_do_not_undo_each_other(car, monkeypatch, person_way, plugin_way):
    """The plugin writes while the person's save is between reading the settings and writing them back: it has to wait, not to slip in between."""
    client, vid, pk, h = car
    answers: list = []
    writer = threading.Thread(target=lambda: answers.append(_plugin_write(client, vid, h, plugin_way).status_code))
    real = addons.set_up

    def held(*args, **kwargs):
        writer.start()
        writer.join(timeout=1.5)  # (long enough for a write that does not wait for us)
        return real(*args, **kwargs)

    monkeypatch.setattr(addons, "set_up", held)
    assert _person(client, vid, pk, person_way).status_code in (200, 303)
    writer.join(timeout=30)
    assert answers == [200]
    assert _values(vid, pk)["flag"] == "1" and _values(vid, pk)["status"] == "Running"


def test_a_wrong_value_on_the_settings_page_holds_no_write_lock_while_the_page_is_drawn(car, monkeypatch):
    from carassistant import addons_web

    client, vid, pk, _h = car
    free = []
    real = addons_web._settings_page

    def probe(*args, **kwargs):
        with db.connect() as other:
            other.execute("PRAGMA busy_timeout = 0")
            other.execute("BEGIN IMMEDIATE")  # (fails at once when somebody holds the lock)
            free.append(True)
            other.rollback()
        return real(*args, **kwargs)

    monkeypatch.setattr(addons_web, "_settings_page", probe)
    monkeypatch.setattr(addons, "check_settings", lambda *a, **k: {"flag": "err.choice"})
    assert client.post(f"/v/{vid}/integrations/{pk}/setup", data={"flag": "1"}).status_code == 400 and free == [True]


# ------------------------------------------------------------------ resent values: the drives are looked at once


def _ago(**kw) -> str:
    return (datetime.now(UTC) - timedelta(**kw)).isoformat(timespec="seconds")


def _looks(monkeypatch) -> list:
    looks: list = []
    real = trips.from_track
    monkeypatch.setattr(trips, "from_track", lambda *a, **k: looks.append(1) or real(*a, **k))
    return looks


def test_resent_values_look_at_the_drives_once_and_at_every_ignition(car, monkeypatch):
    client, vid, _pk, h = car
    url = f"/api/v1/vehicles/{vid}/batch"
    looks = _looks(monkeypatch)
    plain = [[_ago(minutes=50 - n), "range_km", 100 + n] for n in range(20)]
    assert client.post(url, headers=h, json={"history": plain}).json()["history"]["entries"] == 20
    assert len(looks) == 1
    looks.clear()
    ignition = [[_ago(minutes=20), "ignition", False], [_ago(minutes=10), "ignition", True]]  # (an "off" can end a drive right there)
    assert client.post(url, headers=h, json={"history": plain[:5] + ignition}).json()["history"]["entries"] == 7
    assert len(looks) == 3
    looks.clear()
    assert client.post(url, headers=h, json={"history": [[_ago(minutes=5), "writes_plugin.a", 1]]}).status_code == 200
    assert looks == []  # (signals never did)


def test_a_drive_that_is_over_is_made_from_a_resend_without_ignition(car):
    client, vid, _pk, h = car
    with db.tx() as conn:  # positions that nobody has looked at since
        conn.executemany(
            "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon) VALUES(?,?,?,?)",
            [(vid, _ago(minutes=60 - n), 50 + n / 100, 8) for n in range(5)],
        )
    client.post(f"/api/v1/vehicles/{vid}/batch", headers=h, json={"history": [[_ago(minutes=30), "range_km", 100]]})
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1


def test_a_persons_edit_of_a_page_entry_is_not_undone_by_the_plugins_write(car, monkeypatch):
    """The person saves while the plugin's write is between reading the entry and writing it back: it has to wait, not to slip in between."""
    from carassistant import web

    client, vid, _pk, h = car
    _install(client, vid, PKG)
    api = f"/api/v1/vehicles/{vid}/modules/coding-demo/units"
    rid = client.post(api, headers=h, json={"rows": [{"values": {"addr": "01", "name": "n"}}]}).json()["added"][0]
    other = TestClient(web.app, client=("172.30.32.2", 1))
    answers: list = []
    page = f"/v/{vid}/pages/coding-demo/units/{rid}"
    typed = {"addr": "01", "name": "mine"}
    person = threading.Thread(target=lambda: answers.append(other.post(page, data=typed, follow_redirects=False).status_code))
    real = pagemods.update

    def held(*args):
        if not person.ident:  # the plugin's write: the person saves now
            person.start()
            person.join(timeout=1.5)
        return real(*args)

    monkeypatch.setattr(pagemods, "update", held)
    assert client.post(api, headers=h, json={"rows": [{"id": rid, "values": {"notes": "theirs"}}]}).status_code == 200
    person.join(timeout=30)
    with db.tx() as conn:
        assert answers == [303] and pagemods.get(conn, vid, "coding-demo", rid)["data"]["name"] == "mine"
