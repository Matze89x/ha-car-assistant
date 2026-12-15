# Changelog

[🇬🇧 English](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.md) · 🇩🇪 Deutsch

Versionierung: `RELEASE.FEATURES.FEHLER` – die erste Zahl zählt Releases (sie wird mit dem ersten offiziellen Release zu `1`), die mittlere Feature-Versionen, die letzte Fehlerkorrekturen. Die Stufe (Alpha, Beta) steht neben der Version.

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

## 0.7.24 Beta
- Neu: **Die Seiten bleiben auf dem Handy bei 100 %, bis du das Zoomen erlaubst** – *Einstellungen → Benutzer → Persönliche Einstellungen → Zoomen erlauben* ist ein neuer Schalter, und er ist aus: Solange er aus ist, zoomen Zwei-Finger-Zoom und Doppeltipp die Seiten nicht, im Browser wie in einer Web-App auf dem Home-Bildschirm (soweit der Browser des Handys es einer Seite überlässt). Die Seite folgt dem Schalter sofort, eine Web-App, die schon auf dem Home-Bildschirm liegt, bekommt es mit dem Update, und die Anmeldeseite lässt sich immer zoomen. Wo man sich über einen Port anmeldet, entscheidet jeder für sich; allein in Home Assistant gilt der Schalter für alle.
- Geändert: **Die Ladesäulensuche wartet auf ihre Quelle, wie die Tankstellensuche** – wo Home Assistant das Land kennt, fragt die Karte zuerst nach dem kostenlosen Schlüssel von Open Charge Map (oder danach, dass unter dem Zahnrad OpenStreetMap gewählt wird): bis dahin sagt das ein gelber Hinweis, und die Reiter, das Adressfeld und der Suchknopf lassen sich nicht drücken. Ein gespeicherter Schlüssel wird ab jetzt zuerst genutzt, die Quellenkarte nennt nichts *in Benutzung*, solange die Suche wartet (auch bei der Tankstellensuche), und die Wahl einer Quelle lädt die Seite neu, damit der Hinweis sofort verschwindet. Schlägt eine Ladesäulensuche fehl, steht dort „Ladesäulen-Dienst“ statt „Tankstellen-Dienst“.
- Behoben: **Zwei Zeilen der Liste Los geht's, die im selben Moment geöffnet werden, bleiben beide weg** – zwei Klicks im selben Moment (oder ein Klick und der Besuch der Seite, zu der er führt) konnten sich gegenseitig die Markierung wegnehmen, sodass eine der Zeilen beim nächsten Besuch wiederkam.

## 0.7.23 Beta
- Neu: **Eine Quelle kann ihre Pakete in deiner Sprache anbieten** – der Eintrag eines Plugins oder einer Integration im Index einer Quelle kann Namen und Beschreibung je Sprache tragen (`l10n`), und die App zeigt ein angebotenes Paket in der Sprache der App. Die Liste der Standard-Quelle, die mit der App kommt, trägt schon die deutschen Texte, sie erscheinen also, bevor die Online-Liste geladen ist; eine Quelle ohne `l10n` zeigt, was sie immer gezeigt hat.
- Geändert: **Ein Paket hinzufügen ist ruhiger** – unter der Liste auf dem Reiter *Hinzufügen* von Integrationen und Plugins sind die zwei Knöpfe und die Hilfezeile weg; stattdessen steht ein Knopf *Paket hochladen* im Seitenkopf neben *Liste aktualisieren* (auf Handy und Tablet ein runder Knopf mit dem Symbol, das Wort ab 1100 px). Auf dem Reiter *Quellen* liegt die Kachel *Quelle hinzufügen* nicht mehr offen am Fuß: der Knopf *Quelle hinzufügen* im Seitenkopf öffnet ihr Formular.
- Geändert: **Ein Auto einspielen ist ein Fenster, und die Autowahl führt zu den Fahrzeugen** – auf der Seite *Fahrzeuge* ist *Backup einspielen* eine helle Aktion im Seitenkopf, links von *Fahrzeug hinzufügen* (auf Handy und Tablet ein rundes Upload-Symbol, das Wort ab 1100 px), und öffnet ein Fenster statt einer Karte, die aufklappt; die Passphrase wird dort nicht mehr gefragt – die nächste Seite fragt sie nur, wenn die Datei Geheimnisse enthält. Die Autowahl (ab zwei Autos) hat oben rechts einen hellen Knopf *Fahrzeuge verwalten*. Die Zeile unter dem Titel der Seite ist kürzer (*Deine Autos im Blick.*), damit sie auf dem Handy nicht mehr abgeschnitten wird.
- Geändert: **Überall dieselbe Seitenbreite** – einzelne Seiten, Home mit seinen zwei Spalten und Weiteres mit seiner Seite teilen jetzt eine größte Breite (1280 px; vorher 1000, 1240 und 1280). Man sieht es erst ab etwa 1000 px, auf einem Tablet quer oder einem Laptop, wo einzelne Seiten etwas breiter sind; ein Handy und ein Tablet hochkant sehen aus wie vorher. Der Hinweis eines alten Browsers folgt derselben Breite.
- Geändert: **Die Seite Sicherheit ist auf dem Tablet und im Web größer, und das Auto ist weicher** – hat das Auto keine Meldung zu listen, sind die Kachel der Türen und die ruhige Kachel der Meldungen EIN Paar: auf dem Handy untereinander, ab 700 px nebeneinander, jede mit ihrem Bild über ihren Worten in der Mitte und auf einem breiten Bildschirm alles eine Stufe größer. Das Auto von oben ist kürzer und hat weiche Ecken, ein wenig Schattierung, helle Frontlichter, Türgriffe, einen Bogen, wo eine offene Tür herausgeschwungen ist, und ein weiches Licht dahinter (grün, rot, sobald etwas offen ist).
- Geändert: **Kleinigkeiten** – beim Anpassen des Dashboards steht *Fertig* auch oben über den Widgets, nicht nur unten; die beiden Importe der Seite Fahrten (GPX und CSV) stehen in einer Reihe aus zwei gleich breiten Spalten, beide mit dem Pfeil eines Uploads, und die deutschen Worte sind kürzer (*GPX-Import*, *CSV-Import*).
- Behoben: **Der Name des Autos ist in der Web-App EINES Autos wieder da** – die Web-App auf dem Home-Bildschirm (aufgerufen über `/app/<Auto>`) versteckte die Zeile mit dem Namen des Autos unter dem Titel; sie wird wieder gezeigt, nur das Zeichen zum Wechseln des Autos bleibt dort verborgen.
- Behoben: **Auf der Coding-Seite und sechs weiteren fehlte neben dem Namen des Autos das Zeichen zum Wechseln** – ab zwei Autos gaben die Coding-Seite und die anderen Modulseiten, der Dashboard-Editor, die Kilometerstand-Liste und ihre Bestätigung, *Foto und Video* und beide Seiten *Panne & Unfall* den Namen des Autos von Hand an den Seitenkopf weiter und verloren so das Zeichen; jetzt nutzen sie den Seitenkopf jeder anderen Seite.

## 0.7.22 Beta
- Neu: **Der Fahrstil bekommt einen Namen und eine Note** – aus den aufgezeichneten Fahrten rechnet die App aus, WIE du fährst: eine Note von 0 bis 100 und einer von fünf Namen (*Gleiter*, *Souverän*, *Zügig*, *Dynamisch*, *Heißsporn*), zusammengesetzt aus fünf Teilen – Gas, Bremse, Kurven, Fluss und Tempo –, jeder mit eigenem Balken und einem kurzen Tipp für den schwächsten. Eine Kachel *Fahrstil* auf Home (die Detailstufe zeigt zusätzlich die fünf Balken und den Tipp) und ein Block ganz oben in der Auswertung der Fahrten (die Teile mit ihrer Bedeutung, die beste Fahrt, harte Bremsungen je 100 km und – wenn die ruhigen Fahrten deutlich weniger brauchen als die harten – wie viel weniger). Es braucht 3 Fahrten und 15 km mit aufgezeichneten Zeiten; bis dahin sagt die Seite, was fehlt, statt zu raten. Die vier Kacheln des Fahrstils einer Fahrt stehen auf dem Tablet und im Web wieder in Spalten (sie waren eine lange Spalte).
- Neu: **Ein Diesel bekommt gesagt, wenn er nur kurze Strecken fährt** – ein Dieselmotor, der nie ganz warm wird, leidet, darum schaut die App bei einem Auto, das Diesel verbrennt, auf die aufgezeichneten Fahrten der letzten 30 Tage: wie viele kurz waren (unter 10 km oder unter 15 Minuten), wie viele kurze hintereinander kamen und wann die letzte lange Fahrt war. Ein Fenster *Kurzstrecken* in der Auswertung der Fahrten, eine Kachel auf Home und – wenn du willst – EINE Nachricht pro Woche, nur im roten Zustand. Es ist ein Hinweis, nie eine Diagnose; es braucht 5 Fahrten im Zeitraum und wird bei einem Benziner, Benzin-Hybrid oder Elektroauto nicht gezeigt.
- Neu: **Ein Plugin kann einen Diagnose-Scan liefern, und die Seite Sicherheit zeigt ihn** – die App spricht weiterhin nie selbst mit einem Auto: ein Plugin, das die Steuergeräte liest, schickt EINEN Bericht je Scan (`POST /api/v1/vehicles/<id>/scan`) – die Steuergeräte, die geantwortet haben, ihre Fehlercodes mit Status, Häufigkeit und Freeze-Frame und einige Live-Werte dieses Moments. Die Seite Sicherheit zeigt den neuesten Scan als Kachel, die Codes jedes Steuergeräts als Karten, was seit dem Scan davor NEU, WEITER DA und WEG ist, und die älteren Scans zum Öffnen. Ein Plugin darf einen Knopf mit dem Befehl `scan` anbieten; die App lehnt ihn ab, solange das Auto meldet, dass die Zündung aus ist. Pro Auto bleiben die neuesten 60 Scans und reisen in der Sicherung des Autos mit.
- Geändert: **Die Seite Sicherheit zeigt nur, was das Auto selbst meldet** – ein Termin steht dort nicht mehr. Die Hauptuntersuchung und jedes andere Datum (auch ein überfälliges) laufen nur noch über die Termine, und der Punkt am Reiter Sicherheit und die Kachel Sicherheit auf Home leuchten nicht mehr für ein Datum. Es bleiben der Zustand von Türen, Fenstern und Schlössern, die Meldungen des Autos und die gespeicherten; ein Auto, das nichts meldet, zeigt die leere Karte.
- Neu: **Panne & Unfall ist eine Integration zum Nachinstallieren und Aktualisieren** – sie ist nicht mit der App vorinstalliert: Unter Integrationen → Hinzufügen bietet die Standard-Quelle sie an; einmal installiert (je Auto) bringt sie vier Reiter: die *Notfallkarte* (was ein Retter oder eine Werkstatt auf einen Blick braucht – die Notrufnummer der Region, das Auto, der medizinische Hinweis und die Kontakte – als Bildschirm, als PNG und als PDF zum Ausdrucken fürs Handschuhfach; sie sagt, was noch fehlt), die *Checkliste* (was bei Panne, Unfall, Brand zu tun ist – in Schritten zum Abhaken), *Kontakte* und *Protokolle* (ein Eintrag je Unfall, Panne, Schaden oder Diebstahl). Die Region (automatisch / Welt / Europa / Deutschland) bestimmt Nummern und Schritte; ein neues Land sind Daten im Paket, kein Code.
- Neu: **Ein Paket kann ein neueres Car Assistant verlangen, und ein neues Paket wird gemeldet** – `min_app` (in der `index.json` einer Quelle und in der `plugin.json`) nennt das älteste Car Assistant, auf dem ein Plugin oder eine Integration läuft; eine ältere Installation zeigt das Update nicht an, zählt es nicht und installiert das Paket nicht (der Knopf *Installieren* ist abgeblendet und sagt *Braucht Car Assistant 0.7.22 oder neuer.*). Und neben *System vX* und *Plugins: n Updates* nennt der Fuß der Seitenleiste jetzt Pakete, die eine Quelle zum ersten Mal anbietet (*Neu: 1 Paket*), bis du den Reiter *Hinzufügen* dieser Art öffnest; es zählt nur ein Paket, das dieses Car Assistant ausführen kann.
- Geändert: **Jedes weitere Auto durchläuft denselben Schritt wie das erste** – gleich nach dem Anlegen öffnet sich *Was willst du nutzen?*: die Funktionen (am Anfang alle an) und unten die Extras – alles, was deine Quellen anbieten, beim Öffnen des Schritts live aus dem Internet gelesen (die Seite sagt es), ein neues Paket steht also sofort da; was du einschaltest, wird frisch geladen und dem Auto hinzugefügt. Es gibt kein Überspringen und kein Zurück, aber links *Abbrechen*: Es nimmt das neue Auto mit allem wieder weg, als wäre es nie angelegt worden (nur solange das Auto noch in diesem Schritt ist – ein älteres wird nie angefasst).
- Behoben: **Leere Seiten und Listen sehen überall gleich aus** – der Reiter Km-Zähler, die Kilometerstände, die Stationssuche ohne Treffer, die Suche im Handbuch, die Protokolle und der Datenverkehr eines Add-ons, die Benachrichtigungen, der Terminkalender, ein Add-on ohne Einstellungen, die Listen der Plugins und Integrationen eines Autos, die Additiv-Auswahl des Plans, das Änderungsfenster eines Updates, die Kostenarten einer Rechnung und die Extras des Schritts für ein neues Auto zeigen jetzt die gemeinsame leere Karte: das Symbol und EIN zentrierter Satz (groß auf einer Seite, klein in einem Fenster) statt einer nackten grauen Zeile. Ein Test verweigert einen Satz außerhalb der Karte.
- Behoben: **Speichern ist überall der rote Knopf mit dem Wort** – der neue Eintrag der Fahrten und der Zähler, der Arbeiten, der Umbauten und der Ausrüstung (und ein Eintrag, der zum Bearbeiten geöffnet ist) hatte einen bloßen Pfeil oder einen leichten Knopf. Jetzt steht überall der rote Knopf *Speichern* mit dem Haken unten rechts, daneben *Abbrechen* (leicht) und bei einem vorhandenen Eintrag *Löschen*. Ein Test verweigert jeden Speichern-Knopf, der nicht der rote ist.
- Geändert: **Der Kopf einer Seite ist überall gleich aufgebaut** – auf einem breiten Bildschirm tragen die Knöpfe oben ihr Wort (ab 1100 px jede Aktion, auf dem Tablet die Haupt-Aktion, die rote; nur die (?) Hilfe bleibt rund), auf dem Handy bleiben sie runde Symbole; die Hauptaktion steht immer ganz hinten (bei den Dokumenten: Hilfe, *Neuer Ordner*, *Dateien hochladen*); unter dem Titel einer Seite, die zu keinem Auto gehört, steht EIN kurzer Satz, wofür sie da ist (eine persönliche Seite nennt die Person); die Seite Über hat kein Autor-Abzeichen mehr.
- Geändert: **Die Fahrzeugseite hat ihre Knöpfe auf einer Karte hinter jedem Auto** – *Backup-Download* und *Löschen* sind keine runden Scheiben mehr in der Ecke des Bildes: unter jedem Auto liegt eine zweite Karte in gleicher Breite, in der Farbe der Kontur, die wie eine Karte in der Hand unter der ersten hervorschaut; darauf stehen die hellen Knöpfe mit ihren Worten. **Ein Auto aus einem Backup einspielen** ist ein heller Knopf über die ganze Breite mit dem Pfeil eines Uploads; er öffnet darunter das Formular.
- Geändert: **Der Knopf Tag / Nacht der Karte zeigt, wohin er umschaltet** – die Sonne, solange die Karte dunkel ist, der Mond, solange sie hell ist (vorher stand dort immer ein Mond).
- Geändert: **Die App lädt leichter** – die Stylesheets gehen ohne ihre Kommentare hinaus (vorher etwa 97 KB gezippt, jetzt etwa 67 KB), eine Seite fragt eine Datei über einen Fingerabdruck an, der sich nicht mehr mit der Versionsnummer ändert (ein Update, das eine Datei nicht anfasst, lässt den Browser sie nicht neu laden), 138 Texte, die nichts anzeigte, und ein paar tote Funktionen sind weg. Ein erster Besuch lädt etwa 133 KB, der Start dauert 1,1 s und die App braucht 69 MB. Und einen Beleg oder ein Tacho-Foto zu lesen macht weniger Arbeit bei gleicher Antwort: eine Ansicht, die schon gelesen wurde, wird nicht noch einmal gelesen (in einem Vergleich mit 53 Fotos waren alle Antworten gleich, und Tesseract lief 6 % seltener).
- Geändert: **Home macht für abgeschaltete Funktionen weniger Arbeit** – die Kacheln einer abgeschalteten Funktion (Tanken, Fahrten, Werkstatt, Termine, die Wallbox) wurden nie gezeichnet, ihre Zahlen – die letzte Tankung, die Diagramme von Verbrauch und Preis, die letzte Fahrt, die Kilometer der Woche, die Arbeiten und die Termine – aber trotzdem erst berechnet. Jetzt wird dafür nichts mehr gelesen, und bei eingeschaltetem Tanken werden die Tankungen einmal statt zweimal gelesen. In einem Test mit einem Auto von 900 Tankungen und 2.500 Fahrten braucht Home ohne Tanken etwa ein Viertel weniger Zeit, mit allen wahlfreien Funktionen aus etwa ein Drittel weniger; die Seite selbst ist dieselbe.
- Geändert: **Das Attribut einer Entität ist im Home-Assistant-Plugin leichter zu finden** – ein GPS-Tracker führt Kilometerstand, Spannung und Zündung als Attribute EINER Entität, und das Feld *Attribut* erscheint erst, wenn eine Entität gewählt ist, man übersah es leicht. Jetzt sagt es die Seite gleich oben (*steht der Wert in einem ihrer Attribute ... wähle das Attribut unter der Entität*), eine vollständig eingetippte ID wird in der Liste angeboten, egal von welcher Art (ein Tracker ist kein Kilometerzähler), das Feld *Attribut* hat den Knopf des Entitätsfeldes und listet die Attribute, die die Entität hat, mit dem, was jedes gerade sagt, und eine Zeile, die den Zustand nicht lesen kann, sagt, wo man suchen kann (*Vielleicht steht der Wert in einem Attribut der Entität*). Eine Zahl eines Attributs, die außerhalb dessen liegt, was die Zeile annimmt, sagt, dass ein Attribut keine eigene Einheit hat (eine Strecke in Metern) und wo man sie wählt – in ganzen Zahlen statt 4,82e+07. Der Knopf mit der Lupe eines Feldes öffnet seine Liste jetzt beim ersten Klick (er machte sie gleich wieder zu).
- Geändert: **Ein wiederkehrender Termin sagt, was sich wiederholt** – die Auswahl der Einheit im Formular eines Termins heißt *Alle ... Tage / Wochen / Monate / Jahre* (sie hieß *Täglich / Wöchentlich / Monatlich / Jährlich* neben einem Feld *Alle*), und der Termin der Hauptuntersuchung, der aus dem Fahrzeugschein gelesen wird, wiederholt sich alle 2 Jahre ab dem Tag, an dem sie erledigt ist.
- Behoben: **Ein gelöschter Eintrag nimmt mit, was das Auto dafür gemessen hat** – wer einen Ladeeintrag löscht, löscht jetzt auch den Ladevorgang, den die App dafür bemerkt hat (samt Leistungskurve), und wer eine Fahrt löscht, auch die Positionen, aus denen sie gemacht wurde. Bisher blieben sie zurück: der Ladevorgang stand weiter bei den Ladevorgängen und zählte in deren Summen mit, und weil die Nummer eines gelöschten Eintrags wieder vergeben wird, konnte ein Rest sogar hinter einem NEUEN Eintrag landen. Was ältere Versionen so zurückgelassen haben, räumt dieses Update einmal weg. Ein wiederhergestelltes Auto behält außerdem jede Position bei ihrer eigenen Fahrt.
- Geändert: **Die Handbücher passen in beiden Sprachen wieder zusammen** – was in einer Sprache fehlte, steht jetzt in beiden: auf der deutschen App-Seite die Hinweise zum Betrieb der Developer-App neben dieser, zu Geheimnissen in einer Sicherung und zu großen Dateien in einer Sicherung; die beiden Anbieter-Seiten zeigen auf Deutsch dasselbe Beispiel wie auf Englisch; der Leitfaden sagt unter *Archivieren und löschen*, dass ein gelöschter Eintrag ganz weg ist. Ein angestecktes Auto heißt auf Deutsch überall *Angesteckt* (an vier Stellen stand *Eingesteckt*).

## 0.7.21 Beta
- Behoben: **Was gelöscht ist, bleibt gelöscht** – ein Eintrag, den eine ältere Version aus einem Papier gebucht hatte (das Papier blieb unsichtbar daneben), holte beim Löschen dieses Papier als *Zu buchen* zurück, sodass ein vermeintlich gelöschtes Papier wieder auf dem Reiter Fixkosten und in der Karte *Rechnungen* der Kostenübersicht auftauchte. Jetzt geht das Papier mit seinem Eintrag, seine Datei in den *Dateien* auch. Zwei weitere Hälften sind weg: Wird eine Fixkosten-Zeile gelöscht, geht auch der schon erledigte Termin vom Ende ihres Vertrags mit, und löschst du die Datei eines Papiers auf der Seite *Dateien*, geht das Papier mit – es bleibt nicht mehr ohne Datei auf dem Reiter Fixkosten stehen. Ein Papier, das du jetzt einliest, wird wie bisher weggeworfen, sobald du den Eintrag speicherst oder abbrichst.

## 0.7.20 Beta
- Geändert: **Ein Papier geht durch drei Schritte** – nachdem ein Dokument gelesen ist, zeigt *Schritt 1 von 3 - Was wurde ausgelesen?* alles, was das Lesen gefunden hat, zum Ansehen und ohne etwas zu tippen (Datum, Gesamtbetrag mit einem Haken, wenn Netto + MwSt = Gesamt stimmt, Netto und MwSt, Absender, Nummer, Kilometerstand und ein Band für das, was eine Police, ein Vertrag oder ein Tankbeleg zusätzlich hat); *Schritt 2 von 3 - In welche Kategorie soll es gespeichert werden?* bietet die einmaligen Kosten und jede Art Fixkosten (auch *Sonstiges*), die, auf die die Wörter zeigen, mit *Vorschlag* beschriftet; *Schritt 3 von 3* ist das gewohnte Formular dieser Kategorie mit ALLEN seinen Feldern – auch den leeren, wie beim Bearbeiten eines Eintrags –, ausgefüllt, soweit das Papier es sagte (Gelesenes gerahmt, ein geratener Betrag gelb): ein Leasing hat andere Felder als eine KFZ-Steuer, die Art ist gesperrt. In jedem Schritt steht *Abbrechen* links (es fragt nach, wirft das Papier dann weg und sagt es) und *Weiter* – im letzten Schritt *Speichern* – rechts; vor dem letzten Schritt wird nichts gespeichert. *Erneut einlesen*, *Öffnen*, *Löschen* und *Buchen als* sind weg.
- Neu: **Die Tankstellensuche sagt, was ihr noch fehlt** – hat das Land der Installation eine Preisquelle, die einen eigenen Key braucht (Deutschland: Tankerkönig; jede Quelle einer Datei mit `countries` und `key` genauso), und ist keiner gespeichert, sagt die Karte der Suche das in einem gelben Hinweis mit einem Link zum kostenlosen Key; die zwei Knöpfe werden nicht gezeigt (keiner ließe sich drücken) und das Feld für eine Adresse steht grau da; das Zahnrad öffnet den Platz dafür (oder dort OpenStreetMap wählen und sofort suchen). **Eine Adresse statt einer Position** – hat das Auto noch keine Position gemeldet und kann das Gerät seine nicht mitteilen (eine Adresse, die nicht sicher ist, ein Rahmen, der nicht fragen darf, eine Ablehnung), verschwinden die zwei Knöpfe und ein Feld mit eigenem Knopf (Enter oder die Lupe) nimmt eine Adresse; die Tankstellen darum stehen wie bei jeder Suche darunter, der gefundene Ort steht darüber. Der Text der Adresse geht an den Suchdienst der Karte (OpenStreetMap) nur, solange *Karteninfos anzeigen* an ist; sonst sagt die Karte das, mit einem Link zu den Online-Diensten, und nichts wird gesendet. Was die Suche nach dem Feld sagt (kein Ort zur Adresse, die Position konnte nicht gelesen werden), steht direkt darunter; jede andere Meldung steht über den Knöpfen.
- Neu: **Ein zu alter Browser sagt es** – oben auf jeder Seite ein Warn-Hinweis mit einem (?) zur Tabelle der Browser und einem kleinen Knopf *Verstanden*, der ihn in diesem Browser für immer schließt, wenn der Browser nicht kann, was die Seiten brauchen (Safari vor 16.2, Chrome vor 111, Firefox vor 121); ein aktueller Browser sieht ihn nie. Bisher zeigte ein alter Safari die Seiten kaputt und sagte nichts.
- Neu: **Systemvoraussetzungen** im Handbuch (Seite Installation), in der README und auf der Add-on-Seite: Supervisor 2024.01 oder neuer auf einem 64-Bit-System (die Objektform von `map` in der `config.yaml` gibt es erst im Supervisor 2024.01.0 – im Quelltext des Supervisors an den Tags 2023.12.0 und 2024.01.0 geprüft; jede andere Option der Datei ist älter als 2022.08) und die Browser: Safari / iOS 16.2, Chrome / Edge 111, Firefox 121 (teilweise ab Safari 15.4 und Chrome 105).
- Geändert: **Das Feld *Attribut* einer Home-Assistant-Zeile steht offen unter der Entität** – bisher steckte es in den eingeklappten *Optionen*, und wer Kilometerstand, Zündung oder Spannung als Attribute EINES Trackers hat, fand es nicht. Es erscheint, sobald eine Entität gewählt ist; Einheit, Faktor, Versatz und die Ja-Wörter bleiben eingeklappt.
- Geändert: **Die Gruppen der Home-Assistant-Einstellungen sagen, was das Auto hat** – ein Auto ohne Tank sieht *Reichweite* statt *Kraftstoff und Reichweite*, ein Auto, das nicht geladen wird, *Batterie* statt *Batterie und Laden* (ein Auto, dessen Energie noch nicht feststeht, behält die langen Namen).
- Geändert: **Das Fenster *Dokument hochladen* sagt es in zwei Zeilen** – der Hinweis war sechs Zeilen lang; jetzt steht nur, worauf es ankommt (das Dokument wird nur gelesen, auf diesem Server, und mit dem Speichern des Eintrags gelöscht), und das (?) zum Handbuch steht hinter dem Titel des Fensters. Der Knopf der Karte *Rechnungen* auf der Kosten-Übersicht heißt *Fixkosten öffnen*, denn dorthin führt er.

## 0.7.19 Beta
- Geändert: **Die Entwickler-App ist wieder da** – der App-Store bietet *Car Assistant Developer* wieder an (der neueste Stand des Zweigs *dev* zum Testen; sie läuft neben *Car Assistant* mit eigenen Daten).
- Neu: **Vertrag im Detail für ein Leasing, eine Finanzierung und eine Miete** – wie die Versicherung haben diese drei Arten von Fixkosten einen eigenen Block, *Vertrag im Detail*: den Anbieter (Leasinggeber, Bank, Vermieter), die Vertragsnummer, die inklusive Kilometer pro Jahr, den Preis je Mehrkilometer, die Anzahlung, die Schlussrate oder den Restwert und den Tag, an dem der Vertrag endet. Der Block zeigt sich nur bei diesen drei Arten; jede andere Art behält nichts davon.
- Neu: **Auch ein Leasing-, Finanzierungs- oder Mietvertrag wird gelesen** – *Dokument hochladen* bei den Fixkosten liest Rate, Laufzeit (das Ende wird aus dem Beginn gerechnet), Kilometer pro Jahr, den Preis eines Mehrkilometers, die Anzahlung und die Schlussrate oder den Restwert aus einem PDF, einem Bild oder einem Text und füllt das Formular des Vertrags. Gebucht wird erst, wenn du prüfst und speicherst.
- Neu: **Das Vertragsende ist ein Termin – mit Erinnerung 2 Monate und 1 Monat vorher** – eine Fixkost der Art Versicherung, Leasing, Finanzierung oder Miete hat den Schalter *An das Vertragsende erinnern* (standardmäßig an). Er legt *Vertragsende: …* (bei einer Versicherung *Letzter Tag zum Kündigen: …*, wenn ein Kündigungstermin steht) in die Termine und meldet sich 2 Monate vorher, 1 Monat vorher und am Tag selbst. Änderst du das Datum, zieht der Termin mit; löschst du die Kosten, geht ein offener Termin mit.
- Geändert: **Ein Dokument aus einem Fenster hochladen** – die Karte mit den zwei Knöpfen ist weg; *Dokument hochladen* (mit dem Hochladen-Symbol) oben rechts bei *Fixkosten* (neben dem (?) und dem Plus-Knopf) öffnet ein Fenster, das in wenigen Worten sagt, was geschieht (ein Foto oder PDF einer Rechnung, eines Kassenbons, eines Versicherungsscheins oder eines Leasingvertrags wird auf diesem Server gelesen, nichts verlässt dein System, die nötigen Angaben füllen ein Formular zum Prüfen aus, gebucht wird nichts von selbst) und bietet *Scannen* (die Kamera) oder *Hochladen* (eine Datei).
- Geändert: **Ein gescanntes Papier wird nur gelesen – nicht aufbewahrt** – *Dokument hochladen* bei den Fixkosten liest das Papier und füllt das Formular; mit dem Speichern des Eintrags wird das Papier samt Datei gelöscht. Ein Papier, das noch nicht gebucht ist, wartet oben im Reiter (und lässt sich dort löschen). Eine Liste aller Rechnungen gibt es nicht mehr. Willst du ein Papier behalten, lege es selbst unter *Dokumente* (die Seite *Dateien*) ab. Die früher gebuchten Rechnungen bleiben als die Dateien, die sie im Ordner *Dokumente* schon sind.
- Neu: **Ein Zurück-Pfeil, solange ein Eintrag offen ist** – tippst du einen Eintrag einer Liste an (die Kosten, das Servicebuch, die Tank- und Ladeeinträge, die Termine, die Teile, die Aufgaben der Wartung), zeigt die Kopfzeile einen Zurück-Pfeil, der ihn wieder schließt – auf dem Handy, dem Tablet und dem breiten Bildschirm. Der Pfeil führt auch von einem Papier, das noch gebucht werden will, zurück zu den *Fixkosten*.
- Geändert: **Die Kostenseite heißt jetzt *Kosten*** (vorher *Kostensicht*; auf Englisch heißt sie schon *Costs*) – in der Leiste, unter *Weiteres*, in der Einführung und im Handbuch (das (?) führt zum Kapitel *Kosten*).

## 0.7.18 Beta
- Behoben: **Installieren und Aktualisieren der App ist robuster** – die App wird auf deinem eigenen Gerät gebaut, und eine einzige verlorene Verbindung während des Baus endete in der Meldung *Die App konnte nicht installiert werden*. Der Bau holt nichts mehr von Docker Hub (eine Stelle weniger, an der es scheitern kann), versucht jeden Download (Systempakete, Python-Pakete) bis zu fünfmal mit wachsender Pause und installiert genau die Versionen **aller** Python-Pakete, mit denen die App getestet wurde – auch die, die andere Pakete mitbringen; vorher bekamen einige nur eine Untergrenze, sodass eine neue Installation neuere Versionen bekommen konnte als die, mit denen die Tests gelaufen waren.
- Geändert: **Die Entwickler-App ruht vorerst** – der App-Store bietet nur noch *Car Assistant* an. Eine Entwickler-App, die du schon installiert hast, bleibt mit ihren Daten installiert; sie bekommt nur keine Updates mehr, bis sie wieder eingeschaltet wird.
- Geändert: **Die Energie eines Autos braucht weniger Platz** – ist sie gewählt, zeigt die Karte nur noch, was das Auto hat: zwei kleine Spalten *Erste Energie* und *Zweite Energie* mit je einer Kachel (auf Tablet und Web nebeneinander, auf dem Handy untereinander) statt aller Kacheln; ein Auto, das noch nicht gewählt hat, behält die volle Auswahl.
- Behoben: **Die Zeilen von *Los geht's* auf der Startseite verschwinden endgültig** – der Link einer Zeile läuft jetzt über den Server, der sie als geöffnet merkt und dich weiterleitet (nicht mehr über ein Skript, das noch eine Anfrage loswerden musste, bevor die Seite verlassen wurde), und auch ein Besuch der Seite selbst (Leiste, *Weiteres*) nimmt die Zeile aus der Liste; eine Seite, die aus dem Speicher des Browsers zurückkommt, zeigt die Liste, wie sie jetzt ist.
- Behoben: **Ein Betrag in einem Formular hat immer zwei Nachkommastellen** – 88,80, nie 88,8; ebenso für Selbstbeteiligung, Kostenfelder und die Beträge der übrigen Formulare.
- Geändert: **Fixkosten und Rechnungen sind EIN Reiter** – *Fixkosten* (die Kosten haben jetzt zwei Reiter: Übersicht, Fixkosten). Der Upload (*Fotografieren* / *Hochladen*) steht oben auf der Seite, die noch zu buchenden Rechnungen direkt darunter, dann die Fixkosten, und *Alle Rechnungen (n)* führt zur vollen Liste. Wird eine Rechnung gebucht, steht das Formular ganz oben.
- Neu: **Eine Versicherung bei den Fixkosten hat die Angaben, die ein Wechsel braucht – und ein Versicherungsschein füllt sie aus** – Versicherer, Vertragsnummer, Umfang (Haftpflicht / + Teilkasko / + Vollkasko) mit Selbstbeteiligung, Schadenfreiheitsklasse, Fahrleistung pro Jahr, Tarif, Stellplatz nachts, Nutzung, Werkstattbindung, Rabattschutz, Ende der Laufzeit und Kündigungsfrist; die Karte nennt *Kündigen bis*. Die Felder erscheinen nur bei der Art *Versicherung*. Lädst du einen Versicherungsschein (oder einen Brief, der ihn ändert; bis zu 14 Seiten) hoch, findet Car Assistant den Beitrag EINER Zahlung, wie oft gezahlt wird, die Laufzeit und alles Genannte; die Rechnungsseite listet, was gelesen wurde; gebucht wird erst mit Speichern.
- Geändert: **Eine Kosten-Karte, die du bearbeitest, nimmt die ganze Zeile ein** – das Formular einer Fixkosten-Karte öffnete sich in der Hälfte der zweispaltigen Kartenliste und war zu eng gequetscht; jetzt geht die bearbeitete Karte über die ganze Zeile (Tablet und Web), die Felder stehen in mehreren Spalten. Außerdem: **Die festgelegte Energie eines Autos ist eine eingeklappte Karte** wie *Identifikation* (*Energie des Autos*, die Zeile nennt die Energie; zum Ansehen der zwei Kacheln aufklappen).
- Geändert: **Fixkosten hat EINEN kurzen Hinweis statt zwei** – *Beleg fotografieren oder hochladen – gebucht wird nichts von selbst.* Die Regeln eines Eintrags (erste Fälligkeit, wie oft, was bei einem neuen Betrag zu tun ist) stehen im Handbuch hinter dem (?).
- Geändert: **Eine Fixkosten-Karte zeigt nur Datum, Name, Art und Betrag – alles andere steht hinter *Details*** (eine Versicherung hat ein Dutzend Werte; auch Enddatum und Notizen sind dort). Neu: **Arten für jede Art, ein Auto zu haben** – *Leasing*, *Finanzierung*, *Miete / Auto-Abo*, *Wartungs- / Garantievertrag*, *Dienste (App, Ladekarte)* neben KFZ-Steuer, Versicherung, Parken, Maut, Mitgliedschaft und Sonstiges; eine Sonderzahlung oder Schlussrate ist ein Eintrag derselben Art mit Zahlung einmalig; eine Rechnung mit Leasing, Finanzierung oder Miete wird so erkannt (standardmäßig monatlich).
- Geändert: **Zwei Bibliotheken sind weiter** – FastAPI 0.165.2 und uvicorn 0.55.0 (beide vorher mit allen Tests ausprobiert; die übrigen Pakete bleiben bei den genauen Versionen, mit denen sie getestet wurden).

## 0.7.17 Beta
- Neu: **Die Energie eines Autos wird einmal gewählt und ist dann fest** – beim Anlegen eines Autos wählst du jetzt seine Energie (Benzin, Diesel, Autogas, Erdgas oder Elektro) und die zweite (oder *Keine*). Nichts ist vorgewählt, die zweite wartet auf die erste, und das Auto wird erst angelegt, wenn beides beantwortet ist. Danach bleiben die Kacheln in den Fahrzeugdaten stehen, etwas durchsichtig und mit einem Schloss, lassen sich aber nicht mehr ändern: Fast alles, was die App rechnet (Einheiten, Verbrauch, Kosten, die Seite Tanken oder Laden, die Warnstufen), folgt aus der Energie, und eine Änderung würde alte Einträge unter die falsche stellen. Ein **Auto von früher**, das nur den alten Standard *Benzin* ohne zweite Energie hat, muss einmal bestätigt werden: Home und die Fahrzeugdaten zeigen einen Hinweis, die Auswahl ist Pflicht, und nach dem Speichern ist sie fest. Ein (?) neben den Kacheln führt zum neuen Kapitel *Die Energie eines Autos ist festgelegt* im Handbuch.
- Neu: **Das Plugin für Home Assistant bietet nur an, was die Energie des Autos hat** – die *AdBlue*-Zeilen nur bei einem Diesel, den Ladestand der Batterie, das Laden und die ganze Gruppe *Wallbox* nur bei einem Auto, das geladen wird, den Tank, den Kraftstoff und das Öl nur bei einem Auto mit Tank. Eine Zeile, die du schon verbunden hast, bleibt immer, und ein Auto, dessen Energie noch nicht entschieden ist, zeigt alles.
- Neu: **Benutzerhandbuch: das Kapitel *Benachrichtigungen* ist neu geschrieben** – eine Tabelle sagt, was jede Meldung bedeutet, wann du sie hörst und was du dafür einstellen kannst; neue Teile erklären die allgemeinen Meldungen (eine neue Version eines Plugins oder einer Integration) und was du prüfst, wenn nichts ankommt (Test senden, ein erstes Konto, die Adresse der App, der Benachrichtigungsdienst von Home Assistant, die Schalter je Auto, die Tageszeit). Die Warnung, die bleibt (Tank wird knapp), kommt höchstens alle drei Tage erneut – jetzt auch im Handbuch gesagt.

## 0.7.16 Beta
- Neu: **Die Liste *Weiteres* zeigt, wo etwas offen ist** – der rote Punkt, den *Weiteres* in der Leiste hat, steht jetzt auch am Symbol der Zeile jeder Seite, hinter der etwas offen ist: eine fällige Aufgabe des Plans, ein Termin, eine Meldung des Autos. So siehst du, welche Seite es ist, ohne alle zu öffnen. Es ist derselbe Punkt wie in der Leiste, und er steht auch in der Seitenliste auf breiten Bildschirmen. Eine Seite in der Leiste behält ihren Punkt an ihrem eigenen Leistenpunkt, und eine ausgeschaltete Seite zeigt keinen. Screenreader hören hinter dem Namen der Zeile *braucht Aufmerksamkeit*.

## 0.7.15 Beta
- Neu: **Wartung: *Erledigt* schreibt jedes Mal die Zeile ins *Servicebuch*** – *Erledigt* steht oben im Fenster von *Bearbeiten* (der Kilometerstand und ein Knopf). Es setzt die Aufgabe auf jetzt erledigt, und eine Zeile mit dem Namen der Aufgabe, dem heutigen Datum und dem Kilometerstand kommt immer auch ins *Servicebuch*, damit, was erledigt wurde, im Buch steht (einen Schalter dafür gibt es nicht). Hat das *Servicebuch* für diese Aufgabe heute schon einen Eintrag (ein Besuch, den du zuerst eingetragen hast, ein doppelter Druck), ist dieser die Zeile, und es entsteht keine zweite. Die Karten des Plans stehen jetzt in der Reihenfolge des Rings darüber – überfällig zuerst, dann bald fällig, dann der Rest, Aufgaben ohne Erinnerung zuletzt – statt nach dem Alphabet, und die Restzeit steht einmal auf der Karte, in der Marke, nicht zweimal.
- Neu: **Benutzerhandbuch: das Kapitel „Werkstatt im Alltag“** – wie du die Werkstatt Tag für Tag sinnvoll nutzt, damit sich jede Serviceleistung nachvollziehen lässt: was jeder der vier Reiter beantwortet (was ist fällig, was wurde gemacht, was wurde gekauft, was wurde verändert), wie du den Plan einmal einrichtest, was du nach jeder Art von Arbeit tust (selbst gemacht, eine Werkstatt hat sie gemacht, Teile gekauft, ein Umbau, ein fester Termin), sieben Regeln, die alles vollständig halten, wie du keine Kosten doppelt zählst, was du regelmäßig ansiehst und wo du die Intervalle deines Autos findest (Serviceheft, Anzeige des Autos, Werkstatt – eine einzige kostenlose, vollständige Liste für alle Marken in allen Sprachen ist nicht bekannt). Mit den vier Werkstatt-Bildern.
- Fix: **Klarere Wörter in der Werkstatt** – der Reiter *Inspektionen* heißt jetzt *Wartung* (er hält die Aufgaben deines Plans, keine Inspektionen), der Reiter *Service* heißt jetzt *Servicebuch* (was gemacht wurde), eine Karte sagt *fällig am* / *fällig bei* statt *nächste am* / *nächste bei*, und der Knopf *Zurücksetzen* (er trägt eine Aufgabe als jetzt erledigt ein) heißt *Erledigt*. Das Dach behält seinen Namen, *Werkstatt*; die Inspektion als Art von Termin (HU / TÜV) und die Kostenart *Service* behalten ihre.

## 0.7.14 Beta
- Neu: **Meldungen zu Terminen und Wartung: du wählst, wie früh, jede Stufe kommt einmal, und zu welcher Uhrzeit** – unter *Einstellungen → Benutzer → Benachrichtigungen* hat jedes Auto (und *Weitere Autos*) eine neue Auswahl *Vor der Fälligkeit*: Die erste Meldung kommt *1 Tag*, *3 Tage*, *1 Woche*, *2 Wochen* oder *30 Tage vorher* (30 Tage ist das, was bisher als bevorstehend galt – es ändert sich also nichts, bis du wählst). Termine und Wartung werden dann in drei Stufen gemeldet, jede EINMAL für dieses Fälligkeitsdatum: vor der Fälligkeit, am Tag selbst und noch einmal, wenn es eine Woche überfällig ist – dann nichts mehr (bisher wurde, was offen blieb, alle drei Tage wieder gemeldet, ohne Ende). Was zum ersten Mal schon lange überfällig auftaucht, wird einmal gemeldet, nicht dreimal; ein verschobener Termin oder eine Wartung, die nach dem Erledigen wieder fällig wird, beginnt wieder mit der ersten Stufe. Wartung in Kilometern rechnet die App wie die Kachel Werkstatt mit dem Tempo des Autos in Tage um; ein wiederkehrender Termin hat die Stufen für jedes Datum, und ist sein nächstes Datum nie weiter weg als die gewählte Zeit (die Autowäsche jeden Samstag), entfällt die frühe Meldung. Eine neue Auswahl *Uhrzeit* (6:00 bis 22:00 Uhr, vorgegeben 8:00 Uhr) hält Termine und Wartung bis zu dieser Stunde zurück – bisher schaute die App alle sechs Stunden nach, gezählt ab ihrem Start, eine Meldung konnte also nachts kommen. Was gerade passiert (eine Fahrt endet, ein Tanken oder Laden wird erkannt, Tank oder Akku sind knapp), kommt weiterhin sofort; die übrigen Meldungen kommen zur nächsten vollen Stunde. Gleich nach dem Update wird jeder offene Termin und jede offene Wartung noch einmal gemeldet. Das Handbuch hat einen neuen Abschnitt *Wann du Bescheid bekommst*.

## 0.7.13 Beta
- Neu: **Wiederkehrende Termine** – unter dem Datum eines Termins bietet *Wiederholen* die Wahl *Nie*, *Täglich*, *Wöchentlich*, *Monatlich* oder *Jährlich*, dann *Alle n* (1 bis 99), ein freiwilliges *Bis* und den Schalter *Ab dem Tag zählen, an dem es erledigt ist* (zum Beispiel jeden Samstag die Autowäsche). Es ist eine Erinnerung und kein Kalender voller Daten: Nur der NÄCHSTE Termin ist ein eigener Termin, darum arbeiten Home, die Erinnerungen und die Liste wie bisher. Wenn du ihn als erledigt markierst (der Haken-Knopf der Zeile, der Schalter *Erledigt* im Formular oder ein Termin, der schon erledigt gespeichert wird), entsteht der nächste mit gleichem Titel, gleicher Art, gleichen Notizen und gleicher Regel. Der Rhythmus bleibt (jeden Samstag, auch wenn am Montag abgehakt wurde), und eine Reihe im Rückstand staut sich nicht. Monate und Jahre behalten den Tag, an dem die Reihe begann (der 31.: 28. Februar, 31. März wieder). Die Liste nennt die Regel unter dem Titel, der Kalender zeichnet die folgenden Termine blasser, die Kalender-Datei trägt eine Wiederholungsregel (`RRULE`), wo sie dasselbe sagt wie die App, und die Fahrzeug-Sicherung trägt die Regel.
- Neu: **Die Liste *Los geht's* auf Home ist eine Aufgabenliste** – eine Zeile verschwindet für immer, sobald du sie zum ersten Mal öffnest (es muss nichts gespeichert oder fertig gemacht werden), oder sobald ihr Schritt erledigt ist: der Kilometerstand, die erste Tankung, der erste Service-Eintrag, der erste Termin. Neue Zeilen: *Fahrzeugpass scannen oder vervollständigen*, *Termin anlegen – zum Beispiel TÜV / HU* (nur, solange die Seite *Termine* eingeschaltet ist), *Eigenes Plugin entwickeln – auch mit KI-Hilfe* und *Benutzerhandbuch lesen* (beide öffnen das Handbuch in einem neuen Fenster). *Auto verbinden* sagt jetzt *Plugin installieren*. Die Liste bleibt auf Home, solange ein Schritt übrig ist, und ist weg, wenn jeder Schritt geöffnet oder erledigt ist; über der Liste steht keine Erklärzeile mehr.
- Neu: **Alles Fällige hat EINEN Platz auf Home** – bisher stand ein Termin wie ein lange überfälliger Verbandskasten in der Kachel *Service*, wurde in der Kachel *Sicherheit*, im Chip *Zusatzarbeiten* und in der Liste der Autos mitgezählt. Jetzt zeigt die **Kachel Werkstatt** (früher *Service*) nur, was vom Plan ansteht, mit seinen Tagen oder Kilometern (Kilometer werden mit dem Tempo des Autos in Tage umgerechnet, damit beide in einer Reihenfolge stehen); die **Kachel Termine** zeigt nur Termine, höchstens drei (was in den nächsten Tagen kommt zuerst, was erst kurz überfällig ist danach, was länger als 30 Tage überfällig ist zuletzt, als eine Zeile *n überfällig*); die **Kachel Sicherheit** und die Seite Sicherheit führen von den Terminen nur die Hauptuntersuchung (HU / TÜV). Die Liste über alles heißt jetzt *Alles Fällige*, und jede Zeile führt zu der Seite, auf der die Sache zu Hause ist. Die Seite *Zusatzarbeiten* heißt jetzt *Inspektionen*, und die Werkstatt öffnet sich auf ihr.
- Neu: **Wie viel eine Kachel sagt: die Einstellung *Umfang der Angaben*** – der Stift der Kacheln *Sicherheit*, *Werkstatt*, *Termine* und *Alles Fällige* bietet *Standard* (wie bisher), *Einfach* (das Wichtigste) oder *Ausführlich* (mehr Zeilen: zum Beispiel jede offene Tür und jedes offene Fenster, die ersten sechs Aufgaben des Plans, bis zu sechs Termine). Sie wirkt sofort und wird je Auto gespeichert.
- Neu: **Die Einstellungsseite eines Plugins ist ruhiger** – EIN Fenster *Token* statt zweier Karten, EINE Zeile Information auf der Karte *Protokoll*, drei Zeilen für jede Datei fürs Auto (der Titel mit seinen Marken, eine Zeile Fakten, der Knopf unten rechts) und die Statuszeilen in EINER Liste (zwei Spalten, wo Platz ist, ihre Hilfe eingeklappt). Für Plugin-Autoren: Die `when` eines Knopfs oder Downloads kennt `not`, `in`, `not_in` und `has` wie `show_if` (ein älteres Car Assistant verwirft so einen Knopf), und ein Download darf ein `icon` tragen.
- Fix: **eine Neuinstallation oder ein Neubau der App konnte in einer App enden, die jede Seite mit einem Fehler beantwortete** – FastAPI braucht ein Paket namens OpenTelemetry, nennt dafür aber nur eine Untergrenze; eine neue Version davon (1.46.0, am 4. Dezember 2026 erschienen) hat eine Funktion verändert, die FastAPI aufruft, und jede Anfrage schlug fehl. Das Paket ist jetzt auf die Version festgelegt, mit der die App erprobt wurde, und die Telemetrie von FastAPI (die diese App nie nutzt) ist abgeschaltet – eine Änderung an diesem Paket kann so keine Anfrage mehr erreichen.

## 0.7.12 Beta
- Neu: **Fahrten sagen, welches Plugin sie aufgezeichnet hat – und in welcher Version** – die Zeile *Quelle* einer aufgezeichneten Fahrt lautet jetzt „Von Beispiel-Plugin 8.1 aus der Position des Autos aufgezeichnet“ (vorher: „von einem Plugin“). Das Plugin ist das Paket, dessen Token die Positionen geliefert hat; die Version ist die installierte (was ein *Aktualisieren* ändert) oder die, die ein Programm im neuen, freiwilligen Header `X-Plugin-Version` angibt (ein falscher Header wird ignoriert, nie ein Fehler). Nach einem Update tragen die Fahrten der nächsten Strecken die neue Version; früher aufgezeichnete Fahrten sagen weiter „von einem Plugin“.
- Neu: **Ein Handbuch für Plugin-Autoren und ihre KI-Assistenten** – die neue Seite *Plugin mit KI-Assistent* (ein Auftrag zum Kopieren, die Regeln für Fahrten und Zündung, eine Tabelle der üblichen Fehler, wie man prüft, was ein Assistent geschrieben hat), die neue Seite *Plugin teilen* (eine Quelle auf GitHub, Updates, eine private Quelle, was Leute von einem Autor erwarten, wie man um einen Platz in der Standardquelle bittet) und ein Verzeichnis für Assistenten unter `/llms.txt` auf der Webseite. Die Seite zur Plugin-API sagt jetzt genau, wie aus Positionen eine Fahrt wird und wie die Zündung gelesen wird: die echte Zündung (der Schlüssel), nie die Motordrehzahl, ein Start-Stopp-Motor oder eine Verbindung, die abbricht – eine flackernde Zündung zerschneidet eine Fahrt in mehrere.
- Neu: **Das Benutzerhandbuch ist Seite für Seite geschrieben, in einfachen Worten** – jedes Kapitel handelt von EINER Seite (nichts über Reifen im Kapitel über Tanken, denn viele schalten andere Seiten ab), mit kurzen Aufzählungen und nummerierten Schritten, und es sagt nicht mehr, wo eine Seite liegt (jeder kann Seiten in die Leiste oder auf Home holen). Die Seite *Sicherheit* hat ein (?) und einen eigenen Abschnitt; die neue Seite *Auto anbinden* zeigt die vier Wege, ein Auto anzubinden, woran man sieht, dass es läuft, und was zu tun ist, wenn nicht; die Seite zum Home-Assistant-Plugin hat ein Rezept für Traccar und andere GPS-Tracker, deren Werte Attribute einer einzigen Tracker-Entität sind.
- Fix: **weniger Erklärtext auf den Seiten, mehr (?) zum Handbuch – und das (?) steht überall am rechten Ende seiner Zeile** – wo das Handbuch eine Sache erklärt, behält die Seite eine kurze Zeile (oder keine), und ein kleines (?) öffnet die genaue Stelle im Handbuch (Anmelden, Passkeys, Benachrichtigungen, die Karten von System, Rechnungen, Codierung, der Fahrzeugschein-Scan, Archivieren und Löschen und mehr). Das (?) einer Überschrift, eines Hinweises, einer kleinen Beschriftung und einer Info-Kachel steht am rechten Ende seiner Zeile, in der Mitte seiner Höhe, und ist nie ein Wort des Textes. Die Einführung beim ersten Start bleibt, wie sie war.
- Fix: **das Feld *Altes Passwort* versperrt den Weg nicht mehr, wenn du das Passwort vergessen hast** und im Home-Assistant-Panel sitzt – dort darf es leer bleiben (ein angegebenes Passwort muss weiter stimmen); eine kurze Zeile sagt es, und die Zeile zur Sperre eines Benutzers sagt jetzt, was die Sperre wirklich tut.

## 0.7.11 Beta
- Fix: **Fahrten: die Hinfahrt einer kurzen Besorgung geht nicht mehr verloren** – (1) eine Zündungs-Entität, die erst ein paar Minuten nach Fahrtbeginn „an“ sagt (eine Cloud), ließ die App die Positionen der Hinfahrt verwerfen, solange sie noch „aus“ las: Der Rückweg stand im Fahrtenbuch, der Hinweg nicht. Ein Auto, das deutlich fährt, während die Entität noch „aus“ sagt, behält jetzt sechs Minuten lang, was es getan hat; schaltet die Entität doch noch auf „an“, war das der Anfang der Fahrt (bleibt sie aus, wie bei einem Handy im Bus, wird wie bisher nichts behalten). (2) Ein Tracker, der beim Losfahren nichts sagt und erst an der Tankstelle zum ersten Mal meldet (mehr als 3 km von dem Ort, an dem das Auto stand, nach Stunden Ruhe), wurde für einen Sprung gehalten und weggeworfen; diese erste Meldung wird jetzt gemerkt und ist der Hinweg, wenn das Auto von genau diesem Ort aus innerhalb einer Stunde weiterfährt (eine einzelne ferne Meldung ist weiter keine Fahrt). (3) Nach einem Neustart der App ist der letzte gespeicherte Punkt der Strecke wieder bekannt, ein Auto, das vor dem Neustart angekommen war, gilt also weiter als angekommen.
- Fix: **der Diagnose-Bericht sagt, was er mit einer Position getan hat** – der Teil Fahrten hat eine Zeile *track: ...*, wenn eine Position besonders behandelt wurde (*rare*: weit weg nach langer Stille, *parked*: sie bewegt sich, während die Zündungs-Entität „aus“ sagt, *late ignition*, *far start*), je Art einmal in zehn Minuten.

## 0.7.10 Beta
- Neu: **Diagnose-Bericht** (Einstellungen > System > Diagnose) – wenn etwas nicht klappt, sagt ein Bericht, was die App getan hat, ganz ohne private Daten. Die App kann in einer eigenen Datei (nie in der Datenbank der Autos, höchstens 48 Stunden) notieren, was hinein und heraus geht: die Seiten und Aufrufe mit ihrer Zeit, langsame oder gescheiterte Arbeit auf der Datenbank, Warnungen des Protokolls und der Plugins, warum aus einem Lauf von Positionen eine Fahrt wurde oder nicht, die Schritte eines Updates und jede Anfrage an eine Quelle oder an Home Assistant. Ein Bericht der letzten 15 Minuten bis 48 Stunden kann zuerst auf einer Seite gelesen und als Textdatei heruntergeladen werden. Er ist anonym: keine Position, Autos heißen car1, car2 ..., keine Namen, Kennzeichen, Adressen, Schlüssel oder Entitäten, und Zeiten werden von jetzt zurückgezählt. Im Release aus, bis du ihn einschaltest; das Developer-Add-on hat ihn an. Er kostet fast nichts (eine Seite etwa 0,07 ms mehr).
- Fix: **Fahrten aus einem Tracker: ein Halt von einer Viertelstunde teilt eine Fahrt in zwei, und ein Rückweg über 3 km bleibt erhalten** – ein Handy, das in einen Laden mitgenommen wird, meldet weiter, und Hinweg, Zeit im Laden und Rückweg waren EINE Fahrt. Meldungen, die eine Viertelstunde lang von einem Ort kommen, sind jetzt ein Halt: Der Hinweg ist eine Fahrt, das Herumstehen steckt in keiner Fahrt, der Rückweg ist eine eigene Fahrt (ein Halt unter einer Viertelstunde bleibt Teil der Fahrt). Ein Tracker, der nur alle paar Minuten meldet, verliert keinen Rückweg über 3 km mehr: Die erste Meldung nach einem Halt gilt bis 20 km als Anfang der Fahrt, wenn das Auto dort angekommen war und die Stille unter einer Stunde blieb.
- Fix: **Home-Assistant-Plugin: kein falsches „Diese Entität gibt es nicht“, während Home Assistant startet** – nach einem Neustart von Home Assistant (oder dem Hochfahren des Rechners) sind seine Helfer eine Weile nicht da; das Protokoll sagte dann, eine Entität gebe es nicht, was nicht stimmte. Solange Home Assistant meldet, dass es noch startet, wird so ein Messwert beim nächsten wieder angesehen. Eine fehlgeschlagene Anfrage an Home Assistant oder den Supervisor schreibt wenige Worte (Verbindung verweigert, Zeitüberschreitung, Name unbekannt, HTTP 503) statt der ganzen Kette der Bibliothek, damit sich die wiederholten Zeilen einer Störung zu einer falten.
- Fix: **die Liste „Weiteres“ markiert, wohin eine Seite gehört** – die Diagnose-Seite lässt Einstellungen markiert, die Fehlersuche-Seite eines Autos lässt Plugins markiert, die Seite zum Hinzufügen eines Autos lässt Fahrzeuge markiert (vorher war auf diesen Seiten nichts markiert).
- Fix: **das (?) einer Seite ist der erste Knopf der Kopfzeile** – die Aktionen einer Seite (Hochladen, Neuer Ordner, Hinzufügen ...) behalten den rechten Rand, das ruhige (?) steht davor.

## 0.7.9 Beta
- Fix: **der Rückweg nach einem Halt geht in den Fahrten nicht mehr verloren** – eine kurze Teilstrecke, für die der Tracker nur Start und Ankunft meldete, ist jetzt eine Fahrt (vorher waren drei Positionen nötig), und eine Fahrt, die die Zündung früh abgeschlossen hat, wartet auf die folgenden Positionen, statt als „zu kurz“ weggeworfen zu werden; nur ein Hüpfer unter 300 m oder eine einzelne Position fällt weg, und erst nach zehn ruhigen Minuten.
- Fix: **das Update-Fenster hält die Datenbank nicht mehr fest, während ein Paket ankommt** – alles andere der App (die Messwerte der Plugins, die Abfrage des Balkens selbst) konnte darauf warten; und über dem Balken läuft ein Licht, solange ein Update arbeitet, auch in einem Schritt ohne Zahl (prüfen, speichern, neu starten).
- Fix: **ein kleines (?) am rechten Ende der Kopfzeile öffnet die Stelle im Handbuch zu dieser Seite** – in einem neuen Fenster und in der Sprache der App; dasselbe (?) steht hinter Überschriften der Einstellungen (Sicherung, Adresse von außen, Web-App, Benachrichtigungen, MCP-Zugriff, Quellen). Das Handbuch hat kurze neue Abschnitte zu Kostensicht, Werkstatt, Terminen, Reifen und Kilometerstand.
- Fix: **die Kostensicht bietet bessere Zeiträume** – 1 / 3 / 7 / 14 / 30 / 60 / 90 Tage, 1 / 2 / 4 / 8 / 12 / 26 / 52 Wochen und 1 / 3 / 6 / 12 / 24 / 36 / 60 Monate, mit der Einheit im Feld; beim Wechsel zwischen Tagen, Wochen und Monaten bleibt etwa dieselbe Spanne, und die Seite öffnet mit dem kürzesten der Zeiträume 3, 6 und 12 Monate, der alle deine Einträge enthält.
- Fix: **Reifensätze: eine klarere Bearbeiten-Seite** – ein Satz, der nicht montiert ist, hat einen Button über die ganze Breite, *Die Reifen wurden montiert*; *Leeren* (fragt vorher nach) und *Speichern* stehen unten rechts; die alten Kästchen *Löschen* und *Montiert* gibt es nicht mehr.

## 0.7.8 Beta
- Fix: **vor einem Update, das die Datenbank ändert, wird eine Sicherheitskopie angelegt** – die App macht zuerst eine ganze Kopie (die zwei neuesten bleiben; bei fast vollem Speicher wird sie mit einem Hinweis im Log übersprungen und stoppt das Update nie); die neueste Kopie lässt sich unter Einstellungen -> System -> Backup herunterladen.
- Fix: **Seiten öffnen schneller** – die Kilometerstand-Seite liest nur die neuesten Stände, die Fahrten-Seite lädt nicht mehr jeden Punkt einer langen Fahrt, und die Seiten öffnen weniger Datenbankverbindungen.
- Fix: **die Karten „Tankstellen in der Nähe“ und „Ladesäulen in der Nähe“ heißen jetzt „Tankstellen“ und „Ladesäulen“**, damit die Sort-Tabs (Entfernung / Leistung / Preis) in jeder Variante oben rechts sitzen – Symbol und Wort auf breiten Bildschirmen, nur das Symbol auf dem Handy.

## 0.7.7 Beta
- Fix: **ein großes Bild des Autos wird verkleinert, bevor es gesendet wird** – ein Bild von 15 MB oder mehr braucht beim Hochladen nicht mehr Minuten: der Browser verkleinert es zuerst auf 1920 px an der längsten Seite (ein PNG bleibt ein PNG, Transparenz bleibt erhalten), und der Server tut dasselbe, wenn der Browser es nicht konnte; ein PNG bis 40 MB wird jetzt angenommen (vorher: 10 MB).
- Fix: **Fotos von Belegen, Kilometerständen und Fahrzeugscheinen werden vor dem Lesen verkleinert** – ein Bild über 12 MB wurde vom Server abgelehnt, weil die Verkleinerung im Browser nie lief; jetzt läuft sie, und der Text wird so gut gelesen wie vorher.

## 0.7.6 Beta
- Fix: **das Zeichen zum Wechseln des Autos ist auf jeder Seite wieder da** – im Browser, in Home Assistant und in einer installierten App für alle Autos; nur die App für ein Auto (gestartet bei `/app/<Auto>`) blendet es aus. Die Auto-Karte unter Weiteres bricht *Fahrzeugpass* nicht mehr in zwei Zeilen um.
- Neu: **Coding – Log eines Diagnoseprogramms importieren** – lege einen Scan oder ein Änderungsprotokoll in ein Fenster; Car Assistant erkennt selbst, was es ist, zeigt, was es gefunden hat, und schreibt es – Steuergeräte, Untergeräte, Auslesungen und Verlauf – erst nach einer Prüfung in einem Lauf (ganz oder gar nicht). Ein Log, das es noch nicht kennt, kommt mit einer vorbereiteten Notiz für das Projekt. Mehr an jedem Steuergerät: Seriennummer, Datensatz, Betriebsnummer, Gelesen am; neue Seiten *Untergeräte* und *Auslesungen* (Paket *Coding* 7, angeboten von der Standard-Quelle).
- Verbesserung: **aufgeräumtere Formulare auf den Seiten der Integrationen** – Felder lassen sich gruppieren (`group`, `group_icon` in der `plugin.json`); jede Gruppe ist ein kleines Fenster, nie mehr als zwei Spalten breit (auf einem kleinen Handy eine). Die Suchfelder auf den Coding-Seiten sind weg.

## 0.7.5 Beta
- Fix: **die Listen auf dem Dashboard (Fahrzeugmeldungen, fällige Arbeiten) auf dem Handy** – ein Status-Chip neben einer Zeile quetscht ihren Text nicht mehr zusammen, sodass Wörter auseinanderbrachen; in einer schmalen Kachel rutscht der Chip unter den Text. Titel von Widgets trennen an Silben statt mitten im Wort.
- Fix: **die Geräte der Benachrichtigungen** (Einstellungen → Benutzer) – die Liste nennt, wessen Gerät es ist (*iPhone Anna*): ein Browser kennt den Namen seines Geräts nicht, deshalb steht der Name der Person dabei.

## 0.7.4 Beta
- Fix: **Dateien auf einem schmalen Handy-Bildschirm** – die Knöpfe der Kopfzeile bleiben in einer Zeile (ein Ordner wird auf die Seite gezogen; der zusätzliche Knopf zum Auswählen ist weg).
- Verbesserung: **Uploads sind robuster** – mehrere Dateien auf einmal, auch mit gleichem Namen, kommen alle an (die zweite heißt dann *Name (2)*); eine Datei, die nach dem Empfang abgelehnt wird, oder ein abgebrochener Upload hinterlässt nichts.
- Verbesserung: **schnellere Bilderlisten** – die kleinen Bilder der Dateien entstehen aus einem Bruchteil des Fotos und bleiben im Browser; ein Bild, das sich nicht lesen lässt, wird nicht immer wieder versucht.
- Verbesserung: **Sicherungen mit vielen Dateien** werden Stück für Stück auf der Platte gebaut und von dort gesendet, die App bleibt also schlank, während eine große Sicherung entsteht oder eingespielt wird; eine Systemsicherung, die ein Einspielen nicht mehr lesen könnte, wird mit einem Hinweis abgelehnt.
- Verbesserung: **flüssigere Seiten** – Sicherung einspielen, ein Handbuch importieren, die Quellen lesen, nach einem Update suchen, die Testnachricht, ein Knopf eines Plugins und die Home-Assistant-Knöpfe halten die anderen Seiten nicht mehr auf, solange sie arbeiten; Stile, Skripte, Designs und Schriften bleiben im Browser, bis sie sich ändern, und schon gepackte Downloads werden nicht noch einmal gepackt.

## 0.7.3 Beta
- **Dateien: ein Ordner für alles deines Autos.** Papiere, Fotos, Texte, die Logs eines Diagnosegeräts: leg alles in eigene Ordner, vom Computer oder vom Handy, und öffne es gleich in der App. Die alte Seite Dokumente ist darin aufgegangen.
- Neu: **Dateien** – ein Reiter des Eintrags *Dokumente*, neben dem Handbuch. Jede Art von Datei in Ordnern, die du selbst anlegst: hochladen (auch mehrere auf einmal, auch ganze Ordner, die du auf die Seite ziehst), umbenennen, verschieben (auch per Ziehen), löschen, eine Datei oder einen Ordner herunterladen oder Zeilen anhaken und als **Zip** laden (es entsteht beim Senden, auch Gigabytes gehen). Immer nach Name sortiert, Ordner zuerst. Dateien gehören zum Auto: alle, die das Auto öffnen dürfen, sehen dieselben Dateien.
- Neu: **eine Datei öffnet sich in der App** – Bilder (auch die HEIC-Fotos eines iPhones, wo der Browser sie zeigen kann), PDF, einfacher Text (Logs und CSV-Dateien, auch in der Windows-Codepage von Diagnosegeräten), Video und Ton, mit eigenem **Herunterladen**-Knopf, *In neuem Tab öffnen* und Pfeilen zur nächsten Datei. Niemand wird aus der App geschickt. Eine Datei wird nie ausgeführt: eine Webseite oder jede andere Art ist immer nur ein Download.
- Neu: **Hochladen mit dem Handy ist leicht** – der Upload-Knopf bietet die Fotomediathek, *Foto aufnehmen* und die Dateien-App an; ein **Kamera-Knopf** nimmt ein Foto auf und legt es im geöffneten Ordner ab, benannt mit Tag und Uhrzeit.
- Änderung: **die Seite Dokumente gibt es nicht mehr – ihre Dateien sind beim Update in den Ordner *Documents* der Dateien gewandert** (ein Papier mit eigenem Titel behält ihn als Namen seiner Datei). Die Rechnungen bleiben eine eigene Funktion (*Kosten -> Rechnungen*), ihre Dateien liegen ebenfalls im Ordner *Documents*. Daten und Notizen der übrigen Papiere bleiben in der Datenbank, werden aber nicht mehr angezeigt. Der Schalter und der Platz in der Leiste der alten Seite werden übernommen.
- Änderung: **die Sicherung eines Autos nimmt die Dateien mit** (neues Sicherungsformat 3; ältere Sicherungen lassen sich weiter einspielen, ihre Papiere kommen als Dateien des Ordners *Documents* zurück), und ein Schalter *Dateien mitnehmen* lässt sie für eine kleine Sicherung weg. Eine Wiederherstellung einer Sicherung ohne Dateien rührt die vorhandenen Dateien nie an.
- Fix: **in Integrationen, Reiter Navigation, endet der Schalter einer Seite, die ein Plugin zeigt, nicht mehr auf einer Fehlerseite** - er fragte nach einem Plugin ohne Nummer; jetzt schaltet er das Plugin wie die Plugins-Seite.
- Nur zum Spaß: irgendwo in der App steckt ein typisches Grand-Theft-Auto-Design – wie ein Easter Egg :)

## 0.7.2 Beta
- **Die alte Home-Assistant-Karte macht dem Plugin Platz, anklickbare Fenster leuchten auf, kräftigere Farben, ein Logo in den Farben deines Designs.** Die Karte mit vier Entitäten im Reiter Auto ist weg – das Home-Assistant-Plugin übernimmt das –, und was du eingetragen hattest, zieht mit um. Keiner deiner Einträge wird verändert.
- Entfernt: **die Karte *Home-Assistant-Entitäten* im Reiter Auto (Kilometerstand, Tankstand, Reichweite, Position).** Das Plugin *Home Assistant* macht dasselbe – und mehr – mit Live-Verbindung: für das Auto installieren (*Plugins → Hinzufügen*) und dort dieselben vier Entitäten wählen; es ist dieselbe Liste von Feldern, fast derselbe Bildschirm. **Nichts geht verloren:** beim Update bekommt ein Auto, das das Plugin schon hat, seine alten Entitäten als Zuordnungen des Plugins (was das Plugin schon hat, bleibt); jedes andere Auto zeigt einmal im Reiter Auto einen Hinweis mit den alten Entitäten, damit du sie im Plugin einträgst (*Verstanden* nimmt den Hinweis weg). Die alten Werte werden in der Datenbank gelöscht. Messwerte der alten Karte lassen sich jetzt bearbeiten.
- Änderung: **Neu lesen (System, Karte der Sensoren) lässt jedes Home-Assistant-Plugin seine Entitäten jetzt neu lesen** – das Plugin liest ständig von selbst; der Knopf fordert nur sofort eine Messung an.
- Neu: **anklickbare Fenster leuchten unter dem Mauszeiger auf** – ein Aussehen für jede Karte, jeden Eintrag, jede Fahrt und jedes Widget: heller im dunklen Design, im hellen etwas grauer mit sichtbarer Kontur.
- Änderung: **die Farbwahl des Designs besteht aus den Farben des Regenbogens** – kräftig, in einer Reihe so breit wie der Helligkeitsbalken, und jeder Teil der Auswahl steht auf denselben Linien und in denselben Abständen (das Grau ist weg).
- Änderung: **das animierte Logo der Über-Seite und der Anmeldung übernimmt die Farben des Designs** (die dunkle Kachel und die bewegten Linien bleiben; Rahmen und Linien nehmen die Farbe des Designs und ihren Partner), und der Rahmen des Logos in der Seitenleiste hat dieselben Farben wie das App-Symbol.
- Fix: **das Home-Bildschirm-Symbol des iPhones hat einen Rahmen in einer Stärke rundherum** – es wird als volles Quadrat gezeichnet, die Ecken schneidet das Handy, der Rahmen verschwindet in den Rundungen nicht mehr. (Das Symbol dafür neu auf den Home-Bildschirm legen.)
- Änderung: **die Weiteres-Liste hat keine kleinen grauen Hinweistexte mehr und ist etwas schmaler** – die Seite bekommt den Platz.
- Fix: **die Web-App-Karte bietet die Home-Assistant-Panel-Adresse nicht mehr an** – ein Home-Bildschirm-Symbol daraus öffnet Home Assistant selbst, nicht die App (0.7.1 zeigte sie, als ginge es). Eine Home-Bildschirm-App je Auto braucht eine eigene Adresse.
- Fix: **das Umschalten des Designs in den Einstellungen geht wieder live und ruhig:** *Wie das System* folgt dem Design, das wirklich gezeigt wird, dasselbe Design blitzt nicht auf, und eine Seite, auf die du danach wechselst, behält die alten Farben nicht.

## 0.7.1 Beta
- **Plug-in-Hybride und Autos mit zwei Energien, eine ruhigere Lade-Seite, eine sicherere Adresse von außen.** Ein Plug-in-Hybrid (oder ein Range Extender, oder Benzin plus Gas) hat auf der Tanken-Seite für jede Energie einen Reiter, ein drittes Demo-Auto zeigt es, die Lade-Seite ist eine Suche, eine Zahlenkarte und eine Liste, eine gespeicherte Adresse von Home Assistant selbst nimmt die App aus den Einstellungen heraus, und die Fenster der Alltagsseiten stehen gleichmäßig auseinander. Keiner deiner Einträge wird verändert.
- Neu: **Autos mit zwei Energien.** In den Fahrzeugdaten (und in der Einführung beim ersten Start) wählst du die erste Energie und dann eine *zweite Energie*; die zweite Zeile bietet nur an, was die erste zulässt – Benzin oder Diesel plus Gas oder plus Strom (ein Plug-in-Hybrid), Gas plus Benzin, ein Elektroauto plus Benzin (ein Range Extender). *Hybrid* ist keine erste Energie mehr (ein früher als *Hybrid* eingetragenes Auto behält es). Ein neues Auto fragt nur das Nötigste; alles andere trägst du im Fahrzeugpass ein. (Im Forum gefragt: Ein Plug-in-Hybrid konnte nicht beides erfassen.)
- Neu: **die Tanken-Seite eines solchen Autos hat für jede Energie einen Reiter** – *Tanken* und *Laden* (die Seite heißt dann *Tanken & Laden*): eigene Liste, eigene Zahlen, ein eigenes Formular mit den Worten und der Einheit der Energie (kWh oder Liter), eine eigene Suche (Tankstellen, oder Ladepunkte mit den Steckern des Autos) und die Wallbox auf dem Reiter Laden; eine Tankung oder Ladung, die das Auto von selbst bemerkt hat, landet auf dem Reiter ihrer Energie. Speichern, Löschen und die Suche lassen den Reiter offen. Ein Auto mit einer Energie hat die Seite wie bisher.
- Neu: **die zweite Energie hat eigene Signale und Kosten.** Home zeigt sie als Balken unter der ersten (der Akku eines Plug-in-Hybrids mit der Reichweite allein mit dem Akku; bei einem Range Extender ist der Akku die große Zahl), jede Energie wird aus ihrem eigenen Wert gelesen, die Fahrzeugdaten haben Warnstufen für jede, die Benachrichtigungen eine Meldung für jede; die Kostensicht hat *Strom* als eigene Kategorie; eine Fahrt zeigt beide Verbräuche (Liter und kWh je 100 km); Home Assistant bekommt *Elektrische Reichweite* und *Elektrischer Verbrauch*.
- Plugin-API (nur Ergänzungen, `two-energies` in `features` prüfen): die Felder `electric_range_km` und `consumption_kwh_100km`, `consumption_kwh_100km` in `trip-summary`, `energy` (`fuel` / `electric`) in `refuel`; bei einem Auto mit zwei Energien sind `fuel_level_pct` / `fuel_amount` der Kraftstofftank, `battery_pct` der Akku.
- Neu: **ein drittes Demo-Auto, ein Plug-in-Hybrid.** *Fahrzeug hinzufügen → Nur mal umsehen?* bietet drei Kacheln: *Verbrenner*, *Elektro*, *Hybrid*. Der Hybrid kommt mit der App (keine Verbindung nötig): Benzintank und Akku, die beiden Reiter, eine Geschichte aus Tankungen und Ladungen, Fahrten mit beiden Verbräuchen; der Szenario-Spieler fährt zuerst mit dem Akku und lässt dann den Motor übernehmen. Die Demo-Autos verknüpfen jede Ladung mit ihrem Eintrag.
- Neu: **ein Foto vom Kilometerstand für ein neues Auto.** Das Feld *Kilometerstand* des Formulars, das ein Auto hinzufügt (und von Schritt 3 der Einführung), hat die Kamera im Feld, wie das Dashboard; das Foto wird auf dem Server gelesen und nie gespeichert. Nur wo der Server eine Texterkennung hat.
- Änderung: **die Lade-Seite.** Die Suche steht zuerst (*Ladesäulen in der Nähe*), dann EINE Zahlenkarte über ALLE Ladungen (Ladevorgänge, Energie, Kosten, Preis, Spitzenleistung, Verlust, Zeit, Verbrauch, Kosten je 100 km – wie die Karte der Tankungen) und EINE Liste: Eine Ladung, die das Auto gesehen hat, zeigt Zeit, Stände und Leistung in ihrer Karte. Die Einträge der Tank- und Ladelisten zeigen ihre Einzelheiten als kleine Chips; die Sortierung der Suche hat zu jedem Symbol ein Wort; die beiden Reiter des Suchorts sehen wie die hellen Knöpfe aus, bis einer gewählt ist.
- Neu: **die Karte der Web-App sagt, wie man die App allein über Home Assistant erreicht** – die Adresse des Panels zum Kopieren und für den Home-Bildschirm, und was ein eigener Link braucht. Eine neue Seite, *Die App auf dem Handy und von außen*, geht jeden Weg Schritt für Schritt durch (Panel, eigene Domain mit Proxy, FRITZ!Box, Tunnel, VPN).
- Änderung: **die Adresse von Home Assistant selbst ist keine Adresse der App.** Sie lässt sich nicht mehr als Adresse für den Zugriff von außen speichern (das Feld heißt *Eigene Adresse der App*), und eine, die früher gespeichert wurde, nimmt die App heraus, wenn eine Seite über das Home-Assistant-Panel kommt und sie genau die Adresse ist, mit der das Panel geöffnet wurde (Host und Port), oder eine von Home Assistant Cloud (`*.nabu.casa`); *Einstellungen → System* sagt es dir einmal. Ein Web-App-Link auf einer solchen Adresse führte zu Home Assistant (*App … does not exist*), nicht zur App.
- Änderung: **ein Abstand zwischen den Fenstern jeder Seite und eine Regel für Überschriften.** Jedes Fenster steht jetzt 14 px vom nächsten – die Karten eines Stapels und eines Rasters (Zeilen und Spalten), die Hinweiskachel, die Reiterleiste, die Seite Tanken / Laden, die Kostensicht, die Upload-Karte der Rechnungen, die Quellen und die Anbindungen der Plugins (vorher gab es 8, 10, 14, 16 und 20 px) – und Fenster in Fenstern folgen ihm auch (die Unterfenster einer Karte, das Feld für einen neuen Eintrag, das Bearbeiten-Formular einer Karte, die Karten der Ausstattung, die Kacheln einer Reifenkarte und der Seite Über). Eine Überschrift (*Heute*, *Gestern*, *Fahrzeug*, die Gruppen der Weiteres-Liste) hat das Doppelte darüber (28 px) und die Hälfte darunter (7 px), über jeder gleich, so ist immer klar, zu welchen Fenstern sie gehört. Das ganze Design hat dafür EINEN Wert, er lässt sich später an einer Stelle ändern; nur die Widgets des Dashboards behalten ihren eigenen Abstand. Jede Zelle der Zahlen ist eine Bezeichnung und ein Wert, die Zeilen sind also gleichmäßig.
- Änderung: **Sensoren in Home Assistant: aus vier bloßen Symbolen wurden vier klare Zeilen.** *Prüfen und warten* ist eine Aufklappliste mit *Home Assistant prüfen*, *Neu senden*, *Neu einlesen* und *Sensoren neu aufbauen*: jede Zeile sagt, was sie tut, und hat ihren eigenen Knopf mit einem Wort (der gefährliche in Rot), statt vier Symbolen und einer Liste, was sie bedeuten, weit darüber.
- Änderung: **Über: was installiert ist, ist EIN Fenster** (ein Unterfenster je Auto – mit Kopfband wie in den Einstellungen – und eins für die Dienste der App, oben ein (i) statt des Labels). **Sicherheit: das Bild des Autos und seine Worte sind ein Paar in der Mitte der Kachel**, was offen ist und der Zustand der Zentralverriegelung in einer Reihe Chips unter den Worten.
- Fix: **jede Seite zeigt die Nummer, die die App wirklich hat.** Die Über-Seite, die System-Einstellungen, die Seitenleiste und der Fuß der Plugin-Seiten sagten die Version der Quelle (0.7.0) – auch im Developer-Add-on; beide Add-ons geben der App jetzt ihre eigene Version.
- Fix: **auf dem iPhone (die Web-App auf dem Home-Bildschirm) hatte das Dashboard eine Lücke von etwa 100 pt zwischen der Reichweite und den Kacheln darunter** – die Statusleiste wurde doppelt gezählt.
- Änderung: **jeder Knopf sieht auf jeder Fläche gleich aus** – die runden Knöpfe im Seitenkopf waren dunkler als die Knöpfe in einer Karte, die Reiter einer Leiste heller; ein nicht gewählter Reiter bekommt unter der Maus einen leichten Ton; das Symbol der Einstellungen sind zwei Zahnräder; die Energie-Kacheln des Fahrzeugformulars stehen als Reihe aus zwei und Reihe aus drei.
- Neu: **die Pakete, die mit der App kommen, haben Changelogs** – Coding, das Home-Assistant-Plugin und der Demo-Connector, auf Deutsch und Englisch –, das Update-Fenster eines Pakets sagt also, was neu ist.
- Fix: **das Beenden der App beendet auch die Dienste ihrer Plugins** – sie blieben als Prozesse zurück, wenn die App mit einem Signal beendet wurde.
- Fix: **Weiteres → Fahrzeuge: Löschen, Archivieren oder Reaktivieren eines Autos lässt dich auf der Liste** – es sprang jedes Mal auf Start; jetzt machst du gleich mit dem nächsten Auto weiter.
- Fix: **ein Widget der Startseite, das nur eine Spalte breit ist, zerlegt seine Liste nicht mehr in einzelne Buchstaben** – die Spalten der Listen der Meldungen und der fälligen Arbeiten richten sich nach der Breite der Kachel, nicht nach der des Bildschirms (zu sehen im Vollbild der Web-Ansicht).

## 0.7.0 Beta
- **Ein Aufräumen der Alltagsseiten.** Ein Knopf *Route starten* öffnet die Navi-App, die du wählst, die persönlichen Einstellungen sind ein Fenster, Elektroautos tragen ihre Stecker im Pass, Termine kommen in deinen Kalender, und viele auf dem Handy abgeschnittene Texte sind behoben. Keiner deiner Einträge wird angefasst (eine kleine Migration: zwei Stecker-Felder).
- Neu: **Termine einzeln in deinem Kalender.** Ein kleiner Kalender-Knopf an jedem Termin gibt eine `.ics`-Datei mit allem, was die App darüber weiß – das Auto mit Kennzeichen, die Art, der Tag (ein Termin, der nur einen Monat nennt, ist der letzte Tag davon, und der Text sagt es), ob er erledigt ist, deine Notizen und, mit gespeicherter externer Adresse, ein Link zurück – und zwei Erinnerungen (14 Tage und einen Tag vorher, um 9:00). Apple Kalender, Google Kalender, Outlook und Co. bieten an, ihn hinzuzufügen; fügst du ihn nach einer Änderung noch einmal hinzu, wird der Eintrag aktualisiert (dieselbe Identität; die Developer-App hat eine eigene, die beiden überschreiben einander nie). Den Knopf gibt es nur, solange *Termine* an ist.
- Neu (optional, standardmäßig aus): **ein Kalender zum Abonnieren** (*Einstellungen → System → Kalender zum Abonnieren*, Administratoren): die offenen Termine aller Autos – oder eines Autos – als EIN Kalender, den Apple Kalender, Google Kalender oder Outlook abonnieren und von allein aktuell halten. Eine geheime Adresse (versiegelt gehalten, in einer Sicherung nur mit Passphrase; *Neue Adresse* beendet die alte, Ausschalten beendet sie für immer), die über die unter *Extern von HA erreichbar* gespeicherte Adresse geht, ohne Anmeldung; sie antwortet nur, solange es einen Benutzer gibt und *Termine* an ist, und ein Auto, das die Funktion ausgeschaltet hat, steht nicht darin.
- Fix: **die Dateien mit allen Terminen eines Autos oder aller Autos ließen bei einem Auto, das Termine ausgeschaltet hatte, nichts weg** – so ein Auto bleibt jetzt draußen (es war ein Weg zu den Terminen einer ausgeschalteten Funktion). Jeder Eintrag hat jetzt einen Endtag (ein ganztägiger Eintrag endet am Tag danach), sagt, welche Art Termin es ist, und behält in jeder Datei seine Identität.
- Änderung: **Integrationen & Module folgt dem Design der ersten Schritte.** Die Liste der Funktionen ist die Zeilenliste, die du aus der Einführung kennst – ein Symbol-Chip, der Name (eine Kernfunktion mit ihrem Badge), eine kleine Zeile darunter, wofür sie da ist, der Schalter am rechten Ende – statt eines Symbols an jeder Zeile; die Integrationen darunter klappen als Boxen auf, und die Autos sind eine Liste wie die von *Weiteres*.
- Fix: **Texte, die auf dem Handy abgeschnitten waren.** Die Titel der halben Kacheln auf der Startseite (*KILOMETER…*) – auf dem Handy haben sie keinen Pfeil mehr, die Kachel ist der Link; der zweite Termin in der Termine-Kachel (sein Name war auf einen Buchstaben gequetscht: er hat jetzt eine eigene Zeile); die Auswahlen der Region-Karte und der Navigation (*Automatisch*), die Kategorie einer Fahrt und die Art eines Zählers oder Termins (ein Feldpaar mit einer Auswahl steht auf dem Handy untereinander, eine Auswahl mit langen Worten hat eine eigene Zeile); ein Seitentitel nimmt bis zu drei Zeilen, bevor er in Punkten endet (*Fahrzeug hinzufügen*); die Zeilen der Kostenliste und die kleinen Zeilen der Auswertung brechen um.
- Änderung: *TÜV / HU* ist die kurze Bezeichnung der Hauptuntersuchung (die lange passte auf einem kleinen Handy nicht in die Auswahl); die Auswahl der Uhr sagt *Automatisch* (die Uhr darunter zeigt das Ergebnis).
- Änderung: **EINE Seite für die Integrationen eines Autos.** Die Seite *Integrationen & Module* – ein Schalter für ALLE Autos auf einmal und die Einstellungen von Integrationen, die auch *Einstellungen → System* zeigt – gibt es nicht mehr; ihre Adresse führt auf die Seite des Autos, das gerade in Gebrauch ist, und der Weg zurück von einer ausgeschalteten Funktion führt auf die Seite DIESES Autos. Was für alle Autos ausgeschaltet war, ist jetzt in jedem Auto ausgeschaltet (was man sieht, ändert sich nicht; ein später angelegtes Auto beginnt mit allem an, wie jedes Auto der Einführung). Der Kalender zum Abonnieren gibt es, solange mindestens ein Auto *Termine* an hat.
- Änderung: **eine Meldungskarte schreibt ihren Satz aus** – kein Info-Symbol an jeder Kopie der Karte (*Tanken erkannt*, die Rechnungen zum Buchen): der eine Satz steht als einfacher Text unter dem Titel.
- Änderung: **die Kilometerstand-Kachel** hat kein zweites Wort *Kilometerstand* über dem Zählwerk (ihr Kopf sagt es), und die Zahl des Zählwerks wächst mit einer breiten Kachel (klein oder breit unter *Dashboard anpassen*).
- Fix: **eine Zahl oder ein Wort wird nie mitten durchgebrochen** – der Tageszähler der Termine-Kachel stand in einer schmalen Kachel als 1 über 4, *gefunden* als *gefunde / n* in einer Status-Kachel; der Seitenkopf setzt drei runde Aktionen unter den Titel, wo der Titel neben ihnen nicht passt.
- Änderung: **schneller und sicherer im Hintergrund.** Eine Seite öffnet ein Drittel weniger Datenbankverbindungen (die gemerkten Einstellungen werden nur verworfen, wenn etwas geschrieben wurde); die Prüfung der Kilometerstände auf einen, der nicht passt, ist ein Durchlauf für einen Verlauf in Ordnung und schnell für einen kaputten (die schwerste Seite des Messlaufs: 146 → 104 ms); jede Migration läuft in EINER Transaktion, eine, die auf halbem Weg scheitert, lässt die Datenbank genau, wie sie war.
- Fix: **auf einem iPhone stand der Haken im grünen Ring der Sicherheit-Seite unten am Ring** (und das kleine Symbol in der Mitte des Plan-Rings war gestreckt): eine Regel für das Bild des Rings traf auch das Symbol darin, und Safari dehnte es auf die Höhe des Rings – Chrome nicht, deshalb sah es kein Test. Die Regel meint jetzt nur den Ring; ein Test hält jede solche Regel so.
- Fix: **kleine Handys (360 und 375 px).** Ein Seitenkopf mit drei runden Knöpfen (das Handbuch, die Karte) bleibt in einer Zeile – die Knöpfe sind dort 36 px; die Energie-Auswahl von *Fahrzeug hinzufügen* zeigt *Automatisch* ganz; die Überschrift *Ausgaben* des Berichts schreibt ihre Zahl als Teil ihres Textes, damit die Zahl umbricht und nicht das Wort.
- Fix: **die Preise von E-Control (Österreich) wurden nie angezeigt.** Die österreichische Preisquelle lieferte Preise, die App hielt sie aber für eine Quelle OHNE Preise (sie wird je Kraftstoff gefragt: ein Preisfeld statt eines Feldes je Kraftstoff), deshalb zeigte die Liste nur Tankstellen - kein Preis, kein Offen-Zeichen, keine Reihenfolge nach Preis. Jetzt ist sie eine Preisquelle: Preisspalte, Offen-Zeichen, die günstigste markiert. (Hat E-Control für deinen Kraftstoff bei einer Tankstelle keinen Preis, steht ein Strich.)
- Fix: **eine Liste von Tankstellen ohne Preise (OpenStreetMap) sah kaputt aus** - der Name war in eine schmale Spalte gequetscht (*Turmöl / Quick*, *Wien-…*) neben einer großen leeren Fläche. Der Name hat jetzt die ganze Zeile.
- Änderung: **die Ladesäulensuche sieht aus wie die Tankstellensuche.** Eine kompakte Zeile (Leistung links wie der Preis, Name, Adresse, dann die Stecker und die kleinen Marken frei / Gebühr / außer Betrieb in EINER Zeile), die schnellste Ladesäule, die nicht außer Betrieb ist, grün markiert wie die günstigste Tankstelle, und die beiden Filter (Leistung, Stecker) passen auf ein Handy - *Alle* statt *Jede Leistung* / *Jeder Stecker*, nichts am Kartenrand abgeschnitten.
- Änderung: **Name und Slogan der Marke (Über-Seite, Seitenleiste, Anmeldung) stehen so eng beieinander wie im Original-Logo** - der Abstand war etwa zweieinhalb Mal so groß (die Über-Seite hatte versteckt 6 px extra).
- Neu: **der Knopf *Route starten* überall, wo die App auf einen Ort zeigt** (die Zeilen der Tank- und Ladesuche, die Positionskarte des Autos, die Karte). Ein heller Knopf, überall derselbe; er öffnet die Navigations-App dessen, der gerade schaut. Die ganze Zeile einer Station ist wie bisher sein Ziel, aber jetzt sieht man den Knopf. Die drei festen Links der Positionskarte (Waze, Google, Apple) sind weg, und die Tankstellen-Zeilen öffnen nicht mehr OpenStreetMap.
- Neu: **deine Navigations-App in den persönlichen Einstellungen** (*Einstellungen → Benutzer → Persönliche Einstellungen → Route starten mit*, alle 12 Dienste der Liste; bis du wählst: Google Maps; *Wie das System* folgt *Einstellungen → System → Navigation*, das für alle bleibt, die nichts gewählt haben). Ohne Anmeldung ist es eine Einstellung für das ganze System, wie die Listengröße.
- Änderung: **die persönlichen Einstellungen sind EIN Fenster** - *Persönliche Einstellungen* enthält Start-Auto, Design, sanften Tipp, Listengröße und Navigations-App (es waren drei Fenster: *Startseite bestimmen*, *Aussehen & Bedienung*, *Listen*). Kürzere Seite, dieselben Einstellungen.
- Neu: **die Stecker eines Elektroautos stehen in seinem Fahrzeugpass** (*Energie*: AC-Stecker Typ 2 / Typ 1 / NACS, Schnelllade-Stecker CCS / CHAdeMO / NACS). Die Ladesuche zeigt nur die Säulen, die einen davon haben - die Reihe der Stecker-Filter ist weg; eine Zeile sagt, welche Stecker benutzt werden und wo man sie ändert (ohne Eintrag zeigt die Suche jeden Stecker und sagt, wo man ihn einträgt).
- Fix: **der Inhalt rutschte um ein paar Pixel nach oben, wenn man durch die Auto-Tabs der Benachrichtigungen blätterte** (Einstellungen → Benutzer). Die erste Zeile jedes Tabs beginnt jetzt in derselben Höhe.
- Änderung: **der Fahrzeugpass fragt nur nach der Energie, die ein Auto hat** (*Energie*): Ein Elektroauto hat keinen Tank in Litern (stattdessen Akkukapazität und Stecker), ein Benzin-, Diesel- oder Gasauto keine Akkukapazität und keine Stecker, ein Hybrid Tank und Akku. Die Felder folgen sofort dem gewählten Kraftstoff.
- Änderung: **die Sortier-Symbole der Tankstellen-Suche** sind Geld (günstigste zuerst) und ein Lineal (nächste zuerst), nicht eine Zapfsäule und eine Markierung.

## 0.6.1 Beta
- Fix: **Die Km-Zähler bleiben sichtbar, wenn ein Auto sie an und die Fahrten aus hatte.** Eine ältere Version gab den Zählern einen eigenen Schalter, und wer sie für das Steuerjahr nutzte, aber nie das Fahrtenbuch, hatte die Zähler an und die Fahrten aus. Gelesen als „die Zähler folgen den Fahrten“, wären ihre Einträge auf keiner Seite mehr gewesen (nichts ging verloren, es war nur versteckt). Wie bei der Werkstatt ist das Paar jetzt an, solange eines der beiden an war: so ein Auto zeigt die Fahrten, mit den Zählern als Reiter.
- Fix: **Beim Löschen eines Autos oder einer Person bleibt nichts zurück.** Die Einstellungen eines gelöschten Autos (die Schalter seiner Funktionen, seine Reihenfolge der Seiten, sein Dashboard), die versiegelten Token eines Logins, den niemand mehr benutzte, und die Benachrichtigungszeilen einer gelöschten Person blieben in der Datenbank – und ein neues Auto, das die Nummer eines gelöschten bekam, kam mit den Schaltern des alten. Jetzt geht alles mit; eine kleine Migration (74) nimmt weg, was ältere Versionen liegen ließen – nur Zeilen, die auf ein Auto oder eine Person zeigen, die es nicht gibt – und löscht zwei Tabellen, die nichts benutzte und die leer waren.
- Fix: **Die Developer-App und die veröffentlichte App nehmen einander die Entitäten nicht mehr aus Home Assistant.** Beide zählten ihre Autos 1, 2, … unter denselben MQTT-Namen und entfernten, was die andere dort hingelegt hatte. Die Developer-App hat jetzt eigene Namen (`carassistant_dev…`, ihre Geräte heißen „… (Developer)“); die veröffentlichte App behält genau die Namen, die sie immer hatte.
- Fix: **Kein Link führt mehr auf eine Funktion, die ein Auto ausgeschaltet hat.** Kacheln der Startseite, die ersten Schritte, der Fahrzeug-Wechsler, die Liste der Kilometerstände und die Kostenliste führten auf eine Seite, die es nicht gab (ein 404). Die Kilometerstand-Kachel öffnet die Liste der Stände.
- Fix: **Die Kachel der Seite Sicherheit folgt den Türen, solange die Seite offen ist:** Sie blieb grün bei „Tür vorne links offen“ – die Seite übernahm Worte und Bild, aber nicht die Farbe. Dasselbe gilt für jeden Chip und jede Karte, die ihren Zustand wechselt.
- Änderung: **Reifen.** Was JETZT montiert ist, übersieht man nicht: ein Band „Aktuell montiert · seit …“ in seiner Karte, die Karte grün umrahmt und ein Zeichen hinter dem Namen seiner Saison im Reiter. Die Einheit steht zwischen Vorne und Hinten, eine Saison mit Drücken, aber ohne Satz hat dieselbe Karte wie ein Satz (der farbige Rand, das große Symbol), und ein Etikett ohne Größe hat keine leere Kopfzeile.
- Änderung: **Kalender der Termine.** Ein Tag leuchtet unter dem Zeiger auf, und ein Termin, den du öffnest, setzt den Kalender auf seinen Tag (auf seinen Monat, wenn er nur den Monat nennt).
- Änderung: **Überall derselbe Abstand.** Unter dem Seitenkopf und unter jeder Reiterleiste ist der Raum der des Designs (die Reifen und die Zusatzarbeiten hatten eigene Werte), und ein leerer Zustand ist so breit wie seine Seite. Der Hinweis bei den Umbauten ist weg (der Name sagt es); die Fußnote der Zusatzarbeiten sagt, was die Seite wirklich tut, und erscheint nur, wo es Arbeiten gibt. Eine Erklärung hängt auf jeder Seite neben ihrem Symbol – die ersten Schritte auf der Startseite, *Buchen als* bei einer Rechnung, die Einführung, der Hinweis unter der Navigation bei *Integrationen*, die Region-Karte, das leere Handbuch, die Seite *Über* – und keine Textzeile läuft unter das Symbol vor ihr, auf Handy, Tablet und Web.
- Änderung: der Schalter einer Arbeit heißt **„Erinnerungen aktivieren“** (Ja / Nein) – in 0.6.0 hieß er *Erinnerungen einschalten*, davor *Keine Erinnerungen*.
- Änderung: **die eigene Markierung `stage` von Home Assistant:** die veröffentlichte App sagt `stable` (die Beta bleibt unsere Bezeichnung in Version und Beschreibung), die Developer-App sagt `experimental`, damit Home Assistant bei ihr seinen Experimental-Hinweis zeigt.
- Änderung: **die Liste der Kilometerstände lädt drei Monate auf einmal** (vorher sechs): die erste Seite eines Autos mit Hunderten Ständen im Monat ist etwa ein Drittel kleiner und schneller; der nächste Block lädt weiter beim Scrollen.

## 0.6.0 Beta
**Ein größeres Update als sonst – und manches ist umgezogen.** Bitte gib ihm ein paar Minuten: Seiten, die du unter mehreren Namen kanntest, wohnen jetzt zusammen, die Einführung beim ersten Start ist neu, und fast jede Seite hat dieselben Abstände, Symbole und Karten bekommen. Das Umlernen tut uns leid. Warum wir es gemacht haben: Bei der Auswahl der Funktionen brauchte die eine Seite die andere – Service, Zusatzarbeiten, Teile und Umbauten ergeben ohne einander wenig Sinn –, deshalb sind sie jetzt EIN Thema, die **Werkstatt**, mit einem Titel, einem Link und einem Schalter (alles oder nichts); genauso gehören die Auswertung, die Kilometerzähler und die Kilometerstände zu den **Fahrten**. Keiner deiner Einträge wird angefasst (vier kleine Migrationen; getestet mit erfundenen Daten, die 0.5.48 selbst angelegt hat, auch einer großen Datenbank, und mit ihren Sicherungen) – es ändert sich, wo du die Dinge findest, und eine selbst gemachte Reihenfolge der Leiste oder von Weiteres wird einmal zurückgesetzt. Wenn dir etwas im Weg ist, sag es uns bitte.

- Änderung: **die Werkstatt ist ein Thema.** Service, Zusatzarbeiten, Teile und Umbauten sind vier Reiter unter EINEM Titel (*Werkstatt*, der Werkzeugkasten als Symbol), EINEM Link (der Leisten-Eintrag oder eine Zeile unter Weiteres) und EINEM Schalter – in der Einführung, unter *Integrationen* und im Navigations-Editor: alles oder nichts. Hattest du bisher nur einige der vier ausgeblendet, sind nach dem Update wieder alle vier da (sie gelten als an, solange eine davon an war); schalte die Werkstatt unter *Integrationen* aus, wenn du sie nicht brauchst. Die Dokumente (das Handbuch und die Papiere) sind genauso ein Schalter.
- Änderung: **die Fahrten sind eine Seite mit Reitern:** *Fahrten*, *Auswertung*, *Km-Zähler* und *Kilometerstände* – eine Gruppe nach der anderen, nichts weggeklappt; die letzten 30 Tage sind ein schlanker Balken, die Suche eine Lupe im Kopf. Die Kilometerstände sind aus dem Fahrzeugpass ausgezogen und stehen bei den Fahrten (ein Auto mit ausgeschalteten Fahrten behält dafür eine eigene Seite). Ein Stand und eine Fahrt sagen, woher sie kommen (von Hand, Plugin, GPX- oder CSV-Import); die alten Adressen (`/e/counters`, `/odometer`, ...) führen weiter zum richtigen Reiter.
- Änderung: **eine Standard-Reihenfolge der Seiten, überall:** die Leiste hat Fahrten, Sicherheit, Karte und Tanken (Laden bei einem Elektroauto); Weiteres listet die Werkstatt, Reifen, Termine, Kostensicht und die Dokumente – gleich in der Einführung, unter *Integrationen*, in der Leiste und unter Weiteres, mit denselben Namen. **Eine Reihenfolge der Leiste oder von Weiteres, die du selbst gemacht hast, wird durch dieses Update einmal zurückgesetzt** (danach ist sie wieder frei änderbar und bleibt, wie du sie lässt).
- Änderung: **die Seite Sicherheit, neu gebaut:** das Auto von oben ist die Liste der Türen und Fenster (offene rot, der Rest ruhig); *Fahrzeugmeldungen* und *Wartung & Termine* sind Karten wie auf den anderen Seiten, eine Liste ohne Eintrag ist eine ruhige Kachel mit grünem Ring, und die beiden Dashboard-Widgets führen hierher. Tage und Minuten sind überall ausgeschrieben („in 25 Tagen“, „vor 5 Minuten“), eine Entfernung folgt der Sprache (1.234 km).
- Neu: **Fahrzeugmeldungen haben einen Verlauf,** wie der Fehlerspeicher eines Diagnosegeräts: seit wann eine Meldung da ist, wie oft sie wiedergekommen ist, bei welchem Kilometerstand, und ihr Status – *Dauerhaft*, *Sporadisch*, *Ausstehend* oder *Gespeichert* (wieder weg; die neuesten zehn werden gezeigt); ein Fehlercode (`P0420`) steht in Großbuchstaben. **Plugin-API (optional):** `warnings` darf je Code ein Objekt tragen – Text, Status, Häufigkeit, erste Zeit, Kilometerstand, Priorität – in `features` als `warning-details` angekündigt; der einfache Text geht unverändert weiter.
- Neu: **eine Status-Kachel ganz oben auf einer Seite:** *Zusatzarbeiten* beginnt mit den fälligen Arbeiten (ein Ring, die Überschrift, die Liste), *Sicherheit* mit dem Auto von oben; eine Kachel ohne Liste hat ihren Inhalt in der Mitte.
- Änderung: **die Einführung (erster Start) ist neu:** fünf Schritte – *Willkommen*, *Überblick*, *Dein Auto* (nur das Wichtigste), *Was willst du nutzen?* (am Anfang ist alles an; ganz unten drei Extras – Home Assistant, Coding und der Additivzusatz – aus, bis du sie einschaltest: Plugins und Integrationen, die als Zusatz heruntergeladen werden, beim Weiterklicken frisch aus der öffentlichen Quelle geladen; ohne Verbindung antwortet die Kopie, die mit der App kam) und *Wer darf Car Assistant öffnen?*. Ihre Erklärungen sind die Standard-Info-Kachel, und der erste Schritt der Abschlussseite führt jetzt auf die richtige Seite.
- Neu: **ein Kalender auf der Seite Termine** (ein Monat als Raster, heute umringt, die Termine als Punkte oder mit Namen, ein Tipp auf einen Tag zeigt sie) und **eine Übersicht des Additiv-Plans** (die Runde als Ring mit dem, was die nächste Tankung braucht).
- Änderung: **Listen laden zehn Karten auf einmal und laden weiter** – auch im Rahmen von Home Assistant, wo eine Liste nach jedem Block stehen blieb (wählbar: 10 / 25 / 50 / 100; wer 5 hatte, hat jetzt 10).
- Neu: **ein Symbol für jede Arbeit der Werkstatt:** ein Chip vor dem Titel öffnet ein Raster mit 118 Symbolen rund ums Auto, seine Teile, Flüssigkeiten, Elektrik und Werkzeuge; *Automatisch* lässt wie bisher den Titel entscheiden. Der Schalter des Formulars heißt *Erinnerungen einschalten* (Ja / Nein), und die Formulare eines Eintrags geben den langen Texten – dem Teil, der ausgeführten Arbeit, der Werkstatt, dem Shop, einem Ort – eine eigene Zeile.
- Änderung: **ein Look überall:** ein Symbol steht auf jeder Seite gleich weit von seinem Text; eine Erklärung ist die eine Info-Kachel, über einer Liste von Zeilen auf dem Raster der Zeilen; eine leere Seite ist derselbe Leerzustand (eine Seite ohne Auto zeigt das neutrale Auto von der Seite; die Karte, in der Werkseinstellung aus, sagt, warum und wo man sie einschaltet); Linien laufen durch das ganze Fenster; die Seite „Über“, ihre Abschluss-Karte und die Einstellungsseite eines Plugins sind aufgeräumt.
- Fix: **Autos mit Benzin und Gas (LPG / Erdgas):** der Additiv-Plan und das Zählen *nach N Tankungen* zählen nur die Tankungen des ersten Kraftstoffs, und das Preis-Diagramm und die Kachel der letzten Tankung vermischen die beiden Kraftstoffe nicht mehr.
- Fix: **eine Sicherung (oder ein Handbuch, ein Video) über 16 MiB lässt sich über Home Assistant hochladen;** der Zurück-Pfeil sitzt auf jeder Seite in der Mitte des Kopfes; die kleinsten Handys (320 px) zeigen die Seite des ersten Autos und die Tankstellen-Suche ohne Abschneiden; die Kostensicht führt zurück nach Weiteres; Zusatzarbeiten, Teile und Umbauten lassen den Werkstatt-Eintrag der Leiste markiert.
- Neu: **die Demo-Autos tragen jede Art von Daten** (jedes Live-Feld, acht Dokumente, Fixkosten, ein Handbuch, Fotos, 40 Fahrten mit Spuren), damit *Nur mal ansehen* die ganze App zeigt.
- Doku: **neue Bilder für jede Seite, das Design-Buch und der Design-Vertrag (DE / EN) mit den neuen Dauerregeln, und ein Werkzeug, das ein Update vor einer Version prüft** (`tools/upgrade_check.py`: der neue Code auf einer Kopie der Daten der veröffentlichten Version – Migrationen, jede Seite in beiden Sprachen, die alten Adressen, die Sicherungen der alten Version, die Plugin-API).

## 0.5.48 Beta
- Neu: **Fahrzeugschein scannen.** Der Knopf *Scannen* im Kopf des Fahrzeugformulars (neues Auto und Fahrzeugpass) öffnet ein Fenster, das ein Foto oder PDF der Zulassungsbescheinigung Teil I auf deinem eigenen Server liest – nichts geht ins Internet, das Bild wird weggeworfen, Name und Anschrift des Halters werden nie gelesen – und Kennzeichen, Marke, Modell, Typ, Erstzulassung, HSN, TSN, FIN, Aufbau, Kraftstoff (Gas als zweiten Kraftstoff), Leistung, Hubraum, Sitzplätze, zulässige Masse und Farbe einträgt. Nur LEERE Felder werden ausgefüllt und markiert; sagt der Fahrzeugschein etwas anderes, nennt das Fenster die Felder, und ein Knopf übernimmt die Werte; ein gelber Rahmen heißt, dass nur eine Lesung den Wert gefunden hat. Die nächste HU kann als Termin eingetragen werden. Auf dem Handy sind *Scannen* und *Speichern* im Seitenkopf runde Symbole, auf Tablet und Web tragen sie ihre Wörter.
- Neu: **Additiv-Plan, neu gebaut (die Integration *Additive*, Version 5).** Du machst den Plan selbst: bis zu vier Additive (Name und Menge in ml oder l) und bis zu 24 Tankstopps, gezeigt als Kacheln – der nächste Stopp ist umrandet, ein Tipp auf einen anderen macht ihn zur nächsten Tankung (die Seite fragt vorher). Die Seite hat drei Fenster – *Additive*, *Tankstopps*, *Erinnerung* – jedes mit eigenem *Bearbeiten* und *Speichern*; das (i) oben rechts öffnet ein kurzes *So funktioniert es*. Nach einer Tankung, bei der ein Additiv geplant war, fragt der Plan *Wurde es eingefüllt?* – auf der Tanken-Seite, auf der Seite des Plans und im Widget: Nur ein *Ja* rückt weiter, bei *Nein* bleibt er auf diesem Stopp und fragt wieder. Der Verlauf hält den Tag, die Uhrzeit der Antwort, den Kilometerstand und was geplant war. Braucht den Manifest-Schlüssel `plan: {"editable": true, ...}` (docs/integrations.de.md); Version 5 kommt mit der Standard-Quelle und erscheint als Update.
- Neu: **ein Widget auf der Startseite für den Plan und eine eigene Meldung.** Das Widget ist breit, steht zuerst, bis du es verschiebst, und zeigt sich nur, wenn es etwas zu sagen hat – die Frage (mit *Ja* / *Nein* gleich darin), ein Additiv zum Bereitlegen, wenn die Reichweite unter der Grenze liegt, oder – Reichweite knapp – *nichts zuzugeben*; beim Anordnen der Startseite ist es ein gestrichelter Platz, damit du es verschieben kannst. *Einstellungen → Benutzer → Benachrichtigungen* hat den Schalter *Tankplan* mit eigener Reichweite je Person und Auto (wie beim Tank; leer = die Reichweite des Plans, 0 = sobald ein Additiv als nächstes dran ist): Die Frage kommt alle paar Tage wieder, bis du geantwortet hast, der Hinweis einmal je Tankung.
- Änderung: **die Einstellungsseite einer Integration zeigt nur ihre Einstellungen.** Die Karten *Protokoll*, *Untere Leiste* und *Deinstallieren* fehlen bei einer Integration ohne Code (es läuft nichts, also gibt es kein Protokoll; die Leiste ordnest du unter *Navigation verwalten*; deinstalliert wird auf ihrer Karte in der Liste). Plugins behalten alle drei.
- Änderung: **ein Titel in einer Kachel der Startseite bricht seine Zeilen nur an Lücken um** – ein Wort bricht nur dann innen, wenn es breiter ist als die Kachel selbst (kein „Clea-/ner“ mehr).
- Fix: **keine `ERROR: ... Service not enabled`-Zeile bei jedem Start,** wenn kein MQTT-Broker installiert ist (das Add-on fragt den Supervisor leise).
- Fix: **eine Zündungs-Entität, die flackert** (eine Bluetooth-Verbindung, die kurz abreißt), zerschneidet eine Fahrt nicht mehr in mehrere: *aus* muss 90 Sekunden dauern, bevor die Fahrt endet.
- Änderung: **Wortwahl:** Home Assistant sagt jetzt *Apps* – die Texte der App und die Installationshinweise sagen es auch.

## 0.5.47 Beta
- Neu: **die Wallbox auf der Seite Laden.** Ein Elektroauto, das an einer Wallbox lädt (oder nur sagt, dass es lädt), bekommt eine Karte: die Batterie als Ring mit dem Ziel als Marke, die Leistung in kW gegen das, was die Wallbox geben darf, die Zahlen der Ladung (Energie, Zeit, Kosten, was in der Batterie ankam, das Ende), die Kurve der Leistung und eine Notiz dazu, was gerade los ist - angesteckt, wartet, lädt, fertig, kein Auto, Störung. Gezeichnet wird nur, was bekannt ist. Auf der Startseite gibt es eine Kachel dafür (ein Widget wie jedes andere). Die Seite liest die Karte neu, solange sich die Werte ändern.
- Neu: **Home-Assistant-Plugin: Gruppe *Wallbox*.** Zustand, Energie und Dauer der Ladung, Spannung, Strom, Phasen, Temperatur, Zähler, Maximalstrom, Modus und Störung einer Wallbox - Sensoren, Helfer (`input_select`, `input_number`, `input_boolean`) und Binärsensoren. Die üblichen Wörter von OCPP-, go-e- und Easee-Wallboxen werden verstanden; die Wörter der eigenen Wallbox lassen sich je Zustand nennen.
- Neu: **Eine Ladung an einer Wallbox, die ihre Energie zählt, wird mit den genauen kWh gebucht** - und mit einem Heimpreis auch mit den Kosten - statt als Eintrag, der auf eine Rechnung wartet. Die Leistung der Ladung bleibt zwei Wochen als Kurve erhalten.
- Neu: **Die Wallbox lässt sich von ihrer Karte aus steuern:** pausieren und fortsetzen, jetzt laden, eine Störung quittieren, den Maximalstrom (um einen Schritt) und den Modus - über die Entitäten, die der Administrator im Home-Assistant-Plugin gebunden hat, nur wenn ein Mensch einen Knopf drückt, nur für Administratoren; jeder Befehl hinterlässt eine Zeile im Protokoll des Plugins.
- Neu: **Das Update-Fenster zeigt, wie weit das Update ist.** *Jetzt aktualisieren* bleibt auf der Seite; ein Balken mit dem Schritt, in dem es steckt (neue Version lesen, Paket laden mit den Megabyte, die schon da sind, prüfen und entpacken, speichern, starten), ersetzt die Knöpfe, danach wird die Seite neu gelesen, mit ihrer Meldung. Er zeigt, was das Update wirklich tut, geht nie zurück, erreicht 100 % erst, wenn das Update fertig ist, wird rot, wenn es fehlschlägt, und das Fenster lässt sich nicht schließen, solange es arbeitet.
- Fix: **Home-Assistant-Plugin: Eine Änderung direkt nach dem Speichern der Einstellungen geht nicht mehr verloren.** Eine Änderung einer Entität in der ersten oder zweiten Sekunde nach dem Speichern (bevor die Live-Verbindung der Entität folgte) kam erst beim nächsten Abgleich, Minuten später; jetzt schauen die Leser alles neu an, sobald die Verbindung einer Entität folgt. Mit einem echten Home Assistant gefunden.
- Fix: **Fahrten aus einem Tracker: Eine Position von vor Stunden ist kein Anfang einer Fahrt - außer die erste Meldung kommt aus ihrer Nähe.** Nach einer Nacht ohne Meldungen oder einem Neustart der App wurde die erste Meldung auch dann mit der alten Position verbunden, wenn sie weit entfernt war: Die Fahrt bekam eine Linie von vielen Kilometern und begann zur alten Zeit. Jetzt ist die alte Position nur dann der Anfang, wenn die erste Meldung höchstens 3 km davon entfernt ist (ein Tracker, der nur meldet, wenn er sich bewegt, sagt nichts, solange das Auto steht - sonst fehlte jeder Fahrt das erste Stück); die Zeit des Anfangs ist dann aus der Entfernung geschätzt. Eine weiter entfernte Meldung ist nur der Ort, mit dem die nächste verglichen wird.
- Neu: **Home-Assistant-Plugin: Fahrten, die die App verpasst hat, werden nachgeholt.** Kommt eine Meldung des Trackers mehr als zehn Minuten nach der letzten, die die App sah (die App war aus oder wurde aktualisiert, Home Assistant war nicht erreichbar, die Live-Verbindung war weg), liest die App, was der Recorder von Home Assistant dazwischen vom Tracker (und von der Zündungs-Entität) festgehalten hat - bis zu 48 Stunden - und zeichnet die Fahrten daraus nach denselben Regeln wie bei einer Live-Meldung auf; nichts wird doppelt gespeichert, und ein Verlauf, der noch nicht da ist (Home Assistant ist gerade gestartet), wird zehn Minuten lang erneut gefragt. Nur für ein Fahrzeug, dessen Fahrten schon aufgezeichnet wurden - einen Tracker zu wählen holt nie die Vergangenheit herein.
- Neu: **Home-Assistant-Plugin: Die Seite und das Protokoll sagen, warum ein Tracker, der sich bewegt, keine Fahrt ergibt.** Eine Zeile unter der Tracker-Zeile sagt, ob die Fahrten aufgezeichnet werden oder was im Weg steht (die Option *Fahrten aufzeichnen* ist aus - sie ist es standardmäßig -, das Modul Fahrten ist aus, warte auf die Zündung, das Auto bewegt sich, aber die Zündungs-Entität sagt aus, der Tracker meldet seltener als alle zehn Minuten, ungenaue Positionen); das Protokoll nennt dasselbe, wenn dasselbe dreimal hintereinander geschieht. Wer mit dem Handy zu Fuß geht, wird nicht für ein Auto gehalten, und ein Sprung von mehr als 540 km/h zwischen zwei Meldungen (ein falscher Fix) unterbricht die Strecke, statt eine Linie zu ziehen.
- Fix: **Home-Assistant-Plugin: Ein Kilometerstand, den ein mit einer Ziffer zu viel getippter Stand zurückhielt, zählt wieder, sobald dieser Eintrag korrigiert ist** (bei der nächsten Lesung, auch mit der Live-Verbindung). Vorher wurde er nie wieder angeboten, und der Kilometerstand blieb stehen, bis das Auto weiterfuhr.
- Fix: **Home-Assistant-Plugin: Ein Kilometerstand, der in einen Text-Helfer mit Tausendertrennzeichen getippt wurde (`86.010`, `86,010`, `86 010`), wird als 86 010 Kilometer gelesen** statt als 86 und ein bisschen - nur für Text-Entitäten, eine Zahl-Entität sagt es nie so.
- Neu: **Die Liste der Entitäten zum Auswählen weiß mehr über eine Entität**: die Zustandsklasse (ein Kilometerstand wächst nur - `total_increasing` -, eine Reichweite nicht), die Wörter des Namens (Odometer, Mileage, Kilometerstand sprechen dafür; Trip, Service, Remaining dagegen) und die Quelle eines Trackers (GPS zuerst, ein Router zuletzt).
- Neu: **Dokumentation *Kilometerstand und Fahrten richtig einrichten*** (Seite des Home-Assistant-Plugins): was jede Entität liefern muss, wie eine Fahrt entsteht, die üblichen Fehler mit Grund und Abhilfe, Rezepte (ein Helfer, die Zündung aus der Bluetooth-Verbindung oder der Aktivität eines Handys, ein iPhone nach seinem Standort fragen, solange das Auto läuft).
- Neu: **Tests gegen ein echtes Home Assistant** (`tools/real_ha.py`, `tests/test_real_ha.py`, freiwillig, für Entwickler): der Kilometerstand (Helfer, Meilen, Vorlagen-Sensoren, nicht verfügbare Zustände, ein höher getippter und dann korrigierter Stand) und Fahrten (Tracker, Person, Zündung, ungenauer Fix, eine Fahrt, die danach aus dem Recorder gelesen wird) mit echten Helfern; das erfundene Home Assistant der Tests hat jetzt auch einen Verlauf.
- Fix: Eine Seite, die sich selbst neu liest (Startseite, Sicherheit, die Wallbox-Karte), zeigt nicht mehr Teile des alten und Teile des neuen Zustands, wenn sich mehrere Teile gleichzeitig ändern; auch Wörter zwischen Elementen (ein Symbol und sein Text) werden aktualisiert.

## 0.5.46 Beta
- **Update-Fenster für Integrationen und Plugins:** Tippe auf der Kachel auf *Update verfügbar* (oder *Aktualisieren*), und es öffnet sich ein Fenster, wie beim Update in Home Assistant: die installierte und die verfügbare Version, woher das Update kommt, **Neuigkeiten** - der Changelog des Pakets, im Fenster scrollbar - und *Abbrechen* / *Jetzt aktualisieren*. Vor dem Öffnen wird nichts gelesen, und von allein wird nichts aktualisiert; ein Paket ohne Changelog sagt das, und ist die Quelle nicht erreichbar, bleibt das Update möglich.
- **Ein Changelog für dein Paket:** Lege eine `CHANGELOG.md` (und eine `CHANGELOG.<Sprache>.md`) neben die `plugin.json`, in Abschnitten je Version - das Fenster zeigt nur, was neuer ist als die installierte Version, Links und HTML erscheinen als Text. `check_plugin.py` und `check_source.py` geben Hinweise; siehe *Quellen*.

## 0.5.45 Beta
- **Jede Funktion beim ersten Start erklärt** - Schritt 3 (*Was braucht dieses Auto?*) sagt unter jeder Funktion in einem kurzen Satz, was sie ist und was du bekommst, und dass du eine Funktion oder alle nehmen kannst; dieselben Zeilen stehen unter *Weiteres → Integrationen*, und ein Elektroauto liest die Lade-Wörter. Die erste Seite des Projekts auf GitHub ist einfacher und sagt dasselbe: *nimm so viel - oder so wenig - wie du brauchst*, mit einer Tabelle der Bedürfnisse, drei Bildern und eingeklappten Dokumentationsseiten; *Tanken* und *Laden* sind dort als eine Funktion benannt. Die Seite des Add-ons in Home Assistant sagt es auch.
- **Gut lesbare Farben für alle** - das gedämpfte Grau von Hinweisen, Zählern und Beschriftungen, das Grün / Gelb / Rot des hellen Designs, die Beschriftungen der Tab-Leiste und die eingravierte FIN im hellen Design erreichen jetzt 4,5 : 1 (WCAG AA); der Design-Vertrag verlangt das von jedem Design. Der Akzent als Text (Fehlerzeilen, das Ein / Ja eines Schalters) nimmt seine lesbare Variante. Erledigte Einträge (zum Beispiel ein erledigter Termin) bleiben ausgegraut, aber ihre zweite Zeile und ihre Plakette bleiben gut lesbar: Die zweite Zeile nimmt die volle Textfarbe, die Plakette *Erledigt* ist neutral statt grün.
- **Eine saubere Gliederung für Screenreader, Tastaturbedienung der Dateiknöpfe** - Monatsgruppen, Auswertungs-Abschnitte und Kartentitel, die direkt unter dem Seitentitel stehen, sind Überschriften der Ebene 2 (das Aussehen der Seiten bleibt gleich); Knöpfe, die eine Datei wählen (Importe, Symbol, Paket), lassen sich mit der Tastatur erreichen und bedienen und zeigen einen Fokusring.
- **Sicherere CSV-Dateien** - im Export der Fahrten wird ein Ort, eine Kategorie oder ein Zweck, der mit `=`, `+`, `-` oder `@` beginnt, als Text geschrieben, damit eine Tabellenkalkulation ihn nie für eine Formel hält (der Export der Tankungen tat das schon); bei den Importen gilt eine Spaltennummer, die keine einfache Zahl ist, als *keine Spalte*, statt auf einer Fehlerseite zu enden.
- **Der Kilometerstand-Kasten**, der zum Eintippen umgedreht wird, lässt den Text darunter nicht mehr durchscheinen.
- **Dokumentation** - neue Bilder der Lade-Seite eines Elektroautos, des Coding-Editors und des Einführungsschritts (erfundene Daten); die Doku-Webseite wird mit Zensical gebaut, dem Nachfolger von Material for MkDocs.

## 0.5.44 Beta
- **Fahrten aus einem Home-Assistant-Tracker** - auf der Einstellungsseite des Home-Assistant-Plugins hat die Positions-Zeile eine neue Option *Fahrten dieses Trackers aufzeichnen* (aus, bis du sie einschaltest): Jede Bewegung des Trackers wird ein Punkt der Strecke, und eine beendete Fahrt wird zu einer Fahrt im Fahrtenbuch, mit Strecke, Entfernung und Zeiten. Ein parkender Tracker, der zittert, macht keine Punkte (ein Punkt erst, wenn das Auto 40 m vom letzten entfernt ist), solange eine Zündungs-Entität „aus“ sagt, wird nichts festgehalten, und ein ungenauer Fix wird ignoriert. Wie fein die Strecke ist, hängt davon ab, wie oft der Tracker meldet.
- **Fahrten aus einer CSV-Datei importieren** - *Fahrten* → *Export / Import* → *CSV importieren* holt die Fahrten einer Fahrtenbuch-App, einer Tabelle oder eines Exports dieser App in drei Schritten wie der Import der Tankungen (*Datei*, *Spalten*, *Importieren*): Car Assistant rät, welche Spalte das Datum, die Zeiten, die Orte, die Kilometerstände, die Strecke, die Kategorie (auf Deutsch oder Englisch) und der Zweck ist; gebraucht werden ein Datum und eine Strecke - oder beide Kilometerstände; Fahrten, die schon im Fahrtenbuch stehen, werden übersprungen, dieselbe Datei zweimal fügt also nichts hinzu. Der Knopf des GPX-Imports heißt jetzt *GPX importieren*.
- **Kleine Korrekturen an Texten und Seiten** - gefunden durch eine Rechtschreibprüfung aller englischen und deutschen Texte und beim Ansehen der Seiten: *Hard brakings* heißt jetzt *Hard brakes* (deutsch: *Starke Bremsungen*), der deutsche Knopf der Protokollseite eines Plugins heißt wie überall *Protokoll* (und *Protokollzeilen* statt *Log-Zeilen*), *dunkle Designs* statt *Themes*, *Trackpunkte* statt *Spurpunkte*, *Tankungen* statt *Tankstopps*, das fehlende Wort vor Dashboard in zwei Hinweisen, die Navigationsleiste wird in der Sprache der App angesagt, die Beschreibung von Fahrten und Tanken in der Liste der Funktionen ist aktuell, und auf der Seite eines Pakets steht der Hinweis nach einer Liste von Feldnamen in einer eigenen Zeile.

## 0.5.43 Beta
- **Der Kilometerstand aus dem Home-Assistant-Plugin (oder einem Connector) gilt als vom Auto gemeldet** - das Dashboard zeigt den Stand wie bei jedem anderen Plugin als vom Auto gemeldet an, statt ihn zum Eintippen anzubieten (diese Plugins haben keinen Schlüssel, deshalb wurden sie bei der Prüfung nicht gefunden). Ein Stand von Home Assistant, der niedriger ist als der höchste bekannte Kilometerstand (zum Beispiel ein Tankeintrag mit höherem Stand), wird nicht mehr stillschweigend verworfen: Das Protokoll des Plugins sagt es einmal, und der Hilfetext unter der Kilometerstand-Zeile nennt es.
- **Das Protokoll des Add-ons in Home Assistant ist auf jeder Stufe sauber und vollständig** - der Standard ist jetzt `warning` (Fehler und Warnungen; eine früher gespeicherte App behält ihre Stufe), dieselbe Warnung steht in fünf Minuten einmal, `info` zeigt dazu, was die App tut (Start, eine Datenbank, die weitergezogen ist, die Live-Verbindung, Quellen, die Suche nach einer neueren Version, Sicherungen, die Zeilen, die sie für Plugins schreibt), und `debug` eine Zeile für jede Seitenanfrage und jede Lieferung von Werten - nie ein Wert, ein Token, ein Name oder eine Abfrage. Neue Doku-Seite *Die Protokolle*.

## 0.5.42 Beta
- **Tankungen aus einer CSV-Datei importieren (Fuelio und andere)** - auf der Tanken-Seite bieten die Pfeile oben rechts (*Export und Import*) *CSV importieren* an: drei Schritte wie die Einrichtung eines Plugins - *Datei* (die CSV der anderen App wählen; in Fuelio: Export, CSV), *Spalten* (Car Assistant rät an den Namen, welche Spalte das Datum, die Menge, der Kilometerstand, die Preise, die Vollgetankt-Markierung, die Tankstelle und die Notizen ist - eine Fuelio-Datei ist vollständig eingestellt - und du korrigierst es; neben jeder Wahl steht ein Beispielwert; *Datum* und *Menge* werden gebraucht; die Einheiten der Datei - Kilometer oder Meilen, Liter oder Gallonen - und die Reihenfolge des Datums lassen sich wählen) und *Import* (was bereit ist, was übersprungen wird, weil es schon im Tankbuch steht, welche Zeilen nicht gelesen werden konnten; die ersten Zeilen so, wie sie gespeichert werden). Vor dem letzten Knopf wird nichts geschrieben; dieselbe Datei zweimal fügt nichts hinzu. Dateien mit mehreren Tabellen (Fuelio), andere Trennzeichen, Dezimalkommas, Tausenderpunkte und alte Windows-Dateien werden verstanden; die Datei wird auf dem Server gelesen, höchstens zwei Stunden aufbewahrt und beim Schreiben der Zeilen gelöscht. Der CSV-Export der Tankungen schreibt einen Text, der mit = + - oder @ beginnt, als Text, damit die Notizen einer importierten Datei in einer Tabelle nicht als Formel laufen.

## 0.5.41 Beta
- **Die Währung in den Beschriftungen von Geldfeldern** - der *Gesamtpreis* einer Tankung und die *Kosten* eines Service, eines Umbaus, eines Teils und einer Fixkostenart sagen jetzt, in was sie gezählt werden - *Gesamtpreis (€)* oder die Währung aus *Einstellungen → System → Region* -, so wie Menge und Preis je Einheit ihre Einheit schon nannten.
- **Ein Beleg, dessen Tankstelle schlecht gelesen wird** - der Ort der Tankstelle wird gegen die Orte geprüft, die die App für die Namen der Fahrten schon mitbringt (offline, es wird nichts verschickt): ein Wort, das kein Ort ist (eine Fehllesung wie *Geshe*), bleibt draußen, ein um einen Buchstaben falsch gelesener Ort wird berichtigt (*Friedrichshafcn* wird *Friedrichshafen*), ein Wort, das in zwei Adresszeilen steht, bleibt. Konnte nur die Marke gelesen werden, werden zuerst andere Ansichten des Fotos für den Ort versucht, und dann sagt der Hinweis unter den Knöpfen *Die Tankstelle wurde nur teilweise gelesen - bitte ergänze sie.* Ein Foto, das der Browser mit weniger Qualität neu gespeichert hat, verliert den Ort nicht mehr so leicht, und eine erste Zeile, die nur der Name einer Person ist (der, die die Tankstelle betreibt), wird nicht mehr für die Tankstelle gehalten.

## 0.5.40 Beta
- **Zwei Layout-Patzer auf der Tanken-Seite, durch ein Bild gefunden** - der Knopf *Abbrechen* im Formular einer neuen Tankung war so breit wie die ganze Leiste und schob die Zeile links aus der Karte (am Handy am schlimmsten); ein leichter Knopf in einer Formularleiste ist jetzt so breit wie sein Wort. Die Tank-Einstellungen (das Zahnrad) werden am Handy nicht mehr breiter als ihre Karte, die Linie zwischen zwei Preisquellen läuft durch das ganze Fenster, und der Link zur Key-Seite eines Anbieters hat eine eigene Zeile (*Key holen* - der alte Text nannte immer tankerkoenig.de, auch bei Open Charge Map). Am schmalsten Handy behält *Abbrechen* dort nur sein Kreuz (mit Namen für Vorlese-Programme), und der deutsche Kaffee-Knopf auf der Über-Seite ist kürzer (*Kaffee spendieren*): er war breiter als seine Karte. Die Seitenprüfung öffnet jetzt die Felder für einen neuen Eintrag und misst, dass jeder Knopf in seinem Kasten liegt.
- **Doku-Bilder erneuert** - alle 71 geänderten Screenshots auf Englisch und Deutsch zeigen die aktuelle App (Reiter der Kosten- und Service-Seiten, Mitteilungskarte, Kassenbon-Karten, Hilfe und GitHub in der Seitenleiste); neue Bilder und ein Abschnitt für *Rechnungen*, die Texte der Abschnitte Tanken, Kosten und Service folgen.

## 0.5.39 Beta
- **Rechnungen** - ein dritter Reiter *Rechnungen* auf der Kostenseite: eine Rechnung *Fotografieren* oder ein PDF, ein Bild oder einen Scan *Hochladen* (bis zu 10 Dateien auf einmal). Car Assistant liest sie auf diesem Server - nichts wird irgendwohin gesendet - aus dem Text des PDFs oder per Texterkennung (Tesseract) bei einem Foto oder Scan, deutsch und englisch: Datum, Gesamtbetrag, Absender, Rechnungsnummer, Kilometerstand und worum es geht (Service, Teile, Umbau, Fixkosten, Tanken). Netto + MwSt = Gesamt wird geprüft (ein Haken); ein nur geratener Betrag sagt das; ein Kostenvoranschlag, ein Lieferschein oder eine Mahnung wird markiert. *Prüfen und buchen* öffnet das gewohnte Formular dieser Art Eintrag, ausgefüllt - gebucht wird erst, wenn du speicherst; der Eintrag zeigt dann auf seine Rechnung zurück (neue Spalten in `documents`, Migration 66; in der Sicherung des Autos, die Verknüpfungen folgen bei der Wiederherstellung den neuen Nummern; löschst du den Eintrag, ist die Rechnung wieder frei). Dieselbe Datei zweimal wird bemerkt; die Kostenübersicht sagt, wie viele Rechnungen noch zu buchen sind. Eine Rechnung ist ein Dokument der Kategorie *Rechnung* (auch auf der Seite Dokumente); die Datei wird mit ihrem eigenen Typ gezeigt, nie nach ihrem Inhalt.
- **Seiten, die zusammengehören, sind ein Eintrag mit Reitern** - *Kosten* (Übersicht, Fixkosten, Rechnungen), *Service & Teile* (Service, Zusatzarbeiten, Teile, Umbauten) und *Dokumente & Handbuch*: je eine Zeile unter *Weiteres*, auf jeder Seite des Bündels eine Reiterleiste mit Symbol (am Handy zeigt nur der offene Reiter seinen Namen). Eine ausgeschaltete Funktion verschwindet aus den Reitern; bleibt eine Seite übrig, steht sie allein.
- **Ein vom Auto erkanntes Tanken lässt sich in einem Zug ergänzen** - die Karte *Tanken erkannt* auf der Tanken-Seite öffnet den Eintrag selbst (vorher sprang sie in die Liste und ließ den Eintrag zu). Oben im Formular jeder Tankung, neu oder vorhanden, stehen zwei Knöpfe: *Scannen* (die Kamera) links und *Datei laden* (ein Foto aus der Mediathek oder ein PDF-Beleg) rechts; die Felder werden gefüllt und markiert, der Kilometerstand, den das Auto lieferte, bleibt, gespeichert wird erst mit *Speichern*. Der Eintrag öffnet sich in seiner Karte wie in jeder anderen Liste (schließen, löschen, speichern - der alte zweite *Bearbeiten*-Knopf ist weg). Der Hinweis endet mit dem Speichern, nach drei Fahrten oder nach drei Tagen. Ein vom Auto erkanntes Tanken schreibt keinen Code (`auto:tank:+78%:...`) mehr in die Notizen: Die Markierung hat eigene Spalten (Migration 67; ältere Einträge und ältere Sicherungen werden umgesetzt), und eine leere Menge oder ein leerer Preis ist in jedem Bearbeiten-Formular leer, nicht `None`. Die grobe Menge aus der Tankgröße steht als Hinweis im Mengenfeld. Der Belegleser rechnet einen verwischten Literpreis aus Menge und Betrag (und sagt es), verwirft einen falsch gelesenen Ort und liest PDF-Belege.
- **Eine Tankung ist ein Kassenbon, ein Hinweis ist eine Karte** - eine Tankung sieht aus wie ein Einkauf unter *Teile* (oben Datum und Tankstelle, in einer Zeile die Menge und ihr Preis, darunter die Einzelheiten); der Hinweis auf ein zu ergänzendes Tanken (und die drei Hinweise der Rechnungen) ist eine *Mitteilungskarte* mit dem Kopf der Tankstellensuche - Symbol, Titel, das Datum klein, ein Satz, der Knopf unten rechts. Beide Aussehen stehen im Gestaltungshandbuch (Kapitel 4d und 4e) und werden von Tests bewacht.
- **Mitteilungen führen zu dem, worum es geht** - ein Tipp auf *Tanken erkannt* öffnet die Karte dieses Eintrags, eine Fahrt öffnet diese Fahrt, eine Tür oder Fahrzeugwarnung die Statusseite, ein knapper Tank die Tanken-Seite; ein Web-Push trägt den Pfad der App selbst (vorher brauchte er eine gespeicherte Adresse, und ohne sie öffnete jeder Tipp die Startseite), und der Service Worker führt das offene Fenster dorthin oder öffnet die Seite. Der Text der Tank-Mitteilung sagt, was zu tun ist: *Tippe hier, um den Beleg zu scannen.*
- **Gleich viel Luft über und unter einer Meldungskarte** - *Tanken erkannt* (und die Rechnungskarten) standen 20 px unter der Hinweiskachel, aber nur 14 px über der nächsten Karte; jetzt sind es beide Male 20 px. Die Seiten werden ab jetzt darauf gemessen: zwei Blöcke untereinander stehen 14, 16 oder 20 px auseinander und in keinem anderen Abstand (eine Lücke von 18 px auf der Rechnungsseite und eine von 22 px im Dashboard wurden gefunden und behoben).
- **Die Dokumentation als Webseite** - <https://matze89x.github.io/ha-car-assistant/de/> (GitHub Pages): mit Menü, Suche und Sprachumschalter (Englisch / Deutsch), gemacht aus genau denselben Seiten in `docs/` - nichts wird doppelt geschrieben. Unten links in der Seitenleiste, neben der Versionsnummer, stehen *Hilfe* (öffnet die Webseite in der Sprache der App: deutsche Seiten für Deutsch, englische für jede andere Sprache) und *GitHub* (das Projekt) - einfache Links, es wird nichts geladen; die Über-Seite öffnet dieselbe Webseite, und die Startseite, die Add-on-Seite und das Dokumentations-Verzeichnis (jetzt vollständig, mit *Wo fange ich an?*) verlinken sie. Eine Änderung der Seiten auf `main` veröffentlicht die Webseite von selbst; ein Pull Request baut sie nur, so wird ein kaputter Link vor dem Übernehmen gefunden. Die Seiten wurden auch für den Markdown-Leser der Webseite lesbar gemacht (Listen, Links auf Dateien außerhalb der Seiten als volle Adressen), und Tests halten das so.
- Home-Assistant-Plugin: vier Rezepte für Sonderfälle (der Tank in Litern, eine Wallbox für zwei Autos, zwei Quellen für einen Wert, eine Zahl mit Einheit im Text) in der Doku - die Templates von Home Assistant übernehmen das Denken.

## 0.5.38 Beta
- **Fixkosten** - ein zweiter Reiter *Fixkosten* auf der Kostenseite (KFZ-Steuer, Versicherung, Parken, Mitgliedschaft, Vignette, alles, was immer wieder oder einmalig gezahlt wird): Art, Betrag je Zahlung, jährlich / halbjährlich / vierteljährlich / monatlich / einmalig, erste Fälligkeit, optional ein Ende. Die Kostenseite zählt jede Zahlung an dem Tag, an dem sie fällig ist (nie im Voraus), als fünfte Kategorie neben Tanken, Service, Umbauten und Teilen - im Diagramm, im Anteilsbalken, in der Liste (eine Zeile je Zahlung) und in den Zahlen je Zeitraum und je 100 km; sie steckt in der Sicherung des Autos, in MCP (`get_costs`) und im Jahreskosten-Sensor für Home Assistant. Neue Tabelle (Migration 65). Die Kostenseite hat zwei Reiter mit Symbol, Übersicht und Fixkosten, und die Fixkosten haben keinen eigenen Eintrag in der Liste *Weiteres*.
- **Die Update-Zahl in der Kopfzeile stimmt** - sie zählt nur, was wirklich ein Update braucht (ein Paket, das bei einem Fahrzeug nicht installiert ist, zählt nicht mehr), ihr Hinweistext nennt die Pakete und die Fahrzeuge, sie führt auf die Seite, die sie auflistet, und sie folgt einem Update sofort (vorher blieb die alte Zahl bis zu einer Minute stehen).
- **Fahrten** - hinter den runden Ecken einer Fahrtenkarte schimmerte ein eckiges helleres Rechteck (und das graue Tipp-Blitzen am Handy war eckig): behoben; die feine Linie über den Knöpfen einer Karte läuft jetzt von Rand zu Rand, und der Abstand unter einer geöffneten Fahrt ist der Innenabstand der Karte. Die Seitenprüfung sucht diese Art Fehler jetzt auf jeder Seite (etwas mit Hintergrund, das eine Ecke einer runden Box füllt, muss dieselben Ecken haben) und besucht auch die Fahrten- und die Tankseite.
- **Aufgeräumt** - ungenutzter Code (drei Funktionen, die alten Sammelseiten) und 36 ungenutzte Texte entfernt.

## 0.5.37 Beta
- **Home-Assistant-Plugin: Entitäten aus Home Assistant als Werte des Fahrzeugs, je Fahrzeug, live** - ein neues Plugin (unter *Hinzufügen* aus der Standardquelle) bringt Entitäten aus deinem Home Assistant in ein Fahrzeug, für jedes Fahrzeug einzeln: 44 Schnittstellen der Plugin-API in 8 Gruppen (Kilometerstand, Kraftstoff, Reichweite, Batterie, Laden, Schloss, Türen / Fenster / Lichter, Position, Reifen, Temperaturen, Service, Warnungen) lassen sich je mit einer Entität verbinden. Nur der Administrator wählt; das Paket nennt nie eine Entität und sieht nie das Token. Die Auswahlliste wird wie in Home Assistant durchsucht (Name, ID, Gerät, Bereich) und nach Art, Geräteklasse und Einheit geordnet. Einheiten werden umgerechnet (Meilen, psi, °F, W, mpg ...), ein Ja / Nein wird nach der Art der Entität gelesen (Schloss, Türsensor, Abdeckung, Klima, Statustext), ein Datum wird zu den Tagen bis dahin, `measured_at` kommt von Home Assistant und gesendet wird nur, was sich geändert hat. Änderungen kommen live über eine WebSocket-Verbindung zu Home Assistant an (neue Bibliothek `websocket-client`): Sie wird überwacht und mit wachsenden Pausen neu aufgebaut; solange sie fehlt, fragt das Plugin alle *Mindestens nachsehen alle* Sekunden. Die Auswahl reist in der Sicherung des Fahrzeugs (neue Tabellen `ha_bindings` und `field_claims`, Migration 64). **Bisher nur gegen ein nachgebautes Home Assistant geprüft** (`tools/fake_ha.py`) - bitte melde, was ein echtes macht (docs/home-assistant.de.md).
- **Eine Schnittstelle, ein Plugin** - eine Schnittstelle, die ein Plugin beansprucht (durch Speichern seiner Zuordnungen oder durch `claims` in seiner `plugin.json`), wird bei diesem Fahrzeug nur von diesem Plugin gefüllt; jede andere Quelle - ein anderes Plugin, ein Connector, die älteren Home-Assistant-Felder des Fahrzeugformulars - bekommt `ignored (taken by <Plugin>)` zur Antwort. Ein Plugin, dessen Schnittstelle ein anderes belegt, wird aus installiert und lässt sich nicht einschalten, bis das geklärt ist; einem Plugin, das nicht darum bittet, wird nichts aufgezwungen.
- **Zwei Quellen für ein Feld: die neuere Messung gewinnt** - ein Wert mit einem `measured_at`, das älter ist als das gespeicherte, ersetzt es nicht mehr (vorher überschrieb der ältere Wert den neueren, nur die Zeit blieb).
- **Ein wiederhergestelltes Auto richtet sich selbst ein** - die Frageseite einer Wiederherstellung listet die Pakete, die das Auto hatte und die hier fehlen; mit *Pakete holen und einrichten* fügt Car Assistant fehlende Quellen hinzu (eine private mit ihrem Schlüssel aus dem Passphrase-Block der Sicherung), installiert die Pakete, schaltet ein, was lief, und gibt einen Dienst nur dann wieder frei, wenn das Paket Byte für Byte das früher freigegebene ist. Alles andere wartet auf deine Freigabe (docs/backup.de.md).
- **Sicherungen: Zugangsdaten mit Passphrase, mehr von einem Auto, alte Dateien bleiben einspielbar** - eine Sicherung enthält kein Geheimnis, außer du tippst eine Passphrase; dann liegen die gemerkten Tokens, die Passwörter der Plugins, die Zugangsschlüssel der Quellen und die Zugangscodes in einem verschlüsselten Block (`secrets.enc`) und kommen zurück, auch auf einem anderen System. Die Sicherung eines Autos enthält jetzt auch seine Ladevorgänge, Fahrtzusammenfassungen, Ereignisse, Positionen und Signale, jede Einstellung des Autos (der Strompreis zu Hause fehlte) und woher jedes Plugin kam. Jedes ältere Sicherungsformat bleibt einspielbar: goldene Dateien jedes Formats spielen die Tests ein (docs/backup.de.md).
- **GitHub-Quellen ohne das Limit von 60 pro Stunde** - eine öffentliche GitHub-Quelle wird von raw.githubusercontent.com gelesen statt über die API (kein Kontingent); jede Datei wird mit ihrem ETag behalten, noch einmal *Liste aktualisieren* kostet also nichts, und antwortet GitHub nicht, zeigt die Liste, was bekannt war, und sagt es. Die Standardquelle (ihre Pakete und die Demo-Autos) kommt jetzt mit der App: ein frischer Start und *Nur mal ansehen* brauchen keine Verbindung (docs/sources.de.md).
- **Anmelden aus einem Plugin** - für Plugin-Autoren: ein `check`-Schritt darf einen einmaligen Code verlangen (SMS, E-Mail, Authenticator-App), der mit dieser Prüfung an den Dienst geht und nie gespeichert wird; ein Schritt vom Typ `oauth` lässt die Person auf der Seite des Anbieters anmelden (Tausch des Codes mit PKCE, versiegelte Tokens, Erneuerung, bevor sie enden; das Plugin fragt `GET /api/v1/vehicles/<id>/connection` nach dem aktuellen und sieht nie ein Passwort, einen Code oder ein Refresh-Token); `"grant": "device"` zeigt einen Code, der beim Anbieter getippt wird, und geht von selbst weiter, auch hinter Home Assistant. Eine abgelaufene Anmeldung zeigt *Neu anmelden* auf dem Schritt und auf der Kachel des Plugins. Bei einem zweiten Auto bietet die Seite die Anmeldung eines Autos an, das schon eine hat: beide Installationen nutzen EINE Verbindung, Einstellungen, Daten und Plugin-Tokens bleiben je Auto. Nur https, nur öffentliche Adressen, keine Weiterleitungen, Grenzen für Größe und Zeit.
- **Befehle an das Auto** - ein Knopf eines Plugins darf einen `command` aus einem festen Wortschatz tragen (aufsperren / abschließen, Klima an / aus, Laden starten / stoppen, Lichthupe, Hupe, Heckklappe öffnen, Fenster schließen, wecken). Die Befehle, die man nicht leichtfertig zurücknimmt (Aufsperren, Klima an, Heckklappe), fragt der Server, jeder Befehl hinterlässt eine Zeile im Protokoll des Plugins, höchstens 6 pro Minute und Auto. Nichts wird von selbst gesendet: Es drückt immer eine Person einen Knopf.
- **Verbindungen ohne Code** - ein Plugin ohne Dienst darf beschreiben, woher seine Werte kommen: https-Adressen zum Abrufen (GET, JSON zurück) und eine Zuordnung von Stellen in den Antworten zu den Feldern der Plugin-API. Car Assistant ruft selbst ab (alle 60 s bis ein Tag) und speichert, was die Zuordnung findet, über dieselbe Annahme wie eine Lieferung. Der Host steht ausgeschrieben im Paket, nur eine öffentliche Adresse (bei jeder Benutzung geprüft), keine Weiterleitung, 256 kB und 15 s, nichts vom Paket wird ausgeführt. Ein scheiternder Connector wird langsamer und sagt im Protokoll des Plugins, warum; die Seite des Pakets nennt die Hosts vor dem Installieren.
- **Leichterer Einstieg für Autoren von Plugins und Integrationen** - eine neue Seite *Hier anfangen* führt von Null zu einem Paket, das in einem echten Car Assistant auf deinem Computer läuft; `tools/new_plugin.py` legt den Ordner an (eine Integration, ein Plugin mit Dienst und Anmeldung oder ein Plugin ohne Dienst); `tools/plugin_dev.py` startet es in einem vorläufigen Car Assistant mit schon freigegebenem Dienst, zeigt das Protokoll und jeden Aufruf an die Plugin-API und startet neu, wenn du speicherst; eine Hilfsbibliothek in einer Datei (`docs/examples/sdk/carassistant_sdk.py`) liegt jedem neuen Plugin bei. `tools/check_plugin.py` nennt ein falsch geschriebenes `kind` (`"integraton"` machte stillschweigend ein Plugin) und kennt `bridge` und `claims`.
- **Ein Plugin-Dienst trifft beim Start keine geschlossene Tür mehr** - Dienste starten erst, wenn die App auf ihrem Port antwortet; der erste Aufruf an die Plugin-API schlägt nicht mehr fehl (das kostete früher ein ganzes Abfrageintervall).
- **Fahrten-Seite: zwei zugeklappte Fenster** - die Fahrten-Auswertung bleibt zu, bis du sie öffnest (ihre Kopfzeile sagt zum Beispiel *90 Tage · 14 Fahrten · 300 km*), und die Km-Zähler sind EIN Fenster mit dem Plus rechts in der Kopfzeile; ihre Erklärung ist mit Beispielen neu geschrieben (Leasing- oder Versicherungsjahr, Steuerjahr, dienstliche Nutzung, eine Urlaubsfahrt). Eine Adresse mit `#analysis` / `#counters` öffnet das Fenster; ein fehlgeschlagenes Speichern eines Zählers behält, was getippt wurde.

## 0.5.36 Beta
- **Coding: Gruppen von Bits** - eine Gruppe verbindet ihre Zeilen in der Bit-Tabelle (*Bit 1+2*, eine Notiz mittig über den Zeilen, keine Linie im Block); ein Byte kann mehrere Gruppen haben; der Wert der Gruppe als Zahl und *Auflösen* stehen im Block. Die Spalte *Alt* heißt *Werk*, *Neu = Original* heißt *Neu = Werk*. Beim Aufklappen eines Geräts ist sein erstes Byte gewählt. *Neu = Werk* setzt nur den Werkswert ins Feld - gespeichert wird erst mit *Speichern*. *Speichern* und *Zurücksetzen* stehen mit Worten unten rechts am Gerät, eine Zeile sagt *Noch nicht gespeichert*.
- **Zeiten ausgeschrieben** - *vor 1 Stunde*, *vor 3 Stunden*, *vor einem Tag*, *vor 5 Tagen* (Einzahl und Mehrzahl) statt *vor 3 Std.* / *vor 1 T.*; allein über dem Auto mit großem Anfangsbuchstaben. Sprachdateien ohne die neuen Schlüssel behalten die Kurzformen.
- **Diagramme auf dem Dashboard** - die Zeilen unter *Tanken* und *Ø Verbrauch* sagen nur, was sie zeigen (*Preis je L: 2,189 €*, *Je Tankfüllung: 5,6–7,4*), ohne *letzte 7 Tankungen*.
- **Paket ohne Quelle verknüpfen** - bietet eine Quelle genau dieselbe Version eines Pakets an, das ohne Quelle installiert wurde (zum Beispiel aus einer Datei), zeigt seine Karte *Mit Quelle verknüpfen* und eine Zeile; es wird nur verknüpft, nichts geladen oder geändert, und die nächsten Updates kommen aus dieser Quelle.
- **Für Plugin-Autoren: ein Dienst, der die Dateien seines Pakets liest, und versteckte Dateien** - `"service": {"files": "read"}` gibt dem Dienst `CA_FILES_DIR`, einen schreibgeschützten Ordner mit genau den `files` des Pakets (Teil der Freigabe, auf der Freigabeseite mit Prüfsummen aufgelistet); `files[].hidden: true` hält eine Datei aus Downloads und Listen heraus (sie bleibt auf der Freigabeseite und für so einen Dienst lesbar). Beides optional; Pakete ohne sind unverändert (docs/plugins.md).
- **Lange Titel in einer Kachel** - ein langer Titel (ein Termin, eine Aufgabe) in einer halbbreiten Kachel wird ein wenig kleiner (bis 15 px), bis sein längstes Wort passt; Wörter werden nicht mehr zerrissen; nur auf dem allerkleinsten Handy, wenn auch das nicht reicht, bricht er weiter an einer Silbe um.
- **Kilometerstand in der Web-App auf dem Home-Bildschirm** - das Einrollen der Kilometer-Ziffern startet bei „unsichtbar“; läuft eine Animation nie (eine Web-App, die im Hintergrund startet), fehlten die Ziffern und ließen unter dem Reichweitentext eine Lücke. Ein Sicherheitsnetz schaltet die Animation nach einem Moment und beim Zurückkommen der Seite nach vorn ab. Das ist eine Vermutung zu einer iPhone-Lücke, die sich hier nicht nachstellen lässt: bitte melden, ob es hilft.
- **Texte** - *Sicherheit* sagt nicht mehr, Türen und Fenster kämen „später“; der Hinweis zu Spritpreisen nennt das Zahnrad (nicht die App-Optionen); die Fahrten-Prüfung sagt *eine ungewöhnlich lange Fahrt* statt einer Zahl ohne Einheit. Alte, nicht mehr benutzte Texte der früheren Seite *Integrationen* sind entfernt.

## 0.5.35 Beta
- **Ladestationen in der Nähe (E-Autos)** - die Seite Laden sucht Ladepunkte rund ums Auto oder um dich: Stecker und Leistung, sortiert nach Entfernung oder Leistung, gefiltert nach mindestens 22 / 50 / 150 kW und nach Stecker (CCS, Typ 2, CHAdeMO, NACS), ein Tipp öffnet deine Navigation. Quellen: OpenStreetMap (ohne Schlüssel, ODbL, © wird gezeigt) und Open Charge Map (ein kostenloser eigener Schlüssel unter dem Zahnrad; es werden nur Daten mit offener Lizenz abgefragt und der Datenlieferant jedes Ladepunkts steht darunter); eigene JSON-Dateien in `chargeproviders/` (docs/charge-providers.de.md). Ob ein Ladepunkt gerade frei ist, weiß keine offene Quelle - die Seite sagt es. Vor dem Drücken auf Suchen wird nichts abgefragt.
- **Strom zu Hause** - das Zahnrad der Seite Laden enthält deinen Preis je kWh; langsames Laden ohne Rechnung wird damit gerechnet und als Schätzung (~) gekennzeichnet.
- **Diagramme auf dem Dashboard erklärt** - unter dem Liniendiagramm von *Tanken* (Preis je Liter / kWh) und *Ø Verbrauch* (jede Tankfüllung) sagt eine Zeile, was es zeigt: der letzte Preis und die Spanne der letzten Tankungen.
- **Zurück-Pfeil bei voller Breite** - der Pfeil einer Seite EINES Plugins oder einer Integration (Einstellungen, Protokoll, Quellen, Einrichtung) bleibt neben der Weiteres-Liste sichtbar; er war mit den anderen versteckt.
- **Benachrichtigungen je Auto** - ein Auto bekommt nur die Schalter für Meldungen, die es wirklich senden kann (nach dem, was seine Plugins und Entitäten geliefert haben): ein Auto ohne Plugin und ohne Tankdaten zeigt nur *Wartung fällig* und *Termine*; ein Schalter, der vom Startwert her an war, bleibt versteckt, bis ein Plugin oder eine Entität den Wert liefert.
- **Pakete ohne Quelle** - ein Paket, das aus einer Datei installiert wurde (zum Beispiel *Coding*), stand unter *Hinzufügen* als „nicht installiert“ und bekam nie Updates. Jetzt sagt die Kachel *Installiert · ohne Quelle*, die Karte *ohne Quelle*, und bietet eine Quelle eine neuere Version an, steht auf der Karte *Update verfügbar: vX aus <Quelle>*; ein Druck darauf verknüpft das Paket mit dieser Quelle (Einstellungen bleiben). Eine ältere oder gleiche Version in der Quelle ändert nichts. Die Kachel sagt auch *andere Quelle*, wenn eine andere Quelle es installiert hat.
- **Standard-Quelle** - die Integration *Webradio* (eine Senderliste, die für sich nichts tat) ist aus den öffentlichen Quellen entfernt; das Webradio selbst ist ein eigenes Plugin und nicht Teil dieser Quelle.
- **Ein Plugin mit Dienst kann ohne Token sein** - `"service": {"token": false}` (docs/plugins.de.md, *Ein Dienst ohne Token*): kein Token, kein `CA_API_URL` / `CA_API_TOKEN`, keine Token-Karte, kein Token-Schritt; ein altes Token wird beim Update widerrufen. Es bleibt ein Plugin (Start / Stopp, Debug, Freigabe, Einstellungen, Downloads, Seiten). Was nur mit Token geht (Anbindungsdatei mit `{token}`, Bundle mit `connection_file_to`, `token_header`, Kacheln, `value`- / `service_writable`-Einstellungen, ein Anleitungsschritt vom Typ `token`), wird beim Einlesen abgewiesen. - Dazu: der `default` eines Schalters darf `true` / `false` sein; `downloads` haben `l10n` (label, note); die Doku sagt zu, dass *Öffnen* `pages[0]` öffnet, und beschreibt jetzt richtig, dass Downloads mit `place: settings` in der Karte *Dateien fürs Auto* stehen (der alte Text sagte das Gegenteil).

## 0.5.34 Beta
- **Einstellungen → Auto im neuen Look** - *Foto und Video* (für die Startseite, als Foto des Autos, Video-Hintergrund) und *Sichern & verwalten* (sichern, archivieren, löschen) sind Unterfenster mit Kopfleiste, einer Erklärung oben und dem Knopf unten rechts; *Home-Assistant-Entitäten* hat eine kürzere Überschrift.
- **Reichweite auf dem Dashboard** - worauf die Reichweite beruht und wann das Auto sich zuletzt gemeldet hat, stehen in EINER Zeile (*noch ca. 14,0 L übrig · laut Fahrzeug* links, *zuletzt: 24.11 14:26* rechts); auf einem sehr schmalen Handy rutscht der zweite Teil darunter.
- **Eine Erklärung je Fenster** - oben in einem Fenster steht EIN Satz mit dem Info-Symbol. *Konto & Login* (die strengen Regeln gehören dazu, wenn sie gelten), *Web-App für ein Auto*, *Benachrichtigungen für dich* (er nennt die https-Adresse), *Online-Dienste* und *Sicherung* hatten zwei; ebenso das Installieren eines Pakets (*Erlauben*), die Paket-Beschreibung, *Dateien fürs Auto* und der Token-Schritt der Einrichtung. Ein Zustand wie *Braucht eine Adresse unter System* hat eine eigene Zeile mit dem Warn-Symbol. Die UI-Prüfung schlägt bei einer zweiten Erklärung an; die Regel steht im Design-Buch.
- **Gesperrte Anmeldungen** - *Nichts ist gesperrt.* ist der zentrierte leere Zustand mit Symbol.
- **Ein Schalter am Ende einer Karte** (*Sanfter Tipp bei der unteren Leiste*) steht in der Mitte zwischen seiner Linie und dem Rand der Karte (unten war mehr Luft); die UI-Prüfung misst es.
- **Screenshots** - die Einstellungen (Auto, Benutzer, System) und das Dashboard in der Dokumentation zeigen den neuen Look.

## 0.5.33 Beta
- **Fenster mit Kopfleiste** - die Beschriftung jedes Unterfensters ist jetzt eine Kopfleiste in der Farbe der Fensterkontur (volle Breite, helle Schrift, das Symbol in der Hauptfarbe); Design-Buch und UI-Prüfung messen sie.
- **Kilometerstand-Widget** - die Darstellung *Kachel* heißt jetzt *Text* und ist die Voreinstellung (*Walzen* und *Zählwerk* bleiben zur Wahl).
- **Plugin-Listen: Auswahlzellen und alte Werte** - für Plugin-Autoren: `value_options` macht die Zelle `value` einer `list`-Zeile zu einer Auswahl (die gespeicherte Zeile bleibt `name | value`, der Dienst bekommt den Wert weiter als Text; eine ältere App zeigt ein Textfeld). Eine gespeicherte Zelle, die nicht mehr zu ihrer Spalte passt (ein alter Text in einer Datums-, Zahlen- oder Auswahlspalte), wird als *alter Wert* gezeigt und bleibt gespeichert - sie wird nie geleert oder beim nächsten Speichern verworfen. Ein neuer Eintrag, der nicht passt, wird weiter abgelehnt. Siehe `docs/plugins.de.md`.
- **MCP: die Seiten von Integrationen** - neue Werkzeuge `list_pages`, `list_page_entries`, `add_page_entry`, `update_page_entry` und `delete_page_entry`. Claude kann die Seite *Coding* lesen und - mit Schreibzugriff - die Notizen einzelner Bits ausfüllen und Bits gruppieren. Zugangscodes werden nie gezeigt oder angenommen, und das Original einer Codierung bleibt, sobald es geschrieben ist. Siehe `docs/mcp.de.md`.
- **Einrichten** - dasselbe Wort auf dem Knopf der Plugin-Kachel, auf ihrer Einstellungskarte und in der Überschrift der Einrichtung (ein Plugin kann es weiter selbst benennen).
- **Klarere Texte** - die Regel für wenig Tank / Batterie fragt *Wann melden?* (nach Füllstand oder Reichweite), der Google-Hinweis und die Grenze der Quellen sind besser formuliert, und jeder Menüpfad nutzt denselben Pfeil (→).
- **Behoben** - eine Änderung eines Eintrags über die Plugin-API schaltet einen gespeicherten Schalter nicht mehr wieder ein (eine gespeicherte 0 zählte als angehakt).

## 0.5.32 Beta
- **Kacheln auf dem Dashboard** - ein kurzer fester Status wie „Alles in Ordnung" in den Kacheln *Sicherheit* und *Service* bricht am Handy jetzt an der Lücke um und wird nicht mehr mitten im Wort getrennt („Ord-/nung"); lange Titel (ein Termin, eine Aufgabe) behalten die Silbentrennung.

## 0.5.31 Beta
- **Fenster sehen überall gleich aus** - eine Karte mit mehreren Bereichen besteht aus gerahmten Unterfenstern mit einem Symbol in der Hauptfarbe vor jeder Überschrift und festen Abständen; jede Linie eines Fensters läuft von Rand zu Rand und berührt nie ein Feld; jedes Fenster der Einstellungen beginnt mit einer kurzen Erklärung (Info-Symbol, ein Satz), und die Knöpfe, die speichern, stehen unten rechts.
- **Einstellungen → Benutzer** - Zugangsdaten, Passkeys, Passcode und Benutzer in Unterfenstern; *Verwalten*, *Benutzer hinzufügen* und der Passcode öffnen als Popup statt in der Zeile aufzuklappen; „Noch nichts da" ist ein kompakter, mittiger Zustand mit *Anlegen*-Knopf; *Startseite bestimmen* und *Aussehen & Bedienung* sind eigene Fenster; die Web-App-Links sind flache Zeilen.
- **Benachrichtigungen je Auto** - unter *Einstellungen → Benutzer* hat jedes Auto einen Reiter (das Auto, mit dem du arbeitest, ist zuerst offen, bei vielen scrollen die Reiter zur Seite) und zeigt nur die Meldungen, die dieses Auto wirklich liefern kann; der letzte Reiter, *Weitere Autos*, ist das, womit ein später hinzugefügtes Auto startet; die Meldungen, die zu keinem Auto gehören (*Allgemein*), haben ein eigenes Fenster. Der Hinweis zu https ist jetzt ein kurzer Satz ohne Adresse und ohne Link.
- **Einstellungen → System** - *Extern von HA erreichbar* in zwei Schritten (der Port im Netzwerk, dann die https-Adresse für Benachrichtigungen und die Web-App); die Sensoren für Home Assistant, Online-Dienste, Navigation, MCP-Zugriff und Region sind mit der Erklärung oben neu aufgebaut; *Neuinstallation des Systems* statt „Auf Werkseinstellungen zurücksetzen".
- **Plugins → Anbindungen am Handy** - pro Plugin eine Standard-Karte mit flachen Zeilen (keine gerahmten Kacheln), die geöffnete Zeile ist eckig in der Farbe der Linien markiert, das Signal-Filterfeld ist weg und „Noch keine Signale" ist der kompakte leere Zustand.
- **Korrekturen** - die kleinen roten Knöpfe behalten am Handy ihr Wort; eine Linie berührt nie ein Feld; Linien zwischen Schaltern sind in jedem Unterfenster wieder da.

## 0.5.30 Beta
- **Benachrichtigungen** - auf einer Seite, die nicht über deine https-Adresse geöffnet ist (zum Beispiel die Home-Assistant-App zuhause, die ihre http-Adresse nimmt), sagt die Karte jetzt, wo die Seite gerade geöffnet ist, und bietet deine gespeicherte https-Adresse als Link an; sie liest sich nicht mehr, als wäre keine https-Adresse gespeichert. Auf so einer Seite sind der Schalter und der Testknopf jetzt wirklich ausgeblendet (sie blieben sichtbar, obwohl der Schalter nicht funktionieren konnte).

## 0.5.29 Beta
- **Plugins können mehr** - eine Einstellung kann von mehreren anderen ein- oder ausgeblendet werden (`show_if` mit `not`, `in`, `not_in`, `has`, zusammengesetzt mit `any` / `all`); eine Spalte einer Liste kann eine Zahl, ein Datum oder eine Auswahl sein, und ein Dienst bekommt Zahlen als Zahlen; ein Wert kann eine gespeicherte Zeit in der Zone des Systems zeigen und vor bekannte Texte einen grünen, gelben oder roten Punkt setzen. Pakete, die nichts davon nutzen, bleiben unverändert.
- **Plugins mit Dienst** - solange du den Dienst nicht freigegeben hast, werden die Knöpfe, die ihn aufrufen, die Seiten, die er liefert, und seine Downloads nicht angeboten (die Einrichtung und *Prüfen und freigeben* bleiben).
- **Zurück und Seitenleiste in Plugins** - in einem Plugin oder einer Integration führt *Zurück* zur Liste, aus der man kam, und am Tablet oder Computer bleibt dieser Eintrag auf jeder Seite des Pakets markiert; eine Seite mit eigenem Eintrag in *Weiteres* (wie *Coding*) lässt ihn markiert und führt zurück nach *Weiteres*.
- **Coding-Seite** - der aufgeklappte Byte-Editor passt auf jeden Bildschirm (er war breiter als ein Handy), die Bytes bilden ein gleichmäßiges Raster, Felder haben 16 px, damit iPhone-Safari nicht zoomt, es gibt keine Drehpfeile über Zahlen, und Bytes sind per Tastatur erreichbar.
- **Kilometerstand im Fahrzeugpass** - der Stand wird in einem Feld oben in der Karte *Kilometerstände* eingetragen (tippen oder aus einem Foto lesen), nur solange niemand den Kilometerstand meldet; das Dashboard zeigt das Zählwerk nur einmal.
- **Am Handy** - die Reiterleiste von Plugins und Integrationen passt auf den Bildschirm (nur der offene Reiter zeigt sein Wort).
- **Startseiten-Video** - lehnt der Video-Player des Handys die Adresse des Videos ab, obwohl die Datei in Ordnung ist, lädt die Seite die Datei selbst und spielt sie aus dem Speicher ab; lässt sich ein Video wirklich nicht abspielen, nennt ein Tipp, was der Server geliefert hat.
- **Benachrichtigungen** - ein Auto bietet nur die Meldungen an, die es wirklich liefern kann (keine Reifendruck-Meldung ohne Reifendrücke, keine Meldung für offene Türen ohne Türdaten); was eingeschaltet ist, bleibt sichtbar.
- **Ladevorgänge** - die Dauer eines Vorgangs steht in der Sprache der Seite.
- **Doku** - Anleitung, Design-Buch und Plugin-Doku auf Deutsch und Englisch auf den neuen Stand gebracht; neue Screenshots.

## 0.5.28 Beta
- **Einstellungen und Listen aufgeräumt** - *Einstellungen* öffnet beim Auto, die Karten jedes Einstellungs-Reiters gleichen sich in zwei Spalten von selbst aus, *Sortieren* ist von den Seiten Integrationen und Plugins verschwunden, die Passkey-Liste und die Anmeldedaten brechen nicht mehr Buchstabe für Buchstabe um, der Benutzer hat ein Fahrer-Piktogramm, die Web-App jedes Autos hat *Öffnen* (in einer neuen Seite) statt *Kopieren*, und die *Über*-Seite hat die Zeile *Gemacht von* verloren. Listen laden 5 Einträge auf einmal (5, 10, 25, 50 oder 100 wählbar).
- **Kilometerstand** - die Kilometerstände im Fahrzeugpass sind eine richtige Gruppe im Design der anderen, laden in Teilen wie jede Liste und erscheinen nur, solange niemand den Kilometerstand für das Auto meldet (ein Plugin oder eine Home-Assistant-Entität); das Aussehen *Zählwerk* im Dashboard steht in einer Kachel mit den Sechs-Monats-Balken wie die anderen beiden; das Tacho-Foto liest auch eine Zahl mit einem falsch gelesenen *km* dahinter und gibt Zahlen mit sechs oder sieben Stellen etwas mehr Gewicht.
- **Meldung bei wenig Tank / Batterie** - du wählst EINEN Weg je Auto, einen Stand oder eine Reichweite, in einem Feld.
- **Plugin-Protokoll** - jedes Plugin hat in seinen Einstellungen (Reiter *Allgemein*) einen Schalter *Protokoll* für 1, 3 oder 7 Tage ab dem Einschalten; danach geht er von selbst aus. Die Plugin-Protokolle unter *Einstellungen → System* sind weg.
- **Am Handy** - die Coding-Seite (Steuergeräte, Original- neben aktueller Codierung) passt auf einen Handy-Bildschirm; eine lange Hex-Zeile scrollt in ihrem Kasten.

## 0.5.27 Beta
- **Plugins: mehr Freiheit und ein aufgeräumteres Menü** - Knöpfe und Downloads können im neuen Reiter *Allgemein* der Einstellungsseite stehen (`place`) statt in der einen Zeile der Kachel und erscheinen nur, solange eine Bedingung gilt (`when`: Einrichtung fertig oder offen, ein Token, eine Einstellung gefüllt oder gleich einem Wert, ein Paket herausgegeben); ein Plugin sagt, wann seine Einrichtung als fertig zählt (`done_when`) und ob *Einstellungen* darauf wartet; ein Knopf kann einen Schritt des Einrichten-Ablaufs wieder öffnen. Der erste Reiter der Einstellungen heißt immer *Allgemein*: die Aktionen, das Verbindungs-Token (für Administratoren lesbar, jetzt bei jedem Plugin behalten), die Dateien fürs Auto mit ihren Versionen (*Bereit 1.4 · Auf dem Auto 1.2 · Update bereit*), wann jede zuletzt geladen wurde und ob die Einstellungen seitdem geändert wurden.
- **Plugins ohne Token** - ein Plugin, das nie meldet (eine Verbindungsdatei nur mit Einstellungen, oder `setup.token: false`), bekommt kein Token: Die Anleitung lässt den Token-Teil weg, und es gibt keine Token-Karte; sein Paket kommt gleich aus dem Reiter *Allgemein*. Versionen wie `v8`, `Build 7` oder `V1.23` werden an ihren Zahlen verglichen.
- **Eine Installationsseite, die sagt, was ein Plugin tut** - bevor es installiert wird, listet die Seite, was das Plugin sendet, liest, anbietet und mitbringt (gelesen aus seiner Beschreibung, oder *sendet nichts*), und endet mit *Verbieten* und *Erlauben*.
- **Plugin-Listen und Dienst-Routen** - eine `list`-Einstellung kann bis zu drei weitere Zellen je Zeile haben (`columns`), Zellen und Werte bis zu 500 Zeichen (ein längerer Text wird mit einer Meldung abgelehnt, nie gekürzt); eine öffentliche Route kann das Token des Plugins in einem Kopf verlangen (`routes[].token_header`), die App antwortet selbst mit 401; abgewiesene Aufrufe stehen im Plugin-Protokoll.
- **Die Plugin-Kachel läuft nie über** - die Leiste zählt auch die Downloads: erst Symbole, der Hauptknopf wird mit "..." gekürzt, eine zweite Zeile nur bei drei oder mehr zusätzlichen Knöpfen am Handy; eine Browser-Prüfung misst es auf jeder Seite.
- **Meldung bei wenig Tank / Batterie, neu gebaut** - den Stand legst du je Auto unter *Einstellungen → Benutzer → Benachrichtigungen* fest (Prozent und / oder Reichweite). Du wirst einmal informiert, sobald das Auto einen Stand auf oder unter diesem Wert meldet, und erst wieder, wenn der Stand um einen Abstand darüber war (5 Prozentpunkte oder ein Fünftel der Reichweite): kein Warten auf einen Regel-Check, keine Wiederholung alle drei Tage, solange das Auto steht, kein Hüpfen. Der Text heißt *wird knapp* statt *fast leer*.
- **Design-Buch und Startseiten-Video** - Schalter stehen immer rechts in ihrer Zeile, eine feste Regel, die in einem echten Browser geprüft wird; ein Antippen des Startseiten-Videos nach einem abgelehnten Start ist ein echter neuer Versuch, und wenn es trotzdem nicht läuft, nennt eine kurze Zeile den Grund.

## 0.5.26 Beta
- **Plugins: neu gebaute Kachel, eigenes Protokoll, eigene Knöpfe** - *Deinstallieren* ist nur noch ein Mülleimer, jedes Plugin hat *Logs* (eine eigene Seite: alle Zeilen oder nur Warnungen und Fehler mit ihrer Anzahl, *Als Text laden*), *Einstellungen* und - bis es eingerichtet ist - *Einrichten*; ein Paket kann bis zu drei eigene Knöpfe hinzufügen, die eine Seite des Plugins öffnen oder eine Aktion seines Dienstes auslösen und die Antwort zeigen. Die Leiste entscheidet nach der Breite der Kachel und bricht nie um. Jedes Plugin hat sein eigenes Protokoll: Zeilen, beobachtete Aufrufe (*Verkehr*, der vorher je Auto gekürzt wurde) und Nutzung gehören einem Plugin, werden nur für es gekürzt und verschwinden beim Deinstallieren mit ihm - nichts von einem anderen Plugin.
- **Einrichten: ein freier Ablauf für jedes Plugin** - der `setup.flow` eines Plugins bestimmt die Schritte und ihre Reihenfolge: Text, Voraussetzungen (was die App prüfen kann, Einstellungen, die ausgefüllt sein müssen), ein Formular (Benutzername und Kennwort sind einfach Einstellungen), eine *Prüfung* (die App bittet den Dienst des Plugins, die Eingabe zu testen - OK oder ein Fehlertext; nichts Falsches wird gespeichert; der Dienst darf Werte speichern, etwa ein erhaltenes Token), das Token (eine Möglichkeit, kein Muss), Dateien, eine Seite des Plugins und ein *Download* (der Dienst erstellt eine Datei wie eine ZIP genau für die Eingabe dieser Person). Ein Paket ohne Ablauf behält die drei festen Schritte. Die Doku (EN+DE) hat den Ablauf, die Struktur eines Plugins auf einen Blick und eine Checkliste zum Umbauen eines Plugins; `tools/check_plugin.py` nennt Knöpfe und Schritte, die die App verwerfen würde.
- **Plugin-Listen und Doku** - eine `list`-Einstellung kann vorbereitete Zeilen anbieten (`templates`: Auswahl und Knopf *Hinzufügen*), ein Minimum halten (`min_rows`) und mit Zeilen starten (`default`); `docs` behält seine Absätze und lässt sich je Sprache übersetzen; die Zeilen einer Liste werden mit dem Griff links sortiert (ziehen oder Pfeiltasten); die Längen aller Texte stehen in der Doku.
- **Startseiten-Video: auf das Bild wird gewartet** - ein Handy, das das Video sofort ablehnte (Stromsparmodus), bevor das Poster oder das letzte Bild angekommen war, fiel auf das Autofoto zurück und zeigte das Bild dann darüber; das Video wartet jetzt auf ein Bild, das unterwegs ist (höchstens vier Sekunden), und behält es.
- **Kilometerstand-Widget: ruhiger** - unter den Sechs-Monats-Balken zeigt das Widget nichts mehr (Schnitt pro Tag, Kilometer des Monats und der Weg zum nächsten Service entfallen; der Kilometerstand im Dashboard selbst zeigt den Weg zum nächsten Service weiter).
- **Für Betreuer** - die ganze Test-Suite läuft parallel (etwa 4 statt 6 Minuten), die Push-Sperre überspringt einen Stand, der schon bestanden hat, das CI bricht einen überholten Lauf ab und merkt sich seine Pakete, `tools/ci_wait.sh` verfolgt einen CI-Lauf ohne das GitHub-Limit, und die Browser-Prüfungen messen die Kachel eines Plugins, seine Log-Seite und die Einrichten-Seiten (zwei Demo-Plugins) bei 320, 375 und 1200 px.

## 0.5.25 Beta
- **Dashboard anpassen** - der Knopf heißt jetzt *Dashboard anpassen*; ein Tipp (oder Klick) auf die Seite neben den Widgets oder Escape beendet das Bearbeiten und speichert, was du geändert hast - nichts weiter zu drücken. Das Widget *Kilometerstand* hat drei Darstellungen (Walzen, Kachel, Zählwerk) und füllt seine Kachel, die Kachel *Termine* zeigt ihre Tageszahl in der Farbe ihres Zustands mit Wochentag und dem nächsten Termin, und eine überfällige Kachel ist rot wie überall. *Fahrzeugmeldungen* und *Braucht Aufmerksamkeit* lassen dich die Spalten wählen (automatisch, eine, zwei), in den Einstellungen des Widgets, wie das Aussehen des Kilometerstands.
- **Kilometerstand: tippen, fotografieren oder von einem Plugin melden lassen** - ein Tipp auf das Zählwerk dreht es zur Eingabe um; das Foto des Tachos wird auf deinem Server gelesen (zuerst der untere Teil, Tageszähler und Skalenzahlen werden ignoriert), ein Tankbeleg, der den Kilometerstand aufdruckt, füllt ihn ein, und ein Beleg wird mit anderem Layout noch einmal versucht, wenn das erste Lesen nicht aufgeht. Solange ein Plugin (oder ein Home-Assistant-Sensor) den Kilometerstand meldet, wird er nur gezeigt - das Dashboard hat dann kein Zählwerk, das Widget *Kilometerstand* ist von selbst an - und er gehört wieder dir, sobald das Plugin entfernt ist. Links `...#odometer` und `...#fuel-add` öffnen die Eingabe direkt; der Guide hat ein Kapitel *Schnell eintragen*.
- **Startseiten-Video: nie mehr ein leeres Feld** - nach einer längeren Pause startete das Video manchmal nicht (das Handy lehnte es ab, die Seite kam aus dem Hintergrund zurück) und die Startseite zeigte ein leeres Feld. Jetzt steht immer ein Bild, bis das Video wirklich läuft: das letzte Bild des letzten Besuchs (dauerhaft auf dem Gerät behalten), sonst das eigene Bild des Videos; es bleibt, wenn das Video nicht starten kann (ein Tipp spielt es wieder ab), und am Ende bleibt das Video auf seinem letzten Bild stehen.
- **Plugins -> Anbindungen ist eine zoombare Karte ALLER Kanäle** - jeder Kanal der Plugin-API, auch die offenen: mit dem Mausrad oder zwei Fingern zoomen, ziehen, einen Kanal anklicken für die Erklärung, die Verbindungen, den Rohwert und einen kleinen Verlauf mit Datum; auf dem Handy bleiben die Karten.
- **Auf dem Handy** - ein Tipp auf einen Eintrag öffnet nicht mehr das Datumsfenster darüber (der Cursor wird nur gesetzt, wo es eine Maus gibt), die Knöpfe eines Bearbeiten-Formulars brechen nie um (die Karte entscheidet, nicht das Fenster: *Löschen* wird zum Mülleimer, dann *Abbrechen* zum Kreuz), Service-Karten haben denselben Knopf *Bearbeiten* wie die anderen Listen, Tab-Leisten, die breiter als der Bildschirm sind, scrollen zum aktiven Tab und blenden den Rand aus, lange Wörter und Adressen bleiben bis zum kleinsten Handy (320 px) in ihrer Kachel, alles, was man antippt, ist mindestens 30 px groß, und Größen folgen deiner Sprache (*472,0 KB*).
- **Ein Look auf jeder Seite** - allein stehende Überschriften sind die Abschnittsbeschriftung des Design-Buchs (die Über-Seite hatte drei eigene Looks), der Abstand unter dem Letzten in einer Karte ist ihr Innenabstand (46 von 142 Karten hatten unten mehr Platz als an der Seite, darunter die Kachel Fahrzeugdaten live), Karten untereinander stehen 14 px auseinander (ein überzähliges schließendes Tag schnitt die rechte Spalte von *Einstellungen -> System* ab und ließ ein großes Loch), und die leisen Beschriftungen des hellen Designs sind lesbar. Die Sensor-Knöpfe in *Einstellungen -> System* drucken nicht mehr übereinander, und *kein MQTT-Broker gefunden* bricht in seiner Kachel um.
- **Gas und Benzin überall, schneller, aufgeräumter** - der CSV- und PDF-Export eines Autos mit zwei Kraftstoffen hat eine Spalte *Kraftstoff*, und Home Assistant bekommt die Sensoren für das Gas; die Kostenseite und die Home-Assistant-Werte eines Autos mit tausenden Ständen sind etwa dreimal schneller (jede Seite bleibt unter 76 ms mit 15 Autos und tausenden Zeilen je Auto); Mehrfach-Auswahlen sind Schalter-Zeilen; die Dokumente-Seite bietet *Öffnen* nur für eine Datei an, die da ist, und die Einheit der Wert-Kachel eines Plugins ist übersetzt.
- **Quellen und Robustheit** - eine Quelle lässt sich von selbst gegen die aktuelle App prüfen (ein wiederverwendbarer Workflow, ein Aufrufer-Beispiel, Doku und ein Test); seltsame Eingaben können keine Seite mehr zu Fall bringen, und ein Dienst kann nie eine Seite der App verdecken.
- **Für Betreuer** - Browser-Prüfungen messen die festen Regeln auf jeder Seite (Ausrichtung zur *Weiteres*-Liste, Abschnittsbeschriftungen, Knöpfe in einer Zeile und einer Höhe, Tippflächen, Namen und Beschriftungen, Text, der aus seinem Kasten läuft, der Raum in und zwischen Karten, seitliches Scrollen), ein Test prüft jede Seite auf überzählige Tags, `tools/perf_sweep.py` misst die Geschwindigkeit mit vielen Autos und Zeilen, ein roter CI-Lauf zeigt seine fehlgeschlagenen Tests als Annotationen, und die Roadmap ist aktuell.

## 0.5.24 Beta
- **Kilometerstand: tippen oder fotografieren** - ein Tipp auf den Kilometerstand im Dashboard (auch bei einem Auto ohne Stand) dreht ihn zur Eingabe um: Zahl tippen, den Tacho fotografieren oder ein Foto hochladen. Das Foto wird auf deinem Server gelesen (Texterkennung, nie gespeichert), mit dem letzten Stand verglichen und als Vorschlag mit Warnung gezeigt, wenn es nicht passt; gespeichert wird erst mit dem Haken. Eine Zahl unter dem letzten Stand oder weit darüber fragt erst nach ("Trotzdem speichern"). Auch der Fahrzeugpass hat ein kleines "Stand ändern" (wenn kein Plugin ihn meldet).
- **Kilometerstand als Zählwerk-Kasten** - der Kilometerstand im Dashboard ist ein dunkler Kasten mit dem Label darüber: die Ziffern laufen wie bei einem mechanischen Zähler von oben nach unten durch, ein Tipp irgendwo darauf dreht ihn zur Eingabe um (mit dem letzten Stand als Hinweis), ein Tipp daneben dreht zurück; der Kasten behält Breite und Höhe und folgt dem Design (auch dem hellen). Meldet ein Plugin den Kilometerstand, ist der Kasten fest - nichts zu bearbeiten. Das Kilometerstand-Widget hat ein drittes Aussehen, *Zählwerk* (derselbe Kasten ohne Umdrehen, ohne Kachelrahmen, folgt der Breite seines Platzes) neben *Walzen* und *Kachel*.
- **Alle Kilometerstände im Fahrzeugpass** - ein Abschnitt "Kilometerstände" zeigt jeden Wert des Autos (Stände, Tankungen, Service, Umbauten, Fahrten), markiert die, die nicht passen, und lässt einen falschen einfachen Stand löschen; er öffnet sich von selbst, wenn etwas nicht passt (das Dashboard weist darauf hin, die alte Adresse führt dorthin) und scrollt nach etwa zehn Zeilen. Es ist keine eigene Seite mehr.
- **Autos mit Benzin und Gas** - wähle in den Fahrzeugdaten einen zweiten Kraftstoff (Autogas oder Erdgas): jede Tankung sagt, welcher Kraftstoff es war (ein Beleg mit Autogas wird erkannt), die Liste zeigt ein Zeichen und die richtige Einheit, und jeder Kraftstoff hat seinen eigenen Durchschnittsverbrauch und seine Kosten je 100 km. Der Verbrauch des ersten Kraftstoffs ändert sich durch Gas-Tankungen nicht. Home-Assistant-Sensoren und CSV-Export unterscheiden die Kraftstoffe noch nicht.
- **Meldungen auf Home schweben** - "Gespeichert" und andere Meldungen auf dem Dashboard (das keinen Kopf hat) erscheinen als kleine, undurchsichtige Kachel, die oben hereinschwebt und nach ein paar Sekunden von selbst geht (ein Tippen schickt sie weg). Die Sortierleiste der Navigationsliste zeigt bei festen Zeilen ein Schloss und bei ausgeschalteten eine leere Leiste. Bei der Fahrzeugauswahl zeigt die Seitenleiste nur noch das Logo.

## 0.5.23 Beta
- **Plugins -> Anbindungen** - eine visuelle Karte aller Anbindungen aller Plugins: Plugins | Plugin-API | Integrationen, eine Linie je Plugin und Bereich in der Farbe des Plugins (durchgezogen = sendet, gestrichelt = liest), grüne / gelbe Punkte für die Aktualität, eine kurze Erklärung je Integration (und ob sie an Home Assistant geht). Klicke ein Plugin, eine Integration oder eine Linie, um die Signale mit dem letzten Wert, seiner Uhrzeit und den letzten zehn Werten zu sehen; ein Klick auf ein Signal zeigt den Rohwert (nur Administratoren). Auf dem Handy ist es eine Karte je Plugin mit einer Kachel je Integration (die Signale öffnen sich unter der Karte); Integrationen, mit denen niemand spricht, klappen weg, und die Erklärungen stehen nur im Detail. Die App merkt sich die Aufrufe selbst (am Plugin ist nichts zu ändern) und bleibt auch bei vielen Anbindungen leicht: eine Linie je Plugin und Bereich, ein begrenzter Verlauf, Signale werden erst beim Öffnen geladen.
- **Reiter auf der Einstellungsseite eines Plugins** - ein Plugin kann zwischen seinen Einstellungen ein `tab`-Element setzen (`{"type": "tab", "id", "label", "icon"}`, übersetzbar): jede Einstellung danach gehört zu diesem Reiter, Einstellungen vor dem ersten Reiter bilden *Allgemein*. Beim Wechseln geht nichts verloren (ein Formular, ein Speichern); nach einer falschen Eingabe öffnet sich der Reiter mit dem Fehler. Mit Reitern liegen Einrichtungsanleitung, Dateien, Token, Anbindungsdatei und Deinstallieren unter dem ersten Reiter. Ohne `tab` ändert sich nichts. Bis zu 8 Reiter, sie zählen nicht zu den 40 Feldern.
- **Listen in den Einstellungen eines Plugins lassen sich sortieren** - jede `list`-Einstellung (zum Beispiel Nachrichten-Feeds mit Name und Adresse) bekommt je Zeile Pfeile nach oben / unten; die angezeigte Reihenfolge wird gespeichert und an den Dienst des Plugins weitergegeben. Gilt für jedes Plugin, das schon eine Liste hat, am Plugin ist nichts zu ändern.
- **ein Sortiergriff überall** - Zeilen, die man ordnen kann, haben jetzt eine Leiste links (so hoch wie die Zeile, mit den Punkten darin): mit Maus oder Finger ziehen, oder darauf die Pfeiltasten nutzen. Er ersetzt die Pfeile hoch / runter in den Navigations-Einstellungen, auf den Seiten der Integrationen (Einträge), in der Widget-Liste und bei den Listen-Einstellungen von Plugins. Die Reihenfolge wird beim Loslassen gespeichert. Es ist ein Baustein in den Design-Regeln; Pfeile zum Sortieren gibt es nicht mehr.
- **Einstellungen eines Plugins** - die Reiterleiste lässt sich seitlich wischen, zeigt einen weichen Rand und hält den gezeigten Reiter im Bild; bis zu 12 Reiter. Einstellungs- und Info-Seite geben keine Dateien mehr heraus: Anbindungsdatei, Dateien, Pakete und ihre Download-Karten sind weg (die Einrichtungsanleitung ist der eine Ort dafür). Die `downloads` eines Plugins (zum Beispiel das Protokoll des Autos) sind jetzt ein Knopf auf seiner Kachel unter *Verwaltung*. Neu, optional: `setup.title` (+ `l10n`) lässt ein Plugin seine Anleitung benennen (Knopf, Karte, Überschrift).
- **ein Look für leere Seiten und gleiche Ecken** - eine Seite, auf der noch nichts steht (Umbauten, Tankungen, Fahrten, Kostensicht, Teile, ...), zeigt dieselbe Karte mit Symbol und einem hilfreichen Satz; Gruppen im Fahrzeugpass ohne Eintrag werden nicht mehr gezeigt, die Ausstattungssuche nur, wenn es Merkmale gibt. Hinweise und Tab-Leisten haben jetzt dieselbe Ecke wie Karten und Listen (eine Regel, getestet), und der erste Block einer Seite beginnt auf einer Linie mit der ersten Karte der Weiteres-Liste (der Fahrzeugpass saß 14 px tiefer).
- **Plugins / Integrationen -> Quellen und Hinzufügen** nutzen dieselben Bausteine wie der Rest: eine Quelle ist eine Kachel wie ein Plugin (Symbol, Name und Adresse, Zustand, eine Zeile Knöpfe: Löschen links, Zugangsschlüssel rechts) in voller Breite; die Seite Hinzufügen zeigt die leere Karte, solange noch kein Paket bekannt ist.

## 0.5.22 Beta
- Home Assistant (MQTT) einfach gemacht: Der Hauptschalter blendet alles darunter aus, solange er aus ist, und ein neuer Schalter „MQTT von Home Assistant verwenden“ (standardmäßig an) blendet Host, Port und Zugangsdaten aus - sie erscheinen nur, wenn du ihn für einen eigenen Broker ausschaltest. Die Sensoren sind standardmäßig an, sobald ein Broker gefunden wird (neue und bestehende Installationen); ohne Broker passiert nichts, und die System-Seite sagt es. Eine Installation, die schon einen eigenen Broker nutzt, behält ihn.
- Viele weitere Sensoren in Home Assistant, nur mit echten Daten (keine leeren Sensoren): letzte Tankung (Datum, Menge, Preis), letzter Verbrauch, Kosten je 100 km, Tankkosten gesamt, Kosten dieses Jahr, Strecke diesen Monat und dieses Jahr, Tage / Strecke bis zur nächsten Aufgabe, Tage bis zum nächsten Termin (mit Titel), Strecke der letzten Fahrt, montierte Reifen. Fünf Schalter unter Einstellungen -> System wählen die Gruppen (Werte vom Auto, Wartung und Termine, Verbrauch und Tankkosten, mehr Statistiken - standardmäßig aus, Position). Jeder Sensor hat einen deutschen Namen, und „Service in“ / „Ölwechsel in“ haben jetzt klare Namen.
- Neue Knöpfe „Home Assistant prüfen“ (eine Testnachricht geht bis in Home Assistant, Schritt für Schritt, samt den vergebenen Entitäts-IDs) und „Sensoren neu aufbauen“ (neue Entitäts-IDs aus den jetzigen Namen und der Sprache; ein umbenanntes Auto wird von selbst neu aufgebaut). Das Handbuch erklärt, warum Home Assistant Entitäts-IDs behält.
- Einstellungen: Die Zeilen mit Schaltern „springen“ nicht mehr - jede Schalter-Zeile hat oben und unten denselben Abstand zum Text (ein Test prüft das). Navigationsliste: Seiten unter „Weiteres“ sehen nicht mehr ausgeschaltet aus; Integrationen haben einen Ein/Aus-Schalter auf ihrer Karte und keinen ins Leere führenden „Öffnen“-Knopf. Karte: Die Suche ist dieselbe Glas-Leiste wie die Navigationsleiste.

## 0.5.21 Beta
- Behoben: Ein Auto ohne Modell (oder Marke) erschien in Home Assistant nie unter MQTT, obwohl seine Nachrichten am Broker ankamen (zum Beispiel im MQTT Explorer): Home Assistant lehnt eine Discovery-Nachricht mit leerem Modell als Ganzes ab. Leere Werte werden jetzt aus jeder Nachricht weggelassen, sodass alle Sensoren und die Position eines solchen Autos erscheinen (ein Update genügt; die Sensoren erneut zu senden ist nicht nötig).
- Behoben: Die neue Karten-Seite zeigte in den Navigations-Einstellungen den rohen Text „tab.map“ statt ihres Namens; sie heißt jetzt überall „Karte“ / „Map“, und ein Test stellt sicher, dass jede Seite ihre Namen in beiden Sprachen hat.

## 0.5.20 Beta
- Neu: Beleg scannen beim Anlegen einer Tankung. Ein Foto des Tankbelegs wird auf deinem eigenen Server gelesen (Texterkennung, nichts geht ins Internet, das Foto wird nicht behalten) und füllt Datum, Menge, Preis je Einheit, Betrag, Tankstelle und Kraftstoff aus; die markierten Felder prüfst du, und die App prüft, ob Menge x Preis = Betrag ergibt.
- Neue Integration **Karte**: eine Karte über die ganze Fläche mit dem Auto und - wenn du es im Browser erlaubst - deinem eigenen Standort, einer Ortssuche und *Navigieren*. Ein Ziel geht an das Plugin des Autos, wenn es Navigation anbietet (neue optionale Plugin-Fähigkeit `navigate`, eine Ergänzung der Schnittstelle, siehe docs/plugins.de.md), sonst an einen Navigationsdienst - standardmäßig Google Maps, oder Apple Karten, Waze, Bing Maps, OpenStreetMap, Mapy.com, HERE WeGo, Yandex, Magic Earth, Sygic oder einen allgemeinen Android-Link (Einstellungen -> System -> Navigation). Bei einem neuen Auto aus.
- Home Assistant: Jedes Auto bekommt den Sensor „Letzte Benachrichtigung“, der alles zeigt, was die App dafür meldet, ohne dass jemand Benachrichtigungen eingerichtet haben muss, sodass eine Automation es als Push oder Sprache weitergeben kann (Schalter unter Einstellungen -> System, standardmäßig an). Die MQTT-Sensoren sind in einer NEUEN Installation jetzt standardmäßig an, wenn ein Broker gefunden wird.
- Behoben: Ein eigener (externer) MQTT-Broker ließ sich nicht verbinden - eine leer gelassene Add-on-Option kam als das Wort „null“ an und brachte den Start und die System-Seite durcheinander; die Adresse darf als `192.168.1.5`, `192.168.1.5:1883` oder `mqtt://host:1883` eingetippt werden, Port 8883 oder `mqtts://` ist verschlüsselt, und jede Installation hat ihre eigene Kennung. Die MQTT-Karte sagt jetzt, warum der Broker nicht erreicht wird.
- Plugins: kürzere Paketseite („Freigeben und installieren“ unten rechts), EIN Start/Stopp-Schalter und eine hervorgehobene Update-Zeile bei jedem installierten Plugin, echte Tabs auf der Info-Seite. Ein Plugin mit Einrichtungsanleitung bekommt sein Token NUR in Schritt 2 (neu, vorhanden oder behalten), und das Token ist in seinen Einstellungen wieder lesbar.
- Seiten: eine blasse Zählzeile unten auf Seiten mit vielen Einträgen, Links werden beim Darüberfahren nie unterstrichen, Meldungen zeigen ihren Text statt eines rohen Schlüssels, aufgeräumtes Design (zwei Arten von Tab-Leisten, rund 9 % weniger CSS), strengere Sicherheits-Header (auch HSTS über https), und das MCP-Handbuch sagt klar, dass MQTT für Claude nicht nötig ist.

## 0.5.19 Beta
- Tankstellensuche: Die Sortierung nach Preis und Entfernung ist jetzt ein kleiner runder Schalter mit zwei Symbolen oben rechts in der Karte statt einer zweiten Tab-Leiste.

## 0.5.18 Beta
- Tanken: eine neue Tankstellensuche - Preis groß links, Name und Adresse, Entfernung rechts, lange Namen brechen um, Umschalter zwischen Preis und Entfernung, geschlossene Tankstellen abgeblendet und nie als günstigste markiert, zehn Tankstellen mit einem Knopf für den Rest. Die Einleitung der Seite steht in der Info-Kachel, die zusätzliche Überschrift „Tanken (32)“ entfällt.

## 0.5.17 Beta
- Dokumentation und Screenshots sind neu und zeigen die ganze App: echte Karten (die Route einer Fahrt auf einer Karte in voller Breite im Format 16:9, der Standort des Autos), die eine Hinweis-Kachel, die einfache Tankstellensuche, Reifen mit ihren Sätzen und Umbauten. Die Handy-Bilder sind nicht mehr abgeschnitten. Eine Fahrt lässt sich per Link öffnen (?open=<id>). Jedes verlinkte Home-Widget zeigt oben rechts seinen Pfeil, die Symbole der Tabs sitzen näher an ihrem Text, und die Tankstellen-Karte hat gleichmäßige Abstände.

## 0.5.16 Beta
- Ein ruhigeres, einheitliches Design: eine Hinweis-Kachel unter jedem Seitenkopf (Info, Gespeichert, Warnung, Fehler), runde Symbolknöpfe im Seitenkopf, derselbe Abstand bei allen Abschnittsbeschriftungen, Symbole in jeder Tab-Leiste und Fahrtenkarten in voller Breite im Format 16:9. Tanken: neue, einfache Tankstellensuche (Kraftstoff vom Auto, 15 km, Preis und Entfernung), die Tankungen-Suche entfällt. Reifen: ein Satz pro Saison mit Pflicht-Namen, Schild-Symbol für den montierten Satz. Umbauten: Hinzufügen wie auf den anderen Seiten. Plugin-Token werden immer gemerkt und stecken in Sicherungen (Sicherungsdateien privat halten). Seiten von Paketen behalten die maximale Breite und bekommen einen Fuß. Barrierefreiheit: nur noch eine Überschrift der Ebene 1 pro Seite; Demo-Dokumente ohne Datei zeigen keinen Öffnen-Knopf mehr.

## 0.5.15 Beta
- Plugins können Straße und Ort mit der Position senden, die Namen des Autos ersetzen die Adress-Abfrage. Ein Tanken ohne Menge wird ein unfertiger Eintrag mit Push, und ein in kleinen Schritten gefüllter Tank zählt als ein Tanken. Neue Felder für den Ölwechsel, und die Werte des Bordcomputers (Verbrauch, Durchschnittstempo, Dauer) erscheinen an der passenden Fahrt. `GET /api/v1` nennt die neuen Fähigkeiten in `features`.

## 0.5.14 Beta
- Einrichtungsanleitung für Anfänger: Schritt 2 hat drei Token-Boxen (gespeichert, vorhanden, neu) mit einer Auswahl und einer Zurück/Weiter-Zeile, ohne Einstellungsblock, wenn das Plugin keine nennt. Schritt 3 zeigt die Pakete des Plugins als gleich große Download-Boxen, ohne eigenen Download der Anbindungsdatei, wenn ein Paket sie enthält.

## 0.5.13 Beta
- Plugins bekommen Freiraum, ihre Einrichtung selbst zu gestalten (alles optional): die Einrichtungsanleitung kann nur die Einstellungen zeigen, die ein Plugin je Schritt nennt, Schritte hinzufügen, die eine Seite des Plugin-Dienstes öffnen, und ein Plugin kann eine eigene Einstellungsseite benennen.
- Neuer Feldtyp „value“ (ein Wert, den nur der Dienst des Plugins setzt) und `GET` / `PUT /api/v1/vehicles/<id>/plugin-settings`, damit der Dienst eines Plugins seine eigenen Einstellungen lesen und ändern kann: nur Schlüssel, die das Paket mit `service_writable` markiert, Teil der Freigabe des Administrators, wie das Formular geprüft, protokolliert und begrenzt; `GET /api/v1` nennt `features`.

## 0.5.12 Beta
- Einstellungen: Sprache, Datum & Uhrzeit, Zeitzone und Einheiten & Währung sind EINE Karte „Region“; die neue Zeitzone (automatisch = die von Home Assistant, Sommer-/Winterzeit folgt) gilt überall, die Uhrzeit wird angezeigt. Die Seiten System, Auto und Benutzer bestehen aus zwei festen, gleichmäßig füllenden Spalten mit deutlich kürzeren Texten; die MCP-Karte zeigt nur den letzten Aufruf.
- Behoben: Zeiten in Plugin-Protokollen, Verkehr und „zuletzt benutzt“ wurden in UTC angezeigt und folgen jetzt der System-Zeitzone; die Wahl des Video-Hintergrunds lädt die Seite nicht mehr neu; Benachrichtigungen zeigen nie rohe Koordinaten als Ort.
- Plugin-Einrichtung: optional „Plugin-Token merken“ (Einstellungen > System > Sicherheit, standardmäßig aus) behält eine verschlüsselte Kopie des Tokens von Plugins mit Verbindungsdatei, damit die Einrichtung es wieder anbieten kann (nur Administratoren, nie in Sicherungen oder Protokollen).
- Plugin-API: angekündigte Änderungen erscheinen künftig in den Antworten (Header Deprecation / Sunset); die Doku enthält jetzt ein Versprechen „Stabilität und Kompatibilität“ für Plugin- und Integrations-Autoren.

## 0.5.11 Beta
- Behoben: das „letzte Signal“ springt nicht mehr auf den Moment des Neustarts. Ein unverändert erneut gesendeter Wert ist keine Neuigkeit, die Plugin-API nimmt `measured_at` (wann das Auto wirklich gemeldet hat), Werte aus Home Assistant tragen die Zeit von Home Assistant. Der Punkt daneben ist grün bei Kontakt (das Auto hat sich in den letzten 30 Minuten gemeldet) und rot ohne; die Zeit ist die letzte Meldung.

## 0.5.10 Beta
- Behoben: das Widget „Fahrzeugdaten live“ schnitt Beschriftungen und Werte ab, wenn das Auto lange oder viele Werte meldete; die Spalten richten sich jetzt nach dem Platz, Beschriftungen und Werte brechen um, nichts wird abgeschnitten.

## 0.5.9 Beta
- Das Wort „Assistant“ im Namen steht in der Hauptfarbe des Designs (Seitenleiste, Über, Anmeldung); der Slogan bleibt grün.
- Eigene Farbe: ein Helligkeits-Regler unter dem Farbkreis; egal welche Farbe, sie bleibt sichtbar (3 : 1) und als Text lesbar (4,5 : 1) auf ihrem Design – eine helle Farbe wird auf dem hellen Design abgedunkelt, eine dunkle auf dem dunklen aufgehellt (Farbton bleibt).

## 0.5.8 Beta
- Dashboard-Widgets mit einheitlichem Aussehen (Symbol und Titel links, Notiz oder Pfeil rechts, höchstens eine Zeile); Diagramme behalten ihre Form, Status-Chips rechts; Fahrzeugdaten live als schlanke Zeilen mit dem letzten Signal des Autos; kompaktes Standort-Widget („hier steht / fährt dein Auto“).
- Termine in einer kompakten Spalte mit Bearbeiten-Knopf je Termin (Kommende / Abgeschlossene); Zusatzarbeiten ohne vorgegebene Arbeiten, passende Symbole, Zurücksetzen im Bearbeiten; Umbauten nach Jahr mit Summen; Teile & Einkäufe als Kassenzettel; Dokumente als Karten mit Bearbeiten (Titel, Kategorie, Datum, gültig bis, Notiz).
- Neue Einstellung Datum & Uhrzeit (Datumsreihenfolge, 12 / 24 Stunden), überall verwendet; „Auswertung“ heißt jetzt „Kostensicht“.
- Updates: optional einmal am Tag ein Blick auf ein neues Car Assistant und auf Paket-Updates; der Punkt am Fuß der Seitenleiste wird gelb und nennt den Grund.
- Integrationen haben keinen Ein/Aus-Knopf mehr (installieren / deinstallieren), Listen lassen sich sortieren; GitHubs Stundenlimit wird als solches gemeldet, nicht als falscher Zugangsschlüssel.
- MCP: neue Lese-Werkzeuge (Plugins, Dokumente, Laden, Reifen, Einstellungen) und Werkzeuge, um ein Auto zu vervollständigen (Fahrzeugdaten, Dokumente, Reifendruck).
- Schnellere Ausstattungsliste im Fahrzeugpass und schnellere Umbauten, ruhigeres Logo, Name und Slogan immer eine Einheit (auch in der Seitenleiste), Schalter-Zeilen mit Linien oben und unten, weichere Farben in der Fahrten-Auswertung, nie veraltete Stile.

## 0.5.7 Beta
- Reifen: die Bearbeiten-Seite sieht genau wie die Ansicht aus (Name, Größen vorne / hinten, die vier Drücke, eingelagert bei, Notizen) mit Speichern unten rechts bei jedem Satz; DOT / Alter und der Name der Hinterachse sind als Felder weg (was dort stand, steht jetzt in den Notizen).
- Die vom Auto gemeldeten Drücke stehen unter dem Etikett als "vom Fahrzeug erhalten am <Datum>" und fehlen ganz, wenn das Auto keine meldet.
- Knöpfe unten in einem Block haben eine Größe und stehen auf einer Zeile.

## 0.5.6 Beta
- Behoben: der Seitenwechsel zwischen Einstellungen und einem Auto blitzt, wackelt und spielt seine Animation nicht mehr doppelt (sofort, auch in der installierten Web-App); auf Bildschirmen von 760 bis 1000 px zeigt Weiteres seine Liste, statt den Fahrzeugpass ohne Weg zurück zu öffnen.
- Die Spalten des Fahrzeugpasses laufen jeweils für sich weiter (keine Lücke unter einer kurzen Gruppe).
- Einstellungs-Reiter: Auto, Benutzer, System (Auto ist die Startseite); Listen können 4 Einträge auf einmal laden.

## 0.5.5 Beta
- Benachrichtigungen sind jetzt ein System pro Person unter Einstellungen > Benutzer: Auto wählen, jede Art von Meldung ein- oder ausschalten (Ja / Nein), die Vorgabe für neue Autos, allgemeine Meldungen (neue Plugin-Versionen), alle Geräte an einer Stelle; unter Auto und System gibt es dazu nichts mehr, und dieselbe Meldung geht nur einmal raus.
- Tanken wird am Tankstand und Laden an der Batterie erkannt (Zeit, Stände, Leistung, Kosten, Preis je kWh, Ladeverlust, 90-Tage-Zusammenfassung); ein unfertiger Eintrag mit Ergänzen-Knopf wartet auf die Rechnung.
- Tanken-Seite: ein Zahnrad öffnet alle Einstellungen zu Tankstellen und Preisen (Quellen, Schlüssel, Startwerte); Österreich ist als Preisquelle dabei.
- Reifendruck: jeder Satz zeigt ein Etikett wie im Auto, kompakter; das Standort-Widget hat keine leere Straßenzeile mehr und einen größeren Ort.
- Ortsnamen: eine größere Offline-Liste (172.000 Orte) mit deutschen Namen.
- Runde Ja/Nein-Schalter in den Einstellungen (ein gemeinsamer Baustein); Sensoren in Home Assistant: der eigene Broker (optional) klappt weg, und der Schalter speichert von selbst.
- Deutsche Einheit Tage bei den Home-Assistant-Sensoren; aktualisierte Abhängigkeiten (FastAPI, pypdf und mehr).

## 0.5.4 Beta
- Ortsnamen kommen aus einer Offline-Liste der Städte der Welt (GeoNames, CC BY 4.0): weltweit, nichts wird gesendet; Nominatim nur bei eingetragener Adresse. Spritpreise: eine offene Anbieter-Schnittstelle (eine JSON-Datei pro Land, docs/fuel-providers.md), Frankreich ist dabei; Tankerkönig und OpenStreetMap bleiben. Abhängigkeiten und CI-Actions aktualisiert.

## 0.5.3 Beta
- Karte und Daten: der Kartenhinweis lautet überall © OpenStreetMap contributors mit Link; NOTICE nennt die optionalen Datendienste (Nominatim, Overpass, Tankerkönig) mit ihren Lizenzen; die Adresse für Ortsnamen lässt sich unter System > Karteninfos ändern (nur https).

## 0.5.2 Beta
- Einrichtungsanleitung, Schritt 3: nur noch die ZIP-Downloads (Installieren / Entfernen) mit einem gemeinsamen Token-Feld; die einzelne Anbindungsdatei ist zugeklappt; die Texte eines Bundles lassen sich übersetzen (l10n).

## 0.5.1 Beta
- Plugins: ein Bundle kann in Schritt 3 der Einrichtungsanleitung die Anbindungsdatei (mit dem Token) enthalten - ein ZIP zum Installieren, eines zum Entfernen, nichts mehr von Hand kopieren (nie gespeichert, nur Administratoren). Die Demo-Seite ist aufgeräumter.

## 0.5.0 Beta
- **0.5.0 Beta:** die Beta-Phase beginnt - die öffentliche Testversion. Neu seit der Alpha: Einstellungen in drei Ebenen (Benutzer, Auto, System), Benachrichtigungen und Web-Apps je Auto, MCP-Zugriff für Claude (ein Schalter, ein Schlüssel), die Fahrten-Auswertung und die Kostenseite, das eigene Design und Icon eines Autos. Dokumentation und Screenshots aller Seiten sind mit dieser Version erneuert; bitte ausprobieren und melden, was dir auffällt (siehe CONTRIBUTING).

## 0.4.20 Alpha
- **Web-App, Abstand oben 30 px** (eine Zahl: --app-gap).

## 0.4.19 Alpha
- **Web-App, Abstand oben 28 px:** die weiche Unschärfe, die iOS über die Statusleiste legt, berührte bei 18 px noch die Oberkante von Titel und Kennzeichen; die Seite hält jetzt 28 px (eine Zahl: --app-gap).

## 0.4.18 Alpha
- **Web-App, Abstand oben wieder auf einem sicheren Wert:** die Seite hält wieder 18 px Abstand unter der Statusleiste (es waren 4 px, und sie fiel in die weiche Unschärfe, die iOS über den Bereich der Statusleiste legt). Der leere Streifen unter dem Titel bleibt entfernt. Der Abstand ist eine einzige Zahl im Stylesheet (--app-gap), falls noch ein Schritt nötig ist.

## 0.4.17 Alpha
- **Connector, sicher und einfach:** die Schlüssel-Seite sagt jetzt genau, welchen Eintrag man in Claude wählt (*Benutzerdefinierten Konnektor hinzufügen* / *Add custom connector*, nicht einen der fertigen) und dass der Dialog nur zwei Felder hat, Name und URL. Neue Wahl in der MCP-Kachel: *Schlüssel in der Adresse erlauben* (an = einfachster Weg, nur Name und Adresse; aus = der Schlüssel muss in einem Authorization-Header kommen und bleibt aus Proxy-Protokollen). Die App selbst schreibt nie ein Zugriffsprotokoll, der Schlüssel steht also nie in ihrem eigenen Log.

## 0.4.16 Alpha
- **Connector-Anleitung, einfacher:** die Schlüssel-Seite führt jetzt mit dem einfachsten Weg - Name und die Adresse, die den Schlüssel schon enthält, alles andere bleibt leer. Der Header-Weg (schlichte Adresse plus Authorization-Header) steht als zweite Kachel und ist als der sicherere für Dialoge mit einem Request-Header-Feld gekennzeichnet.

## 0.4.15 Alpha
- **Web-App, kein leerer Streifen oben:** in einer installierten Web-App (Home-Bildschirm) beginnt jede Seite jetzt direkt unter der Statusleiste - der zusätzliche Abstand über dem Titel entfällt, und ein Titel ohne zweite Zeile (der Autoname ist dort ausgeblendet) ist nur noch so hoch wie der Titel selbst. Vorher hatte ich nur den Autonamen und das Wechselzeichen entfernt; das hier ist der fehlende Teil.

## 0.4.14 Alpha
- **MCP, einfacher: ein Schalter, ein Schlüssel.** Die Stufe (Aus / Lesen / Lesen und schreiben) ist die einzige Einstellung und gilt für das ganze System; es gibt einen Zugriffsschlüssel - einmal *Zugriffsschlüssel erstellen*, später *Schlüssel erneuern* (ein neuer entsteht, der alte gilt sofort nicht mehr) oder *Löschen*. Die Stufe je Schlüssel und die Schlüsselliste entfallen; ein vorhandener Schlüssel funktioniert weiter, bis du ihn erneuerst.

## 0.4.13 Alpha
- **Werte zum Kopieren als Felder:** die Seite des Zugriffsschlüssels (Schlüssel, Name, Adresse, Header-Name und -Wert) und die Kachel *Web-App für ein Auto* zeigen jeden Wert in einem schreibgeschützten Feld mit eigenem *Kopieren*-Button - ein Tipp markiert alles. Die Web-App-Adressen sind jetzt deine eigene https-Adresse (nie der Pfad des Home-Assistant-Panels); ohne gespeicherte Adresse sagt die Kachel, dass sie zuerst gespeichert werden muss. Die Schlüssel-Seite erklärt außerdem Schritt für Schritt, wie man den Connector in Claude hinzufügt, und bietet den Schlüssel in der Adresse für Connector-Dialoge ohne Header-Feld an.

## 0.4.12 Alpha
- **MCP-Kachel, ordentlicher:** die Stufe, die Adresse für den Client, die Zugriffsschlüssel (mit Zähler), ein gerahmtes Formular *Neuer Schlüssel* und die letzten Aufrufe sind eigene Blöcke mit gleichem Abstand und feiner Linie dazwischen; die Adresse steht in einem eigenen Kasten.

## 0.4.11 Alpha
- **MCP, um Daten von überall zu vervollständigen:** ein neues Werkzeug *data_gaps* listet, was bei einem Fahrzeug fehlt (leere Fahrzeugfelder, Tankungen ohne Kilometerstand / Menge / Preis, Service ohne Kosten oder Kilometerstand, nie erledigte Aufgaben, Fahrten ohne Orte), damit Claude dich nach den Werten fragen und sie eintragen kann. Die Suche eines MCP-Clients nach einem OAuth-Server bekommt jetzt ein schlichtes 404 statt der Anmeldeseite. Die MCP-Seite erklärt, wie man es als Connector im Claude-Konto hinzufügt (Web-Chat, Desktop, Handy).

## 0.4.10 Alpha
- **Fahrten-Auswertung (Seite Fahrten):** eine neue Kachel mit Auswahl 30 Tage / 90 Tage / Jahr / Alle: Anzahl der Fahrten, Strecke, je Fahrt, Fahrzeit, Durchschnittstempo und die längste Fahrt; der Anteil Arbeitsweg / Privat / Geschäftlich; wie lang die Fahrten sind (Längenklassen in den angezeigten Einheiten); wann du fährst (Wochentag × Tageszeit als Heatmap); und der Fahrstil über alle aufgezeichneten Fahrten mit Zeitstempeln - starkes Bremsen je 100 km, Durchschnittstempo in Bewegung, Stillstandsanteil, Spitze.

## 0.4.9 Alpha
- **Benachrichtigungen je Auto (Einstellungen → Auto):** das Einschalten für ein Gerät geschieht jetzt im Reiter *Auto* jedes Autos - das iPhone / iPad / der Computer, den du benutzt, wird für dieses Auto eingeschaltet (ein Gerät kann mehrere Autos bedienen, und die Web-App eines Autos funktioniert genauso). *Benutzer* zeigt deine Geräte mit den Autos, die sie bedienen, und lässt sie entfernen; die Testnachricht wird im Reiter des Autos an dessen Geräte geschickt. **MCP:** die Stufe hat jetzt einen eigenen *Speichern*-Button.

## 0.4.8 Alpha
- **Home-Video verschwindet nicht mehr (iPhone):** wenn du Home verlässt, solange das Video noch läuft, und zurückkommst, zeigte die Seite bis zum erneuten Laden des Videos einen leeren Kasten. Jetzt wird ein Bild des Moments festgehalten und sofort gezeigt, und das Video läuft von dort weiter (ein Video, das schon zu Ende war, bleibt wie bisher auf seinem letzten Bild stehen).

## 0.4.7 Alpha
- **Web-App, mehr Platz oben:** in der eigenen Web-App eines Autos entfällt auf allen Seiten die Zeile mit dem Autonamen unter dem Seitentitel, jede Seite beginnt direkter (sie wiederholte nur, was die App ohnehin ist). Im normalen Browser ändert sich nichts.

## 0.4.6 Alpha
- **Weiteres, enger auf dem Handy:** der leere Streifen zwischen dem Titel *Weiteres* und der ersten Liste entfällt.

## 0.4.5 Alpha
- **Web-App, ruhiger:** in einer installierten Web-App (Home-Bildschirm) ist das kleine *Auto wechseln*-Zeichen neben dem Autonamen überall ausgeblendet - jedes Auto hat seine eigene Web-App; die Kachel *Diese App zeigt nur …* ganz unten unter Weiteres entfällt. Der Weg zurück zu allen Autos bleibt unter Einstellungen → Benutzer, in der Kachel *Web-App für ein Auto*, und erscheint nur, solange das Gerät ein Auto zeigt.

## 0.4.4 Alpha
- **Auto-Reiter und Sensoren, aufgeräumt:** Foto und Video brauchen keinen Speichern-Button mehr - die Wahl, was Home zeigt oder das Foto des Autos, wird sofort gespeichert; die drei Auswahlen des Video-Hintergrunds umbrechen ihre Erklärung in der Kachel, statt herauszulaufen (Handy: untereinander). In der Kachel *Sensoren in Home Assistant* (System): Speichern in eigener Zeile, darunter ein kurzer Text zu jeder der zwei Aktionen und dann eine Zeile mit den Buttons *Neu einlesen* (Home Assistant zur App: verknüpfte Sensoren wie Kilometerstand, Tank, Position) und *Neu senden* (App zu Home Assistant: alle Auto-Sensoren; ausgegraut, solange die MQTT-Sensoren aus sind).

## 0.4.3 Alpha
- **Einstellungen aufgeräumt:** das allgemeine App-Icon ist fest (keine Icon-Kachel mehr unter System), das Icon des Autos ist eine eigene Kachel ganz oben im Reiter Auto (vor Foto und Video); *Verknüpfte Sensoren neu einlesen* (und *Sensoren neu senden*) sind in die Kachel *Sensoren in Home Assistant* gewandert, die Kachel *Daten aktualisieren* entfällt; der Satz über die eine Farbe für alle ist am Farbrad entfernt.

## 0.4.2 Alpha
- **Einstellungen in drei Ebenen - Benutzer, Auto, System:** die Reiter heißen jetzt *Benutzer* (was persönlich ist), *Auto* (alles, was zu einem Auto gehört) und *System* (die ganze App). *Design* und *Region* sind Kacheln von System. Der neue Reiter *Auto* gilt für das Auto unter dem Titel (wechseln mit dem Schalter neben dem Namen) und enthält: Foto und Video (aus dem Fahrzeugpass verschoben), das eigene Design des Autos mit eigenem Farbrad, das Icon des Autos, die Home-Assistant-Entitäten, Benachrichtigungen für dieses Auto sowie Sichern / Archivieren / Löschen (als klare Zeilen neu angeordnet). Unter *Benutzer* wählst du je Auto, ob du überhaupt benachrichtigt werden willst, und wie; welche Ereignisse du zu einem Auto bekommst, stellst du auf dessen Auto-Reiter ein. Der Fahrzeugpass trägt kein Design, keine Entitäten, kein Foto und keine Sicherung mehr. Nebenbei behoben: eine Meldung nach dem Speichern ging bei Seitenadressen mit Anker verloren.

## 0.4.1 Alpha
- **Changelog-Links funktionieren in Home Assistant:** der Sprachlink und die Doku-Links in beiden Änderungsprotokollen sind jetzt vollständige Adressen, weil der Update-Dialog von Home Assistant das Protokoll ohne das Repository zeigt und die relativen Links in eine nicht öffnbare Seite verwandelt hat. Ein Test hält das so. Der Versionshinweis oben beschreibt das neue Schema.

## 0.4.0 Alpha
- **0.4.0 Alpha:** die App ist jetzt in der Alpha-Phase. Version und Stufe stehen in einer einzigen Datei (`release.json`) und werden mit `tools/release.py` überall eingetragen. Schema: Release.Features.Fehler – ein neues Feature erhöht die mittlere Zahl, eine Fehlerkorrektur die letzte. Die Seiten-Dokumentation und neue Screenshots folgen mit der Beta.
- **MCP-Zugriff (Einstellungen → System):** Claude Code (oder ein anderer MCP-Client) kann die Einträge deiner Autos lesen - und mit der höchsten Stufe korrigieren. Standardmäßig aus und nur mit Benutzer, gespeicherter externer https-Adresse und offenem Port einschaltbar; eigene Zugriffsschlüssel je Client (einmal angezeigt, als Hash gespeichert) mit der Stufe Lesen oder Lesen + Schreiben, die nie über der Stufe des Servers liegt; kein Weg über das Home-Assistant-Panel oder andere Webseiten; falsche Schlüssel werden ausgebremst und gesperrt, Aufrufe sind begrenzt und protokolliert. Werkzeuge: App-Info, Fahrzeuge, Fahrzeugdaten, Einträge, Kosten, Plugin-Logs, Eintrag anlegen / ändern / löschen. Siehe `docs/mcp.de.md`.

## 0.3.585
- **Links mit Anker bleiben an ihrer Stelle:** auf der Auswertung springen die Kategorie-Links der Ausgabenliste (Alle / Tanken / Service / Umbauten / Teile) nicht mehr nach oben – die Liste bleibt im Bild. Das gilt ebenso für jeden anderen Link mit Anker.

## 0.3.584
- **Web-App für ein Auto:** unter Einstellungen → Benutzer gibt es „Web-App für ein Auto“ mit einem Startlink je Auto. Diesen Link auf den Home-Bildschirm legen: Die App öffnet direkt dieses Auto und zeigt nur dieses – ohne Fahrzeugwechsel und ohne Liste der anderen (unter Weiteres holt ein Button auf diesem Gerät alle Autos zurück). Der Gültigkeitsbereich der Web-App ist jetzt die ganze App, so dass kein Link mehr den kleinen In-App-Browser des Handys öffnet – das war die seltsame, nicht klickbare Seite nach dem Fahrzeugwechsel.
- **Benachrichtigungen führen zur richtigen Seite:** eine Meldung zu einem Thema öffnet diese Seite des Autos (Termine, Aufgaben, Reifen, Fahrten); zu mehreren Themen die Übersicht des Autos. Ein Gerät, das die Benachrichtigungen in der Web-App eines Autos eingeschaltet hat, bekommt nur die Meldungen dieses Autos (weiterhin je Person und je Auto in der Auswahl); die anderen bekommen wie bisher alle.
- **Demo-Autos:** deutlich mehr Daten in jedem Bereich (Service, Termine, Umbauten, Teile, Dokumente), und jede Art Meldung hat je Auto etwas zu sagen – Tank oder Akku niedrig, ein weicher Reifen, eine offene Tür oder Heckklappe, eine Fahrzeugwarnung, ein anstehender Service, fällige Aufgaben und Termine, eine gerade beendete Fahrt.

## 0.3.583
- **Die Auswertung ist jetzt die Kostenseite:** oben das ausgegebene Geld im gewählten Zeitraum (Tage / Wochen / Monate) mit dem Durchschnitt je Zeitraum, allen Kosten je 100 km und dem teuersten Eintrag; „Wohin das Geld geht“ teilt es in Tanken, Service, Umbauten und Teile auf (Kategorie antippen = filtern); unter dem Kostendiagramm eine Liste jedes Eintrags mit Preis – Tankungen, Service, Umbauten und Teile –, nach Monaten gruppiert mit Zwischensumme, nach Kategorie filterbar, jede Zeile führt zur zugehörigen Seite. Verbrauchs-, Preis- und Kilometerdiagramm folgen darunter.

## 0.3.582
- **Dashboard-Widgets, neuer Look:** jede Kachel bekommt eine Tönung und eine Farblinie in ihrer eigenen Farbe und größere Zahlen; kleine Diagramme zeigen den Verlauf – Verbrauch und Preis je Tankung als Sparklines, die letzten sieben Tage Fahrt als Mini-Balken mit der Wochensumme; die Verbrauchskachel zeigt, wie die letzte Füllung zum Durchschnitt liegt; der nächste Termin zeigt einen großen Countdown in Tagen; die Service-Kachel einen Fortschrittsbalken der als Nächstes fälligen Arbeit; „Braucht Aufmerksamkeit“ als saubere Liste (Titel oben, Details klein darunter, auf breiten Bildschirmen zwei Spalten).

## 0.3.581
- **Buttons überall oben rechts:** die Fahrzeug-Bearbeiten-Seite hat ihr Speichern im Seitenkopf (die zusätzlichen Speichern-Leisten in den Gruppen entfallen), die Umbauten-Seite ihr Hinzufügen im Kopf (das neben dem Feld entfällt). Speichern führt zurück zur Ansicht.

## 0.3.580
- **Reifen, eine Bearbeiten-Seite:** die Seite öffnet auf Sommer; die Tabs sind immer Sommer / Winter / Ganzjahr im gewohnten Design (ohne Punkte). Der Reifendruck steht oben in der Satz-Kachel als „Reifendruck“: der vom Auto gemessene Wert, der empfohlene in Klammern. Bearbeiten ist eine Seite mit einem Speichern (oben rechts) für Drücke, alle Sätze, den montierten Satz und das Entfernen von Sätzen – kein Abbrechen, kein Hinzufügen; ein leerer Satz je Saison ist immer da.
- **Fahrzeugpass:** die zwei Spalten sind wieder sauber getrennt (eine breite Zeile verschiebt die Trennlinie nicht mehr); eine einzelne Kachel bekommt eine leere daneben.
- **Dokumente:** der Hochladen-Button im Kopf ist der einzige und funktioniert – er öffnet die Dateiauswahl und lädt sofort hoch, die Kategorie wird aus dem Dateinamen erraten (beim Tippen eines Titels wurde das Formular zu früh abgeschickt).
- **Zusatzarbeiten:** Feld, „Zurücksetzen“ und Bearbeiten in einer Zeile am unteren Rand der Kachel, handytauglich.
- **Integrationsseiten:** die Kopfleiste läuft über die ganze Breite, ihr Inhalt hält die Maximalbreite von Car Assistant.

## 0.3.579
- **Auswertung:** Neues Diagramm „Preis je Einheit“ (Preis pro Liter / kWh über die Zeit, mit Trendlinie), mit demselben Filter.

## 0.3.578
- **Reifen:** Der empfohlene Reifendruck steht jetzt in der Kachel des Reifensatzes (normal und beladen, vorne und hinten in einer Kachel). Speichern der Drücke führt direkt zur Seite zurück; im Bearbeiten-Modus heißt der Kopf-Button jetzt „Abbrechen“ statt eines zusätzlichen „Fertig“.

## 0.3.577
- **Video auf der Startseite, jetzt richtig:** Ist das Video zu Ende gelaufen, wird sein letztes Bild als Bild gemerkt; kommst du zu Home zurück, erscheint dieses Bild sofort und das Video wird weder neu geladen noch gestartet (am Handy verschwand es, wenn es neu geladen und angesprungen werden musste). Ein Tipp spielt es noch einmal ab.

## 0.3.576
- **Navigationsliste (Weiteres → Integrationen):** Kein Drag & Drop mehr – der Griff in jeder Zeile ist weg, das Symbol sitzt sauber am Rand der Zeile, und nur noch die Pfeile verschieben eine Seite nach oben und unten. Leichter, und am Handy ist nichts mehr im Weg.

## 0.3.575
- **Auswertung erweitert:** Kosten je Zeitraum als gestapelte Balken (Tanken, Service, Umbauten, Teile, mit Summen), Kilometer je Zeitraum und eine gestrichelte Trendlinie (Durchschnitt aus 5) im Verbrauchsdiagramm. Alles folgt dem Filter Tage / Wochen / Monate.

## 0.3.574
- **Reifen:** Die Ansicht nutzt die volle Breite – jeder Wert (Achsgrößen, DOT, Lagerort, Drücke) steht in einer eigenen Zeile statt in zwei Spalten.

## 0.3.573
- **Schonender für GPU/CPU:** Der endlos pulsierende Punkt und das große Leuchten laufender Plugin-Kacheln sind weg (sie zeichneten alle Kacheln ständig neu), der grüne Start-Button hat keinen großen Schatten mehr und die Seitenleiste weichzeichnet weniger (12 px, ohne Farbverstärkung). Sieht gleich aus, kostet deutlich weniger – besonders auf den Seiten Integrationen und Plugins.

## 0.3.572
- **Fahrzeugpass:** Korrektur – die Auswahlkacheln (Kraftstoff, Energie-Ansicht) schoben lange Namen wie „Autogas (LPG)“ am Handy über den Kartenrand; die Namen brechen jetzt innerhalb der Kachel um.

## 0.3.571
- **Video auf der Startseite:** Es läuft einmal pro Besuch; kommst du zu Home zurück, steht es am letzten Bild, statt neu zu starten oder zu verschwinden. Ein Tipp darauf spielt es noch einmal ab.

## 0.3.570
- **Dashboard:** „Braucht Aufmerksamkeit“ zeigt die vier dringendsten Punkte und „+n weitere“ als Link zu den Aufgaben; das Widget bleibt kompakt.

## 0.3.569
- **Google-Suche als Hilfe (standardmäßig aus):** Unter *Einstellungen → System* kannst du neben den Fahrzeugfeldern, die man nicht auswendig kennt (Variante, Motorkennbuchstabe, Ölspezifikation, HSN/TSN und mehr), eine Lupe einschalten. Ein Klick öffnet in einem neuen Tab eine Google-Suche zu deinem Fahrzeug und dem Feld (z. B. „… 2.0 TDI - Motoröl-Spezifikation“). Die App sendet selbst nichts.

## 0.3.568
- **Über-Seite:** linksbündig und kompakter, in breiten Fenstern zweispaltig (links die App, Bibliotheken und Danksagungen, rechts was je Fahrzeug installiert ist); am Handy einspaltig.
- **Dashboard:** Der Inhalt hat dieselbe feste Breite wie die anderen Seiten.

## 0.3.567
- **Buttons:** Korrektur – der engere Symbol-Abstand aus 0.3.564 traf auch runde Buttons ohne Text (ungleicher Abstand links). Er gilt jetzt nur noch für Buttons mit sichtbarem Text und überschreibt nie die runden Kopf-Buttons.

## 0.3.566
- **Standort-Widget:** Unter „Hier steht dein Auto“ steht jetzt der Ort (wie bei den Fahrten) und klein darunter die Straße – einmal pro Stelle abgefragt, wenn die Karteninfo an ist. Die Karte ist niedriger, näher herangezoomt mit dem Auto in der Mitte, und die Markierung ist ein Auto in der Akzentfarbe.

## 0.3.565
- **Navigation wie bei einer One-Page-App neu gebaut:** Die Leiste (unten am Handy, seitlich im breiten Fenster) bleibt beim Seitenwechsel in der Seite; nur der Inhalt wird getauscht und die Leiste ändert lediglich den aktiven Eintrag, die Markierung gleitet also genau einmal. Kein Überblenden der ganzen Seite mehr (das ließ die Leiste aufblitzen), keine Ebenen, kein zweites Gleiten.

## 0.3.564
- **Buttons, ein System:** Die Kopf-Buttons aller Listenseiten (Hinzufügen) und der Reifen-Seite (Bearbeiten farbig, Fertig schlicht) sehen jetzt aus wie bei den Integrationen – Symbol plus Text im breiten Fenster, rundes Symbol am Handy. Buttons mit Symbol und Text haben auf der Symbolseite weniger Innenabstand.

## 0.3.563
- **Fahrzeugpass:** Korrektur – ein Auto mit Erstzulassung, aber ohne TÜV-Termin lieferte einen Serverfehler (500), weil das geschätzte HU-Datum als Datumsobjekt statt als Text übergeben wurde.

## 0.3.562
- **Auswertung:** Der Zeitraum-Filter nutzt die üblichen Tabs (Tage / Wochen / Monate), die Anzahl der Zeiträume steht als Auswahl rechts daneben, alles in einer Zeile.

## 0.3.561
- **Weiteres:** Am Tablet und im breiten Fenster öffnet sich gleich der Fahrzeugpass (kein leerer „Wähle eine Seite“-Bildschirm mehr); am Handy bleibt die Liste. Die Versionszeile unten in Weiteres ist entfernt.

## 0.3.560
- **Mobile Navigation:** Das Gleiten der Markierung nutzt keine eigenen Browser-Ebenen mehr (sie wurden beim Bewegen als eckige Bilder mit verzerrtem Rand um das runde Feld gezeichnet). Die Markierung gleitet jetzt einfach in der echten Leiste vom alten zum neuen Eintrag; die Ebenen-Tricks für Leiste und Einträge sind entfernt.

## 0.3.559
- **Integrationen-Seite leichter:** Die Symbolauswahl der Navigationsliste steckt nicht mehr in jeder Zeile (die Seite hatte 270 KB mit über 500 Symbolen, jetzt etwa ein Viertel); sie erscheint beim Öffnen eines Symbols.

## 0.3.558
- **Benachrichtigungen pro Auto:** unter *Einstellungen → Benutzer → Benachrichtigungen* wählst du ein Auto (Tabs, wenn es mehrere gibt) und legst die Ereignisse für genau dieses Auto fest. Solange du nichts wählst, gilt deine bisherige Auswahl.
- **„Fahrt beendet“ kommt sofort:** Der Check lief nur alle sechs Stunden, die Meldung kam daher spät oder gar nicht; eine beendete Fahrt wird jetzt gleich gemeldet.

## 0.3.557
- **Auswertung:** Korrektur – der neue Zeitraum-Filter hatte in 0.3.556 kaputte Links (Namenskonflikt); sie funktionieren jetzt.

## 0.3.556
- **Auswertung:** Gruppierung wählbar – Tage, Wochen oder Monate – und wie viele Zeiträume angezeigt werden (Tage standardmäßig 30, bis 365; Wochen 4, bis 52; Monate 6, bis 60). Das Diagramm folgt demselben Zeitfenster.

## 0.3.555
- **Reifen-Seite neu:** Sie ist jetzt eine saubere reine Ansicht mit größeren Kacheln – Tabs (Sommer/Winter/Ganzjahr) nur für Jahreszeiten mit Reifensatz oder Drücken, die Drücke als einfache Werte und „Gemessene Werte“ nur, wenn das Fahrzeug welche gemeldet hat. **Bearbeiten** (oben rechts, am Handy nur Symbol) öffnet die Formulare mit allen drei Jahreszeiten; **Fertig** führt zurück.

## 0.3.554
- **Dashboard:** Meldet das Fahrzeug keine Reichweite, wird sie aus dem Tanken geschätzt (Tankgröße ÷ Durchschnitt der letzten fünf Voll-zu-Voll-Intervalle, minus die km seit der letzten Volltankung) und als „≈ … geschätzt aus dem Tanken“ gekennzeichnet. Dafür braucht es die Tankgröße und zwei Volltankungen; der Wert des Fahrzeugs hat immer Vorrang; Elektroautos werden nicht geschätzt.

## 0.3.553
- **Tanken-Seite:** Die Additiv-Kachel oben ist weg (das Additiv behält seine eigene Seite und die Erinnerung im Dashboard). Das Additiv-Paket heißt jetzt *Additive* / *Additivzusatz* (Quelle, Version 4).

## 0.3.552
- **Aufklapp-Gruppen in zwei Spalten:** In der Ausstattung des Fahrzeugpasses ist jede Spalte ein eigener Stapel. Klappst du links eine Gruppe auf, rutschen die Gruppen rechts nicht mehr weit nach unten, sie bleiben alle an ihrem Platz. Auf dem Handy ist es wieder eine Liste in der ursprünglichen Reihenfolge.

## 0.3.551
- **Kopf-Knöpfe auf jeder Seite, Symbol + Text (auf dem Handy ein rundes Symbol), immer oben rechts:** *Dokumente*: ein Knopf *Daten hochladen* (der zweite entfällt); *Handbuch*: *Export*, *Ersetzen*, *Löschen* (mit Rückfrage, bevor alles entfernt wird); *Plugins* und *Integrationen*: *Nach Updates suchen* und *Hinzufügen*; der Reiter *Hinzufügen*: *Liste aktualisieren*; *Quellen*: *Quelle hinzufügen*.
- **Coding:** Die Liste ist auf jeder Breite EINSPALTIG; das gewählte Byte steht in einer Zeile, wie in einem Diagnosewerkzeug: links *Byte N*, daneben seine Bits zum Tippen (die zusätzliche Original-Zeile entfällt).

## 0.3.550
- **Web-App-Name:** *Car Assistant* wird beim Hinzufügen zum Home-Bildschirm nicht mehr zu *Car Assistan* gekürzt.
- **Navigation:** Ein zweites Tippen auf den Eintrag der aktuellen Seite scrollt nach oben, nichts lädt neu oder springt.
- **Fahrzeugpass:** In den Navigations-Einstellungen ist er der feste ERSTE Eintrag von *Weiteres* (nicht sortierbar, nicht ausblendbar), nicht mehr über Home.
- **Fahrten:** Eine Fahrt wird abgeschlossen, sobald die Zündung ausgeht (nicht erst zehn Minuten später), damit ihre Ortsnamen schon da sind, wenn du die Fahrten öffnest; Ortsnamen sind nur der **Ort** (keine Straße): von Ort zu Ort. Früher gemerkte Namen mit Straße werden zum Ort.

## 0.3.549
- **Einrichten auf der Kachel:** Ein Plugin mit Einrichtungsanleitung, das noch nicht eingerichtet ist, zeigt **Einrichten** als die eine Hauptaktion rechts auf seiner Kachel (danach weicht es *Aktualisieren* / *Öffnen*); die Anleitung bleibt auf der Einstellungsseite, ganz oben.

## 0.3.548
- **Einrichtung ganz oben:** Auf der Einstellungsseite eines Plugins, das eine Einrichtungsanleitung mitbringt, ist ihre Karte jetzt die erste (sie stand unter den Einstellungsfeldern).

## 0.3.547
- **Fahrtenkarte:** Die Karte einer Fahrt ist **quadratisch** (so breit wie hoch), und die Strecke sitzt in ihrer **Mitte**; sie ist bei dunklem Design dunkel und bei hellem hell (wie die Standort-Karte); darunter zeigt eine **Legende**, was die Farben bedeuten (eine Skala von langsam bis schnell in deiner Tempo-Einheit, Start und Ziel). Die Texte der Fahrtenkarte (Punkte, hartes Bremsen, Durchschnitt in Bewegung) erscheinen wieder.
- **Fahrstil:** Auf dem Handy wie bisher 2 mal 2, auf Tablet und Web **eine Spalte**.
- **Ortsnamen für ältere Fahrten:** Mit den Karteninfos an, bis zu 1500 der letzten Fahrten und 100 Abfragen je Durchlauf (der nächste Besuch macht weiter).

## 0.3.546
- **Karteninfos mit Ortsnamen:** Der Schalter unter *Einstellungen -> System* heißt jetzt *Karteninfos anzeigen (Karte und Ortsnamen)*. Eingeschaltet fragt die App auch einmal bei OpenStreetMap (Nominatim) nach Straße und Ort von Start und Ziel jeder Fahrt und schreibt den Namen statt der Koordinaten ins Fahrtenbuch; die Antworten werden behalten, ein von dir getippter Name bleibt unberührt, und solange der Schalter aus ist, wird nichts gefragt.

## 0.3.545
- **Updates behalten die Freigabe:** Ein Paket (Dienst, Dateien, Bundles), das du beim Installieren erlaubt hast, bleibt erlaubt, wenn du *Aktualisieren* drückst; die neue Beschreibung wird mit diesem Klick freigegeben. Nichts wird von allein aktualisiert, und ein Paket, das du nie freigegeben hast, bleibt ungeprüft. Keine zweite Freigabe nach einem Update mehr.
- **Coding, neues Layout:** Der Originalcode ist EINE Zeile (sie scrollt seitwärts); darunter stehen die aktuellen Bytes frei davon - nur ein geändertes Byte zeigt seinen alten Wert (*war 2A*); ein angetipptes Byte öffnet untereinander seine Original-Bits und seine aktuellen Bits (getippt oder angehakt) und die acht Bits, je mit einer **Notiz**; Bits, die zusammengehören, lassen sich **gruppieren** (ein Name und ein Wert als Zahl, wie im alten Dashboard); ein Punkt markiert Bytes mit Notizen. Alles lockerer. Den Originalwert kann ein Mensch jederzeit ändern (nur das Schreiben eines Plugins behält ihn).
- **Plugin-Kachel in EINER Zeile:** *Start/Stopp*, *Info* und *Einstellungen* links und die eine Hauptaktion rechts - *Aktualisieren*, wenn eine neuere Version angeboten wird (ihre Version als Marke im Kopf), sonst *Öffnen*. Das Menü *Mehr* entfällt: Die Einrichtungsanleitung, *In der Leiste zeigen* und *Deinstallieren* stehen auf der Einstellungsseite.

## 0.3.544
- **Eine Info-Seite je Plugin:** *Schnittstellen*, *Protokoll* und der Debug-Schalter sind jetzt eine Seite, *Mehr* -> *Info*: Überblick, was das Plugin anbietet und nutzt (Schnittstellen, Dateien), dann sein Protokoll mit dem Debug-Schalter; oben Sprunglinks, leere Schnittstellen-Gruppen entfallen. Die alten Adressen führen dorthin. Das Menü *Mehr* der Kachel hat nur noch *Einrichtung*, *In der Leiste zeigen*, *Info* und *Deinstallieren*.

## 0.3.543
- **Doku für Plugins:** Die Kurzanleitung nennt `setup` und `advanced` und verweist auf die ausführliche Beschreibung; die Seiten, die von den alten Kachel-Knöpfen (*Protokoll*, *Debug* ...) sprachen, sagen jetzt *Mehr*.

## 0.3.542
- **Einrichtung, aufgeräumt:** Schritt 2 hat EINEN Token-Kasten mit den beiden Möglichkeiten nebeneinander (vorhandenes Token weiter verwenden / neues erstellen; auf dem Handy untereinander) und darunter die Einstellungen; kurze Schrittnamen; in Schritt 3 steht die Anbindungsdatei in einer eigenen Zeile mit hellem *Herunterladen*-Knopf, und *Beenden* ist die eine Hauptaktion; überall dieselben Abstände und dieselbe Zeile *Zurück* / Hauptaktion.

## 0.3.541
- **Einrichtung, vorhandenes Token:** Hat die App noch kein Token, bietet Schritt 2 auch *Vorhandenes Token eintragen* an (eins, das schon in der Datei auf dem Gerät steht). Es muss wie ein Token von Car Assistant aussehen und darf nirgends sonst verwendet werden; gespeichert wird nur der Fingerabdruck, danach ist es fest - nur *Neues Token erstellen* ersetzt es.

## 0.3.540
- **Einrichtung in drei festen Schritten:** 1 Prüfen (Adresse und FIN nur lesend, *Weiter* gesperrt, bis beides da ist), 2 Token und Einstellungen (*Neues Token erstellen* oder - wenn eins existiert - seine Kennung und *Vorhandenes Token weiter verwenden*, verglichen mit dem Fingerabdruck; die Einstellungen mit zugeklappten erweiterten; *Weiter* speichert), 3 Dateien und Anleitung (die Anbindungsdatei, die Pakete, der Text, *Beenden*). Das Token wandert nur innerhalb der Seiten mit und wird nie gespeichert. Eine Einstellung darf `advanced` sein.

## 0.3.539
- **Weiteres, schmalere Liste:** Auf Tablet und Desktop ist die Liste links bei *Weiteres* etwa 310 px breit (310 bis 330 px) statt eines Anteils der Breite (etwa 380 px); die Seite bekommt den Rest.

## 0.3.538
- **Plugin-Karte aufgeräumt:** drei Knöpfe mit Worten - *Stopp/Start*, *Einstellungen*, *Mehr* - und die eine Hauptaktion *Öffnen* rechts. Alles andere (Einrichtung, Leiste, Schnittstellen, Protokoll, Debug, Deinstallieren) steht unter *Mehr*, jeweils mit einer Erklärzeile; keine Knöpfe nur mit Symbol, keine Hover-Hinweise.
- **Einrichtungsanleitung für Plugins:** Ein Manifest kann `setup` mitbringen (Schritte mit Text, Token, Anbindungsdatei und Downloads auf einer Seite, nach einer Prüfung, dass eine https-Adresse und die FIN da sind). `{vin}` ist ein neuer Platzhalter der Anbindungsdatei; ein Dienst findet `external_url` und `vehicle_vin` in `settings.json`.

## 0.3.537
- **Korrektur: Die Reihenfolge des Navigations-Editors gilt jetzt auch in *Weiteres*.** Die Leiste folgte der Reihenfolge, aber in *Weiteres* standen die Seiten von Integrationen (Coding, ...) immer hinter allen festen Seiten. Feste Seiten und Integrationsseiten sind jetzt eine Liste in der eingestellten Reihenfolge (je Auto).

## 0.3.536
- **Seiten von Integrationen: Datum und Zugangscodes.** Neuer Feldtyp `date` (Datumsauswahl, geprüft) und Seitenoption `order` (Liste nach einem Feld sortiert, z. B. ein Verlauf mit dem Neuesten zuerst); neuer Feldtyp `secret` für Zugangscodes: verborgen bis *Anzeigen*, ein leeres Feld behält den gespeicherten Code, nie im Suchtext, nie an ein Plugin gegeben, fehlt in der normalen Fahrzeugsicherung (*Sicherung mit Zugangscodes* erzeugt eine eigene Datei), und die System-Sicherung weist darauf hin, dass sie sie enthält. Eine zweite Liste ist einfach eine zweite Seite (siehe `docs/integrations.de.md`).

## 0.3.535
- **Eine Liste für die Seiten:** Die eigene Gruppe *Integrationen* im Navigations-Editor entfällt. Eine Integration mit Seite steht in derselben sortierbaren Liste wie die anderen Seiten, mit eigenem Schalter; eine später hinzugefügte reiht sich hinten ein. Ausschalten oder Entfernen nimmt sie aus der gespeicherten Reihenfolge, damit die anderen ihre Plätze behalten.
- **Coding:** Unter dem Byte-Raster zeigt ein gewähltes Byte eine Zeile mit zwei Fenstern (das Original, fest - und der neue Wert als Bits zum Tippen) und die Bit-Zeilen *Bit 0 ... Bit 7* mit Häkchen; jedes Häkchen ändert den neuen Wert im Feld der Zeile. Der Originalwert lässt sich jetzt jederzeit von dir ändern (nur das Schreiben eines Plugins behält ihn weiter).
- **Coding:** Jede Steuergerät-Zeile ist einzeilig (Adresse, Name, Zusatzzeile, geänderte Bytes; zu lang wird mit ... gekürzt), auch die Werte in einer Zeile.

## 0.3.534
- **FIN als Schlüssel:** Die FIN trägt ein Mensch in den Fahrzeugdaten ein. Ein Plugin kann `vin` über die Plugin-API senden, sie wird nur verglichen: Stimmt sie, zeigt die Seite *Vom Auto bestätigt*, eine andere FIN lehnt die Anfrage ab (`409 vin_mismatch`, nichts gespeichert). Ein Plugin schreibt sie nie.

## 0.3.533
- **Antippbare Seitenverweise auf dem Seitenbild:** Ein Paket kann die Position jedes „Seite 137“ einer Seite mitbringen (`t/NNN.json.gz`); der Leser legt eine dezent rote Fläche darüber (kräftig beim Überfahren), die mit dem Seitenversatz zur Seite springt. Optional und abwärtskompatibel (siehe `docs/manual-package.de.md`).
- **Doku:** Das Beispiel einer Integration ohne Code liegt jetzt im Ordner `example-stations` (Ordnername = Kennung, der Paket-Prüfer akzeptiert es).

## 0.3.532
- **Einfaches Handbuch-Paket:** Ein Zip mit nur nummerierten Seitenbildern (`001.avif`, ...) genügt; `meta.json` und der Textindex sind optional.

## 0.3.531
- **Handbuch mit Seitenbildern:** Ein Handbuch lässt sich als Paket importieren (Zip mit `meta.json`, Seitenbildern und optionalem Textindex); der Leser zeigt die Seite als Bild oder als Text, Kapitel können Abschnitte haben, und ein Verweis wie „Seite 137“ springt mit dem gespeicherten Seitenversatz auf die richtige Seite. Die Bilder gehören zum Auto und sind in der Fahrzeug- und der System-Sicherung enthalten (siehe `docs/manual-package.de.md`).

## 0.3.530
- **CI-Korrektur:** Die Design-Tests lasen die gespeicherte Akzentfarbe und scheiterten auf einem sauberen Stand (GitHub), weil keine Datenbank da war; jetzt bekommt jeder Test seine eigene leere Datenbank.

## 0.3.529
- **Mauszeiger wie in Home Assistant:** Ein normaler Pfeil über Seite und Text, eine Hand nur über Knöpfen, Links und anderem Anklickbaren, der Textcursor nur in Feldern, in die du tippst.

## 0.3.528
- **Fix, Benachrichtigungen:** Eine Benachrichtigung wurde nie gesendet: Die Absender-Adresse, die die Push-Bibliothek prüft, wurde abgelehnt, sodass jeder Versand abbrach, bevor etwas den Server verließ. Jetzt wird sie akzeptiert, und ein Test sendet eine an einen lokalen Testserver und prüft, was hinausgeht.

## 0.3.527
- **Häkchen-Felder:** Der Farbverlauf eines angehakten Feldes deckt jetzt das ganze Feld samt Rand ab, sodass oben und unten keine hellen Blitzer mehr erscheinen; der Leuchtring um angehakte Felder ist endgültig weg.

## 0.3.526
- **Konto-Karte:** *Passkey hinzufügen* sieht jetzt aus wie die anderen kleinen Knöpfe (*Ändern*, *Passcode festlegen*, *Benutzer hinzufügen*), und auf dem Handy zeigen diese Knöpfe nur noch ihr Symbol.

## 0.3.525
- Unter der Adresse in *Einstellungen -> System* steht ein Satz, dass Passkeys und Benachrichtigungen erst aktiviert werden, wenn eine Adresse gespeichert ist.

## 0.3.524
- **Fix, Benachrichtigungen:** Das Anmelden eines Geräts stürzte auf dem Server ab (der Textabruf hatte keine Sprache), sodass jedes Handy nach dem Erlauben mit einem allgemeinen Fehler endete. Jetzt wird das Gerät gespeichert, und ein Test deckt den ganzen Weg vom Schlüssel bis zur Karte ab.

## 0.3.523
- **Ein Platz für die Adresse:** Die externe Adresse steht nur noch unter *Einstellungen -> System* (sie wandert nicht mehr nach *Benutzer*, wenn ein Port gesetzt ist). Unter *Benutzer* erscheinen Passkeys und Benachrichtigungen erst, wenn diese Adresse gespeichert ist.

## 0.3.522
- **Systemseite:** Ohne Benutzer zeigt die externe Adresse nur den Hinweis und einen Link (kein totes Formular, kein doppelter Satz); der Broker-Host sagt nicht mehr zweimal "optional"; Felder untereinander haben einen klaren Abstand.

## 0.3.521
- **Benachrichtigungen:** Die Erlaubnis wird zuerst abgefragt, direkt beim Tippen (das iPhone lehnte sie nach anderem Warten ab); ein Fehler nennt jetzt den Schritt und den echten Grund; auf iPhone und iPad außerhalb der App vom Home-Bildschirm ersetzt eine klare Anleitung den Knopf.
- **Aufgeräumte Einstellungen:** Die Adresse steht nur noch einmal (das Feld), die Häkchen sitzen auf Höhe der ersten Textzeile und ohne Leuchtring.

## 0.3.520
- **Direktzugriff, kurz:** Die Zeile zeigt nur noch *An* (oder *Aus*) und dann *Port: 8099*; der lange Text entfällt.

## 0.3.519
- **Adresse mit festem `https://`:** In *Einstellungen -> System* tippst du nur noch den Host (`auto.example.com`); `https://` steht fest davor, `http://` wird abgelehnt. Das Feld ist ein Stück und passt auch aufs Handy.

## 0.3.518
- **Systemseite auf dem Handy:** Der Port des Direktzugriffs (zum Beispiel `:8099`) klebt nicht mehr direkt am Status; beide stehen nebeneinander und bei wenig Platz untereinander mit Abstand.

## 0.3.517
- **Sicherheits-Header überall:** Auch Abweisungen, die keine Seite erreichen (falsches API-Token, gesperrter Direktzugriff, Weiterleitung zur Anmeldung), tragen jetzt dieselben Header (`nosniff`, Referrer-Policy, Content-Security-Policy) wie jede andere Antwort.

## 0.3.516
- **Bereit für die Öffentlichkeit:** `SECURITY.de.md` (wie du eine Schwachstelle meldest, was die App schützt), `CONTRIBUTING.de.md` (Regeln, Tests), Formulare für Fehler und Ideen, eine Checkliste für Pull Requests und die Abzeichen für CI und Lizenz auf der Startseite. Die Installationsseite beginnt jetzt mit *Aus dem Repository installieren*; die lokale App ist die Alternative.
- **Aufgeräumt:** Zwei Doku-Beispiele nannten eine echte Fahrzeug-Dienstadresse und einen Marken-Begriff für das Fahrzeug-Display; sie sind jetzt neutral. Die internen Arbeitsnotizen und das Schutz-Skript sind nicht mehr Teil des Repositorys.

## 0.3.515
- **Sicherheitsprüfung der Wege von außen:** Ein angemeldeter Benutzer, der *kein* Administrator ist, konnte über die direkte Adresse die komplette System-Sicherung (alle Benutzer, Tokens und Autos) herunterladen oder darüber zurückspielen und systemweite Einstellungen ändern. Diese Wege - Sicherung, Wiederherstellung, Werksreset, externe Adresse, Karte, Spritpreis-Schlüssel, Protokolle, Quellen-Updates, Sprache, Einheiten, Design und Farbe - sind jetzt nur für Administratoren (in Home Assistant ändert sich nichts). Persönliche Einstellungen, Benachrichtigungen und Listengröße bleiben für alle offen. Ein Test deckt es ab.
- Eine GPX-Datei wird jetzt mit dem gehärteten XML-Parser gelesen (wie beim EPUB-Import).
- Der Knopf *Zurück zum Original* beim Design ist wieder weg (er war für Auto-Icons gedacht, die den Papierkorb daneben haben).

## 0.3.514
- **Das App-Icon ist fest, die Autos haben ihr eigenes:** Das Icon der App selbst lässt sich nicht mehr ersetzen - sein farbiger Rahmen folgt der Farbe deines Designs (Klassisch rot behält das originale Rot-zu-Grün). Jedes Auto behält sein eigenes Icon (Logo oder Foto), das denselben Rahmen in den Farben des Designs bekommt; es ist das Auto in *Weiteres* und das Favicon-, iPhone- und Web-App-Icon der Seiten dieses Autos. Ein Icon je Benutzer gibt es nicht.
- Das eigene Icon eines Autos lässt sich in *Einstellungen -> Design -> Icon* wieder entfernen (der Papierkorb daneben): Das Auto trägt dann wieder das Original-Icon.

## 0.3.513
- **Dein eigenes Icon bekommt den farbigen Rahmen:** Ein Logo oder Foto, das du für die App oder ein Auto hochlädst (Einstellungen -> Design -> Icon oder das Icon in *Weiteres*), kommt in den Rahmen des echten Icons - dunkle Kachel, runde Ecken, Rand von Rot nach Grün - und daraus macht die App jede Größe: Browser-Favicon, iPhone-Home-Bildschirm-Icon, Web-App- und Android-Icons. Dasselbe Icon steht in *Weiteres* und überall sonst, ein Auto kann also sein eigenes Markenlogo tragen.

## 0.3.512
- **Ein Klick für Pakete mit Code:** Die Seite eines Pakets mit Dienst, Dateien oder eigener Seite zeigt jetzt *Was dieses Paket tun wird* (Programm, Voraussetzungen, Adressen, auf denen es antwortet, womit es sich verbindet, Dateien) **bevor** etwas installiert wird, und ihr einer Knopf *Ich vertraue ihm - freigeben und installieren* installiert und gibt in einem Zug frei. Danach kommt kein zweiter Schritt. Das kann nur ein Administrator; ein Paket ohne Code behält das einfache *Installieren*. Ein späteres Update, das die Beschreibung ändert, braucht weiter eine neue Freigabe.
- **Erster Start:** Die erste Seite fragt jetzt nach der Sprache **und dem Design** (mit Farbkreis), bevor du auf *Weiter* tippst.
- Die Kachel *Auto* hat jetzt einen neutralen grauen Rand (der alte flackerte zwischen dunklen und hellen Designs).

## 0.3.511
- **Design-Seite:** *Deine Farbe* steht jetzt in der Karte *Farben*, direkt unter den Designs, und erscheint nur, solange *Hell*, *Dunkel* oder *Auto* gewählt ist. Die Designs heißen einfach *Hell*, *Dunkel* und *Auto* (*Klassisch rot* bleibt).

## 0.3.510
- **Weniger, klarere Designs:** *Klassisch rot* bleibt genau, wie es war. Die übrigen Designs (Ozean, Sonnenuntergang, Hellblau, Hell, Tag / Nacht) sind durch drei ersetzt, die deine Farbe nehmen: *Hell + Farbe*, *Dunkel + Farbe* und *Hell / Dunkel + Farbe* (folgt dem Gerät). Ein bisher gewähltes Design wandert zum nächsten und behält seine Farbe (auch je Auto und je Benutzer). Die Dateien eines eigenen Designs im Datenordner funktionieren weiter.

## 0.3.509
- **Fertige Farben:** Die Farbpunkte sind wieder echte Kreise (eine allgemeine Knopfhöhe hatte sie gestreckt) und auf Touch-Geräten (Handy, Tablet) größer. Der Farbkreis selbst geht mit Finger und Maus.

## 0.3.508
- **Deine eigene Farbe:** zwei neue Designs, *Dunkel + Farbe* und *Hell + Farbe*. Wähle eine beliebige Farbe auf einem Farbkreis (oder tippe einen Wert, oder nimm eine fertige): Die ganze App folgt sofort, und die Farbe gilt für alle. Aus der einen Farbe errechnet die App den Farbverlauf der Knöpfe, den hellen Ton für Schrift und die Schriftfarbe auf einem Knopf (weiß oder dunkel, je nachdem, was lesbar bleibt); die Helligkeit bleibt in einem Bereich, der zum Hintergrund passt. Grün, Gelb und Rot für erledigt, bald und überfällig ändern sich nie. Auch die Seiten, die ein Paket zeigt (Frames), übernehmen die Farbe.
- **Plugin-Quellen:** Die geschlossene Karte *Quelle hinzufügen* hatte einen zusätzlichen Streifen unter ihrer Zeile; jetzt ist der Abstand oben und unten gleich.
- In hellen Designs nutzt die letzte Trommel des Kilometerstands die Akzentfarbe mit lesbarer Schriftfarbe.

## 0.3.507
- **Aus der "Connector-API" wird die "Plugin-API"** in allen Texten, Seiten und Docs (die Adresse `/api/v1` und die Datei `docs/api.md` bleiben, damit nichts bricht). Die Seite zu Integrationen sagt jetzt klar: Eine Integration hat keine API und kein Token; nur ein Plugin bindet die Außenwelt an und nutzt die Plugin-API.

## 0.3.506
- **Startseite mit Dokumentations-Übersicht:** Das README listet jetzt jedes Dokument in drei Gruppen (benutzen / Eigenes anbinden / an der App mitbauen) mit je einer Zeile, und `docs/README.de.md` ist dieselbe Liste im Ordner. Englisch und Deutsch bleiben im Gleichschritt; ein Test schlägt an, wenn eine Seite kein deutsches Gegenstück hat oder auf der Startseite fehlt.

## 0.3.505
- **Architektur-Seite** (`docs/architecture.de.md`): drei Diagramme, die GitHub selbst zeichnet - das ganze System, der Weg eines Plugins von draußen bis auf die Seite und Quellen / Pakete / Dienste für Plugins und Integrationen - plus die Schritte, ein eigenes zu bauen.
- **Beispiele:** ein neues Beispiel einer Integration ohne Code (`docs/examples/integration-pages`) und eine Übersichtsseite aller Beispiele; ein Test sorgt dafür, dass jeder relative Link in den Docs und jedes Beispielpaket lesbar bleibt.
- **Hintergrund-Verbindungen geprüft:** Die Arbeitsschleife läuft weiter, wenn ein Job (MQTT-Senden, Erinnerungs-Prüfung) ausfällt; zwei neue Tests belegen das.

## 0.3.504
- **Dokumentations-Reiter des Add-ons neu geschrieben:** erste Schritte, was die App kann, jede Option, wer sie erreicht (Port und Benutzer), MQTT, Datenschutz (was nur online geht, wenn du es einschaltest), Dienste mit fremdem Code, Backup. Jeder Link ist jetzt eine volle Adresse (Home Assistant kann relative nicht öffnen). Doppelte Abschnitte sowie die alten Hinweise auf `external_url` / `access_password` sind weg.
- **Screenshot-Seite** (`docs/screenshots.de.md`, im README verlinkt): die App im Einsatz mit den Demo-Autos, Desktop und Handy, Bilder auf Deutsch und Englisch. Ein Test sorgt dafür, dass Links und Bilder nicht kaputtgehen.

## 0.3.503
- **Fahrzeugpass:** die Einheit stand doppelt (im Namen und im Wert); jetzt nur noch im Wert. Tankgröße und Ölmenge folgen den Einheiten aus *Einstellungen -> Region* (Gallonen bei US / UK).

## 0.3.502
- **Ruhiges Protokoll:** bei der Ausführlichkeit *warning* oder *error* schreibt das Add-on die Zeile „Starting Car Assistant“ nicht mehr. Die wenigen Zeilen des Start-Systems davor (s6) kommen vom Home-Assistant-Basisimage und lassen sich nicht abschalten.

## 0.3.501
- **Roadmap aufgeräumt:** Einheiten, Benachrichtigungen je Benutzer, Erinnerungen von Integrationen und Coding sind als erledigt markiert; was als Nächstes kommt, steht dabei.

## 0.3.500
- **Fahrten:** „Mehr laden“ hängte weitere Fahrten an die Km-Zähler an; behoben. Einen Km-Zähler legst du mit einem Plus in der Überschrift der Zähler an (das Feld öffnet sich direkt darunter); der Textknopf unter der Liste entfällt.

## 0.3.499
- **Fahrten:** Das Hinzufügen-Feld heißt *Fahrt manuell eintragen*, hat mehr Luft darunter und den Speichern-Knopf rechts. Eine Fahrt wird auf Plausibilität geprüft: nicht in der Zukunft, nicht mehr als 3000 je Fahrt, Endzeit nicht vor der Startzeit. Neue Km-Zähler bieten die Art *Steuer* nicht mehr an (bestehende behalten sie).

## 0.3.497
- **Home, erste Schritte:** *Auto verbinden* (ohne Klammertext) öffnet direkt die Plugins des Autos.

## 0.3.496
- **Tanken:** Der Knopf zur Auswertung im Kopf ist entfernt – die Auswertung hat ihren Platz in *Weiteres* (und kann abgeschaltet sein), im Kopf bleiben Export und Hinzufügen.

## 0.3.495
- **Benachrichtigungen nur mit https:** Der Schalter und der Testknopf für Browser-Benachrichtigungen erscheinen nur, wenn die Seite über ihre https-Adresse geöffnet ist; auf jeder anderen Adresse sagt die Karte, wohin man gehen muss (deine externe Adresse), statt etwas anzubieten, das nicht funktioniert.

## 0.3.494
- **Service und Teile:** Ein Zeitraum mit nur einer Karte zeigt sie über die ganze Zeile, statt die rechte Hälfte leer zu lassen.

## 0.3.493
- **Doku:** Die Plugin-Anleitung verweist auf Werkzeuge mit eigener Seite (`kind: "frame"`, auch für Integrationen mit Dienst).

## 0.3.492
- **MQTT-Sensoren in der Home-Assistant-Konfiguration des Add-ons:** *Sensoren in Home Assistant (MQTT)* ist jetzt eine Option unter Einstellungen -> Apps -> Car Assistant -> Konfiguration (einschalten, optional Adresse, Port, Benutzer und Passwort eines eigenen Brokers). Der Schalter in der App funktioniert weiter; was dort eingestellt ist, gilt.

## 0.3.491
- **MQTT-Sensoren in einem Zug einrichten:** Der Schalter *Sensoren in Home Assistant anlegen* ist immer da (Einstellungen -> System), und der erste eigene Broker, den du einträgst, schaltet die Sensoren ein - kein zweiter Besuch, um den Schalter zu finden.
- **Das Speichern der MQTT-Einstellungen schlägt nicht mehr fehl**, wenn der Broker nicht erreichbar ist (beim Ausschalten der Sensoren kam eine Fehlerseite).

## 0.3.490
- **Reifen wie jede andere Liste:** Die Sätze stehen zweispaltig (auf dem Handy einspaltig), ein Tipp auf einen Satz öffnet ihn zum Bearbeiten an Ort und Stelle (*Abbrechen*, *Löschen*, *Speichern* unter einer Linie, rechts), die Angaben passen in die halbe Karte und die Liste lädt in Blöcken mit der gewählten Größe. Reifendruck: eine Zeile je Beladung, links die Überschrift, daneben vorne und hinten.

## 0.3.486
- **Karte antippen = direkt bearbeiten:** Bei Service, Teilen, Terminen, Umbauten und Aufgaben macht ein Tipp auf die Karte aus den Feldern Eingaben; darunter, unter einer Linie, *Abbrechen*, *Löschen* und *Speichern* (rechts). Escape oder *Abbrechen* schließt wieder. Der Knopf *Bearbeiten* entfällt.

## 0.3.484
- **Fahrzeugpass:** Jedes *Speichern* im Bearbeiten-Modus speichert alles Geänderte und fällt zurück in die Ansicht des Passes. Die FIN steht in einer eingravierten Vertiefung - eine ungeteilte Zeile, passend skaliert, mit dem Kopieren-Knopf in der Vertiefung.
- **„Servicebuch" heißt jetzt einfach „Service"** (Reiter, Modul, Seitentitel).

## 0.3.481
- **Seiten von Paketen sind eigene Seiten (kein iframe):** Der Eintrag in *Weiteres* öffnet die Seite des Dienstes des Pakets als ganzes Fenster; Car Assistant setzt nur einen Kopf auf sein HTML – zurück nach *Weiteres*, der Name des Pakets und rechts seine Version (ohne Skript, nicht fixiert, im Design des Autos). Die Seite bekommt Sprache, Auto, Einheiten, Design und die Adressen der Design-Variablen, des Kits und der OpenStreetMap-Kacheln (`/tiles`). Ersetzt das eingebettete Frame aus 0.3.475.

## 0.3.480
- **Fahrten wie in einem Fahrtenbuch:** Eine Fahrtenkarte zeigt nur das Nötigste (Datum und Zeit, Strecke, Kilometer); antippen, und die ganze Fahrt klappt auf – Angaben, Karte, Tempo, Fahrstil, Bearbeiten. Oben drei Zahlen der letzten 30 Tage (Fahrten, Strecke, Fahrzeit).

## 0.3.479
- **Fahrten als Karten:** Jede Fahrt ist eine Karte (zwei Spalten, auf dem Handy eine) unter einer Überschrift je Zeitraum – *Heute*, *Gestern*, *Diese Woche*, *Letzte Woche*, dann der Monat – mit Kategorie, Dauer, Durchschnittstempo, Kilometerstand und Zweck; der Titel einer aufgezeichneten Fahrt öffnet Karte und Fahrstil. Die Suche geht über alle Fahrten, die nächsten laden beim Scrollen nach. Auch die Km-Zähler sind Karten. **Export** (Download-Symbol): alles, letzte 7 / 30 Tage, dieser oder letzter Monat, dieses oder letztes Jahr oder eigene Daten wählen, als PDF oder CSV; der GPX-Import steht ebenfalls dort.

## 0.3.477
- **Eine Integration darf einen Dienst tragen** (für Werkzeuge mit eigener Seite, z. B. einen Editor): dieselbe Freigabe wie beim Dienst eines Plugins, aber kein Token, kein `CA_API_URL` / `CA_API_TOKEN` und keine Connector-API. Ihre `frame`-Seiten und ihr Eintrag in *Weiteres* gibt es nur, solange der Dienst läuft; die Version des Pakets steht rechts im Kopf. Plugins mit Dienst können Frame-Seiten wie bisher zeigen.

## 0.3.476
- **Design-Vertrag:** Eine Seite (`docs/design-contract.de.md`) sagt, was in jedem Design, jeder Seite und jedem Paket gleich bleibt – Identität (Name, Slogan, Farben, Schriften, Logo, Banner), die Variablen, auf die sich alle verlassen können, die Regeln, die ein Design einhalten muss, die Bausteine und Seitenmuster. Tests halten es wahr: Jedes Design hat alle Variablen und ist lesbar (Kontrast 4,5 : 1 für Text, 3 : 1 für Akzent- und Statusfarben). Das Design *Sonnenuntergang* hat auf seinen orangen Buttons jetzt dunklen Text (Weiß war zu blass).

## 0.3.475
- **Frame-Seiten für Pakete mit Dienst:** Ein Paket kann eine Seite seines eigenen Dienstes in der App zeigen (`kind: "frame"`, docs/plugins.de.md): der übliche Kopf mit der Version des Pakets rechts, darunter die Seite, die mit ihrem Inhalt wächst, ein Eintrag in *Weiteres*, solange der Dienst läuft. Die Seite bekommt Sprache, Auto, Einheiten und Design; der Dienst bekommt `X-CA-Vehicle` / `X-CA-User` (keine Cookies), ändernde Anfragen brauchen `X-Requested-With: frame`. Das Design geht als Variablen (`/frame-theme.css`) und als kleines Kit (`/frame-kit.css`) mit, damit so eine Seite zu jedem Design passt. Die Freigabeseite sagt, dass das Paket eine Seite mit eigenem Code mitbringt.

## 0.3.474
- **Listen, ein Weg (Schritt 1):** Jeder wählt unter *Einstellungen → Benutzer → Listen*, wie viele Karten eine Liste auf einmal lädt – 10, 25 oder 50 (mit weniger lädt eine Seite schneller); die nächsten laden beim Scrollen nach. Servicebuch, Teile und Tanken setzen über jeden Zeitraum eine Überschrift (*Heute*, *Gestern*, *Diese Woche*, *Letzte Woche*, dann den Monat) und zeigen ihre Karten in zwei Spalten (auf dem Handy eine).

## 0.3.473
- **Paketseite, übersichtlicher:** Wer und was auf einen Blick (Art, Version, Autor, Quelle als Chips), die Beschreibung als ein Einleitungssatz mit *Mehr lesen* für den Rest, die Einstellungen als Zeilen – Name oben, Hilfetext darunter – mit Überschriften und Hinweisen, wo das Paket sie hat, ebenso die Dateien, und der Installieren-Button rechts.

## 0.3.472
- **Seite Tanken:** Die Tankungen sind wieder Karten (zwei Spalten, auf dem Handy eine) unter einer Überschrift je Monat, jeweils zehn – die nächsten zehn laden beim Scrollen nach; die Suche geht über alle. **Export** (das Download-Symbol): wählen, was exportiert wird – alles, letzte 7 oder 30 Tage, dieser oder letzter Monat, dieses oder letztes Jahr oder eigene Daten – als CSV oder PDF.

## 0.3.471
- **Kompaktere Karten:** Die dünne Trennlinie und der *Bearbeiten*-Button bleiben unten rechts, aber mit weniger Platz drumherum (etwa 14 px weniger Höhe je Karte).
- **Buttons heben sich besser ab:** Jeder Button und Icon-Button hat eine klarere Kante (neuer Design-Wert `--btn-edge`), die kleinen Icons in den Listen zeigen sie dauerhaft; das Icon ist weiß statt grau. Das *Bearbeiten* einer Karte ist ein richtiger kleiner Button, rechts am Kartenrand.
- **Kleine Icon-Buttons** (Stift und Kreuz in den Listen) zeigen dauerhaft Kontur und Fläche wie die anderen Buttons, nicht erst beim Berühren.
- **Bearbeiten:** Unter jeder Karte (Termine, Service, Teile, Reifen, Zusatzarbeiten) steht hinter dem Stift wieder das Wort *Bearbeiten* – ein einzelner Stift ging unter. Die kleinen Zeilen der Listen (Tanken, Umbauten, Fahrten) behalten nur den Stift.

## 0.3.464
- **Termine:** Der *.ics*-Button ist ein Export-Symbol (Pfeil nach unten, rund wie die anderen Icon-Buttons); die Beschriftung bleibt für Screenreader.

## 0.3.463
- **Zusatzarbeiten und Listenkarten (Design-Schritt):** Die Karten jeder Liste (Termine, Service, Teile, Zusatzarbeiten) haben denselben Innenabstand (18 px) und denselben Abstand (14 px) wie alle anderen Karten; die Zeile zum *Zurücksetzen* einer Arbeit hat ein kurzes festes Feld für den Kilometerstand und einen Stift zum Bearbeiten (wie jeder andere Eintrag) statt drei Punkten.

## 0.3.462
- **Seite Dokumente neu gebaut:** Statt einer Tabelle mit roten *Löschen*-Buttons eine Karte mit einer Zeile je Dokument – farbiger Chip für die Kategorie (Handbuch, Rechnung, Versicherung, Fahrzeugschein, Prüfbericht, Sonstiges), darunter Titel mit Kategorie, Datum und Größe, ein Löschen-Icon. Hochladen ist ein Button: Titel und Kategorie eintragen, Datei wählen, sie wird sofort hochgeladen. Leerer Zustand wie auf den anderen Seiten.

## 0.3.460
- **CSS aufgeräumt (Design-Schritt 3, Teil 2):** Ungenutzte Style-Regeln (etwa 50 Selektoren entfernter Funktionen wie dem alten Auto-Menü, Quellenzeilen und dem Ausstattungs-Kategorie-Editor) sind weg, benachbarte Regeln desselben Selektors sind zusammengeführt und 13 spätere Regeln in ihren früheren Zwilling verschoben – nachweislich ohne ein Ergebnis zu ändern. Geprüft durch Rendern von 26 Seiten in zwei Breiten (28.000 Elemente) vorher und nachher: kein Unterschied. `tools/css_tidy.py` erledigt den mechanischen Teil.

## 0.3.459
- **Eine abgeschaltete Funktion ist wirklich aus:** Sie löst keine Hinweise und Benachrichtigungen aus, zeigt nichts auf Home (HU, Reifen, nächster Service), legt keine Sensoren in Home Assistant an, und ihre Abfragen entfallen. Die Daten bleiben und sind wieder da, wenn du die Funktion einschaltest.

## 0.3.458
- **Home mit nur einem Namen:** Ohne Kennzeichen und Modellzeile bleibt deren Platz frei, Name, Auto und Kilometerstand sitzen also genau wie mit allen Angaben (vorher klebte das Auto am Namen).

## 0.3.456
- Einrichtung, Schritt 3: Die Einleitung sagt, was jetzt gilt – die empfohlenen Funktionen sind an, die anderen schaltest du bei Bedarf ein, jederzeit unter Weiteres → Integrationen (Englisch und Deutsch).

## 0.3.455
- **Einrichtung, Schritt 3:** Wieder eine Liste, ohne die Überschriften *Empfohlen* / *Bei Bedarf*: Die Funktionen, die die meisten brauchen, stehen oben und sind an, die anderen folgen darunter mit ausgeschalteten Schaltern.

## 0.3.454
- **Ein neues Auto startet mit dem, was die meisten brauchen:** Servicebuch, Termine, Tanken, Dokumente, Sicherheit und Auswertung sind an; Zusatzarbeiten, Reifen, Umbauten, Teile, Km-Zähler, Fahrten, Handbuch und Tankstellen sind aus, bis du sie brauchst (Weiteres → Integrationen, oder Schritt 3 der Einrichtung, der jetzt zwei Gruppen zeigt: *Empfohlen* und *Bei Bedarf*). Die Demo-Autos haben immer alles an.

## 0.3.453
- Schritt 3: Der Hinweis, dass sich die Funktionen später ändern lassen, steht jetzt in der Einleitungskarte oben; die Button-Zeile hat nur *Zurück* und *Weiter*.

## 0.3.452
- Schritt 3: Der Einleitungstext ist kurz und steht in einer Karte mit Info-Icon; der Hinweis neben den Buttons ist ebenfalls kürzer.
- **Buttons der Einrichtung:** Unter jedem Schritt steht *Zurück* links und die eine Haupt-Aktion (*Weiter* / *Speichern*) rechts, immer in einer Zeile; in Schritt 3 steht der Hinweis zum späteren Umschalten der Funktionen dazwischen (auf dem Handy über den Buttons).

## 0.3.450
- **Einrichtung, Schritt 3:** Auf einem breiten Bildschirm läuft die Liste der Funktionen in zwei Spalten.

## 0.3.449
- **Einrichtung, Schritt 3 (*Was braucht dieses Auto?*):** Jede Zeile ist wieder eine Zeile – Icon, Name mit kurzem Text, Schalter – statt mittig gestapelt und in Großbuchstaben.

## 0.3.448
- **Navigationsleiste (Handy und Tablet):** Beim Seitenwechsel war das Icon der neuen Seite kurz hellrot und wurde dann dunkelrot. Der gleitende Marker ist beim Wechsel eine eigene Ebene und lag über den Icons; jetzt ist jeder Eintrag der Leiste eine Ebene über dem Marker, das Icon hat die ganze Zeit dasselbe Rot.

## 0.3.447
- Intern: Eine lokale Sicherungsdatei der Einstellungen wird nicht mehr verfolgt und ist ausgeschlossen.

## 0.3.446
- **Navigation:** Das Icon der aktiven Seite blendet beim Wechsel nicht mehr von Grau über Hellrot zu Dunkelrot ein – es ist vom ersten Bild an im Akzent-Rot.
- **Icon-Buttons (Design-Schritt 4):** Wo ein Icon alles sagt, zeigt der Button nur das Icon – Löschen (Mülleimer), Speichern (Haken), Abbrechen (Kreuz), Zeile hinzufügen (+) und der Stift unter jeder Karte. Der Text bleibt für Screenreader erhalten, es gibt keine Hover-Tooltips. Die Texte der einen Haupt-Aktion und wichtiger Löschungen (Auto, Benutzer) bleiben.

## 0.3.444
- Intern: Das CSS-Hilfsprogramm besteht die Prüfung.

## 0.3.443
- **Fahrzeugpass:** Die gewählte Fahrzeugpass-Zeile in der Liste Weiteres ist nicht mehr rot, sondern wie jede andere gewählte Zeile markiert (hellerer Hintergrund).
- **CSS aufgeräumt (Design-Schritt 3, Teil 1):** 181 wirkungslose Angaben und 35 leere Regeln entfernt (eine spätere Regel desselben Selektors überschrieb sie immer), Farben, die als Hex-Wert in Regeln standen, kommen jetzt aus Tokens (`--on-dark`, `--black`, `--on-ok`, `--retro`, die Jahreszeit-Farben), an keiner Seite ändert sich etwas. Neues Hilfsprogramm `tools/css_tidy.py`.

## 0.3.441
- Die Auto-Zeichnung eines neuen Autos (noch ohne Foto) hält auf Home Abstand zu Name und Modellzeile.
- **Seitenaufbau (Design-Schritt 2):** Jeder Seitenkopf hat jetzt dieselbe Höhe (Titelzeile plus Zeile für den Autonamen), der Inhalt beginnt also auf jeder Seite auf derselben Linie – auch auf den Einstellungs-Seiten. Karten der Listen (Termine, Service, Teile …) nutzen denselben Abstand wie der Rest und halten *Bearbeiten* auf der untersten Linie. Die runden Icon-Buttons (Zurück, Plus, Wechseln …) haben denselben Glas-Look wie die anderen Buttons.

## 0.3.439
- **Ein Glas-Button überall (Design-Schritt 1):** Jeder Button – Speichern, Hinzufügen, Bearbeiten, Löschen, Links und Dateiauswahl – hat jetzt denselben durchscheinenden Glas-Look mit heller Kante: 44 px, oder `small` 36 px. Die eine Hauptaktion ist rotes Glas, Löschen ein roter Rand. Es werden nur Design-Werte benutzt, deshalb färben alle Designs (dunkel, hell, Frost, Ozean, Sonnenuntergang und eigene Theme-Dateien) die Buttons um; helle Designs bekommen eine hellere Kante.

## 0.3.438
- **Reifen: die frühere Ansicht ist zurück** (Karte „Empfohlener Reifendruck“ mit Reiter je Jahreszeit, eine Karte je Satz), mit den neueren Funktionen darin: Luftdruck voll beladen, eine eigene Hinterachse (Größe und Name) und die Hinterachse auf der Satz-Karte.

## 0.3.436
- **MQTT-Sensoren überarbeitet:** weiter standardmäßig aus, und der Schalter erscheint nur, wenn ein Broker gefunden ist (der von Home Assistant oder dein eigener). Eingeschaltet wird ein Auto zum Gerät mit deutlich mehr Sensoren – Zündung, Verriegelung, Türen, Fenster, Reifendruck, Batterie, Laden, Temperaturen, AdBlue, Service –, angelegt erst, wenn ein Plugin den Wert liefert; selten nützliche starten ausgeschaltet oder als Diagnose.
- **GPS-Position in Home Assistant:** Das Auto erscheint als Geräte-Tracker auf der Karte (mit Geschwindigkeit, Richtung und Zeit der Position).
- Nichts wird doppelt gesendet (nur Änderungen), *Sensoren neu senden* schickt alles noch einmal, und beim Ausschalten verschwinden die Sensoren wieder aus Home Assistant.

## 0.3.435
- **README-Einleitung neu formuliert:** sagt, was die App besonders macht – alle Dokumente und Daten eines Fahrzeugs an einem Ort, auch die Daten des Autos selbst.

## 0.3.434
- **Add-on-Logo:** *Car Assistant* in einer Zeile wie im Banner, darunter der grüne Slogan, der ganze Block senkrecht mittig zum Symbol.

## 0.3.433
- **Original-Logo in der Navigation:** Die Seitenleiste zeigt immer das Standard-Logo mit dem Slogan, nie das Symbol oder den Namen eines Autos. Das Auto (mit eigenem Symbol) gibt es nur in der Liste *Weiteres*.
- **Neues Banner und Add-on-Logo:** *DRIVE · LOG · GO* steht in der Schrift der App unter dem Namen, genau vom C bis zum t von *Car Assistant* gespannt; dasselbe Layout im README-Banner und im Home-Assistant-Logo.

## 0.3.432
- **Dokumentation auf den neuesten Stand gebracht:** Add-on-Beschreibung (keine Wiederherstellungscodes mehr, Km-Zähler und Tankstellen auf ihren Seiten), Plugin-Doku (die *Protokolle*-Seite jedes Plugins), das Fahrzeugdatei-Format (Ausstattung, Handbuch, Luftdruck voll beladen, Hinterachse).
- **Demo-Autos** (nur sie) bekommen ein eigenes Icon: das Bild des Demo-Autos auf dunkler Kachel (1024 px, die größtmögliche Icon-Größe, das Bild in seiner eigenen Pixelgröße), unter *Weiteres*, auf dem Home-Bildschirm und in den Listen.
- **Demo-Autos:** beide Demo-Autos (und die eingebaute Demo) haben erfundene Ausstattung in allen zwölf Bereichen mit jedem Status (Serie, Sonder, nachgerüstet, nicht verbaut), Codes und Notizen, dazu Luftdruck voll beladen und eine eigene Hinterachse.
- **Dokumentation:** das Benutzerhandbuch beschreibt die neuen Seiten, die Plugin-Doku beschreibt Seiten im Detail, Erinnerungen und Pläne; README und Roadmap sind aktuell.
- **Widgets der Startseite:** *Aufmerksamkeit*, *Fahrzeugdaten* und *Standort* sind jetzt immer eine ganze Zeile und lassen sich nicht mehr verkleinern (kein Größen-Griff); die Demo-Autos folgen dem.
- **Pläne für Erinnerungen (Additiv-Plan):** eine Erinnerung kann einen Wechsel tragen (zum Beispiel sauber – Additiv 1 – sauber – Additiv 2), der mit jeder Tankung weiterrückt; seine eigene Seite zeigt die nächste Tankung, den Wechsel, *Plan korrigieren* und den Verlauf mit *eingefüllt / nicht eingefüllt*. Die Erinnerung kann warten, bis die Reichweite knapp wird.
- **Integrationsseiten (Coding) wie im Original:** jeder Eintrag ist eine aufklappbare Zeile mit kurzem Code-Zeichen, Name, Untertitel und der Zahl geänderter Bytes; innen die Teilenummern, Notizen, das Byte-Raster (Original / aktuell, geänderte Bytes markiert, Byte antippen für seine Bits), der neue Wert und die Notizen zum Bearbeiten direkt dort, *Speichern* und *Neu = Original*; die übrigen Daten hinter *Daten bearbeiten*. Suche und *Nur geänderte* stehen oben.
- **Handbuch:** eine neue Seite *Handbuch* für jedes Auto: importiere eine PDF (mit Textebene), eine EPUB- oder eine Text- / Markdown-Datei; Kapitel gruppiert wie im Original, eine Suche mit markierten Treffern auf der Seite, „Weiterlesen“, antippbare „Seite 137“-Verweise und ein **EPUB-Export**. Die Datei bleibt auf deinem Server.
- **Zusatzarbeiten (früher Wartung) wie im Original:** oben der aktuelle Kilometerstand mit Status, je Arbeit eine Karte (Icon, Intervall, Fortschrittsbalken, zuletzt / nächste, ein Kilometerfeld mit *Zurücksetzen*, ein Menü zum Bearbeiten) und ein Knopf, der vorgegebene Arbeiten mit Richtwerten hinzufügt. *Wartung* heißt jetzt überall *Zusatzarbeiten*.
- **Reifen wie im Original:** eine Karte je Reifensatz (*Jetzt montiert* oder ein Knopf *Montieren*, ein Stift), der Luftdruck als große Kacheln für normale Nutzung und voll beladen (vorne / hinten), die Größen von Vorder- und Hinterachse (eine eigene Hinterachse ist möglich), Notizen. Der Stift öffnet die Satzdaten und den Luftdruck.
- **Umbauten wie im Original:** oben eine Schnell-Eingabe (*z. B. Dashcam eingebaut* + *Hinzufügen*), darunter eine schlichte Liste mit Punkt, Stift (Datum, Kilometerstand, Kosten, Notiz bearbeiten) und Kreuz (Löschen) je Eintrag, dazu eine Suche.
- **Protokolle je Plugin:** der Eintrag *Protokolle* unter Weiteres entfällt. Jedes Plugin und jede Integration hat eine eigene, einfache Protokollseite (Knopf *Protokolle* auf ihrer Karte): der Schalter für mehr Details, nur SEINE Zeilen, die Aufrufe (eingeklappt) und *Leeren*. Die alte gemeinsame Seite führt zu den Plugins.
- **Tanken + Tankstellen auf einer Seite:** *Tanken* enthält jetzt oben die Tankstellensuche (zugeklappt) und darunter die Tankungen, nach Monaten in aufklappbaren Bereichen gruppiert, mit schmalen Zeilen, Suche, einem Stift je Tankung (Bearbeiten, Löschen) und einem **+** zum Hinzufügen. Die eigene Seite *Tankstellen* entfällt (die alte Adresse führt hierher).
- **Fahrtenkarte wie im Original:** oben Uhrzeit und ein *Route*-Zeichen, die Strecke groß mit Dauer / Ø Tempo / Spitze, Verbrauchs-Chips (eine Schätzung aus Durchschnitt und Preis des Autos), die Routenkarte mit ihrer Punktezeile, die Kacheln *Fahrstil* (Beschleunigen, Bremsen mit kräftigen Bremsungen, Ø in Bewegung, Standzeit) aus den aufgezeichneten Positionen und der GPX-Download. Ohne aufgezeichnete Positionen kommen Dauer und Ø aus den eingetragenen Zeiten.
- **Fahrtenkarte:** tippe auf eine Fahrt, und ihre Karte öffnet sich – die Strecke groß, Dauer, Ø Tempo und Spitze sowie die Route auf der Karte, nach Tempo eingefärbt (Blau langsam bis Rot ab 130 km/h; ohne Karte gezeichnet, wenn Online-Karten aus sind), dazu der GPX-Download.
- **Fahrten + Km-Zähler auf einer Seite:** *Fahrten* enthält jetzt oben die Km-Zähler (Zeilen mit gefahrener Strecke, Bearbeiten, Hinzufügen, Löschen) und darunter die Fahrten, nach Monaten in aufklappbaren Bereichen gruppiert, mit schmalen Zeilen, Suche, einem Stift je Fahrt (Bearbeiten, Löschen) und einem **+**, um eine Fahrt von Hand nachzutragen. Export (PDF / CSV) und GPX-Import stehen in einem zugeklappten Bereich am Ende. Die eigene Seite *Km-Zähler* entfällt.
- **Fahrzeugkarte in Weiteres:** der Wechseln-Knopf erscheint nur noch, wenn es mehr als ein Auto gibt.
- **Kopf des Fahrzeugpasses:** oben Name, Kennzeichen und *Marke Modell Variante*, darunter eine Reihe Chips mit Baujahr, Kraftstoff, Leistung, Getriebe und Kilometerstand, dann die FIN. Diese Werte wiederholen sich nicht mehr als Kacheln in den Gruppen darunter.
- **Fahrzeugpass:** leere Felder werden nicht mehr als „–“-Kacheln gezeigt (nur was du eingetragen hast), die Schlüsselnummern sind aus dem Pass raus (bleiben im Formular), und die Gitterlinien sind sauber gezeichnet – eine Kachel, die allein steht, läuft über die volle Breite.
- **Fahrzeugpass:** ein gleichmäßiger Rhythmus - jeder Block beginnt 20 px unter dem vorigen, jede Überschrift sitzt 8 px über ihrem Inhalt.
- **Ausstattung:** die Überschrift ist bündig mit den anderen und zeigt die Anzahl der Merkmale daneben; die extra Zählzeile entfällt.
- **Fahrzeugpass:** *Notizen* stehen über der Ausstattung. Im Fahrzeugformular sind *Sichern* und *Verwalten* eine aufgeräumte Karte (Sicherung, Archivieren, Löschen als Zeilen mit kurzem Text und leichtem Knopf); der Archiv-Knopf heißt wieder *Wieder aktivieren*.
- **Ausstattung:** die Bereiche (Komfort, Sitze, Bedienelemente, Licht, Linien & Pakete, Interieur, Räder & Reifen, Technik & Sicherheit, Exterieur, Infotainment, Assistenzsysteme, Verglasung & Dach - zwölf, in jeder Sprache übersetzt) sind für jedes Auto derselbe feste Satz und immer da; sie lassen sich nur nach oben und unten sortieren (Pfeil-Knöpfe im Bereich). Niemand muss Bereiche anlegen oder bearbeiten, und es gibt keine fertige Merkmalsliste: jeder trägt seine Merkmale je Bereich selbst ein.
- **Knöpfe:** Nebenaktionen sind überall leichte, umrandete Knöpfe (Löschen rot umrandet, kein gefüllter Block), Knopfreihen bleiben einzeilig; nur die eine Hauptaktion einer Seite ist ein gefüllter Hauptknopf.
- **Ausstattung:** jeder Bereich hat *Merkmal hinzufügen*, ein **+** neben der Überschrift legt einen Bereich an; entfernt wird ein Merkmal im Bearbeiten-Formular. Die Chips *Nächste HU* und *Wartung* im Dashboard haben Icons bekommen, sie sind wie die oberen Chips aufgebaut (links links, rechts rechts, Icon in der Statusfarbe).
- **Fahrzeugpass:** ein Wert, der allein links steht (z. B. der Kilometerstand), läuft jetzt über die volle Breite; die Ausstattungszeilen sind schmaler.
- **Ausstattung wie im Original neu gebaut:** oben Suchfeld und Zähler, jeder Bereich ist eine zugeklappte Zeile (Icon, Name, *n von m*), die sich zu den Gruppen *Serie / Sonderausstattung / Nachgerüstet / Nicht verbaut* mit grünen, blauen und roten Zeichen öffnet. Jedes Merkmal hat rechts einen eigenen Bearbeiten-Knopf (Text, Code, Status und die Kategorie, in die es gehört - das verschiebt es). Die Legende steht unten in einer Zeile.
- **Fahrzeugkarte in Weiteres** ist jetzt EIN Block mit der Liste: das eigene Icon des Autos (das Home-Bildschirm-Icon dieses Autos, etwas größer) mit Name und Wechseln-Knopf oben, der Fahrzeugpass als zweite Zeile unter dem Namen (keine eigene Zeile), dann die Seiten. Tippe auf das Icon, um ein eigenes Bild für dieses Auto hochzuladen (mittig und vollflächig quadratisch zugeschnitten).

## 0.3.359
- **Fahrzeugpass:** die Fahrzeugkarte in *Weiteres* (und der Seitenliste) zeigt oben den Namen mit einem *Wechseln*-Knopf (bei nur einem Auto führt er zur Fahrzeugliste) und darunter den **Fahrzeugpass** als Zeile wie alle anderen; das Icon ist ein Auto von vorne. Dieselbe feste erste Zeile steht in *Navigation verwalten*. Die FIN steht oben im Fahrzeugpass mit Kopierknopf. Neue Liste **Ausstattungsmerkmale** (Kategorien mit Icon, Status Serie / Sonder / Nachgerüstet / Nicht verbaut mit grünem, blauem und rotem Zeichen, optionaler Code wie eine PR-Nummer, eine neutrale Startliste, Bearbeiten je Kategorie). Die Seiten-Icons in *Navigation verwalten* sehen jetzt exakt aus wie in *Weiteres*.

## 0.3.356
- **Navigation:** die erste Karte eines Autos unter *Weiteres* ist jetzt eine feste zweizeilige Karte: oben Fahrzeugname und Kennzeichen, darunter der **Fahrzeugpass** (früher *Fahrzeugdaten*). *Navigation verwalten* enthält jetzt den Ein-/Aus-Schalter jeder Seite und jeder Integration (die eigene Karte *Integrationen* entfällt); ausgeschaltete Seiten bleiben gelistet. Die Seiten-Icons sind farbige Glaskacheln, überall gleich.
- *Einstellungen > System* ist am Handy wieder einspaltig. *Meine Vorlieben* heißt jetzt *Persönliche Einstellungen*.

## 0.3.355
- **System-Seite aufgeräumt:** die Port-Zeile ist kurz (*Port: Aus / An, durch Benutzer geschützt*), die lange Anleitung „Wie mache ich es von außen erreichbar?“ ist weg (sie steht in der Doku; **Über → Hilfe** öffnet sie auf GitHub). Passkeys und Web-Push sind ausgegraut mit *Die externe URL muss gesetzt werden.*, bis eine externe URL existiert.
- **Eigenes Symbol:** jedes Bild (PNG, JPEG, WebP, GIF, BMP, TIFF) wird auf ein Quadrat aufgefüllt, ohne Beschnitt und ohne Verzerrung.
- *Fahrzeug aus einer Sicherung wiederherstellen* steht jetzt am Ende der Fahrzeugliste.
- Das eigene Design eines Autos gilt jetzt auch auf seiner *Mehr*-Seite.

## 0.3.354
- **Einstellungen → Benutzer neu gestaltet** im eigenen Look der App: eine kompakte Karte je Thema, Zeilen mit kleinem *Ändern*-Knopf statt Klappfeilen, die Abmelde-Knöpfe am Ende. Wiederherstellungscodes entfallen (ein vergessenes Passwort wird im Home-Assistant-Panel neu gesetzt). Der erklärende Text ist kurz und verschwindet, wenn du die Seite schon über den Port nutzt. Bei gesetztem Port liegen Status, Adresse und Sperr-Regeln, Design und Tipp-Rückmeldung unter Benutzer, ohne Port bleiben sie unter System. Checkboxen sind in der Farbe des Designs gezeichnet.

## 0.3.351
- *Einstellungen → Benutzer*: Der Status behauptet nicht mehr, der Direktzugriff sei aktiv, wenn kein Port gesetzt ist. Ohne Port steht dort, dass Car Assistant nur über Home Assistant erreichbar ist und der Login gilt, sobald ein Port gesetzt ist.

## 0.3.350
- Die Adresse des eingebauten Icons ändert sich mit jeder App-Version, damit ein Handy (und jeder Zwischenspeicher) nach einem Update das neue Icon holt statt das alte zu behalten.

## 0.3.349
- iPhone-Icon: Der Ring folgt jetzt genau der glatten Form, die iOS aus einem Home-Bildschirm-Icon ausschneidet; er ist überall gleich dick, die Ecken passen perfekt. (Alten Home-Bildschirm-Link löschen und neu setzen: iOS behält sonst das alte Icon.)

## 0.3.348
- **Das System und jedes Auto sind eigene Web-Apps:** Das Manifest jedes Autos hat eigenen Namen, eigenes Icon, eigene Farben (sein Design) und einen Geltungsbereich, der an den Seiten dieses Autos endet; so kann jedes Auto einzeln auf den iPhone-Home-Bildschirm. Innerhalb eines Autos oder des Systems wechseln die Seiten sofort; ein anderes Auto oder das System ist eine eigene Seite.

## 0.3.347
- **Icons für ein Handy, das nicht angemeldet ist:** Die zwei Adressen, die iOS von sich aus abfragt (`/apple-touch-icon.png`, `/apple-touch-icon-precomposed.png`), lagen hinter der Anmeldung, und die „Gesperrt“-Seite (Port gesetzt, noch kein Benutzer) nannte gar kein Icon. Beides behoben: Icons werden ohne Anmeldung geliefert (sie verraten nichts über die Autos) und jede Seite nennt sie. Die Seiten eines Autos nehmen weiter das eigene hochgeladene Icon dieses Autos.

## 0.3.346
- Anmelde-Sperre: Die Meldung nennt jetzt die echten Minuten aus der Einstellung (bei Passkey und Passwort-Wiederherstellung stand immer 15). Der Passkey-Ablauf (registrieren, anmelden, wiederholte oder gefälschte Antworten abgelehnt) ist mit einem Software-Authenticator getestet.

## 0.3.345
- **Neue App-Icons im neuen Look für jedes Gerät:** Der iPhone-Home-Bildschirm bekommt ein volles Quadrat (iOS rundet selbst ab, keine schwarzen Ecken), Android ein maskierbares Icon in der Sicherheitszone, Browser-Tabs ein scharfes SVG-Favicon. Jede Größe hat dieselbe Kontur und denselben Abstand zwischen Auto und Kontur. Eigene hochgeladene Icons funktionieren weiter (auch als maskierbar).

## 0.3.344
- Der Slogan „Drive · Log · Go“ steht überall im Grün der App (Seitenleiste, Über, Anmeldung, Sperrseite).

## 0.3.343
- Die Anmeldeseite hat denselben Look: sanftes Rot-Grün-Licht, Glaskarte, das Logo mit den bewegten Linien.

## 0.3.342
- Die Seite, die bei einem Direktaufruf ohne Benutzer erscheint, ist jetzt gestaltet: Logo mit den bewegten Linien, sanfter Rot-Grün-Verlauf, ein klares „Gesperrt“-Schild. Sie braucht keine Datei der App.

## 0.3.341
- Nirgends wird mehr ein Port vorgeschlagen (weder 8321 noch 8099): Die Texte sagen, dass jeder einen beliebigen freien Port in Home Assistant wählt.

## 0.3.340
- README (Englisch und Deutsch) auf den neuesten Stand gebracht: Plugins als Anbindung nach außen, Quellen und Plugin-Dienste, Reifendruck, Sicherungen, Demo, Port- und Benutzerregel, Link zur Plugin-Anleitung.

## 0.3.339
- Über-Seite: mehr Effekte - sehr feine Linien mit leuchtenden Rot-zu-Grün-Lichtstreifen, die zum Auto laufen, ein langsam atmendes Glühen dahinter und ein Glanz, der über den Ring gleitet (alles aus bei reduzierter Bewegung).

## 0.3.338
- Das Auto im Logo links oben ist wieder etwas kleiner (wie vorher).

## 0.3.337
- Über-Seite: Das Logo ist genau so breit wie der Name darunter; die Linien hinter dem Auto sind dünne Farbverläufe (Rot zu Grün), die ganz hinter dem Auto verschwinden, mit einem sanften Licht, das an ihnen entlangläuft.

## 0.3.336
- **Neues Logo als echte Vektorgrafik** (das Auto neu gezeichnet nach dem großen Original: scharf in jeder Größe): in der Seitenleiste und auf der Über-Seite, dort groß mit leichten rot-grünen Signalen, die hinter dem Auto an den Linien entlanglaufen (animiert, ausgeschaltet bei reduzierter Bewegung). GitHub-Logo, Add-on-Icon und Titelbild folgen demselben Look; `docs/logo.svg` ist die Quelle.

## 0.3.335
- Das Demo-Plugin der Standardquelle wird in der Plugin-Liste nicht mehr zur Auswahl angeboten (es gehört nur zu den beiden Demo-Autos, die es weiter selbst installieren). Die Demo-Autos haben jetzt alle Fahrzeugfelder gefüllt und empfohlene Reifendrücke.

## 0.3.334
- Die beiden Demo-Autos (Diesel, Elektro) starten mit lauter kleinen Home-Widgets. `tools/make_demo_vehicles.py` baut sie so.

## 0.3.333
- Die Logo-Kachel links oben hat mehr Kontur (der Ring wächst nach innen, die Größe bleibt gleich). Die Liste neben der Seite (*Weiteres*) zeigt keinen eigenen Zurück-Pfeil mehr.

## 0.3.332
- Die Hinweise unter *Einstellungen → System* sprechen nicht mehr von den entfernten App-Optionen (Option für die externe Adresse, Standard-Port 8321).

## 0.3.331
- **Sofortige Seitenwechsel:** Ein Klick auf einen Link der App lädt die nächste Seite im Hintergrund und tauscht sie ohne Neuladen des Browsers ein (nichts blitzt, Styles und Skripte bleiben geladen; der Browser blendet zwischen den Seiten über). Formulare, Downloads und die Anmeldung bleiben normale Seitenaufrufe. Jede Antwort trägt außerdem einen `Server-Timing`-Header, damit der Netzwerk-Tab des Browsers zeigt, wie lange die App selbst brauchte.

## 0.3.330
- **Schnellere Seiten:** Einstellungen werden einmal gelesen und kurz gemerkt (eine Seite öffnete etwa 30 Datenbankverbindungen, jetzt etwa 5), der Datenbankmodus wird einmal statt bei jeder Verbindung gesetzt. Auf breiten Bildschirmen entfällt der einfache Zurück-Pfeil zu *Weiteres*, weil die Liste neben der Seite steht.

## 0.3.329
- Auch die letzten Reste der entfernten App-Optionen (Benachrichtigungsdienst, Sprache, externe Adresse, MQTT-Schalter) sind aus dem Code raus; alles wird in der App eingestellt.

## 0.3.328
- **Konfiguration in Home Assistant: nur noch die Log-Stufe.** Sprache, Erinnerungen aufs Handy, MQTT-Sensoren und die externe Adresse stellst du in der App ein (Einstellungen / Integrationen), die Optionen entfallen. MQTT-Sensoren sind aus, bis du sie einschaltest.

## 0.3.327
- **Reifen:** Empfohlene Reifendrücke je Saison (Tabs Sommer / Winter / Ganzjahr, Vorder- und Hinterachse, änderbar); darunter die zuletzt vom Auto gemeldeten Drücke, wenn ein Plugin sie liefert (bis dahin ein roter Strich). Die Kachel „Eingelagert bei“ entfällt, wenn sie leer ist. In der Fahrzeug-Sicherung enthalten.

## 0.3.326
- **Seiten laden in Home Assistant schneller:** Die Antworten von Home Assistant und dem Supervisor (Währung und Land, eingestellter Port, Liste der Entitäten) werden kurz gemerkt, statt bei jedem Seitenaufruf neu abgefragt zu werden.

## 0.3.325
- **Konfiguration vereinfacht:** Die Option *Wer darf den Port öffnen* entfällt. Der Port ist standardmäßig leer; trage einen ein (Vorschlag 8321), um die Webseite von außen zu erreichen - das geht nur mit Benutzer (Name und Passwort). Standardwerte sind jetzt leer/aus, Log-Stufe `error`.

## 0.3.324
- `tools/check_plugin.py` läuft wieder mit einfachem Python (die Verschlüsselungs-Bibliothek wird nur geladen, wenn wirklich ein Geheimnis gespeichert wird).

## 0.3.323
- **Die Konfiguration in Home Assistant ist aufgeräumt:** Die Option für das alte gemeinsame Passwort ist weg (ein direkter Besuch braucht einen Benutzer der App, sonst nichts); die übrigen Optionen haben kurze, einfache Namen und Beschreibungen auf Deutsch und Englisch. Direktzugriff ganz ohne Benutzer zeigt die Seite, die es erklärt.

## 0.3.322
- **Werte-Kacheln auf Home:** Ein Plugin oder eine Integration kann kleine Kacheln auf die Home-Seite legen (`tiles` in `plugin.json`): Der Wert kommt aus einem gelieferten Rohsignal oder einer Standardzahl der API, mit Einheit und Nachkommastellen. Eine Kachel erscheint nur, solange das Plugin läuft und ein Wert da ist; sie lässt sich wie jedes Widget verschieben, in der Größe ändern und ausblenden.

## 0.3.321
- **Geheimnisse liegen verschlüsselt in der Datenbank:** Die Passwörter in den Einstellungen eines Plugins und der Zugangsschlüssel einer Quelle werden verschlüsselt gespeichert (Schlüssel in `secret.key` im Datenordner, nur für die App lesbar, nicht Teil einer Sicherung). Alte Klartext-Werte werden weiter gelesen und beim nächsten Speichern verschlüsselt.
- **Menüpunkt *Protokolle*** unter *Mehr* führt zur Seite mit Protokollen, Verkehr und Debug des Autos.
- Die öffentlichen Pakete (Coding, Webradio, Kraftstoff-Additiv) haben jetzt Icon, Beschreibungstext und Schnittstellen (Versionen in der Quellen-Repository erhöht).

## 0.3.320
- **Wer den Port öffnen darf:** Eine neue Add-on-Option *Wer darf den Port öffnen* - `home_assistant` (nur über das Home-Assistant-Panel), `home_network` (auch direkt aus deinem eigenen Netz, VPN-Bereiche eingeschlossen) oder `everywhere` (auch das Internet); Standard `everywhere`. Ein Benutzer muss sich immer anmelden, und ohne Benutzer bleibt der Direktzugriff gesperrt. Home Assistant kann einen Port nicht „nur ins Heimnetz“ veröffentlichen, deshalb schaut die App auf die Adresse, von der eine Verbindung kommt; hinter einem Reverse-Proxy oder Tunnel liest sie auch die weitergegebenen Adressen und zählt eine Anfrage als Internet, wenn eine davon öffentlich ist. Eine abgelehnte direkte Verbindung bekommt jetzt eine freundliche Seite, die sagt, warum, statt einer nackten Zeile. *Einstellungen → System* zeigt den Modus.
- **Die Konfiguration in Home Assistant ist verständlicher:** Die Optionen stehen in sinnvoller Reihenfolge mit klaren Namen und Beschreibungen (Deutsch und Englisch), das alte gemeinsame Passwort ist als solches gekennzeichnet, der Port hat eine Erklärung.

## 0.3.319
- **Dateien eines Pakets:** Ein Paket darf geprüfte Binärdateien mitbringen (`files`: `.jar .zip .bin .json .txt .md .pdf`, höchstens 10, je 8 MB, zusammen 20 MB, jede mit sha256 und Größe - auch in `plugins/index.json` genannt), die die App selbst ausliefert, ohne dass ein Dienst läuft. Sie liegen schreibgeschützt in einem eigenen Ordner, werden nie geöffnet oder ausgeführt und gehen nur an angemeldete Personen (`/plugins/<id>/files/<Name>`, `attachment`, `no-store`). Sie stehen mit Prüfsummen auf der Freigabe-Seite und der Paketseite; eine neue Version mit anderen Dateien braucht eine neue Freigabe; beim Entfernen des Plugins werden sie gelöscht. **Bundles** bauen auf Abruf ein Zip aus Dateien des Pakets (feste Reihenfolge und Zeiten, jedes Mal dieselben Bytes). Gezeigt als Gruppe *Dateien* auf *Schnittstellen* und der Einstellungsseite; `{file:Name}` in `docs` wird zum Link. `tools/build_plugin_package.py` und `tools/check_plugin.py` kennen sie.

## 0.3.318
- **Dateien zum Herunterladen:** Ein Plugin listet Dateien, die sein Dienst anbietet (`downloads` in der `plugin.json`, unter seinen Adressen); die App zeigt Knöpfe auf der Einstellungsseite und der Seite *Schnittstellen*. Nicht öffentliche Adressen funktionieren auch für eine angemeldete Person von außen (vorher: nur aus Home Assistant). Binäre Antworten und `Content-Disposition` gehen durch den Proxy (getestet).
- **Ein Plugin mit Dienst UND Anbindungsdatei hat ein Token** (vorher konnte die Datei keines bekommen): einmal beim Einrichten angezeigt, dasselbe geht an den Dienst; *Neues Token* erneuert beides und startet den Dienst neu; *Ich habe das Token schon* funktioniert auch dafür.
- **Neue Anleitung:** `docs/plugin-guide.de.md` - ein Plugin von Null bis in eine Quelle in acht Schritten (Ordner, plugin.json, Einstellungen, Connector-API, Dienst, Downloads, Schnittstellen, Prüfen und Veröffentlichen).

## 0.3.317
- **Ein Plugin ist eine Verbindung nach außen:** Die Docs und die Regeln sagen es jetzt klar - zu einem Auto, einem Webdienst, bei dem du dich anmeldest, einem Cloud-Konto, einem Gerät, zu allem. Die Zugangsdaten sind Einstellungen des Plugins (ein `password`-Feld); sie sind nicht Teil einer Fahrzeugsicherung. Ein Dienst kann die Hosts angeben, mit denen er spricht (`service.connects`), gezeigt auf der Freigabe-Seite (eine Änderung braucht eine neue Freigabe).

## 0.3.316
- **Schnittstellen-Seite je Paket:** Jede Kachel hat einen Knopf *Schnittstellen*: eine Seite mit allem, was ein Paket anbietet oder nutzt (sendet an die App, liest von der App, bietet selbst an, Einstellungen), angegeben in seiner `plugin.json` (`interfaces`, `docs`) und *gesehen* (wirklich genutzt: Adresse, Namen der Felder, wie oft, wann - nie Werte, immer vermerkt, mit dem Paket gelöscht). Die Adressen eines Dienstes, die Seiten einer Integration und die Anbindungsdatei werden von selbst aufgeführt. Außerdem behoben: Beim Entfernen eines Plugins wird auch sein beobachteter Verkehr gelöscht.

## 0.3.315
- **Vorhandenes Token für die Anbindungsdatei:** Auf der Einstellungsseite eines Plugins mit Anbindungsdatei gibt es neben *Neues Token* einen zweiten Weg: *Ich habe das Token schon*. Das eingegebene Token wird mit dem gespeicherten Fingerabdruck verglichen; stimmt es, wird die Anbindungsdatei mit diesem Token noch einmal heruntergeladen - es entsteht kein neues Token. Falsche Eingaben bekommen eine klare Meldung und ändern nichts; das Token wird nie angezeigt oder protokolliert; nur Administrator; fünf falsche Versuche in 15 Minuten stoppen weiteres Raten.

## 0.3.314
- **Zurück ist immer da:** Auf breiten Bildschirmen war der Zurück-Knopf auf jeder Seite unter *Mehr* ausgeblendet (die Liste links sollte ihn ersetzen). Jetzt erscheint er auf jeder Seite, die irgendwohin führt, bei jeder Bildschirmgröße. Die Protokollseite eines Plugins zeigt die Plugin-Auswahl immer, auch wenn es noch keine Zeilen hat.

## 0.3.313
- **Einstellungen von Plugins sind eine Seite, mit vielen weiteren Feldarten:** Das Pop-up ist weg (auch der Zugangsschlüssel einer Quelle). *Einstellungen* öffnet eine Seite mit festem *Zurück* zur *Verwaltung* (auch auf breiten Bildschirmen). Neue Feldarten, dargestellt wie die Einstellungen von Home Assistant: Schieberegler, Auswahlknöpfe (Radio), Kontrollkästchen-Gruppe (`multiselect`), URL, E-Mail, Uhrzeit, Datum, Farbe, Überschriften (`section`) und Texte (`info`), dazu `required`, `placeholder`, `unit` und `show_if` (ein Feld erscheint nur, solange eine andere Einstellung einen Wert hat). Falsche Eingaben werden benannt, und es wird nichts gespeichert, bis sie korrigiert sind. Ein Dienst bekommt typisierte Werte in `settings.json`. Bis zu 40 Felder.
- *Verwaltung* ist wieder einspaltig; die Knöpfe *Datei installieren* und *Quelle hinzufügen* stehen unter den Kacheln von *Hinzufügen*; *Quellen* zeigt das Formular zum Hinzufügen zuletzt und den Zugangsschlüssel als Knopf.
- Seiten, die irgendwohin führen, haben ein **festes Zurück** (ein Paket, die Quellen, Debug, Dienst-Freigabe, Fahrt, Bericht, Bibliothek, Widgets ...), nie eine Adresse aus einem Link.

## 0.3.312
- **Plugins und Integrationen als Kacheln:** Die drei Tabs sind klarer. *Hinzufügen* hat den Knopf *Liste aktualisieren*, *Verwaltung* hat *Nach Updates suchen* (sagt, was gefunden wurde), *Quellen* hat keinen Update-Knopf mehr. Pakete erscheinen als Kacheln mit Icon (aus dem Index der Quelle oder dem Plugin), Name, Kurztext und Zustand; „Datei installieren“ und „Quelle hinzufügen“ sind Kacheln am Ende. Neu (freiwillig): *Einstellungen → System → Paket-Updates* liest die Quellen einmal am Tag.
- **Protokolle je Plugin:** Jede Kachel hat *Protokoll* und einen eigenen *Debug*-Knopf (mehr Details nur für dieses Plugin, bis er ausgeschaltet wird); Protokolle bleiben 1, 7 oder 30 Tage (*Einstellungen → System*). Englischen Tab-Namen korrigiert (*Manage* bei beiden).
- **Reichweite und Tank:** Die Menge im Tank kann geliefert werden (`fuel_amount`); ein Elektroauto liest seinen Batteriestand für die Prozent; Liter / kWh erscheinen neben den Prozent auch ohne Reichweite.
- **Für Plugin-Autoren:** `tools/check_plugin.py` prüft ein Paket und nennt Tippfehler und falsche Icons; `docs/icons.de.md` listet die Icon-Namen.

## 0.3.311
- **Plugins und Dienste beobachten:** Die Seite *Debug & Log* hat eine Ansicht *Verkehr* (solange Debug an ist: jeder Aufruf eines Plugins an die API und jede Anfrage auf eine Adresse seines Dienstes - Zeit, Status, Adresse, Größe, Dauer, Feldnamen, nie Werte) und zeigt, was das Add-on mit einem Dienst tut (Installation, pip-Fehler, Start, Stopp, Absturz mit Exit-Code und Pause) - immer, als Zeilen im Log des Plugins, filterbar je Plugin und mit dem Plugin gelöscht.

## 0.3.310
- **Einstellungen → System sagt die Wahrheit zum Direktzugriff:** Es zeigte *Aus*, sobald die alte Passwort-Option leer war, auch bei gesetztem Port. Jetzt fragt es Home Assistant nach dem Port und sagt: aus (kein Port), an (durch deine Benutzer geschützt), an (altes Passwort), gesperrt (Port, aber noch kein Benutzer) oder unbekannt. Ein neuer Text erklärt, wo was eingestellt wird: der **Port nur in Home Assistant** (Apps → Car Assistant → Konfiguration → Netzwerk), die **externe Adresse hier oder in den App-Optionen** (die Option gilt zuerst). Die Passwort-Option ist als alt markiert - leer lassen und Benutzer nutzen. Die Konfigurationstexte in Home Assistant sagen dasselbe.

## 0.3.309
- **Plugin-Protokolle:** Log-Zeilen gehören jetzt zu ihrem Plugin (auch die Ausgabe des Dienstes eines Plugins). *Einstellungen → System → Plugin-Protokolle* legt fest, wie viele Zeilen jedes Plugin behalten darf (200 bis 20 000, Standard 1000; die ältesten gehen zuerst, ein gesprächiges Plugin verdrängt kein anderes) und kann alle löschen. Die Seite *Debug & Log* lässt sich je Plugin filtern und zeigt, wer eine Zeile geschrieben hat. Beim Entfernen eines Plugins werden alle seine Log-Zeilen gelöscht.

## 0.3.308
- **Plugins mit Dienst:** Ein Plugin aus einer Quelle darf ein eigenes Programm mitbringen, das im Add-on selbst läuft (kein zweiter Container). Strenge Regeln: nur lesbare Textdateien, sha256 des Index geprüft, ein Administrator gibt es auf einer Seite frei, die alles auflistet (eine geänderte Beschreibung braucht eine neue Freigabe), eigener Prozess, eigene virtuelle Umgebung und eigener unprivilegierter Benutzer mit Grenzen, saubere Umgebung (kein Home-Assistant-Token, keine Datenbank), die Connector-API als einzige Tür zur App. Öffentliche Adressen (zum Beispiel für das Auto) werden unverändert weitergereicht. Start / Stopp auf der Plugin-Karte; nach einem Absturz startet er mit wachsender Pause neu; Entfernen räumt alles auf. Neu: `tools/build_plugin_package.py` und das Beispiel `docs/examples/echo-service`. Siehe docs/plugins.de.md.

## 0.3.307
- **Anbindungsdatei für Plugins:** Die Beschreibung eines Plugins kann `connection_file` enthalten (Dateiname und Text-Vorlage mit `{token}`, `{vehicle}`, `{url}` und den Einstellungen als `{key}`). Wenn das Token angezeigt wird (Einrichten oder *Neues Token*), gibt es einen Download-Knopf: Die Datei enthält schon das Token und die Einstellungen des Plugins, ein Gerät im Auto braucht nur diese Datei neben sich. Zeilen mit leerem Wert entfallen. Nichts wird gespeichert oder ausgeführt. Der Standardwert einer Einstellung darf jetzt bis zu 200 Zeichen lang sein (vorher 60).

## 0.3.307
- **Connector-API:** Ereignisse (`/events`, zum Beispiel gelesene Verkehrszeichen oder überfahrene Ortsgrenzen, die neuesten 2000 bleiben), eine vom Plugin bemerkte Tankung (`/refuel`, kommt ins Tankbuch, Doppelte werden ignoriert) und der Sendetakt (`interval_s` in `control`, einstellbar auf der Seite *Debug & Log*).
- **Fahrzeugdatei:** Das Dateiformat ist beschrieben (`docs/vehicle-file.de.md`) und hat ein Beispielskript - der Weg, ein Auto aus einem anderen Programm zu holen.

## 0.3.306
- **Fahrten aus der Spur:** Positionen, die ein Plugin an `/track` schickt, werden von selbst zu Fahrten im Fahrtenbuch: Eine Fahrt endet nach zehn Minuten ohne Punkt; Datum, Zeiten, Start-/Zielort, Strecke und Route werden gefüllt (als aus der Spur entstanden markiert). Sehr kurze Strecken fallen weg.

## 0.3.305
- **Vorlieben je Benutzer:** Unter *Einstellungen → Benutzer → Meine Vorlieben* wählt jeder angemeldete Benutzer das Auto, das zuerst öffnet (oder wird gefragt); die Tipp-Rückmeldung wird jetzt ebenfalls je Benutzer gespeichert. Was nicht gesetzt ist, folgt den Systemeinstellungen.

## 0.3.304
- **Connector-API, mehr Anschlüsse:** gzip-Anfragen; ein Spur-Endpunkt für Fahrten (`/track`, viele Punkte, setzt auch die aktuelle Position); Rohsignale (`/signals`) für alles ohne Standardfeld, gezeigt auf der Debug-Seite; Plugins können Einträge einer Integrationsseite anlegen, ändern und löschen (`POST /modules/<Integration>/<Seite>`, zum Beispiel die Steuergeräte von Coding); neue Felder AdBlue-Stand/Reichweite, Ölstand/Warnung und das aktuelle Tempolimit (auch in den Fahrzeugdaten). Body-Grenze 20 kB. Siehe docs/api.de.md und docs/plugins.de.md.

## 0.3.303
- **Kleinigkeiten:** Runder Plus-Knopf (oben rechts) bei Integrationen, Plugins und Quellen; das Angebot *Typische Punkte anlegen* bei den Wartungsaufgaben entfällt (du trägst deine eigenen ein); ein Video bekommt ein gespeichertes Vorschaubild (der Browser nimmt es beim Hochladen auf), die Bibliothek lädt die Videos nicht mehr nur für Vorschaubilder. Das Vorschaubild ist Teil der Fahrzeugsicherung.

## 0.3.302
- Aufräumen: Das ungenutzte eingebaute Paketangebot (Code und Karte) ist entfernt.

## 0.3.301
- **Versteckte Widgets:** Ein ausgeschaltetes Widget (Auge) ist auf der Startseite wieder wirklich weg; es erscheint nur gedimmt, solange du bearbeitest.

## 0.3.300
- **Webradio und Kraftstoff-Additiv in der Liste:** Der eingebaute Webradio-Platzhalter entfällt – Webradio, Coding und Kraftstoff-Additiv kommen nur noch aus den Quellen (einmal *Alle Quellen aktualisieren* tippen). Ein früher aus einer Datei installiertes Paket wird von seiner Quelle übernommen, wenn du es von dort installierst; Einstellungen und Einträge bleiben.

## 0.3.299
- **Benachrichtigungen je Benutzer:** Unter *Einstellungen → Benutzer* wählt jeder angemeldete Benutzer seinen eigenen Home-Assistant-Benachrichtigungsdienst und welche Ereignisse er will: Wartung fällig, Termine, Erinnerungen von Integrationen (zum Beispiel Kraftstoff-Additiv), Meldungen des Autos, Türen oder Fenster offen – dazu ein Knopf *Test senden*. Alles ist optional; es wird nichts gesendet, bis ein Dienst eingetragen und ein Ereignis angekreuzt ist. Jeder Benutzer wird über einen Punkt nur alle paar Tage informiert. Der allgemeine Dienst aus den Add-on-Optionen funktioniert wie bisher.

## 0.3.298
- **Design je Auto:** In den Fahrzeugdaten kann ein Auto *Wie das System* oder ein eigenes Design (Farbthema) wählen. Es gilt auf den Seiten dieses Autos; überall sonst bleibt das Systemdesign.

## 0.3.297
- **Seiten von Integrationen:** ein Suchfeld (`"search": true` an einer Seite), der Filter *Nur geänderte* bei Seiten mit Hex-Vergleich, und ein Tipp auf ein Byte zeigt seine Bits (alt oben, neu unten, geänderte Bits markiert). *Coding* und *Webradio* nutzen die Suche (Version 2 im Quellen-Repository).

## 0.3.295
- **Erinnerungen und Dashboard-Widgets von Integrationen (erstes Beispiel: *Kraftstoff-Additiv*):** Eine Integration kann Erinnerungsregeln beschreiben – „wieder nach N Kilometern“ oder „nach N Tankungen“, mit den Zahlen aus ihren Einstellungen (Standardwerte für Einstellungen sind neu). Die App zählt aus Kilometerstand und Tank-Einträgen; *Erledigt* beginnt die Zählung neu. Eine laufende Integration mit Erinnerung bekommt eine Karte auf der Seite *Tanken* und ein Widget auf dem Dashboard (verschiebbar wie jedes Widget). Alles ist optional: Es passiert nichts, bis die Integration installiert ist und läuft. Das Paket *Kraftstoff-Additiv* liegt im Quellen-Repository.

## 0.3.294
- Die Startseite `/` (wo ein Auto gewählt wird) wählt kein Auto mehr vor: Die Seitenleiste nennt keins (Name und Slogan stehen dann mittig neben dem Logo), und die Leiste hat keine Auto-Seiten, bis du eins wählst.
- Seitenleiste: Unter dem Namen steht immer der Slogan *Drive · Log · Go*, darunter in einer eigenen festen Zeile das Auto, zu dem die Navigation gehört (mit dem Symbol zum Wechseln), damit beim Seitenwechsel nichts mehr hüpft; das Logo ist in der breiten Seitenleiste größer, damit die drei Zeilen daneben passen.

## 0.3.290
- *Auswertung* hat in den Menüs eine eigene Farbe (Türkis); Lila gehört jetzt nur noch den Integrationen und Plugins.

## 0.3.289
- **Eine Liste der Integrationen:** *Feste Integrationen* heißt jetzt einfach *Integrationen* und enthält auch die installierten Integrationen (Coding, Webradio, ...), jede mit ihrem Schalter: aus = gestoppt (Seite und Navigationseintrag weg), an = läuft. Die Karten mit den Einzelheiten (öffnen, Leiste, Einstellungen, entfernen) bleiben darunter.
- **Integrations-Seiten in der Navigationsleiste:** Eine laufende Integration mit Seiten lässt sich in die Leiste legen (Knopf *In der Leiste zeigen* an ihrer Karte unter *Verwalten* oder im Editor *Navigation*) und wieder herausnehmen; in der Leiste zeigt sie ihr eigenes Symbol und ihren Namen, sonst steht sie in *Weiteres*. Die Karte einer Integration zeigt ihr eigenes Symbol und den übersetzten Namen, einen Knopf *Öffnen* und *Einstellungen* nur, wenn es welche gibt; die Knöpfe der Integrations- und Plugin-Karten sind nur Symbole (der Name steht im Tooltip).

## 0.3.286
- **Integrationen können Seiten beschreiben (Seiten-Module):** Ein Paket kann Seiten mit typisierten Feldern (Text, Zahl, Ja/Nein, Auswahl, Web-Adresse, Hex), ein Symbol, Übersetzungen und – für Hex-Werte – einen Byte-für-Byte-Vergleich mit einem einmal geschriebenen Original mitbringen. Die App zeichnet und speichert sie je Auto (Teil der Fahrzeugsicherung); eine laufende Integration erscheint in *Weiteres*, eine gestoppte verschwindet. Ein Plugin des Autos liest die Einträge über `GET /api/v1/vehicles/<id>/modules/<integration>/<page>`. Offizielle Beispiele im Quellen-Repository: *Coding* und *Webradio*. Siehe `docs/integrations.de.md`.

## 0.3.284
- **Paketseiten:** Die Links zu einem Paket und zur Quellen-Seite tragen keine `?back=`-Adresse mehr; *Zurück* ergibt sich aus der Seite selbst. (Beim Öffnen einer Paketseite kam bei einer Einrichtung in Home Assistant ein *400 Bad Request*.)
- **Ein Video ohne Foto:** Ein erstes Video lässt sich ohne Foto hochladen; Autoauswahl und Listen zeigen dann das Standardauto, bis ein Foto da ist.

## 0.3.283
- **Foto und Video als Schieber:** Die Bibliothek im Foto-/Video-Fenster (Dashboard und Fahrzeugdaten) sind nicht mehr fünf kleine Spalten, sondern eine Reihe größerer Bilder, die du nach links und rechts schiebst, um das richtige zu wählen oder zu löschen. *Speichern* steht ganz am Ende der Seite. Die Bilder füllen ihre Kachel komplett aus (keine Balken oben und unten). Bis zu **10** Dateien pro Auto statt 5.
- **Dashboard-Symbol:** Der Reiter und die Einträge „Dashboard“ nutzen einen Tacho statt des Hauses.
- **Widgets mit einer Zeile mehr:** *Service* zeigt, wie weit es bis zum nächsten Service ist (oder wie lange er überfällig ist), *Tanken / Laden* den Preis der letzten Füllung, *Letzte Fahrt* die Dauer (wenn Start- und Endzeit bekannt sind) und *Sicherheit* die erste offene Tür oder das erste offene Fenster.

## 0.3.277
- **Hinzufügen-Knopf oben rechts:** Auf den Listenseiten (Servicebuch, Tanken, Fahrten, Zähler, Teile, Aufgaben, Termine, Reifen, Dokumente) ist *Hinzufügen* jetzt nur noch ein runder Plus-Knopf oben rechts im Seitenkopf, immer der letzte ganz rechts; er öffnet das Formular (und schließt es wieder). Die zusätzliche Karte *Hinzufügen* über der Liste entfällt. *Typische Punkte anlegen* (Aufgaben) ist aus dem Seitenkopf verschwunden: Es erscheint in der leeren Aufgabenliste.

## 0.3.275
- Widgets: weniger Innenabstand in den Kacheln (10 / 12 px statt 14 / 16 px, 8 px zwischen Titel und Wert, ein kleineres Symbol mit 28 px); der Abstand zwischen den Kacheln bleibt.

## 0.3.273
- Live-Updates: Meldet das Auto einen neuen Kilometerstand, zählen die Walzen einfach weiter, ohne den Hereinroll-Effekt (der Effekt läuft nur beim Öffnen der Seite).

## 0.3.272
- Video-Vorschaubilder im Foto-/Video-Fenster zeigen die Mitte des Videos statt des ersten Bildes (vom Browser erzeugt, es wird nichts gespeichert oder verändert).

## 0.3.271
- **Foto-/Video-Fenster:** Es ist jetzt eine eigene Seite über der ganzen Fläche (kein Fenster im Fenster) im eigenen Hintergrund des Themes, in hellen und dunklen Themes lesbar; die Karten scrollen wie auf jeder Seite, der Schließen-Knopf bleibt oben rechts, und *Speichern* steht als Letztes ganz unten.

## 0.3.265
- **Große Fotos werden komprimiert statt abgelehnt:** JPEG- und WebP-Fotos ab 2 MB werden beim Speichern verkleinert (auf 1920 px skaliert, aufgerichtet, Metadaten entfernt, Qualität schrittweise gesenkt, bis sie unter 10 MB liegen); dafür wird ein Foto bis 40 MB angenommen. Kleinere Fotos, jedes PNG und alle Videos bleiben genau so, wie sie hochgeladen wurden. JPEGs werden verkleinert gelesen, deshalb braucht selbst ein 100-MP-Foto wenig Speicher. Außerdem überlappen bei einem Video-Bild die Wartungs-/Prüf-Kästchen den Kilometerstand darunter nicht mehr.

## 0.3.263
- **Widget-Einstellungen:** Beim Bearbeiten der Seite bekommt jedes Widget mit Einstellungen einen Stift-Knopf neben dem Auge. Er öffnet ein kleines Fenster mit den Einstellungen (Kilometerstand: *Aussehen* – Walzen oder Kachel); Änderungen gelten und speichern sofort. Der Mechanismus ist allgemein, so können später weitere Widgets Einstellungen anbieten.

## 0.3.262
- **Kilometerstand als Widget in zwei Ausführungen, beide in der normalen Kachel, die Walzen über die volle Breite mit der Einheit auf der Grundlinie der Ziffern in derselben Zeile (die Walzen passen sich der Größe des Widgets an; die Service-Zeile gehört nur unter das Autobild, nicht ins Widget):** Sobald das Auto eine Reichweite meldet (sie steht dann unter dem Auto), wandert der Kilometerstand in die Widgets. Beim Bearbeiten der Seite wechselt ein Knopf am Widget zwischen *Walzen* (frei, mit Fortschrittslinie, breit) und *Kachel* (mit Rahmen, klein); die Wahl wird je Auto gespeichert und steht auch in der Widget-Liste (Bearbeiten-Seite).

## 0.3.255
- Kilometer-Walzen: Die letzten drei Einheiten ticken jetzt schon während des Hereinrollens hoch (nach etwa einer Sekunde statt zwei fertig), und das Hereinrollen selbst ist etwas langsamer und weicher.

## 0.3.254
- Die Kilometer-Walzen spielen nach dem Hereinrollen die letzten drei Einheiten durch (z. B. 179.997 -> 180.000), ein paar Textwechsel in etwa einer Sekunde; aus bei *Bewegung reduzieren*. Die Walzen folgen den Server-Einheiten (Meilen als Meilen).

## 0.3.253
- Kilometer-Walzen mit dünner Fortschrittslinie und "noch X km bis zum nächsten Service" darunter (die nach Kilometern zuerst fällige Aufgabe; "überfällig seit", wenn sie überschritten ist). Ohne Rahmen.

## 0.3.252
- **Kilometerstand als Walzen:** Der Kilometerstand auf dem Dashboard sieht jetzt aus wie ein echtes Zählwerk: eine dunkle Glas-Zelle je Ziffer, die letzte Ziffer in der Akzentfarbe, mit kurzem Hochrollen beim Öffnen (aus bei *Bewegung reduzieren*).

## 0.3.251
- Dashboard-Bild mit Foto: Ein einzelnes Kästchen in seiner Zeile sitzt mittig (und ragt weiter ins Bild); mehr Luft zwischen den Kästchen und der Modellzeile darüber sowie zwischen den Kästchen und dem Kilometerstand darunter. Geprüft mit 0, 1 und 2 Kästchen oben und unten.

## 0.3.250
- Dashboard-Bild: Die Status-Kästchen über und unter dem Foto ragen wieder ins Bild hinein, mit Glaseffekt (die Korrektur aus 0.3.244 hatte das entfernt). Das Foto verdeckt weiterhin weder Namen noch Modellzeile, wenn kein Kästchen darüber steht, und die Kilometerstand-Karte dockt unter einem Foto nicht mehr in die Kästchen.

## 0.3.249
- Behoben: Der Knopf *Foto / Video bearbeiten* auf dem Dashboard-Bild sprang beim Draufdrücken nach rechts (der Druck-Effekt ersetzte seine Zentrierung). Er ist jetzt ohne Transform zentriert.

## 0.3.248
- **Fotos werden beim Hochladen verkleinert:** JPEG- und WebP-Fotos werden aufgerichtet, auf höchstens 1920 px an der längeren Seite verkleinert und beim Speichern von Metadaten (GPS-Position, Kamera) befreit. PNG-Bilder (Freisteller mit Transparenz) und Videos bleiben unverändert.

## 0.3.247
- Das Symbol *Auto wechseln* neben einem Autonamen (Seitentitel, Dashboard und jetzt auch in der Seitenleiste unter dem Logo) ist nur noch das Symbol, ohne runden Knopf.

## 0.3.246
- Ab zwei Autos steht der Knopf *Auto wechseln* jetzt auf jeder Seite direkt neben dem Autonamen unter dem Seitentitel (nicht nur auf dem Dashboard).

## 0.3.245
- Der Projekt-Slogan **Drive · Log · Go** (in jeder Sprache gleich): unter dem Namen in der Seitenleiste, wenn kein Auto gewählt ist, auf der Über-Seite sowie in den READMEs und der Add-on-Beschreibung.

## 0.3.244
- **Startseite mit Foto:** Ein undurchsichtiges Foto liegt nicht mehr über der Modellzeile unter dem Namen, und die Wartungs-/Prüf-Kästchen darunter überlappen die Kilometerstand-Karte nicht mehr (die Überlappung gibt es nur bei freigestellten Bildern und dem Standardauto).

## 0.3.243
- Das Logo führt immer zur Startseite `/` (keine eigene Adresse): bei einem Auto das Dashboard, bei mehreren die Auswahl.

## 0.3.242
- **Startseite mit wenig Daten:** Ein neues Auto zeigt eine Liste *Los geht's* (Kilometerstand, erste Tankung, Service-Eintrag, Auto verbinden) statt einer leeren Seite; eine einzelne kleine Kachel, die allein in ihrer Zeile stünde, nutzt jetzt die ganze Zeile; die Tank-Kachel zeigt ohne Menge keine einsame Einheit mehr.

## 0.3.241
- Die Fahrzeugliste beim Start (ab zwei Autos) ist nur noch eine Auswahl. Hinzufügen, Wiederherstellen, Sichern und Löschen gibt es nur noch unter **Weiteres → Fahrzeuge**; der Fahrzeugwechsler hat keine Kachel *Fahrzeug hinzufügen* mehr. Ganz ohne Auto bietet die Startseite weiter *Fahrzeug hinzufügen* an.

## 0.3.240
- **Eine Quelle, beide Arten:** Eine Quelle (ein Repository) gilt jetzt immer für Integrationen und Plugins zugleich – sie steht in beiden Reitern, wird für `integrations/` und `plugins/` in einem Zug gelesen und als Ganzes gelöscht. Bestehende Quellen wurden in beide Listen eingetragen.

## 0.3.239
- **Fahrzeugliste** (bei mehreren Autos) ist jetzt nur noch eine Auswahl: kein Plus oben, kein Wiederherstellen-Feld, keine Herunterladen-/Löschen-Knöpfe auf den Karten und kein Hinweis unten. Hinzufügen, Wiederherstellen, Sichern und Löschen gibt es im Fahrzeugwechsler, unter *Fahrzeug hinzufügen* und auf der Bearbeiten-Seite des Fahrzeugs. Bei einem Auto landest du weiter direkt auf dessen Dashboard.

## 0.3.238
- **Quellen:** Eine Quelle ohne eigenen Namen bekommt einen sauberen Namen (`Besitzer/Repository` bei GitHub oder der Name aus ihrer Wurzel-`index.json`) statt „github.com“. Ein Haken trägt sie in beide Listen ein (Integrationen und Plugins). Die Index-Dateien werden toleranter gelesen (`{"packages": [...]}`, eine nackte Liste, der Schlüssel der Art); ausgelassene Einträge (z. B. ungültige id) werden an der Quelle mit Grund angezeigt. Die Seite *Hinzufügen* listet jetzt alles, was die Quellen anbieten, bereits Installiertes markiert, dazu die Schaltfläche *Aktualisieren* und ein Hinweis.
- Fahrzeugformular und Fahrzeugdaten: **HSN / TSN** stehen jetzt direkt neben *Typ / Bauart*.

## 0.3.237
- **Einheiten überall:** Strecken, Mengen und Preise je Menge werden jetzt in allen Listen und Formularen (Service, Tanken, Fahrten, Zähler, Teile, Aufgaben), im Fahrzeugformular (Kilometerstand, Reichweiten-Stufen), in der Auswertung (mpg, Meilen), in Fälligkeitstexten und Benachrichtigungen sowie in der Tankstellensuche (Umkreis und Entfernungen) in den Einheiten aus *Einstellungen → Region* EINGEGEBEN und angezeigt. Gespeichert wird weiter in km / Litern / Preis je Liter; ein Wert, der unverändert gespeichert wird, bleibt gleich. Elektroautos behalten kWh und Geld.

## 0.3.236
- **Einstellungen → System** überarbeitet, kompakter: eine Karte *System* (Version, Daten, Home Assistant, MQTT, Erinnerungen) mit eingeklappten Test-Werkzeugen; *Schutz der Anmeldung* mit den zwei Auswahlen nebeneinander; *Online-Dienste* (Karte, Spritpreise) in einer Karte; *Sicherung* mit eingeklapptem Wiederherstellen und Zurücksetzen.
- Neu: **Externe Adresse (URL)** – trage die Adresse ein, unter der du die App von außen erreichst (eine in der App-Option von Home Assistant gesetzte Adresse gilt zuerst und wird nur angezeigt). Das Feld ist gesperrt, bis ein Benutzer existiert, mit Grund und Link (sonst könnte jeder im Internet deine Autos lesen); eine kurze Anleitung erklärt den Port in Home Assistant, den Benutzer, den HTTPS-Reverse-Proxy und wo die Adresse einzutragen ist.

## 0.3.234
- Einstellungsfenster: zuerst die Felder, dann das Token, und *Speichern* ganz am Ende – es speichert alles im Fenster auf einmal und schließt es. Was du speicherst, bleibt im Plugin (je Auto) und ist Teil der Fahrzeug-Sicherung (auch lange Notizen); nur das Paket selbst nicht.

## 0.3.233
- Karten von Plugins und Integrationen haben genau drei Knöpfe: *Start / Stopp*, *Einstellungen*, *Deinstallieren*. *Einstellungen* öffnet ein Fenster mit allem, was das Plugin ändern lässt (Text, Textfeld, Passwort, Häkchen, Zahl, Auswahl – je mit optionalem Hilfetext), und seinem Anbindungs-Token; die Werte werden erst nach *Speichern* mit dem Plugin abgelegt ([docs/plugins.de.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/plugins.de.md)).

## 0.3.232
- Plugin-Karten am Handy: Die vier Knöpfe sind nur Symbole, gleich breit in einer Zeile (die Beschriftungen bleiben als Tooltip und für Screenreader), nichts überlappt mehr auf schmalen Bildschirmen; die Quellenzeile bricht um, statt abgeschnitten zu werden.

## 0.3.231
- Die Plugin-Karten zeigen, von wem das Paket ist und aus welcher Quelle es kommt (*von Matze89x · aus Car Assistant* oder *eigener Upload*). Die Debug-Karte unten bei Plugins ist weg: Debug wandert in das Plugin, das es anbietet.

## 0.3.226
- Karten von Plugins und Integrationen überarbeitet: Icon, Name und eine Status-Anzeige (grün und pulsierend, solange es läuft), die Beschreibung, die Einstellungen und EINE Zeile mit Knöpfen – *Start / Stopp* als echter Knopf (grün *Starten*, schlicht *Stoppen*), *Speichern*, *Neues Token*, *Deinstallieren* (am Handy nur Symbole).

## 0.3.225
- Die Navigation bleibt auf der ersten Seite *Fahrzeug hinzufügen* sichtbar (sie war dort ausgeblendet); nur die eigenen `/setup`-Seiten der Führung haben keine.

## 0.3.224
- Über: Der Schlusstext sagt jetzt, was die App ist – praktisch, handlich, nur mit den Funktionen, die man wirklich braucht.

## 0.3.223
- Korrektur: Nach der Werkseinstellung ist die Standardquelle wieder da, wie bei einer frischen Installation (sie fehlte); sie lässt sich wieder entfernen, wenn nichts daraus installiert ist.

## 0.3.222
- *Erst mal nur umsehen?* ist der einzige Zugang zu den Demo-Autos (keine zweite Liste mit denselben Autos). Es erscheint nur, solange die Standardquelle in deiner Liste steht: Entfernst du sie, verschwindet der Eintrag – ohne Verbindung gibt es keine Demo.

## 0.3.221
- **Erst mal umsehen, richtig:** *Fahrzeug hinzufügen → Erst mal umsehen* fragt einmal (es geht online), liest die Standardquelle, stellt daraus das Demo-Auto wieder her, installiert das Plugin *Demo connector* aus dieser Quelle und schaltet es ein. Ein allgemeiner Szenario-Abspieler schickt dann alle 5 Sekunden einen Bericht durch die normale Schnittstelle (`/api/v1`, mit dem Token des Plugins): parken, einsteigen, fahren (Position, Kilometerstand und Füllstand ändern sich), anhalten, aussteigen, manchmal ein Fehler; ein Elektroauto lädt, wenn die Batterie niedrig ist. Gespielt wird nur ein Plugin, das aus einer Quelle installiert wurde, nie ein hochgeladenes. *Start / Stop* auf der Plugin-Karte stellt das Auto still – es wird nichts gesendet und sein Token wird abgelehnt. Der eingebaute Demo-Code ist weg; die erfundenen Daten liegen in `tools/demo_data.py`, die zwei Demo-Autos in der Quellen-Repo.
- *Fahrzeug hinzufügen* bietet die Autos deiner Quellen an (`vehicles/index.json`, `vehicles/<id>.zip`) und stellt sie wie eine hochgeladene Sicherung wieder her; das Wiederherstellen steht auch beim allerersten Start da.
- Eine Fahrzeug-Sicherung trägt jetzt auch das eigene App-Icon des Autos und seinen Debug-Schalter.
- Zurück führt auf die Seite, von der du kommst, wenn du *Quellen* oder ein Paket aus *Hinzufügen* öffnest.

## 0.3.220
- Auto wechseln und die Rückfrage-Fenster haben eine eigene deckende Fläche, damit sie auch bei den hellen Designs lesbar sind (dunkle Schrift auf dunklem Schleier).

## 0.3.219
- Beim Wiederherstellen einer Fahrzeug-Sicherung eines Autos, das schon da ist (gleiche Kennung oder gleicher Name), wird zuerst gefragt: *Daten ersetzen* (das Auto behält seine Adresse; zuvor wird eine Kopie seines Stands gesichert), *Als Kopie anlegen* (Name und Adresse bekommen eine Nummer) oder abbrechen.

## 0.3.218
- Der Knopf *Sichern* an den Fahrzeugkarten ist ein voller grüner Kreis wie der rote Papierkorb daneben (er war kaum zu sehen).

## 0.3.217
- Die Seite *Fahrzeuge* hat an jedem Auto einen Knopf *Sichern* und eine Zeile *Fahrzeug aus einer Sicherung wiederherstellen*.

## 0.3.215
- *Tankbuch* heißt wieder *Tanken* (und *Ladeprotokoll* bei Elektroautos *Laden*). Ist die Funktion Tankstellen an, stehen die Tankstellen in der Nähe mit Preisen oben auf der Seite Tanken (Suche rund ums Auto oder um dich, online erst nach dem Tippen auf Suchen); darunter folgt der Verlauf der Tankvorgänge.

## 0.3.214
- **Fahrzeug-Sicherung:** *Fahrzeugdaten → Dieses Fahrzeug sichern* lädt alles von EINEM Auto (Daten, Dateien, Einstellungen, Anbindungs-Token, die Einstellungen seiner Integrationen und Plugins – nicht die Pakete); *Fahrzeug hinzufügen → Wiederherstellen* legt daraus ein neues Fahrzeug an. Integrationen und Plugins kommen ausgeschaltet zurück; ein fehlendes Paket steht als *braucht das Paket* mit *Installieren*-Knopf oder dem Hinweis, welche Quelle zuerst nötig ist. Sicherungen tragen eine Formatnummer; ab 1.0 bleibt jedes ältere Format einspielbar ([docs/backup.de.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/backup.de.md)). Die System-Sicherung (mit Benutzern) ist getrennt und hat jetzt auch eine Formatnummer.
- Zwei Demo-Fahrzeuge (Diesel, Elektro) als Fahrzeug-Sicherungen für die Quellen-Repo (`tools/make_demo_vehicles.py`).

## 0.3.213
- *Hinzufügen* bei Integrationen und Plugins endet mit einer Zeile *Quelle hinzufügen*, die zum Reiter Quellen führt.

## 0.3.212
- Die „Im Aufbau“-Hinweise sind von den Hinzufügen-Seiten bei Integrationen und Plugins verschwunden.

## 0.3.211
- Quellen im Reiter: *Integrationen* und *Plugins* haben je einen eigenen Reiter *Quellen* mit eigener Liste (serverweit, für jedes Fahrzeug). Dieselbe Adresse kann in beiden Listen stehen; sie aus einer Liste zu nehmen geht nicht, solange etwas dieser Art daraus installiert ist.
- Korrektur: Der Update-Hinweis erschien auf jeder Karte (ein Namenskonflikt in der Vorlage).

## 0.3.210
- Quellen, richtig: Eine Quelle ist ein GitHub-Repository (oder eine https-Adresse) mit fester Ordnerregel – `integrations/` und `plugins/`, je mit einer `index.json` (id, name, description, version) und einem Ordner je Paket mit seiner `plugin.json` ([docs/sources.de.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/sources.de.md)). Es wird nichts von selbst abgerufen: nur bei *Aktualisieren*, Hinzufügen, Öffnen, Installieren oder Aktualisieren.
- *Hinzufügen* (je Fahrzeug) listet die Pakete aller Quellen; eines antippen zum Lesen, dann *Installieren*. Installierte Pakete stehen unter *Verwalten*: Einstellungen, *Aktualisieren* bei neuerer Version der Quelle, *Aktiv* an/aus (das Token eines ausgeschalteten Plugins wird abgelehnt), *Deinstallieren*.
- Eine Quelle lässt sich nur löschen, wenn nichts daraus Installiertes mehr da ist. Private Repositorys: optionaler Zugangsschlüssel (nur lesen), liegt auf dem Server und wird nie angezeigt.
- Werkseinstellung: Die erste Quelle ist das Paket-Repository des Projekts `ha-car-assistant-sources` (*Standardquelle wiederherstellen* holt sie zurück).

## 0.3.206
- Home-Bildschirm-Icon (eingebaut): ein volles Quadrat mit dünnem rot-grünem Ring knapp innerhalb der Ecken, die iOS ausschneidet – statt eines gerahmten Bilds mit breitem schwarzem Rand. Favicon und Seitenleisten-Logo bleiben unverändert.

## 0.3.205
- iOS-Home-Bildschirm: Das 180-px-Icon hat gar keine Transparenz mehr (iOS malt sie schwarz), die Seite nennt seine Größe, und die zwei Adressen, die iOS von selbst abfragt (`/apple-touch-icon.png`, `-precomposed`), werden beantwortet.

## 0.3.204
- Quellen sind eine Liste für den ganzen Server: Der Tab *Quellen* bei Integrationen und Plugins öffnet sie für jedes Fahrzeug (Hinzufügen per https-Adresse, Entfernen mit Rückfrage). Gespeichert wird nur die Adresse, es wird nichts abgerufen. *Hinzufügen* und *Verwalten* bleiben je Fahrzeug.
- Lange Listen laden beim Scrollen 5 Einträge auf einmal (auf jeder Breite; es lädt weiter, bis der Bildschirm voll ist).

## 0.3.199
- Tipp-Rückmeldung: Der unsichtbare Schalter ist ganz durchsichtig und auf die runde Form des Tabs zugeschnitten.

## 0.3.198
- Tipp-Rückmeldung, dritter Versuch: Über jedem Tab (und dem Knopf *Ausprobieren*) liegt jetzt ein unsichtbarer System-Schalter, den der Finger selbst umlegt – neuere iOS-Versionen ignorieren Haptik, die per Skript ausgelöst wird.
- Korrektur: Das Nachladen langer Listen war in 0.3.191 versehentlich aus dem Skript gefallen – wiederhergestellt, ein Test bewacht jetzt die Funktionen des Skripts.

## 0.3.197
- Über: Geschichte und Schlusssatz sind ein kurzer Text; der Kaffee-Hinweis ist kürzer.

## 0.3.196
- Über: Die Geschichte besteht jetzt aus zwei kurzen Sätzen.

## 0.3.195
- Über: die Geschichte hinter der App (Freizeitprojekt, teils allein, teils mit Claude Code, mit Liebe zum Detail und praktischem Nutzen).

## 0.3.193
- Auto wechseln: Fotos laufen randlos bis in die runden Ecken der Karte und verlaufen weich in die Karte; das Standardauto bleibt mittig.

## 0.3.192
- Abstände bei mehrzeiligen Werten: Das Label steht an der ersten Zeile (System), Einheiten wie *L/100 km* brechen nicht mehr auseinander.

## 0.3.191
- Die Tipp-Rückmeldung löst jetzt aus dem echten Klick auf das Label des versteckten Schalters aus (so funktioniert es auf iOS); Knopf *Ausprobieren* unter Einstellungen → Design.
- Korrekturen: Status-Badges auf System überlappen nicht mehr, Abstand über dem Währungsfeld bei Region.

## 0.3.190
- Lange Listen (Service, Tanken, Fahrten, Termine, Aufgaben, Reifen, Teile, Zähler, Dokumente) zeigen 10 Einträge und laden beim Scrollen die nächsten 10 nach; die Anzahl steht als „10 von 134 Einträgen“. Ohne Skript bleibt der Weiter-Knopf.

## 0.3.189
- Tipp-Rückmeldung: Auf dem iPhone (iOS 17.4+) gibt die untere Leiste einen sanften Tipp wie die Tastatur. Schalter unter Einstellungen → Design, standardmäßig an; andere Geräte tun nichts.

## 0.3.188
- Ein Knopf, eine Definition: Jeder Knopf (auch in Formularen, System und Reifen) ist 44 px / 15 px / Radius 12 aus einer einzigen Regel; die verstreuten Überschreibungen sind weg. Reifenkarten haben den normalen Karten-Innenabstand.
- Schrift und Ecken folgen einer festen Skala (Radien nur als Token, Schriftgrößen in den Stufen 10 / 11 / 12 / 13 / 14 / 15 / 16 / 18 / 20 / 24 / 32).
- Je ein Muster: Der *Bearbeiten*-Link jedes Eintrags (Stift + Text, auch bei Reifen), ein Stil für Faktenlisten (Seite System), Auswertungs-Karten wie alle anderen betitelt, der Navigations-Hinweis sagt nichts mehr doppelt, Plugin-Versionen stehen als `v1`.
- Schneller und kleiner: Das Standard-Autobild ist ein 35-KB-WebP statt 256-KB-PNG, das Seitenleisten-Logo 9 KB statt 25 KB, ungenutzte Stilregeln entfernt.

## 0.3.186
- Überall eine Größe: Felder 48 px, Haupt- und Löschknöpfe 44 px mit gleicher Schriftgröße und gleichem Radius auf jeder Seite.

## 0.3.185
- Design-Prüfung aller Seiten in Handy-, Tablet- und Desktop-Breite: nur die System-Seite wurde breiter als der Bildschirm (ein langes Status-Abzeichen) – behoben.
- *Foto und Video* heißt überall gleich; neues Benutzerhandbuch (docs/guide.de.md).

## 0.3.184
- Seitenwechsel: zurück zur kurzen Überblendung (lief 80 Versionen ohne weißen Moment), jetzt über einem einfarbigen Grund in der Themenfarbe. Die Variante aus 0.3.178 ließ die alte Seite verschwinden, bevor die neue gezeichnet war – ein weißer Blitz.

## 0.3.183
- **System-Seite in einer gut lesbaren Spalte** (zwei nur auf sehr breiten Bildschirmen); doppelte Zeilen entfernt.
- **Über:** ein neuer Schlusstext – mit Liebe zum Detail gemacht, kostenlos und ohne Abo (EN und DE).

## 0.3.182
- **Integrationen: beide Listen bleiben live synchron.** Schaltest du eine feste Integration unten aus, verschwindet ihre Seite sofort aus *Navigation verwalten* (an: kommt wieder); die Reihenfolge oben sortiert weiter die Liste unten.

## 0.3.181
- **Foto und Video hat ein Speichern wie jeder andere Kasten.** Die zwei Auswahlen (Startseite / Foto des Autos) werden gewählt und zusammen gespeichert; Hinzufügen und Löschen von Dateien wirken weiter sofort. Der Hinweis „wird sofort gespeichert“ entfällt.

## 0.3.180
- Datums- und Zeitfelder rutschen auf dem iPhone nicht mehr aus dem Bild (Servicebuch, Von/Bis, jedes Datum).
- Der Kilometerstand hat unter dem Bild genug Luft, wenn dort keine Kästchen stehen.
- Autowechsel: Der blaue Fokusrahmen des Schließen-Knopfs wird nicht mehr oben abgeschnitten.

## 0.3.179
- **Spritpreise (Tankerkönig) in Einstellungen → System** als optionale, eigene Karte mit deinem eigenen Key. Es ist keine Integration mehr, es gibt keine Add-on-Option und keine Umgebungsvariable dafür: nichts ist eingebaut, ohne deinen Key geht nichts an den Dienst.

## 0.3.178
- Seitenwechsel: Die alte Seite bleibt, bis die neue bereit ist, und wird sofort auf einem einfarbigen Grund ersetzt – keine Überblendung der ganzen Seite mehr (deren additive Mischung kann auf Glasflächen hell/weiß aufblitzen).

## 0.3.177
- Korrektur: Die Seitenleiste sprang auf Seiten ohne Auto um eine Zeile (die Versionszeile war dort entfernt worden); der Titel behält jetzt immer seine zweite Zeile, das Umschalten der Seiten flackert nicht mehr.

## 0.3.176
- Bodenschein unter dem Auto nur beim Standard-Auto und bei PNG-Fotos – nie hinter JPEG-Fotos oder Videos.
- Korrektur: Ein Foto auf der Startseite zeigt jetzt das *für die Startseite* gewählte (es zeigte das Foto der Autoauswahl).

## 0.3.175
- **Höchstens 5 Dateien pro Auto, Fotos und Videos zusammen** – die älteste fällt heraus (das letzte Foto nie). Die Raster zeigen immer fünf Kacheln pro Zeile, die Seite bleibt kompakt.

## 0.3.174
- Foto-und-Video-Fenster aufgeräumt: vier gleiche Kästen (Hinzufügen, Startseite, Foto des Autos, Video-Hintergrund) mit gleichem Innenabstand und saubere kleine Löschknöpfe auf den Kacheln.

## 0.3.173
- Nur Code-Formatierung.

## 0.3.172
- Dashboard-Bearbeitungsmodus: Der Knopf auf dem Bild heißt *Video oder Foto bearbeiten* und sitzt genau in dessen Mitte.

## 0.3.171
- Der Speichern-Knopf jedes Kastens beginnt genau dort, wo seine Felder beginnen (er war eingerückt).

## 0.3.170
- Speichern-Knöpfe sind wieder normale Knöpfe (nicht volle Breite), linksbündig wie auf den anderen Seiten; Löschen steht daneben, gleich hoch.

## 0.3.169
- Foto und Video: keine doppelte Einrückung mehr – der Inhalt schließt mit den anderen Kästen ab.

## 0.3.168
- **Jeder Kasten im Fahrzeugformular hat sein eigenes Speichern** (der Kasten bleibt danach offen); Foto und Video speichert weiter sofort. Medien-Kacheln und die beiden Auswahlen sind gerahmte Kästen, Videos eingeschlossen.

## 0.3.167
- **Foto und Video steht zwischen *Energie* und *Papiere & Optik*** und hat zwei Auswahlen: *Für die Startseite* (Fotos und Videos zusammen) und *Als Foto des Autos* (nur Fotos – Autoauswahl, Listen, überall wo ein Standbild gebraucht wird). Ein Video braucht weiterhin zuerst ein Foto.
- **Mehr Fahrzeugdaten:** *Erstzulassung* (daraus wird die nächste HU geschätzt – erste nach 3 Jahren, danach alle 2 – bis du einen Termin einträgst), *Motoröl*-Spezifikation und -Menge, *Sitzplätze* und *zulässiges Gesamtgewicht*.

## 0.3.166
- **Fahrzeug-Bearbeiten aufgeräumt:** alle Gruppen starten zugeklappt; *Foto und Video* ist eine eigene Gruppe, die sofort speichert (steht dabei); ein Speichern für das Formular; kompakte Kraftstoff-Auswahl ohne leere Zeile.
- **Ein Feld *Notizen*** statt zwei: *Leuchtmittel & Ersatzteile* wurde in *Notizen* übernommen (vorhandene Texte werden angehängt, die alte Spalte fällt aus der Datenbank).
- **Archivieren erklärt:** Die Verwalten-Karte sagt, was Archivieren und Löschen tun; archivierte Autos stehen ausgegraut ganz unten auf der Seite Fahrzeuge mit „Wieder aktivieren“.

## 0.3.165
- **Foto und Video ist ein eigener Bereich** auf der Fahrzeug-Bearbeiten-Seite (dasselbe Feld wie im Dashboard-Editor).
- **Ein Auto behält immer ein gewähltes Foto; ein Video ist optional obendrauf.** Beides bleibt gewählt (Listen und die Autoauswahl zeigen das Foto, das Dashboard spielt das Video). Ein Video braucht zuerst ein Foto; das gewählte Video nochmal antippen schaltet es aus.
- Fahrzeugdaten-Seite: Die Variante hat eine eigene Zeile (sie klebte am Modell); die 12-V-Batterie des Demo-Autos enthält keinen Traktionsbatterie-Text mehr.

## 0.3.164
- Das Fahrzeugfoto füllt die volle Breite des Dashboards und behält seine Proportionen; die Höhe passt sich an (kein leerer Rand an den Seiten, nichts abgeschnitten).

## 0.3.163
- Schmale Seitenleiste: Das Logo ist so breit wie die Navigationskacheln, und die Kacheln sind ebenfalls quadratisch.

## 0.3.162
- Seitenleiste: Das Logo schließt jetzt exakt mit der linken Kante der Navigation ab.

## 0.3.161
- Seitenleiste: Logo linksbündig mit dem Titel direkt daneben; die Version steht nicht mehr unter dem Titel (sie ist unten). Das Dashboard zeigt den Fahrzeugwechsel-Knopf wieder neben dem Autonamen.

## 0.3.160
- Korrektur: Rand des Reifen-Icons nutzt die Themenfarbe (helle Designs).

## 0.3.159
- **Eine Aktionsleiste in jedem Formular:** *Speichern* füllt die Zeile, *Löschen* steht direkt daneben, beide gleich hoch – unten in jedem Bearbeiten-Formular (Einträge, Reifensätze, Fahrzeug, Integrationen, Debug, Konto).
- **Reifen:** eine Spalte, jahreszeitlich getönte Karten mit leuchtendem Icon und größeren Angaben.
- **Feste Integrationen folgen der Navigationsreihenfolge** und sortieren sich live mit, wenn du oben eine Seite verschiebst.

## 0.3.158
- **Navigationsreihenfolge gilt sofort in Weiteres:** Die Reihenfolge unter Integrationen -> Verwaltung bestimmt jetzt auch die Reihenfolge in Weiteres, sofort. Der Editor endet mit zwei festen Zeilen, *Integrationen* und *Plugins*, optisch wie die anderen, aber mit ausgegrauten, nicht klickbaren Pfeilen.

## 0.3.143
- **Einstellungen sind vier Tabs:** *Design* (Farben, App-Icon, Karte), *Region*, *Navigation*, *System* – oben eine Umschaltleiste statt einer Liste (der erste Tab ist die Startseite).
- **Region: Einheiten und Währung.** Neben der Sprache gibt es ein Standard-System (*Metrisch*, *US*, *UK*) und eine Währung, und jedes Fahrzeug kann eigene haben (ein Auto in einem anderen Land). Gespeichert wird weiter alles in Basiseinheiten, du kannst also hin- und herwechseln. Bisher in den gewählten Einheiten: Home (Reichweite, Kilometerstand, letzte Fahrt, letztes Tanken, Verbrauch), die Fahrzeugkarten, die Fahrzeugdaten und die Fahrtenseite. **Listen, Eingabeformulare und der Bericht zeigen und nehmen noch km / Liter – sie folgen als Nächstes.**
- **Weiteres enthält nur, was die Leiste nicht hat:** die Gruppe „Dieses Fahrzeug“ listet jede Seite, die nicht schon in der unteren Leiste steht, mit ihrem eigenen Namen; Einträge der Leiste werden dort nicht mehr wiederholt.

## 0.3.142
- Einstellungen: der Schalter *Karte* ist in *Design* gewandert (die Karte folgt ohnehin dem Design); die Liste heißt jetzt Design, Region, Navigation, System.

## 0.3.141
- **Das kleine Mülleimer-Icon auf den Fahrzeugkarten entfällt** (ohne Text kaum lesbar). Ein Fahrzeug löschen geht über einen deutlich roten Knopf „Fahrzeug löschen“ auf der Bearbeiten-Seite des Fahrzeugs (archivierte Fahrzeuge behalten einen Text-Knopf in ihrer Liste).
- **Fahrzeugkarten sind leichter zu lesen:** statt „Termine: in 19 T“ und losen Chips gibt es zwei beschriftete Zeilen mit Icon – *Nächste HU* (Datum und wie bald) und *Wartung* (überfällig / bald fällig / alles in Ordnung) –, mit denselben Worten wie die Kästen auf Home. Eine Zeile erscheint nur, wenn es etwas zu sagen gibt.

## 0.3.140
- **Löschen-Knöpfe sind in jedem Design deutlich rot:** sie nutzten die Akzentfarbe des Designs (bei *Hellblau* blau, in roten Designs kaum zu sehen); jetzt nutzen sie das Gefahren-Rot des Designs (Tönung, kräftiger Rand, fetter Text; ebenso die runden Löschen-Knöpfe der Fahrzeugliste).

## 0.3.139
- **Die Einstellungen sind jetzt eine kurze Liste** statt einer endlosen Seite: *Design* (Farben und App-Icon), *Region* (Sprache – Einheiten und Währung sind hier geplant), *Navigation*, *Karte* und *System* (Status, Systemdienste, Backup, Werkseinstellungen). Jeder Eintrag öffnet eine eigene Seite; *Über* ist nur noch ein eigener Eintrag in Weiteres. Der Kaffee-Link der alten Einstellungsseite entfällt (um Unterstützung wird nur auf der Über-Seite gebeten). Navigation hat ein eigenes Icon (Menü).

## 0.3.138
- Der Bodenschein unter dem Standard-Auto ist etwas kräftiger und sitzt direkt unter dem Auto.

## 0.3.137
- Home: die vier Kästen schweben jetzt – sie ragen 12 px ins Bild und bleiben 12 px vom linken und rechten Bildrand entfernt (derselbe Abstand), hängen also nicht mehr am Raster. Gleich bei Foto, Standard-Auto und Video.

## 0.3.134
- Home: die vier Kästen (oben Zündung und Türen, unten HU und Wartung) ragen sichtbarer ins Bild – etwa 7 % der Bildbreite bei Fotos und Videos, 5 % beim Standard-Auto – und lassen das Bild durch ihr Glas scheinen. Geprüft mit freigestelltem Auto, breitem Foto, Frontansicht auf Weiß und einem Video.

## 0.3.133
- Home: weniger Luft ums Standard-Auto (das Auto füllt jetzt 84 % seines Bildes statt 70 %), die alten zusätzlichen Ränder ums Bild entfallen; die Überlappung der Kästen ist kleiner (Standard-Auto 4 %).

## 0.3.132
- Home: die vier Kästen ragen immer ein Stück ins Bild, im Verhältnis zu dessen Größe (Standard-Auto 7 %, Video 5 %, Foto 3 % der Breite – das Standard-Auto hat dafür freie Fläche im Bild). Der Bodenschein des Standard-Autos sitzt direkt unter dem Auto.

## 0.3.131
- Das Standard-Auto-Bild trägt seine freie Fläche jetzt im Bild selbst (das Auto ist kleiner auf einer gleich großen Fläche, ringsum 15 % frei) und nutzt die volle Breite; Fotos bekommen den Radius einer Karte.

## 0.3.129
- Home: ein hochgeladenes Foto nutzt die **volle Breite**, die die Seite anbietet (links und rechts so viel wie möglich); nur das freigestellte Standard-Auto behält seine Luft ringsum.

## 0.3.128
- Fotos mit eigenem Hintergrund (nicht freigestellt) bekommen abgerundete Ecken wie eine Karte.

## 0.3.127
- **Ein geändertes Foto erscheint sofort:** die Adresse des Bildes trägt jetzt den Namen der gewählten Datei, der Browser zeigt also nach einem Wechsel nicht mehr eine Stunde lang das vorherige Foto.

## 0.3.126
- Home-Video: sein erstes Bild erscheint, sobald es geladen ist – es gibt nie eine leere Fläche oder ein Foto vor dem Start des Videos. Ein Foto springt nur ein, wenn das Video nicht abgespielt werden kann.

## 0.3.125
- Home: Fotos und das Standard-Auto haben **keinen Verlauf** mehr (nur Videos gehen in die Seite über) und sitzen mit mehr Luft ringsum, damit die Kästen nicht am Bild kleben.

## 0.3.124
- Home: das Standard-Auto und Fotos bekommen Luft auf allen vier Seiten (sie waren über die volle Breite gezogen und die Kästen berührten sie); nur ein Video reicht leicht unter die Kästen.

## 0.3.123
- Home-Kästen: jeder nimmt nur den Platz, den er braucht (nie so hoch wie sein Nachbar), und sie ragen ein paar Pixel in den ausgeblendeten Rand des Bildes – das Auto selbst bleibt frei; weiterhin Glas.

## 0.3.122
- **Home: die vier Kästen sitzen in den Ecken um das Bild – bei Foto, Standard-Auto und Video gleich.** Darüber: Zündung (links) und Türen & Fenster (rechts); darunter: Nächste HU (links) und Wartung (rechts). Kompakte Glas-Kästen mit linksbündigem Text (der rechte jedes Paars rechtsbündig), nicht mehr gestreckt. Jeder erscheint nur mit Daten; hat eine Reihe nur einen Kasten, steht er mittig. Das Bild nimmt die volle angebotene Breite, das Video behält seinen weichen Verlauf.

## 0.3.119
- **Video: die Kästen halten Abstand zum Auto.** Sie ragen nicht mehr ins Bild (0.3.116 ließ sie das Auto berühren), sondern stehen mit deutlichem Abstand darüber. Mit einem echten Auto-Video getestet: der Verlauf oben, unten und an den Seiten geht ohne sichtbaren Rahmen in die Seite über, und nichts verdeckt das Auto. (0.3.117 / 0.3.118: längere Verläufe an den Rändern, Kästen wurden von einem allgemeinen Versatz nach unten geschoben – behoben.)

## 0.3.116
- **Video: Glas-Kästen ragen ein Stück ins Bild.** Die zwei Kästen und Zündung / Türen sind wieder Glas (unscharf, durchscheinend) und überlappen den oberen Rand des Videos ein paar Pixel; das Video behält seine natürliche Breite.

## 0.3.115
- **Video-Verlauf ist zurück („Angleichen“):** der eigene Hintergrund des Videos wird aus seinen Randfarben als Band über die ganze Breite nachgebaut, das oben und unten in die Seite ausblendet, und das Video blendet an den Seiten aus – so geht es wie im Original-Dashboard in die Seite über. Der Aufbau bleibt wie in 0.3.114 (natürliche Breite, Kästen darüber, Reichweite darunter).
- **Kein Bild hinter einem laufenden Video:** das Foto wird weder hinter noch vor dem Video gezeigt; es springt nur ein, wenn das Video nicht abgespielt werden kann.

## 0.3.114
- **Video auf Home wie im Original-Dashboard** (Korrektur zu 0.3.113): das Video nimmt die Breite, die die Seite anbietet – nicht mehr –, behält seine Proportionen und blendet weich in die Seite aus. Nichts liegt mehr darauf: die zwei Kästen und Zündung / Türen & Fenster stehen darüber (Zündung links, Türen rechts), die Reichweite darunter. Die Kästen „Nächste HU“ / „Wartung“ verschwinden weiterhin, wenn sie leer wären.

## 0.3.113
- **Video auf Home, volle Breite und dahinter:** ein Video füllt jetzt die ganze Breite (ein Stück über den Bildschirmrand hinaus, damit nichts davon fehlt), ohne Verlauf oder Schatten drumherum. Kennzeichen, Name, die zwei Kästen, Zündung / Türen und die Reichweite liegen davor, und das Bild reicht nach oben hinter sie und nach unten hinter die Reichweite – ein hohes Video schiebt die Seite nicht mehr nach unten. Auf einem breiten Bildschirm bleibt es in seiner Spalte. Fotos behalten ihre weichen Kanten.
- Die Hintergrund-Auswahl für Videos heißt jetzt *Original* (wie aufgenommen), *Schwarz* (Schwarz verschwindet) und *Transparent*; der alte Aufbau aus den Randfarben („Angleichen“) entfällt.

## 0.3.111
- **Karte folgt dem Design:** bei einem hellen Design (Hell, Hellblau oder Tag / Nacht am Tag) startet die Standort-Karte hell und ist auf die Farben des Designs abgestimmt (bei Hellblau ein Hauch Blau); bei einem dunklen Design startet sie dunkel. Der Sonne-/Mond-Knopf übersteuert das weiterhin und wird gemerkt. Vorher erzwangen helle Designs eine helle Karte und der Knopf tat dort nichts.

## 0.3.110
- **Über-Seite mittig:** Titel, Abschnittsüberschriften, die Fahrzeugkarten mit ihren Plugin-Zeilen, die Quellenangaben und der Autor-Kasten sind jetzt alle zentriert.

## 0.3.109
- **Eigene Identität:** die Über-Seite und die READMEs beschreiben Car Assistant nicht mehr als „Home Assistant für dein Auto“. Es ist ein eigenständiges Logbuch und Dashboard; Home Assistant ist nur der Ort, an dem es läuft.

## 0.3.108
- **Karte zeigt „Access blocked“ – behoben:** OpenStreetMap weist Kachel-Anfragen ohne erkennbaren Referer oder User-Agent ab – genau das sendet ein Browser in der Home-Assistant-App (wir hatten dem Browser außerdem gesagt, keinen Referer zu senden). Jetzt holt Car Assistant die Kacheln selbst: es gibt sich zu erkennen (`CarAssistant/<Version> (+Projektadresse)`), nutzt höchstens zwei Verbindungen, behält jede Kachel eine Woche auf der Platte (Zwischenspeicher auf 200 MB begrenzt, eine veraltete Kachel wird genutzt, wenn kein Internet da ist) und der Browser spricht nur noch mit der App. Nebenbei sieht OpenStreetMap weder dein Handy noch deine Home-Assistant-Adresse mehr, und die Seite braucht keine Ausnahme für fremde Hosts mehr (strengere Content-Security-Policy). Weiterhin standardmäßig aus.

## 0.3.107
- Roadmap und Arbeitsnotizen: Einheiten (Meilen, Gallonen, mpg, °F, psi) und Währungen je Fahrzeug sind geplant; neuer Code hält Werte in Basiseinheiten und vermeidet fest eingebaute „km“, „€“ und „L“.

## 0.3.106
- **„Webseite bearbeiten“ auf Home:** der Knopf unten (vorher *Widgets bearbeiten*) öffnet jetzt ein Fenster mit allem: *Widgets anordnen* (verschieben, Größe ändern, ausblenden) und *Foto & Video* (hochladen, wählen was Home zeigt, löschen, Hintergrund des Videos). Nach einem Upload oder Löschen öffnet sich das Fenster wieder. Der Link *Fotos & Videos* im Fahrzeugformular entfällt; das Foto-Feld dort funktioniert weiter.
- **Behoben:** der „Angleichen“-Hintergrund eines Videos ragte über den Bildschirm hinaus und machte die Seite breiter als das Handy (herausgezoomt / seitwärts scrollbar). Er wird jetzt abgeschnitten.

## 0.3.104
- **Nächste HU und Wartung nur, wenn es etwas zu zeigen gibt:** die zwei Kästen über dem Auto erscheinen nur, wenn das Auto einen HU-Termin bzw. Wartungsaufgaben hat (und die Seite eingeschaltet ist). Ohne beides verschwinden sie und der Platz über dem Auto wird freigegeben.

## 0.3.103
- **Kopfbereich von Home einzeilig:** Marke · Modell · Baujahr und „gerade eben“ stehen jetzt nebeneinander statt in zwei Zeilen (nur auf einem wirklich schmalen Bildschirm wird umgebrochen).

## 0.3.102
- **Fotos und Videos je Fahrzeug.** Fahrzeug → Bearbeiten → *Fotos & Videos*: PNG, JPG, WebP, MP4, MOV oder WebM hochladen (Fotos bis 10 MB, Videos bis 40 MB); der Typ wird am Inhalt der Datei erkannt, nicht am Namen. Jedes Auto behält seine letzten 5 Fotos und 5 Videos – der 6. Upload löscht das älteste samt Datei. Bild antippen zeigt es auf Home, mit dem x löschen.
- **Ein Video läuft einmal**, wenn Home zu sehen ist, und bleibt dann auf dem letzten Bild stehen (auch nach Verlassen und Zurückkommen); antippen spielt es nochmal. Es pausiert, solange es verdeckt ist, und fällt aufs Foto zurück, wenn es nicht läuft (Stromsparmodus, Fehler, „Bewegung reduzieren“). Wähle, wie sein Hintergrund in die Seite übergeht: *Angleichen* (Farben vom Rand des Videos, empfohlen), *Schwarz* oder *Transparent* (Video mit echter Transparenz).
- **Weiche Kanten:** Fotos und Videos blenden an allen Seiten in den Hintergrund aus statt in einem harten Rahmen zu enden.
- Vorhandene Fotos wandern automatisch in die Bibliothek. Videos werden in Teilen ausgeliefert (das braucht das iPhone).

## 0.3.100
- **Demo-Autos melden alle 5 Sekunden** (vorher 10), Änderungen erscheinen auf Home schneller.

## 0.3.99
- **Navigations-Markierung glitt beim Seitenwechsel doppelt:** die Markierung rutschte per Skript an ihren Platz, zusätzlich zum Überblenden des Browsers – es sah aus, als käme eine zweite Leiste und glitte nochmal. Jetzt macht es ein einziger Mechanismus: wo der Browser animierte Seitenwechsel kennt, ist die Markierung eine eigene Ebene und gleitet einmal vom alten zum neuen Eintrag (das Skript bleibt nur als Ersatz für ältere Browser).

## 0.3.98
- **Langes Drücken öffnet nie von selbst eine Seite:** wer ein Navigations-Icon, ein Widget oder eine Listenzeile gedrückt hielt, bekam in der Home-Assistant-App die Link-Vorschau des Systems („401: Unauthorized“) und das Menü Öffnen / Kopieren / Teilen. Links verhalten sich auf Touchscreens jetzt wie Knöpfe: keine Vorschau, kein Menü, kein Ziehen des Links.
- **Langes Drücken auf ein Widget öffnet den Widget-Editor** (wie auf dem Home-Bildschirm eines Handys, mit kurzem Vibrieren): sofort verschieben, Größe ändern oder ausblenden; das Loslassen öffnet das Widget nicht.

## 0.3.97
- **Doppelte Navigationsleiste nach einem Seitenwechsel (Handy):** beim Überblenden wurden die alte und die neue Leiste übereinander gezeigt, und das Glas verlor seine Unschärfe, solange es nur ein Bild war. Die Leiste (und die Seitenleiste am Tablet) ist jetzt eine eigene Ebene: die alte Kopie verschwindet, sobald die neue Seite fertig ist, und nichts wird überblendet.
- Versionierte Dateien werden ein Jahr zwischengespeichert, eine Style-Änderung kommt daher immer mit neuer Versionsnummer (die Seitenadresse trägt sie).

## 0.3.96
- **Deutlich schneller bei vielen Daten** (getestet mit 15 Autos und je Tausenden Einträgen; jede Seite antwortet jetzt in etwa 0,1 s oder schneller):
  - Die Wartungsprüfung liest nicht mehr für jede Aufgabe das ganze Serviceheft neu (Startseite einer großen Garage: 1,8 s → 0,08 s).
  - Lange Listen zeigen 50 Einträge je Seite (Zurück / Weiter, Gesamtzahl) statt alles auf einmal (Tankliste: 2,7 s und 4 MB → 0,1 s).
  - Eine Strecke mit zigtausend GPS-Punkten wurde in quadratischer Zeit gezeichnet (35 s) und ist jetzt sofort da; das Bild nutzt höchstens 1.500 Punkte, die GPX-Datei behält alle.
  - Ein Plugin, das alle paar Sekunden meldet, erzeugt jetzt eine Kilometerstand-Zeile pro Tag statt einer pro Kilometer.
  - Indizes für jede Fahrzeug-Tabelle, gzip für Seiten und Styles (eine Seite schrumpft auf etwa ein Fünftel), lange Zwischenspeicherung versionierter Dateien, tägliche Datenbankpflege, sicherere SQLite-Einstellungen (`synchronous=NORMAL`, Wartezeit, Cache).
- **Elektroautos sagen „Ladestationen“** statt „Tankstellen“ (eine Integration für Ladepunkte folgt noch).
- Doppelte Style-Regeln zwischen `app.css` und `pc-core.css` zusammengeführt; das Design-Handbuch hat ein Kapitel zu Geschwindigkeit/Datenmenge und Einträge für die Über-Seite und den Seitenwechsel.

## 0.3.95
- **Neue Seite „Über“** (Weiteres → Allgemein): Version, Datenbank- und Dateigröße, Anzahl Fahrzeuge und Einträge und je Fahrzeug, welche Plugins und Integrationen installiert sind – mit Version, Autor und wann ein Plugin zuletzt Daten geschickt hat –, dazu die Dienste der App, die verwendeten Bibliotheken, die Quellenangaben und ein kurzer Hinweis zum Autor mit optionalem Kaffee-Link. Nur diese Seite bittet um Unterstützung.
- Das Demo-Plugin nennt jetzt seinen Autor.

## 0.3.94
- **Logo in der Seitenleiste:** das Auto ist das Originalbild, freigestellt (transparenter Hintergrund, gleiche Pixel, gleiche Stelle); der Rahmen ist neu gebaut: so groß und so rund wie ein Navigationseintrag, mit dünnem Rand, der dem Theme folgt (Akzent zu Grün), statt des dicken eingebackenen. Ein hochgeladenes Icon wird ganz gezeigt. Klick: bei einem Fahrzeug zurück zum Dashboard, bei mehreren zur Liste aller Fahrzeuge.

## 0.3.93
- **Tanken oder Laden – pro Fahrzeug.** Jedes Fahrzeug hat eine „Energie-Ansicht“ (automatisch / Tanken / Laden; Fahrzeugformular → Energie). Elektroautos sagen standardmäßig *Laden* (Ladeprotokoll, Ladepunkt, Energie in kWh, Ladezustand), alles andere *Tanken*; ein Plug-in-Hybrid lässt sich von Hand umstellen. Es ändern sich nur die Wörter, und zwar für jedes Fahrzeug einzeln.
- **Warnstufen pro Fahrzeug.** Lege fest, ab wann Balken und Symbol unter dem Auto gelb und rot werden – nach Füllstand (Standard 25 % / 10 %) und/oder nach Reichweite in km. Der schlechtere Wert zählt.
- **Demo-E-Auto:** ein zweites Demo-Auto (elektrisch), das bei leerer Batterie einsteckt und lädt – Laden, eingesteckt, Leistung, Restminuten, Limit – alles über die Plugin-Schnittstelle.
- **Doku:** was ein Plugin ist (jede Verbindung zu einem Auto, der einzige Weg, und was dahinter stecken kann) in der Plugin-Doku und in `CLAUDE.md`.

## 0.3.92
- **Was das Auto meldet, zählt mit:** die eigenen Meldungen des Autos und ein vom Auto gemeldeter Service, der in 30 Tagen / 1.000 km fällig oder überfällig ist, zählen jetzt in der Kachel „Sicherheit“ und im Warnpunkt auf dem Sicherheits-Tab und erscheinen auf der Sicherheits-Seite („Fahrzeugmeldungen“) und im gleichnamigen Home-Widget.

## 0.3.91
- **Connector-API: die typischen Fahrzeugsignale.** Neue Lesefelder: Kühlmittel- und Öltemperatur, Innenraum- und Solltemperatur, Klima an/aus, Fahrtrichtung, Verbrauch, der eigene Service des Autos (Tage / km), eingesteckt, Ladelimit und Restminuten, Feststellbremse und Licht (Abblend-, Fernlicht, Warnblinker, Standlicht). Sie erscheinen im Widget „Fahrzeugdaten live“ auf Home, wenn ein Plugin sie sendet.

## 0.3.90
- **Mehr Lesefelder in der Connector-API:** `speed_kmh`, `outside_temp_c`, `battery_12v_v`, `battery_pct`, `charging`, `charge_power_kw`, `tyre_pressure_bar` (pro Rad) – auf Home in einem Widget „Fahrzeugdaten live“, das nur erscheint, wenn ein Plugin davon etwas sendet.
- **Erste Schnittstelle zum Fahrzeug hin: Debug.** Eine Person schaltet Debug pro Fahrzeug ein oder aus (Integrationen & Plugins → Debug & Protokoll). Das Plugin liest den Schalter (`GET /control`, auch in jeder Daten-Antwort) und sendet, solange er an ist, Log-Zeilen (`POST /logs`); ist er aus, werden sie abgelehnt (`409`) und nichts wird gespeichert. Die Seite *Debug & Protokoll* zeigt die neuesten 1000 Zeilen. Das Plugin des Demo-Autos macht genau das.
- API-Dokumentation erweitert (EN und DE).

## 0.3.89
- **Home zeigt live, was das Auto meldet.** Home und Sicherheit aktualisieren sich von selbst (ohne Neuladen) für jedes Fahrzeug, das Daten von einem Plugin bekommt oder ein Connector-Token hat – Türen, Fenster, Reichweite, Tankstand, Position, Zündung, Verriegelung.
- **Neu: Meldungen vom Auto.** Die Connector-API nimmt `warnings` an (`{"code": "Text"}`, `null` entfernt einen Code), zum Beispiel eine Reifendruck- oder Motorwarnung; Home zeigt sie im Widget „Fahrzeugmeldungen“, solange sie aktiv sind.
- **Das Demo-Auto spricht jetzt über die echte Schnittstelle:** alle 10 Sekunden sendet es per POST an `/api/v1/vehicles/<id>/data` mit eigenem Token – wie ein Plugin im Auto – dazu ab und zu eine Fahrzeugmeldung, die kommt und wieder geht.

## 0.3.88
- **Demo-Auto: mehr Geschehen, weniger Schreiben.** Im Stand öffnen und schließen sich Türen und Fenster aller Art zufällig; beim Fahren ändern sich bei jeder Meldung Position, Kilometerstand, Reichweite und Tankstand. Der Kilometerstand hat pro Fahrt einen Eintrag, der beim Fahren aktualisiert wird, statt bei jeder Meldung einen neuen.

## 0.3.87
- **Demo-Auto: nur was ein Connector sendet, ohne Neuladen.** Das Demo-Auto meldet jetzt nur, was ein echtes Plugin senden kann (Position, Kilometerstand, Tankstand, Reichweite, Zündung, Türen, Fenster, Verriegelung) – es legt keine Fahrten oder Tankbuch-Einträge mehr an. Home und Sicherheit aktualisieren nur die geänderten Teile statt neu zu laden, die Navigation blitzt also nicht mehr und „Gespeichert“ kommt nicht ständig zurück.

## 0.3.86
- **Demo-Auto wie ein verbundenes Auto:** neue Werte alle 10 Sekunden, und das Auto hat jetzt einen „Demo connector“ mit eigenem Token, dessen „zuletzt genutzt“ bei jeder Meldung aktualisiert wird – das Auto führt es unter „Integrationen & Plugins“ als eingerichtetes Plugin – es sieht aus, als wäre ein Plugin installiert und liefert Daten.

## 0.3.85
- **Demo-Auto sendet Live-Daten:** das Demo-Auto verhält sich jetzt wie ein verbundenes Auto – alle paar Sekunden entriegelt es, öffnet eine Tür, startet, fährt eine Strecke (Position, Kilometerstand, Tankstand und Reichweite ändern sich), hält an, speichert die Fahrt (mit Strecke), tankt bei wenig Sprit, verriegelt wieder und öffnet ab und zu ein Fenster. Die Daten laufen über denselben Weg wie bei einem echten Connector (`connectors.ingest`), und Home und Sicherheit laden sich selbst neu, wenn sich etwas ändert – ideal, um jedes Widget live zu sehen. Das machen nur Demo-Autos.

## 0.3.84
- **Farben in jedem Theme:** der Warnpunkt auf einem Tab hatte einen festen dunklen Ring (falsch bei hellen Themes), außerdem waren einige Grüntöne, das „bald“-Gelb und Fokus-/Zieh-Umrisse feste Farben – alles folgt jetzt den Theme-Werten.

## 0.3.83
- **Flackern zwischen Seiten:** eine Bildschirmaufnahme aus der Home-Assistant-App zeigte bei dunklen Themes bei jedem Seitenwechsel ein weißes Einzelbild. Seiten wechseln jetzt mit kurzer Überblendung (`@view-transition`), die die alte Seite stehen lässt, bis die neue bereit ist (braucht ein aktuelles iOS / einen aktuellen Browser; ältere verhalten sich wie bisher).

## 0.3.82
- **„Gespeichert“ schwebt:** die grüne Bestätigung schiebt die Seite nicht mehr unter die Home-Assistant-Kopfleiste (das quetschte den Inhalt), sondern schwebt oben und blendet nach ein paar Sekunden aus. Fehlermeldungen bleiben mit sauberem Abstand in der Seite.

## 0.3.81
- **Kein Flackern mehr in der Home-Assistant-App:** die Ränder für „eingebettet“ werden vor dem ersten Zeichnen gesetzt (ein winziges Skript im Seitenkopf statt eines verzögerten), und das Theme Tag / Nacht lädt seine hellen Farben als normales blockierendes Stylesheet statt per `@import`.

## 0.3.80
- **Tag-/Nacht-Farben:** neues Theme „Tag / Nacht“ (Einstellungen → Farben): der originale rote Look, der automatisch dem Gerät folgt – hell am Tag, dunkel in der Nacht – auf jedem Gerät, das sein Erscheinungsbild umschaltet.

## 0.3.79
- **Listen auf dem Handy:** Serviceheft, Tanken, Fahrten, Termine, Wartungsplan, Teile usw. laufen nicht mehr aus dem Bild – jeder Eintrag ist eine kleine Karte mit Beschriftung über den Werten. Der Wartungsplan zeigt „zuletzt erledigt“ nicht mehr doppelt; „Typische Punkte anlegen“ wird auf kleinen Bildschirmen zum Icon.

## 0.3.78
- **Helle Farben:** zwei neue Themes, „Hell“ (roter Akzent) und „Hellblau“, unter Einstellungen → Farben. Die ganze App folgt (Karten, Tab-Leiste, Chips, Karte ohne dunklen Filter), ebenso die Browserfarben (`color-scheme`, Statusleiste). Eine Theme-Datei kennzeichnet sich mit `/* scheme: light */` in der ersten Zeile als hell.

## 0.3.77
- **Demo-Auto:** auf der Seite „Neues Fahrzeug“ legt „Demo-Auto anlegen“ ein erfundenes Fahrzeug mit zwei Jahren Daten in allen Bereichen an (Service, Tanken, Fahrten mit Strecke, Termine in allen Zuständen, Aufgaben, Teile, Reifen, Zähler, Live-Werte), um die ganze App auszuprobieren.
- **Home-Assistant-Mobil:** in der App entfallen die zusätzlichen Ränder oben und unten, die Seiten verschenken keinen Platz mehr und wirken nicht mehr gequetscht.

## 0.3.76
- **Erster Start:** zuerst eine Sprach-Auswahl als Dropdown; die Wahl lädt die Seite in dieser Sprache neu (Willkommenstext, Hinweis, dass man es später in den Einstellungen ändern kann, und der Weiter-Knopf).
- **Fahrzeug anlegen / bearbeiten:** Icon-Karten statt eines langen Formulars - *Dein Fahrzeug* (Name, Kennzeichen, Baujahr, Marke, Modell, Kraftstoff als große Icon-Kacheln, Kilometerstand, Foto, Wartungsvorschläge) ist immer offen; Identifikation, Technik, Energie, Papiere und die Home-Assistant-Verknüpfung sind einklappbare Gruppen, beim Anlegen geschlossen. Ein kurzes Willkommensbanner erklärt, dass nur der Name nötig ist.
- **Farbauswahl:** die Theme-Namen bleiben innerhalb ihrer Kacheln.

## 0.3.75
- **Weiteres hat vier Oberbegriffe** (Fahrzeug, Wartung, Fahrten & Tanken, Sicherheit) statt einem Dutzend Einzelseiten. Jede Oberbegriff-Seite zeigt eine Umschaltleiste zwischen ihren Seiten (Fahrzeug: Daten · Dokumente · Reifen; Wartung: Termine · Plan · Servicebuch · Teile · Umbauten; Fahrten & Tanken: Fahrten · Tanken · Kilometer · Auswertung). Adressen und Funktionen sind unverändert; für ein Fahrzeug ausgeblendete Funktionen fehlen in der Leiste.

## 0.3.74
- **Fahrzeugdaten, Reihenfolge und Logik:** Identität (Marke, Modell, Baujahr, Herstelldatum, Typ, Kilometerstand, FIN zuletzt als breite Kachel), Technik (Motor, die beiden Kennbuchstaben nebeneinander, Antrieb und Getriebe nebeneinander, Karosserie), Energie, Papiere (Kennzeichen, HSN/TSN, Farbe und Farbcode als getrennte Kacheln, Schlüsselnummern breit). Das Formular folgt derselben Reihenfolge; der Name nimmt die ganze Zeile.

## 0.3.73
- **Fahrzeugdaten in zwei Spalten,** auch auf dem Handy: jeder Wert ist eine kompakte Kachel (kleine Beschriftung mit Icon darüber, Wert darunter); lange Werte (FIN, Motor, Schlüsselnummern) nehmen die ganze Zeile.

## 0.3.72
- **Fahrzeugdaten:** Tankgröße, Akkukapazität und 12-V-Batterie sind drei getrennte Felder in einer eigenen Gruppe *Energie* (Kraftstoff, Tankgröße in L, Akkukapazität in kWh, 12-V-Batterie). Die Reichweiten-Zeile auf Home zeigt die verbleibenden Liter (bei Elektroautos kWh).

## 0.3.71
- **Farben sind Tokens:** jede Akzent- und Statusfarbe im CSS ist ein Token (`--accent`, `--accent-rgb`, `--ok-rgb` ...). Ein **Theme** ist eine kleine CSS-Datei in `static/themes/`, die nur diese Tokens überschreibt - Aufbau und Funktionen bleiben gleich (Einstellungen → Farben; *Ozean* und *Sonnenuntergang* liegen als Beispiele bei). Ein Test verhindert, dass feste Farben wieder einschleichen.
- **Ein Knopf-System:** eine einzige Definition (Radius `--r-m`, moderner roter Verlauf für primär, rot umrandet für danger) und eine Regel für runde Icon-Knöpfe; alte doppelte Karten-, Knopf- und Tabellenregeln entfernt.
- **Design-Handbuch** in `docs/design.md` (EN) und `docs/design.de.md` (DE): Tokens, Breakpoints, Bausteine, Verhaltensregeln und eine Checkliste.
- **Seitenköpfe:** eine ruhigere Titelgröße auf allen Seiten; der Titel schrumpft, bevor er den Aktionsknopf aus dem Bildschirm schiebt.

## 0.3.70
- **Reifen:** jeder Satz ist eine Karte (Saison-Icon, Montiert-Marke, Kacheln für Größe, Saison, DOT und Lagerort, Notizen, Montieren-Knopf) - auf breiten Bildschirmen zwei nebeneinander. Das Eingabeformular ist modern: eine Saison-Auswahl mit Icons, große Felder mit Beispielwerten und ein klarer Speichern-Knopf.

## 0.3.69
- **Mitgelieferte Funktionen pro Fahrzeug ausblenden:** unter *Erweiterungen* jedes Fahrzeugs eine Liste der mitgelieferten Funktionen (Reifen, Teile, Dokumente, ...) mit je einem Schalter. Eine ausgeblendete Funktion verschwindet nur bei diesem Fahrzeug aus Navigation, Home, Weiteres und den Warnpunkten; andere Fahrzeuge behalten sie. Die systemweiten Schalter bleiben unter Einstellungen → Systemdienste.

## 0.3.68
- **Listenseiten** (Service, Fahrten, Tanken, Termine, Wartung, Reifen, Teile, Umbauten, Zähler): das Eingabeformular ist hinter einer klaren „+ Hinzufügen“-Leiste eingeklappt, eine leere Liste zeigt einen richtigen Leerzustand statt einer losen Zeile.

## 0.3.67
- **Live-Bearbeitung der Home-Widgets:** *Widgets bearbeiten* macht Home selbst zum Editor. Ein Widget am Griff greifen: es wird mit weißer Kontur angehoben, ein weißer gestrichelter Rahmen zeigt, wo es landet, die anderen rutschen zur Seite (die Seite scrollt, wenn man es nah am oberen oder unteren Rand hält). Den roten Balken am rechten Rand ziehen, um es klein oder breit zu machen, auf das Auge tippen, um es auszublenden. Alles wird sofort gespeichert; ausgeblendete Widgets bleiben beim Bearbeiten sichtbar (abgedunkelt). Die eigene Editor-Seite bleibt als Rückfall.

## 0.3.66
- **Home-Widgets:** die gemischten Kacheln und Karten sind jetzt einheitliche Widgets in einem Zwei-Spalten-Raster (klein = halbe Zeile, breit = ganze Zeile; Zeilen sind immer gleich hoch). Widgets ohne Daten erscheinen nicht („Braucht Aufmerksamkeit“ nur, wenn etwas fällig ist).
- **Widgets bearbeiten** (Knopf unten auf Home): anzeigen oder ausblenden, klein oder breit, nach oben und unten verschieben - pro Fahrzeug gespeichert - und ein „+“-Eintrag, der zu den Integrationen des Fahrzeugs führt, woher weitere Widgets kommen werden. Das Kilometerstand-Formular auf Home entfällt (dafür gibt es die Kilometerstand-Seite).
- Die Versionszeile ganz unten erscheint jetzt nur noch in *Weiteres*.

## 0.3.65
- **Home-Hero, nur Kilometerstand:** das Icon ist ein Kilometerzähler (kein Tacho) und grün.

## 0.3.64
- **Home-Hero, nur Kilometerstand:** Beschriftung etwas tiefer und näher an der Zahl.

## 0.3.63
- **Home-Hero, nur Kilometerstand:** am Auto angedockt (der Schein unter dem Auto liegt hinter der Beschriftung), darunter der übliche Blockabstand.

## 0.3.62
- **Home-Hero, nur Kilometerstand:** ohne Kasten - kleine Beschriftung mit Tacho-Icon und darunter die große Zahl, zentriert unter dem Auto.

## 0.3.61
- **Home-Hero, Reichweite:** unter dem Balken „noch ca. 38,1 L im Tank · Reichweite laut Fahrzeug“ (Liter nur, wenn die Tankgröße eingetragen ist) und „zuletzt: 13.11. 16:04“ - statt „gerade eben“.
- **Home-Hero, nur Kilometerstand:** in einer Glaskarte mit Tacho-Icon (und dem Tankstand mit Zapfsäulen-Icon, wenn bekannt).

## 0.3.60
- **Home-Hero:** Die große Zahl unter dem Auto ist die vom Auto gemeldete *Reichweite* mit Tankstand (Zapfsäulen-Icon, bernsteinfarben bei fast leerem Tank) und der Zeit der letzten Meldung. Ohne Reichweite ist es der Kilometerstand; die Kilometerstand-Kachel erscheint nur, wenn die Reichweite die große Zahl ist, damit nichts doppelt steht.
- Unter dem Namen: die Modellzeile und eine eigene Zeile „letztes Signal“ mit dem grünen Punkt (nur, wenn das Auto etwas gemeldet hat).

## 0.3.59
- **Home auf Tablet / Desktop:** Auto-Spalte und Karten-Spalte sind 50 / 50 geteilt.

## 0.3.58
- **Home auf Tablet / Desktop:** die Spalte mit dem Auto ist nicht mehr gequetscht - die breite Seitenleiste mit Beschriftung beginnt jetzt bei 1280 px (darunter nur Icons), und Home nutzt denselben Rand (14 px), Spaltenabstand (14 px) und dieselbe Oberkante (18 px) wie *Weiteres*.

## 0.3.57
- **Fahrzeug löschen:** Papierkorb-Knopf auf jeder Karte in *Fahrzeuge* (auch bei archivierten) mit einem Bestätigungsdialog in der App, der auflistet, was gelöscht wird; alles, was zum Fahrzeug gehört, wird entfernt (Daten, Dateien, Foto, Tokens, Anbindungen), andere Fahrzeuge bleiben unberührt.
- **Fahrzeuge-Seite:** gleichmäßige Abstände zwischen den Karten und das Autobild auf jeder Karte.

## 0.3.56
- **Neue 404-Seite:** große 404 mit Farbverlauf und einem Auto auf bewegter Straße, ein kurzer Hinweis (umbenannte Fahrzeuge haben eine neue Adresse), die angeforderte Adresse und Knöpfe zu Übersicht und Fahrzeuge.

## 0.3.55
- **Home ohne Modellzeile:** mehr Luft zwischen Name und den Chips HU / Wartung, und das Auto sitzt näher an den Chips.

## 0.3.54
- **Home auf dem Handy:** Der obere Rand des Heros (Kennzeichen oder Name) liegt 18 px vom oberen Rand, wie der Kopf jeder anderen Seite (vorher 14 px).

## 0.3.53
- **Kein Kennzeichen, kein Kennzeichen-Chip:** ohne Kennzeichen zeigt Home oben nichts an (der gestrichelte Platzhalter entfällt).
- Ein einzelner Strich in einem Textfeld (Kennzeichen, Marke, …) gilt als leer und wird nicht gespeichert.

## 0.3.52
- **Handy:** Der Hauptknopf im Seitenkopf (Bearbeiten, Fahrzeug hinzufügen) ist ein reiner Icon-Kreis und wird am rechten Rand nicht mehr abgeschnitten.

## 0.3.51
- **Fahrzeugdaten:** *Bearbeiten* ist ein Knopf oben rechts im Seitenkopf (statt eines kleinen Stifts in der Karte).

## 0.3.50
- **Weiteres:** der Eintrag heißt jetzt *Fahrzeugdaten*.
- **Fahrzeugdaten-Formular** ist wie die Seite selbst gruppiert (Fahrzeug, Technik, Papiere & Optik, Sonstiges) und zeigt neutrale Beispielwerte als Platzhalter.

## 0.3.49
- **Zurück-Knopf auf dem Handy:** die rote Zeile „‹ Weiteres“ ist durch einen runden Glas-Knopf mit Pfeil vor dem Seitentitel ersetzt (spart eine Zeile, passt zu den anderen runden Knöpfen).

## 0.3.48
- **Tab-Leiste auf dem Handy folgt den Radius-Werten:** äußerer Radius = Radius der Kachel + Innenabstand, dadurch sind Leiste und markierter Tab wieder konzentrisch.

## 0.3.47
- **Auto wechseln in Weiteres belässt dich in Weiteres:** du landest in der Weiteres-Liste (oder auf derselben Seite) des anderen Autos statt auf dessen Startseite.

## 0.3.46
- **Überall auf derselben Linie:** Der Seitentitel steht auf jeder Seite in einer festen 44-px-Zeile, und neben der Weiteres-Liste beginnt die erste Karte der Seite exakt auf derselben Linie wie die erste Karte der Liste (geprüft bei Fahrzeugdaten, Fahrzeuge, Dokumente, Reifen, Termine, Einstellungen, Integrationen).

## 0.3.45
- **Auto-wechseln-Icon ist ein echter Kreis** (40 × 40 px, rundum 9 px zum Kartenrand): die globale Button-Regel hatte es verzogen.

## 0.3.44
- **Überall weniger runde Ecken:** Radius-Werte verkleinert (Karten 22 → 16 px, mittel 16 → 12 px, klein 12 → 8 px); runde Chips und die schwebende Tab-Leiste bleiben rund.

## 0.3.43
- **Feste Abstands-Werte** (`--sp-edge`, `--sp-col`, `--sp-top`, `--sp-head`, `--sp-block`, `--head-h` in `pc-core.css`): Rand, Spaltenabstand, Oberkante und Kopfhöhe sind einmal festgelegt und werden vom Seitenlayout benutzt, damit Liste und Seite auf demselben Raster liegen (14 px zu den Rändern, 14 px zwischen den Spalten, Kopf 18 px vom oberen Rand).

## 0.3.42
- **Tablet / Desktop:** Der Seitenkopf neben der Weiteres-Liste und der Titel *Weiteres* stehen auf genau derselben Linie, 18 px vom oberen Rand wie der Kopf jeder anderen Seite.

## 0.3.41
- **Tablet / Desktop:** Die Seite neben der Weiteres-Liste füllt ihre Spalte mit demselben Seitenabstand wie die Liste links (sie war geschrumpft und zentriert).

## 0.3.40
- **Tablet:** Die Weiteres-Liste klebt nicht mehr an der Seitenleiste (Seitenabstand) und ist zwischen 1000 und 1100 px schmaler und kompakter.

## 0.3.39
- **Weiteres näher am Original:** Liste + Seite nebeneinander erst ab 1000 px (darunter die einfache Liste in voller Breite), Listenspalte 340–390 px mit der Überschrift *Weiteres* oben, Schriftgrößen der Liste wie im Original. *Auto wechseln* gibt es nur noch in Weiteres, als Icon neben dem aktuellen Auto und nur bei mehr als einem Auto (kein Kennzeichen, kein Knopf in Seitenköpfen oder im Hero).

## 0.3.38
- **Die Seiten der Ersteinrichtung haben keine Navigation:** Sprach- und Zugangsseite zeigen keine Seitenleiste, Tab-Leiste und keinen „‹ Weiteres“-Link mehr.

## 0.3.37
- **Weiteres ist für beliebig viele Autos geordnet:** oben das aktuelle Auto mit *Wechseln*, darunter alles, was zu diesem Auto gehört (Seiten, *Erweiterungen* = seine Integrationen und Plugins), ganz unten *Allgemein* mit Konto & Login, Fahrzeuge und Einstellungen, die immer da sind. Die globale Seite „Dienste“ heißt jetzt „Systemdienste“ und ist über die Einstellungen erreichbar.

## 0.3.36
- **Konto & Login ist eine eigene Seite** (Weiteres → App → Konto & Login), getrennt von den Einstellungen.

## 0.3.35
- Der gewählte Eintrag in der Weiteres-Liste ist nur noch etwas heller; seine Icons behalten ihre Farbe (kein Rot).

## 0.3.34
- **Fehlerbehebung: Auf Tablets und Desktops fehlte die Weiteres-Liste auf der Weiteres-Seite selbst.** Sie steht jetzt links neben der Seite, wie auf allen Seiten unter Weiteres.

## 0.3.33
- Projekt-Hinweise für Mitwirkende (`CLAUDE.md`) und die Bild-Skripte (`tools/`). Keine Änderung an der App.

## 0.3.32
- Start-Tests: `run.sh` läuft unter den Regeln für ungesetzte Variablen mit jeder Kombination optionaler Optionen, und der echte Server wird auf einem frischen Datenordner gestartet (Migrationen, `/healthz`, erste Seite). Der Startfehler aus 0.3.30 wäre aufgefallen.

## 0.3.31
- **Fehlerbehebung: Das Add-on startete in 0.3.30 nicht** („CARASSISTANT_LANGUAGE: unbound variable“ in `run.sh`). Die optionale Option `language` wird jetzt sicher behandelt, und ein Test prüft, dass `run.sh` nie eine möglicherweise ungesetzte Variable liest.

## 0.3.30
- **Lesbare Fahrzeug-Adressen:** `/v/mein-golf` statt `/v/1` (Umlaute aufgelöst, Leerzeichen werden Bindestriche, bei gleichen Namen kommt eine Zahl dazu; ein umbenanntes Auto bekommt die neue Adresse; alte Adressen mit Nummer funktionieren weiter).
- **Auto-Wechsler:** Ein Wechsel-Knopf neben dem Namen öffnet ein dunkles Overlay mit allen Autos (Bild, Name, Kennzeichen). Es ersetzt die obere Leiste, die bei mehr als einem Auto jede Seite nach unten schob.
- **Kennzeichen** als neutraler Chip, der zu jedem Land passt; bis eins eingetragen ist, steht ein gestrichelter Platzhalter da.
- **Tablet / Desktop:** „Weiteres“ ist eine zweite Navigation links (mit „Auto wechseln“), die gewählte Seite öffnet sich rechts. Das Handy bleibt unverändert.
- **Sprachen sind erweiterbar:** Eine Sprache ist eine Datei `locales/<code>.json` (siehe `docs/translating.de.md`); sie erscheint von selbst in der Frage beim ersten Start und in den Einstellungen, mit eigenem Datumsformat und eigener Schreibrichtung. Die Add-on-Option `language` ist jetzt optional.
- Die Überblendung zwischen den Seiten ist entfernt (sie ließ Seiten hell aufblitzen).

## 0.3.29
- Nach dem ersten Fahrzeug leitet die App ohne Query-String auf die Zugriffsfrage weiter (Versuch, ein „400: Bad Request“ des Home-Assistant-Proxys nach dem ersten Auto zu vermeiden).
- Die Sprachauswahl beim ersten Start ist immer englisch, auch die Navigation, bis du Deutsch wählst.

## 0.3.28
- Add-on-Seite in Home Assistant: nur Englisch, ohne Bild und ohne Links (dort nicht nutzbar).
- CI repariert: Die Tests finden ihren Importpfad in der pyproject (die CI ruft `pytest` direkt auf), und `pyyaml` wird installiert.

## 0.3.27
- **Integrationen und Plugins pro Auto:** *Auto → Weiteres → Integrationen*. Paket hochladen (`plugin.json` oder Zip; nur die Beschreibung wird gelesen, nichts ausgeführt), einrichten, Einstellungen ändern, Token eines Plugins ersetzen oder entfernen. Optionale Extras (z. B. Webradio) werden angeboten, nie von allein hinzugefügt. Die globale Seite heißt jetzt „Dienste“ (Tankerkönig, MQTT, Benachrichtigungen).
- **Ein Verbindungs-Token gehört zu genau einem Auto** („alle Fahrzeuge“ entfällt).
- **Connector API:** neue Felder `doors`, `windows` (namensweise zusammengeführt, `null` entfernt) und `locked`, dazu `GET /api/v1/vehicles/<id>/data` zum Zurücklesen. Vollständige Entwickler-Doku (EN/DE) in `docs/api*.md` und `docs/plugins*.md`.
- **Sicherheits-Seite:** Verriegelungs-Banner, Zusammenfassung und Listen für Türen/Fenster mit Alter; offene Türen und Fenster zählen als offene Punkte und färben den Punkt am Sicherheits-Tab.
- **Der erste Start fragt nach der Sprache** (English oder Deutsch); sie lässt sich weiter in den Einstellungen ändern.
- **Jede Seite außer Home hat denselben Kopf:** Icon, Titel (und Name des Autos), Aktionen rechts; der Auto-Kopf mit Kennzeichen und Kilometerstand erscheint nur auf Home.
- **Einstellungen → Auf Werkseinstellungen zurücksetzen:** löscht nach Eintippen von RESET alle Daten und hochgeladenen Dateien; die App startet wie neu (zum Testen und für einen Neustart).
- **Favicon:** für kleine Größen zugeschnitten, dazu `/favicon.ico`; neues App-Icon, Add-on-Logo und Banner überall.
- Standard-Autobild für Fahrzeuge ohne Foto, Home-Layout mit schwebenden HU-/Wartungs-Chips.

## 0.3.26
- **Fehlerbehebung: Beim Anlegen eines Fahrzeugs konnte „400 Bad Request“ kommen.** Von Hand getippte Werte werden jetzt verstanden: Leistung als `110`, `110 kW` oder `150 PS`, Hubraum als `1968`, `1.968`, `2.0` oder `1,6 l`, eine FIN mit Leerzeichen oder Bindestrichen, das Herstelldatum als `03.05.2020`. Ein abgelehntes Formular zeigt weiterhin, was falsch war, behält deine Eingaben und legt nie ein Fahrzeug an.
- **Fehlerbehebung: Die Startseite ist Home.** Die Navigation markierte auf der Startseite ohne Fahrzeug *Weiteres* (und zeigte „‹ Weiteres“).
- **Fehlerbehebung: In der schmalen Sidebar (Tablet) sitzt das Logo jetzt exakt mittig über den Icons.**
- Die beiden Hauptschriften werden vorab geladen, das verringert das Flackern beim Seitenwechsel.
- **Startseite:** „Fahrzeug hinzufügen“ erscheint nur noch einmal (es stand doppelt da, solange noch kein Fahrzeug existierte). Der Fahrzeug-Wechsler oben rechts erscheint weiterhin nur bei mehr als einem Fahrzeug.
- **Neues App-Icon, Add-on-Logo und Banner**, freigestellt mit transparentem Hintergrund und auf die Farben der Seite abgestimmt (Akzentrot zu Status-Grün, das Blau-Schwarz der Seite, Schrift Space Grotesk).

## 0.3.25
- Aufräumen: neutrale Formulierungen im Changelog und in Code-Kommentaren, neutraler Benutzername in einem Test. Keine funktionale Änderung.

## 0.3.24
- **Die Standort-Karte ist jetzt standardmäßig aus.** Car Assistant lädt nichts aus dem Internet, bis du die Karte unter Einstellungen → Karte einschaltest. Der Kachel-Host ist in der Content-Security-Policy nur erlaubt, solange die Karte an ist. Ohne Karte zeigt die Seite die Koordinaten und die Navigations-Buttons.

## 0.3.23
- **Status auf Home:** zwei Plaketten am Autobild – **Zündung** (an/aus) und **Türen & Fenster** (geschlossen / eine offen / n offen). Sie erscheinen nur, wenn Daten vorliegen.
- **Standort-Karte** auf Home: letzte bekannte Position, „Geparkt seit“, „Letztes Signal“, eine Karte und Navigations-Buttons (Waze, Google Maps, Apple Maps). Die Karte ist Leaflet (mitgeliefert) mit OpenStreetMap-Kacheln, standardmäßig dunkel mit Sonne/Mond-Umschalter. **Einstellungen → Karte** schaltet die Kacheln ab (sonst sieht OpenStreetMap deine IP-Adresse und den Kartenausschnitt); die Position erscheint dann als Koordinaten.
- Connector API: neues Feld `ignition` (true/false).
- Die Content-Security-Policy erlaubt nun Bilder von `*.tile.openstreetmap.org` und sonst nichts Neues; das Karten-Skript liegt in einer eigenen Datei (keine Inline-Skripte).

## 0.3.22
- **Sidebar korrigiert:** Der Glas-Kasten um die Navigationsliste ist weg. Die Glaskapsel gehört nur zur Handy-Leiste; in der Sidebar steht die Liste wieder flach, nur der aktive Eintrag ist hervorgehoben. Logo (46 px, kleine Rundung), Sidebar-Breite (84 px), Untertitel-Schrift und Status-Punkt haben wieder die vorgesehenen Werte, die späten Überschreibungen, die davon abwichen, sind entfernt. Ein Test verhindert, dass der Kasten zurückkommt.

## 0.3.21
- **Punkte auf den Tabs:** Ein Tab bekommt einen kleinen Punkt, wenn die Seite dahinter einen offenen Punkt hat (überfällig oder bald fällig): Sicherheit bei jedem offenen Punkt, Service und Wartung bei fälliger Wartung, Termine bei fälligen Terminen. Weiteres bekommt nur dann einen Punkt, wenn der Punkt auf einer nach Weiteres verschobenen Seite liegt. Funktioniert in der unteren Leiste und in der schmalen und breiten Sidebar; Screenreader sagen „braucht Aufmerksamkeit“ an.

## 0.3.20
- **Fahrzeugdaten**-Seite vervollständigt: Hero-Karte mit Kennzeichen-Chip und Motorzeile, drei Gruppen (Fahrzeug, Technik, Papiere & Optik) auf breiten Bildschirmen in zwei Spalten, auf dem Handy in einer. Neue optionale Felder: Herstelldatum, Typ, Motor, Leistung, Hubraum, Motor- und Getriebe-Kennbuchstabe, Antrieb, Getriebe, Karosserie, Batterie, Farbcode, HSN/TSN, Schlüsselnummern und ein Notizfeld für Leuchtmittel und Ersatzteile.
- Grüne Plaketten zeigen die Herkunft eines Werts: **vom Auto** (von einer Integration oder einem Plugin geliefert) und **aus FIN** (Modelljahr aus der FIN, solange kein Jahr eingetragen ist).
- Entwicklung: Die README nennt jetzt die fehlende Test-Abhängigkeit (`pyyaml`).

## 0.3.19
- Navigations-Einstellungen: keine Dropdowns mehr. Alle Seiten per Ziehen am Griff oder mit den Pfeilen anordnen; die ersten vier sind die Leiste, der Rest wandert nach Weiteres. Aus der Leiste genommene Seiten stehen oben in Weiteres.

## 0.3.18
- Neue **Fahrzeugdaten**-Seite: gruppierte Liste (Label links, Wert rechts in Space Mono, Plakette „vom Auto“); der Stift öffnet das Bearbeiten-Formular.

## 0.3.17
- Seiten, die über Weiteres geöffnet werden, haben oben einen Zurück-Button „‹ Weiteres“.

## 0.3.16
- Neue Optik: transparentes Glas (das rote Licht scheint durch die Kacheln), Kacheln, Tab-Leiste und Weiteres-Seite. Icons sind wieder das Material-Design-Icons-Set.

## 0.3.15
- Neue Navigation: Home (fest), vier frei wählbare Seiten mit eigenen Icons (Einstellungen → Navigation), Weiteres (fest). Leiste nur mit Icons; Beschriftung nur in der breiten Seitenleiste.
- Neue Seiten: **Weiteres** (gruppiertes Menü mit farbigen Icon-Kacheln) und **Sicherheit**. Kacheln auf Home erscheinen nur, wenn Daten vorliegen.
- Alle Icons sind jetzt Material Design Icons (Apache-2.0). Seitenleiste: App-Icon mittig über den Navigations-Icons.

## 0.3.14
- Fundament für die Community: **Connector-API** (`/api/v1`). Integrationen und Plugins verbinden sich mit einem Token (*Integrationen → Verbindungen*) und senden Kilometerstand, Tankfüllung, Reichweite und Position mit einer HTTP-Anfrage. Es läuft kein fremder Code in der App. Doku, Beispielskript und Tests ergänzt.

## 0.3.13
- Lizenz: GNU GPL v3.0 (`LICENSE`); Lizenztexte von Material Design Icons (Apache-2.0) und den Schriften (OFL 1.1) unter `licenses/` ergänzt.

## 0.3.12
- Seitenleiste: Das App-Icon richtet sich jetzt exakt an den Navigationspunkten aus (gleiche Breite, zentriert). Quellenangaben für Icons und Schriften in README und Einstellungen.

## 0.3.11
- Kein weißes Aufblitzen mehr beim Wechsel zwischen Seiten: dunkles Farbschema und seitenübergreifender Übergang (die alte Seite bleibt, bis die nächste bereit ist).

## 0.3.10
- Dokumentation aktualisiert (Login, Passkeys, Icons); Button „Repository zu meinem Home Assistant hinzufügen“ in README und Installationsanleitung; Ko-fi-Link (README, Einstellungen, GitHub-Sponsor-Button).

## 0.3.9
- Navigation: auf den Seiten eines Autos zeigt die untere Kapsel die Tabs des Autos plus ein „Mehr“-Menü (weitere Tabs, Fahrzeuge, Tankstellen, Integrationen, Einstellungen); die Tab-Leiste unter dem Auto entfällt.
- Behebt den ungestylten/weißen Start in Home Assistant: sofort dunkler Hintergrund, Stylesheet und Skript sind versioniert und werden immer neu geprüft.

## 0.3.8
- Logo: „Car“ über „Assistant“, in der Schrift der App (Space Grotesk).

## 0.3.7
- Login für den direkten (externen) Zugriff: Benutzer, Passwörter, Passkeys (WebAuthn) und einmalige Wiederherstellungscodes. Innerhalb von Home Assistant ist kein Login nötig; der Direktzugriff bleibt gesperrt, bis ein Konto existiert.
- Nach dem ersten Fahrzeug fragt ein kurzer Einrichtungsschritt, ob die App vorerst ohne Login bleibt oder von außen erreichbar ist (dann Konto nötig).
- Neue Karte *Konto & Login* in den Einstellungen.

## 0.3.6
- Icon für die ganze App oder je Auto unter Einstellungen → Icon austauschbar; es wird überall verwendet. Jedes Auto hat ein eigenes Web-App-Manifest (je Auto eine Home-Bildschirm-App).

## 0.3.5
- Banner in den README-Dateien ergänzt.

## 0.3.4
- Neues App-Icon mit dicker Rot-Grün-Verlaufskontur, überall verwendet (Seitenleiste, Favicon, Home Assistant, GitHub-Banner).

## 0.3.3
- Die Icons verwenden jetzt die Material-Design-Icon-Pfade unverändert.

## 0.3.2
- Neues Design: gefüllte Material-Icons, grüne Status-Chips und Segment-Reiter, Überblick-Kacheln mit Icon-Quadraten und Farbverläufen, große helle Kilometer-Anzeige, zweispaltiges Home auf breiten Bildschirmen.

## 0.3.1
- Neue Navigation: Seitenleiste am Desktop, schwebende Glas-Tableiste am Handy, Fahrzeug-Karte und Pillen-Tabs mit Icons.
- Neues flaches App-Icon, Logo und Banner (ohne Verläufe).

## 0.3.0
- Die Oberfläche ist jetzt standardmäßig auch über den Host-Port 8321 erreichbar (ändern oder ausschalten unter Konfiguration → Netzwerk). Ohne `access_password` bleibt der Port gesperrt; die Seitenleiste funktioniert wie bisher. Die Einstellungen zeigen den veröffentlichten Port.

## 0.2.2
- Fix: Die App startete nicht („Ungültige Konfiguration – expected a URL“), wegen des leeren Standardwerts bei der optionalen `external_url`.

## 0.2.1
- Erste Version als eigenständige Home-Assistant-App (Ingress).
- Fahrzeuge: Servicebuch, Termine, Wartung, Reifen, Umbauten, Teile, Kraftstoff (Tank-zu-Tank-Statistik), eigene Km-Zähler, Fahrten (GPX/CSV), Dokumente.
- Modulare Oberfläche: Module und Integrationen lassen sich ein-/ausschalten; Menü „Auto wechseln“ für mehrere Autos.
- MQTT-Discovery (automatischer Broker, ohne Passwort), Benachrichtigungen, ICS-Kalender, PDF-Bericht, Backup/Restore, Tankstellen (Tankerkönig/OpenStreetMap).
- Optionaler Direktzugriff: Port, Passwortschutz, CSRF-Schutz, `external_url`.
- Dunkles Design mit Icons; Englisch und Deutsch.
