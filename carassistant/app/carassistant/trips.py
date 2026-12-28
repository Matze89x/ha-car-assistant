"""Trip log: GPX import, distance maths, CSV / PDF / GPX export.

The PDF is an *overview of recorded data*, not a tax-authority-approved logbook (those have strict formal rules).
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sqlite3
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from pathlib import Path

from defusedxml import ElementTree as ET  # a GPX file is untrusted input: no entity tricks
from defusedxml.common import DefusedXmlException

from . import csvtext, diag, routes, trackjumps, tripnames

MAX_GPX_BYTES = 10 * 1024 * 1024


class GpxError(ValueError):
    pass


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def track_distance_km(points: list[tuple[float, float, str | None]]) -> float:
    return sum(haversine_km(a[0], a[1], b[0], b[1]) for a, b in pairwise(points))


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_gpx(data: bytes) -> list[tuple[float, float, str | None]]:
    """Return ``(lat, lon, iso_time_or_None)`` for the first track (or route) of a GPX file."""
    if len(data) > MAX_GPX_BYTES:
        raise GpxError("err.gpx_big")
    head = data[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in data.lower():
        raise GpxError("err.gpx_invalid")
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, DefusedXmlException):
        raise GpxError("err.gpx_invalid") from None
    points: list[tuple[float, float, str | None]] = []
    for elem in root.iter():
        if _localname(elem.tag) not in ("trkpt", "rtept"):
            continue
        try:
            lat, lon = float(elem.attrib["lat"]), float(elem.attrib["lon"])
        except (KeyError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        ts = None
        for child in elem:
            if _localname(child.tag) == "time" and child.text:
                ts = child.text.strip()
        points.append((lat, lon, ts))
    if len(points) < 2:
        raise GpxError("err.gpx_empty")
    return points


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _place(lat: float, lon: float) -> str:
    return f"{lat:.5f}, {lon:.5f}"


def import_gpx(conn: sqlite3.Connection, vehicle_id: int, data: bytes, category: str | None = None) -> int:
    category = category or tripnames.default_category(conn, vehicle_id)
    points = parse_gpx(data)
    first, last = _parse_ts(points[0][2]), _parse_ts(points[-1][2])
    first, last = (
        t.astimezone() if t else None for t in (first, last)
    )  # local time like the trips made from a track (a naive time is read as local)
    day = (first or datetime.now().astimezone()).date().isoformat()
    from .entities import FUTURE_GRACE  # (here: entities itself reads this module)

    if any(t and t > datetime.now().astimezone() + FUTURE_GRACE for t in (first, last)):
        raise GpxError("err.trip_future")
    start, end = (t.strftime("%H:%M") if t else None for t in (first, last))
    over_day = last.date().isoformat() if first and last else None  # written only when the two times do not already say it
    end_date = over_day if over_day and over_day != end_day(day, start, end) else None
    distance = round(track_distance_km(points), 2)
    trip_id = conn.execute(
        """INSERT INTO trips(vehicle_id, date, start_time, end_time, end_date, start_place, end_place, category, source, distance_km, driver)
           VALUES(?,?,?,?,?,?,?,?, 'gpx', ?, ?)""",
        (
            vehicle_id,
            day,
            start,
            end,
            end_date,
            _place(points[0][0], points[0][1]),
            _place(points[-1][0], points[-1][1]),
            category,
            distance,
            tripnames.usual(conn, vehicle_id, "driver") or None,
        ),
    ).lastrowid
    # keep the stored track reasonably small: at most ~2000 points, always including the last one
    step = max(1, len(points) // 2000)
    sampled = points[::step]
    if sampled[-1] != points[-1]:
        sampled.append(points[-1])
    conn.executemany(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
        [(trip_id, i, p[0], p[1], p[2]) for i, p in enumerate(sampled)],
    )
    return trip_id


TRIP_GAP = timedelta(minutes=10)  # no point for this long = the drive is over
OFF_SLACK = timedelta(seconds=60)  # how long after "ignition off" a last position still belongs to the drive that just ended
TRIP_MIN_KM = 0.3
TRIP_MIN_POINTS = (
    2  # the start and the arrival: a tracker that reports now and then gives no more for a short leg (the way back from the shop)
)
STOP_MIN = timedelta(
    minutes=15
)  # reports that keep coming from one place for this long are a STOP between two drives (a phone that walks about in a shop)
STOP_RADIUS_M = 250.0  # "one place": the shop and its car park
# ``vehicle_track.trip_id`` of what a parked car still said (0 = standing around at a stop, which the next look goes on trimming)
PARKED_REPORT = -1
# a car that just arrived and says nothing for this long, then starts from the same place, was parked in between
PARKED_SILENCE = timedelta(minutes=3)
WALK_MS = 3.0  # slower than this between two reports is somebody walking about (the end of a stop); faster is the car setting off

WAITING_NOTE_S = 1800  # a run that has gone on this long without ending is worth a line of the diagnosis (a tracker that never rests makes ONE endless drive)


def _note(vehicle_id, run, prev, now, ign, parked, quiet, outcome, km=None, closed_by=None) -> None:
    """For the diagnosis report: what became of one run of positions and why - how many positions, how long, how long after the one before, who closed it. Only
    counts and seconds, never a place. (A decision is noted once; a run that is still open once an hour, and only when it has gone on for half an hour.)"""
    if not diag.on():
        return
    first, last = datetime.fromisoformat(run[0][1]), datetime.fromisoformat(run[-1][1])
    span = (last - first).total_seconds()
    key: tuple = (run[0][1], run[-1][1], outcome)
    if outcome == "waiting":
        if span < WAITING_NOTE_S:
            return
        key = (run[0][1], outcome, int(now.timestamp() // 3600))
    gap = (first - datetime.fromisoformat(prev[-1][1])).total_seconds() if prev else None
    diag.trip(
        vehicle_id,
        key,
        outcome=outcome,
        pts=len(run),
        km=km if km is not None else 0.0,
        span=span,
        gap=gap,
        closed=closed_by or ("quiet" if quiet else "ignition" if parked else "open"),
        ign=(ign["value"] if ign else None),
    )


def _near(a, b, metres: float | None = None) -> bool:
    return haversine_km(a[0], a[1], b[0], b[1]) * 1000 <= (STOP_RADIUS_M if metres is None else metres)


def _load(conn: sqlite3.Connection, ids: list[int]) -> list[tuple[float, float, str]]:
    """The positions ``(lat, lon, ts)`` of these rows of the track, in the order of the ids."""
    where = {
        r["id"]: r
        for r in conn.execute("SELECT id, lat, lon, ts FROM vehicle_track WHERE id IN (SELECT value FROM json_each(?))", (json.dumps(ids),))
    }
    return [(where[i]["lat"], where[i]["lon"], where[i]["ts"]) for i in ids]


def find_stops(points: list[tuple[float, float, str]]) -> list[tuple[int, int]]:
    """The stops in a run of positions, as ``(first, last)`` indexes: reports that keep coming from within ``STOP_RADIUS_M`` of one place for ``STOP_MIN``.
    A phone that is taken into a shop keeps reporting - without this the way there, the time in the shop and the way back are ONE endless drive."""
    stops: list[tuple[int, int]] = []
    n, i = len(points), 0
    while i < n - 1:
        j = i
        while j + 1 < n and _near(points[i], points[j + 1]):
            j += 1
        if j > i and datetime.fromisoformat(points[j][2]) - datetime.fromisoformat(points[i][2]) >= STOP_MIN:
            stops.append((i, j))
            i = j
        else:
            i += 1
    return stops


def _legs(n: int, stops: list[tuple[int, int]]) -> tuple[list[list[int]], list[int]]:
    """The drives between the stops (the first report of a stop ends the drive before it, the last one begins the drive after it) and the reports in between
    that are only standing around."""
    legs: list[list[int]] = []
    dropped: list[int] = []
    start = 0
    for a, b in stops:
        legs.append(list(range(start, a + 1)))
        dropped.extend(range(a + 1, b))
        start = b
    legs.append(list(range(start, n)))
    return legs, dropped


def _tail_is_stop(conn: sqlite3.Connection, run: list[tuple[int, str]]) -> bool:
    """Does a run that has not ended finish in a stop (the last ``STOP_MIN`` of its reports all from one place)? Only the end of the run is looked at - a drive
    that still goes on is thousands of positions and must not be read again at every report."""
    last = datetime.fromisoformat(run[-1][1])
    if last - datetime.fromisoformat(run[0][1]) < STOP_MIN:
        return False
    anchor, end = None, len(run)
    while end > 0:
        pts = _load(conn, [rid for rid, _ in run[max(0, end - 60) : end]])
        anchor = anchor or pts[-1]
        for point in reversed(pts):
            if not _near(anchor, point, 2 * STOP_RADIUS_M):  # (twice as wide as a stop: the exact test comes with the whole run)
                return False
            if last - datetime.fromisoformat(point[2]) >= STOP_MIN:
                return True
        end -= 60
    return False


def _trim_leading_stop(conn: sqlite3.Connection, vehicle_id: int, run: list[tuple[int, str]]) -> None:
    """A stop was cut from the reports before this run (its standing-around reports are marked ``trip_id = 0``): those that go on coming from the same place
    are the same stop. All but the newest are dropped, so that the drive after the stop begins where the car stood last - not in the middle of the shop."""
    first_id, first_ts = run[0]
    pred = conn.execute(
        "SELECT lat, lon, ts, trip_id FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NOT NULL AND (ts < ? OR (ts = ? AND id < ?)) "
        "ORDER BY ts DESC, id DESC LIMIT 1",
        (vehicle_id, first_ts, first_ts, first_id),
    ).fetchone()
    if pred is None or pred["trip_id"] != 0:
        return
    if datetime.fromisoformat(first_ts) - datetime.fromisoformat(pred["ts"]) > TRIP_GAP:
        return
    head = _load(conn, [rid for rid, _ in run[:60]])
    if not _near((pred["lat"], pred["lon"]), head[0], 2 * STOP_RADIUS_M):
        return
    k = 0
    while k + 1 < len(head):
        a, b = head[k], head[k + 1]
        seconds = max(1.0, (datetime.fromisoformat(b[2]) - datetime.fromisoformat(a[2])).total_seconds())
        if not _near(head[0], b, 2 * STOP_RADIUS_M) or haversine_km(a[0], a[1], b[0], b[1]) * 1000 / seconds >= WALK_MS:
            break  # (the car sets off: this is where the next drive begins)
        k += 1
    if k:
        conn.executemany("UPDATE vehicle_track SET trip_id = 0 WHERE id = ?", [(rid,) for rid, _ts in run[:k]])
        del run[:k]


def _trim_parked_start(conn: sqlite3.Connection, vehicle_id: int, run: list[tuple[int, str]]) -> None:
    """A car that has arrived goes on reporting its place for a moment and then falls silent; minutes later it sets off. What it said before the silence is
    the end of the parking, not the start of the next drive - without this the next trip began a minute after the last one had ended. Only where the car did
    not move during the silence, and not after a drive that was closed by silence alone (what follows may be the rest of that drive)."""
    first_id, first_ts = run[0]
    pred = conn.execute(
        "SELECT lat, lon, ts, trip_id FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NOT NULL AND (ts < ? OR (ts = ? AND id < ?)) "
        "ORDER BY ts DESC, id DESC LIMIT 1",
        (vehicle_id, first_ts, first_ts, first_id),
    ).fetchone()
    if pred is None or pred["trip_id"] == 0 or datetime.fromisoformat(first_ts) - datetime.fromisoformat(pred["ts"]) > TRIP_GAP:
        return
    if _SILENT.get((str(conn.execute("PRAGMA database_list").fetchone()[2]), vehicle_id)) == pred["trip_id"]:
        return
    head = _load(conn, [rid for rid, _ in run[:60]])
    parked = (pred["lat"], pred["lon"])
    for k in range(len(head) - 1):
        if not _near(parked, head[k]):
            return
        if datetime.fromisoformat(head[k + 1][2]) - datetime.fromisoformat(head[k][2]) >= PARKED_SILENCE:
            if _near(parked, head[k + 1]):
                conn.executemany(f"UPDATE vehicle_track SET trip_id = {PARKED_REPORT} WHERE id = ?", [(rid,) for rid, _ts in run[: k + 1]])
                del run[: k + 1]
            return


def _delivered_by(conn: sqlite3.Connection, vehicle_id: int, first_ts: str, last_ts: str) -> str | None:
    """Who delivered the points of a drive (``vehicle_track.src``: plugin and version), in the order they came: one text, or ``A 8.0 → A 8.1`` when a plugin
    was updated while the car drove (never more than three, so it stays a line). None when the points do not say - the trip then shows no name, as before."""
    rows = conn.execute(
        "SELECT src, MIN(ts) AS first FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL AND ts BETWEEN ? AND ? AND src IS NOT NULL "
        "GROUP BY src ORDER BY first LIMIT 3",
        (vehicle_id, first_ts, last_ts),
    ).fetchall()
    return " → ".join(r["src"] for r in rows) or None


def via_names(via: str | None) -> str:
    """What the trip page says about WHO recorded it: the name of the plugin only, without its version (``Example car 8.0`` -> ``Example car``; a plugin that was
    updated during the drive shows once). The version stays stored in the trip."""
    names: list[str] = []
    for part in (via or "").split(" → "):
        name = re.sub(r"\s+v?\d[\w.+-]*$", "", part.strip()).strip()
        if name and name not in names:
            names.append(name)
    return " → ".join(names)


def running(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict | None:
    """The drive that is being recorded right now: since when, from where and how far. None when the newest open positions are old or there are
    none. The same gap as ``from_track`` ends it, so this is exactly what will become the trip."""
    now = now or datetime.now(UTC)
    points: list[tuple[float, float, str]] = []
    newer = now
    rows = conn.execute(
        "SELECT ts, lat, lon FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL ORDER BY ts DESC, id DESC", (vehicle_id,)
    )
    for r in rows:
        when = datetime.fromisoformat(r["ts"])
        if newer - when > TRIP_GAP:
            break
        points.append((r["lat"], r["lon"], r["ts"]))
        newer = when
    if len(points) < TRIP_MIN_POINTS:
        return None
    points.reverse()
    return {"since": datetime.fromisoformat(points[0][2]), "start": points[0][:2], "km": track_distance_km(points)}


def _keep_streets(conn: sqlite3.Connection, trip_id: int, first: tuple, last: tuple) -> None:
    from . import places

    streets = [(places.here_cached(conn, p[0], p[1]) or ("", ""))[1] or None for p in (first, last)]
    conn.execute("UPDATE trips SET start_street = ?, end_street = ? WHERE id = ?", (*streets, trip_id))


def _extend_following_trip(conn: sqlite3.Connection, vehicle_id: int, run: list[tuple[int, str]]) -> bool:
    """Positions that arrive LATE (a car without a connection sent its first minutes after the drive was made a trip) and lie right before a trip of the track
    (no gap over ten minutes): they become the start of that trip - its start time, place and distance are made right. False when no trip follows."""
    last_ts = run[-1][1]
    nxt = conn.execute(
        "SELECT trip_id, ts FROM vehicle_track WHERE vehicle_id = ? AND trip_id > 0 AND ts > ? ORDER BY ts, id LIMIT 1",
        (vehicle_id, last_ts),
    ).fetchone()
    if nxt is None or datetime.fromisoformat(nxt["ts"]) - datetime.fromisoformat(last_ts) > TRIP_GAP:
        return False
    trip = conn.execute("SELECT id, distance_km FROM trips WHERE id = ? AND source = 'track'", (nxt["trip_id"],)).fetchone()
    if trip is None:
        return False
    routes.unpack(conn, trip["id"])  # (an older drive may be packed: back into rows before it grows)
    head = conn.execute("SELECT lat, lon, ts FROM trip_points WHERE trip_id = ? AND seq = 0", (nxt["trip_id"],)).fetchone()
    if head is None or head["ts"] != nxt["ts"]:
        return False  # (only the very start of a trip can be pushed back; a point inside a trip is not handled)
    points = _load(conn, [rid for rid, _ts in run])
    first_point = (head["lat"], head["lon"], head["ts"])
    added = track_distance_km([*points, first_point])
    first = datetime.fromisoformat(points[0][2]).astimezone()
    step = max(1, len(points) // 2000)
    sampled = points[::step]
    n = len(sampled)
    conn.execute(
        "UPDATE trip_points SET seq = seq + ? WHERE trip_id = ?", (n + 1_000_000, trip["id"])
    )  # (two steps: the key must stay free)
    conn.execute("UPDATE trip_points SET seq = seq - 1000000 WHERE trip_id = ?", (trip["id"],))
    conn.executemany(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
        [(trip["id"], i, p[0], p[1], p[2]) for i, p in enumerate(sampled)],
    )
    conn.execute(  # (a date and time set by hand stay; the real start has arrived, so the suggestion of one is done with)
        "UPDATE trips SET date = CASE WHEN start_manual THEN date ELSE ? END, start_time = CASE WHEN start_manual THEN start_time ELSE ? END, "
        "start_place = ?, distance_km = ?, start_est = NULL WHERE id = ?",
        (
            first.date().isoformat(),
            first.strftime("%H:%M"),
            _place(points[0][0], points[0][1]),
            round((trip["distance_km"] or 0) + added, 2),
            trip["id"],
        ),
    )
    _keep_driver_late(conn, vehicle_id, trip["id"], [rid for rid, _ts in run])
    tail = conn.execute("SELECT lat, lon FROM trip_points WHERE trip_id = ? ORDER BY seq DESC LIMIT 1", (trip["id"],)).fetchone()
    _keep_streets(conn, trip["id"], points[0], (tail["lat"], tail["lon"], ""))
    conn.executemany(f"UPDATE vehicle_track SET trip_id = {int(trip['id'])} WHERE id = ?", [(rid,) for rid, _ts in run])
    return True


def _keep_driver(conn: sqlite3.Connection, trip_id: int, ids: list[int], usual: str = "") -> None:
    """The driver reported while these positions were driven, on the drive made of them - for a NEW drive with nobody reported the ``usual`` driver of the
    car. Never over what a person set; over another name only where that is the usual one and the reports of the whole drive name somebody else."""
    name = tripnames.of_positions(conn, ids) or usual
    if name:
        conn.execute("UPDATE trips SET driver = ? WHERE id = ? AND driver_manual = 0 AND COALESCE(driver, '') = ''", (name, trip_id))


def _keep_driver_late(conn: sqlite3.Connection, vehicle_id: int, trip_id: int, ids: list[int]) -> None:
    """Positions that arrived late join a drive: its driver follows the reports, also in place of the usual driver it was given for want of one."""
    before = [r["id"] for r in conn.execute("SELECT id FROM vehicle_track WHERE vehicle_id = ? AND trip_id = ?", (vehicle_id, trip_id))]
    name = tripnames.of_positions(conn, [*before, *ids])
    if name:  # (a drive whose own positions named somebody keeps that name, also when it was renamed on the list since)
        usual = "" if tripnames.of_positions(conn, before) else tripnames.usual(conn, vehicle_id, "driver")
        conn.execute(
            "UPDATE trips SET driver = ? WHERE id = ? AND driver_manual = 0 AND COALESCE(driver, '') IN ('', ?)", (name, trip_id, usual)
        )


_SILENT: dict[tuple[str, int], int] = {}  # (database, car) -> the drive that was closed by silence alone (nothing said the car was parked)
REANNOUNCE_KM = 1.0  # a drive that grew by this much after its message is told again


def _extend_previous_trip(
    conn: sqlite3.Connection, vehicle_id: int, run: list[tuple[int, str]], points: list[tuple[float, float, str]]
) -> bool:
    """Positions that arrive AFTER their drive was closed by silence - a dead zone, the car drove on and delivers them later: without a gap over ten
    minutes by their OWN times they are the rest of that drive, not a second one. False when no such drive is waiting."""
    key = (str(conn.execute("PRAGMA database_list").fetchone()[2]), vehicle_id)
    trip = conn.execute("SELECT id, distance_km FROM trips WHERE id = ? AND source = 'track'", (_SILENT.get(key, 0),)).fetchone()
    if trip is None:
        return False
    routes.unpack(conn, trip["id"])
    tail = conn.execute("SELECT seq, lat, lon, ts FROM trip_points WHERE trip_id = ? ORDER BY seq DESC LIMIT 1", (trip["id"],)).fetchone()
    if tail is None or not timedelta(0) <= datetime.fromisoformat(points[0][2]) - datetime.fromisoformat(tail["ts"]) <= TRIP_GAP:
        return False
    added = track_distance_km([(tail["lat"], tail["lon"], tail["ts"]), *points])
    step = max(1, len(points) // 2000)
    sampled = points[::step]
    if sampled[-1] != points[-1]:
        sampled.append(points[-1])
    conn.executemany(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
        [(trip["id"], tail["seq"] + 1 + i, p[0], p[1], p[2]) for i, p in enumerate(sampled)],
    )
    conn.execute(
        "UPDATE trips SET end_time = CASE WHEN end_manual THEN end_time ELSE ? END, end_place = ?, distance_km = ? WHERE id = ?",
        (
            datetime.fromisoformat(points[-1][2]).astimezone().strftime("%H:%M"),
            _place(points[-1][0], points[-1][1]),
            round((trip["distance_km"] or 0) + added, 2),
            trip["id"],
        ),
    )
    _keep_driver_late(conn, vehicle_id, trip["id"], [rid for rid, _ts in run])
    head = conn.execute("SELECT lat, lon FROM trip_points WHERE trip_id = ? ORDER BY seq LIMIT 1", (trip["id"],)).fetchone()
    _keep_streets(conn, trip["id"], (head["lat"], head["lon"], ""), points[-1])
    conn.executemany(f"UPDATE vehicle_track SET trip_id = {int(trip['id'])} WHERE id = ?", [(rid,) for rid, _ts in run])
    from . import places

    places.kick()
    if added >= REANNOUNCE_KM:  # the message told a drive that had not ended: the right one follows
        from . import notify

        conn.execute("DELETE FROM notify_state WHERE key LIKE ?", (f"%:trip:{vehicle_id}:{trip['id']}",))
        notify.trip_ended()
    return True


# A recording that begins with a gap: the car was last seen clearly elsewhere (it left an underground car park without reception, say). The time it set off is
# then ESTIMATED and only suggested - the trip itself stays as recorded until a person takes the suggestion.
EST_GAP_KM = 0.5  # nearer than this the car was there already: nothing is missing
EST_MAX_KM = 20.0  # farther than this nothing can be said
EST_MAX_LEAD = timedelta(minutes=60)
EST_SPEED_KMH = (15.0, 80.0)  # the drive's own average speed, kept within these


def estimate_start(conn: sqlite3.Connection, vehicle_id: int, trip_id: int) -> None:
    """(Re)computes ``trips.start_est`` of a recorded trip (UTC ISO, or NULL): the way from where the car was last seen to the first position of the drive, at the
    drive's own speed - never before it was last seen, at most ``EST_MAX_LEAD`` back. When the car's trip computer measured a longer drive (``bc_minutes``), its
    figure is taken instead."""
    trip = conn.execute("SELECT distance_km, bc_minutes FROM trips WHERE id = ?", (trip_id,)).fetchone()
    points = trip_points(conn, trip_id)
    estimate = None
    seen = (
        points
        and conn.execute(
            "SELECT lat, lon, ts FROM vehicle_track WHERE vehicle_id = ? AND ts < ? ORDER BY ts DESC, id DESC LIMIT 1",
            (vehicle_id, points[0]["ts"]),
        ).fetchone()
    )
    if seen:
        gap = haversine_km(seen["lat"], seen["lon"], points[0]["lat"], points[0]["lon"])
        if EST_GAP_KM < gap <= EST_MAX_KM:
            first, last = datetime.fromisoformat(points[0]["ts"]), datetime.fromisoformat(points[-1]["ts"])
            hours = (last - first).total_seconds() / 3600
            speed = min(max((trip["distance_km"] or 0) / hours if hours > 0 else 0, EST_SPEED_KMH[0]), EST_SPEED_KMH[1])
            floor = datetime.fromisoformat(seen["ts"]) + timedelta(minutes=1)
            began = max(first - min(timedelta(hours=gap / speed), EST_MAX_LEAD), floor)
            if trip["bc_minutes"]:
                measured = last - timedelta(minutes=trip["bc_minutes"])
                if max(floor, first - EST_MAX_LEAD) <= measured < first:
                    began = measured
            if began.replace(second=0) < first.replace(second=0):  # (the same minute: nothing to suggest)
                estimate = began.isoformat(timespec="seconds")
    conn.execute("UPDATE trips SET start_est = ? WHERE id = ?", (estimate, trip_id))


def _estimate_following(conn: sqlite3.Connection, vehicle_id: int, last_ts: str) -> None:
    """A drive made from positions that arrived late lies before another one: where that one's car was last seen is now newer, its suggestion is made again."""
    row = conn.execute(
        "SELECT id FROM trips WHERE start_est IS NOT NULL AND id = "
        "(SELECT trip_id FROM vehicle_track WHERE vehicle_id = ? AND trip_id > 0 AND ts > ? ORDER BY ts, id LIMIT 1)",
        (vehicle_id, last_ts),
    ).fetchone()
    if row:
        estimate_start(conn, vehicle_id, row["id"])


def suggested_start(trip: sqlite3.Row) -> dict | None:
    """The suggested start of a trip in local time, ``{"date": "YYYY-MM-DD", "time": "HH:MM"}``, or None."""
    if not trip["start_est"]:
        return None
    when = datetime.fromisoformat(trip["start_est"]).astimezone()
    return {"date": when.date().isoformat(), "time": when.strftime("%H:%M")}


def answer_estimate(conn: sqlite3.Connection, vehicle_id: int, trip_id: int, take: bool) -> bool:
    """The one tap on the suggestion: ``take`` it (only the date and the time of the start; they count as set by hand from then on) or dismiss it. A suggestion
    that is gone meanwhile (the real start arrived) changes nothing. False: the car has no such trip."""
    trip = conn.execute("SELECT start_est FROM trips WHERE id = ? AND vehicle_id = ?", (trip_id, vehicle_id)).fetchone()
    if trip is None:
        return False
    found = suggested_start(trip)
    if found and take:
        conn.execute("UPDATE trips SET date = ?, start_time = ?, start_manual = 1 WHERE id = ?", (found["date"], found["time"], trip_id))
    conn.execute("UPDATE trips SET start_est = NULL WHERE id = ?", (trip_id,))
    return True


_LOOKED: dict[tuple[str, int], tuple[tuple, float]] = {}  # (database, car) -> (what the track looked like, when it was looked at)
LOOK_EVERY = 60.0  # seconds: the page that opens the log book looks at the track at most this often while nothing new has come


def from_track_when_changed(conn: sqlite3.Connection, vehicle_id: int) -> int:
    """``from_track`` for the page that shows the trips: it measured the whole open track at every visit (a tracker that reports all day is thousands of
    points). Now it runs when the track or the ignition changed since the last look, or after ``LOOK_EVERY`` seconds (a drive ends by time alone)."""
    import time

    mark = conn.execute(
        "SELECT COUNT(*), COALESCE(MAX(id), 0) FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL", (vehicle_id,)
    ).fetchone()
    ign = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'ignition'", (vehicle_id,)).fetchone()
    signature = (mark[0], mark[1], ign["value"] if ign else None, ign["updated"] if ign else None)
    key = (str(conn.execute("PRAGMA database_list").fetchone()[2]), vehicle_id)
    seen = _LOOKED.get(key)
    now = time.monotonic()
    if seen and seen[0] == signature and now - seen[1] < LOOK_EVERY:
        return 0
    made = from_track(conn, vehicle_id)
    _LOOKED[key] = (signature, now)
    return made


def from_track(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> int:
    """Turn the positions a plugin delivered (``vehicle_track``) into trips of the log book. A drive is a run of points with no gap
    over ten minutes; it becomes a trip once nothing new has come for that long (or the ignition went off). Two positions are enough for a leg, but
    a hop under 300 m or a single position is left out - and only when nothing new has come for ten minutes, never at the first moment the ignition says
    off. A run in which the reports keep coming from one place for a quarter of an hour (a phone in a shop) is cut at that stop: the way there and the way
    back are two trips and the standing around is in neither. Returns the number of trips made. Safe to call as often as you like."""
    now = now or datetime.now(UTC)
    # first only the ids and times: a drive that is still going (or a tracker that never stops reporting) is a run of thousands of points, and it was read
    # and measured again at every look at the trips page; the coordinates are fetched for the runs that are over
    rows = conn.execute(
        "SELECT id, ts FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL ORDER BY ts, id", (vehicle_id,)
    ).fetchall()
    ign = conn.execute("SELECT value, updated FROM live WHERE vehicle_id = ? AND key = 'ignition'", (vehicle_id,)).fetchone()
    runs: list[list[tuple[int, str]]] = []
    before: datetime | None = None
    for rid, ts in rows:
        when = datetime.fromisoformat(ts)
        if runs and before is not None and when - before <= TRIP_GAP:
            runs[-1].append((rid, ts))
        else:
            runs.append([(rid, ts)])
        before = when
    if runs:
        _trim_leading_stop(conn, vehicle_id, runs[0])
        _trim_parked_start(conn, vehicle_id, runs[0])
    made = 0
    for at, run in enumerate(runs):
        last_ts = run[-1][1]
        prev = runs[at - 1] if at else None
        parked = bool(
            ign and ign["value"] == "off" and (_parse_ts(ign["updated"]) or now) >= datetime.fromisoformat(last_ts) - OFF_SLACK
        )  # the ignition went off after the last point (or a moment before it: a car sends its place once more): the drive is over now
        quiet = now - datetime.fromisoformat(last_ts) > TRIP_GAP  # nothing new for ten minutes: the drive is over for certain
        open_run = not quiet and not parked
        if not open_run and _extend_following_trip(conn, vehicle_id, run):
            continue  # (late positions of the start of a drive that is a trip already)
        if open_run and not _tail_is_stop(conn, run):
            _note(vehicle_id, run, prev, now, ign, parked, quiet, "waiting")
            continue  # still driving (or just stopped): wait
        points = _load(conn, [rid for rid, _ts in run])
        stops = find_stops(points)
        if open_run and not (stops and stops[-1][1] == len(points) - 1):
            _note(vehicle_id, run, prev, now, ign, parked, quiet, "waiting")
            continue  # (it looked like a stop, but the exact test says it is not one yet)
        legs, dropped = _legs(len(points), stops)
        if open_run:
            legs.pop()  # the last report of the stop stays: the next drive begins there (the ones before it are only standing around)
        for a, b in stops:
            _note(vehicle_id, run[a : b + 1], None, now, ign, parked, quiet, "stop", closed_by="stop")
        if dropped:
            conn.executemany("UPDATE vehicle_track SET trip_id = 0 WHERE id = ?", [(run[i][0],) for i in dropped])
        before_leg = prev
        for k, leg in enumerate(legs):
            rows_of = [run[i] for i in leg]
            ids = [(rid,) for rid, _ts in rows_of]
            leg_points = [points[i] for i in leg]
            ends_the_run = k == len(legs) - 1 and not open_run  # only the last drive of a run waits for what may still come
            closed = quiet or not ends_the_run or open_run
            by = None if ends_the_run else "stop"
            distance = round(track_distance_km(leg_points), 2)
            if k == 0 and _extend_previous_trip(conn, vehicle_id, rows_of, leg_points):
                if not (quiet and not parked and len(legs) == 1):
                    _SILENT.pop((str(conn.execute("PRAGMA database_list").fetchone()[2]), vehicle_id), None)
                before_leg = rows_of
                continue
            if len(leg_points) < TRIP_MIN_POINTS or distance < TRIP_MIN_KM:
                _note(vehicle_id, rows_of, before_leg, now, ign, parked, quiet, "left out", distance, closed_by=by)
                if closed:  # only now it is certain that nothing more comes: a hop that is too short is left out
                    conn.executemany("UPDATE vehicle_track SET trip_id = 0 WHERE id = ?", ids)
                before_leg = rows_of
                continue  # (closed early by the ignition alone, it may be the first moments of a drive whose ignition signal came late: it waits for the rest)
            _note(vehicle_id, rows_of, before_leg, now, ign, parked, quiet, "trip", distance, closed_by=by)
            before_leg = rows_of
            first, last = datetime.fromisoformat(leg_points[0][2]).astimezone(), datetime.fromisoformat(leg_points[-1][2]).astimezone()
            trip_id = conn.execute(
                """INSERT INTO trips(vehicle_id, date, start_time, end_time, start_place, end_place, category, source, distance_km, via)
                   VALUES(?,?,?,?,?,?,?, 'track', ?, ?)""",
                (
                    vehicle_id,
                    first.date().isoformat(),
                    first.strftime("%H:%M"),
                    last.strftime("%H:%M"),
                    _place(leg_points[0][0], leg_points[0][1]),
                    _place(leg_points[-1][0], leg_points[-1][1]),
                    tripnames.default_category(conn, vehicle_id),
                    distance,
                    _delivered_by(conn, vehicle_id, rows_of[0][1], rows_of[-1][1]),
                ),
            ).lastrowid
            _keep_streets(conn, trip_id, leg_points[0], leg_points[-1])
            _keep_driver(conn, trip_id, [rid for rid, _ts in rows_of], tripnames.usual(conn, vehicle_id, "driver"))
            step = max(1, len(leg_points) // 2000)
            sampled = leg_points[::step]
            if sampled[-1] != leg_points[-1]:
                sampled.append(leg_points[-1])
            conn.executemany(
                "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
                [(trip_id, i, p[0], p[1], p[2]) for i, p in enumerate(sampled)],
            )
            conn.executemany(f"UPDATE vehicle_track SET trip_id = {int(trip_id)} WHERE id = ?", ids)
            estimate_start(conn, vehicle_id, trip_id)
            _estimate_following(conn, vehicle_id, rows_of[-1][1])
            where = (str(conn.execute("PRAGMA database_list").fetchone()[2]), vehicle_id)
            if quiet and not parked and ends_the_run:
                _SILENT[where] = trip_id
            else:
                _SILENT.pop(where, None)
            made += 1
    attach_summaries(conn, vehicle_id, now)
    if made:
        from . import places

        places.kick()  # place names instead of coordinates, when the map info is on
        from . import notify

        notify.trip_ended()  # "trip finished" goes out now, not at the next 6-hourly check
    return made


def trip_points(conn: sqlite3.Connection, trip_id: int) -> list[dict]:
    return routes.points(conn, trip_id)


def end_day(day: str | None, start: str | None, end: str | None, end_date: str | None = None) -> str | None:
    """The day a trip ended: its own ``end_date``, else the day it started - or the next one when the end time is before the start time."""
    if end_date or not day:
        return end_date or day
    if start and end and end < start:
        try:
            return (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        except ValueError:
            return day
    return day


def days_over(day: str | None, start: str | None, end: str | None, end_date: str | None = None) -> int:
    """How many days after its start a trip ended (0: the same day)."""
    last = end_day(day, start, end, end_date)
    try:
        return (date.fromisoformat(last) - date.fromisoformat(day)).days
    except (TypeError, ValueError):
        return 0


# the day a trip ENDED, the day of its end reading: its end day, else the day of the start - or the next one for a trip over midnight
TRIP_END_DAY = "COALESCE(end_date, CASE WHEN end_time < start_time AND end_time != '' THEN date(date, '+1 day') ELSE date END)"
DRIVE_MAX_MIN = 24 * 60  # a trip that spans more than a day holds pauses: its time is no driving time and gives no average speed


def minutes_between(start: str | None, end: str | None, day: str | None = None, end_date: str | None = None) -> int | None:
    """The minutes of a trip from its start and end time (``HH:MM``, local); an end before the start is on the next day - or on ``end_date``, when the trip has
    one of its own. None when a time is unknown."""
    try:
        a, b = (int(t.split(":")[0]) * 60 + int(t.split(":")[1]) for t in (start, end))
    except (AttributeError, IndexError, ValueError):
        return None
    if day and end_date:
        return max(0, days_over(day, start, end, end_date) * 24 * 60 + b - a)
    return (b - a) % (24 * 60)


def trip_distance(row: sqlite3.Row) -> float | None:
    if row["distance_km"] is not None:
        return float(row["distance_km"])
    if row["start_km"] is not None and row["end_km"] is not None:
        return float(row["end_km"] - row["start_km"])
    return None


def parse_range(start: str | None, end: str | None) -> tuple[str, str]:
    """Defaults to the current year; swaps reversed bounds."""
    year = date.today().year
    try:
        s = date.fromisoformat(start).isoformat() if start else f"{year}-01-01"
        e = date.fromisoformat(end).isoformat() if end else f"{year}-12-31"
    except ValueError:
        s, e = f"{year}-01-01", f"{year}-12-31"
    return (s, e) if s <= e else (e, s)


def trips_in_range(conn: sqlite3.Connection, vehicle_id: int, start: str, end: str) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM trips WHERE vehicle_id = ? AND date BETWEEN ? AND ? ORDER BY date ASC, COALESCE(start_time, ''), id",
        (vehicle_id, start, end),
    ).fetchall()


def per_category(rows: list[sqlite3.Row]) -> dict[str, float]:
    """Distance per category; one name whatever its case (as the analysis counts it)."""
    result: dict[str, float] = {}
    spelled: dict[str, str] = {}
    for row in rows:
        d = trip_distance(row)
        if d:
            name = spelled.setdefault(str(row["category"]).casefold(), row["category"])
            result[name] = result.get(name, 0.0) + d
    return result


def totals(rows: list[sqlite3.Row]) -> dict[str, float]:
    result = per_category(rows)
    return {**result, "total": sum(result.values())}


def _shown(labels: dict[str, str], conv, unit: str) -> dict[str, str]:
    """The labels of the three distance columns with the unit when it is not km (miles in the export of a server that shows miles)."""
    if unit == "km":
        return labels
    return {**labels, **{k: f"{labels[k]} ({unit})" for k in ("start_km", "end_km", "distance")}}


def _conv(conv, value):
    return value if conv is None or value is None else conv(value)


def _end_day_shown(row: dict) -> str:
    """The day a trip ends, where it is not the day it starts (else empty)."""
    over = days_over(row["date"], row.get("start_time"), row.get("end_time"), row.get("end_date"))
    return end_day(row["date"], row.get("start_time"), row.get("end_time"), row.get("end_date")) if over else ""


def _driver_of(row) -> str:
    """The driver of a row of an export ("" for none, also for a row that knows of no drivers)."""
    return dict(row).get("driver") or ""


def csv_bytes(rows: list[sqlite3.Row], labels: dict[str, str], conv=None, unit: str = "km") -> bytes:
    """``conv``: km -> the unit the server shows (``units.Units.d``), ``unit`` its name; without them the export is in km, the way it always was."""
    labels = _shown(labels, conv, unit)
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    drivers = any(_driver_of(r) for r in rows)  # (the column is there once a drive of the file has a driver)
    writer.writerow(
        [labels[k] for k in ("date", "start", "end", "from", "to", "start_km", "end_km", "distance", "category", "purpose")]
        + [labels.get("end_date", "End date")]  # (new columns stand last: who reads by position finds the others where they were)
        + ([labels.get("driver", "Driver")] if drivers else [])
    )
    for r in rows:
        d = _conv(conv, trip_distance(r))
        writer.writerow(
            [
                r["date"],
                r["start_time"] or "",
                r["end_time"] or "",
                csvtext.safe(
                    r["start_place"]
                ),  # (the places and the purpose may come from a file of another app or a plugin: never a formula)
                csvtext.safe(r["end_place"]),
                round(_conv(conv, r["start_km"]), 1)
                if r["start_km"] is not None and conv
                else (r["start_km"] if r["start_km"] is not None else ""),
                round(_conv(conv, r["end_km"]), 1)
                if r["end_km"] is not None and conv
                else (r["end_km"] if r["end_km"] is not None else ""),
                f"{d:.1f}".replace(".", ",") if d is not None else "",
                csvtext.safe(labels.get("cat." + r["category"], r["category"])),
                csvtext.safe(r["purpose"]),
                _end_day_shown(dict(r)),
                *([csvtext.safe(_driver_of(r))] if drivers else []),
            ]
        )
    return b"\xef\xbb\xbf" + out.getvalue().encode("utf-8")  # BOM so Excel detects UTF-8


_FONT_CANDIDATES = (
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def pdf_bytes(
    vehicle: sqlite3.Row, rows: list[sqlite3.Row], start: str, end: str, labels: dict[str, str], conv=None, unit: str = "km"
) -> bytes:
    from fpdf import FPDF

    labels = _shown(labels, conv, unit)

    pdf = FPDF(orientation="L", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    regular = next((p for p in _FONT_CANDIDATES if Path(p).exists()), None)
    if regular:
        pdf.add_font("body", "", regular)
        family = "body"

        def clean(text: str) -> str:
            return text
    else:
        family = "Helvetica"

        def clean(text: str) -> str:  # core fonts are latin-1 only
            return text.encode("latin-1", "replace").decode("latin-1")

    pdf.set_font(family, size=14)
    plate = f" ({vehicle['plate']})" if vehicle["plate"] else ""
    pdf.cell(0, 8, clean(f"{labels['title']} – {vehicle['name']}{plate}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(family, size=9)
    pdf.cell(0, 5, clean(f"{labels['period']}: {start} – {end}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    columns = [
        ("date", 22), ("start", 14), ("end", 17), ("from", 52), ("to", 52),
        ("start_km", 20), ("end_km", 20), ("distance", 18), ("category", 24), ("purpose", 38),
    ]  # fmt: skip
    drivers = any(_driver_of(r) for r in rows)
    if drivers:  # (its room comes from the two places and the purpose, the sheet stays as wide)
        columns = [(key, width - {"from": 9, "to": 9, "purpose": 8}.get(key, 0)) for key, width in columns] + [("driver", 26)]
    # a category of a person may be long: its column takes up to 24 more from the two places, so that names that begin alike can be told apart
    longest = max((len(labels.get("cat." + r["category"], r["category"])) for r in rows), default=0)
    extra = min(24, max(0, math.ceil(longest * 1.8) - 24))
    columns = [(key, width + {"category": extra, "from": -extra / 2, "to": -extra / 2}.get(key, 0)) for key, width in columns]
    pdf.set_font(family, size=8)
    pdf.set_fill_color(230, 230, 230)
    for key, width in columns:
        pdf.cell(width, 6, clean(labels[key]), border=1, fill=True)
    pdf.ln()
    for r in rows:
        d = _conv(conv, trip_distance(r))
        cells = [
            r["date"], r["start_time"] or "",
            (r["end_time"] or "") + (f" +{over}" if (over := days_over(r["date"], r["start_time"], r["end_time"], r["end_date"])) else ""),
            r["start_place"] or "", r["end_place"] or "",
            "" if r["start_km"] is None else str(round(_conv(conv, r["start_km"]), 1) if conv else r["start_km"]),
            "" if r["end_km"] is None else str(round(_conv(conv, r["end_km"]), 1) if conv else r["end_km"]),
            "" if d is None else f"{d:.1f}", labels.get("cat." + r["category"], r["category"]), r["purpose"] or "",
            *([_driver_of(r)] if drivers else []),
        ]  # fmt: skip
        for (_, width), text in zip(columns, cells, strict=True):
            limit = max(4, int(width / 1.8))
            pdf.cell(width, 5.5, clean(text if len(text) <= limit else text[: limit - 1] + "…"), border=1)
        pdf.ln()
    pdf.ln(3)
    sums = per_category(rows)  # (not totals(): a category of a person may be called "total")
    pdf.set_font(family, size=9)
    parts = [f"{labels.get('cat.' + k, k)}: {_conv(conv, v):.1f} {unit}" for k, v in sums.items()]
    total = _conv(conv, sum(sums.values()))
    pdf.multi_cell(0, 5, clean(f"{labels['total']}: {total:.1f} {unit}   ({', '.join(parts)})"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def gpx_bytes(trip: sqlite3.Row, points: list[sqlite3.Row]) -> bytes:
    from xml.sax.saxutils import escape

    name = escape(f"{trip['date']} {trip['start_place'] or ''} → {trip['end_place'] or ''}".strip())
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx version="1.1" creator="Car Assistant" xmlns="http://www.topografix.com/GPX/1/1">',
        f"<trk><name>{name}</name><trkseg>",
    ]
    for p in points:
        t = f"<time>{escape(p['ts'])}</time>" if p["ts"] else ""
        lines.append(f'<trkpt lat="{p["lat"]:.6f}" lon="{p["lon"]:.6f}">{t}</trkpt>')
    lines.append("</trkseg></trk></gpx>")
    return "\n".join(lines).encode("utf-8")


HARD_BRAKE_MS2 = 3.0  # a deceleration from here on counts as a hard braking
IDLE_KMH = 3.0


def stats(points: list[sqlite3.Row]) -> dict:
    """What a recorded drive tells (needs the time stamps for the speeds): duration, average / top speed, the driving style
    (strongest acceleration and braking in m/s², hard brakings, average speed while moving, standing share) and the points with their speed."""
    pts: list[tuple[float, float, datetime | None]] = []
    for p in points:
        pts.append((p["lat"], p["lon"], _parse_ts(p["ts"]) if "ts" in p.keys() else None))  # noqa: SIM118 (a Row)
    out_points: list[list[float]] = []
    top = km = 0.0
    speeds: list[tuple[float, float]] = []  # (km/h, seconds of the leg)
    acc = dec = 0.0
    hard = 0
    prev_speed: float | None = None
    shown = 0.0  # the last speed that can be true: a jumped leg is drawn with it
    jumped = trackjumps.jumps(pts)
    for i, (lat, lon, when) in enumerate(pts):
        speed = 0.0
        if i:
            plat, plon, pwhen = pts[i - 1]
            leg = haversine_km(plat, plon, lat, lon)
            km += leg
            if i in jumped:  # no speed the car can have had: it counts for nothing, and nothing is compared across it
                speed, prev_speed = shown, None
            elif when and pwhen and when > pwhen:
                dt = (when - pwhen).total_seconds()
                speed = leg / dt * 3600
                if speed >= trackjumps.MAX_MS * 3.6:  # (a time cut to the second: no car was this fast)
                    speed, prev_speed = shown, None
                else:
                    shown = speed
                    top = max(top, speed)
                    speeds.append((speed, dt))
                    if prev_speed is not None:
                        a = (speed - prev_speed) / 3.6 / dt  # m/s²
                        acc, dec = max(acc, a), min(dec, a)
                        hard += 1 if a <= -HARD_BRAKE_MS2 else 0
                    prev_speed = speed
        out_points.append([round(lat, 6), round(lon, 6), round(speed, 1)])
    first, last = (pts[0][2], pts[-1][2]) if pts else (None, None)
    duration = (last - first).total_seconds() / 60 if first and last and last > first else None
    moving = [(v, dt) for v, dt in speeds if v >= IDLE_KMH]
    total_s = sum(dt for _, dt in speeds)
    moving_s = sum(dt for _, dt in moving)
    return {
        "points": out_points,
        "km": round(km, 2),
        "minutes": round(duration, 1) if duration else None,
        "avg_kmh": round(km / (duration / 60), 1) if duration else None,
        "max_kmh": round(top, 1) if top else None,
        "moving_kmh": round(sum(v * dt for v, dt in moving) / moving_s, 1) if moving_s else None,
        "idle_pct": round((1 - moving_s / total_s) * 100) if total_s else None,
        "moving_min": round(moving_s / 60) if moving_s else None,
        "acc": round(acc, 1) if speeds else None,
        "dec": round(dec, 1) if speeds else None,
        "hard_brakes": hard if speeds else None,
        "n": len(pts),
        "start": first.astimezone().strftime("%H:%M") if first else None,
        "end": last.astimezone().strftime("%H:%M") if last else None,
    }


SUMMARY_MATCH = timedelta(minutes=20)  # an on-board trip belongs to the trip that ended this close to it
SUMMARY_KEEP = timedelta(days=3)  # one that finds no trip in this time is dropped
# A track and a trip computer never measure the same distance. The track is straight lines between the positions, so it is mostly the
# SHORTER one (sparse positions, a late first fix): the car may say far more than the track, not far less.
SUMMARY_SLACK_KM = 2.0
SUMMARY_SHORT = 0.5  # the car may name this share of the track on top (plus the km above)
SUMMARY_LONG = 0.25  # the track may be longer than the car's figure by this share of it (or the km above)


def summary_fits(summary_km: float | None, trip_km: float | None) -> bool:
    """Whether the length the car names can be this trip's. Nothing to compare (either one unknown, or 0 as some cars say for that) counts
    as fitting: a missing value never keeps the others off the trip."""
    if not summary_km or not trip_km:
        return True
    return summary_km - trip_km <= SUMMARY_SLACK_KM + SUMMARY_SHORT * trip_km and trip_km - summary_km <= max(
        SUMMARY_SLACK_KM, SUMMARY_LONG * summary_km
    )


def computer_fits(avg_kmh: float | None, minutes: float | None, trip_km: float | None) -> bool:
    """Whether the trip computer's values can be this trip's: its own speed times its own duration is the length it drove. Without both
    there is nothing to compare, and the values count."""
    return not (avg_kmh and minutes) or summary_fits(avg_kmh * minutes / 60, trip_km)


SUMMARY_FIELDS = ("consumption_l100", "consumption_kwh100", "avg_kmh", "bc_minutes")  # the trip's columns
SUMMARY_NAMES = ("consumption", "consumption_kwh", "avg_kmh", "minutes")  # the same in trip_summaries


def _driving_after(conn: sqlite3.Connection, vehicle_id: int, end: datetime, when: datetime) -> bool:
    """Whether another drive is under way between a trip's end and the moment of a summary: positions that are no trip yet and have moved
    on. The summary is that drive's, which becomes a trip a little later."""
    rows = conn.execute(
        "SELECT lat, lon, ts FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL ORDER BY ts DESC LIMIT 500", (vehicle_id,)
    ).fetchall()
    low, high = end + timedelta(minutes=1), when + SUMMARY_MATCH
    open_points = []
    for r in reversed(rows):
        try:
            if low < datetime.fromisoformat(r["ts"]).astimezone() <= high:
                open_points.append((r["lat"], r["lon"], r["ts"]))
        except ValueError:
            continue
    return len(open_points) > 1 and track_distance_km(open_points) >= 0.3


def attach_summaries(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> int:
    """Give the values of the car's own trip computer (consumption, average speed, duration; sent with ``trip_summary``) to the trip that
    ended at that time and whose length fits (``summary_fits``). Safe to call as often as you like; returns how many were attached."""
    now = now or datetime.now(UTC)
    waiting = conn.execute("SELECT * FROM trip_summaries WHERE vehicle_id = ? ORDER BY ts", (vehicle_id,)).fetchall()
    if not waiting:
        return 0
    candidates, filled = [], {}
    suggested = set()  # trips with a suggested start: the car's own duration makes it more exact
    for r in conn.execute(
        "SELECT id, date, start_time, end_time, end_date, distance_km, start_km, end_km, consumption_l100, consumption_kwh100, avg_kmh, bc_minutes, start_est "
        "FROM trips WHERE vehicle_id = ? AND end_time IS NOT NULL ORDER BY date DESC, start_time DESC, id DESC LIMIT 200",
        (vehicle_id,),
    ):
        try:
            last = end_day(
                r["date"], r["start_time"], r["end_time"], r["end_date"]
            )  # (the date is that of the start: a drive over midnight ends later)
            end = datetime.fromisoformat(f"{last}T{r['end_time']}")
            candidates.append((r["id"], end.astimezone(), trip_distance(r)))
        except ValueError:
            continue
        if r["start_est"]:
            suggested.add(r["id"])
        values = (r["consumption_l100"], r["consumption_kwh100"], r["avg_kmh"], r["bc_minutes"])
        filled[r["id"]] = {column for column, value in zip(SUMMARY_FIELDS, values, strict=True) if value is not None}
    done = 0
    for item in waiting:
        when = datetime.fromisoformat(item["ts"]).astimezone()
        # only the trip nearest in time counts: when its length is wrong, the values wait and never move on to another drive
        best = min(((abs(end - when), tid, km, end) for tid, end, km in candidates), key=lambda c: c[:2], default=None)
        brings = {column for column, name in zip(SUMMARY_FIELDS, SUMMARY_NAMES, strict=True) if item[name] is not None}
        if (
            best
            and best[0] <= SUMMARY_MATCH
            and summary_fits(item["distance_km"], best[2])
            and not brings & filled[best[1]]
            and not _driving_after(conn, vehicle_id, best[3], when)
        ):
            conn.execute(
                "UPDATE trips SET consumption_l100 = COALESCE(?, consumption_l100), consumption_kwh100 = COALESCE(?, consumption_kwh100), "
                "avg_kmh = COALESCE(?, avg_kmh), bc_minutes = COALESCE(?, bc_minutes) WHERE id = ?",
                (item["consumption"], item["consumption_kwh"], item["avg_kmh"], item["minutes"], best[1]),
            )
            filled[best[1]] |= brings
            conn.execute("DELETE FROM trip_summaries WHERE id = ?", (item["id"],))
            done += 1
            if best[1] in suggested and item["minutes"] is not None:
                estimate_start(conn, vehicle_id, best[1])
        elif now - when > SUMMARY_KEEP:
            conn.execute("DELETE FROM trip_summaries WHERE id = ?", (item["id"],))
    return done
