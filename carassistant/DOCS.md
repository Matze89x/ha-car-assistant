# Car Assistant

<!-- release:start -->
**0.9.22 Beta** - The public test version. Please try it and report what you find.
<!-- release:end -->

**Drive · Log · Go** – the logbook and dashboard of your cars, fully local.

## First steps
1. Open **Car Assistant** in the Home Assistant sidebar. Nothing has to be set up for that.
2. Add your first car (or pick a demo car - **Combustion**, **Electric** or **Hybrid** - to look around with made-up data; delete it any time).
3. Follow the *Get started* list on Home: odometer, vehicle passport (scan or complete), first fill-up, a service entry, an appointment, connect the car. A line leaves for good as soon as you open it once or its step is done.

More cars: *Settings → Vehicles → Add vehicle*; a **Switch vehicle** menu then appears at the top.

## Requirements
- Home Assistant OS or Supervised with **Supervisor 2024.01 or newer** (Home Assistant 2024.1 or newer) on a **64-bit** system (`aarch64` or `amd64`).
- An up-to-date browser, because the pages use current web functions: **iPhone / iPad / Mac from iOS or Safari 16.2**, **Android and desktop from Chrome / Edge 111**, **Firefox from 121**. Older versions show the pages broken (an iPhone 7 or older stays on iOS 15 or lower: partly or not at all). Web-push notifications on an iPhone need iOS 16.4 and the app on the home screen.
- Details and the table: [System requirements](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/install.md#system-requirements).

## What it does
- **Per car:** vehicle passport with equipment, fuel or charging, service, appointments, tasks, parts, tyres, modifications, files (folders, upload, camera, zip), trips with km counters, the manual, photos and videos. Everything works for combustion, hybrid and electric cars.
- **Quick entry:** tap the odometer on the dashboard to type the number or photograph the cluster; *Scan receipt* on the fuel page fills in a fill-up from a photo of the receipt (date, station, fuel, amount, price, total, odometer). Read on your own server, never stored, no plugin needed. *Scan registration certificate* in the vehicle form fills in the empty fields of the passport from a photo of the German registration certificate (Fahrzeugschein) - what is written already stays.
- **Reminders:** maintenance, appointments and your own reminders; open points show as a dot on the tab. Notifications go to your phone through your own Home Assistant notify service, per user. **What is offered:** under *Settings → User → Notifications* a car only offers the messages it can really tell - judged by what its plugins and entities delivered (no tyre message without tyre pressures, no open-door message without door data); what you enter yourself (maintenance, appointments) is always there. **Low tank / battery:** you choose the level per car under *Settings → User → Notifications* (in per cent and / or as a range; empty = the yellow level of the car). You are told **once**, as soon as the car reports a level at or below it, and again only after the level was back above it by a margin (5 percentage points, or a fifth of the range) - for example after refuelling.
- **Plugins and integrations:** a plugin connects anything outside (a car, a cloud account, a web service) through the Plugin API; an integration adds pages (for example coding values or a fuel additive reminder). Both are installed from *sources*: the standard source is there from the start and you can add your own. They are read by the daily look for updates (until you switch it off) and when you use them; nothing updates on its own unless you switch that on.
- **Units and currency:** one choice for the whole app under *Settings → System → Region* (km / miles, litres / gallons, mpg, psi, any currency). Everything is stored in base units, so you can switch back and forth.
- **Languages:** English, German, Polish and French built in; more languages are plain files.
- **Notifications and web apps per car:** *Settings → Car* turns notifications on for the device you use; *Settings → User* has a start link per car for a home screen web app.
- **MCP access for Claude:** *Settings → System → MCP access* (off by default) lets Claude read and, if you allow it, correct your records. It needs a user, your external https address and the open port of the app - not MQTT. How to set it up: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/mcp.md
- **Backup:** one car or the whole system, each on its own.

## Configuration
Open the app (*Settings → Apps → Car Assistant*) and its *Configuration* tab.

| Option | Meaning |
|---|---|
| `log_level` | How much the app writes to its log (the *Log* tab in Home Assistant). `warning` (default) = errors and warnings, `error` = only errors, `info` adds what the app does (start, connections, updates, backups, the lines it writes for plugins), `debug` one line for every page request and every delivery of values - never a value, a token or a name. Use `info` or `debug` only to find a problem, then switch back. [More about the logs](https://matze89x.github.io/ha-car-assistant/logs.html) |
| `rights_reset` | The way out when the user rights went wrong: switch on and restart. Once, everybody is an administrator again, *Rights management* is off, and from outside only the owner of Home Assistant can still sign in. Off by default; switch it off again afterwards. |
| `mqtt_sensors` | No longer needed - kept only so that existing configurations stay valid. The sensors in Home Assistant (MQTT) are on by default whenever a broker is found and are switched in the app (*Settings → System*). |
| `mqtt_host`, `mqtt_port`, `mqtt_user`, `mqtt_password` | Only for your own broker. Empty = the broker of Home Assistant (for example the Mosquitto app), found automatically. |

Everything else (language, units, notifications, the external address, fuel prices) is set inside the app under *Settings*.

If a browser fills the *user name* field with an old login, empty it before saving: Home Assistant draws this page, the app cannot switch the autofill off.

## Who can reach Car Assistant
- **Through Home Assistant** (the panel in the sidebar): always works, nothing to set up, no login needed. Everybody who can open the panel there may do everything in Car Assistant (and so may everybody who signs in from outside: there are no administrators and no users) - until you switch on *Rights management* (*Settings → System → User management*): on the first switch-on every user already added is an administrator, the owner of Home Assistant always is, and whoever is not added sees no car until they are given one.
- **Directly** (a browser on `http://<Home Assistant address>:<port>`, a reverse proxy, a tunnel, a phone): needs a **port** and a **user**.
  - **Port:** empty by default, which means no direct access. Enter any free port of your choice under *Network* in the *Configuration* tab. If it is used by something else, the app does not start: pick another.
  - **User:** create your own under *Settings → User* (or in the short setup step after your first car), everybody else's under *Settings → System → User management*: name and password (with *Rights management* on, a new account also needs the switch *Sign in from outside* on its page), optionally a **passkey** (Face ID, fingerprint, security key; add it while the app is opened through your https address). Without a user the direct address shows a page that says so, nothing else.
  - After 5 wrong attempts an address is locked for 15 minutes. A forgotten password is set anew in the Home Assistant panel, which asks for no old password; for somebody else under *Settings → System → User management* (with *Rights management* on by an administrator).
- **From outside your network:** your router (port forwarding) or your reverse proxy / tunnel (Nginx Proxy Manager, Caddy, Cloudflare Tunnel, ...) decides. Always use **HTTPS**: without it a password travels unencrypted. Point the proxy to `http://<Home Assistant address>:<port>`, let it pass the `Host` header and give it its own subdomain (no sub-path), then enter the address under *Settings → System → External address*. Every way, step by step: https://matze89x.github.io/ha-car-assistant/web-app.html
- The public routes of a plugin's service (for devices without a login) are not covered by this: they are public on purpose.

## Sensors in Home Assistant (MQTT)
On by default **when a broker is found** (for example the Mosquitto app); without a broker nothing happens and *Settings → System* says so. There is ONE place to switch it: the app. There, *Use the MQTT of Home Assistant* (on by default) means: nothing to enter; only if you switch it off do the fields for an own broker appear. When on, every car becomes a device in Home Assistant: odometer, range, appointments and - as soon as a plugin delivers them - ignition, locking, doors, windows, tyre pressures, battery, charging and more. The **GPS position** shows up as a device tracker on the Home Assistant map. Only values that exist are created. A car you add shows a short list (position, last trip, odometer, fuel level, range, lock, doors, windows, ignition, alarm system and five diagnostics); everything else is there too, switched off until you switch it on in Home Assistant. Cars that were there before keep what they had. Switching the sensors off removes them from Home Assistant again. **Before you uninstall the app**, switch them off (*Settings → System*) while the broker is running; otherwise the devices stay in Home Assistant.

**Entity names.** Home Assistant builds an entity ID such as `sensor.my_car_odometer` from the name of the car and of the sensor **once, when it first creates the entity**, and never changes it afterwards. So that the IDs follow the names, Car Assistant **rebuilds the sensors of a car by itself when the car is renamed**, and *Settings → System → Rebuild sensors* does it for all cars (for example after you changed the language: with German the sensors are called *Kilometerstand* and the IDs become `sensor.my_car_kilometerstand`). Rebuilding takes the entities out of Home Assistant and puts them back a few seconds later: their history and automations that use the old IDs are lost.

**Running the Developer app next to this one.** Both can use the same MQTT broker: the *Car Assistant Developer* app has its own topics, IDs and availability topic (`carassistant_dev…`) and shows its cars as separate devices named “… (Developer)”, so neither takes the other's entities out of Home Assistant.

**What is sent.** Only what the app really knows - there are no empty sensors. Under *Settings → System* five switches choose the groups: *Values from the car* (what a plugin or a bound entity delivers: ignition, doors, locking, tyres, battery, temperatures ...), *Maintenance, appointments and open items* (inspection, next task and appointment, mounted tyres), *Consumption and fuel cost*, *More statistics* (last fill-up, costs this year and per 100 km, distance this month and year, length of the last trip; **off** until you want it) and the *position* for the Home Assistant map. The odometer and *Last trip* (from → to; without places when the position is off) are always sent. A group that is switched off takes its sensors out of Home Assistant again.

**Check Home Assistant.** The button *Check Home Assistant* (like the test push) sends a test message to the sensor *Last notification* of every car and looks in Home Assistant whether it arrived. It tells you step by step where it stops (Home Assistant reachable, broker found and connected, message arrived) and lists the entity IDs Home Assistant gave the sensors.

**Notifications as a sensor.** Every car also gets the sensor *Last notification* (switch under *Settings → System*, on by default): it shows what the app announces for the car - maintenance, appointments, reminders, messages from the car, open doors or windows, low fuel or charge, tyre pressure, finished trips, refuels - **always**, whether or not anybody set up notifications in the app. Its attributes hold the full text (`message`, `lines`), the time, a counter and the last few messages (`history`). An automation in Home Assistant can pass it on, for example as a push or a spoken message: trigger on a *state change* of the sensor (the attributes change with every message, so equal texts trigger as well).

Switch it on in the *Configuration* tab or under *Settings → System*. The app asks the Supervisor for the broker and connects automatically; for an external broker enter host, port and credentials in the same place.

## Privacy: your data stays with you
- **Updates:** on by default. Once a day the version number of Car Assistant and your package sources are read; one switch under *Settings → System → Updates* turns it off.
- **Maps and other online services:** off until you allow it, with *Load maps and fuel prices from the internet* under *Settings → System → Online services* (the map and the fuel page also ask once). Car Assistant then fetches the OpenStreetMap map tiles for you and keeps them for a week, searches addresses and fuel stations, gets exchange rates for another currency and, in Poland, the official highest fuel price. These services see the address of your server and where you look or search - not your phone or your Home Assistant address. Place names of trips need none of this: they come from a list of towns inside the app, unless you enter an *Address for place names (optional)* of your own.
- **Fuel prices:** the station search uses OpenStreetMap; for live prices in Germany enter **your own** free key from https://creativecommons.tankerkoenig.de (under the cog on the Fuel page). There is no built-in key. Data: CC BY 4.0, tankerkoenig.de.
- **Sources:** a source is asked when you add it, press *Update list* or install something, when the page *What do you want to use?* opens, and by the daily look for updates.
- **Notifications over the web** (browser push) are only offered on a page opened through https.

## Plugins with a service
A plugin or integration may bring a small program of its own (a *service*) that runs inside this add-on. **This is foreign code.** It runs only when the package comes from a source you added, only after you approved it on a page that lists everything it will do, as its own program with its own user and limits, and never with the Home Assistant token or the database. Only approve services from sources you trust.

## Backup
- **One car:** *Settings → Car → Back up & manage* (everything of that car; restore it as a new car).
- **Everything:** *Settings → System → Back up* (all cars, users, settings). A restore makes a safety copy first.
- **Secrets:** a backup holds no token, password, key or access code - unless you type a passphrase when you make it; then they travel in one encrypted block and come back after a restore, also on another system.
- The app is also part of every Home Assistant backup (`backup: cold`).
- **Large files:** the app asks the Supervisor to stream uploads (`ingress_stream`), so a backup or a manual larger than 16 MiB can be uploaded in the sidebar panel too (a backup up to 500 MB). If Home Assistant still says *Maximum request body size 16777216 exceeded*, update the app (restarting is not enough) or open it through its own port.

## More documents on GitHub
Full descriptions are kept in the repository:
- Documentation website (menu, search, English and German): https://matze89x.github.io/ha-car-assistant/
- User guide: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/guide.md
- Installation: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/install.md
- Sources and packages: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/sources.md
- Plugins: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/plugins.md
- Integrations: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/integrations.md
- Plugin API: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/api.md
- Backup: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/backup.md
- Architecture (how everything fits together): https://github.com/Matze89x/ha-car-assistant/blob/main/docs/architecture.md
- Examples for your own plugin or integration: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/README.md
- Screenshots: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/screenshots.md
- Changelog: https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.md
- Report a problem: https://github.com/Matze89x/ha-car-assistant/issues

## Community
Questions, ideas, news and the newest versions (pinned message): https://t.me/ha_car_assistant

## Support
Free and made in spare time: https://ko-fi.com/matze89x
