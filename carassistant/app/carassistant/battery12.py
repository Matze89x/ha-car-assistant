"""The tile of the 12 V battery: the resting voltage the car (or its plugin) reports (``battery_12v_v``), calmly.

One limit, by the owner's own rule of thumb: below ``WARN_V`` the tile turns yellow and says the battery should be charged, because the car might not start safely.
It is a mirror of what the car says, never a diagnosis; a car that reports nothing has no tile.
"""

from __future__ import annotations

from . import status

WARN_V = 11.9  # volts: below this the tile is yellow
SCALE_LOW, SCALE_HIGH = 11.0, 13.0  # the ends of the scale on the tile


def report(live: status.Live) -> dict:
    """What the tile shows: the voltage, the tone (``ok`` / ``soon`` = yellow) and the places of the limit and of the mark on the scale (per cent)."""
    raw = live.get("battery_12v_v", (None, None))[0]
    try:
        volts = float(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        volts = None
    if volts is None or not 0 < volts < 30:
        return {"ready": False}
    span = SCALE_HIGH - SCALE_LOW
    return {
        "ready": True,
        "volts": volts,
        "tone": "soon" if volts < WARN_V else "ok",
        "warn_at": round(100.0 * (WARN_V - SCALE_LOW) / span, 1),
        "mark": round(max(1.5, min(98.5, 100.0 * (volts - SCALE_LOW) / span)), 1),
    }
