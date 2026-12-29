"""The guard of the backup of ONE car: what the app keeps for a car cannot be forgotten when it grows (docs/backup.md, "Compatibility").

1. Every key of the settings table the code reads or writes is found (literal, constant, f-string, ``.format``, a small helper that builds it); a key that
   carries something per car is in ``vehiclebackup.SETTINGS`` (carried) or ``SETTINGS_SKIPPED`` (left out, with the reason). A key this scan cannot
   read fails too.
2. Every column of every table that holds something of a car, and every setting kept per car, is filled with a made-up value, backed up, restored into an
   EMPTY system and compared. A new column of a table that ``vehiclebackup`` copies by hand is filled here by itself and fails until it is carried (or
   named below with the reason why it need not be the same)."""

import ast
import json
import re
from pathlib import Path

from tests.test_oauth import SPEC

from carassistant import addons, backupsecrets, config, connectors, db, filestore, habridge, routes, transform, vault, vehiclebackup

APP = Path(vehiclebackup.__file__).parent
PASSPHRASE = "correct horse battery"

# ------------------------------------------------------------------------------------------------ every key

# one value for the whole system, not per car
SERVER_KEYS = {"int.*.*", "int.*.enabled", "int.chargekey.*", "int.fuelkey.*", "int.mqtt.group.*"}
READ_BACK = {  # keys the scan cannot read: (module, expression) -> why it is no new setting of a car
    ("backup", "key"): "the system backup writes back the keys it read",
    ("connectors", "row['key']"): "switches off the debug keys it just read",
    ("web", "name"): "the key of a price service (server level)",
    ("web", "setting"): "a choice of the whole system (sweep, zoom)",
}
CALLS = {"get_setting": 1, "set_setting": 1, "stored_setting": 0}  # the function -> where its key is


class _Scan:
    """What each settings key of the code looks like: constants are filled in, everything else is ``*``."""

    def __init__(self):
        self.trees = {p.stem: ast.parse(p.read_text(encoding="utf-8")) for p in APP.rglob("*.py")}
        self.constants, self.functions, self.imports = {}, {}, {}
        for mod, tree in self.trees.items():
            self.constants[mod] = found = {}
            for node in tree.body:
                if not isinstance(node, ast.Assign):
                    continue
                for target in node.targets:
                    names = target.elts if isinstance(target, ast.Tuple) else [target]
                    values = node.value.elts if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple) else [node.value]
                    for name, value in zip(names, values, strict=False):
                        if isinstance(name, ast.Name) and isinstance(value, ast.Constant) and isinstance(value.value, str):
                            found[name.id] = value.value
            self.functions[mod] = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
            self.imports[mod] = got = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.level:
                    for a in node.names:
                        got[a.asname or a.name] = (node.module.split(".")[-1] if node.module else "", a.name)

    def keys(self, node, mod, local, seen=()) -> set[str] | None:
        """The texts ``node`` can be; ``None`` = cannot be told."""
        if isinstance(node, ast.Constant):
            return {node.value} if isinstance(node.value, str) else None
        if isinstance(node, ast.JoinedStr):
            out = {""}
            for part in node.values:
                got = {part.value} if isinstance(part, ast.Constant) else (self.keys(part.value, mod, local, seen) or {"*"})
                out = {a + b for a in out for b in got}
            return out
        if isinstance(node, ast.IfExp):
            a, b = self.keys(node.body, mod, local, seen), self.keys(node.orelse, mod, local, seen)
            return a | b if a and b else None
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            a, b = self.keys(node.left, mod, local, seen), self.keys(node.right, mod, local, seen)
            return {x + y for x in a for y in b} if a and b else None
        if isinstance(node, ast.Name):
            if node.id in local and node.id not in seen:
                got = [self.keys(v, mod, local, (*seen, node.id)) for v in local[node.id]]
                return set().union(*got) if all(got) else None
            where, name = self.imports[mod].get(node.id, (mod, node.id))
            value = self.constants.get(where, {}).get(name)
            return {value} if value is not None else None
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            alias = node.value.id
            value = self.constants.get(self.imports[mod].get(alias, ("", alias))[1], {}).get(node.attr)
            return {value} if value is not None else None
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr == "format":
                got = self.keys(node.func.value, mod, local, seen)
                return {re.sub(r"\{[^}]*\}", "*", x) for x in got} if got else None
            if isinstance(node.func, ast.Name) and node.func.id in self.functions[mod] and node.func.id not in seen:
                returns = [r.value for r in ast.walk(self.functions[mod][node.func.id]) if isinstance(r, ast.Return) and r.value]
                got = [self.keys(r, mod, {}, (*seen, node.func.id)) for r in returns]
                return set().union(*got) if got and all(got) else None
        return None

    def run(self) -> tuple[set[str], set[tuple[str, str]]]:
        found, unknown = set(), set()
        for mod, tree in self.trees.items():
            done: set[int] = set()
            functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]
            for scope in [*reversed(functions), tree]:  # inner functions first
                local: dict[str, list] = {}
                for n in ast.walk(scope) if scope is not tree else ():
                    if isinstance(n, ast.Assign) and len(n.targets) == 1:
                        target, value = n.targets[0], n.value
                        if isinstance(target, ast.Name):
                            local.setdefault(target.id, []).append(value)
                        elif isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple):
                            for t, v in zip(target.elts, value.elts, strict=False):
                                if isinstance(t, ast.Name):
                                    local.setdefault(t.id, []).append(v)
                for n in ast.walk(scope):
                    if not isinstance(n, ast.Call) or id(n) in done:
                        continue
                    called = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", None)
                    sql = n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) else ""
                    if (
                        called == "execute"
                        and mod != "vehiclebackup"
                        and len(n.args) > 1
                        and re.search(r"\b(FROM|INTO|UPDATE) settings\b", str(sql))
                    ):
                        if isinstance(n.args[1], ast.Tuple) and n.args[1].elts:  # a key that goes straight into the table
                            found |= self.keys(n.args[1].elts[0], mod, local) or set()  # (none: a key read from the table before)
                        continue
                    if called not in CALLS or len(n.args) <= CALLS[called]:
                        continue
                    done.add(id(n))
                    argument = n.args[CALLS[called]]
                    if isinstance(argument, ast.Name) and mod in ("db", "config") and argument.id == "key":
                        continue  # (the functions that read and write a key themselves)
                    got = self.keys(argument, mod, local)
                    if got:
                        found |= got
                    else:
                        unknown.add((mod, ast.unparse(argument)))
        return found, unknown


def _car_keys() -> set[str]:
    """The patterns of the settings kept per car (``*`` = the car's number, a package ...)."""
    found, _unknown = _Scan().run()
    return {k for k in found if "*" in k} - SERVER_KEYS


def _prefix(pattern: str) -> str:
    return pattern.split("*")[0].rstrip(".")


def test_every_key_of_the_settings_table_can_be_read_by_the_guard():
    _found, unknown = _Scan().run()
    assert unknown - set(READ_BACK) == set(), (
        "a settings key the guard cannot read: write it as a constant or an f-string, or name it in READ_BACK with the reason: "
        + ", ".join(f"{m}: {e}" for m, e in sorted(unknown - set(READ_BACK)))
    )


def test_every_setting_of_a_car_is_carried_or_named():
    known = set(vehiclebackup.SETTINGS) | set(vehiclebackup.SETTINGS_SKIPPED)
    missing = sorted(k for k in _car_keys() if _prefix(k) not in known)
    assert not missing, (
        "a setting kept per car is not in vehiclebackup.SETTINGS (back it up) or SETTINGS_SKIPPED (say why not); "
        "one value for the whole system belongs into SERVER_KEYS here: " + ", ".join(missing)
    )
    # the scan sees the ways a key is built: a constant, .format, a helper, more after the number
    assert {"display.limits.*", "legacy_ha.*", "nav.slots.*", "home.start_seen.*", "debug.*.*", "batchseq.*.*.*"} <= _car_keys()


# ------------------------------------------------------------------------------------------------ every column

PACKAGE = "sim-plugin"
MANIFEST = {
    "id": PACKAGE,
    "kind": "plugin",
    "name": "Sim",
    "version": "1",
    "settings": [
        {"key": "mode", "label": "Mode"},
        {"key": "account_pw", "label": "Password", "type": "password"},
        {"key": "client_id", "label": "Client ID", "type": "text"},
        {"key": "client_secret", "label": "Client secret", "type": "password"},
    ],
    "pages": [
        {"id": "notes", "title": "Notes", "item": "Note", "fields": [{"key": "text", "label": "Text", "type": "text", "role": "title"}]}
    ],
    "setup": {"flow": [{"id": "connect", "type": "oauth", "title": "Log in", "oauth": SPEC}]},
}
STAMP = "2026-01-02T03:04:05+00:00"
# a column that points at another row -> the table it points into: the restored one must point at the matching row of the new car
LINKS = {
    "vehicles.media_id": "vehicle_media",
    "vehicles.photo_id": "vehicle_media",
    "appointments.fixed_id": "fixed_costs",
    "appointments.series_id": "appointments",
    "charge_sessions.fuel_id": "fuel",
    "vehicle_track.trip_id": "trips",
    "documents.booked_id": "service",
    "documents.file_id": "file_items",
    "fault_catalog_info.token_id": "api_tokens",
    "vehicle_addons.token_id": "api_tokens",
    "file_folders.parent_id": "file_folders",
    "file_items.folder_id": "file_folders",
    "trip_points.trip_id": "trips",
    "addon_deliveries.addon_pk": "vehicle_addons",
    "ha_bindings.addon_pk": "vehicle_addons",
    "field_claims.addon_pk": "vehicle_addons",
    "connection_links.addon_pk": "vehicle_addons",
    "connection_links.connection_id": "connections",
}
REMADE = {  # a column that need not be the same, and why ("id" and "vehicle_id" are new numbers everywhere)
    "vehicles.slug": "made from the name",
    "vehicles.uid": "a copy is a new car",
    "api_tokens.token_enc": "sealed with the key of this system (the token itself is compared)",
    "vehicle_addons.status": "'missing' until the package is installed (test_backup_car_gaps.py: set up comes back set up)",
    "vehicle_addons.active": "restored switched off; *set up* switches it on",
    "vehicle_addons.manifest": "read again by this app; compared by its parts below",
    "vehicle_addons.settings": "the passwords are sealed anew (compared decrypted below)",
    "vehicle_addons.source_id": "the source of the system that installs it",
    "vehicle_addons.pkg_sha": "of the package that is installed here",
    "vehicle_addons.svc_ok": "an approval: only given by *set up* with the passphrase, for the same package",
    "vehicle_addons.svc_error": "the last problem of the running service",
    "vehicle_addons.svc_started": "when the service was last started",
    "connections.secret": "sealed with the key of this system (compared decrypted below)",
    "connections.error": "the last error of the moment",
    "connections.updated": "when the login was written",
    "field_claims.created": "made again from the bindings",
}
# columns nothing uses any more, empty in every running database: what an older file holds in them is moved at the restore (tests/test_old_data.py)
GONE = (
    "tires.dot",
    "tires.rear_name",
    "vehicles.bind_odometer",
    "vehicles.bind_fuel_level",
    "vehicles.bind_range",
    "vehicles.bind_tracker",
)
# tables with a car column that hold nothing a restore could bring back, besides vehiclebackup.SKIPPED_TABLES
NOT_PER_CAR = {"notify_energy": "what was already told", "push_devices": "a device belongs to the system it signed up at"}
BY_HAND = sorted(set(vehiclebackup.HANDLED) - {"settings", "trip_packed"})  # (trip_packed travels as the rows of trip_points)


class _Filler:
    """One row with a made-up value in EVERY column: what is not said here is made from the column's type, so a new column is filled by itself."""

    def __init__(self, conn):
        self.conn, self.n = conn, 100

    def __call__(self, table: str, **given) -> int:
        row = {}
        for c in self.conn.execute(f"PRAGMA table_info({table})"):
            name = c["name"]
            self.n += 1
            if name in given:
                row[name] = given[name]
            elif name != "id":
                row[name] = self.n if c["type"] == "INTEGER" else self.n + 0.25 if c["type"] == "REAL" else f"{table}.{name}"
        assert set(given) <= set(row), f"{table}: a column that is gone"
        cols = ", ".join(row)
        return self.conn.execute(f"INSERT INTO {table} ({cols}) VALUES ({', '.join('?' * len(row))})", list(row.values())).lastrowid


def _file(conn, fill, vid: int) -> tuple[int, int]:
    outer = fill("file_folders", vehicle_id=vid, parent_id=None, name="Outer", created_at="2026-01-02 03:04:05")
    inner = fill("file_folders", vehicle_id=vid, parent_id=outer, name="Inner", created_at="2026-01-02 03:04:06")
    item = fill("file_items", vehicle_id=vid, folder_id=inner, name="paper.txt", size=5, sha256="cd" * 32, created_at="2026-01-02 03:04:07")
    path = filestore.path_of(vid, item)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"hello")
    return outer, item


def _make_car(conn) -> int:
    """A car with a made-up value everywhere. A first car holds rows too, so that the numbers of the second one differ from those of the restored one."""
    fill = _Filler(conn)
    other = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Other Car', 'petrol')").lastrowid
    for table in ("fuel", "trips", "service", "fixed_costs", "appointments", "vehicle_media"):
        fill(table, vehicle_id=other)
    _file(conn, fill, other)
    fill("api_tokens", vehicle_id=other, token_hash="other")
    gone = {c.split(".")[1]: None for c in GONE if c.startswith("vehicles.")}
    vid = fill(
        "vehicles",
        name="Guard Car",
        slug="guard-car",
        uid="0123456789abcdef",
        fuel_type="petrol",
        media_id=None,
        photo_id=None,
        pass_picture="drawn",
        emission_class="euro6d",  # (a word; a photo id gets its new number: test_vehicle_data.py)
        env_badge="green",
        empty_weight_kg=1590,
        tow_braked_kg=1800,
        tow_unbraked_kg=750,
        co2_g_km=129,
        **gone,
    )
    _outer, paper = _file(conn, fill, vid)
    token = fill(
        "api_tokens",
        vehicle_id=vid,
        name="Plugin token",
        token_hash=connectors._hash("made-up-token"),
        token_enc=vault.encrypt("made-up-token"),
        created_at=STAMP,
        last_used=STAMP,
    )
    row = {}
    for table in vehiclebackup.LISTS:
        given = {"vehicle_id": vid}
        if table == "tires":
            given.update(dot=None, rear_name=None)
        if table == "charge_sessions":
            given["fuel_id"] = row["fuel"]
        if table == "vehicle_track":
            given["trip_id"] = row["trips"]
        if table == "documents":
            given.update(booked_table="service", booked_id=row["service"], file_id=paper, filename="paper.txt")
        if table == "appointments":
            given.update(fixed_id=row["fixed_costs"], series_id=None)
        if table == "fault_catalog_info":
            given["token_id"] = token
        if table in ("signal_state", "signal_history", "plugin_usage", "traffic_plugin", "traffic_log"):
            given["addon_id"] = PACKAGE
        row[table] = fill(table, **given)
    conn.execute("UPDATE appointments SET series_id = id WHERE id = ?", (row["appointments"],))
    conn.execute("UPDATE vehicles SET media_id = ?, photo_id = ? WHERE id = ?", (row["vehicle_media"], row["vehicle_media"], vid))

    fill("trip_points", trip_id=row["trips"], seq=0, lat=50.5, lon=8.5, ts=STAMP)
    second = fill("trips", vehicle_id=vid)  # a drive whose route is packed already
    packed = routes.pack([(51.0, 9.0, STAMP), (51.1, 9.1, STAMP)])
    conn.execute("INSERT INTO trip_packed(trip_id, n, first_seq, data) VALUES(?, 2, 0, ?)", (second, packed))

    manifest = addons.parse_package(json.dumps(MANIFEST).encode())
    settings = {"mode": "eco", "client_id": "made-up-id", "account_pw": vault.encrypt("made-up-pw"), "client_secret": vault.encrypt("s")}
    pk = fill(
        "vehicle_addons",
        vehicle_id=vid,
        kind="plugin",
        addon_id=PACKAGE,
        manifest=json.dumps(manifest),
        status="configured",
        settings=json.dumps(settings),
        token_id=token,
        created_at=STAMP,
        source_url="https://example.com/packages",
        active=1,
    )
    transform.save(conn, pk, {"odometer_km": "x*1"})
    fill("module_rows", vehicle_id=vid, addon_id=PACKAGE, page="notes", sort=3, data=json.dumps({"text": "made up"}), created_at=STAMP)
    fill("addon_deliveries", addon_pk=pk)
    bound = habridge.clean_stored("odometer_km", "sensor.made_up_odometer", {})
    fill("ha_bindings", addon_pk=pk, slot="odometer_km", entity=bound["entity"], options=json.dumps(bound["options"], sort_keys=True))
    fill("field_claims", vehicle_id=vid, field="odometer_km", addon_pk=pk)
    login = json.dumps({"access_token": "made-up-access", "refresh_token": "made-up-refresh"})
    connection = fill(
        "connections",
        plugin=PACKAGE,
        step="connect",
        secret=vault.encrypt(login),
        expires_at="2030-01-01T00:00:00Z",  # (the way the app writes it: oauth._iso)
        state="login_required",
    )
    fill("connection_links", addon_pk=pk, step="connect", connection_id=connection)

    for prefix in (*vehiclebackup.SETTINGS, *vehiclebackup.SETTINGS_SKIPPED):
        db.set_setting(conn, f"{prefix}.{vid}", f"made up {prefix}")
    for pattern in _car_keys():
        if pattern.count("*") > 1 and _prefix(pattern) in vehiclebackup.SETTINGS:  # more after the car's number
            db.set_setting(conn, pattern.replace("*", str(vid), 1).replace("*", PACKAGE), "made up")

    anna = _user(conn, "Anna")
    _user(conn, "Ben")
    fill("user_notify_vehicle", user_id=anna, vehicle_id=vid, events=json.dumps(["maint_due", "appointment"]))
    ben = conn.execute("SELECT id FROM users WHERE username = 'Ben'").fetchone()["id"]
    conn.execute("INSERT INTO user_prefs(user_id, key, value) VALUES(?, 'start_car', ?)", (ben, str(vid)))
    return vid


def _user(conn, name: str) -> int:
    return conn.execute("INSERT INTO users(username, created_at) VALUES(?, ?)", (name, STAMP)).lastrowid


def _dump(conn, vid: int) -> dict[str, list[dict]]:
    """Everything of one car, table by table, in the order the rows were made."""
    mine = "SELECT id FROM vehicle_addons WHERE vehicle_id = ?"
    where = {
        "vehicles": "id = ?",
        "addon_deliveries": f"addon_pk IN ({mine})",
        "ha_bindings": f"addon_pk IN ({mine})",
        "connection_links": f"addon_pk IN ({mine})",
        "connections": f"id IN (SELECT connection_id FROM connection_links WHERE addon_pk IN ({mine}))",
    }
    drives = [r[0] for r in conn.execute("SELECT id FROM trips WHERE vehicle_id = ?", (vid,))]  # (rows and packed routes alike)
    out = {"trip_points": [p for _trip, got in sorted(routes.points_many(conn, drives).items()) for p in got]}
    for table in (*vehiclebackup.LISTS, *(t for t in BY_HAND if t != "trip_points")):
        order = "id" if any(c["name"] == "id" for c in conn.execute(f"PRAGMA table_info({table})")) else "1, 2, 3"
        out[table] = [
            dict(r) for r in conn.execute(f"SELECT * FROM {table} WHERE {where.get(table, 'vehicle_id = ?')} ORDER BY {order}", (vid,))
        ]
    out["user_notify_vehicle"] = [
        dict(r)
        for r in conn.execute(
            "SELECT u.username AS who, n.* FROM user_notify_vehicle n JOIN users u ON u.id = n.user_id WHERE n.vehicle_id = ?", (vid,)
        )
    ]
    for r in out["user_notify_vehicle"]:
        del r["user_id"]
    out["start_car"] = [
        dict(r)
        for r in conn.execute(
            "SELECT u.username AS who FROM user_prefs p JOIN users u ON u.id = p.user_id WHERE p.key = 'start_car' AND p.value = ?",
            (str(vid),),
        )
    ]
    return out


def _settings(conn, vid: int) -> dict[str, str]:
    out = {}
    for r in conn.execute("SELECT key, value FROM settings"):
        for prefix in (*vehiclebackup.SETTINGS, *vehiclebackup.SETTINGS_SKIPPED):
            head = f"{prefix}.{vid}"
            if r["key"] == head or r["key"].startswith(head + "."):
                out[prefix + r["key"][len(head) :]] = r["value"]
    return out


def test_every_table_with_a_car_column_is_part_of_this_round_trip(env):
    with db.tx() as conn:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
        per_car = {t for t in tables if any(c["name"] == "vehicle_id" for c in conn.execute(f"PRAGMA table_info({t})"))}
    covered = (
        set(vehiclebackup.LISTS) | set(BY_HAND) | {"user_notify_vehicle", "user_cars", "user_areas"}
    )  # (these three travel in ``people``)
    left = per_car - covered - set(vehiclebackup.SKIPPED_TABLES) - set(NOT_PER_CAR)
    assert not left, "a table with a car column that no backup of a car carries: " + ", ".join(sorted(left))


def test_every_column_and_every_setting_of_a_car_comes_back_in_an_empty_system(env, tmp_path, monkeypatch):
    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)
    with db.tx() as conn:
        vid = _make_car(conn)
        data = vehiclebackup.export(conn, vid, passphrase=PASSPHRASE)
        before, set_before = _dump(conn, vid), _settings(conn, vid)
    empty = [t for t, rows in before.items() if not rows]
    assert not empty, f"nothing was filled in: {empty}"
    unset = [
        f"{t}.{c}"
        for t, rows in before.items()
        for c, v in rows[0].items()
        if v is None and f"{t}.{c}" not in ("vehicles.photo", "file_folders.parent_id", *GONE)
    ]
    assert not unset, f"a column without a made-up value: {unset}"

    monkeypatch.setenv("CARASSISTANT_DATA", str(tmp_path / "empty"))
    config.forget_settings()
    db.migrate()
    with db.tx() as conn:
        for name in ("Carl", "Ben", "Anna"):  # (the same people under other numbers)
            _user(conn, name)
        new = vehiclebackup.restore(conn, data, PASSPHRASE)
        after, set_after = _dump(conn, new), _settings(conn, new)
        token = conn.execute("SELECT id FROM api_tokens WHERE vehicle_id = ?", (new,)).fetchone()["id"]
        assert connectors.remembered(conn, token) == "made-up-token"
        addon = conn.execute("SELECT * FROM vehicle_addons WHERE vehicle_id = ?", (new,)).fetchone()
        values = {k: vault.decrypt(v) for k, v in json.loads(addon["settings"]).items()}
        assert values == {"mode": "eco", "client_id": "made-up-id", "account_pw": "made-up-pw", "client_secret": "s"}
        manifest = json.loads(addon["manifest"])
        assert [f["key"] for f in manifest["settings"]] == [f["key"] for f in MANIFEST["settings"]] and manifest["pages"]
        login = conn.execute("SELECT secret FROM connections").fetchone()["secret"]
        assert json.loads(vault.decrypt(login))["access_token"] == "made-up-access"
        assert filestore.path_of(new, after["file_items"][0]["id"]).read_bytes() == b"hello"

    numbers = {
        t: {a["id"]: b["id"] for a, b in zip(rows, after[t], strict=False)} for t, rows in before.items() if rows and "id" in rows[0]
    }
    numbers["api_tokens"] = {a["id"]: b["id"] for a, b in zip(before["api_tokens"], after["api_tokens"], strict=False)}
    wrong = []
    for table, rows in before.items():
        if len(after[table]) != len(rows):
            wrong.append(f"{table}: {len(rows)} rows, {len(after[table])} came back")
            continue
        for old, restored in zip(rows, after[table], strict=True):
            for column, value in old.items():
                key = f"{table}.{column}"
                if column in ("id", "vehicle_id") or key in REMADE:
                    continue
                expected = numbers[LINKS[key]].get(value) if key in LINKS and value is not None else value
                if restored[column] != expected:
                    wrong.append(f"{key}: {value!r} came back as {restored[column]!r}")
    assert not wrong, "not carried by the backup of a car (carry it, or name it in REMADE with the reason):\n" + "\n".join(wrong)

    carried = {k: v for k, v in set_before.items() if not any(k == p or k.startswith(p + ".") for p in vehiclebackup.SETTINGS_SKIPPED)}
    assert set_after == carried
    assert "debug." + PACKAGE in carried and "legacy_ha" in carried
