"""The invoices part of the fixed-costs tab: upload or photograph an invoice, check what was read from it, save it as a cost (see invoice.py and invoice_book.py).

An invoice is a document of the category ``invoice``: the file lives where the other documents live. What the reading found is kept next to it. A paper goes
through three steps, each a page of its own - 1. *What was read?* (everything the reading found, to look at: ``invoice_page``), 2. *In which category should
it be saved?* (``invoice_category``), 3. the ordinary form of a service, parts, modification, fixed cost or refuel entry with ALL its fields, filled in as far as
the paper said (``web.entity_page``); the save of that form deletes the paper (it was only read). Every step has Cancel at the left, which asks and then throws
the paper away (``invoice_delete``), and Next (at the end Save) at the right.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import quote, unquote

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from . import bodylimit, config, db, docfiles, entities, filestore, i18n, invoice, invoice_book, receipt, scanjobs
from .bodylimit import read_limited
from .registration_web import person_of
from .web import DOC_EXT, MAX_DOC, _doc_path, app, clean_filename, form_dict, go, render, unit_for, vehicle_ctx, vehicle_or_404

ALLOWED = (".pdf", *invoice.IMAGE_EXT, ".txt")  # what can be an invoice: a PDF, a photo or scan, a text
MAX_FILES = 10  # one upload
READ_BUDGET = 60  # seconds of reading in one upload; what is left over is read when its page is opened


def _store_reading(conn, vid: int, doc_id: int, result: dict) -> None:
    """What the reading found, kept with the document: the total, the date, the sender as the title (while the title is still the file name)."""
    doc = invoice_book.document(conn, vid, doc_id)
    if doc is None:
        return
    title = doc["title"]
    if result.get("vendor") and title == doc["filename"]:
        title = " ".join(x for x in (result["vendor"], result.get("number")) if x)[:120]
    conn.execute(
        "UPDATE documents SET extract = ?, amount = ?, doc_date = COALESCE(doc_date, ?), title = ? WHERE id = ?",
        (json.dumps(result, ensure_ascii=False), result.get("amount"), result.get("date"), title, doc_id),
    )


async def _read(vid: int, doc_id: int) -> dict | None:
    """Read the file of an invoice (in a thread: text recognition takes seconds) and keep what was found."""
    with db.tx() as conn:
        doc = invoice_book.document(conn, vid, doc_id)
        if doc is None:
            return None
        path, filename = _doc_path(vid, doc), doc["filename"]
    data = path.read_bytes() if path.is_file() else b""
    result = await asyncio.to_thread(invoice.read, data, filename) if data else {**invoice.parse(""), "how": ""}
    with db.tx() as conn:
        _store_reading(conn, vid, doc_id, result)
    return result


def _ctx(conn, vehicle) -> dict:
    from .nav_web import section_tabs

    # the invoices are part of the tab of the fixed costs
    tabs = section_tabs(conn, vehicle["id"], "fixed", i18n.translator(config.language()))
    return {**vehicle_ctx(conn, vehicle, "report"), "section_tabs": tabs, "ocr": receipt.available()}


@app.get("/v/{vid}/invoices")
def invoices_page(request: Request, vid: int):
    """There is no list of papers: an open one waits on the page of the fixed costs, a booked one is gone (it was only read). An old address ends up there."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    return go(request, f"/v/{vid}/fixed")


@app.post("/v/{vid}/invoices")
async def invoices_upload(request: Request, vid: int):
    form = await request.form()
    uploads = [u for u in form.getlist("file") if getattr(u, "filename", "")][:MAX_FILES]
    if not uploads:
        return go(request, f"/v/{vid}/invoices", "err.required")
    deadline = time.monotonic() + READ_BUDGET
    last, made, again, refused = None, 0, 0, 0
    for upload in uploads:
        filename = clean_filename(upload.filename)
        ext = Path(filename).suffix.lower()
        data = await upload.read(MAX_DOC + 1)
        if ext not in ALLOWED or len(data) > MAX_DOC or not data:
            refused += 1
            continue
        sha = hashlib.sha256(data).hexdigest()
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            same = conn.execute(
                "SELECT id FROM documents WHERE vehicle_id = ? AND category = 'invoice' AND sha256 = ?", (vid, sha)
            ).fetchone()
            if same:  # the same file again: nothing is stored twice
                last, again = same["id"], again + 1
                continue
            try:
                doc_id = docfiles.add(conn, vid, filename, data, category="invoice", title=filename, mime=DOC_EXT.get(ext))
            except filestore.FileError as error:  # no room on the disk
                return go(request, f"/v/{vid}/invoices", error.key)
        last, made = doc_id, made + 1
        if time.monotonic() < deadline:
            result = await asyncio.to_thread(invoice.read, data, filename)
            with db.tx() as conn:
                _store_reading(conn, vid, doc_id, result)
    if not made and not again:
        return go(request, f"/v/{vid}/invoices", "err.file_type")
    if len(uploads) == 1 and last:
        return go(request, f"/v/{vid}/invoices/{last}", "inv_again" if again else None)
    return go(request, f"/v/{vid}/fixed", "inv_many" if not refused else "inv_some")


@app.post("/v/{vid}/invoices/scan/job")
async def invoices_scan_job(request: Request, vid: int):
    """One paper as a short-lived job (scanjobs.py, kind ``invoice``): the file is the body of the request (the name in ``X-File-Name``, written as a URL part), it is
    stored at once - the same way as by the upload of a form - and read in the job; the page asks for the phase and, when it is done, goes on to the page of the
    paper (``result.go``). The upload of a form stays as it was (a file over what a raw body may be, a browser without scripts)."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    filename = clean_filename(unquote(request.headers.get("x-file-name", "")))
    ext = Path(filename).suffix.lower()
    data = await read_limited(request, min(MAX_DOC, bodylimit.MAX_RAW))
    if ext not in ALLOWED or not data:
        raise HTTPException(415, "not an invoice file")
    sha = hashlib.sha256(data).hexdigest()
    with db.tx() as conn:
        same = conn.execute("SELECT id FROM documents WHERE vehicle_id = ? AND category = 'invoice' AND sha256 = ?", (vid, sha)).fetchone()
        try:
            doc_id = (
                same["id"] if same else docfiles.add(conn, vid, filename, data, category="invoice", title=filename, mime=DOC_EXT.get(ext))
            )
        except filestore.FileError as error:  # no room on the disk
            raise HTTPException(507, error.key) from None
    go_to = go(request, f"/v/{vid}/invoices/{doc_id}", "inv_again" if same else None).headers["location"]

    def work(photo: bytes, progress) -> dict:
        readings = 0
        if not same:

            def partial(phase: str, _info: dict) -> None:
                nonlocal readings
                readings += 1
                progress(phase, {"readings": readings})

            result = invoice.read(photo, filename, progress=partial)
            with db.tx() as conn:
                _store_reading(conn, vid, doc_id, result)
        else:
            result = {"found": []}
        return {"result": {"doc": doc_id, "go": go_to, "again": bool(same)}, "found": result["found"], "readings": max(readings, 1)}

    try:
        key = scanjobs.start(person_of(request), data, work, kind="invoice")
    except scanjobs.Busy:
        raise HTTPException(429, "a scan is still running") from None
    return JSONResponse({"id": key, "phase": "reading", "elapsed": 0.0}, status_code=202, headers={"Cache-Control": "no-store"})


@app.get("/v/{vid}/invoices/scan/job/{job_id}")
def invoices_scan_job_state(request: Request, vid: int, job_id: str):
    job = scanjobs.get(person_of(request), job_id, "invoice")
    if job is None:
        raise HTTPException(404, "no such scan")
    return JSONResponse(job, headers={"Cache-Control": "no-store"})


async def _unread(vid: int, doc_id: int) -> None:
    """A paper that was uploaded on the Documents page, or whose reading did not fit into the time of the upload, is read when its page is opened."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        doc = invoice_book.document(conn, vid, doc_id)
        if doc is None:
            raise HTTPException(404)
        unread = doc["extract"] is None
    if unread:
        await _read(vid, doc_id)


@app.get("/v/{vid}/invoices/{doc_id}")
async def invoice_page(request: Request, vid: int, doc_id: int):
    """The first step: what was read - everything the reading found, to look at. There is nothing to type here: the fields to check and change are the ones of the
    form in the third step."""
    await _unread(vid, doc_id)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        doc = invoice_book.document(conn, vid, doc_id)
        return render(
            request,
            "invoice.html",
            **_ctx(conn, vehicle),
            doc=doc,
            ex=invoice_book.extract_of(doc),
            unit=unit_for(vehicle["fuel_type"]),  # (the unit of the litres or kWh of a refuel that was read)
            booked=invoice_book.booked(conn, vid, [doc]).get(doc_id),
            is_image=Path(doc["filename"]).suffix.lower() in invoice.IMAGE_EXT,
            has_file=_doc_path(vid, doc).is_file(),
        )


@app.get("/v/{vid}/invoices/{doc_id}/category")
async def invoice_category(request: Request, vid: int, doc_id: int):
    """The second step: in which category the paper is saved - one place out of the entries and the fixed costs, the one its words point to is marked."""
    await _unread(vid, doc_id)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        doc = invoice_book.document(conn, vid, doc_id)
        cats = invoice_book.categories(conn, vid, invoice_book.extract_of(doc))
        asked = request.query_params.get("pick", "")  # (coming back from the third step: the choice made there stays)
        return render(
            request,
            "invoice_category.html",
            **_ctx(conn, vehicle),
            doc=doc,
            cats=cats,
            chosen=asked if invoice_book.choice_of(conn, vid, asked) else cats["suggested"],
            back_to=f"/v/{vid}/invoices/{doc_id}",
        )


@app.post("/v/{vid}/invoices/{doc_id}/category")
async def invoice_category_chosen(request: Request, vid: int, doc_id: int):
    """The second step is passed: the form of that entry opens, filled in from the paper (``web.entity_page``)."""
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if invoice_book.document(conn, vid, doc_id) is None:
            raise HTTPException(404)
        got = invoice_book.choice_of(conn, vid, form.get("choice", ""))
    if got is None:
        return go(request, f"/v/{vid}/invoices/{doc_id}/category", "err.required")
    key, kind = got
    return go(request, f"/v/{vid}/{entities.url_name(key)}?invoice={doc_id}" + (f"&kind={kind}" if kind else ""))


@app.get("/v/{vid}/invoices/{doc_id}/file")
def invoice_file(vid: int, doc_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        doc = invoice_book.document(conn, vid, doc_id)
    if doc is None or not _doc_path(vid, doc).is_file():
        raise HTTPException(404)
    path = _doc_path(vid, doc)
    return FileResponse(  # shown in the page or the browser; the type comes from the ending we checked, never from the file
        path,
        media_type=DOC_EXT.get(
            Path(doc["filename"]).suffix.lower(), "application/octet-stream"
        ),  # (the stored file has no ending: the name it came with has)
        headers={"Content-Disposition": f"inline; filename*=UTF-8''{quote(doc['filename'])}", "X-Content-Type-Options": "nosniff"},
    )


@app.post("/v/{vid}/invoices/{doc_id}/unlink")
def invoice_unlink(request: Request, vid: int, doc_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if invoice_book.document(conn, vid, doc_id) is None:
            raise HTTPException(404)
        invoice_book.unlink(conn, vid, doc_id)
    return go(request, f"/v/{vid}/invoices/{doc_id}", "saved")


@app.post("/v/{vid}/invoices/{doc_id}/delete")
def invoice_delete(request: Request, vid: int, doc_id: int):
    """*Cancel*, at the left of every step (it asked first): the paper is thrown away - the file and its row. Nothing was saved before."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        doc = invoice_book.document(conn, vid, doc_id)
        if doc is None:
            raise HTTPException(404)
        docfiles.drop(conn, vid, doc)  # the cost entry it was booked as stays: only the invoice goes
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    return go(request, f"/v/{vid}/fixed", "deleted")  # (straight to the page the papers wait on: a detour loses the message)
