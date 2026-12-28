"""Who may what is in both backups: the car backup carries what each person may see and change of the car (without a user name in the file), the system
backup the accounts with their links, switches and rights."""

from carassistant import accounts, backup, db, rights, vehiclebackup

PW = "correct horse battery staple"


def _car(conn, name="Alpha Wagon"):
    return int(
        conn.execute(
            "INSERT INTO vehicles (name, slug, created_at) VALUES (?, ?, '2026-01-01')", (name, name.lower().replace(" ", "-"))
        ).lastrowid
    )


def _rights(conn, vid):
    car = [(r["user_id"], r["level"]) for r in conn.execute("SELECT * FROM user_cars WHERE vehicle_id = ?", (vid,))]
    areas = sorted((r["user_id"], r["area"], r["level"]) for r in conn.execute("SELECT * FROM user_areas WHERE vehicle_id = ?", (vid,)))
    return car, areas


def test_the_car_backup_carries_the_rights_without_names(env):
    db.migrate()
    with db.tx() as conn:
        vid = _car(conn)
        uid = accounts.create_user(conn, "secretname", PW)
        conn.execute("INSERT INTO user_cars VALUES (?, ?, 'view')", (uid, vid))
        conn.executemany(
            "INSERT INTO user_areas VALUES (?, ?, ?, ?)", [(uid, vid, "fuel", "edit"), (uid, vid, "pkg:some-plugin", "hidden")]
        )
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert b"secretname" not in data
    with db.tx() as conn:
        conn.execute("DELETE FROM vehicles")
        new = vehiclebackup.restore(conn, data)
        assert _rights(conn, new) == ([(uid, "view")], [(uid, "fuel", "edit"), (uid, "pkg:some-plugin", "hidden")])


def test_the_system_backup_carries_accounts_and_rights(env):
    db.migrate()
    with db.tx() as conn:
        vid = _car(conn)
        uid = accounts.create_user(conn, "chief", PW, admin=True)
        other = accounts.create_user(conn, "guest", PW, outside=False, all_cars=None, must_change=True)
        conn.execute("UPDATE users SET ha_id = ?, ha_name = 'Guest' WHERE id = ?", ("b" * 32, other))
        conn.execute("INSERT INTO user_cars VALUES (?, ?, 'view')", (other, vid))
        conn.execute("INSERT INTO user_areas VALUES (?, ?, 'trips', 'hidden')", (other, vid))
        db.set_setting(conn, rights.SWITCH, "1")
        before = [
            dict(r) for r in conn.execute("SELECT id, username, is_admin, outside, must_change, ha_id, all_cars FROM users ORDER BY id")
        ]
    data = backup.create()
    with db.tx() as conn:
        conn.execute("DELETE FROM users WHERE id <> ?", (uid,))
        db.set_setting(conn, rights.SWITCH, None)
    backup.restore(data)
    with db.tx() as conn:
        after = [
            dict(r) for r in conn.execute("SELECT id, username, is_admin, outside, must_change, ha_id, all_cars FROM users ORDER BY id")
        ]
        assert after == before and rights.enabled(conn)
        assert _rights(conn, vid) == ([(other, "view")], [(other, "trips", "hidden")])
