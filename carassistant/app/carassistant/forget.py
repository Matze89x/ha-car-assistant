"""What goes with a channel a plugin gives up (a row deleted or switched off, another channel picked, the plugin removed): its data points, its lines on the
connection map with their history, its raw data and - when no other plugin ever sent it and nobody wrote it since - the last value the car shows. Nothing with
a history of its own goes (odometer, trips, fuel entries, charging sessions), and the place of the car and its number stay."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta

from . import claims, connectors, linkmap, rawdata, tripnames

KEPT_VALUES = ("odometer_km", "position", "vin")  # the reading that only rises, where the car stands, what the car is
# a value this much newer than what the plugin said last was written by someone else (the connection map notes a repeated value only every 30 s)
OTHERS_AFTER = timedelta(seconds=60)


def sent_by(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> set[str]:
    """The official fields this plugin ever delivered (as the connection map noted them)."""
    rows = conn.execute(
        "SELECT DISTINCT name FROM signal_state WHERE vehicle_id = ? AND addon_id = ? AND direction = 'set'", (vehicle_id, addon_id)
    )
    return {r["name"] for r in rows} & (connectors.KNOWN - {"measured_at"})


def _written_since(updated: str | None, said: str | None) -> bool:
    """The car's value is clearly newer than what the plugin said last: another sender wrote it (a script with a token made by hand is noted nowhere)."""
    updated, said = connectors.moment(updated), connectors.moment(said)  # (one form, whatever wrote it; None when it cannot be read)
    return bool(updated and said) and datetime.fromisoformat(updated) - datetime.fromisoformat(said) > OTHERS_AFTER


def only_sender(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, name: str) -> bool:
    """This plugin sent the free signal ``name`` and nobody else sent that name, as a signal or as a channel. A chart series names no sender: only then is
    the series of an official name known to be this plugin's."""
    rows = conn.execute(
        "SELECT addon_id, name, last_ts FROM signal_state WHERE vehicle_id = ? AND direction = 'set' AND name IN (?, ?)",
        (vehicle_id, name, f"signals.{name}"),
    ).fetchall()
    said = next((r["last_ts"] for r in rows if r["name"] == f"signals.{name}"), None)
    if said is None or any(r["addon_id"] != addon_id for r in rows):
        return False
    stored = conn.execute("SELECT updated FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle_id, name)).fetchone()
    return not (stored and _written_since(stored["updated"], said))  # (a script with a token of its own is noted nowhere)


def channels(
    conn: sqlite3.Connection, vehicle_id: int, addon_id: str, addon_pk: int, fields: set[str], held: set[str] = frozenset()
) -> None:
    """``fields`` (``oil_temp_c``, ``doors``, ``doors.fl``) were given up by one install; ``held``: what it still holds."""
    bases = {connectors.channel_parts(f)[0] for f in fields} - {
        connectors.channel_parts(f)[0] for f in held
    }  # (a group stays while one door of it is held)
    for field in sorted(bases):
        others = conn.execute(
            "SELECT 1 FROM signal_state WHERE vehicle_id = ? AND addon_id <> ? AND direction = 'set' AND name = ? LIMIT 1",
            (vehicle_id, addon_id, field),
        ).fetchone()
        mine = conn.execute(
            "SELECT 1 FROM signal_state WHERE vehicle_id = ? AND addon_id = ? AND direction = 'set' AND name = ? LIMIT 1",
            (vehicle_id, addon_id, field),
        ).fetchone()
        if mine and not others and field not in KEPT_VALUES:
            key = connectors.NUMBERS[field][0] if field in connectors.NUMBERS else field
            live = conn.execute("SELECT updated FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
            said = conn.execute(  # (the newest point of a track sets the speed too, and is noted as "track")
                "SELECT MAX(last_ts) FROM signal_state WHERE vehicle_id = ? AND addon_id = ? AND direction = 'set' AND name IN (?, ?)",
                (vehicle_id, addon_id, field, "track" if field == "speed_kmh" else field),
            ).fetchone()[0]
            if live and not _written_since(live["updated"], said):
                conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key))
                if key == "driver":  # (and what was said before it: tripnames)
                    conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, tripnames.LOG_KEY))
    if not bases:
        return
    linkmap.forget_names(conn, vehicle_id, addon_id, sorted(bases))
    conn.executemany(
        "DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = 'data' AND name = ?",
        [(vehicle_id, addon_id, field) for field in bases],
    )
    kept = rawdata.read(conn, addon_pk)
    if any(field in kept for field in bases):
        left = {k: v for k, v in kept.items() if k not in bases}
        conn.execute("UPDATE plugin_raw SET data = ? WHERE addon_pk = ?", (json.dumps(left, ensure_ascii=False), addon_pk))


def switched_off(conn: sqlite3.Connection, addon: dict) -> None:
    """A plugin is switched off. Its values stay - except that it no longer says who drives: the drives from now on must not be given the last name. The
    driver another plugin sends as well (and this one has not taken for itself) stays."""
    vehicle_id, addon_id = addon["vehicle_id"], addon["addon_id"]
    if "driver" not in claims.held_by(conn, vehicle_id, addon["id"]):
        senders = {
            r["addon_id"]
            for r in conn.execute(
                "SELECT addon_id FROM signal_state WHERE vehicle_id = ? AND direction = 'set' AND name = 'driver'", (vehicle_id,)
            )
        }
        if senders != {addon_id}:
            return
    tripnames.end_driver(conn, vehicle_id)


PARTS = ("log", "points", "raw", "values", "settings")  # the five boxes of the delete window of the log page


def own_values(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> tuple[list[str], list[str]]:
    """The car's values that came from this plugin ALONE and nobody wrote since: (keys of ``live``, free signals and own channels). The same rules as
    ``channels``, asked in a few queries (the delete window counts them on every look at the log page). Odometer, position and number always stay."""
    mine: dict[str, str] = {}
    others: set[str] = set()
    for r in conn.execute("SELECT addon_id, name, last_ts FROM signal_state WHERE vehicle_id = ? AND direction = 'set'", (vehicle_id,)):
        if r["addon_id"] == addon_id:
            mine[r["name"]] = r["last_ts"]
        else:
            others.add(r["name"])
    live = {r["key"]: r["updated"] for r in conn.execute("SELECT key, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))}
    keys = []
    for field in sorted({connectors.channel_parts(n)[0] for n in set(mine) & (connectors.KNOWN - {"measured_at"})}):
        if field in KEPT_VALUES or field not in mine or field in others:
            continue
        key = connectors.NUMBERS[field][0] if field in connectors.NUMBERS else field
        said = max(filter(None, (mine.get(field), mine.get("track") if field == "speed_kmh" else None)), default=None)
        if key in live and not _written_since(live[key], said):
            keys.append(key)
    stored = {
        r["name"]: r["updated"] for r in conn.execute("SELECT name, updated FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))
    }
    free = {n[len("signals.") :]: ts for n, ts in mine.items() if n.startswith("signals.")}
    free = {n: ts for n, ts in free.items() if n not in others and f"signals.{n}" not in others and not _written_since(stored.get(n), ts)}
    with_chart = {
        r[0]
        for r in conn.execute(
            "SELECT value FROM json_each(?) WHERE EXISTS (SELECT 1 FROM series_samples s WHERE s.vehicle_id = ? AND s.series = value)",
            (json.dumps(sorted(free)), vehicle_id),
        )
    }
    names = {n for n in free if n in stored or n in with_chart}
    prefix = connectors.signal_prefix(addon_id)
    if prefix:  # everything named after the plugin goes with "values", also a chart series it never sent as a signal (forget_own_signals)
        names |= {n for n in stored if n.startswith(prefix)}
        names |= {
            r[0]
            for r in conn.execute(  # (a range of the primary key; "/" is the character after ".")
                "SELECT DISTINCT series FROM series_samples WHERE vehicle_id = ? AND series >= ? AND series < ?",
                (vehicle_id, prefix, prefix[:-1] + "/"),
            )
        }
    return keys, sorted(names)


def drop_values(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> None:
    keys, names = own_values(conn, vehicle_id, addon_id)
    conn.executemany("DELETE FROM live WHERE vehicle_id = ? AND key = ?", [(vehicle_id, key) for key in keys])
    conn.execute(  # the time an alarm went off says nothing without the alarm state
        "DELETE FROM live WHERE vehicle_id = ? AND key = 'alarm_since' AND NOT EXISTS (SELECT 1 FROM live WHERE vehicle_id = ? AND key = 'alarm_state')",
        (vehicle_id, vehicle_id),
    )
    if "driver" in keys:  # (the changes of before go with the value: tripnames)
        conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, tripnames.LOG_KEY))
    for table, column in (("series_samples", "series"), ("vehicle_signals", "name")):  # (constant names)
        conn.executemany(f"DELETE FROM {table} WHERE vehicle_id = ? AND {column} = ?", [(vehicle_id, name) for name in names])
    connectors.forget_own_signals(conn, vehicle_id, addon_id)
    conn.execute("DELETE FROM row_values WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id))


def wipe_counts(conn: sqlite3.Connection, addon: dict) -> dict[str, int]:
    """How much each box of the delete window would take away."""
    where = (addon["vehicle_id"], addon["addon_id"])

    def count(table: str) -> int:
        return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ? AND addon_id = ?", where).fetchone()[0]

    keys, names = own_values(conn, *where)
    row = conn.execute("SELECT settings, rules FROM vehicle_addons WHERE id = ?", (addon["id"],)).fetchone()
    stored = json.loads(row["settings"] or "{}") if row else {}
    shown = {f["key"] for f in addon["m"].get("settings", []) if f.get("type") == "value"}
    settings = sum(1 for k, v in stored.items() if k not in shown and v not in ("", None, [], {}))
    return {
        "log": count("vehicle_logs") + count("vehicle_traffic"),
        "points": count("plugin_state"),
        "raw": len(rawdata.read(conn, addon["id"])) + count("signal_state"),
        "values": len(keys) + len(names) + count("row_values"),
        "settings": settings + (1 if row and row["rules"] not in (None, "", "{}") else 0),
    }


def wipe(conn: sqlite3.Connection, addon: dict, parts: set[str]) -> None:
    """The delete window: only the ticked parts of ONE plugin. The values go first - they need the connection map to know what only this plugin sent."""
    vehicle_id, addon_id = addon["vehicle_id"], addon["addon_id"]
    if "values" in parts:
        drop_values(conn, vehicle_id, addon_id)
    if "points" in parts:
        connectors.delete_points(conn, vehicle_id, addon_id)
        for table in ("plugin_usage", "signal_history"):  # (constant names)
            conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id))
    if "raw" in parts:
        rawdata.clear(conn, addon["id"])
        linkmap.forget(conn, vehicle_id, addon_id)
    if "log" in parts:
        connectors.delete_log_lines(conn, vehicle_id, addon_id)
        connectors.delete_traffic(conn, vehicle_id, addon_id)
    if "settings" in parts:
        from . import addons

        addons.reset_settings(conn, addon)
