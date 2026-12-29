"""Diagnostic scans: the report of a plugin that has READ the control units of a car (OBD2, or whatever the car offers).

The app never talks to a car. A plugin does, and delivers ONE report per scan (``POST /api/v1/vehicles/<id>/scan``, docs/api.md): the control units that
answered, the fault codes of each with what the plugin knows about them (status, how often, the freeze frame) and a few live values of that moment. The app
only keeps the reports (the newest ``KEEP`` per car), shows them on the Security page and compares a scan with the one before - *new*, *still there*,
*gone* - so that a garage visit or a repair can be seen in the list. Nothing here is guessed: a generic code is explained by the catalog that ships with the
app (``faultcodes.py``: title, description, causes ...); a code that neither the plugin nor the catalog describes (a manufacturer code) is shown as the code
with the family it belongs to (powertrain, chassis, body, network), as every diagnostic tool does.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import UTC, datetime, timedelta

from . import db, faultcatalog, faultcodes, i18n, scanlog
from .connectors import MAX_ODOMETER_KM, SRC_MAX, ApiError, _iso, _now, _num, deliverer
from .messages import ALIASES, TONE

KEEP = 60  # scans per car
MAX_UNITS = 64  # control units of one scan
MAX_CODES_UNIT = 40  # fault codes of one control unit
UNIT_SHOWN = ("part_number", "software", "hardware")  # the data of a control unit the page shows
MAX_CODES = 300  # fault codes of one scan
MAX_FREEZE = 12  # values of a freeze frame
MAX_INFO = 24  # facts of a control unit (software, hardware, part number ...)
MAX_VALUES = 24  # live values of the moment of the scan
DONE_MAX = 100  # rows of the list *Done / Hidden* of ONE control unit
UNIT_ID = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,15}")
CODE = re.compile(r"[0-9A-Z][0-9A-Z._-]{1,15}")  # P0420, U0100, B1A2B-00, 01234 ...: the way a diagnostic tool writes it
NAME = re.compile(r"[a-z][a-z0-9_]{0,31}")
FAMILIES = {"P": "powertrain", "C": "chassis", "B": "body", "U": "network"}  # the first letter of an OBD2 code
ORDER = {"static": 0, "pending": 1, "sporadic": 2, "": 3}  # what matters first (a code without a status last)

# The standard names of control units. A plugin names a unit as it likes (``name``); a name from this list - in English, in any case, with the usual short forms -
# is shown in the language of the page ("Engine" -> "Motorsteuergerät") with the symbol that fits it; the words are ``scan.u.<kind>`` in the language files.
# English pages and every other name show what the plugin wrote. ``kind -> (symbol, the names that mean it)``.
UNIT_KINDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "engine": (
        "engine-outline",
        ("engine", "engine control", "engine control unit", "engine electronics", "engine management", "ecu", "ecm"),
    ),
    "transmission": ("drivetrain", ("transmission", "gearbox", "transmission control", "transmission control unit", "tcu", "tcm")),
    "drive": ("car-electric", ("drive", "drive unit", "drive control", "electric drive", "electric motor", "traction motor")),
    "brakes": ("car-brake-abs", ("brakes", "brake", "brake control", "brake system", "braking", "abs", "esp", "abs esp")),
    "airbag": ("airbag", ("airbag", "airbags", "airbag control", "srs", "restraints", "occupant protection")),
    "steering": ("steering", ("steering", "steering control", "power steering", "eps", "steering assist")),
    "instruments": ("speedometer", ("instruments", "instrument cluster", "instrument panel", "cluster", "dashboard")),
    "climate": ("air-conditioner", ("climate", "climate control", "air conditioning", "a c", "ac", "hvac", "heating and cooling")),
    "body": (
        "car-settings",
        ("body", "body control", "body control module", "body electronics", "bcm", "central electrics", "comfort system"),
    ),
    "gateway": ("sitemap", ("gateway", "central gateway", "diagnostic gateway", "diagnostic interface")),
    "battery": (
        "car-battery",
        ("battery", "battery management", "battery control", "bms", "hv battery", "high voltage battery", "traction battery"),
    ),
    "charger": ("ev-plug-type2", ("charger", "charging", "charging control", "on board charger", "onboard charger", "obc")),
    "infotainment": ("car-info", ("infotainment", "radio", "head unit", "multimedia", "navigation", "entertainment")),
    "parking": (
        "car-parking-lights",
        ("parking", "parking aid", "parking assist", "park assist", "parking sensors", "park distance control", "pdc"),
    ),
    "lighting": ("car-light-high", ("lighting", "lights", "light control", "headlights", "headlamps", "lamps")),
    "doors": ("car-door", ("doors", "door", "door control", "door electronics")),
    "seats": ("car-seat", ("seats", "seat", "seat control", "seat electronics", "seat memory")),
    "tyres": ("car-tire-alert", ("tyres", "tires", "tyre pressure", "tire pressure", "tyre pressure monitoring", "tpms")),
    "assist": ("car-cruise-control", ("driver assistance", "assistance", "driver assist", "adas")),
}
UNIT_ICON = "car-cog"  # a unit with a name of its own
_UNIT_NAMES = {name: kind for kind, (_icon, names) in UNIT_KINDS.items() for name in names}


def _plain(name: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", name.casefold()).split())


def unit_kind(name: str | None) -> str | None:
    """The standard kind a unit's name stands for (``"Gearbox"`` -> ``"transmission"``), or ``None`` for a name of the plugin's own."""
    return _UNIT_NAMES.get(_plain(name)) if isinstance(name, str) else None


def unit_icon(name: str | None) -> str:
    """The symbol of a control unit: the one of its kind, else the one of a unit with a name of its own."""
    kind = unit_kind(name)
    return UNIT_KINDS[kind][0] if kind else UNIT_ICON


def unit_title(unit: dict, lang: str = "en") -> str:
    """The name of a control unit as a page in ``lang`` shows it: a standard name in the words of that language (when the language has them), else the
    name the plugin wrote, else the ID of the unit. An English page shows the plugin's own name."""
    name = unit.get("name") or ""
    kind = unit_kind(name)
    if kind and lang.split("-")[0].lower() != "en":
        t = i18n.translator(lang)
        if t.has(f"scan.u.{kind}"):  # type: ignore[attr-defined]
            return t(f"scan.u.{kind}")
    return name or unit["id"]


def _text(value: object, limit: int) -> str:
    return " ".join(str(value).split())[:limit] if isinstance(value, str | int | float) and not isinstance(value, bool) else ""


def _number(value: object, low: float = -1e9, high: float = 1e9) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high:
        return None
    return float(value)


def _freeze(raw: object) -> dict[str, float | str]:
    """The freeze frame of a code: ``name -> number or short text`` (up to 12). What cannot be read is left out - never an error for a whole scan."""
    out: dict[str, float | str] = {}
    for key, value in list(raw.items())[:MAX_FREEZE] if isinstance(raw, dict) else ():
        if isinstance(key, str) and NAME.fullmatch(key):
            if (n := _number(value)) is not None:
                out[key] = round(n, 3)
            elif isinstance(value, str) and _text(value, 40):
                out[key] = _text(value, 40)
    return out


def _codes(raw: object, budget: int) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for item in raw[: min(MAX_CODES_UNIT, budget)] if isinstance(raw, list) else ():
        if isinstance(item, str):
            item = {"code": item}
        num = (
            faultcatalog.number(item.get("num")) if isinstance(item, dict) else None
        )  # the number the control unit reported (feature fault-catalog-plugin)
        if not isinstance(item, dict) or not (isinstance(item.get("code"), str) or num):
            raise ApiError("invalid_value", "Every fault code is a text or an object with a 'code' (or a 'num').", 422)
        derive = not isinstance(
            item.get("code"), str
        )  # only the number came: the code is the one of the list of the car (see ``ingest``), else the number
        code = num if derive else re.sub(r"\s+", "", item["code"]).upper()
        if not CODE.fullmatch(code):
            raise ApiError(
                "invalid_value", f"'{item['code'][:20]}' is not a fault code (letters, digits, - . _ , up to 16 characters).", 422
            )
        if code in seen:
            twin = next((r for r in out if r["code"] == code), None)
            if twin is not None:  # (a second number with the same code: one row that says how many entries it stands for)
                twin["entries"] = twin.get("entries", 1) + 1
            continue
        seen.add(code)
        row: dict = {"code": code}
        if num:
            row["num"] = num
            if derive:
                row["derive"] = True
        if text := _text(item.get("text"), 200):
            row["text"] = text
        status = ALIASES.get(str(item.get("status", "")).lower())
        if status:
            row["status"] = status
        if (count := _number(item.get("count"), 1, 99999)) is not None:
            row["count"] = int(count)
        if freeze := _freeze(item.get("freeze")):
            row["freeze"] = freeze
        out.append(row)
    return out


def _units(raw: object) -> list[dict]:
    if not isinstance(raw, list) or not 0 < len(raw) <= MAX_UNITS:
        raise ApiError(
            "invalid_value", f"'units' must be a list of 1 to {MAX_UNITS} control units (an empty 'codes' = it answered and is clean).", 422
        )
    out: list[dict] = []
    budget = MAX_CODES
    for item in raw:
        if not isinstance(item, dict):
            raise ApiError("invalid_value", "Every control unit is an object with an 'id' (and its 'codes').", 422)
        uid = _text(item.get("id"), 16).replace(" ", "")
        if not UNIT_ID.fullmatch(uid):
            raise ApiError("invalid_value", "Every control unit needs an 'id' (letters, digits, - . _ , up to 16 characters).", 422)
        if any(u["id"] == uid for u in out):
            raise ApiError("invalid_value", f"The control unit '{uid}' is in the list twice.", 422)
        codes = _codes(item.get("codes", []), budget)
        budget -= len(codes)
        unit: dict = {"id": uid, "codes": codes}
        if name := _text(item.get("name"), 60):
            unit["name"] = name
        info = (
            {  # (everything the plugin read from the unit, under the name it gave it)
                _text(k, 40): _text(v, 120)
                for k, v in list(item["info"].items())[:MAX_INFO]
                if isinstance(k, str) and _text(k, 40) and _text(v, 120)
            }
            if isinstance(item.get("info"), dict)
            else {}
        )
        if info:
            unit["info"] = info
        out.append(unit)
    return out


def clean(data: object) -> dict:
    """What a plugin sent, as the app keeps it: ``{"ts", "odometer_km", "units": [...], "values": {...}}``. ``ApiError`` 422 for a body that is no scan."""
    if not isinstance(data, dict):
        raise ApiError("invalid_value", "The body must be an object with 'units'.", 422)
    unknown = sorted(set(data) - {"ts", "odometer_km", "vin", "units", "values", "note", "partial"})
    if unknown:
        raise ApiError("unknown_field", f"Unknown field '{unknown[0]}'.", 422)
    try:
        ts = _iso(data["ts"]) if data.get("ts") is not None else _now()
    except ValueError as exc:
        raise ApiError("invalid_value", "'ts' must be an ISO time like 2026-11-15T08:30:00Z.", 422) from exc
    if ts > _now():  # a clock that runs ahead: the scan is from now, never from the future
        ts = _now()
    values: dict[str, float] = {}
    raw_values = data.get("values")
    if raw_values is not None and not isinstance(raw_values, dict):
        raise ApiError("invalid_value", "'values' must be an object name -> number.", 422)
    for key, value in list((raw_values or {}).items())[:MAX_VALUES]:
        if isinstance(key, str) and NAME.fullmatch(key) and (n := _number(value)) is not None:
            values[key] = round(n, 3)
    report: dict = {"units": _units(data.get("units"))}
    if values:
        report["values"] = values
    if note := _text(data.get("note"), 200):
        report["note"] = note
    if data.get("partial") is True:  # a report of some control units only (one unit read again): the others keep their reading (``ingest``)
        report["partial"] = True
    return {"ts": ts, "odometer_km": _num(data, "odometer_km", 1, MAX_ODOMETER_KM), "report": report}


def ingest(conn: sqlite3.Connection, vehicle_id: int, data: dict, source: str | None = None) -> dict:
    """Keep a scan. A scan with the time of one that is kept already is the same scan (a plugin that sends again after a bad connection): ``duplicate``."""
    from . import vin as vin_info

    if (
        isinstance(data, dict) and "vin" in data
    ):  # compared with the VIN a person typed in, like in the data of the car: never stored from the plugin
        try:
            vin = vin_info.clean(data["vin"]) if isinstance(data["vin"], str) else None
        except ValueError:
            vin = None
        if vin is None:
            raise ApiError("invalid_value", "'vin' must be text with letters and digits only (5-20 characters).", 422)
        row = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        if row and row["vin"] and row["vin"] != vin:
            raise ApiError("vin_mismatch", "The VIN does not match the one of this vehicle; nothing was stored.", 409)
    scan = clean(data)
    if conn.execute("SELECT 1 FROM vehicle_scans WHERE vehicle_id = ? AND ts = ?", (vehicle_id, scan["ts"])).fetchone():
        return {"result": "duplicate"}
    units = scan["report"]["units"]
    _derive_codes(conn, vehicle_id, units)
    if scan["report"].get("partial"):
        units = scan["report"]["units"] = _carry_over(conn, vehicle_id, units)
    _remember(conn, vehicle_id, scan["ts"], units)
    cur = conn.execute(
        "INSERT INTO vehicle_scans(vehicle_id, ts, odometer_km, source, n_units, n_codes, report) VALUES(?,?,?,?,?,?,?)",
        (
            vehicle_id,
            scan["ts"],
            scan["odometer_km"],
            source[:SRC_MAX] if source else None,
            len(units),
            sum(len(u["codes"]) for u in units),
            json.dumps(scan["report"], ensure_ascii=False, separators=(",", ":")),
        ),
    )
    conn.execute(
        "DELETE FROM vehicle_scans WHERE vehicle_id = ? AND id NOT IN (SELECT id FROM vehicle_scans WHERE vehicle_id = ? ORDER BY ts DESC, id DESC LIMIT ?)",
        (vehicle_id, vehicle_id, KEEP),
    )
    note = asked(conn, vehicle_id)
    if (
        note is not None and note["rid"] and answered(conn, vehicle_id, note)
    ):  # the scan after the request is its result (a late one too: it turns a "no answer" of the log into "done")
        scanlog.finish(conn, vehicle_id, note["rid"], "done", again=True)
    return {"result": "stored", "id": cur.lastrowid, "units": len(units), "codes": sum(len(u["codes"]) for u in units)}


def _remember(conn: sqlite3.Connection, vehicle_id: int, ts: str, units: list[dict]) -> None:
    """A fault the scan before had and this one no longer has is WRITTEN DOWN (``past``), so the history of a control unit stays when the old scans are gone
    (only the last ``KEEP`` are kept) and when the fault comes back. A unit that did not answer says nothing; a late report changes nothing. The first reading
    of a unit after a clearing was sent to it (``note_clearing``): what is gone from its memory - also what it only kept there - was resolved by it
    (``cleared``)."""
    kept = read(conn, vehicle_id, KEEP)
    if kept and kept[0]["ts"] >= ts:
        return
    pending = cleared(conn, vehicle_id)
    open_notes = len(pending)
    for newer in units:
        resolved = not newer.get("kept") and pending.pop(newer["id"], None) is not None  # (read again: the note has done its work)
        before = next(((s["ts"], u) for s in kept for u in s["units"] if u["id"] == newer["id"]), None)
        if before is None:
            continue
        was, unit = before
        was = (
            unit.get("read_ts") or was
        )  # (a unit a partial report did not read carries an older reading: that is the one that had the fault)
        counts = (lambda c: True) if resolved else is_current  # (after a clearing "still in memory" is still there)
        there = {c["code"] for c in newer["codes"] if counts(c)}
        nums = {c["num"] for c in newer["codes"] if counts(c) and c.get("num")}  # (the list of the car may rename a number)
        for c in unit["codes"]:
            if not counts(c) or c["code"] in there or c.get("num") in nums:
                continue
            key = (vehicle_id, unit["id"], c["code"], was)
            if conn.execute("SELECT 1 FROM done_codes WHERE vehicle_id = ? AND unit_id = ? AND code = ? AND scan_ts >= ?", key).fetchone():
                continue  # (marked done or deleted already)
            _one_of_each(
                conn, vehicle_id, unit["id"], c["code"], was, ("past", "cleared", "gone")
            )  # (what a person marked stays: it covers its scan)
            conn.execute(
                "INSERT INTO done_codes(vehicle_id, unit_id, code, unit_name, text, scan_ts, done_at, kind) VALUES(?,?,?,?,?,?,?,?)",
                (*key[:3], unit.get("name") or "", c.get("text") or "", was, ts, "cleared" if resolved else "past"),
            )
    if len(pending) != open_notes:
        _keep_cleared(conn, vehicle_id, pending)


def _carry_over(conn: sqlite3.Connection, vehicle_id: int, units: list[dict]) -> list[dict]:
    """A partial report (``partial``: one control unit read again, or only the gateway's view): the control units it does NOT name keep what the scan before
    said, marked ``kept`` - a unit that is missing is not a fault that is gone. The units it names replace their old reading; the order stays."""
    before = read(conn, vehicle_id, 1)
    if not before:
        return units
    now = {u["id"]: u for u in units}
    merged = [
        now.pop(u["id"], None) or {**u, "kept": True, "read_ts": u.get("read_ts") or before[0]["ts"]} for u in before[0]["units"]
    ]  # (read_ts: when the unit was really read)
    return merged + list(now.values())


def _derive_codes(conn: sqlite3.Connection, vehicle_id: int, units: list[dict]) -> None:
    """A fault that came with its number only gets the code of the list of the car (a number the list does not know stays the code)."""
    wanted = {(u["id"], c["num"]) for u in units for c in u["codes"] if c.pop("derive", False)}
    known = faultcatalog.lookup(conn, vehicle_id, wanted) if wanted else {}
    for u in units:
        seen: set[str] = set()
        for c in list(u["codes"]):
            if (hit := known.get((u["id"], c.get("num", "")))) and hit["code"] and c["code"] == c["num"]:
                c["code"] = hit["code"]
            if c["code"] in seen:  # (two numbers of one unit with the same code: one row that says how many entries it stands for)
                twin = next(x for x in u["codes"] if x["code"] == c["code"])
                twin["entries"] = twin.get("entries", 1) + c.get("entries", 1)
                u["codes"].remove(c)
            seen.add(c["code"])


def mark_readers(conn: sqlite3.Connection, vehicle_id: int, addons: list[dict]) -> None:
    """Say on the cards of the plugins which one reads the control units (OBD2) of the car and which one brought the fault list: ``diag`` =
    ``{"scan_ts": time of its last scan or None, "list": {"version", "entries", "updated"} or None}`` - nothing for a plugin that does neither."""
    last = conn.execute(
        "SELECT ts, source FROM vehicle_scans WHERE vehicle_id = ? ORDER BY ts DESC, id DESC LIMIT 1", (vehicle_id,)
    ).fetchone()
    info = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,)).fetchone()
    for a in addons:
        name = " ".join(str(a["m"].get("name") or a["m"].get("id") or "").split())
        reads = bool(last and last["source"] and name and (last["source"] == name or last["source"].startswith(name + " ")))
        listed = bool(info and a.get("token_id") and info["token_id"] == a["token_id"])
        if reads or listed:
            a["diag"] = {"scan_ts": last["ts"] if reads else None, "list": faultcatalog.state(conn, vehicle_id) if listed else None}


def _report(row: sqlite3.Row) -> dict:
    try:
        report = json.loads(row["report"])
    except ValueError:
        report = {}
    return {
        "id": row["id"],
        "ts": row["ts"],
        "odometer_km": row["odometer_km"],
        "source": row["source"],
        "n_units": row["n_units"],
        "n_codes": row["n_codes"],
        "units": report.get("units", []) if isinstance(report, dict) else [],
        **{k: v for k, v in (report if isinstance(report, dict) else {}).items() if k in ("values", "note", "partial")},
    }


def read(conn: sqlite3.Connection, vehicle_id: int, limit: int = 20, since: str | None = None) -> list[dict]:
    """The newest scans, newest first (``GET /api/v1/vehicles/<id>/scans``)."""
    args: list = [vehicle_id]
    where = ""
    if since:
        try:
            args.append(_iso(since))
        except ValueError as exc:
            raise ApiError("invalid_value", "'since' must be an ISO time.", 422) from exc
        where = " AND ts > ?"
    args.append(max(1, min(limit, KEEP)))
    rows = conn.execute(f"SELECT * FROM vehicle_scans WHERE vehicle_id = ?{where} ORDER BY ts DESC, id DESC LIMIT ?", args).fetchall()
    return [_report(r) for r in rows]


class Aside:
    """What a person has put aside for a car. ``hidden``: ``(unit, code)`` -> row, never counted again until it is shown again. ``done``: ``(unit, code)`` ->
    the time of the newest scan it was marked done in: that occurrence (and the scans before it) does not count, a LATER scan shows the code again."""

    def __init__(self, conn: sqlite3.Connection, vehicle_id: int):
        rows = conn.execute("SELECT * FROM hidden_codes WHERE vehicle_id = ? ORDER BY hidden_at DESC, code", (vehicle_id,)).fetchall()
        self.hidden = {(r["unit_id"], r["code"]): r for r in rows}
        self.entries = conn.execute(
            "SELECT * FROM done_codes WHERE vehicle_id = ? ORDER BY scan_ts DESC, id DESC", (vehicle_id,)
        ).fetchall()
        self.done: dict[tuple[str, str], str] = {}
        for r in self.entries:
            if r["kind"] in ("done", "hushed"):
                self.done.setdefault((r["unit_id"], r["code"]), r["scan_ts"])

    def covers(self, unit_id: str, code: str, ts: str) -> bool:
        key = (unit_id, code)
        return key in self.hidden or ts <= self.done.get(key, "")

    def strip(self, scan: dict) -> dict:
        """The scan without the faults put aside (what a unit only keeps in memory is not touched)."""
        if not self.hidden and not self.done:
            return scan
        units = [
            {
                **u,
                "codes": [c for c in u["codes"] if not (is_current(c) and self.covers(u["id"], c["code"], u.get("read_ts") or scan["ts"]))],
            }
            for u in scan["units"]
        ]
        return {**scan, "units": units}


def _found(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, code: str, scan_id: int | None) -> tuple[dict, dict, dict] | None:
    """``(scan, unit, code)`` of a fault: in the scan the person looks at, else in the newest that has it."""
    scans = read(conn, vehicle_id, KEEP)
    scans.sort(key=lambda s: s["id"] != scan_id)  # (stable: the chosen one first, the others stay newest first)
    for scan in scans:
        for unit in scan["units"]:
            for c in unit["codes"]:
                if unit["id"] == unit_id and c["code"] == code:
                    return scan, unit, c
    return None


def hide(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, code: str) -> bool:
    """Never show this code of this unit again (until shown again); False when no scan of the car has it. The app only: nothing is cleared in the car."""
    got = _found(conn, vehicle_id, unit_id, code, None)
    if got is None:
        return False
    _scan, unit, c = got
    conn.execute(
        "INSERT OR REPLACE INTO hidden_codes(vehicle_id, unit_id, code, unit_name, text, hidden_at) VALUES(?,?,?,?,?,?)",
        (vehicle_id, unit_id, code, unit.get("name") or "", c.get("text") or "", _now()),
    )
    return True


def unhide(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, code: str) -> None:
    conn.execute("DELETE FROM hidden_codes WHERE vehicle_id = ? AND unit_id = ? AND code = ?", (vehicle_id, unit_id, code))


def mark_done(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, code: str, scan_id: int | None = None) -> bool:
    """This occurrence is dealt with: an entry of its own in *Done*. A later scan that has the code again shows it as new."""
    got = _found(conn, vehicle_id, unit_id, code, scan_id)
    if got is None:
        return False
    scan, unit, c = got
    # (pressed on an earlier scan when the fault has gone since: the entry is about the LAST time it was there, so it is the one the archive shows)
    gone_at = conn.execute(
        "SELECT MAX(scan_ts) FROM done_codes WHERE vehicle_id = ? AND unit_id = ? AND code = ? AND kind IN ('past', 'cleared')",
        (vehicle_id, unit_id, code),
    ).fetchone()[0]
    about = max(scan["ts"], gone_at or "")
    if Aside(conn, vehicle_id).done.get((unit_id, code)) != about:  # (pressed twice: one entry)
        _one_of_each(conn, vehicle_id, unit_id, code, about, ("done", "hushed", "past", "cleared", "gone"))
        conn.execute(
            "INSERT INTO done_codes(vehicle_id, unit_id, code, unit_name, text, scan_ts, done_at) VALUES(?,?,?,?,?,?,?)",
            (vehicle_id, unit_id, code, unit.get("name") or "", c.get("text") or "", about, _now()),
        )
    return True


def undo_done(conn: sqlite3.Connection, vehicle_id: int, entry_id: int) -> None:
    conn.execute("DELETE FROM done_codes WHERE vehicle_id = ? AND id = ? AND kind = 'done'", (vehicle_id, entry_id))


def delete_entry(conn: sqlite3.Connection, vehicle_id: int, what: str, unit_id: str, code: str, entry_id: int = 0, ts: str = "") -> None:
    """Delete ONE row of the list *Done / Hidden*. ``done``: the entry goes, the code stays dealt with. ``gone`` / ``cleared`` / ``stored``: a row the app made
    from the scans does not come back. ``hidden``: the code is no longer hidden - it counts again."""
    if what == "hidden":
        unhide(conn, vehicle_id, unit_id, code)
    elif what == "done":
        conn.execute("UPDATE done_codes SET kind = 'hushed' WHERE vehicle_id = ? AND id = ? AND kind = 'done'", (vehicle_id, entry_id))
    elif what == "cleared":
        conn.execute(
            "UPDATE done_codes SET kind = 'gone' WHERE vehicle_id = ? AND unit_id = ? AND code = ? AND scan_ts = ? AND kind = 'cleared'",
            (vehicle_id, unit_id, code, ts[:32]),
        )
    elif what in ("gone", "stored") and UNIT_ID.fullmatch(unit_id) and CODE.fullmatch(code):
        if (
            what == "gone"
            and conn.execute(
                "UPDATE done_codes SET kind = 'gone' WHERE vehicle_id = ? AND unit_id = ? AND code = ? AND scan_ts = ? AND kind = 'past'",
                (vehicle_id, unit_id, code, ts[:32]),
            ).rowcount
        ):
            return
        conn.execute(
            "INSERT INTO done_codes(vehicle_id, unit_id, code, scan_ts, done_at, kind) VALUES(?,?,?,?,?,?)",
            (vehicle_id, unit_id, code, ts[:32], _now(), what),
        )


def aside_rows(
    scans: list[dict], shown: int, aside: Aside, listed: set[tuple[str, str]]
) -> tuple[dict[str, list[dict]], set[tuple[str, str]]]:
    """The ARCHIVE (*Done / Hidden*) of every control unit, and which listed faults came back out of it. ONE row for each fault that is not listed, saying what
    happened to it LAST: marked done by the person (``done``), deleted from the car (``cleared``), no longer read (``gone``) or hidden for good (``hidden``).
    It is no history: a fault that is read again stands in the list and nowhere else - also one the person had marked done - and is named in the second answer
    (``back``). ``scans``: all kept ones, newest first; ``shown``: the index of the one on the page; ``listed``: ``(unit, code)`` of what the page lists in the
    units. (What a unit only keeps in its memory stands with its faults, not here: ``view``.)"""
    read_at = {
        (u["id"], c["code"]): u.get("read_ts") or scans[shown]["ts"] for u in (scans[shown]["units"] if scans else []) for c in u["codes"]
    }
    # (unit, code) -> ((the reading it is about, how much it says, when it was noted), the row - None: the person removed it from the archive)
    last: dict[tuple[str, str], tuple[tuple[str, int, str], dict | None]] = {}

    def offer(order: tuple[str, int, str], kind: str | None, unit_id: str, code: str, unit_name="", text="", ts="", entry=0) -> None:
        key = (unit_id, code)
        if key not in last or order > last[key][0]:
            row = {"kind": kind, "unit_id": unit_id, "unit_name": unit_name, "code": code, "text": text, "ts": ts, "id": entry}
            last[key] = (order, row if kind else None)

    for r in aside.entries:
        unit_id, code, about = r["unit_id"], r["code"], r["scan_ts"]
        if r["kind"] in ("gone", "hushed"):
            offer((about, 3, r["done_at"]), None, unit_id, code)
        elif r["kind"] == "done":
            offer((about, 2, r["done_at"]), "done", unit_id, code, r["unit_name"], r["text"], r["done_at"], r["id"])
        elif r["kind"] in ("past", "cleared"):  # (gone, written down when the newer scan came)
            kind = "gone" if r["kind"] == "past" else "cleared"
            offer((about, 1, r["done_at"]), kind, unit_id, code, r["unit_name"], r["text"], r["done_at"], r["id"])
    later: dict[
        str, dict
    ] = {}  # unit id -> the next newer scan in which it answered (a unit that did not answer says nothing: its codes are not gone)
    for older in scans:  # (newest first)
        for unit in older["units"]:
            newer = later.get(unit["id"])
            later[unit["id"]] = older
            if newer is None:
                continue
            there = _keys(newer)
            for c in unit["codes"]:
                if is_current(c) and (unit["id"], c["code"]) not in there:
                    offer(
                        (unit.get("read_ts") or older["ts"], 0, newer["ts"]),
                        "gone",
                        unit["id"],
                        c["code"],
                        unit.get("name") or "",
                        c.get("text") or "",
                        newer["ts"],
                    )

    seen: dict[tuple[str, str], str] = {}  # (unit, code) -> the newest reading that had it as a fault
    for scan in scans:
        for unit in scan["units"]:
            for c in unit["codes"]:
                if is_current(c):
                    key = (unit["id"], c["code"])
                    seen[key] = max(seen.get(key, ""), unit.get("read_ts") or scan["ts"])
    out: dict[str, list[dict]] = {}
    back: set[tuple[str, str]] = set()
    for key, ((about, _rank, _noted), row) in last.items():
        if row is None or key in aside.hidden:
            continue
        if key in listed:
            if about < read_at.get(key, ""):
                back.add(key)
            continue
        if about < seen.get(key, ""):
            continue  # (read again after that and its unit not heard of since: the row would not say what happened last)
        if row["kind"] in ("gone", "cleared"):
            row["from_ts"] = about
        elif row["kind"] == "done":
            row["undo"] = key in read_at and aside.done.get(key) == about and read_at[key] <= about
        out.setdefault(key[0], []).append(row)
    for rows in out.values():
        rows.sort(key=lambda r: r["ts"], reverse=True)
        del rows[DONE_MAX:]  # (a hidden code always keeps its row, else it could not be shown again)
    for (unit_id, code), r in aside.hidden.items():
        out.setdefault(unit_id, []).append(
            {
                "kind": "hidden",
                "unit_id": unit_id,
                "unit_name": r["unit_name"],
                "code": code,
                "text": r["text"],
                "ts": r["hidden_at"],
                "id": 0,
            }
        )
    return out, back


def _one_of_each(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, code: str, about: str, kinds: tuple[str, ...]) -> None:
    """The archive keeps what happened LAST to a fault: a new row takes the place of the older ones (of ``kinds``) of the same code - no history is collected."""
    conn.execute(
        f"DELETE FROM done_codes WHERE vehicle_id = ? AND unit_id = ? AND code = ? AND scan_ts < ? AND kind IN ({','.join('?' * len(kinds))})",
        (vehicle_id, unit_id, code, about, *kinds),
    )


def _deleted_memory(scans: list[dict], aside: Aside) -> set[tuple[str, str]]:
    """``(unit, code)`` of the entries a unit only keeps in its memory whose row a person has removed (``stored`` in ``done_codes``): they stay away until the
    code was a fault again."""
    active: dict[tuple[str, str], str] = {}  # the newest scan that had the code as a fault: a removal older than that is over
    for scan in scans:
        for unit in scan["units"]:
            for c in unit["codes"]:
                if is_current(c):
                    active.setdefault((unit["id"], c["code"]), scan["ts"])
    return {
        (r["unit_id"], r["code"])
        for r in aside.entries
        if r["kind"] == "stored" and active.get((r["unit_id"], r["code"]), "") <= r["scan_ts"]
    }


FRESH_HOURS = 48  # a scan older than this is no news any more (a person who switches the message on later, an app that was off)


def fresh(conn: sqlite3.Connection, vehicle_id: int, lang: str = "en", now: datetime | None = None) -> list[dict]:
    """The codes of the newest scan that were NOT in the scan before - what a person is told about (``notify.py``): ``[{"scan", "unit", "code", "text"}]``,
    ``text`` being the words for the message (the title of the catalog, what the plugin says, else nothing). The first scan of a car has nothing to be
    compared with, so it tells nothing; a code that is still there in the next scan is no longer new, one that went and came back is new again. A code the
    unit only keeps in memory (``stored``) is history, not news."""
    got = read(conn, vehicle_id, 2)
    if len(got) < 2:
        return []
    scan, before = got[0], got[1]
    try:
        age = (now or datetime.now(UTC)) - datetime.fromisoformat(scan["ts"])
    except ValueError:
        return []
    if age > timedelta(hours=FRESH_HOURS):
        return []
    aside = Aside(conn, vehicle_id)
    scan, before = aside.strip(scan), aside.strip(before)
    old = _keys(before)
    out = []
    for unit in scan["units"]:
        for c in unit["codes"]:
            if not is_current(c) or (unit["id"], c["code"]) in old:  # (a code a unit only keeps in memory is history, no news)
                continue
            text, detail, _known = headline(c["code"], c.get("text") or "", lang)
            words = "" if text == c["code"] else text + (f" ({detail})" if detail else "")
            out.append({"scan": scan["id"], "unit": unit_title(unit, lang), "unit_id": unit["id"], "code": c["code"], "text": words})
    return out


def unit_view(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, lang: str = "en") -> dict | None:
    """One control unit of the NEWEST scan with fault codes, for the question before its fault memory is cleared (``clear_faults``): ``{"id", "name", "n",
    "scan", "codes": [{"code", "text"}]}``; ``None`` when the newest scan does not have it (or it has no codes): then there is nothing to clear that the person saw."""
    got = read(conn, vehicle_id, 1)
    for unit in got[0]["units"] if got else ():
        if unit["id"] == unit_id and unit["codes"]:
            return {
                "id": unit["id"],
                "name": unit_title(unit, lang),
                "n": len(unit["codes"]),
                "scan": got[0]["id"],
                "codes": [{"code": c["code"], "text": headline(c["code"], c.get("text") or "", lang)[0]} for c in unit["codes"]],
            }
    return None


def family(code: str) -> str | None:
    """``powertrain`` / ``chassis`` / ``body`` / ``network`` for a code that begins with P, C, B or U (the standard families), else None."""
    return FAMILIES.get(code[:1])


def is_current(code: dict) -> bool:
    """Is the fault there now? Every code is, except one the control unit only keeps in its memory (status ``stored``): the page lists that one below the faults
    of its unit, marked, and it counts nowhere as a fault (no alarm, no dot on the tab, not in ``n_open``). A code without a status counts as there - nothing
    says it is not."""
    return code.get("status") != "stored"


def with_aside(conn: sqlite3.Connection, vehicle_id: int, got: list[dict]) -> list[dict]:
    """The scans as the API answers them: every code stays, one put aside says how (``aside``: ``hidden`` / ``done``), and ``n_open`` counts what is there now
    and not put aside - the number every page of the app shows. A plugin that draws the codes elsewhere can show the same."""
    aside = Aside(conn, vehicle_id)
    for scan in got:
        for unit in scan["units"]:
            for c in unit["codes"]:
                if is_current(c) and aside.covers(unit["id"], c["code"], unit.get("read_ts") or scan["ts"]):
                    c["aside"] = "hidden" if (unit["id"], c["code"]) in aside.hidden else "done"
        scan["n_open"] = sum(1 for u in scan["units"] for c in u["codes"] if is_current(c) and "aside" not in c)
    return got


def n_current(units: list[dict]) -> int:
    """How many of the codes in ``units`` are there now (``is_current``)."""
    return sum(1 for u in units for c in u.get("codes", ()) if is_current(c))


def tone(n_codes: int, worst: str | None = None) -> str:
    """The colour of a scan: nothing found is calm (``ok``); permanent codes ask for a look (``overdue``), the rest is ``soon``."""
    if not n_codes:
        return "ok"
    return "overdue" if worst == "static" else "soon"


def _worst(units: list[dict]) -> str | None:
    """The status that matters most among the faults that are there now (``None`` without one)."""
    found = [c.get("status") or "" for u in units for c in u["codes"] if is_current(c)]
    return min(found, key=lambda s: ORDER.get(s, 9)) if found else None


def _keys(scan: dict) -> set[tuple[str, str]]:
    """``(unit, code)`` of every fault that is there in a scan (what a unit only keeps in its memory is not)."""
    return {(u["id"], c["code"]) for u in scan["units"] for c in u["codes"] if is_current(c)}


OPEN_DAYS = 30  # the codes of the newest scan ask for a look this long (Home tile, dot on the tab); the app cannot see the car, so an old scan stops nagging


def has_open(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> bool:
    """Does the NEWEST scan of the car have faults that are there now and is it younger than ``OPEN_DAYS``? One query for one row: the dot on the tab of the
    Security page asks it on every page (the age is looked at first, the report is read only for a scan that is young enough)."""
    row = conn.execute(
        "SELECT * FROM vehicle_scans WHERE vehicle_id = ? ORDER BY ts DESC, id DESC LIMIT 1", (vehicle_id,)
    ).fetchone()  # (the whole row: _report reads it)
    if row is None:
        return False
    try:
        if (now or datetime.now(UTC)) - datetime.fromisoformat(row["ts"]) > timedelta(days=OPEN_DAYS):
            return False
    except ValueError:
        return False
    return bool(n_current(Aside(conn, vehicle_id).strip(_report(row))["units"]))


def attention(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict | None:
    """What the Home tile *Security* says about the newest scan: ``{"scan", "n", "new", "before", "tone", "ts"}`` - the fault codes now there, how many are new
    against the scan before (none when it is the first scan: ``before`` says whether there was one to compare with) and the colour (``tone``). ``None`` when
    there is nothing to say."""
    if not has_open(conn, vehicle_id, now):
        return None
    aside = Aside(conn, vehicle_id)
    got = [aside.strip(s) for s in read(conn, vehicle_id, 2)]
    scan = got[0]
    old = _keys(got[1]) if len(got) > 1 else None
    new = 0 if old is None else len(_keys(scan) - old)
    return {
        "scan": scan["id"],
        "n": n_current(scan["units"]),
        "new": new,
        "before": old is not None,
        "tone": tone(n_current(scan["units"]), _worst(scan["units"])),
        "engine": any(
            unit_kind(u.get("name")) in ("engine", "drive") and n_current([u]) for u in scan["units"]
        ),  # a fault in the engine / drive control unit
        "ts": scan["ts"],
    }


ASKED = "scan.asked"  # per car (settings, ``<prefix>.<car>``): when the person asked the car for a diagnosis - or sent the clearing of a fault memory - and what was newest then
WAIT_MINUTES = 10  # how long the Diagnosis tab waits for the answer to a diagnosis before it says that the car did not answer (the plugin polls, the car reads)


def mark(conn: sqlite3.Connection, vehicle_id: int) -> tuple[int, str]:
    """``(newest id, newest time)`` of the scans of a car now: what comes after it answers a request (``answered``)."""
    row = conn.execute("SELECT MAX(id) AS n, MAX(ts) AS t FROM vehicle_scans WHERE vehicle_id = ?", (vehicle_id,)).fetchone()
    return row["n"] or 0, row["t"] or ""


def answered(conn: sqlite3.Connection, vehicle_id: int, note: dict) -> bool:
    """Is there a scan that answers the request: stored after it and not older than what was there then (a report a plugin kept while it was offline is no answer)."""
    return (
        conn.execute(
            "SELECT 1 FROM vehicle_scans WHERE vehicle_id = ? AND id > ? AND ts >= ?", (vehicle_id, note["after"], note["after_ts"])
        ).fetchone()
        is not None
    )


def ask(
    conn: sqlite3.Connection,
    vehicle_id: int,
    kind: str = "scan",
    now: datetime | None = None,
    rid: int | None = None,
    before: tuple[int, str] | None = None,
) -> None:
    """The person asked the car for a diagnosis (``kind`` ``scan``) or sent the clearing of a fault memory (``clear``): the scans there are so far are no longer
    what the Diagnosis tab shows as news - it waits for the NEWEST one (``phase``). What is written down is the scan that is the newest at this moment, not only
    the time: the clock of a plugin may differ from ours, a scan that is STORED after the request is the answer. ``rid`` is the row of the request log (``scanlog``) that belongs to it."""
    newest, newest_ts = before or mark(conn, vehicle_id)
    when = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    db.set_setting(conn, f"{ASKED}.{vehicle_id}", f"{when}|{newest}|{kind if kind == 'clear' else 'scan'}|{rid or ''}|{newest_ts}")


def begun(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> None:
    """The plugin of the live connection says that it has started to read. After a press of *Scan* the request is noted already; a plugin that reads at once after
    *Connect* notes it here, so the scan it delivers is shown as the result of this diagnosis."""
    note = asked(conn, vehicle_id)
    if note is not None and not answered(conn, vehicle_id, note) and stage(conn, vehicle_id, now)["phase"] in ("waiting", "cleared"):
        return  # a request is open: the scan that is coming answers it (one the tab has given up on is not: this reading is a new one)
    rid = scanlog.request(conn, vehicle_id, "full", "system", scanlog.context(conn, vehicle_id), True, "", now)
    ask(conn, vehicle_id, "scan", now, rid)


def asked(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """What ``ask`` wrote down - ``{"ts", "when", "after", "kind", "rid"}`` - or ``None`` (nothing asked yet, or a note that cannot be read)."""
    parts = (db.get_setting(conn, f"{ASKED}.{vehicle_id}", "") or "").split("|")
    try:
        when, after = datetime.fromisoformat(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    rid = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else None
    return {
        "ts": parts[0],
        "when": when,
        "after": after,
        "kind": "clear" if parts[2:3] == ["clear"] else "scan",
        "rid": rid,
        "after_ts": parts[4] if len(parts) > 4 else "",
    }


def unanswered(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """The note of a diagnosis no scan has answered yet (``asked``), else ``None`` - what was read stays when the connection ends."""
    note = asked(conn, vehicle_id)
    if note is None or note["kind"] != "scan":
        return None
    return None if answered(conn, vehicle_id, note) else note


CLEARED = (
    "scan.cleared"  # per car (settings): ``{unit: time the clearing was sent}`` - until that control unit is read again (``note_clearing``)
)
CLEARED_DAYS = 7  # a unit not read again after this long: the note is dropped


def cleared(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict[str, str]:
    """The control units a clearing was sent to that have not been read since: ``{unit id: when it was sent}``."""
    try:
        got = json.loads(db.get_setting(conn, f"{CLEARED}.{vehicle_id}", "") or "{}")
        limit = (now or datetime.now(UTC)) - timedelta(days=CLEARED_DAYS)
        return {unit: at for unit, at in got.items() if _when(at) > limit}
    except (ValueError, TypeError, AttributeError):
        return {}


def _keep_cleared(conn: sqlite3.Connection, vehicle_id: int, notes: dict[str, str]) -> None:
    db.set_setting(conn, f"{CLEARED}.{vehicle_id}", json.dumps(notes, separators=(",", ":")) if notes else None)


def note_clearing(conn: sqlite3.Connection, vehicle_id: int, units: list[str], now: datetime) -> dict[str, str]:
    """A clearing is about to be sent to these control units. Until one is read again the page says so (its old state is not shown as news), and what that
    reading no longer has is filed as resolved by the clearing (``_remember``). Returns the notes as they were, for ``forget_clearing``."""
    before = cleared(conn, vehicle_id, now)
    _keep_cleared(conn, vehicle_id, {**before, **dict.fromkeys(units, now.isoformat(timespec="seconds"))})
    return before


def forget_clearing(conn: sqlite3.Connection, vehicle_id: int, units: list[str], before: dict[str, str]) -> None:
    """The plugin did not take the clearing on: these units are as before."""
    notes = {unit: at for unit, at in cleared(conn, vehicle_id).items() if unit not in units}
    _keep_cleared(conn, vehicle_id, {**notes, **{unit: before[unit] for unit in units if unit in before}})


WITHDRAWN = "scan.withdrawn"  # per car (settings): ``{"for": <the time of the request>, "reason"}`` - the plugin gave the open request back (``withdraw``)
CLEAR_WAIT_HOURS = 6  # a clearing nothing came back for after this long is "not confirmed - read again" (the plugin may be gone, the car off, the order lost)
WITHDRAW_WORDS = {
    "clear_faults": "clear",
    "scan": "scan",
    "all": None,
}  # what a plugin may give back: the open clearing, the open diagnosis, whatever is open


def withdraw(conn: sqlite3.Connection, vehicle_id: int, what: object, reason: object = "", now: datetime | None = None) -> bool:
    """A plugin gives back the request that is open - the order ran out in the plugin, the ignition went off, the control unit refused (feature ``scan-withdraw``).
    Only an OPEN request can be given back (nothing was stored after it); a word nobody knows, or nothing open of that kind, changes nothing. A request that is given back
    confirms nothing: the tab says so and asks to read again. ``True`` when something was given back."""
    if not isinstance(what, str) or what not in WITHDRAW_WORDS:
        return False
    note = asked(conn, vehicle_id)
    if note is None or (WITHDRAW_WORDS[what] is not None and WITHDRAW_WORDS[what] != note["kind"]):
        return False
    if answered(conn, vehicle_id, note):
        return False  # (a scan came after the request: that is the result)
    why = _text(reason, 120) if isinstance(reason, str) else ""
    if note["kind"] == "clear":  # (nothing was cleared: the units of this request are as before)
        _keep_cleared(conn, vehicle_id, {unit: at for unit, at in cleared(conn, vehicle_id, now).items() if at != note["ts"]})
    db.set_setting(
        conn, f"{WITHDRAWN}.{vehicle_id}", json.dumps({"for": note["ts"], "reason": why}, ensure_ascii=False, separators=(",", ":"))
    )
    scanlog.finish(conn, vehicle_id, note["rid"], "withdrawn", why, now)
    return True


def withdrawn(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """``{"reason"}`` when the request that is open was given back by the plugin, else ``None`` (a newer request is another one)."""
    note = asked(conn, vehicle_id)
    try:
        got = json.loads(db.get_setting(conn, f"{WITHDRAWN}.{vehicle_id}", "") or "null")
    except ValueError:
        return None
    return {"reason": str(got.get("reason") or "")} if note is not None and isinstance(got, dict) and got.get("for") == note["ts"] else None


def discard(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """The person throws the open request away (*Discard*): the tab is calm again and shows the scans there are. ``True`` when there was one."""
    note = asked(conn, vehicle_id)
    had = note is not None
    if note is not None:
        scanlog.finish(conn, vehicle_id, note["rid"], "discarded")
    db.set_setting(conn, f"{ASKED}.{vehicle_id}", None)
    db.set_setting(conn, f"{WITHDRAWN}.{vehicle_id}", None)
    return had


STATE = "scan.state"  # per car (settings, ``<prefix>.<car>``): what a plugin last said about the diagnosis that runs (``put_state``) - only the newest
STATES = ("waiting", "reading", "done", "refused", "aborted", "no_contact", "cancelled")
ENDED = (
    "no_contact",
    "refused",
    "aborted",
    "cancelled",
)  # the plugin says that the diagnosis brings no result: the wait ends at once and says why
STEPS = ("ids", "dtc", "ident")  # what a plugin does: it looks for the control units, reads their fault codes, reads their data
UNIT_STATES = ("pending", "reading", "read", "failed")
MAX_BEAT_S = 900  # the longest period between two words of a plugin that the app believes (``heartbeat`` / ``interval_s``)
MAX_WAIT_S = 3600  # the clock of the tile: the seconds until the car is expected to be in touch
COUNT = re.compile(r"\d{1,3}(?:/\d{1,3})?")  # how far a step is: "3/11", or a number
STEP_WORDS = {"ids": "scan.ph.ids", "dtc": "scan.ph.dtc", "ident": "scan.ph.ident"}
UNIT_WORDS = {"pending": "scan.lv.pending", "reading": "scan.lv.reading", "failed": "scan.lv.failed"}
END_WORDS = {
    "no_contact": ("scan.end.no_contact", "scan.end.no_contact_sub"),
    "refused": ("scan.end.refused", "scan.end.refused_sub"),
    "aborted": ("scan.end.aborted", "scan.end.aborted_sub"),
    "cancelled": ("scan.end.cancelled", "scan.end.cancelled_sub"),
}


def clean_state(raw: dict) -> dict:
    """What a plugin says about the diagnosis that runs (``POST .../scan-state``), as the app keeps it: ``{"state", "left", "overdue", "step", "n", "units"}``. Every key is
    optional and nothing here is an error - it is news of the moment, not a record: what cannot be read is left out, a state nobody knows is *reading*."""
    state: dict = {"state": raw["state"] if raw.get("state") in STATES else "reading"}
    if (left := _number(raw.get("expected_in_s"), 0, MAX_WAIT_S)) is not None:
        state["left"] = int(left)
    if raw.get("overdue") is True:
        state["overdue"] = True
    if raw.get("phase") in STEPS:
        state["step"] = raw["phase"]
    n = raw.get("n")
    count = _text(n, 8).replace(" ", "") if isinstance(n, str | int) and not isinstance(n, bool) else ""
    if COUNT.fullmatch(count):
        state["n"] = count
    units: list[dict] = []
    for item in raw["units"][:MAX_UNITS] if isinstance(raw.get("units"), list) else ():
        uid = _text(item.get("id"), 16).replace(" ", "") if isinstance(item, dict) else ""
        if not UNIT_ID.fullmatch(uid) or any(u["id"] == uid for u in units):
            continue
        unit: dict = {"id": uid}
        if name := _text(item.get("name"), 60):
            unit["name"] = name
        codes = _number(item.get("codes"), 0, 999)
        if codes is not None:
            unit["codes"] = int(codes)
        unit["state"] = item["state"] if item.get("state") in UNIT_STATES else ("read" if codes is not None else "reading")
        units.append(unit)
    if units:
        state["units"] = units
    if isinstance(raw.get("reason"), str) and NAME.fullmatch(
        raw["reason"]
    ):  # (optional, announced by ``scan-progress``: why the plugin is in this state - a code, never a text)
        state["reason"] = raw["reason"]
    prog = raw.get("progress")
    if isinstance(prog, dict):
        done, total = _number(prog.get("done"), 0, 999), _number(prog.get("total"), 1, 999)
        if done is not None and total is not None:
            state["progress"] = {"done": int(min(done, total)), "total": int(total)}
    beat = _number(raw.get("heartbeat"), 1, MAX_BEAT_S) if not isinstance(raw.get("heartbeat"), bool) else None
    if beat is None:
        beat = _number(raw.get("interval_s"), 1, MAX_BEAT_S) if not isinstance(raw.get("interval_s"), bool) else None
    if beat is not None:  # how often the plugin says a word while it works: silence for longer than that (plus a margin) is a stall
        state["beat"] = int(beat)
    return state


def put_state(conn: sqlite3.Connection, vehicle_id: int, data: object, now: datetime | None = None) -> None:
    """Keep what a plugin says about the diagnosis that runs - only the newest, with the moment it ARRIVED by our clock (the clock of a plugin may differ)."""
    if not isinstance(data, dict):
        raise ApiError("invalid_value", "The body must be an object (state, expected_in_s, phase, n, units).", 422)
    if "withdraw" in data:  # (the plugin gives the open request back: nothing else in the body counts)
        withdraw(conn, vehicle_id, data["withdraw"], data.get("reason"), now)
        return
    state = clean_state(data)
    state["at"] = (now or datetime.now(UTC)).isoformat(timespec="seconds")
    note = asked(conn, vehicle_id)
    if (
        "units" not in state and note is not None and note["kind"] == "scan"
    ):  # what was read so far is kept when a later word has none (an end brings none)
        before = _progress(conn, vehicle_id, note)
        if before and before.get("units"):
            state["units"] = before["units"]
    db.set_setting(conn, f"{STATE}.{vehicle_id}", json.dumps(state, ensure_ascii=False, separators=(",", ":")))
    if (
        note is not None and note["kind"] == "scan" and _when(state["at"]) >= note["when"]
    ):  # (the request log: the first word is the pick-up)
        scanlog.state(conn, vehicle_id, note["rid"], state, now)


def _when(text: str) -> datetime:
    at = datetime.fromisoformat(text)
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def _progress(conn: sqlite3.Connection, vehicle_id: int, note: dict) -> dict | None:
    try:
        got = json.loads(db.get_setting(conn, f"{STATE}.{vehicle_id}", "") or "null")
        at = _when(got["at"])
    except (ValueError, TypeError, KeyError):
        return None
    return got if at >= note["when"] else None  # (a report that came before the request is the one of an older diagnosis)


def progress(conn: sqlite3.Connection, vehicle_id: int) -> dict | None:
    """What a plugin said about the diagnosis the person BEGAN (``put_state``), or ``None``: nothing came after the request, or what is being asked is the clearing of a fault
    memory (that has its way of its own). Meant for the time the tab waits (``phase``: ``waiting``, ``silent``) - a scan stored after the request is the result and says it all."""
    note = asked(conn, vehicle_id)
    return _progress(conn, vehicle_id, note) if note is not None and note["kind"] == "scan" else None


def clock(state: dict | None, now: datetime | None = None) -> int | None:
    """The seconds the clock of the tile *Waiting for the car* shows now: what the plugin expected when it reported (``expected_in_s``), less the time since the report ARRIVED.
    ``None`` without an expectation (or when the state is another one), 0 when the contact is overdue."""
    if not state or state.get("state") != "waiting" or "left" not in state:
        return None
    if state.get("overdue"):
        return 0
    return max(0, state["left"] - int(((now or datetime.now(UTC)) - _when(state["at"])).total_seconds()))


def live(state: dict | None, t, lang: str = "en", now: datetime | None = None) -> dict | None:
    """What the tile of a diagnosis that runs says of ``progress``, in words: ``{"state", "clock", "clock_text", "step", "units", "end"}`` - ``clock`` the seconds the browser counts down
    (0: overdue, ``None``: nothing expected), ``step`` what the plugin does now (*Reading fault codes · 3/11*), ``units`` the control units it has found so far with what it knows of
    each (``title``, ``icon``, ``text``, ``tone``), ``end`` the title and the words of a diagnosis that ends without a result."""
    if not state:
        return None
    secs = clock(state, now)
    out: dict = {
        "state": state["state"],
        "clock": secs,
        "clock_text": "" if secs is None else (f"{secs // 60}:{secs % 60:02d}" if secs else "…"),
        "step": "",
        "units": [],
        "partial": [],
        "end": None,
    }
    out["partial"] = _unit_rows(state, t, lang)  # (what was read so far: shown as incomplete when the plugin stops, ``partial_units``)
    if state["state"] in ENDED:
        out["end"] = tuple(t(key) for key in END_WORDS[state["state"]])
        return out
    if state.get("step"):
        out["step"] = t(STEP_WORDS[state["step"]]) + (f" · {state['n']}" if state.get("n") else "")
    out["units"] = out["partial"]
    return out


def _unit_rows(state: dict, t, lang: str) -> list[dict]:
    """The control units of a word of the plugin as the tile shows them: ``title``, ``icon``, ``text`` (how many codes, or that it is being read), ``tone``."""
    rows: list[dict] = []
    for u in state.get("units", ()):
        codes = u.get("codes")
        if u["state"] == "read":
            text = "" if codes is None else (t("scan.none_b") if not codes else (t("scan.one_b") if codes == 1 else t("scan.n_b", n=codes)))
            shade = "" if codes is None else tone(codes)
        else:
            text, shade = t(UNIT_WORDS[u["state"]]), "soon" if u["state"] == "failed" else ""
        rows.append({"title": unit_title(u, lang), "icon": unit_icon(u.get("name")), "text": text, "tone": shade})
    return rows


PICKUP_S = 180  # a plugin that reported before and says nothing at all for this long after the request has not taken it up
SENT_QUIET_S = 45  # sent, and no word of the plugin yet: from here the tile says so (and offers to send again)
STALL_S = 180  # a plugin that reported and then says nothing for this long (plus what it announced: ``heartbeat``) has stopped
SLOW_CAP_S = {"full": 1800, "quick": 600}  # a plugin that keeps reporting is waited for this long at most (from the request)


def stage(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict:
    """Where the Diagnosis tab of a car stands, and how far the request has come: ``{"phase", "stage", "reason", "elapsed", "progress", "quiet"}``. ``phase`` is the old word
    of ``phase`` (nothing else changes for the page); ``stage`` is finer: ``sent`` (no word of the plugin yet), ``taken_up`` (the plugin said *waiting*), ``reading`` (it works - with
    ``progress`` ``{"done", "total"}`` when it said how far), ``stalled`` (it reported and then fell silent), ``never_picked_up`` (it never said a word although it did for earlier
    requests), ``no_sign`` (a plugin that never reports its state said nothing for ``WAIT_MINUTES``), ``too_slow`` (it kept reporting, but beyond ``SLOW_CAP_S``), ``ended`` (it
    said that nothing will come), ``withdrawn``, ``done`` and the quiet ones of the other phases. ``reason`` is a code (a plugin's own ``reason``, or ours), ``quiet`` is true while
    the request is sent and the plugin has not said a word for ``SENT_QUIET_S``. A request that ended without a result is written to the request log (``scanlog``) here, once."""
    now = now or datetime.now(UTC)
    out = {"phase": "none", "stage": "", "reason": "", "elapsed": 0, "progress": None, "quiet": False}
    newest = conn.execute("SELECT MAX(id) AS n FROM vehicle_scans WHERE vehicle_id = ?", (vehicle_id,)).fetchone()["n"]
    note = asked(conn, vehicle_id)
    if note is None:
        return out | {"phase": "none" if newest is None else "ready"}
    out["elapsed"] = max(0, int((now - note["when"]).total_seconds()))
    if answered(conn, vehicle_id, note):
        return out | {"phase": "done", "stage": "done"}
    if (gone := withdrawn(conn, vehicle_id)) is not None:
        return out | {"phase": "withdrawn", "stage": "withdrawn", "reason": gone["reason"]}
    if note["kind"] == "clear":
        if now - note["when"] >= timedelta(hours=CLEAR_WAIT_HOURS):
            scanlog.finish(conn, vehicle_id, note["rid"], "unconfirmed", "", now)
            return out | {"phase": "unconfirmed", "stage": "unconfirmed"}
        return out | {"phase": "cleared", "stage": "cleared"}

    def silent(why: str, code: str) -> dict:
        done = {"ended": "error", "stalled": "silent_stalled", "too_slow": "silent_stalled"}.get(why, "silent_never_picked_up")
        scanlog.finish(conn, vehicle_id, note["rid"], done, code, now)
        return out | {"phase": "silent", "stage": why, "reason": code, "progress": (said or {}).get("progress")}

    said = _progress(conn, vehicle_id, note)
    if said is not None and said.get("state") in ENDED:
        return silent("ended", said.get("reason") or said["state"])
    if said is None:
        seen = note["rid"] is not None and scanlog.seen_plugin_state(conn, vehicle_id)
        limit = PICKUP_S if seen else WAIT_MINUTES * 60
        if out["elapsed"] >= limit:
            return silent("never_picked_up" if seen else "no_sign", "never_picked_up" if seen else "no_sign")
        return out | {"phase": "waiting", "stage": "sent", "quiet": seen and out["elapsed"] >= SENT_QUIET_S}
    out["progress"] = said.get("progress")
    if out["elapsed"] >= SLOW_CAP_S.get(scanlog.kind_of(conn, vehicle_id, note["rid"]), SLOW_CAP_S["full"]):
        return silent("too_slow", "too_slow")
    quiet = int((now - _when(said["at"])).total_seconds())
    allowed = max(STALL_S, 2 * said.get("beat", 0)) + (said.get("left", 0) if said["state"] == "waiting" and not said.get("overdue") else 0)
    if quiet >= allowed:
        return silent("stalled", said.get("reason") or "stalled")
    return out | {"phase": "waiting", "stage": "taken_up" if said["state"] == "waiting" else "reading", "reason": said.get("reason") or ""}


def phase(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> str:
    """Where the Diagnosis tab of a car stands. A diagnosis is what the person BEGINS: until then the tab is calm and waits, and the fault codes of a scan that
    is older than the request are not passed off as the state of the car now. ``none`` - no scan yet; ``ready`` - scans exist, none was asked for; ``waiting`` - asked,
    the answer is not there yet (the plugin may be reading: a plugin that keeps reporting is waited for); ``withdrawn`` - the plugin gave the request back; ``unconfirmed`` - a
    clearing nothing came back for in ``CLEAR_WAIT_HOURS``; ``silent`` - asked, and no sign of life: the plugin never took it up (``PICKUP_S``, ``WAIT_MINUTES`` for one that never
    reports its state) or fell silent while reading (``STALL_S``), or it said that the diagnosis brings none (``ENDED``); ``cleared`` - a fault memory was cleared and no scan has
    come since; ``done`` - a scan was stored after the request: that is the result. The finer word is ``stage``."""
    return stage(conn, vehicle_id, now)["phase"]


def stage_words(st: dict, said: dict | None, t, when: str, ctx: dict | None = None, kind: str = "full") -> dict:
    """What the tile of a request that is open or ended without a result says, by ``stage``: ``{"title", "sub", "resend", "drove"}``. ``sub`` ends with the REASON for a request that
    got no answer; ``resend`` is true when *Send again* belongs on the tile (a request nothing came back for, or one the plugin has not taken up although it should have by now);
    ``drove`` is the hint for a full search that was started while the car was driving."""
    mins = max(1, st["elapsed"] // 60)
    step = ""
    if said and said.get("progress"):
        step = t("scx.progress", done=said["progress"]["done"], total=said["progress"]["total"])
    out = {"title": "", "sub": "", "resend": False, "again": False, "why": "", "drove": bool((ctx or {}).get("driving")) and kind == "full"}
    name = st["stage"]
    if st["phase"] == "waiting":
        if name == "sent":
            out["title"], out["sub"] = (
                (t("scx.sent_quiet"), t("scx.sent_quiet_sub", when=when, secs=st["elapsed"]))
                if st["quiet"]
                else (t("scx.sent"), t("scx.sent_sub", when=when))
            )
            out["resend"] = st["quiet"]
            out["again"] = st["quiet"] and kind == "full"
        elif name == "taken_up":
            out["title"], out["sub"] = t("scx.taken"), t("scx.taken_sub", when=when)
        else:
            out["title"] = t("scan.wait")
            out["sub"] = " · ".join(x for x in (live(said, t).get("step") if said else "", step) if x) or t("scan.wait_sub", when=when)
        if st["reason"] and name != "sent":  # what holds the plugin up, in its own word
            out["why"] = scanlog.reason_text(st["reason"], t)
            out["sub"] = f"{out['sub']} · {out['why']}"
        return out
    if st["phase"] != "silent":
        return out
    out["resend"], out["again"] = True, kind == "full"
    why = scanlog.reason_text(st["reason"], t) if st["reason"] else ""
    if name == "stalled":
        done = partial_units(said)
        out["title"] = t("scx.stalled")
        out["sub"] = t("scx.stalled_sub", min=mins, when=when) + (
            " " + t("scx.stalled_read", read=done["read"], total=done["total"]) if done else ""
        )
    elif name == "never_picked_up":
        out["title"], out["sub"] = t("scx.never"), t("scx.never_sub", when=when, min=mins)
    elif name == "too_slow":
        out["title"], out["sub"] = t("scx.slow"), t("scx.slow_sub", min=mins)
    elif name == "ended" and said and (end := live(said, t)["end"]):  # the plugin said that nothing will come
        out["title"], out["sub"] = end
    else:  # no_sign
        out["title"], out["sub"] = t("scan.silent"), t("scan.silent_sub", when=when)
    if why and st["reason"] not in (
        "never_picked_up",
        "stalled",
        "too_slow",
        (said or {}).get("state"),
    ):  # (the words above say it already)
        out["sub"] += " " + t("scx.reason", why=why)
    return out


def partial_units(state: dict | None) -> dict | None:
    """What a plugin had read when it stopped (``silent``): the control units of its last word that are ``read``, ``{"read", "total", "units"}`` - ``units`` as ``live`` makes them.
    Only for showing, clearly as incomplete: it is not a scan, is never stored as one and counts for no fault counter and no message. ``None`` when nothing was read."""
    units = [u for u in (state or {}).get("units", ()) if u.get("state") == "read"]
    return {"read": len(units), "total": len((state or {}).get("units", ()))} if units else None


def tab_phase(
    conn: sqlite3.Connection, vehicle_id: int, shown: dict | None, selected: int | None, can_ask: bool, state: dict | None = None
) -> str:
    """``phase`` for the page. A person who cannot begin a diagnosis (no plugin that reads, no right to manage) sees the newest scan as it is (``done``); a scan chosen
    from the list is shown as it is too, but it is an ``earlier`` one unless it is the result of the diagnosis that was begun."""
    state = (state or stage(conn, vehicle_id))["phase"] if can_ask else ("done" if shown else "none")
    if shown and selected is not None:
        return "done" if state == "done" and shown["list"][0]["current"] else "earlier"
    return state


def view(conn: sqlite3.Connection, vehicle_id: int, selected: int | None = None) -> dict | None:
    """What the Security page shows: the chosen scan (the newest when none is chosen) with the faults that are there now, every one marked *new* or *still there*
    against the scan before, the ones that are *gone* since then, per control unit what it only keeps in memory without the fault being there (``stored``,
    listed below its faults, counted nowhere as a fault) and its *archive* (one row for each fault that is not there now, ``aside_rows``), and
    the list of the scans. ``None`` while no scan was ever delivered."""
    aside = Aside(conn, vehicle_id)
    raw = read(conn, vehicle_id, KEEP)
    scans = [aside.strip(s) for s in raw]
    if not scans:
        return None
    i = next((n for n, s in enumerate(scans) if s["id"] == selected), 0)
    scan, before = scans[i], (scans[i + 1] if i + 1 < len(scans) else None)
    old = _keys(before) if before else set()
    counted = {u["id"]: len(u["codes"]) for u in raw[i]["units"]}  # (all of them: clearing a unit clears the hidden ones too)
    pending = cleared(
        conn, vehicle_id
    )  # (the units a clearing was sent to and that were not read again: only the newest scan says something about them)
    units: list[dict] = []
    listed = faultcatalog.lookup(
        conn, vehicle_id, {(u["id"], c["num"]) for u in scan["units"] for c in u["codes"] if c.get("num")}
    )  # (the fault texts the plugin of the car delivered: they come first)
    info = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,)).fetchone() if listed else None
    removed = _deleted_memory(raw, aside)

    def row(unit_id: str, c: dict, change: str | None) -> dict:
        status = c.get("status") or ""
        return {
            **c,
            "status": status,
            "tone": TONE.get(status, ""),
            "family": family(c["code"]),
            **({"listed": listed[(unit_id, c["num"])]} if (unit_id, c.get("num")) in listed else {}),
            "change": change,
        }

    for unit in scan["units"]:
        codes = [
            row(unit["id"], c, None if before is None else ("same" if (unit["id"], c["code"]) in old else "new"))
            for c in sorted((c for c in unit["codes"] if is_current(c)), key=lambda c: (ORDER.get(c.get("status") or "", 9), c["code"]))
        ]
        read_at = unit.get("read_ts") or scan["ts"]
        stored = [
            {**row(unit["id"], c, None), "archived": True}
            for c in sorted(unit["codes"], key=lambda c: c["code"])
            if not is_current(c) and not aside.covers(unit["id"], c["code"], read_at) and (unit["id"], c["code"]) not in removed
        ]
        units.append(
            {
                **unit,
                "codes": codes,
                "stored": stored,
                "n_all": counted.get(unit["id"], 0),
                "cleared_at": pending.get(unit["id"]) if i == 0 else None,
            }
        )
    aside_of, back = aside_rows(raw, i, aside, {(u["id"], c["code"]) for u in units for c in (*u["codes"], *u["stored"])})
    for u in units:
        u["aside"] = aside_of.get(u["id"], [])
        for c in u["codes"]:
            c["back"] = (u["id"], c["code"]) in back  # (it was done, deleted or gone and is read again)
    now = _keys(scan)
    names = {u["id"]: u.get("name") or "" for u in before["units"]} if before else {}
    gone = (
        sorted(
            ({"unit": names.get(uid) or uid, "unit_id": uid, "unit_name": names.get(uid, ""), "code": code} for uid, code in old - now),
            key=lambda g: (g["unit"], g["code"]),
        )
        if before
        else []
    )
    n_now = n_current(scan["units"])
    return {
        "scan": {**scan, "units": units, "n_codes": n_now},
        "catalog_by": (deliverer(conn, info["token_id"]) or "") if info else "",  # (the plugin whose fault list explains some of the codes)
        "tone": tone(n_now, _worst(scan["units"])),
        "before": {"id": before["id"], "ts": before["ts"]} if before else None,
        "new": sum(1 for u in units for c in u["codes"] if c["change"] == "new"),
        "cleared": i == 0 and any(u["cleared_at"] for u in units),
        "same": sum(1 for u in units for c in u["codes"] if c["change"] == "same"),
        "gone": gone,
        "others": [
            r for unit_id, rows in aside_of.items() if unit_id not in {u["id"] for u in units} for r in rows
        ],  # (units that did not answer)
        "all": [r for rows in aside_of.values() for r in rows],  # (the whole archive, for a page without control units)
        "list": [
            {
                "id": s["id"],
                "ts": s["ts"],
                "n_codes": n_current(s["units"]),
                "n_units": s["n_units"],
                "tone": tone(n_current(s["units"]), _worst(s["units"])),
                "current": s["id"] == scan["id"],
            }
            for s in scans
        ],
    }


# The names a plugin should use for what a freeze frame and the live values usually hold (the unit stands at the end of the name): they get a word in the
# language of the page and the units of the person. Any other name is shown as it was written.
KNOWN_VALUES = {
    "rpm": "rpm",
    "speed_kmh": "speed",
    "coolant_temp_c": "temp",
    "intake_temp_c": "temp",
    "oil_temp_c": "temp",
    "ambient_temp_c": "temp",
    "load_pct": "pct",
    "throttle_pct": "pct",
    "fuel_trim_pct": "pct",
    "fuel_level_pct": "pct",
    "map_kpa": "kpa",
    "baro_kpa": "kpa",
    "voltage_v": "volt",
    "battery_12v_v": "volt",
    "battery_12v_pct": "pct",
    "odometer_km": "dist",
}


def _shown(name: str, value: float | str, u, fnum) -> str:
    """One value in the words of a person: the unit of its kind, converted to the units of the app (speed, temperature, distance)."""
    if isinstance(value, str):
        return value
    kind = KNOWN_VALUES.get(name)
    if kind == "speed":
        return f"{fnum(u.d(value))} {u.speed_unit}"
    if kind == "temp":
        return f"{fnum(u.t(value))} {u.temp_unit}"
    if kind == "dist":
        return f"{fnum(u.d(value))} {u.dist_unit}"
    unit = {"rpm": " rpm", "pct": " %", "kpa": " kPa", "volt": " V"}.get(kind or "", "")
    return f"{fnum(value, 1 if kind in ('volt',) or (abs(value) < 100 and value != int(value)) else 0)}{unit}"


def _tile(name: str, value: float | str, u, fnum, t) -> tuple[str, str, str]:
    """A value of a freeze frame as a tile: ``(label, figure, unit)`` - 2,050 rpm -> ("Engine speed", "2,050", "rpm"). A value that is a text has no unit."""
    shown = _shown(name, value, u, fnum)
    figure, _, unit = shown.rpartition(" ")
    if isinstance(value, str) or not figure:
        figure, unit = shown, ""
    return _label(name, t), figure, unit


def _label(name: str, t) -> str:
    key = f"scan.v.{name}"
    text = t(key)
    return text if text != key else name.replace("_", " ").capitalize()


def _hours(span, fnum) -> str:
    """``[0.5, 3]`` -> ``0.5-3 h`` in the way the person reads numbers (one value when both are the same)."""
    try:
        low, high = float(span[0]), float(span[1])
    except (TypeError, ValueError, IndexError):
        return ""
    one = lambda x: fnum(x, 0 if x == int(x) else 1)  # noqa: E731
    return f"{one(low)} h" if low == high else f"{one(low)}-{one(high)} h"


def _unit_facts(info: dict, t) -> list[tuple[str, str]]:
    """What the page shows of the data of a control unit (``info``), as ``(label, value)``: the part number, the software and the hardware - what a unit is
    looked up by. Everything else a plugin reads stays stored with the scan."""
    return [(t(f"scan.i.{k}"), info[k]) for k in UNIT_SHOWN if info.get(k)]


FLAG_ICON = {
    "mil": "engine-outline",
    "emissions_relevant": "cloud-outline",
    "drive_cycle_required": "route",
    "limp_mode_possible": "car-speed-limiter",
}
FLAG_TONE = {"mil": "soon", "limp_mode_possible": "warn"}  # what the notes of a code may light up (the symbol of the note takes the colour)
REPAIR_TONE = {"easy": "ok", "medium": "soon", "hard": "warn"}


def explain(known: dict, t, fnum) -> dict:
    """What the catalog tells about a code, in the words of the page, for the *Details* of a card: the description, the common causes (with how likely they
    are), the symptoms, the notes the flags give and a first hint on the repair."""
    repair = known.get("repair") or {}
    bits = []  # the hint on the repair, one chip each: how hard it is, how long it takes, whether one can do it oneself
    if repair.get("difficulty"):
        bits.append(
            {
                "icon": "toolbox-outline" if repair["difficulty"] == "shop_only" else "wrench-outline",
                "text": t(f"fc.diff.{repair['difficulty']}"),
                "tone": REPAIR_TONE.get(repair["difficulty"], ""),
            }
        )
    if repair.get("hours"):
        bits.append({"icon": "timer-outline", "text": _hours(repair["hours"], fnum), "tone": ""})
    if repair.get("diy") and repair.get("difficulty") != "shop_only":
        bits.append({"icon": "check", "text": t("fc.diy"), "tone": "ok"})
    return {
        "description": known["description"],
        "causes": [
            (c["text"], t(f"fc.lik.{c['likelihood']}"), c["likelihood"]) for c in known["causes"]
        ],  # (the words, how likely in words, how likely as a key: the bars)
        "symptoms": known["symptoms"],
        "notes": [
            {"icon": FLAG_ICON.get(f, "information-outline"), "text": t(f"fc.flag.{f}"), "tone": FLAG_TONE.get(f, "")}
            for f in known["flags"]
        ],
        "repair": " · ".join(b["text"] for b in bits),
        "repair_bits": bits,
    }


def headline(code: str, said: str, lang: str) -> tuple[str, str, dict | None]:
    """The text of a code and what the plugin added to it: ``(text, detail, catalog entry)``. The title of the catalog (in the language of the page) leads;
    a plugin that says the title already - in either language - keeps its own words and adds nothing; what else it says is the detail (the fault type,
    say). Without an entry the plugin's text is the text, and without that the code - never a guess."""
    said = said if said and said.strip().upper() != code else ""
    known = faultcodes.lookup(code, lang)
    if known is None:
        return said or code, "", None
    titles = {x.casefold() for x in (known["title"], faultcodes.title(code, "en"), faultcodes.title(code, "de")) if x}
    if (
        not said or said.strip().casefold() in titles
    ):  # nothing, or exactly a title (of ANY language): the title in the language of the page
        return known["title"], "", known
    if any(title in said.casefold() for title in titles):  # a longer text that says the title: the plugin's own words
        return said, "", known
    return known["title"], said, known


def listed_headline(c: dict, lang: str) -> tuple[str, str, None]:
    """The text of a fault the list of the car knows: its text in the language of the page; what the plugin wrote besides is the detail (when it says
    something else). The generic catalog does not explain it: its code is the manufacturer's own."""
    entry = c["listed"]
    text = faultcatalog.title(entry, lang)
    said = (c.get("text") or "").strip()
    same = {x.casefold() for x in (text, entry["en"], entry["de"], c["code"]) if x}
    return text, "" if not said or said.casefold() in same else said, None


def _aside_word(row: dict, t, lang: str) -> None:
    """The words of one row of *Done / Hidden*: the title of the catalog, the text as it was read when that says something else, the name of the unit."""
    row["title"] = headline(row["code"], row["text"], lang)[0]
    row["read"] = row["text"] if row["text"] and row["text"] != row["title"] else ""
    row["unit"] = unit_title({"id": row["unit_id"], "name": row["unit_name"]}, lang)
    row["word"] = t(f"scan.k_{row['kind']}")


def words(v: dict, t, u, fnum, lang: str = "en") -> dict:
    """Give the codes and the live values of ``view`` the words the page shows, in the shape of ``message_card``: a text (the title of the catalog, else what
    the car says, else the code), the family as its lead, the badge of its status and the facts under it. ``t`` translates, ``u`` are the units of the car,
    ``fnum`` writes a number the way the person reads it, ``lang`` is the language of the page (the catalog has English and German, else English)."""
    units = v["scan"]["units"]
    for row in v["others"]:
        _aside_word(row, t, lang)
    for row in v.get("all") or ():
        _aside_word(row, t, lang)
    units.sort(key=lambda x: not x["codes"])  # (what has a fault comes first; the order of the plugin is kept within both groups)
    for unit in units:
        unit["title"] = unit_title(unit, lang)
        unit["icon"] = unit_icon(unit.get("name"))
        for row in unit.get("aside") or ():
            _aside_word(row, t, lang)
        unit["facts"] = _unit_facts(unit.get("info") or {}, t)
        for c in (*unit["codes"], *unit["stored"]):
            c["unit_id"] = unit["id"]
            fam = c["family"]
            c["lead"] = t(f"scan.fam.{fam}") if fam else ""
            notes = []
            if c.get("entries", 1) > 1:
                notes.append(t("scan.n_entries", n=c["entries"]))  # (two numbers of the unit with one code: one row, and it says so)
            if c.get("listed") and lang.split("-")[0].lower() == "de" and not c["listed"].get("de"):
                notes.append(t("scan.orig_en"))  # (the list of the plugin has this text in English only: the page says so)
            c["meta"] = " · ".join(notes)
            said = c.get("text") or ""
            c["text"], detail, known = listed_headline(c, lang) if c.get("listed") else headline(c["code"], said, lang)
            origin = (
                "plugin"
                if c.get("listed")
                else ("obdb" if known else ("reader" if said.strip() and said.strip().upper() != c["code"] else "none"))
            )
            c["origin"] = (
                origin  # where the words come from: the list of the plugin, the general catalog, the plugin's own text - never mixed up
            )
            c["origin_badge"] = t(f"fc.src.{origin}") if origin == "plugin" else ""
            c["more"] = explain(known, t, fnum) if known else None
            c["badge"] = t(f"vm.st.{c['status']}") if c["status"] else ""  # (a code without a status says nothing about itself: no badge)
            if not is_current(c):
                c["badge"] = t("scan.k_stored")  # (it stands among the faults: the row says at once that it is none now)
            c["new"] = c["change"] == "new"  # (a chip *New* beside the state)
            facts = []
            if c["change"]:
                facts.append((t("scan.f.since"), t(f"scan.c.{c['change']}")))
            if c.get("count"):
                facts.append((t("vm.f.count"), t("vm.n_times", n=c["count"])))
            if detail:
                facts.append((t("scan.f.detail"), detail))
            facts.append((t("scan.f.source"), t(f"fc.srcv.{origin}", plugin=v.get("catalog_by") or "")))
            c["facts"] = facts
            c["tiles"] = [_tile(k, val, u, fnum, t) for k, val in (c.get("freeze") or {}).items()]  # (the values of the moment it occurred)
    v["live"] = [
        (_label(k, t), _shown(k, val, u, fnum)) for k, val in (v["scan"].get("values") or {}).items() if KNOWN_VALUES.get(k) != "speed"
    ]  # (a car is scanned standing still: its speed says nothing)
    v["explained"] = any(
        c["more"] for unit in v["scan"]["units"] for c in (*unit["codes"], *unit["stored"])
    )  # the page adds ONE hint (not a repair manual) when it explained a code
    return v
