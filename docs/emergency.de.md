# Regionen für die Notfallkarte

[🇬🇧 English](emergency.md) · 🇩🇪 Deutsch · [🇵🇱 Polski](emergency.pl.md)

Die **Notfallkarte** und die **Checklisten** von [Panne und Unfall](guide.de.md#panne-und-unfall) (eine Integration, die du selbst hinzufügst) kennen die Nummern zum Anrufen und die Schritte **je Region**. Eine Region ist **Daten im Paket**, kein Code: Ein Land hinzuzufügen heißt, dem Paket ein Objekt hinzuzufügen. In der App muss sich nichts ändern.

## Wo die Regionen liegen

Im Paket der Integration: der Schlüssel `"emergency": {"regions": [ ... ]}` seiner `plugin.json` ([Integrationen](integrations.de.md)). Jede Region ist ein Objekt mit einer **`id`**. Vier sind im offiziellen Paket *Panne & Unfall*:

| `id` | Name | Baut auf |
|---|---|---|
| `world` | International (jedes Land) | - (die Basis, auf der jede andere Region aufbaut) |
| `eu` | Europa (EU) | International |
| `de` | Deutschland | Europa |
| `pl` | Polen | Europa |

Solange niemand eine Region wählt, startet ein Auto mit der Region des **Landes der App** (*Einstellungen → System → Region → Land*; Home Assistant kennt es, sonst die Sprache): *Deutschland*, *Polen* und für jedes andere Land *Europa*. Die Wahl triffst du in den Einstellungen der Integration (*Region*): *Nach dem Land der App* oder eine Region. Eine Region, die zum Paket kommt, kommt auch in die Auswahl `region` unter `settings` derselben `plugin.json`.

Weil die Regionen Daten des Pakets sind, kommt ein neues Land mit einem **Update des Pakets** - ohne neue Version von Car Assistant. Das Paket sagt in `min_app`, welchen Car Assistant es braucht ([Quellen](sources.de.md)).

## Wie eine Region aussieht

```json
{
  "id": "xx",
  "extends": "eu",
  "name": { "en": "Example country", "de": "Beispielland" },
  "note": { "en": "Guidance for the Example country. It does not replace the instructions of the police.", "de": "..." },
  "numbers": [
    { "id": "police", "number": "123", "label": { "en": "Police", "de": "Polizei" } },
    { "id": "emergency", "number": "112", "label": { "en": "Fire brigade and ambulance" } }
  ],
  "lists": {
    "accident": {
      "title": { "en": "After an accident" },
      "steps": [ { "en": "Stop where it is safe and switch on the hazard lights." } ]
    }
  }
}
```

- **`extends`** nennt die Region, auf der diese aufbaut. Was die Datei nennt, **ersetzt**, worauf sie aufbaut: eine Nummer mit derselben `id`, eine Liste mit demselben Schlüssel. Alles andere wird übernommen. Eine Kette beliebiger Länge geht; eine Schleife wird abgeschnitten.
- **`numbers`** stehen auf der Karte und am Ende jeder Liste. Eine `number` enthält Ziffern, ein führendes Plus, Leerzeichen und `()-./`, sonst nichts (ein Test prüft es). Gib jeder eine `id`, damit eine Region, die auf deiner aufbaut, sie ersetzen kann.
- **`lists`**: Die Schlüssel, die die App kennt, sind `accident`, `breakdown`, `fire` und `electric` (die letzte zeigt sich nur bei einem Auto, das geladen werden kann: schreibe `"only": "electric"` in die Liste). Ein anderer Schlüssel geht auch und steht nach diesen.
- **Texte** sind entweder eine einfache Zeichenkette oder ein Objekt mit einer Sprache je Schlüssel. **Englisch ist der Rückfall**: schreibe immer `en` und jede andere Sprache, die du kannst. Fehlt eine Sprache, wird Englisch gezeigt.

## Regeln für die Schritte

- Kurz, in der Reihenfolge, in der man sie tut, eine Sache je Schritt, in der Sprache eines Menschen, der unter Schock steht: *Schalte die Warnblinkanlage ein*, nicht *Die Warnblinkanlage ist zu aktivieren*.
- Nenne etwas als **Regel des Landes** nur, wenn du sicher bist und sie beständig ist (eine Nummer, die Pflicht zur Ersten Hilfe). Alles andere bleibt allgemein. Die Seite sagt am Ende, dass die Listen allgemeine Hinweise sind und keine Rechtsberatung; bleib dabei.
- Keine Namen, keine Marken, keine privaten Nummern. Eine Nummer muss eine sein, die jeder im Land anrufen kann.

Eine Region wird aus dem installierten Paket gelesen: ein geändertes Paket (ein Update) gilt sofort. Das offizielle Paket liegt im [Quellen-Repository](https://github.com/Matze89x/ha-car-assistant-sources) (`integrations/emergency`): Eine neue Region kommt dorthin (ein Pull Request), damit jeder, der dort lebt, sie mit dem nächsten Update des Pakets hat.
