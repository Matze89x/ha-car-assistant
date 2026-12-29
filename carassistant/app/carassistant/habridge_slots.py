"""The interfaces of the Plugin API as slots for entities of Home Assistant - what the Home Assistant plugin (docs/home-assistant.md) offers to bind.

A slot is one interface of a car: a number (with the unit it is stored in), a yes / no, a text, the position, the pressure of a tyre, the state of a door or
window, a warning. For each the catalogue knows which kinds of Home Assistant entities fit (``domains``), which device classes and units point to it (``classes``,
used to suggest entities first) and what a "yes" means (``truth``: for a lock "locked", for a door "open", for the cable "plugged in"). The page of the plugin is
drawn from this list and the reading of the entities is done by it (habridge.py)."""

from __future__ import annotations

from dataclasses import dataclass

from . import connectors


@dataclass(frozen=True)
class Slot:
    key: str  # what the form and the bindings call it: the field of the Plugin API, or "tyre_fl", "position", ...
    field: str  # the field of the Plugin API it fills
    group: str
    kind: str  # number | bool | text | position | coord | tyre | closure | warning | state | label | fault | alarm | command
    unit: str = ""  # the unit a number is stored in (km, %, kW, bar, °C, ...)
    domains: tuple[str, ...] = ()  # the kinds of entities of Home Assistant that fit
    classes: tuple[str, ...] = ()  # device classes (and units) that point to this slot: those entities are suggested first
    truth: str = (
        ""  # bool / closure / warning: what "yes" means: on, locked, open, plugged, charging, climate (any: every kind of entity fits)
    )


GROUPS = (
    ("vehicle", "car-side"),
    ("fuel", "gas-station"),
    ("battery", "battery"),
    ("wallbox", "plug"),
    ("access", "lock"),
    ("position", "map-marker-radius"),
    ("tyres", "car-tire-alert"),
    ("climate", "snowflake"),
    ("service", "wrench"),
    ("diag", "car-wrench"),
)

NUM = ("sensor", "number", "input_number")
FLAG = ("binary_sensor", "switch", "input_boolean", "sensor")
CHOICE = ("select", "input_select")  # a helper that holds one of several words (a wallbox keeps its mode and its limit in one)
WORD = ("sensor", *CHOICE, "text", "input_text")  # an entity that says a word: a status, a mode

SLOTS: tuple[Slot, ...] = (
    # --- the car itself
    Slot("odometer_km", "odometer_km", "vehicle", "number", "km", NUM, ("distance", "odometer", "mileage")),
    Slot("speed_kmh", "speed_kmh", "vehicle", "number", "km/h", NUM, ("speed",)),
    Slot("heading_deg", "heading_deg", "vehicle", "number", "°", NUM, ("heading", "bearing")),
    Slot("speed_limit_kmh", "speed_limit_kmh", "vehicle", "number", "km/h", NUM, ("speed_limit",)),
    Slot("gear", "gear", "vehicle", "number", "", NUM, ("gear",)),
    Slot("engine_rpm", "engine_rpm", "vehicle", "number", "rpm", NUM, ("rpm", "engine_speed")),
    Slot("boost_bar", "boost_bar", "vehicle", "number", "bar", NUM, ("pressure", "boost")),
    Slot("rail_pressure_bar", "rail_pressure_bar", "vehicle", "number", "bar", NUM, ("pressure", "rail")),
    Slot("air_mass_g_s", "air_mass_g_s", "vehicle", "number", "g/s", NUM, ("air_mass", "maf")),
    Slot("ignition", "ignition", "vehicle", "bool", "", FLAG, ("running", "power", "ignition"), "on"),
    Slot("vin", "vin", "vehicle", "text", "", ("sensor", "input_text", "text"), ("vin",)),
    Slot("driver", "driver", "vehicle", "label", "", WORD, ()),  # who is driving (a helper or a sensor): kept on the drives of the log book
    # --- fuel and range
    Slot("fuel_level_pct", "fuel_level_pct", "fuel", "number", "%", NUM, ("fuel", "tank")),
    Slot("fuel_amount", "fuel_amount", "fuel", "number", "l", NUM, ("volume", "volume_storage", "fuel")),
    Slot("range_km", "range_km", "fuel", "number", "km", NUM, ("distance", "range")),
    Slot("consumption_l_100km", "consumption_l_100km", "fuel", "number", "l/100km", NUM, ("consumption",)),
    Slot("consumption_kwh_100km", "consumption_kwh_100km", "battery", "number", "kWh/100km", NUM, ("consumption", "energy")),
    Slot("electric_range_km", "electric_range_km", "battery", "number", "km", NUM, ("distance", "range")),
    Slot("adblue_level_pct", "adblue_level_pct", "fuel", "number", "%", NUM, ("adblue",)),
    Slot("adblue_range_km", "adblue_range_km", "fuel", "number", "km", NUM, ("adblue",)),
    Slot("dpf_soot_g", "dpf_soot_g", "fuel", "number", "g", NUM, ("soot", "dpf")),
    Slot("dpf_regen_km_since", "dpf_regen_km_since", "fuel", "number", "km", NUM, ("distance", "dpf")),
    Slot("dpf_regen_h_since", "dpf_regen_h_since", "fuel", "number", "h", NUM, ("duration", "dpf")),
    Slot("dpf_regen_aborted", "dpf_regen_aborted", "fuel", "number", "", NUM, ("dpf",)),
    Slot("oil_ash_g", "oil_ash_g", "fuel", "number", "g", NUM, ("ash", "dpf")),
    Slot("dpf_soot_warn_g", "dpf_soot_warn_g", "fuel", "number", "g", NUM, ("soot", "dpf")),
    Slot("dpf_soot_max_g", "dpf_soot_max_g", "fuel", "number", "g", NUM, ("soot", "dpf")),
    Slot("oil_ash_max_g", "oil_ash_max_g", "fuel", "number", "g", NUM, ("ash", "dpf")),
    Slot("nox_ppm", "nox_ppm", "fuel", "number", "ppm", NUM, ("nox",)),
    Slot("dpf_temp_before_c", "dpf_temp_before_c", "fuel", "number", "°C", NUM, ("temperature", "dpf")),
    Slot("dpf_temp_after_c", "dpf_temp_after_c", "fuel", "number", "°C", NUM, ("temperature", "dpf")),
    Slot("dpf_pressure_hpa", "dpf_pressure_hpa", "fuel", "number", "hPa", NUM, ("pressure", "dpf")),
    Slot("dpf_regen_l_since", "dpf_regen_l_since", "fuel", "number", "l", NUM, ("volume", "dpf")),
    # --- battery and charging (an electric car, a hybrid, a wallbox)
    Slot("battery_pct", "battery_pct", "battery", "number", "%", NUM, ("battery", "state_of_charge", "soc")),
    Slot("charge_power_kw", "charge_power_kw", "battery", "number", "kW", NUM, ("power", "charging_power")),
    Slot("charge_limit_pct", "charge_limit_pct", "battery", "number", "%", NUM, ("charge_limit", "target")),
    Slot("charge_minutes_left", "charge_minutes_left", "battery", "number", "min", NUM, ("duration", "time_remaining")),
    Slot("charging", "charging", "battery", "bool", "", FLAG, ("battery_charging", "charging"), "charging"),
    Slot("plugged", "plugged", "battery", "bool", "", FLAG, ("plug", "connectivity", "cable"), "plugged"),
    Slot("battery_12v_v", "battery_12v_v", "battery", "number", "V", NUM, ("voltage",)),
    Slot("battery_12v_pct", "battery_12v_pct", "battery", "number", "%", NUM, ("battery",)),
    # --- the wallbox: what it knows beyond the power (a state word, the energy of the session, volts, amperes, its own counter)
    Slot("charge_state", "charge_state", "wallbox", "state", "", WORD, ("enum",)),
    Slot("charge_session_kwh", "charge_session_kwh", "wallbox", "number", "kWh", NUM, ("energy",)),
    Slot("charge_session_minutes", "charge_session_minutes", "wallbox", "number", "min", NUM, ("duration",)),
    Slot("charge_voltage_v", "charge_voltage_v", "wallbox", "number", "V", NUM, ("voltage",)),
    Slot("charge_current_a", "charge_current_a", "wallbox", "number", "A", NUM, ("current",)),
    Slot("charge_phases", "charge_phases", "wallbox", "number", "", (*NUM, *CHOICE), ()),
    Slot("charge_current_limit_a", "charge_current_limit_a", "wallbox", "number", "A", (*NUM, *CHOICE), ("current",)),
    Slot("charge_total_kwh", "charge_total_kwh", "wallbox", "number", "kWh", NUM, ("energy",)),
    Slot("charge_temp_c", "charge_temp_c", "wallbox", "number", "°C", NUM, ("temperature",)),
    Slot("charge_mode", "charge_mode", "wallbox", "label", "", WORD, ()),
    Slot("charge_fault", "charge_fault", "wallbox", "fault", "", (*WORD, "binary_sensor", "switch", "input_boolean"), ("problem",)),
    # --- what the wallbox card may do: nothing is read from these, a person presses a button (docs/home-assistant.md, "Controlling the wallbox")
    Slot("wb_allow", "", "wallbox", "command", "", ("switch", "input_boolean"), ()),
    Slot("wb_start", "", "wallbox", "command", "", ("button", "input_button", "script", "switch", "input_boolean"), ()),
    Slot("wb_stop", "", "wallbox", "command", "", ("button", "input_button", "script", "switch", "input_boolean"), ()),
    Slot("wb_ack", "", "wallbox", "command", "", ("button", "input_button", "script"), ()),
    # --- doors, windows, lock
    Slot("locked", "locked", "access", "bool", "", ("lock", *FLAG), ("lock",), "locked"),
    Slot("parking_brake", "parking_brake", "access", "bool", "", FLAG, ("parking_brake",), "on"),
    Slot("alarm_state", "alarm_state", "access", "alarm", "", ("alarm_control_panel", *WORD), ()),
    Slot("doors", "doors", "access", "closure", "", ("binary_sensor", "cover", "sensor"), ("door", "opening", "garage_door"), "open"),
    Slot("windows", "windows", "access", "closure", "", ("binary_sensor", "cover", "sensor"), ("window", "opening"), "open"),
    Slot("lights", "lights", "access", "closure", "", ("binary_sensor", "light", "switch"), ("light",), "on"),
    # --- position
    Slot("position", "position", "position", "position", "", ("device_tracker", "person", "geo_location", "sensor"), ("location", "gps")),
    Slot("diag_state", "car.diag.state", "diag", "label", "", WORD, ()),
    Slot("diag_adapter", "car.diag.adapter", "diag", "label", "", WORD, ()),
    Slot("diag_address", "car.diag.address", "diag", "label", "", WORD, ()),
    Slot("diag_firmware", "car.diag.firmware", "diag", "label", "", WORD, ()),
    Slot("diag_protocol", "car.diag.protocol", "diag", "label", "", WORD, ()),
    Slot("diag_error", "car.diag.error", "diag", "label", "", WORD, ()),
    Slot("place", "place", "position", "label", "", WORD, ()),  # the town as a sensor of its own
    Slot("street", "street", "position", "label", "", WORD, ()),
    # ... or the two halves of it as sensors of their own (used only while no tracker is chosen)
    Slot("position_lat", "position", "position", "coord", "°", NUM, ("latitude",)),
    Slot("position_lon", "position", "position", "coord", "°", NUM, ("longitude",)),
    # --- tyres (pressure in bar)
    Slot("tyre_fl", "tyre_pressure_bar", "tyres", "tyre", "bar", NUM, ("pressure", "tire", "tyre")),
    Slot("tyre_fr", "tyre_pressure_bar", "tyres", "tyre", "bar", NUM, ("pressure", "tire", "tyre")),
    Slot("tyre_rl", "tyre_pressure_bar", "tyres", "tyre", "bar", NUM, ("pressure", "tire", "tyre")),
    Slot("tyre_rr", "tyre_pressure_bar", "tyres", "tyre", "bar", NUM, ("pressure", "tire", "tyre")),
    # --- temperatures and climate
    Slot("outside_temp_c", "outside_temp_c", "climate", "number", "°C", (*NUM, "climate", "weather"), ("temperature",)),
    Slot("cabin_temp_c", "cabin_temp_c", "climate", "number", "°C", (*NUM, "climate"), ("temperature",)),
    Slot("target_temp_c", "target_temp_c", "climate", "number", "°C", (*NUM, "climate"), ("temperature",)),
    Slot("coolant_temp_c", "coolant_temp_c", "climate", "number", "°C", NUM, ("temperature",)),
    Slot("oil_temp_c", "oil_temp_c", "climate", "number", "°C", NUM, ("temperature",)),
    Slot("gearbox_oil_temp_c", "gearbox_oil_temp_c", "climate", "number", "°C", NUM, ("temperature", "gearbox")),
    Slot("clutch_temp_c", "clutch_temp_c", "climate", "number", "°C", NUM, ("temperature", "clutch")),
    Slot("exhaust_temp_c", "exhaust_temp_c", "climate", "number", "°C", NUM, ("temperature", "exhaust")),
    Slot("climate_on", "climate_on", "climate", "bool", "", ("climate", *FLAG), ("climate",), "climate"),
    # --- service and warnings
    Slot("service_due_days", "service_due_days", "service", "number", "d", NUM, ("duration", "service")),
    Slot("service_due_km", "service_due_km", "service", "number", "km", NUM, ("distance", "service")),
    Slot("oil_change_due_days", "oil_change_due_days", "service", "number", "d", NUM, ("duration", "oil")),
    Slot("oil_change_due_km", "oil_change_due_km", "service", "number", "km", NUM, ("distance", "oil")),
    Slot("oil_level_pct", "oil_level_pct", "service", "number", "%", NUM, ("oil",)),
    Slot("oil_warning", "oil_warning", "service", "bool", "", FLAG, ("problem", "oil"), "on"),
    Slot("washer_low", "washer_low", "service", "bool", "", FLAG, ("problem", "washer"), "on"),
    Slot("brake_pad_warning", "brake_pad_warning", "service", "bool", "", FLAG, ("problem", "brake"), "on"),
    Slot("coolant_low", "coolant_low", "service", "bool", "", FLAG, ("problem", "coolant"), "on"),
    Slot("brake_fluid_low", "brake_fluid_low", "service", "bool", "", FLAG, ("problem", "brake"), "on"),
    Slot("additive_level_pct", "additive_level_pct", "service", "number", "%", NUM, ("additive",)),
    Slot("warnings", "warnings", "service", "warning", "", ("binary_sensor",), ("problem", "safety", "tamper"), "any"),
)

BY_KEY = {s.key: s for s in SLOTS}
TYRE_WHEEL = {"tyre_fl": "fl", "tyre_fr": "fr", "tyre_rl": "rl", "tyre_rr": "rr"}
LIST_KINDS = (
    "closure",
    "warning",
)  # a slot of these kinds is a list of named rows (front_left, trunk, tyre_pressure ...), each bound to an entity
MAX_ROWS = connectors.MAX_CLOSURES  # rows of one door / window / light / warning list
# names offered for the rows of a list (the person may type others: lower-case letters, digits and _)
CLOSURE_NAMES = {
    "doors": ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood"),
    "windows": ("front_left", "front_right", "rear_left", "rear_right", "sunroof"),
    "lights": connectors.CLOSURE_PARTS["lights"],
}


# What the energy of a car has to offer for a slot to make sense (energy.has): ``tank`` (fuel or gas in a tank), ``electric`` (a battery that is charged), ``diesel`` (AdBlue).
# A slot that is not named here is for every car - the odometer, the range, the 12 V battery, the doors, the tyres, the position ...
NEEDS: dict[str, str] = {
    "fuel_level_pct": "tank",
    "fuel_amount": "tank",
    "consumption_l_100km": "tank",
    "adblue_level_pct": "diesel",
    "additive_level_pct": "diesel",
    "adblue_range_km": "diesel",
    "dpf_soot_g": "diesel",
    "dpf_regen_km_since": "diesel",
    "dpf_regen_h_since": "diesel",
    "dpf_regen_aborted": "diesel",
    "oil_ash_g": "diesel",
    "dpf_soot_warn_g": "diesel",
    "dpf_soot_max_g": "diesel",
    "oil_ash_max_g": "diesel",
    "engine_rpm": "tank",
    "boost_bar": "tank",
    "rail_pressure_bar": "tank",
    "air_mass_g_s": "tank",
    "exhaust_temp_c": "tank",
    "nox_ppm": "diesel",
    "dpf_temp_before_c": "diesel",
    "dpf_temp_after_c": "diesel",
    "dpf_pressure_hpa": "diesel",
    "dpf_regen_l_since": "diesel",
    "consumption_kwh_100km": "electric",
    "electric_range_km": "electric",
    "battery_pct": "electric",
    "charge_power_kw": "electric",
    "charge_limit_pct": "electric",
    "charge_minutes_left": "electric",
    "charging": "electric",
    "plugged": "electric",
    "oil_change_due_days": "tank",
    "oil_change_due_km": "tank",
    "oil_level_pct": "tank",
    "oil_warning": "tank",
}


def needs(slot: Slot) -> str | None:
    """What a car must have for this slot to make sense - see ``NEEDS``; everything about the wallbox needs a car that is charged. None: every car."""
    return "electric" if slot.group == "wallbox" else NEEDS.get(slot.key)


def groups(keys=None) -> list[dict]:
    """The groups in order, each with its slots - only the groups named in ``keys`` when given (a package may offer a part of the catalogue)."""
    out = []
    for group_id, icon in GROUPS:
        if keys is not None and group_id not in keys:
            continue
        out.append({"id": group_id, "icon": icon, "slots": [s for s in SLOTS if s.group == group_id]})
    return [g for g in out if g["slots"]]
