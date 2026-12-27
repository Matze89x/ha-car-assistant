"""More tools of the MCP access (part 2): data traffic, plugin interfaces, plugin debug, the diagnosis (fault scan), trips with a track summary,
plugin settings and the state of the app (health, updates, server settings). Imported by ``mcp.py``, which adds ``TOOLS`` to its own.

The rules of every tool here: an argument nobody knows is refused (a typo must not be dropped quietly), a write needs the write level and leaves an
audit line with names and ids (never values), secrets never leave (passwords, tokens, keys), and nothing here touches a car: what would be sent to
the car (clearing fault codes, commands, locking) is not offered. The tables that other parts of the app are still getting (``api_traffic_route``,
``scan_requests``) are looked at only when they exist.
"""

from __future__ import annotations

import contextlib
import json
import re
import shutil
import sqlite3
import time
from datetime import UTC, datetime, timedelta

from . import (
    STAGE,
    addons,
    appupdate,
    autoupdate,
    claims,
    config,
    connectors,
    db,
    events,
    i18n,
    pluginsvc,
    routes,
    scans,
    sources,
    tripnames,
    trips,
    units,
)
from .mcp import _VEHICLE, MAX_ROWS, Result, ToolError, _clean, _int, _schema, defer, redact

_STARTED = time.time()
_SECRET_KEY = re.compile(r"(?i)(pass(word|wd)?|pwd|secret|token|api[_-]?key|credential|private|auth|cookie|signature)")
_PLUGIN = {"type": "string", "description": "The plugin or integration: its id from list_plugins."}


# ------------------------------------------------------------------ helpers


def _strict(schema: dict, args: dict) -> None:
    unknown = sorted(set(args) - set(schema["properties"]))
    if unknown:
        raise ToolError(f"Unknown argument: {', '.join(map(str, unknown))}. Allowed: {', '.join(schema['properties']) or 'none'}.")


def _bool(args: dict, name: str, default: bool | None = None) -> bool:
    value = args.get(name, default)
    if not isinstance(value, bool):
        raise ToolError(f"'{name}' must be true or false.")
    return value


def _table(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


def _addon(conn: sqlite3.Connection, vid: int, plugin) -> dict:
    pk = claims.pk_of(conn, vid, str(plugin) if plugin else None)
    addon = addons.get(conn, vid, pk) if pk else None
    if addon is None:
        raise ToolError("Unknown plugin for this vehicle. Use the id from list_plugins.")
    return addon


def _vehicle_of(conn: sqlite3.Connection, args: dict) -> int:
    from .mcp import _vehicle

    return _vehicle(conn, args.get("vehicle"))


def _tool(name: str, description: str, props: dict, required: tuple[str, ...], writes: bool, fn):
    schema = _schema(props, required)

    def run(conn, args):
        _strict(schema, args)
        return fn(conn, args)

    return (name, description, schema, writes, run)


def _day(n: int) -> str:
    return (datetime.now(UTC) - timedelta(days=n)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------ R2: traffic and interfaces


def _by_route(conn: sqlite3.Connection, vid: int, first: str) -> list[dict]:
    """The data traffic per route - only when the table exists (another part of the app builds it); empty otherwise. The columns are looked up, not assumed."""
    if not _table(conn, "api_traffic_route"):
        return []
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(api_traffic_route)")]
    name = next((c for c in ("route", "path", "endpoint", "name") if c in cols), None)
    if name is None or "vehicle_id" not in cols:
        return []
    sums = [c for c in ("bytes_in", "bytes_out", "calls") if c in cols]
    where = "vehicle_id = ?" + (" AND day >= ?" if "day" in cols else "")
    params = (vid, first) if "day" in cols else (vid,)
    group = f"{name}" + (", channel" if "channel" in cols else "")
    select = ", ".join([*group.split(", "), *(f"SUM({c}) AS {c}" for c in sums)])
    rows = conn.execute(
        f"SELECT {select} FROM api_traffic_route WHERE {where} GROUP BY {group} ORDER BY {'SUM(bytes_in) + SUM(bytes_out)' if len(sums) > 1 else '1'} DESC LIMIT ?",
        (*params, MAX_ROWS),
    ).fetchall()
    return [{("route" if k == name else k): (redact(v, 200) if k == name else v) for k, v in dict(r).items()} for r in rows]


def t_get_traffic(conn, args):
    """Data in and out of one car per channel (``api`` = the plugins, ``connector`` = what the app fetches), with bytes per 100 km. The counters are
    written down before they are read (the same as the Data traffic tab does)."""
    from . import traffic

    vid = _vehicle_of(conn, args)
    days = _int(args, "days", 14, 1, 60)
    view = traffic.view(conn, vid, days=days)
    return {
        "channels": list(traffic.CHANNELS),
        "unit": "bytes; per100 = bytes per 100 km driven (null without a drive)",
        "today": view["today"],
        "week": view["week"],
        "month": view["month"],
        "days": [{"day": d, **per} for d, per in view["days"]],
        "by_route": _by_route(conn, vid, _day(days - 1)),
        "by_plugin": _by_plugin(conn, vid, _day(days - 1)),
        "app": _app_split(conn, _day(days - 1)),
    }


def _by_plugin(conn: sqlite3.Connection, vid: int, first: str) -> list[dict]:
    """The data of this car per plugin (``plugin`` = its id, ``name`` from the manifest; empty id = a token of no plugin), biggest first."""
    from . import traffic_view

    names = traffic_view.plugin_names(conn)
    rows = conn.execute(
        "SELECT addon_id, channel, SUM(bytes_in) AS bytes_in, SUM(bytes_out) AS bytes_out, SUM(calls) AS calls FROM traffic_plugin "
        "WHERE vehicle_id = ? AND day >= ? GROUP BY addon_id, channel ORDER BY SUM(bytes_in) + SUM(bytes_out) DESC LIMIT ?",
        (vid, first, MAX_ROWS),
    ).fetchall()
    return [
        {
            "plugin": r["addon_id"],
            "name": redact(names.get((vid, r["addon_id"])) or r["addon_id"], 80),
            **{k: r[k] for k in ("channel", "bytes_in", "bytes_out", "calls")},
        }
        for r in rows
    ]


def _app_split(conn: sqlite3.Connection, first: str) -> dict:
    """What the app ITSELF carried (server-wide, not per car): ``ui``, ``static``, ``service``, ``other`` - bytes in and out and calls."""
    from . import traffic

    got = {
        r["channel"]: {"bytes_in": r["i"], "bytes_out": r["o"], "calls": r["n"]}
        for r in conn.execute(
            "SELECT channel, SUM(bytes_in) AS i, SUM(bytes_out) AS o, SUM(calls) AS n FROM traffic_server WHERE day >= ? GROUP BY channel",
            (first,),
        )
    }
    return {c: got.get(c) or {"bytes_in": 0, "bytes_out": 0, "calls": 0} for c in traffic.SERVER_CHANNELS}


def t_list_traffic_log(conn, args):
    """The request log of the Plugin API and the plugin services, newest first: time, vehicle, plugin, method, route template, status, bytes in and out, milliseconds.
    Never a body, a query, a token or a position - the log does not hold them."""
    where, params = [], []
    if args.get("vehicle"):
        where.append("vehicle_id = ?")
        params.append(_vehicle_of(conn, args))
    if args.get("plugin"):
        where.append("addon_id = ?")
        params.append(str(args["plugin"]))
    if args.get("status"):
        status = str(args["status"])
        if status not in ("2xx", "3xx", "4xx", "5xx"):
            raise ToolError("'status' must be one of 2xx, 3xx, 4xx, 5xx.")
        where += ["status >= ?", "status < ?"]
        params += [int(status[0]) * 100, int(status[0]) * 100 + 100]
    if args.get("since"):
        from .mcp import _utc

        where.append("ts >= ?")
        params.append(_utc(args["since"], "since")[:19])
    limit, offset = _int(args, "limit", 25, 1, MAX_ROWS), _int(args, "offset", 0, 0, 10**7)
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    total = conn.execute(f"SELECT COUNT(*) FROM traffic_log{clause}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT ts, vehicle_id, addon_id, method, route, status, bytes_in, bytes_out, ms FROM traffic_log{clause} ORDER BY id DESC LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    return {
        "logging": conn.execute("SELECT COALESCE((SELECT value FROM settings WHERE key = 'traffic.log'), '1')").fetchone()[0] != "0",
        "total": total,
        "offset": offset,
        "rows": [
            {
                "ts": r["ts"],
                "vehicle_id": r["vehicle_id"],
                "plugin": r["addon_id"],
                "method": r["method"],
                "route": redact(r["route"], 120),
                "status": r["status"],
                "bytes_in": r["bytes_in"],
                "bytes_out": r["bytes_out"],
                "ms": r["ms"],
            }
            for r in rows
        ],
    }


def t_list_plugin_traffic(conn, args):
    """What each plugin really used of the Plugin API (seen): the address, the names of the fields, how often, when last. No values."""
    vid = _vehicle_of(conn, args)
    where, params = ["vehicle_id = ?"], [vid]
    if args.get("plugin"):
        where.append("addon_id = ?")
        params.append(str(args["plugin"]))
    if args.get("since"):
        from .mcp import _utc

        where.append("substr(last_seen, 1, 19) >= ?")
        params.append(_utc(args["since"], "since"))
    limit, offset = _int(args, "limit", 25, 1, MAX_ROWS), _int(args, "offset", 0, 0, 10**7)
    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) FROM plugin_usage WHERE {clause}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT addon_id, method, endpoint, fields, hits, last_seen FROM plugin_usage WHERE {clause} ORDER BY last_seen DESC, addon_id, endpoint LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    return {
        "total": total,
        "offset": offset,
        "rows": [
            {
                "plugin": r["addon_id"],
                "method": r["method"],
                "endpoint": redact(r["endpoint"], 200),
                "fields": [f for f in (r["fields"] or "").split(", ") if f],
                "hits": r["hits"],
                "last_seen": r["last_seen"],
            }
            for r in rows
        ],
    }


def t_get_plugin_interfaces(conn, args):
    """Which interfaces (channels of the Plugin API) a plugin has taken for itself on a car, and which plugin holds what (claims.py)."""
    vid = _vehicle_of(conn, args)
    held = claims.owners(conn, vid)
    rows = [_addon(conn, vid, args["plugin"])] if args.get("plugin") else [a for a in addons.list_for(conn, vid) if a["kind"] == "plugin"]
    out = []
    for a in rows:
        mine = claims.held_by(conn, vid, a["id"])
        out.append(
            {
                "plugin": a["addon_id"],
                "name": a["m"].get("name"),
                "active": bool(a["active"]),
                "claimed": mine,  # what it has taken (kept while it is off; only a plugin that is ON really holds it)
                "declared": list(a["m"].get("claims") or []),
                "blocked": claims.conflicts(conn, vid, a["id"], mine),  # {field: name of the plugin that holds it instead}
            }
        )
    return {"plugins": out, "holders": {field: who["name"] for field, who in sorted(held.items())}}


# ------------------------------------------------------------------ R3: plugin debug switch


def t_get_plugin_debug(conn, args):
    vid = _vehicle_of(conn, args)
    a = _addon(conn, vid, args.get("plugin"))
    state = connectors.plugin_debug_state(conn, vid, a["addon_id"])
    return {
        "plugin": a["addon_id"],
        "on": state is not None,
        "days": state[0] if state else None,
        "until": state[1].isoformat(timespec="seconds") if state else None,
        "choices_days": list(connectors.DEBUG_DAYS),
        "problems": conn.execute(
            "SELECT COUNT(*) FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ? AND level IN ('warn', 'error')", (vid, a["addon_id"])
        ).fetchone()[0],
    }


def t_set_plugin_debug(conn, args):
    vid = _vehicle_of(conn, args)
    a = _addon(conn, vid, args.get("plugin"))
    on = _bool(args, "on")
    days = _int(args, "days", connectors.DEBUG_DEFAULT_DAYS, 1, 7)
    if days not in connectors.DEBUG_DAYS:
        raise ToolError(f"'days' must be one of: {', '.join(map(str, connectors.DEBUG_DAYS))}.")
    connectors.set_plugin_debug(conn, vid, a["addon_id"], on, days)
    connectors.app_log(
        conn, vid, a["addon_id"], "info", "mcp", f"Debug log switched {f'on for {days} day(s)' if on else 'off'} through MCP access"
    )
    events.changed()
    return Result(
        {"ok": True, "plugin": a["addon_id"], "on": on, "days": days if on else None},
        f"plugin={a['addon_id']} debug={'on' if on else 'off'} days={days}",
    )


# ------------------------------------------------------------------ R4: diagnosis


def t_get_scan_status(conn, args):
    """Where the diagnosis of a car stands: the phase, what was asked, what the plugin said, the newest scans, and (when the app keeps them) the last requests."""
    vid = _vehicle_of(conn, args)
    asked = scans.asked(conn, vid)
    try:
        said = json.loads(db.get_setting(conn, f"{scans.STATE}.{vid}", "") or "null")
    except ValueError:
        said = None
    out = {
        "phase": scans.phase(conn, vid),
        "asked": {"ts": asked["ts"], "kind": asked["kind"], "after_scan": asked["after"]} if asked else None,
        "withdrawn": scans.withdrawn(conn, vid),
        "plugin_state": said,
        "newest": _scan_rows(conn, vid, 5, 0)[0],
    }
    if _table(conn, "scan_requests"):
        with contextlib.suppress(sqlite3.Error):  # a table of another shape: leave the requests out
            out["requests"] = [
                {k: (redact(v, 200) if isinstance(v, str) else v) for k, v in _clean(r).items()}
                for r in conn.execute("SELECT * FROM scan_requests WHERE vehicle_id = ? ORDER BY id DESC LIMIT 10", (vid,))
            ]
    return out


def _scan_rows(conn: sqlite3.Connection, vid: int, limit: int, offset: int) -> tuple[list[dict], int]:
    total = conn.execute("SELECT COUNT(*) FROM vehicle_scans WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    rows = conn.execute(
        "SELECT id, ts, odometer_km, source, n_units, n_codes FROM vehicle_scans WHERE vehicle_id = ? ORDER BY ts DESC, id DESC LIMIT ? OFFSET ?",
        (vid, limit, offset),
    ).fetchall()
    open_now = {s["id"]: s["n_open"] for s in scans.with_aside(conn, vid, scans.read(conn, vid, scans.KEEP))}  # (the number the pages show)
    return [{**dict(r), "source": redact(r["source"] or "", 100), "n_open": open_now.get(r["id"], 0)} for r in rows], total


def t_get_scan_history(conn, args):
    vid = _vehicle_of(conn, args)
    limit, offset = _int(args, "limit", 20, 1, scans.KEEP), _int(args, "offset", 0, 0, 10**6)
    rows, total = _scan_rows(conn, vid, limit, offset)
    return {"total": total, "offset": offset, "scans": rows}


def t_discard_scan_request(conn, args):
    """The open request for a diagnosis is thrown away (the tab is calm again). Nothing is sent to the car; the scans stay."""
    vid = _vehicle_of(conn, args)
    had = scans.discard(conn, vid)
    events.changed()
    return Result({"ok": True, "had_request": had}, f"vehicle={vid} had_request={had}")


# ------------------------------------------------------------------ R5: trips


def _gaps(points: list[sqlite3.Row], minutes: int) -> dict:
    """Holes in a recorded track: the number of pauses longer than ``minutes`` between two points, the longest one and the points without a time."""
    prev, count, longest, untimed = None, 0, 0.0, 0
    for p in points:
        at = trips._parse_ts(p["ts"])
        if at is None:
            untimed += 1
            continue
        if prev is not None and at > prev:
            gap = (at - prev).total_seconds() / 60
            if gap > minutes:
                count += 1
                longest = max(longest, gap)
        prev = at
    return {"count": count, "longest_min": round(longest, 1) if count else 0, "no_time": untimed, "over_min": minutes}


def t_list_trips(conn, args):
    vid = _vehicle_of(conn, args)
    limit, offset = _int(args, "limit", 20, 1, 50), _int(args, "offset", 0, 0, 10**7)
    where, params = ["vehicle_id = ?"], [vid]
    for name, op in (("since", ">="), ("until", "<=")):
        if args.get(name):
            try:
                params.append(datetime.fromisoformat(str(args[name])).date().isoformat())
            except ValueError:
                raise ToolError(f"'{name}' must be a date (YYYY-MM-DD).") from None
            where.append(f"date {op} ?")
    track = _bool(args, "include_track", False)
    points_wanted = _bool(args, "include_points", False)
    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) FROM trips WHERE {clause}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM trips WHERE {clause} ORDER BY date DESC, COALESCE(start_time, '') DESC, id DESC LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    by_trip: dict[int, list[sqlite3.Row]] = {}
    if (track or points_wanted) and rows:
        ids = [r["id"] for r in rows]
        by_trip = routes.points_many(conn, ids)
    gap_min = _int(args, "gap_minutes", 5, 1, 120)
    cap = _int(args, "max_points", 200, 2, 500)
    out = []
    for r in rows:
        item = {**_clean(r), "distance_km": trips.trip_distance(r)}
        if track or points_wanted:
            pts = by_trip.get(r["id"], [])
            if not pts:
                item["track"] = None
            else:
                st = trips.stats(pts)
                item["track"] = {
                    "points": st["n"],
                    "distance_km": st["km"],
                    "minutes": st["minutes"],
                    "avg_kmh": st["avg_kmh"],
                    "max_kmh": st["max_kmh"],
                    "moving_kmh": st["moving_kmh"],
                    "gaps": _gaps(pts, gap_min),
                }
                if points_wanted:  # coordinates only on request, and capped
                    keep = st["points"]
                    step = max(1, -(-len(keep) // cap))
                    item["track"]["points_lat_lon_kmh"] = keep[::step][:cap]
        out.append(item)
    say = i18n.translator(config.language())  # what a trip holds in "category" (key or own name) and what it is called here
    categories = [{"key": k, "name": name} for k, name in tripnames.items(conn, "category", say)]
    return {"total": total, "offset": offset, "rows": out, "categories": categories}


# ------------------------------------------------------------------ R6: plugin settings

_SETTABLE = ("text", "textarea", "number", "slider", "bool", "select", "radio", "url", "email", "time", "date", "color")


def _is_secret(field: dict) -> bool:
    return field["type"] == "password" or bool(_SECRET_KEY.search(field["key"]))


def t_get_plugin_settings(conn, args):
    vid = _vehicle_of(conn, args)
    a = _addon(conn, vid, args.get("plugin"))
    fields = []
    for f in a["m"].get("settings", []):
        if f["type"] in addons.NO_VALUE:
            continue
        secret = _is_secret(f)
        value = a["vals"].get(f["key"], "")
        fields.append(
            {
                "key": f["key"],
                "label": f.get("label", ""),
                "type": f["type"],
                "required": bool(f.get("required")),
                "options": [o["value"] for o in f.get("options", [])] if f.get("options") else None,
                "secret": secret,
                "value": ("***" if value else "") if secret else redact(value, 300),
                "settable": f["type"] in _SETTABLE and not secret,
            }
        )
    return {"plugin": a["addon_id"], "active": bool(a["active"]), "status": a["status"], "settings": fields}


def t_set_plugin_settings(conn, args):
    """Change some settings of a plugin - the same checks as the settings page. Passwords, tokens, keys, lists, catalogues and interface menus are
    refused (those are set on the page); nothing is stored when one value is wrong; no token is made; the service restarts exactly as after the page."""
    if not conn.in_transaction:  # (in a batch of calls something was written before: the lock is held already)
        conn.execute("BEGIN IMMEDIATE")  # (the plugin writes its settings, too: nobody writes between reading them and saving them)
    vid = _vehicle_of(conn, args)
    a = _addon(conn, vid, args.get("plugin"))
    values = args.get("values")
    if not isinstance(values, dict) or not values:
        raise ToolError("'values' must be an object with the settings to change, by key (see get_plugin_settings).")
    fields = {f["key"]: f for f in a["m"].get("settings", []) if f["type"] not in addons.NO_VALUE}
    unknown = sorted(str(k) for k in values if k not in fields)
    if unknown:
        raise ToolError(f"Unknown setting: {', '.join(unknown)}. Known: {', '.join(sorted(fields)) or 'none'}.")
    for key in values:
        f = fields[key]
        if _is_secret(f):
            raise ToolError(f"'{key}' is a secret (password, token or key): it cannot be set here. Use the settings page.")
        if f["type"] not in _SETTABLE:
            raise ToolError(f"'{key}' is a '{f['type']}' setting: it cannot be set here. Use the settings page.")
    form: dict[str, str] = {}
    for key, value in values.items():
        if fields[key]["type"] == "bool":
            if not isinstance(value, bool):
                raise ToolError(f"'{key}' must be true or false.")
            if value:
                form[key] = "1"
        elif value is None:
            form[key] = ""
        elif isinstance(value, bool) or not isinstance(value, str | int | float):
            raise ToolError(f"'{key}' must be a text or a number.")
        else:
            form[key] = str(value)
    only = set(values)
    sub = addons.guide_manifest(a, only)
    errors = addons.check_settings(sub, addons.guide_form(a, form, only), a["vals"], full=a["m"])
    if errors:
        say = i18n.translator("en")
        raise ToolError("Not saved. " + " / ".join(f"{k}: {say(v)}" for k, v in sorted(errors.items())))
    new = {**a["vals"], **addons.clean_settings(sub, form, a["vals"])}
    conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(addons._sealed(a["m"], new)), a["id"]))
    names = ",".join(sorted(values))
    connectors.app_log(conn, vid, a["addon_id"], "info", "mcp", f"Settings changed through MCP access: {names}")
    if pluginsvc.service_of(a):
        defer(pluginsvc.restart, a["id"])  # settings.json is written again at the start - as after the page
    events.changed()
    return Result({"ok": True, "plugin": a["addon_id"], "changed": sorted(values)}, f"plugin={a['addon_id']} settings={names}")


def t_set_plugin_active(conn, args):
    vid = _vehicle_of(conn, args)
    a = _addon(conn, vid, args.get("plugin"))
    on = _bool(args, "active")
    try:
        addons.set_active(conn, a, on)
    except addons.AddonError as exc:
        raise ToolError(f"Not switched: {i18n.translator('en')(exc.key) if hasattr(exc, 'key') else exc}") from None
    connectors.app_log(conn, vid, a["addon_id"], "info", "mcp", f"Switched {'on' if on else 'off'} through MCP access")
    defer(pluginsvc.kick)
    events.changed()
    return Result({"ok": True, "plugin": a["addon_id"], "active": on}, f"plugin={a['addon_id']} active={on}")


# ------------------------------------------------------------------ R8: health, updates, server settings


def _size(path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def t_get_health(conn, args):
    db_file = config.db_path()
    free = shutil.disk_usage(config.data_dir())
    services = []
    for vid in [r["id"] for r in conn.execute("SELECT id FROM vehicles ORDER BY id")]:
        for a in addons.list_for(conn, vid):
            services.append(
                {
                    "vehicle_id": vid,
                    "plugin": a["addon_id"],
                    "kind": a["kind"],
                    "active": bool(a["active"]),
                    "status": a["status"],
                    "service": pluginsvc.state(a["id"], a),  # "" = the plugin has no service of its own
                }
            )
    return {
        "version": config.app_version(),
        "stage": STAGE,
        "schema": conn.execute("PRAGMA user_version").fetchone()[0],
        "schema_expected": len(db.MIGRATIONS),
        "uptime_s": int(time.time() - _STARTED),
        "database_bytes": _size(db_file),
        "wal_bytes": _size(db_file.with_name(db_file.name + "-wal")),
        "disk_free_bytes": free.free,
        "disk_total_bytes": free.total,
        "vehicles": conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0],
        "log_lines": conn.execute("SELECT COUNT(*) FROM vehicle_logs").fetchone()[0],
        "update": {"latest": db.get_setting(conn, "app.update.latest", ""), "checked": db.get_setting(conn, "app.update.checked", "")},
        "plugins": services,
    }


def t_get_update_state(conn, args):
    """What the last look for updates found (no new look is made): the newer version of this app, plugin updates, new packages."""
    state = appupdate.status(conn)
    return {
        "enabled": state["enabled"],
        "version": config.app_version(),
        "latest": state["latest"],
        "newer": state["newer"],
        "stage": state["stage"],
        "checked": state["checked"],
        "plugin_updates": [{k: p[k] for k in ("kind", "name", "car_slug", "installed", "latest")} for p in state["packages"]],
        "new_packages": [{k: p[k] for k in ("kind", "id", "name")} for p in state["new"]],
        "auto_update_plugins": autoupdate.enabled(conn),
    }


def t_get_server_settings(conn, args):
    """A short list of server-wide choices (an allow-list: nothing else is ever shown, no address, no key, no user)."""
    return {
        "language": config.language(),
        "units": units.default_system(),
        "currency": units.default_currency(),
        "update_check": appupdate.enabled(conn),
        "auto_update_plugins": autoupdate.enabled(conn),
        "log_lines_per_plugin": max(  # set per car: the largest of them (one car: its own setting)
            (connectors.log_keep(conn, r["id"]) for r in conn.execute("SELECT id FROM vehicles")), default=connectors.log_keep(conn)
        ),
        "external_address_set": bool(config.external_url()),
        "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0] if sources else 0,
    }


# ------------------------------------------------------------------ the list

_DAYS = {"type": "integer", "description": "1-60, default 14"}

TOOLS: tuple[tuple[str, str, dict, bool, object], ...] = (
    _tool(
        "get_traffic",
        "Data traffic of one vehicle: bytes in and out per channel (api = what the plugins send, connector = what the app fetches), calls, bytes per 100 km, "
        "today / week / month and per day, per route, per plugin (by_plugin) and what the app itself carried (app: ui, static, service, other; server-wide). Reading it writes down the counters of the last minute.",
        {"vehicle": _VEHICLE, "days": _DAYS},
        ("vehicle",),
        False,
        t_get_traffic,
    ),
    _tool(
        "list_traffic_log",
        "The request log of the Plugin API and the plugin services, newest first (kept 3 days, at most 5000 lines): time, vehicle, plugin, method, route template, status, "
        "bytes in and out, milliseconds. Filters: vehicle, plugin, status class (2xx-5xx), since. No bodies, queries, tokens or positions.",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "status": {"type": "string", "description": "2xx, 3xx, 4xx or 5xx"},
            "since": {"type": "string", "description": "ISO date or time: only lines from then on"},
            "limit": {"type": "integer", "description": "1-100, default 25"},
            "offset": {"type": "integer"},
        },
        (),
        False,
        t_list_traffic_log,
    ),
    _tool(
        "list_plugin_traffic",
        "What each plugin of a vehicle really used of the Plugin API: method, address, the NAMES of the fields it sent, how often, when last (no values).",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "since": {"type": "string", "description": "ISO date or time: only what was seen from then on"},
            "limit": {"type": "integer", "description": "1-100, default 25"},
            "offset": {"type": "integer"},
        },
        ("vehicle",),
        False,
        t_list_plugin_traffic,
    ),
    _tool(
        "get_plugin_interfaces",
        "The interfaces (channels of the Plugin API) the plugins of a vehicle have taken for themselves (claims), what each declares, what is blocked "
        "because another plugin holds it, and who holds which field.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN},
        ("vehicle",),
        False,
        t_get_plugin_interfaces,
    ),
    _tool(
        "get_plugin_debug",
        "Is the debug log of a plugin switched on (for how long, until when) and how many warnings and errors it has logged.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN},
        ("vehicle", "plugin"),
        False,
        t_get_plugin_debug,
    ),
    _tool(
        "set_plugin_debug",
        "Switch the debug log of one plugin on (for 1, 3 or 7 days) or off (needs write access). More is logged while it is on; read it with get_logs.",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "on": {"type": "boolean"},
            "days": {"type": "integer", "description": "1, 3 or 7 (default 1)"},
        },
        ("vehicle", "plugin", "on"),
        True,
        t_set_plugin_debug,
    ),
    _tool(
        "get_scan_status",
        "The diagnosis (fault scan) of a vehicle: the phase (none, ready, waiting, done, silent, withdrawn, cleared ...), what was asked and when, what the "
        "plugin reports, the newest scans and - when the app keeps them - the last requests.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_get_scan_status,
    ),
    _tool(
        "get_scan_history",
        "The stored scans of a vehicle, newest first (time, source, control units, n_codes = codes read, n_open = codes there now and not marked done or hidden - report n_open as open; not the codes themselves).",
        {"vehicle": _VEHICLE, "limit": {"type": "integer", "description": "1-60, default 20"}, "offset": {"type": "integer"}},
        ("vehicle",),
        False,
        t_get_scan_history,
    ),
    _tool(
        "discard_scan_request",
        "Throw away the open request for a diagnosis (needs write access). Nothing is sent to the car and no scan is deleted.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        True,
        t_discard_scan_request,
    ),
    _tool(
        "list_trips",
        "The trips of a vehicle, newest first (paged, optionally from / until a date), each with its category, purpose and driver; 'categories' names the choice of this installation. With include_track every trip with a recorded track gets a summary: "
        "points, distance, duration, average / maximum speed and the gaps in the recording. Coordinates only with include_points (capped by max_points).",
        {
            "vehicle": _VEHICLE,
            "limit": {"type": "integer", "description": "1-50, default 20"},
            "offset": {"type": "integer"},
            "since": {"type": "string", "description": "YYYY-MM-DD"},
            "until": {"type": "string", "description": "YYYY-MM-DD"},
            "include_track": {"type": "boolean", "description": "add the summary of the recorded track"},
            "include_points": {"type": "boolean", "description": "also the points [lat, lon, km/h] (needs a track; capped)"},
            "max_points": {"type": "integer", "description": "2-500, default 200"},
            "gap_minutes": {"type": "integer", "description": "a pause between two points longer than this is a gap, 1-120, default 5"},
        },
        ("vehicle",),
        False,
        t_list_trips,
    ),
    _tool(
        "get_plugin_settings",
        "The settings of a plugin: key, label, type, options, the value (secrets show only *** or empty) and whether they can be set through set_plugin_settings.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN},
        ("vehicle", "plugin"),
        False,
        t_get_plugin_settings,
    ),
    _tool(
        "set_plugin_settings",
        "Change some settings of a plugin (needs write access) with the same checks as the settings page; nothing is saved when one value is wrong. Not for "
        "passwords, tokens, keys, lists or interface menus (use the page); no token is made; a plugin with a service restarts as after the page.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN, "values": {"type": "object", "description": "Settings by key; switches as true / false."}},
        ("vehicle", "plugin", "values"),
        True,
        t_set_plugin_settings,
    ),
    _tool(
        "set_plugin_active",
        "Switch a plugin or integration on or off (needs write access) - the same as its switch on the page.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN, "active": {"type": "boolean"}},
        ("vehicle", "plugin", "active"),
        True,
        t_set_plugin_active,
    ),
    _tool(
        "get_health",
        "Health of the app: version, schema, how long it has been running, size of the database, free disk space, the last update check, and the state of every "
        "plugin and its service.",
        {},
        (),
        False,
        t_get_health,
    ),
    _tool(
        "get_update_state",
        "What the last look for updates found (it does not look again): newer version of the app, plugin updates, new packages, automatic updates.",
        {},
        (),
        False,
        t_get_update_state,
    ),
    _tool(
        "get_server_settings",
        "A short, fixed list of server-wide choices: language, units, currency, update check, log lines kept, whether an external address is saved (never the address).",
        {},
        (),
        False,
        t_get_server_settings,
    ),
)
