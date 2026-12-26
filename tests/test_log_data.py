"""The page *Log data* (debug switch and log of a car, under More) and the reporting interval, one per car (Settings, Car)."""

import json

from tests.test_web import create_vehicle, slug

from carassistant import addons, cleanup, connectors, db


def _plugin(vid: int, package: str) -> int:
    with db.tx() as conn:
        manifest = addons.parse_package(json.dumps({"id": package, "kind": "plugin", "name": package, "version": "1"}).encode())
        addons.add(conn, vid, manifest)
        return conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (vid, package)).fetchone()["id"]


def _asked(vid: int, package: str) -> int:
    with db.tx() as conn:
        return connectors.control(conn, vid, package)["interval_s"]


def test_log_data_stands_in_more_before_the_integrations_and_the_old_address_leads_there(client):
    vid = create_vehicle(client)
    car = f"/v/{slug(vid)}"
    more = client.get(f"{car}/more").text
    assert more.index(f'href="{car}/log"') < more.index(f'href="{car}/integrations"')
    page = client.get(f"{car}/log").text
    assert f'action="{car}/debug"' in page and 'name="interval"' not in page
    old = client.get(f"{car}/debug?plugin=x", follow_redirects=False)
    assert old.status_code == 303 and old.headers["location"].endswith(f"{car}/log?plugin=x")


def test_the_debug_switch_of_the_car_leaves_everything_once_the_packages_have_their_own(client):
    vid = create_vehicle(client)
    car = f"/v/{slug(vid)}"
    _plugin(vid, "first")
    assert f'action="{car}/debug"' not in client.get(f"{car}/log").text
    client.post(f"/v/{vid}/debug", data={"on": "1"})  # left on from before: it can still be switched off
    assert f'action="{car}/debug"' in client.get(f"{car}/log").text


def test_one_reporting_interval_per_car_for_all_its_plugins(client):
    vid = create_vehicle(client)
    car = f"/v/{slug(vid)}"
    first = _plugin(vid, "first")
    _plugin(vid, "second")
    page = client.get(f"/settings/car?car={slug(vid)}").text
    assert f'action="{car}/interval"' in page
    r = client.post(f"/v/{vid}/interval", data={"interval": "30"}, follow_redirects=False)
    assert r.status_code == 303 and "/settings/car" in r.headers["location"]
    assert _asked(vid, "first") == _asked(vid, "second") == 30
    client.post(f"/v/{vid}/interval", data={"interval": "7"})  # not one of the choices
    assert _asked(vid, "first") == 30
    settings = client.get(f"{car}/plugins/{first}/settings").text
    assert "raw/clear" not in settings  # nothing arrived: no window Raw data


def test_every_plugin_is_asked_with_the_interval_of_the_car(client):
    vid = create_vehicle(client)
    first = _plugin(vid, "first")
    _plugin(vid, "second")
    client.post(f"/v/{vid}/interval", data={"interval": "60"})
    assert (_asked(vid, "first"), _asked(vid, "second")) == (60, 60)
    assert "/interval" not in client.get(f"/v/{slug(vid)}/plugins/{first}/settings").text  # no choice per plugin


def test_each_package_has_its_log_below_log_data(client):
    vid = create_vehicle(client)
    car = f"/v/{slug(vid)}"
    pk = _plugin(vid, "first")
    everything = client.get(f"{car}/log").text
    assert f'href="{car}/log/first"' in everything
    assert "data-live-switch" in everything and "Log data of the car" in everything  # the Live switch at the top; it reads itself again
    assert 'id="auto-root"' in everything
    assert "dbg.clear" not in everything
    assert ">Logs<" in client.get(f"{car}/plugins").text  # the links of the packages say what they do
    one = client.get(f"{car}/log/first")
    assert one.status_code == 200 and f'action="{car}/plugins/{pk}/debug"' in one.text
    assert "data-live-switch" in one.text
    for old in (f"{car}/plugins/{pk}/logs", f"{car}/plugins/first/info?tab=logs", f"{car}/log?plugin=first"):
        r = client.get(old, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].endswith(f"{car}/log/first"), old
    gone = client.get(f"{car}/log/nothing-here", follow_redirects=False)
    assert gone.status_code == 303 and "/log" in gone.headers["location"]


def test_a_data_point_without_a_value_is_not_kept(client):
    vid = create_vehicle(client)
    _plugin(vid, "first")

    def names():
        with db.tx() as conn:
            return {r["name"] for r in connectors.read_state(conn, vid, "first")}

    def send(body):
        with db.tx() as conn:
            connectors.note_state(conn, vid, "first", ["data"], body)

    send({"a": 1, "b": None, "c": "", "d": 0, "e": False})
    assert names() == {"a", "d", "e"}  # nought and no are values
    send({"a": None})
    assert names() == {"d", "e"}  # the value is gone, so is the point
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, 'first', 'data', 'old', '', '2026-01-01')",
            (vid,),
        )
        assert cleanup.empty_points(conn) == 1  # what an older version left


SCRIPT = (db.SCHEMA_DIR / "migrations_113.sql").read_text(encoding="utf-8")


def test_the_log_page_counts_the_lines_and_sets_how_many_are_kept(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "one line")])
    page = client.get(f"/v/{vid}/log", follow_redirects=True).text
    assert "1 of 1000" in page and "#log-settings" in page and 'name="lines"' not in page
    assert 'name="lines"' in client.get("/settings/car").text  # chosen under Settings, Car
    assert client.post(f"/v/{vid}/log/limits", data={"lines": "200", "days": "30"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert (connectors.log_keep(conn, vid), connectors.log_days(conn, vid)) == (200, 30)


def test_the_raw_signals_of_the_car_are_downloaded_and_cleared_alone(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?, 'a.b', '7', '2026-11-24T10:00:00+00:00')", (vid,)
        )
        connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", "stays")])
    assert "a.b = 7" in client.get(f"/v/{vid}/signals.txt", follow_redirects=True).text
    assert client.post(f"/v/{vid}/log/signals/clear", follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert connectors.read_signals(conn, vid) == {} and conn.execute("SELECT COUNT(*) FROM vehicle_logs").fetchone()[0] == 1


def test_the_limits_of_the_log_are_per_car(client):
    one, two = create_vehicle(client, "One Car"), create_vehicle(client, "Two Car")
    with db.tx() as conn:
        for vid in (one, two):
            for n in range(250):
                connectors.write_logs(conn, vid, "plugin-a", [("2026-11-24T10:00:00+00:00", "info", "a", f"line {n}")])
    assert client.post(f"/v/{one}/log/limits", data={"lines": "200", "days": "1"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert (connectors.log_keep(conn, one), connectors.log_days(conn, one)) == (200, 1)
        assert (connectors.log_keep(conn, two), connectors.log_days(conn, two)) == (1000, 7)
        count = "SELECT COUNT(*) FROM vehicle_logs WHERE vehicle_id = ?"
        assert [conn.execute(count, (v,)).fetchone()[0] for v in (one, two)] == [200, 250]  # only the car that asked was cut down


def test_every_car_that_is_there_takes_over_what_was_set_for_all_cars(client, monkeypatch):
    one, two = create_vehicle(client, "One Car"), create_vehicle(client, "Two Car")
    with db.tx() as conn:
        db.set_setting(conn, "logs.max_lines", "500")  # as an older version left it
        db.set_setting(conn, "logs.days", "30")
        db.set_setting(conn, f"loglines.{two}", "2000")  # (a car that has its own already keeps it)
        conn.execute(f"PRAGMA user_version = {db.MIGRATIONS.index(SCRIPT)}")
    monkeypatch.setattr(
        db, "MIGRATIONS", db.MIGRATIONS[: db.MIGRATIONS.index(SCRIPT) + 1]
    )  # this script alone: a later one that adds a column cannot run twice
    db.migrate()
    with db.tx() as conn:
        assert [(connectors.log_keep(conn, v), connectors.log_days(conn, v)) for v in (one, two)] == [(500, 30), (2000, 30)]
        assert conn.execute("SELECT COUNT(*) FROM settings WHERE key IN ('logs.max_lines', 'logs.days')").fetchone()[0] == 0
