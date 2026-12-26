# Convert values and put them into channels

🇬🇧 English · [🇩🇪 Deutsch](conversion.de.md)

[Plugin guide](plugin-guide.md) · [All plugin keys](plugins.md) · [Plugin API](api.md)

A device rarely sends a value the way the app wants it: grams as `1580` that mean 15.8, a temperature with an offset, data bytes as hex, the word `ON`. Your plugin does **not** have to convert anything. It sends what it read, and the administrator writes a short **conversion** in the app.

## The conversion
One expression in [Jinja](https://jinja.palletsprojects.com/en/stable/templates/#expressions), written like in Home Assistant but **without** the braces `{{ }}`. `value` is what the plugin sent. You see the result while you type: *Raw data* (in) and *Output*.

| Sent | Conversion | Result |
|---|---|---|
| `1580` | `value \| float / 100` | `15.8` |
| `130` | `value - 40` | `90` |
| `6851` | `value \| float / 10 - 273.15` | `411.95` |
| `7.4567` | `value \| float \| round(1)` | `7.5` |
| `"12,6"` | `value \| float` | `12.6` |
| `"148230 km"` | `value \| replace(" km", "") \| float` | `148230` |
| `1` | `value == 1` | `true` |
| `"ON"` | `value == "ON"` | `true` |
| `"unavailable"` | `value if value != "unavailable" else none` | left out |
| `"0B B8"` | `value \| byte(1) * 256 + value \| byte(0)` | `3000` |
| `"04"` | `value \| bit(2)` | `true` |
| `"FF 38"` | `value \| signed(2) / 10` | `-20` |
| `"41 42 43"` | `value \| text` | `ABC` |

Own filters for data bytes (a text is read as hex): `byte(n)` (n counted from the end, 0 = the last one), `bit(n)`, `signed(bytes)`, `text`.

Good to know:

- A filter (`|`) binds closer than `+ - * /`. Use brackets when the filter should work on everything: `(value - 40) | round(1)`.
- `none` or an empty result leaves the value out. So does a mistake; the page says what is wrong.
- In an object (doors, windows, tyres) the expression works on every member.
- `vin`, `measured_at`, `position` and `warnings` are never converted.
- At most 200 characters. It runs in a sandbox: no loops, no statements, `*` and `%` only with numbers, no `**`. Only administrators write conversions.
- The window *Add from examples* at the field puts a piece behind what is already there (with brackets where needed).

## Where the value goes
**1. Into a channel of the app.** Send it under the channel's name: `POST /api/v1/vehicles/<id>/data` with `{"oil_temp_c": 6851}` (all channels: [api.md](api.md)). The conversion belongs to that channel; it works **before** the usual checks, so nothing impossible is stored. You find it on the plugin's *Raw data*, and in the row itself when your settings have one. In a row with a channel, the lightning-bolt button beside the conversion sends the result of the saved conversion for the last raw value to the channel at once.

**2. Into a value of your own.** Send it as a free signal: `POST /api/v1/vehicles/<id>/signals` with `{"signals": {"boost_pressure": 1580}}`. An own row with the same id (and a `value` field `last`, see below) shows input and output in the settings, and your plugin reads the converted result with `GET /api/v1/vehicles/<id>/rows`. A signal itself is never passed on to Home Assistant; only channels are. One kind of name is different: a signal named exactly like a channel of one value (for example `oil_temp_c`; not `odometer_km` or `vin`) is that channel's value too ([api.md](api.md)) - unless it is the raw value of a row of yours that is not connected to that channel. So give a value of your own a name that is no channel.

## Let the person choose: own rows
The whole building block, with a starter package and the API calls, is the [Channel Builder](channel-builder.md) - the recommended start.

With one setting of the type `items` the person adds rows, names them, picks a channel (or none) and writes the conversion:

```json
{"key": "my_values", "type": "items", "show_id": true,
 "custom": {"label": "My values", "icon": "tune",
  "fields": [
   {"key": "source", "type": "text", "label": "Source"},
   {"key": "target", "type": "interface", "single": true},
   {"key": "unit", "type": "text", "label": "Unit", "max_length": 12},
   {"key": "last", "type": "value", "label": ""}
  ]}}
```

- **A channel is chosen** (`target`): your plugin sends the raw value under that channel (way 1). The app reserves the channel for your plugin on that car; another plugin sees *Taken by …*.
- **No channel:** your plugin sends the raw value as a signal named like the row id (way 2). It stays in the row, even when the row id is the name of a channel.

Every key of the rows (`catalog`, `show_id`, `label_from_channel`, `single`, `box`, `at`) is explained in [plugins.md](plugins.md#settings-page).
