"""Routes of the calendar export: ONE appointment, the open appointments of a car or of every car as a file, and the calendar to subscribe to (a secret
address, no sign-in: see calendar_feed.py) with the switch of it in Settings -> System. The pages that offer these links show them only while the function
*Appointments* is on (the middleware answers 404 for the addresses of a function that is off)."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import Response

from . import calendar_feed, calendar_ics, db, modules, slugs
from .web import app, form_dict, go, vehicle_or_404

SAFE = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}


def _file(data: bytes, name: str) -> Response:
    return Response(data, media_type=calendar_ics.MEDIA_TYPE, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/calendar.ics")
def calendar_all():
    with db.tx() as conn:
        data = calendar_ics.build(conn)
    return _file(data, "car-assistant.ics")


@app.get("/v/{vid}/calendar.ics")
def calendar_vehicle(vid: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        data = calendar_ics.build(conn, vid)
    return _file(data, f"vehicle-{vid}.ics")


@app.get("/v/{vid}/e/appointments/{row_id}/calendar.ics")
def calendar_appointment(vid: int, row_id: int):
    """One appointment with everything the app knows about it: opened on a phone or a computer, the calendar app offers to add it."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        found = calendar_ics.one(conn, vid, row_id)
    if found is None:
        return Response("Not found.", status_code=404, headers=SAFE)
    return _file(*found)


# ------------------------------------------------------------------ the calendar to subscribe to


def _feed(token: str, slug: str | None) -> Response:
    """Everything that is not right - the calendar is off, the secret is wrong, the car is unknown, archived or has the function off - answers the same plain 404."""
    gone = Response("Not found.", status_code=404, headers=SAFE)
    with db.tx() as conn:
        if not calendar_feed.valid(conn, token):
            return gone
        vid = None
        if slug is not None:
            vid = slugs.id_for(conn, slug)
            car = conn.execute("SELECT archived FROM vehicles WHERE id = ?", (vid,)).fetchone() if vid else None
            if car is None or car["archived"] or not modules.is_enabled(conn, "appointments", vid):
                return gone
        data = calendar_ics.build(conn, vid, feed=True)
    return Response(
        data, media_type=calendar_ics.MEDIA_TYPE, headers={"Content-Disposition": 'inline; filename="car-assistant.ics"', **SAFE}
    )


@app.api_route("/calendar/{token}.ics", methods=["GET", "HEAD"])  # (a calendar app may ask with HEAD first)
def feed_all(token: str):
    return _feed(token, None)


@app.api_route("/calendar/{token}/{slug}.ics", methods=["GET", "HEAD"])
def feed_car(token: str, slug: str):
    return _feed(token, slug)


# ------------------------------------------------------------------ Settings -> System (administrators only: auth_web.ADMIN_ONLY)


@app.post("/settings/calendar-feed")
async def settings_calendar_feed(request: Request):
    """The switch: on makes the secret address (the one that is already there stays), off ends it for good."""
    form = await form_dict(request)
    with db.tx() as conn:
        calendar_feed.switch(conn, bool(form.get("enabled")))
    return go(request, "/settings/system#calendar", "saved")


@app.post("/settings/calendar-feed/renew")
async def settings_calendar_feed_renew(request: Request):
    """A new secret: every calendar that subscribed with the old address stops getting appointments."""
    with db.tx() as conn:
        if calendar_feed.enabled(conn):
            calendar_feed.renew(conn)
    return go(request, "/settings/system#calendar", "saved")
