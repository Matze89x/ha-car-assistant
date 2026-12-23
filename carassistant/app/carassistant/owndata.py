"""The plugins' OWN channels (``vehicle_signals``, ``POST /signals``) as rows of the *Vehicle data* widget: named and written the way their package
describes them and grouped under the plugin that sends them (``cardata.py`` has the rows of the Plugin API's channels)."""

from __future__ import annotations

import re
import sqlite3

from . import config, connectors, i18n, items, rowsio, transform, widgets
from .icons import ICONS
from .status import Translator

PREFIX = "own."  # an own channel never collides with the id of a row of cardata.py
TEXT_MAX = 60  # a longer value is cut in the widget (the whole one is on the plugin's Raw data page)


def rows(conn: sqlite3.Connection, vehicle_id: int, t: Translator, installed: list[dict], *, admin: bool = True) -> list[dict]:
    """``[{"id", "icon", "label", "value", "group", "group_label"}]``, one per own channel that holds a value.

    A signal named like an official channel is that channel (``connectors.CHANNEL_NAMES``) and has its row in ``cardata.py`` - unless it is the raw value of
    a row of a plugin that is not connected to that channel. Without ``admin`` only what a package declares on its tiles or pages is listed: raw values are
    for those who may manage the plugins, as on the page *Raw data*."""
    stored = [
        (r["name"], r["value"])
        for r in conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name LIMIT 1000", (vehicle_id,))
        if r["value"] not in (None, "")
    ]
    if not stored:
        return []
    lang = config.language()
    packages = {a["addon_id"]: _Package(a, lang) for a in installed}
    parked = set().union(*(rowsio.parked(a) for a in installed))
    senders = {
        r["name"].removeprefix("signals."): r["addon_id"]
        for r in conn.execute(
            "SELECT name, addon_id FROM signal_state WHERE vehicle_id = ? AND direction = 'set' AND name LIKE 'signals.%'", (vehicle_id,)
        )
    }
    out = []
    for name, value in stored:
        if name in connectors.CHANNEL_NAMES and name not in parked:
            continue
        owner, short = _owner(name, packages, senders)
        package = packages.get(owner)
        if package and not package.active:  # a stopped plugin says nothing, like its tiles
            continue
        declared = (package.declared.get(name) or package.declared.get(short)) if package else None
        row = package.rows.get(name) if package else None
        if declared is None and name != short:  # another package's tile or page that names it in full (one that shows this plugin's values)
            declared = next((p.declared[name] for p in packages.values() if p.active and name in p.declared), None)
        if declared is None and not admin:
            continue
        info = {**(row or {}), **{k: v for k, v in (declared or {}).items() if v not in (None, "")}}
        if row and "rule" in row:  # a row without channel: converted and with its own unit, as on the plugin's own page
            info["unit"] = row["unit"] or info.get("unit")
            if row["rule"]:
                converted, error = rowsio.convert(value, row["rule"])
                if converted is None and not error:  # the expression leaves it out
                    continue
                value = value if converted is None else str(converted)
                info["unit"], info["decimals"] = row["unit"], None  # (a tile's unit and decimals are meant for the raw value)
        words = short.split(".")
        out.append(
            {
                "id": PREFIX + name,
                "icon": info["icon"] if isinstance(info.get("icon"), str) and info["icon"] in ICONS else "gauge",
                "label": info.get("label") or _words(words[-1]),
                "path": " ".join(_words(w).lower() for w in words[:-1]),
                "value": _text(value, info, t, lang),
                "group": "own:" + owner,
                "group_label": package.name if package else t("wd.g_own"),
            }
        )
    _tell_apart(out)
    out.sort(key=lambda r: (r["group_label"].casefold(), r["group"], _natural(r["label"])))
    return out


def marker(conn: sqlite3.Connection, vehicle_id: int, chosen: str) -> str:
    """The values of the own channels that are ticked in the widget (``chosen``, its stored choice), as one text: a page that shows them is read again
    when it changes (``web.live_fingerprint``). Empty while none is ticked."""
    if chosen != "all" and PREFIX not in chosen:
        return ""
    ticked = set(chosen.split(","))
    stored = conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name", (vehicle_id,))
    return repr([(r["name"], r["value"]) for r in stored if chosen == "all" or PREFIX + r["name"] in ticked])


class _Package:
    """What one installed package says about the names it sends."""

    def __init__(self, addon: dict, lang: str):
        manifest = addon["m"]
        self.active = bool(addon.get("active", 1))
        self.name = manifest.get("name") or addon["addon_id"]
        self.prefix = connectors.signal_prefix(addon["addon_id"])
        self.declared: dict[str, dict] = {}  # its tiles and pages: ``{signal: {label, unit, icon, decimals}}``
        _named(manifest, lang, self.declared)
        self.rows = _row_words(addon, lang)  # the rows of its ``items`` settings: ``{row id: {label, unit, icon, rule}}``


def _owner(name: str, packages: dict[str, _Package], senders: dict[str, str]) -> tuple[str, str]:
    """``(the id of the package the signal belongs to or "", the name without the package's prefix)``."""
    for addon_id, package in packages.items():
        if name.startswith(package.prefix):
            return addon_id, name.removeprefix(package.prefix)
    if (sender := senders.get(name)) in packages:
        return sender, name
    # nobody is known to have sent it: a package that names exactly this is taken for its sender
    named = [a for a, p in packages.items() if name in p.declared or name in p.rows]
    return max(named, key=lambda a: packages[a].active, default=""), name  # (of two that name it, the running one)


def _named(node: object, lang: str, out: dict[str, dict]) -> None:
    """Every ``{"signal": name, "label": ...}`` of a manifest (a value tile, an item of a page): the first that names a signal wins."""
    if isinstance(node, dict):
        name, label = node.get("signal"), node.get("label")
        if isinstance(name, str) and isinstance(label, str) and name not in out:
            out[name] = {
                "label": ((node.get("l10n") or {}).get(lang) or {}).get("label") or label,
                "unit": widgets.tile_unit(node),
                "icon": node.get("icon"),
                "decimals": node.get("decimals"),
            }
        for value in node.values():
            _named(value, lang, out)
    elif isinstance(node, list):
        for value in node:
            _named(value, lang, out)


def _row_words(addon: dict, lang: str) -> dict[str, dict]:
    """A raw value parked under the id of a row is named like the row; a row without channel also has its unit and its conversion."""
    settings = [s for s in addon["m"].get("settings", []) if s.get("type") == "items"]
    if not settings:
        return {}
    out: dict[str, dict] = {}
    for setting in settings:
        for row in setting.get("catalog", []):
            label = ((row.get("l10n") or {}).get(lang) or {}).get("label") or row.get("label")
            out[str(row["id"])] = {"label": label, "icon": row.get("icon")}
        for got in items.parse((addon.get("vals") or {}).get(setting["key"])).get(items.CUSTOM) or []:
            if isinstance(got, dict) and got.get("id") and got.get("kind") != items.HEADER:
                out[str(got["id"])] = {"label": str(got.get("label") or "")}
    rules = transform.parse(addon.get("rules"))
    for row in rowsio.rows(addon):
        if not row["channel"]:
            out.setdefault(row["id"], {}).update(unit=row["unit_text"], rule=rules.get(rowsio.key_of(row["id"]), ""))
    return out


def _words(part: str) -> str:
    return part.replace("_", " ").strip().capitalize()


def _tell_apart(out: list[dict]) -> None:
    """Two rows of one plugin with the same name say where their value comes from (``Gear · dsi perf``)."""
    seen: dict[tuple[str, str], int] = {}
    for row in out:
        key = (row["group"], row["label"].casefold())
        seen[key] = seen.get(key, 0) + 1
    for row in out:
        path = row.pop("path")
        if path and seen[(row["group"], row["label"].casefold())] > 1:
            row["label"] = f"{row['label']} · {path}"


def _natural(text: str) -> list:
    """``Row 2`` before ``Row 10``."""
    return [int(part) if part.isdecimal() else part for part in re.split(r"(\d+)", text.casefold())]


def _text(value: str, info: dict, t: Translator, lang: str) -> str:
    """The value as a person reads it: yes / no in words, a number with the decimal sign of the language and its unit."""
    if value.lower() in ("true", "false"):
        return t("cd.on" if value.lower() == "true" else "cd.off")
    text = value
    try:
        number = float(value)
    except ValueError:
        pass
    else:
        decimals = info.get("decimals")
        if type(decimals) is int and 0 <= decimals <= 6:  # (not a yes / no, which counts as a number in a manifest)
            text = f"{number:.{decimals}f}"
        text = i18n.decimal_text(text, lang)
    text = text[:TEXT_MAX]
    return f"{text} {info['unit']}" if info.get("unit") else text
