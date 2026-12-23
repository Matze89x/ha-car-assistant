"""The soot filter tile of a DIESEL car: what the car (or its plugin) reports about the particulate filter, calmly, with the limits the PERSON wrote in.

The app knows no limit of its own: every engine has its own, and none is reported by the channels (``dpf_soot_g``, ``dpf_regen_km_since``, ``dpf_regen_h_since``,
``dpf_regen_aborted``, ``oil_ash_g``). The widget settings *Yellow from* and *Red from* (grams of soot) and *Ash limit* are the person's own figures, taken from
the manual or the workshop. Without them the tile shows the figures only - no bar, no colour. It is a mirror of what the car says, never a diagnosis.
"""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import UTC, datetime

from . import db, status

REGENS = "dpf.regens"  # per car: the regenerations seen, [{"at", "km", "h"}] - what the NEXT one is estimated from (in the car backup)
KEPT_REGENS = 10

KEYS = (
    "dpf_soot_g",
    "dpf_regen_km_since",
    "dpf_regen_h_since",
    "dpf_regen_aborted",
    "oil_ash_g",
    "dpf_soot_warn_g",
    "dpf_soot_max_g",
    "oil_ash_max_g",
)


# the further figures of the detailed tile: they stand in and under the drawing of the filter
MORE = ("dpf_temp_before_c", "dpf_temp_after_c", "dpf_pressure_hpa", "dpf_regen_l_since")
HOT_C = 550  # from about this the filter is hot enough to burn its soot: the drawing glows. A look, not a claim that a regeneration runs
# the drawing (templates/widgets/dpf.html, viewBox 0 0 160 40): the inside of the can runs from x 29 to 131; the soot fills it from the left, the ash from the right
_INNER = 102


def _num(live: status.Live, key: str) -> float | None:
    raw = live.get(key, (None, None))[0]
    try:
        value = float(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        return None
    return value if value is None or math.isfinite(value) else None  # ("nan" / "inf" would break the drawing and say nothing)


def _limit(opts: dict[str, str], key: str) -> float | None:
    """A limit the person chose (grams); "off" or anything else = none."""
    try:
        value = float(opts.get(key, ""))
    except ValueError:
        return None
    return value if value > 0 else None


def hot(live: status.Live, now: datetime | None = None) -> tuple[bool, bool]:
    """(the inlet glows, the outlet glows): only on figures that came in just now, never with the ignition off. The page's change marker carries this too, so
    that an open page stops glowing when the car falls silent."""
    now = now or datetime.now(UTC)
    on = status.ignition(live) is not False

    def is_hot(key: str) -> bool:
        value, stamp = _num(live, key), live.get(key, (None, None))[1]
        return on and value is not None and value >= HOT_C and bool(stamp) and (now - stamp).total_seconds() <= status.LIVE_SECONDS

    return is_hot("dpf_temp_before_c"), is_hot("dpf_temp_after_c")


def figure(report_: dict, live: status.Live, rows: list[dict], now: datetime | None = None) -> dict | None:
    """The drawing of the filter on the detailed tile, as simple as the car of the security tile: with limits the soot is one soft area from the left (the
    scale of the bar), the ash one from the right. ``rows`` = the further figures, already written out. None when there is nothing to draw."""
    text = {r["id"]: r["value"] for r in rows}
    soot, scale = report_["soot"], report_["scale"]
    if soot is None and not text:
        return None
    before_hot, after_hot = hot(live, now)
    ash = round(max(10.0, 36 * report_["ash_fill"] / 100), 1) if report_["ash_fill"] else None
    free = _INNER - (ash + 2 if ash else 0)  # (what the ash takes is no longer there for the soot)
    return {
        "level": round(max(10.0, free * scale["mark"] / 100), 1) if scale and soot > 0 else None,
        "tone": report_["tone"],
        "ash": ash,
        "ash_tone": report_["ash_tone"],
        "nosoot": soot is None,  # (an empty can would read as clean: it is drawn dashed)
        "before": text.get("dpf_temp_before_c"),
        "after": text.get("dpf_temp_after_c"),
        "pressure": text.get("dpf_pressure_hpa"),
        "fuel": text.get("dpf_regen_l_since"),
        "before_hot": before_hot,
        "after_hot": after_hot,
        "hot": before_hot or after_hot,
    }


def regens(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    """The regenerations of this car the app has seen, oldest first."""
    try:
        seen = json.loads(db.get_setting(conn, f"{REGENS}.{vehicle_id}", "") or "[]")
        return [r for r in seen if isinstance(r, dict) and isinstance(r.get("km"), (int, float)) and r["km"] > 0]
    except (ValueError, TypeError):
        return []


def note_regen(conn: sqlite3.Connection, vehicle_id: int, before, after, hours=None) -> bool:
    """The kilometres since the last regeneration went back: the filter was burnt clean, and ``before`` is how far the car had driven between the two."""
    try:
        old, new = float(before), float(after)
    except (TypeError, ValueError):
        return False
    if (
        old < 50 or new > old - 30
    ):  # (not a reset: a small correction, or two regenerations close together that say nothing about the usual distance)
        return False
    try:
        h = round(float(hours), 1)
    except (TypeError, ValueError):
        h = None
    seen = regens(conn, vehicle_id)
    seen.append({"at": datetime.now(UTC).isoformat(timespec="seconds"), "km": round(old), "h": h})
    db.set_setting(conn, f"{REGENS}.{vehicle_id}", json.dumps(seen[-KEPT_REGENS:], separators=(",", ":")))
    return True


def next_regen(seen: list[dict], km: float | None, own: float | None) -> dict | None:
    """About when the next regeneration may start: from the last five distances of THIS car, until one was seen from the figure the person wrote. None without either."""
    if km is None:
        return None
    last = [r["km"] for r in seen[-5:]]
    every = sum(last) / len(last) if last else own
    if not every:
        return None
    return {
        "left": max(0, round(every - km, -1)),
        "every": round(every),
        "seen": len(last),
        "fill": round(max(2.0, min(100.0, 100.0 * km / every)), 1),
    }


def report(live: status.Live, opts: dict[str, str], seen: list[dict] | None = None) -> dict:
    """What the tile shows: the figures, the limits and the tone (``""`` without a limit, ``ok``, ``soon`` = yellow, ``overdue`` = red). ``ready`` = there is something to show."""
    soot, km, hours = _num(live, "dpf_soot_g"), _num(live, "dpf_regen_km_since"), _num(live, "dpf_regen_h_since")
    aborted, ash = _num(live, "dpf_regen_aborted"), _num(live, "oil_ash_g")
    car_warn, car_red, car_ash = _num(live, "dpf_soot_warn_g"), _num(live, "dpf_soot_max_g"), _num(live, "oil_ash_max_g")
    from_car = any(v and v > 0 for v in (car_warn, car_red, car_ash))
    warn = (
        car_warn if car_warn and car_warn > 0 else _limit(opts, "soot_warn")
    )  # a limit the car reports wins over the person's own figure ...
    red = (
        car_red if car_red and car_red > 0 else _limit(opts, "soot_red")
    )  # ... one by one: what the car does not report stays the person's choice
    ash_max = car_ash if car_ash and car_ash > 0 else _limit(opts, "ash_max")
    if warn and red and warn >= red:  # yellow must come first: a swapped pair is read the other way round
        warn, red = red, warn
    tone, fill = "", None
    if soot is not None and (warn or red):
        tone = "overdue" if red and soot >= red else "soon" if warn and soot >= warn else "ok"
        top = red or (warn * 1.5 if warn else 0)
        fill = max(0.0, min(100.0, 100.0 * soot / top)) if top else None
    scale = None
    if soot is not None and (
        warn or red
    ):  # the scale of the tile: zones (ok / yellow / red) and where the soot is now, all in per cent of the scale
        top_g = red * 1.25 if red else warn * 1.5
        scale = {
            "warn_at": round(100.0 * warn / top_g, 1) if warn else None,
            "red_at": round(100.0 * red / top_g, 1) if red else None,
            "mark": round(max(1.5, min(98.5, 100.0 * soot / top_g)), 1),
        }
    return {
        "next": next_regen(seen or [], km, _limit(opts, "regen_km")),
        "seen": seen or [],
        "own_every": _limit(opts, "regen_km"),
        "scale": scale,
        "from_car": from_car,
        "ash_fill": round(max(0.0, min(100.0, 100.0 * ash / ash_max)), 1) if ash_max and ash is not None else None,
        "ready": any(v is not None for v in (soot, km, hours, aborted, ash)) or any(_num(live, k) is not None for k in MORE),
        "soot": soot,
        "km": km,
        "hours": hours,
        "aborted": int(aborted) if aborted is not None else None,
        "ash": ash,
        "warn": warn,
        "red": red,
        "ash_max": ash_max,
        "ash_tone": (
            "overdue"
            if ash_max and ash is not None and ash >= ash_max
            else "soon"
            if ash_max and ash is not None and ash >= 0.8 * ash_max
            else "ok"
        )
        if ash_max and ash is not None
        else "",
        "tone": tone,
        "fill": fill,
    }
