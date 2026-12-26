"""Raw data of a plugin: per field of the Plugin API the LAST value it sent and what became of it - stored, ignored (and why) or refused.

For looking for faults ("why does this value not arrive?"): the page *Raw data* of the plugin (addons_web.py). One row per install, only the last value per
field, cut short; the VIN is never kept (docs/api.md: it is compared, never stored from a plugin). It goes with the plugin and is part of no backup."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import UTC, datetime, timedelta

from . import connectors, transform

MAX_UNKNOWN = 300  # names that are no field of the Plugin API (a wrong delivery), kept to show what went wrong: the flood guard
MAX_FIELDS = len(connectors.KNOWN) + MAX_UNKNOWN  # derived from the catalog: an official field is never pushed out
MAX_VALUE = 120
MAX_GROUP = 2000


def _short(field: str, value) -> str:
    text = json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    limit = (
        MAX_GROUP if isinstance(value, dict) else MAX_VALUE
    )  # (doors, windows, tyres: the trigger of a conversion reads one member out of it)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def read(conn: sqlite3.Connection, addon_pk: int) -> dict[str, dict]:
    row = conn.execute("SELECT data FROM plugin_raw WHERE addon_pk = ?", (addon_pk,)).fetchone()
    try:
        got = json.loads(row["data"]) if row else {}
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


FILLED_DAYS = 30  # "also filled by ..." speaks of what was sent this lately


def filled(conn: sqlite3.Connection, vehicle_id: int, not_pk: int) -> dict[str, str]:
    """``{channel: name of the plugin}`` of what OTHER plugins of this car (switched on) have been sending lately and the car took - for the hint beside
    a channel a person can pick. One look, however many plugins; the values themselves are not read out."""
    since = (datetime.now(UTC) - timedelta(days=FILLED_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    sent: dict[str, str] = {}
    parts: dict[str, set[str]] = {}
    for row in conn.execute(
        "SELECT json_extract(a.manifest, '$.name') AS name, r.data FROM plugin_raw r JOIN vehicle_addons a ON a.id = r.addon_pk "
        "WHERE a.vehicle_id = ? AND a.active = 1 AND a.id != ? ORDER BY a.id",
        (vehicle_id, not_pk),
    ):
        try:
            data = json.loads(row["data"])
        except ValueError:
            continue
        for field, got in (data if isinstance(data, dict) else {}).items():
            if not isinstance(got, dict) or got.get("state") != "stored" or str(got.get("at", "")) < since:
                continue
            sent.setdefault(field, row["name"] or "?")
            try:
                value = json.loads(got.get("raw", ""))
            except ValueError:
                continue
            if isinstance(value, dict):
                parts.setdefault(field, set()).update(value)
    out = {}
    for channel in connectors.CLAIMABLE - {"measured_at", "vin"}:
        field, part = connectors.channel_parts(channel)
        if field in sent and (not part or part in parts.get(field, ())):
            out[channel] = sent[field]
    return out


def without_value(row: dict) -> dict:
    """One row of ``channels`` / ``rowsio.display`` for somebody who may not manage plugins: when it came and what became of it, never the value."""
    return {**row, "raw": "–", "out": "–"}


def clear(conn: sqlite3.Connection, addon_pk: int) -> None:
    """The raw data of ONE plugin - what it sent last, field by field. The values of the car stay; the next delivery fills the raw data again."""
    conn.execute("DELETE FROM plugin_raw WHERE addon_pk = ?", (addon_pk,))


def _when(at: str) -> dict[str, str]:
    """``at`` (UTC) in the time of the server, for *today, 22:00*."""
    try:
        local = datetime.fromisoformat(at.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return {}
    days = (datetime.now().astimezone().date() - local.date()).days
    return {"date": local.strftime("%Y-%m-%d"), "time": local.strftime("%H:%M"), "day": {0: "today", 1: "yesterday"}.get(days, "on")}


def channels(conn: sqlite3.Connection, vehicle_id: int, addon_pk: int, t) -> dict[str, dict]:
    """Per channel what the plugin sent and what the system makes of it: ``{channel: {"raw", "out", "state", "at"}}``. A single door, window or tyre is read
    out of the object of its group."""
    from . import status

    got = read(conn, addon_pk)
    if not got:
        return {}
    stored = connectors.snapshot(conn, vehicle_id)["data"]
    out: dict[str, dict] = {}
    for channel in connectors.CLAIMABLE:
        field, part = connectors.channel_parts(channel)
        row = got.get(field)
        if not row:
            continue
        raw, value = row["raw"], stored.get(field)
        if part:
            try:
                sent = json.loads(raw)
            except ValueError:
                sent = None
            if isinstance(sent, dict):
                if part not in sent:
                    continue
                raw = _short(field, sent[part])
            value = value.get(part) if isinstance(value, dict) else None
        if row["state"] == "stored":
            if isinstance(value, bool):
                text = t("notify.yes" if value else "notify.no")
            elif isinstance(value, float):
                text = f"{value:g}"
            elif value is None:
                text = "–"
            else:
                text = _short(field, value).strip('"')
            unit = status.CHANNEL_SAMPLES.get(channel, "").partition(" ")[2]
            if unit and isinstance(value, (int, float)) and not isinstance(value, bool):
                text = f"{text} {unit}"
        elif row["state"] == "ignored" and row["why"].startswith("taken by "):
            text = t("hab.taken", name=row["why"].removeprefix("taken by "))
        elif row["state"] == "ignored":
            text = t("raw.ignored", why=row["why"])
        elif row["state"] == "dropped":
            text = t("raw.dropped", field=row["why"])
        else:
            text = t("raw.refused", why=transform.tr_refusal(row["why"], t))
        state = row["state"]
        if (
            field == "vin" and not part
        ):  # the VIN is only compared with the one typed in by the person: say what came out of it in plain words
            why = row["why"]
            if state == "ignored" and why == "matches":
                text, state = t("raw.vin_ok"), "stored"
            elif state == "ignored" and why.startswith("not checked"):
                text = t("raw.vin_unset")
            elif state == "refused" and "does not match" in why:
                text = t("raw.vin_differs")
        out[channel] = {"raw": raw, "out": text, "state": state, "at": row["at"], **_when(row["at"])}
    return out


def record(conn: sqlite3.Connection, addon_pk: int | None, data, result: dict[str, str] | None, error: str = "") -> None:
    """Note a delivery of the install ``addon_pk``: ``result`` is what became of each field, ``error`` the message when the WHOLE delivery was refused (the
    field the message names is the culprit, the others were not stored because of it)."""
    if addon_pk is None or not isinstance(data, dict) or not data:
        return
    named = re.search(r"'([A-Za-z0-9_.]+)'", error)
    culprit = connectors.channel_parts(named[1])[0] if named else ""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    kept = read(conn, addon_pk)
    for field, value in data.items():
        if field == "measured_at":
            continue
        if error:
            state, why = ("refused", error[:200]) if field == culprit or not culprit else ("dropped", culprit)
        else:
            what = (result or {}).get(field, "")
            state, why = ("stored", "") if what == "stored" else ("ignored", what.removeprefix("ignored").strip(" ()"))
        kept.pop(field[:40], None)
        kept[field[:40]] = {"raw": _short(field, value), "at": now, "state": state, "why": why}
    for name in [k for k in kept if k not in connectors.KNOWN][:-MAX_UNKNOWN]:  # the oldest unknown ones go first
        del kept[name]
    conn.execute(
        "INSERT INTO plugin_raw(addon_pk, data) VALUES(?, ?) ON CONFLICT(addon_pk) DO UPDATE SET data = excluded.data",
        (addon_pk, json.dumps(kept, ensure_ascii=False)),
    )
