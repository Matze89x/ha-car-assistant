"""'Just have a look': a demo car from the standard source, run through a plugin like a real connected car.

Pressing the button asks once (it goes online), then: read the standard source, fetch the demo car's backup, restore it, install the demo plugin from
the source, switch it on - the scenario player (simulator.py) then reports to the car every 5 seconds through the normal interface.
Switch the plugin off (*Start / Stop* on its card) and the car stands still.
"""

from __future__ import annotations

from fastapi import Request
from starlette.concurrency import run_in_threadpool

from . import addons, db, events, sources, tripnames, vehiclebackup
from .connectors_web import _may_manage
from .web import app, form_dict, go, render

DEMOS = {"combustion": "demo-diesel", "electric": "demo-electric", "hybrid": "demo-hybrid"}


@app.post("/vehicles/demo")
async def vehicle_demo(request: Request):
    """Ask first: this reads the standard source on GitHub (nothing goes online without the user's yes)."""
    form = await form_dict(request)
    kind = form.get("kind") if form.get("kind") in DEMOS else "combustion"
    with db.tx() as conn:
        if not sources.demo_offered(conn):
            return go(request, "/vehicles/new", "err.demo_missing")
    return render(request, "demo_consent.html", kind=kind, nav="vehicles")


@app.post("/vehicles/demo/load")
async def vehicle_demo_load(request: Request):
    if not _may_manage(request):
        return go(request, "/vehicles/new", "acct.need_admin")
    form = await form_dict(request)
    kind = form.get("kind") if form.get("kind") in DEMOS else "combustion"
    return await run_in_threadpool(_load_demo, request, kind)  # (in a thread: the source is read over the network and the car is restored)


def _newer(offered: bytes, brought: bytes | None) -> bytes:
    """The demo car this version of the app brings when it was made after the one the source offers (the source is updated by hand and may be behind)."""
    if brought is None:
        return offered
    try:
        made = [str(vehiclebackup.load(raw)[0].get("created") or "") for raw in (offered, brought)]
    except vehiclebackup.VehicleBackupError:
        return offered
    return brought if made[1] > made[0] else offered


def _load_demo(request: Request, kind: str):
    pkg = DEMOS[kind]
    with db.tx() as conn:
        if not sources.demo_offered(conn):  # the standard source was removed: no connection, no demo
            return go(request, "/vehicles/new", "err.demo_missing")
        sid = conn.execute("SELECT id FROM sources WHERE url = ?", (sources.DEFAULT_URL,)).fetchone()["id"]
    try:
        with db.tx() as conn:
            error = sources.refresh(conn, sid)
        if error:
            return go(request, "/vehicles/new", error)
        with db.tx() as conn:
            # the car from the source; a demo car this version of the app brings that the source does not list (yet) comes from the app itself
            listed = sources.package(conn, sid, "vehicle", pkg) is not None
            brought = sources.bundled_vehicle(pkg)
            raw = _newer(sources.fetch_vehicle(conn, sid, pkg), brought) if listed else brought
        if raw is None:
            return go(request, "/vehicles/new", "err.demo_missing")
        # the car (an existing one with this identity is simply opened), then its plugin from the source, switched on
        with db.tx() as conn:
            data, zf = vehiclebackup.read(raw)
            zf.close()
            existing = vehiclebackup.find_existing(conn, data)
            if existing:
                vid = existing["id"]
            else:
                before = tripnames.listed_drivers(conn)
                vid = vehiclebackup.restore(conn, raw, offered=True)
                tripnames.note_brought(conn, vid, before)  # (its made-up drivers do not stay behind when it is deleted)
            waiting = [a for a in addons.list_for(conn, vid) if a["missing"] and a["need"]["state"] == "offer"]
        for a in waiting:
            with db.tx() as conn:
                manifest = sources.fetch_manifest(conn, a["need"]["source_id"], a["kind"], a["addon_id"])
            with db.tx() as conn:
                row_id = addons.add(conn, vid, manifest, a["need"]["source_id"])
                addons.set_active(conn, addons.get(conn, vid, row_id), True)  # the demo is meant to run: no extra step here
    except (sources.SourceError, vehiclebackup.VehicleBackupError, addons.AddonError) as exc:
        return go(request, "/vehicles/new", getattr(exc, "key", None) or str(exc))
    events.changed()
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()["slug"]
    return go(request, f"/v/{slug}", "demo_ready")
