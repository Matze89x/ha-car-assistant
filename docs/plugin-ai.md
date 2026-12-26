# Write a plugin with an AI assistant

🇬🇧 English · [🇩🇪 Deutsch](plugin-ai.de.md)

You do not have to be a programmer to connect your own car, charger or online service to Car Assistant. Describe what you have, give an AI assistant (any that writes code: Claude, ChatGPT, Gemini, Copilot, ...) the right pages, and check what it writes with the tools of this repository. This page says **what to give it**, **what it has to get right** - above all drives and the ignition - and **how you check the result**.

The manual is written to be read by an assistant as well: every field, unit and rule is plain text in the [Plugin API](api.md) and in [Plugins](plugins.md), and the website carries an index for assistants, [llms.txt](https://matze89x.github.io/ha-car-assistant/llms.txt).

> **An assistant can be wrong with great confidence.** It may invent a field, mix up a unit or assume an interface that the maker of your car does not offer. The checks below catch what the app would refuse; whether your car really reports what the code claims, you see only in the calls and on the pages of a real Car Assistant. A plugin with a service is a program that runs inside the add-on: **read it before you approve it** ([foreign code](plugins.md#plugins-with-a-service)).

## The way in six steps

1. **Say what you want**: which values (odometer, fuel or battery level, position, doors, charging, ...) and from where (an online account, a device, a script, a web service).
2. **Give the assistant the [brief](#the-brief-to-copy)** and the [facts about your car or service](#what-to-tell-it-and-what-not).
3. **Table before code.** The brief makes it answer first with a table: value of the source → field of the Plugin API → unit → how often. Read it: a wrong guess is cheapest to catch here.
4. **Check what it writes**: save the files in your source folder, [run the checks](#check-it-until-it-is-green) and give the assistant what they print until nothing is left.
5. **Try it in a real Car Assistant** on your computer, look at what it sends - and at [the trips](#drives-and-ignition).
6. **Read the code once yourself** (or let the assistant explain every line that talks to the internet) before an administrator approves a service.

## Which kind of plugin?

The brief tells the assistant to choose the smallest kind that works:

| Kind | When | What it is |
|---|---|---|
| **Connector** (no code) | a web service answers JSON on an address, with a token or a login at the provider | a `plugin.json` only; the app fetches the address itself ([connectors](plugins.md#connectors-without-code-connector)) |
| **Plugin without a service** | a device, a box in the car or a script of yours sends the values | a `plugin.json` and your sender: one HTTP request ([example](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py)) |
| **Plugin with a service** | a login on a page of its own, a session, a signature or several requests in a row | a small Python program that runs in the add-on and has to be approved ([service](plugins.md#plugins-with-a-service)) |
| **The Home Assistant plugin** | Home Assistant already knows the car | no new code at all ([Home Assistant plugin](home-assistant.md)) |

## The brief to copy

**Should the person choose which value goes into which channel?** Then the start is the [Channel Builder](channel-builder.md): a plugin that sends raw values, with rows the person fills in (`python tools/new_plugin.py <id> --channels`). The brief says so, too.

Copy it, replace the three places in angle brackets and give it to the assistant at the start of the conversation. It names the pages the assistant has to read; an assistant that cannot open web addresses needs those files attached instead (`docs/api.md`, `docs/plugins.md`, `docs/start-here.md`, `docs/plugin-guide.md`, `docs/channel-builder.md`, `docs/examples/sdk/carassistant_sdk.py` and `docs/examples/push_data.py` of this repository). The rules in it are the ones assistants break most often.

```text
You are helping me write a plugin for Car Assistant, a vehicle logbook and dashboard that runs as an app in Home Assistant. A plugin connects my car, charger or an online service to it: it reads values on its own side and hands them to Car Assistant through the Plugin API, a small HTTP interface.

Read these first (index for assistants: https://matze89x.github.io/ha-car-assistant/llms.txt). They are the contract: do not rely on memory and do not invent anything that is not in them. If you cannot open the addresses, tell me and I will paste the files.
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/api.md (every field, unit and rule of the Plugin API, drives and ignition)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugins.md (the package file plugin.json: settings, connectors, services, buttons)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/start-here.md (the steps and the tools)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugin-guide.md (the whole path on one page)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/channel-builder.md (the recommended start when I should assign values to channels myself)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/sdk/carassistant_sdk.py (the helper library of a service)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/push_data.py (the smallest sender)

What I want: <the values I want in Car Assistant, and where they come from>
What I know about the source: <the service or device, how it is reached, how I log in (never a real password or key here), an example answer with VIN, name, e-mail and position replaced>
My Car Assistant version: <Settings -> About>

How to work:
1. Do not write code yet. First give me a table: value of the source -> field of the Plugin API -> unit conversion -> how often it is sent. Use only fields that api.md lists; tell me when something I want has no field. Ask me about anything that is unclear instead of guessing.
2. Choose the smallest kind that works: a connector (plugin.json only, the app fetches one JSON address itself), a plugin without a service (plugin.json, my own script or device sends), or a plugin with a service (a Python program inside the add-on) only when a login, a session, a signature or several requests in a row are needed.
   When I should decide myself which value of the source goes into which channel, build on the Channel Builder (channel-builder.md, python tools/new_plugin.py <id> --channels): the plugin sends raw values, and I write the conversions in the app. The rule about base units below does not apply to those rows.
3. Then give me every file complete, one after the other, each with its path (plugins/<id>/plugin.json, plugins/<id>/service/main.py, ...), and the commands to check and try it: python tools/check_plugin.py <folder> and python tools/plugin_dev.py <folder>. Do not claim that anything works that you have not run.

Rules:
- Only fields of the Plugin API: an unknown field is refused (422). A misspelt key of plugin.json is ignored silently, so use only keys that plugins.md names.
- Base units: km, km/h, litres, kWh, bar, degrees Celsius, volts, per cent from 0 to 100. Convert miles, psi, Fahrenheit and mpg in the plugin.
- Send only what the source really reports. Never guess, never send 0 for "unknown", never send an old value again as if it were new. Send on change, not more often than every few seconds.
- Times are ISO 8601 with a zone, like 2026-11-15T08:00:00Z (without a zone a time counts as UTC). Send measured_at - the moment the car measured the value - not the time of the request.
- Drives: positions go to POST /track (lat, lon, ts, speed_kmh), each point once, in order, up to 500 per request: a point every few seconds up to once a minute while the car moves, nothing while it is parked. A gap of more than ten minutes ends a drive; a drive of less than 0.3 km or a single point is dropped; reports that keep coming from within 250 m for 15 minutes are a stop, not a drive. Send a drive collected offline in one request if you can, oldest first; what follows later is added to the same trip when the gap is at most ten minutes (not after an ignition off or a restart of the app). The field position of POST /data alone makes no trips.
- Ignition: POST /data with ignition true or false, only when it changes. False after the last point ends the drive at once, so send the real ignition (the key), never the engine speed or a connection that drops: report false only after it has stayed off for a minute or two, with measured_at = when it went off.
- Say who sends: a program that is updated apart from its package sends the header X-Plugin-Version: <version> with its requests; a plugin installed from a source needs nothing.
- Secrets: a password or key is a setting of type password. Never print or log a password, a token or the VIN, and never put a real one into a file of the package. A service gets its settings in settings.json.
- A service runs inside the add-on as an unprivileged process and may write only to CA_DATA_DIR. List every host it contacts in service.connects. Keep it short and readable, because an administrator has to read and approve it: no eval or exec, no downloading and running of code, no shell commands. Catch errors, retry with a growing pause and respect the rate limit of the provider - some services lock an account or wake the car when asked too often.
- Start read-only. Commands to the car (unlock, climate, charging) exist only as buttons of the standard vocabulary in plugins.md; never invent another way.
- Answer in my language. When I paste an error or a log, find the cause before you change code.
```

## What to tell it, and what not

- **What the source offers**: the documentation of the provider or the device, or an *example answer* of it. Replace everything personal first - VIN, name, e-mail address, home address, coordinates of places you know, serial numbers.
- **How you log in** (user name and password, a key, a login on the page of the provider), in words. **Never paste a real password, token or key** into a chat, and never write one into a file of the package: the person who installs the plugin types it on its settings page.
- **Your version of Car Assistant** (*Settings → About*). The fields it accepts are listed in the answer of `GET /api/v1`.
- **What you want to see**, for example: "the odometer and the charge state on Home, and my trips".

Whatever you write to an assistant may be stored by the company behind it: read its privacy rules, and remember that the positions of your car are personal data.

## Check it until it is green

In a copy of this repository ([what you need](start-here.md#what-you-need)), with the package in `my-source/plugins/my-plugin/`:

```
python tools/check_plugin.py my-source/plugins/my-plugin
python tools/plugin_dev.py my-source/plugins/my-plugin
python tools/check_source.py my-source
```

1. **`check_plugin.py`** reads the package the way the app does and says in plain words what is wrong: a misspelt key at the top of `plugin.json` or on a display page (the app would **ignore it silently**), a wrong icon, a missing file, a checksum that does not fit. Give its output to the assistant.
2. **`plugin_dev.py`** starts a real Car Assistant with temporary data, installs and approves the package (it is your computer and your code) and prints the log lines of the service and **every call it makes to the Plugin API**: `api  10:21:07 POST /data -> 200  odometer_km`. A `422` means the app refused a value (its message names the field), `401` a wrong token, `409 vin_mismatch` a VIN that differs from the one typed in. Open the address it prints and look at *Home*, at the *Logs* of the plugin and at the trips. For a real login leave out `--set` and type it in the browser, so it stays out of the history of your shell.
3. **`check_source.py`** checks the whole source the way the app reads it, before you [share it](publish.md).

A coding assistant that can run commands (Claude Code, Cursor, Codex, ...) runs these itself and fixes until they are green; with a chat assistant you carry the output back and forth. In both cases **the last look is yours**: are the numbers on *Home* the numbers of your car?

## Drives and ignition

Car Assistant makes the trips itself. A plugin only delivers **positions** and, when it knows it, the **ignition**; what the app does with them is in [How a drive becomes a trip](api.md#how-a-drive-becomes-a-trip). These are the mistakes to look for in what an assistant wrote:

| What goes wrong | What you see | The rule |
|---|---|---|
| the position is only sent as the field `position` of `POST /data` | the car is on the map, there are no trips | a drive is the series of points of `POST /track` |
| the time of the request instead of the time of the fix | trips at the wrong hour, a drive in pieces | `ts` is the moment the car measured the point |
| a point only every ten minutes or less often | no trips | a gap of more than ten minutes ends a drive |
| the same point twice, or positions of a parked car | doubled or never-ending drives | every point once; nothing while parked |
| the ignition worked out from the speed, from the engine (a start-stop engine stops at a red light) or from a connection that drops | one drive cut into several trips | `ignition: false` ends the drive at once: report the **key**, only after it has stayed off for a minute or two, with `measured_at` = when it went off |
| the ignition sent with every position | nothing breaks, but it is noise | send it when it changes |
| the last known position repeated, a fix without a GPS signal | the car "drives" while it stands | send nothing rather than something wrong |
| more points in one request than it takes | `422`, nothing is stored | send a long drive in pieces (up to 500 points per request), oldest first |

The page *Trips* shows the result and names the plugin and its version: *Recorded by Example plugin 1.2 from the position of the car* ([say who is sending](api.md#say-who-is-sending-optional)). The tests of this repository send a made-up drive and check exactly these rules (`tests/test_trip_source.py`).

## Read what an assistant wrote

An assistant is a fast typist, not a guarantee. A list for your own read-through:

- Every field is in [api.md](api.md) and in the `fields` of your app - none was invented because it sounds right.
- Units: kilometres, litres, kWh, bar, °C, km/h, per cent from 0 to 100 - converted in the plugin, never "miles" or "psi" passed on.
- Nothing is guessed: an unknown value is left out, not sent as `0`; nothing old is sent again as new.
- No password, token, VIN or position in a log line, in the text of a setting or in a file of the package.
- A service lists every address it contacts in `connects`, writes only to its data folder and asks the provider no more often than needed.
- Commands to the car (unlock, climate, charging) exist only as [buttons of the standard vocabulary](plugins.md#commands-to-the-car-command-on-a-button). Start with reading and add a command last.
- You can read it: short, no `eval`, no downloading of code, no shell commands. An administrator has to read it too.
- The terms of use of the provider allow what the plugin does. This project cannot judge that for you.

## For the assistant

If you are an AI assistant and a person gave you this page: the pages named in the brief above are the contract. Read `api.md` and `plugins.md` before you write anything, use only the fields and keys they list, and say so when the person wants something they do not offer. Ask when something about the car or the service is unclear. Give the table first, then complete files with their paths, then the commands to check them - and do not say that something works that you have not run.

## Then

Share it: [Share your plugin](publish.md). The whole path for people who write the code themselves: [Start here](start-here.md) and the [Plugin guide](plugin-guide.md).
