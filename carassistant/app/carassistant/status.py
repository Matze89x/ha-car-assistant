"""Vehicle state shown on Home: ignition, doors and windows (hero badges) and the position card.

Integrations and plugins push these values through the Plugin API (``docs/api.md``); they land in the ``live``
table. Nothing is shown until data exists. Live keys read here:

- ``ignition``  – ``"on"`` or ``"off"``
- ``doors`` / ``windows`` – JSON object ``{"front_left": true, ...}``, ``true`` = open
- ``position``  – ``"lat,lon"``
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime

from . import config, db, energy, faultcodes, regional, rights, units

Translator = Callable[..., str]
Live = dict[str, tuple[str | None, datetime | None]]

MAP_SETTING = "map.tiles"  # "1" = load the map tiles from OpenStreetMap; anything else (the default) = nothing is loaded


def _parse(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        stamp = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


# the values of the car that belong to a function: hidden from a person who may not see it (rights.py), on every page and in every list at once
AREA_VALUES = {
    "map": ("position", "place", "street"),
    "security": ("doors", "windows", "locked", "alarm_state", "alarm_since", "warnings"),
    "tires": ("tyres", "tyre_pressure_bar"),
    "trips": ("driver",),
    "service": ("service_due_days", "service_due_km", "oil_change_due_days", "oil_change_due_km"),
}


def rows(conn: sqlite3.Connection, vehicle_id: int) -> Live:
    """The live values of a vehicle with the time each one arrived - for the person who looks (all of them away from a request)."""
    hidden = {key for module in rights.hidden_modules(conn, vehicle_id) for key in AREA_VALUES.get(module, ())}
    return {
        r["key"]: (r["value"], _parse(r["updated"]))
        for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))
        if r["key"].partition(".")[0] not in hidden
    }


def map_tiles_enabled(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, MAP_SETTING, "0") == "1"


def ignition(live: Live) -> bool | None:
    value = live.get("ignition", (None, None))[0]
    return True if value == "on" else False if value == "off" else None


IGN_FRESH_S = 300  # an "ignition off" older than this says nothing about now (the hint under *Connect*)


def ignition_off_now(live: Live, now: datetime | None = None) -> bool:
    """Has the car said a moment ago that the ignition is off?"""
    value, at = live.get("ignition", (None, None))
    return value == "off" and at is not None and ((now or datetime.now(UTC)) - at).total_seconds() <= IGN_FRESH_S


def parse_flags(raw: str | None) -> dict[str, bool]:
    try:
        data = json.loads(raw or "")
    except ValueError:
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, bool)} if isinstance(data, dict) else {}


def parse_warnings(raw: str | None) -> dict[str, str]:
    try:
        data = json.loads(raw or "")
    except ValueError:
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, str) and v} if isinstance(data, dict) else {}


def parse_numbers(raw: str | None) -> dict[str, float]:
    try:
        data = json.loads(raw or "")
    except ValueError:
        return {}
    return (
        {str(k): float(v) for k, v in data.items() if isinstance(v, int | float) and not isinstance(v, bool)}
        if isinstance(data, dict)
        else {}
    )


def warnings(live: Live) -> list[tuple[str, str]]:
    """The messages the car reported, as (code, text), sorted by code."""
    return sorted(parse_warnings(live.get("warnings", (None, None))[0]).items())


def closures(live: Live) -> dict[str, dict[str, bool]] | None:
    """Doors and windows as ``{"doors": {name: open}, "windows": {name: open}}`` or None while nothing is known."""
    doors = parse_flags(live.get("doors", (None, None))[0])
    windows = parse_flags(live.get("windows", (None, None))[0])
    return {"doors": doors, "windows": windows} if doors or windows else None


CLOSURE_KEY = {"doors": "door", "windows": "window", "lights": "cd.light"}  # the text key of one part of a group


def closure_label(group: str, name: str, t: Translator) -> str:
    """'Front left door', 'Low beam'; an unknown name is shown as written, only prettified."""
    key = f"{CLOSURE_KEY.get(group, group)}.{name}"
    text = t(key)
    return name.replace("_", " ").capitalize() if text == key else text


def _badge(title: str, value: str, tone: str, icon: str) -> dict:
    return {"title": title, "value": value, "tone": tone, "icon": icon}


def _num(live: Live, key: str) -> float | None:
    try:
        return float(live[key][0])
    except (KeyError, TypeError, ValueError):
        return None


def tank(live: Live, capacity: float | None = None, mode: str = "fuel") -> dict | None:
    """How full the tank (or battery) is: ``pct`` and ``amount`` (litres / kWh left), from whatever the plugin delivered - the level in per cent
    (``fuel_level_pct``, for a charging vehicle also ``battery_pct``), the amount itself (``fuel_amount``), or one of them with the size of the tank.
    None when nothing is known."""
    pct = _num(live, "fuel_level")
    if pct is None and mode == "charge":
        pct = _num(live, "battery_pct")
    amount = _num(live, "fuel_amount")
    if pct is None and amount is not None and capacity:
        pct = amount / capacity * 100
    if pct is not None:
        pct = max(0, min(100, round(pct)))
    if amount is None and capacity and pct is not None:
        amount = capacity * pct / 100
    if pct is None and amount is None:
        return None
    return {"pct": pct, "amount": round(amount, 1) if amount is not None else None}


def battery(live: Live, capacity: float | None = None) -> dict | None:
    """The high-voltage battery of a plug-in hybrid (its second tank): ``pct`` and ``amount`` (kWh), from ``battery_pct`` and the size of the battery. None when unknown."""
    pct = _num(live, "battery_pct")
    if pct is None:
        return None
    pct = max(0, min(100, round(pct)))
    return {"pct": pct, "amount": round(capacity * pct / 100, 1) if capacity else None}


def hero_range(
    live: Live, t: Translator, capacity: float | None = None, unit: str = "L", mode: str = "fuel", level: dict | None = None
) -> dict | None:
    """The big figure under the car: the range the car reports, the tank level, the amount left (litres or kWh) and when the value arrived -
    None when the car sends no range, then the page shows the odometer instead. ``level`` is the level of the first energy when the caller has worked it
    out (a car with two energies: ``levels``)."""
    km = _num(live, "range_km")
    if km is None:
        return None
    info = level or tank(live, capacity, mode) or {"pct": None, "amount": None}
    return {
        "km": round(km),
        "pct": info["pct"],
        "liters": info["amount"],
        "unit": unit,
        "when": live["range_km"][1],
        "seen": seen(live["range_km"][1], t),
    }


def electric_range(live: Live) -> int | None:
    """The range on the battery alone (``electric_range_km``) of a plug-in hybrid or a range extender, in km; None when the car does not say."""
    km = _num(live, "electric_range_km")
    return None if km is None else round(km)


def levels(live: Live, vehicle, mode: str = "fuel") -> dict[str, dict | None]:
    """How full each energy of the car is: ``{"main": ..., "second": ...}``, each ``{"pct", "amount"}`` or None. A car with ONE energy reads it the way it always
    did (``tank``: the fuel level, for a charging car also the battery level). A car with TWO reads each one from its own reading - the battery from
    ``battery_pct`` and its size, the tank from ``fuel_level`` / ``fuel_amount`` and its size - so the petrol of a range extender is never taken for its battery."""
    both = energy.kinds(vehicle)
    first = both[0]
    capacity = vehicle["battery_kwh"] if first["electric"] else vehicle["tank_l"]
    if len(both) == 1:
        return {"main": tank(live, capacity, mode), "second": None}
    out: dict[str, dict | None] = {}
    for e in both:
        out[e["kind"]] = battery(live, vehicle["battery_kwh"]) if e["electric"] else tank(live, vehicle["tank_l"], "fuel")
    return out


def freshness(live: Live, t: Translator) -> str:
    """When the car last reported anything ("5 minutes ago", on its own: a capital letter, "Vor 5 Minuten"); empty when nothing came in yet."""
    stamp = last_signal(live)
    text = ago(stamp, t) if stamp else ""
    return text[:1].upper() + text[1:]


CONNECTED_MINUTES = 30  # a car that reported within this time counts as connected


def connected(live: Live, now: datetime | None = None) -> bool | None:
    """Is there contact with the car? True when it reported within the last half hour, False when the last report is older, None when it never
    reported anything (nothing to judge)."""
    stamp = last_signal(live)
    if stamp is None:
        return None
    return ((now or datetime.now(UTC)) - stamp).total_seconds() <= CONNECTED_MINUTES * 60


# values that are slow or that a plugin sends again by itself when it starts (warning list, due dates, VIN): they do not show that the car was awake
SLOW_KEYS = frozenset({"warnings", "vin", "service_due_days", "service_due_km", "oil_change_due_days", "oil_change_due_km"})


def last_signal(live: Live):
    """The moment the car last reported a signal (a datetime) or None. The slow values (``SLOW_KEYS``) do not count - a plugin that starts again sends them
    at once, and the car would look as if it had just been on. A car that has only such values (nothing else yet) still shows their time. What is said about
    the diagnostic plug (``car.diag.*``) is no word of the car at all."""
    of_car = {key: stamp for key, (_, stamp) in live.items() if stamp and not key.startswith("car.diag.")}
    stamps = [stamp for key, stamp in of_car.items() if key not in SLOW_KEYS] or list(of_car.values())
    return max(stamps) if stamps else None


def hero_badges(live: Live, t: Translator) -> dict[str, list[dict]]:
    """Two plaques at the car picture: ignition on the left, doors & windows on the right. Only with real data."""
    left: list[dict] = []
    right: list[dict] = []
    ign = ignition(live)
    if ign is not None:
        left.append(_badge(t("hb.ignition"), t("hb.on") if ign else t("hb.off"), "ok" if ign else "off", "power"))
    known = closures(live)
    if known:
        doors, windows = known["doors"], known["windows"]
        title = t("hb.doors_windows") if doors and windows else t("hb.doors") if doors else t("hb.windows")
        opened = [(group, name) for group in ("doors", "windows") for name, is_open in known[group].items() if is_open]
        if len(opened) == 1:
            right.append(_badge(title, t("hb.one_open", name=closure_label(*opened[0], t)), "warn", "car-door"))
        elif opened:
            right.append(_badge(title, t("hb.n_open", n=len(opened)), "warn", "car-door"))
        else:
            right.append(_badge(title, t("hb.closed"), "ok", "car-door"))
    return {"left": left, "right": right}


def _count_text(t: Translator, base: str, n: int) -> str:
    """ "1 hour ago" / "3 hours ago", "vor 1 Tag" / "vor 5 Tagen": a word of its own for one and for many. A language file that only has the
    short forms ("{n} h ago") keeps them."""
    one_many = f"{base}_one" if n == 1 else f"{base}_other"
    has = getattr(t, "has", None)
    return t(one_many, n=n) if has is None or has(one_many) else t(base, n=n)


def ago(stamp: datetime | None, t: Translator, now: datetime | None = None) -> str:
    if stamp is None:
        return ""
    seconds = max(0, int(((now or datetime.now(UTC)) - stamp).total_seconds()))
    if seconds < 60:
        return t("ago.now")
    if seconds < 3600:
        return _count_text(t, "ago.min", seconds // 60)
    if seconds < 86400:
        return _count_text(t, "ago.hours", seconds // 3600)
    return _count_text(t, "ago.days", seconds // 86400)


def seen(stamp: datetime | None, t: Translator, now: datetime | None = None) -> str:
    """When a value arrived, by the calendar: "today, 14:42", "yesterday, 14:42", then "3 days ago" (in the local time zone)."""
    if stamp is None:
        return ""
    local = stamp.astimezone()
    days = max(0, ((now or datetime.now(UTC)).astimezone().date() - local.date()).days)
    if days > 1:
        return _count_text(t, "ago.days", days)
    return t("seen.yesterday" if days else "seen.today", time=local.strftime("%H:%M"))


def coords(raw: str | None) -> tuple[float, float] | None:
    try:
        lat_text, lon_text = (raw or "").split(",")
        lat, lon = float(lat_text), float(lon_text)
    except ValueError:
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


LIVE_SECONDS = 180  # a driving car that has said nothing for this long is no longer shown as live


def live_age(live: Live, now: datetime | None = None) -> int | None:
    """Seconds since the last report of a car that is driving right now (ignition on, or a speed above zero and no word about the ignition);
    None when it is not driving or has been silent too long."""
    stamp = last_signal({k: live[k] for k in ("ignition", "position", "speed_kmh") if k in live})
    ign = ignition(live)
    if stamp is None or ign is False or (ign is None and not (_num(live, "speed_kmh") or 0) > 0):
        return None
    age = max(0, int(((now or datetime.now(UTC)) - stamp).total_seconds()))
    return age if age <= LIVE_SECONDS else None


def location(live: Live, t: Translator, now: datetime | None = None) -> dict | None:
    """The position card: title, chips (parked since, last signal) and navigation links. None without a position."""
    raw, updated = live.get("position", (None, None))
    point = coords(raw)
    if point is None:
        return None
    lat, lon = point
    ign = ignition(live)
    parked = ign is False
    chips: list[dict] = []
    since = live["ignition"][1] if parked and "ignition" in live else None
    if parked:
        chips.append(
            {
                "text": t("loc.parked_since", time=regional.ftime(since.astimezone())) if since else t("loc.parked"),
                "tone": "ok",
                "kind": "parked",
            }
        )
    if updated:
        chips.append({"text": t("loc.last_signal", ago=ago(updated, t, now)), "tone": "", "kind": "signal"})
    age = live_age(live, now)
    speed = _num(live, "speed_kmh")
    stamp = live.get("speed_kmh", (None, None))[1]
    fresh = age is not None and speed is not None and stamp and ((now or datetime.now(UTC)) - stamp).total_seconds() <= LIVE_SECONDS
    shown = units.of()
    return {
        "live_age": age,
        "speed": f"{round(shown.d(speed)):g} {shown.speed_unit}" if fresh else "",
        "lat": f"{lat:.6f}",
        "lon": f"{lon:.6f}",
        "coords": f"{lat:.5f}, {lon:.5f}",
        "title": (
            (t("loc.here_since", time=regional.ftime(since.astimezone())) if since else t("loc.here"))
            if parked
            else (t("loc.driving") if ign else t("loc.last_known"))
        ),
        "chips": chips,
    }  # (the way there is the button *Start route*: the link comes from navproviders.py, for the app of the person who looks)


DOOR_ORDER = ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood")
WINDOW_ORDER = ("front_left", "front_right", "rear_left", "rear_right", "sunroof")


def lock(live: Live) -> bool | None:
    """True = locked, False = unlocked, None = unknown."""
    value = live.get("locked", (None, None))[0]
    return True if value == "locked" else False if value == "unlocked" else None


def alarm_state(live: Live) -> str | None:
    """armed / disarmed / triggered / off, None while the car says nothing about an alarm system."""
    value = live.get("alarm_state", (None, None))[0]
    return value if value in ("armed", "disarmed", "triggered", "off") else None


def alarm_age(live: Live, t: Translator, now: datetime | None = None) -> str:
    """ "Updated 5 minutes ago" for what the car last said about its alarm system; "" while it says nothing."""
    stamp = live["alarm_state"][1] if alarm_state(live) else None
    return t("sec.updated", ago=ago(stamp, t, now)) if stamp else ""


def parking_brake(live: Live) -> bool | None:
    """True = applied, False = released, None = unknown."""
    value = live.get("parking_brake", (None, None))[0]
    return True if value == "yes" else False if value == "no" else None


def open_closures(live: Live) -> list[tuple[str, str]]:
    """Every door and window that is open, as (group, name)."""
    known = closures(live) or {"doors": {}, "windows": {}}
    return [(group, name) for group in ("doors", "windows") for name, is_open in known[group].items() if is_open]


def _ordered(items: dict[str, bool], order: tuple[str, ...]) -> list[tuple[str, bool]]:
    return [(n, items[n]) for n in order if n in items] + sorted((n, o) for n, o in items.items() if n not in order)


def security_view(live: Live, t: Translator, now: datetime | None = None) -> dict | None:
    """Everything the Security page shows about doors, windows and the lock. None while the car reported none of it."""
    known = closures(live)
    locked = lock(live)
    if known is None and locked is None:
        return None
    view: dict = {
        "lock": None,
        "headline": None,
        "tone": "off",
        "title": "",
        "stamp": "",
        "subline": "",
        "doors": [],
        "windows": [],
        "zones": {"doors": {}, "windows": {}},
        "open_items": [],
    }
    if locked is not None:
        stamp = live["locked"][1]
        view["lock"] = {
            "text": t("sec.locked") if locked else t("sec.unlocked"),
            "tone": "ok" if locked else "warn",
            "ago": t("sec.updated", ago=ago(stamp, t, now)) if stamp else "",
        }
    if known is not None:
        doors, windows = known["doors"], known["windows"]
        opened = open_closures(live)
        if not opened:
            view["headline"], view["tone"] = t("sec.all_closed"), "ok"
        elif len(opened) == 1:
            view["headline"], view["tone"] = t("hb.one_open", name=closure_label(*opened[0], t)), "warn"
        else:
            view["headline"], view["tone"] = t("hb.n_open", n=len(opened)), "warn"
        title = t("hb.doors_windows") if doors and windows else t("hb.doors") if doors else t("hb.windows")
        stamps = [live[k][1] for k in ("doors", "windows") if k in live and live[k][1]]
        view["title"] = title
        view["stamp"] = t("sec.updated", ago=ago(max(stamps), t, now)) if stamps else ""
        view["subline"] = f"{title} · {view['stamp']}" if stamps else title
        view["doors"] = [{"name": n, "label": closure_label("doors", n, t), "open": o} for n, o in _ordered(doors, DOOR_ORDER)]
        view["windows"] = [{"name": n, "label": closure_label("windows", n, t), "open": o} for n, o in _ordered(windows, WINDOW_ORDER)]
        view["zones"] = {"doors": dict(doors), "windows": dict(windows)}  # what the picture of the car colours
        view["open_items"] = [{"group": g, "label": closure_label(g, n, t)} for g, n in opened]
    return view


def security_tile(live: Live, t: Translator) -> dict:
    """What the Security tile lists in its detailed level: the central locking (when the car reports it) and, one row each, every open door and window and every
    message of the car (``text``, ``state``, ``tone`` - the word and the colour at the right)."""
    locked = lock(live)
    rows = [{"text": closure_label(group, name, t), "state": t("sec.is_open"), "tone": "soon"} for group, name in open_closures(live)]
    rows += [
        {"text": m["text"], "state": t("vm.warning") if m["kind"] == "warning" else t("sev." + m["severity"]), "tone": m["severity"]}
        for m in car_messages(live, t)
    ]
    state = None if locked is None else {"state": t("sec.locked") if locked else t("sec.unlocked"), "tone": "ok" if locked else "soon"}
    triggered = alarm_state(live) == "triggered"  # before everything else: the tile says it at every level
    if triggered:
        rows.insert(0, {"text": t("cd.alarm_state"), "state": t("sec.alarm_triggered"), "tone": "overdue"})
    return {"lock": state, "rows": rows, "alarm": triggered, "since": alarm_since(live, t)}


LIGHT_NAMES = ("low_beam", "high_beam", "hazard", "parking", "fog")

# One icon for every channel of the Plugin API (connectors.CLAIMABLE; a test keeps this complete: a new field gets its icon here).
CHANNEL_ICONS = {
    "odometer_km": "counter",
    "vin": "identifier",
    "position": "map-marker-radius",
    "place": "map-marker-radius",
    "street": "map-marker-radius",
    "driver": "account",
    "heading_deg": "arrow-expand-all",
    "ignition": "car-key",
    "speed_kmh": "speedometer",
    "speed_limit_kmh": "sign-limit",
    "parking_brake": "car-brake-parking",
    "alarm_state": "shield-car",
    "fuel_level_pct": "fuel",
    "fuel_amount": "fuel",
    "range_km": "map-marker-distance",
    "electric_range_km": "ev-station",
    "consumption_l_100km": "gas-station",
    "consumption_kwh_100km": "lightning-bolt",
    "adblue_level_pct": "water-percent",
    "adblue_range_km": "water-percent",
    "dpf_soot_g": "cloud-outline",
    "dpf_regen_km_since": "map-marker-distance",
    "dpf_regen_h_since": "timer-outline",
    "dpf_regen_aborted": "counter",
    "oil_ash_g": "liquid-spot",
    "dpf_soot_warn_g": "cloud-outline",
    "dpf_soot_max_g": "cloud-outline",
    "oil_ash_max_g": "liquid-spot",
    "battery_pct": "battery-charging",
    "battery_12v_v": "car-battery",
    "battery_12v_pct": "car-battery",
    "charging": "plug",
    "plugged": "ev-plug-type2",
    "charge_power_kw": "lightning-bolt",
    "charge_limit_pct": "battery-charging",
    "charge_minutes_left": "timer-outline",
    "charge_state": "ev-station",
    "charge_mode": "refresh-auto",
    "charge_fault": "alert-circle-outline",
    "charge_session_kwh": "counters",
    "charge_session_minutes": "clock",
    "charge_voltage_v": "fuse",
    "charge_current_a": "fuse-blade",
    "charge_phases": "sitemap",
    "charge_current_limit_a": "fuse-alert",
    "charge_total_kwh": "counter",
    "charge_temp_c": "thermometer",
    "outside_temp_c": "weather-cloudy",
    "cabin_temp_c": "snowflake",
    "target_temp_c": "thermometer",
    "coolant_temp_c": "coolant-temperature",
    "oil_temp_c": "oil-temperature",
    "gearbox_oil_temp_c": "oil-temperature",
    "clutch_temp_c": "car-clutch",
    "gear": "car-shift-pattern",
    "engine_rpm": "engine",
    "boost_bar": "car-turbocharger",
    "rail_pressure_bar": "gauge",
    "air_mass_g_s": "fan",
    "exhaust_temp_c": "thermometer",
    "nox_ppm": "cloud-outline",
    "dpf_temp_before_c": "thermometer",
    "dpf_temp_after_c": "thermometer",
    "dpf_pressure_hpa": "gauge",
    "dpf_regen_l_since": "gas-station",
    "climate_on": "air-conditioner",
    "oil_level_pct": "oil-level",
    "washer_low": "wiper-wash",
    "brake_pad_warning": "car-brake-alert",
    "coolant_low": "coolant-temperature",
    "brake_fluid_low": "car-brake-fluid-level",
    "additive_level_pct": "water",
    "oil_warning": "oil",
    "service_due_days": "wrench",
    "service_due_km": "wrench",
    "oil_change_due_days": "wrench-clock",
    "oil_change_due_km": "wrench-clock",
    "warnings": "alert-outline",
    "locked": "car-door-lock",
    "lights": "car-light-dimmed",
    "doors": "car-door",
    "windows": "window-closed-variant",
    "tyre_pressure_bar": "car-tire-alert",
    **{f"tyre_pressure_bar.{w}": "car-tire-alert" for w in ("fl", "fr", "rl", "rr")},
    **{f"doors.{n}": "car-door" for n in ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood")},
    **{f"windows.{n}": "window-closed-variant" for n in ("front_left", "front_right", "rear_left", "rear_right", "sunroof")},
    "car.diag.state": "car-connected",
    "car.diag.adapter": "car-wrench",
    "car.diag.address": "server",
    "car.diag.firmware": "memory",
    "car.diag.protocol": "swap-vertical",
    "car.diag.error": "alert-circle-outline",
    "lights.low_beam": "car-light-dimmed",
    "lights.high_beam": "car-light-high",
    "lights.hazard": "hazard-lights",
    "lights.parking": "car-parking-lights",
    "lights.fog": "car-light-fog",
}
# What a delivery of each channel looks like, shown at the right of the list of channels: an example of the VALUE as the Plugin API takes it (base units).
CHANNEL_SAMPLES = {
    "odometer_km": "52340 km",
    "vin": "A–Z 0–9",
    "position": "lat, lon",
    "place": "Example town",
    "street": "Example street 1",
    "driver": "Driver A",
    "heading_deg": "270 °",
    "speed_kmh": "50 km/h",
    "speed_limit_kmh": "80 km/h",
    "fuel_level_pct": "65 %",
    "fuel_amount": "42 L/kWh",
    "range_km": "480 km",
    "electric_range_km": "45 km",
    "consumption_l_100km": "6.4 L/100 km",
    "consumption_kwh_100km": "18.5 kWh/100 km",
    "adblue_level_pct": "70 %",
    "adblue_range_km": "6000 km",
    "dpf_soot_g": "12 g",
    "dpf_regen_km_since": "180 km",
    "dpf_regen_h_since": "3 h",
    "dpf_regen_aborted": "0",
    "oil_ash_g": "36 g",
    "dpf_soot_warn_g": "40 g",
    "dpf_soot_max_g": "50 g",
    "oil_ash_max_g": "80 g",
    "battery_pct": "80 %",
    "battery_12v_v": "12.4 V",
    "battery_12v_pct": "82 %",
    "charge_power_kw": "11 kW",
    "charge_limit_pct": "80 %",
    "charge_minutes_left": "90 min",
    "charge_state": "charging",
    "alarm_state": "armed",
    "charge_mode": "Text",
    "charge_fault": "Text",
    "charge_session_kwh": "12.5 kWh",
    "charge_session_minutes": "45 min",
    "charge_voltage_v": "230 V",
    "charge_current_a": "16 A",
    "charge_phases": "3",
    "charge_current_limit_a": "16 A",
    "charge_total_kwh": "1250 kWh",
    "charge_temp_c": "35 °C",
    "outside_temp_c": "-3 °C",
    "cabin_temp_c": "21 °C",
    "target_temp_c": "21 °C",
    "coolant_temp_c": "90 °C",
    "oil_temp_c": "95 °C",
    "gearbox_oil_temp_c": "80 °C",
    "clutch_temp_c": "90 °C",
    "gear": "3",
    "engine_rpm": "1800 rpm",
    "boost_bar": "1.4 bar",
    "rail_pressure_bar": "1200 bar",
    "air_mass_g_s": "25 g/s",
    "exhaust_temp_c": "350 °C",
    "nox_ppm": "120 ppm",
    "dpf_temp_before_c": "300 °C",
    "dpf_temp_after_c": "280 °C",
    "dpf_pressure_hpa": "20 hPa",
    "dpf_regen_l_since": "9.5 L",
    "oil_level_pct": "75 %",
    "additive_level_pct": "50 %",
    "service_due_days": "120 d",
    "service_due_km": "8000 km",
    "oil_change_due_days": "120 d",
    "oil_change_due_km": "8000 km",
    "warnings": "code: Text",
    "tyre_pressure_bar": "fl … rr: 2.4 bar",
    **{f"tyre_pressure_bar.{w}": "2.4 bar" for w in ("fl", "fr", "rl", "rr")},
    **{
        k: "true / false"
        for k in (
            "ignition",
            "locked",
            "charging",
            "plugged",
            "climate_on",
            "parking_brake",
            "oil_warning",
            "washer_low",
            "coolant_low",
            "brake_fluid_low",
            "brake_pad_warning",
        )
    },
    "doors": '{"front_left": true, "trunk": false}',
    "windows": '{"front_left": true, "sunroof": false}',
    "lights": '{"low_beam": true, "fog": false}',
    **{f"doors.{n}": "true / false" for n in ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood")},
    **{f"windows.{n}": "true / false" for n in ("front_left", "front_right", "rear_left", "rear_right", "sunroof")},
    **{f"lights.{n}": "true / false" for n in LIGHT_NAMES},
    "car.diag.state": "connected",
    "car.diag.adapter": "ELM327 v2.3",
    "car.diag.address": "plug.example.com",
    "car.diag.firmware": "1.4",
    "car.diag.protocol": "CAN 500",
    "car.diag.error": "no answer",
}


def is_fault_code(code: str) -> bool:
    """A code a mechanic can look up (P0420, U0100, 0x1A2B, E123 ...) has a digit and is no phrase; the word a plugin names a message by (``washer_fluid``,
    ``battery_12v``) says nothing the text does not say."""
    return any(ch.isdigit() for ch in code) and "_" not in code and " " not in code


def _worded(code: str, text: str) -> str:
    """A source that only knows the code (its text IS the code: ``P0420``) gets the title of the catalog of fault codes in the language of the page (``faultcodes.py``);
    a text that says something is never replaced."""
    if text.strip().upper() == code.upper():
        return faultcodes.title(code, config.language()) or text
    return text


def alarm_since(live: Live, t: Translator, now: datetime | None = None) -> str:
    """ "Since today, 14:32" while the alarm is triggered (the moment it went off, kept by ``connectors._store``); "" otherwise and where it is not known."""
    stamp = _parse(live.get("alarm_since", (None, None))[0]) if alarm_state(live) == "triggered" else None
    if stamp is None:
        return ""
    local = stamp.astimezone()
    days = ((now or datetime.now(UTC)).astimezone().date() - local.date()).days
    if days in (0, 1):
        return t("sec.since", when=t("seen.yesterday" if days else "seen.today", time=regional.ftime(local)))
    return t("sec.since", when=regional.fdatetime(stamp))


def car_messages(live: Live, t: Translator) -> list[dict]:
    """What the car itself says needs attention: its messages (warnings) and a service that is due soon or overdue. ``show_code``: the code is one to show with the text."""
    out = [
        {"code": code, "text": _worded(code, text), "severity": "overdue", "show_code": is_fault_code(code), "kind": "warning"}
        for code, text in warnings(live)
    ]

    def num(key: str) -> float | None:
        try:
            return float(live[key][0]) if key in live and live[key][0] not in (None, "") else None
        except ValueError:
            return None

    for prefix, code, label in (("service", "service", "vm.service"), ("oil_change", "oil_change", "vm.oil_change")):
        days, km = num(f"{prefix}_due_days"), num(f"{prefix}_due_km")
        parts, severity = [], None
        if days is not None and days <= 30:
            parts.append(t("cd.in_days", n=int(days)) if days >= 0 else t("due.since_days", n=int(-days)))
            severity = "overdue" if days < 0 else "soon"
        if km is not None and km <= 1000:
            parts.append(t("cd.in_km", n=units.of().dist_str(km)) if km >= 0 else t("due.since_km", n=units.of().dist_str(-km)))
            severity = "overdue" if km < 0 or severity == "overdue" else "soon"
        if parts:
            out.append(
                {"code": code, "text": t(label) + ": " + " · ".join(parts), "severity": severity, "show_code": False, "kind": "service"}
            )
    return out


def low_tyres(conn, vehicle_id: int, live: Live, margin: float = 0.3) -> set[str]:
    """Wheels (fl, fr, rl, rr) whose last reported pressure is more than ``margin`` bar under the recommended one of the season on the car."""
    actual = parse_numbers(live["tyre_pressure_bar"][0]) if "tyre_pressure_bar" in live else {}
    if not actual:
        return set()
    row = conn.execute("SELECT season FROM tires WHERE vehicle_id = ? AND mounted = 1", (vehicle_id,)).fetchone()
    goal = conn.execute(
        "SELECT front_bar, rear_bar FROM tire_pressure WHERE vehicle_id = ? AND season = ?",
        (vehicle_id, row["season"] if row else "summer"),
    ).fetchone()
    if goal is None:
        return set()
    wanted = {"fl": goal["front_bar"], "fr": goal["front_bar"], "rl": goal["rear_bar"], "rr": goal["rear_bar"]}
    return {w for w, bar in actual.items() if wanted.get(w) is not None and bar < wanted[w] - margin}
