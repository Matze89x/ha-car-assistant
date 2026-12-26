"""Place names without asking anyone: the nearest of the ~172,000 places of the world with more than 1,000 inhabitants (GeoNames ``cities1000`` and
its German names, CC BY 4.0, shipped in ``geodata/``).

A trip goes from place to place, so the name of the nearest city is what is wanted. Works worldwide and offline, has no rate limit and sends nothing.
A spot farther than ``MAX_KM`` from every city gets no name (the coordinates stay). Names are in German when the language is German and GeoNames knows one (München, Prag), else the name GeoNames uses.
"""

from __future__ import annotations

import gzip
import heapq
import math
import threading
import unicodedata
from bisect import bisect_left
from pathlib import Path

DATA = Path(__file__).parent / "geodata" / "cities1000.tsv.gz"
MAX_KM = 60.0
_cells: dict[tuple[int, int], list[tuple[float, float, str, int, str]]] | None = None
_lock = threading.Lock()
_names: tuple[list[str], list[tuple[float, float, str, int, str]]] | None = None  # for search(): folded names, sorted, and their places
_LETTERS = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "æ": "ae", "-": " "})  # what NFKD leaves as it is


def _load() -> dict[tuple[int, int], list[tuple[float, float, str, int, str]]]:
    global _cells
    with _lock:
        if _cells is None:
            cells: dict[tuple[int, int], list[tuple[float, float, str, int, str]]] = {}
            with gzip.open(DATA, "rt", encoding="utf-8") as f:
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) >= 3:
                        name, lat, lon = parts[0], float(parts[1]), float(parts[2])
                        pop = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
                        german = parts[4] if len(parts) > 4 else ""
                        cells.setdefault((math.floor(lat), math.floor(lon)), []).append((lat, lon, name, pop, german))
            _cells = cells
        return _cells


def _km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(a)))


def nearest(lat: float, lon: float, lang: str = "") -> str | None:
    """The name of the place for a spot, else None: the nearest one within ``MAX_KM`` - or a bigger city that is close enough to be what the
    spot belongs to (a district of Berlin is Berlin, a village next to a town stays the village)."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    cells = _load()
    clat, clon = math.floor(lat), math.floor(lon)
    spread = max(1, math.ceil(MAX_KM / (111.0 * max(0.2, math.cos(math.radians(lat))))))  # cells to look around (more near the poles)
    found: list[tuple[float, str, int, str]] = []
    for dy in range(-1, 2):
        for dx in range(-spread, spread + 1):
            for plat, plon, name, pop, german in cells.get((clat + dy, (clon + dx + 180) % 360 - 180), ()):
                d = _km(lat, lon, plat, plon)
                if d <= MAX_KM:
                    found.append((d, name, pop, german))
    if not found:
        return None
    nearest_d = min(f[0] for f in found)
    eligible = [f for f in found if f[0] <= max(nearest_d + 0.5, 1.5 * math.sqrt(f[2] / 10000))]  # the reach of a place grows with its size
    best = max(eligible, key=lambda f: (f[2], -f[0]))
    return (best[3] if lang == "de" and best[3] else best[1]) or None


def fold(text: str) -> str:
    """A name as it is compared while somebody types: no case, no accents, a hyphen is a space (map_full.js folds the same way)."""
    text = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).translate(_LETTERS).split())


def _index() -> tuple[list[str], list[tuple[float, float, str, int, str]]]:
    """Every name (and German name) folded and sorted, built at the first search: a beginning is then found without reading all places."""
    global _names
    cells = _load()
    with _lock:
        if _names is None:
            pairs = []
            for places in cells.values():
                for place in places:
                    key = fold(place[2])
                    pairs.append((key, place))
                    german = fold(place[4]) if place[4] else key
                    if german != key:
                        pairs.append((german, place))
            pairs.sort(key=lambda p: p[0])
            _names = ([p[0] for p in pairs], [p[1] for p in pairs])
        return _names


def search(prefix: str, near: tuple[float, float] | None = None, lang: str = "", limit: int = 5) -> list[dict]:
    """Places whose name begins with the typed text: ``[{name, key, lat, lon, km}]``. Big places first, ``near`` (lat, lon) counts for close ones;
    ``key`` is the folded name that matched, ``km`` the distance to ``near`` (else None). Nothing is asked anywhere."""
    q = fold(prefix)
    if len(q) < 2:
        return []
    keys, places = _index()
    best: dict[int, tuple] = {}  # one row per place, also when both of its names match
    for i in range(bisect_left(keys, q), bisect_left(keys, q + "\U0010ffff")):
        place = places[i]
        km = _km(near[0], near[1], place[0], place[1]) if near else None
        score = math.log10(max(place[3], 1000)) + (1.0 if keys[i] == q else 0.0) - (math.log10(1 + km / 30) if km is not None else 0.0)
        if id(place) not in best or score > best[id(place)][0]:
            best[id(place)] = (score, keys[i], place, km)
    return [
        {"name": german if lang == "de" and german else name, "key": key, "lat": lat, "lon": lon, "km": km}
        for _score, key, (lat, lon, name, _pop, german), km in heapq.nlargest(limit, best.values(), key=lambda b: b[0])
    ]
