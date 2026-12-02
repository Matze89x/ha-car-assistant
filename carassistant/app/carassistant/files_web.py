"""The page Files (an explorer of the car's files): list, upload, folders, rename, move, delete, open, download, zip. The logic is in ``filestore.py``.

Every change is a plain form post that answers with a redirect (so the page works without a script too); the script (``static/files.js``) adds what a
form cannot do: uploads with a progress bar and by drag and drop, a dropped folder, moving by dragging, the sheet of actions of a row. An upload by the
script (``X-Requested-With: fetch``) is answered with JSON - one file per request, so a failed one does not take the others with it."""

from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.concurrency import run_in_threadpool

from . import config, db, filestore, i18n, lists
from .filestore import FileError
from .web import app, go, render, vehicle_ctx, vehicle_or_404

SAFE = {"X-Content-Type-Options": "nosniff"}
SHEET = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; media-src 'self'; sandbox"  # what a file shown in the browser may do: nothing


def _folder_id(raw: object) -> int | None:
    text = str(raw or "").strip()
    return int(text) if text.isdigit() and int(text) > 0 else None


def _to(vid: int, folder_id: int | None, msg: str | None = None, **query: str) -> str:
    """The address of a folder of this car (``go`` makes the pretty form and adds the message)."""
    parts = {**({"d": str(folder_id)} if folder_id else {}), **query}
    tail = "?" + "&".join(f"{k}={v}" for k, v in parts.items()) if parts else ""
    return f"/v/{vid}/files{tail}"


@app.get("/v/{vid}/files")
def files_page(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        current = _folder_id(request.query_params.get("d"))
        here = filestore.folder(conn, vid, current)
        if current and here is None:  # a folder that is gone: the top
            return go(request, _to(vid, None), "files.err_gone")
        size = lists.size()
        asked = request.query_params.get("page", "1")
        page = max(int(asked) if asked.isdigit() else 1, 1)
        rows, total = filestore.listing(conn, vid, current, size, (page - 1) * size)
        pages = max(1, -(-total // size))
        page = min(page, pages)
        files, folders, used = filestore.usage(conn, vid)
        return render(
            request,
            "files.html",
            **vehicle_ctx(conn, vehicle, "files"),
            rows=rows,
            trail=filestore.trail(conn, vid, current),
            folder=here,
            current=current,
            pager={"page": page, "pages": pages, "total": total, "size": size},
            usage={"files": files, "folders": folders, "bytes": used},
            kind_of=filestore.kind_of,
            view_of=filestore.view_of,
            media_type=filestore.media_type,
            max_file=filestore.MAX_FILE,
        )


def _json_wanted(request: Request) -> bool:
    return request.headers.get("x-requested-with") == "fetch"


def _fail(request: Request, vid: int, folder_id: int | None, error: FileError):
    if _json_wanted(request):
        return JSONResponse({"ok": False, "error": i18n.translator(config.language())(error.key)}, status_code=400)
    return go(request, _to(vid, folder_id), error.key)


@app.post("/v/{vid}/files/upload")
async def files_upload(request: Request, vid: int):
    """One or many files into a folder. ``relpath`` (a file of a dropped folder: ``Photos/2026/a.jpg``) puts it into the folders of its path, made on the way."""
    form = await request.form()
    folder_id = _folder_id(form.get("folder"))
    uploads = [u for u in form.getlist("file") if getattr(u, "filename", "")]
    relpath = str(form.get("relpath") or "")
    if not uploads:
        return _fail(request, vid, folder_id, FileError("files.err_nothing"))
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    saved: list[str] = []
    for upload in uploads:
        parts = [
            p for p in (relpath or upload.filename).replace("\\", "/").split("/") if p
        ]  # (a folder chosen in the browser comes with the path in the name)
        name, segments = (parts[-1], parts[:-1]) if parts else (upload.filename, [])
        try:
            tmp, size, digest = await run_in_threadpool(filestore.receive, vid, upload.file)
            try:
                with db.tx() as conn:
                    filestore.begin(conn)
                    target = filestore.ensure_path(conn, vid, folder_id, segments) if segments else folder_id
                    _, final = filestore.place(conn, vid, target, name, tmp, size, digest)
            except BaseException:
                tmp.unlink(
                    missing_ok=True
                )  # (a folder too deep, a name that is no name, a database that is busy: the bytes received are not left lying around)
                raise
            saved.append(final)
        except FileError as error:
            return _fail(request, vid, folder_id, error)
    if _json_wanted(request):
        return JSONResponse({"ok": True, "saved": saved})
    return go(request, _to(vid, folder_id), "saved")


@app.post("/v/{vid}/files/folder")
async def files_new_folder(request: Request, vid: int):
    form = await request.form()
    folder_id = _folder_id(form.get("folder"))
    try:
        with db.tx() as conn:
            filestore.begin(conn)
            vehicle_or_404(conn, vid)
            made = filestore.create_folder(conn, vid, folder_id, str(form.get("name") or ""))
    except FileError as error:
        return _fail(request, vid, folder_id, error)
    if _json_wanted(request):
        return JSONResponse({"ok": True, "id": made})
    return go(request, _to(vid, folder_id), "saved")


@app.post("/v/{vid}/files/rename")
async def files_rename(request: Request, vid: int):
    form = await request.form()
    folder_id = _folder_id(form.get("folder"))
    try:
        with db.tx() as conn:
            filestore.begin(conn)
            vehicle_or_404(conn, vid)
            filestore.rename(conn, vid, str(form.get("sel") or ""), str(form.get("name") or ""))
    except FileError as error:
        return _fail(request, vid, folder_id, error)
    return go(request, _to(vid, folder_id), "saved")


@app.post("/v/{vid}/files/move")
async def files_move(request: Request, vid: int):
    form = await request.form()
    folder_id = _folder_id(form.get("folder"))
    target = _folder_id(form.get("to"))
    try:
        with db.tx() as conn:
            filestore.begin(conn)
            vehicle_or_404(conn, vid)
            filestore.move(conn, vid, [str(s) for s in form.getlist("sel")], target)
    except FileError as error:
        return _fail(request, vid, folder_id, error)
    if _json_wanted(request):
        return JSONResponse({"ok": True})
    return go(request, _to(vid, folder_id), "saved")


@app.post("/v/{vid}/files/delete")
async def files_delete(request: Request, vid: int):
    form = await request.form()
    folder_id = _folder_id(form.get("folder"))
    try:
        with db.tx() as conn:
            filestore.begin(conn)
            vehicle_or_404(conn, vid)
            gone = filestore.delete(conn, vid, [str(s) for s in form.getlist("sel")])
    except FileError as error:
        return _fail(request, vid, folder_id, error)
    await run_in_threadpool(filestore.remove_files, vid, gone)  # (after the commit: a failed delete never loses a file)
    with db.tx() as conn:
        here = filestore.folder(conn, vid, folder_id)
    return go(request, _to(vid, folder_id if here else None), "deleted")


@app.get("/v/{vid}/files/tree")
def files_tree(vid: int, skip: str = ""):
    """The folders of the car as a flat list with levels: the choice of a target for *Move* (the folders being moved are left out)."""
    skipped = [int(s[1:]) for s in skip.split(",") if s[:1] == "d" and s[1:].isdigit()]
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        return JSONResponse({"folders": filestore.tree(conn, vid, skipped)}, headers={"Cache-Control": "no-store"})


@app.get("/v/{vid}/files/f/{item_id}")
def files_open(request: Request, vid: int, item_id: int, dl: int = 0):
    """A file: shown in the browser where that is safe (picture, PDF, plain text, video, audio), else - or with ``dl=1`` - as a download."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        row = filestore.item(conn, vid, item_id)
    path = filestore.path_of(vid, item_id)
    if row is None or not path.is_file():
        raise HTTPException(404)
    shown = filestore.media_type(row["name"])
    inline = bool(shown) and not dl
    headers = {**SAFE, "Content-Disposition": filestore.disposition(inline, row["name"]), "Cache-Control": "private, no-cache"}
    if inline and shown == "text/plain":
        shown = f"text/plain; charset={filestore.text_charset(path)}"
    if inline and shown != "application/pdf":
        headers["Content-Security-Policy"] = SHEET  # (a PDF viewer needs more than a sheet allows; it runs in its own sandbox)
    return FileResponse(path, media_type=shown if inline else "application/octet-stream", headers=headers)


@app.get("/v/{vid}/files/f/{item_id}/thumb")
async def files_thumb(vid: int, item_id: int):
    """A small picture of a picture, for the list."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        row = filestore.item(conn, vid, item_id)
    if row is None or filestore.media_type(row["name"]) not in filestore.IMAGE.values():
        raise HTTPException(404)
    out = await run_in_threadpool(filestore.make_thumb, vid, item_id)
    if out is None:
        raise HTTPException(404)
    return FileResponse(
        out, media_type="image/jpeg", headers={**SAFE, "Cache-Control": "private, max-age=86400", "Content-Security-Policy": SHEET}
    )


def _zip_response(entries: list, name: str) -> Response:
    clean = filestore.clean_name(name, "files")
    headers = {**SAFE, "Content-Disposition": filestore.disposition(False, f"{clean}.zip"), "Cache-Control": "no-store"}
    return StreamingResponse(filestore.zip_stream(entries), media_type="application/zip", headers=headers)


@app.get("/v/{vid}/files/zip")
def files_zip(vid: int, d: str = ""):
    """A folder as a zip - or, without ``d``, everything of the car."""
    folder_id = _folder_id(d)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        here = filestore.folder(conn, vid, folder_id)
        if folder_id and here is None:
            raise HTTPException(404)
        name = here["name"] if here else vehicle["name"]
        entries = filestore.zip_entries(conn, vid, None, folder_id, name)
    return _zip_response(entries, name)


@app.post("/v/{vid}/files/zip")
async def files_zip_selection(request: Request, vid: int):
    """The chosen entries as a zip."""
    form = await request.form()
    chosen = [str(s) for s in form.getlist("sel")]
    folder_id = _folder_id(form.get("folder"))
    if not chosen:
        return _fail(request, vid, folder_id, FileError("files.err_nothing"))
    try:
        with db.tx() as conn:
            vehicle = vehicle_or_404(conn, vid)
            entries = filestore.zip_entries(conn, vid, chosen, folder_id, vehicle["name"])
    except FileError as error:
        return _fail(request, vid, folder_id, error)
    return _zip_response(entries, vehicle["name"])
