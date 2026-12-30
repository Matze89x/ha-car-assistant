"""Login, first-run access choice and account management (routes). See accounts.py for the logic.

Rule: the Home Assistant panel (Ingress) never needs a login. Direct access (published port, reverse proxy)
is blocked until an account exists and always requires a login afterwards.
"""

from __future__ import annotations

import sqlite3
import time
from urllib.parse import quote, urlparse

from fastapi import Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from . import accounts, config, db, hausers, i18n, rights
from . import icons as icon_set
from .jsonbody import json_dict
from .web import app, go, render, templates

COOKIE = "ca_session"
SETUP_KEY = "setup.access_done"
PUBLIC_PATHS = {
    "/favicon.ico",
    "/apple-touch-icon.png",  # iOS asks for these two on its own (home screen) - also while nobody is signed in
    "/apple-touch-icon-precomposed.png",
    "/healthz",
    "/login",
    "/login/passkey/options",
    "/login/passkey/verify",
    "/manifest.webmanifest",
    "/oauth/callback",  # the way back of a login with an account: safe by its one-time state (oauth_web.py)
    "/sw.js",  # the service worker of web push: the browser fetches it without a session
}
PUBLIC_PREFIXES = ("/static/", "/icon/", "/.well-known/")  # the last one answers a plain 404 (MCP clients look for an OAuth server there)
LOCK_AFTER, LOCK_SECONDS = 5, 15 * 60  # defaults; the server settings (Settings -> System) override them
_failures: dict[str, list[float]] = {}  # failed logins per address
_name_failures: dict[str, list[float]] = {}  # ... and per user name, so many addresses cannot guess one account


def lock_after() -> int:
    value = config.stored_setting("security.lock_after") or ""
    return int(value) if value.isdigit() and 2 <= int(value) <= 20 else LOCK_AFTER


def lock_seconds() -> int:
    value = config.stored_setting("security.lock_minutes") or ""
    return int(value) * 60 if value.isdigit() and 1 <= int(value) <= 1440 else LOCK_SECONDS


# ------------------------------------------------------------------ helpers used by the guard


# Settings of the whole system: only an administrator may read or change them from outside (a signed-in user keeps their own preferences,
# notifications and list size). The backup holds everything - users, tokens, all cars - and a restore replaces it.
ADMIN_ONLY = frozenset(
    {
        "/settings/backup.zip",
        "/settings/calendar-feed",  # the calendar to subscribe to: whoever has its address reads every car's appointments
        "/settings/calendar-feed/renew",
        "/settings/restore",
        "/settings/reset",
        "/settings/cleanup",  # removes rubbish of every car and compacts the database
        "/settings/cleanup-auto",
        "/settings/external-url",
        "/settings/external-url/ack",  # (the note about a removed address goes away for everybody)
        "/settings/map",
        "/settings/geocoder",
        "/settings/fuel-defaults",
        "/settings/fuelkey",
        "/settings/logs",
        "/settings/diagnosis",  # the report holds the doings of every car (cleaned): the switch, the look, the download, the deletion
        "/settings/diagnosis.txt",
        "/settings/diagnosis/clear",
        "/about/data/log",  # the switch of the request log of the data traffic and its deletion
        "/about/data/log/clear",
        "/settings/app-update",
        "/settings/auto-install",
        "/settings/app-update/state",
        "/settings/app-update/install",
        "/settings/refresh-live",
        "/settings/republish",
        "/settings/units",
        "/settings/country",
        "/settings/language",
        "/settings/theme",
        "/settings/accent",
        "/settings/pre-update.db",  # a raw copy of the database: users, password hashes, tokens, every car
        "/setup/language",  # the language is one choice for the whole app
        "/settings/timezone",
        "/settings/datetime",
        "/settings/navigation",
        "/settings/mqtt-groups",
        "/settings/mqtt-source",
        "/settings/mqtt-notices",
        "/settings/mqtt-rebuild",
        "/settings/mqtt-check",
        "/settings/google",
        "/integrations/mqtt",
        "/integrations/homeassistant",
    }
)


def admin_only(path: str) -> bool:
    return path.rstrip("/") in ADMIN_ONLY or path.startswith("/settings/mcp/")  # MCP: the level and the access keys


def is_public(path: str) -> bool:
    return path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def _left(table: dict[str, list[float]], key: str) -> int:
    """Seconds left of the lock of one address / name, 0 if it is not locked."""
    now = time.time()
    window = lock_seconds()
    hits = [t for t in table.get(key, []) if now - t < window]
    table[key] = hits
    if len(hits) >= lock_after():
        return int(window - (now - hits[-1])) if now - hits[-1] < window else 0
    return 0


def _locked(ip: str, name: str = "") -> int:
    """Seconds left of the lock, 0 if neither the address nor the user name is locked."""
    return max(_left(_failures, ip), _left(_name_failures, name.strip().lower()) if name else 0)


def _fail(ip: str, name: str = "") -> None:
    _failures.setdefault(ip, []).append(time.time())
    if name.strip():
        _name_failures.setdefault(name.strip().lower(), []).append(time.time())


def _ok(ip: str, name: str = "") -> None:
    _failures.pop(ip, None)
    _name_failures.pop(name.strip().lower(), None)


def blocked() -> list[dict]:
    """Everything that is locked right now (addresses and user names) with the minutes left - the administrator can release them."""
    out = []
    for kind, table in (("ip", _failures), ("name", _name_failures)):
        for key in list(table):
            left = _left(table, key)
            if left:
                out.append({"kind": kind, "key": key, "minutes": left // 60 + 1})
    return out


def release(kind: str = "", key: str = "") -> None:
    """Release one lock, or every lock (no arguments)."""
    for k, table in (("ip", _failures), ("name", _name_failures)):
        if not kind:
            table.clear()
        elif kind == k:
            table.pop(key, None)


def _safe_next(value: str | None) -> str:
    """The way back after a sign-in: an address of this app, or ``/``. No control character at all: a browser drops a tab or a line break from an
    address, so ``/<tab>/host`` would lead to another site."""
    value = (value or "/").strip()
    if not value.startswith("/") or value.startswith("//") or "\\" in value or any(c < " " or c == "\x7f" for c in value):
        return "/"
    return value


def _secure(request: Request) -> bool:
    return request.url.scheme == "https" or request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip() == "https"


def _set_cookie(response, request: Request, token: str):
    response.set_cookie(
        COOKIE, token, max_age=accounts.SESSION_DAYS * 86400, httponly=True, samesite="lax", secure=_secure(request), path="/"
    )
    return response


def _is_external(request: Request) -> bool:
    return bool(getattr(request.state, "external", False))


def _acting_user(request: Request, conn: sqlite3.Connection):
    """The account this request acts as (``rights.of``): the signed-in person on direct access; in the Home Assistant panel the account of the person - or,
    while rights per person are off, the administrator (Home Assistant already authenticated whoever is there)."""
    user = getattr(request.state, "user", None)
    if user is not None:
        return user
    uid = rights.who(request).uid
    return accounts.get_user(conn, uid) if uid else None


def own_account(request: Request, conn: sqlite3.Connection):
    """The account that is THIS person's own: what the top card of Settings -> User shows and what the routes behind it change. Signed in from outside: that
    account. In the panel the one linked to the person of Home Assistant. While nobody linked them, for an administrator: the user that can only be theirs
    (``hausers.sure``) - with a way in, nothing is guessed, least of all by a name - and without one the account the panel acts as. Else there is none."""
    user = getattr(request.state, "user", None)
    if user is not None:
        return accounts.get_user(conn, user["id"])
    ha_id = rights.ha_user_id(request)
    if not ha_id:
        return _acting_user(request, conn)
    linked = hausers.of_account(conn, ha_id)
    if linked is not None:
        return linked
    if not rights.is_admin(request):
        return None
    if hausers.person(conn, ha_id) is not None and hausers.unclaimed(conn, ha_id):
        return hausers.sure(conn, ha_id)
    first = _acting_user(request, conn)  # (no user with a way in waits for anybody - or Home Assistant has not told its users yet)
    if first is None or first["ha_id"] or first["ha_was"] not in (None, ha_id):  # (it is, or was until now, somebody else's)
        return None
    return first


def _rp(request: Request) -> tuple[str, str]:
    """(rp_id, origin) of the address the browser uses; the configured external URL wins."""
    if config.external_url():
        parsed = urlparse(config.external_url())
        return parsed.hostname or "", f"{parsed.scheme}://{parsed.netloc}"
    host = (request.headers.get("X-Forwarded-Host") or request.headers.get("Host") or "").split(",")[0].strip().lower()
    return host.split(":")[0], f"{'https' if _secure(request) else 'http'}://{host}"


def _translate(key: str) -> str:
    return i18n.translator(config.language())(key)


def _login_page(request: Request, status: int = 200, **ctx):
    t = i18n.translator(config.language())
    return templates.TemplateResponse(
        request,
        "login.html",
        dict(
            ctx,
            _=t,
            icons=icon_set.ICONS,
            version=config.app_version(),
            lang=config.language(),
            base=request.state.base,
            icon_base=f"{request.state.base}/icon",
            icon_rev=0,
            manifest_url=f"{request.state.base}/manifest.webmanifest",
            next=ctx.get("next", "/"),
        ),
        status_code=status,
    )


# ------------------------------------------------------------------ login / logout


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = "/"):
    if not _is_external(request):
        return RedirectResponse(f"{request.state.base}/", status_code=303)
    if getattr(request.state, "user", None) is not None:
        return RedirectResponse(_safe_next(next), status_code=303)
    return _login_page(request, next=_safe_next(next))


@app.post("/login")
async def login_submit(request: Request):
    form = await request.form()
    nxt = _safe_next(str(form.get("next") or "/"))
    ip = _client_ip(request)
    t = i18n.translator(config.language())
    name = str(form.get("username") or "")
    left = _locked(ip, name)
    if left:
        return _login_page(request, 429, error=t("acct.locked").replace("{min}", str(left // 60 + 1)), next=nxt)
    password = str(form.get("password") or "")

    def work():  # (the password check is slow on purpose: never on the event loop, else strangers could stall the whole app)
        with db.tx() as conn:
            user = accounts.authenticate(conn, name, password)
            return accounts.create_session(conn, user["id"], "password") if user is not None else None

    token = await run_in_threadpool(work)
    if token is None:
        _fail(ip, name)
        return _login_page(request, 401, error=t("acct.login_bad"), next=nxt)
    _ok(ip, name)
    return _set_cookie(RedirectResponse(nxt, status_code=303), request, token)


@app.post("/logout")
def logout(request: Request):
    with db.tx() as conn:
        accounts.delete_session(conn, request.cookies.get(COOKIE))
    response = RedirectResponse(
        f"{request.state.base}/login" if _is_external(request) else f"{request.state.base}/settings", status_code=303
    )
    response.delete_cookie(COOKIE, path="/")
    return response


@app.post("/login/passkey/options")
def login_passkey_options(request: Request):
    if not _is_external(request):
        return JSONResponse({"ok": False, "error": _translate("acct.passkey_external")}, status_code=400)
    if left := _locked(_client_ip(request)):
        return JSONResponse({"ok": False, "error": _translate("acct.locked").replace("{min}", str(left // 60 + 1))}, status_code=429)
    rp_id, _origin = _rp(request)
    with db.tx() as conn:
        return JSONResponse(dict(accounts.passkey_login_begin(conn, rp_id), ok=True))


@app.post("/login/passkey/verify")
async def login_passkey_verify(request: Request):
    ip = _client_ip(request)
    if left := _locked(ip):
        return JSONResponse({"ok": False, "error": _translate("acct.locked").replace("{min}", str(left // 60 + 1))}, status_code=429)
    try:
        body = await json_dict(request)
        rp_id, origin = _rp(request)

        def work():
            with db.tx() as conn:
                user = accounts.passkey_login_finish(conn, str(body.get("token") or ""), body.get("credential") or {}, rp_id, origin)
                return accounts.create_session(conn, user["id"], "passkey")

        token = await run_in_threadpool(work)
    except accounts.AccountError as exc:
        _fail(ip)
        return JSONResponse({"ok": False, "error": _translate(exc.key)}, status_code=401)
    except (ValueError, TypeError, AttributeError):
        _fail(ip)
        return JSONResponse({"ok": False, "error": _translate("acct.passkey_login_failed")}, status_code=400)
    _ok(ip)
    return _set_cookie(JSONResponse({"ok": True, "next": _safe_next(str(body.get("next") or "/"))}), request, token)


# ------------------------------------------------------------------ first-run: access choice


def setup_pending(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, SETUP_KEY) != "1"


@app.get("/setup/access", response_class=HTMLResponse)
def setup_access_page(request: Request, next: str = "/"):
    with db.tx() as conn:
        if accounts.has_users(conn) or not rights.is_admin(request):
            return RedirectResponse(f"{request.state.base}{_safe_next(next)}", status_code=303)
    return render(request, "setup_access.html", next=_safe_next(next), tab=None, v=None, error=request.query_params.get("e"))


@app.post("/setup/access")
async def setup_access_submit(request: Request):
    form = await request.form()
    nxt = _safe_next(str(form.get("next") or "/"))
    choice = str(form.get("choice") or "local")
    if not rights.is_admin(request):
        return go(request, "/", "acct.need_admin")
    await _know_the_person(request)
    with db.tx() as conn:
        if choice == "external" and not accounts.has_users(conn):
            if str(form.get("password") or "") != str(form.get("password2") or ""):
                return go(request, f"/setup/access?next={nxt}", "acct.pw_mismatch")
            try:
                give_access(request, conn, str(form.get("username") or ""), str(form.get("password") or ""), True)
            except accounts.AccountError as exc:
                return go(request, f"/setup/access?next={nxt}", exc.key)
        db.set_setting(conn, SETUP_KEY, "1")
    return go(request, f"/setup/done?next={quote(nxt, safe='')}")  # the finish of the guide: all set, and the first steps


# ------------------------------------------------------------------ account management (Settings)


def _port_state() -> str:
    """ "on" (a port is set: direct access exists), "off" (no port: only the Home Assistant panel) or "unknown" (Home Assistant does not answer)."""
    from . import ha

    known, port = ha.network_port()
    return "unknown" if not known else "off" if port is None else "on"


def account_context(request: Request, conn: sqlite3.Connection) -> dict:
    me = own_account(request, conn)
    external = _is_external(request)
    admin = rights.is_admin(request)
    manages = admin  # (the other people: the list, their pages, the switch)
    ha_id = rights.ha_user_id(request)
    person = hausers.person(conn, ha_id) if ha_id else None
    people = hausers.known(conn) if manages else []  # what Home Assistant said last
    active = {u["id"] for u in people if u["active"]}
    by_ha = conn.execute("SELECT id, ha_id FROM users WHERE ha_id IS NOT NULL").fetchall() if people else []
    mine = me["id"] if me else None
    everybody = accounts.list_users(conn) if manages else []
    return {
        "acct_rights_on": rights.enabled(conn),
        "acct_ha_link_me": bool(ha_id and person and me is not None and not me["ha_id"]),
        "acct_ha_name": (person or {}).get("name", ""),
        "acct_ha_username": (person or {}).get("username", ""),
        # "other people": everybody but the one who is looking - their own account stands on top
        "acct_others": [u for u in everybody if u["id"] != mine],
        "acct_mine": next((u for u in everybody if u["id"] == mine), None),
        "acct_ha_free": [u for u in people if u["active"] and u["id"] != ha_id and hausers.of_account(conn, u["id"]) is None],
        "acct_ha_gone": {row["id"] for row in by_ha if row["ha_id"] not in active},
        "acct_has_users": accounts.has_users(conn),
        "acct_me": me,
        "acct_is_admin": admin,
        "acct_manages": manages,
        "acct_may_create": me is None and manages,  # an own account can be made here
        # (their user may be among those that wait: asked while they have none of their own, or one that nobody set up)
        "acct_maybe_mine": bool(
            manages and person and (me is None or (me["ha_id"] == ha_id and hausers.automatic(conn, me))) and hausers.unclaimed(conn, ha_id)
        ),
        "acct_ha_id": ha_id,
        # (their own user is there, another one still waits for somebody: it can be taken over)
        "acct_can_claim": bool(manages and person and me is not None and me["ha_id"] == ha_id and hausers.unclaimed(conn, ha_id)),
        "acct_ha_choices": hausers.free_for(conn, mine) if me and manages else [],
        "acct_passkeys": accounts.passkey_list(conn, mine) if me else [],
        "acct_external": external,
        "acct_old_pw": bool(me and me["has_password"] and _old_password_needed(request, conn, mine)),
        "acct_port": _port_state(),
        "acct_signed_in": getattr(request.state, "user", None) is not None,
        "acct_strict": accounts.strict(),
        "acct_has_pin": bool(me and accounts.has_passcode(conn, mine)),
        "acct_lock_choices": accounts.LOCK_CHOICES,
        "acct_lock_minutes": (me and conn.execute("SELECT lock_minutes FROM users WHERE id = ?", (mine,)).fetchone()["lock_minutes"]) or 15,
    }


def _admin_ok(request: Request) -> bool:
    return rights.is_admin(request)


@app.post("/settings/security")
async def settings_security(request: Request):
    """Server setting: how many wrong logins lock an address / a name, and for how long."""
    if not _admin_ok(request):
        return go(request, "/settings/system", "acct.need_admin")
    form = await request.form()
    after, minutes = str(form.get("lock_after") or ""), str(form.get("lock_minutes") or "")
    with db.tx() as conn:
        db.set_setting(conn, "security.lock_after", after if after.isdigit() and 2 <= int(after) <= 20 else None)
        db.set_setting(conn, "security.lock_minutes", minutes if minutes.isdigit() and 1 <= int(minutes) <= 1440 else None)
    return go(request, "/settings/system", "saved")


@app.post("/settings/unblock")
async def settings_unblock(request: Request):
    """Release a locked address / user name (or all of them)."""
    if not _admin_ok(request):
        return go(request, "/settings/system", "acct.need_admin")
    form = await request.form()
    release(str(form.get("kind") or ""), str(form.get("key") or ""))
    return go(request, "/settings/system#blocked", "unblocked")


@app.get("/password", response_class=HTMLResponse)
def password_page(request: Request):
    user = getattr(request.state, "user", None)
    if user is None or not user["must_change"]:
        return RedirectResponse(f"{request.state.base}/", status_code=303)
    return _unlock_page(request, template="password_change.html", pwmin=12 if accounts.strict() else 10)


@app.post("/password")
async def password_submit(request: Request):
    user = getattr(request.state, "user", None)
    if user is None or not user["must_change"]:
        return RedirectResponse(f"{request.state.base}/", status_code=303)
    form = await request.form()
    new = str(form.get("new") or "")
    error = "" if new == str(form.get("new2") or "") else "acct.pw_mismatch"
    if not error:
        try:
            with db.tx() as conn:
                accounts.choose_password(conn, user["id"], new, request.cookies.get(COOKIE))
        except accounts.AccountError as exc:
            error = exc.key
    if error:
        return _unlock_page(request, 400, template="password_change.html", pwmin=12 if accounts.strict() else 10, error=_translate(error))
    return RedirectResponse(f"{request.state.base}/", status_code=303)


_pin_fail: dict[str, int] = {}


@app.get("/unlock", response_class=HTMLResponse)
def unlock_page(request: Request, next: str = "/"):
    user = getattr(request.state, "user", None)
    if user is None or not accounts.is_locked(user):
        return RedirectResponse(f"{request.state.base}{_safe_next(next)}", status_code=303)
    return _unlock_page(request, name=user["username"], next=_safe_next(next))


def _unlock_page(request: Request, status: int = 200, template: str = "unlock.html", **ctx):
    t = i18n.translator(config.language())
    return templates.TemplateResponse(
        request,
        template,
        dict(
            ctx,
            _=t,
            icons=icon_set.ICONS,
            version=config.app_version(),
            lang=config.language(),
            base=request.state.base,
            icon_base=f"{request.state.base}/icon",
            icon_rev=0,
            manifest_url=f"{request.state.base}/manifest.webmanifest",
        ),
        status_code=status,
    )


@app.post("/unlock")
async def unlock_submit(request: Request):
    """The passcode opens a locked device again. Five wrong codes sign the device out (a full login is needed)."""
    user = getattr(request.state, "user", None)
    if user is None:
        return RedirectResponse(f"{request.state.base}/login", status_code=303)
    form = await request.form()
    nxt = _safe_next(str(form.get("next") or "/"))
    token = request.cookies.get(COOKIE) or ""
    key = token[:16]
    t = i18n.translator(config.language())
    with db.tx() as conn:
        if accounts.verify_passcode(conn, user["id"], str(form.get("code") or "")):
            accounts.mark_active(conn, token)
            _pin_fail.pop(key, None)
            return RedirectResponse(f"{request.state.base}{nxt}", status_code=303)
        _pin_fail[key] = _pin_fail.get(key, 0) + 1
        if _pin_fail[key] >= 5:
            accounts.delete_session(conn, token)
            _pin_fail.pop(key, None)
            response = RedirectResponse(f"{request.state.base}/login", status_code=303)
            response.delete_cookie(COOKIE, path="/")
            return response
    return _unlock_page(request, 401, name=user["username"], next=nxt, error=t("acct.pin_wrong"))


@app.post("/account/passcode")
async def account_passcode(request: Request):
    form = await request.form()
    try:
        with db.tx() as conn:
            me = own_account(request, conn)
            if me is None or getattr(request.state, "user", None) is None:
                raise accounts.AccountError("acct.pin_session")
            if str(form.get("code") or "") != str(form.get("code2") or ""):
                raise accounts.AccountError("acct.pw_mismatch")
            if not accounts.own_password_ok(conn, me["id"], str(form.get("current") or "")):
                raise accounts.AccountError("acct.pw_wrong")
            minutes = str(form.get("minutes") or "15")
            accounts.set_passcode(conn, me["id"], str(form.get("code") or ""), int(minutes) if minutes.isdigit() else 15)
            accounts.mark_active(conn, request.cookies.get(COOKIE))
    except accounts.AccountError as exc:
        return _back(request, exc.key, "#passcode")
    return _back(request, "pin_set", "#passcode")


@app.post("/account/passcode/remove")
def account_passcode_remove(request: Request):
    with db.tx() as conn:
        me = own_account(request, conn)
        if me is not None:
            accounts.clear_passcode(conn, me["id"])
    return _back(request, "pin_removed", "#passcode")


@app.post("/account/lock")
def account_lock(request: Request):
    """Lock this device right now (it asks for the passcode at the next step)."""
    with db.tx() as conn:
        accounts.lock_session(conn, request.cookies.get(COOKIE))
    return RedirectResponse(f"{request.state.base}/unlock", status_code=303)


@app.post("/account/signout-all")
def account_signout_all(request: Request):
    with db.tx() as conn:
        me = own_account(request, conn)
        if me is not None:
            accounts.delete_user_sessions(conn, me["id"], request.cookies.get(COOKIE))
    return _back(request, "signed_out_all", "#account")


def _back(request: Request, msg: str, anchor: str = "") -> RedirectResponse:
    return go(request, "/settings/user" + anchor, msg)


def _people(request: Request, msg: str) -> RedirectResponse:
    """Back to the user management (Settings -> System): what was done there is answered there."""
    return go(request, "/settings/system#users", msg)


def _need_admin(request: Request, conn: sqlite3.Connection):
    """The own account of who is about to do something with OTHER people. Without rights per person anybody may, also who has none yet (None)."""
    me = own_account(request, conn)
    if not rights.is_admin(request) or (me is None and rights.enabled(conn)):
        raise accounts.AccountError("acct.need_admin")
    return me


def _not_the_owners(conn: sqlite3.Connection, uid: int, me_id: int) -> None:
    """With rights per person: the account of the owner of Home Assistant is nobody else's to change."""
    if not rights.enabled(conn):
        return
    user = accounts.get_user(conn, uid)
    if user is not None and user["ha_owner"] and uid != me_id:
        raise accounts.AccountError("acct.owner_fixed")


async def _know_the_person(request: Request) -> None:
    """Before an account is made for who is here: the list of Home Assistant, so the account can be linked to them (never inside a transaction)."""
    if rights.ha_user_id(request):
        await run_in_threadpool(hausers.refresh, hausers.OPEN_S)


def claim_user(request: Request, conn: sqlite3.Connection, username: str, password: str) -> int | None:
    """An administrator says "this user is me": the name and password of a user that belongs to nobody (``hausers.claim``). None: no such user waits."""
    ha_id = rights.ha_user_id(request)
    if not (ha_id and rights.is_admin(request) and hausers.person(conn, ha_id) is not None):
        return None
    name = username.strip().casefold()
    theirs = next((a for a in hausers.unclaimed(conn, ha_id) if a["username"].casefold() == name), None)
    if theirs is None:
        return None
    if not accounts.own_password_ok(conn, theirs["id"], password):
        raise accounts.AccountError("acct.claim_pw")
    hausers.claim(conn, theirs["id"], ha_id)
    return theirs["id"]


def give_access(request: Request, conn: sqlite3.Connection, username: str, password: str, outside: bool) -> None:
    """User name and password for signing in from outside, on ONE'S OWN account: the one that is there without a password gets them; an administrator who
    has none gets it now, linked to their person of Home Assistant. Nobody makes a second account for themselves, or writes into somebody else's."""
    ha_id = rights.ha_user_id(request)
    claimed = claim_user(request, conn, username, password)  # (their user is there already: its password says so)
    if claimed is not None:
        if not outside:  # (the switch of the form closes the way in; it never opens one that was closed)
            accounts.set_outside(conn, claimed, False)
        return
    me = own_account(request, conn)
    if me is not None:
        # with rights per person the way in from outside is an administrator's to switch on; without them there are no roles
        if me["has_password"] or (rights.enabled(conn) and not me["is_admin"]) or not rights.is_admin(request):
            raise accounts.AccountError("acct.need_admin")
        accounts.own_access(conn, me["id"], username, password, outside)
        return
    if not rights.is_admin(request) or (not ha_id and accounts.has_users(conn)):
        raise accounts.AccountError("acct.need_admin")
    there = hausers.person(conn, ha_id) if ha_id else None
    # (the role counts once rights per person are on: who Home Assistant knows as no administrator stores none - unless no administrator is stored at all)
    admin = not ha_id or accounts.admin_id(conn) is None or bool(there and there["admin"])
    uid = accounts.create_user(conn, username, password, admin=admin, outside=outside)
    conn.execute("UPDATE users SET is_admin = ? WHERE id = ?", (1 if admin else 0, uid))
    if ha_id and hausers.person(conn, ha_id) is not None:
        hausers.link(conn, uid, ha_id, by=ha_id)


@app.post("/account/claim")
async def account_claim(request: Request):
    """*Take over another user*, on the own card: also when one already has a user (a second one made by mistake is put right this way)."""
    form = await request.form()
    await _know_the_person(request)
    try:
        with db.tx() as conn:
            if claim_user(request, conn, str(form.get("username") or ""), str(form.get("password") or "")) is None:
                raise accounts.AccountError("acct.claim_pw")
    except accounts.AccountError as exc:
        return _back(request, exc.key, "#account")
    return _back(request, "saved", "#account")


@app.post("/account/create")
async def account_create(request: Request):
    """The own user name and password, from the top card: afterwards signing in from outside works (when the switch of the form is on)."""
    form = await request.form()
    if str(form.get("password") or "") != str(form.get("password2") or ""):
        return _back(request, "acct.pw_mismatch", "#account")
    outside = "outside" in form if "outside_shown" in form else True
    await _know_the_person(request)
    try:
        with db.tx() as conn:
            give_access(request, conn, str(form.get("username") or ""), str(form.get("password") or ""), outside)
            db.set_setting(conn, SETUP_KEY, "1")
    except accounts.AccountError as exc:
        return _back(request, exc.key, "#account")
    return _back(request, "acct_created", "#account")


def _old_password_needed(request: Request, conn: sqlite3.Connection, uid: int) -> bool:
    """Does a new password ask for the old one? From outside always. In the Home Assistant panel only with rights per person, for an account that can be used
    from outside and belongs to somebody who is no administrator."""
    if _is_external(request):
        return True
    return not rights.is_admin(request) and rights.who(request).on and accounts.may_enter(conn, uid)


@app.post("/account/password")
async def account_password(request: Request):
    form = await request.form()
    if str(form.get("new") or "") != str(form.get("new2") or ""):
        return _back(request, "acct.pw_mismatch", "#account")
    try:
        with db.tx() as conn:
            me = own_account(request, conn)
            if me is None:
                raise accounts.AccountError("acct.no_user")
            token = request.cookies.get(COOKIE)
            # in the panel Home Assistant has said who this is (but see _old_password_needed)
            panel = not _old_password_needed(request, conn, me["id"])
            trusted = panel or accounts.strong_session(conn, token)
            accounts.change_password(conn, me["id"], str(form.get("current") or ""), str(form.get("new") or ""), token, trusted=trusted)
    except accounts.AccountError as exc:
        return _back(request, exc.key, "#account")
    return _back(request, "pw_changed", "#account")


@app.post("/account/username")
async def account_username(request: Request):
    form = await request.form()
    try:
        with db.tx() as conn:
            me = own_account(request, conn)
            if me is None:
                raise accounts.AccountError("acct.no_user")
            accounts.change_username(
                conn, me["id"], str(form.get("current") or ""), str(form.get("new") or ""), trusted=not _is_external(request)
            )
    except accounts.AccountError as exc:
        return _back(request, exc.key, "#account")
    return _back(request, "name_changed", "#account")


@app.post("/account/users/add")
async def account_user_add(request: Request):
    form = await request.form()
    try:
        with db.tx() as conn:
            me = _need_admin(request, conn)
            if me is None or not me["has_password"]:  # (the own way in first: else the other person would be the only one who can sign in)
                raise accounts.AccountError("acct.own_first")
            told_apart = rights.enabled(conn)  # (then a new person starts with nothing: no car)
            uid = accounts.create_user(
                conn,
                str(form.get("username") or ""),
                str(form.get("password") or ""),
                str(form.get("display_name") or ""),
                must_change=True,  # (a password somebody else chose)
                outside="outside" in form,
                all_cars=None if told_apart else "edit",
            )
            admin = told_apart and str(form.get("role") or "") == "admin"  # (without the switch there are no roles to choose)
            if admin:
                accounts.set_admin(conn, uid, True)
    except accounts.AccountError as exc:
        return _people(request, exc.key)
    if told_apart and not admin:  # (an ordinary user starts with nothing: their page, to give them a car)
        return go(request, f"/settings/users/{uid}", "user_added")
    return _people(request, "user_added")


@app.post("/account/users/{uid}/delete")
def account_user_delete(request: Request, uid: int):
    try:
        with db.tx() as conn:
            me = _need_admin(request, conn)
            accounts.delete_user(conn, uid, me["id"] if me else None)
    except accounts.AccountError as exc:
        return _people(request, exc.key)
    return _people(request, "user_deleted")


@app.post("/account/users/{uid}/password")
async def account_user_password(request: Request, uid: int):
    form = await request.form()
    try:
        with db.tx() as conn:
            me = _need_admin(request, conn)
            mine = me["id"] if me else None
            _not_the_owners(conn, uid, mine)
            accounts.admin_set_password(conn, uid, str(form.get("new") or ""), must_change=uid != mine)
    except accounts.AccountError as exc:
        return go(request, f"/settings/users/{uid}", exc.key)
    return go(request, f"/settings/users/{uid}", "pw_changed")


@app.post("/account/users/{uid}/passkeys/clear")
def account_user_passkeys_clear(request: Request, uid: int):
    try:
        with db.tx() as conn:
            me = _need_admin(request, conn)
            _not_the_owners(conn, uid, me["id"] if me else None)
            accounts.passkeys_clear(conn, uid)
    except accounts.AccountError as exc:
        return _people(request, exc.key)
    return _people(request, "passkey_removed")


@app.post("/account/passkey/options")
def account_passkey_options(request: Request):
    if not _is_external(request) and not config.dev_mode():
        return JSONResponse({"ok": False, "error": _translate("acct.passkey_external")}, status_code=400)
    rp_id, _origin = _rp(request)
    with db.tx() as conn:
        me = own_account(request, conn)
        if me is None:
            return JSONResponse({"ok": False, "error": _translate("acct.no_user")}, status_code=400)
        if _is_external(request) and not accounts.fresh_session(conn, request.cookies.get(COOKIE)):
            return JSONResponse({"ok": False, "error": _translate("acct.passkey_fresh")}, status_code=400)
        return JSONResponse(dict(accounts.passkey_register_begin(conn, me["id"], rp_id), ok=True))


@app.post("/account/passkey/register")
async def account_passkey_register(request: Request):
    if not _is_external(request) and not config.dev_mode():
        return JSONResponse({"ok": False, "error": _translate("acct.passkey_external")}, status_code=400)
    try:
        body = await json_dict(request)
        rp_id, origin = _rp(request)

        def work():
            with db.tx() as conn:
                me = own_account(request, conn)
                if me is None:
                    raise accounts.AccountError("acct.no_user")
                if _is_external(request) and not accounts.fresh_session(conn, request.cookies.get(COOKIE)):
                    raise accounts.AccountError("acct.passkey_fresh")
                return accounts.passkey_register_finish(
                    conn, me["id"], str(body.get("token") or ""), body.get("credential") or {}, rp_id, origin, str(body.get("label") or "")
                )

        await run_in_threadpool(work)
    except accounts.AccountError as exc:
        return JSONResponse({"ok": False, "error": _translate(exc.key)}, status_code=400)
    except (ValueError, TypeError, AttributeError):
        return JSONResponse({"ok": False, "error": _translate("acct.passkey_failed")}, status_code=400)
    return JSONResponse({"ok": True})


@app.post("/account/passkey/{pk_id}/delete")
def account_passkey_delete(request: Request, pk_id: int):
    with db.tx() as conn:
        me = own_account(request, conn)
        if me is not None:
            accounts.passkey_delete(conn, me["id"], pk_id)
    return _back(request, "passkey_removed", "#account")
