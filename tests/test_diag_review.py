"""What the review of the live connection found: the plug is left alone while it works, a job nobody confirms is let go, and only real live plugins get the page."""

import json

from carassistant import db, diagsession, navigation


def _open(vid=1):
    diagsession._SESSIONS.clear()
    sid = diagsession.open_session(vid, "stick")
    diagsession.post(vid, "stick", {"session": sid, "state": "connected"})
    return sid


def test_a_job_nobody_confirms_is_let_go(monkeypatch):
    _open()
    assert diagsession.reserve(1, "scan", "stick")
    clock = diagsession.time.monotonic
    later = clock() + diagsession.HOLD_S + 1
    diagsession._SESSIONS[1]["seen_plugin"] = diagsession._SESSIONS[1]["seen_page"] = later
    monkeypatch.setattr(diagsession.time, "monotonic", lambda: later)
    assert diagsession.get(1)["busy"] == ""


def test_only_the_owner_frees_the_session():
    _open()
    diagsession.reserve(1, "clear", "stick")
    diagsession.release(1, "another")
    assert diagsession.get(1)["busy"] == "clear"


def test_can_and_a_huge_voltage(env):
    sid = _open()
    diagsession.post(1, "stick", {"session": sid, "can": ["scan", "nonsense", 7], "adapter": {"voltage": 10**400}})
    s = diagsession.get(1)
    assert s["can"] == frozenset({"scan"}) and "voltage" not in s["adapter"]


def test_only_a_button_with_the_command_connect_makes_a_plug_page(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Test Car', 'petrol')").lastrowid

        def plugin(name, manifest):
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, created_at) VALUES(?, ?, 'plugin', ?, 1, '2026-01-01')",
                (vid, name, json.dumps(manifest)),
            )

        plugin("cloud", {"buttons": [{"id": "lock", "command": "lock"}], "setup": [{"id": "connect"}]})
        assert not navigation.has_plug_page(conn, vid)
        plugin("stick", {"buttons": [{"id": "c", "command": "connect"}]})
        assert navigation.has_plug_page(conn, vid)


def test_disconnect_and_a_connection_that_ended_unseen(env):
    _open()
    diagsession._SESSIONS[1]["state"] = "failed"
    assert diagsession.ended(1) is not None
    assert diagsession.ended(1) is None  # taken once: a request made afterwards is not discarded by it
