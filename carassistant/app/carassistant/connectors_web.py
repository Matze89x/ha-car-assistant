"""Routes of the Plugin API (``/api/v1``) and the token management on the Integrations page."""

from __future__ import annotations

import functools
import hashlib
import json
import logging
import re
import sqlite3
import threading
import time
import zlib
from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from . import (
    __version__,
    auth_web,
    config,
    connectors,
    db,
    deprecations,
    diagsession,
    events,
    faultcatalog,
    linkmap,
    notify,
    rights,
    scans,
    summary,
)
from .web import app, form_dict, go, render

MAX_BODY = 20_000
MAX_DATA_BODY = 100_000  # ``POST data``: one call with all channels, own ones included (300 and more)
MAX_ROWS_BODY = 750_000  # ``POST rows``: up to 300 rows of 2000 characters
MAX_SETTINGS_BODY = 200_000  # ``PUT plugin-settings``: an output box holds up to 60,000 characters
MAX_LOG_BODY = 60_000
MAX_BIG_BODY = 400_000  # tracks, signals, page entries (after unpacking)
MAX_BATCH_BODY = 400_000  # ``POST .../batch`` (after unpacking); inside: up to ``connectors.MAX_TRACK_POINTS`` track points, ``MAX_EVENTS`` events, ``MAX_SIGNALS`` signals
BATCH_PARTS = (
    "data",
    "signals",
    "settings",
    "events",
    "track",
)  # the order they are applied in (``history`` - resent values with their own times - comes before them)
MAX_CATALOG_BODY = 4_000_000  # the fault texts of one car (after unpacking; faultcatalog.py)


class _TooLarge(Exception):
    pass


async def _body(request: Request, limit: int) -> bytes:
    """The request body; ``Content-Encoding: gzip`` is unpacked (the limit counts the unpacked size, so a small file cannot blow up)."""
    raw = await request.body()
    if request.headers.get("content-encoding", "").lower() == "gzip":
        unpacker = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            raw = unpacker.decompress(raw, limit + 1)
        except zlib.error as exc:
            raise ValueError("bad gzip") from exc
        if unpacker.unconsumed_tail:
            raise _TooLarge
    if len(raw) > limit:
        raise _TooLarge
    return raw


def _describe(data) -> str:
    """What a delivery contained, for the traffic view: the names of the fields and how many items - never a value."""
    if not isinstance(data, dict):
        return ""
    parts = []
    for key, value in list(data.items())[:12]:
        parts.append(f"{key}[{len(value)}]" if isinstance(value, list) else key)
    return ", ".join(parts)


_NOTE_LOCK = threading.Lock()
log = logging.getLogger(__name__)


def _note_call(request: Request, response, refusal, started: float) -> None:
    """What the app remembers of one call of a plugin (its log, the data points, the map). One after the other, as they ran before."""
    path = request.url.path
    if path.endswith(("/diag-session", "/diag-ready")) and refusal is None:
        return  # (lines of a live connection, about one call a second, and whether one can be made: nothing of them is noted or stored)
    with _NOTE_LOCK:
        vehicle_id = int(path.split("/")[4])
        token = getattr(request.state, "api_token", None)
        detail = getattr(request.state, "traffic_detail", "")
        with db.tx() as conn:
            addon_id = connectors.addon_for_token(conn, token["id"]) if token else None
            if (
                refusal is not None
                and token
                and isinstance(refusal, dict)
                and token["vehicle_id"] in (None, vehicle_id)  # (a call for another car says nothing in this car's log)
                and conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            ):
                connectors.note_refusal(
                    conn,
                    vehicle_id,
                    addon_id,
                    request.method,
                    "/".join(path.split("/")[5:]),
                    response.status_code,
                    refusal.get("error"),
                    refusal.get("message"),
                )
            if response.status_code < 400:  # the page *Interfaces* of the plugin shows what it really used (names only)
                parts = path.split("/")
                connectors.note_usage(conn, vehicle_id, addon_id, request.method, "/".join(["", *parts[1:4], "{id}", *parts[5:]]), detail)
                calls = getattr(request.state, "api_calls", None) or [(request.method, parts, getattr(request.state, "api_data", None))]
                for method, call_parts, body in calls:  # (a ``batch`` says what each of its parts did)
                    linkmap.record(conn, vehicle_id, addon_id, method, call_parts, body)
                    if method in ("POST", "PUT", "PATCH") and len(call_parts) > 5:
                        connectors.note_state(
                            conn, vehicle_id, addon_id, call_parts[5:], body
                        )  # the standing picture: every name with its last value
            body = getattr(request.state, "api_data", None)
            debug = connectors.debug_enabled(conn, vehicle_id, addon_id)
            if debug and body is not None:
                _hide_in_body(conn, token["id"] if token else None, body)
            sent = request.method in ("POST", "PUT", "PATCH", "DELETE") and body is not None
            if debug or (
                sent and not path.endswith("/logs")
            ):  # the log shows what goes back and forth: always what the plugin SENT, with debug every call
                connectors.record_traffic(
                    conn,
                    vehicle_id,
                    addon_id,
                    "api",
                    request.method,
                    path,
                    response.status_code,
                    int(request.headers.get("content-length") or 0),
                    round((time.monotonic() - started) * 1000),
                    detail,
                    connectors.mask_body(body)
                    if sent and debug
                    else "",  # (the values and the raw data only while debug is on; the standing picture is always kept)
                )


@app.middleware("http")
async def watch_connector_traffic(request: Request, call_next):
    """While debug is on for a car, note every call of a plugin to its Plugin API (address, status, size, time, field names)."""
    path = request.url.path
    if not path.startswith("/api/v1/vehicles/"):
        return await call_next(request)
    started = time.monotonic()
    response = await call_next(request)
    refusal = None
    if (
        400 <= response.status_code < 500
    ):  # a plugin's mistake (a wrong name, a wrong value): the log of the plugin AND of the add-on say what and why
        chunks = [chunk async for chunk in response.body_iterator]
        raw = b"".join(c if isinstance(c, bytes) else str(c).encode() for c in chunks)
        headers = {k: v for k, v in response.headers.items() if k.lower() not in ("content-length", "content-type")}
        response = Response(raw, status_code=response.status_code, headers=headers, media_type=response.media_type or "application/json")
        try:
            plain = (
                zlib.decompress(raw, 31) if response.headers.get("content-encoding") == "gzip" else raw
            )  # (the answer may already be compressed)
            refusal = json.loads(plain[:20000])
        except (ValueError, zlib.error):
            refusal = None
    try:
        await run_in_threadpool(_note_call, request, response, refusal, started)  # (a busy database must not stop the whole app)
    except (ValueError, IndexError, KeyError):
        pass
    except sqlite3.Error:  # the answer is made: a log line that could not be written must not turn it into an error
        log.warning("The call of a plugin could not be noted", exc_info=True)
    parts = path.split("/")
    for name, value in deprecations.headers(
        deprecations.for_endpoint(request.method, "/".join(["", *parts[1:4], "{id}", *parts[5:]]))
    ).items():
        response.headers[name] = value  # an announced change: the plugin author sees it in the first test run
    return response


_HALF_CHARACTER = re.compile(
    rb"\\u[dD][89a-fA-F]|\xed[\xa0-\xbf]|\x00"
)  # a body that may hold half a character: written as \udxxx, as raw bytes, or in UTF-16 / 32


async def _json(request: Request, limit: int):
    """(data, None) or (None, error response)."""
    try:
        raw = await _body(request, limit)
    except _TooLarge:
        return None, _err("too_large", "Body too large.", 413)
    except ValueError:
        return None, _err("invalid_gzip", "The body is not valid gzip.", 400)
    try:
        data = json.loads(raw or b"{}")
        if _HALF_CHARACTER.search(raw):
            # half a character (a text cut inside an emoji) could be stored but never sent out again - every page that shows it and the car's backup
            # would fail: it becomes "?"
            data = json.loads(json.dumps(data, ensure_ascii=False).encode("utf-8", "replace"))
    except (ValueError, RecursionError):  # (RecursionError: nested too deep to be read)
        return None, _err("invalid_json", "The body is not valid JSON.", 400)
    request.state.traffic_detail = _describe(data)
    request.state.api_data = data  # the connection map notes the values of a successful call
    return data, None


_INTAKE_LOCK = threading.Lock()  # the deliveries run one after the other, as they did on the event loop (a retry of the same scan or sequence number must not be stored twice)


def _intake(limit: int, allowed: bool = False):
    """A delivery of the Plugin API: the body is read on the event loop (``await``), everything after it - the blocking SQLite work - runs on a worker thread
    (``db.tx`` opens a connection of its own per call, so that is safe) and the loop keeps serving the other callers meanwhile. ``fn(request, vehicle_id, data)`` is a plain function."""

    def wrap(fn):
        async def route(request: Request, vehicle_id: int):
            if allowed and not _allowed(request, vehicle_id):
                return _err("forbidden", "This token is not allowed for this vehicle.", 403)
            data, failed = await _json(request, limit)
            if failed:
                return failed
            return await run_in_threadpool(_locked, fn, request, vehicle_id, data)

        route.__name__, route.__doc__ = fn.__name__, fn.__doc__
        return route

    return wrap


def _locked(fn, request, vehicle_id, data):
    with _INTAKE_LOCK:
        return fn(request, vehicle_id, data)


def _err(code: str, message: str, status: int) -> JSONResponse:
    return JSONResponse({"error": code, "message": message}, status_code=status)


def _allowed(request: Request, vehicle_id: int) -> bool:
    scope = request.state.api_token["vehicle_id"]
    return scope is None or scope == vehicle_id


def _minimal(request: Request) -> bool:
    """The caller asks for the smallest answer (feature ``minimal-answers``): ``Prefer: return=minimal`` or ``?compact=1``."""
    wanted = [t.strip().replace(" ", "").lower() for t in request.headers.get("prefer", "").replace(";", ",").split(",")]
    return "return=minimal" in wanted or request.query_params.get("compact", "").lower() in ("1", "true")


def _control_header(control: dict) -> str:
    return f"interval_s={control['interval_s']}; debug={int(bool(control['debug']))}"


def _answer(request: Request, body: dict, control: dict | None = None, headers: dict | None = None):
    """The answer of a delivery: ``body`` as it always was, or - when the caller asked for the smallest (``_minimal``) - ``204`` without a body, ``Preference-Applied``
    and what the app asks of the plugin in the one header ``X-Control`` (``interval_s=60; debug=0``). Errors never come through here: they keep their JSON body."""
    if not _minimal(request):
        return JSONResponse(body, headers=headers) if headers else body
    out = {"Preference-Applied": "return=minimal", **(headers or {})}
    if control is not None:
        out["X-Control"] = _control_header(control)
    return Response(status_code=204, headers=out)


def _cached(request: Request, body: dict):
    """A read the plugin polls (feature ``etag``): a weak ``ETag`` from a stable hash of the answer; the same ``If-None-Match`` is answered ``304`` without a body.
    ``Cache-Control: no-cache`` (keep it, but ask again). Only for answers that hold nothing secret that changes its meaning (a password is ``***`` or empty anyway)."""
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    tag = 'W/"' + hashlib.blake2s(raw.encode(), digest_size=8).hexdigest() + '"'
    headers = {"ETag": tag, "Cache-Control": "no-cache"}
    asked = [t.strip().removeprefix("W/") for t in request.headers.get("if-none-match", "").split(",") if t.strip()]
    if "*" in asked or tag.removeprefix("W/") in asked:
        return Response(status_code=304, headers=headers)
    return JSONResponse(body, headers=headers)


@app.get("/api/v1")
def api_root(request: Request):
    return {
        "name": "Car Assistant",
        "version": __version__,
        "api": 1,
        "connector": request.state.api_token["name"],
        "fields": sorted(connectors.KNOWN),
        "features": [
            "measured_at",
            "plugin-settings",
            "oil-change",
            "trip-summary",
            "position-names",
            "refuel-notify",
            "connection",
            "warning-details",
            "two-energies",
            "plugin-version",
            "scan-report",
            "fault-catalog",
            "clear-faults",
            "scan-state",
            "scan-withdraw",  # ``POST .../scan-state`` with ``{"withdraw": "clear_faults" | "scan" | "all", "reason"}``: the plugin gives back the request that is open
            "scan-partial",  # a report of ONE control unit (or some): ``partial`` - the units it does not name keep their last reading
            "items-headers",  # an ``items`` setting with ``headers`` (headings between own rows), ``max_rows`` up to 60, own rows in order
            "items-include",  # an ``items`` setting with ``include``: the rows of another one are drawn and sorted in its list (docs/plugins.md)
            "scan-modes",  # the buttons ``scan`` with ``mode`` quick / full and the command ``scan_unit``
            "rows",
            "fault-catalog-plugin",
            "scan-progress",  # ``scan-state`` may carry ``reason`` (a code), ``progress`` ``{done, total}`` and ``heartbeat`` (seconds): the tab shows how far a plugin is and waits for one that keeps reporting
            "minimal-answers",  # ``Prefer: return=minimal`` (or ``?compact=1``) on the deliveries: 204 without a body, the control in the header ``X-Control``
            "etag",  # ``ETag`` / ``If-None-Match`` -> 304 on GET control, plugin-settings, rows, data, signals
            "batch",  # ``POST .../batch``: one call for data, signals, settings, events and track
            "batch-1",  # the format of that call (see docs/api.md)
            "batch-history",  # ``history`` [[t, name, value], ...] in a batch, ``seq`` duplicates answered ``duplicate: true``, ``ignored_old`` (docs/api.md, *Resending after a gap*)
            "history-3d",  # ``history`` entries up to 3 days old are taken (before: 24 hours)
            "series",  # ``POST .../series``: samples over time for the big chart of a ``chart`` page
            "batch-source",  # ``source`` in a batch: each sender of one token has its own ``seq`` count (docs/api.md)
            "channel-sources",  # a page / tile source ``data`` may name ANY single-value channel, a page's ``live`` may be ``{"data": "ignition"}``; own channels are named ``<plugin id>.<name>``
            "diag-session",  # ``POST .../diag-session``: the live connection to the diagnostic plug (state, lines, progress)
            "scan-aside",  # ``GET .../scans`` says which codes a person put aside (``aside``) and how many are open (``n_open``)
            "light-channels",  # ``lights.low_beam`` and the other single lights: channels a plugin may take and offer, like one door
            "rows-raw",  # ``POST rows``: the raw values of the plugin's own rows, kept by the app without a free signal
            "diag-channels",  # the official channels ``car.diag.state`` / ``adapter`` / ``address`` / ``firmware`` / ``protocol`` / ``error``
            "diag-ready",  # ``POST .../diag-ready``: can *Connect* work now (``reachable``, ``ignition``, ``ttl_s``) - the button is grey and says why when not
        ],  # what a plugin can check before it uses it
    }


@app.get("/api/v1/vehicles")
def api_vehicles(request: Request):
    with db.tx() as conn:
        rows = conn.execute("SELECT id, name, plate FROM vehicles WHERE archived = 0 ORDER BY id").fetchall()
        out = [
            {"id": r["id"], "name": r["name"], "plate": r["plate"], "odometer_km": summary.current_odometer(conn, r["id"])}
            for r in rows
            if _allowed(request, r["id"])
        ]
    return out


@app.get("/api/v1/vehicles/{vehicle_id}/modules/{addon_id}/{page_id}")
def api_module_rows(request: Request, vehicle_id: int, addon_id: str, page_id: str):
    """The entries of a page of an installed integration of this car (e.g. the stations of the web radio), in their order, as plain values."""
    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    from . import pagemods

    with db.tx() as conn:
        found = pagemods.module(conn, vehicle_id, addon_id)
        page = pagemods.page_of(found, page_id) if found else None
        if page is None:
            return _err("not_found", "No such page (is the integration installed and running?).", 404)
        hidden = pagemods.secret_keys(page)  # access codes never leave through the interface
        keys = [f["key"] for f in page["fields"] if f["key"] not in hidden]
        return {
            "page": page["id"],
            "rows": [
                {"id": r["id"], **{k: r["data"].get(k, "") for k in keys}}
                for r in pagemods.rows(conn, vehicle_id, addon_id, page_id, page.get("order"))
            ],
        }


_setting_calls: dict[int, list[float]] = {}
SETTING_CALLS_PER_MINUTE = 30


@app.get("/api/v1/vehicles/{vehicle_id}/plugin-settings")
def api_plugin_settings(request: Request, vehicle_id: int):
    """The plugin's own settings for this car, as its service reads them: typed values, passwords never (``***`` when set), and which keys it may change."""
    from . import addons

    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    with db.tx() as conn:
        addon = addons.of_token(conn, vehicle_id, request.state.api_token["id"])
        if addon is None:
            return _err("no_plugin", "This token does not belong to a plugin of this vehicle.", 404)
        writable = addons.writable_keys(addon) | set(
            addons.line_keys(addon["m"], addon["vals"])
        )  # (the display lines of the rows that exist, too)
        body = {"ok": True, "settings": addons.service_settings(addon), "writable": sorted(writable)}
    return _cached(request, body)


@app.get("/api/v1/vehicles/{vehicle_id}/rows")
def api_rows(request: Request, vehicle_id: int):
    """The rows of THIS plugin (its settings of the type ``items``) as values: per row id the raw value it sent, the value after the conversion the administrator
    wrote, the unit and when it arrived. A row with a channel gives what the app stored; a row without one gives the raw value of the row (``POST rows``, or a
    free signal named like the row id - the newer one), after the expression kept under ``row.<id>`` (without an expression: as it came)."""
    from . import addons, rowsio

    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    with db.tx() as conn:
        addon = addons.of_token(conn, vehicle_id, request.state.api_token["id"])
        if addon is None:
            return _err("no_plugin", "This token does not belong to a plugin of this vehicle.", 404)
        body = {"ok": True, "rows": rowsio.read(conn, addon)}
    return _cached(request, body)


@app.post("/api/v1/vehicles/{vehicle_id}/rows")
@_intake(MAX_ROWS_BODY, allowed=True)
def api_rows_write(request: Request, vehicle_id: int, data):
    """The raw values of the rows of THIS plugin (feature ``rows-raw``): kept per row, never a channel and never a free signal. The answer gives every row that
    was sent as ``GET rows`` does (the value after the administrator's expression) and names what was refused."""
    from . import addons, rowsio

    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        addon = addons.of_token(conn, vehicle_id, request.state.api_token["id"])
        if addon is None:
            return _err("no_plugin", "This token does not belong to a plugin of this vehicle.", 404)
        try:
            taken, refused, written, changed = rowsio.store(conn, addon, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        if refused and not connectors._told_recently(vehicle_id, addon["addon_id"], "rows", str(int(time.time() // 600))):
            named = ", ".join(f"{name} ({why})" for name, why in list(refused.items())[:5])
            connectors.app_log(conn, vehicle_id, addon["addon_id"], "warn", "app", f"Not stored by POST rows: {named}.")
        rows = rowsio.read(conn, addon)
        control = connectors.control(conn, vehicle_id, addon["addon_id"])
    if changed:
        events.changed()
    # only what was kept is a value of the plugin (its data points, the map): nothing refused, nothing older
    request.state.api_calls = [("POST", request.url.path.split("/"), {"values": written})]
    body = {"ok": True, "rows": {row_id: rows[row_id] for row_id in taken if row_id in rows}, "rejected": refused, "control": control}
    return body if refused else _answer(request, body, control)  # (what was refused is told, also to who asked for the smallest answer)


@app.get("/api/v1/vehicles/{vehicle_id}/connection")
def api_connection(request: Request, vehicle_id: int, step: str = "", renew: int = 0):
    """The access token of the account this plugin logged in with (a step of its set-up flow with ``type: "oauth"``): renewed first when it ends within a
    minute. ``step`` names the step when the plugin has more than one; ``renew=1`` says the provider refused the token (it is renewed at most every 30 seconds).
    404 ``not_connected``: nobody has logged in yet; 409 ``login_required``: the person has to log in again (the tile says so); 502: the provider is not
    reachable - try again later. The refresh token never leaves the app."""
    from . import addons, oauth

    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    with db.tx() as conn:
        addon = addons.of_token(conn, vehicle_id, request.state.api_token["id"])
        if addon is None:
            return _err("no_plugin", "This token does not belong to a plugin of this vehicle.", 404)
        steps = oauth.steps_of(addon)
        chosen = next((x for x in steps if x["id"] == step), None) if step else (steps[0] if len(steps) == 1 else None)
        if chosen is None:
            return _err(
                "no_step", "This plugin has no set-up step of type oauth" + (" with that id." if steps else "."), 404 if not steps else 422
            )
        connection = oauth.status(conn, addon["id"], chosen["id"])["id"]
    if connection is None:
        return _err("not_connected", "Nobody has logged in yet.", 404)
    try:
        got = oauth.fresh(connection, renew=bool(renew))
    except oauth.LoginRequired:
        return _err("login_required", "The person has to log in again.", 409)
    except oauth.OAuthError:
        return _err("provider_unreachable", "The provider could not be reached; try again later.", 502)
    return JSONResponse({"ok": True, **got}, headers={"Cache-Control": "no-store"})


def _setting_refused(exc) -> JSONResponse:
    status = 403 if exc.code == "not_writable" else 422
    body = {"error": exc.code, "message": str(exc)}
    if exc.fields:
        body["fields"] = exc.fields
    return JSONResponse(body, status_code=status)


def _rate_limited(token_id: int) -> bool:
    """At most ``SETTING_CALLS_PER_MINUTE`` writes of settings a minute per token (a call counts even when it fails)."""
    now = time.monotonic()
    recent = [t for t in _setting_calls.get(token_id, []) if now - t < 60]
    if len(recent) >= SETTING_CALLS_PER_MINUTE:
        _setting_calls[token_id] = recent
        return True
    _setting_calls[token_id] = [*recent, now]
    return False


_HIDDEN = re.compile(r"\(\d+ characters\)")


def _hide_output(manifest: dict, values: object) -> None:
    """What an output box holds is shown on the settings page ONLY: not in a log, the data points or the map. Changes ``values`` in place."""
    for f in manifest.get("settings", []) if isinstance(values, dict) else ():
        if f.get("readonly") and f.get("type") == "textarea" and f["key"] in values and not _HIDDEN.fullmatch(str(values[f["key"]])):
            values[f["key"]] = f"({len(str(values[f['key']] or ''))} characters)"


def _hide_in_body(conn, token_id: int | None, body: object) -> None:
    """The same for a call that was refused, limited or sent twice: its body reaches the traffic log before anything looked at it."""
    part = (body.get("values") or body.get("settings")) if isinstance(body, dict) else None
    if isinstance(part, dict) and token_id:
        row = conn.execute("SELECT manifest FROM vehicle_addons WHERE token_id = ?", (token_id,)).fetchone()
        if row:
            _hide_output(json.loads(row["manifest"]), part)


def _settings_changed(conn, vehicle_id: int, addon: dict, keys: list[str]) -> list[str]:
    """Which of the written settings are worth a log line. A line the service only shows (``value``) moves all the time: it counts only when it appears
    or goes (signed in, signed out) or when a file of the package names it as its installed version. Output boxes and row lines never count."""
    from . import addons

    after = addons.get(conn, vehicle_id, addon["id"])["vals"]
    fields = {f["key"]: f for f in addon["m"].get("settings", [])}
    versions = {i.get("installed") for part in ("files", "bundles") for i in addon["m"].get(part) or []}

    def counts(k: str) -> bool:
        old, new = addon["vals"].get(k), after.get(k)
        if k not in fields or fields[k].get("readonly") or new == old:
            return False
        return fields[k]["type"] != "value" or k in versions or bool(new) != bool(old)

    return [k for k in keys if counts(k)]


def _write_settings(conn, request: Request, vehicle_id: int, data) -> tuple[list[str], bool]:
    """The one way the plugin's own settings are written (``PUT plugin-settings`` and the part ``settings`` of ``batch``): ``(keys, differs)``. Only a write that DIFFERS from
    what is stored touches the database, the log and the open pages. Raises ``connectors.ApiError`` / ``addons.SettingError``."""
    from . import addons

    token_id = request.state.api_token["id"]
    # the settings are read and written back as one text: the write lock comes BEFORE the read, or a person saving in between is silently undone
    conn.execute("BEGIN IMMEDIATE")
    addon = addons.of_token(conn, vehicle_id, token_id)
    if addon is None:
        raise connectors.ApiError("no_plugin", "This token does not belong to a plugin of this vehicle.", 404)
    if not isinstance(data, dict) or not isinstance(data.get("values"), dict):
        raise connectors.ApiError("invalid_body", 'The body must be an object like {"values": {"key": value}}.', 422)
    keys, differs = addons.service_set_diff(conn, addon, data["values"])
    if differs:  # (settings.json of its service follows: a service that reads the file again must see what it wrote)
        from . import pluginsvc

        pluginsvc.write_settings(conn, addons.get(conn, vehicle_id, addon["id"]))
    _hide_output(addon["m"], data["values"])
    secret = {f["key"] for f in addon["m"].get("settings", []) if f.get("type") == "password"}
    shown = {
        k: ("***" if k in secret or k.split(".")[0] in secret else v) for k, v in data["values"].items()
    }  # the values stay, a password never
    changed = _settings_changed(conn, vehicle_id, addon, keys) if differs else []
    if changed:  # (the same value again: nothing changed, nothing is said)
        connectors.app_log(
            conn,
            vehicle_id,
            addon["addon_id"],
            "info",
            "app",
            "settings changed by the plugin: " + ", ".join(f"{k}={str(shown.get(k))[:200]}" for k in changed),
            mirror="",  # (what a plugin sent, positions too: never in the log of the add-on)
        )
    return keys, differs


@app.put("/api/v1/vehicles/{vehicle_id}/plugin-settings")
@_intake(MAX_SETTINGS_BODY, allowed=True)
def api_plugin_settings_put(request: Request, vehicle_id: int, data):
    """The service changes some of ITS OWN settings: ``{"values": {"key": value}}``. Only keys the package marks ``service_writable`` (the administrator
    approved that list) and ``value`` fields; checked like the form; at most 30 calls a minute; a change is noted in the log of the plugin (not of the add-on; display lines only when they appear or go) (with the values; a password
    never). The same
    values again change nothing: no write, no log line, no refresh (the answer still lists the keys; ``unchanged: true`` says so)."""
    from . import addons

    if _rate_limited(request.state.api_token["id"]):
        return _err("rate_limited", "Too many calls; at most 30 a minute.", 429)
    with db.tx() as conn:
        try:
            keys, differs = _write_settings(conn, request, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        except addons.SettingError as exc:
            return _setting_refused(exc)
    if differs:
        events.changed()
    body = {"ok": True, "changed": keys}
    if keys and not differs:
        body["unchanged"] = True
    return _answer(request, body)


def _caller(conn, request: Request, vehicle_id: int) -> int | None:
    """The install of the package that sends (its number): what the field claims of the plugins are measured against. None for a token of no package."""
    from . import claims

    return claims.pk_of(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))


def _ingest_data(conn, request: Request, vehicle_id: int, data) -> dict:
    """The fields of a delivery - the one way (``POST data`` and the part ``data`` of ``batch``): the field claims of the plugins and the person's rules apply."""
    return connectors.ingest(conn, vehicle_id, data, request.state.api_token["name"], caller=_caller(conn, request, vehicle_id))


_SAID = {"on": True, "off": False, "locked": True, "unlocked": False}


def _said(name: str, value, converted):
    """The words of the car for ``ignition`` and ``locked`` as yes / no - a conversion of the person reads the word itself."""
    if name in ("ignition", "locked") and isinstance(value, str) and name not in converted:
        return _SAID.get(value.strip().lower(), value)
    return value


def _attach_channels(
    conn, request: Request, vehicle_id: int, signals: dict, sender: dict | None, stamp: str | None, given: frozenset[str]
) -> set[str]:
    """A free signal named exactly like a channel that is one value (``connectors.CHANNEL_NAMES``) is the channel's value too: the same check as POST data,
    with the time of the package (``stamp``), so that an older value never overwrites a newer one. Left out: a name that is a row of the sender's own
    ``items`` settings, unless that row is connected to exactly this channel (its signal is the raw value of the row, and *Disconnected* takes nothing from
    the Plugin API), and a name the ``data`` part of the same batch brings (``given``). A value the channel does not take stays a free signal, and the log of
    the plugin says why (at most every 10 minutes per name). Returns the names the channel stored."""
    from . import claims, rowsio, transform, trips

    parked = rowsio.parked(sender) if sender else set()
    named = {n: v for n, v in signals.items() if v is not None and n in connectors.CHANNEL_NAMES and n not in parked and n not in given}
    stored: set[str] = set()
    if not named:
        return stored
    token = request.state.api_token
    addon_id = connectors.addon_for_token(conn, token["id"])
    caller = claims.pk_of(conn, vehicle_id, addon_id)
    measured = {"measured_at": stamp} if stamp else {}
    converted = transform.read(conn, caller) if caller else {}
    order = [*connectors.NUMBERS, *connectors.BOOLS, *connectors.TEXTS, "ignition", "locked"]
    for name, value in sorted(
        named.items(), key=lambda item: order.index(item[0])
    ):  # as POST data stores them (the charge level before "charging" ends), not as the plugin happened to list them
        value = _said(name, value, converted)
        try:
            result = connectors.ingest(conn, vehicle_id, {name: value, **measured}, token["name"], caller=caller, close_drives=False)
        except connectors.ApiError as exc:
            if not connectors._told_recently(vehicle_id, addon_id, "attach:" + name, str(int(time.time() // 600))):
                connectors.app_log(
                    conn,
                    vehicle_id,
                    addon_id,
                    "warn",
                    "app",
                    f"'{name}' is a channel: the value {value!r} was kept as a free signal only ({exc.message}).",
                )
            continue
        if result.get(name) in ("stored", connectors.OLDER):  # (an older one reached the channel too: the newer value stays)
            stored.add(name)
    trips.from_track(conn, vehicle_id)  # once for the whole delivery (an ignition value has looked already)
    return stored


def _ingest_signals(conn, request: Request, vehicle_id: int, data, stamp: str | None = None, given: frozenset[str] = frozenset()) -> int:
    """``POST signals`` and the part ``signals`` of a batch; ``stamp`` and ``given``: the time and the ``data`` names of that batch (``_attach_channels``)."""
    from . import addons, rowsio

    token_id = request.state.api_token["id"]
    if isinstance(data, dict) and isinstance(data.get("signals"), dict):
        addon_id = connectors.addon_for_token(conn, token_id)
        named = [
            n for n, v in data["signals"].items() if v is not None
        ]  # (a removal breaks no naming rule: an old name can always be removed)
        _, refused = connectors.split_signal_names(conn, vehicle_id, named, connectors.CHANNEL_NAMES)
        if refused and len(refused) < len(
            data["signals"]
        ):  # one refused name never takes the others down: they are stored, the name is told
            data = {**data, "signals": {n: v for n, v in data["signals"].items() if n not in refused}}
            connectors.app_log(
                conn,
                vehicle_id,
                addon_id,
                "warn",
                "app",
                f"Not stored: {', '.join(refused[:5])} - an official channel; send it to POST /data.",
            )
        connectors.check_signal_names(
            conn, vehicle_id, addon_id, [n for n, v in data["signals"].items() if v is not None], connectors.CHANNEL_NAMES
        )
    signals = data.get("signals") if isinstance(data, dict) else None
    sender = addons.of_token(conn, vehicle_id, token_id)
    stored = connectors.ingest_signals(conn, vehicle_id, data, stamp)  # (with the time of the package: a newer value stays)
    if sender:  # (a value sent as a signal again counts again before what POST rows sent for that name)
        again = [n for n, v in data["signals"].items() if v is not None]
        rowsio.taken_back(conn, sender, again, stamp or connectors._now())
    attached: set[str] = set()
    if isinstance(signals, dict) and signals:  # (only a delivery that was accepted: a refused one raised above and writes no channel)
        attached = _attach_channels(conn, request, vehicle_id, signals, sender, stamp, given)
    if attached:
        request.state.channel_written = True  # (the sensors of Home Assistant show channels: see ``api_signals``)
    if sender and attached:  # (on the connection map under the channel's name too: so it can be taken back like a value of POST data)
        route = ["", "api", "v1", "vehicles", str(vehicle_id), "data"]
        linkmap.record(conn, vehicle_id, sender["addon_id"], "POST", route, {n: signals[n] for n in attached})
    if sender:
        channels = attached | (given & connectors.CHANNEL_NAMES)  # a value that reached its channel needs no row
        rowsio.note_unassigned(conn, sender, [n for n, v in data["signals"].items() if v is not None and n not in channels])
        if gone := [n for n, v in data["signals"].items() if v is None]:
            left = connectors.read_signals(conn, vehicle_id)  # (a value newer than its removal stays, and so do its traces)
            connectors.drop_traces(conn, vehicle_id, sender["addon_id"], [n for n in gone if n not in left])
    return stored


@app.post("/api/v1/vehicles/{vehicle_id}/data")
@_intake(MAX_DATA_BODY, allowed=True)
def api_data(request: Request, vehicle_id: int, data):
    with db.tx() as conn:
        if conn.execute("SELECT 1 FROM vehicles WHERE id = ? AND archived = 0", (vehicle_id,)).fetchone() is None:
            return _err("not_found", "Vehicle not found.", 404)
        try:
            result = _ingest_data(conn, request, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    events.changed()
    body = {"ok": True, "result": result, "control": control}  # the answer tells the plugin what the dashboard asks of it
    old = deprecations.used_fields(data)
    if old:  # fields announced as deprecated: named in the answer and in the headers, they still work
        body["deprecated"] = old
        return _answer(request, body, control, deprecations.headers(list(deprecations.FIELDS[o["field"]] for o in old)))
    return _answer(request, body, control)


@app.get("/api/v1/vehicles/{vehicle_id}/control")
def api_control(request: Request, vehicle_id: int):
    """What the dashboard asks this vehicle to do (first switch: ``debug``). Read-only for the plugin."""
    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    with db.tx() as conn:
        if conn.execute("SELECT 1 FROM vehicles WHERE id = ? AND archived = 0", (vehicle_id,)).fetchone() is None:
            return _err("not_found", "Vehicle not found.", 404)
        body = {
            "ok": True,
            "control": connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"])),
        }
    return _cached(request, body)


@app.post("/api/v1/vehicles/{vehicle_id}/logs")
@_intake(MAX_LOG_BODY, allowed=True)
def api_logs(request: Request, vehicle_id: int, data):
    """Debug lines from the vehicle. Only accepted while debug is switched on for it (409 ``debug_off`` otherwise)."""
    with db.tx() as conn:
        if conn.execute("SELECT 1 FROM vehicles WHERE id = ? AND archived = 0", (vehicle_id,)).fetchone() is None:
            return _err("not_found", "Vehicle not found.", 404)
        try:
            stored = connectors.ingest_logs(conn, vehicle_id, data, request.state.api_token["name"], request.state.api_token["id"])
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
    return _answer(request, {"ok": True, "stored": stored})


@app.get("/api/v1/vehicles/{vehicle_id}/data")
def api_data_read(request: Request, vehicle_id: int):
    """What Car Assistant currently knows (for testing a connector); same shape as the POST body plus ``updated``."""
    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    with db.tx() as conn:
        if conn.execute("SELECT 1 FROM vehicles WHERE id = ? AND archived = 0", (vehicle_id,)).fetchone() is None:
            return _err("not_found", "Vehicle not found.", 404)
        body = {"ok": True, **connectors.snapshot(conn, vehicle_id)}
    return _cached(request, body)


def _vehicle_gate(request: Request, vehicle_id: int, conn):
    """An error response when this token may not use the vehicle or it does not exist, else None."""
    if not _allowed(request, vehicle_id):
        return _err("forbidden", "This token is not allowed for this vehicle.", 403)
    if conn.execute("SELECT 1 FROM vehicles WHERE id = ? AND archived = 0", (vehicle_id,)).fetchone() is None:
        return _err("not_found", "Vehicle not found.", 404)
    return None


@app.post("/api/v1/vehicles/{vehicle_id}/track")
@_intake(MAX_BIG_BODY)
def api_track(request: Request, vehicle_id: int, data):
    """Positions of a drive (batches of up to 500 points, gzip allowed)."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            who = connectors.deliverer(
                conn, request.state.api_token["id"], request.headers.get("x-plugin-version")
            )  # the plugin and its version: the trips say it
            stored = connectors.ingest_track(
                conn, vehicle_id, data, who, caller=_caller(conn, request, vehicle_id)
            )  # (only the batch dedupes a resend: the single call stores what it is given)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    events.changed()
    return _answer(request, {"ok": True, "stored": stored, "control": control}, control)


@app.get("/api/v1/vehicles/{vehicle_id}/track")
def api_track_read(request: Request, vehicle_id: int, since: str | None = None, limit: int = 200):
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            return {"ok": True, "points": connectors.read_track(conn, vehicle_id, since, limit)}
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)


@app.post("/api/v1/vehicles/{vehicle_id}/events")
@_intake(MAX_BIG_BODY)
def api_events(request: Request, vehicle_id: int, data):
    """Events with a time and maybe a place (traffic signs read, town borders crossed, ...); the newest 2000 per car are kept."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            stored = connectors.ingest_events(conn, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    return _answer(request, {"ok": True, "stored": stored, "control": control}, control)


@app.get("/api/v1/vehicles/{vehicle_id}/events")
def api_events_read(request: Request, vehicle_id: int, since: str | None = None, type: str | None = None, limit: int = 200):
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            return {"ok": True, "events": connectors.read_events(conn, vehicle_id, since, type, limit)}
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)


@app.post("/api/v1/vehicles/{vehicle_id}/scan")
@_intake(MAX_BIG_BODY)
def api_scan(request: Request, vehicle_id: int, data):
    """The report of a diagnostic scan (the control units that answered, their fault codes, a few live values): kept, shown on the Security page and
    compared with the scan before. The same scan sent again (the same ``ts``) is answered ``duplicate`` and kept once."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            who = connectors.deliverer(conn, request.state.api_token["id"], request.headers.get("x-plugin-version"))
            result = scans.ingest(conn, vehicle_id, data, who)
            km = data.get("odometer_km") if isinstance(data, dict) else None
            if result.get("result") == "stored" and km is not None:  # ``odometer_km`` works as in ``…/data`` (only if higher, claims apply)
                reading = {"odometer_km": km, **({"measured_at": data["ts"]} if data.get("ts") else {})}
                connectors.ingest(conn, vehicle_id, reading, who, caller=_caller(conn, request, vehicle_id), close_drives=False)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    events.changed()
    if result.get("result") == "stored":
        notify.event_now()  # a new fault code is told at once (the person who wants the car's messages), not at the next hourly check
    return {"ok": True, **result, "control": control}


@app.post("/api/v1/vehicles/{vehicle_id}/fault-catalog")
@_intake(MAX_CATALOG_BODY)
def api_fault_catalog(request: Request, vehicle_id: int, data):
    """The fault texts of THIS car (feature ``fault-catalog-plugin``): control unit + number -> code and text in English / German, once per version of the
    plugin's list. It replaces the list of the car (an empty ``entries`` removes it); a fault of a scan that names its ``num`` is explained by it first."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            result = faultcatalog.put(conn, vehicle_id, data, request.state.api_token["id"])
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
    return {"ok": True, **result}


@app.get("/api/v1/vehicles/{vehicle_id}/fault-catalog")
def api_fault_catalog_read(request: Request, vehicle_id: int):
    """Which version of the list the app holds for the car, so that a plugin sends it only when it has a newer one."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        return {"ok": True, **faultcatalog.state(conn, vehicle_id)}


@app.post("/api/v1/vehicles/{vehicle_id}/scan-state")
@_intake(MAX_BODY)
def api_scan_state(request: Request, vehicle_id: int, data):
    """How far the diagnosis is that the person began (feature ``scan-state``): the state of the request, the seconds until the car is expected to be in touch, what the plugin does now, the
    control units it has found so far. News of the moment - only the newest is kept, and it counts only for the diagnosis begun BEFORE it arrived (``scans.progress``). Every key is optional."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            scans.put_state(conn, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        addon_id = connectors.addon_for_token(conn, request.state.api_token["id"])
    if isinstance(data, dict) and data.get("state") in scans.ENDED:  # nothing will come: the live connection is free again
        diagsession.release(vehicle_id, addon_id)
    return _answer(
        request, {"ok": True}
    )  # (no wake-up of the worker: there is nothing to tell anybody - the page asks by itself, every few seconds)


@app.post("/api/v1/vehicles/{vehicle_id}/diag-session")
@_intake(MAX_BODY)
def api_diag_session(request: Request, vehicle_id: int, data):
    """The live connection the person opened (feature ``diag-session``): the plugin reports its state, the lines that go back and forth and how far a job is. Kept in
    memory only, apart from the four values that are also the channels ``car.diag.*``. ``open: false`` in the answer: the session has ended, the plugin lets go of the plug."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        addon_id = connectors.addon_for_token(conn, request.state.api_token["id"])
    before = diagsession.get(vehicle_id)
    try:
        result = diagsession.post(vehicle_id, addon_id, data)
    except connectors.ApiError as exc:
        return _err(exc.code, exc.message, exc.status)
    after = diagsession.get(vehicle_id)
    diagsession.store(vehicle_id)  # state, last error, plug and protocol are channels too (``car.diag.*``)
    if (
        result["open"] and (after or {}).get("busy") == "scan" and (before or {}).get("busy") != "scan"
    ):  # it began to read without a press of *Scan*
        with db.tx() as conn:
            scans.begun(conn, vehicle_id)
    return {"ok": True, **result}


@app.post("/api/v1/vehicles/{vehicle_id}/diag-ready")
@_intake(MAX_BODY)
def api_diag_ready(request: Request, vehicle_id: int, data):
    """Whether the live connection can be made now (feature ``diag-ready``): ``reachable`` (the plug), ``ignition`` (``on`` / ``off`` / ``unknown``), ``ts``, ``ttl_s`` - all
    optional. Kept in memory only, for the plugin of the token; *Connect* is greyed out and says why only while a word that still holds says ``off`` or ``false``."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        addon_id = connectors.addon_for_token(conn, request.state.api_token["id"])
    try:
        diagsession.report_ready(vehicle_id, addon_id, data)
    except connectors.ApiError as exc:
        return _err(exc.code, exc.message, exc.status)
    return _answer(request, {"ok": True})


@app.get("/api/v1/vehicles/{vehicle_id}/scans")
def api_scans_read(request: Request, vehicle_id: int, since: str | None = None, limit: int = 20):
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            return {"ok": True, "scans": scans.with_aside(conn, vehicle_id, scans.read(conn, vehicle_id, limit, since))}
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)


@app.post("/api/v1/vehicles/{vehicle_id}/trip-summary")
@_intake(MAX_BODY)
def api_trip_summary(request: Request, vehicle_id: int, data):
    """The values of the car's own trip computer for the drive that just ended (consumption, average speed, duration)."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            result = connectors.ingest_trip_summary(conn, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    events.changed()
    return _answer(request, {"ok": True, "result": result, "control": control}, control)


@app.post("/api/v1/vehicles/{vehicle_id}/refuel")
@_intake(MAX_BODY)
def api_refuel(request: Request, vehicle_id: int, data):
    """A refuel the car noticed. Added to the fuel log, marked with the plugin; duplicates for the same day and mileage are ignored."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            result = connectors.ingest_refuel(conn, vehicle_id, data, request.state.api_token["name"])
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    events.changed()
    return _answer(request, {"ok": True, "result": result, "control": control}, control)


@app.post("/api/v1/vehicles/{vehicle_id}/signals")
@_intake(MAX_BIG_BODY)
def api_signals(request: Request, vehicle_id: int, data):
    """Free, car-specific values the app only keeps (and shows on the Debug page); one named like a channel is that channel's value too."""
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            stored = _ingest_signals(conn, request, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    if getattr(request.state, "channel_written", False):  # a channel changed: Home Assistant hears of it now
        events.changed()
    return _answer(request, {"ok": True, "stored": stored, "control": control}, control)


@app.post("/api/v1/vehicles/{vehicle_id}/series")
@_intake(MAX_BIG_BODY)
def api_series(request: Request, vehicle_id: int, data):
    """Values over time for the big chart of a ``chart`` page: ``{"samples": [{"series": "engine.temp", "t": 1767000000, "v": 88.5, "drive": 12}]}``
    (``t`` Unix seconds, ``drive`` optional: a cut mark where it changes). Up to 5000 per call, 50000 per series kept, 60 series per car."""
    from . import seriesdata

    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        try:
            names = (
                sorted({s["series"] for s in data.get("samples", []) if isinstance(s, dict) and isinstance(s.get("series"), str)})
                if isinstance(data, dict) and isinstance(data.get("samples"), list)
                else []
            )
            addon_id = connectors.addon_for_token(conn, request.state.api_token["id"])
            _, refused = connectors.split_signal_names(conn, vehicle_id, names)
            if refused and len(refused) < len(names):  # (the same rule as the signals: only the refused series is left out)
                data = {**data, "samples": [x for x in data["samples"] if not (isinstance(x, dict) and x.get("series") in refused)]}
                names = [n for n in names if n not in refused]
            connectors.check_signal_names(conn, vehicle_id, addon_id, names)
            stored = seriesdata.ingest(conn, vehicle_id, data)
        except connectors.ApiError as exc:
            return _err(exc.code, exc.message, exc.status)
        except seriesdata.SeriesError as exc:
            return _err("invalid_value", str(exc), 422)
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, request.state.api_token["id"]))
    return _answer(request, {"ok": True, "stored": stored, "control": control}, control)


@app.get("/api/v1/vehicles/{vehicle_id}/signals")
def api_signals_read(request: Request, vehicle_id: int):
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        body = {"ok": True, "signals": connectors.read_signals(conn, vehicle_id)}
    return _cached(request, body)  # (polled often: an unchanged answer costs a 304 without a body)


def _batch_track(points) -> dict:
    """``[[t, lat, lon, speed], ...]`` (``t`` and ``speed`` may be null or left out) -> the body of ``POST track``; a point may also be an object as there."""
    if not isinstance(points, list):
        raise connectors.ApiError("invalid_value", "'track' must be a list of [t, lat, lon, speed] points.", 422)
    out = []
    for point in points:
        if isinstance(point, dict):
            out.append(point)
        elif isinstance(point, list) and 3 <= len(point) <= 4:
            out.append({"ts": point[0], "lat": point[1], "lon": point[2], "speed_kmh": point[3] if len(point) == 4 else None})
        else:
            raise connectors.ApiError("invalid_value", "A track point is [t, lat, lon] or [t, lat, lon, speed].", 422)
    return {"points": _in_time_order(out)}


def _in_time_order(items: list) -> list:
    """Objects with an optional ``ts`` in the order of their times (the ones without a time - taken as now - stay last, each group in the order it came)."""
    far = datetime.max.replace(tzinfo=UTC)
    return sorted(items, key=lambda i: (connectors._parse_moment(i.get("ts")) or far) if isinstance(i, dict) else far)


def _seq_key(vehicle_id: int, token_id: int, source: str = "") -> str:
    """The count is kept per car and token - and per ``source`` when a batch names one (two senders of one plugin, e.g. the car and the service, each have their own)."""
    return f"batchseq.{vehicle_id}.{token_id}" + (f".{source}" if source else "")


def _last_seq(conn, vehicle_id: int, token_id: int, source: str = "") -> int | None:
    raw = db.get_setting(conn, _seq_key(vehicle_id, token_id, source), "")
    return int(raw) if raw.lstrip("-").isdigit() else None


def _batch_history(conn, request: Request, vehicle_id: int, value) -> tuple[list, dict]:
    """The part ``history``: ``[[t, name, value], ...]`` - values the plugin measured earlier (resent after a gap). Every entry is stored with its measured
    time; entries are put in time order; older than 3 days are ignored (``ignored_old``), a time more than five minutes ahead counts as now
    (``clamped``). A name of ``POST data`` is a field (field claims and the person's rules apply as ever), any other a signal. An entry that is refused
    (``rejected``) blocks no other - except a VIN that does not fit, which keeps out everything of its moment. ``entries`` are the ones that were handed on
    (a value that is older than the one stored is not an error, it just does not win). Returns ``(calls for the connection map, counts)``."""
    from . import addons, claims, rowsio, transform, trips

    if not isinstance(value, list) or len(value) > connectors.MAX_HISTORY:
        raise connectors.ApiError(
            "invalid_value", f"'history' must be a list of up to {connectors.MAX_HISTORY} entries [t, name, value].", 422
        )
    now = datetime.now(UTC)
    counts = {"entries": 0, "ignored_old": 0, "clamped": 0, "rejected": 0}
    entries = []
    for item in value:
        if not isinstance(item, list | tuple) or len(item) != 3 or not isinstance(item[1], str):
            raise connectors.ApiError("invalid_value", "A history entry is [t, name, value].", 422)
        at, verdict = connectors.history_time(item[0], now)
        if verdict == "bad":
            raise connectors.ApiError(
                "invalid_value", "'t' of a history entry must be an ISO time like 2026-12-01T08:00:00Z (or seconds since 1970).", 422
            )
        if verdict == "old":
            counts["ignored_old"] += 1
            continue
        counts["clamped"] += verdict == "clamped"
        entries.append((at, item[1], item[2]))
    entries.sort(key=lambda e: e[0])  # (stable: the order of the plugin stays among equal times)
    token = request.state.api_token
    caller = claims.pk_of(conn, vehicle_id, connectors.addon_for_token(conn, token["id"]))
    calls, signal_names = [], []
    sender = addons.of_token(conn, vehicle_id, token["id"])
    parked = rowsio.parked(sender) if sender else set()  # (their raw value stays in the row, as with POST signals)
    fields = connectors.KNOWN - {"measured_at"} - parked
    converted = transform.read(conn, caller) if caller else {}
    index = 0
    while index < len(entries):
        at, name, val = entries[index]
        if name in fields:  # the fields of the car: all of this moment together, through the same door as ``POST data``
            package = {name: _said(name, val, converted)}
            index += 1
            while index < len(entries) and entries[index][0] == at and entries[index][1] in fields and entries[index][1] not in package:
                package[entries[index][1]] = _said(entries[index][1], entries[index][2], converted)
                index += 1
            package["measured_at"] = at
            try:
                _result, refused = connectors.ingest_each(conn, vehicle_id, package, token["name"], caller=caller, close_drives=False)
            except connectors.ApiError:  # (the VIN does not fit: nothing of this moment is stored)
                counts["rejected"] += len(package) - 1
                continue
            counts["rejected"] += len(refused)
            taken = {key: value for key, value in package.items() if key not in refused}
            if len(taken) > 1:  # (more than the time)
                counts["entries"] += len(taken) - 1
                calls.append(("POST", "data", taken))
            continue
        index += 1
        try:
            connectors.check_signal_names(conn, vehicle_id, connectors.addon_for_token(conn, token["id"]), [name], connectors.CHANNEL_NAMES)
            connectors.ingest_signal_history(conn, vehicle_id, [(at, name, val)])
        except connectors.ApiError:
            counts["rejected"] += 1
            continue
        counts["entries"] += 1
        signal_names.append(name)
    if (
        calls
    ):  # (the drives are looked at once, not at every resent moment: with a long open drive the delivery held up all others for seconds)
        trips.from_track(conn, vehicle_id)
    if signal_names:
        calls.append(("POST", "signals", {"signals": dict.fromkeys(signal_names, 0)}))
        if sender := addons.of_token(conn, vehicle_id, token["id"]):
            rowsio.note_unassigned(conn, sender, signal_names)
    return calls, counts


def _batch_part(conn, request: Request, vehicle_id: int, name: str, value, stamp: str | None, given: frozenset[str]):
    """Apply ONE part of a batch through the same function the single endpoint uses. Returns ``(method, endpoint, body, changed)`` for the connection map.
    ``given``: the names the ``data`` part of the batch brings (a signal of the same name does not replace them)."""
    token = request.state.api_token
    if name == "data":
        if not isinstance(value, dict):
            raise connectors.ApiError("invalid_body", "'data' must be an object of fields.", 422)
        if stamp and "measured_at" not in value:
            value = {**value, "measured_at": stamp}  # the time of the whole package is the time of its values
        _ingest_data(conn, request, vehicle_id, value)
        return "POST", "data", value, True
    if name == "signals":
        body = {"signals": value}
        _ingest_signals(conn, request, vehicle_id, body, stamp, given)
        return "POST", "signals", body, True
    if name == "events":
        body = {"events": _in_time_order(value) if isinstance(value, list) else value}
        connectors.ingest_events(conn, vehicle_id, body, dedupe=True)  # (a resend does not double what is there with the same time)
        return "POST", "events", body, True
    if name == "track":
        body = _batch_track(value)
        who = connectors.deliverer(conn, token["id"], request.headers.get("x-plugin-version"))
        connectors.ingest_track(conn, vehicle_id, body, who, dedupe=True, caller=_caller(conn, request, vehicle_id))
        return "POST", "track", body, True
    body = {"values": value}
    _keys, differs = _write_settings(conn, request, vehicle_id, body)
    return "PUT", "plugin-settings", body, differs


@app.post("/api/v1/vehicles/{vehicle_id}/batch")
@_intake(MAX_BATCH_BODY, allowed=True)
def api_batch(request: Request, vehicle_id: int, data):
    """One delivery for everything a plugin has to say at once (feature ``batch``, format ``batch-1``): ``{"seq": 7, "t": "<iso>", "data": {fields}, "signals": {name: value},
    "settings": {key: value}, "events": [...], "track": [[t, lat, lon, speed], ...]}``. Every part is optional and goes through the same function as its single endpoint; each part is
    applied (and committed) on its own, so one bad part blocks nothing. The answer is ``{"ok": true, "seq": 7, "parts": {"data": 200, "settings": 422}}`` (+ ``errors`` for the failed ones)."""
    from . import addons

    if not isinstance(data, dict):
        return _err("invalid_body", "The body must be a JSON object.", 422)
    seq = data.get("seq")
    if seq is not None and (isinstance(seq, bool) or not isinstance(seq, int)):
        return _err("invalid_value", "'seq' must be a whole number (the plugin's own count; it is only given back).", 422)
    source = data.get("source", "")
    if source != "" and not (isinstance(source, str) and re.fullmatch(r"[a-z0-9_-]{1,16}", source)):
        return _err(
            "invalid_value", "'source' must be 1 to 16 characters of a-z, 0-9, _ or - (it names the sender whose 'seq' counts).", 422
        )
    token_id = request.state.api_token["id"]
    with db.tx() as conn:
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        last = _last_seq(conn, vehicle_id, token_id, source) if seq is not None else None
        control = (
            connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, token_id)) if last is not None and seq <= last else None
        )
    if (
        control is not None
    ):  # (feature ``batch-history``) a delivery that was already taken: nothing is stored, the answer says so - always with a body
        return JSONResponse({"ok": True, "seq": seq, "duplicate": True, "parts": {}}, headers={"X-Control": _control_header(control)})
    parts: dict[str, int] = {}
    errors: dict[str, dict] = {}
    history: dict | None = None
    stamp = None
    if data.get("t") not in (None, ""):
        stamp = connectors.moment(data["t"])
        if stamp is None:
            parts["t"], errors["t"] = 422, {"error": "invalid_value", "message": "'t' must be an ISO time like 2026-11-15T08:30:00Z."}
    for name in data:
        if name not in (*BATCH_PARTS, "history", "seq", "t", "source"):
            parts[name], errors[name] = (
                422,
                {"error": "unknown_part", "message": f"Unknown part. Allowed: {', '.join((*BATCH_PARTS, 'history'))}."},
            )
    calls, changed = [], False
    if data.get("history") in ({}, [], None):
        if "history" in data:
            parts["history"] = 204
    else:
        try:
            with db.tx() as conn:
                again, history = _batch_history(conn, request, vehicle_id, data["history"])
            parts["history"] = 200
            calls.extend((method, ["", "api", "v1", "vehicles", str(vehicle_id), endpoint], body) for method, endpoint, body in again)
            changed = bool(again)
        except connectors.ApiError as exc:
            parts["history"], errors["history"] = exc.status, {"error": exc.code, "message": exc.message}
    part = data.get("data")
    given = frozenset(n for n, v in part.items() if v is not None) if isinstance(part, dict) else frozenset()
    for name in BATCH_PARTS:
        if name not in data:
            continue
        if data[name] in ({}, [], None):
            parts[name] = 204  # nothing to do
            continue
        try:
            if name == "settings" and _rate_limited(request.state.api_token["id"]):
                raise connectors.ApiError("rate_limited", "Too many calls; at most 30 a minute.", 429)
            with db.tx() as conn:
                try:
                    method, endpoint, body, differs = _batch_part(conn, request, vehicle_id, name, data[name], stamp, given)
                except connectors.ApiError as exc:  # (like the single endpoints: what was noted about the refusal is kept)
                    parts[name], errors[name] = exc.status, {"error": exc.code, "message": exc.message}
                    continue
                except addons.SettingError as exc:
                    refused = _setting_refused(exc)
                    parts[name], errors[name] = refused.status_code, json.loads(refused.body)
                    continue
        except connectors.ApiError as exc:
            parts[name], errors[name] = exc.status, {"error": exc.code, "message": exc.message}
            continue
        parts[name] = 200
        calls.append((method, ["", "api", "v1", "vehicles", str(vehicle_id), endpoint], body))
        changed = changed or differs
    request.state.api_calls = calls  # (the connection map notes each part like its single call)
    if changed:
        events.changed()
    with db.tx() as conn:
        if seq is not None:  # taken (even when a part failed: the plugin must not send the same package again, it sends what failed anew)
            db.set_setting(conn, _seq_key(vehicle_id, token_id, source), str(seq))
        control = connectors.control(conn, vehicle_id, connectors.addon_for_token(conn, token_id))
    headers = {"X-Control": _control_header(control)}
    if history:
        headers["X-Ignored-Old"] = str(history["ignored_old"])
    if _minimal(request) and not errors and not (history and history["rejected"]):  # (a refused entry is told: the plugin must know)
        return Response(
            status_code=204, headers={"Preference-Applied": "return=minimal", "X-Seq": str(seq if seq is not None else ""), **headers}
        )
    body = {"ok": True, "seq": seq, "parts": parts}
    if history:
        body["ignored_old"] = history["ignored_old"]
        body["history"] = history
    if errors:
        body["errors"] = errors
    return JSONResponse(body, headers=headers)


@app.post("/api/v1/vehicles/{vehicle_id}/modules/{addon_id}/{page_id}")
async def api_module_write(request: Request, vehicle_id: int, addon_id: str, page_id: str):
    """Add, change or delete entries of a page of an installed, running integration (for example the control units of *Coding*).
    Body: ``{"rows": [{"id": 5, "values": {...}} | {"values": {...}}], "delete": [ids]}``. An entry with an ``id`` is changed (fields marked
    *once* keep their first value), one without is added."""
    data, failed = await _json(request, MAX_BIG_BODY)
    if failed:
        return failed
    write = functools.partial(_module_write, addon_id=addon_id, page_id=page_id)
    return await run_in_threadpool(_locked, write, request, vehicle_id, data)  # (off the event loop, like every other delivery)


def _module_write(request: Request, vehicle_id: int, data, addon_id: str, page_id: str):
    from . import pagemods

    with db.tx() as conn:
        # an entry is read, merged and written back: the write lock comes BEFORE the read, or a person saving in between is silently undone
        conn.execute("BEGIN IMMEDIATE")
        if (gate := _vehicle_gate(request, vehicle_id, conn)) is not None:
            return gate
        found = pagemods.module(conn, vehicle_id, addon_id)
        page = pagemods.page_of(found, page_id) if found else None
        if page is None:
            return _err("not_found", "No such page (is the integration installed and running?).", 404)
        try:
            result = pagemods.api_write(conn, vehicle_id, addon_id, page, data)
        except pagemods.PageError as exc:
            conn.rollback()  # (all or nothing: the rows before the wrong one are not kept)
            return _err("invalid_value", f"{exc.args[0]}: {exc.args[1]}" if len(exc.args) > 1 else str(exc.args[0]), 422)
    events.changed()
    return {"ok": True, **result}


# ------------------------------------------------------------------ token management (Integrations page)


def _may_manage(request: Request) -> bool:
    return rights.is_admin(request)


@app.post("/integrations/api/tokens")
async def api_token_create(request: Request):
    if not _may_manage(request):
        return go(request, "/integrations", "acct.need_admin")
    form = await form_dict(request)
    vid = form.get("vehicle_id") or ""
    if not vid.isdigit():
        return go(request, "/integrations", "err.choice")
    try:
        with db.tx() as conn:
            token = connectors.create_token(conn, form.get("name", ""), int(vid))
    except connectors.ApiError:
        return go(request, "/integrations", "err.name_required")
    return render(
        request,
        "api_token.html",
        token=token,
        conn_name=form.get("name", "").strip()[:40],
        nav="integrations",
        base_url=config.external_url() or "",
    )


@app.post("/integrations/api/tokens/{token_id}/delete")
async def api_token_delete(request: Request, token_id: int):
    if not _may_manage(request):
        return go(request, "/integrations", "acct.need_admin")
    with db.tx() as conn:
        connectors.delete_token(conn, token_id)
    return go(request, "/integrations", "token_deleted")


_ = auth_web  # keep the import: the account routes must be registered before these
