# Plugin API

[🇬🇧 English](api.md) · 🇩🇪 Deutsch

So schickt ein Plugin oder eine Integration Fahrzeugdaten an Car Assistant. Car Assistant spricht nie selbst mit einem Auto: **Das Plugin tut es** (im Auto, auf einem Raspberry Pi, in einer Cloud-Brücke, …) und liefert die Werte mit einer HTTP-Anfrage. Nichts wird aus dem Internet geholt und nichts erfunden – eine Seite zeigt nur, was ein Plugin geliefert hat. Lässt du den Sender von einem KI-Assistenten schreiben? [Plugin mit einem KI-Assistenten schreiben](plugin-ai.de.md) enthält den Auftrag zum Kopieren – mit den Regeln für Fahrten und Zündung.

## Ein Token = ein Auto
Alles gilt pro Fahrzeug, weil jedes Auto anders angebunden sein kann. Ein Plugin richtest du unter *Auto → Weiteres → Integrationen* ein (siehe [plugins.de.md](plugins.de.md)); ein **Plugin** bekommt dabei sein eigenes Token (wird einmal angezeigt, lässt sich ersetzen und wird durch Entfernen des Plugins ungültig). Ein Token gilt **nur für sein Auto** – jede andere Fahrzeug-ID antwortet mit `403`.

Die API erreichst du über die Adresse deines Direktzugriffs (der Port, den du gewählt hast, oder dein Reverse Proxy, siehe [DOCS.de.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.de.md)). Das Token ist die einzige Zugangsangabe: `Authorization: Bearer ca_…`. Von außen immer HTTPS.

## Daten senden
```
POST /api/v1/vehicles/<id>/data
Authorization: Bearer ca_...
Content-Type: application/json

{"odometer_km": 52340, "ignition": false, "doors": {"front_left": false, "trunk": true}, "locked": true}
```
Alle Felder sind optional – sende, was du weißt. Unbekannte Felder werden abgelehnt (`422`). Body: max. 20 kB.

| Feld | Typ | Regel | Angezeigt |
|---|---|---|---|
| `odometer_km` | Zahl | 1 … 2 000 000; nur gespeichert, wenn höher als der bekannte Stand | überall (Plakette „vom Auto“) |
| `vin` | Text | Buchstaben und Ziffern, 5 … 20 (Leerzeichen und Striche werden entfernt, Großbuchstaben). **Wird nur verglichen und nie vom Plugin gespeichert:** Die FIN trägt ein Mensch in den Fahrzeugdaten ein. Stimmt sie, zeigt die Fahrzeugseite *Vom Auto bestätigt*; weicht sie ab, wird die ganze Anfrage abgelehnt (`409 vin_mismatch`, nichts gespeichert); ist noch keine eingetragen, sagt die Antwort `not checked` | Fahrzeugseite |
| `fuel_level_pct` | Zahl | 0 … 100: der Füllstand des Kraftstofftanks (bei einem Auto mit zwei Energien immer der Kraftstoff, nie die Batterie) | Home |
| `range_km` | Zahl | 0 … 3000 | Home |
| `electric_range_km` | Zahl | 0 … 3000: die Reichweite allein mit der Batterie (Plug-in-Hybrid, Range Extender); `range_km` bleibt die Reichweite, die das Auto meldet | Home: unter der Batterie |
| `fuel_amount` | Zahl | 0 … 1000: Liter im Tank (kWh in der Batterie eines Elektroautos), wenn das Auto die Menge selbst meldet. Mit der Tankgröße (Fahrzeugdaten) zeigt die App auch die Prozent; mit Prozent und Größe rechnet sie die Menge aus. Bei einem Auto mit zwei Energien ist es die Menge im KRAFTSTOFFTANK (Liter), nie die kWh der Batterie: die werden aus `battery_pct` und der Batteriegröße errechnet | Home |
| `position` | `{"lat": .., "lon": .., "street": "..", "place": ".."}` | gültige Koordinaten; `street` (mit Hausnummer) und `place` (Ort) sind optionaler Text bis 120 Zeichen: Kennt das Auto sie selbst, ersetzen sie die Adress-Abfrage für diesen Punkt (kein Server wird gefragt) und benennen den Ort der Fahrten | Home: Standort-Karte |
| `place` | Text | bis 120 Zeichen: der Ort, in dem das Auto ist, für sich (benennt die aktuelle Stelle und die Fahrten; `position.place` im selben Paket geht vor) | Ortsnamen |
| `street` | Text | bis 120 Zeichen: die Straße (mit Hausnummer) für sich; `position.street` im selben Paket geht vor | Ortsnamen |
| `ignition` | Wahrheitswert | `true` = an | Home-Plakette, „Geparkt seit“ |
| `doors` | Objekt `Name → Wahrheitswert/null` | `true` = offen, `false` = zu, `null` = Namen entfernen | Home-Plakette, Sicherheits-Seite |
| `windows` | Objekt `Name → Wahrheitswert/null` | wie `doors` | Home-Plakette, Sicherheits-Seite |
| `locked` | Wahrheitswert | `true` = verriegelt | Sicherheits-Seite |
| `warnings` | Objekt `Code → Text / Objekt / null` | eine Meldung des Autos; `null` entfernt den Code; der Code besteht aus Kleinbuchstaben, Ziffern und `_` (bis 32), der Text hat bis 120 Zeichen, höchstens 16 Codes. Ein Code mit einer Ziffer (`p0420`, `u0100`) steht unter dem Text, so geschrieben wie ein Diagnosegerät es tut (`P0420`), ein reiner Wort-Schlüssel (`washer_fluid`) nicht. **Den Verlauf führt die App selbst:** seit wann eine Meldung da ist, wie oft sie wiedergekommen ist und bei welchem Kilometerstand; eine Meldung, die weggeht, bleibt als *gespeicherte* stehen (die neuesten 30 je Auto). Angezeigt wird sie als *Dauerhaft* (jetzt da und nie weg gewesen), *Sporadisch* (kommt und geht), *Ausstehend* oder *Gespeichert* (wieder weg). Ein Plugin, das mehr weiß, schickt statt des Textes ein **Objekt** - `{"text": "...", "status": "permanent", "count": 4, "first": "2026-11-20T08:15:00Z", "odometer_km": 41200, "priority": 2}`: nur `text` ist Pflicht; `status` ist `permanent` (auch `static`, `confirmed`, `active`), `sporadic` (`intermittent`), `pending` oder `stored` (`history`, `inactive`); `count` 1 … 99999; `first` die Zeit des ersten Auftretens; `priority` 1 … 3. Was das Plugin sagt, gilt vor dem, was die App gezählt hat. Ein Abbild (`GET …/data`) gibt weiter `Code → Text` | Home: Widget „Fahrzeugmeldungen“, Seite Sicherheit |
| `speed_kmh` | Zahl | 0 … 450 | Home: Fahrzeugdaten |
| `outside_temp_c` | Zahl | -60 … 70 | Home: Fahrzeugdaten |
| `battery_12v_v` | Zahl | 0 … 30 (Volt) | Home: Fahrzeugdaten |
| `battery_pct` | Zahl | 0 … 100 (Hochvoltbatterie eines Elektroautos, Plug-in-Hybrids oder Range Extenders) | Home: Fahrzeugdaten, die Batterie unter dem Tank |
| `charging` | Wahrheitswert | `true` = lädt | Home: Fahrzeugdaten |
| `charge_power_kw` | Zahl | 0 … 1000 | Home: Fahrzeugdaten (beim Laden) |
| `tyre_pressure_bar` | Objekt `fl/fr/rl/rr → Zahl/null` | 0 … 8 bar; `null` entfernt ein Rad | Home: Fahrzeugdaten |
| `coolant_temp_c`, `oil_temp_c` | Zahl | -40 … 200 (°C) | Home: Fahrzeugdaten |
| `cabin_temp_c` / `target_temp_c` | Zahl | -40 … 80 / 5 … 40 (°C) | Home: Fahrzeugdaten |
| `climate_on` | Wahrheitswert | `true` = Klimaanlage läuft | Home: Fahrzeugdaten |
| `heading_deg` | Zahl | 0 … 360 | (wird gespeichert, für Plugins und Fahrten) |
| `consumption_l_100km` | Zahl | 0 … 100 (l oder kWh je 100 km, vom Auto) | Home: Fahrzeugdaten |
| `consumption_kwh_100km` | Zahl | 0 … 100 (kWh je 100 km, vom Auto): der elektrische Teil eines Autos mit zwei Energien; sein Kraftstoff ist `consumption_l_100km` | Home: Fahrzeugdaten |
| `service_due_days` / `service_due_km` | Zahl | Tage / km bis zum Service des Autos; negativ = überfällig | Home: Fahrzeugdaten |
| `oil_change_due_days` / `oil_change_due_km` | Zahl | Tage / km bis zum Ölwechsel; negativ = überfällig | Home: Fahrzeugdaten, Fahrzeugmeldungen |
| `plugged` | Wahrheitswert | `true` = Ladekabel steckt | Home: Fahrzeugdaten |
| `charge_limit_pct` / `charge_minutes_left` | Zahl | 0 … 100 / 0 … 5000 | Home: Fahrzeugdaten |
| `charge_state` | Text | eines von `unplugged`, `plugged`, `waiting`, `charging`, `finished`, `fault`: was eine Wallbox tut, in einem Wortschatz | Laden: Wallbox-Karte |
| `charge_session_kwh` / `charge_session_minutes` | Zahl | 0 … 5000 kWh / 0 … 100000 min: die Energie und die Dauer der Ladung, die läuft oder zuletzt lief, wie die Wallbox sie zählt | Laden: Wallbox-Karte, genaue kWh einer gebuchten Ladung |
| `charge_voltage_v` / `charge_current_a` / `charge_phases` | Zahl | 0 … 1000 V / 0 … 1000 A (der Strom, der fließt) / 0 … 3 genutzte Phasen | Laden: Wallbox-Karte |
| `charge_current_limit_a` | Zahl | 0 … 1000 A: das an der Wallbox eingestellte Limit | Laden: Wallbox-Karte |
| `charge_total_kwh` | Zahl | 0 … 1 000 000 000 kWh: der Zähler der Wallbox über ihr ganzes Leben (er steigt nur) | Laden: Wallbox-Karte |
| `charge_temp_c` | Zahl | -60 … 200 (°C): die Temperatur der Wallbox | Laden: Wallbox-Karte |
| `charge_mode` / `charge_fault` | Text | bis 40 / 120 Zeichen: der Modus der Wallbox, in ihrem eigenen Wort / was los ist, in ihren eigenen Worten (ein leerer Text = nichts ist los) | Laden: Wallbox-Karte |
| `parking_brake` | Wahrheitswert | `true` = angezogen | Home: Fahrzeugdaten (wenn angezogen) |
| `lights` | Objekt `Name → Wahrheitswert/null` | `true` = an; Namen `low_beam`, `high_beam`, `hazard`, `parking` (andere wie geschrieben) | Home: Fahrzeugdaten |
| `adblue_level_pct` / `adblue_range_km` | Zahl | 0 … 100 / 0 … 50000 (Harnstofflösung eines Diesels) | Home: Fahrzeugdaten |
| `dpf_soot_g` / `oil_ash_g` | Zahl | 0 … 500 / 0 … 2000 (Gramm: der Ruß im Partikelfilter eines Diesels, gemessen / die Asche des Öls darin, die nicht verbrennt) | Home: Fahrzeugdaten (wenn angehakt) |
| `dpf_regen_km_since` / `dpf_regen_h_since` | Zahl | 0 … 100000 (km / Stunden seit der letzten Regeneration des Filters) | Home: Fahrzeugdaten (wenn angehakt) |
| `dpf_regen_aborted` | Zahl | 0 … 1000000: wie viele Regenerationen abgebrochen wurden | Home: Fahrzeugdaten (wenn angehakt) |
| `oil_level_pct` / `oil_warning` | Zahl / Boolean | 0 … 100 / `true` = das Auto fordert auf, das Öl zu prüfen | Home: Fahrzeugdaten |
| `speed_limit_kmh` | Zahl | 0 … 250, das Limit, das das Auto gerade liest | Home: Fahrzeugdaten |

### Autos mit zwei Energien (Plug-in-Hybrid, Range Extender, Benzin und Gas)
Ein Auto, dessen Fahrzeugdaten eine zweite Energie nennen, hat zwei Füllstände, und jedes Feld meint EINEN davon: `fuel_level_pct` und `fuel_amount` sind der **Kraftstofftank** (Liter, kg), `battery_pct` ist die **Batterie** (ihre kWh werden mit der Batteriegröße errechnet). Die erste Energie des Autos ist die große Zahl auf Home (mit `range_km`), die zweite der Balken darunter, bei einer Batterie mit `electric_range_km`. Ein Auto mit EINER Energie liest sie wie bisher (ein Elektroauto darf seine Batterie als `fuel_level_pct` oder als `battery_pct` liefern). Ladungen und Tankungen werden unterschieden: eine Ladung, die aus `charging` / `battery_pct` bemerkt wird, ist ein Eintrag der elektrischen Energie, eine Tankung, die aus `fuel_level_pct` bemerkt wird, einer des Tanks; bei `POST …/refuel` sagt das optionale `"energy": "electric"` (oder `"fuel"`), welche es war – die Menge ist dann in kWh –, ohne ist es die erste Energie. `consumption_l_100km` ist der Verbrauch des Kraftstoffs, `consumption_kwh_100km` der elektrische. Prüfe vorher `two-energies` in `features`.

### Türen und Fenster
- **Namen:** Kleinbuchstaben, Ziffern und `_`, bis 32 Zeichen, mit einem Buchstaben beginnend; höchstens 16 je Objekt. Empfohlene Namen bekommen eine übersetzte Beschriftung: Türen `front_left`, `front_right`, `rear_left`, `rear_right`, `trunk`, `hood`; Fenster `front_left`, `front_right`, `rear_left`, `rear_right`, `sunroof`. Jeder andere Name wird so angezeigt, wie er geschrieben ist.
- **Links/rechts** gilt aus Sicht des Fahrersitzes nach vorn, unabhängig von der Lenkradseite.
- **Nur die gesendeten Namen ändern sich.** Sende eine einzelne Tür bei einer Änderung oder den ganzen Satz – beides geht. `null` entfernt einen Namen.
- **Ein Plugin kann eine einzelne Tür oder ein einzelnes Fenster belegen statt des ganzen Objekts.** Neben `doors` und `windows` gibt es Kanäle für die einzelnen mit Bezeichnung: `doors.front_left`, `doors.front_right`, `doors.rear_left`, `doors.rear_right`, `doors.trunk`, `doors.hood` und `windows.front_left`, `windows.front_right`, `windows.rear_left`, `windows.rear_right`, `windows.sunroof` (in `claims` und in der Schnittstellen-Auswahl der Einstellungen; **keine** Schlüssel einer Lieferung – du sendest weiter `{"windows": {"front_left": true}}`). Ein Plugin, das das ganze `windows` belegt, sperrt jedes Fenster für die anderen; ein Plugin, das ein Fenster belegt, sperrt das ganze `windows` (und dieses Fenster) für die anderen – zwei Plugins dürfen verschiedene einzelne Fenster belegen. Ein Name, den niemand belegt, bleibt für alle offen; einer, den ein anderes Plugin belegt, wird aus deiner Lieferung weggelassen, und die Antwort sagt `"windows.front_left": "ignored (taken by <Plugin>)"`. Jedes Plugin, das es schon gibt, läuft unverändert weiter: Es belegt wie bisher das ganze Objekt.
- **Genauso für einen Reifen:** Die Kanäle `tyre_pressure_bar.fl`, `.fr`, `.rl`, `.rr` übernehmen nur dieses Rad. Geliefert wird weiter das Objekt `tyre_pressure_bar`; ein Rad, das ein anderes Plugin hält, wird ausgelassen, die anderen werden gespeichert.
- Jeder Wert merkt sich, **wann das Auto ihn gemeldet hat**; die Seiten zeigen „letztes Signal vor 5 Min.“. Sende `measured_at` (eine ISO-Zeit wie `2026-11-20T08:15:00Z` oder Sekunden seit 1970) mit, wenn du weißt, wann das Auto wirklich gemeldet hat – diese Zeit bleibt erhalten, nie eine Zeit in der Zukunft, und ein Wert bekommt nie eine ältere Zeit als zuvor. Ohne sie zählt die Ankunft, **aber ein Wert, der genau dem gespeicherten entspricht, ist keine Neuigkeit**: erneutes Senden der gemerkten Werte (zum Beispiel nach einem Neustart von Car Assistant oder des Plugins) lässt das Auto nicht so aussehen, als hätte es gerade gemeldet. Werte aus gebundenen Home-Assistant-Entitäten tragen die Zeit, die Home Assistant angibt (`last_reported` / `last_updated`). Werte laufen nicht ab: Meldet das Auto im Stand nichts, sende nichts – der letzte Zustand bleibt mit seinem Alter stehen.

## Größere Lieferungen
- **gzip:** jeder `POST` darf `Content-Encoding: gzip` senden. Die Grenzen zählen die **entpackte** Größe (eine kleine Datei kann nicht aufquellen); eine kaputte Datei antwortet `400 invalid_gzip`.
- **Spur (Fahrten)** – `POST /api/v1/vehicles/<id>/track`, bis zu 500 Punkte je Anfrage, je Auto bleiben die neuesten 50 000:
  ```
  {"points": [{"ts": "2026-11-15T08:00:00Z", "lat": 52.5, "lon": 13.4, "speed_kmh": 30}]}
  ```
  `ts` ist optional (Standard: jetzt); die Uhr des Autos kann nicht gestellt sein, sende die Zeit, die du kennst. Der neueste Punkt wird auch zur aktuellen Position und Geschwindigkeit des Autos. Zurücklesen mit `GET …/track?since=<ISO-Zeit>&limit=200`. **Fahrten:** eine Folge von Punkten ohne Lücke über zehn Minuten wird zur Fahrt im Fahrtenbuch (Datum, Zeiten, Start-/Zielort, Strecke, Route), sobald zehn Minuten nichts Neues kam; zwei Punkte genügen für eine Teilstrecke (der kurze Rückweg vom Einkauf), eine Folge unter 0,3 km oder mit nur einem Punkt fällt weg - nie vor Ablauf der zehn Minuten. Was ein Plugin senden sollte, damit eine Fahrt richtig beurteilt wird: [Wie aus Positionen eine Fahrt wird](#wie-aus-positionen-eine-fahrt-wird).
- **Rohsignale** – `POST /api/v1/vehicles/<id>/signals` mit `{"signals": {"kombi.odo_km": 52340, "pc.override": true, "alter.name": null}}`. Für Werte ohne eigenes Feld oben (Flags, Diagnose, alles Autospezifische). Namen: Kleinbuchstaben, Ziffern, `_` und `.`, bis 64 Zeichen; Werte werden als Text gespeichert (bis 2000 Zeichen); `null` entfernt einen; höchstens 300 je Auto. Die App **speichert und zeigt** sie nur (Seite *Debug & Log*) und deutet sie nicht. Zurücklesen mit `GET …/signals`. **Angekündigt (noch nicht erzwungen):** Ein Signal, mit dem keine Zeile deines Plugins verbunden ist (eine Zeile mit dem Kanal *Getrennt* und genau diesem Namen, siehe [Plugins](plugins.de.md)), wird einmal am Tag im Log des Plugins gemeldet; eine spätere API-Version kann freie Werte nur noch über eine solche Zeile annehmen (Namen, die eine Zeile nicht haben kann - mit Punkt oder länger als 32 Zeichen - werden nicht gemeldet und bleiben vorerst, wie sie sind). Heute wird nichts abgelehnt.
- **Ereignisse** – `POST /api/v1/vehicles/<id>/events` mit `{"events": [{"type": "speed_sign", "ts": "2026-11-15T08:00:00Z", "text": "50", "value": 50, "lat": 52.5, "lon": 13.4}]}`: alles mit Zeit und vielleicht einem Ort (gelesene Verkehrszeichen, überfahrene Ortsgrenzen, Warnungen). `type` besteht aus Kleinbuchstaben, Ziffern, `_` und `.` (bis 40); `text` bis 200 Zeichen, `value` eine Zahl, `lat`/`lon` nur zusammen; bis 200 je Anfrage, je Auto bleiben die neuesten 2000. Zurücklesen mit `GET …/events?type=speed_sign&since=<ISO-Zeit>&limit=200`.
- **Diagnose-Scan** – `POST /api/v1/vehicles/<id>/scan`: der Bericht EINES Scans der Steuergeräte (OBD2 oder was das Auto sonst hergibt); zurücklesen mit `GET …/scans?since=<ISO-Zeit>&limit=20`. Die App spricht nie selbst mit dem Auto - das Plugin tut es und liefert, was es gelesen hat:
  ```
  {"ts": "2026-12-06T09:30:00Z", "odometer_km": 52340, "vin": "…",
   "units": [{"id": "01", "name": "Motor", "codes": [
       {"code": "P0420", "text": "Katalysator-Wirkungsgrad unter Grenzwert", "status": "permanent", "count": 3, "freeze": {"rpm": 2100, "coolant_temp_c": 88}},
       "P0171"]},
     {"id": "03", "name": "Bremsen", "codes": []}],
   "values": {"battery_12v_v": 12.4, "rpm": 780}}
  ```
  `units` ist Pflicht (1 … 64 Steuergeräte): ein Gerät mit leerem `codes` **hat geantwortet und ist sauber** - ein Gerät, das nicht antwortete, steht einfach nicht in der Liste. Ein Code ist ein Text oder ein Objekt mit `code` (Buchstaben, Ziffern, `- . _`, bis 16, in Großbuchstaben gezeigt) und optional `text` (200), `status` (`permanent` - auch `confirmed`, `active` -, `sporadic`, `pending`, `stored` - auch `history`, `inactive`: das Gerät behält den Code nur in seinem Speicher, der Fehler ist jetzt nicht da; die Wörter von `warnings`), `count` (1 … 99999) und `freeze` (bis zu 12 `Name → Zahl` des Freeze-Frames). `values` (bis zu 24 `Name → Zahl`) sind Live-Werte zum Zeitpunkt des Scans. Namen mit Einheit am Ende - `rpm`, `speed_kmh`, `coolant_temp_c`, `intake_temp_c`, `oil_temp_c`, `ambient_temp_c`, `load_pct`, `throttle_pct`, `fuel_trim_pct`, `fuel_level_pct`, `map_kpa`, `baro_kpa`, `voltage_v`, `battery_12v_v`, `odometer_km` - bekommen ein Wort in der Sprache der Seite und die Einheiten der Person; jeder andere Name wird so gezeigt, wie er geschrieben ist. `ts` ist optional (Standard: jetzt, nie in der Zukunft), `odometer_km` und `vin` gelten wie bei `…/data` (die VIN wird nur verglichen). **Dasselbe `ts` ist derselbe Scan:** die Antwort ist `{"result": "duplicate"}`, er wird einmal aufgehoben. Pro Auto bleiben die neuesten 60 Scans. **Der Tab *Diagnose* der Sicherheits-Seite ist eine Diagnose, die die Person beginnt:** Ein Knopf deines Plugins mit dem Befehl `scan` startet sie, der Tab wartet auf einen Scan, der NACH dieser Anfrage gespeichert wird (zehn Minuten, dann sagt er, dass das Auto nicht geantwortet hat) und zeigt ihn dann - jeden Fehler als *neu* oder *weiter da* gegenüber dem Scan davor, im Fenster seines Steuergeräts; die Scans davor stehen als Verlauf. Nur die Fehler, die jetzt da sind, zählen (Kachel, Punkt am Tab, die Meldung über einen neuen Code): Ein Code mit dem Status `stored` und einer, den der Scan davor hatte und dieser nicht, steht im **Archiv** seines Geräts. Ein Gerät darf `info` tragen (bis zu 10 `Name → Text`, je 60 Zeichen) mit dem, was du von ihm gelesen hast - `model`, `part_number`, `software`, `hardware`, `odx`, `serial`, `coding`, `manufacturer`, `protocol` bekommen ein Wort der Seite, jeder andere Name steht so da, wie er geschrieben ist. Ein `name` aus der Standardliste (`Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive`; jede Schreibweise) wird in der Sprache der Seite mit einem passenden Symbol gezeigt. Achte auf `scan-report` in `features`. Ein Button eines Plugins darf den Befehl `scan` tragen (siehe [Plugins](plugins.de.md), *Befehle ans Auto*): die App lehnt ihn ab, solange das Auto meldet, dass die Zündung aus ist.

  **Die App erklärt die Codes selbst** (Fähigkeit `fault-catalog`): Titel, Beschreibung, mögliche Ursachen und Symptome der allgemeinen Codes (`P0…`, `P2…`, `P3…`, `U0…`, `U3…`, `B0…`, `C0…`; Englisch und Deutsch, andere Sprachen zeigen den englischen Text) kommen aus einem Katalog, der mit der App mitkommt ([OBDex](https://github.com/foerbsnavi/obdex), CC0-1.0, siehe `NOTICE.md`) - zur Laufzeit wird nichts abgerufen. Der Katalog wird mit den ersten fünf Zeichen von `code` gesucht, so findet `P0420-11` den Eintrag `P0420`; ein Code eines Herstellers (`P1…`, `B1…`, fünfstellige und ähnliche) wird nur mit Code und Familie gezeigt (und mit den Worten *Keine Beschreibung zu diesem Code*, wenn du keinen `text` geschickt hast), nichts wird geraten. **Du musst keinen `text` senden:** tust du es, bleibt er als zusätzliches Detail (*Zusatz*) neben dem Titel des Katalogs stehen - es sei denn, er nennt diesen Titel schon; wo der Katalog keinen Eintrag hat, ist dein `text` der Titel. Auch ein `warnings`-Eintrag, dessen Text nur sein Code ist, bekommt den Titel des Katalogs. **Ein NEUER Code** - einer, der im Scan davor nicht war - wird einmal gemeldet (die Meldung *Meldungen des Autos* der Benachrichtigungen der Person, erneut erst, wenn er weg war und wiederkam); der erste Scan eines Autos ist die Grundlage und wird nicht gemeldet, ein Scan, der älter als zwei Tage ist, ist keine Neuigkeit.

  **Den Fehlerspeicher löschen** (Fähigkeit `clear-faults`): Ein Knopf mit `"command": "clear_faults"` (siehe [Plugins](plugins.de.md), *Befehle ans Auto*) erscheint auf dem Tab *Diagnose* im Fenster jedes Steuergeräts, das im Ergebnis der begonnenen Diagnose Codes hat. Die App fragt zuerst - in einem Warnfenster, dessen *Ja*-Knopf nach drei Sekunden geht -, sendet nur, solange das Auto nicht meldet, dass die Zündung aus ist, höchstens 6 Befehle pro Minute, und schreibt eine Zeile ins Protokoll des Plugins; deine Route bekommt `{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "de", "unit": "7E0", "expect": 2}` - `unit` so, wie dein Scan es nannte, `expect` die Zahl der Codes, die die Person gesehen hat. Die Sicherheit bleibt beim Plugin: antworte `{"ok": false, "message": "…"}`, wenn `expect` nicht zu dem passt, was das Steuergerät jetzt meldet, und liefere danach den nächsten Scan - der Tab wartet darauf.
  **Die Fehlertexte EINES Autos** (Fähigkeit `fault-catalog-plugin`): Ein Plugin, das die Codes des Herstellers kennt, kann sie liefern, einmal je Version seiner Liste: `POST /api/v1/vehicles/<id>/fault-catalog` mit `{"version": "2", "entries": [{"unit": "01", "num": "12AB34", "code": "B1630-02", "en": "Short circuit to ground", "de": "Kurzschluss nach Masse"}]}`. `unit` ist die `id` des Steuergeräts wie im Scan, `num` die Nummer, die das Gerät meldet (Hex-Ziffern, bis zu zehn; `0x` und Leerzeichen werden entfernt, kleine Buchstaben werden groß) - **dieselbe Nummer kann in jedem Steuergerät etwas anderes heißen, darum ist das Paar der Schlüssel.** `code` (der Code, den eine Person liest) ist optional, `en` und `de` sind optional, eines von beiden ist nötig (bis 160 Zeichen; die andere Sprache ist der Rückfall). Bis zu 20.000 Einträge je Auto, der Body bis 4 MB nach dem Entpacken - und er darf gezippt kommen (`Content-Encoding: gzip`). Die Liste ERSETZT die des Autos; ein leeres `entries` entfernt sie; ein falscher Eintrag gibt `422` und nichts wird gespeichert. `GET /api/v1/vehicles/<id>/fault-catalog` antwortet `{"version", "entries", "updated"}` (`null` / `0` ohne Liste) - die Liste nur senden, wenn dort eine ältere Version steht. **Im Scan** darf ein Fehler `num` tragen (und braucht dann keinen `code`: der Code ist der aus der Liste, sonst die Nummer selbst): die App sucht `(unit, num)` zuerst in der Liste DIESES Autos und zeigt deren Text in der Sprache der Seite (die andere Sprache, wenn eine fehlt; was du als `text` geschickt hast, bleibt als *Zusatz*, wenn es nicht dasselbe sagt); was die Liste nicht kennt, erklärt der allgemeine Katalog wie bisher. Die Liste gehört zu diesem Auto und zu dem Plugin, das sie geschickt hat: sie geht mit diesem Plugin, wenn es entfernt wird, und ist Teil der Sicherung des Autos.

  **Wie weit die Diagnose ist** (Fähigkeit `scan-state`): Eine Diagnose, die die Person beginnt, dauert Minuten - erst muss das Auto sich melden, dann werden die Steuergeräte nacheinander gelesen. Ein Plugin kann sagen, wie es steht: `POST /api/v1/vehicles/<id>/scan-state` (derselbe Token wie für den Scan), bei jeder Änderung und höchstens alle fünf Sekunden:
  ```
  {"state": "waiting", "expected_in_s": 72, "interval_s": 120}
  {"state": "reading", "phase": "dtc", "n": "3/11",
   "units": [{"id": "7E0", "name": "Engine", "state": "read", "codes": 2}, {"id": "7E1", "name": "Transmission", "state": "reading"}]}
  ```
  **Jeder Schlüssel ist optional** (unbekannte Schlüssel und falsche Typen werden übergangen; die Antwort ist `{"ok": true}`, ein Body, der kein Objekt ist, bekommt `422`). Nur das neueste Wort wird behalten, und es zählt nur für die Diagnose, die VOR seiner Ankunft begonnen wurde - ein Wort von davor oder eines, das gesendet wird, während ein Fehlerspeicher gelöscht wird, wird übergangen. `state`: `waiting` (die Anfrage ist da, das Auto hat sich noch nicht gemeldet: der Reiter zeigt eine Uhr, *Warte auf das Auto*), `reading` (das Auto hat den Auftrag genommen - das nimmt die App auch für einen fehlenden oder unbekannten Zustand: *Diagnose läuft*, mit den Steuergeräten, wie sie kommen), `done` (alles ist gelesen, der Bericht folgt) und die Enden ohne Ergebnis - `no_contact`, `refused`, `aborted`, `cancelled`: der Reiter wartet sofort nicht mehr, sagt warum und bietet den Knopf wieder an. `expected_in_s` (0 … 3600): die Sekunden, bis das Auto sich voraussichtlich meldet, ab dem Moment des Sendens - der Browser zählt von dort herunter (`"overdue": true`: der Kontakt kam nicht, die Uhr zeigt Punkte). `phase` (`ids` - Steuergeräte suchen, `dtc` - Fehlercodes lesen, `ident` - Gerätedaten lesen) und `n` (`"3/11"` oder eine Zahl) sagen, was gerade geschieht. `units` (bis zu 64): `id` wie im Scan, `name` (ein englischer Standardname wird in der Sprache der Seite mit seinem Symbol gezeigt), `state` (`pending`, `reading`, `read`, `failed`) und `codes` (wie viele bisher gefunden wurden). `since` und `interval_s` werden angenommen und nicht gezeigt. Das Ergebnis bleibt der Scan: **der Bericht von `POST …/scan` beendet das Warten immer.** Das Wort nur senden, wenn `scan-state` in `features` steht; *Diagnose beginnen* und *Diagnose wiederholen* sind für das Plugin dieselbe Anfrage.
- **Bordcomputer-Werte** – `POST /api/v1/vehicles/<id>/trip-summary` mit `{"ts": "2026-11-15T08:30:00Z", "distance_km": 12.5, "consumption_l_100km": 8.2, "avg_speed_kmh": 26, "minutes": 28}` (alles optional, mindestens ein Wert). Die Werte des Fahrtenspeichers des Autos gehen an die Fahrt, die innerhalb von 20 Minuten um `ts` endete (auf der Fahrtenkarte und der Fahrtseite gezeigt); gibt es die Fahrt noch nicht, warten sie bis zu 3 Tage darauf. Beim Zündung-Aus senden.
- **Tankung** – `POST /api/v1/vehicles/<id>/refuel` mit `{"date": "2026-11-15", "odometer_km": 52340, "amount": 41.5, "price_total": 72.3, "full_tank": true}` (alles optional; `amount` in Litern oder kWh; `energy`: `fuel` oder `electric` – bei einem Auto mit zwei Energien, welche es war). Nutze es, wenn das Auto merkt, dass der Tank gesprungen ist. Es wird ein Eintrag im Tankbuch, markiert mit `api:<Plugin-Name>`; gibt es für diesen Tag und Kilometerstand (±5 km) schon einen Eintrag, wird nichts angelegt. Erfinde nie eine Menge - lass sie weg, wenn du sie nicht kennst; ein Mensch ergänzt den Eintrag.
- **Einträge einer Integrationsseite** – `POST /api/v1/vehicles/<id>/modules/<Integration>/<Seite>` (die Integration muss installiert sein und laufen) mit `{"rows": [{"values": {...}}, {"id": 5, "values": {...}}], "delete": [7]}`: ein Eintrag ohne `id` wird angelegt, einer mit `id` geändert (Felder mit *once* behalten ihren ersten Wert), `delete` entfernt Einträge. Die Werte werden genau wie im Formular geprüft; ein falscher Wert lehnt die ganze Anfrage ab (`422`). Höchstens 500 Einträge je Anfrage. So liefert ein Plugin zum Beispiel die Steuergeräte der Integration *Coding*.


## Wie aus Positionen eine Fahrt wird

Die Fahrten macht Car Assistant selbst. Ein Plugin liefert nur **Positionen** (`POST …/track`) und, wenn es sie kennt, die **Zündung** (`POST …/data` mit `ignition`). Was die App damit macht - und was ein Plugin senden muss, damit eine Fahrt richtig beurteilt wird:

| | |
|---|---|
| **Ein Punkt** | `lat`, `lon` und die Zeit der Messung als `ts` (eine ISO-Zeit mit Zone, `2026-11-15T08:00:00Z`; eine Zeit ohne Zone zählt als UTC); `speed_kmh`, wenn bekannt. Die Zeit, zu der das Auto den Punkt **gemessen** hat, nicht die der Anfrage. Jeden Punkt nur **einmal** senden (doppelte werden nicht aussortiert). |
| **Wie oft** | Solange das Auto fährt, genügt ein Punkt alle paar Sekunden bis einmal pro Minute. Eine Lücke von mehr als **zehn Minuten** beendet eine Fahrt - ein Tracker, der nur alle zehn Minuten oder seltener meldet, macht keine Fahrten. |
| **Reihenfolge** | Die Punkte werden nach ihrer Zeit geordnet, sie dürfen also in Paketen kommen (bis 500 je Anfrage, die neuesten zuletzt). Eine Fahrt ohne Netz gesammelt? Sende sie **auf einmal**: eine Fahrt, die eine Anfrage älter als zehn Minuten hinterlässt, ist schon eine Fahrt im Fahrtenbuch, und die Punkte der nächsten Anfrage machen eine zweite. Eine lange Fahrt ausdünnen (alle 10 s ein Punkt genügt), damit sie hineinpasst. |
| **Ende einer Fahrt** | Zehn Minuten ohne neuen Punkt - oder **sofort**, wenn nach dem letzten Punkt die Zündung aus gemeldet wird (`ignition: false`, mit `measured_at`, wenn du weißt, wann sie ausging). |
| **Die Zündung** | `true` = das Auto ist eingeschaltet (läuft oder fahrbereit), `false` = aus (Schlüssel gezogen, Standby). Senden, **wenn sie sich ändert**, nicht mit jeder Position. Sie setzt *geparkt seit* auf Home und beendet die Fahrt sofort. Melde also die **echte Zündung** (den Schlüssel), nie die Motordrehzahl, einen Start-Stopp-Motor (er geht an jeder roten Ampel aus) oder eine Verbindung, die abbricht: Jedes `false` nach einem Punkt beendet die Fahrt, und aus einer Fahrt werden mehrere. Melde `false` erst, wenn das Auto ein oder zwei Minuten aus geblieben ist - mit `measured_at` = wann es ausging. |
| **Ein Halt** | Meldungen, die 15 Minuten oder länger aus höchstens 250 m um einen Ort kommen (ein Handy, das in einen Laden mitgenommen wird), sind ein **Halt**: Hinweg und Rückweg sind zwei Fahrten, die Zeit dazwischen gehört zu keiner. |
| **Geparkt** | Keine Positionen eines geparkten Autos senden (oder dabei `ignition: false` senden): das Zittern von ein paar Metern hielte sonst eine Fahrt offen. |
| **Was wegfällt** | Eine Fahrt unter 0,3 km oder aus einem einzigen Punkt (für eine kurze Teilstrecke genügen zwei Punkte). |
| **Nicht raten** | Keine „zuletzt bekannte" Position wiederholen, keinen Punkt ohne GPS-Signal: lieber nichts senden als etwas Falsches. |

Eine Fahrt erscheint, wenn sie zu Ende ist. Ortsnamen kommen aus der Kartenabfrage, wenn die Person sie erlaubt hat; Verbrauch und Durchschnittsgeschwindigkeit kommen vom Bordcomputer des Autos (`trip-summary`), nicht aus den Positionen.

## Sag, wer sendet (freiwillig)

Eine Fahrt, die ein Plugin aufgezeichnet hat, sagt, **wer sie aufgezeichnet hat**: *Von Beispiel-Auto 8.1 aus der Position des Autos aufgezeichnet*. Das Plugin erkennt die App am **Token**, die Version an dem **Paket, das installiert ist** (was ein *Update* ändert) - ein Plugin, das aus einer Quelle installiert ist, muss dafür nichts tun.

Ein Programm, das **getrennt von seinem Paket** aktualisiert wird (ein Programm im Auto, ein Skript auf einem Raspberry Pi), kann in einem Header der Anfrage sagen, welche Version wirklich läuft:

```
X-Plugin-Version: 8.1
```

- Buchstaben, Ziffern und `. _ + ~ -`, bis 40 Zeichen. Alles andere wird **ignoriert** - ein falscher Header kostet nie eine Lieferung, und ein älteres Car Assistant liest ihn einfach nicht (nach `plugin-version` in `features` von `GET /api/v1` schauen).
- Die Version, die ein Plugin sendet, gilt vor der installierten. Ein Token, das zu keinem Paket gehört (ein Skript mit einem Token aus *Verbindungen*), heißt nach dem Namen des Tokens.
- Der Name steht auf jeder Fahrt, die das Plugin **von da an** aufzeichnet: *gestern 8.0, heute 8.1* lässt sich an den Fahrten selbst ablesen. Eine Fahrt von vorher behält, was sie sagte. Wird ein Plugin aktualisiert, während das Auto fährt, nennt die Fahrt beide (`Beispiel-Auto 8.0 → Beispiel-Auto 8.1`).
- Heute liest nur `…/track` den Header (die Fahrten sagen es); jede andere Anfrage ignoriert ihn, ein Programm darf ihn also mit **allen** seinen Anfragen senden und muss sich nicht merken, wo.

## Zum Fahrzeug hin: ein Schalter (erster Schritt)
Alles oben fließt **vom** Plugin **zu** Car Assistant. Nur ein kleiner Satz Schalter fließt in die andere Richtung: Sie werden im Dashboard gesetzt, das Plugin **liest** sie nur. Der erste ist **Debug**:
```
GET /api/v1/vehicles/<id>/control   →   {"ok": true, "control": {"debug": false, "interval_s": 120}}
```
Jedes `POST …/data` antwortet mit demselben `control`-Objekt; ein Plugin, das regelmäßig meldet, muss also nicht extra abfragen. Der Schalter wird von einer Person im Dashboard gesetzt (*Auto → Weiteres → Integrationen & Plugins → Debug & Protokoll*). Dieselbe Seite setzt `interval_s` (30, 60, 120, 180 oder 300; Standard 120): wie oft die Person das Plugin gern melden hätte. Es ist eine Bitte - ein Plugin darf während der Fahrt schneller und beim Parken langsamer melden.

Solange **Debug an** ist, soll das Plugin seine Protokollzeilen senden:
```
POST /api/v1/vehicles/<id>/logs
{"lines": [{"level": "debug", "message": "CAN-Frame 0x3C0 dekodiert"}, "reine Textzeilen gehen auch"]}
```
`level` ist `debug`, `info`, `warn` oder `error` (Standard `info`), `ts` ist optional (ISO-Zeit), `message` bis 500 Zeichen, bis zu 50 Zeilen pro Aufruf. **Ist Debug aus, lautet die Antwort `409 debug_off` und nichts wird gespeichert** – ein Plugin darf dann keine Logs senden. Das Dashboard behält die neuesten Zeilen **je Plugin** (Standard 1000; *Einstellungen → System → Plugin-Protokolle* stellt es ein, die ältesten gehen zuerst), zeigt sie auf der Seite *Debug & Protokoll* (Filter je Plugin) und löscht sie, wenn das Plugin entfernt wird.

## Zurücklesen
```
GET /api/v1/vehicles/<id>/data   →   {"ok": true, "data": {...}, "updated": {"doors": "2026-11-13T18:00:00+00:00", ...}}
```
Dieselbe Form wie der POST-Body plus Ankunftszeit jedes Werts – zum Testen eines Plugins.

```
GET /api/v1/vehicles/<id>/rows   →   {"ok": true, "rows": {"soot": {"raw": "1580", "value": 15.8, "unit": "g", "channel": "", "updated": "2026-12-15T10:00:00+00:00", "error": ""}}}
```
Die Zeilen DIESES Plugins (seine Einstellungen vom Typ `items`, siehe [Plugins](plugins.de.md)) als Werte, je Zeilen-ID: `raw` was gesendet wurde, `value` nach der Umwandlung des Administrators, `unit`, `channel` (leer bei einer Zeile ohne Kanal: der Rohwert ist dann das freie Signal, das wie die Zeilen-ID heißt, umgewandelt beim Lesen) und wann es ankam. Ein Token, das zu keinem Plugin gehört, bekommt `404 no_plugin`. In `features` als `rows` aufgeführt.

## Weitere Endpunkte
- `GET /api/v1` – prüft das Token; liefert `version`, `connector` und die erlaubten `fields`.
- `GET /api/v1/vehicles/<id>/connection` – das Zugriffstoken des Kontos, mit dem sich die Person in einem Einrichtungsschritt vom Typ `oauth` angemeldet hat; die App erneuert es zuerst, wenn es innerhalb einer Minute endet (`?step=<id>`, `?renew=1`). Antwortet `404 not_connected`, `409 login_required`, `502 provider_unreachable`. Siehe [plugins.de.md](plugins.de.md#der-einrichten-ablauf-setupflow).
- `GET /api/v1/vehicles` – das Fahrzeug, das dieses Token nutzen darf.

## Antworten und Fehler
Erfolg: `{"ok": true, "result": {"odometer_km": "stored", …}}`. Fehler haben die Form `{"error": "<code>", "message": "…"}`: `401` Token fehlt/ungültig, `403` Token gilt nicht für dieses Fahrzeug, `404` Fahrzeug unbekannt, `400` Body ist kein JSON, `413` Body zu groß, `422` ungültiger Wert (die Meldung nennt das Feld).

## Gute Praxis für Plugins
- Bei Änderung senden, nicht öfter als alle paar Sekunden. Unveränderte Werte nicht endlos wiederholen.
- Nur senden, was das Auto wirklich meldet. Nie geratene oder erfundene Werte.
- Die Signale deines Autos auf die Standardnamen oben abbilden; fahrzeugspezifische Details bleiben im Plugin.
- Ein Plugin pro Auto; bei einem bekannt gewordenen Token *Neues Token* nutzen.

## Beispiel
[`docs/examples/push_data.py`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py) – nur Python-Standardbibliothek. Dasselbe geht mit `curl`, Node, einem Home-Assistant-`rest_command` oder einem Mikrocontroller.

## Stabilität und Kompatibilität (ein Versprechen an alle, die Plugins schreiben)
Menschen schreiben eigene Plugins und Integrationen, deshalb gilt: **was heute funktioniert, funktioniert weiter**. Die Regeln:

- **`/api/v1` ist eingefroren.** Innerhalb von `v1` ändern sich bestehende Felder, ihre Bedeutung und die Antworten bestehender Endpunkte nicht so, dass ein Plugin kaputtgeht. Es kommen nur **Ergänzungen** dazu: neue optionale Felder in Anfragen, neue Schlüssel in Antworten, neue Endpunkte, neue erlaubte Werte. Ein Plugin muss **Schlüssel in Antworten, die es nicht kennt, ignorieren**.
- **Eine Schnittstelle, ein Plugin.** Ein Plugin darf bei einem Fahrzeug Felder für sich *belegen* (das Home-Assistant-Plugin tut es für das, was eine Person verbindet; jedes Plugin kann es mit `claims` in seiner `plugin.json`). Solange dieses Plugin an ist, wird jede andere Quelle dieses Fahrzeugs für diese Felder ignoriert: Die Antwort von `POST …/data` sagt für jedes davon `"range_km": "ignored (taken by <Plugin>)"`, der Rest der Lieferung wird wie üblich gespeichert. Nichts wird von selbst belegt: Ein Feld, das niemand belegt hat, steht jedem Plugin offen.
- **Zwei Quellen, ein Feld.** Wer ein Feld mit `measured_at` sendet, wird nach dieser Zeit beurteilt: Eine **ältere** Messung ersetzt die gespeicherte nie (ein langsames Plugin kann das Auto nicht auf einen älteren Stand zurücksetzen), derselbe Zeitpunkt geht an den, der zuletzt ankam. Ohne `measured_at` zählt die Ankunft.
- **Fähigkeiten.** `GET /api/v1` liefert auch `features`, Namen neuerer Fähigkeiten: `measured_at`, `plugin-settings`, `oil-change` (`oil_change_due_*`), `trip-summary`, `position-names` (`position.street` / `position.place`), `refuel-notify` (ein Tanken ohne Menge wird gemeldet), `connection` (das Zugriffstoken einer Anmeldung mit einem Konto), `warning-details` (eine Meldung von `warnings` als Objekt mit Status, Häufigkeit, erster Zeit und Kilometerstand), `two-energies` (die Felder `electric_range_km` und `consumption_kwh_100km` und `energy` bei `refuel`: siehe *Autos mit zwei Energien*), `plugin-version` (der Header `X-Plugin-Version`: siehe *Sag, wer sendet*), `scan-report` (`POST …/scan`), `fault-catalog` (die App erklärt die allgemeinen Fehlercodes selbst), `clear-faults` (der Befehl `clear_faults`), `scan-state` (`POST …/scan-state`: wie weit die Diagnose ist), `fault-catalog-plugin` (`POST …/fault-catalog`: die Fehlertexte eines Autos). Namen vor der Nutzung prüfen.
- **Erst nachsehen, dann senden.** `GET /api/v1` liefert `version`, `api` und `fields` (was dieses Car Assistant annimmt). Ein älteres Car Assistant beantwortet ein unbekanntes Feld mit `422 unknown_field`; ein Plugin, das ein neueres Feld nutzen will, prüft also zuerst, ob es in `fields` steht (Beispiel: `measured_at`).
- **Nichts wird still geändert oder entfernt.** Eine Funktion, die sich ändern, ersetzt werden oder wegfallen soll, wird zuerst als **veraltet angekündigt**: im Changelog, in diesen Dokumenten (ein Hinweis *Veraltet* mit dem Datum der Entfernung und dem, was man stattdessen nutzt) und – wo es um eine Anfrage geht – mit den Antwort-Headern `Deprecation: true` und `Sunset: <Datum>`. Der Ersatz gibt es **zum Zeitpunkt** der Ankündigung.
- **Frist.** Eine veraltete Funktion funktioniert nach der Ankündigung **für eine genannte Zeit** unverändert weiter und wird erst danach entfernt. **Feste Fristen legen wir mit dem offiziellen Release 1.0 fest** (solange Car Assistant in Beta ist, 0.x, kündigen wir jede solche Änderung im Changelog an und lassen den alten Weg so lange wie vernünftig möglich weiterlaufen, versprechen aber noch keine feste Zeit). Einzige Ausnahme sind Sicherheitskorrekturen (kürzer, mit Nennung des Grundes).
- **Brechende Änderungen** kommen nur in einer **neuen API-Version** (`/api/v2`); wie lange `v1` danach verfügbar bleibt, wird ebenfalls mit 1.0 festgelegt.
- **Die Paketdatei (`plugin.json`)** folgt denselben Regeln: neue Schlüssel sind optional, alte funktionieren weiter; Schlüssel, die ein älteres Car Assistant nicht kennt, werden ignoriert, ein Paket kann also mehrere Versionen bedienen.
- **Sicherungen:** jedes ältere Sicherungsformat bleibt wiederherstellbar ([Sicherung](backup.de.md)).
- **Beta (0.x):** wir halten uns an die Grundsätze schon jetzt (nichts still, nur Ergänzungen, erst ankündigen), damit Plugins, die heute entstehen, bei 1.0 nicht neu geschrieben werden müssen. Die festen Fristen folgen mit 1.0.

**Aktuell veraltet:** nichts. Wird etwas angekündigt, tragen alle Antworten, die es berühren, die üblichen HTTP-Header `Deprecation: true`, `Sunset: <Datum>` (wenn ein Datum gesetzt ist) und einen `Link` auf diesen Abschnitt; eine `POST`-Antwort, die ein veraltetes Feld benutzt hat, nennt es unter `deprecated` (`field`, `since`, `sunset`, `use`). Diese Header sind nur ein Etikett, das sagt „das ändert sich – siehe Doku“; die Funktion läuft weiter. Ein Plugin gegen ein aktuelles Car Assistant testen und die Header der Antworten ansehen.

*Für die Maintainer:* jede Änderung an der API oder der Paketdatei wird vor dem Zusammenführen gegen diese Liste geprüft (siehe `CLAUDE.md`).

- `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` – die Einträge einer Seite einer installierten, laufenden [Integration](integrations.de.md) dieses Autos (zum Beispiel die Sender des Webradios), in ihrer Reihenfolge. `secret`-Felder (Zugangscodes) sind nie darin enthalten.
