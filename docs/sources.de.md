# Quellen und Pakete

[🇬🇧 English](sources.md) · 🇩🇪 Deutsch

Eine **Quelle** ist ein Ort, aus dem Pakete (Integrationen und Plugins) angeboten werden: ein GitHub-Repository oder eine beliebige https-Adresse, die dieselben Dateien liefert. Die Liste der Quellen ist **eine Liste für den ganzen Server** (*Integrationen / Plugins → Quellen*). *Hinzufügen* und *Verwalten* gelten je Fahrzeug. Willst du ein eigenes Paket anbieten? [Dein Plugin teilen](publish.de.md) zeigt es Schritt für Schritt.

Eine Quelle wird gelesen, wenn du sie hinzufügst, *Liste aktualisieren* oder *Nach Updates suchen* drückst, ein Paket oder sein Update-Fenster (Changelog) öffnest, es installierst oder aktualisierst - und ohne dein Zutun von der täglichen Suche nach Updates (an, bis du sie unter *Einstellungen → System → Updates* abschaltest) und wenn nach einem neuen Auto die Seite *Was willst du nutzen?* aufgeht. Gelesen werden nur Beschreibungen, und **aus einem Paket wird nichts ausgeführt** - mit zwei Ausnahmen, die du selbst freigibst: der Dienst eines Pakets ([plugins.de.md](plugins.de.md#plugins-mit-dienst)) und die `custom.js` / `custom.css`, die ein Paket für seine eigenen Seiten mitbringt (mit dem Installieren gibst du sie frei; das Skript läuft im Browser aller, die diese Seiten öffnen, siehe [plugins.de.md](plugins.de.md#dateien-eines-pakets-downloads-ohne-dienst)). Ein Paket mit Dienst ist ein lesbarer Ordner plus `package.zip`, und der Index nennt seine `sha256`.

## Ordnerregel

```
index.json                  (optional, reserviert)
integrations/
  index.json                die Liste aller Integrationen dieser Quelle
  <id>/plugin.json          ein Ordner je Integration – der Ordnername ist die id
plugins/
  index.json                die Liste aller Plugins dieser Quelle
  <id>/plugin.json          ein Ordner je Plugin
vehicles/                   (optional)
  index.json                die Liste der Autos dieser Quelle
  <id>.zip                  ein Fahrzeug-Backup je Auto
```

Der erste Ordner trennt Integrationen und Plugins. Eine Quelle kann beliebig viele Pakete anbieten (ein Index wird bis 200 Einträge gelesen).

**Autos (optional).** `vehicles/index.json` listet Fahrzeug-Backups mit denselben Schlüsseln (`id`, `name`, `description`, `version`; die Liste darf `{"vehicles": [...]}`, `{"packages": [...]}` oder eine nackte Liste sein). Jede `vehicles/<id>.zip` ist eine Datei, die mit *Dieses Fahrzeug sichern* entstanden ist (bis 25 MB). Angeboten werden die Autos dort, wo man ein Auto anlegt (Karte *Autos aus deinen Quellen*); eine Datei wird erst geholt, wenn du *Wiederherstellen* drückst.

### `index.json` (eine je Art)

```json
{
  "packages": [
    { "id": "example-plugin", "name": "Example plugin", "description": "Kurzer Text", "version": "1" }
  ]
}
```

- `id` – Kleinbuchstaben, Ziffern, `-`, `_` (2–41 Zeichen); **muss dem Ordnernamen entsprechen**.
- `name`, `description`, `version` – erscheinen unter *Hinzufügen*; eine höhere `version` als die installierte bietet ein **Update** an. `icon` (optional) – ein Name aus dem Icon-Satz ([icons.de.md](icons.de.md)): das Icon der Kachel, noch vor der Installation. Nimm dasselbe `icon` in der `plugin.json` des Pakets.
- Versionen werden als Zahlen verglichen (`1.10` ist neuer als `1.9`).
- **`dev_only`** (optional, nur im Index-Eintrag): `true` bietet das Paket NUR im Developer-Add-on an; die veröffentlichte App lässt den Eintrag weg, als gäbe es ihn nicht. Zusammen mit einem `min_app` angeben, das nur das Developer-Add-on erreicht (seine Nummer zählt weiter als das Release: `0.8.1.1` ist neuer als `0.8.1`): `min_app` hält auch eine ältere veröffentlichte App fern, die `dev_only` noch nicht kennt.
- **`min_app`** (optional, auch in der `plugin.json` des Pakets, **in beiden derselbe Wert**): das älteste Car Assistant, auf dem das Paket läuft, als Zahl wie `"0.7.22"`. Gib es an, sobald ein Paket etwas braucht, das mit einer bestimmten Version von Car Assistant kam (ein neuer Schlüssel des Manifests, eine neue Art von Seite) – dann **bietet eine ältere Installation das Update nicht an und installiert das Paket nicht**: die Kachel unter *Hinzufügen* hat einen abgeblendeten Knopf *Installieren*, der *Braucht Car Assistant 0.7.22 oder neuer.* sagt, wenn die Maus darauf ruht, ein Update bleibt aus Liste, Hinweis und Zähler heraus, und ein neues Paket wird unten in der Seitenleiste nicht gemeldet, bis Car Assistant selbst aktualisiert ist (ein Aufruf von Hand wird ebenfalls abgelehnt). Die Zahlen werden als Zahlen verglichen, und das Developer-Add-on zählt weiter als sein Release (0.7.22.3 ist neuer als 0.7.22) – ein Paket für das nächste Release lässt sich dort zuerst ausprobieren. `tools/check_source.py` findet ein `min_app`, das zwischen Index und Paket abweicht. Ein Paket **ohne** `min_app` läuft auf jeder Version und wird wie bisher angeboten und installiert – Pakete anderer, die vor dem Schlüssel geschrieben wurden, funktionieren unverändert weiter; nur Pakete, die wirklich etwas Neueres brauchen, tragen ihn (unsere tun es).

### `plugin.json`

Die Beschreibung eines Pakets, siehe [plugins.de.md](plugins.de.md) (id, name, version, description, author, homepage, settings). Der Ordner bestimmt die Art (Integration oder Plugin); `id` muss dem Ordnernamen entsprechen.

## Fehlersuche

- Das Paket erscheint nicht: *Liste aktualisieren* unter *Hinzufügen* drücken (außer der täglichen Suche nach Updates, die standardmäßig an ist und einen Schalter unter *Einstellungen → System → Updates* hat, wird von selbst nichts gelesen). Eine Quelle ist ein Repository für Integrationen und Plugins zugleich; es darf `integrations/`, `plugins/` oder beides enthalten – ein fehlender Ordner ist in Ordnung. Die `index.json` der Art muss das Paket auflisten.
- Jedes Paket liegt in einem Ordner mit genau seiner `id` (`plugins/<id>/plugin.json`). Eine id nutzt nur Kleinbuchstaben, Ziffern, `-` und `_` (2-41 Zeichen); alles andere wird ausgelassen, der Grund steht an der Quelle.
- Ein privates Repository braucht einen Token (Lesezugriff auf Inhalte).
- Der Index darf `{"packages": [...]}` oder eine nackte Liste sein. Eine Wurzel-`index.json` mit `{"name": "..."}` gibt der Quelle ihren Namen.

## Ablauf

1. **Quellen** – Adresse eines Repositorys eintragen; ein privates Repository braucht einen *Zugangsschlüssel* (ein Token mit Leserecht), der auf dem Server bleibt.
2. **Hinzufügen** (je Fahrzeug) – die Pakete aller Quellen, eines antippen zeigt die Beschreibung, dann *Installieren*.
3. **Verwalten** (je Fahrzeug) – Einstellungen, *Nach Updates suchen* (liest die Quellen und markiert Kacheln mit neuerer Version) und *Update* auf so einer Kachel (es öffnet [das Update-Fenster](#ein-paket-aktualisieren)), der Schalter auf einer Kachel (Plugins *Läuft* / *Gestoppt*, Integrationen *An* / *Aus*), *Deinstallieren*.

Ein Paket, das **ohne Quelle** installiert wurde (aus einer Datei), zeigt auf seiner Karte *ohne Quelle* und steht unter *Hinzufügen* als *Installiert · ohne Quelle* – es wird nicht ein zweites Mal angeboten. Bietet eine Quelle eine **neuere** Version davon an, bekommt es ein *Update* wie jedes andere und gehört danach zu dieser Quelle (Einstellungen, Token und Zustand bleiben). Bietet eine Quelle **genau dieselbe** Version an, zeigt die Karte einen hellen Knopf *Mit Quelle verknüpfen*: er verknüpft das Paket nur mit dieser Quelle (seine nächsten Updates kommen von dort) - sonst ändert sich nichts, es wird nichts geladen. Eine Quelle mit älterer Version ändert nichts.

**GitHub und sein Limit.** Eine öffentliche GitHub-Quelle wird von `raw.githubusercontent.com` gelesen, das kein solches Kontingent hat. Die **API** von GitHub erlaubt nur 60 anonyme Anfragen pro Stunde und Internetadresse – für alle hinter dieser Adresse – und wird für eine Quelle mit Zugangsschlüssel benutzt (der Schlüssel hebt das Limit auf 5000) sowie von anderen Add-ons und Werkzeugen in deinem Netz. Car Assistant behält jede gelesene Datei samt dem ETag, den der Server nannte: noch einmal fragen kostet nichts (der Server antwortet „nicht verändert“), eine Datei, die vor weniger als zehn Minuten gelesen wurde, wird nicht erneut erfragt, und ist das Limit erreicht oder die Verbindung weg, zeigt die Liste, was vorher bekannt war, und sagt das (*die Quelle hat nicht geantwortet ... die Liste ist so, wie sie vorher bekannt war*) – am Zugangsschlüssel liegt es nicht; später noch einmal versuchen.

Eine Quelle lässt sich nur löschen, wenn **kein daraus installiertes Paket** mehr vorhanden ist.

## Ein Paket aktualisieren

Eine Kachel, deren Quelle eine neuere Version anbietet, sagt **Update verfügbar: v1.2.0**. Tippe auf diese Zeile - oder auf *Aktualisieren* - und es öffnet sich ein Fenster, wie beim Update in Home Assistant:

<img src="screenshots/de/update-window.png" alt="Das Update-Fenster eines Pakets" width="320">

- die **installierte** und die **verfügbare** Version und die Quelle, aus der das Update kommt,
- **Neuigkeiten**: der Changelog des Pakets, im Fenster scrollbar,
- *Abbrechen* und *Jetzt aktualisieren*. Vor *Jetzt aktualisieren* wird nichts aktualisiert, und von allein nie – außer ein Administrator hat *Gefundene Updates automatisch installieren* eingeschaltet ([Handbuch](guide.de.md#updates)).

Der Changelog wird gelesen, **wenn das Fenster aufgeht** (eine kleine Textdatei, zehn Minuten behalten wie jede Datei einer Quelle) - nie vorher und nie im Hintergrund. Ein Paket ohne Changelog sagt *Für dieses Paket ist kein Changelog vorhanden.* Hat der Changelog keinen Eintrag zur neuen Version, sagt das Fenster es, und ist die Quelle nicht erreichbar, steht dort, dass der Changelog nicht geladen werden konnte - das Update bleibt möglich. Ein Paket mit Dienst sagt, dass die Freigabe vom Installieren auch für die neue Version gilt; ein Paket, das noch auf seine erste Freigabe wartet, wird zuerst geprüft (*Prüfen und freigeben*) und hat kein Update-Fenster. Das Fenster ist auf der Seite Integrationen und auf der Seite Plugins dasselbe.

**Während es aktualisiert.** *Jetzt aktualisieren* verlässt die Seite nicht: Die Knöpfe weichen einem **Balken**, der sagt, wie weit das Update ist, mit dem Schritt, in dem es steckt - *Neue Version wird gelesen*, *Paket wird geladen* (mit den Megabyte, die schon da sind, bei einem Paket mit Dateien oder Programm), *Dateien werden geprüft und entpackt*, *Wird gespeichert*, *Neue Version wird gestartet* - danach wird die Seite neu gelesen, mit der Meldung. Der Balken zeigt, was das Update wirklich tut, keinen Zeitgeber: Er geht nie zurück und erreicht 100 % erst, wenn das Update fertig ist. Das Fenster lässt sich nicht schließen, solange es arbeitet. Schlägt ein Update fehl, bleibt der Balken stehen und wird rot, und die Seite sagt, warum. Wie weit es ist, kann nur fragen, wer aktualisieren darf.

## Der Changelog eines Pakets

Lege eine `CHANGELOG.md` neben die `plugin.json` eines Pakets; das Update-Fenster zeigt sie.

```
plugins/mein-plugin/
  plugin.json
  CHANGELOG.md          der Text (auch für jede Sprache ohne eigene Datei)
  CHANGELOG.de.md       optional: eine Datei je Sprache, CHANGELOG.<code>.md - die der Sprache der Seite kommt zuerst
```

Schreibe ihn in Abschnitten je Version, die neueste zuerst:

```markdown
## 1.2.0 - 2026-11-27
### Neu
- Eine Vorhersage für die **nächsten drei Tage** auf der Kachel
### Behoben
- Die Kachel zeigte um Mitternacht den falschen Tag

## 1.1.0 - 2026-10-30
- Windgeschwindigkeit auf der Kachel
```

- Das Fenster zeigt nur, **was für die Person neu ist**: die Abschnitte, die neuer sind als die installierte Version (Zahlen werden als Zahlen verglichen: `1.10` ist neuer als `1.9`). Eine Überschrift nennt ihre Version mit der ersten Zahl - `1.2.0`, `v1.2`, `[1.2.0] - 2026-11-27`, `Version 1.2` -; ein Abschnitt ohne Version (*Unreleased*) wird nicht gezeigt. Ein Text, der nicht in Abschnitten je Version steht, wird als Ganzes gezeigt.
- Es ist **Text**: Überschriften, Listen, Absätze, `Code`, **fett** und *kursiv*. Ein Link oder ein Bild zeigt nur seine Worte, und HTML wird als Text gezeigt - es läuft also nichts: Ein Changelog kommt aus einer Quelle - dem Ort eines anderen - und kann weder einen Link noch Code auf die Seite bringen. Sehr lange Texte werden gekürzt (etwa 24.000 Zeichen).
- Die Datei wird gelesen wie jede andere Datei einer Quelle (ein öffentliches GitHub-Repository: `raw.githubusercontent.com`, kein Kontingent). Die Kopie der Standardquelle, die mit der App kommt, enthält die Changelogs auch; eine Datei, die der Kopie fehlt, wird beim Öffnen des Fensters aus der Quelle gelesen.
- `python tools/check_plugin.py` und `python tools/check_source.py` geben Hinweise (keine Fehler), wenn ein Paket keinen Changelog hat, nur eine Datei einer Sprache, keine Abschnitte je Version oder keinen Abschnitt für seine aktuelle Version.
- Ein Paket ohne Changelog (ein älteres) sagt das einfach im Fenster - nichts geht kaputt.

## Eine Quelle aktuell halten

Deine eigenen Plugins und Integrationen gehören in eine **Quelle** für sich - ein Repository mit einem Ordner je Paket - und **nicht** in einen Fork der App: Ein Fork mit deinen Paketen läuft bei jedem Release von der App weg und muss von Hand nachgezogen werden. Eine Quelle bleibt von der App unabhängig, und die App behält sie im Blick:

- `python tools/check_source.py <Ordner der Quelle>` liest jedes Paket so, wie **diese** Version der App es liest (dieselbe Prüfung wie `tools/check_plugin.py`), vergleicht die Verzeichnisse mit den Ordnern (IDs, Versionen, Prüfsummen) und schaut sich die Fahrzeugdateien an. Fehler enden mit Exit-Code 1, Hinweise (ein Tippfehler in einem Schlüssel, ein fehlendes Symbol oder eine fehlende Übersetzung) werden nur ausgegeben.
- Der wiederverwendbare Workflow `.github/workflows/check-source.yml` im Repository der App führt sie auf einer Quelle aus. Kopiere [`docs/examples/source-ci.yml`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml) nach `.github/workflows/check.yml` deiner Quelle: Bei jeder Änderung **und jeden Montag** wird die ganze Quelle gegen die neueste App geprüft, du hörst also von einem Paket, das nicht mehr passt, ohne nachsehen zu müssen. Die Prüfung liegt in der App, ist also immer so neu wie die App; eine private Quelle kann sie ebenfalls nutzen. Um gegen eine feste Version zu prüfen, füge `with: {app-ref: v0.5.24}` hinzu.
- Eine Quelle für alles, was zusammengehört (die öffentliche für Pakete, die jeder nutzen darf, eine **private** für Persönliches und Autospezifisches - nie öffentlich), ein Ordner je Paket. Ein Paket, das zu einem eigenen Projekt wächst (eigener Verlauf, eigene Releases und Hilfen), darf in ein eigenes Repository ziehen; die Quelle führt es dann nur auf.

## Werkseinstellung

Nach einem frischen Start ist die erste Quelle das Paket-Repository des Projekts, [ha-car-assistant-sources](https://github.com/Matze89x/ha-car-assistant-sources) – dort stehen auch die Anleitungen für eigene Pakete. Sie lässt sich löschen (wenn nichts daraus installiert ist) und mit *Standardquelle wiederherstellen* zurückholen.

### Die Standardquelle kommt mit der App

Eine Kopie der Standardquelle – ihre Pakete und die drei Demo-Autos (Verbrenner, Elektro, Plug-in-Hybrid) – kommt **mit jeder Version der App** (`carassistant/app/carassistant/stdsource/`, gemacht von `tools/sync_stdsource.py`, in der Developer-App und im Release gleichermaßen). Bis sie zum ersten Mal von GitHub gelesen wurde (das tun *Liste aktualisieren*, die tägliche Suche nach Updates, die Seite *Was willst du nutzen?* und *Nur mal ansehen*), werden Liste und Pakete aus dieser Kopie gelesen: Ein frischer Start braucht keine Verbindung und kein Kontingent. Das Lesen von GitHub kostet bei einer unveränderten Datei nichts; was es findet, gilt von da an. Eine neuere Version der App bringt eine neuere Kopie, und ihre Liste zeigt wieder diese Kopie, bis du sie aktualisierst. Scheitert die Aktualisierung (Limit, kein Netz), bleibt die Liste, wie sie war, und die Quelle sagt es. **Die Seite *Was willst du nutzen?*** (nach dem ersten Auto und nach jedem neuen) fragt deine Quellen, wenn sie aufgeht; ohne Verbindung bleibt die Liste aus dieser Kopie (oder die bisher bekannte) mit einem Hinweis stehen, so bleibt die Seite nie hängen. Schaltest du ein Extra ein und klickst weiter, wird dessen Quelle noch einmal gefragt und das Paket frisch gelesen. Beim Demo-Auto nimmt *Nur mal ansehen* das später gebaute: das der Quelle oder das, das mit der App kam. Die erfundenen Fahrer eines Demo-Autos verschwinden wieder aus der Fahrerliste, wenn das Auto gelöscht wird.
