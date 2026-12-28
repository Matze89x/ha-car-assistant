"""Short trips of a DIESEL car: a calm look at how the car is used, nothing more.

A diesel engine that is only ever driven a few kilometres never gets fully warm - the oil takes up fuel, the soot filter has no chance to burn clean.
Only diesel cars are looked at (``energy.has(vehicle, "diesel")``): for every other car this is nobody's business and nothing is shown.

The app sees what a trip says: its distance, when it began and ended. It does NOT see the load of the soot filter, a regeneration, the oil level or how much
fuel is in the oil (the temperatures a car may deliver are only the last value, not a history per trip), so this is **a hint, never a diagnosis**: it counts the
trips of the last 30 days, how many were short, how many short ones came one after the other, and when the last long drive was. From that it says *mixed well*,
*many short trips* or *mostly short trips* - and what helps: one longer drive at a steady speed, outside town. It never says that something is damaged.

The numbers are the first guess of the figures every maker gives in its manual (a short trip: under ten kilometres or fifteen minutes; a long drive: about
half an hour at a steady speed) and are meant to be tuned (``ALGO``).
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from . import energy, tripstats

ALGO = 1  # the way of counting
WINDOW_DAYS = 30  # the trips that count
MIN_TRIPS = 5  # what a figure needs: fewer trips say nothing
SHORT_KM = 10.0  # a trip under this many kilometres ...
SHORT_MIN = 15  # ... or under this many minutes is a short one
WARM_MIN = 25  # a long drive lasts at least this many minutes ...
WARM_KMH = 40.0  # ... at an average speed of at least this (a jam with the engine running is no long drive)
WARM_KM_NO_TIME = 25.0  # a trip without times counts as a long drive from this many kilometres
SOON_DAYS, OVERDUE_DAYS = 7, 14  # days without a long drive after which the hint begins / gets clearer
SOON_SHARE, OVERDUE_SHARE = 0.4, 0.6  # the share of short trips that goes with it
SOON_STREAK = 8  # that many short trips one after the other


def _distance(row) -> float | None:
    """The kilometres of a trip: its own figure, else what the readings of the odometer say."""
    if row["distance_km"] is not None:
        return float(row["distance_km"]) if row["distance_km"] > 0 else None
    if row["start_km"] is not None and row["end_km"] is not None and row["end_km"] > row["start_km"]:
        return float(row["end_km"] - row["start_km"])
    return None


def _tone(share: float, streak: int, since_warm: int | None) -> str:
    """ok / soon / overdue (the colours of the app: calm, amber, red) from the share of short trips, the streak and the days since the last long drive."""
    long_ago = since_warm is None or since_warm > SOON_DAYS
    very_long_ago = since_warm is None or since_warm > OVERDUE_DAYS
    if very_long_ago and share >= OVERDUE_SHARE:
        return "overdue"
    if long_ago and (share >= SOON_SHARE or streak >= SOON_STREAK):
        return "soon"
    return "ok"


def report(conn: sqlite3.Connection, vehicle_id: int, today: date | None = None) -> dict | None:
    """The look at the last 30 days of one car, or None for a car that is not a diesel. ``ready`` says whether there are enough trips for a word."""
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    if vehicle is None or not energy.has(vehicle, "diesel"):
        return None
    today = today or date.today()
    since = (today - timedelta(days=WINDOW_DAYS - 1)).isoformat()  # (30 days with today, as the analysis counts)
    rows = conn.execute(
        "SELECT date, start_time, end_time, end_date, start_km, end_km, distance_km FROM trips WHERE vehicle_id = ? AND date >= ? AND date <= ? "
        "ORDER BY date DESC, COALESCE(start_time, '') DESC, id DESC",
        (vehicle_id, since, today.isoformat()),
    ).fetchall()
    n = short = streak = 0
    in_row = True  # the short trips at the NEWEST end: the streak ends with the first trip that was not short
    last_warm: str | None = None
    for r in rows:
        km = _distance(r)
        if km is None:
            continue
        minutes = tripstats._minutes(r["start_time"], r["end_time"], r["date"], r["end_date"])
        n += 1
        is_short = km < SHORT_KM or (minutes > 0 and minutes < SHORT_MIN)
        warm = (minutes >= WARM_MIN and km / (minutes / 60) >= WARM_KMH) if minutes else km >= WARM_KM_NO_TIME
        if is_short:
            short += 1
            streak += 1 if in_row else 0
        else:
            in_row = False
        if warm and last_warm is None:
            last_warm = r["date"]
    since_warm = (today - date.fromisoformat(last_warm)).days if last_warm else None
    share = short / n if n else 0.0
    ready = n >= MIN_TRIPS
    tone = _tone(share, streak, since_warm) if ready else ""
    return {
        "ready": ready,
        "n": n,
        "short": short,
        "share": round(share * 100),
        "streak": streak,
        "last_warm": last_warm,
        "since_warm": since_warm,
        "days": WINDOW_DAYS,
        "need": MIN_TRIPS,
        "tone": tone,
        # the words of the headline: a long drive lately does not make many short trips a good mix - it says "recently warmed through" then
        "head": "warm" if tone == "ok" and share >= SOON_SHARE else tone,
        # the colour of the bar (the share of short trips) is about the share itself, not about the last long drive
        "bar": ("overdue" if tone == "overdue" else "soon" if share >= SOON_SHARE or tone == "soon" else "ok") if ready else "",
        "short_km": SHORT_KM,
        "short_min": SHORT_MIN,
        "warm_min": WARM_MIN,
    }
