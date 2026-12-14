## 6 - 2026-12-15
### Neu
- **Französisch**: Name und Beschreibung sprechen Französisch, wenn die App es tut.

## 5 - 2026-12-10
### Geändert
- **Reichere Diagnose-Scans**: Ein Steuergerät meldet jetzt mehrere Fehlercodes in einem Scan – neue (ausstehende), bestätigte, sporadische und alte, die nur noch im Speicher stehen – und über sechs Scans kommen sie, bleiben, tauchen ab und zu auf und verschwinden wieder. So ist jede Art von Fehlerfenster auf der Seite Sicherheit zu sehen, und das Archiv eines Steuergeräts füllt sich. Das Steuergerät Klima bleibt mit Absicht sauber. Eine App älter als 0.7.25 lässt den Scan weiterhin weg.

## 4 - 2026-12-09
### Neu
- **Diagnose-Scans**: Am Ende jeder sechsten Fahrt liefert das Auto über die normale Schnittstelle einen ausgedachten Scan (`POST /scan`) – die Steuergeräte, die antworten, und einen Fehlercode, der auftaucht, bleibt und wieder verschwindet. So hat die Seite Sicherheit etwas zu zeigen, und die Meldung bei einem neuen Fehlercode lässt sich ausprobieren. Ein Elektroauto hat einen Antrieb statt eines Motors. Eine App älter als 0.7.25 spielt die Fahrt wie bisher und lässt den Scan weg.

## 3 - 2026-12-09
### Neu
- **Polnisch**: Name und Beschreibung sprechen Polnisch, wenn die App es tut.

## 2 - 2026-11-16
### Neu
- Ein Icon, eine deutsche Übersetzung, eine Beschreibung dessen, was es tut, und die Liste der Schnittstellen, die es nutzt: Es sendet *Vehicle data* (Fahrzeugdaten) und liest *Control* (den Debug-Schalter).

## 1 - 2026-11-15
- Die erste Version: spielt für ein Demo-Auto eine erfundene Fahrt ab – es parkt, steigt ein, fährt (die Position bewegt sich, der Füllstand ändert sich), hält an und steigt aus, manchmal mit einer Störung – alle 5 Sekunden ein Bericht über die normale Schnittstelle, wie bei einem echten vernetzten Auto. *Start / Stop* auf seiner Kachel.
