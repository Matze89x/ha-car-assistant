"""The *Get started* list on the Home of a car: what is still open, and two ways to learn more.

The list is the person's own to-do list. A row leaves for good the FIRST TIME IT IS OPENED - there is nothing to save or to finish (the owner's wish, 2026-12-04:
"the first call of the link is enough") - or in the moment its step is done, whichever comes first: the odometer reading is in, the first fill-up is in, ... When no
row is left the whole list goes - there is nothing to nag about, and nothing to switch off. The script of the page (``app.js``) tells the server in the moment of
the click - ``POST /v/<car>/start/<key>`` (``web.py``) - and takes the row off the page at once; the server notes it (the setting ``home.start_seen.<car>``, per car,
the one thing the list remembers about itself; it travels with the car backup). The links stay what they were: a page of the car, or a place of the manual. The list
has no line of explanation above it: its rows say what to do, and the user guide says how it works.

* **Kilometerstand** - open until any odometer reading is known (a reading of its own, a fill-up, a service entry, a trip ... :func:`summary.current_odometer`).
* **Vehicle passport** - open until the papers of the car are in: the VIN, the first registration or the HSN / TSN. A scan of the registration certificate fills
  them; a car of a country without HSN / TSN is done with the VIN alone. The row says *scan or complete* only where the scan is installed on the server.
* **First fill-up / service entry** - only for a car that has the page switched on, open until the first entry.
* **Appointment** - only for a car that has the page *Appointments* switched on, open until the first appointment is in (the next inspection, an insurance
  date ...): that page is where the reminders come from.
* **Connect the car** - open until a plugin is installed or live values arrive - and it is no first step any more for a person who keeps the log by hand
  (a fill-up or a service entry is in).

Two rows are always the last ones and only stand while at least one step above is left: the manual of plugin authors (a plugin written by oneself or with an
AI assistant) and the user guide. Both open the website in a new window; they are never "done", so they never keep the list alive - but each of them is opened
away like any other row.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from . import config, connectors, db, rights, summary

PASSPORT_FIELDS = ("vin", "first_reg", "hsn", "tsn")  # what the registration certificate says and its scan fills in


@dataclass(frozen=True)
class Row:
    """One line of the list: a chip (symbol + colour), the key of its text, and where it leads - a page of the car (``path``, after ``/v/<car>``) or a place of the manual
    (``help``, a topic of ``helplinks``; it opens in a new window)."""

    key: str
    label: str
    icon: str
    chip: str
    path: str = ""
    help: str = ""


ODOMETER = Row("odometer", "home.start_odometer", "counter", "c3", "#odometer")
PASSPORT_SCAN = Row("passport", "home.start_passport", "card-text-outline", "c2", "/vehicle")
PASSPORT = Row("passport", "home.start_passport_enter", "card-text-outline", "c2", "/vehicle")
FUEL = Row("fuel", "home.start_fuel", "fuel", "c1", "/fuel#fuel-add")
SERVICE = Row("service", "home.start_service", "wrench", "c4", "/service")
APPOINTMENT = Row("appointment", "home.start_appointment", "calendar", "c3", "/appointments")
CONNECT = Row("connect", "home.start_connect", "puzzle", "c5", "/plugins")
PLUGIN_AI = Row("plugin-ai", "home.start_plugin_ai", "tools", "c6", help="plugin-ai")
GUIDE = Row("guide", "home.start_guide", "book-open-page", "c7", help="user-guide")

# by key: where the address of a row leads (the passport has two texts but one page)
ROWS = {row.key: row for row in (ODOMETER, PASSPORT, FUEL, SERVICE, APPOINTMENT, CONNECT, PLUGIN_AI, GUIDE)}
# the area a person must be able to edit to take a step; connecting the car is for administrators
AREA_OF = {"odometer": "overview", "passport": "passport", "fuel": "fuel", "service": "service", "appointment": "appointments"}
MORE = (PLUGIN_AI, GUIDE)  # the two ways to learn more: they stand under the steps and never keep the list alive


def _has(conn: sqlite3.Connection, table: str, vehicle_id: int) -> bool:
    return conn.execute(f"SELECT 1 FROM {table} WHERE vehicle_id = ? LIMIT 1", (vehicle_id,)).fetchone() is not None


def connected(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """A plugin is installed for the car, or it already gets live values / has a token of the Plugin API."""
    return connectors.has_live_source(conn, vehicle_id) or (
        conn.execute("SELECT 1 FROM vehicle_addons WHERE vehicle_id = ? AND kind = 'plugin' LIMIT 1", (vehicle_id,)).fetchone() is not None
    )


def passport_filled(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    car = conn.execute(f"SELECT {', '.join(PASSPORT_FIELDS)} FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    return car is not None and any((car[f] or "").strip() for f in PASSPORT_FIELDS)


def _seen_key(vehicle_id: int) -> str:
    return f"home.start_seen.{vehicle_id}"  # per car: vehiclebackup.SETTINGS carries it with the car and takes it along when the car is deleted


def seen(conn: sqlite3.Connection, vehicle_id: int) -> set[str]:
    """The keys of the rows that were opened: they never come back (also not when their step is still open)."""
    return {key for key in (db.get_setting(conn, _seen_key(vehicle_id)) or "").split(",") if key}


TRIES = (
    20  # how often a mark is merged again when another request was quicker (a handful of requests at the same moment need a few at most)
)


def mark_seen(conn: sqlite3.Connection, vehicle_id: int, key: str) -> None:
    """A row was opened: it leaves the list for good. Opening it again changes nothing; a key the list does not know is not kept.

    Two rows can be opened in the very same moment - two clicks are two requests, and so are a click and the visit of the page it leads to. Reading the set, adding
    the key and writing it all back lets the request that writes last wipe out the mark of the other (the row then comes back on the next visit), so the new set is
    written only where the old one still stands (``WHERE value = <what was read>``) and, when another request was quicker, read and merged again. A key that is
    there already writes nothing at all."""
    if key not in ROWS or not rights.may_now(conn, vehicle_id, "overview", "edit"):
        return
    name = _seen_key(vehicle_id)
    for _ in range(TRIES):
        old = db.get_setting(conn, name)
        have = {k for k in (old or "").split(",") if k}
        if key in have:
            return
        new = ",".join(sorted(have | {key}))
        config.forget_settings()  # (db.set_setting does the same before it writes)
        if old is None:  # nothing noted yet (no row, or an empty one): written only while that still holds
            changed = conn.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value WHERE settings.value IS NULL OR settings.value = ''",
                (name, new),
            ).rowcount
        else:
            changed = conn.execute("UPDATE settings SET value = ? WHERE key = ? AND value = ?", (new, name, old)).rowcount
        if changed:
            return
    db.set_setting(
        conn, name, ",".join(sorted(seen(conn, vehicle_id) | {key}))
    )  # (never reached in practice: the last word of the last request)


# the page a row leads to -> the row: a VISIT of the page (the tab bar, the More list, a bookmark ...) counts like opening the row (the owner, 2026-12-05: "the rows do not go when I visit the pages")
VISITS = {"edit": "passport", "fuel": "fuel", "service": "service", "appointments": "appointment", "plugins": "connect"}


def visited(conn: sqlite3.Connection, vehicle_id: int, page: str) -> None:
    """The person looked at the page of a row (by whatever way): the row leaves the list for good, like an opened one."""
    if page in VISITS:
        mark_seen(conn, vehicle_id, VISITS[page])


def open_steps(conn: sqlite3.Connection, vehicle_id: int, pages_on: set[str], scan_on: bool) -> list[Row]:
    """The steps of this car that are still open, in the order a person goes through them. ``pages_on`` are the keys of the pages the car has switched on
    (a fill-up, a service entry or an appointment is only asked for where the page is there); ``scan_on``: the scan of the registration certificate is installed."""
    todo: list[Row] = []
    if summary.current_odometer(conn, vehicle_id) is None:
        todo.append(ODOMETER)
    if not passport_filled(conn, vehicle_id):
        todo.append(PASSPORT_SCAN if scan_on else PASSPORT)
    fuel, service = _has(conn, "fuel", vehicle_id), _has(conn, "service", vehicle_id)
    if "fuel" in pages_on and not fuel:
        todo.append(FUEL)
    if "service" in pages_on and not service:
        todo.append(SERVICE)
    if "appointments" in pages_on and not _has(conn, "appointments", vehicle_id):
        todo.append(APPOINTMENT)  # not part of "the log is kept by hand" (below): a date says nothing about how the log is kept
    if not (fuel or service or connected(conn, vehicle_id)):
        todo.append(CONNECT)
    return todo


def _theirs(conn: sqlite3.Connection, vehicle_id: int, row: Row) -> bool:
    """Whether the person who looks can take this step (away from any request: yes)."""
    if row.key == CONNECT.key:
        return rights.admin_now()
    return rights.may_now(conn, vehicle_id, AREA_OF[row.key], "edit")


def rows(conn: sqlite3.Connection, vehicle_id: int, pages_on: set[str], scan_on: bool) -> list[Row]:
    """What the list shows: the open steps that were not opened yet and, under them, the two ways to learn more that were not opened yet - or nothing at all
    when no step is left."""
    opened = seen(conn, vehicle_id)
    todo = [row for row in open_steps(conn, vehicle_id, pages_on, scan_on) if row.key not in opened and _theirs(conn, vehicle_id, row)]
    return [*todo, *(row for row in MORE if row.key not in opened)] if todo else []
