"""The fault texts of ONE car, delivered by its plugin (feature ``fault-catalog-plugin``).

The app brings a catalog of generic codes (``faultcodes.py``). A manufacturer's own codes are not in it - and the same number can mean something else in every
control unit. A plugin that knows them pushes its list once per version (``POST /api/v1/vehicles/<id>/fault-catalog``): per entry the control unit, the number
the unit reports, the code a person reads and the text in English and German. The list belongs to that one car and only to the plugin that delivered it
(it goes when the plugin is removed). A fault of a scan that names ``num`` is explained by it first; a code it does not know falls back to the generic catalog.
"""

from __future__ import annotations

import re
import sqlite3

from .connectors import ApiError, _now

MAX_ENTRIES = 20000
MAX_TEXT = 160
UNIT_ID = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,15}")
NUM = re.compile(r"[0-9A-F]{2,10}")  # the number a control unit reports (UDS: three bytes = six hex digits)
CODE = re.compile(r"[0-9A-Z][0-9A-Z._-]{1,15}")


def number(value: object) -> str | None:
    """A fault number the way the app keeps it: hex digits in capitals, without spaces or a ``0x``; ``None`` when it is none."""
    if not isinstance(value, str):
        return None
    num = re.sub(r"\s+", "", value).upper().removeprefix("0X")
    return num if NUM.fullmatch(num) else None


def _text(value: object) -> str:
    return " ".join(value.split())[:MAX_TEXT] if isinstance(value, str) else ""


def state(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    """What the app holds for the car: the version, the number of entries, when it came (``GET .../fault-catalog``)."""
    row = conn.execute("SELECT version, n, updated FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,)).fetchone()
    return (
        {"version": row["version"], "entries": row["n"], "updated": row["updated"]}
        if row
        else {"version": None, "entries": 0, "updated": None}
    )


def put(conn: sqlite3.Connection, vehicle_id: int, data: object, token_id: int | None = None) -> dict:
    """Replace the list of the car. ``{"version": "...", "entries": [{"unit", "num", "code"?, "en"?, "de"?}]}``; an empty list removes it. Nothing is
    stored when one entry is wrong (422 names it): half a list would explain faults wrongly."""
    if not isinstance(data, dict):
        raise ApiError("invalid_value", "The body must be an object with 'version' and 'entries'.", 422)
    unknown = sorted(set(data) - {"version", "entries"})
    if unknown:
        raise ApiError("unknown_field", f"Unknown field '{unknown[0]}'.", 422)
    entries = data.get("entries")
    if not isinstance(entries, list) or len(entries) > MAX_ENTRIES:
        raise ApiError("invalid_value", f"'entries' must be a list of up to {MAX_ENTRIES} entries.", 422)
    version = _text(data.get("version"))[:40]
    rows: dict[tuple[str, str], tuple[str, str, str]] = {}
    for n, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ApiError("invalid_value", f"Entry {n} must be an object.", 422)
        unit = re.sub(r"\s+", "", item["unit"]) if isinstance(item.get("unit"), str) else ""
        num = number(item.get("num"))
        if not UNIT_ID.fullmatch(unit) or num is None:
            raise ApiError("invalid_value", f"Entry {n} needs a 'unit' (the id of the control unit) and a 'num' (hex digits).", 422)
        code = re.sub(r"\s+", "", item["code"]).upper() if isinstance(item.get("code"), str) else ""
        if code and not CODE.fullmatch(code):
            raise ApiError(
                "invalid_value", f"Entry {n}: '{code[:20]}' is not a fault code (letters, digits, - . _ , up to 16 characters).", 422
            )
        en, de = _text(item.get("en")), _text(item.get("de"))
        if not (en or de):
            raise ApiError("invalid_value", f"Entry {n} needs a text in 'en' or 'de'.", 422)
        rows[(unit, num)] = (code, en, de)  # (the same unit and number twice: the last one counts)
    conn.execute("DELETE FROM fault_catalog WHERE vehicle_id = ?", (vehicle_id,))
    conn.executemany(
        "INSERT INTO fault_catalog(vehicle_id, unit_id, num, code, en, de) VALUES(?,?,?,?,?,?)",
        [(vehicle_id, u, num, *vals) for (u, num), vals in rows.items()],
    )
    if rows:
        conn.execute(
            "INSERT INTO fault_catalog_info(vehicle_id, version, n, updated, token_id) VALUES(?,?,?,?,?) "
            "ON CONFLICT(vehicle_id) DO UPDATE SET version = excluded.version, n = excluded.n, updated = excluded.updated, token_id = excluded.token_id",
            (vehicle_id, version, len(rows), _now(), token_id),
        )
    else:
        conn.execute("DELETE FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,))
    return {"entries": len(rows), "version": version}


def lookup(conn: sqlite3.Connection, vehicle_id: int, pairs: set[tuple[str, str]]) -> dict[tuple[str, str], dict]:
    """The entries for ``(unit, num)`` pairs: ``pair -> {"code", "en", "de"}`` (a pair the list does not know is not in the answer)."""
    out: dict[tuple[str, str], dict] = {}
    by_unit: dict[str, list[str]] = {}
    for unit, num in pairs:
        by_unit.setdefault(unit, []).append(num)
    for unit, nums in by_unit.items():
        for i in range(0, len(nums), 400):
            part = nums[i : i + 400]
            marks = ",".join("?" * len(part))
            for r in conn.execute(
                f"SELECT num, code, en, de FROM fault_catalog WHERE vehicle_id = ? AND unit_id = ? AND num IN ({marks})",
                (vehicle_id, unit, *part),
            ):
                out[(unit, r["num"])] = {"code": r["code"], "en": r["en"], "de": r["de"]}
    return out


def title(entry: dict, lang: str) -> str:
    """The text in the language of the page; the other language when that one is missing."""
    first, second = ("de", "en") if lang.split("-")[0].lower() == "de" else ("en", "de")
    return entry.get(first) or entry.get(second) or ""


def forget(conn: sqlite3.Connection, vehicle_id: int, token_id: int | None) -> None:
    """The plugin that delivered the list is removed: the list goes with it."""
    row = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,)).fetchone()
    if row and token_id and row["token_id"] == token_id:
        conn.execute("DELETE FROM fault_catalog WHERE vehicle_id = ?", (vehicle_id,))
        conn.execute("DELETE FROM fault_catalog_info WHERE vehicle_id = ?", (vehicle_id,))
