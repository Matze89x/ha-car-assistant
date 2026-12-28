"""The category and the driver of a trip: the two lists a person picks from in the log book (``trip_names``, one for the whole installation) and the driver a
channel reports.

A trip holds a VALUE, not a link to the list: taking an entry off the list changes no trip - it still shows, is exported and counted, and adding it again
brings it back into the choice. For a driver and for a category of one's own the value is the name itself. The list of categories begins with the three the
log book always had (``BUILTIN``): their value on a trip stays the key ``private`` / ``business`` / ``commute`` whatever they are called - the import, the
analysis and MCP depend on it. A row with ``builtin`` set only says that one of them was renamed (``name``; empty = it follows the language of the
installation) or taken off the choice (``off``); without a row nothing was changed. What an import, a plugin or the API writes on a trip may be any text; it
is not put into the lists by itself.

A car may have ONE usual driver and ONE usual category (the stars in the windows of the two lists; settings ``driver_default.<car>`` and
``category_default.<car>``). A new drive of that car gets them when nothing else says who drove or what it was: recorded (the driver: no report of the car says
who), typed (preselected, it can be changed), added by MCP or from a GPX file. A CSV row that names no category gets the usual one too, one without a driver
stays without. The drives there are stay as they are, unless the person says at the time of choosing that all of them are meant (``assign_all``).

A new drive - recorded, imported or typed - is the usual category of its car; without one *private*; with *private* taken off the list the first category that
is left (``default_category``).

The driver a car reports (channel ``driver``) stays as it is for days - a person sets a switch once - and may be changed to the next driver before the drive
is made a trip (ten quiet minutes). So every position keeps who was reported when it was driven (``vehicle_track.driver``, from the short history of changes
in the live row ``driver_log``), and the trip takes the driver of its positions."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from typing import NamedTuple

from . import db, i18n

KINDS = ("category", "driver")  # also the names of the columns of ``trips``
BUILTIN = ("private", "business", "commute")  # the categories the list begins with: their keys are what a trip holds
MAX_NAME = 200  # as long as the purpose of a trip may be
MAX_ENTRIES = 200  # of one list: more is no choice any more
LOG_KEY = "driver_log"  # live row: [[since, name], ...], oldest first
LOG_KEEP = 30
ALIAS_KEY = "driver_alias"  # setting: what a name that was renamed or taken off the list of drivers stands for now ("" = nobody)

Say = Callable[..., str]  # a translator (i18n.translator)


class NameRefused(ValueError):
    """``str(exc)`` is the key of the message."""


class Known(NamedTuple):
    """What an import needs to read a category."""

    own: dict[str, str]  # casefolded name -> the name as the list writes it
    renamed: dict[str, str]  # casefolded new name of a built-in -> its key
    default: str  # what a drive gets that names none (the usual category of the car)
    other: str  # ... and one whose word the app does not know: no usual one of the car


def clean(value: object) -> str:
    """A name as the lists keep it: no control characters, no double blanks, no longer than a purpose."""
    words = ("".join(c for c in w if c.isprintable()) for w in str(value or "").split())
    return " ".join(w for w in words if w)[:MAX_NAME].strip()


def same(a: object, b: object) -> bool:
    """One name for a person, whatever the case (and the blanks)."""
    return clean(a).casefold() == clean(b).casefold()


def _kind(kind: str) -> str:
    if kind not in KINDS:
        raise NameRefused("err.choice")
    return kind


def _rows(conn: sqlite3.Connection, kind: str) -> list[sqlite3.Row]:
    """The names of a person on a list (not the rows that only speak about a built-in category), by name."""
    found = conn.execute("SELECT id, name FROM trip_names WHERE kind = ? AND builtin IS NULL", (_kind(kind),)).fetchall()
    return sorted(found, key=lambda r: (r["name"].casefold(), r["id"]))


def _found(conn: sqlite3.Connection, kind: str, name: str) -> sqlite3.Row | None:
    return next((r for r in _rows(conn, kind) if same(r["name"], name)), None)


# ---------------------------------------------------------------- the built-in categories


def _builtins(conn: sqlite3.Connection) -> dict[str, tuple[str, bool]]:
    """``{key: (new name or "", taken off the choice)}`` for the three, changed or not."""
    changed = {
        r["builtin"]: (r["name"], bool(r["off"]))
        for r in conn.execute("SELECT builtin, name, off FROM trip_names WHERE builtin IS NOT NULL")
    }
    return {key: changed.get(key, ("", False)) for key in BUILTIN}


def _set_builtin(conn: sqlite3.Connection, key: str, name: str, off: bool) -> None:
    conn.execute("DELETE FROM trip_names WHERE builtin = ?", (key,))
    if name or off:  # (else it is as it always was: no row)
        conn.execute("INSERT INTO trip_names(kind, name, builtin, off) VALUES('category', ?, ?, ?)", (name, key, int(off)))


def _words(key: str) -> set[str]:
    """What a built-in is called in any language of the app, casefolded."""
    return {clean(catalog.get("category." + key, "")).casefold() for catalog in i18n.CATALOGS.values()} - {""}


def _names_builtin(state: dict[str, tuple[str, bool]], name: str, say: Say | None = None, but: str | None = None) -> str | None:
    """The built-in (not ``but``) that ``name`` means: its key, its new name, or - as long as nobody has renamed it - what it is called in a language of the
    app (the language may be changed any day, two entries of one name must not come of that)."""
    for key in (k for k in BUILTIN if k != but):
        renamed = state[key][0]
        if same(name, key) or (renamed and same(name, renamed)):
            return key
        if not renamed and (clean(name).casefold() in _words(key) or (say is not None and same(name, say("category." + key)))):
            return key
    return None


def _offered(conn: sqlite3.Connection) -> list[str]:
    """The values of the categories to choose from: the built-ins in their order, then the own ones by name."""
    state = _builtins(conn)
    return [*(key for key in BUILTIN if not state[key][1]), *(r["name"] for r in _rows(conn, "category"))]


def default_category(conn: sqlite3.Connection, vehicle_id: int | None = None) -> str:
    """What a new drive is: the usual category of its car; else private, or - with that taken off the list - the first category left."""
    if vehicle_id is not None and (own := usual(conn, vehicle_id, "category")):
        return own
    offered = _offered(conn)
    return "private" if "private" in offered or not offered else offered[0]


def category_labels(conn: sqlite3.Connection, say: Say) -> dict[str, str]:
    """How the built-ins are called here, taken off the list or not. Every other value of a trip is its own name: ``labels.get(value, value)``."""
    return {key: name or say("category." + key) for key, (name, _off) in _builtins(conn).items()}


def for_import(conn: sqlite3.Connection, vehicle_id: int | None = None) -> Known:
    return Known(
        {r["name"].casefold(): r["name"] for r in _rows(conn, "category")},
        {name.casefold(): key for key, (name, _off) in _builtins(conn).items() if name},
        default_category(conn, vehicle_id),
        default_category(conn),
    )


def category_value(conn: sqlite3.Connection, raw: object) -> str:
    """What was given for the category of a trip as the value a trip holds: a key, a name of one's own (whatever its case) or the new name of a built-in.
    Anything else comes back as it is - the check of the form refuses it."""
    text = str(raw or "").strip()
    if not text or text in BUILTIN:
        return text
    known = for_import(conn)
    folded = clean(text).casefold()
    # (a built-in nobody renamed also by what it is called: list_trips of MCP hands out that name)
    return known.own.get(folded) or known.renamed.get(folded) or _names_builtin(_builtins(conn), text) or text


def trip_form(
    conn: sqlite3.Connection, form: dict, current: str | None = None, vehicle_id: int | None = None
) -> tuple[dict, dict[str, list[str]]]:
    """The posted form of a trip and the choices ``entities.parse_form`` is to accept for it. ``current`` is the category the trip has now: it stays valid
    even when it is off the list, and so does what an untouched field of its page still shows (``was_category``). The three keys are always accepted."""
    kept = [str(v) for v in (current, form.get("was_category")) if v] if current else []  # (a new trip has nothing to keep)
    raw = str(form.get("category") or "").strip()
    value = raw if raw in kept else category_value(conn, raw) or current or default_category(conn, vehicle_id)
    return {**form, "category": value}, {"category": [*BUILTIN, *(r["name"] for r in _rows(conn, "category")), *kept]}


# ---------------------------------------------------------------- the person who is signed in


def _aliases(conn: sqlite3.Connection) -> dict[str, str]:
    try:
        got = json.loads(db.get_setting(conn, ALIAS_KEY) or "{}")
    except ValueError:
        return {}
    return {str(k): str(v) for k, v in got.items()} if isinstance(got, dict) else {}


def _keep_aliases(conn: sqlite3.Connection, aliases: dict[str, str]) -> None:
    kept = dict(list(aliases.items())[-MAX_ENTRIES:])
    db.set_setting(conn, ALIAS_KEY, json.dumps(kept, ensure_ascii=False) if kept else "")


def _moved(conn: sqlite3.Connection, old: str, new: str) -> None:
    """The driver ``old`` is called ``new`` from now on ("": taken off the list) - also for whoever signs in under that name."""
    aliases = {key: new if value and same(value, old) else value for key, value in _aliases(conn).items()}
    aliases.pop(clean(new).casefold(), None)
    aliases[clean(old).casefold()] = new
    _keep_aliases(conn, aliases)


def _wanted_again(conn: sqlite3.Connection, name: str) -> None:
    aliases = _aliases(conn)
    if aliases.pop(clean(name).casefold(), None) is not None:
        _keep_aliases(conn, aliases)


def mine(conn: sqlite3.Connection, me: str) -> str:
    """The driver that stands for the signed-in ``me``: that name - or what somebody who renamed it on the list calls it now, "" once it was taken off."""
    me = clean(me)
    return _aliases(conn).get(me.casefold(), me) if me else ""


# ---------------------------------------------------------------- the log book of one driver


def driven(conn: sqlite3.Connection, vehicle_id: int) -> list[str]:
    """The drivers that stand on trips of this car, by name: what the log book can be narrowed to."""
    return sorted(used(conn, "driver", vehicle_id), key=str.casefold)


def driven_by(conn: sqlite3.Connection, vehicle_id: int, asked: object) -> tuple[str, list[str]]:
    """``(the name, every way the trips of this car write it)``; ``("", [])`` when no trip of the car carries ``asked``."""
    name = clean(asked)
    if not name:
        return "", []
    rows = conn.execute("SELECT DISTINCT driver FROM trips WHERE vehicle_id = ? AND COALESCE(driver, '') <> ''", (vehicle_id,))
    written = [r["driver"] for r in rows if same(r["driver"], name)]
    shown = next((n for n in driven(conn, vehicle_id) if same(n, name)), "")  # (the spelling the choice offers, so it stays selected)
    return (shown, written) if written else ("", [])


# ---------------------------------------------------------------- the lists


def of_users(conn: sqlite3.Connection) -> set[str]:
    """The drivers that are the users of this app (casefolded, called as the list calls them now): they are on the list and cannot be taken off."""
    rows = conn.execute("SELECT username, display_name FROM users").fetchall()
    return {name.casefold() for r in rows if (name := mine(conn, r["display_name"] or r["username"]))}


def fixed(conn: sqlite3.Connection, kind: str) -> list[str]:
    """The entries of a list that stay (as their VALUE)."""
    if _kind(kind) != "driver":
        return []
    users = of_users(conn)
    return [r["name"] for r in _rows(conn, kind) if r["name"].casefold() in users]


def items(conn: sqlite3.Connection, kind: str, say: Say) -> list[tuple[str, str]]:
    """The choice of a list: ``[(value on the trip, what it is called)]``."""
    if _kind(kind) == "driver":
        return [(r["name"], r["name"]) for r in _rows(conn, kind)]
    labels = category_labels(conn, say)
    return [(value, labels.get(value, value)) for value in _offered(conn)]


def context(conn: sqlite3.Connection, say: Say, me: str = "", vehicle_id: int | None = None) -> dict:
    """What the pages of the log book need: the two choices, how the built-ins are called, what a new drive is, ``me``: the name of the person who is
    signed in (their choice on a drive typed by hand) - and the usual driver of the car, who goes before that."""
    return {
        "trip_names": {kind: items(conn, kind, say) for kind in KINDS},
        "fixed_names": {kind: fixed(conn, kind) for kind in KINDS},
        "cat_names": category_labels(conn, say),
        "cat_default": default_category(conn, vehicle_id),
        "driver_me": me,
        "usual": {kind: usual(conn, vehicle_id, kind) if vehicle_id is not None else "" for kind in KINDS},
    }


def options(
    listed: list[tuple[str, str]], value: object, labels: dict[str, str] | None = None, also: str = ""
) -> list[tuple[str, str, bool]]:
    """The choices of the field of a trip: ``[(value, label, chosen)]``. The trip's own value is the chosen one and stays as it is written on the trip -
    also when it is not (or no longer) in the list, so that saving never loses it. ``also``: a name that is offered even if it is not on the list (the
    person who is signed in)."""
    if also and not any(same(v, also) for v, _label in listed):
        listed = [*listed, (also, also)]
    own = str(value or "").strip()
    if not own:
        return [(v, label, False) for v, label in listed]
    if any(same(v, own) for v, _label in listed):
        return [(own, label, True) if same(v, own) else (v, label, False) for v, label in listed]
    return [*((v, label, False) for v, label in listed), (own, (labels or {}).get(own, own), True)]


# ---------------------------------------------------------------- the usual driver and category of a car


def usual_key(kind: str, vehicle_id: int) -> str:
    """The setting of the usual driver / category of a car."""
    return f"driver_default.{vehicle_id}" if _kind(kind) == "driver" else f"category_default.{vehicle_id}"


def usual(conn: sqlite3.Connection, vehicle_id: int, kind: str) -> str:
    """The driver (when nobody else is named) or the category a new drive of this car gets; "" = none chosen, or a category that is off the list."""
    value = clean(db.get_setting(conn, usual_key(kind, vehicle_id)))
    return value if kind == "driver" or not value or value in _offered(conn) else ""


def list_usual(conn: sqlite3.Connection, vehicle_id: int) -> None:
    """After a restore: the usual driver and category are on the lists to choose from, also when the file brought no drives."""
    for kind in KINDS:
        if value := db.get_setting(conn, usual_key(kind, vehicle_id)):
            merge(conn, kind, [value])


def listed(conn: sqlite3.Connection, kind: str, value: object) -> str:
    """An entry of a list, as a drive holds it (a name as the list writes it, the key of a built-in category)."""
    if _kind(kind) == "driver":
        row = _found(conn, kind, str(value))
        found = row["name"] if row else None
    else:
        found = next((v for v in _offered(conn) if same(v, value)), None)
    if found is None:
        raise NameRefused("tn.gone")
    return found


def set_usual(conn: sqlite3.Connection, vehicle_id: int, kind: str, value: object) -> str:
    """Choose the usual driver or category of a car among the entries of the list ("" = none again). Returns the value as a drive holds it."""
    chosen = listed(conn, kind, value) if clean(value) else ""
    db.set_setting(conn, usual_key(kind, vehicle_id), chosen)
    return chosen


def _usual_of_cars(conn: sqlite3.Connection, kind: str) -> list[tuple[int, str]]:
    """``[(car, value)]`` of every car that has one."""
    found = [(car["id"], db.get_setting(conn, usual_key(kind, car["id"]))) for car in conn.execute("SELECT id FROM vehicles").fetchall()]
    return [(vid, value) for vid, value in found if value]


def _usual_moved(conn: sqlite3.Connection, kind: str, old: str, new: str) -> None:
    """The entry ``old`` is called ``new`` from now on ("": off the list): so is the usual one of the cars that had it."""
    for vehicle_id, value in _usual_of_cars(conn, kind):
        if same(value, old):
            db.set_setting(conn, usual_key(kind, vehicle_id), new)


def not_theirs(conn: sqlite3.Connection, vehicle_id: int, kind: str, value: str) -> tuple[int, int]:
    """``(drives of this car that do not carry ``value``, how many of those carry something else)`` - what ``assign_all`` would write."""
    rows = conn.execute(f"SELECT {_kind(kind)} AS v FROM trips WHERE vehicle_id = ?", (vehicle_id,))  # (the column is one of KINDS)
    other = [r["v"] for r in rows if r["v"] != value]
    return len(other), sum(1 for v in other if clean(v) and not same(v, value))


def assign_all(conn: sqlite3.Connection, vehicle_id: int, kind: str, value: str) -> int:
    """EVERY drive of this car gets ``value`` - also one that says something else (the person was asked and said so). A driver written like this counts as set
    by hand: late positions of a drive do not write over it. Returns how many changed."""
    by_hand = ", driver_manual = 1" if _kind(kind) == "driver" else ""
    return conn.execute(
        f"UPDATE trips SET {kind} = ?{by_hand} WHERE vehicle_id = ? AND COALESCE({kind}, '') <> ?", (value, vehicle_id, value)
    ).rowcount


def _insert(conn: sqlite3.Connection, kind: str, name: str) -> None:
    if len(_rows(conn, kind)) >= MAX_ENTRIES:
        raise NameRefused("tn.full")
    conn.execute("INSERT INTO trip_names(kind, name) VALUES(?,?)", (kind, name))


def _on_trips(conn: sqlite3.Connection, name: str, but: str) -> bool:
    """Whether drives carry ``name`` as their category, other than those of the entry ``but`` that is being renamed."""
    return any(same(value, name) and not same(value, but) for value in used(conn, "category"))


def add(conn: sqlite3.Connection, kind: str, name: object, say: Say | None = None) -> str:
    """Put a name on a list and return the value a trip holds for it. A driver that is there already (in any case) stays as written there. A category is
    refused when the name is taken; the name (or key) of a built-in that was taken off brings that one back."""
    _kind(kind)
    name = clean(name)
    if not name:
        raise NameRefused("err.required")
    if kind == "category":
        state = _builtins(conn)
        key = _names_builtin(state, name, say)
        if key and state[key][1]:
            _set_builtin(conn, key, state[key][0], False)
            return key
        if key or _found(conn, kind, name):
            raise NameRefused("tn.taken")
    else:
        _wanted_again(conn, name)
        if row := _found(conn, kind, name):
            return row["name"]
    _insert(conn, kind, name)
    return name


def rename(conn: sqlite3.Connection, kind: str, old: object, new: object, say: Say | None = None) -> tuple[str, int]:
    """Another name for the entry with the value ``old``. A built-in category only gets another label. Every other entry is renamed on the list, on every
    trip of every car that carries it and - a driver - on the positions that wait to become a trip. A category does not take the name that drives still carry
    from a deleted one: the two could never be told apart again. Returns ``(the value now, how many trips changed)``."""
    _kind(kind)
    new = clean(new)
    if not new:
        raise NameRefused("err.required")
    state = _builtins(conn) if kind == "category" else {}
    if kind == "category" and old in BUILTIN:
        key = str(old)
        if state[key][1]:
            raise NameRefused("tn.gone")
        if _names_builtin(state, new, say, but=key) or _found(conn, kind, new):
            raise NameRefused("tn.taken")
        default = say is not None and same(new, say("category." + key))  # (its own word again: it follows the language again)
        if not default and not same(new, state[key][0]) and _on_trips(conn, new, key):
            raise NameRefused("tn.carried")
        _set_builtin(conn, key, "" if default else new, False)
        return key, 0  # (its key stays, and with it the usual one of a car)
    row = _found(conn, kind, str(old or ""))
    if row is None:
        raise NameRefused("tn.gone")
    other = _found(conn, kind, new)
    if (other is not None and other["id"] != row["id"]) or (kind == "category" and _names_builtin(state, new, say)):
        raise NameRefused("tn.taken")
    if kind == "category" and _on_trips(conn, new, row["name"]):
        raise NameRefused("tn.carried")
    conn.execute("UPDATE trip_names SET name = ? WHERE id = ?", (new, row["id"]))
    carried = [  # (the column is one of KINDS, checked by _kind above)
        (new, r["id"])
        for r in conn.execute(f"SELECT id, {kind} AS name FROM trips WHERE {kind} IS NOT NULL AND {kind} <> ''")
        if same(r["name"], row["name"]) and r["name"] != new and not (kind == "category" and r["name"] in BUILTIN)
    ]
    conn.executemany(f"UPDATE trips SET {kind} = ? WHERE id = ?", carried)
    _usual_moved(conn, kind, row["name"], new)
    if kind == "driver":
        _moved(conn, row["name"], new)
        waiting = conn.execute("SELECT DISTINCT driver FROM vehicle_track WHERE driver IS NOT NULL AND trip_id IS NULL").fetchall()
        conn.executemany(
            "UPDATE vehicle_track SET driver = ? WHERE driver = ? AND trip_id IS NULL",
            [(new, r["driver"]) for r in waiting if same(r["driver"], row["name"])],
        )
    return new, len(carried)


def remove(conn: sqlite3.Connection, kind: str, value: object) -> None:
    """Off the list - and nothing else: the trips keep it. The last category stays: a trip always has one."""
    if _kind(kind) == "category":
        offered = _offered(conn)
        if not any(same(v, value) for v in offered):
            return
        if len(offered) <= 1:
            raise NameRefused("tn.last")
        if value in BUILTIN:
            _set_builtin(conn, str(value), _builtins(conn)[str(value)][0], True)
            _usual_moved(conn, kind, str(value), "")
            return
    row = _found(conn, kind, str(value or ""))
    if row:
        if kind == "driver" and row["name"].casefold() in of_users(conn):
            raise NameRefused("tn.fixed")
        conn.execute("DELETE FROM trip_names WHERE id = ?", (row["id"],))
        _usual_moved(conn, kind, row["name"], "")
        if kind == "driver" and same(mine(conn, row["name"]), row["name"]):  # (not a leftover of a rename: that keeps what it stands for)
            _moved(conn, row["name"], "")


BROUGHT = "demo.drivers"  # per car: the names a demo car added to the list of drivers ("Just have a look"); they go when that car goes


def listed_drivers(conn: sqlite3.Connection) -> list[str]:
    return [r["name"] for r in _rows(conn, "driver")]


def brought(conn: sqlite3.Connection, vehicle_id: int) -> list[str]:
    try:
        found = json.loads(db.get_setting(conn, f"{BROUGHT}.{vehicle_id}", "") or "[]")
    except ValueError:
        return []
    return [n for n in found if isinstance(n, str)] if isinstance(found, list) else []


def note_brought(conn: sqlite3.Connection, vehicle_id: int, before: list[str]) -> None:
    """After a demo car was loaded: the names of its drives that were not on the list ``before`` - or that an earlier demo car brought - are remembered as its."""
    known = {n.casefold() for n in before}
    earlier: set[str] = set()
    for row in conn.execute("SELECT key FROM settings WHERE key LIKE ?", (f"{BROUGHT}.%",)).fetchall():
        earlier |= {n.casefold() for n in brought(conn, int(row["key"].rsplit(".", 1)[1]))}
    its = [n for n in used(conn, "driver", vehicle_id) if n.casefold() not in known or n.casefold() in earlier]
    if its:
        db.set_setting(conn, f"{BROUGHT}.{vehicle_id}", json.dumps(its))


def account_gone(conn: sqlite3.Connection, name: str) -> None:
    """An account was deleted or signs in under another name: its old name leaves the list of drivers, unless a trip carries it, a car has it as its usual
    driver or another account is called so (a backup holds no user names)."""
    row = _found(conn, "driver", name) if clean(name) else None
    if (
        row is None
        or row["name"].casefold() in of_users(conn)
        or any(same(n, row["name"]) for n in [*used(conn, "driver"), *(u for _car, u in _usual_of_cars(conn, "driver"))])
    ):
        return
    accounts = conn.execute("SELECT username, display_name FROM users")
    if not any(n and same(n, row["name"]) for account in accounts for n in account):
        conn.execute("DELETE FROM trip_names WHERE id = ?", (row["id"],))


def stored(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    """The lists as they are written down, for the backup of the car ``vehicle_id`` - without the built-ins nobody has touched (a backup must not carry
    words into an installation of another language), and without the name of an account that neither a trip of this car carries nor is its usual driver:
    the file holds no other user names."""
    changed = {key: {"name": name, "off": off} for key, (name, off) in _builtins(conn).items() if name or off}
    lists = {kind: [r["name"] for r in _rows(conn, kind)] for kind in KINDS}
    accounts = {clean(n).casefold() for row in conn.execute("SELECT username, display_name FROM users") for n in row if n}
    its_own = {name.casefold() for name in [*used(conn, "driver", vehicle_id), usual(conn, vehicle_id, "driver")] if name}
    lists["driver"] = [n for n in lists["driver"] if n.casefold() not in accounts or n.casefold() in its_own]
    return {**lists, "builtin": changed}


def merge(conn: sqlite3.Connection, kind: str, found: list[str]) -> None:
    """Names that came with data (a backup) go on the list, as far as it has room; the list of this installation keeps its spelling."""
    have = {r["name"].casefold() for r in _rows(conn, kind)}
    for name in found:
        name = clean(name)
        if not name or name.casefold() in have or len(have) >= MAX_ENTRIES:
            continue
        if kind == "category" and _names_builtin(_builtins(conn), name):
            continue
        conn.execute("INSERT INTO trip_names(kind, name) VALUES(?,?)", (kind, name))
        have.add(name.casefold())


def untouched(conn: sqlite3.Connection) -> bool:
    """Nobody has used the log book here: no category of their own, none of the three changed, and no trip (drivers come with the accounts, they say nothing). Only such an installation takes over what a backup of a car says about the
    built-in categories - anywhere else one car's file would rename or delete them for all the other cars."""
    return not any(conn.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() for table in ("trip_names WHERE kind = 'category'", "trips"))


def merge_builtins(conn: sqlite3.Connection, saved: object) -> None:
    """What a backup says about the built-in categories: their new names and which were taken off the choice (only for an ``untouched`` installation). It
    comes BEFORE the own names of the file: one of those may be what a built-in was called before it was renamed."""
    saved = saved if isinstance(saved, dict) else {}
    state: dict[str, tuple[str, bool]] = {}
    for key in BUILTIN:
        entry = saved.get(key) if isinstance(saved.get(key), dict) else {}
        name = entry.get("name")
        state[key] = (clean(name) if isinstance(name, str) else "", entry.get("off") is True)
    for key, (name, off) in list(state.items()):
        if name and _names_builtin(state, name, but=key):
            name = ""  # (that name means another of the three)
            state[key] = (name, off)
        _set_builtin(conn, key, name, off)


def keep_one(conn: sqlite3.Connection) -> None:
    """A trip always has a category to choose: with nothing left, *private* comes back."""
    if not _offered(conn):
        _set_builtin(conn, "private", _builtins(conn)["private"][0], False)


def used(conn: sqlite3.Connection, kind: str, vehicle_id: int | None = None) -> list[str]:
    """The values on trips, the most used first (of one car or of all)."""
    _kind(kind)
    where, args = ("AND vehicle_id = ?", (vehicle_id,)) if vehicle_id is not None else ("", ())
    rows = conn.execute(f"SELECT {kind} AS name, id FROM trips WHERE {kind} IS NOT NULL AND {kind} <> '' {where} ORDER BY id DESC", args)
    count: Counter[str] = Counter()
    spelled: dict[str, str] = {}
    for r in rows:
        name = clean(r["name"])
        if name:
            count[name.casefold()] += 1
            spelled.setdefault(name.casefold(), name)
    return [spelled[key] for key, _n in count.most_common()]


# ---------------------------------------------------------------- the driver a car reports


def _log(conn: sqlite3.Connection, vehicle_id: int) -> list[list[str]]:
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, LOG_KEY)).fetchone()
    try:
        got = json.loads(row["value"]) if row else []
    except ValueError:
        return []
    return [e for e in got if isinstance(e, list) and len(e) == 2 and all(isinstance(x, str) for x in e)] if isinstance(got, list) else []


def _keep_log(conn: sqlite3.Connection, vehicle_id: int, log: list[list[str]]) -> None:
    log = log[-LOG_KEEP:]
    conn.execute(
        "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
        (vehicle_id, LOG_KEY, json.dumps(log, ensure_ascii=False), log[-1][0]),
    )


def note_driver(conn: sqlite3.Connection, vehicle_id: int, name: str, since: str) -> None:
    """The car says who drives (an empty text: nobody is named). Only a CHANGE is kept, with the moment it was first said."""
    log = _log(conn, vehicle_id)
    if log and log[-1][1] == name:
        return
    if not log and not name:
        return
    if log and datetime.fromisoformat(since) < datetime.fromisoformat(log[-1][0]):
        since = log[-1][0]  # (another entity, set long ago: it counts from the end of the one before)
    _keep_log(conn, vehicle_id, [*log, [since, name]])


def note_history(conn: sqlite3.Connection, vehicle_id: int, said: list[tuple[str, str]]) -> None:
    """What was said while the app could not look (``[(since, name)]``, read from a history) takes its place in time among the changes that are there."""
    log = _log(conn, vehicle_id)
    merged: list[list[str]] = []
    for since, name in sorted([*log, *([since, name] for since, name in said)], key=lambda e: datetime.fromisoformat(e[0])):
        if name != (merged[-1][1] if merged else ""):
            merged.append([since, name])
    if merged and merged != log:
        _keep_log(conn, vehicle_id, merged)


def end_driver(conn: sqlite3.Connection, vehicle_id: int) -> None:
    """Who reported the driver does so no more (its entity was taken away, its plugin switched off): from now on nobody is named. The changes of before stay
    for the positions that were driven then."""
    note_driver(conn, vehicle_id, "", datetime.now(UTC).isoformat(timespec="seconds"))
    conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = 'driver'", (vehicle_id,))


def drivers_at(conn: sqlite3.Connection, vehicle_id: int, times: list[str]) -> list[str | None]:
    """For each time (ISO, with a zone) who was reported then: "" where it was said that nobody is, None where nothing was said at all."""
    log = [(datetime.fromisoformat(since), name) for since, name in _log(conn, vehicle_id)]
    out: list[str | None] = []
    for stamp in times:
        at = datetime.fromisoformat(stamp)
        out.append(next((name for since, name in reversed(log) if since <= at), None))
    return out


def of_positions(conn: sqlite3.Connection, ids: list[int]) -> str | None:
    """The driver of a drive made from these positions: what most of them carry (a switch set a few minutes after setting off still counts for the drive),
    the later one of two that are even. "Nobody" ("") counts like a name: the drive starts where the car stood, and the name of back then must not win
    over it. None when nobody is named, or nothing was said."""
    rows = conn.execute(
        "SELECT driver FROM vehicle_track WHERE id IN (SELECT value FROM json_each(?)) AND driver IS NOT NULL ORDER BY ts, id",
        (json.dumps(ids),),
    ).fetchall()
    if not rows:
        return None
    count = Counter(r["driver"] for r in rows)
    last = {r["driver"]: i for i, r in enumerate(rows)}
    return max(count, key=lambda name: (count[name], last[name])) or None
