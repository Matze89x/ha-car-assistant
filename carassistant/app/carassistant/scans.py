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

from . import faultcodes
from .connectors import MAX_ODOMETER_KM, SRC_MAX, ApiError, _iso, _now, _num
from .messages import ALIASES, TONE

KEEP = 60  # scans per car
MAX_UNITS = 64  # control units of one scan
MAX_CODES_UNIT = 40  # fault codes of one control unit
MAX_CODES = 300  # fault codes of one scan
MAX_FREEZE = 12  # values of a freeze frame
MAX_INFO = 10  # facts of a control unit (software, hardware, part number ...)
MAX_VALUES = 24  # live values of the moment of the scan
UNIT_ID = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,15}")
CODE = re.compile(r"[0-9A-Z][0-9A-Z._-]{1,15}")  # P0420, U0100, B1A2B-00, 01234 ...: the way a diagnostic tool writes it
NAME = re.compile(r"[a-z][a-z0-9_]{0,31}")
FAMILIES = {"P": "powertrain", "C": "chassis", "B": "body", "U": "network"}  # the first letter of an OBD2 code
ORDER = {"static": 0, "pending": 1, "sporadic": 2, "stored": 3}  # what matters first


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
        if not isinstance(item, dict) or not isinstance(item.get("code"), str):
            raise ApiError("invalid_value", "Every fault code is a text or an object with a 'code'.", 422)
        code = re.sub(r"\s+", "", item["code"]).upper()
        if not CODE.fullmatch(code):
            raise ApiError(
                "invalid_value", f"'{item['code'][:20]}' is not a fault code (letters, digits, - . _ , up to 16 characters).", 422
            )
        if code in seen:
            continue
        seen.add(code)
        row: dict = {"code": code}
        if text := _text(item.get("text"), 120):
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
            {k: _text(v, 60) for k, v in list(item["info"].items())[:MAX_INFO] if isinstance(k, str) and NAME.fullmatch(k) and _text(v, 60)}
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
    unknown = sorted(set(data) - {"ts", "odometer_km", "vin", "units", "values", "note"})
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
    return {"result": "stored", "id": cur.lastrowid, "units": len(units), "codes": sum(len(u["codes"]) for u in units)}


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
        **{k: v for k, v in (report if isinstance(report, dict) else {}).items() if k in ("values", "note")},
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


FRESH_HOURS = 48  # a scan older than this is no news any more (a person who switches the message on later, an app that was off)


def fresh(conn: sqlite3.Connection, vehicle_id: int, lang: str = "en", now: datetime | None = None) -> list[dict]:
    """The codes of the newest scan that were NOT in the scan before - what a person is told about (``notify.py``): ``[{"scan", "unit", "code", "text"}]``,
    ``text`` being the words for the message (the title of the catalog, what the plugin says, else nothing). The first scan of a car has nothing to be
    compared with, so it tells nothing; a code that is still there in the next scan is no longer new, one that went and came back is new again."""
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
    old = _keys(before)
    out = []
    for unit in scan["units"]:
        for c in unit["codes"]:
            if (unit["id"], c["code"]) in old:
                continue
            text, detail, _known = headline(c["code"], c.get("text") or "", lang)
            words = "" if text == c["code"] else text + (f" ({detail})" if detail else "")
            out.append(
                {"scan": scan["id"], "unit": unit.get("name") or unit["id"], "unit_id": unit["id"], "code": c["code"], "text": words}
            )
    return out


def unit_view(conn: sqlite3.Connection, vehicle_id: int, unit_id: str, lang: str = "en") -> dict | None:
    """One control unit of the NEWEST scan with fault codes, for the question before its fault memory is cleared (``clear_faults``): ``{"id", "name", "n",
    "scan", "codes": [{"code", "text"}]}``; ``None`` when the newest scan does not have it (or it has no codes): then there is nothing to clear that the person saw."""
    got = read(conn, vehicle_id, 1)
    for unit in got[0]["units"] if got else ():
        if unit["id"] == unit_id and unit["codes"]:
            return {
                "id": unit["id"],
                "name": unit.get("name") or unit["id"],
                "n": len(unit["codes"]),
                "scan": got[0]["id"],
                "codes": [{"code": c["code"], "text": headline(c["code"], c.get("text") or "", lang)[0]} for c in unit["codes"]],
            }
    return None


def family(code: str) -> str | None:
    """``powertrain`` / ``chassis`` / ``body`` / ``network`` for a code that begins with P, C, B or U (the standard families), else None."""
    return FAMILIES.get(code[:1])


def tone(n_codes: int, worst: str | None = None) -> str:
    """The colour of a scan: nothing found is calm (``ok``); permanent codes ask for a look (``overdue``), the rest is ``soon``."""
    if not n_codes:
        return "ok"
    return "overdue" if worst == "static" else "soon"


def _worst(units: list[dict]) -> str | None:
    found = [c.get("status") or "stored" for u in units for c in u["codes"]]
    return min(found, key=lambda s: ORDER.get(s, 9)) if found else None


def _keys(scan: dict) -> set[tuple[str, str]]:
    return {(u["id"], c["code"]) for u in scan["units"] for c in u["codes"]}


OPEN_DAYS = 30  # the codes of the newest scan ask for a look this long (Home tile, dot on the tab); the app cannot see the car, so an old scan stops nagging


def has_open(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> bool:
    """Does the NEWEST scan of the car have fault codes and is it younger than ``OPEN_DAYS``? One light query (no report is read): the dot on the tab of the
    Security page asks it on every page."""
    row = conn.execute(
        "SELECT n_codes, ts FROM vehicle_scans WHERE vehicle_id = ? ORDER BY ts DESC, id DESC LIMIT 1", (vehicle_id,)
    ).fetchone()
    if row is None or not row["n_codes"]:
        return False
    try:
        return (now or datetime.now(UTC)) - datetime.fromisoformat(row["ts"]) <= timedelta(days=OPEN_DAYS)
    except ValueError:
        return False


def attention(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict | None:
    """What the Home tile *Security* says about the newest scan: ``{"scan", "n", "new", "before", "tone", "ts"}`` - the fault codes now there, how many are new
    against the scan before (none when it is the first scan: ``before`` says whether there was one to compare with) and the colour (``tone``). ``None`` when
    there is nothing to say."""
    if not has_open(conn, vehicle_id, now):
        return None
    got = read(conn, vehicle_id, 2)
    scan = got[0]
    old = _keys(got[1]) if len(got) > 1 else None
    new = 0 if old is None else len(_keys(scan) - old)
    return {
        "scan": scan["id"],
        "n": scan["n_codes"],
        "new": new,
        "before": old is not None,
        "tone": tone(scan["n_codes"], _worst(scan["units"])),
        "ts": scan["ts"],
    }


def view(conn: sqlite3.Connection, vehicle_id: int, selected: int | None = None) -> dict | None:
    """What the Security page shows: the chosen scan (the newest when none is chosen) with every code marked *new* or *still there* against the scan before,
    the codes that are *gone* since then, and the list of the scans. ``None`` while no scan was ever delivered."""
    scans = read(conn, vehicle_id, KEEP)
    if not scans:
        return None
    i = next((n for n, s in enumerate(scans) if s["id"] == selected), 0)
    scan, before = scans[i], (scans[i + 1] if i + 1 < len(scans) else None)
    old = _keys(before) if before else set()
    units: list[dict] = []
    for unit in scan["units"]:
        codes = []
        for c in sorted(unit["codes"], key=lambda c: (ORDER.get(c.get("status") or "stored", 9), c["code"])):
            status = c.get("status") or "stored"
            codes.append(
                {
                    **c,
                    "status": status,
                    "tone": TONE[status],
                    "family": family(c["code"]),
                    "change": None if before is None else ("same" if (unit["id"], c["code"]) in old else "new"),
                }
            )
        units.append({**unit, "codes": codes})
    now = _keys(scan)
    gone = (
        sorted(
            (
                {"unit": next((u.get("name") or u["id"] for u in before["units"] if u["id"] == uid), uid), "code": code}
                for uid, code in old - now
            ),
            key=lambda g: (g["unit"], g["code"]),
        )
        if before
        else []
    )
    worst = _worst(scan["units"])
    return {
        "scan": {**scan, "units": units},
        "tone": tone(scan["n_codes"], worst),
        "before": {"id": before["id"], "ts": before["ts"]} if before else None,
        "new": sum(1 for u in units for c in u["codes"] if c["change"] == "new"),
        "same": sum(1 for u in units for c in u["codes"] if c["change"] == "same"),
        "gone": gone,
        "list": [
            {
                "id": s["id"],
                "ts": s["ts"],
                "n_codes": s["n_codes"],
                "n_units": s["n_units"],
                "tone": tone(s["n_codes"], _worst(s["units"])),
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


UNIT_INFO = (
    "model",
    "part_number",
    "software",
    "hardware",
    "odx",
    "serial",
    "coding",
    "manufacturer",
    "protocol",
)  # the names of a control unit's facts the page knows in words


def _unit_facts(info: dict, t) -> list[tuple[str, str]]:
    """The facts a plugin read from a control unit (``info``) as ``(label, value)``: the known names first, in this order, with the words of the page; any other
    name after them, written as it came (underscores to blanks)."""
    known = [(t(f"scan.i.{k}"), info[k]) for k in UNIT_INFO if info.get(k)]
    other = [(k.replace("_", " ").capitalize(), v) for k, v in info.items() if k not in UNIT_INFO and v]
    return known + other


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


def words(v: dict, t, u, fnum, lang: str = "en") -> dict:
    """Give the codes and the live values of ``view`` the words the page shows, in the shape of ``message_card``: a text (the title of the catalog, else what
    the car says, else the code), the family as its lead, the badge of its status and the facts under it. ``t`` translates, ``u`` are the units of the car,
    ``fnum`` writes a number the way the person reads it, ``lang`` is the language of the page (the catalog has English and German, else English)."""
    for unit in v["scan"]["units"]:
        unit["facts"] = _unit_facts(unit.get("info") or {}, t)
        for c in unit["codes"]:
            fam = c["family"]
            c["lead"] = t(f"scan.fam.{fam}") if fam else ""
            c["text"], detail, known = headline(c["code"], c.get("text") or "", lang)
            c["more"] = explain(known, t, fnum) if known else None
            c["badge"] = t(f"vm.st.{c['status']}")
            facts = [(t("vm.f.code"), c["code"])]
            if detail:
                facts.append((t("scan.f.detail"), detail))
            if c["change"]:
                facts.append((t("scan.f.since"), t(f"scan.c.{c['change']}")))
            if c.get("count"):
                facts.append((t("vm.f.count"), t("vm.n_times", n=c["count"])))
            facts += [(_label(k, t), _shown(k, val, u, fnum)) for k, val in (c.get("freeze") or {}).items()]
            c["facts"] = facts
    v["gone"] = [
        {"text": g["code"], "lead": g["unit"], "badge": t("scan.gone_b"), "tone": "ok", "status": "stored", "facts": []} for g in v["gone"]
    ]
    v["live"] = [(_label(k, t), _shown(k, val, u, fnum)) for k, val in (v["scan"].get("values") or {}).items()]
    v["clean"] = [x.get("name") or x["id"] for x in v["scan"]["units"] if not x["codes"]]
    v["explained"] = any(
        c["more"] for unit in v["scan"]["units"] for c in unit["codes"]
    )  # the page adds ONE hint (not a repair manual) when it explained a code
    return v
