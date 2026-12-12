"""The plugin workshop: a page for the people who write plugins. On the left the text of a ``plugin.json``, on the right the settings page that the app would draw
from it - live, with the same code as the real page (``addons.parse_package`` for the checking, ``_addon_fields.html`` for the drawing). Nothing is saved, nothing is
installed, nothing runs: the text is read and drawn, and the answer is a piece of a page.

The examples are plain dictionaries; ``tests/test_workshop.py`` reads every one of them with ``parse_package``, so an example that the app would refuse cannot be shipped.
"""

from __future__ import annotations

import json

from . import addons

MAX_TEXT = 100_000  # a package may be up to 90 000 bytes; the text of the editor is never longer

EXAMPLES: dict[str, dict] = {
    "minimal": {
        "id": "my-plugin",
        "kind": "plugin",
        "name": "My plugin",
        "version": "1.0.0",
        "description": "Shows the smallest page of settings.",
        "settings": [
            {"key": "name", "type": "text", "label": "Name", "placeholder": "Garage", "help": "A text the person types."},
            {"key": "interval", "type": "number", "label": "Every ... minutes", "default": 15, "min": 1, "max": 120},
            {
                "key": "mode",
                "type": "select",
                "label": "Mode",
                "default": "a",
                "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
            },
            {"key": "notify", "type": "bool", "label": "Tell me about changes", "default": True},
        ],
    },
    "tabs": {
        "id": "my-tabs",
        "kind": "plugin",
        "name": "Settings in tabs",
        "version": "1.0.0",
        "description": "What comes before the first tab is the tab General; then a tab with a heading and a fold group.",
        "settings": [
            {"key": "user", "type": "text", "label": "User name"},
            {"key": "pass", "type": "password", "label": "Password"},
            {"type": "section", "key": "sec_net", "label": "Connection", "help": "A heading with a short note."},
            {"key": "host", "type": "text", "label": "Address", "placeholder": "https://example.com"},
            {"type": "tab", "id": "more", "label": "More", "icon": "wrench"},
            {"type": "group", "key": "grp_adv", "label": "Advanced"},
            {"key": "timeout", "type": "number", "label": "Timeout (s)", "default": 10, "min": 1, "max": 60},
            {"key": "debug", "type": "bool", "label": "Keep a log"},
        ],
    },
    "items": {
        "id": "my-items",
        "kind": "plugin",
        "name": "A catalogue of rows",
        "version": "1.0.0",
        "description": "One window per row: No / Yes, and the fields only while it says Yes.",
        "settings": [
            {
                "key": "queries",
                "type": "items",
                "label": "Readings",
                "catalog": [
                    {
                        "id": "alpha",
                        "label": "Alpha",
                        "group": "First",
                        "help": "What it is.",
                        "default": True,
                        "fields": [
                            {"key": "address", "type": "text", "label": "Address", "required": True, "max_length": 40},
                            {"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 100, "step": 0.1, "default": 1},
                        ],
                    },
                    {
                        "id": "beta",
                        "label": "Beta",
                        "group": "Second",
                        "fields": [
                            {
                                "key": "mode",
                                "type": "select",
                                "label": "Mode",
                                "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
                            }
                        ],
                    },
                ],
                "custom": {
                    "label": "Own rows",
                    "max_rows": 5,
                    "fields": [{"key": "address", "type": "text", "label": "Address", "required": True}],
                },
            }
        ],
    },
    "status": {
        "id": "my-status",
        "kind": "plugin",
        "name": "Status lines",
        "version": "1.0.0",
        "description": "Lines the service fills in, and a note.",
        "settings": [
            {"type": "info", "key": "note", "label": "Good to know", "help": "A line of text between the settings."},
            {
                "key": "state",
                "type": "value",
                "label": "Connection",
                "default": "waiting",
                "state": {"ok": ["connected"], "warn": ["waiting"], "bad": ["failed"]},
            },
            {"key": "last", "type": "value", "label": "Last reading", "default": "-"},
            {"key": "on", "type": "bool", "label": "Read every hour", "default": True},
        ],
    },
}


def example_text(name: str) -> str:
    """The text of an example as the editor shows it."""
    return json.dumps(EXAMPLES[name], indent=2, ensure_ascii=False)


def _localised(manifest: dict, lang: str) -> dict:
    """The label, help and choices of the fields in the language of the page (the same rule as the real settings page, for what the workshop draws)."""
    out = []
    for f in manifest.get("settings", []):
        own = (f.get("l10n") or {}).get(lang) or {}
        f = {**f, **{k: v for k, v in own.items() if k in ("label", "help", "placeholder")}}
        if f.get("options"):
            f["options"] = [{**o, "label": ((o.get("l10n") or {}).get(lang) or {}).get("label", o["label"])} for o in f["options"]]
        if f.get("type") == "items":
            f = {**f, **addons.item_rows.localize(f, lang)}
        out.append(f)
    return {**manifest, "settings": out}


def preview(text: str, lang: str) -> dict:
    """Read the text as a ``plugin.json`` and make what the page needs: ``ok`` and the manifest with its tabs - or ``error`` (an i18n key) when the app would refuse it,
    and ``detail`` with the line and column when the text is no JSON at all. Never raises."""
    if not text.strip():
        return {"ok": False, "error": "ws.empty", "detail": ""}
    if len(text) > MAX_TEXT:
        return {"ok": False, "error": "addon.err_size", "detail": ""}
    try:
        json.loads(text)
    except ValueError as exc:
        return {"ok": False, "error": "ws.not_json", "detail": str(exc)[:160]}
    try:
        manifest = addons.parse_package(text.encode("utf-8"))
    except addons.AddonError as exc:
        return {"ok": False, "error": str(exc), "detail": ""}
    manifest = _localised(manifest, lang)
    shown = {f["key"]: f["default"] for f in manifest["settings"] if "key" in f and "default" in f}
    for f in manifest["settings"]:
        if f.get("type") == "items":
            shown[f["key"]] = addons.item_rows.defaults(f) or ""  # the rows that say "on" from the start, as a new install would
    return {
        "ok": True,
        "m": manifest,
        "shown": shown,
        "tabs": addons.settings_tabs(manifest["settings"], frozenset()),
        "counts": {"settings": len([f for f in manifest["settings"] if f.get("type") not in ("tab", "group", "section", "info")])},
    }
