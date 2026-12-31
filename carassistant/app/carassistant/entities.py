"""Declarative definitions of the simple per-vehicle record types (service book, appointments, fuel, ...).

One ``Entity`` describes a table, its form fields and optional hooks. The generic routes/templates in ``web.py``
render lists and forms from these definitions, so adding a record type needs no new route or template.
"""

from __future__ import annotations

import calendar
import math
import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import docfiles, lists, regional, repeat, tripnames, trips


class FormError(ValueError):
    """Invalid user input. ``args[0]`` is an i18n key, ``args[1]`` (optional) the field label key."""


@dataclass(frozen=True)
class Field:
    name: str
    kind: str  # text | textarea | date | time | month_or_date | int | float | bool | choice
    label: str  # i18n key
    required: bool = False
    choices: tuple[str, ...] = ()  # i18n keys are "<name>.<choice>"
    default: object = None
    show: bool = True  # shown as a column in the list view
    step: str = "any"
    dim: str = ""  # dist | vol | price_vol: stored in km / litres / price per litre, shown and entered in the units of Settings -> Region
    money: bool = (
        False  # an amount of money: its label names the currency of Settings -> Region, like "(km)" or "(L)" name the unit of the others
    )
    grouped: bool = False  # drawn with its fellows by a template of its own (the repetition of an appointment): a form loop skips it
    only: str = ""  # meaningful only for this ``cost_kind`` (a fixed cost): the form hides the field for any other kind (``.fx-<kind>``)
    blank: bool = False  # a choice that may stay unanswered: the list starts with an empty line ("-") and nothing is stored for it


@dataclass(frozen=True)
class Entity:
    key: str
    table: str
    title: str  # i18n key
    fields: tuple[Field, ...]
    order: str = "date DESC, id DESC"
    prepare: Callable[[dict], dict] | None = None
    after: Callable[[sqlite3.Connection, int, int, bool | None], None] | None = None  # (conn, vehicle, row, done before?) after a save
    row_actions: tuple[str, ...] = ()  # names of extra per-row POST actions handled in web.py
    empty_hint: str = ""
    list_extra: tuple[str, ...] = ()  # derived columns shown in the list but not editable


# ---------------------------------------------------------------- the order and the rows of a form

TITLE_FIELDS = ("title", "name")  # the field that NAMES an entry (a part, a modification, a job, the work done): the long text of its form
WIDE_TEXT = (
    *TITLE_FIELDS,
    "workshop",
    "shop",
    "manufacturer",
    "station",
    "purpose",
    "driver",
    "provider",
    "start_place",
    "end_place",
)  # names of things, businesses and places: they are not short
WIDE_CHOICE = (
    "kind",
    "category",
    "cost_kind",
    "every",
    "cover",
)  # a choice with long words ("Hauptuntersuchung (TÜV / MOT)", "Geschäftlich"): half a row cut them off


def form_fields(entity: Entity) -> list[Field]:
    """The fields in the order of a FORM: the one that names the entry comes first, the rest follows in the order of the entity."""
    named = [f for f in entity.fields if f.kind == "text" and f.name in TITLE_FIELDS]
    return named + [f for f in entity.fields if f not in named]


def wide_field(f: Field) -> bool:
    """A field with a row of its own in a form: every long text (a name, a workshop or shop, a place), every free text area and a choice with long words. Dates, numbers
    and short codes pair up two to a row."""
    return f.kind == "textarea" or (f.kind == "text" and f.name in WIDE_TEXT) or (f.kind == "choice" and f.name in WIDE_CHOICE)


# ---------------------------------------------------------------- parsing helpers


def parse_float(raw: str, label: str) -> float:
    try:
        value = float(raw.strip().replace(",", "."))
    except ValueError:
        raise FormError("err.number", label) from None
    if not math.isfinite(value) or abs(value) > 1e12:  # nan, inf, 1e999: stored they would break the page that shows them
        raise FormError("err.number", label)
    return value


def parse_distance(raw: str, label: str) -> float:
    """A distance as people write it: ``85100``, ``85.100``, ``85,100`` or ``85 100`` - marks before groups of three are thousands, not decimals."""
    text = re.sub(r"[\s']", "", raw)
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", text):
        text = re.sub(r"[.,]", "", text)
    return parse_float(text, label)


# an amount with groups of three digits: ``1.200``, ``1,200.50``, ``1.200,50``, ``1 200``, ``1'200`` (the mark between the groups is not the decimal sign)
_GROUPED_AMOUNT = re.compile(r"(?P<whole>[1-9]\d{0,2}(?P<mark>[.,'’\s])\d{3}(?:(?P=mark)\d{3})*)(?:(?!(?P=mark))[.,](?P<cents>\d{1,2}))?")


def plain_amounts(entity: Entity, form: dict[str, str]) -> dict[str, str]:
    """What a PERSON typed into a form of the app, with its amounts of money written plainly (``1.200`` -> ``1200``, ``1.200,50`` -> ``1200.50``): money has two
    decimals at most, so a mark before exactly three digits sets thousands apart, as for a distance. Only for those forms: ``parse_form`` is also fed numbers by
    others (the assistant tools), where ``1.125`` means what it says. A price per unit (the excess kilometre) has three decimals and stays as it is."""
    out = dict(form)
    for f in entity.fields:
        if f.money and f.name != "excess_km_price" and (found := _GROUPED_AMOUNT.fullmatch((out.get(f.name) or "").strip())):
            out[f.name] = re.sub(r"\D", "", found["whole"]) + (f".{found['cents']}" if found["cents"] else "")
    return out


def parse_date(raw: str, label: str) -> str:
    try:
        return date.fromisoformat(raw.strip()).isoformat()
    except ValueError:
        raise FormError("err.date", label) from None


def parse_time(raw: str, label: str) -> str:
    try:
        hh, mm = raw.strip().split(":")[:2]
        if not (0 <= int(hh) <= 23 and 0 <= int(mm) <= 59):
            raise ValueError
        return f"{int(hh):02d}:{int(mm):02d}"
    except ValueError:
        raise FormError("err.time", label) from None


def parse_month_or_date(raw: str, label: str) -> tuple[str, bool]:
    """``YYYY-MM`` -> last day of that month (month_only=True); ``YYYY-MM-DD`` -> as is."""
    raw = regional.to_iso(raw)
    if len(raw) == 7:
        try:
            year, month = int(raw[:4]), int(raw[5:7])
            return date(year, month, calendar.monthrange(year, month)[1]).isoformat(), True
        except (ValueError, calendar.IllegalMonthError):
            raise FormError("err.date", label) from None
    return parse_date(raw, label), False


def _to_base(f: Field, number: float, units, base: str) -> float:
    """What was typed (in the units shown) -> the base units that are stored."""
    if units is None or not f.dim:
        return number
    if f.dim == "dist":
        return units.from_d(number)
    if f.dim == "vol":
        return units.from_v(number, base)
    return units.from_price_vol(number, base)


def parse_form(entity: Entity, form: dict[str, str], units=None, base: str = "L", choices: dict[str, list[str]] | None = None) -> dict:
    """Validate and convert posted form values (typed in the units shown: ``units``). Unknown keys are ignored. ``choices`` replaces the fixed choices of a
    field that has a list of its own in this installation (the category of a trip: tripnames.trip_form)."""
    values: dict = {}
    for f in entity.fields:
        raw = (form.get(f.name) or "").strip()
        if f.kind == "bool":
            values[f.name] = 1 if form.get(f.name) in ("1", "on", "true") else 0
            continue
        if raw == "":
            if f.required:
                raise FormError("err.required", f.label)
            values[f.name] = f.default if f.kind == "choice" else None
            continue
        if f.kind in ("text", "textarea"):
            values[f.name] = raw
        elif f.kind == "date":
            values[f.name] = parse_date(raw, f.label)
        elif f.kind == "time":
            values[f.name] = parse_time(raw, f.label)
        elif f.kind == "month_or_date":
            values[f.name], values["month_only"] = parse_month_or_date(raw, f.label)
        elif f.kind == "int":
            number = parse_distance(raw, f.label) if f.dim == "dist" else parse_float(raw, f.label)
            if number < 0:
                raise FormError("err.negative", f.label)
            values[f.name] = round(_to_base(f, number, units, base))
        elif f.kind == "float":
            number = parse_float(raw, f.label)
            if number < 0:
                raise FormError("err.negative", f.label)
            values[f.name] = round(_to_base(f, number, units, base), 6)
        elif f.kind == "choice":
            if raw not in (choices or {}).get(f.name, f.choices):
                raise FormError("err.choice", f.label)
            values[f.name] = raw
    if entity.prepare:
        values = entity.prepare(values)
    return values


# ---------------------------------------------------------------- hooks


def _fuel_prepare(values: dict) -> dict:
    """Amount x price = total: two of them give the third (the form does the same while it is filled in, static/fuelsum.js)."""
    amount, unit, total = values.get("amount"), values.get("price_per_unit"), values.get("price_total")
    if amount and unit and not total:
        values["price_total"] = round(amount * unit, 2)
    elif amount and total and not unit:
        values["price_per_unit"] = round(total / amount, 3)
    elif unit and total and not amount and unit > 0 and total > 0:
        values["amount"] = round(total / unit, 2)
    return values


def _appointment_prepare(values: dict) -> dict:
    values.setdefault("month_only", 0)
    values["month_only"] = 1 if values["month_only"] else 0
    unit = values.get("repeat_unit")
    if not unit:  # "never": the other fields of the repetition mean nothing then
        values.update(repeat_unit=None, repeat_every=None, repeat_until=None, repeat_from_done=0)
        return values
    every = 1 if values.get("repeat_every") is None else values["repeat_every"]  # (no number: every one; a typed 0 is a mistake)
    if not 1 <= every <= repeat.MAX_EVERY:
        raise FormError("err.repeat_every", "f.repeat_every")
    if values["month_only"] and unit in ("day", "week"):
        raise FormError("err.repeat_month_only", "f.repeat")  # a month has no day to count days or weeks from
    if values.get("repeat_until") and values.get("due_date") and values["repeat_until"] < values["due_date"]:
        raise FormError("err.repeat_until", "f.repeat_until")
    values["repeat_every"] = every
    return values


def _appointment_after(conn: sqlite3.Connection, vehicle_id: int, row_id: int, was_done: bool | None) -> None:
    """The bookkeeping of a repeating appointment after a save: the first of a series names itself as its series, and one that was JUST marked done (a tick
    in its form, the button on its row, a new row that comes done) makes the next one. A row that was done before and is saved again makes nothing."""
    row = conn.execute("SELECT * FROM appointments WHERE id = ? AND vehicle_id = ?", (row_id, vehicle_id)).fetchone()
    if row is None or not row["repeat_unit"]:
        return
    series = row["series_id"]
    if series is None:
        series = row_id
        conn.execute("UPDATE appointments SET series_id = ? WHERE id = ?", (series, row_id))
    if row["done"] and not was_done:
        _next_appointment(conn, vehicle_id, row, series)


def _next_appointment(conn: sqlite3.Connection, vehicle_id: int, row: sqlite3.Row, series: int) -> int | None:
    """The appointment that follows ``row`` (a repeating one that is done): the same title, kind, notes and rule on the date ``repeat.next_date`` names.
    None when the series ends there (the end date is passed) or already has an open appointment (the person made the next one by hand)."""
    from . import summary

    if conn.execute(
        "SELECT 1 FROM appointments WHERE vehicle_id = ? AND series_id = ? AND done = 0 AND id != ? LIMIT 1",
        (vehicle_id, series, row["id"]),
    ).fetchone():
        return None
    first = conn.execute("SELECT due_date FROM appointments WHERE id = ? AND vehicle_id = ?", (series, vehicle_id)).fetchone()
    try:
        due = date.fromisoformat(row["due_date"])
        # the day the series began on: a shorter month does not move the later ones
        anchor = date.fromisoformat((first or row)["due_date"]).day
        until = date.fromisoformat(row["repeat_until"]) if row["repeat_until"] else None
    except ValueError:
        return None  # a date that is no date: nothing to count from
    found = repeat.next_date(
        due,
        row["repeat_unit"],
        row["repeat_every"] or 1,
        today=summary.today(),
        from_done=bool(row["repeat_from_done"]),
        month_only=bool(row["month_only"]),
        anchor_day=anchor,
        until=until,
    )
    if found is None:
        return None
    return insert(
        conn,
        APPOINTMENTS,
        vehicle_id,
        {
            "kind": row["kind"],
            "title": row["title"],
            "due_date": found.isoformat(),
            "month_only": row["month_only"],
            "notes": row["notes"],
            "done": 0,
            "repeat_unit": row["repeat_unit"],
            "repeat_every": row["repeat_every"],
            "repeat_until": row["repeat_until"],
            "repeat_from_done": row["repeat_from_done"],
            "series_id": series,
        },
    )


MAX_TRIP_KM = 3000


def _trip_prepare(values: dict) -> dict:
    start, end = values.get("start_km"), values.get("end_km")
    if start is not None and end is not None:
        if end < start:
            raise FormError("err.km_order", "f.end_km")
        if end - start > MAX_TRIP_KM:
            raise FormError("err.trip_far", "f.end_km")  # one trip of more than that is a typo (a missing digit, a swapped field)
        values["distance_km"] = float(end - start)
    else:
        values.pop("distance_km", None)  # (a recorded trip keeps its distance; one derived from an odometer pair is cleared in update())
    _check_trip_when(values)
    return values


MAX_TRIP_DAYS = 30  # a trip that ends later than this after its start is a typo (a wrong month or year)
FUTURE_GRACE = timedelta(minutes=5)  # the clock of a phone and of the server need not agree to the minute


def trip_ahead(day: str | None, start: str | None, end: str | None, end_date: str | None = None) -> str | None:
    """The time of a trip that has not come yet (``"start_time"`` / ``"end_time"``, local time), None when both have."""
    latest = datetime.now() + FUTURE_GRACE
    for name, on, clock in (("start_time", day, start), ("end_time", trips.end_day(day, start, end, end_date), end)):
        try:
            if on and clock and datetime.fromisoformat(f"{on}T{clock}") > latest:
                return name
        except ValueError:
            continue
    return None


def trip_windows(conn: sqlite3.Connection, vehicle_id: int, but: int | None, day: str) -> list[list[str]]:
    """[start, end] of the other trips around a day (a month each way): the form says while it is typed that two would overlap."""
    rows = conn.execute(
        "SELECT id, date, start_time, end_time, end_date FROM trips WHERE vehicle_id = ? AND date BETWEEN date(?, '-31 days') AND date(?, '+31 days') "
        "AND start_time <> '' AND end_time <> '' ORDER BY date DESC, start_time DESC LIMIT 200",
        (vehicle_id, day, day),
    ).fetchall()
    return [
        [f"{r['date']}T{r['start_time']}", f"{trips.end_day(r['date'], r['start_time'], r['end_time'], r['end_date'])}T{r['end_time']}"]
        for r in rows
        if r["id"] != but
    ]


def _check_trip_when(values: dict) -> None:
    """Start and end of a trip; an end date that only says what the times say anyway is not kept (trips.end_day)."""
    day = values.get("date")
    today = date.today().isoformat()
    if day and str(day) > today:
        raise FormError("err.trip_future", "f.date")  # a trip that has not happened yet
    a, z, last = values.get("start_time"), values.get("end_time"), values.get("end_date")
    if a and z and z < a and day and str(day) == today and not last:
        raise FormError("err.time_order", "f.end_time")
    if last and day:
        if str(last) < str(day):
            raise FormError("err.date_order", "f.end_date")
        if str(last) == str(day) and a and z and z < a:
            raise FormError("err.time_order", "f.end_time")
        if str(last) > today:
            raise FormError("err.trip_future", "f.end_date")
        if (date.fromisoformat(str(last)) - date.fromisoformat(str(day))).days > MAX_TRIP_DAYS:
            raise FormError("err.trip_days", "f.end_date")
    if day and (name := trip_ahead(str(day), a, z, str(last) if last else None)):
        raise FormError("err.trip_future", f"f.{name}")
    if last and day and str(last) == trips.end_day(str(day), a, z):
        values["end_date"] = None


def drop_untouched_times(form: dict, values: dict) -> None:
    """A date, time, category or driver field of the trip page that still says what it showed when the page was drawn (``was_<name>``) was not edited: it is
    not written."""
    for name in ("date", "start_time", "end_time", "end_date", "category", "driver"):
        if f"was_{name}" in form and str(form.get(name, "")) == str(form[f"was_{name}"]):
            values.pop(name, None)


def _trip_hand_times(conn: sqlite3.Connection, vehicle_id: int, row_id: int, values: dict) -> dict:
    """A date or time a person changes is theirs from then on: late positions of the drive never write over it (trips.py), and a suggested start is done with.
    The same for the driver. The marks are no fields of the form (a form would reset them); they come with the values of the save."""
    old = conn.execute(
        "SELECT date, start_time, end_time, end_date, driver FROM trips WHERE id = ? AND vehicle_id = ?", (row_id, vehicle_id)
    ).fetchone()
    changed = {k for k in ("date", "start_time", "end_time", "end_date") if old is not None and k in values and values[k] != old[k]}
    if changed & {"date", "start_time"}:  # (the date of a trip is that of its start)
        values = {**values, "start_manual": 1, "start_est": None}
    if changed & {"end_time", "end_date"}:
        values = {**values, "end_manual": 1}
    if old is not None and "driver" in values and (values["driver"] or "") != (old["driver"] or ""):
        values = {**values, "driver_manual": 1}
    return values


def _counter_prepare(values: dict) -> dict:
    start, end = values.get("start_km"), values.get("end_km")
    if start is None:
        raise FormError("err.required", "f.start_km")
    if end is not None and end < start:
        raise FormError("err.km_order", "f.end_km")
    if values.get("end_date") and values.get("start_date") and values["end_date"] < values["start_date"]:
        raise FormError("err.date_order", "f.end_date")
    return values


COUNTER_KINDS = ("tax", "business", "private", "other")
SEASONS = ("summer", "winter", "allseason")
TRIP_CATEGORIES = tripnames.BUILTIN  # the categories every installation begins with; the list itself is the person's (tripnames.py)
KINDS = ("inspection", "service", "insurance", "tax", "contract", "other")
FUEL_TYPES = ("petrol", "diesel", "lpg", "cng", "hybrid", "electric")
# The energies of a car. FUEL_CHOICES is what the form offers as the FIRST energy; "hybrid" is an older choice (a hybrid is a petrol or diesel car - and a plug-in hybrid has
# electricity as its second energy), it stays valid for the cars that have it and is shown in the form only for them.
FUEL_CHOICES = ("petrol", "diesel", "lpg", "cng", "electric")
# What a car can have as its SECOND energy, by its first (the vehicle form offers only these once the first is chosen; docs/guide.md, "Cars with two energies"):
#   petrol / diesel + gas (a bi-fuel conversion or a bivalent car) or + electricity (a plug-in hybrid);
#   gas (LPG, CNG) + petrol (the petrol tank of a car that runs on gas);
#   electric + petrol (a range extender: a small petrol engine that makes the current; there is no such series car with diesel);
#   hybrid (older cars) + electricity.
SECOND_OF = {
    "petrol": ("lpg", "cng", "electric"),
    "diesel": ("lpg", "cng", "electric"),
    "lpg": ("petrol",),
    "cng": ("petrol",),
    "electric": ("petrol",),
    "hybrid": ("electric",),
}
SECOND_FUELS = tuple(
    f for f in FUEL_TYPES if any(f in seconds for seconds in SECOND_OF.values())
)  # every energy that is offered as a second one, in the order of the first list
FUEL_ICON = {"petrol": "gas-station", "diesel": "oil", "lpg": "water-percent", "cng": "fuel", "hybrid": "sync", "electric": "ev-station"}


def fuel_icon(fuel: str, kind: str = "main") -> str:
    """The symbol of an energy - one definition for the tiles of the vehicle form and the tabs of the fuel page. Electricity as the SECOND energy is drawn from a
    socket: the plug with the battery."""
    if fuel == "electric" and kind == "second":
        return "power-plug-battery"
    return FUEL_ICON.get(fuel, "gas-station")


DRIVETRAINS = ("fwd", "rwd", "awd")
ENV_BADGES = (
    "green",
    "yellow",
    "red",
    "none",
)  # the environmental badge (the German "Umweltplakette"): its own thing, not the emission class
PLUGS_AC = ("type2", "type1", "nacs")  # the plug of the car for normal (AC) charging points
PLUGS_DC = ("ccs", "chademo", "nacs")  # the plug of the car for fast (DC) charging points; NACS (Tesla) does both
TRANSMISSIONS = ("manual", "automatic", "dct", "cvt")
BODY_TYPES = ("sedan", "wagon", "hatchback", "suv", "coupe", "convertible", "van", "pickup")
# the European emission standards as they are printed in the papers of a car: the same words in every language. The key is what is stored.
EMISSION_CLASSES = {
    f"euro{k}": f"Euro {n}"
    for k, n in (
        ("1", "1"),
        ("2", "2"),
        ("3", "3"),
        ("4", "4"),
        ("5", "5"),
        ("5a", "5a"),
        ("5b", "5b"),
        ("6", "6"),
        ("6b", "6b"),
        ("6c", "6c"),
        ("6d_temp", "6d-TEMP"),
        ("6d", "6d"),
        ("6e", "6e"),
        ("7", "7"),
    )
}

SERVICE = Entity(
    key="service",
    table="service",
    title="service.title",
    fields=(
        Field("date", "date", "f.date", required=True),
        Field("odometer_km", "int", "f.odometer", dim="dist", step="1"),
        Field("title", "text", "f.work", required=True),
        Field("workshop", "text", "f.workshop"),
        Field("cost", "float", "f.cost", money=True),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    empty_hint="service.empty",
)

APPOINTMENTS = Entity(
    key="appointments",
    table="appointments",
    title="appointments.title",
    fields=(
        Field("kind", "choice", "f.kind", choices=KINDS, default="inspection"),
        Field("title", "text", "f.title", required=True),
        Field("due_date", "month_or_date", "f.due", required=True),
        # the four fields of a repetition are drawn as ONE block under the date (_macros.html: repeat_fields)
        Field("repeat_unit", "choice", "f.repeat", choices=repeat.UNITS, show=False, grouped=True),
        Field("repeat_every", "int", "f.repeat_every", show=False, step="1", grouped=True),
        Field("repeat_until", "date", "f.repeat_until", show=False, grouped=True),
        Field("repeat_from_done", "bool", "f.repeat_from_done", show=False, grouped=True),
        Field("notes", "textarea", "f.notes", show=False),
        Field("done", "bool", "f.done"),
    ),
    order="done ASC, due_date ASC",
    prepare=_appointment_prepare,
    after=_appointment_after,
    empty_hint="appointments.empty",
)

MODS = Entity(
    key="mods",
    table="mods",
    title="mods.title",
    fields=(
        Field("date", "date", "f.date", required=True),
        Field("odometer_km", "int", "f.odometer", dim="dist", step="1"),
        Field("title", "text", "f.work", required=True),
        Field("cost", "float", "f.cost", money=True),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    empty_hint="mods.empty",
)

FUEL = Entity(
    key="fuel",
    table="fuel",
    title="fuel.title",
    fields=(
        Field("date", "date", "f.date", required=True),
        Field("odometer_km", "int", "f.odometer", dim="dist", step="1"),
        Field("amount", "float", "f.amount", dim="vol"),
        Field("price_per_unit", "float", "f.price_unit", step="0.001", dim="price_vol"),
        Field("price_total", "float", "f.price_total", step="0.01", money=True),
        Field("full_tank", "bool", "f.full_tank", default=1),
        Field("fuel_kind", "choice", "f.fuel_kind", choices=("main", "second"), default="main", show=False),
        Field("station", "text", "f.station", show=False),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    order="date DESC, COALESCE(odometer_km, 0) DESC, id DESC",
    prepare=_fuel_prepare,
    empty_hint="fuel.empty",
)

TIRES = Entity(
    key="tires",
    table="tires",
    title="tires.title",
    fields=(
        Field("name", "text", "f.name", required=True),
        Field("season", "choice", "f.season", choices=SEASONS, default="summer"),
        Field("size", "text", "f.size"),
        Field("storage", "text", "f.storage"),
        Field("rear_size", "text", "f.rear_size", show=False),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    order="mounted DESC, id ASC",
    row_actions=("mount",),
    empty_hint="tires.empty",
)


def _task_prepare(values: dict) -> dict:
    """The symbol of a job is one of the offered ones or none (then it follows the title)."""
    from . import icons

    if values.get("icon") not in icons.JOB_ICONS:
        values["icon"] = None
    return values


TASKS = Entity(
    key="tasks",
    table="tasks",
    title="tasks.title",
    fields=(
        Field("title", "text", "f.title", required=True),
        Field("interval_km", "int", "f.interval_km", dim="dist", step="1"),
        Field("interval_months", "int", "f.interval_months", step="1"),
        Field("keywords", "text", "f.keywords", show=False),
        Field("last_date", "date", "f.last_date"),
        Field("last_km", "int", "f.last_km", dim="dist", step="1"),
        Field(
            "muted", "bool", "f.muted", show=False
        ),  # (the form asks the other way round: *Activate reminders* - yes / no; it posts muted = 0 for yes)
        Field("notes", "textarea", "f.notes", show=False),
        Field(
            "icon", "text", "f.icon", show=False
        ),  # the symbol the person chose for the job (icons.JOB_ICONS); none = it follows the title (task_icon)
    ),
    order="title COLLATE NOCASE",
    row_actions=("done",),
    empty_hint="tasks.empty",
    prepare=_task_prepare,
)

TRIPS = Entity(
    key="trips",
    table="trips",
    title="trips.title",
    fields=(
        Field("date", "date", "f.date", required=True),
        Field("start_time", "time", "f.start_time", show=False),
        Field("end_time", "time", "f.end_time", show=False),
        Field("end_date", "date", "f.end_date", show=False),
        Field("start_km", "int", "f.start_km", dim="dist", step="1"),
        Field("end_km", "int", "f.end_km", dim="dist", step="1"),
        Field("start_place", "text", "f.start_place"),
        Field("end_place", "text", "f.end_place"),
        Field("category", "choice", "f.category", choices=TRIP_CATEGORIES, default="private"),
        Field("purpose", "text", "f.purpose"),
        Field("driver", "text", "f.driver"),
    ),
    prepare=_trip_prepare,
    order="date DESC, start_time DESC, id DESC",  # (a corrected time moves the trip to where it belongs)
    list_extra=("distance_km",),
    empty_hint="trips.empty",
)

COUNTERS = Entity(
    key="counters",
    table="counters",
    title="counters.title",
    fields=(
        Field("name", "text", "f.name", required=True),
        Field("kind", "choice", "f.kind", choices=COUNTER_KINDS, default="tax"),
        Field("start_date", "date", "f.start_date", required=True),
        Field("start_km", "int", "f.start_km", dim="dist", required=True, step="1"),
        Field("end_date", "date", "f.end_date"),
        Field("end_km", "int", "f.end_km", dim="dist", step="1"),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    order="start_date DESC, id DESC",
    prepare=_counter_prepare,
    list_extra=("driven_km",),
    empty_hint="counters.empty",
)

PARTS = Entity(
    key="parts",
    table="parts",
    title="parts.title",
    fields=(
        Field("date", "date", "f.purchase_date", required=True),
        Field("name", "text", "f.part", required=True),
        Field("part_number", "text", "f.part_number"),
        Field("manufacturer", "text", "f.manufacturer", show=False),
        Field("shop", "text", "f.shop"),
        Field("quantity", "float", "f.quantity", show=False),
        Field("cost", "float", "f.cost", money=True),
        Field("installed", "bool", "f.installed"),
        Field("installed_km", "int", "f.installed_km", dim="dist", step="1", show=False),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    empty_hint="parts.empty",
)


INSURANCE_FIELDS = (  # what only an insurance has (migration 84); another kind of cost keeps none of it
    "provider",
    "contract_no",
    "cover",
    "deductible_partial",
    "deductible_full",
    "sf_class",
    "annual_km",
    "contract_end",
    "notice_months",
    "tariff",
    "parking",
    "usage",
    "workshop_tie",
    "protected",
)
INSURANCE_COVER = ("liability", "partial", "full")
CONTRACT_KINDS = ("leasing", "finance", "rent")  # the kinds of fixed costs that have a contract of their own (migration 85)
END_KINDS = (
    "insurance",
    *CONTRACT_KINDS,
)  # the kinds of fixed costs whose contract has an end that can be kept as an appointment (migration 86)
CONTRACT_FIELDS = ("lessor", "lease_no", "lease_end", "lease_km", "excess_km_price", "down_payment", "final_payment")


def cancel_by(row) -> str | None:
    """The last day to give notice of an insurance (the end of its term, ``notice_months`` before), as an ISO date; None when either is not known."""
    from . import invoice_insurance

    end, months = row["contract_end"], row["notice_months"]
    return invoice_insurance.before(end, months) if end and months else None


def fixed_end(row) -> tuple[str, str] | None:
    """The day a contract of a fixed cost has to be thought of, and what it is: ``(ISO day, "end" | "cancel")`` - the end of a leasing, a financing, a rent; for an
    insurance the last day to give notice (``cancel_by``), else the end of its term. None when the contract names no day."""
    if row["cost_kind"] in CONTRACT_KINDS:
        return (row["lease_end"], "end") if row["lease_end"] else None
    if row["cost_kind"] == "insurance":
        by = cancel_by(row)
        if by:
            return by, "cancel"
        return (row["contract_end"], "end") if row["contract_end"] else None
    return None


def sync_end_appointment(conn: sqlite3.Connection, vehicle_id: int, fixed_id: int) -> None:
    """Keep the appointment of the end of a contract (``fixed_costs.remind``): made when the cost says so and names a day that has not passed, made again (date,
    title) when the cost is saved again, taken away when the switch goes off or the day goes. A done one stays as it is. Its kind is ``contract``: the reminders
    tell it two months and one month before (summary.CONTRACT_SOON_DAYS, notify)."""
    from . import config, i18n

    row = conn.execute("SELECT * FROM fixed_costs WHERE id = ? AND vehicle_id = ?", (fixed_id, vehicle_id)).fetchone()
    link = conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? AND fixed_id = ?", (vehicle_id, fixed_id)).fetchone()
    found = fixed_end(row) if row is not None and row["remind"] else None
    if found is None:
        if link is not None and not link["done"]:
            conn.execute("DELETE FROM appointments WHERE id = ?", (link["id"],))
        return
    day, which = found
    title = i18n.translator(config.language())("fixed.appt_cancel" if which == "cancel" else "fixed.appt_end", title=row["title"])
    if link is not None:
        reopen = link["due_date"] != day  # a new day is a new occasion
        conn.execute(
            "UPDATE appointments SET title = ?, due_date = ?, done = CASE WHEN ? THEN 0 ELSE done END WHERE id = ?",
            (title, day, reopen, link["id"]),
        )
    elif day >= date.today().isoformat():
        conn.execute(
            "INSERT INTO appointments(vehicle_id, kind, title, due_date, fixed_id) VALUES (?, 'contract', ?, ?, ?)",
            (vehicle_id, title, day, fixed_id),
        )


def _fixed_prepare(values: dict) -> dict:
    if values.get("cost") is None or values["cost"] <= 0:
        raise FormError("err.positive", "f.fixed_cost")
    if values.get("cost_kind") != "insurance":  # the insurance details belong to an insurance only
        for name in INSURANCE_FIELDS:
            values[name] = 0 if name in ("workshop_tie", "protected") else None
    if values.get("cost_kind") not in END_KINDS:  # only a contract has an end to be reminded of
        values["remind"] = 0
    if values.get("cost_kind") not in CONTRACT_KINDS:  # the contract details belong to a leasing, a financing or a rent only
        for name in CONTRACT_FIELDS:
            values[name] = None
    if values.get("every") == "once":
        values["end_date"] = None  # a single payment has no end
    elif values.get("end_date") and values.get("start_date") and values["end_date"] < values["start_date"]:
        raise FormError("err.date_order", "f.last_due")
    return values


FIXED_KINDS = ("tax", "insurance", "leasing", "finance", "rent", "plan", "services", "parking", "toll", "club", "other")
FIXED_EVERY = ("year", "halfyear", "quarter", "month", "once")  # how often it is paid; "once" = a single payment on the first due date

FIXED = Entity(
    key="fixed",
    table="fixed_costs",
    title="fixed.title",
    fields=(
        Field("title", "text", "f.name", required=True),
        Field("cost_kind", "choice", "f.cost_kind", choices=FIXED_KINDS, default="tax"),
        Field("cost", "float", "f.fixed_cost", required=True, step="0.01", money=True),
        Field("every", "choice", "f.every", choices=FIXED_EVERY, default="year"),
        Field("start_date", "date", "f.first_due", required=True),
        Field("end_date", "date", "f.last_due"),
        Field("provider", "text", "f.provider", only="insurance"),
        Field("contract_no", "text", "f.contract_no", only="insurance"),
        Field("cover", "choice", "f.cover", choices=INSURANCE_COVER, only="insurance", blank=True),
        Field("deductible_partial", "float", "f.deductible_partial", step="0.01", money=True, only="insurance"),
        Field("deductible_full", "float", "f.deductible_full", step="0.01", money=True, only="insurance"),
        Field("sf_class", "text", "f.sf_class", only="insurance"),
        Field("annual_km", "int", "f.annual_km", dim="dist", only="insurance"),
        Field("contract_end", "date", "f.contract_end", only="insurance"),
        Field("notice_months", "int", "f.notice_months", only="insurance", show=False),
        Field("tariff", "text", "f.tariff", only="insurance", show=False),
        Field("parking", "text", "f.parking", only="insurance", show=False),
        Field("usage", "text", "f.usage", only="insurance", show=False),
        Field("workshop_tie", "bool", "f.workshop_tie", only="insurance"),
        Field("protected", "bool", "f.protected", only="insurance"),
        Field("lessor", "text", "f.lessor", only="contract"),
        Field("lease_no", "text", "f.lease_no", only="contract"),
        Field("lease_km", "int", "f.lease_km", dim="dist", only="contract"),
        Field("excess_km_price", "float", "f.excess_km_price", step="0.01", money=True, only="contract"),
        Field("down_payment", "float", "f.down_payment", step="0.01", money=True, only="contract"),
        Field("final_payment", "float", "f.final_payment", step="0.01", money=True, only="contract"),
        Field("lease_end", "date", "f.lease_end", only="contract"),
        Field("remind", "bool", "f.remind_end", only="end", default=True),
        Field("notes", "textarea", "f.notes", show=False),
    ),
    order="start_date DESC, id DESC",
    prepare=_fixed_prepare,
    empty_hint="fixed.empty",
)

ENTITIES: dict[str, Entity] = {e.key: e for e in (SERVICE, APPOINTMENTS, MODS, FUEL, TIRES, TASKS, TRIPS, COUNTERS, PARTS, FIXED)}


def insert(conn: sqlite3.Connection, entity: Entity, vehicle_id: int, values: dict) -> int:
    cols = ["vehicle_id", *values.keys()]
    sql = f"INSERT INTO {entity.table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})"
    new_id = conn.execute(sql, [vehicle_id, *values.values()]).lastrowid
    if entity.after:
        entity.after(conn, vehicle_id, new_id, None)
    if entity.table == "fixed_costs":
        sync_end_appointment(conn, vehicle_id, new_id)
    return new_id


def update(conn: sqlite3.Connection, entity: Entity, vehicle_id: int, row_id: int, values: dict) -> None:
    was_done = None
    if entity.after:  # what the row was before this save: the hook acts on a CHANGE (done just now), not on a row that was saved again
        before = conn.execute(f"SELECT done FROM {entity.table} WHERE id = ? AND vehicle_id = ?", (row_id, vehicle_id)).fetchone()
        was_done = bool(before["done"]) if before else None
    if entity.table == "trips":
        values = _trip_hand_times(conn, vehicle_id, row_id, values)
    if entity.table == "trips" and "distance_km" not in values:
        conn.execute(
            "UPDATE trips SET distance_km = NULL WHERE id = ? AND vehicle_id = ? AND start_km IS NOT NULL AND end_km IS NOT NULL",
            (row_id, vehicle_id),
        )  # (the distance was made from the two odometer readings, and they are gone now)
    sets = ", ".join(f"{k} = ?" for k in values)
    conn.execute(
        f"UPDATE {entity.table} SET {sets} WHERE id = ? AND vehicle_id = ?",
        [*values.values(), row_id, vehicle_id],
    )
    if entity.after and was_done is not None:
        entity.after(conn, vehicle_id, row_id, was_done)
    if entity.table == "fixed_costs":
        sync_end_appointment(conn, vehicle_id, row_id)


def delete(conn: sqlite3.Connection, entity: Entity, vehicle_id: int, row_id: int) -> None:
    conn.execute(f"DELETE FROM {entity.table} WHERE id = ? AND vehicle_id = ?", (row_id, vehicle_id))
    # What was made from a contract goes with it: its appointment of the end, open or done (owner 2026-12-06: delete completely).
    if entity.table == "fixed_costs":
        conn.execute("DELETE FROM appointments WHERE vehicle_id = ? AND fixed_id = ?", (vehicle_id, row_id))
    # What the car MEASURED for the entry goes with it, too (owner 2026-12-06, 'Ja, auch weg'): the charge behind a charge entry (its power curve goes by the foreign
    # key) and the positions a trip was made from. Nothing in these tables has a foreign key to the entry, and its number comes again for a NEW entry or trip - a
    # leftover would attach to that one.
    if entity.table == "fuel":
        conn.execute("DELETE FROM charge_sessions WHERE vehicle_id = ? AND fuel_id = ?", (vehicle_id, row_id))
    elif entity.table == "trips":
        conn.execute("DELETE FROM vehicle_track WHERE vehicle_id = ? AND trip_id = ?", (vehicle_id, row_id))
    # A paper that an older version kept next to this entry (it was booked as it) goes WITH it: what is deleted is deleted and gone (owner 2026-12-06). It must not
    # become a paper that waits to be booked again - a paper is only read, and it is thrown away when its entry is saved or the person cancels (invoice_book.finish).
    for doc in conn.execute(
        "SELECT * FROM documents WHERE vehicle_id = ? AND booked_table = ? AND booked_id = ?", (vehicle_id, entity.table, row_id)
    ).fetchall():
        docfiles.drop(conn, vehicle_id, doc)  # its file and its place in the explorer
        conn.execute("DELETE FROM documents WHERE id = ?", (doc["id"],))


def count(conn: sqlite3.Connection, entity: Entity, vehicle_id: int) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {entity.table} WHERE vehicle_id = ?", (vehicle_id,)).fetchone()[0]


def rows(conn: sqlite3.Connection, entity: Entity, vehicle_id: int, page: int = 1, edit_id: int | None = None) -> list[sqlite3.Row]:
    """One page of records, in the entity's order. A record being edited is always included, even from another page."""
    found = conn.execute(
        f"SELECT * FROM {entity.table} WHERE vehicle_id = ? ORDER BY {entity.order} LIMIT ? OFFSET ?",
        (vehicle_id, lists.size(), (max(page, 1) - 1) * lists.size()),
    ).fetchall()
    if edit_id is not None and all(r["id"] != edit_id for r in found):
        extra = conn.execute(f"SELECT * FROM {entity.table} WHERE vehicle_id = ? AND id = ?", (vehicle_id, edit_id)).fetchone()
        if extra is not None:
            found.insert(0, extra)
    return found


def previous_date(conn: sqlite3.Connection, entity: Entity, vehicle_id: int, page: int, date_key: str) -> str | None:
    """The date of the record just before the batch of ``page`` (so a group continuing over the border gets no second heading)."""
    if page <= 1:
        return None
    row = conn.execute(
        f"SELECT {date_key} FROM {entity.table} WHERE vehicle_id = ? ORDER BY {entity.order} LIMIT 1 OFFSET ?",
        (vehicle_id, (page - 1) * lists.size() - 1),
    ).fetchone()
    return row[0] if row else None


__all__ = ["ENTITIES", "Entity", "Field", "FormError", "parse_form"]


# the icon of an extra-work card follows what the job is about (words in English and German; anything else gets the wrench)
TASK_ICONS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("brake", "brems"), "car-brake-parking"),
    (("oil", "öl"), "oil"),
    (("battery", "batterie", "akku"), "battery"),
    (("tyre", "tire", "reifen"), "tires"),
    (("filter",), "engine-outline"),
    (("coolant", "kühl", "antifreeze", "frost"), "water-percent"),
    (("spark", "glow", "zünd", "glüh", "bulb", "lamp", "light", "licht", "birne"), "lightning-bolt"),
    (("gearbox", "getriebe", "dsg", "atf", "clutch", "kupplung"), "car-shift-pattern"),
    (("belt", "riemen"), "timer-outline"),
    (("fuel", "diesel", "kraftstoff", "tank"), "gas-station"),
    (("cabin", "pollen", "innenraum", "klima", "air con"), "snowflake"),
    (("wash", "wasch", "clean", "reinig", "polish", "wax"), "water-percent"),
    (("inspection", "tüv", "hu ", "service"), "wrench"),
)


def job_icon(row) -> str:
    """The symbol of a job (a row of ``tasks``): the one the person chose, else the one that follows its title."""
    from . import icons

    if row["icon"] in icons.JOB_ICONS:
        return row["icon"]
    return task_icon(row["title"] or "", row["keywords"] or "")


def task_icon(title: str, keywords: str = "") -> str:
    text = f"{title} {keywords}".lower()
    for words, icon in TASK_ICONS:
        if any(w in text for w in words):
            return icon
    return "wrench"


# The lists of entries are pages of their own: ``/v/<car>/fuel``, ``/v/<car>/service``, ... (flat, one name each). A route says ``{key:entity}``: the name must be
# one of the lists above, so every other page of a car (``/v/<car>/security``, ``/map``, ``/fuel/import`` ...) is never taken by the generic route.
from starlette.convertors import Convertor, register_url_convertor  # noqa: E402

URL_NAME = {
    "tasks": "maintenance"
}  # the name in the address where it differs from the key of the list (the key stays: data, API, switches)
KEY_OF_URL = {name: key for key, name in URL_NAME.items()}


def url_name(key: str) -> str:
    """The name of a list in the address: ``/v/<car>/<name>``."""
    return URL_NAME.get(key, key)


def key_of_url(name: str) -> str:
    """The key of a list for the name in the address."""
    return KEY_OF_URL.get(name, name)


class _EntityKey(Convertor):
    regex = "|".join(sorted((url_name(k) for k in ENTITIES), key=len, reverse=True))

    def convert(self, value: str) -> str:
        return value

    def to_string(self, value: str) -> str:
        return value


register_url_convertor("entity", _EntityKey())
