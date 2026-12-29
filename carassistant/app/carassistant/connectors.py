"""Plugin API: the simple way for integrations and plugins (written by anyone) to dock on.

A connector is any program that can send an HTTP request – an add-on, a script on a Raspberry Pi in the car, a Home Assistant
automation, a cloud bridge. It authenticates with a token (created under *Integrations → Connections*) and pushes values with
``POST /api/v1/vehicles/<id>/data``. Car Assistant stores them exactly like its own readings. No third-party code runs inside Car Assistant.
See docs/api.md.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
import sqlite3
from datetime import UTC, datetime, timedelta

from . import battery12, db, diag, messages, redact, status, summary, tripnames
from . import vin as vin_info

log = logging.getLogger(__name__)

PREFIX = "ca_"
MAX_ODOMETER_KM = 2_000_000


def channel_parts(name: str) -> tuple[str, str]:
    """``doors.trunk`` -> ``("doors", "trunk")``: the field of the Plugin API and the one part of it ("" = the whole). A name of ``car.diag`` is one field."""
    if name.startswith("car.diag."):
        return name, ""
    field, _dot, part = name.partition(".")
    return field, part


CLOSURE_NAME = re.compile(r"[a-z][a-z0-9_]{0,31}")
MAX_CLOSURES = 16  # per object (doors / windows)


class ApiError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


LAST_USED_EVERY = 30  # seconds


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def create_token(conn: sqlite3.Connection, name: str, vehicle_id: int | None) -> str:
    name = " ".join((name or "").split())[:40]
    if not name:
        raise ApiError("name_required", "A name is required.")
    token = PREFIX + secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO api_tokens(name, token_hash, vehicle_id, created_at) VALUES(?,?,?,?)", (name, _hash(token), vehicle_id, _now())
    )
    return token


TOKEN_FORMAT = re.compile(PREFIX + r"[A-Za-z0-9_-]{30,80}")


def adopt_token(conn: sqlite3.Connection, name: str, vehicle_id: int | None, token: str) -> None:
    """Take over a token that already exists on a device (its file was made earlier): the app stores only its fingerprint, as for a new one.
    It must have the shape of the app's tokens and may not be used anywhere else. ApiError ``token_format`` / ``token_taken``."""
    if not TOKEN_FORMAT.fullmatch(token or ""):
        raise ApiError("token_format", "That is not a token of Car Assistant.")
    if conn.execute("SELECT 1 FROM api_tokens WHERE token_hash = ?", (_hash(token),)).fetchone():
        raise ApiError("token_taken", "This token is already in use.")
    name = " ".join((name or "").split())[:40] or "plugin"
    conn.execute(
        "INSERT INTO api_tokens(name, token_hash, vehicle_id, created_at) VALUES(?,?,?,?)", (name, _hash(token), vehicle_id, _now())
    )


def fingerprint(conn: sqlite3.Connection, token_id: int | None) -> str:
    """A short mark of a stored token (the start of its fingerprint) to tell tokens apart; the token itself is never known here."""
    row = conn.execute("SELECT token_hash FROM api_tokens WHERE id = ?", (token_id,)).fetchone() if token_id else None
    return row["token_hash"][:8] if row else ""


def token_matches(conn: sqlite3.Connection, token_id: int | None, candidate: str) -> bool:
    """Is ``candidate`` the token with this id? Compared by fingerprint (the token itself is never stored), in constant time."""
    import hmac

    row = conn.execute("SELECT token_hash FROM api_tokens WHERE id = ?", (token_id,)).fetchone() if token_id else None
    return bool(row) and bool(candidate) and hmac.compare_digest(row["token_hash"], _hash(candidate))


def remember(conn: sqlite3.Connection, token_id: int | None, token: str | None) -> bool:
    """Keep an ENCRYPTED copy of a plugin's token (always on; only a token that really is the one of ``token_id``). The copy lets the set-up
    guide offer the token again and goes into the backups; it is never part of a log or a page except that guide for an administrator."""
    if not token_id or not token or not token_matches(conn, token_id, token):
        return False
    from . import vault

    conn.execute("UPDATE api_tokens SET token_enc = ? WHERE id = ?", (vault.encrypt(token), token_id))
    return True


def remembered(conn: sqlite3.Connection, token_id: int | None) -> str:
    """The kept token of ``token_id`` ('' when none, or when the copy does not fit the token any more)."""
    if not token_id:
        return ""
    row = conn.execute("SELECT token_enc FROM api_tokens WHERE id = ?", (token_id,)).fetchone()
    if not row or not row["token_enc"]:
        return ""
    from . import vault

    try:
        token = vault.decrypt(row["token_enc"]) or ""
    except Exception:
        return ""
    return token if token_matches(conn, token_id, token) else ""


def reseal(conn: sqlite3.Connection) -> None:
    """After a restore: a kept token that came in readable (backups carry them so they work on another system) is encrypted with this system's key."""
    from . import vault

    for row in conn.execute(
        "SELECT id, token_enc FROM api_tokens WHERE token_enc IS NOT NULL AND token_enc NOT LIKE ?", (vault.PREFIX + "%",)
    ).fetchall():
        conn.execute("UPDATE api_tokens SET token_enc = ? WHERE id = ?", (vault.encrypt(row["token_enc"]), row["id"]))


def has_live_source(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """True when this vehicle gets (or can get) live values: it already has some, or a connector token."""
    return (
        conn.execute("SELECT 1 FROM live WHERE vehicle_id = ? LIMIT 1", (vehicle_id,)).fetchone() is not None
        or conn.execute("SELECT 1 FROM api_tokens WHERE vehicle_id = ? LIMIT 1", (vehicle_id,)).fetchone() is not None
    )


def delete_token(conn: sqlite3.Connection, token_id: int) -> None:
    conn.execute("DELETE FROM api_tokens WHERE id = ?", (token_id,))
    for row in conn.execute(
        "SELECT key FROM settings WHERE key LIKE 'batchseq.%'"
    ).fetchall():  # its count of batches: a new token starts anew
        if row["key"].split(".")[2:3] == [str(token_id)]:
            conn.execute("DELETE FROM settings WHERE key = ?", (row["key"],))


def verify(conn: sqlite3.Connection, token: str | None) -> sqlite3.Row | None:
    if not token or not token.startswith(PREFIX) or len(token) > 100:
        return None
    row = conn.execute(
        "SELECT t.id, t.name, t.vehicle_id, t.last_used FROM api_tokens t WHERE t.token_hash = ? "
        "AND NOT EXISTS (SELECT 1 FROM vehicle_addons a WHERE a.token_id = t.id AND a.active = 0)",  # a switched-off plugin is refused
        (_hash(token),),
    ).fetchone()
    # (not on every call: a write takes the one write lock of the database, and a connected car calls several times a second)
    due = (datetime.now(UTC) - timedelta(seconds=LAST_USED_EVERY)).isoformat(timespec="seconds")
    if row and not due <= (row["last_used"] or "") <= _now():  # (a time in the future - the clock was wrong - is renewed too)
        conn.execute("UPDATE api_tokens SET last_used = ? WHERE id = ?", (_now(), row["id"]))
    return row


def _num(data: dict, key: str, low: float, high: float) -> float | None:
    if key not in data or data[key] is None:
        return None
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ApiError("invalid_value", f"'{key}' must be a number between {low:g} and {high:g}.", 422)
    return float(value)


def _text(data: dict, key: str, limit: int, words: tuple[str, ...] | None) -> str | None:
    """A short text of the body: control characters and double blanks are dropped, the length is limited; with ``words`` only those are allowed.
    None = not sent; an empty text is a text (it empties the value)."""
    if key not in data or data[key] is None:
        return None
    value = data[key]
    if not isinstance(value, str):
        raise ApiError("invalid_value", f"'{key}' must be text.", 422)
    value = " ".join(word for word in ("".join(c for c in w if c.isprintable()) for w in value.split()) if word)
    if len(value) > limit:
        raise ApiError("invalid_value", f"'{key}' may be at most {limit} characters long.", 422)
    if words is not None and value not in words:
        raise ApiError("invalid_value", f"'{key}' must be one of: {', '.join(words)}.", 422)
    return value


ENERGY_KEYS = ("fuel_level", "battery_pct", "fuel_amount", "range_km")  # readings that tell how full the tank or battery is
WATCHED = (
    "fuel_level",
    "charging",
    "battery_pct",
    "charge_power_kw",
    "charge_session_kwh",
    "dpf_regen_km_since",  # (goes back when the soot filter was burnt clean: soot.note_regen)
)  # readings whose change can mean a refuel, a charging session or a regeneration (or tells how long and how much it went on)


def _in_calendar(stamp: datetime) -> datetime:
    """The very first and last days of the calendar (a plugin's "zero time") can neither be shown in the local zone nor counted from: held just inside."""
    return min(max(stamp, datetime(2, 1, 1, tzinfo=UTC)), datetime(9998, 12, 31, tzinfo=UTC))


def _parse_moment(value) -> datetime | None:
    """A point in time as a UTC datetime (ISO text with or without a zone - UTC then -, a datetime or seconds since 1970); None when unreadable or empty."""
    if value in (None, ""):
        return None
    try:
        if isinstance(value, datetime):
            stamp = value
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            stamp = datetime.fromtimestamp(float(value), UTC)
        else:
            stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        return _in_calendar(stamp.astimezone(UTC))  # (year 1 or 9999 with an offset can leave the calendar: unreadable, too)
    except (ValueError, OverflowError, OSError):
        return None


def moment(value) -> str | None:
    """A point in time given as an ISO text (``2026-11-20T08:15:00Z``, with or without a zone: UTC then), a datetime or seconds since 1970 ->
    the stored form (UTC, whole seconds). Nothing in the future; None when it cannot be read or is empty."""
    stamp = _parse_moment(value)
    return None if stamp is None else min(stamp, datetime.now(UTC)).isoformat(timespec="seconds")


HISTORY_MAX_AGE = timedelta(
    days=3
)  # resent entries (``history`` of a batch) older than this are ignored (24 hours until 0.8.15; feature ``history-3d``)
HISTORY_FUTURE_SLACK = timedelta(minutes=5)  # a time further ahead than this is a wrong clock: the entry counts as arrived now
MAX_HISTORY = 500  # entries per batch


def history_time(value, now: datetime | None = None) -> tuple[str | None, str]:
    """The time of a resent entry -> ``(stored form, verdict)``: ``ok``, ``clamped`` (more than five minutes ahead: taken as ``now``), ``old`` (older than 3 days)
    or ``bad`` (cannot be read). A time up to five minutes ahead is taken as ``now`` without comment (a clock that runs a little fast)."""
    now = now or datetime.now(UTC)
    stamp = _parse_moment(value)
    if stamp is None:
        return None, "bad"
    if stamp > now:
        return now.isoformat(timespec="seconds"), ("clamped" if stamp - now > HISTORY_FUTURE_SLACK else "ok")
    if now - stamp > HISTORY_MAX_AGE:
        return None, "old"
    return stamp.isoformat(timespec="seconds"), "ok"


def _apart(was: str, lat: float, lon: float) -> bool:
    """Another spot than the stored ``"lat,lon"`` (about 200 m)."""
    old_lat, _, old_lon = was.partition(",")
    return abs(float(old_lat) - lat) > 0.002 or abs(float(old_lon) - lon) > 0.002


def _close_in_time(at: str | None, stored: str) -> bool:
    """A name measured long before or after the position does not belong to that spot."""
    if at is None:
        return True
    gap = datetime.fromisoformat(at.replace("Z", "+00:00")) - datetime.fromisoformat(stored.replace("Z", "+00:00"))
    return abs(gap.total_seconds()) <= 900


def _store(conn: sqlite3.Connection, vehicle_id: int, key: str, value: str, at: str | None = None) -> bool:
    """Keep one live value. The time kept with it is WHEN THE CAR REPORTED it: ``at`` when the sender knows it (``measured_at``, or the time Home
    Assistant gives), otherwise the arrival - but a value that is exactly the one already stored is no news (a plugin that sends its remembered
    values again after a restart of the app does not make the car look as if it had just reported), and a time never goes backwards. Returns False when
    the value was NOT kept because the one stored is newer."""
    row = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
    before = row["value"] if row else None
    if at is not None and row and row["updated"] and at < row["updated"]:
        if key in battery12.COLUMNS:  # (too old to be "now", still a reading of its day)
            battery12.note(conn, vehicle_id, key, value, at)
        return False  # a measurement older than the one we have (a slow plugin, a second source of the same field): the newer value stays
    drove = bool(  # "off" again, and a trip was driven since it was last said: this is a new stop, not the old one
        key == "ignition"
        and value == "off"
        and row
        and row["updated"]
        and conn.execute(
            "SELECT 1 FROM vehicle_track WHERE vehicle_id = ? AND trip_id > 0 AND ts > ? LIMIT 1",
            (vehicle_id, (datetime.fromisoformat(row["updated"]) + timedelta(minutes=5)).isoformat(timespec="seconds")),
        ).fetchone()
    )
    if row and row["value"] == value and at is None and not drove:
        stamp = row["updated"]
    else:
        stamp = at or _now()
        if row and row["updated"] and stamp < row["updated"]:
            stamp = row["updated"]
    conn.execute(
        "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?) "
        "ON CONFLICT(vehicle_id, key) DO UPDATE SET value = excluded.value, updated = excluded.updated",
        (vehicle_id, key, value, stamp),
    )
    if key == "alarm_state":
        if value != "triggered":
            conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = 'alarm_since'", (vehicle_id,))
        elif before != "triggered":  # the moment it went off; the reports after it move only the time of ``alarm_state``
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?, 'alarm_since', ?, ?)", (vehicle_id, stamp, stamp)
            )
    if key in battery12.COLUMNS:  # the history of the 12 V battery: the lowest reading of each day
        battery12.note(conn, vehicle_id, key, value, at or _now())  # (a steady value said again is a reading of TODAY)
    if key == "driver":  # the positions of a drive keep who was said at their time (tripnames)
        tripnames.note_driver(conn, vehicle_id, value, stamp)
    if key in WATCHED:
        _watch(conn, vehicle_id, key, before, value, at)  # (only a time the sender MEASURED; an arrival is dated by the detector itself)
    if key in ENERGY_KEYS and value != before:
        from . import notify

        notify.energy_changed(vehicle_id)  # the low tank / battery message does not wait for the regular check
    if key == "alarm_state" and value != before:
        from . import notify

        notify.alarm_changed()  # the alarm message does not wait for the regular check
    return True


OLDER = "ignored (older than the stored value)"  # the answer for a value that was measured before the different one that is stored


def _answer_of(conn: sqlite3.Connection, vehicle_id: int, key: str, value: str, kept: bool) -> str:
    """What the answer says about a value ``_store`` was given. Not kept means a newer measurement is there - no loss when it says the very same."""
    if kept:
        return "stored"
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
    return "stored" if row["value"] == value else OLDER


def _store_group(
    conn: sqlite3.Connection, vehicle_id: int, key: str, merged: dict, sent: dict, at: str | None, adds: bool = True
) -> tuple[str, set[str] | None]:
    """``_store`` for an object (tyres, doors, windows, lights, warnings): ``merged`` = what is stored with the names ``sent`` put in. The object has ONE time,
    that of its newest report. A delivery that was measured before it loses against the names that are stored, but a name that is not stored yet cannot replace
    anything: it is added, and the time stays. Not added: a message that went after this delivery was measured, and nothing at all with ``adds`` = False (a
    resent backlog - it runs oldest first, so the oldest state of a name would stay, and a message that is gone would be back).
    Returns ``(the answer, None = stored as a whole, else the names added)``."""
    if _store(conn, vehicle_id, key, json.dumps(merged, sort_keys=True), at):
        return "stored", None
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
    held = {"tyre_pressure_bar": status.parse_numbers, "warnings": status.parse_warnings}.get(key, status.parse_flags)(row["value"])
    new = [name for name in merged if name not in held] if adds else []
    if new and key == "warnings":
        rows = conn.execute("SELECT code FROM vehicle_messages WHERE vehicle_id = ? AND cleared_at >= ?", (vehicle_id, at))
        gone = {r["code"] for r in rows}
        new = [name for name in new if name not in gone]
    new = new[: max(0, (MAX_WARNINGS if key == "warnings" else MAX_CLOSURES) - len(held))]
    if new:
        conn.execute(
            "UPDATE live SET value = ? WHERE vehicle_id = ? AND key = ?",
            (json.dumps({**held, **{name: merged[name] for name in new}}, sort_keys=True), vehicle_id, key),
        )
    lost = any(held.get(name) != merged.get(name) for name in sent if name not in new)
    return (OLDER if lost and not new else "stored"), set(new)


def _watch(conn: sqlite3.Connection, vehicle_id: int, key: str, before, after, at: str | None = None) -> None:
    """A watched reading was stored: a tank that jumped is a refuel, a battery that starts / stops charging is a charging session. The person is
    told at once when something was noticed. Noticing must never break storing the reading."""
    from . import charge_detect, notify, refuel_detect, soot

    try:
        if key == "dpf_regen_km_since":
            hours = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'dpf_regen_h_since'", (vehicle_id,)).fetchone()
            soot.note_regen(
                conn, vehicle_id, before, after, hours["value"] if hours else None
            )  # (the hours are stored after the km: still the old ones)
            noticed = False
        elif key == "fuel_level":
            noticed = before is not None and refuel_detect.level_changed(conn, vehicle_id, before, after, at)
        else:
            noticed = charge_detect.seen(conn, vehicle_id, key, before, after, at)
        if noticed:
            notify.event_now()
    except Exception:
        log.exception("Refuel / charging detection failed")


# plain numbers: api key -> (live key, low, high)
NUMBERS = {
    "fuel_level_pct": ("fuel_level", 0, 100),
    "range_km": ("range_km", 0, 3000),
    "speed_kmh": ("speed_kmh", 0, 450),
    "outside_temp_c": ("outside_temp_c", -60, 70),
    "battery_12v_v": ("battery_12v_v", 0, 30),
    "battery_12v_pct": ("battery_12v_pct", 0, 100),  # state of charge of the 12 V battery (battery12.py)
    "battery_pct": ("battery_pct", 0, 100),  # high-voltage battery of an electric / hybrid vehicle
    "charge_power_kw": ("charge_power_kw", 0, 1000),
    "charge_limit_pct": ("charge_limit_pct", 0, 100),
    "charge_minutes_left": ("charge_minutes_left", 0, 5000),
    "coolant_temp_c": ("coolant_temp_c", -40, 200),
    "oil_temp_c": ("oil_temp_c", -40, 200),
    # engine, gearbox and exhaust (all optional: values a plugin reads at the car; a gear below zero is reverse, zero is neutral)
    "gearbox_oil_temp_c": ("gearbox_oil_temp_c", -40, 200),
    "clutch_temp_c": ("clutch_temp_c", -40, 600),
    "gear": ("gear", -1, 20),
    "engine_rpm": ("engine_rpm", 0, 20000),
    "boost_bar": ("boost_bar", -1, 10),
    "rail_pressure_bar": ("rail_pressure_bar", 0, 4000),
    "air_mass_g_s": ("air_mass_g_s", 0, 2000),
    "exhaust_temp_c": ("exhaust_temp_c", -60, 1300),
    "nox_ppm": ("nox_ppm", 0, 10000),
    "cabin_temp_c": ("cabin_temp_c", -40, 80),
    "target_temp_c": ("target_temp_c", 5, 40),
    "heading_deg": ("heading_deg", 0, 360),
    "consumption_l_100km": ("consumption", 0, 100),  # l/100 km, or kWh/100 km for an electric car
    "consumption_kwh_100km": (
        "consumption_kwh",
        0,
        100,
    ),  # kWh/100 km of the ELECTRIC part of a car with two energies (a plug-in hybrid); its fuel is ``consumption_l_100km``
    "electric_range_km": (
        "electric_range_km",
        0,
        3000,
    ),  # the range on the battery alone (a plug-in hybrid, a range extender); ``range_km`` stays the range the car reports
    "service_due_days": ("service_due_days", -3650, 3650),  # reported by the car; negative = overdue
    "service_due_km": ("service_due_km", -100000, 100000),
    "oil_change_due_days": ("oil_change_due_days", -3650, 3650),  # reported by the car; negative = overdue
    "oil_change_due_km": ("oil_change_due_km", -100000, 100000),
    "fuel_amount": (
        "fuel_amount",
        0,
        1000,
    ),  # litres in the tank (kWh in the battery of an electric car): when the car reports the amount itself
    "adblue_level_pct": ("adblue_level_pct", 0, 100),  # exhaust fluid of a diesel
    "adblue_range_km": ("adblue_range_km", 0, 50000),
    "oil_level_pct": ("oil_level_pct", 0, 100),
    "additive_level_pct": ("additive_level_pct", 0, 100),  # the additive tank of a diesel (for the soot filter), when the car has one
    # the soot filter of a diesel (all optional; the car or the plugin reports them as they are, the limits are the person's own - see the soot filter widget)
    "dpf_soot_g": ("dpf_soot_g", 0, 500),  # the soot in the filter, measured, in grams
    "dpf_regen_km_since": ("dpf_regen_km_since", 0, 100000),  # kilometres since the last regeneration (the filter burnt clean)
    "dpf_regen_h_since": ("dpf_regen_h_since", 0, 100000),  # hours since the last regeneration
    "dpf_regen_aborted": ("dpf_regen_aborted", 0, 1000000),  # how many regenerations were interrupted (a short trip ended them)
    # more of the soot filter: temperatures and the pressure difference across it, the fuel burnt since it was last cleaned
    "dpf_temp_before_c": ("dpf_temp_before_c", -60, 1300),
    "dpf_temp_after_c": ("dpf_temp_after_c", -60, 1300),
    "dpf_pressure_hpa": ("dpf_pressure_hpa", -100, 2000),
    "dpf_regen_l_since": ("dpf_regen_l_since", 0, 10000),
    "oil_ash_g": ("oil_ash_g", 0, 2000),  # the ash of the oil in the filter, in grams: it does not burn, it only grows
    # the limits the CAR itself reports for its filter (optional): when they are there the soot filter tile and page use them instead of the person's own figures
    "dpf_soot_warn_g": ("dpf_soot_warn_g", 0, 500),  # grams of soot from which the car regenerates while driving: the tile turns yellow
    "dpf_soot_max_g": (
        "dpf_soot_max_g",
        0,
        500,
    ),  # grams of soot from which the car asks for a regeneration at the workshop: the tile turns red
    "oil_ash_max_g": ("oil_ash_max_g", 0, 2000),  # the ash, in grams, at which the filter is full of it
    "speed_limit_kmh": ("speed_limit_kmh", 0, 250),  # the limit the car currently reads from signs / navigation
    # what a wallbox knows beyond the power (all optional: a wallbox integration of Home Assistant brings some of them)
    "charge_session_kwh": ("charge_session_kwh", 0, 5000),  # energy of the current (or the last) session, as the wallbox counts it
    "charge_session_minutes": ("charge_session_minutes", 0, 100000),  # how long that session has run
    "charge_voltage_v": ("charge_voltage_v", 0, 1000),
    "charge_current_a": ("charge_current_a", 0, 1000),  # the current that flows (one phase, or the mean of the phases)
    "charge_phases": ("charge_phases", 0, 3),  # phases in use
    "charge_current_limit_a": ("charge_current_limit_a", 0, 1000),  # the limit that is set on the wallbox
    "charge_total_kwh": ("charge_total_kwh", 0, 1e9),  # the counter of the wallbox over its whole life: it only grows
    "charge_temp_c": ("charge_temp_c", -60, 200),  # the temperature of the wallbox
}
BOOLS = (
    "charging",
    "plugged",
    "climate_on",
    "parking_brake",
    "oil_warning",
    "washer_low",
    "brake_pad_warning",
    "coolant_low",
    "brake_fluid_low",
)  # stored as yes / no
CHARGE_STATES = ("unplugged", "plugged", "waiting", "charging", "finished", "fault")  # the words of a wallbox, in one vocabulary
ALARM_STATES = ("armed", "disarmed", "triggered", "off")  # the alarm system of the car: gesichert, ungesichert, alarm, aus
# short texts: api key -> (live key, longest, the only words allowed or None)
TEXTS = {
    "charge_state": ("charge_state", 12, CHARGE_STATES),
    "alarm_state": ("alarm_state", 12, ALARM_STATES),
    "charge_mode": ("charge_mode", 40, None),  # the mode the wallbox is in, in its own word (Solar, Fast, Plan ...)
    "charge_fault": ("charge_fault", 120, None),  # what is wrong, in the wallbox's own words; empty = nothing
    "place": ("place", 120, None),  # the town the car is in, on its own (the car also may send it inside ``position``)
    "street": ("street", 120, None),  # the street (with house number), on its own
    "driver": ("driver", 200, None),  # who is driving, in a name (as long as on a trip, tripnames.MAX_NAME); empty = nobody is named
    # the diagnosis (owner, 2026-12-24): official channels, the same for every plugin - about the plug that reads the car, not about the car (not car data
    # in the widget). Their names hold dots and are ONE field: never split them like ``doors.trunk`` (``channel_parts``)
    "car.diag.state": ("car.diag.state", 40, None),  # the connection to the plug, in a word (connected, closed ...)
    "car.diag.adapter": ("car.diag.adapter", 80, None),
    "car.diag.address": ("car.diag.address", 80, None),
    "car.diag.firmware": ("car.diag.firmware", 40, None),
    "car.diag.protocol": ("car.diag.protocol", 40, None),
    "car.diag.error": ("car.diag.error", 120, None),  # an empty text = nothing is wrong
}
DIAG_CHANNELS = tuple(n for n in TEXTS if n.startswith("car.diag."))
TYRES = ("fl", "fr", "rl", "rr")  # front left, front right, rear left, rear right
KNOWN = {
    "measured_at",
    "odometer_km",
    "vin",
    "position",
    "ignition",
    "doors",
    "windows",
    "lights",
    "locked",
    "warnings",
    "tyre_pressure_bar",
    *BOOLS,
    *NUMBERS,
    *TEXTS,
}
CLOSURE_PARTS = {
    "doors": ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood"),
    "windows": ("front_left", "front_right", "rear_left", "rear_right", "sunroof"),
    "lights": ("low_beam", "high_beam", "hazard", "parking", "fog"),
}  # the names with a label of their own (docs/api.md, "Doors and windows")
CLOSURE_CHANNELS = {f"{group}.{name}" for group, names in CLOSURE_PARTS.items() for name in names}
# a channel for ONE door / window / light: the same field (``doors`` / ``windows`` / ``lights``), but a plugin may take just this name (claims.py) - a plugin offers it by
# ``claims`` / an interface choice; it is no key of a delivery
TYRE_WHEELS = ("fl", "fr", "rl", "rr")
TYRE_CHANNELS = {
    f"tyre_pressure_bar.{w}" for w in TYRE_WHEELS
}  # one tyre, like one door: the same field, a plugin may take just this wheel
CLAIMABLE = KNOWN | CLOSURE_CHANNELS | TYRE_CHANNELS
LOG_LEVELS = ("debug", "info", "warn", "error")
MAX_LOG_LINES = 50  # per request
MAX_LOG_TEXT = 8000  # characters of one log line (was 500: a line is never cut short, a longer text goes into several lines)
MAX_LOG_KEEP = 1000  # the default: lines kept per plugin (a system setting, see log_keep)
LOG_KEEP_CHOICES = (200, 500, 1000, 2000, 5000, 20000)
LOG_DAYS_CHOICES = (1, 7, 30)
DEFAULT_LOG_DAYS = 7
MAX_WARNINGS = 16
MAX_WARNING_TEXT = 120


def _merged_closures(conn: sqlite3.Connection, vehicle_id: int, data: dict, key: str) -> dict[str, bool] | None:
    """Validate ``{"name": true|false|null}`` and merge it into the stored state. Only the names sent change; null removes a name."""
    update = data.get(key)
    if update is None:
        return None
    if not isinstance(update, dict):
        raise ApiError("invalid_value", f"'{key}' must be an object like {{\"front_left\": true}} (true = open, false = closed).", 422)
    for name, state in update.items():
        if not CLOSURE_NAME.fullmatch(name):
            raise ApiError(
                "invalid_value",
                f"'{key}': the name '{name}' must be lower-case letters, digits and _ (up to 32, starting with a letter).",
                422,
            )
        if state is not None and not isinstance(state, bool):
            raise ApiError("invalid_value", f"'{key}.{name}' must be true (open), false (closed) or null (remove).", 422)
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key)).fetchone()
    merged = status.parse_flags(row["value"] if row else None)
    for name, state in update.items():
        if state is None:
            merged.pop(name, None)
        else:
            merged[name] = state
    if len(merged) > MAX_CLOSURES:
        raise ApiError("invalid_value", f"'{key}' may hold at most {MAX_CLOSURES} names.", 422)
    return merged


WARNING_KEYS = ("text", "status", "count", "first", "odometer_km", "priority")


def _warning_value(code: str, value) -> tuple[str | None, dict]:
    """One entry of ``warnings``: a text (``null`` removes the code) or an object ``{"text": ..., "status": ..., "count": ..., "first": ..., "odometer_km": ...,
    "priority": ...}`` - the text and what the car says about the message (the fault memory of a diagnostic tool). Returns the text and the rest."""
    if value is None or isinstance(value, str):
        if value is not None and not value.strip():
            raise ApiError("invalid_value", f"'warnings.{code}' must be a text, an object or null (remove).", 422)
        return value, {}
    if not isinstance(value, dict):
        raise ApiError("invalid_value", f"'warnings.{code}' must be a text, an object or null (remove).", 422)
    unknown = sorted(set(value) - set(WARNING_KEYS))
    if unknown:
        raise ApiError("invalid_value", f"'warnings.{code}' knows {', '.join(WARNING_KEYS)} - not {', '.join(unknown)}.", 422)
    text = value.get("text")
    if not (isinstance(text, str) and text.strip()):
        raise ApiError("invalid_value", f"'warnings.{code}.text' must be a text.", 422)
    detail: dict = {}
    if value.get("status") is not None:
        status_name = messages.ALIASES.get(str(value["status"]).lower())
        if status_name is None:
            raise ApiError("invalid_value", f"'warnings.{code}.status' must be one of {', '.join(sorted(messages.ALIASES))}.", 422)
        detail["status"] = status_name
    count = value.get("count")
    if count is not None:
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 99999:
            raise ApiError("invalid_value", f"'warnings.{code}.count' must be a whole number from 1 to 99999.", 422)
        detail["count"] = count
    if value.get("first") not in (None, ""):
        first = moment(value["first"])
        if first is None:
            raise ApiError("invalid_value", f"'warnings.{code}.first' must be a time like 2026-11-20T08:15:00Z.", 422)
        detail["first"] = first
    km = value.get("odometer_km")
    if km is not None:
        if isinstance(km, bool) or not isinstance(km, int | float) or not 0 <= km <= MAX_ODOMETER_KM:
            raise ApiError("invalid_value", f"'warnings.{code}.odometer_km' must be a number of kilometres.", 422)
        detail["odometer_km"] = round(km)
    priority = value.get("priority")
    if priority is not None:
        if isinstance(priority, bool) or priority not in (1, 2, 3):
            raise ApiError("invalid_value", f"'warnings.{code}.priority' must be 1, 2 or 3.", 422)
        detail["priority"] = priority
    return text, detail


def _merged_warnings(conn: sqlite3.Connection, vehicle_id: int, data: dict) -> tuple[dict[str, str], dict[str, dict]] | None:
    """Validate ``{"code": "text" | {...} | null}`` and merge it into the stored messages. Only the codes sent change; null removes a code. Returns the messages that
    are there now and what the plugin said about the codes it sent."""
    update = data.get("warnings")
    if update is None:
        return None
    if not isinstance(update, dict):
        raise ApiError(
            "invalid_value", '\'warnings\' must be an object like {"tyre_pressure": "Tyre pressure low"} (null removes a code).', 422
        )
    entries: dict[str, tuple[str | None, dict]] = {}
    for code, value in update.items():
        if not CLOSURE_NAME.fullmatch(code):
            raise ApiError(
                "invalid_value",
                f"'warnings': the code '{code}' must be lower-case letters, digits and _ (up to 32, starting with a letter).",
                422,
            )
        entries[code] = _warning_value(code, value)
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'warnings'", (vehicle_id,)).fetchone()
    merged = status.parse_warnings(row["value"] if row else None)
    details: dict[str, dict] = {}
    for code, (text, detail) in entries.items():
        if text is None:
            merged.pop(code, None)
        else:
            merged[code] = " ".join(text.split())[:MAX_WARNING_TEXT]
            if detail:
                details[code] = detail
    if len(merged) > MAX_WARNINGS:
        raise ApiError("invalid_value", f"'warnings' may hold at most {MAX_WARNINGS} codes.", 422)
    return merged, details


def _merged_tyres(conn: sqlite3.Connection, vehicle_id: int, data: dict) -> dict[str, float] | None:
    """Validate ``{"fl": 2.4, "fr": 2.4, "rl": null, ...}`` (bar) and merge it into the stored pressures; null removes a wheel."""
    update = data.get("tyre_pressure_bar")
    if update is None:
        return None
    if not isinstance(update, dict) or set(update) - set(TYRES):
        raise ApiError("invalid_value", "'tyre_pressure_bar' must be an object with the keys fl, fr, rl, rr (bar, or null).", 422)
    for wheel, value in update.items():
        if value is not None and (isinstance(value, bool) or not isinstance(value, int | float) or not 0 <= value <= 8):
            raise ApiError("invalid_value", f"'tyre_pressure_bar.{wheel}' must be a number from 0 to 8 (bar) or null.", 422)
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'tyre_pressure_bar'", (vehicle_id,)).fetchone()
    merged = status.parse_numbers(row["value"] if row else None)
    for wheel, value in update.items():
        if value is None:
            merged.pop(wheel, None)
        else:
            merged[wheel] = round(float(value), 2)
    return merged


# ---- the one way towards the vehicle: switches the dashboard sets and the vehicle reads (first one: debug)


DEBUG_DAYS = (1, 3, 7)  # how long the log switch of a plugin stays on
DEBUG_DEFAULT_DAYS = 1


def plugin_debug_state(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None) -> tuple[int, datetime] | None:
    """The log switch of ONE plugin: ``(days, until)`` while it is on, ``None`` when it is off or its time has run out. It is stored as
    ``<days>|<until>``; the older form ``1`` (no end) counts as off - nothing stays on for ever."""
    if not addon_id:
        return None
    raw = db.get_setting(conn, f"debug.{vehicle_id}.{addon_id}", "")
    days, _sep, until = raw.partition("|")
    try:
        end = datetime.fromisoformat(until)
    except ValueError:
        return None
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    return (int(days), end) if days.isdigit() and end > datetime.now(UTC) else None


def plugin_debug(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None) -> bool:
    """Is the log switch of this plugin on - and has its time not run out yet?"""
    return plugin_debug_state(conn, vehicle_id, addon_id) is not None


def set_plugin_debug(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, on: bool, days: int = DEBUG_DEFAULT_DAYS) -> None:
    """Switch the log of one plugin on for ``days`` days from NOW (1, 3 or 7; changing the time starts it again) or off."""
    days = days if days in DEBUG_DAYS else DEBUG_DEFAULT_DAYS
    until = (datetime.now(UTC) + timedelta(days=days)).isoformat(timespec="seconds")
    db.set_setting(conn, f"debug.{vehicle_id}.{addon_id}", f"{days}|{until}" if on else None)


def expire_debug(conn: sqlite3.Connection) -> None:
    """Forget the log switches whose time has run out (they are off already; this only tidies the settings)."""
    for row in conn.execute("SELECT key, value FROM settings WHERE key LIKE 'debug.%.%'").fetchall():
        vehicle_id, _dot, addon_id = row["key"].removeprefix("debug.").partition(".")
        if vehicle_id.isdigit() and addon_id and plugin_debug_state(conn, int(vehicle_id), addon_id) is None:
            db.set_setting(conn, row["key"], None)


def debug_enabled(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None = None) -> bool:
    """Debug is on for the whole car (page *Debug & log*) or for this one plugin (its own button)."""
    return db.get_setting(conn, f"debug.{vehicle_id}", "") == "1" or plugin_debug(conn, vehicle_id, addon_id)


def set_debug(conn: sqlite3.Connection, vehicle_id: int, on: bool) -> None:
    db.set_setting(conn, f"debug.{vehicle_id}", "1" if on else None)


INTERVALS = (30, 60, 120, 180, 300)  # seconds the plugin is asked to wait between reports
DEFAULT_INTERVAL = 120


def interval_s(conn: sqlite3.Connection, vehicle_id: int) -> int:
    raw = db.get_setting(conn, f"interval.{vehicle_id}", "")
    return int(raw) if raw.isdigit() and int(raw) in INTERVALS else DEFAULT_INTERVAL


def set_interval(conn: sqlite3.Connection, vehicle_id: int, seconds: int) -> None:
    if seconds in INTERVALS:  # anything else is ignored
        db.set_setting(conn, f"interval.{vehicle_id}", str(seconds) if seconds != DEFAULT_INTERVAL else None)


def control(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None = None) -> dict:
    """What the dashboard asks the vehicle (plugin) to do. The plugin reads it; it never writes it. ``debug`` is on when it is on for the car
    or for the plugin that asks."""
    return {"debug": debug_enabled(conn, vehicle_id, addon_id), "interval_s": interval_s(conn, vehicle_id)}


def ingest_logs(conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str, token_id: int | None = None) -> int:
    """Store debug lines sent by the vehicle. Refused while debug is off for this vehicle (nothing is kept)."""
    debug = debug_enabled(conn, vehicle_id, addon_for_token(conn, token_id))
    lines = data.get("lines") if isinstance(data, dict) else None
    if not isinstance(lines, list) or not 0 < len(lines) <= MAX_LOG_LINES:
        if not debug:
            raise ApiError("debug_off", "Debug is off for this vehicle. Do not send log lines; read /control to see the switch.", 409)
        raise ApiError("invalid_value", f"'lines' must be a list of 1 to {MAX_LOG_LINES} items.", 422)
    if not debug:  # a line of ``"kind": "traffic"`` (what goes back and forth) is kept at any time, every other one only while debug is on
        lines = [x for x in lines if isinstance(x, dict) and x.get("kind") == "traffic"]
        if not lines:
            raise ApiError(
                "debug_off",
                'Debug is off for this vehicle. Only lines with "kind": "traffic" are kept now; read /control to see the switch.',
                409,
            )
    rows = []
    for item in lines:
        if isinstance(item, str):
            item = {"message": item}
        if not isinstance(item, dict) or not isinstance(item.get("message"), str) or not item["message"].strip():
            raise ApiError("invalid_value", "Every line needs a 'message' text (optional: 'level', 'ts').", 422)
        level = item.get("level", "info")
        if level not in LOG_LEVELS:
            raise ApiError("invalid_value", f"'level' must be one of {', '.join(LOG_LEVELS)}.", 422)
        ts = item.get("ts")
        ts = ts[:32] if isinstance(ts, str) and ts else _now()
        if ts.strip()[:4] in ("0001", "9999"):  # (the log page shows it in the local zone, which has no room there: the time it arrived)
            ts = _now()
        rows.append((ts, level, source[:40], item["message"][:MAX_LOG_TEXT]))
    write_logs(conn, vehicle_id, addon_for_token(conn, token_id), rows)
    return len(rows)


MAX_EVENTS = 200  # per request
MAX_EVENTS_KEEP = 2000  # per vehicle
EVENT_TYPE = re.compile(r"[a-z][a-z0-9_.]{0,39}")
MAX_TRACK_POINTS = 500  # per request
MAX_TRACK_KEEP = 50_000  # per vehicle
SIGNAL_NAME = re.compile(r"[a-z][a-z0-9_.]{0,63}")
MAX_SIGNALS = 300  # per vehicle
MAX_SIGNAL_TEXT = 2000


def _iso(ts: object) -> str:
    """A point's time as UTC ISO text; anything unreadable raises."""
    if not isinstance(ts, str):
        raise ValueError
    when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    try:
        return _in_calendar((when if when.tzinfo else when.replace(tzinfo=UTC)).astimezone(UTC)).isoformat(timespec="seconds")
    except OverflowError as exc:  # (year 1 or 9999 with an offset: outside the calendar)
        raise ValueError from exc


def ingest_track(
    conn: sqlite3.Connection, vehicle_id: int, data: dict, src: str | None = None, dedupe: bool = False, caller: int | None = None
) -> int:
    """Store positions of a drive: ``{"points": [{"ts", "lat", "lon", "speed_kmh"}]}`` (``ts`` optional = now). The newest point also
    becomes the car's current position and speed. ``src``: who delivers them (``deliverer`` - plugin and version); every point keeps it, and a trip
    made from the points says it. ``dedupe`` (a resend, see the batch): a point with a time of its own that is already stored (same time and place) is not stored again.
    ``caller`` = the install that sends: a current position or speed that ANOTHER plugin has taken (claims.py) is left as it is; the points are kept."""
    points = data.get("points") if isinstance(data, dict) else None
    if not isinstance(points, list) or not 0 < len(points) <= MAX_TRACK_POINTS:
        raise ApiError("invalid_value", f"'points' must be a list of 1 to {MAX_TRACK_POINTS} items.", 422)
    rows, timed = [], []
    for item in points:
        if not isinstance(item, dict):
            raise ApiError("invalid_value", "Every point is an object with lat and lon.", 422)
        lat, lon, speed = _num(item, "lat", -90, 90), _num(item, "lon", -180, 180), _num(item, "speed_kmh", 0, 450)
        if lat is None or lon is None:
            raise ApiError("invalid_value", "Every point needs lat and lon.", 422)
        try:
            ts = (
                min(_iso(item["ts"]), _now()) if item.get("ts") is not None else _now()
            )  # (a clock that is ahead: taken as now, never frozen in the future)
        except ValueError as exc:
            raise ApiError("invalid_value", "'ts' must be an ISO time like 2026-11-15T08:30:00Z.", 422) from exc
        rows.append((vehicle_id, ts, round(lat, 6), round(lon, 6), speed))
        timed.append(item.get("ts") is not None)
    if len(rows) > 1 and not any(timed):  # without times a resend looks new: the very points stored last are that resend
        last = conn.execute(
            "SELECT lat, lon, speed_kmh FROM vehicle_track WHERE vehicle_id = ? ORDER BY id DESC LIMIT ?", (vehicle_id, len(rows))
        ).fetchall()
        if [tuple(r) for r in reversed(last)] == [tuple(row[2:5]) for row in rows]:
            return 0
    if dedupe:
        seen, fresh = set(), []
        for row, has_time in zip(rows, timed, strict=True):
            key = row[1:4]
            if has_time and (
                key in seen
                or conn.execute("SELECT 1 FROM vehicle_track WHERE vehicle_id = ? AND ts = ? AND lat = ? AND lon = ?", row[:4]).fetchone()
            ):
                continue
            seen.add(key)
            fresh.append(row)
        if not fresh:
            return 0
        rows = fresh
    who = tripnames.drivers_at(conn, vehicle_id, [row[1] for row in rows])
    conn.executemany(
        "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh, src, driver) VALUES(?,?,?,?,?,?,?)",
        [(*row, src[:SRC_MAX] if src else None, name) for row, name in zip(rows, who, strict=True)],
    )
    if (
        conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (vehicle_id,)).fetchone()[0] > MAX_TRACK_KEEP + 500
    ):  # (trimmed in steps: not at every point)
        conn.execute(
            "DELETE FROM vehicle_track WHERE vehicle_id = ? AND id NOT IN (SELECT id FROM vehicle_track WHERE vehicle_id = ? ORDER BY id DESC LIMIT ?)",
            (vehicle_id, vehicle_id, MAX_TRACK_KEEP),
        )
    newest = max(rows, key=lambda r: r[1])
    at = newest[1] if any(timed) else None  # the point's own time, when it has one
    _follow_track(conn, vehicle_id, newest, at, caller)
    from . import trips

    trips.from_track(conn, vehicle_id)  # drives that have ended become trips of the log book
    return len(rows)


def _follow_track(conn: sqlite3.Connection, vehicle_id: int, point: tuple, at: str | None, caller: int | None) -> None:
    """The newest point of a track (a row of ``ingest_track``) as the car's current position and speed, as far as the sender may set them."""
    from . import claims

    values = {"position": f"{point[2]:.6f},{point[3]:.6f}"}
    if point[4] is not None:
        values["speed_kmh"] = f"{point[4]:g}"
    free, taken = claims.guard(conn, vehicle_id, values, caller)
    _note_ignored(conn, vehicle_id, caller, {field: f"ignored (taken by {who})" for field, who in taken.items()})
    if "position" in free:
        was = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
        if _store(conn, vehicle_id, "position", free["position"], at) and was and _apart(was["value"], point[2], point[3]):
            conn.execute(  # the car has moved on: a town or street of before belongs to the old spot
                "DELETE FROM live WHERE vehicle_id = ? AND key IN ('place', 'street') AND updated < ?", (vehicle_id, at or _now())
            )
    if "speed_kmh" in free:
        _store(conn, vehicle_id, "speed_kmh", free["speed_kmh"], at)
    elif (
        point[4] is None and "position" in free and "speed_kmh" in claims.guard(conn, vehicle_id, {"speed_kmh": "0"}, caller)[0]
    ):  # a newer position without a speed: an old speed is not the car's speed any more
        before = (datetime.fromisoformat(point[1]) - timedelta(minutes=5)).isoformat(timespec="seconds")
        conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = 'speed_kmh' AND updated < ?", (vehicle_id, before))


def read_track(conn: sqlite3.Connection, vehicle_id: int, since: str | None, limit: int) -> list[dict]:
    args: list = [vehicle_id]
    where = ""
    if since:
        try:
            args.append(_iso(since))
        except ValueError as exc:
            raise ApiError("invalid_value", "'since' must be an ISO time.", 422) from exc
        where = " AND ts > ?"
    args.append(max(1, min(limit, 1000)))
    rows = conn.execute(
        f"SELECT ts, lat, lon, speed_kmh FROM vehicle_track WHERE vehicle_id = ?{where} ORDER BY ts, id LIMIT ?",
        args,
    ).fetchall()
    return [{"ts": r["ts"], "lat": r["lat"], "lon": r["lon"], "speed_kmh": r["speed_kmh"]} for r in rows]


def ingest_events(conn: sqlite3.Connection, vehicle_id: int, data: dict, dedupe: bool = False) -> int:
    """Events with a time (and maybe a place): ``{"events": [{"type": "speed_sign", "ts", "text", "value", "lat", "lon"}]}``.
    ``dedupe`` (a resend, see the batch): an event with a time of its own that is already stored (same time, type and place) is not stored again."""
    events = data.get("events") if isinstance(data, dict) else None
    if not isinstance(events, list) or not 0 < len(events) <= MAX_EVENTS:
        raise ApiError("invalid_value", f"'events' must be a list of 1 to {MAX_EVENTS} items.", 422)
    rows, timed = [], []
    for item in events:
        if not isinstance(item, dict) or not isinstance(item.get("type"), str) or not EVENT_TYPE.fullmatch(item["type"]):
            raise ApiError("invalid_value", "Every event needs a 'type' (lower-case letters, digits, _ and ., up to 40).", 422)
        text = item.get("text", "")
        if not isinstance(text, str):
            raise ApiError("invalid_value", "'text' must be a text.", 422)
        value = _num(item, "value", -1e9, 1e9)
        lat, lon = _num(item, "lat", -90, 90), _num(item, "lon", -180, 180)
        if (lat is None) != (lon is None):
            raise ApiError("invalid_value", "An event place needs lat and lon together.", 422)
        try:
            ts = _iso(item["ts"]) if item.get("ts") is not None else _now()
        except ValueError as exc:
            raise ApiError("invalid_value", "'ts' must be an ISO time like 2026-11-15T08:30:00Z.", 422) from exc
        rows.append((vehicle_id, ts, item["type"], " ".join(text.split())[:200], value, lat, lon))
        timed.append(item.get("ts") is not None)
    if dedupe:
        seen, fresh = set(), []
        for row, has_time in zip(rows, timed, strict=True):
            key = (row[1], row[2], row[5], row[6])
            if has_time and (
                key in seen
                or conn.execute(
                    "SELECT 1 FROM vehicle_events WHERE vehicle_id = ? AND ts = ? AND type = ? AND lat IS ? AND lon IS ?",
                    (vehicle_id, *key),
                ).fetchone()
            ):
                continue
            seen.add(key)
            fresh.append(row)
        rows = fresh
        if not rows:
            return 0
    conn.executemany("INSERT INTO vehicle_events(vehicle_id, ts, type, text, value, lat, lon) VALUES(?,?,?,?,?,?,?)", rows)
    conn.execute(
        "DELETE FROM vehicle_events WHERE vehicle_id = ? AND id NOT IN (SELECT id FROM vehicle_events WHERE vehicle_id = ? ORDER BY id DESC LIMIT ?)",
        (vehicle_id, vehicle_id, MAX_EVENTS_KEEP),
    )
    return len(rows)


def read_events(conn: sqlite3.Connection, vehicle_id: int, since: str | None, kind: str | None, limit: int) -> list[dict]:
    where, args = "", [vehicle_id]
    if since:
        try:
            args.append(_iso(since))
        except ValueError as exc:
            raise ApiError("invalid_value", "'since' must be an ISO time.", 422) from exc
        where += " AND ts > ?"
    if kind:
        where += " AND type = ?"
        args.append(kind)
    args.append(max(1, min(limit, 1000)))
    rows = conn.execute(
        f"SELECT ts, type, text, value, lat, lon FROM vehicle_events WHERE vehicle_id = ?{where} ORDER BY ts, id LIMIT ?", args
    ).fetchall()
    return [dict(r) for r in rows]


def ingest_trip_summary(conn: sqlite3.Connection, vehicle_id: int, data: dict) -> str:
    """The values of the car's own trip computer for a drive that just ended: ``{"ts", "distance_km", "consumption_l_100km", "consumption_kwh_100km",
    "avg_speed_kmh", "minutes"}`` (all optional but at least one value; the kWh figure is the electric part of a car with two energies). They are given to the trip that ended at ``ts`` (now when missing); when that trip is
    not made yet they wait for it."""
    if not isinstance(data, dict):
        raise ApiError("invalid_body", "The body must be a JSON object.", 422)
    try:
        ts = _iso(data["ts"]) if data.get("ts") is not None else _now()
    except ValueError as exc:
        raise ApiError("invalid_value", "'ts' must be an ISO time like 2026-11-15T08:30:00Z.", 422) from exc
    km = _num(data, "distance_km", 0, 5000)
    cons = _num(data, "consumption_l_100km", 0, 100)
    kwh = _num(data, "consumption_kwh_100km", 0, 100)
    speed = _num(data, "avg_speed_kmh", 0, 400)
    minutes = _num(data, "minutes", 0, 100000)
    if km is None and cons is None and kwh is None and speed is None and minutes is None:
        raise ApiError(
            "invalid_value", "Send at least one of distance_km, consumption_l_100km, consumption_kwh_100km, avg_speed_kmh, minutes.", 422
        )
    conn.execute(
        "INSERT INTO trip_summaries(vehicle_id, ts, distance_km, consumption, consumption_kwh, avg_kmh, minutes) VALUES(?,?,?,?,?,?,?)",
        (vehicle_id, ts, km, cons, kwh, speed, round(minutes) if minutes is not None else None),
    )
    from . import trips

    trips.from_track(conn, vehicle_id)  # a drive that has ended becomes its trip first, then the values are attached
    trips.attach_summaries(conn, vehicle_id)
    return "stored"


def ingest_refuel(conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str) -> str:
    """A refuel the car noticed (the tank jumped): ``{"date", "odometer_km", "amount", "price_total", "full_tank", "energy"}``, all optional. Becomes an
    entry of the fuel log marked with the plugin; an entry already there for that day and mileage is left alone. ``energy`` (``fuel`` or ``electric``) says
    which energy of a car with two it was - a charge of a plug-in hybrid is ``electric`` (the amount is in kWh); without it the first energy."""
    if not isinstance(data, dict):
        raise ApiError("invalid_body", "The body must be a JSON object.", 422)
    wanted = data.get("energy")
    kind = "main"
    if wanted is not None:
        from .energy import electric_kind, tank_kind

        if wanted not in ("fuel", "electric"):
            raise ApiError("invalid_value", '\'energy\' must be "fuel" or "electric".', 422)
        car = conn.execute("SELECT fuel_type, fuel2_type FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        kind = (electric_kind(car) if wanted == "electric" else tank_kind(car)) if car else None
        if kind is None:
            raise ApiError("invalid_value", f"This car has no {'battery' if wanted == 'electric' else 'tank'}.", 422)
    day = data.get("date") or datetime.now(UTC).astimezone().date().isoformat()
    try:
        day = datetime.fromisoformat(str(day)).date().isoformat()
    except ValueError as exc:
        raise ApiError("invalid_value", "'date' must be like 2026-11-15.", 422) from exc
    km = _num(data, "odometer_km", 1, MAX_ODOMETER_KM)
    amount, total = _num(data, "amount", 0.1, 1000), _num(data, "price_total", 0, 100000)
    full = data.get("full_tank", False)
    if not isinstance(full, bool):
        raise ApiError("invalid_value", "'full_tank' must be true or false.", 422)
    km = round(km) if km is not None else None
    same = conn.execute(
        "SELECT odometer_km FROM fuel WHERE vehicle_id = ? AND date = ? AND COALESCE(fuel_kind, 'main') = ?",
        (vehicle_id, day, kind or "main"),
    ).fetchall()
    if any(km is None or r["odometer_km"] is None or abs(r["odometer_km"] - km) <= 5 for r in same):
        return "ignored (an entry for this day and mileage exists)"
    unfinished = amount is None  # the car noticed it but knows no amount: the person completes it, like a refuel noticed by the app
    conn.execute(  # the mark of a reported refuel is in its own columns (the notes are the person's)
        "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_total, full_tank, auto_kind, auto_src, auto_at, auto_open, fuel_kind) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            vehicle_id,
            day,
            km,
            amount,
            total,
            1 if full else 0,
            "charge" if wanted == "electric" else "api",  # (the card of a charge that waits for its figures speaks of a charge)
            source[:60] or None,
            datetime.now(UTC).astimezone().strftime("%Y-%m-%dT%H:%M"),
            1 if unfinished else 0,
            kind,
        ),
    )
    if unfinished:
        try:
            from . import notify

            notify.event_now()
        except Exception:
            log.exception("The refuel could not be announced")
    return "stored"


def _signal_value(name: str, value) -> str | None:
    """The stored text of one signal (``None`` = remove it); a bad name or type raises."""
    if not isinstance(name, str) or not SIGNAL_NAME.fullmatch(name):
        raise ApiError(
            "invalid_value", f"The name '{name}' must be lower-case letters, digits, _ and . (up to 64, starting with a letter).", 422
        )
    if value is None:
        return None
    if isinstance(value, bool | int | float | str):
        return str(value).lower() if isinstance(value, bool) else str(value)[:MAX_SIGNAL_TEXT]
    raise ApiError("invalid_value", f"'{name}' must be a text, number, true/false or null.", 422)


def signal_prefix(addon_id: str | None) -> str | None:
    """The start every own channel (free signal) of a plugin must have: its id with ``-`` written ``_`` + a dot (``my-plugin`` -> ``my_plugin.``)."""
    return f"{addon_id.lower().replace('-', '_')}." if addon_id else None


# the names of the channels as the Plugin API has them, where ONE value is the whole channel (owner, 2026-12-22): a value sent as a free signal with such a
# name is ALSO the channel's value - so a hand entry or a plugin's own mapping "armed" for alarm_state works without going through POST /data. Not the raw
# value of a row of the sender that is not connected to that channel (connectors_web._attach_channels).
CHANNEL_NAMES = frozenset({*NUMBERS, *BOOLS, *TEXTS, "ignition", "locked"}) - {"vin", "measured_at"}


def _is_official_name(name: str) -> bool:
    tail = name.rsplit(".", 1)[-1]
    return (
        name in KNOWN or name.split(".", 1)[0] in KNOWN or (tail != "gear" and tail in KNOWN)
    )  # (also ``plugin.odometer_km``; ``x.gear`` is a plain word)


REFUSE_OFFICIAL_NAMES = False  # TRANSITION (owner's order 2026-12-21): an official-looking free name is still TAKEN and written to the plugin's log; True refuses it (422)


def split_signal_names(
    conn: sqlite3.Connection, vehicle_id: int, names: list[str], channels: frozenset[str] = frozenset()
) -> tuple[list[str], list[str]]:
    """``(taken, refused)``. During the transition nothing is refused: older plugins keep sending (and reading back) names such as ``car.vin`` or
    ``x.speed_kmh``. With ``REFUSE_OFFICIAL_NAMES`` an official-looking name is refused - except one this car already holds - and never the whole delivery:
    only that name is left out. ``channels`` (``CHANNEL_NAMES`` for free signals, nothing for the series of a chart): names that are never refused, because
    such a signal IS the channel."""
    if not REFUSE_OFFICIAL_NAMES:
        return list(names), []
    held = {r["name"] for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))}
    taken, refused = [], []
    for name in names:
        (refused if _is_official_name(name) and name not in held and name not in channels else taken).append(name)
    return taken, refused


def _told_recently(vehicle_id: int, addon_id: str | None, name: str, bucket: str) -> bool:
    mark = (vehicle_id, addon_id, name)
    if _signal_told.get(mark) == bucket:
        return True
    if len(_signal_told) > 4000:
        _signal_told.clear()
    _signal_told[mark] = bucket
    return False


def _row_ids(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> set[str]:
    """The ids of the rows (of the catalogue and own ones) of this plugin's ``items`` settings on this car."""
    from . import rowsio

    found: set[str] = set()
    for row in conn.execute("SELECT manifest, settings FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id)):
        catalogue, own = rowsio.all_ids(json.loads(row["manifest"] or "{}"), json.loads(row["settings"] or "{}"))
        found |= catalogue | own
    return found


def check_signal_names(
    conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None, names: list[str], channels: frozenset[str] = frozenset()
) -> list[str]:
    """The rule for own channels (owner's order 2026-12-20): a name should not equal an official channel, and a plugin's own channel starts with
    ``<plugin-id>.`` (``-`` as ``_``). TRANSITION (2026-12-21): nothing is refused yet; every name that breaks the rule is taken AND written to the plugin's
    log with the reason (an official-looking name: at most every 10 minutes per name, so a car that reports every few seconds does not flood the log; a
    name without the prefix: once a day). ``channels`` (as in ``split_signal_names``): such a name breaks no rule. Returns the names without the prefix."""
    import time
    from datetime import date

    _, refused = split_signal_names(conn, vehicle_id, names, channels)
    if refused:
        raise ApiError("invalid_value", f"'{refused[0]}' is an official channel: send it to POST /data, not as a free signal.", 422)
    rows = _row_ids(conn, vehicle_id, addon_id)  # the raw value of a row is named like the row (the app reads it there): no rule broken
    rows |= channels  # (nor by a signal named exactly like a channel; what the channel does not take, _attach_channels says)
    official = [n for n in names if _is_official_name(n) and n not in rows]
    bucket = str(int(time.time() // 600))
    for name in official:
        if not _told_recently(vehicle_id, addon_id, "official:" + name, bucket):
            app_log(
                conn,
                vehicle_id,
                addon_id,
                "warn",
                "app",
                f"'{name}' is (or contains) an official channel and was taken as a free signal for now. Send it to POST /data instead; such names will be refused in a later API version.",
            )
    prefix = signal_prefix(addon_id)
    if prefix is None:
        return []
    late = sorted(n for n in names if not n.startswith(prefix) and n not in official and n not in rows)
    today = date.today().isoformat()
    for name in late:
        if not _told_recently(vehicle_id, addon_id, name, today):
            app_log(
                conn,
                vehicle_id,
                addon_id,
                "warn",
                "app",
                f"The own channel '{name}' does not start with '{prefix}'. Own channels are named '<plugin id>.<name>'; other names will be refused in a later API version.",
            )
    return late


_signal_told: dict[tuple[int, str | None, str], str] = {}


def forget_own_signals(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> int:
    """A plugin or integration is removed: the own channels it named after itself go with it (their values; there is no other history of them)."""
    prefix = signal_prefix(addon_id)
    if not prefix:
        return 0
    like = prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    conn.execute(
        "DELETE FROM series_samples WHERE vehicle_id = ? AND series LIKE ? ESCAPE '\\'", (vehicle_id, like)
    )  # (the chart series of the same names)
    return conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name LIKE ? ESCAPE '\\'", (vehicle_id, like)).rowcount


def manifest_own_names(manifest: object, addon_id: str | None) -> set[str]:
    """Every own channel a package names in its description (a page's ``signal`` / ``live.signal``, the keys of a chart, a row's value ...): each text in it
    that is a whole channel name starting with ``<plugin id>.``."""
    prefix = signal_prefix(addon_id)
    found: set[str] = set()
    if not prefix:
        return found

    def walk(node: object) -> None:
        if isinstance(node, str):
            if node.startswith(prefix) and re.fullmatch(r"[a-z][a-z0-9_.]{0,63}", node):
                found.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(manifest)
    return found


def forget_dropped_signals(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, old: object, new: object) -> int:
    """An update: the own channels the OLD version named and the NEW one no longer names are removed with their values and chart samples (owner's order
    2026-12-20). A channel the package sends but never named in its description stays - only what it said itself is cleaned up."""
    gone = manifest_own_names(old, addon_id) - manifest_own_names(new, addon_id)
    for name in gone:
        conn.execute("DELETE FROM series_samples WHERE vehicle_id = ? AND series = ?", (vehicle_id, name))
    return sum(conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle_id, name)).rowcount for name in gone)


SIGNAL_SYNONYMS = {
    "clamp15": "ignition",
    "kl15": "ignition",
    "odo_km": "odometer_km",
}  # tails of old free signals that mean an official channel
_YES = ("1", "true", "yes", "on")


def migrate_signals(
    conn: sqlite3.Connection, vehicle_id: int | None = None, count_only: bool = False, parked: frozenset[str] = frozenset()
) -> int:
    """Old free signals that ARE an official channel (their name is one or ends in one: ``power.clamp15``, ``x.battery_12v_v``) are COPIED to that channel
    (owner's order 2026-12-20: attach to the official channel; once at the start, and after a backup is restored). The value keeps its time, so it never
    overwrites a newer one. The free signal STAYS: the plugin that wrote it still sends and reads it (it is cleaned when the plugin is changed). Left alone:
    the VIN, the odometer (it only rises: a wrong figure would stay), texts (their format is the plugin's) and the raw values of rows (``rowsio.parked``;
    ``parked``: more such names, from a backup whose plugins are not there yet). Returns how many signals were copied (``count_only``: how many would be)."""
    from . import addons, rowsio

    where, args = ("WHERE vehicle_id = ?", (vehicle_id,)) if vehicle_id else ("", ())
    done = 0
    raw_of: dict[int, set[str]] = {}
    for row in conn.execute(f"SELECT vehicle_id, name, value, updated FROM vehicle_signals {where}", args).fetchall():
        if row["vehicle_id"] not in raw_of:
            raw_of[row["vehicle_id"]] = set(parked).union(*(rowsio.parked(a) for a in addons.list_for(conn, row["vehicle_id"])))
        if row["name"] in raw_of[row["vehicle_id"]]:
            continue
        tail = row["name"].rsplit(".", 1)[-1]
        channel = SIGNAL_SYNONYMS.get(tail, tail)
        if channel not in KNOWN or channel in ("vin", "odometer_km") or channel in TEXTS:
            continue
        if channel == "gear" and row["name"] != "gear":
            continue  # ("x.gear" is a plain word of its plugin, as in _is_official_name: only the exact name is the channel)
        if not (channel in NUMBERS or channel in BOOLS or channel in ("ignition", "locked")):
            continue  # (an object channel: not a single value: it stays)
        if count_only:
            done += 1
            continue
        try:
            if channel in NUMBERS:
                result = ingest(conn, row["vehicle_id"], {channel: float(row["value"]), "measured_at": row["updated"]}, "migration")
            else:
                result = ingest(
                    conn,
                    row["vehicle_id"],
                    {channel: str(row["value"]).strip().lower() in _YES, "measured_at": row["updated"]},
                    "migration",
                )
        except (ApiError, ValueError, TypeError):
            continue
        if str(result.get(channel, "")).startswith("stored"):
            done += 1
    return done


def ingest_signal_history(conn: sqlite3.Connection, vehicle_id: int, entries: list[tuple[str, str, object]]) -> tuple[int, int]:
    """Resent signal values ``(measured time, name, value)``, oldest first -> ``(kept, older)``. Each is stored with its MEASURED time, and a value only
    replaces the stored one when its time is not older (an old resent value never overwrites a newer one: it is counted in ``older``). No value, no
    removal: ``null`` is refused here."""
    clean = [(at, name, _signal_value(name, value)) for at, name, value in entries]
    if any(v is None for _, _, v in clean):
        raise ApiError("invalid_value", "A resent value must not be null.", 422)
    have = {r["name"] for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))}
    if len(have | {n for _, n, _ in clean}) > MAX_SIGNALS:
        raise ApiError("invalid_value", f"At most {MAX_SIGNALS} signals per vehicle.", 422)
    kept = 0
    for at, name, value in clean:
        kept += _put_signal(conn, vehicle_id, name, value, at, older_loses=True)
    return kept, len(clean) - kept


def _put_signal(conn: sqlite3.Connection, vehicle_id: int, name: str, value: str, at: str, older_loses: bool) -> int:
    """Write one signal with its time; ``older_loses``: a value with a measured time never replaces a newer one. Returns how many rows it changed."""
    sql = (
        "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,?,?) "
        "ON CONFLICT(vehicle_id, name) DO UPDATE SET value = excluded.value, updated = excluded.updated"
    )
    if older_loses:
        sql += " WHERE excluded.updated >= vehicle_signals.updated"
    return conn.execute(sql, (vehicle_id, name, value, at)).rowcount


def drop_traces(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, names: list[str]) -> None:
    """What the app remembers of the removed signals of ONE plugin (the data points, the connection map and its history) goes away with them."""
    from . import linkmap

    conn.executemany(
        "DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = 'signals' AND name = ?",
        [(vehicle_id, addon_id, name[:120]) for name in names],
    )
    linkmap.forget_names(conn, vehicle_id, addon_id, [f"signals.{name}" for name in names])


def ingest_signals(conn: sqlite3.Connection, vehicle_id: int, data: dict, stamp: str | None = None) -> int:
    """Park free, car-specific values: ``{"signals": {"name": value | null}}``. Names are lower-case with ``_`` and ``.``; ``null`` removes one.
    The app only keeps and shows them (Debug page, read back); it does not interpret them - a name that is a channel (``CHANNEL_NAMES``) is stored there
    as well by the caller (connectors_web._attach_channels). ``stamp``: the time of a delivery that has one (a batch): its values carry it and a newer one
    stays; a removal leaves a value that was written after that time (a few minutes of a clock that runs slow aside)."""
    signals = data.get("signals") if isinstance(data, dict) else None
    if not isinstance(signals, dict) or not signals:
        raise ApiError("invalid_value", "'signals' must be an object like {\"my_plugin.boost\": 1.2}.", 422)
    clean: dict[str, str | None] = {name: _signal_value(name, value) for name, value in signals.items()}
    have = {r["name"]: r["updated"] for r in conn.execute("SELECT name, updated FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))}
    until = (datetime.fromisoformat(stamp) + HISTORY_FUTURE_SLACK).isoformat(timespec="seconds") if stamp else None
    gone = {n for n, v in clean.items() if v is None and (until is None or have.get(n, "") <= until)}
    if len((set(have) | {n for n, v in clean.items() if v is not None}) - gone) > MAX_SIGNALS:
        raise ApiError("invalid_value", f"At most {MAX_SIGNALS} signals per vehicle.", 422)
    now = _now()
    for name, value in clean.items():
        if name in gone:
            conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle_id, name))
        elif value is not None:
            _put_signal(conn, vehicle_id, name, value, stamp or now, older_loses=stamp is not None)
    return len(clean)


def read_signals(conn: sqlite3.Connection, vehicle_id: int) -> dict[str, dict]:
    return {
        r["name"]: {"value": r["value"], "updated": r["updated"]}
        for r in conn.execute("SELECT name, value, updated FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name", (vehicle_id,))
    }


def log_keep(conn: sqlite3.Connection, vehicle_id: int | None = None) -> int:
    """How many log lines are kept per plugin of this car (Settings -> Car); the oldest go first. Without a car: what a new one starts with."""
    raw = db.get_setting(conn, f"loglines.{vehicle_id}", "") if vehicle_id is not None else ""
    return int(raw) if raw.isdigit() and int(raw) in LOG_KEEP_CHOICES else MAX_LOG_KEEP


def set_log_keep(conn: sqlite3.Connection, vehicle_id: int, lines: int) -> None:
    if lines in LOG_KEEP_CHOICES:
        db.set_setting(conn, f"loglines.{vehicle_id}", str(lines) if lines != MAX_LOG_KEEP else None)
        trim_all(conn)


def log_days(conn: sqlite3.Connection, vehicle_id: int | None = None) -> int:
    """How long the log lines of this car are kept (Settings -> Car): 1, 7 or 30 days."""
    raw = db.get_setting(conn, f"logdays.{vehicle_id}", "") if vehicle_id is not None else ""
    return int(raw) if raw.isdigit() and int(raw) in LOG_DAYS_CHOICES else DEFAULT_LOG_DAYS


def set_log_days(conn: sqlite3.Connection, vehicle_id: int, days: int) -> None:
    if days in LOG_DAYS_CHOICES:
        db.set_setting(conn, f"logdays.{vehicle_id}", str(days) if days != DEFAULT_LOG_DAYS else None)
        trim_all(conn)


def _cutoff(conn: sqlite3.Connection, vehicle_id: int) -> str:
    return (datetime.now(UTC) - timedelta(days=log_days(conn, vehicle_id))).isoformat(timespec="seconds")


def addon_for_token(conn: sqlite3.Connection, token_id: int | None) -> str | None:
    row = conn.execute("SELECT addon_id FROM vehicle_addons WHERE token_id = ?", (token_id,)).fetchone() if token_id else None
    return row["addon_id"] if row else None


PLUGIN_VERSION = re.compile(
    r"[0-9A-Za-z][0-9A-Za-z._+~-]{0,39}"
)  # what a plugin may call its own version: "8.1", "v8.1", "8.1-beta2", "2026.12+b5"
SRC_MAX = 80  # characters of "<plugin> <version>"


def reported_version(value: object) -> str | None:
    """The version a plugin says it RUNS (the header ``X-Plugin-Version``), or None when it said nothing usable. Never an error: a wrong header must not cost a drive."""
    text = value.strip() if isinstance(value, str) else ""
    return text if PLUGIN_VERSION.fullmatch(text) else None


def source_text(name: object, version: object) -> str | None:
    """``"<name> <version>"`` as the trips show it, or just the name; None when there is no name."""
    name = " ".join(str(name or "").split())
    version = " ".join(str(version or "").split())
    if not name:
        return None
    return f"{name} {version}"[:SRC_MAX].rstrip() if version else name[:SRC_MAX]


def deliverer_of_manifest(manifest: dict | str | None, reported: str | None = None) -> str | None:
    """Who a package is, for the points it delivers: its name and the version that is installed (what an *Update* changes) - or the version the
    plugin itself says it runs, when it says one (a program on the car is updated apart from its package). The manifest as it is stored (a text) or read."""
    if isinstance(manifest, str):
        try:
            manifest = json.loads(manifest)
        except ValueError:
            manifest = None
    if not isinstance(manifest, dict):
        return None
    return source_text(manifest.get("name") or manifest.get("id"), reported or manifest.get("version"))


def deliverer(conn: sqlite3.Connection, token_id: int | None, reported: object = None) -> str | None:
    """Who is behind a token (see ``deliverer_of_manifest``); a token that belongs to no package is known by its own name."""
    if not token_id:
        return None
    version = reported_version(reported)
    row = conn.execute("SELECT manifest FROM vehicle_addons WHERE token_id = ?", (token_id,)).fetchone()
    if row is not None:
        return deliverer_of_manifest(row["manifest"], version)
    token = conn.execute("SELECT name FROM api_tokens WHERE id = ?", (token_id,)).fetchone()
    return source_text(token["name"], version) if token else None


def car_vin(conn: sqlite3.Connection, vehicle_id: int) -> str:
    """The number of the car, only to keep it OUT of logs and histories (redact.py)."""
    row = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    return (row["vin"] or "") if row else ""


def write_logs(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None, rows: list[tuple], own: bool = False) -> None:
    """Keep log lines (``ts, level, source, message``) of one plugin of one car and cut that plugin's lines down to the limit. ``own``: the app wrote them."""
    added = _now()
    number = car_vin(conn, vehicle_id)
    rows = [(ts, level, redact.vin(source, number), redact.vin(message, number)) for ts, level, source, message in rows]
    for row in (
        rows if diag.on() else ()
    ):  # the diagnosis counts them (the words of a warning or an error and of the app's own lines are kept, cleaned at the report)
        diag.plugin_line(vehicle_id, addon_id, str(row[1]), str(row[2]), row[3], own)
    conn.executemany(
        "INSERT INTO vehicle_logs(vehicle_id, addon_id, ts, level, source, message, added) VALUES(?,?,?,?,?,?,?)",
        [(vehicle_id, addon_id, *row, added) for row in rows],
    )
    trim_logs(conn, vehicle_id, addon_id)


_PYTHON_LEVELS = {"debug": logging.DEBUG, "info": logging.INFO, "warn": logging.WARNING, "error": logging.ERROR}
plugin_log = logging.getLogger("carassistant.plugins")


def app_log(
    conn: sqlite3.Connection,
    vehicle_id: int,
    addon_id: str | None,
    level: str,
    source: str,
    text: str,
    *,
    mirror: str | None = None,
    ts: str | None = None,
) -> None:
    """A line the APP itself writes into the log of a plugin of one car (a reading of Home Assistant, the run of a connector, a command, a login, the
    life of a service): kept there like every line AND said in the log of the add-on at the same level, so one place tells the whole story (docs/logs.md).

    Only for text the app made. What a plugin sends or prints (``POST .../logs``, the output of its service) goes through ``write_logs`` and stays in
    the log of the plugin: it may hold anything, and the log of the add-on is what people copy into a forum. ``mirror`` is what is said in the log of
    the add-on when that must differ from the line of the plugin (without the name of a person, without a text a service answered); ``""`` says nothing."""
    write_logs(conn, vehicle_id, addon_id, [(ts or _now(), level, source, text)], own=True)
    said = redact.vin(text if mirror is None else mirror, car_vin(conn, vehicle_id))
    if said:
        plugin_log.log(_PYTHON_LEVELS.get(level, logging.INFO), "[car %s] %s: %s", vehicle_id, addon_id or "app", said)


def note_refusal(
    conn: sqlite3.Connection,
    vehicle_id: int,
    addon_id: str | None,
    method: str,
    what: str,
    status: int,
    code: object,
    message: object,
) -> None:
    """The Plugin API refused a call of a plugin (a wrong name or value, a field another plugin has taken): one warning in the log of the plugin AND in the log of
    the add-on (Home Assistant), with the reason. The same refusal says it at most every 10 minutes (a car that reports every few seconds does not flood the log)."""
    import time

    text = " ".join(str(message or code or "refused").split())[:300]
    if _told_recently(vehicle_id, addon_id, f"refused:{method}:{what}:{status}:{text[:80]}", str(int(time.time() // 600))):
        return
    app_log(
        conn,
        vehicle_id,
        addon_id,
        "warn",
        "app",
        f"{method} /{what or 'api'} was refused ({status}{' ' + str(code) if code else ''}): {text}",
    )


def _note_ignored(conn: sqlite3.Connection, vehicle_id: int, caller: int | None, result: dict[str, str]) -> None:
    """Fields that were accepted by the API but NOT stored because of who sends them (taken by another plugin): said in the log, at most every 10 minutes."""
    import time

    for field, what in result.items():
        if not str(what).startswith("ignored (taken"):
            continue
        row = conn.execute("SELECT addon_id FROM vehicle_addons WHERE id = ?", (caller,)).fetchone() if caller else None
        addon_id = row["addon_id"] if row else None
        if not _told_recently(vehicle_id, addon_id, f"ignored:{field}", str(int(time.time() // 600))):
            app_log(
                conn,
                vehicle_id,
                addon_id,
                "warn",
                "app",
                f"{field}: {what} - the value was not stored; this interface belongs to another plugin of the car.",
            )


def trim_logs(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None) -> None:
    conn.execute(
        "DELETE FROM vehicle_logs WHERE vehicle_id = ? AND addon_id IS ? AND added IS NOT NULL AND added < ?",
        (vehicle_id, addon_id, _cutoff(conn, vehicle_id)),
    )
    conn.execute(
        "DELETE FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id IS ? AND ts < ?", (vehicle_id, addon_id, _cutoff(conn, vehicle_id))
    )
    conn.execute(
        "DELETE FROM vehicle_logs WHERE vehicle_id = ? AND addon_id IS ? AND id NOT IN "
        "(SELECT id FROM vehicle_logs WHERE vehicle_id = ? AND addon_id IS ? ORDER BY id DESC LIMIT ?)",
        (vehicle_id, addon_id, vehicle_id, addon_id, log_keep(conn, vehicle_id)),
    )


def trim_all(conn: sqlite3.Connection) -> None:
    for r in conn.execute("SELECT DISTINCT vehicle_id, addon_id FROM vehicle_logs").fetchall():
        trim_logs(conn, r["vehicle_id"], r["addon_id"])


def record_traffic(
    conn: sqlite3.Connection,
    vehicle_id: int,
    addon_id: str | None,
    kind: str,
    method: str,
    path: str,
    status: int,
    nbytes: int,
    ms: int,
    detail: str,
    body: str = "",
) -> None:
    """One call for the log of a plugin. ``detail`` is the names of the fields; ``body`` (since 0.8.21) what was sent, WITH the values and uncut
    (see ``mask_body``: a secret never gets here). The newest lines up to the log limit stay - PER PLUGIN: a plugin that calls a lot never pushes
    out the lines of another."""
    if (
        conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone() is None
    ):  # (a call for a car that does not exist leaves no line)
        return
    conn.execute(
        "INSERT INTO vehicle_traffic(vehicle_id, addon_id, ts, kind, method, path, status, bytes, ms, detail, body) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            vehicle_id,
            addon_id,
            _now(),
            kind,
            method[:8],
            redact.vin(path[:200]),
            status,
            max(0, nbytes),
            max(0, ms),
            redact.vin(detail[:200]),
            redact.vin(body, car_vin(conn, vehicle_id)),
        ),
    )
    conn.execute(
        "DELETE FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id IS ? AND id NOT IN "
        "(SELECT id FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id IS ? ORDER BY id DESC LIMIT ?)",
        (vehicle_id, addon_id, vehicle_id, addon_id, log_keep(conn, vehicle_id)),
    )


_SECRET_KEY = re.compile(r"token|passw|secret|authorization|api[_-]?key|credential|cookie", re.IGNORECASE)


def mask_body(data: object) -> str:
    """What a plugin sent, as JSON text for the log: every value stays, only secrets go (a field called token, password, key, ... shows ``***``) and a
    ``vin`` shows its last four characters."""

    def clean(value: object, key: str = "") -> object:
        if isinstance(value, dict):
            return {k: clean(v, str(k)) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v, key) for v in value]
        if key and _SECRET_KEY.search(key):
            return "***"
        if key.lower() == "vin" and isinstance(value, str) and len(value) > 4:
            return "…" + value[-4:]
        return value

    return json.dumps(clean(data), ensure_ascii=False, separators=(", ", ": "))


STATE_MAX = 5000  # names kept per plugin (the oldest go first)
_STATE_SKIP = ("events", "track", "logs", "batch", "scan-state", "series", "fault-catalog")  # (a history or a list is not a standing value)


def _state_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return (
        value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    )  # (nothing is left out: a list or an object shows as its JSON)


def state_entries(route: list[str], body: object) -> list[tuple[str, str, str]]:
    """``(group, name, value)`` for every value in what a plugin sent on one route of the Plugin API (``route`` = the parts after ``/vehicles/<id>``).
    Signals, data and settings are names with values; a page of a module sends rows - a row with a ``value`` is ``label -> value unit``, any other
    row gives one entry per column. Nothing but history (events, points, log lines) is left out."""
    if not route or route[0] in _STATE_SKIP or not isinstance(body, dict):
        return []
    out: list[tuple[str, str, str]] = []
    if route[0] == "modules" and len(route) >= 3:
        rows = body.get("rows")
        for n, item in enumerate(rows if isinstance(rows, list) else (), 1):
            vals = item.get("values") if isinstance(item, dict) else None
            if not isinstance(vals, dict):
                continue
            title = _state_text(vals.get("group_title") or vals.get("group") or "")
            grp = f"page:{route[2]}" + (f"|{title}" if title else "")
            label = _state_text(vals.get("label") or vals.get("name") or vals.get("key") or n)
            if "value" in vals:
                unit = _state_text(vals.get("unit"))
                out.append((grp, label, _state_text(vals["value"]) + (f" {unit}" if unit else "")))
            else:
                out += [
                    (grp, f"{label} · {k}", _state_text(v)) for k, v in vals.items() if k not in ("group", "group_title", "key", "time")
                ]
        return out
    if route[0] == "rows":
        sent = body.get("values")
        pairs = [(k, v.get("value") if isinstance(v, dict) else v) for k, v in sent.items()] if isinstance(sent, dict) else []
        return [("rows", str(k), _state_text(v)) for k, v in pairs if v is not None]
    if route[0] == "signals" or route[0] == "plugin-settings" or route[0] == "data":
        key = {"signals": "signals", "plugin-settings": "values"}.get(route[0])
        grp = {"signals": "signals", "plugin-settings": "settings"}.get(route[0], "data")
        data = body.get(key) if key else body
        if isinstance(data, dict):
            if grp == "signals":
                data = {k: v for k, v in data.items() if v is not None}  # (a removed signal is not a value: see drop_traces)
            out += [(grp, str(k), _state_text(v)) for k, v in data.items() if k not in ("measured_at", "ts")]
        return out
    return [  # (a list is counted, not copied: thousands of entries made the log page megabytes large)
        (f"api:{route[0]}", str(k), f"({len(v)} entries)" if isinstance(v, list) else _state_text(v))
        for k, v in body.items()
        if k not in ("measured_at", "ts")
    ]


def note_state(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None, route: list[str], body: object) -> None:
    """Remember the last value of every name a plugin sent (always, with or without debug): one row per name, with the time of the last delivery."""
    if not addon_id or conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone() is None:
        return
    number = car_vin(conn, vehicle_id)
    entries = state_entries(route, body)
    # a name that came without a value is no data point: it is not kept, and what stood under it goes (a setting may be empty on purpose)
    empty = [(vehicle_id, addon_id, g, n[:120]) for g, n, v in entries if v == "" and g != "settings"]
    conn.executemany("DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = ? AND name = ?", empty)
    rows = [(vehicle_id, addon_id, g, n[:120], redact.vin(v, number), _now()) for g, n, v in entries if v != "" or g == "settings"]
    if not rows:
        return
    conn.executemany(
        "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?,?,?,?,?,?) "
        "ON CONFLICT(vehicle_id, addon_id, grp, name) DO UPDATE SET value = excluded.value, ts = excluded.ts",
        rows,
    )
    if (
        conn.execute("SELECT COUNT(*) FROM plugin_state WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id)).fetchone()[0]
        > STATE_MAX
    ):
        conn.execute(
            "DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND rowid IN "
            "(SELECT rowid FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? ORDER BY ts LIMIT 200)",
            (vehicle_id, addon_id, vehicle_id, addon_id),
        )


def read_state(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None) -> list[dict]:
    """The standing picture of a plugin: ``[{"grp", "name", "value", "ts"}]`` - every name it ever sent, with its LAST value, however old."""
    return [
        dict(r)
        for r in conn.execute(
            "SELECT grp, name, value, ts FROM plugin_state WHERE vehicle_id = ? AND addon_id IS ? ORDER BY grp, name",
            (vehicle_id, addon_id),
        )
    ]


MAX_USED_FIELDS = 12_000  # characters of the field names kept per interface: the whole catalog and 300 own channels


def note_usage(conn: sqlite3.Connection, vehicle_id: int, addon_id: str | None, method: str, endpoint: str, fields: str) -> None:
    """Remember that this plugin used this interface: address, the NAMES of the fields, how often, when last. Never a value. Always on (it only
    holds what the plugin's own page *Interfaces* shows), unlike the traffic view, which needs debug."""
    if not addon_id:
        return
    old = conn.execute(
        "SELECT fields FROM plugin_usage WHERE vehicle_id = ? AND addon_id = ? AND method = ? AND endpoint = ?",
        (vehicle_id, addon_id, method, endpoint),
    ).fetchone()
    names = list(
        dict.fromkeys([*(old["fields"].split(", ") if old and old["fields"] else []), *[x.split("[")[0] for x in fields.split(", ") if x]])
    )
    conn.execute(
        "INSERT INTO plugin_usage(vehicle_id, addon_id, method, endpoint, fields, hits, last_seen) VALUES(?,?,?,?,?,1,?) "
        "ON CONFLICT(vehicle_id, addon_id, method, endpoint) DO UPDATE SET fields = excluded.fields, hits = hits + 1, last_seen = excluded.last_seen",
        (vehicle_id, addon_id, method, endpoint[:200], ", ".join(names)[:MAX_USED_FIELDS], _now()),
    )


def clear_history(conn: sqlite3.Connection, vehicle_id: int, addon_id: str = "") -> None:
    """The bin of the log page: the lines, the watched calls, the data points, the connection map with its history, what it used and the raw data - of one
    plugin of the car, or of all. Values of the car and settings stay; the data points and the map fill again with the next delivery."""
    from . import linkmap

    only, args = (" AND addon_id = ?", (vehicle_id, addon_id)) if addon_id else ("", (vehicle_id,))
    for table in ("vehicle_logs", "vehicle_traffic", "plugin_usage", "plugin_state"):  # (constant names)
        conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ?{only}", args)
    conn.execute(f"DELETE FROM plugin_raw WHERE addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?{only})", args)
    for row in conn.execute(f"SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?{only}", args).fetchall():
        linkmap.forget(conn, vehicle_id, row["addon_id"])


def delete_logs(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, name: str = "") -> None:
    """All log lines of a plugin (also older ones written before logs were tied to a plugin, found by its name)."""
    conn.execute(
        "DELETE FROM vehicle_logs WHERE vehicle_id = ? AND (addon_id = ? OR (addon_id IS NULL AND source = ?))",
        (vehicle_id, addon_id, name[:40]),
    )
    for table in ("vehicle_traffic", "plugin_usage", "plugin_state"):  # what was watched, what it used and its data points go with it
        conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id))
    from . import linkmap

    linkmap.forget(conn, vehicle_id, addon_id)  # and what the connection map showed of it


def delete_log_lines(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> int:
    """The log lines of ONE plugin - exactly what its log card lists. Its data points, its raw data and the values of the car stay."""
    return conn.execute("DELETE FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id)).rowcount


def delete_points(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> int:
    """The data points of ONE plugin (its last values - what its data card lists). Its log, its calls, its raw data and the values of the car stay."""
    return conn.execute("DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id)).rowcount


def delete_traffic(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> int:
    """The watched calls of ONE plugin (what its traffic card lists). Its log, its data points and the values of the car stay."""
    return conn.execute("DELETE FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id)).rowcount


def snapshot(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    """What Car Assistant currently knows, in the shape of the POST body, plus when each value arrived (``updated``)."""
    rows = {
        r["key"]: (r["value"], r["updated"])
        for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))
    }
    data: dict = {}
    updated: dict[str, str] = {}
    last = conn.execute(
        "SELECT odometer_km, date, source FROM odometer WHERE vehicle_id = ? ORDER BY odometer_km DESC, id DESC LIMIT 1", (vehicle_id,)
    ).fetchone()
    if last:
        data["odometer_km"], updated["odometer_km"] = last["odometer_km"], last["date"]
    for api_key, (live_key, _lo, _hi) in NUMBERS.items():
        if live_key in rows and rows[live_key][0] is not None:
            data[api_key], updated[api_key] = float(rows[live_key][0]), rows[live_key][1]
    for key in BOOLS:
        if rows.get(key, (None,))[0] in ("yes", "no"):
            data[key], updated[key] = rows[key][0] == "yes", rows[key][1]
    for api_key, (live_key, _limit, _words) in TEXTS.items():
        if rows.get(live_key, (None,))[0]:
            data[api_key], updated[api_key] = rows[live_key][0], rows[live_key][1]
    tyres = status.parse_numbers(rows["tyre_pressure_bar"][0]) if "tyre_pressure_bar" in rows else {}
    if tyres:
        data["tyre_pressure_bar"], updated["tyre_pressure_bar"] = tyres, rows["tyre_pressure_bar"][1]
    if "position" in rows and rows["position"][0]:
        lat, lon = rows["position"][0].split(",")
        data["position"], updated["position"] = {"lat": float(lat), "lon": float(lon)}, rows["position"][1]
    if rows.get("ignition", (None,))[0] in ("on", "off"):
        data["ignition"], updated["ignition"] = rows["ignition"][0] == "on", rows["ignition"][1]
    if rows.get("locked", (None,))[0] in ("locked", "unlocked"):
        data["locked"], updated["locked"] = rows["locked"][0] == "locked", rows["locked"][1]
    for key in ("doors", "windows", "lights"):
        flags = status.parse_flags(rows[key][0]) if key in rows else {}
        if flags:
            data[key], updated[key] = flags, rows[key][1]
    warnings = status.parse_warnings(rows["warnings"][0]) if "warnings" in rows else {}
    if warnings:
        data["warnings"], updated["warnings"] = warnings, rows["warnings"][1]
    return {"data": data, "updated": updated}


# every channel that is ONE value (a number, a yes / no, a word, a single door / window / tyre): what a tile, a display item or a page's Live badge may name
# as ``data`` (owner's order 2026-12-20: attach to the official channel first, an own signal only where there is none)
READABLE = frozenset({*NUMBERS, *BOOLS, *TEXTS, "odometer_km", "ignition", "locked", *CLOSURE_CHANNELS, *TYRE_CHANNELS})


def channel_reader(conn: sqlite3.Connection, vehicle_id: int):
    """``read(name) -> (text, updated) | None`` for any channel in ``READABLE``, from ONE look at what is known (a yes / no is ``yes`` / ``no``, a door or
    window ``yes`` = open, ignition ``yes`` = on, a number as the car sent it). The one reader of every consumer that shows a channel."""
    seen: dict = {}

    def read(name: str) -> tuple[str, str | None] | None:
        if name not in READABLE:
            return None
        if name in NUMBERS:  # the common case: no need to look at everything
            row = conn.execute(
                "SELECT value, updated FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, NUMBERS[name][0])
            ).fetchone()
            return (row["value"], row["updated"]) if row and row["value"] not in (None, "") else None
        if not seen:
            seen.update(snapshot(conn, vehicle_id))
        base, part = channel_parts(name)
        value = seen["data"].get(base)
        if part:
            value = value.get(part) if isinstance(value, dict) else None
        if value is None:
            return None
        text = ("yes" if value else "no") if isinstance(value, bool) else str(value)
        return text, seen["updated"].get(base)

    return read


# the fields of a refused delivery are tried one by one in the order ``_ingest`` stores them: a position before the town and street that name it, the charge
# level before "charging" ends, the ignition last (it can end a drive)
_ONE_BY_ONE = (
    "odometer_km",
    *NUMBERS,
    *BOOLS,
    "position",
    *TEXTS,
    "tyre_pressure_bar",
    "doors",
    "windows",
    "lights",
    "warnings",
    "locked",
    "ignition",
)


def ingest_each(
    conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str, caller: int | None = None, close_drives: bool = True
) -> tuple[dict[str, str], dict[str, str]]:
    """``ingest`` for a sender that cannot correct itself (a resent history, a connector, the Home Assistant bridge): one refused value does not cost the
    others -> ``(what became of each field, {field: why it was refused})``. A delivery that is refused as a whole is tried again field by field, with the same
    time. Never past the VIN: it is looked at first, on its own, and when it is not accepted NOTHING of the delivery is stored (``ApiError``, as from
    ``ingest``)."""
    try:
        return ingest(conn, vehicle_id, data, source, caller, close_drives), {}
    except ApiError as exc:
        if exc.code == "vin_mismatch":
            raise
    stamp = {"measured_at": data["measured_at"]} if "measured_at" in data else {}
    result = ingest(conn, vehicle_id, {"vin": data["vin"], **stamp}, source, caller, close_drives) if "vin" in data else {}
    refused: dict[str, str] = {}
    fields = [f for f in data if f not in ("vin", "measured_at")]
    for field in sorted(fields, key=lambda f: _ONE_BY_ONE.index(f) if f in _ONE_BY_ONE else len(_ONE_BY_ONE)):
        try:
            result.update(ingest(conn, vehicle_id, {field: data[field], **stamp}, source, caller, close_drives))
        except ApiError as exc:
            refused[field] = exc.message
    return result, refused


def ingest(
    conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str, caller: int | None = None, close_drives: bool = True
) -> dict[str, str]:
    """Validate and store pushed values. Returns what happened per key (stored / ignored). ``caller`` = the install (its number) that sends: a field
    that ANOTHER plugin has taken for this car (claims.py) is not stored and answered ``ignored (taken by <plugin>)``. ``close_drives`` = False
    (resent values): the drives are not looked at unless the ignition changes - the caller does that once after the last delivery (``trips.from_track``).

    At the log level debug the log of the add-on gets one line for it - the fields and what became of each, never a value."""
    from . import rawdata, transform

    try:
        made, skipped = transform.apply(data, transform.read(conn, caller))  # the person's rules, before every check
        result = _take(conn, vehicle_id, made, source, caller, close_drives) if made or not skipped else {}
        result.update({field: f"ignored ({why})" for field, why in skipped.items()})
    except ApiError as exc:
        log.debug("data from %s for vehicle %s refused: %s", source, vehicle_id, exc.code)
        rawdata.record(conn, caller, data, None, exc.message)
        raise
    rawdata.record(conn, caller, data, result)
    _note_ignored(conn, vehicle_id, caller, result)
    if log.isEnabledFor(logging.DEBUG):
        log.debug(
            "data from %s for vehicle %s: %s",
            source,
            vehicle_id,
            ", ".join(f"{field}: {what}" for field, what in result.items()) or "nothing",
        )
    return result


def _take(
    conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str, caller: int | None, close_drives: bool = True
) -> dict[str, str]:
    if not isinstance(data, dict):
        raise ApiError("invalid_body", "The body must be a JSON object.", 422)
    unknown = sorted(set(data) - KNOWN)
    if unknown:
        raise ApiError("unknown_field", f"Unknown field(s): {', '.join(unknown)}. Allowed: {', '.join(sorted(KNOWN))}.", 422)
    from . import claims

    data, taken = claims.guard(conn, vehicle_id, data, caller)
    if taken:
        result = _ingest(conn, vehicle_id, data, source, close_drives) if data else {}
        return {**result, **{field: f"ignored (taken by {who})" for field, who in taken.items()}}
    return _ingest(conn, vehicle_id, data, source, close_drives)


def _ingest(conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str, close_drives: bool = True) -> dict[str, str]:
    at = None
    if data.get("measured_at") not in (None, ""):
        at = moment(data["measured_at"])
        if at is None:
            raise ApiError("invalid_value", "'measured_at' must be a time like 2026-11-20T08:15:00Z (or seconds since 1970).", 422)
    result: dict[str, str] = {}
    vin = None
    if "vin" in data:
        try:
            vin = vin_info.clean(data["vin"]) if isinstance(data["vin"], str) else None
        except ValueError:
            vin = None
        if vin is None:
            raise ApiError("invalid_value", "'vin' must be text with letters and digits only (5-20 characters).", 422)
    km = _num(data, "odometer_km", 1, MAX_ODOMETER_KM)
    numbers = {key: _num(data, key, lo, hi) for key, (_live, lo, hi) in NUMBERS.items()}
    bools = {key: data.get(key) for key in BOOLS}
    for key, value in bools.items():
        if value is not None and not isinstance(value, bool):
            raise ApiError("invalid_value", f"'{key}' must be true or false.", 422)
    texts = {key: _text(data, key, limit, words) for key, (_live, limit, words) in TEXTS.items()}
    tyres = _merged_tyres(conn, vehicle_id, data)
    ign = data.get("ignition")
    if ign is not None and not isinstance(ign, bool):
        raise ApiError("invalid_value", "'ignition' must be true or false.", 422)
    locked = data.get("locked")
    if locked is not None and not isinstance(locked, bool):
        raise ApiError("invalid_value", "'locked' must be true (locked) or false (unlocked).", 422)
    doors = _merged_closures(conn, vehicle_id, data, "doors")
    windows = _merged_closures(conn, vehicle_id, data, "windows")
    lights = _merged_closures(conn, vehicle_id, data, "lights")
    merged_warnings = _merged_warnings(conn, vehicle_id, data)
    warnings, warning_details = merged_warnings if merged_warnings is not None else (None, {})
    pos = data.get("position")
    lat = lon = None
    if pos is not None:
        if not isinstance(pos, dict):
            raise ApiError("invalid_value", '\'position\' must be an object {"lat": .., "lon": ..}.', 422)
        lat, lon = _num(pos, "lat", -90, 90), _num(pos, "lon", -180, 180)
        if lat is None or lon is None:
            raise ApiError("invalid_value", "'position' needs lat and lon.", 422)
        names = {}
        for field in ("street", "place"):  # optional: the car names the spot itself (street with number / town)
            text = pos.get(field)
            if text is not None and not isinstance(text, str):
                raise ApiError("invalid_value", f"'position.{field}' must be text.", 422)
            names[field] = " ".join((text or "").split())[:120]
    if vin is not None:  # the VIN is typed in by a person; the car only has to match it (like a key)
        row = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if not row["vin"]:
            result["vin"] = "not checked (no VIN is set in the vehicle data - type it in there to switch the check on)"
        elif row["vin"] == vin:
            conn.execute("UPDATE vehicles SET vin_verified = 1 WHERE id = ?", (vehicle_id,))
            result["vin"] = "matches"
        else:
            raise ApiError("vin_mismatch", "The VIN does not match the one of this vehicle; nothing was stored.", 409)
    if km is not None:
        known = summary.current_odometer(conn, vehicle_id)
        if known is None or round(km) > known:
            measured_day = None
            if at:
                try:
                    measured_day = datetime.fromisoformat(at).astimezone().date().isoformat()
                except ValueError:
                    measured_day = None
            summary.record_odometer(conn, vehicle_id, round(km), f"api:{source}"[:60], measured_day)
            result["odometer_km"] = "stored"
        else:
            result["odometer_km"] = "ignored (not higher than the known reading)"
        conn.execute(  # the car named its mileage now, also an unchanged one (summary.recent_odometer)
            "INSERT OR REPLACE INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?, '', 'odometer', 'seen', ?, ?)",
            (vehicle_id, str(round(km)), at or _now()),
        )

    def keep(field: str, key: str, value: str) -> bool:
        fresh = at
        if (
            key == "speed_kmh" and at is None and lat is not None and float(value) > 0
        ):  # the same speed at a NEW place is news, not a repeat
            spot = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
            if spot and spot["value"] != f"{lat:.6f},{lon:.6f}":
                fresh = _now()
        kept = _store(conn, vehicle_id, key, value, fresh)
        result[field] = _answer_of(conn, vehicle_id, key, value, kept)
        return kept

    for key, value in numbers.items():
        if value is not None:
            keep(key, NUMBERS[key][0], f"{value:.0f}" if key in ("fuel_level_pct", "range_km") else f"{value:.10g}")
    for key, value in bools.items():
        if value is not None:
            keep(key, key, "yes" if value else "no")
    late = set()  # measured before what is stored: it names nothing
    for key, text in texts.items():
        if text is not None and not keep(key, TEXTS[key][0], text):
            late.add(key)
    adds = close_drives  # (False = a resent backlog: it puts no new name into a group that is newer - _store_group)
    if tyres is not None:
        result["tyre_pressure_bar"], _ = _store_group(conn, vehicle_id, "tyre_pressure_bar", tyres, data["tyre_pressure_bar"], at, adds)
    if lat is not None:
        was = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
        moved = keep("position", "position", f"{lat:.6f},{lon:.6f}") and was and _apart(was["value"], lat, lon)
        for key in ("place", "street"):  # the single values follow the position: the new name, or none after the car has moved on
            if names[key]:
                _store(conn, vehicle_id, key, names[key], at)
            elif moved and texts.get(key) is None:
                conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = ?", (vehicle_id, key))
        if names["street"] or names["place"]:
            from . import places

            places.set_given(conn, lat, lon, names["place"], names["street"])
            result["position_names"] = "stored"
    alone = {
        k: " ".join(texts[k].split()) for k in ("place", "street") if texts.get(k) and k not in late and not (lat is not None and names[k])
    }
    if alone:  # a town or a street on its own names the spot the car is at
        spot = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
        if spot and spot["value"] and _close_in_time(at, spot["updated"]):
            from . import places

            places.set_part(conn, *(float(part) for part in spot["value"].split(",")), alone.get("place"), alone.get("street"))
    if ign is not None:
        keep("ignition", "ignition", "on" if ign else "off")
    if locked is not None:
        keep("locked", "locked", "locked" if locked else "unlocked")
    for key, merged in (("doors", doors), ("windows", windows), ("lights", lights)):
        if merged is not None:
            result[key], _ = _store_group(conn, vehicle_id, key, merged, data[key], at, adds)
    if warnings is not None:
        result["warnings"], added = _store_group(conn, vehicle_id, "warnings", warnings, data["warnings"], at, adds)
        now_there = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'warnings'", (vehicle_id,)).fetchone()
        # the history of the messages follows what is stored now; what an OLDER report says besides the texts does not overwrite what a newer one said
        details = warning_details if added is None else {code: d for code, d in warning_details.items() if code in added}
        messages.sync(conn, vehicle_id, status.parse_warnings(now_there["value"] if now_there else None), details, at)
    from . import trips

    if close_drives or ign is not None:  # (an ignition can end a drive at this very moment)
        trips.from_track(conn, vehicle_id)  # also closes a drive when the plugin only reports now and then
    return result
