# MCP-Zugriff (Claude Code)

[🇬🇧 English](mcp.md) · 🇩🇪 Deutsch

Mit dem MCP-Zugriff kann **Claude Code** (oder ein anderer MCP-Client) in dein Car Assistant schauen und - wenn du es erlaubst - Einträge korrigieren. Gedacht ist es, um Fehler gemeinsam mit Claude zu finden und zu beheben: *„Warum ist der Verbrauch des Diesels so niedrig?“*, *„Korrigiere das Datum dieses Service-Eintrags“*.

Es ist **standardmäßig aus** und immer unter deiner Kontrolle.

## Was zuerst nötig ist

MCP lässt sich nur einschalten, wenn alle drei Dinge da sind (die Karte in den Einstellungen sagt dir, was fehlt):

1. Ein **Benutzer** existiert (Einstellungen → Benutzer).
2. Deine **externe https-Adresse** ist gespeichert (Einstellungen → System → Adresse dieser App).
3. Der **Port der App ist offen** (Home Assistant: Reiter *Netzwerk* der App).

**MQTT brauchst du nicht.** Der Schalter *Sensoren in Home Assistant (MQTT)* legt nur die Autos als Geräte in Home Assistant an und hat mit Claude nichts zu tun; lass ihn, wie er ist. In der Konfiguration der App in Home Assistant muss sonst nichts eingestellt werden.

Fällt später eines davon weg (Adresse entfernt, Port geschlossen), ist MCP sofort wieder aus.

## Einschalten

1. Öffne *Einstellungen → System → MCP-Zugriff*.
2. Wähle die **Stufe**:
   - **Aus** - nichts funktioniert (Standard; die Adresse antwortet nicht einmal).
   - **Lesen** - der Client kann alles unten Beschriebene ansehen, aber nichts ändern.
   - **Lesen und schreiben** - der Client darf zusätzlich Einträge der Autos anlegen, ändern und löschen.
3. Erstelle den **Zugangsschlüssel** (ein Schlüssel für alles). Die Stufe oben entscheidet, was er darf - eine zweite Einstellung gibt es nicht.
4. Kopiere den Schlüssel **jetzt** - er wird nur einmal angezeigt, gespeichert wird nur ein Hash. Ist er weg oder geleakt, tippe auf **Schlüssel erneuern**: Es entsteht ein neuer, und der alte gilt sofort nicht mehr (ändere ihn dann auch in Claude).

## Claude Code verbinden

Claude Code fügt den Server mit einem Befehl hinzu (die Schlüssel-Seite zeigt ihn mit deiner Adresse und dem Schlüssel schon ausgefüllt):

```bash
claude mcp add --transport http car-assistant https://car.example.com/mcp --header "Authorization: Bearer cam_..."
```

Frage dann Claude Code etwas wie *„Liste meine Fahrzeuge auf“*. Die Adresse ist deine externe https-Adresse plus `/mcp`.

## Von überall nutzen: ein Connector in deinem Claude-Konto

Ein *eigener Connector* gehört zu deinem Claude-Konto, ist also im Web-Chat, in der Desktop-App und auf dem Handy da - und du kannst von dort aus Claude deine Daten vervollständigen lassen.

1. Öffne in Claude **Customize → Connectors → Hinzufügen → Benutzerdefinierten Konnektor hinzufügen** (englisch: *Add custom connector*; Team-Konten: Organisationseinstellungen → Connectors).
2. Gib die Adresse `https://deine-adresse/mcp` ein - **ohne Port** wie `:8443` (dorthin verbindet sich Claude nicht), und der Server muss aus dem Internet erreichbar sein.
3. Am einfachsten: nimm die Adresse **mit dem Schlüssel** von der Schlüssel-Seite (`https://deine-adresse/mcp/cam_...`) und lass alles andere leer. Sicherer, wenn dein Dialog *Request headers* hat: nimm die schlichte Adresse und füge den Header `Authorization` mit dem Wert `Bearer cam_...` hinzu. Es gibt kein OAuth: die App nutzt den festen Schlüssel.
4. Speichern und den Connector in einem Chat einschalten. Frage zum Beispiel: *„Sieh dir meine Fahrzeuge an und sag mir, welche Daten fehlen“* - Claude ruft `data_gaps` auf und fragt dich nach den Werten.

Die Request headers lassen sich später nicht ändern: für einen neuen Schlüssel den Connector entfernen und neu hinzufügen.

## Was der Client kann

| Werkzeug | Braucht | Was es tut |
|---|---|---|
| `app_info` | Lesen | Version, Stufe, Größe, die Arten von Einträgen |
| `list_vehicles` | Lesen | alle Fahrzeuge mit Kurzname, Name, Kraftstoff, Kilometerstand |
| `get_vehicle` | Lesen | alle Daten eines Fahrzeugs, Live-Werte, was Aufmerksamkeit braucht, Anzahl der Einträge |
| `list_entries` | Lesen | die Einträge einer Art (Service, Tanken, Termine, Aufgaben, Reifen, Umbauten, Teile, Fahrten, Zähler), neueste zuerst, seitenweise |
| `get_costs` | Lesen | Kosten je Tag / Woche / Monat und jeder Eintrag mit Preis |
| `data_gaps` | Lesen | was noch fehlt: leere Fahrzeugfelder, Tankungen ohne Kilometerstand / Menge / Preis, Service ohne Kosten oder Kilometerstand, nie erledigte Aufgaben, Fahrten ohne Orte |
| `get_logs` | Lesen | die neuesten Plugin-Protokollzeilen; Filter: `plugin`, `level` (`problems` = Warnung + Fehler), `since` / `until`, `contains`, `order`, `offset`. Schlüssel, Tokens und Passwörter in einer Zeile werden durch `***` ersetzt |
| `list_plugins` | Lesen | Plugins und Integrationen eines Fahrzeugs: Name, Version, an / aus, eingerichtet, Einstellungen (Geheimnisse verborgen) |
| `list_documents` | Lesen | die Dokumente eines Fahrzeugs (Titel, Kategorie, Größe, Belegdatum, Gültigkeit, Notiz - nicht die Dateien) |
| `get_charging` | Lesen | Ladevorgänge eines Elektroautos |
| `get_tyres` | Lesen | empfohlene Reifendrücke und Reifensätze |
| `list_pages` | Lesen | die Seiten, die Integrationen für ein Fahrzeug führen (zum Beispiel *Coding*): ihre Felder und wie viele Einträge jede hat |
| `list_page_entries` | Lesen | die Einträge einer solchen Seite, seitenweise; bei einer Codierung auch die Notizen und Gruppen ihrer Bits (Zugangscodes werden nie gezeigt) |
| `get_settings` | Lesen | Sprache, Einheiten, Währung und wie viele Fahrzeuge / Plugins / Integrationen es gibt |
| `add_entry` | Schreiben | einen Eintrag anlegen (falsche Werte werden mit Grund abgelehnt); eine Fahrt, die weder Kategorie noch Fahrer nennt, bekommt den Standard des Autos, falls einer gewählt ist |
| `update_entry` | Schreiben | nur die genannten Felder eines Eintrags ändern |
| `update_vehicle` | Schreiben | die Stammdaten eines Fahrzeugs ergänzen (FIN, Kennzeichen, Marke, Modell, Baujahr, ...) |
| `update_document` | Schreiben | Titel, Kategorie, Datum, Gültigkeit oder Notiz eines Dokuments ändern |
| `set_tyre_pressure` | Schreiben | den empfohlenen Reifendruck einer Saison setzen |
| `add_page_entry` | Schreiben | einen Eintrag auf einer Seite einer Integration anlegen (ein Steuergerät bei *Coding*), mit Notizen und Gruppen seiner Bits |
| `update_page_entry` | Schreiben | angegebene Felder eines Eintrags ändern; Notizen einzelner Bits setzen, ändern oder löschen; die Gruppen eines Bytes setzen oder entfernen |
| `delete_page_entry` | Schreiben | einen Eintrag einer solchen Seite löschen (nicht rückgängig zu machen) |
| `delete_entry` | Schreiben | einen Eintrag löschen (nicht rückgängig zu machen) |
| `get_traffic` | Lesen | Datenverkehr eines Fahrzeugs je Kanal (`api`, `connector`), Aufrufe, Bytes pro 100 km, je Tag, je Route, je Plugin (`by_plugin`) und was die App selbst übertragen hat (`app`: `ui`, `static`, `service`, `other`) |
| `list_traffic_log` | Lesen | das Anfrageprotokoll der Plugin-API und der Plugin-Dienste, neueste zuerst (3 Tage, höchstens 5000 Zeilen): Zeit, Fahrzeug, Plugin, Methode, Routen-Vorlage, Status, Bytes hinein und hinaus, Millisekunden; Filter `vehicle`, `plugin`, `status` (`2xx` bis `5xx`), `since`; seitenweise. Keine Inhalte, Abfragen, Token oder Positionen |
| `list_plugin_traffic` | Lesen | was jedes Plugin von der Plugin-API wirklich benutzt hat: Adresse, Feldnamen, Treffer, zuletzt gesehen (keine Werte) |
| `get_plugin_interfaces` | Lesen | die Schnittstellen (Claims) jedes Plugins, was blockiert ist und wer welches Feld hält |
| `get_plugin_debug` | Lesen | ist das Debug-Protokoll eines Plugins an, bis wann, wie viele Probleme es protokolliert hat |
| `set_plugin_debug` | Schreiben | Debug-Protokoll eines Plugins ein- (1, 3 oder 7 Tage) oder ausschalten |
| `get_scan_status` | Lesen | die Diagnose: Phase, was angefragt wurde, was das Plugin meldet, die neuesten Scans, die letzten Anfragen |
| `get_scan_history` | Lesen | die gespeicherten Scans (Zeit, Quelle, Zahlen – nicht die Codes) |
| `discard_scan_request` | Schreiben | die offene Diagnose-Anfrage verwerfen (ans Auto wird nichts gesendet) |
| `list_trips` | Lesen | Fahrten, seitenweise, mit Kategorie, Notizen (`purpose`) und Fahrer, dazu die Kategorien der Installation (Schlüssel oder eigener Name, und wie jede heißt); mit `include_track` eine Zusammenfassung der aufgezeichneten Strecke (Punkte, Strecke, Dauer, Geschwindigkeiten, Lücken); Koordinaten nur mit `include_points` (begrenzt) |
| `get_plugin_settings` | Lesen | die Einstellungen eines Plugins; Geheimnisse zeigen nur `***` |
| `set_plugin_settings` | Schreiben | Einstellungen ändern mit den Prüfungen der Einstellungsseite; nie Passwörter, Tokens oder Schlüssel; es wird kein Token erzeugt; der Dienst startet neu wie nach der Seite |
| `set_plugin_active` | Schreiben | ein Plugin oder eine Integration ein- oder ausschalten |
| `get_health` | Lesen | Version, Schema, Laufzeit, Größe der Datenbank, freier Speicher, Zustand der Plugins und Dienste |
| `get_update_state` | Lesen | was die letzte Update-Prüfung fand (kein neuer Blick) |
| `get_server_settings` | Lesen | eine feste kurze Liste: Sprache, Einheiten, Währung, Update-Prüfung, behaltene Protokollzeilen |
| `list_home_widgets` / `get_home_widget` | Lesen | die Home-Widgets eines Fahrzeugs der Reihe nach: Größe, sichtbar oder versteckt, Optionen (etwa die Detailstufe) mit ihren Auswahlmöglichkeiten |
| `set_home_widgets` | Schreiben | Reihenfolge, Größe, Sichtbarkeit und Optionen der Home-Widgets EINES Fahrzeugs (der Editor auf Home); oder zurücksetzen |
| `get_navigation` | Lesen | die Seiten in der Leiste und unter Weiteres, ihre Symbole, die angebotenen Symbole |
| `set_navigation` | Schreiben | Reihenfolge und Symbole der Seiten der Leiste eines Fahrzeugs (die ersten vier sind die Leiste); oder zurücksetzen |
| `get_notification_settings` | Lesen | je Person (nur mit Benutzer-Id: keine Namen, keine Zustelladresse) worüber je Auto informiert wird, was jedes Auto anbietet, Tage im Voraus, die Uhrzeit |
| `set_notification_events` | Schreiben | worüber eine Person für EIN Auto informiert wird (und die Tage im Voraus): nur der Teil je Auto |
| `list_reminders` | Lesen | offene Termine, Erinnerungen der Integrationen und Pläne, mit dem Stand jedes einzelnen |
| `create_appointment` / `update_appointment` / `mark_appointment_done` | Schreiben | Termine mit den Prüfungen der Seite; Erledigt legt bei einem sich wiederholenden Termin den nächsten an |
| `mark_reminder_done` | Schreiben | eine Erinnerung wurde erledigt (ihr Zähler beginnt neu); bei einem Plan, der fragt, ist es die Antwort Ja |
| `set_plan` / `plan_step` | Schreiben | einen Plan anlegen (Stationen, Zusätze, an / aus, Reichweite); *Wurde es zugegeben?* beantworten, einen Schritt weiter oder den Schritt wählen |
| `list_workshop_jobs` | Lesen | die Aufgaben der Werkstatt mit Intervall, zuletzt erledigt und wann fällig |
| `mark_job_done` | Schreiben | eine Aufgabe ist jetzt erledigt: letzte Erledigung UND die Zeile im Servicebuch, genau wie der Haken in der App |
| `get_odometer` | Lesen | der aktuelle Kilometerstand und die Stände, auffällige markiert |
| `add_odometer_reading` | Schreiben | ein Stand in km mit den Prüfungen der Schnelleingabe; unter dem letzten Stand oder weit darüber nur mit `confirm: true` |
| `list_fuel_entries` | Lesen | Tankungen und Ladungen, seitenweise, je Energie (`fuel_kind`) |
| `add_fuel_entry` | Schreiben | eine Tankung oder Ladung mit den Prüfungen der Seite (Basiseinheiten); ein Auto mit einer Energie bucht immer auf die erste |
| `get_connection_map` | Lesen | je Fahrzeug: welches Plugin welche Schnittstelle hält (Claims), was blockiert ist, wann jedes Plugin zuletzt an der Plugin-API gesehen wurde, wann jeder Live-Wert zuletzt kam - keine Tokens |
| `list_car_commands` | Lesen | die Schaltflächen der Plugins, die dem Auto einen Befehl senden; sendet nichts |
| `car_command` | Schreiben | ein Befehl ans Auto (Verriegeln, Entriegeln, Klima, Laden, Fehlercodes löschen ...) - **nur in zwei Schritten**, siehe unten |

**Hinweise an jedem Werkzeug.** Jedes Werkzeug trägt die MCP-Hinweise `readOnlyHint`, `destructiveHint` und `idempotentHint` (und `openWorldHint` bei `car_command`), damit ein Client nachfragen kann, bevor er handelt: Lesen ist schreibgeschützt; Löschen, eine Anfrage verwerfen und `car_command` gelten als zerstörerisch; Anlegen, Hinzufügen, Erledigt-Markieren und Plan-Schritte sind nicht idempotent (derselbe Aufruf zweimal tut mehr).

**Alles nutzt die Funktionen der App.** Eine Änderung läuft durch dieselbe Funktion wie die Seite, also sind Prüfung, Basiseinheiten und Nebenwirkungen identisch - es gibt kein eigenes SQL drumherum. Neue Werkzeuge lehnen ein unbekanntes Argument ab (ein Tippfehler fällt nie stillschweigend weg); die älteren bleiben nachsichtig.

**Zwei Schritte für alles, was das Auto erreicht.** `car_command` *bereitet* zuerst nur *vor*: Es wird nichts gesendet, die Antwort sagt, was geschähe, und gibt ein einmaliges **Bestätigungs-Token**, das **5 Minuten** gilt, für diesen Schlüssel, dieses Fahrzeug und genau diesen Befehl. Zeige es der Person; nach ihrem Ja rufst du `car_command` mit denselben Argumenten, `confirm: true` und dem Token noch einmal auf. Ein Token gilt einmal (ein fehlgeschlagener Versuch verbraucht es), ein abgelaufenes, unbekanntes oder fremdes Token sendet nichts. Fehlercodes löschen nennt das Steuergerät (`unit`) und geht nur für ein Gerät mit Codes im neuesten Scan, wie auf der Sicherheits-Seite; bei ausgeschalteter Zündung wird es abgelehnt. Es gilt dieselbe Grenze an Befehlen je Auto und Minute wie für die Schaltflächen. Der Befehl wird gesendet, sobald der Aufruf gespeichert ist; sein Ergebnis steht im Protokoll des Plugins (`get_logs`). **Jeder Schritt - Vorbereiten, Bestätigen, Ablehnung - steht in der Audit-Spur.**

Werte sind in Basiseinheiten (km, Liter oder kWh, bar, °C, Geld als reine Zahl), unabhängig von den Einheiten, die du zur Anzeige gewählt hast.

**Eine Codierung beschreiben.** Auf der Seite *Coding* hat jedes Steuergerät einen Hex-Wert; ein Tipp auf ein Byte öffnet seine acht Bits, und jedes Bit kann eine Notiz tragen, zusammengehörige Bits lassen sich unter einem Namen gruppieren. Was ein Bit bedeutet, steht nicht im Hex-Wert, deshalb schreibt die Notizen, wer das Auto kennt - oder, mit Schreibzugriff, gemeinsam mit Claude: `list_page_entries` zeigt die Steuergeräte mit ihren `bit_notes` und `bit_groups`, `update_page_entry` füllt sie aus. Eine **Notiz** wird als `<Byte>.<Bit>` angesprochen (das Byte ab 0 entlang des Hex-Werts gezählt, das Bit 0-7 mit 0 als niedrigstem, zum Beispiel `12.5`), ein leerer Text löscht sie; eine **Gruppe** ist ein Byte mit `{"m": Maske, "l": "Name"}`, die Maske sind die Bits der Gruppe als eine Zahl (Bits 2 und 3 = `12`; mindestens zwei Bits, Gruppen eines Bytes überlappen nicht), die für ein Byte angegebene Liste ersetzt dessen Gruppen. Es gelten dieselben Prüfungen wie auf der Seite: der *Originalwert* eines Steuergeräts bleibt, sobald er geschrieben ist, Zugangscodes werden weder gezeigt noch angenommen, und was nicht passt, wird mit der Begründung abgelehnt.

## Was nie geht

Mit Absicht ohne jedes Werkzeug: Wiederherstellen und Werksreset (ein falscher Aufruf löschte alles), Benutzer und Passwörter, Schlüssel und Tokens (ein Client darf weder seinen Zugriff erweitern noch Geheimnisse lesen), Plugins installieren, aktualisieren, freigeben oder löschen (fremder Code läuft nur nach der Freigabe durch eine Person), eine Sicherung herunterladen (sie enthält die Geheimnisse), die Einstellungen des Servers wie Quellen und die Adresse. Zum Auto wird ohne die zwei Schritte oben nichts gesendet.

- Server-Einstellungen, Benutzer, Passwörter, Schlüssel, Tokens, Quellen oder die Adresse der App ändern, Plugins installieren, aktualisieren, freigeben oder löschen, etwas wiederherstellen oder zurücksetzen oder dem Auto ohne Bestätigung der Person etwas senden (die zwei Schritte von `car_command`);
- Einstellungen eines Plugins ändern, außer einfachen (nie Passwörter, Tokens oder Schlüssel) – und nur mit Schreibzugriff;
- Geheimnisse zeigen (Passwörter, Tokens, Zugangsschlüssel, die externe Adresse);
- aus dem Home-Assistant-Panel, von einer anderen Webseite (der `Origin` wird geprüft) oder ohne Schlüssel genutzt werden.

## Sicherheit

- **Nur https**, und nur solange alle Voraussetzungen erfüllt sind.
- Es gibt **einen Schlüssel**, der nur als **Hash** gespeichert wird; Erneuern oder Löschen sperrt alle Clients sofort aus.
- Falsche Schlüssel werden ausgebremst, und die Adresse wird nach zu vielen Versuchen eine Zeit lang gesperrt; jeder Schlüssel ist auf 120 Nachrichten pro Minute (jede Nachricht eines Batches zählt) und 30 Änderungen pro Minute begrenzt.
- **Alles, was ein Schlüssel tut, wird protokolliert** (die letzten Aufrufe stehen auf der Karte in den Einstellungen). Änderungen haben eine eigene, längere Spur mit Namen und Ids des Geänderten (nie den Werten), so verdrängen viele Lesezugriffe sie nicht.
- Plugin-Protokolle können alles enthalten: Schlüssel, Tokens und Passwörter in einer Zeile werden durch `***` ersetzt, bevor sie herausgegeben werden.
- Schreibzugriff ändert echte Daten. **Mach vorher eine Sicherung** (Einstellungen → System) und nimm *Lesen*, solange Claude nichts korrigieren soll.
- Behandle einen Schlüssel wie ein Passwort. Nicht in ein Repository, einen Chat oder einen Screenshot.

## Wenn es nicht klappt

| Anzeichen | Wahrscheinlicher Grund |
|---|---|
| `404` | MCP ist aus, oder eine Voraussetzung fehlt (siehe Karte), oder du hast die Adresse des Home-Assistant-Panels genommen |
| `401` | falscher oder gelöschter Schlüssel |
| `403` | die Anfrage kam von einer Webseite (ein `Origin`, der nicht deine Adresse ist) |
| `429` | zu viele falsche Schlüssel von dieser Adresse (15 Minuten warten) oder mehr als 120 Aufrufe pro Minute |
| Schreiben wird abgelehnt | der Schlüssel oder die Stufe des Servers ist *Lesen* |
