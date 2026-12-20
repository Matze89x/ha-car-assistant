"""Preferences of one signed-in user (user-bound level). A missing value means "like the server"."""

from __future__ import annotations

import sqlite3

from . import db

SWEEP_SETTING = "ui.sweep"  # the system's choice for the opening sweep of the start page (off unless switched on)
ZOOM_SETTING = "ui.zoom"  # the system's choice: the one for everybody while nobody signs in, the start for everybody who has not chosen
KEYS = (
    "start_car",
    "haptics",
    "design",
    "page_size",
    "manual_view",
    "nav",  # the navigation app of this person (navproviders.py)
    "sweep",  # "1": the tiles of the start page drive from 0 to their value once when it opens (app.js); "0" / missing: they stand still (the system's choice)
    "zoom",  # "1": this person may zoom the pages with two fingers or a double tap; "0" / missing: the pages stay at 100 % (the system's choice, see zoom_allowed)
)


def zoom_allowed(conn: sqlite3.Connection, user_id: int | None) -> bool:
    """May this person zoom the pages? Their own choice wins, then the system's (``ui.zoom``, the one setting for everyone while nobody signs in); until someone
    allows it the pages stay at 100 %: no pinch, no double tap (``body[data-nozoom]``, the viewport tag, ``embed.js``). Only reads - a page asks this while it is drawn."""
    mine = get(conn, user_id, "zoom")
    return (mine if mine is not None else db.get_setting(conn, ZOOM_SETTING, "0")) == "1"


def sweep_on(conn: sqlite3.Connection, user_id: int | None) -> bool:
    """Does the start page of this person drive its tiles in when it opens? Their own choice wins, then the system's (``ui.sweep``); off until somebody switches it on."""
    mine = get(conn, user_id, "sweep")
    return (mine if mine is not None else db.get_setting(conn, SWEEP_SETTING, "0")) == "1"


def get(conn: sqlite3.Connection, user_id: int | None, key: str) -> str | None:
    if user_id is None or key not in KEYS:
        return None
    row = conn.execute("SELECT value FROM user_prefs WHERE user_id = ? AND key = ?", (user_id, key)).fetchone()
    return row["value"] if row else None


def put(conn: sqlite3.Connection, user_id: int, key: str, value: str | None) -> None:
    if key not in KEYS:
        raise ValueError(key)
    if value in (None, ""):
        conn.execute("DELETE FROM user_prefs WHERE user_id = ? AND key = ?", (user_id, key))
    else:
        conn.execute(
            "INSERT INTO user_prefs(user_id, key, value) VALUES(?,?,?) ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value",
            (user_id, key, value),
        )


def start_vehicle(conn: sqlite3.Connection, user_id: int | None) -> int | None:
    """The car this user wants to land on, if it still exists and is not archived."""
    raw = get(conn, user_id, "start_car")
    if not raw or not raw.isdigit():
        return None
    row = conn.execute("SELECT id FROM vehicles WHERE id = ? AND archived = 0", (int(raw),)).fetchone()
    return row["id"] if row else None
