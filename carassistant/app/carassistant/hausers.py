"""The users of Home Assistant and the accounts of the app that belong to them.

A person who opens the app through the Home Assistant panel is named by Home Assistant (``X-Remote-User-Id``). With *rights per person* on, that id leads
to ONE account of the app: linked by the id, never by the name. Who administers Home Assistant administers the app - the app asks Home Assistant for its
list of users and keeps the answer (when it cannot be asked, what was said last stays).

An account made here for a user of Home Assistant has no password: there is no way into it from outside.
"""

from __future__ import annotations

import json
import re
import secrets
import sqlite3
import threading
import time

from . import accounts, db, halive

CACHE = "rights.ha_users"  # what Home Assistant said last: [{id, name, username, admin, owner, active}]
FRESH_S = 300  # asked again after this long
RETRY_S = 30  # an id nobody knows asks at once - but not more often than this
_asked = 0.0
_lock = threading.Lock()


def known(conn: sqlite3.Connection) -> list[dict]:
    try:
        held = json.loads(db.get_setting(conn, CACHE, "") or "[]")
    except ValueError:
        return []
    return [u for u in held if isinstance(u, dict) and isinstance(u.get("id"), str)]


def person(conn: sqlite3.Connection, ha_id: str) -> dict | None:
    return next((u for u in known(conn) if u["id"] == ha_id), None)


def refresh(max_age: float = FRESH_S) -> bool:
    """Ask Home Assistant for its users (when the last question is older than ``max_age`` seconds) and take over what changed. Never inside a transaction:
    the question goes over the network. True when a list was taken over."""
    global _asked
    with _lock:
        if time.monotonic() - _asked < max_age and _asked:
            return False
        _asked = time.monotonic()
    found = halive.users()
    # a list without an owner is not the whole truth: it takes nobody's rights away
    if not found or not any(u["owner"] for u in found):
        return False
    with db.tx() as conn:
        apply(conn, found)
    return True


def forget() -> None:
    """Ask again at the next chance (after a restore: the accounts are the ones of the file)."""
    global _asked
    _asked = 0.0


def apply(conn: sqlite3.Connection, found: list[dict]) -> None:
    """Keep the list and bring the linked accounts in line: who was made or unmade an administrator in Home Assistant is that here too; who was deleted or
    switched off there is no administrator any more and cannot sign in from outside."""
    db.set_setting(conn, CACHE, json.dumps(found))
    by_id = {u["id"]: u for u in found}
    for row in conn.execute("SELECT id, ha_id FROM users WHERE ha_id IS NOT NULL").fetchall():
        there = by_id.get(row["ha_id"])
        if there is None or not there["active"]:
            conn.execute("UPDATE users SET ha_admin = 0, outside = 0 WHERE id = ?", (row["id"],))
            accounts.delete_user_sessions(conn, row["id"])
            conn.execute("DELETE FROM push_devices WHERE user_id = ?", (row["id"],))
        else:
            conn.execute("UPDATE users SET ha_admin = ?, ha_name = ? WHERE id = ?", (1 if there["admin"] else 0, there["name"], row["id"]))


def of_account(conn: sqlite3.Connection, ha_id: str):
    """The account that belongs to this user of Home Assistant, or None."""
    row = conn.execute("SELECT id FROM users WHERE ha_id = ?", (ha_id,)).fetchone() if ha_id else None
    return accounts.get_user(conn, row["id"]) if row else None


def _free_username(conn: sqlite3.Connection, name: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip()).strip("-._")[:24]
    if len(base) < 3:
        base = f"ha-{base}" if base else "ha-user"
    if not base[0].isalnum():
        base = "ha" + base
    candidate, n = base, 1
    while conn.execute("SELECT 1 FROM users WHERE lower(username) = lower(?)", (candidate,)).fetchone():
        n += 1
        candidate = f"{base}-{n}"
    return candidate


def create(conn: sqlite3.Connection, ha_id: str, name: str = "") -> int:
    """The account for a user of Home Assistant who comes for the first time: no password, no way from outside, and no car until an administrator gives one."""
    there = person(conn, ha_id) or {}
    shown = (there.get("name") or name or "").strip()[:40]
    cur = conn.execute(
        "INSERT INTO users (username, display_name, is_admin, handle, created_at, ha_id, ha_admin, ha_name, outside) VALUES (?, ?, 0, ?, ?, ?, ?, ?, 0)",
        (
            _free_username(conn, there.get("username") or shown),
            shown or None,
            secrets.token_hex(32),
            accounts._iso(accounts._now()),
            ha_id,
            1 if there.get("admin") else 0,
            shown or None,
        ),
    )
    return int(cur.lastrowid)


def empty(conn: sqlite3.Connection, account) -> bool:
    """An account that never got anything (made at somebody's first visit): it may make way for the account a person really has."""
    if account["has_password"] or account["app_admin"] or account["all_cars"]:
        return False
    return not conn.execute("SELECT 1 FROM user_cars WHERE user_id = ?", (account["id"],)).fetchone()


def free_for(conn: sqlite3.Connection, uid: int) -> list[dict]:
    """The users of Home Assistant this account can be given to."""
    found = []
    for u in known(conn):
        other = of_account(conn, u["id"])
        if other is None or other["id"] == int(uid) or empty(conn, other):
            found.append(u)
    return found


def link(conn: sqlite3.Connection, uid: int, ha_id: str | None) -> None:
    """Give an account to a user of Home Assistant (or take the link away, ``None``). One account per user of Home Assistant: an account that was made for
    this person at their first visit and never got anything goes."""
    user = accounts.get_user(conn, uid)
    if user is None:
        raise accounts.AccountError("acct.no_user")
    if not ha_id:
        if user["ha_admin"] and not user["app_admin"] and not accounts.usable_admins(conn, without=uid):
            raise accounts.AccountError("acct.last_admin")
        conn.execute("UPDATE users SET ha_id = NULL, ha_admin = 0, ha_name = NULL WHERE id = ?", (int(uid),))
        return
    there = person(conn, ha_id)
    if there is None:
        raise accounts.AccountError("acct.no_user")
    other = of_account(conn, ha_id)
    if other is not None and other["id"] != int(uid):
        if not empty(conn, other):
            raise accounts.AccountError("acct.ha_taken")
        conn.execute("DELETE FROM users WHERE id = ?", (other["id"],))
    conn.execute(
        "UPDATE users SET ha_id = ?, ha_admin = ?, ha_name = ? WHERE id = ?", (ha_id, 1 if there["admin"] else 0, there["name"], int(uid))
    )
