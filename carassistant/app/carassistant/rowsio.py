"""The rows of a plugin (the settings of the type ``items``) as values to read: per row the raw value the plugin sent, the value after the conversion the
administrator wrote (one Jinja expression, ``transform.py``) and the unit.

A row with a Plugin API channel: the value is what the app stored for that channel (already converted at the intake), the unit is the channel's.
A row WITHOUT a channel ("Disconnected"): nothing goes into the Plugin API; the plugin sends the raw value for the row (``POST .../rows``, kept per plugin
in ``row_values``) or, as before, parks it as a free signal (``POST .../signals``) named exactly like the row id. A value of ``POST rows`` counts before a
free signal of the name; the same plugin sending that signal again takes it back (connectors_web._ingest_signals). The expression of such a row is kept with the other conversions of the plugin under ``row.<id>``; it runs when the value is READ
(the page *Raw data*, the settings row, ``GET /api/v1/vehicles/<id>/rows``). Without an expression the value is shown as it came. The unit of such a row is
the text of its field ``unit`` (a text field the package declares in its row fields)."""

from __future__ import annotations

import json
import logging
import math
import re
import sqlite3
from datetime import UTC, datetime

from . import connectors, items, transform

log = logging.getLogger(__name__)
PREFIX = "row."
MAX_ROW_VALUES = 300  # rows of one call of POST rows


def all_ids(manifest: dict, vals: dict | None) -> tuple[set[str], set[str]]:
    """``(the ids of the rows of the catalogue, the ids of the own rows)`` of a plugin with these stored settings."""
    catalogue: set[str] = set()
    own: set[str] = set()
    for setting in manifest.get("settings", []):
        if setting.get("type") != "items":
            continue
        catalogue |= {str(r["id"]) for r in setting.get("catalog", [])}
        for got in items.parse((vals or {}).get(setting["key"])).get(items.CUSTOM) or []:
            if isinstance(got, dict) and got.get("id") and got.get("kind") != items.HEADER:  # (a heading is no row)
                own.add(str(got["id"]))
    return catalogue, own


_told: dict[
    tuple[int, int, str], str
] = {}  # (car, plugin, name) -> the day the log said it last: ONE line a day per name, not one per post


def note_unassigned(conn: sqlite3.Connection, addon: dict, names: list[str]) -> None:
    """A plugin parked a free signal that no row of its own is connected to ('Disconnected'): said once a day in ITS log, so that it can be assigned to a
    row (there it can be seen, converted and tidied up) instead of lying around. Nothing is refused: the free signals stay what they were (docs/api.md)."""
    from datetime import date

    catalogue, own = all_ids(addon["m"], addon.get("vals"))
    today = date.today().isoformat()
    if len(_told) > 4000:  # a plugin that cycles through names must not make the list grow without end
        _told.clear()
    for name in sorted(set(names) - catalogue - own):
        if not items.ID.match(
            name
        ):  # a name that no row could ever have (a dot, longer than 32): nothing to tell, the free signal stays what it is
            continue
        mark = (addon["vehicle_id"], addon["id"], name)
        if _told.get(mark) == today:
            continue
        _told[mark] = today
        connectors.app_log(
            conn,
            addon["vehicle_id"],
            addon["addon_id"],
            "warn",
            "app",
            f"A value for '{name}' came in, but no row of this plugin is connected to it. Add a row with the channel 'Disconnected' and the name '{name}' "
            "to see it, convert it and keep it tidy. Free values without a row may not be accepted in a later API version.",
        )


def own_channels(manifest: dict, vals: dict | None) -> set[str]:
    """The official channels the own rows of a plugin with these stored settings are set to."""
    found: set[str] = set()
    for setting in manifest.get("settings", []):
        if setting.get("type") == "items" and setting.get("custom"):
            for got in items.parse((vals or {}).get(setting["key"])).get(items.CUSTOM) or []:
                if isinstance(got, dict) and (channel := channel_of(setting["custom"]["fields"], got)):
                    found.add(channel)
    return found


def forget_rules(conn: sqlite3.Connection, addon: dict, fields: set[str]) -> None:
    rules = transform.read(conn, addon["id"])
    left = {k: v for k, v in rules.items() if k not in fields and connectors.channel_parts(k)[0] not in fields}
    if left != rules:
        transform.save(conn, addon["id"], left)


def forget_signals(conn: sqlite3.Connection, addon: dict, gone: set[str]) -> None:
    """The raw values a plugin parked for rows that no longer exist go with them (a signal is only ever deleted when its name was a row of THIS plugin, no
    other plugin of the car has a row of that name and no other one sent it). Free signals that belong to no row are never touched."""
    from . import addons, forget

    if not gone:
        return
    conn.executemany(  # (the raw values sent for these rows are this plugin's alone: no other one can keep them)
        "DELETE FROM row_values WHERE vehicle_id = ? AND addon_id = ? AND row_id = ?",
        [(addon["vehicle_id"], addon["addon_id"], row_id) for row_id in gone],
    )
    _forget_points(conn, addon, gone)
    keep: set[str] = set()
    for other in addons.list_for(conn, addon["vehicle_id"]):
        if other["id"] != addon["id"]:
            catalogue, own = all_ids(other["m"], other.get("vals"))
            keep |= catalogue | own
    theirs = {  # what another plugin sent as a free signal is its own value and chart, whatever rows this one lists
        r["name"].removeprefix("signals.")
        for r in conn.execute(
            "SELECT name FROM signal_state WHERE vehicle_id = ? AND addon_id <> ? AND direction = 'set' AND name LIKE 'signals.%'",
            (addon["vehicle_id"], addon["addon_id"]),
        )
    }
    for name in gone - keep - theirs:
        # its chart, too; one named like an official channel only when nobody else sent it (a series names no sender; asked before the signal goes)
        if name not in connectors.KNOWN or forget.only_sender(conn, addon["vehicle_id"], addon["addon_id"], name):
            conn.execute("DELETE FROM series_samples WHERE vehicle_id = ? AND series = ?", (addon["vehicle_id"], name))
        conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (addon["vehicle_id"], name))
    connectors.drop_traces(conn, addon["vehicle_id"], addon["addon_id"], sorted(gone - keep))  # and what the app remembered of them
    where = (addon["vehicle_id"], addon["addon_id"])
    lines = conn.execute("SELECT name FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = 'settings'", where).fetchall()
    conn.executemany(  # (a display line of a row is named <setting>.<row>.<field>; split here: "_" is a wildcard of LIKE)
        "DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = 'settings' AND name = ?",
        [(*where, r["name"]) for r in lines if len(parts := r["name"].split(".")) >= 3 and parts[1] in gone],
    )
    rules = transform.read(conn, addon["id"])  # and the conversion of such a row
    left = {k: v for k, v in rules.items() if k not in {key_of(n) for n in gone}}
    if left != rules:
        transform.save(conn, addon["id"], left)


def sweep_rules(conn: sqlite3.Connection) -> int:
    """Once after an update (0.9.2 could put the conversion of a new row to a row of ANOTHER setting): the conversions under ``row.<id>`` that no row can use
    go - of a heading, of a row that has a channel, of a row that does not exist. Those of a row without channel stay, whatever they say."""
    from . import addons

    swept = 0
    for found in conn.execute("SELECT id, vehicle_id FROM vehicle_addons WHERE rules IS NOT NULL").fetchall():
        try:
            addon = addons.get(conn, found["vehicle_id"], found["id"])
            if addon is None or not any(f.get("type") == "items" for f in addon["m"].get("settings") or []):
                continue  # (without its description nobody knows what is a row: nothing is touched)
            free: set[str] = set()
            for setting in addon["m"]["settings"]:
                if setting.get("type") != "items":
                    continue
                free |= {str(r["id"]) for r in setting.get("catalog", [])}
                for got in items.parse((addon.get("vals") or {}).get(setting["key"])).get(items.CUSTOM) or []:
                    if (
                        isinstance(got, dict)
                        and got.get("id")
                        and got.get("kind") != items.HEADER
                        and not channel_of((setting.get("custom") or {}).get("fields", []), got)
                    ):
                        free.add(str(got["id"]))
            rules = transform.read(conn, addon["id"])
            left = {k: v for k, v in rules.items() if not k.startswith(PREFIX) or k[len(PREFIX) :] in free}
            transform.save(conn, addon["id"], left)  # (also drops a rule without a place)
            swept += len(rules) - len(left)
        except Exception:  # a damaged entry must never stop the start of the app: its conversions stay as they are
            log.warning("conversions of install %s could not be looked through", found["id"], exc_info=True)
    return swept


def key_of(row_id: str) -> str:
    """Where the conversion of a row without channel is kept."""
    return PREFIX + row_id


def _unit_of(channel: str) -> str:
    from .status import CHANNEL_SAMPLES

    unit = re.search(r'(?:^|\s)-?\d+(?:\.\d+)?\s+([^{}"]+)$', CHANNEL_SAMPLES.get(channel, ""))  # (a yes / no or an object has none)
    return unit[1] if unit else ""


def channel_of(spec: list[dict], got: dict) -> str:
    """The channel a row is set to by its ``interface`` field ("" while disconnected)."""
    return next((str(got.get(fd["key"]) or "") for fd in spec if fd["type"] == "interface" and got.get(fd["key"])), "")


def parked(addon: dict) -> set[str]:
    """The names whose free signal is the RAW value of one of the install's rows (catalogue or own): such a value never goes into a channel by its name,
    unless the row is connected to exactly that channel (*Disconnected* takes nothing from the Plugin API)."""
    catalogue, own = all_ids(addon["m"], addon.get("vals"))
    return (catalogue | own) - {row["id"] for row in rows(addon) if row["channel"] == row["id"]}


def rows(addon: dict) -> list[dict]:
    """``[{"id", "label", "channel", "unit_text"}]``: the rows of the plugin that are on (rows of the catalogue) and its own rows, in the order they stand."""
    out: list[dict] = []
    for setting in addon["m"].get("settings", []):
        if setting.get("type") != "items":
            continue
        value = items.parse((addon.get("vals") or {}).get(setting["key"]))
        for row in setting.get("catalog", []):
            got = value.get(row["id"])
            if isinstance(got, dict) and got.get("on") is True:
                channel = row.get("interface") or channel_of(row["fields"], got)
                out.append(
                    {"id": row["id"], "label": row.get("label") or row["id"], "channel": channel, "unit_text": str(got.get("unit") or "")}
                )
        custom = setting.get("custom")
        for got in value.get(items.CUSTOM) or [] if custom else []:
            if not isinstance(got, dict) or not got.get("id") or got.get("kind") == items.HEADER:
                continue
            label = str(got.get("label") or got["id"])
            out.append(
                {
                    "id": str(got["id"]),
                    "label": label,
                    "channel": channel_of(custom["fields"], got),
                    "unit_text": str(got.get("unit") or ""),
                }
            )
    return out


def _plain(value):
    """A number as a number, everything else as the text it is."""
    if isinstance(value, str):
        try:
            number = float(value.strip().replace(",", "."))
        except ValueError:
            return value
        if not math.isfinite(number):  # 'nan', 'inf': a text, not a number (and no JSON for them)
            return value
        return int(number) if number.is_integer() else number
    return value


def convert(raw: str | None, rule: str, attr: dict | None = None):
    """``(value, error)``: the raw text of a row after its expression; without an expression the value as it came. ``value`` is None when nothing is left
    (no value yet, or the expression leaves it out)."""
    if raw is None and not (
        rule and "value" not in rule
    ):  # nothing came yet: only an expression that does not need the value (a fixed text or number) can still make one
        return None, ""
    if not rule:
        return _plain(raw), ""
    try:
        try:
            made = transform.one(0 if raw is None else raw, rule, attr=attr)
        except ValueError:
            number = _plain(raw)
            if raw is None or isinstance(number, str):
                raise
            made = transform.one(
                number, rule, attr=attr
            )  # ``value / 100`` on a number written as text: the number is tried when the text failed
    except ValueError as exc:
        return None, str(exc)
    return (None if made is transform.SKIP else made), ""


def stored_values(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> dict[str, tuple[str, str]]:
    """``{row id: (raw value, its time)}``: what this plugin sent with ``POST rows``."""
    found = conn.execute("SELECT row_id, value, updated FROM row_values WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, addon_id))
    return {r["row_id"]: (r["value"], r["updated"]) for r in found}


def with_rows(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, signals: dict) -> dict:
    """``signals`` (``{name: (value, time)}``) with the raw values this plugin sent for its rows on top: they count before a free signal of the same name (it
    may be another plugin's)."""
    return {**signals, **stored_values(conn, vehicle_id, addon_id)}


def raw_values(conn: sqlite3.Connection, addon: dict) -> dict[str, dict]:
    """``{name: {"value", "updated"}}``: the free signals of the car and over them the raw values of this plugin's rows."""
    signals = {n: (s["value"], s["updated"]) for n, s in connectors.read_signals(conn, addon["vehicle_id"]).items()}
    merged = with_rows(conn, addon["vehicle_id"], addon["addon_id"], signals)
    return {n: {"value": value, "updated": at} for n, (value, at) in merged.items()}


def taken_back(conn: sqlite3.Connection, addon: dict, names: list[str], at: str) -> None:
    """The plugin sent these free signals again (with a value): its values of ``POST rows`` of the same names, if not newer, give way."""
    conn.executemany(
        "DELETE FROM row_values WHERE vehicle_id = ? AND addon_id = ? AND row_id = ? AND updated <= ?",
        [(addon["vehicle_id"], addon["addon_id"], name, at) for name in names],
    )


def _forget_points(conn: sqlite3.Connection, addon: dict, row_ids) -> None:
    """The data points of rows that have no value any more (the plugin's log page, group *Rows*)."""
    conn.executemany(
        "DELETE FROM plugin_state WHERE vehicle_id = ? AND addon_id = ? AND grp = 'rows' AND name = ?",
        [(addon["vehicle_id"], addon["addon_id"], row_id) for row_id in row_ids],
    )


def store(conn: sqlite3.Connection, addon: dict, data: object) -> tuple[list[str], dict[str, str], dict[str, str | None], bool]:
    """``POST rows``: ``{"values": {row id: value | {"value": ..., "measured_at": ...}}}``; ``null`` removes. A value is kept as text, per row and per
    plugin; an older ``measured_at`` never replaces a newer value. One refused row never takes the others down.
    Returns ``(the ids taken, {id: why not}, {id: what was written - None = removed}, whether a value changed)``."""
    values = data.get("values") if isinstance(data, dict) else None
    if not isinstance(values, dict) or not values:
        raise connectors.ApiError("invalid_value", '\'values\' must be an object like {"row_1": "1580"}.', 422)
    if len(values) > MAX_ROW_VALUES:
        raise connectors.ApiError("invalid_value", f"At most {MAX_ROW_VALUES} rows in one call.", 422)
    catalogue, own = all_ids(addon["m"], addon.get("vals"))
    known = catalogue | own
    where = (addon["vehicle_id"], addon["addon_id"])
    held = stored_values(conn, *where)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    taken: list[str] = []
    refused: dict[str, str] = {}
    written: dict[str, str | None] = {}
    changed = False
    for row_id, got in values.items():
        at, why = now, ""
        if isinstance(got, dict):
            if "value" not in got:
                why = "not_a_value"
            elif got.get("measured_at") not in (None, "") and (at := connectors.moment(got["measured_at"])) is None:
                why = "bad_time"
            got = got.get("value")
        if row_id not in known:
            why = "unknown_row"
        elif not why and got is not None and not isinstance(got, bool | int | float | str):
            why = "not_a_value"
        text = None if got is None or why else str(got).lower() if isinstance(got, bool) else str(got)
        if text is not None and len(text) > connectors.MAX_SIGNAL_TEXT:
            why = "too_long"
        if why:
            refused[row_id[:64]] = why
            continue
        taken.append(row_id)
        before = held.get(row_id)
        if before and before[1] > at:  # (an older one: the newer value stays)
            continue
        if text is None:
            gone = conn.execute("DELETE FROM row_values WHERE vehicle_id = ? AND addon_id = ? AND row_id = ?", (*where, row_id))
            _forget_points(conn, addon, [row_id])
            changed = changed or gone.rowcount > 0
            written[row_id] = None
        else:
            conn.execute(
                "INSERT INTO row_values(vehicle_id, addon_id, row_id, value, updated) VALUES(?,?,?,?,?) "
                "ON CONFLICT(vehicle_id, addon_id, row_id) DO UPDATE SET value = excluded.value, updated = excluded.updated",
                (*where, row_id, text, at),
            )
            changed = changed or not before or before[0] != text
            written[row_id] = text
    return taken, refused, written, changed


def read(conn: sqlite3.Connection, addon: dict) -> dict[str, dict]:
    """``{row id: {"raw", "value", "unit", "channel", "updated", "error", "skipped"}}`` - for every row of the plugin that is on. Values are converted AT THE READ for a row
    without channel; for a row with a channel they are what the app stored (the conversion of the channel ran at the intake)."""
    vehicle_id = addon["vehicle_id"]
    rules = transform.read(conn, addon["id"])
    signals = raw_values(conn, addon)
    snap = connectors.snapshot(conn, vehicle_id)
    out: dict[str, dict] = {}
    for row in rows(addon):
        channel = row["channel"]
        if channel:
            field, part = connectors.channel_parts(channel)
            value = snap["data"].get(field)
            if part and isinstance(value, dict):
                value = value.get(part)
            raw = value if not isinstance(value, dict | list) else json.dumps(value, ensure_ascii=False)
            out[row["id"]] = {
                "raw": raw,
                "value": raw,
                "unit": _unit_of(channel) or row["unit_text"],
                "channel": channel,
                "updated": snap["updated"].get(field, ""),
                "error": "",
                "skipped": False,
            }
            continue
        got = signals.get(row["id"]) or {}
        value, error = convert(got.get("value"), rules.get(key_of(row["id"]), ""))
        out[row["id"]] = {
            "raw": got.get("value"),
            "value": value,
            "unit": row["unit_text"],
            "channel": "",
            "updated": got.get("updated", ""),
            "error": error,
            "skipped": got.get("value") is not None and value is None and not error,  # the expression gives nothing to send
        }
    return out


def display(conn: sqlite3.Connection, addon: dict, t) -> dict[str, dict]:
    """``{"row.<id>": {"raw", "out", "state", ...}}`` in the shape the page *Raw data* and the settings rows draw (``conv_box``), for the rows WITHOUT a channel."""
    from . import rawdata

    out: dict[str, dict] = {}
    signals = raw_values(conn, addon)  # (once for all rows)
    stored = rawdata.read(conn, addon["id"])
    for row_id, got in read(conn, addon).items():
        if got[
            "channel"
        ]:  # a row WITH a channel: if the channel has not got a value yet, the raw value the plugin parked for the row is still shown
            sent = signals.get(row_id)
            if sent and not stored.get(connectors.channel_parts(got["channel"])[0]):
                from .status import CHANNEL_SAMPLES

                expects = CHANNEL_SAMPLES.get(got["channel"], "")
                out[got["channel"]] = {
                    "raw": sent["value"],
                    "out": t("raw.expects", what=expects) if expects else "–",
                    "state": "none",
                    **(rawdata._when(sent["updated"]) if sent["updated"] else {}),
                }
            continue
        none = got["raw"] is None
        if got["error"]:
            text, state = t("rules.error", why=transform.tr(got["error"], t)), "refused"
        elif none and got["value"] is None:
            text, state = "–", "none"
        elif got["value"] is None:
            text, state = t("rules.skipped"), "ignored"
        else:
            text, state = f"{got['value']}" + (f" {got['unit']}" if got["unit"] else ""), "stored"
        out[key_of(row_id)] = {
            "raw": t("raw.waiting") if none else str(got["raw"]),
            "out": text,
            "state": state,
            **(rawdata._when(got["updated"]) if got["updated"] else {}),
        }
    return out
