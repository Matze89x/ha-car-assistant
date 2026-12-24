"""The page kind ``display`` of an integration (docs/integrations.md): named values as a ring, a bar or a number with unit, age and an "unverified" mark.

The app only reads what the plugins of the car already delivered (a raw signal, or a number channel of the Plugin API) and draws it; nothing is
calculated except value / limit limited to 0..1. A value that is older than ``STALE_HOURS`` is drawn grey, but stays."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
import time
from datetime import UTC, datetime

from . import addons, connectors, i18n, linkmap_ui, pluginsvc, rowsio, widgets

STALE_HOURS = 12
CACHE_SECONDS = 15  # a service is asked at most this often for the same file (the Live page reads itself every 5 s)
_cache: dict[tuple[int, str], tuple[float, object]] = {}
RING = {"size": 100, "mid": 50, "radius": 42}
LIVE_SECONDS = 120  # the ignition signal must be this fresh to say "Live"


COLORS = ("blue", "teal", "violet", "orange", "gray")  # the colours a person may choose for a tile (tokens --pal-<name> in pc-core.css)
TILE_HEX = "#e2001a"  # where the colour mixer of a tile starts (the accent)
WARN_HEX, DANGER_HEX = "#f59e0b", "#ef4444"  # what the colour inputs of a tile start at (the amber and the red of the states)
LIMITS = "display.limits"  # per vehicle: "<setting>.<vehicle id>" = {"<addon>": {"<page>": {"<item>": {"lo", "hi", "warn", "danger", "color", "cwarn", "cdanger"}}}}


def limits_of(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, page_id: str) -> dict[str, dict]:
    """What the person set for the items of one page of this car (empty: everything as the package says)."""
    from . import db

    with contextlib.suppress(TypeError, ValueError):
        got = json.loads(db.get_setting(conn, f"{LIMITS}.{vehicle_id}", "{}") or "{}")
        mine = got.get(addon_id, {}).get(page_id, {})
        if isinstance(mine, dict):
            return {k: v for k, v in mine.items() if isinstance(v, dict)}
    return {}


def save_limits(
    conn: sqlite3.Connection, vehicle_id: int, addon_id: str, page: dict, form: dict, items: list[dict] | None = None
) -> str | None:
    """The small window of ONE tile (*Adjust limits*): ``item`` = its id, ``lo``, ``hi``, ``warn``, ``danger`` (shares in percent). A field left empty = the
    package's value; ``reset`` = this tile back to the package. The other tiles of the page keep theirs. Returns the text key of an error, or None."""
    from . import db

    item = next((i for i in (items if items is not None else page.get("items", [])) if i["id"] == form.get("item")), None)
    if item is None or item["shape"] == "number":
        return None
    key = f"{LIMITS}.{vehicle_id}"
    everything: dict = {}
    with contextlib.suppress(TypeError, ValueError):
        got = json.loads(db.get_setting(conn, key, "{}") or "{}")
        everything = got if isinstance(got, dict) else {}
    mine = {k: v for k, v in everything.get(addon_id, {}).get(page["id"], {}).items() if isinstance(v, dict)}
    one: dict = {}
    if not form.get("reset"):
        for name in ("lo", "hi", "warn", "danger"):
            raw = str(form.get(name) or "").strip().replace(",", ".")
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
        color = str(form.get("color") or "").strip()
        mix = (
            "" if form.get("creset") else str(form.get("ccolor") or "").strip().lower()
        )  # (*Reset*: the colour of the tile is the primary colour again)
        if form.get("creset"):
            color = ""
        was = str(form.get("ccolor_was") or "").strip().lower()
        if mix and not re.fullmatch(r"#[0-9a-f]{6}", mix):
            return "dsp.err_color"
        if mix and mix != was and mix != TILE_HEX:  # the mixer was touched: its colour wins
            one["ccolor"] = mix
        elif color:  # a swatch (it takes the own colour away)
            if color not in COLORS:
                return "dsp.err_color"
            one["color"] = color
        elif mix and mix == was:  # nothing touched: the own colour stays
            one["ccolor"] = mix
        for name in ("cwarn", "cdanger"):
            raw = str(form.get(name) or "").strip().lower()
            if raw and raw != str(form.get(name + "_default") or "").strip().lower():
                if not re.fullmatch(r"#[0-9a-f]{6}", raw):
                    return "dsp.err_color"
                one[name] = raw
        if "lo" in one and "hi" in one and one["lo"] >= one["hi"]:
            return "dsp.err_range"
        if "warn" in one and "danger" in one and one["danger"] <= one["warn"]:
            return "dsp.err_order"
    if one:
        mine[item["id"]] = one
    else:
        mine.pop(item["id"], None)
    everything.setdefault(addon_id, {})[page["id"]] = mine
    if not mine:
        everything[addon_id].pop(page["id"], None)
    db.set_setting(conn, key, json.dumps(everything) if any(everything.values()) else None)
    return None


def _number(text) -> float | None:
    with contextlib.suppress(TypeError, ValueError):
        return float(text)
    return None


def _decimal_sign(text: str, lang: str) -> str:
    from . import i18n

    return i18n.decimal_text(text, lang)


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


def is_live(conn: sqlite3.Connection, vehicle_id: int, page: dict, addon_id: str = "") -> bool:
    """The page says Live while the channel named by ``live.data`` (an official one, e.g. ``ignition``) or the signal named by ``live.signal`` is true and
    was reported a moment ago."""
    live = page.get("live") or {}
    if live.get("data") in connectors.READABLE:
        row = connectors.channel_reader(conn, vehicle_id)(live["data"])
        row = {"value": row[0], "updated": row[1]} if row and row[1] else None
    elif live.get("signal"):
        row = conn.execute(
            "SELECT value, updated FROM vehicle_signals WHERE vehicle_id = ? AND name = ?", (vehicle_id, live["signal"])
        ).fetchone()
        sent = rowsio.stored_values(conn, vehicle_id, addon_id).get(live["signal"]) if addon_id else None
        if sent and (not row or sent[1] >= row["updated"]):
            row = {"value": sent[0], "updated": sent[1]}
    else:
        return False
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


def _flt(value):
    with contextlib.suppress(TypeError, ValueError):
        number = float(str(value).replace(",", "."))
        if number == number and abs(number) < 1e9:
            return number
    return None


LEVELS = {"ok": "ok", "info": "ok", "warn": "soon", "danger": "overdue"}  # what a row may say -> the state the tile is drawn in


def _rows_items(conn: sqlite3.Connection, vehicle_id: int, page: dict, addon_id: str) -> tuple[list[dict], list[dict]]:
    """Items from the rows of ``rows_page`` (a list page of the same package that the plugin fills): the fields ``key``, ``group``, ``group_title``, ``label``,
    ``value``, ``unit``, ``time`` and, if wanted, ``shape``, ``min``, ``max``, ``warn``, ``danger`` (0..1), ``decimals``, ``icon``, ``history``, ``link_page``,
    ``link_key``, ``link_app``. The order of the rows is the order of the tiles and of the groups."""
    from . import pagemods

    raw, groups, levels = [], [], {}
    for r in pagemods.rows(conn, vehicle_id, addon_id, page["rows_page"]):
        d = r["data"]
        item = {
            "id": str(d.get("key") or f"r{r['id']}"),
            "label": d.get("label") or d.get("key") or "",
            "value": d.get("value", ""),
            "unit": d.get("unit", ""),
        }
        if d.get("value", "") == "":
            continue
        for key in ("shape", "icon", "history", "time", "group", "animate"):
            if d.get(key):
                item[key] = d[key]
        for key in ("min", "max", "warn", "danger"):
            if _flt(d.get(key)) is not None:
                item[key] = _flt(d[key])
        if _flt(d.get("decimals")) is not None:
            item["decimals"] = int(_flt(d["decimals"]))
        if d.get("link_app"):
            item["link"] = {"app": d["link_app"]}
        elif d.get("link_page"):
            item["link"] = {"page": d["link_page"], **({"key": d["link_key"]} if d.get("link_key") else {})}
        raw.append(item)
        said = str(d.get(page.get("color_field") or "", "") or "").lower()
        if said in LEVELS:
            levels[item["id"]] = said
        if d.get("group") and not any(g["id"] == d["group"] for g in groups):
            groups.append({"id": d["group"], "title": d.get("group_title") or d["group"]})
    cleaned = addons._display_items(raw, None, static=True)
    for item in cleaned:
        if item["id"] in levels:
            item["level"] = levels[item["id"]]
    return cleaned, groups


def layout(conn: sqlite3.Connection, vehicle_id: int, page: dict, addon_id: str = "") -> tuple[list[dict], list[dict]]:
    """The items of the page (the package's, then what a service adds at run time (``items_route``), then the rows of ``rows_page``) and its groups
    (the inner tabs): first the ones the package names, then the ones that come with the items, in the order of appearance."""
    items = list(page.get("items", []))
    groups = [dict(g) for g in page.get("groups", [])]
    route = page.get("items_route")
    if route:
        data = _asked(vehicle_id, route)
        if isinstance(data, dict):
            items = addons._display_items(data.get("items"), items, static=True)
            for g in addons._display_groups(data.get("groups")):
                if not any(x["id"] == g["id"] for x in groups):
                    groups.append(g)
    if page.get("rows_page") and addon_id:
        more, named = _rows_items(conn, vehicle_id, page, addon_id)
        items += [i for i in more if not any(x["id"] == i["id"] for x in items)][: addons.MAX_DISPLAY_ITEMS * addons.MAX_DISPLAY_GROUPS]
        for g in named:
            if not any(x["id"] == g["id"] for x in groups):
                groups.append({**g, "l10n": {}})
    for i in items:  # a group that only the items name
        if i.get("group") and not any(x["id"] == i["group"] for x in groups) and len(groups) < addons.MAX_DISPLAY_GROUPS:
            groups.append({"id": i["group"], "title": i["group"], "l10n": {}})
    return items, groups[: addons.MAX_DISPLAY_GROUPS]


def groups_of(conn: sqlite3.Connection, vehicle_id: int, page: dict, addon_id: str, lang: str) -> list[dict]:
    """The inner tabs as the template draws them: ``[{"id", "title"}]`` in the language of the page (none: no inner tabs)."""
    out = []
    for g in layout(conn, vehicle_id, page, addon_id)[1]:
        own = (g.get("l10n") or {}).get(lang) or (g.get("l10n") or {}).get(lang.split("-")[0]) or {}
        out.append({"id": g["id"], "title": own.get("title") or g["title"]})
    return out


def items_of(vehicle_id: int, page: dict) -> list[dict]:
    """(Without the rows of a page.) The items of the page: the ones of the package, then what a service of the car adds at run time (``items_route``)."""
    items = page.get("items", [])
    route = page.get("items_route")
    if route:
        data = _asked(vehicle_id, route)
        if isinstance(data, dict):
            items = addons._display_items(data.get("items"), list(items), static=True)
    return items


def _link_path(link, addon_id: str) -> str | None:
    """Where a tile leads, below ``/v/<car>/``: a page of the app, or a page of the package (with ``?key=``)."""
    if not isinstance(link, dict):
        return None
    if link.get("app") in addons.APP_LINKS:
        return addons.APP_LINKS[link["app"]]
    if link.get("page"):
        return f"pages/{addon_id}/{link['page']}" + (f"?key={link['key']}" if link.get("key") else "")
    return None


def _cell_style(frac: float | None, mine: dict) -> str:
    """The style of a value cell: ``--v`` (the value in percent, for the styles and the code of a package) and the colours the person chose."""
    value = f"--v: {round(frac * 100, 1) if frac is not None else 0}"
    colours = _colour_style(mine)
    return f"{value}; {colours}" if colours else value


def _colour_style(mine: dict) -> str:
    """The custom properties of a tile with the colours the person chose (only values that passed ``save_limits`` again)."""
    out = []
    if re.fullmatch(r"#[0-9a-f]{6}", str(mine.get("ccolor") or "")):
        out.append(f"--dsp-col: {mine['ccolor']}")
    elif mine.get("color") in COLORS:
        out.append(f"--dsp-col: var(--pal-{mine['color']})")
    for key, var in (("cwarn", "--dsp-warn"), ("cdanger", "--dsp-danger")):
        if re.fullmatch(r"#[0-9a-f]{6}", str(mine.get(key) or "")):
            out.append(f"{var}: {mine[key]}")
    return "; ".join(out)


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
    if addon_id:
        signals = rowsio.with_rows(conn, vehicle_id, addon_id, signals)
    channel = connectors.channel_reader(conn, vehicle_id)

    def read(item: dict, signal_key: str, data_key: str):
        if signal_key in item:
            return signals.get(item[signal_key])
        if data_key in item:
            return channel(item[data_key])
        return None

    out = []
    mine = limits_of(conn, vehicle_id, addon_id, page["id"]) if addon_id else {}
    for item in layout(conn, vehicle_id, page, addon_id)[0]:
        item = _own_limits(item, mine.get(item["id"]))
        label, own = _label(item, lang)
        found = (item["value"], item.get("time")) if "value" in item else read(item, "signal", "data")
        value = _number(found[0]) if found else None
        text = None
        if found and found[0] not in (None, ""):
            text = found[0]
            if value is not None and "decimals" in item:
                text = f"{value:.{item['decimals']}f}"
            if value is not None and isinstance(text, str):
                text = _decimal_sign(text, lang)  # a number is written the way the language writes it (3,64 in German)
            elif value is None:
                text = i18n.state_word(text, t) or text
            if item.get("data") == "gear" and "value" not in item:
                from .widgets import gear_word

                text = gear_word(found[0], text)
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
        if item.get("level") in LEVELS:  # the row said how it is coloured (``color_field``): the app draws it, nothing is calculated
            state = LEVELS[item["level"]]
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
                "group": item.get("group", ""),
                "link_path": _link_path(item.get("link"), addon_id),
                "adjust": item["shape"] != "number",
                "animate": "sweep" if item.get("animate") == "sweep" and item["shape"] != "number" else "",
                "limited": bool(mine.get(item["id"])),
                "color": (mine.get(item["id"]) or {}).get("color", ""),
                "cwarn": (mine.get(item["id"]) or {}).get("cwarn", ""),
                "ccolor": (mine.get(item["id"]) or {}).get("ccolor", ""),
                "cdanger": (mine.get(item["id"]) or {}).get("cdanger", ""),
                "style": _cell_style(frac, mine.get(item["id"]) or {}),
                "lo": item.get("min", 0),
                "hi": limit,
                "warn_pct": round(item["warn"] * 100) if item.get("warn") else "",
                "danger_pct": round(item["danger"] * 100) if item.get("danger") else "",
            }
        )
    return out
