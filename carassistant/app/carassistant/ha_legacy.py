"""The four Home Assistant entities of a car (odometer, fuel level, range, position) that the old card of the Car tab held now live in the Home Assistant
plugin (docs/home-assistant.md). Once, when the database is updated or a car of an older backup is restored:

* a car whose Home Assistant plugin is installed gets the entities as bindings of that plugin (an interface the plugin already has a binding for keeps it);
* any other car keeps the old entities as a note (``legacy_ha.<vehicle id>``) that the Car tab shows until the person has read it - they enter them in the plugin;
* the four columns are emptied either way (the columns stay in the table: migrations only ever get appended)."""

from __future__ import annotations

import json
import sqlite3

from . import claims, db, habridge

COLUMNS = {  # the old column -> the interface (slot) of the plugin that takes its place
    "bind_odometer": "odometer_km",
    "bind_fuel_level": "fuel_level_pct",
    "bind_range": "range_km",
    "bind_tracker": "position",
}
KEY = "legacy_ha.{}"


def _plugin(conn: sqlite3.Connection, vehicle_id: int) -> int | None:
    """The install of the Home Assistant plugin (a package with a ``bridge``) of a car, or None."""
    for row in conn.execute("SELECT id, manifest FROM vehicle_addons WHERE vehicle_id = ? ORDER BY id", (vehicle_id,)):
        try:
            if json.loads(row["manifest"] or "{}").get("bridge"):
                return row["id"]
        except ValueError:
            continue
    return None


def migrate(conn: sqlite3.Connection, only: int | None = None) -> None:
    """Every car, or ``only`` that one (a car that was just restored from a backup)."""
    for vehicle in conn.execute("SELECT * FROM vehicles WHERE id = COALESCE(?, id)", (only,)).fetchall():
        old = {slot: (vehicle[col] or "").strip() for col, slot in COLUMNS.items() if vehicle[col]}
        if not old:
            continue
        vid, pk = vehicle["id"], _plugin(conn, vehicle["id"])
        left = {}
        for slot, entity in old.items():
            clean = habridge.clean_stored(slot, entity, {}) if pk else None
            if pk and clean is not None:
                conn.execute(
                    "INSERT OR IGNORE INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?,?,?,?)",  # a binding that is there stays
                    (pk, slot, clean["entity"], json.dumps(clean["options"], sort_keys=True)),
                )
            elif not pk:
                left[slot] = entity
        if pk:
            claims.register(conn, vid, pk, habridge.fields_bound(habridge.bindings(conn, pk)))
        if left:
            db.set_setting(conn, KEY.format(vid), json.dumps(left, sort_keys=True))
        conn.execute(
            "UPDATE vehicles SET bind_odometer = NULL, bind_fuel_level = NULL, bind_range = NULL, bind_tracker = NULL WHERE id = ?", (vid,)
        )


def pending(conn: sqlite3.Connection, vehicle_id: int) -> list[tuple[str, str]]:
    """``[(text key of the interface, entity)]`` of the note a car still has to be shown, in the order of the old card."""
    try:
        left = json.loads(db.get_setting(conn, KEY.format(vehicle_id), "{}") or "{}")
    except ValueError:
        return []
    return [(f"f.{col}", left[slot]) for col, slot in COLUMNS.items() if left.get(slot)]


def acknowledge(conn: sqlite3.Connection, vehicle_id: int) -> None:
    db.set_setting(conn, KEY.format(vehicle_id), None)
