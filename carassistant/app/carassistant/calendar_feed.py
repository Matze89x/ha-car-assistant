"""The appointments as a calendar to SUBSCRIBE to (Apple Calendar, Google Calendar, Outlook ...): one secret address, off until an administrator switches it on.

A calendar app cannot sign in to Home Assistant or to this app, so the secret in the address is the only credential - the way other calendars offer a
"secret address in iCal format". Whoever has the address reads the appointments of the cars (with their notes), so it stays off by default, a new address
makes the old one useless, and the secret is kept sealed (vault.py: it travels in the secrets block of a backup, never in the clear). The address is
built from the external address saved under Settings -> System: without it nothing outside can reach the app, and there is nothing to subscribe to.
The feed answers only while the function *Appointments* is on in at least one car, only for the cars that have it on, and only while a user exists (direct access is locked
without one)."""

from __future__ import annotations

import hmac
import secrets
import sqlite3

from . import accounts, config, db, modules, vault

SETTING = "calendar.feed"  # the secret, sealed
PATH = "/calendar"


def token(conn: sqlite3.Connection) -> str:
    """The secret of the address; empty while the calendar is off."""
    return vault.decrypt(db.get_setting(conn, SETTING)) or ""


def enabled(conn: sqlite3.Connection) -> bool:
    return bool(token(conn))


def switch(conn: sqlite3.Connection, on: bool) -> None:
    """On: make a secret if there is none (a switch that is already on keeps its address). Off: the address stops working for good."""
    if not on:
        db.set_setting(conn, SETTING, None)
    elif not enabled(conn):
        renew(conn)


def renew(conn: sqlite3.Connection) -> str:
    """A new secret: every calendar that subscribed with the old address stops getting appointments and has to subscribe again."""
    secret = secrets.token_urlsafe(24)
    db.set_setting(conn, SETTING, vault.encrypt(secret))
    return secret


def valid(conn: sqlite3.Connection, given: str) -> bool:
    """Is ``given`` the secret, and is the calendar offered at all (the function on, a user to sign in)?"""
    secret = token(conn)
    if not secret or not given or not hmac.compare_digest(secret.encode(), given.encode()):
        return False
    return modules.on_for_some_car(conn, "appointments") and accounts.has_users(conn)


def address(conn: sqlite3.Connection, slug: str | None = None) -> str:
    """The address a calendar app subscribes to: all cars, or one car by its name in the address. Empty without the external address or while it is off."""
    secret, base = token(conn), config.external_url()
    if not secret or not base:
        return ""
    return f"{base}{PATH}/{secret}.ics" if slug is None else f"{base}{PATH}/{secret}/{slug}.ics"


def state(conn: sqlite3.Connection) -> dict | None:
    """What the card in Settings -> System shows; ``None`` while the function *Appointments* is off in every car (then there is nothing to offer and no card)."""
    if not modules.on_for_some_car(conn, "appointments"):
        return None
    on = enabled(conn)
    cars = []
    if on:
        for car in conn.execute("SELECT id, name, slug FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE"):
            if car["slug"] and modules.is_enabled(conn, "appointments", car["id"]):
                cars.append({"name": car["name"], "address": address(conn, car["slug"])})
    return {"on": on, "external": bool(config.external_url()), "address": address(conn), "cars": cars}
