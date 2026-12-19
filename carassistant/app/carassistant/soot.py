"""The soot filter tile of a DIESEL car: what the car (or its plugin) reports about the particulate filter, calmly, with the limits the PERSON wrote in.

The app knows no limit of its own: every engine has its own, and none is reported by the channels (``dpf_soot_g``, ``dpf_regen_km_since``, ``dpf_regen_h_since``,
``dpf_regen_aborted``, ``oil_ash_g``). The widget settings *Yellow from* and *Red from* (grams of soot) and *Ash limit* are the person's own figures, taken from
the manual or the workshop. Without them the tile shows the figures only - no bar, no colour. It is a mirror of what the car says, never a diagnosis.
"""

from __future__ import annotations

from . import status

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


def _num(live: status.Live, key: str) -> float | None:
    raw = live.get(key, (None, None))[0]
    try:
        return float(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _limit(opts: dict[str, str], key: str) -> float | None:
    """A limit the person chose (grams); "off" or anything else = none."""
    try:
        value = float(opts.get(key, ""))
    except ValueError:
        return None
    return value if value > 0 else None


def report(live: status.Live, opts: dict[str, str]) -> dict:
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
        "scale": scale,
        "from_car": from_car,
        "ash_fill": round(max(0.0, min(100.0, 100.0 * ash / ash_max)), 1) if ash_max and ash is not None else None,
        "ready": any(v is not None for v in (soot, km, hours, aborted, ash)),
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
