"""Backup and restore of ONE vehicle (everything that belongs to that car only), separate from the backup of the whole system (backup.py).

A vehicle backup is a zip: ``vehicle.json`` (the data), ``files/`` (the files of the page Files - the invoices among them -, photos, videos) and - when the person chose a passphrase -
``secrets.enc`` (tokens, passwords, access keys and codes of that car, encrypted: backupsecrets.py). It holds the vehicle, all its lists (service,
fuel, charging sessions, trips with their route, ...), its live values, its settings, what each person chose for THIS car (notifications, start car: without a user
name, see ``_people``), its connection tokens (as the hash the server keeps, so a
plugin keeps working with the token it already has) and its integrations and plugins with their settings and where each came from (source,
version, checksum, whether it was running) - but NOT the packages themselves: a restore fetches them again from their source (restoresetup.py).
Restored as a NEW vehicle (or into the car it belongs to). Nothing is ever cut: a list that is longer than a backup takes is refused (``_check_sizes``), and so is
a file that would be too large to restore.

Compatibility: ``format`` is the layout. Every newer app restores every older format (``MIN_FORMAT`` .. ``FORMAT``; tests/test_backup_compat.py restores
the golden file of each one); a backup from a newer app is refused with a hint to update. The reader ignores columns it does not know and fills
missing ones with their default, so small additions never break an old backup.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import secrets
import shutil
import sqlite3
import sys
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from . import __version__, appicon, backupsecrets, config, db, routes, seriesdata, slugs, tripnames, userprefs, vault, zipsource

log = logging.getLogger(__name__)

FORMAT = 3  # 3: the files of the explorer (``file_folders``, ``file_items``, ``files/explorer/<id>``; ``with_files`` says whether their bytes came along); 2: more tables of a car, every setting of a car, where a package came from, secrets in a passphrase block
MIN_FORMAT = 1
MAX_BYTES = 500 * 1024 * 1024
MAX_ROWS = 500_000  # rows of one list of a car that a backup takes; a longer one is refused, never cut
LIMITS = {  # the lists the app itself lets grow past that
    "series_samples": seriesdata.MAX_SERIES * (seriesdata.KEEP_PER_SERIES + 1),
    "trip_points": sys.maxsize,  # (every drive keeps its route for good: only the size of the file limits it)
}
FILES_ROOM = (
    64 * 1024 * 1024
)  # what the rest of a backup (the data, the photos, the manual) may take next to the files within ``MAX_BYTES``

# tables that hold one vehicle's rows (vehicle_id column); id columns are re-created on restore
LISTS = (
    "odometer",
    "service",
    "fixed_costs",  # (before the appointments: the appointment of a contract end follows the new number of its cost)
    "appointments",
    "mods",
    "tires",
    "tire_pressure",
    "tasks",
    "fuel",
    "trips",
    "counters",
    "parts",
    "documents",
    "vehicle_media",
    "equipment",
    "manuals",
    "manual_chapters",
    "manual_pages",
    "live",
    "charge_sessions",  # the fuel_id of a session follows the new id of its refuel (see _fill)
    "trip_summaries",
    "vehicle_events",
    "vehicle_track",
    "vehicle_signals",
    "row_values",  # the raw values of the rows of the plugins (rowsio.store)
    "signal_state",
    "signal_history",
    "plugin_usage",
    "vehicle_messages",  # the history of the messages of the car
    "vehicle_scans",  # the reports of diagnostic scans (scans.py)
    "place_aliases",  # own names for places (aliases.py)
    "hidden_codes",  # fault codes put aside for good (scans.py)
    "done_codes",  # fault codes marked as done, one row each time (scans.py)
    "fault_catalog",  # the fault texts a plugin delivered for this car (faultcatalog.py)
    "fault_catalog_info",
    "api_traffic",  # the data that went in and out for this car, per day and channel (traffic.py)
    "scan_requests",  # the log of the diagnosis requests (scanlog.py)
    "api_traffic_route",  # the same, per call (the route template) (traffic.py)
    "traffic_plugin",  # the same, per plugin (traffic.py)
    "series_samples",  # values over time for the big chart of a chart page (seriesdata.py)
    "battery12_days",  # the 12 V battery: the lowest reading of each day (battery12.py)
    "traffic_log",  # the request log of the Plugin API and the plugin services of this car: a route template, a status, sizes - no token, no body (traffic.py)
)
SETTINGS = (
    "home.widgets",
    "home.start_seen",
    "nav.slots",
    "modules.off",
    "debug",
    "interval",
    "loglines",  # how many log lines per plugin are kept for this car, and for how long (connectors.log_keep)
    "logdays",
    "equipment.order",
    "charge.home_price",
    "manual.last",
    "display.limits",  # the limits a person set on the value pages of an integration (display.py)
    "warnbar",  # the warning bar under the car: fields off, limits (warnbar.py)
    "dpf.regens",  # the regenerations of the soot filter seen so far: the next one is estimated from them (soot.py)
    "scan.cleared",  # the control units a clearing was sent to that were not read again yet (scans.py)
    "legacy_ha",  # the note with the old Home Assistant entities of the car, until it was read (ha_legacy.py)
    "driver_default",  # the usual driver of the car (tripnames.py): the name a new drive gets when nobody else is named
    "category_default",  # ... and the usual category of its new drives
    "demo.drivers",  # the names of the driver list a demo car brought with it: they go when the car is deleted (tripnames.py)
)  # per-vehicle settings: "<prefix>.<vehicle id>", some with more after the number (``debug.<car>.<package>``); tests/test_backup_guard.py checks that every such key of the code is here or in SETTINGS_SKIPPED
SETTINGS_SKIPPED = {
    "sim.token": "the token of the demo player: made again when it is switched on",
    "mqtt.notice": "what was last announced to Home Assistant: made again",
    "setup.new": "the time a car was made by the form while it is still in its first step (two hours, gone when it passes): a restored car has passed it",
    "scan.asked": "when a diagnosis was asked for (the Diagnosis tab waits for its answer): a minute's news, nothing a restored car should wait for",
    "scan.state": "what a plugin last said about the diagnosis that runs (the clock, the units found so far): news of the moment, nothing a restored car should show",
    "scan.withdrawn": "a request a plugin gave up: news of the moment",
    "batchseq": "how far the batches of a plugin's token were counted: the restored car starts anew",
}

# Every table of the database is named in exactly one of these places (a test checks it, so a new table cannot be forgotten):
HANDLED = frozenset(
    {
        "vehicles",
        "api_tokens",
        "vehicle_addons",
        "module_rows",
        "settings",
        "trip_points",
        "trip_packed",  # (exported as the rows of ``trip_points``; packed again here after a while)
        "addon_deliveries",
        "connections",
        "connection_links",
        "ha_bindings",
        "field_claims",
        "file_folders",
        "file_items",
    }
)  # taken care of by name in export / _fill / _wipe (a connection: only its tokens in the secrets block; the claims are made again from the bindings)
SKIPPED_TABLES = {
    "vehicle_logs": "log lines of the plugins (kept for 7 days)",
    "plugin_raw": "the raw data view of a plugin: the last value per field, for looking for faults - it fills again with the next delivery",
    "plugin_state": "the last value of every name a plugin sent (the block Current state of its log): it fills again with the next delivery",
    "vehicle_traffic": "the traffic view of a plugin while debug is on (kept for 7 days)",
    "oauth_pending": "a login with an account that has begun and is good for ten minutes",
    "charge_samples": "the power curve of a running charge (a point a minute, kept for two weeks): the energy of a charge is in charge_sessions",
    "trip_style": "the driving style of a recorded drive, worked out from its positions (drivestyle.py): it is made again by itself after a restore",
}
SYSTEM_TABLES = frozenset(  # people, devices, the packages' sources and the lists of drivers and categories: part of the backup of the whole system only (what a person chose for ONE car also travels with it: ``_people``; the names on a car's drives: ``_names_restore``)
    {
        "auth_challenges", "mcp_keys", "mcp_log", "notify_energy", "notify_log", "notify_state", "passkeys", "place_names",
        "push_devices", "sessions", "source_cache", "source_packages", "sources", "user_notify",
        "user_notify_vehicle", "user_prefs", "users", "user_cars", "user_areas", "traffic_server", "trip_names",
    }
)  # fmt: skip
SCALARS = (str, int, float, type(None))
PART_TABLES = {
    "manual": ("manuals", "manual_chapters", "manual_pages"),  # the manual and (below) its page images
    "trips": ("trips", "trip_summaries", "vehicle_track"),  # the recorded drives (their points follow them)
    "history": (
        "vehicle_events",
        "vehicle_messages",
        "signal_history",
        "battery12_days",
        "vehicle_scans",
        "plugin_usage",
        "scan_requests",
    ),  # what the car reported over time
}
PARTS = (
    "manual",
    "trips",
    "history",
    "settings",
    "plugins",
)  # what a person may leave out of a backup (the car and its other lists are always in; the files have ``files``)


class VehicleBackupError(ValueError):
    """The file is not a usable vehicle backup; the message is an i18n key."""


def _rows(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _safe(name: str) -> bool:
    p = PurePosixPath(name)
    return (
        not p.is_absolute()
        and ".." not in p.parts
        and (name in ("vehicle.json", backupsecrets.NAME, backupsecrets.LOCAL_NAME) or p.parts[0] == "files")
    )


def export(
    conn: sqlite3.Connection,
    vid: int,
    with_codes: bool = False,
    passphrase: str | None = None,
    local: bool = False,
    files: bool = True,
    out: BinaryIO | None = None,
    parts: frozenset[str] | None = None,
) -> bytes:
    """The backup of one car as a zip. Without ``passphrase`` it holds no secret (no kept token, no password, no key, no access code unless the older
    ``with_codes`` is asked for); with one, all of them travel in the block ``secrets.enc``. ``local`` is for the safety copy that stays on this system:
    the same block, sealed with this system's key instead (``secrets.sys``). ``files=False`` leaves the bytes of the page Files out (the folders and files are then
    not in the backup at all); with them a car whose files are larger than a backup may be raises ``err.vb_files_big``: they have their own zip (page Files).
    A backup that could never be restored is refused here: ``err.vb_big`` (the file is larger than a restore reads; a safety copy is always made) and
    ``err.vb_rows`` (a list is longer than a backup takes).
    ``parts`` names what comes along besides the car and its lists (``PARTS``); ``None`` = all of it (the safety copy and every older caller). The file says which parts
    it holds (``parts``); a restore only brings back what is in it."""
    from . import filestore, manual, media, transform

    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    if vehicle is None:
        raise VehicleBackupError("err.vb_missing")
    if not vehicle["uid"]:  # a car gets its identity the first time it is backed up
        conn.execute("UPDATE vehicles SET uid = ? WHERE id = ?", (secrets.token_hex(8), vid))
        vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    data: dict = {
        "app": "carassistant",
        "kind": "vehicle",
        "format": FORMAT,
        "version": __version__,
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
        "with_files": bool(files),
        "parts": [p for p in PARTS if parts is None or p in parts],
        "vehicle": {k: v for k, v in dict(vehicle).items() if k not in ("id", "slug")},
        "tables": {},
        "settings": {},
        "tokens": [],
        "addons": [],
    }
    left_out = {t for part, names in PART_TABLES.items() if parts is not None and part not in parts for t in names}
    plugins = parts is None or "plugins" in parts
    for table in LISTS:
        data["tables"][table] = [] if table in left_out else _rows(conn, f"SELECT * FROM {table} WHERE vehicle_id = ?", (vid,))
    if files:
        data["tables"]["file_folders"] = _rows(conn, "SELECT * FROM file_folders WHERE vehicle_id = ? ORDER BY id", (vid,))
        data["tables"]["file_items"] = _rows(conn, "SELECT * FROM file_items WHERE vehicle_id = ? ORDER BY id", (vid,))
        if sum(int(r["size"] or 0) for r in data["tables"]["file_items"]) > MAX_BYTES - FILES_ROOM:
            raise VehicleBackupError("err.vb_files_big")
    data["tables"]["trip_points"] = (
        []
        if parts is not None and "trips" not in parts
        else [  # (rows as ever, also for packed routes: the file looks the same)
            p
            for _trip, got in sorted(
                routes.points_many(conn, [r[0] for r in conn.execute("SELECT id FROM trips WHERE vehicle_id = ?", (vid,))]).items()
            )
            for p in got
        ]
    )
    if parts is None or "trips" in parts:
        data["trip_names"] = tripnames.stored(conn, vid)  # the categories and drivers to pick from
    if parts is None or "settings" in parts:
        data["log_limits"] = (
            True  # this file says how many log lines the car keeps (no key = the default); an older file says nothing about it
        )
        for prefix in SETTINGS:
            key = f"{prefix}.{vid}"
            for row in conn.execute("SELECT key, value FROM settings WHERE key = ? OR key LIKE ?", (key, f"{key}.%")).fetchall():
                data["settings"][prefix + row["key"][len(key) :]] = row["value"]  # ("debug.<package>": the car's number is not in the file)
        if people := _people(conn, vid):
            data["people"] = people
    if not plugins and "history" in parts:  # the history of the values is kept per package, and the cleanup of traces deletes what no
        named = {  # entry of the car names: the packages it belongs to are named (nothing else of them), and a restore keeps a place for each
            r["addon_id"] for table in ("signal_state", "signal_history", "plugin_usage") for r in data["tables"][table]
        }
        data["history_addons"] = [
            {
                "addon_id": a["addon_id"],
                "kind": a["kind"],
                "manifest": {k: json.loads(a["manifest"]).get(k) for k in ("id", "kind", "name", "version")},
            }
            for a in conn.execute("SELECT addon_id, kind, manifest FROM vehicle_addons WHERE vehicle_id = ? ORDER BY id", (vid,))
            if a["addon_id"] in named
        ]
    data["tokens"] = (
        _rows(conn, "SELECT id, name, token_hash, created_at, last_used FROM api_tokens WHERE vehicle_id = ?", (vid,)) if plugins else []
    )
    from . import connectors

    secret: dict | None = (
        {"v": 1, "tokens": {}, "addons": {}, "source_keys": {}, "approvals": {}, "connections": {}, "modules": None}
        if (passphrase or local) and plugins
        else None
    )  # (the secrets belong to the plugins and their connections: a backup without them holds none)
    for tok in data["tokens"]:  # the hash is no secret (it opens nothing); the kept token itself goes into the secrets block only
        kept = connectors.remembered(conn, tok["id"])
        if kept and secret is not None:
            secret["tokens"][str(tok["id"])] = kept
    for a in (
        conn.execute(
            "SELECT a.*, COALESCE(s.url, a.source_url) AS origin, s.name AS source_name FROM vehicle_addons a "
            "LEFT JOIN sources s ON s.id = a.source_id WHERE a.vehicle_id = ? ORDER BY a.id",
            (vid,),
        )
        if plugins
        else ()
    ):
        manifest = json.loads(a["manifest"])
        if secret is not None:
            passwords = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "password"}
            kept = {k: vault.decrypt(v) for k, v in json.loads(a["settings"] or "{}").items() if k in passwords and isinstance(v, str)}
            if any(kept.values()):
                secret["addons"][a["addon_id"]] = {k: v for k, v in kept.items() if v}
            from . import addons as _addons

            fingerprint = _addons.approval_fingerprint(manifest)
            if (
                fingerprint and a["svc_ok"] == fingerprint and a["pkg_sha"]
            ):  # what an administrator approved: the same package may be approved again (restoresetup.py)
                secret["approvals"][a["addon_id"]] = {"svc_ok": fingerprint, "pkg_sha": a["pkg_sha"]}
            from . import oauth

            if logins := oauth.export(
                conn, a["id"]
            ):  # the tokens of a login with an account: the person need not log in again after a restore
                secret["connections"][a["addon_id"]] = logins
            if a["origin"] and a["source_id"]:
                key = vault.decrypt(
                    (conn.execute("SELECT token FROM sources WHERE id = ?", (a["source_id"],)).fetchone() or {"token": None})["token"]
                )
                if key:
                    secret["source_keys"][a["origin"]] = key
        data["addons"].append(
            {
                "id": a["id"],  # the number it had here: the files it handed out (addon_deliveries) point to it
                "addon_id": a["addon_id"],
                "kind": a["kind"],
                "manifest": manifest,
                "settings": {  # a password (login data of a web service, ...) travels only in the passphrase block, never in the plain file
                    k: v
                    for k, v in json.loads(a["settings"] or "{}").items()
                    if k not in {f["key"] for f in manifest.get("settings", []) if f.get("type") == "password"}
                },
                "rules": transform.read(conn, a["id"]),  # the person's conversions of the values it sends
                "status": a["status"],
                "active": bool(a["active"]),
                "token_id": a["token_id"],
                "created_at": a["created_at"],
                "source_url": a["origin"],  # (format 1 only knew this)
                "source": {"url": a["origin"], "name": a["source_name"] or ""} if a["origin"] else None,
                "version": str(manifest.get("version") or ""),
                "pkg_sha": a["pkg_sha"],
            }
        )
    data["tables"]["addon_deliveries"] = (
        _rows(conn, "SELECT d.* FROM addon_deliveries d JOIN vehicle_addons a ON a.id = d.addon_pk WHERE a.vehicle_id = ?", (vid,))
        if plugins
        else []
    )
    data["tables"]["ha_bindings"] = (
        _rows(  # the entities of Home Assistant a plugin reads for this car (the interfaces they take follow from them)
            conn, "SELECT b.* FROM ha_bindings b JOIN vehicle_addons a ON a.id = b.addon_pk WHERE a.vehicle_id = ?", (vid,)
        )
        if plugins
        else []
    )
    from . import pagemods

    data["modules"] = pagemods.export(conn, vid, with_codes) if plugins else []  # the entries of the pages of the car's integrations
    if secret is not None:
        secret["modules"] = pagemods.export(conn, vid, True)  # the same entries WITH their access codes
    data["secrets"] = secret is not None
    _check_sizes(data)
    buffer = out if out is not None else io.BytesIO()  # (a file to write into: nothing is held in memory, the result is empty)
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("vehicle.json", json.dumps(data, ensure_ascii=False))
        if secret is not None:
            if passphrase:
                zf.writestr(backupsecrets.NAME, backupsecrets.seal(secret, passphrase))
            else:
                zf.writestr(backupsecrets.LOCAL_NAME, backupsecrets.seal_local(secret))
        for item in data["tables"].get(
            "file_items", []
        ):  # the bytes of the explorer (a picture, a PDF, a zip is already packed: stored as it is)
            path = filestore.path_of(vid, item["id"])
            if path.is_file():
                zf.write(
                    path,
                    f"files/explorer/{item['id']}",
                    compress_type=filestore.zip_type(item["name"]),
                )
        for doc in data["tables"]["documents"]:
            if doc.get("file_id"):
                continue  # (its file is an entry of the explorer, above)
            path = config.files_dir() / str(vid) / f"{doc['id']}{Path(doc['filename']).suffix.lower()}"
            if path.is_file():  # a paper whose file is still at the old place
                zf.write(path, f"files/documents/{path.name}")
        for item in data["tables"]["vehicle_media"]:
            path = media.folder(vid) / Path(item["file"]).name
            if path.is_file():
                zf.write(path, f"files/media/{path.name}")
            still = media.poster_of(vid, item)
            if still.is_file():
                zf.write(still, f"files/media/{still.name}")
        if data["tables"]["manuals"] and manual.folder(vid).is_dir():  # page images of the manual (already compressed: stored as they are)
            for path in sorted(manual.folder(vid).iterdir()):
                if path.is_file():
                    zf.write(path, f"files/manual/{path.name}", compress_type=zipfile.ZIP_STORED)
        if appicon.custom_path(vid).is_file():  # the car's own app icon
            zf.write(appicon.custom_path(vid), "files/icon.png")
    if not local and zipsource.size_of(buffer) > MAX_BYTES:  # (photos, videos and the manual add up: ``read`` would refuse this file)
        raise VehicleBackupError("err.vb_big")
    if not local:  # (a copy kept for safety before a restore is not worth a line)
        log.info("Backup of vehicle %s created", vid)
    return b"" if out is not None else buffer.getvalue()


def _who(salt: str, username: str) -> str:
    """Whose a line of ``people`` is, without the name in the file: the salt is new in every file."""
    return hashlib.sha256((salt + username.lower()).encode()).hexdigest()


def _people(conn: sqlite3.Connection, vid: int) -> dict | None:
    """What each person chose for this car - the notifications, *start with this car* - keyed by ``_who``; ``None`` when nobody chose anything."""
    names = {r["id"]: r["username"] for r in conn.execute("SELECT id, username FROM users")}
    notify = {
        r["user_id"]: {k: v for k, v in dict(r).items() if k not in ("user_id", "vehicle_id")}
        for r in conn.execute("SELECT * FROM user_notify_vehicle WHERE vehicle_id = ?", (vid,))
    }
    start = {r["user_id"] for r in conn.execute("SELECT user_id FROM user_prefs WHERE key = 'start_car' AND value = ?", (str(vid),))}
    cars = {r["user_id"]: r["level"] for r in conn.execute("SELECT user_id, level FROM user_cars WHERE vehicle_id = ?", (vid,))}
    areas: dict[int, dict[str, str]] = {}  # what each may see and change of this car (rights.py)
    for r in conn.execute("SELECT user_id, area, level FROM user_areas WHERE vehicle_id = ?", (vid,)):
        areas.setdefault(r["user_id"], {})[r["area"]] = r["level"]
    salt = secrets.token_hex(16)
    rows = [
        {"user": _who(salt, names[uid]), "notify": notify.get(uid), "start": uid in start, "car": cars.get(uid), "areas": areas.get(uid)}
        for uid in sorted((notify.keys() | start | cars.keys() | areas.keys()) & names.keys())
    ]
    return {"salt": salt, "rows": rows, "v": PEOPLE_V} if rows else None


def _parked_rows(entries) -> frozenset[str]:
    """The names whose free signal is the raw value of a row of one of the backup's add-ons (``rowsio.parked``)."""
    from . import addons, rowsio

    found: set[str] = set()
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not isinstance(entry.get("manifest"), dict):
            continue
        try:
            manifest = addons.read_stored(entry["manifest"])
        except addons.AddonError:
            continue
        found |= rowsio.parked({"m": manifest, "vals": entry.get("settings") or {}})
    return frozenset(found)


def _people_restore(conn: sqlite3.Connection, vid: int, held) -> None:
    """The lines of ``people`` for the users of THIS system with the same login name. A person's own start car is never overwritten (one that is gone is none)."""
    from . import notify

    if not isinstance(held, dict) or not isinstance(held.get("salt"), str):
        return
    here = {_who(held["salt"], r["username"]): r["id"] for r in conn.execute("SELECT id, username FROM users")}
    kinds = {c["name"]: c["type"] for c in conn.execute("PRAGMA table_info(user_notify_vehicle)")}
    for line in _list(held.get("rows")):
        uid = here.get(str(line.get("user"))) if isinstance(line, dict) else None
        if uid is None:
            continue
        if isinstance(line.get("notify"), dict):
            values = {
                k: v
                for k, v in line["notify"].items()
                if (kinds.get(k) == "INTEGER" and type(v) is int and abs(v) < 10**9) or (kinds.get(k) == "TEXT" and isinstance(v, str))
            }
            if "events" in values:
                values["events"] = _words(values["events"])
                if held.get("v") is None:  # written before the alarm message: the choice gets it once, on (as migration 110 did)
                    values["events"] = _with_alarm(values["events"])
            values.update(user_id=uid, vehicle_id=vid)
            conn.execute("DELETE FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (uid, vid))
            _insert(conn, "user_notify_vehicle", values)
            # the sender goes by the person's own line (notify.py): made like saving the choices does, or nothing would ever be told
            conn.execute(
                "INSERT OR IGNORE INTO user_notify(user_id, service, events) VALUES(?, '', ?)", (uid, json.dumps(notify.DEFAULT_EVENTS))
            )  # (a person new to this keeps the defaults for everything else)
        _rights_restore(conn, uid, vid, line)
        if line.get("start") is True:
            have = userprefs.get(conn, uid, "start_car")
            if not (have and conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (have,)).fetchone()):
                userprefs.put(conn, uid, "start_car", str(vid))


def _rights_restore(conn: sqlite3.Connection, uid: int, vid: int, line: dict) -> None:
    """What the person may see and change of the car. Only known words are taken over, and a right that was set on this system is never changed."""
    from . import addons, rights

    if line.get("car") in rights.LEVELS:
        conn.execute("INSERT OR IGNORE INTO user_cars (user_id, vehicle_id, level) VALUES (?, ?, ?)", (uid, vid, line["car"]))
    held = line.get("areas")
    for area, level in held.items() if isinstance(held, dict) else ():
        known = area in rights.AREAS or (str(area).startswith("pkg:") and addons.ID.match(str(area)[4:]))
        if known and level in rights.LEVELS:
            conn.execute("INSERT OR IGNORE INTO user_areas (user_id, vehicle_id, area, level) VALUES (?, ?, ?, ?)", (uid, vid, area, level))


PEOPLE_V = 2  # the lines of ``people`` since the alarm message is a choice (a line without this mark gets it once)


def _with_alarm(events: str) -> str:
    words = json.loads(_words(events))
    return json.dumps(words if "alarm" in words else [*words, "alarm"])


def _words(text: str) -> str:
    """A JSON list of words as the database keeps it; anything else (a file made by hand) is an empty list."""
    try:
        found = json.loads(text)
    except ValueError:
        found = []
    return json.dumps([w for w in found if isinstance(w, str)] if isinstance(found, list) else [])


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _history_addons(data: dict) -> list:
    """The packages the history of values of a file without the plugins belongs to. ``export`` names them (``history_addons``); a file from before that (up to
    0.9.1) does not, so its rows do: without a place for each, the cleanup of traces (``_tidy``) would delete what the older version restored."""
    parts = data.get("parts")
    if "history_addons" in data or not isinstance(parts, list) or "plugins" in parts or "history" not in parts:
        return _list(data.get("history_addons"))
    from . import addons

    tables = data.get("tables") if isinstance(data.get("tables"), dict) else {}
    named = dict.fromkeys(
        row["addon_id"]
        for table in ("signal_state", "signal_history", "plugin_usage")
        for row in _list(tables.get(table))
        if isinstance(row, dict) and isinstance(row.get("addon_id"), str)
    )
    return [{"addon_id": addon_id} for addon_id in named][: addons.MAX_PER_CAR]


def _check_sizes(data: dict) -> None:
    """A list of a car is never cut: one that is longer than a backup takes is refused - when the backup is made, and before a restore touches anything."""
    from . import addons, pagemods

    tables = data.get("tables") if isinstance(data.get("tables"), dict) else {}
    pages = Counter((str(e.get("addon_id")), str(e.get("page"))) for e in _list(data.get("modules")) if isinstance(e, dict))
    if (
        any(len(_list(rows)) > LIMITS.get(name, MAX_ROWS) for name, rows in tables.items())
        or any(n > pagemods.MAX_ROWS for n in pages.values())  # (the entries of ONE page of one package, as the app itself keeps them)
        or len(_list(data.get("addons"))) > addons.MAX_PER_CAR
        or len(_list(data.get("history_addons"))) > addons.MAX_PER_CAR
    ):
        raise VehicleBackupError("err.vb_rows")


def _clean(row: dict, columns: set[str]) -> dict:
    """Only columns this app knows, only plain values."""
    return {k: v for k, v in row.items() if k in columns and k != "id" and isinstance(v, SCALARS)}


def _insert(conn: sqlite3.Connection, table: str, values: dict) -> int:
    cols = list(values)
    return conn.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})", list(values.values())).lastrowid


def _energy_decided(values: dict) -> None:
    """A backup from before the energy was locked has no ``energy_locked``: the car counts as decided unless it only has the old default (petrol, no second energy -
    the form used to preselect it), which the person has to confirm once, like a car of before in the database (migrations_83.sql)."""
    if "energy_locked" not in values:
        values["energy_locked"] = 0 if (values.get("fuel_type") or "petrol") == "petrol" and not values.get("fuel2_type") else 1


def _ha_list(values: dict, offered: bool = False) -> None:
    """A backup from before the short list in Home Assistant has no ``ha_full``: the car showed everything there and keeps doing so (migrations_116.sql).
    ``offered``: a car a source offers (the demo cars too) was never there - it is a new one and starts with the short list."""
    values.setdefault("ha_full", 0 if offered else 1)


def _tyre_notes(values: dict) -> None:
    """A backup from before "DOT / age" and "rear axle name" were gone as fields carries them: their text goes into the notes, as migration 54 did."""
    for column, label in (("dot", "DOT"), ("rear_name", "Rear:")):  # (the rear axle ends up first)
        text = values.get(column)
        if isinstance(text, str) and text:
            notes = values.get("notes")
            values["notes"] = f"{label} {text}{'' if notes in (None, '') else chr(10) + str(notes)}".strip(" ")
            values[column] = None


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def read(raw: zipsource.Source) -> tuple[dict, zipfile.ZipFile]:
    """``raw``: the bytes of a backup file, or the file itself (an upload on disk, a kept file): the zip is read from there, not held in memory as a whole."""
    if zipsource.size_of(raw) > MAX_BYTES:
        raise VehicleBackupError("err.backup_big")
    try:
        zf = zipsource.open_zip(raw)
        names = zf.namelist()
        if "vehicle.json" not in names or not all(_safe(n) for n in names):
            raise VehicleBackupError("err.vb_invalid")
        data = json.loads(zf.read("vehicle.json"))
    except (zipfile.BadZipFile, ValueError, KeyError):
        raise VehicleBackupError("err.vb_invalid") from None
    if not isinstance(data, dict) or data.get("app") != "carassistant" or not isinstance(data.get("vehicle"), dict):
        raise VehicleBackupError("err.vb_invalid")
    if data.get("kind") != "vehicle":
        raise VehicleBackupError("err.vb_kind")  # the backup of the whole system belongs under Settings -> System
    if int(data.get("format", 1)) > FORMAT:
        raise VehicleBackupError("err.vb_newer")  # made by a newer app: update this one first
    _check_sizes(data)  # (before anything is touched: a replace removes files before it writes the lists)
    return _upgrade(data), zf


def _upgrade(data: dict) -> dict:
    """A backup of an older format in the shape of the current one. Format 1 -> 2: an add-on says where it came from as ``source``; what the old
    format did not know (activity, checksum, more tables) stays absent and is filled with its default when it is read."""
    for entry in data.get("addons") or []:
        if isinstance(entry, dict) and not entry.get("source") and isinstance(entry.get("source_url"), str) and entry["source_url"]:
            entry["source"] = {"url": entry["source_url"], "name": ""}
    return data


def secrets_state(zf: zipfile.ZipFile) -> str:
    """What a file says about secrets: ``none`` | ``passphrase`` (a block that needs one) | ``local`` (sealed by this system's key, opens only here)."""
    names = zf.namelist()
    if backupsecrets.NAME in names:
        return "passphrase"
    return "local" if backupsecrets.LOCAL_NAME in names else "none"


def open_secrets(zf: zipfile.ZipFile, passphrase: str = "") -> dict | None:
    """The secrets of a file, or None (none in it, no passphrase given, or a local block of another system). A wrong passphrase is an error."""
    names = zf.namelist()
    if backupsecrets.LOCAL_NAME in names:
        payload = backupsecrets.unseal_local(zf.read(backupsecrets.LOCAL_NAME))
        if payload is not None:
            return payload
    if backupsecrets.NAME in names and passphrase:
        try:
            return backupsecrets.unseal(zf.read(backupsecrets.NAME), backupsecrets.clean(passphrase))
        except backupsecrets.WrongPassphrase:
            raise VehicleBackupError("err.bk_passphrase") from None
    return None


def load(raw: zipsource.Source, passphrase: str = "") -> tuple[dict, dict | None]:
    """The data and the secrets (None when there are none or no passphrase) of a backup file, as ``restore`` sees them."""
    data, zf = read(raw)
    with zf:
        return data, open_secrets(zf, passphrase)


def find_existing(conn: sqlite3.Connection, data: dict) -> sqlite3.Row | None:
    """The car on this system that the backup belongs to: the same identity, or else the same name."""
    uid = data["vehicle"].get("uid")
    if isinstance(uid, str) and uid:
        found = conn.execute("SELECT * FROM vehicles WHERE uid = ?", (uid,)).fetchone()
        if found:
            return found
    name = str(data["vehicle"].get("name") or "").strip().lower()
    return conn.execute("SELECT * FROM vehicles WHERE lower(name) = ?", (name,)).fetchone() if name else None


def summary(data: dict) -> dict:
    """What a backup holds, for the question 'replace or copy?'."""
    tables = data.get("tables") if isinstance(data.get("tables"), dict) else {}
    return {
        "name": str(data["vehicle"].get("name") or ""),
        "created": str(data.get("created") or "")[:10],
        "version": str(data.get("version") or ""),
        "counts": {k: len(v) for k, v in tables.items() if isinstance(v, list) and v and k not in ("trip_points", "live")},
    }


def restore(conn: sqlite3.Connection, raw: zipsource.Source, passphrase: str = "", offered: bool = False) -> int:
    """Create a NEW vehicle (as a copy: a taken name gets a number, so does its address) and return its id. With the right ``passphrase`` the secrets of
    the file come back as well (tokens, passwords, keys, codes); without it they are left out."""
    data, zf = read(raw)
    with zf:
        secrets_found = open_secrets(zf, passphrase)
        vcols = _columns(conn, "vehicles")
        values = _clean(data["vehicle"], vcols)
        for forbidden in ("slug", "media_id", "photo_id", "uid"):
            values.pop(forbidden, None)
        _energy_decided(values)
        _ha_list(values, offered)
        name = str(values.get("name") or "").strip()[:80]
        if not name:
            raise VehicleBackupError("err.vb_invalid")
        taken = {r["name"].lower() for r in conn.execute("SELECT name FROM vehicles")}
        base, n = name, 2
        while name.lower() in taken:
            name, n = f"{base} {n}", n + 1
        values["name"] = name
        values["uid"] = secrets.token_hex(8)  # a copy is a new car
        values.setdefault("created_at", datetime.now(UTC).isoformat(timespec="seconds"))
        fresh = tripnames.untouched(conn)
        new_id = _insert(conn, "vehicles", values)
        conn.execute("UPDATE vehicles SET slug = ? WHERE id = ?", (slugs.unique(conn, name, new_id), new_id))
        _fill(conn, zf, data, new_id, secrets_found, fresh=fresh)
        _tidy(conn)
    log.info("Vehicle %s created from a backup", new_id)
    return new_id


def _tidy(conn: sqlite3.Connection) -> None:
    """A backup of an older version brings what that version left behind (traces of removed plugins and signals) and numbers in histories: both go at once."""
    from . import cleanup

    cleanup.orphans(conn)
    cleanup.scrub_vins(conn)


def copies_of(name: str | int) -> list:
    """The safety copies of one car (``name``: its slug, or its number), oldest first: made before a backup replaced it."""
    return sorted((config.data_dir() / "backups").glob(f"vehicle-{name}-before-restore-*.zip"))


def forget_settings(conn: sqlite3.Connection, vid: int) -> None:
    """Every setting of ONE car (``SETTINGS`` and ``SETTINGS_SKIPPED``; a key may carry more after the number, like ``debug.<car>.<install>``). A car that
    is deleted takes them along: the next car may be given the same number and must not inherit its switches, its order and its dashboard."""
    for prefix in (*SETTINGS, *SETTINGS_SKIPPED):
        conn.execute("DELETE FROM settings WHERE key = ? OR key LIKE ?", (f"{prefix}.{vid}", f"{prefix}.{vid}.%"))


def _wipe(conn: sqlite3.Connection, vid: int, files: bool = True, held=PARTS) -> None:
    """Everything of one car except the vehicle row itself (its id and address stay). ``files=False`` keeps the files of the page Files: a backup that came
    without them must not take what is there. The same goes for the parts: what is not in ``held`` (``PARTS``) stays as it is."""
    from . import manual, media

    if "trips" in held:
        for table in ("trip_points", "trip_packed"):
            conn.execute(f"DELETE FROM {table} WHERE trip_id IN (SELECT id FROM trips WHERE vehicle_id = ?)", (vid,))
    stays = {t for part, names in PART_TABLES.items() if part not in held for t in names}
    for table in LISTS:
        if table not in stays:
            conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ?", (vid,))
    if "plugins" in held:
        conn.execute("DELETE FROM api_tokens WHERE vehicle_id = ?", (vid,))
        conn.execute("DELETE FROM addon_deliveries WHERE addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?)", (vid,))
        conn.execute("DELETE FROM ha_bindings WHERE addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?)", (vid,))
        conn.execute("DELETE FROM field_claims WHERE vehicle_id = ?", (vid,))
        conn.execute("DELETE FROM vehicle_addons WHERE vehicle_id = ?", (vid,))
        from . import oauth

        oauth.prune(conn)  # (the links went with the installs; the tokens nobody uses any more go now)
        conn.execute("DELETE FROM module_rows WHERE vehicle_id = ?", (vid,))
        conn.execute("DELETE FROM settings WHERE key LIKE ?", (f"batchseq.{vid}.%",))  # counted per token number: new tokens start anew
    if "settings" in held:
        forget_settings(conn, vid)
    if files:
        conn.execute("DELETE FROM file_items WHERE vehicle_id = ?", (vid,))
        conn.execute("DELETE FROM file_folders WHERE vehicle_id = ?", (vid,))
        shutil.rmtree(config.files_dir() / str(vid), ignore_errors=True)
    else:  # (the old place of a paper goes; the explorer stays)
        for old in (config.files_dir() / str(vid)).glob("*"):
            if old.name != "explorer":
                shutil.rmtree(old, ignore_errors=True) if old.is_dir() else old.unlink(missing_ok=True)
    shutil.rmtree(media.folder(vid), ignore_errors=True)
    if "manual" in held:
        shutil.rmtree(manual.folder(vid), ignore_errors=True)
    appicon.reset(vid)


def _refuels(conn: sqlite3.Connection, vid: int) -> dict[int, tuple]:
    """Every refuel of the car by its number, as what tells it from the others."""
    return {
        r["id"]: (r["date"], r["odometer_km"], r["amount"])
        for r in conn.execute("SELECT id, date, odometer_km, amount FROM fuel WHERE vehicle_id = ?", (vid,))
    }


def replace(conn: sqlite3.Connection, raw: zipsource.Source, vid: int, passphrase: str = "") -> int:
    """Put the backup's data into an EXISTING car. A copy of its current state is saved first (data/backups, the last three are kept)."""
    data, zf = read(raw)
    with zf:
        secrets_found = open_secrets(zf, passphrase)
        row = conn.execute("SELECT id, slug FROM vehicles WHERE id = ?", (vid,)).fetchone()
        if row is None:
            raise VehicleBackupError("err.vb_missing")
        safety = config.data_dir() / "backups"
        safety.mkdir(exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
        wipes_files = bool(data.get("with_files"))  # only a backup that carries files takes the ones that are there
        kept = safety / f"vehicle-{row['slug'] or vid}-before-restore-{stamp}.zip"
        try:
            with kept.open("wb") as fh:  # (on the disk, piece by piece: the files of a car may be many)
                try:
                    export(conn, vid, with_codes=True, local=True, out=fh)
                except VehicleBackupError as error:
                    if error.args[0] != "err.vb_files_big" or wipes_files:
                        raise  # (the files would be gone with no copy: the person makes a zip of them first)
                    fh.seek(0)
                    fh.truncate()
                    export(conn, vid, with_codes=True, local=True, files=False, out=fh)
        except BaseException:
            kept.unlink(missing_ok=True)
            raise
        for old in copies_of(row["slug"] or vid)[:-3]:
            old.unlink()
        values = _clean(data["vehicle"], _columns(conn, "vehicles"))
        for forbidden in ("slug", "media_id", "photo_id", "uid", "created_at"):
            values.pop(forbidden, None)
        _energy_decided(values)
        _ha_list(values)
        if values.get("name"):
            conn.execute("UPDATE vehicles SET " + ", ".join(f"{k} = ?" for k in values) + " WHERE id = ?", [*values.values(), vid])
        # what the file left out stays (a file without ``parts`` is older and holds everything; an empty list holds no part)
        held = data["parts"] if isinstance(data.get("parts"), list) else PARTS
        own = {  # the packages the car has now: the same ones are used again at once
            (r["addon_id"], r["kind"]): r
            for r in conn.execute(
                "SELECT addon_id, kind, manifest, source_id, pkg_sha FROM vehicle_addons WHERE vehicle_id = ? AND status != 'missing'",
                (vid,),
            )
        }
        refuels, catalog = {}, None
        if "plugins" not in held:  # what the plugins keep names refuels and a token: noted, to name them again after the lists are replaced
            refuels = _refuels(conn, vid)
            catalog = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (vid,)).fetchone()
        lines, days = db.get_setting(conn, f"loglines.{vid}", ""), db.get_setting(conn, f"logdays.{vid}", "")
        fresh = tripnames.untouched(conn)  # (before the car's own trips are taken away)
        _wipe(conn, vid, files=wipes_files, held=held)
        if not data.get("log_limits"):  # a file from before these settings cannot put them back: the car keeps its own (and its log lines)
            db.set_setting(conn, f"loglines.{vid}", lines or None)
            db.set_setting(conn, f"logdays.{vid}", days or None)
        _fill(conn, zf, data, vid, secrets_found, own, fresh)
        if "plugins" not in held:
            from . import pagemods

            now = {what: number for number, what in _refuels(conn, vid).items()}
            pagemods.move_refuels(conn, vid, {old: now[what] for old, what in refuels.items() if what in now})
            if catalog:
                conn.execute("UPDATE fault_catalog_info SET token_id = ? WHERE vehicle_id = ?", (catalog["token_id"], vid))
        _tidy(conn)
    log.info("Vehicle %s restored from a backup", vid)
    return vid


def _fill_explorer(conn: sqlite3.Connection, zf: zipfile.ZipFile, tables: dict, new_id: int) -> dict:
    """The folders and files of the page Files of a backup (format 3) into car ``new_id``: folders parents first, then every file whose bytes came along, under
    clean names that are free in their folder. Returns the new number of each file (by its old one)."""
    from . import filestore

    names = set(zf.namelist())
    folders = [r for r in tables.get("file_folders") or [] if isinstance(r, dict) and isinstance(r.get("id"), int)]
    made: dict[int, int] = {}
    pending = folders
    for _ in range(filestore.MAX_DEPTH + 2):  # (a folder can have a lower number than the one it lies in: wait for the parent)
        later = []
        for row in pending:
            parent = row.get("parent_id")
            if parent is not None and parent not in made:
                later.append(row)
                continue
            where = made.get(parent)
            name = filestore.unique_name(conn, new_id, where, filestore.clean_name(row.get("name"), "folder"), folder=True)
            made[row["id"]] = conn.execute(
                "INSERT INTO file_folders(vehicle_id, parent_id, name, created_at) VALUES(?,?,?,?)",
                (new_id, where, name, str(row.get("created_at") or datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"))),
            ).lastrowid
        if not later or len(later) == len(pending):
            break
        pending = later
    items: dict[int, int] = {}
    for row in tables.get("file_items") or []:
        if not isinstance(row, dict) or not isinstance(row.get("id"), int) or f"files/explorer/{row['id']}" not in names:
            continue  # (an entry whose bytes did not come along is not restored)
        where = made.get(row.get("folder_id"))
        name = filestore.unique_name(conn, new_id, where, filestore.clean_name(row.get("name")))
        new_item = conn.execute(
            "INSERT INTO file_items(vehicle_id, folder_id, name, size, sha256, created_at) VALUES(?,?,?,?,?,?)",
            (
                new_id,
                where,
                name,
                int(row.get("size") or 0),
                row.get("sha256") if isinstance(row.get("sha256"), str) else None,
                str(row.get("created_at") or datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")),
            ),
        ).lastrowid
        target = filestore.path_of(new_id, new_item)
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(f"files/explorer/{row['id']}") as source, open(target, "wb") as out:
            shutil.copyfileobj(source, out, filestore.CHUNK)
        items[row["id"]] = new_item
    return items


def _own_file(conn: sqlite3.Connection, vid: int, paper: dict) -> int | None:
    """The file of a paper when the car still has it (a replace with a backup without files keeps them): the same number AND the same content."""
    if not isinstance(paper.get("file_id"), int):
        return None
    item = conn.execute("SELECT sha256, size FROM file_items WHERE id = ? AND vehicle_id = ?", (paper["file_id"], vid)).fetchone()
    if item is None:
        return None
    same = item["sha256"] == paper["sha256"] if paper.get("sha256") else item["size"] == paper.get("size")
    return paper["file_id"] if same else None


def _names_restore(conn: sqlite3.Connection, new_id: int, saved, fresh: bool = False) -> None:
    """The lists of categories and drivers: those of the file are added to what this system has, and the drivers on the drives it brought. The categories
    on the drives are added only for a file without a list of them (made by hand): a saved list is the choice as it was, without what was taken off it.
    The new names and deletions of the three built-in categories are taken over only by a ``fresh`` installation (tripnames.untouched, asked before anything
    was written). A kind of list this version does not know is left out."""
    saved = saved if isinstance(saved, dict) else {}
    if fresh:
        tripnames.merge_builtins(conn, saved.get("builtin"))
    for kind in tripnames.KINDS:
        listed = saved.get(kind)
        names = [n for n in listed if isinstance(n, str)] if isinstance(listed, list) else []
        if kind == "driver" or not isinstance(listed, list):
            names += tripnames.used(conn, kind, new_id)
        tripnames.merge(conn, kind, names)
    tripnames.keep_one(conn)


def _fill(
    conn: sqlite3.Connection,
    zf: zipfile.ZipFile,
    data: dict,
    new_id: int,
    secret: dict | None = None,
    own: dict | None = None,
    fresh: bool = False,
) -> None:
    """The lists, files, settings, tokens, integrations and plugins of a backup into car ``new_id``. ``secret`` is what its secrets block held; ``own``
    the packages the car had before a replace (addons.restore_all); ``fresh``: see _names_restore."""
    secret = secret or {}
    from . import addons, manual, media

    tables = data.get("tables") if isinstance(data.get("tables"), dict) else {}
    ids: dict[str, dict] = {
        "trips": {},
        "documents": {},
        "vehicle_media": {},
        "fuel": {},
        "service": {},
        "mods": {},
        "parts": {},
        "fixed_costs": {},
        "appointments": {},
    }
    # a repeating appointment (its old number) -> the old number of the FIRST one of its series; set again below, with the new numbers
    series: dict[int, int] = {}
    explorer = _fill_explorer(conn, zf, tables, new_id)  # (before the papers: a paper points to its file)
    for table in LISTS:
        columns = _columns(conn, table)
        rows = tables.get(table) or []
        if table == "fuel":  # the reminders count the refuels by number: the new numbers keep the order of the old ones
            rows = sorted((r for r in rows if isinstance(r, dict)), key=lambda r: r["id"] if isinstance(r.get("id"), int) else 0)
        for row in rows:
            if not isinstance(row, dict):
                continue
            clean = _clean(row, columns)
            clean["vehicle_id"] = new_id
            if table == "tires":
                _tyre_notes(clean)
            if table == "charge_sessions":  # the refuel it was made into has a new number now (fuel comes first in LISTS)
                if row.get("fuel_id") is not None and row["fuel_id"] not in ids["fuel"]:
                    continue  # the charge of an entry that was deleted (an older version left it behind): not one entered by hand
                clean["fuel_id"] = ids["fuel"].get(row.get("fuel_id"))
            # the drive a position was made into has a new number now (trips come first in LISTS). None = not made into a drive yet, 0 = a car that stood around and
            # -1 = what a parked car still said (trips.PARKED_REPORT) stay as they are. A drive that the backup does not hold - an older version left the positions of a deleted drive behind - gets 0: those positions must never be made
            # into a drive again, and must never belong to another one.
            if table == "vehicle_track" and row.get("trip_id") is not None:
                old_trip = row["trip_id"]
                clean["trip_id"] = -1 if old_trip == -1 else ids["trips"].get(old_trip, 0) if isinstance(old_trip, int) else 0
            if table == "documents":  # the entry an invoice was booked as has a new number now (the cost lists come first in LISTS)
                booked = ids.get(row.get("booked_table") or "", {}).get(row.get("booked_id"))
                clean["booked_table"], clean["booked_id"] = (row["booked_table"], booked) if booked else (None, None)
                # its file in the explorer has a new number now; a backup without files left the car's own ones where they are
                clean["file_id"] = explorer.get(row.get("file_id")) if data.get("with_files") else _own_file(conn, new_id, row)
            if table == "appointments":  # the fixed cost it was made for has a new number now (the cost lists come first in LISTS)
                clean["fixed_id"] = ids["fixed_costs"].get(row.get("fixed_id"))
            if table == "appointments":  # the first one of its series has a new number now: set below, when all of them are in
                if isinstance(row.get("id"), int) and isinstance(row.get("series_id"), int):
                    series[row["id"]] = row["series_id"]
                clean["series_id"] = None
            if table == "battery12_days":  # one row per day; a row without a day says nothing
                if clean.get("day"):
                    conn.execute("INSERT OR REPLACE INTO battery12_days (vehicle_id, day, volts, pct) VALUES (?,?,?,?)",
                                 (new_id, clean["day"], clean.get("volts"), clean.get("pct")))  # fmt: skip
                continue
            if table == "live":
                conn.execute("INSERT OR REPLACE INTO live (vehicle_id, key, value, updated) VALUES (?,?,?,?)",
                             (new_id, clean.get("key"), clean.get("value"), clean.get("updated") or ""))  # fmt: skip
                continue
            new_row = _insert(conn, table, clean)
            if table in ids and isinstance(row.get("id"), int):
                ids[table][row["id"]] = new_row
    # (a series whose first appointment is not in the backup - deleted - starts again with the next one that is saved)
    for old_row, old_series in series.items():
        if old_row in ids["appointments"] and old_series in ids["appointments"]:
            conn.execute(
                "UPDATE appointments SET series_id = ? WHERE id = ?", (ids["appointments"][old_series], ids["appointments"][old_row])
            )
    _names_restore(conn, new_id, data.get("trip_names"), fresh)
    point_cols = _columns(conn, "trip_points")
    for row in tables.get("trip_points") or []:
        if isinstance(row, dict) and row.get("trip_id") in ids["trips"]:
            clean = _clean(row, point_cols)
            clean["trip_id"] = ids["trips"][row["trip_id"]]
            _insert(conn, "trip_points", clean)

    from . import connectors, refuel_detect

    # an old backup brings old free signals back: the ones that ARE an official channel move there (the raw values of the backup's rows stay)
    connectors.migrate_signals(conn, new_id, parked=_parked_rows(data.get("addons")))
    refuel_detect.migrate_marks(conn, new_id)  # a backup from before the columns carries the mark of a noticed refuel in its notes

    # files: a paper of an older backup goes into the folder Documents of the explorer, media are stored by their (unchanged) file name
    from . import docfiles, filestore

    names = set(zf.namelist())
    for old_id, new_doc in ids["documents"].items():
        doc = next((d for d in tables.get("documents", []) if d.get("id") == old_id), None)
        ext = Path(str(doc.get("filename") or "")).suffix.lower() if doc else ""
        src = f"files/documents/{old_id}{ext}"
        if doc and src in names and not explorer.get(doc.get("file_id")):
            row = conn.execute("SELECT * FROM documents WHERE id = ?", (new_doc,)).fetchone()
            try:
                with zf.open(src) as source:
                    docfiles.attach(conn, new_id, new_doc, docfiles.migrated_name(row), source)
            except filestore.FileError:  # no room on the disk: the paper comes without its file
                log.warning("A paper of the backup could not be stored: no room")
    for item in tables.get("vehicle_media", []):
        src = f"files/media/{Path(str(item.get('file') or '')).name}"
        if src in zf.namelist():
            (media.folder(new_id) / Path(src).name).write_bytes(zf.read(src))
            still = f"{src}.poster.jpg"
            if still in zf.namelist():
                (media.folder(new_id) / Path(still).name).write_bytes(zf.read(still))
    pages = {Path(n).name for n in zf.namelist() if n.startswith("files/manual/")}
    if tables.get("manuals") and pages:  # the images of the manual; only plain page numbers with a known picture ending
        target = manual.folder(new_id)
        target.mkdir(parents=True, exist_ok=True)
        for name in pages:
            stem, _, ext = name.partition(".")
            if stem.isdigit() and ext in manual.IMAGE_EXT:
                (target / name).write_bytes(zf.read(f"files/manual/{name}"))
    if "files/icon.png" in zf.namelist():
        appicon.custom_path(new_id).write_bytes(zf.read("files/icon.png"))
        appicon.clear_cache()
    # the choices of the car (Dashboard picture, list photo) follow the new media ids
    old = data["vehicle"]
    conn.execute(
        "UPDATE vehicles SET media_id = ?, photo_id = ? WHERE id = ?",
        (ids["vehicle_media"].get(old.get("media_id")), ids["vehicle_media"].get(old.get("photo_id")), new_id),
    )
    if "pass_picture" in old:  # the passport's picture: a word, or a photo that has a new id now
        choice = str(old["pass_picture"] or "")
        if choice.isdigit():
            choice = str(next((new for was, new in ids["vehicle_media"].items() if str(was) == choice), ""))
        media.set_passport_picture(conn, new_id, choice)
    else:  # an older file over a car: the car keeps its word - but not a photo number, the photos are new ones now
        conn.execute("UPDATE vehicles SET pass_picture = NULL WHERE id = ? AND pass_picture NOT IN ('auto', 'drawn')", (new_id,))

    for name, value in (data.get("settings") or {}).items():
        prefix = next((p for p in SETTINGS if name == p or name.startswith(p + ".")), None)  # (a key may carry more after the number)
        if prefix and isinstance(value, str):
            conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?, ?)", (f"{prefix}.{new_id}{name[len(prefix) :]}", value))
    tripnames.list_usual(conn, new_id)
    _people_restore(conn, new_id, data.get("people"))

    # connection tokens: the same hash again, so the plugin keeps working with the token it has - unless this system already knows it
    token_ids: dict[int, int | None] = {}
    for tok in data.get("tokens") or []:
        if not isinstance(tok, dict) or not isinstance(tok.get("token_hash"), str):
            continue
        if conn.execute("SELECT 1 FROM api_tokens WHERE token_hash = ?", (tok["token_hash"],)).fetchone():
            token_ids[tok.get("id")] = None
            continue
        used = tok.get("last_used")
        new_token = conn.execute(
            "INSERT INTO api_tokens(name, token_hash, vehicle_id, created_at, last_used) VALUES(?,?,?,?,?)",
            (
                str(tok.get("name") or "")[:40],
                tok["token_hash"],
                new_id,
                str(tok.get("created_at") or ""),
                used if isinstance(used, str) else None,
            ),
        ).lastrowid
        token_ids[tok.get("id")] = new_token
        kept = (secret.get("tokens") or {}).get(str(tok.get("id"))) or tok.get("token")  # (format 1 carried the kept token readable)
        if isinstance(kept, str) and kept:
            from . import connectors

            connectors.remember(conn, new_token, kept)  # only kept when it really is the token of that fingerprint
    catalog = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (new_id,)).fetchone()
    if catalog:  # the list of fault texts goes with the plugin that delivered it (faultcatalog.forget): its token has a new number now
        conn.execute("UPDATE fault_catalog_info SET token_id = ? WHERE vehicle_id = ?", (token_ids.get(catalog["token_id"]), new_id))
    addon_ids = addons.restore_all(conn, new_id, data.get("addons") or [], token_ids, secret.get("addons"), own)
    # a file without the plugins that holds the history of values: a place (no settings, no token) for each package it belongs to (export)
    addons.restore_all(conn, new_id, [{**e, "bare": True} for e in _history_addons(data) if isinstance(e, dict)], {})
    from . import oauth

    for package_id, logins in (
        secret.get("connections") or {}
    ).items():  # the logins with an account of the car come back with their tokens
        oauth.restore(conn, new_id, str(package_id), logins)
    delivered = _columns(conn, "addon_deliveries")
    for row in tables.get("addon_deliveries") or []:  # which files of a package were handed out, and when
        if isinstance(row, dict) and row.get("addon_pk") in addon_ids:
            clean = _clean(row, delivered)
            clean["addon_pk"] = addon_ids[row["addon_pk"]]
            conn.execute(
                "INSERT OR REPLACE INTO addon_deliveries(addon_pk, name, version, delivered_at, settings_hash) VALUES(?,?,?,?,?)",
                (
                    clean["addon_pk"],
                    clean.get("name") or "",
                    clean.get("version") or "",
                    clean.get("delivered_at") or "",
                    clean.get("settings_hash") or "",
                ),
            )
    from . import claims, habridge

    restored: dict[int, dict[str, dict]] = {}
    # the entities of Home Assistant a plugin reads: each one is checked again, the file may be from anywhere
    for row in tables.get("ha_bindings") or []:
        if isinstance(row, dict) and row.get("addon_pk") in addon_ids:
            binding = habridge.clean_stored(row.get("slot"), row.get("entity"), row.get("options"))
            if binding is not None:
                restored.setdefault(addon_ids[row["addon_pk"]], {})[row["slot"]] = binding
    for pk, bound in restored.items():
        for slot, binding in bound.items():
            conn.execute(
                "INSERT OR REPLACE INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?,?,?,?)",
                (pk, slot, binding["entity"], json.dumps(binding["options"], sort_keys=True)),
            )
        claims.register(
            conn, new_id, pk, habridge.fields_bound(bound)
        )  # what it reads is taken for it again (it starts off, like every restored plugin)
    from . import pagemods

    entries = secret["modules"] if isinstance(secret.get("modules"), list) else data.get("modules")
    pagemods.restore(conn, new_id, entries, ids["fuel"])
    from . import ha_legacy

    ha_legacy.migrate(conn, new_id)  # the four entities of an older file, at once and not only at the next start (what the file bound wins)
