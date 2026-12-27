"""Driving style: HOW a car is driven, worked out from the positions of its recorded drives (needs their time stamps).

Five parts, each from 0 (hard) to 100 (calm), and one figure over all of them:

* **throttle** - how strongly it accelerates (the strong end of the accelerations and how often one is hard),
* **braking** - how strongly it brakes (the same for the brakings),
* **corners** - the sideways force in bends (from the turn of the heading and the speed),
* **flow** - an even speed: the share of the time without strong changes and how often the speed goes up and down again by 10 km/h or more,
* **speed** - the share of the time above 130 km/h and the top speed.

Nothing is guessed from a speed limit (the app knows none): the figures say how *gently* a car is moved, which is what costs energy, tyres and brakes and
what the people in it feel. Positions come from a phone or a plug-in every second or every few seconds; the speed and the acceleration are made from the
way between two of them, smoothed a little, so a figure is an estimate - good enough to compare drives and weeks of one car with each other.

A drive is measured once (``measure``) and kept in ``trip_style``; ``report`` only adds those rows up, so the Home tile and the analysis stay fast.
"""

from __future__ import annotations

import math
import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, timedelta

from . import trackjumps

ALGO = 2  # the way of counting: a drive is measured again when this changes
MAX_DRIVES = 200  # the newest recorded drives that count
MIN_KM = 15.0  # what a figure needs (all drives of the period together) ...
MIN_DRIVES = 3  # ... and how many drives
MIN_DRIVE_KM = 2.0  # a drive shorter than this (or with less than two minutes in motion) says nothing about a style
MIN_DRIVE_MOVING_S = 120
STREAK_MIN = 75  # a drive at this figure or better continues the streak
TREND_STEP = 2  # a change of at least this much is a change
GAP_S = 30.0  # a pause between two positions longer than this ends a stretch (a tunnel, a phone that slept)
IDLE_MS = 3.0 / 3.6  # below 3 km/h the car stands
ACC_HARD, BRAKE_HARD, LAT_HARD = 2.5, 3.0, 3.5  # m/s2: what counts as a hard acceleration, braking, bend
FAST_MS = 130 / 3.6
SWING_KMH = 10.0

# The parts and how much each counts in the figure
PARTS = ("throttle", "braking", "corners", "flow", "speed")
ICONS = {
    "throttle": "chevron-double-up",
    "braking": "chevron-double-down",
    "corners": "car-traction-control",
    "flow": "equal",
    "speed": "speedometer",
}
WEIGHTS = {"throttle": 20, "braking": 25, "corners": 15, "flow": 25, "speed": 15}
# The names of the figure: from this figure up (the texts are ``ds.level.<key>``)
LEVELS = (
    (95, "glider"),
    (85, "cruiser"),
    (75, "composed"),
    (65, "brisk"),
    (50, "dynamic"),
    (35, "curves"),
    (0, "hotshot"),
)  # (seven names, owner's choice)
GOOD_FROM, FINE_FROM = 75, 45  # the colour of a figure: calm from here, middle from here, strong below


def level(score: int | None) -> str | None:
    if score is None:
        return None
    return next(key for floor, key in LEVELS if score >= floor)


def tone(score: int | None) -> str:
    """The status colour of a figure (the tokens of the app): calm = ok, in the middle = soon, strong = overdue."""
    if score is None:
        return ""
    return "ok" if score >= GOOD_FROM else ("soon" if score >= FINE_FROM else "overdue")


# --- measuring one drive ------------------------------------------------------------------------------------------------------------------------------


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def _bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    return math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))


def _turn(a: float, b: float) -> float:
    """The turn from one heading to the next, in radians, between -pi and pi."""
    return (b - a + math.pi) % (2 * math.pi) - math.pi


def _percentile(values: list[float], share: float, minimum: int = 8) -> float | None:
    """The value that ``share`` of the others stay under (None while there are too few to say)."""
    if len(values) < minimum:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def _swings(speeds: list[float]) -> int:
    """How often the speed turns round after a rise or a fall of ``SWING_KMH`` or more (km/h in, a turn counted once)."""
    if len(speeds) < 3:
        return 0
    hi = lo = ext = speeds[0]
    direction = turns = 0
    for s in speeds[1:]:
        if direction == 0:
            hi, lo = max(hi, s), min(lo, s)
            if hi - lo >= SWING_KMH:
                direction, ext = (1 if s >= hi else -1), s
        elif direction == 1:
            if s > ext:
                ext = s
            elif ext - s >= SWING_KMH:
                turns, direction, ext = turns + 1, -1, s
        elif s < ext:
            ext = s
        elif s - ext >= SWING_KMH:
            turns, direction, ext = turns + 1, 1, s
    return turns


def _runs(points: Iterable[tuple[float, float, datetime | None]]) -> list[list[tuple[float, float, float, float, float]]]:
    """The positions as runs of legs (seconds, metres, m/s, heading, ...): a pause or a jump of the position (``trackjumps``) ends a run."""
    ordered: list[tuple[float, float, datetime]] = []
    last = -math.inf
    for lat, lon, when in points:
        if when is not None and when.timestamp() >= last:
            ordered.append((lat, lon, when))
            last = when.timestamp()
    found = trackjumps.jumps(ordered)  # (it sees every position: two in one second show that the times are cut)
    timed: list[tuple[float, float, datetime]] = []
    jumped: set[int] = set()
    for i, point in enumerate(ordered):
        if not timed or point[2].timestamp() > timed[-1][2].timestamp():  # the same moment twice: the first one stays
            if i in found:
                jumped.add(len(timed))
            timed.append(point)
    runs: list[list[tuple[float, float, float, float, float]]] = []
    legs: list[tuple[float, float, float, float, float]] = []
    prev: tuple[float, float, float] | None = None
    for i, (lat, lon, when) in enumerate(timed):
        t = when.timestamp()
        if prev is not None:
            dt = t - prev[0]
            if dt > GAP_S:
                runs.append(legs)
                legs, prev = [], None
        if prev is not None:
            d = _haversine_m(prev[1], prev[2], lat, lon)
            if i in jumped:
                runs.append(legs)
                legs, prev = [], None
            else:
                if d / dt > trackjumps.MAX_MS:  # (only a time cut to the second makes a leg that is no jump look this fast: it took longer)
                    dt += 1
                legs.append((dt, d, d / dt, _bearing(prev[1], prev[2], lat, lon), t))
        prev = (t, lat, lon)
    runs.append(legs)
    return [r for r in runs if len(r) >= 4]


def measure(points: Iterable[tuple[float, float, datetime | None]]) -> dict:
    """The figures of ONE drive, from its positions ``(lat, lon, time)`` in order. Every key is a column of ``trip_style``."""
    km_m = moving_s = idle_s = calm_s = fast_s = 0.0
    top = 0.0
    acc: list[float] = []
    brk: list[float] = []
    lat_f: list[float] = []
    counts = {"acc": 0, "brk": 0, "lat": 0}
    swings = 0
    for legs in _runs(points):
        raw = [leg[2] for leg in legs]
        smooth = [raw[0], *(0.25 * raw[i - 1] + 0.5 * raw[i] + 0.25 * raw[i + 1] for i in range(1, len(raw) - 1)), raw[-1]]
        km_m += sum(leg[1] for leg in legs)
        inside = {"acc": False, "brk": False, "lat": False}
        kmh_moving: list[float] = []
        for i in range(len(legs) - 1):
            dt = (legs[i][0] + legs[i + 1][0]) / 2
            v = (smooth[i] + smooth[i + 1]) / 2
            a = (smooth[i + 1] - smooth[i]) / dt
            if v < IDLE_MS:
                idle_s += dt
                kmh_moving.append(0.0)
                continue
            moving_s += dt
            kmh_moving.append(v * 3.6)
            top = max(top, v * 3.6)
            if v >= FAST_MS:
                fast_s += dt
            if (
                v >= 10 / 3.6
            ):  # the changes of speed count from 10 km/h up (a car that pulls away from a standstill is measured by its first metres less)
                if abs(a) <= 0.5:
                    calm_s += dt
                if a > 0.3:
                    acc.append(a)
                elif a < -0.3:
                    brk.append(-a)
            sideways = 0.0
            if v >= 6.0 and legs[i][1] >= 4 and legs[i + 1][1] >= 4:  # a heading from two metres of way is noise; from 4 m on it is a bend
                sideways = v * abs(_turn(legs[i][3], legs[i + 1][3])) / dt
                lat_f.append(sideways)
            for key, value, limit in (("acc", a, ACC_HARD), ("brk", -a, BRAKE_HARD), ("lat", sideways, LAT_HARD)):
                if value >= limit:
                    if not inside[key]:
                        counts[key] += 1  # one hard moment is one event, however many positions it spans
                    inside[key] = True
                elif value < limit * 0.6:
                    inside[key] = False
        swings += _swings(kmh_moving)
    km = km_m / 1000
    return {
        "km": round(km, 3),
        "moving_s": round(moving_s, 1),
        "idle_s": round(idle_s, 1),
        "acc_p90": _percentile(acc, 0.9),
        "brk_p90": _percentile(brk, 0.9),
        "lat_p90": _percentile(lat_f, 0.9),
        "acc_n": counts["acc"],
        "brk_n": counts["brk"],
        "lat_n": counts["lat"],
        "calm_s": round(calm_s, 1),
        "swings": swings,
        "fast_s": round(fast_s, 1),
        "top_kmh": round(top, 1) if top else None,
        "valid": 1 if km >= MIN_DRIVE_KM and moving_s >= MIN_DRIVE_MOVING_S else 0,
    }


# --- the figure --------------------------------------------------------------------------------------------------------------------------------------


def _lin(x: float | None, good: float, bad: float) -> float | None:
    """100 at ``good``, 0 at ``bad``, a straight line between (works in both directions)."""
    if x is None:
        return None
    return max(0.0, min(1.0, 1 - (x - good) / (bad - good))) * 100


def _mix(parts: list[tuple[float | None, float]]) -> int | None:
    have = [(v, w) for v, w in parts if v is not None]
    if not have:
        return None
    return round(sum(v * w for v, w in have) / sum(w for _v, w in have))


def parts_of(m) -> dict[str, int | None]:
    """The five parts (0 hard ... 100 calm) of figures that are measured or added up (``m`` is a dict or a row with the keys of ``measure``)."""
    km, ms = float(m["km"] or 0), float(m["moving_s"] or 0)

    def per100(n: int) -> float | None:
        return n / km * 100 if km else None

    return {
        "throttle": _mix([(_lin(m["acc_p90"], 1.2, 3.0), 0.6), (_lin(per100(m["acc_n"]), 0, 30), 0.4)]),
        "braking": _mix([(_lin(m["brk_p90"], 1.5, 3.8), 0.6), (_lin(per100(m["brk_n"]), 0, 15), 0.4)]),
        "corners": _mix([(_lin(m["lat_p90"], 1.2, 3.6), 0.7), (_lin(per100(m["lat_n"]), 0, 15), 0.3)]),
        "flow": _mix([(_lin(m["calm_s"] / ms if ms else None, 0.75, 0.35), 0.7), (_lin(m["swings"] / km if km else None, 1.5, 8), 0.3)]),
        "speed": _mix([(_lin(m["fast_s"] / ms if ms else None, 0, 0.2), 0.8), (_lin(m["top_kmh"], 150, 200), 0.2)]),
    }


def score_of(parts: dict[str, int | None]) -> int | None:
    return _mix([(parts[k], WEIGHTS[k]) for k in PARTS])


def combine(rows: list) -> dict:
    """Several drives as one: the sums add up, the strong ends are averaged by the time in motion, the top speed is the highest."""
    out: dict = {
        k: sum(r[k] or 0 for r in rows) for k in ("km", "moving_s", "idle_s", "acc_n", "brk_n", "lat_n", "calm_s", "swings", "fast_s")
    }
    for key in ("acc_p90", "brk_p90", "lat_p90"):
        have = [(r[key], r["moving_s"]) for r in rows if r[key] is not None and r["moving_s"]]
        total = sum(w for _v, w in have)
        out[key] = sum(v * w for v, w in have) / total if total else None
    out["top_kmh"] = max((r["top_kmh"] for r in rows if r["top_kmh"]), default=None)
    return out


# --- keeping the figures -----------------------------------------------------------------------------------------------------------------------------

_COLUMNS = (
    "km", "moving_s", "idle_s", "acc_p90", "brk_p90", "lat_p90", "acc_n", "brk_n", "lat_n", "calm_s", "swings", "fast_s", "top_kmh", "valid", "score",
)  # fmt: skip


def refresh(conn: sqlite3.Connection, vehicle_id: int, budget: int = 60) -> int:
    """Measure the recorded drives of the car that have no figures yet (or whose positions grew) and every drive whose figures were counted the old
    way: the newest first, ``budget`` of them at most."""
    rows = conn.execute(
        "SELECT t.id, COALESCE((SELECT MAX(p.seq) FROM trip_points p WHERE p.trip_id = t.id), (SELECT k.first_seq + k.n - 1 FROM trip_packed k WHERE k.trip_id = t.id)) AS last, "
        "s.last_seq AS had, s.version AS ver "
        "FROM trips t LEFT JOIN trip_style s ON s.trip_id = t.id WHERE t.vehicle_id = ? AND t.source != 'manual' "
        "AND (s.version != ? OR t.id IN (SELECT n.id FROM trips n WHERE n.vehicle_id = ? AND n.source != 'manual' "
        "ORDER BY n.date DESC, n.id DESC LIMIT ?)) "
        "ORDER BY t.date DESC, t.id DESC",
        (vehicle_id, ALGO, vehicle_id, MAX_DRIVES),
    ).fetchall()
    todo = [r for r in rows if r["last"] is not None and (r["had"] != r["last"] or r["ver"] != ALGO)][:budget]
    from . import trips

    for r in todo:
        pts = [(p["lat"], p["lon"], trips._parse_ts(p["ts"])) for p in trips.trip_points(conn, r["id"])]
        m = measure(pts)
        m["score"] = score_of(parts_of(m)) if m["valid"] else None
        conn.execute(
            f"INSERT OR REPLACE INTO trip_style (trip_id, version, last_seq, {', '.join(_COLUMNS)}) VALUES (?, ?, ?, {', '.join('?' for _ in _COLUMNS)})",
            (r["id"], ALGO, r["last"], *(m[c] for c in _COLUMNS)),
        )
    return len(todo)


def _drives(
    conn: sqlite3.Connection, vehicle_id: int, since: str, until: str = "9999-12-31", drivers: list[str] | None = None
) -> list[dict]:
    from . import trips

    theirs = f"AND t.driver IN ({', '.join('?' * len(drivers))}) " if drivers else ""
    rows = conn.execute(
        "SELECT s.*, t.id AS tid, t.date, t.consumption_l100, t.consumption_kwh100, t.avg_kmh AS own_kmh, t.bc_minutes AS own_min, "
        "t.distance_km AS trip_km FROM trip_style s JOIN trips t ON t.id = s.trip_id "
        f"WHERE t.vehicle_id = ? AND s.valid = 1 AND t.date >= ? AND t.date <= ? {theirs}ORDER BY t.date DESC, t.id DESC",
        (vehicle_id, since, until, *(drivers or ())),
    ).fetchall()
    out = [dict(r) for r in rows]
    for r in out:  # the trip computer's consumption of another drive is nobody's
        if not trips.computer_fits(r["own_kmh"], r["own_min"], r["trip_km"]):
            r["consumption_l100"] = r["consumption_kwh100"] = None
    return out


def _figure(rows: list) -> dict | None:
    """Parts and figure of drives together (None when there is not enough: ``MIN_DRIVES`` drives and ``MIN_KM`` kilometres)."""
    if len(rows) < MIN_DRIVES:
        return None
    total = combine(rows)
    if total["km"] < MIN_KM:
        return None
    parts = parts_of(total)
    score = score_of(parts)
    return None if score is None else {"score": score, "parts": parts, "total": total}


def saving(rows: list) -> float | None:
    """What the calmest third of the drives needs less than the hardest third, in per cent - from the car's OWN consumption values of these drives
    (None while there are too few of them or no clear difference)."""
    best = None
    for column in ("consumption_l100", "consumption_kwh100"):
        have = [(r["score"], r[column]) for r in rows if r["score"] is not None and r[column]]
        if len(have) >= 9 and (best is None or len(have) > len(best)):
            best = have
    if not best:
        return None
    best.sort(key=lambda x: -x[0])
    third = len(best) // 3
    calm, hard = best[:third], best[-third:]
    if calm[-1][0] - hard[0][0] < 10:
        return None
    calm_avg, hard_avg = sum(c for _s, c in calm) / third, sum(c for _s, c in hard) / third
    pct = (hard_avg - calm_avg) / hard_avg * 100
    return round(pct) if pct >= 3 else None


def report(
    conn: sqlite3.Connection,
    vehicle_id: int,
    days: int | None = 30,
    today: date | None = None,
    budget: int = 60,
    drivers: list[str] | None = None,
) -> dict:
    """What the drives of the last ``days`` days say (None: all of them). ``ready`` is False while there are too few drives to say anything."""
    today = today or date.today()
    refresh(conn, vehicle_id, budget)
    since = (today - timedelta(days=days - 1)).isoformat() if days else "0000-00-00"
    rows = _drives(conn, vehicle_id, since, drivers=drivers)
    km = sum(r["km"] for r in rows)
    out: dict = {"ready": False, "n": len(rows), "km": km, "need_drives": MIN_DRIVES, "need_km": MIN_KM, "days": days}
    fig = _figure(rows)
    if not fig:
        return out
    parts = fig["parts"]
    known = {k: v for k, v in parts.items() if v is not None}
    weakest = min(known, key=lambda k: known[k])
    strongest = max(known, key=lambda k: known[k])
    trend = None
    if days:
        before = _figure(
            _drives(
                conn,
                vehicle_id,
                (today - timedelta(days=2 * days - 1)).isoformat(),
                (today - timedelta(days=days)).isoformat(),
                drivers=drivers,
            )
        )
        if before and abs(fig["score"] - before["score"]) >= TREND_STEP:
            trend = fig["score"] - before["score"]
        elif before:
            trend = 0
    streak = 0
    for r in _drives(conn, vehicle_id, "0000-00-00", drivers=drivers)[:60]:
        if r["score"] is None or r["score"] < STREAK_MIN:
            break
        streak += 1
    calm = [r for r in rows if r["km"] >= 5 and r["score"] is not None]
    best = max(calm, key=lambda r: (r["score"], r["date"], r["tid"]), default=None)
    total = fig["total"]
    out.update(
        ready=True,
        score=fig["score"],
        level=level(fig["score"]),
        tone=tone(fig["score"]),
        parts=parts,
        weakest=weakest if known[weakest] < 80 else None,  # a part that is fine has no tip
        strongest=strongest,
        trend=trend,
        streak=streak,
        best={"id": best["tid"], "date": best["date"], "score": best["score"], "km": best["km"]} if best else None,
        saving_pct=saving(rows),
        hard_per_100=total["brk_n"] / total["km"] * 100 if total["km"] else None,
        idle_pct=round(total["idle_s"] / (total["idle_s"] + total["moving_s"]) * 100) if total["idle_s"] + total["moving_s"] else None,
        top_kmh=total["top_kmh"],
        moving_kmh=total["km"] / total["moving_s"] * 3600 if total["moving_s"] else None,
    )
    return out
