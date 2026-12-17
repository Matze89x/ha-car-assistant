"""How much data goes in and out for a car (the Data traffic tab of the plugins), split by channel and put in relation to the kilometres driven.

Channels: ``api`` - the Plugin API (what the plugins of the car send to this app, and the answers); ``connector`` - what this app fetches for the car from a service on the
internet (a connector). ``in`` is always what this app RECEIVED, ``out`` what it SENT. Counted are headers and bodies as they are on the line (a gzip body counts packed),
without the encryption of https (a few percent more). Not counted (yet): what the car loads from the internet itself (radio, weather, news) - it does not pass this app -,
the entities read from Home Assistant, map tiles, fuel prices and the other helpers of the app that are not tied to one car.

The numbers are kept in memory and written every minute, so a restart loses at most a minute. Per 100 km: the data of the period divided by the kilometres of the trips of
the same period (the car also talks while it stands)."""

import contextvars
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

KEEP_DAYS = 400
FLUSH_S = 60
CHANNELS = ("api", "connector")  # in the order of the page (and the series of the chart)
_lock = threading.Lock()
_pending: dict[tuple[int, str, str], list[int]] = {}
_pending_routes: dict[tuple[int, str, str, str], list[int]] = {}  # (car, day, route, channel) -> [in, out, calls]
ROUTE_MAX = 90  # a route is the TEMPLATE of the address (``POST /vehicles/{vehicle_id}/data``), never a real id: cut here for safety
TOP_ROUTES = 8
_last_flush = time.monotonic()
_car: contextvars.ContextVar[int | None] = contextvars.ContextVar("traffic_car", default=None)


@contextmanager
def counting(vehicle_id: int) -> Iterator[None]:
    """``with traffic.counting(car):`` - what ``note`` is told inside belongs to this car (a connector run)."""
    token = _car.set(vehicle_id)
    try:
        yield
    finally:
        _car.reset(token)


def note(channel: str, bytes_in: int, bytes_out: int) -> None:
    """A request of the app to the outside, inside ``counting``: the answer that came in, the request that went out. Never raises."""
    car = _car.get()
    if car is not None:
        record(car, bytes_in, bytes_out, channel)


def route_name(method: str, template: str | None) -> str:
    """``POST /vehicles/{vehicle_id}/data``: the matched route template of a Plugin API call (without ``/api/v1``); a call no route matched is ``(other)``."""
    if not template or not template.startswith("/api/v1"):
        return "(other)"
    return f"{method.upper()} {template[len('/api/v1') :] or '/'}"[:ROUTE_MAX]


def record(
    vehicle_id: int, bytes_in: int, bytes_out: int, channel: str = "api", now: datetime | None = None, route: str | None = None
) -> bool:
    """Count one call (``route``: see ``route_name``; counted per route as well). ``True`` when it is time to write the numbers down (``flush``)."""
    day = (now or datetime.now(UTC)).strftime("%Y-%m-%d")
    channel = channel if channel in CHANNELS else "api"
    b_in, b_out = max(0, int(bytes_in)), max(0, int(bytes_out))
    with _lock:
        for table, key in (
            (_pending, (vehicle_id, day, channel)),
            (_pending_routes, (vehicle_id, day, route[:ROUTE_MAX], channel) if route else None),
        ):
            if key is None:
                continue
            row = table.setdefault(key, [0, 0, 0])
            row[0] += b_in
            row[1] += b_out
            row[2] += 1
        return time.monotonic() - _last_flush >= FLUSH_S


def flush(conn, now: datetime | None = None) -> None:
    """Write what was counted since the last time (and drop the days older than ``KEEP_DAYS``)."""
    global _last_flush
    with _lock:
        rows = list(_pending.items())
        route_rows = list(_pending_routes.items())
        _pending.clear()
        _pending_routes.clear()
        _last_flush = time.monotonic()
    for (vid, day, channel), (b_in, b_out, calls) in rows:
        if conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (vid,)).fetchone() is None:
            continue
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(vehicle_id, day, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
            (vid, day, channel, b_in, b_out, calls),
        )
    known: dict[int, bool] = {}
    for (vid, day, route, channel), (b_in, b_out, calls) in route_rows:
        if vid not in known:
            known[vid] = conn.execute("SELECT 1 FROM vehicles WHERE id = ?", (vid,)).fetchone() is not None
        if known[vid]:
            conn.execute(
                "INSERT INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(vehicle_id, day, route, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
                (vid, day, route, channel, b_in, b_out, calls),
            )
    if rows or route_rows:
        cut = ((now or datetime.now(UTC)) - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        conn.execute("DELETE FROM api_traffic WHERE day < ?", (cut,))
        conn.execute("DELETE FROM api_traffic_route WHERE day < ?", (cut,))


def _span(conn, vehicle_id: int, first: str) -> dict:
    """One period: the kilometres of its trips, the sum over all channels and the numbers of each channel (``per100`` in bytes per 100 km driven; ``None`` without a drive)."""
    km = conn.execute(
        "SELECT COALESCE(SUM(distance_km), 0) AS k FROM trips WHERE vehicle_id = ? AND date >= ?", (vehicle_id, first)
    ).fetchone()["k"]

    def numbers(b_in: int, b_out: int, calls: int) -> dict:
        total = b_in + b_out
        return {"in": b_in, "out": b_out, "total": total, "calls": calls, "per100": (total / km * 100) if km >= 1 else None}

    got = {
        r["channel"]: numbers(r["i"], r["o"], r["n"])
        for r in conn.execute(
            "SELECT channel, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM api_traffic WHERE vehicle_id = ? AND day >= ? GROUP BY channel",
            (vehicle_id, first),
        )
    }
    every = {c: got.get(c) or numbers(0, 0, 0) for c in CHANNELS}
    whole = numbers(sum(v["in"] for v in every.values()), sum(v["out"] for v in every.values()), sum(v["calls"] for v in every.values()))
    return {**whole, "km": km, "channels": every}


def routes(conn, vehicle_id: int, first: str, km: float, limit: int = TOP_ROUTES) -> dict:
    """The calls that cost the most since ``first``: ``top`` = the biggest ``limit`` routes (bytes in + out, calls, per 100 km, share in percent of ``total``) and ``total`` = all routes together."""
    got = conn.execute(
        "SELECT route, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM api_traffic_route WHERE vehicle_id = ? AND day >= ? AND channel = 'api' "
        "GROUP BY route ORDER BY SUM(bytes_in) + SUM(bytes_out) DESC, route LIMIT ?",
        (vehicle_id, first, limit),
    ).fetchall()
    every = conn.execute(
        "SELECT COALESCE(SUM(bytes_in), 0) AS i, COALESCE(SUM(bytes_out), 0) AS o, COALESCE(SUM(calls), 0) AS n FROM api_traffic_route WHERE vehicle_id = ? AND day >= ? AND channel = 'api'",
        (vehicle_id, first),
    ).fetchone()
    whole = every["i"] + every["o"]

    def numbers(b_in: int, b_out: int, calls: int) -> dict:
        total = b_in + b_out
        return {
            "in": b_in,
            "out": b_out,
            "total": total,
            "calls": calls,
            "per100": (total / km * 100) if km >= 1 else None,
            "share": round(total / whole * 100) if whole else 0,
        }

    return {
        "top": [{"route": r["route"], **numbers(r["i"], r["o"], r["n"])} for r in got],
        "total": numbers(every["i"], every["o"], every["n"]),
    }


def view(conn, vehicle_id: int, now: datetime | None = None, days: int = 14) -> dict:
    """What the tab shows: ``today`` / ``week`` / ``month`` (see ``_span``) and ``days``: the last ``days`` days, oldest first, as ``(day, {channel: bytes})``."""
    flush(conn, now)
    now = now or datetime.now(UTC)

    def day(n: int) -> str:
        return (now - timedelta(days=n)).strftime("%Y-%m-%d")

    per_day: dict[str, dict[str, int]] = {}
    for r in conn.execute(
        "SELECT day, channel, bytes_in + bytes_out AS b FROM api_traffic WHERE vehicle_id = ? AND day >= ?", (vehicle_id, day(days - 1))
    ):
        per_day.setdefault(r["day"], {})[r["channel"]] = r["b"]
    month = _span(conn, vehicle_id, day(29))
    month_km = month["km"]
    return {
        "today": _span(conn, vehicle_id, day(0)),
        "week": _span(conn, vehicle_id, day(6)),
        "month": month,
        "routes": routes(conn, vehicle_id, day(29), month_km),
        "days": [(day(n), {c: per_day.get(day(n), {}).get(c, 0) for c in CHANNELS}) for n in range(days - 1, -1, -1)],
    }


def size_parts(nbytes: float) -> tuple[float, str]:
    """``(3.4, "MB")`` - a number and the unit that reads well (B, KB, MB, GB; base 1024). The page writes the number in the language of the person."""
    value = float(nbytes)
    for unit in ("B", "KB", "MB"):
        if value < 1024:
            return value, unit
        value /= 1024
    return value, "GB"


CHANNEL_WORDS = {"api": "tr.ch_api", "connector": "tr.ch_connector"}  # (the name of each channel on the page)


def present(model: dict, fnum, t=None) -> dict:
    """The model of ``view`` in words for the page: sizes as text (``fnum`` writes the number in the language of the person) and the chart of the last days (one series per channel)."""
    from . import charts

    def text(nbytes: float) -> str:
        value, unit = size_parts(nbytes)
        return f"{fnum(value, 0 if unit in ('B', 'KB') else 1)} {unit}"

    def words(s: dict) -> dict:
        return {
            "total": text(s["total"]),
            "in": text(s["in"]),
            "out": text(s["out"]),
            "calls": s["calls"],
            "per100": text(s["per100"]) if s["per100"] is not None else "",
        }

    out: dict = {"channels": [(c, t(CHANNEL_WORDS[c]) if t else c) for c in CHANNELS]}
    for key in ("today", "week", "month"):
        s = model[key]
        out[key] = {**words(s), "km": fnum(s["km"], 0), "has_km": s["km"] >= 1, "by": {c: words(v) for c, v in s["channels"].items()}}
    out["routes"] = {
        "top": [{"name": _route_label(r["route"]), **words(r), "share": r["share"]} for r in model["routes"]["top"]],
        "total": words(model["routes"]["total"]),
    }
    peak = max((sum(v.values()) for _d, v in model["days"]), default=0)
    divisor, unit = (1048576.0, "MB") if peak >= 1048576 else (1024.0, "KB")
    out["chart"] = charts.bars_svg(
        [(d[5:], [v[c] / divisor for c in CHANNELS]) for d, v in model["days"]], unit=f" {unit}", names=list(CHANNELS)
    )
    out["any"] = any(model[k]["calls"] for k in ("today", "week", "month"))
    return out


def _route_label(route: str) -> str:
    """``POST /vehicles/{vehicle_id}/data`` -> ``POST /data`` (the car is the one of the page)."""
    return route.replace("/vehicles/{vehicle_id}", "", 1) or route
