"""The tile of the 12 V battery: what the car (or its plugin) reports - the voltage (``battery_12v_v``) and, where the car knows it, the charge level
(``battery_12v_pct``) - calmly, with the last seven days of both.

The tile turns yellow below the limit of the voltage (``WARN_V``) or of the charge level (``WARN_PCT``) - the person's own limits of the warning bar - and
says the battery should be charged, because the car might not start safely. The charge level counts where there is one: it is named first and it is the big figure.
It is a mirror of what the car says, never a diagnosis; a car that reports neither has no tile.

History: ONE row per car and day (``battery12_days``) with the LOWEST voltage and charge level of that day - the weakest moment is what says whether a battery
is getting tired (the voltage while driving is that of the charger and would say nothing). Kept for ``KEEP_DAYS`` days, shown for ``DAYS``.
"""

from __future__ import annotations

import math
import sqlite3
from datetime import date, datetime, timedelta

WARN_V = 11.9  # volts: below this the tile is yellow
WARN_PCT = 50  # per cent: below this charge level the tile is yellow
RED_V, RED_PCT = 0.4, 15  # so far below the limit the warning bar is red
SCALE_LOW, SCALE_HIGH = 11.0, 13.0  # the ends of the voltage scale on the tile
DAYS = 7  # the days the tile shows
KEEP_DAYS = 35  # the days that are kept
COLUMNS = {"battery_12v_v": "volts", "battery_12v_pct": "pct"}  # the channel and its column of battery12_days
_NOTE = {  # (constant statements: the column is one of the two names above)
    column: f"INSERT INTO battery12_days(vehicle_id, day, {column}) VALUES(?,?,?) "
    f"ON CONFLICT(vehicle_id, day) DO UPDATE SET {column} = MIN(COALESCE({column}, excluded.{column}), excluded.{column})"
    for column in COLUMNS.values()
}


def _number(raw, above: float, up_to: float) -> float | None:
    """``raw`` as a number in ``(above, up_to]``; None for anything else (nothing reported, a word, a sensor that says 0 when it knows nothing)."""
    try:
        value = float(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        return None
    return value if value is not None and math.isfinite(value) and above < value <= up_to else None


def volts_of(raw) -> float | None:
    return _number(raw, 0, 29.9)


def pct_of(raw) -> float | None:
    return _number(raw, 0, 100)


def note(conn: sqlite3.Connection, vehicle_id: int, key: str, value: str, stamp: str) -> None:
    """A reading that came in: keep it for its day if it is the lowest of that day. ``stamp``: when the car measured it (UTC, ISO)."""
    column = COLUMNS[key]
    number = volts_of(value) if column == "volts" else pct_of(value)
    if number is None:
        return
    try:
        day = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().date()  # the day of the person, not of UTC
    except (ValueError, OverflowError):
        return
    oldest = date.today() - timedelta(days=KEEP_DAYS - 1)
    if not oldest <= day <= date.today() + timedelta(days=1):
        return
    conn.execute(_NOTE[column], (vehicle_id, day.isoformat(), number))
    conn.execute("DELETE FROM battery12_days WHERE vehicle_id = ? AND day < ?", (vehicle_id, oldest.isoformat()))


def days(conn: sqlite3.Connection, vehicle_id: int, today: date | None = None) -> list[dict]:
    """The last ``DAYS`` days, oldest first - every day, with or without a reading: ``{"date", "volts", "pct"}``."""
    last = today or date.today()
    span = [last - timedelta(days=n) for n in range(DAYS - 1, -1, -1)]
    rows = {
        r["day"]: r
        for r in conn.execute(
            "SELECT day, volts, pct FROM battery12_days WHERE vehicle_id = ? AND day >= ? AND day <= ?",
            (vehicle_id, span[0].isoformat(), last.isoformat()),
        )
    }
    return [
        {
            "date": d,
            "volts": volts_of(rows[k]["volts"]) if (k := d.isoformat()) in rows else None,
            "pct": pct_of(rows[k]["pct"]) if k in rows else None,
        }
        for d in span
    ]


def low(live: dict, limits: dict | None = None) -> set[str]:
    """What is below its limit now: ``v``, ``pct`` and ``red`` (one of them far below). Empty: nothing to say."""
    limit_v = float((limits or {}).get("battery_v", WARN_V))
    limit_pct = float((limits or {}).get("battery_pct", WARN_PCT))
    volts = volts_of(live.get("battery_12v_v", (None, None))[0])
    pct = pct_of(live.get("battery_12v_pct", (None, None))[0])
    volts = None if volts is None else round(volts, 1)  # compared as it is SHOWN: "11,9 V" is never "below 11,9 V"
    pct = None if pct is None else round(pct)
    out = set()
    if volts is not None and volts < limit_v:
        out |= {"v"} | ({"red"} if volts < limit_v - RED_V else set())
    if pct is not None and pct < limit_pct:
        out |= {"pct"} | ({"red"} if pct < limit_pct - RED_PCT else set())
    return out


def _share(volts: float) -> float:
    return 100.0 * (volts - SCALE_LOW) / (SCALE_HIGH - SCALE_LOW)


def _bar(value: float | None, share: float, limit: float, digits: int) -> dict | None:
    """One day of one series: its value, the height of its bar (per cent, never invisible) and whether it was below the limit."""
    if value is None:
        return None
    return {"value": value, "height": round(max(8.0, min(100.0, share))), "low": round(value, digits) < limit}


def report(live: dict, history: list[dict] | None = None, limits: dict | None = None) -> dict:
    """What the tile shows: both readings, the tone (``ok`` / ``soon`` = yellow), the places of the limit and of the mark on the scale (per cent; the scale is
    that of the charge level where there is one, else of the voltage) and the last days (``week``; ``has_week`` once two days have a reading)."""
    volts = volts_of(live.get("battery_12v_v", (None, None))[0])
    pct = pct_of(live.get("battery_12v_pct", (None, None))[0])
    if volts is None and pct is None:
        return {"ready": False}
    limit_v = float((limits or {}).get("battery_v", WARN_V))
    limit_pct = float((limits or {}).get("battery_pct", WARN_PCT))
    below = low(live, limits)
    week = [
        {
            "date": d["date"],
            "volts": _bar(d["volts"], _share(d["volts"]) if d["volts"] is not None else 0, limit_v, 1),
            "pct": _bar(d["pct"], d["pct"] or 0, limit_pct, 0),
        }
        for d in history or []
    ]
    ranges = {}
    for key in ("pct", "volts"):
        seen = [d[key]["value"] for d in week if d[key]]
        ranges[key] = (min(seen), max(seen)) if seen else None
    return {
        "ready": True,
        "volts": volts,
        "pct": pct,
        "tone": "soon" if below else "ok",
        "low": below,
        "limit_v": limit_v,
        "limit_pct": limit_pct,
        "warn_at": round(limit_pct if pct is not None else _share(limit_v), 1),
        "mark": round(max(1.5, min(98.5, pct if pct is not None else _share(volts))), 1),
        "week": week,
        "ranges": ranges,
        "has_week": sum(1 for d in week if d["pct"] or d["volts"]) >= 2,
    }
