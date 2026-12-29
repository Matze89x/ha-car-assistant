"""More tools of the MCP access (part 2b): the Home widgets, the navigation, the notifications per car, reminders / appointments / plans, the jobs of the
workshop, the odometer, fuel and charging entries, the connection map - and the one door towards the car that is only ever opened in two steps.

Rules of every tool here (the same as ``mcp_ops``): an argument nobody knows is refused, a write needs the write level and leaves an audit line with names and
ids (never values), and EVERY write goes through the function the app's own page uses - so the checks, the base units and the side effects are the same as
in the browser; there is no SQL of its own around them.

What touches the CAR (a command: lock, unlock, climate, charging, clearing fault codes ...) is *staged*: ``car_command`` first only PREPARES - it says what
would happen and returns a one-time confirmation token that is valid for five minutes, for this key, this vehicle and exactly this command. A second call
with ``confirm: true`` and that token sends it. Every step is audited. Kept out entirely (see docs/mcp.md): restore, factory reset, users, passwords, keys,
tokens, installing or approving plugins, downloading a backup.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time

from . import (
    addons,
    claims,
    config,
    connectors,
    db,
    entities,
    events,
    icons,
    navigation,
    notify,
    pluginsvc,
    reminders,
    scans,
    status,
    summary,
    tripnames,
    widgets,
)
from . import mcp as core
from .mcp import _VEHICLE, MAX_ROWS, Result, ToolError, _checked, _clean, _form_of, _int, _values, defer
from .mcp_ops import _PLUGIN, _addon, _bool, _tool, _vehicle_of

STAGE_SECONDS = 300  # a confirmation token lives five minutes
MAX_STAGED = 50
_staged: dict[str, dict] = {}


def _row(conn: sqlite3.Connection, vid: int) -> sqlite3.Row:
    return conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()


def _text(args: dict, name: str, limit: int = 80) -> str:
    value = args.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ToolError(f"'{name}' must be a short text.")
    return value.strip()


def _changed() -> None:
    events.changed()


# ------------------------------------------------------------------ Home widgets


def _widget(w: widgets.Widget) -> dict:
    return {
        "key": w.key,
        "title": w.label or w.title,
        "size": w.size,
        "on": w.on,
        "fixed": w.fixed,
        "options": [{"key": k, "choices": list(c), "value": w.opts[k]} for k, c in w.options],
    }


def t_list_home_widgets(conn, args):
    vid = _vehicle_of(conn, args)
    return {
        "vehicle": vid,
        "widgets": [_widget(w) for w in widgets.layout(conn, vid)],
        "sizes": ["s", "m"],
        "detail_levels": list(widgets.DETAIL),
    }


def t_get_home_widget(conn, args):
    vid = _vehicle_of(conn, args)
    key = _text(args, "widget")
    found = next((w for w in widgets.layout(conn, vid) if w.key == key), None)
    if found is None and _moved_key(key):
        raise ToolError(f"The tile '{key}' is part of the widget car_data now: use that key.")
    if found is None:
        raise ToolError("Unknown widget for this vehicle. Use a key from list_home_widgets.")
    return _widget(found)


def _moved_key(key: object) -> bool:
    """The key of a tile that only showed numbers: its values stand in car_data. It is still accepted, and has no effect."""
    return isinstance(key, str) and (key == widgets.ENGINE_TILE or key.startswith("x-tile-"))


def t_set_home_widgets(conn, args):
    """Order, size, visibility and options (for example the detail level) of the Home widgets of ONE vehicle - the same function as the editor on Home."""
    vid = _vehicle_of(conn, args)
    if _bool(args, "reset", False):
        widgets.reset(conn, vid)
        _changed()
        return Result({"ok": True, "reset": True}, f"vehicle={vid} home widgets reset")
    items = args.get("widgets")
    if not isinstance(items, list) or not items or len(items) > 100:
        raise ToolError("'widgets' must be a list of {key, size?, on?, options?} (or give reset: true).")
    current = {w.key: w for w in widgets.layout(conn, vid)}
    order: list[str] = []
    sizes: dict[str, str] = {}
    shown: set[str] = set()
    options: dict[str, dict[str, str]] = {}
    for item in items:
        if not isinstance(item, dict) or set(item) - {"key", "size", "on", "options"}:
            raise ToolError("Every widget is an object with key, and optionally size, on, options.")
        key = item.get("key")
        if _moved_key(key):
            continue
        if key not in current:
            raise ToolError(f"Unknown widget '{key}'. Use the keys from list_home_widgets.")
        if key in order:
            raise ToolError(f"Widget '{key}' is listed twice.")
        base = current[key]
        order.append(key)
        size = item.get("size", base.size)
        if size not in ("s", "m"):
            raise ToolError("'size' must be s (half row) or m (full row).")
        sizes[key] = size
        on = item.get("on", base.on)
        if not isinstance(on, bool):
            raise ToolError("'on' must be true or false.")
        if on:
            shown.add(key)
        asked = item.get("options", {})
        if not isinstance(asked, dict):
            raise ToolError("'options' must be an object.")
        known = dict(base.options)
        chosen: dict[str, str] = {}
        for name, value in asked.items():
            if name not in known:
                raise ToolError(f"Widget '{key}' has no option '{name}'. It has: {', '.join(known) or 'none'}.")
            if not widgets._valid(value, known[name]) and not (not known[name] and value == "auto"):
                raise ToolError(f"Option '{name}' of '{key}': one of {', '.join(known[name]) or 'a list of keys'}.")
            chosen[name] = str(value)
        options[key] = chosen
    widgets.save(conn, vid, order, sizes, shown, options)
    _changed()
    return Result({"ok": True, "widgets": [_widget(w) for w in widgets.layout(conn, vid)]}, f"vehicle={vid} home widgets={','.join(order)}")


# ------------------------------------------------------------------ navigation


def t_get_navigation(conn, args):
    vid = _vehicle_of(conn, args)
    order = navigation.order(conn, vid)
    rows = [{"page": k, "icon": i, "in_bar": n < navigation.MAX_SLOTS} for n, (k, i) in enumerate(order)]
    return {
        "vehicle": vid,
        "bar_places": navigation.MAX_SLOTS,
        "pages": rows,
        "icons": sorted(icons.PICKER_ICONS),
        "note": "Home and More are fixed. The first pages are the bar, the rest is in More.",
    }


def t_set_navigation(conn, args):
    vid = _vehicle_of(conn, args)
    if _bool(args, "reset", False):
        navigation.reset(conn, vid)
        _changed()
        return Result({"ok": True, "reset": True}, f"vehicle={vid} navigation reset")
    pages = args.get("pages")
    if not isinstance(pages, list) or not pages or len(pages) > 60:
        raise ToolError("'pages' must be a list of {page, icon?} in the order wanted (or give reset: true).")
    known = dict(navigation.order(conn, vid))
    pairs: list[tuple[str, str]] = []
    for item in pages:
        if not isinstance(item, dict) or set(item) - {"page", "icon"}:
            raise ToolError("Every page is an object with page, and optionally icon.")
        page = item.get("page")
        if page not in known:
            raise ToolError(f"Unknown page '{page}'. Use the pages from get_navigation.")
        if any(page == p for p, _i in pairs):
            raise ToolError(f"Page '{page}' is listed twice.")
        icon = item.get("icon", known[page])
        if icon not in icons.ICONS:
            raise ToolError(f"Unknown icon '{icon}'. Use one from get_navigation.")
        pairs.append((page, icon))
    listed = {p for p, _i in pairs}
    pairs += [
        (k, i) for k, i in navigation.order(conn, vid) if k not in listed
    ]  # a page left out keeps its place after the listed ones (its icon too)
    navigation.save_order(conn, pairs, vid)
    _changed()
    return Result(
        {"ok": True, "pages": [{"page": k, "icon": i} for k, i in navigation.order(conn, vid)]},
        f"vehicle={vid} navigation={','.join(p for p, _i in pairs)}",
    )


# ------------------------------------------------------------------ notifications per car


def _user_ids(conn: sqlite3.Connection) -> list[int]:
    return [r["id"] for r in conn.execute("SELECT id FROM users ORDER BY id")]


def t_get_notification_settings(conn, args):
    """What each person is told about, per car. By user id only - no names, no addresses of the messaging service."""
    only = _vehicle_of(conn, args) if args.get("vehicle") else None
    out = []
    for uid in _user_ids(conn):
        m = notify.matrix(conn, uid)
        out.append(
            {
                "user_id": uid,
                "events_for_new_cars": sorted(m["default"]),
                "general": sorted(m["general"]),
                "hour": m["hour"],
                "cars": [
                    {
                        "vehicle": c["id"],
                        "name": c["name"],
                        "events": sorted(c["events"]),
                        "offered": sorted(c["offered"]),
                        "lead_days": c["lead"],
                    }
                    for c in m["cars"]
                    if only is None or c["id"] == only
                ],
            }
        )
    return {"events": list(notify.EVENTS), "lead_choices": list(notify.LEAD_CHOICES), "users": out}


class _Form(dict):
    """The form ``notify.save_matrix`` reads: scalars by key, lists through ``getlist``."""

    def getlist(self, key):
        value = super().get(key, [])
        return list(value) if isinstance(value, list) else [value]


def t_set_notification_events(conn, args):
    """What ONE person is told about for ONE car (and how many days before a date or job the first message comes). Other cars and settings stay as they are."""
    vid = _vehicle_of(conn, args)
    uid = _int(args, "user_id", 0, 0, 10**9)
    if uid not in _user_ids(conn):
        raise ToolError("Unknown user_id. Use an id from get_notification_settings.")
    wanted = args.get("events")
    if not isinstance(wanted, list) or any(e not in notify.EVENTS for e in wanted):
        raise ToolError(f"'events' must be a list of: {', '.join(notify.EVENTS)}.")
    lead = args.get("lead_days")
    if lead is not None and lead not in notify.LEAD_CHOICES:
        raise ToolError(f"'lead_days' must be one of: {', '.join(map(str, notify.LEAD_CHOICES))}.")
    m = notify.matrix(conn, uid)
    form = _Form({"ev_new": sorted(m["default"]), "gen": sorted(m["general"])})
    for c in m["cars"]:
        form[f"ev_{c['id']}"] = sorted(c["events"])
    if str(vid) not in {str(c["id"]) for c in m["cars"]}:
        raise ToolError("This vehicle is archived: its notifications cannot be changed.")
    form[f"ev_{vid}"] = sorted(set(wanted))
    if lead is not None:
        form[f"lead_{vid}"] = str(lead)
    notify.save_matrix(conn, uid, form)
    _changed()
    return Result({"ok": True}, f"vehicle={vid} user_id={uid} notify events={','.join(sorted(set(wanted)))}")


# ------------------------------------------------------------------ reminders, appointments, plans


def _due(info) -> dict:
    return {"status": info.status, "days_left": info.days_left, "km_left": info.km_left}


def _plan_view(plan: dict) -> dict:
    keys = ("steps", "current", "on", "range_km", "range_now", "low", "next", "last", "ask", "choices", "max_steps", "editable")
    return {k: plan[k] for k in keys if k in plan}


def t_list_reminders(conn, args):
    """Open appointments, the reminders of the running integrations (by kilometres or refuels) and the plans, with where each stands."""
    vid = _vehicle_of(conn, args)
    appts = []
    for r in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? AND done = 0 ORDER BY due_date", (vid,)):
        try:
            due = _due(summary.appointment_due(r))
        except ValueError:
            due = {}
        appts.append(
            {"id": r["id"], "kind": r["kind"], "title": r["title"], "due_date": r["due_date"], "repeat_unit": r["repeat_unit"], **due}
        )
    rems, plans = [], []
    for s in reminders.status(conn, vid):
        base = {k: s.get(k) for k in ("addon_id", "id", "title", "mode", "every", "left", "due", "text_due")}
        (plans if s.get("plan") else rems).append({**base, **({"plan": _plan_view(s["plan"])} if s.get("plan") else {})})
    return {"appointments": appts, "reminders": rems, "plans": plans}


def t_list_workshop_jobs(conn, args):
    """The jobs of the workshop (maintenance plan) with when each is due."""
    vid = _vehicle_of(conn, args)
    odo = summary.current_odometer(conn, vid)
    out = []
    for t in conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? ORDER BY title COLLATE NOCASE", (vid,)).fetchall():
        info = summary.task_due(conn, vid, t, odo)
        out.append(
            {
                "id": t["id"],
                "title": t["title"],
                "interval_km": t["interval_km"],
                "interval_months": t["interval_months"],
                "last_date": t["last_date"],
                "last_km": t["last_km"],
                "muted": bool(t["muted"]),
                **_due(info),
            }
        )
    return {"odometer_km": odo, "jobs": out}


def t_mark_job_done(conn, args):
    """Done now: date and odometer become the last completion AND the service book gets its line - exactly like the check mark in the app."""
    vid = _vehicle_of(conn, args)
    task_id = _int(args, "id", 0, 0, 10**12)
    km = None
    if "km" in args and args["km"] is not None:
        km = _int(args, "km", 0, 0, 9_999_999)
    if not summary.mark_task_done(conn, vid, task_id, km):
        raise ToolError("No such job for this vehicle. Use an id from list_workshop_jobs.")
    _changed()
    return Result({"ok": True, "id": task_id}, f"vehicle={vid} job id={task_id} done (service book line written)")


def t_create_appointment(conn, args):
    out = core.t_add_entry(conn, {"vehicle": args.get("vehicle"), "kind": "appointments", "values": args.get("values")})
    return Result(out, f"vehicle={args.get('vehicle')} appointment new_id={out['id']}")


def t_update_appointment(conn, args):
    out = core.t_update_entry(
        conn, {"vehicle": args.get("vehicle"), "kind": "appointments", "id": args.get("id"), "values": args.get("values")}
    )
    return Result(out, f"vehicle={args.get('vehicle')} appointment id={out['id']}")


def t_mark_appointment_done(conn, args):
    """The check mark: done now. One that repeats makes the next one (the app's own hook after a save)."""
    vid = _vehicle_of(conn, args)
    row_id = _int(args, "id", 0, 0, 10**12)
    if conn.execute("SELECT 1 FROM appointments WHERE id = ? AND vehicle_id = ?", (row_id, vid)).fetchone() is None:
        raise ToolError("No such appointment for this vehicle.")
    entities.update(conn, entities.APPOINTMENTS, vid, row_id, {"done": 1})
    _changed()
    return Result({"ok": True, "id": row_id}, f"vehicle={vid} appointment id={row_id} done")


def t_mark_reminder_done(conn, args):
    vid = _vehicle_of(conn, args)
    plugin, rule = _text(args, "plugin"), _text(args, "reminder")
    if not reminders.done(conn, vid, plugin, rule):
        raise ToolError("No such reminder for this vehicle. Use plugin and reminder from list_reminders.")
    _changed()
    return Result({"ok": True}, f"vehicle={vid} plugin={plugin} reminder={rule} done")


def t_set_plan(conn, args):
    """Make or change a plan you make yourself (stops of the round, the things to add, on/off, the range it shows under)."""
    vid = _vehicle_of(conn, args)
    plugin, rule = _text(args, "plugin"), _text(args, "reminder")
    choices = args.get("choices")
    if choices is not None and (
        not isinstance(choices, list)
        or len(choices) > 4
        or any(not isinstance(c, dict) or set(c) - {"name", "amount", "unit"} for c in choices)
    ):
        raise ToolError("'choices' must be a list of up to 4 {name, amount, unit}.")
    stops = args.get("stops")
    if stops is not None and (not isinstance(stops, list) or any(not isinstance(x, int) or isinstance(x, bool) for x in stops)):
        raise ToolError("'stops' must be a list of whole numbers (0 = a plain refuel, 1... = that thing to add).")
    on = args.get("on")
    if on is not None and not isinstance(on, bool):
        raise ToolError("'on' must be true or false.")
    range_km = args.get("range_km")
    if range_km is not None and (not isinstance(range_km, int | float) or isinstance(range_km, bool) or not 0 <= range_km <= 5000):
        raise ToolError("'range_km' must be a number from 0 to 5000.")
    if all(v is None for v in (choices, stops, on, range_km)):
        raise ToolError("Give at least one of choices, stops, on, range_km.")
    if not reminders.plan_save(conn, vid, plugin, rule, stops=stops, choices=choices, on=on, range_km=range_km):
        raise ToolError("No such plan for this vehicle (only a plan you make yourself can be changed). Use list_reminders.")
    _changed()
    return Result({"ok": True}, f"vehicle={vid} plugin={plugin} plan={rule} saved")


def t_plan_step(conn, args):
    """Answer *was it added?*, move a plan one step on, or choose the step for the next refuel."""
    vid = _vehicle_of(conn, args)
    plugin, rule = _text(args, "plugin"), _text(args, "reminder")
    action = args.get("action")
    if action in ("added", "not_added"):
        ok = reminders.plan_answer(conn, vid, plugin, rule, action == "added")
    elif action == "advance":
        ok = reminders.plan_set(conn, vid, plugin, rule, advance=True)
    elif action == "set_step":
        ok = reminders.plan_set(conn, vid, plugin, rule, step=_int(args, "step", 0, 0, 100))
    else:
        raise ToolError("'action' must be added, not_added, advance or set_step.")
    if not ok:
        raise ToolError("No such plan for this vehicle. Use list_reminders.")
    _changed()
    return Result({"ok": True}, f"vehicle={vid} plugin={plugin} plan={rule} {action}")


# ------------------------------------------------------------------ odometer


def t_get_odometer(conn, args):
    vid = _vehicle_of(conn, args)
    readings = summary.odometer_readings(conn, vid, _int(args, "limit", 30, 1, MAX_ROWS))
    return {
        "odometer_km": summary.current_odometer(conn, vid),
        "reported_by_car": bool(summary.odometer_from_car(conn, vid)),
        "readings": readings,
        "note": "Newest first, in kilometres. 'odd' marks a reading that does not fit the ones around it (lower or higher).",
    }


def t_add_odometer_reading(conn, args):
    """A reading, with the same checks as the quick entry: 0 < km < 10 million; below the last reading or far above it only with confirm: true."""
    vid = _vehicle_of(conn, args)
    km = _int(args, "km", -1, -1, 10**9)
    if not 0 < km < 10_000_000:
        raise ToolError("'km' must be a whole number of kilometres between 1 and 9999999.")
    when = None
    if args.get("date"):
        try:
            when = entities.parse_date(str(args["date"]), "f.date")
        except entities.FormError:
            raise ToolError("'date' must be YYYY-MM-DD.") from None
    confirmed = _bool(args, "confirm", False)
    last = summary.current_odometer(conn, vid)
    why = "" if last is None else ("lower" if km < last else ("high" if km > last + summary.MAX_JUMP_KM else ""))
    if why and not confirmed:
        raise ToolError(
            f"{km} km is {'below the last reading' if why == 'lower' else 'far above the last reading'} ({last} km): the odometer never runs "
            "backwards by a slip. If it is right, send it again with confirm: true."
        )
    summary.add_odometer(conn, vid, km, when)
    _changed()
    return Result({"ok": True, "odometer_km": km}, f"vehicle={vid} odometer reading" + (f" date={when}" if when else ""))


# ------------------------------------------------------------------ fuel and charging


def t_list_fuel_entries(conn, args):
    """Fill-ups and charges (newest first). fuel_kind: main (the first energy, for an electric car the charges) or second (the second energy of a plug-in)."""
    vid = _vehicle_of(conn, args)
    where, params = ["vehicle_id = ?"], [vid]
    if args.get("fuel_kind") is not None:
        if args["fuel_kind"] not in ("main", "second"):
            raise ToolError("'fuel_kind' must be main or second.")
        where.append("COALESCE(fuel_kind, 'main') = ?")
        params.append(args["fuel_kind"])
    limit, offset = _int(args, "limit", 25, 1, MAX_ROWS), _int(args, "offset", 0, 0, 10**7)
    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) FROM fuel WHERE {clause}", params).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM fuel WHERE {clause} ORDER BY date DESC, COALESCE(odometer_km, 0) DESC, id DESC LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    return {
        "total": total,
        "offset": offset,
        "rows": [_clean(r) for r in rows],
        "units": "litres (kWh for electricity), km, money as a plain number",
    }


def t_add_fuel_entry(conn, args):
    """A fill-up or a charge: the same fields, checks and base units as the page. A car with one energy always books on the first."""
    vid = _vehicle_of(conn, args)
    vehicle = _row(conn, vid)
    values = dict(_values(args))
    if args.get("fuel_kind") is not None:
        values["fuel_kind"] = args["fuel_kind"]
    if not vehicle["fuel2_type"]:
        values["fuel_kind"] = "main"
    entity = entities.FUEL
    unknown = sorted(set(values) - {f.name for f in entity.fields})
    if unknown:
        raise ToolError(f"Unknown field: {', '.join(unknown)}. Fields: {', '.join(f.name for f in entity.fields)}.")
    new_id = entities.insert(conn, entity, vid, _checked(entity, _form_of(entity, None, values)))
    _changed()
    return Result({"ok": True, "id": new_id}, f"vehicle={vid} fuel entry new_id={new_id} fields={','.join(sorted(values))}")


# ------------------------------------------------------------------ the connection map


def _map_of(conn: sqlite3.Connection, vid: int) -> dict:
    holders = claims.owners(conn, vid)
    seen = {
        r["addon_id"]: (r["last_seen"], r["hits"])
        for r in conn.execute(
            "SELECT addon_id, MAX(last_seen) AS last_seen, SUM(hits) AS hits FROM plugin_usage WHERE vehicle_id = ? GROUP BY addon_id",
            (vid,),
        )
    }
    plugins = []
    for a in addons.list_for(conn, vid):
        mine = claims.held_by(conn, vid, a["id"])
        last, hits = seen.get(a["addon_id"], (None, 0))
        plugins.append(
            {
                "plugin": a["addon_id"],
                "name": a["m"].get("name"),
                "kind": a["kind"],
                "active": bool(a["active"]),
                "has_connection_token": bool(
                    conn.execute("SELECT token_id FROM vehicle_addons WHERE id = ?", (a["id"],)).fetchone()["token_id"]
                ),
                "claims": mine,
                "declared_claims": list(a["m"].get("claims") or []),
                "blocked": claims.conflicts(conn, vid, a["id"], mine),
                "last_seen": last,
                "api_calls_seen": hits or 0,
            }
        )
    live = {
        r["key"]: r["updated"]
        for r in conn.execute(
            "SELECT key, updated FROM live WHERE vehicle_id = ? AND key <> ? ORDER BY key LIMIT 300", (vid, tripnames.LOG_KEY)
        )
    }
    return {
        "vehicle": vid,
        "plugins": plugins,
        "holders": {
            f: {"plugin": next((p["plugin"] for p in plugins if p["name"] == w["name"]), w["name"]), "name": w["name"]}
            for f, w in sorted(holders.items())
        },
        "live_fields_updated": live,
    }


def t_get_connection_map(conn, args):
    """Which plugin fills which interface of each car (claims), what is blocked, when each plugin was last seen at the Plugin API, and when each live value was updated."""
    if args.get("vehicle"):
        return {"vehicles": [_map_of(conn, _vehicle_of(conn, args))]}
    return {
        "vehicles": [
            _map_of(conn, r["id"]) for r in conn.execute("SELECT id FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE")
        ]
    }


# ------------------------------------------------------------------ the car: staged in two steps


def _purge() -> None:
    now = time.time()
    for token in [t for t, s in _staged.items() if s["until"] < now]:
        del _staged[token]
    while len(_staged) > MAX_STAGED:
        del _staged[min(_staged, key=lambda t: _staged[t]["until"])]


def _fingerprint(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def _button(addon: dict, bid: str) -> dict:
    button = next((b for b in addon["m"].get("buttons", []) if b.get("id") == bid and b.get("command") and b.get("action")), None)
    if button is None:
        raise ToolError(
            "This plugin has no button with a command of that id. Only buttons that send a standard command (lock, unlock, ...) can be used."
        )
    return button


def t_list_car_commands(conn, args):
    """The buttons of the plugins of a vehicle that send a standard command to the car - the ones car_command can prepare."""
    vid = _vehicle_of(conn, args)
    out = []
    for a in addons.list_for(conn, vid):
        live = any(b.get("command") == "connect" for b in a["m"].get("buttons", []))
        apart = addons.SESSION | ({"scan", "scan_unit", "clear_faults"} if live else set())
        for b in a["m"].get("buttons", []):
            if b.get("command") and b.get("action") and b["command"] not in apart:  # (the live connection is for a person at the page)
                out.append(
                    {
                        "plugin": a["addon_id"],
                        "active": bool(a["active"]),
                        "button": b["id"],
                        "label": b.get("label"),
                        "command": b["command"],
                        "asks_first": bool(b.get("dangerous")),
                        "needs_unit": bool(b.get("per_unit")),
                        "available_now": bool(b.get("shown", True)),
                    }
                )
    return {"commands": out, "note": "Nothing is sent by this list. Use car_command (two steps) to send one."}


def t_car_command(conn, args):
    """Step 1 (no confirm): says what would be sent and gives a one-time token (5 minutes). Step 2 (confirm: true + token): sends it."""
    vid = _vehicle_of(conn, args)
    addon = _addon(conn, vid, args.get("plugin"))
    button = _button(addon, _text(args, "button", 60))
    command = button["command"]
    if command in addons.SESSION:
        raise ToolError("This command belongs to the live connection of the Diagnosis page: only a person presses it there.")
    if command in ("scan", "clear_faults", "scan_unit") and any(b.get("command") == "connect" for b in addon["m"].get("buttons", [])):
        raise ToolError("This plugin reads and clears inside the live connection of the Diagnosis page: a person does it there.")
    if not addon["active"] or not pluginsvc.approved(addon):
        raise ToolError("This plugin is switched off or its service is not approved: nothing can be sent to the car.")
    if button.get("shown", True) is False:
        raise ToolError("This button is not available right now (its condition does not hold).")
    unit, target = None, None
    if button.get("per_unit"):
        unit = _text(args, "unit", 16)
        if command == "scan_unit":
            got = scans.read(conn, vid, 1)
            if not scans.UNIT_ID.fullmatch(unit) or not any(u["id"] == unit for u in (got[0]["units"] if got else ())):
                raise ToolError("This control unit is not in the newest scan. Use get_scan_status.")
            target = {"id": unit, "n": 0}
        else:
            target = scans.unit_view(conn, vid, unit, "en") if scans.UNIT_ID.fullmatch(unit) else None
            if target is None:
                raise ToolError(
                    "This control unit is not in the newest scan or has no fault codes: there is nothing to clear that was seen."
                )
    elif args.get("unit"):
        raise ToolError("This command takes no unit.")
    if command in ("scan", "scan_unit", "clear_faults") and status.ignition(status.rows(conn, vid)) is False:
        raise ToolError("The ignition is off: the car does not answer a diagnosis now.")
    print_ = _fingerprint(vid, addon["addon_id"], button["id"], command, unit, target["n"] if target else None)
    key_id = core.current_key_id()
    _purge()
    if not _bool(args, "confirm", False):
        token = secrets.token_urlsafe(18)
        _staged[token] = {"key": key_id, "fp": print_, "until": time.time() + STAGE_SECONDS}
        what = f"send the command '{command}' to the car" + (
            f" (control unit {target['id']}: clear {target['n']} fault code(s); only while the car is standing - tell the person, the app does not check it)"
            if command == "clear_faults"
            else ""
        )
        return Result(
            {
                "staged": True,
                "would_do": f"Nothing was sent. Confirming would {what}, through the plugin '{addon['addon_id']}'.",
                "confirm_token": token,
                "valid_seconds": STAGE_SECONDS,
                "next": "Ask the person. If they agree, call car_command again with the same arguments, confirm: true and confirm_token.",
            },
            f"vehicle={vid} plugin={addon['addon_id']} button={button['id']} command={command} STAGED (nothing sent)",
        )
    token = args.get("confirm_token")
    stage = _staged.pop(token, None) if isinstance(token, str) else None  # one use, whatever follows
    if stage is None or stage["until"] < time.time():
        raise ToolError("The confirmation token is unknown, used or expired. Start again without confirm to get a new one.")
    if stage["key"] != key_id or stage["fp"] != print_:
        raise ToolError("The token belongs to another key or another command. Nothing was sent; start again without confirm.")
    from . import addons_web

    now = time.monotonic()
    recent = [t for t in addons_web._command_times.get(vid, []) if now - t < addons_web.COMMAND_WINDOW]
    if len(recent) >= addons_web.COMMAND_LIMIT:
        raise ToolError("Too many commands for this car in a minute. Wait a little.")
    addons_web._command_times[vid] = [*recent, now]
    payload: dict = {"vehicle": vid, "button": button["id"], "language": config.language(), "command": command}
    if target:
        payload["unit"] = target["id"]
        if command == "clear_faults":
            payload["expect"] = target["n"]
    if button.get("mode"):
        payload["mode"] = button["mode"]
    from . import scanlog

    context = scanlog.context(conn, vid) if command in ("scan", "scan_unit", "clear_faults") else {}
    defer(_send, vid, addon["id"], addon["addon_id"], button, command, payload, target, context)
    return Result(
        {
            "ok": True,
            "sent": "queued",
            "note": "The command is sent as soon as this call is stored. The outcome stands in the log of the plugin (get_logs).",
        },
        f"vehicle={vid} plugin={addon['addon_id']} button={button['id']} command={command} CONFIRMED",
    )


def _send(vid: int, pk: int, addon_id: str, button: dict, command: str, payload: dict, target: dict | None, context: dict) -> None:
    """After the storing: the call to the plugin's service (it may call the app back - so not inside the transaction), the trail and the Diagnosis request."""
    from datetime import UTC, datetime

    from . import scanlog

    pressed = datetime.now(UTC)
    wiped = [target["id"]] if command == "clear_faults" and target else []
    with db.tx() as conn:
        before_ask = scans.mark(conn, vid)  # (a report may arrive while the plugin still answers)
        noted = scans.note_clearing(conn, vid, wiped, pressed) if wiped else {}
    try:
        ok, message = pluginsvc.call(pk, button["action"], payload, vid, "mcp", timeout=float(button.get("timeout", 10.0)))
    except Exception as exc:  # the service is not reachable
        ok, message = False, type(exc).__name__
    with db.tx() as conn:
        if wiped and not ok:
            scans.forget_clearing(conn, vid, wiped, noted)
        if command in ("scan", "scan_unit", "clear_faults"):
            kind = {"clear_faults": "clear", "scan_unit": "unit"}.get(command) or ("quick" if button.get("mode") == "quick" else "full")
            rid = scanlog.request(conn, vid, kind, "mcp", context, ok, "" if ok else core.redact(message, 120), pressed)
            if ok:
                scans.ask(conn, vid, "clear" if command == "clear_faults" else "scan", pressed, rid, before_ask)
                if scans.answered(conn, vid, scans.asked(conn, vid)):
                    scanlog.finish(conn, vid, rid, "done", again=True)
        shown = f"{command} ({target['id']})" if target else command
        connectors.app_log(
            conn,
            vid,
            addon_id,
            "warn" if button.get("dangerous") or not ok else "info",
            "app",
            f"command {shown} by MCP access: {'sent' if ok else 'failed - ' + core.redact(message, 120)}",
            mirror=f"command {shown}: {'sent' if ok else 'failed'}",
        )
    events.changed()


# ------------------------------------------------------------------ the list

_WIDGET_ITEM = {
    "type": "object",
    "properties": {
        "key": {"type": "string"},
        "size": {"type": "string", "description": "s (half a row) or m (the full row)"},
        "on": {"type": "boolean"},
        "options": {
            "type": "object",
            "description": 'Options by name, for example {"detail": "simple"} (simple, normal, detailed) - see list_home_widgets.',
        },
    },
    "required": ["key"],
    "additionalProperties": False,
}
_NAV_ITEM = {
    "type": "object",
    "properties": {"page": {"type": "string"}, "icon": {"type": "string"}},
    "required": ["page"],
    "additionalProperties": False,
}
_APPT_VALUES = {
    "type": "object",
    "description": "kind (inspection, ...), title, due_date (YYYY-MM-DD or YYYY-MM), repeat_unit / repeat_every / repeat_until, notes, done.",
}
_REMINDER = {"type": "string", "description": "The reminder or plan: its id from list_reminders."}

TOOLS: tuple[tuple[str, str, dict, bool, object], ...] = (
    _tool(
        "list_home_widgets",
        "The Home widgets of a vehicle in display order: key, size (s / m), shown or hidden, and their options (for example the detail level) with the choices.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_list_home_widgets,
    ),
    _tool(
        "get_home_widget",
        "One Home widget of a vehicle with its options and choices.",
        {"vehicle": _VEHICLE, "widget": {"type": "string", "description": "its key from list_home_widgets"}},
        ("vehicle", "widget"),
        False,
        t_get_home_widget,
    ),
    _tool(
        "set_home_widgets",
        "Arrange the Home widgets of ONE vehicle (needs write access): order, size, visibility and options such as the detail level - the same as the editor on Home. "
        "The widgets you list take the places the listed ones had, in the order given; the others keep theirs. Or reset: true for the standard arrangement.",
        {"vehicle": _VEHICLE, "widgets": {"type": "array", "items": _WIDGET_ITEM}, "reset": {"type": "boolean"}},
        ("vehicle",),
        True,
        t_set_home_widgets,
    ),
    _tool(
        "get_navigation",
        "The pages of a vehicle in the bar and in More, with their icons, and the icons offered. Home and More are fixed.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_get_navigation,
    ),
    _tool(
        "set_navigation",
        "Order the pages of a vehicle's navigation bar (needs write access): the first four listed are the bar, the rest is in More; pages you leave out follow at "
        "the end. Or reset: true.",
        {"vehicle": _VEHICLE, "pages": {"type": "array", "items": _NAV_ITEM}, "reset": {"type": "boolean"}},
        ("vehicle",),
        True,
        t_set_navigation,
    ),
    _tool(
        "get_notification_settings",
        "What each person (by user id, no names, no addresses) is told about per car, what each car offers, the days before a date the first message comes, and the hour.",
        {"vehicle": _VEHICLE},
        (),
        False,
        t_get_notification_settings,
    ),
    _tool(
        "set_notification_events",
        "Set what one person is told about for ONE car (needs write access) - the per-car part only; the person's login, messaging service and settings for other cars are not touched.",
        {
            "vehicle": _VEHICLE,
            "user_id": {"type": "integer"},
            "events": {"type": "array", "items": {"type": "string"}, "description": "the events wanted (see get_notification_settings)"},
            "lead_days": {"type": "integer", "description": "1, 3, 7, 14 or 30 days before a date or job is due (optional)"},
        },
        ("vehicle", "user_id", "events"),
        True,
        t_set_notification_events,
    ),
    _tool(
        "list_reminders",
        "Open appointments, the reminders of the running integrations (by kilometres or refuels) and the plans of a vehicle, with where each stands (due, left).",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_list_reminders,
    ),
    _tool(
        "create_appointment",
        "Create an appointment (needs write access): the same checks as the page. Values: kind, title, due_date (required), repeat_unit / repeat_every / repeat_until, notes.",
        {"vehicle": _VEHICLE, "values": _APPT_VALUES},
        ("vehicle", "values"),
        True,
        t_create_appointment,
    ),
    _tool(
        "update_appointment",
        "Change an appointment (needs write access): only the given values change.",
        {"vehicle": _VEHICLE, "id": {"type": "integer"}, "values": _APPT_VALUES},
        ("vehicle", "id", "values"),
        True,
        t_update_appointment,
    ),
    _tool(
        "mark_appointment_done",
        "The check mark on an appointment (needs write access). One that repeats makes the next one.",
        {"vehicle": _VEHICLE, "id": {"type": "integer"}},
        ("vehicle", "id"),
        True,
        t_mark_appointment_done,
    ),
    _tool(
        "mark_reminder_done",
        "A reminder of an integration was acted on (needs write access): its count starts again from today. For a plan that asks, it is the answer yes.",
        {"vehicle": _VEHICLE, "plugin": _PLUGIN, "reminder": _REMINDER},
        ("vehicle", "plugin", "reminder"),
        True,
        t_mark_reminder_done,
    ),
    _tool(
        "set_plan",
        "Make or change a plan you make yourself (needs write access): stops of the round (0 = plain refuel, 1... = that thing to add), up to four things to add "
        "(name, amount, unit), on / off, the range in km it shows under. Only the parts you give change.",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "reminder": _REMINDER,
            "stops": {"type": "array", "items": {"type": "integer"}},
            "choices": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}, "amount": {"type": "string"}, "unit": {"type": "string"}},
                    "additionalProperties": False,
                },
            },
            "on": {"type": "boolean"},
            "range_km": {"type": "number"},
        },
        ("vehicle", "plugin", "reminder"),
        True,
        t_set_plan,
    ),
    _tool(
        "plan_step",
        "Answer a plan (needs write access): added / not_added (was it added?), advance (one refuel on), or set_step (the step for the next refuel).",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "reminder": _REMINDER,
            "action": {"type": "string", "description": "added, not_added, advance or set_step"},
            "step": {"type": "integer", "description": "for set_step: the number of the step, from 0"},
        },
        ("vehicle", "plugin", "reminder", "action"),
        True,
        t_plan_step,
    ),
    _tool(
        "list_workshop_jobs",
        "The jobs of the workshop (maintenance plan) of a vehicle: interval, when last done, and when each is due.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_list_workshop_jobs,
    ),
    _tool(
        "mark_job_done",
        "A job of the workshop is done now (needs write access): date and odometer become its last completion and the service book gets a line for it, exactly as "
        "the check mark in the app does. 'km' (optional, kilometres) replaces the odometer.",
        {"vehicle": _VEHICLE, "id": {"type": "integer"}, "km": {"type": "integer"}},
        ("vehicle", "id"),
        True,
        t_mark_job_done,
    ),
    _tool(
        "get_odometer",
        "The odometer of a vehicle: the current value and the readings, newest first, with those that do not fit the others marked.",
        {"vehicle": _VEHICLE, "limit": {"type": "integer", "description": "1-100, default 30"}},
        ("vehicle",),
        False,
        t_get_odometer,
    ),
    _tool(
        "add_odometer_reading",
        "Add an odometer reading in kilometres (needs write access). A value below the last reading or far above it is refused unless confirm is true.",
        {
            "vehicle": _VEHICLE,
            "km": {"type": "integer"},
            "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
            "confirm": {"type": "boolean"},
        },
        ("vehicle", "km"),
        True,
        t_add_odometer_reading,
    ),
    _tool(
        "list_fuel_entries",
        "Fill-ups and charges of a vehicle (paged, newest first). fuel_kind main or second picks the energy of a car with two.",
        {
            "vehicle": _VEHICLE,
            "fuel_kind": {"type": "string", "description": "main or second"},
            "limit": {"type": "integer", "description": "1-100, default 25"},
            "offset": {"type": "integer"},
        },
        ("vehicle",),
        False,
        t_list_fuel_entries,
    ),
    _tool(
        "add_fuel_entry",
        "Add a fill-up or a charge (needs write access): date (required), odometer_km, amount (litres / kWh), price_per_unit, price_total, full_tank, station, notes. "
        "Same checks as the page; amounts in base units.",
        {"vehicle": _VEHICLE, "values": {"type": "object"}, "fuel_kind": {"type": "string", "description": "main (default) or second"}},
        ("vehicle", "values"),
        True,
        t_add_fuel_entry,
    ),
    _tool(
        "get_connection_map",
        "Which plugin fills which interface of each vehicle (claims), what is blocked because another plugin holds it, when each plugin was last seen at the Plugin API, "
        "and when each live value was last updated. No tokens.",
        {"vehicle": _VEHICLE},
        (),
        False,
        t_get_connection_map,
    ),
    _tool(
        "list_car_commands",
        "The buttons of a vehicle's plugins that send a command to the car (lock, unlock, climate, clear fault codes ...), whether they ask first and whether they need a control unit. Sends nothing.",
        {"vehicle": _VEHICLE},
        ("vehicle",),
        False,
        t_list_car_commands,
    ),
    _tool(
        "car_command",
        "A command towards the CAR (lock, unlock, climate, charging, flash, honk, clear fault codes ...) through a button of a plugin - always in two steps (needs write "
        "access). Without confirm it only PREPARES: nothing is sent, you get what would happen and a one-time token valid for 5 minutes. Show it to the person; only "
        "after their yes call again with the same arguments, confirm: true and confirm_token. Clearing fault codes needs the control unit ('unit') from the newest scan.",
        {
            "vehicle": _VEHICLE,
            "plugin": _PLUGIN,
            "button": {
                "type": "string",
                "description": "the id of the button with a command (see get_plugin_settings / the plugin's buttons)",
            },
            "unit": {"type": "string", "description": "the control unit, for commands that need one (clear_faults, scan_unit)"},
            "confirm": {"type": "boolean"},
            "confirm_token": {"type": "string"},
        },
        ("vehicle", "plugin", "button"),
        True,
        t_car_command,
    ),
)
