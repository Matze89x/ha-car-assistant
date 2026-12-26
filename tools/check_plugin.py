"""Checks a package the way Car Assistant will read it - and tells you what is wrong in plain words.

    python tools/check_plugin.py <folder | plugin.json | package.zip>

For a folder (plugins/<id>/ of a source) it also checks the service files, the icon, the checksum of package.zip against the index and
typos in the names of the fields (a misspelt key is silently ignored by the app, this tool shows it). Exit code 1 when something is wrong.
"""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "carassistant" / "app"))

from carassistant import addons, codingimport, connectors, i18n, icons, items

KNOWN = {
    "id", "kind", "name", "version", "description", "author", "homepage", "icon", "nav", "settings", "pages", "reminders", "tiles", "interfaces", "docs", "downloads",
    "l10n", "connection_file", "simulation", "service", "setup", "bundles", "files", "capabilities", "settings_page", "raw_data", "buttons", "connector", "bridge", "claims", "technical_signals", "import", "min_app", "emergency", "debug_field",
}  # fmt: skip
READABLE = {
    ".py",
    ".sh",
    ".json",
    ".txt",
    ".md",
    ".html",
    ".css",
    ".js",
    ".svg",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".csv",
    ".xml",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".ico",
    "",
}


CHANNEL_BUILDER = "the Channel Builder: docs/channel-builder.md"
NO_SOURCE = ("label", "unit", "factor", "offset")  # fields of a row that never say where its value comes from


def app_from(min_app: str, first: str) -> bool:
    """Does ``min_app`` ask for the release ``first`` or a newer one?"""
    from carassistant.sources import version_key

    return bool(min_app) and version_key(min_app) >= version_key(first)


def load(target: Path) -> tuple[bytes, Path | None]:
    if target.is_dir():
        return (target / "plugin.json").read_bytes(), target
    return target.read_bytes(), None


CHANGELOG = re.compile(r"CHANGELOG(\.[a-z]{2,3}(-[A-Za-z0-9]{2,8})?)?\.md")


def changelog_notes(folder: Path, version: str) -> list[str]:
    """What the window that opens on *Update available* will show of this package: its changelog (docs/sources.md, "The changelog of a package")."""
    from carassistant import changelog
    from carassistant.sources import is_newer

    files = sorted(p for p in folder.iterdir() if p.is_file() and CHANGELOG.fullmatch(p.name))
    if not files:
        return [
            "No CHANGELOG.md: the update window says 'No changelog available for this package'. A file next to plugin.json is read when it opens."
        ]
    notes = []
    if not any(p.name == "CHANGELOG.md" for p in files):
        notes.append("CHANGELOG.md (the plain one) is missing: every language without a file of its own sees 'No changelog available'.")
    for file in files:
        found = changelog.versions(file.read_text(encoding="utf-8", errors="replace"))
        if not found:
            notes.append(
                f"{file.name}: no sections per version ('## 1.2.0 - 2026-11-20'): the app shows the text as a whole, not only what is new."
            )
        elif version and not any(not is_newer(v, version) and not is_newer(version, v) for v in found):
            notes.append(f"{file.name}: no section for version {version}: the update window has nothing to say about this version.")
    return notes


DISPLAY_PAGE_KEYS = {"id", "kind", "manage", "title", "l10n", "icon", "columns", "live", "history_route", "items_route", "items", "empty", "groups", "rows_page", "hidden", "color_field", "needs_plugin"}
DISPLAY_ITEM_KEYS = {
    "id", "label", "shape", "signal", "data", "icon", "unit", "decimals", "max", "max_signal", "max_data", "min", "warn", "danger", "unverified", "history", "link", "l10n", "group", "animate",
}  # fmt: skip


def display_notes(data: dict, manifest: dict) -> list[str]:
    """What the app drops or changes without a word on a page of the kind ``display`` (addons._display_page): said here (docs/integrations.md)."""
    out: list[str] = []
    pages = [p for p in data.get("pages") or [] if isinstance(p, dict)]
    ids = {p.get("id"): p for p in pages}
    for page in pages:
        if page.get("kind") != "display":
            continue
        where = f"page '{page.get('id')}'"
        for key in sorted(set(page) - DISPLAY_PAGE_KEYS):
            out.append(
                f"{where}: the key '{key}' is not read on a display page - dropped (a typo? known: {', '.join(sorted(DISPLAY_PAGE_KEYS))})."
            )
        if "columns" in page and page["columns"] not in (1, 2, 3):
            out.append(f"{where}: 'columns' is 1, 2 or 3 - anything else is dropped (as many as fit).")
        live = page.get("live")
        if live is not None and not (
            isinstance(live, dict)
            and (
                live.get("data") in connectors.READABLE
                or (isinstance(live.get("signal"), str) and addons.SIGNAL.match(live["signal"]))
            )
        ):
            out.append(f'{where}: \'live\' needs {{"data": "ignition"}} (an official yes / no channel) or {{"signal": "<name>"}} - dropped.')
        for key in ("history_route", "items_route"):
            if key in page and not addons._route(page[key]):
                out.append(f"{where}: '{key}' must be a path such as /name/file.json - dropped.")
        routes = (data.get("service") or {}).get("routes") or []
        has_service = bool(routes)
        for key in ("history_route", "items_route"):
            route = addons._route(page.get(key))
            for r in routes:
                if route and isinstance(r, dict) and route.startswith(str(r.get("prefix"))) and r.get("public"):
                    out.append(f"{where}: '{key}' lies under the PUBLIC route {r['prefix']} - the app never reads a page's data from a public route (open to everybody); make it public: false.")
            if route and not has_service:
                out.append(
                    f"{where}: '{key}' is answered by a SERVICE of a plugin of the same car with that route prefix - this package has none, so make sure the plugin of the car has it."
                )
        items = [i for i in page.get("items") or [] if isinstance(i, dict)]
        per_group: dict[str, int] = {}
        for i in items:
            per_group[str(i.get("group") or "")] = per_group.get(str(i.get("group") or ""), 0) + 1
        for name, count in per_group.items():
            if count > addons.MAX_DISPLAY_ITEMS:
                out.append(f"{where}: {count} items{' in the group ' + repr(name) if name else ''} - only the first {addons.MAX_DISPLAY_ITEMS} are shown.")
        known = {g.get("id") for g in page.get("groups") or [] if isinstance(g, dict)}
        for name in per_group:
            if name and known and name not in known:
                out.append(f"{where}: an item names the group '{name}' that 'groups' does not list - it becomes the last tab with its id as title.")
        if (page.get("icon") or "") and page["icon"] not in icons.ICONS:
            out.append(
                f"{where}: the icon '{page['icon']}' is not in the app's set (python tools/check_plugin.py --icons) - none is shown."
            )
        for item in items:
            name = f"{where}, item '{item.get('id')}'"
            for key in sorted(set(item) - DISPLAY_ITEM_KEYS):
                out.append(f"{name}: the key '{key}' is not read - dropped (a typo? known: {', '.join(sorted(DISPLAY_ITEM_KEYS))}).")
            if not (item.get("signal") or item.get("data")):
                out.append(f"{name}: needs 'signal' or 'data' - the item is dropped.")
            if item.get("signal") and item.get("data"):
                out.append(f"{name}: 'signal' and 'data' together - only 'signal' is used.")
            if isinstance(item.get("label"), str) and len(item["label"]) > 40:
                out.append(f"{name}: the label is cut at 40 characters.")
            for lang, own in (item.get("l10n") or {}).items():
                if isinstance(own, dict) and isinstance(own.get("label"), str) and len(own["label"]) > 40:
                    out.append(f"{name}: the label in '{lang}' is cut at 40 characters.")
            if item.get("icon") and item["icon"] not in icons.ICONS:
                out.append(f"{name}: the icon '{item['icon']}' is not in the app's set - the gauge is shown.")
            shape = item.get("shape") or "number"
            if shape != "number":
                limits = [k for k in ("max", "max_signal", "max_data") if k in item]
                if not limits:
                    out.append(f"{name}: a {shape} without 'max' / 'max_signal' / 'max_data' fills as a percentage (limit 100).")
                if len(limits) > 1:
                    out.append(
                        f"{name}: {' and '.join(limits)} together - the value from max_signal / max_data wins when it is there, 'max' stays the fallback."
                    )
                lo, hi = item.get("min", 0), item.get("max")
                if isinstance(hi, int | float) and isinstance(lo, int | float) and lo >= hi:
                    out.append(f"{name}: 'min' ({lo}) is not below 'max' ({hi}) - the item cannot fill.")
                warn, danger = item.get("warn"), item.get("danger")
                for label, val in (("warn", warn), ("danger", danger)):
                    if val is not None and not (isinstance(val, int | float) and not isinstance(val, bool) and 0 < val < 1):
                        out.append(f"{name}: '{label}' is a share between 0 and 1 (0.8 = from 80 %) - dropped.")
                if isinstance(warn, int | float) and isinstance(danger, int | float) and danger <= warn:
                    out.append(f"{name}: 'danger' ({danger}) is not above 'warn' ({warn}) - the item turns red before it turns yellow.")
            elif item.get("warn") is not None or item.get("danger") is not None or "min" in item or "max" in item:
                out.append(f"{name}: a number has no ring or bar - 'min', 'max', 'warn' and 'danger' do nothing there.")
            hist = item.get("history")
            if hist is True and not item.get("signal"):
                out.append(
                    f"{name}: 'history': true takes the signal name as the series - this item has none; give the series name as text."
                )
            if isinstance(hist, str) and not addons.SIGNAL.match(hist):
                out.append(f"{name}: the series name '{hist}' is a-z, digits, _ and . (a letter first, at most 64) - dropped.")
            if hist and not page.get("history_route"):
                out.append(f"{name}: 'history' draws nothing without 'history_route' on the page.")
            link = item.get("link")
            if isinstance(link, dict) and "app" in link:
                if link["app"] not in addons.APP_LINKS:
                    out.append(f"{name}: link.app '{link['app']}' is unknown - dropped. Pages of the app: {', '.join(addons.APP_LINKS)}.")
            elif isinstance(link, dict):
                target = ids.get(link.get("page"))
                if target is None:
                    out.append(f"{name}: link.page '{link.get('page')}' is no page of this package.")
                elif target.get("kind") not in ("frame", "chart"):
                    out.append(
                        f"{name}: link.page '{link.get('page')}' is neither a frame nor a chart page - a tap leads there, but only those can show the value in big."
                    )
                key = link.get("key")
                if key and hist is None and (target or {}).get("kind") != "chart":
                    out.append(f"{name}: link.key without 'history' - the big view has no series to open.")
                if key and (not isinstance(key, str) or not addons.SIGNAL.match(key) or len(key) > 40):
                    out.append(f"{name}: link.key must be a series name (a-z, digits, _ and ., at most 40) - it is left out.")
            elif link is not None:
                out.append(f'{name}: \'link\' is {{"app": "<page of the app>"}} or {{"page": "<id of a frame page>", "key": "<series>"}} - dropped.')
    return out


def check(target: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    try:
        raw, folder = load(target)
    except OSError as exc:
        return [f"Cannot read {target}: {exc}"], []
    text = raw
    if raw[:2] == b"PK":
        with zipfile.ZipFile(target) as z:
            text = z.read("plugin.json")
    try:
        data = json.loads(text)
    except ValueError as exc:
        return [f"plugin.json is not valid JSON: {exc}"], []
    for key in sorted(set(data) - KNOWN):
        notes.append(f"Unknown key '{key}' in plugin.json - ignored by the app (a typo?). Known keys: {', '.join(sorted(KNOWN))}")

    # texts the app cuts without a word (addons._text): say so here
    def long_texts(node, where: str) -> None:
        """Warn about a label / help that is longer than the app keeps (also inside l10n)."""
        if isinstance(node, dict):
            for key, limit in (("label", 60), ("help", 300), ("group", 40)):
                value = node.get(key)
                if isinstance(value, str) and len(" ".join(value.split())) > limit:
                    notes.append(
                        f"{where}: '{key}' has {len(' '.join(value.split()))} characters - the app keeps {limit} and cuts the rest ({value[:30]}...)"
                    )
            if node.get("type") == "tab" and isinstance(node.get("label"), str) and len(node["label"]) > 40:
                notes.append(f"{where}: the label of a tab is cut at 40 characters")
            for k, v in node.items():
                long_texts(v, f"{where}.{k}" if k != "settings" else where)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                long_texts(v, where)

    long_texts({k: data[k] for k in ("settings", "pages", "l10n") if k in data}, "plugin.json")

    # the look of the settings page (docs/plugin-design.md): notes only, nothing is refused
    from carassistant import icons as _icons

    fields = [f for f in data.get("settings", []) if isinstance(f, dict)]
    tab_fields: list[list[dict]] = [[]]
    for f in fields:
        if f.get("type") == "tab":
            tab_fields.append([])
        else:
            tab_fields[-1].append(f)
        if f.get("type") == "tab" and f.get("icon") and f["icon"] not in _icons.ICONS:
            notes.append(
                f"settings: the icon '{f['icon']}' of tab '{f.get('id', '')}' is not in the app's set - it is dropped (docs/plugin-design.md)"
            )
        if f.get("type") in ("section", "group") and f.get("icon") and f["icon"] not in _icons.ICONS:
            notes.append(f"settings: the icon '{f['icon']}' of '{f.get('label', '')}' is not in the app's set - it is dropped")
        help_text = f.get("help")
        if (
            f.get("type") not in ("tab", "section", "group", "info")
            and isinstance(help_text, str)
            and len(" ".join(help_text.split())) > 120
        ):
            notes.append(
                f"settings: the hint of '{f.get('key', f.get('label', ''))}' has {len(' '.join(help_text.split()))} characters - one short hint (about 120), the rest into your manual page (docs/plugin-design.md)"
            )
    for i, group in enumerate(tab_fields):
        shown = [f for f in group if f.get("type") not in ("section", "info")]
        if group and i > 0 and group[0].get("type") == "section":
            notes.append("settings: a tab starts with a section - the tab's name already is the heading (docs/plugin-design.md)")
        if len([f for f in shown if f.get("type") != "group"]) > 8 and not any(f.get("type") == "group" for f in group):
            notes.append(
                "settings: a tab holds more than about eight fields without a group - fold the rare ones into a 'group' or split the tab"
            )
    try:
        manifest = addons.parse_package(raw)
    except addons.AddonError as exc:
        errors.append(i18n.EN.get(f"{exc}", str(exc)))
        return errors, notes
    if (
        "kind" in data and data["kind"] not in addons.KINDS
    ):  # a typo would make an integration (no token) a plugin (with one) without a word
        errors.append(f"kind is {data['kind']!r}: it must be one of {', '.join(addons.KINDS)} - the app would read it as 'plugin'.")
    if folder is not None and folder.name != manifest["id"]:
        errors.append(f"The folder is called '{folder.name}' but the id is '{manifest['id']}': in a source they must be the same.")
    if not data.get("description"):
        notes.append("No description: the tile shows nothing under the name.")
    if not data.get("version"):
        notes.append("No version: updates cannot be offered.")
    if "min_app" in data and not addons.clean_min_app(data["min_app"]):
        errors.append(
            f'min_app is {data["min_app"]!r}: write the oldest Car Assistant the package runs on as a number like "0.7.22" - the app would read it as none.'
        )
    if folder is not None:
        notes += changelog_notes(folder, str(data.get("version", "")))
    wanted = data.get("import")
    if wanted is not None:
        if "import" not in manifest:
            notes.append("import: the app drops it - only an integration with pages can offer an import.")
        for name in manifest.get("import") or []:
            if name not in codingimport.IMPORTERS:
                notes.append(
                    f"import: the app has no reader '{name}' (it has: {', '.join(sorted(codingimport.IMPORTERS))}) - no Import button for it."
                )
    if "emergency" in data and "emergency" not in manifest:
        notes.append(
            "emergency: the app drops it - only an integration with a page of kind 'emergency' or 'checklist' carries the data of an emergency card (docs/emergency.md)."
        )
    for page in data.get("pages") or []:
        if isinstance(page, dict) and page.get("kind") in addons.DRAWN_KINDS and not manifest.get("emergency", {}).get("regions"):
            notes.append(
                f"pages: '{page.get('id')}' is drawn by the app from the regions of the package ('emergency'.'regions'), and there are none."
            )
    notes += display_notes(data, manifest)
    if data.get("icon") and data["icon"] not in icons.ICONS:
        notes.append(f"Icon '{data['icon']}' is not in the icon set (docs/icons.md) - the default icon is shown.")
    if not data.get("icon"):
        notes.append("No icon: the default (plug / puzzle piece) is shown. Pick one from docs/icons.md.")
    if not manifest.get("l10n"):
        notes.append("No translations (l10n): the texts are shown as written in every language.")
    keys = [f["key"] for f in manifest.get("settings", [])]
    for key in {k for k in keys if keys.count(k) > 1}:
        errors.append(f"Setting key '{key}' is used twice.")
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if isinstance(field, dict) and field.get("type") not in (None, *addons.FIELD_TYPES):
            notes.append(
                f"Setting '{field.get('key')}': the type '{field.get('type')}' is unknown (becomes text). Types: {', '.join(addons.FIELD_TYPES)}"
            )

    def tested(cond) -> list[str]:  # every setting a (cleaned) condition looks at
        if not cond:
            return []
        if "all" in cond or "any" in cond:
            return [k for part in cond.get("all", cond.get("any", [])) for k in tested(part)]
        return [cond["key"]]

    for field in manifest.get("settings", []):
        for other in tested(field.get("show_if")):
            if other not in keys:
                errors.append(f"Setting '{field['key']}': show_if refers to '{other}', which is not a setting.")
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if not isinstance(field, dict):
            continue
        for col in field.get("columns", []) if isinstance(field.get("columns"), list) else []:
            kind = col.get("type") if isinstance(col, dict) else None
            if kind is not None and kind not in addons.LIST_COLUMN_TYPES:
                notes.append(
                    f"Setting '{field.get('key')}': the column type '{kind}' is unknown (becomes text). Types: {', '.join(addons.LIST_COLUMN_TYPES)}"
                )
            elif kind == "select" and not addons._options(col):
                notes.append(f"Setting '{field.get('key')}': the select column '{col.get('key')}' has no usable options (becomes text).")
        if field.get("value_options") is not None and field.get("type") == "list" and not addons._options(field, "value_options"):
            notes.append(
                f"Setting '{field.get('key')}': value_options has no usable choice (the value stays a text field). A value needs 1 to 40 characters and no comma."
            )
        if field.get("type") == "value":
            if field.get("format") is not None and field.get("format") not in addons.VALUE_FORMATS:
                notes.append(
                    f"Setting '{field.get('key')}': format '{field.get('format')}' is unknown (ignored). Formats: {', '.join(addons.VALUE_FORMATS)}"
                )
            if field.get("state") is not None and not addons._value_states(field.get("state")):
                notes.append(
                    f"Setting '{field.get('key')}': state has no usable level (levels: {', '.join(addons.VALUE_LEVELS)}, each a list of texts)."
                )
    cleaned = {f["key"]: f for f in manifest.get("settings", [])}
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if (
            isinstance(field, dict)
            and field.get("show_if") is not None
            and field.get("key") in cleaned
            and "show_if" not in cleaned[field["key"]]
        ):
            notes.append(
                f"Setting '{field['key']}': show_if cannot be used and is ignored, the setting is always shown "
                "(a test is {key, equals | not | in | not_in | has}; put tests together with any / all, at most 8, three levels deep)."
            )
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if (
            isinstance(field, dict)
            and field.get("type") in addons.CHOICE
            and field.get("key")
            and not any(f["key"] == field["key"] and f["type"] in addons.CHOICE for f in manifest.get("settings", []))
        ):
            notes.append(
                f"Setting '{field['key']}': a choice needs 'options' (each with a 'value' without a comma) - it became a text field."
            )
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if (
            isinstance(field, dict)
            and field.get("type") == "bool"
            and field.get("default") is not None
            and not isinstance(field["default"], bool)
            and field["default"] not in ("0", "1")
        ):
            notes.append(
                f"Setting '{field.get('key')}': a switch starts on with default true / \"1\" and off with false / \"0\"; '{field['default']}' counts as off."
            )
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if not (isinstance(field, dict) and field.get("type") == "interfaces"):
            continue
        kept = next((f.get("offers") or [] for f in manifest.get("settings", []) if f["key"] == field.get("key")), [])
        lost = [str(x) for x in field.get("offers") or [] if isinstance(field.get("offers"), list) and x not in kept]
        if lost:
            notes.append(
                f"Setting '{field.get('key')}': 'offers' lists names that are not fields of the Plugin API and were left out: {', '.join(dict.fromkeys(lost))} (see docs/api.md; not measured_at)."
            )
        if manifest.get("bridge"):
            notes.append(
                f"Setting '{field.get('key')}': a plugin with 'bridge' takes what the person binds, so a menu of interfaces changes nothing there."
            )
    for field in data.get("settings", []) if isinstance(data.get("settings"), list) else []:
        if not (isinstance(field, dict) and field.get("type") == "items"):
            continue
        name = field.get("key")
        kept = next((f for f in manifest.get("settings", []) if f["key"] == name), None)
        if kept is None or kept["type"] != "items":
            notes.append(
                f"Setting '{name}': a setting of the type 'items' needs rows in 'catalog' (or 'custom' with fields); without them it becomes a plain text field."
            )
            continue
        rows = [r for r in field.get("catalog") or [] if isinstance(r, dict)]
        if len(rows) != len(kept["catalog"]):
            notes.append(
                f"Setting '{name}': some rows of 'catalog' were dropped - an id is a-z, digits and _, starts with a letter, at most 32 characters, each id once."
            )
        for row, got in zip((r for r in rows if r.get("id") in {k["id"] for k in kept["catalog"]}), kept["catalog"], strict=False):
            if len(field.get("fields") or []) + len(row.get("fields") or []) != len(
                got["fields"]
            ):  # (the shared fields of the setting and the own ones of the row)
                notes.append(
                    f"Setting '{name}', row '{got['id']}': some 'fields' were dropped - a key is a-z, digits and _ (not 'on' or 'id'), each once, at most {items.MAX_FIELDS} fields."
                )
            if row.get("interface") and "interface" not in got:
                notes.append(
                    f"Setting '{name}', row '{got['id']}': 'interface' is not a field of the Plugin API and was left out (see docs/api.md; not measured_at)."
                )
        if manifest.get("bridge") and any(r.get("interface") for r in kept["catalog"]):
            notes.append(
                f"Setting '{name}': a plugin with 'bridge' takes what the person binds, so an 'interface' of a row changes nothing there."
            )
        if field.get("include") and kept.get("include") != field.get("include"):
            notes.append(
                f"Setting '{name}': 'include' was left out, both lists are drawn on their own - it needs 'custom' and 'sortable' here (no 'catalog'), a catalogue without 'group', 'custom' and 'sortable' there, the same tab and no 'show_if' (see docs/plugins.md)."
            )
        custom = kept.get("custom") or {}
        if (
            custom.get("name") is False
            and any(fd["type"] in ("value", "interface") for fd in custom.get("fields", []))
            and not any(fd["key"] == "label" and fd["type"] == "text" for fd in custom.get("fields", []))
        ):
            notes.append(
                f"Setting '{name}': own rows make channels of their own, and every channel needs a name - drop 'custom.name: false' or add a text field 'label'."
            )
        own = custom.get("fields", [])
        if any(fd["type"] == "interface" for fd in own) and not any(
            fd["type"] in ("text", "number", "select") and fd["key"] not in NO_SOURCE for fd in own
        ):
            notes.append(
                f"Setting '{name}': the person picks a channel in an own row, but no field says WHERE its value comes from - add a text or select field "
                f"'source' (unless the name of the row already says it; {CHANNEL_BUILDER})."
            )
        if (
            any(fd["type"] == "value" for r in kept["catalog"] for fd in r["fields"])
            or any(fd["type"] == "value" for fd in custom.get("fields", []))
            or custom.get("name") is False
        ) and not app_from(manifest.get("min_app", ""), "0.8.1"):
            notes.append(
                f"Setting '{name}': a 'value' line in a row and 'custom.name: false' came after the type 'items' itself - an older Car Assistant draws an input / a name field instead; set 'min_app' to the first release that has them (see the changelog)."
            )
        if not manifest.get("min_app"):
            picks = any(fd["type"] == "interface" for fd in own)
            notes.append(
                f"Setting '{name}': the type 'items' needs a Car Assistant that knows it - an older one shows a plain text field; set 'min_app' "
                f"({CHANNEL_BUILDER if picks else 'docs/plugins.md'})."
            )
    asked = data.get("downloads") if isinstance(data.get("downloads"), list) else []
    if len(asked) != len(manifest.get("downloads", [])):
        notes.append(
            "Some 'downloads' were dropped: a path must start with one of the service routes (service.routes[].prefix) and use plain characters, "
            "and a 'when' must be readable (setup, token, downloaded, or a setting of yours with equals / set / not / in / not_in / has - see docs/plugins.md)."
        )
    for item in asked:
        icon = item.get("icon") if isinstance(item, dict) else None
        if icon is not None and not (isinstance(icon, str) and icon in icons.ICONS):
            notes.append(
                f"Download '{str(item.get('label') or item.get('path'))[:30]}': the icon '{str(icon)[:30]}' is not in the icon set (docs/icons.md) - "
                "the arrow down is shown."
            )
    asked_buttons = data.get("buttons") if isinstance(data.get("buttons"), list) else []
    kept_buttons = {b["id"] for b in manifest.get("buttons", [])}
    lost = [
        str(b.get("id") if isinstance(b, dict) else b)[:30]
        for b in asked_buttons
        if not isinstance(b, dict) or b.get("id") not in kept_buttons
    ]
    apart = addons.PER_UNIT | addons.SESSION  # (those sit on the Diagnosis page: they take no room on the tile or in the settings)
    counted = [b for b in asked_buttons if not isinstance(b, dict) or (b.get("command") not in apart and b.get("place") != "row")]
    live = [b["command"] for b in manifest.get("buttons", []) if b.get("command") in addons.SESSION]
    from carassistant.sources import version_key

    if live and version_key(addons.clean_min_app(data.get("min_app")) or "0") < version_key("0.9.6"):
        notes.append(
            f"The commands of a live connection ({', '.join(live)}) need 'min_app' \"0.9.6\": an older app drops the command and shows the button on the tile, "
            "where one tap sends it without a question."
        )
    if lost or len(counted) > addons.MAX_BUTTONS + addons.MAX_SETTINGS_BUTTONS:
        notes.append(
            f"Buttons dropped: {', '.join(lost) or 'the ones after the ninth'} - a button needs a unique id (a-z0-9_-), a label and EITHER a 'page' "
            f"(the id of one of your frame pages) OR an 'action' (a route under a NON-public service route prefix); a 'when' must be readable "
            f"(setup, token, downloaded, or a setting of yours with equals / set / not / in / not_in / has); at most {addons.MAX_BUTTONS} on the tile "
            f"and {addons.MAX_SETTINGS_BUTTONS} with 'place': 'settings'."
        )
    for kind in ("files", "bundles"):
        for item in data.get(kind) if isinstance(data.get(kind), list) else []:
            if (
                isinstance(item, dict)
                and item.get("installed")
                and item.get("installed") not in {x.get("installed") for x in manifest.get(kind, [])}
            ):
                notes.append(
                    f"'{item.get('name')}': 'installed' must be the key of a 'value' setting (or one with 'service_writable') - the version on the car "
                    "could never be reported, so it was dropped."
                )
    setup = data.get("setup") if isinstance(data.get("setup"), dict) else {}
    asked_flow = setup.get("flow") if isinstance(setup.get("flow"), list) else []
    kept_flow = {st["id"] for st in (manifest.get("setup") or {}).get("flow", [])}
    lost = [
        str(st.get("id") if isinstance(st, dict) else st)[:30]
        for st in asked_flow
        if not isinstance(st, dict) or st.get("id") not in kept_flow
    ]
    if lost or len(asked_flow) > addons.MAX_FLOW:
        notes.append(
            f"Set-up steps dropped: {', '.join(lost) or 'the ones after the twelfth'} - a step needs a unique id (a-z0-9_), a 'type' ({', '.join(addons.FLOW_TYPES)}) "
            "and what its type needs: form = 'settings'; check / download = an 'action' under a NON-public route prefix; page = the id of a frame page; "
            "requirements = 'requires' or 'filled'."
        )
    kept_inputs = {st["id"]: {f["key"] for f in st.get("inputs", [])} for st in (manifest.get("setup") or {}).get("flow", [])}
    for st in asked_flow:
        if not (isinstance(st, dict) and isinstance(st.get("inputs"), list) and st.get("id") in kept_flow):
            continue
        gone = [
            str(i.get("key") if isinstance(i, dict) else i)[:30]
            for i in st["inputs"]
            if not isinstance(i, dict) or i.get("key") not in kept_inputs[st["id"]]
        ]
        if st.get("type") != "check":
            notes.append(f"Step '{st['id']}': 'inputs' belong to a step of type check - they are ignored here.")
        elif gone:
            notes.append(
                f"Step '{st['id']}': the one-time input(s) {', '.join(gone)} were dropped - an input needs its own key (not the key of a setting), "
                f"a type of {', '.join(addons.INPUT_TYPES)}, and a step has at most {addons.MAX_INPUTS}."
            )
    types = {f["key"]: f["type"] for f in manifest.get("settings", [])}
    if data.get("connector") is not None and not manifest.get("connector"):
        if manifest.get("service") or data.get("kind") == "integration":
            notes.append("'connector' was dropped: it belongs to a plugin WITHOUT a service (the app itself runs it).")
        else:
            notes.append(f"'connector' was dropped: {addons.clean_connector(data.get('connector'), types)[1]}.")
    if data.get("bridge") is not None and not manifest.get("bridge"):
        if manifest.get("service") or manifest.get("connector") or data.get("kind") == "integration":
            notes.append(
                "'bridge' was dropped: it belongs to a plugin without a service and without a connector (the app itself reads Home Assistant)."
            )
        else:
            notes.append(f"'bridge' was dropped: {addons.clean_bridge(data.get('bridge'))[1]}.")
    if data.get("claims") is not None and not manifest.get("claims"):
        notes.append(
            "'claims' was left out: it is a list of fields of the Plugin API (docs/api.md), and not for a plugin with 'bridge' (that takes what the person binds)."
        )
    elif manifest.get("claims") and len(manifest["claims"]) != len(data.get("claims") or []):
        notes.append("Some names in 'claims' were left out: only fields of the Plugin API count (not measured_at).")
    for st in asked_flow:
        if isinstance(st, dict) and st.get("type") == "oauth" and st.get("id") not in kept_flow:
            spec, why = addons.clean_oauth(st.get("oauth"), types)
            if spec is None:
                notes.append(f"Step '{st.get('id')}' (type oauth) was dropped: {why}.")
    if setup.get("done_when") and not (manifest.get("setup") or {}).get("done_when"):
        notes.append(
            '\'setup.done_when\' could not be read and was ignored: use tests like {"token": true} or {"key": "<your setting>", "set": true}.'
        )
    if folder is not None and (manifest.get("files") or manifest.get("bundles")):
        index_entry = None
        index = folder.parent / "index.json"
        if index.is_file():
            index_entry = next((e for e in json.loads(index.read_text()).get("packages", []) if e.get("id") == manifest["id"]), None)
        for f in manifest.get("files", []):
            path = folder / f["path"]
            if not path.is_file():
                errors.append(f"File '{f['path']}' is listed under 'files' but is not in the folder.")
                continue
            blob = path.read_bytes()
            if len(blob) != f["size"] or hashlib.sha256(blob).hexdigest() != f["sha256"]:
                errors.append(
                    f"File '{f['name']}': size or sha256 in plugin.json does not match the file - run tools/build_plugin_package.py."
                )
            if index_entry is not None and not any(
                x.get("name") == f["name"] and x.get("sha256") == f["sha256"] and x.get("size") == f["size"]
                for x in index_entry.get("files") or []
            ):
                errors.append(
                    f"File '{f['name']}' is not in plugins/index.json with this sha256 and size - run tools/build_plugin_package.py."
                )
        known = {f["path"] for f in manifest.get("files", [])}
        for b in manifest.get("bundles", []):
            for e in b["entries"]:
                if e["from"] not in known and not (folder / e["from"]).is_file():
                    errors.append(f"Bundle '{b['name']}': '{e['from']}' is not a file of the package.")
        in_bundle = {e["from"] for b in manifest.get("bundles", []) for e in b["entries"]}
        reader = (manifest.get("service") or {}).get("files") == "read"
        for f in manifest.get("files", []):  # a hidden file nobody can use is a mistake
            if f.get("hidden") and f["name"] not in ("custom.css", "custom.js") and not reader and f["path"] not in in_bundle:
                notes.append(
                    f'File \'{f["name"]}\' is hidden, but nothing can use it: add "files": "read" to the service, or put it into a bundle.'
                )
        for f in manifest.get("files", []):  # own styles / code of the pages (customassets.py): checked the way the app will clean them
            if f["name"] == "custom.css":
                from carassistant import customassets

                text = (folder / f["path"]).read_text(encoding="utf-8", errors="replace") if (folder / f["path"]).is_file() else ""
                if len(text) > 200 and len(customassets.scope_css(text, manifest.get("id", "x"))) < len(text) * 0.5:
                    notes.append("custom.css: the app drops a lot of it (outside addresses, @import, position fixed / sticky, rules inside rules) - see docs/plugins.md.")
            if f["name"] in ("custom.css", "custom.js") and not manifest.get("pages"):
                notes.append(f"{f['name']} is loaded by the pages of the package only, and this package has no pages.")
        names = {f["name"] for f in manifest.get("files", [])} | {b["name"] for b in manifest.get("bundles", [])}
        for ref in re.findall(r"\{file:([^}]+)\}", data.get("docs", "") if isinstance(data.get("docs"), str) else ""):
            if ref not in names:
                errors.append(f"docs refers to {{file:{ref}}}, which is neither a file nor a bundle.")
    service = manifest.get("service")
    if service:
        if folder is None:
            notes.append("A service can only be checked in a folder (plugins/<id>/).")
        else:
            if not (folder / service["entry"]).is_file():
                errors.append(f"The service entry '{service['entry']}' is not in the folder.")
            for p in sorted(folder.rglob("*")):
                if (
                    p.is_file()
                    and p.name != "package.zip"
                    and p.suffix.lower() not in READABLE
                    and str(p.relative_to(folder)) not in {f["path"] for f in manifest.get("files", [])}
                ):
                    errors.append(f"{p.relative_to(folder)}: only text files and plain images are allowed in a package (no binaries).")
            for route in service["routes"]:
                if route["prefix"].split("/")[1] in {
                    "api",
                    "v",
                    "static",
                    "integrations",
                    "settings",
                    "account",
                    "sources",
                    "setup",
                    "vehicles",
                    "auth",
                    "media",
                    "healthz",
                }:
                    errors.append(f"Route {route['prefix']} would cover a page of the app.")
            zip_file = folder / "package.zip"
            index = folder.parent / "index.json"
            if not zip_file.is_file():
                (errors if index.is_file() else notes).append("package.zip is missing - run tools/build_plugin_package.py.")
            elif index.is_file():
                entry = next((e for e in json.loads(index.read_text()).get("packages", []) if e.get("id") == manifest["id"]), None)
                if entry is None or entry.get("sha256") != hashlib.sha256(zip_file.read_bytes()).hexdigest():
                    errors.append("The sha256 in index.json does not match package.zip - run tools/build_plugin_package.py again.")
    return errors, notes


def main() -> None:
    if sys.argv[1:] == ["--icons"]:  # the names an `icon` may have (plugin, tab, section, group)
        from carassistant import icons

        print("\n".join(sorted(icons.ICONS)))
        return
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    errors, notes = check(Path(sys.argv[1]))
    for n in notes:
        print(f"note:  {n}")
    for e in errors:
        print(f"ERROR: {e}")
    print("OK - the package can be read." if not errors else f"{len(errors)} problem(s).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
