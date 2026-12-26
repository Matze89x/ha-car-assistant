# Integrationen

[🇬🇧 English](integrations.md) · 🇩🇪 Deutsch

Eine **Integration** ist ein Zusatz, der *dem System hinzugefügt wird*: Seiten, Erinnerungen, Kacheln und Einstellungen für ein Auto, beschrieben in einer `plugin.json`. Sie wird auf der Seite *Integrationen* eingeschaltet, eingerichtet und wieder entfernt.

**Eine Integration hat keine API und kein Token.** Sie spricht weder mit einem Auto noch mit der Außenwelt und ruft die [Plugin-API](api.de.md) nie auf. Alles, was etwas von außen anbindet (ein Auto, die Cloud eines Herstellers, einen Webdienst, ein Gerät), ist ein **[Plugin](plugins.de.md)**; nur ein Plugin schickt Werte über die Plugin-API. Eine Integration darf später ein Plugin um Informationen bitten (das Plugin bietet die Schnittstelle), nie umgekehrt.

Heute eingebaut: Home Assistant (Entitäten-Bindungen), MQTT-Discovery, Benachrichtigungen, die **Karte** (siehe unten).

**Selber bauen:** Jeder kann eine Integration schreiben - sie ist eine Beschreibung, es ist also kein Code nötig (siehe unten). Nur wenn eine Integration eine eigene Seite als Werkzeug im Add-on braucht (`kind: "frame"`), darf sie einen [Dienst](plugins.de.md#plugins-mit-dienst) tragen. Teile sie mit der Community auf GitHub ([Quellen](sources.de.md)).

## Seiten (eine Integration ohne Code)

Eine Integration kann in ihrer `plugin.json` **Seiten** beschreiben. Car Assistant zeichnet sie, speichert die Einträge je Auto, und die Einträge gehören zur Fahrzeugsicherung. Aus so einem Paket wird nichts ausgeführt – es ist nur eine Beschreibung, deshalb kann jeder eine schreiben. Die zwei Ausnahmen, ein `service` und die `custom.js` / `custom.css` seiner Seiten, werden beim Installieren freigegeben ([Plugins](plugins.de.md#dateien-eines-pakets-downloads-ohne-dienst)).

```json
{
  "id": "my-stations", "kind": "integration", "name": "Stations", "version": "1",
  "icon": "play-circle-outline", "nav": true,
  "l10n": { "de": { "name": "Sender" } },
  "pages": [{
    "id": "list", "title": "Stations", "item": "Station", "sortable": true, "empty": "Nothing here yet.",
    "l10n": { "de": { "title": "Sender", "empty": "Noch nichts hier." } },
    "fields": [
      { "key": "name", "label": "Name", "type": "text", "required": true, "role": "title" },
      { "key": "url",  "label": "Stream", "type": "url", "required": true },
      { "key": "on",   "label": "On", "type": "bool" }
    ]
  }]
}
```

- **`icon`**: ein Name aus dem Symbolsatz der App (unbekannte Namen werden das Puzzleteil). **`nav`**: die Seite in der Navigation anbieten (sie steht in *Weiteres* jedes Autos, bei dem die Integration läuft).
- **Seite**: `id`, `title`, `item`, `empty` (Text der leeren Liste), `sortable` (hoch / runter), `order` (`{"by": "date", "dir": "desc"}`: die Liste wird nach diesem Feld sortiert, mit `desc` das Neueste zuerst; dann gibt es kein manuelles Hoch / Runter), `fields` (bis 20), bis zu 10 Seiten (mehrere Seiten bekommen eine Reiterleiste).
- **Feld**: `key`, `label`, `help`, `required`, `role` (`title` oder `subtitle`: der Kopf eines Eintrags) und ein `type`: `text`, `textarea`, `number`, `bool`, `select` (mit `options`), `url` (http/https), `hex` (Paare aus 0-9 A-F), `date` (Datumsauswahl, gespeichert als `JJJJ-MM-TT`, angezeigt im Datumsformat des Servers) und `secret` (siehe unten).
- **`once`**: Schreibt ein Plugin den Eintrag, behält das Feld seinen ersten Wert (zum Beispiel ein Originalwert); ein Mensch kann es jederzeit ändern. **`compare`** (an einem `hex`-Feld): wird Byte für Byte gegen ein anderes Hex-Feld gezeigt, geänderte Bytes sind markiert.
- **`group`** (ein kurzer Name, bis 40 Zeichen) und **`group_icon`** (ein Symbolname, gelesen am ersten Feld einer Gruppe): Felder, die mit demselben `group` aufeinander folgen, stehen im Formular für einen neuen Eintrag und unter *Daten bearbeiten* zusammen. Jede Gruppe ist ein Unterfenster mit Kopfband (ihr Symbol und ihr Name); die Felder darin sind nie breiter als zwei Spalten (auf einem kleinen Handy eine Spalte). Eine Seite, deren Felder keine oder nur eine Gruppe haben, zeigt ihre Felder ohne Unterfenster. Ordne die Felder so, wie die Gruppen gelesen werden sollen.
- **`l10n`**: Texte je Sprache (`name`, `description`, Seiten-`title` / `item` / `empty`, Feld-`label` / `help` / `group`); fehlt eine Übersetzung, steht der Originaltext da.
- Eine Integration hat einen **Ein/Aus-Schalter** auf ihrer Karte (und in der Liste unter *Navigation verwalten*): ausgeschaltet sind ihre Seite und ihr Eintrag unter *Weiteres* weg und die Karte bietet kein *Öffnen* an; die Einträge bleiben und sind beim Einschalten wieder da. Ob sie in der Leiste oder unter *Weiteres* steht, stellst du unter *Navigation verwalten* ein.
- Die **Einstellungsseite** einer Integration zeigt ihre Einstellungen und unten *Deinstallieren*, wie bei einem Plugin. Ohne `service` hat sie keine Protokoll-Karte (nichts davon läuft). Ob die Seite in der Leiste oder unter *Weiteres* steht, stellst du unter *Navigation verwalten* ein.
- Ein Plugin desselben Autos liest die Einträge mit `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` ([Plugin-API](api.de.md)).

Offizielle Beispiele liegen im [Quellen-Repository](https://github.com/Matze89x/ha-car-assistant-sources): *Coding* (Steuergeräte, Werkswert neben aktueller Codierung), *Additiv* (ein Additiv-Plan für den Kraftstoff) und *Panne & Unfall* (eine Notfallkarte, Checklisten, Kontakte und Protokolle) und *Tuning* (Umbaustufen, verbaute Teile, Tune-Versionen mit Hex-Vergleich, Messungen, Getriebeänderungen und Nachweise - nur Dokumentation, kein Flash-Werkzeug).


### Zugangscodes (`secret`)
Ein `secret`-Feld hält einen Code, der nicht herumliegen soll: einen Anmelde- oder Entsperrcode, zum Beispiel für ein Steuergerät. Er ist im Eintrag **verborgen** (`••••••`), bis jemand *Anzeigen* drückt (die Seite lädt dann mit sichtbarem Code neu und wird nie zwischengespeichert); im Formular ist das Feld leer und **ein leeres Feld behält den gespeicherten Code** (ein Häkchen entfernt ihn). Ein Code steht **nie** im Suchtext, wird **nie** an ein Plugin gegeben (`GET` lässt das Feld weg, `POST` ignoriert es) und **steht nicht in einer einfachen Sicherung**: Codes reisen nur im verschlüsselten Block einer Sicherung mit, die mit einer Passphrase gemacht wurde ([Sicherungen](backup.de.md)) – die frühere zweite Datei mit den Codes im Klartext ist von der Seite verschwunden (`/v/<Auto>/backup.zip?codes=1` macht sie weiterhin). Mit der System-Sicherung ist es genauso: ihre Codes liegen im Block. Ein `secret`-Feld taugt nicht für `order`.

### Seiten im Detail
- Eine **zweite Liste** braucht nichts Besonderes: eine weitere Seite angeben (bis zu 10, mit Reiterleiste). Ein Verlauf ist zum Beispiel eine Seite mit einem `date`-Feld, `order` danach und `search: true`.
- Eine Seite mit **zwei `title`-Feldern** zeigt das erste als kurzes Zeichen davor (eine Adresse, eine Nummer) und das zweite als Namen; `subtitle`-Felder bilden die zweite Zeile.
- Eine Seite mit einem **`compare`**-Feld bekommt je Eintrag eine aufklappbare Zeile: das Original (als *Werk* gezeigt) als EINE Zeile, darunter die aktuellen Bytes (nur ein geändertes zeigt seinen alten Wert), und für ein angetipptes Byte - untereinander - seine Werks- und aktuellen Bits, die acht **Bits mit Häkchen und je einer Notiz** (beim Aufklappen ist das erste Byte gewählt) und **Gruppen** von Bits, die zusammengehören: ihre Zeilen wachsen zu einem Block mit EINER Notiz (dem Namen der Gruppe) in der Mitte zusammen, mit einem Wert als Zahl und *Auflösen*; ein Byte kann mehrere Gruppen haben. Notizen und Gruppen bleiben beim Eintrag, der Zahl geänderter Bytes, **Neu = Werk**, einer Suche und **Nur geänderte**. Gespeichert wird nur mit dem eigenen **Speichern** des Eintrags; **Zurücksetzen** nimmt zurück, was noch nicht gespeichert ist. `search: true` fügt jeder Seite die Suche hinzu.
- Felder mit dem Namen `notes` (ein `textarea`) und das verglichene `hex`-Feld werden direkt in der Zeile bearbeitet; alle anderen Felder liegen hinter *Daten bearbeiten*.

### Import (`import`)
Eine Integration mit Seiten kann einen **Import** anbieten: `"import": ["logs"]` (nur Integrationen; `logs` ist heute die einzige Kennung: „die Diagnose-Logs, die die App lesen kann“). Die Seite bekommt dann eine Schaltfläche **Import**, die ein Fenster mit drei Schritten öffnet:

1. **Dein Log**: Die Datei wird in das Fenster gezogen oder ausgewählt - mehr ist nicht zu entscheiden. Die App erkennt **am Inhalt**, was für ein Log es ist.
2. **Prüfen**: was die Datei enthält und was mit jedem Eintrag geschähe (neu, ergänzt, unverändert, hat nicht geantwortet); ein neuer Eintrag lässt sich umbenennen, jeder Eintrag weglassen, und die zusätzlichen Seiten (Unter-Steuergeräte, Messwerte, Verlauf) lassen sich abschalten. Es ist noch nichts geschrieben.
3. **Importieren** mit Fortschrittsbalken, dann was daraus geworden ist - und eine Meldung auf der Seite: alles übernommen, alles übernommen mit Hinweisen, oder fehlgeschlagen (dann wurde nichts geändert).

Ein Log, das kein Leser kennt, ist nicht nur ein Fehler: Das Fenster bietet eine **vorbereitete Notiz auf GitHub** an (ein einfacher Link, die App sendet nichts). Sie enthält nur die ersten Zeilen der Datei, alle Zahlen zu Nullen gemacht und jeden Namen, jede Adresse und jeden langen Code geschwärzt; die Person liest sie erst im Fenster und noch einmal auf GitHub, wo sie sie selbst sendet. So entsteht ein Leser für ein neues Format: aus einer solchen Notiz und einem erfundenen Beispiel des Formats.

So arbeitet es, damit ein Paket dafür geschrieben werden kann:

- **Der Leser steckt in der App, das Datenmodell ist deins.** Die App hat heute einen Leser, für die Text-Logs eines Diagnoseprogramms (ein Scan aller Steuergeräte, ein Log der Änderungen von Codierungen und Anpassungen); die Seiten und Felder, die er füllt, sind die deines Pakets, gefunden über die **Seiten-Kennung**: `units` (Steuergeräte), `subunits`, `readings` und `history`, mit den Feldschlüsseln der offiziellen Integration *Coding*. Ein Paket ohne solche Seite importiert, was es hat, und sagt, was es ausgelassen hat. Ein weiterer Leser ist ein weiteres Format in der App: jedes Paket, das `logs` anbietet, hat es mit der nächsten Version der App, an deinem Paket ändert sich nichts.
- **Ein Lauf, einmal.** Was die Prüfung zeigt, ist das, was der Import tut (dieselbe Funktion läuft beide Male). Alles wird in **einer Transaktion** geschrieben: es gelingt ganz oder lässt das Auto, wie es war.
- **Nichts wird geleert oder gelöscht.** Ein vorhandener Eintrag wird ergänzt, nie geleert: Name, Notizen, Zugangscode und Werkswert bleiben; technische Angaben folgen der *neueren* Messung, eine *ältere* ändert nichts. Eine geänderte Codierung bleibt als Verlaufszeile mit dem Datum der Messung. Dieselbe Datei zweimal ändert beim zweiten Mal nichts.
- **Die Datei wird nicht aufbewahrt.** Sie wartet höchstens 2 Stunden in einem eigenen Ordner, an das Auto und die Integration gebunden, und wird nach einem erfolgreichen Import gelöscht. Ihre Fahrzeugnummer wird nur mit der des Autos verglichen (eine Warnung) und nie gespeichert.
- Höchstens 200 Einträge und 3000 Änderungen je Datei, 6 MiB; eine volle Seite lässt den Rest weg und sagt es.

## Erinnerungen und Widgets

Eine Integration kann **Erinnerungen** beschreiben: „wieder nach N Kilometern“ oder „nach N Tankungen“. Die Zahlen kommen aus den eigenen Einstellungen der Integration, jeder entscheidet also selbst (1000, 2000, 3000 km ...). Es passiert nichts, bis die Integration installiert ist und läuft.

```json
"settings": [
  { "key": "mode", "label": "Remind me", "type": "select", "default": "km",
    "options": [{ "value": "km", "label": "after kilometres" }, { "value": "refuels", "label": "after refuels" }] },
  { "key": "every_km", "label": "Every ... km", "type": "number", "default": "1000" },
  { "key": "every_refuels", "label": "After ... refuels", "type": "number", "default": "2" }
],
"reminders": [{
  "id": "additive", "title": "Add fuel additive", "text_due": "Add the additive at the next refuel.", "icon": "oil",
  "mode_setting": "mode", "km_setting": "every_km", "refuels_setting": "every_refuels",
  "l10n": { "de": { "title": "Additiv nachfüllen" } }
}]
```

- Eine Einstellung darf einen **`default`** haben (was sie ist, bis der Nutzer sie ändert) und `l10n`-Texte (`label`, `help`).
- **`mode_setting`** nennt die Einstellung, die `km` oder `refuels` enthält; ohne sie nimmt die Regel die vorhandene Kilometer- oder Tank-Einstellung.
- Die App zählt Kilometer aus dem Kilometerstand und Tankungen aus den Tank-Einträgen; **Erledigt** beginnt die Zählung neu.
- Eine laufende Integration mit Erinnerung bekommt eine **Karte auf der Seite Tanken** und ein **Widget auf dem Dashboard** (verschiebbar und abschaltbar wie jedes Widget).
- Offizielles Beispiel: *Kraftstoff-Additiv* im [Quellen-Repository](https://github.com/Matze89x/ha-car-assistant-sources).

### Pläne (eine Erinnerung mit einem Wechsel)
Eine Erinnerung kann einen **`plan`** tragen: einen kurzen Wechsel, der mit **jeder Tankung** weiterrückt, die die App sieht (zum Beispiel *sauber – Additiv 1 – sauber – Additiv 2*). Die App merkt sich die Position und einen Verlauf; die Seite zeigt die nächste Tankung, den Wechsel, **Plan korrigieren** und den Verlauf mit *eingefüllt / nicht eingefüllt*.

```json
"reminders": [{
  "id": "additive", "title": "Additiv", "text_due": "Beim nächsten Tanken Additiv zugeben.", "icon": "oil",
  "active_setting": "active", "range_setting": "range",
  "plan": [
    { "label": "Sauber" },
    { "setting": "additive_1", "amount_setting": "amount_1", "label": "Additiv 1" },
    { "label": "Sauber" },
    { "setting": "additive_2", "amount_setting": "amount_2", "label": "Additiv 2" }
  ]
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additiv-Plan" }]
```

- Ein Schritt ist ein fester **`label`** oder eine **`setting`** (der Name, den der Benutzer eingetragen hat) mit optionaler **`amount_setting`**; ein Schritt mit `setting` ist eine „Gabe", die fällig sein kann, ein Schritt nur mit Label ist eine saubere Tankung. 2 bis 8 Schritte; `l10n` übersetzt die Labels.
- **`active_setting`** (ein Schalter) schaltet die Erinnerung ein und aus; **`range_setting`** (Kilometer Reichweite) hält sie zurück, bis die Reichweite des Autos darunter fällt.
- Die Seite der Art **`plan`** braucht keine Felder; sie verweist mit `reminder` auf die Erinnerung.

### Bearbeitbare Pläne (der Mensch macht den Plan)
Ein Plan muss nicht vom Paket festgelegt sein. Mit **`"plan": {"editable": true, ...}`** macht ihn der Mensch auf der Seite des Plans: die **Stopps** der Runde, bis zu vier **Dinge zum Zugeben** (je mit Name und Menge in ml oder l), ob die **Erinnerung** an ist und die **Reichweite**, unter der sie erscheint. Das Paket gibt nur den Rahmen und die Startwerte:

```json
"reminders": [{
  "id": "additive", "title": "Kraftstoff-Additiv", "text_due": "Beim nächsten Tanken Additiv zugeben.", "icon": "oil",
  "plan": { "editable": true, "choices": 4, "steps": 12, "default": [0, 1, 0, 2], "range": 200, "label": "Clean", "l10n": { "de": { "label": "Sauber" } } }
}],
"pages": [{ "id": "plan", "kind": "plan", "reminder": "additive", "title": "Additiv-Plan" }]
```

- **`choices`** (1 bis 4): wie viele Dinge zum Zugeben der Mensch anlegen darf. **`steps`** (2 bis 24): wie viele Tankungen eine Runde haben darf; nach der letzten beginnt der Plan von vorn. **`default`**: der Plan, mit dem er beginnt (`0` = eine einfache Tankung, `1`... = dieses Ding zum Zugeben). **`range`**: die Reichweite in Kilometern, unter der die Erinnerung erscheint (50 bis 2000; die Seite zeigt sie in den Einheiten des Servers). **`label`** / `l10n`: die Wörter für eine einfache Tankung.
- Es gibt keine Einstellungen zu schreiben: Die Seite des Plans hält, was der Mensch macht (Stopps, Dinge zum Zugeben, Erinnerung an / aus, Reichweite), im **Zustand der Erinnerung**, zusammen mit der Position und dem Verlauf – so ist es Teil jeder Sicherung des Autos. Ein Plan, der aus der alten Form kommt (Namen und Mengen in den Einstellungen des Pakets), übernimmt diese Werte einmal.
- **Der Plan fragt.** Bei einer Tankung, bei der etwas zugegeben werden sollte, fragt die App *Wurde es eingefüllt?* – oben auf der Tanken-Seite, auf der Seite des Plans und im Widget auf der Startseite. *Ja* markiert die Zeile des Verlaufs als eingefüllt (mit der Uhrzeit der Antwort) und rückt den Plan weiter. *Nein* hält den Plan auf diesem Stopp: Er fragt bei der nächsten Tankung wieder, beliebig oft, und die Erinnerung davor kommt wieder. Eine einfache Tankung rückt den Plan von selbst weiter. Bei ausgeschalteter Erinnerung fragt der Plan nichts, zeigt nichts und meldet nichts. Einen anderen Stopp von Hand wählen (ein Tipp auf eine Kachel, mit vorheriger Frage) schließt eine offene Frage als nicht eingefüllt; *Jetzt eingefüllt* schreibt den nächsten Stopp als erledigt auf (zu Hause eingefüllt, eine Tankung, die die App nicht gesehen hat) und geht weiter.
- **Der Verlauf** hält zu jeder Zeile den Tag der Tankung, die Zeit, zu der die Zeile geschrieben (und beantwortet) wurde, den Kilometerstand und was geplant war – was eine Liste der Fahrzeug-Historie nach Tag, Woche und Monat braucht. Eine Tankung, die mehr als 45 Tage vor Beginn des Plans datiert ist (ein Import alter Tankungen), ist keine Tankung des Plans.
- **Das Widget auf der Startseite** ist ein breites Widget für sich (verschiebbar wie jedes Widget, es steht zuerst, bis es verschoben wird). Es zeigt sich nur, wenn es etwas zu sagen hat: die Frage *Wurde es eingefüllt?* (mit *Ja* / *Nein* gleich darin), die nächste Tankung, wenn ein Additiv bereitzuhalten ist und die Reichweite unter der Grenze liegt (oder nicht bekannt ist), oder – Reichweite knapp, nichts geplant – *nichts zuzugeben* (ruhig, ohne Hervorhebung). Sonst wartet es außer Sicht; während das Layout der Startseite bearbeitet wird, ist es ein gestrichelter Platz, damit es verschoben werden kann.
- **Die Meldung** hat einen eigenen Schalter unter *Einstellungen → Benutzer → Benachrichtigungen* (*Tankplan*, nur für ein Auto angeboten, dessen Integration einen Plan hat, den man selbst macht – der einfache Schalter *Erinnerungen* trägt ihn nicht): die Frage *Wurde es eingefüllt?* (alle paar Tage wieder, bis sie beantwortet ist) und **einmal je Tankung**, was die nächste Tankung braucht, wenn die Reichweite unter den Wert der Person fällt. Die Reichweite stellt man unter dem Schalter ein, je Person und Auto, wie beim Tank; leer = die Reichweite des Plans, `0` = sobald ein Additiv als nächstes dran ist. Ein Plan, bei dem nichts zuzugeben ist, sagt nichts.
- **Die Seite** beginnt mit dem **Ring** des Kreislaufs (die Stopps im Uhrzeigersinn ab oben, der nächste groß) und daneben der Karte *Vor der Tankung* (oder, nach einer Tankung mit Additiv, der Frage *Nach der Tankung*), danach die Stopps; das **(i)** im Kopf öffnet *So funktioniert es* in einem kurzen Fenster. Sie hat drei Fenster – zuerst *Additive*, dann *Tankstopps*, dann *Erinnerung* – jedes mit eigenem *Bearbeiten* und eigenem *Speichern* / *Abbrechen* (das Formular sendet `part` = `adds` / `stops` / `rem`, und der Server ändert nur diesen Teil; ohne `part` wird alles gespeichert).
- Braucht Car Assistant 0.5.48 oder neuer: ältere Versionen ignorieren einen bearbeitbaren Plan.

**Regel:** Eine Integration darf einen `service` nur tragen, wenn sie ihn für eine eigene Seite in der App braucht (ein Werkzeug im Add-on, `kind: "frame"` in [Plugins](plugins.de.md)), nie um ein Gerät oder Auto anzubinden – das bleibt ein Plugin. Sie bekommt kein Token und keine Plugin-API.

### Die Notfallkarte (`emergency`, `checklist`)

Zwei weitere Seitenarten zeichnet die App selbst aus den Daten des Autos, wie den Plan einer Erinnerung: **`"kind": "emergency"`** (eine Notfallkarte mit Kennzeichen, Fahrgestellnummer, den Personen zum Anrufen und den Notrufnummern einer Region, als Seite, Bild und PDF) und **`"kind": "checklist"`** (was nach einem Unfall, bei einer Panne, bei einem Brand und mit einer Hochvolt-Batterie zu tun ist). Beide haben keine Felder. Das Paket bringt die **Daten**: Der Schlüssel **`"emergency": {"regions": [...]}`** hält ein Objekt je Region (Nummern und Listen von Schritten in so vielen Sprachen, wie du schreibst, `extends`, um auf einer anderen Region aufzubauen – siehe [Regionen für die Notfallkarte](emergency.de.md)). Die Personen zum Anrufen sind die Einträge einer Seite deines Pakets mit der id **`contacts`** (Felder `role`: `person`, `breakdown`, `insurance`, `workshop` oder `other`; `name`; `phone`; `number`; `notes`), die Wahl der Person sind die **Einstellungen** `region`, `medical` und `note`. Das offizielle Paket *Panne & Unfall* ist das Beispiel. Der Schlüssel `emergency` wird bei einem Paket ohne so eine Seite ignoriert.

### Wie die Seiten aussehen

Ein Beispielpaket mit erfundenen Werten (`tools/design_pages.py integration`): jede Seitenart, die die App zeichnen kann.

![Ringe](screenshots/de/pages-rings.png)

![Balken](screenshots/de/pages-bars.png)

![Zahlen](screenshots/de/pages-numbers.png)

![Kacheln aus Zeilen, jede mit ihrer Farbe](screenshots/de/pages-tiles.png)

![Eine Tabelle mit Gruppen](screenshots/de/pages-table.png)

![Der Verlauf über die Zeit](screenshots/de/pages-chart.png)

### Werte als Ringe, Balken und Zahlen (`display`)

**`"kind": "display"`** ist eine Seite, die die App selbst aus Werten zeichnet, die ein Plugin schon liefert - zum Beispiel Rußfilter, Ladedruck oder ein Zustand. Sie hat keine Felder; das Paket beschreibt nur die **`items`** (höchstens 24, mit `groups` 24 je Reiter):

```json
{"id": "engine", "kind": "display", "title": "Motor", "items": [
  {"id": "soot", "label": "Ruß", "shape": "ring", "data": "dpf_soot_g", "max_data": "dpf_soot_max_g", "warn": 0.8, "unit": "g"},
  {"id": "boost", "label": "Ladedruck", "shape": "bar", "signal": "my_plugin.boost", "max": 2.5, "unit": "bar", "decimals": 1},
  {"id": "gear", "label": "Gang", "shape": "number", "signal": "my_plugin.gear", "unverified": true}
]}
```

- **Quelle:** `signal` (ein roher Signalname eines Plugins dieses Autos, Kleinbuchstaben, Ziffern, `_` und `.`) oder `data` (ein offizieller Kanal der [Plugin-API](api.de.md), der EIN Wert ist: eine Zahl, ein Ja/Nein, ein Wort, `odometer_km`, `ignition`, `locked`, eine einzelne Tür / ein Fenster / ein Reifen wie `doors.front_left`; die ganze Liste steht auf [einer Seite](channels.de.md)). **Zuerst an den offiziellen Kanal andocken**; `signal` nur für einen Wert ohne Kanal, benannt `<plugin-id>.<name>`. Die App liest ihn; von dieser Seite wird nichts gesendet.
- **`shape`:** `ring`, `bar` (Balken) oder `number` (Zahl, Standard). Ring und Balken füllen sich als Wert / Grenze, zwischen 0 und 1 gehalten; sonst wird nichts gerechnet.
- **Grenze:** `max` (eine feste Zahl, Standard 100 = Prozent) oder `max_signal` / `max_data` (ein Wert, der ebenfalls geliefert wird, zum Beispiel eine Grenze, die das Auto meldet: `dpf_soot_max_g`). `warn` (zwischen 0 und 1) zeichnet den Eintrag ab diesem Anteil der Grenze in der Farbe „bald“, bei 100 % als „fällig“.
- **Einheit und Stellen:** `unit`, `decimals` (0-3), Texte je Sprache in `l10n`.
- **Alter:** Jeder Eintrag zeigt, wann der Wert geliefert wurde („vor 5 Min.“); ein Wert, der älter als 12 Stunden ist, bleibt stehen und wird grau gezeichnet.
- **`unverified`:** `true` kennzeichnet einen Eintrag, dessen Quelle noch nicht geprüft ist; er trägt die Marke *ungeprüft*.
- **Bereich und Farben:** `min` ist das leere Ende eines Rings oder Balkens (Standard 0), er füllt sich also als (Wert - `min`) / (Grenze - `min`). `warn` und `danger` (je zwischen 0 und 1) zeichnen den Eintrag ab diesem Anteil „bald“ (gelb) und „fällig“ (rot); ohne `danger` kommt Rot, wenn der Ring voll ist.
- **Seiten-Schlüssel (alle optional):** `icon` (ein Symbol der App im Seitenkopf), `columns` (`1`, `2` oder `3` Kacheln nebeneinander; ohne Angabe so viele wie passen; drei Spalten werden auf einem schmalen Bildschirm zu zwei), `live` (`{"signal": "my_plugin.clamp15"}`: solange dieses Signal wahr ist und in den letzten zwei Minuten kam, steht ein grünes *Live* auf der Seite und die Werte werden alle 5 Sekunden neu gelesen; sonst zeigt jeder Eintrag Datum und Uhrzeit seines letzten Werts), `history_route` und `items_route` (siehe unten).
- **Eine Linie der letzten Fahrten:** ein Eintrag mit `"history": true` (oder `"history": "<Reihenname>"`, Standard sein Signalname) zeichnet eine Linie. Die App fragt den Dienst eines Plugins **desselben Autos** (`history_route`, ein Pfad wie `/name/history.json`, nur GET, 4 s, 256 kB) (ohne Anfrage-Teil: wie viele Fahrten es behält, ist die eigene Einstellung des Plugins) und erwartet `{"drives": [{"start": .., "end": .., "samples": [[Zeit, {"Reihenname": Zahl}]]}]}`; jede Fahrt wird auf 120 Punkte gedünnt und hintereinander gezeichnet; ein dünner gestrichelter Trennstrich zeigt, wo eine Fahrt endete. Ohne Antwort bleibt der Eintrag ohne Linie.
- **Antippen einer Kachel:** `"link": {"page": "verlauf", "key": "my_plugin.rpm"}` macht die ganze Kachel zu einem Link auf eine andere Seite des Pakets (zum Beispiel eine Frame-Seite mit der großen Ansicht); `key` (ein Reihenname, bis 40 Zeichen) wird der Seite als `?key=...` mitgegeben.
- **Einträge zur Laufzeit:** `items_route` ist ein Pfad eines solchen Dienstes, der `{"items": [...]}` mit Einträgen wie oben antwortet; sie werden wie die im Paket bereinigt und danach angehängt (höchstens 24 je Gruppe; ohne Gruppen insgesamt 24). Antwortet der Dienst nicht, bleiben die festen Einträge.
- **Einstellung für zusätzliches Debug:** der Paket-Schlüssel `debug_field` (der Schlüssel einer Einstellung) lässt den Knopf auf der Protokoll-Seite direkt zu diesem Feld springen.

**Die Einzelheiten, nach denen Autoren fragen:**

- **Wer `history_route` / `items_route` beantwortet:** die App nimmt den laufenden Dienst DIESES Autos, dessen Routen-Anfang der längste Anfang des Pfads ist (ein Plugin oder der Dienst desselben Pakets - jeder Dienst des Autos). Gibt es keinen, oder ist die Antwort nicht 200 / JSON / unter 256 kB: der Eintrag bleibt ohne Linie, die Seite behält ihre festen Einträge; eine Meldung gibt es nicht. Der Aufruf hat keinen Token und keinen Körper, nur GET.
- **Die Verlaufsdatei:** die Zeit `t` wird ignoriert (nur die Reihenfolge zählt); von jedem Messpunkt werden nur Zahlen genommen (`null`, Text und eine fehlende Reihe werden übersprungen, die Reihe ist dann kürzer); `units`, `kept`, `keep`, `max` und alle anderen Schlüssel werden ignoriert. Der Name einer Reihe (in den Messpunkten, in `history`, in `link.key`) ist a-z, Ziffern, `_` und `.`, vorn ein Buchstabe, höchstens 64 (40 bei `link.key`).
- **Die eigenen Grenzen der Person:** jeder Ring und jeder Balken hat oben rechts ein kleines Einstellungs-Symbol (am Rechner erscheint es, wenn die Maus über der Kachel steht; am Touchscreen ist es immer da, blass), das ein Popup für GENAU diese Kachel öffnet: die Person stellt *Leer bei*, *Voll bei*, *Gelb ab* und *Rot ab* (Prozent) ein, wählt eine *Farbe der Kachel* aus einigen (Blau, Türkis, Violett, Orange, Grau; Linie, Ring oder Balken in dieser Farbe, solange alles in Ordnung ist) und kann *Farben der Grenzen* aufklappen, um ein eigenes Gelb und Rot zu wählen; alles für DIESES Auto; ein leeres Feld behält den Wert des Pakets, *Zurück auf das Paket* löscht sie. Sie gehören zum Auto (und seiner Sicherung); das Paket wird nie geändert. Ein festes `max_signal` / `max_data` wird durch das *Voll bei* der Person ersetzt.
- **Wann der Dienst gefragt wird:** jedes Mal, wenn die Seite gezeichnet wird (Öffnen und jede Live-Aktualisierung) - die App behält eine Antwort aber 15 Sekunden, ein Dienst wird also je Auto und Datei höchstens alle 15 Sekunden gefragt. Die Antwort ist auf 4 Sekunden und 256 kB begrenzt.
- **Wer sie erreichen kann:** die App ruft den Dienst selbst auf diesem Rechner auf, ohne Token - die Datei muss von außen nie erreichbar sein. Die Route von `history_route` / `items_route` nie als `public` kennzeichnen: die App weigert sich, für eine Seite eine öffentliche Route zu lesen (und der Prüfer sagt es), weil dort jeder die Fahrten lesen könnte. Eine nicht öffentliche Route ist nur für angemeldete Personen offen.
- **Die Linie hat keine Zeitachse:** die Zeit eines Messpunkts wird ignoriert, Lücken zwischen Fahrten zeigt nur der Trennstrich. Wer Zeiten, Zoom oder Sprünge will, verlinkt (`link`) eine Frame-Seite mit eigenem Diagramm.
- **`items_route`:** die Einträge dürfen alles tragen, was ein Eintrag im Paket darf (`history`, `link`, `l10n`, `icon`, Grenzen). Sie kommen hinter die festen; eine Id, die es schon gibt, wird übersprungen (der feste Eintrag gewinnt); je Gruppe bleiben die ersten 24, die späteren werden abgeschnitten. Ein `link.page` kann nur auf eine Frame-Seite zeigen - und eine Frame-Seite liegt immer unter einer nicht öffentlichen Route (sonst wird das Paket abgelehnt).
- **`link` auf eine Seite der App:** `{"app": "security"}` öffnet eine Seite der App selbst statt einer Seite des Pakets; bekannte Namen: `security`, `map`, `trips`, `fuel`, `more`, `home`.
- **Text-Seiten (`"kind": "text"`):** Seiten nur zum Lesen für ein Handbuch oder eine Erklärung, ohne Dienst. `blocks` ist eine Liste aus `{"h": "Überschrift"}`, `{"p": "Absatz"}` oder `{"list": ["Zeile", ...]}` - und seit 0.8.22 `{"link": {"url": "https://…", "label": "…"}}` (ein Link zu einer Webseite; nur https, `l10n` übersetzt die Beschriftung) und `{"button": "<id eines Knopfes des Pakets>"}` (so gezeichnet wie der Knopf auf seiner Kachel; er zeigt sich nur, solange sein `when` gilt). jeder Block darf `l10n` tragen (`{"de": {"h": "..."}}`, derselbe Schlüssel wie der Block) für andere Sprachen. Nur reiner Text - HTML wird als Text gezeigt. Höchstens 300 Blöcke und etwa 30 kB je Seite (mehr wird abgeschnitten), ein Absatz bis 4000 Zeichen. Schlüssel: `id`, `kind`, `title`, `l10n`, `icon`, `blocks`. Ab App-Version 0.8.21 (`link` und `button` ab 0.8.22). Dazu `{"note": "Text", "level": "info|warn|error"}` (ein Hinweis-Kasten) und `{"title": "Warum?", "more": "Text"}` (Hilfe zum Aufklappen), beide mit `l10n`. Tabellenseiten kommen in Stücken zu 50 Zeilen mit einem Knopf *Weitere laden* (Suche und Sortierung bleiben); nichts einzustellen.

**Weitere Seitenarten und die Reihen-Schnittstelle (ab 0.8.21):**

- **`table`:** eine Listenseite (dieselben `fields`, dieselben Einträge) als Tabelle nur zum Lesen; das Plugin schreibt die Einträge über `POST /api/v1/vehicles/{id}/modules/{addon}/{page}` (siehe [api.de.md](api.de.md)). Zusätzlicher Seitenschlüssel `group_by` (der Schlüssel eines Feldes): eine Überschriftszeile steht, sooft sich sein Wert ändert (das Feld ist dann keine Spalte). Ein Feld darf `unit` tragen (steht hinter dem Wert), `type: "select"` zeigt seine Wörter. Einträge schreibt nur das Plugin, nicht die Person. Seit 0.8.22 darf eine Tabelle dazu: `sort: true` (die Spaltenköpfe sortieren; Zahlen als Zahlen, innerhalb jeder Gruppe), `filter: true` (ein Suchfeld), `icon_field` (ein Feld, dessen Wert der Name eines App-Symbols ist, vor der Zeile gezeichnet), `row_buttons` (bis zu drei Ids von `buttons` des Pakets, die den Dienst des Plugins für die Zeile aufrufen; `row_key` nennt das Feld, das als `row` mitgeht, sonst die Id des Eintrags; `confirm` des Knopfes fragt vorher). Der Druck verlässt die Seite nicht: die Antwort kommt als kleine Meldung (die `message` der Dienst-Antwort; ihr `level` - `info`, `warn` oder `error` - bestimmt die Färbung, `ok: false` ist ein Fehler) und die Tabelle wird an Ort und Stelle neu gelesen, Scroll-Stand, Reiter und Suche bleiben. `row_buttons` darf auch `<Paket-Id>:<Knopf-Id>` nennen - einen Knopf eines ANDEREN Pakets desselben Autos, zum Beispiel des Plugins, das zu einer Integration gehört, auf deren Seite die Tabelle steht (nur ein Knopf, der einen Dienst aufruft und kein Befehl zum Auto ist; er zeigt sich nur, solange der Dienst jenes Plugins freigegeben ist). Weitere Schlüssel einer Tabellenseite (ab 0.8.22; Hilfsfelder sind keine Spalten): `group_note` (ein Feld: sein Wert aus der ERSTEN Zeile einer Gruppe steht klein unter der Gruppenüberschrift), `group_order` (eine Liste von Gruppennamen; die übrigen folgen alphabetisch), `row_page` (ein Feld mit der Id einer Seite desselben Pakets: ein Druck auf die Zeile öffnet sie), `series_field` (ein Feld mit einer Liste von Zahlen oder `[Zeit, Wert]`-Paaren, höchstens 60: ein Druck klappt eine kleine Kurve unter der Zeile auf). Eine Zeile mit leerem `row_key`-Feld bekommt keine Zeilenknöpfe. Bei einer Seite blendet `"needs_plugin": "<Plugin-Id>"` sie aus, bis dieses Plugin installiert, eingeschaltet und (mit Dienst) freigegeben ist. `row_switch` (`{"field": "<Feld mit dem Zustand>", "setting": "<Feld mit dem Schlüssel einer Ja/Nein-Einstellung>", "package": "<Id, optional: ein anderes Paket des Autos>", "confirm_off": true}`): ein Schalter in jeder Zeile, der diese Einstellung ein- oder ausschaltet, wie es Speichern täte (der Dienst startet neu); eine Zeile, deren Einstellung keine Ja/Nein-Einstellung ist, bekommt keinen Schalter; `confirm_off` fragt vor dem Ausschalten (`confirm` ist der Text).
- **`chart`:** die große Ansicht von Werten über die Zeit - Zoom (Rad, Spreizen), Verschieben (Ziehen), ein Fadenkreuz mit Wert, Datum und Uhrzeit, Liste und Pfeile zum Springen zu einer Fahrt, eine gestrichelte Trennlinie, wo eine Fahrt endet, ein Doppeltipp zeigt alles. Seitenschlüssel: `series` (bis zu 24 aus `{"key", "label", "unit", "l10n"}`) und optional `history_route` (dieselbe Datei wie für die Kacheln, mit der Zeit des Messpunkts als Unix-Sekunden). Die Daten sind, was das Plugin an `POST /api/v1/vehicles/{id}/series` schickte (`{"samples": [{"series": "my_plugin.engine_temp", "t": 1767000000, "v": 88.5, "drive": 12}]}`, `t` Unix-Sekunden, `drive` eine Zahl, die sich mit jeder Fahrt ändert - die Trennlinie; bis zu 5000 Messpunkte je Aufruf, 50000 je Reihe behalten, 60 Reihen je Auto), sonst `history_route`. Eine Kachel öffnet das Diagramm mit `link: {"page": "<Id der Chart-Seite>", "key": "<Reihe>"}`.

- **Innere Reiter (`groups`, ab 0.8.21):** eine display-Seite darf unter den Seiten-Reitern eine zweite Reiterleiste zeigen, ein Reiter je Gruppe. `groups` ist `[{"id", "title", "l10n"}]` (bis zu 12); ein Eintrag gehört mit `"group": "<id>"` zu einer Gruppe; Einträge ohne Gruppe stehen in jedem Reiter. Gruppen können auch zur Laufzeit kommen: eine Antwort von `items_route` darf `"groups"` und Einträge mit `group` tragen, und eine Gruppe, die nur die Einträge nennen, wird der letzte Reiter. Die Grenze von 24 Einträgen gilt **je Gruppe**. Der gewählte Reiter steht in der Adresse als `?g=<id>` und wird je Auto und Seite im Browser gemerkt; eine unbekannte Id zeigt den ersten Reiter. Kacheln und Links gehen wie bisher.
- **Werte aus Zeilen (`rows_page`, ab 0.8.21):** `"rows_page": "<Id einer Listenseite des Pakets>"` nimmt die Kacheln aus den Zeilen, die das Plugin auf diese Seite geschrieben hat (`POST /api/v1/vehicles/{id}/modules/{addon}/{page}`): eine Zeile = eine Kachel, in der Reihenfolge der Zeilen; die Reihenfolge der Gruppen ist die ihres ersten Auftretens. Felder (nach ihrem `key`) dieser Listenseite: `key` (die Id der Kachel), `group`, `group_title`, `label`, `value` (eine Zeile ohne Wert wird übersprungen), `unit`, `time` (ISO-Datum und -Uhrzeit, wird als Alter gezeigt) und wahlweise `shape` (`ring`, `bar`, `number`), `min`, `max`, `warn`, `danger` (0..1), `decimals`, `icon`, `history`, `link_app`, `link_page`, `link_key`. Einträge, die ein `items_route` liefert, dürfen `value` und `time` auf dieselbe Weise selbst mitbringen. `color_field` (ein Feld einer Zeile von `rows_page`: `ok`, `info`, `warn` oder `danger` - die App färbt die Kachel; der Dienst rechnet nichts).
- **Sweep:** `"animate": "sweep"` an einem Ring- oder Balken-Eintrag: er fährt beim Öffnen der Seite einmal von 0 → 100 % → Wert (die App macht es; nicht bei *Bewegung reduzieren*; eine Zahl ignoriert es).
- **Knöpfe oben rechts:** `"manage"` an einer Seite, die die App zeichnet (nicht an einer `frame`-Seite), setzt bis zu drei Knöpfe in den Seitenkopf. **Nur das Paket legt fest, was dort steht** - wer die App benutzt, kann nichts hinzufügen oder ändern. Jeder Eintrag hat ein `label` (mit `l10n` für andere Sprachen), freiwillig ein `icon` (ein Name aus dem Icon-Satz der App) und genau EIN Ziel:
    - `"app": "trips"` - eine Seite der App **dieses Autos** (`trips`, `map`, `fuel`, `maintenance`, `pages/<deine Id>/<Seiten-Id>`, ...), bei Bedarf mit `?...` / `#...`.
    - `"url": "https://example.com/help"` - eine Webadresse (`https` oder `http`), die im Browser aufgeht. Es wird nichts geladen, bevor der Knopf gedrückt wird, und an die Adresse wird nichts über das Auto angehängt.
    - `"plugin": "<Plugin-Id>", "tab": "<Id eines Tabs seiner Einstellungen>"` - die Einstellungen eines Plugins dieses Autos (`tab` ist freiwillig). Diesen Knopf sehen nur die, die Plugins verwalten dürfen, und nur, solange das Plugin beim Auto installiert ist.

    ```json
    "manage": [
      {"label": "Manage values", "plugin": "my-plugin", "tab": "values", "icon": "car-wrench", "l10n": {"de": {"label": "Werte verwalten"}}},
      {"label": "Trips", "app": "trips", "l10n": {"de": {"label": "Fahrten"}}},
      {"label": "Help", "url": "https://example.com/help", "icon": "book-open-variant", "l10n": {"de": {"label": "Hilfe"}}}
    ]
    ```

    Die Knöpfe sind auf jedem Bildschirm runde Symbole; ohne `icon` ist es das Symbol des Einstellungs-Tabs, ein Pfeil (Seite der App) oder das Zeichen für "öffnet außerhalb" (Web). Die Beschriftung ist der Text beim Darüberfahren und das, was ein Screenreader sagt. Ein Eintrag ohne Beschriftung, ohne Ziel oder mit zweien, oder mit einer nicht erlaubten Adresse fällt weg. Eine ältere App übergeht den Schlüssel. Ab 0.9.8.
- **Kein (?) auf eigenen Seiten:** Seiten einer Integration, die nicht aus der Standardquelle kommt, zeigen keinen Hilfe-Knopf. Ab 0.9.8.
- **Versteckte Hilfsseiten:** `"hidden": true` an einer Seite hält sie aus der Reiterleiste (eine Seite, die nur Zeilen für eine andere Seite hält, siehe `rows_page`); sie bleibt Ziel von `POST .../modules/{addon}/{page}` und ist über ihre Adresse erreichbar. Die erste Seite, die nicht versteckt ist, öffnet zuerst. Ab 0.8.21.
- **`link`:** die ganze Kachel ist der Link (nicht nur ihr Name). `page` ist die Id einer **Frame-Seite desselben Pakets**; diese Seite braucht wie jede Frame-Seite einen Dienst mit nicht öffentlicher Route. Die App öffnet sie wie jede Frame-Seite und hängt an die Adresse: `lang`, `car` (Id), `units`, `theme`, `css`, `kit`, `tiles` (das Design der App, siehe [plugins.de.md](plugins.de.md)) und, von der Kachel, `key`.
- **`live`:** `data` (ein offizieller Ja/Nein-Kanal, meist `"ignition"`) oder `signal` (ein freies Signal; nur nutzen, wo es keinen Kanal gibt). Die Seite sagt Live, wenn es `1`, `true`, `yes` oder `on` ist und in den letzten 2 Minuten kam; fehlt das Signal oder ist es älter, gibt es kein Live und jede Kachel zeigt ihre Zeit („Stand“).
- **Farben:** `warn` / `danger` wirken nur bei Ringen und Balken (eine Zahl hat keine). Die Füllung wird zwischen 0 und 1 gehalten: ein Wert über der Grenze ist ein voller (roter) Ring, unter `min` ein leerer. Ohne `danger` kommt Rot an der Grenze.
- **`columns`:** die Kacheln aller Formen stehen in einem Raster, zeilenweise in der Reihenfolge von `items`; ohne `columns` ist eine Kachel am Handy mindestens 150 px breit, auf größeren Bildschirmen 220 px; 3 Spalten werden unter 760 px zu 2.
- **Reiter und Kopf:** die Reiterleiste zeigt das Symbol (`icon` der Seite, sonst des Pakets) und den Titel jeder Seite in der Reihenfolge von `pages` (höchstens 10 Seiten; auf einem schmalen Bildschirm nur die Symbole). Mit einer Reiterleiste ist die große Überschrift jeder Seite der Name der Integration – der Seitenname steht im Reiter. `nav: false` hält das Paket aus den Menüs.
- **Wörter:** das Kennzeichen *ungeprüft* ist das Wort der App in der Sprache der Seite (das Paket kann es nicht ändern). Ein Wert, der älter als 12 Stunden ist, wird grau gezeichnet - fest. Ein Name ist höchstens 40 Zeichen lang, **je Sprache** (`python tools/check_plugin.py` sagt, wenn einer gekürzt wird).
- **Welche App-Version:** alle Schlüssel einer display-Seite (`display` selbst, `columns`, `live`, `history`, `link`, `items_route`, `min` / `danger`, `icon` einer Seite) und `debug_field` kamen mit **0.8.21**: `"min_app": "0.8.21"` setzen; eine ältere App kennt die Seitenart nicht und bietet keine Installation an. Namen der Symbole: `python tools/check_plugin.py --icons`.
- **Prüfen:** `python tools/check_plugin.py <Ordner>` nennt, was die App verwirft: unbekannte Schlüssel (Tippfehler), mehr als 24 Einträge, `warn` / `danger` außerhalb 0..1 oder in falscher Reihenfolge, `min` nicht unter `max`, ein Ring ohne Grenze (er füllt sich als Prozent), ein `link` auf eine Seite, die es nicht gibt oder die keine Frame-Seite ist, ein `history` ohne `history_route`.

### Auswahlen in der Sprache der Seite

Ein `select`-Feld einer Seite – und eine `select`-Einstellung – darf jeder Option ihre Worte je Sprache geben: `{"value": "person", "label": "Contact person", "l10n": {"de": {"label": "Kontaktperson"}}}`. Ein Eintrag zeigt die Worte der Auswahl (in der Sprache der Seite), gespeichert wird ihr `value`.

## Karte

Die *Karte* ist eine eingebaute Seite jedes Autos (unter *Weiteres -> Integrationen* einzuschalten; bei einem neuen Auto ist sie aus). Sie ist eine Karte über die ganze Fläche im Inhaltsbereich (auf dem Handy bis zum Bildschirmrand) mit dem Zurück-Knopf oben links, den Knöpfen *Mein Standort*, *Auto* und *Helle / dunkle Karte* oben rechts und der Suche darunter (mit genug Platz alles in einer Zeile).

- **Standardmäßig wird nichts geladen:** Die Karte braucht *Einstellungen -> System -> Online-Dienste -> Karten und Tankpreise aus dem Internet laden* (die Seite fragt einmal), dann zeigt sie OpenStreetMap über diese App (dieselben Kacheln wie das Standort-Widget).
- **Das Auto** steht an seiner letzten Position und bewegt sich, solange die Seite offen ist. **Dein eigener Standort** wird nur gezeichnet, wenn du den Knopf drückst und es im Browser erlaubst (es braucht https); er bleibt in deinem Browser und wird nie an den Server gesendet.
- **Vorschläge beim Tippen:** Ab dem zweiten Buchstaben schlägt das Feld deine eigenen Ortsnamen und die Straßen und Orte deiner aufgezeichneten Fahrten vor, ab dem dritten auch Orte aus der Liste, die mit der App kommt (mehr als 1.000 Einwohner; die Zahl ist die Entfernung vom Auto oder von der Kartenmitte). Tippe einen an oder wähle ihn mit den Pfeiltasten und Enter. Dafür braucht es kein Internet: was du tippst, geht an keinen Online-Dienst. Besuchte Orte werden nur vorgeschlagen, solange das Fahrtenbuch für das Auto an ist.
- **Suche:** Ort oder Adresse eintippen und Suchen drücken (die Online-Suche wird nie schon beim Tippen gefragt: der öffentliche Dienst erlaubt das nicht). Die Wörter gehen zusammen mit dem Kartenausschnitt an den Nominatim-Dienst unter *Einstellungen -> System -> Online-Dienste -> Adresse für Ortsnamen (optional)* (standardmäßig der öffentliche von OpenStreetMap). Findet er nichts, kann dieselbe Suche beim gewählten Navigationsdienst gemacht werden. Langes Drücken auf die Karte setzt einen Punkt.
- **Navigieren:** Ein gewählter Ort oder das Auto öffnet ein Blatt mit der Liste *Navigieren mit*. Zuerst stehen **Plugins des Autos, die `navigate` anbieten** (siehe [Fähigkeiten](plugins.de.md#fähigkeiten-capabilities-was-ein-plugin-für-die-app-tun-kann)); dann die Navigationsdienste - Google Maps, Apple Karten, Waze, Bing Maps, OpenStreetMap, Mapy.com, HERE WeGo, Yandex Maps / Navigator, Magic Earth, Sygic und ein allgemeiner Android-Geo-Link. Ein Dienst ist nur ein **Link** mit dem Ziel darin: Das Handy öffnet seine App (oder die Webseite); der Server schickt nichts dorthin. *Einstellungen -> Benutzer -> Persönliche Einstellungen -> Route starten mit* ist **deine eigene** App (der Knopf *Route starten* der Tankstellen, der Positionskarte und der Karte öffnet sie); *Einstellungen -> System -> Navigation* gilt für alle, die nichts gewählt haben; *Automatisch* heißt: das Plugin des Autos, wenn es eins gibt, sonst Google Maps.
