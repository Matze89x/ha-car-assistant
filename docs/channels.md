# All channels on one page

🇬🇧 English · [🇩🇪 Deutsch](channels.de.md)

Every channel (field) of the Plugin API in one place: its type, its limits and how a value must look. Written from the code (`tools/channel_reference.py`); the details of the interface are in the [Plugin API](api.md).

## Formats, for every channel

- **Numbers** are plain JSON numbers in the base unit written in the name (`_km`, `_c`, `_pct`, `_kw`, `_bar`, `_v`, `_a` ...). A number outside its limits is refused (`422`), never clamped. Decimal commas, unit suffixes and text such as `"41 km"` are not numbers: convert before sending (the Jinja conversion of a plugin works on the incoming value `value`).
- **Booleans** are `true` / `false` (stored as yes / no). `null` means "nothing known" and removes the value.
- **Texts** are short strings; where a list of words is given, only these words are accepted.
- **Objects** (`doors`, `windows`, `tyre_pressure_bar`, `lights`, `warnings`, `position`) carry several parts of one channel; `null` removes a part.
- **Time** is ISO 8601 with a zone (`2026-11-20T08:15:00Z`); without a zone UTC is assumed. Each value keeps the time the car reported it (`measured_at`).
- An unknown channel name is refused (`422 unknown_field`). `GET /api/v1` lists what this Car Assistant accepts in `fields`.

## Numbers

| Channel | Limits | Unit / words |
|---|---|---|
| `adblue_level_pct` | 0 … 100 | % |
| `adblue_range_km` | 0 … 50 000 | km |
| `additive_level_pct` | 0 … 100 | % |
| `air_mass_g_s` | 0 … 2 000 | g/s |
| `battery_12v_pct` | 0 … 100 | % |
| `battery_12v_v` | 0 … 30 | V |
| `battery_pct` | 0 … 100 | % |
| `boost_bar` | -1 … 10 | bar |
| `cabin_temp_c` | -40 … 80 | °C |
| `charge_current_a` | 0 … 1 000 | A |
| `charge_current_limit_a` | 0 … 1 000 | A |
| `charge_limit_pct` | 0 … 100 | % |
| `charge_minutes_left` | 0 … 5 000 | min |
| `charge_phases` | 0 … 3 |  |
| `charge_power_kw` | 0 … 1 000 | kW |
| `charge_session_kwh` | 0 … 5 000 | kWh |
| `charge_session_minutes` | 0 … 100 000 | min |
| `charge_temp_c` | -60 … 200 | °C |
| `charge_total_kwh` | 0 … 1 000 000 000 | kWh |
| `charge_voltage_v` | 0 … 1 000 | V |
| `clutch_temp_c` | -40 … 600 | °C |
| `consumption_kwh_100km` | 0 … 100 | kWh/100 km |
| `consumption_l_100km` | 0 … 100 | L or kWh/100 km |
| `coolant_temp_c` | -40 … 200 | °C |
| `dpf_pressure_hpa` | -100 … 2 000 | hPa |
| `dpf_regen_aborted` | 0 … 1 000 000 |  |
| `dpf_regen_h_since` | 0 … 100 000 | h |
| `dpf_regen_km_since` | 0 … 100 000 | km |
| `dpf_regen_l_since` | 0 … 10 000 | L |
| `dpf_soot_g` | 0 … 500 | g |
| `dpf_soot_max_g` | 0 … 500 | g |
| `dpf_soot_warn_g` | 0 … 500 | g |
| `dpf_temp_after_c` | -60 … 1 300 | °C |
| `dpf_temp_before_c` | -60 … 1 300 | °C |
| `electric_range_km` | 0 … 3 000 | km |
| `engine_rpm` | 0 … 20 000 | rpm |
| `exhaust_temp_c` | -60 … 1 300 | °C |
| `fuel_amount` | 0 … 1 000 | L, kg or kWh |
| `fuel_level_pct` | 0 … 100 | % |
| `gear` | -1 … 20 |  |
| `gearbox_oil_temp_c` | -40 … 200 | °C |
| `heading_deg` | 0 … 360 | ° |
| `nox_ppm` | 0 … 10 000 | ppm |
| `oil_ash_g` | 0 … 2 000 | g |
| `oil_ash_max_g` | 0 … 2 000 | g |
| `oil_change_due_days` | -3 650 … 3 650 | d |
| `oil_change_due_km` | -100 000 … 100 000 | km |
| `oil_level_pct` | 0 … 100 | % |
| `oil_temp_c` | -40 … 200 | °C |
| `outside_temp_c` | -60 … 70 | °C |
| `rail_pressure_bar` | 0 … 4 000 | bar |
| `range_km` | 0 … 3 000 | km |
| `service_due_days` | -3 650 … 3 650 | d |
| `service_due_km` | -100 000 … 100 000 | km |
| `speed_kmh` | 0 … 450 | km/h |
| `speed_limit_kmh` | 0 … 250 | km/h |
| `target_temp_c` | 5 … 40 | °C |

## Yes / no

| Channel |
|---|
| `brake_fluid_low` |
| `brake_pad_warning` |
| `charging` |
| `climate_on` |
| `coolant_low` |
| `oil_warning` |
| `parking_brake` |
| `plugged` |
| `washer_low` |

## Short texts

| Channel | Limits | Unit / words |
|---|---|---|
| `alarm_state` | ≤ 12 | `armed`, `disarmed`, `triggered`, `off` |
| `car.diag.adapter` | ≤ 80 |  |
| `car.diag.address` | ≤ 80 |  |
| `car.diag.error` | ≤ 120 |  |
| `car.diag.firmware` | ≤ 40 |  |
| `car.diag.protocol` | ≤ 40 |  |
| `car.diag.state` | ≤ 40 |  |
| `charge_fault` | ≤ 120 |  |
| `charge_mode` | ≤ 40 |  |
| `charge_state` | ≤ 12 | `unplugged`, `plugged`, `waiting`, `charging`, `finished`, `fault` |
| `driver` | ≤ 200 |  |
| `place` | ≤ 120 |  |
| `street` | ≤ 120 |  |

## Times, position, doors, warnings and more

| Channel | Type | Rule |
|---|---|---|
| `doors` | object | name → `true` open / `false` closed / `null` remove; names: front_left, front_right, rear_left, rear_right, trunk, hood |
| `ignition` | boolean | `true` = on (running or ready), `false` = off; send when it changes |
| `lights` | object | name → `true` on / `false` off / `null` remove; names: low_beam, high_beam, hazard, parking, fog |
| `locked` | boolean | `true` = locked |
| `measured_at` | time | ISO time (`2026-11-20T08:15:00Z`) or seconds since 1970: when the car reported the values of this request. Never older than the stored value wins. |
| `odometer_km` | number | 1 … 2 000 000 km; stored only if higher than the known reading |
| `position` | object | `{lat, lon, street?, place?}`: valid coordinates; street and place optional text up to 120 characters |
| `tyre_pressure_bar` | object | wheel (fl/fr/rl/rr) → 0 … 8 bar or `null` |
| `vin` | text | letters and digits, 5 … 20 (spaces and hyphens dropped, upper case). Only compared with the typed-in VIN, never stored from the plugin (`409 vin_mismatch` if it differs) |
| `warnings` | object | code → text / object / `null`; code: lower-case letters, digits, `_` (up to 32); text up to 120 characters; at most 16 codes |
| `windows` | object | same as `doors`; names: front_left, front_right, rear_left, rear_right, sunroof |

## Late values

A value that arrives late keeps the time it was measured: `measured_at` in `POST /data`, the time `t` of a `batch` (it stamps its data, signals and track), `ts` of every track point and `t` of a chart sample. An older value never overwrites a newer one. Resent entries (`history` of a batch) are taken up to 3 days back; older ones are ignored and counted. A track point or an event of a `batch` that is already stored with the same time and place is not stored twice, so a resend through the batch does not double a drive; drives that are completed by late points become trips with their real times.

## Own channels of a plugin or integration

Values that have no official channel are *own channels* (free signals, `POST /api/v1/vehicles/<id>/signals`). A signal named exactly like a row of your own `items` setting is the raw value of that row and is exempt from rules 1 to 3. A signal named exactly like a channel of one value (`alarm_state`, `ignition`; not `odometer_km`, not `vin`) is no own channel either: it is that channel's value too and is exempt from rules 1 to 3 (when it is not the raw value of a row that is not connected to that channel; see the [Plugin API](api.md)). Rules, from API 1.x on:

1. **The name starts with the plugin:** `<plugin-id>.<name>`, the id in lower case with `-` written `_` (plugin `my-plugin`: `my_plugin.boost`). Letters, digits, `_` and `.`, up to 64 characters.
2. **An official name is never allowed** as an own channel (`doors`, `odometer_km`, `doors.front_left`, also `my_plugin.odometer_km`): own channels exist only where the official ones have nothing. Groups are allowed after the plugin start (`my_plugin.dsi.oil_pressure`, `my_plugin.obd.rpm`).
3. **Transition (2026-12-21):** a name without the plugin's start - and an official name - is still TAKEN, but the plugin's log says so with the reason (a name without the start once a day, an official name at most every 10 minutes). Both will be refused (`422`) in a later API version, announced beforehand (changelog).
4. **Owner:** the plugin that carries the name writes it; everyone else (pages, integrations, Home Assistant) only reads it.
5. **Removal:** when the plugin or integration is removed from a car, its own channels (their values) are removed with it. A new version of a package that no longer names a channel does not keep it.
6. Values are text up to 2000 characters, at most 300 own channels per car; numbers and booleans are stored as text and read back as text.
7. **Every own channel has a name** a person reads, and the package gives it: the name of a row of your `items` setting, or the `label` of a tile or page item that names the channel. The address is `<plugin-id>.<name>` or `<plugin-id>.<group>.<name>`: the group is free and optional (it sorts, `obd`, `dsi`), the name is not. An own row a person adds is only saved with a name; `tools/check_plugin.py` reports a package whose rows cannot be named. The Plugin API still takes a signal without a name - the app then shows the last part of its address.
8. **State words** are written in the language of the app wherever the value is shown: `open`, `closed`, `on`, `off`, `true`, `false`, `yes`, `no`, `locked`, `unlocked`, `ok`, `low`, `high`, `active`, `inactive`, `standby`, `error`, `charging`, `comfort`, `sport`, `eco`, `auto`, `normal`, `individual`, `dynamic`, `efficiency`, `offroad`. The value itself is stored and read back as sent.
