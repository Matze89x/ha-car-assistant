"""settings.json of a service: it follows the service's own writes, the same settings saved again restart nothing, and too large an answer is said in the log."""

import json

from tests.test_pluginsvc import MANIFEST, _install, cleanup  # noqa: F401 - the fixture

from carassistant import addons, db, pluginsvc


def _addon(vid, pk):
    with db.tx() as conn:
        return addons.get(conn, vid, pk)


def test_the_same_settings_again_restart_nothing(client, cleanup, monkeypatch):  # noqa: F811
    vid, pk = _install(client)
    restarts = []
    addon = _addon(vid, pk)
    pluginsvc.run_dir(addon["addon_id"], vid).mkdir(parents=True, exist_ok=True)
    with db.tx() as conn:
        pluginsvc.write_settings(conn, addons.get(conn, vid, pk))
    monkeypatch.setattr(pluginsvc, "running", lambda _pk: True)
    monkeypatch.setattr(pluginsvc, "restart", restarts.append)
    pluginsvc.restart_if_changed(pk)
    assert restarts == []
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = 'WZZZ0000000000001' WHERE id = ?", (vid,))
    pluginsvc.restart_if_changed(pk)
    assert restarts == [pk]
    monkeypatch.setattr(pluginsvc, "running", lambda _pk: False)  # (a service that does not run starts, whatever the file says)
    pluginsvc.restart_if_changed(pk)
    assert restarts == [pk, pk]


def test_what_a_service_writes_is_in_its_settings_file_at_once(client, cleanup):  # noqa: F811
    manifest = {**MANIFEST, "id": "self-svc", "settings": [{"key": "once", "label": "Once", "type": "bool", "service_writable": True}]}
    manifest["service"] = {**manifest["service"], "routes": [{"prefix": "/self-svc/", "public": True}]}
    vid, pk = _install(client, manifest=manifest)
    addon = _addon(vid, pk)
    folder = pluginsvc.run_dir(addon["addon_id"], vid)
    folder.mkdir(parents=True, exist_ok=True)
    with db.tx() as conn:
        pluginsvc._prepare_run(conn, addons.get(conn, vid, pk))
    token = (folder / ".token").read_text().strip()
    r = client.put(f"/api/v1/vehicles/{vid}/plugin-settings", json={"values": {"once": True}}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    assert json.loads((folder / "settings.json").read_text())["once"] is True
    r = client.put(
        f"/api/v1/vehicles/{vid}/plugin-settings", json={"values": {"once": False}}, headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 200 and json.loads((folder / "settings.json").read_text())["once"] is False


def test_too_large_an_answer_is_said_later_not_while_the_page_is_drawn(client, cleanup):  # noqa: F811
    _vid, pk = _install(client)
    pluginsvc._told_large.clear()
    pluginsvc._too_large.clear()
    holder = db.connect()
    holder.execute("BEGIN IMMEDIATE")  # (the page that asks may hold the write lock itself)
    try:
        pluginsvc._note_too_large(pk, "/svc/history.json", 100)
        pluginsvc._note_too_large(pk, "/svc/history.json", 100)  # (once per 10 minutes)
    finally:
        holder.rollback()
        holder.close()
    pluginsvc._say_too_large()
    with db.tx() as conn:
        lines = [r[0] for r in conn.execute("SELECT message FROM vehicle_logs WHERE message LIKE '%larger than%'")]
    assert len(lines) == 1 and "/svc/history.json" in lines[0]
