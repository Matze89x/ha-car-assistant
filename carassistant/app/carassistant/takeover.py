"""Take over from an old package: ONE press of a button by an administrator moves everything a person built up in package A onto package B of the SAME
car and the same kind (a plugin onto a plugin, an integration onto an integration) - for a package that got a new id, or a new package that replaces an old.

What is taken: the settings, the connection token (so a file or a card that holds it keeps working), the channel bindings and claims, the rows of its
pages, the log, the saved values and the files in the data folder of its service.
What is NOT taken: the approval of the service (the new code is foreign code and is approved by a person, once), the package itself and
its logins at a provider (connection links), counters of traffic.
The old package stays as it was - its data is COPIED - but it is switched off and without a token, so that two packages never hang on one car at the
same time. Removing it later is the person's own step."""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import sqlite3
from pathlib import Path

from . import db, display, pluginsvc

# Tables keyed by (vehicle_id, addon_id): rows are copied under the new id; a row that already exists under the new id stays (INSERT OR IGNORE).
BY_ADDON_ID = ("module_rows", "vehicle_logs", "plugin_state", "signal_state", "signal_history", "plugin_usage")
# Tables keyed by the number of the package on this car.
BY_ADDON_PK = ("ha_bindings", "field_claims", "plugin_raw")


class TakeoverError(Exception):
    """A takeover that is not allowed; ``key`` is a text key of the app."""

    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def candidates(conn: sqlite3.Connection, vehicle_id: int, new_pk: int) -> list[dict]:
    """The packages of this car that can be taken over: the same kind, not the package itself."""
    new = conn.execute("SELECT kind FROM vehicle_addons WHERE id = ? AND vehicle_id = ?", (new_pk, vehicle_id)).fetchone()
    if not new:
        return []
    rows = conn.execute(
        "SELECT id, addon_id, manifest FROM vehicle_addons WHERE vehicle_id = ? AND kind = ? AND id != ? ORDER BY id",
        (vehicle_id, new["kind"], new_pk),
    ).fetchall()
    out = []
    for r in rows:
        try:
            m = json.loads(r["manifest"] or "{}")
        except ValueError:
            m = {}
        out.append(
            {"id": r["id"], "addon_id": r["addon_id"], "name": str(m.get("name") or r["addon_id"]), "version": str(m.get("version") or "")}
        )
    names = [c["name"] for c in out]
    for c in out:  # the name alone (a choice is never cut off on a narrow screen); the id only where two packages share a name
        c["label"] = c["name"] if names.count(c["name"]) == 1 else f"{c['name']} ({c['addon_id']})"
    return out


def _columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def copy_data(conn: sqlite3.Connection, vehicle_id: int, new_pk: int, old_pk: int) -> dict:
    """The database part (one transaction of the caller). Returns how many rows were taken per kind of data."""
    new = conn.execute("SELECT * FROM vehicle_addons WHERE id = ? AND vehicle_id = ?", (new_pk, vehicle_id)).fetchone()
    old = conn.execute("SELECT * FROM vehicle_addons WHERE id = ? AND vehicle_id = ?", (old_pk, vehicle_id)).fetchone()
    if not new or not old or new_pk == old_pk:
        raise TakeoverError("takeover.err_pair")
    if new["kind"] != old["kind"]:
        raise TakeoverError("takeover.err_kind")
    counts: dict[str, int] = {}
    # settings and state of the set-up (the stored text as it is: secret values stay sealed the way the app sealed them)
    status = new["status"] if new["status"] == "configured" else old["status"]
    conn.execute(
        "UPDATE vehicle_addons SET settings = ?, rules = ?, status = ? WHERE id = ?", (old["settings"], old["rules"], status, new_pk)
    )
    counts["settings"] = 1
    # the token: it MOVES (a token belongs to one package; the old one is switched off and has none any more)
    if old["token_id"]:
        if new["token_id"]:
            conn.execute("DELETE FROM api_tokens WHERE id = ?", (new["token_id"],))
        conn.execute("UPDATE vehicle_addons SET token_id = ? WHERE id = ?", (old["token_id"], new_pk))
        conn.execute("UPDATE vehicle_addons SET token_id = NULL, active = 0 WHERE id = ?", (old_pk,))
        counts["token"] = 1
    else:
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (old_pk,))
    # the limits and colours the person set per tile of this package's pages (display.limits): they belong to the package id AND the car
    key = f"{display.LIMITS}.{vehicle_id}"
    with contextlib.suppress(TypeError, ValueError):
        mine = json.loads(db.get_setting(conn, key, "{}") or "{}")
        if isinstance(mine, dict) and mine.get(old["addon_id"]) and not mine.get(new["addon_id"]):
            mine[new["addon_id"]] = json.loads(json.dumps(mine[old["addon_id"]]))
            db.set_setting(conn, key, json.dumps(mine))
            counts["tile_limits"] = 1
    for table in BY_ADDON_ID:
        if conn.execute(f"SELECT 1 FROM {table} WHERE vehicle_id = ? AND addon_id = ? LIMIT 1", (vehicle_id, new["addon_id"])).fetchone():
            counts[table] = (
                0  # the new package has its own rows already (a second press, or it ran first): nothing of its own is doubled or lost
            )
            continue
        cols = [c for c in _columns(conn, table) if c != "id"]
        names = ", ".join(cols)
        values = ", ".join("?" if c == "addon_id" else c for c in cols)
        cur = conn.execute(
            f"INSERT OR IGNORE INTO {table}({names}) SELECT {values} FROM {table} WHERE vehicle_id = ? AND addon_id = ?",
            (new["addon_id"], vehicle_id, old["addon_id"]),
        )
        counts[table] = cur.rowcount if cur.rowcount > 0 else 0
    for table in BY_ADDON_PK:
        cols = _columns(conn, table)
        names = ", ".join(cols)
        values = ", ".join("?" if c == "addon_pk" else c for c in cols)
        cur = conn.execute(
            f"INSERT OR IGNORE INTO {table}({names}) SELECT {values} FROM {table} WHERE addon_pk = ?",
            (new_pk, old_pk),
        )
        counts[table] = cur.rowcount if cur.rowcount > 0 else 0
    return counts


def _own_tree(folder: Path, pk: int) -> None:
    if pluginsvc._is_root():
        for p in [folder, *folder.rglob("*")]:
            with contextlib.suppress(OSError):
                os.chown(p, pluginsvc._uid(pk), pluginsvc._uid(pk), follow_symlinks=False)


def copy_files(vehicle_id: int, new: dict, old: dict) -> int:
    """The files of the old service's data folder are COPIED into the folder of the new one (the old folder stays). Returns the number of files.
    Both services are stopped by the caller. Links are not followed and not copied."""
    src = pluginsvc.run_dir(old["addon_id"], vehicle_id)
    dst = pluginsvc.run_dir(new["addon_id"], vehicle_id)
    if not src.is_dir():
        return 0
    dst.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted(src.rglob("*")):
        if path.is_symlink():
            continue
        target = dst / path.relative_to(src)
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif path.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            os.chmod(target, 0o600)
            count += 1
    os.chmod(dst, 0o700)
    _own_tree(dst, new["id"])
    return count
