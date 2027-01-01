# Changelog

[🇬🇧 English](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.md) · 🇩🇪 Deutsch

Versionierung: `RELEASE.FEATURES.FEHLER` – die erste Zahl zählt Releases (sie wird mit dem ersten offiziellen Release zu `1`), die mittlere Feature-Versionen, die letzte Fehlerkorrekturen. Die Stufe (Alpha, Beta) steht neben der Version.

## 0.9.24 Beta
- **Polen:** Der amtliche Höchstpreis funktioniert auch in den ersten Tagen eines neuen Jahres wieder.
- **Ruhigere Logs:** *settings changed by the plugin* nennt nur wirklich Geändertes und bleibt im Log des Plugins; was ein Plugin schickt, wird nicht mehr ins Add-on-Protokoll kopiert.
- **Am Handy:** Ein vom Browser ausgefülltes Feld bleibt dunkel, und *Fahrzeug wechseln* öffnet ohne blauen Rahmen um *Verwalten*.

## 0.9.23 Beta
- **Benachrichtigungen in den Log-Daten** (*Mehr > Log-Daten*): Jede Benachrichtigung über ein Auto wird dort festgehalten – gesendet oder nicht, an welche Geräte mit welchem Ergebnis, der ganze Text samt Orten und wohin ein Antippen führt; auch wann ein Tanken oder Laden erkannt wurde. Wer das Log des Autos sehen darf, liest das mit.
- **Tank-Formular:** Zwei von Menge, Preis je Einheit und Betrag eingeben, die dritte Zahl füllt sich; was du tippst, bleibt stehen.
- **Belegfotos:** Kartenzettel und verwackelte oder dunkle Fotos werden besser gelesen (Betrag, Tankstelle); Bildrauschen wird nicht mehr zum Stationsnamen.
- **Erkanntes Tanken:** roter Punkt auf der Seite *Tanken*, bis der Beleg da ist, und die Frage zum Additiv kommt sofort in derselben Nachricht.
- **Konfiguration des Add-ons:** Der unbenutzte Schalter für die Sensoren über MQTT ist weg (geschaltet werden sie in der App unter *Einstellungen > System*).

## 0.9.22 Beta
- **Ohne *Rechteverwaltung* darf jeder alles:** Es gibt keine Administratoren und keine Benutzer mehr, und Rollen werden nicht angezeigt. Bisher konnte ein Konto von außen ohne Admin die Einstellungen der App nicht ändern. **Bitte nach dem Update prüfen:** Soll jemand mit eigenem Konto nicht alles dürfen, schalte die *Rechteverwaltung* ein (*Einstellungen > System*) und mach die Person unter *Benutzerverwaltung* zum Benutzer (beim ersten Einschalten starten alle mit Konto als Administrator). Ohne Anmeldung kommt von außen wie bisher niemand hinein.
- **Ohne Adminrechte** (mit *Rechteverwaltung*): Knöpfe, Hinweise und Seiten, die der Server ablehnt, werden nicht mehr angeboten. Wer nur ansehen darf, sieht nichts zum Hinzufügen, Ändern oder Löschen und behält alle Exporte und Downloads.

## 0.9.21 Beta
- **Einstellungsfenster eines Widgets:** Nur die Einstellungen scrollen, das X oben und *Abbrechen* / *Speichern* unten bleiben stehen. Eine Wahl zeigt sich sofort auf der Kachel und wird mit *Speichern* übernommen; X, *Abbrechen*, Escape und ein Tipp neben das Fenster stellen alles wieder her, und ein Tipp ins Fenster schließt es nicht mehr. Die Knöpfe *Alle* und *Automatisch* gibt es nicht mehr.
- **Behoben:** Eine Aktualisierung der Live-Werte wartet, solange ein Fenster offen ist.

## 0.9.20 Beta
- Fahrtenbuch: Eine über die Home-Assistant-Anbindung aufgezeichnete Fahrt beginnt jetzt dort, wo das Auto stand, auch wenn der Tracker sehr oft meldet. Außerdem hält der Schalter unter den zwei Knöpfen der Benachrichtigungen wieder Abstand.

## 0.9.19 Beta
- **Dashboard neu gestaltet:** Eine Kachel ist so hoch wie ihr Inhalt, zeigt mehr von dem, was das Auto wirklich meldet, und verschwendet weniger Platz.
- **Zahlen-Kacheln stehen jetzt in den *Fahrzeugdaten*:** *Motor und Getriebe* und die Wert-Kacheln der Plugins erscheinen dort als Zeilen. Was du gezeigt hattest, bleibt sichtbar, was du ausgeblendet hattest, bleibt ausgeblendet. Plugins ändern nichts: Der Schlüssel `tiles` funktioniert weiter. Ein verbundener Assistent (MCP), der noch eine der alten Kacheln nennt, wird beim Ändern von Home nicht abgewiesen.
- **Plugin-Anbindungen auf dem Handy:** eine Zeile je Gegenstelle, alle auf einmal; die Signale öffnen sich in einem Fenster zum Scrollen, mit Suche, Datum und Uhrzeit und den letzten Werten.

## 0.9.18 Beta
- **Sicherheit beim Zugriff von außen (bitte aktualisieren):** Eine nicht vorhandene Seite zeigt Unangemeldeten keine Autonamen und Kennzeichen mehr; vor der Anmeldung nimmt die App nur noch wenig entgegen und wird durch Anmeldeversuche nicht mehr ausgebremst; Anfragen von fremden Webseiten werden strenger abgewiesen; die Passcode-Sperre greift auch, wenn eine Live-Seite offen ist; ein Passkey lässt sich nur direkt nach der Anmeldung anlegen, und ein vom Administrator gesetztes Passwort entfernt die Passkeys.
- **Fahrzeugpass:** ein neuer Datenblatt-Kopf mit den wichtigsten Zahlen und, wenn du magst, einem Bild des Autos (am Anfang keines; zu wählen unter *Bearbeiten → Bild*). Jeder Wert steht nur einmal, und HSN/TSN und Farbcode lassen sich kopieren.
- **Neu beim Auto:** Schadstoffklasse, CO₂-Wert, Umweltplakette, Leergewicht und Anhängelast (gebremst und ungebremst). Eintragen unter *Bearbeiten → Technik*; sie stehen im Fahrzeugpass, genau wie das Datum deines nächsten HU-Termins.
- **12-V-Batterie:** Die Kachel zeigt auch den Ladezustand (neuer Kanal `battery_12v_pct`), merkt sich den tiefsten Wert jedes Tages, zeigt die letzten 7 Tage und hat drei Ansichten.
- **Dashboard:** Kleine Kacheln haben drei gleichmäßige Höhen (einfach, standard, ausführlich); Tanken, letzte Fahrt und Verbrauch haben die Ansichten jetzt auch.
- **Anbindungen** (Plugins): eine Suche, die zur Fundstelle führt, und eine aufgeräumte Kopfzeile.
- **Sicherer:** Seiten und Änderungen rund um Benutzerkonten fragen erst bei Home Assistant nach, so wird auch jemand, der dort gerade erst angelegt wurde, richtig eingeordnet.
- **Behoben:** Beim Stoppen der App stehen keine falschen Meldungen „Service stopped by itself“ mehr im Protokoll; bei ausgeschalteter Rechteverwaltung fragt die App die Benutzer von Home Assistant nur noch stündlich ab, wo nichts davon abhängt, so bleibt dessen Protokoll klein.
- **Behoben:** Der Fahrzeugpass zeigt keinen Strich mehr, wenn nur HSN oder nur TSN eingetragen ist, und zeigt den Tank eines Elektroautos mit zweiter Energie.

## 0.9.17 Beta
### 📦 Neu: fertige Pakete
**Car Assistant wird nicht mehr auf deinem Home Assistant gebaut.** Die App wird einmal bei GitHub gebaut, für beide Gerätearten (amd64 und aarch64), und dein Home Assistant lädt sie nur noch herunter. Installieren und Aktualisieren geht viel schneller, und auf deinem Gerät kann kein Bau mehr fehlschlagen.

### Außerdem neu
- **Rechteverwaltung** (aus, bis du sie einschaltest): Personen aus Home Assistant werden erkannt und als Benutzer angelegt. Jede sieht nur die Autos und Bereiche, die ihr gegeben wurden (ausgeblendet, ansehen, bearbeiten). Beim ersten Einschalten sind alle angelegten Benutzer Administrator, der Besitzer von Home Assistant immer.
- **Benutzerverwaltung** ist jetzt ein eigenes Fenster unter *Einstellungen → System*, nur für Administratoren. Dein eigener Name und dein Passwort bleiben unter *Einstellungen → Benutzer*.
- Ein neu angelegter Benutzer kann sich nur dann von außen anmelden, wenn *Anmelden von außen* für ihn eingeschaltet ist. Vorhandene Benutzer behalten ihren Zugang.
- **Vorher angelegte Benutzer** behalten ihr Passwort. Damit einer deiner wird, gibst du unter *Einstellungen → Benutzer* seinen Namen und sein Passwort ein; am Namen wird nichts erraten.
- **Ausgesperrt?** Die Add-on-Option *Rechteverwaltung zurücksetzen* macht nach einem Neustart wieder alle zu Administratoren und schaltet die Rechte aus. Von außen kann sich dann nur noch der Besitzer von Home Assistant anmelden, bis du es für die anderen wieder einschaltest.
- **Behoben:** Ein Löschen-Knopf, der direkt nach einem Seitenwechsel angetippt wurde, konnte ohne Rückfrage löschen; zwei sehr schnell nacheinander geänderte Einstellungen konnten die ältere speichern.
- **Behoben:** Der Kurzstrecken-Blick beim Diesel zählte 31 statt 30 Tage; die erfundenen Fahrer eines Demo-Autos verschwinden beim Löschen des Autos aus der Fahrerliste.
- **Besser:** Drei neue Demoautos mit Fahrern bei jeder Fahrt, Ortsnamen, wiederkehrenden Terminen und glaubwürdigem Verbrauch.

## 0.9.16 Beta
- **Standard-Fahrer und Standard-Kategorie:** ein Stern neben jedem Eintrag der beiden Listen. Neue Fahrten des Autos bekommen ihn; ein Administrator wird einmal gefragt, ob auch alle bisherigen Fahrten des Autos ihn bekommen.
- **Startseiten-Kachel Fahrstil:** bewertet alle Fahrer (Standard), den angemeldeten Benutzer oder einen Fahrer und öffnet die Auswertung schon auf ihn gefiltert.
- **Benutzer der App** bleiben in der Fahrerliste: umbenennen geht, löschen nicht.
- **Behoben:** *Gesperrte Anmeldungen* (Namen und Netzwerkadressen) sah jeder angemeldete Benutzer; die Karte steht jetzt unter *Einstellungen → System* und ist nur für Administratoren sichtbar.
- **Behoben:** Ist die Auswertung auf einen Fahrer gefiltert, sind das Fenster Kurzstrecken und der Balken einer laufenden Aufzeichnung ausgeblendet. Auf der Seite Fahrten steht die Lupe direkt neben dem Plus.

## 0.9.15 Beta
- **Fahrten und Auswertungen lassen sich je Fahrer filtern:** Lupe antippen, im Feld *Fahrer* wählen; das X daneben zeigt wieder alle.
- **Fahrtenbuch:** eigene Kategorien (anlegen, umbenennen, löschen in einem Fenster im Feld; Privat, Geschäftlich und Arbeitsweg bleiben, bis du sie änderst) und ein Fahrer je Fahrt, ausgewählt oder vom Auto gemeldet (neuer Kanal Fahrer), mit der Strecke je Fahrer in der Auswertung. Benutzerkonten der App stehen in der Fahrerliste, und bei einer von Hand eingetragenen Fahrt ist vorausgewählt, wer angemeldet ist. Das Feld Zweck heißt jetzt Notizen.
- **Kilometerstand vom Foto:** liest echte Instrumente und Siebensegment-Anzeigen, braucht keine Einheit hinter der Zahl und trägt nur bei Sicherheit etwas ein; sonst bietet es die wahrscheinlichen Zahlen als Knöpfe an. Ein Foto zählt in der Einheit deiner Einstellungen und wird nur umgerechnet, wenn es klar die andere zeigt (km oder mi).
- **Eingabefelder und Auswahlen** sehen überall gleich aus, wie das Datumsfeld: Höhe, Knöpfe, Symbole und Einheiten im Feld, Werte fett. Bei der Suche in Fahrten, Handbuch und Integrationstabellen startet die Lupe die Suche.
- **Benachrichtigungen:** ein Schalter *Sofort zustellen (dringend)* je Person (Web-Push), aus, bis du ihn einschaltest; die Meldung über eine beendete Fahrt nennt die Uhrzeit.
- **Behoben:** die Abstände um Felder, Schalterzeilen und Linien auf vielen Seiten; die Kachel Feststellbremse trennt zwischen den beiden Wörtern.

## 0.9.14 Beta
- **Home Assistant:** Ein Auto, das du ab jetzt anlegst, zeigt dort eine kurze Liste (zehn Sensoren und fünf Diagnosen), alles Weitere ist ebenfalls da, aber ausgeschaltet; Autos, die schon da sind, behalten, was sie hatten. Neuer Sensor *Letzte Fahrt* (von → nach). *Ort*, *Straße* und *Geschwindigkeit* verschwinden während der Fahrt nicht mehr und kommen nicht mehr neu. Der Sensor „Entriegelt“ heißt jetzt „Verriegelung“.
- **GPS:** Sprünge der aufgezeichneten Position, die kein Auto fahren kann, zählen nicht mehr als Spitzentempo, harte Bremsung oder sportliches Fahren; ältere Fahrten werden nach und nach neu berechnet.
- **Behoben:** Warum ein Wert abgelehnt wird, steht in deiner Sprache; Erdgas in kg wird in kg angezeigt; *Sicherheit* zeigt, wie alt der Alarm-Stand ist; eine gespeicherte Wahl in den Zeilen eines Plugins, die nicht mehr angeboten wird, bleibt erhalten; was ein Diagnose-Plugin über den Stecker gesagt hat, geht mit dem Plugin; eine alte Geschwindigkeit steht nicht mehr auf der Fahrzeugdaten-Kachel; Werksreset und System-Wiederherstellung nehmen verschwundene Autos auch aus Home Assistant; die Dienste eines archivierten Autos ruhen.
- **Aktualisiert:** fünf mitgelieferte Bibliotheken (pypdf, python-multipart, webauthn, starlette, idna); unter anderem begrenzen sie, wie viel Speicher eine präparierte PDF oder ein Upload belegen kann.

## 0.9.13 Beta
- **Wichtige Fehlerbehebungen:** Eine ältere Sicherung behält DOT und Name der Hinterachse der Reifensätze und bringt keine Ladevorgänge gelöschter Tankeinträge zurück; ein neues Auto oder ein neuer Benutzer mit der Nummer eines gelöschten bekommt wieder alle Meldungen; die Kosten-Seite zeigt ihre Durchschnitte wieder. Keine Sicherheitskorrekturen in dieser Version.
- **Fahrten:** Start und Ende haben Datum und Uhrzeit, auch über Mitternacht; begann eine Aufzeichnung zu spät, schlägt die Fahrt eine Startzeit vor; eine Seite je Fahrt bearbeitet alles und sagt, was nicht stimmen kann; die Liste zeigt Weg, Dauer und einen Stift. Eine Fahrt über mehrere Tage zählt ihre Strecke, nicht ihre Tage, als Fahrzeit.
- **Fahrten:** Die Suche findet eigene Ortsnamen, Straßen und das Datum; Auswertung und Fahrstil sind neu gestaltet; Bordcomputer-Werte, die nicht zur Fahrt passen können, werden nicht angezeigt; der Kilometerstand am Fahrtende zählt am Tag der Ankunft.
- **Sicherheit:** Die Übersicht ist ein Cockpit mit dem Auto in der Mitte und der Diagnose daneben; ein ausgelöster Alarm pulsiert unter dem Auto und sagt, seit wann.
- **Diagnose:** Eine Zeile je Fehler im Archiv, gelöschte Fehler als erledigt; *Verbinden* sagt, warum es nicht geht; eine Live-Verbindung schließt sich nach 5 Minuten ohne eigenes Tun.
- **Design:** Neue Felder für Datum, Uhrzeit und Adresse, überall 10 px zwischen den Fenstern, Symbole an den Zahlen, die Design-Auswahl zeigt jedes Design als kleine Seite.
- **Geändert:** Die Warnleiste wird nur noch auf dem Dashboard eingerichtet; die Logdaten-Einstellungen gelten je Auto; ein Auto sichern ist ein Knopf.
- **Neu:** Die Kartensuche schlägt beim Tippen vor, auch ohne Internet; Sensornamen in Home Assistant und auf dem Verbindungsplan gibt es auch auf Polnisch und Französisch; beide Übersetzungen sind korrigiert.
- **Home Assistant:** Der MQTT-Schalter *Standort* gilt jetzt auch für Orte und Straßen; eine alte Geschwindigkeit steht nicht mehr als aktuell da; ein bei fehlendem Broker gelöschtes Auto verschwindet später; das Plugin zeigt den Stromverbrauch in kWh/100 km.
- **Für Plugin-Autoren:** Kanalbaukasten, `diag-ready`, Grenzen von 300 Kanälen und Zeilen, Texte und einzelne Türen in der Feldzuordnung, History nimmt on/off und locked/unlocked; MCP `list_documents` liefert Datum, Gültigkeit und Notiz.

## 0.9.12 Beta
- **Logdaten:** neue Seite unter *Weiteres* mit allen Protokollen eines Autos, je Plugin und Integration ein Reiter, mit Herunterladen und Leeren; wie viele Zeilen und Tage bleiben, stellst du unter *Einstellungen, Auto* ein.
- **Aufgeräumte Plugin-Seiten:** Die Seiten *Info*, *Schnittstellen* und *Rohdaten* entfallen; die Rohdaten sind ein Klappfenster auf der Einstellungsseite, ein Plugin kann es abschalten ("raw_data": false).
- **Behoben:** Ein abgelehntes Speichern meldet nicht mehr *Gespeichert*; bei manchen Zeilen ohne Kanal wirkte eine Umrechnung unsichtbar. Keine Sicherheitskorrekturen in dieser Version.

## 0.9.11 Beta
- **Neu:** Die Seite des Home-Assistant-Plugins ist eine Liste von Zeilen: Name, Entität, Rohwert, Jinja-Korrektur, Ausgabe, Kanal. Bisher Gebundenes steht als Zeilen da und liest gleich.
- **Geändert:** Home-Assistant-Zeilen haben eine Jinja-Korrektur statt Attribut- und Optionsfeldern; eine ältere Einstellung, die sich so nicht schreiben lässt, bleibt wie sie ist.
- **Geändert:** Die Kanalliste jedes Plugins zeigt offen oder besetzt; jeder Kanal ist erklärt.
- **Neu:** Lichter (gesamt und jedes einzeln), jede einzelne Tür und jedes Fenster und die eigenen Werte der Plugins sind Sensoren in Home Assistant.
- **Wichtige Fehlerbehebungen:** Kilometer eines Monats oder Jahres ohne Tachostand; eine erkannte Tankung oder Ladung nimmt keinen alten Kilometerstand mehr; Bordcomputer-Werte gehen nur an die passende Fahrt; altes Tempo oder *geparkt seit* bleiben nicht stehen.
- **Für Tester:** Die Demo-Autos haben alle Ladewerte.

## 0.9.10 Beta
- **Neu:** Einzelne Lichter (Abblendlicht, Fernlicht, Warnblinker, Standlicht, Nebellicht) sind Kanäle, die ein Plugin belegen und du wählen kannst, wie eine einzelne Tür.
- **Behoben:** Diagnose: Der Grund, den ein Plugin nennt, steht schon beim Warten da; ein Bericht aus der Offline-Zeit zählt nicht mehr als Antwort; der Kilometerstand eines Berichts aktualisiert den Tacho-Stand; die Live-Seite bleibt nach einer Suche ohne Ergebnis nicht leer; *Erneut senden* startet nach einer Schnellsuche keine Vollsuche mehr.
- **Für Plugin-Autoren:** Sechs offizielle Kanäle zum Diagnose-Stecker (`car.diag.state`, `.adapter`, `.address`, `.firmware`, `.protocol`, `.error`; Merkmale `diag-channels`, `light-channels`). `technical_signals` ist veraltet und funktioniert weiter.
- **Für Plugin-Autoren:** `POST …/rows` (Funktion `rows-raw`) schickt die Rohwerte eigener Zeilen: je Zeile gehalten, kein freies Signal, die Antwort nennt den umgewandelten Wert.

## 0.9.9 Beta
- **Wichtiger Fehler behoben:** Wer beim Bearbeiten des Dashboards die Seite wechselt und zurückkommt, hängt nicht mehr im Bearbeiten-Modus mit einem *Fertig*-Knopf, der nichts tut.
- **Geändert:** Die Auswahl der Kachel *Fahrzeugdaten* zeigt einen Wert nicht noch einmal, wenn ihn schon eine deiner Zeilen liest.
- **Geändert:** Ein gespeicherter Passkey zeigt Gerät, deinen Namen und das Datum, wie ein Gerät für Benachrichtigungen.
- **Geändert:** Nach dem Speichern der Einstellungen einer Integration bleibst du auf der Seite.
- **Für Plugin-Autoren:** `"technical_signals"` benennt Werte, die ein Plugin über sich selbst sendet; sie fehlen in der Auswahl auf der Startseite.

## 0.9.8 Beta
- **Wichtige Fehler behoben - für alle empfohlen.**
- **Neu:** 13 weitere Kanäle der Plugin-API für Motor, Getriebe, Abgas und Partikelfilter (Gang, Drehzahl, Lade- und Raildruck, Getriebeöl-, Abgas- und Filtertemperaturen und mehr). Alle sind freiwillig.
- **Neu:** Eine Kachel *Motor und Getriebe* auf der Startseite; die Partikelfilter-Kachel zeichnet in *Ausführlich* den Filter.
- **Neu:** In den Einstellungen eines Plugins steht *Speichern* (bzw. *Hinzufügen*) in der aufgeklappten Kanalzeile, und es ist immer nur eine Zeile offen. Unter einem Fenster erscheint es nur, wenn sonst etwas geändert wurde.
- **Neu:** Die Kanalliste zeigt frei und besetzt so, wie die Seite gerade steht, schon vor dem Speichern.
- **Neu:** Eine Plugin-Galerie in der Doku zeigt jede Art von Einstellung und Seite als Bild mit den Zeilen aus `plugin.json`.
- **Schneller:** Einstellungsseiten von Plugins mit vielen Kanalzeilen öffnen und reagieren deutlich schneller.
- **Geändert:** Jeder selbst angelegte Kanal braucht einen Namen; die Kachel *Fahrzeugdaten* zeigt zu jedem Wert Kanal und aktuellen Stand.
- **Geändert:** App-Symbol und Seitenleiste zeigen das Logo der Über-Seite. Auf dem iPhone die Web-App entfernen und neu hinzufügen.
- **Geändert:** Ohne Reichweite vom Auto zeigt die Schätzung aus dem Tanken auch Tankstand, Liter und Strecke seit der vollen Tankung.
- **Verbessert:** Polnische und französische Texte korrigiert; die Test-Benachrichtigung trägt den Namen des Autos und lässt sich sofort erneut senden.
- **Für Plugin-Autoren:** zwei Kanallisten als eine zeigen (`include`), `"once": true` hält ein Zeilenfeld nach dem ersten Speichern fest, eine Seite kann bis zu drei `"manage"`-Knöpfe tragen.
- **Wichtiger Fehler behoben:** Der Neustart eines Plugins konnte eine zweite Kopie weiterlaufen lassen.
- **Wichtiger Fehler behoben:** Ein erneut gezeigter Einrichtungsschritt konnte leere Listen zeigen, und der nächste Schritt speicherte sie dann leer.
- **Behoben:** Diagnose: Fehlercodes löschen wird nicht mehr direkt nach einer Fahrt als fahrend abgelehnt; *Verbinden* behält das letzte Ergebnis; Auslesen und Schnellsuche gehen auch bei ausgeblendetem *Verbinden*-Knopf.
- **Behoben:** Eine Fahrt beginnt nicht mehr mit Minuten, in denen das Auto noch geparkt war.
- **Behoben:** Ausgabe der Umwandlung beim Tippen, das Kanalmenü von Plugins, zurückspringende verschobene Zeilen, nicht mehr einschaltbare ausgeblendete Kacheln und kleine Darstellungsfehler.

## 0.9.7 Beta
- **Neu:** Die Kachel *Fahrzeugdaten* auf der Startseite bietet jeden Wert an, den dein Auto meldet: jede Tür, jedes Fenster, jedes Rad und jedes Licht einzeln, die Werte zum Laden und zum Partikelfilter und die eigenen Kanäle der Plugins unter dem Namen des Plugins. In ihren Einstellungen hakt *Alle* alles an, *Automatisch* stellt die übliche Auswahl wieder her.
- **Verbessert:** Die Kachel lässt sich unter *Dashboard anpassen* auch dann einstellen, wenn sie gerade nichts zu zeigen hat.
- **Verbessert:** Die Warnung zum Kühlmittelstand heißt *Kühlmittelstand*, damit sie sich nicht mehr wie die Temperatur liest.

## 0.9.6 Beta
- **Live-Diagnose und wichtige Fehlerbehebungen - für alle empfohlen.**
- **Neu:** Ein Plugin, das mit dem Diagnosestecker sprechen kann, bekommt eine Live-Seite Diagnose: verbinden, Schnell oder Intensiv auslesen, Löschen nach Rückfrage und ein ELM Terminal mit Hilfe. Dafür braucht es ein Plugin, das das anbietet.
- **Neu:** Das ELM Terminal erklärt jede Fehlerantwort eines Steuergeräts und des Steckers in Worten.
- **Neu:** Plugin API: der Aufruf `diag-session` für eine Live-Verbindung und `scan-aside` - beim Lesen der Scans steht dabei, welche Codes erledigt oder ausgeblendet sind und wie viele offen sind.
- **Verbessert:** Gezählt werden nur noch offene Fehlercodes. Die Kachel Sicherheit auf der Startseite zeigt zuerst ihre Anzahl.
- **Verbessert:** Ein Fehlercode trägt *Erledigt* und *Dauerhaft ausblenden* als zwei Symbole; ein Steuergerät zeigt auch seine Hardware-Version.
- **Verbessert:** Jedes Steuergerät hält seine eigene Geschichte (erledigt, nicht mehr da, ausgeblendet) mit Datum und Uhrzeit fest, statt einer Liste ganzer Scans. Das Anfrage-Protokoll steht nicht mehr auf der Seite.
- **Wichtige Fehlerbehebung:** Nach einer unbeantworteten Diagnose konnte die Seite Diagnose 30 Sekunden zum Öffnen brauchen.
- **Wichtige Fehlerbehebung:** Installieren oder Aktualisieren direkt nach einer neuen Version der Quelle liest Liste und Beschreibung jetzt frisch.

## 0.9.5 Beta
- **Sicherheit:** Der Dienst eines Plugins konnte in seinem Datenordner eine Verknüpfung anlegen, die App hindurchschreiben lassen und so deren Rechte erlangen. Die App folgt solchen Verknüpfungen nicht mehr.
- **Sicherheit:** Plugins und Integrationen im Einrichtungsschritt eines neuen Autos kann nur noch der Administrator hinzufügen.
- **Sicherheit:** Ein mit dem Code gesperrtes Gerät sperrt jetzt auch die Seiten und Aktionen der Plugin-Dienste.
- **Sicherheit:** Ein präparierter Anmeldelink konnte nach der Anmeldung mit Passkey auf eine fremde Webseite führen.
- **Sicherheit:** Wer nicht Administrator ist, sieht in den Tabellen von Protokoll, Debug und Rohdaten und in den Zeilen der Plugin-Einstellungen nicht mehr, was ein Plugin gesendet hat.
- **Wichtiger Fehler behoben:** Ein Werksreset konnte dem System-Python das Recht zum Starten nehmen; danach starteten Plugins oder die App erst wieder, nachdem das Add-on neu gebaut war.
- **Wichtiger Fehler behoben:** Ein Betrag mit Tausenderpunkt (1.200) wurde als 1,20 gespeichert; nach abgelehntem Speichern in fremder Währung konnten ältere Tankungen ein zweites Mal umgerechnet werden.
- **Wichtiger Fehler behoben:** Ein vertippter Reifendruck (24 statt 2,4) löschte die gespeicherten Werte; er wird jetzt mit Meldung abgelehnt.
- **Wichtiger Fehler behoben:** Ein abgelehnter Wert verwarf auch die anderen: nachgereichte Daten desselben Zeitpunkts oder alles, was ein Konnektor gelesen hatte.
- **Wichtiger Fehler behoben:** Eine Fahrt endete nicht sofort, wenn das Auto kurz nach „Zündung aus“ noch einmal seine Position sendete; nach einem kurzen Halt wurden zwei Fahrten zu einer und es kam keine Meldung.
- **Wichtiger Fehler behoben:** Eine Fahrt mit mehr als zehn Minuten ohne Empfang bleibt nicht mehr in zwei Teile geteilt: später nachgelieferte Positionen werden an dieselbe Fahrt angehängt.
- **Wichtiger Fehler behoben:** Eine Meldung (auch der Alarm), die nicht gesendet werden konnte, galt als gesendet, wenn derselbe Text innerhalb von drei Minuten wieder auftrat.
- **Wichtiger Fehler behoben:** Nach einem abgelehnten Speichern der Plugin-Einstellungen waren eingetippte Umwandlungen weg, und bei zwei Feldern für einen Kanal konnte das unbenutzte gewinnen.
- **Behoben:** Ein Reifen, eine Tür, ein Fenster, ein Licht oder eine Meldung, früher gemessen als die übrigen, geht nicht mehr verloren. Ein veralteter Wert wird jetzt mit `ignored (older than the stored value)` statt `stored` beantwortet.
- **Behoben:** Eine verspätete Lieferung, die ein Signal entfernt, überschreibt oder löscht keine neueren Werte mehr.
- **Behoben:** Eine Fahrspur ändert Position und Geschwindigkeit nicht mehr, wenn ein anderes Plugin sie belegt hat; bewegt sie das Auto, verschwinden alter Ort und alte Straße.
- **Behoben:** Home-Assistant-Plugin: Passt die gewählte VIN-Entität nicht zum Auto, wird nichts gespeichert; gewählter Ort und Straße bleiben nach einer Weiterfahrt erhalten.
- **Behoben:** Über `signals` gesendete Werte erreichen die Home-Assistant-Sensoren sofort, und ein abgelehnter `history`-Eintrag wird auch bei `return=minimal` gemeldet.
- **Behoben:** Plugin-Dienste erhalten jetzt die dokumentierten Kopfzeilen `X-CA-Vehicle` und `X-CA-User` und finden selbst geschriebene Einstellungen sofort in ihrer Einstellungsdatei.
- **Behoben:** Die eigenen CSV-Dateien von Fahrten und Tankungen werden in jeder Sprache richtig wieder eingelesen.
- **Behoben:** Ein wiederkehrender Termin, aus dem Kalender geöffnet, behält seine Wiederholung; ein abgelehntes Speichern auf der Reifenseite behält das Getippte.
- **Behoben:** Ein aus einem gescannten Schreiben gebuchter Vertrag erhält die Erinnerung ans Ende; ein noch nicht verbautes Teil speichert keinen Kilometerstand; der Preis je Mehrkilometer behält seine Nachkommastellen.
- **Behoben:** Jedes Update eines Plugins oder einer Integration ließ seine alte Kopie auf der Festplatte; eine Neuinstallation ließ Sicherheitskopien, Uploads, Importe, Kartenbilder und gelöschte Datenbankzeilen zurück. Jetzt bleibt nichts Ungenutztes.
- **Behoben:** Hinweise, Texte und Handbücher, die etwas anderes sagten, als die App tut (Token, Wiederherstellungscodes, vergessenes Passwort, Namen von Einstellungen), sind korrigiert.
- **Behoben:** Über dem ersten Schalter oben in einem Einstellungsfenster steht keine Linie mehr.
- **Behoben:** Eine Tabellen-Seite zeigt Ja/Nein als Zeichen und überschreibt eine Auswahl-Gruppe mit ihren Worten statt mit dem gespeicherten Kurznamen.
- **Behoben:** Der Verschiebebalken einer sortierbaren Zeile reicht über die ganze Zeile, auch über ihre offenen Felder.
- **Behoben:** Ein Plugin, bei dem es nichts auszufüllen gibt, wird nicht mehr zum Einrichten angeboten.
- **Verbessert:** Einstellungsseiten großer Plugins sind viel kleiner, jede Lieferung eines Plugins kostet weniger, und Speichern ohne Änderung startet seinen Dienst nicht mehr neu.
- **Verbessert:** Bei den Fahrten heißt der Knopf jetzt *Export / Import*, damit man den Import findet.
- **Verbessert:** Datei-Felder haben auf allen Seiten einen Knopf im Stil der App.
- **Verbessert:** Der Verschiebebalken einer sortierbaren Zeile trägt die Farbe der Zeile.
- **Verbessert:** Nach dem Wiederherstellen eines Autos werden seine alten Fahrten sofort verdichtet; eine zu große Antwort eines Plugin-Dienstes steht im Protokoll des Plugins.
- **Verbessert:** Fahrten, *Export / Import*: Speichern, GPX-Import und CSV-Import haben je einen eigenen Abschnitt mit kurzer Erklärung; *Ortsnamen verwalten* ist jetzt ein Knopf im Formular einer Fahrt.
- **Geändert:** Der Hinweis zum Finanzamt ist bei den Fahrten und in der Fahrten-PDF entfernt.
- **Geändert:** Ein Plugin bekommt keinen Link mehr unter *Mehr* und keinen Platz in der unteren Leiste (die Karte dafür ist weg; dieselben Seiten stehen nicht mehr doppelt); seine Seiten öffnest du über seine Kachel. Integrationen behalten ihre Links.

## 0.9.4 Beta
- **Wichtiger Fehler behoben:** Die Fahrt eines geparkten Autos wurde erst abgeschlossen und „Fahrt beendet“ erst gemeldet, wenn neue Daten kamen oder die Fahrten-Seite geöffnet wurde. Die App schließt sie jetzt selbst ab, etwa zehn Minuten nach der letzten Position.

## 0.9.3 Beta
- **Wichtiger Fehler behoben:** Bei zwei Listen mit eigenen Zeilen in einem Plugin konnte die Umwandlung einer neuen Zeile bei einer Zeile der anderen Liste landen, und zwei neue Zeilen ohne Namen konnten dieselbe Kennung bekommen.
- **Wichtiger Fehler behoben:** Eine neue Zeile kam mit einer übrig gebliebenen Formel. Umwandlungen, die keine Zeile nutzen kann, werden mit diesem Update einmalig entfernt; bitte prüfe die Umwandlungen der Zeilen, die du mit 0.9.2 angelegt hast.

## 0.9.2 Beta
- **Sicherheit und wichtige Fehler behoben – für alle empfohlen.**
- **Sicherheit:** Die Fahrgestellnummer steht in keinem Protokoll und keinem Verlauf mehr, auch nicht in älteren Zeilen.
- **Sicherheit:** Eine Sicherung ohne Passphrase enthält keinen Code und keinen Schlüssel in lesbarer Form.
- **Sicherheit:** Die Tankstellensuche geht nicht mehr ins Internet, wenn das Laden aus dem Internet ausgeschaltet ist.
- **Wichtiger Fehler behoben:** Beim Wiederherstellen eines Autos konnte ein großes Plugin still fehlen und lange Listen wurden gekürzt. Jetzt kommt alles zurück, was in der App eingestellt ist: Benachrichtigungen je Auto, große Autos ungekürzt, Plugins eingerichtet und wieder aktiv, eigene Preis-Quellen und die Plugin-Tokens.
- **Wichtiger Fehler behoben:** Ein Link auf ein Auto konnte ein anderes zeigen, und eine Adresse mit Schrägstrich am Ende zeigte die Nummer statt des Namens.
- **Wichtiger Fehler behoben:** Große Einstellungsseiten eines Plugins ließen sich nicht speichern, und die Kanalauswahl konnte nach einem Seitenwechsel leer sein.
- **Wichtiger Fehler behoben:** Der Schalter, der die nächste Hauptuntersuchung aus einem gescannten Fahrzeugschein übernimmt, speicherte nichts, und die Vorlaufzeit für Termine war ausgeblendet, solange die Meldung zum niedrigen Tank aus war.
- **Neu:** Ein **Löschen**-Fenster auf der Protokollseite eines Plugins: Du hakst an, was weg soll – Protokollzeilen und Verkehr, Datenpunkte und Verlauf, Rohdaten und Verbindungskarte, die Werte des Autos, die nur dieses Plugin geschickt hat, die Einstellungen des Plugins. Protokoll und Rohdaten haben in den Einstellungen je einen eigenen Knopf *Leeren*.
- **Neu:** Nichts bleibt liegen: Zeile löschen, Kanal wechseln oder Plugin deinstallieren entfernt auch Datenpunkte, Verlauf, Rohdaten, Diagramme und den letzten Wert, den nur dieses Plugin geschickt hat.
- **Neu:** **Datenbank aufräumen** (Einstellungen, System) entfernt Überflüssiges, zeigt den gesparten Platz und läuft wöchentlich von selbst.
- **Neu:** Die **Alarmanlage** des Autos: ein neuer Kanal `alarm_state` (ungesichert, gesichert, Alarm, aus) für Plugins, Home Assistant und MQTT; die Sicherheitsseite zeigt ihn, und geht der Alarm los, kommt sofort eine Nachricht (standardmäßig an).
- **Neu:** Während eine Fahrt aufgezeichnet wird, steht ihre Leiste auch oben auf der Fahrten-Seite.
- **Neu:** Ein Knopf neben einem empfangenen Wert sendet das Ergebnis der Umwandlung sofort an den Kanal.
- **Neu:** Kacheln schauen voraus: AdBlue, nächstes Tanken in Tagen, Kilometer im Jahr und wann der Partikelfilter wohl wieder regeneriert.
- **Verbessert:** Startseite und Sicherheitsseite öffnen schneller, die Einstellungsseite eines Plugins ist etwa halb so groß, und unveränderte Werte werden nicht noch einmal gesendet.
- **Verbessert:** Strecken älterer Fahrten brauchen nur etwa ein Fünftel des Platzes, ohne Verlust. Zurück auf eine ältere Version geht nur mit der Sicherung von vor dem Update.
- **Verbessert:** In der Werkstatt stehen beim Anlegen schon das heutige Datum und der aktuelle Kilometerstand, *Erledigt* sagt in der Nachfrage, was neu gesetzt wird, und die Seite zu den Kurzstrecken sagt klar, wie es steht.
- **Verbessert:** Karten und Preise aus dem Internet laden wird einmal direkt auf der Seite gefragt; der Schalter *Tanken im Ausland* entfällt.
- **Verbessert:** Die Einstellungen eines Plugins sind ruhiger: *Dateien fürs Auto* zeigt, was im Auto ist, die neueste Version und die Datei zum Download, und die Protokolleinstellungen speichern beim Antippen.
- **Verbessert:** Kommt die App aus dem Hintergrund, erscheinen neue Werte von selbst, der sanfte Tipp geht am iPhone wieder, der Fahrstil hat sieben Namen und einen Balken je Teil, und Knöpfe und Abstände sehen überall gleich aus.
- **Für Plugin-Bauer:** Ein Signal, das genau wie ein Kanal mit einem Wert heißt (z. B. `alarm_state`), füllt auch diesen Kanal (nicht Kilometerstand und Fahrgestellnummer) – außer bei einer Zeile des Plugins mit diesem Namen, die nicht damit verbunden ist. Außerdem: Ausgabefeld, Zeilen mit Kanalnamen oder id, eigenes Symbol, ein Kanal je Feld, keine Grenze von 60 Feldern oder Zeilen mehr, und die neue Handbuchseite *Werte umwandeln*.
- **Mit echten Daten geprüft:** viele echte Fahrzeugdaten – hunderte Fahrten, tausende Positionen und Messwerte, mehrere Plugins und Integrationen, die laufend Daten liefern.

## 0.9.1 Beta
- **Tempo:** Seiten eines Autos mit mehreren Plugins und Integrationen waren seit 0.8.24 langsam (rund eine Sekunde je Seite); sie öffnen wieder schnell.

## 0.9.0 Beta
- **Plugins und Integrationen bekommen saubere Kanäle: eigene Kanäle tragen den Namen ihres Plugins, späte Werte behalten ihre Zeit, und jeder Fehler eines Plugins steht im Protokoll.**
- **Sicherheit:** Ein *Aktualisieren*, das ein Administrator drückt, behält jetzt die Freigabe, die beim Installieren des Pakets gegeben wurde - auch wenn sich die eigenen Stile oder Skripte (`custom.css` / `custom.js`) des Pakets im Update geändert haben. Das Installieren IST die Freigabe; nichts aktualisiert sich von selbst. Fremde Namen werden weiter geprüft: Ein Plugin kann keinen offiziellen Kanal des Autos unter dem Namen eines anderen Plugins schreiben.
- **Neu:** Eigene Kanäle: Ein Wert ohne offiziellen Kanal heißt `<Plugin-Kennung>.<Name>`, und nur dieses Plugin schreibt ihn. Vorerst wird jeder andere Name noch angenommen (ein älteres Plugin läuft weiter), das Protokoll sagt, dass er umbenannt werden soll; später werden solche Namen abgelehnt, vorher angekündigt. Entfernen eines Plugins oder ein Update, das einen Kanal nicht mehr nennt, entfernt diese eigenen Kanäle mit Werten und Diagrammpunkten.
- **Neu:** Späte Werte behalten ihre Zeit. Alles, was ein Plugin Tage später liefert (bis 3 Tage: ein `batch` mit `history`, die Signale, die Diagramm-Reihen, die Streckenpunkte), wird mit der Zeit gespeichert, zu der es GEMESSEN wurde; ein älterer Wert überschreibt nie einen neueren. Ein spät bemerkter Tanksprung oder Ladevorgang trägt das Datum seiner Messung, und ein später Kilometerstand gehört zu seinem Tag (ein von Hand getippter Stand bleibt der neueste).
- **Neu:** Fehler eines Plugins werden gemeldet: Jeder abgelehnte Aufruf (falsches Feld oder falscher Wert) und jedes Feld, das nicht gespeichert wird, weil ein anderes Plugin seine Schnittstelle belegt hat, steht als Warnung im Protokoll des Plugins UND im Protokoll des Add-ons, mit dem Grund (dieselbe höchstens alle 10 Minuten).
- **Neu:** Die Warnleiste zeigt die Asche des Ölfilters (Warnung ab 90 % der Grenze). Neue Seite *Alle Kanäle auf einer Seite* (`docs/channels.de.md`) listet jeden Kanal mit Typ, Einheit und Grenzen.
- **Geändert:** Alte freie Signale, die ein Kanal mit Zahl oder Ja / Nein sind (etwa `power.clamp15`), werden einmal in den offiziellen Kanal KOPIERT (mit ihrer Zeit); das freie Signal bleibt, damit ein Plugin, das es zurückliest, weiterläuft. Vorher legt die App eine Kopie der Datenbank an.
- **Verbessert:** Das Paket der Designseiten (Plugin und Integration) wird auch im normalen Add-on angeboten, nicht mehr nur im Entwickler-Add-on.
- **Behoben:** Ein spät bemerkter Tanksprung verschluckt keine später gemachte echte Betankung mehr; ein spätes Ladeende trägt das Datum seiner Messung.
- Keine weiteren wichtigen Fehler in diesem Release behoben.

## 0.8.24 Beta
- **Eine Warnleiste unter dem Bild des Autos, aus Symbolen, die du pro Auto ein- und ausschalten kannst.**
- **Sicherheit:** In dieser Version gibt es keine Sicherheitsänderungen.
- **Neu:** Die Startseite zeigt unter dem Bild des Autos eine **Warnleiste**: nur Symbole, zuerst grün, dann gelb, dann rot. Ein Tippen öffnet ein Feld mit Titel und Wert, ein zweites Tippen öffnet die Seite dazu, ein anderes Feld oder 10 Sekunden schließen es wieder. Felder: Zündung, Diagnose, Meldungen, Partikelfilter, Tanken und Laden (mit Prozent und Restzeit), Tanken eintragen, AdBlue, Additiv, 12-V-Batterie, Reifen, Ölstand und Öltemperatur, Waschwasser, Bremsbeläge, Bremsflüssigkeit, Kühlmittel, Türen und Fenster, nicht abgeschlossen, Feststellbremse, Licht, Glatteis, Klima, Ladefehler, Service fällig, Wartung, HU, Termine, lange abgestellt und alte Daten. Ein Feld erscheint nur, wenn das Auto oder die App den Wert hat.
- **Neu:** *Dashboard anpassen* zeigt jedes Feld der Leiste: Antippen schaltet es für dieses Auto ein oder aus; Felder ohne Kanal sind grau und gepunktet und unter *Fehlende Kanäle* gesammelt. Die Einstellungen des Autos (Reiter Auto) enthalten dieselben Schalter, die Grenzwerte (zum Beispiel Tage vor der HU) und eine Vorschau mit ausgedachten Werten.
- **Neu:** Fünf Kanäle für die Plugin-API, die Home-Assistant-Brücke und MQTT: `washer_low`, `brake_pad_warning`, `coolant_low`, `brake_fluid_low` (ja / nein) und `additive_level_pct` (Diesel). Sie stehen in den Fahrzeugdaten, den Kanal-Auswahlen, der Verbindungskarte und beiden API-Dokus.
- **Geändert:** Die zwei Reihen über dem Bild (Zündung, Türen und Fenster) und die Chips für HU und Wartung darunter sind jetzt Felder der Warnleiste. Das Diagnose-Feld zeigt nur dann ein Motor-Symbol, wenn ein Steuergerät von Motor oder Antrieb einen Fehler hat.
- **Behoben:** Im Fenster *Foto und Video* sind die drei Auswahlfelder des Video-Hintergrunds wieder gleich hoch und verdecken die Zeile darüber nicht mehr.
- Keine weiteren wichtigen Fehler in dieser Version behoben.

## 0.8.23 Beta
- **Pakete dürfen ihr eigenes Aussehen mitbringen (vom Administrator freigegeben), drei persönliche Schalter an einem Ort, leichtere Seiten, und die Suche nach Tankstellen geht wieder, wenn der Kartenserver ausfällt.**
- **Sicherheit:** Die neuen eigenen Skripte und Stile eines Pakets (`custom.js` / `custom.css`) laufen erst, nachdem ein Administrator genau diese Bytes freigegeben hat - die Freigabeseite zeigt die volle Prüfsumme und eine Warnung, eine geänderte Datei braucht eine neue Freigabe (auch bei *Aktualisieren*), und ein Skript läuft nur auf den eigenen Seiten des Pakets. Die App bereinigt das Stylesheet, bevor es ausgeliefert wird: Es gilt nur unterhalb der Seite des Pakets, und ein Selektor, Wert oder eine Bedingung, die nicht in sich geschlossen ist (die ein Browser anders lesen könnte), wird weggelassen. Keine weiteren Sicherheitsfixes in dieser Version.
- **Neu:** Die persönlichen Einstellungen (Reiter Benutzer) enthalten jetzt drei Schalter zusammen: *Sanfter Tipp bei der unteren Leiste* und *Zoomen erlauben* (dorthin verschoben) und neu *Sweep-Animation auf der Startseite* (standardmäßig aus): Die Balken und Marken der Kacheln fahren beim Öffnen der Startseite einmal von 0 auf ihren Wert (danach für dieses Auto auf dem Gerät 5 Minuten nicht wieder) - nicht bei neuen Werten, nie wenn das Gerät weniger Bewegung wünscht.
- **Neu:** Ein Paket mit Seiten darf **eigene Stile und eigenen Code für diese Seiten** mitbringen (`custom.css` bis 40 KB, `custom.js` bis 60 KB, in seinen `files` genannt). Sie laden nur auf den eigenen Seiten des Pakets, nur nachdem ein Administrator genau diese Dateien freigegeben hat (die Freigabeseite zeigt die volle Prüfsumme und eine Warnung; eine geänderte Datei braucht eine neue Freigabe), das Stylesheet wird auf die Seiten des Pakets eingegrenzt und von der App bereinigt (keine Adressen von außen, nichts fest auf dem Bildschirm). Die Wertzellen einer Anzeigeseite tragen dafür `data-shape`, `data-pct` und `--v`, und ein Ring oder Balken darf `"animate": "sweep"` verlangen - er fährt beim Öffnen der Seite von 0 auf 100 % auf den Wert, von der App gemacht.
- **Schneller:** Skripte und Stylesheets werden ohne Kommentarzeilen, Einrückung und überflüssige Leerzeichen ausgeliefert (die Dateien selbst bleiben unverändert). Ein erster Besuch lädt rund 13 KB weniger (166,6 auf 153,6 KB, allein die Skripte 54,1 auf 43,0 KB).
- **Neu:** Ein Feld einer Zeile in einer `items`-Einstellung darf `"width": "half"` verlangen - zwei solche Felder stehen nebeneinander in einer Zeile (ein Plugin kann eine Auswahl neben eine andere setzen). Eine Zeile darf jetzt bis zu 12 Felder haben (vorher 10). Beides sind freiwillige Zugaben; ältere Pakete sind nicht betroffen.
- **Geändert:** Die Karte der Preisquellen zeigt kein „in Benutzung“ mehr an einer Quelle - der Schlüssel-Zustand von Tankerkönig (verbunden, abgelehnt, ...) sagt, was zählt.
- **Behoben:** Im Adressfeld der Tankstellensuche sitzt der runde Such-Knopf nicht mehr direkt am Rand.
- **Geändert:** Eine aufgezeichnete Fahrt nennt ihre Quelle nur mit dem Namen des Plugins („Example car“), ohne Version; die Version bleibt bei der Fahrt gespeichert.
- **Behoben:** Die Suche nach Tankstellen und Ladepunkten scheitert nicht mehr mit „Der Tankstellen-Dienst antwortet nicht“, wenn der Hauptserver der Kartendaten (Overpass) ausgefallen oder überlastet ist: Dieselbe Frage (das Gebiet der Suche: Position und Radius) geht an drei andere öffentliche Server mit derselben Software weiter (overpass.openstreetmap.fr, overpass.kumi.systems, overpass.private.coffee - andere Betreiber als der Hauptserver), und ein Server, der mit einer Fehlerseite antwortet, zählt als keine Antwort. Im Ausland (wo nur die Kartendaten genutzt werden) funktioniert die Suche wieder.
- **Verbessert:** Die Karte der Preisquellen zeigt, ob der Tankerkönig-Schlüssel funktioniert: *Verbunden*, *Schlüssel abgelehnt*, *Tankerkönig meldet einen Fehler*, *nicht erreichbar* oder *noch nicht geprüft* (und wann er zuletzt gesehen wurde). Der Schlüssel wird beim Speichern einmal mit einer kleinen Anfrage angesehen, und jede Suche zeigt, was sie gefunden hat. Der Schlüssel selbst wird nie angezeigt oder protokolliert.
- **Behoben:** Der Update-Hinweis unten links nennt jede Art in einer eigenen Zeile - System, Plugins, Integrationen, neue Plugins, neue Integrationen - und jede öffnet ihre eigene Seite (ein Integrations-Update führt nicht mehr auf die Plugin-Seite).
- Keine weiteren wichtigen Fehler in dieser Version behoben.

## 0.8.22 Beta
- **Verbessert und abgesichert: Plugins zeichnen Seiten wie Integrationen, Links und Knöpfe in Textseiten, und die Bibliotheken sind aktuell - mit Sicherheitsfixes.**
- **Sicherheit:** urllib3 2.8.1 schließt zwei Lücken mit hohem Schweregrad in der Bibliothek, die die App für ihre Web-Anfragen nutzt: Proxy-Kopfzeilen, die bei Weiterleitungen durch Tunnel offengelegt wurden, und gzip-Ströme aus mehreren Teilen, die Daten wiederholen und den Speicher füllen konnten. Ebenfalls aktualisiert: FastAPI 0.168.1, uvicorn 0.58.0, multidict 7.3.0, http-ece 1.2.2. Die ganze Testreihe lief gegen die neuen Versionen.
- **Neu:** Ein Plugin darf dieselben Seiten beschreiben wie eine Integration (Werte als Ringe, Balken und Zahlen, Tabellen, Diagramme, Texte, Listen), und die App zeichnet sie im selben Design. `reminders` eines Plugins laufen wie die einer Integration.
- **Neu:** Eine Textseite darf einen Link (nur `https`) und einen Knopf des Pakets enthalten, neben Überschriften, Absätzen und Listen.
- **Neu:** Ein Knopf in einer Tabellenzeile antwortet mit einer kleinen Meldung des Plugins (Info, Warnung oder Fehler), ohne die Seite zu verlassen; danach liest sich die Tabelle neu.
- **Geändert:** In der Web-App EINES Autos auf dem Handy entfällt der Autoname unter dem Seitentitel (mehr Platz oben; die Knöpfe bleiben mittig zur Kopfzeile).
- **Behoben:** Der Kopf der eigenen Seite eines Pakets (zum Beispiel der Klang-Editor) lag in der installierten iPhone-App unter Uhr und Insel; er beginnt jetzt unter der Statusleiste. Auf dem Handy sind Kopf und Fußzeile je eine schlanke Zeile, die Fußzeile lässt den Spruch weg und hält Abstand zur Home-Leiste.
- **Neu:** Sicherheit, Diagnose: Eine Zeile über den Steuergeräten sagt, wie viele ausgelesen wurden und wie viele Fehler haben (je Gerät mit Fehlern ein Chip, der dorthin springt), saubere Geräte sind auf eine Zeile zugeklappt, und ein Filter zeigt nur die Geräte mit Fehlern.
- **Verbessert:** Tabellenseiten sind auf dem Handy eine Liste von Karten: der erste Wert als Titel, jeder weitere Wert in einer eigenen Zeile mit seinem Spaltennamen, leere Werte entfallen, die Knöpfe unten. Die Spalte, die nur das Symbol enthält, erscheint nicht mehr als Spalte.
- **Neu:** Ein Schalter in jeder Zeile einer Tabellenseite (`row_switch`) schaltet eine Ja/Nein-Einstellung eines Pakets ein oder aus und fragt auf Wunsch vor dem Ausschalten.
- **Neu:** Tabellenseiten: ein Stand je Gruppe (`group_note`), die Reihenfolge der Gruppen (`group_order`), eine Zeile, die eine Seite öffnet (`row_page`), eine kleine Kurve, die sich unter einer Zeile aufklappt (`series_field`); eine Zeile ohne Schlüssel bekommt keine Zeilenknöpfe. Eine Seite darf auf ein Plugin warten (`needs_plugin`), und eine Kachel aus einer Zeile lässt sich von der Zeile einfärben (`color_field`).
- **Neu:** Eine lange Tabellenseite kommt in Stücken zu 50 Zeilen; *Weitere laden* holt die nächsten (Suche und Sortierung bleiben), so wartet nichts auf Zeilen, die niemand angeschaut hat.
- **Neu:** Eine Textseite darf einen Hinweis-Kasten (`note`, Stufe info, warn oder error) und eine Hilfe zum Aufklappen (`more` mit `title`) enthalten.
- **Schneller:** Die Fahrtenseite misst die offene GPS-Spur nur noch neu, wenn sie sich geändert hat (oder nach einer Minute), nicht bei jedem Besuch - die Seiten des Fahrtenbuchs mit langer Spur öffnen etwa 100 ms schneller.
- **Neu:** Ein Knopf mit `"place": "row"` steht nur an den Zeilen einer Tabellenseite (nicht auf der Kachel, nicht in den Einstellungen, zählt in keine der beiden Grenzen).
- **Neu:** Eine Tabellenzeile einer Integration darf einen Knopf des zugehörigen Plugins tragen (`row_buttons`: `<Paket-Id>:<Knopf-Id>`).
- **Neu:** Eine Tabellenseite darf nach Spaltenköpfen sortieren, mit einem Suchfeld filtern, ein Symbol vor einer Zeile zeigen und Knöpfe des Pakets in jeder Zeile tragen (das Plugin bekommt die Zeile, auf der gedrückt wurde).
- **Neu:** Ein Schalter eines Pakets darf vor dem Ausschalten fragen (`confirm_off`), für das, was sich nicht zurücknehmen lässt.
- **Entfernt:** Der Knopf *Aus altem Paket übernehmen* ist wieder weg; er war ein einmaliger Umzug eines Pakets zum Nachfolger. Ein ausgeschaltetes Paket hält die Adressen seines Dienstes nicht mehr fest.
- **Für Paket-Autoren:** `tools/design_pages.py` ist ein erfundenes Paket mit jeder Art Seite, für ein Plugin und für eine Integration, um ein neues Aussehen auf einmal zu sehen. `docs/building-blocks.de.md` sagt, wohin die Reise geht.
- Keine weiteren wichtigen Fehler in dieser Version behoben.

## 0.8.21 Beta
- **Neu und verbessert: Aus altem Paket übernehmen, Namen in den Adressen und reichere Seiten für Integrationen - keine Sicherheitskorrekturen in dieser Version.**
- **Neu:** *Aus altem Paket übernehmen* auf der Einstellungsseite eines Plugins oder einer Integration: kopiert die Einstellungen, das Verbindungs-Token (es wandert, eine Datei oder Karte, die es enthält, passt weiter), die Kanalzuordnungen, die Zeilen der Seiten, das Protokoll, die gespeicherten Werte, die Grenzen und Farben der Kacheln und die Dateien des Datenordners des Dienstes aus einem älteren Paket desselben Autos. Das alte Paket bleibt, ausgeschaltet. Die Freigabe eines Dienstes wird nie übernommen.
- **Neu:** Adressen mit Namen statt Nummern: `/v/<Auto>/plugins/<Paket-Kennung>/...`, `/v/<Auto>/integrations/<Paket-Kennung>/...`, flache Listenseiten (`/fuel`, `/maintenance`, `/trips`, ...) sowie `/costs` und `/vehicle`. Jede alte Adresse wird auf die neue weitergeleitet (Formular und Query bleiben); `/api/v1` und die Adressen der Dienste bleiben unberührt.
- **Neu:** Integrationen zeichnen eigene Seiten: Kacheln mit Ringen, Balken und Zahlen, innere Reiter, Tabellen, Diagramme über die letzten Fahrten (3 / 5 / 10 / 20) mit Zoom, reine Textseiten, bis zu zehn Seiten, versteckte Hilfsseiten. Grenzen und Farben je Kachel stellt man in einem kleinen Fenster ein.
- **Neu:** Jede Integration hat eine Einstellungsseite mit Protokoll und der Karte zum Deinstallieren; das Plugin-Protokoll zeigt den vollständigen aktuellen Zustand, die Datenverkehr-Zeilen und was gesendet wurde, und lädt sich selbst nach.
- **Neu:** Ein Paket darf bis zu zehn kleine Felder je Zeile eines Katalogs haben (vorher acht). `POST /api/v1/vehicles/{id}/series` nimmt Werte über die Zeit entgegen. Jeder Kanal ist von jeder Schnittstelle aus erreichbar (Auswahl, Symbol, Beispiel, dokumentiert).
- **Verbessert:** Das Fenster, das vor dem Entfernen fragt, hat einen Rahmen und der rote Knopf ist das kräftige Rot der App. Werte nutzen das Dezimalzeichen der Sprache.
- **Verbessert:** Ein ausgeschaltetes Paket hält keine Route seines Dienstes, so lässt sich ein Ersatz freigeben; es lässt sich nicht wieder einschalten, solange der Ersatz die Routen hält.
- **Verbessert:** Was ein Dienst auf seinen eigenen Routen antwortet, wird Byte für Byte weitergegeben.
- **Hinweis:** In der Dokumentation steht der Entwurf eines gemeinsamen Baukastens für Plugins und Integrationen (`building-blocks.de.md`); noch ändert er nichts an der Arbeit der Pakete.

## 0.8.20 Beta
- **Neu und verbessert: ein klarerer Partikelfilter, eine Kachel für die 12-V-Batterie und ruhigere Zahlen - keine Sicherheitskorrekturen in diesem Release.**
- **Neu:** Eine Seite für den Partikelfilter eines Diesels (auf die Kachel tippen): was das Auto jetzt meldet, was die Werte bedeuten und deine Grenzen.
- **Verbessert:** Die Partikelfilter-Kachel hat eine Skala mit deinen gelben und roten Zonen und einer Marke, wo der Ruß gerade steht, dazu einen Balken für die Ölasche. Sie wird neu gezeichnet, sobald du eine Grenze wählst - vorher zeigte sich die neue Grenze erst nach dem Neuladen.
- **Neu:** Eine Kachel für die 12-V-Batterie mit der Ruhespannung. Unter 11,9 V wird sie gelb und sagt, dass die Batterie geladen werden soll, weil das Auto sonst vielleicht nicht sicher startet.
- **Verbessert:** Zahl und Einheit (650 km, 4,9 g, 10 l/100 km) werden bei einem Zeilenumbruch nie mehr getrennt - auf jeder Seite und in jeder Sprache.
- **Verbessert:** Die Reifenseite öffnet auf dem Tab des montierten Satzes (Sommer, wenn keiner montiert ist).
- **Neu:** Drei optionale Kanäle (`dpf_soot_warn_g`, `dpf_soot_max_g`, `oil_ash_max_g`) lassen ein Auto oder Plugin die Grenzen seines Partikelfilters melden. Die Partikelfilter-Kachel und -Seite nehmen sie dann statt deiner eigenen Zahlen, einzeln; was das Auto nicht meldet, bleibt deine Wahl.

## 0.8.19 Beta
- **Sicherheit - dieses Update wird allen empfohlen, die Plugins mit einem Dienst nutzen.**
- **Sicherheit:** Seiten und Antworten von Plugin-Diensten tragen jetzt sichere Standard-Header: der Browser darf den Typ einer Datei nicht erraten, Links geben nur die Adresse dieser Seite als Herkunft weiter, fremde Seiten dürfen eine Plugin-Seite nicht einbetten, und eine Plugin-Seite kann ihre Formulare oder ihre Basis-Adresse nicht auf eine fremde Seite richten. Setzt ein Plugin einen dieser Header selbst, bleibt seiner.
- **Stabilität:** Lieferungen von Plugins (Daten, Protokolle, Spuren, Ereignisse, Scans, Fahrten, Tankungen, Signale, Pakete, Plugin-Einstellungen) halten den Rest der App beim Schreiben nicht mehr auf. Die Seiten bleiben schnell, auch wenn ein Plugin viel auf einmal sendet; die Lieferungen werden weiter nacheinander gespeichert, eine wiederholte Lieferung wird also nie doppelt gespeichert.
- **Neu:** Eine Seite mit den Namen deiner Orte (Zuhause, Arbeit, ...) unter Fahrten: einen Ort umbenennen, seinen Radius ändern oder ihn löschen.
- **Neu:** Die Über-Seite hat ein eigenes Fenster für Ko-fi und für den Telegram-Chat, je mit Logo, kurzem Text und Knopf. Das kleine Info-Symbol steht nur noch bei echten Erklärungen.
- **Verbessert:** "1 Eintrag", "1 Fahrt" statt "1 Einträge" - auf Deutsch, Englisch, Polnisch und Französisch.
- **Verbessert:** Die Schnittstellen-Seite eines Pakets ist übersetzt.
- **Verbessert:** Der Fahrten-Export (CSV und PDF) folgt jetzt den Einheiten des Servers (Meilen statt Kilometer, wenn du das gewählt hast).

## 0.8.18 Beta
- **Wichtiger Fehler behoben - dieses Update ist für alle empfohlen, die ein Auto über ein Plugin verbinden.**
- **Wichtiger Fehler behoben:** Nach einem erneuten Start eines Plugins (Update oder Neustart) sieht das Auto nicht mehr so aus, als wäre es gerade an gewesen. Warnliste, Fälligkeiten (Ölwechsel, Service) und die FIN zählen nicht mehr als Lebenszeichen; der Chip „Zuletzt gemeldet" und „Verbunden" folgen den echten Signalen (Zündung, Position, Geschwindigkeit, Messwerte).
- **Neu:** Der Community-Chat auf Telegram ist überall verlinkt: auf der Über-Seite (Knopf), in den Readmes, auf der Add-on-Seite, im Handbuch und im Issue-Formular. Die angeheftete Nachricht dort zeigt immer das neueste Release und die Developer-Version.
- **Verbessert:** Dieses Changelog ist jetzt eine flache Liste, ein fettes Wort am Zeilenanfang sagt, was es ist (Sicherheit, Wichtiger Fehler behoben, Stabilität, Neu, Verbessert).

## 0.8.17 Beta
- **Sicherheit und wichtige Fehlerbehebungen - dieses Update ist für alle empfohlen.**
- **Sicherheit:** Systemeinstellungen (Zeitzone, Datum und Uhrzeit, Navigation, MQTT-Broker, Preise, Google) und die rohe Kopie der Datenbank können nur Administratoren öffnen und ändern. Vorher konnte das jede angemeldete Person.
- **Sicherheit:** Ein Plugin-Dienst, der auf demselben Gerät läuft, erreicht die Seiten der App nicht mehr (Sicherung, Passwörter, Zurücksetzen). Dienste arbeiten wie vorgesehen über die Plugin-API mit ihrem Token.
- **Sicherheit:** Der Ordner mit Dokumenten und Fotos bleibt für Plugin-Dienste auch nach einer Wiederherstellung aus einer Sicherung geschlossen.
- **Sicherheit:** Die Sprache der App ist eine Wahl für die ganze App und kann nur von Administratoren geändert werden.
- **Wichtiger Fehler behoben:** Eine aufgezeichnete Fahrt behält ihre Strecke, wenn du nur Kategorie oder Zweck änderst. Vorher wurde die Strecke gelöscht, und die Fahrt fiel aus den Summen und dem Fahrtenbuch.
- **Wichtiger Fehler behoben:** Eine Position mit Zeit in der Zukunft kann die Position des Autos nicht mehr einfrieren und die laufende Fahrt nicht mehr verstecken.
- **Wichtiger Fehler behoben:** Zahlen wie nan oder inf werden in Formularen abgelehnt. Gespeichert konnten sie eine Seite dauerhaft kaputt machen.
- **Wichtiger Fehler behoben:** Plug-in-Hybrid: Eine Ladung fällt nicht mehr weg, weil am selben Tag getankt wurde, und die Reichweite nutzt nur den Haupttank.
- **Wichtiger Fehler behoben:** Meilen pro kWh wurden 2,6-mal zu hoch umgerechnet. Jetzt stimmt es.
- **Wichtiger Fehler behoben:** Eine wiederhergestellte Fahrzeugsicherung behält den Termin zum Vertragsende (keine doppelten Erinnerungen mehr).
- **Wichtiger Fehler behoben:** Fahrten aus einer GPX-Datei nutzen die Ortszeit, wie alle anderen Fahrten.
- **Stabilität:** Die App hält die Datenbank nicht mehr fest, während sie auf das Netz wartet (Quellen, Update-Suche). Plugin-API und Seiten bleiben ansprechbar.
- **Stabilität:** Das Entziehen der Freigabe eines Plugin-Dienstes hängt nicht mehr 30 Sekunden.
- **Stabilität:** Ein langsamer Dienst in einem Einrichtungsschritt hält nicht mehr die ganze App an.
- **Stabilität:** Eine fehlgeschlagene Update-Suche (keine Verbindung) wird nach einer Stunde wiederholt, nicht bei jedem Durchlauf. Die Spur eines Autos wird stufenweise gekürzt, die Lieferungen sind schneller.
- **Neu:** Nachlieferungen eines Autos ohne Verbindung gelten bis zu 3 Tage (Feature `history-3d`). Spät gelieferte erste Positionen schieben den Start einer Fahrt nach vorn, sie behält ihren echten Start.
- **Neu:** Web-App auf dem Home-Bildschirm: Nach einer Minute oder mehr im Hintergrund wird die Seite neu gelesen, und du bleibst an deiner Stelle. Nicht, während du tippst, eine Liste sortierst oder ein Video läuft.
- **Verbessert:** Die Hinweise unten in der Seitenleiste verschwinden sofort, nachdem du die Seite geöffnet hast.
- **Verbessert:** Die Namensfelder einer Fahrt bleiben leer; die Adresse ist der Hinweis darin.

## 0.8.16 Beta
- Nachlieferungen eines Autos ohne Verbindung gelten bis zu 3 Tage, und spät gelieferte erste Positionen schieben den Start einer Fahrt nach vorn. Die Hinweise in der Seitenleiste verschwinden sofort, nachdem du die Seite geöffnet hast. Die Namensfelder einer Fahrt bleiben leer, die Adresse ist der Hinweis darin.

## 0.8.15 Beta
- Neue optionale Integration Tuning (Umbaustufen, Teile, Tune-Versionen mit Hex-Vergleich, Messungen, Getriebeänderungen, Nachweise), unter Integrationen und im Assistenten beim neuen Auto angeboten; das Menü nennt Integrationen in der Sprache der Seite; Demo-Autos bringen zwei gespeicherte Fehlersuchen mit; eine Umwandlung in einer neuen Plugin-Zeile geht beim ersten Speichern nicht verloren; die Ortsnamen einer Fahrt beginnen mit ihrer Adresse; die Karte Nach Aufruf folgt dem Zeitraum; MCP löscht Kilometerstände und behält die Reihenfolge nicht genannter Seiten.

## 0.8.14 Beta
- Neues Fenster Datenverbrauch unter Über (alle Plugins, die App selbst, Anfrage-Protokoll, MB pro 100 km); späte Daten können nach einer Lücke nachgesendet werden (Verlauf, Doppelprüfung, Zähler je Absender); mehr MCP-Werkzeuge (Widgets, Navigation, Erinnerungen, Werkstatt, Kilometerstand, Tanken, bestätigte Befehle); ein Fortschrittsbalken für das Scannen von Beleg, Kilometerstand-Foto, Fahrzeugschein und Dokumenten, mit echtem Upload-Prozent, schnellerem Lesen und gelesenen gedrehten Belegen.

## 0.8.13 Beta
- Datenverbrauch als Kachel auf Home und im Design der Funktionszeilen; Plugin-Reiterleiste mit fünf Reitern.

## 0.8.12 Beta
- Neuer Reiter Datenverbrauch (Plugins): wie viele Daten für das Auto hin- und hergehen, nach Kanal (Plugins, Connectors) und pro 100 km, mit Diagramm. Diagnose: Ein Löschbefehl, den niemand bestätigt, läuft nach 6 Stunden ab, ein Plugin kann einen Auftrag zurückgeben, und Verwerfen wirft ihn weg. Der Speichern-Knopf der Plugin-Einstellungen heißt immer Speichern; die Hinzufügen-Knöpfe sind auf dem Handy Symbole.

## 0.8.11 Beta
- Diagnose: Schnelle und Vollständige Suche, einzelnes Steuergerät auslesen, Teilberichte, eine aufgeräumtere Kachel, die Seite springt zurück zum bearbeiteten Steuergerät. Plugin-Einstellungen: Überschriften zwischen eigenen Zeilen, Griffe zum Sortieren eigener Einträge, bis zu 60 eigene Einträge.

## 0.8.10 Beta
- Ein Plugin kann die Fehlertexte seines Autos liefern (Feature fault-catalog-plugin); jeder Fehler sagt, woher sein Text stammt und welches Plugin das Auto gelesen hat; Korrekturen am Handy-Layout eigener Zeilen, der Fehler-Badges und Kacheln; keine (?) und kein Suchfenster mehr an den Feldern eigener Zeilen

## 0.8.9 Beta
- Plugin-Einstellungen: eigene Zeilen laufen auch ohne Kanal ('Getrennt') mit eigener Umwandlung, Felder in einer Zeile können von einem Nachbarn abhängen (show_if), neuer Lese-Endpunkt GET /api/v1/vehicles/<id>/rows, ruhigeres Layout von Schalter + Hilfe. Freie Signale ohne Zeile stehen einmal am Tag im Log des Plugins (angekündigt: eine spätere API-Version nimmt sie nur noch über eine Zeile an). Rohdaten zeigen die Fahrgestellnummer offen mit einem Ergebnis in Klartext. Korrektur: ein Lesen, das vor einem Speichern begann, konnte eine alte gespeicherte Adresse behalten.

## 0.8.8 Beta
- Neu: Partikelfilter-Werte beim Diesel (Ruß, letzte Regeneration, abgebrochene Regenerationen, Ölasche) und eine Kachel Partikelfilter mit Grenzen, die du selbst wählst. Fahrzeugdaten: bis zu 30 Werte, nach Gruppen sortiert. Ruhigere Startseite: Standort in einer Zeile, schlichte Schnell-erfassen-Knöpfe, die Seite springt bei Live-Updates nicht mehr nach oben.

## 0.8.7 Beta
- Französisch als neue Sprache der App, dank eines Beitrags aus der Community (Pull Request 20) - auch in den Standard-Paketen, und Fotos französischer Belege werden gelesen. Noch nicht von vielen gegengelesen: sag uns, wenn ein Wort komisch klingt

## 0.8.6 Beta
- Diagnose-Seite am Handy aufgeräumt: jedes Steuergerät lässt sich komplett zuklappen, zeigt nur Teilenummer und Software, und die Zahl über *Fehlerspeicher löschen* zählt die Fehler, die du siehst. Die Werte des Scans stehen oben in der Kachel

## 0.8.5 Beta
- Standortkarte während der Fahrt: eine grüne *Live*-Zeile mit Sekunden, Straße und Tempo, dazu der Balken *Fahrt wird aufgezeichnet* (seit wann, von wo, wie weit). Diagnose: einen Fehlercode als *erledigt* markieren oder *dauerhaft ausblenden* - je Steuergerät eine Liste *Erledigt / Ausgeblendet*, jede Zeile löschbar; die Gerätedaten stehen offen, mit den gelesenen Namen. Behoben: die Karte wird beim Nachladen der Live-Werte nicht mehr leer, der Hinweis *Update(s)* verschwindet nach einem Update sofort, und Live-Werte zeigen dein Dezimalzeichen

## 0.8.4 Beta
- Ort und Straße als zwei eigene Kanäle der Plugin-API. Eigene Namen für Start und Ziel von Fahrten (Ortsalias), die Straße in der aufgeklappten Fahrt, eine übersichtlichere Fahrtkarte. Plugin-Einstellungen zeigen ihre Werte in kleinen Kästen; lange Listen nennen die Anzahl nur noch einmal.

## 0.8.3 Beta
- Plugin-Einstellungen aufgeräumt: eigene Zeilen mit Name und Symbol des Kanals (sortierbar, Löschen fragt nach), ein Reiter kann getrennte Fenster mit Status im Kopf zeigen, Hilfe-Fenster mit Links, Umrechner und Beispiele für Umwandlungen und eine Suche nach bekannten Werten in einem Feld.
- Neue Seite Rohdaten: was ein Plugin je Feld gesendet hat, mit Umwandlung je Feld und Live-Vorschau. Die Freigabeseite eines Plugins ist übersichtlicher.
- Updates: ein Schalter (standardmäßig an), alle Updates installieren, Pakete auf Wunsch automatisch.

## 0.8.2 Beta
- Neu: **Zwei neue Widgets auf Home - *Schnell erfassen* und *Kosten*** (aus, bis du sie wählst). Ein neues Auto beginnt mit *Schnell erfassen*. Die Widgets für Termine, Werkstatt, Sicherheit und Tank können sich erst zeigen, wenn es wichtig wird (*Anzeigen*).
- Neu: **Tanken im Ausland** (aus, bis du es einschaltest): Du trägst die Tankung im Geld des Landes ein, in dem dein Auto steht, und die App rechnet zum Tageskurs in deine Währung um. Die Tank-Einstellungen zeigen jedes Land, das die App kennt, mit Währung, Preisquelle und Links. In Polen zeigt die App den amtlichen Höchstpreis. Im Ausland listet die Suche die Tankstellen der Karte, ohne Preise.
- Geändert: **Schneller eintragen** - ein neuer Eintrag zeigt schon den aktuellen Kilometerstand, *86.020* wird als 86.020 gelesen, und leere Felder zeigen ein Beispiel.
- Geändert: **Eine Karte *Aussehen* in den Einstellungen eines Autos** (Design, Icon, Foto und Video); jeder Bereich fügt sein eigenes Bild hinzu und sagt dabei *Wird hochgeladen …*.
- Geändert: **Klarere Linien und Fenster** - das letzte Signal heißt *heute / gestern*, die Kachel *Daten* sagt, was ihre Zahlen bedeuten, die schmale Seitenleiste zeigt Version und anstehende Updates, *Key holen* und *Speichern* stehen in einer Zeile.
- Neu: **Für Plugin-Autoren** - eine Katalog-Zeile darf ein Feld der Plugin-API vorschlagen (`default` an einem Feld vom Typ `interface`); es ist vorausgewählt, solange das Feld frei ist.
- Neu: **Dank an OBDb** auf der Seite Über (offene Abfragen und Umrechnungen vom OBD2-Stecker, CC BY-SA 4.0).

## 0.8.1 Beta
- Neu: **Ein Danke-Fenster auf der Seite Über** - wer uns was gegeben hat (die Fehlercodes in Worten stammen von OBDex; Home Assistant, OpenStreetMap, Overpass, GeoNames, Tankerkoenig, Open Charge Map, Leaflet, Material Design Icons und die Schriften), jeweils mit dem Logo des Projekts, einem Link zu seiner Seite und seiner Lizenz. Das Fenster *Gebaut mit* sagt jetzt klar, dass Claude Code geholfen hat und dass der Autor jede Zeile des Quellcodes selbst prüft.
- Neu: **Plugin-Werkstatt im Handbuch** - für alle, die Plugins schreiben: Setze die Einstellungen eines Plugins mit Knöpfen und Feldern zusammen (oder schreibe die `plugin.json`) und sieh die Einstellungsseite im Aussehen der App, live, mit Beispielen zum Loslegen. Sie läuft nur auf der Handbuchseite (Deutsch und Englisch); nichts wird gespeichert oder installiert.
- Geändert: **Jedes Fenster des Fahrzeugpasses hat sein eigenes Speichern** unten rechts, mit einer Linie darüber - kein Hochscrollen mehr. Es speichert den ganzen Pass.
- Geändert: **Die Meldung *Gespeichert* verschwindet nach einer Sekunde**, und mehrfaches Speichern zeigt nur eine Meldung.
- Geändert: **Der Reiter Diagnose sagt, dass du die Seite verlassen kannst** - die Suche läuft im Hintergrund weiter, beim Zurückkommen siehst du den Stand.
- Geändert: **Einstellungsseiten von Plugins im Design der App** - jedes Bedienelement (Schieber, runde Auswahl, Farbe, Felder) sieht aus wie der Rest der App, mit EINER Linie zwischen den Zeilen. Für Plugin-Autoren: eine Lesezeile pro Zeile, eigene Zeilen ohne Namen, einmal deklarierte Felder für alle Zeilen, Manifeste bis 90 000 Byte, Startwerte pro Zeile.
- Geändert: **Schnittstellen-Schalter sagen Verbunden / Getrennt**, und eine eigene Zeile kann wählen, welches Feld der Plugin-API sie füllt (vergebene sind ausgegraut mit dem Namen des Inhabers).
- Neu: **Plugin-API: Kanäle für einzelne Türen und Fenster** neben dem ganzen Objekt; eine Gruppe und ihre Einzelnen schließen sich aus.
- Neu: **Beim Fahrzeug-Backup wählen, was mitkommt** - Handbuch, Fahrten, Verlauf, Einstellungen, Plugins.
- Geändert: **Ruhigere Seiten** - keine endlosen Animationen auf der Verbindungskarte, ein ruhigerer FIN-Streifen im Fahrzeugpass, keine Liste jeder einzelnen Tür und jedes Fensters mehr auf der Sicherheitsseite. Das Handbuch gibt es nur auf Englisch und Deutsch (Polnisch bleibt eine Sprache der App).
- Behoben: **Kleinigkeiten** - zwei Autos mit demselben Dienst-Paket stören sich beim Bauen der Umgebung nicht mehr; Zeilen eines Katalogs, die der Autor auf *an* setzt, starten in früher installierten Plugins einmalig an; die Zeile *Weiteres* in den Navigationseinstellungen blitzt beim Laden nicht mehr; der Demo-Player versucht es beim Start noch einmal, wenn der Server noch nicht bereit ist.
- Aktualisiert: fastapi 0.166.0, uvicorn 0.56.0, pypdf 7.3.1, opentelemetry-api 1.46.1.

## 0.8.0 Beta
- Neu: **Polnisch ist die dritte Sprache** – du wählst sie in der Frage beim ersten Start oder in den Einstellungen. Geld in Złoty (die Währung hängt nicht an der Sprache: sie folgt Home Assistant, oder du wählst sie unter *Einstellungen → System → Region → Währung*), Zahlen auf polnische Art (12 345,7), die drei polnischen Wortformen für Anzahlen (eins, ein paar, viele), polnische Monatsnamen und die polnischen Buchstaben in den eigenen Schriften der App. Der Dokument-Scan liest auch polnische Rechnungen und Belege (bisher nur an ausgedachten Texten ausprobiert; ein Foto wird mit polnischer Texterkennung gelesen, wenn die App oder dein Land polnisch ist); die Texte der Pakete, die mit der App kommen, gibt es auch auf Polnisch (das Handbuch bleibt Englisch und Deutsch). Es ist eine erste Fassung – sag bitte Bescheid, wenn ein Wort falsch klingt. Die Erklärungen der Fehlercodes gibt es noch nicht auf Polnisch (sie erscheinen auf Englisch). Weitere Sprachen folgen nacheinander.
- Geändert: **Die nächste Hauptuntersuchung folgt deinem Land** – die App schätzt das Datum aus der Erstzulassung nach der Regel deines Landes (13 europäische Länder, zum Beispiel in Deutschland nach 3 Jahren, danach alle 2) und zeigt es im *Fahrzeugpass* als *Nächste HU (Schätzung)*. Dein Land ist das von Home Assistant, sonst das deiner Sprache (Deutsch: Deutschland, Polnisch: Polen, Englisch: keins); du wählst es unter *Einstellungen → System → Region → Land (HU-Fristen, Notfallkarte)*, oder *Anderes – ohne Schätzung*, wenn deins nicht dabei ist. Englisch heißt nicht mehr Deutschland: Wo das Land nicht bekannt ist, schätzt die App nichts, und das Formular sagt, wo man es einstellt. Auch die Notfallkarte beginnt mit der Region deines Landes (Deutschland, Polen), bei jedem anderen Land mit Europa. Die Schätzung ist nur eine Orientierung – ein Datum, das du einträgst, gilt immer.
- Neu: **Fehlercodes mit Worten** – zu den gängigen (allgemeinen) Fehlercodes eines Scans zeigt die App jetzt einen Titel, was der Code bedeutet, mögliche Ursachen und Symptome, ganz ohne Internet (Daten: OBDex, frei nutzbar, CC0). Auf Englisch und Deutsch; andere Sprachen zeigen den englischen Text. Codes, die nur ein Hersteller benutzt, werden nicht erklärt (die App rät nicht). Ein Fehlercode, der seit dem Scan davor NEU ist, wird einmal mit einer Nachricht gemeldet, wenn du in den Benachrichtigungen *Meldungen des Autos* eingeschaltet hast; bisher wurde das nur mit ausgedachten Scans ausprobiert. Die Codes kommen von einem Plugin, das das Auto ausliest – die App liest das Auto nicht selbst.
- Geändert: **Die Seite Sicherheit hat drei Reiter** – *Übersicht*, *Sicherheit* (Türen, Fenster, Verriegelung und die Meldungen des Autos, einzeln) und *Diagnose*. Die Reiter erscheinen nur, wenn das Auto etwas meldet und ein Plugin es gescannt hat oder scannen kann; sonst zeigt die Seite einfach, was es gibt. Die Kachel *Sicherheit* auf der Startseite zählt jetzt auch die Fehlercodes des neuesten Scans (nicht älter als 30 Tage; rot, wenn einer davon dauerhaft ist), und der Punkt an *Sicherheit* in der Leiste leuchtet ebenfalls für sie. Das Auto von oben ist ruhiger: kein Licht mehr dahinter.
- Neu: **Eine Diagnose, die du selbst beginnst** – im Reiter *Diagnose* der Seite Sicherheit stehen oben die Schritte, bis du *Diagnose beginnen* drückst. Dann dreht sich ein Ring, während die App auf das Auto wartet (mit einer Uhr, die bis zum nächsten Kontakt des Autos herunterzählt, wenn das Plugin sagt, wann das sein wird; nach höchstens zehn Minuten sagt der Reiter, dass das Auto nicht geantwortet hat). Das Ergebnis zeigt die Werte dieses Moments (wenn das Plugin sie schickt) und für jedes Steuergerät, das geantwortet hat, ein eigenes Fenster mit seinen Codes und, wo das Plugin sie liefert, seinen Gerätedaten; ein gängiger Code klappt auf und sagt, was er bedeutet und woran es liegen kann. Codes, die ein Steuergerät nur in seinem Speicher behält (gespeichert) oder die ein früherer Scan hatte und der neueste nicht mehr, stehen am Fuß seines Fensters in einem *Archiv* und zählen nicht als Fehler. Kann das Plugin einen Fehlerspeicher löschen, fragt der Knopf *Fehlerspeicher löschen* eines Steuergeräts vorher in einem Warnfenster, dessen Knopf *Ja, wirklich löschen* erst nach drei Sekunden geht. Das alles braucht ein Plugin, das das Auto auf Wunsch auslesen kann – keins der Pakete, die mit der App kommen, kann das; das Demo-Auto spielt nur ab und zu ausgedachte Scans und hat keinen Knopf. Bisher ist es mit ausgedachten Scans getestet; ein echtes Auto kann anders antworten.
- Geändert: **Für Plugin-Autoren: was ein Scan sagen darf, und neue Fähigkeiten** – ein Code mit dem Status `stored` (auch `history` oder `inactive`) zählt nicht mehr als Fehler, der jetzt da ist: Wie ein Code, den ein früherer Scan hatte und der neueste nicht mehr, steht er im *Archiv* seines Steuergeräts. Ein Code ohne Status gilt als da. Für einen Fehler, der jetzt da ist, sende `confirmed`, `pending`, `permanent` oder `sporadic` (OBD2: 03 → confirmed, 07 → pending, 0A → permanent). Neu und optional: `POST /api/v1/vehicles/<id>/scan-state` (wie weit die Diagnose ist: eine Uhr, der Schritt, die bisher gefundenen Steuergeräte, warum sie endete), der Befehl `clear_faults` und die Fähigkeiten `fault-catalog`, `clear-faults` und `scan-state` in `GET /api/v1`. Einzelheiten: *Plugin-API* und *Plugins* im Handbuch.
- Geändert: **Die Diagramme der Fahrten-Auswertung sehen neu aus** – die Balken der Fahrtlängen sind dicker und der längste Balken (die Länge, in die die meisten Fahrten fallen) leuchtet; die Heatmap ist gedreht (die Wochentage laufen nach rechts, die vier Tageszeiten nach unten) und zeigt statt gefüllter Quadrate Blasen, die mit der Zahl der Fahrten wachsen (die belebteste mit einem Ring drumherum); die Zahl der Fahrten steht nur in den großen Blasen.
- Behoben: **Kleinigkeiten** – der Reiter *Schnittstellen* eines Plugins zeigt einen gesehenen Aufruf in seiner eigenen Zeile (vorher stand ein vom Paket angegebener Aufruf immer auf *noch nicht gesehen*, auch wenn er schon vorgekommen war, und derselbe Aufruf stand unten noch einmal als *nicht vom Paket angegeben*); eine Seite, die sich selbst aktualisiert, merkt auch eine Änderung in ihren ersten Sekunden (vorher zeigte sie sie erst mit der nächsten); ein langer Fehlertext einer Quelle auf dem Reiter *Quellen* bricht auf dem Handy innerhalb seiner Kachel um; ein abgelehnter oder fehlgeschlagener Befehl schreibt den Grund in Worten ins Protokoll des Plugins; eine lange Notiz bei einem Reifensatz quetscht ihre Überschrift nicht mehr zusammen; bei einem Fehlercode, der nur einmal vorkam, steht *einmal*, bei einem Scan mit einem Code *1 Code*; bei einer Wartungsaufgabe, die jeden Monat wiederkehrt, steht *jeden Monat*.
- Neu: **Plugin-Autoren können ihre Einstellungsseiten im Look der App bauen** – neue, optionale Schlüssel in `plugin.json`: zwei Spalten pro Tab (`columns: 2`), breite Felder, einklappbare Gruppen (`type: "group"`) und Hinweise, eine Wahlleiste und Chips für eine Auswahl, ein Kopier-Knopf für einen Wert, Symbole an Abschnitten, Gruppen und Tabs und eine Info-Kachel oben im Tab (`help` am Tab, auch übersetzbar). Die Listen wurden angepasst: Eine leere Liste zeigt gleich ihre erste Zeile zum Tippen, der Löschen-Knopf ist ein normaler Knopf in der Höhe des Eingabefelds, *Hinzufügen* läuft über die ganze Breite, und die Namen der beiden Zellen lassen sich übersetzen (`l10n`). Die Seite *Plugin-Design* (Englisch, Deutsch, Polnisch) nennt die Regeln, jeden Schlüssel und ein vollständiges Beispiel; `tools/check_plugin.py` weist jetzt auch auf einen langen Hinweis, einen Abschnitt am Anfang eines Tabs, viele Felder ohne Gruppe und unbekannte Symbole hin (`--icons` listet die Namen), und die freien Seiten eines Dienstes bekommen einen Baukasten (`/frame-kit.css`). Für bestehende Plugins ändert sich nichts, und eine ältere App ignoriert die neuen Schlüssel einfach. Die Info-Seite führt für eine freie Seite keine erfundene Zeile *Einträge lesen* mehr auf.
- Neu: **Verwalten im Fenster *Fahrzeug wechseln*** – ein Knopf oben rechts führt direkt zu den Fahrzeugen, um ein Auto zu bearbeiten, zu löschen oder zu sichern.
- Neu: **Ein Menü der Schnittstellen für jedes Plugin** – was ein Plugin füllt, wählst du: Alles, was es anbietet, ist bei der Installation an, außer dem, was ein anderes Plugin des Autos schon hält. Das wird gesperrt gezeigt (*Belegt durch ...*, ein Tipp führt zu diesem Plugin), und Abhaken gibt eine Schnittstelle für das nächste Plugin frei. So kann ein Teil eines Autos von einem Plugin kommen und der Rest von einem anderen oder von Home Assistant (das weiter nur belegt, wofür du eine Entität wählst). Plugins, die benennen, was sie senden, bekommen das Menü von selbst; ein Paket kann ein eigenes anbieten (`type: interfaces`, siehe *Plugins* im Handbuch). Für bestehende Plugins ändert sich nichts, bis du etwas anhakst.
- Geändert: **Die Verbindungs-Karte zeigt, was angebunden ist – und wann Daten fließen** – ein Kanal, den ein Plugin belegt hat, steht von Anfang an als *angebunden – noch keine Daten* da (vorher zählten nur Kanäle mit Daten), ein Schreiben geht nach rechts und ein Lesen nach links, und solange Daten fließen, wird die Linie grün und ein grüner Punkt wandert langsam darauf entlang: vom Plugin durch den Kanal zum Ort, wo es ankommt (beim Lesen umgekehrt).
- Geändert: **Das Home-Assistant-Plugin bekommt für jede Schnittstelle einen Schalter** – Nein / Ja rechts neben dem Namen, jede Schnittstelle in einem eigenen Fenster; bei Ja öffnet sich das Feld für die Entität und fragt danach. Eine neue Installation startet mit allem auf Nein, eine Installation von vorher zeigt Ja dort, wo schon eine Entität gewählt war (für sie ändert sich nichts). Der Zustand der Verbindung und wie oft Home Assistant gefragt wird, steht jetzt in einem eigenen Fenster am Ende der Seite.
- Behoben: Der Fuß der Entitäten-Liste (*Alle Entitäten zeigen*) hatte keinen Abstand zu den Seiten, und ein Befehl in der Paket-Vorschau des Home-Assistant-Plugins erschien als leere Pille.
- Geändert: **Die Home-Assistant-Seite speichert von selbst** - ein Schalter auf Ja mit einer Entität, die es gibt, wird sofort gespeichert und die Zeile sagt kurz *Gespeichert*; ein Schalter ohne Entität oder eine Entität, die es nicht gibt, bleibt ohne ein Wort unberührt; Nein speichert sofort und gibt die Schnittstelle frei. *Speichern* bleibt für den Takt.
- Neu: **Eine Katalog-Einstellung für Plugins** – ein Plugin kann viele Dinge als Zeilen anbieten, jede mit einem Nein / Ja-Schalter und kleinen eigenen Feldern (ein Name, eine Zahl, eine Auswahl); die Felder erscheinen nur, solange die Zeile auf Ja steht, und eine Zeile kann eine Schnittstelle des Autos nehmen (Ja nimmt sie, Nein gibt sie zurück, wie das Menü der Schnittstellen). Die Person kann eigene Zeilen hinzufügen. Ein Dienst liest den ganzen Katalog als ein Objekt. Beschrieben im Plugin-Handbuch (*Einstellungsseite*, Typ `items`); `tools/check_plugin.py` sagt, was verworfen wurde.

## Ältere Versionen

Der Changelog jeder Version vor 0.8.0 (0.7.24 und älter) steht im [Archiv](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.archive.de.md). Dasselbe auf Englisch: [English](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.archive.md).
