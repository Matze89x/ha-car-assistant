"""The data traffic of the WHOLE app (About -> Data traffic): everything the plugins of every car and the app itself carried, over a day, a week, a month, in a
chart, per plugin, per car, per call, the part of the app itself and the request log.

Read side of ``traffic.py`` (which counts and writes): ``api_traffic`` (per car and channel), ``traffic_plugin`` (per car and plugin), ``api_traffic_route`` (per call),
``traffic_server`` (the app itself: pages, static files, plugin services, the rest) and ``traffic_log`` (the request log). ``in`` is always what the app RECEIVED, ``out``
what it SENT. Per 100 km (or per 100 mi when the server shows miles): the data of the period divided by the distance of the trips of ALL cars in the same period.
Every list is paged or capped, every number comes from ONE grouped query - never a query per row."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime, timedelta

from . import charts, traffic

PERIODS = ("day", "7", "30", "month")
TABS = (  # (key, icon, title key)
    ("overview", "chart", "abt.tab_overview"),
    ("plugins", "plug", "abt.tab_plugins"),
    ("cars", "car", "abt.tab_cars"),
    ("calls", "swap-vertical", "abt.tab_calls"),
    ("app", "server", "abt.tab_app"),
    ("requests", "list", "abt.tab_requests"),
)
PAGE = 25  # rows of a list of the window
LOG_PAGE = 50  # lines of the request log on one page
CHART_DAYS = 14
STATUS_WORDS = {"2xx": "abt.f_2xx", "3xx": "abt.f_3xx", "4xx": "abt.f_4xx", "5xx": "abt.f_5xx"}  # the status classes of the filter
STATUS_CLASSES = tuple(STATUS_WORDS)
APP_PARTS = traffic.SERVER_CHANNELS  # ui, static, service, other
APP_WORDS = {  # (the name, the small line)
    "ui": ("abt.app_ui", "abt.app_ui_h"),
    "static": ("abt.app_static", "abt.app_static_h"),
    "service": ("abt.app_service", "abt.app_service_h"),
    "other": ("abt.app_other", "abt.app_other_h"),
}
APP_ICONS = {"ui": "monitor", "static": "files", "service": "puzzle", "other": "server"}


def _utc(now: datetime | None) -> datetime:
    return now or datetime.now(UTC)


def clean_period(value: object) -> str:
    return value if value in PERIODS else "30"


def first_day(period: str, now: datetime | None = None) -> str:
    """The first day (``YYYY-MM-DD``, UTC like the counters) of a period that ends today: today, the last 7 / 30 days, or the calendar month so far."""
    today = _utc(now)
    if period == "day":
        return today.strftime("%Y-%m-%d")
    if period == "month":
        return today.strftime("%Y-%m-01")
    return (today - timedelta(days=6 if period == "7" else 29)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------ numbers


def size_text(nbytes: float, fnum, t=None) -> str:
    """The same writer as the tab of a car (``traffic.size_text``): below 1 KB spelled out (``0 Bytes``), above KB / MB / GB."""
    return traffic.size_text(nbytes, fnum, t)


def _km(conn: sqlite3.Connection, first: str) -> float:
    return conn.execute("SELECT COALESCE(SUM(distance_km), 0) AS k FROM trips WHERE date >= ?", (first,)).fetchone()["k"]


def _km_by_car(conn: sqlite3.Connection, first: str) -> dict[int, float]:
    return {
        r["vehicle_id"]: r["k"]
        for r in conn.execute("SELECT vehicle_id, SUM(distance_km) AS k FROM trips WHERE date >= ? GROUP BY vehicle_id", (first,))
    }


def per100(total: float, km: float) -> float | None:
    """Bytes per 100 km driven (``None`` without a drive: under 1 km there is nothing to divide by)."""
    return total / km * 100 if km >= 1 else None


def totals(conn: sqlite3.Connection, first: str) -> dict:
    """Everything since ``first``: ``in`` / ``out`` / ``total`` / ``calls`` of the plugins (the channels ``api`` and ``connector``) and of the app itself (its four parts), the sum and the kilometres."""
    parts: dict[str, dict] = {}
    for r in conn.execute(
        "SELECT channel, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM api_traffic WHERE day >= ? GROUP BY channel",
        (first,),
    ):
        parts[r["channel"]] = {"in": r["i"], "out": r["o"], "calls": r["n"]}
    for r in conn.execute(
        "SELECT channel, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM traffic_server WHERE day >= ? GROUP BY channel",
        (first,),
    ):
        parts[r["channel"]] = {"in": r["i"], "out": r["o"], "calls": r["n"]}
    for key in (*traffic.CHANNELS, *APP_PARTS):
        parts.setdefault(key, {"in": 0, "out": 0, "calls": 0})
    b_in, b_out, calls = (sum(p[k] for p in parts.values()) for k in ("in", "out", "calls"))
    km = _km(conn, first)
    return {
        "in": b_in,
        "out": b_out,
        "total": b_in + b_out,
        "calls": calls,
        "km": km,
        "per100": per100(b_in + b_out, km),
        "parts": parts,
        "plugins": {k: parts[k] for k in traffic.CHANNELS},
        "app": {k: parts[k] for k in APP_PARTS},
    }


def _per_day(conn: sqlite3.Connection, first: str) -> dict[str, list[int]]:
    """``{day: [in, out]}`` of the plugins and the app itself together since ``first``."""
    days: dict[str, list[int]] = {}
    for table in ("api_traffic", "traffic_server"):
        for r in conn.execute(f"SELECT day, SUM(bytes_in) AS i, SUM(bytes_out) AS o FROM {table} WHERE day >= ? GROUP BY day", (first,)):
            row = days.setdefault(r["day"], [0, 0])
            row[0] += r["i"]
            row[1] += r["o"]
    return days


def _per_month(conn: sqlite3.Connection, first: str) -> dict[str, list[int]]:
    months: dict[str, list[int]] = {}
    for table in ("api_traffic", "traffic_server"):
        for r in conn.execute(
            f"SELECT substr(day, 1, 7) AS m, SUM(bytes_in) AS i, SUM(bytes_out) AS o FROM {table} WHERE day >= ? GROUP BY m", (first,)
        ):
            row = months.setdefault(r["m"], [0, 0])
            row[0] += r["i"]
            row[1] += r["o"]
    return months


def day_series(conn: sqlite3.Connection, count: int, now: datetime | None = None) -> list[tuple[str, list[int]]]:
    """The last ``count`` days, oldest first: ``(day, [in, out])`` (a day without traffic is zeros)."""
    today = _utc(now)
    days = [(today - timedelta(days=n)).strftime("%Y-%m-%d") for n in range(count - 1, -1, -1)]
    got = _per_day(conn, days[0])
    return [(d, got.get(d, [0, 0])) for d in days]


def month_series(conn: sqlite3.Connection, count: int = 12, now: datetime | None = None) -> list[tuple[str, list[int]]]:
    """The last ``count`` calendar months, oldest first: ``(YYYY-MM, [in, out])``."""
    today = _utc(now)
    year, month = today.year, today.month
    keys = []
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    keys.reverse()
    got = _per_month(conn, keys[0] + "-01")
    return [(k, got.get(k, [0, 0])) for k in keys]


def chart(rows: list[tuple[str, list[int]]], names: list[str]) -> tuple[str, str]:
    """``(svg, unit)``: stacked bars (in, out) in the unit that reads well for the biggest bar; ``("", "")`` when nothing was carried."""
    peak = max((sum(v) for _l, v in rows), default=0)
    if peak <= 0:
        return "", ""
    div, unit = 1, "B"
    for d, u in ((1024, "KB"), (1048576, "MB"), (1073741824, "GB")):
        if peak / d >= 10:
            div, unit = d, u
    svg = charts.bars_svg([(label, [x / div for x in vals]) for label, vals in rows], unit=f" {unit}", names=names)
    return svg, unit


# ------------------------------------------------------------------ names


def plugin_names(conn: sqlite3.Connection) -> dict[tuple[int, str], str]:
    """The name from the manifest of every installed plugin: ``{(car, plugin id): name}`` and ``{(0, plugin id): name}`` (the first one found) for a list over all cars."""
    out: dict[tuple[int, str], str] = {}
    for r in conn.execute("SELECT vehicle_id, addon_id, manifest FROM vehicle_addons"):
        try:
            name = json.loads(r["manifest"]).get("name")
        except (ValueError, AttributeError):
            name = None
        name = name if isinstance(name, str) and name.strip() else r["addon_id"]
        out[(r["vehicle_id"], r["addon_id"])] = name
        out.setdefault((0, r["addon_id"]), name)
    return out


def _car_names(conn: sqlite3.Connection) -> dict[int, str]:
    return {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM vehicles")}


# ------------------------------------------------------------------ the box on the About page


def _consumers(conn: sqlite3.Connection, first: str, whole: dict, limit: int = 3) -> list[dict]:
    """The biggest consumers since ``first``: plugins (summed over the cars) and *the app itself* - ``{"key", "name"?, "total"}`` - biggest first."""
    rows = [
        {"key": r["addon_id"], "app": False, "total": r["t"]}
        for r in conn.execute(
            "SELECT addon_id, SUM(bytes_in) + SUM(bytes_out) AS t FROM traffic_plugin WHERE day >= ? GROUP BY addon_id ORDER BY t DESC LIMIT ?",
            (first, limit),
        )
    ]
    app = sum(p["in"] + p["out"] for p in whole["app"].values())
    if app:
        rows.append({"key": "", "app": True, "total": app})
    rows = [r for r in rows if r["total"] > 0]
    rows.sort(key=lambda r: -r["total"])
    return rows[:limit]


def box(conn: sqlite3.Connection, fnum, t, units, now: datetime | None = None) -> dict:
    """What the card *Data traffic* of the About page shows: today and the last 30 days (in, out, total, per 100 distance units), the small chart of the last 14 days
    and the three biggest consumers. Nothing is written - the counters of the last minute are written first, so the card is up to date."""
    traffic.flush(conn, now)
    names = plugin_names(conn)
    out: dict = {"unit": units.dist_unit}
    for key, period in (("today", "day"), ("month", "30")):
        s = totals(conn, first_day(period, now))
        out[key] = _words(s, fnum, units, t)
        if key == "month":
            out["consumers"] = [
                {
                    "name": t("abt.the_app") if c["app"] else (names.get((0, c["key"])) or (c["key"] or t("abt.no_plugin"))),
                    "app": c["app"],
                    "size": size_text(c["total"], fnum, t),
                }
                for c in _consumers(conn, first_day("30", now), s)
            ]
    out["chart"], out["chart_unit"] = chart([(d[5:], v) for d, v in day_series(conn, CHART_DAYS, now)], [t("abt.in"), t("abt.out")])
    out["any"] = bool(out["month"]["calls"])
    out["log_on"] = traffic.log_enabled()
    return out


def _words(s: dict, fnum, units, t=None) -> dict:
    """The sizes of one ``totals`` as text; ``per100`` per 100 distance units of the server (km or mi)."""
    shown = units.d(s["km"])
    p = per100(s["total"], shown) if shown else None
    return {
        "in": size_text(s["in"], fnum, t),
        "out": size_text(s["out"], fnum, t),
        "total": size_text(s["total"], fnum, t),
        "calls": s["calls"],
        "calls_text": fnum(s["calls"]),
        "per100": size_text(p, fnum, t) if p is not None else "",
        "km": fnum(shown, 0),
        "has_km": shown >= 1,
    }


# ------------------------------------------------------------------ the window


def _pages(total: int, page: int, size: int) -> dict:
    pages = max(1, -(-total // size))
    page = min(max(1, page), pages)
    return {"page": page, "pages": pages, "total": total, "size": size}


def _row(r_in: int, r_out: int, calls: int, km: float, whole: int, fnum, units, t=None) -> dict:
    total = r_in + r_out
    shown = units.d(km)
    p = per100(total, shown) if shown else None
    return {
        "in": size_text(r_in, fnum, t),
        "out": size_text(r_out, fnum, t),
        "total": size_text(total, fnum, t),
        "calls": calls,
        "calls_text": fnum(calls),
        "per100": size_text(p, fnum, t) if p is not None else "",
        "share": round(total / whole * 100) if whole else 0,
        "share_text": fnum(total / whole * 100, 1) if whole else "0",
    }


def _route_label(route: str) -> str:
    """``POST /vehicles/{vehicle_id}/data`` -> ``POST /data`` (the car is another column)."""
    return route.replace("/vehicles/{vehicle_id}", "", 1) or route


def window(
    conn: sqlite3.Connection,
    tab: str,
    period: str,
    page: int,
    fnum,
    t,
    units,
    plugin: str = "",
    status: str = "",
    now: datetime | None = None,
) -> dict:
    """The model of the window ``/about/data`` for one tab: a period (``day`` / ``7`` / ``30`` / ``month``), the page of the list and, for the request log, the filters."""
    traffic.flush(conn, now)
    period = clean_period(period)
    tab = tab if tab in {k for k, _i, _t in TABS} else "overview"
    first = first_day(period, now)
    whole = totals(conn, first)
    ctx: dict = {
        "tab": tab,
        "period": period,
        "unit": units.dist_unit,
        "sum": _words(whole, fnum, units, t),
        "log_on": traffic.log_enabled(),
    }
    names = plugin_names(conn)
    cars = _car_names(conn)
    if tab == "overview":
        span = (_utc(now).date() - datetime.strptime(first, "%Y-%m-%d").date()).days + 1
        count = CHART_DAYS if period == "day" else max(7, span)
        ctx["chart"], ctx["chart_unit"] = chart([(d[5:], v) for d, v in day_series(conn, count, now)], [t("abt.in"), t("abt.out")])
        ctx["chart_days"] = count
        ctx["months_chart"], ctx["months_unit"] = chart(month_series(conn, 12, now), [t("abt.in"), t("abt.out")])
        app_total = sum(p["in"] + p["out"] for p in whole["app"].values())
        plugin_total = sum(p["in"] + p["out"] for p in whole["plugins"].values())
        ctx["split"] = [
            {
                "key": "plugins",
                "icon": "plug",
                "total": size_text(plugin_total, fnum, t),
                "pct": round(plugin_total / whole["total"] * 100) if whole["total"] else 0,
            },
            {
                "key": "app",
                "icon": "server",
                "total": size_text(app_total, fnum, t),
                "pct": round(app_total / whole["total"] * 100) if whole["total"] else 0,
            },
        ]
    elif tab == "plugins":
        n = conn.execute(
            "SELECT COUNT(*) FROM (SELECT 1 FROM traffic_plugin WHERE day >= ? GROUP BY vehicle_id, addon_id)", (first,)
        ).fetchone()[0]
        pager = _pages(n, page, PAGE)
        km = _km_by_car(conn, first)
        rows = conn.execute(
            "SELECT vehicle_id, addon_id, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM traffic_plugin WHERE day >= ? "
            "GROUP BY vehicle_id, addon_id ORDER BY SUM(bytes_in) + SUM(bytes_out) DESC, vehicle_id, addon_id LIMIT ? OFFSET ?",
            (first, PAGE, (pager["page"] - 1) * PAGE),
        ).fetchall()
        ctx["rows"] = [
            {
                "name": names.get((r["vehicle_id"], r["addon_id"])) or (r["addon_id"] or t("abt.no_plugin")),
                "car": cars.get(r["vehicle_id"], ""),
                "id": r["addon_id"],
                **_row(r["i"], r["o"], r["n"], km.get(r["vehicle_id"], 0), whole["total"], fnum, units, t),
            }
            for r in rows
        ]
        ctx["pager"] = pager
    elif tab == "cars":
        n = conn.execute("SELECT COUNT(DISTINCT vehicle_id) FROM api_traffic WHERE day >= ?", (first,)).fetchone()[0]
        pager = _pages(n, page, PAGE)
        km = _km_by_car(conn, first)
        rows = conn.execute(
            "SELECT vehicle_id, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM api_traffic WHERE day >= ? "
            "GROUP BY vehicle_id ORDER BY SUM(bytes_in) + SUM(bytes_out) DESC, vehicle_id LIMIT ? OFFSET ?",
            (first, PAGE, (pager["page"] - 1) * PAGE),
        ).fetchall()
        ctx["rows"] = [
            {
                "name": cars.get(r["vehicle_id"], ""),
                **_row(r["i"], r["o"], r["n"], km.get(r["vehicle_id"], 0), whole["total"], fnum, units, t),
            }
            for r in rows
        ]
        ctx["pager"] = pager
    elif tab == "calls":
        n = conn.execute("SELECT COUNT(DISTINCT route) FROM api_traffic_route WHERE day >= ? AND channel = 'api'", (first,)).fetchone()[0]
        pager = _pages(n, page, PAGE)
        rows = conn.execute(
            "SELECT route, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM api_traffic_route WHERE day >= ? AND channel = 'api' "
            "GROUP BY route ORDER BY SUM(bytes_in) + SUM(bytes_out) DESC, route LIMIT ? OFFSET ?",
            (first, PAGE, (pager["page"] - 1) * PAGE),
        ).fetchall()
        api_total = whole["plugins"]["api"]["in"] + whole["plugins"]["api"]["out"]
        ctx["rows"] = [
            {
                "name": traffic.call_name(r["route"], t)[0],
                "tech": traffic.call_name(r["route"], t)[1],
                **_row(r["i"], r["o"], r["n"], whole["km"], api_total, fnum, units, t),
            }
            for r in rows
        ]
        ctx["pager"] = pager
    elif tab == "app":
        ctx["rows"] = [
            {
                "key": k,
                "icon": APP_ICONS[k],
                "name": t(APP_WORDS[k][0]),
                "hint": t(APP_WORDS[k][1]),
                **_row(
                    whole["app"][k]["in"], whole["app"][k]["out"], whole["app"][k]["calls"], whole["km"], whole["total"], fnum, units, t
                ),
            }
            for k in APP_PARTS
        ]
    else:  # requests
        ctx.update(_requests(conn, page, plugin, status, names, cars, fnum, t))
    return ctx


def _requests(conn: sqlite3.Connection, page: int, plugin: str, status: str, names: dict, cars: dict, fnum, t) -> dict:
    where, params = [], []
    if plugin == "-":  # calls with a token of no plugin
        where.append("addon_id = ''")
    elif plugin:
        where.append("addon_id = ?")
        params.append(plugin)
    if status in STATUS_CLASSES:
        low = int(status[0]) * 100
        where.append("status >= ? AND status < ?")
        params += [low, low + 100]
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    n = conn.execute(f"SELECT COUNT(*) FROM traffic_log{clause}", params).fetchone()[0]
    pager = _pages(n, page, LOG_PAGE)
    lines = conn.execute(
        f"SELECT ts, vehicle_id, addon_id, route, method, status, bytes_in, bytes_out, ms FROM traffic_log{clause} ORDER BY id DESC LIMIT ? OFFSET ?",
        (*params, LOG_PAGE, (pager["page"] - 1) * LOG_PAGE),
    ).fetchall()
    choices = [r["addon_id"] for r in conn.execute("SELECT DISTINCT addon_id FROM traffic_log ORDER BY addon_id")]
    rows = []
    for r in lines:
        route = r["route"]
        rows.append(
            {
                "time": r["ts"][5:10] + " " + r["ts"][11:19],
                "plugin": names.get((r["vehicle_id"], r["addon_id"])) or (r["addon_id"] or t("abt.no_plugin")),
                "car": cars.get(r["vehicle_id"], ""),
                "method": r["method"],
                "route": _route_label(route.split(" ", 1)[1]) if " " in route else route,
                "status": r["status"],
                "tone": "ok" if r["status"] < 400 else "bad",
                "in": size_text(r["bytes_in"], fnum, t),
                "out": size_text(r["bytes_out"], fnum, t),
                "ms": r["ms"],
            }
        )
    return {
        "rows": rows,
        "pager": pager,
        "plugin": plugin,
        "status": status,
        "plugin_choices": [{"id": a or "-", "name": names.get((0, a)) or (a or t("abt.no_plugin"))} for a in choices],
        "log_total": conn.execute("SELECT COUNT(*) FROM traffic_log").fetchone()[0],
        "filtered": bool(where),
    }
