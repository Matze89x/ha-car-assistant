"""``POST /v/<id>/fuel/scan``: a photo of a fuel receipt in, the fields of a refuel out (see receipt.py). The photo is never stored.

``POST /v/<id>/fuel/scan/job`` + ``GET /v/<id>/fuel/scan/job/<job>``: the same reading as a short-lived job (scanjobs.py, kind ``receipt``) - the POST answers at
once with an id, the page asks for the phase, the seconds and the fields found so far (as the form wants them: in the units shown) and shows them while the
rest is still read. The page uses this one; the synchronous route stays as it was."""

from __future__ import annotations

import asyncio
import itertools
import re

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from . import db, odometer_scan, receipt, scanjobs, summary, units
from .bodylimit import read_limited
from .registration_web import person_of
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


def _form_fields(result: dict, vehicle, base: str, last_km: int | None) -> dict:
    """What the form of this car gets out of a reading (a partial one too): the numbers in the units shown, and the fuel kind of a gas receipt."""
    out = shown(result, units.of(vehicle), base, last_km)
    if vehicle["fuel2_type"] == "lpg" and re.search(r"autogas|\blpg\b", result["notes"] or "", re.I):
        out["fuel_kind"] = "second"  # the receipt says gas and the car has gas as its second fuel: the fill-up is one of that
    return out


def _context(request: Request, vid: int):
    """The car, the unit its fuel is counted in (a car with two energies: the receipt of the tab that is open - kWh or litres) and its last odometer."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        base = unit_for(
            vehicle["fuel2_type"] if request.query_params.get("kind") == "second" and vehicle["fuel2_type"] else vehicle["fuel_type"]
        )
        last_km = summary.current_odometer(conn, vid)
    return vehicle, base, last_km


@app.post("/v/{vid}/fuel/scan")
async def fuel_scan(request: Request, vid: int):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    vehicle, base, last_km = _context(request, vid)
    data = await read_limited(request, receipt.MAX_BYTES)  # counted while it arrives: a streamed body has no Content-Length
    try:
        result = await asyncio.to_thread(receipt.scan_file, data)  # a photo or a PDF
    except ValueError:
        raise HTTPException(400, "not a photo") from None
    return JSONResponse(_form_fields(result, vehicle, base, last_km), headers={"Cache-Control": "no-store"})


@app.post("/v/{vid}/fuel/scan/job")
async def fuel_scan_job(request: Request, vid: int):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    vehicle, base, last_km = _context(request, vid)
    data = await read_limited(request, receipt.MAX_BYTES)

    def work(photo: bytes, progress) -> dict:
        readings = 0

        def partial(phase: str, result: dict) -> None:
            nonlocal readings
            readings += 1
            progress(phase, {"result": _form_fields(result, vehicle, base, last_km), "found": result["found"], "readings": readings})

        final = receipt.scan_file(photo, progress=partial)
        out = _form_fields(final, vehicle, base, last_km)
        return {"result": out, "found": out["found"], "readings": max(readings, 1)}

    try:
        key = scanjobs.start(person_of(request), data, work, kind="receipt")
    except scanjobs.Busy:
        raise HTTPException(429, "a scan is still running") from None
    return JSONResponse({"id": key, "phase": "reading", "elapsed": 0.0}, status_code=202, headers={"Cache-Control": "no-store"})


@app.get("/v/{vid}/fuel/scan/job/{job_id}")
def fuel_scan_job_state(request: Request, vid: int, job_id: str):
    job = scanjobs.get(person_of(request), job_id, "receipt")
    if job is None:
        raise HTTPException(404, "no such scan")
    return JSONResponse(job, headers={"Cache-Control": "no-store"})


async def _read_odometer(request: Request, last: int | None) -> JSONResponse:
    """The body of the request is the photo; the answer is the number on it, and whether it fits the last reading (if there is one)."""
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    data = await read_limited(request, receipt.MAX_BYTES)  # counted while it arrives: a streamed body has no Content-Length
    try:
        result = await asyncio.to_thread(odometer_scan.read, data, last, unit=units.of().dist_unit)
    except ValueError:
        raise HTTPException(400, "not a photo") from None
    return JSONResponse(_odometer_answer(result, last), headers={"Cache-Control": "no-store"})


MAX_CHOICES = 4  # of the likely numbers of an unsure reading, the page offers this many to tap


def _odometer_answer(result: dict, last: int | None) -> dict:
    """What the page gets of a reading (odometer_scan.read), every number in the unit shown. An unsure one - no ``value`` - also carries ``candidates``, the
    likely numbers that fit this car (best first): the person taps the right one. When the photo showed the OTHER unit, the number was converted and the page
    says both: ``photo`` = ``{"value", "unit"}`` for ``odometer``, ``candidates_photo`` the same beside every candidate (null: not converted). Each of the
    three keys is absent when it has nothing to say."""
    out = {"odometer": str(result["value"]) if result["value"] is not None else "", "plausible": result["plausible"], "last": last}
    if result["value"] is not None:
        if result.get("photo"):
            out["photo"] = result["photo"]
        return out
    stands = result.get("candidates_photo") or itertools.repeat(None)
    pairs = zip(result.get("candidates") or [], stands, strict=False)
    choices = [(n, photo) for n, photo in pairs if odometer_scan.plausible(n, last)][:MAX_CHOICES]
    if choices:
        out["candidates"] = [n for n, _photo in choices]
        if any(photo for _n, photo in choices):
            out["candidates_photo"] = [photo for _n, photo in choices]
    return out


async def _odometer_job(request: Request, last: int | None) -> JSONResponse:
    """The same reading as a short-lived job (scanjobs.py, kind ``odometer``): the answer of the POST is the id, the page asks for the phase."""
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    data = await read_limited(request, receipt.MAX_BYTES)
    unit = units.of().dist_unit  # the setting decides: a number is taken in this unit unless the photo shows the other one

    def work(photo: bytes, progress) -> dict:
        views = 0

        def partial(phase: str, _info: dict) -> None:
            nonlocal views
            views += 1
            progress(phase, {"readings": views})

        out = _odometer_answer(odometer_scan.read(photo, last, progress=partial, unit=unit), last)
        return {"result": out, "found": ["odometer"] if out["odometer"] else [], "readings": max(views, 1)}

    try:
        key = scanjobs.start(person_of(request), data, work, kind="odometer")
    except scanjobs.Busy:
        raise HTTPException(429, "a scan is still running") from None
    return JSONResponse({"id": key, "phase": "reading", "elapsed": 0.0}, status_code=202, headers={"Cache-Control": "no-store"})


def _odometer_state(request: Request, job_id: str) -> JSONResponse:
    job = scanjobs.get(person_of(request), job_id, "odometer")
    if job is None:
        raise HTTPException(404, "no such scan")
    return JSONResponse(job, headers={"Cache-Control": "no-store"})


def _last_shown(vid: int) -> int | None:
    """The last reading of a car, in the unit its owner sees (what the photo is compared with)."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        last_km = summary.current_odometer(conn, vid)
    return round(units.of(vehicle).d(last_km)) if last_km is not None else None


@app.post("/v/{vid}/odometer/scan")
async def odometer_scan_route(request: Request, vid: int):
    """A photo of the odometer in, the number on it out (in the unit the car is shown in). The photo is never stored."""
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    return await _read_odometer(request, _last_shown(vid))


@app.post("/odometer/scan")
async def odometer_scan_new_car(request: Request):
    """The same for a car that is not there yet (the form that adds a car): no last reading to compare with, so any number that can be an odometer fits."""
    return await _read_odometer(request, None)


@app.post("/v/{vid}/odometer/scan/job")
async def odometer_scan_job(request: Request, vid: int):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    return await _odometer_job(request, _last_shown(vid))


@app.get("/v/{vid}/odometer/scan/job/{job_id}")
def odometer_scan_job_state(request: Request, vid: int, job_id: str):
    return _odometer_state(request, job_id)


@app.post("/odometer/scan/job")
async def odometer_scan_new_car_job(request: Request):
    return await _odometer_job(request, None)


@app.get("/odometer/scan/job/{job_id}")
def odometer_scan_new_car_job_state(request: Request, job_id: str):
    return _odometer_state(request, job_id)
