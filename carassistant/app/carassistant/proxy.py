"""Hands requests for the routes of a plugin service to that service (``pluginsvc.py``), before the app sees them.

A route is public when the plugin declared it so: the car calls it with no login and no token (the original services of a car send none), so only
the prefixes a service registered are reachable, never a page of the app. Requests are passed on unchanged - method, query, headers, body (also
a body without a length, also ``multipart/*``), status and content type - except for what must not cross: cookies, authorization, hop-by-hop
headers. Size and time are limited.
"""

from __future__ import annotations

import asyncio
import http.client
import logging
import threading
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qsl, quote

from . import accounts, config, connectors, db, framehead, pluginsvc, rights, themes, traffic
from .auth_web import COOKIE

log = logging.getLogger(__name__)
MAX_BODY = 8_000_000
MAX_ANSWER = 16_000_000
TIMEOUT = 30
LOCAL_CLIENTS = {"172.30.32.2"}  # the Supervisor gateway (ingress): where non-public routes may come from
DEV_CLIENTS = {"127.0.0.1", "::1"}  # ... and this machine, in dev mode only (a service on this machine is a stranger to the pages)


def _local(client: str) -> bool:
    return client in LOCAL_CLIENTS or (client in DEV_CLIENTS and config.dev_mode())


OWN_HEADERS = frozenset({"x-ca-vehicle", "x-ca-user"})  # set by this proxy only (identity, below) - never taken from a caller
DROP_REQUEST = {  # what a caller sends that never reaches a service
    "host",
    "cookie",
    "authorization",
    "connection",
    "keep-alive",
    "proxy-authorization",
    "te",
    "trailer",
    "upgrade",
    "transfer-encoding",
    *OWN_HEADERS,
}
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
DROP_ANSWER = {
    "connection",
    "keep-alive",
    "transfer-encoding",
    "set-cookie",
    "content-length",
    "upgrade",
    "proxy-authenticate",
    "te",
    "trailer",
}


def _from_caller(headers: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """The caller's headers that go on to a service: nothing of ``DROP_REQUEST``, and no ``Content-Length`` (it is written anew). ``_`` counts as ``-``:
    a WSGI service reads ``X_CA_User`` and ``X-CA-User`` as one."""
    return [(k, v) for k, v in headers if (name := k.lower().replace("_", "-")) != "content-length" and name not in DROP_REQUEST]


def _forward(port: int, method: str, target: str, headers: list[tuple[str, str]], body: bytes) -> tuple[int, list[tuple[str, str]], bytes]:
    """``headers`` is what the service gets: the caller's (through ``_from_caller``) and what the proxy says itself."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT)
    try:
        conn.putrequest(method, target, skip_host=True, skip_accept_encoding=True)
        conn.putheader("Host", f"127.0.0.1:{port}")
        for name, value in headers:
            conn.putheader(name, value)
        conn.putheader("Content-Length", str(len(body)))
        conn.endheaders(body)
        response = conn.getresponse()
        data = response.read(MAX_ANSWER + 1)
        if len(data) > MAX_ANSWER:
            return 502, [("content-type", "text/plain")], b"answer too large"
        return response.status, [(k, v) for k, v in response.getheaders() if k.lower() not in DROP_ANSWER], data
    finally:
        conn.close()


def _session_token(headers: list[tuple[bytes, bytes]]) -> str:
    """The session cookie of the app, or ``""``."""
    raw = next((v.decode("latin-1") for k, v in headers if k == b"cookie"), "")
    if not raw:
        return ""
    jar = SimpleCookie()
    try:
        jar.load(raw)
    except Exception:
        return ""
    morsel = jar.get(COOKIE)
    return morsel.value if morsel else ""


def _session_user(headers: list[tuple[bytes, bytes]]):
    """The person signed in to the app, or None."""
    if not (token := _session_token(headers)):
        return None
    with db.tx() as conn:
        return accounts.session_user(conn, token)


def _sign_in(method: str, headers: list[tuple[bytes, bytes]]) -> str:
    """Who asks for a non-public route from outside: ``"yes"`` (a person signed in to the app), ``"locked"`` (signed in, but the device asks for its
    passcode: the routes of a service are as closed as the pages) or ``""``. Opening a page of a service or changing something there is using the app:
    the idle time starts again. What such a page asks for by itself is not - a page that polls would keep the device open for good."""
    if not (token := _session_token(headers)):
        return ""
    with db.tx() as conn:
        user = accounts.session_user(conn, token)
        if user is None:
            return ""
        if accounts.is_locked(user):
            return "locked"
        if user["must_change"]:  # a password somebody else chose: an own one first, like on the pages of the app
            return "password"
        if user["has_pin"] and (_page_load(method, headers) or (method in UNSAFE and frame_ok(method, headers))):
            accounts.mark_active(conn, token, user)
    return "yes"


def _page_load(method: str, headers: list[tuple[bytes, bytes]]) -> bool:
    """The browser opens a page (not a script that calls)."""
    asked = dict(headers)
    return method in ("GET", "HEAD") and b"text/html" in asked.get(b"accept", b"") and b"x-requested-with" not in asked


def token_ok(route: dict, headers: list[tuple[bytes, bytes]]) -> bool:
    """A public route with ``token_header``: the request carries the token of the plugin in that header (compared by fingerprint, in constant
    time; a plugin that has no token yet is never matched)."""
    name = route["token_header"].encode("latin-1")
    value = next((v.decode("latin-1").strip() for k, v in headers if k.lower() == name), "")
    with db.tx() as conn:
        row = conn.execute("SELECT token_id FROM vehicle_addons WHERE id = ?", (route["pk"],)).fetchone()
        return bool(row) and connectors.token_matches(conn, row["token_id"], value)


NOTE_EVERY = 60.0  # seconds between two lines in the plugin's log about refused requests
_refused: dict[int, list] = {}  # plugin -> [time of the last note, requests refused since then]
_refused_lock = threading.Lock()


def refused(route: dict, method: str, path: str, query: str = "", now: float | None = None) -> None:
    """A request on a route with ``token_header`` came without the token (or with a wrong one) and was answered 401 by the app: noted for the
    traffic view (while debug is on) and, at most once a minute for each plugin, as a warning in the plugin's log - the requests in between are
    counted and named in the next line, so a flood never fills the log. Nothing about the sender (no address, no value) is kept."""
    now = time.monotonic() if now is None else now
    pluginsvc.note_car_request(route["pk"], method, path, 401, 0, now, "the token header is missing or wrong", query)
    with _refused_lock:
        last, held = _refused.get(route["pk"], (None, 0))
        if last is not None and now - last < NOTE_EVERY:
            _refused[route["pk"]] = [last, held + 1]
            return
        _refused[route["pk"]] = [now, 0]
    with db.tx() as conn:
        row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (route["pk"],)).fetchone()
    if row:
        more = f" ({held} more since the last note)" if held else ""
        pluginsvc._event(
            row, "warning", f"A request on {route['prefix']} was refused: the header {route['token_header']} is missing or wrong{more}."
        )


def frame_ok(method: str, headers: list[tuple[bytes, bytes]]) -> bool:
    """A request that changes something and comes from a page of a package needs ``X-Requested-With: frame`` - a foreign site can not add that header
    to a request of your browser (cross-site protection)."""
    if method.upper() not in UNSAFE:
        return True
    return next((v.decode("latin-1").strip().lower() for k, v in headers if k == b"x-requested-with"), "") == "frame"


def permitted(route: dict, method: str, headers: list[tuple[bytes, bytes]], query: str, client: str) -> bool:
    """With rights per person on: may the person behind this request use the service's pages for this car (rights.py)? The proxy stands in front of the
    app, so the check of the app does not run for these - this is it."""
    owner = _owner(route["pk"])
    with db.tx() as conn:
        if not rights.enabled(conn):
            return True
        external = not _local(client)
        user, ha_id = None, ""
        if external:
            token = _session_token(headers)
            user = accounts.session_user(conn, token) if token else None
        elif any(k == b"x-ingress-path" for k, _v in headers):
            ha_id = rights.one_id([v.decode("latin-1") for k, v in headers if k == b"x-remote-user-id"])
        person = rights.identify(conn, external, user, ha_id)
        if person.admin:
            return True
        if owner is None:
            return False
        cars = [v for k, v in parse_qsl(query, keep_blank_values=True) if k == "car" and v]  # (decoded, as the service reads it)
        if any(car != str(owner[0]) for car in cars):  # (a car the page is not installed for)
            return False
        return rights.service(conn, person, owner[0], owner[1], method)


def identity(headers: list[tuple[bytes, bytes]], query: str, client: str) -> list[tuple[str, str]]:
    """The two headers a service gets for a non-public route: ``X-CA-Vehicle`` (the car of the page, from ``?car=``, only if it exists) and
    ``X-CA-User`` (the id of the signed-in person - no name - or ``ha`` inside Home Assistant). Never cookies."""
    out: list[tuple[str, str]] = []
    car = next((v for k, v in parse_qsl(query, keep_blank_values=True) if k == "car"), "")
    with db.tx() as conn:
        if car.isdigit() and len(car) < 10 and conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (int(car),)).fetchone():
            out.append(("X-CA-Vehicle", car))
    user = _session_user(headers)
    if user is not None:
        out.append(("X-CA-User", str(user["id"])))
    elif _local(client):
        out.append(("X-CA-User", "ha"))
    return out


_owners: dict[int, tuple[int, str, float]] = {}  # the package (``vehicle_addons.id``) -> (car, plugin, valid until)


def _owner(pk: int) -> tuple[int, str] | None:
    now = time.monotonic()
    hit = _owners.get(pk)
    if hit and hit[2] > now:
        return hit[0], hit[1]
    with db.tx() as conn:
        row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
    if len(_owners) > 256:
        _owners.clear()
    _owners[pk] = (row["vehicle_id"], row["addon_id"], now + 300) if row else (0, "", now + 30)
    return (row["vehicle_id"], row["addon_id"]) if row else None


def _count(route: dict, method: str, status: int, nbytes_in: int, nbytes_out: int, ms: int) -> None:
    """What passed the proxy to a service: the part ``service`` of the app itself, and one line of the request log (the route is the REGISTERED prefix - no query, no body)."""
    due = traffic.record_server("service", nbytes_in, nbytes_out)
    owner = _owner(route["pk"])
    if owner and owner[0]:
        traffic.log_call(owner[0], owner[1], f"{method.upper()} {route['prefix']}", method, status, nbytes_in, nbytes_out, ms)
    if due:
        with db.tx() as conn:
            traffic.flush(conn)


class PluginProxy:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        route = pluginsvc.route_for(scope.get("path", ""))
        if route is None:
            return await self.app(scope, receive, send)
        seen = {"status": 0, "in": 0, "out": 0}
        started = time.perf_counter()

        async def counted_receive():  # (what the service is asked: the body)
            message = await receive()
            if message["type"] == "http.request":
                seen["in"] += len(message.get("body", b""))
            return message

        async def counted_send(message):  # (what it answers: the head and the body)
            if message["type"] == "http.response.start":
                seen["status"] = message["status"]
                seen["out"] += sum(len(k) + len(v) + 4 for k, v in message.get("headers", [])) + 15
            elif message["type"] == "http.response.body":
                seen["out"] += len(message.get("body", b""))
            await send(message)

        try:
            return await self._serve(scope, counted_receive, counted_send, route)
        finally:
            try:
                head = (
                    sum(len(k) + len(v) + 4 for k, v in scope.get("headers", []))
                    + len(scope.get("path", ""))
                    + len(scope.get("query_string", b""))
                    + 12
                )
                await asyncio.to_thread(
                    _count,
                    route,
                    scope.get("method", "GET"),
                    seen["status"],
                    seen["in"] + head,
                    seen["out"],
                    round((time.perf_counter() - started) * 1000),
                )
            except Exception:  # (a counter must never break a call)
                log.debug("traffic: service call not counted", exc_info=True)

    async def _serve(self, scope, receive, send, route):
        # what the request line of the log calls it (the address itself is never written)
        scope["carassistant_label"] = f"plugin service {route['pk']}"
        client = (scope.get("client") or ("", 0))[0]
        if route.get("token_header") and not await asyncio.to_thread(token_ok, route, scope.get("headers", [])):
            query = scope.get("query_string", b"").decode("latin-1")
            await asyncio.to_thread(refused, route, scope["method"], scope["path"], query)  # the service never sees the request
            return await _reply(send, 401, b"unauthorized")
        if not route["public"] and not _local(client):  # from outside only for a signed-in person on a device that is not locked
            signed = await asyncio.to_thread(_sign_in, scope["method"], scope.get("headers", []))
            if signed == "locked":
                if _page_load(scope["method"], scope.get("headers", [])):
                    return await _to_unlock(send, scope)
                return await _reply(send, 401, b"Locked.")
            if signed == "password":
                if _page_load(scope["method"], scope.get("headers", [])):
                    return await _to(send, "/password")
                return await _reply(send, 403, b"choose your own password first")
            if not signed:
                return await _reply(send, 404, b"not found")
        if not route["public"] and not frame_ok(scope["method"], scope.get("headers", [])):
            return await _reply(send, 403, b"missing header X-Requested-With: frame")
        if not route["public"]:
            asked = scope.get("query_string", b"").decode("latin-1")
            if not await asyncio.to_thread(permitted, route, scope["method"], scope.get("headers", []), asked, client):
                return await _reply(send, 403, b"not allowed")
        body = b""
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return None
            body += message.get("body", b"")
            if len(body) > MAX_BODY:
                return await _reply(send, 413, b"too large")
            if not message.get("more_body"):
                break
        query = scope.get("query_string", b"").decode("latin-1")
        target = scope["raw_path"].decode("latin-1") if scope.get("raw_path") else scope["path"]
        if query:
            target += "?" + query
        headers = _from_caller([(k.decode("latin-1"), v.decode("latin-1")) for k, v in scope.get("headers", [])])
        if not _local(client):  # who somebody is in Home Assistant only Home Assistant says: from outside such a header is anybody's word
            headers = [(k, v) for k, v in headers if not k.lower().replace("_", "-").startswith("x-remote-user")]
        if not route["public"]:
            headers += await asyncio.to_thread(identity, scope.get("headers", []), query, client)
        started = time.monotonic()
        try:
            status, out_headers, data = await asyncio.to_thread(_forward, route["port"], scope["method"], target, headers, body)
        except (OSError, http.client.HTTPException, TimeoutError):
            await asyncio.to_thread(
                pluginsvc.note_car_request,
                route["pk"],
                scope["method"],
                scope["path"],
                502,
                len(body),
                started,
                "the service does not answer",
                query,
            )
            return await _reply(send, 502, b"the service does not answer")
        await asyncio.to_thread(
            pluginsvc.note_car_request, route["pk"], scope["method"], scope["path"], status, len(body), started, "", query
        )
        if not route["public"] and status == 200 and scope["method"] == "GET":
            data = await asyncio.to_thread(_with_head, data, out_headers, route["pk"], scope["path"], query, scope.get("headers", []))
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in _hardened(out_headers)]
                + [(b"content-length", str(len(data)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": data})
        return None


# What every answer of a service gets when the service did not set the header itself (the page is the service's own, also its Content-Security-Policy).
# Only what cannot break a page: no script/style/connect/img rules (plugins bring their own code), no ``sandbox`` (pages call the app with cookies and fetch).
_SAFE_DEFAULTS = (
    ("x-content-type-options", "nosniff"),
    ("referrer-policy", "same-origin"),
    ("content-security-policy", "base-uri 'self'; object-src 'none'; frame-ancestors 'self'; form-action 'self'"),
)


def _hardened(out_headers: list[tuple[str, str]]) -> list[tuple[str, str]]:
    have = {k.lower() for k, _v in out_headers}
    return out_headers + [(k, v) for k, v in _SAFE_DEFAULTS if k not in have]


def _with_head(
    data: bytes, out_headers: list[tuple[str, str]], pk: int, path: str, query: str, headers: list[tuple[bytes, bytes]]
) -> bytes:
    """A page of a package that is opened as a page of its own (a navigation, not a fetch from a script) gets the head of Car Assistant."""
    if "text/html" not in next((v for k, v in out_headers if k.lower() == "content-type"), "").lower():
        return data
    asked = {k.decode(): v.decode("latin-1").lower() for k, v in headers if k in (b"sec-fetch-dest", b"accept", b"x-requested-with")}
    if (
        asked.get("sec-fetch-dest") not in (None, "document")
        or "x-requested-with" in asked
        or "text/html" not in asked.get("accept", "text/html")
    ):
        return data
    with db.tx() as conn:
        ctx = framehead.context(conn, pk, path)
    if ctx is None:
        return data
    theme = next((v for k, v in (p.partition("=")[::2] for p in query.split("&")) if k == "theme"), "")
    theme = theme if theme in themes.available() else themes.DEFAULT
    base = framehead.base_of(next((v.decode("latin-1") for k, v in headers if k == b"x-ingress-path"), None))
    return framehead.inject(data, framehead.markup(ctx, base), f"{base}/frame-head.css?theme={theme}", framehead.footer(ctx, base))


async def _to_unlock(send, scope) -> None:
    """A page of a service was opened on a locked device: the passcode first, then back to it (like the pages of the app, ``web.guard``)."""
    query = scope.get("query_string", b"").decode("latin-1")
    target = scope["path"] + (f"?{query}" if query else "")
    await _to(send, f"/unlock?next={quote(target)}")


async def _to(send, location: str) -> None:
    headers = [(b"location", location.encode("latin-1")), (b"content-length", b"0")]
    await send({"type": "http.response.start", "status": 303, "headers": headers})
    await send({"type": "http.response.body", "body": b""})


async def _reply(send, status: int, text: bytes) -> None:
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"text/plain"),
                (b"content-length", str(len(text)).encode()),
                *[(k.encode(), v.encode()) for k, v in _SAFE_DEFAULTS],
            ],
        }
    )
    await send({"type": "http.response.body", "body": text})
