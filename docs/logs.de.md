# Die Protokolle

[🇬🇧 English](logs.md) · 🇩🇪 Deutsch

Car Assistant führt **zwei Protokolle**. Sie sagen Verschiedenes, und in jedem schaust du nach seiner eigenen Art von Ärger.

| | Das Protokoll des Add-ons | Die Seite *Protokoll* eines Plugins |
|---|---|---|
| **Wo** | Home Assistant: *Einstellungen → Apps → Car Assistant → Protokoll* (oder *Einstellungen → System → Protokolle*, dann die App wählen) | In der App: die Kachel eines Plugins → *Protokoll* |
| **Was es sagt** | Die App selbst: wie sie startet, was sie nicht erreicht, was schiefging - und eine Stufe tiefer, was sie tut | Was EIN Plugin für EIN Fahrzeug tut: Lesungen, Läufe, Befehle, Anmeldungen, das Leben seines Dienstes |
| **Wie viel** | Die Option `log_level` der App (Reiter *Konfiguration*, siehe unten) | Probleme immer; die Zeilen mit Einzelheiten nur, solange bei diesem Plugin *Debug-Protokolle schreiben* an ist (es schaltet sich nach 1, 3 oder 7 Tagen selbst aus) |
| **Aufbewahrt** | Von Home Assistant | Von der App: bis zu 1.000 Zeilen jedes Plugins, höchstens 7 Tage lang |

Auch die App schreibt ihre Nachrichten dorthin (Reiter *Alles*): zu jeder Benachrichtigung über das Auto, ob sie gesendet wurde, worum es ging, an welche Geräte mit welchem Ergebnis, der ganze Text (samt Orten) und wohin ein Antippen führt; ebenso, wann ein Tanken oder Laden erkannt wurde. Wer das Log des Autos sehen darf, liest sie mit. Das Protokoll des Add-ons in Home Assistant enthält Probleme, keine Nachrichten.

## Die Seite *Logdaten*

Die Seite liest sich alle paar Sekunden neu; der Schalter **Live** oben rechts hält das an (auf diesem Gerät gemerkt). Der Knopf *Logs* an einem Plugin führt auf dessen Reiter (`/v/<Auto>/log/<Plugin>`).

*Weiteres → Logdaten* (eine Seite je Auto) sammelt die Protokolle: *Alles* zusammen, oder je Plugin und Integration ein Reiter mit Debug-Schalter, Zeilen, Datenpunkten und Datenverkehr. *Alles* zeigt außerdem die Rohsignale des Autos (mit *Herunterladen* und *Leeren*) und ganz unten *Alle Logs leeren*. Jede Liste sagt, wie viele Zeilen es sind und wie viele behalten werden; wie viele Zeilen je Plugin und wie viele Tage wählst du unter *Einstellungen → Auto → Logdaten-Einstellungen* (je Auto für sich). Die Rohdaten eines Plugins stehen auf seiner Einstellungsseite. Wie oft die Plugins melden, wählst du einmal je Auto (*Einstellungen → Auto*); ein Plugin kann auf seiner Einstellungsseite einen eigenen bekommen.

## Die Stufen des Add-on-Protokolls

| `log_level` | Was du siehst |
|---|---|
| `error` | Nur Fehler: etwas ging kaputt - ein Durchlauf einer Aufgabe, der Dienst eines Plugins, der von selbst stehen blieb, eine Anmeldung, die scheiterte - mit den Einzelheiten, die ein Entwickler braucht. |
| `warning` (Standard) | Fehler und Warnungen: Home Assistant oder der MQTT-Broker ist nicht erreichbar, eine Benachrichtigung ging nicht hinaus, ein Plugin hat Ärger mit einer seiner Entitäten, eine Quelle oder ein Anbieter antwortete schlecht. Dieselbe Warnung steht in fünf Minuten einmal; die nächste sagt *repeated 12x in the last 6 min*. |
| `info` | Dazu, was die App tut: der Start, eine Datenbank, die weitergezogen ist, die Live-Verbindung zu Home Assistant, MQTT, das Lesen der Quellen, die Suche nach einer neueren Version, Sicherungen und die Zeilen, die die App für Plugins schreibt (eine Lesung begonnen, ein Befehl gesendet, eine Anmeldung, ein Dienst gestartet). |
| `debug` | Dazu eine Zeile für jede Seite, die aufgerufen wird (`GET /v/{vid}/fuel -> 200 (31 ms)`), und eine für jede Lieferung von Werten (`data from Home Assistant for vehicle 1: odometer_km: stored`). |

Ändere sie unter *Einstellungen → Apps → Car Assistant → Konfiguration*, speichere und starte die App neu. `info` und `debug` sind zum Suchen eines Problems da: Stell danach wieder auf `warning`. Eine App, die vor dieser Seite eingerichtet wurde, behält die Stufe, mit der sie gespeichert wurde (`error` war damals der Standard).

Eine Zeile sieht so aus (die Texte sind Englisch):

```text
2026-11-27 12:03:10 DEBUG   carassistant.http: GET /v/{vid}/fuel -> 200 (31 ms)
2026-11-27 12:03:11 DEBUG   carassistant.connectors: data from Home Assistant for vehicle 1: odometer_km: stored
2026-11-27 12:05:00 WARNING carassistant.plugins: [car 1] home-assistant: Home Assistant cannot be reached; trying again
```

Die Zeilen, die mit `[car 1] home-assistant` beginnen, sind die Zeilen, die die App auf die Seite *Protokoll* dieses Plugins schreibt - hier auch gesagt, damit ein Ort die ganze Geschichte erzählt. Was ein Plugin selbst sendet oder ausgibt, bleibt auf seiner eigenen Seite. Eine Ausnahme: *settings changed by the plugin* nennt, was das Plugin geschickt hat, und steht deshalb nur auf seiner Seite.

## Was nie darin steht

Das Add-on-Protokoll ist das, was Leute in ein Forum kopieren. Es ist deshalb so geschrieben, dass man es kopieren kann - auf jeder Stufe:

- **Keine Fahrgestellnummer (FIN).** Dort steht `***VIN***` - hier, im Protokoll, im Datenverkehr, in den Datenpunkten und im Verlauf eines Plugins. Die Seiten des Autos selbst zeigen sie.
- **Kein Token, Passwort oder Schlüssel.**
- **Kein Wert des Fahrzeugs** (Position, Kilometerstand, Tankstand ...): Eine Lieferung nennt die Felder und was aus jedem wurde (*stored*, *ignored*), nie die Zahlen.
- **Keine Adresse mit Nummern oder einem Token darin, keine Abfrage, kein Inhalt.** Eine Anfrage heißt nach dem *Muster* ihrer Route (`/v/{vid}/fuel`), nicht nach dem, was gefragt wurde. Die Prüfungen des Wächters und die Dateien der eigenen Stile und Skripte der App fehlen.
- **Kein Name einer Person.** Ein Befehl sagt, was gesendet wurde, nicht wer die Taste drückte - das steht auf der Seite *Protokoll* des Plugins.
- **Kein freier Text eines Plugins.** Was ein Plugin an die App sendet oder ausgibt, bleibt auf seiner eigenen Seite *Protokoll*.

Die Bibliotheken, die die App benutzt, kommen erst ab Warnung zu Wort, gleich welche Stufe gilt: `debug` zeigt die App und nicht ihre Teile.

Lies trotzdem, was du kopierst, bevor du es postest.

## Löschen, was ein Plugin hinterlassen hat

Ein Datenpunkt ohne Wert wird nicht gespeichert (eine Einstellung darf absichtlich leer sein); die wöchentliche Datenbank-Bereinigung entfernt leere, die ältere Versionen gespeichert haben.

*Leeren* am Fuß des Reiters eines Plugins auf der Seite *Logdaten* leert nach einer Rückfrage nur die Logzeilen dieses einen Plugins. Datenpunkte und Verkehr haben ihr eigenes *Leeren*; die Rohdaten leerst du auf der Einstellungsseite des Plugins.

## Fehler eines Plugins (ab 0.9.0)

Jeder Aufruf, den die Plugin-API ablehnt (falsches Feld, falscher Wert, ein Auto, zu dem der Schlüssel nicht gehört), und jedes Feld, das nicht gespeichert wird, weil ein anderes Plugin die Schnittstelle belegt hat, steht als **Warnung** im Protokoll dieses Plugins UND im Protokoll des Add-ons (Home Assistant), mit dem Grund. Dieselbe Meldung erscheint höchstens alle 10 Minuten, damit ein Auto, das alle paar Sekunden sendet, das Protokoll nicht überflutet. Ein Name, der ein offizieller Kanal ist oder ihn enthält, wird vorerst angenommen und genauso gemeldet (später wird er abgelehnt).
