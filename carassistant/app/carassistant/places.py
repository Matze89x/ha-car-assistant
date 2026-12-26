"""Place names for the start and the end of a trip.

A trip made from the positions of a plugin starts out with coordinates ("52.50000, 13.40000"). The app turns them into the place: by default from
an offline list of the cities of the world (``citydb``, GeoNames, CC BY 4.0) - worldwide, nothing is sent anywhere, no limits. Only when an
address for place names is set (System -> Map info) and the map info is on, that Nominatim-compatible server is asked instead (coordinates of
the start and the end of a trip only; it sees the server's IP address, not the phone or the Home Assistant address) and also gives the street of the
spot where the car stands. Every answer is kept (``place_names``), a spot is never looked up twice. A name you typed yourself is never touched.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from datetime import UTC, datetime

import requests

from . import citydb, config, db, events, status
from .tiles import USER_AGENT

log = logging.getLogger(__name__)

SOURCE = "https://nominatim.openstreetmap.org/reverse"
COORD = re.compile(r"^(-?\d{1,3}\.\d+), (-?\d{1,3}\.\d+)$")  # how a trip writes a spot it has no name for
TIMEOUT = 8
PER_RUN = 100  # lookups in one background run (the usage policy allows one request a second); the next visit continues
GAP = 1.1
MAX_CACHE = 5000
_running = threading.Lock()


def _key(lat: float, lon: float, lang: str) -> str:
    return f"{lang}|{lat:.4f},{lon:.4f}"  # about 11 m: the same door, the same name


def short(data: dict) -> str:
    """Only the place of an answer of Nominatim: ``Berlin`` (no street, no house number): a trip goes from place to place."""
    addr = data.get("address") if isinstance(data.get("address"), dict) else {}
    city = next(
        (
            addr[k]
            for k in ("city", "town", "village", "hamlet", "suburb", "municipality", "county")
            if isinstance(addr.get(k), str) and addr[k]
        ),
        "",
    )
    if not city:
        name = data.get("name") if isinstance(data.get("name"), str) else ""
        shown = data.get("display_name") if isinstance(data.get("display_name"), str) else ""
        parts = [p.strip() for p in shown.split(",") if p.strip()]
        city = name or (parts[-3] if len(parts) >= 3 else parts[0] if parts else "")
    return city[:120]


def _tidy_old() -> None:
    """Names kept earlier as ``Street, Place`` become just the place (also in the trips they were written into)."""
    with db.tx() as conn:
        for r in conn.execute("SELECT key, name FROM place_names WHERE name LIKE '%, %'").fetchall():
            new = r["name"].rsplit(", ", 1)[1]
            conn.execute("UPDATE trips SET start_place = ? WHERE start_place = ?", (new, r["name"]))
            conn.execute("UPDATE trips SET end_place = ? WHERE end_place = ?", (new, r["name"]))
            conn.execute("UPDATE place_names SET name = ? WHERE key = ?", (new, r["key"]))


def source_url() -> str:
    """The Nominatim-compatible address for a reverse lookup: the one set under System -> Map info (when the public service asks to switch, or an own
    server is used), else the public one."""
    return (config.stored_setting("map.geocoder_url") or "").strip() or SOURCE


def clean_source(value: str) -> str:
    """A set address must be https with a host (nothing else is ever asked); '' = back to the public service."""
    value = (value or "").strip()
    if not value:
        return ""
    from urllib.parse import urlsplit

    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or len(value) > 300:
        raise ValueError("err.geocoder_url")
    return value


def custom_service() -> bool:
    """True when an address for place names was set (System -> Map info): then that server is asked - only while the map info is on. Without
    one, the names come from the offline list of cities (``citydb``): worldwide, nothing is sent, no limits."""
    return bool((config.stored_setting("map.geocoder_url") or "").strip())


def lookup(lat: float, lon: float, lang: str) -> str | None:
    """The place of a spot: from the own server when one is set, else from the offline list. None when nothing is known (nothing is stored then,
    the next run tries again)."""
    if not custom_service():
        return citydb.nearest(lat, lon, lang)
    try:
        r = requests.get(
            source_url(),
            params={"format": "jsonv2", "lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "zoom": 16, "addressdetails": 1, "accept-language": lang},
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        data = r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None
    return short(data) or None if isinstance(data, dict) else None


def _from_cache(conn, lat: float, lon: float, lang: str) -> str | None:
    row = conn.execute("SELECT name FROM place_names WHERE key = ?", (_key(lat, lon, lang),)).fetchone()
    return row["name"] if row else None


def fill_missing() -> int:
    """Give trips with coordinates a place name (when the map info is on). Returns how many spots got a name. Safe to call any time."""
    if not _running.acquire(blocking=False):
        return 0
    done = 0
    try:
        if custom_service():
            with db.tx() as conn:
                if not status.map_tiles_enabled(conn):
                    return 0
        _tidy_old()
        with db.tx() as conn:
            todo = []
            for t in conn.execute("SELECT id, start_place, end_place FROM trips ORDER BY id DESC LIMIT 1500").fetchall():
                for col in ("start_place", "end_place"):
                    m = COORD.match(t[col] or "")
                    if m:
                        todo.append((t["id"], col, float(m.group(1)), float(m.group(2))))
        lang = config.language()
        asked = 0
        for tid, col, lat, lon in todo:
            if asked >= (PER_RUN if custom_service() else 100000):
                break
            with db.tx() as conn:
                name = _from_cache(conn, lat, lon, lang)
            if name is None:
                if asked and custom_service():
                    time.sleep(GAP)
                asked += 1
                name = lookup(lat, lon, lang)
                if not name:
                    continue
                with db.tx() as conn:
                    conn.execute(
                        "INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)",
                        (_key(lat, lon, lang), name, datetime.now(UTC).isoformat(timespec="seconds")),
                    )
                    conn.execute(
                        "DELETE FROM place_names WHERE key NOT IN (SELECT key FROM place_names ORDER BY created_at DESC LIMIT ?)",
                        (MAX_CACHE,),
                    )
            with db.tx() as conn:  # only while it still is the coordinates: a name typed by hand stays
                cur = conn.execute(f"UPDATE trips SET {col} = ? WHERE id = ? AND {col} = ?", (name, tid, f"{lat:.5f}, {lon:.5f}"))
                done += cur.rowcount
    except Exception:  # a failing lookup must never break the page or the plugin
        log.exception("Place names could not be filled")
    finally:
        _running.release()
    if done:
        events.changed()  # (the names are there now: what was sent to Home Assistant without them is sent again)
    return done


def kick() -> None:
    """Fill in the background (cheap when nothing is to do or the map info is off)."""
    threading.Thread(target=lambda: (time.sleep(1.0), fill_missing()), name="place-names", daemon=True).start()


# ---- the spot where the car stands now: place and, small below, the street (kept like the trip places, asked for once per spot)
_here_running = threading.Lock()


def street(data: dict) -> str:
    """``Hauptstraße 12`` of an answer of Nominatim (street and house number, whatever exists)."""
    addr = data.get("address") if isinstance(data.get("address"), dict) else {}
    road = next((addr[k] for k in ("road", "pedestrian", "footway", "path", "cycleway") if isinstance(addr.get(k), str) and addr[k]), "")
    number = addr.get("house_number") if isinstance(addr.get("house_number"), str) else ""
    return f"{road} {number}".strip()[:120] if road else ""


def here_cached(conn, lat: float, lon: float) -> tuple[str, str] | None:
    """(place, street) of a spot when it was looked up before."""
    row = conn.execute("SELECT name FROM place_names WHERE key = ?", ("here:" + _key(lat, lon, config.language()),)).fetchone()
    if not row:
        return None
    town, _sep, road = row["name"].partition("\t")
    return town, road


def _here_lookup(lat: float, lon: float, lang: str) -> tuple[str, str] | None:
    if not custom_service():
        town = citydb.nearest(lat, lon, lang)  # offline: the place only (a street needs a server of an address set under System)
        return (town, "") if town else None
    try:
        r = requests.get(
            source_url(),
            params={"format": "jsonv2", "lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "zoom": 18, "addressdetails": 1, "accept-language": lang},
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        data = r.json() if r.status_code == 200 else None
    except (requests.RequestException, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    town = short(data)
    return (town, street(data)) if town else None


def kick_here(lat: float, lon: float) -> None:
    """Look up the spot of the car in the background (only with the map info on); the next view shows it."""

    def work():
        if not _here_running.acquire(blocking=False):
            return
        try:
            lang = config.language()
            with db.tx() as conn:
                if (custom_service() and not status.map_tiles_enabled(conn)) or here_cached(conn, lat, lon):
                    return
            found = _here_lookup(lat, lon, lang)
            if found:
                with db.tx() as conn:
                    conn.execute(
                        "INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)",
                        ("here:" + _key(lat, lon, lang), f"{found[0]}\t{found[1]}", datetime.now(UTC).isoformat(timespec="seconds")),
                    )
        except Exception:
            log.exception("The place of the car could not be looked up")
        finally:
            _here_running.release()

    threading.Thread(target=work, name="place-here", daemon=True).start()


def set_given(conn, lat: float, lon: float, town: str, road: str) -> None:
    """The car (a plugin) names the spot itself: kept like a looked-up name for this spot, so it replaces the lookup (no server is asked)."""
    lang = config.language()
    now = datetime.now(UTC).isoformat(timespec="seconds")
    town = town or citydb.nearest(lat, lon, lang) or ""
    conn.execute(
        "INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)", ("here:" + _key(lat, lon, lang), f"{town}\t{road}", now)
    )
    if town:  # the places of trips use the same name
        conn.execute("INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)", (_key(lat, lon, lang), town, now))


def set_part(conn, lat: float, lon: float, town: str | None, road: str | None) -> None:
    """The car names only the town or only the street of the spot: the part it does not name stays as it was known."""
    lang = config.language()
    now = datetime.now(UTC).isoformat(timespec="seconds")
    row = conn.execute("SELECT name FROM place_names WHERE key = ?", ("here:" + _key(lat, lon, lang),)).fetchone()
    old_town, _, old_road = (row["name"] if row else "").partition("\t")
    town_now = town or old_town or citydb.nearest(lat, lon, lang) or ""
    conn.execute(
        "INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)",
        ("here:" + _key(lat, lon, lang), f"{town_now}\t{road or old_road}", now),
    )
    if town:  # the places of trips use the same name
        conn.execute("INSERT OR REPLACE INTO place_names(key, name, created_at) VALUES(?,?,?)", (_key(lat, lon, lang), town, now))


# ------------------------------------------------------------------ search a place (the map's search field)

_search_cache: dict[tuple, tuple[float, list[dict]]] = {}
_search_gate = threading.Lock()
_search_last = 0.0
SEARCH_KEEP = 3600  # an answer is kept for an hour (the public service asks for as few requests as possible)


def search_url() -> str:
    """The search address of the Nominatim-compatible service: the one set under System -> Map info (its ``/reverse`` becomes ``/search``), else the public one."""
    base = source_url().rstrip("/")
    return base[: -len("/reverse")] + "/search" if base.endswith("/reverse") else base + "/search"


def search(query: str, lang: str, bbox: tuple[float, float, float, float] | None = None) -> list[dict] | None:
    """Places for a typed text: ``[{name, address, lat, lon}]`` (at most six), the area of the map first. None when the service did not answer.
    One request a second at most and only on an explicit search (never while typing): the usage policy of the public service."""
    global _search_last
    query = " ".join(query.split())[:120]
    if len(query) < 3:
        return []
    key = (query.lower(), lang, tuple(round(v, 1) for v in bbox) if bbox else None)
    now = time.monotonic()
    hit = _search_cache.get(key)
    if hit and now - hit[0] < SEARCH_KEEP:
        return hit[1]
    params = {"q": query, "format": "jsonv2", "limit": 6, "accept-language": lang, "addressdetails": 0}
    if bbox:
        south, west, north, east = bbox
        params["viewbox"] = f"{west:.5f},{north:.5f},{east:.5f},{south:.5f}"
    with _search_gate:
        wait = GAP - (time.monotonic() - _search_last)
        if wait > 0:
            time.sleep(wait)
        _search_last = time.monotonic()
        try:
            r = requests.get(search_url(), params=params, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
            data = r.json() if r.status_code == 200 else None
        except (requests.RequestException, ValueError):
            return None
    if not isinstance(data, list):
        return None
    out = []
    for item in data[:6]:
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        shown = str(item.get("display_name") or "")
        name = str(item.get("name") or "") or shown.split(",")[0].strip()
        if -90 <= lat <= 90 and -180 <= lon <= 180 and name:
            out.append({"name": name[:120], "address": shown[:240], "lat": round(lat, 6), "lon": round(lon, 6)})
    if len(_search_cache) > 200:
        _search_cache.clear()
    _search_cache[key] = (now, out)
    return out
