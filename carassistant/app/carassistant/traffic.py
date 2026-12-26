"""How much data goes in and out for a car (the Data traffic tab of the plugins), split by channel and put in relation to the kilometres driven.

Channels: ``api`` - the Plugin API (what the plugins of the car send to this app, and the answers); ``connector`` - what this app fetches for the car from a service on the
internet (a connector). ``in`` is always what this app RECEIVED, ``out`` what it SENT. Counted are headers and bodies as they are on the line (a gzip body counts packed),
without the encryption of https (a few percent more). Not counted (yet): what the car loads from the internet itself (radio, weather, news) - it does not pass this app -,
the entities read from Home Assistant, map tiles, fuel prices and the other helpers of the app that are not tied to one car.

Since 0.8.14 the numbers are also kept per PLUGIN (``traffic_plugin``), what the app itself carries (pages, static files, plugin services, the rest: ``traffic_server``) and a
bounded REQUEST LOG of the Plugin API and the plugin services (``traffic_log``: route template, method, status, sizes, milliseconds - never a body, a query string, a token or a
position); the window *Data traffic* under About (``traffic_view.py``) shows them all.

The numbers are kept in memory and written every minute, so a restart loses at most a minute. Per 100 km: the data of the period divided by the kilometres of the trips of
the same period (the car also talks while it stands)."""

import contextvars
import logging
import threading
import time
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

log = logging.getLogger(__name__)
KEEP_DAYS = 400
FLUSH_S = 60
CHANNELS = ("api", "connector")  # in the order of the page (and the series of the chart)
SERVER_CHANNELS = ("ui", "static", "service", "other")  # what the app itself carries (traffic_server)
LOG_SETTING = "traffic.log"  # the switch of the request log (a server setting; absent = on)
LOG_KEEP_DAYS = 3
LOG_MAX = 5000
_lock = threading.Lock()
_pending: dict[tuple[int, str, str], list[int]] = {}
_pending_plugin: dict[tuple[int, str, str, str], list[int]] = {}  # (car, day, plugin, channel) -> [in, out, calls]
_pending_server: dict[tuple[str, str], list[int]] = {}  # (day, part) -> [in, out, calls]
_ring: deque = deque(
    maxlen=LOG_MAX
)  # the lines of the request log that wait to be written: (ts, car, plugin, route, method, status, in, out, ms)
_pending_routes: dict[tuple[int, str, str, str], list[int]] = {}  # (car, day, route, channel) -> [in, out, calls]
ROUTE_MAX = 90  # a route is the TEMPLATE of the address (``POST /vehicles/{vehicle_id}/data``), never a real id: cut here for safety
TOP_ROUTES = 8
_last_flush = time.monotonic()
_car: contextvars.ContextVar[int | None] = contextvars.ContextVar("traffic_car", default=None)
_who: contextvars.ContextVar[str] = contextvars.ContextVar("traffic_plugin", default="")


@contextmanager
def counting(vehicle_id: int, addon_id: str = "") -> Iterator[None]:
    """``with traffic.counting(car, plugin):`` - what ``note`` is told inside belongs to this car (and plugin: a connector run)."""
    token, who = _car.set(vehicle_id), _who.set(addon_id or "")
    try:
        yield
    finally:
        _car.reset(token)
        _who.reset(who)


def note(channel: str, bytes_in: int, bytes_out: int) -> None:
    """A request of the app to the outside, inside ``counting``: the answer that came in, the request that went out. Never raises."""
    car = _car.get()
    if car is not None:
        record(car, bytes_in, bytes_out, channel, addon_id=_who.get())


_token_plugin: dict[int, tuple[str, float]] = {}  # token id -> (plugin of the token, valid until): the token itself is never kept
TOKEN_CACHE_S = 300


def plugin_for_token(token_id: int | None) -> str:
    """The plugin (``addon_id`` of its manifest) a Plugin API token belongs to, ``""`` for a token of no plugin. Remembered for five minutes: no query per call."""
    if not token_id:
        return ""
    now = time.monotonic()
    hit = _token_plugin.get(token_id)
    if hit and hit[1] > now:
        return hit[0]
    from . import db

    with db.tx() as conn:
        row = conn.execute("SELECT addon_id FROM vehicle_addons WHERE token_id = ? LIMIT 1", (token_id,)).fetchone()
    who = row["addon_id"] if row else ""
    if len(_token_plugin) > 512:
        _token_plugin.clear()
    _token_plugin[token_id] = (who, now + TOKEN_CACHE_S)
    return who


def log_enabled() -> bool:
    """The request log is on unless the administrator switched it off (``traffic.log`` = ``0``). Cheap: the settings are remembered for a moment (``config``)."""
    from . import config

    return config.stored_setting(LOG_SETTING) != "0"


def _day_of(now: datetime | None) -> str:
    return (now or datetime.now(UTC)).strftime("%Y-%m-%d")


def record_server(part: str, bytes_in: int, bytes_out: int, now: datetime | None = None) -> bool:
    """Count what the app itself carried (``part``: one of ``SERVER_CHANNELS``). ``True`` when it is time to write the numbers down."""
    key = (_day_of(now), part if part in SERVER_CHANNELS else "other")
    with _lock:
        row = _pending_server.setdefault(key, [0, 0, 0])
        row[0] += max(0, int(bytes_in))
        row[1] += max(0, int(bytes_out))
        row[2] += 1
        return time.monotonic() - _last_flush >= FLUSH_S


def log_call(
    vehicle_id: int,
    addon_id: str,
    route: str,
    method: str,
    status: int,
    bytes_in: int,
    bytes_out: int,
    ms: int,
    now: datetime | None = None,
) -> None:
    """One line of the request log (while the switch is on): the route is a TEMPLATE (``route_name``) - nothing of the request itself is kept. Never raises."""
    try:
        if not log_enabled():
            return
        ts = (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%S")
        line = (
            ts,
            int(vehicle_id),
            str(addon_id or "")[:80],
            str(route)[:ROUTE_MAX],
            str(method)[:8],
            int(status),
            int(bytes_in),
            int(bytes_out),
            int(ms),
        )
        with _lock:
            _ring.append(line)
    except Exception:  # (a counter must never break a call)
        log.debug("traffic: log line not kept", exc_info=True)


def route_name(method: str, template: str | None) -> str:
    """``POST /vehicles/{vehicle_id}/data``: the matched route template of a Plugin API call (without ``/api/v1``); a call no route matched is ``(other)``."""
    if not template or not template.startswith("/api/v1"):
        return "(other)"
    return f"{method.upper()} {template[len('/api/v1') :] or '/'}"[:ROUTE_MAX]


def record(
    vehicle_id: int,
    bytes_in: int,
    bytes_out: int,
    channel: str = "api",
    now: datetime | None = None,
    route: str | None = None,
    addon_id: str = "",
) -> bool:
    """Count one call (``route``: see ``route_name``; counted per route and per plugin (``addon_id``) as well). ``True`` when it is time to write the numbers down (``flush``)."""
    day = _day_of(now)
    channel = channel if channel in CHANNELS else "api"
    b_in, b_out = max(0, int(bytes_in)), max(0, int(bytes_out))
    with _lock:
        for table, key in (
            (_pending, (vehicle_id, day, channel)),
            (_pending_plugin, (vehicle_id, day, addon_id or "", channel)),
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
    """Write what was counted since the last time (and drop the days older than ``KEEP_DAYS``, the lines of the log older than ``LOG_KEEP_DAYS`` and all but the newest ``LOG_MAX``)."""
    global _last_flush
    with _lock:
        rows = list(_pending.items())
        route_rows = list(_pending_routes.items())
        plugin_rows = list(_pending_plugin.items())
        server_rows = list(_pending_server.items())
        lines = list(_ring)
        _pending.clear()
        _pending_routes.clear()
        _pending_plugin.clear()
        _pending_server.clear()
        _ring.clear()
        _last_flush = time.monotonic()
    if not (rows or route_rows or plugin_rows or server_rows or lines):
        return
    if lines and not log_enabled():  # (switched off while lines were waiting: they are not written)
        lines = []
    known = {r["id"] for r in conn.execute("SELECT id FROM vehicles")}
    for (vid, day, channel), (b_in, b_out, calls) in rows:
        if vid in known:
            conn.execute(
                "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(vehicle_id, day, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
                (vid, day, channel, b_in, b_out, calls),
            )
    conn.executemany(
        "INSERT INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?,?) "
        "ON CONFLICT(vehicle_id, day, route, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
        [(vid, day, route, channel, b_in, b_out, calls) for (vid, day, route, channel), (b_in, b_out, calls) in route_rows if vid in known],
    )
    conn.executemany(
        "INSERT INTO traffic_plugin(vehicle_id, day, addon_id, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?,?,?) "
        "ON CONFLICT(vehicle_id, day, addon_id, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
        [(vid, day, who, channel, b_in, b_out, calls) for (vid, day, who, channel), (b_in, b_out, calls) in plugin_rows if vid in known],
    )
    conn.executemany(
        "INSERT INTO traffic_server(day, channel, bytes_in, bytes_out, calls) VALUES(?,?,?,?,?) "
        "ON CONFLICT(day, channel) DO UPDATE SET bytes_in = bytes_in + excluded.bytes_in, bytes_out = bytes_out + excluded.bytes_out, calls = calls + excluded.calls",
        [(day, part, b_in, b_out, calls) for (day, part), (b_in, b_out, calls) in server_rows],
    )
    if lines:
        conn.executemany(
            "INSERT INTO traffic_log(ts, vehicle_id, addon_id, route, method, status, bytes_in, bytes_out, ms) VALUES(?,?,?,?,?,?,?,?,?)",
            [line for line in lines if line[1] in known],
        )
        cut_ts = ((now or datetime.now(UTC)) - timedelta(days=LOG_KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%S")
        conn.execute("DELETE FROM traffic_log WHERE ts < ?", (cut_ts,))
        conn.execute(  # all but the newest LOG_MAX: the id of the first line that is too many, and everything before it
            "DELETE FROM traffic_log WHERE id <= (SELECT id FROM traffic_log ORDER BY id DESC LIMIT 1 OFFSET ?)", (LOG_MAX,)
        )
    if rows or route_rows or plugin_rows or server_rows:
        cut = ((now or datetime.now(UTC)) - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        for table in ("api_traffic", "api_traffic_route", "traffic_plugin", "traffic_server"):
            conn.execute(f"DELETE FROM {table} WHERE day < ?", (cut,))


def forget_pending() -> None:
    """Drop what is counted but not yet written (for the tests: the counters are memory of the whole process)."""
    with _lock:
        for table in (_pending, _pending_routes, _pending_plugin, _pending_server):
            table.clear()
        _ring.clear()
    _token_plugin.clear()


def clear_log(conn) -> int:
    """Delete the request log (what waits in memory too). Returns how many lines were in the table."""
    with _lock:
        _ring.clear()
    n = conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0]
    conn.execute("DELETE FROM traffic_log")
    return n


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


def view(conn, vehicle_id: int, now: datetime | None = None, days: int = 14, write_pending: bool = True) -> dict:
    """What the tab shows: ``today`` / ``week`` / ``month`` (see ``_span``) and ``days``: the last ``days`` days, oldest first, as ``(day, {channel: bytes})``."""
    if write_pending:
        flush(conn, now)
    now = now or datetime.now(UTC)

    def day(n: int) -> str:
        return (now - timedelta(days=n)).strftime("%Y-%m-%d")

    per_day: dict[str, dict[str, int]] = {}
    for r in conn.execute(
        "SELECT day, channel, bytes_in + bytes_out AS b FROM api_traffic WHERE vehicle_id = ? AND day >= ?", (vehicle_id, day(days - 1))
    ):
        per_day.setdefault(r["day"], {})[r["channel"]] = r["b"]
    today, week, month = _span(conn, vehicle_id, day(0)), _span(conn, vehicle_id, day(6)), _span(conn, vehicle_id, day(29))
    month_km = month["km"]
    return {
        "today": today,
        "week": week,
        "month": month,
        "routes": routes(conn, vehicle_id, day(29), month_km),  # (the last 30 days: what the API and the MCP read, unchanged)
        "routes_today": routes(conn, vehicle_id, day(0), today["km"]),
        "routes_week": routes(conn, vehicle_id, day(6), week["km"]),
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


def size_text(nbytes: float, fnum, t=None) -> str:
    """THE one writer of a size (the tab of a car, the window under About, the widget): below 1 KB the bytes are spelled out (``0 Bytes``, ``1 Byte``, ``850 Bytes``), above
    KB / MB / GB (1 KB = 1024 Bytes). ``t`` is the translator (without one: English). Only the page is worded like this - the JSON, API and MCP numbers stay raw bytes."""
    value = max(0.0, float(nbytes))
    if value < 1024 and round(value) < 1024:
        count = round(value)
        word = t("trp.byte" if count == 1 else "trp.bytes") if t else ("Byte" if count == 1 else "Bytes")
        return f"{fnum(count, 0)} {word}"
    number, unit = size_parts(max(value, 1024.0))
    whole = abs(number - round(number)) < 0.05 or (unit == "KB" and number >= 10)  # (1 KB, 12 KB, 3 MB - but 1.5 KB, 2.9 MB)
    return f"{fnum(number, 0 if whole else 1)} {unit}"


PERIOD_KEYS = (
    "today",
    "7",
    "30",
)  # the period switch of the tab (``?p=``): the key, the span of ``view`` and the word of the window under About
PERIOD_SPAN = {"today": "today", "7": "week", "30": "month"}
PERIOD_WORDS = {"today": "abt.p_day", "7": "abt.p_7", "30": "abt.p_30"}
PERIOD_ICONS = {"today": "calendar-today", "7": "calendar", "30": "calendar-clock"}
PROJECT_MIN_DAYS = 3  # a projection needs this many full days of data ...
PROJECT_MAX_DAYS = 7  # ... and looks at the last 7 at most


def clean_period(value: object) -> str:
    return value if value in PERIOD_KEYS else "7"


def projection(days: list[tuple[str, dict[str, int]]]) -> tuple[float, int] | None:
    """``(bytes for 30 days, days looked at)``: the simple average of the last (up to 7) FULL days - today is not over, so it is left out - times 30; ``None`` while fewer than
    3 days of data exist (the days since the first day with traffic count, a quiet day in between is a zero)."""
    full = [sum(v.values()) for _d, v in days[:-1]][-PROJECT_MAX_DAYS:]
    while full and full[0] <= 0:
        full.pop(0)
    if len(full) < PROJECT_MIN_DAYS:
        return None
    return sum(full) / len(full) * 30, len(full)


# The calls of the Plugin API in plain words (the technical text stays as the small line); a call that is not listed shows its technical text only.
CALL_WORDS = {
    "POST /data": "trp.call_send",
    "POST /signals": "trp.call_send",
    "POST /batch": "trp.call_send",
    "GET /data": "trp.call_fetch_data",
    "GET /signals": "trp.call_fetch",
    "GET /rows": "trp.call_fetch_rows",
    "GET /track": "trp.call_fetch_track",
    "GET /fault-catalog": "trp.call_fetch_catalog",
    "POST /fault-catalog": "trp.call_catalog",
    "POST /scan": "trp.call_scan",
    "POST /diag-session": "trp.call_live",
    "POST /diag-ready": "trp.call_ready",
    "POST /events": "trp.call_event",
    "POST /trip-summary": "trp.call_computer",
    "POST /refuel": "trp.call_refuel",
    "POST /rows": "trp.call_send",
    "PUT /plugin-settings": "trp.call_save",
    "POST /track": "trp.call_track",
    "POST /logs": "trp.call_log",
    "GET /plugin-settings": "trp.call_check",
    "GET /control": "trp.call_check",
    "GET /events": "trp.call_check",
    "GET /connection": "trp.call_check",
}


def call_name(route: str, t=None) -> tuple[str, str]:
    """``(the name, the small technical line)`` of a call: ``("Send values", "POST /data")``; an unknown call is ``("POST /x", "")``."""
    label = _route_label(route)
    key = CALL_WORDS.get(label)
    if not key or not t:
        return label, ""
    return t(key), label


CHANNEL_WORDS = {"api": "tr.ch_api", "connector": "tr.ch_connector"}  # (the name of each channel on the page)


def present(model: dict, fnum, t=None, period: str = "7") -> dict:
    """The model of ``view`` in words for the page: sizes as text (``fnum`` writes the number in the language of the person), the chosen period (``period``: ``today`` / ``7`` / ``30``),
    the calls in plain words, the projection and the chart of the last days (one series per channel)."""
    from . import charts

    def text(nbytes: float) -> str:
        return size_text(nbytes, fnum, t)

    def words(s: dict) -> dict:
        return {
            "total": text(s["total"]),
            "in": text(s["in"]),
            "out": text(s["out"]),
            "calls": s["calls"],
            "per100": text(s["per100"]) if s["per100"] is not None else "",
        }

    period = clean_period(period)
    out: dict = {"channels": [(c, t(CHANNEL_WORDS[c]) if t else c) for c in CHANNELS], "period": period}
    out["periods"] = [(k, PERIOD_WORDS[k], PERIOD_ICONS[k]) for k in PERIOD_KEYS]
    for key in ("today", "week", "month"):
        s = model[key]
        out[key] = {**words(s), "km": fnum(s["km"], 0), "has_km": s["km"] >= 1, "by": {c: words(v) for c, v in s["channels"].items()}}
    cur = out[PERIOD_SPAN[period]]
    out["cur"] = cur
    quiet = model[PERIOD_SPAN[period]]
    out["quiet"] = quiet["calls"] == 0 and quiet["total"] == 0  # nothing counted in this period: ONE calm line instead of rows of zeros
    out["quiet_text"] = t("trp.none_" + period) if t else ""
    tops = []
    chosen = model.get("routes_" + PERIOD_SPAN[period]) or model["routes"]  # the calls of the same period as the numbers above
    for r in chosen["top"]:
        name, tech = call_name(r["route"], t)
        tops.append({"name": name, "tech": tech, **words(r), "share": r["share"]})
    out["routes"] = {"top": tops, "total": words(chosen["total"])}
    peak = max((sum(v.values()) for _d, v in model["days"]), default=0)
    divisor, unit = (1048576.0, "MB") if peak >= 1048576 else (1024.0, "KB")
    out["chart"] = charts.bars_svg(
        [(d[5:], [v[c] / divisor for c in CHANNELS]) for d, v in model["days"]],
        unit=f" {unit}",
        names=[n for _c, n in out["channels"]],
        axis=t("trp.axis", u=unit) if t else f"{unit} per day",
        last_note=t("trp.sofar") if t else "so far",
    )
    got = projection(model["days"])
    out["projection"] = t("trp.projection", v=text(got[0]), n=got[1]) if got and t else ""
    out["any"] = any(model[k]["calls"] for k in ("today", "week", "month"))
    return out


def _route_label(route: str) -> str:
    """``POST /vehicles/{vehicle_id}/data`` -> ``POST /data`` (the car is the one of the page)."""
    return route.replace("/vehicles/{vehicle_id}", "", 1) or route
