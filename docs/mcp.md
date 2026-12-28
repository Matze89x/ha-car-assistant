# MCP access (Claude Code)

🇬🇧 English · [🇩🇪 Deutsch](mcp.de.md)

With MCP access, **Claude Code** (or another MCP client) can look into your Car Assistant and - if you allow it - correct records. It is meant for finding and fixing mistakes together with Claude: *"why is the consumption of the diesel car so low?"*, *"fix the date of this service entry"*.

It is **off by default** and always under your control.

## What you need first

MCP can be switched on only when all three things are in place (the settings card tells you which one is missing):

1. **A user** exists (Settings → User).
2. **Your external https address** is saved (Settings → System → address of this app).
3. **The port of the app is open** (Home Assistant: the app's *Network* tab).

**You do not need MQTT.** The *Sensors in Home Assistant (MQTT)* switch only creates the cars as devices in Home Assistant and has nothing to do with Claude; leave it as it is. Nothing else needs to be set in the app's configuration in Home Assistant.

If one of them goes away later (address removed, port closed), MCP is off again at once.

## Switch it on

1. Open *Settings → System → MCP access*.
2. Choose the **level**:
   - **Off** - nothing works (the default; the endpoint does not even answer).
   - **Read** - the client can look at everything described below, but change nothing.
   - **Read and write** - the client may also add, change and delete records of the cars.
3. Create the **access key** (one key for everything). The level above decides what it may do - there is no second setting.
4. Copy the key **now** - it is shown only once and only a hash is stored. If it is lost or leaked, press **Renew key**: a new one is made and the old one stops working at once (then change it in Claude as well).

## Connect Claude Code

Claude Code adds the server with one command (the key page shows it with your address and key filled in):

```bash
claude mcp add --transport http car-assistant https://car.example.com/mcp --header "Authorization: Bearer cam_..."
```

Then ask Claude Code something like *"list my vehicles"*. The address is your external https address plus `/mcp`.

## Use it from everywhere: a connector in your Claude account

A *custom connector* belongs to your Claude account, so it is there in the web chat, the desktop app and on your phone - and you can let Claude complete your data from any of them.

1. In Claude open **Customize → Connectors → Add → Add custom connector** (German: *Benutzerdefinierten Konnektor hinzufügen*; Team accounts: Organization settings → Connectors).
2. Enter the address `https://your-address/mcp` - **without a port** such as `:8443` (Claude does not connect to those), and the server must be reachable from the internet.
3. Easiest: use the address **with the key** from the key page (`https://your-address/mcp/cam_...`) and leave everything else empty. Safer, if your dialog has *Request headers*: use the plain address and add the header `Authorization` with the value `Bearer cam_...`. There is no OAuth: the app uses the fixed key.
4. Save, then switch the connector on in a chat. Ask for example: *"Look at my vehicles and tell me what data is missing"* - Claude calls `data_gaps` and asks you for the values.

Request headers cannot be changed later: for a new key remove the connector and add it again.

## What the client can do

| Tool | Needs | What it does |
|---|---|---|
| `app_info` | read | version, stage, size, the kinds of records |
| `list_vehicles` | read | all vehicles with slug, name, fuel type, odometer |
| `get_vehicle` | read | all data of one vehicle, live values, what needs attention, record counts |
| `list_entries` | read | the records of one kind (service, fuel, appointments, tasks, tyres, modifications, parts, trips, counters), newest first, paged |
| `get_costs` | read | costs per day / week / month and every priced entry |
| `data_gaps` | read | what is still missing: empty vehicle fields, refuels without odometer / amount / price, service without cost or odometer, tasks never done, trips without places |
| `get_logs` | read | the newest plugin log lines; filters: `plugin`, `level` (`problems` = warn + error), `since` / `until`, `contains`, `order`, `offset`. Keys, tokens and passwords in a line are replaced by `***` |
| `list_plugins` | read | plugins and integrations of a vehicle: name, version, on / off, set up, settings (secrets hidden) |
| `list_documents` | read | the documents of a vehicle (title, category, size, document date, validity, note - not the files) |
| `get_charging` | read | charging sessions of an electric car |
| `get_tyres` | read | recommended tyre pressures and tyre sets |
| `list_pages` | read | the pages integrations keep for a vehicle (for example *Coding*): their fields and how many entries each has |
| `list_page_entries` | read | the entries of one such page, paged; for a coding also the notes and groups of its bits (access codes are never shown) |
| `get_settings` | read | language, units, currency and how many vehicles / plugins / integrations exist |
| `add_entry` | write | add a record (wrong values are refused with the reason); a trip that names no category or driver gets the default of the car, if one is chosen |
| `update_entry` | write | change only the given fields of a record |
| `update_vehicle` | write | fill in the master data of a vehicle (vin, plate, make, model, year, ...) |
| `update_document` | write | change title, category, date, validity or note of a document |
| `set_tyre_pressure` | write | set the recommended tyre pressure of a season |
| `add_page_entry` | write | add an entry to a page of an integration (a control unit on *Coding*), with the notes and groups of its bits |
| `update_page_entry` | write | change given fields of an entry; add, change or delete notes of single bits; set or remove the groups of a byte |
| `delete_page_entry` | write | delete an entry of such a page (cannot be undone) |
| `delete_entry` | write | delete a record (cannot be undone) |
| `get_traffic` | read | data traffic of a vehicle per channel (`api`, `connector`), calls, bytes per 100 km, per day, per route, per plugin (`by_plugin`) and what the app itself carried (`app`: `ui`, `static`, `service`, `other`) |
| `list_traffic_log` | read | the request log of the Plugin API and the plugin services, newest first (3 days, at most 5000 lines): time, vehicle, plugin, method, route template, status, bytes in and out, milliseconds; filters `vehicle`, `plugin`, `status` (`2xx` to `5xx`), `since`; paged. No bodies, queries, tokens or positions |
| `list_plugin_traffic` | read | what each plugin really used of the Plugin API: address, names of the fields, hits, last seen (no values) |
| `get_plugin_interfaces` | read | the interfaces (claims) each plugin holds, what is blocked and who holds which field |
| `get_plugin_debug` | read | is the debug log of a plugin on, until when, how many problems it logged |
| `set_plugin_debug` | write | switch the debug log of a plugin on (1, 3 or 7 days) or off |
| `get_scan_status` | read | the diagnosis: phase, what was asked, what the plugin reports, the newest scans, the last requests |
| `get_scan_history` | read | the stored scans (time, source, numbers - not the codes) |
| `discard_scan_request` | write | throw away the open request for a diagnosis (nothing is sent to the car) |
| `list_trips` | read | trips, paged, with category, notes (`purpose`) and driver, and the categories of the installation (key or own name, and what each is called); with `include_track` a summary of the recorded track (points, distance, duration, speeds, gaps); coordinates only with `include_points` (capped) |
| `get_plugin_settings` | read | the settings of a plugin; secrets show only `***` |
| `set_plugin_settings` | write | change settings with the checks of the settings page; never passwords, tokens or keys; no token is made; the service restarts as after the page |
| `set_plugin_active` | write | switch a plugin or integration on or off |
| `get_health` | read | version, schema, uptime, size of the database, free disk, plugin and service states |
| `get_update_state` | read | what the last update check found (no new look) |
| `get_server_settings` | read | a fixed short list: language, units, currency, update check, log lines kept |
| `list_home_widgets` / `get_home_widget` | read | the Home widgets of a vehicle in order: size, shown or hidden, options (such as the detail level) with their choices |
| `set_home_widgets` | write | order, size, visibility and options of the Home widgets of ONE vehicle (the editor on Home); or reset |
| `get_navigation` | read | the pages in the bar and in More, their icons, the icons offered |
| `set_navigation` | write | order and icons of the pages of a vehicle's bar (the first four are the bar); or reset |
| `get_notification_settings` | read | per person (by user id only: no names, no messaging address) what is told about per car, what each car offers, days ahead, the hour |
| `set_notification_events` | write | what one person is told about for ONE car (and the days ahead): only the per-car part |
| `list_reminders` | read | open appointments, reminders of the integrations and plans, with where each stands |
| `create_appointment` / `update_appointment` / `mark_appointment_done` | write | appointments with the checks of the page; done makes the next one of a repeating appointment |
| `mark_reminder_done` | write | a reminder was acted on (its count starts again); for a plan that asks it is the answer yes |
| `set_plan` / `plan_step` | write | make a plan (stops, things to add, on / off, range); answer *was it added?*, one step on, or choose the step |
| `list_workshop_jobs` | read | the jobs of the workshop with interval, last done and when due |
| `mark_job_done` | write | a job is done now: last completion AND the line in the service book, exactly like the check mark in the app |
| `get_odometer` | read | the current odometer and the readings, odd ones marked |
| `add_odometer_reading` | write | a reading in km with the checks of the quick entry; below the last reading or far above it only with `confirm: true` |
| `list_fuel_entries` | read | fill-ups and charges, paged, per energy (`fuel_kind`) |
| `add_fuel_entry` | write | a fill-up or a charge with the checks of the page (base units); a car with one energy always books on the first |
| `get_connection_map` | read | per vehicle: which plugin holds which interface (claims), what is blocked, when each plugin was last seen at the Plugin API, when each live value was updated - no tokens |
| `list_car_commands` | read | the buttons of the plugins that send a command to the car; sends nothing |
| `car_command` | write | a command towards the car (lock, unlock, climate, charging, clear fault codes ...) - **only in two steps**, see below |

Values are in base units (km, litres or kWh, bar, °C, money as a plain number), independent of the units you chose for display.

**Hints on every tool.** Every tool carries the MCP hints `readOnlyHint`, `destructiveHint` and `idempotentHint` (and `openWorldHint` for `car_command`), so a client can ask before it acts: reads are read-only; deleting, discarding a request and `car_command` are marked destructive; adding, creating, marking done and plan steps are not idempotent (the same call twice does more).

**Everything uses the app's own functions.** A write goes through the same function the page uses, so validation, base units and side effects are identical - there is no SQL of its own around them. New tools refuse an argument nobody knows (a typo is never dropped quietly); the older tools stay tolerant.

**Two steps for everything that reaches the car.** `car_command` first only *prepares*: nothing is sent, the answer says what would happen and gives a one-time **confirmation token** that is valid for **5 minutes**, for this key, this vehicle and exactly this command. Show it to the person; after their yes call `car_command` again with the same arguments, `confirm: true` and the token. A token works once (a failed try spends it), an expired, unknown or foreign token sends nothing. Clearing fault codes names the control unit (`unit`) and only works for a unit with codes in the newest scan, as on the Security page; it is refused while the ignition is off. The same limit of commands per car per minute applies as for the buttons. The command is sent when the call is stored; its outcome is written in the log of the plugin (`get_logs`). **Every step - prepare, confirm, refusal - is in the audit trail.**

**Describing a coding.** On the page *Coding* every control unit has a hex value; tapping a byte opens its eight bits, and each bit can carry a note, bits that belong together can be grouped under a name. Nobody can know the meaning of a bit from the hex alone, so the notes are written by the person who knows the car - or, with write access, together with Claude: `list_page_entries` shows the units with their `bit_notes` and `bit_groups`; `update_page_entry` fills them in. A **note** is addressed as `<byte>.<bit>` (the byte counted from 0 along the hex value, the bit 0-7 with 0 the lowest, for example `12.5`), an empty text deletes it; a **group** is a byte with `{"m": mask, "l": "name"}` where the mask is the bits of the group as one number (bits 2 and 3 = `12`; at least two bits, groups of a byte do not overlap), the list given for a byte replaces that byte's groups. The same checks as on the page apply: the *original* value of a unit stays once it is written, access codes are neither shown nor accepted, and everything is refused with the reason when it does not fit.

## What it can never do

Kept out on purpose, with no tool at all: restore and factory reset (one wrong call would erase everything), users and passwords, keys and tokens (a client must not be able to widen its own access or read secrets), installing, updating, approving or deleting plugins (foreign code runs only after a person approved it), downloading a backup (it holds the secrets), the settings of the server such as sources and the address. Towards the car nothing is sent without the two steps above.

- change server settings, users, passwords, keys, tokens, sources or the address of the app, install, update, approve or delete plugins, restore or reset anything, or send anything to a car without the person's confirmation (the two steps of `car_command`);
- change the settings of a plugin except plain ones (never passwords, tokens or keys) - and only with write access;
- show secrets (passwords, tokens, access keys, the external address);
- be used from the Home Assistant panel, from another website (the `Origin` is checked) or without a key.

## Security

- **https only**, and only while all requirements are met.
- There is **one key**, stored only as a **hash**; renewing or deleting it cuts every client off at once.
- Wrong keys are slowed down and the address is blocked for a while after too many attempts; every key is limited to 120 messages per minute (every message of a batch counts) and 30 changes per minute.
- **Everything a key does is logged** (the latest calls are on the settings card). Changes keep their own, longer trail with the names and ids of what was changed (never the values), so many reads cannot push it out.
- Plugin logs may hold anything: keys, tokens and passwords in a log line are replaced by `***` before they are handed out.
- Write access changes real data. **Make a backup first** (Settings → System) and prefer *Read* unless you want Claude to correct something.
- Treat a key like a password. Do not put it into a repository, a chat or a screenshot.

## When it does not work

| Sign | Likely reason |
|---|---|
| `404` | MCP is off, or a requirement is missing (see the card), or you used the Home Assistant panel address |
| `401` | wrong or deleted key |
| `403` | the request came from a website (an `Origin` that is not your address) |
| `429` | too many wrong keys from that address (wait 15 minutes), or more than 120 calls a minute |
| writing is refused | the key or the server level is *Read* |
