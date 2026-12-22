"""A made-up plugin whose settings page shows EVERY design variant a page can have - ONE plugin, a tab for each way of laying fields out:

* **Fields** - every plain kind of field once: text, number with a unit, slider, password, web address, e-mail, time, date, colour, long text;
* **Choices** - a choice of one (select, round choices, a bar), a choice of many (a menu of switches) and the menu of the interfaces of the Plugin API;
* **Switches** - a run of switches (a long name too, and one that shows only while another is on): ONE hairline between two rows, one at the beginning
  and one at the end of the run (docs/design.md, 4c);
* **Two columns** - a tab with ``columns: 2`` (two columns from a tablet on): there a hairline never runs through, every column has its own;
* **Status and folds** - a heading with its explanation, values only the plugin sets, and a fold with fields in it;
* **Rows and lists** - a list with an extra cell, and the catalogue of rows with its own rows and the Plugin API channels;
* **Long words** - labels, help texts and options much longer than anything a plugin will have, in English and in German (the longest words).

A plugin has at most 40 settings (the tabs do not count): this one uses all of them, ``tests/test_design_variants.py`` sees to it that none is dropped
and that every kind of small field of a row is in the catalogue.
The same page is drawn for an integration, so everything here holds for both.

Used by ``tests/test_plugin_settings_variants_browser.py`` (every tab at every width through the rules of ``tools/check_ui.py``) and to look at all of it at
once: ``python tools/design_variants.py > plugin.json`` makes the package to upload as a plugin of a car (nothing in it is a real car, brand or person).
"""

from __future__ import annotations

import json

# a label is cut at 60 characters, a help text at 300 (addons.clean_settings): the longest a plugin can write, which still has to wrap on a phone
LONG = "A label long enough to wrap on a phone and keep its switch"
LONG_DE = "Eine Bezeichnung, lang genug, um auf dem Telefon umzubrechen"
HELP_LONG = (
    "A help text as long as a plugin can write it: it has to wrap over several lines on a phone and must still not push the field or the switch out of "
    "the window - and a very long word such as Datenabfrageintervall must not be broken in the middle."
)
HELP_LONG_DE = (
    "Ein Hilfetext so lang, wie ein Plugin ihn schreiben kann: Er muss auf dem Telefon über mehrere Zeilen umbrechen und darf das Feld oder den Schalter "
    "nicht aus dem Fenster drücken - und ein sehr langes Wort wie Datenabfrage-Intervall darf nicht in der Mitte zerrissen werden."
)
WORD_DE = "Fahrzeugsteuergeräte-Datenabfrage-Intervallbeschreibung"  # (a long German compound as it is written: in parts with hyphens - a word wider than its box cannot be kept whole)
assert max(len(LONG), len(LONG_DE), len(WORD_DE)) <= 60 and max(len(HELP_LONG), len(HELP_LONG_DE)) <= 300  # (the app cuts at these lengths)

OPTIONS = [
    {"value": v, "label": label} for v, label in (("eco", "Economy"), ("normal", "Normal"), ("sport", "Sport"), ("auto", "Automatic"))
]
MANY = [{"value": f"o{n}", "label": f"Choice number {n}"} for n in range(1, 8)]
OFFERS = [
    "fuel_level_pct",
    "range_km",
    "odometer_km",
    "speed_kmh",
    "windows",
    "doors",
    "doors.front_left",
    "windows.front_left",
    "battery_pct",
]


def _rows() -> list[dict]:
    """The catalogue of the ``items`` setting: six rows in two groups, each with the Plugin API channel it fills and the fields of its own."""
    more = {  # what only some rows carry: each row shows other kinds and options of a small field
        1: [
            {"key": "now", "type": "value", "label": "Now", "default": "42 km/h"},
            {"key": "raw", "type": "value", "label": "Raw data", "at": "raw", "default": "2A"},
        ],
        2: [
            {"key": "mode", "type": "select", "label": "Kind", "options": OPTIONS[:3], "default": "eco", "width": "half"},
            {"key": "limit", "type": "number", "label": "Limit", "min": 0, "max": 100, "step": 5, "unit": "%", "width": "half"},
            {"key": "note", "type": "text", "label": "Only for Sport", "show_if": {"key": "mode", "equals": "sport"}},
        ],
        3: [
            {"key": "code", "type": "text", "label": "Code (hex)", "hex": True, "help": "The small ? opens this explanation."},
            {
                "key": "name",
                "type": "text",
                "label": "With a search",
                "search": [{"value": "22F40D", "label": "Speed", "hint": "km/h"}, {"value": "22F42F", "label": "Fuel level", "hint": "%"}],
            },
        ],
        4: [
            {"key": "need", "type": "text", "label": "Required field", "required": True, "default": "7E0"},
            {"key": "target", "type": "interface", "label": "One value only", "single": True},
        ],
        5: [{"key": "box", "type": "value", "label": "Answer", "box": True, "default": "41 0C 1A F8 - a box at the foot of the row"}],
    }
    return [
        {
            "id": f"row{n}",
            **({"icon": "speedometer"} if n == 1 else {}),
            "label": f"Reading {n}" if n != 3 else LONG,
            "group": "First group" if n < 4 else "Second group",
            "help": "What this reading is, in one sentence.",
            "default": n < 6,  # the last row is left off: what a row looks like that is not on
            "interface": ("speed_kmh", "battery_pct", "windows.front_right", "range_km", "doors.trunk", "windows")[n - 1],
            "fields": [
                {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
                {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
                *more.get(n, []),
            ],
        }
        for n in range(1, 7)
    ]


def manifest() -> dict:
    """The package (``plugin.json``) of the design variants - 40 settings on seven tabs."""
    fields = [
        {"type": "tab", "id": "fields", "label": "Fields", "icon": "form-textbox", "help": "One column: every plain kind of field once."},
        {
            "key": "f_text",
            "type": "text",
            "label": "Text",
            "help": "One line of text with a short explanation.",
            "placeholder": "e.g. value",
        },
        {"key": "f_num", "type": "number", "label": "Number with a unit", "unit": "s", "min": 0, "max": 100, "step": 5, "default": 10},
        {"key": "f_slider", "type": "slider", "label": "Slider", "min": 0, "max": 100, "step": 5, "unit": "%", "default": 40},
        {"key": "f_pass", "type": "password", "label": "Password", "help": "Blank keeps the saved one."},
        {"key": "f_url", "type": "url", "label": "Web address", "placeholder": "https://example.com"},
        {"key": "f_mail", "type": "email", "label": "E-mail address", "placeholder": "name@example.com"},
        {"key": "f_time", "type": "time", "label": "Time", "default": "08:30"},
        {"key": "f_date", "type": "date", "label": "Date"},
        {"key": "f_color", "type": "color", "label": "Colour", "default": "#e2001a"},
        {"key": "f_area", "type": "textarea", "label": "Long text", "rows": 3, "help": "Several lines."},
        # ---------------------------------------------------------------------------------------------------------------------------- choices
        {
            "type": "tab",
            "id": "choices",
            "label": "Choices",
            "icon": "format-list-checks",
            "help": "A choice of one, a choice of many and the interfaces.",
        },
        {"key": "c_select", "type": "select", "label": "A choice of one (select)", "options": OPTIONS, "default": "normal"},
        {"key": "c_radio", "type": "radio", "label": "A choice of one (all visible)", "options": OPTIONS[:3], "default": "eco"},
        {
            "key": "c_seg",
            "type": "radio",
            "style": "segmented",
            "label": "A choice of one (a bar)",
            "options": OPTIONS[:3],
            "default": "normal",
        },
        {"key": "c_many", "type": "multiselect", "label": "A choice of many (a menu of switches)", "options": MANY},
        {
            "key": "c_menu",
            "type": "interfaces",
            "label": "What this plugin fills",
            "offers": OFFERS,
            "default": ["fuel_level_pct", "range_km"],
        },
        # --------------------------------------------------------------------------------------------------------------------------- switches
        {
            "type": "tab",
            "id": "switches",
            "label": "Switches",
            "icon": "toggle-switch",
            "help": "A run of switches: one line between two rows.",
        },
        {"key": "s1", "type": "bool", "label": "First switch", "default": True},
        {"key": "s2", "type": "bool", "label": "Second switch"},
        {
            "key": "s3",
            "type": "bool",
            "label": "Third switch with a longer name",
            "default": True,
            "confirm_off": "Turn it off?",
            "l10n": {"de": {"confirm_off": "Wirklich ausschalten?"}},
        },
        {"key": "s4", "type": "bool", "label": LONG, "l10n": {"de": {"label": LONG_DE}}},
        {"key": "s5", "type": "bool", "label": "Fifth switch"},
        {"key": "s6", "type": "bool", "label": "Sixth switch, only while the first one is on", "show_if": {"key": "s1", "equals": True}},
        # ---------------------------------------------------------------------------------------------------------------------- two columns
        {
            "type": "tab",
            "id": "two",
            "label": "Two columns",
            "icon": "view-dashboard",
            "columns": 2,
            "help": "Two columns from a tablet on: a hairline never runs through, every column has its own.",
        },
        {
            "type": "info",
            "label": "A text only",
            "help": "Nothing is stored here: it only explains what follows. It stands at the top, like every explanation.",
        },
        {"key": "t_text", "type": "text", "label": "Text", "placeholder": "e.g. value"},
        {"key": "t_select", "type": "select", "label": "A choice of one", "options": OPTIONS, "default": "normal"},
        {"key": "t_sw1", "type": "bool", "label": "First switch", "default": True},
        {"key": "t_sw2", "type": "bool", "label": "Second switch"},
        {"key": "t_sw3", "type": "bool", "label": "Third switch with a longer name", "default": True},
        {"key": "t_sw4", "type": "bool", "label": LONG, "l10n": {"de": {"label": LONG_DE}}},
        {"key": "t_sw5", "type": "bool", "label": "Fifth switch"},
        {"key": "t_many", "type": "multiselect", "label": "A choice of many", "options": MANY},
        # ------------------------------------------------------------------------------------------------------------------ status and folds
        {"type": "tab", "id": "status", "label": "Status and folds", "icon": "information-outline"},
        {"type": "section", "label": "Status", "help": "A heading with its explanation, and the values only the plugin sets."},
        {"key": "v_last", "type": "value", "label": "Last contact"},
        {"type": "group", "label": "More options (a fold)", "help": "A fold keeps rarely used fields out of the way.", "open": True},
        {"key": "g_text", "type": "text", "label": "Text inside the fold"},
        {"key": "g_sw", "type": "bool", "label": "Switch inside the fold"},
        {"key": "g_need", "type": "text", "label": "A required field", "required": True, "default": "value"},
        {"key": "g_out", "type": "textarea", "label": "Output box of the service", "readonly": True, "rows": 4, "help": "Only the service writes it."},
        # ------------------------------------------------------------------------------------------------------------------- rows and lists
        {"type": "tab", "id": "rows", "label": "Rows and lists", "icon": "format-list-bulleted"},
        {
            "key": "feeds",
            "type": "list",
            "label": "A list",
            "name_label": "Name",
            "value_label": "Address",
            "columns": [{"key": "second", "label": "Second line"}],
            "max": 6,
            "default": [
                {"name": "One", "value": "https://example.com/one", "second": "first"},
                {"name": "Two", "value": "https://example.com/two", "second": "second"},
            ],
        },
        {
            "key": "queries",
            "type": "items",
            "label": "A catalogue of rows you can sort (open while on)",
            "catalog": _rows(),
            "sortable": True,  # the person puts the rows in order
            "show_id": True,
            "headers": {"label": "Heading"},  # own headings between the rows
            "custom": {
                "label": "Own rows",
                "icon": "plus-circle-outline",
                "max_rows": 5,
                "fields": [
                    {"key": "address", "type": "text", "label": "Address"},
                    {"key": "unit", "type": "text", "label": "Unit"},
                    {"key": "target", "type": "interface", "label": "Channel"},
                    {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
                    {"key": "kind", "type": "select", "label": "Kind", "options": OPTIONS},
                ],
            },
        },
        {
            "key": "folding",
            "type": "items",
            "label": "A catalogue of rows that fold",  # not sortable: a row with a line ``last`` or a box, and an icon, folds its fields away
            "catalog": [
                {
                    "id": "fold_line",
                    "icon": "gauge",
                    "label": "With a last value",
                    "help": "Tap the arrow to open it.",
                    "default": True,
                    "fields": [{"key": "last", "type": "value", "label": "Last", "default": "42 km/h"}, {"key": "address", "type": "text", "label": "Address"}],
                },
                {
                    "id": "fold_box",
                    "icon": "tune",
                    "label": "With a box at the foot",
                    "default": True,
                    "fields": [{"key": "address", "type": "text", "label": "Address"}, {"key": "box", "type": "value", "label": "Answer", "box": True, "default": "41 0C 1A F8"}],
                },
                {"id": "fold_none", "icon": "car", "label": "Nothing to fill in", "default": True, "fields": []},
            ],
        },
        # ------------------------------------------------------------------------------------------------------------------------ long words
        {"type": "tab", "id": "long", "label": "Long words", "icon": "text"},
        {"key": "l_text", "type": "text", "label": LONG, "help": HELP_LONG, "l10n": {"de": {"label": LONG_DE, "help": HELP_LONG_DE}}},
        {"key": "l_sw", "type": "bool", "label": WORD_DE, "l10n": {"de": {"label": WORD_DE}}},
        {
            "key": "l_sel",
            "type": "select",
            "label": LONG,
            "options": [{"value": "a", "label": "A choice for a phone"}, {"value": "b", "label": "Short"}],
            "l10n": {"de": {"label": LONG_DE}},
        },
    ]
    return {
        "id": "design-variants",
        "kind": "plugin",
        "name": "Design variants",
        "version": "1.0.0",
        "description": "Every design a settings page can have, on seven tabs.",
        "l10n": {
            "de": {
                "name": "Gestaltungs-Varianten",
                "description": "Jede Gestaltung, die eine Einstellungsseite haben kann, auf sieben Tabs.",
            }
        },
        "settings": fields,
    }


def manifests() -> list[dict]:
    """The packages of this file as a list (there is one) - for the scripts that went through the three plugins this was once."""
    return [manifest()]


SOURCE_MIN_APP = "0.8.1.3"  # shared fields and values of an items setting came with 0.8.1.3


if __name__ == "__main__":
    import sys

    # ``--source``: the package as the sources repository holds it (offered by the Developer add-on only: ``dev_only`` in its index), with the oldest app it needs
    print(json.dumps({**manifest(), **({"min_app": SOURCE_MIN_APP} if "--source" in sys.argv else {})}, indent=2, ensure_ascii=False))
