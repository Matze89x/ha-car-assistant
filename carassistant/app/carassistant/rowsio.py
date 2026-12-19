"""The rows of a plugin (the settings of the type ``items``) as values to read: per row the raw value the plugin sent, the value after the conversion the
administrator wrote (one Jinja expression, ``transform.py``) and the unit.

A row with a Plugin API channel: the value is what the app stored for that channel (already converted at the intake), the unit is the channel's.
A row WITHOUT a channel ("Disconnected"): nothing is stored in the Plugin API; the plugin parks the raw value as a free signal (``POST .../signals``) named
exactly like the row id. The expression of such a row is kept with the other conversions of the plugin under ``row.<id>``; it runs when the value is READ
(the page *Raw data*, the settings row, ``GET /api/v1/vehicles/<id>/rows``). Without an expression the value is shown as it came. The unit of such a row is
the text of its field ``unit`` (a text field the package declares in its row fields)."""

from __future__ import annotations

import json
import math
import sqlite3

from . import connectors, items, transform

PREFIX = "row."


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


def forget_signals(conn: sqlite3.Connection, addon: dict, gone: set[str]) -> None:
    """The raw values a plugin parked for rows that no longer exist go with them (a signal is only ever deleted when its name was a row of THIS plugin and no
    other plugin of the car has a row of that name). Free signals that belong to no row are never touched."""
    from . import addons

    if not gone:
        return
    keep: set[str] = set()
    for other in addons.list_for(conn, addon["vehicle_id"]):
        if other["id"] != addon["id"]:
            catalogue, own = all_ids(other["m"], other.get("vals"))
            keep |= catalogue | own
    for name in gone - keep:
        conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (addon["vehicle_id"], name))
    rules = transform.read(conn, addon["id"])  # and the conversion of such a row
    left = {k: v for k, v in rules.items() if k not in {key_of(n) for n in gone}}
    if left != rules:
        transform.save(conn, addon["id"], left)


def key_of(row_id: str) -> str:
    """Where the conversion of a row without channel is kept."""
    return PREFIX + row_id


def _unit_of(channel: str) -> str:
    from .status import CHANNEL_SAMPLES

    return CHANNEL_SAMPLES.get(channel, "").partition(" ")[2]


def _channel(spec: list[dict], got: dict) -> str:
    return next((str(got.get(fd["key"]) or "") for fd in spec if fd["type"] == "interface" and got.get(fd["key"])), "")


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
                channel = row.get("interface") or _channel(row["fields"], got)
                out.append(
                    {"id": row["id"], "label": row.get("label") or row["id"], "channel": channel, "unit_text": str(got.get("unit") or "")}
                )
        custom = setting.get("custom")
        for got in value.get(items.CUSTOM) or [] if custom else []:
            if not isinstance(got, dict) or not got.get("id") or got.get("kind") == items.HEADER:
                continue
            label = str(got.get("label") or got["id"])
            out.append(
                {"id": str(got["id"]), "label": label, "channel": _channel(custom["fields"], got), "unit_text": str(got.get("unit") or "")}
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


def convert(raw: str | None, rule: str):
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
            made = transform.one(0 if raw is None else raw, rule)
        except ValueError:
            number = _plain(raw)
            if raw is None or isinstance(number, str):
                raise
            made = transform.one(number, rule)  # ``value / 100`` on a number written as text: the number is tried when the text failed
    except ValueError as exc:
        return None, str(exc)
    return (None if made is transform.SKIP else made), ""


def read(conn: sqlite3.Connection, addon: dict) -> dict[str, dict]:
    """``{row id: {"raw", "value", "unit", "channel", "updated", "error"}}`` - for every row of the plugin that is on. Values are converted AT THE READ for a row
    without channel; for a row with a channel they are what the app stored (the conversion of the channel ran at the intake)."""
    vehicle_id = addon["vehicle_id"]
    rules = transform.read(conn, addon["id"])
    signals = connectors.read_signals(conn, vehicle_id)
    snap = connectors.snapshot(conn, vehicle_id)
    out: dict[str, dict] = {}
    for row in rows(addon):
        channel = row["channel"]
        if channel:
            field = channel.partition(".")[0]
            value = snap["data"].get(field)
            if "." in channel and isinstance(value, dict):
                value = value.get(channel.partition(".")[2])
            raw = value if not isinstance(value, dict | list) else json.dumps(value, ensure_ascii=False)
            out[row["id"]] = {
                "raw": raw,
                "value": raw,
                "unit": _unit_of(channel) or row["unit_text"],
                "channel": channel,
                "updated": snap["updated"].get(field, ""),
                "error": "",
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
        }
    return out


def display(conn: sqlite3.Connection, addon: dict, t) -> dict[str, dict]:
    """``{"row.<id>": {"raw", "out", "state", ...}}`` in the shape the page *Raw data* and the settings rows draw (``conv_box``), for the rows WITHOUT a channel."""
    from . import rawdata

    out: dict[str, dict] = {}
    for row_id, got in read(conn, addon).items():
        if got[
            "channel"
        ]:  # a row WITH a channel: if the channel has not got a value yet, the raw value the plugin parked for the row is still shown
            sent = connectors.read_signals(conn, addon["vehicle_id"]).get(row_id)
            if sent and not rawdata.read(conn, addon["id"]).get(got["channel"].partition(".")[0]):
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
