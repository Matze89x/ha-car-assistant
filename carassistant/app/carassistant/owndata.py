"""The plugins' OWN channels (``vehicle_signals``, ``POST /signals``) as rows of the *Vehicle data* widget: named and written the way their package
describes them and grouped under the plugin that sends them (``cardata.py`` has the rows of the Plugin API's channels)."""

from __future__ import annotations

import math
import re
import sqlite3

from . import config, connectors, i18n, items, rights, rowsio, transform, widgets
from .icons import ICONS
from .status import Translator

PREFIX = "own."  # an own channel never collides with the id of a row of cardata.py
TEXT_MAX = 60  # a longer value is cut in the widget (the whole one is on the plugin's Raw data page)


def rows(conn: sqlite3.Connection, vehicle_id: int, t: Translator, installed: list[dict], *, admin: bool = True) -> list[dict]:
    """``[{"id", "channel", "icon", "label", "value", "group", "group_label"}]``, one per own channel that holds a value.

    First the rows of the plugins' ``items`` settings: each is listed once, with its name and unit - with what it sends under a name of its own
    (``_addresses``), else with the raw value the app keeps under the row's id, converted by its expression; a row connected to an official channel is that
    channel and not listed here. Every signal no row speaks for follows as it is. A signal named like an official channel is that channel
    (``connectors.CHANNEL_NAMES``), and one with a part ``raw`` in its name is an answer as a device gave it: neither is listed. Without ``admin`` only
    what a package declares on its tiles or pages is: raw values are for those who may manage the plugins, as on the page *Raw data*."""
    if hidden := rights.hidden_packages(conn, vehicle_id):
        installed = [a for a in installed if a["addon_id"] not in hidden]
    stored = {
        r["name"]: r["value"]
        for r in conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name LIMIT 1000", (vehicle_id,))
        if r["value"] not in (None, "")
    }
    senders = {
        r["name"].removeprefix("signals."): r["addon_id"]
        for r in conn.execute(
            "SELECT name, addon_id FROM signal_state WHERE vehicle_id = ? AND direction = 'set' AND name LIKE 'signals.%'", (vehicle_id,)
        )
    }
    sent_rows = _row_values(conn, vehicle_id, installed, senders)
    stored.update({name: value for name, (value, _addon) in sent_rows.items()})
    if not stored:
        return []
    lang = config.language()
    packages = {a["addon_id"]: _Package(a, lang) for a in installed}
    parked = set().union(*(rowsio.parked(a) for a in installed))
    senders |= {name: addon_id for name, (_value, addon_id) in sent_rows.items()}
    owners = {name: _owner(name, packages, senders) for name in stored}
    of_rows, spoken = _by_row(packages, stored, owners, set(sent_rows))
    out = []
    for name, value in stored.items():
        owner, row, sent = of_rows.get(name, ("", None, ""))
        if row is None:
            if name in spoken or _raw(name) or (name in connectors.CHANNEL_NAMES and name not in parked):
                continue
            owner = owners[name]
        package = packages.get(owner)
        if package and not package.active:  # a stopped plugin says nothing, like its tiles
            continue
        short = name.removeprefix(package.prefix) if package else name
        if row is None and package and any(short == p or (p.endswith("*") and short.startswith(p[:-1])) for p in package.technical):
            continue  # the package says this is about itself, not about the car: it stays on the page *Raw data*
        declared = next((package.declared[n] for n in (sent, name, short) if n in package.declared), None) if package else None
        if declared is None:  # another package's tile or page that names it (or what its row sends) in full
            full = [n for n in (sent, name if name != short else "") if n]
            declared = next((p.declared[n] for n in full for p in packages.values() if p.active and n in p.declared), None)
        if declared is None and not admin:
            continue
        words = row["words"] if row else (package.labels.get(name, {}) if package else {})
        info = {**words, **{k: v for k, v in (declared or {}).items() if v not in (None, "")}}
        if row:
            info["unit"] = row["words"]["unit"] or info.get("unit")
            if sent:  # the row's output, as the plugin sends it
                value = stored[sent]
            elif row["rule"]:
                converted, _error = rowsio.convert(value, row["rule"])
                if converted is None:  # the expression leaves it out, or fails (the plugin's page says why): never the raw value
                    continue
                value = str(converted)
                info["unit"], info["decimals"] = row["words"]["unit"], None  # (a tile's unit and decimals are meant for the raw value)
        word = i18n.state_word(value, t)
        plain = word is None and _number(value)
        out.append(
            {
                "raw": value if plain else (word or value)[:250],  # (for Home Assistant: the number itself, its unit beside it)
                "unit": (info.get("unit") or "") if plain else "",
                "id": PREFIX + name,
                "channel": sent.removeprefix(package.prefix) if sent and package else short,  # (a row: the address it sends under)
                "icon": info["icon"] if isinstance(info.get("icon"), str) and info["icon"] in ICONS else "gauge",
                "label": info.get("label") or _words(short.split(".")[-1]),
                "value": _text(value, info, t, lang),
                "group": "own:" + owner,
                "group_label": package.name if package else t("wd.g_own"),
            }
        )
    out.sort(key=lambda r: (r["group_label"].casefold(), r["group"], _natural(r["label"])))
    return out


def _row_values(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict], senders: dict[str, str]) -> dict[str, tuple[str, str]]:
    """``{the name it is listed under: (raw value, package id)}`` of what the running plugins sent with ``POST rows``: under the row id; where another plugin
    of the car has that name already (a row value or a signal it sent), under ``<plugin>.<row id>``, so that both stay. Names go to the plugin installed first."""
    sent: dict[str, list] = {}
    found = conn.execute(
        "SELECT addon_id, row_id, value FROM row_values WHERE vehicle_id = ? ORDER BY addon_id, row_id LIMIT 1000", (vehicle_id,)
    )
    for r in found:
        sent.setdefault(r["addon_id"], []).append((r["row_id"], r["value"]))
    out: dict[str, tuple[str, str]] = {}
    taken: set[str] = set()
    for addon in sorted(installed, key=lambda a: a["id"]):
        addon_id = addon["addon_id"]
        for row_id, value in sent.get(addon_id, ()):
            free = row_id not in taken and senders.get(row_id, addon_id) == addon_id
            name = row_id if free else connectors.signal_prefix(addon_id) + row_id
            taken.add(name)
            if value != "" and addon.get("active", 1):
                out[name] = (value, addon_id)
    return out


def _by_row(packages: dict[str, _Package], stored: dict[str, str], owners: dict[str, str], sent_rows: set[str]) -> tuple[dict, set[str]]:
    """``({the name a row is listed under: (package id, row, the name it sends to or "")}, every name a row speaks for)``. A row is listed under its id
    while the raw value is stored there (so a ticked choice stays when the plugin starts to send it under a name of its own too), else under that name."""
    listed: dict[str, tuple[str, dict, str]] = {}
    spoken: set[str] = set()
    read: set[tuple[str, str]] = set()  # (package, raw value) of the rows that show what they read: listed here or in an official channel
    for addon_id, package in packages.items():
        if not package.active:
            continue
        # (two rows may have one id: the raw value is for the one that sends it nowhere else, a connected row only takes what is left)
        for row in sorted(package.lines, key=lambda r: (r["connected"], any(n in stored for n in r["sends"]))):
            moved = package.prefix + row["id"]  # (a value of POST rows whose row id another plugin has too: _row_values)
            names = (row["id"], moved) if moved in sent_rows else (row["id"],)
            raw = next((n for n in names if n in stored and n not in spoken and owners[n] == addon_id), "")
            sent = next((n for n in row["sends"] if n in stored and n not in spoken), "")
            spoken.update(n for n in (raw, sent) if n)
            if row["reads"] and (row["connected"] or raw or sent):  # (a row with nothing to show hides nothing)
                read.add((addon_id, row["reads"]))
            if not row["connected"] and (raw or sent):
                listed[raw or sent] = (addon_id, row, sent)
    # what a row reads is that row: not a second time under its own name - that name, or else the ONE name behind a namespace (``dsi.perf.rpm`` for ``perf.rpm``)
    for addon_id, source in read:
        names = {n.removeprefix(packages[addon_id].prefix): n for n in stored if owners[n] == addon_id}
        found = [names[source]] if source in names else [n for short, n in names.items() if short.endswith("." + source)]
        if len(found) == 1:  # (two that end alike are two values: neither is hidden)
            spoken.add(found[0])
    return listed, spoken


def marker(conn: sqlite3.Connection, vehicle_id: int, chosen: str) -> str:
    """The own channels as they are stored, as one text, while one of them is ticked in the widget (``chosen``, its stored choice): a page that shows them
    is read again when one changes (``web.live_fingerprint``) - all of them, because a row may show what is stored under another name than its id."""
    if chosen != "all" and PREFIX not in chosen:
        return ""
    stored = conn.execute("SELECT name, value FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name", (vehicle_id,))
    sent = conn.execute("SELECT addon_id, row_id, value FROM row_values WHERE vehicle_id = ? ORDER BY addon_id, row_id", (vehicle_id,))
    shown = [(r["name"], r["value"]) for r in stored if "." not in r["name"] or not _raw(r["name"])]  # (a row may be called "raw")
    return repr(shown + [tuple(r) for r in sent])


class _Package:
    """What one installed package says about the names it sends."""

    def __init__(self, addon: dict, lang: str):
        manifest = addon["m"]
        self.active = bool(addon.get("active", 1))
        self.name = manifest.get("name") or addon["addon_id"]
        self.prefix = connectors.signal_prefix(addon["addon_id"])
        self.technical: list[str] = manifest.get("technical_signals") or []
        self.declared: dict[str, dict] = {}  # its tiles and pages: ``{signal: {label, unit, icon, decimals}}``
        _named(manifest, lang, self.declared)
        self.labels = {  # the rows of its catalogues: ``{row id: {label, icon}}``
            str(row["id"]): _catalogue_words(row, lang)
            for setting in manifest.get("settings", [])
            if setting.get("type") == "items"
            for row in setting.get("catalog", [])
        }
        self.lines = list(_lines(addon, lang, self.prefix))  # the rows that are on, of the catalogue and its own


def _owner(name: str, packages: dict[str, _Package], senders: dict[str, str]) -> str:
    """The id of the package the signal belongs to ("" if nobody is known)."""
    for addon_id, package in packages.items():
        if name.startswith(package.prefix):
            return addon_id
    if (sender := senders.get(name)) in packages:
        return sender
    # nobody is known to have sent it: a package that names exactly this is taken for its sender
    named = [a for a, p in packages.items() if name in p.declared or name in p.labels or any(name == r["id"] for r in p.lines)]
    return max(named, key=lambda a: packages[a].active, default="")  # (of two that name it, the running one)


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


def _catalogue_words(row: dict, lang: str) -> dict:
    return {"label": ((row.get("l10n") or {}).get(lang) or {}).get("label") or row.get("label"), "icon": row.get("icon")}


def _lines(addon: dict, lang: str, prefix: str):
    """``{"id", "words", "rule", "connected", "sends"}`` for every row of the ``items`` settings that is on: of the catalogue and the plugin's own."""
    rules = transform.parse(addon.get("rules"))
    for setting in addon["m"].get("settings", []):
        if setting.get("type") != "items":
            continue
        stored = items.parse((addon.get("vals") or {}).get(setting["key"]))
        found = [(stored.get(r["id"]), r.get("fields") or [], r) for r in setting.get("catalog", [])]
        found = [(got, spec, row) for got, spec, row in found if isinstance(got, dict) and got.get("on") is True]
        if custom := setting.get("custom"):
            found += [
                (got, custom["fields"], None)
                for got in stored.get(items.CUSTOM) or []
                if isinstance(got, dict) and got.get("id") and got.get("kind") != items.HEADER
            ]
        for got, spec, row in found:
            row_id = str(row["id"] if row else got["id"])
            words = _catalogue_words(row, lang) if row else {"label": str(got.get("label") or "")}
            yield {
                "id": row_id,
                "words": {**words, "unit": str(got.get("unit") or "")},
                "rule": rules.get(rowsio.key_of(row_id), ""),
                "connected": bool((row and row.get("interface")) or rowsio.channel_of(spec, got)),
                "sends": _addresses(spec, got, row_id, prefix),
                # the raw value the row reads (its text field ``source``): a part of a value (``signal#field``) does not count, the rest of it stays
                "reads": source if (source := str(got.get("source") or "").strip()) and "#" not in source else "",
            }


def _addresses(spec: list[dict], got: dict, row_id: str, prefix: str) -> list[str]:
    """The names of the package's own under which a row sends its value: what a line only the service or the app writes (a field of the type ``value``)
    holds - read as the settings page shows it (``items.view``). A name with a part ``raw`` is not the value."""
    found = []
    for field in spec:
        if field["type"] != "value":
            continue
        if field.get("text"):
            text = got.get(field.get("unless")) or field["text"].replace("{id}", row_id)
        else:
            text = got.get(field["key"]) or field.get("default")
        if isinstance(text, str) and text.startswith(prefix) and text != prefix and not _raw(text):
            found.append(text)
    return found


def _raw(name: str) -> bool:
    return "raw" in name.lower().split(".")


def _words(part: str) -> str:
    return part.replace("_", " ").strip().capitalize()


def _number(value: str) -> bool:
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def _natural(text: str) -> list:
    """``Row 2`` before ``Row 10``."""
    return [int(part) if part.isdecimal() else part for part in re.split(r"(\d+)", text.casefold())]


def _text(value: str, info: dict, t: Translator, lang: str) -> str:
    """The value as a person reads it: yes / no in words, a number with the decimal sign of the language and its unit."""
    if (word := i18n.state_word(value, t)) is not None:  # "closed", "comfort", "true": in the language of the app
        return word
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
