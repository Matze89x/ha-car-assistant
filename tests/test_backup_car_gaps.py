"""What the backup of one car did not bring back, or cut without a word (docs/backup.md): each person's choices for the car, large cars, a file too large to be
restored, packages that are installed here already, the log switch of a plugin, the note about old entities, and the history of values without the plugins."""

import io
import json
import os
import re
import zipfile

import pytest
from tests.test_vehicle_backup import _car, _restore

from carassistant import addons, cleanup, connectors, db, media, seriesdata, userprefs, vehiclebackup


def _export(vid, **more) -> bytes:
    with db.tx() as conn:
        return vehiclebackup.export(conn, vid, **more)


def _one(sql, *args):
    with db.tx() as conn:
        return conn.execute(sql, args).fetchone()[0]


def _restored(data) -> int:
    with db.tx() as conn:
        return vehiclebackup.restore(conn, data)


def _install(vid, package="sim-plugin", settings=None, **manifest) -> int:
    with db.tx() as conn:
        raw = {"id": package, "kind": "plugin", "name": "Sim", "version": "1", **manifest}
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(raw).encode()))
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(settings or {}), pk))
        return pk


# ------------------------------------------------------------------------------------------------ each person's choices


def test_the_choices_of_each_person_travel_without_a_user_name(client):
    vid = _car(client)["id"]
    other = _car(client, "Other Car")["id"]
    with db.tx() as conn:
        for uid, name in ((7, "Driver-One"), (8, "Driver-Two"), (9, "Driver-Three")):
            conn.execute("INSERT INTO users(id, username, created_at) VALUES(?, ?, '2026-01-01')", (uid, name))
        conn.execute(
            "INSERT INTO user_notify_vehicle(user_id, vehicle_id, events, energy_pct, energy_km, plan_km, energy2_pct, lead_days) "
            "VALUES(7, ?, '[\"maint_due\"]', 17, 77, 300, 9, 21)",
            (vid,),
        )
        userprefs.put(conn, 7, "start_car", str(vid))
        userprefs.put(conn, 8, "start_car", str(vid))
    data = _export(vid)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert b"driver-" not in zf.read("vehicle.json").lower()  # no user name in the file
    with db.tx() as conn:
        userprefs.put(conn, 8, "start_car", str(other))  # this person has chosen another car since
    copy = _restored(data)
    with db.tx() as conn:
        assert userprefs.get(conn, 7, "start_car") == str(vid) and userprefs.get(conn, 8, "start_car") == str(other)  # never overwritten
        row = conn.execute("SELECT * FROM user_notify_vehicle WHERE user_id = 7 AND vehicle_id = ?", (copy,)).fetchone()
        assert json.loads(row["events"]) == ["maint_due"]
        assert (row["energy_pct"], row["energy_km"], row["plan_km"], row["energy2_pct"], row["lead_days"]) == (17, 77, 300, 9, 21)
        assert not conn.execute("SELECT 1 FROM user_notify_vehicle WHERE user_id != 7").fetchone()
    # the car is deleted and comes back: the choices with it, and a start car that is gone is no choice
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET archived = 0")
    client.post(f"/v/{copy}/delete")
    client.post(f"/v/{vid}/delete")
    assert not _one("SELECT COUNT(*) FROM vehicles WHERE id IN (?, ?)", vid, copy)
    again = _restored(data)
    with db.tx() as conn:
        assert userprefs.get(conn, 7, "start_car") == str(again)
        assert conn.execute("SELECT energy_pct FROM user_notify_vehicle WHERE user_id = 7 AND vehicle_id = ?", (again,)).fetchone()[0] == 17


def test_the_switch_for_the_settings_leaves_the_choices_out(client):
    vid = _car(client)["id"]
    with db.tx() as conn:
        conn.execute("INSERT INTO users(id, username, created_at) VALUES(7, 'Driver-One', '2026-01-01')")
        userprefs.put(conn, 7, "start_car", str(vid))
    with zipfile.ZipFile(io.BytesIO(_export(vid, parts=frozenset({"trips"})))) as zf:
        assert "people" not in json.loads(zf.read("vehicle.json"))


# ------------------------------------------------------------------------------------------------ large cars are never cut


def test_the_route_points_and_chart_values_of_a_large_car_all_come_back(client, monkeypatch):
    vid = _car(client)["id"]
    with db.tx() as conn:
        trip = conn.execute("INSERT INTO trips(vehicle_id, date) VALUES(?, '2026-01-01')", (vid,)).lastrowid
        conn.executemany("INSERT INTO trip_points(trip_id, seq, lat, lon) VALUES(?, ?, 50, 8)", [(trip, n) for n in range(30)])
        conn.executemany(
            "INSERT INTO series_samples(vehicle_id, series, t, v) VALUES(?, 'boost', ?, 1)", [(vid, 1_700_000_000 + n) for n in range(30)]
        )
    monkeypatch.setattr(vehiclebackup, "MAX_ROWS", 20)  # (the old limit of one list, made small)
    new = _restored(_export(vid))
    assert _one("SELECT COUNT(*) FROM series_samples WHERE vehicle_id = ?", new) == 30
    assert _one("SELECT COUNT(*) FROM trip_points p JOIN trips t ON t.id = p.trip_id WHERE t.vehicle_id = ?", new) == 30
    assert vehiclebackup.LIMITS["series_samples"] >= seriesdata.MAX_SERIES * seriesdata.KEEP_PER_SERIES


def test_entries_are_limited_per_page_as_the_app_itself_keeps_them(client):
    vid = _car(client)["id"]
    with db.tx() as conn:
        conn.executemany(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?, 'coding', ?, ?, '{}', '2026-01-01')",
            [(vid, f"page{p}", n) for p in range(8) for n in range(500)],
        )
    new = _restored(_export(vid))
    assert _one("SELECT COUNT(*) FROM module_rows WHERE vehicle_id = ?", new) == 4000
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?, 'coding', 'page0', 501, '{}', '')",
            (vid,),
        )
    with db.tx() as conn, pytest.raises(vehiclebackup.VehicleBackupError, match=r"err\.vb_rows"):
        vehiclebackup.export(conn, vid)


def test_a_list_that_is_too_long_is_refused_and_nothing_is_touched(client, monkeypatch):
    vid = _car(client)["id"]
    with db.tx() as conn:
        conn.executemany("INSERT INTO service(vehicle_id, date, title) VALUES(?, '2026-01-01', ?)", [(vid, str(n)) for n in range(5)])
    data = _export(vid)
    with db.tx() as conn:
        conn.execute("DELETE FROM service WHERE title != '0'")
    monkeypatch.setattr(vehiclebackup, "MAX_ROWS", 4)
    got = client.post("/vehicles/restore", files={"backup": ("car.zip", data, "application/zip")}, follow_redirects=False)
    assert got.status_code == 303 and "err.vb_rows" in got.headers["location"]
    with db.tx() as conn, pytest.raises(vehiclebackup.VehicleBackupError, match=r"err\.vb_rows"):
        vehiclebackup.replace(conn, data, vid)
    assert _one("SELECT COUNT(*) FROM service") == 1 and _one("SELECT COUNT(*) FROM vehicles") == 1


# ------------------------------------------------------------------------------------------------ never a file that cannot be restored


def test_a_backup_too_large_to_restore_is_not_made(client, monkeypatch):
    vid = _car(client)["id"]
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_media(vehicle_id, kind, file, mime, size, created_at) VALUES(?, 'video', 'a.mp4', 'video/mp4', 1, '')",
            (vid,),
        )
    (media.folder(vid) / "a.mp4").write_bytes(os.urandom(3_000_000))  # (a video is no file of the page Files: it was not counted)
    monkeypatch.setattr(vehiclebackup, "MAX_BYTES", 1_000_000)
    monkeypatch.setattr(vehiclebackup, "FILES_ROOM", 0)
    with db.tx() as conn, pytest.raises(vehiclebackup.VehicleBackupError, match=r"err\.vb_big"):
        vehiclebackup.export(conn, vid)
    got = client.post(f"/v/{vid}/backup.zip", data={}, follow_redirects=False)
    assert got.status_code == 303 and "err.vb_big" in got.headers["location"]
    assert "Manual" in client.get(got.headers["location"]).text  # the message says what to switch off
    with db.tx() as conn:  # the copy kept before a restore is always made
        assert len(vehiclebackup.export(conn, vid, local=True)) > 1_000_000


# ------------------------------------------------------------------------------------------------ packages


def test_a_set_up_package_comes_back_set_up_and_the_switch_is_offered(client):
    _install(_car(client, "Other Car")["id"])  # the package stays on this system
    vid = _car(client)["id"]
    pk = _install(vid)  # set up, without one saved value
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET status = 'configured', active = 1 WHERE id = ?", (pk,))
    data = _export(vid)
    client.post(f"/v/{vid}/delete")
    asked = client.post("/vehicles/restore", files={"backup": ("car.zip", data, "application/zip")})
    assert asked.status_code == 200 and 'name="setup"' in asked.text and "Switch on what was running" in asked.text
    assert "Fetch and set up" not in asked.text  # nothing is fetched
    token = re.search(r'name="token" value="([^"]+)"', asked.text).group(1)
    client.post("/vehicles/restore/confirm", data={"token": token, "mode": "new", "setup": "1"})
    with db.tx() as conn:
        new = conn.execute("SELECT id FROM vehicles WHERE name = 'Backup Car'").fetchone()[0]
        item = addons.list_for(conn, new)[0]
        assert item["status"] == "configured" and item["active"] == 1


def test_a_set_up_package_that_waits_for_its_files_is_set_up_when_it_arrives(client):
    vid = _car(client)["id"]
    pk = _install(vid)
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET status = 'configured' WHERE id = ?", (pk,))
    data = _export(vid)
    client.post(f"/v/{vid}/delete")  # no car has the package any more
    first = _restored(data)
    assert _one("SELECT status FROM vehicle_addons WHERE vehicle_id = ?", first) == "missing"
    second = _restored(_export(first))  # (a backup of the car while it still waits keeps the mark)
    for car in (first, second):
        with db.tx() as conn:
            manifest = addons.parse_package(json.dumps({"id": "sim-plugin", "kind": "plugin", "name": "Sim", "version": "1"}).encode())
            addons.add(conn, car, manifest)
        assert _one("SELECT status FROM vehicle_addons WHERE vehicle_id = ?", car) == "configured"


# ------------------------------------------------------------------------------------------------ settings of a car


def test_the_log_switch_of_a_plugin_and_the_note_about_old_entities_travel_with_the_car(client):
    vid = _car(client)["id"]
    with db.tx() as conn:
        connectors.set_plugin_debug(conn, vid, "sim-plugin", 3)
        db.set_setting(conn, f"legacy_ha.{vid}", '{"odometer_km": "sensor.made_up"}')
    data = _export(vid)
    copy = _restored(data)
    with db.tx() as conn:
        assert connectors.plugin_debug(conn, copy, "sim-plugin")
        assert db.get_setting(conn, f"legacy_ha.{copy}") == '{"odometer_km": "sensor.made_up"}'
    client.post(f"/v/{copy}/delete")
    assert not _one("SELECT COUNT(*) FROM settings WHERE key IN (?, ?)", f"legacy_ha.{copy}", f"debug.{copy}.sim-plugin")
    assert _restore(client, data, "replace").status_code == 303
    with db.tx() as conn:
        assert connectors.plugin_debug(conn, vid, "sim-plugin") and db.get_setting(conn, f"legacy_ha.{vid}")


# ------------------------------------------------------------------------------------------------ history without the plugins


def _history(vid):
    with db.tx() as conn:
        for table, cols, values in (
            ("signal_state", "direction, name, area, hits, last_ts", "'set', 'odometer_km', 'dashboard', 1, '2026-01-01'"),
            ("signal_history", "direction, name, ts, value", "'set', 'odometer_km', '2026-01-01', '1'"),
            ("plugin_usage", "method, endpoint, fields, hits, last_seen", "'POST', '/api/v1/data', 'odometer_km', 1, '2026-01-01'"),
        ):
            conn.execute(f"INSERT INTO {table}(vehicle_id, addon_id, {cols}) VALUES(?, 'sim-plugin', {values})", (vid,))


def _kept(vid) -> list[int]:
    return [_one(f"SELECT COUNT(*) FROM {t} WHERE vehicle_id = ?", vid) for t in ("signal_state", "signal_history", "plugin_usage")]


def test_the_history_of_values_stays_when_the_plugins_are_left_out(client):
    vid = _car(client)["id"]
    pk = _install(vid, settings={"mode": "secret-mode"})
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET rules = ? WHERE id = ?", ('{"odometer_km": "x*1"}', pk))
    _history(vid)
    data = _export(vid, parts=frozenset({"history", "settings"}))
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        assert b"secret-mode" not in zf.read("vehicle.json")  # nothing of the plugin but its name
    copy = _restored(data)
    with db.tx() as conn:
        cleanup.orphans(conn)  # (the weekly cleanup of traces)
        item = addons.list_for(conn, copy)[0]
        assert item["missing"] and item["vals"] == {} and item["token_id"] is None
    assert _kept(copy) == [1, 1, 1]
    # a replace keeps the plugin that is there as it is
    assert _restore(client, data, "replace").status_code == 303
    assert _kept(vid) == [1, 1, 1]
    with db.tx() as conn:
        row = conn.execute("SELECT status, settings, rules FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
        assert row["status"] != "missing" and json.loads(row["settings"]) == {"mode": "secret-mode"} and row["rules"]
