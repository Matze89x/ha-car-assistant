# Ladesäulen-Anbieter

[🇬🇧 English](charge-providers.md) · 🇩🇪 Deutsch

Elektroautos finden Ladesäulen rund ums Auto (oder um dich) auf der Seite **Laden** (Ladesäulensuche) des Fahrzeugs: mit Steckern und Leistung, sortiert nach Entfernung oder Leistung, gefiltert nach *mindestens 22 / 50 / 150 kW*. Die Stecker sind die des Autos: trag einmal im Fahrzeugpass (*Energie*) den **AC-Stecker** und den **Schnelllade-Stecker** ein (*Typ 2, Typ 1, NACS / CCS, CHAdeMO, NACS*), dann zeigt die Suche nur die Säulen, die einen davon haben - in der Suche gibt es nichts mehr zu wählen (ohne Eintrag zeigt sie jeden Stecker und sagt, wo man ihn einträgt). Nichts wird abgefragt, bevor du auf Suchen drückst, und nichts geht woandershin als an die Quelle, die du gewählt hast.

**Was sie nicht sagen kann: ob ein Ladesäule gerade frei ist.** Keine offene Quelle liefert das verlässlich (Open Charge Map hat einen von Nutzern gepflegten Status, OpenStreetMap keinen; die Live-Daten, die die Betreiber in der EU veröffentlichen müssen, gehen an nationale Zugangspunkte, in einem Format, das von Land zu Land verschieden ist). Die Seite sagt das und zeigt nichts, was sie nicht weiß.

## Quellen

| Quelle | Schlüssel | Daten | Lizenz |
|---|---|---|---|
| **OpenStreetMap** (eingebaut) | keiner | Position, Name, Betreiber, Stecker und Leistung, soweit die Karte sie kennt (`amenity=charging_station`, `socket:*`), Gebühr, Öffnungszeiten, Zugang | ODbL - *© OpenStreetMap-Mitwirkende* steht unter der Liste. Abgefragt über die öffentliche Overpass-Schnittstelle, eine Anfrage je Gebiet alle fünf Minuten, mit erkennbarer Kennung. Antwortet dieser Server nicht, geht dieselbe Frage (das Gebiet: Position und Radius) weiter an drei andere öffentliche Overpass-Server (overpass.openstreetmap.fr, overpass.kumi.systems, overpass.private.coffee) |
| **Open Charge Map** (als Datei mitgeliefert) | ein kostenloser Schlüssel **von dir** (openchargemap.org -> Profil -> *my apps*) | weltweites Register: Stecker, Leistung, Betreiber, Anzahl, Nutzungskosten, Status | Die Daten haben **gemischte Lizenzen**. Car Assistant fragt nur Daten mit offener Lizenz ab (`opendata=true`) und nennt den **Datenlieferanten jeder Ladesäule** darunter. Beiträge von Personen stehen unter CC BY 4.0 |

Es gibt keinen eingebauten Schlüssel: Du trägst deinen unter dem Zahnrad auf der Seite Laden ein. Ohne ihn wird bei Open Charge Map nichts abgefragt.

**Die Suche wartet auf ihre Quelle** – wie die Tankstellensuche ([fuel-providers.de.md](fuel-providers.de.md)). Sagt Home Assistant sein Land, ist die Suche erst offen, wenn eine Quelle bereit ist: Die Karte sagt das in einem gelben Hinweis, und die zwei Tabs, das Adressfeld und die Filter lassen sich nicht drücken. Bereit ist eine Quelle, wenn ihr **Schlüssel gespeichert** ist (sie wird dann zuerst genutzt, vor OpenStreetMap), wenn sie keinen braucht (eine eigene Datei für dein Land, siehe unten) oder wenn du unter dem Zahnrad **OpenStreetMap wählst** (*Die Seite startet mit*), das keinen Schlüssel braucht. Sagt Home Assistant sein Land nicht, wartet nichts und OpenStreetMap wird genutzt.

## Eine eigene Quelle (eine JSON-Datei)

Wie die Spritpreis-Anbieter ([fuel-providers.de.md](fuel-providers.de.md)) ist eine Quelle **eine JSON-Datei** - Daten, nie Code - in `<Datenordner>/chargeproviders/`. Die mitgelieferte `chargeproviders/ocm.json` ist das Vorbild:

```json
{
  "id": "x",
  "name": "Example register",
  "countries": ["NO"],
  "license": "CC BY 4.0",
  "attribution": "Charging points: Example register, CC BY 4.0",
  "url": "https://api.example.com/charging",
  "params": { "lat": "{lat}", "lon": "{lon}", "km": "{radius_km}" },
  "key": { "header": "X-API-Key", "url": "https://example.com/get-a-key" },
  "items": "results",
  "fields": {
    "lat": "position.lat", "lon": "position.lon", "name": "{title}", "address": "{street}, {zip} {town}",
    "operator": "operator.name", "points": "numberOfPoints", "fee": "usageCost", "hours": "openingHours",
    "access": "access", "provider": "{dataProvider}", "operational": "status.operational"
  },
  "connections": { "path": "connectors", "type": "type", "kw": "powerKW", "count": "quantity" },
  "max_radius_km": 25
}
```

- `id` (`a-z`, `0-9`, `-`, `_`; nicht `osm`), `name`, `countries` (ISO-Codes: dort wird die Quelle zuerst angeboten), `license` und `attribution` (**stehen bei den Ergebnissen - halte ein, was der Datenhalter verlangt**).
- `url` (nur https), `method` (`GET` oder `POST`), `params`, `headers`: Werte dürfen `{lat}`, `{lon}`, `{radius_km}`, `{radius_m}` und `{key}` enthalten.
- `key`: `{"param": "apikey", "url": "..."}` oder `{"header": "X-Key", "url": "..."}`. Die Person trägt einen eigenen Schlüssel ein; ohne ihn wird nichts abgefragt und die Seite sagt es. Der Schlüssel geht in einem Header oder Parameter hinaus, liegt nur auf dem Server und wird nie protokolliert.
- `items`: wo die Liste in der Antwort steht (Punktpfad, leer = die Antwort selbst). `fields`: Punktpfade (`position.lat`) oder Vorlagen mit Feldern in Klammern (`{street} {number}`); nur `lat` und `lon` sind Pflicht. `provider` nennt den Datenlieferanten einer Ladesäule (steht darunter), `operational` ist ein Wahr-/Falsch-Feld.
- `connections`: `path` ist die Liste der Stecker einer Ladesäule, `type` der Name des Steckers (die Wörter werden auf *CCS, Typ 2, CHAdeMO, NACS, Typ 1, Haushalt, sonstige* abgebildet), `kw` die Leistung und `count` wie viele es davon gibt.
- `max_radius_km` (1 bis 100). Die Antwort wird fünf Minuten je Gebiet behalten.

Eine Datei, die nicht benutzt werden kann (nicht https, keine Koordinaten, vergebene id), wird mit einem Hinweis im Protokoll übergangen. **Bitte halte die Bedingungen des Dienstes ein, auf den du eine Datei richtest** - vor allem seine Lizenz und was er genannt haben will. Dateien für andere Regionen können als Beispiele in diesem Repository geteilt werden.

## Noch nicht dabei

- **Ladesäulenregister der Bundesnetzagentur** (Deutschland, CC BY 4.0, eine CSV von rund 50 MB mit täglichem Webdienst) und andere nationale Register: Sie sind Listen, keine „frag rund um einen Punkt"-Dienste, und passen deshalb nicht in eine Anbieter-Datei. Ein Länderpaket, das offline gelesen wird, kann folgen.
- **Live-Belegung** von den nationalen Zugangspunkten der EU (DATEX II): kommt je Land dazu, sobald ein Zugang ohne Vertrag nutzbar ist.
