# Plugin-Design

[🇬🇧 English](plugin-design.md) · 🇩🇪 Deutsch

Die Einstellungsseite eines Plugins zeichnet Car Assistant selbst, sie sieht also **ohne eigenes CSS** wie der Rest der App aus. Diese Seite nennt die wenigen Regeln, die Felder für das Aussehen und ein vollständiges Beispiel. Sie ist für Menschen und KI-Assistenten gedacht (siehe [Plugin mit einem KI-Assistenten](plugin-ai.de.md)). Alles hier ist freiwillig: Ein Plugin, das nichts davon nutzt, läuft weiter und sieht aus wie bisher.

**Zuerst die Bilder:** [Muster für Plugins](plugin-gallery.de.md) zeigt jede Art von Einstellung und Seite mit den Zeilen der `plugin.json`, die sie erzeugen.

## Die Regeln in Kürze

1. **Ein kurzer Hinweis.** Ein Feld hat ein `label` und bei Bedarf EINEN kurzen `help` (etwa 120 Zeichen, hart begrenzt auf 300). Erklärungen gehören auf eine eigene Anleitungsseite (`kind: "frame"`), nicht auf die Einstellungsseite.
2. **Kein Symbol an einer Zeile.** Der `help` eines Feldes erscheint als kleiner grauer Text; mit `help_fold: true` klappt er hinter einem kleinen Pfeil weg.
3. **Reiter für Themen, Abschnitte für Gruppen.** Ein Reiter ist ein Thema (`label` bis 40 Zeichen, optional `icon`). Ein `section` gruppiert Felder in einem Reiter; beginne einen Reiter nicht mit einem Abschnitt, der nur den Reiternamen wiederholt.
4. **Seltenes einklappen.** Experten-Einstellungen kommen in eine `group` (eingeklappt, außer mit `open: true`).
5. **Speichern steht unten rechts, andere Knöpfe links.** Das macht die App.
6. **Symbole stammen aus dem Satz der App** (`icon` am Plugin, Reiter, Abschnitt oder an der Gruppe). Ein unbekannter Name wird verworfen.
7. **Eine Karte hat etwa sechs Felder oder ein Thema.** Mehr: auf Reiter oder Gruppen verteilen.

## Die Mittel

| Schlüssel | An | Was er tut |
|---|---|---|
| `icon` | Plugin, `tab`, `section`, `group` | ein Symbol aus dem Satz der App (zum Beispiel `settings`, `tools`, `bell-outline`, `ev-station`; alle Namen: `python tools/check_plugin.py --icons`) |
| `columns: 2` | `tab` | zwei Spalten ab Tablet-Breite (eine auf dem Handy); `section`, `group`, Listen und Textfelder nehmen die ganze Breite |
| `help` | `tab` | die Info-Kachel oben im Tab: ein, zwei einfache Sätze, was man hier tut (in `l10n` übersetzbar) |
| `l10n.<lang>.name_label` / `value_label` | `list` | die Namen der beiden Zellen einer Liste in einer anderen Sprache |
| `wide: true` | ein Feld | nimmt in einem zweispaltigen Reiter die ganze Breite |
| `help_fold: true` | ein Feld | der Hinweis klappt weg (ein Tipp öffnet ihn) |
| `type: "group"` | Einstellungen | eine einklappbare Gruppe: Jedes Feld danach gehört dazu, bis zur nächsten `group` oder `section`; `label`, `help`, `icon`, `open`, `show_if` |
| `style: "segmented"` | `select`, `radio` | die Optionen in einer Zeile (2 bis 6), die gewählte markiert |
| `style: "chips"` | `multiselect` | die Optionen als antippbare Chips statt Schalterzeilen |
| `copy: true` | `value` | ein Knopf *Kopieren* neben dem Wert (eine Adresse, die man woanders einfügen muss) |

Der erste Tab eines Plugins ist immer das *Allgemein* der App (Anmeldung, Token, Protokoll und Deinstallieren stehen dort), egal wie du ihn nennst: dein erster eigener Tab ist der *zweite*, oder setze deine ersten Einstellungen vor jeden `tab`, dann stehen sie auch in *Allgemein*.

Die bestehenden Typen (`text`, `password`, `number`, `slider`, `bool`, `select`, `radio`, `multiselect`, `list`, `textarea`, `color`, `date`, `time`, `url`, `email`, `value`, `info`, `section`, `tab`) und `show_if` stehen in [Plugins](plugins.de.md).

## Seiten des eigenen Dienstes (`kind: "frame"`)

Eine Seite deines Dienstes erscheint in einem Rahmen. Lade das Kit der App über den Parameter `kit` (`/frame-kit.css?theme=<Design>`) und baue mit diesen Klassen: `.stack` (eine Spalte von Fenstern mit EINEM Abstand), `.card`, `.hint`, `.fields` / `.fields.cols` (zwei Spalten ab 700 px), `.rows` (Linien zwischen den Zeilen, keine am Rand), `.row` (Name links, Wert rechts), `.switch-row` mit `input.switch` (der runde Schalter), `.seg` (Wahlknöpfe), `.steps` mit `li.done|run|err|wait` (Fortschritt), `.fold` (einklappbar), `.empty`, `.badge`, `.notice`, `.bar` (andere Knöpfe links, die Hauptaktion rechts). Die Seite bekommt `lang` in ihrer Adresse: Schreibe die Texte dafür und nimm sonst Englisch.

## Ein vollständiges Beispiel

```json
{
  "id": "example-charger",
  "name": "Example charger",
  "version": "1.0",
  "kind": "plugin",
  "icon": "ev-station",
  "settings": [
    {"type": "tab", "id": "main", "label": "Charger", "icon": "ev-station", "columns": 2},
    {"key": "status", "type": "value", "label": "Status", "state": {"ok": ["Ready"], "warn": ["Waiting"]}},
    {"key": "address", "type": "value", "label": "Address", "copy": true},
    {"key": "mode", "type": "select", "style": "segmented", "label": "Mode", "default": "normal",
     "options": [{"value": "normal", "label": "Normal"}, {"value": "eco", "label": "Eco"}, {"value": "fast", "label": "Fast"}]},
    {"key": "limit", "type": "slider", "label": "Charging limit", "min": 50, "max": 100, "step": 5, "unit": "%", "default": "80"},
    {"type": "section", "label": "Messages", "icon": "bell-outline"},
    {"key": "notify", "type": "bool", "label": "Tell me when it is full", "help": "A message on your phone.", "help_fold": true},
    {"key": "services", "type": "multiselect", "style": "chips", "label": "Show", "options": [{"value": "a", "label": "Cost"}, {"value": "b", "label": "Power"}]},
    {"type": "group", "label": "Expert", "icon": "tools", "help": "Only change this if you know why."},
    {"key": "poll", "type": "number", "label": "Ask every (seconds)", "default": "60", "wide": true},
    {"type": "tab", "id": "more", "label": "More"},
    {"key": "note", "type": "textarea", "label": "Note"}
  ]
}
```

Prüfe es mit `python tools/check_plugin.py <Ordner>`: Er warnt bei langen Hinweisen, einem Reiter, der mit einem Abschnitt beginnt, mehr als etwa acht Feldern in einem Reiter ohne Gruppe und unbekannten Symbolen.
