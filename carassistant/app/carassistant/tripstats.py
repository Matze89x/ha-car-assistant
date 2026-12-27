"""Trip analysis: what the trips of a car say in total - how many and how long, which kinds, when you drive. HOW it is driven is ``drivestyle.py``.

Everything is computed from the trips of one car in one query: the trips of the chosen period.
"""

from __future__ import annotations

import itertools
import sqlite3
from collections.abc import Callable
from datetime import date, timedelta

from . import tripnames, trips

PERIODS = {"30": 30, "90": 90, "365": 365, "all": None}  # the choices: days (None = everything)
DEFAULT_PERIOD = "90"
LENGTH_EDGES = (5, 10, 25, 50, 100, 200)  # in the units shown (km or miles)
BLOCKS = ((0, 6), (6, 12), (12, 18), (18, 24))  # night, morning, afternoon, evening (start hour)


def _minutes(start: str | None, end: str | None, day: str | None = None, end_date: str | None = None) -> int:
    """The minutes of a trip, 0 when unknown (over midnight counts: trips.minutes_between)."""
    return trips.minutes_between(start, end, day, end_date) or 0


def _hour(start: str | None) -> int | None:
    if start and ":" in start and start[:2].isdigit():
        h = int(start[:2])
        return h if 0 <= h < 24 else None
    return None


def length_labels() -> list[str]:
    """The names of the length classes (the unit is written next to the chart): <5, 5-10 ... >200."""
    edges = LENGTH_EDGES
    return [f"<{edges[0]}", *[f"{a}-{b}" for a, b in itertools.pairwise(edges)], f">{edges[-1]}"]


def length_bucket(shown_km: float) -> int:
    """Index of the length class a trip of this length (in the units shown) falls into."""
    for i, edge in enumerate(LENGTH_EDGES):
        if shown_km < edge:
            return i
    return len(LENGTH_EDGES)


def per_driver(rows: list[sqlite3.Row]) -> list[dict]:
    """Distance and trips per driver, the furthest first; the trips without one (``name`` None) last. One name whatever the case, written as on the newest trip."""
    found: dict[str, dict] = {}
    for r in rows:
        name = tripnames.clean(r["driver"])
        entry = found.setdefault(name.casefold(), {"name": name or None, "km": 0.0, "n": 0})
        entry["km"] += trips.trip_distance(r) or 0.0
        entry["n"] += 1
    out = sorted(found.values(), key=lambda e: (e["name"] is None, -e["km"], (e["name"] or "").casefold()))
    top = max((e["km"] for e in out), default=0)
    return [{**e, "pct": e["km"] / top * 100 if top else 0} for e in out]


def analyse(
    conn: sqlite3.Connection,
    vehicle_id: int,
    period: str,
    shown: Callable[[float], float],
    today: date | None = None,
    drivers: list[str] | None = None,
) -> dict:
    """The analysis of the trips in ``period`` (a key of PERIODS). ``shown`` turns kilometres into the units shown. ``drivers``: only the trips that
    carry one of these as their driver."""
    today = today or date.today()
    days = PERIODS.get(period, PERIODS[DEFAULT_PERIOD])
    since = (today - timedelta(days=days - 1)).isoformat() if days else "0000-00-00"
    theirs = f" AND driver IN ({', '.join('?' * len(drivers))})" if drivers else ""
    rows = conn.execute(
        f"SELECT * FROM trips WHERE vehicle_id = ? AND date >= ?{theirs} ORDER BY date DESC, start_time DESC, id DESC",
        (vehicle_id, since, *(drivers or ())),
    ).fetchall()

    km_total = 0.0
    minutes_total = 0
    timed_km = 0.0  # kilometres of the trips that have both times: the base of the average speed
    longest: dict | None = None
    cats: dict[str, dict] = {}
    buckets = [0] * (len(LENGTH_EDGES) + 1)
    heat = [[0] * len(BLOCKS) for _ in range(7)]
    untimed = 0
    for r in rows:
        km = trips.trip_distance(r) or 0.0
        km_total += km
        cat = cats.setdefault(str(r["category"]).casefold(), {"key": r["category"], "n": 0, "km": 0.0})
        cat["n"] += 1
        cat["km"] += km
        if longest is None or km > longest["km"]:
            longest = {"km": km, "date": r["date"], "from": r["start_place"], "to": r["end_place"]}
        if km:
            buckets[length_bucket(shown(km))] += 1
        gap = _minutes(r["start_time"], r["end_time"], r["date"], r["end_date"])
        if gap and gap <= trips.DRIVE_MAX_MIN:
            minutes_total += gap
            timed_km += km
        hour = _hour(r["start_time"])
        try:
            weekday = date.fromisoformat((r["date"] or "")[:10]).weekday()
        except ValueError:
            weekday = None
        if hour is None or weekday is None:
            untimed += 1
        else:
            heat[weekday][next(i for i, (a, b) in enumerate(BLOCKS) if a <= hour < b)] += 1

    n = len(rows)
    named = conn.execute("SELECT 1 FROM trips WHERE vehicle_id = ? AND COALESCE(driver, '') <> '' LIMIT 1", (vehicle_id,)).fetchone()
    return {
        "drivers": per_driver(rows) if named else [],  # (only once any trip of the car has a driver)
        "n": n,
        "km": km_total,
        "avg_km": km_total / n if n else None,
        "longest": longest if longest and longest["km"] else None,
        "minutes": minutes_total,
        "avg_kmh": timed_km / (minutes_total / 60) if minutes_total else None,
        "cats": [{**v, "pct": v["km"] / km_total * 100 if km_total else 0} for v in sorted(cats.values(), key=lambda v: -v["km"])],
        "buckets": buckets,
        "heat": heat,
        "heat_max": max((c for row in heat for c in row), default=0),
        "untimed": untimed,
    }
