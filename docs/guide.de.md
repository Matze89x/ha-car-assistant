# Benutzerhandbuch

[🇬🇧 English](guide.md) · 🇩🇪 Deutsch

Car Assistant ist ein Fahrtenbuch und Dashboard für deine Autos. Das meiste erklärt sich auf der Seite selbst; hier die kurze Tour.

## Die drei Ebenen
Jede Einstellung liegt auf genau einer Ebene, du weißt also immer, wo du suchen musst. *Einstellungen* hat drei Reiter - zuerst das Auto, dann du, dann die ganze App:

- **Auto** – nur das Auto, das unter dem Titel steht (wechsle es mit dem Zeichen neben seinem Namen): Foto, Video, Design und Icon, Sicherung, Archivieren und Löschen.
- **Benutzer** – du: dein Login (Name, Passwort, Passcode, Passkeys - [so geht's](#anmeldung-passkeys-und-passcode)), deine Geräte und alle deine Benachrichtigungen (eine Liste für jedes Auto) und EIN Fenster *Persönliche Einstellungen* mit dem Start-Auto, dem Design und dem sanften Tipp (nur mit Port), wie viele Einträge eine Liste auf einmal lädt (10, 25, 50 oder 100) und der **Navigations-App**, die der Knopf *Route starten* überall öffnet (bis du eine andere wählst: Google Maps); dazu die Startlinks für eine [Web-App je Auto](#eine-web-app-je-auto).
- **System** – die ganze App, für jedes Auto und jede Person ([Karte für Karte](#der-reiter-system-karte-für-karte)): eine Karte **Region**: Sprache, Datum und Uhrzeit (Reihenfolge des Datums, 12 / 24 Stunden), **Zeitzone** (automatisch = die von Home Assistant; Sommer-/Winterzeit folgt) sowie Einheiten und Währung, Design, Karte und Spritpreise, Sensoren in Home Assistant, [MCP-Zugriff](mcp.de.md), Quellen und Updates (auf Wunsch einmal am Tag ein Blick auf ein neues Car Assistant und auf Paket-Updates – der Punkt am Fuß der Seitenleiste wird gelb, wenn etwas neu ist), Protokolle, die Adresse der App, Sicherung von allem.

## Jede Seite sieht gleich aus
Jede Seite beginnt mit demselben Kopf: Symbol und Name der Seite, darunter der Name des Autos, rechts runde Symbolknöpfe (Hinzufügen, Bearbeiten, Export ...; fahre mit dem Zeiger darüber, um den Namen zu lesen) – der letzte, ein hellgraues **(?)**, öffnet in einem neuen Fenster die Stelle dieses Handbuchs zu der Seite. Direkt darunter, an **einer festen Stelle**, steht die *Hinweis-Kachel*: die kurze Einleitung der Seite mit einem ⓘ und – wenn nötig – die Meldungen: *Gespeichert* (grün, blendet aus), Warnungen (gelb) und Fehler (rot). Alles Weitere folgt auf jeder Seite in derselben Reihenfolge mit demselben Abstand. Hinter vielen Überschriften der Einstellungen öffnet ein kleines **(?)** die passende Stelle dieses Handbuchs in einem neuen Fenster, in der Sprache der App.

## Erster Start
Eine kurze Einführung in **fünf Schritten** zeigt dir, wie alles zusammenhängt: **1. Willkommen** – Sprache und Design; **2. Überblick** – die sechs Orte der Leiste (Dashboard, Fahrten, Sicherheit, Karte, Tanken, Weiteres) und drei Versprechen: Alles gehört zu einem Auto, nichts geht von allein ins Internet, du schaltest aus, was du nicht brauchst; **3. Dein Auto** – ein Name reicht, dazu Kennzeichen, Kraftstoff und Kilometerstand, wenn du magst (oder ein Demo-Auto zum Umsehen); alles Weitere – Marke, Modell, Baujahr, Identifikation, Technik, Energie und Papiere – füllst du jederzeit vollständig unter *Weiteres → Fahrzeugpass* aus; **4. Was willst du nutzen?** – jede Funktion hat eine Erklärung in einem Satz und ist am Anfang an: schalte aus, was du nicht brauchst (die Werkstatt und die Dokumente sind je eine Zeile); ganz unten, unter *Extras*, stehen **Home Assistant** (ein Plugin, das Entitäten der Integrationen, die du dort betreibst, schon ganz einfach ins Auto holt), **Coding** und der **Additivzusatz** (dein eigener Plan für Kraftstoff-Additive: welche Tankung welches Additiv bekommt, und danach die Frage – eingefüllt? –, für ein Elektroauto nicht angeboten) – alle aus, bis du sie willst. Das sind Plugins und Integrationen – Zusätze, die extra heruntergeladen werden: was du einschaltest, wird beim Weiterklicken frisch aus der öffentlichen Quelle im Internet geladen (ohne Verbindung gilt die Kopie, die mit der App kam, so bleibt die Einführung nie stehen), vorher wird nichts geladen; **5. Wer darf Car Assistant öffnen?** – nur innerhalb von Home Assistant oder auch von außen mit Login. Zum Schluss schlägt ein **Abschluss** die ersten Schritte vor: Kilometerstand eintragen, eine Tankung eintragen, den letzten Service notieren, das Auto verbinden. Alles lässt sich später unter *Weiteres → Integrationen* ändern; eine ausgeschaltete Funktion wird nur ausgeblendet, deine Einträge bleiben erhalten.

## Dashboard
*Dashboard anpassen* lässt dich Widgets verschieben, ausblenden und in der Größe ändern (der Stift eines Widgets öffnet seine Einstellungen: das Aussehen des Kilometerstands, die Spalten von *Fahrzeugmeldungen* und *Wartung & Termine* – beide Widgets führen zur Seite Sicherheit, wo die Listen vollständig stehen), *Video oder Foto bearbeiten* öffnet das Bild-Fenster. Jede Änderung wird sofort gespeichert: ein Tipp auf die Seite neben den Widgets (oder Escape) beendet das Bearbeiten - es gibt nichts zu bestätigen.

## Schnell eintragen: Kilometerstand und Tanken
Die zwei Dinge, die du am häufigsten einträgst, brauchen **kein Plugin und keine lange Tipperei**. Beides geht bei einem Auto, das mit nichts verbunden ist.

**Kilometerstand auf dem Dashboard aktualisieren - fünf Sekunden.**

1. Öffne das Dashboard des Autos und tippe auf den Kilometerstand: Er dreht sich zu einem Eingabefeld um. (Ein Link auf `…/v/<Auto>#odometer` öffnet es sofort - die Liste *Los geht's* eines neuen Autos nutzt ihn.)
2. Zahl tippen und auf den Pfeil drücken - **oder** auf den Kamera-Knopf tippen: Foto vom Tacho machen (der *untere* Teil genügt, dort sitzen Kilometerstand und Tageszähler) oder ein Foto vom Handy wählen.
3. Der Server liest das Foto, trägt die Zahl ein und sagt *Aus dem Foto gelesen - bitte prüfe die Zahl, bevor du speicherst*. Die Zahl wird mit dem letzten Stand verglichen: Eine Warnung erscheint, wenn sie niedriger oder weit höher ist. Gespeichert wird erst mit dem Pfeil.

Dieselbe Kamera sitzt im Feld *Kilometerstand* des Formulars, das ein Auto anlegt (und in Schritt 3 der Einführung): Das Foto füllt das Feld, das markiert bleibt, bis du darüber tippst. Ein neues Auto hat noch keinen letzten Stand, mit dem sich die Zahl vergleichen ließe - prüfe sie, bevor du auf *Fahrzeug anlegen* drückst.

Das Lesen schaut zuerst auf die untere Hälfte des Fotos und vertraut einer Zahl, die direkt vor *km* (oder *mi*) steht; ein Tageszähler wie *24,5 km* (er hat eine Nachkommastelle) und die Zahlen der Anzeigen (0 ... 260) werden nicht für den Kilometerstand gehalten. Ein Foto nur vom kleinen Display geht ebenso. Tipps: das Display im Bild, keine Spiegelungen, die Einheit sichtbar. Solange ein Plugin den Kilometerstand meldet, steht das Feld fest - es gibt nichts zu tippen.

![Der Kilometerstand umgedreht: ein Foto vom Tacho wurde gelesen](screenshots/de/odometer-photo.png)

**Tanken - drei Taps.**

1. *Tanken* → der Plus-Knopf (oder *Los geht's → Erste Tankung eintragen*; der Link `…/e/fuel#fuel-add` öffnet das Formular).
2. *Scannen* (die Kamera öffnet sich) oder *Datei laden* (ein Foto aus der Mediathek oder ein PDF-Beleg aus einer Tank-App oder E-Mail) → das Formular füllt sich: **Datum, Tankstelle, Sorte, Menge, Preis je Einheit, Betrag** und - wenn die Tankstelle ihn aufgedruckt hat (*KM-Stand*) - der **Kilometerstand**. Die ausgefüllten Felder sind markiert.
3. Markierte Felder ansehen und speichern. Menge × Preis = Betrag wird auf den Cent geprüft: Eine falsch gelesene Ziffer wird gefunden, ein fehlender Wert berechnet - und das Formular sagt es.

Das Lesen ist geduldig: Geht der erste Versuch nicht auf, probiert es noch einmal mit einem anderen Seitenlayout, einer schärferen und größeren Kopie, Schwarzweiß (verblasstes Thermopapier) und dem etwas zurückgedrehten Foto (ein schief gehaltener Beleg) - und behält das Beste. Der Kilometerstand eines Belegs wird nur angeboten, wenn er zum letzten Stand des Autos passt. Ein Foto, das länger als 2600 px ist, wird in deinem Browser verkleinert, bevor es gesendet wird (der Server bringt jedes Foto ohnehin auf 2000 px) - ein großes Bild lädt so schnell hoch und wird gleich gelesen.

![Ein Tankbeleg wurde gelesen: das Formular ist ausgefüllt](screenshots/de/fuel-scan.png)

**Die Tankungen einer anderen App holen - Fuelio und andere.**

1. *Tanken* → die Pfeile oben rechts (*Export und Import*) → *CSV importieren*.
2. **Datei:** Wähle die CSV-Datei der anderen App (in Fuelio: Menü des Autos → *Export* → *CSV*). Die Datei wird auf deinem Server gelesen; gespeichert wird noch nichts.
3. **Spalten:** Die Spalten der Datei werden aufgelistet. Für jeden Punkt - *Datum* und *Menge* werden gebraucht, *Kilometerstand*, *Gesamtpreis*, *Preis je Einheit*, *Vollgetankt*, *Tankstelle* und *Notizen* sind freiwillig - wählst du die Spalte, die ihn enthält, mit einem Beispielwert neben der Wahl. Car Assistant hat an den Namen geraten (eine Fuelio-Datei ist vollständig eingestellt); ändere, was nicht stimmt. Darunter sagst du, in was die Datei zählt (Kilometer oder Meilen, Liter oder Gallonen - eine Fuelio-Datei sagt es selbst), in welcher Reihenfolge ihre Daten stehen (wird selbst gefunden) und ob Einträge übersprungen werden, die schon im Tankbuch stehen (an).
4. **Import:** Die Seite sagt, wie viele Tankungen bereit sind, wie viele übersprungen werden und welche Zeilen nicht gelesen werden konnten, und zeigt die ersten Zeilen so, wie sie gespeichert werden. *Importieren* schreibt sie; die letzte Seite sagt, dass es geklappt hat.

Dieselbe Datei kann zweimal importiert werden: Eine Zeile mit demselben Tag und derselben Menge (oder demselben Kilometerstand) wie ein Eintrag, der schon im Tankbuch steht, wird übersprungen. Verschiedene Datumsformate, Dezimalkommas und Tausenderpunkte, Semikolon oder Tabulator zwischen den Spalten und alte Windows-Dateien werden verstanden; eine Datei mit mehreren Tabellen (Fuelio schreibt Fahrzeug, Tankungen und Kosten in eine Datei) wird aus der Tabelle der Tankungen gelesen. Alles wird in den Einheiten der App gespeichert (Kilometer, Liter) und in den Einheiten deiner Einstellungen gezeigt.

Beide Fotos werden **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und nie gespeichert. Das Add-on hat die Texterkennung eingebaut; bei einer manuellen Installation erscheinen die Knöpfe, wenn Tesseract installiert ist.

**Sollen die Werte von selbst ankommen?** Kilometerstand, Tankfüllung, Position - eine Anbindung bringt sie ohne Tippen. [Auto anbinden](connect.de.md) erklärt die vier Wege Schritt für Schritt, auch für Einsteiger.

## Fahrzeugdaten
*Weiteres → Fahrzeugdaten* zeigt alles zum Auto; der Stift öffnet das Formular. Das Formular ist in Kästen geteilt (*Dein Fahrzeug, Identifikation, Technik, Energie, Papiere*) und hat ein **Speichern** im Seitenkopf. Foto, Video, Design, Icon und Sicherung stehen nicht auf dieser Seite: Sie sind im Reiter **Auto** der Einstellungen.

### Die Boxen des Formulars
Ein neues Auto fragt nur nach den **Grundlagen**: dem *Namen* (das einzige Muss), Kennzeichen, Energie und Kilometerstand. Alles Weitere trägst du hier ein, in Boxen, die sich aufklappen:

- **Dein Fahrzeug** - Name, Kennzeichen, Baujahr, Marke, Modell, der **Kraftstoff / die Energie** und, wenn das Auto zwei hat, die *zweite Energie* (siehe [Autos mit zwei Energien](#autos-mit-zwei-energien)).
- **Identifikation** - Variante, Herstelldatum, **Erstzulassung** (daraus wird die nächste Hauptuntersuchung geschätzt - die erste nach 3 Jahren, danach alle 2 -, bis du einen Termin einträgst), Typ / Bauart, HSN, TSN und die **FIN**. Trage die FIN selbst ein: Ein Plugin, das sich später verbindet, muss genau diese FIN melden.
- **Technik** - Motor, Leistung, Hubraum, Motor- und Getriebe-Kennbuchstabe, Antrieb, Getriebe, Sitzplätze, zulässiges Gesamtgewicht, Motoröl-Spezifikation und -Menge, Karosserie.
- **Energie** - Tankgröße, Akkukapazität, der AC- und der DC-Stecker, die 12-V-Batterie, die *Energie-Ansicht* und die **Warnstufen**.
- **Papiere & Optik** - Farbe, Farbcode, Schlüsselnummern und Notizen.

**Warnstufen.** Der Balken und das Symbol des Tank- oder Akkustands werden gelb, dann rot. Leer heißt der Standard: **25 % gelb, 10 % rot**. Die beiden *Reichweiten*-Werte gelten nur, wenn du sie einträgst, und der schlechtere von beiden zählt. Die *Energie-Ansicht* ist *Automatisch* (Elektroautos sagen Laden, alles andere Tanken - es ändern sich nur die Wörter) oder deine Wahl. Auch ein Auto mit zweiter Energie hat dafür Stufen: Der Akku eines Plug-in-Hybrids ist absichtlich leer, er wird deshalb bei 20 % gelb und rot nur, wo du eine Stufe einträgst.

### Fahrzeugschein scannen
Der Knopf **Scannen** im Kopf des Fahrzeugpasses (*Weiteres → Fahrzeugdaten*, der Stift; ein neues Auto fragt nur nach dem Wichtigsten) öffnet das Fenster **Fahrzeugschein scannen**. Es liest die *Zulassungsbescheinigung Teil I* eines deutschen Autos und trägt ein, was darin steht. *Scannen* nimmt ein Foto auf (das Handy öffnet die Kamera), *Datei laden* nimmt ein Foto aus der Mediathek oder ein PDF. Die Datei wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und sofort weggeworfen; Name und Anschrift des Halters werden nie gelesen. Ist das Lesen vorbei, sagt das Fenster, was eingetragen wurde; *Schließen* bringt dich zurück ins Formular, zum ersten Feld, das ausgefüllt wurde. Auf dem Handy sind *Scannen* und *Speichern* im Kopf runde Symbole; auf Tablet und Web tragen sie ihre Wörter. Ein Foto, das länger als 3000 px ist, wird in deinem Browser verkleinert, bevor es gesendet wird (das Kleingedruckte bleibt lesbar); ein PDF und ein kleineres Foto gehen unverändert.

![Das Fahrzeugformular nach dem Lesen eines Fahrzeugscheins: die Scan-Karte und die markierten Felder](screenshots/de/registration-scan.png)

- **Was eingetragen wird:** Kennzeichen, Marke, Modell, Typ (Feld D.2), Erstzulassung, HSN, TSN, FIN, Aufbau, Kraftstoff (und eine zweite Energie: Gas oder Strom), Leistung, Hubraum, Sitzplätze, zulässige Gesamtmasse und Farbe.
- **Nur leere Felder.** Was schon eingetragen ist, bleibt - der Kraftstoff eines neuen Autos gilt als leer, bis du einen wählst. Sagt der Fahrzeugschein etwas anderes, nennt die Karte diese Felder (*nicht geändert*), und *Werte aus dem Fahrzeugschein übernehmen* übernimmt sie, wenn du es möchtest.
- **Markierte Felder.** Was aus dem Fahrzeugschein kommt, hat den Rahmen in der Akzentfarbe, und die Gruppen mit ausgefüllten Feldern öffnen sich. **Gelb** heißt: Nur eines von mehreren Lesungen hat es gefunden - bitte besonders genau prüfen. Gespeichert wird erst mit **Speichern**.
- **Die nächste HU** (Feld X auf der linken Seite) wird als Termin angeboten: Bei eingeschaltetem Schalter kommt beim Speichern ein Termin *Hauptuntersuchung* für diesen Monat dazu - nur wenn das Auto noch keinen offenen HU-Termin hat. Ein Monat, der nur einmal gelesen wurde, wird mit ausgeschaltetem Schalter angeboten.

Nimm alle drei Seiten in einem Bild auf, flach, bei gutem Licht und ohne Spiegelungen (ein Bild, das auf der Seite liegt oder auf dem Kopf steht, dreht die App selbst). Das Lesen ist eine Schätzung: Die Tabelle hat Linien, auf die der Text gedruckt ist, das Papier hat einen Sicherheitsdruck und ein Foto hat ungleichmäßiges Licht - darum wird jede der drei Seiten gerade gedreht, von Linien und Licht befreit, vergrößert und mehrmals gelesen; was die Lesungen gemeinsam sagen, zählt. Ein Feld kann leer bleiben oder eine Ziffer falsch haben, prüfe also immer die markierten Werte. Ohne die Texterkennung auf dem Server wird die Karte nicht gezeigt.

Der Fahrzeugschein unten ist **ausgedacht** - jeder Wert ist erfunden, wie im Bild oben - und zeigt die Art Foto, für die das Lesen gemacht ist (`tools/practice_registration.py` schreibt solche Fahrzeugscheine, siehe [Pflege](maintaining.de.md)):

![Ein ausgedachter Fahrzeugschein, fotografiert](screenshots/de/registration-sample.jpg)

## Einstellungen eines Autos
*Einstellungen → Auto* (das Auto unter dem Titel) hat vier Karten.

### Das Icon eines Autos
Das eigene Icon des Autos für *Weiteres*, den Browser-Tab und den Home-Bildschirm.

### Foto und Video eines Autos
Bis zu **10 Dateien pro Auto**, Fotos und Videos zusammen; beim elften Hinzufügen fällt die älteste heraus. Zwei Auswahlen, sofort gespeichert:

- **Für die Startseite** - ein Foto oder ein Video. Ein Video läuft bei jedem Besuch einmal und bleibt dann auf seinem letzten Bild stehen. Dieses Bild wird auf dem Gerät behalten, damit die Startseite auch dann ein Bild zeigt, wenn das Handy das Video nicht startet (zum Beispiel im Stromsparmodus); ein Tipp spielt es wieder ab. Lehnt der Video-Player des Handys die Adresse des Videos ab, lädt die Seite die Datei selbst und spielt sie aus dem Speicher ab; lässt es sich trotzdem nicht abspielen, nennt ein Tipp den Grund.
- **Als Foto des Autos** - für die Autoauswahl und alle Listen.

Ein Video braucht zuerst ein Foto.

**Große Bilder werden verkleinert**, bevor sie gespeichert werden - schon im Browser, während sie gesendet werden, damit ein Freisteller mit 4000 px nicht lange hochlädt - auf **1920 px an der längsten Seite** (die App zeigt ein Auto höchstens etwa 500 px breit, auf einem Handy mit sehr scharfem Bildschirm 1500 px). Ein PNG bleibt ein PNG, verlustfrei und mit seiner Transparenz (ein Freisteller behält sein Leuchten); ein JPEG oder WebP verliert seine Ortsdaten (GPS, Kamera); ein Bild, das schon klein ist, bleibt genau so, wie es war.

### Das Design eines Autos
Das eigene Design des Autos mit eigenem Farbrad; *Wie das System* folgt dem Design von System.

### Ein Auto sichern und verwalten
Dieses Auto sichern, archivieren oder löschen - siehe [Sicherungen](backup.de.md) und [Archivieren und löschen](#archivieren-und-löschen). Werte aus Home Assistant (Kilometerstand, Tankstand, Reichweite, Position, Wallbox ...) wählst du im [Home-Assistant-Plugin](home-assistant.de.md), nicht hier.

## Seiten eines Autos
**Fahrzeugpass** (*Weiteres → erste Zeile des Autos*). Der Kopf zeigt Name, Kennzeichen, *Marke Modell Variante*, die Fakten, die man ständig braucht, als Chips (Baujahr, Kraftstoff, Leistung, Getriebe, Kilometerstand) und die FIN mit Kopierknopf. Darunter: die Daten in Gruppen (nur was du eingetragen hast), die Notizen und die Liste **Ausstattungsmerkmale**. Die Ausstattung hat zwölf feste Bereiche (Komfort, Sitze, Bedienelemente, Licht, Linien & Pakete, Interieur, Räder & Reifen, Technik & Sicherheit, Exterieur, Infotainment, Assistenzsysteme, Verglasung & Dach); du kannst sie nur nach oben und unten sortieren. Jedes Merkmal hat einen Status – Serie, Sonderausstattung, nachgerüstet (blauer Haken) oder nicht verbaut (rotes Kreuz) – und einen optionalen Code wie eine PR-Nummer; der Stift bearbeitet ein Merkmal und verschiebt es auch in einen anderen Bereich.

### Fahrten

**Fahrten** ist eine Seite mit **Reitern** – *Fahrten*, *Auswertung*, *Km-Zähler* und *Kilometerstände* – immer nur eine Gruppe, nichts aufgeklappt. Sie öffnet sich auf den Fahrten, nach Monaten, mit den letzten 30 Tagen als EINER schlanken Leiste darüber (*30 Tage · 14 Fahrten · 300 km · 10:30 h*); die **Lupe** oben rechts im Kopf öffnet die Suche (eine laufende Suche behält ihr Feld und lässt die Lupe leuchten). Der Reiter **Km-Zähler** (das Plus rechts in der Kopfzeile legt einen neuen an, ab heute und ab dem heutigen Kilometerstand): Ein Zähler zählt die Kilometer von einem Startstand bis zum heutigen Kilometerstand oder einem Endstand, den du einträgst - für alles, was eigene Kilometer hat, etwa das Leasing- oder Versicherungsjahr, das Steuerjahr, dienstliche Nutzung ab einem Datum oder eine Urlaubsfahrt. Tippe auf eine Fahrt für ihre Karte: Strecke, Dauer, Ø Tempo und Spitze, Verbrauchs-Chips (eine Schätzung aus dem Durchschnitt des Autos), die Route auf einer **Karte in voller Breite im Format 16:9** nach Tempo eingefärbt (blau langsam, grün und gelb dazwischen, rot ab 130 km/h; mit markiertem Start und Ziel) und der Fahrstil (braucht aufgezeichnete Positionen; von Hand eingetragene Fahrten zeigen Dauer und Ø aus den Zeiten). Eine Fahrt, die ein **Plugin** aufgezeichnet hat, trägt einen Stecker und sagt es unter *Quelle* (von Hand, Plugin, GPX- oder CSV-Import). *Export* schreibt PDF oder CSV, *Import* liest eine GPX-Datei (eine Datei ist eine Fahrt) - und *CSV importieren* holt die Fahrten einer Fahrtenbuch-App, einer Tabelle oder eines Exports dieser App in drei Schritten wie der Import der Tankungen: *Datei*, *Spalten* (Car Assistant rät, welche Spalte das Datum, die Zeiten, die Orte, die Kilometerstände, die Strecke, die Kategorie und der Zweck ist; gebraucht werden ein Datum und eine Strecke - oder der Kilometerstand bei Start und Ende) und *Importieren* (was bereit ist, was übersprungen wird, weil es schon im Fahrtenbuch steht, welche Zeilen nicht gelesen werden konnten; vor dem Druck auf *Importieren* wird nichts geschrieben). Dieselbe Datei zweimal fügt nichts hinzu. Der Reiter **Auswertung** (die Zeiträume sind die kleinen Reiter oben darin) zeigt Anzahl und Länge der Fahrten, ihren Anteil nach Art, ein Balkendiagramm der Fahrtlängen, eine Heatmap aus Wochentag und Tageszeit und den Fahrstil über alle aufgezeichneten Fahrten (starke Bremsungen je 100 km, Ø Tempo in Bewegung, Stillstand, Spitze).

### Karte

**Karte** (*Weiteres → Karte*, unter *Integrationen* einzuschalten) ist eine Karte über die ganze Fläche mit dem Auto und - wenn du es im Browser erlaubst - deinem eigenen Standort, einer Suche nach Orten und Adressen und *Route starten*, das ein Ziel an das Plugin des Autos schickt (wenn es Navigation anbietet) oder deine Navigations-App öffnet. Siehe [Integrationen](integrations.de.md#karte).

### Kostensicht

Die **Kostenseite** (*Weiteres → Kostensicht*) zeigt, wohin das Geld geht. Die Übersicht nennt die Ausgaben eines Zeitraums – Tage, Wochen oder Monate und wie viele davon – mit dem Durchschnitt je Tag, Woche oder Monat, den *Alle Kosten je 100 km* und dem teuersten Eintrag. *Wohin das Geld geht* ist ein Balken und eine Liste nach Art (Tanken oder Strom, Service, Umbauten, Teile, Fixkosten); ein Tipp auf eine Art listet darunter ihre Einträge. Danach folgen ein Diagramm je Zeitraum und eine Liste jedes Eintrags mit Preis - tippe auf eine Kategorie, um zu filtern; darunter kommen Verbrauch, Preis je Liter und Kilometer. Neben der Übersicht liegen die Reiter *Fixkosten* und *Rechnungen*. Den Zeitraum wählst du neben den Reitern: *Tage*, *Wochen* oder *Monate* und wie viele (von 1, 3 oder 7 Tagen bis 90, von 1 Woche bis 52, von 1 Monat bis 60). Beim Wechsel dazwischen bleibt etwa dieselbe Spanne, und die Seite öffnet mit dem kürzesten der Zeiträume 3, 6 und 12 Monate, der alle deine Einträge enthält.

### Fixkosten

**Fixkosten** (der zweite Reiter der Kostenseite, neben der Übersicht) sind alles, was du immer wieder zahlst: KFZ-Steuer, Versicherung, Parken, eine Mitgliedschaft – oder einmalig eine Vignette.

1. Lege einen Eintrag an: eine **Art**, den **Betrag je Zahlung**, **wie oft** gezahlt wird (jährlich, halbjährlich, vierteljährlich, monatlich, einmalig), die **erste Fälligkeit** und, wenn du magst, ein **Ende**.
2. Die Kostenseite zählt jede Zahlung an dem Tag, an dem sie fällig ist – nie im Voraus. Ein Monatstag, den der Monat nicht hat (der 31.), fällt auf dessen letzten Tag.
3. Ändert sich der Betrag (ein neuer Versicherungstarif), lege einen neuen Eintrag an und gib dem alten ein Enddatum.

### Rechnungen

**Rechnungen** (der dritte Reiter der Kostenseite) sind für das Papier, das die Kosten macht. Alles wird **auf diesem Server gelesen – nichts wird irgendwohin gesendet**.

1. Eine Rechnung *Fotografieren* oder ein PDF, ein Bild oder einen Scan *Hochladen* (deutsche und englische Rechnungen).
2. Car Assistant liest den Text (den Text eines PDFs, bei einem Foto per Texterkennung) und findet Datum, Gesamtbetrag, Absender, Rechnungsnummer, Kilometerstand und worum es geht: Service, Teile, Umbau, Fixkosten oder ein Tankbeleg. Zeigt die Rechnung Netto, MwSt und Gesamtbetrag, werden die Zahlen gegeneinander geprüft (ein Haken); ein Betrag, der nur geraten ist, sagt das.
3. *Prüfen und buchen* öffnet das gewohnte Formular dieser Art Eintrag, ausgefüllt: du siehst nach, änderst, was nicht stimmt, und speicherst – **nichts wird von selbst gebucht**.

Die Rechnung bleibt als Dokument erhalten (Kategorie *Rechnung*, auch in den [Dateien](files.de.md) des Autos) und der Eintrag zeigt auf sie zurück; dieselbe Datei zweimal hochgeladen wird bemerkt. Ein Kostenvoranschlag, ein Lieferschein oder eine Mahnung wird erkannt und markiert. Fotos und Scans brauchen Texterkennung auf dem Server (die App bringt sie mit); eine Datei, die sich nicht lesen lässt, wird aufbewahrt und lässt sich trotzdem buchen, indem du die Werte tippst.

### Werkstatt

**Werkstatt** (*Weiteres → Werkstatt*) ist ein Eintrag mit vier Reitern. Jede Ausgabe erscheint in der Kostensicht.

- **Service** ist die Geschichte dessen, was am Auto gemacht wurde: Datum, Kilometerstand, die Arbeit, die Werkstatt und was es gekostet hat.
- **Zusatzarbeiten** listet Aufgaben, die wiederkehren. Eine Aufgabe hat ein Intervall in Kilometern, in Monaten oder beides und Datum und Kilometerstand des letzten Mals. Eine Karte je Aufgabe (ihr Symbol passt zur Arbeit) zeigt das Intervall, einen Fortschrittsbalken und *zuletzt* / *nächste*, und die Seite zeigt, was überfällig oder bald fällig ist. *Heute erledigt* nimmt das heutige Datum und den Kilometerstand als letztes Mal; *Bearbeiten* (unten rechts in der Karte) öffnet *Jetzt erledigt – bei Kilometerstand* mit *Zurücksetzen* oben und darunter das Formular. Vorgegebene Aufgaben gibt es nicht, weil jedes Auto anders ist.
- **Teile** hält fest, was du gekauft hast – Name, Teilenummer, Geschäft, Menge, Kosten – und ob es eingebaut ist. Die Karten sehen aus wie Kassenzettel: Datum und Shop, Teil und Preis, Details.
- **Umbauten** hält fest, was du am Auto verändert hast (Datum, Kilometerstand, die Arbeit, Kosten), als Karten nach Jahr gruppiert mit der Summe des Jahres; der Plus-Knopf öffnet das Formular wie auf jeder anderen Seite.

### Termine

**Termine** (*Weiteres → Termine*) sind die Daten, die kommen: die nächste Hauptuntersuchung, ein Service, die Versicherung, die Steuer oder etwas anderes.

- Oben steht ein **Kalender**: ein Monat als Raster der Tage (Montag zuerst), heute umrandet, die Termine auf dem Handy als bunte Punkte und auf breiten Bildschirmen mit Namen, nach Dringlichkeit gefärbt. Ein Tipp auf einen Tag zeigt seine Termine, und *Termin hinzufügen* legt einen an diesem Tag an.
- Darunter listet eine kompakte Spalte sie, jeder mit einem *Bearbeiten*-Knopf. Die Gruppen *Kommende* und *Abgeschlossene Termine* (als erledigt markiert) erscheinen nur, wenn es solche gibt.
- Ein Termin hat eine Art, einen Titel und einen Monat oder einen Tag, geschrieben wie unter *Einstellungen → System → Region* eingestellt.
- Die App erinnert dich vor der Fälligkeit (die Meldungen schaltest du unter *Einstellungen → Benutzer → Benachrichtigungen* ein), und der kleine Kalender-Knopf übergibt eine Datei für deinen Kalender – siehe [Termine in deinem Kalender](#termine-in-deinem-kalender).

### Reifen

**Reifen** (*Weiteres → Reifen*) führt je Saison einen Satz – Sommer, Winter, Ganzjahr – auf drei Reitern. Ein Satz hat einen Namen, seine Größen (vorn und hinten), den Lagerort und Notizen; die empfohlenen Drücke (normal und voll beladen, Vorder- und Hinterachse) gehören zur Saison. Der Stift öffnet ein Formular für alle drei Saisons mit einem *Speichern*. Ein Satz, der nicht montiert ist, hat den Button *Die Reifen wurden montiert*: Er speichert, was du getippt hast, und markiert den Satz als den am Auto – Datum und Kilometerstand werden vermerkt und seine Karte bekommt einen Rahmen. *Leeren* entfernt einen Satz nach einer Rückfrage, mit seinen Drücken und der Markierung *montiert*. Der montierte Satz trägt ein Schild-Symbol, und der letzte Messwert des Autos steht neben den empfohlenen Drücken.

### Handbuch

Das **Handbuch** (*Weiteres → Dokumente*, der Reiter *Handbuch*) hält das Handbuch deines Autos in der App, damit du es Seite für Seite lesen kannst - auch ohne Verbindung zum Internet.

1. Tippe auf *Handbuch importieren* und wähle die Datei: ein **PDF** (mit Textebene, kein Scan - sonst findet die Suche nichts), ein **EPUB**, eine Text- oder **Markdown**-Datei oder ein [Paket mit Seitenbildern](manual-package.de.md).
2. Die App liest die Datei **auf deinem eigenen Server** - nichts wird irgendwohin gesendet - und baut die Liste der Kapitel.
3. Die Seite listet die Kapitel; ein Tipp öffnet die Seite. Das Suchfeld findet ein Wort im ganzen Handbuch und zeigt es in seinem Satz, und *Weiterlesen* führt dahin zurück, wo du aufgehört hast. Seiten zeigen sich als Bild oder als Text.

*Export* schreibt ein EPUB davon, *Ersetzen* importiert eine andere Datei, und der Papierkorb-Knopf entfernt das ganze Handbuch mit Seiten, Kapiteln und Leseposition.

### Tanken

**Tanken** enthält oben die **Tankstellensuche** und darunter die Tankungen, nach Monaten. Die Suche ist bewusst einfach: Sie weiß, was dein Auto braucht (Diesel oder Benzin), sucht im Umkreis von 15 km und zeigt jede Tankstelle in einer Zeile – Name, Entfernung und Preis, die günstigste grün markiert; zwei Knöpfe wählen *rund ums Auto* oder *meine Position* (bis du einen drückst, stehen beide in Grau, danach leuchtet der gewählte grün); jede Tankstelle hat den Knopf *Route starten*, der deine Navigations-App öffnet. Die Einstellungen der Spritpreise (Preisquellen je Land, deine eigenen Keys, Startwerte) liegen hinter dem Zahnrad oben.

**Bei einem Elektroauto sucht dieselbe Seite Ladepunkte** (*Ladesäulensuche*): rund ums Auto oder um dich, mit Steckern und Leistung, sortiert nach Entfernung oder Leistung und gefiltert nach *mindestens 22 / 50 / 150 kW* und nach Stecker (CCS, Typ 2, CHAdeMO, NACS); ein Tipp öffnet die gewählte Navigation. Die Quelle ist OpenStreetMap (ohne Schlüssel) oder Open Charge Map (ein eigener Schlüssel, am Zahnrad einzustellen); ob ein Ladepunkt gerade frei ist, ist nicht bekannt - siehe [Ladepunkt-Anbieter](charge-providers.de.md). Das Zahnrad enthält auch *Strom zu Hause*: dein Preis je kWh, mit dem langsames Laden ohne Rechnung als Schätzung (mit ~ gekennzeichnet) gerechnet wird.

**Die Wallbox-Karte.** Auf der Laden-Seite eines Elektroautos zeigt eine Karte die Ladung, wie sie gerade läuft - sobald etwas Car Assistant sagt, was eine Wallbox tut (ein Plugin oder das [Home-Assistant-Plugin](home-assistant.de.md#eine-wallbox)): ein **Ring** mit dem Akku und dem Ziel als Marke, Punkte, die um ihn laufen, solange Strom fließt, die **Leistung in kW** gegen das, was die Wallbox mit dem eingestellten Limit geben darf, Volt und Ampere, die **Kurve der Leistung** und die Zahlen der Ladung - die Energie, wie lange, die Kosten zu deinem Preis zu Hause, wann sie fertig ist, der Anteil, der nicht im Akku ankam. Es gibt einen Zustand für jeden Moment (*Kein Auto, Angesteckt, Wartet, Lädt, Fertig, Störung*) und eine Kachel auf Home. Eine Ladung an einer Wallbox, die ihre Energie zählt, wird am Ende **mit den genauen kWh gebucht** (und den Kosten zum Hauspreis) - nichts zu tippen. Was nicht bekannt ist, wird nicht gezeichnet, und die Klappe *Woher die Werte kommen* nennt die Entitäten von Home Assistant dahinter. Hat das Home-Assistant-Plugin Entitäten dafür, hat die Karte auch **Knöpfe** für das, was man an einer Wallbox tun will: pausieren oder fortsetzen, jetzt laden, eine Störung quittieren, den Maximalstrom um einen Schritt ändern und den Modus wählen - nur für Administratoren und nur, was die für dieses Auto gebundenen Entitäten können ([so geht's](home-assistant.de.md#die-wallbox-steuern)).

**Beleg scannen.** Oben im Formular einer Tankung - einer neuen oder jeder vorhandenen (tippe auf ihre Karte) - nimmt *Scannen* ein Foto des Tankbelegs auf (das Handy öffnet die Kamera), *Datei laden* nimmt ein Foto aus der Mediathek oder ein PDF. Die Datei wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und sofort verworfen; es füllt nur das Formular: Datum, Menge, Preis je Einheit, Betrag, Name der Tankstelle, das Produkt (zum Beispiel *Super E10*) und - wenn die Tankstelle ihn aufgedruckt hat und der Eintrag noch keinen hat - den Kilometerstand (ein schon vorhandener, zum Beispiel der eigene Stand des Autos, bleibt). Die ausgefüllten Felder sind markiert; prüfe sie und speichere. Die App prüft, dass *Menge x Preis = Betrag* ergibt, findet so eine falsch gelesene Ziffer und rechnet einen fehlenden Wert aus (und sagt dir das). Ohne die Texterkennung auf dem Server gibt es den Knopf einfach nicht. Mehr unter *Schnell eintragen* weiter oben.

### Kilometerstand

**Kilometerstand: ein Zählwerk zum Umdrehen.** Der Kilometerstand auf dem Dashboard ist ein dunkler Kasten wie ein Zählwerk, mit seiner Beschriftung darüber: Die Ziffern laufen wie bei einem mechanischen Zähler von oben nach unten durch. Tippe irgendwo darauf, und er dreht sich zur Eingabe um, die den letzten Stand als Hinweis zeigt: Zahl tippen, oder ein Foto des Tachos aufnehmen (Kamera-Knopf) oder eins auswählen (Hochladen-Knopf). Das Foto wird wie ein Beleg auf deinem eigenen Server gelesen und nie gespeichert. Die gefundene Zahl ist nur ein Vorschlag: Sie wird mit dem letzten Stand verglichen, und es erscheint eine Warnung, wenn sie niedriger oder viel höher ist. Gespeichert wird erst mit dem Haken; ein Tipp irgendwo anders dreht den Kasten zurück. Solange ein Plugin den Kilometerstand meldet, gibt es nichts zu tippen: Das Zählwerk steht dann nicht im Dashboard, das Widget *Kilometerstand* (für so ein Auto standardmäßig an) zeigt die Zahl stattdessen. Das gilt nur, solange das Plugin existiert: Entfernst du es (oder löschst den Home-Assistant-Sensor des Autos), gehört der Kilometerstand wieder dir - der letzte Stand bleibt, und das Zählwerk ist zurück im Dashboard. Bei einem Auto ohne Stand bietet das Dashboard dieselbe Eingabe für den ersten an. Das Zählwerk sitzt unter dem Auto - auch unter einer Reichweite - und ist die Stelle, um den Kilometerstand auf dem Dashboard zu ändern. Im Fahrzeugpass hat die Karte *Kilometerstände* dieselbe Eingabe als Feld oben (Zahl tippen oder den Kamera-Knopf benutzen); wie das Zählwerk gibt es sie nur, solange kein Plugin den Kilometerstand meldet. Das Widget *Kilometerstand* (standardmäßig aus, einschalten unter *Dashboard anpassen*) **zeigt** den Stand nur - es hat keine eigene Eingabe - in drei Darstellungen zur Auswahl, in seinen Einstellungen: *Text* (die schlichte Zahl, die Voreinstellung), *Walzen* und *Zählwerk* (derselbe Kasten ohne Umdrehen, der sich der Breite seines Platzes anpasst; das Zählwerk steht dann im Widget und wird nicht ein zweites Mal unter dem Auto gezeigt). In den Darstellungen *Text* und *Walzen* zeigt die Kachel außerdem die Kilometer der letzten sechs Monate als kleine Balken (der aktuelle Monat markiert) - sonst nichts, damit die Kachel ruhig bleibt.

**Ein Kilometerstand, der rückwärts läuft.** Eine Zahl unter dem letzten Stand oder weit darüber (mehr als 100.000 km) wird nicht gespeichert, bevor du sie bestätigst - die Seite sagt warum und bietet *Trotzdem speichern* an. Die *Kilometerstände* stehen als Reiter auf der Fahrten-Seite (der Link *Alle Stände* auf der Rückseite des Kastens führt dorthin; bei einem Auto mit ausgeschalteten Fahrten öffnet sich dieselbe Liste auf einer eigenen Seite) und listen jeden Kilometerstand des Autos - Stände, Tankungen, Service-Einträge, Umbauten und Fahrten - **Monat für Monat**: oben ein kleines Diagramm des ganzen Verlaufs, die Stände, die nicht zu den anderen passen, zuerst (zum Beispiel markiert 52.000, 520.000, 52.500 die 520.000), dann eine Zeile je Monat - was darin gefahren wurde -, die ihre Stände aufklappt; die Monate laden zu sechst. Ein einfacher Stand lässt sich dort löschen, **auch einer, den ein Plugin gemeldet hat**: er sagt *Plugin: <Name>*, so lässt sich ein falscher Wert immer richtigstellen; bei den anderen öffnet der Stift den Eintrag. Meldet ein Plugin den Kilometerstand, gibt es kein Feld zum Eintippen - die Liste bleibt. Passt etwas nicht, sagt das Dashboard es, denn ein falscher Stand bringt Verbrauch, Termine und Fahrten durcheinander - auch die, die davor eingetragen wurden.

### Autos mit zwei Energien

**Autos mit zwei Energien (Benzin und Gas, Plug-in-Hybrid, Range Extender).** Wähle in den Fahrzeugdaten die erste Energie und dann – wenn das Auto eine hat – eine *zweite Energie*; die zweite Zeile bietet nur an, was die erste zulässt (wählst du eine andere erste, springt sie auf *Keiner*): Benzin oder Diesel plus Gas (Autogas, Erdgas) oder plus Strom (ein Plug-in-Hybrid), Gas plus Benzin (der Benzintank eines Autos, das mit Gas fährt), ein Elektroauto plus Benzin (ein Range Extender). Ein *Hybrid* ist ein Benzin- oder Dieselauto – wähle das, und Strom als zweite Energie, wenn es einen Stecker hat (ein Auto, das früher als *Hybrid* eingetragen wurde, behält diese Wahl). Die Einführung beim ersten Start und ein neues Auto fragen dasselbe und nur das Wichtigste (Name, Kennzeichen, Kilometerstand); alles Weitere – Tank, Akku, Stecker, Identifikation, Papiere, ein Foto – ergänzt du im Fahrzeugpass (ein Plug-in-Hybrid fragt dort auch nach dem Akku und dem AC-Stecker). **Die Tanken-Seite hat für jede Energie einen Reiter** (ein Symbol und ein Wort: *Tanken* und *Laden* bei einem Plug-in-Hybrid oder Range Extender – die Seite heißt dann *Tanken & Laden* –, die Namen der beiden Kraftstoffe bei einem Auto mit Benzin und Gas); ein Auto mit einer Energie hat keine Reiter. Was auf der Seite steht, gehört zum offenen Reiter: die Liste seiner Einträge, eine Karte mit seinen eigenen Zahlen (die Anzahl, der Durchschnittsverbrauch und die Kosten je 100 km dieser Energie aus ihren eigenen Tankungen – genau, wenn das Auto zwischen zwei vollen Tanks nur damit gefahren ist; die Kilometer mit der anderen Energie zählen mit, bei einem Plug-in-Hybrid ist es also der Anteil dieser Energie an 100 km Fahrt), das Formular mit den Worten und der Einheit dieser Energie (Liter oder Kilowattstunden; ein Server mit US-Einheiten zeigt nur Liter als Gallonen), die Suche (Tankstellen auf einem Reiter mit Benzin oder Diesel, Ladesäulen mit den Steckern des Autos auf dem Reiter Laden – die Tankstellen für Gas kennt keine offene Quelle, sein Reiter hat keine Suche) und eine Tankung oder Ladung, die das Auto von selbst bemerkt hat, jede auf dem Reiter ihrer Energie. Ein Beleg, der Gas nennt, wird erkannt. **Plug-in-Hybrid:** Eine Ladung ist ein Eintrag der zweiten Energie (kWh, Preis je kWh), bemerkt am Akkustand und am Ladesignal wie die Ladung eines Elektroautos – die Wallbox-Karte, die Ladevorgänge und ihre Zahlen stehen also auf seinem Reiter; die Startseite zeigt den Akku unter dem Tank. Der Verbrauch des ersten Kraftstoffs bleibt von den Tankungen der anderen Energie unberührt. Der CSV- und PDF-Export der Tankungen bekommt hinter der Menge eine Spalte *Kraftstoff* (das Gas in seiner eigenen Einheit). Home Assistant bekommt *Ø Verbrauch Gas* und, wenn die Gruppe Statistik eingeschaltet ist, *Letzter Verbrauch Gas*, *Kosten je 100 km Gas* und *Tankkosten Gas gesamt*; die Sensoren *Letzte Tankung* und *Menge der letzten Tankung* meinen immer den ersten Kraftstoff. Ein Plan oder eine Zählung *nach N Tankungen* einer Integration (zum Beispiel des Additivzusatzes) zählt nur die Tankungen des ersten Kraftstoffs – eine Gas-Tankung rückt sie nicht weiter und stellt die Frage nicht.

**Die zweite Energie auf Home, in den Meldungen, im Geld und in Home Assistant.** Home zeigt die erste Energie als große Zahl mit ihrer Reichweite und die zweite als Balken darunter: den Akku eines Plug-in-Hybrids (mit *der Reichweite allein mit dem Akku*, wenn das Auto sie meldet), den Benzintank eines Range Extenders, dessen AKKU die große Zahl ist – jede wird aus ihrem eigenen Wert gelesen (`fuel_level_pct` ist immer der Kraftstofftank, `battery_pct` der Akku; siehe die [Plugin-Schnittstelle](api.de.md)). Die zweite Energie hat **eigene Warnstufen** in den Fahrzeugdaten (*Zweite Energie: gelb / rot ab … und darunter*): gelb bei 20 %, wenn du keine einträgst, rot nur, wo du eine Stufe einträgst – der Akku eines Plug-in-Hybrids ist absichtlich leer. In *Einstellungen → Benutzer → Benachrichtigungen* hat ein Auto mit zwei Energien **zwei Meldungen**, *Tank wird knapp* und *Batterie wird knapp* (nach der Energie benannt), jede mit eigener Stufe und eigenem Stand: Der Abfall des Akkus verbraucht die Meldung über den Tank nicht. Die Meldung über die zweite Energie ist aus, bis du sie einschaltest, und öffnet den Reiter dieser Energie. Die **Kostenseite** zeigt das Geld der zweiten Energie als eigene Kategorie (*Strom*, in einer eigenen Farbe; jede Tankung in der Einheit ihrer Energie), und die **Fahrt** hat beide Verbräuche des Bordcomputers – Liter und kWh je 100 km. Home Assistant benennt die Sensoren der zweiten Energie nach dem, was sie ist (*Ø Verbrauch Strom*, *Tankkosten Strom gesamt*; das Gas eines Autos mit Benzin und Gas behält *… Gas*) und bekommt *Elektrische Reichweite* und *Stromverbrauch (Auto)*, wenn das Auto sie meldet.

### Additiv-Plan

**Additiv-Plan** ist die Seite der Integration *Additive* (*Weiteres → Additivzusatz*) – im Editor der Stopps ist die **Nummer** eines Stopps sein Griff: ziehe sie, um den Stopp zu verschieben (die Pfeiltasten verschieben ihn um eine Stelle; die Position, die als Nächstes dran ist, bleibt auf ihrer Nummer): ein Plan für Kraftstoff-Additive, den du selbst machst. Das **(i)** oben rechts öffnet *So funktioniert es* in einem kurzen Fenster. Oben zeigt ein **Ring** den Kreislauf – die Stopps im Uhrzeigersinn ab oben, der nächste groß, die davor abgehakt, eine Linie entlang dem, was schon gemacht ist – daneben steht, was die nächste Tankung braucht (*Vor der Tankung*) oder, direkt nach einer Tankung mit Additiv, die Frage (*Nach der Tankung*). Darunter hat die Seite drei Fenster, jedes mit eigenem *Bearbeiten* und eigenem *Speichern*: zuerst die *Additive* (bis zu vier, je eine Zeile: Name, Menge in ml oder l), dann die *Tankstopps* – die Stopps der Runde stehen als Kacheln über die ganze Breite (sind es mehr, als passen, scrollt die Zeile und zeigt den nächsten Stopp), jede Kachel ist eine Tankung (eine einfache Tankung oder eines deiner Additive); nach der letzten Kachel beginnt der Plan von vorn, der nächste Stopp ist markiert, *Bearbeiten* macht aus den Kacheln Zeilen – und die *Erinnerung* (an / aus und die Reichweite, unter der ein Widget auf der Startseite sagt, was die nächste Tankung braucht: ein Additiv zum Bereitlegen oder nichts). Speichern in einem Fenster lässt die anderen, wie sie waren. Ein Tipp auf eine andere Kachel macht sie zur nächsten Tankung – die Seite fragt vorher. Nach einer Tankung, bei der ein Additiv geplant war, fragt die App *Wurde es eingefüllt?* – oben auf der Tanken-Seite, auf der Seite und im Widget: *Ja* rückt den Plan weiter, *Nein* hält ihn auf diesem Stopp, und er fragt bei der nächsten Tankung wieder. Der Verlauf listet jede Tankung mit Datum, Kilometerstand und *eingefüllt / nicht eingefüllt* (mit der Uhrzeit der Antwort). Es wird nichts verkauft oder empfohlen; die Integration ist aus, bis du sie unter *Integrationen* einschaltest.

Das **Widget auf der Startseite** steht zuerst, bis du es verschiebst (*Bearbeiten* auf der Startseite, wie jedes Widget), und zeigt sich nur, wenn es etwas zu sagen hat: die Frage *Wurde es eingefüllt?*, ein Additiv zum Bereitlegen (die Reichweite liegt unter der Grenze) oder – Reichweite knapp, nichts geplant – *nichts zuzugeben*. Sonst wartet es außer Sicht; während du die Startseite anordnest, ist es als gestrichelter Platz da, damit du es verschieben kannst. Die **Meldung** aufs Handy schaltest du unter *Einstellungen → Benutzer → Benachrichtigungen* ein (der Schalter *Tankplan*, mit einer eigenen Reichweite wie beim Tank – leer heißt die Reichweite des Plans, *0* heißt sobald ein Additiv als nächstes dran ist).

![Der Additiv-Plan: die Frage, die Stopps als Kacheln, der Verlauf](screenshots/de/additive-plan.png)

### Coding (Steuergeräte)

**Coding (Steuergeräte)** ist die Seite der Integration *Coding* (*Weiteres → Coding*): eine Karte je Steuergerät des Autos mit Adresse, Name, Teilenummern und seiner Codierung als Bytes. Die *Werks*-Codierung wird einmal geschrieben und ändert sich nie; die aktuelle wird Byte für Byte verglichen, und ein geändertes Byte zeigt, was es war. Klappst du ein Gerät auf, ist sein erstes Byte schon gewählt; tippst du ein anderes Byte an, öffnet es sich als acht Bits (Werk und neu) mit einer Notiz je Bit. Zusammengehörende Bits werden gruppiert: wähle sie unter der Tabelle und drücke *Gewählte Bits gruppieren* - die Zeilen der Gruppe wachsen zu einem Block mit EINER Notiz (dem Namen) in der Mitte zusammen, und ein Byte kann mehrere Gruppen haben. Eine Gruppe lässt sich auch als eine Zahl setzen oder auflösen. Gespeichert wird erst, wenn du am Gerät *Speichern* drückst; *Zurücksetzen* nimmt alles zurück, was du dort geändert hast. *Neu = Werk* setzt den Werkswert als aktuelle Codierung ein (gespeichert wird erst mit *Speichern*), die Suche findet ein Gerät nach Adresse oder Name, und *Nur geänderte* zeigt die Geräte, deren Codierung abweicht. Die Seite funktioniert auf jedem Bildschirm: Die Bytes bilden ein gleichmäßiges Raster, und der Editor passt auf ein kleines Handy.

### Protokolle

**Protokolle** gehören zu jedem Plugin und zu jeder Integration, die eigenen Code laufen lässt (einen `service`); eine Integration, die nur aus Seiten und Einstellungen besteht, hat keines. Der Knopf *Protokoll* auf einer Kachel zeigt es (seine Zeilen, die Aufrufe). Der Schalter für mehr Details sitzt im Reiter *Allgemein* ihrer Einstellungen und geht nach 1, 3 oder 7 Tagen von selbst aus; entfernst du das Plugin, verschwindet auch sein Protokoll.

### Widgets und Knöpfe

**Widgets der Startseite.** *Aufmerksamkeit*, *Fahrzeugdaten* und *Standort* sind immer eine ganze Zeile; alle anderen können klein oder eine ganze Zeile sein.

**Widgets.** Jedes Widget sieht gleich aus: Symbol und Titel links, rechts eine kleine Notiz (das letzte Signal des Autos) oder der Pfeil, dann der Wert und höchstens eine Zeile; Status-Chips stehen rechts, der Text links. *Fahrzeugdaten live* zeigt eine schlanke Zeile je Wert; *Standort* zeigt den Ort, ob das Auto hier steht oder fährt, die Karte und drei Navigations-Links.

**Knöpfe.** Nebenaktionen sind leichte, umrandete Knöpfe, eine Knopfreihe bleibt einzeilig; nur die eine Hauptaktion einer Seite ist ein gefüllter Knopf.

## Navigation
Die Seitenleiste zeigt Name und Slogan als eine Einheit (gleich breit, die Größe folgt der Leiste). Der Punkt am Fuß ist grün, wenn alles aktuell ist, und gelb, wenn Car Assistant oder ein Paket ein Update hat (beim Darüberfahren steht der Grund; auf breiten Bildschirmen erscheinen darüber die Zeilen *System vX* / *Plugins n Updates*). Auf der Kachel eines Pakets (*Integrationen* oder *Plugins*) tippst du auf **Update verfügbar**: Ein Fenster zeigt die installierte und die neue Version und was neu ist, dann *Jetzt aktualisieren* oder *Abbrechen* ([Einzelheiten](sources.de.md#ein-paket-aktualisieren)).

In einem Plugin oder einer Integration - ihren Einstellungen, dem Log, der Einrichtung oder ihrer eigenen Seite - führt *Zurück* im Kopf zur Liste, zu der das Paket gehört (*Plugins* oder *Integrationen*), und auf einem Tablet oder Computer bleibt dieser Eintrag in der Seitenleiste auf jeder Seite des Pakets markiert. Eine Seite mit eigenem Eintrag unter *Weiteres* (wie *Coding*) lässt diesen Eintrag markiert und führt zurück nach *Weiteres*.

**Zusatzarbeiten – das Symbol einer Arbeit:** eine Arbeit bekommt das Symbol, das zu ihrem Titel passt (eine Bremsenarbeit das Bremsen-Symbol, eine Batterie das Batterie-Symbol); der Chip vor dem Titel im Formular öffnet ein Raster mit über hundert Symbolen rund ums Auto, seine Teile, Flüssigkeiten, Elektrik und Werkzeuge – wähle eines, oder *Automatisch*, damit wieder der Titel entscheidet. Der Schalter unten im Formular heißt *Erinnerungen aktivieren* (Ja / Nein).

**Eine Status-Kachel ganz oben auf der Seite:** *Zusatzarbeiten* beginnt mit den fälligen Arbeiten – ein Ring (überfällig, bald fällig, in Ordnung), die Überschrift (*1 überfällig*), die überfälligen und bald fälligen aufgelistet (ein Tipp führt zur Arbeit) und der Kilometerstand nur als kleine Zeile; *Sicherheit* beginnt mit dem Auto von oben – offene Türen und Fenster rot und aufgeschwungen, der Rest ruhig –, der Überschrift (*Fenster vorne links offen*) und der Verriegelung als kleinem Zustand. Darunter stehen zwei Listen, jeder Eintrag eine Karte wie auf den anderen Seiten: **Fahrzeugmeldungen** – was das Auto selbst meldet (ein Fehlercode wie *P0420* steht in der Karte), mit dem Status, den auch ein Diagnosegerät nennt: *Dauerhaft* (jetzt da und nie weg gewesen), *Sporadisch* (kommt und geht), *Ausstehend* – seit wann sie da ist, wie oft sie kam und bei welchem Kilometerstand. Den Verlauf schreibt die App selbst mit; eine Meldung, die weggeht, bleibt eine Weile unter **Gespeicherte Meldungen** (die neuesten zehn), und ein Plugin, das mehr weiß, kann es selbst sagen (*Plugin-API*, `warnings`). **Wartung & Termine** listet die fälligen Arbeiten und Termine, jeweils mit WANN sie fällig sind (*vor 58 Tagen*, *in 17 Tagen*) und dem Weg dorthin. Eine Liste ohne Eintrag ist eine ruhige Kachel mit grünem Ring – zwei ruhige Listen stehen nebeneinander.

**Dateien** ist der Datenordner des Autos – jede Art von Datei in eigenen Ordnern, vom Computer oder vom Handy hochgeladen (auch direkt von der Kamera), in der App geöffnet, verschoben, heruntergeladen oder gezippt: siehe [Dateien](files.de.md). Die alte Seite *Dokumente* ist darin aufgegangen: ihre Dateien liegen im Ordner *Documents*.

**Seiten, die zusammengehören, sind ein Eintrag mit Reitern:** *Kostensicht* (Übersicht, Fixkosten, Rechnungen), *Werkstatt* (Service, Zusatzarbeiten, Teile, Umbauten) und *Dokumente* (zuerst das Handbuch, dann deine [Dateien](files.de.md)). Jedes ist EIN Link – der Eintrag in der Leiste, wenn eine seiner Seiten dort liegt, sonst eine Zeile unter *Weiteres* – und jede Seite davon trägt den Namen der ganzen Gruppe als Titel; eine Reiterleiste mit je einem Symbol führt zu den anderen (am Handy zeigt nur der offene Reiter seinen Namen). Die Werkstatt und die Dokumente sind je EINE Integration: unter *Integrationen* und in der Einführung ist jede EINE Zeile mit EINEM Schalter – alles oder nichts, für einen Teil davon gibt es keinen Schalter; die Km-Zähler und die Auswertung gehören zu den Fahrten und haben keinen eigenen Schalter. Die **Notizen** eines Eintrags (Service, Umbauten, ...) stehen ausgeschrieben unter seinen Angaben.

*Weiteres → Integrationen → Navigation verwalten*: Die ersten vier Seiten stehen in der Leiste, der Rest unter *Weiteres*, in derselben Reihenfolge. **Die Standard-Reihenfolge** ist überall dieselbe – in der Einführung, unter Integrationen, in der Leiste und unter Weiteres: **Fahrten, Sicherheit, Karte, Tanken** (*Laden* bei einem Elektroauto) in der Leiste; **Werkstatt, Reifen, Termine, Kostensicht, Dokumente** unter *Weiteres*. Eine Seite heißt überall gleich. Verschiebst du eine Seite, gehört die Reihenfolge dir; *Zurücksetzen* bringt den Standard zurück. (Das Update, das diese Reihenfolge brachte, hat jedes Auto einmal neu sortiert; danach wird nichts mehr neu sortiert.) Integrationen und Plugins stehen immer am Ende. Schaltest du eine feste Integration aus, verschwindet ihre Seite aus der Navigation; die Listen bleiben synchron.

## Anmeldung, Passkeys und Passcode
*Einstellungen → Benutzer* beginnt mit der Karte **Konto & Login**: wie du die App öffnest - und wie sonst niemand.

**Brauche ich ein Konto?** Nicht, solange du Car Assistant nur innerhalb von Home Assistant öffnest (über dessen Seitenleiste): Home Assistant hat dich schon angemeldet, und die Karte sagt *Nur Home Assistant*. Ein Konto brauchst du, wenn die App **direkt** aufgehen soll - über die IP-Adresse deines Home Assistant und einen Port im Heimnetz oder über eine eigene https-Adresse von außen (siehe [Handy und Zugriff von außen](web-app.de.md)). Solange es kein erstes Konto gibt, bleibt dieser Direktzugriff gesperrt.

### Das erste Konto anlegen

1. *Einstellungen → Benutzer → Konto & Login*: Tippe einen **Benutzernamen**, ein **Passwort** und das Passwort noch einmal und drücke *Konto anlegen*.
2. Dieses erste Konto ist der **Administrator** (in der App *Admin*); es kann nicht gelöscht werden. Das Abzeichen sagt jetzt *Login aktiv*, und die direkte Adresse fragt nach Name und Passwort.

**Die Regeln.** Ein Benutzername hat 3 bis 32 Zeichen - Buchstaben, Ziffern, Punkt, Unterstrich oder Bindestrich - und beginnt mit einem Buchstaben oder einer Ziffer. Ein Passwort hat mindestens 10 Zeichen und beginnt und endet nicht mit einem Leerzeichen. Sobald die App **von außen** erreichbar ist (unter *Einstellungen → System* ist eine https-Adresse gespeichert), gelten strenge Regeln: mindestens 12 Zeichen, mindestens drei der vier Arten (Kleinbuchstaben, Großbuchstaben, Ziffern, Sonderzeichen) und nichts Einfaches - kein gängiges Wort, nicht dein Name, nicht nur wenige verschiedene Zeichen. Die Seite sagt dir, was nicht stimmt.

### Name und Passwort

Die Stifte neben *Benutzername* und *Passwort* öffnen ein kleines Fenster. Ein neues Passwort fragt nach dem alten; von außen fragt auch ein neuer Name nach dem Passwort. *Andere Geräte abmelden* beendet jede andere Anmeldung von dir und lässt diese bestehen; *Abmelden* beendet diese.

**Passwort vergessen?** Öffne Car Assistant **innerhalb von Home Assistant**, gehe auf *Einstellungen → Benutzer → Konto & Login*, tippe auf den Stift neben *Passwort* und lasse das alte Passwort leer: Home Assistant hat dich schon angemeldet, deshalb fragt dort niemand danach. Die Anmeldeseite sagt dasselbe.

### Passkeys

Ein Passkey meldet dich an, **ohne dass du ein Passwort tippst**: Das Handy oder der Computer prüft, dass du es bist (Fingerabdruck, Gesicht oder der Gerätecode). Er ist freiwillig, du kannst mehrere haben, und das Passwort funktioniert weiter.

1. Öffne Car Assistant **direkt** über deine eigene https-Adresse - ein Passkey lässt sich im Home-Assistant-Panel nicht anlegen.
2. *Einstellungen → Benutzer → Konto & Login → Passkeys*: Tippe auf das Plus (*Anlegen*) und beantworte, was das Gerät fragt.
3. Ab jetzt bietet die Anmeldeseite *Mit Passkey anmelden* an.

Jedes Gerät bekommt einen eigenen Eintrag; das Kreuz neben einem Eintrag entfernt ihn. Der Administrator kann alle Passkeys einer Person entfernen (siehe *Benutzer und der Administrator*).

### Passcode

Ein Passcode ist eine kurze Zahl mit **6 bis 12 Ziffern**. Er sperrt **dieses Gerät** nach einigen Minuten Untätigkeit (1, 5, 15 oder 60; 15, bis du etwas wählst) und öffnet es wieder - schneller als das Passwort. Ein neues Gerät braucht zum Anmelden weiter das Passwort.

1. *Konto & Login → Passcode → Anlegen*: Tippe die Zahl zweimal, wähle die Minuten und tippe dein aktuelles Passwort (damit sicher ist, dass du es bist).
2. *Jetzt sperren* sperrt sofort. Die Sperrseite sagt *Hallo ... – gib deinen Passcode ein*; *Stattdessen mit dem Passwort anmelden* ist der Ausweg, wenn du ihn vergisst.
3. *Ändern* ändert die Zahl oder die Minuten, *Passcode entfernen* schaltet ihn aus.

Der Passcode gehört dir und dem Gerät. Es gibt ihn nur, wenn du direkt angemeldet bist, nicht im Home-Assistant-Panel.

### Benutzer und der Administrator

*Konto & Login → Benutzer* listet alle, die sich anmelden dürfen, mit ihren Passkeys und dem Tag der letzten Anmeldung.

1. *Benutzer hinzufügen*: ein Name und ein erstes Passwort. Sag es der Person - sie kann beides unter *Einstellungen → Benutzer* ändern.
2. *Verwalten* neben einer Person: ein **neues Passwort** setzen (jede Anmeldung dieser Person endet), die **Passkeys entfernen** oder die Person **löschen**. Der Administrator kann nicht gelöscht werden.

Ein Benutzer arbeitet mit den Autos; nur der Administrator ändert von außen, was für die ganze App gilt: die *System*-Einstellungen, Quellen, Plugins und ihre Tokens, die Sicherungen eines Autos und die Benutzer.

### Gesperrte Anmeldungen

Beim Direktzugriff wird jedes falsche Passwort gezählt - je Adresse und je Name. Nach **3, 5, 8 oder 10** falschen Versuchen (5, bis du etwas wählst) wird die Adresse oder der Name für **5, 15, 30, 60 oder 240** Minuten gesperrt (15, bis du etwas wählst). Beides stellst du unter *Einstellungen → System → Schutz der Anmeldung* ein.

*Einstellungen → Benutzer → Gesperrte Anmeldungen* listet, was gesperrt ist, mit den Minuten, die noch bleiben. *Freigeben* lässt eine Sperre los, *Alle freigeben* jede - der schnellste Weg hinaus, wenn du dich selbst ausgesperrt hast.

## Benachrichtigungen
Benachrichtigungen sind **ein System pro Person** unter *Einstellungen → Benutzer* – unter *Auto* oder *System* wird dazu nichts eingestellt. Zwei Schritte: Sag der App zuerst, **wohin sie senden soll** (einmal je Gerät), und wähle dann, **was du hören willst** (je Auto).

### Schritt 1: für dein Gerät einschalten

- **Mit einem Port oder einer eigenen Adresse** (Direktzugriff, siehe [Handy und Zugriff von außen](web-app.de.md)): Die https-Adresse muss vorher unter *Einstellungen → System* gespeichert sein. Öffne Car Assistant **auf dem Gerät** über diese Adresse, gehe auf *Einstellungen → Benutzer → Benachrichtigungen* und tippe auf *Auf diesem Gerät aktivieren*; der Browser fragt einmal, ob er Mitteilungen zeigen darf - sag ja. Auf einem iPhone oder iPad füge die App zuerst zum Home-Bildschirm hinzu (Safari: *Teilen → Zum Home-Bildschirm*) und öffne sie von dort. *Test senden* zeigt, dass es klappt; die Liste nennt deine Geräte, das Kreuz entfernt eines.
- **Nur innerhalb von Home Assistant** (kein Port gesetzt): Trage den Namen des *Benachrichtigungsdienstes* deines Handys ein - mit der Companion App ist es `mobile_app_` und der Name des Handys, zum Beispiel `mobile_app_mein_handy` - und tippe auf *Test senden*.

### Schritt 2: wählen, was du hörst

Darunter **hat jedes Auto einen Reiter** (das Auto, mit dem du gerade arbeitest, ist zuerst offen; bei vielen Autos scrollen die Reiter zur Seite). Darunter schaltest du jede Art von Meldung dieses Autos mit runden Schaltern ein oder aus (*Ja* / *Nein*). Der letzte Reiter, *Weitere Autos*, ist das, womit ein später hinzugefügtes Auto startet; ein neues Auto bekommt von selbst seinen Reiter, ein entferntes verliert ihn. *Allgemein* ist ein eigenes Fenster für Meldungen, die nicht zu einem Auto gehören (zum Beispiel eine neue Version eines Plugins). Dieselbe Meldung erreicht eine Person nur einmal, und gleiche Meldungen ersetzen sich auf einem Gerät.

Die Meldungen sind: *Wartung fällig*, *Termine*, *Erinnerungen von Integrationen*, *Tankplan*, *Meldungen des Autos*, *Türen oder Fenster offen*, *Tank wird knapp* (bei einem Elektroauto *Batterie wird knapp*), *Reifendruck zu niedrig*, *Eine Fahrt ist zu Ende* und *Ein Tanken oder Laden wurde erkannt*.

### Nur, was ein Auto liefern kann
Ein Auto bietet nur die Meldungen an, die seine Daten liefern können: keine Reifendruck-Meldung, bevor ein Plugin oder eine Entität Reifendrücke meldet, keine Meldung für offene Türen ohne Türdaten und so weiter. Weitere erscheinen, sobald die Daten ankommen; was schon eingeschaltet ist, bleibt sichtbar.

### Tank oder Batterie wird knapp
*Tank wird knapp* (bei einem Elektroauto *Batterie wird knapp*) wird **einmal** gemeldet, sobald das Auto einen Wert an oder unter deiner Schwelle meldet - nicht alle paar Stunden, solange er niedrig bleibt.

1. Schalte die Meldung ein. Unter dem Schalter wählst du *Nach Füllstand* (ein Prozentwert) oder *Nach Reichweite* (Kilometer) und tippst die Zahl. Leer gilt der gelbe Stand des Autos (siehe [Fahrzeugdaten](#fahrzeugdaten)).
2. Die nächste Meldung kommt erst, nachdem der Wert um einen Abstand wieder über der Schwelle war - zum Beispiel nach dem Tanken oder Laden: **5 Prozentpunkte** über einem Stand oder - bei einer Reichweite - **ein Fünftel der eingestellten Reichweite, mindestens 10 km**.

Jede Person stellt die Schwelle für jedes Auto selbst ein.

### Tankplan
*Tankplan* (erscheint bei einem Auto, dessen Integration einen Plan hat, den du selbst machst, wie der Additiv-Plan) meldet zwei Dinge: die Frage *Wurde es eingefüllt?* gleich nach einer Tankung, bei der etwas geplant war – und alle paar Tage wieder, bis du geantwortet hast – und **einmal je Tankung**, was die nächste Tankung braucht, wenn die Reichweite unter deinen Wert fällt (*Zur nächsten Tankung bereithalten*). Unter dem Schalter stellst du diese Reichweite in km ein; leer gilt die Reichweite, bei der der Plan selbst erscheint (die graue Zahl), *0* meldet, sobald ein Additiv als nächstes dran ist. Ein Plan, bei dem nichts zuzugeben ist, sagt nichts. Jede Person stellt die Reichweite für jedes Auto selbst ein.

### Ohne Push über Home Assistant
Sind die MQTT-Sensoren an, hat jedes Auto in Home Assistant auch den Sensor **Letzte Benachrichtigung** (*Einstellungen → System → Sensoren in Home Assistant*, standardmäßig an). Er zeigt, was die App für das Auto meldet - immer, ohne dass jemand Benachrichtigungen eingerichtet haben muss - und eine Automation dort kann es weitergeben, zum Beispiel:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.mein_auto_letzte_benachrichtigung
actions:
  - action: notify.mobile_app_mein_handy
    data:
      title: Mein Auto
      message: "{{ state_attr('sensor.mein_auto_letzte_benachrichtigung', 'message') }}"
```

Der Name der Entität hängt vom Namen deines Autos ab (suche unter Entwicklerwerkzeuge → Zustände nach *Letzte Benachrichtigung*).

## Eine Web-App je Auto
*Einstellungen → Benutzer → Web-App für ein Auto* listet je Auto einen Startlink. Öffne den Link eines Autos in Safari, tippe auf *Teilen* und *Zum Home-Bildschirm*: Die App öffnet direkt dieses Auto und zeigt nur dieses - ohne Fahrzeugwechsel und ohne Liste der anderen. Sie braucht deine eigene https-Adresse (*Einstellungen → System*).

## Der Reiter System, Karte für Karte
*Einstellungen → System* enthält, was für **jedes Auto und jede Person** gleich ist. Innerhalb von Home Assistant darf es jeder ändern, der die App öffnet; beim Direktzugriff (ein Port oder eine eigene Adresse) nur der Administrator. Eine Karte speichert sofort (es gibt kein *Speichern*), außer sie hat einen eigenen Knopf.

- **System** (die Kacheln oben), **Region**, **Updates**, **Sensoren in Home Assistant**, **Navigations-App**, **Online-Dienste** und **Neuinstallation des Systems** - weiter unten.
- **Design** - die Farben der ganzen App. Ein Auto kann ein eigenes haben (*Einstellungen → Auto*), und mit einem Port jede Person (*Einstellungen → Benutzer → Persönliche Einstellungen*); *Wie das System* folgt diesem.
- **MCP-Zugriff** - [MCP-Zugriff](mcp.de.md).
- **Außerhalb von Home Assistant erreichbar** - der Port und die https-Adresse der App: [Handy und Zugriff von außen](web-app.de.md).
- **Kalender zum Abonnieren** - [Termine in deinem Kalender](#ein-kalender-der-sich-selbst-aktualisiert).
- **Schutz der Anmeldung** - [Gesperrte Anmeldungen](#gesperrte-anmeldungen).
- **Diagnose** - ein Bericht zum Finden von Fehlern: [Diagnose](diagnosis.de.md).
- **Sicherung & Wiederherstellung** - eine .zip mit allem dieses Servers: [Sicherungen](backup.de.md#2-system-sicherung-alles).

### Die Kacheln oben
Die Version, die Größe der Daten, die Zahl der Autos und Einträge und ob Home Assistant und MQTT verbunden sind.

### Region
Alles, was davon abhängt, wo du lebst. Es gilt für die ganze App.

- **Sprache** - Englisch oder Deutsch (weitere Sprachen sind Dateien: [Übersetzen](translating.de.md)). Die Seite lädt neu.
- **Datum** - die Reihenfolge von Tag, Monat und Jahr, oder *Automatisch* (die übliche Reihenfolge der Sprache). **Uhrzeit** - 24 oder 12 Stunden, oder *Automatisch*.
- **Zeitzone** - *Automatisch* ist die Zeitzone von Home Assistant; Sommer- und Winterzeit folgen von selbst. Die Zeile darunter zeigt die Zeit, wie die App sie jetzt hat.
- **Einheiten** - *Metrisch* (km, L, °C), *US* (mi, gal, °F) oder *UK* (mi, gal, °C) und die **Währung**. Alles wird in Kilometern, Litern und schlichten Zahlen **gespeichert** und nur in deinen Einheiten *angezeigt* - du kannst also jederzeit umstellen, ohne etwas umzurechnen oder zu verlieren.

### Updates
Nichts wird von selbst geholt, außer du schaltest es hier ein.

- **Quellen einmal am Tag prüfen** schaut in deinen Quellen nach, ob ein Plugin oder eine Integration eine neue Version hat ([Quellen und Pakete](sources.de.md)).
- **Einmal am Tag nach einem neuen Car Assistant suchen** liest eine kleine öffentliche Datei mit der neuesten Versionsnummer.
- **Jetzt prüfen** macht beides sofort.

Die Zeile unter den Schaltern nennt die neueste bekannte Version, wann zuletzt nachgesehen wurde und welche Pakete ein Update haben. Der Punkt am Fuß der Seitenleiste wird gelb, wenn etwas neu ist (siehe [Navigation](#navigation)). Car Assistant selbst wird in Home Assistant aktualisiert, wie jede App.

### Sensoren in Home Assistant
**Optional.** Jedes Auto wird in Home Assistant ein Gerät mit Sensoren (Kilometerstand, Füllstand, nächster Termin, Kosten ...) für deine Dashboards und Automationen. Es braucht einen MQTT-Broker - in Home Assistant die App *Mosquitto broker*.

1. Schalte *Sensoren in Home Assistant anlegen* ein.
2. Lass *MQTT von Home Assistant verwenden* an: Der Broker wird von selbst gefunden, und die Zeile sagt *Es wird der Broker von Home Assistant benutzt (automatisch)*. Sagt sie, dass keiner gefunden wurde, installiere die App *Mosquitto broker* in Home Assistant - oder schalte die Auswahl aus und trage deinen **eigenen Broker** ein: Die Adresse allein reicht (`192.168.1.5` oder `mqtt://192.168.1.5:1883`); Port 8883 oder `mqtts://` ist verschlüsselt; ohne Anmeldung lässt du Benutzer und Passwort leer.
3. *Was gesendet wird* (Klappe) wählt die Gruppen: Werte vom Auto, Wartung und Termine, Verbrauch und Tankkosten, mehr Statistiken, die Position auf der Karte von Home Assistant. Gesendet wird nur, was die App wirklich kennt; eine Gruppe, die du ausschaltest, verschwindet wieder aus Home Assistant.
4. *Benachrichtigungen als Sensor* gibt jedem Auto den Sensor *Letzte Benachrichtigung* - siehe [Benachrichtigungen](#ohne-push-über-home-assistant).

*Prüfen und warten* (Klappe) hat vier Helfer, jeder mit seiner Erklärung neben dem Knopf:

- *Home Assistant prüfen* schickt eine Testnachricht, sieht nach, ob sie angekommen ist, und zeigt die Entitäts-IDs, die Home Assistant den Sensoren gegeben hat.
- *Neu senden* schickt alle Sensoren noch einmal.
- *Neu einlesen* liest die Live-Werte des [Home-Assistant-Plugins](home-assistant.de.md) jetzt noch einmal.
- *Sensoren neu aufbauen* nimmt alle Sensoren aus Home Assistant und legt sie neu an. **Vorsicht:** Home Assistant bildet **neue Entitäts-IDs**, der Verlauf der alten und jede Automation, die ihre IDs nutzt, gehen verloren. Ein Auto, das du umbenennst, wird von selbst neu aufgebaut.

### Navigations-App
Wohin ein Ziel geht, wenn du *Route starten* drückst - auf der Karte, an einer Tankstelle, an einem Ladepunkt: *Automatisch* (das Plugin des Autos, wenn es navigiert; sonst Google Maps) oder eine der Apps der Liste. Jede Person kann unter *Einstellungen → Benutzer → Persönliche Einstellungen* ihre eigene wählen; diese Karte gilt für alle, die das nicht getan haben.

### Online-Dienste
**Aus, bis du sie einschaltest** - nichts wird von selbst aus dem Internet geladen.

- **Karteninfos anzeigen (Karte und Ortsnamen)** lädt die Kartenkacheln von OpenStreetMap.
- **Adresse für Ortsnamen** (optional) ist ein Nominatim-kompatibler Server (https), der auch die Straße des Autos liefert; leer heißt nur die Offline-Liste der Städte.
- **Google-Suche neben den Fahrzeugfeldern anbieten** setzt einen Link zur Websuche neben Felder, die man selten auswendig kennt.

Die Einstellungen der Spritpreise sind auf der Tanken-Seite, hinter dem Zahnrad.

### Neuinstallation des Systems
*Neuinstallation des Systems* löscht **alle Daten dieser App endgültig** und beginnt wie neu. **Lade vorher eine Sicherung herunter** (*Sicherung & Wiederherstellung*, direkt darüber). Tippe dann `RESET` und drücke *Alles löschen*; der Browser fragt noch einmal nach.

## Termine in deinem Kalender

### Ein Termin
Der kleine Kalender-Knopf an einem Termin gibt eine `.ics`-Datei mit allem, was die App darüber weiß: das Auto mit Kennzeichen, die Art, der Tag (ein Termin, der nur einen Monat nennt, ist der letzte Tag dieses Monats - der Text sagt es), ob er erledigt ist, und deine Notizen - mit zwei Erinnerungen, 14 Tage und einen Tag vorher, um 9:00 Uhr. Öffne sie auf dem Handy oder dem Computer, und Apple Kalender, Google Kalender, Outlook oder ein anderer Kalender bietet an, sie hinzuzufügen (Google Kalender im Web: *Einstellungen → Importieren*). Der Termin behält in der Datei seine Identität: Fügst du ihn nach einer Änderung noch einmal hinzu, wird der Eintrag aktualisiert, statt dass ein zweiter entsteht. Der Knopf oben auf der Seite lädt alle offenen Termine des Autos herunter.

### Ein Kalender, der sich selbst aktualisiert
*Optional, standardmäßig aus.* Die offenen Termine aller deiner Autos als EIN Kalender, den Apple Kalender, Google Kalender oder Outlook abonnieren und von allein aktuell halten.

1. Speichere zuerst die https-Adresse der App unter *Einstellungen → System → Außerhalb von Home Assistant erreichbar* ([so geht's](web-app.de.md)). Eine Kalender-App kann sich nicht anmelden, darum kann sie nur über diese Adresse kommen - ohne sie erreicht nichts außerhalb deines Heimnetzes die App, und die Karte sagt es.
2. *Einstellungen → System → Kalender zum Abonnieren* (Administratoren): Schalte *Kalender zum Abonnieren anbieten* ein. Die Adresse erscheint mit einem Kopieren-Knopf; *Adresse je Fahrzeug* gibt einen Kalender nur eines Autos.
3. Abonniere mit dieser Adresse. Apple Kalender: *Einstellungen → Kalender → Accounts → Account hinzufügen → Andere → Kalenderabo hinzufügen*. Google Kalender im Web: *Weitere Kalender → + → Per URL*. Google ruft die Adresse aus dem Internet ab und schaut nur alle paar Stunden neu nach; Apple Kalender ruft sie vom Gerät aus ab.

**In der Adresse steckt ein Geheimnis: Wer sie hat, liest die Termine aller Autos samt Notizen.** Poste sie nirgends. *Neue Adresse* beendet die alte (jeder Kalender, der abonniert hat, muss neu abonnieren), und Ausschalten beendet sie für immer. Das Geheimnis wird wie jedes andere versiegelt gehalten und wandert in einer Sicherung nur mit Passphrase mit.

### Nur solange die Funktion an ist
Der Knopf und die Dateien gibt es nur, solange *Termine* beim Auto an ist: Ein Auto, das sie ausgeschaltet hat, steht in keiner Datei und keinem Kalender, und ist die Funktion in jedem Auto aus, ist die Karte weg und die Adressen antworten *nicht gefunden*.

## Claude und MCP
Mit dem **MCP-Zugriff** unter *Einstellungen → System* lässt du Claude von überall deine Einträge lesen - und, wenn du es erlaubst, korrigieren: siehe [MCP-Zugriff](mcp.de.md).

## Archivieren und löschen
*Einstellungen → Auto → Sichern & verwalten*. **Archivieren** blendet das Auto aus der Autoauswahl und vom Dashboard aus; es steht ausgegraut ganz unten auf der Seite *Fahrzeuge*, wo **Wieder aktivieren** es zurückholt. **Löschen** entfernt das Auto samt aller Daten endgültig.

## Optionale Dienste (standardmäßig aus)
Nichts verlässt deinen Server, wenn du es nicht unter *Einstellungen* einschaltest:

- **Karteninfos** (*System*): zeigt die Standort-Karte mit OpenStreetMap-Kacheln, über die App geladen, **und** benennt Start und Ziel jeder Fahrt, sodass das Fahrtenbuch Namen statt Koordinaten zeigt. Die Karte ist standardmäßig aus.
- **Ortsnamen**: Sie kommen aus einer Offline-Liste der Städte der Welt und brauchen kein Internet. Eine Adresse für Ortsnamen (ein Nominatim-kompatibler Server, nur https) ist optional: Sie wird nur bei eingeschalteten Karteninfos gefragt, benennt Orte genauer und liefert auch die Straße des Autos.
- **Spritpreise**: werden auf der Tanken-Seite mit dem Zahnrad oben eingestellt (Preisquellen je Land, deine eigenen Keys, Startwerte). Für Deutschland brauchst du **deinen eigenen** kostenlosen Key von tankerkoenig.de - es gibt keinen eingebauten Key.

## Tanken und Laden werden erkannt
Bei einem Auto, das seinen Tankstand oder seine Batterie meldet, erkennt die App ein Tanken oder Laden von selbst.

### Ein Tanken
Springt der Tankstand um 15 Punkte oder mehr, erscheint ein unfertiger Tank-Eintrag (Datum, Kilometerstand und der Anstieg sind ausgefüllt) und eine Karte auf der Tanken-Seite mit einem Knopf *Ergänzen*.

1. Drücke *Ergänzen*: Der Eintrag öffnet sich.
2. *Scannen* oder *Datei laden*, dann sieh dir die ausgefüllten Felder an (die grobe Menge aus der Tankgröße steht nur als Hinweis im Mengenfeld).
3. Speichern - fertig, und der Hinweis ist weg.

Der Hinweis verschwindet auch von selbst nach drei Fahrten oder drei Tagen; der Eintrag bleibt und lässt sich jederzeit von seiner Karte aus ergänzen. Die Markierung, dass ein Eintrag erkannt wurde, steht in den eigenen Daten des Eintrags, nie in deinen Notizen. Du kannst unter *Einstellungen → Benutzer* darüber benachrichtigt werden: Die Mitteilung öffnet den Eintrag direkt (eine zu einer Fahrt öffnet diese Fahrt, eine zu einer Tür oder Fahrzeugwarnung die Statusseite), und ein Web-Push braucht dafür keine gespeicherte Adresse.

### Laden (Autos mit Batterie)
Beginnt das Auto zu laden, eröffnet die App einen *Ladevorgang* (Zeit, Batteriestand, höchste Leistung). Am Ende legt sie einen unfertigen Eintrag an (Energie und Preis von der Rechnung fehlen; eine ungefähre Energie schätzt sie aus der Batteriegröße) und listet die Ladevorgänge auf der Seite. Ergänze den Eintrag von der Rechnung, und der Ladevorgang zeigt die echte Energie, die Kosten, den Preis je kWh und den **Ladeverlust** (abgerechnet gegenüber dem, was in der Batterie ankam). Eine Zusammenfassung der letzten 90 Tage addiert Ladevorgänge, Energie, Kosten, Durchschnittspreis und Spitzenleistung und vergleicht schnelles mit langsamem Laden.

## Backup
*Einstellungen → System → Sicherung & Wiederherstellung* lädt ein Backup von allem herunter und spielt es zurück; *Einstellungen → Auto → Sichern & verwalten* sichert ein einzelnes Auto (siehe [Sicherungen](backup.de.md)).
