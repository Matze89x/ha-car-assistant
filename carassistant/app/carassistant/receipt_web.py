"""``POST /v/<id>/fuel/scan``: a photo of a fuel receipt in, the fields of a refuel out (see receipt.py). The photo is never stored."""

from __future__ import annotations

import asyncio
import re

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from . import db, odometer_scan, receipt, summary, units
from .bodylimit import read_limited
from .web import app, unit_for, vehicle_or_404


def shown(result: dict, u: units.Units, base: str, last_km: int | None = None) -> dict:
    """The numbers of a receipt (litres, price per litre, the odometer) in the units this app shows, as text for the form fields. An odometer
    on the receipt is only offered when it fits the last reading of the car (not below it, not impossibly far above)."""
    out = {
        "found": result["found"],
        "checked": result["checked"],
        "derived": result["derived"],
        "station": result["station"],
        "station_ok": result.get(
            "station_ok", True
        ),  # False: only a part of the station could be read - the person is asked to complete it
        "notes": result["notes"],
        "date": result["date"],
    }
    amount = u.v(result["amount"], base) if result["amount"] is not None else None
    price = u.price_vol(result["price_per_unit"], base) if result["price_per_unit"] is not None else None
    out["amount"] = f"{amount:.2f}" if amount is not None else ""
    out["price_per_unit"] = f"{price:.3f}" if price is not None else ""
    out["price_total"] = f"{result['price_total']:.2f}" if result["price_total"] is not None else ""
    km = result.get("odometer")
    if km and odometer_scan.plausible(km, last_km):
        out["odometer_km"] = str(round(u.d(km)))
    else:
        out["found"] = [k for k in out["found"] if k != "odometer"]
    return out


@app.post("/v/{vid}/fuel/scan")
async def fuel_scan(request: Request, vid: int):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        base = unit_for(
            vehicle["fuel2_type"] if request.query_params.get("kind") == "second" and vehicle["fuel2_type"] else vehicle["fuel_type"]
        )
        last_km = summary.current_odometer(conn, vid)  # (a car with two energies: the receipt of the tab that is open - kWh or litres)
    data = await read_limited(request, receipt.MAX_BYTES)  # counted while it arrives: a streamed body has no Content-Length
    try:
        result = await asyncio.to_thread(receipt.scan_file, data)  # a photo or a PDF
    except ValueError:
        raise HTTPException(400, "not a photo") from None
    out = shown(result, units.of(vehicle), base, last_km)
    if vehicle["fuel2_type"] == "lpg" and re.search(r"autogas|\blpg\b", result["notes"] or "", re.I):
        out["fuel_kind"] = "second"  # the receipt says gas and the car has gas as its second fuel: the fill-up is one of that
    return JSONResponse(out, headers={"Cache-Control": "no-store"})


async def _read_odometer(request: Request, last: int | None) -> JSONResponse:
    """The body of the request is the photo; the answer is the number on it, and whether it fits the last reading (if there is one)."""
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    data = await read_limited(request, receipt.MAX_BYTES)  # counted while it arrives: a streamed body has no Content-Length
    try:
        result = await asyncio.to_thread(odometer_scan.read, data, last)
    except ValueError:
        raise HTTPException(400, "not a photo") from None
    return JSONResponse(
        {"odometer": str(result["value"]) if result["value"] is not None else "", "plausible": result["plausible"], "last": last},
        headers={"Cache-Control": "no-store"},
    )


@app.post("/v/{vid}/odometer/scan")
async def odometer_scan_route(request: Request, vid: int):
    """A photo of the odometer in, the number on it out (in the unit the car is shown in). The photo is never stored."""
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        last_km = summary.current_odometer(conn, vid)
    u = units.of(vehicle)
    return await _read_odometer(request, round(u.d(last_km)) if last_km is not None else None)


@app.post("/odometer/scan")
async def odometer_scan_new_car(request: Request):
    """The same for a car that is not there yet (the form that adds a car): no last reading to compare with, so any number that can be an odometer fits."""
    return await _read_odometer(request, None)
