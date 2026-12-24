"""Database cleanup (Settings -> System, and by itself once a week): what nobody can use any more goes, and the database file is made smaller.

Only rubbish by definition - never a value of a car, a trip, a document or a setting. The one thing that is a judgement, old free signals nothing names any more,
happens only when a person asks for it (``old=True``)."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from datetime import UTC, datetime, timedelta

from . import config, connectors, db, pluginsvc, redact, routes

log = logging.getLogger(__name__)

AUTO = "cleanup.auto"  # "0" = not by itself
LAST = "cleanup.last"  # what the last run did (JSON)
VIN_DONE = "cleanup.vin"  # the lines written before 0.9.2 were cleaned of VINs
EVERY = timedelta(days=7)
OLD_DAYS = 30  # a free signal that did not come for this long and that nothing names is "old"
_running = threading.Lock()
_VIN_PLACES = (
    ("vehicle_logs", "message"),
    ("vehicle_traffic", "body"),
    ("vehicle_traffic", "detail"),
    ("plugin_state", "value"),
    ("signal_state", "last_value"),
    ("signal_history", "value"),
)


def size() -> int:
    """Bytes of the database on the disk (the write-ahead log included)."""
    path = config.db_path()
    return sum(p.stat().st_size for p in (path, path.with_name(path.name + "-wal")) if p.exists())


def scrub_vins(conn: sqlite3.Connection) -> int:
    """No vehicle identification number in logs and histories, also not in what was written before."""
    conn.create_function("redact_vin", 1, redact.vin, deterministic=True)
    changed = 0
    for table, column in _VIN_PLACES:  # (both names are constants of this module)
        changed += conn.execute(
            f"UPDATE {table} SET {column} = redact_vin({column}) WHERE length({column}) >= 17 AND {column} <> redact_vin({column})"
        ).rowcount
    return changed


def orphans(conn: sqlite3.Connection) -> int:
    """Traces of removed signals and of plugins that are gone: the statements of migration 108, run again."""
    script = (db.SCHEMA_DIR / "migrations_108.sql").read_text(encoding="utf-8")
    text = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("--"))
    return sum(max(0, conn.execute(statement).rowcount) for statement in text.split(";") if statement.strip())


def empty_points(conn: sqlite3.Connection) -> int:
    """Data points without a value, stored by older versions."""
    return conn.execute("DELETE FROM plugin_state WHERE value = '' AND grp <> 'settings'").rowcount


def old_signals(conn: sqlite3.Connection, days: int = OLD_DAYS) -> list[tuple[int, str]]:
    """``(vehicle, name)`` of free signals that did not come for ``days`` and that no installed package or row of a car names."""
    from . import items, rowsio

    limit = (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="seconds")
    stale = conn.execute("SELECT vehicle_id, name FROM vehicle_signals WHERE updated < ? ORDER BY vehicle_id, name", (limit,)).fetchall()
    if not stale:
        return []
    named: dict[int, set[str]] = {}
    for row in conn.execute("SELECT vehicle_id, manifest, settings FROM vehicle_addons"):
        try:
            manifest, values = json.loads(row["manifest"]), items.parse(row["settings"])
        except ValueError:
            continue
        catalogue, own = rowsio.all_ids(manifest, values)
        named.setdefault(row["vehicle_id"], set()).update(catalogue | own, _words(manifest))
    return [(r["vehicle_id"], r["name"]) for r in stale if r["name"] not in named.get(r["vehicle_id"], set())]


def _words(node: object) -> set[str]:
    """Every text of a package that could be the name of a signal. A page may show one of ANOTHER plugin, so no prefix tells them apart; keeping too many
    costs nothing."""
    if isinstance(node, str):
        return {node} if connectors.SIGNAL_NAME.fullmatch(node) else set()
    parts = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
    return set().union(*map(_words, parts))


def _count(conn: sqlite3.Connection) -> int:
    return sum(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("vehicle_logs", "vehicle_traffic"))


def run(old: bool = False) -> dict | None:
    """One cleanup: ``{"at", "traces", "lines", "signals", "before", "after"}``, also kept for the page. ``None``: one is running already."""
    if not _running.acquire(blocking=False):
        return None
    try:
        before = size()
        with db.tx() as conn:
            gone = old_signals(conn) if old else []
            for vehicle, name in gone:
                conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle, name))
            traces = orphans(conn) + empty_points(conn)
            lines = _count(conn)
            connectors.trim_all(conn)
            connectors.expire_debug(conn)
            lines -= _count(conn)
            scrub_vins(conn)
        packed = routes.pack_old()  # (its own transactions, one per drive)
        copies = pluginsvc.prune_packages()
        compact()
        done = {
            "at": datetime.now(UTC).isoformat(timespec="seconds"),
            "traces": traces,
            "lines": max(0, lines),
            "signals": len(gone),
            "routes": packed,
            "copies": copies,
            "before": before,
            "after": size(),
        }
        with db.tx() as conn:
            db.set_setting(conn, LAST, json.dumps(done))
            db.set_setting(conn, VIN_DONE, "1")
        log.info("Database cleanup: %s", done)
        return done
    finally:
        _running.release()


def compact() -> None:
    """Give the freed pages back to the disk. Needs room for a second copy for a moment; without it the cleanup stands and only the size stays."""
    conn = sqlite3.connect(config.db_path(), timeout=60, isolation_level=None)  # (VACUUM runs outside of a transaction)
    try:
        conn.execute("VACUUM")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error:
        log.exception("The database could not be compacted")
    finally:
        conn.close()


def last(conn: sqlite3.Connection) -> dict | None:
    try:
        got = json.loads(db.get_setting(conn, LAST, "") or "")
    except ValueError:
        return None
    return got if isinstance(got, dict) and got.get("at") else None


def auto(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, AUTO, "1") != "0"


def info(conn: sqlite3.Connection) -> dict:
    """What the card of the System tab shows."""
    return {"auto": auto(conn), "last": last(conn), "size": size(), "old": len(old_signals(conn))}


def tick(now: datetime | None = None) -> None:
    """The background worker asks now and then: old lines are cleaned of VINs once, and once a week the whole cleanup runs (unless switched off)."""
    with db.tx() as conn:
        if db.get_setting(conn, VIN_DONE, "") != "1":
            scrub_vins(conn)
            db.set_setting(conn, VIN_DONE, "1")
        wanted, done = auto(conn), last(conn)
    routes.pack_old(limit=300)  # older drives become one record each: nothing is removed, so it does not depend on the weekly switch
    pluginsvc.prune_packages()  # (copies of package versions nothing uses: the same)
    if wanted and (done is None or (now or datetime.now(UTC)) - datetime.fromisoformat(done["at"]) >= EVERY):
        run()
