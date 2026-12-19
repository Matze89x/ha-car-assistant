"""The page kind ``display`` of an integration (docs/integrations.md): named values as a ring, a bar or a number with unit, age and an "unverified" mark.

The app only reads what the plugins of the car already delivered (a raw signal, or a number channel of the Plugin API) and draws it; nothing is
calculated except value / limit limited to 0..1. A value that is older than ``STALE_HOURS`` is drawn grey, but stays."""

from __future__ import annotations

import contextlib
import json
import sqlite3
import time
from datetime import UTC, datetime

from . import addons, connectors, linkmap_ui, pluginsvc, widgets

STALE_HOURS = 12
CACHE_SECONDS = 15  # a service is asked at most this often for the same file (the Live page reads itself every 5 s)
_cache: dict[tuple[int, str], tuple[float, object]] = {}
RING = {"size": 100, "mid": 50, "radius": 42}
LIVE_SECONDS = 120  # the ignition signal must be this fresh to say "Live"


LIMITS = "display.limits"  # per vehicle: "<setting>.<vehicle id>" = {"<addon>": {"<page>": {"<item>": {"lo", "hi", "warn", "danger"}}}}


def limits_of(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, page_id: str) -> dict[str, dict]:
    """What the person set for the items of one page of this car (empty: everything as the package says)."""
    from . import db

    with contextlib.suppress(TypeError, ValueError):
        got = json.loads(db.get_setting(conn, f"{LIMITS}.{vehicle_id}", "{}") or "{}")
        mine = got.get(addon_id, {}).get(page_id, {})
        if isinstance(mine, dict):
            return {k: v for k, v in mine.items() if isinstance(v, dict)}
    return {}


def save_limits(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, page: dict, form: dict) -> str | None:
    """The form of the window *Adjust limits*: ``lo_<id>``, ``hi_<id>``, ``warn_<id>``, ``danger_<id>`` (shares in percent). A field left empty = the package's
    value; ``reset`` = everything of this page back to the package. Returns the text key of an error, or None."""
    from . import db

    key = f"{LIMITS}.{vehicle_id}"
    with contextlib.suppress(TypeError, ValueError):
        everything = json.loads(db.get_setting(conn, key, "{}") or "{}")
    if not isinstance(locals().get("everything"), dict):
        everything = {}
    mine: dict[str, dict] = {}
    if not form.get("reset"):
        for item in page.get("items", []):
            if item["shape"] == "number":
                continue
            one: dict = {}
            for name, field in (("lo", "lo"), ("hi", "hi"), ("warn", "warn"), ("danger", "danger")):
                raw = str(form.get(f"{field}_{item['id']}") or "").strip().replace(",", ".")
                if not raw:
                    continue
                value = _number(raw)
                if value is None or abs(value) > 1_000_000:
                    return "dsp.err_number"
                if name in ("warn", "danger"):
                    if not 0 < value < 100:
                        return "dsp.err_share"
                    value = round(value / 100, 4)
                one[name] = value
            if "lo" in one and "hi" in one and one["lo"] >= one["hi"]:
                return "dsp.err_range"
            if "warn" in one and "danger" in one and one["danger"] <= one["warn"]:
                return "dsp.err_order"
            if one:
                mine[item["id"]] = one
    everything.setdefault(addon_id, {})[page["id"]] = mine
    if not mine:
        everything[addon_id].pop(page["id"], None)
    db.set_setting(conn, key, json.dumps(everything) if any(everything.values()) else None)
    return None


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


def _when(stamp: str | None, lang: str) -> str:
    """Date and time of a value in the time of the server ("19.12.2026 14:05" / "2026-12-19 14:05")."""
    if not stamp:
        return ""
    with contextlib.suppress(ValueError):
        when = datetime.fromisoformat(stamp)
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        when = when.astimezone()
        return when.strftime("%d.%m.%Y %H:%M" if lang in ("de", "pl", "fr") else "%Y-%m-%d %H:%M")
    return ""


def is_live(conn: sqlite3.Connection, vehicle_id: int, page: dict) -> bool:
    """The page says Live while the signal named by ``live.signal`` is true and was reported a moment ago."""
    name = (page.get("live") or {}).get("signal")
    if not name:
        return False
    row = conn.execute("SELECT value, updated FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle_id, name)).fetchone()
    if not row or str(row["value"]).strip().lower() not in ("1", "true", "yes", "on"):
        return False
    with contextlib.suppress(ValueError):
        when = datetime.fromisoformat(row["updated"])
        if when.tzinfo is None:
            when = when.replace(tzinfo=UTC)
        return (datetime.now(UTC) - when).total_seconds() <= LIVE_SECONDS
    return False


def _asked(vehicle_id: int, route: str):
    """What a service of the car answers on ``route``, kept for ``CACHE_SECONDS`` (an answer that failed is kept as short)."""
    now = time.monotonic()
    hit = _cache.get((vehicle_id, route))
    if hit and now - hit[0] < CACHE_SECONDS:
        return hit[1]
    got = pluginsvc.fetch_json(vehicle_id, route)
    _cache[(vehicle_id, route)] = (now, got)
    if len(_cache) > 200:
        _cache.pop(next(iter(_cache)))
    return got


def series(vehicle_id: int, page: dict) -> dict[str, list[list[float]]]:
    """The lines of the drives the plugin recorded, asked from a service of the car (``history_route``): ``{"perf.rpm": [[drive 1 values], [drive 2 values]]}``,
    oldest first. How many drives are kept is the plugin's own setting. Nothing when the page has no route or the service does not answer."""
    route = page.get("history_route")
    if not route:
        return {}
    data = _asked(vehicle_id, route)
    out: dict[str, list[list[float]]] = {}
    if not isinstance(data, dict):
        return out
    for drive in (data.get("drives") if isinstance(data.get("drives"), list) else [])[:50]:
        mine: dict[str, list[float]] = {}
        for sample in (drive.get("samples") if isinstance(drive, dict) and isinstance(drive.get("samples"), list) else [])[:5000]:
            if isinstance(sample, list) and len(sample) == 2 and isinstance(sample[1], dict):
                for key, val in sample[1].items():
                    if isinstance(key, str) and isinstance(val, int | float) and not isinstance(val, bool):
                        mine.setdefault(key, []).append(float(val))
        for key, vals in mine.items():
            if len(vals) > 120:  # thin a drive, the shape stays
                step = len(vals) / 120
                vals = [vals[int(i * step)] for i in range(120)]
            out.setdefault(key, []).append(vals)
    return out


def timed(vehicle_id: int, route: str, key: str) -> list[dict]:
    """One series of ``history_route`` WITH its times: ``[{"drive": n, "points": [[unix seconds, value], ...]}]``. A sample time that is no Unix second is
    replaced by its place (one second apart) after the start of the drive."""
    data = _asked(vehicle_id, route)
    out: list[dict] = []
    if not isinstance(data, dict):
        return out
    for n, drive in enumerate((data.get("drives") if isinstance(data.get("drives"), list) else [])[:200]):
        pts: list[list[float]] = []
        start = drive.get("start") if isinstance(drive, dict) else None
        base = start if isinstance(start, int | float) and not isinstance(start, bool) and start > 1e9 else 0
        for i, sample in enumerate(
            (drive.get("samples") if isinstance(drive, dict) and isinstance(drive.get("samples"), list) else [])[:20000]
        ):
            if isinstance(sample, list) and len(sample) == 2 and isinstance(sample[1], dict):
                val = sample[1].get(key)
                if isinstance(val, int | float) and not isinstance(val, bool):
                    t = sample[0]
                    pts.append([t if isinstance(t, int | float) and not isinstance(t, bool) and t > 1e9 else base + i, float(val)])
        if pts:
            out.append({"drive": n, "points": pts})
    return out


def line_svg(drives: list[list[float]], width: int = 160, height: int = 44) -> str:
    """A small line of several drives one after the other; where a drive ends a thin vertical cut mark stands (class ``dsp-cut``)."""
    drives = [d for d in drives if d]
    flat = [v for d in drives for v in d]
    if len(flat) < 2:
        return ""
    lo, hi = min(flat), max(flat)
    span = (hi - lo) or 1.0
    pad = 5.0
    step = width / (len(flat) - 1)
    paths, cuts, i = [], [], 0
    for n, d in enumerate(drives):
        pts = []
        for v in d:
            pts.append(f"{'M' if not pts else 'L'}{i * step:.1f},{pad + (height - 2 * pad) * (1 - (v - lo) / span):.1f}")
            i += 1
        paths.append(" ".join(pts))
        if n < len(drives) - 1:
            cuts.append(f"M{(i - 0.5) * step:.1f},0V{height}")
    return (
        f'<svg class="spark dsp-sp" viewBox="0 0 {width} {height}" preserveAspectRatio="none" role="img" xmlns="http://www.w3.org/2000/svg">'
        + (f'<path class="dsp-cut" d="{" ".join(cuts)}"/>' if cuts else "")
        + f'<path class="sp-line" d="{" ".join(paths)}"/></svg>'
    )


def stand(rows: list[dict]) -> str:
    """The time most items share (the values of one car usually arrive together): it is written once under the window; an item that differs
    keeps its own time (``row["own"]``). Nothing when no item has a time."""
    times = [r["when"] for r in rows if r["when"] and r["text"] is not None]
    common = max(set(times), key=times.count) if times else ""
    for r in rows:
        r["own"] = r["when"] if r["when"] and r["when"] != common and r["text"] is not None else ""
    return common


def items_of(vehicle_id: int, page: dict) -> list[dict]:
    """The items of the page: the ones of the package, then what a service of the car adds at run time (``items_route``), cleaned the same way."""
    items = page.get("items", [])
    route = page.get("items_route")
    if route:
        data = _asked(vehicle_id, route)
        if isinstance(data, dict):
            items = addons._display_items(data.get("items"), list(items))
    return items


def _link_path(link, addon_id: str) -> str | None:
    """Where a tile leads, below ``/v/<car>/``: a page of the app, or a page of the package (with ``?key=``)."""
    if not isinstance(link, dict):
        return None
    if link.get("app") in addons.APP_LINKS:
        return addons.APP_LINKS[link["app"]]
    if link.get("page"):
        return f"m/{addon_id}/{link['page']}" + (f"?key={link['key']}" if link.get("key") else "")
    return None


def _own_limits(item: dict, mine: dict | None) -> dict:
    """The item with what the person set for this car laid over it (the package stays as it is)."""
    if not mine or item["shape"] == "number":
        return item
    item = dict(item)
    if "lo" in mine:
        item["min"] = mine["lo"]
    if "hi" in mine:
        item["max"] = mine["hi"]
        item.pop("max_signal", None)
        item.pop("max_data", None)
    for key in ("warn", "danger"):
        if key in mine:
            item[key] = mine[key]
    return item


def build(
    conn: sqlite3.Connection,
    vehicle_id: int,
    page: dict,
    t,
    lang: str,
    lines: dict[str, list[list[float]]] | None = None,
    addon_id: str = "",
) -> list[dict]:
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
    mine = limits_of(conn, vehicle_id, addon_id, page["id"]) if addon_id else {}
    for item in items_of(vehicle_id, page):
        item = _own_limits(item, mine.get(item["id"]))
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
        low = item.get("min", 0)
        if item["shape"] != "number" and value is not None and limit and limit > low:
            frac = max(0.0, min(1.0, (value - low) / (limit - low)))
        state = "none"
        if frac is not None:
            red = item.get("danger", 1)
            state = "overdue" if frac >= red else ("soon" if item.get("warn") and frac >= item["warn"] else "ok")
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
                "when": _when(stamp, lang),
                "line": line_svg((lines or {}).get(item["history"] if isinstance(item.get("history"), str) else item.get("signal", ""), []))
                if item.get("history")
                else "",
                "stale": _stale(stamp),
                "unverified": bool(item.get("unverified")),
                "link": item.get("link"),
                "link_path": _link_path(item.get("link"), addon_id),
                "adjust": item["shape"] != "number",
                "limited": bool(mine.get(item["id"])),
                "lo": item.get("min", 0),
                "hi": limit,
                "warn_pct": round(item["warn"] * 100) if item.get("warn") else "",
                "danger_pct": round(item["danger"] * 100) if item.get("danger") else "",
            }
        )
    return out
