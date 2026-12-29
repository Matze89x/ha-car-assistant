"""The warning bar under the car picture on the start page of a car.

Only what needs a look is there: a field with an icon, a name and one line (``Diagnosis - 3 faults found``) that leads to its page. Nothing to report = no bar. The
fields are worked out from what the app already knows (the plan of jobs, the dates, the fuel / charge level and its warning levels, the live values of the car:
soot filter, AdBlue, 12 V battery, tyres, oil, messages, the newest scan). A field turns yellow (``soon``) or red (``bad``); a car that does not report a value
has no field for it. The alarm that has gone off also blinks (``BLINKS``). Per car, edited ONLY on the dashboard (*Customise dashboard*, a tap on a field): each
field can be switched off, and the limits where there is one can be changed.

The editor on the dashboard shows every field with made-up values (``demo``), so that a field can be set up before the car reports it; that writes nothing.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections.abc import Callable
from datetime import UTC, date, datetime

from . import battery12, db, energy, i18n, reminders, soot, status

PREFIX = (
    "warnbar"  # per car (settings, ``warnbar.<car>``): JSON {"off": [...], "limits": {...}} (a "preview" of an older version is ignored)
)
COMPACT_FROM = 5  # from this many fields on only the icons are shown (the text is the tooltip)
BLINKS = frozenset(
    {"alarm"}
)  # the fields that blink while they are shown: ONLY the alarm - and its field is there only when it has gone off (``triggered``)
ENERGY_FIELDS = frozenset(
    {"fuel", "charging", "refuel"}
)  # their levels are those of the energy of the car (vehicle pass), not limits of the bar

# the fields in the order they are shown when equally bad: id, icon, the tab that leads to it (only the link needs that tab to be on)
FIELDS: tuple[dict, ...] = (
    {"id": "ignition", "label": "wbar.set_ignition", "icon": "power", "tab": None, "path": ""},
    {"id": "diag", "label": "wbar.set_diag", "icon": "shield-check-outline", "tab": "security", "path": "/security"},
    {"id": "messages", "label": "wbar.set_messages", "icon": "bell", "tab": "security", "path": "/security"},
    {"id": "dpf", "label": "wbar.set_dpf", "icon": "cloud-outline", "tab": None, "path": "/soot"},
    {"id": "fuel", "label": "wbar.set_fuel", "icon": "gas-station", "tab": "fuel", "path": "/fuel"},
    {"id": "charging", "label": "wbar.set_charging", "icon": "ev-station", "tab": "fuel", "path": "/fuel"},
    {"id": "refuel", "label": "wbar.set_refuel", "icon": "gas-station-plus", "tab": "fuel", "path": "/fuel"},
    {"id": "adblue", "label": "wbar.set_adblue", "icon": "water-percent", "tab": None, "path": ""},
    {"id": "battery", "label": "wbar.set_battery", "icon": "car-battery", "tab": None, "path": ""},
    {"id": "tyres", "label": "wbar.set_tyres", "icon": "car-tire-alert", "tab": "tires", "path": "/tires"},
    {"id": "oil", "label": "wbar.set_oil", "icon": "oil-level", "tab": None, "path": ""},
    {"id": "washer", "label": "wbar.set_washer", "icon": "wiper-wash", "tab": None, "path": ""},
    {"id": "brakes", "label": "wbar.set_brakes", "icon": "car-brake-alert", "tab": None, "path": ""},
    {"id": "additive", "label": "wbar.set_additive", "icon": "flask-plus", "tab": None, "path": ""},
    {"id": "oiltemp", "label": "wbar.set_oiltemp", "icon": "oil-temperature", "tab": None, "path": ""},
    {"id": "brakefluid", "label": "wbar.set_brakefluid", "icon": "car-brake-fluid-level", "tab": None, "path": ""},
    {"id": "coolant", "label": "wbar.set_coolant", "icon": "coolant-temperature", "tab": None, "path": ""},
    {"id": "closures", "label": "wbar.set_closures", "icon": "car-door", "tab": "security", "path": "/security"},
    {"id": "unlocked", "label": "wbar.set_unlocked", "icon": "lock-open-variant", "tab": "security", "path": "/security"},
    {"id": "alarm", "label": "wbar.set_alarm", "icon": "shield-car", "tab": "security", "path": "/security"},
    {"id": "handbrake", "label": "wbar.set_handbrake", "icon": "car-brake-parking", "tab": None, "path": ""},
    {"id": "lights", "label": "wbar.set_lights", "icon": "car-light-high", "tab": None, "path": ""},
    {"id": "frost", "label": "wbar.set_frost", "icon": "snowflake", "tab": None, "path": ""},
    {"id": "climate", "label": "wbar.set_climate", "icon": "air-conditioner", "tab": None, "path": ""},
    {"id": "chargefault", "label": "wbar.set_chargefault", "icon": "ev-station", "tab": "fuel", "path": "/fuel"},
    {"id": "parked", "label": "wbar.set_parked", "icon": "clock", "tab": None, "path": ""},
    {"id": "stale", "label": "wbar.set_stale", "icon": "timer-outline", "tab": None, "path": ""},
    {"id": "tasks", "label": "wbar.set_tasks", "icon": "wrench", "tab": "tasks", "path": "/maintenance"},
    {"id": "service", "label": "wbar.set_service", "icon": "wrench-clock", "tab": "tasks", "path": "/maintenance"},
    {"id": "hu", "label": "wbar.set_hu", "icon": "calendar", "tab": "appointments", "path": "/appointments"},
    {"id": "appts", "label": "wbar.set_appts", "icon": "calendar-clock", "tab": "appointments", "path": "/appointments"},
)
IDS = tuple(f["id"] for f in FIELDS)

# the limits a person may change: id of the field, key, default, smallest, largest
LIMITS: tuple[tuple[str, str, float, float, float], ...] = (
    ("hu", "hu_days", 60, 1, 365),  # the inspection shows this many days before its date
    ("appts", "appt_days", 14, 1, 120),  # other appointments: this many days before
    ("adblue", "adblue_km", 2400, 100, 20000),  # AdBlue: yellow at this range (red at a third of it)
    ("battery", "battery_v", battery12.WARN_V, 10.0, 13.0),  # the 12 V battery: yellow below this voltage (red 0.4 V lower)
    (
        "battery",
        "battery_pct",
        battery12.WARN_PCT,
        10,
        90,
    ),  # ... or below this charge level, where the car reports one (red 15 points lower)
    ("dpf", "dpf_aborted", 1, 1, 20),  # soot filter: yellow from this many aborted regenerations (red at three times)
    ("oil", "oil_pct", 25, 1, 100),  # oil: yellow at this level (red at half)
    ("additive", "additive_pct", 15, 1, 100),  # additive of a diesel: yellow at this level (red at a third of it)
    ("service", "service_days", 30, 1, 365),  # the car's own service / oil change: yellow this many days before
    ("service", "service_km", 1000, 100, 20000),  # ... or this many km before (red when it is over)
    ("frost", "frost_c", 3, -10, 10),  # ice risk: from this outside temperature in °C
    ("oiltemp", "oiltemp_c", 130, 90, 180),  # oil temperature: yellow from here (red 10 degrees higher)
    ("parked", "parked_days", 14, 1, 365),  # parked (ignition off): shown after this many days
    ("stale", "stale_days", 3, 1, 365),  # no data from the car for this many days
    ("coolant", "coolant_c", 110, 80, 140),  # coolant: yellow from this temperature in °C (red 10 degrees higher)
)
LIMIT_LABELS = {
    "hu_days": "wbar.lim_hu_days",
    "appt_days": "wbar.lim_appt_days",
    "adblue_km": "wbar.lim_adblue_km",
    "battery_v": "wbar.lim_battery_v",
    "battery_pct": "wbar.lim_battery_pct",
    "dpf_aborted": "wbar.lim_dpf_aborted",
    "oil_pct": "wbar.lim_oil_pct",
    "additive_pct": "wbar.lim_additive_pct",
    "service_days": "wbar.lim_service_days",
    "service_km": "wbar.lim_service_km",
    "frost_c": "wbar.lim_frost_c",
    "oiltemp_c": "wbar.lim_oiltemp_c",
    "parked_days": "wbar.lim_parked_days",
    "stale_days": "wbar.lim_stale_days",
    "coolant_c": "wbar.lim_coolant_c",
}
DEFAULT_LIMITS = {key: default for _, key, default, _, _ in LIMITS}
_BOUNDS = {key: (low, high) for _, key, _, low, high in LIMITS}
_MEASURE = {  # the limits that are shown in the units of the person (stored in km and °C like everything); the others are plain figures
    "adblue_km": "dist",
    "service_km": "dist",
    "frost_c": "temp",
    "oiltemp_c": "temp",
    "coolant_c": "temp",
}
_TONE_ORDER = {
    "go": 0,
    "soon": 1,
    "bad": 2,
}  # green on the left, yellow in the middle, red on the right (``go``: a green field, also the one that offers an action)


def load(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    """The choices of this car: ``off`` (ids switched off) and ``limits`` (all limits, the person's value or the default)."""
    try:
        raw = json.loads(db.get_setting(conn, f"{PREFIX}.{vehicle_id}", "") or "{}")
    except ValueError:
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    limits = dict(DEFAULT_LIMITS)
    for key, value in (raw.get("limits") or {}).items() if isinstance(raw.get("limits"), dict) else ():
        low_high = _BOUNDS.get(key)
        if low_high and isinstance(value, int | float) and not isinstance(value, bool):
            limits[key] = min(max(float(value), low_high[0]), low_high[1])
    off = [i for i in raw.get("off", []) if i in IDS] if isinstance(raw.get("off"), list) else []
    return {"off": off, "limits": limits}


def limit_text(key: str, value: float, units_, lang: str = "en") -> str:
    """A stored limit as the text of its field: in the shown unit (a distance in whole km / miles), at most one decimal, the decimal sign of the language."""
    measure = _MEASURE.get(key)
    shown = units_.d(value) if measure == "dist" else units_.t(value) if measure == "temp" else value
    text = f"{round(shown, 0 if measure == 'dist' else 1) + 0.0:.1f}"  # (+ 0.0: never "-0")
    return i18n.decimal_text(text.removesuffix(".0"), lang)


def _limit_value(key: str, text: str, units_) -> float:
    """What was typed into a limit field (the shown unit) as the value that is stored, kept in its range. Empty or no number: the default."""
    try:
        value = float(text)
    except ValueError:
        return DEFAULT_LIMITS[key]
    if not math.isfinite(value):
        return DEFAULT_LIMITS[key]
    measure = _MEASURE.get(key)
    if measure:
        value = units_.from_d(value) if measure == "dist" else units_.from_t(value)
    low, high = _BOUNDS[key]
    return min(max(value, low), high)


# the live channels a field needs (any one of them); a field without an entry works from what the app itself knows (plan, dates, scans, fuel level)
CHANNELS: dict[str, tuple[str, ...]] = {
    "ignition": ("ignition",),
    "charging": ("charging", "plugged", "battery_pct", "charge_power_kw"),
    "dpf": ("dpf_soot_g", "dpf_regen_aborted", "dpf_regen_km_since"),
    "adblue": ("adblue_level_pct", "adblue_range_km"),
    "battery": ("battery_12v_v", "battery_12v_pct"),
    "tyres": ("tyre_pressure_bar",),
    "oil": ("oil_level_pct", "oil_warning"),
    "coolant": ("coolant_temp_c", "coolant_low"),
    "service": ("service_due_days", "service_due_km", "oil_change_due_days", "oil_change_due_km"),
    "oiltemp": ("oil_temp_c",),
    "brakefluid": ("brake_fluid_low",),
    "unlocked": ("locked",),
    "handbrake": ("parking_brake", "ignition"),
    "alarm": ("alarm_state",),
    "lights": ("lights", "ignition"),
    "frost": ("outside_temp_c",),
    "climate": ("climate_on",),
    "chargefault": ("charge_fault", "charge_state"),
    "parked": ("ignition",),
    "closures": ("doors", "windows"),
    "washer": ("washer_low",),
    "brakes": ("brake_pad_warning",),
    "additive": ("additive_level_pct",),
}


def additive_plan(conn: sqlite3.Connection, vehicle_id: int, rows: list | None = None) -> dict | None:
    """The plan of the integration *Additive* (its reminder with a plan) of this car, or None when the integration is not there or switched off."""
    try:
        for r in rows if rows is not None else reminders.status(conn, vehicle_id):
            if r.get("addon_id") == "additive" and isinstance(r.get("plan"), dict) and r["plan"].get("on"):
                return r
    except Exception:  # (the bar is secondary: whatever a plan state looks like, the page must still draw)
        return None
    return None


def has_channel(field_id: str, live: status.Live | None) -> bool:
    """Does the car report what this field needs? (a field without channels of its own always can.) The editor shows the others grey and dotted: possible, but no source yet."""
    needs = CHANNELS.get(field_id)
    if not needs or live is None:
        return True
    if field_id in ("lights", "handbrake") and "ignition" not in live:  # (both only speak with the ignition off)
        return False
    return any(k in live or any(key.startswith(f"{k}.") for key in live) for k in needs)


def change(
    conn: sqlite3.Connection,
    vehicle_id: int,
    units_,
    field_id: str = "",
    on: bool | None = None,
    limits: dict[str, str] | None = None,
    lang: str = "en",
) -> dict[str, str]:
    """A change made in the dashboard editor; what is not given stays as it is. ``on`` and ``limits`` (key -> the text typed, in the shown units) belong to the
    field ``field_id``: a limit of another field is not taken. A text that still reads like the stored value keeps that value exactly (a rounded figure or a
    conversion of units never rewrites it). Returns the texts of the limits of the field as they are stored now."""
    cur = load(conn, vehicle_id)
    off, values = set(cur["off"]), dict(cur["limits"])
    keys = [key for fid, key, *_ in LIMITS if fid == field_id]
    if field_id in IDS and on is not None:
        off = off - {field_id} if on else off | {field_id}
    for key in keys:
        if limits is None or key not in limits:
            continue
        text = str(limits[key]).strip().replace(",", ".")
        if text != limit_text(key, values[key], units_):
            values[key] = _limit_value(key, text, units_)
    data = {
        "off": [i for i in IDS if i in off],
        "limits": {k: v for k, v in values.items() if v != DEFAULT_LIMITS[k]},
    }
    db.set_setting(conn, f"{PREFIX}.{vehicle_id}", json.dumps(data, separators=(",", ":")))
    return {key: limit_text(key, values[key], units_, lang) for key in keys}


def editor_limits(conn: sqlite3.Connection, vehicle_id: int, t: Callable[..., str], units_, lang: str = "en") -> list[dict]:
    """The limit fields of the editor: the field they belong to, the key, the label (with the shown unit) and the stored value as it is shown."""
    values = load(conn, vehicle_id)["limits"]
    names = {"dist": units_.dist_unit, "temp": units_.temp_unit}
    return [
        {
            "field": fid,
            "key": key,
            "label": t(LIMIT_LABELS[key], **({"u": names[_MEASURE[key]]} if key in _MEASURE else {})),
            "text": limit_text(key, values[key], units_, lang),
        }
        for fid, key, *_ in LIMITS
    ]


def all_fields(
    conn: sqlite3.Connection,
    vehicle_id: int,
    t: Callable[..., str],
    units_,
    fnum: Callable[..., str],
    live: status.Live | None = None,
    plans: list | None = None,
) -> list[dict]:
    """Every field with made-up values and whether it is on for this car (the dashboard editor shows them all; a tap opens the window of that field)."""
    off = set(load(conn, vehicle_id)["off"])
    rank = {i: n for n, i in enumerate(IDS)}
    items = sorted(demo(t, units_, fnum), key=lambda i: (_TONE_ORDER.get(i["tone"], 2), rank.get(i["id"], 99)))
    return [
        {
            **i,
            "label": t(_field(i["id"])["label"]),
            "energy": i["id"] in ENERGY_FIELDS,
            "on": i["id"] not in off,
            "channel": has_channel(i["id"], live) or (i["id"] == "additive" and additive_plan(conn, vehicle_id, plans) is not None),
        }
        for i in items
    ]


def _field(field_id: str) -> dict:
    return next(f for f in FIELDS if f["id"] == field_id)


def _item(field_id: str, tone: str, value: str, title: str, icon: str | None = None) -> dict:
    field = _field(field_id)
    return {
        "id": field_id,
        "icon": icon or field["icon"],
        "title": title,
        "value": value,
        "tone": "bad" if tone in ("bad", "overdue") else "go" if tone == "go" else "soon",
        "tab": field["tab"],
        "path": field["path"],
        "blink": field_id in BLINKS,
    }


def _days_text(t: Callable[..., str], days: int) -> str:
    if days < 0:
        return t("wbar.overdue_days", n=-days)
    return t("wbar.today") if days == 0 else t("wbar.in_days", n=days)


def build(
    *,
    conn: sqlite3.Connection,
    vehicle,
    summary: dict,
    live: status.Live,
    t: Callable[..., str],
    hero: dict | None,
    second: dict | None,
    scan: dict | None,
    messages_n: int,
    opts: dict[str, str],
    units_,
    fnum: Callable[..., str],
    plans: list | None = None,  # (the reminders of the page, already worked out: the plan of the integration Additive is read from them)
    ref: date | None = None,
    ref_now: datetime | None = None,
) -> list[dict]:
    """The fields that have something to say for this car right now (worst first), after the car's own choices."""
    choice = load(conn, vehicle["id"])
    lim, off = choice["limits"], set(choice["off"])
    items: list[dict] = []
    today = ref or date.today()
    mode = energy.mode(vehicle)

    if "ignition" not in off and status.ignition(live):  # the ignition is on: a green field (it was the plaque above the car)
        items.append(_item("ignition", "go", t("hb.on"), t("hb.ignition")))

    if "diag" not in off and scan and scan.get("n"):
        # the engine symbol only for a fault in the engine control unit; any other fault: the symbol of the Security tab
        items.append(
            _item(
                "diag",
                scan.get("tone") or "soon",
                t("wbar.faults", n=scan["n"]),
                t("wbar.diag"),
                "engine-outline" if scan.get("engine") else None,
            )
        )
    if "messages" not in off and messages_n:
        items.append(_item("messages", "soon", t("wbar.messages", n=messages_n), t("wbar.messages_title")))

    if "dpf" not in off:
        rep = soot.report(live, opts)
        aborted = rep.get("aborted") or 0
        tone = rep.get("tone") or ""
        if aborted >= lim["dpf_aborted"]:
            tone = (
                "overdue" if aborted >= 3 * lim["dpf_aborted"] or tone == "overdue" else (tone if tone in ("soon", "overdue") else "soon")
            )
            items.append(_item("dpf", tone, t("wbar.regen", n=aborted), t("wbar.dpf")))
        elif tone in ("soon", "overdue"):
            items.append(_item("dpf", tone, t("wbar.soot", g=fnum(rep["soot"], 0)), t("wbar.dpf")))

    if "dpf" not in off and not any(
        i["id"] == "dpf" for i in items
    ):  # the ash of the oil does not burn: from nine tenths of the limit on it is said (red at the limit)
        ash, ash_max = _num(live, "oil_ash_g"), _num(live, "oil_ash_max_g")
        if ash is not None and ash_max and ash_max > 0 and ash / ash_max >= 0.9:
            items.append(
                _item("dpf", "overdue" if ash >= ash_max else "soon", t("wbar.ash", pct=fnum(ash / ash_max * 100, 0)), t("wbar.dpf"))
            )

    if "fuel" not in off:
        main = hero or {}
        state = main.get("state")
        if state in ("soon", "overdue"):
            if main.get("liters"):
                amount = f"{fnum(units_.v(main['liters'], main.get('unit', 'L')), 1)} {units_.vol_unit(main.get('unit', 'L'))}"
            elif main.get("pct") is not None:
                amount = f"{fnum(main['pct'])} %"
            else:
                amount = f"{fnum(units_.d(main['km']))} {units_.dist_unit}" if main.get("km") is not None else ""
            if mode == "charge" and main.get("pct") is not None:  # an electric car: "weak - 16 %" (the charge level in percent)
                items.append(_item("fuel", state, f"{t('wbar.weak')} · {fnum(main['pct'])} %", t("wbar.charge")))
            elif amount:
                items.append(_item("fuel", state, t("wbar.left", a=amount), t("wbar.charge" if mode == "charge" else "wbar.fuel")))
        if second and second.get("state") in ("soon", "overdue") and second.get("pct") is not None:
            items.append(
                _item(
                    "fuel",
                    second["state"],
                    f"{t('wbar.weak')} · {fnum(second['pct'])} %"
                    if second.get("electric")
                    else t("wbar.left", a=f"{fnum(second['pct'])} %"),
                    t("wbar.charge" if second.get("electric") else "wbar.fuel"),
                )
            )

    if "charging" not in off:  # an electric / hybrid car: it is charging now, or the cable is in (a green field, nothing to worry about)
        charging, plugged = live.get("charging", (None,))[0] == "yes", live.get("plugged", (None,))[0] == "yes"
        if charging or plugged:
            pct = _num(live, "battery_pct")
            kw = _num(live, "charge_power_kw")
            mins = _num(live, "charge_minutes_left")
            detail = f"{fnum(pct)} %" if pct is not None else (f"{fnum(kw, 1)} kW" if kw else t("wbar.plugged"))
            if charging and mins:
                detail += f" · {t('wbar.min_left', n=fnum(mins, 0))}"
            items.append(
                _item("charging", "go", detail if charging else t("wbar.plugged"), t("wbar.charging_now" if charging else "wbar.charge"))
            )

    if "refuel" not in off and any(
        i["id"] == "fuel" for i in items
    ):  # the fuel / charge level is low: one green step to write the fill-up in
        title = t("wbar.charge" if mode == "charge" else "wbar.fuel")
        items.append(_item("refuel", "go", t("wbar.add_charge" if mode == "charge" else "wbar.add_fuel"), title))

    if "adblue" not in off and energy.has(vehicle, "diesel"):
        level, km = _num(live, "adblue_level_pct"), _num(live, "adblue_range_km")
        warn_km = lim["adblue_km"]
        tone = ""
        if km is not None:
            tone = "overdue" if km <= warn_km / 3 else "soon" if km <= warn_km else ""
        elif level is not None:
            tone = "overdue" if level <= 5 else "soon" if level <= 15 else ""
        if tone:
            text = t("wbar.left", a=units_.dist_str(km)) if km is not None else t("wbar.left", a=f"{fnum(level)} %")
            items.append(_item("adblue", tone, text, t("wbar.adblue")))

    if "battery" not in off:
        low = battery12.low(live, lim)  # ONE field for the voltage and the charge level: the charge level is named first
        if low:
            what = t("wbar.below_pct", v=fnum(lim["battery_pct"])) if "pct" in low else t("wbar.below", v=fnum(lim["battery_v"], 1))
            items.append(_item("battery", "overdue" if "red" in low else "soon", what, t("wbar.battery")))

    if "tyres" not in off:
        low = status.low_tyres(conn, vehicle["id"], live)
        if low:
            items.append(_item("tyres", "overdue" if len(low) > 1 else "soon", t("wbar.tyres_low", n=len(low)), t("wbar.tyres")))

    if "oil" not in off:
        level, warning = _num(live, "oil_level_pct"), live.get("oil_warning", (None,))[0]
        if warning == "yes" or (level is not None and level <= lim["oil_pct"]):
            tone = "overdue" if warning == "yes" or (level is not None and level <= lim["oil_pct"] / 2) else "soon"
            items.append(_item("oil", tone, t("wbar.refill"), t("wbar.oil")))  # low or asked for: top it up

    if "washer" not in off and live.get("washer_low", (None,))[0] == "yes":  # the car only says "low": yellow
        items.append(_item("washer", "soon", t("wbar.refill"), t("wbar.washer")))

    if (
        "brakes" not in off and live.get("brake_pad_warning", (None,))[0] == "yes"
    ):  # the car only asks to look at them: red (a safety matter)
        items.append(_item("brakes", "overdue", t("wbar.check"), t("wbar.brakes")))

    for fid, key, limit, label in (("additive", "additive_level_pct", "additive_pct", "wbar.additive"),):
        pct = _num(live, key)
        if fid not in off and pct is not None and pct <= lim[limit]:
            tone = "go" if fid == "additive" else "overdue" if pct <= lim[limit] / 3 else "soon"  # the additive is a green step: top it up
            items.append(_item(fid, tone, t("wbar.refill") if fid == "additive" else f"{fnum(pct)} %", t(label)))

    if "additive" not in off and not any(
        i["id"] == "additive" for i in items
    ):  # the integration Additive: the next refuel gets an additive, or its question is open
        plan = additive_plan(conn, vehicle["id"], plans)
        info = plan["plan"] if plan else {}
        if (
            plan and info.get("show") and (info.get("ask") or (info.get("next") or {}).get("dose"))
        ):  # the plan itself says when it has something to tell
            asking = bool(info.get("ask"))
            items.append(
                _item("additive", "soon" if asking else "go", t("wbar.add_asked") if asking else t("wbar.add_dose"), t("wbar.additive"))
            )

    if "coolant" not in off:
        temp = _num(live, "coolant_temp_c")
        if temp is not None and temp >= lim["coolant_c"]:
            shown = f"{fnum(units_.t(temp), 0)} {units_.temp_unit}"
            items.append(_item("coolant", "overdue" if temp >= lim["coolant_c"] + 10 else "soon", shown, t("wbar.coolant")))

    ign = status.ignition(live)
    now = ref_now or datetime.now(UTC)

    if "coolant" in off or live.get("coolant_low", (None,))[0] != "yes":
        pass
    else:
        items.append(_item("coolant", "overdue", t("wbar.refill"), t("wbar.coolant")))  # the car reports it low: top it up (red)

    if "brakefluid" not in off and live.get("brake_fluid_low", (None,))[0] == "yes":
        items.append(_item("brakefluid", "overdue", t("wbar.refill"), t("wbar.brakefluid")))

    if "oiltemp" not in off:
        hot = _num(live, "oil_temp_c")
        if hot is not None and hot >= lim["oiltemp_c"]:
            items.append(
                _item(
                    "oiltemp",
                    "overdue" if hot >= lim["oiltemp_c"] + 10 else "soon",
                    f"{fnum(units_.t(hot), 0)} {units_.temp_unit}",
                    t("wbar.oiltemp"),
                )
            )

    if "service" not in off:  # the service and the oil change the CAR itself reports (days / km until; negative = over)
        days = [d for d in (_num(live, "service_due_days"), _num(live, "oil_change_due_days")) if d is not None]
        kms = [k for k in (_num(live, "service_due_km"), _num(live, "oil_change_due_km")) if k is not None]
        d, k = (min(days) if days else None), (min(kms) if kms else None)
        over = (d is not None and d < 0) or (k is not None and k < 0)
        near = (d is not None and d <= lim["service_days"]) or (k is not None and k <= lim["service_km"])
        if over or near:
            text = _days_text(t, int(d)) if d is not None and (k is None or d <= lim["service_days"] or d < 0) else units_.dist_str(k)
            items.append(_item("service", "overdue" if over else "soon", text, t("wbar.service")))

    if "frost" not in off:
        out_c = _num(live, "outside_temp_c")
        if out_c is not None and out_c <= lim["frost_c"]:
            items.append(_item("frost", "soon", f"{fnum(units_.t(out_c), 0)} {units_.temp_unit}", t("wbar.frost")))

    if "alarm" not in off and status.alarm_state(live) == "triggered":
        items.append(_item("alarm", "overdue", t("wbar.triggered"), t("wbar.alarm")))

    if "unlocked" not in off and ign is not True and status.lock(live) is False:
        items.append(_item("unlocked", "overdue", t("wbar.not_locked"), t("wbar.unlocked")))

    if (
        "handbrake" not in off and ign is False and live.get("parking_brake", (None,))[0] == "no"
    ):  # parked with the ignition off and the brake NOT applied
        items.append(_item("handbrake", "soon", t("wbar.not_applied"), t("wbar.handbrake")))

    if "lights" not in off and ign is False and any(status.parse_flags(live.get("lights", (None,))[0]).values()):
        items.append(_item("lights", "soon", t("wbar.on"), t("wbar.lights")))

    if "climate" not in off and live.get("climate_on", (None,))[0] == "yes":
        items.append(_item("climate", "go", t("wbar.running"), t("wbar.climate")))

    if "chargefault" not in off:
        fault = (live.get("charge_fault", (None,))[0] or "").strip()
        if fault or live.get("charge_state", (None,))[0] == "fault":
            items.append(_item("chargefault", "overdue", t("wbar.fault"), t("wbar.chargefault")))

    if "parked" not in off and ign is False:
        stamp = live.get("ignition", (None, None))[1]
        if stamp is not None:
            days = (now - (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC))).days
            if days >= lim["parked_days"]:
                items.append(_item("parked", "soon", t("wbar.parked_days", n=days), t("wbar.parked")))

    if "stale" not in off:
        stamps = [st for _, st in live.values() if st]
        if stamps:
            newest = max(stamps)
            days = (now - (newest if newest.tzinfo else newest.replace(tzinfo=UTC))).days
            if days >= lim["stale_days"]:
                items.append(_item("stale", "soon", t("wbar.stale_days", n=days), t("wbar.stale")))

    if "closures" not in off:
        opened = status.open_closures(live)
        if opened:
            text = t("hb.one_open", name=status.closure_label(*opened[0], t)) if len(opened) == 1 else t("hb.n_open", n=len(opened))
            items.append(_item("closures", "soon", text, t("hb.doors_windows")))

    if "tasks" not in off and (summary.get("tasks_overdue") or summary.get("tasks_soon")):
        over, soon = summary.get("tasks_overdue", 0), summary.get("tasks_soon", 0)
        text = t("dash.overdue", n=over) if over else t("dash.soon", n=soon)
        items.append(_item("tasks", "overdue" if over else "soon", text, t("wbar.tasks")))

    insp, info = summary.get("inspection"), summary.get("inspection_info")
    if "hu" not in off and insp is not None and info is not None:
        days = (_date(insp["due_date"]) - today).days if _date(insp["due_date"]) else None
        if days is not None and days <= lim["hu_days"]:
            items.append(_item("hu", "overdue" if days < 0 else "soon", _days_text(t, days), t("wbar.hu")))

    if "appts" not in off:
        near = [
            a
            for a in summary.get("attention", [])
            if getattr(a, "kind", "") == "appointment"
            and getattr(a, "severity", "") in ("soon", "overdue")
            and getattr(a, "appt_kind", "") != "inspection"
        ]
        if near:
            worst = "overdue" if any(a.severity == "overdue" for a in near) else "soon"
            items.append(_item("appts", worst, t("wbar.appts_n", n=len(near)), t("wbar.appts")))
    return arrange(items)


def arrange(items: list[dict]) -> list[dict]:
    """Green left, yellow in the middle, red right (the order of the fields within one colour); each has ``compact`` set when there are many."""
    rank = {i: n for n, i in enumerate(IDS)}
    ordered = sorted(items, key=lambda i: (_TONE_ORDER.get(i["tone"], 2), rank.get(i["id"], 99)))
    for item in ordered:
        item["compact"] = len(ordered) >= COMPACT_FROM
    return ordered


def _date(value) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _num(live: status.Live, key: str) -> float | None:
    raw = live.get(key, (None, None))[0]
    try:
        return float(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        return None


def demo(t: Callable[..., str], units_, fnum: Callable[..., str]) -> list[dict]:
    """Every field with made-up values, some yellow and some red: what the editor on the dashboard shows, only to look at."""
    return [
        _item("ignition", "go", t("hb.on"), t("hb.ignition")),
        _item("diag", "overdue", t("wbar.faults", n=3), t("wbar.diag")),
        _item("messages", "soon", t("wbar.messages", n=2), t("wbar.messages_title")),
        _item("dpf", "soon", t("wbar.regen", n=3), t("wbar.dpf")),
        _item("fuel", "overdue", t("wbar.left", a=f"{fnum(units_.v(6.5, 'L'), 1)} {units_.vol_unit('L')}"), t("wbar.fuel")),
        _item("charging", "go", f"68 % · {t('wbar.min_left', n=40)}", t("wbar.charging_now")),
        _item("refuel", "go", t("wbar.add_fuel"), t("wbar.fuel")),
        _item("adblue", "soon", t("wbar.left", a=units_.dist_str(1900)), t("wbar.adblue")),
        _item("battery", "overdue", t("wbar.below", v=fnum(12.1, 1)), t("wbar.battery")),
        _item("tyres", "soon", t("wbar.tyres_low", n=1), t("wbar.tyres")),
        _item("oil", "soon", t("wbar.refill"), t("wbar.oil")),
        _item("washer", "soon", t("wbar.refill"), t("wbar.washer")),
        _item("brakes", "overdue", t("wbar.check"), t("wbar.brakes")),
        _item("additive", "go", t("wbar.refill"), t("wbar.additive")),
        _item("coolant", "soon", f"{fnum(units_.t(112), 0)} {units_.temp_unit}", t("wbar.coolant")),
        _item("closures", "soon", t("hb.n_open", n=2), t("hb.doors_windows")),
        _item("service", "soon", _days_text(t, 12), t("wbar.service")),
        _item("oiltemp", "soon", f"{fnum(units_.t(134), 0)} {units_.temp_unit}", t("wbar.oiltemp")),
        _item("brakefluid", "overdue", t("wbar.refill"), t("wbar.brakefluid")),
        _item("unlocked", "overdue", t("wbar.not_locked"), t("wbar.unlocked")),
        _item("alarm", "overdue", t("wbar.triggered"), t("wbar.alarm")),
        _item("handbrake", "soon", t("wbar.not_applied"), t("wbar.handbrake")),
        _item("lights", "soon", t("wbar.on"), t("wbar.lights")),
        _item("frost", "soon", f"{fnum(units_.t(2), 0)} {units_.temp_unit}", t("wbar.frost")),
        _item("climate", "go", t("wbar.running"), t("wbar.climate")),
        _item("chargefault", "overdue", t("wbar.fault"), t("wbar.chargefault")),
        _item("parked", "soon", t("wbar.parked_days", n=16), t("wbar.parked")),
        _item("stale", "soon", t("wbar.stale_days", n=4), t("wbar.stale")),
        _item("tasks", "soon", t("dash.soon", n=2), t("wbar.tasks")),
        _item("hu", "soon", t("wbar.in_days", n=34), t("wbar.hu")),
        _item("appts", "soon", t("wbar.appts_n", n=1), t("wbar.appts")),
    ]
