"""A made-up package whose PAGES show every kind of page the app can draw - one package for everyone who builds a plugin or an integration:

* **Entries** - a list of entries with every kind of field (text, number, date, choice, switch, hex, long text, secret);
* **Table** - the same entries as a read-only table, grouped, with sorting heads, a search box and a symbol per row (a plugin writes them through ``POST /api/v1/vehicles/{id}/modules/...``);
* **Values** - ``display``: a ring, a bar and a number, with limits, an own limit signal, an inner tab and the mark "unverified";
* **Chart** - ``chart``: the big view of two series over time;
* **Manual** - ``text``: headings, paragraphs, a list, a link (https) and a button of the package, in two languages.

The package is made for a plugin AND for an integration (``kind`` below): both draw the same pages with the same code. Nothing in it is a real car, brand or
person. ``tests/test_design_pages.py`` sees to it that every kind of page stays in it and none is dropped when the package is read.

To look at all of it: ``python tools/design_pages.py [plugin|integration] [--source] > plugin.json`` and upload the file as a package of a car.
"""

from __future__ import annotations

import json

ENTRY_FIELDS = [
    {"key": "name", "label": "Name", "type": "text", "required": True, "role": "title"},
    {"key": "addr", "label": "Address", "type": "hex", "role": "subtitle"},
    {"key": "count", "label": "Count", "type": "number", "help": "A whole number."},
    {"key": "since", "label": "Since", "type": "date"},
    {"key": "mode", "label": "Mode", "type": "select", "options": [{"value": "a", "label": "Mode A"}, {"value": "b", "label": "Mode B"}]},
    {"key": "on", "label": "Active", "type": "bool"},
    {"key": "factory", "label": "Factory (hex)", "type": "hex", "once": True},
    {"key": "now", "label": "Now (hex)", "type": "hex", "compare": "factory"},
    {"key": "notes", "label": "Notes", "type": "textarea"},
    {"key": "code", "label": "Access code", "type": "secret"},
]


def manifest(kind: str = "plugin") -> dict:
    """The package for a ``plugin`` or an ``integration``."""
    return {
        "id": "design-pages" if kind == "plugin" else "design-pages-integration",
        "kind": kind,
        "name": "Design pages",
        "version": "1.0.0",
        "icon": "view-dashboard",
        "description": "A made-up package: every kind of page the app can draw (entries, table, values, chart, manual).",
        "l10n": {"de": {"name": "Seiten-Muster", "description": "Ein erfundenes Paket: jede Art Seite, die die App zeichnen kann."}},
        "pages": [
            {
                "id": "entries",
                "title": "Entries",
                "item": "Entry",
                "icon": "format-list-bulleted",
                "fields": ENTRY_FIELDS,
                "l10n": {"de": {"title": "Einträge"}},
            },
            {
                "id": "table",
                "kind": "table",
                "title": "Table",
                "item": "Row",
                "group_by": "mode",
                "sort": True,
                "filter": True,
                "icon_field": "symbol",
                "icon": "table",
                "fields": [
                    *(f for f in ENTRY_FIELDS if f["key"] in ("name", "count", "since", "mode", "on")),
                    {"key": "symbol", "label": "Symbol", "type": "text", "help": "The name of an app icon, e.g. alert."},
                ],
                "l10n": {"de": {"title": "Tabelle"}},
            },
            {
                "id": "values",
                "kind": "display",
                "title": "Values",
                "icon": "gauge",
                "columns": 2,
                "groups": [{"id": "main", "title": "Main"}, {"id": "more", "title": "More", "l10n": {"de": {"title": "Mehr"}}}],
                "items": [
                    {
                        "id": "load",
                        "label": "Load",
                        "shape": "ring",
                        "signal": "demo.load",
                        "unit": "g",
                        "max_signal": "demo.load_max",
                        "warn": 0.8,
                        "group": "main",
                    },
                    {
                        "id": "boost",
                        "label": "Boost",
                        "shape": "bar",
                        "signal": "demo.boost",
                        "unit": "bar",
                        "max": 2.5,
                        "decimals": 1,
                        "group": "main",
                    },
                    {
                        "id": "speed",
                        "label": "Speed",
                        "shape": "number",
                        "signal": "demo.speed",
                        "unit": "km/h",
                        "unverified": True,
                        "group": "more",
                    },
                ],
                "l10n": {"de": {"title": "Werte"}},
            },
            {
                "id": "chart",
                "kind": "chart",
                "title": "Chart",
                "icon": "chart-line",
                "series": [
                    {"key": "demo.temp", "label": "Temperature", "unit": "°C", "l10n": {"de": {"label": "Temperatur"}}},
                    {"key": "demo.volt", "label": "Voltage", "unit": "V", "l10n": {"de": {"label": "Spannung"}}},
                ],
                "l10n": {"de": {"title": "Verlauf"}},
            },
            {
                "id": "manual",
                "kind": "text",
                "title": "Manual",
                "icon": "book-open-variant",
                "l10n": {"de": {"title": "Anleitung"}},
                "blocks": [
                    {"h": "How it works", "l10n": {"de": {"h": "So funktioniert es"}}},
                    {
                        "p": "Every page here is only a description; the app draws it.",
                        "l10n": {"de": {"p": "Jede Seite hier ist nur eine Beschreibung; die App zeichnet sie."}},
                    },
                    {
                        "list": ["Entries you write yourself", "Rows a plugin writes", "Values from the car"],
                        "l10n": {
                            "de": {"list": ["Einträge, die du selbst schreibst", "Zeilen, die ein Plugin schreibt", "Werte vom Auto"]}
                        },
                    },
                    {
                        "link": {"url": "https://example.com/manual", "label": "Open the manual"},
                        "l10n": {"de": {"link": {"label": "Anleitung öffnen"}}},
                    },
                    {"button": "values"},
                ],
            },
        ],
        "buttons": [{"id": "values", "label": "Show the values", "icon": "gauge", "page": "values"}],
    }


SOURCE_MIN_APP = "0.8.22"  # the pages of a plugin, link and button blocks, table extras and ``confirm_off`` came with 0.8.22

if __name__ == "__main__":
    import sys

    # ``--source``: the package as the sources repository holds it (offered by the Developer add-on only: ``dev_only`` in its index), with the oldest app it needs
    print(
        json.dumps(
            {**manifest("integration" if "integration" in sys.argv else "plugin"), **({"min_app": SOURCE_MIN_APP} if "--source" in sys.argv else {})},
            indent=2,
            ensure_ascii=False,
        )
    )
