"""Writes the picture book for plugin and integration authors: ``docs/plugin-gallery.md`` and ``docs/plugin-gallery.de.md`` (``python tools/plugin_gallery.py``;
``--check`` only compares, as the test does). Every pattern is a picture and the lines of ``plugin.json`` that make it: the source comes from the two
made-up packages (``tools/design_variants.py``: a settings page, ``tools/design_pages.py``: the pages), so it cannot drift from them. The pictures are made
by ``python tools/make_screenshots.py --only design-variants,design-pages``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import design_pages  # noqa: E402
import design_variants  # noqa: E402

# a tab of the settings page: (tab id, pictures, title EN, title DE, what it shows EN, what it shows DE)
SETTINGS = (
    ("fields", ("pattern-fields",), "Plain fields", "Einfache Felder",
     "Every plain kind of field once, each with its label and, where needed, one short help.",
     "Jede einfache Feldart einmal, jede mit Bezeichnung und, wo nötig, einer kurzen Hilfe."),
    ("choices", ("pattern-choices",), "Choices", "Auswahl",
     "One of several (list, round choices, a bar), several of several, and the menu of the channels of the Plugin API.",
     "Eins von mehreren (Liste, runde Auswahl, Leiste), mehrere von mehreren und das Menü der Kanäle der Plugin-API."),
    ("switches", ("pattern-switches",), "Switches", "Schalter",
     "Switches in a row, one line between two of them; a field can show only while another one is on (`show_if`).",
     "Schalter untereinander, eine Linie zwischen zweien; ein Feld kann erst erscheinen, wenn ein anderes an ist (`show_if`)."),
    ("two", ("pattern-two",), "Two columns", "Zwei Spalten",
     "A tab with `\"columns\": 2`: two columns from tablet width on, one on a phone.",
     "Ein Reiter mit `\"columns\": 2`: ab Tablet-Breite zwei Spalten, auf dem Telefon eine."),
    ("status", ("pattern-status",), "Status and folds", "Status und Klappen",
     "A heading with a short explanation, values only your plugin sets, and a fold with fields in it.",
     "Eine Überschrift mit kurzer Erklärung, Werte, die nur dein Plugin setzt, und eine Klappe mit Feldern darin."),
    ("rows", ("pattern-rows", "pattern-folding"), "Rows and lists", "Zeilen und Listen",
     "A list with an extra cell, and a catalogue of rows with channels, own rows and rows that fold.",
     "Eine Liste mit zusätzlicher Zelle und ein Katalog aus Zeilen mit Kanälen, eigenen Zeilen und klappbaren Zeilen."),
)

# a page: (page id, pictures, title EN, title DE, what it shows EN, what it shows DE)
PAGES = (
    ("entries", ("pages-entries",), "Entries", "Einträge",
     "A list of entries the person adds, with every kind of field.",
     "Eine Liste von Einträgen, die die Person anlegt, mit jeder Feldart."),
    ("table", ("pages-table",), "Table", "Tabelle",
     "A read-only table, grouped, with sorting heads, a search box and a symbol per row.",
     "Eine Tabelle nur zum Lesen, gruppiert, mit Sortierung, Suchfeld und einem Symbol je Zeile."),
    ("values", ("pages-values",), "Values", "Werte",
     "A ring, a bar and a number, with limits and an inner tab (`display`).",
     "Ring, Balken und Zahl mit Grenzwerten und innerem Reiter (`display`)."),
    ("diagrams", ("pages-rings", "pages-bars", "pages-numbers"), "Rings, bars, numbers", "Ringe, Balken, Zahlen",
     "Every way a value can be drawn, each group behind its own inner tab.",
     "Jede Art, einen Wert zu zeichnen, jede Gruppe hinter einem eigenen inneren Reiter."),
    ("tiles", ("pages-tiles",), "Tiles", "Kacheln",
     "Tiles your plugin makes itself: it writes rows into a hidden page (`rows_page`), and each row becomes a tile.",
     "Kacheln, die dein Plugin selbst anlegt: Es schreibt Zeilen in eine versteckte Seite (`rows_page`), und jede Zeile wird eine Kachel."),
    ("chart", ("pages-chart",), "Chart", "Verlauf",
     "Two series over time (`chart`).",
     "Zwei Reihen über die Zeit (`chart`)."),
    ("manual", ("pages-manual",), "Manual", "Anleitung",
     "Headings, paragraphs, a list, a link and a button (`text`), in the language of the app.",
     "Überschriften, Absätze, Liste, Link und Knopf (`text`), in der Sprache der App."),
)

# the tab with very long words only proves that nothing breaks: it is no pattern to copy
NOT_SHOWN = ("long",)

WORDS = {
    "en": {
        "title": "Plugin gallery",
        "lang": "🇬🇧 English · [🇩🇪 Deutsch](plugin-gallery.de.md)",
        "intro": "What a page can look like, and the lines of `plugin.json` that make it. Car Assistant draws all of it itself: **no CSS and no HTML from you**. "
        "The rules are in [Plugin design](plugin-design.md), every key in [Plugins](plugins.md) and [Integrations](integrations.md).",
        "try": "To try the whole thing on a car, make the example packages and upload them:\n\n```bash\npython tools/design_variants.py > plugin.json\n```\n\n"
        "```bash\npython tools/design_pages.py integration > plugin.json\n```",
        "settings": "Settings page of a plugin or integration",
        "pages": "Pages of a plugin or integration",
        "source": "Source",
    },
    "de": {
        "title": "Muster für Plugins",
        "lang": "[🇬🇧 English](plugin-gallery.md) · 🇩🇪 Deutsch",
        "intro": "Wie eine Seite aussehen kann und welche Zeilen der `plugin.json` sie erzeugen. Car Assistant zeichnet alles selbst: **kein CSS und kein HTML von dir**. "
        "Die Regeln stehen in [Plugin-Design](plugin-design.de.md), alle Schlüssel in [Plugins](plugins.de.md) und [Integrationen](integrations.de.md).",
        "try": "Zum Ausprobieren an einem Auto erzeugst du die Beispiel-Pakete und lädst sie hoch:\n\n```bash\npython tools/design_variants.py > plugin.json\n```\n\n"
        "```bash\npython tools/design_pages.py integration > plugin.json\n```",
        "settings": "Einstellungsseite eines Plugins oder einer Integration",
        "pages": "Seiten eines Plugins oder einer Integration",
        "source": "Quelltext",
    },
}


def compact(value, indent: int = 0, width: int = 150) -> str:
    """JSON with short things on one line, long ones opened up: readable as a hand-written plugin.json."""
    line = json.dumps(value, ensure_ascii=False)
    if len(line) + indent <= width or not isinstance(value, (dict, list)) or not value:
        return line
    pad = " " * (indent + 2)
    if isinstance(value, dict):
        parts = [f"{json.dumps(k, ensure_ascii=False)}: {compact(v, indent + 2, width)}" for k, v in value.items()]
        return "{\n" + ",\n".join(pad + p for p in parts) + "\n" + " " * indent + "}"
    return "[\n" + ",\n".join(pad + compact(v, indent + 2, width) for v in value) + "\n" + " " * indent + "]"


def tabs() -> dict[str, list[dict]]:
    """The settings of the variants package, cut at its tabs: tab id -> the tab and every setting after it."""
    out: dict[str, list[dict]] = {}
    current = None
    for setting in design_variants.manifest()["settings"]:
        if setting.get("type") == "tab":
            current = setting["id"]
            out[current] = []
        out[current].append(setting)
    return out


def pages() -> dict[str, dict]:
    return {page["id"]: page for page in design_pages.manifest("integration")["pages"]}


def _block(lang: str, pictures: tuple[str, ...], title: str, text: str, source: str) -> str:
    shown = "\n\n".join(f"![{title}](screenshots/{lang}/{name}.png)" for name in pictures)
    fold = f'<details markdown="1">\n<summary>{WORDS[lang]["source"]}</summary>\n\n```json\n{source}\n```\n\n</details>'
    return f"### {title}\n\n{text}\n\n{shown}\n\n{fold}"


def page(lang: str) -> str:
    w, pick = WORDS[lang], 0 if lang == "en" else 1
    settings, views = tabs(), pages()
    parts = [f"# {w['title']}", w["lang"], w["intro"], w["try"], f"## {w['settings']}"]
    for tab, pictures, *words in SETTINGS:
        source = ",\n".join(compact(s) for s in settings[tab])
        parts.append(_block(lang, pictures, words[pick], words[2 + pick], f'"settings": [\n{source}\n]'))
    parts.append(f"## {w['pages']}")
    for ident, pictures, *words in PAGES:
        shown = [views[ident]] + ([views[views[ident]["rows_page"]]] if views[ident].get("rows_page") else [])  # (tiles and the page they are read from)
        parts.append(_block(lang, pictures, words[pick], words[2 + pick], ",\n".join(compact(v) for v in shown)))
    return "\n\n".join(parts) + "\n"


def path(lang: str) -> Path:
    return ROOT / "docs" / ("plugin-gallery.md" if lang == "en" else "plugin-gallery.de.md")


if __name__ == "__main__":
    stale = [lang for lang in ("en", "de") if not path(lang).exists() or path(lang).read_text(encoding="utf-8") != page(lang)]
    if "--check" in sys.argv:
        sys.exit("run: python tools/plugin_gallery.py" if stale else 0)
    for lang in stale:
        path(lang).write_text(page(lang), encoding="utf-8")
    print("docs/plugin-gallery*.md:", "written" if stale else "up to date")
