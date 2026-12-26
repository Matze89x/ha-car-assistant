# Integrations

🇬🇧 English · [🇩🇪 Deutsch](integrations.de.md)

An **integration** is an extra that is *added to the system*: pages, reminders, tiles and settings for a car, described in a `plugin.json`. It switches on, is configured and removed on the *Integrations* page.

**An integration has no API and no token.** It does not talk to a car or to the outside, and it does not call the [Plugin API](api.md). Everything that connects something outside (a car, a manufacturer's cloud, a web service, a device) is a **[plugin](plugins.md)**; only a plugin sends values through the Plugin API. An integration may later ask a plugin for information (the plugin offers the interface), never the other way round.

Built in today: Home Assistant (entity bindings), MQTT discovery, notifications, the **Map** (see below).

**Build your own:** anyone can write an integration - it is a description, so no code is needed (see below). Only when an integration needs a page of its own as a tool inside the add-on (`kind: "frame"`) may it carry a [service](plugins.md#plugins-with-a-service). Share it with the community on GitHub ([Sources](sources.md)).

## Pages (an integration without code)

An integration may describe **pages** in its `plugin.json`. Car Assistant draws them, stores the entries per car, and the entries are part of the vehicle backup. Nothing from such a package is executed - it is only a description, so everyone can write one. The two exceptions, a `service` and the `custom.js` / `custom.css` of its pages, are approved when installing ([Plugins](plugins.md#files-of-a-package-downloads-without-a-service)).

```json
{
  "id": "my-stations", "kind": "integration", "name": "Stations", "version": "1",
  "icon": "play-circle-outline", "nav": true,
  "l10n": { "de": { "name": "Sender" } },
  "pages": [{
    "id": "list", "title": "Stations", "item": "Station", "sortable": true, "empty": "Nothing here yet.",
    "l10n": { "de": { "title": "Sender", "empty": "Noch nichts hier." } },
    "fields": [
      { "key": "name", "label": "Name", "type": "text", "required": true, "role": "title" },
      { "key": "url",  "label": "Stream", "type": "url", "required": true },
      { "key": "on",   "label": "On", "type": "bool" }
    ]
  }]
}
```

- **`icon`**: a name from the app's icon set (unknown names become the puzzle piece). **`nav`**: offer the page in the navigation (it is listed in *More* of every car where the integration runs).
- **Page**: `id`, `title`, `item`, `empty` (text of the empty list), `sortable` (up / down), `order` (`{"by": "date", "dir": "desc"}`: the list is sorted by that field, newest first with `desc`; then there is no manual up / down), `fields` (up to 20), up to 10 pages (several pages get a tab bar).
- **Field**: `key`, `label`, `help`, `required`, `role` (`title` or `subtitle`: the head of an entry) and a `type`: `text`, `textarea`, `number`, `bool`, `select` (with `options`), `url` (http/https), `hex` (pairs of 0-9 A-F), `date` (a date picker, saved as `YYYY-MM-DD`, shown in the server's date format) and `secret` (see below).
- **`once`**: when a plugin writes the entry, the field keeps its first value (for example an original value); a person can change it at any time. **`compare`** (on a `hex` field): shown byte by byte against another hex field, the changed bytes marked.
- **`group`** (a short name, up to 40 characters) and **`group_icon`** (an icon name, read from the first field of a group): fields that follow each other with the same `group` stand together in the form for a new entry and in *Edit data*. Each group is a sub-window with a header band (its icon and name); the fields inside are never wider than two columns (one column on a small phone). A page whose fields have no, or only one, group shows its fields without sub-windows. Order the fields the way the groups should read.
- **`l10n`**: texts per language (`name`, `description`, page `title` / `item` / `empty`, field `label` / `help` / `group`); a missing translation shows the original.
- An integration has an **on/off switch** on its card (and in the list under *Manage navigation*): switched off, its page and its entry in *More* are gone and the card offers no *Open*; the entries are kept and come back when it is switched on again. Whether it sits in the bar or in *More* is chosen under *Manage navigation*.
- The **settings page** of an integration holds its settings and, at the bottom, *Uninstall*, as for a plugin. Without a `service` it has no log card (nothing of it runs). Where the page sits, in the bar or in *More*, is chosen under *Manage navigation*.
- A plugin of the same car reads the entries with `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` ([Plugin API](api.md)).

Official examples live in the [sources repository](https://github.com/Matze89x/ha-car-assistant-sources): *Coding* (control units, factory value next to current coding), *Additive* (a plan for the fuel additive) and *Breakdown & accident* (an emergency card, checklists, contacts and records) and *Tuning* (stages, fitted parts, tune versions with a hex comparison, measurements, gearbox changes and approvals - documentation only, no flash tool).


### Access codes (`secret`)
A `secret` field holds a code that must not lie around: a log-in or unlock code, for example for a control unit. It is **hidden** in the entry (`••••••`) until someone presses *Show* (the page then reloads with the code visible and is never cached); in the form the field is empty and **an empty field keeps the saved code** (a tick box removes it). A code is **never** in the search text, **never** sent to a plugin (`GET` leaves the field out, `POST` ignores it), and **not in a plain backup**: codes travel in a backup only inside its encrypted secrets block, made with a passphrase ([backups](backup.md)) - the older second file with the codes in plain text is gone from the page (`/v/<car>/backup.zip?codes=1` still makes it). The system backup is the same: its codes are in the block. A `secret` field cannot be used for `order`.

### Page details
- A **second list** needs nothing special: add another page (up to 10, tab bar). A history, for example, is a page with a `date` field, `order` by it and `search: true`.
- A page with **two `title` fields** shows the first as a short badge in front (an address, a number) and the second as the name; `subtitle` fields form the second line.
- A page with a **`compare`** field gets, for every entry, a collapsible row: the original (shown as *factory*) as ONE line, below it the current bytes (only a changed byte shows its old value), and for a tapped byte - one under the other - its factory and current bits, the eight **bits with a tick box and a note each** (the first byte is chosen when the row opens), and **groups** of bits that belong together: their rows join into one block with ONE note (the name of the group) in the middle, a value as a number and *Dissolve*; a byte may hold several groups. Notes and groups are kept with the entry, the count of changed bytes, **New = factory**, a search box and **Only changed**. Changes are saved only by the entry's own **Save**; **Reset** takes back what is not saved. `search: true` adds the search box to any page.
- Fields named `notes` (a `textarea`) and the compared `hex` field are edited right in the row; every other field sits behind *Edit data*.

### Import (`import`)
An integration with pages may offer an **import**: `"import": ["logs"]` (integrations only; `logs` is the one id today: "the diagnostic logs the app can read"). The page then gets an **Import** button that opens one window with three steps:

1. **Your log**: the file is dropped into the window or chosen - there is nothing else to decide. The app finds out **by the content** what kind of log it is.
2. **Check**: what the file holds and what would happen to every entry (new, completed, unchanged, did not answer); a new entry can be renamed, any entry can be left out, and the extra pages (sub-units, readings, history) can be switched off. Nothing has been written yet.
3. **Import** with a progress bar, then what came of it - and a message on the page: all there, all there with notes, or failed (then nothing was changed).

A log no reader knows is not just an error: the window offers a **prepared note on GitHub** (a plain link, the app sends nothing). It holds only the first lines of the file with every number turned into zeros and every name, address and long code blanked; the person reads it in the window first and again on GitHub, where they send it themselves. That is how a reader for a new format gets built: from such a note and a made-up example of the format.

How it works, so a package can be written for it:

- **The reader is in the app, the data model is yours.** The app has one reader today, for the text logs of a diagnostic program (a scan of all control units, a log of changes of codings and adaptations); the pages and fields it fills are the ones of your package, found by **page id**: `units` (control units), `subunits`, `readings` and `history`, with the field keys of the official *Coding* integration. A package without such a page still imports what it has and says what it left out. Another reader is one more format in the app: every package that offers `logs` has it with the next version of the app, nothing to change in your package.
- **One run, once.** What the check shows is what the import does (the same function runs both ways). All of it is written in **one transaction**: it succeeds completely or leaves the car as it was.
- **Nothing is emptied or deleted.** An existing entry is completed, never emptied: its name, notes, access code and factory value stay; technical facts follow the *newer* reading, an *older* reading changes nothing. A changed coding is kept as a history line dated like the reading. The same file twice changes nothing the second time.
- **The file is not kept.** It waits at most 2 hours in a folder of its own, bound to the car and the integration, and is deleted after a successful import. Its vehicle number is only compared with the car's (a warning) and never stored.
- At most 200 entries and 3000 changes per file, 6 MiB; a page that is full leaves the rest out and says so.

## Reminders and widgets

An integration may describe **reminders**: "again after N kilometres" or "after N refuels". The numbers come from the integration's own settings, so every user decides (1000, 2000, 3000 km ...). Nothing happens until the integration is installed and running.

```json
"settings": [
  { "key": "mode", "label": "Remind me", "type": "select", "default": "km",
    "options": [{ "value": "km", "label": "after kilometres" }, { "value": "refuels", "label": "after refuels" }] },
  { "key": "every_km", "label": "Every ... km", "type": "number", "default": "1000" },
  { "key": "every_refuels", "label": "After ... refuels", "type": "number", "default": "2" }
],
"reminders": [{
  "id": "additive", "title": "Add fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "mode_setting": "mode", "km_setting": "every_km", "refuels_setting": "every_refuels",
  "l10n": { "de": { "title": "Additiv nachfüllen" } }
}]
```

- A setting may have a **`default`** (what it is until the user changes it) and `l10n` texts (`label`, `help`).
- **`mode_setting`** names the setting that holds `km` or `refuels`; without it the rule uses the kilometre or the refuel setting that exists.
- The app counts kilometres from the odometer and refuels from the fuel entries; **Done** starts the count again.
- A running integration with a reminder gets a **card on the Fuel page** and a **widget on the Dashboard** (movable and switchable like every widget).
- Official example: *Fuel additive* in the [sources repository](https://github.com/Matze89x/ha-car-assistant-sources).

### Plans (a reminder with a rotation)
A reminder may carry a **`plan`**: a short rotation that moves on with **every refuel** the app sees (for example *clean - additive 1 - clean - additive 2*). The app keeps the position and a history; the page shows the next refuel, the rotation, **Correct the plan** and the history with *added / not added*.

```json
"reminders": [{
  "id": "additive", "title": "Fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "active_setting": "active", "range_setting": "range",
  "plan": [
    { "label": "Clean" },
    { "setting": "additive_1", "amount_setting": "amount_1", "label": "Additive 1" },
    { "label": "Clean" },
    { "setting": "additive_2", "amount_setting": "amount_2", "label": "Additive 2" }
  ]
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additive plan" }]
```

- A step is a fixed **`label`**, or a **`setting`** (the name the user typed) with an optional **`amount_setting`**; a step with a `setting` is a "dose" that can be due, a step with only a label is a clean refuel. 2 to 8 steps; `l10n` translates the labels.
- **`active_setting`** (a switch) turns the reminder on and off; **`range_setting`** (kilometres of range) holds it back until the car's range falls below that value.
- The page of kind **`plan`** needs no fields; it points to the reminder with `reminder`.

### Editable plans (the person makes the plan)
A plan does not have to be fixed by the package. With **`"plan": {"editable": true, ...}`** the person makes it on the page of the plan: the **stops** of the round, up to four **things to add** (each with a name and an amount in ml or l), whether the **reminder** is on and the **range** it shows under. The package only gives the frame and the starting values:

```json
"reminders": [{
  "id": "additive", "title": "Fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "plan": { "editable": true, "choices": 4, "steps": 12, "default": [0, 1, 0, 2], "range": 200, "label": "Clean", "l10n": { "de": { "label": "Sauber" } } }
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additive plan" }]
```

- **`choices`** (1 to 4): how many things to add the person may make. **`steps`** (2 to 24): how many refuels one round may have; after the last one the plan starts again. **`default`**: the plan it starts with (`0` = a plain refuel, `1`... = that thing to add). **`range`**: the range in kilometres under which the reminder shows (50 to 2000; the page shows it in the units of the server). **`label`** / `l10n`: the words for a plain refuel.
- There are no settings to write: the page of the plan holds what the person makes (stops, things to add, reminder on / off, range) in the **state of the reminder**, together with the position and the history - so it is part of every backup of the car. A plan that came from the old form (names and amounts in the settings of the package) takes those values over once.
- **The plan asks.** At a refuel where something was to be added the app asks *was it added?* - on top of the Fuel page, on the page of the plan and in the widget on Home. *Yes* marks the line of the history as added (with the time of the answer) and moves the plan on. *No* keeps the plan on that stop: it asks again at the next refuel, however often, and the reminder before it comes again. A plain refuel moves the plan on by itself. With the reminder switched off the plan asks nothing, shows nothing and tells nothing. Choosing another stop by hand (a tap on a tile, with a question first) closes an open question as not added; *Added now* writes the next stop down as done (added at home, a refuel the app did not see) and goes on.
- **The history** keeps for every line the day of the refuel, the time the line was written (and answered), the odometer and what was planned - what a list of the car's history by day, week and month needs. A refuel dated more than 45 days before the plan began (an import of old refuels) is not a refuel of the plan.
- **The widget on Home** is a wide widget of its own (movable like every widget, standing first until it is moved). It shows only while it has something to say: the question *was it added?* (with *Yes* / *No* right in it), the next refuel when an additive is to be had ready and the range is under the limit (or not known), or - range low, nothing planned - *nothing to add* (calm, without the highlight). Otherwise it waits out of sight; while the layout of Home is edited it is a dashed place, so it can be moved.
- **The message** has its own switch under *Settings → User → Notifications* (*Refuel plan*, offered only for a car whose integration has a plan you make yourself - the plain *Reminders* switch does not carry it): the question *was it added?* (told again every few days until it is answered) and, **once for each refuel**, what the next refuel needs when the range falls under the person's value. The range is set under the switch, per person and car, like the low tank; empty = the range of the plan, `0` = as soon as an additive is next. A plan with nothing to add says nothing.
- **The page** opens with the **ring** of the round (the stops clockwise from the top, the next one big) and beside it the card *Before the refuel* (or, after a refuel with an additive, the question *After the refuel*), then the stops; the **(i)** in the header opens *How it works* in a short window. It has three windows - *Additives* first, then *Refuel stops*, then *Reminder* - each with its own *Edit* and its own *Save* / *Cancel* (the form sends `part` = `adds` / `stops` / `rem` and the server changes only that part; without `part` all of it is saved).
- Needs Car Assistant 0.5.48 or newer: older versions ignore an editable plan.

**Rule:** an integration may carry a `service` only when it needs it for a page of its own inside the app (a tool in the add-on, `kind: "frame"` in [plugins](plugins.md)), never to connect a device or a car - that stays a plugin. It gets no token and no Plugin API.

### The emergency card (`emergency`, `checklist`)

Two more page kinds are drawn by the app itself from the data of the car, like the plan of a reminder: **`"kind": "emergency"`** (an emergency card with the plate, the chassis number, the people to call and the emergency numbers of a region, as a page, an image and a PDF) and **`"kind": "checklist"`** (what to do after an accident, in a breakdown, at a fire and with a high-voltage battery). Neither has fields. The package brings the **data**: the key **`"emergency": {"regions": [...]}`** holds one object per region (numbers and lists of steps in as many languages as you write, `extends` to build on another region - see [Regions for the emergency card](emergency.md)). The people to call are the entries of a page of your package with the id **`contacts`** (fields `role`: `person`, `breakdown`, `insurance`, `workshop` or `other`; `name`; `phone`; `number`; `notes`), the choices of the person are the **settings** `region`, `medical` and `note`. The official package *Breakdown & accident* is the example. The key `emergency` is ignored for a package that has no such page.

### What the pages look like

A sample package with made-up values (`tools/design_pages.py integration`): every kind of page the app can draw.

![Rings](screenshots/en/pages-rings.png)

![Bars](screenshots/en/pages-bars.png)

![Numbers](screenshots/en/pages-numbers.png)

![Tiles from rows, each with its colour](screenshots/en/pages-tiles.png)

![A table with groups](screenshots/en/pages-table.png)

![The course over time](screenshots/en/pages-chart.png)

### Values as rings, bars and numbers (`display`)

**`"kind": "display"`** is a page the app draws by itself from values a plugin already delivers - for example a soot filter, boost pressure or a state. It has no fields; the package only describes the **`items`** (at most 24, with `groups` 24 per tab):

```json
{"id": "engine", "kind": "display", "title": "Engine", "items": [
  {"id": "soot", "label": "Soot", "shape": "ring", "data": "dpf_soot_g", "max_data": "dpf_soot_max_g", "warn": 0.8, "unit": "g"},
  {"id": "boost", "label": "Boost", "shape": "bar", "signal": "my_plugin.boost", "max": 2.5, "unit": "bar", "decimals": 1},
  {"id": "gear", "label": "Gear", "shape": "number", "signal": "my_plugin.gear", "unverified": true}
]}
```

- **Source:** `signal` (a raw signal name of a plugin of this car, lower-case letters, digits, `_` and `.`) or `data` (an official channel of the [Plugin API](api.md) that is ONE value: a number, a yes / no, a word, `odometer_km`, `ignition`, `locked`, one door / window / tyre such as `doors.front_left`; the full list is on [one page](channels.md)). **Attach to the official channel first**; use `signal` only for a value that has no channel, named `<plugin-id>.<name>`. The app reads it; nothing is sent from this page.
- **`shape`:** `ring`, `bar` or `number` (default). A ring or a bar fills as value / limit, held between 0 and 1; nothing else is calculated.
- **Limit:** `max` (a fixed number, default 100 = a percentage) or `max_signal` / `max_data` (a value that is delivered too, for example a limit the car reports: `dpf_soot_max_g`). `warn` (between 0 and 1) draws the item in the "soon" colour from that share of the limit on, at 100 % it is drawn as "due".
- **Unit and digits:** `unit`, `decimals` (0-3), texts per language in `l10n`.
- **Age:** every item shows when the value was delivered ("5 min ago"); a value older than 12 hours stays, drawn grey.
- **`unverified`:** `true` marks an item whose source is not checked yet; it carries the tag *unverified*.
- **Range and colours:** `min` is the empty end of a ring or bar (default 0), so it fills as (value - `min`) / (limit - `min`). `warn` and `danger` (each between 0 and 1) draw the item "soon" (yellow) and "due" (red) from that share of the range on; without `danger` red comes when the ring is full.
- **Page keys (all optional):** `icon` (a symbol of the app, shown in the page head), `columns` (`1`, `2` or `3` tiles side by side; without it as many as fit; three columns become two on a narrow screen), `live` (`{"signal": "my_plugin.clamp15"}`: while that signal is true and was delivered in the last two minutes the page says a green *Live* and reads the values again every 5 seconds; otherwise every item shows the date and time of its last value), `history_route` and `items_route` (see below).
- **A line of the last drives:** an item with `"history": true` (or `"history": "<series name>"`, default its signal name) draws a line. The app asks the service of a plugin **of the same car** (`history_route`, a path such as `/name/history.json`, GET only, 4 s, 256 kB) (without a query: how many drives it keeps is the plugin's own setting) and expects `{"drives": [{"start": .., "end": .., "samples": [[time, {"series name": number}]]}]}`; each drive is thinned to 120 points and drawn one after the other; a thin dashed cut mark shows where a drive ended. Without an answer the item stays without a line.
- **A tap on a tile:** `"link": {"page": "verlauf", "key": "my_plugin.rpm"}` makes the whole tile a link to another page of the package (for example a frame page with the big view); `key` (a series name, up to 40 characters) is handed to that page as `?key=...`.
- **Items at run time:** `items_route` is a path of such a service that answers `{"items": [...]}` with items as above; they are cleaned like the ones in the package and added after them (at most 24 per group; without groups 24 in all). A failing service leaves the fixed items.
- **Setting that switches extra debugging:** the package key `debug_field` (the key of a setting) makes the button on the log page lead straight to that field.

**The details authors ask about:**

- **Who answers `history_route` / `items_route`:** the app takes the running service of THIS car whose route prefix is the longest start of the path (a plugin or the service of the same package - any service of the car). No such service, or an answer that is not 200 / JSON / under 256 kB: the item stays without a line, the page keeps its fixed items; no message is shown. The call has no token and no body, only GET.
- **The history file:** the time `t` is ignored (only the order counts); of every sample only numbers are taken (`null`, text and a missing series are skipped, the series is shorter then); `units`, `kept`, `keep`, `max` and every other key are ignored. The name of a series (in the samples, in `history`, in `link.key`) is a-z, digits, `_` and `.`, a letter first, at most 64 (40 for `link.key`).
- **The person's own limits:** every ring or bar has a small settings symbol at its top right corner (it shows when the mouse is over the tile; on a touch screen it is always there, faint) that opens a popup for THIS tile: the person sets *Empty at*, *Full at*, *Yellow from* and *Red from* (percent), chooses a *colour of the tile* from a few (blue, teal, violet, orange, grey; the line, ring or bar in that colour while all is well) and may fold out *Colours of the limits* to pick their own yellow and red; all for this car; an empty field keeps the package's value, *Back to the package* clears them. They belong to the car (and its backup); the package is never changed. A fixed `max_signal` / `max_data` is replaced by the person's *Full at*.
- **When the service is asked:** each time the page is drawn (opening it, and every Live refresh) - but the app keeps an answer for 15 seconds, so a service is asked at most every 15 seconds per car and file. The answer is limited to 4 seconds and 256 kB.
- **Who can reach it:** the app calls the service itself on this machine, without a token - the file never has to be reachable from outside. Never mark the route of `history_route` / `items_route` as `public`: the app refuses a public route for a page (and the checker says so), because anybody could read the drives there. A non-public route is open to signed-in people only.
- **The line has no time axis:** the time of a sample is ignored, so gaps between drives show only as the cut mark. Anyone who wants times, zoom or jumps links to a frame page (`link`) with a chart of its own.
- **`items_route`:** the items may carry everything an item in the package may (`history`, `link`, `l10n`, `icon`, limits). They are added after the fixed ones; an id that exists already is skipped (the fixed item wins); of each group the first 24 stay, the later ones are cut. A `link.page` can only point to a frame page - and a frame page always lies under a non-public route (the package is refused otherwise).
- **`link` to a page of the app:** `{"app": "security"}` opens a page of the app itself instead of a page of the package; known names: `security`, `map`, `trips`, `fuel`, `more`, `home`.
- **Text pages (`"kind": "text"`):** read-only pages for a manual or an explanation, no service needed. `blocks` is a list of `{"h": "Heading"}`, `{"p": "Paragraph"}` or `{"list": ["line", ...]}` - and, since 0.8.22, `{"link": {"url": "https://…", "label": "…"}}` (a link to a web page; https only, `l10n` may translate the label) and `{"button": "<id of a button of the package>"}` (drawn like the button on its tile; it shows only while its `when` holds). each block may carry `l10n` (`{"de": {"h": "..."}}`, the same key as the block) for other languages. Plain text only - HTML is shown as text. At most 300 blocks and about 30 kB per page (more is cut), a paragraph up to 4000 characters. Keys: `id`, `kind`, `title`, `l10n`, `icon`, `blocks`. From app version 0.8.21 (`link` and `button` from 0.8.22). Also `{"note": "text", "level": "info|warn|error"}` (a framed hint) and `{"title": "Why?", "more": "text"}` (help that folds open), both with `l10n`. Table pages come in pieces of 50 rows with a *Load more* button (search and sorting stay); nothing to set.

**More page kinds and the series interface (from 0.8.21):**

- **`table`:** a list page (same `fields`, same entries) drawn as a read-only table; the plugin writes the entries through `POST /api/v1/vehicles/{id}/modules/{addon}/{page}` (see [api.md](api.md)). Extra page key `group_by` (the key of a field): a heading row stands each time its value changes (the field is not shown as a column). A field may carry `unit` (shown behind the value) and `type: "select"` shows its words. Entries can only be written by the plugin, not by the person. Since 0.8.22 a table may add: `sort: true` (the column heads sort; numbers as numbers, inside each group), `filter: true` (a search box), `icon_field` (a field whose value is the name of an app icon, drawn in front of the row), `row_buttons` (up to three ids of `buttons` of the package that call the plugin's service for the row; `row_key` names the field sent along as `row`, the id of the entry when not given; `confirm` of the button asks first). The press does not leave the page: the answer comes as a small message (the `message` of the service's answer; its `level` - `info`, `warn` or `error` - sets the tint, `ok: false` is an error) and the table is read again in place, so scroll position, tab and search stay. `row_buttons` may also name `<package id>:<button id>` - a button of ANOTHER package of the same car, for example the plugin that belongs to an integration whose page holds the table (only a button that calls a service and is not a command towards the car; shown only while that plugin's service is approved). More keys of a table page (from 0.8.22; helper fields are no columns): `group_note` (a field: its value from the FIRST row of a group stands small under the group's heading), `group_order` (a list of group names; the others follow alphabetically), `row_page` (a field with the id of a page of the same package: a press on the row opens it), `series_field` (a field with a list of numbers or of `[time, value]` pairs, at most 60: a press unfolds a small curve under the row). A row whose `row_key` field is empty gets no row buttons. On a page, `"needs_plugin": "<plugin id>"` hides the page until that plugin is installed, switched on and (with a service) approved. `row_switch` (`{"field": "<field with the state>", "setting": "<field with the key of a yes / no setting>", "package": "<id, optional: another package of the car>", "confirm_off": true}`): a switch on every row that turns that setting on or off as saving it would (the service starts again); a row whose setting is no yes / no setting gets no switch; `confirm_off` asks before it goes off (`confirm` is the text).
- **`chart`:** the big view of values over time - zoom (wheel, pinch), pan (drag), a cross-hair with value, date and time, a list and arrows to jump to a drive, a dashed cut where a drive ends, a double tap shows everything. Page keys: `series` (up to 24 of `{"key", "label", "unit", "l10n"}`) and optionally `history_route` (the same file as for the tiles, with the sample time as Unix seconds). The data is what the plugin sent to `POST /api/v1/vehicles/{id}/series` (`{"samples": [{"series": "my_plugin.engine_temp", "t": 1767000000, "v": 88.5, "drive": 12}]}`, `t` Unix seconds, `drive` a number that changes with every drive - the cut mark; up to 5000 samples per call, 50000 kept per series, 60 series per car), else `history_route`. A tile opens the chart with `link: {"page": "<id of the chart page>", "key": "<series>"}`.

- **Inner tabs (`groups`, from 0.8.21):** a display page may show a second tab bar under the page tabs, one tab per group. `groups` is `[{"id", "title", "l10n"}]` (up to 12); an item belongs to a group by `"group": "<id>"`; items without a group stand in every tab. Groups can also come at run time: an `items_route` answer may carry `"groups"` and items with `group`, and a group that only the items name becomes the last tab. The 24-item limit is **per group**. The chosen tab is the address `?g=<id>` and is remembered per car and page in the browser; an unknown id shows the first tab. Tiles and links work as before.
- **Values from rows (`rows_page`, from 0.8.21):** `"rows_page": "<id of a list page of the package>"` takes the tiles from the rows the plugin wrote to that page (`POST /api/v1/vehicles/{id}/modules/{addon}/{page}`): one row = one tile, in the order of the rows; the order of the groups is the order in which they first appear. Fields (by their `key`) of that list page: `key` (the id of the tile), `group`, `group_title`, `label`, `value` (a row without a value is skipped), `unit`, `time` (ISO date and time, shown as the age), and optionally `shape` (`ring`, `bar`, `number`), `min`, `max`, `warn`, `danger` (0..1), `decimals`, `icon`, `history`, `link_app`, `link_page`, `link_key`. Items an `items_route` delivers may bring `value` and `time` themselves in the same way. `color_field` (a field of a row of `rows_page`: `ok`, `info`, `warn` or `danger` - the app colours the tile; nothing is calculated by the service).
- **Sweep:** `"animate": "sweep"` on a ring or bar item: it drives 0 → 100 % → its value once when the page opens (the app does it; not under *reduce motion*; a number ignores it).
- **Buttons at the top right:** `"manage"` on any page the app draws (not on a `frame` page) puts up to three buttons into the head of the page. **Only the package decides what stands there** - the person cannot add or change anything. Each entry has a `label` (with `l10n` for other languages), an optional `icon` (a name of the app's icon set) and exactly ONE target:
    - `"app": "trips"` - a page of the app **of this car** (`trips`, `map`, `fuel`, `maintenance`, `pages/<your id>/<page id>`, ...), with `?...` / `#...` if needed.
    - `"url": "https://example.com/help"` - an address of the web (`https` or `http`), opened in the browser. Nothing is loaded until the button is pressed, and nothing about the car is added to the address.
    - `"plugin": "<plugin id>", "tab": "<id of a tab of its settings>"` - the settings of a plugin of this car (`tab` is optional). This button shows only to those who may manage plugins, and only while that plugin is installed on the car.

    ```json
    "manage": [
      {"label": "Manage values", "plugin": "my-plugin", "tab": "values", "icon": "car-wrench"},
      {"label": "Trips", "app": "trips"},
      {"label": "Help", "url": "https://example.com/help", "icon": "book-open-variant"}
    ]
    ```

    The buttons are round icons on every screen; without `icon` it is the icon of the settings tab, an arrow (app page) or the "opens outside" sign (web). The label is the hover text and what a screen reader says. An entry without a label, with no target or two, or with an address that is not allowed is left out. An older app ignores the key. From 0.9.8.
- **No (?) on your own pages:** the pages of an integration that does not come from the standard source show no help button. From 0.9.8.
- **Hidden helper pages:** `"hidden": true` on any page keeps it out of the tab bar (a page that only holds rows for another page, see `rows_page`); it stays a target of `POST .../modules/{addon}/{page}` and can be opened by its address. The first page that is not hidden opens first. From 0.8.21.
- **`link`:** the whole tile is the link (not only its name). `page` is the id of a **frame page of the same package**; that page needs a service with a non-public route, like every frame page. The app opens it like any frame page and adds to its address: `lang`, `car` (id), `units`, `theme`, `css`, `kit`, `tiles` (the design of the app, see [plugins.md](plugins.md)) and, from the tile, `key`.
- **`live`:** `data` (an official yes / no channel, normally `"ignition"`) or `signal` (a free signal; use it only where there is no channel). The page says Live when it is `1`, `true`, `yes` or `on` and was delivered in the last 2 minutes; if the signal is missing or older, there is no Live and every tile shows its time ("Stand").
- **Colours:** `warn` / `danger` act on rings and bars only (a number has none). The fill is held between 0 and 1: a value over the limit is a full ring (red), under `min` an empty one. Without `danger`, red comes at the limit.
- **`columns`:** the tiles of every shape stand in one grid, row by row in the order of `items`; without `columns` a tile is at least 150 px wide on a phone and 220 px on a larger screen; 3 columns become 2 below 760 px.
- **Tabs and head:** the tab bar shows the symbol (`icon` of the page, else of the package) and the title of every page in the order of `pages` (at most 10 pages; on a narrow screen the symbols alone). With a tab bar the big title of every page is the name of the integration - the page name stands in its tab. `nav: false` keeps the package out of the menus.
- **Words:** the tag *unverified* is the app's word in the language of the page (the package cannot change it). A value older than 12 hours is drawn grey - fixed. A label is at most 40 characters **per language** (`python tools/check_plugin.py` says when one is cut).
- **Which app version:** all keys of a display page (`display` itself, `columns`, `live`, `history`, `link`, `items_route`, `min` / `danger`, `icon` of a page) and `debug_field` came with **0.8.21**: set `"min_app": "0.8.21"`; an older app does not know the page kind and offers no install. Names of icons: `python tools/check_plugin.py --icons`.
- **Check:** `python tools/check_plugin.py <folder>` names what the app drops: unknown keys (typos), more than 24 items, `warn` / `danger` outside 0..1 or in the wrong order, `min` not below `max`, a ring without a limit (it fills as a percentage), a `link` to a page that does not exist or is no frame page, a `history` without `history_route`.

### Choices that speak the language of the page

A `select` field of a page - and a `select` setting - may give every option its words per language: `{"value": "person", "label": "Contact person", "l10n": {"de": {"label": "Kontaktperson"}}}`. An entry shows the words of the choice (in the language of the page), what is stored is its `value`.

## Map

*Map* is a built-in page of every car (switch it on under *More -> Integrations*; it is off for a new car). It is one full-area map inside the content area (on a phone down to the screen edge) with a back button at the top left, the buttons *My position*, *Car* and *Light / dark map* at the top right and the search below them.

- **Nothing is loaded by default:** the map needs *Settings -> System -> Online services -> Load maps and fuel prices from the internet* (the page asks once), then it shows OpenStreetMap through this app (the same tiles as the location widget).
- **The car** is drawn at its last position and moves while the page is open. **Your own position** is drawn only after you press the button and allow it in the browser (it needs https); it stays in your browser and is never sent to the server.
- **Suggestions while typing:** from the second letter the field suggests your own place names and the streets and places of your recorded trips, from the third also towns from the list that comes with the app (more than 1,000 inhabitants; the number is the distance from the car or from the middle of the map). Tap one, or choose it with the arrow keys and Enter. This needs no internet: what you type goes to no online service. Visited places are only suggested while the trip log is on for the car.
- **Search:** type a place or address and press search (the online search is never asked while typing: the public service does not allow that). The words go to the Nominatim service set under *Settings -> System -> Online services -> Address for place names (optional)* (the public OpenStreetMap one by default), together with the area of the map. When it gives nothing, the same words can be searched at the chosen navigation service. A long press on the map drops a point.
- **Navigate:** a chosen place or the car opens a sheet with the list *Navigate with*. The first entries are **plugins of the car that offer `navigate`** (see [Capabilities](plugins.md#capabilities-capabilities-what-a-plugin-can-do-for-the-app)); then come the navigation services - Google Maps, Apple Maps, Waze, Bing Maps, OpenStreetMap, Mapy.com, HERE WeGo, Yandex Maps / Navigator, Magic Earth, Sygic and a generic Android geo link. A service is only a **link** with the destination in it: the phone opens its app (or the website); nothing is sent from the server to it. *Settings -> User -> Personal settings -> Start route with* is **your own** app (the button *Start route* of the stations, the position card and the map opens it); *Settings -> System -> Navigation* is the one for everybody who has not chosen; *Automatic* means the plugin of the car if there is one, else Google Maps.
