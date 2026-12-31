"""FastAPI web UI (server-rendered, served through Home Assistant Ingress)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
import sqlite3
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote, urlencode, urlparse, urlsplit

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.middleware.gzip import DEFAULT_EXCLUDED_CONTENT_TYPES, GZipMiddleware

from . import (
    __version__,
    access,
    accounts,
    addonurl,
    ahead,
    aliases,
    appicon,
    appupdate,
    autoupdate,
    backup,
    battery12,
    calendar_feed,
    cardata,
    charge_detect,
    charts,
    cleanup,
    config,
    connectors,
    countries,
    customassets,
    db,
    diag,
    docfiles,
    drivestyle,
    energy,
    entities,
    equipment,
    events,
    fuelstats,
    glue,
    ha,
    ha_legacy,
    habridge,
    hacheck,
    hausers,
    helplinks,
    i18n,
    icons,
    inspection,
    integrations,
    invoice_book,
    leancss,
    leanjs,
    links,
    lists,
    mcp,
    media,
    messages,
    modules,
    money,
    navigation,
    navproviders,
    notices,
    notify,
    owndata,
    plprices,
    pluginsvc,
    push,
    regional,
    repeat,
    rights,
    routes,
    scans,
    selfupdate,
    shorttrips,
    slugs,
    soot,
    sources,
    startlist,
    stations,
    status,
    statustile,
    summary,
    themes,
    traffic,
    tripnames,
    trips,
    tripstats,
    units,
    userprefs,
    wallbox,
    wallbox_control,
    warnbar,
    zipdownload,
)
from . import addons as addons_mod
from . import fuel_export as fuel_export_mod
from . import (
    icons as icon_set,
)
from . import (
    status as vehicle_status,
)
from . import (
    vin as vin_info,
)
from . import widgets as home_widgets
from .bodylimit import BodyLimit
from .entities import ENTITIES, FormError
from .mqtt_ha import publisher

log = logging.getLogger(__name__)

HERE = Path(__file__).parent
ALLOWED_CLIENTS = {
    "172.30.32.2"
}  # the Supervisor ingress gateway only: a plugin service on this machine (loopback) is a stranger to the pages, it has the Plugin API
INGRESS_PATH = re.compile(r"^/api/hassio_ingress/[A-Za-z0-9_\-]+$")

PHOTO_EXT = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
DOC_EXT = {
    **PHOTO_EXT,
    ".pdf": "application/pdf",
    ".gif": "image/gif",
    ".txt": "text/plain",
    ".csv": "text/csv",
}
MAX_DOC = 25 * 1024 * 1024

# The app uses no OpenTelemetry: FastAPI's own telemetry (spans, metrics, logs of every request) stays OFF, so that a new version of a package nobody asked for
# (opentelemetry-api, 2026-12-04) cannot break a request (tests/test_requirements_pins.py).
app = FastAPI(
    dependencies=[Depends(rights.require)],  # rights per person: ONE check in front of every route (rights.py, rights_table.py)
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    title="Car Assistant",
    version=__version__,
    telemetry={"tracing": False, "metrics": False, "logs": False},
)


class _FreshStatic(StaticFiles):
    """Our own CSS / scripts / images. A file that is asked for WITH its fingerprint (``?v=<hash of every file>``, which changes with every change of a file: the pages
    write it into every address) is kept for good - the browser does not even ask again, so a page opens without a dozen "not modified" round trips through Home
    Assistant. Anything else (and everything while developing) is asked for every time: a cheap "not modified" when nothing changed, so a new build never shows old
    styles. The fonts never change in place: a week."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if path.endswith((".css", ".js")) and response.status_code == 200 and isinstance(response, FileResponse):
            response = _lean_response(
                response, scope
            )  # without the comments and the blank space (a third of the file): the same rules and code, a lot less to load
        fingerprinted = b"v=" in scope.get("query_string", b"")
        if config.dev_mode():
            response.headers["Cache-Control"] = "no-cache"
        elif fingerprinted and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif path.startswith("fonts/") and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=604800"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response


_lean_cache: dict[str, tuple[tuple[int, int], bytes, str]] = {}  # file -> (its time and size, the lean text, its ETag)


def _lean_response(response: FileResponse, scope) -> Response:
    """The style sheet or script of ``response`` without its comments and blank space (``leancss`` / ``leanjs``), made once per file and kept in memory; asked again
    with its ETag it is "not modified"."""
    path = str(response.path)
    css = path.endswith(".css")
    stat = os.stat(path)
    key = (stat.st_mtime_ns, stat.st_size)
    hit = _lean_cache.get(path)
    if hit is None or hit[0] != key:
        text = Path(path).read_text(encoding="utf-8")
        body = (leancss.lean(text) if css else leanjs.lean(text)).encode("utf-8")
        hit = (key, body, '"' + hashlib.sha1(body, usedforsecurity=False).hexdigest()[:20] + '"')
        _lean_cache[path] = hit
    _, body, etag = hit
    media = "text/css" if css else "text/javascript"
    if Headers(scope=scope).get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    if scope.get("method") == "HEAD":
        return Response(content=b"", media_type=media, headers={"ETag": etag, "Content-Length": str(len(body))})
    return Response(content=body, media_type=media, headers={"ETag": etag})


def _asset_version() -> str:
    """A short fingerprint of the files in ``static`` (and of the way the style sheets are made lean): every change of a style or a script changes the address of its CSS and
    scripts - also a developer build, which keeps the version number. A build that changed none of them (only Python, texts) keeps the address: nothing is loaded again."""
    stamp = hashlib.sha1(usedforsecurity=False)
    stamp.update(f"lean{leancss.REVISION}.{leanjs.REVISION}".encode())
    root = HERE / "static"
    for f in sorted(
        root.rglob("*")
    ):  # every file, also the designs and the fonts, by what is IN it (an address kept for good must change with any change)
        if f.is_file():
            stamp.update(f.relative_to(root).as_posix().encode())
            stamp.update(f.read_bytes())
    return stamp.hexdigest()[:8]


app.mount("/static", _FreshStatic(directory=HERE / "static"), name="static")


class PackageNames:
    """The addresses of plugins and integrations in a page (and in a Location header) carry the id of the package, not its number (addonurl.pretty).
    Plain ASGI, so the body that comes in is not touched; it sits INSIDE the compression and sees the page as text."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].startswith(("/static/", "/icon/", "/api/")):
            return await self.app(scope, receive, send)
        if pluginsvc.route_for(
            scope["path"]
        ):  # what a package's own service answers (the car's /mbb/... and the like) is handed on untouched, byte for byte
            return await self.app(scope, receive, send)
        held: dict = {}

        async def out(message):
            if message["type"] == "http.response.start":
                headers = list(message["headers"])
                for i, (name, value) in enumerate(headers):
                    if name == b"location" and (b"/plugins/" in value or b"/integrations/" in value):
                        with db.tx() as conn:
                            headers[i] = (name, addonurl.pretty(conn, value.decode("latin-1")).encode("latin-1"))
                message = {**message, "headers": headers}
                kind = next((v for n, v in headers if n == b"content-type"), b"")
                packed = any(n == b"content-encoding" for n, _ in headers)
                if kind.startswith((b"text/html", b"application/json")) and not packed:
                    held["start"], held["chunks"] = message, []
                    return
                held["pass"] = True
                return await send(message)
            if held.get("pass") or "start" not in held:
                return await send(message)
            held["chunks"].append(message.get("body", b""))
            if message.get("more_body"):
                return None
            body = b"".join(held["chunks"])
            if b"/plugins/" in body or b"/integrations/" in body:
                try:
                    text = body.decode("utf-8")
                except UnicodeDecodeError:
                    text = ""
                if text:
                    with db.tx() as conn:
                        body = addonurl.pretty(conn, text).encode("utf-8")
            start = held.pop("start")
            start["headers"] = [(n, v) for n, v in start["headers"] if n != b"content-length"] + [
                (b"content-length", str(len(body)).encode())
            ]
            await send(start)
            return await send({"type": "http.response.body", "body": body})

        await self.app(scope, receive, out)


# registered BEFORE the compression: it sees the page as text, the compression (outside of it) packs the result
app.add_middleware(PackageNames)
app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,
    compresslevel=5,
    exclude_content_types=(*DEFAULT_EXCLUDED_CONTENT_TYPES, "application/octet-stream", "application/pdf", "image/heic", "image/heif"),
)  # pages and styles shrink to about a fifth; what is packed already (a download of the Files, a PDF, a photo) is left as it is
app.add_middleware(BodyLimit)  # no request body larger than its ceiling, counted while it arrives (a streamed one has no Content-Length)
templates = Jinja2Templates(directory=HERE / "templates")
templates.env.globals["asset_v"] = _asset_version()
templates.env.globals["trip_via"] = trips.via_names  # the plugin that recorded a trip: its name, not its version
templates.env.globals["trip_minutes"] = trips.minutes_between  # the duration of a trip, also over midnight
templates.env.globals["trip_end_day"] = trips.end_day
templates.env.globals["name_options"] = tripnames.options  # the choices of a trip's category / driver: the list and the trip's own value
templates.env.globals["today_iso"] = lambda: date.today().isoformat()  # (the latest day a date field takes)
templates.env.globals["yesterday_iso"] = lambda: (date.today() - timedelta(days=1)).isoformat()
templates.env.globals["trip_days_over"] = trips.days_over
templates.env.globals["now_iso"] = lambda: datetime.now().strftime("%Y-%m-%dT%H:%M")  # (for the checks of a form while it is typed)
templates.env.globals["trip_estimate"] = trips.suggested_start  # the suggested start of a drive whose recording began late
templates.env.globals["form_fields"] = (
    entities.form_fields
)  # the order of a form: the field that names the entry first, on a row of its own
templates.env.globals["wide_field"] = entities.wide_field
templates.env.globals["url_name"] = entities.url_name  # the name of a list in the address (``tasks`` is ``maintenance``)
templates.env.globals["option_tags"] = addons_mod.item_rows.option_tags  # the channel list of a row (items.py)
templates.env.globals["items_view"] = addons_mod.item_rows.view
templates.env.globals["items_entries"] = (
    addons_mod.item_rows.entries
)  # its rows in the order they are drawn  # a setting of the type ``items``: its rows for the page (items.py)
templates.env.globals["ring_svg"] = charts.ring_svg  # a ring for a figure out of 100 (the driving style)
templates.env.globals["ds_tone"] = drivestyle.tone
templates.env.globals["app_ok"] = sources.app_ok  # (a package of a source that asks for a newer Car Assistant: docs/sources.md, min_app)
templates.env.globals["ds_parts"] = drivestyle.PARTS
templates.env.globals["short_job"] = ahead.short_job
templates.env.globals["ds_icon"] = drivestyle.ICONS
templates.env.globals["cancel_by"] = entities.cancel_by  # the last day to give notice of an insurance (its row)
templates.env.globals["repeat_units"] = repeat.UNITS  # the choices of "Repeat" in the form of an appointment
templates.env.globals["list_cell_fits"] = (
    addons_mod.cell_fits
)  # does a stored cell of a plugin list fit its column (else the page shows it as an old value)


# ------------------------------------------------------------------ middleware


def _same_origin(request: Request) -> bool:
    """CSRF protection for direct access: state-changing requests must come from our own origin."""
    origin = request.headers.get("Origin") or request.headers.get("Referer")
    if not origin:
        return False
    parsed = urlparse(origin)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:  # "null", file:, data: - an empty name matches nothing
        return False
    host = parsed.netloc
    allowed = {request.headers.get("Host", ""), request.headers.get("X-Forwarded-Host", "").split(",")[0].strip()}
    if config.external_url():
        allowed.add(urlparse(config.external_url()).netloc)
    return host in allowed


def _verify_token(token: str | None):
    with db.tx() as conn:
        return connectors.verify(conn, token)


def _flush_traffic() -> None:
    with db.tx() as conn:
        traffic.flush(conn)


async def _api_guard(request: Request, call_next):
    """Plugin API: a valid token is the only credential (no session, no ingress); everything else is refused."""
    auth = request.headers.get("Authorization", "")
    token = auth[7:].strip() if auth[:7].lower() == "bearer " else None
    row = await run_in_threadpool(_verify_token, token)  # (it notes the last use: a write, never on the event loop)
    if row is None:
        await asyncio.sleep(0.5)  # slow down token guessing
        return JSONResponse(
            {"error": "unauthorized", "message": "Missing or invalid token (Authorization: Bearer ca_...)."}, status_code=401
        )
    request.state.api_token = row
    request.state.base = ""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if (
        "etag" not in response.headers
    ):  # (an answer with a validator says ``no-cache``: the caller may keep it but must ask again - connectors_web ``_cached``)
        response.headers["Cache-Control"] = "no-store"
    return response


@app.middleware("http")
async def timing(request: Request, call_next):
    """``Server-Timing: app;dur=..`` on every answer: the browser's network tab shows how long this app needed, so a slow page can be told
    apart from a slow way to it (Home Assistant's ingress adds its own time on top)."""
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["Server-Timing"] = f"app;dur={(time.perf_counter() - started) * 1000:.1f}"
    return response


_API_VEHICLE = re.compile(r"^/api/v1/vehicles/(\d+)(?:/|$)")
_STATIC_END = (".css", ".js", ".png", ".svg", ".ico", ".jpg", ".jpeg", ".webp", ".woff", ".woff2", ".map", ".webmanifest", ".json")


def _line_size(headers) -> int:
    return sum(len(k) + len(v) + 4 for k, v in headers.raw)


def _app_part(path: str) -> str:
    """Which part of the app ITSELF a request is (traffic_server): the files of the pages, the pages and their calls, or the rest (health check, MCP, a call of the Plugin API without a car)."""
    if path.startswith(("/static/", "/icon/")) or path.endswith(_STATIC_END):
        return "static"
    if path == "/healthz" or path.startswith(("/mcp", "/api/")):
        return "other"
    return "ui"


@app.middleware("http")
async def traffic_meter(request: Request, call_next):
    """Count the data (traffic.py): a call of the Plugin API per car AND plugin (and a line of the request log), everything else as the app itself (pages, static files, the rest).
    What came in with the call and what went out with the answer, headers and bodies. Never in the way of the call itself."""
    path = request.url.path
    found = _API_VEHICLE.match(path)
    started = time.perf_counter()
    response = await call_next(request)
    try:
        body_in = int(request.headers.get("content-length") or 0) + _line_size(request.headers) + len(path) + len(request.url.query) + 12
        body_out = int(response.headers.get("content-length") or 0) + _line_size(response.headers) + 15
        if found:
            route = traffic.route_name(
                request.method, getattr(request.scope.get("route"), "path", None)
            )  # the TEMPLATE, never the real ids
            token = getattr(request.state, "api_token", None)
            who = traffic.plugin_for_token(token["id"]) if token else ""
            vid = int(found.group(1))
            traffic.log_call(
                vid, who, route, request.method, response.status_code, body_in, body_out, round((time.perf_counter() - started) * 1000)
            )
            due = traffic.record(vid, body_in, body_out, route=route, addon_id=who)
        else:
            due = traffic.record_server(_app_part(path), body_in, body_out)
        if due:
            await run_in_threadpool(_flush_traffic)
    except Exception:  # (a counter must never break a call)
        log.debug("traffic: not counted", exc_info=True)
    return response


PEOPLE_PATHS = ("/account/", "/settings/user", "/setup/")  # the pages and routes that decide about accounts


@app.middleware("http")
async def guard(request: Request, call_next):
    client = request.client.host if request.client else ""
    path = request.url.path
    if path == "/healthz":  # Supervisor watchdog; reveals nothing
        return await call_next(request)
    if path == "/mcp" or path.startswith("/mcp/"):  # the endpoint checks its own access key (no session, no ingress) - see mcp_web.py
        return await call_next(request)
    if path.startswith(
        "/calendar/"
    ):  # the calendar to subscribe to: the secret in the address is the credential (calendar_feed.py) - no session, no ingress
        return await call_next(request)
    if path.startswith("/api/v1"):
        return await _api_guard(request, call_next)
    request.state.user = None
    request.state.external = not config.dev_mode() and client not in ALLOWED_CLIENTS
    if request.state.external:
        # Direct access (published port / reverse proxy). The Home Assistant panel (ingress) never gets here.
        if (refused := access.refuse(request)) is not None:  # not allowed from here (add-on option "access"), or no user yet
            return refused
        with db.tx() as conn:
            have_users = accounts.has_users(conn)
            user = accounts.session_user(conn, request.cookies.get(auth_web.COOKIE)) if have_users else None
            roles = rights.enabled(conn)
        safe_method = request.method in ("GET", "HEAD", "OPTIONS")
        if have_users:
            request.state.user = user
            if user is not None and not auth_web.is_public(path):
                token = request.cookies.get(auth_web.COOKIE)
                if accounts.is_locked(user):  # a device with a passcode that was idle: only the unlock page (and sign-out) work
                    if path not in ("/unlock", "/logout"):
                        if request.method in ("GET", "HEAD"):
                            target = path + (f"?{request.url.query}" if request.url.query else "")
                            return RedirectResponse(f"/unlock?next={quote(target)}", status_code=303)
                        return Response("Locked.", status_code=401)
                elif user["must_change"] and path not in ("/password", "/logout"):  # the password an administrator gave: own one first
                    if request.method in ("GET", "HEAD"):
                        return RedirectResponse("/password", status_code=303)  # (from outside: no ingress path)
                    return Response("Choose your own password first.", status_code=403)
                elif user["has_pin"] and (not safe_method or "text/html" in request.headers.get("Accept", "")):
                    with db.tx() as conn:  # (a page that asks for news by itself is nobody using it)
                        accounts.mark_active(conn, token, user)
            if user is None and not auth_web.is_public(path):
                if request.method in ("GET", "HEAD"):
                    target = path + (f"?{request.url.query}" if request.url.query else "")
                    return RedirectResponse(f"/login?next={quote(target)}", status_code=303)
                return Response("Authentication required.", status_code=401)
            if user is not None and roles and not user["is_admin"] and auth_web.admin_only(path):
                return Response("Only an administrator may do this.", status_code=403)
            if not safe_method and not _same_origin(request):
                return Response("Forbidden – cross-site request.", status_code=403)
        elif not (request.method in ("GET", "HEAD") and access.is_icon(path)):  # no user yet: only the icons of the locked page are served
            return Response("Forbidden - direct access is locked.", status_code=403)
    base = request.headers.get("X-Ingress-Path", "")
    request.state.base = base if INGRESS_PATH.match(base) else ""
    drawn = not path.startswith(("/static/", "/icon/"))
    if path.startswith(PEOPLE_PATHS) and rights.ha_user_id(request):
        # accounts and people: who may change whom is decided with what Home Assistant says NOW, not with a list of up to an hour ago - a change asks
        # every time (before any transaction: it goes over the network)
        await run_in_threadpool(hausers.refresh, hausers.OPEN_S if request.method in ("GET", "HEAD") else 0)
    if drawn and not request.state.external and config.stored_setting(rights.SWITCH) == "1":
        await run_in_threadpool(rights.welcome, request, signed_in_name(request))  # (a user of Home Assistant who is new: their account)
    with db.tx() as conn:
        request.state.who = rights.of(conn, request, request.state.user)
        rights.use(request.state.who)  # (the pages leave out what is not there for this person)
    if request.method == "GET" and drawn:
        forget_home_assistant_address(
            request
        )  # (cheap: the saved address is remembered for a few seconds; it writes only when it is Home Assistant's own)
    shown = re.match(r"^/v/([^/]+)(/.*)?$", request.url.path)
    named = bool(shown and not shown.group(1).isdigit())  # /v/<name>/... works like /v/<id>/... (numeric addresses keep working, too)
    found, off, owner, moved = True, False, None, None
    with db.tx() as conn:  # ONE connection for everything the guard asks the database: each one costs a good millisecond on every page
        if named:
            vid = slugs.id_for(conn, shown.group(1))
            if vid is None:
                found = False
            else:
                rewritten = f"/v/{vid}{shown.group(2) or ''}"
                request.scope["path"], request.scope["raw_path"] = rewritten, rewritten.encode()
        by_name = False
        if found:  # /v/<car>/plugins/<package id>/... works with the number the routes know (a name no package of this car has: 404)
            with_number, found = addonurl.resolve_name(conn, request.scope["path"])
            if with_number:
                request.scope["path"], request.scope["raw_path"] = with_number, with_number.encode()
                by_name = True
        if found and re.search(r"/(integrations|plugins|e|m|records|tasks|report|edit)(/|$)", request.scope["path"]):
            moved = addonurl.current_address(
                conn, request.scope["path"], by_name
            )  # a plugin asked for as an integration (or the other way round), or by its number: the right address
        module_key = (
            modules.module_for_path(request.scope["path"]) if found else None
        )  # the numeric form: /v/<name>/... was rewritten above
        if module_key:
            owner = re.match(r"^/v/(\d+)/", request.scope["path"])
            # (only what the CAR has switched off says so; what is hidden from this person is refused by rights.require)
            off = module_key in modules.vehicle_off(conn, int(owner.group(1)) if owner else None)
        if found and not off and not request.scope["path"].startswith("/static"):
            lists.use(
                conn, request.state.user["id"] if request.state.user else None
            )  # how many cards a list loads at a time (the person's choice)
    if not found:
        return render(request, "error.html", status=404, nf_path=request.url.path[:120])
    if moved:  # (307: the method and the form stay, so an old form still saves)
        keep = shown.group(1) if shown else ""
        target = re.sub(r"^/v/\d+", f"/v/{keep}", moved) if keep else moved
        return RedirectResponse(f"{request.state.base}{target}" + (f"?{request.url.query}" if request.url.query else ""), status_code=307)
    if off:
        return render(
            request,
            "error.html",
            status=404,
            module_off=module_key,
            module_car=shown.group(1) if shown else (owner.group(1) if owner else None),
        )
    response = await call_next(request)
    # the redirect that drops a trailing slash is built from the rewritten path and the plain host: the car showed its NUMBER instead of its name, behind a proxy
    # the address fell back to http and behind Home Assistant it lost its ingress part
    if (
        response.status_code == 307
        and request.url.path.endswith("/")
        and urlsplit(response.headers.get("location", "")).path.rstrip("/") == request.scope["path"].rstrip("/")
    ):
        query = f"?{request.url.query}" if request.url.query else ""
        response.headers["location"] = f"{request.state.base}{request.url.path.rstrip('/')}{query}"
    last = shown and not shown.group(1).isdigit() and request.method == "GET" and response.status_code < 400
    if last and request.cookies.get(LAST_CAR) != shown.group(1):  # the car chosen last: the Car tab of the settings is about this one
        response.set_cookie(
            LAST_CAR, shown.group(1), max_age=365 * 86400, httponly=True, samesite="lax", secure=request.url.scheme == "https", path="/"
        )
    if request.url.path.startswith("/static/") and request.query_params.get("v") and not config.dev_mode():
        # the address carries the app version (while developing it stays the same for a changed file: _FreshStatic asks every time)
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif request.url.path.startswith("/static/fonts/"):
        response.headers["Cache-Control"] = "public, max-age=2592000"
    elif request.url.path.startswith(("/static/", "/icon/")) or request.url.path.endswith(".webmanifest"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.middleware("http")  # registered last = outermost: every answer carries these, also the early refusals (401, 403, login redirect)
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault(  # nothing is loaded from other hosts: map tiles come through this app (tiles.py)
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; form-action 'self'; "
        "object-src 'none'; base-uri 'self'",
    )
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), payment=(), usb=(), bluetooth=(), serial=()")
    if request.url.scheme == "https":  # only where the address really is https: the browser then never goes back to plain http
        response.headers.setdefault("Strict-Transport-Security", "max-age=15552000")
    return response


# ------------------------------------------------------------------ helpers


def _place_with_names(conn, place: dict | None) -> dict | None:
    """The position card with the place and street of the spot, when the map info is on and they are known (else asked in the background)."""
    from . import places

    if place:
        lat, lon = float(place["lat"]), float(place["lon"])
        known = places.here_cached(conn, lat, lon)  # also names the car gave itself (no map info needed for those)
        if known and (known[1] or status.map_tiles_enabled(conn) or not places.custom_service()):
            place["town"], place["street"] = known
        elif not known and (status.map_tiles_enabled(conn) or not places.custom_service()):  # the offline list needs no map info
            places.kick_here(lat, lon)
    return place


def _odo_text(vehicle, km) -> str:
    """The odometer as the forms write it (in the unit of the person), or '' while the car has no reading."""
    return fnum(round(units.of(vehicle).d(km))) if km is not None else ""


def _running_drive(conn, vid: int, place: dict | None) -> dict | None:
    """The bar of the position card while a drive is recorded: since when, from where (the own name of the spot first), how far."""
    # the drive is recorded while its positions keep coming (trips.running: a gap of ten minutes ends it) and the car is not parked. A car that
    # sends its values now and then, or stands at a light with the same place, has old stamps: that is no reason to hide a drive that is recorded
    if not place or "trips" in rights.hidden_modules(conn, vid) or status.ignition(status.rows(conn, vid)) is False:
        return None
    drive = trips.running(conn, vid)
    if not drive:
        return None
    lat, lon = drive["start"]
    own = aliases.match(aliases.rows(conn, vid), lat, lon)
    if own:
        start = own["name"]
    else:
        spot = _place_with_names(conn, {"lat": lat, "lon": lon})
        start = ", ".join(x for x in (spot.get("street"), spot.get("town")) if x)
    shown = units.of()
    km = f"{i18n.format_number(shown.d(drive['km']), 1, config.language())} {shown.dist_unit}"
    return {"since": regional.ftime(drive["since"].astimezone()), "from": start, "km": km}


def _place_with_route(conn, place: dict | None, request: Request) -> dict | None:
    """The position card with the address behind its button *Start route*: the navigation app of the person who looks (Settings -> User)."""
    if place:
        me = auth_web._acting_user(request, conn)
        key = navproviders.for_person(conn, me["id"] if me else None)
        place["route"] = navproviders.url(key, float(place["lat"]), float(place["lon"]), place.get("town") or "") or ""
    return place


def _period_label(key: str, group: str) -> str:
    """Short label of a period under a chart: ``18.11.`` / ``KW47`` / ``11/26``."""
    if group == "day":
        return f"{key[8:10]}.{key[5:7]}."
    if group == "week":
        return f"KW{int(key[6:])}"
    return f"{key[5:7]}/{key[2:4]}"


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def fdate(value: str | None) -> str:
    return regional.fdate(value)


def fshort(value) -> str:
    return regional.fshort(value)


def fnum(value, digits: int = 0) -> str:
    if value is None or value == "":
        return ""
    try:
        return i18n.format_number(value, digits, config.language())
    except (TypeError, ValueError):
        return str(value)


def money_in(value, fine: bool = False) -> str:
    """An amount for an INPUT field: always two decimals (88.80, never 88.8), the decimal sign of the language, no thousands sign (the field is read back as it stands).
    ``fine``: a price per unit keeps up to four (0.125 stays 0.125, or saving the entry unchanged would alter it)."""
    if value is None or value == "":
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{number:.2f}"
    if fine and float(text) != round(number, 4):
        text = f"{number:.4f}".rstrip("0")
    return i18n.decimal_text(text, config.language())


def _nav_section(path: str) -> str:
    for key in ("integrations", "settings", "stations"):
        if path.startswith("/" + key):
            return key
    return "home"


_SWITCH_SAME_PAGE = ("/more", "/security", "/files", "/integrations", "/plugins", "/vehicle")


def _switch_suffix(path: str, on_more: bool) -> str:
    """Where "change vehicle" leads: staying in More means staying on the same page of the other car (or its More list)."""
    if not on_more:
        return ""
    parts = path.rstrip("/").split("/")  # ['', 'v', '<id>', ...]
    rest = "/" + "/".join(parts[3:]) if len(parts) > 3 and parts[1] == "v" else ""
    if rest in _SWITCH_SAME_PAGE or (rest.count("/") == 1 and entities.key_of_url(rest[1:]) in entities.ENTITIES):
        return rest
    return "/more"


def _switch_suffix_for(conn: sqlite3.Connection, vid: int, suffix: str) -> str:
    """The same page for ANOTHER car only when that car has the function on; otherwise its More list (a link to a switched-off function is a 404)."""
    key = modules.module_for_path(f"/v/{vid}{suffix}") if suffix not in ("", "/more") else None
    return suffix if key is None or modules.is_enabled(conn, key, vid) else "/more"


LAST_CAR = "ca_last"  # the car whose pages were opened last (a slug); the settings of "Car" are about this car
APP_COOKIE = "ca_car"  # set by /app/<car>: this device (the home-screen web app of one car) shows that car only


def _app_car(request: Request, conn) -> sqlite3.Row | None:
    """The car this device was set up for through /app/<car> (None = normal: all cars)."""
    token = request.cookies.get(APP_COOKIE, "")
    if not token or len(token) > 80:
        return None
    car = conn.execute("SELECT id, name, slug FROM vehicles WHERE slug = ? AND archived = 0", (token,)).fetchone()
    return car if car is not None and rights.only_visible(conn, [car]) else None


BACK_RULES = (
    (r"(/v/[^/]+)/(plugins|integrations)/\d+/(?:service|setup|token)", r"\1/\2"),
    (r"(/v/[^/]+)/trips/\d+", r"\1/trips"),
    (r"(/v/[^/]+)/invoices/\d+", r"\1/fixed"),  # one paper that waits: Back to the fixed costs, where it waits
    (r"(/v/[^/]+)/media", r"\1/vehicle"),
    (r"/settings/users/\d+", "/settings/system"),  # one person: Back to the list, where they stand
    (r"(/v/[^/]+)/widgets", r"\1"),
    (r"(/v/[^/]+)/packages/\d+/(plugin|integration)/[^/]+", r"\1/\2s/add"),
    (r"(/v/[^/]+)/(plugin|integration)s/sources", r"\1/\2s/add"),
)


ADDON_PAGE = re.compile(
    r"(/v/[^/]+)/(?:plugins|integrations)/(\d+)(?:/.*)?"
)  # a page of ONE plugin / integration (settings, logs, guide, ...); its own page /pages/<id> has its own entry
ADDON_LIST = re.compile(r"(/v/[^/]+)/(plugins|integrations)(?:/.*)?")  # a list of them and its tabs (Manage, Connections, Add, Sources)


def _addon_area(conn: sqlite3.Connection, path: str) -> str | None:
    """The list a page of the plugins / integrations area belongs to (``/v/<car>/plugins`` or ``/integrations``): the side bar keeps that entry marked on
    every page inside it, and a page of one plugin leads Back to it. None for every other page."""
    hit = ADDON_PAGE.fullmatch(path)
    if hit:
        row = conn.execute("SELECT kind FROM vehicle_addons WHERE id = ?", (int(hit[2]),)).fetchone()
        return f"{hit[1]}/{addonurl.word(row['kind'])}" if row else None
    hit = ADDON_LIST.fullmatch(path)
    return f"{hit[1]}/{hit[2]}" if hit else None


def _origin(host: str, default_port: int) -> tuple[str, int] | None:
    """(name, port) of a host as it is written in an address or in a Host header - ``Ha.Example.com``, ``ha.example.com:8123``, ``[fd00::1]:8123`` -
    the port that is not written is the one of the scheme. None when it is no host (or no usable port): nothing is compared then."""
    host = host.strip()
    if not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]{1,255}", host):  # a name and a port, nothing else (no path, no login, no blanks)
        return None
    try:
        parts = urlsplit("//" + host)
        name, port = (parts.hostname or "").rstrip(".").lower(), parts.port or default_port
    except ValueError:
        return None
    return (name, port) if name else None


def _header_text(value: str | None) -> str:
    """A header as the text it was written in: the server hands the bytes over as Latin-1, Home Assistant writes UTF-8."""
    try:
        return (value or "").encode("latin-1").decode("utf-8")
    except UnicodeError:
        return value or ""


def signed_in_name(request: Request) -> str:
    """The name of the person who uses the app right now: their account here, or - in the Home Assistant panel - the user Home Assistant names. Those
    headers count only for a request that came through the panel (``X-Ingress-Path``, from the Supervisor's gateway, which drops any that a browser sends);
    from outside they would be anybody's word. "" when nobody is known."""
    user = getattr(request.state, "user", None)
    if user is not None:
        return tripnames.clean(user["display_name"] or user["username"])
    if getattr(request.state, "external", False) or not getattr(request.state, "base", ""):
        return ""
    names = (tripnames.clean(_header_text(request.headers.get(h))) for h in ("x-remote-user-display-name", "x-remote-user-name"))
    return next((name for name in names if name), "")


def _who_cookie(vid: int) -> str:
    return f"ca_who_{vid}"


def _keep_who(response: Response, request: Request, vid: int, who: str) -> None:
    """The log book stays narrowed to one driver (in this browser) until that is taken back."""
    path = request.state.base or "/"
    if who:
        response.set_cookie(_who_cookie(vid), quote(who), max_age=365 * 86400, path=path, samesite="lax", httponly=True)
    else:
        response.delete_cookie(_who_cookie(vid), path=path)


def _show_new_trips(response: Response, request: Request, vid: int, driver: object = None) -> None:
    """Trips that were just added are on the list that follows: a filter that would hide them is taken back."""
    kept = unquote(request.cookies.get(_who_cookie(vid), ""))
    if kept and not tripnames.same(driver, kept):
        _keep_who(response, request, vid, "")


def ingress_origin(request: Request) -> tuple[str, int] | None:
    """The host and the port the person's browser used to open Home Assistant, when this page really came through the Home Assistant panel (ingress): from the inside
    (the Supervisor's gateway) AND with the ingress path that only the panel adds (``X-Ingress-Path``) - so neither a visitor from outside nor a proxy that only sends a
    host can make one up. The host and the scheme come in ``X-Forwarded-Host`` / ``X-Forwarded-Proto``, which Home Assistant adds. None otherwise."""
    if getattr(request.state, "external", False) or not getattr(request.state, "base", ""):
        return None
    host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0]
    https = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower() == "https"
    return _origin(host, 443 if https else 80)


def is_home_assistant_address(address: str, seen: tuple[str, int] | None) -> bool:
    """Is ``address`` (``https://host[:port]``) an address that leads to Home Assistant and never to this app? Two things say so, nothing else does:
    * it is the address the browser used to open Home Assistant just now (``seen``: the same host AND the same port - the app's own address on another port of
      that host is a different place), or
    * its host is one of Nabu Casa's (``nabu.casa`` and ``*.nabu.casa``, e.g. ``<id>.ui.nabu.casa``): Home Assistant Cloud's remote access serves Home Assistant
      itself, never the port of an app. (A custom domain that points there cannot be told by its name - it is found by the first rule, when Home Assistant is
      opened through it.)"""
    saved = _origin(urlsplit(address).netloc, 443) if address else None
    if saved is None:
        return False
    if saved[0] == "nabu.casa" or saved[0].endswith(".nabu.casa"):
        return True
    return seen is not None and saved == seen


def forget_home_assistant_address(request: Request) -> bool:
    """Takes the saved address out when it is the address of Home Assistant itself (people saved it before the app refused it): it cannot lead to this app, and
    everything made from it (the web app link, the calendar address, the push address) led to Home Assistant instead. Only a page that really came through the
    Home Assistant panel does it. The host is kept in ``ext.removed_ha`` until the System tab has told the person (it asks for an own address there). True when
    something was removed."""
    seen = ingress_origin(request)
    address = config.external_url()
    if seen is None or not is_home_assistant_address(address, seen):
        return False
    with db.tx() as conn:
        db.set_setting(conn, "ext.url", None)
        db.set_setting(conn, "ext.removed_ha", urlsplit(address).netloc)
    config.forget_external()
    logging.getLogger(__name__).info("the saved address of the app was the address of Home Assistant itself: removed")
    return True


def render(request: Request, name: str, status: int = 200, **ctx):
    # (not the start page: its ?edit=1 is widgets.js)
    if (
        request.method in ("GET", "HEAD")
        and "edit" in request.query_params
        and getattr(request.scope.get("route"), "path", "") != "/v/{vid}"
    ):
        with db.tx() as conn:
            only_looks = rights.view_only(conn, request)
        if only_looks:  # a link to edit something (a notification, the calendar) leads who may only look to the page itself: the form it means is not there for them
            rest = urlencode([(k, v) for k, v in request.query_params.multi_items() if k != "edit"])
            return go(request, request.url.path + (f"?{rest}" if rest else ""))
    page_lang = ctx.pop("force_lang", None) or config.language()  # the first-start language choice is always English
    regional.apply()  # the process follows the time zone of the system (summer / winter time included)
    t = i18n.translator(page_lang)
    with db.tx() as conn:
        ctx["global_nav"] = modules.global_nav(conn)
        ctx["theme"] = themes.current(conn)
        ctx["ext_set"] = bool(config.external_url())
        if name == "settings_section.html":  # the System tab tells once that a saved address of Home Assistant itself was taken out
            ctx["ext_removed_ha"] = db.get_setting(conn, "ext.removed_ha", "") or ""
        ctx["google_help"] = db.get_setting(conn, "google.help", "0") == "1"
        mod = ctx.get("mod")
        if isinstance(mod, dict) and mod.get("addon_id") and "pages" in mod and ctx.get("v") is not None:
            # a page of an installed package: its root knows whose it is (``data-int``), and a package with approved own styles / code (``custom.css`` / ``custom.js``,
            # customassets.py) loads them here - on its own pages only, nowhere else
            ctx["int_id"] = mod["addon_id"]
            custom = mod.get("custom") or {}
            ctx["int_custom"] = [
                (kind, sha, f"/v/{ctx['v']['slug']}/pages/{mod['addon_id']}/_pkg/custom.{kind}?v={sha[:16]}.{customassets.REVISION}")
                for kind, sha in (("css", custom.get("css", "")), ("js", custom.get("js", "")))
                if sha
            ]
        ctx["ask_online"] = db.get_setting(conn, vehicle_status.MAP_SETTING, None) is None and auth_web._admin_ok(
            request
        )  # not answered yet
        ctx.setdefault("external_url", config.external_url())
        ctx["view_only"] = rights.view_only(conn, request)
        ctx["limited"] = rights.limited_now()
        ctx["is_admin"] = rights.is_admin(
            request
        )  # what belongs to the whole app (updates, packages, the server's facts) is shown to administrators only
        ctx["may_edit"] = rights.editable_areas(conn, ctx["v"]["id"] if ctx.get("v") else None)
        ctx["may_packages"] = rights.editable_packages(conn, ctx["v"]["id"] if ctx.get("v") else None)
        ctx["may_odo"] = ctx["may_edit"] is None or "overview" in ctx["may_edit"]  # (the odometer is typed on several pages)
        ctx["port_on"] = (
            ha.network_port()[1] is not None
        )  # a port is set: people sign in, and design and touch feedback are theirs; otherwise the system's
        me_id = (auth_web._acting_user(request, conn) or {"id": None})["id"] if rights.personal(request) else None
        theirs = userprefs.get(conn, me_id, "design")
        if theirs and theirs in themes.available():
            ctx["theme"] = theirs  # a person's own design (only with a port) ...
        own, own_accent = None, None
        shown_car = ctx.get("v")
        if shown_car is not None and "theme" in shown_car.keys():  # noqa: SIM118 (a Row: "in" would look at the values)
            own = shown_car["theme"]
            own_accent = shown_car["accent"] if "accent" in shown_car.keys() else None  # noqa: SIM118
        if (
            own is None and ctx.get("nav_vid") and not ctx.get("system_design")
        ):  # pages of a car that show no vehicle row (More, security ...) follow its design as well
            row = conn.execute("SELECT theme, accent FROM vehicles WHERE id = ?", (ctx["nav_vid"],)).fetchone()
            own, own_accent = (row["theme"], row["accent"]) if row else (None, None)
        own_set = bool(own) and own in themes.available()
        if own_set:  # ... and a car with its own design shows that one on its pages
            ctx["theme"] = own
        ctx["theme_scheme"], ctx["theme_bg"] = themes.meta(ctx["theme"])
        ctx["theme_attr"] = themes.attr(ctx["theme"])  # data-theme of the page; the designs with your own colour use the dark / light base
        ctx["theme_file"] = themes.base_of(ctx["theme"]) if themes.base_of(ctx["theme"]) != themes.DEFAULT else None
        ctx["accent_css"] = (
            themes.accent_css(
                (themes.clean_accent(own_accent) if own_set else None)  # the car's own colour, else the one of the system
                or themes.clean_accent(db.get_setting(conn, themes.ACCENT_SETTING, ""))
                or themes.DEFAULT_ACCENT,
                ctx["theme_scheme"],
            )
            if themes.is_custom(ctx["theme"])
            else ""
        )
        ctx["page_sizes"], ctx["page_size"] = lists.SIZES, lists.current_choice(conn, me_id)  # how many cards a list loads at a time
        mine = userprefs.get(conn, me_id, "haptics")  # the person's own choice wins
        ctx["haptics"] = (
            mine if mine is not None else db.get_setting(conn, "ui.haptics", "1")
        ) == "1"  # a soft tap when the bottom bar is used (iPhone)
        ctx["sweep"] = userprefs.sweep_on(conn, me_id)  # base.html: body[data-sweep] - the tiles of the start page drive in once (app.js)
        ctx["zoom_ok"] = userprefs.zoom_allowed(
            conn, me_id
        )  # False until a person allows it: the pages stay at 100 % (no pinch, no double tap) - base.html, app.css, embed.js
        active = conn.execute(
            "SELECT id, name, slug, plate, photo FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE"
        ).fetchall()
        active = rights.only_visible(conn, active)  # (rights per person: no car that was not given)
        app_car = _app_car(request, conn)
        vehicle = ctx.get("v")
        nav_vid = vehicle["id"] if vehicle else ctx.get("nav_vid", active[0]["id"] if active else None)
        if not vehicle and "nav_vid" not in ctx and request.url.path.rstrip("/") == "":
            nav_vid = None  # the start page where a car is chosen: no car is preselected, neither in the bar nor in the side bar
        named = conn.execute("SELECT name FROM vehicles WHERE id = ?", (nav_vid,)).fetchone() if nav_vid else None
        ctx["nav_vname"] = named["name"] if named else ""  # the car the navigation belongs to (also on pages without a car in the address)
        ctx["live_poll"] = f"/v/{vehicle['id']}/live-state" if vehicle and connectors.has_live_source(conn, vehicle["id"]) else None
        # what the page is drawn from: the first look of the poll is compared with it (without it, whatever came in during the first seconds was taken for the start)
        ctx["live_v"] = live_fingerprint(conn, vehicle["id"]) if ctx["live_poll"] else None
        if ctx.get("diag_page"):  # the Diagnosis page reads itself (static/diag.js)
            ctx["live_poll"] = None
        elif (
            ctx.get("diag_poll") and vehicle
        ):  # an open connection to the diagnostic plug: its own mark, asked more often (nav_web.security_diag)
            from . import diagsession

            ctx["live_poll"], ctx["live_every"] = ctx["diag_poll"], 1200
            ctx["live_v"] = f"{diagsession.revision(vehicle['id'])}.{live_fingerprint(conn, vehicle['id'])}"
        mode_row = conn.execute("SELECT fuel_type, energy_mode FROM vehicles WHERE id = ?", (nav_vid,)).fetchone() if nav_vid else None
        ctx["energy_mode"] = energy.mode(mode_row) if mode_row else "fuel"
        if ctx["energy_mode"] == "charge":  # same pages, charging wording
            t = i18n.translator(page_lang, charge=True)
        ctx["tabs"] = modules.vehicle_tabs(conn, nav_vid)
        ctx["fn_on"] = {
            m.key for m in ctx["tabs"]
        }  # what this car has switched on: a link to anything else would be a page that is not there
        from .nav_web import bundle_head, section_tabs

        ctx["section_tabs"] = ctx.get("section_tabs") or (section_tabs(conn, vehicle["id"], ctx.get("tab"), t) if vehicle else None)
        ctx["bundle_head"] = ctx.get("bundle_head") or (
            bundle_head(ctx.get("tab"), t) if ctx["section_tabs"] else None
        )  # the name of the whole group (or of the integration with its tab bar) is the title of each of its pages
        # the start page "/" is Home (also without a vehicle); every other page without a vehicle belongs to More
        current = (ctx.get("tab") or "more") if vehicle else ("overview" if request.url.path.rstrip("/") == "" else "more")
        open_points = navigation.open_points(conn, nav_vid)  # one look for the bar AND the side list of More
        ctx["nav_items"] = navigation.bar(conn, nav_vid, current, open_points)
        if ctx["energy_mode"] == "charge":  # the plug instead of the fuel pump
            for item in ctx["nav_items"]:
                if item["key"] == "fuel":
                    item["icon"] = "plug"
        more_href = f"/v/{nav_vid}/more" if nav_vid else "/more"
        ctx["setup_flow"] = request.url.path.startswith("/setup") or (
            request.url.path.rstrip("/") == "/vehicles/new" and not active
        )  # first-start pages: no navigation at all
        ctx["hide_nav"] = request.url.path.startswith("/setup") or bool(
            re.fullmatch(r"/v/[^/]+/setup", request.url.path.rstrip("/"))
        )  # only the guide's own pages - and the same step of a further car - have no navigation; the first "Add vehicle" keeps it
        on_more = any(i["key"] == "more" and i["on"] for i in ctx["nav_items"]) and not ctx["hide_nav"]
        ctx["back_href"] = slugs.pretty(conn, more_href) if on_more and request.url.path.rstrip("/") not in ("/more", more_href) else None
        # a page that leads somewhere has a FIXED Back: from the page itself (back_to) or from BACK_RULES - never an address from the link (Home Assistant answers 400)
        if ctx.get("back_to"):
            ctx["back_href"] = slugs.pretty(conn, ctx["back_to"])
        else:
            for pattern, target in BACK_RULES:
                hit = re.fullmatch(pattern, request.url.path.rstrip("/"))
                if hit:
                    ctx["back_href"] = slugs.pretty(conn, hit.expand(target))
                    break
        area = _addon_area(conn, request.url.path.rstrip("/")) if on_more else None
        if area and ADDON_PAGE.fullmatch(request.url.path.rstrip("/")) and not ctx.get("back_to"):
            ctx["back_href"] = slugs.pretty(
                conn, area
            )  # a page of ONE plugin: Back to its list (the list's own tabs keep their rules above)
        ctx["back_deep"] = bool(ctx.get("back_href")) and ctx["back_href"] != slugs.pretty(
            conn, more_href
        )  # deeper than More: Back stays visible on wide screens
        ctx["nav_choices"] = navigation.choices()
        if on_more:  # wide screens: "More" is a second navigation next to the page
            from .nav_web import marked_path, more_groups

            ctx["more_pane"] = more_groups(conn, nav_vid, t, open_points)
            ctx["more_cur"] = marked_path(
                ctx["more_pane"], slugs.pretty(conn, area or request.url.path), ctx.get("back_href")
            )  # inside the plugins / integrations area their entry stays marked; a page under another one (the diagnosis under Settings) marks that one
        ctx["switch_suffixes"] = (
            {sv["id"]: _switch_suffix_for(conn, sv["id"], _switch_suffix(request.url.path, on_more)) for sv in active}
            if len(active) > 1
            else {}
        )  # (where "change vehicle" leads, car by car)
        frame = appicon.frame_colours(
            ctx["v"]["id"] if ctx.get("v") else None, conn
        )  # (the colours of the frame: asked once, with this connection)
    ctx["app_car"] = app_car
    ctx["switch_vehicles"] = (
        active if len(active) > 1 else []
    )  # (a car's own web app only HIDES the sign: ``html.car-app`` + ``html.is-app`` in pc-core.css)
    ctx["switch_suffix"] = _switch_suffix(request.url.path, on_more)
    ctx.update(
        nav=_nav_section(request.url.path),
        icons=icon_set.ICONS,
        module_icon={**icon_set.MODULE_ICON, "fuel": "plug"} if ctx.get("energy_mode") == "charge" else icon_set.MODULE_ICON,
        base=request.state.base,
        units=units.of(ctx.get("v")),
        uof=units.of,
        _=t,
        lang=page_lang,
        languages=i18n.LANGUAGES,
        text_dir=i18n.LANGUAGES.get(page_lang, {}).get("dir", "ltr"),
        version=config.app_version(),  # (the side bar: the number this installation really has)
        docs_url=links.docs_url(page_lang),
        # the (?) behind a heading: the place of the manual for a topic, in the language of the app
        help_url=lambda topic: helplinks.url(page_lang, topic),
        docs_web_app=links.docs_url(page_lang, "web-app"),  # the page about the phone and the way from outside, in the language of the app
        project_url=links.PROJECT_URL,
        fdate=fdate,
        weekday=regional.weekday,
        fshort=fshort,
        ftime=regional.ftime,
        fdatetime=regional.fdatetime,
        flog=regional.flog,
        update_pending=appupdate.pending()
        if rights.is_admin(request)
        else {},  # (the notes of the side bar lead to pages of administrators)
        field_value=regional.field_value,
        date_placeholder=regional.placeholder,
        fnum=fnum,
        money_in=money_in,
        msg=request.query_params.get("m"),
        icon_base=f"{request.state.base}/v/{ctx['v']['slug'] or ctx['v']['id']}/icon" if ctx.get("v") else f"{request.state.base}/icon",
        manifest_url=f"{request.state.base}/v/{ctx['v']['slug'] or ctx['v']['id']}/manifest.webmanifest"
        if ctx.get("v")
        else f"{request.state.base}/manifest.webmanifest",
        icon_rev=appicon.revision(ctx["v"]["id"] if ctx.get("v") else None, frame),
        logo_custom=appicon.has_custom(
            ctx["v"]["id"] if ctx.get("v") else None
        ),  # (an own picture; a design with a colour of its own recolours the animated logo instead)
        logo_key=appicon._colour_key(frame),
        icon_rev_of=appicon.revision,
        has_icon=appicon.has_custom,
        energy_icon=entities.fuel_icon,
    )
    response = templates.TemplateResponse(request, name, ctx, status_code=status)
    response.body = glue.glue(notices.place(response.body.decode("utf-8"))).encode(
        "utf-8"
    )  # info, saved, warning, error: in the slot before the page is sent; a figure and its unit never part (glue.py)
    response.headers["content-length"] = str(len(response.body))
    return response


def go(request: Request, path: str, msg: str | None = None) -> RedirectResponse:
    with db.tx() as conn:
        path = slugs.pretty(conn, path)  # /v/3/... -> /v/my-car/...
    path, hash_, anchor = path.partition("#")  # the message belongs before the anchor, or it would become part of it
    if msg:
        path += ("&" if "?" in path else "?") + "m=" + quote(msg)
    return RedirectResponse(f"{request.state.base}{path}{hash_}{anchor}", status_code=303)


def vehicle_or_404(conn: sqlite3.Connection, vid: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    if row is None:
        raise HTTPException(404)
    return row


async def form_dict(request: Request) -> dict[str, str]:
    form = await request.form(max_fields=100_000)  # (a plugin may have as many rows as it needs; the body limit still caps the size)
    return {k: v for k, v in form.items() if isinstance(v, str)}


def vehicle_ctx(conn: sqlite3.Connection, vehicle: sqlite3.Row, tab: str) -> dict:
    return {"v": vehicle, "tab": tab, "odometer": summary.current_odometer(conn, vehicle["id"])}


def unit_for(fuel_type: str) -> str:
    return energy.unit_for(fuel_type)


def clean_filename(name: str) -> str:
    name = Path(name or "file").name
    return re.sub(r"[^\w.\- ]", "_", name)[:120] or "file"


# ------------------------------------------------------------------ dashboard & vehicles


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/")
def index(request: Request):
    with db.tx() as conn:
        if db.get_setting(conn, "setup.language") != "1":  # first start: ask for the language first
            return RedirectResponse(f"{request.state.base}/setup/language", status_code=303)
        me = auth_web._acting_user(request, conn)
        mine = _app_car(request, conn)
        if mine:  # the web app of one car: never a car list
            return RedirectResponse(f"{request.state.base}/v/{mine['slug']}", status_code=303)
        wanted = userprefs.start_vehicle(conn, me["id"] if me else None)
        seen = rights.visible_cars(conn)
        if wanted is not None and (seen is None or wanted in seen):  # this user chose a car to start with
            return RedirectResponse(f"{request.state.base}{slugs.pretty(conn, '/v/' + str(wanted))}", status_code=303)
        only = rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0").fetchall())
        if len(only) == 1:  # one vehicle: no vehicle list, go straight to it
            return RedirectResponse(f"{request.state.base}{slugs.pretty(conn, '/v/' + str(only[0]['id']))}", status_code=303)
    return vehicle_list(request, manage=False)  # two or more cars: just choose one


@app.get("/vehicles")
def vehicle_list(request: Request, manage: bool = True):  # Weiteres -> Vehicles: add, restore, save, delete
    with db.tx() as conn:
        vehicles = rights.only_visible(conn, conn.execute("SELECT * FROM vehicles ORDER BY archived, name COLLATE NOCASE").fetchall())
        cards = [summary.vehicle_summary(conn, v) for v in vehicles]
        for card in cards:
            vid = card["vehicle"]["id"]
            card["has_tasks"] = (  # (switched off, or not there for this person: no line)
                "tasks" not in modules.disabled(conn, vid)
                and conn.execute("SELECT 1 FROM tasks WHERE vehicle_id = ? LIMIT 1", (vid,)).fetchone() is not None
            )
    return render(
        request,
        "index.html",
        active=[c for c in cards if not c["vehicle"]["archived"]],
        archived=[c for c in cards if c["vehicle"]["archived"]],
        manage=manage or not any(not c["vehicle"]["archived"] for c in cards),  # no active car left: the full page again (add, reactivate)
        logo_only=not manage and any(not c["vehicle"]["archived"] for c in cards),  # choosing a car: nothing to navigate yet, only the logo
    )


def _trip_duration(trip) -> str:
    """'1 h 05 min' / '42 min' from the start and end time of a trip, or '' when they are not both known."""
    got = dict(trip) if trip else {}
    minutes = trips.minutes_between(got.get("start_time"), got.get("end_time"), got.get("date"), got.get("end_date"))
    if minutes is None:
        return ""
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


_NUMBER = re.compile(r"\s*(\d+(?:[.,]\d+)?)\s*([a-zA-Z\u00b3]*)\s*")
_HORSEPOWER = {"ps", "hp", "cv", "pk"}


def _number_with_unit(raw: str, units: set[str], label: str) -> tuple[float, str]:
    match = _NUMBER.fullmatch(raw)
    if not match or match.group(2).lower() not in units:
        raise FormError("err.number", label)
    return float(match.group(1).replace(",", ".")), match.group(2).lower()


def parse_power_kw(raw: str, label: str) -> int:
    """'110', '110 kW' or '150 PS' -> kW."""
    value, unit = _number_with_unit(raw, {"", "kw"} | _HORSEPOWER, label)
    kw = round(value / 1.35962) if unit in _HORSEPOWER else round(value)
    if not 0 < kw <= 2000:
        raise FormError("err.number", label)
    return kw


def parse_displacement(raw: str, label: str) -> int:
    """'1968', '1968 cm\u00b3', '1.968', '2.0' or '1,6 l' -> cm\u00b3 (a value up to 20 without a unit is read as litres)."""
    value, unit = _number_with_unit(raw, {"", "ccm", "cc", "cm3", "cm\u00b3", "l", "liter", "litre"}, label)
    ccm = round(value * 1000) if unit in {"l", "liter", "litre"} or (unit == "" and value <= 20) else round(value)
    if not 0 < ccm <= 20000:
        raise FormError("err.number", label)
    return ccm


def parse_build_date(raw: str, label: str) -> str:
    """ISO (what the date field sends) or 03.05.2020."""
    match = re.fullmatch(r"\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\s*", raw)
    if match:
        raw = f"{match[3]}-{int(match[2]):02d}-{int(match[1]):02d}"
    return entities.parse_date(raw, label)


def parse_energy(form: dict[str, str], vehicle: sqlite3.Row | None = None) -> dict:
    """The energies of a car as the form says them. They are chosen ONCE and then locked (``energy.locked``): a car that is locked keeps what it has - what is posted
    is ignored, so a crafted request changes nothing - and a new car, or one of before whose energy was never decided, has to name BOTH: the first energy and the second
    one (``fuel2_type`` is sent empty for "none" and not at all when nothing was chosen). Nothing is assumed."""
    if vehicle is not None and energy.locked(vehicle):
        return {"fuel_type": vehicle["fuel_type"], "fuel2_type": vehicle["fuel2_type"]}
    fuel_type = (form.get("fuel_type") or "").strip()
    if not fuel_type:
        raise FormError("err.required", "f.fuel_type")
    if fuel_type not in entities.FUEL_TYPES:
        raise FormError("err.choice", "f.fuel_type")
    if "fuel2_type" not in form:
        raise FormError("err.fuel2_pick", "f.fuel2_type")
    second = (form.get("fuel2_type") or "").strip()
    if second and second not in entities.SECOND_OF.get(fuel_type, ()):  # only what the first energy allows (entities.SECOND_OF)
        raise FormError("err.choice", "f.fuel2_type")
    return {"fuel_type": fuel_type, "fuel2_type": second or None, "energy_locked": 1}


def parse_vehicle(form: dict[str, str], vehicle: sqlite3.Row | None = None) -> dict:
    """The values of the vehicle form; ``vehicle`` is the car that is saved (None: a new one)."""
    name = form.get("name", "").strip()
    if not name:
        raise FormError("err.required", "f.name")
    values: dict = {"name": name[:80]}
    for key in ("make", "model", "variant", "plate", "color", "notes"):
        text = (form.get(key) or "").strip()[:500]
        values[key] = None if text in ("", "-", "–", "—") else text  # a lone dash means "empty"
    try:
        values["vin"] = vin_info.clean(form.get("vin"))  # pasted with spaces or hyphens
    except ValueError:
        raise FormError("err.vin", "f.vin") from None
    year = (form.get("year") or "").strip()
    if year:
        if not year.isdigit() or not 1886 <= int(year) <= date.today().year + 1:
            raise FormError("err.year", "f.year")
        values["year"] = int(year)
    else:
        values["year"] = None
    values.update(parse_energy(form, vehicle))
    tank = (form.get("tank_l") or "").strip()
    values["tank_l"] = entities.parse_float(tank, "f.tank") if tank else None
    kwh = (form.get("battery_kwh") or "").strip()
    values["battery_kwh"] = entities.parse_float(kwh, "f.battery_kwh") if kwh else None
    for key in ("model_type", "engine", "engine_code", "gearbox_code", "battery", "paint_code", "hsn", "tsn"):
        values[key] = (form.get(key) or "").strip()[:200] or None
    values["key_numbers"] = (form.get("key_numbers") or "").strip()[:2000] or None
    if "theme" in form:  # only the creation form and the Car tab send it: the passport form leaves the design alone
        chosen_theme = (form.get("theme") or "").strip()
        values["theme"] = chosen_theme if chosen_theme in themes.available() else None  # empty = like the system
    power = (form.get("power_kw") or "").strip()
    values["power_kw"] = parse_power_kw(power, "f.power_kw") if power else None
    displacement = (form.get("displacement_ccm") or "").strip()
    values["displacement_ccm"] = parse_displacement(displacement, "f.displacement") if displacement else None
    for key, options, label in (
        ("drivetrain", entities.DRIVETRAINS, "f.drivetrain"),
        ("transmission", entities.TRANSMISSIONS, "f.transmission"),
        ("body_type", entities.BODY_TYPES, "f.body_type"),
        ("emission_class", entities.EMISSION_CLASSES, "f.emission_class"),
        ("env_badge", entities.ENV_BADGES, "f.env_badge"),
        ("plug_ac", entities.PLUGS_AC, "f.plug_ac"),
        ("plug_dc", entities.PLUGS_DC, "f.plug_dc"),
    ):
        choice = (form.get(key) or "").strip()
        if choice and choice not in options:
            raise FormError("err.choice", label)
        values[key] = choice or None
    build_date = (form.get("build_date") or "").strip()
    values["build_date"] = parse_build_date(build_date, "f.build_date") if build_date else None
    first_reg = (form.get("first_reg") or "").strip()
    values["first_reg"] = parse_build_date(first_reg, "f.first_reg") if first_reg else None
    values["oil_spec"] = (form.get("oil_spec") or "").strip()[:200] or None
    oil = (form.get("oil_l") or "").strip()
    values["oil_l"] = entities.parse_float(oil, "f.oil_l") if oil else None
    for key, low, high in (
        ("seats", 1, 99),
        ("gross_weight_kg", 100, 99999),
        ("empty_weight_kg", 100, 99999),
        ("tow_braked_kg", 0, 99999),
        ("tow_unbraked_kg", 0, 99999),
        ("co2_g_km", 0, 999),
    ):
        raw = (form.get(key) or "").strip()
        if raw:
            if not raw.isdigit() or not low <= int(raw) <= high:
                raise FormError("err.number", "f." + key)
            values[key] = int(raw)
        else:
            values[key] = None
    chosen = (form.get("energy_mode") or "").strip()
    if chosen and chosen not in energy.MODES:
        raise FormError("err.choice", "f.energy_mode")
    values["energy_mode"] = chosen or None
    for key, label, high in (
        ("warn_pct", "f.warn_pct", 100),
        ("crit_pct", "f.crit_pct", 100),
        ("warn_range_km", "f.warn_range_km", 3000),
        ("crit_range_km", "f.crit_range_km", 3000),
        ("warn2_pct", "f.warn2_pct", 100),  # the second energy of a car with two
        ("crit2_pct", "f.crit2_pct", 100),
    ):
        raw = (form.get(key) or "").strip()
        if raw and not raw.isdigit():
            raise FormError("err.number", label)
        number = int(raw) if raw else None
        if number is not None and key.endswith("_km"):
            number = round(units.of().from_d(number))  # typed in the units shown, stored in km
        if number is not None and not 0 < number <= high:
            raise FormError("err.number", label)
        values[key] = number
    return values


async def save_photo(conn: sqlite3.Connection, vid: int, upload) -> None:
    """The photo field of the vehicle form: goes into the vehicle's photo/video library (see media.py)."""
    if upload is None or not getattr(upload, "filename", ""):
        return
    try:
        await media.store(conn, vid, upload)
    except media.MediaError as exc:
        raise FormError(exc.args[0], "f.photo") from exc


def _shown_vehicle(vehicle: sqlite3.Row) -> dict:
    """The vehicle as the form shows it: distances in the units chosen in Settings -> Region."""
    values = dict(vehicle)
    for key in ("warn_range_km", "crit_range_km"):
        if values.get(key) is not None:
            values[key] = round(units.of().d(values[key]))
    return values


def _source_vehicles() -> tuple[list, bool]:
    with db.tx() as conn:
        return sources.available_vehicles(conn), sources.demo_offered(conn)


def _open_inspection(conn: sqlite3.Connection, vid: int) -> bool:
    """The car has an inspection appointment that is not done yet."""
    return (
        conn.execute("SELECT 1 FROM appointments WHERE vehicle_id = ? AND kind = 'inspection' AND done = 0 LIMIT 1", (vid,)).fetchone()
        is not None
    )


def add_certificate_inspection(conn: sqlite3.Connection, vid: int, form: dict[str, str]) -> None:
    """The month of the next inspection that a scanned registration certificate names (``reg_inspection``, "2027-06", sent only while the switch of the scan
    card is on) becomes an appointment - when the car has no open inspection appointment yet: what is there stays."""
    month = (form.get("reg_inspection") or "").strip()
    if not re.fullmatch(r"(?:19|20)\d\d-(?:0[1-9]|1[0-2])", month) or _open_inspection(conn, vid):
        return
    title = i18n.translator(config.language())("kind.inspection")
    car = conn.execute("SELECT first_reg FROM vehicles WHERE id = ?", (vid,)).fetchone()
    every = inspection.repeat_years(
        car["first_reg"] if car else None, month
    )  # (the rule of the country at the age of the car: the same as the estimate)
    values = entities.parse_form(
        entities.APPOINTMENTS,
        {
            "kind": "inspection",
            "title": title,
            "due_date": month,
            "repeat_unit": "year",
            "repeat_every": str(every),
            "repeat_from_done": "1",
        },
    )  # (counted from the day it is done)
    entities.insert(conn, entities.APPOINTMENTS, vid, values)


def vehicle_form_page(request: Request, vehicle: sqlite3.Row | None, form: dict | None = None, error=None, status: int = 200):
    odometer = None
    has_inspection = False
    pass_photos: list[int] = []
    if vehicle is not None:
        with db.tx() as conn:
            odometer = summary.current_odometer(conn, vehicle["id"])
            has_inspection = _open_inspection(conn, vehicle["id"])
            pass_photos = [
                r["id"]
                for r in conn.execute(
                    "SELECT id FROM vehicle_media WHERE vehicle_id = ? AND kind = 'photo' ORDER BY id DESC", (vehicle["id"],)
                )
            ]
    shown = form or (_shown_vehicle(vehicle) if vehicle else {})  # a new car preselects nothing: the energy has to be chosen
    is_locked = vehicle is not None and energy.locked(vehicle)
    if is_locked:  # the energy of a car is chosen once: the form shows what the car has, whatever was typed before
        chosen = {"fuel_type": vehicle["fuel_type"], "fuel2_type": vehicle["fuel2_type"]}
    elif vehicle is not None and not form:  # a car of before, energy never decided: nothing is preselected
        chosen = {}
    else:
        chosen = shown
    return render(
        request,
        "vehicle_form.html",
        status=status,
        vehicle=vehicle,
        form=shown,
        energy_locked=is_locked,
        energy_open=vehicle is not None and not is_locked,  # the person still has to choose it
        eform=chosen,  # the energy as the tiles show it: ``fuel2_type`` is present once the second energy was chosen ("" = none)
        error=error,
        fuel_types=(
            *entities.FUEL_CHOICES,
            *(("hybrid",) if chosen.get("fuel_type") == "hybrid" else ()),
        ),  # "hybrid" is an older choice: offered only to a car that has it
        second_fuels=entities.SECOND_FUELS,
        second_of=entities.SECOND_OF,
        drivetrains=entities.DRIVETRAINS,
        transmissions=entities.TRANSMISSIONS,
        body_types=entities.BODY_TYPES,
        env_badges=entities.ENV_BADGES,
        emission_classes=entities.EMISSION_CLASSES,
        plugs_ac=entities.PLUGS_AC,
        plugs_dc=entities.PLUGS_DC,
        tab="edit" if vehicle else None,
        v=vehicle,
        odometer=odometer,
        open_group=re.sub(r"[^a-z]", "", request.query_params.get("open", ""))[:12],
        source_vehicles=_source_vehicles()[0],
        demo_offered=_source_vehicles()[1],
        reg_scan_on=receipt_available(),  # a photo of the registration certificate fills in the empty fields (needs text recognition on the server)
        odo_scan_on=receipt_available(),  # ... and a photo of the odometer fills in the reading of a new car (the same text recognition)
        has_inspection=has_inspection,
        pass_photos=pass_photos,
        insp_hint=inspection.first_reg_hint(i18n.translator(config.language())),
    )


@app.get("/vehicles/new")
def vehicle_new(request: Request):
    return vehicle_form_page(request, None)


@app.post("/vehicles")
async def vehicle_create(request: Request):
    raw = await request.form()
    form = {k: v for k, v in raw.items() if isinstance(v, str)}
    try:
        values = parse_vehicle(form)
        with db.tx() as conn:
            cols = list(values)
            vid = conn.execute(
                f"INSERT INTO vehicles ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                list(values.values()),
            ).lastrowid
            conn.execute("UPDATE vehicles SET slug = ? WHERE id = ?", (slugs.unique(conn, values["name"], vid), vid))
            await save_photo(conn, vid, raw.get("photo"))
            km = (form.get("odometer") or "").strip()
            if km:
                summary.add_odometer(conn, vid, round(units.of().from_d(entities.parse_distance(km, "f.odometer"))))
            add_certificate_inspection(conn, vid, form)
            home_widgets.new_car(conn, vid)
    except FormError as exc:
        return vehicle_form_page(request, None, form, exc.args, 400)
    events.changed()
    return after_vehicle_created(request, vid, ask=True)


def after_vehicle_created(request: Request, vid: int, ask: bool = False):
    """Where a new car goes next. ``ask``: a car made with the form is asked what it needs, like the first one in the guide (a restored car brings its own choice)."""
    with db.tx() as conn:
        first_run = (
            auth_web.setup_pending(conn)
            and not accounts.has_users(conn)
            and conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 1
        )
    if first_run:  # first car created: ask how the UI will be used (only in Home Assistant, or also from outside with a login)
        return go(request, "/setup/functions")  # step 3 of the guide; then the access step; after setup "/" leads to the only vehicle
    if ask:
        with db.tx() as conn:
            db.set_setting(
                conn, f"setup.new.{vid}", str(int(time.time()))
            )  # the car is still in its first step: its *Cancel* may take it away again
        return go(request, f"/v/{vid}/setup")  # the same step as the first car has in the guide: functions and extras
    return go(request, f"/v/{vid}", "saved")


def live_fingerprint(conn: sqlite3.Connection, vid: int) -> str:
    """A short marker of everything a page with live values shows: the values, the odometer, the newest report, the state of the diagnosis and what the plugin
    says while it waits. It changes when one of them does. A page carries the marker of the moment it was drawn (``data-live-v``) and the poll brings the marker
    of now (``/v/<id>/live-state``): they differ when something came in after the page was drawn - also in its very first seconds."""
    rows = conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ? ORDER BY key", (vid,)).fetchall()
    # while the car drives, a report with unchanged values is news too: the seconds behind "Live" start again
    beat = max((r["updated"] for r in rows), default="") if any(r["key"] == "ignition" and r["value"] == "on" for r in rows) else ""
    odo = summary.current_odometer(conn, vid)
    # (a report that arrives is news too)
    scan = conn.execute("SELECT MAX(id) AS n FROM vehicle_scans WHERE vehicle_id = ?", (vid,)).fetchone()["n"]
    wait = scans.stage(
        conn, vid
    )  # (so is the end of a wait: the Diagnosis tab says that the car did not answer - and every step on the way: sent, taken up, reading, stalled)
    waits = wait["phase"]
    # (and what the plugin says while the tab waits: the clock, the control units that appear)
    said = scans.progress(conn, vid) if waits in ("waiting", "silent") else None
    now_live = vehicle_status.rows(conn, vid)
    spot = vehicle_status.location(now_live, i18n.translator(config.language()))
    if spot:
        from . import places

        beat += f"|{spot['live_age'] is not None}|{places.here_cached(conn, float(spot['lat']), float(spot['lon']))}"
    beat += f"|{soot.hot(now_live)}|{vehicle_status.connected(now_live)}"  # (a car that falls silent: the page stops glowing and showing a gear)
    beat += (
        f"|{vehicle_status.ignition_off_now(now_live)}"  # (the hint *ignition off* of the live connection goes when that word grows old)
    )
    vd = home_widgets.vehicle_data(conn, vid)
    raw = (
        repr([(r["key"], r["value"]) for r in rows])
        + repr([v["text"] for v in home_widgets.tile_values(conn, vid).values()])  # (the values plugins put into Vehicle data)
        + beat
        + str(odo)
        + f"|{scan}|{waits}|{wait['stage']}|{wait['quiet']}|{wait['reason']}|{said}"
        + owndata.marker(conn, vid, vd.chosen or ",".join(vd.extra))
    )
    return hashlib.sha1(raw.encode()).hexdigest()[:12]  # noqa: S324 (a change marker, not security)


@app.get("/v/{vid}/live-state")
def live_state(request: Request, vid: int):
    """The marker of the live values (``live_fingerprint``); the page of a car with a live source polls it and reads itself again when it changes."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        return JSONResponse({"v": live_fingerprint(conn, vid)})


def _deep(layout: list, key: str) -> int | None:
    """How many rows the detailed level of a tile shows, as chosen in its settings."""
    return summary.deep_count(next((w.opts.get("count", "") for w in layout if w.key == key), ""))


def _week_km(conn: sqlite3.Connection, vid: int) -> tuple[list[tuple[str, float]], float]:
    """Kilometres of the trips of the last seven days (oldest first, with the short weekday) and their sum, for the trips widget."""
    today = date.today()
    days = [today - timedelta(days=n) for n in range(6, -1, -1)]
    per_day = {d.isoformat(): 0.0 for d in days}
    for r in conn.execute(
        "SELECT date, distance_km, start_km, end_km FROM trips WHERE vehicle_id = ? AND date >= ?", (vid, days[0].isoformat())
    ):
        both = r["start_km"] is not None and r["end_km"] is not None  # (with one reading only, how far is not known)
        km = r["distance_km"] if r["distance_km"] is not None else (r["end_km"] - r["start_km"] if both else 0)
        if r["date"][:10] in per_day and km and km > 0:
            per_day[r["date"][:10]] += float(km)
    t = i18n.translator(config.language())
    short = [
        t(f"ta.{day}") for day in ("mo", "tu", "we", "th", "fr", "sa", "su")
    ]  # the short weekdays of the language, not the ones of the machine
    rows = [(short[d.weekday()], per_day[d.isoformat()]) for d in days]
    return rows, sum(per_day.values())


def _odometer_stats(conn: sqlite3.Connection, vid: int) -> dict | None:
    """What the odometer widget shows besides the figure: the kilometres of the last six months as small bars (with the month names) - and nothing
    more, the tile stays calm. None when nothing is known."""
    shown = units.of()
    names = i18n.month_names(config.language())
    months = fuelstats.kilometres(conn, vid, "month", 6)
    bars = charts.mini_bars_svg([(names[int(key[5:7]) - 1], shown.d(km) if km else 0.0) for key, km in months], slim=True, mark_last=True)
    if not bars:
        return None
    return {"bars": bars, "months": [names[int(key[5:7]) - 1][:3] for key, _km in months]}


def _recent_service(conn: sqlite3.Connection, vid: int) -> list[sqlite3.Row]:
    """The Workshop tile: the last five jobs that were done."""
    return conn.execute("SELECT * FROM service WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 5", (vid,)).fetchall()


def _last_trip(conn: sqlite3.Connection, vid: int) -> sqlite3.Row | None:
    """The Trips tile: the last trip."""
    return conn.execute(
        "SELECT date, distance_km, start_km, end_km, start_time, end_time, end_date FROM trips WHERE vehicle_id = ? ORDER BY date DESC, start_time DESC, id DESC LIMIT 1",
        (vid,),
    ).fetchone()


def _earlier_trips(conn: sqlite3.Connection, vid: int) -> list[sqlite3.Row]:
    """The Trips tile, detailed level: the three trips before the last one."""
    return conn.execute(
        "SELECT date, distance_km, start_km, end_km FROM trips WHERE vehicle_id = ? ORDER BY date DESC, start_time DESC, id DESC LIMIT 3 OFFSET 1",
        (vid,),
    ).fetchall()


def _earlier_fill_ups(conn: sqlite3.Connection, vid: int) -> list[sqlite3.Row]:
    """The Fuel tile, detailed level: the three fill-ups of the first fuel before the last one."""
    return conn.execute(
        "SELECT date, amount, price_total FROM fuel WHERE vehicle_id = ? AND COALESCE(fuel_kind, 'main') = 'main' ORDER BY date DESC, id DESC LIMIT 3 OFFSET 1",
        (vid,),
    ).fetchall()


def _costs_tile(conn: sqlite3.Connection, vid: int) -> dict:
    """The Costs tile: what the car cost this month and since January (the figures of the cost page)."""
    today = date.today()
    rows = fuelstats.costs(conn, vid, "month", today.month, today)
    sums = [sum(v for k, v in r.items() if k != "key") for r in rows]
    return {"month": sums[-1], "year": sum(sums), "year_no": today.year}


def _last_fill_up(conn: sqlite3.Connection, vid: int) -> sqlite3.Row | None:
    """The Fuel tile: the last fill-up of the FIRST fuel (the unit of the tile is its unit - a gas fill-up of a bi-fuel car is no "last fill-up" here)."""
    return conn.execute(
        "SELECT date, amount, odometer_km, price_total FROM fuel WHERE vehicle_id = ? AND COALESCE(fuel_kind, 'main') = 'main' ORDER BY date DESC, id DESC LIMIT 1",
        (vid,),
    ).fetchone()


def _driving_style_tile(conn, vid: int, request: Request, asked: str) -> dict:
    """The Home tile of the driving style: ``asked`` = whose drives (widgets.WHO). ``who``: the driver it is about ("" = everybody, also when nobody knows who
    looks); ``narrows``: the car has drivers, so the link to the analysis says whose it shows - the same choice stands there."""
    name = tripnames.mine(conn, signed_in_name(request)) if asked == "me" else asked[2:] if asked.startswith("d:") else ""
    shown, theirs = tripnames.driven_by(conn, vid, name) if name else ("", [])
    told = {"days": 30, "who": shown or name, "narrows": bool(tripnames.driven(conn, vid))}
    if name and not theirs:  # (no drive carries that name: neither the tile nor a page behind it may show everybody's figures under it)
        return {"ready": False, "nowhere": True, **told}
    return {**drivestyle.report(conn, vid, 30, budget=40, drivers=theirs or None), **told}


@app.get("/v/{vid}")
def vehicle_overview(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        s = summary.vehicle_summary(conn, vehicle)
        hero_media = media.active(conn, vid)
        hero_poster = bool(
            hero_media and hero_media["kind"] == "video" and media.poster_of(vid, hero_media).is_file()
        )  # the picture that stands in for the video
        from . import addons as _addons

        installed = _addons.list_for(conn, vid)  # built ONCE for the page: the widgets, their values and the reminders only read it
        layout = home_widgets.layout(conn, vid, installed)
        # The tiles this page DRAWS: vehicle.html leaves out the tile of a function that is switched off (the rule of its first loop), so nothing is worked out for
        # such a tile - a car that does not use a function pays nothing for it. ``shown``: the drawn ones the person has on (a hidden tile has no data, not even
        # in the edit mode). Cheap tiles that exist only with data (soot filter, battery, engine) are worked out for ``drawn``: else the eye of the edit mode
        # could never bring a hidden one back.
        tabs = {m.key for m in modules.vehicle_tabs(conn, vid)}
        drawn = {w.key for w in layout if not w.module or w.module in tabs}
        shown = {w.key for w in layout if w.on} & drawn
        recent_service = _recent_service(conn, vid) if "service" in drawn else []
        appt = (
            summary.appointment_outlook(conn, vid, deep=_deep(layout, "appointments")) if "appointments" in drawn else None
        )  # the Appointments tile: only dates, what is coming first, three at most
        work = (
            summary.workshop_outlook(conn, vid, s["odometer"], deep=_deep(layout, "service")) if "service" in drawn else None
        )  # the Workshop tile: the jobs of the plan
        last_trip = _last_trip(conn, vid) if "trips" in drawn else None
        last_fuel = _last_fill_up(conn, vid) if "fuel" in drawn else None
        earlier_trips = _earlier_trips(conn, vid) if last_trip else []
        earlier_fuel = _earlier_fill_ups(conn, vid) if last_fuel else []
        has_tasks = conn.execute("SELECT 1 FROM tasks WHERE vehicle_id = ? LIMIT 1", (vid,)).fetchone() is not None
        odo_next = summary.next_service_km(conn, vid, s["odometer"])
        from . import reminders as _rem

        reminders = _rem.status(conn, vid, installed)
        trip_time = _trip_duration(last_trip)
        # the two fuel tiles: ONE pass over the fill-ups serves the figures and the small chart of the consumption
        intervals = fuelstats.intervals(conn, vid) if "fuel_avg" in drawn else []
        stats = fuelstats.overall(conn, vid, ivs=intervals) if "fuel_avg" in drawn else {}
        cons_pts = [i.per_100 for i in intervals][-10:]
        earlier_cons = intervals[-4:-1][::-1]
        price_pts = [v for _d, v in fuelstats.price_series(conn, vid)][-10:] if "fuel" in drawn else []
        spark_cons = charts.spark_svg(cons_pts)
        spark_price = charts.spark_svg(price_pts)
        # what the small charts say, in a line under each (the widgets Fuel and Average consumption): how many fill-ups, the last price / the range
        price_cap = {"n": len(price_pts), "last": price_pts[-1]} if len(price_pts) >= 2 else None
        cons_cap = {"n": len(cons_pts), "lo": min(cons_pts), "hi": max(cons_pts)} if len(cons_pts) >= 2 else None
        odo_wd = _odometer_stats(conn, vid) if "odometer" in shown else None  # only worked out for a widget that is shown
        per_day = summary.km_per_day(conn, vid) if shown & {"odometer", "fuel"} else None
        ds_wd = (
            _driving_style_tile(conn, vid, request, next(w.opts.get("who", "all") for w in layout if w.key == "drivestyle"))
            if "drivestyle" in shown
            else None
        )  # the driving style of the last 30 days: only for a tile that is shown, from the figures kept per drive
        st_wd = (
            shorttrips.report(conn, vid) if "shorttrips" in shown else None
        )  # the short trips of a diesel: only for a tile that is shown
        tr_wd = (
            traffic.present(traffic.view(conn, vid, write_pending=False), fnum, i18n.translator(config.language()))
            if "traffic" in shown
            else None
        )  # the data traffic of the car: only for a tile that is shown
        wallbox_card = (
            wallbox.page(conn, vid, vehicle_status.rows(conn, vid), i18n.translator(config.language(), charge=True))
            if energy.mode(vehicle) == "charge" and "wallbox" in shown
            else None
        )  # the tile of the wallbox: worked out only for a car that is charged and a Home that shows it
        week_bars, week_km = "", 0.0
        if "trips" in drawn:
            week_rows, week_km = _week_km(conn, vid)
            week_bars = charts.mini_bars_svg([(label, units.of().d(km)) for label, km in week_rows])
        cons_delta = (stats["last_per_100"] - stats["avg_per_100"]) if stats.get("last_per_100") and stats.get("avg_per_100") else None
        live_rows = vehicle_status.rows(conn, vid)
        adblue_wd = ahead.adblue(work, live_rows, warnbar.load(conn, vid)["limits"]["adblue_km"])
        tank_range = None if energy.mode(vehicle) == "charge" else ahead.fresh_range(live_rows)
        dpf_wd = (
            soot.report(live_rows, next(w.opts for w in layout if w.key == "dpf"), soot.regens(conn, vid)) if "dpf" in drawn else None
        )  # the soot filter of a diesel: the figures the car reports, the limits the person wrote into the widget settings
        battery_wd = (  # the 12 V battery: voltage and charge level, their last days, yellow below the limits of the warning bar
            battery12.report(live_rows, battery12.days(conn, vid), warnbar.load(conn, vid)["limits"]) if "battery" in drawn else None
        )
        t = i18n.translator(config.language(), charge=energy.mode(vehicle) == "charge")
        if dpf_wd:  # (the detailed level of the soot filter's tile: the filter as a drawing)
            dpf_wd["fig"] = soot.figure(dpf_wd, live_rows, cardata.pick(live_rows, t, soot.MORE))
        level = vehicle_status.levels(live_rows, vehicle, energy.mode(vehicle))  # a car with two energies: each one from its own reading
        hero = vehicle_status.hero_range(
            live_rows,
            t,
            vehicle["battery_kwh"] if vehicle["fuel_type"] == "electric" else vehicle["tank_l"],
            unit_for(vehicle["fuel_type"]),
            energy.mode(vehicle),
            level["main"]
            if level["main"] is not None or len(energy.kinds(vehicle)) == 1
            else {"pct": None, "amount": None},  # two energies: the first one is never read from the other one's value
        )
        tank_info = level["main"]
        second_info = None  # the second energy next to the first: the battery of a plug-in hybrid, the petrol tank of a range extender
        if level["second"] is not None:
            second = energy.kinds(vehicle)[1]
            second_info = {
                **level["second"],
                "electric": second["electric"],
                "unit": second["unit"],
                "state": energy.state2(vehicle, level["second"]["pct"]),
                "range_km": vehicle_status.electric_range(live_rows) if second["electric"] else None,
            }
        if not hero and (est := fuelstats.estimate_range(conn, vehicle)):
            hero = {
                "km": est["km"],
                "pct": None,
                "liters": None,
                "unit": unit_for(vehicle["fuel_type"]),
                "when": None,
                "estimated": True,
                "est_pct": est["pct"],
                "est_liters": est["liters"],
                "since": est["since"],
            }  # (for the eye only: levels and warnings go by the km)
        if hero:
            hero["state"] = energy.state(vehicle, hero["pct"], hero["km"])
            both = energy.kinds(vehicle)
            if (
                len(both) == 2 and both[0]["electric"]
            ):  # a range extender: its battery is the big figure, so the range on the battery alone belongs to it
                hero["electric_range"] = vehicle_status.electric_range(live_rows)
        costs_wd = _costs_tile(conn, vid) if "costs" in drawn else None
        pl = plprices.info(conn, vehicle, countries.current()) if "fuel" in shown else None
        warn_items = warnbar.build(
            conn=conn,
            vehicle=vehicle,
            summary=s,
            live=live_rows,
            t=t,
            hero=hero,
            second=second_info,
            scan=scans.attention(conn, vid) if "security" not in modules.disabled(conn, vid) else None,
            messages_n=len(vehicle_status.car_messages(live_rows, t)),
            opts=next((w.opts for w in layout if w.key == "dpf"), {}),
            units_=units.of(),
            fnum=fnum,
            plans=reminders,
        )  # the warning bar under the car: only what needs a look (docs/guide.md), or all fields with made-up values in the preview
        return render(
            request,
            "vehicle.html",
            warn_items=warn_items,
            warn_all=warnbar.all_fields(conn, vid, t, units.of(), fnum, live_rows, reminders),
            warn_limits=warnbar.editor_limits(conn, vid, t, units.of(), config.language()),
            costs_wd=costs_wd,
            pl=pl,
            energy_open=not energy.locked(vehicle),  # the energy of the car was never chosen: a tile asks for it
            odo_next=odo_next,
            reminders=reminders,
            trip_time=trip_time,
            spark_cons=spark_cons,
            spark_price=spark_price,
            price_cap=price_cap,
            cons_cap=cons_cap,
            week_bars=week_bars,
            week_km=week_km,
            cons_delta=cons_delta,
            hero_badges=vehicle_status.hero_badges(live_rows, t),
            widgets=layout,
            odo_wd=odo_wd,
            adblue_wd=adblue_wd,
            refuel_days=ahead.refuel_days(tank_range, per_day),
            km_year=ahead.km_year(per_day),
            ds_wd=ds_wd,
            st_wd=st_wd,
            tr_wd=tr_wd,
            dpf_wd=dpf_wd,
            battery_wd=battery_wd,
            wallbox=wallbox_card,
            hero_range=hero,
            odo_scan_on=receipt_available(),
            start_rows=startlist.rows(
                conn, vid, tabs, receipt_available()
            ),  # the Get started list: the steps that are still open (nothing when all are done)
            odo_from_car=summary.odometer_from_car(conn, vid),
            odo_in_widget=summary.current_odometer(conn, vid) is not None
            and any(w.key == "odometer" and w.on and w.design == "plate" for w in layout),  # the plate lives in its tile, not under the car
            odo_odd=any(r["odd"] for r in summary.odometer_readings(conn, vid, 400)),
            tank_info=tank_info,
            second_info=second_info,
            tank_unit=unit_for(vehicle["fuel_type"]),
            hero_media=hero_media,
            hero_poster=hero_poster,
            **{f"media_{k}": val for k, val in media.panel(conn, vid).items()},
            fresh_ago=vehicle_status.freshness(live_rows, t),
            fresh_at=vehicle_status.last_signal(live_rows),
            fresh_connected=vehicle_status.connected(live_rows),
            closure_open=len(vehicle_status.open_closures(live_rows)) + len(vehicle_status.car_messages(live_rows, t)),
            scan_attn=scans.attention(conn, vid)
            if "security" not in modules.disabled(conn, vid)
            else None,  # the fault codes of the newest scan
            car_warnings=messages.annotate(conn, vid, vehicle_status.car_messages(live_rows, t), t, live_rows)[0],
            sec_tile=vehicle_status.security_tile(live_rows, t),  # the Security tile in its detailed level
            car_data_max=cardata.MAX_ROWS,
            # worked out also while the tile is hidden: it stays on the page for the eye of *Edit page*, and the ticked values may all be own channels
            car_data=cardata.rows(
                live_rows,
                t,
                unit_for(vehicle["fuel_type"]),
                next((w.opts["channels"] for w in layout if w.key == "car_data"), ""),
                odometer=s["odometer"],
                own=(own := owndata.rows(conn, vid, t, installed, admin=addons_web._may_manage(request)))
                + home_widgets.plugin_rows(conn, vid, installed, own, (vd := home_widgets.vehicle_data(conn, vid, installed)).skip),
                extra=vd.extra,
            ),
            drive=_running_drive(conn, vid, where := vehicle_status.location(live_rows, t)),
            place=_place_with_route(conn, _place_with_names(conn, where), request),
            map_tiles=vehicle_status.map_tiles_enabled(conn),
            last_trip=last_trip,
            last_fuel=last_fuel,
            earlier_trips=earlier_trips,
            earlier_fuel=earlier_fuel,
            earlier_cons=earlier_cons,
            tank_pct=(level.get("main") or {}).get("pct"),
            has_tasks=has_tasks,
            **vehicle_ctx(conn, vehicle, "overview"),
            s=s,
            recent_service=recent_service,
            stats=stats,
            appt=appt,
            work=work,
            unit=unit_for(vehicle["fuel_type"]),
        )


def receipt_available() -> bool:
    """Text recognition is installed on this server: a photo of the odometer or a receipt can be read."""
    from . import receipt as _receipt

    return _receipt.available()


@app.get("/v/{vid}/start/{key}")
def start_open(request: Request, vid: int, key: str):
    """The LINK of a row of the Get started list: the server notes the row as opened (startlist.py) and sends the person on to the page of the row (or the place of the manual,
    which opens in a new window). So it does not depend on a script, or on a request that has to survive the page being left (a phone app, a webview ...)."""
    row = startlist.ROWS.get(key)
    if row is None:
        raise HTTPException(404)
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
        startlist.mark_seen(conn, vid, key)
    if row.help:
        return RedirectResponse(helplinks.url(config.language(), row.help), status_code=303)
    return go(request, f"/v/{slug}{row.path}")


@app.post("/v/{vid}/start/{key}")
def start_opened(vid: int, key: str):
    """A row of the Get started list on Home was opened (app.js tells the server in the moment of the click, and takes the row off the page): it leaves the list for
    good (startlist.py). The link of the row stays what it was - a page of the car, or a place of the manual that opens in a new window."""
    if key not in startlist.ROWS:
        raise HTTPException(404)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        startlist.mark_seen(conn, vid, key)
    return Response(status_code=204)


@app.post("/v/{vid}/odometer")
async def odometer_add(request: Request, vid: int):
    form = await form_dict(request)
    try:
        km = int(entities.parse_distance(form.get("odometer_km", ""), "f.odometer"))
        when = entities.parse_date(form["date"], "f.date") if form.get("date") else None
    except FormError as exc:
        return go(request, f"/v/{vid}", exc.args[0])
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        summary.add_odometer(conn, vid, km, when)
    events.changed()
    return go(request, f"/v/{vid}", "saved")


@app.post("/v/{vid}/odometer/quick")
async def odometer_quick(request: Request, vid: int):
    """The quick entry under the odometer on the dashboard: the number as the car shows it (miles in a car shown in miles), saved as kilometres.
    A number below the last reading or far above it is not saved before the person confirmed it: the odometer never runs backwards by a slip."""
    form = await form_dict(request)
    typed = (form.get("odometer") or "").replace(" ", "")
    try:
        shown = entities.parse_distance(typed, "f.odometer")
    except FormError as exc:
        return go(request, f"/v/{vid}", exc.args[0])
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        u = units.of(vehicle)
        km = round(u.from_d(shown))
        if not 0 < km < 10_000_000:
            return go(request, f"/v/{vid}", "err.number")
        last = summary.current_odometer(conn, vid)
        why = "" if last is None else ("lower" if km < last else ("high" if km > last + summary.MAX_JUMP_KM else ""))
        if why and form.get("confirm") != "1":
            return render(
                request,
                "odometer_confirm.html",
                **vehicle_ctx(conn, vehicle, "overview"),
                hide_hero=True,
                value=typed,
                why=why,
                new_shown=fnum(u.d(km)),
                last_shown=fnum(u.d(last)),
            )
        summary.add_odometer(conn, vid, km)
    events.changed()
    return go(request, f"/v/{vid}", "saved")


def odometer_home(conn: sqlite3.Connection, vid: int) -> str:
    """Where the list of odometer readings is for this car: a window of the trips page - or, while the trips are switched off for the car (a new car starts
    without them), a page of its own that no menu lists."""
    return f"/v/{vid}/odometer" if "trips" in modules.disabled(conn, vid) else f"/v/{vid}/trips?tab=odometer"


ODO_MONTHS = 3  # months per batch of the list of readings (a heavy car has some hundred readings a month: three keep the first page small and quick, the next batch loads while scrolling)


def odometer_ctx(conn: sqlite3.Connection, vid: int, request: Request) -> dict:
    """What the list of odometer readings needs (templates/_odometer_readings.html): the readings month by month - the months load in batches like every
    list (``?opage=``) - and, with the first batch, the small chart of the whole history."""
    readings = summary.odometer_readings(conn, vid)
    names = i18n.month_names(config.language())
    months = summary.odometer_months(readings, names)
    pages = max(1, -(-len(months) // ODO_MONTHS))
    try:
        page = min(max(int(request.query_params.get("opage", "1")), 1), pages)
    except ValueError:
        page = 1
    return {
        "odo_from_car": summary.odometer_from_car(conn, vid),
        "odo_scan_on": receipt_available(),
        "odo_months": months[(page - 1) * ODO_MONTHS : page * ODO_MONTHS],
        "odo_total": len(readings),
        "odo_pager": {"page": page, "pages": pages, "total": len(months), "size": ODO_MONTHS},
        "odo_chart": summary.odometer_chart(readings, names) if page == 1 else None,
        "odo_odd_n": sum(1 for r in readings if r["odd"]),
        "odo_check": [r for r in readings if r["odd"]][
            :12
        ],  # the ones that do not fit, on top of the list: nobody has to look for them in the months
    }


@app.get("/v/{vid}/odometer")
def odometer_history(request: Request, vid: int):
    """The list of odometer readings: a window of the trips page - or, for a car whose trips are switched off, a page of its own (listed in no menu). Every
    link to the list - the back of the counter box, the note that a reading does not fit, old addresses - comes here."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        home = odometer_home(conn, vid)
        if not home.endswith("/odometer"):
            return go(request, home)
        return render(
            request,
            "odometer_page.html",
            **vehicle_ctx(conn, vehicle, "overview"),
            hide_hero=True,
            back_to=f"/v/{vid}",
            **odometer_ctx(conn, vid, request),
        )


@app.post("/v/{vid}/odometer/{row_id}/delete")
async def odometer_delete(request: Request, vid: int, row_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        conn.execute("DELETE FROM odometer WHERE id = ? AND vehicle_id = ?", (row_id, vid))
        home = odometer_home(conn, vid)
    events.changed()
    return go(request, home, "deleted")


@app.get("/v/{vid}/vehicle")
def vehicle_edit(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        startlist.visited(conn, vid, "edit")
        if request.query_params.get("mode") == "form":
            return vehicle_form_page(request, vehicle)
        return render(
            request,
            "vehicle_data.html",
            v=vehicle,
            energy_open=not energy.locked(vehicle),
            tab="edit",
            hide_hero=True,  # the page has its own hero card
            odometer=summary.current_odometer(conn, vid),
            odo_from_car=summary.odometer_from_car(conn, vid),
            vin_year=None if vehicle["year"] else vin_info.model_year(vehicle["vin"]),
            car_age=summary.age_years(vehicle["first_reg"] or vehicle["build_date"]),
            pace_year=ahead.km_year(summary.km_per_day(conn, vid)),  # (the same figure as on the odometer tile of the Dashboard)
            picture=media.passport_picture(conn, vid, vehicle["pass_picture"]),
            insp=(coming := summary.next_inspection(conn, vid)),  # (None also for a person who may not see the appointments)
            insp_days=(date.fromisoformat(coming["due_date"][:10]) - summary.today()).days if coming else None,
            insp_estimate=None if coming else _iso(summary.inspection_estimate(vehicle["first_reg"])),
            env_badges=entities.ENV_BADGES,
            emission_classes=entities.EMISSION_CLASSES,
            equip=equipment.groups(conn, vid, config.language()),
            equip_status=equipment.STATUSES,
            picker_icons=icon_set.PICKER_ICONS,
        )


@app.post("/v/{vid}/vehicle")
async def vehicle_update(request: Request, vid: int):
    raw = await request.form()
    form = {k: v for k, v in raw.items() if isinstance(v, str)}
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        try:
            values = parse_vehicle(form, vehicle)
            if rights.limited(request):  # (design and warning levels are settings of the car, not its data)
                for key in ("theme", "energy_mode", "warn_pct", "crit_pct", "warn_range_km", "crit_range_km", "warn2_pct", "crit2_pct"):
                    values.pop(key, None)
            values["vin_verified"] = (
                vehicle["vin_verified"] if values["vin"] == vehicle["vin"] else 0
            )  # another VIN: the car has not confirmed it yet
            sets = ", ".join(f"{k} = ?" for k in values)
            conn.execute(f"UPDATE vehicles SET {sets} WHERE id = ?", [*values.values(), vid])
            renamed = values["name"] != vehicle["name"]
            new_slug = slugs.unique(conn, values["name"], vid)
            conn.execute("UPDATE vehicles SET slug = ? WHERE id = ?", (new_slug, vid))
            await save_photo(conn, vid, raw.get("photo"))
            if "pass_picture" in form:
                media.set_passport_picture(conn, vid, form["pass_picture"])
            if rights.allows(conn, request, vid, "appointments", "edit"):  # (the scan may offer the next inspection as an appointment)
                add_certificate_inspection(conn, vid, form)
        except FormError as exc:
            return vehicle_form_page(request, vehicle, form, exc.args, 400)
    if renamed:
        publisher.rebuild([vid])  # Home Assistant builds an entity ID from the name only once: a renamed car gets its entities anew
    events.changed()
    return go(
        request, f"/v/{new_slug}/vehicle", "saved"
    )  # every Save of the form saves everything that changed - and the page falls back to the passport


def _car_tab(vehicle, anchor: str = "") -> str:
    return f"/settings/car?car={vehicle['slug'] or vehicle['id']}{'#' + anchor if anchor else ''}"


@app.post("/v/{vid}/theme")
async def vehicle_theme(request: Request, vid: int):
    """The design of ONE car (empty = like the system); chosen on the Car tab of the settings."""
    form = await form_dict(request)
    choice = form.get("theme", "")
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        conn.execute("UPDATE vehicles SET theme = ? WHERE id = ?", (choice if choice in themes.available() else None, vid))
    return go(request, _car_tab(vehicle, "theme"), "saved")


@app.post("/v/{vid}/warnbar/field")
async def vehicle_warnbar_field(request: Request, vid: int):
    """The warning bar of ONE car, edited on its dashboard (warnbar.py): ``id`` with ``on`` (1 / 0) and / or its limits ``lim_<key>`` (as typed, in the shown units);
    What is not sent stays as it is. Answers with the limits of that field as they are stored now."""
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        limits = warnbar.change(
            conn,
            vid,
            units.of(),
            form.get("id", ""),
            on=form["on"] == "1" if "on" in form else None,
            limits={k.removeprefix("lim_"): v for k, v in form.items() if k.startswith("lim_")},
            lang=config.language(),
        )
    return JSONResponse({"ok": True, "limits": limits})


@app.post("/v/{vid}/legacy-ha/ack")
async def vehicle_legacy_ha_ack(request: Request, vid: int):
    """The button under the note about the entities of the removed Home Assistant card of the Car tab: the note goes."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        ha_legacy.acknowledge(conn, vid)
    return go(request, _car_tab(vehicle, "icons"))


@app.post("/v/{vid}/accent")
async def vehicle_accent(request: Request, vid: int):
    """The colour of the car's design "with your own colour" (applies at once, no Save - like the one of the system)."""
    form = await form_dict(request)
    color = themes.clean_accent(form.get("accent"))
    if color is None:
        raise HTTPException(400)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        conn.execute("UPDATE vehicles SET accent = ? WHERE id = ?", (color, vid))
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, _car_tab(vehicle, "theme"), "saved")


def _after_vehicle_change(form: dict[str, str]) -> str:
    """Where a person lands after a car was archived, brought back or deleted: on the list of the vehicles when they came from it (Weiteres -> Vehicles: they
    go on with the next car there), anywhere else on Home."""
    return "/vehicles" if form.get("back") == "vehicles" else "/"


@app.post("/v/{vid}/archive")
async def vehicle_archive(request: Request, vid: int):
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        conn.execute("UPDATE vehicles SET archived = ? WHERE id = ?", (0 if vehicle["archived"] else 1, vid))
    events.changed()
    return go(request, _after_vehicle_change(form), "saved")


def remove_vehicle(vid: int) -> None:
    """A car and EVERYTHING that belongs to it, for good: the delete button of the vehicles page and the *Cancel* of the first step of a new car."""
    from . import manual, oauth, vehiclebackup

    with db.tx() as conn:
        slug = (conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone() or {"slug": None})["slug"]
        installs = [a for a in addons_mod.list_for(conn, vid) if addons_mod.needs_package(a["m"])]
        conn.execute("DELETE FROM addon_deliveries WHERE addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?)", (vid,))
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        conn.execute(
            "DELETE FROM user_notify_vehicle WHERE vehicle_id = ?", (vid,)
        )  # the car disappears from everybody's notification matrix
        conn.execute("DELETE FROM notify_energy WHERE vehicle_id = ?", (vid,))
        notify.forget_car(conn, vid)  # what was already told about it: the next car of this number is told anew
        # nobody starts with the next car of this number
        conn.execute("DELETE FROM user_prefs WHERE key = 'start_car' AND value = ?", (str(vid),))
        demo_drivers = tripnames.brought(conn, vid)  # (read before the settings of the car go)
        vehiclebackup.forget_settings(
            conn, vid
        )  # its switches, order and dashboard (and the mark of a car in its first step): the next car may get the same number
        for name in demo_drivers:  # the made-up drivers of a demo car leave the list with it, unless somebody else uses the name
            tripnames.account_gone(conn, name)
        oauth.prune(conn)  # the logins of its installs went with them; an account nobody uses any more goes now
    import shutil

    shutil.rmtree(config.files_dir() / str(vid), ignore_errors=True)
    shutil.rmtree(config.files_dir() / "media" / str(vid), ignore_errors=True)
    shutil.rmtree(manual.folder(vid), ignore_errors=True)
    for photo in (config.files_dir() / "photos").glob(f"{vid}.*"):
        photo.unlink(missing_ok=True)
    appicon.reset(vid)
    for addon in installs:  # the folders of their services (token, settings, own data): the next car may get the same number
        pluginsvc.forget(addon)
    for copy in vehiclebackup.copies_of(slug or vid):  # the copies made before a restore hold everything of this car
        copy.unlink(missing_ok=True)
    publisher.vehicle_deleted(vid)


@app.post("/v/{vid}/delete")
async def vehicle_delete(request: Request, vid: int):
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    await run_in_threadpool(remove_vehicle, vid)  # (a service may need some seconds to stop)
    return go(request, _after_vehicle_change(form), "deleted")


def _still_logo(svg: str) -> str:
    """The logo as the side bar shows it: the picture of the About page standing still and without its own frame (the tile of the side bar draws the frame
    along its shape, in the colours of the design)."""
    svg = re.sub(r'<path (?:class="shim" )?fill="url\(#(?:ring|shim)\)"[^>]*/>', "", svg)
    svg = re.sub(
        r"@media \(prefers-reduced-motion:reduce\)\{(?:[^{}]*\{[^{}]*\})*\}|@keyframes \w+\{to\{[^{}]*\}\}|animation:[^;{}]*;?", "", svg
    )
    return svg.replace('viewBox="0 0 512 512"', 'viewBox="30.7 30.7 450.6 450.6"')  # (to the inner edge of the frame it had)


@app.get("/about-logo.svg")
def about_logo_svg(request: Request, c: str = "", s: str = "dark", plain: str = ""):
    """The animated logo of the About page and the login in the colours of the design: the red of the frame becomes the colour of the design, the green its partner
    (the classic design stays as it is). The picture is the same in every other way - the moving lines included. ``c``: the two colours the page's own frame has
    (``logo_key``), so that a car with a design of its own gets its colours. ``plain``: as the side bar shows it (``_still_logo``)."""
    svg = (Path(__file__).parent / "static" / "about-logo.svg").read_text(encoding="utf-8")
    if plain:
        svg = _still_logo(svg)
    if (
        s == "light"
    ):  # a light design: a white tile, the car in dark greys, the moving lines and the frame stay (the same picture, the other way round in brightness)
        for dark, light_ in (("#171a21", "#ffffff"), ("#13151b", "#eef1f6"), ("#c3c5cd", "#4b505c")):
            svg = svg.replace(dark, light_)
        ramp = {
            "#ebecf0": "#2c303a",
            "#ecedf0": "#2d313b",
            "#e9e9ed": "#30343e",
            "#e1e2e7": "#383c47",
            "#d5d6db": "#444853",
            "#cdced5": "#4e525e",
            "#b3b6bf": "#636875",
            "#999da7": "#7a7f8c",
        }
        for a, b in ramp.items():
            svg = svg.replace(a, b)
    if re.fullmatch(r"[0-9a-f]{12}", c):
        first, second = (tuple(bytes.fromhex(c[i : i + 6])) for i in (0, 6))
    else:
        first, second = appicon.frame_colours(None)
    if (first, second) != appicon.CLASSIC:

        def hex_(rgb):
            return "#{:02x}{:02x}{:02x}".format(*rgb)

        light, middle, _ = appicon.logo_stops((first, second))
        svg = (
            svg.replace("#e2001a", hex_(first))
            .replace("#ff2d46", hex_(light))
            .replace("#ffd166", hex_(middle))
            .replace("#4ade80", hex_(second))
        )
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=3600"})


@app.get("/v/{vid}/photo")
def vehicle_photo(request: Request, vid: int):
    """The still picture of a car (lists, switcher, fallback while a video loads)."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        row = media.photo_row(conn, vid)
    if row is None:
        raise HTTPException(404)
    path = media.path_of(vid, row)
    if not path.is_file():
        raise HTTPException(404)
    keep = (
        "private, max-age=31536000, immutable" if request.query_params.get("v") == row["file"] else "private, max-age=3600"
    )  # (a new picture: a new address)
    return FileResponse(path, media_type=row["mime"], headers={"Cache-Control": keep})


# ------------------------------------------------------------------ icons and web-app manifest


def _icon_response(vid: int | None, size: int, kind: str = "any", request: Request | None = None) -> FileResponse:
    try:
        path = appicon.variant(vid, size, kind)
    except KeyError:
        raise HTTPException(404) from None
    versioned = request is not None and request.query_params.get("v") == str(appicon.revision(vid))
    keep = "private, max-age=31536000, immutable" if versioned else "private, max-age=86400"
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": keep})


@app.get("/favicon.ico")
def favicon_ico():
    return Response(appicon.favicon_ico(), media_type="image/x-icon", headers={"Cache-Control": "no-cache"})


@app.get("/icon/maskable-{size}.png")
def app_icon_maskable(size: int):
    return _icon_response(None, size, "maskable")


@app.get("/icon/{size}.png")
def app_icon(size: int):
    return _icon_response(None, size)


@app.get("/apple-touch-icon.png")
@app.get("/apple-touch-icon-precomposed.png")
def apple_touch_icon_root():
    """iOS asks for these two addresses on its own (home screen, some in-app browsers) when it finds no link."""
    return _icon_response(None, 180)


@app.get("/v/{vid}/icon/maskable-{size}.png")
def vehicle_icon_maskable(request: Request, vid: int, size: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    return _icon_response(vid, size, "maskable", request)


@app.get("/v/{vid}/icon/{size}.png")
def vehicle_icon(request: Request, vid: int, size: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    return _icon_response(vid, size, request=request)


def _manifest(request: Request, vid: int | None, name: str) -> JSONResponse:
    """The system and every car are web apps of their own: own name, icon and colours. A car starts at /app/<car> (that shows only this car)."""
    base = request.state.base
    with db.tx() as conn:
        row = conn.execute("SELECT slug, theme FROM vehicles WHERE id = ?", (vid,)).fetchone() if vid is not None else None
        chosen = (row["theme"] if row and row["theme"] in themes.available() else None) or themes.current(conn)
        label = (row["slug"] if row and row["slug"] else vid) if vid is not None else ""
    prefix = f"{base}/v/{label}" if vid is not None else f"{base}"
    rev = appicon.revision(vid)
    background = themes.meta(chosen)[1]
    return JSONResponse(
        {
            "id": f"{base}/app/{label}" if vid is not None else f"{base}/",
            "name": name,
            "short_name": name[:14],  # "Car Assistant" has 13 letters: nothing may be cut off
            "start_url": f"{base}/app/{label}" if vid is not None else f"{prefix}/",
            "scope": f"{base}/",  # the whole app: a link to More or the settings must not open the phone's little in-app browser
            "display": "standalone",
            "background_color": background,
            "theme_color": background,
            "icons": [
                {
                    "src": f"{prefix}/icon/{'maskable-' if purpose == 'maskable' else ''}{size}.png?v={rev}",
                    "sizes": f"{size}x{size}",
                    "type": "image/png",
                    "purpose": purpose,
                }
                for purpose in ("any", "maskable")
                for size in (192, 512)
            ],
        },
        media_type="application/manifest+json",
    )


@app.get("/manifest.webmanifest")
def app_manifest(request: Request):
    return _manifest(request, None, "Car Assistant")


@app.get("/v/{vid}/manifest.webmanifest")
def vehicle_manifest(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
    return _manifest(request, vid, vehicle["name"])


@app.get("/app/{token}")
def car_app(request: Request, token: str):
    """The start address of one car's web app: remembers on this device that only this car is shown, then opens the car."""
    with db.tx() as conn:
        vid = slugs.id_for(conn, token)
        row = conn.execute("SELECT slug, archived FROM vehicles WHERE id = ?", (vid,)).fetchone() if vid else None
    if not row or row["archived"] or not row["slug"]:
        raise HTTPException(404)
    response = vehicle_overview(request, vid)  # no redirect: the address stays /app/<car>, so "Add to Home Screen" keeps exactly this one
    response.set_cookie(
        APP_COOKIE, row["slug"], max_age=365 * 86400, httponly=True, samesite="lax", secure=request.url.scheme == "https", path="/"
    )
    return response


@app.get("/app-all")
def car_app_all(request: Request):
    """Back to all cars on this device."""
    response = RedirectResponse(f"{request.state.base}/", status_code=303)
    response.delete_cookie(APP_COOKIE, path="/")
    return response


async def _store_icon(request: Request, vid: int) -> RedirectResponse:
    form = await request.form()
    upload = form.get("icon")
    back = str(form.get("back", ""))
    back = (
        back if re.fullmatch(r"/[A-Za-z0-9_./\-?=&#]*", back) and not back.startswith("//") else "/settings/system"
    )  # only a page of this app
    if upload is None or not getattr(upload, "filename", ""):
        return go(request, back, "err.required")
    try:
        appicon.save_custom(await upload.read(appicon.MAX_BYTES + 1), vid)
    except appicon.IconError as exc:
        return go(request, back, exc.args[0])
    return go(request, back, "icon_saved")


@app.post("/v/{vid}/icon")
async def vehicle_icon_upload(request: Request, vid: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    return await _store_icon(request, vid)


@app.post("/v/{vid}/icon/reset")
async def vehicle_icon_reset(request: Request, vid: int):
    form = await request.form()
    back = str(form.get("back", ""))
    back = back if re.fullmatch(r"/[A-Za-z0-9_./\-?=&#]*", back) and not back.startswith("//") else "/settings/system"
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    appicon.reset(vid)
    return go(request, back, "icon_reset")


# ------------------------------------------------------------------ generic record lists


def _year_groups(rows, sum_keys: tuple[str, ...] = ()) -> list[dict]:
    """Rows (newest first) in one group per year: ``{year, rows, sums}``."""
    groups: dict[str, dict] = {}
    for r in rows:
        year = (r["date"] or "")[:4] or "-"
        g = groups.setdefault(year, {"year": year, "rows": [], "sums": dict.fromkeys(sum_keys, 0.0)})
        g["rows"].append(r)
        for k in sum_keys:
            g["sums"][k] += r[k] or 0
    return list(groups.values())


def entity_context(
    conn: sqlite3.Connection, vehicle: sqlite3.Row, entity: entities.Entity, page: int = 1, edit_id: int | None = None
) -> dict:
    total = entities.count(conn, entity, vehicle["id"])
    pages = max(1, -(-total // lists.size()))
    page = min(max(page, 1), pages)
    rows = entities.rows(conn, entity, vehicle["id"], page, edit_id)
    odo = summary.current_odometer(conn, vehicle["id"])
    extras: dict[int, dict] = {}
    if entity.key == "appointments":
        say = i18n.translator(config.language())
        for r in rows:
            rule = "" if r["done"] else repeat.says(r, say, regional.fdate)  # "Every 2 weeks": only an open one is still going to repeat
            extras[r["id"]] = {"due": summary.appointment_due(r) if not r["done"] else None, "rule": rule}
    elif entity.key == "tasks":
        book = summary.service_index(conn, vehicle["id"])
        for r in rows:
            last_date, last_km = summary.task_last(conn, vehicle["id"], r, book)
            extras[r["id"]] = {"due": summary.task_due(conn, vehicle["id"], r, odo, index=book), "last_date": last_date, "last_km": last_km}
    elif entity.key == "trips":
        for r in rows:
            extras[r["id"]] = {"distance": trips.trip_distance(r)}
    elif entity.key == "counters":
        for r in rows:
            end = r["end_km"] if r["end_km"] is not None else odo
            extras[r["id"]] = {"distance": (end - r["start_km"]) if end is not None else None}
    group_field = {"service": "date", "parts": "date"}.get(entity.key)  # lists with a date get a heading per period (Today, Yesterday, ...)
    if entity.key == "appointments":  # "upcoming" (not marked done) first, then "completed"; a heading only where such a group exists
        undone = conn.execute("SELECT COUNT(*) FROM appointments WHERE vehicle_id = ? AND done = 0", (vehicle["id"],)).fetchone()[0]
        start = (page - 1) * lists.size()
        heads = (
            {0: {"key": "upcoming", "title": "appt.upcoming"}, undone: {"key": "done", "title": "appt.done"}}
            if undone
            else {0: {"key": "done", "title": "appt.done"}}
        )
        items = [(heads.get(start + i), r) for i, r in enumerate(rows)]
        if (
            edit_id is not None and rows and len(rows) > lists.size()
        ):  # an edited record from another page comes first, without a heading of its own
            items = [(None, rows[0])] + [(heads.get(start + i), r) for i, r in enumerate(rows[1:])]
    else:
        items = None
    items = (
        items
        if items is not None
        else (
            lists.with_headings(
                rows, group_field, entities.previous_date(conn, entity, vehicle["id"], page, group_field), config.language()
            )
            if group_field
            else [(None, r) for r in rows]
        )
    )
    return {
        "entity": entity,
        "rows": rows,
        "items": items,
        "extras": extras,
        "unit": unit_for(vehicle["fuel_type"]),
        "pager": {"page": page, "pages": pages, "total": total, "size": lists.size()},
    }


def _entity_list_href(vid: int, key: str, request: Request) -> str:
    """The list of an entity as Back from one of its open entries: the same page of the list, the same energy tab of the fuel page, the same season of the tyres -
    only what is a plain number or a short word is carried over (never an address taken from the link)."""
    keep = []
    for name in ("page", "kind", "ps"):
        value = request.query_params.get(name, "")
        if (
            (name == "page" and value.isdigit() and value != "1")
            or (name == "kind" and value == "second")
            or (name == "ps" and re.fullmatch(r"[a-z]{1,12}", value))
        ):
            keep.append(f"{name}={value}")
    return f"/v/{vid}/{entities.url_name(key)}" + (("?" + "&".join(keep)) if keep else "")


def entity_page(request: Request, vid: int, key: str, form: dict | None = None, error=None, edit_id: int | None = None, status: int = 200):
    entity = ENTITIES.get(key)
    if entity is None:
        raise HTTPException(404)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        page = request.query_params.get("page", "1")
        ctx = entity_context(conn, vehicle, entity, int(page) if page.isdigit() else 1, edit_id)
        ctx.update(vehicle_ctx(conn, vehicle, "report" if key == "fixed" else key))
        if edit_id is not None:  # an entry is open: Back leads to the list it belongs to (also on wide screens and on the phone)
            ctx["back_to"] = _entity_list_href(vid, key, request)
        if key == "fixed":  # a tab of the cost page; the upload of invoices is here, too (what waits to be booked, the link to all of them)
            from .nav_web import section_tabs

            ctx["inv_wait"] = invoice_book.waiting(conn, vid)
            ctx["ocr"] = receipt_available()

            ctx["section_tabs"] = section_tabs(conn, vid, "fixed", i18n.translator(config.language()))
        if key == "appointments":  # the calendar above the list; a day chosen in it can start a new appointment on that day (?add=1)
            from . import appt_calendar

            month, day = request.query_params.get("month"), request.query_params.get("day")
            if (
                edit_id is not None and not day
            ):  # an appointment that is opened: the calendar shows its day (its month, for one that names only the month)
                row = conn.execute(
                    "SELECT due_date, month_only FROM appointments WHERE id = ? AND vehicle_id = ?", (edit_id, vid)
                ).fetchone()
                if row:
                    month, day = month or row["due_date"][:7], None if row["month_only"] else row["due_date"]
            ctx["cal"] = appt_calendar.build(conn, vid, month, day, config.language(), i18n.translator(config.language()))
            if not form and edit_id is None and request.query_params.get("add") == "1" and ctx["cal"]["day"]:
                form = {"due_date": ctx["cal"]["day"]["iso"]}
        ctx["booking"] = None
        asked_invoice = str((form or {}).get("invoice") or request.query_params.get("invoice") or "")
        booker = rights.allows(conn, request, vid, "costs", "edit")  # (the form is filled with what was read from the paper)
        if (
            asked_invoice.isdigit() and key in invoice_book.TABLE_OF and edit_id is None and booker
        ):  # an invoice is being booked as this kind of entry
            doc = invoice_book.document(conn, vid, int(asked_invoice))
            if doc is not None:
                # the third step of a paper: the kind of fixed cost was chosen in the second step (the form that comes back with an error carries it as cost_kind)
                kind = (form or {}).get("cost_kind") or request.query_params.get("kind", "")
                kind = kind if key == "fixed" and kind in entities.FIXED_KINDS else ""
                ctx["booking"] = {"doc": doc, "kind": kind, "marks": {}}
                ctx["back_to"] = f"/v/{vid}/invoices/{doc['id']}/category?pick=" + quote(
                    f"fixed:{kind}" if kind else key
                )  # Back: the step before
                if not form:
                    extract = invoice_book.extract_of(doc)
                    form = invoice_book.prefill(
                        key,
                        extract,
                        doc,
                        units.of(vehicle),
                        unit_for(vehicle["fuel_type"]),
                        summary.current_odometer(conn, vid),
                        i18n.translator(config.language()),
                        kind,
                    )
                    ctx["booking"]["marks"] = invoice_book.prefill_marks(
                        form, extract
                    )  # what came from the paper is framed (like the vehicle pass)
        extra: dict = {}
        if key == "tires":
            tp_edit = bool(request.query_params.get("edit")) or bool(form) or edit_id is not None
            if tp_edit:
                ctx["back_to"] = _entity_list_href(vid, key, request)  # the pressures are being edited: Back is the view of them
            extra["tp"] = tire_pressure_context(conn, vid, request.query_params.get("ps"), ctx["rows"], tp_edit)
            extra["tp_edit"] = tp_edit
        if key == "trips":
            slug = vehicle["slug"]
            counter_err = bool(
                error and form and form.get("start_date") is not None
            )  # a counter that could not be saved: its form comes back
            tab = request.query_params.get("tab", "")
            if tab not in (
                "trips",
                "analysis",
                "counters",
                "odometer",
            ):  # (the old addresses: ?ap= is the analysis, ?opage= the odometer readings)
                tab = (
                    "counters"
                    if counter_err
                    else ("analysis" if request.query_params.get("ap") else ("odometer" if request.query_params.get("opage") else "trips"))
                )
            say = i18n.translator(config.language())
            ctx[
                "section_tabs"
            ] = [  # the groups of the page: the trips, what they say, the km counters, the odometer readings - a symbol each like every bar of tabs
                {"href": f"/v/{slug}/trips", "title": say("trips.tab_trips"), "icon": "route", "on": tab == "trips", "fold": True},
                {
                    "href": f"/v/{slug}/trips?tab=analysis",
                    "title": say("trips.tab_analysis"),
                    "icon": "chart",
                    "on": tab == "analysis",
                },
                {"href": f"/v/{slug}/trips?tab=counters", "title": say("tp.counters"), "icon": "counters", "on": tab == "counters"},
                {
                    "href": f"/v/{slug}/trips?tab=odometer",
                    "title": say("odo.history_title"),
                    "icon": "counter",
                    "on": tab == "odometer",
                },
            ]
            odo = summary.current_odometer(conn, vid)
            extra.update(
                trips_tab=tab,
                counter_today=date.today().isoformat(),
                counter_odo=odo,
                counter_entity=ENTITIES["counters"],
                counter_kinds=entities.COUNTER_KINDS,
                **tripnames.context(conn, say, tripnames.mine(conn, signed_in_name(request)), vid),
                windows=entities.trip_windows(conn, vid, None, date.today().isoformat()),
            )
            who, theirs = "", []  # the log book of one driver: chosen in the row of the magnifier, kept until the cross
            kept = unquote(request.cookies.get(_who_cookie(vid), ""))
            chosen = kept  # what the browser keeps from now on
            if tab in ("trips", "analysis"):
                asked = request.query_params.get("who")
                asked = kept if asked is None else asked
                who, theirs = tripnames.driven_by(conn, vid, asked)
                if not who and asked:  # renamed on the list of drivers: the log book follows the name
                    who, theirs = tripnames.driven_by(conn, vid, tripnames.mine(conn, asked))
                chosen = who  # (a name no trip carries any more is forgotten: it must not come back by itself)
                opened_id = request.query_params.get("open", "")
                if who and opened_id.isdigit():  # a link to one trip shows that trip, whoever drove it
                    row = conn.execute("SELECT driver FROM trips WHERE id = ? AND vehicle_id = ?", (int(opened_id), vid)).fetchone()
                    if row and row["driver"] not in theirs:
                        who, theirs = "", []
                extra.update(who=who, who_list=tripnames.driven(conn, vid))
            if tab == "trips":
                start, end = trips.parse_range(request.query_params.get("from"), request.query_params.get("to"))
                extra.update(range_from=start, range_to=end)
                extra["drive"] = (
                    None
                    if who
                    else _running_drive(  # (a drive being recorded is nobody's yet)
                        conn,
                        vid,
                        vehicle_status.location(
                            vehicle_status.rows(conn, vid), say
                        ),  # (only whether there is a position: no name is asked for)
                    )
                )  # a drive that is recorded right now
                got = paged_list(
                    conn,
                    vid,
                    request,
                    "trips",
                    ("start_place", "end_place", "start_street", "end_street", "purpose", "driver", "date"),
                    "date DESC, start_time DESC, id DESC",
                    only=(f"driver IN ({', '.join('?' * len(theirs))})", theirs) if theirs else None,
                    also=_trip_search(conn, vid),
                )
                ctx["pager"] = got["pager"]
                recent = trips.trips_in_range(conn, vid, (date.today() - timedelta(days=29)).isoformat(), date.today().isoformat())
                recent = [r for r in recent if not theirs or r["driver"] in theirs]
                kpis = {"n": len(recent), "km": sum(trips.trip_distance(r) or 0 for r in recent), "minutes": 0}
                for r in recent:
                    took = trips.minutes_between(r["start_time"], r["end_time"], r["date"], r["end_date"]) or 0
                    kpis["minutes"] += took if took <= trips.DRIVE_MAX_MIN else 0
                ctx["extras"] = {r["id"]: {"distance": trips.trip_distance(r)} for r in got["rows"]}
                extra.update(
                    kpis=kpis,
                    trip_items=got["items"],
                    own_names=aliases.of_trips(conn, vid, [r["id"] for r in got["rows"]]) if aliases.rows(conn, vid) else {},
                    total_rows=got["total"],
                    q=got["q"],
                    map_tiles=vehicle_status.map_tiles_enabled(conn),
                    has_points=routes.has_points(conn, [r["id"] for r in got["rows"]]),  # (only the trips on this page)
                )
            elif tab == "analysis":
                period = request.query_params.get("ap", "")
                period = period if period in tripstats.PERIODS else tripstats.DEFAULT_PERIOD
                extra.update(
                    ta=tripstats.analyse(conn, vid, period, units.of(vehicle).d, drivers=theirs),
                    ds=drivestyle.report(conn, vid, tripstats.PERIODS[period], budget=200, drivers=theirs),
                    st=None
                    if who
                    else shorttrips.report(conn, vid),  # (about the car from all its drives: not beside the figures of one driver)
                    ta_period=period,
                    ta_periods=tuple(tripstats.PERIODS),
                    ta_labels=tripstats.length_labels(),
                )
            elif tab == "counters":
                counters = [
                    dict(r) for r in conn.execute("SELECT * FROM counters WHERE vehicle_id = ? ORDER BY start_date DESC, id DESC", (vid,))
                ]
                for c in counters:
                    end_km = c["end_km"] if c["end_km"] is not None else odo
                    c["driven"] = (end_km - c["start_km"]) if end_km is not None else None
                extra.update(counters=counters)
            else:
                extra.update(odometer_ctx(conn, vid, request))
            opened = request.query_params.get("open", "")
            page = render(
                request,
                "trips_page.html",
                status=status,
                form=form or {},
                error=error,
                edit_id=edit_id,
                open_id=int(opened) if opened.isdigit() else None,
                **ctx,
                **extra,
            )  # ?open=<id>: that trip is shown open (map and details), for links and pictures
            if tab in ("trips", "analysis") and "page" not in request.query_params and ("who" in request.query_params or chosen != kept):
                _keep_who(page, request, vid, chosen)  # (a further batch of the list never changes what is kept)
            return page
        if key == "tasks":
            odo = summary.current_odometer(conn, vid)
            book = summary.service_index(conn, vid)
            cards = []
            for r in conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? ORDER BY title COLLATE NOCASE", (vid,)):
                last_date, last_km = summary.task_last(conn, vid, r, book)
                due = summary.task_due(conn, vid, r, odo, index=book)
                parts = []
                if r["interval_km"] and last_km is not None and odo is not None:
                    parts.append((odo - last_km) / r["interval_km"])
                if r["interval_months"] and last_date:
                    parts.append((date.today() - date.fromisoformat(last_date)).days / (r["interval_months"] * 30.44))
                cards.append(
                    {
                        "row": r,
                        "due": due,
                        "last_date": last_date,
                        "last_km": last_km,
                        "pct": round(min(max(max(parts), 0), 1) * 100) if parts else None,
                    }
                )
            odo_row = conn.execute(
                "SELECT date, source FROM odometer WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 1", (vid,)
            ).fetchone()

            active = [c for c in cards if not c["row"]["muted"]]
            pace = summary.job_pace(conn, vid, odo) if any(c["row"]["interval_km"] for c in active) else None

            def urgency(
                c: dict,
            ) -> float:  # the one that waits longest first - days and kilometres in one order, the kilometres at the pace of the car
                d = c["due"]
                limit = summary.days_to_limit(d.days_left, d.km_left, pace)
                return limit[0] if limit else 10.0**6

            overdue = sorted((c for c in active if c["due"].status == "overdue"), key=urgency)
            soon = sorted((c for c in active if c["due"].status == "soon"), key=urgency)
            fine = sum(1 for c in active if c["due"].status in ("ok", "unknown"))
            rank = {"overdue": 0, "soon": 1}

            def order(c: dict) -> tuple:
                # the cards stand like the tile on top: what needs you first (overdue, then soon, then the rest), each the one that waits longest first; reminders off: last
                return (bool(c["row"]["muted"]), rank.get(c["due"].status, 2), urgency(c), (c["row"]["title"] or "").lower())

            cards.sort(key=order)
            return render(
                request,
                "tasks_page.html",
                status=status,
                form=form or {},
                error=error,
                edit_id=edit_id,
                **ctx,
                cards=cards,
                odo_row=odo_row,
                due_cards=overdue + soon,  # what the tile on top lists: overdue first, then what is due soon
                t_over=len(overdue),
                t_soon=len(soon),
                t_ok=fine,
                ring=statustile.ring([("overdue", len(overdue)), ("soon", len(soon)), ("ok", fine)]),
                task_icon=entities.task_icon,
                job_icon=entities.job_icon,  # (the symbol of a job: its own choice, else the one that follows the title)
                job_icons=icons.JOB_ICONS,  # (what the picker in front of the title offers)
            )
        if key == "mods":
            all_rows = conn.execute("SELECT * FROM mods WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 2000", (vid,)).fetchall()
            return render(
                request,
                "mods_page.html",
                status=status,
                form=form or {},
                error=error,
                edit_id=edit_id,
                **ctx,
                rows_all=all_rows,
                year_groups=_year_groups(all_rows, ("cost",)),
                today=date.today().isoformat(),
                odo_prefill=_odo_text(vehicle, summary.current_odometer(conn, vid)),  # a new modification: the current reading
            )
        # a new entry and the odometer: what the car itself reports is filled in; a reading a person typed is only shown, grey (it may be weeks old)
        now_km = summary.current_odometer(conn, vid)
        shown_km = round(units.of(vehicle).d(now_km)) if now_km else None
        from_car = bool(shown_km) and summary.odometer_from_car(conn, vid)
        extra["odo_new"] = shown_km if from_car else ""
        extra["odo_hint"] = fnum(shown_km) if shown_km and not from_car else ""
        extra["today_iso"] = date.today().isoformat()  # a new entry of Werkstatt starts with today's date (owner, 2026-12-22)
        extra["odo_prefill"] = (
            fnum(shown_km) if shown_km else ""
        )  # a part that is fitted now: app.js writes this reading when *Installed* is switched on (owner, 2026-12-22)
        extra["money_label"] = money.label
        extra["money"] = money
        extra["land"] = countries.current() or "DE"
        if key == "fuel":
            view = fuel_view(conn, vehicle, request, form, edit_id)  # a car with two energies: the tab that is open
            extra["view"] = view
            extra["stn"] = station_context(request, vehicle, view)  # the fuel stations (or the charging points) are part of this page now
            extra["plcap"] = plprices.mark_stations(conn, vehicle, extra.get("stn"))
            if plprices.enabled(conn):  # amounts in another money: the one of the country the car stands in is chosen for a new entry
                home, local = units.of().currency, money.of_car(conn, vehicle["id"])
                extra["abroad"] = {"local": local if local != home else None, "options": money.choices(home, local)}
            if view["electric"]:
                extra["home_price"] = charge_detect.home_price(conn, vid)
            extra["fs_pref"] = stations.preferred_charge_source() if view["electric"] else stations.preferred_source()
            from . import receipt as _receipt
            from . import reminders as _rem

            extra["receipt_on"] = _receipt.available()  # a photo of the receipt fills in the form (needs text recognition on the server)
            extra["today"] = date.today().isoformat()  # a new fill-up starts with today's date
            ctx["unit"] = view[
                "unit"
            ]  # the amounts of this page are in the unit of the energy that is open (kWh on the tab of the electricity)
            if view["two"]:  # two energies: each has its own unit, its own consumption and its own tab
                extra["energy_stats"] = fuelstats.overall(conn, vid, view["kind"])
                extra["tf"], extra["tc"] = (
                    i18n.translator(config.language()),
                    i18n.translator(config.language(), charge=True),
                )  # fuel and charging words
                ctx["section_tabs"] = fuel_tabs(vehicle, view, extra["tf"])
            extra["reminders"] = _rem.status(conn, vid) if view["kind"] == "main" else []  # the plan belongs to the first energy
            ctx.update(fuel_list_context(conn, vid, request, edit_id, view))  # replaces the generic list's rows and pager
            return render(request, "fuel_page.html", status=status, form=form or {}, error=error, edit_id=edit_id, **ctx, **extra)
        return render(request, "entity.html", status=status, form=form or {}, error=error, edit_id=edit_id, **ctx, **extra)


def _trip_search(conn: sqlite3.Connection, vid: int):
    """What the search of the trips finds beside the text of its columns: the own names of places (kept beside the trips, by position) and the date the way
    the card writes it."""

    def also(text: str) -> tuple[str, list]:
        days = []
        if any(c.isdigit() for c in text):
            days = [d for (d,) in conn.execute("SELECT DISTINCT date FROM trips WHERE vehicle_id = ?", (vid,)) if text in fdate(d)]
        return "id IN (SELECT value FROM json_each(?)) OR date IN (SELECT value FROM json_each(?))", [
            json.dumps(aliases.trips_named(conn, vid, text)),
            json.dumps(days),
        ]

    return also


def paged_list(
    conn: sqlite3.Connection,
    vid: int,
    request: Request,
    table: str,
    search: tuple[str, ...],
    order: str,
    only: tuple[str, list] | None = None,
    also=None,
) -> dict:
    """One batch of records of a car (the batch size is the person's choice): rows, a heading wherever the period changes, the searched text and the
    pager. ``table``, ``search``, ``order`` and ``only`` (one more condition with its values, e.g. the energy of a fill-up) are fixed text of the callers,
    never input."""
    q = (request.query_params.get("q") or "").strip()[:60]
    where, args = "vehicle_id = ?", [vid]
    if only:
        where += f" AND {only[0]}"
        args += list(only[1])
    if q:
        found = [f"COALESCE({c}, '') LIKE ?" for c in search]
        args += [f"%{q}%"] * len(search)
        if also:  # (what is shown but stands in no column of the table)
            sql, values = also(q)
            found.append(sql)
            args += values
        where += " AND (" + " OR ".join(found) + ")"
    total = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", args).fetchone()[0]
    size = lists.size()
    pages = max(1, -(-total // size))
    asked = request.query_params.get("page", "1")
    page = min(max(int(asked) if asked.isdigit() else 1, 1), pages)
    rows = conn.execute(
        f"SELECT * FROM {table} WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?", [*args, size, (page - 1) * size]
    ).fetchall()
    previous = None
    if page > 1:
        row = conn.execute(
            f"SELECT date FROM {table} WHERE {where} ORDER BY {order} LIMIT 1 OFFSET ?", [*args, (page - 1) * size - 1]
        ).fetchone()
        previous = row["date"] if row else None
    return {
        "items": lists.with_headings(rows, "date", previous, config.language()),
        "rows": rows,
        "total": total,
        "q": q,
        "pager": {"page": page, "pages": pages, "total": total, "size": size},
    }


def fuel_view(
    conn: sqlite3.Connection, vehicle: sqlite3.Row, request: Request, form: dict | None = None, edit_id: int | None = None
) -> dict:
    """Which energy the fuel page shows. A car with ONE energy has the page as it always was; a car with two (a plug-in hybrid, a bi-fuel car, a range
    extender) has a tab for each - the first energy is open at first. The energy of an entry that is opened (``?edit=``) or of a form that comes back with an
    error wins over the address, so a saved or a failed entry is never lost on the other tab. ``kind`` is what ``fuel.fuel_kind`` says, ``unit`` the base unit
    of its amounts, ``electric`` whether it is charging (the wallbox, the charging points) and not filling up."""
    both = energy.kinds(vehicle)
    two = len(both) == 2
    kind = "main"
    if two:
        asked = (form or {}).get("fuel_kind") or request.query_params.get("kind")
        if not (form or {}).get("fuel_kind") and edit_id is not None:
            row = conn.execute("SELECT fuel_kind FROM fuel WHERE id = ? AND vehicle_id = ?", (edit_id, vehicle["id"])).fetchone()
            asked = (row["fuel_kind"] if row else None) or asked
        kind = "second" if asked == "second" else "main"
    chosen = both[1] if kind == "second" else both[0]
    return {
        "two": two,
        "kind": kind,
        "fuel": chosen["fuel"],
        "electric": chosen["electric"],
        "unit": chosen["unit"],
        "icon": entities.fuel_icon(chosen["fuel"], kind),
        "query": "?kind=second" if kind == "second" else "",  # what the links and forms of the page carry so that the open tab stays open
        "energies": both,
    }


def fuel_tabs(vehicle: sqlite3.Row, view: dict, t) -> list[dict] | None:
    """The tabs of the fuel page of a car with two energies (the shape of ``nav_web.section_tabs``): a symbol and a word for each. Charging and filling up
    are named as such (*Fuel*, *Charging*); two fuels (petrol and gas) by their own names."""
    if not view["two"]:
        return None
    base = f"/v/{vehicle['slug'] or vehicle['id']}/fuel"
    mixed = any(e["electric"] for e in view["energies"]) and not all(e["electric"] for e in view["energies"])
    tabs = []
    for e in view["energies"]:
        title = t("tab.charge" if e["electric"] else "tab.fuel") if mixed else t("fuel_type." + e["fuel"])
        tabs.append(
            {
                "href": base + ("?kind=second" if e["kind"] == "second" else ""),
                "title": title,
                "icon": entities.fuel_icon(e["fuel"], e["kind"]),
                "on": e["kind"] == view["kind"],
            }
        )
    return tabs


def fuel_list_context(conn: sqlite3.Connection, vid: int, request: Request, edit_id: int | None = None, view: dict | None = None) -> dict:
    two = bool(view and view["two"])
    got = paged_list(
        conn,
        vid,
        request,
        "fuel",
        ("station", "notes", "date"),
        "date DESC, COALESCE(odometer_km, 0) DESC, id DESC",
        only=("COALESCE(fuel_kind, 'main') = ?", [view["kind"]])
        if two
        else None,  # a car with two energies: the list of the energy that is open
    )
    from . import refuel_detect

    items = got["items"]
    if edit_id is not None and all(r["id"] != edit_id for _head, r in items):  # the entry to complete is on another page: it is shown first
        wanted = conn.execute("SELECT * FROM fuel WHERE vehicle_id = ? AND id = ?", (vid, edit_id)).fetchone()
        if wanted is not None:
            items = [(None, wanted), *items]
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    charged = (
        view["electric"] if two else vehicle is not None and energy.mode(vehicle) == "charge"
    )  # the tab of the electricity / a car that is charged
    card = (
        wallbox.page(
            conn,
            vid,
            vehicle_status.rows(conn, vid),
            i18n.translator(config.language(), charge=True),
            ha.all_states() if wallbox_control.wanted(conn, vid) else None,
        )
        if vehicle is not None and charged
        else None
    )  # the card of the wallbox: only for a car that is charged, and only when something says what the wallbox does
    todo = refuel_detect.todo(conn, vid, limit=20)
    return {
        "wallbox": card,
        "charge_of": charge_detect.by_entry(conn, vid, [r["id"] for _head, r in items])
        if charged or not two
        else {},  # the car's own view of a charge, in its card
        "charge_stats": charge_detect.stats(conn, vid)
        if charged or not two
        else None,  # all the charges, like the card of the fill-ups - not a window of days
        "fuel_items": items,
        "total_rows": got["total"],
        "q": got["q"],
        "pager": got["pager"],
        "refuel_todo": [it for it in todo if not two or it["kind"] == view["kind"]][:3],  # each reminder stands on the tab of its energy
    }


def tire_pressure_context(conn: sqlite3.Connection, vid: int, chosen: str | None, rows, edit: bool = False) -> dict:
    """Recommended pressures per season (tabs) and the last pressures a plugin reported (None = no plugin offers them)."""
    shown = units.of()
    saved = {r["season"]: r for r in conn.execute("SELECT * FROM tire_pressure WHERE vehicle_id = ?", (vid,))}
    seasons = ("summer", "winter", "allseason")
    has_pressure = {s: any(saved[s][k] is not None for k in ("front_bar", "rear_bar", "load_front_bar", "load_rear_bar")) for s in saved}
    present = [s for s in seasons if has_pressure.get(s) or any(r["season"] == s for r in rows)]
    mounted_season = next((r["season"] for r in rows if r["mounted"]), None)
    if chosen not in seasons:
        chosen = mounted_season or "summer"  # the page opens on the tab of the set that is mounted; with none mounted, on the summer tab

    def show(bar):
        return None if bar is None else f"{round(shown.p(bar), 1):g}"

    row = saved.get(chosen)
    every = {
        sn: {
            "front": show(saved[sn]["front_bar"]) if sn in saved else None,
            "rear": show(saved[sn]["rear_bar"]) if sn in saved else None,
            "load_front": show(saved[sn]["load_front_bar"]) if sn in saved else None,
            "load_rear": show(saved[sn]["load_rear_bar"]) if sn in saved else None,
        }
        for sn in seasons
    }
    live = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'tyre_pressure_bar'", (vid,)).fetchone()
    actual = status.parse_numbers(live["value"]) if live else {}
    return {
        "seasons": seasons,
        "present": present,
        "season": chosen,
        "mounted_season": mounted_season,
        "every": every,
        "set": has_pressure,
        "front": show(row["front_bar"]) if row else None,
        "rear": show(row["rear_bar"]) if row else None,
        "load_front": show(row["load_front_bar"]) if row else None,
        "load_rear": show(row["load_rear_bar"]) if row else None,
        "actual": {w: show(actual[w]) if w in actual else None for w in ("fl", "fr", "rl", "rr")},
        "actual_when": live["updated"] if live and actual else None,
        "unit": shown.press_unit,
    }


@app.get("/v/{vid}/{key:entity}")
def entity_list(request: Request, vid: int, key: str):
    key = entities.key_of_url(key)
    if key in startlist.VISITS:  # a visit of the page of a row of the Get started list counts like opening the row
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            startlist.visited(conn, vid, key)
    if key == "counters":  # the km counters live on the trips page now
        with db.tx() as conn:
            slug = vehicle_or_404(conn, vid)["slug"]
        return RedirectResponse(f"{request.state.base}/v/{slug}/trips?tab=counters", status_code=303)
    if key == "trips":
        with db.tx() as conn:
            trips.from_track_when_changed(
                conn, vid
            )  # a drive that has ended since the last visit becomes a trip now (the track is measured again only when it changed)
        from . import places

        places.kick()
    asked = request.query_params.get("edit", "")
    if key == "trips" and asked.isdigit():  # a trip is changed on its own page
        return RedirectResponse(f"{request.state.base}/v/{vid}/trips/{int(asked)}#trip-when", status_code=303)
    return entity_page(
        request, vid, key, edit_id=int(asked) if asked.isdigit() and key != "tires" else None
    )  # ?edit=<id>: that entry is open


def _save_pressure(conn: sqlite3.Connection, vid: int, season: str, texts: dict) -> None:
    """Recommended pressures of one season (front / rear axle, normal and fully loaded), typed in the shown unit, stored in bar. Empty = removed; anything
    that is no possible pressure is refused, so that a typo (``24`` for ``2,4``) never removes what is stored."""
    shown = units.of()
    values = []
    for name in ("front", "rear", "load_front", "load_rear"):
        text = (texts.get(name) or "").strip()
        if not text:
            values.append(None)
            continue
        try:
            bar = shown.from_p(float(text.replace(",", ".")))
        except ValueError:
            bar = None
        if bar is None or not 0.5 <= bar <= 8:
            raise FormError("err.pressure", "season." + season)
        values.append(round(bar, 2))
    if not any(v is not None for v in values):
        conn.execute("DELETE FROM tire_pressure WHERE vehicle_id = ? AND season = ?", (vid, season))
    else:
        conn.execute(
            "INSERT INTO tire_pressure(vehicle_id, season, front_bar, rear_bar, load_front_bar, load_rear_bar) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(vehicle_id, season) DO UPDATE SET front_bar = excluded.front_bar, rear_bar = excluded.rear_bar, "
            "load_front_bar = excluded.load_front_bar, load_rear_bar = excluded.load_rear_bar",
            (vid, season, *values),
        )


def _mount_tire(conn: sqlite3.Connection, vid: int, row_id: int) -> None:
    odo = summary.current_odometer(conn, vid)
    conn.execute("UPDATE tires SET mounted = 0 WHERE vehicle_id = ?", (vid,))
    conn.execute(
        "UPDATE tires SET mounted = 1, mounted_date = ?, mounted_km = ? WHERE id = ? AND vehicle_id = ?",
        (date.today().isoformat(), odo, row_id, vid),
    )


@app.post("/v/{vid}/tires/pressure")
async def tire_pressure_save(request: Request, vid: int):
    form = await form_dict(request)
    season = form.get("season", "")
    if season not in ("summer", "winter", "allseason"):
        raise HTTPException(400)
    try:
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            _save_pressure(conn, vid, season, form)
    except FormError as exc:  # the edit page comes back with what was typed, under the names of its fields
        typed = {f"p_{season}_{n}": form.get(n, "") for n in ("front", "rear", "load_front", "load_rear")}
        return entity_page(request, vid, "tires", {**typed, "view": season}, exc.args, status=400)
    return go(request, f"/v/{vid}/tires?ps={season}", "saved")


_TIRE_FIELDS = ("name", "size", "rear_size", "storage", "notes")


@app.post("/v/{vid}/tires/save")
async def tire_save_all(request: Request, vid: int):
    """The one Save of the tyre edit page: the pressures and the sets of all three seasons; the button *The tyres were mounted* of a set mounts it (and saves); *Clear* of a set removes it."""
    form = await form_dict(request)
    shown = form.get("view", "")
    shown = shown if shown in ("summer", "winter", "allseason") else "summer"
    try:
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            for season in ("summer", "winter", "allseason"):
                _save_pressure(
                    conn, vid, season, {n: form.get(f"p_{season}_{n}", "") for n in ("front", "rear", "load_front", "load_rear")}
                )
                fresh = {n: form.get(f"n_{season}_{n}", "") for n in _TIRE_FIELDS}
                has_set = conn.execute("SELECT 1 FROM tires WHERE vehicle_id = ? AND season = ?", (vid, season)).fetchone()
                if not has_set and any(v.strip() for v in fresh.values()):  # one set per season
                    # the name (the heading of the set) is a must: no made-up default, the form says so
                    entities.insert(conn, ENTITIES["tires"], vid, entities.parse_form(ENTITIES["tires"], {**fresh, "season": season}))
            cleared = form.get("clear", "")  # the id of the set whose *Clear* was pressed (the page asked first)
            for row in conn.execute("SELECT id, season FROM tires WHERE vehicle_id = ?", (vid,)).fetchall():
                key = f"t{row['id']}_"
                if cleared == str(row["id"]):
                    # everything of the set goes: the set itself (so its type is gone, and with it "mounted", which is a column of the set) and the pressures of its season
                    entities.delete(conn, ENTITIES["tires"], vid, row["id"])
                    _save_pressure(conn, vid, row["season"], {})
                elif key + "name" in form:
                    given = {**{n: form.get(key + n, "") for n in _TIRE_FIELDS}, "season": row["season"]}
                    entities.update(conn, ENTITIES["tires"], vid, row["id"], entities.parse_form(ENTITIES["tires"], given))
            chosen = form.get("mounted", "")
            if chosen.isdigit() and chosen != cleared:
                current = conn.execute("SELECT id FROM tires WHERE vehicle_id = ? AND mounted = 1", (vid,)).fetchone()
                if conn.execute("SELECT 1 FROM tires WHERE id = ? AND vehicle_id = ?", (int(chosen), vid)).fetchone() and (
                    current is None or current["id"] != int(chosen)
                ):
                    _mount_tire(conn, vid, int(chosen))
    except FormError as exc:
        return entity_page(request, vid, "tires", form, exc.args, status=400)
    events.changed()
    return go(request, f"/v/{vid}/tires?ps={shown}", "saved")


def entry_base(vehicle: sqlite3.Row, key: str, form: dict) -> str:
    """The base unit the amounts of a form are typed in: for a fill-up of a car with two energies the unit of ITS energy (litres for the petrol, kWh for the
    electricity), for everything else the one of the car."""
    if key == "fuel" and form.get("fuel_kind") == "second" and vehicle["fuel2_type"]:
        return unit_for(vehicle["fuel2_type"])
    return unit_for(vehicle["fuel_type"])


def entry_back(key: str, values: dict) -> str:
    """The page an entry goes back to after it was saved: the list of its kind - a fill-up on the tab of its energy."""
    if key == "counters":
        return "trips?tab=counters"
    return "fuel?kind=second" if key == "fuel" and values.get("fuel_kind") == "second" else entities.url_name(key)


async def paid_rate(key: str, form: dict) -> tuple[str, float | None] | None:
    """(currency, what one unit is worth in the app's money) for an amount typed in another money into a fill-up - asked before the database
    is opened; None for the app's own."""
    home, paid = units.of().currency, (form.get("cur") or "").strip()
    priced = (form.get("price_total") or "").strip() or (form.get("price_per_unit") or "").strip()
    if key != "fuel" or paid not in units.CURRENCY or paid == home or not priced:  # (no price typed: no rate is asked for)
        return None
    with db.tx() as conn:
        if not plprices.enabled(conn):  # the rate comes from the internet: not without the permission
            return paid, None
    found = await run_in_threadpool(money.rate, home, paid, (form.get("date") or "").strip())
    return paid, found or 0.0


def from_abroad(values: dict, rate: tuple[str, float | None] | None) -> dict:
    """Turn the other money into the money of the app; returns what was paid, for the columns of the entry (empty when nothing was converted)."""
    if rate is None or (values.get("price_total") is None and values.get("price_per_unit") is None):
        return {}
    code, worth = rate
    if worth is None:
        raise FormError("err.rate_off")
    if not worth:
        raise FormError("err.rate")
    paid = values.get("price_total")
    if paid is not None:
        values["price_total"] = round(paid * worth, 2)
    if values.get("price_per_unit") is not None:
        values["price_per_unit"] = round(values["price_per_unit"] * worth, 6)
    return {"paid_total": paid, "paid_cur": code} if paid is not None else {}


def note_paid(conn: sqlite3.Connection, vid: int, row_id: int, paid: dict) -> None:
    conn.execute(
        "UPDATE fuel SET paid_total = ?, paid_cur = ? WHERE id = ? AND vehicle_id = ?",
        (paid.get("paid_total"), paid.get("paid_cur"), row_id, vid),
    )


@app.post("/v/{vid}/{key:entity}")
async def entity_add(request: Request, vid: int, key: str):
    key = entities.key_of_url(key)
    entity = ENTITIES.get(key)
    if entity is None:
        raise HTTPException(404)
    form = entities.plain_amounts(entity, await form_dict(request))  # "1.200" is one thousand two hundred, not 1.20
    rate = await paid_rate(key, form)
    try:
        with db.tx() as conn:
            vehicle = vehicle_or_404(conn, vid)
            choices = None
            if key == "trips":
                form, choices = tripnames.trip_form(conn, form, vehicle_id=vid)
            values = entities.parse_form(
                entity, form, units.of(vehicle), entry_base(vehicle, key, form), choices
            )  # typed in the units shown
            paid = from_abroad(values, rate) if key == "fuel" else {}
            if key == "fuel" and not vehicle["fuel2_type"]:
                values["fuel_kind"] = "main"  # a car with one energy has no second one to book on
            if (
                key == "tires"
                and conn.execute("SELECT 1 FROM tires WHERE vehicle_id = ? AND season = ?", (vid, values.get("season"))).fetchone()
            ):
                raise FormError("err.tires_one_per_season")  # summer, winter and all-season: one set each
            new_id = entities.insert(conn, entity, vid, values)
            if key == "trips" and (me := tripnames.mine(conn, signed_in_name(request))) and tripnames.same(values.get("driver"), me):
                tripnames.merge(conn, "driver", [me])  # (a drive saved as yourself: you are on the list of drivers from now on)
            if paid:
                note_paid(conn, vid, new_id, paid)
            asked = (form.get("invoice") or "").strip()
            from_invoice = (
                asked.isdigit()
                and rights.allows(conn, request, vid, "costs", "edit")
                and invoice_book.finish(conn, vid, int(asked), entity.table)
            )  # booked from a paper: it was only read, it goes
    except FormError as exc:
        return entity_page(request, vid, "trips" if key == "counters" else key, form, exc.args, status=400)
    events.changed()
    response = go(request, f"/v/{vid}/{entry_back(key, values)}", "inv_booked" if from_invoice else "saved")
    if key == "trips":
        _show_new_trips(response, request, vid, values.get("driver"))
    return response


@app.post("/v/{vid}/{key:entity}/{row_id:int}")
async def entity_update(request: Request, vid: int, key: str, row_id: int):
    key = entities.key_of_url(key)
    entity = ENTITIES.get(key)
    if entity is None:
        raise HTTPException(404)
    form = entities.plain_amounts(entity, await form_dict(request))  # "1.200" is one thousand two hundred, not 1.20
    rate = await paid_rate(key, form)
    try:
        with db.tx() as conn:
            vehicle = vehicle_or_404(conn, vid)
            choices = None
            if key == "trips":  # the category it has stays valid, also when it was taken off the list
                old_trip = conn.execute("SELECT category FROM trips WHERE id = ? AND vehicle_id = ?", (row_id, vid)).fetchone()
                form, choices = tripnames.trip_form(conn, form, old_trip["category"] if old_trip else None)
            values = entities.parse_form(entity, form, units.of(vehicle), entry_base(vehicle, key, form), choices)
            if key == "fuel" and not vehicle["fuel2_type"]:
                values["fuel_kind"] = "main"
            if key == "fuel":
                paid = from_abroad(values, rate)
                old = conn.execute("SELECT price_total FROM fuel WHERE id = ? AND vehicle_id = ?", (row_id, vid)).fetchone()
                was, now = (old["price_total"] if old else None), values.get("price_total")
                if paid:
                    note_paid(conn, vid, row_id, paid)
                elif not (was and now and abs(now - was) <= was * 0.1):  # a small change is the bank's own rate: what was paid stays
                    conn.execute("UPDATE fuel SET paid_total = NULL, paid_cur = NULL WHERE id = ? AND vehicle_id = ?", (row_id, vid))
            if key == "trips":
                entities.drop_untouched_times(form, values)
            entities.update(conn, entity, vid, row_id, values)
            if key == "trips" and (me := tripnames.mine(conn, signed_in_name(request))) and tripnames.same(values.get("driver"), me):
                tripnames.merge(conn, "driver", [me])  # (a drive saved as yourself: you are on the list of drivers from now on)
            if key == "fuel":  # the person has seen and saved it: a noticed refuel needs no reminder any more
                conn.execute("UPDATE fuel SET auto_open = 0 WHERE id = ? AND vehicle_id = ?", (row_id, vid))
    except FormError as exc:
        if key == "trips":  # a trip is changed on its own page, so that page says what is wrong (whatever page the form was sent from)
            return _trip_page(request, vid, row_id, exc.args, status=400, typed=form)
        return entity_page(request, vid, "trips" if key == "counters" else key, form, exc.args, edit_id=row_id, status=400)
    events.changed()
    if key == "trips" and form.get("back") == "trip":
        return go(request, f"/v/{vid}/trips/{row_id}", "saved")
    return go(request, f"/v/{vid}/{entry_back(key, values)}", "saved")


@app.post("/v/{vid}/{key:entity}/{row_id:int}/delete")
def entity_delete(request: Request, vid: int, key: str, row_id: int):
    key = entities.key_of_url(key)
    entity = ENTITIES.get(key)
    if entity is None:
        raise HTTPException(404)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        kind = None
        if key == "fuel":  # back to the tab the entry stood on
            row = conn.execute("SELECT fuel_kind FROM fuel WHERE id = ? AND vehicle_id = ?", (row_id, vid)).fetchone()
            kind = row["fuel_kind"] if row else None
        entities.delete(conn, entity, vid, row_id)
    events.changed()
    return go(request, f"/v/{vid}/{entry_back(key, {'fuel_kind': kind})}", "deleted")


@app.post("/v/{vid}/maintenance/{row_id}/done")
async def task_done(request: Request, vid: int, row_id: int):
    """A job is done: today's date and the odometer (or the km typed in the shown unit) become its last completion - and the service book gets a line for it,
    ALWAYS: what was done stands in the book (owner's order 2026-12-05; there is no switch, a posted ``book`` means nothing). Only when the book has an entry of
    today that counts for this job already (a visit entered first, or the second press of the day) is that entry the line and no second one is written."""
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        typed = None
        try:
            typed = round(units.of(vehicle).from_d(entities.parse_distance(str(form.get("km", "")), "f.odometer")))
        except (ValueError, TypeError, FormError):
            typed = None
        summary.mark_task_done(conn, vid, row_id, typed)
    events.changed()
    return go(request, f"/v/{vid}/maintenance", "saved")


@app.post("/v/{vid}/appointments/{row_id}/done")
def appointment_done(request: Request, vid: int, row_id: int):
    """The check mark on the row of an appointment: it is done now. One that repeats makes the next one (entities.py: the hook after a save)."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        entities.update(conn, entities.APPOINTMENTS, vid, row_id, {"done": 1})
    events.changed()
    return go(request, f"/v/{vid}/appointments", "saved")


@app.post("/v/{vid}/tires/{row_id}/mount")
def tire_mount(request: Request, vid: int, row_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        _mount_tire(conn, vid, row_id)
    events.changed()
    return go(request, f"/v/{vid}/tires?edit=1", "saved")


# ------------------------------------------------------------------ fuel report


@app.get("/v/{vid}/costs")
def fuel_report(request: Request, vid: int):
    t_ = i18n.translator(config.language())
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        unit = unit_for(vehicle["fuel_type"])
        shown = units.of(vehicle)
        series = [(label, shown.c(value, unit)) for label, value in fuelstats.consumption_series(conn, vid)]
        asked_group, asked_count = request.query_params.get("g", ""), request.query_params.get("n", "")
        group = asked_group if asked_group in fuelstats.PERIODS else "month"
        if asked_count.isdigit() and int(asked_count) > 0:
            # a number from an old address (180 days, 5 weeks) is carried to the nearest choice instead of being thrown away
            count = fuelstats.same_span(int(asked_count), group, group)
        elif not asked_group:  # opened without a choice: the shortest span that holds all the entries
            count = fuelstats.default_months(conn, vid)
        else:  # a grouping was chosen (a link without a number): its usual span
            count = fuelstats.DEFAULT_COUNT[group]
        both = energy.kinds(vehicle)
        two = len(both) == 2  # a car with two energies: the money of each is a category of its own (the first stays the colour it was)
        first_name = t_(
            "report.c_charge" if two and both[0]["electric"] else "report.c_fuel"
        )  # (a range extender's first energy is electricity; one energy: as ever)
        second_name = (t_("report.c_charge") if both[1]["electric"] else t_("fuel_type." + both[1]["fuel"])) if two else ""
        by_colour = ["fuel", "service", "mods", "parts", "fixed"] + (["fuel2"] if two else [])  # the order of the colours b1 ... b6
        label = {
            "fuel": first_name, "fuel2": second_name, "service": t_("report.c_service"), "mods": t_("report.c_mods"),
            "parts": t_("report.c_parts"), "fixed": t_("report.c_fixed"),
        }  # fmt: skip
        names = [label[k] for k in by_colour]
        cost_rows = fuelstats.costs(conn, vid, group, count)
        cost_totals = [sum(r[k] for r in cost_rows) for k in by_colour]
        cost_chart = charts.bars_svg(
            [(_period_label(r["key"], group), [r[k] for k in by_colour]) for r in cost_rows],
            unit=f" {units.of().cur}",
            names=names,
        )
        km_rows = fuelstats.kilometres(conn, vid, group, count)
        km_chart = charts.bars_svg([(_period_label(k, group), [shown.d(v) if v else 0]) for k, v in km_rows], unit=f" {shown.dist_unit}")
        km_total = sum(v for _k, v in km_rows if v)
        kinds = fuelstats.kinds_of(conn, vid)  # (the order of the page: the second energy stands next to the first)
        kind = request.query_params.get("c", "")
        kind = kind if kind in kinds else ""
        spent_all = sum(cost_totals)
        total_of = dict(zip(by_colour, cost_totals, strict=True))
        shares = [
            {"kind": k, "name": label[k], "sum": total_of[k], "pct": total_of[k] / spent_all * 100}
            for k in kinds
            if total_of[k] > 0 and spent_all > 0
        ]
        listing = fuelstats.expenses(conn, vid, group, count, kind)
        every_names = {
            "year": t_("every.year"),
            "halfyear": t_("every.halfyear"),
            "quarter": t_("every.quarter"),
            "month": t_("every.month"),
            "once": t_("every.once"),
        }
        for e in listing:
            if e["kind"] == "fixed":
                e["sub"] = every_names.get(e["every"], "")  # how often it is paid, shown under the name
        exp_months: list[dict] = []
        for e in listing:
            if not exp_months or exp_months[-1]["key"] != e["date"][:7]:
                exp_months.append({"key": e["date"][:7], "sum": 0.0, "rows": []})
            exp_months[-1]["sum"] += e["cost"]
            exp_months[-1]["rows"].append(e)
        km_shown = shown.d(km_total) if km_total else 0
        top = max(listing, key=lambda e: e["cost"]) if listing else None
        window = fuelstats.period_start(group, count, date.today()).isoformat()
        series = [(label, value) for label, value in series if label[:10] >= window]
        months = [
            {"month": m.month, "km": shown.d(m.km), "per_100": shown.c(m.per_100, unit) if m.per_100 else None, "spent": m.spent}
            for m in fuelstats.periods(conn, vid, group, count)
        ]
        stats = {
            k: (shown.c(v, unit) if k in ("avg_per_100", "last_per_100") and v else v) for k, v in fuelstats.overall(conn, vid).items()
        }
        return render(
            request,
            "report.html",
            **vehicle_ctx(conn, vehicle, "report"),
            months=months,
            group=group,
            count=count,
            counts=fuelstats.PERIODS[group],
            count_names={c: t_(f"report.span_{group}_{'one' if c == 1 else 'other'}", n=c) for c in fuelstats.PERIODS[group]},
            span_counts={g: fuelstats.same_span(count, group, g) for g in fuelstats.PERIODS},  # (switching the grouping keeps the span)
            period_groups=tuple(fuelstats.PERIODS),
            stats=stats,
            chart=charts.line_svg(series[-40:], unit=f" {shown.consumption_unit(unit)}", trend=5),
            price_chart=charts.line_svg(fuelstats.price_series(conn, vid, window)[-60:], unit=f" {units.of().cur}", trend=5),
            inv_sums=invoice_book.sums(conn, vid),
            cost_chart=cost_chart,
            cost_names=names,
            cost_totals=cost_totals,
            spent_all=spent_all,
            per_period=spent_all / count if spent_all else 0,
            per_km100=spent_all / km_shown * 100 if km_shown and spent_all else None,
            shares=shares,
            kind=kind,
            kinds=kinds,
            exp_months=exp_months,
            exp_count=len(listing),
            exp_sum=sum(e["cost"] for e in listing),
            top=top,
            km_chart=km_chart,
            km_total=shown.d(km_total),
            unit=unit,
            unit2=both[1]["unit"]
            if two
            else unit,  # (the amounts of the second energy's fill-ups: kWh for the electricity of a plug-in hybrid)
            cost_label=label,
            second_icon=entities.fuel_icon(both[1]["fuel"], "second") if two else "",
            first_icon=entities.fuel_icon(both[0]["fuel"]) if two else "",
        )


# ------------------------------------------------------------------ trips


@app.get("/v/{vid}/trips/{trip_id}")
def trip_detail(request: Request, vid: int, trip_id: int):
    return _trip_page(request, vid, trip_id)


def _trip_page(request: Request, vid: int, trip_id: int, error=None, status: int = 200, typed: dict | None = None):
    """The page of one trip: its facts, the form to change it, the names of its places, its way. ``typed``: what a form that could not be saved held."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        trip = conn.execute("SELECT * FROM trips WHERE id = ? AND vehicle_id = ?", (trip_id, vid)).fetchone()
        if trip is None:
            raise HTTPException(404)
        points = trips.trip_points(conn, trip_id)
        return render(
            request,
            "trip.html",
            status=status,
            error=error,
            **vehicle_ctx(conn, vehicle, "trips"),
            **tripnames.context(conn, i18n.translator(config.language()), tripnames.mine(conn, signed_in_name(request)), vid),
            form=typed or {},
            windows=entities.trip_windows(conn, vid, trip_id, trip["date"]),
            trip=trip,
            spots=_trip_spots(conn, vid, trip_id),
            radii=aliases.RADII,
            unit=unit_for(vehicle["fuel_type"]),  # (the consumption of the trip computer is in the unit of the car's first energy)
            distance=trips.trip_distance(trip),
            computer=trips.computer_fits(trip["avg_kmh"], trip["bc_minutes"], trips.trip_distance(trip)),
            route=charts.route_svg([(p["lat"], p["lon"]) for p in points]),
            point_count=len(points),
        )


def _trip_spots(conn, vid: int, trip_id: int) -> dict:
    """What the card "name this place" needs: per side the own name, if one holds the point."""
    known = aliases.rows(conn, vid)
    return {side: aliases.match(known, *point) for side, point in aliases.ends(conn, [trip_id]).get(trip_id, {}).items()}


@app.post("/v/{vid}/trip-default/{kind}")
async def trip_default_change(request: Request, vid: int, kind: str):
    """The star in the windows of the categories / drivers (``static/tripnames.js``): the usual one of this car (``name`` = the VALUE of the entry; empty =
    none). While drives of the car do not carry it yet, the first answer only ASKS (nothing is written); ``past`` = "all" then writes it on every one of them,
    "new" leaves them. Writing over the drives of the past is for an administrator: anybody else is not asked and sets the usual one for new drives only."""
    if kind not in tripnames.KINDS:
        raise HTTPException(404)
    form = await form_dict(request)
    say = i18n.translator(config.language())
    name, past = (str(form.get(k) or "") for k in ("name", "past"))
    may_all = auth_web._admin_ok(request)
    if past == "all" and not may_all:
        return JSONResponse({"message": say("acct.need_admin")}, status_code=403)
    changed, label = 0, ""
    try:
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            former = tripnames.usual(conn, vid, kind)
            value = tripnames.listed(conn, kind, name) if tripnames.clean(name) else ""
            label = dict(tripnames.items(conn, kind, say)).get(value, value)
            if value and may_all and past not in ("all", "new"):
                count, others = tripnames.not_theirs(conn, vid, kind, value)
                if count:
                    if kind == "driver":
                        parts = [say("tn.usual_ask", name=label, n=count), say("tn.usual_ask_else", n=others) if others else ""]
                    else:
                        parts = [say("tn.usual_ask_category", name=label, n=count)]
                    return {
                        "ask": " ".join(p for p in [*parts, say("tn.usual_ask_final")] if p),
                        "title": say("tn.usual_title" if kind == "driver" else "tn.usual_title_category"),
                        "yes": say("tn.usual_yes"),
                        "no": say("tn.usual_no"),
                    }
            tripnames.set_usual(conn, vid, kind, value)
            if value and past == "all":
                changed = tripnames.assign_all(conn, vid, kind, value)
            # what a new drive takes without a usual one: the signed-in person / the ordinary category
            fallback = tripnames.mine(conn, signed_in_name(request)) if kind == "driver" else tripnames.default_category(conn)
    except tripnames.NameRefused as exc:
        return JSONResponse({"message": say(str(exc))}, status_code=400)
    if changed:  # (the pages and Home Assistant may show it)
        events.changed()
    if not value:
        message = say("tn.usual_off")
    else:
        message = say("tn.usual_done_all", name=label, n=changed) if changed else say("tn.usual_done", name=label)
    return {"value": value, "changed": changed, "message": message, "former": former, "fallback": fallback}


@app.post("/trip-names/{kind}")
async def trip_names_change(request: Request, kind: str):
    """The window of the categories / drivers (``static/tripnames.js``): add, rename or take off the list, for the whole installation. Answers in JSON, so what
    was typed into the form of the trip behind the window stays. ``old`` and the ``name`` of a delete are the VALUE of an entry (tripnames.items)."""
    if kind not in tripnames.KINDS:
        raise HTTPException(404)
    form = await form_dict(request)
    say = i18n.translator(config.language())
    action, name, old = (str(form.get(k) or "") for k in ("action", "name", "old"))
    changed = 0
    try:
        with db.tx() as conn:
            if rights.limited(request) and (action != "add" or not rights.allows_somewhere(conn, request, "trips", "edit")):
                raise rights.Denied()
            if action == "add":
                value, message = tripnames.add(conn, kind, name, say), say("tn.added")
            elif action == "rename":
                value, changed = tripnames.rename(conn, kind, old, name, say)
                message = say("tn.renamed_label") if value in tripnames.BUILTIN and kind == "category" else say("tn.renamed", n=changed)
            elif action == "delete":
                tripnames.remove(conn, kind, name)
                value, message = name, say("tn.deleted")
            else:
                raise HTTPException(400)
            listed = tripnames.items(conn, kind, say)
            default = tripnames.default_category(conn) if kind == "category" else ""
            stays = tripnames.fixed(conn, kind)
    except tripnames.NameRefused as exc:
        return JSONResponse({"message": say(str(exc))}, status_code=400)
    if action != "add":  # (the pages and Home Assistant may show the name)
        events.changed()
    return {
        "value": value,
        "name": dict(listed).get(value, value),
        "names": [label for _value, label in listed],
        "items": listed,
        "default": default,
        "fixed": stays,
        "changed": changed,
        "message": message,
    }


@app.post("/v/{vid}/trips/{trip_id}/place")
async def trip_place_name(request: Request, vid: int, trip_id: int):
    form = await form_dict(request)
    name = " ".join(str(form.get("name") or "").split())[: aliases.MAX_NAME]
    radius = str(form.get("radius") or "")
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if conn.execute("SELECT 1 FROM trips WHERE id = ? AND vehicle_id = ?", (trip_id, vid)).fetchone() is None:
            raise HTTPException(404)
        point = aliases.ends(conn, [trip_id]).get(trip_id, {}).get(str(form.get("end") or ""))
        if point and name:
            aliases.save(conn, vid, *point, name, int(radius) if radius.isdigit() else aliases.DEFAULT_RADIUS)
    events.changed()  # (the last trip is named with these in Home Assistant)
    return go(request, f"/v/{vid}/trips/{trip_id}", "saved")


@app.post("/v/{vid}/trips/{trip_id}/start-estimate")
async def trip_start_estimate(request: Request, vid: int, trip_id: int):
    """Take (``use=1``) or dismiss (``use=0``) the suggested start of a drive whose recording began late."""
    form = await form_dict(request)
    use = form.get("use")
    if use not in ("0", "1"):
        raise HTTPException(400)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if not trips.answer_estimate(conn, vid, trip_id, use == "1"):
            raise HTTPException(404)
    events.changed()
    back = f"/v/{vid}/trips/{trip_id}" if form.get("back") == "trip" else f"/v/{vid}/trips?open={trip_id}"
    return go(request, back, "saved")


@app.post("/v/{vid}/trips/{trip_id}/place/{alias_id}/delete")
async def trip_place_delete(request: Request, vid: int, trip_id: int, alias_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        conn.execute("DELETE FROM place_aliases WHERE id = ? AND vehicle_id = ?", (alias_id, vid))
    events.changed()
    return go(request, f"/v/{vid}/trips/{trip_id}", "deleted")


@app.get("/v/{vid}/trips/{trip_id}/track.json")
def trip_track_json(vid: int, trip_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if conn.execute("SELECT 1 FROM trips WHERE id = ? AND vehicle_id = ?", (trip_id, vid)).fetchone() is None:
            raise HTTPException(404)
        trip = conn.execute("SELECT * FROM trips WHERE id = ?", (trip_id,)).fetchone()
        data = trips.stats(trips.trip_points(conn, trip_id))
        km = trips.trip_distance(trip) or data["km"]
        shown, base = units.of(), unit_for(vehicle_or_404(conn, vid)["fuel_type"])
        overall = fuelstats.overall(conn, vid)
        est: dict = {}
        if km and overall["avg_per_100"]:  # an estimate: the average consumption of the car x the driven km (x the average price)
            litres = km * overall["avg_per_100"] / 100
            est = {
                "per100": f"{shown.c(overall['avg_per_100'], base):.1f}".replace(".", ","),
                "per100_unit": shown.consumption_unit(base),
                "amount": f"{shown.v(litres, base):.1f}".replace(".", ","),
                "amount_unit": shown.vol_unit(base),
                "cost": f"{km * overall['cost_per_100'] / 100:.2f}".replace(".", ",") if overall["cost_per_100"] else None,
                "cur": shown.cur,
            }
        data["estimate"] = est
    return JSONResponse(data, headers={"Cache-Control": "no-cache"})


@app.get("/v/{vid}/trips/{trip_id}/track.gpx")
def trip_gpx(vid: int, trip_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        trip = conn.execute("SELECT * FROM trips WHERE id = ? AND vehicle_id = ?", (trip_id, vid)).fetchone()
        if trip is None:
            raise HTTPException(404)
        data = trips.gpx_bytes(aliases.named(conn, vid, [trip])[0], trips.trip_points(conn, trip_id))
    return Response(data, media_type="application/gpx+xml", headers={"Content-Disposition": f'attachment; filename="trip-{trip_id}.gpx"'})


@app.post("/v/{vid}/trips-import")
async def trips_import(request: Request, vid: int):
    form = await request.form()
    upload = form.get("gpx")
    if upload is None or not getattr(upload, "filename", ""):
        return go(request, f"/v/{vid}/trips", "err.required")
    try:
        data = await upload.read(trips.MAX_GPX_BYTES + 1)
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            posted, choices = tripnames.trip_form(conn, {"category": form.get("category")}, vehicle_id=vid)
            category = posted["category"] if posted["category"] in choices["category"] else None
            trips.import_gpx(conn, vid, data, category)
    except trips.GpxError as exc:
        return go(request, f"/v/{vid}/trips", exc.args[0])
    events.changed()
    response = go(request, f"/v/{vid}/trips", "saved")
    _show_new_trips(response, request, vid)
    return response


def _trip_labels(conn: sqlite3.Connection) -> dict[str, str]:
    t = i18n.translator(config.language())
    keys = {
        "title": "trips.logbook", "period": "exp.period", "total": "exp.total",
        "date": "f.date", "start": "f.start_time", "end": "f.end_time", "end_date": "f.end_date", "from": "f.start_place", "to": "f.end_place",
        "start_km": "f.start_km", "end_km": "f.end_km", "distance": "f.distance", "category": "f.category", "purpose": "f.purpose", "driver": "f.driver",
    }  # fmt: skip
    labels = {k: t(v) for k, v in keys.items()}
    for cat, label in tripnames.category_labels(conn, t).items():  # a category of one's own is its own name
        labels["cat." + cat] = label
    return labels


@app.get("/v/{vid}/trips-export.{fmt}")
def trips_export(vid: int, fmt: str, start: str | None = None, end: str | None = None, range: str | None = None):
    if fmt not in ("csv", "pdf"):
        raise HTTPException(404)
    start, end = fuel_export_mod.resolve_range(range, start, end) if range else trips.parse_range(start, end)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        rows = trips.trips_in_range(conn, vid, start, end)
        if start.startswith("0000"):  # everything: the period shown is the one of the drives
            dates = [r["date"] for r in rows if r["date"]]
            start, end = (min(dates), max(dates)) if dates else (date.today().isoformat(),) * 2
        rows = aliases.named(conn, vid, rows)
        shown = units.of()  # in the distance unit of the server (miles where it shows miles)
        if fmt == "csv":
            data, media = trips.csv_bytes(rows, _trip_labels(conn), shown.d, shown.dist_unit), "text/csv; charset=utf-8"
        else:
            data, media = trips.pdf_bytes(vehicle, rows, start, end, _trip_labels(conn), shown.d, shown.dist_unit), "application/pdf"
    return Response(data, media_type=media, headers={"Content-Disposition": f'attachment; filename="logbook-{start}-{end}.{fmt}"'})


@app.get("/v/{vid}/fuel-export.{fmt}")
def fuel_export(vid: int, fmt: str, range: str | None = None, start: str | None = None, end: str | None = None):
    if fmt not in ("csv", "pdf"):
        raise HTTPException(404)
    first, last = fuel_export_mod.resolve_range(range, start, end)
    t = i18n.translator(config.language())
    shown = units.of()
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        unit = unit_for(vehicle["fuel_type"])
        rows = fuel_export_mod.fills_in_range(conn, vid, first, last)
        conv = {"dist": shown.d, "vol": lambda x: shown.v(x, unit), "price": lambda x: shown.price_vol(x, unit)}
        fuels = None
        if vehicle["fuel2_type"]:  # a bi-fuel car: a column says which fuel each fill-up was, and the second fuel keeps its own unit
            unit2 = unit_for(vehicle["fuel2_type"])
            conv["vol2"], conv["price2"] = lambda x: shown.v(x, unit2), lambda x: shown.price_vol(x, unit2)
            fuels = {"main": t(f"fuel_type.{vehicle['fuel_type']}"), "second": t(f"fuel_type.{vehicle['fuel2_type']}")}
        labels = {k: t(v) for k, v in {
            "date": "f.date", "odometer": "f.odometer", "amount": "f.amount", "price_unit": "f.price_unit", "price_total": "f.price_total",
            "full_tank": "f.full_tank", "station": "f.station", "notes": "f.notes", "fuel_kind": "f.fuel_kind", "title": "fuel.title",
            "period": "exp.period", "all": "fx.r_all",
        }.items()}  # fmt: skip
        if fmt == "csv":
            data, media = fuel_export_mod.csv_bytes(rows, labels, conv, fuels), "text/csv; charset=utf-8"
        else:
            data, media = fuel_export_mod.pdf_bytes(vehicle, rows, first, last, labels, conv, fuels), "application/pdf"
    name = "all" if first.startswith("0000") else f"{first}-{last}"
    return Response(data, media_type=media, headers={"Content-Disposition": f'attachment; filename="fuel-{name}.{fmt}"'})


# ------------------------------------------------------------------ the papers: their page is gone, their files are in the explorer


def _doc_path(vid: int, doc: sqlite3.Row) -> Path:
    return docfiles.path(vid, doc)  # (the file of an invoice lives in the explorer; one from before it at its old place)


@app.get("/v/{vid}/docs")
def docs_moved(request: Request, vid: int):
    """The old address of the page Documents: what was on it is in the folder Documents of the page Files now."""
    return go(request, f"/v/{vid}/files")


# ------------------------------------------------------------------ stations


@app.get("/stations")
def stations_legacy(request: Request):
    """Stations belong to ONE vehicle: the old address leads to the first car."""
    with db.tx() as conn:
        cars = rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall())
        target = f"/v/{slugs.slug_of(conn, cars[0]['id'])}/stations" if cars else "/vehicles"
    return RedirectResponse(f"{request.state.base}{target}", status_code=303)


def station_country() -> str:
    """The country of the installation (Home Assistant knows it); empty where there is none: then no source is "the one of the country"."""
    return ha.country() if ha.available() else ""


def station_context(request: Request, vehicle: sqlite3.Row, view: dict | None = None) -> dict | None:
    """What the station search needs for THIS vehicle: its last known position (or the phone's, the browser asks for it) and the result when
    the user pressed search. Nothing is requested online until then. ``view`` is the energy the page shows (``fuel_view``): the search follows it - fuel
    stations for petrol and diesel, charging points for electricity (a plug-in hybrid has both, one on each tab). None where there is nothing to search: no
    open source knows the stations of natural gas and autogas."""
    view = view or {"two": False, "electric": vehicle["fuel_type"] == "electric", "fuel": vehicle["fuel_type"], "query": ""}
    if view["two"] and view["fuel"] in ("lpg", "cng"):
        return None
    q = request.query_params
    with db.tx() as conn:
        pos = vehicle_status.rows(conn, vehicle["id"]).get("position")  # (not there for who may not see the map)
    car_pos: tuple[float, float] | None = None
    if pos and pos[0]:
        try:
            lat, lon = pos[0].split(",")
            car_pos = (float(lat), float(lon))
        except ValueError:
            car_pos = None
    origin = car_pos
    where = "car"
    error = None
    address = " ".join((q.get("addr") or "").split())[
        :120
    ]  # a typed address (``addr``: ``q`` is the search of the list below): where the phone cannot tell its position, or the car has none
    try:
        if address:
            origin, where = None, "addr"  # found below, when the search is pressed
        elif q.get("lat") and q.get("lon"):
            origin, where = (entities.parse_float(q["lat"], "f.lat"), entities.parse_float(q["lon"], "f.lon")), "me"
    except FormError:
        error = "err.number"
    with db.tx() as conn:
        allowed = vehicle_status.map_tiles_enabled(
            conn
        )  # the one permission to load from the internet (asked once on this page and the map)
        admin = auth_web._admin_ok(request)
    searched = bool(q.get("go")) and allowed  # without it nothing is searched, and nothing can be pressed
    electric = view["electric"]
    fuel = "diesel" if view["fuel"] == "diesel" else "e5"  # what the car needs: no question about it
    radius = 15.0  # kilometres, fixed
    radius_km = radius
    country = station_country()
    blocked = stations.key_gap(
        country, electric
    )  # the country has a source that needs a key, and there is none yet: the search waits for it
    if blocked:
        searched = False
    place = ""
    if searched and where == "addr" and error is None:
        from . import places

        near = None
        if car_pos:  # the area of the car first: "Main Street 1" is meant in the town the car is in
            near = (car_pos[0] - 0.5, car_pos[1] - 0.7, car_pos[0] + 0.5, car_pos[1] + 0.7)
        found = places.search(address, config.language(), near)  # the search service of the map, the same as on the map page
        if found is None:
            error = "err.address_failed"
        elif not found:
            error = "err.address_none"
        else:
            origin, place = (found[0]["lat"], found[0]["lon"]), found[0]["address"] or found[0]["name"]
    results: list[stations.Station] = []
    min_kw, plugs = 0, ()
    if electric:  # charging points: distance or power first, at least 22 / 50 / 150 kW; the plugs are the car's (its passport)
        sort = "power" if q.get("sort") == "power" else "distance"
        min_kw = int(q["kw"]) if q.get("kw") in ("22", "50", "150") else 0
        plugs = tuple(
            dict.fromkeys(p for p in (vehicle["plug_ac"], vehicle["plug_dc"]) if p)
        )  # the plugs of THIS car, from its passport: no question in the search
        source_list = stations.charge_sources(country)
        source = stations.default_charge_source(country)
        if searched and origin is not None and error is None:
            try:
                results, source = stations.nearby_charge(origin[0], origin[1], radius_km, source, sort, min_kw, plugs)
            except stations.StationsError as exc:
                error = exc.args[0]
    else:
        sort = q.get("sort") if q.get("sort") in ("price", "distance") else "price"  # the one choice left: price or distance first
        source_list = stations.sources(country)
        source = stations.default_source(country)
        if searched and origin is not None and error is None:
            try:
                # Tankerkönig knows Germany only: abroad (in Poland for sure, anywhere else when it finds nothing) the map's stations are listed
                if source == "tankerkoenig" and plprices.in_poland(*origin):
                    source = "osm"
                results, source = stations.nearby(origin[0], origin[1], radius_km, fuel, source, sort)
                if not results and source == "tankerkoenig":
                    results, source = stations.nearby(origin[0], origin[1], radius_km, fuel, "osm", sort)
            except stations.StationsError as exc:
                error = exc.args[0]
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        nav_key = navproviders.for_person(conn, me["id"] if me else None)  # the navigation app of THIS person (Settings -> User)

    def keep() -> str:
        """The place of this search as the end of an address: the position of the phone, or the typed address (the car needs nothing)."""
        if where == "me":
            return f"&lat={quote(q.get('lat', ''))}&lon={quote(q.get('lon', ''))}"
        return f"&addr={quote(address)}" if where == "addr" else ""

    def link(**change) -> str:
        """The address of this search with something changed (the sort, the power): the same place stays - unless the change names another one
        (``lat='', lon='', addr=''`` is the car)."""
        now = {"sort": sort, "kw": str(min_kw) if min_kw else "", "kind": "second" if view["query"] else ""}
        if where == "me":
            now.update({"lat": q.get("lat", ""), "lon": q.get("lon", "")})
        elif where == "addr":
            now["addr"] = address
        now.update({k: ("" if v is None else str(v)) for k, v in change.items()})
        return "?go=1" + "".join(f"&{k}={quote(v)}" for k, v in now.items() if v) + "#stations"

    return {
        "car_pos": car_pos, "origin": origin, "where": where, "results": results, "error": error, "electric": electric, "fuel": fuel,
        "sort": sort, "radius": radius, "source": source, "searched": searched, "has_key": next((s["has_key"] for s in source_list if s["id"] == source), False),
        "sources": source_list, "info": next((s for s in source_list if s["id"] == source), source_list[0]),
        "min_kw": min_kw, "plugs": plugs, "link": link, "nav": lambda r: navproviders.url(nav_key, r.lat, r.lon, r.name) or "",
        "blocked": blocked, "address": address, "place": place, "keep": keep(), "off": not allowed, "admin": admin,
    }  # fmt: skip


@app.get("/v/{vid}/stations")
def stations_page(request: Request, vid: int):
    """The fuel stations are a part of the fuel page now (same query string)."""
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
    query = request.url.query
    return RedirectResponse(f"{request.state.base}/v/{slug}/fuel{'?' + query if query else ''}#stations", status_code=303)


# ------------------------------------------------------------------ integrations & modules


@app.get("/integrations")
def integrations_page(request: Request):
    """The old page *Integrations & modules* (a switch for ALL cars, and the settings of the integrations that the System tab shows as well) is gone: a
    car has ONE page for its integrations. The address keeps working: it leads to the page of the car in use (the web app's own, the one asked for, the one
    opened last, the first); without a car, to the vehicles."""
    with db.tx() as conn:
        cars = rights.only_visible(
            conn, conn.execute("SELECT id, name, slug FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall()
        )
    car = _current_car(request, cars)
    return RedirectResponse(
        f"{request.state.base}/v/{car['slug']}/integrations" if car else f"{request.state.base}/vehicles", status_code=303
    )


@app.post("/integrations/{key}")
async def integrations_save(request: Request, key: str):
    if key not in integrations.BY_KEY:
        raise HTTPException(404)
    form = await form_dict(request)
    was_on = key == "mqtt" and config.mqtt_discovery_enabled()
    if key == "mqtt" and (form.get("host") or "").strip() and config.stored_setting("int.mqtt.enabled") is None:
        form["enabled"] = "1"  # the first own broker that is entered switches the sensors on - no second visit needed
    with db.tx() as conn:
        if was_on and not form.get("enabled"):
            publisher.remove_all(conn)  # switched off: the cars' entities leave Home Assistant again
        integrations.save(conn, key, form)
        if key == "mqtt" and not form.get(
            "toggle_only"
        ):  # a broker typed in is the one to use; an empty address goes back to the broker of Home Assistant
            db.set_setting(conn, "int.mqtt.use_ha", "0" if (form.get("host") or "").strip() else "1")
    config.forget_settings()
    if key == "mqtt":
        publisher.stop()  # reconnect with the new settings (manual broker or the Home Assistant default)
        publisher.start()
        events.changed()
    return go(request, "/settings/system#mqtt", "int_saved")


# ------------------------------------------------------------------ settings, backup


MQTT_ERRORS = {
    "auth": "mqtt.err_auth",
    "refused": "mqtt.err_refused",
    "dns": "mqtt.err_dns",
    "timeout": "mqtt.err_timeout",
    "unreach": "mqtt.err_unreach",
    "protocol": "mqtt.err_protocol",
    "other": "mqtt.err_other",
}  # the reason the broker is not reached -> its text
SETTINGS_SECTIONS = ("car", "user", "system")  # the tabs, in this order: the car, the person, the whole app
OLD_SECTIONS = ("design", "region")  # the former tabs now live on the System tab; their addresses still work


@app.get("/settings")
def settings_page(request: Request):
    return RedirectResponse(f"{request.state.base}/settings/{'user' if rights.limited(request) else 'car'}", status_code=303)


def _settings_tabs(current: str) -> list[dict]:
    t = i18n.translator(config.language())
    titles = {"user": t("set.user"), "car": t("set.car"), "system": t("set.system")}
    ic = {"user": "account", "car": "car", "system": "settings"}
    shown = ("user",) if rights.limited_now() else SETTINGS_SECTIONS  # (the car's and the app's settings are for administrators)
    return [{"key": k, "href": f"/settings/{k}", "title": titles[k], "on": k == current, "icon": ic.get(k)} for k in shown]


def _ha_check_text(step: dict) -> str:
    """One line of the Home Assistant check, in the language of the app."""
    t = i18n.translator(config.language())
    extra = {k: v for k, v in step.items() if k not in ("ok", "key", "reason")}
    if step["key"] == "mqtt_down":
        reason = MQTT_ERRORS.get(step.get("reason", ""), "mqtt.err_other")
        return t("check.mqtt_down", reason=t(reason))
    return t("check." + step["key"], **extra)


def _settings_section(request: Request, section: str):
    if section in ("user", "system") and rights.is_admin(request):
        hausers.refresh(max_age=hausers.OPEN_S)  # the people of Home Assistant as they are now (over the network: before the transaction)
    with db.tx() as conn:
        account = auth_web.account_context(request, conn)
        map_tiles = vehicle_status.map_tiles_enabled(conn)
        server: dict = {}
        if section == "system":  # only this tab shows the facts of the server, and collecting them reads every package
            from . import about as about_info

            info = about_info.collect(conn)
            server = {
                "version": config.app_version(),
                "python": info["python"],
                "db": info["db"],
                "files": info["files"],
                "total": info["total"],
                "vehicles": len(info["vehicles"]),
                "entries": info["entries"],
            }
        has_users = accounts.has_users(conn)
        design_ctx = _design_context(conn)
        app_update = appupdate.status(conn)
        auto_install = db.get_setting(conn, autoupdate.SETTING, "") == "1"
        auto_last = autoupdate.last(conn)
        me = account.get("acct_me")
        cars = rights.only_visible(conn, conn.execute("SELECT * FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall())
        car = _current_car(request, cars)
        notify_prefs = notify.prefs(conn, me["id"]) if me else {"service": "", "events": [], "enabled": True}
        notify_matrix = notify.matrix(conn, me["id"]) if me and section == "user" else None
        car_ctx = _car_context(conn, car) if section == "car" and car is not None else {}
        legacy_ha = (
            ha_legacy.pending(conn, car["id"]) if section == "car" and car is not None else []
        )  # entities of the removed card, not yet read
        system_theme = themes.current(conn)
        start_car = userprefs.get(conn, me["id"], "start_car") if me else None
        my_design = userprefs.get(conn, me["id"], "design") if me else None
        my_nav = userprefs.get(conn, me["id"], "nav") if me else None
        nav_system = navproviders.name_of(navproviders.chosen(conn) or navproviders.DEFAULT)
        push_dev = push.devices(conn, me["id"]) if me else []
        mcp_state = mcp.state(conn) if section == "system" else None
        calfeed = (
            calendar_feed.state(conn) if section == "system" and auth_web._admin_ok(request) else None
        )  # the calendar to subscribe to: its secret address is for administrators (None: also while the function is off)
        push_urgent = bool(me) and notify.is_urgent(conn, me["id"])
        tidy = cleanup.info(conn) if section == "system" else None
        vehicle_rows = conn.execute(
            "SELECT id, name, slug, plate, archived FROM vehicles ORDER BY archived, name COLLATE NOCASE"
        ).fetchall()
        vehicle_rows = rights.only_visible(conn, vehicle_rows)
    car_interval, log_limits = None, (None, None)
    if section == "car" and car:
        with db.tx() as conn:
            car_interval = connectors.interval_s(conn, car["id"])
            log_limits = (connectors.log_keep(conn, car["id"]), connectors.log_days(conn, car["id"]))
    return render(
        request,
        "settings_section.html",
        unit_systems=units.SYSTEMS,
        currencies=units.CURRENCIES,
        default_units=units.default_system(),
        region_clock=regional.clock(),
        tz_key=regional.zone_key(),
        tz_auto=regional.automatic_zone(),
        tz_list=regional.zones(),
        date_key=regional.date_key(),
        time_key=regional.time_key(),
        date_examples={k: date(2026, 12, 31).strftime(f) for k, f in regional.DATES.items()},
        auto_date=date(2026, 12, 31).strftime(i18n.LANGUAGES[config.language()]["date"]),
        default_currency=units.default_currency(),
        country_key=countries.chosen() or "auto",
        country_auto=inspection.auto_label(i18n.translator(config.language())),
        countries=inspection.choices(i18n.translator(config.language())),
        section=section,
        calfeed=calfeed,
        mqtt_host=integrations.get("mqtt", "host") or "",
        mqtt_port=integrations.get("mqtt", "port") or "",
        mqtt_user=integrations.get("mqtt", "username") or "",
        mqtt_pw_set=bool(integrations.get("mqtt", "password")),
        mqtt_auto=bool(config.os.environ.get("MQTT_HOST")),
        mqtt_enabled=config.mqtt_discovery_enabled(),
        mqtt_available=config.mqtt_settings() is not None,
        mqtt_connected=publisher.connected,
        mqtt_notice_sensor=config.ha_notice_sensor_enabled(),
        mqtt_use_ha=config.mqtt_use_ha_broker(),
        ha_check=hacheck.last,
        ha_check_text=_ha_check_text,
        ha_groups_off=config.ha_groups_off(),
        mqtt_error=i18n.translator(config.language())(MQTT_ERRORS[publisher.last_error]) if publisher.last_error in MQTT_ERRORS else "",
        ha_available=ha.available(),
        has_key=bool(config.tankerkoenig_key()),
        external_url=config.external_url(),
        has_users=has_users,
        direct_state=_direct_state(has_users),
        published_port=ha.published_port(),
        push_urgent=push_urgent,
        vehicle_rows=vehicle_rows,
        map_tiles=map_tiles,
        nav_providers=[(k, n) for k, n, _t in navproviders.PROVIDERS],
        nav_chosen=config.stored_setting(navproviders.SETTING) or "",
        geocoder_url=config.stored_setting("map.geocoder_url") or "",
        pre_update=(db.copy_info(db.update_copies()[0]) if section == "system" and db.update_copies() else None),
        diag_on=diag.switch() if section == "system" else False,
        diag_stats=diag.stats() if section == "system" else None,
        cleanup=tidy,
        diag_windows=diag.window_choices(),
        server=server,
        lock_after=auth_web.lock_after(),
        lock_minutes=auth_web.lock_seconds() // 60,
        acct_blocked=auth_web.blocked() if section == "system" and auth_web._admin_ok(request) else None,
        **design_ctx,
        my_design=my_design,
        my_nav=my_nav or "",
        nav_system_name=nav_system,
        picker_icons=icon_set.PICKER_ICONS,
        section_tabs=_settings_tabs(section),
        tab=None,
        v=car if section == "car" else None,
        nav_vid=car["id"] if car else None,
        system_design=section != "car",  # only the Car tab shows the design of the car; the others show the system's own
        switch_to="/settings/car?car=" if section == "car" else "",
        car=car,
        legacy_ha=legacy_ha,
        intervals=connectors.INTERVALS,
        interval=car_interval,
        log_keep=log_limits[0],
        log_days=log_limits[1],
        log_keep_choices=connectors.LOG_KEEP_CHOICES,
        log_days_choices=connectors.LOG_DAYS_CHOICES,
        system_theme=system_theme,
        **car_ctx,
        **account,
        notify_prefs=notify_prefs,
        mcp_state=mcp_state,
        notify_matrix=notify_matrix,
        start_car=start_car,
        app_update=app_update,
        ha_update=selfupdate.info(),
        auto_install=auto_install,
        auto_last=auto_last,
        may_update=addons_web._may_manage(request),
        notify_events=notify.EVENTS,
        notify_general=notify.GENERAL,
        push_devices=push_dev,
    )


def _current_car(request: Request, cars) -> sqlite3.Row | None:
    """The car the Car tab is about: the one the address asks for (?car=), else the web app's own car, else the one opened last, else the first. A link that
    names a car must win: the cookie of ``/app/<car>`` also stays in a browser tab, and the link "back up this car" led to ANOTHER car's backup."""
    if not cars:
        return None
    by = {c["slug"]: c for c in cars} | {str(c["id"]): c for c in cars}
    for token in (request.query_params.get("car"), request.cookies.get(APP_COOKIE), request.cookies.get(LAST_CAR)):
        if token and token in by:
            return by[token]
    return cars[0]


def _car_context(conn, car) -> dict:
    """Everything the Car tab shows besides the car itself: photos / videos, Home Assistant entities, backup, its design."""
    from . import pagemods

    panel = {f"media_{k}": val for k, val in media.panel(conn, car["id"]).items()}
    return {
        **panel,
        "has_codes": pagemods.has_secrets(conn, car["id"]),
        "ha_entities": ha.list_entities() if ha.available() else [],
        "car_accent": themes.clean_accent(car["accent"])
        or themes.clean_accent(db.get_setting(conn, themes.ACCENT_SETTING, ""))
        or themes.DEFAULT_ACCENT,
    }


def _design_context(conn) -> dict:
    """What the design picker needs (Settings -> Design and the first start)."""
    names = themes.offered(conn)
    return {
        "theme_list": names,
        "theme_meta": {name: themes.meta(name) for name in names},
        "theme_attr_of": {name: themes.attr(name) for name in names},
        "theme_file_of": {name: (themes.base_of(name) if themes.base_of(name) != themes.DEFAULT else None) for name in names},
        "custom_themes": themes.CUSTOM,
        "accent": themes.clean_accent(db.get_setting(conn, themes.ACCENT_SETTING, "")) or themes.DEFAULT_ACCENT,
        "accent_presets": themes.PRESETS,
    }


def _register_settings_sections() -> None:
    for name in SETTINGS_SECTIONS:

        def page(request: Request, _name: str = name):  # the annotation matters: FastAPI hands over the request
            return _settings_section(request, _name)

        app.add_api_route(f"/settings/{name}", page, methods=["GET"], include_in_schema=False)


_register_settings_sections()


def _old_section(request: Request, _name: str = "system"):
    """Design and Region were tabs of their own; now they are cards of System (the old addresses keep working)."""
    return _settings_section(request, "system")


for _old in OLD_SECTIONS:
    app.add_api_route(f"/settings/{_old}", _old_section, methods=["GET"], include_in_schema=False)


@app.post("/settings/language")
async def settings_language(request: Request):
    form = await form_dict(request)
    lang = form.get("language", "")
    if lang not in i18n.CATALOGS:
        return go(request, "/settings/system#region", "err.choice")
    with db.tx() as conn:
        db.set_setting(conn, "language", lang)
        db.set_setting(conn, "setup.language", "1")
    return go(request, "/settings/system#region", "saved")


@app.post("/settings/units")
async def settings_units(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        system, currency = form.get("units", ""), form.get("currency", "")
        db.set_setting(conn, "region.units", system if system in units.SYSTEMS and system != units.DEFAULT_SYSTEM else None)
        db.set_setting(conn, "region.currency", currency if currency in units.CURRENCY else None)
    return go(request, "/settings/system#units", "saved")


@app.post("/settings/country")
async def settings_country(request: Request):
    """The country whose inspection rule estimates the next inspection (server-bound; empty = automatic, ``none`` = no estimate)."""
    form = await form_dict(request)
    choice = form.get("country", "")
    if choice and choice != countries.NONE and choice not in inspection.RULES:
        return go(request, "/settings/system#country", "err.choice")
    with db.tx() as conn:
        db.set_setting(conn, countries.SETTING, choice or None)
    config.forget_settings()
    return go(request, "/settings/system#country", "saved")


@app.post("/settings/timezone")
async def settings_timezone(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        chosen = form.get("tz", "")
        db.set_setting(conn, regional.TZ_SETTING, chosen if chosen in regional.zones() else None)
    config.forget_settings()
    regional.apply()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/system#region", "saved")


@app.post("/settings/datetime")
async def settings_datetime(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        day, clock = form.get("date", ""), form.get("time", "")
        db.set_setting(conn, regional.DATE_SETTING, day if day in regional.DATES else None)
        db.set_setting(conn, regional.TIME_SETTING, clock if clock in regional.TIMES else None)
    config.forget_settings()
    return go(request, "/settings/system#datetime", "saved")


@app.post("/settings/cleanup")
async def settings_cleanup(request: Request):
    """Run the database cleanup now; with ``old``, also the old free signals nothing names any more."""
    form = await form_dict(request)
    done = await run_in_threadpool(cleanup.run, form.get("old") == "1")
    return go(request, "/settings/system#cleanup", "clean.done" if done else "clean.busy")


@app.post("/settings/cleanup-auto")
async def settings_cleanup_auto(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, cleanup.AUTO, None if form.get("auto") == "1" else "0")
    return go(request, "/settings/system#cleanup", "saved")


@app.post("/settings/theme")
async def settings_theme(request: Request):
    form = await form_dict(request)
    choice = form.get("theme", "")
    with db.tx() as conn:
        db.set_setting(conn, themes.SETTING, choice if choice in themes.available() and choice != themes.DEFAULT else None)
    return go(request, "/settings/system#theme", "saved")


@app.post("/about/egg")
async def about_egg(request: Request):
    """A hidden design found (five taps on the logo of the About page): it joins the choice of designs; the answer says so in the words of the app."""
    form = await form_dict(request)
    with db.tx() as conn:
        found = themes.unlock(conn, form.get("key", ""))
    if found is None:
        return JSONResponse({"ok": False}, status_code=404)
    t = i18n.translator(config.language())
    return JSONResponse({"ok": True, "text": t("egg.design", name=t("theme." + found))})


@app.post("/settings/accent")
async def settings_accent(request: Request):
    """The colour of the designs "dark / light with your own colour" (one colour for the whole server; applies at once, no Save)."""
    form = await form_dict(request)
    color = themes.clean_accent(form.get("accent"))
    if color is None:
        raise HTTPException(400)
    with db.tx() as conn:
        db.set_setting(conn, themes.ACCENT_SETTING, color)
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/system#theme", "saved")


@app.get("/settings/accent-preview")
def settings_accent_preview(c: str = "", s: str = "dark"):
    """The accent family of a colour as CSS, so the colour wheel can show it live before it is saved (the maths stays in one place)."""
    color = themes.clean_accent(c)
    if color is None:
        raise HTTPException(400)
    return Response(
        themes.accent_css(color, s if s in ("light", "auto") else "dark"), media_type="text/css", headers={"Cache-Control": "no-store"}
    )


@app.post("/settings/haptics")
async def settings_haptics(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        if me is not None and rights.personal(request):  # people are told apart: everybody changes only their own choice
            userprefs.put(conn, me["id"], "haptics", "1" if form.get("haptics") else "0")
        else:  # no port: one setting for the system
            db.set_setting(conn, "ui.haptics", "1" if form.get("haptics") else "0")
    return go(request, "/settings/user#prefs", "saved")


def _direct_state(has_users: bool) -> str:
    """What "direct access" is right now: off (no port mapped), accounts (reachable, protected), locked (port, but nobody can sign in), unknown."""
    known, port = ha.network_port()
    if not known:
        return "unknown"
    if port is None:
        return "off"
    if has_users:
        return "accounts"
    return "locked"


@app.post("/settings/auto-install")
async def settings_auto_install(request: Request):
    """Opt-in, off by default: package updates that ask for nothing new are installed after a look for updates (autoupdate.py)."""
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, autoupdate.SETTING, "1" if form.get("auto_install") else None)
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/system#updates", "saved")


@app.get("/settings/app-update/state")
def settings_app_update_state():
    """Asked while the updates run: the version that answers, and whether a package is still being set up."""
    return JSONResponse({"version": __version__, **pluginsvc.progress()}, headers={"Cache-Control": "no-store"})


@app.post("/settings/app-update/install")
def settings_app_update_install(request: Request):
    """Ask Home Assistant to install the newer Car Assistant - never while a package is still being set up."""
    if not addons_web._may_manage(request):
        return JSONResponse({"ok": False}, status_code=403)
    if pluginsvc.progress()["busy"]:
        return JSONResponse({"ok": False, "busy": True}, status_code=409)
    return JSONResponse({"ok": selfupdate.install()}, headers={"Cache-Control": "no-store"})


@app.post("/settings/app-update")
async def settings_app_update(request: Request):
    """Look once a day (on unless switched off) or now for a newer Car Assistant and for newer packages in the sources - one switch for both."""
    form = await form_dict(request)
    if "now" in form:

        def check_now() -> bool:  # (in a thread: the release file and the sources are read over the network)
            with db.tx() as conn:
                ok = appupdate.check(conn)
                for kind in sources.KINDS:  # the person pressed the button: the package sources are read as well
                    sources.refresh_all(conn, kind)
            appupdate.forget()
            autoupdate.start()
            return ok

        selfupdate.forget()
        ok = await run_in_threadpool(check_now)
        return go(request, "/settings/system#updates", "saved" if ok else "err.update_check")
    with db.tx() as conn:
        db.set_setting(conn, appupdate.SETTING, "1" if form.get("check") else "0")  # "0" is kept: unset means on
    appupdate.forget()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/system#updates", "saved")


@app.post("/settings/prefs")
async def settings_prefs(request: Request):
    """Everything that is only for the person who is signed in: the start car, the design and the touch feedback (only with a port), the size of the lists, the
    navigation app and whether the pages may be zoomed (that one only with a port as well). Without a sign-in (Home Assistant only) the size of the lists, the
    navigation and the zoom are ONE setting for the whole system."""
    form = await form_dict(request)
    size = lists.clean(form.get("page_size")) if "page_size" in form else None
    nav = str(form.get("nav") or "")
    zoom = "zoom_set" in form  # the switch is in the form (an unticked switch sends nothing: this tells 'off' from 'not in this form')
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        if me is None:  # nobody to keep their own settings: the system's
            if size is not None:
                db.set_setting(conn, lists.SETTING, str(size))
            if "nav" in form:
                navproviders.set_chosen(conn, nav)
        else:
            if "start_car" in form:
                choice = str(form.get("start_car") or "")
                valid = {
                    str(r["id"]) for r in rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0").fetchall())
                }
                userprefs.put(conn, me["id"], "start_car", choice if choice in valid else None)
            if rights.personal(request) and "design" in form:  # design and touch feedback are personal only when people sign in over a port
                design = str(form.get("design") or "")
                userprefs.put(conn, me["id"], "design", design if design in themes.available() else None)
            if size is not None:
                userprefs.put(conn, me["id"], "page_size", str(size))
            if "nav" in form:
                userprefs.put(conn, me["id"], "nav", nav if nav in navproviders.BY_KEY else None)  # '' = like the system
        for key, setting in (("haptics", "ui.haptics"), ("sweep", userprefs.SWEEP_SETTING)):
            if f"{key}_set" not in form:  # the switch is in the form (an unticked switch sends nothing)
                continue
            value = "1" if form.get(key) else "0"
            if me is not None and rights.personal(request):  # people are told apart: the choice is theirs
                userprefs.put(conn, me["id"], key, value)
            else:  # nobody signs in (or Home Assistant only): ONE setting for everybody
                db.set_setting(conn, setting, value)
        if zoom:
            if me is not None and rights.personal(
                request
            ):  # people are told apart: the choice is theirs (a page asks the same way: render)
                userprefs.put(conn, me["id"], "zoom", "1" if form.get("zoom") else "0")
            else:  # nobody signs in (or Home Assistant only): ONE setting for everybody
                db.set_setting(conn, userprefs.ZOOM_SETTING, "1" if form.get("zoom") else None)
    config.forget_settings()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/user#prefs", "saved")


@app.post("/settings/external-url")
async def settings_external_url(request: Request):
    """The address from which the app is reached from outside. Only once a user exists: without a login everyone on the internet could read the cars."""
    form = await form_dict(request)
    raw = form.get("host") if "host" in form else form.get("url", "")
    raw = (raw or "").strip()
    if "host" in form and raw and not raw.lower().startswith("http://"):  # https:// is fixed in front of the field
        raw = "https://" + raw.removeprefix("https://").removeprefix("HTTPS://")
    try:
        value = config.clean_external_url(raw)
    except ValueError as exc:
        return go(request, "/settings/system#external", str(exc))
    if value and is_home_assistant_address(
        value, ingress_origin(request)
    ):  # the address of Home Assistant itself is no address of this app
        return go(request, "/settings/system#external", "err.ext_is_ha")
    with db.tx() as conn:
        if value and not accounts.has_users(conn):
            return go(request, "/settings/system#external", "err.ext_needs_user")
        db.set_setting(conn, "ext.url", value or None)
        db.set_setting(
            conn, "ext.removed_ha", None
        )  # whatever the person saved, the note about the address that was taken out has done its work
    config.forget_external()
    return go(request, "/settings/system#external", "saved")


@app.post("/settings/external-url/ack")
async def settings_external_url_ack(request: Request):
    """The button under the note that a saved address of Home Assistant itself was taken out: the note goes."""
    with db.tx() as conn:
        db.set_setting(conn, "ext.removed_ha", None)
    return go(request, "/settings/system#external")


@app.post("/settings/map")
async def settings_map(request: Request):
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, vehicle_status.MAP_SETTING, "1" if form.get("tiles") else "0")
    if form.get("tiles"):
        from . import places

        places.kick()  # trips with coordinates get their place names
        if countries.current() == "PL":
            plprices.kick()  # and the official Polish price is there; elsewhere a page of a car that stands in Poland asks for it
    back = form.get("back", "")  # the question was answered on a page: stay there
    return go(request, auth_web._safe_next(back) if back else "/settings/system#online", "saved")


@app.post("/settings/navigation")
async def settings_navigation(request: Request):
    """Where a destination from the map goes: '' = automatic (the plugin of the car, else Google Maps), or one navigation service (server-wide)."""
    form = await form_dict(request)
    with db.tx() as conn:
        navproviders.set_chosen(conn, form.get("provider") or "")
    config.forget_settings()
    return go(request, "/settings/system#navigation", "saved")


@app.post("/settings/mqtt-groups")
async def settings_mqtt_groups(request: Request):
    """Which rough groups of data go to Home Assistant (a switch that is off takes its sensors out of Home Assistant again)."""
    form = await form_dict(request)
    with db.tx() as conn:
        for group in config.HA_GROUPS:
            db.set_setting(conn, f"int.mqtt.group.{group}", "1" if form.get(f"g_{group}") else "0")
    config.forget_settings()
    publisher.resend()
    events.changed()
    return go(request, "/settings/system#mqtt", "saved")


@app.post("/settings/mqtt-source")
async def settings_mqtt_source(request: Request):
    """Use the broker of Home Assistant (on: nothing to enter) or an own broker (off: host, port and login appear)."""
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, "int.mqtt.use_ha", "1" if form.get("enabled") else "0")
    config.forget_settings()
    publisher.stop()  # connect again with the broker that is meant now
    publisher.start()
    events.changed()
    return go(request, "/settings/system#mqtt", "saved")


@app.post("/settings/mqtt-notices")
async def settings_mqtt_notices(request: Request):
    """Switch the sensor *Last notification* in Home Assistant on or off (server-wide; on by default)."""
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, "int.mqtt.notice_sensor", "1" if form.get("enabled") else "0")
    config.forget_settings()
    publisher.resend()  # the entity appears (or is taken away) at the next round
    events.changed()
    return go(request, "/settings/system#mqtt", "saved")


@app.post("/settings/geocoder")
async def settings_geocoder(request: Request):
    """The address used for place names (a Nominatim-compatible server); empty = the public OpenStreetMap service. https only."""
    from . import places

    form = await form_dict(request)
    try:
        value = places.clean_source(form.get("url") or "")
    except ValueError as exc:
        return go(request, "/settings/system#online", str(exc))
    with db.tx() as conn:
        db.set_setting(conn, "map.geocoder_url", value or None)
    config.forget_settings()
    return go(request, "/settings/system#online", "saved")


@app.post("/settings/google")
async def settings_google(request: Request):
    """Offer a magnifier next to the passport fields that opens a Google search (nothing is sent by the app; the link is only opened by a click)."""
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, "google.help", "1" if form.get("help") else "0")
    return go(request, "/settings/system#online", "saved")


def _fuel_back(raw: str) -> str:
    """Where a fuel setting returns to: the fuel page of a car (its settings panel, on the tab of the energy it was set on), else the System page."""
    hit = re.fullmatch(r"(/v/[a-z0-9-]{1,60}/fuel)(\?kind=second)?", raw or "")
    if hit is None:
        return "/settings/system"
    return hit.group(1) + ("?kind=second&fs=1" if hit.group(2) else "?fs=1") + "#fuel-settings"


@app.post("/settings/fuelkey")
async def settings_fuelkey(request: Request):
    """The own key for a fuel price source that needs one (empty + remove = delete it). Nothing is requested from a service without its key."""
    from . import chargeproviders, fuelproviders

    form = await form_dict(request)
    pid = (form.get("id") or "")[:24]
    back = _fuel_back(form.get("back") or "")
    if form.get("kind") == "charge":  # the key of a charging-point provider (Open Charge Map ...)
        defn = chargeproviders.load().get(pid)
        if defn is None or not defn["key"]:
            return go(request, back, "err.number")
        name, rule = f"int.chargekey.{pid}", r"[^A-Za-z0-9._~+/=-]"
    elif pid == "tankerkoenig":
        name, rule = "int.tankerkoenig.api_key", r"[^A-Za-z0-9-]"
    else:
        defn = fuelproviders.load().get(pid)
        if defn is None or not defn["key"]:
            return go(request, back, "err.number")
        name, rule = f"int.fuelkey.{pid}", r"[^A-Za-z0-9._~+/=-]"
    key = re.sub(rule, "", (form.get("api_key") or ""))[:200]
    with db.tx() as conn:
        if key:
            db.set_setting(conn, name, key)
        elif form.get("remove"):
            db.set_setting(conn, name, None)
    config.forget_settings()
    if pid == "tankerkoenig" and form.get("kind") != "charge":
        # the key is looked at once, so the card can say whether it works (one small request, started by this save; not without the permission)
        with db.tx() as conn:
            allowed = vehicle_status.map_tiles_enabled(conn)
        if allowed:
            await run_in_threadpool(stations.check_tankerkoenig_key)
    return go(request, back, "saved")


@app.post("/v/{vid}/home-price")
async def vehicle_home_price(request: Request, vid: int):
    """The price per kWh at home (the charging page's settings): slow charging without a bill is counted with it, marked as an estimate. Empty = none."""
    form = await form_dict(request)
    raw = (form.get("price") or "").replace(",", ".").strip()
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
        if not raw:
            charge_detect.set_home_price(conn, vid, None)
        else:
            try:
                value = float(raw)
            except ValueError:
                value = 0.0
            if not 0 < value <= 10:
                return go(request, _fuel_back(f"/v/{slug}/fuel"), "err.number")
            charge_detect.set_home_price(conn, vid, value)
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, _fuel_back(f"/v/{slug}/fuel"), "saved")


@app.post("/settings/fuel-defaults")
async def settings_fuel_defaults(request: Request):
    """What the fuel page starts with: the preferred source (the search radius is fixed at 15 km)."""
    form = await form_dict(request)
    wanted = (form.get("source") or "")[:24]
    charge = form.get("kind") == "charge"
    known = {s["id"] for s in (stations.charge_sources() if charge else stations.sources())}
    with db.tx() as conn:
        db.set_setting(conn, "charge.source" if charge else "fuel.source", wanted if wanted in known else None)
    config.forget_settings()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, _fuel_back(form.get("back") or ""), "saved")


@app.post("/settings/notifications")
async def settings_notifications(request: Request):
    """The signed-in person's way to be told (the Home Assistant notify service)."""
    form = await request.form()
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        if me is None:
            return go(request, "/settings/user", "acct.need_admin")
        notify.save_service(conn, me["id"], str(form.get("service") or ""))
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/user#notifications", "saved")


@app.post("/settings/notifications/matrix")
async def settings_notifications_matrix(request: Request):
    """The whole notification matrix of the signed-in person: events per car, the choice for new cars, the general events."""
    form = await request.form()
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        if me is None:
            return go(request, "/settings/user", "acct.need_admin")
        notify.save_matrix(conn, me["id"], form)
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/user#notify-matrix", "saved")


@app.post("/settings/notifications/urgent")
async def settings_notifications_urgent(request: Request):
    """The signed-in person's switch: send my messages as urgent (web push)."""
    form = await request.form()
    with db.tx() as conn:
        me = auth_web._acting_user(request, conn)
        if me is None:
            return go(request, "/settings/user", "acct.need_admin")
        notify.save_urgent(conn, me["id"], bool(form.get("urgent")))
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, "/settings/user#notifications", "saved")


@app.post("/settings/notifications/test")
async def settings_notifications_test(request: Request):
    """A test message to the person's own devices."""
    t = i18n.translator(config.language())
    back = "/settings/user#notifications"

    def send() -> bool | None:  # (in a thread: the message goes out over the network)
        with db.tx() as conn:
            me = auth_web._acting_user(request, conn)
            if me is None:
                return None
            service = notify.prefs(conn, me["id"])["service"]
            if (not notify.push_mode() and not service) or (notify.push_mode() and not push.devices(conn, me["id"])):
                return None
            # as a car's own message looks: its name on top (the car of this web app, else the one opened last) - the phone writes the app's name under it
            car = _current_car(
                request,
                rights.only_visible(
                    conn, conn.execute("SELECT id, name, slug FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall()
                ),
            )
            title = car["name"] if car else "Car Assistant"
            ok, _error = notify._deliver(conn, me["id"], service, title, t("notify.test"), "", again=True)
            return bool(ok)

    ok = await run_in_threadpool(send)
    if ok is None:
        return go(request, back, "err.required")
    return go(request, back, "notify_ok" if ok else "notify_fail")


@app.post("/settings/mqtt-rebuild")
def settings_mqtt_rebuild(request: Request):
    """Take every car's sensors out of Home Assistant and put them back: new entity IDs from the names as they are now (and the language now)."""
    with db.tx() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM vehicles WHERE archived = 0")]
    ok = publisher.rebuild(ids)
    return go(request, "/settings/system#mqtt", "mqtt_rebuilt" if ok else "err.mqtt_not_connected")


@app.post("/settings/mqtt-check")
def settings_mqtt_check(request: Request):
    """*Check Home Assistant*: a test message through the whole way (like the test push) and the entity IDs Home Assistant gave the sensors."""
    hacheck.run()
    return go(
        request,
        "/settings/system#mqtt-check",
        "saved" if all(s["ok"] is not False for s in hacheck.last["steps"]) else "mqtt_check_problem",
    )


@app.post("/settings/republish")
def settings_republish(request: Request):
    publisher.resend()
    events.changed()
    return go(request, "/settings/system", "saved")


@app.post("/settings/refresh-live")
def settings_refresh_live(request: Request):
    with db.tx() as conn:
        pks = [
            row["id"]
            for row in conn.execute("SELECT id, manifest FROM vehicle_addons WHERE active = 1")
            if '"bridge"' in (row["manifest"] or "")
        ]
    for pk in pks:
        habridge.request_run(pk)  # every Home Assistant plugin reads its entities again, now
    events.changed()
    return go(request, "/settings/system", "saved")


@app.get("/settings/backup.zip")
def settings_backup(request: Request):
    """The plain backup: the secrets stay sealed with this system's key (useless anywhere else)."""
    name = f"car-assistant-backup-{date.today().isoformat()}.zip"
    try:
        return zipdownload.respond(lambda out: backup.create(out=out), f'attachment; filename="{name}"')
    except backup.BackupError as exc:  # the files are larger than a restore may read
        return go(request, "/settings/system#backup", exc.args[0])


@app.get("/settings/pre-update.db")
def settings_pre_update(request: Request):
    """The copy of the database from before the last update that changed it (db._keep_copy): the file as it was, sealed secrets as they were."""
    copies = db.update_copies()
    if not copies:
        return go(request, "/settings/system#backup", "err.not_found")
    info = db.copy_info(copies[0])
    name = f"car-assistant-before-update-{info['when'][:10]}-schema{info['schema']}.db"
    return FileResponse(
        copies[0],
        media_type="application/vnd.sqlite3",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"},
    )


@app.post("/settings/backup.zip")
async def settings_backup_secure(request: Request):
    """The backup; with a passphrase typed in the form the secrets (tokens, passwords, keys, access codes) travel in an encrypted block, so a restore on
    another system brings them back. A passphrase never belongs into an address, so this is a form."""
    passphrase = (await form_dict(request)).get("passphrase", "")
    name = f"car-assistant-backup-{date.today().isoformat()}{'-with-secrets' if passphrase else ''}.zip"
    try:  # (in a thread of its own: a backup takes a while and must not hold up every other page)
        return await run_in_threadpool(
            zipdownload.respond, lambda out: backup.create(passphrase or None, out=out), f'attachment; filename="{name}"'
        )
    except backup.BackupError as exc:
        return go(request, "/settings/system#backup", exc.args[0])


@app.post("/settings/restore")
async def settings_restore(request: Request):
    form = await request.form()
    upload = form.get("backup")
    if upload is None or not getattr(upload, "filename", "") or form.get("confirm") != "1":
        return go(request, "/settings/system", "err.required")
    raw = upload.file  # (the file on disk: a restore reads it member by member, not as one block in memory)
    passphrase = "" if form.get("no_secrets") == "1" else str(form.get("passphrase") or "")
    locked = await run_in_threadpool(
        backup.secrets_state, raw
    )  # (a restore reads and writes a lot: in a thread of its own, the other pages stay served)
    if locked == "passphrase" and not passphrase and form.get("no_secrets") != "1":
        return go(request, "/settings/system#backup", "err.bk_need_passphrase")  # nothing is replaced before the person chose

    with db.tx() as conn:
        before = {r["id"] for r in conn.execute("SELECT id FROM vehicles")}

    def replace() -> bool:  # no plugin service runs meanwhile: each starts again with the restored settings and token
        with pluginsvc.held():
            return backup.restore(raw, passphrase)

    try:
        lost = await run_in_threadpool(replace)
    except backup.BackupError as exc:
        return go(request, "/settings/system#backup", exc.args[0])
    import threading

    from . import restoresetup

    config.forget_settings()
    config.forget_external()
    with db.tx() as conn:
        gone = before - {r["id"] for r in conn.execute("SELECT id FROM vehicles")}
    for vid in sorted(gone):  # a car the backup does not have: its device leaves Home Assistant, on the broker that knew it
        publisher.vehicle_deleted(vid)
    publisher.stop()  # connect with the broker of the restored settings, not the one before
    publisher.start()
    threading.Thread(
        target=restoresetup.repair_all, daemon=True, name="restore-packages"
    ).start()  # the files of the installed packages are not in a backup
    events.changed()
    return go(request, "/", "restored_part" if lost else "restored")


@app.exception_handler(404)
async def not_found(request: Request, exc):
    # the layout names cars and plates: never for a stranger, a plugin's token or an open address (icons, static files)
    stranger = getattr(request.state, "external", False) and getattr(request.state, "user", None) is None
    if not hasattr(request.state, "base") or stranger or auth_web.is_public(request.url.path) or getattr(request.state, "api_token", None):
        return Response("Not found", status_code=404)
    return render(request, "error.html", status=404, nf_path=request.url.path[:120])


@app.exception_handler(rights.Denied)
async def no_access(request: Request, exc: rights.Denied):
    """Rights per person: what this person may not. A car they may not know about answers like a page that does not exist."""
    if exc.status == 404:
        return render(request, "error.html", status=404, nf_path=request.url.path[:120])
    if request.headers.get("x-requested-with") or "application/json" in request.headers.get("accept", ""):
        return JSONResponse({"ok": False, "error": i18n.translator(config.language())("err.no_access")}, status_code=403)
    return render(request, "error.html", status=403, denied=True)


from . import (  # noqa: E402,F401
    addons_web,
    assets_web,
    auth_web,
    calendar_web,
    codingimport_web,
    connectors_web,
    demo_web,
    diag_web,
    emergency_web,
    equipment_web,
    files_web,
    fuelimport_web,
    habridge_web,
    invoice_web,
    linkmap_web,
    manual_web,
    map_web,
    mcp_web,
    media_web,
    nav_web,
    oauth_web,
    pagemods_web,
    push_web,
    receipt_web,
    registration_web,
    setupflow_web,
    soot_web,
    sources_web,
    tiles_web,
    traffic_web,
    tripimport_web,
    tripplaces_web,
    users_web,
    vehiclebackup_web,
    wallbox_web,
    widgets_web,
)  # register the login, account, plugin API, navigation and page-module routes
