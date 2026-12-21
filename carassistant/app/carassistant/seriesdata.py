"""Values over time for the big chart (page kind ``chart``, docs/integrations.md): a plugin sends samples ``{"series", "t", "v", "drive"}`` through
``POST /api/v1/vehicles/{id}/series``; the app keeps them per car and draws them (zoom, pan, cross-hair, jump to a drive). ``t`` is Unix seconds."""

import math
import re
import sqlite3
import sys
import time

SERIES = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
MAX_SAMPLES_PER_CALL = 5000
KEEP_PER_SERIES = 50000
MAX_SERIES = 60
POINTS = 1500  # what one view sends to the browser at most


class SeriesError(ValueError):
    pass


def ingest(conn: sqlite3.Connection, vehicle_id: int, body) -> int:
    """Store the samples of one call; returns how many were taken. A bad sample is skipped; a bad body is refused."""
    samples = body.get("samples") if isinstance(body, dict) else None
    if not isinstance(samples, list):
        raise SeriesError("samples must be a list of {series, t, v, drive}")
    now = time.time()
    rows: list[tuple] = []
    for s in samples[:MAX_SAMPLES_PER_CALL]:
        if not isinstance(s, dict) or not isinstance(s.get("series"), str) or not SERIES.match(s["series"]):
            continue
        t, v, drive = s.get("t"), s.get("v"), s.get("drive", 0)
        if isinstance(t, bool) or not isinstance(t, int | float) or not 1_000_000_000 <= t <= now + 86400:
            continue
        if isinstance(v, bool) or not isinstance(v, int | float) or not abs(v) <= sys.float_info.max:  # (NaN, or too big for a float)
            continue
        if isinstance(drive, bool) or not isinstance(drive, int) or not 0 <= drive <= 2_000_000_000:
            continue
        rows.append((vehicle_id, s["series"], int(t), float(v), drive))
    known = {r[0] for r in conn.execute("SELECT DISTINCT series FROM series_samples WHERE vehicle_id = ?", (vehicle_id,))}
    allowed = set(known)
    for name in sorted({r[1] for r in rows} - known):  # a new series only while there is room
        if len(allowed) < MAX_SERIES:
            allowed.add(name)
    rows = [r for r in rows if r[1] in allowed]
    conn.executemany("INSERT OR REPLACE INTO series_samples(vehicle_id, series, t, v, drive) VALUES(?,?,?,?,?)", rows)
    for name in {r[1] for r in rows}:
        conn.execute(
            "DELETE FROM series_samples WHERE vehicle_id = ? AND series = ? AND t < "
            "COALESCE((SELECT t FROM series_samples WHERE vehicle_id = ? AND series = ? ORDER BY t DESC LIMIT 1 OFFSET ?), 0)",
            (vehicle_id, name, vehicle_id, name, KEEP_PER_SERIES),
        )
    return len(rows)


def drives(conn: sqlite3.Connection, vehicle_id: int, series: str, points: int = POINTS) -> list[dict]:
    """The samples of one series grouped by drive (the order of time), thinned to about ``points`` in all: ``[{"drive", "points": [[t, v], ...]}]``."""
    rows = conn.execute(
        "SELECT t, v, drive FROM series_samples WHERE vehicle_id = ? AND series = ? ORDER BY t", (vehicle_id, series)
    ).fetchall()
    step = max(1, math.ceil(len(rows) / points))
    out: list[dict] = []
    for i, r in enumerate(rows):
        if i % step and i != len(rows) - 1:
            continue
        if not out or out[-1]["drive"] != r["drive"]:
            out.append({"drive": r["drive"], "points": []})
        out[-1]["points"].append([r["t"], round(r["v"], 4)])
    return out


def names(conn: sqlite3.Connection, vehicle_id: int) -> list[str]:
    return [r[0] for r in conn.execute("SELECT DISTINCT series FROM series_samples WHERE vehicle_id = ? ORDER BY series", (vehicle_id,))]
