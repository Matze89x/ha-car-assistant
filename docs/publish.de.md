# Dein Plugin teilen

[🇬🇧 English](publish.md) · 🇩🇪 Deutsch

Du hast ein Plugin oder eine Integration gebaut, und andere könnten sie auch brauchen – für dasselbe Auto, dieselbe Wallbox, denselben Online-Dienst. Diese Seite zeigt, wie du es so weitergibst, dass jeder es aus Car Assistant heraus installieren kann, und wie du es aktuell hältst. Du brauchst ein kostenloses GitHub-Konto; git musst du nicht kennen.

> **Kurz gesagt:** Lege das Paket in eine **Quelle** von dir – ein GitHub-Repository –, prüfe sie mit `tools/check_source.py` und sag den Leuten die Adresse. Nichts braucht unsere Freigabe, und es läuft mit jedem Car Assistant. Der Aufbau einer Quelle steht unter [Quellen und Pakete](sources.de.md); wie man ein Paket schreibt, steht unter [Hier anfangen](start-here.de.md) und unter [Plugin mit einem KI-Assistenten schreiben](plugin-ai.de.md).

## Drei Wege, ein Paket weiterzugeben

| Weg | Gut für | Was die anderen brauchen |
|---|---|---|
| **Eine öffentliche Quelle** auf GitHub | alle; Updates, ein Changelog, Plugins mit Dienst | die Adresse deines Repositorys |
| **Eine private Quelle** | Familie, Freunde, deine eigenen Autos | die Adresse und einen schreibgeschützten *Zugangsschlüssel* von dir |
| **Eine einzelne Datei** | ein Plugin ohne Dienst oder eine Integration, einmalig | die Datei: *Hinzufügen → Datei installieren* |

Ein Plugin **mit Dienst** (ein eigenes Programm) kann nur aus einer Quelle kommen: Die App prüft seine Prüfsumme gegen die Liste der Quelle, und ein Administrator muss es lesen und freigeben ([warum](plugins.de.md#plugins-mit-dienst)).

## Bevor du es teilst

1. Es funktioniert: Du hast es mit `tools/plugin_dev.py` ausprobiert ([Hier anfangen](start-here.de.md)) – und ein Plugin, das Fahrten aufzeichnet, hat Fahrten gemacht, die du dir angesehen hast ([Fahrten und Zündung](plugin-ai.de.md#fahrten-und-zündung)).
2. `python tools/check_plugin.py <Ordner>` findet nichts.
3. **Nichts Privates liegt im Ordner:** kein Passwort, kein Token, kein Schlüssel, keine FIN, keine Position deines eigenen Autos, keine Adresse. Wer das Plugin installiert, tippt sein eigenes Login auf dessen Einstellungsseite ein.
4. Die `plugin.json` sagt in einem Satz, was das Paket tut (`description`), wer es gemacht hat (`author`), wo man dich findet (`homepage`: die Adresse deines Repositorys) und welches `icon` es hat ([Icons](icons.de.md)). Deutsche Texte der Kachel kommen in `l10n`.

## Die Quelle auf GitHub anlegen

**1. Das Repository.** Auf github.com: *New repository*, ein Name (zum Beispiel `my-car-assistant-source`), **Public**, *Add a README file* ankreuzen.

**2. Der Ordner deiner Quelle.** In einer Kopie dieses Repositorys ([was du brauchst](start-here.de.md#was-du-brauchst)) legt `tools/new_plugin.py` ein Paket an und schreibt seine Zeile in die Liste der Quelle:

```
python tools/new_plugin.py my-plugin --out my-source
```

Ein Paket, das du schon hast, kommt an dieselbe Stelle: `my-source/plugins/<id>/plugin.json` – der Ordner heißt wie die `id` – und eine Zeile in `my-source/plugins/index.json`. Eine Integration kommt genauso unter `integrations/` ([die Ordnerregel](sources.de.md#ordnerregel)).

**3. Ein Plugin mit Dienst** wird als Zip weitergegeben. Das baut `package.zip` (jedes Mal gleich) und schreibt seine Prüfsumme in die Liste:

```
python tools/build_plugin_package.py my-source my-plugin
```

**4. Prüfe die ganze Quelle,** so, wie die App sie liest. Sie muss ohne Fehler enden:

```
python tools/check_source.py my-source
```

**5. Lege die Dateien ins Repository.** Für eine kleine Quelle genügt der Browser: Öffne dein Repository, *Add file → Upload files*, ziehe die Ordner `plugins` (und `integrations`) aus `my-source` hinein, *Commit changes*. Mit git:

```
git clone https://github.com/<du>/<repository>.git
```

Kopiere die Ordner aus `my-source` in den Klon, dann:

```
cd <repository>
git add .
git commit -m "My plugin 1.0"
git push
```

**6. Sieh es dir so an, wie die App es tut.** Öffne `https://raw.githubusercontent.com/<du>/<repository>/HEAD/plugins/index.json` in einem Browser. Er muss deine Liste zeigen: Die App liest genau diese Adressen, vom **Standard-Branch** des Repositorys. Ein `404` heißt: Die Datei liegt nicht auf diesem Branch, das Repository ist privat oder der Ordner heißt falsch.

## Den Leuten die Adresse sagen

Die Adresse einer Quelle ist die des Repositorys, ohne etwas nach seinem Namen – kein Branch, kein Ordner: `https://github.com/<du>/<repository>`. In Car Assistant öffnest du *Plugins*, dann *Hinzufügen*: Die Kachel **Quelle hinzufügen** nimmt sie auf; dann **Liste aktualisieren**, auf das Plugin tippen und *Installieren*. Ein Plugin mit Dienst wartet auf die Freigabe eines Administrators (*Verwalten → Prüfen und freigeben*). Andere `https`-Adressen, die dieselben Dateien liefern, gehen ebenso (zum Beispiel GitHub Pages), solange sie öffentlich sind.

Ein Beitrag in einem Forum genügt:

> Quelle für das Beispielauto: `https://github.com/du/my-car-assistant-source` – in Car Assistant: *Plugins → Hinzufügen → Quelle hinzufügen*.

Was du hochlädst, erscheint nach ein paar Minuten: Eine Datei, die die App in den letzten zehn Minuten gelesen hat, wird nicht noch einmal angefragt, und auch GitHub hält Dateien einen Moment vor.

## Was außer dem Paket ins Repository gehört

- Eine **README** für Leute, die das Repository finden: was jedes Paket tut und für welches Auto oder welchen Dienst, was es an Car Assistant sendet und was es liest, welche Adressen ein Dienst kontaktiert (dieselben wie `connects` in seiner `plugin.json`), wie man es einrichtet und wen man fragt. Sag klar, dass es nicht von einem Hersteller gemacht oder freigegeben ist.
- Eine **Lizenzdatei** – wähle eine bewusst (GitHub bietet beim Anlegen der Datei eine Liste an). Die Hilfsbibliothek `carassistant_sdk.py`, die `tools/new_plugin.py` in einen Dienst kopiert, stammt aus diesem Repository und steht unter dessen Lizenz, der GPL-3.0 ([LICENSE](https://github.com/Matze89x/ha-car-assistant/blob/main/LICENSE)).
- Eine **`CHANGELOG.md`** neben jeder `plugin.json`: Das Update-Fenster zeigt sie ([so geht's](sources.de.md#der-changelog-eines-pakets)).

## Updates

1. Erhöhe `version` in der `plugin.json` **und** in der Liste `index.json` – eine höhere Zahl als die installierte bietet ein *Update* an; die Zahlen werden als Zahlen verglichen (`1.10` ist neuer als `1.9`).
2. Schreibe einen Abschnitt `## 1.2.0 - 2026-12-04` in die `CHANGELOG.md`: Die Leute lesen ihn im Update-Fenster, bevor sie auf *Jetzt aktualisieren* drücken.
3. Ein Plugin mit Dienst: Baue `package.zip` neu, damit seine Prüfsumme in der Liste die neue ist.
4. `python tools/check_source.py my-source`, committen, pushen.

Die tägliche Suche nach Updates sagt den Leuten Bescheid (oder sie drücken auf *Nach Updates suchen*). Von allein aktualisiert sich nichts, außer sie schalten *Gefundene Updates automatisch installieren* ein (standardmäßig aus; nur Versionen, die nichts Neues verlangen, nie die App). Behalte den `key` einer Einstellung bei, wenn du ein Paket änderst: Unter ihm ist der Wert gespeichert, den jemand eingegeben hat.

## Eine private Quelle

Nimm ein privates Repository für Familie, Freunde oder deine eigenen Autos. Ein privates Repository wird über die Schnittstelle von GitHub gelesen, und die braucht einen **Zugangsschlüssel** – ein schreibgeschütztes Token, das auf dem Server dessen bleibt, der die Quelle hinzufügt:

1. Auf GitHub: *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token* (GitHub verschiebt diese Menüs hin und wieder).
2. **Repository access:** *Only select repositories* – deine Quelle. **Permissions:** *Contents: Read-only*. Setze ein Ablaufdatum.
3. Gib den Schlüssel der Person, der du vertraust. In Car Assistant fügt sie die Quelle hinzu und tippt den Schlüssel in das Feld *Zugangsschlüssel*; er wird nie wieder angezeigt.
4. Um den Zugriff zu entziehen, lösche den Schlüssel bei GitHub.

Behandle den Schlüssel wie ein Passwort: Er öffnet das ganze Repository zum Lesen.

## Eine einzelne Datei

Für ein Plugin **ohne Dienst** oder eine Integration genügt die Datei selbst: Sende die `plugin.json` (oder ein `.zip`, das sie in seiner Wurzel enthält, höchstens 100 kB). Die Person installiert sie mit *Plugins → Hinzufügen → Datei installieren*. Hinter so einem Paket steht keine Quelle: keine Update-Liste, kein Changelog, eine neue Version wird als neue Datei installiert.

## Eine Quelle gesund halten

Eine Quelle bleibt unabhängig von der App – **keine** Kopie (Fork) von ihr, die mit jeder Version weiter auseinanderdriften würde ([warum](sources.de.md#eine-quelle-aktuell-halten)). Kopiere [`docs/examples/source-ci.yml`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml) nach `.github/workflows/check.yml` deines Repositorys: Bei jeder Änderung und jeden Montag wird die ganze Quelle gegen das neueste Car Assistant geprüft, damit du von einem Paket, das nicht mehr passt, hörst, ohne nachsehen zu müssen.

## Was die Leute von dir erwarten

Die Leute installieren dein Paket auf ihrem Server, und ein Dienst läuft in ihrem Add-on. Verdiene dieses Vertrauen:

- **Halte den Dienst klein und lesbar.** Der Administrator liest ihn, bevor er ihn freigibt. Die Dateien eines Dienstes müssen lesbarer Text sein; Programmdateien (Binärdateien) lehnt die App dort ab.
- **Sag, was du erreichst.** Nenne jede Adresse in `connects` und in der README.
- **Ein Update behält die Freigabe.** Drückt ein Administrator auf *Update*, geht die Freigabe, die beim Installieren erteilt wurde, auf die neue Version über. Nimm also nie in ein Update auf, was die frühere Version nicht gesagt hat; nenne eine neue Adresse oder ein neues Python-Paket im Changelog.
- **Keine Geheimnisse im Repository.** Der Verlauf eines Repositorys ist öffentlich: Ein Token, das einmal in einer Datei stand, bleibt lesbar, auch wenn du die Datei löschst – widerrufe es sofort.
- **Prüfe die Nutzungsbedingungen des Anbieters,** mit dessen Dienst dein Plugin spricht. Manche verbieten jeden Zugriff außer über ihre eigene App.
- **Gib dich nicht als offiziell aus.** Benenne das Paket nach dem, was es tut („Beispielauto-Anbindung“), nimm kein Logo eines Herstellers und sag, dass du nicht verbunden bist.
- **Sag, wann du aufhörst.** Eine Zeile in der README, dass das Plugin nicht mehr gepflegt wird, hilft allen.

## Gefunden werden

Sag den Leuten die Adresse (ein Forum, eine Gruppe von Besitzern desselben Autos). Auf GitHub gib dem Repository das Thema **car-assistant-source** (das Zahnrad neben *About*): Jeder kann dann die Quellen der anderen unter `github.com/topics/car-assistant-source` finden.

**Die Standardquelle.** [ha-car-assistant-sources](https://github.com/Matze89x/ha-car-assistant-sources) kommt mit jedem Car Assistant und wird vom ersten Start an vertraut, deshalb enthält sie nur, was das Projekt selbst betreut: die Demo, das Home-Assistant-Plugin und ein paar allgemeine Pakete. Pakete anderer werden im Moment nicht hineingenommen, und ein Paket für ein bestimmtes Auto oder Gerät gehört nicht dorthin – dieselbe Regel wie für die App selbst ([Mitmachen](https://github.com/Matze89x/ha-car-assistant/blob/main/CONTRIBUTING.md)). Hältst du deines für nützlich für alle – allgemein, ohne Marke, ohne private Daten –, starte eine *Discussion* im [Projekt-Repository](https://github.com/Matze89x/ha-car-assistant) und sag, warum. Ob und wie Pakete anderer übernommen werden, entscheiden die Betreuer; ein festes Verfahren gibt es noch nicht.
