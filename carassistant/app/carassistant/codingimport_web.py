"""The import window on the pages of an integration that offers an import (``"import": ["logs"]`` in its plugin.json; the reading and writing is in
codingimport.py): three steps in one popup.

1. *Put the file in* - dropped on the window or chosen; nothing else to decide. The app reads it at once and finds out by the content what it is. The file
   waits in the folder of the other imports (a name nobody can guess, two hours, only for the car and the integration it was chosen for). A file no reader
   knows gets a prepared note for the project (``_coding_import_unknown.html``) instead of an error.
2. *Check* - what the file holds and what would happen to every control unit (new, completed, the same, did not answer); units can be left out, the name of
   a new one can be corrected. Nothing has been written yet.
3. *Import* - a bar while the pages are written (ONE transaction: all or nothing), then what came of it - what was added, what was known already, what had to
   be left out and why.

The window talks to these routes with ``static/codingimport.js``; every answer is a piece of a page (``_coding_import_*.html``) with every text escaped, put in
element by element - never one string of markup from the file.
"""

from __future__ import annotations

import json
import logging
import secrets
import threading
import time

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from . import codingimport as ci
from . import config, db, events, i18n, links, pagemods
from . import icons as icon_set
from .fuelimport_web import TOKEN, _folder, _purge
from .web import app, clean_filename, templates, vehicle_or_404

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_runs: dict[str, dict] = {}  # token -> {"pct": float, "done": bool, "at": float}: how far a running import is (what the bar shows)


def _say(token: str, **fields) -> None:
    with _lock:
        for old in [k for k, r in _runs.items() if time.monotonic() - r["at"] > 600]:
            del _runs[old]
        _runs.setdefault(token, {"pct": 0.0, "done": False, "at": 0.0}).update(fields, at=time.monotonic())


def _mod(conn, vid: int, addon_id: str, importer: str) -> tuple:
    """The car and its integration - which must be running and must offer this import - or 404."""
    vehicle = vehicle_or_404(conn, vid)
    mod = pagemods.module(conn, vid, addon_id)
    if mod is None or importer not in (mod.get("import") or []) or importer not in ci.IMPORTERS:
        raise HTTPException(404)
    return vehicle, mod


def _fragment(name: str, **ctx) -> HTMLResponse:
    page = templates.get_template(name).render(_=i18n.translator(config.language()), icons=icon_set.ICONS, **ctx)
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


def _error(key: str) -> HTMLResponse:
    response = _fragment("_coding_import_done.html", state="error", error=key, report=None)
    response.status_code = 400
    return response


def _state(vid: int, addon_id: str, token: str) -> dict | None:
    """The state of a chosen file, or None when it is gone (too old, or already imported); 404 for a file of another car or integration."""
    if not TOKEN.match(token):
        raise HTTPException(404)
    try:
        state = json.loads((_folder() / f"{token}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if state.get("kind") != "coding" or state.get("vid") != vid or state.get("addon") != addon_id:
        raise HTTPException(404)
    return state


def _selection(log: ci.Log, form: dict[str, str]) -> ci.Selection:
    """What the person chose in step 2 (``sel`` is there: the form of step 2 was sent); without it - the direct way - everything is imported."""
    sel = ci.Selection()
    if "sel" not in form:
        return sel
    for u in log.units:
        k = ci.akey(u.addr)
        if f"u_{k}" not in form:
            sel.skip.add(k)
        name = " ".join(form.get(f"n_{k}", "").split())[:200]
        if name:
            sel.names[k] = name
    sel.subs, sel.readings, sel.history = (form.get(f"opt_{o}") == "1" for o in ("subs", "readings", "history"))
    return sel


def _translate():
    return i18n.translator(config.language())


def _unknown(data: bytes) -> HTMLResponse:
    """No reader knows the file: the window says so and offers a prepared note for the project (a link; the app sends nothing). It holds the shape of the
    first lines - every number zeroed, every name and address blanked - which the person sees in the window first."""
    excerpt = ci.shape(data)
    url = links.issue_url(
        "log_import.yml",
        "Import: a log the app does not know",
        version=config.app_version(),
        program=ci.tool_of(data),
        excerpt=excerpt,
    )
    response = _fragment("_coding_import_unknown.html", excerpt=excerpt, url=url)
    response.status_code = 422
    return response


@app.post("/v/{vid}/data-import/{addon_id}/check")
async def import_check(request: Request, vid: int, addon_id: str):
    """The file the person put into the window: the app finds out by the content which reader knows it - there is no choice to make."""
    form = await request.form()
    upload = form.get("file")
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        offered = [i for i in (mod or {}).get("import") or [] if i in ci.IMPORTERS]
    if not offered:
        raise HTTPException(404)
    if upload is None or not getattr(upload, "filename", ""):
        return _error("err.required")
    data = await upload.read(ci.MAX_BYTES + 1)
    importer, log = "", None
    try:
        for importer in offered:
            try:
                log = ci.read(importer, data)
                break
            except ci.NotRecognised:
                continue
        if log is None:
            return _unknown(data)
        with db.tx() as conn:
            report = ci.run(conn, vid, addon_id, mod, log, ci.Selection(), _translate(), dry=True, vin=vehicle["vin"] or "")
    except ci.FileError as exc:
        return _error(exc.args[0])
    _purge()
    token = secrets.token_urlsafe(16)
    (_folder() / f"{token}.bin").write_bytes(data)
    (_folder() / f"{token}.json").write_text(
        json.dumps({"kind": "coding", "vid": vid, "addon": addon_id, "importer": importer, "name": clean_filename(upload.filename)}),
        encoding="utf-8",
    )
    return _fragment(
        "_coding_import_check.html",
        token=token,
        log=log,
        summary=ci.summary(log),
        report=report,
        filename=clean_filename(upload.filename),
    )


@app.post("/v/{vid}/data-import/{addon_id}/run")
async def import_run(request: Request, vid: int, addon_id: str):
    form = {k: v for k, v in (await request.form()).items() if isinstance(v, str)}
    token = form.get("token", "")
    state = _state(vid, addon_id, token)
    if state is None:
        return _error("ci.err_gone")
    try:
        raw = (_folder() / f"{token}.bin").read_bytes()
    except OSError:
        return _error("ci.err_gone")
    return await run_in_threadpool(
        _apply, vid, addon_id, token, state, raw, form
    )  # (its own thread: the bar asks the status while it works)


def _apply(vid: int, addon_id: str, token: str, state: dict, raw: bytes, form: dict[str, str]) -> HTMLResponse:
    """The import itself: ONE transaction - a failure leaves the pages as they were. The bar asks ``import_status`` while this runs."""
    tr = _translate()
    _say(token, pct=0.0, done=False)
    report = None
    key = ""
    try:
        with db.tx() as conn:
            vehicle, mod = _mod(conn, vid, addon_id, state["importer"])
            log = ci.read(state["importer"], raw)
            sel = _selection(log, form)

            def progress(done: int, total: int) -> None:
                _say(token, pct=min(99.0, round(done / total * 100, 1)))

            report = ci.run(conn, vid, addon_id, mod, log, sel, tr, dry=False, progress=progress, vin=vehicle["vin"] or "")
    except ci.FileError as exc:
        key = exc.args[0]
    except HTTPException:
        key = "ci.err_gone"
    except Exception:  # the pages were rolled back; the person hears that it did not work (the log has the reason)
        logger.exception("The import of %s failed", state.get("importer"))
        key = "ci.err_failed"
    if key:
        _say(token, done=True)
        return _fragment("_coding_import_done.html", state="error", error=key, report=None)
    (_folder() / f"{token}.bin").unlink(missing_ok=True)  # the file is not kept
    (_folder() / f"{token}.json").unlink(missing_ok=True)
    _say(token, pct=100.0, done=True)
    events.changed()
    return _fragment("_coding_import_done.html", state="done", error="", report=report, filename=state.get("name", ""))


@app.get("/v/{vid}/data-import/{addon_id}/{token}/status")
def import_status(vid: int, addon_id: str, token: str):
    """How far the running import of this window is (0 to 100)."""
    if not TOKEN.match(token):
        raise HTTPException(404)
    with _lock:
        run = _runs.get(token)
        answer = {"pct": run["pct"], "done": run["done"]} if run else {"pct": 0.0, "done": False}
    return JSONResponse(answer, headers={"Cache-Control": "no-store"})
