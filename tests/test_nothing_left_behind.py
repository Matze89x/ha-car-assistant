"""Deleting a car or a person leaves nothing behind (and an update takes away what older versions left).

A car that is deleted used to leave its settings (the switches of its functions, its order of pages, its dashboard), and the sealed tokens of a login nobody used
any more; the next car, given the same number, then came with the switches of the deleted one. A person that is deleted left their notification rows. Since
0.6.1 the app takes all of it along, and migration 74 takes away what older versions left."""

from tests.test_web import create_vehicle

from carassistant import accounts, db, modules, vehiclebackup

PREFIXES = (*vehiclebackup.SETTINGS, *vehiclebackup.SETTINGS_SKIPPED)
# The keys that existed when migration 74 was written: it takes away the leftovers of exactly these. A key that came later is taken along from its first day when a
# car is deleted (the loop over PREFIXES above), so no older version can have left it behind and the migration has nothing to say about it.
PREFIXES_AT_74 = (
    "home.widgets",
    "nav.slots",
    "modules.off",
    "debug",
    "interval",
    "equipment.order",
    "charge.home_price",
    "manual.last",
    "sim.token",
    "mqtt.notice",
)


def _car_settings(conn, vid: int) -> list[str]:
    return [r[0] for r in conn.execute("SELECT key FROM settings WHERE key GLOB ?", (f"*.{vid}",))] + [
        r[0] for r in conn.execute("SELECT key FROM settings WHERE key GLOB ?", (f"*.{vid}.*",))
    ]


def _give_a_car_every_setting(conn, vid: int, prefixes=PREFIXES) -> None:
    for prefix in prefixes:
        db.set_setting(conn, f"{prefix}.{vid}", "x")
    db.set_setting(conn, f"debug.{vid}.7", "x")  # a key may carry more behind the number (the install of a plugin)


def test_deleting_a_car_takes_its_settings_its_notification_rows_and_its_unused_logins_along(client):
    keep = create_vehicle(client, "Keeper")
    gone = create_vehicle(client, "Gone")
    with db.tx() as conn:
        _give_a_car_every_setting(conn, keep)
        _give_a_car_every_setting(conn, gone)
        modules.set_vehicle_enabled(conn, gone, "mods", False)  # (the Workshop is off for it)
        uid = accounts.create_user(conn, "alice", "correct horse battery staple", admin=False)
        for vid in (keep, gone):
            conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id) VALUES(?, ?)", (uid, vid))
            conn.execute("INSERT INTO notify_energy(user_id, vehicle_id, fired, at) VALUES(?, ?, 1, '2026-11-01')", (uid, vid))
        conn.execute(
            "INSERT INTO connections(plugin, step, secret, updated) VALUES('p', 's', 'sealed', '2026-11-01')"
        )  # a login no install uses
        assert len(_car_settings(conn, gone)) >= len(PREFIXES) + 1

    assert client.post(f"/v/{gone}/delete").status_code == 303

    with db.tx() as conn:
        assert _car_settings(conn, gone) == []  # not a key is left
        assert len(_car_settings(conn, keep)) >= len(PREFIXES) + 1  # the other car keeps all of its own
        assert conn.execute("SELECT COUNT(*) FROM user_notify_vehicle WHERE vehicle_id = ?", (gone,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM notify_energy WHERE vehicle_id = ?", (gone,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM user_notify_vehicle WHERE vehicle_id = ?", (keep,)).fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM connections").fetchone()[0] == 0  # the tokens nobody uses any more went with it


def test_the_next_car_does_not_inherit_what_the_deleted_one_had(client):
    gone = create_vehicle(client, "Gone")
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, gone, "service", False)  # the whole Workshop off for that car
        assert modules.vehicle_off(conn, gone) >= {"service", "tasks", "parts", "mods"}
    assert client.post(f"/v/{gone}/delete").status_code == 303
    fresh = create_vehicle(client, "Fresh")
    assert fresh == gone  # (the number is given again - which is why the settings must not stay)
    with db.tx() as conn:
        assert not {"service", "tasks", "parts", "mods"} & modules.vehicle_off(conn, fresh)  # a new car starts clean


def test_deleting_a_person_takes_their_notification_rows_along_and_leaves_home_assistants_own(client):
    car = create_vehicle(client)
    with db.tx() as conn:
        uid = accounts.create_user(conn, "bob", "another long passphrase here", admin=False)
        for who in (uid, 0):  # 0 = the notification of Home Assistant itself (no row of ``users``)
            conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id) VALUES(?, ?)", (who, car))
            conn.execute("INSERT INTO notify_energy(user_id, vehicle_id, fired, at) VALUES(?, ?, 1, '2026-11-01')", (who, car))
        accounts.delete_user(conn, uid, None)
        for table in ("user_notify_vehicle", "notify_energy"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id = ?", (uid,)).fetchone()[0] == 0
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE user_id = 0").fetchone()[0] == 1


def test_migration_74_takes_away_what_older_versions_left_and_nothing_else(client):
    car = create_vehicle(client, "Stays")
    assert len(db.MIGRATIONS) >= 74
    script = (db.SCHEMA_DIR / "migrations_74.sql").read_text(encoding="utf-8")
    assert db.MIGRATIONS[73] == script  # (it is the 74th)
    assert set(PREFIXES_AT_74) <= set(PREFIXES)  # (a key of that time is still a key of a car)
    for (
        prefix
    ) in PREFIXES_AT_74:  # every per-car setting of that time is cleaned (tests/test_backup_compat.py keeps the list of the code complete)
        assert f"'{prefix}.[0-9]*'" in script, prefix
    with db.tx() as conn:
        uid = accounts.create_user(conn, "carol", "yet another long passphrase", admin=False)
        _give_a_car_every_setting(conn, car, PREFIXES_AT_74)
        _give_a_car_every_setting(conn, 990, PREFIXES_AT_74)  # the leftovers of a car that is gone
        db.set_setting(conn, "debug.level", "x")  # (a key of the same family that is no car's: it stays)
        db.set_setting(conn, "ui.page_size", "10")
        for vid, who in (
            (990, uid),
            (car, 991),
            (car, 0),
            (car, uid),
        ):  # 990: gone car, 991: gone person, 0: Home Assistant, uid + car: all there
            conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id) VALUES(?, ?)", (who, vid))
            conn.execute("INSERT INTO notify_energy(user_id, vehicle_id, fired, at) VALUES(?, ?, 1, '2026-11-01')", (who, vid))
        conn.execute(
            "INSERT INTO connections(id, plugin, step, secret, updated) VALUES(501, 'p', 's', 'a', '2026-11-01')"
        )  # no install uses it
        addon = conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, created_at) VALUES(?, 'plugin', 'p', '{}', '2026-11-01')",
            (car,),
        ).lastrowid
        conn.execute(
            "INSERT INTO connections(id, plugin, step, secret, updated) VALUES(502, 'p', 's', 'b', '2026-11-01')"
        )  # used by an install
        conn.execute("INSERT INTO connection_links(addon_pk, step, connection_id) VALUES(?, 's', 502)", (addon,))

        conn.execute(
            "CREATE TABLE IF NOT EXISTS push_device_cars(device_id INTEGER)"
        )  # (the two unused tables an older database still has)
        conn.execute("CREATE TABLE IF NOT EXISTS recovery_codes(id INTEGER)")

        conn.executescript(script)

        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert not {"push_device_cars", "recovery_codes"} & names  # dropped: nothing reads them, they are empty

        assert _car_settings(conn, 990) == []
        assert len(_car_settings(conn, car)) >= len(PREFIXES_AT_74) + 1
        assert db.get_setting(conn, "debug.level") == "x" and db.get_setting(conn, "ui.page_size") == "10"
        rows = sorted(tuple(r) for r in conn.execute("SELECT user_id, vehicle_id FROM user_notify_vehicle"))
        assert rows == sorted([(0, car), (uid, car)])  # the gone car and the gone person are away, Home Assistant's own stays
        assert sorted(tuple(r) for r in conn.execute("SELECT user_id, vehicle_id FROM notify_energy")) == rows
        assert [r[0] for r in conn.execute("SELECT id FROM connections")] == [502]  # the login that something uses stays
