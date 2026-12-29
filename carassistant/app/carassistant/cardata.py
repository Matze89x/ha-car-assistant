"""The rows of the *Vehicle data* widget of Home (``templates/widgets/car_data.html``): every value the car has as one line of label and value; the person
ticks in the settings window of the widget which lines show. Nothing here reads the database: ``live`` comes from ``status.rows``, the plugins' own
channels from ``owndata.rows``.

The rows come in this order, and that is the order in the widget:

1. the *classic* set, what the widget shows without a choice (``_classic``)
2. the other channels of the Plugin API (``_channels``)
3. the single parts: one door, window, wheel or light, and the states a classic row has only while something is wrong (``_parts``)
4. the plugins' own channels (``owndata.rows``)

A row is ``{"id", "channel", "icon", "label", "value", "group", "on"}``. The id is what the stored choice names, so it never changes.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

from . import config, i18n, units
from .status import (
    CHANNEL_ICONS,
    LIGHT_NAMES,
    LIVE_SECONDS,
    Live,
    Translator,
    alarm_state,
    closure_label,
    closures,
    connected,
    coords,
    ignition,
    lock,
    parse_flags,
    parse_numbers,
    parse_warnings,
    warnings,
)

MAX_ROWS = 500  # the most lines the widget shows: every channel, every single part and the 300 own channels a car can hold
# the headings of the settings window, in their order (static/widgets.js has the same order, the words are ``cd.g.<group>``); a plugin's own channels
# stand after them under the name of the plugin (``own:<id>``)
GROUPS: tuple[str, ...] = ("drive", "energy", "charge", "temp", "engine", "body", "other")
_GROUP_OF = {
    **dict.fromkeys(
        (
            "speed",
            "speed_limit",
            "heading_deg",
            "odometer_km",
            "ignition",
            "parking_brake",
            "driver",
            "lights",
            "place",
            "street",
            "position",
            "gear",
            "engine_rpm",
        ),
        "drive",
    ),
    **dict.fromkeys(
        (
            "fuel_level_pct",
            "fuel_amount",
            "range_km",
            "electric_range_km",
            "consumption",
            "consumption_kwh",
            "adblue",
            "battery12",
            "battery12_pct",
        ),
        "energy",
    ),
    **dict.fromkeys(("battery", "charging", "plugged"), "charge"),
    **dict.fromkeys(
        ("outside", "cabin", "coolant", "oil_temp", "climate_on", "target_temp_c", "gearbox_oil_temp_c", "clutch_temp_c", "exhaust_temp_c"),
        "temp",
    ),
    **dict.fromkeys(
        (
            "oil_level",
            "oil_warning",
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
            "boost_bar",
            "rail_pressure_bar",
            "air_mass_g_s",
            "nox_ppm",
            "dpf_temp_before_c",
            "dpf_temp_after_c",
            "dpf_pressure_hpa",
            "dpf_regen_l_since",
        ),
        "engine",
    ),
    **dict.fromkeys(("doors", "windows", "locked", "alarm_state", "tyres", "warnings"), "body"),
}
# one part of a whole (``doors.trunk``, ``lights.hazard``): the group of the whole
_GROUP_OF_PART = {"doors": "body", "windows": "body", "tyre_pressure_bar": "body", "lights": "drive"}
_WHEELS = ("fl", "fr", "rl", "rr")


def group_of(row_id: str) -> str:
    part, dot, _name = row_id.partition(".")
    if dot and part in _GROUP_OF_PART:
        return _GROUP_OF_PART[part]
    return _GROUP_OF.get(row_id) or ("charge" if row_id.startswith("charge_") else "other")


class _Sheet:
    """The live values with the words and units of this page, and the rows made of them."""

    def __init__(self, live: Live, t: Translator, base: str):
        self.live, self.t, self.base = live, t, base
        self.units = units.of()  # speed, temperature, consumption and pressure as Settings -> Region say
        self.out: list[dict] = []
        self.taken: set[str] = set()

    def add(self, ident: str, channel: str, label: str, value: str) -> None:
        """One row; the first that has an id keeps it."""
        if ident in self.taken:
            return
        self.taken.add(ident)
        name = ident if "." in ident else channel  # (the selection writes it small under the label: ``speed_kmh``, ``doors.front_left``)
        self.out.append({"id": ident, "channel": name, "icon": CHANNEL_ICONS[channel], "label": label, "value": value})

    def raw(self, key: str) -> str:
        value = self.live.get(key, (None,))[0]
        return "" if value in (None, "") else str(value)

    def num(self, key: str) -> float | None:
        try:
            number = float(self.raw(key) or "x")
        except ValueError:
            return None
        return number if math.isfinite(number) else None

    def speed_now(self) -> float | None:
        """The speed, unless it is an old one above zero: like the position card, a car that went quiet is not "driving" (``status.LIVE_SECONDS``)."""
        value = self.num("speed_kmh")
        stamp = self.live.get("speed_kmh", (None, None))[1]
        if value and stamp and (datetime.now(UTC) - stamp).total_seconds() > LIVE_SECONDS:
            return None
        return value

    def flag(self, key: str) -> bool | None:
        return {"yes": True, "no": False}.get(self.raw(key))

    def g(self, value: float, digits: int | None = None) -> str:
        """A number as the language writes it: no needless zeros, its decimal sign (12,5)."""
        return i18n.decimal_text(f"{value if digits is None else round(value, digits):g}", config.language())

    def full(self, value: float) -> str:
        """``g`` with every digit: a counter that only grows (the wallbox's) is no 1.23457e+06."""
        return i18n.decimal_text(f"{value:.10g}", config.language())

    def temp(self, value: float) -> str:
        return f"{self.g(self.units.t(value), 1)} {self.units.temp_unit}"

    def speed(self, value: float) -> str:
        return f"{self.g(round(self.units.d(value)))} {self.units.speed_unit}"

    def dist(self, value: float) -> str:
        return self.units.dist_str(value)

    def pressure(self, value: float) -> str:
        return self.g(self.units.p(value), 1)


def _classic(s: _Sheet) -> None:
    """What the widget shows without a choice. A row that only says something is wrong exists only then (``_parts`` has the good state)."""
    t, num, flag = s.t, s.num, s.flag
    if (v := s.speed_now()) is not None and v > 0:
        s.add("speed", "speed_kmh", t("cd.speed"), s.speed(v))
    for key, ident, label in (
        ("outside_temp_c", "outside", "cd.outside"),
        ("coolant_temp_c", "coolant", "cd.coolant"),
        ("oil_temp_c", "oil_temp", "cd.oil"),
    ):
        if (v := num(key)) is not None:
            s.add(ident, key, t(label), s.temp(v))
    if (v := num("consumption")) is not None:
        unit = s.units.consumption_unit(s.base)
        s.add("consumption", "consumption_l_100km", t("cd.consumption"), f"{s.g(s.units.c(v, s.base), 1)} {unit}")
    if (v := num("consumption_kwh")) is not None:  # the electric part of a car with two energies: its own figure, next to the fuel's
        unit = s.units.consumption_unit("kWh")
        s.add("consumption_kwh", "consumption_kwh_100km", t("cd.consumption_electric"), f"{s.g(s.units.c(v, 'kWh'), 1)} {unit}")
    cabin, target, climate = num("cabin_temp_c"), num("target_temp_c"), flag("climate_on")
    if cabin is not None or climate is not None:
        text = s.temp(cabin) if cabin is not None else ""
        if climate:
            text = (text + " · " if text else "") + t("cd.climate_on") + (f" → {s.temp(target)}" if target is not None else "")
        s.add("cabin", "cabin_temp_c", t("cd.cabin"), text or t("cd.climate_off"))
    if (v := num("battery_12v_v")) is not None:
        s.add("battery12", "battery_12v_v", t("cd.battery12"), f"{s.g(v)} V")
    if (v := num("battery_12v_pct")) is not None:
        s.add("battery12_pct", "battery_12v_pct", t("cd.battery12_pct"), f"{s.g(v)} %")
    if (v := num("battery_pct")) is not None:
        s.add("battery", "battery_pct", t("cd.battery_hv"), f"{s.g(v)} %")
    _charging(s)
    if tyres := parse_numbers(s.raw("tyre_pressure_bar")):
        values = " · ".join(s.pressure(tyres[w]) for w in _WHEELS if w in tyres)
        s.add("tyres", "tyre_pressure_bar", t("cd.tyres"), f"{values} {s.units.press_unit}")
    if lit := [name for name, on in parse_flags(s.raw("lights")).items() if on]:
        s.add("lights", "lights", t("cd.lights"), ", ".join(t("cd.light." + n) if n in LIGHT_NAMES else n for n in lit))
    if flag("parking_brake"):
        s.add("parking_brake", "parking_brake", t("cd.parking_brake"), t("cd.on"))
    if (v := num("speed_limit_kmh")) is not None and v > 0:
        s.add("speed_limit", "speed_limit_kmh", t("cd.speed_limit"), s.speed(v))
    level, reach = num("adblue_level_pct"), num("adblue_range_km")
    if level is not None or reach is not None:
        bits = [f"{s.g(level)} %" if level is not None else "", s.dist(reach) if reach is not None else ""]
        s.add("adblue", "adblue_level_pct", t("cd.adblue"), " · ".join(b for b in bits if b))
    level, warned = num("oil_level_pct"), flag("oil_warning")
    if level is not None or warned:
        bits = [f"{s.g(level)} %" if level is not None else "", t("cd.oil_warning") if warned else ""]
        s.add("oil_level", "oil_level_pct", t("cd.oil_level"), " · ".join(b for b in bits if b))
    for key, ident, label, word in (
        ("brake_pad_warning", "brake", "cd.brake", "cd.brake_warn"),
        ("coolant_low", "coolant_lvl", "cd.coolant_lvl", "cd.low"),
        ("brake_fluid_low", "brake_fluid", "cd.brake_fluid", "cd.low"),
        ("washer_low", "washer", "cd.washer", "cd.washer_low"),
    ):
        if flag(key):
            s.add(ident, key, t(label), t(word))
    if (v := num("additive_level_pct")) is not None:
        s.add("additive", "additive_level_pct", t("cd.additive"), f"{s.g(v)} %")
    for prefix, label in (("service", "cd.service"), ("oil_change", "cd.oil_change")):
        days, km = num(f"{prefix}_due_days"), num(f"{prefix}_due_km")
        bits = []
        if days is not None:
            bits.append(t("cd.in_days", n=int(days)) if days >= 0 else t("cd.overdue_days", n=int(-days)))
        if km is not None:
            bits.append(t("cd.in_km", n=s.dist(km)) if km >= 0 else t("cd.overdue_km", n=s.dist(-km)))
        if bits:
            s.add(prefix, f"{prefix}_due_km", t(label), " · ".join(bits))


def _charging(s: _Sheet) -> None:
    charging, plugged = s.flag("charging"), s.flag("plugged")
    if charging is None and plugged is None:
        return
    power, limit, minutes = s.num("charge_power_kw"), s.num("charge_limit_pct"), s.num("charge_minutes_left")
    if charging:
        text = s.t("cd.charging_on") + (f" · {s.g(power)} kW" if power else "") + (f" · {s.g(minutes)} min" if minutes else "")
    else:
        text = s.t("cd.plugged") if plugged else s.t("cd.charging_off")
    if limit is not None:
        text += f" · {s.t('cd.limit')} {s.g(limit)} %"
    s.add("charging", "charging", s.t("cd.charging"), text)


def _channels(s: _Sheet) -> None:
    """The channels that have no row of their own in the classic set."""
    t = s.t

    def add(name: str, value: str, label: str = "") -> None:
        s.add(name, name, t(label or f"hab.slot.{name}"), value)

    for name, key, write in (
        ("odometer_km", "odometer_km", s.dist),
        ("fuel_level_pct", "fuel_level", lambda v: f"{s.g(v)} %"),
        ("fuel_amount", "fuel_amount", lambda v: f"{s.g(s.units.v(v, s.base), 1)} {s.units.vol_unit(s.base)}"),
        ("range_km", "range_km", s.dist),
        ("electric_range_km", "electric_range_km", s.dist),
        ("heading_deg", "heading_deg", lambda v: f"{s.g(v)}°"),
        ("charge_session_kwh", "charge_session_kwh", lambda v: f"{s.g(v)} kWh"),
        ("charge_session_minutes", "charge_session_minutes", lambda v: f"{s.g(v)} min"),
        ("charge_voltage_v", "charge_voltage_v", lambda v: f"{s.g(v)} V"),
        ("charge_current_a", "charge_current_a", lambda v: f"{s.g(v)} A"),
        ("charge_phases", "charge_phases", s.g),
        ("charge_current_limit_a", "charge_current_limit_a", lambda v: f"{s.g(v)} A"),
        ("charge_total_kwh", "charge_total_kwh", lambda v: f"{s.full(v)} kWh"),
        ("charge_temp_c", "charge_temp_c", s.temp),
        ("dpf_soot_g", "dpf_soot_g", lambda v: f"{s.g(v, 1)} g"),
        ("dpf_regen_km_since", "dpf_regen_km_since", s.dist),
        ("dpf_regen_h_since", "dpf_regen_h_since", lambda v: f"{s.g(v, 1)} h"),
        ("dpf_regen_aborted", "dpf_regen_aborted", s.g),
        ("oil_ash_g", "oil_ash_g", lambda v: f"{s.g(v, 1)} g"),
        ("dpf_soot_warn_g", "dpf_soot_warn_g", lambda v: f"{s.g(v, 1)} g"),
        ("dpf_soot_max_g", "dpf_soot_max_g", lambda v: f"{s.g(v, 1)} g"),
        ("oil_ash_max_g", "oil_ash_max_g", lambda v: f"{s.g(v, 1)} g"),
        ("gearbox_oil_temp_c", "gearbox_oil_temp_c", s.temp),
        ("clutch_temp_c", "clutch_temp_c", s.temp),
        ("gear", "gear", lambda v: "R" if v < 0 else "N" if v == 0 else s.g(v)),
        ("engine_rpm", "engine_rpm", lambda v: f"{s.g(round(v))} {t('cd.rpm')}"),
        ("boost_bar", "boost_bar", lambda v: f"{s.g(s.units.p(v), 2)} {s.units.press_unit}"),
        ("rail_pressure_bar", "rail_pressure_bar", lambda v: f"{s.g(round(s.units.p(v)))} {s.units.press_unit}"),
        ("air_mass_g_s", "air_mass_g_s", lambda v: f"{s.g(v, 1)} g/s"),
        ("exhaust_temp_c", "exhaust_temp_c", s.temp),
        ("nox_ppm", "nox_ppm", lambda v: f"{s.g(round(v))} ppm"),
        ("dpf_temp_before_c", "dpf_temp_before_c", s.temp),
        ("dpf_temp_after_c", "dpf_temp_after_c", s.temp),
        ("dpf_pressure_hpa", "dpf_pressure_hpa", lambda v: f"{s.g(v, 1)} hPa"),
        ("dpf_regen_l_since", "dpf_regen_l_since", lambda v: f"{s.g(s.units.v(v), 1)} {s.units.vol_unit()}"),
    ):
        if (number := s.num(key)) is not None:
            add(name, write(number))
    for name in ("vin", "charge_mode", "charge_fault", "place", "street", "driver"):
        if s.raw(name):
            add(name, s.raw(name))
    if s.raw("charge_state"):
        add("charge_state", t("wb.st." + s.raw("charge_state")))
    if (on := ignition(s.live)) is not None:
        add("ignition", t("cd.on" if on else "cd.off"), "cd.ignition")
    if (locked := lock(s.live)) is not None:
        add("locked", t("sec.locked" if locked else "sec.unlocked"), "cd.lock")
    if alarm := alarm_state(s.live):
        add("alarm_state", t("sec.alarm_" + alarm))
    known = closures(s.live) or {"doors": {}, "windows": {}}
    for group in ("doors", "windows"):
        if known[group]:
            opened = [closure_label(group, n, t) for n, is_open in known[group].items() if is_open]
            add(group, ", ".join(opened) if opened else t("cd.closed"))
    if warnings(s.live):
        add("warnings", str(len(warnings(s.live))))


def _parts(s: _Sheet) -> None:
    """Every value on its own. A row here may have the id of a classic row that only exists while something is wrong: a tick stays when all is well."""
    from .addons import channel_label  # (late: addons imports much of the app)

    t = s.t

    def add(ident: str, channel: str, value: str, label: str = "") -> None:
        s.add(ident, channel, label or channel_label(channel, t), value)

    for key, ident, label in (("speed_kmh", "speed", "cd.speed"), ("speed_limit_kmh", "speed_limit", "cd.speed_limit")):
        if (v := s.speed_now() if key == "speed_kmh" else s.num(key)) is not None:
            add(ident, key, s.speed(v), t(label))
    for key, ident, label, yes, no in (
        ("parking_brake", "parking_brake", "cd.parking_brake", "cd.on", "cd.off"),
        ("washer_low", "washer", "cd.washer", "cd.washer_low", "cd.ok"),
        ("brake_pad_warning", "brake", "cd.brake", "cd.brake_warn", "cd.ok"),
        ("coolant_low", "coolant_lvl", "cd.coolant_lvl", "cd.low", "cd.ok"),
        ("brake_fluid_low", "brake_fluid", "cd.brake_fluid", "cd.low", "cd.ok"),
        ("oil_warning", "oil_warning", "cd.oil_warning", "cd.on", "cd.ok"),
        ("climate_on", "climate_on", "", "cd.on", "cd.off"),
        ("plugged", "plugged", "", "cd.on", "cd.off"),
    ):
        if (state := s.flag(key)) is not None:
            add(ident, key, t(yes if state else no), t(label) if label else "")
    if (v := s.num("target_temp_c")) is not None:
        add("target_temp_c", "target_temp_c", s.temp(v))
    for key, unit in (("charge_power_kw", "kW"), ("charge_limit_pct", "%"), ("charge_minutes_left", "min")):
        if (v := s.num(key)) is not None:
            add(key, key, f"{s.g(v)} {unit}")
    for group, known in (closures(s.live) or {}).items():
        for name, is_open in known.items():
            ident = f"{group}.{name}"
            channel = ident if ident in CHANNEL_ICONS else group  # (a door the car names itself has the icon of the doors)
            s.add(ident, channel, closure_label(group, name, t), t("cd.open" if is_open else "cd.shut"))
    tyres = parse_numbers(s.raw("tyre_pressure_bar"))
    for wheel in _WHEELS:
        if wheel in tyres:
            add(f"tyre_pressure_bar.{wheel}", f"tyre_pressure_bar.{wheel}", f"{s.pressure(tyres[wheel])} {s.units.press_unit}")
    lights = parse_flags(s.raw("lights"))
    for name, on in lights.items():
        ident = f"lights.{name}"
        s.add(
            ident,
            ident if ident in CHANNEL_ICONS else "lights",
            t("cd.light." + name) if name in LIGHT_NAMES else name,
            t("cd.on" if on else "cd.off"),
        )
    if lights and not any(lights.values()):
        add("lights", "lights", t("cd.off"), t("cd.lights"))
    if "warnings" in s.live and not parse_warnings(s.raw("warnings")):
        add("warnings", "warnings", "0")
    if point := coords(s.raw("position")):
        add("position", "position", f"{point[0]:.5f}, {point[1]:.5f}")


# the tile *Engine and gearbox*, the most wanted first: two of the values the car reports show at once, two more from "standard", the rest only "detailed".
# Each with a SHORT label: the tile is narrow on a phone, and it already says that this is about engine and gearbox
POWERTRAIN: dict[str, str] = {
    "gearbox_oil_temp_c": "pt.gearbox_oil",
    "gear": "pt.gear",
    "engine_rpm": "pt.rpm",
    "clutch_temp_c": "pt.clutch",
    "boost_bar": "pt.boost",
    "exhaust_temp_c": "pt.exhaust",
}
_RUNNING_ONLY = ("gear", "engine_rpm", "boost_bar")


def pick(live: Live, t: Translator, names: tuple[str, ...]) -> list[dict]:
    """The rows of the named channels the car reports, in the order asked for, written like in the widget *Car data*."""
    sheet = _Sheet(live, t, "L")
    _channels(sheet)
    got = {row["id"]: row for row in sheet.out}
    return [got[name] for name in names if name in got]


def powertrain(live: Live, t: Translator) -> list[dict]:
    """The rows of the tile *Engine and gearbox*, each with the level of detail from which it shows (1 = always). With the ignition off - or a car silent for
    half an hour - what only holds for a running engine is left out (the last report of a car that was just switched off still says 2000 rpm and a gear)."""
    stopped = ignition(live) is False or connected(live) is False
    names = tuple(n for n in POWERTRAIN if not (stopped and n in _RUNNING_ONLY))
    return [{**row, "label": t(POWERTRAIN[row["id"]]), "level": 1 + i // 2} for i, row in enumerate(pick(live, t, names))]


def rows(
    live: Live, t: Translator, base: str = "L", chosen: str = "", *, odometer: float | None = None, own: list[dict] | None = None
) -> list[dict]:
    """Every row of the widget, each with its group and whether it shows (``on``): without a choice the classic set, else the rows named in ``chosen``
    (comma separated), or all of them (``all``, also what arrives later); never more than ``MAX_ROWS``.
    ``odometer``: the mileage as the rest of the app shows it (it is not a live value). ``own``: the plugins' own channels."""
    if odometer is not None:
        live = {**live, "odometer_km": (str(odometer), None)}
    sheet = _Sheet(live, t, base)
    _classic(sheet)
    classic = set(sheet.taken)
    _channels(sheet)
    _parts(sheet)
    out = sheet.out + (own or [])
    wanted = set(chosen.split(",")) if chosen else classic
    free = MAX_ROWS
    for row in out:
        row.setdefault("group", group_of(row["id"]))
        row["on"] = (chosen == "all" or row["id"] in wanted) and free > 0
        free -= row["on"]
    return out
