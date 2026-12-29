"""Publish one Home Assistant device per vehicle through MQTT discovery."""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import re
import secrets
import socket
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import paho.mqtt.client as mqtt

from . import aliases, config, connectors, db, events, fuelstats, modules, mqtt_names, places, status, summary, units

log = logging.getLogger(__name__)

DISCOVERY_PREFIX = "homeassistant"


def instance() -> str:
    """Which app this is on the broker: empty for the released app, ``dev`` for the Developer add-on (its Dockerfile sets ``CARASSISTANT_INSTANCE``)."""
    return re.sub(r"[^a-z0-9]+", "", os.environ.get("CARASSISTANT_INSTANCE", "").lower())


def namespace() -> str:
    """What every topic, every ID and the availability topic start with: ``carassistant`` for the released app (exactly the names it always had),
    ``carassistant_dev`` for the Developer add-on. Two apps on ONE broker - the released one and the Developer add-on next to it, each with its OWN cars
    numbered 1, 2, ... - must not share a single one of them: they used to take each other's entities out of Home Assistant whenever one of them held a
    sensor for stale, a car for archived or its sensors for switched off (a retained empty message on the other's topic), and the availability topic
    of one told Home Assistant the other was offline."""
    return f"carassistant_{instance()}" if instance() else "carassistant"


def state_prefix() -> str:
    return namespace()


def availability_topic() -> str:
    return f"{namespace()}/status"


def device_suffix() -> str:
    """Behind the name of a car in Home Assistant, so the two devices of one car (released app, Developer add-on) can be told apart."""
    label = {"dev": "Developer"}.get(instance(), instance().capitalize())
    return f" ({label})" if label else ""


@dataclass(frozen=True)
class SensorDef:
    key: str
    name: str
    component: str = "sensor"
    unit: str | None = None
    device_class: str | None = None
    state_class: str | None = None
    icon: str | None = None
    category: str | None = None  # "diagnostic": listed under Diagnostics in Home Assistant
    enabled: bool = True  # False: the entity exists but is switched off in Home Assistant until the owner enables it
    precision: int | None = None
    live: bool = False  # only created once the car (a plugin) has delivered a value; never an empty "unknown" entity
    attributes: bool = False  # the sensor also publishes a JSON object of attributes (``json_attributes_topic``)


def _s(key, name, **kw) -> SensorDef:
    return SensorDef(key, name, **kw)


def _b(key, name, device_class=None, **kw) -> SensorDef:
    return SensorDef(key, name, component="binary_sensor", device_class=device_class, **kw)


_PRIVATE = re.compile(r"(^|[._-])(vin|lat|lon|lng|latitude|longitude|position|gps|address|token|password|pin)($|[._-])", re.I)
_VIN = re.compile(r"\b(?=[A-HJ-NPR-Z0-9]*[A-HJ-NPR-Z])(?=[A-HJ-NPR-Z0-9]*[0-9])[A-HJ-NPR-Z0-9]{17}\b")
_SPOT = re.compile(r"-?\d{1,3}\.\d{4,}\s*[,;]\s*-?\d{1,3}\.\d{4,}")
# what says WHERE the car is, besides the tracker: withheld while the group "position" is off (official sensors, and own channels named like a place)
WHERE_SENSORS = ("place", "street")
# Values that come and go with the position: the name of the spot is dropped as soon as the car moves on, an old speed is dropped too. While the car has a
# position their entities STAY - taking one away and back shows as "unknown" in Home Assistant's history and empties dashboard cards for that moment.
COME_AND_GO = (*WHERE_SENSORS, "speed_kmh")
NAME_GRACE_SECONDS = 600  # that long the last name stays while none came for the new spot; then the entity says "unknown"
_WHERE = re.compile(r"(^|[._-])(place|street|city|town|village|location|country|destination|postcode|zip)($|[._-])", re.I)
TYRES = (("fl", "front left"), ("fr", "front right"), ("rl", "rear left"), ("rr", "rear right"))

# One curated list. The first block exists for every car; the rest ("live") appears by itself as soon as a plugin or a bound
# Home Assistant entity delivers that value. Less useful values are created switched off (enabled=False) or as diagnostics.
SENSORS: tuple[SensorDef, ...] = (
    _s("odometer", "Odometer", unit="km", device_class="distance", state_class="total_increasing", icon="mdi:counter", precision=0, live=True),
    _s("inspection_days", "Days until inspection", unit="d", state_class="measurement", icon="mdi:calendar-clock", live=True),
    _s("inspection_date", "Next inspection", device_class="date", icon="mdi:calendar-check", live=True),
    _s("attention_count", "Items needing attention", state_class="measurement", icon="mdi:alert-circle-outline"),
    _b("attention", "Attention", "problem"),
    _s("avg_consumption", "Average consumption", state_class="measurement", icon="mdi:gas-station", precision=1, live=True),
    _s("fuel_spent_month", "Fuel cost this month", state_class="measurement", icon="mdi:cash", precision=2, live=True),
    _s("fuel_level", "Fuel level", unit="%", state_class="measurement", icon="mdi:gauge", precision=0),
    _s("range_km", "Range", unit="km", device_class="distance", state_class="measurement", icon="mdi:map-marker-distance", precision=0),
    _s("battery_pct", "Battery", unit="%", device_class="battery", state_class="measurement", live=True),
    _b("charging", "Charging", "battery_charging", live=True),
    _b("plugged", "Plugged in", "plug", live=True),
    _s("charge_power_kw", "Charging power", unit="kW", device_class="power", state_class="measurement", live=True, precision=1),
    _s("charge_limit_pct", "Charge limit", unit="%", state_class="measurement", icon="mdi:battery-charging-80", live=True, category="diagnostic"),
    _s("charge_minutes_left", "Charging time left", unit="min", device_class="duration", state_class="measurement", live=True),
    _s("electric_range_km", "Electric range", unit="km", device_class="distance", state_class="measurement", icon="mdi:map-marker-distance", live=True, precision=0),
    _s("consumption_kwh", "Electric consumption", unit="kWh/100km", state_class="measurement", icon="mdi:lightning-bolt", live=True, precision=1),
    _b("ignition", "Ignition", "power", live=True),
    _b("locked", "Unlocked", "lock", live=True),
    _b("doors", "Doors", "door", live=True),
    _b("windows", "Windows", "window", live=True),
    _b("lights", "Lights", "light", live=True),
    _b("parking_brake", "Parking brake", icon="mdi:car-brake-parking", live=True),
    _s("alarm_state", "Alarm system", icon="mdi:shield-car", live=True),
    _b("climate_on", "Climate", "running", icon="mdi:air-conditioner", live=True),
    _s("speed_kmh", "Speed", unit="km/h", device_class="speed", state_class="measurement", live=True, enabled=False, precision=0),
    _s("outside_temp_c", "Outside temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, precision=1),
    _s("cabin_temp_c", "Cabin temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, precision=1),
    _s("battery_12v_v", "12 V battery", unit="V", device_class="voltage", state_class="measurement", live=True, category="diagnostic", precision=1),
    _s("battery_12v_pct", "12 V battery charge level", unit="%", state_class="measurement", icon="mdi:car-battery", live=True, category="diagnostic", precision=0),
    _s("coolant_temp_c", "Coolant temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("oil_temp_c", "Oil temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("gearbox_oil_temp_c", "Gearbox oil temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("clutch_temp_c", "Clutch temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("gear", "Gear", icon="mdi:car-shift-pattern", live=True, category="diagnostic", enabled=False),
    _s("engine_rpm", "Engine speed", unit="rpm", state_class="measurement", icon="mdi:engine", live=True, precision=0, category="diagnostic", enabled=False),
    _s("boost_bar", "Boost pressure", unit="bar", device_class="pressure", state_class="measurement", live=True, precision=2, category="diagnostic", enabled=False),
    _s("rail_pressure_bar", "Fuel rail pressure", unit="bar", device_class="pressure", state_class="measurement", live=True, precision=0, category="diagnostic", enabled=False),
    _s("air_mass_g_s", "Air mass flow", unit="g/s", state_class="measurement", icon="mdi:fan", live=True, precision=1, category="diagnostic", enabled=False),
    _s("exhaust_temp_c", "Exhaust gas temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("nox_ppm", "Nitrogen oxides (NOx)", unit="ppm", state_class="measurement", icon="mdi:molecule", live=True, precision=0, category="diagnostic", enabled=False),
    _s("oil_level_pct", "Oil level", unit="%", state_class="measurement", icon="mdi:oil-level", live=True, category="diagnostic"),
    _b("washer_low", "Washer fluid low", "problem", live=True),
    _b("brake_pad_warning", "Brake pads worn", "problem", live=True),
    _b("coolant_low", "Coolant low", "problem", live=True),
    _b("brake_fluid_low", "Brake fluid low", "problem", live=True),
    _s("additive_level_pct", "Additive level", unit="%", state_class="measurement", icon="mdi:water", live=True, category="diagnostic"),
    _b("oil_warning", "Oil warning", "problem", live=True),
    _s("adblue_level_pct", "AdBlue level", unit="%", state_class="measurement", icon="mdi:water-percent", live=True),
    _s("dpf_soot_g", "Soot filter: soot", unit="g", state_class="measurement", icon="mdi:smoke", live=True, precision=1),
    _s("dpf_regen_km_since", "Soot filter: km since regeneration", unit="km", device_class="distance", state_class="measurement", icon="mdi:distance", live=True, precision=0),
    _s("dpf_regen_h_since", "Soot filter: hours since regeneration", unit="h", state_class="measurement", icon="mdi:clock-outline", live=True, precision=1),
    _s("dpf_regen_aborted", "Soot filter: interrupted regenerations", state_class="total_increasing", icon="mdi:counter", live=True, precision=0),
    _s("oil_ash_g", "Soot filter: oil ash", unit="g", state_class="measurement", icon="mdi:grain", live=True, precision=1),
    _s("dpf_temp_before_c", "Soot filter: temperature before", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("dpf_temp_after_c", "Soot filter: temperature after", unit="°C", device_class="temperature", state_class="measurement", live=True, category="diagnostic", enabled=False),
    _s("dpf_pressure_hpa", "Soot filter: pressure difference", unit="hPa", device_class="pressure", state_class="measurement", live=True, precision=1, category="diagnostic", enabled=False),
    _s("dpf_regen_l_since", "Soot filter: fuel since regeneration", unit="L", state_class="measurement", icon="mdi:gas-station", live=True, precision=1, category="diagnostic", enabled=False),
    _s("target_temp_c", "Target temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, precision=1, category="diagnostic"),
    _s("heading_deg", "Heading", unit="°", state_class="measurement", icon="mdi:compass-outline", live=True, precision=0, enabled=False, category="diagnostic"),
    _s("consumption", "Consumption (car)", state_class="measurement", icon="mdi:gauge", live=True, precision=1),
    _s("fuel_amount", "Fuel amount", state_class="measurement", icon="mdi:gas-station", live=True, precision=1),
    _s("dpf_soot_warn_g", "Soot filter: warning limit", unit="g", state_class="measurement", icon="mdi:smoke", live=True, precision=1, category="diagnostic", enabled=False),
    _s("dpf_soot_max_g", "Soot filter: maximum", unit="g", state_class="measurement", icon="mdi:smoke", live=True, precision=1, category="diagnostic", enabled=False),
    _s("oil_ash_max_g", "Soot filter: oil ash maximum", unit="g", state_class="measurement", icon="mdi:grain", live=True, precision=1, category="diagnostic", enabled=False),
    _s("speed_limit_kmh", "Speed limit", unit="km/h", device_class="speed", state_class="measurement", icon="mdi:speedometer", live=True, precision=0, enabled=False),
    _s("charge_session_kwh", "Charge session energy", unit="kWh", device_class="energy", state_class="total", live=True, precision=2),
    _s("charge_session_minutes", "Charge session duration", unit="min", device_class="duration", state_class="measurement", live=True, precision=0),
    _s("charge_voltage_v", "Charging voltage", unit="V", device_class="voltage", state_class="measurement", live=True, precision=0, category="diagnostic"),
    _s("charge_current_a", "Charging current", unit="A", device_class="current", state_class="measurement", live=True, precision=1, category="diagnostic"),
    _s("charge_phases", "Charging phases", state_class="measurement", icon="mdi:sine-wave", live=True, precision=0, category="diagnostic"),
    _s("charge_current_limit_a", "Charging current limit", unit="A", device_class="current", state_class="measurement", live=True, precision=0, category="diagnostic"),
    _s("charge_total_kwh", "Wallbox energy total", unit="kWh", device_class="energy", state_class="total_increasing", live=True, precision=1, category="diagnostic"),
    _s("charge_temp_c", "Wallbox temperature", unit="°C", device_class="temperature", state_class="measurement", live=True, precision=1, category="diagnostic"),
    _s("charge_state", "Charging state", icon="mdi:ev-station", live=True),
    _s("charge_mode", "Charging mode", icon="mdi:ev-station", live=True, category="diagnostic"),
    _s("charge_fault", "Charging fault", icon="mdi:alert-outline", live=True, category="diagnostic"),
    _s("car.diag.state", "Diagnostic plug connection", icon="mdi:car-connected", live=True, category="diagnostic"),
    _s("car.diag.adapter", "Diagnostic plug", icon="mdi:car-wrench", live=True, category="diagnostic"),
    _s("car.diag.address", "Diagnostic plug address", icon="mdi:server", live=True, category="diagnostic"),
    _s("car.diag.firmware", "Diagnostic plug firmware", icon="mdi:memory", live=True, category="diagnostic"),
    _s("car.diag.protocol", "Diagnostic protocol", icon="mdi:swap-vertical", live=True, category="diagnostic"),
    _s("car.diag.error", "Diagnosis fault", icon="mdi:alert-circle-outline", live=True, category="diagnostic"),
    _s("place", "Place", icon="mdi:map-marker", live=True, category="diagnostic"),
    _s("street", "Street", icon="mdi:road-variant", live=True, category="diagnostic"),
    _s("driver", "Driver", icon="mdi:account", live=True, category="diagnostic"),
    _s("adblue_range_km", "AdBlue range", unit="km", device_class="distance", state_class="measurement", icon="mdi:water-percent", live=True, precision=0),
    _s("service_due_days", "Days until service", unit="d", state_class="measurement", icon="mdi:wrench-clock", live=True),
    _s("oil_change_due_days", "Days until oil change", unit="d", state_class="measurement", icon="mdi:oil", live=True),
    _s("oil_change_due_km", "Distance to oil change", unit="km", device_class="distance", state_class="measurement", icon="mdi:oil", live=True, precision=0),
    _s("service_due_km", "Distance to service", unit="km", device_class="distance", state_class="measurement", icon="mdi:wrench", live=True, precision=0),
    _s("warnings", "Warnings", state_class="measurement", icon="mdi:alert-outline", live=True),
    SensorDef("last_notification", "Last notification", icon="mdi:bell-outline", attributes=True),
    # computed by the app from its own records (the fuel log, tasks, appointments, trips, tyres): they exist as soon as there is something to show
    _s("last_fill_date", "Last fill-up", device_class="date", icon="mdi:gas-station", live=True),
    _s("last_fill_amount", "Last fill-up amount", state_class="measurement", icon="mdi:gas-station", live=True, precision=1),
    _s("last_fill_price", "Last price per unit", state_class="measurement", icon="mdi:cash", live=True, precision=3),
    _s("last_consumption", "Last consumption", state_class="measurement", icon="mdi:gauge", live=True, precision=1),
    _s("cost_per_100km", "Cost per 100 km", state_class="measurement", icon="mdi:cash-multiple", live=True, precision=2),
    _s("fuel_spent_total", "Fuel cost total", state_class="total", icon="mdi:cash", live=True, precision=2),
    # a bi-fuel car (petrol or diesel plus gas): the gas has its own figures, from its own fill-ups only
    _s("avg_consumption_second", "Average consumption gas", state_class="measurement", icon="mdi:gas-cylinder", live=True, precision=1),
    _s("last_consumption_second", "Last consumption gas", state_class="measurement", icon="mdi:gas-cylinder", live=True, precision=1),
    _s("cost_per_100km_second", "Cost per 100 km gas", state_class="measurement", icon="mdi:cash-multiple", live=True, precision=2),
    _s("fuel_spent_total_second", "Fuel cost total gas", state_class="total", icon="mdi:cash", live=True, precision=2),
    _s("costs_year", "Costs this year", state_class="total", icon="mdi:cash-register", live=True, precision=2),
    _s("km_month", "Distance this month", unit="km", device_class="distance", state_class="measurement", icon="mdi:map-marker-distance", live=True, precision=0),
    _s("km_year", "Distance this year", unit="km", device_class="distance", state_class="measurement", icon="mdi:map-marker-distance", live=True, precision=0),
    _s("next_task_days", "Days until next task", unit="d", state_class="measurement", icon="mdi:wrench-clock", live=True, attributes=True),
    _s("next_task_km", "Distance to next task", unit="km", device_class="distance", state_class="measurement", icon="mdi:wrench", live=True, precision=0, attributes=True),
    _s("next_appointment_days", "Days until next appointment", unit="d", state_class="measurement", icon="mdi:calendar-clock", live=True, attributes=True),
    _s("last_trip_km", "Last trip distance", unit="km", device_class="distance", state_class="measurement", icon="mdi:map-marker-path", live=True, precision=1, attributes=True),
    _s("last_trip", "Last trip", icon="mdi:routes", live=True, attributes=True),
    _s("tires_mounted", "Mounted tyres", icon="mdi:tire", live=True),
    *(
        _s(f"tyre_{k}", f"Tyre pressure {label}", unit="bar", device_class="pressure", state_class="measurement", live=True, precision=1)
        for k, label in TYRES
    ),
)  # fmt: skip
# one door, one window, one light: its own entity, there once the car reports that part
PART_NAMES = {  # channel -> (English, German, device class)
    "doors.front_left": ("Door front left", "Tür vorne links", "door"),
    "doors.front_right": ("Door front right", "Tür vorne rechts", "door"),
    "doors.rear_left": ("Door rear left", "Tür hinten links", "door"),
    "doors.rear_right": ("Door rear right", "Tür hinten rechts", "door"),
    "doors.trunk": ("Trunk", "Kofferraum", "door"),
    "doors.hood": ("Hood", "Motorhaube", "door"),
    "windows.front_left": ("Window front left", "Fenster vorne links", "window"),
    "windows.front_right": ("Window front right", "Fenster vorne rechts", "window"),
    "windows.rear_left": ("Window rear left", "Fenster hinten links", "window"),
    "windows.rear_right": ("Window rear right", "Fenster hinten rechts", "window"),
    "windows.sunroof": ("Sunroof", "Schiebedach", "window"),
    "lights.low_beam": ("Low beam", "Abblendlicht", "light"),
    "lights.high_beam": ("High beam", "Fernlicht", "light"),
    "lights.hazard": ("Hazard lights", "Warnblinker", "light"),
    "lights.parking": ("Parking lights", "Standlicht", "light"),
    "lights.fog": ("Fog lights", "Nebellicht", "light"),
}
SENSORS += tuple(_b(key, name, device_class, live=True) for key, (name, _de, device_class) in PART_NAMES.items())
BY_KEY = {s.key: s for s in SENSORS}
TRACKER_KEY = "position"  # the device tracker (the car on the Home Assistant map) - not a sensor, so not in SENSORS
# What Home Assistant shows of a NEW car without anyone choosing: ten sensors (the tracker is one of them) and five diagnostics. Everything else, the own
# channels of the plugins included, is announced too but switched off - the owner switches on what they want on the car's device page. A car that was there
# before the short list (``vehicles.ha_full``) stays as it was.
SHOWN = frozenset(
    {
        *("last_trip", "odometer", "fuel_level", "range_km", "locked", "doors", "windows", "ignition", "alarm_state"),
        *("attention", "warnings", "service_due_days", "inspection_days", "battery_12v_v", "battery_12v_pct"),  # diagnostics
        *("battery_pct", "charging", "plugged", "electric_range_km"),  # only a car with a plug has them
        "last_notification",  # has a switch of its own (System tab)
    }
)
SHOWN_AS_DIAGNOSTIC = frozenset({"attention", "warnings", "service_due_days", "inspection_days"})  # listed under Diagnostics on a new car

NAMES_DE = {
    "Odometer": "Kilometerstand", "Days until inspection": "Tage bis zur HU", "Next inspection": "Nächste HU",
    "Items needing attention": "Offene Punkte", "Attention": "Aufmerksamkeit", "Average consumption": "Ø Verbrauch",
    "Fuel cost this month": "Tankkosten diesen Monat", "Fuel level": "Tankfüllung", "Range": "Reichweite",
    "Battery": "Batterie", "Charging": "Lädt", "Plugged in": "Angesteckt", "Charging power": "Ladeleistung",
    "Charge limit": "Ladegrenze", "Charging time left": "Restladezeit", "Ignition": "Zündung", "Unlocked": "Verriegelung",
    "Doors": "Türen", "Windows": "Fenster", "Parking brake": "Handbremse", "Alarm system": "Alarmanlage", "Climate": "Klimatisierung",
    "Speed": "Geschwindigkeit", "Outside temperature": "Außentemperatur", "Cabin temperature": "Innentemperatur",
    "12 V battery": "12-V-Batterie", "12 V battery charge level": "12-V-Batterie Ladezustand", "Coolant temperature": "Kühlmitteltemperatur", "Oil temperature": "Öltemperatur",
    "Gearbox oil temperature": "Getriebeöltemperatur", "Clutch temperature": "Kupplungstemperatur", "Gear": "Gang", "Engine speed": "Drehzahl",
    "Boost pressure": "Ladedruck", "Fuel rail pressure": "Raildruck", "Air mass flow": "Luftmasse", "Exhaust gas temperature": "Abgastemperatur",
    "Nitrogen oxides (NOx)": "Stickoxide (NOx)", "Soot filter: temperature before": "Partikelfilter: Temperatur davor",
    "Soot filter: temperature after": "Partikelfilter: Temperatur danach", "Soot filter: pressure difference": "Partikelfilter: Differenzdruck",
    "Soot filter: fuel since regeneration": "Partikelfilter: Kraftstoff seit Regeneration",
    "Oil level": "Ölstand", "Oil warning": "Ölwarnung", "Washer fluid low": "Waschwasser niedrig", "Brake pads worn": "Bremsbeläge verschlissen", "Coolant low": "Kühlmittel niedrig", "Brake fluid low": "Bremsflüssigkeit niedrig", "Additive level": "Additiv-Stand", "AdBlue level": "AdBlue-Stand", "AdBlue range": "AdBlue-Reichweite",
    "Soot filter: soot": "Partikelfilter: Ruß", "Soot filter: km since regeneration": "Partikelfilter: km seit Regeneration",
    "Soot filter: hours since regeneration": "Partikelfilter: Stunden seit Regeneration",
    "Soot filter: interrupted regenerations": "Partikelfilter: abgebrochene Regenerationen", "Soot filter: oil ash": "Partikelfilter: Ölasche",
    "Last fill-up": "Letzte Tankung", "Last fill-up amount": "Menge der letzten Tankung", "Last price per unit": "Letzter Preis je Einheit",
    "Electric range": "Elektrische Reichweite", "Electric consumption": "Stromverbrauch (Auto)",
    "Average consumption gas": "Ø Verbrauch Gas", "Last consumption gas": "Letzter Verbrauch Gas", "Cost per 100 km gas": "Kosten je 100 km Gas",
    "Fuel cost total gas": "Tankkosten Gas gesamt",
    "Last consumption": "Letzter Verbrauch", "Cost per 100 km": "Kosten je 100 km", "Fuel cost total": "Tankkosten gesamt",
    "Costs this year": "Kosten dieses Jahr", "Distance this month": "Strecke diesen Monat", "Distance this year": "Strecke dieses Jahr",
    "Days until next task": "Tage bis zur nächsten Aufgabe", "Distance to next task": "Strecke bis zur nächsten Aufgabe",
    "Days until next appointment": "Tage bis zum nächsten Termin",     "Last trip distance": "Strecke der letzten Fahrt", "Last trip": "Letzte Fahrt", "Mounted tyres": "Montierte Reifen",
    "Target temperature": "Solltemperatur", "Heading": "Fahrtrichtung", "Consumption (car)": "Verbrauch (Auto)", "Fuel amount": "Kraftstoffmenge",
    "Soot filter: warning limit": "Partikelfilter: Warngrenze", "Soot filter: maximum": "Partikelfilter: Maximum", "Soot filter: oil ash maximum": "Partikelfilter: Ölasche Maximum",
    "Speed limit": "Tempolimit", "Charge session energy": "Energie der Ladung", "Charge session duration": "Dauer der Ladung", "Charging voltage": "Ladespannung",
    "Charging current": "Ladestrom", "Charging phases": "Ladephasen", "Charging current limit": "Ladestrom-Grenze", "Wallbox energy total": "Wallbox: Energie gesamt",
    "Wallbox temperature": "Wallbox-Temperatur", "Charging state": "Ladezustand", "Charging mode": "Lademodus", "Charging fault": "Ladestörung", "Diagnostic plug connection": "Verbindung zum Diagnose-Stecker", "Diagnostic plug": "Diagnose-Stecker", "Diagnostic plug address": "Adresse des Diagnose-Steckers", "Diagnostic plug firmware": "Firmware des Diagnose-Steckers", "Diagnostic protocol": "Diagnose-Protokoll", "Diagnosis fault": "Diagnose-Störung", "Place": "Ort", "Street": "Straße", "Driver": "Fahrer",
    "Days until service": "Tage bis zum Service", "Distance to service": "Strecke bis zum Service",
    "Days until oil change": "Tage bis zum Ölwechsel", "Distance to oil change": "Strecke bis zum Ölwechsel", "Warnings": "Warnungen", "Position": "Position", "Last notification": "Letzte Benachrichtigung",
    "Tyre pressure front left": "Reifendruck vorne links", "Tyre pressure front right": "Reifendruck vorne rechts",
    "Tyre pressure rear left": "Reifendruck hinten links", "Tyre pressure rear right": "Reifendruck hinten rechts",
}  # fmt: skip


NAMES_DE.update({name: german for name, german, _class in PART_NAMES.values()})
NAMES_DE["Lights"] = "Lichter"


def names_for(language: str) -> dict[str, str]:
    """``{English name of a sensor: its name in that language}`` (empty: the English names stand)."""
    return NAMES_DE if language == "de" else mqtt_names.NAMES.get(language, {})


def display_name(name: str) -> str:
    return names_for(config.language()).get(name, name)


# the second energy of a car with two, as the sensors name it (the noun per language, symbol) - the gas of a bi-fuel car keeps the names it always had ("... gas")
SECOND_NOUN = {
    "electric": ({"en": "electricity", "de": "Strom", "pl": "prąd", "fr": "électricité"}, "mdi:lightning-bolt"),
    "petrol": ({"en": "petrol", "de": "Benzin", "pl": "benzyna", "fr": "essence"}, "mdi:gas-station"),
    "diesel": ({"en": "diesel", "de": "Diesel", "pl": "olej napędowy", "fr": "diesel"}, "mdi:gas-station"),
}
GAS_WORD = {"en": "gas", "de": "Gas", "pl": "gaz", "fr": "gaz"}  # the word in the names of the gas sensors that the noun takes the place of


def second_name(sensor: SensorDef, vehicle: sqlite3.Row) -> tuple[str, str | None]:
    """The name (in the language of the app) and the symbol of a sensor of the SECOND energy: *Average consumption electricity* for a plug-in hybrid, *... petrol*
    for a range extender, *... gas* for LPG and CNG as ever."""
    noun = SECOND_NOUN.get(vehicle["fuel2_type"] or "")
    if noun is None:
        return display_name(sensor.name), sensor.icon
    words, icon = noun
    language = config.language() if names_for(config.language()) else "en"
    return display_name(sensor.name).replace(f" {GAS_WORD[language]}", f" {words[language]}"), icon


def consumption_unit(fuel_type: str) -> str:
    return {"electric": "kWh/100km", "cng": "kg/100km"}.get(fuel_type, "L/100km")


def _any_open(raw: str | None) -> str | None:
    flags = status.parse_flags(raw)
    return None if not flags else ("ON" if any(flags.values()) else "OFF")


def speed_until(conn: sqlite3.Connection, vehicle_id: int) -> datetime | None:
    """Until when the stored speed counts as the current one (``status.LIVE_SECONDS``, as on the position card). None: no speed above 0 is stored -
    a car that said 0 stands until it says otherwise."""
    row = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'speed_kmh'", (vehicle_id,)).fetchone()
    try:
        if row is None or not float(row["value"]) > 0:
            return None
        stamp = datetime.fromisoformat(row["updated"])
    except (TypeError, ValueError):
        return None
    return (stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)) + timedelta(seconds=status.LIVE_SECONDS)


def speed_is_old(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    until = speed_until(conn, vehicle_id)
    return until is not None and datetime.now(UTC) > until


def compute_values(conn: sqlite3.Connection, vehicle: sqlite3.Row, ref: date | None = None) -> dict[str, str | None]:
    ref = ref or date.today()
    s = summary.vehicle_summary(conn, vehicle, ref)
    stats = fuelstats.overall(conn, vehicle["id"])
    info = s["inspection_info"]
    live = s["live"]

    def fmt(value: float | None, digits: int = 1) -> str | None:
        return None if value is None else f"{value:.{digits}f}"

    def yes_no(key: str, on: str = "yes") -> str | None:
        return None if live.get(key) not in ("yes", "no") else ("ON" if live[key] == on else "OFF")

    values: dict[str, str | None] = {
        "odometer": None if s["odometer"] is None else str(s["odometer"]),
        "inspection_days": None if info is None else str(info.days_left),
        "inspection_date": None if info is None else info.due_date.isoformat(),
        "attention_count": str(len(s["attention"])),
        "attention": "ON" if s["overdue"] else "OFF",
        "avg_consumption": fmt(stats["avg_per_100"]),
        "fuel_spent_month": fmt(fuelstats.month_spent(conn, vehicle["id"], ref.strftime("%Y-%m")), 2) if stats["fills"] else None,
        "fuel_level": live.get("fuel_level"),
        "range_km": live.get("range_km"),
        "ignition": None if live.get("ignition") not in ("on", "off") else ("ON" if live["ignition"] == "on" else "OFF"),
        "locked": None if live.get("locked") not in ("locked", "unlocked") else ("ON" if live["locked"] == "unlocked" else "OFF"),
        "doors": _any_open(live.get("doors")),
        "windows": _any_open(live.get("windows")),
        "lights": _any_open(live.get("lights")),
    }
    for group in connectors.CLOSURE_PARTS:
        flags = status.parse_flags(live.get(group))
        for part in connectors.CLOSURE_PARTS[group]:
            values[f"{group}.{part}"] = None if part not in flags else ("ON" if flags[part] else "OFF")
    for key in connectors.BOOLS:
        values[key] = yes_no(key)
    for _api, (live_key, _longest, _words) in connectors.TEXTS.items():  # the short texts (the wallbox state, place, street)
        if live_key in BY_KEY:
            values[live_key] = live.get(live_key)
    for _api, (live_key, _lo, _hi) in connectors.NUMBERS.items():
        if live_key in BY_KEY and live_key not in values:
            values[live_key] = live.get(live_key)
    notice = notice_shown(conn, vehicle["id"])
    values["last_notification"] = notice["text"] if notice else None
    values.update(_computed_values(conn, vehicle, s, stats, ref))
    # (the word "None" = unknown in Home Assistant; no value at all would take the entity away)
    values["speed_kmh"] = "None" if speed_is_old(conn, vehicle["id"]) else live.get("speed_kmh")
    values["warnings"] = str(len(status.parse_warnings(live["warnings"]))) if live.get("warnings") else None
    tyres = status.parse_numbers(live.get("tyre_pressure_bar"))
    for k, _label in TYRES:
        values[f"tyre_{k}"] = None if k not in tyres else f"{tyres[k]:.2f}"
    return values


REBUILD_WAIT = 6.0  # seconds Home Assistant gets to forget the removed entities before they come back
NOTICE_HISTORY = 10
NOTICE_STATE_MAX = 250  # a Home Assistant state is at most 255 characters


def notice_record(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """The notifications of a car as the Home Assistant sensor shows them: ``{n, time, text, lines, history}`` (None before the first one)."""
    raw = db.get_setting(conn, f"mqtt.notice.{vehicle_id}", "") or ""
    try:
        data = json.loads(raw) if raw else None
    except ValueError:
        return None
    return data if isinstance(data, dict) and data.get("text") else None


class Placed(str):
    """A line of a message that names where the car was; ``nowhere`` says the same without the place (for Home Assistant with the position off)."""

    def __new__(cls, line: str, nowhere: str):
        made = super().__new__(cls, line)
        made.nowhere = nowhere
        return made


def add_notice(conn: sqlite3.Connection, vehicle_id: int, lines: list[str], now: datetime) -> dict:
    """Remember what the car's notification sensor says now (kept, so it is still there after a restart) and keep the last few as history."""
    old = notice_record(conn, vehicle_id) or {"n": 0, "history": []}
    text = " · ".join(lines)
    before = {"time": old.get("time"), "text": old.get("text")}
    if "nowhere" in old:
        before["nowhere"] = " · ".join(old["nowhere"])[:NOTICE_STATE_MAX]
    record = {
        "n": int(old.get("n") or 0) + 1,
        "time": now.isoformat(timespec="seconds"),
        "text": text[:NOTICE_STATE_MAX],
        "lines": [str(x) for x in lines[:20]],
        "nowhere": [str(getattr(x, "nowhere", x)) for x in lines[:20]],
        "history": ([before] if old.get("time") else []) + list(old.get("history") or []),
    }
    record["history"] = record["history"][: NOTICE_HISTORY - 1]
    db.set_setting(conn, f"mqtt.notice.{vehicle_id}", json.dumps(record, ensure_ascii=False))
    return record


def notice_shown(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """``notice_record`` as the broker may see it. With the position off no place is named: each message in its wording without one; a message from
    before that wording was kept is left out, as nobody can say what it names."""
    record = notice_record(conn, vehicle_id)
    if record is None:
        return None
    history = record.get("history") or []
    if "position" not in config.ha_groups_off():
        return {**record, "history": [{"time": h["time"], "text": h["text"]} for h in history]}
    if "nowhere" not in record:
        return None
    return {
        **record,
        "text": " · ".join(record["nowhere"])[:NOTICE_STATE_MAX],
        "lines": record["nowhere"],
        "history": [{"time": h["time"], "text": h["nowhere"]} for h in history if h.get("nowhere")],
    }


def sensor_attributes(conn: sqlite3.Connection, vehicle: sqlite3.Row, key: str) -> dict | None:
    """The attributes a sensor carries besides its value (None: nothing to publish, the sensor stays without a value)."""
    ref = date.today()
    vid = vehicle["id"]
    if key == "last_notification":
        record = notice_shown(conn, vid)
        if record:
            return notice_attributes(record)
        return {} if notice_record(conn, vid) else None  # (hidden: the retained text on the broker is replaced by an empty one)
    if key in ("next_task_days", "next_task_km"):
        task = next_task(conn, vid, summary.current_odometer(conn, vid), ref)
        if not task:
            return None
        info = task["info"]
        return {
            "task": task["title"],
            "due_date": info.due_date.isoformat() if info.due_date else None,
            "due_km": info.due_km,
            "status": info.status,
        }
    if key == "next_appointment_days":
        appointment = next_appointment(conn, vid, ref)
        if not appointment:
            return None
        info = appointment["info"]
        return {"title": appointment["title"], "kind": appointment["kind"], "date": info.due_date.isoformat(), "status": info.status}
    if key in ("last_trip_km", "last_trip"):
        trip = last_trip(conn, vid)
        if not trip:
            return None
        names = {
            "date": "date",
            "start_time": "start",
            "end_time": "end",
            "start_place": "from",
            "end_place": "to",
            "avg_kmh": "average_speed_kmh",
            "consumption_l100": "consumption",
            "consumption_kwh100": "consumption_kwh",
        }
        if "position" in config.ha_groups_off():
            del names["start_place"], names["end_place"]  # where the car was
        from . import trips

        if not trips.computer_fits(trip["avg_kmh"], trip["bc_minutes"], trip["distance_km"]):
            del names["avg_kmh"], names["consumption_l100"], names["consumption_kwh100"]  # the trip computer counted another drive
        if key == "last_trip":  # named as the list of trips shows it: with the own names of places, and how far it was
            trip = aliases.named(conn, vid, [trip])[0]
            names["distance_km"] = "distance_km"
        return {names[k]: trip[k] for k in names if trip[k] not in (None, "")}
    return None


def last_trip(conn: sqlite3.Connection, vehicle_id: int) -> sqlite3.Row | None:
    """The newest drive with a length."""
    return conn.execute(
        "SELECT id, date, start_time, end_time, start_place, end_place, avg_kmh, consumption_l100, consumption_kwh100, bc_minutes, distance_km"
        " FROM trips WHERE vehicle_id = ? AND distance_km IS NOT NULL ORDER BY date DESC, start_time DESC, id DESC LIMIT 1",
        (vehicle_id,),
    ).fetchone()


def trip_route(conn: sqlite3.Connection, vehicle_id: int, trip: sqlite3.Row) -> str:
    """The last drive in one line, *from → to*, with the own names of places. Its date when no place is known, or with the position off."""
    if "position" not in config.ha_groups_off():
        shown = aliases.of_trips(conn, vehicle_id, [trip["id"]]).get(trip["id"], {})
        ends = []
        for side, column in (("start", "start_place"), ("end", "end_place")):
            own = shown.get(side)
            text = (trip[column] or "").strip()
            ends.append(own["name"] if own else "" if places.COORD.match(text) else text)
        if any(ends):
            return " → ".join(end or "?" for end in ends)[:NOTICE_STATE_MAX]
    return trip["date"][:10]


def notice_attributes(record: dict) -> dict:
    return {
        "message": "\n".join(record["lines"]),
        "lines": record["lines"],
        "time": record["time"],
        "count": record["n"],
        "history": record["history"],
    }


def _computed_values(conn: sqlite3.Connection, vehicle: sqlite3.Row, s: dict, stats: dict, ref: date) -> dict[str, str | None]:
    """What the app works out from its own records (not from the car): the last fill-up, the costs, the next task and appointment, the last trip, the
    mounted tyres. A value is None when there is nothing to say - the sensor is then not created."""
    vid = vehicle["id"]
    off = modules.disabled(conn, vid)
    out: dict[str, str | None] = {}

    def num(value, digits: int = 1) -> str | None:
        return None if value is None else f"{value:.{digits}f}"

    if "fuel" not in off:
        last = conn.execute(
            "SELECT date, amount, price_per_unit FROM fuel WHERE vehicle_id = ? AND amount IS NOT NULL AND COALESCE(fuel_kind, 'main') = 'main'"
            " ORDER BY date DESC, COALESCE(odometer_km, 0) DESC, id DESC LIMIT 1",
            (vid,),
        ).fetchone()
        out["last_fill_date"] = last["date"][:10] if last else None
        out["last_fill_amount"] = num(last["amount"], 2) if last else None
        out["last_fill_price"] = num(last["price_per_unit"], 3) if last and last["price_per_unit"] else None
        out["last_consumption"] = num(stats["last_per_100"])
        out["cost_per_100km"] = num(stats["cost_per_100"], 2)
        out["fuel_spent_total"] = num(stats["total_spent"], 2) if stats["total_spent"] else None
        if vehicle["fuel2_type"]:  # the gas of a bi-fuel car: its own consumption and cost, never mixed into the first fuel's
            gas = fuelstats.overall(conn, vid, "second")
            out["avg_consumption_second"] = num(gas["avg_per_100"])
            out["last_consumption_second"] = num(gas["last_per_100"])
            out["cost_per_100km_second"] = num(gas["cost_per_100"], 2)
            out["fuel_spent_total_second"] = num(gas["total_spent"], 2) if gas["total_spent"] else None
    if "report" not in off:
        months = fuelstats.costs(conn, vid, "month", ref.month, ref)
        total = sum(m["fuel"] + m["fuel2"] + m["service"] + m["mods"] + m["parts"] + m["fixed"] for m in months)
        out["costs_year"] = num(total, 2) if total else None
    if "trips" not in off:
        month = fuelstats.kilometres(conn, vid, "month", 1, ref)
        year = [k for _p, k in fuelstats.kilometres(conn, vid, "month", ref.month, ref) if k is not None]
        out["km_month"] = None if not month or month[0][1] is None else f"{month[0][1]:.0f}"
        out["km_year"] = f"{sum(year):.0f}" if year else None
        trip = last_trip(conn, vid)
        out["last_trip_km"] = num(trip["distance_km"]) if trip else None
        out["last_trip"] = trip_route(conn, vid, trip) if trip else None
    task = next_task(conn, vid, s["odometer"], ref) if "tasks" not in off else None
    out["next_task_days"] = None if not task or task["info"].days_left is None else str(task["info"].days_left)
    out["next_task_km"] = None if not task or task["info"].km_left is None else str(task["info"].km_left)
    appointment = next_appointment(conn, vid, ref) if "appointments" not in off else None
    out["next_appointment_days"] = None if not appointment else str(appointment["info"].days_left)
    mounted = s.get("tires")
    out["tires_mounted"] = " ".join(x for x in (mounted["name"], mounted["size"]) if x)[:120] or None if mounted else None
    return out


def next_task(conn: sqlite3.Connection, vehicle_id: int, odometer: int | None, ref: date) -> dict | None:
    """The task that comes due first (by date, else by distance), also when it is not due soon: ``{title, info}``."""
    index = summary.service_index(conn, vehicle_id)
    best = None
    for task in conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? AND muted = 0", (vehicle_id,)):
        info = summary.task_due(conn, vehicle_id, task, odometer, ref, index)
        if info.days_left is None and info.km_left is None:
            continue
        rank = info.days_left if info.days_left is not None else 10**6 + (info.km_left or 0) // 20
        if best is None or rank < best[0]:
            best = (rank, {"title": task["title"], "info": info})
    return best[1] if best else None


def next_appointment(conn: sqlite3.Connection, vehicle_id: int, ref: date) -> dict | None:
    row = conn.execute(
        "SELECT * FROM appointments WHERE vehicle_id = ? AND done = 0 AND due_date IS NOT NULL ORDER BY due_date LIMIT 1", (vehicle_id,)
    ).fetchone()
    if row is None:
        return None
    try:
        return {"title": row["title"], "kind": row["kind"], "info": summary.appointment_due(row, ref)}
    except ValueError:
        return None


def position_attributes(conn: sqlite3.Connection, vehicle: sqlite3.Row) -> dict | None:
    """What the device tracker publishes: latitude / longitude plus speed, heading and the time of the fix."""
    row = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle["id"],)).fetchone()
    if not row or not row["value"]:
        return None
    try:
        lat, lon = (float(x) for x in row["value"].split(","))
    except ValueError:
        return None
    attrs: dict = {"latitude": lat, "longitude": lon, "gps_accuracy": 10, "last_update": row["updated"]}
    old = speed_is_old(conn, vehicle["id"])  # (the map must not show a car at 50 that lost its link hours ago)
    for key, name in (("speed_kmh", "speed"), ("heading_deg", "heading")):
        if key == "speed_kmh" and old:
            continue
        r = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle["id"], key)).fetchone()
        if r and r["value"] not in (None, ""):
            attrs[name] = float(r["value"])
    return attrs


def _without_none(value):
    """Home Assistant checks every discovery message and refuses the WHOLE message for a ``null`` where it expects a text (a car without a model
    gave ``"model": null``: the broker got everything, Home Assistant created nothing). So a missing value is simply left out."""
    if isinstance(value, dict):
        return {k: _without_none(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_without_none(v) for v in value if v is not None]
    return value


def _device(vehicle: sqlite3.Row) -> dict:
    return _without_none(
        {
            "identifiers": [f"{namespace()}_{vehicle['id']}"],
            "name": f"{vehicle['name']}{device_suffix()}",
            "manufacturer": vehicle["make"] or "Car Assistant",
            "model": " ".join(x for x in (vehicle["model"], vehicle["variant"]) if x) or None,
            "sw_version": config.app_version(),
        }
    )


def _slot(key: str) -> str:
    """A sensor key as a part of a topic or an id: ``car.diag.state`` -> ``car_diag_state``."""
    return key.replace(".", "_")


def discovery_topic(vehicle_id: int, sensor: SensorDef) -> str:
    return f"{DISCOVERY_PREFIX}/{sensor.component}/{namespace()}_{vehicle_id}/{_slot(sensor.key)}/config"


def tracker_topic(vehicle_id: int) -> str:
    return f"{DISCOVERY_PREFIX}/device_tracker/{namespace()}_{vehicle_id}/{TRACKER_KEY}/config"


def state_topic(vehicle_id: int, key: str) -> str:
    return f"{state_prefix()}/{vehicle_id}/{_slot(key)}/state"


def attributes_topic(vehicle_id: int) -> str:
    return f"{state_prefix()}/{vehicle_id}/{TRACKER_KEY}/attributes"


def sensor_attributes_topic(vehicle_id: int, key: str) -> str:
    return f"{state_prefix()}/{vehicle_id}/{_slot(key)}/attributes"


def _origin() -> dict:
    name = "Car Assistant" + (f" {device_suffix().strip(' ()')}" if instance() else "")
    return {"name": name, "sw_version": config.app_version(), "url": "https://github.com/Matze89x/ha-car-assistant"}


def full_list(vehicle: sqlite3.Row) -> bool:
    """A car that was in the app before the short list: Home Assistant keeps showing of it what it always did (``vehicles.ha_full``)."""
    return "ha_full" in vehicle.keys() and bool(vehicle["ha_full"])  # noqa: SIM118 (a database row has no ``in``)


def switched_on(vehicle: sqlite3.Row, sensor: SensorDef) -> bool:
    """Whether Home Assistant shows the entity from the start (a disabled one is in its registry, but has no state)."""
    return sensor.enabled if full_list(vehicle) else sensor.key in SHOWN


def discovery_payload(vehicle: sqlite3.Row, sensor: SensorDef) -> dict:
    name, icon = second_name(sensor, vehicle) if sensor.key.endswith("_second") else (display_name(sensor.name), sensor.icon)
    payload: dict = {
        "name": name,
        "unique_id": f"{namespace()}_{vehicle['id']}_{_slot(sensor.key)}",
        "has_entity_name": True,
        "state_topic": state_topic(vehicle["id"], sensor.key),
        "availability_topic": availability_topic(),
        "device": _device(vehicle),
        "origin": _origin(),
    }
    unit = sensor.unit
    if sensor.key in ("avg_consumption", "last_consumption"):
        unit = consumption_unit(vehicle["fuel_type"])
    elif sensor.key in ("avg_consumption_second", "last_consumption_second"):
        unit = consumption_unit(vehicle["fuel2_type"] or "")
    elif sensor.key in ("fuel_spent_month", "fuel_spent_total", "fuel_spent_total_second", "costs_year"):
        unit = units.default_currency()
    elif sensor.key == "last_fill_amount":
        unit = {"electric": "kWh", "cng": "kg"}.get(vehicle["fuel_type"], "L")
    elif sensor.key == "last_fill_price":
        unit = f"{units.default_currency()}/{ {'electric': 'kWh', 'cng': 'kg'}.get(vehicle['fuel_type'], 'L') }"
    elif sensor.key in ("cost_per_100km", "cost_per_100km_second"):
        unit = f"{units.default_currency()}/100 km"
    if unit == "d" and config.language() == "de":
        unit = "Tage"  # Home Assistant would show its own English "days" for "d"
    if unit:
        payload["unit_of_measurement"] = unit
    for key, value in (
        ("device_class", sensor.device_class),
        ("state_class", sensor.state_class),
        ("icon", icon),
        ("entity_category", sensor.category),
    ):
        if value:
            payload[key] = value
    if sensor.precision is not None and sensor.component == "sensor":
        payload["suggested_display_precision"] = sensor.precision
    if not switched_on(vehicle, sensor):
        payload["enabled_by_default"] = False
    if sensor.key in SHOWN_AS_DIAGNOSTIC and not full_list(vehicle):  # (a car from before keeps its place on Home Assistant's dashboards)
        payload["entity_category"] = "diagnostic"
    if sensor.component == "binary_sensor":
        payload.update(payload_on="ON", payload_off="OFF")
    if sensor.attributes:
        payload["json_attributes_topic"] = sensor_attributes_topic(vehicle["id"], sensor.key)
    return _without_none(payload)


def own_channels(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    """The plugins' own channels of a car as entities: ``[{"slot", "name", "value", "unit"}]``, named as the *Car data* tile names them."""
    if "live" in config.ha_groups_off():
        return []
    from . import addons, i18n, owndata

    rows = owndata.rows(conn, vehicle_id, i18n.translator(config.language()), addons.list_for(conn, vehicle_id))
    vehicle = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    vin = ((vehicle["vin"] if vehicle else "") or "").upper()
    hide_where = "position" in config.ha_groups_off()
    here: list[str] = []
    if hide_where:  # the town and street the car is in: not through an own channel either
        found = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key IN ('place', 'street')", (vehicle_id,))
        here = [r["value"].casefold() for r in found if r["value"] and len(r["value"]) >= 3]
    out = []
    for r in rows:
        name = r["id"].removeprefix(owndata.PREFIX)
        value = str(r["raw"])
        if _PRIVATE.search(name) or (vin and vin in value.upper()) or _VIN.search(value) or _SPOT.search(value):
            continue  # who and where stays in the app: a retained message is readable by everyone on the broker
        if hide_where and (_WHERE.search(name) or any(word in value.casefold() for word in here)):
            continue
        slot = "own_" + re.sub(r"[^a-z0-9_-]", "_", name.lower().replace(".", "__"))
        if name != name.lower() or "__" in name or re.search(r"[^a-z0-9_.-]", name):  # two names could end up alike
            slot += "_" + hashlib.blake2s(name.encode(), digest_size=3).hexdigest()
        out.append({"slot": slot, "name": f"{r['group_label']}: {r['label']}", "value": value, "unit": r["unit"]})
    return out


def own_topic(vehicle_id: int, slot: str) -> str:
    return f"{DISCOVERY_PREFIX}/sensor/{namespace()}_{vehicle_id}/{slot}/config"


def own_payload(vehicle: sqlite3.Row, own: dict) -> dict:
    return _without_none(
        {
            "name": own["name"],
            "unique_id": f"{namespace()}_{vehicle['id']}_{own['slot']}",
            "has_entity_name": True,
            "state_topic": state_topic(vehicle["id"], own["slot"]),
            "unit_of_measurement": own["unit"] or None,
            "enabled_by_default": None if full_list(vehicle) else False,  # (a new car: switched off until the owner wants it)
            "availability_topic": availability_topic(),
            "device": _device(vehicle),
            "origin": _origin(),
        }
    )


def _own_file() -> Path:
    return config.data_dir() / "mqtt_own.json"  # not a setting: publishing runs inside other people's database work and must not lock it


def own_sent(vehicle_id: int) -> list[str]:
    """Which own channels were announced for a car: they have to be taken back one by one."""
    try:
        data = json.loads(_own_file().read_text(encoding="utf-8")).get(str(vehicle_id), [])
    except (OSError, ValueError, AttributeError):
        return []
    return [s for s in data if isinstance(s, str)] if isinstance(data, list) else []


def remember_own(vehicle_id: int, slots: list[str]) -> None:
    try:
        data = json.loads(_own_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    if slots:
        data[str(vehicle_id)] = slots
    else:
        data.pop(str(vehicle_id), None)
    with contextlib.suppress(OSError):
        _own_file().write_text(json.dumps(data), encoding="utf-8")


def _gone_file() -> Path:
    return config.data_dir() / "mqtt_gone.json"  # like mqtt_own.json: what the broker still holds, no data of the person


def gone_vehicles() -> list[int]:
    """Deleted cars whose entities are still on the broker."""
    try:
        data = json.loads(_gone_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [v for v in data if isinstance(v, int)] if isinstance(data, list) else []


def remember_gone(ids: list[int]) -> None:
    with contextlib.suppress(OSError):
        if ids:
            _gone_file().write_text(json.dumps(ids), encoding="utf-8")
        else:
            _gone_file().unlink(missing_ok=True)


def tracker_payload(vehicle: sqlite3.Row) -> dict:
    """The car on the Home Assistant map: a device tracker whose position is read from one JSON attributes topic."""
    return _without_none(
        {
            "name": display_name("Position"),
            "unique_id": f"{namespace()}_{vehicle['id']}_position_tracker",
            "has_entity_name": True,
            "json_attributes_topic": attributes_topic(vehicle["id"]),
            "availability_topic": availability_topic(),
            "source_type": "gps",
            "icon": "mdi:car",
            "device": _device(vehicle),
            "origin": _origin(),
        }
    )


# the rough groups under System -> MQTT; a sensor that is in no group (the odometer, the notification sensor) is always sent
GROUP_OF = {
    **dict.fromkeys(
        (
            "inspection_days",
            "inspection_date",
            "attention",
            "attention_count",
            "next_task_days",
            "next_task_km",
            "next_appointment_days",
            "tires_mounted",
        ),
        "service",
    ),
    **dict.fromkeys(("avg_consumption", "avg_consumption_second", "fuel_spent_month"), "fuel"),
    **dict.fromkeys(
        (
            "last_fill_date",
            "last_fill_amount",
            "last_fill_price",
            "last_consumption",
            "cost_per_100km",
            "fuel_spent_total",
            "last_consumption_second",
            "cost_per_100km_second",
            "fuel_spent_total_second",
            "costs_year",
            "km_month",
            "km_year",
            "last_trip_km",
        ),
        "stats",
    ),
}


def group_of(sensor: SensorDef) -> str | None:
    """The group a sensor is switched with: what the car (a plugin) delivers is ``live``; the app's own records are ``service``, ``fuel`` or ``stats``."""
    if sensor.key in ("odometer", "last_notification", "last_trip"):
        return None
    return GROUP_OF.get(sensor.key) or ("live" if sensor.key in ("fuel_level", "range_km") or sensor.live else None)


# sensors that belong to a function: when the function is switched off for the car, they are not created (or are taken away again)
BELONGS_TO = {
    "inspection_days": "appointments",
    "inspection_date": "appointments",
    "avg_consumption": "fuel",
    "avg_consumption_second": "fuel",
    "last_consumption_second": "fuel",
    "cost_per_100km_second": "fuel",
    "fuel_spent_total_second": "fuel",
    "fuel_spent_month": "fuel",
    "last_fill_date": "fuel",
    "last_fill_amount": "fuel",
    "last_fill_price": "fuel",
    "last_consumption": "fuel",
    "cost_per_100km": "fuel",
    "fuel_spent_total": "fuel",
    "costs_year": "report",
    "km_month": "trips",
    "km_year": "trips",
    "last_trip_km": "trips",
    "last_trip": "trips",
    "next_task_days": "tasks",
    "next_task_km": "tasks",
    "next_appointment_days": "appointments",
    "tires_mounted": "tires",
}


def wanted_sensors(
    vehicle: sqlite3.Row, values: dict[str, str | None] | None = None, off: frozenset[str] | set[str] = frozenset()
) -> tuple[SensorDef, ...]:
    """Fuel level / range exist when an entity is bound or a value arrived; every other live sensor only once it has a value."""
    out = []
    groups_off = config.ha_groups_off()
    for s in SENSORS:
        if BELONGS_TO.get(s.key) in off or group_of(s) in groups_off or (s.key in WHERE_SENSORS and "position" in groups_off):
            continue
        if s.key in ("attention", "attention_count") and {"appointments", "tasks"} <= set(off):
            continue
        if s.key == "last_notification" and not config.ha_notice_sensor_enabled():
            continue  # switched off (System tab): no entity in Home Assistant
        ok = bool(values and values.get(s.key) is not None) if s.key in ("fuel_level", "range_km") or s.live else True
        if ok:
            out.append(s)
    return tuple(out)


def diagnose(host: str, port: int) -> str:
    """Why a broker is not reached, as a short key (see ``mqtt.err_*`` texts): the plain TCP connection tells the cause."""
    try:
        with socket.create_connection((host, port), timeout=4):
            return "protocol"  # the port answers, but the MQTT talk (or its encryption) failed: not a broker, or the wrong port
    except socket.gaierror:
        return "dns"
    except ConnectionRefusedError:
        return "refused"
    except TimeoutError:
        return "timeout"
    except OSError:
        return "unreach"


class Publisher:
    def __init__(self) -> None:
        self._client: mqtt.Client | None = None
        self._connected = threading.Event()
        self._lock = threading.Lock()
        self._sent: dict[str, str] = {}  # topic -> last payload sent (cleared on every (re)connect)
        self.last_error = ""  # why the broker is not reached: auth | refused | dns | timeout | unreach | protocol | other
        self._target: tuple[str, int] | None = None
        self._last_probe = 0.0
        self._paused_until = 0.0  # while entities are taken out of Home Assistant and put back, nothing is published (see rebuild)
        self._speed_ends: datetime | None = None  # when the first published speed stops being the current one (see speed_due)
        self._missing: dict[tuple[int, str], float] = {}  # (car, sensor) -> since when an entity that stays has no value (see _hold)
        self._gone_lock = threading.Lock()  # the list of deleted cars still to be taken off the broker

    def start(self) -> bool:
        self.last_error = ""
        settings = config.mqtt_settings()
        if not config.mqtt_discovery_enabled() or not settings:
            log.info("MQTT discovery disabled or no broker available")
            return False
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self._client_id())
        if settings["user"]:
            client.username_pw_set(settings["user"], settings["password"])
        if settings.get("tls"):
            client.tls_set()  # encrypted: the certificate must come from an authority the system knows
        client.will_set(availability_topic(), "offline", retain=True)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_connect_fail = self._on_connect_fail
        client.reconnect_delay_set(min_delay=2, max_delay=60)
        self._target = (settings["host"], settings["port"])
        try:
            client.connect_async(settings["host"], settings["port"], keepalive=60)
            client.loop_start()
        except (OSError, ValueError) as exc:  # a broken setting must never stop the app
            log.warning("MQTT: cannot start (%s)", exc)
            self.last_error = "other"
            return False
        self._client = client
        timer = threading.Timer(8.0, self._still_waiting, args=(client,))  # a broker that never answers: say why after a few seconds
        timer.daemon = True
        timer.start()
        return True

    def _still_waiting(self, client) -> None:
        if self._client is client and not self.connected and not self.last_error:
            self._last_probe = time.monotonic()
            self._probe()

    @staticmethod
    def _client_id() -> str:
        """One id per installation: two apps (for example the released and the Developer add-on) on the same broker must not throw each other out."""
        with db.tx() as conn:
            known = db.get_setting(conn, "mqtt.client_id")
            if not known:
                known = "carassistant-" + secrets.token_hex(4)
                db.set_setting(conn, "mqtt.client_id", known)
        # (a system backup carries the id: the Developer add-on filled from one of the released app must not throw that one off the broker)
        return f"{known}-{instance()}" if instance() else known

    def _on_connect_fail(self, client, userdata) -> None:
        """The TCP connection could not be made (or the answer was no MQTT): find out why, once in a while, and keep the reason for the page."""
        now = time.monotonic()
        if now - self._last_probe < 30 or not self._target:
            return
        self._last_probe = now
        threading.Thread(target=self._probe, name="mqtt-probe", daemon=True).start()

    def _probe(self) -> None:
        self.last_error = diagnose(*self._target)
        log.warning("MQTT: %s:%s - %s", self._target[0], self._target[1], self.last_error)

    def stop(self) -> None:
        if self._client:
            with contextlib.suppress(RuntimeError, ValueError):
                self._client.publish(availability_topic(), "offline", retain=True).wait_for_publish(2)
            self._client.loop_stop()
            self._client.disconnect()
            self._client = None

    def _on_connect(self, client, userdata, flags, reason_code, properties=None) -> None:
        if reason_code == 0 or getattr(reason_code, "is_failure", False) is False:
            log.info("MQTT connected")
            self.last_error = ""
            client.publish(availability_topic(), "online", retain=True)
            self._sent.clear()
            self._connected.set()
            events.changed()  # (re)publish everything after (re)connect
        else:
            log.warning("MQTT connect failed: %s", reason_code)
            self.last_error = "auth" if "authorized" in str(reason_code).lower() or "password" in str(reason_code).lower() else "other"

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None) -> None:
        self._connected.clear()
        log.warning("MQTT disconnected: %s", reason_code)

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    def _force(self, topic: str, payload: str) -> None:
        """Publish now, even when the same payload was sent before (and forget it, so the next round may send the topic again)."""
        if self._client:
            self._client.publish(topic, payload, retain=True)
        self._sent.pop(topic, None)

    def rebuild(self, vehicle_ids: list[int], wait: float = REBUILD_WAIT) -> bool:
        """Take the entities of these cars out of Home Assistant and put them back after a few seconds. Home Assistant gives an entity its ID (for
        example ``sensor.my_car_odometer``) ONCE, when it first creates it - from the name of the car and the sensor, in the language of that
        moment - and never changes it. Only an entity that was really removed gets a new ID, from the names as they are now. The history of the
        old entities is gone. False when no broker is connected."""
        if not self._client or not self.connected or not vehicle_ids:
            return False
        with self._lock:
            for vid in vehicle_ids:
                for sensor in SENSORS:
                    self._force(discovery_topic(vid, sensor), "")
                for slot in own_sent(vid):
                    self._force(own_topic(vid, slot), "")
                self._force(tracker_topic(vid), "")
            self._paused_until = time.monotonic() + wait
        timer = threading.Timer(wait, self._after_rebuild)
        timer.daemon = True
        timer.start()
        return True

    def _after_rebuild(self) -> None:
        self._paused_until = 0.0
        self._sent.clear()
        events.changed()  # everything is published again, with the names as they are now

    def resend(self) -> None:
        """Forget what was sent, so the next round publishes everything again (the *Send sensors again* button)."""
        self._sent.clear()

    def _send(self, topic: str, payload: str) -> None:
        """Retained publish, only when it differs from what the broker already holds (nothing is repeated every minute)."""
        if self._sent.get(topic) == payload or not self._client:
            return
        self._client.publish(topic, payload, retain=True)
        self._sent[topic] = payload

    def _empty(self, vehicle_id: int, sensor: SensorDef) -> None:
        """Take the retained values of an entity that is gone off the broker: an empty retained message removes the old one."""
        self._send(state_topic(vehicle_id, sensor.key), "")
        if sensor.attributes:
            self._send(sensor_attributes_topic(vehicle_id, sensor.key), "")

    def _hold(self, vehicle_id: int, sensor: SensorDef) -> None:
        """An entity whose value is missing for the moment: nothing is taken away. A speed is "unknown" at once; the name of a spot keeps saying what it
        said until the new one is there, and "unknown" only after ``NAME_GRACE_SECONDS``. (The broker keeps what was published before.)"""
        since = self._missing.setdefault((vehicle_id, sensor.key), time.monotonic())
        left = since + NAME_GRACE_SECONDS - time.monotonic()
        if sensor.key not in WHERE_SENSORS or left <= 0:
            self._send(state_topic(vehicle_id, sensor.key), "None")
        else:  # the worker publishes again when the time is up, also when the car says nothing more (speed_due)
            ends = datetime.now(UTC) + timedelta(seconds=left)
            self._speed_ends = min(ends, self._speed_ends or ends)

    def _remove_own(self, vehicle_id: int, slot: str) -> None:
        self._send(own_topic(vehicle_id, slot), "")
        self._send(state_topic(vehicle_id, slot), "")

    def _remove_tracker(self, vehicle_id: int) -> None:
        self._send(tracker_topic(vehicle_id), "")
        self._send(attributes_topic(vehicle_id), "")  # the last position

    def publish_vehicle(self, conn: sqlite3.Connection, vehicle: sqlite3.Row) -> None:
        if not self._client or not self.connected or time.monotonic() < self._paused_until:
            return
        values = compute_values(conn, vehicle)
        attrs = position_attributes(conn, vehicle)
        until = speed_until(conn, vehicle["id"])
        if until is not None and until >= datetime.now(UTC):
            self._speed_ends = min(until, self._speed_ends or until)
        with self._lock:
            off = modules.disabled(conn, vehicle["id"])
            wanted = wanted_sensors(vehicle, values, off)
            held = ()  # would be wanted, only the value is missing right now
            if attrs:
                filled = {**values, **{key: "" for key in COME_AND_GO if values.get(key) is None}}
                held = tuple(s for s in wanted_sensors(vehicle, filled, off) if s.key in COME_AND_GO and s not in wanted)
            for sensor in SENSORS:
                topic = discovery_topic(vehicle["id"], sensor)
                if sensor in held:
                    self._hold(vehicle["id"], sensor)
                    continue
                self._missing.pop((vehicle["id"], sensor.key), None)
                if sensor not in wanted:
                    self._send(topic, "")  # remove a stale entity
                    self._empty(vehicle["id"], sensor)
                    continue
                self._send(topic, json.dumps(discovery_payload(vehicle, sensor), sort_keys=True))
                value = values.get(sensor.key)
                if sensor.attributes:
                    extra = sensor_attributes(conn, vehicle, sensor.key)
                    if extra is None and sensor.key == "last_notification":
                        continue  # nothing was announced yet: the entity exists and is still "unknown"
                    self._send(
                        sensor_attributes_topic(vehicle["id"], sensor.key),
                        json.dumps(_without_none(extra or {}), sort_keys=True, ensure_ascii=False),
                    )
                self._send(state_topic(vehicle["id"], sensor.key), "None" if value is None else value)
            self._publish_own(conn, vehicle)
            if attrs and "position" not in config.ha_groups_off():
                self._send(tracker_topic(vehicle["id"]), json.dumps(tracker_payload(vehicle), sort_keys=True))
                self._send(attributes_topic(vehicle["id"]), json.dumps(attrs, sort_keys=True))
            else:
                self._remove_tracker(vehicle["id"])

    def _publish_own(self, conn: sqlite3.Connection, vehicle: sqlite3.Row) -> None:
        own = own_channels(conn, vehicle["id"])
        before = own_sent(vehicle["id"])
        now = [o["slot"] for o in own]
        for slot in before:
            if slot not in now:
                self._remove_own(vehicle["id"], slot)  # its plugin is gone or says nothing any more
        for o in own:
            self._send(own_topic(vehicle["id"], o["slot"]), json.dumps(own_payload(vehicle, o), sort_keys=True, ensure_ascii=False))
            self._send(state_topic(vehicle["id"], o["slot"]), o["value"])
        if now != before:
            remember_own(vehicle["id"], now)

    def remove_vehicle(self, vehicle_id: int) -> None:
        if not self._client or not self.connected:
            return
        with self._lock:
            for sensor in SENSORS:
                self._send(discovery_topic(vehicle_id, sensor), "")
                self._empty(vehicle_id, sensor)
            for slot in own_sent(vehicle_id):
                self._remove_own(vehicle_id, slot)
            self._remove_tracker(vehicle_id)

    def vehicle_deleted(self, vehicle_id: int) -> None:
        """A car was deleted: take its entities (and its last position) off the broker - later, when the broker is away now."""
        if self._client and self.connected:
            self.remove_vehicle(vehicle_id)
        elif config.mqtt_discovery_enabled():
            with self._gone_lock:
                remember_gone(sorted({*gone_vehicles(), vehicle_id}))

    def _remove_gone(self, conn: sqlite3.Connection) -> None:
        gone = gone_vehicles()
        if not gone or not self._client or not self.connected or time.monotonic() < self._paused_until:
            return
        in_use = {r["id"] for r in conn.execute("SELECT id FROM vehicles")}  # (a new car may have the number: its topics are its own)
        for vid in gone:
            if vid not in in_use:
                self.remove_vehicle(vid)
        if self.connected:  # still there: the empty messages went out
            with self._gone_lock:
                remember_gone([v for v in gone_vehicles() if v not in gone])

    def remove_all(self, conn: sqlite3.Connection) -> None:
        """Switching the sensors off takes every entity of every car out of Home Assistant again."""
        for vehicle in conn.execute("SELECT id FROM vehicles"):
            self.remove_vehicle(vehicle["id"])
        if self._client and self.connected:  # no broker reachable: nothing to take away, and saving the settings must not fail
            try:
                self._client.publish(availability_topic(), "offline", retain=True).wait_for_publish(2)
            except (RuntimeError, ValueError, OSError):
                log.warning("MQTT: could not tell the broker that the sensors went offline")

    def speed_due(self) -> bool:
        """Has a published speed grown old, or the time of a held name run out, since? Then the worker publishes again, without waiting for its hourly round."""
        return self._speed_ends is not None and datetime.now(UTC) > self._speed_ends

    def publish_all(self, conn: sqlite3.Connection) -> None:
        self._speed_ends = None  # (noted again by every car that is published now)
        self._remove_gone(conn)
        for vehicle in conn.execute("SELECT * FROM vehicles"):
            if vehicle["archived"]:
                self.remove_vehicle(vehicle["id"])
            else:
                self.publish_vehicle(conn, vehicle)


publisher = Publisher()
