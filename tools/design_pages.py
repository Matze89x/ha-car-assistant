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
    {"key": "link", "label": "Web address", "type": "url"},
    {"key": "notes", "label": "Notes", "type": "textarea"},
    {"key": "code", "label": "Access code", "type": "secret"},
]


def _l(de: str, pl: str, fr: str, key: str = "title") -> dict:
    return {"de": {key: de}, "pl": {key: pl}, "fr": {key: fr}}


def _diagrams(own: str) -> dict:
    """One page with every way a value can be drawn: rings, bars and plain numbers, each group behind its own inner tab."""

    def item(key, label, shape, group, icon, **more):
        return {"id": key, "label": label, "shape": shape, "group": group, "icon": icon, "signal": f"{own}.{key}", **more}

    return {
        "id": "diagrams",
        "kind": "display",
        "title": "Diagrams",
        "icon": "chart-line",
        "columns": 2,
        "groups": [
            {"id": "rings", "title": "Rings", "l10n": _l("Ringe", "Pierścienie", "Anneaux")},
            {"id": "bars", "title": "Bars", "l10n": _l("Balken", "Paski", "Barres")},
            {"id": "numbers", "title": "Numbers", "l10n": _l("Zahlen", "Liczby", "Chiffres")},
        ],
        "items": [
            item("filter", "Filter load", "ring", "rings", "gauge", unit="%", max=100, warn=0.7, danger=0.9, animate="sweep"),
            item("soot", "Soot", "ring", "rings", "engine", unit="g", max=24, warn=0.6, decimals=1, animate="sweep"),
            item("oil_temp", "Oil", "ring", "rings", "thermometer", unit="°C", min=40, max=150, warn=0.75, danger=0.9, animate="sweep"),
            item("tank", "Tank", "ring", "rings", "fuel", unit="%", max=100, animate="sweep"),
            item("adblue", "Additive", "ring", "rings", "water", unit="%", max=100, animate="sweep"),
            item("wear", "Brakes", "ring", "rings", "car-brake-alert", unit="%", max=100, warn=0.6, danger=0.85, animate="sweep"),
            item("boost_b", "Boost", "bar", "bars", "speedometer", unit="bar", max=2.5, decimals=2, animate="sweep"),
            item("throttle", "Throttle", "bar", "bars", "gauge", unit="%", max=100, animate="sweep"),
            item("coolant", "Coolant", "bar", "bars", "thermometer", unit="°C", min=40, max=130, warn=0.7, danger=0.85, animate="sweep"),
            item("volts", "Battery", "bar", "bars", "car-battery", unit="V", min=11, max=15, decimals=1, animate="sweep"),
            item("power", "Power", "bar", "bars", "lightning-bolt", unit="kW", max=150, animate="sweep"),
            item("torque", "Torque", "bar", "bars", "engine", unit="Nm", max=400, warn=0.9, animate="sweep"),
            item("rpm", "Revs", "number", "numbers", "speedometer", unit="rpm"),
            item("gear", "Gear", "number", "numbers", "cog"),
            item("trip", "This drive", "number", "numbers", "map-marker-distance", unit="km", decimals=1),
            item("usage", "Average use", "number", "numbers", "fuel", unit="l/100 km", decimals=1),
            item("outside", "Outside", "number", "numbers", "thermometer", unit="°C", decimals=1),
            item("hours", "Hours", "number", "numbers", "clock", unit="h", unverified=True),
        ],
        "l10n": _l("Diagramme", "Wykresy", "Diagrammes"),
    }


TILE_PAGES = [  # tiles that come from ROWS a plugin writes, each with a colour of its own; the list behind them is hidden
    {
        "id": "tiles",
        "kind": "display",
        "title": "Tiles",
        "icon": "view-dashboard",
        "columns": 2,
        "rows_page": "tile_rows",
        "color_field": "color",
        "items": [],
        "l10n": _l("Kacheln", "Kafelki", "Tuiles"),
    },
    {
        "id": "tile_rows",
        "title": "Tile rows",
        "item": "Row",
        "hidden": True,
        "fields": [
            {"key": k, "label": k.replace("_", " ").title(), "type": "text"}
            for k in ("key", "group", "group_title", "label", "value", "unit", "shape", "max", "icon", "color")
        ],
    },
]


def manifest(kind: str = "plugin") -> dict:
    """The package for a ``plugin`` or an ``integration``."""
    own = "design_pages" if kind == "plugin" else "design_pages_integration"  # own channels are named after the package (docs/channels.md)
    return {
        "id": "design-pages" if kind == "plugin" else "design-pages-integration",
        "kind": kind,
        "name": "Design pages",
        "version": "1.0.1",
        "icon": "view-dashboard",
        "description": "A made-up package: every kind of page the app can draw (entries, table, values, chart, manual).",
        "l10n": {
            "de": {"name": "Seiten-Muster", "description": "Ein erfundenes Paket: jede Art Seite, die die App zeichnen kann."},
            "pl": {"name": "Wzory stron", "description": "Wymyślony pakiet: każdy rodzaj strony, który aplikacja potrafi narysować."},
            "fr": {"name": "Modèles de pages", "description": "Un paquet inventé : chaque sorte de page que l'application sait dessiner."},
        },
        "pages": [
            {
                "id": "entries",
                "title": "Entries",
                "item": "Entry",
                "icon": "format-list-bulleted",
                "fields": ENTRY_FIELDS,
                "l10n": {"de": {"title": "Einträge"}, "pl": {"title": "Wpisy"}, "fr": {"title": "Entrées"}},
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
                "l10n": {"de": {"title": "Tabelle"}, "pl": {"title": "Tabela"}, "fr": {"title": "Tableau"}},
            },
            {
                "id": "values",
                "kind": "display",
                "title": "Values",
                "icon": "gauge",
                "columns": 2,
                "groups": [{"id": "main", "title": "Main"}, {"id": "more", "title": "More", "l10n": {"de": {"title": "Mehr"}, "pl": {"title": "Więcej"}, "fr": {"title": "Plus"}}}],
                "items": [
                    {
                        "id": "load",
                        "label": "Load",
                        "shape": "ring",
                        "signal": f"{own}.load",
                        "unit": "g",
                        "max_signal": f"{own}.load_max",
                        "warn": 0.8,
                        "group": "main",
                    },
                    {
                        "id": "boost",
                        "label": "Boost",
                        "shape": "bar",
                        "signal": f"{own}.boost",
                        "unit": "bar",
                        "max": 2.5,
                        "decimals": 1,
                        "group": "main",
                    },
                    {
                        "id": "speed",
                        "label": "Speed",
                        "shape": "number",
                        "data": "speed_kmh",  # the car has an official channel for it: attach to that first
                        "unit": "km/h",
                        "unverified": True,
                        "group": "more",
                    },
                ],
                "l10n": {"de": {"title": "Werte"}, "pl": {"title": "Wartości"}, "fr": {"title": "Valeurs"}},
            },
            _diagrams(own),
            *TILE_PAGES,
            {
                "id": "chart",
                "kind": "chart",
                "title": "Chart",
                "icon": "chart-line",
                "series": [
                    {"key": f"{own}.temp", "label": "Temperature", "unit": "°C", "l10n": {"de": {"label": "Temperatur"}, "pl": {"label": "Temperatura"}, "fr": {"label": "Température"}}},
                    {"key": f"{own}.volt", "label": "Voltage", "unit": "V", "l10n": {"de": {"label": "Spannung"}, "pl": {"label": "Napięcie"}, "fr": {"label": "Tension"}}},
                    {"key": f"{own}.revs", "label": "Revs", "unit": "rpm", "l10n": {"de": {"label": "Drehzahl"}, "pl": {"label": "Obroty"}, "fr": {"label": "Régime"}}},
                    {"key": f"{own}.speed", "label": "Speed", "unit": "km/h", "l10n": {"de": {"label": "Tempo"}, "pl": {"label": "Prędkość"}, "fr": {"label": "Vitesse"}}},
                ],
                "l10n": {"de": {"title": "Verlauf"}, "pl": {"title": "Przebieg"}, "fr": {"title": "Historique"}},
            },
            {
                "id": "manual",
                "kind": "text",
                "title": "Manual",
                "icon": "book-open-variant",
                "l10n": {"de": {"title": "Anleitung"}, "pl": {"title": "Instrukcja"}, "fr": {"title": "Mode d'emploi"}},
                "blocks": [
                    {"h": "How it works", "l10n": {"de": {"h": "So funktioniert es"}, "pl": {"h": "Jak to działa"}, "fr": {"h": "Comment ça marche"}}},
                    {
                        "p": "Every page here is only a description; the app draws it.",
                        "l10n": {
                            "de": {"p": "Jede Seite hier ist nur eine Beschreibung; die App zeichnet sie."},
                            "pl": {"p": "Każda strona tutaj jest tylko opisem; aplikacja ją rysuje."},
                            "fr": {"p": "Chaque page ici n'est qu'une description ; l'application la dessine."},
                        },
                    },
                    {
                        "list": ["Entries you write yourself", "Rows a plugin writes", "Values from the car"],
                        "l10n": {
                            "de": {"list": ["Einträge, die du selbst schreibst", "Zeilen, die ein Plugin schreibt", "Werte vom Auto"]},
                            "pl": {"list": ["Wpisy, które piszesz sam", "Wiersze, które zapisuje wtyczka", "Wartości z samochodu"]},
                            "fr": {"list": ["Des entrées que vous écrivez vous-même", "Des lignes qu'écrit un plugin", "Des valeurs de la voiture"]}
                        },
                    },
                    {
                        "link": {"url": "https://example.com/manual", "label": "Open the manual"},
                        "l10n": {"de": {"link": {"label": "Anleitung öffnen"}}, "pl": {"link": {"label": "Otwórz instrukcję"}}, "fr": {"link": {"label": "Ouvrir le mode d'emploi"}}},
                    },
                    {"button": "values"},
                    {
                        "note": "A framed hint.",
                        "level": "warn",
                        "l10n": {"de": {"note": "Ein Hinweis im Rahmen."}, "pl": {"note": "Wskazówka w ramce."}, "fr": {"note": "Une remarque encadrée."}},
                    },
                    {
                        "title": "More help",
                        "more": "This part folds open.",
                        "l10n": {
                            "de": {"title": "Mehr Hilfe", "more": "Dieser Teil klappt auf."},
                            "pl": {"title": "Więcej pomocy", "more": "Ta część się rozwija."},
                            "fr": {"title": "Plus d'aide", "more": "Cette partie se déplie."},
                        },
                    },
                ],
            },
        ],
        "buttons": [{"id": "values", "label": "Show the values", "icon": "gauge", "page": "values"}],
        **(_settings() if kind == "integration" else {}),
    }


def _settings() -> dict:
    """The settings of the integration: every kind of setting and row (``tools/design_variants.py``) and one reminder, which brings a card and a widget."""
    import design_variants

    fields = []
    for f in design_variants.manifest()["settings"]:
        f = dict(f)
        if f["type"] == "items":
            own_rows = f.get("custom")
            if own_rows:
                f["custom"] = {**own_rows, "fields": [x for x in own_rows["fields"] if x["type"] != "interface"]}
            f["catalog"] = [
                {**{k: v for k, v in row.items() if k != "interface"}, "fields": [x for x in row["fields"] if x["type"] != "interface"]}
                for row in f["catalog"]
            ]
        fields.append(f)
        if f["type"] == "tab" and f["id"] == "fields":
            fields.append({"key": "every_km", "type": "number", "label": "Remind me every … km", "default": 1000, "l10n": {"de": {"label": "Erinnern alle … km"}}})
    return {
        "settings": fields,
        "reminders": [
            {
                "id": "care",
                "title": "Care",
                "text_due": "Time for the example care.",
                "icon": "oil",
                "km_setting": "every_km",
                "l10n": {"de": {"title": "Pflege", "text_due": "Zeit für die Beispiel-Pflege."}},
            }
        ],
    }


def seed(conn, vehicle_id: int, kind: str = "integration") -> None:
    """Made-up values for every page of the installed package, so that there is something to look at (previews and pictures only)."""
    import math
    import time
    from datetime import UTC, datetime

    from carassistant import addons, pagemods, seriesdata

    pkg = manifest(kind)
    own = pkg["id"].replace("-", "_")
    pages = {p["id"]: p for p in addons.parse_package(json.dumps(pkg).encode())["pages"]}  # as the app reads them
    conn.execute("DELETE FROM module_rows WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, pkg["id"]))

    def add(page, **data):
        form = {k: ("1" if v is True else "" if v is False else str(v)) for k, v in data.items()}
        stored = pagemods.parse(pages[page], form)
        pagemods.add(conn, vehicle_id, pkg["id"], pages[page], {k: v.removesuffix(".0") if isinstance(v, str) else v for k, v in stored.items()})

    for name, addr, count, mode, on in (("Front lights", "09", 3, "a", True), ("Comfort", "46", 7, "b", True), ("Display", "17", 1, "a", False)):
        add("entries", name=name, addr=addr, count=count, since="2026-01-15", mode=mode, on=on, factory="00FF10", now="00FF30", notes="An example entry.")
    for name, count, mode, symbol, on in (
        ("Alpha", 12, "a", "gauge", True), ("Bravo", 4, "a", "fuel", True), ("Charlie", 31, "a", "alert", False),
        ("Delta", 8, "b", "thermometer", True), ("Echo", 2, "b", "car-battery", False), ("Foxtrot", 19, "b", "engine", True),
    ):
        add("table", name=name, count=count, since="2026-03-02", mode=mode, on=on, symbol=symbol)
    for key, label, value, unit, shape, icon, color in (
        ("front", "Doors", "closed", "", "number", "car-door", "ok"),
        ("service", "Service", "1200", "km", "number", "wrench", "info"),
        ("tyre", "Tyre pressure", "2.0", "bar", "bar", "car-tire-alert", "warn"),
        ("fault", "Fault memory", "2", "", "number", "alert", "danger"),
    ):
        add("tile_rows", key=key, label=label, value=value, unit=unit, shape=shape, max="3" if shape == "bar" else "", icon=icon, color=color, group="", group_title="")

    now = datetime.now(UTC).isoformat(timespec="seconds")
    values = {
        "load": 0.62, "load_max": 1.2, "boost": 1.4, "filter": 76, "soot": 9.5, "oil_temp": 96, "tank": 58, "adblue": 34, "wear": 88,
        "boost_b": 1.35, "throttle": 42, "coolant": 91, "volts": 14.2, "power": 68, "torque": 372, "rpm": 2150, "gear": "4", "trip": 23.6,
        "usage": 5.8, "outside": 8.5, "hours": 1520,
    }
    conn.executemany(
        "INSERT OR REPLACE INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,?,?)",
        [(vehicle_id, f"{own}.{k}", str(v), now) for k, v in values.items()],
    )
    conn.execute("DELETE FROM series_samples WHERE vehicle_id = ? AND series LIKE ?", (vehicle_id, f"{own}.%"))
    samples, end = [], int(time.time()) - 3600
    for drive in range(1, 4):
        start = end - (4 - drive) * 86400
        for i in range(120):
            w = math.sin(i / 9 + drive)
            for name, v in (("temp", 20 + 75 * min(1, i / 60) + 4 * w), ("volt", 14.1 + 0.3 * w), ("revs", 1800 + 900 * w), ("speed", max(0.0, 62 + 45 * math.sin(i / 17 + drive)))):
                samples.append({"series": f"{own}.{name}", "t": start + i * 10, "v": round(v, 2), "drive": drive})
    seriesdata.ingest(conn, vehicle_id, {"samples": samples})


SOURCE_MIN_APP = "0.8.22"  # the pages of a plugin, link and button blocks, table extras and ``confirm_off`` came with 0.8.22

if __name__ == "__main__":
    import sys

    # ``--source``: the package as the sources repository holds it (offered by the Developer add-on only: ``dev_only`` in its index), with the oldest app it needs
    print(
        json.dumps(
            {**manifest("integration" if "integration" in sys.argv else "plugin"), **({"min_app": SOURCE_MIN_APP if "integration" not in sys.argv else "0.9.2"} if "--source" in sys.argv else {})},
            indent=2,
            ensure_ascii=False,
        )
    )
