"""Is there a newer Car Assistant, are there package updates, is there a NEW package? (shown as the indicator at the foot of the side bar)

On until switched off (Settings > System > Updates): once a day - or when the person presses *Find updates* - the app reads ONE small file of the public project
(``release.json`` on the main branch) and remembers its version. Nothing else is sent; no data about the installation leaves it.
Package updates (plugins, integrations) and new packages come from the sources the app already reads (read by the same daily look, and the copy of the standard source
that came with the version); this module only counts them - a package that needs a newer Car Assistant (``min_app``) is neither an update nor new.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime

from . import __version__, addons, db, diag, sources

log = logging.getLogger(__name__)

SETTING = "app.update.check"
URL = "https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/release.json"
_cache: dict = {"at": 0.0, "value": None}


def enabled(conn: sqlite3.Connection) -> bool:
    """The ONE switch for the daily look (Car Assistant and the package sources). On unless somebody switched it off ("0"): the owner's order."""
    return db.get_setting(conn, SETTING, "1") != "0"


def check(conn: sqlite3.Connection) -> bool:
    """Read the file and remember the version; False when it could not be read (the old value stays)."""
    if conn.in_transaction:
        conn.commit()  # (no write lock of the whole database while we wait for the network)
    try:
        request = urllib.request.Request(URL, headers={"User-Agent": "car-assistant-update-check"})
        with diag.out("app-update", URL) as seen, urllib.request.urlopen(request, timeout=10) as answer:  # noqa: S310 (a fixed https address)
            seen.status = getattr(answer, "status", None)
            data = json.loads(answer.read(200_000).decode("utf-8"))
        version = str(data.get("version", "")).strip()
        if not version or not all(p.isdigit() for p in version.split(".")):
            return False
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        log.info("Update check: the file of the project could not be read (no connection or no answer)")
        return False
    log.info("Update check: the newest version is %s", version)
    db.set_setting(conn, "app.update.latest", version)
    db.set_setting(conn, "app.update.stage", str(data.get("stage", ""))[:20])
    db.set_setting(conn, "app.update.checked", datetime.now(UTC).isoformat(timespec="minutes"))
    forget()
    return True


def due(conn: sqlite3.Connection, now: float | None = None) -> bool:
    """Switched on and the last look is more than a day old."""
    if not enabled(conn):
        return False
    stamp = db.get_setting(conn, "app.update.checked", "")
    try:
        last = datetime.fromisoformat(stamp).timestamp()
    except ValueError:
        return True
    return (now or time.time()) - last >= 24 * 3600


def forget() -> None:
    _cache["value"] = None


def package_updates(conn: sqlite3.Connection) -> list[dict]:
    """Installed plugins and integrations (of every car) for which their source offers a newer version."""
    rows = conn.execute(
        "SELECT a.*, v.name AS car, v.slug AS car_slug FROM vehicle_addons a JOIN vehicles v ON v.id = a.vehicle_id "
        "WHERE a.status != 'missing' ORDER BY v.name COLLATE NOCASE, a.id"
    ).fetchall()
    offered = addons._newer_versions(conn, rows)
    out = []
    for r in rows:
        manifest = json.loads(r["manifest"])
        if sources.is_newer(offered.get(r["id"], ""), manifest.get("version", "")):
            out.append(
                {
                    "id": r["id"],
                    "vid": r["vehicle_id"],
                    "kind": r["kind"],
                    "name": manifest.get("name") or r["addon_id"],
                    "car": r["car"],
                    "car_slug": r["car_slug"],
                    "installed": manifest.get("version", ""),
                    "latest": offered[r["id"]],
                }
            )
    return out


def plugin_updates(conn: sqlite3.Connection) -> int:
    return len(package_updates(conn))


def status(conn: sqlite3.Connection) -> dict:
    latest = db.get_setting(conn, "app.update.latest", "")
    packages = package_updates(conn)  # read once: it reads every installed package
    return {
        "enabled": enabled(conn),
        "latest": latest,
        "stage": db.get_setting(conn, "app.update.stage", ""),
        "checked": db.get_setting(conn, "app.update.checked", ""),
        "newer": bool(latest) and sources.is_newer(latest, __version__),
        "plugins": len(packages),
        "packages": packages,
        "new": sources.new_offers(conn),
    }


def _installed(conn: sqlite3.Connection) -> tuple:
    """What is installed (which package, in which version - its description and checksum -, from which source): when it changes, the remembered answer
    is stale. (The checksum alone is not enough: a package without files of its own has none, and its update changes only the description.)"""
    return tuple(tuple(r) for r in conn.execute("SELECT id, manifest, pkg_sha, status, source_id FROM vehicle_addons ORDER BY id"))


def pending() -> dict:
    """What the side bar shows: ``{"app": newer version or "", "plugins": number, "plugin_list": one line per package, "plugins_car": slug}``.

    Remembered for a minute (every page asks) - and not a second longer than what is installed stays the same: installing, updating or
    removing a package shows at once. ``plugins_car`` is the car whose plugin page lists them all (empty when they are on several cars).
    """
    now = time.monotonic()
    with db.tx() as conn:
        installed = _installed(conn)
        if _cache["value"] is None or now - _cache["at"] > 60 or _cache.get("installed") != installed:
            s = status(conn)
            cars = {p["car_slug"] for p in s["packages"]}
            by_kind = {k: [p for p in s["packages"] if p["kind"] == k] for k in ("plugin", "integration")}
            kind_cars = {k: {p["car_slug"] for p in v} for k, v in by_kind.items()}
            first = conn.execute("SELECT id, slug FROM vehicles ORDER BY id LIMIT 1").fetchone() if s["new"] else None
            _cache.update(
                at=now,
                installed=installed,
                value={
                    "app": s["latest"] if s["newer"] else "",
                    "plugins": s["plugins"],
                    "plugin_list": "\n".join(f"{p['name']} · {p['car']}: {p['installed']} → {p['latest']}" for p in s["packages"]),
                    "plugins_car": next(iter(cars)) if len(cars) == 1 else "",
                    # the side bar names each kind on its own and opens the page of THAT kind (an integration update is not on the Plugins page)
                    "plugins_n": len(by_kind["plugin"]),
                    "plugins_kind_car": next(iter(kind_cars["plugin"])) if len(kind_cars["plugin"]) == 1 else "",
                    "plugins_one": by_kind["plugin"][0]["id"]
                    if len(by_kind["plugin"]) == 1
                    else 0,  # exactly one: the link opens its update window
                    "integrations_one": by_kind["integration"][0]["id"] if len(by_kind["integration"]) == 1 else 0,
                    "integrations_n": len(by_kind["integration"]),
                    "integrations_car": next(iter(kind_cars["integration"])) if len(kind_cars["integration"]) == 1 else "",
                    "new": len(s["new"]),  # packages a source offers that are new here (a car's Add tab shows them)
                    "new_list": "\n".join(p["name"] for p in s["new"]),
                    "new_plugin_n": sum(1 for p in s["new"] if p["kind"] == "plugin"),
                    "new_integration_n": sum(1 for p in s["new"] if p["kind"] != "plugin"),
                    "new_plugin_list": "\n".join(p["name"] for p in s["new"] if p["kind"] == "plugin"),
                    "new_integration_list": "\n".join(p["name"] for p in s["new"] if p["kind"] != "plugin"),
                    "new_kind": "plugin" if s["new"] and all(p["kind"] == "plugin" for p in s["new"]) else "integration",
                    "new_car": (first["slug"] or str(first["id"])) if first else "",
                },
            )
    return _cache["value"]
