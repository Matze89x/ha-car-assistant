"""Reminders for every person who asked for them: through a Home Assistant ``notify.*`` service (no port set) or as web push (a port is set).

What follows the calendar - the dates (appointments) and the jobs of the plan (maintenance) - is told in STAGES, each of them once for that date or job (the
stage is part of the key): the first message ``lead_days`` before it is due (the person's choice, per car), one on the day itself, and one more when it is
``LATE_DAYS`` late - then never again, however long it stays open (see ``due_stage``). The person's hour of the day (``at_hour``) holds these back until it has
come (the worker's regular check says ``scheduled``). Everything else is announced at most every REPEAT_DAYS days. The low tank / battery message is different:
it is told ONCE when the level falls to the person's threshold - right when the new reading arrives - and again only after the level was back above it by a
margin (see ``energy_decision``)."""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
import time
from datetime import UTC, datetime, timedelta

from . import config, energy, events, ha, i18n, push, regional, repeat, rights, scans, shorttrips, status, summary, units

log = logging.getLogger(__name__)
REPEAT_DAYS = 3

LEAD_CHOICES = (1, 3, 7, 14, 30)  # days before a date or a job is due: what a person can choose for the first message
LEAD_DEFAULT = summary.SOON_DAYS  # no choice = 30 days, what has always counted as "coming"
LATE_DAYS = 7  # a date or a job that is this many days late is told ONE more time - then never again
HOURS = tuple(range(6, 23))  # the hours of the day (6:00 ... 22:00) a person can choose for the dates and jobs of the day
HOUR_DEFAULT = 8
DATE_EVENTS = frozenset(
    {"appointment", "maint_due"}
)  # the messages that follow the calendar and so wait for the person's hour; the rest tells what happens now


def describe(item: summary.Attention, lang: str) -> str:
    t = i18n.translator(lang)
    parts = []
    if item.days_left is not None:
        parts.append(t("notify.overdue_days", n=-item.days_left) if item.days_left < 0 else t("notify.in_days", n=item.days_left))
    if item.km_left is not None:
        parts.append(
            t("notify.overdue_km", n=units.of().dist_str(-item.km_left))
            if item.km_left < 0
            else t("notify.in_km", n=units.of().dist_str(item.km_left))
        )
    return f"{item.title}: {', '.join(parts)}" if parts else item.title


MAX_FAULT_LINES = 6  # new fault codes of ONE scan that get a line each; the rest is counted in one more line
ONCE_DAYS = 3650  # a message that is told once (the key names the occasion): "recently" lasts, for all practical purposes, for ever


def _recently_sent(conn: sqlite3.Connection, key: str, now: datetime, days: int = REPEAT_DAYS) -> bool:
    row = conn.execute("SELECT last_sent FROM notify_state WHERE key = ?", (key,)).fetchone()
    if not row:
        return False
    try:
        return now - datetime.fromisoformat(row["last_sent"]) < timedelta(days=days)
    except ValueError:
        return False


def forget_car(conn: sqlite3.Connection, vehicle_id: int) -> None:
    """What was already told about ONE car goes with it: the next car may be given the same number and would not be told. A key is ``<who>:<kind>:<car>...``
    (``who``: ``ha`` or ``u<person>``); the kind ``upd`` names a package, no car."""
    gone = []
    for row in conn.execute("SELECT key FROM notify_state"):
        parts = row["key"].split(":")
        if len(parts) > 2 and parts[1] != "upd" and parts[2] == str(vehicle_id):
            gone.append((row["key"],))
    conn.executemany("DELETE FROM notify_state WHERE key = ?", gone)


EVENTS = (
    "maint_due",
    "appointment",
    "reminder",
    "plan",
    "short_trips",
    "car_message",
    "open_closure",
    "alarm",
    "low_energy",
    "low_energy2",
    "tyre_pressure",
    "trip_end",
    "refuel",
)  # what a user can ask to be told about, for every car on its own
GENERAL = ("addon_update",)  # ... and what is not about one car (for administrators, with rights per person)
EVENT_AREA = {  # which area of a car a message is about (rights.py); what is not named: the car's start page
    "maint_due": "service",
    "appointment": "appointments",
    "short_trips": "trips",
    "trip_end": "trips",
    "car_message": "security",
    "open_closure": "security",
    "alarm": "security",
    "low_energy": "fuel",
    "low_energy2": "fuel",
    "refuel": "fuel",
    "tyre_pressure": "tires",
}
DEFAULT_EVENTS = ("alarm",)  # what a person has before any choice of their own: on by default
# what a drive or a refuel may have brought up, told right away and in ONE message (the worker): the question of a plan ("was it added?") is about the refuel
AT_ONCE = frozenset({"trip_end", "refuel", "car_message", "plan"})


def _readable_place(place: str | None) -> str:
    """A place for a message: a name, never a raw pair of coordinates (a place the offline list could not name is left out)."""
    text = (place or "").strip()
    return "" if re.fullmatch(r"-?\d+(\.\d+)?\s*[,;]\s*-?\d+(\.\d+)?", text) else text


def push_mode() -> bool:
    """With a port set people sign in and get web push; without one the Home Assistant notify service is the way."""
    return (ha.network_port() or (None, None))[1] is not None


def clean_service(raw: str) -> str:
    """A Home Assistant notify service name: ``mobile_app_phone`` (a leading ``notify.`` is dropped)."""
    name = (raw or "").strip().removeprefix("notify.")
    return name if re.fullmatch(r"[a-z0-9_]{1,80}", name) else ""


def _events_of(raw: str | None) -> list[str]:
    try:
        return [e for e in json.loads(raw or "[]") if e in EVENTS]
    except ValueError:
        return []


def _general_of(raw: str | None) -> list[str]:
    try:
        return [e for e in json.loads(raw or "[]") if e in GENERAL]
    except ValueError:
        return []


def prefs(conn: sqlite3.Connection, user_id: int, vehicle_id: int | None = None) -> dict:
    """The person's service and the events wanted - for one car when given (its own row, else the choice for new cars). Without a line of their own (a phone
    signed up, the matrix never touched) they have what the page shows as on (``DEFAULT_EVENTS``)."""
    row = conn.execute("SELECT service, events FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    events = _events_of(row["events"]) if row else list(DEFAULT_EVENTS)
    if vehicle_id is not None:
        own = conn.execute("SELECT events FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle_id)).fetchone()
        if own:
            events = _events_of(own["events"])
        # rights per person: what the person may not see of this car is not told to them either
        person = rights.account(conn, user_id)
        events = [e for e in events if rights.may(conn, person, vehicle_id, EVENT_AREA.get(e, "overview"), "view")]
    return {"service": row["service"] if row else "", "events": events, "enabled": True}


def offered_events(conn: sqlite3.Connection, vehicle) -> set[str]:
    """What THIS car can really tell: judged by what its plugins and entities delivered (the live values, the track) - a car that never reported tyre
    pressures is not offered the tyre message, one without door data not the open-door message. What the person enters themselves (maintenance,
    appointments) is always offered; reminders only while an integration with reminders runs. The choice for new cars offers everything."""
    from . import reminders

    vid = vehicle["id"]
    live = status.rows(conn, vid)

    def has(*keys: str) -> bool:
        return any(k in live for k in keys)

    out = {"maint_due", "appointment"}
    if has("warnings") or conn.execute("SELECT 1 FROM vehicle_scans WHERE vehicle_id = ? LIMIT 1", (vid,)).fetchone():
        out.add("car_message")  # what the car says: its messages, and the new codes of a diagnostic scan
    if has("doors", "windows"):
        out.add("open_closure")
    if has("alarm_state"):
        out.add("alarm")  # the car's alarm system reports (armed, disarmed, triggered, off)
    both = energy.kinds(vehicle)
    if len(both) == 2:  # two energies: each has its own message and is offered by its own reading (the range belongs to the first)
        first_keys = ("battery_pct",) if both[0]["electric"] else ("fuel_level", "fuel_amount")
        second_keys = ("battery_pct",) if both[1]["electric"] else ("fuel_level", "fuel_amount")
        if has(*first_keys, "range_km"):
            out.add("low_energy")
        if has(*second_keys):
            out.add("low_energy2")
    elif has("fuel_level", "battery_pct", "fuel_amount", "range_km"):
        out.add("low_energy")
    if has("tyre_pressure_bar"):
        out.add("tyre_pressure")
    if has("fuel_level", "battery_pct", "charging"):
        out.add("refuel")  # a fill-up or a charge is noticed from the level
    if (
        has("position")
        or conn.execute("SELECT 1 FROM trips WHERE vehicle_id = ? AND source != 'manual' LIMIT 1", (vid,)).fetchone()
        or conn.execute("SELECT 1 FROM vehicle_track WHERE vehicle_id = ? LIMIT 1", (vid,)).fetchone()
    ):
        out.add("trip_end")
    if energy.locked(vehicle) and energy.on_diesel(vehicle):
        out.add(
            "short_trips"
        )  # a decided diesel can be told when it is only driven short distances (shorttrips.py); an open car is not offered anything on a guess
    rules = reminders.running(conn, vid)
    if any(not r.get("editable") for r in rules):
        out.add("reminder")
    if any(r.get("editable") for r in rules):
        out.add("plan")  # a plan you make yourself (the additive plan) has a message of its own, with its own range
    return out


def matrix(conn: sqlite3.Connection, user_id: int) -> dict:
    """What the person gets, for the settings page: the choice for ``default`` (new cars), every car of the installation with its events and its
    low tank / battery threshold, and the general events. Cars come and go by themselves: a new car starts with the choice for new cars, a removed
    one disappears. Distances are given in the units of the system."""
    row = conn.execute(
        "SELECT events, general, energy_pct, energy_km, plan_km, lead_days, at_hour FROM user_notify WHERE user_id = ?", (user_id,)
    ).fetchone()
    default = set(_events_of(row["events"])) if row else set(DEFAULT_EVENTS)

    def shown(km):
        return None if km is None else round(units.of().d(km))

    default_choice = _energy_choice(row["energy_pct"] if row else None, row["energy_km"] if row else None, shown)
    cars = []
    for v in rights.only_visible(conn, conn.execute("SELECT * FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall()):
        own = conn.execute(
            "SELECT events, energy_pct, energy_km, plan_km, energy2_pct, lead_days FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?",
            (user_id, v["id"]),
        ).fetchone()
        base = own if own else row
        lv = energy.levels(v)
        offered = offered_events(conn, v)
        cars.append(
            {
                "id": v["id"],
                "name": v["name"],
                "events": set(_events_of(own["events"])) if own else set(default),
                "offered": offered,
                **_energy_choice(base["energy_pct"] if base else None, base["energy_km"] if base else None, shown),
                **_second_choice(v, own),
                "pct_ph": lv["warn_pct"],  # what an empty field means: the yellow level of the car
                "km_ph": shown(lv["warn_km"]) or "",
                "plan_km": shown(base["plan_km"]) if base and base["plan_km"] is not None else None,
                "plan_km_ph": shown(_plan_range(conn, v["id"]))
                if "plan" in offered
                else "",  # what an empty field means: the range the plan shows under
                "lead": _lead_of(base["lead_days"] if base else None)
                or LEAD_DEFAULT,  # days before a date or a job is due: the first message
            }
        )
    return {
        "default": default,
        "cars": cars,
        "general": set(_general_of(row["general"])) if row else set(),
        "energy_mode": default_choice["mode"],
        "energy_pct": default_choice["energy_pct"],
        "energy_km": default_choice["energy_km"],
        "pct_ph": energy.DEFAULT_WARN_PCT,
        "plan_km": shown(row["plan_km"]) if row and row["plan_km"] is not None else None,
        "lead": _lead_of(row["lead_days"] if row else None) or LEAD_DEFAULT,  # ... for the cars added later
        "leads": LEAD_CHOICES,
        "hour": at_hour(conn, user_id),  # the hour of the day the dates and jobs are told (one for the person)
        "hours": HOURS,
    }


def _plan_range(conn: sqlite3.Connection, vehicle_id: int) -> float | None:
    """The range (km) the refuel plan of this car shows under; None when it has no plan you make yourself."""
    from . import reminders

    for r in reminders.status(conn, vehicle_id):
        plan = r.get("plan")
        if plan and plan.get("editable"):
            return plan["range_km"]
    return None


def plan_threshold(conn: sqlite3.Connection, user_id: int, vehicle) -> int | None:
    """The range (km) under which one person wants the message of a refuel plan: their own value for this car, else the choice for new cars. None = the
    range the plan itself shows under; 0 = as soon as the additive is next, whatever the range."""
    row = conn.execute("SELECT plan_km FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle["id"])).fetchone()
    if row is None:  # a car that came later: the choice for new cars
        row = conn.execute("SELECT plan_km FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    return row["plan_km"] if row and row["plan_km"] is not None else None


def _lead_of(raw) -> int | None:
    """A lead time of the form or of the database: one of ``LEAD_CHOICES``; anything else is no choice (None = the usual)."""
    try:
        value = int(str(raw).strip())
    except ValueError:
        return None
    return value if value in LEAD_CHOICES else None


def _hour_of(raw) -> int | None:
    """An hour of the day of the form or of the database: one of ``HOURS``; anything else is no choice (None = the usual)."""
    try:
        value = int(str(raw).strip())
    except ValueError:
        return None
    return value if value in HOURS else None


def lead_days(conn: sqlite3.Connection, user_id: int | None, vehicle_id: int) -> int:
    """How many days before a date or a job is due one person wants the first message for this car: their own choice, else the choice for new cars, else the
    usual 30. The sensor of Home Assistant (no person) has the usual."""
    if user_id is None:
        return LEAD_DEFAULT
    row = conn.execute("SELECT lead_days FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle_id)).fetchone()
    if row is None:  # a car that came later: the choice for new cars
        row = conn.execute("SELECT lead_days FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    return _lead_of(row["lead_days"] if row else None) or LEAD_DEFAULT


def at_hour(conn: sqlite3.Connection, user_id: int) -> int:
    """The hour of the day (in the zone of the system) from which one person is told the dates and jobs of the day."""
    row = conn.execute("SELECT at_hour FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    chosen = _hour_of(row["at_hour"] if row else None)
    return HOUR_DEFAULT if chosen is None else chosen


def due_stage(days: float | None, lead: int) -> str:
    """Where a date or a job stands: ``"soon"`` (the lead time has begun), ``"day"`` (due today, or late for less than ``LATE_DAYS``), ``"overdue"`` (late for
    ``LATE_DAYS`` or more) - ``""`` = not yet. ``days`` are the days until it is due (negative = late). A stage is told once for each OCCASION (a date and the
    reading of a job; see ``_lines_for``): what is long overdue is told one more time and then left alone. Only the stage it is in now counts, so a thing that
    is first seen late is told once, not three times."""
    if days is None:
        return ""
    if days <= -LATE_DAYS:
        return "overdue"
    if days <= 0:
        return "day"
    return "soon" if days <= lead else ""


def _days_until(item: summary.Attention, pace: float | None) -> float | None:
    """The days until a date or a job is due - for a job in kilometres the days those kilometres take at the pace of the car, as the tile Workshop counts them
    (negative = late)."""
    reach = summary.days_to_limit(item.days_left, item.km_left, pace)
    return reach[0] if reach else None


def _comes_again_within(conn: sqlite3.Connection, appointment_id: int | None, days: int) -> bool:
    """A repeating date whose next one is never further away than ``days``: a message that early would only say what the last one said (a car wash every
    Saturday is told on the day, not a week ahead)."""
    row = conn.execute("SELECT repeat_unit, repeat_every FROM appointments WHERE id = ?", (appointment_id,)).fetchone()
    period = repeat.period_days(row["repeat_unit"], row["repeat_every"] or 1) if row and row["repeat_unit"] else None
    return period is not None and period <= days


def _second_choice(vehicle, own) -> dict:
    """What the matrix needs to word and fill the message about the SECOND energy of a car with two: which energies they are (the words say *battery* or *tank*)
    and the level the person wants it at (None = the car's yellow level of the second energy, 0 = not used)."""
    both = energy.kinds(vehicle)
    return {
        "two": len(both) == 2,
        "first_electric": both[0]["electric"],
        "second_electric": len(both) == 2 and both[1]["electric"],
        "energy2_pct": own["energy2_pct"]
        if own
        else None,  # (0 = not used stays a 0 in the field: the form posts what it shows on every change)
        "pct2_ph": energy.levels2(vehicle)["warn_pct"],  # what an empty field means
    }


def _energy_choice(pct, km, shown) -> dict:
    """What the matrix shows for a threshold: ONE way to be told - ``mode`` ``pct`` (the level) or ``km`` (the range) - and its value. 0 stands for
    a way that is not used; a person who once had both (an earlier version) sees the level."""
    if not pct and km:
        return {"mode": "km", "energy_pct": None, "energy_km": shown(km)}
    return {"mode": "pct", "energy_pct": pct or None, "energy_km": None}


def _threshold(raw, high: int, base_from=None) -> int | None:
    """A threshold typed into the matrix: empty or not a number = follow the car's own yellow level (NULL); 0 = not used; the rest is held to ``high``."""
    raw = (raw or "").strip()
    if not raw.isdigit():
        return None
    number = int(raw)
    if base_from is not None:
        number = round(base_from(number))
    return min(number, high)


def _energy_form(form, key: str) -> tuple[int | None, int | None]:
    """The threshold of the form for one car (or ``new``): ``em_<key>`` says which way is used - ``pct`` (the level, ``ep_<key>``) or ``km`` (the range,
    ``ek_<key>``) - and the way that is not chosen is stored as 0 (not used). An empty level follows the yellow level of the car; a range chosen but
    left empty falls back to that, too."""
    pct = _threshold(form.get(f"ep_{key}"), 99)
    km = _threshold(form.get(f"ek_{key}"), 3000, units.of().from_d)
    if form.get(f"em_{key}") == "km" and km:
        return 0, km
    return pct, 0


PLAN_KM_MAX = 5000


def _plan_form(form, key: str) -> int | None:
    """The range of the form for the message of a refuel plan (``pk_<key>``, in the units shown): empty = the range of the plan itself (NULL), 0 = as soon as
    the additive is next, else that range in km."""
    return _threshold(form.get(f"pk_{key}"), PLAN_KM_MAX, units.of().from_d)


def save_matrix(conn: sqlite3.Connection, user_id: int, form) -> None:
    """The whole matrix from one form: ``ev_new`` (the choice for new cars), ``ev_<car id>`` per car (and ``keep_<car id>``: chosen, but with no switch on the
    page yet), ``gen`` (general events), and the low tank / battery threshold per car (``em_`` / ``ep_`` / ``ek_<car id>``, ``new`` for new cars; see ``_energy_form``), the days before a date or a job is due
    (``lead_<car id>``, ``lead_new``) and the hour of the day it is told (``at_hour``) - only when the form carries them."""
    conn.execute("INSERT OR IGNORE INTO user_notify(user_id, service, events) VALUES(?, '', '[]')", (user_id,))
    default = [e for e in EVENTS if e in form.getlist("ev_new")]
    general = [e for e in GENERAL if e in form.getlist("gen")]
    conn.execute("UPDATE user_notify SET events = ?, general = ? WHERE user_id = ?", (json.dumps(default), json.dumps(general), user_id))
    if "em_new" in form or "ep_new" in form or "ek_new" in form:
        conn.execute("UPDATE user_notify SET energy_pct = ?, energy_km = ? WHERE user_id = ?", (*_energy_form(form, "new"), user_id))
    if "pk_new" in form:
        conn.execute("UPDATE user_notify SET plan_km = ? WHERE user_id = ?", (_plan_form(form, "new"), user_id))
    if "lead_new" in form:  # days before a date or a job is due, for the cars added later (anything but one of the choices = the usual)
        conn.execute("UPDATE user_notify SET lead_days = ? WHERE user_id = ?", (_lead_of(form.get("lead_new")), user_id))
    if "at_hour" in form:  # the hour of the day the dates and jobs are told (one for the person)
        conn.execute("UPDATE user_notify SET at_hour = ? WHERE user_id = ?", (_hour_of(form.get("at_hour")), user_id))
    for v in rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0").fetchall()):
        ticked = {*form.getlist(f"ev_{v['id']}"), *form.getlist(f"keep_{v['id']}")}
        chosen = [e for e in EVENTS if e in ticked]
        conn.execute(
            "INSERT INTO user_notify_vehicle(user_id, vehicle_id, events, enabled) VALUES(?,?,?,1) "
            "ON CONFLICT(user_id, vehicle_id) DO UPDATE SET events = excluded.events, enabled = 1",
            (user_id, v["id"], json.dumps(chosen)),
        )
        if any(f"{k}_{v['id']}" in form for k in ("em", "ep", "ek")):
            conn.execute(
                "UPDATE user_notify_vehicle SET energy_pct = ?, energy_km = ? WHERE user_id = ? AND vehicle_id = ?",
                (*_energy_form(form, str(v["id"])), user_id, v["id"]),
            )
        if f"pk_{v['id']}" in form:
            conn.execute(
                "UPDATE user_notify_vehicle SET plan_km = ? WHERE user_id = ? AND vehicle_id = ?",
                (_plan_form(form, str(v["id"])), user_id, v["id"]),
            )
        if f"lead_{v['id']}" in form:  # days before a date or a job is due: the first message of this car
            conn.execute(
                "UPDATE user_notify_vehicle SET lead_days = ? WHERE user_id = ? AND vehicle_id = ?",
                (_lead_of(form.get(f"lead_{v['id']}")), user_id, v["id"]),
            )
        if f"e2p_{v['id']}" in form:  # the level of the message about the second energy: empty = the car's yellow level, 0 = not used
            conn.execute(
                "UPDATE user_notify_vehicle SET energy2_pct = ? WHERE user_id = ? AND vehicle_id = ?",
                (_threshold(form.get(f"e2p_{v['id']}"), 99), user_id, v["id"]),
            )


def save_service(conn: sqlite3.Connection, user_id: int, service: str) -> None:
    """Only the way to be told (the Home Assistant notify service); the events chosen stay as they are. A person without a line yet starts with what the page
    shows as on (``DEFAULT_EVENTS``)."""
    conn.execute(
        "INSERT INTO user_notify(user_id, service, events) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET service = excluded.service",
        (user_id, clean_service(service), json.dumps(DEFAULT_EVENTS)),
    )


def save_urgent(conn: sqlite3.Connection, user_id: int, urgent: bool) -> None:
    """Whether this person's messages go out as urgent (web push). A person without a line yet keeps what the page shows as on (``DEFAULT_EVENTS``)."""
    conn.execute(
        "INSERT INTO user_notify(user_id, service, events, urgent) VALUES(?, '', ?, ?) ON CONFLICT(user_id) DO UPDATE SET urgent = excluded.urgent",
        (user_id, json.dumps(DEFAULT_EVENTS), int(urgent)),
    )


def is_urgent(conn: sqlite3.Connection, user_id: int) -> bool:
    row = conn.execute("SELECT urgent FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    return bool(row and row["urgent"])


def send(conn: sqlite3.Connection, title: str, message: str, service: str, url: str = "") -> tuple[bool, str]:
    if not service:
        return False, "no notify service configured"
    payload: dict = {"title": title, "message": message}
    target = url or config.external_url()
    if target:
        payload["data"] = {"url": target, "clickAction": target}
    ok, error = ha.call_service("notify", service, payload)
    return ok, error


# where a message leads when it is about just one thing (below /v/<car>); everything else opens the car's overview
PAGE_OF = {
    "maint_due": "/maintenance",
    "appointment": "/appointments",
    "tyre_pressure": "/tires",
    "trip_end": "/trips",
    "refuel": "/fuel",
    "car_message": "/security",
    "open_closure": "/security",
    "alarm": "/security",
}


def link_path(vehicle, pages: set[str]) -> str:
    """The path a notification opens, below the app's own address: the page of that one topic (a refuel to complete leads right to its card, a trip
    to its page), or the car's overview when the message is about several. A web push uses this path as it is - it is always the app's own address,
    whatever address was saved - so a tap never lands on a page that is not there."""
    only = next(iter(pages)) if len(pages) == 1 else ""
    return f"/v/{vehicle['slug'] or vehicle['id']}{only}"


def link_for(vehicle, pages: set[str]) -> str:
    """The same as a full address with the saved external address in front (the Home Assistant app needs one); empty without a saved address."""
    base = (config.external_url() or "").rstrip("/")
    return f"{base}{link_path(vehicle, pages)}" if base else ""


def _lines_for(
    conn: sqlite3.Connection, vehicle, events: set[str], now: datetime, user_key: str, t, user_id: int | None = None, at_once: bool = False
) -> tuple[list[str], list[str], set[str]]:
    """The lines one user gets for one vehicle (only what they asked for and was not told in the last days), the keys to remember
    and the pages the lines are about. ``user_id`` is the person (their own range for a refuel plan and their own lead time for dates and jobs); the sensor of
    Home Assistant has none. A date or a job is told in stages, each once (``due_stage``). ``at_once``: the message right after a drive or a refuel
    (:data:`AT_ONCE`) - what a plan wants *ready* waits for the regular check then, the range may still be the one from before the fill."""
    from . import mqtt_ha, reminders

    lines, keys, pages = [], [], set()
    questions: list[
        str
    ] = []  # "was it added?": about the refuel, so it is said right after it (and the refuel's page shows the question, too)
    question_pages: set[str] = set()
    lang = config.language()
    vid = vehicle["id"]
    hidden = rights.hidden_packages(conn, vid, rights.account(conn, user_id)) if user_id else set()  # (not theirs to hear about)
    due = summary.attention_items(conn, vid)
    lead = lead_days(conn, user_id, vid)
    pace = summary.job_pace(conn, vid, summary.current_odometer(conn, vid)) if any(i.km_left is not None for i in due) else None
    for item in due:
        event = "appointment" if item.kind == "appointment" else "maint_due"
        if event not in events:
            continue
        days = _days_until(item, pace)
        contract = (
            item.kind == "appointment" and item.appt_kind == "contract"
        )  # the end of a contract: two months ahead, and again one month ahead
        stage = (
            due_stage(days, max(lead, summary.CONTRACT_SOON_DAYS) if contract else lead)
            if days is not None
            else ("day" if item.severity == "overdue" else "soon")
        )
        if contract and stage == "soon" and days is not None and days <= summary.SOON_DAYS + 1:
            stage = "near"  # (its own stage: told once more, a month before)
        if not stage or (stage == "soon" and item.kind == "appointment" and _comes_again_within(conn, item.item_id, lead)):
            continue
        occasion = f"{item.due_date or ''}/{'' if item.due_km is None else item.due_km}"  # THIS due date and reading: a date that was moved, a job that was done again is a new occasion (its stages are told again), and the number of a deleted row may come back
        key = f"{user_key}:{item.kind}:{vid}:{item.item_id}:{occasion}:{stage}"
        if not _recently_sent(conn, key, now, ONCE_DAYS):
            keys.append(key)
            lines.append(describe(item, lang))
            pages.add(PAGE_OF[event])
    if "short_trips" in events:
        st = shorttrips.report(conn, vid)
        key = f"{user_key}:short:{vid}:{now.isocalendar()[0]}-{now.isocalendar()[1]:02d}"  # at most once a week, and only for the red state
        if st and st["tone"] == "overdue" and not _recently_sent(conn, key, now, 7):
            keys.append(key)
            lines.append(t("notify.short_trips", min=st["warm_min"]))
            pages.add(PAGE_OF["trip_end"])
    if "reminder" in events:
        for r in reminders.status(conn, vid):
            if r["addon_id"] in hidden or (r["mode"] == "plan" and r["plan"]["editable"]):
                continue  # a plan you make yourself has its own message (below)
            key = f"{user_key}:rem:{vid}:{r['key']}"
            if r["due"] and not _recently_sent(conn, key, now):
                keys.append(key)
                lines.append(f"{r['title']}: {r['text_due'] or t('rem.due')}")
                pages.add("")
    if "plan" in events:
        for r in reminders.status(conn, vid):
            plan = r.get("plan")
            if not plan or not plan["editable"] or not plan["on"] or r["addon_id"] in hidden:
                continue
            if plan["ask"]:  # *was it added?* is awaited: asked again every few days, until the person has answered
                asked = plan["ask"]
                key = f"{user_key}:plan:{vid}:{r['key']}:ask:{asked.get('fuel_id') or asked.get('at') or asked['date']}"
                if not _recently_sent(conn, key, now):
                    keys.append(key)
                    questions.append(t("plan.ask_title", name=r["title"]))
                    question_pages.add(f"/pages/{r['addon_id']}")
            elif (
                not at_once and plan["next"]["dose"]
            ):  # an additive is next: told ONCE for this refuel, when the range falls under the person's value (empty = the plan's own)
                own = plan_threshold(conn, user_id, vehicle) if user_id is not None else None
                limit = plan["range_km"] if own is None else own
                reach = plan["range_now"]
                if limit and reach is not None and reach >= limit:
                    continue  # (no limit, or no range reading: it is told as soon as the additive is next)
                last = plan["last"] or {}
                key = f"{user_key}:plan:{vid}:{r['key']}:ready:{plan['current']}:{last.get('fuel_id') or last.get('at') or ''}"
                if not _recently_sent(conn, key, now, ONCE_DAYS):
                    keys.append(key)
                    text = f"{r['title']}: {t('plan.ready')}"
                    if reach is not None:
                        text += f" ({t('plan.range_now', n=round(units.of().d(reach)), u=units.of().dist_unit)})"
                    lines.append(text)
                    pages.add(f"/pages/{r['addon_id']}")
    live = status.rows(conn, vid)
    if "car_message" in events:
        for m in status.car_messages(live, t):
            key = f"{user_key}:car:{vid}:{m['code'] if 'code' in m else m['text']}"
            if not _recently_sent(conn, key, now):
                keys.append(key)
                lines.append(m["text"])
                pages.add(PAGE_OF["car_message"])
        news = scans.fresh(
            conn, vid, lang, now
        )  # a code that was not in the scan before: told once, with the control unit and the words of the catalog
        told = 0
        for code in news:
            key = f"{user_key}:scan:{vid}:{code['scan']}:{code['unit_id']}:{code['code']}"
            if _recently_sent(conn, key, now, ONCE_DAYS):
                continue
            keys.append(key)
            pages.add(PAGE_OF["car_message"])
            if told < MAX_FAULT_LINES:
                lines.append(t("notify.new_fault", what=f"{code['unit']} {code['code']}" + (f" - {code['text']}" if code["text"] else "")))
            told += 1
        if told > MAX_FAULT_LINES:
            lines.append(t("notify.new_faults_more", n=told - MAX_FAULT_LINES))
    if "open_closure" in events:
        opened = status.open_closures(live)
        key = f"{user_key}:open:{vid}"
        if opened and not _recently_sent(conn, key, now):
            keys.append(key)
            lines.append(t("notify.closures_open", n=len(opened)))
            pages.add(PAGE_OF["open_closure"])
    if "alarm" in events:
        alarm_lines, alarm_keys, alarm_pages = _alarm_lines(conn, vid, live, user_key, now, t)
        lines += alarm_lines
        keys += alarm_keys
        pages |= alarm_pages
    if "tyre_pressure" in events:
        low = status.low_tyres(conn, vid, live)
        key = f"{user_key}:tyres:{vid}:{','.join(sorted(low))}"
        if low and not _recently_sent(conn, key, now):
            keys.append(key)
            lines.append(t("notify.tyres_low", n=len(low), names=", ".join(t("tp." + w) for w in sorted(low))))
            pages.add(PAGE_OF["tyre_pressure"])
    if "trip_end" in events:
        trip_ids: list[int] = []
        since = (now - timedelta(days=1)).date().isoformat()
        for trip in conn.execute(
            "SELECT id, distance_km, end_place, end_time FROM trips WHERE vehicle_id = ? AND date >= ? AND source != 'manual' ORDER BY id DESC LIMIT 3",
            (vid, since),
        ):
            key = f"{user_key}:trip:{vid}:{trip['id']}"
            if not _recently_sent(conn, key, now):
                keys.append(key)
                trip_ids.append(trip["id"])
                distance = trip["distance_km"]
                driven, place = units.of().dist_str(distance) if distance else "-", _readable_place(trip["end_place"])
                # when the drive ended: a phone may show a message long after it was sent, and two equal drives must not read the same
                at = regional.ftime(trip["end_time"])
                key_of = "notify.trip_end_at" if at else "notify.trip_end"
                line = t(key_of, at=at, d=driven, place=place).rstrip()
                if place:  # Home Assistant gets the wording without the place while the position is off there
                    line = mqtt_ha.Placed(line, t(key_of, at=at, d=driven, place="").rstrip())
                lines.append(line)
        if trip_ids:  # one trip: its own page; several: the list
            pages.add(f"/trips/{trip_ids[0]}" if len(trip_ids) == 1 else PAGE_OF["trip_end"])
    if "refuel" in events:
        from . import refuel_detect

        fresh: list[int] = []
        kinds: set[str] = set()
        for item in refuel_detect.todo(conn, vid):
            key = f"{user_key}:refuel:{vid}:{item['id']}"
            if not _recently_sent(conn, key, now):
                keys.append(key)
                fresh.append(item["id"])
                kinds.add(item["kind"])
                lines.append(
                    t(
                        "notify.charge" if item["charge"] else ("notify.refuel" if item["rise"] else "notify.refuel_plain"),
                        pct=item["rise"] or "",
                        litres=f" (~{item['litres']} {item['unit']})" if item["litres"] else "",
                    )
                )
        if fresh:  # one refuel to complete: the tap opens its card (with the scan buttons); several: the list
            pages.add(f"{PAGE_OF['refuel']}?edit={fresh[0]}#fuel-{fresh[0]}" if len(fresh) == 1 else PAGE_OF["refuel"])
            if len(fresh) > 1 or kinds == {"main"}:  # (the card of the other energy does not show the question: then the car's overview)
                question_pages = set()
    return lines + questions, keys, pages | question_pages


# ---- low tank / battery: told once, right with the reading, again only after the level was back above the threshold by a margin
ENERGY_MARGIN_PCT = (
    5  # percentage points above the threshold the level must reach before the next fall is told again (no hopping up and down)
)
ENERGY_MARGIN_RANGE = 0.2  # ... and a fifth of the threshold for a range (at least ENERGY_MARGIN_RANGE_MIN km)
ENERGY_MARGIN_RANGE_MIN = 10
_energy_pending: set[int] = set()
_energy_lock = threading.Lock()


def energy_margin(thr_pct: int | None, thr_km: int | None) -> tuple[int, int]:
    """How far above the threshold the level must be again: (percentage points, km)."""
    return ENERGY_MARGIN_PCT, max(ENERGY_MARGIN_RANGE_MIN, round((thr_km or 0) * ENERGY_MARGIN_RANGE))


def energy_decision(pct, km, thr_pct: int | None, thr_km: int | None, fired: bool) -> str:
    """What a new reading means for one person: ``"fire"`` (the level fell to the threshold and nobody was told yet), ``"rearm"`` (it is back above the
    threshold by the margin: the next fall is told again) or ``""`` (nothing). Either threshold may be missing (not used); a reading that is
    missing is ignored. A level between the threshold and the margin keeps whatever was told: it neither tells nor forgets."""
    low = bool((thr_pct and pct is not None and pct <= thr_pct) or (thr_km and km is not None and km <= thr_km))
    if not fired:
        return "fire" if low else ""
    margin_pct, margin_km = energy_margin(thr_pct, thr_km)
    used = bool((thr_pct and pct is not None) or (thr_km and km is not None))
    high_pct = not (thr_pct and pct is not None) or pct >= thr_pct + margin_pct
    high_km = not (thr_km and km is not None) or km >= thr_km + margin_km
    return "rearm" if used and high_pct and high_km else ""


def energy_thresholds(conn: sqlite3.Connection, user_id: int, vehicle) -> tuple[int | None, int | None]:
    """The threshold of one person for one car: (per cent, range in km). Their own value, else the car's yellow level; 0 = not used."""
    row = conn.execute(
        "SELECT energy_pct, energy_km FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle["id"])
    ).fetchone()
    if row is None:  # a car that came later: the choice for new cars
        row = conn.execute("SELECT energy_pct, energy_km FROM user_notify WHERE user_id = ?", (user_id,)).fetchone()
    lv = energy.levels(vehicle)
    pct = row["energy_pct"] if row and row["energy_pct"] is not None else lv["warn_pct"]
    km = row["energy_km"] if row and row["energy_km"] is not None else lv["warn_km"]
    return (pct or None, km or None)


def energy2_threshold(conn: sqlite3.Connection, user_id: int, vehicle) -> int | None:
    """The level at which one person wants the message about the SECOND energy of a car with two: their own value, else the car's yellow level of the second
    energy (20 % unless set); None = not used (they typed 0)."""
    row = conn.execute(
        "SELECT energy2_pct FROM user_notify_vehicle WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle["id"])
    ).fetchone()
    own = row["energy2_pct"] if row else None
    if own is None:
        return energy.levels2(vehicle)["warn_pct"]
    return own or None


def _energy_reading(conn: sqlite3.Connection, vehicle) -> tuple[int | None, float | None] | None:
    """The level the car reported last: (per cent, range in km); None when it reported neither."""
    live = status.rows(conn, vehicle["id"])
    info = status.levels(live, vehicle, energy.mode(vehicle))["main"]  # (a car with two energies: the first one from its own reading)
    km = status._num(live, "range_km")
    pct = info["pct"] if info else None
    return None if pct is None and km is None else (pct, km)


def _energy2_reading(conn: sqlite3.Connection, vehicle) -> int | None:
    """The level of the second energy of a car with two (the battery of a plug-in hybrid, the petrol of a range extender) in per cent; None when unknown."""
    info = status.levels(status.rows(conn, vehicle["id"]), vehicle, energy.mode(vehicle))["second"]
    return info["pct"] if info else None


def _energy_fired(conn: sqlite3.Connection, user_id: int, vehicle_id: int, second: bool = False) -> bool:
    """Was this person told about the current fall? Without a record of the new kind, the old way counts: a message of the last days means yes. ``second``: the
    fall of the second energy (it has no old way: it is new)."""
    row = conn.execute("SELECT fired, fired2 FROM notify_energy WHERE user_id = ? AND vehicle_id = ?", (user_id, vehicle_id)).fetchone()
    if second:
        return bool(row and row["fired2"])
    if row is not None:
        return bool(row["fired"])
    who = "ha" if user_id == 0 else f"u{user_id}"
    return conn.execute("SELECT 1 FROM notify_state WHERE key LIKE ? LIMIT 1", (f"{who}:energy:{vehicle_id}:%",)).fetchone() is not None


def _set_energy_fired(conn: sqlite3.Connection, user_id: int, vehicle_id: int, fired: bool, now: datetime, second: bool = False) -> None:
    if second:
        conn.execute(
            "INSERT INTO notify_energy(user_id, vehicle_id, fired, fired2, at) VALUES(?,?,0,?,?) "
            "ON CONFLICT(user_id, vehicle_id) DO UPDATE SET fired2 = excluded.fired2, at = excluded.at",
            (user_id, vehicle_id, int(fired), now.isoformat()),
        )
        return
    conn.execute(
        "INSERT INTO notify_energy(user_id, vehicle_id, fired, at) VALUES(?,?,?,?) "
        "ON CONFLICT(user_id, vehicle_id) DO UPDATE SET fired = excluded.fired, at = excluded.at",
        (user_id, vehicle_id, int(fired), now.isoformat()),
    )


def _energy_text(vehicle, pct, km, t) -> str:
    parts = [f"{pct} %"] if pct is not None else []
    if km is not None:
        parts.append(units.of().dist_str(km))
    return f"{t('notify.energy_charge') if energy.mode(vehicle) == 'charge' else t('notify.energy_fuel')}: {' · '.join(parts)}"


def _energy2_text(vehicle, pct, t) -> str:
    second = energy.kinds(vehicle)[1]["electric"]
    return f"{t('notify.energy_charge' if second else 'notify.energy_fuel')}: {pct} %"


def energy_changed(vehicle_id: int) -> None:
    """A reading that tells the level changed: let the worker look at once whether somebody has to be told (not at the next regular check)."""
    with _energy_lock:
        _energy_pending.add(vehicle_id)
    events.changed()


def take_energy_vehicles() -> set[int]:
    with _energy_lock:
        got = set(_energy_pending)
        _energy_pending.clear()
    return got


_alarm_lock = threading.Lock()
_alarm_pending = False


def alarm_changed() -> None:
    """The alarm system of a car reported a NEW state: the worker looks at once whether somebody has to be told (not at the next regular check)."""
    global _alarm_pending
    with _alarm_lock:
        _alarm_pending = True
    events.changed()


def take_alarm() -> bool:
    global _alarm_pending
    with _alarm_lock:
        got, _alarm_pending = _alarm_pending, False
    return got


def check_alarm(conn: sqlite3.Connection, now: datetime | None = None) -> int:
    """Only the alarm message: told at once to everybody who asked for it. The other messages wait for the regular check. Returns the number sent."""
    return check_users(conn, now, only={"alarm"})


def _alarm_lines(conn: sqlite3.Connection, vid: int, live, user_key: str, now: datetime, t) -> tuple[list[str], list[str], set[str]]:
    """The alarm message of one car: ONE message for each alarm - when the alarm system goes to "triggered" - and none while it stays so. Any other
    state ends the alarm, so the next one is told again."""
    key = f"{user_key}:alarm:{vid}"
    if status.alarm_state(live) != "triggered":
        conn.execute("DELETE FROM notify_state WHERE key = ?", (key,))  # the alarm is over: the next one is told
        return [], [], set()
    if _recently_sent(conn, key, now, ONCE_DAYS):
        return [], [], set()
    since = status.alarm_since(live, t, now)
    return [f"{t('notify.alarm')}. {since}" if since else t("notify.alarm")], [key], {PAGE_OF["alarm"]}


def check_energy(conn: sqlite3.Connection, vehicle_ids: set[int] | None = None, now: datetime | None = None) -> int:
    """Tell everybody who asked for the low tank / battery message whose level just fell to their threshold. ``vehicle_ids`` = the cars with a new
    reading (None = all, the safety net of the regular check). Returns the number of messages."""
    with _run_lock:
        return _check_energy(conn, vehicle_ids, now)


def _check_energy(conn: sqlite3.Connection, vehicle_ids: set[int] | None, now: datetime | None) -> int:
    from . import mqtt_ha

    now = now or datetime.now(UTC)
    t = i18n.translator(config.language())
    by_push = push_mode()
    sent = 0
    for vehicle in conn.execute("SELECT * FROM vehicles WHERE archived = 0").fetchall():
        if vehicle_ids is not None and vehicle["id"] not in vehicle_ids:
            continue
        reading = _energy_reading(conn, vehicle)
        level2 = _energy2_reading(conn, vehicle)  # a car with two energies: the second one has its own message and its own level
        if reading is None and level2 is None:
            continue
        link = (
            link_for(vehicle, {PAGE_OF["refuel"]}),
            link_path(vehicle, {PAGE_OF["refuel"]}),
        )  # the page where it is filled up (stations, charging points)
        link2 = (
            link_for(vehicle, {PAGE_OF["refuel"] + "?kind=second"}),
            link_path(vehicle, {PAGE_OF["refuel"] + "?kind=second"}),
        )  # ... on the tab of the second
        for row in conn.execute("SELECT user_id, service FROM user_notify").fetchall():
            uid = row["user_id"]
            if (not by_push and not row["service"]) or (by_push and not push.devices(conn, uid)):
                continue
            wanted = prefs(conn, uid, vehicle["id"])["events"]
            if reading is not None and "low_energy" in wanted:
                pct, km = reading
                thr_pct, thr_km = energy_thresholds(conn, uid, vehicle)
                what = energy_decision(pct, km, thr_pct, thr_km, _energy_fired(conn, uid, vehicle["id"]))
                if what == "rearm":
                    _set_energy_fired(conn, uid, vehicle["id"], False, now)
                elif what == "fire":
                    ok, error = _deliver(
                        conn,
                        uid,
                        row["service"],
                        vehicle["name"],
                        _energy_text(vehicle, pct, km, t),
                        link[0],
                        vehicle["id"],
                        link[1],
                        about="low_energy",
                    )
                    if ok:
                        sent += 1
                        _set_energy_fired(conn, uid, vehicle["id"], True, now)
                    else:
                        log.warning("Notification for user %s failed: %s", uid, error)
            if level2 is not None and "low_energy2" in wanted:
                what = energy_decision(
                    level2, None, energy2_threshold(conn, uid, vehicle), None, _energy_fired(conn, uid, vehicle["id"], True)
                )
                if what == "rearm":
                    _set_energy_fired(conn, uid, vehicle["id"], False, now, True)
                elif what == "fire":
                    ok, error = _deliver(
                        conn,
                        uid,
                        row["service"],
                        vehicle["name"],
                        _energy2_text(vehicle, level2, t),
                        link2[0],
                        vehicle["id"],
                        link2[1],
                        about="low_energy2",
                    )
                    if ok:
                        sent += 1
                        _set_energy_fired(conn, uid, vehicle["id"], True, now, True)
                    else:
                        log.warning("Notification for user %s failed: %s", uid, error)
        if (
            config.ha_notice_sensor_enabled() and config.mqtt_discovery_enabled() and mqtt_ha.publisher.connected
        ):  # the sensor *Last notification*
            lines = []
            if reading is not None:
                pct, km = reading
                what = energy_decision(pct, km, *energy_thresholds_default(vehicle), _energy_fired(conn, 0, vehicle["id"]))
                if what == "rearm":
                    _set_energy_fired(conn, 0, vehicle["id"], False, now)
                elif what == "fire":
                    lines.append(_energy_text(vehicle, pct, km, t))
                    _set_energy_fired(conn, 0, vehicle["id"], True, now)
            if level2 is not None:
                what = energy_decision(level2, None, energy.levels2(vehicle)["warn_pct"], None, _energy_fired(conn, 0, vehicle["id"], True))
                if what == "rearm":
                    _set_energy_fired(conn, 0, vehicle["id"], False, now, True)
                elif what == "fire":
                    lines.append(_energy2_text(vehicle, level2, t))
                    _set_energy_fired(conn, 0, vehicle["id"], True, now, True)
            if lines:
                mqtt_ha.add_notice(conn, vehicle["id"], lines, now)
                mqtt_ha.publisher.publish_vehicle(conn, vehicle)
                sent += len(lines)
    return sent


def energy_thresholds_default(vehicle) -> tuple[int | None, int | None]:
    """The threshold nobody chose: the yellow level of the car."""
    lv = energy.levels(vehicle)
    return (lv["warn_pct"] or None, lv["warn_km"] or None)


_recent: dict[tuple[int, str, str], float] = {}
_run_lock = threading.Lock()  # one check at a time: a trip that ends while the regular check runs must not be announced twice
SAME_MESSAGE_SECONDS = 180


def _say(
    conn: sqlite3.Connection,
    vehicle_id: int,
    user_id: int,
    service: str,
    about: str,
    title: str,
    words: str,
    path: str,
    ok: bool,
    error: str,
) -> None:
    """A message in the log of the car (*More -> Log data*), with all of it: what became of it, about what, to which devices, its words (the place
    too) and where a tap leads. Not in the log of the add-on: that one holds problems. A failure is a warning of its own without the words (warnings
    go into the diagnosis report); the rest is only counted there."""
    to = ", ".join(push.results) if push_mode() else f"Home Assistant notify.{service} {'accepted' if ok else 'FAILED'}" if service else ""
    why = "" if ok else error[:200]
    head = " · ".join(p for p in ("Notification " + ("SENT" if ok else "NOT SENT"), about, f"user {user_id}", to, why) if p)
    text = " / ".join(words.split("\n"))[:1500]
    rest = f"{title}: {text}" + (f" · opens {path}" if path else "")
    if ok:
        _note(conn, vehicle_id, "info", f"{head} · {rest}")
    else:
        _note(conn, vehicle_id, "warn", head)
        _note(conn, vehicle_id, "info", rest)


def _note(conn: sqlite3.Connection, vehicle_id: int, level: str, text: str) -> None:
    from . import connectors

    connectors.write_logs(conn, vehicle_id, None, [(connectors._now(), level, "app", text)])  # (not ``own``: see :func:`_say`)


def _deliver(
    conn: sqlite3.Connection,
    user_id: int,
    service: str,
    title: str,
    message: str,
    url: str = "",
    vehicle_id: int | None = None,
    path: str = "",
    again: bool = False,
    about: str = "",
) -> tuple[bool, str]:
    """One message to one person: web push with a port, the Home Assistant service without. ``url`` is the full address a tap opens (the Home Assistant
    app needs one); ``path`` the same page as a path of the app itself - a web push takes that, so it needs no saved address. The same words to the same
    person within three minutes go out once (``again``: the person asked for it - the test button)."""
    now = time.monotonic()
    for k in [k for k, at in _recent.items() if now - at > SAME_MESSAGE_SECONDS]:
        _recent.pop(k, None)
    if not again and (user_id, title, message) in _recent and not title.startswith("Car Assistant"):
        return True, ""
    _recent[(user_id, title, message)] = now  # (before the sending: two checks at once send it once)
    if conn.in_transaction:
        conn.commit()  # (sending takes seconds: the write lock is not held meanwhile, and the marks "already sent" stay whatever comes)
    ok = False
    try:
        push.results.clear()
        if push_mode():
            ok = bool(push.send(conn, user_id, title, message, path or url, vehicle_id))
            error = "" if ok else "no device"
        else:
            ok, error = send(conn, title, message, service, url)
        if vehicle_id is not None:
            _say(conn, vehicle_id, user_id, service, about, title, message, path or url, ok, error)
    finally:
        if not ok:
            _recent.pop((user_id, title, message), None)  # not sent: the next look tries again
    return ok, error


_trip_flag = threading.Event()


def trip_ended() -> None:
    """A drive became a trip: let the worker tell the people who want to know right away (not only at the next 6-hourly check)."""
    _trip_flag.set()
    events.changed()


def event_now() -> None:
    """Something happened that a person wants to hear about at once (a refuel was noticed): wake the worker like a finished trip does."""
    trip_ended()


def take_trip_flag() -> bool:
    was = _trip_flag.is_set()
    _trip_flag.clear()
    return was


def _addon_updates(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Installed plugins / integrations whose source offers a newer version: (key, name, version)."""
    from . import addons
    from .sources import is_newer

    rows = conn.execute("SELECT * FROM vehicle_addons WHERE status != 'missing'").fetchall()
    latest = addons._newer_versions(conn, rows)
    out = []
    for r in rows:
        try:
            manifest = json.loads(r["manifest"])
        except (ValueError, TypeError):
            continue
        offered = latest.get(r["id"], "")
        if offered and is_newer(offered, manifest.get("version", "")):
            out.append((f"upd:{r['addon_id']}:{offered}", manifest.get("name") or r["addon_id"], offered))
    return out


def check_users(conn: sqlite3.Connection, now: datetime | None = None, only: set[str] | None = None, scheduled: bool = False) -> int:
    """Everyone who set up a way to be told gets what they chose in the matrix (per car) and the general events. Returns the number sent. ``scheduled``: the
    regular check of the worker - the dates and jobs of the day wait until the hour the person chose (``at_hour``) has come in the zone of the system; without
    it (a test, a person pressing a button) everything that is due is told."""
    with _run_lock:
        return _check_users(conn, now, only, scheduled)


def _check_users(conn: sqlite3.Connection, now: datetime | None, only: set[str] | None, scheduled: bool = False) -> int:
    now = now or datetime.now(UTC)
    t = i18n.translator(config.language())
    sent = 0
    by_push = push_mode()
    updates = _addon_updates(conn) if only is None else []
    hour = now.astimezone().hour  # the hour of the day in the zone of the system (the worker follows it, see regional.apply)
    # (a phone signed up and the matrix never touched: no line of their own, but the defaults - see ``prefs``)
    for row in conn.execute(
        "SELECT user_id, service, general, at_hour FROM user_notify UNION ALL "
        "SELECT DISTINCT user_id, '', '[]', NULL FROM push_devices WHERE user_id NOT IN (SELECT user_id FROM user_notify)"
    ).fetchall():
        if (not by_push and not row["service"]) or (by_push and not push.devices(conn, row["user_id"])):
            continue
        waits = scheduled and hour < (
            _hour_of(row["at_hour"]) or HOUR_DEFAULT
        )  # the hour of this person has not come: the dates and jobs of the day wait
        for vehicle in conn.execute("SELECT * FROM vehicles WHERE archived = 0").fetchall():
            wanted = set(prefs(conn, row["user_id"], vehicle["id"])["events"])
            if only is not None:
                wanted &= only
            if waits:
                wanted -= DATE_EVENTS
            if not wanted:
                continue
            lines, keys, pages = _lines_for(conn, vehicle, wanted, now, f"u{row['user_id']}", t, row["user_id"], only == AT_ONCE)
            if not lines:
                continue
            ok, error = _deliver(
                conn,
                row["user_id"],
                row["service"],
                vehicle["name"],
                "\n".join(lines),
                link_for(vehicle, pages),
                vehicle["id"],
                link_path(vehicle, pages),
                about=_about(keys),
            )
            if ok:
                sent += 1
                _remember(conn, keys, now)
            else:
                log.warning("Notification for user %s failed: %s", row["user_id"], error)
        person = rights.account(conn, row["user_id"])
        if "addon_update" in _general_of(row["general"]) and updates and (person.admin or not person.on):
            user_key = f"u{row['user_id']}"
            fresh = [(f"{user_key}:{k}", n, v) for k, n, v in updates if not _recently_sent(conn, f"{user_key}:{k}", now)]
            if fresh:
                ok, error = _deliver(
                    conn,
                    row["user_id"],
                    row["service"],
                    "Car Assistant",
                    "\n".join(t("notify.addon_update", name=n, version=v) for _k, n, v in fresh),
                    config.external_url() or "",
                    None,
                    "/",
                )
                if ok:
                    sent += 1
                    _remember(conn, [k for k, _n, _v in fresh], now)
    sent += _feed_home_assistant(conn, now, t, only, scheduled)
    if only is None:
        sent += _check_energy(conn, None, now)  # the safety net: a reading that arrived while the app was off; told once, never repeated
    return sent


def _about(keys: list[str]) -> str:
    """What a message was about: the kinds of its marks (``u1:refuel:2:7`` -> ``refuel``)."""
    return ", ".join(sorted({k.split(":")[1] for k in keys}))


def _feed_home_assistant(conn: sqlite3.Connection, now: datetime, t, only: set[str] | None, scheduled: bool = False) -> int:
    """Home Assistant is one more recipient that needs no person to sign up: whatever the app announces for a car - every kind of message - is put
    on the car's sensor *Last notification* (MQTT), so an automation there can pass it on. Nothing is remembered while MQTT is not connected: the
    messages wait and are put on the sensor at the next check. The dates and jobs of the day follow the usual hour (``HOUR_DEFAULT``) like a person's."""
    from . import mqtt_ha

    if not config.ha_notice_sensor_enabled() or not config.mqtt_discovery_enabled() or not mqtt_ha.publisher.connected:
        return 0
    wanted = set(EVENTS) if only is None else set(EVENTS) & only
    if scheduled and now.astimezone().hour < HOUR_DEFAULT:
        wanted -= DATE_EVENTS
    sent = 0
    for vehicle in conn.execute("SELECT * FROM vehicles WHERE archived = 0").fetchall():
        lines, keys, _pages = _lines_for(conn, vehicle, wanted, now, "ha", t, at_once=only == AT_ONCE)
        if not lines:
            continue
        mqtt_ha.add_notice(conn, vehicle["id"], lines, now)
        _note(conn, vehicle["id"], "info", f"Put on the sensor for Home Assistant · {_about(keys)} · {' / '.join(lines)}")
        _remember(conn, keys, now)
        mqtt_ha.publisher.publish_vehicle(conn, vehicle)
        sent += 1
    return sent


def _remember(conn: sqlite3.Connection, keys: list[str], now: datetime) -> None:
    for key in keys:
        conn.execute(
            "INSERT INTO notify_state(key, last_sent) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET last_sent = excluded.last_sent",
            (key, now.isoformat()),
        )


def check_all(conn: sqlite3.Connection, now: datetime | None = None, scheduled: bool = False) -> int:
    """Send what is due to everybody who asked for it. Returns the number sent. ``scheduled``: see :func:`check_users` (the regular check of the worker)."""
    return check_users(conn, now, scheduled=scheduled)
