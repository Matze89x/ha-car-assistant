# Plugin API

🇬🇧 English · [🇩🇪 Deutsch](api.de.md)

How a plugin or integration sends vehicle data to Car Assistant. Car Assistant never talks to a car itself: **the plugin does** (in the car, on a Raspberry Pi, in a cloud bridge, …) and delivers the values with one HTTP request. Nothing is fetched from the internet and nothing is invented – a page shows only what a plugin has delivered. Do you let an AI assistant write the sender? [Write a plugin with an AI assistant](plugin-ai.md) holds the brief to copy - with the rules for drives and ignition.

## One token = one car
Everything is per vehicle, because every car can be connected differently. Set a plugin up under *Car → More → Integrations* (see [plugins.md](plugins.md)); a **plugin** gets its own token at that moment (shown once, can be replaced, revoked by removing the plugin). A token works for **its car only** – any other vehicle id answers `403`.

The API is reached through the address of your direct access (the port you chose or your reverse proxy, see [DOCS.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.md)). The token is the only credential: `Authorization: Bearer ca_…`. Use HTTPS from outside.

## Send data
```
POST /api/v1/vehicles/<id>/data
Authorization: Bearer ca_...
Content-Type: application/json

{"odometer_km": 52340, "ignition": false, "doors": {"front_left": false, "trunk": true}, "locked": true}
```
All fields are optional – send what you know. Unknown fields are rejected (`422`). Body: max 20 kB.

| Field | Type | Rule | Shown |
|---|---|---|---|
| `odometer_km` | number | 1 … 2 000 000; stored only if higher than the known reading | everywhere (badge "from car") |
| `vin` | string | letters and digits, 5 … 20 (spaces and hyphens are dropped, upper case). **Only compared, never stored from the plugin:** the VIN is typed in by a person in the vehicle data. If it matches, the vehicle page shows *Confirmed by the car*; if it differs, the whole request is refused (`409 vin_mismatch`, nothing stored); if none is typed in yet, the answer says `not checked` | vehicle page |
| `fuel_level_pct` | number | 0 … 100: the level of the fuel tank (in a car with two energies always the fuel, never the battery) | Home |
| `range_km` | number | 0 … 3000 | Home |
| `electric_range_km` | number | 0 … 3000: the range on the battery alone (a plug-in hybrid, a range extender); `range_km` stays the range the car reports | Home: under the battery |
| `fuel_amount` | number | 0 … 1000: litres in the tank (kWh in the battery of an electric car), when the car reports the amount itself. With the size of the tank (vehicle data) the app also shows the per cent; with the per cent and the size it works out the amount. In a car with two energies it is the amount in the FUEL tank (litres), never the kWh of the battery: those are worked out from `battery_pct` and the size of the battery | Home |
| `position` | `{"lat": .., "lon": .., "street": "..", "place": ".."}` | valid coordinates; `street` (with house number) and `place` (town) are optional text, up to 120 characters: when the car knows them itself they replace the address lookup for that spot (nothing is asked from a server) and name the place of trips | Home: location card |
| `place` | text | up to 120 characters: the town the car is in, on its own (it names the current spot and the trips; `position.place` in the same packet wins) | names of places |
| `street` | text | up to 120 characters: the street (with house number) on its own; `position.street` in the same packet wins | names of places |
| `ignition` | boolean | `true` = on | Home plaque, "parked since" |
| `doors` | object `name → boolean/null` | `true` = open, `false` = closed, `null` = remove the name | Home plaque, Security page |
| `windows` | object `name → boolean/null` | same as `doors` | Home plaque, Security page |
| `locked` | boolean | `true` = locked | Security page |
| `warnings` | object `code → text / object / null` | a message from the car; `null` removes the code; the code is lower-case letters, digits and `_` (up to 32), the text up to 120 characters, at most 16 codes. A code with a digit (`p0420`, `u0100`) is shown under the text the way a diagnostic tool writes it (`P0420`), a plain word key (`washer_fluid`) is not. **The app keeps the history itself:** since when a message is there, how often it came back and at which odometer reading; a message that goes stays as a *stored* one (the newest 30 per car). It is shown as *Permanent* (there now and never gone), *Sporadic* (comes and goes), *Pending* or *Stored* (gone again). A plugin that knows more sends an **object** instead of the text - `{"text": "...", "status": "permanent", "count": 4, "first": "2026-11-20T08:15:00Z", "odometer_km": 41200, "priority": 2}`: only `text` is required; `status` is `permanent` (also `static`, `confirmed`, `active`), `sporadic` (`intermittent`), `pending` or `stored` (`history`, `inactive`); `count` 1 … 99999; `first` the time of the first occurrence; `priority` 1 … 3. What the plugin says wins over what the app counted. A snapshot (`GET …/data`) still gives `code → text` | Home: "Vehicle messages" widget, Security page |
| `speed_kmh` | number | 0 … 450 | Home: car data |
| `outside_temp_c` | number | -60 … 70 | Home: car data |
| `battery_12v_v` | number | 0 … 30 (volts) | Home: car data |
| `battery_pct` | number | 0 … 100 (high-voltage battery of an electric car, a plug-in hybrid or a range extender) | Home: car data, the battery under the tank |
| `charging` | boolean | `true` = charging | Home: car data |
| `charge_power_kw` | number | 0 … 1000 | Home: car data (while charging) |
| `tyre_pressure_bar` | object `fl/fr/rl/rr → number/null` | 0 … 8 bar; `null` removes a wheel | Home: car data |
| `coolant_temp_c`, `oil_temp_c` | number | -40 … 200 (°C) | Home: car data |
| `cabin_temp_c` / `target_temp_c` | number | -40 … 80 / 5 … 40 (°C) | Home: car data |
| `climate_on` | boolean | `true` = climate control running | Home: car data |
| `heading_deg` | number | 0 … 360 | (stored, for plugins and trips) |
| `consumption_l_100km` | number | 0 … 100 (l or kWh per 100 km, from the car) | Home: car data |
| `consumption_kwh_100km` | number | 0 … 100 (kWh per 100 km, from the car): the electric part of a car with two energies; its fuel is `consumption_l_100km` | Home: car data |
| `service_due_days` / `service_due_km` | number | days / km until the car's own service; negative = overdue | Home: car data |
| `oil_change_due_days` / `oil_change_due_km` | number | days / km until the oil change; negative = overdue | Home: car data, vehicle messages |
| `plugged` | boolean | `true` = charging cable connected | Home: car data |
| `charge_limit_pct` / `charge_minutes_left` | number | 0 … 100 / 0 … 5000 | Home: car data |
| `charge_state` | text | one of `unplugged`, `plugged`, `waiting`, `charging`, `finished`, `fault`: what a wallbox does, in one vocabulary | Charging: wallbox card |
| `charge_session_kwh` / `charge_session_minutes` | number | 0 … 5000 kWh / 0 … 100000 min: the energy and the duration of the charge that runs or ran last, as the wallbox counts them | Charging: wallbox card, exact kWh of a booked charge |
| `charge_voltage_v` / `charge_current_a` / `charge_phases` | number | 0 … 1000 V / 0 … 1000 A (the current that flows) / 0 … 3 phases in use | Charging: wallbox card |
| `charge_current_limit_a` | number | 0 … 1000 A: the limit that is set on the wallbox | Charging: wallbox card |
| `charge_total_kwh` | number | 0 … 1 000 000 000 kWh: the counter of the wallbox over its whole life (it only grows) | Charging: wallbox card |
| `charge_temp_c` | number | -60 … 200 (°C): the temperature of the wallbox | Charging: wallbox card |
| `charge_mode` / `charge_fault` | text | up to 40 / 120 characters: the mode the wallbox is in, in its own word / what is wrong, in its own words (an empty text = nothing is wrong) | Charging: wallbox card |
| `parking_brake` | boolean | `true` = applied | Home: car data (when applied) |
| `lights` | object `name → boolean/null` | `true` = on; names `low_beam`, `high_beam`, `hazard`, `parking` (others as written) | Home: car data |
| `adblue_level_pct` / `adblue_range_km` | number | 0 … 100 / 0 … 50000 (exhaust fluid of a diesel) | Home: car data |
| `dpf_soot_g` / `oil_ash_g` | number | 0 … 500 / 0 … 2000 (grams: the soot in the particulate filter of a diesel, measured / the ash of the oil in it, which does not burn) | Home: car data (when ticked) |
| `dpf_regen_km_since` / `dpf_regen_h_since` | number | 0 … 100000 (km / hours since the filter was last burnt clean) | Home: car data (when ticked) |
| `dpf_regen_aborted` | number | 0 … 1000000: how many regenerations were interrupted | Home: car data (when ticked) |
| `dpf_soot_warn_g` / `dpf_soot_max_g` / `oil_ash_max_g` | number | 0 … 500 / 0 … 500 / 0 … 2000 (grams: the limits the car itself reports for its filter - soot from which it regenerates while driving, soot from which it asks for the workshop, the ash at which the filter is full); the soot filter tile and page use them instead of the person's own figures | Home: soot filter tile |
| `oil_level_pct` / `oil_warning` | number / boolean | 0 … 100 / `true` = the car asks to check the oil | Home: car data |
| `washer_low` | boolean | `true` = the car reports the washer fluid as low or empty | Home: car data, warning bar |
| `brake_pad_warning` | boolean | `true` = the car asks to check or change the brake pads | Home: car data, warning bar |
| `coolant_low` / `brake_fluid_low` | boolean | `true` = the car reports the coolant / the brake fluid as low | Home: car data, warning bar |
| `additive_level_pct` | number | 0 … 100 (additive tank of a diesel) | Home: car data, warning bar |
| `speed_limit_kmh` | number | 0 … 250, the limit the car currently reads | Home: car data |

### Cars with two energies (a plug-in hybrid, a range extender, petrol and gas)
A car whose vehicle data name a second energy has two levels, and each field means ONE of them: `fuel_level_pct` and `fuel_amount` are the **fuel tank** (litres, kg), `battery_pct` is the **battery** (its kWh are worked out with the size of the battery). The first energy of the car is the big figure on Home (with `range_km`), the second one the bar under it, with `electric_range_km` for a battery. A car with ONE energy keeps reading them as before (an electric car may deliver its battery as `fuel_level_pct` or as `battery_pct`). Charges and refuels are told apart: a charging session noticed from `charging` / `battery_pct` is an entry of the electric energy, a refuel noticed from `fuel_level_pct` one of the tank; in `POST …/refuel` the optional `"energy": "electric"` (or `"fuel"`) says which it was - the amount is then in kWh - and without it it is the first energy. `consumption_l_100km` is the consumption of the fuel, `consumption_kwh_100km` the electric one. Check `two-energies` in `features` first.

### Doors and windows
- **Names:** lower-case letters, digits and `_`, up to 32 characters, starting with a letter; at most 16 per object. Recommended names get a translated label: doors `front_left`, `front_right`, `rear_left`, `rear_right`, `trunk`, `hood`; windows `front_left`, `front_right`, `rear_left`, `rear_right`, `sunroof`. Any other name is shown as written.
- **Left/right** means as seen from the driver's seat looking forward, independent of the side of the steering wheel.
- **Only the names you send change.** Send a single door when it changes, or the whole set – both work. `null` removes a name.
- **A plugin can take one door or window instead of the whole object.** Next to `doors` and `windows` there are channels for the single ones that have a label: `doors.front_left`, `doors.front_right`, `doors.rear_left`, `doors.rear_right`, `doors.trunk`, `doors.hood` and `windows.front_left`, `windows.front_right`, `windows.rear_left`, `windows.rear_right`, `windows.sunroof` (in `claims` and in the interface choice of the settings; **not** keys of a delivery - you still send `{"windows": {"front_left": true}}`). A plugin that holds the whole `windows` blocks every window for the others; a plugin that holds one window blocks the whole `windows` (and that window) for the others - two plugins may hold different single windows. A name nobody holds stays open for everyone; one that another plugin holds is left out of your delivery and the answer says `"windows.front_left": "ignored (taken by <plugin>)"`. Every plugin that exists keeps working unchanged: it takes the whole object as before.
- **The same for one tyre:** the channels `tyre_pressure_bar.fl`, `.fr`, `.rl`, `.rr` take just that wheel. The delivery stays the object `tyre_pressure_bar`; a wheel another plugin holds is left out, the others are stored.
- Each value keeps **the time the car reported it**; the pages show "last signal 5 min ago". Send `measured_at` (an ISO time such as `2026-11-20T08:15:00Z`, or seconds since 1970) with the request when you know when the car really reported - then that time is kept, never a time in the future, and a value never gets an older time than it had. Without it the arrival counts, **but a value that is exactly the one already stored is no news**: sending the remembered values again (for example after a restart of Car Assistant or of the plugin) does not make the car look as if it had just reported. Values from bound Home Assistant entities carry the time Home Assistant gives (`last_reported` / `last_updated`). Values do not expire: if the car reports nothing while parked, send nothing – the last state stays with its age.

## Bigger deliveries
- **gzip:** every `POST` may send `Content-Encoding: gzip`. The limits count the **unpacked** size (a small file cannot blow up); a broken file answers `400 invalid_gzip`.
- **Track (drives)** – `POST /api/v1/vehicles/<id>/track`, up to 500 points per request, newest 50 000 kept per car:
  ```
  {"points": [{"ts": "2026-11-15T08:00:00Z", "lat": 52.5, "lon": 13.4, "speed_kmh": 30}]}
  ```
  `ts` is optional (default: now); the car's clock may be unset, so send the time you know. The newest point also becomes the car's current position and speed. Read back with `GET …/track?since=<ISO time>&limit=200`. **Trips:** a run of points with no gap over ten minutes becomes a trip in the log book (date, times, start/end place, distance, the route) once nothing new has come for ten minutes; two points are enough for a leg (a short way back from the shop), a run under 0.3 km or with a single point is left out - never before the ten minutes are over. What a plugin should send so that a drive is judged right: [How a drive becomes a trip](#how-a-drive-becomes-a-trip).
- **Raw signals** – `POST /api/v1/vehicles/<id>/signals` with `{"signals": {"kombi.odo_km": 52340, "pc.override": true, "old.name": null}}`. For values that have no field above (flags, diagnostics, anything specific to your car). Names: lower-case letters, digits, `_` and `.`, up to 64 characters; values are kept as text (up to 2000 characters); `null` removes one; at most 300 per car. The app **only keeps and shows** them (*Debug & log* page) and does not interpret them. Read back with `GET …/signals`. **Announced (not yet enforced):** a signal that no row of your plugin is connected to (a row with the channel *Disconnected* and exactly that name, see [Plugins](plugins.md)) is told once a day in the plugin's log; a later API version may accept free values only through such a row (names a row cannot have - with a dot, or longer than 32 characters - are not told and stay as they are for now). Nothing is refused today.
- **Events** – `POST /api/v1/vehicles/<id>/events` with `{"events": [{"type": "speed_sign", "ts": "2026-11-15T08:00:00Z", "text": "50", "value": 50, "lat": 52.5, "lon": 13.4}]}`: anything with a time and maybe a place (traffic signs read, town borders crossed, warnings). `type` is lower-case letters, digits, `_` and `.` (up to 40); `text` up to 200 characters, `value` a number, `lat`/`lon` together; up to 200 per request, the newest 2000 per car are kept. Read back with `GET …/events?type=speed_sign&since=<ISO time>&limit=200`.
- **Diagnostic scan** – `POST /api/v1/vehicles/<id>/scan`: the report of ONE scan of the control units (OBD2 or whatever the car offers); read back with `GET …/scans?since=<ISO time>&limit=20`. The app never talks to the car - the plugin does, and delivers what it read:
  ```
  {"ts": "2026-12-06T09:30:00Z", "odometer_km": 52340, "vin": "…",
   "units": [{"id": "01", "name": "Engine", "codes": [
       {"code": "P0420", "text": "Catalyst efficiency below threshold", "status": "permanent", "count": 3, "freeze": {"rpm": 2100, "coolant_temp_c": 88}},
       "P0171"]},
     {"id": "03", "name": "Brakes", "codes": []}],
   "values": {"battery_12v_v": 12.4, "rpm": 780}}
  ```
  `units` is required (1 … 64 control units): a unit with an empty `codes` **answered and is clean** - a unit that did not answer is simply not in the list. A code is a text or an object with `code` (letters, digits, `- . _`, up to 16, shown in upper case), and optional `text` (200), `status` (`permanent` - also `confirmed`, `active` -, `sporadic`, `pending`, `stored` - also `history`, `inactive`: the unit only keeps the code in its memory, the fault is not there now; the words of `warnings`), `count` (1 … 99999) and `freeze` (up to 12 `name → number` of the freeze frame). `values` (up to 24 `name → number`) are live values of the moment of the scan. Names with a unit at the end - `rpm`, `speed_kmh`, `coolant_temp_c`, `intake_temp_c`, `oil_temp_c`, `ambient_temp_c`, `load_pct`, `throttle_pct`, `fuel_trim_pct`, `fuel_level_pct`, `map_kpa`, `baro_kpa`, `voltage_v`, `battery_12v_v`, `odometer_km` - get a word in the language of the page and the units of the person; any other name is shown as written. `ts` is optional (default: now, never in the future), `odometer_km` and `vin` work as in `…/data` (the VIN is only compared). **The same `ts` is the same scan:** it answers `{"result": "duplicate"}` and is kept once. The newest 60 scans per car are kept. **The tab *Diagnosis* of the Security page is a diagnosis the person begins:** a button of your plugin with the command `scan` starts it, the tab waits for a scan that is stored AFTER that request (a plugin that reports its state is waited for as long as it keeps reporting, see *Progress and heartbeat* below; one that never does, ten minutes, then the tab says that the car did not answer) and then shows it - every fault marked *new* or *still there* against the scan before, in the window of its control unit; the scans before are listed as the history. Only the faults that are there now count (tile, dot of the tab, the message for a new code): a code with the status `stored`, and one that the scan before had and this one does not, stands in the list **Done / Hidden** of its unit. A unit may carry `info` (up to 24 `name → text`, 120 characters each) with what you read from it - `model`, `part_number`, `software`, `hardware`, `odx`, `serial`, `coding`, `manufacturer`, `protocol` get a word of the page, any other name is shown as written. A `name` from the standard list (`Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive`; any case) is shown in the language of the page with a symbol that fits. Look for `scan-report` in `features`. A button of a plugin may carry the command `scan` (see [plugins](plugins.md), *Commands to the car*): the app refuses it while the car says its ignition is off.

  **The app explains the codes itself** (feature `fault-catalog`): the titles, descriptions, possible causes and symptoms of the generic codes (`P0…`, `P2…`, `P3…`, `U0…`, `U3…`, `B0…`, `C0…`; English and German, other languages show the English text) come from a catalog that ships with the app ([OBDex](https://github.com/foerbsnavi/obdex), CC0-1.0, see `NOTICE.md`) - nothing is fetched at run time. The catalog is looked up with the first five characters of `code`, so `P0420-11` finds `P0420`; a code of a manufacturer (`P1…`, `B1…`, five digits and the like) is shown with its code and family only (and the words *No description for this code* when you sent no `text`), nothing is guessed. **You do not have to send a `text`:** when you do, it stays as additional detail (*Detail*) next to the title of the catalog - unless it already says that title; where the catalog has no entry, your `text` is the title. A `warnings` entry whose text is only its code gets the catalog title as well. **A NEW code** - one that was not in the scan before - is announced once (the message *Messages from the car* of the person's notifications, again only when it went away and came back); the first scan of a car is the baseline and is not announced, a scan older than two days is no news.

  **Clearing the fault memory** (feature `clear-faults`): a button with `"command": "clear_faults"` (see [plugins](plugins.md), *Commands to the car*) appears on the tab *Diagnosis* in the window of each control unit that has codes in the result of the diagnosis that was begun. The app asks first - in a warning window whose *yes* button works after three seconds -, only sends while the car does not say its ignition is off, at most 6 commands a minute, and writes a line in the log of the plugin; your route gets `{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "en", "unit": "7E0", "expect": 2}` - `unit` as your scan named it, `expect` the number of codes the person saw. The safety stays with the plugin: answer `{"ok": false, "message": "…"}` when `expect` does not match what the unit reports now, and deliver the next scan afterwards - the tab waits for it.
  **The fault texts of ONE car** (feature `fault-catalog-plugin`): a plugin that knows the codes of the manufacturer can deliver them, once per version of its list: `POST /api/v1/vehicles/<id>/fault-catalog` with `{"version": "2", "entries": [{"unit": "01", "num": "12AB34", "code": "B1630-02", "en": "Short circuit to ground", "de": "Kurzschluss nach Masse"}]}`. `unit` is the `id` of the control unit as in the scan, `num` the number the unit reports (hex digits, up to ten; `0x` and spaces are removed, small letters become capitals) - **the same number can mean something else in every control unit, so the pair is the key.** `code` (the code a person reads) is optional, `en` and `de` are optional but one of them is needed (up to 160 characters; the other language is the fallback). Up to 20,000 entries per car, the body up to 4 MB after unpacking - and it may be sent gzipped (`Content-Encoding: gzip`). The list REPLACES the one of the car; an empty `entries` removes it; a wrong entry gives `422` and nothing is stored. `GET /api/v1/vehicles/<id>/fault-catalog` answers `{"version", "entries", "updated"}` (`null` / `0` without a list) - send the list only when the version there is an older one. **In the scan** a fault may carry `num` (and then needs no `code`: the code is the one of the list, else the number itself): the app looks up `(unit, num)` in the list of THIS car first and shows its text in the language of the page (the other language when one is missing; what you sent as `text` stays as *Detail* unless it says the same); what the list does not know is explained by the generic catalog as before. The list belongs to that car and to the plugin that sent it: it goes when that plugin is removed, and it is part of the backup of the car. **The page says where every text comes from:** a badge and the line *Source of the text* on each fault (*Fault list of the plugin …, for this car only* / *General fault catalog (OBDb)* / *Text sent by the plugin*), the tile of the scan says *Read through <plugin>*, and the card of the plugin shows that it reads the control units and which list it brought.

  **Quick search, one control unit, partial reports** (features `scan-modes`, `scan-partial`): a button with `"command": "scan"` may carry `"mode": "quick"` (ask the gateway only) or `"full"` (every control unit; also what a button without `mode` means) - the app shows *Full search* and *Quick search* when the plugin offers both, and sends `mode` in the call. A button with `"command": "scan_unit"` reads ONE control unit again: it is on every control unit of the Diagnosis tab and the call carries `unit` (the `id` as in the scan; no `expect`, nothing is cleared). The report of such a reading is sent with `POST …/scan` and `"partial": true`: the control units it names replace their old reading, **the ones it does not name keep what the scan before said** (they are not "fault gone"). A plugin that cannot read a unit again after `clear_faults` simply sends nothing: the tab then says *Clear command sent - not confirmed yet*; with a partial report of that unit the result is shown, and a fault that is no longer there goes into the archive of the unit. Add the buttons only if your plugin understands `mode` and `unit`. The app shows when a kept unit was really read (`read_ts` on the unit in `GET …/scans`, the time of the scan that read it), and on the scan tile "4 of 23 control units read". Two numbers of one unit with the same code stay one row with `entries` (how many numbers it stands for).

  **How far the diagnosis is** (feature `scan-state`): a diagnosis the person begins takes minutes - the car has to be in touch first, then the control units are read one by one. A plugin can say how it goes: `POST /api/v1/vehicles/<id>/scan-state` (the same token as for the scan), at every change and at most every five seconds:
  ```
  {"state": "waiting", "expected_in_s": 72, "interval_s": 120}
  {"state": "reading", "phase": "dtc", "n": "3/11",
   "units": [{"id": "7E0", "name": "Engine", "state": "read", "codes": 2}, {"id": "7E1", "name": "Transmission", "state": "reading"}]}
  ```
  **Every key is optional** (unknown keys and wrong types are ignored; the answer is `{"ok": true}`, a body that is no object gets `422`). Only the newest word is kept, and it counts only for the diagnosis that was begun BEFORE it arrived - a word from before it, or one sent while a fault memory is being cleared, is ignored. `state`: `waiting` (the request is there, the car is not in touch yet: the tab shows a clock, *Waiting for the car*), `reading` (the car took the job - also what the app takes for a missing or an unknown state: *Diagnosis running*, with the control units as they come), `done` (everything is read, the report follows) and the ends that bring no result - `no_contact`, `refused`, `aborted`, `cancelled`: the tab stops waiting at once, says why and offers the button again. `expected_in_s` (0 … 3600): the seconds until the car is expected to be in touch, as of the moment you send - the browser counts down from it (`"overdue": true`: the contact did not come, the clock shows dots). `phase` (`ids` - looking for control units, `dtc` - reading the fault codes, `ident` - reading the device data) and `n` (`"3/11"`, or a number) say what is being done. `units` (up to 64): `id` as in the scan, `name` (a standard English name is shown in the language of the page, with its symbol), `state` (`pending`, `reading`, `read`, `failed`) and `codes` (how many were found so far). `since` and `interval_s` are accepted and not shown. The result is still the scan: **the report of `POST …/scan` always ends the wait.** Send the word only when `scan-state` is in `features`; *Start diagnosis* and *Run diagnosis again* are the same request for you.

  **Progress and heartbeat** (feature `scan-progress`; all keys optional, unknown keys are ignored - only send them when `features` names `scan-progress`): `POST …/scan-state` may also carry `"reason"` (a code of up to 32 characters: `adapter_busy`, `ignition_off`, `no_gateway`, `timeout`, `user_driving`, `unit_refused`, `bus_error`; the tab shows the words for these and the code itself for any other), `"progress": {"done": 7, "total": 20}` (shown as *7 of 20 control units*) and `"heartbeat": 10` (seconds, 1 … 900: how often you say a word while you work; `interval_s` counts the same). **How the app waits:** after the request it says *Request sent*; your first `scan-state` makes it *Request taken up* / *Diagnosis running*. A plugin that has reported for an earlier request and says nothing at all for 3 minutes after this one is shown as *Not taken up* ("the plugin has not asked for it yet"); one that reported and then falls silent for 3 minutes (or twice its `heartbeat`, plus the `expected_in_s` of a `waiting` word) is shown as *The plugin stopped reporting*; one that keeps reporting is waited for up to 30 minutes (10 for a `quick` search). A plugin that never sends `scan-state` is waited for 10 minutes as before. The report of `POST …/scan` still ends the wait at any time - also after the tab gave up. When a plugin stops, the control units it had named with `state: "read"` in its last word are shown as *Read so far - incomplete* (never stored as a scan). The app keeps a **request log** per car (who asked, the state of the car - ignition, speed, a running trip -, when the plugin took it up, how it ended and why) for 90 days / the newest 200; it is part of the backup of the car and visible to people who may manage on the Diagnosis tab. Nothing of this is required of a plugin.
- **Trip computer values** – `POST /api/v1/vehicles/<id>/trip-summary` with `{"ts": "2026-11-15T08:30:00Z", "distance_km": 12.5, "consumption_l_100km": 8.2, "avg_speed_kmh": 26, "minutes": 28}` (all optional, at least one). The values of the car's own trip computer are given to the trip that ended within 20 minutes of `ts` (shown on the trip card and the trip page); when that trip is not made yet they wait up to 3 days for it. Send it when the ignition goes off.
- **Refuel** – `POST /api/v1/vehicles/<id>/refuel` with `{"date": "2026-11-15", "odometer_km": 52340, "amount": 41.5, "price_total": 72.3, "full_tank": true}` (all optional; `amount` in litres or kWh; `energy`: `fuel` or `electric` - for a car with two energies, which one it was). Use it when the car noticed that the tank jumped. It becomes an entry of the fuel log marked `api:<plugin name>`; if the log already has an entry for that day and mileage (within 5 km) nothing is added. Never invent an amount - leave it out when you do not know it, a person completes the entry.
- **Entries of an integration page** – `POST /api/v1/vehicles/<id>/modules/<integration>/<page>` (the integration must be installed and running) with `{"rows": [{"values": {...}}, {"id": 5, "values": {...}}], "delete": [7]}`: an entry without `id` is added, one with an `id` is changed (fields marked *once* keep their first value), `delete` removes entries. Values are checked exactly like in the form; one bad value rejects the whole request (`422`). At most 500 items per request. This is how a plugin delivers, for example, the control units of the *Coding* integration.

  **Giving a request back** (feature `scan-withdraw`): when the order of the person ran out in the plugin (nothing picked it up, the ignition went off, the control unit refused), the plugin says so with the same call: `POST /api/v1/vehicles/<id>/scan-state` with `{"withdraw": "clear_faults" | "scan" | "all", "reason": "up to 120 characters"}` (`reason` is optional). The Diagnosis tab then says *Clear command not carried out* (or *Diagnosis not carried out*) and asks to read again, instead of *not confirmed yet*. Only a request that is still open can be given back: a result that came is never taken back, a word nobody knows or nothing open of that kind is ignored (the answer is `{"ok": true}` all the same). Without a plugin, the app ends a clearing nothing came back for after 6 hours (*No confirmation received*), and a person who may manage can *Discard* the request. Send `withdraw` only when `features` names `scan-withdraw`.


## How a drive becomes a trip

Car Assistant makes the trips itself. A plugin only delivers **positions** (`POST …/track`) and, when it knows it, the **ignition** (`POST …/data` with `ignition`). What the app does with them - and what a plugin has to send so that a drive is judged right:

| | |
|---|---|
| **A point** | `lat`, `lon` and the time of the fix as `ts` (an ISO time with zone, `2026-11-15T08:00:00Z`; a time without a zone counts as UTC); `speed_kmh` when known. The time the car **measured** the point, not the time of the request. Send every point **once** (doubles are not sorted out). |
| **How often** | While the car moves, a point every few seconds up to once a minute is plenty. A gap of more than **ten minutes** ends a drive - a tracker that reports only every ten minutes or less often makes no trips. |
| **Order** | Points are put in the order of their times, so they may arrive in batches (up to 500 per request, newest last). Collected a drive offline? Send it **in one go**: a drive that a request leaves older than ten minutes is a trip already, and the points that follow in the next request make a second one. Thin a long drive out (a point every 10 s is plenty) so it fits. |
| **Late start** | A car that had no connection at the start sends the first minutes afterwards (up to **3 days** later, see *Resending after a gap*). Points that lie right before a trip that was made already (gap of at most ten minutes) **move the start of that trip back**: start time, start place and distance are corrected. Keep the original `ts` of every point. |
| **The end of a drive** | Ten minutes without a new point - or **at once** when the ignition is reported off after the last point (`ignition: false`, with `measured_at` when you know when it went off). |
| **The ignition** | `true` = the car is switched on (running or ready to drive), `false` = off (key out, stand-by). Send it **when it changes**, not with every position. It sets *parked since* on Home, and it closes the drive at once. So report the **real ignition** (the key), never the engine speed, a start-stop engine (it stops at every red light) or a connection that drops: each `false` after a point ends the drive, and one drive becomes several trips. Report `false` only after the car has stayed off for a minute or two - with `measured_at` = when it went off. |
| **A stop** | Reports that keep coming from within 250 m of one place for 15 minutes or more (a phone that is taken into a shop) are a **stop**: the way there and the way back are two trips, the time in between is in neither. |
| **Parked** | Do not send positions of a parked car (or send `ignition: false` with them): the jitter of a few metres would keep a drive open. |
| **What is left out** | A drive of less than 0.3 km or of a single point (two points are enough for a short leg). |
| **Do not guess** | No "last known" position repeated, no fix without a GPS signal: send nothing rather than something wrong. |

A trip appears when its drive is over. Place names come from the map lookup when the person allowed it; consumption and the average speed come from the trip computer of the car (`trip-summary`), not from the positions.

## Say who is sending (optional)

A trip that a plugin recorded says **who recorded it**: *Recorded by Example car 8.1 from the position of the car*. The app knows the plugin from the **token** and the version from the **package that is installed** (what an *Update* changes) - a plugin that is installed from a source has nothing to do.

A program that is updated **apart from its package** (a program in the car, a script on a Raspberry Pi) can say which version it really runs, in a header of the request:

```
X-Plugin-Version: 8.1
```

- Letters, digits and `. _ + ~ -`, up to 40 characters. Anything else is **ignored** - a wrong header never costs a delivery, and an older Car Assistant simply does not read it (look for `plugin-version` in `features` of `GET /api/v1`).
- The version a plugin sends wins over the installed one. A token that belongs to no package (a script with a token made under *Connections*) is named by the name of the token.
- The name is on every trip the plugin records **from then on**: *yesterday 8.0, today 8.1* can be read from the trips themselves. A trip made before keeps what it said. When a plugin is updated while the car drives, the trip says both (`Example car 8.0 → Example car 8.1`).
- Today only `…/track` reads the header (the trips say it); every other request ignores it, so a program may send it with **all** its requests and does not have to remember where.

## Towards the vehicle: one switch (first step)
Everything above flows **from** the plugin **to** Car Assistant. The only thing that flows the other way is a small set of switches the dashboard sets and the plugin only **reads**. The first one is **debug**:
```
GET /api/v1/vehicles/<id>/control   →   {"ok": true, "control": {"debug": false, "interval_s": 120}}
```
Every `POST …/data` answers with the same `control` object, so a plugin that reports regularly does not need to poll separately. The switch is set by a person in the dashboard (*Car → More → Plugins → Logs of the plugin*). The same page sets `interval_s` (30, 60, 120, 180 or 300; default 120): how often the person would like the plugin to report. It is a request - a plugin may report faster while driving and slower when parked.

While **debug is on**, the plugin should send its log lines:
```
POST /api/v1/vehicles/<id>/logs
{"lines": [{"level": "debug", "message": "CAN frame 0x3C0 decoded"}, "plain text lines work too"]}
```
`level` is `debug`, `info`, `warn` or `error` (default `info`), `ts` is optional (ISO time), `message` up to 8000 characters (a line is never cut; longer text goes into several lines), optional `"kind": "traffic"` (since 0.8.21: what goes back and forth - such a line is kept even while debug is off, every other line only while debug is on), up to 50 lines per request. **While debug is off the answer is `409 debug_off` and nothing is kept (except lines of `kind: traffic`)** – a plugin must not send logs then. The dashboard keeps the newest lines **per plugin** (default 1000; *Settings → System → Plugin logs* sets it, the oldest go first), shows them on the *Debug & log* page (filter per plugin) and deletes them when the plugin is removed.

## Sending lean: one call, small answers, no polling
A plugin that reports every minute (or every 30 seconds while driving) pays for every call with its headers, so the cost is the NUMBER of calls, not the size of the values. Four optional features cut it down; look in `features` before you use one.

**The rhythm.** Follow `control.interval_s` (30, 60, 120, 180 or 300 seconds; the person sets it per car, default 120): about **60 s** while the car is parked or idle, **30 s** while driving, never faster than the app asks. Send **only what changed** since your last delivery (keep the last sent value per field), send a **status as a time stamp or a number** (`"since": "2026-12-01T08:00:00Z"`, not a sentence that changes every minute), and send nothing at all when nothing changed. Keep the connection open (keep-alive) and gzip a body only when it is over about 500 bytes.

**One delivery for everything** (features `batch` and `batch-1`): `POST /api/v1/vehicles/<id>/batch`
```
{"seq": 41, "t": "2026-12-01T08:00:00Z",
 "data": {"battery_pct": 71, "odometer_km": 52340},
 "signals": {"kombi.odo_km": 52340, "old.name": null},
 "settings": {"mode": "fast"},
 "events": [{"type": "speed_sign", "ts": "2026-12-01T07:59:50Z", "value": 50}],
 "track": [["2026-12-01T07:59:30Z", 52.5, 13.4, 30], [null, 52.51, 13.41]]}
```
Every part is optional. Each part goes through **the same function as its single endpoint** (`data` = `POST …/data`, `signals` = `POST …/signals`, `settings` = the `values` of `PUT …/plugin-settings`, `events` = `POST …/events`, `track` = `POST …/track`; the same checks, limits, field claims and rules of the person), so what is valid there is valid here. `seq` is your own whole number; it is only given back. `t` is the time of the package: it becomes `measured_at` of the `data` part when that has none. `settings` is a **diff**: only the keys that changed, merged into your own settings (a key you leave out keeps its value). A `track` point is `[t, lat, lon, speed_kmh]` (`t` may be `null` = now, `speed_kmh` may be left out) or an object as for `POST …/track`. The parts are applied in the order `data`, `signals`, `settings`, `events`, `track`, **each on its own**: one bad part blocks nothing.
```
{"ok": true, "seq": 41, "parts": {"data": 200, "settings": 422}, "errors": {"settings": {"error": "invalid_value", "message": "…", "fields": {…}}}}
```
`parts` gives the status each part would have had as a single call (`200`; `204` for an empty part that was skipped; `403`, `404 no_plugin`, `422`, `429` as there). `errors` is only there when a part failed. The HTTP status is `200` whenever the body could be read (`ok: true` means "understood", look at `parts`); a body that is no JSON object, a bad `seq`, or a token that may not use the vehicle is answered like any call (`400`, `422`, `403`). The answer carries the header `X-Control: interval_s=60; debug=0`, so you do not need `GET …/control`. **Limits:** 400,000 bytes unpacked (a gzipped body is allowed, `Content-Encoding: gzip`), 500 track points, 200 events, 300 signals per car; the settings part counts against the 30 settings writes a minute. Track points and events with a time of their own that a batch has stored already are not stored twice when it is resent (feature `batch-history`, see *Resending after a gap*); do not resend parts that were accepted (`200`) all the same.

**Smallest answer** (feature `minimal-answers`): send `Prefer: return=minimal` (or add `?compact=1`) to `POST` data, track, events, logs, signals, trip-summary, refuel, scan-state, `PUT` plugin-settings and batch. A success then answers **`204 No Content` without a body**, with `Preference-Applied: return=minimal` and - where the long answer had it - what the app asks of you in one header: `X-Control: interval_s=60; debug=0`. A batch answers `204` only when every part went through (the header `X-Seq` repeats your `seq`); otherwise you get the JSON above. **Errors always keep their JSON body.** Without the request nothing changes. The scan report, the fault catalog and the entries of integration pages are not shortened.

**Do not poll what has not changed** (feature `etag`): `GET …/control`, `…/plugin-settings`, `…/rows` and `…/data` answer with a weak `ETag` (a hash of the answer) and `Cache-Control: no-cache`. Send it back as `If-None-Match` and the app answers `304 Not Modified` without a body while nothing changed. Nothing secret is behind these: a password is only ever `***` or empty, and `…/connection` (the access token) never has an ETag. Since every delivery already carries the control, you need `GET …/control` hardly ever, and `GET …/plugin-settings` only when the person may have changed something (then ask with `If-None-Match`).

**A write that changes nothing is silent.** `PUT …/plugin-settings` with the values that are already stored writes nothing, leaves no line in the log of the plugin and does not refresh open pages. The answer stays as it was (`changed` lists the keys you sent) and has `"unchanged": true` added. Still, send only the diff.

**What the app counts.** The tab *Data traffic* of the Plugins page has a card *By call*: the 8 calls that cost the most in the last 30 days, each with its share, its size per 100 km and its number of calls. Calls are counted under the route template (`POST /vehicles/{vehicle_id}/batch`), never with a real number in it.

## Resending after a gap
A plugin that was offline (a tunnel, a car without a connection) can send what it measured meanwhile once it is back. Everything here is optional and additive; look for `batch-history` in `features` before you use it. The old calls and shapes work exactly as before.

**`history`** is one more part of the batch: a list of `[t, name, value]`, each value with the time it was MEASURED (ISO time or seconds since 1970; up to 500 entries).
```
{"seq": 42,
 "history": [["2026-12-01T07:40:00Z", "fuel_level_pct", 61],
             ["2026-12-01T07:41:00Z", "kombi.odo_km", 52338],
             ["2026-12-01T07:42:00Z", "kombi.odo_km", 52339]],
 "data": {"fuel_level_pct": 60}}
```
A `name` that `POST …/data` knows is a **field** (it goes through the same checks, the field claims of other plugins and the rules of the person; a field another plugin has taken is ignored for that entry), any other `name` is a **signal** (`null` is not allowed here). Each value is stored with its measured time, and the value that counts as the current one is the one with the **newest measured time**: an old resent value never overwrites a newer one, whatever the order in the list or the order of the batches. Entries are put in time order for you.

- **Duplicates.** Send a `seq` that only ever grows (per car and plugin; keep it when you restart). A batch whose `seq` is not higher than the last one the app took is answered `200 {"ok": true, "seq": 42, "duplicate": true, "parts": {}}` and stores nothing - so you may resend a batch whose answer you did not get. The last `seq` survives a restart of the app. Without `seq` there is no check. **Two senders, one token** (for example the car's own program and the plugin's service): add `"source": "car"` (1 to 16 characters of `a-z 0-9 _ -`); each `source` has its own count, so the smaller number of one sender is never taken for a duplicate of the other. Without `source` the count is per car and token as before. The answer to a duplicate always has a body, also with `Prefer: return=minimal`.
- **Track points and events** of a batch with a time of their own (`ts`) that are stored already (same time and place / same time, type and place) are not stored again, and they may come in any order.
- **Limits.** Entries older than **3 days** are ignored (feature `history-3d`; it was 24 hours before) and counted: `"ignored_old": 3` in the answer (and the header `X-Ignored-Old`). A time more than 5 minutes ahead is taken as the time of arrival (`history.clamped`). An entry that is refused (a value out of range, a bad name) is counted in `history.rejected` and blocks no other one; a `history` that is no list of `[t, name, value]`, or has a bad time, is answered `422` for the whole part.
```
{"ok": true, "seq": 42, "parts": {"history": 200, "data": 200}, "ignored_old": 0, "history": {"entries": 3, "ignored_old": 0, "clamped": 0, "rejected": 0}}
```

## Every channel is open to every plugin

A plugin can take any channel: every channel of the table above can be chosen in the interface list of the settings (grouped, with an icon and an example value), can be named in `claims`, is offered to Home Assistant bindings and is shown on the connection map. A channel that is added later appears in all of these at once; this is a promise of the app, kept by tests.

## Read back
```
GET /api/v1/vehicles/<id>/data   →   {"ok": true, "data": {...}, "updated": {"doors": "2026-11-13T18:00:00+00:00", ...}}
```
The same shape as the POST body plus the arrival time of each value – to test a plugin.

```
GET /api/v1/vehicles/<id>/rows   →   {"ok": true, "rows": {"soot": {"raw": "1580", "value": 15.8, "unit": "g", "channel": "", "updated": "2026-12-15T10:00:00+00:00", "error": ""}}}
```
The rows of THIS plugin (its settings of the type `items`, see [plugins](plugins.md)) as values, per row id: `raw` what was sent, `value` after the conversion the administrator wrote, `unit`, `channel` (empty for a row without a channel: the raw value is then the free signal named like the row id, converted at the read) and when it arrived. A token that belongs to no plugin gets `404 no_plugin`. Listed in `features` as `rows`.

## Other endpoints
- `GET /api/v1` – checks the token; returns `version`, `connector` and the accepted `fields`.
- `GET /api/v1/vehicles` – the vehicle this token may use.
- `GET /api/v1/vehicles/<id>/connection` – the access token of the account the person logged in with in a set-up step of type `oauth`, renewed by the app first when it ends within a minute (`?step=<id>`, `?renew=1`). Answers `404 not_connected`, `409 login_required`, `502 provider_unreachable`. See [plugins.md](plugins.md#the-set-up-flow-setupflow).

## Answers and errors
Success: `{"ok": true, "result": {"odometer_km": "stored", …}, "control": {"debug": false, "interval_s": 120}}`. Errors have the form `{"error": "<code>", "message": "…"}`: `401` token missing/invalid, `403` token not allowed for this vehicle, `404` unknown vehicle, `400` body is not JSON, `413` body too large, `422` invalid value (the message names the field), `409` debug logs sent while debug is off.

## Good practice for plugins
- Send on change, and not more often than every few seconds. Do not repeat unchanged values endlessly.
- Send only what the car really reports. Never send guessed or fake values.
- Map your car's own signals to the standard names above; keep car-specific details inside your plugin.
- One plugin per car; use *New token* if a token was exposed.

## Example
[`docs/examples/push_data.py`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py) – Python standard library only. The same works with `curl`, Node, a Home Assistant `rest_command` or a microcontroller.

## Stability and compatibility (a promise to everyone who writes plugins)
People write their own plugins and integrations, so **what works today keeps working**. The rules:

- **`/api/v1` is frozen.** Inside `v1` existing fields, their meaning and the answers of existing endpoints do not change in a way that breaks a plugin. Only **additions** happen: new optional request fields, new keys in answers, new endpoints, new allowed values. A plugin must **ignore keys it does not know** in answers.
- **One interface, one plugin.** A plugin may *take* fields for itself on a car (the Home Assistant plugin does it for what a person binds; any plugin can by `claims` in its `plugin.json`). While that plugin is on, every other source of that car is ignored for those fields: the answer of `POST …/data` says `"range_km": "ignored (taken by <plugin>)"` for each of them and the rest of the delivery is stored as usual. Nothing is taken by itself: a field nobody took is open to every plugin.
- **Two sources, one field.** Whoever sends a field with `measured_at` is judged by that time: a measurement **older** than the stored one never replaces it (a slow plugin cannot push the car back to an older state), the same moment goes to the one that arrived last. Without `measured_at` the arrival counts.
- **Features.** `GET /api/v1` also returns `features`, names of newer abilities: `measured_at`, `plugin-settings`, `oil-change` (`oil_change_due_*`), `trip-summary`, `position-names` (`position.street` / `position.place`), `refuel-notify` (a refuel without an amount is announced), `connection` (the access token of a login with an account), `warning-details` (a message of `warnings` as an object with status, count, first time and odometer reading). `two-energies` (the fields `electric_range_km` and `consumption_kwh_100km`, and `energy` of `refuel`: see *Cars with two energies*), `plugin-version` (the header `X-Plugin-Version`: see *Say who is sending*), `scan-report` (`POST …/scan`), `fault-catalog` (the app explains the generic fault codes itself), `clear-faults` (the command `clear_faults`), `scan-state` (`POST …/scan-state`: how far the diagnosis is), `items-headers`, `scan-withdraw` (headings and up to 60 own entries in an `items` setting), `scan-partial` / `scan-modes` (partial reports, quick search, `scan_unit`), `fault-catalog-plugin` (`POST …/fault-catalog`: the fault texts of one car), `scan-progress` (`reason`, `progress`, `heartbeat` in `scan-state`). Check the name before you use the ability.
- **Look before you send.** `GET /api/v1` returns `version`, `api` and `fields` (what this Car Assistant accepts). An older Car Assistant answers an unknown request field with `422 unknown_field`, so a plugin that wants to use a newer field checks that it is listed in `fields` first (example: `measured_at`).
- **Nothing is changed or removed silently.** A function that is to change, be replaced or go away is first **announced as deprecated**: in the changelog, in these documents (a *Deprecated* note with the date it will be removed and what to use instead) and - where a request is concerned - with the answer headers `Deprecation: true` and `Sunset: <date>`. The replacement exists **when** the announcement is made.
- **Notice period.** A deprecated function keeps working, unchanged, **for a stated time after the announcement** and is only then removed. **Fixed periods are set with the official release 1.0** (while Car Assistant is in Beta, 0.x, we announce every such change in the changelog and keep the old way working as long as we reasonably can, but we make no fixed promise yet). Security fixes are the one exception (shorter, with the reason named).
- **Breaking changes** only come in a **new API version** (`/api/v2`); how long `v1` then stays available is set with 1.0, too.
- **The package file (`plugin.json`)** follows the same rules: new keys are optional, old keys keep working; keys an older Car Assistant does not know are ignored, so one package can serve several versions.
- **Backups:** every older backup format stays restorable ([backup](backup.md)).
- **Beta (0.x):** we keep to the principles above already (nothing silent, additions only, announce first), so that plugins written now do not have to be rewritten at 1.0. The fixed periods follow with 1.0.

**Currently deprecated:** nothing. When something is announced, every answer that touches it carries the standard HTTP headers `Deprecation: true`, `Sunset: <date>` (when a date is set) and a `Link` to this section, and a `POST` answer that used a deprecated field lists it under `deprecated` (`field`, `since`, `sunset`, `use`). These headers are only a label that says "this will change - see the docs"; the function keeps working. Test a plugin against a current Car Assistant and look at the headers of the answers.

*For the maintainers:* any change to the API or the package file is checked against this list before it is merged (see `CLAUDE.md`).

- `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` - the entries of a page of an installed, running [integration](integrations.md) of this car (for example the stations of the web radio), in their order. `secret` fields (access codes) are never part of it.


### Values over time for the big chart: `POST /api/v1/vehicles/{id}/series`

For a `chart` page of an integration ([integrations.md](integrations.md)). Body: `{"samples": [{"series": "engine.temp", "t": 1767000000, "v": 88.5, "drive": 12}]}` - `series` a-z, digits, `_` and `.` (a letter first, at most 64), `t` Unix seconds (not in the future), `v` a number, `drive` optional (a whole number; where it changes the chart draws a cut mark). Up to 5000 samples per call; a sample with the same `series` and `t` replaces the earlier one; at most 50000 samples per series and 60 series per car are kept (the oldest go first). Answer: `{"ok": true, "stored": n}` (bad samples are skipped and not counted); the feature name is `series` in `GET /api/v1`.
