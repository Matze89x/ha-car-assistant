# Alle Kanäle auf einer Seite

[🇬🇧 English](channels.md) · 🇩🇪 Deutsch

Jeder Kanal (jedes Feld) der Plugin-API an einem Ort: Typ, Grenzen und wie ein Wert aussehen muss. Aus dem Code erzeugt (`tools/channel_reference.py`); die Einzelheiten der Schnittstelle stehen in der [Plugin-API](api.de.md).

## Formate, für jeden Kanal

- **Zahlen** sind einfache JSON-Zahlen in der Basiseinheit, die im Namen steht (`_km`, `_c`, `_pct`, `_kw`, `_bar`, `_v`, `_a` ...). Eine Zahl außerhalb ihrer Grenzen wird abgelehnt (`422`), nie abgeschnitten. Dezimalkommas, Einheiten und Text wie `"41 km"` sind keine Zahlen: vorher umrechnen (die Jinja-Umrechnung eines Plugins arbeitet mit dem ankommenden Wert `value`).
- **Ja/Nein** sind `true` / `false` (gespeichert als ja / nein). `null` heißt „nichts bekannt“ und entfernt den Wert.
- **Texte** sind kurze Zeichenketten; wo eine Wortliste steht, werden nur diese Wörter angenommen.
- **Objekte** (`doors`, `windows`, `tyre_pressure_bar`, `lights`, `warnings`, `position`) tragen mehrere Teile eines Kanals; `null` entfernt einen Teil.
- **Zeit** ist ISO 8601 mit Zone (`2026-11-20T08:15:00Z`); ohne Zone gilt UTC. Jeder Wert behält die Zeit, die das Auto gemeldet hat (`measured_at`).
- Ein unbekannter Kanalname wird abgelehnt (`422 unknown_field`). `GET /api/v1` nennt in `fields`, was dieses Car Assistant annimmt.

## Zahlen

| Kanal | Grenzen | Einheit / Wörter |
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
| `consumption_l_100km` | 0 … 100 | L oder kWh/100 km |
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
| `engine_rpm` | 0 … 20 000 | 1/min |
| `exhaust_temp_c` | -60 … 1 300 | °C |
| `fuel_amount` | 0 … 1 000 | L, kg oder kWh |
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

## Ja / Nein

| Kanal |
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

## Kurze Texte

| Kanal | Grenzen | Einheit / Wörter |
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

## Zeit, Position, Türen, Warnungen und mehr

| Kanal | Typ | Regel |
|---|---|---|
| `doors` | Objekt | Name → `true` offen / `false` zu / `null` entfernen; Namen: front_left, front_right, rear_left, rear_right, trunk, hood |
| `ignition` | Ja/Nein | `true` = an (läuft oder fahrbereit), `false` = aus; bei Änderung senden |
| `lights` | Objekt | Name → `true` an / `false` aus / `null` entfernen; Namen: low_beam, high_beam, hazard, parking, fog |
| `locked` | Ja/Nein | `true` = verriegelt |
| `measured_at` | Zeit | ISO-Zeit (`2026-11-20T08:15:00Z`) oder Sekunden seit 1970: wann das Auto die Werte dieser Anfrage gemeldet hat. Ein älterer Wert ersetzt nie einen neueren. |
| `odometer_km` | Zahl | 1 … 2 000 000 km; wird nur gespeichert, wenn höher als der bekannte Stand |
| `position` | Objekt | `{lat, lon, street?, place?}`: gültige Koordinaten; Straße und Ort optional, Text bis 120 Zeichen |
| `tyre_pressure_bar` | Objekt | Rad (fl/fr/rl/rr) → 0 … 8 bar oder `null` |
| `vin` | Text | Buchstaben und Ziffern, 5 … 20 (Leer- und Bindestriche entfallen, Großbuchstaben). Wird nur mit der eingetippten FIN verglichen, nie vom Plugin gespeichert (`409 vin_mismatch` bei Abweichung) |
| `warnings` | Objekt | Code → Text / Objekt / `null`; Code: Kleinbuchstaben, Ziffern, `_` (bis 32); Text bis 120 Zeichen; höchstens 16 Codes |
| `windows` | Objekt | wie `doors`; Namen: front_left, front_right, rear_left, rear_right, sunroof |

## Verspätete Werte

Ein Wert, der später ankommt, behält seine Messzeit: `measured_at` in `POST /data`, die Zeit `t` eines `batch` (sie gilt für seine Daten, Signale und die Spur), `ts` jedes Spurpunkts und `t` eines Diagramm-Messwerts. Ein älterer Wert überschreibt nie einen neueren. Nachgereichte Einträge (`history` eines Batches) werden bis zu 3 Tage rückwirkend angenommen, ältere werden übergangen und gezählt. Ein Spurpunkt oder Ereignis eines `batch` mit gleicher Zeit und gleichem Ort wird nicht doppelt gespeichert; so verdoppelt ein erneutes Senden über den Batch keine Fahrt, und Fahrten, die durch späte Punkte vollständig werden, erscheinen mit ihren echten Zeiten.

## Eigene Kanäle eines Plugins oder einer Integration

Werte ohne offiziellen Kanal sind *eigene Kanäle* (freie Signale, `POST /api/v1/vehicles/<id>/signals`). Ein Signal, das genau wie eine Zeile deiner eigenen `items`-Einstellung heißt, ist der Rohwert dieser Zeile und von den Regeln 1 bis 3 ausgenommen. Ein Signal mit genau dem Namen eines Kanals mit nur einem Wert (`alarm_state`, `ignition`; nicht `odometer_km`, nicht `vin`) ist ebenfalls kein eigener Kanal: es ist auch der Wert dieses Kanals und von den Regeln 1 bis 3 ausgenommen (sofern es nicht der Rohwert einer Zeile ist, die nicht mit diesem Kanal verbunden ist; siehe [Plugin-API](api.de.md)). Regeln, ab API 1.x:

1. **Der Name beginnt mit dem Plugin:** `<plugin-id>.<name>`, die Kennung klein geschrieben, `-` als `_` (Plugin `my-plugin`: `my_plugin.boost`). Buchstaben, Ziffern, `_` und `.`, bis 64 Zeichen.
2. **Ein offizieller Name ist nie erlaubt** als eigener Kanal (`doors`, `odometer_km`, `doors.front_left`, auch `my_plugin.odometer_km`): eigene Kanäle gibt es nur, wo die offiziellen nichts haben. Gruppen sind nach dem Plugin-Anfang erlaubt (`my_plugin.dsi.oeldruck`, `my_plugin.obd.drehzahl`).
3. **Übergang (21.12.2026):** Ein Name ohne den Anfang des Plugins - und ein offizieller Name - wird noch ANGENOMMEN, das Protokoll des Plugins sagt es aber mit dem Grund (ein Name ohne Anfang einmal am Tag, ein offizieller Name höchstens alle 10 Minuten). Beide werden in einer späteren API-Version mit `422` abgelehnt, vorher angekündigt (Änderungsprotokoll).
4. **Eigentümer:** Das Plugin, dessen Name vorn steht, schreibt den Kanal; alle anderen (Seiten, Integrationen, Home Assistant) lesen nur.
5. **Entfernen:** Wird das Plugin oder die Integration von einem Auto entfernt, gehen seine eigenen Kanäle (ihre Werte) mit. Eine neue Version eines Pakets, die einen Kanal nicht mehr nennt, behält ihn nicht.
6. Werte sind Text bis 2000 Zeichen, höchstens 300 eigene Kanäle je Auto; Zahlen und Ja/Nein werden als Text gespeichert und als Text gelesen.
7. **Jeder eigene Kanal hat einen Namen**, den ein Mensch liest, und das Paket gibt ihn: der Name einer Zeile deiner `items`-Einstellung oder das `label` einer Kachel bzw. eines Seiten-Eintrags, der den Kanal nennt. Die Adresse ist `<plugin-id>.<name>` oder `<plugin-id>.<gruppe>.<name>`: die Gruppe ist frei und freiwillig (sie sortiert, `obd`, `dsi`), der Name ist es nicht. Eine eigene Zeile, die eine Person anlegt, wird nur mit Namen gespeichert; `tools/check_plugin.py` meldet ein Paket, dessen Zeilen man nicht benennen kann. Die Plugin-API nimmt ein Signal ohne Namen weiterhin an - die App zeigt dann den letzten Teil seiner Adresse.
8. **Zustandswörter** schreibt die App in ihrer Sprache, wo immer der Wert erscheint: `open`, `closed`, `on`, `off`, `true`, `false`, `yes`, `no`, `locked`, `unlocked`, `ok`, `low`, `high`, `active`, `inactive`, `standby`, `error`, `charging`, `comfort`, `sport`, `eco`, `auto`, `normal`, `individual`, `dynamic`, `efficiency`, `offroad`. Gespeichert und gelesen wird der Wert, wie er gesendet wurde.
