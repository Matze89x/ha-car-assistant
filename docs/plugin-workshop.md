# Plugin workshop

🇬🇧 English · [🇩🇪 Deutsch](plugin-workshop.de.md)

The **plugin workshop** is a page inside the app for people who write plugins: you type the text of a `plugin.json` and see **the settings page Car Assistant draws from it - live, as you type** (below it on a phone, beside it on a wide screen). Nothing is saved, nothing is installed and nothing runs: the text is read and drawn, nothing else.

**Where:** *Plugins -> Add* has a window *Plugin workshop*. Only people who may manage the app can open it.

**What it checks:** the same code that checks an uploaded package. A text that the app would refuse shows the reason (for example a missing `id`, a wrong field type, or a comma too many) instead of the preview. The settings are drawn exactly as the real page draws them: tabs, headings, folds, switches, rows of a catalogue, status lines. The fields can be tried; their values are thrown away.

**What it does not do:** it does not start a service, does not talk to a car and does not know your files. Use `tools/plugin_dev.py` ([Start here](start-here.md)) to try a whole plugin.

The examples below are the same ones the workshop offers as buttons. Copy one into the workshop, change a word and watch the page change. All fields are listed in [Plugins](plugins.md); the rules for a settings page that looks native are in [Plugin design](plugin-design.md).

## Minimal: four kinds of settings

A text, a number, a choice and a switch - the smallest useful page.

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

## Tabs, headings and a fold group

`tab` (with an `id`, a `label` and an optional `icon`) starts a tab - what comes before the first one is the tab *General*, which the app also fills with its own parts; `section` is a heading with a short note, `group` is a fold. A `password` field is never shown again once saved.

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

## A catalogue of rows

One window per row: **No / Yes**, and the fields only while it says Yes. `default: true` puts a row on from the start of a new install; `custom` lets the person add rows of their own.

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

## Status lines and a note

A `value` is a line to read, not to type: the service writes it (`PUT plugin-settings`), the `state` lists colour a line green, amber or red. `info` is a line of text between the settings.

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

