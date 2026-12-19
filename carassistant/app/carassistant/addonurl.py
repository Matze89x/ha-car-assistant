"""The addresses of the plugins and integrations of a car: ONE place that says which word belongs to which kind.

A plugin lives under ``/v/<car>/plugins/<id>/...``, an integration under ``/v/<car>/integrations/<id>/...`` (both are installed packages of the same make, but they
are two things for the person: a plugin is a connection to the outside, an integration only describes pages). The older address of a plugin
(``/v/<car>/integrations/<id>/...``) keeps working: ``current_address`` says where to send it. The same for ``/e/`` and ``/m/``."""

from __future__ import annotations

import re
import sqlite3

WORD = {"plugin": "plugins", "integration": "integrations"}
# The first word after /plugins/ or /integrations/ that is a page of its own, not a package: a package must not take one of these as its id
RESERVED = frozenset({"add", "connections", "sources", "traffic", "upload", "files", "new"})
_NUMBER_LINK = re.compile(r"(/v/[^/\"'\s<>?#&\\]+/(?:plugins|integrations)/)(\d+)(?![\w-])")
_NAMED_PATH = re.compile(r"^(/v/(\d+)/(?:plugins|integrations)/)([^/?#]+)(/.*)?$")


def usable(addon_id: object) -> bool:
    """A package id that can stand in an address instead of its number: not all digits (those stay numbers) and not a page of its own."""
    text = str(addon_id or "")
    return bool(text) and not text.isdigit() and text not in RESERVED


def resolve_name(conn: sqlite3.Connection, route: str) -> tuple[str | None, bool]:
    """``/v/<id>/plugins/<package id>/...`` -> the same with the number the routes work with. Returns (path, ok): ``(None, True)`` when there is no name in the
    address (nothing to do), ``(None, False)`` for a name that no package of this car has (a 404), else the path with the number."""
    hit = _NAMED_PATH.match(route)
    if not hit or hit[3].isdigit() or hit[3] in RESERVED:
        return None, True
    row = conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (int(hit[2]), hit[3])).fetchone()
    if row is None:
        return None, False
    return f"{hit[1]}{row['id']}{hit[4] or ''}", True


def pretty(conn: sqlite3.Connection, text: str) -> str:
    """Every address of a package written with its number in ``text`` (a page, a Location header) gets the package id instead:
    ``/v/<car>/plugins/5/logs`` -> ``/v/<car>/plugins/home-assistant/logs``. Packages whose id cannot stand in an address keep the number."""
    numbers = {int(m[2]) for m in _NUMBER_LINK.finditer(text)}
    if not numbers:
        return text
    marks = ",".join("?" * len(numbers))
    names = {
        r["id"]: r["addon_id"]
        for r in conn.execute(f"SELECT id, addon_id FROM vehicle_addons WHERE id IN ({marks})", tuple(numbers))
        if usable(r["addon_id"])
    }
    return _NUMBER_LINK.sub(lambda m: m[1] + names.get(int(m[2]), m[2]), text)


_ADDON_PATH = re.compile(r"^/v/(\d+)/(plugins|integrations)/(\d+)(/.*)?$")
_OLD_SECTION = re.compile(
    r"^/v/(\d+)/(e|records|m)(/.*)?$"
)  # older names: /e/<list> and /records/<list> (now /<list>, one page each) and /m/<package>/<page> (now /pages/<package>/<page>)
_NEW_SECTION = {"e": "", "records": "", "m": "/pages"}
_RENAMED = re.compile(
    r"^/v/(\d+)/(tasks|report|edit)(?![\w-])(.*)$"
)  # the pages that got a clearer name: /tasks -> /maintenance, /report -> /costs, /edit -> /vehicle
_NAME_NOW = {"tasks": "maintenance", "report": "costs", "edit": "vehicle"}


def word(kind: str | None) -> str:
    """``plugins`` for a plugin, ``integrations`` for everything else."""
    return WORD.get(kind or "", "integrations")


def list_path(kind: str | None, car: object) -> str:
    """The list page of a kind (``/v/<car>/plugins``); ``car`` is the slug or the id."""
    return f"/v/{car}/{word(kind)}"


def path(kind: str | None, car: object, pk: object, tail: str = "") -> str:
    """One installed package: ``/v/<car>/<plugins|integrations>/<id><tail>`` (``tail`` starts with ``/``)."""
    return f"/v/{car}/{word(kind)}/{pk}{tail}"


def of(addon: object, car: object, tail: str = "") -> str:
    """The same for a database row / dict of ``vehicle_addons`` (``kind`` and ``id``)."""
    return path(addon["kind"], car, addon["id"], tail)  # type: ignore[index]


def current_address(conn: sqlite3.Connection, route: str, numbered_ok: bool = False) -> str | None:
    """The address as it is written TODAY, for an older one (the car already as a number), or None when it is current: ``/v/<id>/<word>/<pk>/...`` with the right word for the kind, ``/e/...`` and ``/records/...`` -> ``/<list>``, ``/m/...`` -> ``/pages/...``."""
    old = _OLD_SECTION.match(route)
    if old:
        rest = old[3] or ""
        if old[2] == "m" and not rest:  # a bare /m was never a page
            return f"/v/{old[1]}"
        again = current_address(None, f"/v/{old[1]}{rest}") if rest and old[2] != "m" else None  # /e/tasks -> /tasks -> /maintenance
        return again or f"/v/{old[1]}{_NEW_SECTION[old[2]]}{rest}"
    renamed = _RENAMED.match(route)
    if renamed:
        return f"/v/{renamed[1]}/{_NAME_NOW[renamed[2]]}{renamed[3]}"
    hit = _ADDON_PATH.match(route)
    if not hit:
        return None
    row = conn.execute("SELECT kind, addon_id FROM vehicle_addons WHERE id = ? AND vehicle_id = ?", (int(hit[3]), int(hit[1]))).fetchone()
    if row is None:
        return None
    if word(row["kind"]) == hit[2] and (numbered_ok or not usable(row["addon_id"])) and hit[4]:
        return None
    return f"/v/{hit[1]}/{word(row['kind'])}/{row['addon_id'] if usable(row['addon_id']) else hit[3]}{hit[4] or '/info'}"  # (the package alone: its info page)
