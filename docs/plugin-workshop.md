# Plugin workshop

🇬🇧 English · [🇩🇪 Deutsch](plugin-workshop.de.md)

The **plugin workshop** is a page of this manual for people who write plugins: you put the settings of a plugin together with buttons and fields - or write the `plugin.json` text yourself - and see **the settings page Car Assistant draws from it, live, in the look of the app**. It runs only in this page of the website: nothing is sent anywhere, nothing is saved, nothing is installed and nothing runs.

<div data-workshop></div>

<noscript>The workshop needs JavaScript. The examples below show the same texts.</noscript>

<!-- repo-only:start -->
> On GitHub the workshop is not drawn: open the manual on the website ([matze89x.github.io/ha-car-assistant](https://matze89x.github.io/ha-car-assistant/plugin-workshop.html)).
<!-- repo-only:end -->

**How it works:** the buttons *Add* put a setting at the end; every row has *More* for the start value, help text, limits and choices, and arrows to move or remove it. The code below follows every change - and when you change the code, the fields follow. The preview is the app's own look (its style sheets and fonts are copies of the app's files).

**What it checks:** the first look only - the id, name and version of the package, the type and key of every setting, the choices of a selection. The app checks more when you really add a package (sizes, texts in other languages, services). A text it would refuse shows its reason under the code; the preview keeps the last good state.

**What it does not do:** it does not start a service, does not talk to a car and does not know your files. Use `tools/plugin_dev.py` ([Start here](start-here.md)) to try a whole plugin.

The examples below are the same ones the workshop offers as buttons. Copy one into the code window of the workshop, change a word and watch the page change. All fields are listed in [Plugins](plugins.md); the rules for a settings page that looks native are in [Plugin design](plugin-design.md).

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

