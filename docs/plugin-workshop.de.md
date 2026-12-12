# Plugin-Werkstatt

[🇬🇧 English](plugin-workshop.md) · 🇩🇪 Deutsch

Die **Plugin-Werkstatt** ist eine Seite dieses Handbuchs für alle, die Plugins schreiben: Du baust die Einstellungen eines Plugins mit Knöpfen und Feldern zusammen - oder schreibst den Text der `plugin.json` selbst - und siehst **die Einstellungsseite, die Car Assistant daraus zeichnet, live und im Aussehen der App**. Sie läuft nur auf dieser Seite der Webseite: Nichts wird irgendwohin geschickt, nichts gespeichert, nichts installiert und nichts ausgeführt.

<div data-workshop></div>

<noscript>Die Werkstatt braucht JavaScript. Die Beispiele unten zeigen dieselben Texte.</noscript>

<!-- repo-only:start -->
> Auf GitHub wird die Werkstatt nicht gezeichnet: Öffne das Handbuch auf der Webseite ([matze89x.github.io/ha-car-assistant](https://matze89x.github.io/ha-car-assistant/de/plugin-workshop.html)).
<!-- repo-only:end -->

**So geht es:** Die Knöpfe *Hinzufügen* setzen eine Einstellung ans Ende; jede Zeile hat *Mehr* für Startwert, Hilfetext, Grenzen und Auswahl sowie Pfeile zum Verschieben oder Entfernen. Der Code darunter folgt jeder Änderung - und wenn du den Code änderst, folgen die Felder. Die Vorschau ist das Aussehen der App selbst (ihre Style-Dateien und Schriften sind Kopien der Dateien der App).

**Was geprüft wird:** nur der erste Blick - ID, Name und Version des Pakets, Art und Schlüssel jeder Einstellung, die Auswahl einer Auswahl. Die App prüft mehr, wenn du ein Paket wirklich hinzufügst (Größen, Texte in anderen Sprachen, Dienste). Ein Text, den sie ablehnen würde, zeigt den Grund unter dem Code; die Vorschau behält den letzten guten Stand.

**Was sie nicht tut:** Sie startet keinen Dienst, spricht mit keinem Auto und kennt deine Dateien nicht. Um ein ganzes Plugin zu probieren, nimm `tools/plugin_dev.py` ([Hier anfangen](start-here.de.md)).

Die Beispiele unten sind dieselben, die die Werkstatt als Knöpfe anbietet. Kopiere eines in das Code-Fenster der Werkstatt, ändere ein Wort und sieh zu, wie sich die Seite ändert. Alle Felder stehen in [Plugins](plugins.de.md); die Regeln für eine Einstellungsseite, die sich wie die App anfühlt, stehen in [Plugin-Design](plugin-design.de.md).

## Minimal: vier Arten von Einstellungen

Ein Text, eine Zahl, eine Auswahl und ein Schalter - die kleinste brauchbare Seite.

```json
{
  "id": "my-plugin",
  "kind": "plugin",
  "name": "My plugin",
  "version": "1.0.0",
  "description": "Shows the smallest page of settings.",
  "settings": [
    {
      "key": "name",
      "type": "text",
      "label": "Name",
      "placeholder": "Garage",
      "help": "A text the person types."
    },
    {
      "key": "interval",
      "type": "number",
      "label": "Every ... minutes",
      "default": 15,
      "min": 1,
      "max": 120
    },
    {
      "key": "mode",
      "type": "select",
      "label": "Mode",
      "default": "a",
      "options": [
        {
          "value": "a",
          "label": "A"
        },
        {
          "value": "b",
          "label": "B"
        }
      ]
    },
    {
      "key": "notify",
      "type": "bool",
      "label": "Tell me about changes",
      "default": true
    }
  ]
}
```

## Reiter, Überschriften und eine Faltgruppe

`tab` (mit `id`, `label` und optional `icon`) beginnt einen Reiter - was vor dem ersten steht, ist der Reiter *Allgemein*, den die App auch mit ihren eigenen Teilen füllt; `section` ist eine Überschrift mit kurzem Hinweis, `group` ist eine Falte. Ein `password`-Feld wird nach dem Speichern nie wieder angezeigt.

```json
{
  "id": "my-tabs",
  "kind": "plugin",
  "name": "Settings in tabs",
  "version": "1.0.0",
  "description": "What comes before the first tab is the tab General; then a tab with a heading and a fold group.",
  "settings": [
    {
      "key": "user",
      "type": "text",
      "label": "User name"
    },
    {
      "key": "pass",
      "type": "password",
      "label": "Password"
    },
    {
      "type": "section",
      "key": "sec_net",
      "label": "Connection",
      "help": "A heading with a short note."
    },
    {
      "key": "host",
      "type": "text",
      "label": "Address",
      "placeholder": "https://example.com"
    },
    {
      "type": "tab",
      "id": "more",
      "label": "More",
      "icon": "wrench"
    },
    {
      "type": "group",
      "key": "grp_adv",
      "label": "Advanced"
    },
    {
      "key": "timeout",
      "type": "number",
      "label": "Timeout (s)",
      "default": 10,
      "min": 1,
      "max": 60
    },
    {
      "key": "debug",
      "type": "bool",
      "label": "Keep a log"
    }
  ]
}
```

## Ein Katalog aus Zeilen

Ein Fenster pro Zeile: **Nein / Ja**, und die Felder nur, solange dort Ja steht. `default: true` schaltet eine Zeile bei einer neuen Installation von Anfang an ein; mit `custom` kann die Person eigene Zeilen hinzufügen.

```json
{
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
          "default": true,
          "fields": [
            {
              "key": "address",
              "type": "text",
              "label": "Address",
              "required": true,
              "max_length": 40
            },
            {
              "key": "factor",
              "type": "number",
              "label": "Factor",
              "min": 0,
              "max": 100,
              "step": 0.1,
              "default": 1
            }
          ]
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
              "options": [
                {
                  "value": "a",
                  "label": "A"
                },
                {
                  "value": "b",
                  "label": "B"
                }
              ]
            }
          ]
        }
      ],
      "custom": {
        "label": "Own rows",
        "max_rows": 5,
        "fields": [
          {
            "key": "address",
            "type": "text",
            "label": "Address",
            "required": true
          }
        ]
      }
    }
  ]
}
```

## Statuszeilen und ein Hinweis

Ein `value` ist eine Zeile zum Lesen, nicht zum Tippen: Der Dienst schreibt sie (`PUT plugin-settings`), die Listen in `state` färben eine Zeile grün, gelb oder rot. `info` ist eine Textzeile zwischen den Einstellungen.

```json
{
  "id": "my-status",
  "kind": "plugin",
  "name": "Status lines",
  "version": "1.0.0",
  "description": "Lines the service fills in, and a note.",
  "settings": [
    {
      "type": "info",
      "key": "note",
      "label": "Good to know",
      "help": "A line of text between the settings."
    },
    {
      "key": "state",
      "type": "value",
      "label": "Connection",
      "default": "waiting",
      "state": {
        "ok": [
          "connected"
        ],
        "warn": [
          "waiting"
        ],
        "bad": [
          "failed"
        ]
      }
    },
    {
      "key": "last",
      "type": "value",
      "label": "Last reading",
      "default": "-"
    },
    {
      "key": "on",
      "type": "bool",
      "label": "Read every hour",
      "default": true
    }
  ]
}
```

