"""The page *Map* (``/v/<id>/map``): the car and - when the person allows it in the browser - their own position on a full-area map, a search
for a destination and the way to send it on: to the plugin of the car (when it offers ``navigate``) or to a navigation service. See navproviders.py."""

from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from . import aliases, auth_web, citydb, config, db, i18n, modules, navproviders, places, rights, routes, status, units
from .web import app, render, vehicle_ctx, vehicle_or_404

SEARCH = {
    "google": "https://www.google.com/maps/search/?api=1&query={q}",
    "apple": "https://maps.apple.com/?q={q}",
    "waze": "https://waze.com/ul?q={q}&navigate=yes",
    "bing": "https://www.bing.com/maps?q={q}",
    "osm": "https://www.openstreetmap.org/search?query={q}",
}


def _providers(conn, vid: int, user_id: int | None = None) -> tuple[list[dict], str]:
    rows, first = navproviders.options(conn, vid, user_id)  # the app of THIS person is chosen at first
    out = []
    for r in rows:
        if r["plugin"]:
            if not rights.limited_now():  # (the server takes such a route from administrators only)
                out.append({"key": r["key"], "name": r["name"], "plugin": True})
        else:
            out.append(
                {
                    "key": r["key"],
                    "name": r["name"],
                    "plugin": False,
                    "url": navproviders.BY_KEY[r["key"]][1],
                    "search": SEARCH.get(r["key"], ""),
                }
            )
    if first not in {r["key"] for r in out}:  # (the car's own system was left out above)
        first = out[0]["key"] if out else ""
    return out, first


@app.get("/v/{vid}/map")
def map_page(request: Request, vid: int):
    t = i18n.translator(config.language())
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        live = status.rows(conn, vid)
        place = status.location(live, t)
        tiles_on = status.map_tiles_enabled(conn)
        me = auth_web._acting_user(request, conn)
        providers, first = _providers(conn, vid, me["id"] if me else None)
        ctx = vehicle_ctx(conn, vehicle, "map")
    return render(
        request, "map_page.html", **ctx, place=place, map_tiles=tiles_on, providers=providers, provider_first=first, map_page=True
    )


@app.get("/v/{vid}/map/car.json")
def map_car(vid: int):
    """The position of the car now (the map asks every 20 seconds while it is open)."""
    t = i18n.translator(config.language())
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        place = status.location(status.rows(conn, vid), t)
    if place is None:
        return JSONResponse({"lat": None}, headers={"Cache-Control": "no-store"})
    return JSONResponse(
        {"lat": float(place["lat"]), "lon": float(place["lon"]), "title": place["title"]}, headers={"Cache-Control": "no-store"}
    )


@app.get("/v/{vid}/map/search")
def map_search(vid: int, q: str = "", bbox: str = ""):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if not status.map_tiles_enabled(conn):
            raise HTTPException(404)
    area = None
    try:
        parts = [float(x) for x in bbox.split(",")]
        if len(parts) == 4 and -90 <= parts[0] <= parts[2] <= 90 and -180 <= parts[1] <= parts[3] <= 180:
            area = (parts[0], parts[1], parts[2], parts[3])
    except ValueError:
        area = None
    results = places.search(q, config.language(), area)
    if results is None:
        raise HTTPException(502, "search service did not answer")
    return JSONResponse({"results": results}, headers={"Cache-Control": "no-store"})


VISITED_TRIPS = 1000  # the newest trips are looked at
VISITED_MAX = 300  # the most used spots that are handed to the page


def _visited(conn, vid: int) -> list[dict]:
    """The streets and places of the recorded trips: ``[{name, address, lat, lon}]``, the most visited first. Only a drive with a route says where a
    name is; a place that is still only coordinates has no name to type."""
    trips = conn.execute(
        "SELECT id, start_place, start_street, end_place, end_street FROM trips WHERE vehicle_id = ? ORDER BY date DESC, start_time DESC, id DESC LIMIT ?",
        (vid, VISITED_TRIPS),
    ).fetchall()
    recorded = routes.has_points(conn, [t["id"] for t in trips])
    spots: dict[tuple[str, str], dict] = {}
    for t in trips:  # newest first: a spot is where it was the last time
        if t["id"] not in recorded:
            continue
        for side in ("start", "end"):
            place = (t[f"{side}_place"] or "").strip()
            if places.COORD.match(place):
                place = ""
            street = (t[f"{side}_street"] or "").strip()
            for name, address in ((street, place), (place, "")):
                if not name:
                    continue
                key = (citydb.fold(name), citydb.fold(address))
                spot = spots.setdefault(key, {"name": name, "address": address, "trip": t["id"], "side": side, "visits": 0})
                spot["visits"] += 1
    top = sorted(spots.values(), key=lambda s: -s["visits"])[:VISITED_MAX]  # (stable: of two equally used ones the newer)
    ends = aliases.ends(conn, sorted({s["trip"] for s in top}))
    return [
        {"name": s["name"], "address": s["address"], "lat": ends[s["trip"]][s["side"]][0], "lon": ends[s["trip"]][s["side"]][1]}
        for s in top
        if s["trip"] in ends
    ]


def _map_open(conn, vid: int):
    """The car, when its map is switched on - else 404 (like the search)."""
    vehicle = vehicle_or_404(conn, vid)
    if not status.map_tiles_enabled(conn):
        raise HTTPException(404)
    return vehicle


@app.get("/v/{vid}/map/places.json")
def map_places(vid: int):
    """What the search suggests from the car's own data: its own place names and, while the trip log is on for the car, the places it was at.
    The page asks once and filters in the browser."""
    with db.tx() as conn:
        _map_open(conn, vid)
        own = [{"name": a["name"], "lat": a["lat"], "lon": a["lon"]} for a in aliases.rows(conn, vid)]
        visited = _visited(conn, vid) if modules.is_enabled(conn, "trips", vid) else []
    return JSONResponse(
        {"own": sorted(own, key=lambda a: citydb.fold(a["name"])), "visited": visited}, headers={"Cache-Control": "no-store"}
    )


@app.get("/v/{vid}/map/suggest")
def map_suggest(vid: int, q: str = "", lat: float | None = None, lon: float | None = None):
    """Towns for the text typed so far, from the list that comes with the app: nothing goes online (that is ``/map/search``, only when sent)."""
    with db.tx() as conn:
        vehicle = _map_open(conn, vid)
        unit = units.of(vehicle)
    near = (lat, lon) if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180 else None
    towns = citydb.search(q[:120], near, config.language())
    for town in towns:
        km = town.pop("km")
        town["distance"] = unit.dist_str(km) if km is not None and km >= 1 else ""
    return JSONResponse({"towns": towns}, headers={"Cache-Control": "no-store"})


@app.post("/v/{vid}/map/send")
async def map_send(request: Request, vid: int):
    """A destination to the plugin of the car. Body: ``{key, lat, lon, name, address}``; answer ``{ok, message}``."""
    try:
        body = await request.json()
        lat, lon = float(body["lat"]), float(body["lon"])
        key = str(body["key"])
    except (ValueError, KeyError, TypeError):
        raise HTTPException(400, "bad request") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or not key.startswith(navproviders.PLUGIN):
        raise HTTPException(400, "bad request")

    def work() -> tuple[bool, str]:  # (it calls the service of a plugin: not on the event loop)
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            who = auth_web._acting_user(request, conn)
            return navproviders.send(
                conn, vid, key, lat, lon, str(body.get("name") or ""), str(body.get("address") or ""), str(who["id"]) if who else "ha"
            )

    ok, message = await run_in_threadpool(work)
    return JSONResponse({"ok": ok, "message": message}, headers={"Cache-Control": "no-store"})
