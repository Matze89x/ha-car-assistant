"""Home widgets: a fixed set of uniform tiles in one grid, arranged per vehicle.

Each widget is a template in `templates/widgets/<key>.html`; the template decides itself whether there is anything to show
(a widget without data renders nothing). A widget is "s" (one of two grid columns) or "m" (the full row). Widgets that
integrations and plugins bring along will be registered here later.
"""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
from dataclasses import dataclass, replace

from . import config, db, i18n, rights, tripnames


@dataclass(frozen=True)
class Widget:
    key: str
    size: str  # "s" | "m"
    icon: str
    chip: str
    title: str  # translation key
    module: str | None = None  # the module that has to be enabled for the widget to show
    on: bool = True
    options: tuple[tuple[str, tuple[str, ...]], ...] = ()  # settings of the widget: (key, choices), the first choice is the default
    values: tuple[tuple[str, str], ...] = ()  # what the user chose (saved per car)
    label: str = ""  # a title that is not a translation key (a widget of an integration)
    template: str = ""  # the widget template when it is not widgets/<key>.html
    ref: str = ""  # what the template shows (a reminder of an integration)
    fixed: bool = False  # always the full row: it cannot be made small
    top: bool = False  # a widget that has not been arranged yet stands first (it shows only while it has something to say)

    @property
    def opts(self) -> dict[str, str]:
        """Every option with its current value (the default when nothing was chosen)."""
        chosen = dict(self.values)
        return {key: chosen.get(key, choices[0] if choices else "") for key, choices in self.options}

    @property
    def design(self) -> str:
        return self.opts.get("design", "")

    @property
    def options_json(self) -> str:
        """For the page: [{"key", "choices", "value"}] (the editor builds its settings window from it)."""
        return json.dumps([{"key": k, "choices": list(c), "value": self.opts[k]} for k, c in self.options])


# The amount of information a tile shows: the standard first (it is the default), the essentials only, or every row there is. The tile carries all its rows,
# the level hides some of them in the stylesheet (``.wd-lv2`` ...), so a change shows at once.
DETAIL = ("normal", "simple", "detailed")
LEVELS = (("detail", DETAIL),)
# Driving style: whose drives the tile is about - everybody's, those of the person who looks ("me"), or those of one driver ("d:<name>"). The names are the
# drivers on the drives of the car (registry()); without any, there is nothing to choose.
WHO = ("all", "me")
# From when on a tile is there at all ("from"): always (the default), or only when there is something to say. The template marks a tile that has nothing
# to say for a choice (an empty ``wd-calm-<choice>``), the stylesheet hides it - while the page is edited it stays, pale, so the choice can be changed.
SHOW_FROM = ("always", "d90", "d30", "d14", "d7")  # Appointments: the next date at most this many days away (an overdue one always counts)
DEEP_COUNT = ("auto", "3", "5", "8", "12", "all")  # Workshop and Appointments: how many rows the detailed level shows
SHOW_WORK = ("always", "w90", "w30", "over")  # Workshop: a job within 90 days / 3000 km, within 30 days / 1000 km, or only overdue ones
SHOW_WARN = ("always", "warn")  # Security: only with something open, a message or a fault code
SOOT_WARN = (
    "off",
    "10",
    "15",
    "20",
    "25",
    "30",
    "40",
)  # Soot filter: the grams from which the tile turns yellow (off = no limit of one's own)
SOOT_RED = ("off", "30", "40", "50", "60", "80")  # ... and from which it turns red
ASH_MAX = ("off", "40", "60", "80", "100")  # the ash of the oil, in grams, at which the filter is full of it
REGEN_KM = (
    "off",
    "300",
    "400",
    "500",
    "600",
    "700",
    "800",
    "1000",
    "1200",
)  # about every how many km a regeneration comes, until the app saw one
SHOW_LEVEL = ("always", "p50", "p25", "p15")  # Fuel: only below this level (a car that reports no level always shows it)

REGISTRY: tuple[Widget, ...] = (
    Widget("messages", "m", "alert", "c6", "vm.title", options=(("columns", ("auto", "one", "two")),)),
    Widget("security", "s", "security", "c2", "tab.security", "security", options=(*LEVELS, ("from", SHOW_WARN))),
    Widget(
        "service", "s", "toolbox", "c4", "bundle.service", "service", options=(*LEVELS, ("from", SHOW_WORK), ("count", DEEP_COUNT))
    ),  # the Workshop: what is coming of the plan (the key stays: saved layouts keep their place)
    Widget(
        "appointments",
        "s",
        "calendar",
        "c6",
        "tab.appointments",
        "appointments",
        options=(*LEVELS, ("from", SHOW_FROM), ("count", DEEP_COUNT)),
    ),
    Widget(
        "odometer", "m", "counter", "c3", "f.odometer", on=False, options=(("design", ("tile", "drums", "plate")),)
    ),  # the plate under the car is the odometer; the widget is an extra look. The first look is the standard: the plain figure ("tile", shown as *Text*)
    Widget("trips", "s", "route", "c7", "tile.last_trip", "trips", options=LEVELS),
    Widget(
        "drivestyle", "s", "steering", "c3", "ds.title", "trips", options=LEVELS
    ),  # how the car is driven (drivestyle.py); nothing until there are recorded drives
    Widget(
        "shorttrips", "s", "map-marker-distance", "c4", "kt.title", "trips", options=LEVELS
    ),  # the short trips of a DIESEL car (shorttrips.py); not offered to any other car, nothing until there are trips
    Widget(
        "dpf",
        "s",
        "cloud-outline",
        "c4",
        "dpf.title",
        options=(*LEVELS, ("soot_warn", SOOT_WARN), ("soot_red", SOOT_RED), ("ash_max", ASH_MAX), ("regen_km", REGEN_KM)),
    ),  # the soot filter of a DIESEL car (soot.py); not offered to any other car, nothing until the car reports a value
    Widget(
        "battery", "s", "car-battery", "c3", "bat.title", options=LEVELS
    ),  # the 12 V battery (battery12.py): nothing until the car reports it
    Widget("powertrain", "s", "engine", "c4", "wd.powertrain", options=LEVELS),  # engine and gearbox (cardata.py): nothing until reported
    Widget("fuel", "s", "fuel", "c1", "nav.fuel", "fuel", options=(*LEVELS, ("from", SHOW_LEVEL))),
    Widget(
        "traffic", "s", "swap-vertical", "c5", "tr.wd_title", "trips", options=LEVELS
    ),  # the data that goes in and out for the car, per 100 km (traffic.py); nothing until something was counted
    Widget("fuel_avg", "s", "chart", "c5", "tile.avg", "fuel", options=LEVELS),
    Widget(
        "wallbox", "s", "plug", "c6", "wb.title", "fuel"
    ),  # a charging point and a car that charges (a card of the Charging page, a tile here); nothing without data
    Widget("quick", "m", "plus", "c2", "wd.quick", on=False, fixed=True),  # buttons to enter something without looking for its page
    Widget("costs", "s", "chart", "c4", "wd.costs", "report", on=False),  # what the car cost this month and this year
    Widget(
        "attention",
        "m",
        "calendar-clock",
        "c6",
        "overview.attention",
        on=False,  # the same things already stand in the tiles of their own pages; this list over all of them is for those who want it
        fixed=True,
        options=(("columns", ("auto", "one", "two")), *LEVELS),
    ),
    Widget(
        "car_data", "m", "gauge", "c5", "cd.title", fixed=True, options=(("channels", ()),)
    ),  # no choices = a list the person ticks (empty: automatic)
    Widget("location", "m", "map-marker-radius", "c7", "loc.title", fixed=True),
)
BY_KEY = {w.key: w for w in REGISTRY}
AREA_OF_TILE = {"messages": "security", "location": "map"}  # tiles without a ``module`` that still show what one function holds
# tiles that are the car itself: who sees the car sees them (what they hold of a function is left out at the source: status.AREA_VALUES)
TILES_OF_THE_CAR = ("odometer", "dpf", "battery", "powertrain", "quick", "attention", "car_data")


def dynamic(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[Widget]:
    """Widgets that running integrations bring along: one tile per reminder rule. A plan you make yourself (the additive plan) is a wide widget that
    stands first until it is moved; it shows only while it has something to say."""
    from . import reminders

    return [
        Widget(
            f"x-{r['addon_id']}-{r['id']}",
            "m" if r.get("editable") else "s",
            r["icon"],
            "c4",
            "",
            label=r["title"],
            template="x_reminder",
            ref=f"{r['addon_id']}-{r['id']}",
            top=bool(r.get("editable")),
        )
        for r in reminders.running(conn, vehicle_id, installed)
    ]


def tiles(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[Widget]:
    """The value tiles of running plugins and integrations (``tiles`` of their plugin.json): shown only while there is a value."""
    from . import addons, config

    lang = config.language()
    out = []
    for a in addons.list_for(conn, vehicle_id) if installed is None else installed:
        if a["missing"] or not a["active"]:
            continue
        for t in a["m"].get("tiles", []):
            label = ((t.get("l10n") or {}).get(lang) or {}).get("label") or t["label"]
            out.append(
                Widget(
                    f"x-tile-{a['addon_id']}-{t['id']}",
                    "s",
                    t["icon"],
                    "c5",
                    "",
                    label=label,
                    template="x_tile",
                    ref=f"{a['addon_id']}-{t['id']}",
                )
            )
    return out


def tile_unit(tile: dict) -> str:
    """The unit of a value tile in the language of the app: the plugin's own translation (``l10n`` -> ``unit``) first, else a word the app knows
    (days, hours, minutes ... in every language the app has), else the unit as it was written."""
    from . import config, i18n

    lang = config.language()
    unit = tile.get("unit", "")
    own = ((tile.get("l10n") or {}).get(lang) or {}).get("unit")
    if own:
        return own
    key = f"unit.{unit.strip().lower()}"
    word = i18n.translator(lang)(key)
    return unit if word == key else word


def gear_word(raw, text: str) -> str:
    """``gear`` is a number on the wire; on a page -1 and 0 are the letters R and N (as in *Vehicle data*)."""
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return text
    return "R" if value < 0 else "N" if value == 0 else text


def tile_values(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> dict[str, dict]:
    """The current value of every value tile of the car: ``{"<addon>-<id>": {"text", "updated"}}``."""
    from . import addons, connectors, rowsio

    signals = {
        r["name"]: (r["value"], r["updated"])
        for r in conn.execute("SELECT name, value, updated FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))
    }
    channel = connectors.channel_reader(conn, vehicle_id)
    t = i18n.translator(config.language())
    out = {}
    for a in addons.list_for(conn, vehicle_id) if installed is None else installed:
        mine = rowsio.with_rows(conn, vehicle_id, a["addon_id"], signals) if a["m"].get("tiles") else signals
        for tile in a["m"].get("tiles", []):
            found = mine.get(tile["signal"]) if "signal" in tile else channel(tile["data"])
            if not found or found[0] in (None, ""):
                continue
            text = found[0]
            if "decimals" in tile:
                with contextlib.suppress(ValueError):  # not a number: shown as it is
                    text = f"{float(text):.{tile['decimals']}f}"
            text = i18n.state_word(text, t) or text
            if tile.get("data") == "gear":
                text = gear_word(found[0], text)
            out[f"{a['addon_id']}-{tile['id']}"] = {"text": text[:40], "unit": tile_unit(tile), "updated": found[1]}
    return out


def registry(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> tuple[Widget, ...]:
    from . import addons, energy

    if installed is None:
        installed = addons.list_for(conn, vehicle_id)
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    shown = tuple(
        w for w in REGISTRY if w.key not in ("shorttrips", "dpf") or (vehicle is not None and energy.has(vehicle, "diesel"))
    )  # (only a diesel has short trips and a soot filter to watch)
    off = rights.hidden_modules(conn, vehicle_id)  # (tiles that belong to a function without naming it: WIDGET_AREA)
    shown = tuple(w for w in shown if AREA_OF_TILE.get(w.key) not in off and w.module not in off)
    if hidden := rights.hidden_packages(conn, vehicle_id):
        installed = [a for a in installed if a["addon_id"] not in hidden]
    if names := tripnames.driven(conn, vehicle_id):
        who = ("who", (*WHO, *(f"d:{name}" for name in names)))
        shown = tuple(replace(w, options=(who, *w.options)) if w.key == "drivestyle" else w for w in shown)
    return (*shown, *dynamic(conn, vehicle_id, installed), *tiles(conn, vehicle_id, installed))


LIST_VALUE = re.compile(r"[a-z0-9_.]{1,80}(,[a-z0-9_.]{1,80})*")  # (a dot: one door or light, an own channel)


def _setting(vehicle_id: int) -> str:
    return f"home.widgets.{vehicle_id}"


def layout(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[Widget]:
    """All widgets of a vehicle's Home in display order, with the saved size and visibility; new registry widgets come last."""
    try:
        saved = json.loads(db.get_setting(conn, _setting(vehicle_id), "[]") or "[]")
    except ValueError:
        saved = []
    reg = registry(conn, vehicle_id, installed)
    by_key = {w.key: w for w in reg}
    out: list[Widget] = []
    seen: set[str] = set()
    for item in saved if isinstance(saved, list) else []:
        if not isinstance(item, dict) or item.get("k") not in by_key or item["k"] in seen:
            continue
        base = by_key[item["k"]]
        seen.add(base.key)
        saved_opts = item.get("o") if isinstance(item.get("o"), dict) else {}
        if "d" in item:  # older saves kept the look as "d"
            saved_opts = {"design": item["d"], **saved_opts}
        values = tuple((k, saved_opts[k]) for k, choices in base.options if _valid(saved_opts.get(k), choices))
        if (who := saved_opts.get("who")) and "who" in dict(base.options) and "who" not in dict(values):
            # written otherwise on the newest drive, or renamed on the list since: the name is the same person
            name = str(who).removeprefix("d:")
            offered = [c for c in dict(base.options)["who"] if c.startswith("d:")]
            for wanted in (name, tripnames.mine(conn, name)):
                if found := next((c for c in offered if tripnames.same(c[2:], wanted)), None):
                    values = (*values, ("who", found))
                    break
        # an older save of a widget whose looks came later has no size of its own to keep - but the amount of information is no look: those tiles had their size long before
        looks = [k for k, _choices in base.options if k not in ("detail", "from", "count", "who")]
        size = item.get("s") if item.get("s") in ("s", "m") and (not looks or "o" in item or "d" in item) else base.size
        if base.fixed:
            size = "m"
        out.append(replace(base, size=size, on=bool(item.get("on", True)), values=values))
    reported = None
    front: list[Widget] = []
    for w in reg:
        if w.key in seen:
            continue
        if w.key == "odometer":  # a plugin reports the odometer: it is not on the dashboard any more, so the widget is how it is shown
            from . import summary

            reported = summary.odometer_from_car(conn, vehicle_id) if reported is None else reported
            w = replace(w, on=reported)
        (front if w.top else out).append(w)
    return [*front, *out]


def stored_option(conn: sqlite3.Connection, vehicle_id: int, key: str, option: str) -> str:
    """One option of one widget as it is saved ("" when nothing is), for a look at it without building the whole layout."""
    try:
        saved = json.loads(db.get_setting(conn, _setting(vehicle_id), "[]") or "[]")
    except ValueError:
        return ""
    for item in saved if isinstance(saved, list) else []:
        if isinstance(item, dict) and item.get("k") == key and isinstance(item.get("o"), dict):
            value = item["o"].get(option)
            return value if isinstance(value, str) else ""
    return ""


def _chosen(base: Widget, asked: dict[str, str], old: Widget) -> dict[str, str]:
    """Only values the widget offers; anything else keeps the old choice. A list of ticked values: ``auto`` clears it."""
    out = {}
    for key, choices in base.options:
        value = asked.get(key)
        if not choices and value == "auto":
            out[key] = ""
        else:
            out[key] = value if value and _valid(value, choices) else old.opts[key]
    return out


def _valid(value: object, choices: tuple[str, ...]) -> bool:
    if choices:
        return value in choices
    return isinstance(value, str) and bool(LIST_VALUE.fullmatch(value)) and value.count(",") < 600


def save(
    conn: sqlite3.Connection,
    vehicle_id: int,
    order: list[str],
    sizes: dict[str, str],
    shown: set[str],
    options: dict[str, dict[str, str]] | None = None,
) -> None:
    """Store the arrangement. `order` may contain only some widgets (the page shows only those with data): the others keep
    their saved size and visibility and their place among the remaining slots."""
    current = layout(conn, vehicle_id)
    by_key = {w.key: w for w in current}
    full = [w.key for w in current]
    submitted = [k for k in dict.fromkeys(order) if k in by_key]
    slots = [i for i, k in enumerate(full) if k in submitted]
    for i, k in zip(slots, submitted, strict=False):
        full[i] = k
    old = {w.key: w for w in current}
    items = []
    for k in full:
        if k in submitted:
            size = sizes.get(k) if sizes.get(k) in ("s", "m") else old[k].size
            size = "m" if by_key[k].fixed else size
            item = {"k": k, "s": size, "on": k in shown}
            if by_key[k].options:
                item["o"] = _chosen(by_key[k], (options or {}).get(k, {}), old[k])
            items.append(item)
        else:
            kept = {"k": k, "s": old[k].size, "on": old[k].on}
            if old[k].options:
                kept["o"] = old[k].opts
            items.append(kept)
    db.set_setting(conn, _setting(vehicle_id), json.dumps(items))


def new_car(conn: sqlite3.Connection, vehicle_id: int) -> None:
    """A car just added starts with *Quick entry* switched on and first: an empty Home then offers what to do (the person can move or hide it)."""
    db.set_setting(conn, _setting(vehicle_id), json.dumps([{"k": "quick", "s": "m", "on": True}]))


def reset(conn: sqlite3.Connection, vehicle_id: int) -> None:
    db.set_setting(conn, _setting(vehicle_id), None)
