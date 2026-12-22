"""Where a drive went. While a drive is fresh every point is a row (``trip_points``); a few days later the whole route is ONE packed record (``trip_packed``),
about a tenth of the room. Every reader asks here, for it both forms are the same. Code that CHANGES a route turns it back into rows first (``unpack``).

A route is only packed when unpacking gives back exactly the same: the same numbers, the same time texts, the same order. Otherwise its rows stay."""

from __future__ import annotations

import json
import logging
import sqlite3
import struct
import threading
import zlib
from datetime import UTC, date, datetime, timedelta

from . import db

log = logging.getLogger(__name__)

FORMAT = 1
KEEP_ROWS_DAYS = 2  # a younger drive keeps its rows: late positions may still be put in front of it
SCALE = 10_000_000  # positions as whole numbers of a ten-millionth degree (about a centimetre) - only when that IS the stored number
_MASK = 0xFFFF_FFFF_FFFF_FFFF
_unpackable: set[int] = set()  # (drives whose rows cannot be packed exactly: not tried again in this process)
Point = tuple[float, float, str | None]


def _deltas(numbers: list[int]) -> list[int]:
    return [n - p for n, p in zip(numbers, [0, *numbers[:-1]], strict=False)]


def _sums(deltas: list[int]) -> list[int]:
    total, out = 0, []
    for d in deltas:
        total += d
        out.append(total)
    return out


def _bits(values: list[float]) -> bytes:
    """The numbers exactly, but made easy to compress: each as the step from the one before (of its 64 bits), then all first bytes, all second bytes, ..."""
    bits = struct.unpack(f">{len(values)}Q", struct.pack(f">{len(values)}d", *values))
    steps = struct.pack(f">{len(values)}Q", *((b - a) & _MASK for a, b in zip([0, *bits[:-1]], bits, strict=False)))
    return b"".join(steps[k::8] for k in range(8))


def _unbits(data: bytes, n: int) -> list[float]:
    steps = bytearray(8 * n)
    for k in range(8):
        steps[k::8] = data[k * n : (k + 1) * n]
    total, bits = 0, []
    for step in struct.unpack(f">{n}Q", bytes(steps)):
        total = (total + step) & _MASK
        bits.append(total)
    return list(struct.unpack(f">{n}d", struct.pack(f">{n}Q", *bits)))


def _axis(values: list[float]) -> tuple[list, bytes]:
    """``(what the head says, the bytes behind it)``."""
    whole = [round(v * SCALE) for v in values]
    if all(w / SCALE == v for w, v in zip(whole, values, strict=True)):
        return ["i", _deltas(whole)], b""
    return ["f", len(values)], _bits(values)


def _text(when: datetime, style: str) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ") if style == "z" else when.isoformat()


def _times(stamps: list[str | None]) -> list:
    for style in ("u", "z"):  # the two usual ways a plugin writes a time: kept as seconds
        try:
            whens = [datetime.fromisoformat(s).astimezone(UTC) for s in stamps]
        except (TypeError, ValueError):
            break
        if all(w.microsecond == 0 and _text(w, style) == s for w, s in zip(whens, stamps, strict=True)):
            return [style, _deltas([int(w.timestamp()) for w in whens])]
    return ["s", stamps]


def pack(points: list[Point]) -> bytes:
    lat, lat_bytes = _axis([p[0] for p in points])
    lon, lon_bytes = _axis([p[1] for p in points])
    head = json.dumps([FORMAT, lat, lon, _times([p[2] for p in points])], separators=(",", ":"))  # (no line break inside: they are escaped)
    return zlib.compress(head.encode() + b"\n" + lat_bytes + lon_bytes, 9)


def unpacked(data: bytes) -> list[Point]:
    head, _break, rest = zlib.decompress(data).partition(b"\n")
    form, lat, lon, times = json.loads(head)
    if form != FORMAT:
        raise ValueError(f"a packed route of an unknown form {form}")
    axes = []
    for kind, values in (lat, lon):
        if kind == "f":
            axes.append(_unbits(rest[: 8 * values], values))
            rest = rest[8 * values :]
        else:
            axes.append([w / SCALE for w in _sums(values)])
    style, values = times
    stamps = values if style == "s" else [_text(datetime.fromtimestamp(s, UTC), style) for s in _sums(values)]
    return list(zip(axes[0], axes[1], stamps, strict=True))


# ------------------------------------------------------------------ reading (both forms)


def _many(conn: sqlite3.Connection, trip_ids: list[int]) -> dict[int, list[dict]]:
    """``{trip: [{"trip_id", "seq", "lat", "lon", "ts"}]}`` in their order. ONE statement per 400 drives: rows and record are read at the same moment."""
    out: dict[int, list[dict]] = {}
    for at in range(0, len(trip_ids), 400):
        chunk = trip_ids[at : at + 400]
        marks = ",".join("?" * len(chunk))
        found = conn.execute(
            f"SELECT trip_id, seq, lat, lon, ts, NULL AS data, NULL AS first_seq FROM trip_points WHERE trip_id IN ({marks}) "
            f"UNION ALL SELECT trip_id, -1, NULL, NULL, NULL, data, first_seq FROM trip_packed WHERE trip_id IN ({marks}) ORDER BY 1, 2",
            [*chunk, *chunk],
        )
        for trip_id, seq, lat, lon, ts, data, first in found:
            if data is not None:
                out[trip_id] = [
                    {"trip_id": trip_id, "seq": i, "lat": a, "lon": b, "ts": t} for i, (a, b, t) in enumerate(unpacked(data), first)
                ]
            else:
                out.setdefault(trip_id, []).append({"trip_id": trip_id, "seq": seq, "lat": lat, "lon": lon, "ts": ts})
    return out


def points(conn: sqlite3.Connection, trip_id: int) -> list[dict]:
    return _many(conn, [trip_id]).get(trip_id, [])


def points_many(conn: sqlite3.Connection, trip_ids: list[int]) -> dict[int, list[dict]]:
    return _many(conn, list(trip_ids))


def has_points(conn: sqlite3.Connection, trip_ids: list[int]) -> set[int]:
    marks = ",".join("?" * len(trip_ids))
    found = conn.execute(
        f"SELECT trip_id FROM trip_points WHERE trip_id IN ({marks}) UNION SELECT trip_id FROM trip_packed WHERE trip_id IN ({marks})",
        [*trip_ids, *trip_ids],
    )
    return {r[0] for r in found}


def ends(conn: sqlite3.Connection, trip_ids: list[int]) -> dict[int, tuple[dict, dict]]:
    """``{trip: (first point, last point)}`` - without reading every point of a drive that is still rows."""
    out: dict[int, tuple[dict, dict]] = {}
    for at in range(0, len(trip_ids), 400):
        chunk = trip_ids[at : at + 400]
        marks = ",".join("?" * len(chunk))
        found = conn.execute(
            "SELECT p.trip_id, p.seq, p.lat, p.lon, NULL AS data FROM (SELECT trip_id, MIN(seq) AS a, MAX(seq) AS b FROM trip_points "
            f"WHERE trip_id IN ({marks}) GROUP BY trip_id) m JOIN trip_points p ON p.trip_id = m.trip_id AND p.seq IN (m.a, m.b) "
            f"UNION ALL SELECT trip_id, -1, NULL, NULL, data FROM trip_packed WHERE trip_id IN ({marks}) ORDER BY 1, 2",
            [*chunk, *chunk],
        )
        for trip_id, _seq, lat, lon, data in found:
            if data is not None:
                got = unpacked(data)
                out[trip_id] = ({"lat": got[0][0], "lon": got[0][1]}, {"lat": got[-1][0], "lon": got[-1][1]})
            else:
                one = {"lat": lat, "lon": lon}
                out[trip_id] = (out[trip_id][0] if trip_id in out else one, one)
    return out


# ------------------------------------------------------------------ changing and packing


def unpack(conn: sqlite3.Connection, trip_id: int) -> None:
    """Back into rows, inside the transaction of the caller: before anything changes the route."""
    row = conn.execute("SELECT data, first_seq FROM trip_packed WHERE trip_id = ?", (trip_id,)).fetchone()
    if row is None:
        return
    got = unpacked(row[0])
    conn.execute("DELETE FROM trip_packed WHERE trip_id = ?", (trip_id,))  # (first: the two forms never stand side by side)
    conn.executemany(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
        [(trip_id, i, lat, lon, ts) for i, (lat, lon, ts) in enumerate(got, row[1])],
    )


def pack_trip(conn: sqlite3.Connection, trip_id: int) -> bool:
    """One drive, in one transaction of its own (``conn`` without an open one). False: nothing to pack, or not exactly - then the rows stay."""
    conn.execute("BEGIN IMMEDIATE")  # (nobody writes between reading the rows and taking them away)
    try:
        rows = conn.execute("SELECT seq, lat, lon, ts FROM trip_points WHERE trip_id = ? ORDER BY seq", (trip_id,)).fetchall()
        points_ = [(r[1], r[2], r[3]) for r in rows]
        if not points_ or conn.execute("SELECT 1 FROM trip_packed WHERE trip_id = ?", (trip_id,)).fetchone():
            conn.execute("ROLLBACK")
            return False
        data = pack(points_)
        first = rows[0][0]
        if [r[0] for r in rows] != list(range(first, first + len(rows))) or unpacked(data) != points_:  # (no gap in the numbers)
            conn.execute("ROLLBACK")
            _unpackable.add(trip_id)
            return False
        conn.execute("INSERT INTO trip_packed(trip_id, n, first_seq, data) VALUES(?,?,?,?)", (trip_id, len(points_), first, data))
        if conn.execute("DELETE FROM trip_points WHERE trip_id = ?", (trip_id,)).rowcount != len(points_):
            raise ValueError("the points changed while they were packed")
        conn.execute("COMMIT")
        return True
    except Exception:
        conn.execute("ROLLBACK")
        _unpackable.add(trip_id)
        log.warning("The route of trip %s was not packed", trip_id, exc_info=True)
        return False


_asked = threading.Event()


def pack_soon() -> None:
    """Old drives arrived in one go (a car was restored): the background worker packs them at its next pass, not at the next hourly round."""
    _asked.set()


def take_asked() -> bool:
    asked = _asked.is_set()
    _asked.clear()
    return asked


def pack_old(limit: int | None = None, today: date | None = None) -> int:
    """Pack the routes of drives older than ``KEEP_ROWS_DAYS`` (at most ``limit``). Returns how many."""
    cutoff = ((today or datetime.now().date()) - timedelta(days=KEEP_ROWS_DAYS)).isoformat()
    conn = db.connect()
    try:
        conn.isolation_level = None  # (the transactions are opened and closed by pack_trip)
        ids = [
            r[0]
            for r in conn.execute(
                "SELECT t.id FROM trips t WHERE t.date < ? AND EXISTS (SELECT 1 FROM trip_points p WHERE p.trip_id = t.id) ORDER BY t.id",
                (cutoff,),
            )
        ]
        done = 0
        for trip_id in ids:
            if limit is not None and done >= limit:
                break
            if trip_id not in _unpackable and pack_trip(conn, trip_id):
                done += 1
        return done
    finally:
        conn.close()
