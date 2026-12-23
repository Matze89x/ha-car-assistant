# Plugin design

🇬🇧 English · [🇩🇪 Deutsch](plugin-design.de.md)

A plugin's settings page is drawn by Car Assistant itself, so it looks like the rest of the app **without any CSS from you**. This page lists the few rules, the fields that give you the look, and a complete example. It is written for people and for AI assistants (see [Plugin with an AI assistant](plugin-ai.md)). Everything here is optional: a plugin that uses none of it keeps working and looks as before.

**Pictures first:** the [Plugin gallery](plugin-gallery.md) shows every kind of setting and page with the lines of `plugin.json` that make it.

## The rules in short

1. **One short hint.** A field has a `label` and, if needed, ONE short `help` (about 120 characters; the hard limit is 300). Explanations belong in your manual page (a `kind: "frame"` page), not on the settings page.
2. **No symbol on a row.** The app draws a field's `help` as small grey text; `help_fold: true` folds it away behind a small arrow.
3. **Tabs for topics, sections for groups.** A tab is a topic (`label` up to 40 characters, optional `icon`). A `section` groups fields inside a tab; do not start a tab with one just to repeat the tab's name.
4. **Fold the rare.** Put expert settings in a `group` (folded unless `open: true`).
5. **Save is bottom right, other buttons left.** The app does this for you.
6. **Icons come from the app's set** (`icon` at the plugin, a tab, a section or a group). A name the app does not know is dropped.
7. **A card holds about six fields or one topic.** More: split it into tabs or groups.

## The means

| Key | On | What it does |
|---|---|---|
| `icon` | plugin, `tab`, `section`, `group` | a symbol from the app's set (for example `settings`, `tools`, `bell-outline`, `ev-station`; all names: `python tools/check_plugin.py --icons`) |
| `columns: 2` | `tab` | two columns of fields from tablet width (one on a phone); `section`, `group`, lists and text areas take the whole width |
| `help` | `tab` | the info tile at the top of the tab: one or two plain sentences on what to do here (translate it in `l10n`) |
| `l10n.<lang>.name_label` / `value_label` | `list` | the names of the two cells of a list in another language |
| `wide: true` | a field | takes the whole width in a two-column tab |
| `help_fold: true` | a field | the hint folds away (a tap opens it) |
| `type: "group"` | settings | a folding group: every field after it belongs to it until the next `group` or `section`; `label`, `help`, `icon`, `open`, `show_if` |
| `style: "segmented"` | `select`, `radio` | the options in one row (2 to 6), the chosen one marked |
| `style: "chips"` | `multiselect` | the options as tap-able chips instead of switch rows |
| `copy: true` | `value` | a *Copy* button beside the value (an address the person must paste elsewhere) |

The first tab of a plugin is always the app's own *General* (login, token, log and uninstall live there), whatever you call it: your first own tab is the *second* one, or put your first settings before any `tab` and they stand in *General* too.

The existing types (`text`, `password`, `number`, `slider`, `bool`, `select`, `radio`, `multiselect`, `list`, `textarea`, `color`, `date`, `time`, `url`, `email`, `value`, `info`, `section`, `tab`) and `show_if` are described in [Plugins](plugins.md).

## Pages of your own service (`kind: "frame"`)

A page of your service is shown in a frame. Load the app's kit with the `kit` parameter (`/frame-kit.css?theme=<design>`), then build with these classes: `.stack` (a column of windows with ONE distance), `.card`, `.hint`, `.fields` / `.fields.cols` (two columns from 700 px), `.rows` (lines between rows, none at the edges), `.row` (label left, value right), `.switch-row` with `input.switch` (the round switch), `.seg` (segmented buttons), `.steps` with `li.done|run|err|wait` (progress), `.fold` (details), `.empty`, `.badge`, `.notice`, `.bar` (other buttons left, the main action right). The page receives `lang` in its address: write your texts for it and fall back to English.

## A complete example

```json
{
  "id": "example-charger",
  "name": "Example charger",
  "version": "1.0",
  "kind": "plugin",
  "icon": "ev-station",
  "settings": [
    {"type": "tab", "id": "main", "label": "Charger", "icon": "ev-station", "columns": 2},
    {"key": "status", "type": "value", "label": "Status", "state": {"ok": ["Ready"], "warn": ["Waiting"]}},
    {"key": "address", "type": "value", "label": "Address", "copy": true},
    {"key": "mode", "type": "select", "style": "segmented", "label": "Mode", "default": "normal",
     "options": [{"value": "normal", "label": "Normal"}, {"value": "eco", "label": "Eco"}, {"value": "fast", "label": "Fast"}]},
    {"key": "limit", "type": "slider", "label": "Charging limit", "min": 50, "max": 100, "step": 5, "unit": "%", "default": "80"},
    {"type": "section", "label": "Messages", "icon": "bell-outline"},
    {"key": "notify", "type": "bool", "label": "Tell me when it is full", "help": "A message on your phone.", "help_fold": true},
    {"key": "services", "type": "multiselect", "style": "chips", "label": "Show", "options": [{"value": "a", "label": "Cost"}, {"value": "b", "label": "Power"}]},
    {"type": "group", "label": "Expert", "icon": "tools", "help": "Only change this if you know why."},
    {"key": "poll", "type": "number", "label": "Ask every (seconds)", "default": "60", "wide": true},
    {"type": "tab", "id": "more", "label": "More"},
    {"key": "note", "type": "textarea", "label": "Note"}
  ]
}
```

Check it with `python tools/check_plugin.py <folder>`: it warns about long hints, a tab that starts with a section, more than about eight fields in a tab without a group and unknown icons.
