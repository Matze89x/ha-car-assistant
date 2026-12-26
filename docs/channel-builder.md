# The Channel Builder

🇬🇧 English · [🇩🇪 Deutsch](channel-builder.de.md)

[Start here](start-here.md) · [Convert values](conversion.md) · [All plugin keys](plugins.md) · [Plugin API](api.md)

The Channel Builder is the building block with which **the person adds channels in your plugin**: rows of their own, each with a name, the source of the value, the channel it goes to, a conversion, and the raw value beside the result. **It is the recommended start for a clean connection.** Your program delivers what it reads and converts nothing. Which value goes into which channel, and how, the person decides for each car, without a new version of your plugin.

## Start with three commands
```
python tools/new_plugin.py my-sensors --channels --out my-source
python tools/plugin_dev.py my-source/plugins/my-sensors
python tools/check_plugin.py my-source/plugins/my-sensors
```

The first makes a plugin with a small program, a copy of [examples/channel-builder](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/channel-builder). The second runs it in a real Car Assistant on your computer: open the settings of the plugin and add a row. The third is the check of the package. Then put your device or web service into `read_source()` of `service/main.py` and name what it can deliver in `plugin.json`.

## What the person sees
On the settings page of the plugin (*Plugins → Manage → Settings*):

1. A window *Channels* with the button *Add*.
2. In the new row a **name** and the **source**: a field of your plugin, with a window that lists the values you know (typing stays possible).
3. The **Plugin API channel**. Every channel of the app is listed as *Open* or *Occupied* (another plugin holds it, it cannot be picked); *Also filled by …* says that another plugin has been sending it lately. *Disconnected* means no channel.
4. The **Conversion**: one expression in Jinja, with *Jinja help* and *Add from examples* ([Convert values](conversion.md)).
5. **Raw data** (what arrived last) and **Output** (what the conversion makes of it). *Output* follows while typing. A newer raw value shows when the page is opened again.
6. In a row with a channel the **lightning button** sends the result of the saved conversion for the last raw value to the channel at once.
7. **Save** stores the rows and conversions. The bin removes a row after a question; that too is stored with *Save*.

A row without a channel shows raw data and output as well, and has a field *Unit*. The conversion is shown to those who may manage the plugin. A new row gets its raw value once it is saved and your program has sent.

## The package
A complete `plugin.json`; the program is `service/main.py`:

```json
{
  "id": "my-channels",
  "kind": "plugin",
  "name": "My channels",
  "version": "1",
  "min_app": "0.9.10",
  "icon": "tune",
  "description": "Add your own channels.",
  "settings": [
    {"key": "channels", "type": "items", "label": "Channels",
     "custom": {"label": "Channels", "icon": "tune", "name": false,
       "fields": [
         {"key": "label", "type": "text", "label": "Name"},
         {"key": "source", "type": "text", "label": "Source",
          "search": [{"value": "temperature", "label": "Temperature", "hint": "in tenths of a kelvin"},
                     {"value": "level", "label": "Level", "hint": "one byte, 0 to 255"}]},
         {"key": "target", "type": "interface", "single": true},
         {"key": "unit", "type": "text", "label": "Unit", "max_length": 12, "show_if": {"key": "target", "equals": ""}},
         {"key": "last", "type": "value", "label": ""}
       ]}}
  ],
  "service": {"entry": "service/main.py", "python": ">=3.9", "requirements": []}
}
```

| Field of a row | What it is for |
|---|---|
| `label` (`text`) | the name, in the head of the row. With `"name": false` the app numbers the rows itself (`row_1`, `row_2`, …) |
| `source` (`text`) | where your program finds the value. `search` lists the known ones (up to 300); a `select` field works too |
| `target` (`interface`) | the channel. `single` leaves out the channels that take several values at once |
| `unit` (`text`) | the unit of a row without channel (a row with a channel has the unit of the channel) |
| `last` (`value`, empty `label`) | **needed**: it makes the row a folding one, and the conversion, raw data and output are in there |

Add `l10n` for the other languages (the example has German, Polish and French). Every key of the rows: [plugins.md](plugins.md#settings-page).

## What your program does
**1. Read the rows.** A service finds them in its `settings.json` (it is started again after every *Save*); a script of your own asks `GET /api/v1/vehicles/<id>/plugin-settings` and finds the same object under `settings`:

```
{"channels": {"_custom": [
  {"id": "row_1", "label": "Oil", "source": "temperature", "target": "oil_temp_c"},
  {"id": "row_2", "label": "Door", "source": "door", "target": "doors.front_left"},
  {"id": "row_3", "label": "My level", "source": "level", "unit": "%"}]}}
```

**2. A row with a channel:** send the raw value under the channel's name. A name with a dot is one part of an object (only `car.diag.*` is a name as a whole):

```
POST /api/v1/vehicles/<id>/data
{"oil_temp_c": 3632}

POST /api/v1/vehicles/<id>/data
{"doors": {"front_left": "closed"}}
```

The conversion of the person runs **before** the usual checks. A value the channel does not take refuses the whole request (`422`), so the starter sends one request per channel: a missing conversion holds back no other channel. The raw value still shows in the row, so the person can write the conversion.

**3. A row without a channel:** send the raw value for the row ([details](api.md#raw-values-of-your-rows)):

```
POST /api/v1/vehicles/<id>/rows
{"values": {"row_3": 128}}
```

**4. Read back**, when you want to know what became of it:

```
GET /api/v1/vehicles/<id>/rows
{"ok": true, "rows": {
  "row_1": {"raw": 90.05, "value": 90.05, "unit": "°C", "channel": "oil_temp_c", "updated": "2026-12-15T10:00:00+00:00", "error": "", "skipped": false},
  "row_3": {"raw": "128", "value": 128, "unit": "%", "channel": "", "updated": "2026-12-15T10:00:00+00:00", "error": "", "skipped": false}}}
```

For a row with a channel `raw` and `value` are both what the app stored; for a row without one `raw` is what you sent and `value` is after the conversion.

With the helper library of a service (`carassistant_sdk.py`):

| Call | What it does |
|---|---|
| `ca.settings()["channels"]["_custom"]` | the rows as the person set them |
| `api.send({"oil_temp_c": 3632})` | the raw value of a row with a channel |
| `api.send_rows({"row_3": 128})` | the raw values of rows without a channel (`None` removes) |
| `api.rows()` | per row id what the app holds, after the conversion |

## Limits
- **It needs a program that calls the Plugin API:** a service of your plugin, or a script or device of your own with the plugin's token. The app reads nothing for these rows.
- **Plugins only.** An integration has no token and gets no conversion; a [connector without code](plugins.md#connectors-without-code-connector) does not fill rows.
- The source is typed or picked from the list in your `plugin.json`; the app cannot look into your device for more.
- *Save* stores the whole settings page, not one row, and the raw data on it is not refreshed by itself.
- A conversion has at most 200 characters, a raw value of `POST rows` at most 2000, one call at most 300 rows.
- `min_app` `0.9.10` or newer (`POST rows`).

## And Home Assistant?
The [Home Assistant plugin](home-assistant.md) is **the same idea, built into the app**: the person picks entities, the app reads them itself and offers a search and live values. For entities of Home Assistant use `bridge` and write no program. It is a page of its own: the keys above do not apply to it.
