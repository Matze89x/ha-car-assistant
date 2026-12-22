# Screenshots

[🇬🇧 English](screenshots.md) · 🇩🇪 Deutsch

So sieht Car Assistant im Einsatz aus. Alle Bilder zeigen ein **Demo-Auto mit ausgedachten Daten** (ein Diesel und ein Elektroauto mit zwei Jahren Historie und ein Kleinwagen mit wenig Daten); kein echtes Fahrzeug, keine echten Orte. Das Demo-Auto kannst du selbst anlegen: *Fahrzeug hinzufügen → Erst mal nur umsehen?* (*Verbrenner*, *Elektro* oder *Hybrid*).

## Dashboard

Das Auto auf einen Blick: der Kilometerstand (mit dem Knopf *Stand ändern*), Reichweite, Meldungen des Autos, nächste Hauptuntersuchung, offene Punkte und Widgets wie letzte Fahrt, Tanken und Verbrauch.

![Dashboard](screenshots/de/dashboard.png)

### Standort auf einer echten Karte

Unter den Fahrzeugdaten zeigt die **Standort-Karte**, wo das Auto geparkt ist (oder dass es fährt), auf einer Karte in den Farben deines Designs, dazu der Knopf *Route starten*, der den Ort in deiner Navigations-App öffnet (du wählst sie unter *Einstellungen → Benutzer → Persönliche Einstellungen*; bis dahin Google Maps). Die Kartenkacheln kommen nur von OpenStreetMap, wenn du es erlaubst (*Einstellungen → System*); vorher wird nichts geladen.

![Dashboard mit der Standort-Karte](screenshots/de/dashboard-map.png)

## Dashboard (Elektro)

Dieselbe Seite für ein Elektroauto: Laden, Akku und Reichweite statt Tank.

![Dashboard (Elektro)](screenshots/de/dashboard-ev.png)

## Schnell eintragen: der Kilometerstand per Foto

Tippe auf den Kilometerstand im Dashboard: Er dreht sich zu einem Eingabefeld um. Zahl tippen oder auf die Kamera tippen und den unteren Teil des Tachos fotografieren - der Server liest die Zahl (Tageszähler und Skalenzahlen werden ignoriert), zeigt sie zum Prüfen und speichert erst mit dem Pfeil. Kein Plugin nötig.

![Der umgedrehte Kilometerstand, ein Foto vom Tacho wurde gelesen](screenshots/de/odometer-photo.png)

## Schnell eintragen: eine Tankung vom Beleg

*Tanken → Plus* (oder *Ergänzen* auf der Karte eines vom Auto erkannten Tankens): oben im Formular jeder Tankung stehen *Scannen* (die Kamera) und *Datei laden* (ein Foto aus der Mediathek oder ein PDF-Beleg). Datum, Tankstelle, Sorte, Menge, Preis je Einheit, Betrag und - wenn der Beleg ihn aufdruckt - der Kilometerstand werden eingetragen und markiert; Menge × Preis = Betrag wird geprüft. Gespeichert wird erst mit *Speichern*.

![Ein Tankbeleg wurde gelesen: das Formular ist ausgefüllt](screenshots/de/fuel-scan.png)

## Das Fahrzeugformular: ein Fahrzeugschein gelesen

*Fahrzeugdaten → Stift*: Der Knopf *Scannen* im Kopf öffnet das Fenster *Fahrzeugschein scannen*, das ein Foto oder PDF des Fahrzeugscheins auf deinem eigenen Server liest. Nur die Felder, die noch leer sind, werden ausgefüllt und markiert - was schon eingetragen ist, bleibt; ein gelber Rahmen heißt, dass die Lesung nicht sicher war. Die nächste HU wird als Termin angeboten. Gespeichert wird erst mit *Speichern*. Der Fahrzeugschein auf dem Foto ist ausgedacht.

![Ein Fahrzeugschein gelesen: die Karte und die markierten Felder des Formulars](screenshots/de/registration-scan.png)

![Das Scan-Fenster mit seiner Antwort](screenshots/de/registration-window.png)

## Tankungen aus einer anderen App importieren

*Tanken → die Pfeile oben rechts → CSV importieren*: Wähle die CSV-Datei von Fuelio (oder einer anderen App), prüfe, welche Spalte was ist - Car Assistant hat an den Namen geraten und zeigt neben jeder Wahl einen Beispielwert - und sieh dir an, was geschrieben wird, bevor du *Importieren* drückst.

![Die Spalten der Datei den Punkten einer Tankung zugeordnet](screenshots/de/import-columns.png)

![Die Prüfung vor dem Import](screenshots/de/import-check.png)

## Tanken

Alle Tankungen nach Monaten mit Verbrauch und Preisen - jede ist ein Kassenbon: oben Datum und Tankstelle, in einer Zeile die Menge und ihr Preis, darunter die Einzelheiten; tippe darauf, um sie zu korrigieren oder einen Beleg noch einmal zu scannen. Springt der Tankstand des Autos, bittet eine **Mitteilungskarte** *Tanken erkannt* mit einem Knopf um den Beleg; sie verschwindet, wenn der Eintrag gespeichert ist, nach drei Fahrten oder nach drei Tagen. Die **Tankstellensuche** oben ist bewusst einfach: Das Auto bestimmt den Kraftstoff, der Umkreis sind 15 km, jede Tankstelle ist eine Zeile mit Name, Entfernung und Preis, die günstigste ist grün markiert.

![Tanken](screenshots/de/fuel.png)

## Laden (Elektroautos)

Bei einem Elektroauto ist die Tank-Seite die Seite **Laden**: die Ladevorgänge nach Monat und darüber die **Ladesäulensuche** – rund um das Auto oder rund um dich, mit Steckern und Leistung, sortiert nach Entfernung oder Leistung, gefiltert nach *mindestens 22 / 50 / 150 kW* und nur mit den Säulen, die einen Stecker deines Autos haben (die Stecker trägst du im [Fahrzeugpass](#fahrzeugpass) unter *Energie* ein); jede Zeile hat den Knopf *Route starten*. Vor dem Suchen wird nichts abgefragt, und es geht nichts woandershin als zur gewählten Quelle ([Ladepunkt-Anbieter](charge-providers.de.md)). Ob eine Ladesäule *gerade jetzt* frei ist, weiß keine offene Quelle; deshalb sagt die Seite es nicht. Die Ladesäulen im Bild sind erfunden.

![Laden: die Suche nach Ladesäulen](screenshots/de/charging.png)

## Plug-in-Hybrid (zwei Energien)

Ein Auto mit zwei Energien - ein Plug-in-Hybrid, ein Range Extender, Benzin plus Gas - hat auf der Tanken-Seite für jede einen Reiter: *Tanken* und *Laden*, jeder mit eigener Liste, eigenen Zahlen und eigenem Formular in der Einheit seiner Energie. Die Startseite zeigt die zweite Energie als Balken unter der ersten (hier der Akku unter dem Tank). Die Bilder zeigen das dritte Demo-Auto, einen Plug-in-Hybrid.

![Ein Plug-in-Hybrid: die Startseite mit Tank und Akku](screenshots/de/dashboard-hybrid.png)

![Der Reiter Laden des Plug-in-Hybrids](screenshots/de/fuel-hybrid.png)

## Alle Anbindungen der Plugins

*Plugins → Anbindungen*: eine zoombare Karte mit den Plugins links, **jedem Kanal der Plugin-API** in der Mitte - auch den offenen (hohle Ringe) - und rechts, wo es ankommt. Mit dem Mausrad zoomen, ziehen zum Verschieben; ein Klick auf ein Plugin, einen Kanal, einen Ort oder eine Linie öffnet darunter die Erklärung, die Anbindungen, den Rohwert und die letzten Werte mit Datum und Uhrzeit.

![Die Anbindungskarte mit einem geöffneten Kanal](screenshots/de/connections-map.png)

## Kosten

Was das Auto im gewählten Zeitraum kostet: die Summe, der Anteil von Tanken, Service, Umbauten, Teilen und Fixkosten, ein Diagramm je Zeitraum und eine Liste jedes Eintrags mit Preis. Die Seite hat zwei Reiter: *Übersicht* und *Fixkosten*.

![Kosten](screenshots/de/report.png)

## Rechnungen

Der Knopf *Dokument hochladen* steht oben rechts im Reiter *Fixkosten* und öffnet ein Fenster: ein Papier *Scannen* oder ein PDF, ein Bild oder einen Scan *Hochladen* (bis zu zehn Dateien auf einmal). Car Assistant liest sie auf diesem Server - nichts wird verschickt - und führt dich durch **drei Schritte**. *Abbrechen* links in jedem Schritt wirft das Papier weg (nach einer Rückfrage); *Weiter* - im letzten Schritt *Speichern* - steht rechts. Vor dem letzten Schritt wird nichts gespeichert.

![Das Fenster des Knopfes Dokument hochladen: was mit einem Beleg geschieht und die zwei Wege hinein](screenshots/de/invoice-window.png)

**Schritt 1 von 3 - Was wurde ausgelesen?** Alles, was gefunden wurde, zum Ansehen - nichts zu tippen: Datum, Gesamtbetrag (ein Haken, wenn Netto + MwSt = Gesamt stimmt), Netto und MwSt, Absender, Nummer, Kilometerstand - und, was nur eine Police, ein Vertrag oder ein Beleg hat.

![Schritt 1 von 3: was aus der Rechnung gelesen wurde, zum Ansehen](screenshots/de/invoice.png)

**Schritt 2 von 3 - In welche Kategorie soll es gespeichert werden?** Eine der einmaligen Kosten oder eine Art Fixkosten; die, auf die die Wörter des Papiers zeigen, ist mit *Vorschlag* beschriftet.

![Schritt 2 von 3: die Kategorie, in die das Papier gespeichert wird](screenshots/de/invoice-category.png)

**Schritt 3 von 3** ist das gewohnte Formular dieser Kategorie mit allen seinen Feldern - auch den leeren - aus dem Papier ausgefüllt (was gelesen wurde, ist gerahmt). *Speichern* steht rechts.

![Schritt 3 von 3: das Formular eines Service-Eintrags, aus der Rechnung ausgefüllt](screenshots/de/invoice-save.png)

## Fahrten und Fahrten-Auswertung

Die Seite öffnet sich auf den Fahrten nach Monaten, mit den letzten 30 Tagen als einer schlanken Leiste darüber; die Lupe im Kopf öffnet die Suche. Die anderen Gruppen sind Reiter: **Auswertung**, **Km-Zähler** und **Kilometerstände**.

![Fahrten](screenshots/de/trips.png)

**Auswertung** (30 Tage, 90 Tage, Jahr, Alle): Fahrten nach Art und Länge, eine Heatmap aus Wochentag und Tageszeit und der Fahrstil.

![Die Auswertung](screenshots/de/trip-analysis.png)

**Kilometerstände** Monat für Monat – ein Diagramm des Verlaufs, die Stände, die nicht passen, oben; ein Stand, den ein Plugin gemeldet hat, sagt es und lässt sich trotzdem löschen.

![Kilometerstände](screenshots/de/trip-odometer.png)

### Eine Fahrt auf der Karte

Tippe auf eine Fahrt, und ihre Karte öffnet sich mit Strecke, Dauer, Durchschnittstempo, einer Schätzung von Verbrauch und Kosten und der **Route auf einer Karte in voller Breite** – nach Tempo eingefärbt von blau (langsam) über grün und gelb bis rot (ab 130 km/h), Start und Ziel markiert. *Route als GPX* exportiert sie. Ein Link kann eine Fahrt direkt öffnen: `…/trips?open=<id>`.

![Eine Fahrt auf der Karte](screenshots/de/trip-map.png)

## Servicebuch

Werkstattbesuche und Reparaturen mit Kilometerstand, Kosten und Notizen; der Stift auf einer Karte öffnet sie zum Bearbeiten. *Wartung*, *Servicebuch*, *Teile* und *Umbauten* sind ein Eintrag unter *Weiteres*, die *Werkstatt*, mit einer Leiste aus Reitern - wie *Kosten* (Übersicht, Fixkosten) und *Dokumente & Handbuch*.

![Servicebuch](screenshots/de/service.png)

## Wartung und Termine

Aufgaben mit Intervall, Fortschritt und *Erledigt*; Termine mit ihrem Countdown.

![Wartung](screenshots/de/tasks.png)

![Termine](screenshots/de/appointments.png)

Der Kalender über der Liste: ein Monat als Raster (Montag zuerst, heute umrandet), die Termine auf dem Handy als farbige Punkte und auf breiten Bildschirmen mit Namen, die nur mit Monat als Chips über dem Raster; ein Tipp auf einen Tag zeigt seine Termine, und *Termin hinzufügen* öffnet das Formular mit diesem Tag.

![Der Kalender der Termine mit gewähltem Tag](screenshots/de/appointments-calendar.png)

## Teile, Reifen und Dateien

![Teile](screenshots/de/parts.png)

![Reifen](screenshots/de/tires.png)

Reifen haben einen Tab je Jahreszeit; der Satz trägt seinen Namen als Überschrift und, wenn er am Auto ist, ein Schild-Symbol. Umbauten sind Karten nach Jahr, hinzugefügt mit dem Plus-Knopf.

![Umbauten](screenshots/de/mods.png)

## Eine Hinweis-Kachel auf jeder Seite

Unter jedem Seitenkopf sitzt dieselbe Kachel: die Einleitung der Seite mit einem ⓘ – und die Meldungen der App: *Gespeichert* (grün), Warnungen (gelb) und Fehler (rot), immer an derselben Stelle und in den Farben deines Designs.

![Die Hinweis-Kachel](screenshots/de/notice.png)

![Dateien](screenshots/de/files.png)

Der Datenordner eines Autos: eigene Ordner, Upload vom Computer oder Handy (auch von der Kamera), in der App öffnen, umbenennen, verschieben, herunterladen, zippen – siehe [Dateien](files.de.md).

## Sicherheit

Die Seite hat drei Reiter: *Übersicht*, *Sicherheit* und *Diagnose*. Das Bild zeigt die *Übersicht*: das Auto von oben (eine offene Tür oder ein offenes Fenster ist rot) mit dem Stand der Zentralverriegelung, daneben die Kachel des Diagnose-Scans – ein Ring mit der Zahl der Fehlercodes und Chips für das, was seit dem Scan davor *neu*, *weiter da* oder *weg* ist. *Sicherheit* zeigt zusätzlich jede Tür und jedes Fenster einzeln und die Meldungen des Autos; auf dem Reiter *Diagnose* beginnst du selbst eine Diagnose (*Diagnose beginnen*) und bekommst ein Fenster für jedes Steuergerät mit seinen Fehlercodes.

![Sicherheit](screenshots/de/security.png)

## Fahrzeugpass

Alles zum Auto in Gruppen, die FIN mit Kopierknopf und die Ausstattung.

![Fahrzeugpass](screenshots/de/passport.png)

## Weiteres, Plugins und Über

![Weiteres](screenshots/de/more.png)

![Plugins](screenshots/de/plugins.png)

![Über](screenshots/de/about.png)

## Coding: die Steuergeräte

*Weiteres → Coding* (die Integration *Coding*): eine Karte je Steuergerät mit Adresse, Name, Teilenummern und der Codierung als Bytes. Die Werks-Codierung wird einmal geschrieben; die aktuelle wird Byte für Byte verglichen, und ein geändertes Byte zeigt, was es war. Öffne ein Steuergerät, dann ist sein erstes Byte schon gewählt; tippe ein geändertes Byte an, und es öffnet sich als acht Bits (Werk und neu) mit einer Notiz je Bit – und Bits, die zusammengehören, lassen sich zu einer Gruppe mit einem Namen verbinden. Die Steuergeräte im Bild sind erfunden.

![Die Coding-Seite: ein geändertes Byte als acht Bits](screenshots/de/coding.png)

## Plugin-Einstellungen: das Protokoll und das Deinstallieren

Die Einstellungsseite eines Plugins hat auf ihrem Reiter *Allgemein* die Karte **Protokolleinstellungen**, und unten steht die Karte **Deinstallieren**. **Protokolleinstellungen:** der Schalter *Debug-Protokolle schreiben* mit den Tagen (1, 3 oder 7) im selben Block – sie warten dort, solange der Schalter aus ist, und gehen mit, wenn er eingeschaltet wird; darunter die Zeile *Protokollzeilen* mit *Leeren* (mit Rückfrage), und *Protokoll ansehen* ist der Knopf unten rechts. **Deinstallieren** ist eine Gefahrenzone: roter Rand, was verloren geht klar gesagt, und eine Rückfrage, die das Plugin nennt, bevor etwas entfernt wird.

![Die Protokoll-Karte eines Plugins: der Knopf, der das Protokoll zeigt, und der Schalter mit seinen Tagen](screenshots/de/plugin-log.png)

![Die Deinstallieren-Karte](screenshots/de/plugin-uninstall.png)

![Die Rückfrage, bevor ein Plugin entfernt wird](screenshots/de/plugin-uninstall-dialog.png)

## Additiv-Plan: dein eigener Plan für Kraftstoff-Additive

*Weiteres → Additive* (die Integration *Additive*): das *(i)* oben rechts (es öffnet *So funktioniert es* in einem Fenster), die Frage *Wurde es eingefüllt?* nach einer Tankung, bei der ein Additiv geplant war, der Kreislauf als Ring mit der nächsten Tankung daneben, die Stopps der Runde als Kacheln über die ganze Breite (die nächste umrandet, ein Tipp macht eine andere zur nächsten Tankung – die Seite fragt vorher) und der Verlauf mit Datum, Kilometerstand und *eingefüllt / nicht eingefüllt*. Die drei Fenster *Additive* (je eine Zeile: Name, Menge in ml oder l), *Tankstopps* und *Erinnerung* haben je ein eigenes *Bearbeiten* und *Speichern* (hier sind alle drei offen) – (die Reichweite, unter der das Widget auf der Startseite sagt, was die nächste Tankung braucht, und der Weg zur Meldung). Die Namen in den Bildern sind ausgedacht.

![Der Additiv-Plan: die Frage, die Stopps als Kacheln, der Verlauf](screenshots/de/additive-plan.png)

![Der Additiv-Plan beim Bearbeiten: die Stopps als Zeilen, die Additive, die Erinnerung](screenshots/de/additive-plan-edit.png)

![Das Fenster So funktioniert es, geöffnet mit dem (i)](screenshots/de/additive-plan-info.png)

![Das Widget auf der Startseite mit der offenen Frage](screenshots/de/additive-widget.png)

## Erster Start: die Einführung

Fünf Schritte zeigen dir, wie alles zusammenhängt. **Schritt 2** ist der Überblick über die sechs Orte und drei Versprechen; **Schritt 4** fragt, was du nutzen willst: Jede Funktion hat eine Erklärung in einem Satz und ist am Anfang an – schalte aus, was du nicht brauchst, ändern kannst du das jederzeit unter *Weiteres → Integrationen*, eine ausgeschaltete Funktion wird nur ausgeblendet. Ganz unten, unter *Extras*, warten das Plugin Home Assistant und die Integration Coding, beide aus. Ein **Abschluss** schlägt dann die ersten Schritte vor.

| Überblick | Was willst du nutzen? | … und ganz unten | Alles bereit |
|---|---|---|---|
| <img src="screenshots/de/mobile-welcome.png" alt="Erster Start: der Überblick" width="220"> | <img src="screenshots/de/mobile-functions.png" alt="Erster Start: Was willst du nutzen?" width="220"> | <img src="screenshots/de/mobile-functions-extras.png" alt="Erster Start: die Extras ganz unten" width="220"> | <img src="screenshots/de/mobile-start-done.png" alt="Erster Start: Alles bereit" width="220"> |

## Ein Paket aktualisieren

Tippe auf der Kachel einer Integration oder eines Plugins auf **Update verfügbar**: Das Fenster nennt die installierte und die verfügbare Version, zeigt, was neu ist (der Changelog des Pakets, im Fenster scrollbar), und fragt *Jetzt aktualisieren* oder *Abbrechen*. Die Bilder zeigen ein erfundenes Paket.

<img src="screenshots/de/update-window.png" alt="Das Update-Fenster eines Pakets" width="320">

## Die Wallbox-Karte

Auf der Laden-Seite eines Elektroautos, sobald eine Wallbox Car Assistant sagt, was sie tut ([das Home-Assistant-Plugin](home-assistant.de.md#eine-wallbox) oder ein Plugin): der Akku als Ring mit dem Ziel als Marke, die Leistung gegen das, was die Wallbox geben darf, die Zahlen der Ladung und die Kurve der Leistung. Die Bilder zeigen erfundene Werte.

![Die Wallbox-Karte der Laden-Seite](screenshots/de/wallbox.png)

<img src="screenshots/de/mobile-wallbox.png" alt="Die Wallbox-Karte auf dem Handy" width="260">

## Einstellungen: Benutzer, Auto, System

Die Einstellungen haben drei Reiter. **Auto** betrifft das Auto unter dem Titel (Icon, Foto und Video, Design, Sicherung); **Benutzer** betrifft dich (Login, deine Geräte und Benachrichtigungen, EIN Fenster *Persönliche Einstellungen* mit Start-Auto, Design, Listengröße und deiner Navigations-App, ein Startlink je Auto für eine Web-App); **System** betrifft die ganze App (Sprache, Einheiten, Design, Sensoren, MCP-Zugang, Quellen, Adresse, Sicherung).

![Einstellungen: Benutzer](screenshots/de/settings-user.png)

![Einstellungen: Auto](screenshots/de/settings-car.png)

![Einstellungen: System](screenshots/de/settings-system.png)

## Designs

Das klassische Rot und die Designs mit eigener Farbe (hell, dunkel, automatisch) - für die ganze App oder nur für ein Auto.

| Klassisch rot | Hell | Dunkel | Automatisch |
|---|---|---|---|
| <img src="screenshots/de/design-classic.png" alt="Klassisch rot" width="220"> | <img src="screenshots/de/design-light.png" alt="Hell" width="220"> | <img src="screenshots/de/design-dark.png" alt="Dunkel" width="220"> | <img src="screenshots/de/design-auto.png" alt="Automatisch" width="220"> |

## Auf dem Handy

Auf dem Handy wird die Seitenleiste zu einer Leiste unten (Home, bis zu vier Seiten deiner Wahl, Weiteres); die Karten stapeln sich in einer Spalte.

| Dashboard | Tanken | Fahrten |
|---|---|---|
| <img src="screenshots/de/mobile-dashboard.png" alt="Dashboard" width="260"> | <img src="screenshots/de/mobile-fuel.png" alt="Tanken" width="260"> | <img src="screenshots/de/mobile-trips.png" alt="Fahrten" width="260"> |

| Kosten | Weiteres | Einstellungen: Auto |
|---|---|---|
| <img src="screenshots/de/mobile-report.png" alt="Kosten" width="260"> | <img src="screenshots/de/mobile-more.png" alt="Weiteres" width="260"> | <img src="screenshots/de/mobile-settings-car.png" alt="Einstellungen: Auto" width="260"> |

| Eine Fahrt auf der Karte | Reifen | Eine Rechnung, Schritt 1 |
|---|---|---|
| <img src="screenshots/de/mobile-trip-map.png" alt="Eine Fahrt auf der Karte" width="260"> | <img src="screenshots/de/mobile-tires.png" alt="Reifen" width="260"> | <img src="screenshots/de/mobile-invoice.png" alt="Eine Rechnung, Schritt 1: was gelesen wurde" width="260"> |

| Eine Rechnung, Schritt 2 | Eine Rechnung, Schritt 3 |
|---|---|
| <img src="screenshots/de/mobile-invoice-category.png" alt="Eine Rechnung, Schritt 2: die Kategorie" width="260"> | <img src="screenshots/de/mobile-invoice-save.png" alt="Eine Rechnung, Schritt 3: das Formular, ausgefüllt" width="260"> |

Mehr: [Benutzerhandbuch](guide.de.md) · [Installation](install.de.md) · [MCP-Zugriff](mcp.de.md)
