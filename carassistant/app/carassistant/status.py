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

from . import config, db, energy, faultcodes, i18n, regional, units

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


def rows(conn: sqlite3.Connection, vehicle_id: int) -> Live:
    """The live values of a vehicle with the time each one arrived."""
    return {
        r["key"]: (r["value"], _parse(r["updated"]))
        for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))
    }


def map_tiles_enabled(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, MAP_SETTING, "0") == "1"


def ignition(live: Live) -> bool | None:
    value = live.get("ignition", (None, None))[0]
    return True if value == "on" else False if value == "off" else None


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


def closure_label(group: str, name: str, t: Translator) -> str:
    """'Front left door'; an unknown name is shown as written, only prettified."""
    key = f"{'door' if group == 'doors' else 'window'}.{name}"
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
    at once, and the car would look as if it had just been on. A car that has only such values (nothing else yet) still shows their time."""
    stamps = [stamp for key, (_, stamp) in live.items() if stamp and key not in SLOW_KEYS]
    stamps = stamps or [stamp for _, stamp in live.values() if stamp]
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


def _coords(raw: str | None) -> tuple[float, float] | None:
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
    point = _coords(raw)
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
    return {"lock": state, "rows": rows, "alarm": triggered}


LIGHT_NAMES = ("low_beam", "high_beam", "hazard", "parking")

# One icon for every channel of the Plugin API (connectors.CLAIMABLE; a test keeps this complete: a new field gets its icon here).
CHANNEL_ICONS = {
    "odometer_km": "counter",
    "vin": "identifier",
    "position": "map-marker-radius",
    "place": "map-marker-radius",
    "street": "map-marker-radius",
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
}
# What a delivery of each channel looks like, shown at the right of the list of channels: an example of the VALUE as the Plugin API takes it (base units).
CHANNEL_SAMPLES = {
    "odometer_km": "52340 km",
    "vin": "A–Z 0–9",
    "position": "lat, lon",
    "place": "Example town",
    "street": "Example street 1",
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
}
CAR_DATA_MAX = 30  # the most values the *Vehicle data* widget shows
# the groups of its list of values (the settings window of the widget): the id of a row -> its group; what is not named here and has no ``charge_`` in front is "other"
CAR_DATA_GROUPS: tuple[str, ...] = ("drive", "energy", "charge", "temp", "engine", "body", "other")
_GROUP_OF = {
    **dict.fromkeys(
        ("speed", "speed_limit", "heading_deg", "odometer_km", "ignition", "parking_brake", "lights", "place", "street"), "drive"
    ),
    **dict.fromkeys(
        ("fuel_level_pct", "fuel_amount", "range_km", "electric_range_km", "consumption", "consumption_kwh", "adblue", "battery12"),
        "energy",
    ),
    **dict.fromkeys(("battery", "charging"), "charge"),
    **dict.fromkeys(("outside", "cabin", "coolant", "oil_temp"), "temp"),
    **dict.fromkeys(
        (
            "oil_level",
            "washer",
            "coolant_lvl",
            "brake",
            "brake_fluid",
            "additive",
            "service",
            "oil_change",
            "dpf_soot_g",
            "dpf_regen_km_since",
            "dpf_regen_h_since",
            "dpf_regen_aborted",
            "oil_ash_g",
            "dpf_soot_warn_g",
            "dpf_soot_max_g",
            "oil_ash_max_g",
        ),
        "engine",
    ),
    **dict.fromkeys(("doors", "windows", "locked", "alarm_state", "tyres", "warnings"), "body"),
}


def car_data_group(row_id: str) -> str:
    return _GROUP_OF.get(row_id) or ("charge" if row_id.startswith("charge_") else "other")


def _g(value: float) -> str:
    """A live value as the language writes it: no needless zeros, the decimal sign of the language (12,5)."""
    return i18n.decimal_text(f"{value:g}", config.language())


def car_data(live: Live, t: Translator, base: str = "L", chosen: str = "") -> list[dict]:
    """What a plugin may send, as small label/value rows of the *Vehicle data* widget. Every row has an id (``id``) and says whether it is shown (``on``):
    without a choice the classic set (temperatures, speed, battery, charging, tyres, service ...), else the rows named in ``chosen`` (comma separated);
    never more than ``CAR_DATA_MAX``."""

    def num(key: str) -> float | None:
        try:
            return float(live[key][0]) if key in live and live[key][0] not in (None, "") else None
        except ValueError:
            return None

    shown = units.of()  # speed, temperatures, consumption and pressure in the units of Settings -> Region
    deg = shown.temp_unit

    def temp(value: float) -> str:
        return f"{_g(round(shown.t(value), 1))} {deg}"

    out: list[dict] = []
    if (v := num("speed_kmh")) is not None and v > 0:
        out.append(
            {
                "id": "speed",
                "icon": CHANNEL_ICONS["speed_kmh"],
                "label": t("cd.speed"),
                "value": f"{_g(round(shown.d(v)))} {shown.speed_unit}",
            }
        )
    if (v := num("outside_temp_c")) is not None:
        out.append({"id": "outside", "icon": CHANNEL_ICONS["outside_temp_c"], "label": t("cd.outside"), "value": temp(v)})
    if (v := num("coolant_temp_c")) is not None:
        out.append({"id": "coolant", "icon": CHANNEL_ICONS["coolant_temp_c"], "label": t("cd.coolant"), "value": temp(v)})
    if (v := num("oil_temp_c")) is not None:
        out.append({"id": "oil_temp", "icon": CHANNEL_ICONS["oil_temp_c"], "label": t("cd.oil"), "value": temp(v)})
    if (v := num("consumption")) is not None:
        out.append(
            {
                "id": "consumption",
                "icon": CHANNEL_ICONS["consumption_l_100km"],
                "label": t("cd.consumption"),
                "value": f"{_g(round(shown.c(v, base), 1))} {shown.consumption_unit(base)}",
            }
        )
    if (v := num("consumption_kwh")) is not None:  # the electric part of a car with two energies: its own figure, next to the fuel's
        out.append(
            {
                "id": "consumption_kwh",
                "icon": CHANNEL_ICONS["consumption_kwh_100km"],
                "label": t("cd.consumption_electric"),
                "value": f"{_g(round(shown.c(v, 'kWh'), 1))} {shown.consumption_unit('kWh')}",
            }
        )
    cabin, target, climate = num("cabin_temp_c"), num("target_temp_c"), live.get("climate_on", (None,))[0]
    if cabin is not None or climate in ("yes", "no"):
        text = temp(cabin) if cabin is not None else ""
        if climate == "yes":
            text = (text + " · " if text else "") + t("cd.climate_on") + (f" → {temp(target)}" if target is not None else "")
        out.append({"id": "cabin", "icon": CHANNEL_ICONS["cabin_temp_c"], "label": t("cd.cabin"), "value": text or t("cd.climate_off")})
    if (v := num("battery_12v_v")) is not None:
        out.append({"id": "battery12", "icon": CHANNEL_ICONS["battery_12v_v"], "label": t("cd.battery12"), "value": f"{_g(v)} V"})
    if (v := num("battery_pct")) is not None:
        out.append({"id": "battery", "icon": CHANNEL_ICONS["battery_pct"], "label": t("cd.battery_hv"), "value": f"{_g(v)} %"})
    charging, plugged = live.get("charging", (None,))[0], live.get("plugged", (None,))[0]
    if charging in ("yes", "no") or plugged in ("yes", "no"):
        power, limit, mins = num("charge_power_kw"), num("charge_limit_pct"), num("charge_minutes_left")
        if charging == "yes":
            text = t("cd.charging_on") + (f" · {_g(power)} kW" if power else "") + (f" · {_g(mins)} min" if mins else "")
        else:
            text = t("cd.plugged") if plugged == "yes" else t("cd.charging_off")
        if limit is not None:
            text += f" · {t('cd.limit')} {_g(limit)} %"
        out.append({"id": "charging", "icon": CHANNEL_ICONS["charging"], "label": t("cd.charging"), "value": text})
    tyres = parse_numbers(live["tyre_pressure_bar"][0]) if "tyre_pressure_bar" in live else {}
    if tyres:
        order = ("fl", "fr", "rl", "rr")
        out.append(
            {
                "id": "tyres",
                "icon": CHANNEL_ICONS["tyre_pressure_bar"],
                "label": t("cd.tyres"),
                "value": " · ".join(f"{_g(round(units.of().p(tyres[w]), 1))}" for w in order if w in tyres) + f" {units.of().press_unit}",
            }
        )
    lights = [name for name, on in parse_flags(live["lights"][0] if "lights" in live else None).items() if on]
    if lights:
        out.append(
            {
                "id": "lights",
                "icon": CHANNEL_ICONS["lights"],
                "label": t("cd.lights"),
                "value": ", ".join(t("cd.light." + n) if n in LIGHT_NAMES else n for n in lights),
            }
        )
    if live.get("parking_brake", (None,))[0] == "yes":
        out.append({"id": "parking_brake", "icon": CHANNEL_ICONS["parking_brake"], "label": t("cd.parking_brake"), "value": t("cd.on")})
    if (v := num("speed_limit_kmh")) is not None and v > 0:
        out.append(
            {
                "id": "speed_limit",
                "icon": CHANNEL_ICONS["speed_limit_kmh"],
                "label": t("cd.speed_limit"),
                "value": f"{_g(round(shown.d(v)))} {shown.speed_unit}",
            }
        )
    level, ad_range = num("adblue_level_pct"), num("adblue_range_km")
    if level is not None or ad_range is not None:
        text = " · ".join(
            b for b in (f"{_g(level)} %" if level is not None else "", units.of().dist_str(ad_range) if ad_range is not None else "") if b
        )
        out.append({"id": "adblue", "icon": CHANNEL_ICONS["adblue_level_pct"], "label": t("cd.adblue"), "value": text})
    oil_level, oil_warn = num("oil_level_pct"), live.get("oil_warning", (None,))[0]
    if oil_level is not None or oil_warn == "yes":
        text = f"{_g(oil_level)} %" if oil_level is not None else ""
        if oil_warn == "yes":
            text = (text + " · " if text else "") + t("cd.oil_warning")
        out.append({"id": "oil_level", "icon": CHANNEL_ICONS["oil_level_pct"], "label": t("cd.oil_level"), "value": text})
    if live.get("brake_pad_warning", (None,))[0] == "yes":
        out.append({"id": "brake", "icon": CHANNEL_ICONS["brake_pad_warning"], "label": t("cd.brake"), "value": t("cd.brake_warn")})
    for key, ident, label in (("coolant_low", "coolant_lvl", "cd.coolant_lvl"), ("brake_fluid_low", "brake_fluid", "cd.brake_fluid")):
        if live.get(key, (None,))[0] == "yes":
            out.append({"id": ident, "icon": CHANNEL_ICONS[key], "label": t(label), "value": t("cd.low")})
    if live.get("washer_low", (None,))[0] == "yes":
        out.append({"id": "washer", "icon": CHANNEL_ICONS["washer_low"], "label": t("cd.washer"), "value": t("cd.washer_low")})
    for key, ident, label in (("additive_level_pct", "additive", "cd.additive"),):
        if (pct := num(key)) is not None:
            out.append({"id": ident, "icon": CHANNEL_ICONS[key], "label": t(label), "value": f"{_g(pct)} %"})
    for prefix, label in (("service", "cd.service"), ("oil_change", "cd.oil_change")):
        days, km = num(f"{prefix}_due_days"), num(f"{prefix}_due_km")
        if days is not None or km is not None:
            bits = []
            if days is not None:
                bits.append(t("cd.in_days", n=int(days)) if days >= 0 else t("cd.overdue_days", n=int(-days)))
            if km is not None:
                bits.append(t("cd.in_km", n=units.of().dist_str(km)) if km >= 0 else t("cd.overdue_km", n=units.of().dist_str(-km)))
            out.append({"id": prefix, "icon": CHANNEL_ICONS[f"{prefix}_due_km"], "label": t(label), "value": " · ".join(bits)})
    classic = {row["id"] for row in out}
    out += _further_rows(live, t, base)
    wanted = set(chosen.split(",")) if chosen else classic
    free = CAR_DATA_MAX
    for row in out:
        row["group"] = car_data_group(row["id"])
        row["on"] = row["id"] in wanted and free > 0
        free -= row["on"]
    return out


def _further_rows(live: Live, t: Translator, base: str) -> list[dict]:
    """The channels that have no row of their own in the classic set: they show only when somebody ticks them."""
    shown = units.of()
    out: list[dict] = []

    def add(name: str, value: str, label: str = "") -> None:
        out.append({"id": name, "icon": CHANNEL_ICONS[name], "label": t(label or f"hab.slot.{name}"), "value": value})

    def raw(key: str) -> str:
        return str(live[key][0]) if key in live and live[key][0] not in (None, "") else ""

    for name, key, text in (
        ("odometer_km", "odometer_km", lambda v: shown.dist_str(v)),
        ("fuel_level_pct", "fuel_level", lambda v: f"{_g(v)} %"),
        ("fuel_amount", "fuel_amount", lambda v: f"{_g(round(shown.v(v, base), 1))} {shown.vol_unit(base)}"),
        ("range_km", "range_km", lambda v: shown.dist_str(v)),
        ("electric_range_km", "electric_range_km", lambda v: shown.dist_str(v)),
        ("heading_deg", "heading_deg", lambda v: f"{_g(v)}°"),
        ("charge_session_kwh", "charge_session_kwh", lambda v: f"{_g(v)} kWh"),
        ("charge_session_minutes", "charge_session_minutes", lambda v: f"{_g(v)} min"),
        ("charge_voltage_v", "charge_voltage_v", lambda v: f"{_g(v)} V"),
        ("charge_current_a", "charge_current_a", lambda v: f"{_g(v)} A"),
        ("charge_phases", "charge_phases", lambda v: f"{_g(v)}"),
        ("charge_current_limit_a", "charge_current_limit_a", lambda v: f"{_g(v)} A"),
        ("charge_total_kwh", "charge_total_kwh", lambda v: f"{_g(v)} kWh"),
        ("charge_temp_c", "charge_temp_c", lambda v: f"{_g(round(shown.t(v), 1))} {shown.temp_unit}"),
        ("dpf_soot_g", "dpf_soot_g", lambda v: f"{_g(round(v, 1))} g"),
        ("dpf_regen_km_since", "dpf_regen_km_since", lambda v: shown.dist_str(v)),
        ("dpf_regen_h_since", "dpf_regen_h_since", lambda v: f"{_g(round(v, 1))} h"),
        ("dpf_regen_aborted", "dpf_regen_aborted", lambda v: f"{_g(v)}"),
        ("oil_ash_g", "oil_ash_g", lambda v: f"{_g(round(v, 1))} g"),
        ("dpf_soot_warn_g", "dpf_soot_warn_g", lambda v: f"{_g(round(v, 1))} g"),
        ("dpf_soot_max_g", "dpf_soot_max_g", lambda v: f"{_g(round(v, 1))} g"),
        ("oil_ash_max_g", "oil_ash_max_g", lambda v: f"{_g(round(v, 1))} g"),
    ):
        try:
            number = float(raw(key)) if raw(key) else None
        except ValueError:
            number = None
        if number is not None:
            add(name, text(number))
    for name in ("vin", "charge_mode", "charge_fault", "place", "street"):
        if raw(name):
            add(name, raw(name))
    if raw("charge_state"):
        add("charge_state", t("wb.st." + raw("charge_state")))
    if ignition(live) is not None:
        add("ignition", t("cd.on" if ignition(live) else "cd.off"), "cd.ignition")
    if (locked := lock(live)) is not None:
        add("locked", t("sec.locked" if locked else "sec.unlocked"), "cd.lock")
    if alarm := alarm_state(live):
        add("alarm_state", t("sec.alarm_" + alarm))
    known = closures(live) or {"doors": {}, "windows": {}}
    for group in ("doors", "windows"):
        if known[group]:
            opened = [closure_label(group, n, t) for n, is_open in known[group].items() if is_open]
            add(group, ", ".join(opened) if opened else t("cd.closed"))
    if warnings(live):
        add("warnings", str(len(warnings(live))))
    return out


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
