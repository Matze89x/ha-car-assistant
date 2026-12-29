# Plugins and integrations

🇬🇧 English · [🇩🇪 Deutsch](plugins.de.md)

> **New here?** Start with [start-here.md](start-here.md) - a first integration or plugin running on your computer in ten minutes. The guide for reference: [plugin-guide.md](plugin-guide.md).
>
> **Only want to connect your car?** [Connect your car](connect.md) is the simple way - no code, step by step.

Everything here belongs to **one car**: each car can be connected differently, and which integrations are possible can depend on the plugin. You manage it under *Car → More → Integrations*.

- A **plugin** is the connection to a car (something in the car or next to it). Setting it up creates its token for the [Plugin API](api.md); the plugin uses it to exchange data between the car and Car Assistant.
- An **integration** is an optional extra for that car (for example a web radio). It has settings but no token unless it needs one.

## What a plugin is - a connection to the outside
Car Assistant never talks to a car - or to any other outside system - itself. **Every connection to the outside is a plugin**: to a car, to a web service you log in to, to a cloud account, to a device or program. A plugin talks to the app **only through the [Plugin API](api.md)** - the same interface for all of them - and may do whatever its own side needs: log in somewhere (the credentials are settings of the plugin, a `password` field), fetch information, serve pages or data to a device, pass on what the app needs. What is behind it does not matter:

- a device **in the car** or next to it (a small computer, an OBD adapter, ...),
- a **manufacturer app or cloud account** (a bridge that reads the brand's own app / online service),
- **any web service** with or without a login (weather, news, traffic, fuel prices, ...),
- **Home Assistant itself**: a plugin that looks for entities that already deliver this information (from an integration you have installed) and passes them on,
- or anything else that can make an HTTP request.

An *integration* never calls the Plugin API and has no token. It may ask a plugin for information (the plugin offers the interface); the plugin then asks the car, the web or whatever it connects to.

Reading comes first (position, doors, fuel / battery level, charging, tyres, messages, ...). Towards the car there are two things only: the **debug** switch (see the API page) and a small set of commands, a button with `command` (see [Commands to the car](#commands-to-the-car-command-on-a-button)), which a person always has to press. Everything the pages show a car can do must come through this interface, so the demo cars play their whole life through it too.

## Flow, like in Home Assistant
1. **Upload** a package (or pick an optional one offered on the page). It is listed as *uploaded*.
2. **Set up** – fill in its settings. A plugin now gets its token (an administrator can read it again on its settings page).
3. When *set up* you can **change the settings**, **replace the token** or **remove** it (the token is revoked). You can also remove it before setting it up.

**Before anything is installed**, the page of the package (*Plugins → Add*, then its tile) says what the package does - read from its description, nothing of it runs: what it **sends** to the app, what it **reads** from the app, what it **offers** (routes of its service, pages, actions, a destination for the map) and what it **brings along** (files, data packages, a connection file, a token, settings it may change itself). A package that declares nothing says so. At the bottom there are two buttons: **Deny** (left) and **Allow** (bottom right); for a package with its own code or files, *Allow* also approves exactly what is listed. So declare `interfaces` completely (direction, name, path and the names of the fields): that is what a person reads before saying yes.

## The package
A `plugin.json`, or a `.zip` with a `plugin.json` at its root (max. 100 kB). Only this description is read and stored. **Nothing in a package is executed** – the plugin itself runs elsewhere and talks to the API. The one exception is a plugin with a [service](#plugins-with-a-service), which has to come from a source and be approved by an administrator.

```json
{
  "id": "my-plugin",
  "kind": "plugin",
  "name": "My plugin",
  "version": "1.0.0",
  "description": "What it reads from the car.",
  "author": "Your name",
  "homepage": "https://github.com/you/my-plugin",
  "settings": [
    {"key": "host", "label": "Address of the car module", "type": "text", "help": "optional help text"},
    {"key": "account_key", "label": "Key", "type": "password"},
    {"key": "verbose", "label": "Detailed log", "type": "bool"}
  ]
}
```
| Field | Rule |
|---|---|
| `id` | required; 2–41 characters: lower-case letters, digits, `-`, `_` |
| `kind` | `plugin` (default) or `integration` |
| `name`, `description`, `author`, `version` | text, shortened if too long |
| `homepage` | only `https://` links are kept |
| `min_app` | optional: the oldest Car Assistant the package runs on (`"0.7.22"`); an older installation neither offers the update nor installs the package - also give it in the `index.json` of the source ([sources.md](sources.md)) |
| `settings` | the fields of the settings page: `key` (`a-z0-9_`), `label`, `type` (see the table in [Settings page](#settings-page)), optional `help` |

A package can be added once per car. Passwords are stored but never shown again; leaving a password field empty keeps the stored one. A plugin reads its own settings with `GET /api/v1/vehicles/<id>/plugin-settings` and its token (a password is only ever `***` there).

## Writing a plugin
1. Read your car's values in your plugin (that part is specific to the car and stays in your plugin).
2. Map them to the standard fields of the [Plugin API](api.md) and send them with the plugin's token.
3. Describe it with a `plugin.json` and share it.

### Which way for which data
| You have | Send it as | Where it ends up |
|---|---|---|
| Standard values (mileage, tank, position, doors, tyres, AdBlue, oil, speed limit, messages, …) | `POST …/data` | Home, Security, widgets, notifications |
| Positions of a drive, many at once (gzip) | `POST …/track` | current position and speed; history readable through the API |
| Anything that has no standard field (flags, diagnostics) | `POST …/signals` | kept and shown on the plugin's *Logs* page, readable through the API |
| Entries of an integration page (for example control units for *Coding*) | `POST …/modules/<integration>/<page>` | the integration's page, with the same checks as the form |
| Debug lines | `POST …/logs` (only while debug is on, see `control`) | the plugin's own *Logs* page |
| What the dashboard asks of the plugin | read `control` in every answer or `GET …/control` | first switch: debug |
| Entries a person keeps in an integration (for example the station list) | `GET …/modules/<integration>/<page>` | read-only for the plugin |

What the app deliberately does **not** do: it fetches no news, traffic or weather for the car, it talks to no car by itself, and a plugin keeps no log book: the one exception is a fill-up the car noticed (`POST …/refuel` makes a fuel entry); it makes no service entries. It delivers readings, people keep the book.

## Scenarios (demo plugins)

A plugin that is installed **from a source** may carry a `simulation` object in its `plugin.json`. Car Assistant then plays it while the plugin is switched on (the switch on its tile) and sends one report per `interval_s` seconds through the normal interface (`POST /api/v1/vehicles/<id>/data` with the plugin's token) - the same way a real plugin would. An uploaded package is never played.

```json
"simulation": {
  "interval_s": 5, "timelapse": 12,
  "places": [ { "name": "Home", "lat": 52.52, "lon": 13.405 }, { "name": "Office", "lat": 52.50, "lon": 13.438 } ],
  "cycle": [["parked", 3], ["enter", 1], ["start", 1], ["drive", 8], ["stop", 1], ["leave", 1]],
  "fuel": { "pct_per_km": 0.1, "km_per_pct": 10 },
  "electric": { "pct_per_km": 0.27, "km_per_pct": 5.2, "charge_below_pct": 40, "charge_step_pct": 9, "charge_limit_pct": 80, "charge_kw": 11 },
  "warnings": [ { "code": "washer_fluid", "text": "Washer fluid low" } ]
}
```

At least two `places`; everything is bounded and unknown keys are dropped. The player adapts to the car it plays: a combustion car drains its tank, an electric car its battery (and plugs in when it is low); a car with **two energies** - a plug-in hybrid, a range extender - drives on the battery first, lets the engine take over when the battery is down and plugs in when it is low, and reports the tank and the battery each on its own (`fuel_level_pct`, `battery_pct`, `electric_range_km`, the consumption of each). The `electric` rates are made for a car with a big battery; a small battery fills and empties faster in percent. An electric car is charged up to `charge_limit_pct` while it is parked, never drives below 12 % and reports no engine values; a combustion car also reports `gear`, `engine_rpm` and `boost_bar`. Where the car names its tank or battery size, `fuel_amount` follows the level. See the *Demo connector* in the [sources repository](https://github.com/Matze89x/ha-car-assistant-sources).

A scenario may also carry a **`scan`**: the car then delivers a made-up diagnostic scan now and then, through the interface a real plugin uses (`POST /api/v1/vehicles/<id>/scan`, see the [Plugin API](api.md)), so the Security page, the comparison with the scan before and the message for a new fault code can be tried.

```json
"scan": {
  "every": 6,
  "units": [
    { "id": "01", "name": "Engine", "only": "fuel", "info": { "model": "EX-ECM 4200", "odx": "EX_ECU_0042" },
      "script": [ [ { "code": "P0171", "status": "pending", "count": 1 } ], [ { "code": "P0171", "status": "stored", "count": 4 } ], [] ] },
    { "id": "08", "name": "Climate", "script": [ [] ] }
  ]
}
```

At the end of every `every`-th drive (1 - 50, default 6; the first drive is one) - the car has arrived and its ignition is still on - the player sends one scan: the control units that answer, a few live values and the odometer. `script` is what a unit reports in the first scan, in the second and so on - a list of fault codes written as in a real scan, `[]` for a clean one - and it starts again after the last. `only` (`"fuel"` or `"electric"`) keeps a unit for that kind of car: an electric car has a drive where another car has an engine; a plug-in hybrid counts as a car with fuel. Every step of a script follows the rules of a real scan (id, `info`, codes, status, freeze frame); what the interface would refuse is left out when the package is read. An app that does not know `scan` plays the drive as before.

## Files of a package (downloads without a service)
A package may bring checked **binary files** that the app hands out itself - for example the program for the device in the car or a ready data package. No service has to run. The package stays readable; the binaries are only material to download and are **never executed**. Download only from sources you trust.

```
"files": [{"name": "carassistant.jar", "path": "assets/carassistant.jar", "label": "Program for the car", "note": "...",
           "sha256": "<checksum>", "size": 125840}],
"bundles": [{"name": "install.zip", "label": "Data package",
             "entries": [{"from": "scripts/custom.sh", "to": "mod/custom.sh"},
                         {"from": "assets/carassistant.jar", "to": "mod/carassistant/carassistant.jar"}]}],
"docs": "Get {file:carassistant.jar} and put it on the card."
```

- **`files`** (at most 10): allowed endings `.jar .zip .bin .json .txt .md .pdf` (a fixed list, nothing runnable), at most 8 MB each and 20 MB together. `sha256` and `size` are required, and the same checksum and size stand in the index (`plugins/index.json`, `"files": [{"name", "sha256", "size"}]`) next to the checksum of `package.zip`. When one file does not match, **nothing** is unpacked or offered.
- **Storage:** on install the files go, read-only, into a folder of the app (`plugin-files`) - apart from the code folder and closed to the service. They are not unpacked and not opened.
- **Delivery:** `GET /plugins/<id>/files/<name>` for **signed-in people** only, with `Content-Disposition: attachment`, the `Content-Type` of the ending and `Cache-Control: no-store`. It works while a service is stopped. When the plugin is removed, the files are deleted.
- **Approval:** the files are listed with their checksums on the approval page (the same one as for a service) and on the package page before installing; nothing is handed out before an **administrator approves** exactly this list. A new version with other files (or another service description) is approved with the *Update* you press, if you approved the package before.
- **`bundles`** (at most 5, up to 40 entries): a zip the app **builds on request** from files of the package - its text files (also `.sh`, as text; they are never run) and its `files`. Order, paths and the times are fixed, so the same package always gives the same bytes. The source of an entry is always a file of the package, never something from the net; paths without `..`. A bundle is offered like a file. **Exception: `connection_file_to`** (a path in the zip, only with a `connection_file` in the manifest): the app puts the connection file there, filled with the token of that run. Such a bundle is never offered as a plain download; it is built only in step 3 of the set-up guide (`setup` step `files`, listed in its `bundles`) for an administrator, after the token was compared with the stored fingerprint, with `Cache-Control: no-store`, and nothing of it is stored. The page warns that the zip holds the token like a password. Bundles without the key never contain the token. A bundle may carry `l10n` (`label`, `note` per language) like the settings; the guide shows only the label and note of the bundle, its list of entries not at all, and one token field for all such bundles (the single connection file is folded away behind *Load the file alone*).
- **Where it shows:** the group *Files* on the page *Info* and on the settings page of the plugin: button, name, size, short checksum, the note, and for a bundle what goes into it. In `docs`, `{file:carassistant.jar}` becomes a link to the file.
- **Build and check:** `tools/build_plugin_package.py` takes the files from `assets/`, fills `sha256` and `size` in `plugin.json` and writes the files into the index; `tools/check_plugin.py` checks them (sizes, checksums, index, bundle sources, `{file:...}`).
- **`hidden: true`** on a file: it is not offered as a download (`GET /plugins/<id>/files/<name>` answers 404), it is not listed on its own under *Files for the car* or on the page *Info*, and `{file:<name>}` in `docs` stays text. It stays on the approval page with name, size and checksum (marked *for the service only*), counts as approved like every file (changing `hidden` needs a new approval), may be an entry of a `bundle`, and is readable by a service with `"files": "read"` (see below). Anything but a yes / no refuses the package.
- **A service that reads the files of its package.** `"service": {"entry": "svc.py", "files": "read"}` gives the service the environment variable **`CA_FILES_DIR`**: a folder with exactly the `files` of the package under their `name`, **read-only** (the service cannot write or change them; every file is checked against its checksum and size when the copy is made). Typical use: a service that builds ONE zip from its own binaries (`hidden: true`) and the person's choices. The key is part of the approval - the approval page says *Reads the package files* with the list and checksums, and a new version that adds or removes the key is approved with the *Update* you press (if you approved the package before), otherwise it needs a new approval. Without the key the service does not see the files (they lie in a folder that is closed to it); any other value than `"read"` refuses the package.
- **Own styles and code of the pages (`custom.css`, `custom.js`).** A package that has pages may bring two files, named exactly like this and lying at the top of the package (path = name), in `files` (checksum and size like every file): **`custom.css`** (up to 40 KB) and **`custom.js`** (up to 60 KB). They are `hidden` automatically (never a download). They are loaded **only on the pages of that package** (never on another page, never before the file was approved), and the address carries the checksum, so a new version is fetched once and then kept. **The style sheet is scoped and cleaned by the app:** every rule applies below `main[data-int="<id>"]` (`html`, `body`, `:root` mean that page root; a sibling selector is dropped), and left out are `@import`, `@property`, `@counter-style`, `@font-face`, every address except `data:`, `position` other than `static` / `relative` / `absolute`, `var()` in `position` and `z-index`, `all`, escapes (a backslash outside a string), `expression()` and the like, rules inside rules and every selector, value or condition that is not closed in itself (a lone bracket, a quote that runs over a line break, an address with a bracket in it) - a `z-index` above 10 is set to 10; `@keyframes` (their names get `pkg--<id>--` in front (no package can replace an animation of the app), the references in `animation` follow), `@media`, `@supports` work. **The script** is served inside its own function (every run has its own scope, so a `const` at the top is fine when the page is opened again), runs after the page is built (`defer`), needs no `DOMContentLoaded`, and meets the unchanged CSP (no `eval`, no inline script). It runs **only while one of the package's pages is open** and has to clean up after itself on the document event **`ca:leave`** (a soft page change does not reload the page; only listeners on `document` and `window` are removed for you). It runs in the browser of everybody who opens the page and can do there whatever that person can do in the app. **Approval:** the approval page and the install page list both files with their **full checksum** and a warning; installing the package is the approval (the page warns first, one click); an *Update* keeps it, also when these files changed (owner's order, 2026-12-20). **Hooks on the display pages:** every value cell (`.dsp`) carries `data-shape` (`ring`, `bar`, `number`), `data-pct` (0-100; missing for a number and while there is no value) and the style variable `--v` (the same number, 0 when missing); the ring is `.dsp-ring > svg > .dsp-track + .dsp-arc`, the bar `.dsp-barline > i`. A live page draws its cells again every few seconds, so decorate again after that (they are new elements). A ring or bar with **`"animate": "sweep"`** in its item drives 0 → 100 % → its value once when the page opens, done by the app (not under *reduce motion*) - no code needed.
- The rule "a package is readable (only text and plain images)" applies to everything except `files`. (`custom.css` and `custom.js` are the two files with these endings that a package may name in `files`, see below.)

## Values on Home (`tiles`)
A plugin or integration can put **values** on the Home page of the car, while it runs. They show as lines of the widget *Vehicle data* (until 0.9.19 each was a small tile of its own; the `tiles` key is unchanged and keeps working):
```
"tiles": [
  {"id": "cabin", "label": "Cabin", "icon": "weather-cloudy", "signal": "my_plugin.cabin_temp", "unit": "°C", "decimals": 1},
  {"id": "speed", "label": "Speed", "data": "speed_kmh", "unit": "km/h", "l10n": {"de": {"label": "Tempo"}}},
  {"id": "service_days", "label": "Service in", "data": "service_due_days", "unit": "days", "l10n": {"de": {"label": "Service in", "unit": "Tage"}}}
]
```
An entry takes its value from a raw signal the plugin delivered (`signal`, see `POST …/signals`) **or** from a standard number of the Plugin API (`data`, for example `speed_kmh`). At most 8 entries; `icon` is from [icons.md](icons.md); `unit` and `decimals` (0-3) are optional. `l10n` translates the `label` **and the `unit`** per language (the unit of a plugin's own translation wins); without a translated unit the app translates the time words it knows itself - `days`, `hours`, `minutes`, `weeks`, `months`, `years` (singular too) - into the language of the app (*Tage*, *Std.* ...), any other unit is shown as written. A value shows only **while the plugin is running and a value exists**; it shows on its own (also for a person who ticked their own list), and the person can untick it in the settings of *Vehicle data*.

## Credentials of a plugin
A plugin that logs in to a web service keeps the credentials in its settings (a `password` field: hidden in the page, blank = keep). The values lie in the database of the app, are handed to the plugin's service in `settings.json` and are part of a backup **only when it was made with a passphrase** ([backups](backup.md)): then they travel in its encrypted block and come back after a restore, also on another system. They are never shown, logged or put into the traffic view, and they are stored **encrypted** in the database (the key lies in `secret.key` in the data folder and is never part of a backup file). The access key of a source is stored the same way.

## Settings page

**What it looks like.** The pictures show the page patterns (`python tools/design_variants.py > plugin.json` makes the package: upload it and try every kind of field yourself).

![Every plain kind of field](screenshots/en/pattern-fields.png)

![A choice of one, of many and the interfaces](screenshots/en/pattern-choices.png)

![A run of switches](screenshots/en/pattern-switches.png)

![A tab with two columns](screenshots/en/pattern-two.png)

![Headings, values the plugin sets, a fold and an output box](screenshots/en/pattern-status.png)

![A catalogue of rows with its small fields](screenshots/en/pattern-rows.png)

A row of a list you can sort (`"sortable": true`) stays open while it is on. Without sorting, a row with an icon or a channel folds its fields away when it has a line `last` or a box; a row with an icon and nothing to fill in is one line. Of the rows that fold, one is open at a time: opening a row closes the others (a row with an error stays open), and nothing typed is lost. An opened row carries the page's *Save* at its foot (a row just added says *Add*); after saving, the page stands at that row again. On a tab with such rows there is no *Save* under the sections: it appears there only when the page holds something no open row carries (a switch, a row added, taken away, moved or closed, a setting beside the list), and goes again when that is put back as it was; a plugin that was never saved has it from the start. In the list of channels a channel another row of the page takes is shown as occupied, also before anything is saved, and one a row has let go of is free again; what other plugins hold is asked again each time a row or a list opens, and the server checks once more when it saves.

![Rows that fold, and a row with nothing to fill in](screenshots/en/pattern-folding.png)

*Manage* shows each plugin as a tile. Its name opens the settings page; the switch in the head starts and stops it (plugins *Running* / *Stopped*, integrations *On* / *Off*); the one line at the bottom holds *Uninstall* (the bin), *Logs* (plugins, and packages with a service), *Settings*, the package's own buttons and, on the right, the one main action: *Review and approve*, *Update* (a newer version is offered; it opens the update window with both versions and the changelog, see [sources.md](sources.md#updating-a-package)), *Set up* (only while the set-up guide has open steps) or *Open*. The set-up guide (when the plugin brings one), and *Uninstall* are on the settings page. *Settings* opens a **page of its own** (Back leads to *Manage*) with everything the user can change: the fields from `settings` in the `plugin.json`, and the connection token (*New token*). Nothing is saved before *Save*; wrong entries are named and nothing is saved until they are fixed. It works like the settings of Home Assistant: you describe the options as JSON, the app turns them into switches, choices, sliders and so on.

The **settings page** of a plugin keeps every card short: it says one thing in as few lines as it can. Nothing about logs stands here: the switch for debug logs and the lines live on the page [Log data](logs.md). **Token** is ONE window: the token itself (an administrator reads it and copies it with the button; where the app does not keep it, only its fingerprint stands there) and the button *New token*, side by side where there is room and one under the other on a phone, with one short line of information. To reinstall a plugin and keep its token, note the token down first: the set-up guide lets you enter it as the existing token (step 2). **Uninstall** is a danger zone: it says what is lost (the plugin with its settings, its token and its log; what only this plugin delivered goes too - trips, fuel entries, the odometer and the position stay) and asks again with the name of the plugin before anything is removed.

| `type` | what the user sees | extra keys |
|---|---|---|
| `text` (default) | one line | `placeholder`, `unit`, `required` |
| `textarea` | several lines | `rows` (2-12), `placeholder`, `required` |
| `password` | hidden; blank = keep the saved secret | `required` |
| `number` | a number, checked against the bounds | `min`, `max`, `step`, `unit`, `required` |
| `slider` | a slider with its value shown | `min` (0), `max` (100), `step`, `unit` |
| `bool` | a switch, drawn by the app at the right end of its row (like on an iPhone; a plugin cannot place it elsewhere) | `default`: `true` / `false` (or the text `"1"` / `"0"`; it starts off without one) |
| `select` | a dropdown | `options`: `[{"value": "eco", "label": "Economy"}]` (at most 30; a value has no comma); with `"style": "segmented"` (also `radio`) one bar like the tabs, which scrolls sideways when it is too wide, and an option may carry an `icon` |
| `radio` | choose one of a few, all visible | `options` |
| `multiselect` | tick any of a few (checkboxes) | `options`; stored as `a,b` |
| `interfaces` | a **menu of the interfaces** of the Plugin API the plugin fills: tick what it delivers, what another plugin of the car holds is locked (see below) | `offers` (names of fields of the [Plugin API](api.md); none = all that have a name), `default` (a list of names ticked from the start, `[]` = none); stored as `a,b`, a service gets a list |
| `items` | a **catalogue of rows**, each with No / Yes and small fields of its own, drawn as one window per row (see below) | `catalog`, `custom`; stored as ONE text (JSON) |
| `list` | rows of a name and a value (for example news feeds and their addresses), add / remove, and put in order with the **handle on the left of each row** (drag it with the mouse or a finger, or press the arrow keys on it), at most 30; the service gets them in the order shown as `[{"name", "value"}]` | `name_label`, `value_label`, `value_max`, `columns`, `min_rows`, `templates`, `default` (see below) |
| `url` | a web address (http / https), checked | `required` |
| `email` | an e-mail address, checked | `required` |
| `time` | a time `HH:MM` | |
| `date` | a date `YYYY-MM-DD` | |
| `color` | a colour picker; stored as `#rrggbb` | |
| `section` | a heading (with `help` as text) that groups the fields below it | |
| `tab` | a tab of the settings page: `id` (lower case, `_`), `label`, optional `icon` (an app icon) and `l10n`. Every setting after it belongs to this tab, until the next `tab`; settings before the first `tab` form the tab *General*. Without `tab` (or with only one) the page stays one list. Everything around the settings (set-up guide, files, the token and the connection file, uninstall) sits under the first tab. A tab holds no value, `show_if`, `advanced` and the key of each setting work as before. The first tab is always called *General* on the page, whatever its `label` says (see [The tab General](#when-things-show-and-the-tab-general)). | `id`, `label`, `icon` With `"cards": true` on a `tab`, every `section` in it is a window of its own. In a tab with `cards`, a `value` with `"head": true` stands small at the right of the heading, and a `section` may carry `popup` (`label` of the button, `text`, up to 6 https `links` of `label` / `url`, `l10n`): a *Help* button. |
| `info` | a text only (`label` bold, `help` as text), nothing stored | |
| `group` | a folding group: every field after it belongs to it until the next `group` or `section` | `label`, `help`, `icon`, `open`, `show_if` |
| `value` | a line only the service writes (see [Freedom for the plugin](#freedom-for-the-plugin-its-own-steps-settings-and-values)) | |

The keys for the look (`help_fold`, `wide`, `chips`, `copy`, `columns`) are described in [Plugin design](plugin-design.md).

**Order, one column, lines to read.** An `items` setting with `"sortable": true` shows the handle on each row of its catalogue; the person puts the rows of a group in order, and the stored object carries `"_order": [ids of all rows]` (rows a newer version brings stand at the end; without `_order` use the order of the catalogue). A row may carry `show_if` (the same form as a setting's): it is drawn only while that holds; its stored value and place stay. A row of the catalogue may name an `icon` (an app icon), drawn before its name. A `tab` with `"columns": 1` keeps its status lines (`value`) in one column. A page with tabs has no heading of its own; a `tab` may give one with `title` (60 characters, also in `l10n`); a tab that holds only `value`, `info` and `section` fields has no *Save* button.

**No label.** A `label` that holds only zero-width spaces (U+200B) draws no label above a segmented or radio choice, a `multiselect`, an `items` or a `list` setting (for example below a `section` heading that already says it).

**More on `list`.** `columns` (at most 3): more cells in a row than a name and a value - `[{"key": "second", "label": "Second line", "max": 80, "l10n": {"de": {"label": "Zweite Zeile"}}}, {"key": "logo", "label": "Logo address"}]`. `key` is a lower-case name (`a-z`, digits, `_`, at most 20 characters; not `name`, `value`, `label`, `l10n`, and not twice), `max` the length of the cell (1 to 500, default 120). `value_max` (1 to 500, default 200) sets the same for the `value` of the row (a long stream address); the name stays at 80. A text longer than its limit is **refused with a message and nothing is saved** - never cut quietly, because an address cut in the middle leads nowhere; the page itself stops typing at the limit. A column that cannot be used is left out; more than three are not read. The page shows the extra cells under the name and the value, in pairs. The service gets every row as `{"name", "value", "second", "logo"}` - every column a key of its own, an empty cell is `""`. Stored (and given to `{key}` in `env`) the row is one line `name | value | second | logo`; a `|` inside a cell is replaced by a blank. A list without `columns` stays as it was (name and a value that takes the rest of the line). `default` rows and `templates` may carry the same keys (`{"name": "Radio A", "value": "https://...", "second": "News"}`). `min_rows` counts a row as soon as one of its cells is filled. `min_rows` (1 to 30): saving with fewer rows is refused with a plain message and the last rows cannot be removed. `templates` (at most 30): `[{"label": "Comfort <-> Dynamic", "name": "ADS Comfort Dynamic", "value": "comfort_dynamic", "l10n": {"de": {"label": "..."}}}]` - the page shows a select of the ready-made rows and a button *Add* that appends the chosen row; after that it is an ordinary row, which the person can change, remove and put in order. `default` of a `list` may be the rows a new installation starts with: `[{"name": "...", "value": "..."}]` (at most 30; a `|` in a text is replaced by a blank). Apps that do not know these keys ignore them: the list stays an ordinary list. **Typed columns:** a column may say `"type": "number"` (a number input; the service gets a number, an empty cell is `null`, `3,5` is stored as `3.5`), `"date"` (a date input; stored and given as `YYYY-MM-DD`) or `"select"` (a choice with `"options": [{"value": "pro", "label": "Professional"}]`, like a choice setting, up to 12; without options it is a text). A cell that does not fit its type is refused with a message and nothing is saved. Without `type` a column is a text, as before. **`value_options`** (at most 30, optional): the `value` cell of the row becomes a choice - `[{"value": "comfort_dynamic", "label": "Comfort / Dynamic", "l10n": {"de": {"label": "Komfort / Dynamisch"}}}]` (the value has no comma and at most 40 characters). The stored row stays `name | value | ...`, the service gets `value` as text, exactly as before; an app that does not know the key shows an ordinary text field. **Old values are kept.** A stored cell that does not fit its column any more (an old text in a `select` or in a `value_options` choice, an old text in a `date` or `number` column) is shown as it is, marked *old value* with a short note, and stays stored when the settings are saved unchanged; it is never emptied or dropped quietly. A **new** entry that does not fit is refused as before.

**`docs` and its translation.** `docs` (3000 characters) keeps its paragraphs: lines are tidied, at most one empty line in a row, line breaks stay and are shown. `l10n.<language>.docs` is the same text in another language and is shown instead of `docs` when the page has that language.

**Lengths of texts - longer ones are cut without a message in the app.** `label` 60 characters (the label of a tab 40), `help` 300 (in the fields of a page, `pages[].fields`: 200), all of them also in `l10n.<language>`; line breaks become spaces. `tools/check_plugin.py` warns about a text that would be cut - a help text that ends in the middle of a sentence has been cut.

Every field has `key` (lower case, `_`), `label` and an optional `help` text (shown under the field), `default` and `l10n` (translated `label` / `help`). `section`, `info` and `tab` need no `key`. At most 12 tabs; the number of fields has no limit of its own (the size of `plugin.json` bounds it).

**A box at the foot of a row** (from Car Assistant 0.9.2): a `value` field with `"box": true` is drawn below everything else of the row, under *Input* and *Output*, as a box with its `label` as the heading. A row with such a box and a channel (or an icon) folds like a row with a line `last`. Older versions show it as an ordinary line. With `"text": "my_plugin.custom.{id}"` the app fills the line itself the moment the page is drawn (`{id}` = the row's id; a row not saved yet shows none); with `"unless": "<field>"` it shows what that field of the row holds instead, when it holds something.

**One value per row:** an `interface` field of a row with `"single": true` does not offer the channels that take several values at once (`doors`, `windows`, `lights`, `tyre_pressure_bar`); the single doors, windows, lights and tyres stay. A choice saved before stays.

**Names from the channel:** an `items` setting with `"label_from_channel": true` names every row whose `id` is a channel of the Plugin API as the channel picker does, in the language of the app; the row's own `label` is only the fallback.

**Behind the raw data:** a `value` field with `"at": "raw"` shows only its value, behind the heading of the row's raw data after a middle dot (`Raw data · dashboard.odometer · 21.12. 15:58`; nothing while it is empty or `–`), instead of on a line of its own.

**The id under the name:** an `items` setting with `"show_id": true` also names the row's id in the line under each folding row (value first: `4.5 · outside_temp_c`, without *Connected* / *Disconnected*: the switch says that). An own row shows only its *Output* under the name. `"custom": {"icon": "tune"}` gives every own row that chip.

**Conditions in a row:** a field of a row of an `items` setting (`fields`, also of `custom`) may carry `"show_if": {"key": "channel", "equals": ""}` - the same tests as below (`equals`, `not`, `in`, `not_in`, `all` / `any`), but `key` names ANOTHER field of the SAME row (an empty field is the empty text, so a row without a channel - *Disconnected* - is `"equals": ""`). A field that is not shown is not checked and its value is thrown away on Save. Fields with a short text (`max_length` up to 16) stand in two columns.

**Rows without a channel:** a row whose field of the type `interface` is *Disconnected* takes nothing from the Plugin API, but it is not dead: the plugin sends the raw value for the row (`POST …/rows`, feature `rows-raw`, see [Plugin API](api.md#raw-values-of-your-rows)) or, as before, parks it as a free signal named exactly like the row id (`POST …/signals`); the administrator may write one conversion for it (the same Jinja field as for a channel, kept as `row.<id>` under *Raw data*) and the page shows *Input* and *Output* for it at all times - without a conversion the value comes through as it was sent. The unit of such a row is the text field `unit` that the package declares in the fields of its rows (for a row with a channel it is the unit of the channel). The plugin reads the result with `GET /api/v1/vehicles/<id>/rows` (see [Plugin API](api.md#read-back)). A signal like this is never passed on to Home Assistant (only the channels are), and it goes away with its row: when the administrator deletes an own row (or removes the plugin), the app deletes the signal and the conversion of that row; free signals that belong to no row are never touched.

**Own channels in the *Car data* widget of Home:** every free signal that holds a value can be ticked there, under the name of your plugin. Label, unit, icon and `decimals` come from a tile or page item that names it (`signal`). A row of your `items` settings with the same id gives its label (a row of the catalogue its icon, too) and, when it has no channel, its unit and conversion. Without any words it is named after the last part of its name (`my_plugin.dsi.gear` -> *Gear*). The selection writes the channel's address (without your plugin's prefix) small below the name, and the current value beside it. Who is not an administrator is offered only the signals a tile or page item names. **Every value is offered once, and nothing raw:** a name with a part `raw` (`my_plugin.obd.raw.1`, an answer as the device gave it) is never offered, nor the value parked under the id of a row that is connected to a channel. When a row sends its value under a name of its own, let a `value` line of the row hold that name (`my_plugin.obd.boost`): the widget then offers the row once, with its name and unit and the value sent there. A row whose expression fails is left out (the plugin's page says why).

**Conditions:** `"show_if": {"key": "mode", "equals": "custom"}` shows a field only while another setting has that value (for a switch: `"equals": true`). A hidden field is not checked and not demanded. Example:
```
{"key": "mode", "type": "radio", "label": "Mode", "options": [{"value": "auto", "label": "Automatic"}, {"value": "custom", "label": "Custom"}], "default": "auto"},
{"key": "address", "type": "url", "label": "Address", "required": true, "show_if": {"key": "mode", "equals": "custom"}}
```
More than one setting, and more than "is equal": a single test is `{"key": ..., <one of these>}` -

| Test | The field is shown while ... |
|---|---|
| `"equals": "x"` | the setting is exactly `x` (a switch: `true` / `false`) |
| `"not": "x"` | the setting is anything but `x` (an empty choice counts) |
| `"in": ["a", "b"]` | the setting is one of these values (up to 12) |
| `"not_in": ["a", "b"]` | the setting is none of them |
| `"has": "x"` | the box `x` of a `multiselect` is ticked |

Tests are put together with `{"any": [...]}` (one of them is enough) and `{"all": [...]}` (every one); a plain list means `all`. They nest (three levels, eight tests at most):
```
"show_if": {"any": [{"key": "advanced", "equals": true},
                    {"all": [{"key": "mode", "in": ["custom", "expert"]}, {"key": "features", "has": "map"}]}]}
```
A condition that cannot be used (a wrong key, an empty list, too many tests) is dropped: the setting is then simply always shown, and `tools/check_plugin.py` tells you. A test of a setting that does not exist counts as true, so a typo never hides a field. Packages that only use `equals` need no change.

**What a service gets** in `settings.json` (see below): numbers and sliders as numbers, switches as `true` / `false`, a `multiselect` as a list of the ticked values, a `list` as `[{"name": ..., "value": ...}]`, a catalogue (`items`) as an object (see above), everything else as text. In the connection file all values are text (a switch is `1` / `0`).

**Channels the person adds themselves?** The [Channel Builder](channel-builder.md) is the ready combination of the keys below, with a starter package - the recommended start for a clean connection.

**A catalogue of rows (`type: "items"`).** For a plugin that offers many things the person turns on one by one - readings, checks, queries - and each needs a few details of its own. The page draws **one window per row**: the name at the left, **No / Yes** at the right; the note and the fields of a row show up only while it says Yes. The app knows nothing about what a row means. It counts as **one** setting.

```json
{"key": "queries", "type": "items", "label": "Readings",
 "catalog": [
   {"id": "alpha", "label": "Alpha", "group": "First", "help": "What it is.", "default": true, "interface": "speed_kmh",
    "fields": [{"key": "address", "type": "text", "label": "Address", "required": true, "max_length": 40},
               {"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 100, "step": 0.1, "default": 1}],
    "l10n": {"de": {"label": "Eins", "group": "Erste", "help": "Was es ist."}}},
   {"id": "beta", "label": "Beta", "group": "Second", "fields": [{"key": "mode", "type": "select", "label": "Mode", "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}]}],
 "custom": {"label": "Own rows", "max_rows": 10, "fields": [{"key": "address", "type": "text", "label": "Address", "required": true}]}}
```

- **A row** (`catalog`, as many as wanted): `id` (`a-z`, digits, `_`, starts with a letter, at most 32 characters, each once), `label` (60 characters), `group` (40; rows with the same group stand together under a heading), `help` (200; shown only while the row says Yes), `fields` (at most 12, together with the shared ones), `l10n` (`label`, `help`, `group`), and optionally:
    - `values` - `{"<field key>": <default>}`: this row's defaults for its fields, also for the shared ones (below); a value that does not fit its field (too long, not a number, not a choice) is ignored and the field keeps its own default.
    - `default: true` - the row is **on from the start of a NEW install**; later changes are the person's, an update never switches a row on or off. (One exception, once, with the version of 2026-12-12: a plugin that was installed BEFORE this - its rows with `default: true` that nobody had decided went on; what was decided stayed.) A row whose interface another plugin of the car holds is not on.
    - `interface` - a field of the [Plugin API](api.md) (not `measured_at`): **Yes takes it for this plugin on this car, No gives it back** (like the menu of the interfaces below, `claims.py`). While another plugin of the car holds it the row is locked and says who holds it. Rows without `interface` are fine.
- **A field of a row**: `key` (`a-z`, digits, `_`, at most 24 characters; not `on` or `id`), `type` (`text`, `number`, `select`, `interface` or `value`), `label` (40), `placeholder`, `unit`, `min` / `max` / `step` (number), `options` (select, at most 16, as in a `select` setting) - a saved choice the package no longer offers is kept and shown as *old value* until another is picked, `max_length` (text: 80 by default, 200 at most), `width` (`"half"`: two such fields stand side by side in one line - a short text field of up to 16 characters is half wide on its own; optional, from 2026-12-20), `default` (an empty field takes it), `required` (checked **only while the row says Yes**), `l10n`. The fields show only while the row says Yes.
    - **`interface` in a row of the catalogue** - the person picks which field of the [Plugin API](api.md) this row fills, as in an own row (below); Yes takes the pick for this plugin on this car. It may carry a **wish**: `default` on the field, or per row through `values` (one shared field, `"values": {"target": "odometer_km"}`). The wish is preselected **while that field is free** (also for a row that was on before and has nothing picked yet - it is taken with the next Save); held by another plugin or wished by a row above, the row starts *Disconnected*. A person who chooses *Disconnected* keeps it. Not `measured_at`; an app that does not know the wish ignores it.
    - **`value` - a line to read, no input.** `label` (may be empty) and a text: the fixed `default` (200 characters, `l10n` may translate `label` and `default`) until the service writes its own for this row, `<setting>.<row id>.<field>` through `PUT plugin-settings` (below). The line stands where the field stands in the list `fields`, so it can sit below the inputs - for example *Today: from the car* and under it *Last value received: 12.5 V*. Saving the page keeps what the service wrote; a row that says No shows no line and carries none.
- **`fields` on the setting itself** (optional): fields that EVERY row of the catalogue has, declared once - they stand before the row's own `fields`; shared and own fields together are at most 12 per row (10 until 2026-12-20) (a key twice counts once, the shared one wins). Saves repeating the same fields in every row of a big catalogue (a package may be up to 90 000 bytes).
- **`custom`** (optional): the person may add rows of their own - `label`, `max_rows` (optional; without it as many as are needed) and `fields` (the same kind of fields). An own row has a name of its own (`a-z`, digits and `_`, each once; the app turns what is typed into such a name: capitals become small letters, umlauts are written out, every other sign becomes `_`; a name that is already valid stays as typed). The name itself is kept as typed in `label` of the row (when it differs from the id); the id is set with the first Save and stays when the name is changed later. With `"name": false` in `custom` the person does not name them: the page draws no name field and the app gives every new own row the id `row_1`, `row_2`, ... itself (the next number above the highest one in use; a row keeps its id for good). **Every own channel needs a name:** where the person can name a row (the name field, or your text field `label`), a row that is set to no official channel is only saved with a name. With `"name": false` and no text field `label` there is nowhere to type one, so such rows are saved under their id (`row_1`) - `tools/check_plugin.py` reports that: add the field. In `custom`, a text field with the key `label` is the name of the row: it stands in the head of the row, after a chip that shows the icon of the channel picked. A text field of a row with `"hex": true` carries a small decimal / hex converter. A field of a row may carry `help` (translatable): it opens behind a `?`. A text field may carry `search`: up to 300 known values `{value, label, hint?, l10n?}`; a button in the field opens a window with a search line, a tap writes the value into the field (typing stays possible).
    - A field of an own row may have the `type` `interface`: the person picks which field of the [Plugin API](api.md) this row fills. The app lists every one; one another plugin of the car holds is greyed out and says who holds it, the empty choice (*Disconnected*) takes nothing, any other (*Connected*) takes it for this plugin on this car and is saved as the name of the field (for example `range_km`). A value that has to be converted needs no field of yours: the page draws a *Conversion* field (one Jinja expression) for who may manage the plugin, and the **app** applies it ([Convert values](conversion.md)). In a row with a channel the lightning-bolt button beside the conversion sends the result of the saved conversion for the last raw value to the channel at once. The conversion is inside a row that folds, which takes a `value` field with the key `last` (or a `box`) in the fields of the row - see the [Channel Builder](channel-builder.md).
    - **`once`** (optional, on a `text`, `number` or `select` field of a row; from 0.9.8): written once, then fixed - as soon as a value is saved the page shows it read-only and a later save keeps it, whatever it sends. A row that is switched off or removed starts over, and when an update of the package no longer allows the saved value (a choice dropped, a range narrowed) it can be set again. Not on heading fields. For a name that must not be changed afterwards, `"once": true` on the text field `label`. An older app ignores the key.
    - **One channel, one row:** a channel picked in one list of rows of a plugin shows as taken ("Occupied") in its other lists and cannot be picked there a second time. What was saved like that before stays as it is. A channel that **another** plugin has been sending lately (30 days) says so beside it (*Also filled by ...*) and can still be picked.
    - **`headers`** (optional, next to `custom`; feature `items-headers`): a second button that adds a **heading** between the own rows - `label` (the button's text), `fields` (text fields only; without them one field `title`). A heading is stored in `_custom` like an own row but with `"kind": "header"` and an id the app gives (`head_1`, `head_2`, ...): `{"id": "head_1", "kind": "header", "title": "Engine"}`. A service skips the entries with `kind == "header"` (they are no rows). Rows and headings count **together** against `max_rows` (from Car Assistant 0.9.2 there is no upper limit; older apps cut at 60 and count a larger number as 20 - a package that needs more says `min_app` `0.9.2`). With `"sortable": true` every own entry has a handle; the order of `_custom` is the order the person made (the catalogue keeps `_order`). With `headers` the two buttons stand side by side (two columns on a phone).
    - **`include`** (optional, next to `custom`; feature `items-include`; from 0.9.8): `"include": "<key of another items setting>"` draws the rows of that other setting **in this list**, so the person can move them between the own rows and headings. They keep their switch and fields, carry a small lock and cannot be removed. **Nothing changes for your service:** both settings are stored under their own keys with their own shape; only `_order` of the including setting remembers where the person moved the rows - the ids of its own entries and, as `@<row id>`, the rows of the other one (`["head_1", "my_row", "@alpha"]`). It stays `[]` until something is moved, and a service that only reads rows and `_custom` needs no change. The key works when the including setting has `custom` and `"sortable": true` and no `catalog`, the other one has a `catalog` without `group` and neither `custom` nor `sortable`, both stand on the same tab, and neither of them (nor a heading above them) has `show_if`; otherwise the two lists are drawn on their own, as an older app does. The included setting has no place of its own on the page: a `section` or `group` that held only it is left out, so give the section above the including list a title that fits both. A set-up step that shows only one of the two draws it alone.
- **What is saved and what a service gets** is ONE setting, an object (`settings.json`, and `GET /api/v1/vehicles/{id}/plugin-settings`): a row that says No carries only `{"on": false}`, a row that was never decided is missing, own rows are listed in `_custom`, numbers are numbers:

```json
{"alpha": {"on": true, "address": "22F40D", "factor": 1.5}, "beta": {"on": false}, "_custom": [{"id": "my_row", "address": "ABC"}]}
```

- Saving is refused (and the fields to fix are marked) when a row that says **Yes** lacks a required field or has a number outside `min` / `max` or a choice that does not exist; rows that say No are never checked.
- An older Car Assistant that does not know the type draws a plain text field: give the package a `min_app` (see *The package*) - and one that is not older than the first release with `value` lines and `custom.name: false`, when you use them (the changelog says which). `tools/check_plugin.py` tells what of the catalogue was dropped.

## Connection file

On the settings page of a plugin with a connection file there are two ways to get the file: **New token** (makes a new token and gives the file) and **I already have the token** (type the token you got before; the app compares it with the fingerprint it keeps and, when it matches, gives the file again with that token - no new token, the device keeps working). The token is never logged; only an administrator may do this, and five wrong tries in 15 minutes stop further guessing.

A device in the car often needs a small file with the address, the vehicle and the token. The manifest can describe it, and Car Assistant offers it for download **when the token is shown** (set-up or *New token*), and later again because the app keeps the token encrypted (for an older token that was not kept, you type it: *I already have the token*):

```json
"connection_file": { "name": "link.cfg", "template": "server={server}\nvehicle={vehicle}\ntoken={token}\ninterval={interval}\n" }
```
`{token}`, `{vehicle}` (the id used in `/api/v1/vehicles/<id>`), `{url}` (the external address, if one is set) and every setting of the plugin by its `key`. A line whose value is empty is left out, so an optional setting never writes `key=`. Fill in the settings first: they go into the file. The file name may contain letters, digits, `.`, `_`, `-`; the template is at most 2000 characters. Nothing is executed or stored.

`{vin}` is the VIN typed into the vehicle data of the car (a setting of the same name loses against it); a line without a value is left out. A **service** finds the same two values in `settings.json` as fixed keys: `external_url` (the external address, or `""`) and `vehicle_vin` (or `""`), read when the service starts - so the plugin never has to ask for them again.

### Remembering the token

Always on: the token of every plugin is also kept **encrypted** (the key lies in `secret.key` in the data folder; a plugin with a service gets its copy at its next start), and the guide offers *Use the saved token* instead of asking again. It is shown only to an administrator - in that guide and on the tab *General* of the settings page - never in a log. A backup carries the kept token only when it was made with a passphrase ([backups](backup.md)), so it works after a restore on another system.

### Set-up guide (`setup`)

**Its name (optional):** `"setup": {"title": "Install & uninstall on the car", "l10n": {"de": {"title": "Am Auto installieren & deinstallieren"}}}` names the guide for its button on the tile, the card on the settings page and the heading of the guide. Without `title` the app's own word stays: *Set up* in all three places (the same word on the button, the card and the heading), which is also the recommendation: `"title": "Set up"` and `l10n.de.title` *Einrichten*. At most 60 characters.

A plugin with a connection file can bring a guide that Car Assistant shows in **three fixed steps** (on its card under *More*: *Set up*; it can be gone through again at any time):

```json
"setup": {
  "requires": ["external_https", "vehicle_vin"],
  "steps": [
    {"id": "token", "text": "Short text above the token."},
    {"id": "files", "bundles": ["install.zip", "uninstall.zip"], "text": "1. Put the card in ...\n2. Unpack the ZIP into the main folder\n3. Put the file into [the folder](https://example.com/notes)",
     "l10n": {"de": {"text": "1. Karte einlegen ...\n2. ZIP in den Hauptordner entpacken"}}}
  ]
}
```

**Choosing the settings of the guide (optional).** A step may list the settings it shows: `{"id": "token", "settings": ["server", "interval"]}`. As soon as **any** step lists settings, the guide shows **only** the listed ones (in the order of `settings`; `advanced` ones stay folded) and every other setting keeps its stored or default value when the person presses *Next* - a switch that is not in the page is not switched off. The other settings stay on the normal settings page. Unknown keys are ignored. Without `settings` in any step nothing changes: the guide shows all settings, as before.

1. **Check.** The guide shows the external address (saved under *Settings -> System*, `https://`) and the VIN (typed into the vehicle data) read-only, with a link to where they are set. *Next* stays shut until everything listed in `requires` (`external_https`, `vehicle_vin`) is there.
2. **Token and settings.** The token: *Make a new token* or - when the app has none yet - *Use an existing token* (a token that is already in the file on the device: it must look like a Car Assistant token, may not be in use elsewhere, and is stored only as a fingerprint); when one exists, the mark of the stored token and *Keep using the existing token* (type it; it is compared with the stored fingerprint, never stored). Below, the plugin's settings; those with `"advanced": true` are folded under *Advanced settings*. *Next* saves the settings.
3. **Files and instructions.** The connection file (named in `connection_file`) for the token of step 2 - for a token kept from before the guide asks for it once more - and the `bundles` named in the step `files` (while the package is approved), then the instructions (`text` of the step `files`). *Finish* ends it.

A step brings an optional `text` (up to 3000 characters; the steps `check`, `token` and `files` are the ones the guide knows) and `l10n` per step (`title`, `text`). The text is plain text with `1. ` / `- ` lists, `**bold**` and `[label](https://...)` links (https only); everything else is shown as typed. The `note` of a bundle says what it does (for example that it saves the old state first).

**Beginner-friendly steps 2 and 3.** Step 2 shows three boxes with a choice on top (exactly one is chosen): *Use the saved token* (only when the app holds a decryptable saved copy; preselected), *Make a new token* (left; the old one becomes invalid; asked again at *Next* when one exists) and *Keep using the existing token* (right; type the one in the file on the device - Car Assistant does not have to know it beforehand, only its fingerprint is kept). *Next* does the chosen action and goes to step 3. With `"settings": []` on the step the settings block (heading and hint) is left out completely. Step 3 shows the plugin's `bundles` as equal boxes (name, `note`, size, one download button); the single connection-file download appears only when the plugin has **no** bundle with `connection_file_to`, because that file is already inside the bundle.

### Freedom for the plugin: its own steps, settings and values
Everything below is **optional** and only an addition; the security stays with the app (address and VIN check, the token, the connection file, packages, the administrator's approval).

- **Steps with a page.** A step of `setup.steps` may carry `"page": "<id of a frame page of the package>"` (and a `title`, `text`): after the three fixed steps the guide shows it as a further step with a button that opens that page of the plugin's own service, and *Next* / *Back* around it. Only a `kind: "frame"` page of the same package can be named (the same safeguards as for every frame page); an unknown id is dropped.
- **An output box** (from Car Assistant 0.9.2). `{"type": "textarea", "readonly": true, "rows": 18, "max_length": 60000, "key": "..."}` is a box of fixed-width text that scrolls in itself (rows 2 to 30, up to 60,000 characters). Only the service writes it (`PUT …/plugin-settings`, like a `value`); saving the form never changes it. Put a `section` before it on a tab with `"cards": true` to give it a window of its own. Older versions show an ordinary text box of 1,000 characters, so set `min_app`.
- **Raw data.** The settings page of a plugin has a folding window *Raw data* with what arrived last, field by field, and a conversion per field. A channel that a row of the settings holds is left out (the row shows it), and so is everything of a package with `bridge`. `"raw_data": false` in `plugin.json` hides the window. A field with a conversion of its own always stays visible.
- **Own settings page.** `"settings_page": "<id of a frame page>"` names a page of the service as the plugin's settings page: the settings page of the plugin gets a main button to it. The field list stays as the fallback.
- **Field type `value`.** `{"key": "status", "label": "Status", "type": "value"}` shows a value that the person cannot edit, only the plugin's service sets (for example *Running until 14:20*). Two optional looks: `"format": "datetime"` (or `"date"`) writes a time the service stored as ISO text (`2026-11-22T10:20:00+00:00`, UTC when it has no zone) in the system's time zone and writing; `"state": {"ok": ["connected"], "warn": ["waiting"], "bad": ["error", "lost"]}` puts a green, amber or red dot in front of exactly these texts (up to 8 per level; the text itself still says the same). **On the settings page** the status lines that follow one another (no other setting or heading between them) stand together in ONE list - the name on the left, the value on the right; two columns where there is room, one under the other on a phone. A `help` text is folded away: a tap on the line opens it (a status line carries no info symbol), so a tab of many lines stays calm.
- **The service changes its own settings.** A setting marked `"service_writable": true` (not for lists and multiple choice) and every `value` field may be changed by the service itself:
    - `GET /api/v1/vehicles/<id>/plugin-settings` with the plugin's token -> `{"ok": true, "settings": {...typed...}, "writable": [...]}`. A password is never readable (`"***"` when set).
    - `PUT /api/v1/vehicles/<id>/plugin-settings` with `{"values": {"mode": "eco", "interval": 30, "status": "Running until 14:20"}}` -> `{"ok": true, "changed": [...]}`. Only writable keys (`403 not_writable` otherwise), checked like the form (`422 invalid_value` with the keys that are wrong - nothing is stored then; numbers are held to their bounds), at most 30 calls a minute (`429`).
    - **A line of a row of an `items` setting** is written as `<setting>.<row id>.<field>`, for example `{"values": {"queries.alpha.last": "12.5 V"}}` (a text or a number, 200 characters; empty or `null` takes the fixed text back). Own rows are written by their id (`queries.row_1.last`). A row that says No, or an own row the person took away meanwhile, is ignored and not listed in `changed` (so one request may carry many rows); a row of the catalogue without such a line, or a field that is no `value`, is `403 not_writable`. `GET plugin-settings` lists the concrete keys in `writable`.
    - **The list of writable keys belongs to what the administrator approved when installing:** an update keeps that approval. A change is noted in the plugin's log (the names of the keys, never the values).
- `GET /api/v1` lists `features` (`measured_at`, `plugin-settings`) so a plugin can check before it uses them.

### The set-up flow (`setup.flow`)
The three fixed steps above suit a plugin with a token and a connection file. A plugin that has to **log in somewhere, ask for details, check them and hand out something at the end** (a ZIP, say) needs more freedom - and gets it with a **flow**: *you* decide the steps, their order and their texts. A package without `flow` keeps the three fixed steps exactly as before; with a `flow` the flow takes their place (`steps` may stay for older apps).

```json
"setup": { "title": "Connect the account", "flow": [
  { "id": "intro",  "type": "text", "title": "Welcome", "text": "Log in with the account you use in the car app." },
  { "id": "login",  "type": "check", "action": "/priv/login", "settings": ["user", "password"], "label": "Check the login",
    "l10n": { "de": { "label": "Anmeldung prüfen" } } },
  { "id": "needs",  "type": "requirements", "requires": ["external_https"], "filled": ["user"] },
  { "id": "pack",   "type": "download", "action": "/priv/zip", "label": "Create the install ZIP" },
  { "id": "docs",   "type": "page", "page": "docs" }
] }
```
Every step has `id` (`a-z0-9_`), `type`, `title` (80 characters; without it the app names the type), `text` (3000; paragraphs, lists, `**bold**`, https links) and `l10n` (`title`, `text`, `label` per language); up to **12 steps**. The page shows numbered steps with *Back* and *Next*; the last step ends with *Finish* and the plugin then counts as **set up** (the *Set up* button of its tile goes away). A step that does not fit its type is dropped when the package is read.

| `type` | What the person sees / what happens | Fields |
|---|---|---|
| `text` | only the text | - |
| `requirements` | a list of what must be there; **nothing behind this step opens until everything is met** | `requires` (`external_https`, `vehicle_vin`: checked by the app), `filled` (settings that need a value) |
| `form` | the listed settings as fields (a user name and a password are just settings of the type `text` / `password`); *Next* saves them | `settings` |
| `check` | the fields (optional), then the main button: **the app asks the plugin's service** to check them | `action`, `settings`, `label`, `inputs` |
| `token` | *Make a new token* (the old one becomes invalid) - the token is **one option, not a must** | - |
| `files` | the plugin's `bundles` and its connection file, as step 3 of the fixed guide | `bundles`, `connection_file` |
| `page` | a button that opens a `kind: "frame"` page of the plugin (freely designed: documentation, a wizard of its own ...) | `page` |
| `oauth` | **log in with an account** at a provider (OAuth 2.0): the app does the whole dance and keeps the tokens | `oauth`, `label` |
| `download` | the main button: **the service makes a file** (a ZIP made for exactly this person's input) and the person downloads it | `action`, `settings`, `label` |

**`check`** - `POST <action>` (a route of the plugin's own service that is **not** public, the same rule as for `capabilities`) with `{"vehicle": 3, "step": "login", "language": "en", "values": {"user": "max", "password": "..."}, "settings": {...all settings, with what was just typed...}}` and the identity headers. The service answers within 10 seconds: **2xx** (or `{"ok": true}`) = fine, anything else or `{"ok": false, "message": "Wrong password."}` = the person stays on the step and reads `message` (200 characters at most). **Nothing the person typed is stored when the check fails.** On success the typed settings are stored (passwords sealed), and the answer may carry `"settings": {"status": "Connected", "token": "..."}`: the keys the service may write itself (`service_writable` / `value`, see above) are stored - a refused key counts as a failed check. `message` of a success is shown on the next step ("Logged in as Max.").

**`oauth` - logging in with an account.** For a provider that logs people in with OAuth 2.0 (authorization code, with PKCE): the person logs in at the provider's own page, **Car Assistant does everything else** - it keeps the tokens (sealed on the server), exchanges the code, renews the access token before it ends and hands your service the current one. Your service never sees a password, a code or a refresh token.
```json
{ "id": "connect", "type": "oauth", "title": "Log in with your account", "label": "Log in at Example",
  "oauth": {
    "authorize_url": "https://login.example.com/oauth/authorize",
    "token_url": "https://login.example.com/oauth/token",
    "scopes": ["offline_access", "vehicle:read"],
    "client_id_setting": "client_id", "client_secret_setting": "client_secret",
    "redirect": "paste", "redirect_uri": "https://localhost/callback" } }
```
| `oauth` key | Meaning |
|---|---|
| `authorize_url`, `token_url` | the provider's addresses: **https**, a host name (no IP number, no `localhost`, no log-in inside), at most 300 characters. The app talks to `token_url` itself - to nothing else |
| `client_id` **or** `client_id_setting` | the id of the app at the provider: fixed, or the key of a `text` setting the person fills in (people register their own app at the provider) |
| `client_secret_setting` | optional: the key of a `password` setting that holds the client secret |
| `client_auth` | `post` (default: in the body) or `basic` (HTTP Basic) |
| `scopes` | up to 20 scope words |
| `pkce` | `true` (default): the request carries a PKCE challenge (S256) |
| `grant` | `code` (default: the browser comes back) or `device` (the person types a code at the provider: `device_url` instead of `authorize_url`) |
| `redirect` | `paste` (default) or `app` - how the browser comes back, see below |
| `redirect_uri` | with `paste`: the address the provider sends the person to (it must be registered at the provider); https, or on `localhost` |
| `extra` | up to 5 more parameters for the login address (`{"audience": "car"}`); the ones the app sets itself cannot be overridden |

What the person does: *Log in at Example* begins the login; the page then shows a link that opens the provider's login **in a new tab** (a login page cannot live inside the frame of Home Assistant). With `redirect: "paste"` the browser ends on `redirect_uri` (usually an error page): the person copies the **whole address** from the address bar and pastes it into the field - *Finish the login* does the rest. With `redirect: "app"` the provider sends the browser to `<https address of the app>/oauth/callback` (register exactly that at the provider; the step shows it): the new tab says *Logged in*, and the first page goes on by itself. That needs the https address under *Settings → System*; add a `requirements` step with `external_https` before it. The step is **not passed** until there is a login; a login that has expired shows *Log in again* on the step and on the tile of the plugin.

What your service does:
```python
api = ca.Api()  # the helper library: docs/examples/sdk
cars = ca.Http().get("https://api.example.com/cars", headers=api.bearer()).json()
```
`GET /api/v1/vehicles/<id>/connection` (``api.connection()`` in the library) answers `{"ok": true, "access_token": "...", "token_type": "Bearer", "scope": "...", "expires_at": "...", "expires_in": 3412}` - the app renews the token first when it ends within a minute, so ask whenever you need it. `?renew=1` says the provider refused the token you had (at most every 30 seconds). Errors: `404 not_connected` (nobody has logged in), `409 login_required` (the person has to log in again - wait, do not insist), `502 provider_unreachable` (try again later), `404 no_step` / `422 no_step` (the plugin has no such step; `?step=<id>` names one when there are several).

**A provider without an address to come back to: `"grant": "device"`.** Some providers (televisions, cars, command-line tools) log in with a **code the person types at the provider on another screen** (RFC 8628, "device code"). Give `device_url` and `token_url` instead of `authorize_url`; no `redirect` and no `redirect_uri` are needed, and it works behind Home Assistant without an https address. The page shows the code and a link to the provider's page (the one the provider names, plain https); it asks the provider **once** whenever it is loaded and the provider's pause is over (`interval`, longer after `slow_down`) and goes on by itself when the code was typed. If the person says no, or the code runs out (the provider says how long it counts, at most 30 minutes), the login is over and the step offers a new one. After the login everything is as with the other grant: the tokens are kept and renewed by the app and the plugin asks for them.

**Several cars, one account.** Cars of the same account need one login, not one each: on the step of the second car the page offers *Use the login of <first car>* - only a login of the same plugin, the same step and the same app at the provider (the same client id and token address), and only one that is still good. Both installs then use ONE connection: the tokens are renewed once, an expired login shows on both. Settings, data and the plugin token stay per car. *Stop using the shared login* lets go of it (the other car keeps it). A backup brings a shared login back as separate logins.

How it is kept safe: the login request carries a random `state` that is good for ten minutes and once, and belongs to one install and one step - the page at `/oauth/callback` and the pasted address both need it; the PKCE verifier is sealed with it; the token request goes only to `token_url`, only over https, only to a public address, never follows a redirect, takes at most 64 kB and 15 seconds; tokens are sealed on the server, appear in no log and no backup without a passphrase (with one they travel in the sealed block, see [backup.md](backup.md)), and the refresh token never leaves the app. **Installing a package that logs in means trusting it with that login:** the step and the package page name the two hosts - the one the person logs in at and the one the tokens are exchanged with.

**One-time inputs and questions (`inputs`, `ask`).** Some logins need something that is not a setting: a code from an SMS, an e-mail or an authenticator app. A `check` step may list `inputs` - fields for THIS check only:
```json
{ "id": "login", "type": "check", "action": "/priv/login", "settings": ["user", "password"],
  "inputs": [ { "key": "code", "label": "Code from the SMS", "type": "text", "required": true, "ask": true } ] }
```
An input is typed like a setting (`text`, `password`, `number`, `email`, `url`; `label`, `help`, `placeholder`, `required`, `l10n`; up to 6 per step; its key is never the key of a setting) and goes to the service **inside `values` of the check** - and **nowhere else**: it is never stored, never written to `settings.json`, never in a backup or a log, and it is not in the `settings` of the request. With `"ask": true` the field is **not on the page** until the service asks for it: it answers the first check with `{"ok": false, "ask": ["code"], "message": "A code was sent by SMS."}` - the step comes back (this is a question, not an error) with the field `code` and the message, and the person types the code and presses the main button again. The second request carries `user`, `password` and `code`; the service keeps whatever it needs between the two calls (a challenge number: `State` of the [helper library](start-here.md) is made for that). The passwords typed on the step are kept **in the memory of the app** for ten minutes meanwhile, so that only the code has to be typed; nothing of it is written down. `ask` may name only inputs of this step that have `"ask": true`; anything else in it is ignored. Wrong code: answer `{"ok": false, "message": "Wrong code."}` - the field stays.

**`download`** - the same request; the service answers with the **file**: at most **8 MB**, 30 seconds; `Content-Type` `application/zip`, `application/octet-stream`, `text/plain`, `text/csv` or `application/json` (anything else is handed out as `application/octet-stream` - never as a page), a name in `Content-Disposition` (cleaned to letters, digits, `.`, `_`, `-`). An error answer (`{"ok": false, "message": "..."}`) is shown on the step. Because the service builds the file, it can contain anything the person typed - and the token the service itself holds. The app stores nothing of it.

Both types need a **running, approved** service; the step says so when it is not. A password typed in a step is only ever sent to the plugin's own service (which reads the same settings anyway). The token of a `token` step travels from step to step inside the page only (never stored), exactly as in the fixed guide.

## Plugins with a service
Some plugins need a program of their own, for example to serve pages or data to a device in the car. They can bring one as a **service**. It runs **inside this add-on** (never in a second container): you install the plugin and that is all.

**This is foreign code.** Only approve a service from a source you trust, and read what it does first. The app protects you as far as it can:

- It must come from a **source**, never from an uploaded file. The index of the source names the **sha256** of `package.zip`; a file that does not match is not unpacked.
- A package is **readable**: only text files (`.py`, `.json`, `.md`, ...) and plain images. No binaries, no compiled code, no links. The folder lies open on GitHub; the approval page lists every file.
- Nothing runs before an **administrator approves** it on a page that shows the source, the checksum, the program, the Python packages it needs, the addresses it answers and the settings it receives. A package you allowed when installing it stays allowed when **you press *Update***: the new description is approved with that click (the page still shows it). Nothing is updated on its own, and a package you never approved stays unapproved after an update. Taking the approval back stops it.
- It runs as **its own process** in **its own virtual environment**, as **its own unprivileged user** (when the add-on runs as root), with limits for memory (768 MB), open files and processes. It may write only to its own folder `/data/plugins/<id>/<car>/`.
- Its environment holds only what is listed below - **never** the Home Assistant (Supervisor) token and never the database. The database and all other data of the app are closed to it.
- It reaches the app only through the normal [Plugin API](api.md) with a token of its own.
- Its output is kept only while **debug** is on for this plugin (*Write debug logs*; the lines are on the plugin's *Logs* page).
- The switch on the plugin's tile starts and stops it; a crash restarts it with a growing pause (5 s ... 2 min). Removing the plugin stops it and deletes its data folder, its environment and - when no other car uses the package - its code.

The python packages it needs (`requirements`) are installed **once, when you approve**, from the Python package index (the only time this goes online; only ready-made wheels, nothing is built). A package may not carry its own wheels or binaries.

### The package
In the source: the **readable folder** `plugins/<id>/` with `plugin.json` and the service files, plus a `package.zip` built from it, and the `sha256` of that zip in `plugins/index.json`:
```
plugins/echo-service/plugin.json
plugins/echo-service/service/main.py
plugins/echo-service/package.zip      <- built by tools/build_plugin_package.py
plugins/index.json                    <- {"packages": [{"id": "echo-service", ..., "sha256": "..."}]}
```
`tools/build_plugin_package.py <source folder> <id>` builds the zip the same way every time and writes the checksum into the index. A working example is in [`docs/examples/echo-service/`](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/echo-service).

`plugin.json` gets an optional `service`:
```
"service": {
  "entry": "service/main.py",
  "python": ">=3.9",
  "requirements": ["fastapi", "uvicorn"],
  "routes": [{"prefix": "/svc/", "public": true}],
  "env": {"GREETING": "{greeting}"}
}
```

- `files` - optional, `"read"` = the service may **read** the files of its package (`CA_FILES_DIR`, see *Files* above); anything else refuses the package.
- `token` - optional, `false` = this service has **no token** and no Plugin API (see *A service without a token* below); `true` is the default and may be left out. Anything but a yes / no refuses the package.
- `entry` - the program (a `.py` file of the package). `python` - the lowest Python version (`>=3.x`). `requirements` - names with optional versions, at most 30; no links, no options.
- `routes` - addresses the service answers on **this app's address** (`https://<your address>/svc/...`). `public: true` = reachable **without a login** (the car sends none); `false` = only from Home Assistant. A prefix starts and ends with `/`, may not cover a page of the app (`/api/`, `/v/`, `/static/`, ...) and may not overlap another plugin's prefix. The check is made again whenever the service starts: a page that a later version of the app takes is never shadowed by a service - the app wins, and the route is simply not handed on. The app passes the request on **unchanged** (method, query, headers, body - also an empty one without a length and `multipart/*` - and the answer's status and content type), except cookies and authorization, which never cross. Limits: 8 MB request, 16 MB answer, 30 s.
- `routes[].token_header` - optional, only on a `public: true` route: a header name (`X-My-Token`, letters, digits and `-`; not `Authorization`, `Cookie`, `Content-*`, `X-CA-*` and the like). The app then checks that header against the **token of the plugin** *before* the service sees anything and answers `401` itself when it is missing or wrong (compared by fingerprint, in constant time; a plugin without a token passes nothing). The check uses only the fingerprint of the token; the service still receives the header unchanged and may check it again. Only the header you name counts (not `Authorization`: that one never crosses). The approval page shows *only with the plugin's token in the header X-My-Token* next to the route. A manifest with a `token_header` that cannot be used (a non-public route, a forbidden or malformed name) is refused when it is read - a hardening that is dropped silently would leave the route open. Older versions of the app ignore the key, so keep your own check in the service as well. Use it for the requests of a car, which has no login and cannot send `Authorization`. A plugin may declare several public routes, some with and some without `token_header` (for example `/webradio/` with it and `/webradio-open/` or a health route without it); where prefixes lie inside each other, the longest one decides. The app notes refused requests in the plugin's log as one warning a minute, with the number of refusals since the last line (nothing about the sender, no value); with debug on, each one is in the traffic view too. It adds no pause for repeated failures: the token has 256 bits, so guessing it is hopeless.
- `downloads` (a key of `plugin.json`, not of `service`) - files the service offers: `[{"label": "Data package", "path": "/svc/pack.zip", "note": "..."}]`, at most 10; the path must lie under one of the routes. `place` is `tile` (default: a button on the plugin's tile under *Manage*, only while the plugin runs; keep it to one or two - the log of the car, for example) or `settings` (a button in the card *Files for the car* of the tab *General* of the settings page). `icon` (optional, one of the app's symbols from [icons.md](icons.md)) is the symbol of the button - on the tile, where only symbols stand, it tells two downloads apart; without it, or with an unknown name, it is the arrow down. `when` (see *Conditions*) says when the button shows. `l10n` brings `label` and `note` in other languages (`{"de": {"label": "Datenpaket"}}`); a missing translation shows the original. Connection file, files and bundles are handed out by the set-up guide and the card *Files for the car*; the service serves the file (binary, `Content-Disposition` passes through, at most 16 MB). A public route is open to anyone, a non-public one only from Home Assistant or for a signed-in person.
- `connects` - optional: the hosts the service says it talks to (`api.example.com`, `*.cloud.example.org`, at most 10), shown on the approval page. It is a statement for the person who approves; the app does not block other addresses. A change needs a new approval.
- `env` - additional environment variables; `{key}` becomes the value of that plugin setting. Names starting with `CA_`, `PYTHON`, `LD_` and a few system names are not allowed.

### Watching what happens
Two things show on the *Logs* page of each plugin (the button *Logs* on its tile):

- **What the add-on does with the service** (install, pip errors, start, stop, crash with the exit code and the pause before the next start, approval) - always, whether or not debug is on. After a crash the last output lines are added while debug is on.
- **Traffic** (since 0.8.21): everything the plugin SENDS to the Plugin API, always, with the **values** and uncut (a field called token, password or key shows `***`, a VIN its last four characters); a block *Current state* above it shows the last value of every name. While debug is on, every other call of the plugin and every request from outside on a route of its service is noted too, with time, status, address, size and duration. Its output and your own `print` lines are kept as log lines while debug is on.

### Logs and the debug button of a plugin
Every plugin tile under *Manage* (also a stopped one, and the tile of an integration with a service) has a button **Logs**. It leads to the plugin's tab on the page *Log data* (`/v/<car>/log/<plugin>`), which starts with the card **Log settings**:

- **The tab** (`/v/<car>/log/<plugin>`) shows only ITS log lines - *All* or only *Problems* (warnings and errors, with their number) -, what the add-on did with its service, and the traffic (folded), with *Clear* and *Download as text* (`logs.txt`, the last 1000 lines, to read offline or to send along with a bug report). This is the place to look first when something does not work.
- **Addresses:** a plugin lives under `/v/<car>/plugins/<id>/…` and an integration under `/v/<car>/integrations/<id>/…`, with the package id as `<id>` (for example `/v/<car>/plugins/home-assistant/settings`; the number still works and leads on; an `id` of only digits keeps the number; one of `add`, `connections`, `sources`, `traffic`, `upload`, `files`, `new` is refused, because those are pages of their own) (settings, info, logs, guide, token, …); the lists of entries as pages of their own (`/v/<car>/fuel`, `/v/<car>/service`, `/v/<car>/maintenance`, `/v/<car>/trips`, …; the cost page is `/v/<car>/costs`, the vehicle passport `/v/<car>/vehicle`) and the pages of a package under `/v/<car>/pages/<package>/<page>`. Older addresses (the other word for the kind, `/e/…`, `/records/…`, `/m/…`, `/tasks`, `/report`, `/edit`) still work: they are sent on to the right one and keep the query and a form.
- **Drawn pages for a plugin, too** (since 0.8.22): a plugin may describe the same `pages` as an integration - `display` (rings, bars, numbers), `table`, `chart`, `text`, lists of entries - and the app draws them in the same design, in the same menu. What only an integration has (`import`, `emergency`) stays with it. A page of kind `frame` still shows only while the service runs. See [Integrations](integrations.md) for every page kind.
- **A switch that asks before it goes off** (since 0.8.22): a setting of type `bool` may carry `confirm_off` (a question up to 160 characters, `l10n` translates it). Turning the switch off opens the app's confirm window first; *No* leaves it on. Use it for what cannot be undone, such as "Delete the history?".
- **Log settings** (top of the tab): *Write debug logs* switches more detail on **for this plugin only**, for **1, 3 or 7 days** counted from the moment you switch it on: while it is on, the plugin is told (`control.debug` is `true`, so it sends its log lines), its calls are noted in the traffic view and the output of its service is kept. When the time has run out the switch goes off by itself; choosing another time starts it again; removing or installing the plugin again also switches it off.

Logs are kept for 7 days and at most a fixed number of lines per plugin - **every plugin has its own log**: its lines, its watched calls and what it used belong to it alone, are cut down for it alone and never push out those of another plugin; older lines are removed by themselves. Removing a plugin deletes its lines, its calls and its connection-map history - and nothing of any other plugin.

### What the service gets
**Token:** a plugin with a service and **no** `connection_file` gets a token of its own from the add-on (`CA_API_TOKEN`). A plugin with a service **and** a `connection_file` has **one** token: it is shown on setup (for the file the car needs; *I already have the token* and *New token* work as for any plugin) and the same token is given to the service - a new token reaches the service by itself and restarts it.

Environment variables: `CA_PORT` (listen on `127.0.0.1:<port>`), `CA_API_URL` and `CA_API_TOKEN` (Plugin API and a token of its own), `CA_VEHICLE_ID`, `CA_DATA_DIR` (its folder; `settings.json` with the plugin's settings lies there, rewritten when you save the settings - the service is restarted then, unless nothing changed - and when the service itself writes settings with `PUT plugin-settings`, without a restart). Nothing else of the app.

### A page of the service as a page of its own (`kind: "frame"`)
A package with a service can show a page of its own service as a **page of its own** - a whole tool with its own code. It works for an **integration** with a service (the usual case for a tool such as an editor: no token, no `CA_API_URL` / `CA_API_TOKEN`, no Plugin API - only `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` and its settings) and for a plugin with a service. The service needs the same approval in both cases.

```json
"pages": [{ "id": "editor", "kind": "frame", "title": "Editor", "route": "/ext/editor/", "icon": "settings",
            "l10n": { "de": { "title": "Editor" } } }]
```

- `route` must lie under a **non-public** `routes` prefix of the same package's service (`public: false`); any other address is refused when the package is read. Without a service there is no frame page.
- With `"nav": true` (the default) an **integration** has its entry in *More* of every car where it is installed **and its service runs**. A **plugin** never gets an entry in *More* or in the bar: its page opens with *Open* on its card (and its buttons). Stopped = the page is gone.
- **Which page opens first:** *Open* on the tile of the package opens the **first page** of `pages` (`pages[0]`); this is a promise, put the page that should open first at the top of the list.
- **No iframe, no app navigation:** the service's page is the whole window. Car Assistant only puts a **head** on top of the HTML the service sends: a back button (to the list of plugins or integrations of the car), the name of the package and, at the right, its `version`. The head is plain HTML plus a style sheet, no script, its variables are scoped so they never touch your page; it is not fixed - it scrolls away with the page. It is added only when the page is opened as a page (a navigation), not to a `fetch`, an `iframe` or an answer that is not HTML. Your page should be a normal HTML document with a `<body>`. The content of your page is yours, including its own `Content-Security-Policy`. Where your service sets none of them, Car Assistant adds `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin` and a `Content-Security-Policy` of `base-uri 'self'; object-src 'none'; frame-ancestors 'self'; form-action 'self'` (no limit on scripts, styles or requests). Note for page authors: because of this default a form of your page can post only to this site (`form-action 'self'`) and a `<base href>` can only point to this site; set your own `Content-Security-Policy` if your page needs something else.
- **Approval:** the approval page says *This package shows a page of its own, with its own code, inside the app.* The `route` is part of what is approved; an update you press keeps the approval.

**What the page gets** (parameters on its address): `lang` (e.g. `de`), `car` (the car's id), `units` (`metric`, `us`, `uk`), `theme` (the design of this car) and ready-made addresses that already contain the app's path - use them as they are: `css`, `kit` (design, see below) and `tiles` (map tiles).

**What the service gets** from the proxy for such a route (never the app's cookies): `X-CA-Vehicle` (the car's id, only if the car exists) and `X-CA-User` (the id of the signed-in person - no name -, or `ha` inside Home Assistant). What a caller sends under these names is dropped. A request that **changes** something (POST / PUT / PATCH / DELETE) must carry `X-Requested-With: frame`, otherwise the proxy answers `403` (protection against foreign sites). Limits: a request body up to **8 MB** (small uploads work), an answer up to **16 MB**, **30 seconds** per request. Only signed-in people reach the page, never the public.

**Design:** the page matches the car's design if it links what the app hands out:

- `css` = `/frame-theme.css?theme=<design>`: only the design variables (`--accent`, `--bg`, `--ok`, glass values, radii ...) and `color-scheme` of the chosen design, also of your own theme file. The list that is promised is in the [design contract](design-contract.md).
- `kit` = `/frame-kit.css?theme=<design>`: those variables **plus** a small kit (`.card`, `.grid`, fields, `button` / `.primary` / `.danger`, `.icon-btn`, `.chip`, `.badge`, tables, fonts and the same fixed building blocks as the app: the section label `.label`, the notice tile `.notice` with `.ok` / `.warn` / `.err`, the tab bar `.seg-tabs` and the round symbol switch `.seg-icons`; put your own SVG symbol in front of the text; `.on` marks the active tab) built only from them. Use the classes and the page looks like the app in every design. The body is transparent; give the page `html { background: var(--bg) }` yourself (the head sets a background for `html`, your own style wins).

**Maps:** the app has its own tile address for OpenStreetMap, `tiles` + `/{z}/{x}/{y}.png`, the same one the location map and the trip maps use: same origin, only for signed-in people, cached, and only while the person switched maps on (*Settings → System*, off by default - then it answers `404`). Bring your own map script (for example Leaflet) and point its tile layer there; nothing is loaded from the internet by your page.

**Rule:** an integration may carry a service only for a page of its own inside the app (a tool in the add-on); to connect a device or a car it stays a plugin.

## Connectors without code (`connector`)

For a web service that answers JSON a plugin needs **no program**: it describes where the values come from, and **Car Assistant itself** fetches them and stores what the map picks out - through the same intake as the Plugin API (`POST /data`). It is the one case where the app talks to the outside on its own, and only as a *description* it executes under strict limits: nothing of the package is run.

```json
{ "id": "example-cloud", "kind": "plugin", "name": "Example cloud", "version": "1",
  "settings": [ { "key": "token", "type": "password", "label": "Access token" },
                { "key": "car",   "type": "text",     "label": "Car id" } ],
  "connector": {
    "every": 300,
    "requests": [ { "id": "car", "url": "https://api.example.com/v1/cars/{setting.car}/status", "auth": "bearer:token" } ],
    "map": [
      { "field": "odometer_km",    "from": "car", "path": "data.odometer.km" },
      { "field": "fuel_level_pct", "from": "car", "path": "data.fuel.ratio", "scale": 100 },
      { "field": "charging",       "from": "car", "path": "data.charge.state", "values": { "CHARGING": true, "IDLE": false } },
      { "field": "position",       "from": "car", "lat": "data.pos.lat", "lon": "data.pos.lon" } ] } }
```

| Key | Meaning |
|---|---|
| `every` | seconds between two runs: 60 to 86400, default 300 |
| `requests` | up to 5: `id`, `url`, optional `headers` (up to 5), `auth` |
| `url` | **https**, the host **written out** (no IP number); `{setting.key}` and `{vin}` may fill the path and the query - quoted, so they cannot add a slash; never the host, never a password setting |
| `headers` | name and value (values may hold `{setting.key}`); the headers the app sets itself (`Authorization`, `Host`, `Cookie` ...) are refused |
| `auth` | `none` (default), `bearer:<setting>` (a token), `basic:<user setting>:<password setting>`, `header:<Name>:<setting>` (an API key), or `oauth` - the access token of the login of a set-up step of type `oauth` (see above): the app renews it |
| `map` | up to 300 entries: `field` (every channel of the [Plugin API](api.md) that is one value: numbers, yes / no fields, texts such as `charge_state` or `place`, `odometer_km`, `locked`, `ignition`, `vin`, `measured_at`, `position`, and one single part such as `doors.front_left` or `tyre_pressure_bar.fl`; **not** the whole objects `doors`, `windows`, `lights`, `tyre_pressure_bar` and not the list `warnings`), `from` (a request id), `path`, and optionally `scale` and `offset` (`value * scale + offset`) or `values` (a word of the answer becomes `true` / `false`, or for a text field the word of the API, e.g. `{ "3": "charging" }`). The same checks as for `POST /data` apply. Texts and single parts need a newer app: give the package a `min_app`, an older one drops a connector that names them |
| `path` | `data.fuel.ratio`, `items[0].value`: names and `[n]` indexes, nothing else (no calculation, no search) |
| `position` | takes `lat` and `lon` paths instead of `path` |

**What the app does.** Every `every` seconds, for each car where the plugin is on and set up, it fetches the requests (GET only), picks the values and stores them like a delivery of the Plugin API - the same checks and limits apply (a value out of range is refused, the odometer only ever grows). A place that is missing in an answer, or a value that does not fit, leaves out **that field only**; the log of the plugin says which. **A connector that fails slows down** (every, 2 x every, 4 x ... up to an hour) and writes why into the log of the plugin - *the service answered 401*, *the setting token is empty*, *the login has expired - log in again* - and *works again* when it recovers; five failures in a row are an error. It shows on the connection map like any plugin that sends, and the package page names the hosts **before** anything is installed.

**Limits that keep it safe.** Only GET; https only; the host is in the package (a setting cannot send the app somewhere else); a public address only - checked every time it is used, so a name that later points into your network is refused; no redirect is followed; at most 256 kB and 15 seconds an answer; the credentials go only into the headers of the request they are named for; nothing is run. A connector is for **reading**; a command towards the car needs a plugin with a service and a [button](#commands-to-the-car-command-on-a-button).

**Not for everything.** A service that needs a login with a page of its own, a session, a signature or several steps in a row is a job for a plugin with a service ([start-here.md](start-here.md)); the OAuth login works for both.

## Entities of Home Assistant (`bridge`) and taking interfaces (`claims`)

A plugin without a service and without a connector may carry **`bridge`**: `{ "type": "home_assistant" }`. Its settings page then offers every interface of the [Plugin API](api.md) as a place to choose an **entity of Home Assistant** - per car, by an administrator, with units converted and changes arriving live. The package names no entity and runs nothing; the app reads Home Assistant. `slots` / `groups` narrow what is offered, `every` is the default interval, and a setting with the key `every` is shown on the page. Everything about it, with an example: [home-assistant.md](home-assistant.md).

**`claims`** is a list of fields of the Plugin API (`"claims": ["fuel_level_pct", "range_km"]`) that a plugin takes for itself on every car where it is on: no other source of that car fills them then (the answer says `ignored (taken by <plugin>)`). A plugin whose fields another one already holds is installed but stays off until that is settled. A package with `bridge` has no `claims`: it takes what the person binds.

**The menu of the interfaces (`type: "interfaces"`).** A plugin that fills only some of the interfaces of a car - one from the plug, another from an app of Home Assistant - lets the person choose: `{"key": "take", "type": "interfaces", "label": "What it delivers", "offers": ["fuel_level_pct", "range_km", "odometer_km"]}`. Only what is **ticked is taken for this plugin** on this car (as with `claims`); what is not ticked stays free for every other plugin and source. What **another plugin of the car holds** is shown **locked** ("Occupied by ...", a tap leads to that plugin, where it is made open again by ticking it off); it cannot be ticked, not even by a hand-made request. **On a new install everything the plugin offers is on, except what is held already** (a package can start with fewer: `"default": ["range_km"]`, or none: `"default": []`); an update or a restored plugin never takes anything by itself. **Every plugin that names what it sends gets this menu without asking** - the fields of the map of its `connector` and the `fields` of its `interfaces` with `"direction": "sends"` (not what `claims` takes for good) - as the last setting, on a tab of its own when the settings have tabs; it is the setting `app_interfaces`. A service reads the chosen names in its settings (a list) and may send only those. What is not ticked is not forbidden, only unprotected: it is accepted while nobody else holds it. A plugin with `bridge` chooses the entities on its own page and takes only those.

**The diagnosis channels** (feature `diag-channels`): `car.diag.state`, `car.diag.adapter`, `car.diag.address`, `car.diag.firmware`, `car.diag.protocol`, `car.diag.error` - official channels about the plug that reads the car, the same for every plugin and **without** your plugin's name (see [api](api.md)). A value that one of your rows reads (its text field `source`) is not listed a second time in the choice of values on Home. The older key `technical_signals` (your own names that are about your plugin itself, without your prefix, `*` at the end for a start) is **deprecated** and keeps working.

## The tile of a plugin and its buttons (`buttons`)
Every plugin has a **tile** under *Plugins → Manage* with ONE line of buttons at the bottom, always in this order:

| Button | What it is |
|---|---|
| **Uninstall** (a bin, no text) | removes the plugin after a confirmation (its token is revoked) |
| **Logs** | the plugin's own log page (see [Logs and the debug button](#logs-and-the-debug-button-of-a-plugin)) |
| **Settings** | the plugin's settings page |
| *your own buttons* | up to **three**, see below |
| *downloads* | every entry of `downloads` (a log, a data package) while the plugin runs and its service is approved |
| **the main button** (right, red) | what is to be done next: *Review and approve*, *Update*, *Set up* (while the plugin has a `setup` that is not finished) or *Open* |

**Before the approval of the service** nothing that needs it is offered: buttons with an `action` (they call the service), buttons that open a `frame` page (the service serves it) and the `downloads`. A button that opens a step of the set-up or a page of the app itself stays, and so does the way to the approval (*Review and approve*).

The tile decides by its own width, not the window's: while there is room the buttons carry their words, then only their symbols (the name stays in `aria-label` / `title`), and with two or more extra buttons (own buttons plus downloads) on the smallest tile the main button becomes a symbol, too; a long name of the main button is shortened with "...". Nothing is ever cut off at the edge of the tile. Only a plugin with **three or more extra buttons** takes a second line on a phone - keep to one or two downloads and use the own buttons for what matters.

**Your own buttons.** A package may list up to three buttons of its own (`buttons`). A button either **opens a page** of the package or **triggers an action** of its service and shows the answer:

```json
"pages": [{ "id": "docs", "kind": "frame", "title": "Documentation", "route": "/priv/docs/" }],
"buttons": [
  { "id": "docs", "label": "Documentation", "icon": "file-document-outline", "page": "docs" },
  { "id": "wake", "label": "Wake the car", "icon": "power", "action": "/priv/wake",
    "confirm": "Wake the car now?", "l10n": { "de": { "label": "Auto wecken", "confirm": "Auto jetzt wecken?" } } }
]
```

- `id` (`a-z0-9_-`, unique), `label` (up to 40 characters), `icon` (one of the app's symbols; unknown names show a round *play* symbol) and **exactly one of**:
    - `page`: the `id` of a `kind: "frame"` page of the same package. The button opens it like the *Open* entry does - the page is **freely designed by the plugin** (documentation, a form that collects data, a view that reads information from the service, ...). It can use the app's design kit (`kit`, see above).
    - `action`: a route of the plugin's own service that lies under a **non-public** `routes` prefix (the same rule as for `capabilities`). A press sends `POST <action>` with `{"vehicle": <id>, "button": "<id>", "language": "en"}` and the two identity headers (`X-CA-Vehicle`, `X-CA-User`) and shows a result page: **2xx** (optionally `{"ok": true, "message": "text for the person"}`) = done, anything else or `{"ok": false, "message": "why"}` = the reason, taken from `message` / `error` (200 characters at most). The service has 10 seconds. A plugin that is not running or not approved is never called; the result page says so.
- `confirm` (optional, `action` only): a question the person has to confirm first.
- `l10n`: `label` and `confirm` per language.
- Buttons are shown while the plugin is switched on; only people who may manage packages can press them. A button that does not fit these rules is dropped when the package is read (no error), and more than three are cut off - put everything else on one of your own pages, which can link anywhere. Buttons that are rarely used can stand in the tab *General* of the settings page instead (`place`), and `when` decides when a button shows: see [When things show, and the tab General](#when-things-show-and-the-tab-general).

Like everything in the interface this is an addition: a package without `buttons` has the same tile with *Uninstall*, *Logs* and *Settings*.

### Commands to the car (`command` on a button)

A button with an `action` may carry a `command` from the vocabulary the app knows: `lock`, `unlock`, `climate_on`, `climate_off`, `charge_start`, `charge_stop`, `flash_lights`, `honk`, `open_trunk`, `close_windows`, `wake`, `scan` (read the control units for fault codes: the plugin delivers the report with `POST /scan`, see [api](api.md); the app refuses the button while the car says its ignition is off), `clear_faults` (clear the fault memory of ONE control unit, see below).
```json
{ "id": "unlock", "label": "Unlock", "action": "/priv/unlock", "command": "unlock", "timeout": 30 }
```
The app does not know HOW your service reaches the car - it only makes sure the command is **sent knowingly and can be traced**:

- the service route is called with `{"vehicle": 3, "button": "unlock", "command": "unlock", "language": "en"}` (and the identity headers); it answers within `timeout` seconds (5 to 60, default 20 - a car in the cloud may need to wake up): **2xx** = sent, anything else or `{"ok": false, "message": "The car is asleep."}` = failed, and the person reads the message;
- the commands that cannot be taken back lightly - `unlock`, `climate_on`, `open_trunk`, `clear_faults` - are **asked by the server**: the tile links to a page with the question, and the command runs only from the form of that page; a request that skips the page is answered with the page, not with the command. Your own `confirm` text replaces the app's question;
- **every command leaves a line in the log of the plugin** - *command unlock by <person>: sent* (or *failed - <why>*), a warning for the ones that were asked first and for every failure - so anyone can see who sent what, and when;
- at most **6 commands a minute for one car**: a button pressed in a loop does not become a storm towards the car;
- like every button, only for people who may manage, only for a running plugin whose service was approved, and only while its `when` holds - so a *Lock* button can show only while the car is unlocked.

A button without `command` is an ordinary button and is not asked, limited or noted. Nothing here lets a plugin send a command on its own: it is always a person pressing a button.

**`clear_faults` needs a control unit**, so its button is **not on the tile**: the tab *Diagnosis* of the page Security offers *Clear fault memory* in the window of each control unit that has fault codes in the result of the diagnosis that was begun (never for an older scan), for people who may manage, while a running plugin of the car has such a button (a package that declares it takes no room of the tile buttons). Declare it like any button: `{ "id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults" }`. The app asks first, in a **warning window**: the question, the unit with the codes the person saw and four short lines of what happens - and its *yes* button works only after **three seconds** (a countdown in its label); without scripting the same question is a page of the server. The server checks the unit again when the answer comes - the window is no protection of its own. Then it calls your route with

```json
{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "en", "unit": "7E0", "expect": 2}
```

`unit` is the id of the control unit exactly as your scan delivered it (`POST /scan`), `expect` the number of fault codes the person saw there. The app sends nothing for a unit that is not in the newest scan, has no codes in it, or has another number now (the person is told to look again). Like `scan`, the command is **refused while the car says its ignition is off**. The app only writes it down (*command clear_faults (7E0) by <person>: sent*, a warning line); **the safety stays in the plugin**: read the unit again before you clear, answer `{"ok": false, "message": "..."}` when `expect` does not match what the unit reports now or the car is not in a state to clear, and deliver the next scan with `POST /scan` so the page shows what is left (a fault that is still there comes back). The tab *Diagnosis* then waits for exactly that scan (see rule 2 below).

**Commands of a live connection** (`connect`, `disconnect`, `adapter_info`, `readiness`, `clear_all`, `send`): their buttons are not on the tile and do not count for its room; they are on the page *Diagnosis* while the car has such a plugin. The rules above differ for them: `clear_all` is asked first, like `clear_faults`; the app refuses neither for movement (the question only warns to stand); `send` has its own limit of 30 a minute, `adapter_info` and `readiness` their own of 6, `disconnect` none; assistants (MCP) cannot press any of them, nor `scan`, `scan_unit` or `clear_faults` of such a plugin. They need `min_app` "0.9.6". How they work together: [api](api.md), *Live connection to the diagnostic plug*.

### Fault codes: what a plugin delivers and what it may clear

The rules for a plugin that reads the control units of a car (details: [api](api.md), *Diagnostic scan*; the command: above):

1. **Check first.** `GET /api/v1` lists `fault-catalog` and `clear-faults` in `features`; an app without them does not know the command. Give `min_app` for the first release that has them.
2. **Read with the ignition on, once per scan.** (The big button *Start diagnosis* on the tab *Diagnosis* of the page Security is your button with the command `scan` - the same call, the same refusal with the ignition off.) A diagnostic request wakes the bus of a parked car and can drain its battery: the app refuses the button `scan` while the car says its ignition is off, and a plugin that scans on its own keeps the same rule. One report per scan with `POST /scan`; `ts` is the time the car was read (the same `ts` is the same scan). **The tab *Diagnosis* waits for your scan:** when a person presses *Start diagnosis* (or has sent a clearing) and your route answers *sent*, the app notes it and the tab shows a ring that turns until a scan is **stored after that moment** - ten minutes at most, then it says that the car did not answer and offers the button again. So deliver the scan as soon as the units are read; what counts is that it arrives after the request (your clock may differ from the app's). A scan that arrives while nobody asked is kept and listed in the history of the tab, but it is not passed off as the result of a diagnosis. **You may say how far you are** (feature `scan-state`, optional): while the tab waits, `POST /api/v1/vehicles/<id>/scan-state` (see [the API](api.md)) tells it that the command is only waiting for the car's next contact (`waiting`, with the seconds you expect: the tab shows a clock), that you are reading (`reading`, with the step and the control units found so far) - or that nothing will come (`no_contact`, `refused`, `aborted`, `cancelled`: the tab stops waiting at once and says why). *Start diagnosis* and *Run diagnosis again* reach your route as the same request, so a second run begins with `waiting` again. Without the word the tab behaves as before; the scan itself still ends the wait.
3. **Deliver a COMPLETE scan.** A unit that answered with no codes is `"codes": []` (clean); a unit that did not answer is left out. Never send a half scan as if it were whole: the codes of the missing unit look *gone*, and when the next scan has them again they are **new** - the person gets a second message. If a unit fails, try again or send no scan.
4. **Tell the app which control unit it is.** Besides `id` (shown small beside the name) and `name`, a unit may carry `info`, up to ten short facts the plug-in read from it; the window of the unit shows them under its band. The app keeps them with the scan and shows three of them: `part_number`, `software` and `hardware`. **Name a standard unit in English** - `Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive` (in any case, the usual short forms like `ECU` or `ABS` too): the app shows it in the language of the page with a symbol that fits, and says it in that language in a message about a new fault. Any other name is shown as you wrote it.
5. **Say what the fault is.** `status` tells the app whether a fault is there NOW: `permanent` (also `confirmed`, `active`) - confirmed, the lamp may be on -, `pending` - seen, not yet confirmed -, `sporadic` (`intermittent`) - comes and goes -, and `stored` (`history`, `inactive`) - the unit only **keeps it in its memory**, the fault is not there now. A plugin that reads by OBD2 service sends 03 as `confirmed`, 07 as `pending`, 0A as `permanent`. A `stored` code - and a code that an older scan had and the newest does not - is **not a fault now**: it stands in the **Archive** of its control unit (the day it was seen last, how often), it does not count on the tile or the dot of the tab and is not announced.
6. **Send the code, not the catalog.** The code the way the car gave it (`P0420-11` is fine). The app explains the generic codes itself (title, meaning, causes, symptoms, in English and German); do not copy such texts into `text`. Use `text` only for what the car says in addition - the fault type, a sub-status - and never invent one. A code of a manufacturer needs no text from you; without one the app shows its code and area only.
7. **Clearing: one unit, only when the person asked.** The call carries `unit` and `expect` (see above). **Refuse a call without them** - an app that does not know the command shows the button as an ordinary one, without the question and without a unit. Never clear all units, never clear on your own (not after a scan, not on a timer).
8. **Check before you clear.** Read the unit again: if it reports another number of codes than `expect`, or the car is not in a state that allows clearing, answer `{"ok": false, "message": "..."}` and clear nothing. The app cannot see the car and does not check whether it stands - its question only reminds the person. Refuse for movement only when you know it for sure, from a speed you read at that moment: a refusal that is wrong now and then is worse than none.
9. **Be honest about the result.** Clearing erases the codes and their freeze frames and starts the readiness tests of the emissions inspection over; a fault that is still there comes back. Answer *sent* only when the unit confirmed it, then **deliver a fresh scan at once** so the page shows what is left. A short message in the `language` of the call is what the person reads.
10. **Keep your own log short and free of private data:** the unit and the number of codes, not the VIN or the position.

A source that only knows a code may keep sending it as a vehicle message (`"warnings": {"P0420": "P0420"}`): a message whose text is only its code gets the title of the catalog.

### Diagnosis: the complete checklist

For a plugin that reads control units. Each line is optional for the app, but what is missing is missing on the page. Details: [API](api.md).

**Buttons** (`command`): `scan` (full, and a second one with `"mode": "quick"`), `scan_unit`, `clear_faults`, `clear_all`; for the live connection `connect`, `disconnect`, `adapter_info`, `readiness`, `send` (`min_app` 0.9.6).

**While a search runs** - full, quick and single unit alike (`POST …/scan-state`): `waiting`, then `reading` with `phase`, `units` and `progress`; `reason` when something holds you up; say it again now and then. When nothing will come: `refused`, `aborted`, `no_contact` or `cancelled` with a `reason`.

**The report** (`POST …/scan`): `ts`, `odometer_km`, per unit `id`, `name`, `codes` (with `text`, `status`, `count`, `freeze`) and `info` (`part_number`, `software`, `hardware`). A quick or single-unit report is `"partial": true` - a unit it names **replaces** the earlier one, so send its name and `info` again. Say in a fault or a unit name when a list is cut off.

**Clearing:** read the unit again first and clear only what matches `expect`; say what became of it (a new report, or `withdraw` with `clear_faults`). *Disconnect* also drops a job that has not reached the car yet.

**Live connection** (`POST …/diag-session`): `state`, `reason`, `adapter` (`name`, `protocol`, `voltage`), `lines`, `busy`, `progress`, `can`. Send what failed to arrive again, the final state too.

**Can it connect?** (`POST …/diag-ready`, feature `diag-ready`): `reachable`, `ignition` (`on` / `off` / `unknown`), `ts`, `ttl_s` - *Connect* is grey and says why while you report `off` or `false`. Report only what you really know, and again before `ttl_s` (default 60 s) runs out; see [api.md](api.md).

**Besides:** messages of the car as `warnings` (only what the car really says; stable codes; `null` when it is gone), the plug's `car.diag.address` and `car.diag.firmware`, the header `X-Plugin-Version`, and the texts of the car's own codes (`…/fault-catalog`).

## When things show, and the tab *General*

**`place`.** Buttons (`buttons`) and service downloads (`downloads`) stand on the tile by default, and the tile has room for ONE line. What is used rarely belongs into the tab *General* of the settings page instead: `"place": "settings"` (up to **six** buttons; for downloads the same limit as before). Log out, change the login, delete the data, a full export - none of them takes room on the tile. A third place, `"place": "row"`, is for a button that only sits on the rows of a table page (`row_buttons`, also `<package id>:<button id>` from an integration's page): it appears neither on the tile nor in the settings, counts in neither limit (the total of 9 stays) and needs a route of the service (`action`); it is never a `command`. An older app does not know `row` and would put the button on the tile: such a package sets `min_app` "0.8.22".

**`when`.** A button or a download shows only while its condition holds - on the tile and on the settings page. A condition is ONE test or a list of up to five (all must hold):

| test | holds when |
|---|---|
| `{"setup": "done"}` / `{"setup": "open"}` | the set-up is done (see below) / still open |
| `{"token": true}` / `{"token": false}` | the plugin has a token / has none |
| `{"key": "account", "set": true}` | the setting is filled in (a switch: on); `"set": false` = empty (a switch: off) |
| `{"key": "mode", "equals": "eco"}` | the setting has exactly this value (a switch: `true` / `false`) |
| `{"key": "mode", "not": "eco"}` | the setting is anything but this value (an empty one counts) |
| `{"key": "mode", "in": ["eco", "sport"]}` / `{"key": "mode", "not_in": [...]}` | the setting is one of these values (up to 12) / none of them |
| `{"key": "features", "has": "map"}` | the box `map` of a `multiselect` is ticked |
| `{"downloaded": true}` / `{"downloaded": "install.zip"}` | the app has handed out a package or file of this plugin for this car (any, or that one); `false` = none yet |

The tests on a setting (`equals`, `not`, `in`, `not_in`, `has`, `set`) are the same as in `show_if` (see *Conditions* above); the existing forms are unchanged. A Car Assistant that does not know `not`, `in`, `not_in` or `has` drops such a button like any `when` it cannot read - a plugin that has to work there too stays with `equals` and `set`.

Typical: *Log out* with `"when": {"key": "account", "set": true}` and *Log in* with `"set": false` - the plugin makes `account` a `value` field and writes it after the login (`PUT .../plugin-settings`). A `when` that cannot be read (unknown key, wrong shape) makes the app **drop the button** - it is never shown instead. A hidden action button is not run either (the page says it is not available right now).

**When the set-up counts as done (`setup.done_when`).** Without it the set-up is done when the guide or the flow has ended. `done_when` is a `when` (the tests `token` and `key`, not `setup`) that must hold **in addition**: `"done_when": [{"token": true}, {"key": "status", "equals": "connected"}]`. While the set-up is not done, the main button of the tile is the set-up (named by `setup.title`, per language in `setup.l10n`); as soon as it is done the button is gone; when a condition stops holding later (the login fails) it comes back. `"settings_after": true` (only with a `flow`) hides the *Settings* button of the tile until the set-up is done. A `done_when` that cannot be read is ignored: the set-up then counts as done at the end of the guide, as before.

**The tab *General*.** On a settings page with tabs the first tab is ALWAYS called *General* - the `label` the package gave it is not used (its `id` stays, a link to it keeps working). It is the home of everything around the settings, from top to bottom: the set-up guide, **Actions** (the buttons with `place: "settings"` that show right now), the settings of the first tab, **Files for the car** (the `files`, the `bundles` and the downloads with `place: "settings"`), the **Log**, the entry in the bar, the **Token** window (the connection token, readable for administrators, and *New token*) and *Uninstall*. Without tabs it is one page with the same cards: one page for a few settings, tabs when there are many.

**Versions of files.** A `files` or `bundles` entry may carry `version` (what the plugin offers; up to 20 characters: letters, digits, `.`, `_`, `+`, `-`) and `installed` (the `key` of a `value` setting - or one marked `service_writable` - in which the plugin reports what lies on the car). The app shows *Ready 1.4* and *On the car 1.2* and a mark: *Update ready*, *Up to date* or *The car has a newer one*; numbers are compared as numbers (1.10 is newer than 1.9); what stands before the first digit does not matter (`v8` = `V8` = `Build 7` is 8 / 7; `V1.23` = `1.23`). A `version` may contain single spaces (`Build 7`), up to 20 characters. Without `installed` only the version is shown. The version is not part of what an administrator approves. Each file takes three lines on the card: its title with the marks beside it (the one above and, for a package that carries the connection file, *Settings changed since - download again* when the settings changed after the last download), ONE line of facts (name, size, *Ready*, *On the car* and **when it was last handed out**: *Last downloaded 3 · 24.11.2026 14:03*; for a plugin that cannot report what lies on the car, the next version is compared with that) and the button at the bottom right: *Download* the first time, *Download again* after that. The checksum and the entries of a bundle are on the approval page, not on this card. A bundle with the connection file (`connection_file_to`) is made right on the card when the file holds no token or when the app keeps the token (it keeps that of every plugin, encrypted); otherwise the set-up guide makes it and the card says so.

**A plugin without a token.** A plugin without a service whose connection file has no `{token}` (only settings, nothing secret) or that says `"setup": {"token": false}` has no token: the fixed guide leaves the token part out (step 2 is only the settings), no token is made, the tab *General* shows no token card and the install page shows no token row. A service has a token too (that flag is ignored for it) - unless the package says **`"service": {"token": false}`** (see *A service without a token* below). For such a plugin `done_when` cannot test the token; `{"downloaded": true}` says the set-up is done once the package was handed out.

**A service without a token (`service.token: false`).** A plugin with a service that never talks to Car Assistant - it reads nothing from the Plugin API and sends nothing to it (for example a service that only answers its own page and files from the car) - says `"service": {"token": false}`. Then: the app makes **no token** for it (an old one is revoked when a package with `token: false` is installed or updated), the service gets **no** `CA_API_URL` / `CA_API_TOKEN` (only `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` and its settings - like an integration with a service), the tab *General* shows no token card, the guide has no token step and the install page no token row (*It needs no token*). It stays a **plugin**: the on/off switch, the debug switch, the approval of the service, settings, downloads and pages work as before. What only works with a token is **refused when the package is read**: a connection file with `{token}`, a bundle with `connection_file_to`, a public route with `token_header`, `tiles`, a flow step of the type `token`, and settings the service writes itself (`value` fields, `service_writable`). `capabilities` stay possible (the app calls the service there). The flag belongs to what an administrator approves: a new version that adds or removes it needs a new approval.

**A button that opens a step of the flow.** `{"id": "login", "label": "Change the login", "step": "login", "place": "settings"}` opens the step `login` of `setup.flow` again - the natural way to change a login without a page of its own. A step id the flow does not have drops the button.

**What the install page says about a package that says nothing.** `"interfaces": []` (an explicit empty list) means: *it sends nothing to Car Assistant and reads nothing from it*; the page says so (and, for a plugin without a token, *It needs no token*). A package that has no `interfaces` key at all says nothing, and the page says that instead.

## Capabilities (`capabilities`): what a plugin can do for the app

A package with a `service` may say that it can do something for the **app** besides sending data. The key is optional; without it nothing changes. Today there is one capability, **`navigate`**: the plugin takes a destination and passes it on to its car.

```json
"capabilities": { "navigate": { "path": "/mycar/navigate", "label": "Send to my car" } }
```

- **`path`** is a route of the plugin's own service and must lie under a route that is **not** `public` (so nobody from outside can call it); otherwise the capability is ignored. `label` (optional, up to 40 characters) is the name in the list of the *Map* page; without it the package name is used.
- The **Map** page lists every running plugin of the car that offers `navigate` **first**, before the navigation services, and it is chosen at first unless a service was picked under *Settings -> System -> Navigation*.
- When a person presses *Navigate*, the app sends `POST <path>` to the service (on `127.0.0.1`, with the two identity headers `X-CA-Vehicle` and `X-CA-User`) and a JSON body:

```json
{ "vehicle": 3, "name": "Brandenburger Tor", "address": "Pariser Platz, Berlin", "lat": 52.516275, "lon": 13.377704, "language": "en" }
```

- The service answers within 10 seconds: **2xx** (optionally `{"ok": true, "message": "text for the person"}`) when it took the destination, anything else - or `{"ok": false, "message": "..."}` - when it did not; the message is shown on the map.
- How the destination reaches the car is the plugin's own business. The app only hands it over, and only after the press of a button, never on its own. It is offered only while the service runs and is approved.

Like everything in the interface this is an addition: a plugin without `capabilities` keeps working exactly as before.

## The connection map (*Plugins → Connections*)

One zoomable map of everything the plugins of a car do. **Plugins on the left, in the middle every channel of the Plugin API, on the right the place where it lands** (an area of the app or an installed integration, and whether it also goes to Home Assistant as sensors).

![The connection map: plugins, channels and places, one channel opened with its raw value and history](screenshots/en/connections-map.png)

- **Every channel is on the map - also the open ones.** Each data field a plugin may send (odometer, doors, tyre pressure, battery ...), each interface (track, refuel, events, free signals, logs, settings ...) and each page of an installed integration is a row in the group of the place where it lands. A channel nobody uses is **open** (a hollow, dashed ring - it could be connected); a channel a plugin has **taken but that carried no value yet** (the interface menu, the bindings of the Home Assistant plugin, `claims`) is **connected** (a solid hollow ring, *no data yet*); a channel with data has a dot (green just now, yellow within a day, grey older) and says how long ago. A small arrow shows whether a plugin may **write** (to the right) or **read** (to the left) there. At the top: *n channels in use, n open*.
- **Lines.** One line per plugin, channel and direction in the colour of the plugin (an arrow to the right = the plugin **writes**, *set*; an arrow to the left = it **reads**, *get*). **From the first contact on the line is continuous; as long as there was no contact yet** (a channel the plugin has taken, but nothing came through) **it is drawn as short, separate dashes** - the arrow still shows the way, and the dashes say: not connected for real yet. **While data flows** (a value within the last two minutes) the line turns **green** (nothing moves along it; the arrow shows the way). With *reduce motion* switched on in the system the dot stays away and only the line is green. What is connected comes first; the open channels follow below.
- **Zoom and move.** The mouse wheel zooms at the pointer, drag moves, a double click zooms in, two fingers pinch on a touch screen. The buttons zoom out, show everything, zoom in and use the **whole window** (Escape leaves). With the keyboard: `+` `-` zoom, arrow keys move, `0` shows everything.
- **Click anything** - a plugin, a channel, a place or a line - and everything about it opens below: an **explanation** (what it is, where it lands, whether a plugin sends or reads), the **connections** (who, which way, how often, when), and the **data** with the **last value, the raw value and the last ten values with date and time**. An open channel explains that it is open and what a plugin would have to do to use it. A second click on the same thing closes it.
- **Search.** The field above the map finds a channel, a plugin or an area by its name, its explanation or its technical name (`battery_12v_pct`). Choosing a result glides to the place and outlines it; on a phone it opens the window with the signals of the plugin that uses it, narrowed to the channel, else the explanation is said. Arrow keys, Enter and Escape work.

On a phone (narrow screen) the map becomes one card per plugin with a row for each place it talks to. Tapping the plugin or a row opens its signals in a window that scrolls: a search, per signal its name and last value, under them date and time and whether it was sent or read. Tapping a signal shows the whole value and the last values with date and time.

**Where the data comes from - nothing to do for a plugin.** The app notes every successful call of a plugin to the Plugin API *per signal* (a field of `POST /data`, a free signal, an interface such as `track`, `refuel` or a page of an integration): the direction, the place it lands in, the last raw value and time, and a history of the last **10** different values (reads keep only their time). A value is written only when it changed (or after 30 seconds), a plugin may have at most 500 signals per car, a value is cut at 2000 characters, and everything of a plugin is deleted with it. Only administrators see the values; the names and times are visible to everyone who may see the plugin. The values of earlier calls are not available: the map starts to fill when this version runs.

**Raw data.** The settings page of a plugin has a folding window *Raw data*: per field of the [Plugin API](api.md) the last value the plugin sent and what became of it (stored, not stored and why, refused) - the last VIN sent included. Only the administrator sees the values; everyone else sees names, times and what became of them.

**Conversion.** On *Raw data* every field can get a conversion: one expression in [Jinja](https://jinja.palletsprojects.com/en/stable/templates/#expressions), as in Home Assistant but without the braces (`value` is what the plugin sent): `value | float / 1000`, `value == "X"`, `none if value == "unavailable" else value` (`none` leaves the field out). It runs in a sandbox, only an administrator writes it, it works before the usual checks and shows its result while you type. For the data bytes of a control unit there are `byte(n)` (counted from the end), `bit(n)`, `signed(bytes)` and `text`; a text is read as hex. Examples and the way into channels: [conversion.md](conversion.md).


## Data traffic

The tab **Data traffic** of the plugins shows how much data goes in and out for the car: today, the last 7 and the last 30 days, and a chart of the last 14 days, **split by channel** - the plugins (what they send to the app and the answers) and the connectors (what the app fetches for the car from services) - each with its value **per 100 km** (the data of the period divided by the kilometres of the trips of the same period; the car also talks while it stands, so a period without a drive has no such value). *Received* is what the app got, *sent* what it sent; headers and bodies are counted, the encryption of https adds a few percent. **Not counted:** what the car loads from the internet itself (radio, weather, news - it does not pass the app), the entities read from Home Assistant, map tiles, fuel prices and the other helpers of the app that are not tied to one car. The numbers are written every minute, so a restart loses at most a minute. A small **Data traffic** tile for the Home page (add it while editing the page) shows the week per 100 km; its detail setting adds today and the split by channel.

### The window *Data traffic* under About (all cars and the app itself)

**About -> Data traffic** (a card with today, the last 30 days, a small chart and the three biggest consumers; its *Details* button opens the window, and the tab *Data traffic* of a car links to it with *All cars and the app itself*) shows what passes THIS app, for the whole installation. Tabs: **Overview** (a period - today, 7 days, 30 days, this month -: received, sent, total, calls, the data **per 100 distance units** - per 100 km, or per 100 mi when the app shows miles - and the distance of all trips of the period; the split between the plugins and the app itself; a chart per day and one for the last 12 months), **By plugin** (every plugin with its name from the manifest, the car, sizes, calls, share and its value per 100 distance units, worked out with the kilometres of ITS car), **By car**, **By call** (the calls of the Plugin API, biggest first, over all cars) and **App itself** (pages and their calls, style sheets, scripts and pictures, what passes the proxy to the services of plugins, the rest: health check, MCP, calls of the Plugin API without a car). *Received* is what the app got, *sent* what it sent - headers and bodies as on the line, without the encryption of https.

**What is NOT counted:** what the car loads from the internet itself (radio, weather, news), the entities read from Home Assistant, map tiles, fuel prices and the other helpers of the app that are not tied to one car; a call that is refused before it reaches the Plugin API (wrong token). Numbers are written every minute (a restart loses at most a minute) and kept for 400 days.

**The request log** (tab *Requests*): one line for every call of the Plugin API and of a plugin service - time, car, plugin, method, the route as a **template** (`POST /data`, never a real number), status, bytes in and out, milliseconds. It never holds a body, a query string, a token or a position. It is kept for **3 days and at most 5000 lines** (older lines are removed when the numbers are written). The tab filters by plugin and by status class and pages 50 lines at a time. An **administrator** can switch the log off (it is on by default; the counters do not depend on it) and clear it with *Clear log*. The same log can be read by an assistant with the MCP tool `list_traffic_log` ([MCP](mcp.md)). Nothing here leaves the app.
