# Muster für Plugins

[🇬🇧 English](plugin-gallery.md) · 🇩🇪 Deutsch

Wie eine Seite aussehen kann und welche Zeilen der `plugin.json` sie erzeugen. Car Assistant zeichnet alles selbst: **kein CSS und kein HTML von dir**. Die Regeln stehen in [Plugin-Design](plugin-design.de.md), alle Schlüssel in [Plugins](plugins.de.md) und [Integrationen](integrations.de.md).

Zum Ausprobieren an einem Auto erzeugst du die Beispiel-Pakete und lädst sie hoch:

```bash
python tools/design_variants.py > plugin.json
```

```bash
python tools/design_pages.py integration > plugin.json
```

## Einstellungsseite eines Plugins oder einer Integration

### Einfache Felder

Jede einfache Feldart einmal, jede mit Bezeichnung und, wo nötig, einer kurzen Hilfe.

![Einfache Felder](screenshots/de/pattern-fields.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{"type": "tab", "id": "fields", "label": "Fields", "icon": "form-textbox", "help": "One column: every plain kind of field once."},
{"key": "f_text", "type": "text", "label": "Text", "help": "One line of text with a short explanation.", "placeholder": "e.g. value"},
{"key": "f_num", "type": "number", "label": "Number with a unit", "unit": "s", "min": 0, "max": 100, "step": 5, "default": 10},
{"key": "f_slider", "type": "slider", "label": "Slider", "min": 0, "max": 100, "step": 5, "unit": "%", "default": 40},
{"key": "f_pass", "type": "password", "label": "Password", "help": "Blank keeps the saved one."},
{"key": "f_url", "type": "url", "label": "Web address", "placeholder": "https://example.com"},
{"key": "f_mail", "type": "email", "label": "E-mail address", "placeholder": "name@example.com"},
{"key": "f_time", "type": "time", "label": "Time", "default": "08:30"},
{"key": "f_date", "type": "date", "label": "Date"},
{"key": "f_color", "type": "color", "label": "Colour", "default": "#e2001a"},
{"key": "f_area", "type": "textarea", "label": "Long text", "rows": 3, "help": "Several lines."}
]
```

</details>

### Auswahl

Eins von mehreren (Liste, runde Auswahl, Leiste), mehrere von mehreren und das Menü der Kanäle der Plugin-API.

![Auswahl](screenshots/de/pattern-choices.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{"type": "tab", "id": "choices", "label": "Choices", "icon": "format-list-checks", "help": "A choice of one, a choice of many and the interfaces."},
{
  "key": "c_select",
  "type": "select",
  "label": "A choice of one (select)",
  "options": [
    {"value": "eco", "label": "Economy"},
    {"value": "normal", "label": "Normal"},
    {"value": "sport", "label": "Sport"},
    {"value": "auto", "label": "Automatic"}
  ],
  "default": "normal"
},
{
  "key": "c_radio",
  "type": "radio",
  "label": "A choice of one (all visible)",
  "options": [{"value": "eco", "label": "Economy"}, {"value": "normal", "label": "Normal"}, {"value": "sport", "label": "Sport"}],
  "default": "eco"
},
{
  "key": "c_seg",
  "type": "radio",
  "style": "segmented",
  "label": "A choice of one (a bar)",
  "options": [{"value": "eco", "label": "Economy"}, {"value": "normal", "label": "Normal"}, {"value": "sport", "label": "Sport"}],
  "default": "normal"
},
{
  "key": "c_many",
  "type": "multiselect",
  "label": "A choice of many (a menu of switches)",
  "options": [
    {"value": "o1", "label": "Choice number 1"},
    {"value": "o2", "label": "Choice number 2"},
    {"value": "o3", "label": "Choice number 3"},
    {"value": "o4", "label": "Choice number 4"},
    {"value": "o5", "label": "Choice number 5"},
    {"value": "o6", "label": "Choice number 6"},
    {"value": "o7", "label": "Choice number 7"}
  ]
},
{
  "key": "c_menu",
  "type": "interfaces",
  "label": "What this plugin fills",
  "offers": ["fuel_level_pct", "range_km", "odometer_km", "speed_kmh", "windows", "doors", "doors.front_left", "windows.front_left", "battery_pct"],
  "default": ["fuel_level_pct", "range_km"]
}
]
```

</details>

### Schalter

Schalter untereinander, eine Linie zwischen zweien; ein Feld kann erst erscheinen, wenn ein anderes an ist (`show_if`).

![Schalter](screenshots/de/pattern-switches.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{"type": "tab", "id": "switches", "label": "Switches", "icon": "toggle-switch", "help": "A run of switches: one line between two rows."},
{"key": "s1", "type": "bool", "label": "First switch", "default": true},
{"key": "s2", "type": "bool", "label": "Second switch"},
{
  "key": "s3",
  "type": "bool",
  "label": "Third switch with a longer name",
  "default": true,
  "confirm_off": "Turn it off?",
  "l10n": {"de": {"confirm_off": "Wirklich ausschalten?"}}
},
{
  "key": "s4",
  "type": "bool",
  "label": "A label long enough to wrap on a phone and keep its switch",
  "l10n": {"de": {"label": "Eine Bezeichnung, lang genug, um auf dem Telefon umzubrechen"}}
},
{"key": "s5", "type": "bool", "label": "Fifth switch"},
{"key": "s6", "type": "bool", "label": "Sixth switch, only while the first one is on", "show_if": {"key": "s1", "equals": true}}
]
```

</details>

### Zwei Spalten

Ein Reiter mit `"columns": 2`: ab Tablet-Breite zwei Spalten, auf dem Telefon eine.

![Zwei Spalten](screenshots/de/pattern-two.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{
  "type": "tab",
  "id": "two",
  "label": "Two columns",
  "icon": "view-dashboard",
  "columns": 2,
  "help": "Two columns from a tablet on: a hairline never runs through, every column has its own."
},
{
  "type": "info",
  "label": "A text only",
  "help": "Nothing is stored here: it only explains what follows. It stands at the top, like every explanation."
},
{"key": "t_text", "type": "text", "label": "Text", "placeholder": "e.g. value"},
{
  "key": "t_select",
  "type": "select",
  "label": "A choice of one",
  "options": [
    {"value": "eco", "label": "Economy"},
    {"value": "normal", "label": "Normal"},
    {"value": "sport", "label": "Sport"},
    {"value": "auto", "label": "Automatic"}
  ],
  "default": "normal"
},
{"key": "t_sw1", "type": "bool", "label": "First switch", "default": true},
{"key": "t_sw2", "type": "bool", "label": "Second switch"},
{"key": "t_sw3", "type": "bool", "label": "Third switch with a longer name", "default": true},
{
  "key": "t_sw4",
  "type": "bool",
  "label": "A label long enough to wrap on a phone and keep its switch",
  "l10n": {"de": {"label": "Eine Bezeichnung, lang genug, um auf dem Telefon umzubrechen"}}
},
{"key": "t_sw5", "type": "bool", "label": "Fifth switch"},
{
  "key": "t_many",
  "type": "multiselect",
  "label": "A choice of many",
  "options": [
    {"value": "o1", "label": "Choice number 1"},
    {"value": "o2", "label": "Choice number 2"},
    {"value": "o3", "label": "Choice number 3"},
    {"value": "o4", "label": "Choice number 4"},
    {"value": "o5", "label": "Choice number 5"},
    {"value": "o6", "label": "Choice number 6"},
    {"value": "o7", "label": "Choice number 7"}
  ]
}
]
```

</details>

### Status und Klappen

Eine Überschrift mit kurzer Erklärung, Werte, die nur dein Plugin setzt, und eine Klappe mit Feldern darin.

![Status und Klappen](screenshots/de/pattern-status.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{"type": "tab", "id": "status", "label": "Status and folds", "icon": "information-outline"},
{"type": "section", "label": "Status", "help": "A heading with its explanation, and the values only the plugin sets."},
{"key": "v_last", "type": "value", "label": "Last contact"},
{"type": "group", "label": "More options (a fold)", "help": "A fold keeps rarely used fields out of the way.", "open": true},
{"key": "g_text", "type": "text", "label": "Text inside the fold"},
{"key": "g_sw", "type": "bool", "label": "Switch inside the fold"},
{"key": "g_need", "type": "text", "label": "A required field", "required": true, "default": "value"},
{"key": "g_out", "type": "textarea", "label": "Output box of the service", "readonly": true, "rows": 4, "help": "Only the service writes it."}
]
```

</details>

### Zeilen und Listen

Eine Liste mit zusätzlicher Zelle und ein Katalog aus Zeilen mit Kanälen, eigenen Zeilen und klappbaren Zeilen.

![Zeilen und Listen](screenshots/de/pattern-rows.png)

![Zeilen und Listen](screenshots/de/pattern-folding.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
"settings": [
{"type": "tab", "id": "rows", "label": "Rows and lists", "icon": "format-list-bulleted"},
{
  "key": "feeds",
  "type": "list",
  "label": "A list",
  "name_label": "Name",
  "value_label": "Address",
  "columns": [{"key": "second", "label": "Second line"}],
  "max": 6,
  "default": [{"name": "One", "value": "https://example.com/one", "second": "first"}, {"name": "Two", "value": "https://example.com/two", "second": "second"}]
},
{
  "key": "queries",
  "type": "items",
  "label": "A catalogue of rows you can sort (open while on)",
  "catalog": [
    {
      "id": "row1",
      "icon": "speedometer",
      "label": "Reading 1",
      "group": "First group",
      "help": "What this reading is, in one sentence.",
      "default": true,
      "interface": "speed_kmh",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
        {"key": "now", "type": "value", "label": "Now", "default": "42 km/h"},
        {"key": "raw", "type": "value", "label": "Raw data", "at": "raw", "default": "2A"}
      ]
    },
    {
      "id": "row2",
      "label": "Reading 2",
      "group": "First group",
      "help": "What this reading is, in one sentence.",
      "default": true,
      "interface": "battery_pct",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
        {
          "key": "mode",
          "type": "select",
          "label": "Kind",
          "options": [{"value": "eco", "label": "Economy"}, {"value": "normal", "label": "Normal"}, {"value": "sport", "label": "Sport"}],
          "default": "eco",
          "width": "half"
        },
        {"key": "limit", "type": "number", "label": "Limit", "min": 0, "max": 100, "step": 5, "unit": "%", "width": "half"},
        {"key": "note", "type": "text", "label": "Only for Sport", "show_if": {"key": "mode", "equals": "sport"}}
      ]
    },
    {
      "id": "row3",
      "label": "A label long enough to wrap on a phone and keep its switch",
      "group": "First group",
      "help": "What this reading is, in one sentence.",
      "default": true,
      "interface": "windows.front_right",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
        {"key": "code", "type": "text", "label": "Code (hex)", "hex": true, "help": "The small ? opens this explanation."},
        {
          "key": "name",
          "type": "text",
          "label": "With a search",
          "search": [{"value": "22F40D", "label": "Speed", "hint": "km/h"}, {"value": "22F42F", "label": "Fuel level", "hint": "%"}]
        }
      ]
    },
    {
      "id": "row4",
      "label": "Reading 4",
      "group": "Second group",
      "help": "What this reading is, in one sentence.",
      "default": true,
      "interface": "range_km",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
        {"key": "need", "type": "text", "label": "Required field", "required": true, "default": "7E0"},
        {"key": "target", "type": "interface", "label": "One value only", "single": true}
      ]
    },
    {
      "id": "row5",
      "label": "Reading 5",
      "group": "Second group",
      "help": "What this reading is, in one sentence.",
      "default": true,
      "interface": "doors.trunk",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
        {"key": "box", "type": "value", "label": "Answer", "box": true, "default": "41 0C 1A F8 - a box at the foot of the row"}
      ]
    },
    {
      "id": "row6",
      "label": "Reading 6",
      "group": "Second group",
      "help": "What this reading is, in one sentence.",
      "default": false,
      "interface": "windows",
      "fields": [
        {"key": "address", "type": "text", "label": "Address", "placeholder": "e.g. 22F40D"},
        {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1}
      ]
    }
  ],
  "sortable": true,
  "show_id": true,
  "headers": {"label": "Heading"},
  "custom": {
    "label": "Own rows",
    "icon": "plus-circle-outline",
    "max_rows": 5,
    "fields": [
      {"key": "address", "type": "text", "label": "Address"},
      {"key": "unit", "type": "text", "label": "Unit"},
      {"key": "target", "type": "interface", "label": "Channel"},
      {"key": "factor", "type": "number", "label": "Factor", "unit": "x", "default": 1},
      {
        "key": "kind",
        "type": "select",
        "label": "Kind",
        "options": [
          {"value": "eco", "label": "Economy"},
          {"value": "normal", "label": "Normal"},
          {"value": "sport", "label": "Sport"},
          {"value": "auto", "label": "Automatic"}
        ]
      }
    ]
  }
},
{
  "key": "folding",
  "type": "items",
  "label": "A catalogue of rows that fold",
  "catalog": [
    {
      "id": "fold_line",
      "icon": "gauge",
      "label": "With a last value",
      "help": "Tap the arrow to open it.",
      "default": true,
      "fields": [{"key": "last", "type": "value", "label": "Last", "default": "42 km/h"}, {"key": "address", "type": "text", "label": "Address"}]
    },
    {
      "id": "fold_box",
      "icon": "tune",
      "label": "With a box at the foot",
      "default": true,
      "fields": [
        {"key": "address", "type": "text", "label": "Address"},
        {"key": "box", "type": "value", "label": "Answer", "box": true, "default": "41 0C 1A F8"}
      ]
    },
    {"id": "fold_none", "icon": "car", "label": "Nothing to fill in", "default": true, "fields": []}
  ]
}
]
```

</details>

## Seiten eines Plugins oder einer Integration

### Einträge

Eine Liste von Einträgen, die die Person anlegt, mit jeder Feldart.

![Einträge](screenshots/de/pages-entries.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "entries",
  "title": "Entries",
  "item": "Entry",
  "icon": "format-list-bulleted",
  "fields": [
    {"key": "name", "label": "Name", "type": "text", "required": true, "role": "title"},
    {"key": "addr", "label": "Address", "type": "hex", "role": "subtitle"},
    {"key": "count", "label": "Count", "type": "number", "help": "A whole number."},
    {"key": "since", "label": "Since", "type": "date"},
    {"key": "mode", "label": "Mode", "type": "select", "options": [{"value": "a", "label": "Mode A"}, {"value": "b", "label": "Mode B"}]},
    {"key": "on", "label": "Active", "type": "bool"},
    {"key": "factory", "label": "Factory (hex)", "type": "hex", "once": true},
    {"key": "now", "label": "Now (hex)", "type": "hex", "compare": "factory"},
    {"key": "link", "label": "Web address", "type": "url"},
    {"key": "notes", "label": "Notes", "type": "textarea"},
    {"key": "code", "label": "Access code", "type": "secret"}
  ],
  "l10n": {"de": {"title": "Einträge"}, "pl": {"title": "Wpisy"}, "fr": {"title": "Entrées"}}
}
```

</details>

### Tabelle

Eine Tabelle nur zum Lesen, gruppiert, mit Sortierung, Suchfeld und einem Symbol je Zeile.

![Tabelle](screenshots/de/pages-table.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "table",
  "kind": "table",
  "title": "Table",
  "item": "Row",
  "group_by": "mode",
  "sort": true,
  "filter": true,
  "icon_field": "symbol",
  "icon": "table",
  "fields": [
    {"key": "name", "label": "Name", "type": "text", "required": true, "role": "title"},
    {"key": "count", "label": "Count", "type": "number", "help": "A whole number."},
    {"key": "since", "label": "Since", "type": "date"},
    {"key": "mode", "label": "Mode", "type": "select", "options": [{"value": "a", "label": "Mode A"}, {"value": "b", "label": "Mode B"}]},
    {"key": "on", "label": "Active", "type": "bool"},
    {"key": "symbol", "label": "Symbol", "type": "text", "help": "The name of an app icon, e.g. alert."}
  ],
  "l10n": {"de": {"title": "Tabelle"}, "pl": {"title": "Tabela"}, "fr": {"title": "Tableau"}}
}
```

</details>

### Werte

Ring, Balken und Zahl mit Grenzwerten und innerem Reiter (`display`).

![Werte](screenshots/de/pages-values.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "values",
  "kind": "display",
  "title": "Values",
  "icon": "gauge",
  "columns": 2,
  "groups": [
    {"id": "main", "title": "Main"},
    {"id": "more", "title": "More", "l10n": {"de": {"title": "Mehr"}, "pl": {"title": "Więcej"}, "fr": {"title": "Plus"}}}
  ],
  "items": [
    {
      "id": "load",
      "label": "Load",
      "shape": "ring",
      "signal": "design_pages_integration.load",
      "unit": "g",
      "max_signal": "design_pages_integration.load_max",
      "warn": 0.8,
      "group": "main"
    },
    {
      "id": "boost",
      "label": "Boost",
      "shape": "bar",
      "signal": "design_pages_integration.boost",
      "unit": "bar",
      "max": 2.5,
      "decimals": 1,
      "group": "main"
    },
    {"id": "speed", "label": "Speed", "shape": "number", "data": "speed_kmh", "unit": "km/h", "unverified": true, "group": "more"}
  ],
  "l10n": {"de": {"title": "Werte"}, "pl": {"title": "Wartości"}, "fr": {"title": "Valeurs"}}
}
```

</details>

### Ringe, Balken, Zahlen

Jede Art, einen Wert zu zeichnen, jede Gruppe hinter einem eigenen inneren Reiter.

![Ringe, Balken, Zahlen](screenshots/de/pages-rings.png)

![Ringe, Balken, Zahlen](screenshots/de/pages-bars.png)

![Ringe, Balken, Zahlen](screenshots/de/pages-numbers.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "diagrams",
  "kind": "display",
  "title": "Diagrams",
  "icon": "chart-line",
  "columns": 2,
  "groups": [
    {"id": "rings", "title": "Rings", "l10n": {"de": {"title": "Ringe"}, "pl": {"title": "Pierścienie"}, "fr": {"title": "Anneaux"}}},
    {"id": "bars", "title": "Bars", "l10n": {"de": {"title": "Balken"}, "pl": {"title": "Paski"}, "fr": {"title": "Barres"}}},
    {"id": "numbers", "title": "Numbers", "l10n": {"de": {"title": "Zahlen"}, "pl": {"title": "Liczby"}, "fr": {"title": "Chiffres"}}}
  ],
  "items": [
    {
      "id": "filter",
      "label": "Filter load",
      "shape": "ring",
      "group": "rings",
      "icon": "gauge",
      "signal": "design_pages_integration.filter",
      "unit": "%",
      "max": 100,
      "warn": 0.7,
      "danger": 0.9,
      "animate": "sweep"
    },
    {
      "id": "soot",
      "label": "Soot",
      "shape": "ring",
      "group": "rings",
      "icon": "engine",
      "signal": "design_pages_integration.soot",
      "unit": "g",
      "max": 24,
      "warn": 0.6,
      "decimals": 1,
      "animate": "sweep"
    },
    {
      "id": "oil_temp",
      "label": "Oil",
      "shape": "ring",
      "group": "rings",
      "icon": "thermometer",
      "signal": "design_pages_integration.oil_temp",
      "unit": "°C",
      "min": 40,
      "max": 150,
      "warn": 0.75,
      "danger": 0.9,
      "animate": "sweep"
    },
    {
      "id": "tank",
      "label": "Tank",
      "shape": "ring",
      "group": "rings",
      "icon": "fuel",
      "signal": "design_pages_integration.tank",
      "unit": "%",
      "max": 100,
      "animate": "sweep"
    },
    {
      "id": "adblue",
      "label": "Additive",
      "shape": "ring",
      "group": "rings",
      "icon": "water",
      "signal": "design_pages_integration.adblue",
      "unit": "%",
      "max": 100,
      "animate": "sweep"
    },
    {
      "id": "wear",
      "label": "Brakes",
      "shape": "ring",
      "group": "rings",
      "icon": "car-brake-alert",
      "signal": "design_pages_integration.wear",
      "unit": "%",
      "max": 100,
      "warn": 0.6,
      "danger": 0.85,
      "animate": "sweep"
    },
    {
      "id": "boost_b",
      "label": "Boost",
      "shape": "bar",
      "group": "bars",
      "icon": "speedometer",
      "signal": "design_pages_integration.boost_b",
      "unit": "bar",
      "max": 2.5,
      "decimals": 2,
      "animate": "sweep"
    },
    {
      "id": "throttle",
      "label": "Throttle",
      "shape": "bar",
      "group": "bars",
      "icon": "gauge",
      "signal": "design_pages_integration.throttle",
      "unit": "%",
      "max": 100,
      "animate": "sweep"
    },
    {
      "id": "coolant",
      "label": "Coolant",
      "shape": "bar",
      "group": "bars",
      "icon": "thermometer",
      "signal": "design_pages_integration.coolant",
      "unit": "°C",
      "min": 40,
      "max": 130,
      "warn": 0.7,
      "danger": 0.85,
      "animate": "sweep"
    },
    {
      "id": "volts",
      "label": "Battery",
      "shape": "bar",
      "group": "bars",
      "icon": "car-battery",
      "signal": "design_pages_integration.volts",
      "unit": "V",
      "min": 11,
      "max": 15,
      "decimals": 1,
      "animate": "sweep"
    },
    {
      "id": "power",
      "label": "Power",
      "shape": "bar",
      "group": "bars",
      "icon": "lightning-bolt",
      "signal": "design_pages_integration.power",
      "unit": "kW",
      "max": 150,
      "animate": "sweep"
    },
    {
      "id": "torque",
      "label": "Torque",
      "shape": "bar",
      "group": "bars",
      "icon": "engine",
      "signal": "design_pages_integration.torque",
      "unit": "Nm",
      "max": 400,
      "warn": 0.9,
      "animate": "sweep"
    },
    {
      "id": "rpm",
      "label": "Revs",
      "shape": "number",
      "group": "numbers",
      "icon": "speedometer",
      "signal": "design_pages_integration.rpm",
      "unit": "rpm"
    },
    {"id": "gear", "label": "Gear", "shape": "number", "group": "numbers", "icon": "cog", "signal": "design_pages_integration.gear"},
    {
      "id": "trip",
      "label": "This drive",
      "shape": "number",
      "group": "numbers",
      "icon": "map-marker-distance",
      "signal": "design_pages_integration.trip",
      "unit": "km",
      "decimals": 1
    },
    {
      "id": "usage",
      "label": "Average use",
      "shape": "number",
      "group": "numbers",
      "icon": "fuel",
      "signal": "design_pages_integration.usage",
      "unit": "l/100 km",
      "decimals": 1
    },
    {
      "id": "outside",
      "label": "Outside",
      "shape": "number",
      "group": "numbers",
      "icon": "thermometer",
      "signal": "design_pages_integration.outside",
      "unit": "°C",
      "decimals": 1
    },
    {
      "id": "hours",
      "label": "Hours",
      "shape": "number",
      "group": "numbers",
      "icon": "clock",
      "signal": "design_pages_integration.hours",
      "unit": "h",
      "unverified": true
    }
  ],
  "l10n": {"de": {"title": "Diagramme"}, "pl": {"title": "Wykresy"}, "fr": {"title": "Diagrammes"}}
}
```

</details>

### Kacheln

Kacheln, die dein Plugin selbst anlegt: Es schreibt Zeilen in eine versteckte Seite (`rows_page`), und jede Zeile wird eine Kachel.

![Kacheln](screenshots/de/pages-tiles.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "tiles",
  "kind": "display",
  "title": "Tiles",
  "icon": "view-dashboard",
  "columns": 2,
  "rows_page": "tile_rows",
  "color_field": "color",
  "items": [],
  "l10n": {"de": {"title": "Kacheln"}, "pl": {"title": "Kafelki"}, "fr": {"title": "Tuiles"}}
},
{
  "id": "tile_rows",
  "title": "Tile rows",
  "item": "Row",
  "hidden": true,
  "fields": [
    {"key": "key", "label": "Key", "type": "text"},
    {"key": "group", "label": "Group", "type": "text"},
    {"key": "group_title", "label": "Group Title", "type": "text"},
    {"key": "label", "label": "Label", "type": "text"},
    {"key": "value", "label": "Value", "type": "text"},
    {"key": "unit", "label": "Unit", "type": "text"},
    {"key": "shape", "label": "Shape", "type": "text"},
    {"key": "max", "label": "Max", "type": "text"},
    {"key": "icon", "label": "Icon", "type": "text"},
    {"key": "color", "label": "Color", "type": "text"}
  ]
}
```

</details>

### Verlauf

Zwei Reihen über die Zeit (`chart`).

![Verlauf](screenshots/de/pages-chart.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
{
  "id": "chart",
  "kind": "chart",
  "title": "Chart",
  "icon": "chart-line",
  "series": [
    {
      "key": "design_pages_integration.temp",
      "label": "Temperature",
      "unit": "°C",
      "l10n": {"de": {"label": "Temperatur"}, "pl": {"label": "Temperatura"}, "fr": {"label": "Température"}}
    },
    {
      "key": "design_pages_integration.volt",
      "label": "Voltage",
      "unit": "V",
      "l10n": {"de": {"label": "Spannung"}, "pl": {"label": "Napięcie"}, "fr": {"label": "Tension"}}
    },
    {
      "key": "design_pages_integration.revs",
      "label": "Revs",
      "unit": "rpm",
      "l10n": {"de": {"label": "Drehzahl"}, "pl": {"label": "Obroty"}, "fr": {"label": "Régime"}}
    },
    {
      "key": "design_pages_integration.speed",
      "label": "Speed",
      "unit": "km/h",
      "l10n": {"de": {"label": "Tempo"}, "pl": {"label": "Prędkość"}, "fr": {"label": "Vitesse"}}
    }
  ],
  "l10n": {"de": {"title": "Verlauf"}, "pl": {"title": "Przebieg"}, "fr": {"title": "Historique"}}
}
```

</details>

### Anleitung

Überschriften, Absätze, Liste, Link und Knopf (`text`), in der Sprache der App.

![Anleitung](screenshots/de/pages-manual.png)

<details markdown="1">
<summary>Quelltext</summary>

```json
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
        "fr": {"p": "Chaque page ici n'est qu'une description ; l'application la dessine."}
      }
    },
    {
      "list": ["Entries you write yourself", "Rows a plugin writes", "Values from the car"],
      "l10n": {
        "de": {"list": ["Einträge, die du selbst schreibst", "Zeilen, die ein Plugin schreibt", "Werte vom Auto"]},
        "pl": {"list": ["Wpisy, które piszesz sam", "Wiersze, które zapisuje wtyczka", "Wartości z samochodu"]},
        "fr": {"list": ["Des entrées que vous écrivez vous-même", "Des lignes qu'écrit un plugin", "Des valeurs de la voiture"]}
      }
    },
    {
      "link": {"url": "https://example.com/manual", "label": "Open the manual"},
      "l10n": {
        "de": {"link": {"label": "Anleitung öffnen"}},
        "pl": {"link": {"label": "Otwórz instrukcję"}},
        "fr": {"link": {"label": "Ouvrir le mode d'emploi"}}
      }
    },
    {"button": "values"},
    {
      "note": "A framed hint.",
      "level": "warn",
      "l10n": {"de": {"note": "Ein Hinweis im Rahmen."}, "pl": {"note": "Wskazówka w ramce."}, "fr": {"note": "Une remarque encadrée."}}
    },
    {
      "title": "More help",
      "more": "This part folds open.",
      "l10n": {
        "de": {"title": "Mehr Hilfe", "more": "Dieser Teil klappt auf."},
        "pl": {"title": "Więcej pomocy", "more": "Ta część się rozwija."},
        "fr": {"title": "Plus d'aide", "more": "Cette partie se déplie."}
      }
    }
  ]
}
```

</details>
