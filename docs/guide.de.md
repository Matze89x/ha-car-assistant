# Benutzerhandbuch

[🇬🇧 English](guide.md) · 🇩🇪 Deutsch

Car Assistant ist ein Fahrtenbuch und Dashboard für deine Autos. Das meiste erklärt sich auf der Seite selbst; hier die kurze Tour.

## Die drei Ebenen

Jede Einstellung liegt auf genau einer Ebene, du weißt also immer, wo du suchen musst. *Einstellungen* hat drei Reiter: zuerst das Auto, dann du, dann die ganze App.

- **Auto** – nur das Auto, das unter dem Titel steht. Wechsle das Auto mit dem Zeichen neben seinem Namen.
    - Foto, Video, Design und Icon
    - Sicherung, Archivieren und Löschen
- **Benutzer** – du.
    - dein Login: Name, Passwort, Passcode und Passkeys ([so geht's](#anmeldung-passkeys-und-passcode))
    - deine Geräte und alle deine Benachrichtigungen (eine Liste für jedes Auto)
    - *Persönliche Einstellungen*: das Start-Auto, das Design, wie viele Einträge eine Liste auf einmal lädt (10, 25, 50 oder 100), die **Navigations-App**, die der Knopf *Route starten* überall öffnet (bis du eine andere wählst: Google Maps), und ob die Seiten [gezoomt](#zoomen-auf-dem-handy) werden dürfen (aus: sie bleiben bei 100 %), der **sanfte Tipp** bei der unteren Leiste (iPhone) und die **Sweep-Animation** der Startseite (standardmäßig aus: die Balken und Marken der Kacheln fahren beim Öffnen der Seite einmal ein, danach 5 Minuten nicht wieder)
    - die Startlinks für eine [Web-App je Auto](#eine-web-app-je-auto)
- **System** – die ganze App, für jedes Auto und jede Person ([Karte für Karte](#der-reiter-system-karte-für-karte)).
    - eine Karte **Region**: Sprache, Datum und Uhrzeit (Reihenfolge des Datums, 12 / 24 Stunden), **Zeitzone** (automatisch = die von Home Assistant; Sommer- und Winterzeit folgen), Einheiten und Währung
    - Design, Karte und Spritpreise
    - Sensoren in Home Assistant
    - [MCP-Zugriff](mcp.de.md)
    - Quellen und Updates: einmal am Tag ein Blick auf ein neues Car Assistant (abschaltbar), auf Paket-Updates und auf neue Pakete (der Punkt am Fuß der Seitenleiste wird gelb, wenn etwas neu ist)
    - die Adresse der App und die Sicherung von allem

## Jede Seite sieht gleich aus

Jede Seite beginnt mit demselben Kopf:

- das Symbol und der Name der Seite, darunter der Name des Autos
- rechts die Knöpfe (Hinzufügen, Bearbeiten, Export ...). Auf dem Handy sind es runde Symbole, auf dem Tablet trägt der wichtigste (der rote) sein Wort, auf einem breiten Bildschirm jeder. Fahre mit dem Zeiger darüber, um den Namen zu lesen.
- das hellgraue **(?)** unter ihnen, immer ein rundes Symbol. Es öffnet in einem neuen Fenster die Stelle dieses Handbuchs zu der Seite.

Direkt darunter, immer an derselben Stelle, steht die *Hinweis-Kachel*. Sie zeigt die kurze Einleitung der Seite (mit einem ⓘ) und – wenn nötig – Meldungen: *Gespeichert* (grün, blendet aus), Warnungen (gelb) und Fehler (rot).

Alles Weitere folgt auf jeder Seite in derselben Reihenfolge, mit demselben Abstand.

Hinter vielen Überschriften der Einstellungen öffnet ein kleines **(?)** die passende Stelle dieses Handbuchs, ebenfalls in einem neuen Fenster und in der Sprache der App.

**Knöpfe.** Nebenaktionen sind leichte, umrandete Knöpfe. Eine Knopfreihe bleibt einzeilig. Nur die eine Hauptaktion einer Seite ist ein gefüllter Knopf.

## Erster Start

Eine kurze Einführung in **fünf Schritten** zeigt dir, wie alles zusammenhängt.

1. **Willkommen** – wähle Sprache und Design.
2. **Überblick** – die sechs Orte der Leiste (Dashboard, Fahrten, Sicherheit, Karte, Tanken, Weiteres) und drei Versprechen: Alles gehört zu einem Auto, deine Daten bleiben bei dir, und du schaltest aus, was du nicht brauchst.
3. **Dein Auto** – ein Name reicht. Kennzeichen, Kraftstoff und Kilometerstand sind freiwillig. Du kannst auch ein Demo-Auto zum Umsehen laden. Alles Weitere trägst du später jederzeit ein: Marke, Modell, Baujahr, Identifikation, Technik, Energie und Papiere.
4. **Was willst du nutzen?** – jede Funktion hat eine Erklärung in einem Satz und ist am Anfang an. Schalte aus, was du nicht brauchst.
    - Die Werkstatt und die Dokumente sind je eine Zeile.
    - Ganz unten, unter *Extras*, stehen die Plugins und Integrationen, die deine Quellen anbieten – die offizielle und die, die du selbst eingetragen hast (Quellen gehören zur App, nicht zu einem Auto) – alle aus, bis du sie willst: zum Beispiel **Home Assistant** (ein Plugin, das Entitäten der Integrationen, die du dort betreibst, ganz einfach ins Auto holt), **Coding**, der **Additivzusatz** (dein eigener Plan für Kraftstoff-Additive; für ein Elektroauto nicht angeboten) und **Panne & Unfall** (die Notfallkarte fürs Handschuhfach). Ein Paket, das ein neueres Car Assistant braucht als deins, wird nicht angeboten.
    - Die Liste wird **beim Öffnen dieses Schritts** aus dem Internet gelesen und ist deshalb immer aktuell; ohne Verbindung bleibt die Kopie, die mit der App kam (oder die zuvor bekannte Liste), und ein Hinweis sagt es – so bleibt die Einführung nie stehen. Was du einschaltest, wird beim Weiterklicken frisch geladen. Vorher wird nichts installiert. Ein Paket mit eigenem Code wartet auf deine Freigabe auf seiner eigenen Seite (Weiteres → Integrationen).
    - **Jedes weitere Auto** durchläuft denselben Schritt gleich nach dem Anlegen – es gibt keinen Weg daran vorbei, nur *Weiter* -, damit jedes Auto genau die Funktionen und Extras bekommt, die es braucht. Das Auto ist vor diesem Schritt schon gespeichert; *Abbrechen* links nimmt es mit allem wieder weg, als wäre es nie angelegt worden (nur solange das Auto noch in diesem Schritt ist).
5. **Wer darf Car Assistant öffnen?** – nur innerhalb von Home Assistant oder auch von außen mit Login.

Zum Schluss schlägt ein **Abschluss** die ersten Schritte vor: Kilometerstand eintragen, eine Tankung eintragen, den letzten Service notieren, das Auto verbinden. Dieselben Schritte warten auf dem Dashboard in der Liste *Los geht's* – dazu der Fahrzeugpass und ein Termin.

Alles lässt sich später ändern. Eine ausgeschaltete Funktion wird nur ausgeblendet – deine Einträge bleiben erhalten.

## Dashboard

Das Dashboard ist die Startseite deines Autos. Es zeigt deine Widgets.

**Die Warnleiste** steht unter dem Bild des Autos und zeigt nur, was einen Blick braucht, zum Beispiel *Diagnose - 3 Fehler gefunden*, *Tanken - noch 6,5 L*, *AdBlue - noch 1.900 km*, *Batterie - unter 12,1 V*, *Partikelfilter - 3 Regenerationen abgebrochen*, *HU - in 34 Tagen* (die HU erst ab zwei Monate vor dem Termin) oder *Alarmanlage - ausgelöst* (rot, sobald die Alarmanlage des Autos ausgelöst hat). Gibt es nichts zu melden, gibt es keine Leiste.

- Die Felder zeigen nur ihr Icon: grün links (etwas ist an oder läuft, oder ein Schritt wird angeboten, etwa eine Tankfüllung eintragen), gelb in der Mitte (bald fällig), roter Rahmen rechts (jetzt fällig).
- Tippe ein Icon an, um es aufzuklappen (Name und eine Zeile), tippe es nochmal an, um seine Seite zu öffnen. Ein anderes Feld schließt das erste, und nach 10 Sekunden klappt es von selbst wieder zu.
- Hat die Alarmanlage des Autos ausgelöst, leuchtet das Feld *Alarmanlage* rot und ein Ring läuft von ihm nach außen. Kein anderes Feld blinkt. Wünscht dein Gerät weniger Bewegung, leuchtet das Feld ohne Bewegung rot.
- Du richtest die Leiste direkt auf dem Dashboard ein, unter *Dashboard anpassen*: Dann zeigt sie ALLE Felder mit Beispielwerten. Tippe ein Feld an, um sein Fenster zu öffnen. Dort schaltest du es für dieses Auto ein oder aus, änderst, wo es einen gibt, seinen Grenzwert (Tage vor der HU, Reichweite von AdBlue, Spannung der Batterie, ...) und tippst auf *Speichern*. Entfernungen und Temperaturen stehen in deinen Einheiten; ein leerer Grenzwert heißt wieder Standard.
- Die Grenzen für Tank- oder Ladestand sind die der Energie des Autos (das Fenster dieses Felds führt dorthin), und ein Wert, den das Auto selbst meldet (zum Beispiel die Grenzen des Partikelfilters), gilt vor den Zahlen der Leiste.
- Felder, die einen Kanal brauchen (Waschwasser-Warnung, Bremsbeläge, Additiv, Kühlmittel, Türen und Fenster, Laden, Alarmanlage), erscheinen nur, wenn das Auto es meldet.

**Ein Blick voraus.** Aus dem Fahrtempo der letzten sechs Monate (dafür braucht es Stände, die mindestens zwei Wochen auseinanderliegen) sagen manche Kacheln, was kommt: die Tank-Kachel *Nächstes Tanken in etwa n Tagen* (wenn das Auto seine Reichweite meldet, nicht älter als drei Tage; nicht beim Elektroauto; nur bis 90 Tage voraus) und die Kilometerstand-Kachel *etwa X km im Jahr*. Die Werkstatt-Kachel sagt, wie weit das AdBlue noch reicht, wenn das die nächste Arbeit ist und das Auto es meldet.

**Anordnen** mit *Dashboard anpassen*:

- Widgets verschieben, ausblenden und in der Größe ändern.
- Der Stift eines Widgets öffnet seine Einstellungen, zum Beispiel das Aussehen des Kilometerstands – oder, bei den Kacheln *Sicherheit*, *Werkstatt*, *Termine* und *Alles Fällige*, wie viel sie sagen.
- Im selben Fenster steht bei *Termine*, *Werkstatt*, *Sicherheit* und dem Tank-Widget *Anzeigen*: immer oder erst, wenn es wichtig wird – ein Termin ab 90, 30, 14 oder 7 Tagen vorher, eine Arbeit, die bald fällig oder überfällig ist, eine Sicherheits-Warnung oder ein niedriger Tankstand. Beim Bearbeiten ist ein Widget, das sonst ausgeblendet wäre, blass zu sehen.
- *Video oder Foto bearbeiten* öffnet das Bild-Fenster.
- Verschieben, Ausblenden und Größe werden sofort gespeichert. Tippe auf die Seite neben den Widgets (oder drücke Escape): Das Bearbeiten ist beendet.
- Im Einstellungsfenster eines Widgets zeigt sich eine Wahl sofort auf der Kachel und wird mit **Speichern** übernommen; das X, **Abbrechen**, Escape oder ein Tipp neben das Fenster lassen alles, wie es war.

Ein neu angelegtes Auto beginnt mit **Schnell erfassen** ganz oben. Zwei Widgets lassen sich über *Dashboard anpassen* ein- und ausschalten: **Schnell erfassen** (Knöpfe für Tanken – oder Laden –, Kilometerstand, Fahrt und eine Arbeit in der Werkstatt) und **Kosten** (was das Auto diesen Monat und dieses Jahr gekostet hat).

**Jedes Widget sieht gleich aus:**

- Symbol und Titel links
- rechts eine kleine Notiz (das letzte Signal des Autos) oder der Pfeil
- dann der Wert und höchstens eine Zeile. Status-Chips stehen rechts, der Text links.

*Aufmerksamkeit*, *Fahrzeugdaten* und *Standort* sind immer eine ganze Zeile. Alle anderen Widgets können klein oder eine ganze Zeile sein. Manche Widgets zeigen sich nur, wenn sie etwas zu sagen haben.

- *Fahrzeugdaten* zeigt eine schlanke Zeile je Wert. In seinen Einstellungen (*Dashboard anpassen*, der Stift) wählst du per Häkchen, welche Werte es zeigt: mindestens einen, höchstens 500. Wählbar ist jeder Wert, den das Auto gemeldet hat – auch jede Tür, jedes Fenster, jedes Rad und jedes Licht einzeln sowie die eigenen Kanäle der Plugins unter dem Namen des Plugins (was ein Plugin auf einer Kachel oder Seite zeigt, für alle; die übrigen nur für Administratoren). In der Auswahl stehen unter jedem Namen klein der Kanal, unter dem der Wert gesendet wird (so lassen sich auch zwei gleiche Namen unterscheiden), und daneben der aktuelle Wert. Ein Zustand wie *closed* oder *comfort* steht in deiner Sprache da. **Motor und Getriebe** stehen hier, soweit das Auto sie meldet: Getriebeöltemperatur, Gang, Drehzahl, Kupplungstemperatur, Ladedruck und Abgastemperatur. Bei Zündung aus, oder wenn das Auto seit einer halben Stunde schweigt, fehlen Gang, Drehzahl und Ladedruck. **Werte von Plugins** (was ein Plugin für Home angibt) stehen ebenfalls hier, mit ihrem Namen und ihrer Einheit. Bis 0.9.19 waren beide eigene Kacheln: Was du gezeigt hattest, bleibt sichtbar, was du ausgeblendet hattest, bleibt ausgeblendet.
- *12-V-Batterie* zeigt, was das Auto meldet: den **Ladezustand** (wenn es ihn kennt) als große Zahl mit der Spannung daneben, sonst die Spannung. Die Kachel wird unter **50 %** oder unter **11,9 V** gelb und sagt, dass die Batterie geladen werden sollte; beide Grenzen änderst du in den Einstellungen der Warnleiste. *Einfach* zeigt die Zahlen und das Urteil; der Standard dazu eine Skala und die letzten sieben Tage als kleine Balken; *Ausführlich* zeichnet die Batterie und zeigt die sieben Tage von beiden mit ihren Werten. Ein Tag zählt mit seinem **tiefsten** Wert, und der Verlauf beginnt mit dem Tag, an dem das Auto zum ersten Mal meldet. Ein Auto, das beides nicht meldet, hat diese Kachel nicht.
- *Standort* zeigt den Ort, ob das Auto hier steht oder fährt, die Karte und drei Navigations-Links. Während der Fahrt steht oben **Live** in Grün mit den Sekunden seit der letzten Meldung, dazu Straße und Geschwindigkeit (wenn das Auto sie meldet) und ein Balken *Fahrt wird aufgezeichnet* mit Startzeit, Startort und Strecke. Derselbe Balken steht während der Fahrt auch oben auf der Seite *Fahrten*.

**Alles Fällige hat EINEN Platz auf dem Dashboard** – ein Termin ist nie eine Arbeit, und eine Arbeit ist nie ein Termin:

- **Werkstatt** zeigt, was von deinem Plan ansteht (die Aufgaben der *Wartung*): die Aufgabe, die als Erste kommt, mit ihren Tagen oder Kilometern und einem Balken dafür, wie viel ihres Intervalls verbraucht ist; sind weitere Aufgaben nah an ihrer Grenze, sagt eine Zeile, wie viele noch fällig sind (*Ausführlich* listet die nächsten Aufgaben). Kilometer werden mit dem Tempo deines Autos in Tage umgerechnet, damit Tage und Kilometer in EINER Reihenfolge stehen. Ohne Plan nennt die Kachel den letzten Eintrag des Servicebuchs. Ein Termin zeigt sich hier nie.
- **Termine** zeigt nur Termine: den nächsten als große Zahl von Tagen mit Titel und Datum, darunter eine Zeile: wie viele überfällig sind, sonst was danach kommt. *Ausführlich* listet bis zu sechs Termine. Was in den nächsten Tagen kommt, steht zuerst. Was erst kurz überfällig ist, folgt. Was schon länger als 30 Tage überfällig ist, wird zurückgestellt: Es wird nicht versteckt, es ist eine Zeile *n überfällig* am Ende.
- **Sicherheit** zeigt zuerst, wie viele Fehlercodes des neuesten Diagnose-Scans offen sind (nicht erledigt, nicht ausgeblendet, der Scan nicht älter als 30 Tage): Die Kachel sagt *n Fehlercodes*, rot, wenn einer davon *Dauerhaft* ist, sonst gelb. Ohne offenen Code sagt sie stattdessen, was das Auto meldet – *n offen* (Türen, Fenster, Meldungen) oder *Alles in Ordnung*; darunter nennt der Standard die ersten zwei offenen Dinge oder, wenn nichts offen ist, die Verriegelung, und *Ausführlich* listet die Verriegelung und was offen ist. Kein Termin gehört in diese Kachel – auch die Hauptuntersuchung (HU / TÜV) nicht: jeder Termin steht bei den *Terminen*.
- **Alles Fällige** ist die eine Liste, in der alles Fällige steht, in derselben Reihenfolge. Jede Zeile führt zu der Seite, auf der die Sache zu Hause ist. Ein neues Dashboard zeigt sie nicht – die Kacheln darüber sagen dasselbe; schalte sie unter *Dashboard anpassen* ein, wenn du eine Liste über alle haben möchtest.

**Wie viel eine Kachel sagt:** Der Stift einer Kachel (*Sicherheit*, *Werkstatt*, *Termine*, *Tanken*, *Letzte Fahrt*, *Ø Verbrauch* und weitere) hat die Einstellung *Umfang der Angaben*. Eine Änderung zeigt sich sofort; *Standard* ist das, was oben beschrieben ist. Eine Kachel ist so hoch wie ihr Inhalt: bei *Einfach* und *Standard* teilen sich zwei kleine Kacheln eine Zeile, bei *Ausführlich* nimmt eine Kachel auf dem Handy für ihre Liste die ganze Zeile, und eine kleine Kachel, die allein stünde, nimmt sie auch.

- **Einfach** – nur das Wichtigste: *Sicherheit* den Zustand (alles in Ordnung, n offen oder n Fehlercodes), *Werkstatt* die Aufgabe, die als Erste kommt, *Termine* den nächsten Termin, *Alles Fällige* zwei Zeilen.
- **Ausführlich** – mehr Zeilen: *Sicherheit* die Zentralverriegelung, jede offene Tür und jedes offene Fenster und jede Meldung des Autos (höchstens vier Zeilen); *Werkstatt* die ersten sechs Aufgaben deines Plans, nah an ihrer Grenze oder nicht; *Termine* bis zu sechs Termine; *Alles Fällige* acht Zeilen. Eine Zeile *+ n weitere* sagt, was noch fehlt.

**Die Liste *Los geht's*** steht auf dem Dashboard eines Autos, bei dem noch etwas zu tun ist. Eine Zeile verschwindet für immer, sobald du sie zum ersten Mal öffnest – du musst nichts speichern oder fertig machen – oder sobald ihr Schritt erledigt ist, je nachdem, was zuerst kommt:

- *Kilometerstand eintragen* verschwindet, sobald ein Stand bekannt ist.
- *Fahrzeugpass scannen oder vervollständigen* verschwindet, sobald die Fahrgestellnummer, die Erstzulassung oder HSN / TSN im Fahrzeugpass stehen. Wo das Scannen auf deinem Server nicht installiert ist, heißt die Zeile nur *Fahrzeugpass vervollständigen*.
- *Erste Tankung eintragen* (bei einem Auto, das geladen wird: *Erste Ladung eintragen*) und *Service-Eintrag anlegen* gibt es nur, solange die Seite eingeschaltet ist. Jede verschwindet mit dem ersten Eintrag.
- *Termin anlegen – zum Beispiel TÜV / HU* gibt es nur, solange die Seite *Termine* eingeschaltet ist. Die Zeile verschwindet mit dem ersten Termin – von dieser Seite kommen die Erinnerungen.
- *Auto verbinden – Plugin installieren* verschwindet, sobald ein Plugin installiert ist oder Live-Werte ankommen – und wenn du das Fahrtenbuch von Hand führst (eine Tankung oder ein Service-Eintrag ist da).
- *Eigenes Plugin entwickeln – auch mit KI-Hilfe* öffnet die Seite für Plugin-Autoren in einem neuen Fenster. *Benutzerhandbuch lesen* öffnet dieses Handbuch. Beide stehen unter den offenen Zeilen und gehen mit ihnen; jede verschwindet auch, sobald du sie öffnest.

Ist jeder Schritt geöffnet oder erledigt, ist die ganze Liste weg – die beiden Zeilen zum Lernen gehen mit. Es gibt nichts auszuschalten und nichts zu speichern.

**Ein Auto mit zwei Energien:** Die erste Energie ist die große Zahl, mit ihrer Reichweite. Die zweite Energie steht als Balken darunter: der Akku eines Plug-in-Hybrids (mit *der Reichweite allein mit dem Akku*, wenn das Auto sie meldet) oder der Benzintank eines Range Extenders – dessen Akku ist die große Zahl.

## Schnell eintragen: Kilometerstand und Tanken

Die zwei Dinge, die du am häufigsten einträgst, brauchen **kein Plugin und keine lange Tipperei**. Beides geht bei einem Auto, das mit nichts verbunden ist.

Sollen die Werte von selbst ankommen? [Auto anbinden](connect.de.md) erklärt die vier Wege Schritt für Schritt, auch für Einsteiger.

### Kilometerstand in fünf Sekunden

1. Öffne das Dashboard deines Autos und tippe auf den Kilometerstand. Er dreht sich zu einem Eingabefeld um. (Ein Link auf `…/v/<Auto>#odometer` öffnet es sofort – die Liste *Los geht's* eines neuen Autos nutzt ihn.)
2. Tippe die Zahl und drücke auf den Pfeil. **Oder** tippe auf den Kamera-Knopf: Mach ein Foto vom Kilometerstand - gerade und nah, die ganze Zahl lesbar - oder wähle ein Foto vom Handy.
3. Der Server liest das Foto und trägt die Zahl ein. Er sagt *Aus dem Foto gelesen - bitte prüfe die Zahl, bevor du speicherst*.
4. Sieh dir die Zahl an und drücke auf den Pfeil. Vorher wird nichts gespeichert.

Die Zahl wird mit dem letzten Stand verglichen. Eine Warnung erscheint, wenn sie niedriger oder weit höher ist.

- Das Foto wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und nie gespeichert.
- Dieselbe Kamera sitzt im Feld *Kilometerstand* des Formulars, das ein Auto anlegt (und in Schritt 3 der Einführung). Das Foto füllt das Feld, das markiert bleibt, bis du darüber tippst.
- Ein neues Auto hat noch keinen letzten Stand, mit dem sich die Zahl vergleichen ließe. Prüfe sie, bevor du auf *Fahrzeug anlegen* drückst.
- Die Zahl darf irgendwo im Foto stehen, mit oder ohne *km* oder *mi* daneben. Ein Foto nur vom kleinen Display geht ebenso.
- **Meilen und Kilometer:** Es gilt deine Einstellung **Einheiten** (*Einstellungen → System → Region*). Eine Zahl im Foto wird in dieser Einheit genommen, so wie sie dasteht. Nur wenn das Foto bei dieser Zahl klar die **andere** Einheit zeigt - *mi* oder *miles*, während die App in Kilometern zählt, oder *km*, während sie in Meilen zählt - wird umgerechnet, und die Seite nennt beides, zum Beispiel *Foto: 53.450 mi = 86.019 km*, auch auf den Knöpfen. *km/h*, *mph* und die Zahlen der Anzeigen zählen nicht als Einheit. Es gibt nichts umzuschalten. Wurde die andere Einheit nur einmal gelesen, also nicht sicher genug, bleibt das Feld leer und beides wird angeboten: die Zahl, wie sie dasteht, und die umgerechnete. Eine sehr kleine oder blasse Einheit kann übersehen werden: Sieh dir die Zahl vor dem Speichern an und tippe die richtige, falls sie nicht stimmt.
- Ist das Lesen nicht sicher, welche Zahl der Kilometerstand ist, füllt es das Feld nicht aus. Es fragt *Welche ist es?* und zeigt die wahrscheinlichen Zahlen, die zu deinem letzten Stand passen, als Knöpfe (höchstens vier). Tippe auf die richtige - sie kommt ins Feld - oder tippe die Zahl selbst. Gespeichert wird erst mit dem Pfeil.
- Das Foto vom Tacho zeigt denselben ruhigen Balken wie ein Beleg (*Foto wird vorbereitet*, *Foto wird hochgeladen* mit dem echten Prozentwert, *Die Seite wird gelesen*, *Die Werte werden geprüft*, *Abbrechen*, *Erneut versuchen*, wenn die Verbindung abreißt); ist es fertig, macht der Balken dem Hinweis *Aus dem Foto gelesen - bitte prüfe die Zahl* Platz. Ist das Kombiinstrument hell auf dunklem Glas, beginnt das Lesen gleich mit der passenden Ansicht und nutzt mehrere Prozessorkerne gleichzeitig - meist ist es nach wenigen Sekunden fertig.
- Tipps für das Foto: gerade und nah, die ganze Zahl lesbar, keine Spiegelungen.
- Solange ein Plugin den Kilometerstand meldet, steht das Feld fest. Es gibt nichts zu tippen.

![Der Kilometerstand umgedreht: ein Foto vom Tacho wurde gelesen](screenshots/de/odometer-photo.png)

### Tanken in drei Taps

1. Öffne *Tanken* und tippe auf den Plus-Knopf. (Oder nutze *Los geht's → Erste Tankung eintragen*. Der Link `…/fuel#fuel-add` öffnet das Formular.)
2. Tippe auf *Scannen* (die Kamera öffnet sich) oder *Datei laden* (ein Foto aus der Mediathek oder ein PDF-Beleg aus einer Tank-App oder E-Mail). Das Formular füllt sich: **Datum, Tankstelle, Sorte, Menge, Preis je Einheit, Betrag** und – wenn die Tankstelle ihn aufgedruckt hat (*KM-Stand*) – der **Kilometerstand**. Die ausgefüllten Felder sind markiert.
3. Sieh dir die markierten Felder an und speichere. Menge × Preis = Betrag wird auf den Cent geprüft: Eine falsch gelesene Ziffer wird gefunden, ein fehlender Wert berechnet – und das Formular sagt es.

- Das Foto wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und nie gespeichert. Das Add-on hat die Texterkennung eingebaut. Bei einer manuellen Installation erscheinen die Knöpfe, wenn Tesseract installiert ist (mit den Sprachdaten für Deutsch und Englisch, und für Polnisch oder Französisch, wenn die App oder das Land polnisch oder französisch ist).
- Das Lesen ist geduldig. Geht der erste Versuch nicht auf, probiert es noch einmal: mit einem anderen Seitenlayout, einer schärferen und größeren Kopie, Schwarzweiß (verblasstes Thermopapier) und dem etwas zurückgedrehten Foto (ein schief gehaltener Beleg). Es behält das Beste.
- Der Kilometerstand eines Belegs wird nur angeboten, wenn er zum letzten Stand des Autos passt.
- Während ein Beleg gelesen wird, zeigt ein ruhiger Balken jeden Schritt: *Foto wird vorbereitet*, *Foto wird hochgeladen* (mit dem echten Prozentwert und wie viel schon gesendet ist, zum Beispiel 1,2 von 2,4 MB), *Seite wird gelesen* mit den Sekunden und *Werte werden geprüft*. Die Felder erscheinen nacheinander, gelb, solange sie nicht geprüft sind, und du kannst sie schon korrigieren – was du getippt hast, wird nicht überschrieben. *Abbrechen* beendet das Warten; reißt die Verbindung ab, sagt der Balken *Upload unterbrochen - bitte erneut versuchen*, und *Erneut versuchen* schickt dasselbe Foto noch einmal. Ein Beleg, der auf der Seite oder auf dem Kopf liegt, wird zuerst richtig gedreht.
- Ein Foto, das länger als 2600 px ist, wird in deinem Browser verkleinert, bevor es gesendet wird (der Server bringt jedes Foto ohnehin auf 2000 px). Ein großes Bild lädt so schnell hoch und wird gleich gelesen.

![Ein Tankbeleg wurde gelesen: das Formular ist ausgefüllt](screenshots/de/fuel-scan.png)

### Tankungen aus einer anderen App holen

Eine CSV-Datei einer anderen App (Fuelio und andere) holst du in vier Schritten herein.

1. Öffne *Tanken*, drücke auf die Pfeile oben rechts (*Export und Import*) und wähle *CSV importieren*.
2. **Datei:** Wähle die CSV-Datei der anderen App (in Fuelio: Menü des Autos → *Export* → *CSV*). Die Datei wird auf deinem Server gelesen. Gespeichert wird noch nichts.
3. **Spalten:** Die Spalten der Datei werden aufgelistet.
    - *Datum* und *Menge* werden gebraucht. *Kilometerstand*, *Gesamtpreis*, *Preis je Einheit*, *Vollgetankt*, *Tankstelle* und *Notizen* sind freiwillig.
    - Für jeden Punkt wählst du die Spalte, die ihn enthält, mit einem Beispielwert neben der Wahl.
    - Car Assistant hat an den Namen geraten (eine Fuelio-Datei ist vollständig eingestellt). Ändere, was nicht stimmt.
    - Darunter sagst du, in was die Datei zählt (Kilometer oder Meilen, Liter oder Gallonen – eine Fuelio-Datei sagt es selbst), in welcher Reihenfolge ihre Daten stehen (wird selbst gefunden) und ob Einträge übersprungen werden, die schon im Tankbuch stehen (an).
4. **Import:** Die Seite sagt, wie viele Tankungen bereit sind, wie viele übersprungen werden und welche Zeilen nicht gelesen werden konnten. Sie zeigt die ersten Zeilen so, wie sie gespeichert werden. *Importieren* schreibt sie. Die letzte Seite sagt, dass es geklappt hat.

- Dieselbe Datei kann zweimal importiert werden. Eine Zeile mit demselben Tag und derselben Menge (oder demselben Kilometerstand) wie ein Eintrag, der schon im Tankbuch steht, wird übersprungen.
- Verschiedene Datumsformate, Dezimalkommas und Tausenderpunkte, Semikolon oder Tabulator zwischen den Spalten und alte Windows-Dateien werden verstanden.
- Eine Datei mit mehreren Tabellen (Fuelio schreibt Fahrzeug, Tankungen und Kosten in eine Datei) wird aus der Tabelle der Tankungen gelesen.
- Alles wird in den Einheiten der App gespeichert (Kilometer, Liter) und in den Einheiten deiner Einstellungen gezeigt.

## Fahrzeugdaten

Die Fahrzeugdaten sind der Pass deines Autos: alles, was du über es weißt, an einer Stelle.

**Was du siehst**

- **Der Kopf** ist das Datenblatt des Autos: Marke, Name, Kennzeichen und *Modell Variante*, je eine Kachel für Energie, Getriebe, Antrieb und Karosserie und, wenn du magst, ein Bild des Autos. Am Anfang gibt es keines; unter *Bearbeiten → Bild* wählst du eines der Fotos des Autos, das gezeichnete Auto oder *Automatisch* (dein Dashboard-Bild, wenn es freigestellt ist, sonst das gezeichnete Auto). Darunter die wichtigsten Zahlen: Leistung, Hubraum (oder Akkugröße), Kilometerstand mit der Strecke pro Jahr und das Baujahr mit dem Alter. Eine Zahl, die du nicht eingetragen hast, fehlt einfach. Die FIN steht auf ihrem eigenen Schild, mit einem Knopf zum Kopieren.
- **Die Daten** in Gruppen. Es wird nur gezeigt, was du eingetragen hast, und jeder Wert nur einmal: Was oben auf einer Kachel steht, hat unten keine Zeile. HSN/TSN und der Farbcode haben einen Knopf zum Kopieren. Die **nächste HU** ist das Datum aus deinen Terminen (ist es vorbei, stehen die Tage Überfälligkeit dabei); ohne Termin ist es eine Schätzung aus der Erstzulassung.
- **Die Notizen.**
- **Die Ausstattung:** die Liste dessen, was dein Auto hat. Sie hat zwölf feste Bereiche (Komfort, Sitze, Bedienelemente, Licht, Linien & Pakete, Interieur, Räder & Reifen, Technik & Sicherheit, Exterieur, Infotainment, Assistenzsysteme, Verglasung & Dach). Du kannst die Bereiche nach oben und unten sortieren, aber nicht ändern.
    - Jedes Merkmal hat einen Status: *Serie*, *Sonderausstattung*, *nachgerüstet* (blauer Haken) oder *nicht verbaut* (rotes Kreuz). Du kannst einen Code dazuschreiben, zum Beispiel eine PR-Nummer.
    - Der Stift ändert ein Merkmal. Dort kannst du es auch in einen anderen Bereich verschieben.

**Daten ändern.** Der Stift öffnet das Formular. Das Formular ist in Kästen geteilt (*Dein Fahrzeug, Identifikation, Technik, Energie, Papiere*) und hat ein **Speichern** im Seitenkopf.

### Die Boxen des Formulars

Ein neues Auto fragt nur nach den **Grundlagen**: dem *Namen* (das einzige Muss), Kennzeichen, Energie und Kilometerstand. Alles Weitere trägst du später ein, in Boxen, die sich aufklappen:

- **Dein Fahrzeug** – Name, Kennzeichen, Baujahr, Marke, Modell und der **Kraftstoff / die Energie**. Hat das Auto zwei, wählst du hier auch die *zweite Energie* (siehe [Autos mit zwei Energien](#autos-mit-zwei-energien)).
- **Identifikation** – Variante, Herstelldatum, **Erstzulassung**, Typ / Bauart, HSN, TSN und die **FIN**.
    - Aus der Erstzulassung schätzt die App die nächste Hauptuntersuchung nach der Regel deines Landes (*Einstellungen → System → Region → Land*): Deutschland die erste nach 3 Jahren, danach alle 2; Polen die erste nach 3 und 5 Jahren, danach jedes Jahr; Großbritannien die erste nach 3 Jahren, danach jedes Jahr; und so weiter. Hat das Land keine Regel, wird kein Datum geraten. Ein Datum, das du selbst einträgst, gilt immer.
    - Trage die FIN selbst ein. Verbindet sich später ein Plugin mit deinem Auto, muss es genau diese FIN melden.
- **Technik** – Motor, Leistung, Hubraum, Motor- und Getriebe-Kennbuchstabe, Antrieb, Getriebe, Sitzplätze, Karosserie, Leergewicht und zulässiges Gesamtgewicht, Anhängelast gebremst und ungebremst, Motoröl-Spezifikation und -Menge, die **Schadstoffklasse** (Euro 1 bis Euro 7), der **CO₂-Wert** (nach beidem wird ein reines Elektroauto nicht gefragt) und die **Umweltplakette** (der Aufkleber an der Windschutzscheibe: grün, gelb, rot oder keine – nicht dasselbe wie die Schadstoffklasse).
- **Energie** – Tankgröße, Akkukapazität, der AC- und der DC-Stecker, die 12-V-Batterie, die *Energie-Ansicht* und die **Warnstufen**.
- **Papiere & Optik** – Farbe, Farbcode, Schlüsselnummern und Notizen.

**Warnstufen.** Der Balken und das Symbol des Tank- oder Akkustands werden gelb, dann rot.

- Leere Felder bedeuten den Standard: **25 % gelb, 10 % rot**.
- Die beiden *Reichweiten*-Werte gelten nur, wenn du sie einträgst. Der schlechtere von beiden zählt.
- Die *Energie-Ansicht* ist *Automatisch* (Elektroautos sagen „Laden“, alles andere „Tanken“ – es ändern sich nur die Wörter) oder deine Wahl.

### Fahrzeugschein scannen

Der Knopf **Scannen** oben im Fahrzeugformular liest die Zulassungsbescheinigung eines deutschen Autos (die *Zulassungsbescheinigung Teil I*, den „Fahrzeugschein“) und trägt ein, was darin steht.

1. Drücke auf **Scannen**. Das Fenster *Fahrzeugschein scannen* öffnet sich.
2. *Scannen* nimmt ein Foto auf (das Handy öffnet die Kamera). *Datei laden* nimmt ein Foto aus der Mediathek oder ein PDF.
3. Ist das Lesen vorbei, sagt das Fenster, was eingetragen wurde.
4. *Schließen* bringt dich zurück ins Formular, zum ersten Feld, das ausgefüllt wurde.
5. Prüfe die markierten Werte und drücke auf **Speichern**. Vorher wird nichts gespeichert.

Die Datei wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und sofort weggeworfen. Name und Anschrift des Halters werden nie gelesen.

![Das Fahrzeugformular nach dem Lesen eines Fahrzeugscheins: die Scan-Karte und die markierten Felder](screenshots/de/registration-scan.png)

- **Was eingetragen wird:** Kennzeichen, Marke, Modell, Typ (Feld D.2), Erstzulassung, HSN, TSN, FIN, Aufbau, Kraftstoff (und eine zweite Energie: Gas oder Strom), Leistung, Hubraum, Sitzplätze, zulässige Gesamtmasse und Farbe.
- **Nur leere Felder.** Was schon eingetragen ist, bleibt. (Der Kraftstoff eines neuen Autos gilt als leer, bis du einen wählst.) Sagt der Fahrzeugschein etwas anderes, nennt die Karte diese Felder (*nicht geändert*). *Werte aus dem Fahrzeugschein übernehmen* übernimmt sie, wenn du es möchtest.
- **Markierte Felder.** Was aus dem Fahrzeugschein kommt, hat den Rahmen in der Akzentfarbe, und die Gruppen mit ausgefüllten Feldern öffnen sich. **Gelb** heißt: Nur eine von mehreren Lesungen hat es gefunden – bitte besonders genau prüfen.
- **Die nächste HU** (Feld X auf der linken Seite) wird als Termin angeboten. Bei eingeschaltetem Schalter kommt beim Speichern ein Termin *Hauptuntersuchung* für diesen Monat dazu – nur wenn das Auto noch keinen offenen HU-Termin hat. Ein Monat, der nur einmal gelesen wurde, wird mit ausgeschaltetem Schalter angeboten.

**Für ein gutes Ergebnis**

- Nimm alle drei Seiten in einem Bild auf: flach, bei gutem Licht, ohne Spiegelungen. Ein Bild, das auf der Seite liegt oder auf dem Kopf steht, dreht die App selbst.
- Das Lesen ist eine Schätzung. Die Tabelle hat Linien, das Papier hat einen Sicherheitsdruck und ein Foto hat ungleichmäßiges Licht. Darum wird jede der drei Seiten gerade gedreht, von Linien und Licht befreit, vergrößert und mehrmals gelesen. Was die Lesungen gemeinsam sagen, zählt.
- Ein Feld kann leer bleiben oder eine Ziffer falsch haben. **Prüfe immer die markierten Werte.**
- Ein Foto, das länger als 2400 px oder größer als etwa 1,5 MB ist, wird in deinem Browser verkleinert, bevor es gesendet wird (das Kleingedruckte bleibt lesbar). Ein PDF und ein kleines Foto gehen unverändert.
- Ein klares Foto wird zweimal gelesen, auf Geräten mit mehreren Kernen gleichzeitig, und ist fertig, sobald beide Lesungen übereinstimmen. Ein schlechtes Foto bekommt mehr Lesungen, aber höchstens etwa 40 Sekunden: Ist die Zeit um, zeigt die App das beste bisherige Ergebnis (Felder aus nur einer Lesung gelb markiert), statt weiter zu warten.
- Ohne die Texterkennung auf dem Server wird die Karte nicht gezeigt.

**Wie schnell, und warum**

- Das Lesen läuft im Hintergrund: Nachdem du das Bild geschickt hast, zeigt ein ruhiger Balken den Schritt (*Foto wird vorbereitet*, *Foto wird hochgeladen* mit dem echten Prozentwert, *Seite wird gelesen* mit den Sekunden, *Werte werden geprüft*; *Abbrechen* beendet das Warten, und eine abgerissene Verbindung bietet *Erneut versuchen* an), und die Felder der ersten Lesung erscheinen nach kurzer Zeit im Formular – gelb, weil sie noch nicht geprüft sind. Du kannst sie korrigieren, während der Rest noch gelesen wird; was du geändert hast, wird nicht überschrieben. Ein fertiger Scan behält zehn Minuten lang nur sein Ergebnis (nie das Bild), und nur du kannst es abfragen.
- Die meiste Zeit braucht die Texterkennung: drei Seiten, jede auf 2 bis 3 Arten gelesen, und ein Ergebnis zählt, wenn die Lesungen übereinstimmen. Eine kleinere erste Lesung wäre schneller, aber Sitzplätze, Farbe und Typ leiden darunter (gemessen: 96,5 % der Felder richtig mit der vollen Größe zuerst, 92,8 % mit einer kleineren), darum bleibt die erste Lesung in voller Größe.
- Ein Bild, das auf der Seite liegt, wird durch eine schnelle Prüfung der Ausrichtung (etwa eine halbe Sekunde) erkannt und nur einmal gelesen, nicht in beiden Richtungen. Ist die Prüfung nicht sicher oder fehlen die Sprachdaten dafür, werden wie bisher beide Richtungen versucht.
- Das Lesen hört spätestens nach 40 Sekunden eigener Arbeit auf, mit dem, was es bis dahin gefunden hat.

Der Fahrzeugschein unten ist **ausgedacht** – jeder Wert ist erfunden, wie im Bild oben. Er zeigt die Art Foto, für die das Lesen gemacht ist (`tools/practice_registration.py` schreibt solche Fahrzeugscheine, siehe [Pflege](maintaining.de.md)):

![Ein ausgedachter Fahrzeugschein, fotografiert](screenshots/de/registration-sample.jpg)

## Einstellungen eines Autos

Diese Karten gehören zu dem Auto, das unter dem Titel steht. Die Karte *Aussehen* enthält Design, Icon sowie Foto und Video des Autos.

### Das Design eines Autos

Das eigene Design des Autos, mit eigenem Farbrad. *Wie das System* folgt dem Design der System-Einstellungen.

### Das Icon eines Autos

Das eigene Icon des Autos. Es erscheint im Menü, im Browser-Tab und auf dem Home-Bildschirm. Ein iPhone behält das Symbol, das eine Web-App beim Hinzufügen hatte: Nach einer Änderung des Icons die Web-App vom Home-Bildschirm entfernen und neu hinzufügen.

### Foto und Video eines Autos

Bis zu **10 Dateien pro Auto**, Fotos und Videos zusammen. Beim elften Hinzufügen fällt die älteste heraus.

Es gibt zwei Bereiche. Jeder hat seine eigene Kachel zum Hinzufügen: Was du dort hinzufügst, ist dort gleich ausgewählt.

- **Für die Startseite** – ein Foto oder ein Video.
    - Ein Video läuft bei jedem Besuch einmal und bleibt dann auf seinem letzten Bild stehen.
    - Dieses Bild wird auf dem Gerät behalten. So ist immer ein Bild da, auch wenn das Handy das Video nicht startet (zum Beispiel im Stromsparmodus).
    - Tippe auf das Bild, um das Video wieder abzuspielen. Lässt es sich nicht abspielen, nennt ein Tipp den Grund.
- **Als Foto des Autos** – ein Foto, für die Autoauswahl und alle Listen.

Tippe auf ein Bild, um es auszuwählen; die Auswahl wird sofort gespeichert. Das Kreuz auf einem Bild löscht es (mit Rückfrage). Während eine Datei gesendet wird, steht in der Kachel *Wird hochgeladen …*.

**Große Bilder werden verkleinert**, bevor sie gespeichert werden.

- Dein Browser macht das schon, während das Bild gesendet wird. So lädt ein großes Bild (ein Freisteller mit 4000 px zum Beispiel) schnell hoch.
- Die längste Seite wird höchstens **1920 px**. (Die App zeigt ein Auto höchstens etwa 500 px breit, auf einem Handy mit sehr scharfem Bildschirm 1500 px.)
- Ein PNG bleibt ein PNG, mit seiner Transparenz (ein Freisteller behält sein Leuchten).
- Ein JPEG oder WebP verliert seine Ortsdaten (GPS, Kamera).
- Ein Bild, das schon klein ist, bleibt genau so, wie es war.

### Ein Auto sichern und verwalten

Dieses Auto sichern, archivieren oder löschen. *Sichern* öffnet ein Fenster, in dem du wählst, was mitkommt, und die Datei herunterlädst. Siehe [Sicherungen](backup.de.md) und [Archivieren und löschen](#archivieren-und-löschen).

## Seiten eines Autos

Jeder Teil unten erklärt eine Seite – und nur diese Seite. Hast du eine Seite ausgeschaltet, kannst du ihren Teil überspringen.

### Fahrten

**Fahrten** listet die Fahrten, die du gefahren bist. Die Seite hat vier Reiter: *Fahrten*, *Auswertung*, *Km-Zähler* und *Kilometerstände*. Du siehst immer einen Reiter.

**Wie eine Fahrt entsteht**

- Ein Plugin liefert Positionen (und, wenn es sie kennt, die Zündung); die Fahrten macht die App selbst daraus.
- Eine Fahrt ist zu Ende, wenn die Zündung ausgeht oder nach etwa zehn Minuten ohne neue Position. Dann erscheint sie in der Liste.
- Positionen, die später ankommen, kommen zu der Fahrt, zu der sie gehören, zum Beispiel nach einem Funkloch - nicht nach ausgeschalteter Zündung und nicht nach einem Neustart der App.
- Ein Hüpfer unter 0,3 km wird weggelassen.
- **Eine Aufzeichnung, die zu spät begann** (das Auto kam zum Beispiel aus einer Tiefgarage ohne Empfang): Wurde das Auto zuletzt deutlich woanders gesehen (0,5 bis 20 km entfernt), ist die Fahrt mit *Früher los?* markiert und nennt eine geschätzte Startzeit. *Übernehmen* übernimmt nur diese Zeit (Ort und Strecke bleiben), *Verwerfen* nimmt den Vorschlag weg. Ohne dein Antippen ändert sich nichts.

**Der Reiter Fahrten**

- Die Fahrten stehen nach Monaten.
- Oben zeigt eine schlanke Leiste die letzten 30 Tage: *30 Tage · 14 Fahrten · 300 km · 10:30 h*.
- Die **Lupe** oben rechts öffnet die Suche. Solange eine Suche läuft, bleibt ihr Feld stehen und die Lupe leuchtet. Sie sucht in den Adressen, deinen eigenen Ortsnamen, den Straßen, den Notizen, dem Fahrer und dem Datum, so wie es angezeigt wird.
- Tippe auf eine Fahrt, um ihre Karte zu öffnen:
    - Strecke, Dauer, Durchschnitts- und Spitzentempo
    - Verbrauch (eine Schätzung aus dem Durchschnitt des Autos; ein Auto mit zwei Energien zeigt beide, in Litern und in kWh je 100 km)
    - die Route auf einer Karte in voller Breite, nach Tempo eingefärbt: blau = langsam, grün und gelb dazwischen, rot ab 130 km/h. Start und Ziel sind markiert.
    - dein Fahrstil (er braucht aufgezeichnete Positionen)
- Eine Fahrt, die du von Hand eingetragen hast, zeigt Dauer und Durchschnittstempo aus den Zeiten, die du angegeben hast.
- Start- und Endzeit kannst du beim Anlegen und beim Bearbeiten einer Fahrt setzen, auch bei einer aufgezeichneten. Eine Zeit oder ein Datum, das du selbst gesetzt hast, bleibt, auch wenn später noch Positionen ankommen.
- Start und Ende haben je **Datum und Uhrzeit**. Das Enddatum füllt sich selbst und wandert mit dem Startdatum mit, bis du es selbst einträgst; liegt das Ende vor dem Start, gilt es als nächster Tag. Eine Fahrt kann bis zu 30 Tage dauern. Weder Start noch Ende dürfen in der Zukunft liegen (5 Minuten Spielraum für abweichende Uhren).
- Jede Fahrt in der Liste hat oben rechts einen **Stift**: Er öffnet die Seite der Fahrt. Dort steht in der Karte *Fahrt bearbeiten* alles zusammen – Datum und Uhrzeit, Kategorie, Orte, Kilometerstände, Fahrer, Notizen – mit *Löschen* und *Speichern*; direkt darunter die Ortsnamen. Die Liste ist nach Datum und Startzeit sortiert.
- **Kategorie und Fahrer.** Beide werden aus einer Liste gewählt; der Stift im Feld öffnet sie: neuen Eintrag anlegen, einen umbenennen oder löschen. Die Kategorien beginnen mit *Privat*, *Geschäftlich* und *Arbeitsweg*; sie folgen der Sprache der App, bis du eine umbenennst. Umbenennen ändert den Namen überall, auch an den Fahrten, die ihn tragen. Löschen nimmt den Eintrag nur aus der Liste: Jede Fahrt behält ihn, er wird weiter angezeigt, exportiert und gezählt, und neu eingetragen ist er wieder da. Die letzte Kategorie lässt sich nicht löschen. Umbenennen auf einen Namen, den noch Fahrten aus einer gelöschten Kategorie tragen, geht nicht; dafür diesen Namen neu eintragen. Eine neue Fahrt – aufgezeichnet, importiert oder eingetragen – bekommt die Standard-Kategorie ihres Autos, ohne eine solche *Privat*; steht *Privat* nicht mehr in der Liste, bekommt sie die erste Kategorie, die es noch gibt. Ein CSV-Import erkennt eigene Kategorien an ihrem genauen Namen. Die Listen gelten für alle Autos. Meldet das Auto, wer fährt (Kanal *Fahrer*, zum Beispiel ein Helfer in Home Assistant), bekommt eine aufgezeichnete Fahrt diesen Namen; ein selbst gesetzter Fahrer bleibt. Ein geleerter Helfer, *None* oder `-` heißt: niemand ist genannt. Unter *Auswertung* zählt *Strecke je Fahrer* die Fahrten je Fahrer zusammen, sobald eine Fahrt des Autos einen Fahrer hat. Die *Notizen* einer Fahrt sind freier Text. Jedes Benutzerkonto der App steht in der Fahrerliste und bleibt dort (umbenennen geht, entfernen nicht), und bei einer von Hand eingetragenen Fahrt ist schon ausgewählt, wer angemeldet ist (ein *Standard-Fahrer* des Autos geht vor, siehe unten) – das Konto hier oder, im Home-Assistant-Menü, der dort angemeldete Benutzer. Benennst du einen Namen in der Liste um oder löschst ihn, gilt das auch für die Vorauswahl (Benutzer der App lassen sich nicht löschen). Sobald Fahrten einen Fahrer tragen, bietet die **Lupe** im Fahrtenbuch und in seiner Auswertung auch ein Feld *Fahrer*: Fahrten und Auswertung zeigen dann nur diesen Fahrer, bis du das X neben dem Namen drückst. Solange gefiltert ist, sind das Fenster *Kurzstrecken* (es zählt immer das ganze Auto) und der Balken einer laufenden Aufzeichnung (sie hat noch keinen Fahrer) ausgeblendet.
- **Standard-Fahrer und Standard-Kategorie.** Fährt meistens dieselbe Person dieses Auto, oder meistens aus demselben Grund? Öffne die Liste (der Stift im Feld *Fahrer* oder *Kategorie*) und tippe auf den **Stern** neben einem Eintrag: Der Stern ist dann ausgefüllt. Es gibt je Auto einen Fahrer und eine Kategorie; nochmal auf den Stern tippen nimmt ihn zurück. Ab dann bekommt eine neue Fahrt dieses Autos diese Werte: eine aufgezeichnete (ein vom Auto gemeldeter Fahrer geht vor), eine von Hand eingetragene (schon ausgewählt, änderbar), eine über MCP angelegte, die nichts nennt, und eine aus einer GPX-Datei. Eine CSV-Zeile ohne Kategorie bekommt die Standard-Kategorie; eine Zeile ohne Fahrer bleibt ohne. Hat das Auto Fahrten, die etwas anderes sagen, fragt die App einen Administrator einmal (alle anderen setzen den Standard nur für neue Fahrten): **Ja, alle** trägt die Wahl in jede schon vorhandene Fahrt des Autos ein, Fahrt für Fahrt, sodass sie auf der Seite der Fahrt, in der Liste, in der Auswertung, bei Suche und Filter und in den Exporten steht. Was vorher an der Fahrt stand, wird überschrieben - bei der Kategorie also auch private und geschäftliche Fahrten - und das lässt sich nicht rückgängig machen, im Zweifel also vorher eine Sicherung machen. **Nur neue** lässt die Fahrten, wie sie sind; **Abbrechen** ändert nichts. Eine Fahrt, die gerade noch aufgezeichnet wird, ist noch keine Fahrt und bekommt den Standard, wenn sie angelegt wird. Wird ein Eintrag umbenannt, gilt das auch für den Standard; wird er aus der Liste gelöscht, endet er.
- **Was nicht stimmen kann, steht schon beim Tippen da**, und *Speichern* bleibt grau, bis es passt: Start oder Ende in der Zukunft, ein Ende vor dem Start, mehr als 30 Tage, ein Endstand unter dem Startstand. Was nur unwahrscheinlich ist, bekommt einen Hinweis und lässt sich speichern: länger als ein Tag, im Schnitt über 250 km/h, eine andere Fahrt zur selben Zeit.
- *Quelle* sagt, woher die Fahrt kommt: *Manuell*, *Von <Plugin-Name> aus der Position des Autos aufgezeichnet*, *GPX-Import* oder *CSV-Import*.

**Fahrten hereinholen und herausgeben**

- Der Knopf *Export / Import* oben auf der Seite öffnet beides: Fahrten als Datei speichern und eine GPX- oder CSV-Datei einlesen.
- *Export* schreibt eine PDF- oder CSV-Datei.
- *GPX-Import* liest eine GPX-Datei. Eine Datei ist eine Fahrt.
- *CSV-Import* holt die Fahrten einer Fahrtenbuch-App, einer Tabelle oder eines Exports dieser App herein. Es geht in drei Schritten:
    1. **Datei:** Wähle die Datei. Es wird noch nichts geschrieben.
    2. **Spalten:** Car Assistant rät, welche Spalte das Datum, das Enddatum (falls die Datei eines hat), die Zeiten, die Orte, die Kilometerstände, die Strecke, die Kategorie, die Notizen und der Fahrer ist. Ändere, was nicht stimmt. Gebraucht werden ein Datum und eine Strecke – oder der Kilometerstand bei Start und Ende.
    3. **Importieren:** Die Seite zeigt, was bereit ist, was übersprungen wird (es steht schon im Fahrtenbuch) und welche Zeilen nicht gelesen werden konnten. Vor dem Druck auf *Importieren* wird nichts geschrieben.
- Dieselbe Datei zweimal fügt nichts hinzu.

**Der Reiter Km-Zähler**

- Ein Km-Zähler zählt die Kilometer von einem Startstand bis zum heutigen Kilometerstand – oder bis zu einem Endstand, den du einträgst.
- Nutze ihn für alles, was eigene Kilometer hat: das Leasing- oder Versicherungsjahr, das Steuerjahr, dienstliche Nutzung ab einem Datum, eine Urlaubsfahrt.
- Das Plus oben rechts legt einen neuen Zähler an, ab heute und ab dem heutigen Kilometerstand.

**Der Reiter Auswertung**

- Die kleinen Reiter oben darin wählen den Zeitraum.
- Er zeigt Anzahl und Länge deiner Fahrten und ihren Anteil nach Art.
- Er zeigt ein Balkendiagramm der Fahrtlängen und eine Heatmap aus Wochentag und Tageszeit.
- Er zeigt deinen **Fahrstil**: eine Note von 0 bis 100 und einen Namen (*Samtfuß*, *Cruiser*, *Souverän*, *Flitzer*, *Sportfahrer*, *Kurvenjäger* oder *Vollgas-Held*), zusammengesetzt aus fünf Teilen (Gas, Bremse, Kurven, Fluss und Tempo), jeder mit Balken, einem Tipp für den schwächsten und dem Trend gegenüber den 30 Tagen davor. Er braucht aufgezeichnete Fahrten mit Zeiten: bis es 3 Fahrten und 15 km sind, sagt er, was fehlt, statt zu raten. Derselbe Ring ist die Kachel *Fahrstil* auf Home. In den Einstellungen der Kachel (*Dashboard anpassen*, dann ihr Stift) wählst du, wessen Fahrten sie bewertet: *Alle Fahrer* (Standard), *Ich* (wer angemeldet ist) oder einen Fahrer. Die Kachel nennt dann die Person, und ein Tipp darauf öffnet die Auswertung, schon auf sie gefiltert. Sind es zu wenige Fahrten dieser Person, sagt sie das.
- Bei einem **Diesel** zeigt sie außerdem die **Kurzstrecken** in einem eigenen Fenster: wie viele der Fahrten der letzten 30 Tage kurz waren (unter 10 km oder unter 15 Minuten), wie viele kurze hintereinander kamen und wann die letzte lange Fahrt war (mindestens 25 Minuten mit gleichmäßigem Tempo). Oben steht in Worten, wie es steht – *Gut gemischt*, *Frisch warmgefahren* (viele kurze Fahrten, aber eine lange in den letzten 7 Tagen), *Bald länger fahren*, *Zeit für eine lange Fahrt* – darunter der Anteil kurzer Fahrten als Balken; wie gezählt wird, ist unten zugeklappt. Ein Dieselmotor, der nur kurze Strecken fährt, wird nie ganz warm – der Block sagt das als Hinweis, nie als Diagnose, und gibt einen Tipp. Er braucht mindestens 5 Fahrten im Zeitraum. Dieselbe Zahl ist die Kachel *Kurzstrecken* auf Home (nur bei einem Diesel), und unter *Einstellungen → Benutzer → Benachrichtigungen* kannst du eine Nachricht pro Woche wählen (*Fast nur Kurzstrecken*) – sie kommt nur im roten Zustand.
- Außerdem zeigt er starke Bremsungen je 100 km, das Durchschnittstempo in Bewegung, den Standanteil und die Spitze.

**Der Reiter Kilometerstände**

- Jeder Kilometerstand des Autos, Monat für Monat. Siehe [Kilometerstand](#kilometerstand).

**Eigene Ortsnamen (Ortsalias).** Öffne eine Fahrt mit aufgezeichneter Strecke und benenne Start oder Ziel, zum Beispiel *Zuhause*. Jede Fahrt, die im Umkreis (25 m, oder 50 / 100 / 200 m) beginnt oder endet, zeigt den Namen, auch ältere; Exporte zeigen den Namen mit der Adresse. Löschst du den Namen, steht wieder die Adresse da. Fahrten ohne aufgezeichnete Punkte (von Hand eingetragen) lassen sich nicht benennen. Im Formular einer Fahrt führt der Knopf *Ortsnamen verwalten* zur Liste aller Namen.

### Sicherheit

**Sicherheit** zeigt, was dein Auto gerade über sich selbst meldet. Es zeigt nur, was dein Auto gemeldet hat. Nichts wird geraten.

Meldet das Auto etwas **und** hat ein Plugin es gescannt (oder kann es), hat die Seite zwei Tabs: **Übersicht** (das Auto mit allem, was es meldet, rundherum, und der Diagnose-Scan - auf einem breiten Bildschirm nebeneinander, sonst untereinander; ein Tipp auf den Scan führt zu seinem Tab) und **Diagnose** (der Scan seiner Steuergeräte). Ein Auto, das nur eines von beiden hat, zeigt die Seite ohne Tabs. Die Kachel *Sicherheit* auf Home zählt auch die Fehlercodes des neuesten Scans (jünger als 30 Tage), und der Punkt am Tab *Sicherheit* leuchtet für sie. Der Tab *Diagnose* ist der Scan der Steuergeräte deines Autos; die Karte *Diagnose* unter *Einstellungen → System* ist etwas anderes, ein Bericht über die App selbst ([Diagnose](diagnosis.de.md)).

**Eine Live-Verbindung zum Stecker.** Kann ein Plugin des Autos mit dem Diagnosestecker sprechen, während du zusiehst, ist *Diagnose* eine eigene Seite. Zuerst **Verbinden** - meldet dein Plugin das, ist der Knopf grau, solange das OBD-Gerät nicht erreichbar oder die Zündung aus ist, und sagt, was fehlt; dann liest **Schnell** (nur was das Gateway meldet) oder **Intensiv** (jedes Steuergerät), **Alles löschen** löscht nach einer Rückfrage, und jedes Steuergerät hat sein eigenes *Auslesen* und *Löschen*. Das **ELM Terminal** ist da, solange du verbunden bist, und zeigt, was hin und her geht; tippe `help` für die Befehle, die du dort eingeben kannst. Am Handy füllt es mit einem Tippen hinein oder dem Knopf oben darin den Bildschirm; der Knopf oder ein Tippen daneben schließt es wieder. Etwas, das schreibt, lässt sich nicht eintippen, und von einer Verbindung wird nichts gespeichert. Tust du 5 Minuten nichts, wird die Verbindung geschlossen (nie während etwas läuft); 5 Minuten nach ihrem Ende sind ihre Meldungen und Zeilen weg. Während eine Suche wartet, sagt die Kachel warum, wenn das Plugin einen Grund nennt. Auch eine Suche, die ohne Ergebnis endet, steht hier. *Erneut senden* erscheint bei einer Vollsuche, auf die nichts zurückkam.

- **Das Auto von oben.** Rundherum steht für jede Angabe des Autos ein kleines Feld: Verriegelung, Alarmanlage, Türen, Fenster, Zündung, Feststellbremse und Meldungen. Was es nicht meldet, hat kein Feld.
    - Eine offene Tür oder ein offenes Fenster ist rot und aufgeschwungen. Der Rest bleibt ruhig.
    - Die Überschrift nennt, was offen ist (*Fenster vorne links offen*, oder *3 offen* mit einem Chip je Teil) oder sagt *Alles zu*.
    - *Zentralverriegelung* sagt *Verriegelt* oder *Entriegelt*.
    - *Stand vor 5 Minuten* ist die Zeit, zu der das **Auto** es gemeldet hat – nicht die, zu der du die Seite öffnest. Ein parkendes, schlafendes Auto behält seinen letzten Zustand. Das Alter sagt dir, wie frisch er ist.
    - Diese Kachel ist da, sobald das Auto eine Tür, ein Fenster oder die Verriegelung gemeldet hat. Das Auto von oben steht auch vorher schon auf der Seite, in Grau.
    - **Zündung**, wenn das Auto sie meldet: Solange sie an ist, leuchten die Scheinwerfer der Zeichnung.
    - **Alarmanlage** (Kanal `alarm_state`): ein weiches Licht um das Auto, in seiner Form – grün und sehr langsam atmend, solange sie scharf ist, rot und blinkend, sobald sie ausgelöst hat (verlangt dein Gerät weniger Bewegung, steht alles); die Überschrift sagt dann *Alarm*, auch auf einer schon offenen Seite. Darunter stehen *Gesichert* (scharf), *Ungesichert* (unscharf) oder *Alarm aus*. Unter *Alarm* steht, seit wann: *Seit heute, 14:32 Uhr* (auch im Feld *Sicherheit* auf dem Dashboard und in der Meldung). Es ist die Zeit, zu der der Alarm gemeldet wurde.
    - **Handbremse**: Die Hinterräder sind grün, solange sie angezogen ist, und rot, wenn sie offen ist und die Zündung aus.
- **Fahrzeugmeldungen.** Was das Auto selbst als beachtenswert meldet. Sie stehen unter dem Auto.
    - Ein Fehlercode wie *P0420* steht als Karte da.
    - Die Karte zeigt den Status, den auch ein Diagnosegerät nennt: *Dauerhaft* (jetzt da und nie weg gewesen), *Sporadisch* (kommt und geht) oder *Ausstehend*.
    - Sie zeigt auch, seit wann die Meldung da ist, wie oft sie kam und bei welchem Kilometerstand. Den Verlauf schreibt die App selbst mit.
    - Ein **Service** oder ein **Ölwechsel**, der in 30 Tagen oder 1000 km fällig wird oder schon überfällig ist, steht hier ebenfalls.
    - Eine Meldung, die weggeht, bleibt eine Weile unter *Gespeicherte Meldungen* (die neuesten zehn).
    - *Keine Meldungen* steht nur da, wenn das Auto überhaupt etwas meldet. Ein Auto, das nichts sagt, wird nicht für gesund erklärt.
- **Scans des Autos** (Tab *Diagnose*). Ein Plugin, das die Steuergeräte lesen kann (ein Stecker in der Diagnosebuchse), schickt einen ganzen Scan; die App behält die neuesten. **Eine Diagnose beginnst du:** Der Tab zeigt, worum du gebeten hast, und gibt nie einen alten Scan als Zustand des Autos jetzt aus.
    - Ganz oben stehen die Schritte, offen: *1 Zündung einschalten, 2 Diagnose beginnen, 3 Ergebnis ansehen* (und, wenn das Plugin löschen kann, *4 Nach der Reparatur: löschen und neu prüfen*). Darunter eine Kachel mit dem Knopf **Diagnose beginnen**. Bei ausgeschalteter Zündung wartet der Knopf und sagt warum.
    - Du drückst ihn - derselbe Knopf, ob er *Diagnose beginnen* oder *Diagnose wiederholen* heißt - und der Tab zeigt einen Ring, der sich dreht, bis das Auto geantwortet hat (höchstens zehn Minuten - kommt nichts, sagt er es und bietet den Knopf wieder an). Ein Plugin, das seinen Fortschritt meldet, ergänzt das: erst eine **Uhr** im Ring, *Warte auf das Auto* - der Befehl erreicht das Auto bei seinem nächsten Kontakt, die Uhr zählt bis dahin herunter -, dann *Diagnose läuft* mit dem, was das Plugin gerade tut (*Lese Fehlercodes · 3/11*), und darunter die Steuergeräte, die es bisher gefunden hat, wie sie auftauchen. Sagt das Plugin, dass die Diagnose nichts mehr bringt (kein Kontakt, abgelehnt, unterbrochen, abgebrochen), wartet der Tab sofort nicht mehr und sagt warum. Die Schritte sind weg, solange sie läuft, und bleiben weg, sobald das Ergebnis da ist: Den Weg kennst du jetzt.
    - Das Ergebnis: Eine Kachel sagt *2 Fehlercodes* oder *Nichts gefunden*, mit einem Chip für das, was *neu* ist gegenüber dem Scan davor, und dem Knopf *Diagnose wiederholen*. In der Kachel stehen als Kästchen die **Werte dieses Moments** (Batteriespannung, Drehzahl ...), wenn das Plugin sie schickte.
    - Dann EINE Karte, *Steuergeräte*: Jedes Steuergerät, das geantwortet hat, hat ein Fenster für sich (der Haken mit dem Ausrufezeichen oben rechts zeigt nur die mit Fehlern), die mit Fehlercodes zuerst. Das Band nennt das Gerät und seine ID; wo das Plugin Teilenummer oder Software von ihm gelesen hat, stehen sie direkt darunter. Ein Tippen auf das Band klappt das ganze Gerät zu. Jeder Code ist ein Fenster für sich - sein Code, sein Titel und sein Zustand auf einen Blick; ein Tippen öffnet die Werte im Moment des Fehlers und in Worten, was er bedeutet. Ein Gerät ohne Fehler sagt es mit einem grünen Haken.
    - Was ein Gerät nur **in seinem Speicher behält** (gerade kein Fehler), steht in seiner Liste unter den aktiven Fehlern, ruhiger und mit *Nur gespeichert* gekennzeichnet, damit die Zahl der Codes und das Sichtbare zusammenpassen. Es löst keinen Alarm aus: keine Nachricht, kein Punkt am Tab.
    - Die App erklärt die gängigen Codes selbst, auf Englisch oder Deutsch und ganz ohne Netz: ein Titel auf dem Fenster des Codes und, wenn du es öffnest, was er bedeutet, was man wissen sollte (leuchtet die Warnlampe, zählt er für die Abgasuntersuchung), mögliche Ursachen (die wahrscheinlichsten zuerst), Symptome und wie schwer eine Reparatur ist. Ein Code des Herstellers zeigt nur seinen Code und den Bereich und sagt, dass er keine Beschreibung hat - es wird nichts geraten. Was das Plugin in Worten sagt, bleibt als *Zusatz* stehen. Die Erklärungen sind ein Hinweis, keine Reparaturanleitung: Ein Fehlercode beschreibt ein Symptom, keinen sicheren Fehler.
    - Jeder Code hat oben rechts zwei Symbole. **Erledigt**: du hast dich darum gekümmert – er verlässt die Liste und wartet im Archiv (*Erledigt / Ausgeblendet*) seines Steuergeräts. **Dauerhaft ausblenden**: dieser Code dieses Steuergeräts zählt nie mehr; er steht im Archiv, **Wieder einblenden** holt ihn zurück. Im Auto wird nichts gelöscht, die Plugin API liefert weiter alle Codes.
    - Der Streifen **Erledigt / Ausgeblendet** am Fuß eines Steuergeräts (zu) ist sein Archiv, **eine Zeile je Fehler**, der gerade nicht da ist – mit dem, was zuletzt mit ihm war: du hast ihn als erledigt markiert, er wurde im Auto gelöscht, eine spätere Suche hatte ihn nicht mehr, oder du hast ihn ausgeblendet. Es ist kein Verlauf: **Liest eine Suche so einen Fehler wieder, kommt er von selbst in die Liste seines Steuergeräts zurück**, mit dem Hinweis *Wieder da*, und verlässt das Archiv (ein ausgeblendeter bleibt ausgeblendet). Jede Zeile lässt sich löschen; eine ausgeblendete zu löschen lässt den Code wieder zählen, eine erledigte zu löschen lässt ihn erledigt, bis er wieder gelesen wird.
    - Ein Code, der seit dem Scan davor **neu** ist, wird einmal mit einer Nachricht gemeldet, wenn du in deinen Benachrichtigungen *Meldungen des Autos* eingeschaltet hast.
    - Kann das Plugin einen Fehlerspeicher löschen, hat jedes Steuergerät mit Fehlercodes im Ergebnis die Zeile *2 Fehlercodes im Speicher* mit dem Knopf *Fehlerspeicher löschen* - auch eines, das nichts als *Nur gespeichert*-Einträge hat; ein Alarm ist das trotzdem nicht. Ein Warnfenster fragt zuerst: das Gerät, seine Codes und was geschieht (die Codes und ihre Standbilder werden gelöscht, ein Fehler, der noch da ist, kommt wieder, die Bereitschaftstests der Abgasuntersuchung beginnen von vorn, es lässt sich nicht rückgängig machen) - und sein Knopf *Ja, wirklich löschen* geht erst nach drei Sekunden. Es geht nur bei eingeschalteter Zündung und hinterlässt eine Zeile im Protokoll des Plugins. Lösche nur im Stand: Die Frage sagt es, die App selbst prüft es nicht. Danach wartet der Tab auf den nächsten Scan, um zu zeigen, was übrig ist. Bis das Gerät neu gelesen ist, sagt es *Gelöscht, noch nicht neu gelesen*, die Kachel auch; was die nächste Lesung nicht mehr findet, steht als *Erledigt - gelöscht* da.
- Eine Liste ohne Eintrag ist eine ruhige Kachel mit grünem Ring.

**Nichts da?** Die Seite zeigt nur, was dein Auto meldet. Meldet nichts die Türen, die Fenster, die Verriegelung oder Meldungen, fehlt dieser Teil. Das liegt nicht am Auto. [Auto anbinden](connect.de.md) erklärt, wie die Daten ankommen.

### Panne und Unfall

**Panne und Unfall** ist für den Moment, in dem etwas schiefgeht. Es ist eine **Integration, die du selbst hinzufügst**: Sie wird unter *Integrationen → Hinzufügen* angeboten (sie braucht Car Assistant 0.7.22 oder neuer, die Seite sagt es) und ist nicht installiert, bis du *Erlauben* drückst. Danach ist sie ein Eintrag unter *Weiteres* mit vier Reitern – *Notfallkarte*, *Checkliste*, *Kontakte* und *Protokolle* – und wird wie jede Integration aktualisiert.

**Der Reiter Notfallkarte**

- Die **Notfallkarte** enthält alles, was jemand braucht, wenn das Auto steht oder einen Unfall hatte: Kennzeichen, Fahrgestellnummer, Energieart, Reifen, die Personen zum Anrufen und die Notrufnummern deines Landes.
- Nichts wird doppelt getippt. Das Auto kommt aus den Fahrzeugdaten, die Personen aus *Kontakte*, die Versicherungsnummer aus den Fixkosten.
- Die Kachel oben sagt, was noch fehlt. Kennzeichen, Fahrgestellnummer, **eine Person zum Benachrichtigen** und **die Versicherung mit Telefonnummer** sind Pflicht; der Pannendienst wird empfohlen. Eine Karte mit Lücken ist schlechter als keine, darum erscheinen die Downloads erst, wenn das Nötige drin ist.
- **Bild laden** gibt ein Bild für den Sperrbildschirm oder deine Fotos. **PDF laden** gibt eine Seite fürs Handschuhfach. Beides entsteht auf deinem Server; nichts wird irgendwohin gesendet.
- Jede Telefonnummer auf der Seite ist eine Schaltfläche, die anruft.
- *Region und Notizen* (die Schaltfläche oben, die Einstellungen der Integration) enthält die Region (sie bestimmt die Notrufnummern und die Checklisten), einen freiwilligen **medizinischen Hinweis** (Blutgruppe, Allergien, Medikamente) und eine freie Notiz. Der medizinische Hinweis steht nur auf der Karte, die du weitergibst, und nur wenn du einen schreibst.

**Der Reiter Checkliste**

- *Was jetzt zu tun ist*: nach einem Unfall, bei einer Panne, bei einem Brand und, bei einem Elektroauto, mit der Hochvolt-Batterie. Immer eine Liste, große Schritte zum Abhaken. Ein Haken gilt nur für den Moment; nichts wird gespeichert.
- Die Nummern deiner Region stehen am Ende jeder Liste, und eine Schaltfläche öffnet das Protokoll dessen, was passiert ist.
- Das sind allgemeine Hinweise, keine Rechtsberatung. Die Regeln unterscheiden sich je nach Land; im Zweifel gilt, was Polizei und Rettungsdienst sagen.

**Der Reiter Kontakte**

- Wen du anrufst: Pannendienst, Versicherung, Werkstatt und eine Person, die Bescheid bekommt. Die Personen stehen auf der Karte zuerst.

**Der Reiter Protokolle**

- Ein Protokoll je Unfall, Panne, Schaden oder Diebstahl: Datum und Ort, was passiert ist in deinen Worten, der Unfallgegner mit Kennzeichen und Versicherung, Zeugen, Aktenzeichen der Polizei und Schadennummer. Der Stand geht von *Offen* über *Gemeldet* zu *Erledigt*.

**Regionen sind Daten des Pakets.** Es gibt vier: *International*, *Europa*, *Deutschland* und *Polen* (Deutschland und Polen bauen auf Europa auf, Europa auf International; was eine Region nennt, ersetzt, worauf sie aufbaut), in so vielen Sprachen, wie der Autor geschrieben hat, Englisch als Rückfall. Ein neues Land kommt mit einem Update des Pakets. Siehe [Regionen für die Notfallkarte](emergency.de.md), um deines hinzuzufügen. Die Einträge von *Kontakte* und *Protokolle* gehören, wie die jeder Integration, zur Fahrzeug-Sicherung und können von einem Plugin desselben Autos gelesen werden ([Integrationen](integrations.de.md)).

### Karte

Die **Karte** ist eine große Karte. Sie zeigt dein Auto und – wenn du es erlaubst – deinen eigenen Standort.

- **Das Auto** ist an seiner letzten Position eingezeichnet. Es bewegt sich, solange die Seite offen ist.
- **Dein Standort** wird erst eingezeichnet, nachdem du den Knopf drückst und es im Browser erlaubst. Er bleibt in deinem Browser und wird nie an den Server gesendet. (Er braucht https.)
- **Suche:** Schon beim Tippen werden deine eigenen Ortsnamen, Orte aus deinen Fahrten und Städte vorgeschlagen (ohne Internet, das Getippte geht nirgendwo anders hin). Für alles andere drückst du auf Suchen. Ein langer Druck auf die Karte setzt einen Punkt.
- **Route starten** schickt ein Ziel an das Plugin deines Autos (wenn es Navigation anbietet) oder öffnet deine Navigations-App.
- **Standardmäßig wird nichts geladen.** Die Karte zeigt OpenStreetMap über diese App erst, nachdem du es erlaubt hast (*Karten und Tankpreise aus dem Internet laden*, einmal gefragt, oder in den Online-Diensten der System-Einstellungen).

Mehr dazu: [Karte](integrations.de.md#karte).

### Kosten

Die Seite **Kosten** zeigt, wohin dein Geld geht. Sie hat zwei Reiter: die Übersicht und *Fixkosten*.

**Die Übersicht**

- Oben: die Summe des Zeitraums, der Durchschnitt je Tag, Woche oder Monat, die *Alle Kosten je 100 km* und der teuerste Eintrag.
- *Wohin das Geld geht* ist ein Balken und eine Liste nach Art (zum Beispiel Tanken oder Strom, Service, Umbauten, Teile, Fixkosten). Tippe auf eine Art, um darunter ihre Einträge zu listen.
    - Das Geld einer zweiten Energie (Strom bei einem Plug-in-Hybrid) ist eine eigene Art, in einer eigenen Farbe. Jede Tankung steht in der Einheit ihrer Energie.
- Danach ein Diagramm je Zeitraum und eine Liste jedes Eintrags mit Preis. Tippe auf eine Kategorie, um zu filtern.
- Darunter: Verbrauch, Preis je Liter und Kilometer.

**Der Zeitraum.** Du wählst ihn neben den Reitern: *Tage*, *Wochen* oder *Monate* – und wie viele.

- Tage: von 1, 3 oder 7 bis 90. Wochen: von 1 bis 52. Monate: von 1 bis 60.
- Beim Wechsel dazwischen bleibt etwa dieselbe Spanne.
- Die Seite öffnet mit dem kürzesten der Zeiträume 3, 6 und 12 Monate, der alle deine Einträge enthält.

### Fixkosten

**Fixkosten** ist das Geld, das du immer wieder zahlst (KFZ-Steuer, Versicherung, **Leasing**, eine **Finanzierungs**rate, **Miete** oder ein Auto-Abo, ein Wartungs- oder Garantievertrag, Parken, eine Mitgliedschaft, Apps und Ladekarten – oder einmalig eine Vignette), und das Papier dazu – ein Reiter. Oben *Fotografierst* oder *Lädst* du ein Dokument *hoch*; was noch nicht gebucht ist, wartet direkt darunter; danach kommen die Fixkosten.

1. Lege einen Eintrag an – oder lass ihn von einem Dokument ausfüllen (Versicherungsschein, Rechnung oder Beleg: Der Knopf *Dokument hochladen* oben rechts öffnet ein Fenster, in dem du *Scannen* oder die Datei *Hochladen* kannst, siehe [Rechnungen](#rechnungen); es wird auf diesem Server gelesen und füllt das Formular zum Prüfen aus – **nichts wird von selbst gebucht**): eine **Art**, den **Betrag je Zahlung**, **wie oft** gezahlt wird (jährlich, halbjährlich, vierteljährlich, monatlich oder einmalig), die **erste Fälligkeit** (die erste Zahlung, danach jeden Monat, jedes Quartal, jedes halbe Jahr oder jedes Jahr) und, wenn du magst, ein **Ende**.
2. Jede Zahlung wird an dem Tag gezählt, an dem sie fällig ist – nie im Voraus. Ein Monatstag, den der Monat nicht hat (der 31.), fällt auf dessen letzten Tag.
3. Ändert sich der Betrag (ein neuer Versicherungstarif), lege einen neuen Eintrag an und gib dem alten ein Enddatum.
4. **Ein Auto, das geleast, finanziert oder gemietet ist:** Trage die Monatsrate als Fixkosten der Art *Leasing*, *Finanzierung* oder *Miete / Auto-Abo* ein (mit dem Ende des Vertrags als **Ende**). Eine Sonderzahlung, eine Schlussrate oder die Miete für eine einzelne Fahrt ist ein Eintrag derselben Art mit Zahlung **einmalig**.

**Ein Leasing, eine Finanzierung und eine Miete** haben einen eigenen Block, *Vertrag im Detail* – das, was du für das Vertragsende und für einen Vergleich brauchst: den **Anbieter** (Leasinggeber, Bank, Vermieter) und die **Vertragsnummer**, die **inklusive Kilometer pro Jahr** und den **Preis je Mehrkilometer**, die **Anzahlung** (Sonderzahlung), die **Schlussrate** oder den **Restwert** und den Tag, an dem der **Vertrag endet**. Der Block zeigt sich nur, solange die Art eine dieser drei ist; jede andere Art behält nichts davon. Alle Felder sind freiwillig. Eine Sonderzahlung, eine Schlussrate oder die Miete für eine einzelne Fahrt kann auch ein Eintrag derselben Art mit Zahlung **einmalig** sein.

Jede Karte zeigt das Datum, den Namen, die Art und den Betrag; alles andere steht hinter **Details**.

**Eine Versicherung** hat mehr Felder – das, was du für einen Vergleich oder einen Wechsel brauchst: **Versicherer** und **Vertragsnummer**, den **Umfang** (nur Haftpflicht, mit Teilkasko, mit Vollkasko) samt **Selbstbeteiligung**, die **Schadenfreiheitsklasse**, die **Fahrleistung pro Jahr**, auf der der Beitrag beruht, den **Tarif**, den **Stellplatz nachts**, die **Nutzung**, eine **Werkstattbindung** und den **Rabattschutz**, dazu den Tag, an dem die **Laufzeit endet**, und die **Kündigung** (Monate vor Ablauf). Die Karte nennt *Kündigen bis* – den letzten Tag für die Kündigung. Die Felder erscheinen nur, solange die Art *Versicherung* ist; jede andere Art behält keines davon. Alle sind freiwillig.

**Ans Vertragsende erinnern** (Versicherung, Leasing, Finanzierung und Miete; bei einem neuen Eintrag an) legt für diesen Tag einen Termin an - bei einer Versicherung mit Kündigungsfrist den letzten Tag für die Kündigung. Sind die Meldungen für Termine eingeschaltet ([Benachrichtigungen](#benachrichtigungen)), wirst du zwei Monate und einen Monat vorher erinnert. Schaltest du es aus, verschwindet der Termin wieder.

### Rechnungen

**Rechnungen** sind für das Papier, das die Kosten macht. Sie beginnen mit dem Knopf *Dokument hochladen* oben rechts im Reiter *Fixkosten*. Ein Papier, das noch nicht gebucht ist, wartet oben in diesem Reiter. **Car Assistant liest das Papier nur – es hebt es nicht auf:** Hast du den Eintrag gespeichert, ist das Papier weg. Wer es behalten will, legt es selbst unter *Dokumente* (die Seite *Dateien*) ab. Alles wird **auf deinem eigenen Server** gelesen. Nichts wird irgendwohin gesendet.

1. Tippe oben rechts auf *Dokument hochladen*. Ein Fenster erklärt es in wenigen Worten und bietet zwei Wege: ein Papier *Scannen* (mit der Kamera) oder ein PDF, ein Bild oder einen Scan *Hochladen*. Deutsche, englische und polnische Rechnungen funktionieren; das Foto einer französischen wird mit französischer Texterkennung gelesen.
   Während eine Datei gesendet und gelesen wird, zeigt das Fenster denselben ruhigen Balken wie bei einem Beleg (echter Prozentwert des Hochladens, Sekunden des Lesens, *Abbrechen*, *Erneut versuchen*) und öffnet das Ergebnis, sobald es fertig ist. Mehrere Dateien laufen nacheinander. Ein Foto einer Seite wird schon im Browser auf höchstens 3000 Pixel verkleinert (so groß liest es der Server ohnehin); ein PDF geht unverändert.
2. Car Assistant liest den Text (den Text eines PDFs, bei einem Foto per Texterkennung). Dann führt er dich durch **drei Schritte** – die Punkte unter dem Seitenkopf zeigen, wo du bist:
   1. **Schritt 1 von 3 – Was wurde ausgelesen?** Alles, was gefunden wurde, zum Ansehen – hier gibt es nichts zu tippen: Absender, Rechnungsnummer, Datum, Gesamtbetrag (ein kleiner Haken sagt, dass Netto + MwSt = Gesamt stimmt), Netto und MwSt, Kilometerstand und, was nur eine Police, ein Vertrag oder ein Tankbeleg hat. Ein Betrag, der nur geraten werden konnte, wird vermerkt. Dann *Weiter*.
   2. **Schritt 2 von 3 – In welche Kategorie soll es gespeichert werden?** Eine der einmaligen Kosten (Service, Teile, Umbau, Tanken) oder eine Art Fixkosten (Steuer, Versicherung, Leasing, Finanzierung, Miete ... auch *Sonstiges* ist dabei). Die, auf die die Wörter des Papiers zeigen, ist mit *Vorschlag* beschriftet und schon gewählt – du kannst eine andere wählen. Eine Funktion, die du ausgeschaltet hast, wird nicht angeboten. Dann *Weiter*.
   3. **Schritt 3 von 3** – das gewohnte Formular dieser Kategorie mit allen seinen Feldern – auch den leeren, wie beim Bearbeiten eines Eintrags –, aus dem Papier ausgefüllt (was gelesen wurde, ist gerahmt). Ein Leasing hat andere Felder als eine KFZ-Steuer: das Formular hat, was seine Kategorie hat, und nichts darüber hinaus. Prüfe und ändere hier, was nicht stimmt, und tippe dann auf *Speichern*.
3. In jedem Schritt steht **Abbrechen** links (es fragt zuerst nach und wirft das Papier dann weg) und **Weiter** – im letzten Schritt **Speichern** – rechts. **Vor dem letzten Schritt wird nichts gespeichert**, und der Pfeil oben links auf der Seite geht einen Schritt zurück; was du gewählt hast, bleibt.

- Ein Betrag, der nur geraten ist (die größte Zahl der Seite), wird in Schritt 1 vermerkt und im Formular von Schritt 3 gelb gerahmt.
- Das Papier wird gelesen und geht dann: Mit dem Speichern des Eintrags wird es samt Datei gelöscht. Dieselbe Datei zweimal hochgeladen wird bemerkt, solange sie wartet.
- Ein Kostenvoranschlag, ein Lieferschein oder eine Mahnung wird erkannt und markiert.
- **Ein Versicherungsschein** (oder ein Brief, der den Vertrag ändert) wird ganz gelesen, bis zu 14 Seiten: der Beitrag EINER Zahlung und wie oft gezahlt wird, die Laufzeit, die Vertragsnummer, der Umfang samt Selbstbeteiligung, die Schadenfreiheitsklasse, die Fahrleistung pro Jahr, der Stellplatz, die Nutzung, die Kündigungsfrist und der Tag, bis zu dem du kündigen musst. Schritt 1 zeigt alles davon, die Werte der Police in einem eigenen Band; **Schritt 3** sind die Fixkosten *Versicherung* mit all dem ausgefüllt – so vergleichst du es mit dem Papier und kannst es ändern. Was nicht sicher ist, bleibt leer. Ein Leasing-, Finanzierungs- oder Mietvertrag wird ebenso gelesen.
- Fotos und Scans brauchen Texterkennung auf dem Server (die App bringt sie mit). Eine Datei, die sich nicht lesen lässt, wartet ebenfalls. Du kannst trotzdem durch die Schritte gehen und die Werte tippen – oder abbrechen.

### Werkstatt

Die **Werkstatt** hält fest, was für dein Auto ansteht und was alles daran gemacht wurde. Sie hat vier Reiter, und jeder hat einen Plus-Knopf für einen neuen Eintrag. Der Eintrag öffnet sich auf dem ersten Reiter, *Wartung*.

- **Wartung** ist der Plan deines Autos: Aufgaben, die immer wiederkehren, zum Beispiel *Scheibenwischer wechseln*.
    - Für jede Aufgabe legst du fest, wie oft sie fällig ist: alle so viele Kilometer, alle so viele Monate oder beides. Du trägst auch ein, wann sie zuletzt gemacht wurde (Datum und Kilometerstand).
    - Der Reiter beginnt mit den Aufgaben, die dich brauchen: ein Ring (überfällig, bald fällig, in Ordnung) und eine Überschrift wie *1 überfällig*. Ein Tipp auf eine Aufgabe öffnet sie.
    - Jede Aufgabe ist eine Karte: das Intervall, ein Fortschrittsbalken und *zuletzt* / *fällig*. Die Karten stehen in der Reihenfolge des Rings oben: erst, was überfällig ist, dann, was bald fällig ist, dann der Rest – in jeder Gruppe die Aufgabe, die als Erste kommt. Aufgaben, deren Erinnerungen aus sind, stehen zuletzt.
    - Der Stift (unten rechts in der Karte) öffnet die Karte zum Bearbeiten: oben *Jetzt erledigt – bei Kilometerstand* mit dem Knopf *Erledigt*, darunter das Formular der Aufgabe.
    - *Erledigt* nimmt das heutige Datum und den Kilometerstand aus dem Fenster als letztes Mal und schreibt dazu immer eine Zeile ins *Servicebuch* – ohne Kosten und Werkstatt; die kannst du später an der Zeile ergänzen. Steht im Servicebuch für diese Aufgabe heute schon ein Eintrag (er nennt ein Stichwort der Aufgabe oder trägt ihren Titel), ist dieser die Zeile, und es kommt keine zweite dazu.
    - Eine Aufgabe bekommt das Symbol, das zu ihrem Titel passt (eine Bremsenarbeit das Bremsen-Symbol). Willst du selbst eines wählen, tippe auf das Symbol vor dem Titel: Ein Raster mit über hundert Symbolen öffnet sich. *Automatisch* lässt wieder den Titel entscheiden.
    - Der Schalter unten im Formular, *Erinnerungen aktivieren*, bestimmt, ob du an diese Aufgabe erinnert wirst.
    - Vorgegebene Aufgaben gibt es nicht, weil jedes Auto anders ist.
    - Tage und Kilometer stehen in einer Reihenfolge: Eine Aufgabe in Kilometern zählt mit dem Tempo deines Autos (den Kilometern, die es in den letzten sechs Monaten gefahren ist), sodass die Aufgabe, die als Erste kommt, oben steht – auf diesem Reiter und in der Kachel *Werkstatt* des Dashboards.
- **Servicebuch** ist die Geschichte dessen, was gemacht wurde: Datum, Kilometerstand, die Arbeit, die Werkstatt und was es gekostet hat.
- **Teile** hält fest, was du gekauft hast: Name, Teilenummer, Geschäft, Menge, Kosten – und ob es eingebaut ist. Die Karten sehen aus wie Kassenzettel: Datum und Shop, Teil und Preis, Details.
- **Umbauten** hält fest, was du am Auto verändert hast: Datum, Kilometerstand, die Arbeit und die Kosten. Die Karten sind nach Jahr gruppiert, mit der Summe des Jahres.

Die Notizen eines Eintrags stehen ausgeschrieben unter seinen Angaben.

Wie du die Werkstatt Tag für Tag nutzt, damit keine Arbeit in der Aufzeichnung fehlt: [Werkstatt im Alltag](#werkstatt-im-alltag).

### Termine

**Termine** sind die Daten, die kommen: die nächste Hauptuntersuchung, ein Service, die Versicherung, die Steuer oder etwas anderes.

- Auf dem Dashboard zeigt die Kachel *Termine* den nächsten Termin und eine Zeile darunter (*Ausführlich*: bis zu sechs): zuerst, was kommt, dann, was erst kurz überfällig ist, zuletzt, was schon lange überfällig ist. Ein Termin steht nur hier – auch die HU: nie bei der *Sicherheit* und nie als Aufgabe der *Werkstatt*.
- Oben steht ein **Kalender**. Er zeigt einen Monat als Raster der Tage (Montag zuerst). Heute ist umrandet.
    - Auf dem Handy sind die Termine bunte Punkte. Auf breiten Bildschirmen zeigen sie ihre Namen. Die Farbe sagt, wie dringend sie sind.
    - Ein Tipp auf einen Tag zeigt seine Termine. *Termin hinzufügen* legt einen an diesem Tag an.
- Darunter zeigt eine kompakte Liste die Termine. Jeder hat einen *Bearbeiten*-Knopf. Die Gruppen *Kommende* und *Abgeschlossene Termine* (als erledigt markiert) erscheinen nur, wenn es solche gibt.
- Ein Termin hat eine **Art**, einen **Titel** und einen **Monat oder einen Tag**. Das Datum wird so geschrieben, wie du es in den Regions-Einstellungen eingestellt hast.
- **Wiederholen:** Unter dem Datum lässt *Wiederholen* einen Termin wiederkommen - *Alle … Tage / Wochen / Monate / Jahre*: erst die Einheit wählen, dann die Zahl (*alle 2 Jahre* für die HU, *alle 2 Monate* für eine Kontrolle), auf Wunsch *Bis* zu einem Tag. Es bleibt eine Erinnerung und kein Kalender voller Daten: Nur der NÄCHSTE Termin ist ein eigener Termin, darum arbeiten die Kachel, die Erinnerungen und die Liste wie bisher. Der Haken-Knopf in der Zeile (*Als erledigt markieren*), der Schalter *Erledigt* im Formular oder ein Termin, der schon erledigt gespeichert wird, halten ihn unter *Abgeschlossene Termine* fest und legen den nächsten an - mit gleichem Titel, gleicher Art, gleichen Notizen und gleicher Regel. In der Liste steht die Regel unter dem Titel (*Alle 2 Wochen*).
    - **Der Rhythmus bleibt.** Ein wöchentlicher Termin am Samstag liegt wieder auf einem Samstag, auch wenn du ihn am Montag abgehakt hast. Eine Reihe, die im Rückstand ist, staut sich nicht: Der nächste Termin ist der erste nach heute. Der Schalter *Ab dem Tag zählen, an dem es erledigt ist* zählt stattdessen ab dem Tag, an dem du abgehakt hast (*drei Monate nach dem Service*).
    - **Monate und Jahre** behalten den Tag, an dem die Reihe begann: Ein Termin am 31. liegt am 28. Februar und am 31. März wieder auf dem 31. Ein Termin, der nur einen Monat nennt, bleibt am Ende seines Monats und wiederholt sich monatlich oder jährlich, nicht täglich oder wöchentlich.
    - Der Kalender zeichnet die Termine, die auf den offenen folgen, blasser (ein Ring statt eines Punktes, ein gestrichelter Rand) - nur gezeichnet, noch nicht angelegt. Eine Reihe, die ab dem Tag des Erledigens zählt, hat keine, weil ihre Zukunft vom Tag des Abhakens abhängt.
    - **Aufhören:** *Bis* beendet die Reihe nach diesem Tag; *Wiederholen → Nie* am offenen Termin beendet sie sofort. Die erledigten Termine bleiben in der Liste.
- **Erinnerungen:** Die App kann dich vor der Fälligkeit eines Termins erinnern. Schalte die Meldung unter *Einstellungen → Benutzer → Benachrichtigungen* ein. Der nächste Termin einer Reihe ist ein eigener Termin und damit eine eigene Meldung.
- **Dein eigener Kalender:** Der kleine Kalender-Knopf übergibt eine Datei für deinen Kalender. Siehe [Termine in deinem Kalender](#termine-in-deinem-kalender).

### Partikelfilter

Ein Diesel mit Partikelfilter bekommt auf dem Dashboard die Kachel **Partikelfilter** (sie erscheint, sobald das Auto oder sein Plugin einen Wert meldet). Tippe darauf: Die Seite zeigt, was das Auto jetzt meldet (Ruß in Gramm, Zeit und Strecke seit der letzten Regeneration, abgebrochene Regenerationen, Ölasche), was jeder Wert bedeutet und deine Grenzen.

- **Die Grenzen sind deine.** Car Assistant kennt keine eigene Grenze, denn jeder Motor hat seine eigene. Trage die Zahlen aus dem Handbuch oder von der Werkstatt in die Einstellungen der Kachel ein (der Stift unter *Dashboard anpassen*): *Gelb ab*, *Rot ab* und *Aschegrenze*. Ohne Grenzen zeigt die Kachel nur die Zahlen.
- **Die Zeichnung.** Mit *Ausführlich* zeichnet die Kachel den Filter von der Seite: Der Ruß füllt ihn von links (grün, gelb oder rot nach deinen Grenzen; ohne Grenzen bleibt er leer, und die Gramm stehen darüber), die Ölasche liegt rechts (mit einer Aschegrenze). Darunter stehen die Temperatur am Eingang, der Differenzdruck (Δ) und die Temperatur am Ausgang, dann die Ölasche und der seit der letzten Regeneration verbrauchte Kraftstoff - was das Auto eben meldet. Ab 550 °C glüht der Filter.
- **Die nächste Regeneration.** Kachel und Seite schätzen, ungefähr wann sie starten kann, aus den letzten fünf Abständen zwischen Regenerationen dieses Autos. Oft startet sie früher, je nach deinen Fahrten. Eine Regeneration wird erkannt, wenn die Kilometer seit der letzten auf eine kleine Zahl zurückspringen; solange keine gesehen wurde, gilt die Zahl unter *Regeneration etwa alle*.
- **Ein Spiegel, nie eine Diagnose.** Die Seite zeigt, was das Auto sagt. Leuchtet eine Warnlampe, fahr in eine Werkstatt.

### Reifen

**Reifen** führt je Saison einen Satz: Sommer, Winter und Ganzjahr. Jede Saison hat einen eigenen Reiter.

Ein Satz hat:

- einen Namen
- seine Größen (vorn und hinten)
- den Lagerort
- Notizen
- die empfohlenen Drücke: normal und voll beladen, für die Vorder- und die Hinterachse

Was du tun kannst:

- Der Stift öffnet ein Formular für alle drei Saisons, mit einem *Speichern*.
- *Die Reifen wurden montiert* (bei einem Satz, der nicht montiert ist): Es speichert, was du getippt hast, und markiert den Satz als den am Auto. Datum und Kilometerstand werden vermerkt, und seine Karte bekommt einen Rahmen. Der montierte Satz trägt ein Schild-Symbol.
- *Leeren* entfernt einen Satz nach einer Rückfrage – mit seinen Drücken und der Markierung *montiert*.
- Meldet dein Auto seinen Reifendruck, steht der letzte Messwert neben den empfohlenen Drücken.

### Handbuch

Das **Handbuch** hält das Handbuch deines Autos in der App. Du kannst es Seite für Seite lesen – auch ohne Verbindung zum Internet.

1. Tippe auf *Handbuch importieren* und wähle die Datei. Das kann sein:
    - ein **PDF** (mit Textebene, kein Scan – sonst findet die Suche nichts)
    - ein **EPUB**
    - eine Text- oder **Markdown**-Datei
    - ein [Paket mit Seitenbildern](manual-package.de.md)
2. Die App liest die Datei **auf deinem eigenen Server**. Nichts wird irgendwohin gesendet. Sie baut die Liste der Kapitel.
3. Die Seite listet die Kapitel. Ein Tipp öffnet eine Seite.

Beim Lesen:

- Das Suchfeld findet ein Wort im ganzen Handbuch und zeigt es in seinem Satz.
- *Weiterlesen* führt dahin zurück, wo du aufgehört hast.
- Seiten zeigen sich als Bild oder als Text.

Außerdem:

- *Export* schreibt ein EPUB davon.
- *Ersetzen* importiert eine andere Datei.
- Der Papierkorb-Knopf entfernt das ganze Handbuch mit Seiten, Kapiteln und Leseposition.

### Tanken

**Tanken** hält deine Tankungen fest, nach Monaten. Oben gibt es eine Suche nach Tankstellen.

**Die Tankstellensuche**

- Sie weiß, was dein Auto braucht (Diesel oder Benzin), und sucht im Umkreis von 15 km.
- Sie lädt aus dem Internet und läuft deshalb erst, wenn du das erlaubt hast: Die Karte fragt einmal, später änderst du es unter *Einstellungen → System → Online-Dienste*.
- Während gesucht wird, zeigt die Karte das mit einem sich drehenden Symbol. Geht es nicht, steht an derselben Stelle der Grund: nicht erlaubt, dein Schlüssel fehlt oder wird nicht angenommen, oder der Anbieter ist überlastet, zu langsam oder nicht erreichbar.
- Jede Tankstelle ist eine Zeile: Name, Entfernung und Preis. Die günstigste ist grün markiert.
- Zwei Knöpfe wählen *rund ums Auto* oder *meine Position*. Beide sind grau, bis du einen drückst. Dann leuchtet der gewählte grün.
- Hat das Land deines Home Assistant eine Preisquelle, die einen eigenen Key braucht (Deutschland: Tankerkönig), und du hast ihn noch nicht gespeichert, sagt die Karte das an der Stelle der Ergebnisse, die zwei Knöpfe werden nicht gezeigt und das Feld für eine Adresse steht grau da. Hol den kostenlosen Key (der Link in der Karte) und trage ihn unter dem Zahnrad ein – dann ist die Suche frei. Unter dem Zahnrad kannst du auch *OpenStreetMap* als Quelle wählen (keine Preise) und sofort suchen.
- Hat das Auto noch keine Position gemeldet und kann dein Gerät seine hier nicht mitteilen (eine Verbindung, die nicht sicher ist, ein Rahmen, der nicht fragen darf), verschwinden die zwei Knöpfe und ein Feld für eine **Adresse** steht allein: eintippen und Enter oder die Lupe drücken. Der Text geht an den Suchdienst der Karte (den von OpenStreetMap oder den unter *System* eingestellten) – nur wenn du drückst, und sonst nichts von dir.
- *Route starten* an einer Tankstelle öffnet deine Navigations-App.
- Das Zahnrad oben enthält die Einstellungen der Spritpreise: Preisquellen je Land, deine eigenen Keys, Startwerte.

**Tanken im Ausland**

- Der polnische Preis und das Umrechnen einer anderen Währung brauchen die Erlaubnis, aus dem Internet zu laden: Die Tankseite und die Karte fragen einmal (**Karten und Tankpreise aus dem Internet laden?**), später änderst du es unter *Einstellungen → System → Online-Dienste*.
- Solange das Auto in Polen ist, zeigt das Tank-Widget den amtlichen Höchstpreis, und die Tankstellensuche zeigt ihn bei jeder Tankstelle in Polen ohne eigenen Preis, in Złoty und ungefähr in deiner Währung. Mehr darf keine Tankstelle verlangen; es ist nicht der Preis einer bestimmten Tankstelle. Die App liest ihn aus der Bekanntmachung des polnischen Energieministers. Ist seit 5 Tagen keine neue erschienen, wird nichts angezeigt.
- Steht das Auto in einem Land mit anderer Währung, trägst du die Tankfüllung in dieser Währung ein: Sie ist im Preisfeld schon gewählt, jede andere lässt sich wählen. Umgerechnet wird mit dem Kurs des Tages (polnische Nationalbank), die Liste zeigt beides, und den Betrag kannst du auf das ändern, was deine Bank abgebucht hat. Das Land erkennt die App an der Position des Autos mit vereinfachten Grenzen; nahe einer Grenze die Währung prüfen.
- Die Einstellungen der Tankstellen (das Zahnrad) zeigen jedes Land mit Währung, Preisquelle und Links zu den Quellen.

**Beleg scannen**

- Oben im Formular einer Tankung – einer neuen oder jeder vorhandenen (der Stift auf ihrer Karte) – nimmt *Scannen* ein Foto des Tankbelegs auf (das Handy öffnet die Kamera). *Datei laden* nimmt ein Foto aus der Mediathek oder ein PDF.
- Die Datei wird **auf deinem eigenen Server** gelesen (Texterkennung mit Tesseract, nichts geht ins Internet) und sofort verworfen. Sie füllt nur das Formular: Datum, Menge, Preis je Einheit, Betrag, Name der Tankstelle, das Produkt (zum Beispiel *Super E10*) und den Kilometerstand – wenn die Tankstelle ihn aufgedruckt hat und der Eintrag noch keinen hat. Ein schon vorhandener Kilometerstand bleibt.
- Die ausgefüllten Felder sind markiert. Prüfe sie und speichere.
- Die App prüft, dass *Menge × Preis = Betrag* ergibt. So findet sie eine falsch gelesene Ziffer und rechnet einen fehlenden Wert aus – und sagt dir das.
- Ohne die Texterkennung auf dem Server gibt es den Knopf nicht.
- Auch beim Tippen gilt *Menge × Preis = Betrag*: Stehen zwei der drei Felder da, füllt sich das leere dritte von selbst und ist rot umrandet. Was du selbst getippt hast, bleibt; die gerechnete Zahl kannst du überschreiben oder löschen.
- Mehr unter [Schnell eintragen](#schnell-eintragen-kilometerstand-und-tanken).

**Ein Elektroauto**

- Dieselbe Seite sucht Ladepunkte (*Ladesäulensuche*): rund ums Auto oder um dich.
- Sie zeigt die Stecker und ihre Leistung. Du kannst nach Entfernung oder Leistung sortieren und nach *mindestens 22 / 50 / 150 kW* und nach Stecker (CCS, Typ 2, CHAdeMO, NACS) filtern. Ein Tipp öffnet die gewählte Navigation.
- Die Suche wartet auf ihre Quelle, wie die Tankstellensuche: Bis der kostenlose Schlüssel von Open Charge Map am Zahnrad gespeichert ist (er wird dann zuerst genutzt) oder du dort OpenStreetMap wählst (ohne Schlüssel), sagt die Karte das in einem gelben Hinweis und ihre Knöpfe lassen sich nicht drücken. Ob ein Ladepunkt gerade frei ist, ist nicht bekannt. Siehe [Ladepunkt-Anbieter](charge-providers.de.md).
- Das Zahnrad enthält auch *Strom zu Hause*: dein Preis je kWh. Damit wird langsames Laden ohne Rechnung als Schätzung gerechnet (mit ~ gekennzeichnet).

**Die Wallbox-Karte.** Auf der Laden-Seite eines Elektroautos zeigt eine Karte die Ladung, wie sie gerade läuft – sobald etwas Car Assistant sagt, was eine Wallbox tut (ein Plugin oder das [Home-Assistant-Plugin](home-assistant.de.md#eine-wallbox)).

- Ein **Ring** mit dem Akku und dem Ziel als Marke. Punkte laufen um ihn, solange Strom fließt.
- Die **Leistung in kW**, gegen das, was die Wallbox mit dem eingestellten Limit geben darf. Volt und Ampere. Die **Kurve der Leistung**.
- Die Zahlen der Ladung: die Energie, wie lange, die Kosten zu deinem Preis zu Hause, wann sie fertig ist, der Anteil, der nicht im Akku ankam.
- Ein Zustand für jeden Moment: *Kein Auto, Angesteckt, Wartet, Lädt, Fertig, Störung*.
- Eine Ladung an einer Wallbox, die ihre Energie zählt, wird am Ende **mit den genauen kWh gebucht** (und den Kosten zum Hauspreis). Es gibt nichts zu tippen.
- Was nicht bekannt ist, wird nicht gezeichnet. Die Klappe *Woher die Werte kommen* nennt, was dahintersteckt.
- **Knöpfe** für das, was man an einer Wallbox tun will: pausieren oder fortsetzen, jetzt laden, eine Störung quittieren, den Maximalstrom um einen Schritt ändern und den Modus wählen. Es gibt sie nur für Administratoren und nur für das, was die Wallbox dieses Autos kann ([so geht's](home-assistant.de.md#die-wallbox-steuern)).

**Ein Auto mit zwei Energien** (Benzin und Gas, Plug-in-Hybrid, Range Extender)

- Die Seite hat **für jede Energie einen Reiter**. Ein Reiter hat ein Symbol und ein Wort: *Tanken* und *Laden* bei einem Plug-in-Hybrid oder Range Extender (die Seite heißt dann *Tanken & Laden*), die Namen der beiden Kraftstoffe bei einem Auto mit Benzin und Gas. Ein Auto mit einer Energie hat keine Reiter.
- Alles auf der Seite gehört zum offenen Reiter:
    - die Liste seiner Einträge
    - eine Karte mit seinen eigenen Zahlen: die Anzahl, der Durchschnittsverbrauch und die Kosten je 100 km dieser Energie aus ihren eigenen Tankungen. Sie sind genau, wenn das Auto zwischen zwei vollen Tanks nur damit gefahren ist. Die Kilometer mit der anderen Energie zählen mit – bei einem Plug-in-Hybrid ist es also der Anteil dieser Energie an 100 km Fahrt.
    - das Formular, mit den Worten und der Einheit dieser Energie (Liter oder Kilowattstunden; ein Server mit US-Einheiten zeigt nur Liter als Gallonen)
    - die Suche: Tankstellen auf einem Reiter mit Benzin oder Diesel, Ladesäulen (mit den Steckern des Autos) auf dem Reiter Laden. Die Tankstellen für Gas kennt keine offene Quelle, sein Reiter hat keine Suche.
    - eine Tankung oder Ladung, die das Auto von selbst bemerkt hat, jede auf dem Reiter ihrer Energie
- Ein Beleg, der Gas nennt, wird erkannt.
- Ein Plug-in-Hybrid: die Wallbox-Karte, die Ladevorgänge und ihre Zahlen stehen auf seinem Reiter Laden.
- Der CSV- und PDF-Export der Tankungen bekommt hinter der Menge eine Spalte *Kraftstoff* (das Gas in seiner eigenen Einheit).

### Kilometerstand

Der **Kilometerstand** ist die Zahl der Kilometer, die dein Auto gefahren ist. Car Assistant braucht ihn für Verbrauch, Fälligkeiten und Fahrten – er muss also stimmen.

**Einen Stand eintragen**

1. Tippe auf den Kilometerstand. Er ist ein dunkler Kasten wie ein Zählwerk und dreht sich zur Eingabe um. Die Eingabe zeigt den letzten Stand als Hinweis.
2. Tippe die Zahl. Oder nimm ein Foto des Tachos auf (Kamera-Knopf) oder wähle eines (Hochladen-Knopf).
3. Drücke auf den Haken, um zu speichern. Ein Tipp irgendwo anders dreht den Kasten zurück. Vor dem Haken wird nichts gespeichert.

- Das Foto wird wie ein Beleg auf deinem eigenen Server gelesen und nie gespeichert.
- Die gefundene Zahl ist nur ein Vorschlag. Sie wird mit dem letzten Stand verglichen. Eine Warnung erscheint, wenn sie niedriger oder weit höher ist.
- Ist das Lesen nicht sicher, erscheinen die wahrscheinlichen Zahlen als Knöpfe. Tippe auf die richtige und speichere dann.
- Die Zahl zählt in den Einheiten deiner App. Zeigt das Foto klar die andere Einheit (Kilometer oder Meilen), wird umgerechnet, und die Seite sagt es.
- Ein Auto ohne Stand bekommt dieselbe Eingabe für den ersten.
- Das Kennzeichen sitzt unter dem Auto – auch unter einer Reichweite. Es ist die Stelle, um den Kilometerstand zu ändern.
- Die Fahrzeugdaten haben dieselbe Eingabe, als Feld oben in der Karte *Kilometerstände*.

**Ein Stand, der nicht passt**

- Eine Zahl unter dem letzten Stand oder weit darüber (mehr als 100.000 km) wird nicht gespeichert, bevor du sie bestätigst. Die Seite sagt warum und bietet *Trotzdem speichern* an.
- Ein falscher Stand bringt Verbrauch, Fälligkeiten und Fahrten durcheinander – auch die, die davor eingetragen wurden. Darum sagt die App es, wenn etwas nicht passt.

**Wenn das Auto den Kilometerstand selbst meldet**

- Meldet ein Plugin den Kilometerstand, gibt es nichts zu tippen. Das Zählwerk wird nicht gezeigt. Stattdessen zeigt das Widget *Kilometerstand* die Zahl (für so ein Auto ist es standardmäßig an).
- Das gilt nur, solange das Plugin existiert. Entfernst du es (oder löschst den Home-Assistant-Sensor des Autos), gehört der Kilometerstand wieder dir. Der letzte Stand bleibt, und das Zählwerk ist zurück.
- Die Eingabe in den Fahrzeugdaten gibt es nur, solange kein Plugin den Kilometerstand meldet.

**Die Liste aller Stände**

- Du öffnest sie mit dem Link *Alle Stände* auf der Rückseite des Kastens.
- Sie listet jeden Kilometerstand des Autos – Stände, Tankungen, Service-Einträge, Umbauten und Fahrten – **Monat für Monat**.
- Oben: ein kleines Diagramm des ganzen Verlaufs. Darunter zuerst die Stände, die nicht zu den anderen passen (zum Beispiel markiert 52.000, 520.000, 52.500 die 520.000).
- Dann eine Zeile je Monat mit dem, was darin gefahren wurde. Ein Tipp klappt seine Stände auf. Die Monate laden zu sechst.
- Ein Stand, den du getippt hast, lässt sich dort löschen – **auch einer, den ein Plugin gemeldet hat**. Er sagt *Plugin: <Name>*, so lässt sich ein falscher Wert immer richtigstellen. Bei den anderen öffnet der Stift den Eintrag.

**Das Widget Kilometerstand**

- Es **zeigt** die Zahl nur. Es hat keine eigene Eingabe.
- Es ist am Anfang aus. In seinen Einstellungen wählst du eine von drei Darstellungen:
    - *Text* – die schlichte Zahl (die Voreinstellung)
    - *Walzen*
    - *Zählwerk* – derselbe Kasten ohne Umdrehen. Er passt sich der Breite seines Platzes an. Das Kennzeichen steht dann im Widget und wird nicht ein zweites Mal unter dem Auto gezeigt.
- In den Darstellungen *Text* und *Walzen* zeigt die Kachel außerdem die Kilometer der letzten sechs Monate als kleine Balken (der aktuelle Monat markiert). Sonst nichts, damit die Kachel ruhig bleibt.

### Autos mit zwei Energien

Manche Autos nutzen zwei Arten von Energie: Benzin und Gas, ein Plug-in-Hybrid oder ein Range Extender. Car Assistant hält jede Energie getrennt.

**Die Energien wählen**

1. Wähle beim Anlegen des Autos die **erste Energie**. Nichts ist vorausgewählt, und das Auto wird erst angelegt, wenn beide Fragen beantwortet sind. (Danach ist die Energie festgelegt: siehe den nächsten Abschnitt.)
2. Wähle die **zweite Energie** – oder *Keine*, wenn das Auto nur eine hat. Die zweite Zeile bietet nur an, was zur ersten passt, und sie wartet, bis die erste gewählt ist. Wählst du eine andere erste Energie, wird die Wahl der zweiten gelöscht und du wählst sie neu.

Diese Paare sind möglich:

- Benzin oder Diesel plus **Gas** (Autogas, Erdgas) – ein Auto mit Benzin und Gas
- Benzin oder Diesel plus **Strom** – ein Plug-in-Hybrid
- Gas plus **Benzin** – der Benzintank eines Autos, das mit Gas fährt
- ein Elektroauto plus **Benzin** – ein Range Extender

Ein *Hybrid* ist ein Benzin- oder Dieselauto. Wähle das, und Strom als zweite Energie, wenn das Auto einen Stecker hat. (Ein Auto, das früher als *Hybrid* eingetragen wurde, behält diese Wahl.)

Die Einführung und ein neues Auto fragen dasselbe und nur das Wichtigste (Name, Kennzeichen, Kilometerstand). Alles Weitere – Tank, Akku, Stecker, Identifikation, Papiere, ein Foto – ergänzt du in den Fahrzeugdaten. Ein Plug-in-Hybrid fragt dort auch nach dem Akku und dem AC-Stecker.

**Warnstufen.** Die zweite Energie hat **eigene Warnstufen** (*Zweite Energie: gelb / rot ab … und darunter*).

- Gelb bei 20 %, wenn du keine andere Stufe einträgst.
- Rot nur, wo du eine Stufe einträgst. Der Akku eines Plug-in-Hybrids ist absichtlich leer.

**Gut zu wissen**

- Eine Ladung eines Plug-in-Hybrids ist ein Eintrag der zweiten Energie (kWh, Preis je kWh). Sie wird am Akkustand und am Ladesignal bemerkt, wie die Ladung eines Elektroautos.
- Der Verbrauch des ersten Kraftstoffs bleibt von den Tankungen der anderen Energie unberührt.

### Die Energie eines Autos ist festgelegt

Beim Anlegen eines Autos wählst du seine **Energie** – Benzin, Diesel, Gas, Erdgas oder Strom – und die **zweite Energie** (oder *Keine*). Nichts ist vorausgewählt: Das Auto wird erst angelegt, wenn du beides gewählt hast.

**Danach lässt sich die Energie nicht mehr ändern.** Die Fahrzeugdaten zeigen sie weiter an – als eingeklappte Karte *Energie des Autos* (wie *Identifikation*; zum Ansehen aufklappen): klein, in zwei Spalten (*Erste Energie*, *Zweite Energie*) mit je einer Kachel, etwas durchsichtig und mit einem Schloss – und die Kachel reagiert nicht mehr. Mit dem **(?)** daneben kommst du auf diese Seite.

**Warum?** Fast alles, was die App berechnet und anbietet, folgt aus der Energie:

- die Einheiten (Liter, Kilogramm, kWh), der Verbrauch und die Kosten pro 100 km,
- die Seite *Tanken* mit ihren Reitern (*Tanken* oder *Laden*), die Preise und die Stufen, die dich warnen,
- die Felder, die eine Seite anbietet: ein Tank oder ein Akku, Stecker, der AdBlue-Stand nur bei einem Diesel, das Laden nur bei einem Auto mit Stecker.

Ließe sich die Energie später ändern, würden alte Einträge in der falschen Einheit gezählt, und viele Auswahlfelder ließen sich nicht mehr sauber anbieten. Darum wird sie einmal festgelegt, ganz am Anfang.

**Ein Auto von früher.** Ein Auto, das mit einer älteren Version angelegt wurde und noch den Standard *Benzin* ohne zweite Energie hat, wurde vielleicht nie bewusst gewählt. Für so ein Auto fragen die Fahrzeugdaten jetzt nach der Energie: Es zeigt einen Hinweis, die Wahl ist Pflicht, und nach dem Speichern ist sie festgelegt. Bis dahin wird alles wie bisher angezeigt und nichts wird ausgeblendet. Ein Auto, das schon eine andere Energie oder eine zweite hat, behält sie, wie sie ist – sie zählt als gewählt.

**Falsch gewählt?** Lege das Auto noch einmal mit der richtigen Energie an. Die Tankungen kannst du mit dem CSV-Export und -Import der Seite *Tanken* mitnehmen.

### Additiv-Plan

Der **Additiv-Plan** ist ein Plan für Kraftstoff-Additive, den du selbst machst. Er sagt dir, welche Tankung welches Additiv bekommt – und fragt danach: *Wurde es eingefüllt?* Es wird nichts verkauft oder empfohlen. Er ist aus, bis du ihn einschaltest.

**Die Seite**

- Der **Ring** oben zeigt den Kreislauf. Die Stopps laufen im Uhrzeigersinn ab oben. Der nächste Stopp ist groß, die davor sind abgehakt, eine Linie folgt dem, was schon gemacht ist.
    - Neben dem Ring steht, was die nächste Tankung braucht (*Vor der Tankung*) – oder, direkt nach einer Tankung mit Additiv, die Frage (*Nach der Tankung*).
- Unter dem Ring hat die Seite drei Fenster. Jedes hat sein eigenes *Bearbeiten* und sein eigenes *Speichern*. Speichern in einem Fenster lässt die anderen, wie sie waren.
    1. **Additive** – bis zu vier, je eine Zeile: Name und Menge (ml oder l).
    2. **Tankstopps** – die Stopps der Runde, als Kacheln über die ganze Breite. Sind es mehr, als passen, scrollt die Zeile. Jede Kachel ist eine Tankung: eine einfache Tankung oder eines deiner Additive. Nach der letzten Kachel beginnt der Plan von vorn. Der nächste Stopp ist markiert.
    3. **Erinnerung** – an oder aus, und die Reichweite, unter der der Plan sagt, was die nächste Tankung braucht: ein Additiv zum Bereitlegen oder nichts.
- Das **(i)** oben rechts öffnet *So funktioniert es* in einem kurzen Fenster.

**Die Stopps ändern**

- Ein Tipp auf eine andere Kachel macht sie zur nächsten Tankung. Die Seite fragt vorher.
- *Bearbeiten* macht aus den Kacheln Zeilen. Die **Nummer** eines Stopps ist sein Griff: Ziehe sie, um den Stopp zu verschieben. Die Pfeiltasten verschieben ihn um eine Stelle. Die Position, die als Nächstes dran ist, bleibt auf ihrer Nummer.

**Die Frage nach einer Tankung**

- Nach einer Tankung, bei der ein Additiv geplant war, fragt die App *Wurde es eingefüllt?*
- *Ja* rückt den Plan weiter. *Nein* hält ihn auf diesem Stopp, und die Frage kommt bei der nächsten Tankung wieder.
- Der Verlauf listet jede Tankung mit Datum, Kilometerstand und *eingefüllt / nicht eingefüllt* (mit der Uhrzeit der Antwort).

**Das Widget und die Meldung**

- Das Widget zeigt sich nur, wenn es etwas zu sagen hat: die Frage *Wurde es eingefüllt?*, ein Additiv zum Bereitlegen (die Reichweite liegt unter der Grenze) oder – Reichweite knapp, nichts geplant – *nichts zuzugeben*. Sonst wartet es außer Sicht. Während du die Startseite anordnest, ist es als gestrichelter Platz da, damit du es verschieben kannst.
- Die **Meldung** aufs Handy schaltest du unter *Einstellungen → Benutzer → Benachrichtigungen* ein (der Schalter *Tankplan*). Sie hat eine eigene Reichweite wie beim Tank: leer heißt die Reichweite des Plans, *0* heißt sobald ein Additiv als nächstes dran ist.

**Gut zu wissen.** Der Plan zählt nur die Tankungen des ersten Kraftstoffs. Eine Gas-Tankung rückt ihn nicht weiter und stellt die Frage nicht.

![Der Additiv-Plan: die Frage, die Stopps als Kacheln, der Verlauf](screenshots/de/additive-plan.png)

### Coding (Steuergeräte)

**Coding** zeigt die Steuergeräte deines Autos. Es gibt eine Karte je Steuergerät, mit Adresse, Name, Teilenummern und seiner Codierung als Bytes.

- **Werks- und aktuelle Codierung.** Die *Werks*-Codierung wird einmal geschrieben und ändert sich nie. Die aktuelle wird Byte für Byte damit verglichen. Ein geändertes Byte zeigt, was es war.
- **Ein Byte ändern.** Klappst du ein Gerät auf, ist sein erstes Byte schon gewählt. Tippst du ein anderes Byte an, öffnet es sich als acht Bits (Werk und neu) mit einer Notiz je Bit.
- **Bits gruppieren.** Zusammengehörende Bits lassen sich gruppieren. Wähle sie unter der Tabelle und drücke *Gewählte Bits gruppieren*. Die Zeilen der Gruppe wachsen zu einem Block mit EINER Notiz (dem Namen) in der Mitte zusammen. Ein Byte kann mehrere Gruppen haben. Eine Gruppe lässt sich auch als eine Zahl setzen oder auflösen.
- **Speichern und zurücksetzen.** Gespeichert wird erst, wenn du am Gerät *Speichern* drückst. *Zurücksetzen* nimmt alles zurück, was du dort geändert hast. *Neu = Werk* setzt den Werkswert als aktuelle Codierung ein (gespeichert wird erst mit *Speichern*).
- **Ein Gerät finden.** Die Suche findet ein Gerät nach Adresse oder Name. *Nur geänderte* zeigt die Geräte, deren Codierung abweicht.
- Die Seite funktioniert auf jedem Bildschirm: Die Bytes bilden ein gleichmäßiges Raster, und der Editor passt auf ein kleines Handy.

### Protokolle

Ein **Protokoll** ist das Tagebuch eines Plugins: was es getan hat und welche Aufrufe es gemacht hat.

- Jedes Plugin hat eines – und jede Integration, die eigenen Code laufen lässt (eine mit einem `service`). Eine Integration, die nur aus Seiten und Einstellungen besteht, hat keines.
- Der Knopf *Protokoll* auf ihrer Kachel zeigt es.
- Für mehr Details schaltest du *Debug-Protokolle schreiben* ein (*Logs* am Plugin, Karte *Protokolleinstellungen*). Er geht nach 1, 3 oder 7 Tagen von selbst aus.
- Entfernst du das Plugin, verschwindet auch sein Protokoll.

## Werkstatt im Alltag

Die Werkstatt hilft dir nur, wenn sie **vollständig** ist. Dieses Kapitel zeigt, was wohin gehört, was du nach jeder Art von Arbeit tust und welche kurze Routine keine Arbeit durchrutschen lässt. Was jeder Reiter zeigt, steht unter [Werkstatt](#werkstatt).

### Die Idee in einer Minute

Es gibt vier Reiter und eine Regel: **Jede Angabe steht an genau einem Ort.**

- **Wartung** beantwortet *Was ist fällig?* Sie ist dein Plan: die Aufgaben, die immer wiederkehren. Sie schaut nach vorn.
- **Servicebuch** beantwortet *Was wurde gemacht?* Eine Zeile für jeden Besuch oder jede Aufgabe: Datum, Kilometerstand, Arbeit, Werkstatt und Kosten. Es schaut zurück, und es ist dein Nachweis.
- **Teile** beantwortet *Was habe ich gekauft, und ist es verbaut?*
- **Umbauten** beantwortet *Was habe ich am Auto verändert?* Eine Anhängerkupplung, eine Dashcam – Dinge, die weder Verschleiß noch Wartung sind.

Die Reiter arbeiten zusammen. Eine Aufgabe im Plan gilt als *erledigt*, wenn das **Servicebuch es sagt** (ein Eintrag nennt eines der Stichwörter der Aufgabe) oder wenn du auf ihrer Karte *Erledigt* drückst – und *Erledigt* schreibt dazu eine Zeile ins Servicebuch. Also: **Das Servicebuch ist die Aufzeichnung, der Plan ist die Ansicht darauf.**

![Wartung: der Plan des Autos, die Aufgaben in der Reihenfolge des Rings](screenshots/de/tasks.png)

### Den Plan einmal einrichten

1. Nimm die **Bedienungsanleitung oder das Serviceheft** deines Autos und such die Aufgaben heraus, die wiederkehren: Öl und Filter, Bremsflüssigkeit, Luftfilter, Innenraumfilter, Zündkerzen, Kühlmittel, Getriebeöl, den Riemen, die Batterie, Scheibenwischer, Reifen ... Nur, was für *dein* Auto gilt. ([Wo finde ich die Intervalle meines Autos?](#wo-finde-ich-die-intervalle-meines-autos) sagt, wo du nachsiehst.)
2. Öffne *Wartung*, drücke den Plus-Knopf und fülle eine Aufgabe nach der anderen aus:
    - **Titel** – wie du sie nennst, zum Beispiel *Bremsflüssigkeit*.
    - **Intervall** in Kilometern, **Intervall (Monate)** oder beides. Bei beidem ist die Aufgabe fällig, wenn das **Erste** von beiden erreicht ist – wie *alle 15.000 km oder 12 Monate, was zuerst eintritt*. Nennt die Anleitung nur eines, trägst du nur eines ein.
    - **Zuletzt erledigt (Datum)** und **Zuletzt erledigt** (der Kilometerstand von damals). Von da an läuft der Zähler: Ohne das Datum kann eine Aufgabe in Monaten nicht zählen, ohne den Kilometerstand eine in Kilometern nicht. Eine Aufgabe ganz ohne letztes Mal wird nie fällig.
    - **Stichwörter im Servicebuch** – die Wörter, an denen die App erkennt: *Die Arbeit für diese Aufgabe steht im Servicebuch.* Je genauer, desto besser: *Bremsflüssigkeit* findet Arbeit an der Bremsflüssigkeit, *Bremse* würde auch die Bremsbeläge finden. Mehrere trennst du mit Kommas. Groß- und Kleinschreibung ist egal. **Eine Aufgabe ohne Stichwörter liest das Servicebuch nie** – sie lässt sich nur mit *Erledigt* oder durch Bearbeiten setzen.
    - Lass **Erinnerungen aktivieren** an bei dem, wovon du hören willst ([Benachrichtigungen](#benachrichtigungen)).
3. Trage **die Vergangenheit** ins *Servicebuch* nach: die Besuche, die du noch kennst, jeden mit seinem echten Datum und Kilometerstand. Die Aufgaben finden sie über ihre Stichwörter, und der Plan beginnt bei der Wahrheit statt bei einer Schätzung.

### Was du in jedem Fall tust

**Du hast die Arbeit selbst gemacht** (Scheibenwischer, eine Glühlampe, Scheibenwaschwasser, Reifendruck):

1. Öffne in der Werkstatt *Wartung*, such die Aufgabe und drücke *Bearbeiten*.
2. Sieh dir oben im Fenster (*Jetzt erledigt – bei Kilometerstand*) den Kilometerstand an (er bietet den aktuellen des Autos an) und drücke *Erledigt*.

Die Aufgabe beginnt von heute an neu, und das *Servicebuch* bekommt im selben Moment ihre Zeile. Was der Zeile fehlt, ergänzt du später mit *Bearbeiten*: die Kosten, eine Notiz wie die Marke des Öls. *Erledigt* heißt immer **heute**: Für Arbeit von vor ein paar Tagen trägst du stattdessen eine Zeile mit ihrem echten Datum ins Servicebuch ein (wie im nächsten Fall).

**Eine Werkstatt hat die Arbeit gemacht** (Service, Inspektion, Reparatur):

1. **Am selben Tag**, solange du die Rechnung noch in der Hand hast, öffne das *Servicebuch* und drücke den Plus-Knopf. (Nutzt du [Rechnungen](#rechnungen)? Lade die Rechnung dort hoch: Sie füllt dieses Formular zum Prüfen für dich aus und wird nur gelesen, nicht aufbewahrt.)
2. Trage ein: **Datum**, **Kilometerstand**, **Durchgeführte Arbeit**, **Werkstatt**, **Kosten** (den Gesamtbetrag der Rechnung) und in den **Notizen** die Einzelheiten: Marken, Teilenummern, was die Werkstatt gefunden oder geraten hat.
3. Schreib die **Arbeit mit Wörtern, die deine Aufgaben kennen**: *Öl- und Filterservice, Innenraumfilter, Bremsflüssigkeit*. Jede Aufgabe, deren Stichwort im Titel oder in den Notizen steht, gilt an diesem Datum und bei diesem Kilometerstand als erledigt. Ein Besuch ist **ein Eintrag**, wie viele Aufgaben er auch hatte.
4. Sieh in *Wartung* nach: Die Aufgaben des Besuchs haben neu begonnen. Hat eine nicht neu begonnen, steht ihr Stichwort nicht in der Zeile – schreib das Wort in die Notizen der Zeile oder trag das Stichwort bei der Aufgabe ein.

![Servicebuch: eine Zeile für jeden Besuch, mit Datum, Kilometerstand, Werkstatt und Kosten](screenshots/de/service.png)

**Du hast Teile gekauft:**

1. Öffne *Teile* und drücke den Plus-Knopf: **Gekauft am**, **Teil**, **Teilenummer**, **Shop / Lieferant**, **Menge**, **Kosten**.
2. Sitzt das Teil im Auto, schalte **Verbaut** ein und trage **Verbaut bei** (den Kilometerstand) ein. Jahre später weißt du, welches Teil seit wann drin ist und was du nachbestellen musst.
3. **Zähle jeden Euro nur einmal.** Die Kosten aus *Servicebuch*, *Teile* und *Umbauten* werden in der [Kosten](#kosten) alle zusammengezählt. Teile, die du selbst gekauft und eingebaut hast, bekommen ihren Preis in *Teile*, und die Aufgabe buchst du mit *Erledigt* (ihre Zeile hat keine Kosten). Steht ein Teil auf der Rechnung einer Werkstatt, geht der **ganze Gesamtbetrag ins Servicebuch**; das Teil darfst du trotzdem unter *Teile* aufführen (wegen der Teilenummer) – aber ohne Preis.

![Teile: was gekauft wurde, mit Preis, Menge und Einbau](screenshots/de/parts.png)

**Du hast das Auto verändert** (Anhängerkupplung, Dashcam, andere Räder):

Öffne *Umbauten* und drücke den Plus-Knopf: **Datum**, **Kilometerstand**, **Durchgeführte Arbeit**, **Kosten** und in den **Notizen**, was es ist, wo du es gekauft hast und wer es angebaut hat. Ein Umbau ist keine Wartung, darum gehört er nicht ins Servicebuch.

![Umbauten: was am Auto verändert wurde, nach Jahren gruppiert](screenshots/de/mods.png)

**Ein fester Termin steht an** (die Hauptuntersuchung, ein gebuchter Werkstatttermin): Das ist ein [Termin](#termine), keine Wartungsaufgabe. Trag ihn dort ein. Die Werkstatt ist für das, was wiederkehrt, und für das, was gemacht wurde.

### Regeln, die alles vollständig halten

1. **Trag es am selben Tag ein.** Kilometerstand, Einzelheiten und Rechnung sind noch zur Hand. Morgen nicht mehr.
2. **Immer mit Kilometerstand.** Eine Zeile ohne ihn kann eine Aufgabe in Kilometern nicht weiterbringen, und der Verlauf hat ein Loch. Der Kilometerstand eines Eintrags zählt auch als Messwert des Autos – tippe die Zahl also sorgfältig.
3. **Keine Arbeit ohne Eintrag** – auch die kleinen Dinge nicht: Reifendruck, Scheibenwaschwasser, eine Glühlampe. Sie kosten zwanzig Sekunden, und sie machen das Buch zum Nachweis.
4. **Ein Besuch, ein Eintrag.** Teile einen Besuch nicht auf mehrere Zeilen auf und trage dieselbe Arbeit nicht zweimal ein: Hat das Servicebuch für dieselbe Aufgabe schon einen Eintrag von heute, schreibt *Erledigt* keine zweite Zeile.
5. **Schreib die Arbeit mit den Wörtern der Stichwörter** (siehe oben).
6. **Bewahre die Rechnung auf** – auf Papier oder als Datei unter *Dokumente* –, damit jede Zeile ihren Beleg hat. (Der Scan unter [Rechnungen](#rechnungen) liest ein Papier nur; er hebt es nicht auf.)
7. **Berichtige, statt zu löschen.** Bearbeite eine falsche Zeile. Löschst du eine Zeile, die *Erledigt* geschrieben hat, behält die Aufgabe das Datum, das *Erledigt* ihr gab: Berichtige die Aufgabe selbst (*Bearbeiten* auf ihrer Karte, *Zuletzt erledigt*).

### Behalte es im Blick

- **Bei jedem Tanken oder einmal im Monat:** ein Blick auf die Kachel *Werkstatt* des Dashboards oder auf den Reiter *Wartung*. Der Ring zeigt, was überfällig ist und was bald fällig ist (in 30 Tagen oder 1000 km). Plane die Werkstatt für das, was *bald* kommt.
- **Erinnerungen an.** Unter *Einstellungen → Benutzer → Benachrichtigungen* sagt dir die App *vor* der Fälligkeit Bescheid (1 Tag bis 30 Tage, wie du wählst), am Tag selbst und eine Woche zu spät – siehe [Wann du Bescheid bekommst](#wann-du-bescheid-bekommst).
- **Einmal im Jahr**, zum Beispiel zur Hauptuntersuchung (HU): Leg die Rechnungen und das Serviceheft neben das *Servicebuch*. Ist jeder Besuch drin? Die Übersicht in der [Kosten](#kosten) zeigt, was Service, Teile und Umbauten in einem Zeitraum gekostet haben; die Summen sollten zu dem passen, was du gezahlt hast.
- **Bevor du das Auto verkaufst:** Das *Servicebuch* mit seinen Rechnungen ist der Nachweis einer lückenlosen Geschichte. Eine [Sicherung des Autos](#ein-auto-sichern-und-verwalten) bewahrt das Buch und seine Dokumente auf.

### Wo finde ich die Intervalle meines Autos?

Die App hat keine fertigen Aufgaben, weil jedes Auto anders ist. Hier siehst du nach:

- **Im Serviceheft oder in der Bedienungsanleitung** deines Autos. Sie sind die verbindliche Quelle – für deinen Motor und dein Modelljahr. Viele Hersteller stellen die Anleitung auch kostenlos auf ihrer Webseite bereit (oft brauchst du die Fahrzeug-Identifizierungsnummer); such nach Marke, Modell und *Bedienungsanleitung*.
- **In der Anzeige des Autos.** Viele neuere Autos errechnen den nächsten Service selbst (nach Fahrweise, Ölqualität, Fahrten) und zeigen ihn im Kombiinstrument. Dann ist das Intervall in deinem Plan ein Richtwert: Folge dem, was das Auto sagt.
- **Bei deiner Werkstatt.** Frag nach dem Wartungsplan für dein Modell, deinen Motor und dein Baujahr – die Werkstatt hat die Tabellen des Herstellers.
- **Auf Webseiten, die Wartungspläne nach Marke und Modell auflisten.** Praktisch für einen schnellen Vergleich, aber sie beschreiben ein typisches Auto: Motor, Getriebe, Markt und Modelljahr ändern die Zahlen. Prüfe sie gegen das Serviceheft. Eine einzige kostenlose und vollständige Liste für alle Marken in allen Sprachen kennen wir nicht.

Die Intervalle im Plan sind **Richtwerte**: Das letzte Wort haben das Auto und deine Werkstatt.

## Navigation

**Die Leiste und *Weiteres***

- Die Leiste enthält *Dashboard*, bis zu vier Seiten, die du wählst, und *Weiteres*. Alles andere steht unter *Weiteres*.
- *Integrationen → Navigation verwalten* legt die Reihenfolge fest: Die ersten vier Seiten stehen in der Leiste, der Rest unter *Weiteres*, in derselben Reihenfolge.
- Verschiebst du eine Seite, gehört die Reihenfolge dir. *Zurücksetzen* bringt den Standard zurück.
- **Die Standard-Reihenfolge** ist überall dieselbe (in der Einführung, unter Integrationen, in der Leiste und unter Weiteres): **Fahrten, Sicherheit, Karte, Tanken** (*Laden* bei einem Elektroauto) in der Leiste. **Werkstatt, Reifen, Termine, Kosten, Dokumente** unter *Weiteres*. Eine Seite heißt überall gleich. Integrationen und Plugins stehen immer am Ende.
- Schaltest du eine Seite aus, verschwindet sie aus der Navigation.
- Ein roter Punkt an einer Seite in der Leiste heißt: Auf dieser Seite ist etwas offen – eine Aufgabe, die fällig ist, ein Termin, eine offene Tür oder ein offenes Fenster, eine Meldung des Autos, eine ausgelöste Alarmanlage oder ein Fehlercode, der in seinem neuesten Diagnose-Scan jetzt da ist (nicht älter als 30 Tage), oder ein erkanntes Tanken, bei dem der Beleg noch fehlt. Der Punkt an *Weiteres* heißt dasselbe für die Seiten in *Weiteres*. Öffne *Weiteres*: Derselbe Punkt steht an der Zeile der Seite, auf der etwas offen ist.

**Seiten mit Reitern**

- *Kosten* (Übersicht, Fixkosten), *Werkstatt* (Wartung, Servicebuch, Teile, Umbauten) und *Dokumente* (zuerst das Handbuch, dann deine [Dateien](files.de.md)) sind je ein Eintrag mit Reitern.
- Jedes ist EIN Link. Jede Seite davon trägt den Namen der ganzen Gruppe als Titel. Eine Reiterleiste mit je einem Symbol führt zu den anderen. Am Handy zeigt nur der offene Reiter seinen Namen.
- Jedes ist EINE Integration mit EINEM Schalter: alles oder nichts. Für einen Teil davon gibt es keinen Schalter. Die Km-Zähler und die Auswertung gehören zu den Fahrten und haben keinen eigenen Schalter.

**Der Punkt und Updates**

- Die Seitenleiste zeigt Name und Slogan als eine Einheit.
- Der Punkt am Fuß ist grün, wenn alles aktuell ist. Er ist gelb, wenn Car Assistant oder ein Paket ein Update hat. Beim Darüberfahren steht der Grund. Auf breiten Bildschirmen erscheinen darüber die Zeilen *System vX* und *Plugins n Updates*.
- Auf der Kachel eines Pakets (*Integrationen* oder *Plugins*) tippst du auf **Update verfügbar**. Ein Fenster zeigt die installierte und die neue Version und was neu ist. Dann drückst du *Jetzt aktualisieren* oder *Abbrechen* ([Einzelheiten](sources.de.md#ein-paket-aktualisieren)).

**In einem Plugin oder einer Integration**

- *Zurück* im Kopf führt zur Liste, zu der das Paket gehört (*Plugins* oder *Integrationen*).
- Auf einem Tablet oder Computer bleibt dieser Eintrag in der Seitenleiste auf jeder Seite des Pakets markiert.
- Eine Seite mit eigenem Eintrag unter *Weiteres* (wie *Coding*) lässt diesen Eintrag markiert. *Zurück* führt nach *Weiteres*.

## Anmeldung, Passkeys und Passcode
*Einstellungen → Benutzer* beginnt mit der Karte **Konto & Login**: wie du die App öffnest - und wie sonst niemand.

**Brauche ich ein Konto?** Nicht, solange du Car Assistant nur innerhalb von Home Assistant öffnest (über dessen Seitenleiste): Home Assistant hat dich schon angemeldet, und die Karte sagt *Nur Home Assistant*. Ein Konto brauchst du, wenn die App **direkt** aufgehen soll - über die IP-Adresse deines Home Assistant und einen Port im Heimnetz oder über eine eigene https-Adresse von außen (siehe [Handy und Zugriff von außen](web-app.de.md)). Solange es kein erstes Konto gibt, bleibt dieser Direktzugriff gesperrt.

### Das erste Konto anlegen

1. *Einstellungen → Benutzer → Konto & Login*: Tippe einen **Benutzernamen**, ein **Passwort** und das Passwort noch einmal und drücke *Konto anlegen*.
2. Das Abzeichen sagt jetzt *Login aktiv*, und die direkte Adresse fragt nach Name und Passwort. Das Konto, mit dem du angemeldet bist, kannst du nicht löschen.

**Die Regeln.** Ein Benutzername hat 3 bis 32 Zeichen - Buchstaben, Ziffern, Punkt, Unterstrich oder Bindestrich - und beginnt mit einem Buchstaben oder einer Ziffer. Ein Passwort hat mindestens 10 Zeichen und beginnt und endet nicht mit einem Leerzeichen. Sobald die App **von außen** erreichbar ist (unter *Einstellungen → System* ist eine https-Adresse gespeichert), gelten strenge Regeln: mindestens 12 Zeichen, mindestens drei der vier Arten (Kleinbuchstaben, Großbuchstaben, Ziffern, Sonderzeichen) und nichts Einfaches - kein gängiges Wort, nicht dein Name, nicht nur wenige verschiedene Zeichen. Die Seite sagt dir, was nicht stimmt.

### Name und Passwort

Die Stifte neben *Benutzername* und *Passwort* öffnen ein kleines Fenster. Ein neues Passwort fragt nach dem alten; von außen fragt auch ein neuer Name nach dem Passwort. *Andere abmelden* beendet jede andere Anmeldung von dir und lässt diese bestehen; *Abmelden* beendet diese.

**Passwort vergessen?** Öffne Car Assistant **innerhalb von Home Assistant**, gehe auf *Einstellungen → Benutzer → Konto & Login*, tippe auf den Stift neben *Passwort* und lasse das alte Passwort leer: Home Assistant hat dich schon angemeldet, deshalb fragt dort niemand danach. Ein neues Passwort für jemand anderen setzt man unter *Einstellungen → System → Benutzerverwaltung → Verwalten* (bei eingeschalteter *Rechteverwaltung* nur ein Administrator); bei der nächsten Anmeldung von außen wählt die Person ein eigenes. Die Anmeldeseite sagt dasselbe.

### Passkeys

Ein Passkey meldet dich an, **ohne dass du ein Passwort tippst**: Das Handy oder der Computer prüft, dass du es bist (Fingerabdruck, Gesicht oder der Gerätecode). Er ist freiwillig, du kannst mehrere haben, und das Passwort funktioniert weiter.

1. Öffne Car Assistant **direkt** über deine eigene https-Adresse - ein Passkey lässt sich im Home-Assistant-Panel nicht anlegen.
2. *Einstellungen → Benutzer → Konto & Login → Passkeys*: Tippe auf das Plus (*Anlegen*) und beantworte, was das Gerät fragt.
3. Ab jetzt bietet die Anmeldeseite *Mit Passkey anmelden* an.

Zu deiner Sicherheit lässt sich ein Passkey nur innerhalb von 10 Minuten nach der Anmeldung anlegen: Sagt die App das, melde dich ab und wieder an. Ein Passwort, das ein Administrator für dich setzt, entfernt auch deine Passkeys.

Jedes Gerät bekommt einen eigenen Eintrag; das Kreuz neben einem Eintrag entfernt ihn. Der Administrator kann alle Passkeys einer Person entfernen (siehe *Benutzer und der Administrator*).

### Passcode

Ein Passcode ist eine kurze Zahl mit **6 bis 12 Ziffern**. Er sperrt **dieses Gerät** nach einigen Minuten Untätigkeit (1, 5, 15 oder 60; 15, bis du etwas wählst) und öffnet es wieder - schneller als das Passwort. Ein neues Gerät braucht zum Anmelden weiter das Passwort.

1. *Konto & Login → Passcode → Anlegen*: Tippe die Zahl zweimal, wähle die Minuten und tippe dein aktuelles Passwort (damit sicher ist, dass du es bist).
2. *Jetzt sperren* sperrt sofort. Die Sperrseite sagt *Hallo ... – gib deinen Passcode ein*; *Stattdessen mit dem Passwort anmelden* ist der Ausweg, wenn du ihn vergisst.
3. *Ändern* ändert die Zahl oder die Minuten, *Passcode entfernen* schaltet ihn aus.

Der Passcode gehört dir und dem Gerät. Es gibt ihn nur, wenn du direkt angemeldet bist, nicht im Home-Assistant-Panel.

### Benutzer und der Administrator

**Dein eigenes Konto** steht oben unter *Konto & Login*. Der Benutzername ist aus Home Assistant vorausgefüllt, und bei eingeschalteter *Rechteverwaltung* zeigt *Rechte*, was du bist - *Administrator* oder *Benutzer*. Du tippst nur ein Passwort (zweimal). Es gehört zu Car Assistant, **nicht** zu Home Assistant, und wird nur für die eigene Adresse der App von außen gebraucht. Daneben steht der Schalter *Anmelden von außen*. Danach änderst du Name und Passwort über den Stift. *Benutzer in Home Assistant* sagt, zu welcher Person das Konto gehört; wechselt es zu einer anderen Person, werden Passwort, Passkeys und Anmeldungen gelöscht. Bei eingeschalteten *Rechten je Person* ändert das für dein eigenes Konto ein anderer Administrator. Stand das Konto zwischendurch ohne Person, gilt das Löschen beim nächsten Zuordnen zu einer anderen trotzdem. Das Konto des Besitzers von Home Assistant behält seine Person.

**Alle** stehen unter *Einstellungen → System → Benutzerverwaltung*, die bei eingeschalteter *Rechteverwaltung* nur Administratoren sehen: vorne die angelegten Benutzer, dein Konto zuerst (*Du*); Personen aus Home Assistant, die hier noch kein Benutzer sind, stehen zugeklappt unter *Nicht als Benutzer angelegt*; die Benutzer von Home Assistant stehen darin auch bei ausgeschalteten *Rechten je Person*. Die App hält die Liste aktuell - etwa einmal in der Minute und beim Öffnen von *Einstellungen → Benutzer*: Ein neuer Name steht beim Konto, und wer in Home Assistant gelöscht oder gesperrt wurde, ist gekennzeichnet.

1. *Benutzer anlegen* (für Personen ohne Home Assistant): ein Name und ein erstes Passwort, bei eingeschalteten *Rechten je Person* auch ihre Rechte. Anlegen geht, sobald dein eigenes Konto ein Passwort hat. *Anmelden von außen* ist aus, bis du es einschaltest. Sag es der Person - bei der ersten Anmeldung von außen muss sie ein eigenes Passwort wählen.
2. *Verwalten* neben einer Person öffnet ihre Seite: das Konto, der dazugehörige Benutzer in Home Assistant, bei eingeschalteter *Rechteverwaltung* der Schalter *Administrator*, der Schalter *Anmelden von außen*, ein neues Passwort (jede Anmeldung dieser Person endet), die Passkeys entfernen oder die Person löschen, und darunter ihre Rechte.

**Anmelden von außen** ist ein Schalter. Bei Personen, die du anlegst, ist er aus, bis er eingeschaltet wird; beim eigenen Konto steht er beim Anlegen schon auf ein (stell ihn vor dem Speichern um, wenn du das nicht willst). Bei eingeschalteter *Rechteverwaltung* schaltet ihn nur ein Administrator ein. Ist er aus oder fehlt das eigene Passwort, gibt es von außen keinen Weg hinein - weder mit Passwort noch mit Passkey oder Passcode.

**Der Besitzer von Home Assistant** ist bei eingeschalteter *Rechteverwaltung* immer Administrator. Niemand sonst kann dieses Konto löschen, zum Benutzer machen oder ihm ein Passwort setzen.

### Rechteverwaltung

Ohne den Schalter *Rechteverwaltung* gibt es **keine Administratoren und keine Benutzer**: Wer das Panel in Home Assistant öffnet, und jeder, der sich von außen anmeldet, darf **alles** sehen und ändern - alle Autos, die Einstellungen der App, Plugins, Sicherungen und Konten, auch löschen. Gib eine Anmeldung von außen nur Personen, denen du das alles anvertraust; ohne Anmeldung kommt niemand hinein.

**Einschalten** (*Einstellungen → System → Benutzerverwaltung*, ganz unten): Home Assistant sagt der App, wer wer ist - darum geht das nur **innerhalb von Home Assistant** (von außen nur mit einem Benutzer, der zu einer Person in Home Assistant gehört). Wer einschaltet, ist Administrator.

- **Beim ersten Mal sind alle angelegten Benutzer Administrator.** Wer aus Home Assistant nicht angelegt ist, bleibt es: Er sieht kein Auto, bis du ihn anlegst und eins gibst. Danach machst du aus denen, die es sein sollen, Benutzer: auf ihrer Seite den Schalter *Administrator* ausschalten. Es können mehrere Personen Administrator sein; einer bleibt immer übrig.
- Ein Benutzer behält die Autos, die er hatte, bis du sie unter *Rechte* änderst.
- **Wer später dazukommt** (ein neuer Benutzer in Home Assistant), ist Benutzer ohne ein Auto, bis ein Administrator eines gibt. Car Assistant sieht nie ein Passwort von Home Assistant.
- **Vorher angelegte Benutzer** behalten ihr Passwort, und am Namen wird nichts erraten. Hast du schon einen Benutzer, öffne *Einstellungen → Benutzer* und gib **seinen Namen und sein Passwort** ein: Dann ist es deiner. Ein automatisch entstandener Benutzer, den nie jemand eingerichtet hat (ohne Passwort, ohne eigenes Auto), macht dabei Platz. Nur wenn es in Home Assistant genau einen Administrator und genau einen solchen Benutzer gibt, gilt er ohne Nachfrage als deiner. Solange Benutzer mit Passwort niemandem gehören und nicht klar ist, welcher deiner ist, sagt das Einschalten der Rechte das und ändert nichts. Ist aus Versehen ein zweiter Benutzer entstanden? *Anderen Benutzer übernehmen* auf deiner eigenen Kachel tut dasselbe. Passwort vergessen? Ein Administrator setzt in der *Benutzerverwaltung* ein neues.
- Ein Konto und ein Benutzer aus Home Assistant werden einmal verknüpft.
- **Von außen** meldet sich eine Person mit dem Konto der App an, wenn ein Administrator das eingeschaltet hat.

**Was einem Benutzer gegeben werden kann**, auf seiner Seite unter *Rechte*:

- *Alle Autos, auch neue*: *Kein Zugriff*, *Ansehen* oder *Bearbeiten*.
- *Dieses Auto*: dasselbe für ein Auto, oder *Wie oben*.
- *Einzelne Bereiche* eines Autos - Fahrten, Tanken und Laden, Service und Teile, Reifen, Termine, Kosten, Handbuch und Dateien, Sicherheit und Diagnose, Karte - jeweils *Ausgeblendet*, *Ansehen* oder *Bearbeiten*. Übersicht und Fahrzeugpass lassen sich nicht ausblenden: Wer das Auto sieht, sieht sie.
- Jedes Plugin und jede Integration des Autos: *Ausgeblendet*, *Ansehen* (üblich) oder *Bearbeiten* - was dort gesendet wird, kann das Auto erreichen.

*Bearbeiten* schließt Anlegen, Ändern und Löschen der Einträge und Fahrten dieses Bereichs ein. Was eine Person nicht hat, wird nicht gezeigt: kein Menüpunkt, keine Kachel, kein Wert des Autos, keine Nachricht. Eine Seite, die sie nur ansehen darf, hat nichts zum Eingeben oder Löschen.

**Nur Administratoren** legen Autos an, archivieren oder löschen sie, ändern die Einstellungen eines Autos (Design, Foto, Kacheln der Startseite, Funktionen) und der App, verwalten Plugins, Integrationen und deren Knöpfe (auch Befehle ans Auto), Quellen, Sicherungen und Benutzer.

**Ausgesperrt oder mit den Rechten etwas schiefgegangen?** Öffne in Home Assistant die App, Reiter *Konfiguration*, schalte *Rechteverwaltung zurücksetzen* ein, speichere und starte die App neu. Alle sind wieder Administrator, und *Rechteverwaltung* ist aus. Von außen kann sich nur noch der Besitzer von Home Assistant anmelden - den anderen schaltest du es wieder ein. Es passiert einmal; schalte die Option danach wieder aus.

Seiten, die ein Plugin über eine eigene öffentliche Route anbietet (für Geräte ohne Anmeldung), gehören nicht dazu: Sie sind absichtlich öffentlich.

### Gesperrte Anmeldungen

Beim Direktzugriff wird jedes falsche Passwort gezählt - je Adresse und je Name. Nach **3, 5, 8 oder 10** falschen Versuchen (5, bis du etwas wählst) wird die Adresse oder der Name für **5, 15, 30, 60 oder 240** Minuten gesperrt (15, bis du etwas wählst). Beides stellst du unter *Einstellungen → System → Schutz der Anmeldung* ein.

*Einstellungen → System → Gesperrte Anmeldungen* (nur Administratoren) listet, was gesperrt ist, mit den Minuten, die noch bleiben. *Freigeben* lässt eine Sperre los, *Alle freigeben* jede - der schnellste Weg hinaus, wenn du dich selbst ausgesperrt hast.

## Benachrichtigungen
Benachrichtigungen sind **ein System pro Person** unter *Einstellungen → Benutzer → Benachrichtigungen für dich* – unter *Auto* oder *System* wird dazu nichts eingestellt. Du entscheidest zwei Dinge: **wohin** die App sie senden darf (einmal je Gerät) und **was** du hören willst (für jedes Auto einzeln). Alles ist freiwillig: Es wird nichts gesendet, bis ein Gerät eingerichtet und eine Meldung eingeschaltet ist.

![Einstellungen → Benutzer: rechts die Karte Benachrichtigungen für dich – das Gerät, die Reiter je Auto, die Uhrzeit und die allgemeinen Meldungen](screenshots/de/settings-user.png)

Eine Benachrichtigung trägt den **Namen des Autos** als Titel und eine Zeile für alles, was sie sagt. Ein Tipp öffnet die Seite, um die es geht – *Wartung*, *Termine*, *Reifen*, *Fahrten*, *Tanken* oder *Sicherheit* – oder die Übersicht des Autos, wenn es um mehrere Dinge geht. Was zu keinem Auto gehört, kommt mit dem Titel *Car Assistant*.

### Schritt 1: für dein Gerät einschalten

- **Mit einem Port oder einer eigenen Adresse** (Direktzugriff, siehe [Handy und Zugriff von außen](web-app.de.md)): Die https-Adresse muss vorher unter *Einstellungen → System* gespeichert sein. Öffne Car Assistant **auf dem Gerät** über diese Adresse, gehe auf *Einstellungen → Benutzer → Benachrichtigungen* und tippe auf *Auf diesem Gerät aktivieren*; der Browser fragt einmal, ob er Mitteilungen zeigen darf - sag ja. Auf einem iPhone oder iPad füge die App zuerst zum Home-Bildschirm hinzu (Safari: *Teilen → Zum Home-Bildschirm*) und öffne sie von dort. *Test senden* zeigt, dass es klappt; die Liste nennt deine Geräte, das Kreuz entfernt eines. Der Schalter *Sofort zustellen (dringend)* ist für ein Handy, das Meldungen verspätet zeigt: Ein ruhendes Handy kann eine normale Meldung zurückhalten und erst viel später zeigen, eine dringende zeigt es gleich. Er ist aus, bis du ihn einschaltest.
- **Nur innerhalb von Home Assistant** (kein Port gesetzt): Trage den Namen des *Benachrichtigungsdienstes* deines Handys ein - mit der Companion App ist es `mobile_app_` und der Name des Handys, zum Beispiel `mobile_app_mein_handy` - und tippe auf *Test senden*.

### Schritt 2: wählen, was du hörst

Darunter **hat jedes Auto einen Reiter** (das Auto, mit dem du gerade arbeitest, ist zuerst offen; bei vielen Autos scrollen die Reiter zur Seite). Darunter schaltest du jede Art von Meldung dieses Autos mit runden Schaltern ein oder aus (*Ja* / *Nein*). Der letzte Reiter, *Weitere Autos*, ist das, womit ein später hinzugefügtes Auto startet; ein neues Auto bekommt von selbst seinen Reiter, ein entferntes verliert ihn. *Allgemein* ist ein eigenes Fenster für Meldungen, die nicht zu einem Auto gehören (zum Beispiel eine neue Version eines Plugins). Dieselbe Meldung erreicht eine Person nur einmal, und gleiche Meldungen ersetzen sich auf einem Gerät.

Was jede Meldung sagt und was du dafür einstellen kannst, steht in der Tabelle [weiter unten](#was-jede-meldung-sagt). Unter dem Schalter einer Meldung mit Einstellung – der knappe Tank, der Tankplan – erscheint ihr Feld, solange der Schalter an ist; *Vor der Fälligkeit* erscheint unter den Schaltern der Termine und der Wartung.

### Was jede Meldung sagt

| Meldung | Wann du sie hörst | Was du einstellen kannst |
| --- | --- | --- |
| *Wartung fällig* | für jede Aufgabe des Plans in Stufen: vor der Fälligkeit, am Tag selbst, eine Woche überfällig ([Wann du Bescheid bekommst](#wann-du-bescheid-bekommst)); öffnet *Wartung* | *Vor der Fälligkeit* |
| *Termine (Prüfung, Versicherung ...)* | dieselben Stufen für jedes Datum des Kalenders; öffnet *Termine* | *Vor der Fälligkeit* |
| *Erinnerungen von Integrationen (zum Beispiel Kraftstoff-Additiv)* | wenn eine Erinnerung einer Integration fällig ist, und alle drei Tage wieder, solange sie fällig bleibt | - |
| *Tankplan* | die Frage *Wurde es eingefüllt?* nach einer Tankung und was die nächste Tankung braucht ([Tankplan](#tankplan)) | die Reichweite |
| *Meldungen des Autos* | jede Meldung, die das Auto meldet, jede höchstens alle drei Tage wieder, solange sie bleibt; einmal für jeden Fehlercode, der seit dem Scan davor neu ist, mit dem Namen seines Steuergeräts; öffnet *Sicherheit* | - |
| *Türen oder Fenster offen* | *2 Türen oder Fenster sind offen*, höchstens alle drei Tage wieder, solange etwas offen bleibt; öffnet *Sicherheit* | - |
| *Alarm ausgelöst* | *Der Alarm am Auto ist ausgelöst*, einmal je Alarm, sofort gesendet; standardmäßig an; öffnet *Sicherheit* | - |
| *Tank wird knapp* / *Batterie wird knapp* | einmal, wenn der Wert auf deine Schwelle fällt ([Tank oder Batterie wird knapp](#tank-oder-batterie-wird-knapp)) | der Stand oder die Reichweite |
| *Reifendruck zu niedrig (gegenüber dem empfohlenen Wert)* | *2 Reifen haben weniger als den empfohlenen Druck* und welche – wieder, wenn andere Reifen zu weich sind, sonst höchstens alle drei Tage; öffnet *Reifen* | - |
| *Eine Fahrt ist zu Ende* | einmal für jede Fahrt, die die App selbst aufgezeichnet hat (eine eingetippte Fahrt wird nicht gemeldet); öffnet die Fahrt | - |
| *Ein Tanken oder Laden wurde erkannt – Eintrag vervollständigen* | einmal für jedes Tanken oder Laden, das die App bemerkt hat, mit dem Anstieg von Tank oder Batterie; der Tipp öffnet seine Karte, auf der du den Beleg scannst oder die Zahlen ergänzt | - |

### Wann du Bescheid bekommst
**Termine und Wartung** folgen dem Kalender, darum kommen sie **einmal am Tag zu einer Uhrzeit, die du wählst**: *Uhrzeit* unter den Meldungen (6:00 bis 22:00 Uhr, in der Zeitzone des Systems; vorgegeben ist 8:00 Uhr). Was gerade passiert, wird nicht zurückgehalten: Eine Fahrt, die endet, ein erkanntes Tanken oder Laden und ein knapper Tank oder Akku kommen sofort; alles andere, was die App von selbst bemerkt (Warnungen des Autos, offene Türen, Reifendruck), kommt zur nächsten vollen Stunde. Vor der gewählten Uhrzeit werden Termine und Wartung nicht gemeldet. Eine Warnung, die bleibt – eine Meldung des Autos, eine offene Tür, ein zu weicher Reifen, die Erinnerung einer Integration –, wird **nicht öfter als alle drei Tage wiederholt**.

Jeder Termin und jede Wartung wird **in Stufen gemeldet, jede Stufe einmal**:

1. **Vor der Fälligkeit** – die erste Meldung kommt, wenn es so nah ist, wie du gewählt hast: *1 Tag*, *3 Tage*, *1 Woche*, *2 Wochen* oder *30 Tage vorher* (vorgegeben sind 30 Tage). Jede Person wählt das für jedes Auto selbst, unter den Meldungen dieses Autos (und für später hinzugefügte Autos unter *Weitere Autos*). Eine Wartung in Kilometern rechnet die App wie die Kachel Werkstatt mit dem Tempo des Autos in Tage um.
2. **Am Tag selbst** – eine Meldung an dem Tag, an dem es fällig ist.
3. **Eine Woche überfällig** – noch eine Meldung, wenn es sieben Tage überfällig ist. Danach nichts mehr: Ein Termin, der monatelang offen bleibt, erinnert nicht alle paar Tage. Er bleibt auf Home und in der Liste *Alles Fällige*, bis du ihn als erledigt markierst.

Was zum ersten Mal schon überfällig auftaucht, wird einmal gemeldet, nicht dreimal. Ein **wiederkehrender Termin** hat diese Stufen für jedes Datum der Reihe, mit einer Ausnahme: Ist sein nächstes Datum nie weiter weg als die gewählte Zeit (die Autowäsche jeden Samstag bei *30 Tage vorher*), entfällt die frühe Meldung – sie würde nur sagen, was die letzte gesagt hat – und er wird am Tag selbst gemeldet.

### Nur, was ein Auto liefern kann
Ein Auto bietet nur die Meldungen an, die seine Daten liefern können: keine Reifendruck-Meldung, bevor ein Plugin oder eine Entität Reifendrücke meldet, keine Meldung für offene Türen ohne Türdaten und so weiter. Weitere erscheinen, sobald die Daten ankommen; was schon eingeschaltet ist, bleibt sichtbar.

### Tank oder Batterie wird knapp
*Tank wird knapp* (bei einem Elektroauto *Batterie wird knapp*) wird **einmal** gemeldet, sobald das Auto einen Wert an oder unter deiner Schwelle meldet - nicht alle paar Stunden, solange er niedrig bleibt.

1. Schalte die Meldung ein. Unter dem Schalter wählst du *Nach Füllstand* (ein Prozentwert) oder *Nach Reichweite* (Kilometer) und tippst die Zahl. Leer gilt der gelbe Stand des Autos (siehe [Fahrzeugdaten](#fahrzeugdaten)).
2. Die nächste Meldung kommt erst, nachdem der Wert um einen Abstand wieder über der Schwelle war - zum Beispiel nach dem Tanken oder Laden: **5 Prozentpunkte** über einem Stand oder - bei einer Reichweite - **ein Fünftel der eingestellten Reichweite, mindestens 10 km**.

Jede Person stellt die Schwelle für jedes Auto selbst ein.

**Ein Auto mit zwei Energien** hat **zwei Meldungen**: *Tank wird knapp* und *Batterie wird knapp* (nach der Energie benannt). Jede hat ihre eigene Stufe und ihren eigenen Stand: Der Abfall des Akkus verbraucht die Meldung über den Tank nicht. Die Meldung über die zweite Energie ist aus, bis du sie einschaltest, und öffnet den Reiter dieser Energie.

### Tankplan
*Tankplan* (erscheint bei einem Auto, dessen Integration einen Plan hat, den du selbst machst, wie der Additiv-Plan) meldet zwei Dinge: die Frage *Wurde es eingefüllt?* gleich nach einer Tankung, bei der etwas geplant war – und alle paar Tage wieder, bis du geantwortet hast (hat die App das Tanken selbst erkannt und wird dir auch das gemeldet, ist beides eine Nachricht) – und **einmal je Tankung**, was die nächste Tankung braucht, wenn die Reichweite unter deinen Wert fällt (*Zur nächsten Tankung bereithalten*). Unter dem Schalter stellst du diese Reichweite in km ein; leer gilt die Reichweite, bei der der Plan selbst erscheint (die graue Zahl), *0* meldet, sobald ein Additiv als nächstes dran ist. Ein Plan, bei dem nichts zuzugeben ist, sagt nichts. Jede Person stellt die Reichweite für jedes Auto selbst ein.

### Allgemeine Meldungen
Das Fenster *Allgemein* enthält, was zu keinem Auto gehört. Im Moment hat es eine Meldung: *Für ein installiertes Plugin oder eine Integration gibt es eine neue Version* (*Beispiel-Plugin: neue Version 1.2.0 verfügbar*). Sie kommt, wenn die Quelle die neue Version anbietet – zur nächsten vollen Stunde, nicht zu deiner Uhrzeit – und nach drei Tagen noch einmal, solange du nicht aktualisiert hast.

### Wenn nichts ankommt
1. Tippe auf **Test senden**. Es ist grau, solange kein Gerät (oder kein Benachrichtigungsdienst) eingerichtet ist. Kommt der Test an, ist der Weg in Ordnung, und der Grund liegt in deiner Auswahl (Punkte 4 bis 6).
2. Die Karte sagt **Braucht ein Konto: lege zuerst einen Benutzer an**: Benachrichtigungen gehören zu einer Person mit Konto. Lege unter *Einstellungen → Benutzer → Konto & Login* das erste Konto an ([Das erste Konto anlegen](#das-erste-konto-anlegen)) und öffne die App damit.
3. **Mit eigener Adresse**: *Auf diesem Gerät aktivieren* ist grau, bis die https-Adresse unter *Einstellungen → System* gespeichert ist. Öffne die App auf dem Gerät über diese Adresse. *Dieser Browser kann keine Benachrichtigungen empfangen*: nimm Safari, Chrome oder Edge. *Benachrichtigungen sind für diese Seite in den Browser-Einstellungen blockiert*: erlaube sie für die Seite in den Einstellungen des Browsers und tippe noch einmal auf *Auf diesem Gerät aktivieren*. Auf einem iPhone oder iPad muss die App über ihr Symbol auf dem Home-Bildschirm geöffnet werden. *Zu viele Geräte – entferne zuerst eins*: entferne ein altes Gerät mit dem Kreuz in der Liste.
4. **Innerhalb von Home Assistant**: Der Name muss ein Benachrichtigungsdienst sein, den es gibt – suche unter *Entwicklerwerkzeuge → Aktionen* nach `notify.mobile_app_...` und trage den Namen ohne `notify.` ein.
5. **Der Test kommt an, die Meldungen nicht**: Öffne den Reiter des Autos und schau nach – ist die Meldung *für dieses Auto* eingeschaltet? Bietet das Auto sie überhaupt an ([Nur, was ein Auto liefern kann](#nur-was-ein-auto-liefern-kann))? Über ein archiviertes Auto wird nichts gemeldet.
6. **Termine und Wartung** warten auf deine *Uhrzeit*, und ein Datum oder eine Aufgabe, die weiter weg ist als *Vor der Fälligkeit*, sagt noch nichts. Eine Stufe, die gemeldet wurde, wird nie noch einmal gemeldet.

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

## Zoomen auf dem Handy
Die Seiten bleiben bei 100 %: Mit zwei Fingern auseinanderziehen und zweimal tippen zoomt nichts, so verrutscht nichts aus Versehen - im Browser und in einer Web-App auf dem Home-Bildschirm. Wer zoomen möchte, schaltet *Zoomen erlauben* unter *Einstellungen → Benutzer → Persönliche Einstellungen* ein. Die Seite folgt sofort, und es gilt auch in Web-Apps, die schon auf dem Home-Bildschirm liegen - du musst nichts neu einrichten. Mit einem Port gehört die Wahl nur dir, sonst ist es eine Einstellung für alle.

- Die Anmeldeseite lässt sich immer zoomen.
- Die Lupe des Handys selbst funktioniert weiter (iPhone: *Einstellungen → Bedienungshilfen → Zoom*; Android: *Einstellungen → Bedienungshilfen → Vergrößerung*), ebenso die Chrome-Einstellung unter Android, die das Zoomen auf jeder Seite erzwingt (*Einstellungen → Bedienungshilfen*).
- Die Karten behalten ihre eigenen Zoom-Knöpfe.

## Der Reiter System, Karte für Karte
*Einstellungen → System* enthält, was für **jedes Auto und jede Person** gleich ist. Innerhalb von Home Assistant darf es jeder ändern, der die App öffnet, beim Direktzugriff (ein Port oder eine eigene Adresse) jeder Angemeldete - bei eingeschalteter *Rechteverwaltung* auf beiden Wegen nur ein Administrator. Eine Karte speichert sofort (es gibt kein *Speichern*), außer sie hat einen eigenen Knopf.

- **System** (die Kacheln oben), **Region**, **Updates**, **Sensoren in Home Assistant**, **Navigations-App**, **Online-Dienste** und **Neuinstallation des Systems** - weiter unten.
- **Design** - die Farben der ganzen App. Ein Auto kann ein eigenes haben (*Einstellungen → Auto*), und mit einem Port jede Person (*Einstellungen → Benutzer → Persönliche Einstellungen*); *Wie das System* folgt diesem.
- **MCP-Zugriff** - [MCP-Zugriff](mcp.de.md).
- **Außerhalb von Home Assistant erreichbar** - der Port und die https-Adresse der App: [Handy und Zugriff von außen](web-app.de.md).
- **Kalender zum Abonnieren** - [Termine in deinem Kalender](#ein-kalender-der-sich-selbst-aktualisiert).
- **Schutz der Anmeldung** - [Gesperrte Anmeldungen](#gesperrte-anmeldungen).
- **Diagnose** - ein Bericht zum Finden von Fehlern: [Diagnose](diagnosis.de.md).
- **Datenbank aufräumen** - [was geht und was bleibt](#datenbank-aufräumen).
- **Sicherung & Wiederherstellung** - eine .zip mit allem dieses Servers: [Sicherungen](backup.de.md#2-system-sicherung-alles).

### Die Kacheln oben
Die Version, die Größe der Daten, die Zahl der Autos und Einträge und ob Home Assistant und MQTT verbunden sind.

### Region
Alles, was davon abhängt, wo du lebst. Es gilt für die ganze App.

- **Sprache** - Englisch, Deutsch oder Polnisch (weitere Sprachen sind Dateien: [Übersetzen](translating.de.md)). Die Seite lädt neu.
- **Land** - bestimmt die Regel der Hauptuntersuchung (wann die erste fällig ist, wie oft die nächsten) und die Region der Notfallkarte. *Automatisch* ist das Land von Home Assistant, ohne es das Land der Sprache. Die Bezeichnung eines Termins bleibt allgemein (*HU / MOT / TÜV*). Hat ein Land keine Regel, wird kein Datum geschätzt.
- **Datum** - die Reihenfolge von Tag, Monat und Jahr, oder *Automatisch* (die übliche Reihenfolge der Sprache). **Uhrzeit** - 24 oder 12 Stunden, oder *Automatisch*.
- **Zeitzone** - *Automatisch* ist die Zeitzone von Home Assistant; Sommer- und Winterzeit folgen von selbst. Die Zeile darunter zeigt die Zeit, wie die App sie jetzt hat.
- **Einheiten** - *Metrisch* (km, L, °C), *US* (mi, gal, °F) oder *UK* (mi, gal, °C) und die **Währung**. Alles wird in Kilometern, Litern und schlichten Zahlen **gespeichert** und nur in deinen Einheiten *angezeigt* - du kannst also jederzeit umstellen, ohne etwas umzurechnen oder zu verlieren.

### Updates
Die tägliche Suche nach Updates ist von Anfang an eingeschaltet; der Schalter stellt sie ab.

- **Car Assistant und Quellen auf Updates prüfen** schaut einmal am Tag nach: eine kleine öffentliche Datei mit der neuesten Versionsnummer von Car Assistant und deine Quellen, ob ein Plugin oder eine Integration eine neue Version hat ([Quellen und Pakete](sources.de.md)).
- **Gefundene Updates automatisch installieren** (von Anfang an aus, zu sehen solange die Suche an ist) installiert nach jeder Suche die Updates von Plugins und Integrationen. Eine neue Version, die mehr verlangt – ein anderes Programm oder Pakete, Adressen, Dateien oder Felder –, wartet auf dein *Aktualisieren*. Car Assistant selbst wird so nie installiert.
- **Updates suchen** macht beides sofort.
- **Updates installieren** (erscheint nur, wenn ein Plugin oder eine Integration eines hat) aktualisiert alle nacheinander, für jedes Auto. Änderungshinweise werden dabei nicht gezeigt. Ein neueres Car Assistant kommt zuletzt: Erst wenn alle Pakete aktualisiert und eingerichtet sind, bittet die App Home Assistant, es zu installieren, mit einer Sicherung der App davor. Die App startet neu und die Seite kommt von selbst wieder. Schlägt ein Paket fehl, bleibt die App unangetastet.

Die Kästen über den Knöpfen nennen die neueste bekannte Version, wann zuletzt nachgesehen wurde und welche Pakete ein Update haben. Der Punkt am Fuß der Seitenleiste wird gelb, wenn etwas neu ist (siehe [Navigation](#navigation)). Ein Paket, das eine Quelle zum ersten Mal anbietet – etwa eine neue Integration –, steht dort ebenfalls (*Neu: 1 Paket*), bis du den Reiter *Hinzufügen* öffnest; was beim Start schon angeboten wird, ist keine Neuigkeit, und ein Paket, das ein neueres Car Assistant braucht (`min_app`), wird erst gemeldet, wenn deines neu genug ist. Die Kopie der Standard-Quelle, die mit der App kam, braucht keine Verbindung; jede andere Quelle wird einmal am Tag gelesen, solange der Schalter an ist. Car Assistant selbst lässt sich auch in Home Assistant aktualisieren, wie jede App.

### Sensoren in Home Assistant
**Optional.** Jedes Auto wird in Home Assistant ein Gerät mit Sensoren (Kilometerstand, Füllstand, nächster Termin, Kosten ...) für deine Dashboards und Automationen. Es braucht einen MQTT-Broker - in Home Assistant die App *Mosquitto broker*.

1. Schalte *Sensoren in Home Assistant anlegen* ein.
2. Lass *MQTT von Home Assistant verwenden* an: Der Broker wird von selbst gefunden, und die Zeile sagt *Es wird der Broker von Home Assistant benutzt (automatisch)*. Sagt sie, dass keiner gefunden wurde, installiere die App *Mosquitto broker* in Home Assistant - oder schalte die Auswahl aus und trage deinen **eigenen Broker** ein: Die Adresse allein reicht (`192.168.1.5` oder `mqtt://192.168.1.5:1883`); Port 8883 oder `mqtts://` ist verschlüsselt; ohne Anmeldung lässt du Benutzer und Passwort leer.
3. *Was gesendet wird* (Klappe) wählt die Gruppen: Werte vom Auto, Wartung und Termine, Verbrauch und Tankkosten, mehr Statistiken, den Standort (Karte, Ort, Straße). Gesendet wird nur, was die App wirklich kennt; eine Gruppe, die du ausschaltest, verschwindet wieder aus Home Assistant, und ihre Werte werden vom Broker genommen (die Nachrichten dort sind „retained“, deshalb werden sie durch leere ersetzt).
4. *Benachrichtigungen als Sensor* gibt jedem Auto den Sensor *Letzte Benachrichtigung* - siehe [Benachrichtigungen](#ohne-push-über-home-assistant).

**Türen, Fenster, Lichter und eigene Werte:** Neben *Türen*, *Fenster* und *Lichter* (offen bzw. an, sobald irgendeines es ist) gibt es jede Tür, jedes Fenster und jedes Licht einzeln, sobald das Auto es meldet. Auch die eigenen Werte der Plugins werden Sensoren, benannt wie auf der Kachel *Fahrzeugdaten*; sie gehören zur Gruppe *Werte vom Auto* und verschwinden wieder, wenn ihr Plugin entfernt oder angehalten wird.

**Was bei einem neuen Auto eingeschaltet ist.** Damit ein Auto Home Assistant nicht mit hundert Einträgen füllt, zeigt ein neu angelegtes Auto eine kurze Liste: *Position*, *Letzte Fahrt* (von → nach), *Kilometerstand*, *Tankfüllung*, *Reichweite*, *Verriegelung*, *Türen*, *Fenster*, *Zündung* und *Alarmanlage*, und unter *Diagnose* *Aufmerksamkeit*, *Warnungen*, *Tage bis zum Service*, *Tage bis zur HU*, *12-V-Batterie* und *12-V-Batterie Ladezustand*. Ein Auto mit Stecker bekommt dazu *Batterie*, *Lädt*, *Angesteckt* und *Elektrische Reichweite*; *Letzte Benachrichtigung* folgt ihrem eigenen Schalter. Da ist nur, was die App wirklich kennt. Alles Weitere, auch die eigenen Werte der Plugins, ist ebenfalls da, aber ausgeschaltet: Öffne das Auto unter *Einstellungen → Geräte & Dienste → MQTT*, öffne seine deaktivierten Entitäten und schalte ein, was du brauchst. **Autos, die schon da waren, behalten, was sie hatten**: Bei ihnen wird nichts ausgeschaltet.

**Wo das Auto ist:** Ist *Standort* aus, geht nichts hinaus, was sagt, wo dein Auto ist: nicht das Auto auf der Karte, nicht *Ort* und *Straße*, nicht Start- und Zielort der letzten Fahrt, nicht der Ort in *Fahrt beendet* beim Sensor *Letzte Benachrichtigung*, und kein eigener Wert eines Plugins, der wie ein Ort heißt oder die Stadt oder Straße enthält, in der das Auto ist. Die Geschwindigkeit bleibt bei den Werten vom Auto. Die FIN wird nie gesendet. *Adresse des Diagnose-Steckers* (`car.diag.address`, die Adresse des Steckers in deinem Netz) wird wie jeder andere Wert des Autos gesendet; sie gehört zu den Werten vom Auto, und wer deinen Broker lesen kann, kann sie lesen.

**Wann Werte den Broker verlassen:** Schaltest du eine Gruppe, *Letzte Benachrichtigung*, ein Auto (archiviert oder gelöscht) oder die Sensoren insgesamt ab, werden die gespeicherten Nachrichten geleert. Dafür braucht es in dem Moment eine Verbindung: Löschst du ein Auto oder schaltest die Sensoren ab, während der Broker nicht erreichbar ist, bleiben die alten Nachrichten dort; lösche sie dann am Broker.

Die Namen der Sensoren folgen der Sprache der App (Englisch, Deutsch, Polnisch, Französisch). Entitäts-IDs, die Home Assistant schon vergeben hat, bleiben.

**Ein Auto mit zwei Energien:** Die Sensoren der zweiten Energie heißen nach dem, was sie ist (*Ø Verbrauch Strom*, *Tankkosten Strom gesamt*; das Gas eines Autos mit Benzin und Gas behält *… Gas*). Ist die Gruppe Statistik eingeschaltet, kommen auch *Letzter Verbrauch Gas*, *Kosten je 100 km Gas* und *Tankkosten Gas gesamt* dazu. *Elektrische Reichweite* und *Stromverbrauch (Auto)* kommen, wenn das Auto sie meldet. Die Sensoren *Letzte Tankung* und *Menge der letzten Tankung* meinen immer den ersten Kraftstoff.

*Prüfen und warten* (Klappe) hat vier Helfer, jeder mit seiner Erklärung neben dem Knopf:

- *Home Assistant prüfen* schickt eine Testnachricht, sieht nach, ob sie angekommen ist, und zeigt die Entitäts-IDs, die Home Assistant den Sensoren gegeben hat.
- *Neu senden* schickt alle Sensoren noch einmal.
- *Neu einlesen* liest die Live-Werte des [Home-Assistant-Plugins](home-assistant.de.md) jetzt noch einmal.
- *Sensoren neu aufbauen* nimmt alle Sensoren aus Home Assistant und legt sie neu an. **Vorsicht:** Home Assistant bildet **neue Entitäts-IDs**, der Verlauf der alten und jede Automation, die ihre IDs nutzt, gehen verloren. Ein Auto, das du umbenennst, wird von selbst neu aufgebaut.

### Navigations-App
Wohin ein Ziel geht, wenn du *Route starten* drückst - auf der Karte, an einer Tankstelle, an einem Ladepunkt: *Automatisch* (das Plugin des Autos, wenn es navigiert; sonst Google Maps) oder eine der Apps der Liste. Jede Person kann unter *Einstellungen → Benutzer → Persönliche Einstellungen* ihre eigene wählen; diese Karte gilt für alle, die das nicht getan haben.

### Online-Dienste
**Aus, bis du sie einschaltest** - nichts auf dieser Karte wird von selbst aus dem Internet geladen (die tägliche Suche nach Updates hat ihren eigenen Schalter, unter *Updates*).

- **Karten und Tankpreise aus dem Internet laden** lädt die Kartenkacheln von OpenStreetMap, den Wechselkurs für einen Betrag in anderer Währung und in Polen den amtlichen Höchstpreis. Karte und Tankseite fragen einmal, solange du nicht geantwortet hast.
- **Adresse für Ortsnamen** (optional) ist ein Nominatim-kompatibler Server (https), der auch die Straße des Autos liefert; leer heißt nur die Offline-Liste der Städte.
- **Google-Suche neben den Fahrzeugfeldern anbieten** setzt einen Link zur Websuche in Felder, die man selten auswendig kennt (eine Lupe rechts im Feld).

Die Einstellungen der Spritpreise sind auf der Tanken-Seite, hinter dem Zahnrad.

### Datenbank aufräumen

**Jetzt aufräumen** entfernt, was niemand mehr braucht - Spuren entfernter Plugins und Signale, Protokollzeilen, deren Zeit um ist - und macht die Datenbankdatei kleiner. Die Karte zeigt danach, wie groß sie vorher und nachher war und was entfernt wurde. Autos, Fahrten, Tankeinträge, Dokumente und Einstellungen bleiben.

- **Jede Woche aufräumen** (von Anfang an an) macht dasselbe von selbst im Hintergrund.
- **Auch alte Signale entfernen** erscheint nur, wenn es freie Signale gibt, die seit 30 Tagen nicht kamen und die kein Plugin nennt. Sie werden nur entfernt, wenn du das ankreuzt.

### Neuinstallation des Systems
*Neuinstallation des Systems* löscht **alle Daten dieser App endgültig** und beginnt wie neu. **Lade vorher eine Sicherung herunter** (*Sicherung & Wiederherstellung*, direkt darüber). Tippe dann `RESET` und drücke *Alles löschen*; der Browser fragt noch einmal nach.

## Termine in deinem Kalender

### Ein Termin
Der kleine Kalender-Knopf an einem Termin gibt eine `.ics`-Datei mit allem, was die App darüber weiß: das Auto mit Kennzeichen, die Art, der Tag (ein Termin, der nur einen Monat nennt, ist der letzte Tag dieses Monats - der Text sagt es), ob er erledigt ist, und deine Notizen - mit zwei Erinnerungen, 14 Tage und einen Tag vorher, um 9:00 Uhr. Öffne sie auf dem Handy oder dem Computer, und Apple Kalender, Google Kalender, Outlook oder ein anderer Kalender bietet an, sie hinzuzufügen (Google Kalender im Web: *Einstellungen → Importieren*). Der Termin behält in der Datei seine Identität: Fügst du ihn nach einer Änderung noch einmal hinzu, wird der Eintrag aktualisiert, statt dass ein zweiter entsteht. Der Knopf oben auf der Seite lädt alle offenen Termine des Autos herunter.

Ein wiederkehrender Termin trägt seine Regel (`RRULE`), damit die Kalender-App auch die folgenden Termine zeigt - aber nur dort, wo die Regel dasselbe sagt wie die App: gezählt vom geplanten Rhythmus (nicht ab dem Tag des Erledigens), ein Tag (nicht nur ein Monat) und bei Monaten und Jahren kein Tag nach dem 28. (ein kürzerer Monat hat ihn nicht). Sonst enthält die Datei den einen offenen Termin, und der nächste kommt mit dem nächsten Herunterladen oder der nächsten Aktualisierung. Die Kalender-App wiederholt so einen Eintrag von selbst: Abhaken in Car Assistant ändert einen Eintrag nicht, den du schon hinzugefügt hast.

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

**Auch ein Eintrag wird ganz gelöscht:** Er nimmt alles mit, was für ihn entstanden ist – das Papier, aus dem er gebucht wurde, bei einer Ladung den Ladevorgang, den das Auto dazu gemessen hat (mit seiner Leistungskurve), bei einer Fahrt die Positionen, aus denen sie entstand, und bei Fixkosten alle Termine des Vertrags; eine in *Dateien* gelöschte Datei nimmt ihr Papier mit. Nichts bleibt unsichtbar zurück, und nichts kommt von allein wieder.

## Optionale Dienste (standardmäßig aus)
Abgesehen von der täglichen Suche nach Updates (*Einstellungen → System → Updates*, standardmäßig an) verlässt nichts deinen Server, wenn du es nicht unter *Einstellungen* einschaltest:

- **Karten und Tankpreise aus dem Internet laden** (*System → Online-Dienste*): zeigt die Standort-Karte mit OpenStreetMap-Kacheln, über die App geladen, sucht Adressen und Tankstellen und holt Wechselkurse und in Polen den amtlichen Höchstpreis. Es ist aus, bis du es erlaubst.
- **Ortsnamen**: Sie kommen aus einer Offline-Liste der Städte der Welt und brauchen kein Internet. Eine Adresse für Ortsnamen (ein Nominatim-kompatibler Server, nur https) ist optional: Sie wird nur gefragt, solange das Laden aus dem Internet erlaubt ist, benennt Orte genauer und liefert auch die Straße des Autos.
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
