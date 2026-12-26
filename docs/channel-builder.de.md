# Der Kanalbaukasten

[🇬🇧 English](channel-builder.md) · 🇩🇪 Deutsch

[Hier anfangen](start-here.de.md) · [Werte umwandeln](conversion.de.md) · [Alle Plugin-Schlüssel](plugins.de.md) · [Plugin-API](api.de.md)

Der Kanalbaukasten ist der Baustein, mit dem **die Person in deinem Plugin Kanäle anlegt**: eigene Zeilen, jede mit einem Namen, der Quelle des Wertes, dem Kanal, in den er geht, einer Umwandlung und dem Rohwert neben dem Ergebnis. **Er ist der empfohlene Einstieg für eine saubere Anbindung.** Dein Programm liefert, was es liest, und wandelt nichts um. Welcher Wert in welchen Kanal geht und wie, entscheidet die Person für jedes Auto, ohne eine neue Version deines Plugins.

## Anfangen mit drei Befehlen
```
python tools/new_plugin.py my-sensors --channels --out my-source
python tools/plugin_dev.py my-source/plugins/my-sensors
python tools/check_plugin.py my-source/plugins/my-sensors
```

Der erste legt ein Plugin mit einem kleinen Programm an, eine Kopie von [examples/channel-builder](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/channel-builder). Der zweite startet es in einem echten Car Assistant auf deinem Rechner: Öffne die Einstellungen des Plugins und lege eine Zeile an. Der dritte ist die Paketprüfung. Dann trägst du dein Gerät oder deinen Webdienst in `read_source()` von `service/main.py` ein und benennst in `plugin.json`, was es liefern kann.

## Was die Person sieht
Auf der Einstellungsseite des Plugins (*Plugins → Verwalten → Einstellungen*):

1. Ein Fenster *Kanäle* mit dem Knopf *Hinzufügen*.
2. In der neuen Zeile einen **Namen** und die **Quelle**: ein Feld deines Plugins, mit einem Fenster, das die Werte auflistet, die du kennst (tippen geht weiterhin).
3. Den **Plugin-API-Kanal**. Jeder Kanal der App steht dort als *Offen* oder *Besetzt* (ein anderes Plugin belegt ihn, er lässt sich nicht wählen); *Füllt auch …* sagt, dass ein anderes Plugin ihn zuletzt gesendet hat. *Getrennt* heißt: kein Kanal.
4. Die **Umwandlung**: ein Ausdruck in Jinja, mit *Hilfe zu Jinja* und *Beispiele anhängen* ([Werte umwandeln](conversion.de.md)).
5. **Rohdaten** (was zuletzt ankam) und **Ausgabe** (was die Umwandlung daraus macht). Die *Ausgabe* folgt schon beim Tippen. Einen neueren Rohwert zeigt die Seite, wenn du sie neu öffnest.
6. In einer Zeile mit Kanal schickt der **Blitz-Knopf** das Ergebnis der gespeicherten Umwandlung für den letzten Rohwert sofort an den Kanal.
7. **Speichern** sichert Zeilen und Umwandlungen. Der Papierkorb entfernt eine Zeile nach Rückfrage; auch das gilt erst mit *Speichern*.

Eine Zeile ohne Kanal zeigt ebenfalls Rohdaten und Ausgabe und hat ein Feld *Einheit*. Die Umwandlung sieht, wer das Plugin verwalten darf. Eine neue Zeile bekommt ihren Rohwert, sobald sie gespeichert ist und dein Programm gesendet hat.

## Das Paket
Eine vollständige `plugin.json`; das Programm ist `service/main.py`:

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

| Feld einer Zeile | Wofür |
|---|---|
| `label` (`text`) | der Name, im Kopf der Zeile. Mit `"name": false` nummeriert die App die Zeilen selbst (`row_1`, `row_2`, …) |
| `source` (`text`) | wo dein Programm den Wert findet. `search` listet die bekannten auf (bis zu 300); ein `select`-Feld geht auch |
| `target` (`interface`) | der Kanal. `single` lässt die Kanäle weg, die mehrere Werte auf einmal nehmen |
| `unit` (`text`) | die Einheit einer Zeile ohne Kanal (eine Zeile mit Kanal hat die Einheit des Kanals) |
| `last` (`value`, leeres `label`) | **nötig**: Erst damit wird die Zeile zum Aufklappen, und darin stehen Umwandlung, Rohdaten und Ausgabe |

Für die anderen Sprachen kommt `l10n` dazu (das Beispiel hat Deutsch, Polnisch und Französisch). Alle Schlüssel der Zeilen: [plugins.de.md](plugins.de.md#einstellungsseite).

## Was dein Programm tut
**1. Die Zeilen lesen.** Ein Dienst findet sie in seiner `settings.json` (er wird nach jedem *Speichern* neu gestartet); ein eigenes Skript fragt `GET /api/v1/vehicles/<id>/plugin-settings` und findet dasselbe Objekt unter `settings`:

```
{"channels": {"_custom": [
  {"id": "row_1", "label": "Oil", "source": "temperature", "target": "oil_temp_c"},
  {"id": "row_2", "label": "Door", "source": "door", "target": "doors.front_left"},
  {"id": "row_3", "label": "My level", "source": "level", "unit": "%"}]}}
```

**2. Eine Zeile mit Kanal:** Schicke den Rohwert unter dem Namen des Kanals. Ein Name mit Punkt ist ein Teil eines Objekts (nur `car.diag.*` ist als Ganzes ein Name):

```
POST /api/v1/vehicles/<id>/data
{"oil_temp_c": 3632}

POST /api/v1/vehicles/<id>/data
{"doors": {"front_left": "closed"}}
```

Die Umwandlung der Person wirkt **vor** den üblichen Prüfungen. Ein Wert, den der Kanal nicht nimmt, weist die ganze Anfrage ab (`422`), darum schickt das Gerüst eine Anfrage je Kanal: Eine fehlende Umwandlung hält keinen anderen Kanal auf. Der Rohwert steht trotzdem in der Zeile, damit die Person die Umwandlung schreiben kann.

**3. Eine Zeile ohne Kanal:** Schicke den Rohwert für die Zeile ([Einzelheiten](api.de.md#rohwerte-deiner-zeilen)):

```
POST /api/v1/vehicles/<id>/rows
{"values": {"row_3": 128}}
```

**4. Zurücklesen**, wenn du wissen willst, was daraus wurde:

```
GET /api/v1/vehicles/<id>/rows
{"ok": true, "rows": {
  "row_1": {"raw": 90.05, "value": 90.05, "unit": "°C", "channel": "oil_temp_c", "updated": "2026-12-15T10:00:00+00:00", "error": "", "skipped": false},
  "row_3": {"raw": "128", "value": 128, "unit": "%", "channel": "", "updated": "2026-12-15T10:00:00+00:00", "error": "", "skipped": false}}}
```

Bei einer Zeile mit Kanal sind `raw` und `value` beide das, was die App gespeichert hat; bei einer Zeile ohne Kanal ist `raw`, was du geschickt hast, und `value` der Wert nach der Umwandlung.

Mit der Hilfsbibliothek eines Dienstes (`carassistant_sdk.py`):

| Aufruf | Was er tut |
|---|---|
| `ca.settings()["channels"]["_custom"]` | die Zeilen, wie die Person sie eingestellt hat |
| `api.send({"oil_temp_c": 3632})` | der Rohwert einer Zeile mit Kanal |
| `api.send_rows({"row_3": 128})` | die Rohwerte von Zeilen ohne Kanal (`None` entfernt) |
| `api.rows()` | je Zeilen-ID das, was die App hat, nach der Umwandlung |

## Grenzen
- **Es braucht ein Programm, das die Plugin-API aufruft:** einen Dienst deines Plugins oder ein eigenes Skript oder Gerät mit dem Token des Plugins. Die App selbst liest für diese Zeilen nichts.
- **Nur Plugins.** Eine Integration hat keinen Token und bekommt keine Umwandlung; ein [Connector ohne Code](plugins.de.md#verbindungen-ohne-code-connector) füllt keine Zeilen.
- Die Quelle wird getippt oder aus der Liste deiner `plugin.json` gewählt; die App kann in deinem Gerät nicht nach weiteren suchen.
- *Speichern* sichert die ganze Einstellungsseite, nicht eine einzelne Zeile, und die Rohdaten darauf frischen sich nicht von selbst auf.
- Eine Umwandlung hat höchstens 200 Zeichen, ein Rohwert über `POST rows` höchstens 2000, ein Aufruf höchstens 300 Zeilen.
- `min_app` `0.9.10` oder neuer (`POST rows`).

## Und Home Assistant?
Das [Home-Assistant-Plugin](home-assistant.de.md) ist **dieselbe Idee, fest in der App eingebaut**: Die Person wählt Entitäten, die App liest sie selbst und bietet Suche und Live-Werte. Für Entitäten von Home Assistant nimmst du `bridge` und schreibst kein Programm. Es ist eine eigene Seite: Die Schlüssel oben gelten dafür nicht.
