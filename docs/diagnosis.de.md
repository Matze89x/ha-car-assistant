# Diagnose-Bericht

[🇬🇧 English](diagnosis.md) · 🇩🇪 Deutsch · [🇵🇱 Polski](diagnosis.pl.md)

Etwas geht nicht, und die Ursache liegt nicht auf der Hand: eine Fahrt, die nie entstand, ein Update-Balken, der stehen bleibt, eine Seite, die langsam ist, ein Plugin, das nicht mehr liest. Dafür ist die **Diagnose** da. Solange sie eingeschaltet ist, notiert Car Assistant - in einer eigenen Datei - was in die App **hinein und aus ihr heraus** geht, als kurze Einträge. Willst du wissen, was passiert ist, baust du einen **Bericht** der letzten 15 Minuten bis 48 Stunden, **siehst ihn dir an** und lädst ihn als Textdatei herunter. Nichts verlässt die App von selbst.

Sie ist *von Anfang an anonym gebaut*: Keine Position, kein Name, kein Kennzeichen, keine Adresse, kein Schlüssel wird je notiert (siehe [So bleibt sie anonym](#so-bleibt-sie-anonym)). Einen solchen Bericht kannst du jemandem schicken, der dir hilft (ein Forum, ein Entwickler), ohne ihn vorher Zeile für Zeile lesen zu müssen - aber du kannst es, und die Seite zeigt dir genau den Text, den der Download enthält.

*Wo:* **Einstellungen → System → Diagnose** (der Schalter, der Zeitraum, *Ansehen*, *Herunterladen* und der Papierkorb, der das Aufgezeichnete löscht). Nur ein Administrator sieht sie. Verwechsle sie nicht mit dem Tab *Diagnose* der Seite *Sicherheit* (Knopf *Diagnose beginnen*): Der liest die Steuergeräte deines Autos nach Fehlercodes aus ([Sicherheit](guide.de.md#sicherheit)).

## Was aufgezeichnet wird

| Teil | Was notiert wird | Was nie notiert wird |
|---|---|---|
| **Seiten und Aufrufe** (was hereinkommt) | das *Muster* der Route (`/v/{vid}/fuel`), die Methode, der Status, wie lange es dauerte, wie viele Bytes hinausgingen, wie viele Arbeitsgänge auf der Datenbank es gab und wie lange sie dauerten, wie viele davon schrieben | die Adresse, wie sie gefragt wurde, die Abfrage-Zeichenfolge, Header, Cookies, der Inhalt, wer fragte |
| **Die Datenbank** | jeder Arbeitsgang, der langsam ist (über 250 ms), scheiterte oder gesperrt war, mit der *Stelle im Code*, die ihn wollte; und, je Stelle zusammengezählt, die Zahl, die Zeit und wie viele schrieben | welche Zeilen, welche Werte, die Worte eines Fehlers (nur seine Art: `OperationalError:locked`) |
| **Das Protokoll des Add-ons** | jede Warnung und jeder Fehler, einmal pro Minute (eine Wiederholung zählt nur), mit der Herkunft eines Fehlers (die letzten drei Stellen im Code) | - (der Text wird wie alles andere bereinigt, siehe unten) |
| **Plugins** | die Zeilen, die die *App* in das Protokoll eines Plugins schreibt (Lesungen, Läufe, Befehle, das Leben eines Dienstes), die Warnungen und Fehler, die ein Plugin schickt, und wie viele andere Zeilen es schickte | die Worte der Info- und Debug-Zeilen eines Plugins (nur gezählt) |
| **Fahrten** | für jeden Lauf von Positionen: wie viele, wie viele Minuten, wie lange nach dem vorigen, wer ihn abschloss (zehn ruhige Minuten oder die Zündung), und was daraus wurde - *Fahrt*, *weggelassen*, *Halt* oder *wartet* (ein Lauf, der seit einer halben Stunde nicht endet); und wenn die App eine Position besonders behandelt hat, eine Zeile *track: ...* (*rare*, *parked*, *late ignition*, *far start*) | jede Position, jeder Ort, jede Uhrzeit |
| **Updates** | die Schritte (Lesen, Laden, Prüfen, Speichern, Neustart) und wo ein Update stand | die Dateien des Pakets |
| **Was die App verlässt** | bei Anfragen an eine Quelle, an Home Assistant, an den Dienst eines Connectors oder bei der Suche nach einer neuen Version: welche Art Anfrage, der Host als *Markierung* (`github.com` bleibt, jeder andere Host wird zu `host-3dd4`), der Status, die Zeit, die Bytes | die Adresse, die Header, die Antwort |

## So bleibt sie anonym

Der Rekorder schreibt nie einen Ort: Die Fahrten sagen nur, *wie viele* Positionen und *wie weit*, nie *wo*. Was in einen Text gelangen kann - eine Zeile des Protokolls, eine Warnung mit einem Namen darin -, wird **beim Bau des Berichts noch einmal** bereinigt, mit dem, was die App über dich weiß:

* **Autos** heißen `car1`, `car2` ... (in der Reihenfolge ihrer Nummern); Name, Kennzeichen, FIN und Kurzname werden überall ersetzt, wo sie stehen. **Personen** heißen `user1` ...
* Die von dir gewählten **Entitäten** von Home Assistant, die Adresse der App von außen, die Werte, die du einem Plugin als Einstellungen gabst (Benutzernamen, Passwörter, E-Mail-Adressen ...) und die Namen von Orten, die die App nachschlug, werden ersetzt.
* An ihrer **Form**: Positionen (`52.52437`), E-Mail-Adressen, Web-Adressen (nur die Art des Hosts bleibt), Netzwerk-Nummern (IPv4 und IPv6), lange Schlüssel und Tokens (`Bearer ...`), eine FIN, ein Kennzeichen in der üblichen Schreibweise, jede Entität von Home Assistant (`sensor.etwas`), ein Pfad mit einem Benutzernamen und Zahlen ab sechs Stellen.
* Die Worte eines **Plugins** (es darf alles schreiben) verlieren zusätzlich jede Dezimalzahl und jede Zahl mit mehr als drei Stellen (`HTTP 401` und `nach 3 Versuchen` bleiben, `odometer 54321.7` wird zu `odometer #.#`).
* **Zeiten** werden vom Moment des Berichts zurückgezählt (`T-01:30:00` = vor 90 Minuten). Keine Uhrzeit und kein Datum steht darin.

Lesbar bleiben: die *Ids und Versionen von Paketen* (`demo-plugin 1.2.0`: sie sind öffentliche Namen), die Kraftstoffart eines Autos, die Namen der Routen der App und die Stellen im Code. Ein Wort, das keine Regel kennt, kann in einem freien Text immer durchrutschen - **sieh dir den Bericht also zuerst an**; dafür ist der Knopf *Ansehen* da.

## Der Schalter, und wie lange es aufbewahrt wird

* Im **Developer-Add-on** ist die Aufzeichnung von Anfang an **an**; im **Release** ist sie **aus**, bis du sie einschaltest. Deine eigene Wahl gilt immer.
* Einträge, die älter als **48 Stunden** sind, und alles über 200 000 Einträge hinaus, werden verworfen. *Aufgezeichnetes löschen* (der Papierkorb) entfernt die Datei sofort; ein **Zurücksetzen auf Werkseinstellungen** entfernt sie ebenfalls.
* Die Datei heißt `diag.db` und liegt im Datenordner der App - **nicht** in der Datenbank deiner Autos, also ist sie **nicht** Teil einer Sicherung und kann die Datenbank nicht bremsen.

## Ansehen, herunterladen

1. Wähle den **Zeitraum** (15 Minuten, 1, 3, 6, 12, 24 oder 48 Stunden) - je kürzer, desto kleiner der Bericht.
2. **Ansehen** öffnet die Seite mit dem Bericht; **Herunterladen** gibt `car-assistant-diagnosis.txt`.

Der Bericht wird gebaut, wenn du ihn willst, und nirgends aufbewahrt. Er hat diese Teile:

| Teil | Was er sagt |
|---|---|
| Kopf | die Version, der Zeitraum, wie viele Einträge, die Autos mit ihren Plugins, die Starts der App (ein Neustart zeigt sich hier) |
| Seiten und Aufrufe je Route | je Route: wie viele, wie viele Fehler (5xx, 4xx), der Median, das 95. Perzentil und die längste Zeit, Arbeitsgänge auf der Datenbank je Anfrage und wie viele Anfragen schrieben - die Routen mit der meisten Gesamtzeit zuerst - und die zehn langsamsten Anfragen |
| Datenbank | je Stelle im Code: Arbeitsgänge, Gesamt- und Durchschnittszeit, die längste, wie viele schrieben, wie viele scheiterten - und die langsamen oder gescheiterten einzeln |
| Warnungen und Fehler | gruppiert (derselbe Text mit anderen Zahlen zählt zusammen), mit erster und letzter Zeit und der Herkunft eines Fehlers |
| Plugins | je Auto und Plugin die Zahl der Zeilen nach Stufe und nach Schreiber, und die lesenswerten Zeilen |
| Fahrten | eine Zeile je Entscheidung: Positionen, Kilometer, Minuten, die Lücke davor, wer den Lauf abschloss, der Stand der Zündung; eine Zeile *track: ...*, wo die App eine Position besonders behandelt hat |
| Updates, was die App verlässt | die Schritte; je Art Anfrage und Host der Status, die Zahl, die Zeit |
| Zeitleiste | was nicht Routine ist, der Reihe nach, die neuesten 300 Zeilen |

## Was es kostet

Gemessen auf einem Rechner mit dem Demo-Auto, die Seiten eines Autos abwechselnd mit *aus* und *an*:

| | Aus | An |
|---|---|---|
| eine Stelle, die aufzeichnen könnte (eine Anfrage, ein Arbeitsgang auf der Datenbank) | ein Vergleich, etwa **0,1-0,4 µs** | ein Eintrag in einer Warteschlange, etwa **1,5 µs** |
| ein Arbeitsgang auf der Datenbank (für sich etwa 0,9 ms) | - | **etwa 19 µs mehr** (2 %) |
| eine Seite eines Autos (10-13 ms) | - | **etwa 0,07 ms mehr** (0,6 %) |
| Schreiben in die Datei | - | eine Transaktion alle **5 Sekunden**, etwa **4 µs je Eintrag**; ein Eintrag braucht etwa **86 Bytes** (200 000 Einträge sind höchstens etwa 17 MB) |

Die Einstellungsseite des Systems ist mit dem Schalter an etwas langsamer (etwa 1 ms): Sie zählt die Einträge für die Zeile *Einträge aufgezeichnet*. Ein langsamerer Rechner (ein Raspberry Pi) macht jede absolute Zahl größer, der Anteil bleibt etwa gleich. Weil das Schreiben gebündelt ist, wird die Speicherkarte alle paar Sekunden berührt, nicht bei jedem Eintrag.

Siehe auch: [Protokolle](logs.de.md) (das Protokoll des Add-ons und die Seiten *Protokoll* der Plugins - was die Diagnose dazu bringt, ist das ganze Bild an einer Stelle, bereinigt und gezählt).
