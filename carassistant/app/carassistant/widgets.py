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
TILES_OF_THE_CAR = ("odometer", "dpf", "battery", "quick", "attention", "car_data")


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


# The tiles that only showed numbers are gone (0.9.19): what they showed stands in the widget *Vehicle data*
ENGINE_TILE = "powertrain"  # the key of "Engine and gearbox" in a layout saved before that
TILE_ROW = (
    "tilevalue."  # how the id of a plugin's value starts in Vehicle data (not the start of a text's key: tests/test_catalog_unused.py)
)


def plugin_values(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None):
    """``(addon, tile, row id)`` for every value a running plugin or integration declares under ``tiles``."""
    from . import addons

    installed = addons.list_for(conn, vehicle_id) if installed is None else installed
    hidden = rights.hidden_packages(conn, vehicle_id) or ()
    for a in installed:
        if a["missing"] or not a["active"] or a["addon_id"] in hidden:
            continue
        for tile in a["m"].get("tiles", []):
            yield a, tile, re.sub(r"[^a-z0-9_.]", "_", f"{TILE_ROW}{a['addon_id']}.{tile['id']}".lower())[:80]


def _own_row(own: list[dict], addon_id: str, tile: dict) -> str:
    """The row the value of this tile has already as an own channel of ITS package (``owndata``), else ""."""
    from . import connectors

    if "signal" not in tile:
        return ""
    names = (
        f"own.{tile['signal']}",
        f"own.{connectors.signal_prefix(addon_id)}{tile['signal']}",
    )  # (the second: another package has the name too)
    return next((r["id"] for r in own if r["id"] in names and r["group"] == f"own:{addon_id}"), "")


def plugin_rows(
    conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None, own: list[dict], skip: tuple[str, ...] = ()
) -> list[dict]:
    """The rows of those values in Vehicle data, with the label, unit and decimals the plugin asks for. A value that is an own channel of its package
    already has its row there (``owndata``, with the same words): no second one. ``skip``: hidden as a tile - *All* leaves them off too."""
    values = tile_values(conn, vehicle_id, installed)
    out = []
    for a, tile, row_id in plugin_values(conn, vehicle_id, installed):
        found = values.get(f"{a['addon_id']}-{tile['id']}")
        if not found or _own_row(own, a["addon_id"], tile):
            continue
        label = ((tile.get("l10n") or {}).get(config.language()) or {}).get("label") or tile["label"]
        out.append(
            {
                "id": row_id,
                "channel": tile.get("signal") or tile.get("data"),
                "icon": tile["icon"],
                "label": label,
                "value": f"{found['text']} {found['unit']}".strip(),
                "group": "own:" + a["addon_id"],
                "group_label": a["m"].get("name") or a["addon_id"],
                "off": row_id in skip,
            }
        )
    return out


def moved_values(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None):
    """``(key of the old tile, the name it is remembered by, its id in Vehicle data, a value is there now)`` for everything the tiles that are gone
    showed."""
    from . import addons, cardata, i18n, owndata, status

    live = status.rows(conn, vehicle_id)
    for value in cardata.ENGINE_VALUES:
        yield ENGINE_TILE, value, value, bool(live.get(value) and live[value][0] not in (None, ""))
    installed = addons.list_for(conn, vehicle_id) if installed is None else installed
    tiles = list(plugin_values(conn, vehicle_id, installed))
    if not tiles:
        return
    values = tile_values(conn, vehicle_id, installed)
    own = []
    if any("signal" in tile for _a, tile, _id in tiles):
        own = owndata.rows(conn, vehicle_id, i18n.translator(config.language()), installed)
    for a, tile, row_id in tiles:
        key = f"{a['addon_id']}-{tile['id']}"
        yield f"x-tile-{key}", row_id, _own_row(own, a["addon_id"], tile) or row_id, key in values


@dataclass(frozen=True)
class VehicleData:
    """What the widget *Vehicle data* shows, with what moved into it from the tiles that are gone."""

    chosen: str  # the stored choice ("" = automatic, "all", or a list), a list with what has come in since it was made
    extra: tuple[str, ...]  # what the automatic choice shows besides the classic set
    seen: tuple[str, ...]  # what has come in by itself and can be unticked: stored with the next save, so that it stays unticked
    skip: tuple[str, ...]  # what the person had hidden on the old tiles
    switch_on: bool  # the widget was hidden while one of the old tiles showed something: it comes on, with just that


def vehicle_data(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> VehicleData:
    items = {i["k"]: i for i in _saved(conn, vehicle_id) if isinstance(i, dict) and isinstance(i.get("k"), str)}
    car = items.get("car_data", {})
    options = car.get("o") if isinstance(car.get("o"), dict) else {}
    chosen = options.get("channels") if isinstance(options.get("channels"), str) else ""
    seen, skip = (set(_ids(car.get(k))) for k in ("seen", "skip"))
    moved = list(moved_values(conn, vehicle_id, installed))
    engine = items.get(ENGINE_TILE, {})
    if isinstance(engine.get("o"), dict) and engine["o"].get("detail") == "simple":  # "essentials only" showed the first two
        skip.update([name for key, name, _id, there in moved if key == ENGINE_TILE and there][2:])
    skip.update(name for key, name, _id, _there in moved if key in items and items[key].get("on") is False)
    kept = [m for m in moved if m[1] not in skip]
    there = [(key, name, row) for key, name, row, has in kept if has]  # (what a person can see, and so untick)
    extra = tuple(dict.fromkeys(row for _key, _name, row, _has in kept))
    shown = tuple(dict.fromkeys(row for _key, _name, row in there))  # (on unless hidden - also a tile the arrangement does not name yet)
    switch_on = bool(shown) and car.get("on") is False and "seen" not in car
    if switch_on:
        chosen = ",".join(shown)
    elif chosen and chosen != "all":
        have = set(chosen.split(","))
        chosen = ",".join([chosen, *dict.fromkeys(row for _key, name, row in there if name not in seen and row not in have)])
    seen.update(name for _key, name, _row in there)
    return VehicleData(chosen, extra, tuple(sorted(seen)), tuple(sorted(skip)), switch_on)


def _ids(value: object) -> list[str]:
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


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
    return (*shown, *dynamic(conn, vehicle_id, installed))


LIST_VALUE = re.compile(r"[a-z0-9_.]{1,80}(,[a-z0-9_.]{1,80})*")  # (a dot: one door or light, an own channel)


def _setting(vehicle_id: int) -> str:
    return f"home.widgets.{vehicle_id}"


def _saved(conn: sqlite3.Connection, vehicle_id: int) -> list:
    """The stored arrangement as it is (a list of items; empty when there is none)."""
    try:
        saved = json.loads(db.get_setting(conn, _setting(vehicle_id), "[]") or "[]")
    except ValueError:
        return []
    return saved if isinstance(saved, list) else []


def layout(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[Widget]:
    """All widgets of a vehicle's Home in display order, with the saved size and visibility; new registry widgets come last."""
    saved = _saved(conn, vehicle_id)
    reg = registry(conn, vehicle_id, installed)
    by_key = {w.key: w for w in reg}
    out: list[Widget] = []
    seen: set[str] = set()
    for item in saved:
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
    data = vehicle_data(conn, vehicle_id, installed)
    return [
        replace(w, on=w.on or data.switch_on, values=(("channels", data.chosen),) if data.chosen else w.values)
        if w.key == "car_data"
        else w
        for w in (*front, *out)
    ]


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
    *,
    all_pressed: bool = False,
) -> None:
    """Store the arrangement. `order` may contain only some widgets (the page shows only those with data): the others keep
    their saved size and visibility and their place among the remaining slots. `all_pressed`: the button *All* of Vehicle data was pressed - then
    the values hidden as tiles before come back, also when the choice was *All* already."""
    current = layout(conn, vehicle_id)
    by_key = {w.key: w for w in current}
    full = [w.key for w in current]
    submitted = [k for k in dict.fromkeys(order) if k in by_key]
    slots = [i for i, k in enumerate(full) if k in submitted]
    for i, k in zip(slots, submitted, strict=False):
        full[i] = k
    old = {w.key: w for w in current}
    data = vehicle_data(conn, vehicle_id)  # (before the arrangement is written over)
    was_all = any(
        isinstance(i, dict) and i.get("k") == "car_data" and isinstance(i.get("o"), dict) and i["o"].get("channels") == "all"
        for i in _saved(conn, vehicle_id)
    )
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
    for item in items:
        if item["k"] == "car_data":
            fresh_all = (all_pressed or not was_all) and item.get("o", {}).get("channels") == "all"  # "All" chosen now: the hidden ones too
            item["seen"] = list(data.seen)
            item["skip"] = [] if fresh_all else list(data.skip)
    db.set_setting(conn, _setting(vehicle_id), json.dumps(items))


def new_car(conn: sqlite3.Connection, vehicle_id: int) -> None:
    """A car just added starts with *Quick entry* switched on and first: an empty Home then offers what to do (the person can move or hide it)."""
    db.set_setting(conn, _setting(vehicle_id), json.dumps([{"k": "quick", "s": "m", "on": True}]))


def reset(conn: sqlite3.Connection, vehicle_id: int) -> None:
    db.set_setting(conn, _setting(vehicle_id), None)
