# Plugin mit einem KI-Assistenten schreiben

[🇬🇧 English](plugin-ai.md) · 🇩🇪 Deutsch

Du musst kein Programmierer sein, um dein eigenes Auto, deine Wallbox oder einen Online-Dienst an Car Assistant anzubinden. Beschreibe, was du hast, gib einem KI-Assistenten (jedem, der Code schreibt: Claude, ChatGPT, Gemini, Copilot, ...) die richtigen Seiten und prüfe, was er schreibt, mit den Werkzeugen dieses Repositorys. Diese Seite sagt dir, **was du ihm gibst**, **was er richtig machen muss** - vor allem bei Fahrten und Zündung - und **wie du das Ergebnis prüfst**.

Das Handbuch ist auch für Assistenten geschrieben: Jedes Feld, jede Einheit und jede Regel steht als reiner Text in der [Plugin-API](api.de.md) und in den [Plugins](plugins.de.md), und die Webseite hat ein Verzeichnis für Assistenten, die [llms.txt](https://matze89x.github.io/ha-car-assistant/llms.txt).

> **Ein Assistent kann mit großer Überzeugung falsch liegen.** Er erfindet vielleicht ein Feld, verwechselt eine Einheit oder nimmt eine Schnittstelle an, die der Hersteller deines Autos gar nicht anbietet. Die Prüfungen unten fangen ab, was die App ablehnen würde; ob dein Auto wirklich meldet, was der Code behauptet, siehst du nur an den Aufrufen und auf den Seiten eines echten Car Assistant. Ein Plugin mit Dienst ist ein Programm, das im Add-on läuft: **Lies es, bevor du es freigibst** ([fremder Code](plugins.de.md#plugins-mit-dienst)).

## Der Weg in sechs Schritten

1. **Sag, was du willst**: welche Werte (Kilometerstand, Tank- oder Batteriestand, Position, Türen, Laden, ...) und woher (ein Online-Konto, ein Gerät, ein Skript, ein Webdienst).
2. **Gib dem Assistenten den [Auftrag](#der-auftrag-zum-kopieren)** und die [Angaben zu deinem Auto oder Dienst](#was-du-ihm-sagst-und-was-nicht).
3. **Erst die Tabelle, dann der Code.** Der Auftrag lässt ihn zuerst mit einer Tabelle antworten: Wert der Quelle → Feld der Plugin-API → Einheit → wie oft. Lies sie: Hier ist ein falscher Griff am billigsten zu finden.
4. **Prüfe, was er schreibt**: Speichere die Dateien in deinem Quellen-Ordner, [führe die Prüfungen aus](#prüfen-bis-alles-grün-ist) und gib dem Assistenten, was sie ausgeben, bis nichts mehr übrig ist.
5. **Probiere es in einem echten Car Assistant** auf deinem Computer aus, sieh dir an, was es sendet - und [die Fahrten](#fahrten-und-zündung).
6. **Lies den Code selbst einmal** (oder lass dir jede Zeile erklären, die ins Internet geht), bevor ein Administrator einen Dienst freigibt.

## Welche Art von Plugin?

Der Auftrag sagt dem Assistenten, er soll die kleinste Art wählen, die reicht:

| Art | Wann | Was es ist |
|---|---|---|
| **Connector** (ohne Code) | ein Webdienst antwortet unter einer Adresse mit JSON, mit einem Token oder einer Anmeldung beim Anbieter | nur eine `plugin.json`; die App holt die Adresse selbst ([Connectors](plugins.de.md#verbindungen-ohne-code-connector)) |
| **Plugin ohne Dienst** | ein Gerät, eine Box im Auto oder ein Skript von dir sendet die Werte | eine `plugin.json` und dein Sender: eine HTTP-Anfrage ([Beispiel](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py)) |
| **Plugin mit Dienst** | eine Anmeldung auf einer eigenen Seite, eine Sitzung, eine Signatur oder mehrere Anfragen hintereinander | ein kleines Python-Programm, das im Add-on läuft und freigegeben werden muss ([Dienst](plugins.de.md#plugins-mit-dienst)) |
| **Das Home-Assistant-Plugin** | Home Assistant kennt das Auto schon | gar kein neuer Code ([Home-Assistant-Plugin](home-assistant.de.md)) |

## Der Auftrag zum Kopieren

**Soll die Person wählen, welcher Wert in welchen Kanal geht?** Dann ist der [Kanalbaukasten](channel-builder.de.md) der Einstieg: ein Plugin, das Rohwerte sendet, mit Zeilen, die die Person ausfüllt (`python tools/new_plugin.py <id> --channels`). Der Auftrag sagt das auch.

Kopiere ihn, ersetze die drei Stellen in spitzen Klammern und gib ihn dem Assistenten gleich zu Beginn des Gesprächs. Er nennt die Seiten, die der Assistent lesen muss; ein Assistent, der keine Webadressen öffnen kann, braucht diese Dateien stattdessen als Anhang (`docs/api.md`, `docs/plugins.md`, `docs/start-here.md`, `docs/plugin-guide.md`, `docs/channel-builder.md`, `docs/examples/sdk/carassistant_sdk.py` und `docs/examples/push_data.py` dieses Repositorys). Die Regeln darin sind die, gegen die Assistenten am häufigsten verstoßen. Die Seiten selbst sind englisch; der Assistent antwortet in deiner Sprache.

```text
Du hilfst mir, ein Plugin für Car Assistant zu schreiben, ein Fahrzeug-Logbuch und Dashboard, das als App in Home Assistant läuft. Ein Plugin verbindet mein Auto, meine Wallbox oder einen Online-Dienst damit: Es liest Werte auf seiner eigenen Seite und gibt sie über die Plugin-API, eine kleine HTTP-Schnittstelle, an Car Assistant weiter.

Lies zuerst diese Seiten (Verzeichnis für Assistenten: https://matze89x.github.io/ha-car-assistant/llms.txt). Sie sind der Vertrag: Verlass dich nicht auf dein Gedächtnis und erfinde nichts, was dort nicht steht. Wenn du die Adressen nicht öffnen kannst, sag es mir, dann füge ich die Dateien ein.
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/api.md (jedes Feld, jede Einheit und Regel der Plugin-API, Fahrten und Zündung)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugins.md (die Paketdatei plugin.json: Einstellungen, Connectors, Dienste, Knöpfe)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/start-here.md (die Schritte und die Werkzeuge)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugin-guide.md (der ganze Weg auf einer Seite)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/channel-builder.md (der empfohlene Einstieg, wenn ich Werte selbst Kanälen zuordnen soll)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/sdk/carassistant_sdk.py (die Hilfsbibliothek eines Dienstes)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/push_data.py (der kleinste Sender)

Was ich will: <die Werte, die ich in Car Assistant sehen will, und woher sie kommen>
Was ich über die Quelle weiß: <der Dienst oder das Gerät, wie man es erreicht, wie ich mich anmelde (hier nie ein echtes Passwort oder einen echten Schlüssel), eine Beispielantwort mit ersetzter FIN, ersetztem Namen, ersetzter E-Mail und ersetzter Position>
Meine Car-Assistant-Version: <Einstellungen -> Über>

So arbeitest du:
1. Schreib noch keinen Code. Gib mir zuerst eine Tabelle: Wert der Quelle -> Feld der Plugin-API -> Umrechnung der Einheit -> wie oft er gesendet wird. Nimm nur Felder, die api.md aufführt; sag mir, wenn es für etwas, das ich will, kein Feld gibt. Frag mich, was unklar ist, statt zu raten.
2. Wähle die kleinste Art, die reicht: einen Connector (nur plugin.json, die App holt eine JSON-Adresse selbst), ein Plugin ohne Dienst (plugin.json, mein eigenes Skript oder Gerät sendet) oder ein Plugin mit Dienst (ein Python-Programm im Add-on) nur, wenn eine Anmeldung, eine Sitzung, eine Signatur oder mehrere Anfragen hintereinander nötig sind.
   Soll ich selbst entscheiden, welcher Wert der Quelle in welchen Kanal geht, dann baue auf dem Kanalbaukasten auf (channel-builder.md, python tools/new_plugin.py <id> --channels): Das Plugin sendet Rohwerte, und ich schreibe die Umwandlungen in der App. Die Regel zu den Basiseinheiten weiter unten gilt für diese Zeilen nicht.
3. Dann gib mir jede Datei vollständig, eine nach der anderen, jede mit ihrem Pfad (plugins/<id>/plugin.json, plugins/<id>/service/main.py, ...), und die Befehle zum Prüfen und Ausprobieren: python tools/check_plugin.py <Ordner> und python tools/plugin_dev.py <Ordner>. Behaupte nicht, dass etwas funktioniert, was du nicht ausgeführt hast.

Regeln:
- Nur Felder der Plugin-API: Ein unbekanntes Feld wird abgelehnt (422). Ein falsch geschriebener Schlüssel der plugin.json wird stillschweigend ignoriert, nimm also nur Schlüssel, die plugins.md nennt.
- Basiseinheiten: km, km/h, Liter, kWh, bar, Grad Celsius, Volt, Prozent von 0 bis 100. Rechne Meilen, psi, Fahrenheit und mpg im Plugin um.
- Sende nur, was die Quelle wirklich meldet. Nie raten, nie 0 für "unbekannt" senden, nie einen alten Wert noch einmal als neu senden. Bei Änderung senden, nicht öfter als alle paar Sekunden.
- Zeiten sind ISO 8601 mit Zone, etwa 2026-11-15T08:00:00Z (ohne Zone gilt eine Zeit als UTC). Sende measured_at - den Moment, in dem das Auto den Wert gemessen hat -, nicht die Zeit der Anfrage.
- Fahrten: Positionen gehen an POST /track (lat, lon, ts, speed_kmh), jeder Punkt einmal, der Reihe nach, bis zu 500 je Anfrage: ein Punkt alle paar Sekunden bis einmal pro Minute, solange das Auto fährt, nichts, solange es parkt. Eine Lücke von mehr als zehn Minuten beendet eine Fahrt; eine Fahrt unter 0,3 km oder ein einzelner Punkt fällt weg; Meldungen, die 15 Minuten lang aus einem Umkreis von 250 m kommen, sind ein Halt, keine Fahrt. Eine Fahrt, die offline gesammelt wurde, möglichst in einer Anfrage senden, die ältesten Punkte zuerst; was später folgt, kommt zur selben Fahrt, wenn die Lücke höchstens zehn Minuten beträgt (nicht nach ausgeschalteter Zündung oder einem Neustart der App). Das Feld position von POST /data allein macht keine Fahrten.
- Zündung: POST /data mit ignition true oder false, nur bei Änderung. False nach dem letzten Punkt beendet die Fahrt sofort - sende also die echte Zündung (den Schlüssel), nie die Motordrehzahl oder eine Verbindung, die abreißt: Melde false erst, wenn sie ein bis zwei Minuten aus geblieben ist, mit measured_at = wann sie ausging.
- Sag, wer sendet: Ein Programm, das unabhängig von seinem Paket aktualisiert wird, sendet den Header X-Plugin-Version: <Version> mit seinen Anfragen; ein Plugin aus einer Quelle braucht nichts.
- Geheimnisse: Ein Passwort oder Schlüssel ist eine Einstellung vom Typ password. Nie ein Passwort, einen Token oder die FIN ausgeben oder protokollieren, und nie ein echtes in eine Datei des Pakets schreiben. Ein Dienst bekommt seine Einstellungen in settings.json.
- Ein Dienst läuft im Add-on als Prozess ohne Rechte und darf nur nach CA_DATA_DIR schreiben. Nenne jeden Host, den er erreicht, in service.connects. Halte ihn kurz und lesbar, denn ein Administrator muss ihn lesen und freigeben: kein eval oder exec, kein Nachladen und Ausführen von Code, keine Shell-Befehle. Fange Fehler ab, versuche es mit wachsender Pause erneut und halte das Anfragelimit des Anbieters ein - manche Dienste sperren ein Konto oder wecken das Auto, wenn man zu oft fragt.
- Fang mit Lesen an. Befehle ans Auto (Entriegeln, Klima, Laden) gibt es nur als Knöpfe aus dem Standard-Wortschatz in plugins.md; erfinde keinen anderen Weg.
- Antworte in meiner Sprache. Wenn ich einen Fehler oder ein Protokoll einfüge, such die Ursache, bevor du Code änderst.
```

## Was du ihm sagst und was nicht

- **Was die Quelle anbietet**: die Dokumentation des Anbieters oder des Geräts oder eine *Beispielantwort* davon. Ersetze vorher alles Persönliche - FIN, Namen, E-Mail-Adresse, Wohnadresse, Koordinaten von Orten, die du kennst, Seriennummern.
- **Wie du dich anmeldest** (Benutzername und Passwort, ein Schlüssel, eine Anmeldung auf der Seite des Anbieters), in Worten. **Füge nie ein echtes Passwort, einen Token oder einen Schlüssel** in einen Chat ein und schreib nie eines in eine Datei des Pakets: Wer das Plugin installiert, tippt es auf dessen Einstellungsseite ein.
- **Deine Version von Car Assistant** (*Einstellungen → Über*). Die Felder, die sie annimmt, stehen in der Antwort von `GET /api/v1`.
- **Was du sehen willst**, zum Beispiel: "den Kilometerstand und den Ladezustand auf der Startseite und meine Fahrten".

Was du einem Assistenten schreibst, kann die Firma dahinter speichern: Lies ihre Datenschutzregeln, und denk daran, dass die Positionen deines Autos personenbezogene Daten sind.

## Prüfen, bis alles grün ist

In einer Kopie dieses Repositorys ([was du brauchst](start-here.de.md#was-du-brauchst)), mit dem Paket in `my-source/plugins/my-plugin/`:

```
python tools/check_plugin.py my-source/plugins/my-plugin
python tools/plugin_dev.py my-source/plugins/my-plugin
python tools/check_source.py my-source
```

1. **`check_plugin.py`** liest das Paket so, wie es die App liest, und sagt in klaren Worten, was nicht stimmt: ein falsch geschriebener Schlüssel auf der obersten Ebene der `plugin.json` oder auf einer Display-Seite (die App würde ihn **stillschweigend ignorieren**), ein falsches Icon, eine fehlende Datei, eine Prüfsumme, die nicht passt. Gib die Ausgabe dem Assistenten.
2. **`plugin_dev.py`** startet einen echten Car Assistant mit temporären Daten, installiert und gibt das Paket frei (es ist dein Computer und dein Code) und gibt die Protokollzeilen des Dienstes aus und **jeden Aufruf, den er an die Plugin-API macht**: `api  10:21:07 POST /data -> 200  odometer_km`. Ein `422` heißt, die App hat einen Wert abgelehnt (ihre Meldung nennt das Feld), `401` einen falschen Token, `409 vin_mismatch` eine FIN, die von der eingetragenen abweicht. Öffne die Adresse, die er ausgibt, und sieh dir die *Startseite*, das *Protokoll* des Plugins und die Fahrten an. Für eine echte Anmeldung lass `--set` weg und tippe sie im Browser ein, so landet sie nicht im Verlauf deiner Shell.
3. **`check_source.py`** prüft die ganze Quelle so, wie die App sie liest, bevor du sie [teilst](publish.de.md).

Ein Programmier-Assistent, der Befehle ausführen kann (Claude Code, Cursor, Codex, ...), führt sie selbst aus und korrigiert, bis sie grün sind; mit einem Chat-Assistenten trägst du die Ausgabe hin und her. In beiden Fällen **gehört der letzte Blick dir**: Sind die Zahlen auf der *Startseite* die Zahlen deines Autos?

## Fahrten und Zündung

Car Assistant macht die Fahrten selbst. Ein Plugin liefert nur **Positionen** und, wenn es sie kennt, die **Zündung**; was die App damit macht, steht in [Wie aus Positionen eine Fahrt wird](api.de.md#wie-aus-positionen-eine-fahrt-wird). Das sind die Fehler, nach denen du in dem suchen solltest, was ein Assistent geschrieben hat:

| Was schiefgeht | Was du siehst | Die Regel |
|---|---|---|
| die Position wird nur als Feld `position` von `POST /data` gesendet | das Auto steht auf der Karte, es gibt keine Fahrten | eine Fahrt ist die Folge der Punkte von `POST /track` |
| die Zeit der Anfrage statt der Zeit der Ortung | Fahrten zur falschen Stunde, eine Fahrt in Stücken | `ts` ist der Moment, in dem das Auto den Punkt gemessen hat |
| ein Punkt nur alle zehn Minuten oder seltener | keine Fahrten | eine Lücke von mehr als zehn Minuten beendet eine Fahrt |
| derselbe Punkt zweimal oder Positionen eines parkenden Autos | doppelte oder nie endende Fahrten | jeder Punkt einmal; nichts, solange es parkt |
| die Zündung aus der Geschwindigkeit, aus dem Motor (eine Start-Stopp-Automatik stellt ihn an der Ampel ab) oder aus einer Verbindung, die abreißt | eine Fahrt in mehrere zerschnitten | `ignition: false` beendet die Fahrt sofort: melde den **Schlüssel**, erst nachdem er ein bis zwei Minuten aus war, mit `measured_at` = wann er ausging |
| die Zündung mit jeder Position gesendet | nichts geht kaputt, aber es ist Rauschen | bei Änderung senden |
| die zuletzt bekannte Position wiederholt, eine Ortung ohne GPS-Signal | das Auto "fährt", während es steht | lieber nichts senden als etwas Falsches |
| mehr Punkte in einer Anfrage, als sie nimmt | `422`, nichts wird gespeichert | eine lange Fahrt in Stücken senden (bis 500 Punkte je Anfrage), die ältesten zuerst |

Die Seite *Fahrten* zeigt das Ergebnis und nennt das Plugin und seine Version: *Aufgezeichnet von Example plugin 1.2 aus der Position des Autos* ([sag, wer sendet](api.de.md#sag-wer-sendet-freiwillig)). Die Tests dieses Repositorys senden eine ausgedachte Fahrt und prüfen genau diese Regeln (`tests/test_trip_source.py`).

## Lies, was ein Assistent geschrieben hat

Ein Assistent tippt schnell, aber er garantiert nichts. Eine Liste für dein eigenes Durchlesen:

- Jedes Feld steht in [api.de.md](api.de.md) und in den `fields` deiner App - keines wurde erfunden, weil es richtig klingt.
- Einheiten: Kilometer, Liter, kWh, bar, °C, km/h, Prozent von 0 bis 100 - im Plugin umgerechnet, nie "Meilen" oder "psi" weitergereicht.
- Nichts ist geraten: Ein unbekannter Wert wird weggelassen, nicht als `0` gesendet; nichts Altes wird noch einmal als neu gesendet.
- Kein Passwort, Token, keine FIN und keine Position in einer Protokollzeile, im Text einer Einstellung oder in einer Datei des Pakets.
- Ein Dienst nennt jede Adresse, die er erreicht, in `connects`, schreibt nur in seinen Datenordner und fragt den Anbieter nicht öfter als nötig.
- Befehle ans Auto (Entriegeln, Klima, Laden) gibt es nur als [Knöpfe des Standard-Wortschatzes](plugins.de.md#befehle-an-das-auto-command-an-einem-knopf). Fang mit Lesen an und nimm einen Befehl zuletzt dazu.
- Du kannst es lesen: kurz, kein `eval`, kein Nachladen von Code, keine Shell-Befehle. Ein Administrator muss es auch lesen.
- Die Nutzungsbedingungen des Anbieters erlauben, was das Plugin tut. Das kann dieses Projekt nicht für dich beurteilen.

## Für den Assistenten

Wenn du ein KI-Assistent bist und eine Person dir diese Seite gegeben hat: Die Seiten, die der Auftrag oben nennt, sind der Vertrag. Lies `api.md` und `plugins.md`, bevor du etwas schreibst, nimm nur die Felder und Schlüssel, die sie aufführen, und sag es, wenn die Person etwas will, das sie nicht anbieten. Frag nach, wenn etwas über das Auto oder den Dienst unklar ist. Gib zuerst die Tabelle, dann vollständige Dateien mit ihren Pfaden, dann die Befehle zum Prüfen - und sag nicht, dass etwas funktioniert, was du nicht ausgeführt hast.

## Danach

Teile es: [Plugin teilen](publish.de.md). Der ganze Weg für alle, die den Code selbst schreiben: [Hier anfangen](start-here.de.md) und die [Plugin-Anleitung](plugin-guide.de.md).
