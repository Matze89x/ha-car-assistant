"""Routes: backup of one vehicle and restoring it (the whole system has its own backup under Settings -> System).

A backup of a car that is already here is not restored blindly: the user chooses to replace its data or to add a copy (name and address get a number).
A backup that holds secrets (tokens, passwords, keys, access codes: backupsecrets.py) is opened with its passphrase - typed in the form, never part of an
address - or restored without them.
"""

from __future__ import annotations

import re
import secrets
import time
from datetime import date
from urllib.parse import quote

from fastapi import Request
from starlette.concurrency import run_in_threadpool

from . import backupsecrets, config, db, events, restoresetup, routes, sources, vehiclebackup, zipdownload, zipsource
from .connectors_web import _may_manage
from .web import after_vehicle_created, app, form_dict, go, render, vehicle_or_404

PENDING_HOURS = 24
TOKEN = re.compile(r"^[A-Za-z0-9_-]{16,40}$")
OFFERED = "-from-source"  # the end of the token of a car a source offers


def _pending_dir():
    path = config.data_dir() / "tmp"
    path.mkdir(exist_ok=True)
    for old in path.glob("restore-*.zip"):
        if time.time() - old.stat().st_mtime > PENDING_HOURS * 3600:
            old.unlink(missing_ok=True)
    return path


def _download(vid: int, with_codes: bool, passphrase: str | None, files: bool, parts: frozenset[str] | None = None):
    """The backup of a car as an answer that reads from a file on the disk (nothing of it is held in memory)."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        stem = f"car-{vehicle['slug'] or vid}-{date.today().isoformat()}"
        suffix = "-with-codes" if with_codes else ("-with-secrets" if passphrase else "")
        disposition = f"attachment; filename*=UTF-8''{quote(stem + suffix + '.zip')}"
        return zipdownload.respond(
            lambda out: vehiclebackup.export(conn, vid, with_codes=with_codes, passphrase=passphrase, files=files, out=out, parts=parts),
            disposition,
        )


@app.get("/v/{vid}/backup.zip")
def vehicle_backup_download(request: Request, vid: int):
    """The plain backup of a car: no secret in it. (``?codes=1``, from before the passphrase, adds the access codes in plain text.)"""
    if not _may_manage(request):
        return go(request, f"/v/{vid}/vehicle", "acct.need_admin")
    try:
        return _download(vid, request.query_params.get("codes") == "1", None, request.query_params.get("files") != "0")
    except vehiclebackup.VehicleBackupError as error:
        return go(request, f"/settings/car?car={vid}#vbackup", str(error))


@app.post("/v/{vid}/backup.zip")
async def vehicle_backup_download_secure(request: Request, vid: int):
    """The backup of a car; with a passphrase typed in the form its secrets come along, encrypted (a passphrase never belongs into an address)."""
    if not _may_manage(request):
        return go(request, f"/v/{vid}/vehicle", "acct.need_admin")
    form = await form_dict(request)
    passphrase = form.get("passphrase", "")
    parts = frozenset(p for p in vehiclebackup.PARTS if form.get(f"part_{p}") != "0")  # every part is in unless its switch says no
    try:  # (in a thread of its own: a backup takes a while and must not hold up every other page)
        return await run_in_threadpool(_download, vid, False, passphrase or None, form.get("files") != "0", parts)
    except backupsecrets.PassphraseTooShort:
        return go(request, f"/settings/car?car={vid}#vbackup", "err.bk_short")
    except vehiclebackup.VehicleBackupError as error:  # (the files are larger than a backup may be)
        return go(request, f"/settings/car?car={vid}#vbackup", str(error))


def _opened(request: Request, new_id: int, created: bool = True, message: str = "vb_restored", to_plugins: bool = False):
    with db.tx() as conn:
        row = conn.execute(
            "SELECT slug, (SELECT COUNT(*) FROM vehicle_addons WHERE vehicle_id = vehicles.id AND status = 'missing') AS need FROM vehicles WHERE id = ?",
            (new_id,),
        ).fetchone()
        first_car = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 1
    routes.pack_soon()  # the backup holds the routes as rows again: packed at once
    events.changed()  # (wakes the worker)
    if created and first_car:  # the very first car of a fresh system: the first-start guide goes on like after creating one
        return after_vehicle_created(request, new_id)
    # a restored car that needs packages opens where they are asked for
    return go(request, f"/v/{row['slug']}/plugins" if row["need"] or to_plugins else f"/v/{row['slug']}", message)


def _question(
    request: Request, token: str, existing, data: dict, passphrase: str = "", locked: bool = False, plan=(), running=(), status: int = 200
):
    """The page that asks before a restore: replace or copy (the car is already here), the passphrase (the backup holds secrets), and whether to fetch and set up
    the packages the car had (``plan``: what would be fetched, from where; ``running``: what ran and is installed here already)."""
    return render(
        request,
        "restore_confirm.html",
        status=status,
        token=token,
        existing=existing,
        backup=vehiclebackup.summary(data),
        passphrase=passphrase,
        locked=locked,
        plan=plan,
        running=running,
        nav="vehicles",
    )


def handle_backup(request: Request, raw: zipsource.Source, back: str, passphrase: str = "", offered: bool = False):
    """A backup file (uploaded or fetched from a source): restore it, or ask first when the car is already here or the secrets need their passphrase."""
    try:
        data, zf = vehiclebackup.read(raw)
        locked = vehiclebackup.secrets_state(zf) == "passphrase" and not passphrase
        secret = vehiclebackup.open_secrets(zf, passphrase)  # a wrong passphrase is told now, not after a question
        zf.close()
        new_id = None
        with db.tx() as conn:
            existing = vehiclebackup.find_existing(conn, data)
            plan, running = restoresetup.plan(conn, data, secret), restoresetup.running(conn, data)
            if existing is None and not locked and not plan and not running:  # an unknown car, nothing to set up: restore
                new_id = vehiclebackup.restore(conn, raw, passphrase, offered)
            else:
                existing = dict(existing) if existing else None
    except vehiclebackup.VehicleBackupError as exc:
        return go(request, back, str(exc))
    if new_id is not None:
        return _opened(request, new_id)  # (after the commit)
    # the car is already here, or the secrets are locked: keep the file for a moment and ask what to do
    # (the question is answered later: the token keeps where the car came from)
    token = secrets.token_urlsafe(16) + (OFFERED if offered else "")
    zipsource.keep(raw, _pending_dir() / f"restore-{token}.zip")
    return _question(request, token, existing, data, passphrase, locked, plan, running)


@app.post("/vehicles/restore")
async def vehicle_restore(request: Request):
    if not _may_manage(request):
        return go(request, "/vehicles", "acct.need_admin")
    form = await request.form()
    back = (
        "/vehicles/new" if "/vehicles/new" in (request.headers.get("referer") or "") else "/vehicles"
    )  # an error returns to the page it came from
    upload = form.get("backup")
    if upload is None or not getattr(upload, "filename", ""):
        return go(request, back, "err.required")
    passphrase = form.get("passphrase")
    return await run_in_threadpool(
        handle_backup, request, upload.file, back, passphrase if isinstance(passphrase, str) else ""
    )  # (the file on disk, not held in memory as a whole; a restore in a thread of its own, so it does not hold up every other page)


@app.post("/vehicles/from-source/{source_id}/{pkg_id}")
def vehicle_from_source(request: Request, source_id: int, pkg_id: str):
    """A car offered by a source (vehicles/<id>.zip): fetched now - the user pressed the button - and restored like an uploaded backup."""
    if not _may_manage(request):
        return go(request, "/vehicles/new", "acct.need_admin")
    try:
        with db.tx() as conn:
            raw = sources.fetch_vehicle(conn, source_id, pkg_id)
    except sources.SourceError as exc:
        return go(request, "/vehicles/new", str(exc))
    return handle_backup(request, raw, "/vehicles/new", offered=True)


def _pending(token: str):
    path = _pending_dir() / f"restore-{token}.zip" if TOKEN.match(token) else None
    return path if path is not None and path.is_file() else None


@app.get("/vehicles/restore/ask")
def vehicle_restore_ask(request: Request):
    """The question again - after a passphrase that did not fit, or one that was missing (the file waits for a day)."""
    if not _may_manage(request):
        return go(request, "/vehicles", "acct.need_admin")
    token = request.query_params.get("token", "")
    path = _pending(token)
    if path is None:
        return go(request, "/vehicles", "err.vb_expired")
    try:
        data, zf = vehiclebackup.read(path)
        locked = vehiclebackup.secrets_state(zf) == "passphrase"
        zf.close()
        with db.tx() as conn:
            existing = vehiclebackup.find_existing(conn, data)
            existing = dict(existing) if existing else None
            plan, running = restoresetup.plan(conn, data), restoresetup.running(conn, data)
    except vehiclebackup.VehicleBackupError as exc:
        return go(request, "/vehicles", str(exc))
    return _question(request, token, existing, data, "", locked, plan, running)


@app.post("/vehicles/restore/confirm")
async def vehicle_restore_confirm(request: Request):
    if not _may_manage(request):
        return go(request, "/vehicles", "acct.need_admin")
    form = await form_dict(request)
    token = form.get("token", "")
    path = _pending(token)
    if path is None:
        return go(request, "/vehicles", "err.vb_expired")
    mode = form.get("mode")
    if mode not in ("replace", "copy", "new"):
        path.unlink(missing_ok=True)
        return go(request, "/vehicles", "vb_cancelled")
    return await run_in_threadpool(_confirmed, request, form, token, path, mode)


def _confirmed(request: Request, form: dict, token: str, path, mode: str):
    """The answer to the question of a restore (in a thread: reading, restoring and fetching the packages take a while)."""
    passphrase = "" if form.get("no_secrets") == "1" else form.get("passphrase", "")
    setup = form.get("setup") == "1"
    try:
        raw = path  # (the kept file: read from disk)
        with db.tx() as conn:
            data, zf = vehiclebackup.read(raw)
            locked = vehiclebackup.secrets_state(zf) == "passphrase" and not passphrase and form.get("no_secrets") != "1"
            secret = vehiclebackup.open_secrets(zf, passphrase)
            zf.close()
            if locked:
                raise vehiclebackup.VehicleBackupError("err.bk_need_passphrase")
            target = vehiclebackup.find_existing(conn, data)
            new_id = (
                vehiclebackup.replace(conn, raw, target["id"], passphrase)
                if mode == "replace" and target
                else vehiclebackup.restore(conn, raw, passphrase, token.endswith(OFFERED))
            )
    except vehiclebackup.VehicleBackupError as exc:
        if str(exc) in ("err.bk_passphrase", "err.bk_need_passphrase"):  # the file waits: ask again, with the reason
            return go(request, f"/vehicles/restore/ask?token={token}", str(exc))
        path.unlink(missing_ok=True)
        return go(request, "/vehicles", str(exc))
    path.unlink(missing_ok=True)
    results = (
        restoresetup.run(new_id, data, secret) if setup else []
    )  # the person's click on "Restore and set up" is the consent to fetch and set up
    message = "vb_restored" if not results else ("vb_setup_done" if all(r["ok"] for r in results) else "vb_setup_partly")
    with db.tx() as conn:
        here = {r[0] for r in conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (new_id,))}
    if {e["addon_id"] for e in restoresetup.entries_of(data)} - here:  # never silently: a package of the backup is not on the car
        message = "vb_left_out"
    return _opened(request, new_id, created=not (mode == "replace" and target), message=message, to_plugins=bool(results))
