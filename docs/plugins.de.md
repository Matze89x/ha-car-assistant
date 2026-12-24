# Plugins und Integrationen

[🇬🇧 English](plugins.md) · 🇩🇪 Deutsch

> **Neu hier?** Beginne mit [start-here.de.md](start-here.de.md) - eine erste Integration oder ein erstes Plugin läuft in zehn Minuten auf deinem Computer. Die Anleitung zum Nachschlagen: [plugin-guide.de.md](plugin-guide.de.md).
>
> **Du willst nur dein Auto anbinden?** [Auto anbinden](connect.de.md) ist der einfache Weg - ohne Code, Schritt für Schritt.

Alles hier gehört zu **einem Auto**: Jedes Auto kann anders angebunden sein, und welche Integrationen möglich sind, kann vom Plugin abhängen. Du verwaltest es unter *Auto → Weiteres → Integrationen*.

- Ein **Plugin** ist die Verbindung zu einem Auto (etwas im oder neben dem Auto). Beim Einrichten entsteht sein Token für die [Plugin API](api.de.md); damit tauscht das Plugin Daten zwischen Auto und Car Assistant aus.
- Eine **Integration** ist ein optionales Extra für dieses Auto (zum Beispiel ein Webradio). Sie hat Einstellungen, aber kein Token, wenn sie keins braucht.

## Was ein Plugin ist - eine Verbindung nach außen
Car Assistant spricht nie selbst mit einem Auto - und auch mit keinem anderen System draußen. **Jede Verbindung nach außen ist ein Plugin**: zu einem Auto, zu einem Webdienst, bei dem du dich anmeldest, zu einem Cloud-Konto, zu einem Gerät oder Programm. Ein Plugin spricht mit der App **nur über die [Plugin-API](api.de.md)** - dieselbe Schnittstelle für alle - und darf tun, was seine Seite braucht: sich irgendwo anmelden (die Zugangsdaten sind Einstellungen des Plugins, ein `password`-Feld), Informationen holen, einem Gerät Seiten oder Daten liefern, weitergeben, was die App braucht. Was dahinter steckt, ist egal:

- ein Gerät **im Auto** oder daneben (ein kleiner Rechner, ein OBD-Adapter, ...),
- ein **Hersteller-App- oder Cloud-Konto** (eine Brücke, die die App / den Online-Dienst der Marke liest),
- **irgendein Webdienst** mit oder ohne Anmeldung (Wetter, Nachrichten, Verkehr, Spritpreise, ...),
- **Home Assistant selbst**: ein Plugin, das Entitäten sucht, die diese Information schon liefern (aus einer installierten Integration), und sie weitergibt,
- oder alles, was eine HTTP-Anfrage senden kann.

Eine *Integration* ruft die Plugin-API nie auf und hat kein Token. Sie darf ein Plugin um Informationen bitten (das Plugin bietet die Schnittstelle an); das Plugin fragt dann das Auto, das Web oder woran es angebunden ist.

Lesen kommt zuerst (Position, Türen, Tank- / Batteriestand, Laden, Reifen, Meldungen, …). Zum Auto hin gibt es nur zweierlei: den Schalter **Debug** (siehe API-Seite) und einen kleinen Satz Befehle, ein Knopf mit `command` (siehe [Befehle an das Auto](#befehle-an-das-auto-command-an-einem-knopf)), die immer eine Person drücken muss. Alles, was die Seiten von einem Auto zeigen können, muss über diese Schnittstelle kommen – deshalb spielen auch die Demo-Autos ihr ganzes Leben darüber.

## Ablauf, wie bei Home Assistant
1. **Hochladen** eines Pakets (oder ein optionales auswählen, das auf der Seite angeboten wird). Es steht als *hochgeladen* in der Liste.
2. **Einrichten** – Einstellungen ausfüllen. Ein Plugin bekommt dabei sein Token (ein Administrator kann es auf seiner Einstellungsseite wieder lesen).
3. Ist es *eingerichtet*, kannst du die **Einstellungen ändern**, das **Token ersetzen** oder es **entfernen** (das Token wird ungültig). Entfernen geht auch vor dem Einrichten.

**Bevor etwas installiert wird**, sagt die Seite des Pakets (*Plugins → Hinzufügen*, dann seine Kachel), was das Paket tut - gelesen aus seiner Beschreibung, nichts davon läuft: was es an die App **sendet**, was es von der App **liest**, was es **anbietet** (Routen seines Dienstes, Seiten, Aktionen, ein Ziel für die Karte) und was es **mitbringt** (Dateien, Datenpakete, eine Verbindungsdatei, ein Token, Einstellungen, die es selbst ändern darf). Ein Paket, das nichts angibt, sagt das. Unten stehen zwei Knöpfe: **Verbieten** (links) und **Erlauben** (unten rechts); bei einem Paket mit eigenem Code oder eigenen Dateien gibt *Erlauben* genau das Aufgelistete auch frei. Gib deshalb `interfaces` vollständig an (Richtung, Name, Pfad und die Namen der Felder): Das liest ein Mensch, bevor er Ja sagt.

## Das Paket
Eine `plugin.json` oder eine `.zip` mit `plugin.json` im Hauptordner (max. 100 kB). Nur diese Beschreibung wird gelesen und gespeichert. **Nichts im Paket wird ausgeführt** – das Plugin selbst läuft woanders und spricht mit der API. Die eine Ausnahme ist ein Plugin mit [Dienst](#plugins-mit-dienst), das aus einer Quelle kommen und von einem Administrator freigegeben werden muss.

```json
{
  "id": "mein-plugin",
  "kind": "plugin",
  "name": "Mein Plugin",
  "version": "1.0.0",
  "description": "Was es aus dem Auto liest.",
  "author": "Dein Name",
  "homepage": "https://github.com/du/mein-plugin",
  "settings": [
    {"key": "host", "label": "Adresse des Auto-Moduls", "type": "text", "help": "optionaler Hilfetext"},
    {"key": "account_key", "label": "Schlüssel", "type": "password"},
    {"key": "verbose", "label": "Ausführliches Protokoll", "type": "bool"}
  ]
}
```
| Feld | Regel |
|---|---|
| `id` | Pflicht; 2–41 Zeichen: Kleinbuchstaben, Ziffern, `-`, `_` |
| `kind` | `plugin` (Standard) oder `integration` |
| `name`, `description`, `author`, `version` | Text, bei Überlänge gekürzt |
| `homepage` | nur `https://`-Links bleiben erhalten |
| `min_app` | optional: das älteste Car Assistant, auf dem das Paket läuft (`"0.7.22"`); eine ältere Installation bietet das Update nicht an und installiert das Paket nicht – auch in der `index.json` der Quelle angeben ([sources.de.md](sources.de.md)) |
| `settings` | die Felder der Einstellungsseite: `key` (`a-z0-9_`), `label`, `type` (siehe die Tabelle unter [Einstellungsseite](#einstellungsseite)), optional `help` |

Ein Paket lässt sich pro Auto einmal hinzufügen. Passwörter werden gespeichert, aber nie wieder angezeigt; ein leeres Passwortfeld behält das gespeicherte. Seine eigenen Einstellungen liest ein Plugin mit `GET /api/v1/vehicles/<id>/plugin-settings` und seinem Token (ein Passwort steht dort immer nur als `***`).

## Ein Plugin schreiben
1. Lies die Werte deines Autos im Plugin (dieser Teil ist autospezifisch und bleibt im Plugin).
2. Bilde sie auf die Standardfelder der [Plugin API](api.de.md) ab und sende sie mit dem Token des Plugins.
3. Beschreibe es mit einer `plugin.json` und teile es.

### Welcher Weg für welche Daten
| Du hast | Sende es als | Wo es landet |
|---|---|---|
| Standardwerte (Kilometerstand, Tank, Position, Türen, Reifen, AdBlue, Öl, Tempolimit, Meldungen, …) | `POST …/data` | Home, Sicherheit, Widgets, Benachrichtigungen |
| Positionen einer Fahrt, viele auf einmal (gzip) | `POST …/track` | aktuelle Position und Geschwindigkeit; Verlauf über die API lesbar |
| Alles ohne Standardfeld (Flags, Diagnose) | `POST …/signals` | gespeichert und auf der *Protokolle*-Seite des Plugins gezeigt, über die API lesbar |
| Einträge einer Integrationsseite (zum Beispiel Steuergeräte für *Coding*) | `POST …/modules/<Integration>/<Seite>` | die Seite der Integration, mit denselben Prüfungen wie im Formular |
| Debug-Zeilen | `POST …/logs` (nur bei eingeschaltetem Debug, siehe `control`) | eigene *Protokolle*-Seite des Plugins |
| Was das Dashboard vom Plugin will | `control` in jeder Antwort lesen oder `GET …/control` | erster Schalter: Debug |
| Einträge, die ein Mensch in einer Integration pflegt (zum Beispiel die Senderliste) | `GET …/modules/<Integration>/<Seite>` | für das Plugin nur lesbar |

Was die App bewusst **nicht** tut: Sie holt keine Nachrichten, keinen Verkehr und kein Wetter für das Auto, sie spricht nie selbst mit einem Auto, und ein Plugin führt keine Bücher: Die eine Ausnahme ist eine Tankung, die das Auto bemerkt hat (`POST …/refuel` legt einen Tank-Eintrag an); Service-Einträge legt es nicht an. Es liefert Messwerte, das Buch führen die Menschen.

## Szenarien (Demo-Plugins)

Ein Plugin, das **aus einer Quelle** installiert ist, darf in seiner `plugin.json` ein `simulation`-Objekt tragen. Car Assistant spielt es dann ab, solange das Plugin eingeschaltet ist (der Schalter auf seiner Kachel), und schickt je `interval_s` Sekunden einen Bericht durch die normale Schnittstelle (`POST /api/v1/vehicles/<id>/data` mit dem Token des Plugins) – so wie es ein echtes Plugin täte. Ein hochgeladenes Paket wird nie abgespielt.

```json
"simulation": {
  "interval_s": 5, "timelapse": 12,
  "places": [ { "name": "Home", "lat": 52.52, "lon": 13.405 }, { "name": "Office", "lat": 52.50, "lon": 13.438 } ],
  "cycle": [["parked", 3], ["enter", 1], ["start", 1], ["drive", 8], ["stop", 1], ["leave", 1]],
  "fuel": { "pct_per_km": 0.1, "km_per_pct": 10 },
  "electric": { "pct_per_km": 0.27, "km_per_pct": 5.2, "charge_below_pct": 40, "charge_step_pct": 9, "charge_limit_pct": 80, "charge_kw": 11 },
  "warnings": [ { "code": "washer_fluid", "text": "Washer fluid low" } ]
}
```

Mindestens zwei `places`; alles ist begrenzt, unbekannte Schlüssel werden verworfen. Der Spieler richtet sich nach dem Auto, das er spielt: Ein Verbrenner leert seinen Tank, ein Elektroauto seinen Akku (und steckt sich an, wenn er niedrig ist); ein Auto mit **zwei Energien** – ein Plug-in-Hybrid, ein Range Extender – fährt zuerst mit dem Akku, lässt den Motor übernehmen, wenn der Akku leer ist, steckt sich an, wenn er niedrig ist, und meldet Tank und Akku jeweils für sich (`fuel_level_pct`, `battery_pct`, `electric_range_km`, den Verbrauch jeder Energie). Die `electric`-Werte sind für ein Auto mit großem Akku gemacht; ein kleiner Akku füllt und leert sich in Prozent schneller. Siehe den *Demo connector* in der [Quellen-Repo](https://github.com/Matze89x/ha-car-assistant-sources).

Ein Szenario darf auch einen **`scan`** tragen: Das Auto liefert dann ab und zu einen ausgedachten Diagnose-Scan, über die Schnittstelle, die auch ein echtes Plugin nutzt (`POST /api/v1/vehicles/<id>/scan`, siehe [Plugin-API](api.de.md)). So lassen sich die Seite Sicherheit, der Vergleich mit dem Scan davor und die Meldung bei einem neuen Fehlercode ausprobieren.

```json
"scan": {
  "every": 6,
  "units": [
    { "id": "01", "name": "Engine", "only": "fuel", "info": { "model": "EX-ECM 4200", "odx": "EX_ECU_0042" },
      "script": [ [ { "code": "P0171", "status": "pending", "count": 1 } ], [ { "code": "P0171", "status": "stored", "count": 4 } ], [] ] },
    { "id": "08", "name": "Climate", "script": [ [] ] }
  ]
}
```

Am Ende jeder `every`-ten Fahrt (1 - 50, Standard 6; die erste Fahrt zählt mit) - das Auto ist angekommen, die Zündung ist noch an - sendet der Spieler einen Scan: die Steuergeräte, die antworten, ein paar Live-Werte und den Kilometerstand. `script` ist das, was ein Steuergerät im ersten Scan meldet, im zweiten und so weiter - eine Liste von Fehlercodes, geschrieben wie in einem echten Scan, `[]` für einen sauberen - und beginnt nach dem letzten von vorn. `only` (`"fuel"` oder `"electric"`) behält ein Steuergerät nur für diese Art Auto: Ein Elektroauto hat einen Antrieb, wo ein anderes Auto einen Motor hat; ein Plug-in-Hybrid zählt als Auto mit Kraftstoff. Jeder Schritt eines Skripts folgt den Regeln eines echten Scans (Id, `info`, Codes, Status, Freeze-Frame); was die Schnittstelle ablehnen würde, wird beim Lesen des Pakets weggelassen. Eine App, die `scan` nicht kennt, spielt die Fahrt wie bisher.

## Dateien eines Pakets (Downloads ohne Dienst)
Ein Paket darf geprüfte **Binärdateien** mitbringen, die die App selbst ausliefert - zum Beispiel das Programm für das Gerät im Auto oder ein fertiges Datenpaket. Dafür muss kein Dienst laufen. Das Paket bleibt lesbar; die Binärdateien sind nur Material zum Herunterladen und werden **nie ausgeführt**. Lade nur aus Quellen, denen du vertraust.

```
"files": [{"name": "carassistant.jar", "path": "assets/carassistant.jar", "label": "Programm für das Auto", "note": "...",
           "sha256": "<Prüfsumme>", "size": 125840}],
"bundles": [{"name": "install.zip", "label": "Datenpaket",
             "entries": [{"from": "scripts/custom.sh", "to": "mod/custom.sh"},
                         {"from": "assets/carassistant.jar", "to": "mod/carassistant/carassistant.jar"}]}],
"docs": "Hol dir {file:carassistant.jar} und lege es auf die Karte."
```

- **`files`** (höchstens 10): erlaubte Endungen `.jar .zip .bin .json .txt .md .pdf` (eine feste Liste, nichts Ausführbares), höchstens 8 MB je Datei und 20 MB zusammen. `sha256` und `size` sind Pflicht, und dieselbe Prüfsumme und Größe stehen im Index (`plugins/index.json`, `"files": [{"name", "sha256", "size"}]`) neben der Prüfsumme der `package.zip`. Passt eine Datei nicht, wird **nichts** entpackt oder angeboten.
- **Ablage:** Beim Installieren landen die Dateien schreibgeschützt in einem Ordner der App (`plugin-files`) - getrennt vom Code-Ordner und für den Dienst gesperrt. Sie werden nicht entpackt und nicht geöffnet.
- **Auslieferung:** `GET /plugins/<id>/files/<Name>` nur für **angemeldete Personen**, mit `Content-Disposition: attachment`, dem `Content-Type` der Endung und `Cache-Control: no-store`. Es geht auch bei gestopptem Dienst. Beim Entfernen des Plugins werden die Dateien gelöscht.
- **Freigabe:** Die Dateien stehen mit ihren Prüfsummen auf der Freigabe-Seite (derselben wie beim Dienst) und auf der Paketseite vor dem Installieren; es wird nichts ausgeliefert, bevor ein **Administrator** genau diese Liste freigegeben hat. Eine neue Version mit anderen Dateien (oder anderer Dienst-Beschreibung) wird mit dem *Aktualisieren* freigegeben, das du drückst, wenn du das Paket vorher freigegeben hattest.
- **`bundles`** (höchstens 5, bis zu 40 Einträge): ein Zip, das die App **auf Abruf baut** aus Dateien des Pakets - seinen Textdateien (auch `.sh`, als Text; sie werden nie ausgeführt) und seinen `files`. Reihenfolge, Pfade und Zeiten sind fest, dasselbe Paket gibt also immer dieselben Bytes. Die Quelle eines Eintrags ist immer eine Datei des Pakets, nie etwas aus dem Netz; Pfade ohne `..`. Ein Bundle wird wie eine Datei angeboten. **Ausnahme: `connection_file_to`** (ein Pfad im Zip, nur mit `connection_file` im Manifest): die App legt dort die Anbindungsdatei ab, gefüllt mit dem Token dieses Durchlaufs. Ein solches Bundle gibt es nie als normalen Download; es wird nur in Schritt 3 der Einrichtungsanleitung (`setup`-Schritt `files`, in dessen `bundles`) für einen Administrator gebaut, nachdem das Token mit dem gespeicherten Fingerabdruck verglichen wurde, mit `Cache-Control: no-store`; nichts davon wird gespeichert. Die Seite warnt, dass das Zip das Token wie ein Passwort enthält. Bundles ohne den Schlüssel enthalten nie das Token. Ein Bundle darf `l10n` (`label`, `note` je Sprache) tragen wie die Einstellungen; die Anleitung zeigt nur Label und Notiz des Bundles, die Liste der Einträge nur auf der Info-Seite, und ein gemeinsames Token-Feld für alle solchen Bundles (die einzelne Anbindungsdatei steckt zugeklappt hinter *Datei einzeln laden*).
- **Wo es erscheint:** die Gruppe *Dateien* auf der Seite *Info* und auf der Einstellungsseite des Plugins: Knopf, Name, Größe, kurze Prüfsumme, der Hinweis, und bei einem Bundle, was hineinkommt. In `docs` wird `{file:carassistant.jar}` zum Link auf die Datei.
- **Bauen und prüfen:** `tools/build_plugin_package.py` nimmt die Dateien aus `assets/`, trägt `sha256` und `size` in die `plugin.json` ein und schreibt die Dateien in den Index; `tools/check_plugin.py` prüft sie (Größen, Prüfsummen, Index, Bundle-Quellen, `{file:...}`).
- **`hidden: true`** an einer Datei: sie wird nicht zum Download angeboten (`GET /plugins/<id>/files/<name>` antwortet 404), steht nicht einzeln unter *Dateien fürs Auto* und auf der Seite *Info*, und `{file:<name>}` in `docs` bleibt Text. Auf der Freigabeseite bleibt sie mit Name, Größe und Prüfsumme (als *nur für den Dienst* gekennzeichnet), gilt wie jede Datei als freigegeben (ein geändertes `hidden` braucht eine neue Freigabe), darf Eintrag eines `bundles` sein und ist für einen Dienst mit `"files": "read"` lesbar (siehe unten). Alles außer ja / nein weist das Paket ab.
- **Ein Dienst, der die Dateien seines Pakets liest.** `"service": {"entry": "svc.py", "files": "read"}` gibt dem Dienst die Umgebungsvariable **`CA_FILES_DIR`**: ein Ordner mit genau den `files` des Pakets unter ihrem `name`, **schreibgeschützt** (der Dienst kann sie weder schreiben noch ändern; jede Datei wird beim Kopieren gegen Prüfsumme und Größe geprüft). Typisch: ein Dienst, der aus eigenen Binärdateien (`hidden: true`) und den Wünschen der Person EIN Zip baut. Der Schlüssel gehört zur Freigabe - die Freigabeseite sagt *Liest die Paket-Dateien* mit Liste und Prüfsummen, und eine neue Version, die den Schlüssel hinzufügt oder entfernt, wird mit dem *Update* freigegeben, das du drückst (wenn du das Paket vorher freigegeben hattest), sonst braucht sie eine neue Freigabe. Ohne den Schlüssel sieht der Dienst die Dateien nicht (sie liegen in einem für ihn geschlossenen Ordner); jeder andere Wert als `"read"` weist das Paket ab.
- **Eigene Stile und eigener Code der Seiten (`custom.css`, `custom.js`).** Ein Paket mit Seiten darf zwei Dateien mitbringen, genau so benannt und oben im Paket liegend (Pfad = Name), in `files` (Prüfsumme und Größe wie jede Datei): **`custom.css`** (bis 40 KB) und **`custom.js`** (bis 60 KB). Sie sind automatisch `hidden` (nie ein Download). Sie werden **nur auf den Seiten dieses Pakets** geladen (nie auf einer anderen Seite, nie vor der Freigabe), und die Adresse trägt die Prüfsumme, eine neue Version wird einmal geholt und dann behalten. **Das Stylesheet wird von der App eingegrenzt und bereinigt:** Jede Regel gilt nur unterhalb von `main[data-int="<id>"]` (`html`, `body`, `:root` meinen diese Seitenwurzel; ein Geschwister-Selektor fällt weg), und es fallen weg `@import`, `@property`, `@counter-style`, `@font-face`, jede Adresse außer `data:`, `position` außer `static` / `relative` / `absolute`, `var()` in `position` und `z-index`, `all`, Escapes (ein Backslash außerhalb eines Strings), `expression()` und Ähnliches, Regeln in Regeln sowie jeder Selektor, Wert oder jede Bedingung, die nicht in sich geschlossen ist (eine einzelne Klammer, ein Anführungszeichen über einen Zeilenumbruch, eine Adresse mit Klammer darin) - ein `z-index` über 10 wird auf 10 gesetzt; `@keyframes` (ihre Namen bekommen `pkg--<Kennung>--` davor (kein Paket kann eine Animation der App ersetzen), die Verweise in `animation` ziehen mit), `@media`, `@supports` gehen. **Das Skript** wird in einer eigenen Funktion ausgeliefert (jeder Lauf hat seinen eigenen Bereich, ein `const` ganz oben ist also auch beim erneuten Öffnen der Seite in Ordnung), läuft nach dem Aufbau der Seite (`defer`), braucht kein `DOMContentLoaded` und steht unter der unveränderten CSP (kein `eval`, kein Inline-Skript). Es läuft **nur, solange eine Seite des Pakets offen ist**, und muss beim Dokument-Ereignis **`ca:leave`** hinter sich aufräumen (ein weicher Seitenwechsel lädt die Seite nicht neu; nur Listener auf `document` und `window` werden für dich entfernt). Es läuft im Browser jeder Person, die die Seite öffnet, und kann dort alles tun, was diese Person in der App kann. **Freigabe:** Die Freigabeseite und die Installationsseite zeigen beide Dateien mit der **vollen Prüfsumme** und einer Warnung; das Installieren des Pakets ist die Freigabe (die Seite warnt vorher, ein Klick); ein *Aktualisieren* behält sie, auch wenn sich diese Dateien geändert haben (Anordnung des Besitzers, 2026-12-20). **Haken an den Anzeigeseiten:** Jede Wertzelle (`.dsp`) trägt `data-shape` (`ring`, `bar`, `number`), `data-pct` (0-100; fehlt bei einer Zahl und solange kein Wert da ist) und die Stil-Variable `--v` (dieselbe Zahl, 0 wenn sie fehlt); der Ring ist `.dsp-ring > svg > .dsp-track + .dsp-arc`, der Balken `.dsp-barline > i`. Eine Live-Seite zeichnet ihre Zellen alle paar Sekunden neu, danach also erneut ausschmücken (es sind neue Elemente). Ein Ring oder Balken mit **`"animate": "sweep"`** im Eintrag fährt beim Öffnen der Seite einmal von 0 → 100 % → Wert, von der App gemacht (nicht bei *Bewegung reduzieren*) - kein Code nötig.
- Die Regel „Ein Paket ist lesbar (nur Text und einfache Bilder)“ (außer den Dateien `custom.css` und `custom.js`, siehe unten) gilt für alles außer `files`.

## Werte-Kacheln auf Home
Ein Plugin oder eine Integration kann kleine **Werte-Kacheln** auf die Home-Seite des Autos legen, solange sie läuft:
```
"tiles": [
  {"id": "cabin", "label": "Innenraum", "icon": "weather-cloudy", "signal": "my_plugin.cabin_temp", "unit": "°C", "decimals": 1},
  {"id": "speed", "label": "Tempo", "data": "speed_kmh", "unit": "km/h", "l10n": {"en": {"label": "Speed"}}},
  {"id": "service_days", "label": "Service in", "data": "service_due_days", "unit": "Tage", "l10n": {"en": {"label": "Service in", "unit": "days"}}}
]
```
Eine Kachel nimmt ihren Wert aus einem Rohsignal, das das Plugin geliefert hat (`signal`, siehe `POST …/signals`), **oder** aus einer Standardzahl der Plugin-API (`data`, zum Beispiel `speed_kmh`). Höchstens 8 Kacheln; `icon` stammt aus [icons.de.md](icons.de.md); `unit` und `decimals` (0-3) sind freiwillig. `l10n` übersetzt das `label` **und die `unit`** je Sprache (die Einheit aus der eigenen Übersetzung des Plugins gewinnt); ohne übersetzte Einheit übersetzt die App die Zeitwörter, die sie kennt - `days`, `hours`, `minutes`, `weeks`, `months`, `years` (auch im Singular) - selbst in die Sprache der App (*Tage*, *Std.* ...), jede andere Einheit steht so, wie sie geschrieben wurde. Eine Kachel erscheint nur, **solange das Plugin läuft und ein Wert da ist**; die Person kann sie wie jedes Widget verschieben, in der Größe ändern und ausblenden.

## Die Schnittstellen-Seite eines Pakets
Der Name auf einer Kachel unter *Verwaltung* öffnet die Info-Seite des Pakets (Reiter *Überblick*, *Schnittstellen* und *Protokoll*). **Schnittstellen** ist eine Seite, die alles zeigt, was das Paket anbietet oder nutzt - so sieht jeder, wo eine Schnittstelle erreicht wird und was ein anderes Paket nutzen könnte. Sie hat drei Gruppen (*Sendet an Car Assistant*, *Liest von Car Assistant*, *Bietet selbst an*) und die Einstellungen, die es liest. Jede Zeile ist entweder vom Paket **angegeben** oder **gesehen** (das Paket hat sie wirklich genutzt: Adresse, die **Namen** der Felder, wie oft, wann zuletzt - nie ein Wert; das wird immer vermerkt, nicht nur bei Debug, und verschwindet mit dem Paket).

Ein Paket beschreibt sich in seiner `plugin.json` (beide Schlüssel freiwillig):
```
"docs": "Ein längerer Text für die Seite (bis 3000 Zeichen).",
"interfaces": [
  {"direction": "sends", "name": "Fahrzeugdaten", "path": "/api/v1/vehicles/<id>/data", "fields": ["odometer_km", "position"], "note": "alle 2 Minuten"},
  {"direction": "reads", "name": "Steuerung", "path": "/api/v1/vehicles/<id>/control", "note": "Debug-Schalter und Takt"},
  {"direction": "offers", "name": "Nachrichten für das Fahrzeug-Display", "path": "/car/news/", "note": "vom Auto abgerufen, ohne Anmeldung"}
]
```
`direction` ist `sends` (an die App), `reads` (von der App) oder `offers` (eine Adresse, Seite oder Datei, die das Paket bereitstellt). Höchstens 40 Einträge. Eine Zeile darf `"l10n": {"de": {"name": "...", "note": "..."}}` mitbringen, ihre zwei Texte in anderen Sprachen (wie bei den Einstellungen): die Seite zeigt den der App und fällt sonst auf den englischen Text zurück. Die Seite ergänzt von selbst: die Adressen des Dienstes (mit der vollen Adresse), die Seiten einer Integration (mit ihrer API-Adresse), die Anbindungsdatei und alles, was das Paket wirklich genutzt, aber nicht angegeben hat (markiert *nicht vom Paket angegeben*).

**Wer darf die Schnittstellen nutzen?** Heute spricht nur ein **Plugin** mit der Plugin-API (es hat ein Token). Eine *Integration* beschreibt Seiten, Erinnerungen und Widgets und hat kein Token; sie kann die API nicht aufrufen. Andere Pakete können nutzen, was ein Paket **anbietet** (seine Adressen, seine Seiten über `GET /api/v1/vehicles/<id>/modules/<Integration>/<Seite>`) - die Schnittstellen-Seite zeigt, wo.

## Zugangsdaten eines Plugins
Ein Plugin, das sich bei einem Webdienst anmeldet, hält die Zugangsdaten in seinen Einstellungen (ein `password`-Feld: auf der Seite verdeckt, leer = behalten). Die Werte liegen in der Datenbank der App, werden dem Dienst des Plugins in `settings.json` übergeben und gehören **nur zu einer Sicherung, die mit einer Passphrase gemacht wurde** ([Sicherungen](backup.de.md)): dann liegen sie in ihrem verschlüsselten Block und kommen nach einer Wiederherstellung zurück, auch auf einem anderen System. Sie werden nie angezeigt, protokolliert oder in die Verkehrsansicht geschrieben, und sie liegen **verschlüsselt** in der Datenbank (der Schlüssel liegt in `secret.key` im Datenordner und ist nie Teil einer Sicherungsdatei). Der Zugangsschlüssel einer Quelle wird genauso gespeichert.

## Einstellungsseite

**So sieht das aus.** Die Bilder zeigen die Seitenmuster (`python tools/design_variants.py > plugin.json` erzeugt das Paket: hochladen und jede Feldart selbst ausprobieren).

![Jede einfache Feldart](screenshots/de/pattern-fields.png)

![Auswahl von einem, von vielen und die Schnittstellen](screenshots/de/pattern-choices.png)

![Eine Reihe von Schaltern](screenshots/de/pattern-switches.png)

![Ein Tab mit zwei Spalten](screenshots/de/pattern-two.png)

![Überschriften, Werte des Plugins, ein Aufklappbereich und ein Ausgabekasten](screenshots/de/pattern-status.png)

![Ein Katalog von Zeilen mit ihren kleinen Feldern](screenshots/de/pattern-rows.png)

Eine Zeile einer sortierbaren Liste (`"sortable": true`) bleibt offen, solange sie an ist. Ohne Sortieren klappt eine Zeile mit Symbol oder Kanal ihre Felder ein, wenn sie eine Zeile `last` oder einen Kasten hat; eine Zeile mit Symbol und ohne Felder ist eine einzige Zeile. Von den klappbaren Zeilen ist immer nur eine offen: Wer eine öffnet, schließt die anderen (eine Zeile mit Fehler bleibt offen), und nichts Eingetipptes geht verloren. Eine geöffnete Zeile trägt unten das *Speichern* der Seite (bei einer neuen Zeile *Hinzufügen*); danach steht die Seite wieder an dieser Zeile. Auf einem Reiter mit solchen Zeilen steht unter den Abschnitten kein *Speichern*: Es erscheint dort nur, wenn auf der Seite etwas geändert ist, das keine offene Zeile mitspeichert (ein Schalter, eine hinzugefügte, entfernte, verschobene oder zugeklappte Zeile, eine Einstellung neben der Liste), und verschwindet wieder, wenn es zurückgestellt wird; ein noch nie gespeichertes Plugin hat es von Anfang an. In der Kanalliste erscheint ein Kanal, den eine andere Zeile der Seite nutzt, schon vor dem Speichern als besetzt, und einer, den eine Zeile losgelassen hat, ist sofort wieder frei; was andere Plugins belegen, wird bei jedem Öffnen einer Zeile oder Liste neu abgefragt, und beim Speichern prüft der Server noch einmal.

![Zeilen zum Aufklappen und eine Zeile ohne Felder](screenshots/de/pattern-folding.png)

*Verwaltung* zeigt jedes Plugin als Kachel. Sein Name öffnet die Info-Seite (*Überblick*, *Schnittstellen*, *Protokoll*); der Schalter im Kopf startet und stoppt es (Plugins *Läuft* / *Gestoppt*, Integrationen *An* / *Aus*); die eine Zeile unten hält *Deinstallieren* (der Eimer), *Protokoll* (Plugins und Pakete mit Dienst), *Einstellungen*, die eigenen Knöpfe des Pakets und rechts die eine Hauptaktion: *Prüfen und freigeben*, *Aktualisieren* (eine neuere Version wird angeboten; es öffnet das Update-Fenster mit beiden Versionen und dem Changelog, siehe [sources.de.md](sources.de.md#ein-paket-aktualisieren)), *Einrichten* oder *Öffnen*. Die Einrichtungsanleitung (wenn das Plugin eine mitbringt), und *Deinstallieren* stehen auf der Einstellungsseite. *Einstellungen* öffnet eine **eigene Seite** (Zurück führt zur *Verwaltung*) mit allem, was der Benutzer ändern kann: die Felder aus `settings` in der `plugin.json` und das Verbindungs-Token (*Neues Token*). Erst *Speichern* speichert; falsche Eingaben werden benannt, und es wird nichts gespeichert, bis sie korrigiert sind. Es funktioniert wie die Einstellungen von Home Assistant: Du beschreibst die Optionen als JSON, die App macht daraus Schalter, Auswahlfelder, Schieberegler und so weiter.

Die **Einstellungsseite** eines Plugins hält jede Karte kurz: Sie sagt eine Sache in so wenigen Zeilen wie möglich. **Protokolleinstellungen:** EINE Zeile Information (wie es funktioniert, solange der Schalter aus ist; wann es sich von selbst ausschaltet, solange er an ist), der Schalter *Debug-Protokolle schreiben* mit den Tagen (1, 3 oder 7) darunter im selben Block – sie warten dort, solange der Schalter aus ist –, die Zeile *Protokollzeilen* mit *Leeren* und unten rechts *Protokoll ansehen*. **Token** ist EIN Fenster: das Token selbst (ein Administrator liest es und kopiert es mit dem Knopf; wo die App es nicht aufbewahrt, steht nur sein Fingerabdruck da) und der Knopf *Neues Token*, nebeneinander, wo Platz ist, und untereinander auf einem Handy, mit einer kurzen Zeile Information. Wer ein Plugin neu installieren und sein Token behalten will, notiert es vorher: Die Einrichtungsanleitung lässt es dich als vorhandenes Token eingeben (Schritt 2). **Deinstallieren** ist eine Gefahrenzone: sie sagt, was verloren geht (das Plugin mit seinen Einstellungen, seinem Token und seinem Protokoll; was nur dieses Plugin geliefert hat, geht mit - Fahrten, Tankeinträge, Kilometerstand und Standort bleiben), und fragt mit dem Namen des Plugins noch einmal nach, bevor etwas entfernt wird.

| `type` | was der Benutzer sieht | weitere Schlüssel |
|---|---|---|
| `text` (Standard) | eine Zeile | `placeholder`, `unit`, `required` |
| `textarea` | mehrere Zeilen | `rows` (2-12), `placeholder`, `required` |
| `password` | verdeckt; leer = gespeichertes Geheimnis behalten | `required` |
| `number` | eine Zahl, gegen die Grenzen geprüft | `min`, `max`, `step`, `unit`, `required` |
| `slider` | ein Schieberegler mit angezeigtem Wert | `min` (0), `max` (100), `step`, `unit` |
| `bool` | ein Schalter, von der App am rechten Ende seiner Zeile gezeichnet (wie beim iPhone; ein Plugin kann ihn nicht anders setzen) | `default`: `true` / `false` (oder der Text `"1"` / `"0"`; ohne Angabe startet er aus) |
| `select` | ein Auswahlfeld | `options`: `[{"value": "eco", "label": "Sparsam"}]` (höchstens 30; ein Wert hat kein Komma) |
| `radio` | eines von wenigen, alle sichtbar | `options` |
| `multiselect` | beliebig viele ankreuzen (Kontrollkästchen) | `options`; gespeichert als `a,b` |
| `interfaces` | ein **Menü der Schnittstellen** der Plugin-API, die das Plugin füllt: ankreuzen, was es liefert; was ein anderes Plugin des Autos hält, ist gesperrt (siehe unten) | `offers` (Namen von Feldern der [Plugin-API](api.de.md); keine = alle, die einen Namen haben), `default` (Liste der von Anfang an angehakten Namen, `[]` = keine); gespeichert als `a,b`, ein Dienst bekommt eine Liste |
| `items` | ein **Katalog aus Zeilen**, jede mit Nein / Ja und kleinen Feldern, als ein Fenster pro Zeile gezeichnet (siehe unten) | `catalog`, `custom`; gespeichert als EIN Text (JSON) |
| `list` | Zeilen aus Name und Wert (zum Beispiel Nachrichten-Feeds und ihre Adressen), hinzufügen / entfernen und mit dem **Griff links in jeder Zeile** in die Reihenfolge bringen (mit Maus oder Finger ziehen, oder die Pfeiltasten auf ihm), höchstens 30; der Dienst bekommt sie in der angezeigten Reihenfolge als `[{"name", "value"}]` | `name_label`, `value_label`, `value_max`, `columns`, `min_rows`, `templates`, `default` (siehe unten) |
| `url` | eine Webadresse (http / https), geprüft | `required` |
| `email` | eine E-Mail-Adresse, geprüft | `required` |
| `time` | eine Uhrzeit `HH:MM` | |
| `date` | ein Datum `JJJJ-MM-TT` | |
| `color` | eine Farbauswahl; gespeichert als `#rrggbb` | |
| `section` | eine Überschrift (mit `help` als Text), die die Felder darunter gruppiert | |
| `tab` | ein Reiter der Einstellungsseite: `id` (Kleinbuchstaben, `_`), `label`, optional `icon` (ein Icon der App) und `l10n`. Jede Einstellung danach gehört zu diesem Reiter, bis zum nächsten `tab`; Einstellungen vor dem ersten `tab` bilden den Reiter *Allgemein*. Ohne `tab` (oder mit nur einem) bleibt die Seite eine Liste. Alles um die Einstellungen herum (Einrichtungsanleitung, Dateien, Token und Anbindungsdatei, Deinstallieren) steht unter dem ersten Reiter. Ein Reiter hat keinen Wert; `show_if`, `advanced` und der Schlüssel jeder Einstellung gelten wie bisher. Der erste Reiter heißt auf der Seite immer *Allgemein*, egal was sein `label` sagt (siehe [Der Reiter Allgemein](#wann-etwas-erscheint-und-der-reiter-allgemein)). | `id`, `label`, `icon` Mit `"cards": true` an einem `tab` ist jeder `section` darin ein eigenes Fenster. In einem Reiter mit `cards` steht ein `value` mit `"head": true` klein rechts neben der Überschrift, und eine `section` kann `popup` mitbringen (`label` des Knopfes, `text`, bis zu 6 https-`links` mit `label` / `url`, `l10n`): ein Knopf *Hilfe*. |
| `info` | nur ein Text (`label` fett, `help` als Text), nichts gespeichert | |
| `group` | eine zuklappbare Gruppe: jedes Feld danach gehört dazu, bis zur nächsten `group` oder `section` | `label`, `help`, `icon`, `open`, `show_if` |
| `value` | eine Zeile, die nur der Dienst schreibt (siehe [Freiraum für das Plugin](#freiraum-für-das-plugin-eigene-schritte-einstellungen-und-werte)) | |

Die Schlüssel für das Aussehen (`help_fold`, `wide`, `chips`, `copy`, `columns`) beschreibt [Plugin-Gestaltung](plugin-design.de.md).

**Reihenfolge, eine Spalte, Zeilen zum Lesen.** Eine Einstellung `items` mit `"sortable": true` zeigt an jeder Zeile ihres Katalogs den Griff; die Person bringt die Zeilen einer Gruppe in ihre Reihenfolge, und das gespeicherte Objekt trägt `"_order": [ids aller Zeilen]` (Zeilen einer neueren Version stehen am Ende; ohne `_order` gilt die Reihenfolge des Katalogs). Eine Zeile darf `show_if` tragen (wie eine Einstellung): sie erscheint nur, solange die Bedingung gilt; ihr gespeicherter Wert und Platz bleiben. Eine Zeile des Katalogs darf ein `icon` (ein Symbol der App) nennen, das vor ihrem Namen steht. Ein `tab` mit `"columns": 1` hält seine Statuszeilen (`value`) in einer Spalte. Eine Seite mit Reitern hat keine eigene Überschrift; ein `tab` kann mit `title` eine setzen (60 Zeichen, auch in `l10n`); ein Reiter nur mit `value`, `info` und `section` hat keinen Knopf *Speichern*. Ein `select` oder `radio` mit `"style": "segmented"` ist eine Leiste wie die Reiter, die bei Bedarf waagrecht scrollt; eine Option darf ein `icon` tragen.

**Ohne Beschriftung.** Ein `label`, das nur aus Leerzeichen ohne Breite (U+200B) besteht, zeichnet keine Beschriftung über einer Leisten- oder Radio-Auswahl, einem `multiselect`, `items` oder `list` (etwa unter einer `section`-Überschrift, die alles sagt).

**Mehr zu `list`.** `columns` (höchstens 3): mehr Zellen in einer Zeile als Name und Wert - `[{"key": "second", "label": "Second line", "max": 80, "l10n": {"de": {"label": "Zweite Zeile"}}}, {"key": "logo", "label": "Logo address"}]`. `key` ist ein kleingeschriebener Name (`a-z`, Ziffern, `_`, höchstens 20 Zeichen; nicht `name`, `value`, `label`, `l10n` und nicht doppelt), `max` die Länge der Zelle (1 bis 500, Standard 120). `value_max` (1 bis 500, Standard 200) legt dasselbe für den `value` der Zeile fest (eine lange Stream-Adresse); der Name bleibt bei 80. Ein Text, der länger als seine Grenze ist, wird **mit einer Meldung abgelehnt, es wird nichts gespeichert** - nie still gekürzt, denn eine mittendrin abgeschnittene Adresse führt ins Leere; die Seite selbst hört bei der Grenze mit dem Tippen auf. Eine Spalte, die sich nicht verwenden lässt, wird weggelassen; mehr als drei werden nicht gelesen. Die Seite zeigt die zusätzlichen Zellen unter Name und Wert, paarweise. Der Dienst bekommt jede Zeile als `{"name", "value", "second", "logo"}` - jede Spalte ein eigener Schlüssel, eine leere Zelle ist `""`. Gespeichert (und an `{key}` in `env` übergeben) ist die Zeile eine Textzeile `name | value | second | logo`; ein `|` in einer Zelle wird durch ein Leerzeichen ersetzt. Eine Liste ohne `columns` bleibt wie bisher (Name und ein Wert, der den Rest der Zeile nimmt). `default`-Zeilen und `templates` dürfen dieselben Schlüssel tragen (`{"name": "Radio A", "value": "https://...", "second": "News"}`). `min_rows` zählt eine Zeile, sobald eine ihrer Zellen gefüllt ist. `min_rows` (1 bis 30): Speichern mit weniger Zeilen wird mit einer einfachen Meldung verweigert, und die letzten Zeilen lassen sich nicht entfernen. `templates` (höchstens 30): `[{"label": "Comfort <-> Dynamic", "name": "ADS Comfort Dynamic", "value": "comfort_dynamic", "l10n": {"de": {"label": "..."}}}]` - die Seite zeigt eine Auswahl der vorbereiteten Zeilen und einen Knopf *Hinzufügen*, der die gewählte Zeile anhängt; danach ist es eine gewöhnliche Zeile, die man ändern, entfernen und sortieren kann. `default` einer `list` darf die Zeilen sein, mit denen eine Neuinstallation startet: `[{"name": "...", "value": "..."}]` (höchstens 30; ein `|` in einem Text wird zu einem Leerzeichen). Apps, die diese Schlüssel nicht kennen, ignorieren sie: die Liste bleibt eine gewöhnliche Liste. **Typisierte Spalten:** Eine Spalte darf `"type": "number"` sagen (ein Zahlenfeld; der Dienst bekommt eine Zahl, eine leere Zelle ist `null`, `3,5` wird als `3.5` gespeichert), `"date"` (ein Datumsfeld; gespeichert und übergeben als `JJJJ-MM-TT`) oder `"select"` (eine Auswahl mit `"options": [{"value": "pro", "label": "Professional"}]`, wie bei einer Auswahl-Einstellung, bis zu 12; ohne Optionen ist es ein Text). Eine Zelle, die nicht zu ihrem Typ passt, wird mit einer Meldung abgelehnt, es wird nichts gespeichert. Ohne `type` ist eine Spalte ein Text, wie bisher. **`value_options`** (höchstens 30, optional): die Zelle `value` der Zeile wird eine Auswahl - `[{"value": "comfort_dynamic", "label": "Comfort / Dynamic", "l10n": {"de": {"label": "Komfort / Dynamisch"}}}]` (der Wert hat kein Komma und höchstens 40 Zeichen). Die gespeicherte Zeile bleibt `name | value | ...`, der Dienst bekommt `value` als Text, genau wie bisher; eine App, die den Schlüssel nicht kennt, zeigt ein gewöhnliches Textfeld. **Alte Werte bleiben erhalten.** Eine gespeicherte Zelle, die nicht mehr zu ihrer Spalte passt (ein alter Text in einer `select`-Spalte oder in einer Auswahl aus `value_options`, ein alter Text in einer `date`- oder `number`-Spalte), wird so gezeigt, wie sie ist, mit der Marke *alter Wert* und einem kurzen Hinweis, und bleibt gespeichert, wenn die Einstellungen unverändert gespeichert werden; sie wird nie still geleert oder verworfen. Ein **neuer** Eintrag, der nicht passt, wird wie bisher abgelehnt.

**`docs` und seine Übersetzung.** `docs` (3000 Zeichen) behält seine Absätze: Zeilen werden aufgeräumt, höchstens eine Leerzeile hintereinander, Zeilenumbrüche bleiben und werden angezeigt. `l10n.<Sprache>.docs` ist derselbe Text in einer anderen Sprache und wird statt `docs` gezeigt, wenn die Seite diese Sprache hat.

**Längen von Texten - längere werden in der App ohne Meldung abgeschnitten.** `label` 60 Zeichen (die Beschriftung eines Reiters 40), `help` 300 (in den Feldern einer Seite, `pages[].fields`: 200), alle auch in `l10n.<Sprache>`; Zeilenumbrüche werden zu Leerzeichen. `tools/check_plugin.py` warnt vor einem Text, der abgeschnitten würde - ein Hilfetext, der mitten im Satz endet, wurde abgeschnitten.

Jedes Feld hat `key` (Kleinbuchstaben, `_`), `label` und optional einen `help`-Text (unter dem Feld), `default` und `l10n` (übersetzte `label` / `help`). `section`, `info` und `tab` brauchen keinen `key`. Höchstens 12 Reiter; die Zahl der Felder hat keine eigene Grenze (die Größe der `plugin.json` begrenzt sie).

**Ein Wert je Zeile:** Ein `interface`-Feld einer Zeile mit `"single": true` bietet die Sammelkanäle nicht an (`doors`, `windows`, `lights`, `tyre_pressure_bar`); einzelne Türen, Fenster, Lichter und Reifen bleiben. Eine schon gespeicherte Wahl bleibt.

**Namen vom Kanal:** Eine `items`-Einstellung mit `"label_from_channel": true` nennt jede Zeile, deren `id` ein Kanal der Plugin-API ist, so wie die Kanalauswahl, in der Sprache der App; das eigene `label` der Zeile ist nur der Rückfall.

**Hinter den Rohdaten:** Ein `value`-Feld mit `"at": "raw"` zeigt nur seinen Wert, hinter der Überschrift der Rohdaten der Zeile nach einem Mittelpunkt (`Rohdaten · tacho.kilometer · 21.12. 15:58`; nichts, solange er leer oder `–` ist), statt in einer eigenen Zeile.

**Die ID unter dem Namen:** Eine `items`-Einstellung mit `"show_id": true` nennt in der Zeile unter jedem Namen auch die ID der Zeile (erst der Wert: `4.5 · outside_temp_c`, ohne *Verbunden* / *Getrennt*: das zeigt der Schalter). Eine eigene Zeile zeigt unter dem Namen nur ihre *Ausgabe*. `"custom": {"icon": "tune"}` gibt jeder eigenen Zeile dieses Symbol.

**Ein Kasten am Fuß einer Zeile** (ab Car Assistant 0.9.2): Ein `value`-Feld mit `"box": true` steht unter allem anderen der Zeile, unter *Rohdaten* und *Ausgabe*, als Kasten mit seinem `label` als Überschrift. Eine Zeile mit so einem Kasten und einem Kanal (oder einem Symbol) klappt ein wie eine Zeile mit der Angabe `last`. Ältere Versionen zeigen es als gewöhnliche Zeile. Mit `"text": "my_plugin.custom.{id}"` füllt die App die Zeile selbst, sobald die Seite gezeichnet wird (`{id}` = die ID der Zeile; eine noch nicht gespeicherte Zeile zeigt nichts); mit `"unless": "<Feld>"` zeigt sie stattdessen, was dieses Feld der Zeile enthält, wenn es etwas enthält.

**Bedingungen in einer Zeile:** Ein Feld einer Zeile einer `items`-Einstellung (`fields`, auch in `custom`) kann `"show_if": {"key": "channel", "equals": ""}` tragen - dieselben Prüfungen wie unten (`equals`, `not`, `in`, `not_in`, `all` / `any`), aber `key` nennt ein ANDERES Feld DERSELBEN Zeile (ein leeres Feld ist der leere Text, eine Zeile ohne Kanal - *Getrennt* - ist also `"equals": ""`). Ein Feld, das nicht gezeigt wird, wird nicht geprüft, sein Wert beim Speichern verworfen. Felder mit kurzem Text (`max_length` bis 16) stehen zweispaltig.

**Zeilen ohne Kanal:** Eine Zeile, deren Feld vom Typ `interface` auf *Getrennt* steht, nimmt nichts aus der Plugin-API, ist aber nicht tot: das Plugin schickt den Rohwert für die Zeile (`POST …/rows`, Funktion `rows-raw`, siehe [Plugin-API](api.de.md#rohwerte-deiner-zeilen)) oder legt ihn wie bisher als freies Signal ab, das genau wie die Zeilen-ID heißt (`POST …/signals`); der Administrator kann dafür eine Umwandlung schreiben (dasselbe Jinja-Feld wie bei einem Kanal, abgelegt als `row.<id>` unter *Rohdaten*), und die Seite zeigt *Eingang* und *Ausgang* immer - ohne Umwandlung kommt der Wert so durch, wie er gesendet wurde. Die Einheit einer solchen Zeile ist das Textfeld `unit`, das das Paket in den Feldern seiner Zeilen deklariert (bei einer Zeile mit Kanal die Einheit des Kanals). Das Ergebnis liest das Plugin mit `GET /api/v1/vehicles/<id>/rows` (siehe [Plugin-API](api.de.md#zurücklesen)). Ein solches Signal wird nie an Home Assistant weitergegeben (nur die Kanäle), und es verschwindet mit seiner Zeile: Löscht der Administrator eine eigene Zeile (oder entfernt das Plugin), löscht die App das Signal und die Umwandlung dieser Zeile; freie Signale, die zu keiner Zeile gehören, bleiben unberührt.

**Eigene Kanäle im Widget *Fahrzeugdaten* auf dem Dashboard:** Jedes freie Signal mit einem Wert lässt sich dort anhaken, unter dem Namen deines Plugins. Bezeichnung, Einheit, Icon und `decimals` kommen aus einer Kachel oder einem Seiten-Eintrag, der es nennt (`signal`). Eine Zeile deiner `items`-Einstellung mit derselben ID gibt ihre Bezeichnung (eine Zeile aus dem Katalog auch ihr Icon) und, wenn sie keinen Kanal hat, Einheit und Umwandlung. Ohne jede Bezeichnung heißt es nach dem letzten Teil seines Namens (`my_plugin.dsi.gear` -> *Gear*). In der Auswahl stehen klein unter dem Namen die Adresse des Kanals (ohne die Vorsilbe deines Plugins) und daneben der aktuelle Wert. Wer kein Administrator ist, bekommt nur die Signale angeboten, die eine Kachel oder ein Seiten-Eintrag nennt. **Jeder Wert wird einmal angeboten, und nichts Rohes:** ein Name mit einem Teil `raw` (`my_plugin.obd.raw.1`, eine Antwort so, wie das Gerät sie gab) wird nie angeboten, auch nicht der Wert, der unter der ID einer Zeile abgelegt ist, die an einem Kanal hängt. Sendet eine Zeile ihren Wert unter einem eigenen Namen, dann lass eine `value`-Zeile der Zeile diesen Namen enthalten (`my_plugin.obd.boost`): das Widget bietet die Zeile dann einmal an, mit ihrem Namen, ihrer Einheit und dem dort gesendeten Wert. Eine Zeile, deren Ausdruck scheitert, fehlt dort (die Seite des Plugins sagt, warum).

**Bedingungen:** `"show_if": {"key": "mode", "equals": "custom"}` zeigt ein Feld nur, solange eine andere Einstellung diesen Wert hat (bei einem Schalter: `"equals": true`). Ein verstecktes Feld wird weder geprüft noch verlangt. Beispiel:
```
{"key": "mode", "type": "radio", "label": "Modus", "options": [{"value": "auto", "label": "Automatisch"}, {"value": "custom", "label": "Eigene"}], "default": "auto"},
{"key": "address", "type": "url", "label": "Adresse", "required": true, "show_if": {"key": "mode", "equals": "custom"}}
```
Mehrere Einstellungen und mehr als „ist gleich": Ein einzelner Test ist `{"key": ..., <eines davon>}` -

| Test | Das Feld ist sichtbar, solange ... |
|---|---|
| `"equals": "x"` | die Einstellung genau `x` ist (bei einem Schalter: `true` / `false`) |
| `"not": "x"` | die Einstellung alles außer `x` ist (eine leere Auswahl zählt mit) |
| `"in": ["a", "b"]` | die Einstellung einer dieser Werte ist (bis zu 12) |
| `"not_in": ["a", "b"]` | die Einstellung keiner davon ist |
| `"has": "x"` | das Kästchen `x` einer `multiselect` angekreuzt ist |

Tests werden mit `{"any": [...]}` (einer genügt) und `{"all": [...]}` (jeder) zusammengesetzt; eine einfache Liste bedeutet `all`. Sie lassen sich verschachteln (drei Ebenen, höchstens acht Tests):
```
"show_if": {"any": [{"key": "advanced", "equals": true},
                    {"all": [{"key": "mode", "in": ["custom", "expert"]}, {"key": "features", "has": "map"}]}]}
```
Eine Bedingung, die sich nicht verwenden lässt (falscher Schlüssel, leere Liste, zu viele Tests), wird verworfen: Die Einstellung ist dann einfach immer sichtbar, und `tools/check_plugin.py` sagt es dir. Ein Test auf eine Einstellung, die es nicht gibt, gilt als erfüllt, ein Tippfehler versteckt also nie ein Feld. Pakete, die nur `equals` benutzen, brauchen keine Änderung.

**Was ein Dienst bekommt** in `settings.json` (siehe unten): Zahlen und Schieberegler als Zahlen, Schalter als `true` / `false`, eine `multiselect` als Liste der angekreuzten Werte, eine `list` als `[{"name": ..., "value": ...}]`, ein Katalog (`items`) als Objekt (siehe oben), alles andere als Text. In der Verbindungsdatei sind alle Werte Text (ein Schalter ist `1` / `0`).

**Ein Katalog aus Zeilen (`type: "items"`).** Für ein Plugin, das viele Dinge anbietet, die die Person einzeln einschaltet - Messwerte, Prüfungen, Abfragen - und jedes braucht ein paar eigene Angaben. Die Seite zeichnet **ein Fenster pro Zeile**: links der Name, rechts **Nein / Ja**; der Hinweis und die Felder einer Zeile erscheinen nur, solange sie auf Ja steht. Die App weiß nicht, was eine Zeile bedeutet. Der Katalog zählt als **eine** Einstellung.

```json
{"key": "queries", "type": "items", "label": "Readings",
 "catalog": [
   {"id": "alpha", "label": "Alpha", "group": "First", "help": "What it is.", "default": true, "interface": "speed_kmh",
    "fields": [{"key": "address", "type": "text", "label": "Address", "required": true, "max_length": 40},
               {"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 100, "step": 0.1, "default": 1}],
    "l10n": {"de": {"label": "Eins", "group": "Erste", "help": "Was es ist."}}},
   {"id": "beta", "label": "Beta", "group": "Second", "fields": [{"key": "mode", "type": "select", "label": "Mode", "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}]}],
 "custom": {"label": "Own rows", "max_rows": 10, "fields": [{"key": "address", "type": "text", "label": "Address", "required": true}]}}
```

- **Eine Zeile** (`catalog`, so viele wie gebraucht): `id` (`a-z`, Ziffern, `_`, beginnt mit einem Buchstaben, höchstens 32 Zeichen, jede nur einmal), `label` (60 Zeichen), `group` (40; Zeilen mit derselben Gruppe stehen unter einer Überschrift zusammen), `help` (200; wird nur gezeigt, solange die Zeile auf Ja steht), `fields` (höchstens 12, zusammen mit den gemeinsamen), `l10n` (`label`, `help`, `group`) und optional:
    - `values` - `{"<Feld-key>": <default>}`: die Vorgaben dieser Zeile für ihre Felder, auch für die gemeinsamen (unten); ein Wert, der nicht zum Feld passt (zu lang, keine Zahl, keine Auswahl), wird übergangen, das Feld behält seinen eigenen Vorgabewert.
    - `default: true` - die Zeile ist **beim Start einer NEUEN Installation an**; spätere Änderungen sind die der Person, ein Update schaltet nie eine Zeile ein oder aus. (Eine Ausnahme, einmalig, mit der Version vom 12.12.2026: Bei einem Plugin, das VOR diesem Stand installiert war, gingen die Zeilen mit `default: true`, die noch niemand entschieden hatte, an; Entschiedenes blieb.) Eine Zeile, deren Schnittstelle ein anderes Plugin des Autos hält, ist nicht an.
    - `interface` - ein Feld der [Plugin-API](api.de.md) (nicht `measured_at`): **Ja nimmt es für dieses Plugin an diesem Auto, Nein gibt es zurück** (wie das Menü der Schnittstellen weiter unten, `claims.py`). Solange ein anderes Plugin des Autos es hält, ist die Zeile gesperrt und sagt, wer es hält. Zeilen ohne `interface` sind in Ordnung.
- **Ein Feld einer Zeile**: `key` (`a-z`, Ziffern, `_`, höchstens 24 Zeichen; nicht `on` oder `id`), `type` (`text`, `number`, `select`, `interface` oder `value`), `label` (40), `placeholder`, `unit`, `min` / `max` / `step` (Zahl), `options` (Auswahl, höchstens 16, wie bei einer `select`-Einstellung), `max_length` (Text: 80 vorgegeben, höchstens 200), `width` (`"half"`: zwei solche Felder stehen nebeneinander in einer Zeile - ein kurzes Textfeld bis 16 Zeichen ist von selbst halb breit; optional, ab 2026-12-20), `default` (ein leeres Feld nimmt ihn), `required` (geprüft **nur, solange die Zeile auf Ja steht**), `l10n`. Die Felder erscheinen nur, solange die Zeile auf Ja steht.
    - **`interface` in einer Zeile des Katalogs** - die Person wählt, welches Feld der [Plugin-API](api.de.md) diese Zeile füllt, wie in einer eigenen Zeile (unten); Ja belegt die Wahl für dieses Plugin an diesem Auto. Das Feld darf einen **Wunsch** tragen: `default` am Feld oder je Zeile über `values` (ein gemeinsames Feld, `"values": {"target": "odometer_km"}`). Der Wunsch ist vorausgewählt, **solange das Feld frei ist** (auch bei einer Zeile, die schon an war und noch nichts gewählt hat - belegt wird mit dem nächsten Speichern); belegt ihn ein anderes Plugin oder wünscht ihn eine Zeile darüber, beginnt die Zeile mit *Getrennt*. Wer *Getrennt* wählt, behält es. Nicht `measured_at`; eine App, die den Wunsch nicht kennt, übergeht ihn.
    - **`value` - eine Zeile zum Lesen, keine Eingabe.** `label` (darf leer sein) und ein Text: der feste `default` (200 Zeichen, `l10n` darf `label` und `default` übersetzen), bis der Dienst für diese Zeile seinen eigenen schreibt, `<Einstellung>.<Zeilen-id>.<Feld>` über `PUT plugin-settings` (unten). Die Zeile steht dort, wo das Feld in der Liste `fields` steht, kann also unter den Eingaben sitzen - zum Beispiel *Heute: aus dem Auto* und darunter *Zuletzt empfangen: 12,5 V*. Speichert man die Seite, bleibt, was der Dienst geschrieben hat; eine Zeile auf Nein zeigt keine Zeile und trägt keine.
- **`fields` an der Einstellung selbst** (optional): Felder, die JEDE Zeile des Katalogs hat, einmal beschrieben - sie stehen vor den eigenen `fields` der Zeile; gemeinsame und eigene zusammen höchstens 12 je Zeile (bis 2026-12-20: 10) (ein doppelter Key zählt einmal, der gemeinsame gewinnt). Das erspart, in einem großen Katalog dieselben Felder in jeder Zeile zu wiederholen (ein Paket darf bis zu 90 000 Bytes groß sein).
- **`custom`** (optional): die Person darf eigene Zeilen hinzufügen - `label`, `max_rows` (freiwillig; ohne Angabe so viele wie gebraucht) und `fields` (Felder derselben Art). Eine eigene Zeile hat einen eigenen Namen (`a-z`, Ziffern und `_`, jeder nur einmal; die App macht aus dem Getippten so einen Namen: Großbuchstaben werden klein, Umlaute ausgeschrieben, jedes andere Zeichen wird `_`; ein schon gültiger Name bleibt wie getippt). Der Name selbst bleibt wie getippt als `label` der Zeile erhalten (wenn er von der ID abweicht); die ID wird beim ersten Speichern festgelegt und bleibt, wenn der Name später geändert wird. Mit `"name": false` in `custom` benennt die Person sie nicht: die Seite zeigt kein Namensfeld, und die App gibt jeder neuen eigenen Zeile selbst die id `row_1`, `row_2`, ... (die nächste Zahl über der höchsten in Gebrauch; eine Zeile behält ihre id). **Jeder eigene Kanal braucht einen Namen:** Wo man eine Zeile benennen kann (Namensfeld oder dein Textfeld `label`), wird eine Zeile ohne offiziellen Kanal nur mit Namen gespeichert. Mit `"name": false` und ohne Textfeld `label` gibt es keinen Platz dafür; solche Zeilen werden unter ihrer id gespeichert (`row_1`) - `tools/check_plugin.py` meldet das: ergänze das Feld. In `custom` ist ein Textfeld mit dem key `label` der Name der Zeile: es steht in der Kopfzeile, hinter einem Symbol, das dem gewählten Kanal folgt. Ein Textfeld einer Zeile mit `"hex": true` hat einen kleinen Umrechner Dezimal / Hex. Ein Feld einer Zeile kann `help` mitbringen (übersetzbar): es öffnet sich hinter einem `?`. Ein Textfeld darf `search` haben: bis zu 200 bekannte Werte `{value, label, hint?, l10n?}`; ein Knopf im Feld öffnet ein Fenster mit Suchzeile, ein Tipp schreibt den Wert ins Feld (selbst tippen geht weiter).
    - Ein Feld einer eigenen Zeile darf den `type` `interface` haben: die Person wählt, welches Feld der [Plugin-API](api.de.md) diese Zeile füllt. Die App listet alle; eines, das ein anderes Plugin des Autos belegt, ist ausgegraut und nennt den Besitzer, die leere Wahl (*Getrennt*) belegt nichts, jede andere (*Verbunden*) belegt es für dieses Plugin an diesem Auto und wird als Name des Feldes gespeichert (zum Beispiel `range_km`). Daneben passt ein `number`-Feld (`factor`, `offset`), wenn ein Wert umgerechnet werden muss: der Dienst rechnet, die App speichert nur.
    - **`once`** (freiwillig, an einem `text`-, `number`- oder `select`-Feld einer Zeile; ab 0.9.8): einmal geschrieben, dann fest - sobald ein Wert gespeichert ist, zeigt die Seite ihn nur noch an, und ein späteres Speichern behält ihn, egal was es schickt. Eine abgeschaltete oder entfernte Zeile fängt von vorn an, und wenn ein Update des Pakets den gespeicherten Wert nicht mehr zulässt (eine Auswahl gestrichen, ein Bereich enger), lässt er sich neu setzen. Nicht an Feldern einer Überschrift. Für einen Namen, den man nachträglich nicht ändern soll: `"once": true` am Textfeld `label`. Eine ältere App übergeht den Schlüssel.
    - **Ein Kanal, eine Zeile:** Ein Kanal, der in einer Zeilenliste eines Plugins gewählt ist, steht in seinen anderen Listen als besetzt und lässt sich dort kein zweites Mal wählen. Was schon so gespeichert war, bleibt. Ein Kanal, den ein **anderes** Plugin in letzter Zeit (30 Tage) gesendet hat, sagt das daneben (*Füllt auch ...*) und bleibt wählbar.
    - **`headers`** (optional, neben `custom`; Fähigkeit `items-headers`): ein zweiter Knopf, der eine **Überschrift** zwischen die eigenen Zeilen setzt - `label` (Text des Knopfs), `fields` (nur Textfelder; ohne sie ein Feld `title`). Eine Überschrift steht wie eine eigene Zeile in `_custom`, aber mit `"kind": "header"` und einer Id, die die App vergibt (`head_1`, `head_2`, ...): `{"id": "head_1", "kind": "header", "title": "Motor"}`. Ein Dienst überspringt die Einträge mit `kind == "header"` (sie sind keine Zeilen). Zeilen und Überschriften zählen **zusammen** gegen `max_rows` (ab Car Assistant 0.9.2 ohne Obergrenze; ältere Apps schneiden bei 60 ab und zählen eine größere Zahl als 20 - ein Paket, das mehr braucht, nennt `min_app` `0.9.2`). Mit `"sortable": true` hat jeder eigene Eintrag einen Griff; die Reihenfolge von `_custom` ist die Reihenfolge der Person (der Katalog behält `_order`). Mit `headers` stehen die zwei Knöpfe nebeneinander (auf dem Handy zweispaltig).
    - **`include`** (optional, neben `custom`; Fähigkeit `items-include`; ab 0.9.8): `"include": "<Schlüssel einer anderen items-Einstellung>"` zeichnet die Zeilen dieser anderen Einstellung **in dieser Liste**, damit die Person sie zwischen eigene Zeilen und Überschriften ziehen kann. Sie behalten Schalter und Felder, tragen ein kleines Schloss und lassen sich nicht entfernen. **Für den Dienst ändert sich nichts:** beide Einstellungen werden unter ihrem eigenen Schlüssel in ihrer eigenen Form gespeichert; nur `_order` der einschließenden Einstellung merkt sich, wohin die Person die Zeilen gezogen hat - die IDs der eigenen Einträge und, als `@<Zeilen-ID>`, die Zeilen der anderen (`["head_1", "my_row", "@alpha"]`). Es bleibt `[]`, solange nichts verschoben ist; ein Dienst, der nur Zeilen und `_custom` liest, muss nichts ändern. Der Schlüssel wirkt, wenn die einschließende Einstellung `custom` und `"sortable": true` und keinen `catalog` hat, die andere einen `catalog` ohne `group` und weder `custom` noch `sortable`, beide auf demselben Reiter stehen und keine von beiden (auch keine Überschrift darüber) `show_if` hat; sonst werden die zwei Listen einzeln gezeichnet, wie bei einer älteren App. Die eingeschlossene Einstellung hat keinen eigenen Platz auf der Seite: eine `section` oder `group`, die nur sie enthielt, entfällt - gib der Überschrift über der einschließenden Liste also einen Titel, der zu beiden passt. Ein Schritt der Einrichtung, der nur eine der beiden zeigt, zeichnet sie allein.
- **Was gespeichert wird und was ein Dienst bekommt** ist EINE Einstellung, ein Objekt (`settings.json` und `GET /api/v1/vehicles/{id}/plugin-settings`): eine Zeile auf Nein trägt nur `{"on": false}`, eine nie entschiedene Zeile fehlt, eigene Zeilen stehen in `_custom`, Zahlen sind Zahlen:

```json
{"alpha": {"on": true, "address": "22F40D", "factor": 1.5}, "beta": {"on": false}, "_custom": [{"id": "my_row", "address": "ABC"}]}
```

- Das Speichern wird abgelehnt (die zu ändernden Felder sind markiert), wenn einer Zeile auf **Ja** ein Pflichtfeld fehlt, eine Zahl außerhalb von `min` / `max` liegt oder eine Auswahl nicht existiert; Zeilen auf Nein werden nie geprüft.
- Eine ältere Car Assistant, die den Typ nicht kennt, zeichnet ein einfaches Textfeld: gib dem Paket ein `min_app` (siehe *Das Paket*) - und eines, das nicht älter ist als das erste Release mit `value`-Zeilen und `custom.name: false`, wenn du sie nutzt (das Änderungsprotokoll nennt es). `tools/check_plugin.py` sagt, was vom Katalog verworfen wurde.

## Anbindungsdatei

Auf der Einstellungsseite eines Plugins mit Anbindungsdatei gibt es zwei Wege zur Datei: **Neues Token** (erzeugt ein neues Token und gibt die Datei) und **Ich habe das Token schon** (trage das früher erhaltene Token ein; die App vergleicht es mit dem gespeicherten Fingerabdruck und gibt bei Übereinstimmung die Datei noch einmal mit diesem Token aus - kein neues Token, das Gerät läuft weiter). Das Token wird nie protokolliert; nur ein Administrator darf das, und fünf falsche Versuche in 15 Minuten stoppen weiteres Raten.

Ein Gerät im Auto braucht oft eine kleine Datei mit Adresse, Fahrzeug und Token. Die Beschreibung kann sie festlegen, und Car Assistant bietet sie **beim Anzeigen des Tokens** zum Download an (Einrichten oder *Neues Token*), und später wieder, weil die App das Token verschlüsselt behält (bei einem älteren, nicht behaltenen Token trägst du es ein: *Ich habe das Token schon*):

```json
"connection_file": { "name": "link.cfg", "template": "server={server}\nvehicle={vehicle}\ntoken={token}\ninterval={interval}\n" }
```
`{token}`, `{vehicle}` (die Kennung aus `/api/v1/vehicles/<id>`), `{url}` (die externe Adresse, falls gesetzt) und jede Einstellung des Plugins mit ihrem `key`. Eine Zeile mit leerem Wert entfällt, eine optionale Einstellung schreibt also nie `key=`. Trage vorher die Einstellungen ein: sie kommen in die Datei. Der Dateiname darf Buchstaben, Ziffern, `.`, `_`, `-` enthalten; die Vorlage höchstens 2000 Zeichen. Nichts wird ausgeführt oder gespeichert.

`{vin}` ist die FIN, die in den Fahrzeugdaten des Autos eingetragen ist (eine Einstellung gleichen Namens verliert dagegen); eine Zeile ohne Wert entfällt. Ein **Dienst** findet dieselben zwei Werte in `settings.json` als feste Schlüssel: `external_url` (die externe Adresse oder `""`) und `vehicle_vin` (oder `""`), gelesen beim Start des Dienstes - das Plugin muss sie also nie mehr abfragen.

### Das Token merken

Immer an: Das Token jedes Plugins wird zusätzlich **verschlüsselt** behalten (der Schlüssel liegt in `secret.key` im Datenordner; ein Plugin mit Dienst bekommt seine Kopie beim nächsten Start), und die Einrichtung bietet *Gespeichertes Token verwenden* an, statt noch einmal zu fragen. Es wird nur einem Administrator gezeigt - in dieser Einrichtung und im Reiter *Allgemein* der Einstellungsseite -, nie in einem Protokoll. Eine Sicherung enthält das gemerkte Token nur, wenn sie mit einer Passphrase gemacht wurde ([Sicherungen](backup.de.md)); dann funktioniert es nach einer Wiederherstellung auf einem anderen System.

### Einrichtungsanleitung (`setup`)

**Ihr Name (optional):** `"setup": {"title": "Am Auto installieren & deinstallieren", "l10n": {"en": {"title": "Install & uninstall on the car"}}}` benennt die Anleitung für ihren Knopf auf der Kachel, die Karte auf der Einstellungsseite und die Überschrift der Anleitung. Ohne `title` bleibt das Wort der App: *Einrichten* an allen drei Stellen (dasselbe Wort auf dem Knopf, der Karte und der Überschrift) - das ist auch die Empfehlung: `"title": "Set up"` und `l10n.de.title` *Einrichten*. Höchstens 60 Zeichen.



Ein Plugin mit Anbindungsdatei kann eine Anleitung mitbringen, die Car Assistant in **drei festen Schritten** zeigt (auf der Karte unter *Mehr*: *Einrichten*; sie lässt sich jederzeit erneut durchgehen):

```json
"setup": {
  "requires": ["external_https", "vehicle_vin"],
  "steps": [
    {"id": "token", "text": "Kurzer Text über dem Token."},
    {"id": "files", "bundles": ["install.zip", "uninstall.zip"], "text": "1. Karte einlegen ...\n2. ZIP in den Hauptordner entpacken\n3. Datei in [den Ordner](https://example.com/notes) legen",
     "l10n": {"de": {"text": "1. Karte einlegen ...\n2. ZIP in den Hauptordner entpacken"}}}
  ]
}
```

**Einstellungen der Anleitung auswählen (optional).** Ein Schritt darf die Einstellungen nennen, die er zeigt: `{"id": "token", "settings": ["server", "interval"]}`. Sobald **irgendein** Schritt Einstellungen nennt, zeigt die Anleitung **nur** diese (in der Reihenfolge von `settings`; `advanced` bleiben eingeklappt), und alle anderen Einstellungen behalten bei *Weiter* ihren gespeicherten oder Vorgabewert – ein Schalter, der nicht in der Seite steht, wird nicht ausgeschaltet. Die übrigen Einstellungen bleiben auf der normalen Einstellungsseite. Unbekannte Schlüssel werden ignoriert. Ohne `settings` in einem Schritt ändert sich nichts: die Anleitung zeigt alle Einstellungen wie bisher.

1. **Prüfen.** Die Anleitung zeigt die externe Adresse (unter *Einstellungen -> System* gespeichert, `https://`) und die FIN (in den Fahrzeugdaten eingetragen) nur lesend, mit Link dorthin, wo man sie setzt. *Weiter* bleibt gesperrt, bis alles aus `requires` (`external_https`, `vehicle_vin`) da ist.
2. **Token und Einstellungen.** Das Token: *Neues Token erstellen* oder - wenn die App noch keins hat - *Vorhandenes Token eintragen* (ein Token, das schon in der Datei auf dem Gerät steht: Es muss wie ein Token von Car Assistant aussehen, darf nirgends sonst verwendet werden und wird nur als Fingerabdruck gespeichert); wenn eins existiert, die Kennung des gespeicherten Tokens und *Vorhandenes Token weiter verwenden* (eintragen; es wird mit dem gespeicherten Fingerabdruck verglichen und nie gespeichert). Darunter die Einstellungen des Plugins; solche mit `"advanced": true` stehen zugeklappt unter *Erweiterte Einstellungen*. *Weiter* speichert die Einstellungen.
3. **Dateien und Anleitung.** Die Anbindungsdatei (Name aus `connection_file`) für das Token aus Schritt 2 - bei einem früher erstellten Token fragt die Anleitung es noch einmal ab - und die `bundles`, die im Schritt `files` genannt sind (solange das Paket freigegeben ist), dann die Anleitung (`text` des Schritts `files`). *Beenden* schließt ab.

Ein Schritt bringt einen optionalen `text` mit (bis 3000 Zeichen; die Schritte `check`, `token` und `files` kennt die Anleitung) und `l10n` je Schritt (`title`, `text`). Der Text ist einfacher Text mit `1. `- / `- `-Listen, `**fett**` und `[Beschriftung](https://...)`-Links (nur https); alles andere erscheint, wie getippt. Die `note` eines Bundles sagt, was es tut (zum Beispiel dass es zuerst den alten Stand sichert).

**Einsteigerfreundliche Schritte 2 und 3.** Schritt 2 zeigt drei Boxen mit Auswahl oben (genau eine ist gewählt): *Gespeichertes Token verwenden* (nur wenn die App eine entschlüsselbare gespeicherte Kopie hat; vorgewählt), *Neues Token erstellen* (links; das alte wird ungültig; bei vorhandenem Token fragt *Weiter* noch einmal nach) und *Vorhandenes Token weiter verwenden* (rechts; das Token aus der Datei im Gerät eintragen – Car Assistant muss es vorher nicht kennen, nur sein Fingerabdruck wird behalten). *Weiter* führt die Auswahl aus und geht zu Schritt 3. Mit `"settings": []` am Schritt entfällt der Einstellungsblock (Überschrift und Hinweis) ganz. Schritt 3 zeigt die `bundles` des Plugins als gleich große Boxen (Name, `note`, Größe, ein Download-Knopf); der einzelne Download der Anbindungsdatei erscheint nur, wenn das Plugin **kein** Paket mit `connection_file_to` hat, denn die Datei steckt schon im Paket.

### Freiraum für das Plugin: eigene Schritte, Einstellungen und Werte
Alles Folgende ist **optional** und nur eine Ergänzung; die Sicherheit bleibt bei der App (Prüfung von Adresse und VIN, Token, Anbindungsdatei, Pakete, Freigabe durch den Administrator).

- **Schritte mit einer Seite.** Ein Schritt von `setup.steps` darf `"page": "<id einer Frame-Seite des Pakets>"` tragen (dazu `title`, `text`): nach den drei festen Schritten zeigt die Anleitung ihn als weiteren Schritt mit einem Knopf, der diese Seite des eigenen Dienstes öffnet, und *Weiter* / *Zurück* darum. Nur eine `kind: "frame"`-Seite desselben Pakets kann genannt werden (dieselben Absicherungen wie bei jeder Frame-Seite); eine unbekannte id wird verworfen.
- **Ein Ausgabefeld** (ab Car Assistant 0.9.2). `{"type": "textarea", "readonly": true, "rows": 18, "max_length": 60000, "key": "..."}` ist ein Kasten mit Text in gleich breiter Schrift, der in sich scrollt (rows 2 bis 30, bis 60.000 Zeichen). Nur der Dienst schreibt hinein (`PUT …/plugin-settings`, wie bei `value`); Speichern des Formulars ändert es nie. Mit einem `section` davor auf einem Reiter mit `"cards": true` bekommt es ein eigenes Fenster. Ältere Versionen zeigen ein gewöhnliches Textfeld mit 1.000 Zeichen, also `min_app` setzen.
- **Eigene Einstellungsseite.** `"settings_page": "<id einer Frame-Seite>"` benennt eine Seite des Dienstes als Einstellungsseite des Plugins: die Einstellungsseite des Plugins bekommt einen Hauptknopf dorthin. Die Feldliste bleibt als Rückfall.
- **Feldtyp `value`.** `{"key": "status", "label": "Status", "type": "value"}` zeigt einen Wert, den der Mensch nicht ändert, sondern nur der Dienst des Plugins setzt (zum Beispiel *Betrieb läuft bis 14:20*). Zwei optionale Darstellungen: `"format": "datetime"` (oder `"date"`) schreibt eine Zeit, die der Dienst als ISO-Text gespeichert hat (`2026-11-22T10:20:00+00:00`, UTC wenn keine Zone dabei ist), in der Zeitzone und Schreibweise des Systems; `"state": {"ok": ["connected"], "warn": ["waiting"], "bad": ["error", "lost"]}` setzt vor genau diese Texte einen grünen, gelben oder roten Punkt (bis zu 8 je Stufe; der Text sagt weiterhin dasselbe). **Auf der Einstellungsseite** stehen die Statuszeilen, die aufeinander folgen (keine andere Einstellung und keine Überschrift dazwischen), zusammen in EINER Liste - der Name links, der Wert rechts; zwei Spalten, wo Platz ist, auf einem Handy untereinander. Ein `help`-Text ist eingeklappt: Ein Tipp auf die Zeile öffnet ihn (eine Statuszeile trägt kein Info-Symbol), damit ein Reiter mit vielen Zeilen ruhig bleibt.
- **Der Dienst ändert seine eigenen Einstellungen.** Eine Einstellung mit `"service_writable": true` (nicht bei Listen und Mehrfachauswahl) und jedes `value`-Feld darf der Dienst selbst ändern:
    - `GET /api/v1/vehicles/<id>/plugin-settings` mit dem Token des Plugins -> `{"ok": true, "settings": {...typisiert...}, "writable": [...]}`. Ein Passwort ist nie lesbar (`"***"`, wenn gesetzt).
    - `PUT /api/v1/vehicles/<id>/plugin-settings` mit `{"values": {"mode": "eco", "interval": 30, "status": "Betrieb läuft bis 14:20"}}` -> `{"ok": true, "changed": [...]}`. Nur schreibbare Schlüssel (sonst `403 not_writable`), geprüft wie das Formular (`422 invalid_value` mit den falschen Schlüsseln - dann wird nichts gespeichert; Zahlen werden in ihre Grenzen gesetzt), höchstens 30 Aufrufe pro Minute (`429`).
    - **Eine Zeile einer `items`-Einstellung** wird als `<Einstellung>.<Zeilen-id>.<Feld>` geschrieben, zum Beispiel `{"values": {"queries.alpha.last": "12,5 V"}}` (ein Text oder eine Zahl, 200 Zeichen; leer oder `null` bringt den festen Text zurück). Eigene Zeilen werden mit ihrer id geschrieben (`queries.row_1.last`). Eine Zeile auf Nein oder eine eigene Zeile, die die Person inzwischen entfernt hat, wird übergangen und steht nicht in `changed` (eine Anfrage darf also viele Zeilen tragen); eine Katalogzeile ohne so eine Zeile oder ein Feld, das kein `value` ist, ergibt `403 not_writable`. `GET plugin-settings` nennt die konkreten Schlüssel in `writable`.
    - **Die Liste der schreibbaren Schlüssel gehört zu dem, was der Administrator beim Installieren freigegeben hat:** ein Update behält diese Freigabe. Eine Änderung steht im Protokoll des Plugins (die Namen der Schlüssel, nie die Werte).
- `GET /api/v1` nennt `features` (`measured_at`, `plugin-settings`), damit ein Plugin vor der Nutzung prüfen kann.

### Der Einrichten-Ablauf (`setup.flow`)
Die drei festen Schritte oben passen zu einem Plugin mit Token und Verbindungsdatei. Ein Plugin, das sich **irgendwo anmelden, Angaben erfragen, prüfen und am Ende etwas herausgeben** muss (zum Beispiel eine ZIP-Datei), braucht mehr Freiheit - und bekommt sie mit einem **Ablauf** (`flow`): *Du* bestimmst die Schritte, ihre Reihenfolge und ihre Texte. Ein Paket ohne `flow` behält die drei festen Schritte genau wie bisher; mit einem `flow` tritt der Ablauf an ihre Stelle (`steps` darf für ältere Apps stehen bleiben).

```json
"setup": { "title": "Konto verbinden", "flow": [
  { "id": "intro",  "type": "text", "title": "Willkommen", "text": "Melde dich mit dem Konto an, das du in der Auto-App nutzt." },
  { "id": "login",  "type": "check", "action": "/priv/login", "settings": ["user", "password"], "label": "Anmeldung prüfen",
    "l10n": { "en": { "label": "Check the login" } } },
  { "id": "needs",  "type": "requirements", "requires": ["external_https"], "filled": ["user"] },
  { "id": "pack",   "type": "download", "action": "/priv/zip", "label": "Installations-ZIP erstellen" },
  { "id": "docs",   "type": "page", "page": "docs" }
] }
```
Jeder Schritt hat `id` (`a-z0-9_`), `type`, `title` (80 Zeichen; ohne ihn nennt die App den Typ), `text` (3000; Absätze, Listen, `**fett**`, https-Links) und `l10n` (`title`, `text`, `label` je Sprache); bis zu **12 Schritte**. Die Seite zeigt nummerierte Schritte mit *Zurück* und *Weiter*; der letzte Schritt endet mit *Beenden*, und das Plugin gilt dann als **eingerichtet** (der Knopf *Einrichten* seiner Kachel verschwindet). Ein Schritt, der nicht zu seinem Typ passt, wird beim Lesen des Pakets verworfen.

| `type` | Was die Person sieht / was passiert | Felder |
|---|---|---|
| `text` | nur der Text | - |
| `requirements` | eine Liste dessen, was da sein muss; **nichts hinter diesem Schritt öffnet sich, bis alles erfüllt ist** | `requires` (`external_https`, `vehicle_vin`: von der App geprüft), `filled` (Einstellungen, die einen Wert brauchen) |
| `form` | die aufgeführten Einstellungen als Felder (Benutzername und Kennwort sind einfach Einstellungen vom Typ `text` / `password`); *Weiter* speichert sie | `settings` |
| `check` | die Felder (optional), dann der Hauptknopf: **die App fragt den Dienst des Plugins**, sie zu prüfen | `action`, `settings`, `label`, `inputs` |
| `token` | *Neues Token erstellen* (das alte wird ungültig) - das Token ist **eine Möglichkeit, kein Muss** | - |
| `files` | die `bundles` des Plugins und seine Verbindungsdatei, wie Schritt 3 der festen Anleitung | `bundles`, `connection_file` |
| `page` | ein Knopf, der eine `kind: "frame"`-Seite des Plugins öffnet (frei gestaltet: Dokumentation, ein eigener Assistent ...) | `page` |
| `oauth` | **mit einem Konto anmelden** bei einem Anbieter (OAuth 2.0): die App macht den ganzen Ablauf und verwahrt die Tokens | `oauth`, `label` |
| `download` | der Hauptknopf: **der Dienst erstellt eine Datei** (eine ZIP, genau für die Eingaben dieser Person) und die Person lädt sie herunter | `action`, `settings`, `label` |

**`check`** - `POST <action>` (eine Route des eigenen Dienstes des Plugins, die **nicht** öffentlich ist, dieselbe Regel wie bei `capabilities`) mit `{"vehicle": 3, "step": "login", "language": "de", "values": {"user": "max", "password": "..."}, "settings": {...alle Einstellungen, mit dem gerade Getippten...}}` und den Identitäts-Headern. Der Dienst antwortet innerhalb von 10 Sekunden: **2xx** (oder `{"ok": true}`) = in Ordnung, alles andere oder `{"ok": false, "message": "Kennwort falsch."}` = die Person bleibt auf dem Schritt und liest `message` (höchstens 200 Zeichen). **Wenn die Prüfung scheitert, wird nichts von dem gespeichert, was die Person getippt hat.** Bei Erfolg werden die getippten Einstellungen gespeichert (Kennwörter versiegelt), und die Antwort darf `"settings": {"status": "Verbunden", "token": "..."}` tragen: Die Schlüssel, die der Dienst selbst schreiben darf (`service_writable` / `value`, siehe oben), werden gespeichert - ein abgelehnter Schlüssel zählt als gescheiterte Prüfung. Die `message` eines Erfolgs steht auf dem nächsten Schritt ("Angemeldet als Max.").

**`oauth` - mit einem Konto anmelden.** Für Anbieter, die mit OAuth 2.0 anmelden (Authorization Code, mit PKCE): Die Person meldet sich auf der Seite des Anbieters an, **Car Assistant macht alles andere** - es verwahrt die Tokens (versiegelt auf dem Server), tauscht den Code, erneuert das Zugriffstoken, bevor es endet, und gibt deinem Dienst das aktuelle. Dein Dienst sieht nie ein Passwort, einen Code oder ein Refresh-Token.
```json
{ "id": "connect", "type": "oauth", "title": "Mit deinem Konto anmelden", "label": "Bei Example anmelden",
  "oauth": {
    "authorize_url": "https://login.example.com/oauth/authorize",
    "token_url": "https://login.example.com/oauth/token",
    "scopes": ["offline_access", "vehicle:read"],
    "client_id_setting": "client_id", "client_secret_setting": "client_secret",
    "redirect": "paste", "redirect_uri": "https://localhost/callback" } }
```
| Schlüssel in `oauth` | Bedeutung |
|---|---|
| `authorize_url`, `token_url` | die Adressen des Anbieters: **https**, ein Hostname (keine IP-Nummer, kein `localhost`, keine Anmeldung in der Adresse), höchstens 300 Zeichen. Die App spricht selbst mit `token_url` - und mit nichts sonst |
| `client_id` **oder** `client_id_setting` | die Kennung der App beim Anbieter: fest, oder der Schlüssel einer `text`-Einstellung, die die Person ausfüllt (die Leute registrieren ihre eigene App beim Anbieter) |
| `client_secret_setting` | freiwillig: der Schlüssel einer `password`-Einstellung mit dem Client-Geheimnis |
| `client_auth` | `post` (Standard: im Body) oder `basic` (HTTP Basic) |
| `scopes` | bis zu 20 Scope-Wörter |
| `pkce` | `true` (Standard): die Anfrage trägt eine PKCE-Prüfsumme (S256) |
| `grant` | `code` (Standard: der Browser kommt zurück) oder `device` (die Person tippt beim Anbieter einen Code: `device_url` statt `authorize_url`) |
| `redirect` | `paste` (Standard) oder `app` - wie der Browser zurückkommt, siehe unten |
| `redirect_uri` | bei `paste`: die Adresse, auf die der Anbieter die Person schickt (beim Anbieter eingetragen); https oder auf `localhost` |
| `extra` | bis zu 5 weitere Parameter für die Anmelde-Adresse (`{"audience": "car"}`); was die App selbst setzt, lässt sich nicht überschreiben |

Was die Person tut: *Bei Example anmelden* beginnt die Anmeldung; die Seite zeigt dann einen Link, der die Anmeldung des Anbieters **in einem neuen Tab** öffnet (eine Anmeldeseite kann nicht im Rahmen von Home Assistant leben). Mit `redirect: "paste"` landet der Browser auf `redirect_uri` (meist eine Fehlerseite): Die Person kopiert die **ganze Adresse** aus der Adresszeile und fügt sie ins Feld ein - *Anmeldung abschließen* erledigt den Rest. Mit `redirect: "app"` schickt der Anbieter den Browser auf `<https-Adresse der App>/oauth/callback` (genau das beim Anbieter eintragen; der Schritt zeigt es): Der neue Tab sagt *Angemeldet*, und die erste Seite geht von selbst weiter. Dafür braucht es die https-Adresse unter *Einstellungen → System*; setz einen `requirements`-Schritt mit `external_https` davor. Der Schritt ist **nicht passiert**, solange es keine Anmeldung gibt; eine abgelaufene Anmeldung zeigt *Neu anmelden* auf dem Schritt und auf der Kachel des Plugins.

Was dein Dienst tut:
```python
api = ca.Api()  # die Hilfsbibliothek: docs/examples/sdk
cars = ca.Http().get("https://api.example.com/cars", headers=api.bearer()).json()
```
`GET /api/v1/vehicles/<id>/connection` (``api.connection()`` in der Bibliothek) antwortet `{"ok": true, "access_token": "...", "token_type": "Bearer", "scope": "...", "expires_at": "...", "expires_in": 3412}` - die App erneuert das Token zuerst, wenn es innerhalb einer Minute endet; frag also, wann immer du es brauchst. `?renew=1` sagt, dass der Anbieter das Token abgelehnt hat (höchstens alle 30 Sekunden). Fehler: `404 not_connected` (niemand hat sich angemeldet), `409 login_required` (die Person muss sich neu anmelden - warten, nicht drängeln), `502 provider_unreachable` (später noch einmal), `404 no_step` / `422 no_step` (das Plugin hat keinen solchen Schritt; `?step=<id>` nennt einen, wenn es mehrere gibt).

**Ein Anbieter ohne Adresse zum Zurückkommen: `"grant": "device"`.** Manche Anbieter (Fernseher, Autos, Kommandozeilen-Werkzeuge) melden mit einem **Code an, den die Person beim Anbieter auf einem anderen Bildschirm tippt** (RFC 8628, "Device Code"). Gib `device_url` und `token_url` statt `authorize_url` an; `redirect` und `redirect_uri` sind nicht nötig, und es geht hinter Home Assistant ohne https-Adresse. Die Seite zeigt den Code und einen Link zur Seite des Anbieters (die, die der Anbieter nennt, nur schlichtes https); sie fragt den Anbieter **einmal**, wenn sie geladen wird und die Pause des Anbieters vorbei ist (`interval`, nach `slow_down` länger) und geht von selbst weiter, wenn der Code getippt wurde. Sagt die Person nein oder läuft der Code ab (der Anbieter sagt, wie lange er zählt, höchstens 30 Minuten), ist die Anmeldung zu Ende, und der Schritt bietet eine neue an. Nach der Anmeldung ist alles wie bei der anderen Art: Die App verwahrt und erneuert die Tokens, und das Plugin fragt sie ab.

**Mehrere Autos, ein Konto.** Autos desselben Kontos brauchen eine Anmeldung, nicht jedes eine: Auf dem Schritt des zweiten Autos bietet die Seite *Anmeldung von <erstes Auto> nutzen* an - nur eine Anmeldung desselben Plugins, desselben Schritts und derselben App beim Anbieter (dieselbe Client-ID und Token-Adresse), und nur eine, die noch gilt. Beide Installationen nutzen dann EINE Verbindung: Die Tokens werden einmal erneuert, eine abgelaufene Anmeldung zeigt sich bei beiden. Einstellungen, Daten und das Plugin-Token bleiben je Auto. *Gemeinsame Anmeldung nicht mehr nutzen* lässt sie los (das andere Auto behält sie). Eine Sicherung bringt eine gemeinsame Anmeldung als getrennte Anmeldungen zurück.

So bleibt es sicher: Die Anmeldeanfrage trägt einen zufälligen `state`, der zehn Minuten und nur einmal gilt und zu einer Installation und einem Schritt gehört - die Seite unter `/oauth/callback` und die eingefügte Adresse brauchen ihn; der PKCE-Verifier liegt versiegelt dabei; die Token-Anfrage geht nur an `token_url`, nur über https, nur an eine öffentliche Adresse, folgt nie einer Weiterleitung, nimmt höchstens 64 kB und 15 Sekunden; Tokens liegen versiegelt auf dem Server, stehen in keinem Protokoll und in keiner Sicherung ohne Passphrase (mit einer reisen sie im versiegelten Block, siehe [backup.de.md](backup.de.md)), und das Refresh-Token verlässt die App nie. **Ein Paket zu installieren, das sich anmeldet, heißt, ihm diese Anmeldung anzuvertrauen:** der Schritt und die Seite des Pakets nennen die beiden Hosts - den, bei dem sich die Person anmeldet, und den, mit dem die Tokens getauscht werden.

**Einmalige Eingaben und Rückfragen (`inputs`, `ask`).** Manche Anmeldungen brauchen etwas, das keine Einstellung ist: einen Code aus einer SMS, einer E-Mail oder einer Authenticator-App. Ein `check`-Schritt darf `inputs` nennen - Felder nur für DIESE Prüfung:
```json
{ "id": "login", "type": "check", "action": "/priv/login", "settings": ["user", "password"],
  "inputs": [ { "key": "code", "label": "Code aus der SMS", "type": "text", "required": true, "ask": true } ] }
```
Eine Eingabe hat einen Typ wie eine Einstellung (`text`, `password`, `number`, `email`, `url`; `label`, `help`, `placeholder`, `required`, `l10n`; bis zu 6 je Schritt; ihr Schlüssel ist nie der Schlüssel einer Einstellung) und geht **in `values` der Prüfung** an den Dienst - und **sonst nirgends hin**: Sie wird nie gespeichert, nie in `settings.json` geschrieben, steht in keiner Sicherung und keinem Protokoll und fehlt in den `settings` der Anfrage. Mit `"ask": true` ist das Feld **nicht auf der Seite**, bis der Dienst danach fragt: Er antwortet auf die erste Prüfung mit `{"ok": false, "ask": ["code"], "message": "Ein Code wurde per SMS geschickt."}` - der Schritt kommt zurück (das ist eine Frage, kein Fehler) mit dem Feld `code` und der Meldung, die Person tippt den Code und drückt den Hauptknopf noch einmal. Die zweite Anfrage trägt `user`, `password` und `code`; was der Dienst zwischen den beiden Aufrufen braucht (eine Challenge-Nummer), merkt er sich selbst - dafür ist `State` der [Hilfsbibliothek](start-here.de.md) gemacht. Die auf dem Schritt getippten Passwörter hält die App derweil zehn Minuten **im Arbeitsspeicher**, damit nur der Code getippt werden muss; nichts davon wird aufgeschrieben. `ask` darf nur Eingaben dieses Schritts mit `"ask": true` nennen; alles andere darin wird ignoriert. Falscher Code: `{"ok": false, "message": "Falscher Code."}` antworten - das Feld bleibt.

**`download`** - dieselbe Anfrage; der Dienst antwortet mit der **Datei**: höchstens **8 MB**, 30 Sekunden; `Content-Type` `application/zip`, `application/octet-stream`, `text/plain`, `text/csv` oder `application/json` (alles andere wird als `application/octet-stream` ausgeliefert - nie als Seite), ein Name in `Content-Disposition` (bereinigt auf Buchstaben, Ziffern, `.`, `_`, `-`). Eine Fehlerantwort (`{"ok": false, "message": "..."}`) steht auf dem Schritt. Weil der Dienst die Datei baut, kann sie alles enthalten, was die Person getippt hat - und das Token, das der Dienst selbst hält. Die App speichert nichts davon.

Beide Typen brauchen einen **laufenden, freigegebenen** Dienst; der Schritt sagt es, wenn er es nicht ist. Ein in einem Schritt getipptes Kennwort wird immer nur an den eigenen Dienst des Plugins gesendet (der dieselben Einstellungen ohnehin liest). Das Token eines `token`-Schritts wandert nur innerhalb der Seite von Schritt zu Schritt (nie gespeichert), genau wie in der festen Anleitung.

## Plugins mit Dienst
Manche Plugins brauchen ein eigenes Programm, zum Beispiel um einem Gerät im Auto Seiten oder Daten zu liefern. Sie können es als **Dienst** mitbringen. Er läuft **im Add-on selbst** (nie in einem zweiten Container): Du installierst das Plugin, mehr nicht.

**Das ist fremder Code.** Gib einen Dienst nur aus einer Quelle frei, der du vertraust, und lies vorher, was er tut. Die App schützt dich, so gut sie kann:

- Er muss aus einer **Quelle** kommen, nie aus einer hochgeladenen Datei. Der Index der Quelle nennt die **sha256** der `package.zip`; eine Datei, die nicht passt, wird nicht entpackt.
- Ein Paket ist **lesbar**: nur Textdateien (`.py`, `.json`, `.md`, ...) und einfache Bilder. Keine Binärdateien, kein kompilierter Code, keine Links. Der Ordner liegt offen auf GitHub; die Freigabe-Seite listet jede Datei.
- Nichts läuft, bevor ein **Administrator es freigibt**, auf einer Seite mit Quelle, Prüfsumme, Programm, den nötigen Python-Paketen, den Adressen, auf die er antwortet, und den Einstellungen, die er bekommt. Ein Dienst, den du beim Installieren erlaubt hast, bleibt erlaubt, wenn **du auf *Aktualisieren* drückst**: Die neue Beschreibung wird mit diesem Klick freigegeben (die Seite zeigt sie weiterhin). Nichts wird von allein aktualisiert, und ein Paket, das du nie freigegeben hast, bleibt auch nach einem Update ungeprüft. Nimmst du die Freigabe zurück, stoppt er.
- Er läuft als **eigener Prozess** in **eigener virtueller Umgebung**, als **eigener unprivilegierter Benutzer** (wenn das Add-on als root läuft), mit Grenzen für Speicher (768 MB), offene Dateien und Prozesse. Schreiben darf er nur in seinen Ordner `/data/plugins/<id>/<Auto>/`.
- Seine Umgebung enthält nur das Unten Aufgeführte - **nie** das Home-Assistant-Token (Supervisor) und nie die Datenbank. Die Datenbank und alle anderen Daten der App sind für ihn gesperrt.
- Er erreicht die App nur über die normale [Plugin-API](api.de.md) mit einem eigenen Token.
- Seine Ausgabe wird nur gespeichert, solange **Debug** für dieses Plugin an ist (*Debug-Protokolle schreiben*; die Zeilen stehen auf der Seite *Protokoll* des Plugins).
- Der Schalter auf der Kachel des Plugins startet und stoppt ihn; nach einem Absturz startet er mit wachsender Pause neu (5 s ... 2 min). Beim Entfernen des Plugins wird er gestoppt, sein Datenordner, seine Umgebung und - wenn kein anderes Auto das Paket nutzt - sein Code werden gelöscht.

Die Python-Pakete, die er braucht (`requirements`), werden **einmal beim Freigeben** aus dem Python-Paketindex installiert (das einzige Mal, dass das ins Netz geht; nur fertige Wheels, nichts wird gebaut). Ein Paket darf keine eigenen Wheels oder Binärdateien mitbringen.

### Das Paket
In der Quelle: der **lesbare Ordner** `plugins/<id>/` mit `plugin.json` und den Dienst-Dateien, dazu eine daraus gebaute `package.zip` und die `sha256` dieser Zip in `plugins/index.json`:
```
plugins/echo-service/plugin.json
plugins/echo-service/service/main.py
plugins/echo-service/package.zip      <- gebaut mit tools/build_plugin_package.py
plugins/index.json                    <- {"packages": [{"id": "echo-service", ..., "sha256": "..."}]}
```
`tools/build_plugin_package.py <Quellordner> <id>` baut die Zip jedes Mal gleich und schreibt die Prüfsumme in den Index. Ein lauffähiges Beispiel liegt in [`docs/examples/echo-service/`](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/echo-service).

Die `plugin.json` bekommt ein optionales `service`:
```
"service": {
  "entry": "service/main.py",
  "python": ">=3.9",
  "requirements": ["fastapi", "uvicorn"],
  "routes": [{"prefix": "/svc/", "public": true}],
  "env": {"GREETING": "{greeting}"}
}
```

- `files` - optional, `"read"` = der Dienst darf die Dateien seines Pakets **lesen** (`CA_FILES_DIR`, siehe *Dateien* oben); alles andere weist das Paket ab.
- `token` - optional, `false` = dieser Dienst hat **kein Token** und keine Plugin-API (siehe *Ein Dienst ohne Token* unten); `true` ist der Standard und kann fehlen. Alles außer ja / nein weist das Paket ab.
- `entry` - das Programm (eine `.py`-Datei des Pakets). `python` - die niedrigste Python-Version (`>=3.x`). `requirements` - Namen mit optionalen Versionen, höchstens 30; keine Links, keine Optionen.
- `routes` - Adressen, auf die der Dienst unter **der Adresse dieser App** antwortet (`https://<deine Adresse>/svc/...`). `public: true` = **ohne Anmeldung** erreichbar (das Auto schickt keine); `false` = nur aus Home Assistant. Ein Präfix beginnt und endet mit `/`, darf keine Seite der App überdecken (`/api/`, `/v/`, `/static/`, ...) und sich nicht mit dem Präfix eines anderen Plugins überschneiden. Die Prüfung wird bei jedem Start des Dienstes wiederholt: Eine Seite, die eine spätere Version der App übernimmt, wird nie von einem Dienst überdeckt - die App gewinnt, und die Route wird einfach nicht weitergereicht. Die App reicht die Anfrage **unverändert** weiter (Methode, Query, Header, Körper - auch ein leerer ohne Längenangabe und `multipart/*` - sowie Status und Content-Type der Antwort), nur Cookies und Authorization gehen nie durch. Grenzen: 8 MB Anfrage, 16 MB Antwort, 30 s.
- `routes[].token_header` - optional, nur bei einer Route mit `public: true`: ein Kopfname (`X-Mein-Token`, Buchstaben, Ziffern und `-`; nicht `Authorization`, `Cookie`, `Content-*`, `X-CA-*` und Ähnliches). Die App prüft diesen Kopf dann **vor** dem Dienst gegen das **Token des Plugins** und antwortet bei einem fehlenden oder falschen Wert selbst mit `401` (Vergleich über den Fingerabdruck, in konstanter Zeit; ein Plugin ohne Token lässt nichts durch). Die Prüfung nutzt nur den Fingerabdruck des Tokens; der Dienst bekommt den Kopf unverändert und darf ihn nochmals prüfen. Nur der benannte Kopf zählt (nicht `Authorization`: der kommt nie durch). Die Freigabe-Seite zeigt neben der Route *nur mit dem Token des Plugins im Kopf X-Mein-Token*. Ein Manifest mit einem unbrauchbaren `token_header` (nicht öffentliche Route, verbotener oder falscher Name) wird beim Lesen abgelehnt - eine still weggelassene Härtung würde die Route offen lassen. Ältere Versionen der App ignorieren den Schlüssel, deshalb die eigene Prüfung im Dienst behalten. Gedacht für Anfragen eines Autos, das keine Anmeldung hat und kein `Authorization` senden kann. Ein Plugin darf mehrere öffentliche Routen haben, manche mit und manche ohne `token_header` (zum Beispiel `/webradio/` mit und `/webradio-open/` oder eine Gesundheits-Route ohne); liegen Präfixe ineinander, entscheidet das längste. Die App vermerkt abgewiesene Anfragen im Protokoll des Plugins als eine Warnung pro Minute, mit der Zahl der Abweisungen seit der letzten Zeile (nichts über den Absender, kein Wert); bei eingeschaltetem Debug steht jede auch in der Verkehrsansicht. Eine Pause bei wiederholten Fehlversuchen baut sie nicht ein: das Token hat 256 Bit, Raten ist aussichtslos.
- `downloads` (ein Schlüssel der `plugin.json`, nicht von `service`) - Dateien, die der Dienst anbietet: `[{"label": "Datenpaket", "path": "/svc/pack.zip", "note": "..."}]`, höchstens 10; der Pfad muss unter einer der Adressen liegen. `place` ist `tile` (Standard: ein Knopf auf der Kachel des Plugins unter *Verwaltung*, nur solange das Plugin läuft; besser ein oder zwei - zum Beispiel das Protokoll des Autos) oder `settings` (ein Knopf in der Karte *Dateien fürs Auto* im Reiter *Allgemein* der Einstellungen); auf der Info-Seite gibt es keinen. `icon` (freiwillig, eines der Symbole der App aus [icons.de.md](icons.de.md)) ist das Symbol des Knopfs - auf der Kachel, wo nur Symbole stehen, unterscheidet es zwei Downloads; ohne es oder mit einem unbekannten Namen ist es der Pfeil nach unten. `when` (siehe *Bedingungen*) sagt, wann der Knopf erscheint. `l10n` bringt `label` und `note` in anderen Sprachen (`{"de": {"label": "Datenpaket"}}`); fehlt eine Übersetzung, steht das Original da. Anbindungsdatei, Dateien und Pakete geben die Einrichtungsanleitung und die Karte *Dateien fürs Auto* heraus; der Dienst liefert die Datei (binär, `Content-Disposition` geht durch, höchstens 16 MB). Eine öffentliche Adresse steht jedem offen, eine nicht öffentliche nur aus Home Assistant oder für eine angemeldete Person.
- `connects` - optional: die Hosts, mit denen der Dienst nach eigener Angabe spricht (`api.example.com`, `*.cloud.example.org`, höchstens 10), gezeigt auf der Freigabe-Seite. Es ist eine Angabe für die Person, die freigibt; die App sperrt keine anderen Adressen. Eine Änderung braucht eine neue Freigabe.
- `env` - zusätzliche Umgebungsvariablen; `{key}` wird zum Wert dieser Plugin-Einstellung. Namen mit `CA_`, `PYTHON`, `LD_` und einige Systemnamen sind nicht erlaubt.

### Beobachten, was passiert
Zwei Dinge erscheinen auf der *Protokolle*-Seite jedes Plugins (der Knopf *Protokoll* auf seiner Kachel):

- **Was das Add-on mit dem Dienst tut** (Installation, pip-Fehler, Start, Stopp, Absturz mit Exit-Code und der Pause vor dem nächsten Start, Freigabe) - immer, ob Debug an ist oder nicht. Nach einem Absturz kommen die letzten Ausgabezeilen dazu, solange Debug an ist.
- **Verkehr** (seit 0.8.21): alles, was das Plugin an die Plugin-API SENDET, immer, mit den **Werten** und ungekürzt (ein Feld namens token, password oder key zeigt `***`, eine Fahrgestellnummer nur die letzten vier Zeichen); ein Block *Aktueller Stand* darüber zeigt den letzten Wert jedes Namens. Solange Debug an ist, wird auch jeder andere Aufruf des Plugins und jede Anfrage von außen auf eine Adresse seines Dienstes vermerkt, mit Zeit, Status, Adresse, Größe und Dauer. Seine Ausgabe und deine eigenen `print`-Zeilen werden als Protokollzeilen gespeichert, solange Debug an ist.

### Protokolle und der Debug-Knopf eines Plugins
Jede Plugin-Kachel unter *Verwaltung* (auch eine gestoppte, und die Kachel einer Integration mit Dienst) hat einen Knopf **Protokoll**, und die Einstellungen jedes Plugins (der Reiter *Allgemein*, für alle fest) haben die Karte **Protokolleinstellungen**:

- **Protokoll** (der Knopf) öffnet die eigene Seite des Plugins (`/v/<Auto>/plugins/<id>/logs`): nur SEINE Protokollzeilen - *Alle* oder nur *Probleme* (Warnungen und Fehler, mit ihrer Anzahl) -, was das Add-on mit seinem Dienst getan hat und der Verkehr (eingeklappt), mit *Leeren* und *Als Text laden* (`logs.txt`, die letzten 1000 Zeilen, zum Offline-Lesen oder als Anhang zu einer Fehlermeldung). Hier schaut man zuerst nach, wenn etwas nicht funktioniert.
- **Adressen:** Ein Plugin liegt unter `/v/<Auto>/plugins/<id>/…`, eine Integration unter `/v/<Auto>/integrations/<id>/…`, mit der Paket-ID als `<id>` (zum Beispiel `/v/<Auto>/plugins/home-assistant/logs`; die Nummer geht weiter und leitet um; eine `id` nur aus Ziffern behält die Nummer; eines von `add`, `connections`, `sources`, `traffic`, `upload`, `files`, `new` wird abgelehnt, denn das sind eigene Seiten) (Einstellungen, Info, Protokoll, Einrichtung, Token, …); die Listen der Einträge als eigene Seiten (`/v/<Auto>/fuel`, `/v/<Auto>/service`, `/v/<Auto>/maintenance`, `/v/<Auto>/trips`, …; die Kostenseite ist `/v/<Auto>/costs`, der Fahrzeugpass `/v/<Auto>/vehicle`) und die Seiten eines Pakets unter `/v/<Auto>/pages/<Paket>/<Seite>`. Ältere Adressen (das andere Wort für die Art, `/e/…`, `/records/…`, `/m/…`, `/tasks`, `/report`, `/edit`) funktionieren weiter: Sie werden auf die richtige weitergeleitet und behalten die Abfrage und ein Formular.
- **Gezeichnete Seiten auch für ein Plugin** (seit 0.8.22): ein Plugin darf dieselben `pages` beschreiben wie eine Integration - `display` (Ringe, Balken, Zahlen), `table`, `chart`, `text`, Listen von Einträgen - und die App zeichnet sie im selben Design, im selben Menü. Was nur eine Integration hat (`import`, `emergency`), bleibt bei ihr. Eine Seite der Art `frame` zeigt sich weiterhin nur, solange der Dienst läuft. Alle Seitenarten stehen unter [Integrationen](integrations.de.md).
- **Ein Schalter, der vor dem Ausschalten fragt** (seit 0.8.22): eine Einstellung vom Typ `bool` darf `confirm_off` tragen (eine Frage bis 160 Zeichen, `l10n` übersetzt sie). Beim Ausschalten öffnet die App zuerst ihr Rückfrage-Fenster; *Nein* lässt den Schalter an. Für Dinge, die man nicht zurücknehmen kann, etwa „Den Verlauf löschen?".
- **Protokolleinstellungen** (Reiter *Allgemein*): *Debug-Protokolle schreiben* schaltet mehr Details **nur für dieses Plugin** ein, für **1, 3 oder 7 Tage** ab dem Moment des Einschaltens: Solange er an ist, wird das Plugin informiert (`control.debug` ist `true`, es schickt also seine Protokollzeilen), seine Aufrufe werden im Verkehr vermerkt und die Ausgabe seines Dienstes wird gespeichert. Ist die Zeit um, geht der Schalter von selbst aus; eine andere Zeit zu wählen startet ihn neu; auch beim Löschen oder erneuten Installieren des Plugins ist er aus.

Protokolle bleiben 7 Tage erhalten und höchstens eine feste Zeilenzahl je Plugin - **jedes Plugin hat sein eigenes Protokoll**: seine Zeilen, seine beobachteten Aufrufe und was es genutzt hat gehören ihm allein, werden nur für dieses gekürzt und verdrängen nie die eines anderen Plugins; ältere Zeilen verschwinden von selbst. Beim Entfernen eines Plugins werden seine Zeilen, seine Aufrufe und seine Verlaufsdaten der Anbindungskarte gelöscht - und nichts von einem anderen Plugin.

### Was der Dienst bekommt
**Token:** Ein Plugin mit Dienst und **ohne** `connection_file` bekommt vom Add-on ein eigenes Token (`CA_API_TOKEN`). Ein Plugin mit Dienst **und** `connection_file` hat **ein** Token: Es wird beim Einrichten angezeigt (für die Datei, die das Auto braucht; *Ich habe das Token schon* und *Neues Token* funktionieren wie bei jedem Plugin), und dasselbe Token bekommt der Dienst - ein neues Token erreicht den Dienst von selbst und startet ihn neu.

Umgebungsvariablen: `CA_PORT` (auf `127.0.0.1:<Port>` lauschen), `CA_API_URL` und `CA_API_TOKEN` (Plugin-API und ein eigenes Token), `CA_VEHICLE_ID`, `CA_DATA_DIR` (sein Ordner; dort liegt `settings.json` mit den Einstellungen des Plugins, neu geschrieben beim Speichern der Einstellungen - der Dienst startet dann neu, außer es hat sich nichts geändert - und wenn der Dienst selbst mit `PUT plugin-settings` Einstellungen schreibt, ohne Neustart). Sonst nichts von der App.

### Eine Seite des Dienstes als eigene Seite (`kind: "frame"`)
Ein Paket mit Dienst kann eine Seite seines eigenen Dienstes als **eigene Seite** zeigen – ein ganzes Werkzeug mit eigenem Code. Das geht für eine **Integration** mit Dienst (der übliche Fall für ein Werkzeug wie einen Editor: kein Token, kein `CA_API_URL` / `CA_API_TOKEN`, keine Plugin-API – nur `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` und ihre Einstellungen) und für ein Plugin mit Dienst. Der Dienst braucht in beiden Fällen dieselbe Freigabe.

```json
"pages": [{ "id": "editor", "kind": "frame", "title": "Editor", "route": "/ext/editor/", "icon": "settings",
            "l10n": { "de": { "title": "Editor" } } }]
```

- `route` muss unter einem **nicht öffentlichen** `routes`-Präfix des Dienstes desselben Pakets liegen (`public: false`); jede andere Adresse wird beim Lesen des Pakets abgelehnt. Ohne Dienst gibt es keine Frame-Seite.
- Mit `"nav": true` (Standard) hat eine **Integration** einen Eintrag in *Weiteres* jedes Autos, bei dem sie installiert ist **und ihr Dienst läuft**. Ein **Plugin** bekommt nie einen Eintrag in *Weiteres* oder in der Leiste: Seine Seite öffnet *Öffnen* auf seiner Kachel (und seine Knöpfe). Gestoppt = die Seite ist weg.
- **Welche Seite zuerst aufgeht:** *Öffnen* auf der Kachel des Pakets öffnet die **erste Seite** von `pages` (`pages[0]`); das ist zugesagt, setze die Seite, die zuerst aufgehen soll, an den Anfang der Liste.
- **Kein iframe, keine Navigation der App:** Die Seite des Dienstes ist das ganze Fenster. Car Assistant setzt nur einen **Kopf** auf das HTML, das der Dienst schickt: ein Zurück-Button (zur Liste der Plugins oder Integrationen des Autos), den Namen des Pakets und rechts seine `version`. Der Kopf ist reines HTML plus ein Stylesheet, ohne Skript, seine Variablen sind begrenzt und berühren deine Seite nie; er ist nicht fixiert, er scrollt mit der Seite weg. Er wird nur ergänzt, wenn die Seite als Seite geöffnet wird (eine Navigation), nicht bei einem `fetch`, einem `iframe` oder einer Antwort, die kein HTML ist. Deine Seite sollte ein normales HTML-Dokument mit `<body>` sein. Der Inhalt deiner Seite gehört dir, auch ihre eigene `Content-Security-Policy`. Setzt dein Dienst sie nicht selbst, ergänzt Car Assistant `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin` und eine `Content-Security-Policy` mit `base-uri 'self'; object-src 'none'; frame-ancestors 'self'; form-action 'self'` (keine Einschränkung für Skripte, Stile oder Anfragen). Hinweis für Seiten-Autoren: Wegen dieses Standards kann ein Formular deiner Seite nur an diese Seite senden (`form-action 'self'`) und ein `<base href>` nur auf diese Seite zeigen; setze eine eigene `Content-Security-Policy`, wenn deine Seite etwas anderes braucht.
- **Freigabe:** Die Freigabeseite sagt *Dieses Paket zeigt eine eigene Seite mit eigenem Code in der App.* Die `route` gehört zu dem, was freigegeben wird; ein Update, das du drückst, behält die Freigabe.

**Was die Seite bekommt** (Parameter an ihrer Adresse): `lang` (z. B. `de`), `car` (die Kennung des Autos), `units` (`metric`, `us`, `uk`), `theme` (das Design dieses Autos) und fertige Adressen, die den Pfad der App schon enthalten – unverändert verwenden: `css`, `kit` (Design, siehe unten) und `tiles` (Kartenkacheln).

**Was der Dienst bekommt** vom Proxy für so eine Route (nie die Cookies der App): `X-CA-Vehicle` (die Kennung des Autos, nur wenn es das Auto gibt) und `X-CA-User` (die Kennung der angemeldeten Person – kein Name –, oder `ha` in Home Assistant). Was ein Aufrufer unter diesen Namen schickt, wird verworfen. Eine Anfrage, die etwas **ändert** (POST / PUT / PATCH / DELETE), muss `X-Requested-With: frame` tragen, sonst antwortet der Proxy mit `403` (Schutz vor fremden Seiten). Grenzen: Anfragekörper bis **8 MB** (kleine Uploads gehen), Antwort bis **16 MB**, **30 Sekunden** je Anfrage. Nur angemeldete Personen erreichen die Seite, nie die Öffentlichkeit.

**Design:** Die Seite passt zum Design des Autos, wenn sie einbindet, was die App bereitstellt:

- `css` = `/frame-theme.css?theme=<Design>`: nur die Design-Variablen (`--accent`, `--bg`, `--ok`, Glas-Werte, Radien …) und `color-scheme` des gewählten Designs, auch einer eigenen Theme-Datei. Die zugesagte Liste steht im [Design-Vertrag](design-contract.de.md).
- `kit` = `/frame-kit.css?theme=<Design>`: diese Variablen **plus** ein kleines Kit (`.card`, `.grid`, Felder, `button` / `.primary` / `.danger`, `.icon-btn`, `.chip`, `.badge`, Tabellen, Schriften und dieselben festen Bausteine wie in der App: die Abschnittsbeschriftung `.label`, die Hinweis-Kachel `.notice` mit `.ok` / `.warn` / `.err`, die Tab-Leiste `.seg-tabs` und der runde Symbol-Schalter `.seg-icons`; setze dein eigenes SVG-Symbol vor den Text; `.on` markiert den aktiven Tab), nur daraus gebaut. Mit den Klassen sieht die Seite in jedem Design aus wie die App. Der Body ist durchsichtig; gib der Seite selbst `html { background: var(--bg) }` (der Kopf setzt einen Hintergrund für `html`, dein eigener Stil gewinnt).

**Karten:** Die App hat eine eigene Kachel-Adresse für OpenStreetMap, `tiles` + `/{z}/{x}/{y}.png`, dieselbe wie die Standortkarte und die Fahrtenkarten: gleiche Herkunft, nur für angemeldete Personen, zwischengespeichert, und nur, solange die Person Karten eingeschaltet hat (*Einstellungen → System*, standardmäßig aus – sonst antwortet sie mit `404`). Bring dein eigenes Karten-Skript mit (zum Beispiel Leaflet) und richte dessen Kachelebene dorthin aus; deine Seite lädt nichts aus dem Internet.

**Regel:** Eine Integration darf einen Dienst nur für eine eigene Seite in der App tragen (ein Werkzeug im Add-on); um ein Gerät oder Auto anzubinden, bleibt es ein Plugin.

## Verbindungen ohne Code (`connector`)

Für einen Webdienst, der JSON antwortet, braucht ein Plugin **kein Programm**: Es beschreibt, woher die Werte kommen, und **Car Assistant selbst** ruft sie ab und speichert, was die Zuordnung herausgreift - über dieselbe Annahme wie die Plugin-API (`POST /data`). Es ist der eine Fall, in dem die App von sich aus nach außen spricht, und nur als *Beschreibung*, die sie unter strengen Grenzen ausführt: Nichts vom Paket wird ausgeführt.

```json
{ "id": "example-cloud", "kind": "plugin", "name": "Example Cloud", "version": "1",
  "settings": [ { "key": "token", "type": "password", "label": "Zugriffstoken" },
                { "key": "car",   "type": "text",     "label": "Auto-Kennung" } ],
  "connector": {
    "every": 300,
    "requests": [ { "id": "car", "url": "https://api.example.com/v1/cars/{setting.car}/status", "auth": "bearer:token" } ],
    "map": [
      { "field": "odometer_km",    "from": "car", "path": "data.odometer.km" },
      { "field": "fuel_level_pct", "from": "car", "path": "data.fuel.ratio", "scale": 100 },
      { "field": "charging",       "from": "car", "path": "data.charge.state", "values": { "CHARGING": true, "IDLE": false } },
      { "field": "position",       "from": "car", "lat": "data.pos.lat", "lon": "data.pos.lon" } ] } }
```

| Schlüssel | Bedeutung |
|---|---|
| `every` | Sekunden zwischen zwei Läufen: 60 bis 86400, Standard 300 |
| `requests` | bis zu 5: `id`, `url`, freiwillig `headers` (bis zu 5), `auth` |
| `url` | **https**, der Host **ausgeschrieben** (keine IP-Nummer); `{setting.key}` und `{vin}` dürfen Pfad und Query füllen - gequotet, sie können also keinen Schrägstrich einschmuggeln; nie den Host, nie eine Passwort-Einstellung |
| `headers` | Name und Wert (Werte dürfen `{setting.key}` enthalten); die Header, die die App selbst setzt (`Authorization`, `Host`, `Cookie` ...), werden abgelehnt |
| `auth` | `none` (Standard), `bearer:<Einstellung>` (ein Token), `basic:<Benutzer-Einstellung>:<Passwort-Einstellung>`, `header:<Name>:<Einstellung>` (ein API-Schlüssel) oder `oauth` - das Zugriffstoken der Anmeldung eines Einrichtungsschritts vom Typ `oauth` (siehe oben): Die App erneuert es |
| `map` | bis zu 40 Einträge: `field` (jedes Wertefeld der [Plugin-API](api.de.md): Zahlen, Ja/Nein-Felder, `odometer_km`, `locked`, `ignition`, `vin`, `measured_at`, `position`), `from` (eine Request-ID), `path` und freiwillig `scale` und `offset` (`Wert * scale + offset`) oder `values` (ein Text der Antwort wird zu `true` / `false`) |
| `path` | `data.fuel.ratio`, `items[0].value`: Namen und `[n]`-Indizes, sonst nichts (keine Rechnung, keine Suche) |
| `position` | nimmt die Pfade `lat` und `lon` statt `path` |

**Was die App tut.** Alle `every` Sekunden ruft sie für jedes Auto, bei dem das Plugin an und eingerichtet ist, die Requests ab (nur GET), greift die Werte heraus und speichert sie wie eine Lieferung der Plugin-API - dieselben Prüfungen und Grenzen gelten (ein Wert außerhalb des Bereichs wird abgelehnt, der Kilometerstand wächst nur). Fehlt eine Stelle in einer Antwort oder passt ein Wert nicht, fällt **nur dieses Feld** weg; das Protokoll des Plugins sagt, welches. **Ein Connector, der scheitert, wird langsamer** (every, 2 x every, 4 x ... bis zu einer Stunde) und schreibt den Grund ins Protokoll des Plugins - *the service answered 401*, *the setting token is empty*, *the login has expired - log in again* - und *works again*, wenn er sich erholt; fünf Fehler in Folge sind ein Fehler-Eintrag. Er erscheint auf der Anbindungskarte wie jedes Plugin, das sendet, und die Seite des Pakets nennt die Hosts, **bevor** etwas installiert wird.

**Grenzen, die ihn sicher halten.** Nur GET; nur https; der Host steht im Paket (eine Einstellung kann die App nicht woandershin schicken); nur eine öffentliche Adresse - bei jeder Benutzung geprüft, ein Name, der später in dein Netz zeigt, wird also abgelehnt; keine Weiterleitung wird verfolgt; höchstens 256 kB und 15 Sekunden je Antwort; die Zugangsdaten gehen nur in die Header des Requests, für den sie genannt sind; nichts wird ausgeführt. Ein Connector ist zum **Lesen**; ein Befehl an das Auto braucht ein Plugin mit Dienst und einen [Knopf](#befehle-an-das-auto-command-an-einem-knopf).

**Nicht für alles.** Ein Dienst, der eine Anmeldung auf einer eigenen Seite, eine Sitzung, eine Signatur oder mehrere Schritte nacheinander braucht, ist ein Fall für ein Plugin mit Dienst ([start-here.de.md](start-here.de.md)); die OAuth-Anmeldung geht für beide.

## Entitäten aus Home Assistant (`bridge`) und Schnittstellen belegen (`claims`)

Ein Plugin ohne Dienst und ohne Connector darf **`bridge`** tragen: `{ "type": "home_assistant" }`. Seine Einstellungsseite bietet dann jede Schnittstelle der [Plugin-API](api.de.md) als Platz an, eine **Entität aus Home Assistant** zu wählen - je Fahrzeug, von einem Administrator, mit umgerechneten Einheiten und live ankommenden Änderungen. Das Paket nennt keine Entität und führt nichts aus; die App liest Home Assistant. `slots` / `groups` grenzen ein, was angeboten wird, `every` ist das Standardintervall, und eine Einstellung mit dem Schlüssel `every` zeigt die Seite. Alles dazu mit Beispiel: [home-assistant.de.md](home-assistant.de.md).

**`claims`** ist eine Liste von Feldern der Plugin-API (`"claims": ["fuel_level_pct", "range_km"]`), die ein Plugin bei jedem Fahrzeug, bei dem es an ist, für sich beansprucht: Keine andere Quelle dieses Fahrzeugs füllt sie dann (die Antwort sagt `ignored (taken by <Plugin>)`). Ein Plugin, dessen Felder ein anderes schon belegt, wird installiert, bleibt aber aus, bis das geklärt ist. Ein Paket mit `bridge` hat kein `claims`: Es belegt, was die Person verbindet.

**Das Menü der Schnittstellen (`type: "interfaces"`).** Ein Plugin, das nur einen Teil der Schnittstellen eines Autos füllt - eines vom Stecker, ein anderes aus einer App von Home Assistant -, lässt die Person wählen: `{"key": "take", "type": "interfaces", "label": "Was es liefert", "offers": ["fuel_level_pct", "range_km", "odometer_km"]}`. Nur was **angehakt ist, wird für dieses Plugin belegt** (wie bei `claims`); was nicht angehakt ist, bleibt für jedes andere Plugin und jede andere Quelle frei. Was **ein anderes Plugin des Autos hält**, wird **gesperrt** gezeigt („Besetzt durch ..." - ein Tipp führt zu diesem Plugin, wo man es durch Abhaken wieder offen macht); es lässt sich nicht anhaken, auch nicht durch eine selbstgebaute Anfrage. **Bei einer neuen Installation ist alles an, was das Plugin anbietet, außer dem, was schon belegt ist** (ein Paket kann mit weniger starten: `"default": ["range_km"]`, oder mit keiner: `"default": []`); ein Update oder ein wiederhergestelltes Plugin belegt nie von selbst etwas. **Jedes Plugin, das benennt, was es sendet, bekommt dieses Menü ungefragt** - die Felder der Zuordnung seines `connector` und die `fields` seiner `interfaces` mit `"direction": "sends"` (nicht, was `claims` fest belegt) - als letzte Einstellung, auf einem eigenen Tab, wenn die Einstellungen Tabs haben; es ist die Einstellung `app_interfaces`. Ein Dienst liest die gewählten Namen in seinen Einstellungen (eine Liste) und kann nur diese senden. Was nicht angehakt ist, ist nicht verboten, nur ungeschützt: Es wird angenommen, solange es kein anderer hält. Ein Plugin mit `bridge` wählt die Entitäten auf seiner eigenen Seite und belegt nur diese.

**Die Diagnose-Kanäle** (Merkmal `diag-channels`): `car.diag.state`, `car.diag.adapter`, `car.diag.address`, `car.diag.firmware`, `car.diag.protocol`, `car.diag.error` - offizielle Kanäle über den Stecker, der das Auto liest, für jedes Plugin gleich und **ohne** deinen Plugin-Namen (siehe [API](api.de.md)). Ein Wert, den eine deiner Zeilen liest (ihr Textfeld `source`), steht in der Auswahl auf der Startseite nicht ein zweites Mal. Der ältere Schlüssel `technical_signals` (eigene Namen über dein Plugin selbst, ohne dein Präfix, `*` am Ende für einen Anfang) ist **veraltet** und funktioniert weiter.

## Die Kachel eines Plugins und seine Knöpfe (`buttons`)
Jedes Plugin hat unter *Plugins → Verwaltung* eine **Kachel** mit EINER Knopfzeile unten, immer in dieser Reihenfolge:

| Knopf | Was er ist |
|---|---|
| **Deinstallieren** (ein Mülleimer, ohne Text) | entfernt das Plugin nach einer Rückfrage (sein Token wird widerrufen) |
| **Logs** | die eigene Log-Seite des Plugins (siehe [Protokolle und der Debug-Knopf](#protokolle-und-der-debug-knopf-eines-plugins)) |
| **Einstellungen** | die Einstellungsseite des Plugins |
| *deine eigenen Knöpfe* | bis zu **drei**, siehe unten |
| *Downloads* | jeder Eintrag von `downloads` (ein Protokoll, ein Datenpaket), solange das Plugin läuft und sein Dienst freigegeben ist |
| **der Hauptknopf** (rechts, rot) | was als Nächstes dran ist: *Prüfen und freigeben*, *Aktualisieren*, *Einrichten* (solange das Plugin ein `setup` hat, das noch nicht fertig ist) oder *Öffnen* |

**Vor der Freigabe des Dienstes** wird nichts angeboten, was ihn braucht: Knöpfe mit einer `action` (sie rufen den Dienst auf), Knöpfe, die eine `frame`-Seite öffnen (der Dienst liefert sie), und die `downloads`. Ein Knopf, der einen Schritt der Einrichtung oder eine Seite der App selbst öffnet, bleibt, ebenso der Weg zur Freigabe (*Prüfen und freigeben*).

Die Kachel entscheidet nach ihrer eigenen Breite, nicht nach der des Fensters: Solange Platz ist, tragen die Knöpfe ihre Wörter, danach nur ihre Symbole (der Name bleibt in `aria-label` / `title`), und bei zwei oder mehr zusätzlichen Knöpfen (eigene Knöpfe plus Downloads) auf der kleinsten Kachel wird auch der Hauptknopf zum Symbol; ein langer Name des Hauptknopfs wird mit "..." gekürzt. Nichts wird je am Rand der Kachel abgeschnitten. Nur ein Plugin mit **drei oder mehr zusätzlichen Knöpfen** bekommt am Handy eine zweite Zeile - bleib bei ein bis zwei Downloads und nutze die eigenen Knöpfe für das, was zählt.

**Eigene Knöpfe.** Ein Paket darf bis zu drei eigene Knöpfe aufführen (`buttons`). Ein Knopf **öffnet eine Seite** des Pakets oder **löst eine Aktion** seines Dienstes aus und zeigt die Antwort:

```json
"pages": [{ "id": "docs", "kind": "frame", "title": "Dokumentation", "route": "/priv/docs/" }],
"buttons": [
  { "id": "docs", "label": "Dokumentation", "icon": "file-document-outline", "page": "docs" },
  { "id": "wake", "label": "Auto wecken", "icon": "power", "action": "/priv/wake",
    "confirm": "Auto jetzt wecken?", "l10n": { "en": { "label": "Wake the car", "confirm": "Wake the car now?" } } }
]
```

- `id` (`a-z0-9_-`, eindeutig), `label` (bis zu 40 Zeichen), `icon` (eines der Symbole der App; unbekannte Namen zeigen ein rundes *Play*-Symbol) und **genau eines von**:
    - `page`: die `id` einer `kind: "frame"`-Seite desselben Pakets. Der Knopf öffnet sie wie der Eintrag *Öffnen* - die Seite **gestaltet das Plugin völlig frei** (Dokumentation, ein Formular, das Daten sammelt, eine Ansicht, die Informationen aus dem Dienst liest, ...). Sie kann das Design-Kit der App nutzen (`kit`, siehe oben).
    - `action`: eine Route des eigenen Dienstes des Plugins, die unter einem **nicht öffentlichen** `routes`-Präfix liegt (dieselbe Regel wie bei `capabilities`). Ein Druck sendet `POST <action>` mit `{"vehicle": <id>, "button": "<id>", "language": "de"}` und den beiden Identitäts-Headern (`X-CA-Vehicle`, `X-CA-User`) und zeigt eine Ergebnisseite: **2xx** (optional `{"ok": true, "message": "Text für die Person"}`) = erledigt, alles andere oder `{"ok": false, "message": "warum"}` = der Grund, aus `message` / `error` (höchstens 200 Zeichen). Der Dienst hat 10 Sekunden. Ein Plugin, das nicht läuft oder nicht freigegeben ist, wird nie aufgerufen; die Ergebnisseite sagt es.
- `confirm` (optional, nur bei `action`): eine Frage, die die Person erst bestätigen muss.
- `l10n`: `label` und `confirm` je Sprache.
- Die Knöpfe erscheinen, solange das Plugin eingeschaltet ist; nur wer Pakete verwalten darf, kann sie drücken. Ein Knopf, der diese Regeln nicht erfüllt, wird beim Lesen des Pakets verworfen (kein Fehler), mehr als drei werden abgeschnitten - alles Weitere gehört auf eine eigene Seite, die überallhin verlinken darf. Selten gebrauchte Knöpfe können stattdessen im Reiter *Allgemein* der Einstellungsseite stehen (`place`), und `when` bestimmt, wann ein Knopf erscheint: siehe [Wann etwas erscheint, und der Reiter Allgemein](#wann-etwas-erscheint-und-der-reiter-allgemein).

Wie alles in der Schnittstelle ist das eine Ergänzung: Ein Paket ohne `buttons` hat dieselbe Kachel mit *Deinstallieren*, *Logs* und *Einstellungen*.

### Befehle an das Auto (`command` an einem Knopf)

Ein Knopf mit einer `action` darf einen `command` aus dem Wortschatz tragen, den die App kennt: `lock`, `unlock`, `climate_on`, `climate_off`, `charge_start`, `charge_stop`, `flash_lights`, `honk`, `open_trunk`, `close_windows`, `wake`, `scan` (die Steuergeräte auf Fehlercodes lesen: das Plugin liefert den Bericht mit `POST /scan`, siehe [API](api.de.md); die App lehnt den Knopf ab, solange das Auto meldet, dass die Zündung aus ist), `clear_faults` (den Fehlerspeicher EINES Steuergeräts löschen, siehe unten).
```json
{ "id": "unlock", "label": "Aufsperren", "action": "/priv/unlock", "command": "unlock", "timeout": 30 }
```
Die App weiß nicht, WIE dein Dienst das Auto erreicht - sie sorgt nur dafür, dass der Befehl **bewusst gesendet wird und nachvollziehbar bleibt**:

- Die Route des Dienstes wird mit `{"vehicle": 3, "button": "unlock", "command": "unlock", "language": "de"}` (und den Identitäts-Headern) aufgerufen; sie antwortet binnen `timeout` Sekunden (5 bis 60, Standard 20 - ein Auto in der Cloud muss vielleicht erst aufwachen): **2xx** = gesendet, alles andere oder `{"ok": false, "message": "Das Auto schläft."}` = fehlgeschlagen, und die Person liest die Meldung;
- die Befehle, die man nicht leichtfertig zurücknimmt - `unlock`, `climate_on`, `open_trunk`, `clear_faults` - werden **vom Server gefragt**: Die Kachel verweist auf eine Seite mit der Frage, und der Befehl läuft nur aus dem Formular dieser Seite; eine Anfrage, die die Seite überspringt, wird mit der Seite beantwortet, nicht mit dem Befehl. Dein eigener `confirm`-Text ersetzt die Frage der App;
- **jeder Befehl hinterlässt eine Zeile im Protokoll des Plugins** - *command unlock by <Person>: sent* (oder *failed - <warum>*), eine Warnung bei den zuerst gefragten und bei jedem Fehlschlag - so kann jeder sehen, wer was wann geschickt hat;
- höchstens **6 Befehle pro Minute und Auto**: Ein Knopf, der in einer Schleife gedrückt wird, wird kein Sturm Richtung Auto;
- wie jeder Knopf nur für Leute, die verwalten dürfen, nur für ein laufendes Plugin mit freigegebenem Dienst und nur, solange sein `when` gilt - ein *Abschließen*-Knopf kann also nur erscheinen, solange das Auto offen ist.

Ein Knopf ohne `command` ist ein gewöhnlicher Knopf und wird nicht gefragt, begrenzt oder vermerkt. Nichts hier lässt ein Plugin von sich aus einen Befehl senden: Es drückt immer eine Person einen Knopf.

**`clear_faults` braucht ein Steuergerät**, darum steht sein Knopf **nicht auf der Kachel**: Der Tab *Diagnose* der Seite Sicherheit bietet *Fehlerspeicher löschen* im Fenster jedes Steuergeräts an, das im Ergebnis der begonnenen Diagnose Fehlercodes hat (nie für einen älteren Scan) - für Leute, die verwalten dürfen, solange ein laufendes Plugin des Autos so einen Knopf hat (ein Paket, das ihn deklariert, nimmt keinen Platz der Kachel-Knöpfe weg). Deklariere ihn wie jeden Knopf: `{ "id": "clear_faults", "label": "Fehler löschen", "action": "/priv/clear_faults", "command": "clear_faults" }`. Die App fragt zuerst, in einem **Warnfenster**: die Frage, das Steuergerät mit den Codes, die die Person gesehen hat, und vier kurze Zeilen, was geschieht - und sein *Ja*-Knopf geht erst nach **drei Sekunden** (ein Countdown in seiner Beschriftung); ohne Skript ist dieselbe Frage eine Seite des Servers. Der Server prüft das Steuergerät beim Eintreffen der Antwort noch einmal - das Fenster ist kein eigener Schutz. Dann ruft er deine Route auf mit

```json
{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "de", "unit": "7E0", "expect": 2}
```

`unit` ist die Kennung des Steuergeräts genau so, wie dein Scan sie geliefert hat (`POST /scan`), `expect` die Zahl der Fehlercodes, die die Person dort gesehen hat. Für ein Steuergerät, das nicht im neuesten Scan steht, darin keine Codes hat oder jetzt eine andere Zahl hat, sendet die App nichts (die Person wird gebeten, noch einmal hinzusehen). Wie `scan` wird der Befehl **abgelehnt, solange das Auto meldet, dass die Zündung aus ist**. Die App schreibt ihn nur auf (*command clear_faults (7E0) by <Person>: sent*, eine Warnzeile); **die Sicherheit bleibt im Plugin**: Lies das Steuergerät vor dem Löschen noch einmal, antworte `{"ok": false, "message": "..."}`, wenn `expect` nicht zu dem passt, was das Steuergerät jetzt meldet, oder das Auto nicht in einem Zustand zum Löschen ist, und liefere den nächsten Scan mit `POST /scan`, damit die Seite zeigt, was übrig ist (ein Fehler, der noch da ist, kommt wieder). Der Tab *Diagnose* wartet danach genau auf diesen Scan (siehe Regel 2).

**Befehle einer Live-Verbindung** (`connect`, `disconnect`, `adapter_info`, `readiness`, `clear_all`, `send`): Ihre Knöpfe stehen nicht auf der Kachel und nehmen dort keinen Platz; sie sind auf der Seite *Diagnose*, solange das Auto so ein Plugin hat. Für sie gelten die Regeln oben abweichend: `clear_all` wird wie `clear_faults` vorher erfragt; wegen Bewegung lehnt die App keines von beiden ab (die Frage warnt nur, im Stand zu löschen); `send` hat eine eigene Grenze von 30 pro Minute, `adapter_info` und `readiness` eine eigene von 6, `disconnect` keine; Assistenten (MCP) können keinen davon drücken, auch nicht `scan`, `scan_unit` oder `clear_faults` eines solchen Plugins. Sie brauchen `min_app` "0.9.6". Wie sie zusammenspielen: [API](api.de.md), *Live-Verbindung zum Diagnosestecker*.

### Fehlercodes: was ein Plugin liefert und was es löschen darf

Die Regeln für ein Plugin, das die Steuergeräte eines Autos liest (Einzelheiten: [API](api.de.md), *Diagnose-Scan*; der Befehl: oben):

1. **Zuerst prüfen.** `GET /api/v1` nennt `fault-catalog` und `clear-faults` in `features`; eine App ohne sie kennt den Befehl nicht. Gib `min_app` für die erste Version an, die sie hat.
2. **Mit eingeschalteter Zündung lesen, einmal pro Scan.** (Der große Knopf *Diagnose beginnen* auf dem Tab *Diagnose* der Seite Sicherheit ist dein Knopf mit dem Befehl `scan` - derselbe Aufruf, dieselbe Ablehnung bei ausgeschalteter Zündung.) Eine Diagnose-Anfrage weckt den Bus eines geparkten Autos und kann seine Batterie leeren: Die App lehnt den Knopf `scan` ab, solange das Auto meldet, dass die Zündung aus ist, und ein Plugin, das von selbst scannt, hält dieselbe Regel ein. Ein Bericht pro Scan mit `POST /scan`; `ts` ist die Zeit, zu der das Auto gelesen wurde (dasselbe `ts` ist derselbe Scan). **Der Tab *Diagnose* wartet auf deinen Scan:** Drückt eine Person *Diagnose beginnen* (oder hat sie ein Löschen geschickt) und deine Route antwortet *gesendet*, merkt sich das die App, und der Tab zeigt einen drehenden Ring, bis ein Scan **nach diesem Moment** gespeichert wird - höchstens zehn Minuten, dann sagt er, dass das Auto nicht geantwortet hat, und bietet den Knopf wieder an. Liefere den Scan also, sobald die Geräte gelesen sind; es zählt, dass er nach der Anfrage eintrifft (deine Uhr darf von der der App abweichen). Ein Scan, der eintrifft, während niemand gefragt hat, wird aufgehoben und im Verlauf des Tabs gelistet, aber nicht als Ergebnis einer Diagnose ausgegeben. **Du darfst sagen, wie weit du bist** (Fähigkeit `scan-state`, optional): Solange der Tab wartet, sagt ihm `POST /api/v1/vehicles/<id>/scan-state` (siehe [die API](api.de.md)), dass der Befehl nur auf den nächsten Kontakt des Autos wartet (`waiting`, mit den Sekunden, die du erwartest: der Tab zeigt eine Uhr), dass du gerade liest (`reading`, mit dem Schritt und den bisher gefundenen Steuergeräten) - oder dass nichts mehr kommt (`no_contact`, `refused`, `aborted`, `cancelled`: der Tab wartet sofort nicht mehr und sagt warum). *Diagnose beginnen* und *Diagnose wiederholen* erreichen deine Route als dieselbe Anfrage, ein zweiter Lauf beginnt also wieder mit `waiting`. Ohne das Wort verhält sich der Tab wie bisher; der Scan selbst beendet das Warten weiterhin.
3. **Einen VOLLSTÄNDIGEN Scan liefern.** Ein Steuergerät, das ohne Codes geantwortet hat, ist `"codes": []` (sauber); eines, das nicht geantwortet hat, bleibt weg. Schick nie einen halben Scan, als wäre er ganz: Die Codes des fehlenden Geräts sehen *weg* aus, und wenn der nächste Scan sie wieder hat, sind sie **neu** - die Person bekommt eine zweite Meldung. Fällt ein Gerät aus, versuche es noch einmal oder sende keinen Scan.
4. **Der App sagen, welches Steuergerät es ist.** Neben `id` (steht klein neben dem Namen) und `name` kann ein Steuergerät `info` tragen, bis zu zehn kurze Angaben, die das Plugin von ihm gelesen hat; das Fenster des Geräts zeigt sie unter seinem Band. Die App speichert sie mit dem Scan und zeigt drei davon: `part_number`, `software` und `hardware`. **Nenne ein Standard-Steuergerät auf Englisch** - `Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive` (in jeder Schreibweise, die üblichen Kürzel wie `ECU` oder `ABS` auch): Die App zeigt es in der Sprache der Seite mit einem passenden Symbol und sagt es in dieser Sprache in einer Meldung über einen neuen Fehler. Jeder andere Name steht so da, wie du ihn geschrieben hast.
5. **Sagen, was der Fehler ist.** `status` sagt der App, ob ein Fehler JETZT da ist: `permanent` (auch `confirmed`, `active`) - bestätigt, die Lampe kann leuchten -, `pending` - gesehen, noch nicht bestätigt -, `sporadic` (`intermittent`) - kommt und geht -, und `stored` (`history`, `inactive`) - das Gerät **behält ihn nur in seinem Speicher**, der Fehler ist jetzt nicht da. Ein Plugin, das nach OBD2-Dienst liest, sendet 03 als `confirmed`, 07 als `pending`, 0A als `permanent`. Ein `stored`-Code - und ein Code, den ein älterer Scan hatte und der neueste nicht - ist **jetzt kein Fehler**: Er steht im **Archiv** seines Steuergeräts (der Tag, an dem er zuletzt gesehen wurde, wie oft), zählt nicht auf der Kachel oder am Punkt des Tabs und wird nicht gemeldet.
6. **Den Code senden, nicht den Katalog.** Den Code so, wie das Auto ihn gab (`P0420-11` ist in Ordnung). Die App erklärt die allgemeinen Codes selbst (Titel, Bedeutung, Ursachen, Symptome, auf Englisch und Deutsch); kopiere solche Texte nicht in `text`. Nutze `text` nur für das, was das Auto zusätzlich sagt - die Fehlerart, einen Unterstatus - und erfinde nie einen. Ein Herstellercode braucht keinen Text von dir; ohne Text zeigt die App nur Code und Bereich.
7. **Löschen: ein Steuergerät, nur wenn die Person es wollte.** Der Aufruf trägt `unit` und `expect` (siehe oben). **Lehne einen Aufruf ohne sie ab** - eine App, die den Befehl nicht kennt, zeigt den Knopf als gewöhnlichen, ohne Frage und ohne Steuergerät. Nie alle Steuergeräte löschen, nie von selbst löschen (nicht nach einem Scan, nicht nach Zeit).
8. **Vor dem Löschen prüfen.** Lies das Steuergerät noch einmal: Meldet es eine andere Zahl an Codes als `expect`, oder ist das Auto nicht in einem Zustand, der das Löschen erlaubt, antworte `{"ok": false, "message": "..."}` und lösche nichts. Die App sieht das Auto nicht und prüft nicht, ob es steht - ihre Frage erinnert die Person nur daran. Lehne wegen Bewegung nur ab, wenn du sie sicher weißt, aus einer Geschwindigkeit, die du in dem Moment liest: Eine Ablehnung, die ab und zu falsch ist, ist schlimmer als keine.
9. **Ehrlich über das Ergebnis sein.** Löschen entfernt die Codes und ihre Standbilder und startet die Bereitschaftstests der Abgasuntersuchung neu; ein Fehler, der noch da ist, kommt wieder. Antworte nur *gesendet*, wenn das Steuergerät es bestätigt hat, und **liefere sofort einen frischen Scan**, damit die Seite zeigt, was übrig ist. Eine kurze Nachricht in der `language` des Aufrufs liest die Person.
10. **Dein eigenes Protokoll kurz und ohne Privates halten:** Steuergerät und Zahl der Codes, nicht die Fahrgestellnummer oder die Position.

Eine Quelle, die nur einen Code kennt, darf ihn weiter als Fahrzeugmeldung senden (`"warnings": {"P0420": "P0420"}`): Eine Meldung, deren Text nur ihr Code ist, bekommt den Titel des Katalogs.

### Diagnose: die vollständige Checkliste

Für ein Plugin, das Steuergeräte liest. Jeder Punkt ist für die App freiwillig, aber was fehlt, fehlt auf der Seite. Details: [API](api.de.md).

**Knöpfe** (`command`): `scan` (Vollsuche, und ein zweiter mit `"mode": "quick"`), `scan_unit`, `clear_faults`, `clear_all`; für die Live-Verbindung `connect`, `disconnect`, `adapter_info`, `readiness`, `send` (`min_app` 0.9.6).

**Während eine Suche läuft** - Vollsuche, Schnellsuche und Einzelgerät gleich (`POST …/scan-state`): `waiting`, dann `reading` mit `phase`, `units` und `progress`; `reason`, wenn dich etwas aufhält; ab und zu wiederholen. Wenn nichts kommt: `refused`, `aborted`, `no_contact` oder `cancelled` mit `reason`.

**Der Bericht** (`POST …/scan`): `ts`, `odometer_km`, je Gerät `id`, `name`, `codes` (mit `text`, `status`, `count`, `freeze`) und `info` (`part_number`, `software`, `hardware`). Ein Bericht der Schnellsuche oder eines Einzelgeräts ist `"partial": true` - ein genanntes Gerät **ersetzt** das frühere, also Namen und `info` wieder mitschicken. Ist eine Liste abgeschnitten, sag es in einem Fehlertext oder Gerätenamen.

**Löschen:** das Gerät vorher neu lesen und nur löschen, was zu `expect` passt; melden, was daraus wurde (neuer Bericht oder `withdraw` mit `clear_faults`). *Trennen* verwirft auch einen Auftrag, der das Auto noch nicht erreicht hat.

**Live-Verbindung** (`POST …/diag-session`): `state`, `reason`, `adapter` (`name`, `protocol`, `voltage`), `lines`, `busy`, `progress`, `can`. Was nicht ankam, erneut senden, auch den Endzustand.

**Außerdem:** Meldungen des Autos als `warnings` (nur was das Auto wirklich sagt; feste Codes; `null`, wenn sie weg ist), `car.diag.address` und `car.diag.firmware` des Steckers, der Kopf `X-Plugin-Version` und die Texte der eigenen Codes des Autos (`…/fault-catalog`).

## Wann etwas erscheint, und der Reiter *Allgemein*

**`place`.** Knöpfe (`buttons`) und Downloads des Dienstes (`downloads`) stehen standardmäßig auf der Kachel, und die Kachel hat Platz für EINE Zeile. Was selten gebraucht wird, gehört stattdessen in den Reiter *Allgemein* der Einstellungsseite: `"place": "settings"` (bis zu **sechs** Knöpfe; bei Downloads gilt die bisherige Grenze). Abmelden, die Anmeldung ändern, Daten löschen, ein Gesamtexport - nichts davon braucht Platz auf der Kachel. Ein dritter Ort, `"place": "row"`, ist für einen Knopf, der nur an den Zeilen einer Tabellenseite sitzt (`row_buttons`, auch `<Paket-Id>:<Knopf-Id>` von der Seite einer Integration): er steht weder auf der Kachel noch in den Einstellungen, zählt in keine der beiden Grenzen (die Gesamtzahl 9 bleibt) und braucht eine Route des Dienstes (`action`); er ist nie ein `command`. Eine ältere App kennt `row` nicht und setzte den Knopf auf die Kachel: ein solches Paket setzt `min_app` "0.8.22".

**`when`.** Ein Knopf oder Download erscheint nur, solange seine Bedingung gilt - auf der Kachel und auf der Einstellungsseite. Eine Bedingung ist EIN Test oder eine Liste von bis zu fünf (alle müssen gelten):

| Test | gilt, wenn |
|---|---|
| `{"setup": "done"}` / `{"setup": "open"}` | die Einrichtung fertig ist (siehe unten) / noch offen ist |
| `{"token": true}` / `{"token": false}` | das Plugin ein Token hat / keines hat |
| `{"key": "account", "set": true}` | die Einstellung ausgefüllt ist (ein Schalter: an); `"set": false` = leer (ein Schalter: aus) |
| `{"key": "mode", "equals": "eco"}` | die Einstellung genau diesen Wert hat (ein Schalter: `true` / `false`) |
| `{"key": "mode", "not": "eco"}` | die Einstellung alles außer diesem Wert ist (eine leere zählt) |
| `{"key": "mode", "in": ["eco", "sport"]}` / `{"key": "mode", "not_in": [...]}` | die Einstellung einer dieser Werte ist (bis zu 12) / keiner davon |
| `{"key": "features", "has": "map"}` | das Kästchen `map` einer `multiselect` angekreuzt ist |
| `{"downloaded": true}` / `{"downloaded": "install.zip"}` | die App ein Paket oder eine Datei dieses Plugins für dieses Auto herausgegeben hat (irgendeins, oder genau dieses); `false` = noch keins |

Die Tests auf eine Einstellung (`equals`, `not`, `in`, `not_in`, `has`, `set`) sind dieselben wie in `show_if` (siehe *Bedingungen* oben); die bisherigen Formen bleiben unverändert. Ein Car Assistant, der `not`, `in`, `not_in` oder `has` nicht kennt, verwirft einen solchen Knopf wie jede `when`, die er nicht lesen kann - ein Plugin, das auch dort funktionieren muss, bleibt bei `equals` und `set`.

Typisch: *Abmelden* mit `"when": {"key": "account", "set": true}` und *Anmelden* mit `"set": false` - das Plugin macht `account` zu einem `value`-Feld und schreibt es nach der Anmeldung (`PUT .../plugin-settings`). Eine `when`, die nicht gelesen werden kann (unbekannter Schlüssel, falsche Form), lässt die App den **Knopf verwerfen** - er wird nie stattdessen gezeigt. Ein versteckter Aktions-Knopf wird auch nicht ausgeführt (die Seite sagt, dass er gerade nicht verfügbar ist).

**Wann die Einrichtung als fertig zählt (`setup.done_when`).** Ohne sie ist die Einrichtung fertig, wenn die Anleitung oder der Ablauf zu Ende ist. `done_when` ist eine `when` (die Tests `token` und `key`, nicht `setup`), die **zusätzlich** gelten muss: `"done_when": [{"token": true}, {"key": "status", "equals": "connected"}]`. Solange die Einrichtung nicht fertig ist, ist der Hauptknopf der Kachel die Einrichtung (benannt durch `setup.title`, je Sprache in `setup.l10n`); sobald sie fertig ist, ist der Knopf weg; gilt später eine Bedingung nicht mehr (die Anmeldung schlägt fehl), kommt er wieder. `"settings_after": true` (nur mit einem `flow`) verbirgt den Knopf *Einstellungen* der Kachel, bis die Einrichtung fertig ist. Eine `done_when`, die nicht gelesen werden kann, wird übergangen: Die Einrichtung zählt dann am Ende der Anleitung als fertig, wie bisher.

**Der Reiter *Allgemein*.** Auf einer Einstellungsseite mit Reitern heißt der erste Reiter IMMER *Allgemein* - das `label`, das das Paket ihm gab, wird nicht benutzt (seine `id` bleibt, ein Link darauf funktioniert weiter). Er ist das Zuhause für alles rund um die Einstellungen, von oben nach unten: die Einrichtungsanleitung, **Aktionen** (die Knöpfe mit `place: "settings"`, die gerade erscheinen), die Einstellungen des ersten Reiters, **Dateien fürs Auto** (die `files`, die `bundles` und die Downloads mit `place: "settings"`), das **Protokoll**, der Eintrag in der Leiste, das Fenster **Token** (das Verbindungs-Token, für Administratoren lesbar, und *Neues Token*) und *Deinstallieren*. Ohne Reiter ist es eine Seite mit denselben Karten: eine Seite bei wenigen Einstellungen, Reiter bei vielen.

**Versionen von Dateien.** Ein Eintrag in `files` oder `bundles` kann `version` (was das Plugin anbietet; bis zu 20 Zeichen: Buchstaben, Ziffern, `.`, `_`, `+`, `-`) und `installed` (der `key` einer `value`-Einstellung - oder einer mit `service_writable` -, in der das Plugin meldet, was auf dem Auto liegt) tragen. Die App zeigt *Bereit 1.4* und *Auf dem Auto 1.2* und eine Marke: *Update bereit*, *Aktuell* oder *Das Auto hat eine neuere*; Zahlen werden als Zahlen verglichen (1.10 ist neuer als 1.9); was vor der ersten Ziffer steht, spielt keine Rolle (`v8` = `V8` = `Build 7` ist 8 / 7; `V1.23` = `1.23`). Eine `version` darf einzelne Leerzeichen enthalten (`Build 7`), bis zu 20 Zeichen. Ohne `installed` wird nur die Version gezeigt. Die Version gehört nicht zu dem, was ein Administrator freigibt. Jede Datei braucht auf der Karte drei Zeilen: ihren Titel mit den Marken daneben (die oben genannte und, bei einem Paket mit der Verbindungsdatei, *Einstellungen seitdem geändert - neu laden*, wenn die Einstellungen nach dem letzten Download geändert wurden), EINE Zeile Fakten (Name, Größe, *Bereit*, *Auf dem Auto* und **wann zuletzt etwas herausgegeben wurde**: *Zuletzt geladen 3 · 24.11.2026 14:03*; bei einem Plugin, das nicht melden kann, was auf dem Auto liegt, wird die nächste Version damit verglichen) und den Knopf unten rechts: *Herunterladen* beim ersten Mal, danach *Neu herunterladen*. Die Prüfsumme und die Einträge eines Bundles stehen auf der Freigabeseite, nicht auf dieser Karte. Ein Bundle mit der Verbindungsdatei (`connection_file_to`) wird gleich auf der Karte gebaut, wenn die Datei kein Token enthält oder die App das Token behält (sie behält das jedes Plugins, verschlüsselt); sonst baut es die Einrichtungsanleitung, und die Karte sagt das.

**Ein Plugin ohne Token.** Ein Plugin ohne Dienst, dessen Verbindungsdatei kein `{token}` hat (nur Einstellungen, nichts Geheimes) oder das `"setup": {"token": false}` sagt, hat kein Token: Die feste Anleitung lässt den Token-Teil weg (Schritt 2 ist nur die Einstellungen), es wird kein Token gemacht, der Reiter *Allgemein* zeigt keine Token-Karte und die Installationsseite keine Token-Zeile. Auch ein Dienst hat ein Token (das Kennzeichen gilt dort nicht) - außer das Paket sagt **`"service": {"token": false}`** (siehe *Ein Dienst ohne Token* unten). Bei so einem Plugin kann `done_when` das Token nicht prüfen; `{"downloaded": true}` sagt, dass die Einrichtung fertig ist, sobald das Paket herausgegeben wurde.

**Ein Dienst ohne Token (`service.token: false`).** Ein Plugin mit Dienst, das nie mit Car Assistant spricht - es liest nichts aus der Plugin-API und schickt nichts dorthin (zum Beispiel ein Dienst, der nur seine eigene Seite und seine Dateien fürs Auto bereithält) - sagt `"service": {"token": false}`. Dann: Die App macht **kein Token** (ein altes wird widerrufen, wenn ein Paket mit `token: false` installiert oder aktualisiert wird), der Dienst bekommt **kein** `CA_API_URL` / `CA_API_TOKEN` (nur `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` und seine Einstellungen - wie eine Integration mit Dienst), der Reiter *Allgemein* zeigt keine Token-Karte, die Anleitung hat keinen Token-Schritt und die Installationsseite keine Token-Zeile (*Es braucht kein Token*). Es bleibt ein **Plugin**: der Ein/Aus-Schalter, der Debug-Schalter, die Freigabe des Dienstes, Einstellungen, Downloads und Seiten funktionieren wie bisher. Was nur mit Token geht, wird **beim Einlesen abgewiesen**: eine Anbindungsdatei mit `{token}`, ein Bundle mit `connection_file_to`, eine öffentliche Route mit `token_header`, `tiles`, ein Ablaufschritt vom Typ `token` und Einstellungen, die der Dienst selbst schreibt (`value`-Felder, `service_writable`). `capabilities` bleiben möglich (die App ruft dort den Dienst auf). Das Kennzeichen gehört zu dem, was ein Administrator freigibt: eine neue Version, die es hinzufügt oder entfernt, braucht eine neue Freigabe.

**Ein Knopf, der einen Schritt des Ablaufs öffnet.** `{"id": "login", "label": "Anmeldung ändern", "step": "login", "place": "settings"}` öffnet den Schritt `login` aus `setup.flow` noch einmal - der natürliche Weg, eine Anmeldung ohne eigene Seite zu ändern. Eine Schritt-Kennung, die der Ablauf nicht hat, lässt den Knopf wegfallen.

**Was die Installationsseite über ein Paket sagt, das nichts sagt.** `"interfaces": []` (eine ausdrücklich leere Liste) heißt: *es sendet nichts an Car Assistant und liest nichts von ihm*; die Seite sagt das (und bei einem Plugin ohne Token *Es braucht kein Token*). Ein Paket ganz ohne den Schlüssel `interfaces` sagt nichts, und das sagt die Seite dann.

## Fähigkeiten (`capabilities`): was ein Plugin für die App tun kann

Ein Paket mit `service` darf sagen, dass es neben dem Senden von Daten etwas für die **App** tun kann. Der Schlüssel ist optional; ohne ihn ändert sich nichts. Heute gibt es eine Fähigkeit, **`navigate`**: Das Plugin nimmt ein Ziel entgegen und gibt es an sein Auto weiter.

```json
"capabilities": { "navigate": { "path": "/mycar/navigate", "label": "An mein Auto senden" } }
```

- **`path`** ist eine Route des eigenen Dienstes und muss unter einer Route liegen, die **nicht** `public` ist (so kann niemand von außen sie aufrufen); sonst wird die Fähigkeit ignoriert. `label` (optional, bis 40 Zeichen) ist der Name in der Liste der Seite *Karte*; ohne ihn gilt der Paketname.
- Die Seite **Karte** nennt jedes laufende Plugin des Autos, das `navigate` anbietet, **als Erstes**, vor den Navigationsdiensten, und es ist zunächst gewählt, außer unter *Einstellungen -> System -> Navigation* wurde ein Dienst bestimmt.
- Drückt jemand *Navigieren*, schickt die App `POST <path>` an den Dienst (auf `127.0.0.1`, mit den zwei Kennungs-Kopfzeilen `X-CA-Vehicle` und `X-CA-User`) und einen JSON-Körper:

```json
{ "vehicle": 3, "name": "Brandenburger Tor", "address": "Pariser Platz, Berlin", "lat": 52.516275, "lon": 13.377704, "language": "de" }
```

- Der Dienst antwortet innerhalb von 10 Sekunden: **2xx** (auf Wunsch `{"ok": true, "message": "Text für die Person"}`), wenn er das Ziel angenommen hat, sonst etwas anderes - oder `{"ok": false, "message": "..."}`; die Nachricht erscheint auf der Karte.
- Wie das Ziel zum Auto kommt, ist Sache des Plugins. Die App übergibt es nur, und nur nach einem Knopfdruck, nie von selbst. Es wird nur angeboten, solange der Dienst läuft und freigegeben ist.

Wie alles in der Schnittstelle ist das eine Ergänzung: Ein Plugin ohne `capabilities` funktioniert genau wie bisher.

## Die Anbindungskarte (*Plugins → Anbindungen*)

Eine zoombare Karte von allem, was die Plugins eines Autos tun. **Links die Plugins, in der Mitte jeder Kanal der Plugin-API, rechts der Ort, wo es ankommt** (ein Bereich der App oder eine installierte Integration, und ob es auch als Sensoren an Home Assistant geht).

![Die Anbindungskarte: Plugins, Kanäle und Orte, ein Kanal geöffnet mit Rohwert und Verlauf](screenshots/de/connections-map.png)

- **Jeder Kanal steht auf der Karte - auch die offenen.** Jedes Datenfeld, das ein Plugin senden darf (Kilometerstand, Türen, Reifendruck, Batterie ...), jede Schnittstelle (Fahrspur, Tankung, Ereignisse, freie Signale, Log, Einstellungen ...) und jede Seite einer installierten Integration ist eine Zeile in der Gruppe des Ortes, wo es ankommt. Ein Kanal, den niemand nutzt, ist **offen** (ein hohler, gestrichelter Ring - er könnte angeschlossen werden); ein Kanal, den ein Plugin **belegt hat, durch den aber noch kein Wert kam** (das Schnittstellen-Menü, die Zuordnungen des Home-Assistant-Plugins, `claims`), ist **angebunden** (ein durchgezogener hohler Ring, *noch keine Daten*); ein Kanal mit Daten hat einen Punkt (grün gerade eben, gelb innerhalb eines Tages, grau älter) und sagt, wie lange es her ist. Ein kleiner Pfeil zeigt, ob ein Plugin dort **schreiben** (nach rechts) oder **lesen** (nach links) darf. Oben steht: *n Kanäle in Benutzung, n offen*.
- **Linien.** Eine Linie je Plugin, Kanal und Richtung in der Farbe des Plugins (Pfeil nach rechts = das Plugin **schreibt**, *set*; Pfeil nach links = es **liest**, *get*). **Ab dem ersten Kontakt ist die Linie durchgehend; solange noch kein Kontakt war** (ein Kanal, den das Plugin belegt hat, durch den aber nichts kam), **besteht sie aus kurzen, getrennten Strichen** - der Pfeil zeigt trotzdem den Weg, und die Striche sagen: Die Verbindung hat noch nie wirklich stattgefunden. **Solange Daten fließen** (ein Wert in den letzten zwei Minuten), wird die Linie **grün** (nichts bewegt sich darauf; der Pfeil zeigt die Richtung). Ist im System „Bewegung reduzieren“ eingeschaltet, bleibt der Punkt weg und nur die Linie ist grün. Was angeschlossen ist, steht zuerst; die offenen Kanäle folgen darunter.
- **Zoomen und verschieben.** Das Mausrad zoomt an der Zeigerposition, Ziehen verschiebt, ein Doppelklick zoomt hinein, auf einem Touchscreen zoomen zwei Finger. Die Knöpfe zoomen heraus, zeigen alles, zoomen hinein und nutzen das **ganze Fenster** (Escape beendet). Mit der Tastatur: `+` `-` zoomen, Pfeiltasten verschieben, `0` zeigt alles.
- **Klicke irgendetwas an** - ein Plugin, einen Kanal, einen Ort oder eine Linie - und alles dazu öffnet sich unten: eine **Erklärung** (was es ist, wo es ankommt, ob ein Plugin sendet oder liest), die **Anbindungen** (wer, in welche Richtung, wie oft, wann) und die **Daten** mit **letztem Wert, Rohwert und den letzten zehn Werten mit Datum und Uhrzeit**. Ein offener Kanal erklärt, dass er offen ist. Ein zweiter Klick auf dasselbe schließt es wieder.

Auf dem Handy (schmaler Bildschirm) wird die Karte zu einer Karte je Plugin mit einer Kachel für jeden Ort, mit dem es spricht; die Signale öffnen sich direkt unter der Karte.

**Woher die Daten kommen - das Plugin muss nichts tun.** Die App merkt sich jeden erfolgreichen Aufruf eines Plugins an die Plugin-API *je Signal* (ein Feld von `POST /data`, ein freies Signal, eine Schnittstelle wie `track`, `refuel` oder eine Seite einer Integration): die Richtung, den Ort, an dem es ankommt, den letzten Rohwert samt Zeit und einen Verlauf der letzten **10** verschiedenen Werte (ein Lesen behält nur seine Zeit). Ein Wert wird nur geschrieben, wenn er sich geändert hat (oder nach 30 Sekunden), ein Plugin darf höchstens 400 Signale je Auto haben, ein Wert wird bei 2000 Zeichen gekürzt, und alles eines Plugins wird mit ihm gelöscht. Die Werte sehen nur Administratoren; die Namen und Zeiten sieht jeder, der das Plugin sehen darf. Die Werte früherer Aufrufe gibt es nicht: Die Karte füllt sich ab dem Moment, in dem diese Version läuft.

**Rohdaten.** Die Einstellungsseite eines Plugins hat *Rohdaten ansehen*: je Feld der [Plugin-API](api.de.md) der zuletzt geschickte Wert und was daraus wurde (übernommen, nicht übernommen und warum, abgelehnt) - auch die zuletzt geschickte Fahrgestellnummer. Die Werte sieht nur der Administrator; alle anderen sehen Namen, Zeiten und was daraus wurde.

**Umwandlung.** Unter *Rohdaten* bekommt jedes Feld eine Umwandlung: ein Ausdruck in [Jinja](https://jinja.palletsprojects.com/en/stable/templates/#expressions), wie in Home Assistant, aber ohne die Klammern (`value` ist, was das Plugin geschickt hat): `value | float / 1000`, `value == "X"`, `none if value == "unavailable" else value` (`none` lässt das Feld weg). Er läuft abgeschottet, nur ein Administrator schreibt ihn, er wirkt vor den üblichen Prüfungen und zeigt das Ergebnis schon beim Tippen. Für die Datenbytes eines Steuergeräts gibt es `byte(n)` (vom Ende gezählt), `bit(n)`, `signed(bytes)` und `text`; ein Text wird als Hex gelesen. Beispiele und der Weg in die Kanäle: [conversion.de.md](conversion.de.md).


## Datenverbrauch

Der Reiter **Datenverbrauch** der Plugins zeigt, wie viele Daten für das Auto hin- und hergehen: heute, die letzten 7 und 30 Tage und ein Diagramm der letzten 14 Tage, **nach Kanal getrennt** - die Plugins (was sie an die App schicken und die Antworten) und die Connectors (was die App für das Auto bei Diensten abholt) - jeweils mit dem Wert **pro 100 km** (die Daten des Zeitraums geteilt durch die Kilometer der Fahrten desselben Zeitraums; das Auto redet auch im Stand, darum gibt es für einen Zeitraum ohne Fahrt keinen solchen Wert). *Empfangen* ist, was die App bekam, *gesendet*, was sie schickte; Kopfzeilen und Inhalte werden gezählt, die Verschlüsselung von https kommt mit einigen Prozent dazu. **Nicht gezählt:** was das Auto selbst aus dem Internet lädt (Radio, Wetter, Nachrichten - es geht nicht durch die App), die aus Home Assistant gelesenen Entitäten, Kartenkacheln, Spritpreise und die anderen Helfer der App, die nicht an ein Auto gebunden sind. Die Zahlen werden jede Minute geschrieben, ein Neustart verliert höchstens eine Minute. Eine kleine Kachel **Datenverbrauch** für Home (beim Bearbeiten der Seite hinzufügen) zeigt die Woche pro 100 km; die Detailstufe fügt heute und die Aufteilung nach Kanal hinzu.

### Das Fenster *Datenverbrauch* unter Über (alle Fahrzeuge und die App selbst)

**Über -> Datenverbrauch** (eine Karte mit heute, den letzten 30 Tagen, einem kleinen Diagramm und den drei größten Verbrauchern; ihr Knopf *Details* öffnet das Fenster, und der Reiter *Datenverbrauch* eines Fahrzeugs verweist mit *Alle Fahrzeuge und die App selbst* dorthin) zeigt, was durch DIESE App läuft - für die ganze Installation. Reiter: **Übersicht** (ein Zeitraum - heute, 7 Tage, 30 Tage, dieser Monat -: empfangen, gesendet, gesamt, Aufrufe, die Daten **pro 100 Entfernungseinheiten** - pro 100 km oder pro 100 mi, wenn die App Meilen zeigt - und die Strecke aller Fahrten des Zeitraums; die Aufteilung zwischen den Plugins und der App selbst; ein Diagramm je Tag und eines für die letzten 12 Monate), **Nach Plugin** (jedes Plugin mit seinem Namen aus dem Manifest, das Fahrzeug, Größen, Aufrufe, Anteil und sein Wert pro 100 Entfernungseinheiten, gerechnet mit den Kilometern SEINES Fahrzeugs), **Nach Fahrzeug**, **Nach Aufruf** (die Aufrufe der Plugin-API, die größten zuerst, über alle Fahrzeuge) und **App selbst** (Seiten und ihre Aufrufe, Stilvorlagen, Skripte und Bilder, was durch den Proxy zu den Diensten von Plugins läuft, der Rest: Gesundheitsprüfung, MCP, Aufrufe der Plugin-API ohne Fahrzeug). *Empfangen* ist, was die App bekam, *gesendet*, was sie schickte - Kopfzeilen und Inhalte wie auf der Leitung, ohne die Verschlüsselung von https.

**Was NICHT gezählt wird:** was das Fahrzeug selbst aus dem Internet lädt (Radio, Wetter, Nachrichten), die aus Home Assistant gelesenen Entitäten, Kartenkacheln, Spritpreise und die übrigen Helfer der App, die an kein Fahrzeug gebunden sind; ein Aufruf, der abgelehnt wird, bevor er die Plugin-API erreicht (falsches Token). Die Zahlen werden jede Minute geschrieben (ein Neustart verliert höchstens eine Minute) und 400 Tage aufbewahrt.

**Das Anfrageprotokoll** (Reiter *Anfragen*): eine Zeile für jeden Aufruf der Plugin-API und eines Plugin-Dienstes - Zeit, Fahrzeug, Plugin, Methode, die Route als **Vorlage** (`POST /data`, nie eine echte Nummer), Status, Bytes hinein und hinaus, Millisekunden. Es enthält nie einen Inhalt, eine Abfrage, ein Token oder eine Position. Es wird **3 Tage und höchstens 5000 Zeilen** aufbewahrt (ältere Zeilen werden beim Schreiben der Zahlen entfernt). Der Reiter filtert nach Plugin und Statusklasse und zeigt 50 Zeilen je Seite. Ein **Administrator** kann das Protokoll ausschalten (es ist standardmäßig an; die Zähler hängen nicht davon ab) und mit *Protokoll leeren* löschen. Dasselbe Protokoll kann ein Assistent mit dem MCP-Werkzeug `list_traffic_log` lesen ([MCP](mcp.de.md)). Nichts davon verlässt die App.
