"""The list of all own place names of one car (``/v/<car>/trip-places``): rename, change the radius or delete a name in one place. A name is made on the page
of a trip ("Set place alias", ``web.py``); this page is where all of them can be seen and corrected afterwards. Every trip that starts or ends inside the circle of
a name is SHOWN with it (``aliases.py``); deleting a name brings the address back, the trips themselves are never changed."""

from __future__ import annotations

from fastapi import Request

from . import aliases, db, events
from .web import app, form_dict, go, render, vehicle_ctx, vehicle_or_404


@app.get("/v/{vid}/trip-places")
def trip_places(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        names = sorted(aliases.rows(conn, vehicle["id"]), key=lambda r: r["name"].lower())
        return render(request, "trip_places.html", **vehicle_ctx(conn, vehicle, "trips"), places=names, radii=aliases.RADII)


@app.post("/v/{vid}/trip-places/{alias_id}")
async def trip_place_edit(request: Request, vid: int, alias_id: int):
    form = await form_dict(request)
    name = " ".join(str(form.get("name") or "").split())[: aliases.MAX_NAME]
    radius = str(form.get("radius") or "")
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        if name:
            conn.execute(
                "UPDATE place_aliases SET name = ?, radius_m = ? WHERE id = ? AND vehicle_id = ?",
                (
                    name,
                    int(radius) if radius.isdigit() and int(radius) in aliases.RADII else aliases.DEFAULT_RADIUS,
                    alias_id,
                    vehicle["id"],
                ),
            )
    events.changed()  # (the last trip is named with these in Home Assistant)
    return go(request, f"/v/{vid}/trip-places", "saved")


@app.post("/v/{vid}/trip-places/{alias_id}/delete")
async def trip_place_remove(request: Request, vid: int, alias_id: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        conn.execute("DELETE FROM place_aliases WHERE id = ? AND vehicle_id = ?", (alias_id, vehicle["id"]))
    events.changed()
    return go(request, f"/v/{vid}/trip-places", "deleted")
