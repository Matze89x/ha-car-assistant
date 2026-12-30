"""Who may do what (Settings -> User): the switch *rights per person*, and the page of one person - the account, the user of Home Assistant it belongs to,
the way in from outside and, car by car, what they may see and change. Administrators only."""

from __future__ import annotations

import json
import sqlite3

from fastapi import HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from . import accounts, auth_web, config, db, events, hausers, modules, rights
from .web import app, form_dict, go, render, signed_in_name

BACK = "/settings/system#users"


def _page(uid: int) -> str:
    return f"/settings/users/{int(uid)}"


def _admin(request: Request, conn: sqlite3.Connection):
    """The own account of the administrator who asks (None: they have none yet)."""
    if not rights.is_admin(request):
        raise rights.Denied()
    return auth_web.own_account(request, conn)


def _moved(form, name: str, stored: bool) -> bool:
    """Was this switch changed by the person - against what the page showed them - and is that another thing than what is stored?"""
    wanted, shown = name in form, form.get(f"was_{name}")
    return wanted != stored and (shown is None or wanted != (shown == "1"))


def _car_areas(conn: sqlite3.Connection, vid: int) -> list[str]:
    """The areas a car really has: one whose functions are all switched off for the car is not offered."""
    off = modules.vehicle_off(conn, vid)
    return [a for a in rights.AREAS if a in rights.ALWAYS or any(m not in off for m, area in rights.MODULE_AREA.items() if area == a)]


def _packages(conn: sqlite3.Connection, vid: int) -> list[dict]:
    found = []
    for row in conn.execute("SELECT addon_id, manifest FROM vehicle_addons WHERE vehicle_id = ? ORDER BY id", (vid,)):
        try:
            name = json.loads(row["manifest"]).get("name")
        except (ValueError, AttributeError):
            name = None
        found.append({"id": row["addon_id"], "name": name or row["addon_id"]})
    return found


@app.get("/settings/users/{uid}")
def user_page(request: Request, uid: int):
    if not rights.is_admin(request):
        raise rights.Denied()
    hausers.refresh()  # (beside the event loop, never inside a transaction)
    with db.tx() as conn:
        me = _admin(request, conn)
        user = accounts.get_user(conn, uid)
        if user is None:
            raise HTTPException(404)
        if me is not None and me["id"] == uid:  # the own account is looked after on the top card of Settings -> User
            return go(request, "/settings/user#account")
        given = rights.grants(conn, uid)
        cars = []
        for v in conn.execute("SELECT id, name FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall():
            cars.append(
                {
                    "id": v["id"],
                    "name": v["name"],
                    "level": (given.cars or {}).get(v["id"], ""),
                    "shown": rights.car_level(given, v["id"]) != "hidden",
                    "areas": [(a, (given.areas or {}).get((v["id"], a), ""), a in rights.ALWAYS) for a in _car_areas(conn, v["id"])],
                    "packages": [dict(p, level=(given.areas or {}).get((v["id"], f"pkg:{p['id']}"), "")) for p in _packages(conn, v["id"])],
                }
            )
        return render(
            request,
            "user_rights.html",
            person=user,
            passkeys=len(accounts.passkey_list(conn, uid)),
            ha_free=hausers.free_for(conn, uid, by=rights.ha_user_id(request)),
            my_ha_id=rights.ha_user_id(request),
            ha_gone=bool(user["ha_id"] and hausers.known(conn)) and not (hausers.person(conn, user["ha_id"]) or {}).get("active"),
            rights_on=rights.enabled(conn),
            all_cars=user["all_cars"] or "hidden",
            cars=cars,
            pwmin=12 if accounts.strict() else 10,
        )


@app.post("/account/users/{uid}/access")
async def user_access(request: Request, uid: int):
    """Administrator or user, the person of Home Assistant and the way in from outside. ``back`` = "account": sent from the own card."""
    form = await form_dict(request)
    back = "/settings/user#account" if form.get("back") == "account" else _page(uid)
    try:
        with db.tx() as conn:
            me = _admin(request, conn)
            user = accounts.get_user(conn, uid)
            if user is None:
                raise accounts.AccountError("acct.no_user")
            if rights.enabled(conn) and user["ha_owner"] and (me is None or me["id"] != uid):
                raise accounts.AccountError("acct.owner_fixed")
            linked = user["ha_id"] or ""
            if "ha" in form and form["ha"] != linked and form["ha"] != form.get("was_ha"):
                new = form["ha"]
                # one's own account must not go away from under one's feet: with rights per person it takes the role with it, from outside the password
                drops = (user["ha_id"] or user["ha_was"]) not in (None, new)
                if me is not None and me["id"] == uid and ((linked and rights.enabled(conn)) or (request.state.external and new and drops)):
                    raise accounts.AccountError("acct.own_link")
                hausers.link(conn, uid, new or None, by=rights.ha_user_id(request))
            # (a switch is only in the form where it can be moved. ``was_*`` = how the page showed it: a page that is out of date moves nothing it did not touch)
            if "admin_shown" in form and rights.enabled(conn) and _moved(form, "admin", bool(user["app_admin"])):
                accounts.set_admin(conn, uid, "admin" in form)
            if "outside_shown" in form and _moved(form, "outside", bool(user["outside"])):
                accounts.set_outside(conn, uid, "outside" in form)
    except accounts.AccountError as exc:
        return go(request, back, exc.key)
    events.changed()
    return go(request, back, "saved")


@app.post("/account/users/{uid}/rights")
async def user_rights(request: Request, uid: int):
    """``all``: every car, also later ones. ``car-<vid>``: one car ("" = like that). ``a-<vid>-<area>`` / ``p-<vid>-<package>``: one area of it
    ("" = like the car; a package: to look at)."""
    form = await form_dict(request)
    with db.tx() as conn:
        _admin(request, conn)
        if accounts.get_user(conn, uid) is None:
            raise HTTPException(404)
        every = form.get("all", "")
        if form.get("was-all") != every:  # (``was-*`` = what the page showed: what was not touched is not written)
            conn.execute("UPDATE users SET all_cars = ? WHERE id = ?", (every if every in ("view", "edit") else None, uid))
        cars = {r["id"] for r in conn.execute("SELECT id FROM vehicles")}
        for name, value in form.items():
            kind, _, rest = name.partition("-")
            vid, _, part = rest.partition("-")
            if not vid.isdigit() or int(vid) not in cars or form.get(f"was-{name}") == value:
                continue
            if kind == "car":
                conn.execute("DELETE FROM user_cars WHERE user_id = ? AND vehicle_id = ?", (uid, int(vid)))
                if value in rights.LEVELS:
                    conn.execute("INSERT INTO user_cars (user_id, vehicle_id, level) VALUES (?, ?, ?)", (uid, int(vid), value))
            elif kind in ("a", "p") and part:
                if kind == "a" and part not in rights.AREAS:
                    continue
                area = part if kind == "a" else f"pkg:{part}"
                conn.execute("DELETE FROM user_areas WHERE user_id = ? AND vehicle_id = ? AND area = ?", (uid, int(vid), area))
                if value in rights.LEVELS and not (value == "hidden" and area in rights.ALWAYS):
                    conn.execute(
                        "INSERT INTO user_areas (user_id, vehicle_id, area, level) VALUES (?, ?, ?, ?)", (uid, int(vid), area, value)
                    )
    events.changed()
    return go(request, _page(uid), "saved")


@app.post("/account/users/ha")
async def user_from_ha(request: Request):
    """An account for a user of Home Assistant who has not been here yet, so that the rights can be set before the first visit."""
    form = await form_dict(request)
    try:
        with db.tx() as conn:
            _admin(request, conn)
            ha_id = form.get("ha", "")
            if hausers.person(conn, ha_id) is None:
                raise accounts.AccountError("acct.no_user")
            account = hausers.of_account(conn, ha_id)
            uid = account["id"] if account else hausers.create(conn, ha_id)
    except accounts.AccountError as exc:
        return go(request, BACK, exc.key)
    return go(request, _page(uid), "saved")


@app.post("/account/rights")
async def rights_switch(request: Request):
    """*Rights per person* on or off. On only when nobody can lock themselves out: Home Assistant tells who its administrators are (they are
    administrators here, always), and whoever switches it on from the panel is one of them."""
    form = await form_dict(request)
    on = "on" in form
    if not rights.is_admin(request):
        raise rights.Denied()
    dev = config.dev_mode()
    told = bool(on and not dev and await run_in_threadpool(hausers.refresh, 0))  # (over the network: never inside a transaction)
    try:
        with db.tx() as conn:
            _admin(request, conn)
            ha_id = rights.ha_user_id(request)
            if on and not dev:
                if not ha_id and not request.state.external:  # the panel names nobody: after switching on, nobody here could be told apart
                    raise accounts.AccountError("acct.ha_list")
                if (
                    request.state.external
                ):  # from outside only with a user that is somebody's: else their next visit inside makes a second one
                    signed_in = auth_web.own_account(request, conn)
                    if signed_in is None or not signed_in["ha_id"]:
                        raise accounts.AccountError("acct.ha_inside")
                if not told and not hausers.known(conn):
                    raise accounts.AccountError("acct.ha_list")
                if ha_id and hausers.person(conn, ha_id) is None:
                    raise accounts.AccountError("acct.ha_list")
            if on and ha_id and hausers.person(conn, ha_id) is not None:
                mine = hausers.of_account(conn, ha_id)
                if mine is None:
                    own = auth_web.own_account(
                        request, conn
                    )  # (who switches on: the account on their card becomes theirs, else one is made)
                    if own is not None and not own["ha_id"]:
                        hausers.link(conn, own["id"], ha_id, by=ha_id)
                    elif hausers.unclaimed(conn, ha_id):  # (never a second user beside one that may be theirs: they say which it is)
                        raise accounts.AccountError("acct.ha_whose")
                    else:
                        hausers.create(conn, ha_id, signed_in_name(request))
                elif not db.get_setting(conn, hausers.SEEDED, "") and hausers.automatic(conn, mine) and hausers.unclaimed(conn, ha_id):
                    raise accounts.AccountError(
                        "acct.ha_whose"
                    )  # (the first switch-on: the user they made before is not left behind unasked)
            if on:
                hausers.seed(conn)  # (the first time: everybody who is there starts as an administrator)
            switcher = (
                None  # (whoever switches it on is an administrator: else they would stand in front of a locked door the moment it is on)
            )
            if on:
                switcher = hausers.of_account(conn, ha_id) if ha_id else auth_web.own_account(request, conn)
            if switcher is not None and not switcher["is_admin"]:
                accounts.set_admin(conn, switcher["id"], True)
            db.set_setting(conn, rights.SWITCH, "1" if on else None)
    except accounts.AccountError as exc:
        return go(request, BACK, exc.key)
    events.changed()
    return go(request, BACK, "saved")
