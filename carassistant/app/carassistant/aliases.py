"""Own names for places of one car ("Home"). A name belongs to a spot with a radius: every trip that starts or ends inside it is SHOWN with the name,
old ones too. The trip keeps its address, so removing a name brings the address back."""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

RADII = (25, 50, 100, 200)  # metres
DEFAULT_RADIUS = 25
MAX_NAME = 60


def _metres(lat: float, lon: float, other_lat: float, other_lon: float) -> float:
    a = sin(radians(other_lat - lat) / 2) ** 2 + cos(radians(lat)) * cos(radians(other_lat)) * sin(radians(other_lon - lon) / 2) ** 2
    return 12_742_000 * asin(sqrt(a))


def rows(conn, vehicle_id: int) -> list:
    return conn.execute("SELECT * FROM place_aliases WHERE vehicle_id = ?", (vehicle_id,)).fetchall()


def match(known: list, lat: float, lon: float):
    """The name whose circle holds the point, the nearest one if several do."""
    near = [(_metres(lat, lon, a["lat"], a["lon"]), a["id"], a) for a in known]
    inside = [n for n in near if n[0] <= n[2]["radius_m"]]
    return min(inside)[2] if inside else None


def ends(conn, trip_ids: list[int]) -> dict:
    """First and last recorded point of each trip: {trip id: {"start": (lat, lon), "end": (lat, lon)}}."""
    found: dict = {}
    for at in range(0, len(trip_ids), 500):
        chunk = trip_ids[at : at + 500]
        marks = ",".join("?" * len(chunk))
        for p in conn.execute(
            "SELECT p.trip_id, p.lat, p.lon FROM (SELECT trip_id, MIN(seq) AS a, MAX(seq) AS b FROM trip_points "
            f"WHERE trip_id IN ({marks}) GROUP BY trip_id) m JOIN trip_points p ON p.trip_id = m.trip_id AND p.seq IN (m.a, m.b) "
            "ORDER BY p.trip_id, p.seq",
            chunk,
        ):
            one = found.setdefault(p["trip_id"], {"start": (p["lat"], p["lon"])})
            one["end"] = (p["lat"], p["lon"])
    return found


def of_trips(conn, vehicle_id: int, trip_ids: list[int]) -> dict:
    """{trip id: {"start": name row or None, "end": ...}} for the trips that have recorded points."""
    known = rows(conn, vehicle_id)
    return {trip_id: {side: match(known, *point) for side, point in sides.items()} for trip_id, sides in ends(conn, trip_ids).items()}


def named(conn, vehicle_id: int, trip_rows: list) -> list[dict]:
    """The trips as dicts with the own names written into start and end (for the exports: the address stays beside the name)."""
    out = [dict(r) for r in trip_rows]
    if not rows(conn, vehicle_id):
        return out
    names = of_trips(conn, vehicle_id, [r["id"] for r in out])
    for r in out:
        for side, column in (("start", "start_place"), ("end", "end_place")):
            own = names.get(r["id"], {}).get(side)
            if own:
                r[column] = f"{own['name']} ({r[column]})" if r[column] else own["name"]
    return out


def save(conn, vehicle_id: int, lat: float, lon: float, name: str, radius: int) -> None:
    """Name the spot; a spot that already has a name is renamed."""
    radius = radius if radius in RADII else DEFAULT_RADIUS
    old = match(rows(conn, vehicle_id), lat, lon)
    if old:
        conn.execute("UPDATE place_aliases SET name = ?, radius_m = ? WHERE id = ?", (name, radius, old["id"]))
    else:
        conn.execute(
            "INSERT INTO place_aliases(vehicle_id, name, lat, lon, radius_m) VALUES(?,?,?,?,?)", (vehicle_id, name, lat, lon, radius)
        )
