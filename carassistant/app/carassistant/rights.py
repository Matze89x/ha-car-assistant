"""Who is this request, and what may they do - the ONE place that says it.

The switch *rights per person* (``rights.on``) is off unless an administrator turns it on. Off: as it always was - whoever comes through the Home Assistant
panel may do everything, an account that signs in from outside is an administrator or not. On: the panel knows the person too (the user id Home Assistant
names), an account is linked to it, and an account may only do what it was given.

Nobody is ever "the administrator" just because they could not be told apart. The add-on option ``ha_all_admins`` (the emergency switch) makes everybody
who comes through Home Assistant an administrator again - nothing reaches it from outside.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from fastapi import Request

from . import accounts, config, db, hausers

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
    values = request.headers.getlist("x-remote-user-id")
    return values[0] if len(values) == 1 and HA_ID.match(values[0]) else ""


def of(conn: sqlite3.Connection, request: Request, user) -> Who:
    """Who this request is. ``user``: the signed-in session (direct access). Writes nothing: an account for a new user of Home Assistant is made by
    ``welcome``."""
    external = bool(getattr(request.state, "external", False))
    on = enabled(conn)
    if external:
        if user is None:
            return Who(external=True, on=on)
        return Who(uid=user["id"], admin=bool(user["is_admin"]), external=True, on=on)
    first = accounts.admin_id(conn)
    if not on:
        return Who(uid=first, admin=True)
    ha_id = ha_user_id(request)
    if not ha_id and config.dev_mode():  # a developer's machine: there is no Home Assistant that could name anybody
        return Who(uid=first, admin=True, on=True)
    account = hausers.of_account(conn, ha_id)
    if config.ha_all_admins():
        return Who(uid=account["id"] if account else first, admin=True, ha_id=ha_id, on=True)
    if account is None:
        return Who(ha_id=ha_id, on=True)
    return Who(uid=account["id"], admin=bool(account["is_admin"]), ha_id=ha_id, on=True)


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
