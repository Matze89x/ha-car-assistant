"""``POST /registration/scan``: a photo or a PDF of a registration certificate (the "Fahrzeugschein") in, the fields of the vehicle pass out (see
registration.py). The picture is never stored and nothing leaves this server. The route belongs to no car: the form that adds a car uses it too.

``POST /registration/scan/job`` + ``GET /registration/scan/job/{id}``: the same reading as a short-lived job (scanjobs.py) - the POST answers at once with an id,
the page asks for the phase, the seconds and the fields found so far, and shows them while the rest is still read. The page uses this one; the synchronous route
above stays as it was."""

from __future__ import annotations

import asyncio

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

from . import auth_web, db, receipt, registration, scanjobs
from .bodylimit import read_limited
from .web import app

NO_STORE = {"Cache-Control": "no-store"}


@app.post("/registration/scan")
async def registration_scan(request: Request):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    data = await read_limited(request, registration.MAX_BYTES)  # counted while it arrives: a streamed body has no Content-Length
    try:
        result = await asyncio.to_thread(registration.scan_file, data)  # a photo or a PDF
    except ValueError:
        raise HTTPException(400, "not a photo") from None
    return JSONResponse(result, headers=NO_STORE)


def person_of(request: Request):
    """Whose scans these are: the signed-in person, ``None`` for an installation without accounts (the jobs of every kind - see receipt_web - belong to one)."""
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
    return me["id"] if me else None


@app.post("/registration/scan/job")
async def registration_scan_job(request: Request):
    if not receipt.available():
        raise HTTPException(501, "text recognition is not installed")
    data = await read_limited(request, registration.MAX_BYTES)
    try:
        key = scanjobs.start(person_of(request), data, registration.scan_file)
    except scanjobs.Busy:
        raise HTTPException(429, "a scan is still running") from None
    return JSONResponse({"id": key, "phase": "reading", "elapsed": 0.0}, status_code=202, headers=NO_STORE)


@app.get("/registration/scan/job/{job_id}")
def registration_scan_job_state(request: Request, job_id: str):
    job = scanjobs.get(person_of(request), job_id)
    if job is None:
        raise HTTPException(404, "no such scan")
    return JSONResponse(job, headers=NO_STORE)
