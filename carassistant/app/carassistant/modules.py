"""UI modules: every feature block of the front end can be switched on or off - PER CAR (the page *Integrations* of a car).

Core modules (overview, vehicle settings) are always on. The disabled set of a car is stored in the ``settings`` table (``modules.off.<car>``);
the data of a disabled module is kept and reappears when the module is enabled again.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from . import db, rights

SETTING = "modules.disabled"  # the OLD list "switched off for all cars" (0.6.1 and before): ``fold_system_level`` moves it into the cars and removes it


@dataclass(frozen=True)
class Module:
    key: str
    scope: str  # "vehicle" (tab inside a vehicle) | "global" (entry in the top navigation)
    path: str  # URL suffix below /v/<id> (vehicle) or absolute path (global)
    core: bool = False


MODULES: tuple[Module, ...] = (
    Module("overview", "vehicle", "", core=True),
    Module("service", "vehicle", "/service"),
    Module("appointments", "vehicle", "/appointments"),
    Module("tasks", "vehicle", "/maintenance"),
    Module("tires", "vehicle", "/tires"),
    Module("mods", "vehicle", "/mods"),
    Module("parts", "vehicle", "/parts"),
    Module("fuel", "vehicle", "/fuel"),
    Module("counters", "vehicle", "/counters"),
    Module("trips", "vehicle", "/trips"),
    Module("security", "vehicle", "/security"),
    Module("report", "vehicle", "/costs"),
    Module("manual", "vehicle", "/manual"),
    Module("files", "vehicle", "/files"),
    Module("edit", "vehicle", "/vehicle", core=True),
    Module("stations", "vehicle", "/stations"),
    Module("map", "vehicle", "/map"),
)
BY_KEY = {m.key: m for m in MODULES}


@dataclass(frozen=True)
class Page:
    key: str  # what a page of a bundle is called: the key of its function, or of a page of its own (fixed, invoices)
    module: str  # the function whose switch it follows
    path: str  # below /v/<id>
    icon: str


# Pages that belong together are ONE entry of the More list with a tab for each page (docs/design.md, 4b: the tab bar). A bundle needs two of its pages
# switched on; with one the page stands alone. The first page of a bundle is where its entry leads.
BUNDLES: tuple[tuple[str, tuple[Page, ...]], ...] = (
    (
        "costs",
        (
            Page("report", "report", "/costs", "chart"),
            Page("fixed", "report", "/fixed", "calendar-clock"),
        ),
    ),
    (
        "service",
        (
            Page("tasks", "tasks", "/maintenance", "tasks"),
            Page("service", "service", "/service", "wrench"),
            Page("parts", "parts", "/parts", "parts"),
            Page("mods", "mods", "/mods", "mods"),
        ),
    ),  # Maintenance first: the entry opens on what is coming, then the book of what was done
    (
        "papers",
        (
            Page("manual", "manual", "/manual", "book-open-page"),
            Page("files", "files", "/files", "folder"),
        ),
    ),  # the manual first: the entry opens on it
)
BUNDLE_OF = {page.key: name for name, pages in BUNDLES for page in pages}
BUNDLE_TITLE = {"costs": "mod.report.name", "service": "bundle.service", "papers": "bundle.papers"}  # the name of an entry of More
BUNDLE_ICON = {
    "costs": "chart",
    "service": "toolbox",
    "papers": "folder",
}  # and its symbol: the group has one of its own (Workshop = the toolbox; its tab Service keeps the wrench)


def entry_path(conn: sqlite3.Connection, vehicle_id: int | None, key: str) -> str:
    """Where the bar item of the page ``key`` leads: the page itself - or, when it belongs to a bundle that has its tabs on, the FIRST tab of the bundle (the item
    stands for the whole group, like its name and symbol: the Workshop opens on its Maintenance, the Documents on the manual)."""
    bundle = BUNDLE_OF.get(key)
    if bundle:
        pages = bundle_pages(conn, vehicle_id, bundle)
        if len(pages) >= 2:
            return pages[0].path
    return BY_KEY[key].path


def bundle_modules(name: str) -> list[str]:
    """The functions behind the pages of a bundle, in the order of its pages (each once)."""
    out: list[str] = []
    for bundle, pages in BUNDLES:
        if bundle == name:
            out += [page.module for page in pages if page.module not in out]
    return out


GROUP_SWITCH = (
    "service",
    "papers",
)  # bundles that are ONE integration with ONE switch for all their functions (the Workshop, the Documents: all or nothing - no switch for a part of it anywhere)
GROUP_DESC = {"service": "bundle.service.desc", "papers": "bundle.papers.desc"}
GROUP_OF = {key: name for name in GROUP_SWITCH for key in bundle_modules(name)}  # function -> the group switch it sits under
FOLLOWS = {
    "counters": "trips"
}  # a function without a switch of its own: it is on exactly while the one it belongs to is on (the km counters are a tab of the Trips)


def chooser(mods: list[Module]) -> list[dict]:
    """``mods`` in the order a chooser lists them, as entries: a plain function, or - for a group with ONE switch - the group, once, where its first
    function stands (``members``: its functions among ``mods``, to tell whether the group is on; a chooser shows ONE row for the group)."""
    out: list[dict] = []
    placed: set[str] = set()
    by_key = {m.key: m for m in mods}
    for m in mods:
        name = GROUP_OF.get(m.key)
        if name is None:
            out.append({"group": None, "m": m})
        elif name not in placed:
            placed.add(name)
            out.append(
                {
                    "group": name,
                    "title_key": BUNDLE_TITLE[name],
                    "desc_key": GROUP_DESC[name],
                    "icon": BUNDLE_ICON[name],
                    "members": [by_key[k] for k in bundle_modules(name) if k in by_key],
                }
            )
    return out


def bundle_pages(conn: sqlite3.Connection, vehicle_id: int | None, name: str) -> list[Page]:
    """The pages of a bundle that are switched on for this car (their function is not hidden)."""
    off = disabled(conn, vehicle_id)
    return [page for bundle, pages in BUNDLES if bundle == name for page in pages if page.module not in off]


# The ORDER of the pages - the STANDARD everywhere (the owner, 2026-11-29): the bar holds the first four (Trips, Security, Map, Fuel or Charging), More lists the rest
# (Workshop, Tyres, Appointments, Costs, Documents - the manual leads). The list of the first-start guide, the editor and the system list of functions, the bar and More
# all follow it; a car shows it until its owner moves a page. The Workshop (``service``), the costs (``report``) and the Documents (``manual``, then ``docs``) stand for
# their groups; the station search is a part of Fuel and the km counters of the Trips: no entry of their own.
DEFAULT_ORDER = ("trips", "security", "map", "fuel", "service", "tires", "appointments", "report", "manual", "files")


def ordered(mods: list[Module]) -> list[Module]:
    """``mods`` in the order of ``DEFAULT_ORDER``; what it does not name (the parts of a group, the like) follows in its own order."""
    rank = {key: i for i, key in enumerate(DEFAULT_ORDER)}
    return sorted(mods, key=lambda m: rank.get(m.key, len(rank)))


# URL -> module key, enforced centrally in the web middleware.
_ROUTES: tuple[tuple[re.Pattern[str], str | None], ...] = (
    (re.compile(r"^/v/\d+/fixed"), "report"),  # the fixed costs are a tab of the cost page: they follow its switch
    (re.compile(r"^/v/\d+/invoices"), "report"),  # so are the invoices
    (re.compile(r"^/v/\d+/fuel/import"), "fuel"),  # the import of fill-ups belongs to the fuel page
    (re.compile(r"^/v/\d+/(service|appointments|tires|mods|parts|fuel|counters)(?![\w-])"), None),  # entity key == module key
    (re.compile(r"^/v/\d+/maintenance(?![\w-])"), "tasks"),  # (the list ``tasks`` is called Maintenance in the address)
    (re.compile(r"^/v/\d+/costs(?![\w-])"), "report"),
    (re.compile(r"^/v/\d+/trips"), "trips"),
    (re.compile(r"^/v/\d+/(files)"), None),
    (re.compile(r"^/v/\d+/(manual)"), None),
    (re.compile(r"^/v/\d+/(security)"), None),
    (re.compile(r"^/v/\d+/(stations)"), None),
    (re.compile(r"^/v/\d+/(map)(?:/|$)"), None),
    (re.compile(r"^(?:/v/\d+)?/calendar\.ics"), "appointments"),
)


def module_for_path(path: str) -> str | None:
    for pattern, fixed in _ROUTES:
        match = pattern.match(path)
        if match:
            return fixed or match.group(1)
    return None


def vehicle_off(conn: sqlite3.Connection, vehicle_id: int | None) -> set[str]:
    """Functions hidden for ONE vehicle (each car can hide what it does not use)."""
    if not vehicle_id:
        return set()
    raw = db.get_setting(conn, f"modules.off.{vehicle_id}", "") or ""
    return _follow({k for k in raw.split(",") if k in BY_KEY and not BY_KEY[k].core})


def _unite(off: set[str]) -> set[str]:
    """The functions of a group with ONE switch (the Workshop) are all on or all off. What an older version stored one by one (the Service on, the rest off)
    is read as: the group is on while ANY of its functions is on."""
    for name in GROUP_SWITCH:
        members = set(bundle_modules(name))
        if members - off:
            off -= members
    return off


def group_is_on(off: set[str], name: str) -> bool:
    """Is the group ``name`` (one with ONE switch) on, given the functions that are off?"""
    return any(key not in off for key in bundle_modules(name))


def _members(key: str) -> list[str]:
    """The functions that go with ``key`` when it is switched: all of its group (the Workshop), or itself and what follows it (the Trips and their km counters)."""
    if key in GROUP_OF:
        return bundle_modules(GROUP_OF[key])
    return [key, *(follower for follower, lead in FOLLOWS.items() if lead == key)]


def _follow(off: set[str]) -> set[str]:
    """A group is on or off as a whole (``GROUP_SWITCH``); a function that follows another (``FOLLOWS``) is on and off with the one it follows. Like a group,
    the pair is read as ON while ANY of the two is on: an older version gave the km counters a switch of their own, and whoever kept the counters for the
    tax year but never switched the Trips on would otherwise lose the counters from every page (their entries are all still there). A switch made today
    always stores both (``_members``), so a stored ``counters`` without ``trips`` can only come from an older version."""
    _unite(off)
    for key, lead in FOLLOWS.items():
        if key not in off:  # on - stored so by an older version, or because the lead is on
            off.discard(lead)
        elif lead not in off:  # stored off while the lead is on: it follows the lead
            off.discard(key)
    return off


def disabled(conn: sqlite3.Connection, vehicle_id: int | None = None) -> set[str]:
    """What is not there on the pages of a car: what the car hides, and what is hidden from the person who looks (rights.py). Nothing without a car: a
    function belongs to a car."""
    return vehicle_off(conn, vehicle_id) | rights.hidden_modules(conn, vehicle_id)


def is_enabled(conn: sqlite3.Connection, key: str, vehicle_id: int | None = None) -> bool:
    return key not in disabled(conn, vehicle_id)


def on_for_some_car(conn: sqlite3.Connection, key: str) -> bool:
    """Does at least one car (not archived) have the function ``key`` on? (What is offered for all cars - a calendar to subscribe to - exists only then.)"""
    return any(is_enabled(conn, key, row["id"]) for row in conn.execute("SELECT id FROM vehicles WHERE archived = 0"))


def fold_system_level(conn: sqlite3.Connection) -> None:
    """Up to 0.6.1 a function could also be switched off for ALL cars at once (a page of its own). That page is gone: every car has its own list. What was
    switched off for all cars is switched off in every car - nothing a person sees changes - and the old list is removed. Safe to run again (nothing left to
    move); a car made later starts with everything on, like every car of the guide."""
    raw = db.get_setting(conn, SETTING, "") or ""
    if not raw:
        return
    system = _follow({k for k in raw.split(",") if k in BY_KEY and not BY_KEY[k].core})
    for row in conn.execute("SELECT id FROM vehicles").fetchall():
        merged = _follow(
            system | vehicle_off(conn, row["id"])
        )  # (each level is read as a whole before the two are put together, as before)
        if merged:
            db.set_setting(conn, f"modules.off.{row['id']}", ",".join(sorted(merged)))
    db.set_setting(conn, SETTING, None)


def set_vehicle_enabled(conn: sqlite3.Connection, vehicle_id: int, key: str, enabled: bool) -> None:
    module = BY_KEY.get(key)
    if module is None or module.core or module.scope != "vehicle":
        raise KeyError(key)
    off = vehicle_off(conn, vehicle_id)
    for member in _members(key):  # (a function of a group is switched with the whole group)
        off.discard(member) if enabled else off.add(member)
    db.set_setting(conn, f"modules.off.{vehicle_id}", ",".join(sorted(_follow(off))))


def set_group_vehicle_enabled(conn: sqlite3.Connection, vehicle_id: int, name: str, enabled: bool) -> None:
    """All the functions of a group with ONE switch (the Workshop) on or off for this vehicle."""
    if name not in GROUP_SWITCH:
        raise KeyError(name)
    set_vehicle_enabled(conn, vehicle_id, bundle_modules(name)[0], enabled)


def vehicle_tabs(conn: sqlite3.Connection, vehicle_id: int | None = None) -> list[Module]:
    off = disabled(conn, vehicle_id)
    return [m for m in MODULES if m.scope == "vehicle" and m.key not in off]


def global_nav(conn: sqlite3.Connection) -> list[Module]:
    return [m for m in MODULES if m.scope == "global"]
