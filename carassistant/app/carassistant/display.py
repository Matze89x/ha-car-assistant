"""The page kind ``display`` of an integration (docs/integrations.md): named values as a ring, a bar or a number with unit, age and an "unverified" mark.

The app only reads what the plugins of the car already delivered (a raw signal, or a number channel of the Plugin API) and draws it; nothing is
calculated except value / limit limited to 0..1. A value that is older than ``STALE_HOURS`` is drawn grey, but stays."""

from __future__ import annotations

import contextlib
import sqlite3
from datetime import UTC, datetime

from . import connectors, linkmap_ui, widgets

STALE_HOURS = 12
RING = {"size": 100, "mid": 50, "radius": 42}


def _number(text) -> float | None:
    with contextlib.suppress(TypeError, ValueError):
        return float(text)
    return None


def _label(item: dict, lang: str) -> tuple[str, dict]:
    own = (item.get("l10n") or {}).get(lang) or (item.get("l10n") or {}).get(lang.split("-")[0]) or {}
    return own.get("label") or item["label"], own


def _stale(stamp: str | None) -> bool:
    if not stamp:
        return False
    with contextlib.suppress(ValueError):
        when = datetime.fromisoformat(stamp)
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        return (datetime.now(UTC) - when).total_seconds() > STALE_HOURS * 3600
    return False


def build(conn: sqlite3.Connection, vehicle_id: int, page: dict, t, lang: str) -> list[dict]:
    """The items of a display page as the template draws them: ``label``, ``shape``, ``text`` (the value as written, None = no value yet), ``unit``,
    ``frac`` (0..1 or None), ``state`` (ok / soon / overdue / none), ``ago``, ``stale``, ``unverified``."""
    signals = {
        r["name"]: (r["value"], r["updated"])
        for r in conn.execute("SELECT name, value, updated FROM vehicle_signals WHERE vehicle_id = ?", (vehicle_id,))
    }
    live = {
        r["key"]: (r["value"], r["updated"])
        for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vehicle_id,))
    }

    def read(item: dict, signal_key: str, data_key: str):
        if signal_key in item:
            return signals.get(item[signal_key])
        if data_key in item:
            return live.get(connectors.NUMBERS[item[data_key]][0])
        return None

    out = []
    for item in page.get("items", []):
        label, own = _label(item, lang)
        found = read(item, "signal", "data")
        value = _number(found[0]) if found else None
        text = None
        if found and found[0] not in (None, ""):
            text = found[0]
            if value is not None and "decimals" in item:
                text = f"{value:.{item['decimals']}f}"
        limit = item.get("max")
        if "max_signal" in item or "max_data" in item:
            got = read(item, "max_signal", "max_data")
            limit = _number(got[0]) if got else limit
        frac = None
        if item["shape"] != "number" and value is not None and limit:
            frac = max(0.0, min(1.0, value / limit))
        state = "none"
        if frac is not None:
            state = "overdue" if frac >= 1 else ("soon" if item.get("warn") and frac >= item["warn"] else "ok")
        stamp = found[1] if found else None
        unit = widgets.tile_unit({"unit": item.get("unit", ""), "l10n": {lang: own}}) if item.get("unit") else ""
        out.append(
            {
                "id": item["id"],
                "label": label,
                "shape": item["shape"],
                "icon": item["icon"],
                "text": text[:40] if isinstance(text, str) else text,
                "unit": unit,
                "frac": frac,
                "pct": round(frac * 100, 1) if frac is not None else None,
                "state": state,
                "ago": linkmap_ui.ago(stamp, t) if stamp else "",
                "stale": _stale(stamp),
                "unverified": bool(item.get("unverified")),
            }
        )
    return out
