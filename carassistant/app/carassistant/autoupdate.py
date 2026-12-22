"""Install package updates by themselves after a look for updates - OFF unless an administrator switches it on (Settings > System > Updates).

Plugins and integrations only, never Car Assistant itself. A new version is foreign code, so it goes in by itself only while it asks for NOTHING NEW: the same
program, requirements, routes and settings, the same files, the same addresses it reads and the same fields it takes. Anything else waits for a person and the
*Update* button. What was installed is shown in the Updates card.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import UTC, datetime

from . import addons, appupdate, db, events, pkginstall, pluginsvc, sources

log = logging.getLogger(__name__)
SETTING = "updates.auto.install"
LAST = "updates.auto.last"
_running = threading.Lock()


def enabled(conn) -> bool:
    return db.get_setting(conn, SETTING, "") == "1" and appupdate.enabled(conn)


def same_demands(old: dict, new: dict) -> bool:
    """True when ``new`` asks for nothing that ``old`` did not."""
    if addons.approval_fingerprint(old) != addons.approval_fingerprint(new):
        return False
    return all(old.get(key) == new.get(key) for key in ("kind", "connector", "bridge", "claims", "token"))


def run() -> list[str]:
    """Update what may be updated by itself; returns the lines "name · car: old → new". Never two runs at once."""
    if not _running.acquire(blocking=False):
        return []
    done: list[str] = []
    try:
        with db.tx() as conn:
            if not enabled(conn):
                return []
            waiting = appupdate.package_updates(conn)
        for p in waiting:
            try:
                if _one(p["vid"], p["id"]):
                    done.append(f"{p['name']} · {p['car']}: {p['installed']} → {p['latest']}")
            except (sources.SourceError, addons.AddonError, OSError) as exc:
                log.warning("The automatic update of a package failed: %s", exc)
        if done:
            with db.tx() as conn:
                db.set_setting(conn, LAST, json.dumps({"at": datetime.now(UTC).isoformat(timespec="minutes"), "lines": done}))
            appupdate.forget()
            events.changed()
    finally:
        _running.release()
    return done


def _one(vid: int, aid: int) -> bool:
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["source_id"] is None:  # a package without a source is linked by a person
            return False
        manifest = sources.fetch_manifest(conn, addon["source_id"], addon["kind"], addon["addon_id"], fresh=True)
    if not same_demands(addon["m"], manifest):
        return False
    sha = pkginstall.fetch_files(manifest, addon["source_id"], addon["kind"], addon["addon_id"])
    with db.tx() as conn:
        was_approved = pluginsvc.approved(addon)
        addons.update_manifest(conn, addon, manifest, sha, addon["source_id"])
        if sha and was_approved:
            pluginsvc.approve(conn, addons.get(conn, vid, aid))
    if sha:
        pluginsvc.restart(aid)
        pluginsvc.kick()
    return True


def start() -> None:
    """In a thread of its own: downloading must not hold up the worker or a page."""
    threading.Thread(target=run, daemon=True, name="auto-update").start()


def last(conn) -> dict | None:
    try:
        return json.loads(db.get_setting(conn, LAST, "") or "null")
    except ValueError:
        return None
