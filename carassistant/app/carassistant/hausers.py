"""The users of Home Assistant and the accounts of the app that belong to them.

A person who opens the app through the Home Assistant panel is named by Home Assistant (``X-Remote-User-Id``). With *rights per person* on, that id leads
to ONE account of the app: linked by the id, never by the name. Who administers Home Assistant administers the app - the app asks Home Assistant for its
list of users and keeps the answer up to date (when it cannot be asked, what was said last stays) - with the switch off too, so the people are listed
before anybody switches it on.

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

RELINK = "rights.relink_check"  # set by a restore: the links of the file may be the ids of another Home Assistant
CACHE = "rights.ha_users"  # what Home Assistant said last: [{id, name, username, admin, owner, active}]
FRESH_S = 60  # asked again after this long (the background job): a change in Home Assistant shows within a minute or two
IDLE_S = 3600  # ... and this long where nothing hangs on it (``background_age``): every question is a connection Home Assistant writes into its log
OPEN_S = 5  # opening Settings -> User asks at once, but not again for every reload right after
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


def background_age(conn: sqlite3.Connection) -> int:
    """How old the list may get when nobody is looking. Every minute while the rights are on, or while somebody who can be deleted in Home Assistant (not
    its owner) has a way of their own to the app or its messages: a password, a passkey or a registered phone; and while there is no answer yet. Else
    once an hour - the pages and routes about accounts ask at once anyway (web.py, ``PEOPLE_PATHS``)."""
    from . import rights  # (rights.py imports this module)

    if rights.enabled(conn) or not known(conn):  # (no answer yet - Home Assistant may still be starting: ask again soon)
        return FRESH_S
    held = conn.execute(
        "SELECT 1 FROM users u WHERE u.ha_id IS NOT NULL AND u.ha_owner = 0 AND (COALESCE(u.pw_hash, '') <> ''"
        " OR EXISTS (SELECT 1 FROM passkeys p WHERE p.user_id = u.id) OR EXISTS (SELECT 1 FROM push_devices d WHERE d.user_id = u.id))"
    ).fetchone()
    return FRESH_S if held else IDLE_S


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
    """Keep the list and bring the linked accounts in line: the name Home Assistant says, and who its owner is (an administrator here for good); who was
    deleted or switched off there is no administrator any more and cannot sign in from outside. The role itself is the app's: Home Assistant does not
    decide it."""
    text = json.dumps(found)
    if db.get_setting(conn, CACHE, "") != text:  # (asked every minute: only what changed is written)
        db.set_setting(conn, CACHE, text)
    by_id = {u["id"]: u for u in found}
    if db.get_setting(conn, RELINK, ""):
        linked = [r["ha_id"] for r in conn.execute("SELECT ha_id FROM users WHERE ha_id IS NOT NULL")]
        if linked and not any(ha_id in by_id for ha_id in linked):  # nobody of them is known: the accounts stay as they are, only unlinked
            conn.execute("UPDATE users SET is_admin = 1 WHERE ha_owner = 1")
            conn.execute("UPDATE users SET ha_id = NULL, ha_was = NULL, ha_admin = 0, ha_owner = 0, ha_name = NULL")
        db.set_setting(conn, RELINK, None)
    for row in conn.execute("SELECT id, ha_id FROM users WHERE ha_id IS NOT NULL").fetchall():
        there = by_id.get(row["ha_id"])
        if there is None or not there["active"]:
            conn.execute(
                "UPDATE users SET is_admin = 0, ha_admin = 0, ha_owner = 0, outside = 0 WHERE id = ?"
                " AND (is_admin IS NOT 0 OR ha_admin IS NOT 0 OR ha_owner IS NOT 0 OR outside IS NOT 0)",
                (row["id"],),
            )
            accounts.delete_user_sessions(conn, row["id"])
            conn.execute("DELETE FROM push_devices WHERE user_id = ?", (row["id"],))
        else:
            said = (1 if there["admin"] else 0, 1 if there.get("owner") else 0, there["name"])
            conn.execute(
                "UPDATE users SET ha_admin = ?, ha_owner = ?, ha_name = ?"
                " WHERE id = ? AND (ha_admin IS NOT ? OR ha_owner IS NOT ? OR ha_name IS NOT ?)",
                (*said, row["id"], *said),
            )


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
    """The account for a user of Home Assistant who comes for the first time: an ordinary user with no password, no way from outside, and no car until an
    administrator gives one. (The owner of Home Assistant is an administrator all the same.)"""
    there = person(conn, ha_id) or {}
    shown = (there.get("name") or name or "").strip()[:40]
    cur = conn.execute(
        "INSERT INTO users (username, display_name, is_admin, handle, created_at, ha_id, ha_admin, ha_owner, ha_name, outside)"
        " VALUES (?, ?, 0, ?, ?, ?, ?, ?, ?, 0)",
        (
            _free_username(conn, there.get("username") or shown),
            shown or None,
            secrets.token_hex(32),
            accounts._iso(accounts._now()),
            ha_id,
            1 if there.get("admin") else 0,
            1 if there.get("owner") else 0,
            shown or None,
        ),
    )
    return int(cur.lastrowid)


def automatic(conn: sqlite3.Connection, account) -> bool:
    """Nobody ever set this account up (made at a first visit, by the + or by the switch): no password, no passkey, no right for a single car. It may make
    way for the account a person really has (``link``)."""
    if account["has_password"]:
        return False
    uid = account["id"]
    return not conn.execute(
        "SELECT 1 FROM user_cars WHERE user_id = ? UNION ALL SELECT 1 FROM user_areas WHERE user_id = ? UNION ALL SELECT 1 FROM passkeys WHERE user_id = ?",
        (uid, uid, uid),
    ).fetchone()


def unclaimed(conn: sqlite3.Connection, ha_id: str) -> list:
    """The users with a way in (a password or a passkey) that are no person's of Home Assistant - without those that were somebody ELSE's until now."""
    return [
        a for a in accounts.list_users(conn) if not a["ha_id"] and a["ha_was"] in (None, ha_id) and (a["has_password"] or a["passkeys"])
    ]


def sure(conn: sqlite3.Connection, ha_id: str):
    """The unlinked user that can only be this person's: they are the one administrator Home Assistant knows, and there is one such user, an administrator.
    Else None: nothing is guessed, never by a name (they say which it is: ``claim``)."""
    admins = [u["id"] for u in known(conn) if u["active"] and u["admin"]]
    found = unclaimed(conn, ha_id)
    return found[0] if admins == [ha_id] and len(found) == 1 and found[0]["app_admin"] else None


def claim(conn: sqlite3.Connection, uid: int, ha_id: str) -> None:
    """An administrator says "this user is me" with its name and password (``auth_web.give_access``): it becomes theirs. What they had until now goes when
    nobody ever set it up (``link``); else it stays, as a user of nobody. The role goes along."""
    mine = of_account(conn, ha_id)
    if mine is not None and mine["id"] != int(uid) and not automatic(conn, mine):
        conn.execute("UPDATE users SET is_admin = MAX(is_admin, ?) WHERE id = ?", (1 if mine["app_admin"] else 0, int(uid)))
        conn.execute(
            "UPDATE users SET ha_was = ha_id, ha_id = NULL, ha_admin = 0, ha_owner = 0, ha_name = NULL WHERE id = ?", (mine["id"],)
        )
    link(conn, uid, ha_id, by=ha_id, claimed=True)


def free_for(conn: sqlite3.Connection, uid: int, by: str = "") -> list[dict]:
    """The users of Home Assistant this account can be given to. ``by``: who looks - never themselves when they have another account (see ``link``)."""
    found = []
    for u in known(conn):
        other = of_account(conn, u["id"])
        if other is None or other["id"] == int(uid) or (u["id"] != by and automatic(conn, other)):
            found.append(u)
    return found


def _merge(conn: sqlite3.Connection, old, uid: int) -> None:
    """What a person had on a user that goes moves to the one that stays: the role, every car, their own settings and phones."""
    conn.execute(
        "UPDATE users SET is_admin = MAX(is_admin, ?), all_cars = CASE WHEN ? = 'edit' THEN 'edit' ELSE COALESCE(all_cars, ?) END WHERE id = ?",
        (1 if old["app_admin"] else 0, old["all_cars"], old["all_cars"], uid),
    )
    for table in ("user_prefs", "user_notify", "user_notify_vehicle", "notify_energy", "push_devices"):
        conn.execute(f"UPDATE OR IGNORE {table} SET user_id = ? WHERE user_id = ?", (uid, old["id"]))
    accounts.remove_user(conn, old)


def owner_id(conn: sqlite3.Connection) -> str:
    """The id of the owner of Home Assistant ("" = not told)."""
    return next((u["id"] for u in known(conn) if u.get("owner")), "")


def link(conn: sqlite3.Connection, uid: int, ha_id: str | None, by: str = "", claimed: bool = False) -> None:
    """Give an account to a user of Home Assistant (or take the link away, ``None``). ``by``: the user of Home Assistant who does it. One account per user
    of Home Assistant: one that nobody ever set up (``automatic``) goes; its role, settings and phones move to the account that stays. The account of the owner keeps its link,
    and nobody but the owner attaches an account to the owner. An account that passes from one person to another loses every way in from outside - the
    password, the passcode, the passkeys and the sessions were the first person's."""
    user = accounts.get_user(conn, uid)
    if user is None:
        raise accounts.AccountError("acct.no_user")
    if (ha_id or None) == user["ha_id"]:
        return
    if user["ha_owner"]:
        raise accounts.AccountError("acct.owner_fixed")
    if not ha_id:
        if (
            accounts.roles_on(conn)
            and user["is_admin"]
            and not accounts.may_enter(conn, uid)
            and not accounts.usable_admins(conn, without=uid)
        ):
            raise accounts.AccountError("acct.last_admin")
        conn.execute("UPDATE users SET ha_was = ha_id, ha_id = NULL, ha_admin = 0, ha_name = NULL WHERE id = ?", (int(uid),))
        return
    there = person(conn, ha_id)
    if there is None:
        raise accounts.AccountError("acct.no_user")
    if there.get("owner") and by != ha_id:
        raise accounts.AccountError("acct.owner_fixed")
    other = of_account(conn, ha_id)
    if other is not None and other["id"] != int(uid):
        # (nobody moves THEMSELVES from their account onto another one, not even from an empty one: that account's password would sign in as them)
        # (moving THEMSELVES this way only by proving the other account's password, ``claim``: else its password would sign in as them unasked)
        if (ha_id == by and not claimed) or not automatic(conn, other):
            raise accounts.AccountError("acct.ha_taken")
        _merge(conn, other, int(uid))
    if (user["ha_id"] or user["ha_was"]) not in (None, ha_id):  # from one person to another, also when it stood alone in between
        accounts.forget_access(conn, uid)
    conn.execute(
        "UPDATE users SET ha_id = ?, ha_was = NULL, ha_admin = ?, ha_owner = ?, ha_name = ? WHERE id = ?",
        (ha_id, 1 if there["admin"] else 0, 1 if there.get("owner") else 0, there["name"], int(uid)),
    )


SEEDED = "rights.seeded"  # the rights have been switched on before: who came since is an ordinary user


def seed(conn: sqlite3.Connection) -> None:
    """The first time the rights are switched on: everybody who is a user of the app starts as an administrator with every car. An administrator then makes
    ordinary users of those who should be. Who Home Assistant knows but is no user here is left alone: they are an ordinary user without a car when they
    come or are added."""
    if db.get_setting(conn, SEEDED, ""):
        return
    conn.execute("UPDATE users SET is_admin = 1, all_cars = COALESCE(all_cars, 'edit')")
    db.set_setting(conn, SEEDED, "1")
