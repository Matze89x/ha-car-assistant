"""Data for the About page: versions, storage, what is installed per vehicle, who made what."""

from __future__ import annotations

import platform
import sqlite3
from importlib import metadata
from pathlib import Path

from . import STAGE, addons, config, i18n, integrations, regional, rights
from .links import CHAT_URL, PROJECT_URL

SUPPORT_URL = "https://ko-fi.com/matze89x"  # a coffee; shown only on this page

# every table holding entries of a car (counted for the "entries" figure)
ENTRY_TABLES = (
    "fuel",
    "service",
    "tasks",
    "tires",
    "mods",
    "parts",
    "documents",
    "counters",
    "fixed_costs",
    "trips",
    "appointments",
    "odometer",
)
LIBRARIES = (
    "fastapi",
    "jinja2",
    "uvicorn",
    "pillow",
    "webauthn",
    "cryptography",
    "pywebpush",
    "requests",
    "fpdf2",
    "paho-mqtt",
    "pypdf",
    "defusedxml",
    "python-multipart",
)
# who we thank (key, name, who, licence, link, symbol, colour 1-6); the sentence "what we use it for" is ``about.thx.<key>``. Symbols only (no logos of others: their marks are theirs)
CREDITS = (
    ("ha", "Home Assistant", "Open Home Foundation", "Apache-2.0", "https://www.home-assistant.io/", "home", 1),
    ("obdex", "OBDex", "foerbsnavi", "CC0-1.0", "https://github.com/foerbsnavi/obdex", "engine", 3),
    ("obdb", "OBDb", "OBDb contributors", "CC BY-SA 4.0", "https://github.com/OBDb", "engine", 3),
    ("osm", "OpenStreetMap", "OpenStreetMap contributors", "ODbL", "https://www.openstreetmap.org/copyright", "pin", 2),
    ("overpass", "Overpass API", "Roland Olbricht and contributors", "ODbL", "https://overpass-api.de", "fuel", 2),
    ("geonames", "GeoNames", "GeoNames contributors", "CC BY 4.0", "https://www.geonames.org", "globe", 2),
    ("tankerkoenig", "Tankerkönig", "MTS-K / Markttransparenzstelle", "CC BY 4.0", "https://creativecommons.tankerkoenig.de", "fuel", 3),
    ("ocm", "Open Charge Map", "Open Charge Map community", "CC BY 4.0", "https://openchargemap.org", "bolt", 4),
    ("leaflet", "Leaflet", "Vladimir Agafonkin", "BSD-2-Clause", "https://leafletjs.com", "map-marker-radius", 1),
    ("mdi", "Material Design Icons", "Pictogrammers", "Apache-2.0", "https://pictogrammers.com/library/mdi/", "palette", 4),
    (
        "fonts",
        "Space Grotesk · Space Mono",
        "Florian Karsten · Colophon",
        "OFL-1.1",
        "https://fonts.google.com/specimen/Space+Grotesk",
        "docs",
        5,
    ),
)

# the real logo of each (a file in static/thanks/, taken from the page of the project itself); those without one show a symbol. The marks belong to their owners (NOTICE.md)
LOGOS = {
    "ha": "ha.png",
    "obdb": "obdb.png",
    "osm": "osm.png",
    "geonames": "geonames.svg",
    "tankerkoenig": "tankerkoenig.png",
    "ocm": "ocm.png",
    "leaflet": "leaflet.svg",
    "mdi": "mdi.svg",
    "overpass": "overpass.png",
    "fonts": "fonts.svg",
    "kofi": "kofi.png",
    "telegram": "telegram.svg",
}


def _size(path: Path) -> int:
    try:
        if path.is_file():
            return path.stat().st_size
        return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    except OSError:
        return 0


def human(num: int) -> str:
    """A size as people read it (``472.0 KB``, in German ``472,0 KB``)."""
    value = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            text = f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
            return i18n.decimal_text(text, config.language())
        value /= 1024
    return ""


def _versions() -> list[dict]:
    out = []
    for name in LIBRARIES:
        try:
            out.append({"name": name, "version": metadata.version(name)})
        except metadata.PackageNotFoundError:
            continue
    return out


def _counts(conn: sqlite3.Connection) -> dict[int, int]:
    """Entries per vehicle: one grouped query per table instead of one per car and table."""
    total: dict[int, int] = {}
    for table in ENTRY_TABLES:
        try:
            for r in conn.execute(f"SELECT vehicle_id, COUNT(*) AS n FROM {table} GROUP BY vehicle_id"):
                total[r["vehicle_id"]] = total.get(r["vehicle_id"], 0) + r["n"]
        except sqlite3.Error:
            continue
    return total


def _vehicle(conn: sqlite3.Connection, row: sqlite3.Row, counts: dict[int, int]) -> dict:
    items = []
    hidden = rights.hidden_packages(conn, row["id"])
    for a in addons.list_for(conn, row["id"]):
        if a["addon_id"] in hidden:
            continue
        used = None
        if a["token_id"]:
            token = conn.execute("SELECT last_used FROM api_tokens WHERE id = ?", (a["token_id"],)).fetchone()
            used = token["last_used"] if token else None
        m = a["m"]
        items.append(
            {
                "kind": a["kind"],
                "name": m.get("name") or a["addon_id"],
                "version": m.get("version") or "",
                "author": m.get("author") or "",
                "homepage": m.get("homepage") or "",
                "configured": a["status"] == "configured",
                "last_used": regional.fdatetime(used),
            }
        )
    return {
        "name": row["name"],
        "slug": row["slug"] or row["id"],
        "entries": counts.get(row["id"], 0),
        "items": items,
    }


def _global() -> list[dict]:
    out = []
    for i in integrations.INTEGRATIONS:
        out.append({"key": i.key, "on": integrations.is_enabled(i.key), "link": i.link, "category": i.category})
    return out


def collect(conn: sqlite3.Connection) -> dict:
    db = config.db_path()
    counts = _counts(conn)
    cars = rights.only_visible(conn, conn.execute("SELECT id, name, slug FROM vehicles WHERE archived = 0 ORDER BY id").fetchall())
    vehicles = [_vehicle(conn, r, counts) for r in cars]
    db_bytes = _size(db) + _size(db.with_name(db.name + "-wal"))
    files_bytes = _size(config.files_dir())
    try:
        migrations = conn.execute("PRAGMA user_version").fetchone()[0]
    except sqlite3.Error:
        migrations = 0
    return {
        "version": config.app_version(),  # (the number this installation really has: the Developer add-on counts further than its source)
        "stage": STAGE,
        "vehicles": vehicles,
        "plugins": sum(1 for v in vehicles for i in v["items"] if i["kind"] == "plugin"),
        "addons": sum(len(v["items"]) for v in vehicles),
        "entries": sum(v["entries"] for v in vehicles),
        "db": human(db_bytes),
        "files": human(files_bytes),
        "total": human(db_bytes + files_bytes),
        "schema": migrations,
        "python": platform.python_version(),
        "libraries": _versions(),
        "global": _global(),
        "credits": CREDITS,
        "logos": LOGOS,
        "project_url": PROJECT_URL,
        "support_url": SUPPORT_URL,
        "chat_url": CHAT_URL,
    }
