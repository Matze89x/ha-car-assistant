# Auto anbinden - der einfache Weg

[🇬🇧 English](connect.md) · 🇩🇪 Deutsch

**Du musst nichts anbinden.** Car Assistant funktioniert auch für ein Auto, das mit nichts verbunden ist: Du tippst Kilometerstand, Tankungen und Termine ein - oder fotografierst sie (siehe [Schnell eintragen](guide.de.md#schnell-eintragen-kilometerstand-und-tanken)). Eine *Anbindung* erspart dir nur das Tippen: Das Auto, eine Ladestation oder ein Dienst **sagt Car Assistant** Kilometerstand, Tankstand oder Position von selbst. Diese Seite zeigt die Wege, vom einfachsten zum anspruchsvollsten. Nichts davon geht ins Internet, außer du richtest es ein.

## Welcher Weg passt zu mir?

| Ich habe ... | Der Weg | Aufwand |
|---|---|---|
| nichts Besonderes, ich tippe | [Weg 0: keine Anbindung](#weg-0-keine-anbindung) | keiner |
| ein Auto, eine Wallbox oder einen Tracker, der **schon in Home Assistant ist** | [Weg 1: das Home-Assistant-Plugin](#weg-1-das-home-assistant-plugin) | etwa 10 Minuten, kein Code |
| ein Plugin, das jemand für mein Auto oder meinen Dienst geschrieben hat | [Weg 2: ein Plugin aus einer Quelle](#weg-2-ein-plugin-aus-einer-quelle) | etwa 5 Minuten |
| eine eigene Box, ein Skript oder einen Dienst | [Weg 3: eigene Box oder eigenes Skript](#weg-3-eigene-box-oder-eigenes-skript) | für Leute, die programmieren können |
| die Daten einer anderen App (Fuelio, ein Fahrtenbuch, eine GPX-Datei) | [ein Import](#importieren-ist-kein-anbinden) | etwa 5 Minuten |

## Wörter, die dir begegnen

- **Plugin** - die Verbindung zu einem Auto, einer Ladestation oder einem Webdienst. Es bringt Werte herein und kann Befehle zurücktragen. Ein Plugin gehört zu **einem Auto** und hat sein eigenes *Token*.
- **Integration** - eine zusätzliche *Seite* oder Erinnerung in der App (zum Beispiel der Additiv-Plan). Sie verbindet sich mit nichts.
- **Quelle** - eine Liste von Paketen (Plugins, Integrationen), die du installieren kannst. Die Standard-Quelle kommt mit der App. Quellen werden von der täglichen Suche nach Updates gelesen (bis du sie abschaltest) und wenn du sie benutzt.
- **Token** - ein langes Geheimwort, das sagt: „Das ist wirklich das Plugin dieses Autos.“ Es wird beim Erzeugen angezeigt; die App bewahrt es verschlüsselt auf, ein Administrator kann es auf der Einstellungsseite des Plugins wieder lesen.
- **Verbindungsdatei** - eine kleine Datei mit der Adresse von Car Assistant, dem Token und den Einstellungen eines Plugins, die in der Einrichtung für dich gemacht wird. Du legst sie auf das Gerät, das die Daten sendet.

## Weg 0: keine Anbindung

Tippen oder fotografieren: den Kilometerstand im Dashboard, einen Tankbeleg auf der Seite *Tanken*, eine Rechnung auf der Kostenseite. Alles in der [Anleitung](guide.de.md) geht so. Du kannst jederzeit später anbinden - was du eingetippt hast, bleibt.

## Weg 1: das Home-Assistant-Plugin

Nimm ihn, wenn **Home Assistant dein Auto schon kennt**: die Integration des Herstellers, ein Tracker (zum Beispiel die Companion App auf deinem Handy), eine Wallbox, ein Reifensensor, ein Helfer, in den du den Kilometerstand tippst. Für jeden Wert sagst du Car Assistant, welche Entität aus Home Assistant ihn liefert. Das geht, solange Car Assistant als App in Home Assistant läuft, und nur ein Verwalter wählt die Entitäten.

1. Öffne das Auto und dann *Plugins* (die Einführung beim ersten Start bietet *Home Assistant* auch unter *Extras* an).
2. Reiter *Hinzufügen*: Tippe auf **Home Assistant**, lies, was es tut, und drücke *Erlauben*. Startet es ausgeschaltet, schalte es auf *Aktiv*.
3. Öffne seine *Einstellungen*. Die Werte stehen in Gruppen - *Fahrzeug*, *Kraftstoff und Reichweite*, *Batterie und Laden*, *Wallbox*, *Position* ...
4. Klicke in ein Feld, zum Beispiel den Kilometerstand. Eine Liste **wahrscheinlicher Entitäten** öffnet sich: Tippe einen Teil des Namens, um sie einzugrenzen, und klicke eine an.
5. Die Zeile unter dem Feld sagt, **was sie gerade liefert** (`64 %`, `86010 km`). Stimmt etwas nicht, sagt sie es in Worten (*Diese Entität gibt es nicht*, *Die Einheit passt nicht*). Dann *Speichern*.

Ab dann kommen die Werte sofort an, nicht erst alle paar Minuten. Wähle nur die Werte, die dir wichtig sind; der Rest kann leer bleiben.

**Typische Wahl.** Kilometerstand: ein Sensor mit der Geräteklasse *distance* oder ein Helfer, den du aktuell hältst. Position und Fahrten: der *Device Tracker* deines Handys oder des Autos und, falls es einen gibt, eine *Zündungs*-Entität. Wallbox: ihre Status-, Leistungs- und Energiesensoren. Alles Weitere - Einheiten, Sonderfälle, Rezepte für einen Traccar-Tracker - steht in [Das Home-Assistant-Plugin](home-assistant.de.md).

## Weg 2: ein Plugin aus einer Quelle

Ein Plugin, das jemand für **dein Auto oder deinen Dienst** geschrieben hat, bietet eine *Quelle* an.

1. *Plugins → Hinzufügen*. Die Kacheln zeigen, was die Quellen anbieten (tippe auf *Liste aktualisieren*, wenn nichts da ist).
2. Tippe eine Kachel an. **Was es tut** sagt, was das Paket an Car Assistant sendet und von ihm liest. Ein Paket mit **eigenem Programm** oder **eigenen Dateien** zeigt außerdem, was es darf: Lies es, dann *Freigeben und installieren*. Du gibst genau diese Beschreibung frei. Ein *Aktualisieren*, das du selbst drückst, behält diese Freigabe - nichts aktualisiert sich von allein.
3. Schalte es auf *Aktiv*, dann *Einrichten*. Es folgt eine Anleitung in drei Schritten: *Prüfen* (ist alles bereit?), *Token* (ein Token wird gemacht und gezeigt - kopiere es) und *Dateien* (die Verbindungsdatei für das Gerät, das die Daten sendet, mit Anleitung).
4. Lege die Datei dorthin, wo die Anleitung es sagt. Die ersten Werte kommen, sobald das Gerät sie sendet.

**Installiere nur Pakete aus Quellen, denen du vertraust** - ein Paket mit Programm läuft im Add-on. Wie eine Quelle hinzukommt: [Quellen und Pakete](sources.de.md).

## Weg 3: eigene Box oder eigenes Skript

Alles, was eine HTTPS-Anfrage senden kann, kann an Car Assistant melden: eine Box im Auto, ein Skript auf einem kleinen Rechner, eine Automation. Du brauchst die **Adresse** der App von außen (siehe [Zugriff von außen](web-app.de.md)), ein **Token** und die Feldnamen der [Plugin-API](api.de.md).

1. Installiere ein Plugin für das Auto (*Plugins → Hinzufügen*, oder *Datei installieren* mit deiner eigenen `plugin.json`) - es gibt dem Auto sein Token.
2. Mache in seiner Einrichtung (Schritt *Token*) das Token. Kopiere es und gib es deinem Programm als `Authorization: Bearer <Token>` (ein Administrator kann es im Reiter *Allgemein* der Plugin-Einstellungen wieder lesen).
3. Sende Werte an die App - die [Plugin-API](api.de.md) listet jedes Feld auf und gibt Beispiele. Mit [Start hier](start-here.de.md) läuft ein erstes Plugin in zehn Minuten. Ein KI-Assistent kann das Skript für dich schreiben: [Plugin mit einem KI-Assistenten schreiben](plugin-ai.de.md).

Verlierst du das Token, mache ein neues: Das alte funktioniert sofort nicht mehr, und die neue Verbindungsdatei ersetzt die alte.

## Importieren ist kein Anbinden

Daten, die du schon in einer anderen App hast, brauchen keine Anbindung: *Tanken → Export und Import → CSV importieren* (Fuelio und andere), *Fahrten → Import* (GPX, ein Fahrtenbuch als CSV) und die Sicherung eines anderen Car Assistant (*Fahrzeug hinzufügen → Aus einer Sicherung wiederherstellen*, siehe [Sicherungen](backup.de.md)).

## Klappt es?

- Die **Kachel** des Plugins sagt, wann es zuletzt gemeldet hat; die Werte, die es liefert, stehen auf den Seiten des Autos (in den Fahrzeugdaten tragen sie *vom Auto*).
- Die **Info**-Seite des Plugins listet auf, was es wirklich getan hat (Adressen und Feldnamen, nie Werte); seine **Protokoll**-Seite zeigt, was passiert ist ([Protokolle](logs.de.md)). Schalte das Protokoll nur ein, solange du einen Fehler suchst.
- Noch immer nichts? *Einstellungen → System → Diagnose* zeichnet auf, was in die App hinein und aus ihr heraus geht, anonymisiert ([Diagnose](diagnosis.de.md)).

## Wenn etwas nicht klappt

| Was du siehst | Schau nach |
|---|---|
| Die Liste der Entitäten ist leer | Home Assistant ist nicht erreichbar: Das Plugin geht nur, solange Car Assistant als App in Home Assistant läuft |
| Ein Wert ändert sich nicht | der Zeile unter dem Feld (gibt es die Entität? passt die Einheit?) und ob nicht schon ein anderes Plugin diesen Wert genommen hat ([eine Schnittstelle, ein Plugin](home-assistant.de.md#eine-schnittstelle-ein-plugin)) |
| Der Kilometerstand steigt nicht | eine *niedrigere* Zahl als der höchste bekannte Stand wird absichtlich ignoriert - korrigiere den falschen Stand unter [Kilometerstand](guide.de.md#kilometerstand) |
| Ein Plugin aus einer Quelle fehlt in der Liste | tippe auf *Aktualisieren*; die Quelle muss es in ihrer `index.json` auflisten ([Quellen und Pakete](sources.de.md)) |
| Das Gerät bekommt *401* | das Token ist falsch oder wurde ersetzt: Lade die neue Verbindungsdatei aus Schritt 3 der Einrichtung |
