"""Who is this request, and what may they do - the ONE place that says it.

The switch *rights per person* (``rights.on``) is off unless an administrator turns it on. Off: as it always was - whoever comes through the Home Assistant
panel may do everything, an account that signs in from outside is an administrator or not. On: the panel knows the person too (the user id Home Assistant
names), an account is linked to it, and an account may only do what it was given.

Nobody is ever "the administrator" just because they could not be told apart. The role (administrator or user) is the app's own; only the owner of Home
Assistant is an administrator for good. The way out when something went wrong is the add-on option ``rights_reset`` (``reset_from_option``).
"""

from __future__ import annotations

import re
import sqlite3
from contextvars import ContextVar
from dataclasses import dataclass

from fastapi import Request

from . import accounts, config, db, ha, hausers, rights_table, slugs

SWITCH = "rights.on"
HA_ID = re.compile(r"^[0-9a-fA-F-]{8,64}$")


@dataclass(frozen=True)
class Who:
    uid: int | None = None  # the account this request acts as (None: none)
    admin: bool = False
    external: bool = False
    ha_id: str = ""  # the user of Home Assistant, when the panel names one
    on: bool = False  # rights per person are switched on


NOBODY = Who()


def enabled(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, SWITCH, "") == "1"


def ha_user_id(request: Request) -> str:
    """The id Home Assistant gives the person - only for a request that came through the panel (the Supervisor's gateway and its ingress path, ``base``).
    From outside such a header is anybody's word, and two of them mean that somebody added one: both give ""."""
    if getattr(request.state, "external", False) or not getattr(request.state, "base", ""):
        return ""
    return one_id(request.headers.getlist("x-remote-user-id"))


def one_id(values: list[str]) -> str:
    """The id of the header ``X-Remote-User-Id`` as Home Assistant sends it: exactly one, and it looks like an id."""
    return values[0] if len(values) == 1 and HA_ID.match(values[0]) else ""


def of(conn: sqlite3.Connection, request: Request, user) -> Who:
    """Who this request is. ``user``: the signed-in session (direct access). Writes nothing: an account for a new user of Home Assistant is made by
    ``welcome``."""
    return identify(conn, bool(getattr(request.state, "external", False)), user, ha_user_id(request))


def identify(conn: sqlite3.Connection, external: bool, user, ha_id: str) -> Who:
    """``of`` for what has no request object (the proxy of the plugin services): from outside the signed-in ``user``, from the panel the id."""
    on = enabled(conn)
    if external:
        if user is None:
            return Who(external=True, on=on)
        return Who(uid=user["id"], admin=bool(user["is_admin"]), external=True, on=on)
    first = accounts.admin_id(conn)
    if not on:  # everybody in the panel is an administrator - and reads and saves THEIR OWN settings when an account is linked to them
        mine = hausers.of_account(conn, ha_id) if ha_id else None
        return Who(uid=mine["id"] if mine else first, admin=True)
    if not ha_id and config.dev_mode():  # a developer's machine: there is no Home Assistant that could name anybody
        return Who(uid=first, admin=True, on=True)
    account = hausers.of_account(conn, ha_id)
    if account is None:
        return Who(ha_id=ha_id, on=True)
    return Who(uid=account["id"], admin=bool(account["is_admin"]), ha_id=ha_id, on=True)


def manages(conn: sqlite3.Connection, request: Request) -> bool:
    """May this request see and change OTHER people? An administrator may. While the rights are switched off everybody in the panel counts as one - but not
    for this: who Home Assistant knows as no administrator sees no list of people."""
    person = who(request)
    if not person.admin:
        return False
    if person.external or person.on:
        return True
    ha_id = ha_user_id(request)  # (``who`` names nobody while the switch is off)
    there = hausers.person(conn, ha_id) if ha_id else None
    return there is None or bool(there["admin"])


RESET_DONE = "rights.reset_done"


def reset_from_option(conn: sqlite3.Connection) -> bool:
    """The add-on option ``rights_reset``, looked at when the app starts: everybody is an administrator again and rights per person are off. The way in from
    outside is closed for everybody but the owner of Home Assistant - who was an ordinary user must not become an administrator from outside. It happens
    ONCE: the option can stay on; it counts again only after it was off. True when it happened now."""
    if not config.rights_reset():
        if db.get_setting(conn, RESET_DONE, ""):
            db.set_setting(conn, RESET_DONE, None)
        return False
    if db.get_setting(conn, RESET_DONE, ""):
        return False
    owner = hausers.owner_id(conn)
    conn.execute("UPDATE users SET is_admin = 1, all_cars = COALESCE(all_cars, 'edit')")
    for row in conn.execute("SELECT id, ha_id FROM users").fetchall():
        if not (owner and row["ha_id"] == owner):
            conn.execute("UPDATE users SET outside = 0 WHERE id = ?", (row["id"],))
            accounts.delete_user_sessions(conn, row["id"])
            conn.execute("DELETE FROM push_devices WHERE user_id = ?", (row["id"],))
    db.set_setting(conn, SWITCH, None)
    db.set_setting(conn, hausers.SEEDED, None)
    db.set_setting(conn, RESET_DONE, "1")
    return True


def welcome(request: Request, name: str = "") -> None:
    """The first visit of a user of Home Assistant with rights switched on: ask Home Assistant about them and make their account. Goes over the network and
    writes - it runs beside the event loop, once per person."""
    ha_id = ha_user_id(request)
    if not ha_id:
        return
    with db.tx() as conn:
        if not enabled(conn) or hausers.of_account(conn, ha_id) is not None:
            return
        unknown = hausers.person(conn, ha_id) is None
    if unknown:
        hausers.refresh(max_age=hausers.RETRY_S)
    with db.tx() as conn:
        if hausers.of_account(conn, ha_id) is None:
            hausers.create(conn, ha_id, name)


def who(request: Request) -> Who:
    """What the guard found out about this request (``NOBODY`` when it never ran: nothing is allowed by accident)."""
    return getattr(request.state, "who", NOBODY)


def is_admin(request: Request) -> bool:
    return who(request).admin


# ------------------------------------------------------------------ what a person may do with a car and its areas

LEVELS = ("hidden", "view", "edit")
# the areas of a car, as its functions are switched (modules.py); each installed package adds "pkg:<id>"
AREAS = ("overview", "passport", "trips", "fuel", "service", "tires", "appointments", "costs", "documents", "security", "map")
ALWAYS = ("overview", "passport")  # who sees the car sees these: they can be given to look at or to edit, never be taken away
MODULE_AREA = {
    "overview": "overview",
    "edit": "passport",
    "trips": "trips",
    "counters": "trips",
    "fuel": "fuel",
    "stations": "fuel",
    "service": "service",
    "tasks": "service",
    "parts": "service",
    "mods": "service",
    "tires": "tires",
    "appointments": "appointments",
    "report": "costs",
    "manual": "documents",
    "files": "documents",
    "security": "security",
    "map": "map",
}


@dataclass(frozen=True)
class Grants:
    """What one account was given: ``every`` car (also later ones), single ``cars``, single ``areas`` of a car."""

    every: str = "hidden"
    cars: dict | None = None
    areas: dict | None = None


def grants(conn: sqlite3.Connection, uid: int | None) -> Grants:
    if not uid:
        return Grants(cars={}, areas={})
    row = conn.execute("SELECT all_cars FROM users WHERE id = ?", (uid,)).fetchone()
    return Grants(
        every=row["all_cars"] if row and row["all_cars"] in LEVELS else "hidden",
        cars={r["vehicle_id"]: r["level"] for r in conn.execute("SELECT vehicle_id, level FROM user_cars WHERE user_id = ?", (uid,))},
        areas={
            (r["vehicle_id"], r["area"]): r["level"]
            for r in conn.execute("SELECT vehicle_id, area, level FROM user_areas WHERE user_id = ?", (uid,))
        },
    )


def car_level(given: Grants, vid: int) -> str:
    level = (given.cars or {}).get(vid) or given.every
    return level if level in LEVELS else "hidden"


def area_level(given: Grants, vid: int, area: str) -> str:
    """One area of one car. A car that is not given shows nothing of it. A package (``pkg:<id>``) is to look at unless more was said: what its page sends
    can reach the car."""
    car = car_level(given, vid)
    if car == "hidden":
        return "hidden"
    own = (given.areas or {}).get((vid, area))
    if own not in LEVELS:
        own = "view" if area.startswith("pkg:") else car
    return "view" if own == "hidden" and area in ALWAYS else own


def may(conn: sqlite3.Connection, person: Who, vid: int, area: str, level: str) -> bool:
    if person.admin or not person.on:
        return True
    given = grants(conn, person.uid)
    have = car_level(given, vid) if area == "car" else area_level(given, vid, area)
    return LEVELS.index(have) >= LEVELS.index(level)


# ------------------------------------------------------------------ for handlers that decide more than their route says


def limited(request: Request) -> bool:
    """Rights per person are on and this person is no administrator: what they may not, the handler leaves out."""
    person = who(request)
    return person.on and not person.admin


def personal(request: Request) -> bool:
    """Is a person's choice (design, touch feedback ...) their own? Yes when people are told apart: they sign in over a port, or rights per person are on."""
    return who(request).on or ha.network_port()[1] is not None


def allows(conn: sqlite3.Connection, request: Request, vid: int, area: str, level: str) -> bool:
    return may(conn, who(request), vid, area, level)


def allows_somewhere(conn: sqlite3.Connection, request: Request, area: str, level: str) -> bool:
    """On at least one car (for what is one list for all of them)."""
    return any(allows(conn, request, r["id"], area, level) for r in conn.execute("SELECT id FROM vehicles"))


def may_now(conn: sqlite3.Connection, vid: int, area: str, level: str) -> bool:
    """The same for code that has no request at hand: the person whose request is being answered (True away from any request)."""
    person = _limited()
    return person is None or may(conn, person, vid, area, level)


def account(conn: sqlite3.Connection, uid: int) -> Who:
    """An account away from any request (who gets a notification)."""
    user = accounts.get_user(conn, uid)
    if user is None:
        return Who(on=enabled(conn))
    return Who(uid=uid, admin=bool(user["is_admin"]), on=enabled(conn))


# ------------------------------------------------------------------ for the pages: what is not there for the person who looks

# who the request being answered is (set by the guard); None: no request (the worker, Home Assistant entities) - nothing is left out there
_current: ContextVar[Who | None] = ContextVar("rights_who", default=None)


def use(person: Who) -> None:
    _current.set(person)


def _limited() -> Who | None:
    person = _current.get()
    return person if person is not None and person.on and not person.admin else None


def hidden_modules(conn: sqlite3.Connection, vid: int | None) -> set[str]:
    """The functions of a car that are not there for the person who looks."""
    person = _limited()
    if person is None or not vid:
        return set()
    given = grants(conn, person.uid)
    return {module for module, area in MODULE_AREA.items() if area not in ALWAYS and area_level(given, vid, area) == "hidden"}


def visible_cars(conn: sqlite3.Connection) -> set[int] | None:
    """The cars the person who looks may see; None: every car."""
    person = _limited()
    if person is None:
        return None
    given = grants(conn, person.uid)
    return {r["id"] for r in conn.execute("SELECT id FROM vehicles") if car_level(given, r["id"]) != "hidden"}


def only_visible(conn: sqlite3.Connection, rows: list, key: str = "id") -> list:
    """``rows`` of cars (or of things of a car, ``key`` = their car number) without the cars the person who looks may not see."""
    seen = visible_cars(conn)
    return rows if seen is None else [r for r in rows if r[key] in seen]


def service(conn: sqlite3.Connection, person: Who, vid: int, addon_id: str, method: str) -> bool:
    """May this person use a page of a plugin's own service? Looking needs the right to see the package, sending something the right to write it."""
    level = "view" if method.upper() in ("GET", "HEAD", "OPTIONS") else "edit"
    return may(conn, person, vid, "car", "view") and may(conn, person, vid, f"pkg:{addon_id}", level)


# ------------------------------------------------------------------ the one check in front of every route


class Denied(Exception):
    """``status`` 404: a car the person may not even know about; 403: there, but not allowed."""

    def __init__(self, status: int = 403):
        super().__init__(status)
        self.status = status


def require(request: Request) -> None:
    """Every route of the app passes here (``web.app`` dependency). With rights per person off it changes nothing. On: the route says what it asks for
    (``rights_table.RULES``); a route that is not named there is for administrators only, so that a new one is never open by accident."""
    person = who(request)
    if not person.on or person.admin:
        return
    route = request.scope.get("route")
    method = "GET" if request.method == "HEAD" else request.method
    rule = rights_table.RULES.get((method, getattr(route, "path", "")), "admin")
    if rule in ("public", "token"):
        return
    if person.uid is None or rule == "admin":
        raise Denied()
    if rule == "signed":
        return
    area, _, level = rule.partition(":")
    with db.tx() as conn:
        vid = _car_of(conn, request)
        if vid is None:
            raise Denied(404)
        area = _area(conn, request, vid, area)
        if may(conn, person, vid, "car", "view") and may(conn, person, vid, area, level):
            return
        raise Denied(403 if may(conn, person, vid, "car", "view") else 404)


def _car_of(conn: sqlite3.Connection, request: Request) -> int | None:
    """The car the address names: its number, or the short name in the address of the car's own web app."""
    params = request.path_params
    if params.get("vid") is None and params.get("token"):
        return slugs.id_for(conn, str(params["token"]))
    try:
        return int(params.get("vid"))
    except (TypeError, ValueError):
        return None


def _area(conn: sqlite3.Connection, request: Request, vid: int, area: str) -> str:
    """The area a rule of the table stands for on this request."""
    if area == "entry":  # one route for several lists (fuel, service, tyres ...)
        from .entities import key_of_url

        key = key_of_url(str(request.path_params.get("key") or ""))
        found = "costs" if key == "fixed" else MODULE_AREA.get(key, "")
        if not found:
            raise Denied()
        return found
    if area == "package":
        row = _package(conn, request)
        if row is None or row["vehicle_id"] != vid:
            raise Denied(404)
        return f"pkg:{row['addon_id']}"
    return area


def view_only(conn: sqlite3.Connection, request: Request) -> bool:
    """Is the page being drawn one this person may only look at? Then nothing to enter, change or delete is shown on it (one rule for every page:
    ``body[data-view-only]``). The same table as ``require``, which refuses the sending anyway."""
    person = _limited()
    if person is None:
        return False
    path = getattr(request.scope.get("route"), "path", "")
    if path == "/vehicles":  # (adding, archiving and deleting cars are for administrators)
        return True
    area, _, level = rights_table.RULES.get(("GET", path), "").partition(":")
    if not level or area == "car":
        return False
    vid = _car_of(conn, request)
    try:
        return vid is not None and not may(conn, person, vid, _area(conn, request, vid, area), "edit")
    except Denied:
        return False


def editable_areas(conn: sqlite3.Connection, vid: int | None) -> set[str] | None:
    """The areas of a car the person who looks may write; None: all of them (for buttons that lead to another area than the page's own)."""
    person = _limited()
    if person is None or not vid:
        return None
    given = grants(conn, person.uid)
    return {a for a in AREAS if area_level(given, vid, a) == "edit"}


def limited_now() -> bool:
    """The request being answered comes from a person who is told apart and is no administrator."""
    return _limited() is not None


def hidden_packages(conn: sqlite3.Connection, vid: int, person: Who | None = None) -> set[str]:
    """The installed packages of a car whose pages, tiles and messages are not there for ``person`` (without one: for the person who looks)."""
    person = person or _limited()
    if person is None or person.admin or not person.on:
        return set()
    return {
        area[4:]
        for (car, area), level in grants(conn, person.uid).areas.items()
        if car == vid and level == "hidden" and area.startswith("pkg:")
    }


def editable_packages(conn: sqlite3.Connection, vid: int | None) -> set[str] | None:
    """The installed packages of a car whose buttons the person who looks may press; None: all of them. For buttons that stand on a page of another area
    (*Done* of a reminder on the start page or the fuel page)."""
    person = _limited()
    if person is None or not vid:
        return None
    installed = conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (vid,)).fetchall()
    if not may(conn, person, vid, "car", "view"):
        return set()
    return {r["addon_id"] for r in installed if may(conn, person, vid, f"pkg:{r['addon_id']}", "edit")}


def _package(conn: sqlite3.Connection, request: Request):
    """The installed package a route is about: by its number (``pk``) or by its id (``addon_id``, on the car of the path)."""
    params = request.path_params
    if str(params.get("pk") or "").isdigit():
        return conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (int(params["pk"]),)).fetchone()
    addon = params.get("addon_id")
    if addon:
        return conn.execute(
            "SELECT vehicle_id, addon_id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (params.get("vid"), str(addon))
        ).fetchone()
    return None
