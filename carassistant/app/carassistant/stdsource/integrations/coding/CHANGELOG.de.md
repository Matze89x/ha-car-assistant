## 10 - 2026-12-20
### Geändert
- **Die Zeilen unter „Bietet an“** auf der Paketseite sprechen auch Deutsch, Polnisch und Französisch.

## 9 - 2026-12-15
### Neu
- **Französisch**: Name, Beschreibung und jede Beschriftung und jeder Hinweis der Seiten sprechen Französisch, wenn die App es tut.

## 8 - 2026-12-09
### Neu
- **Polnisch**: Name, Beschreibung und jede Beschriftung und jeder Hinweis der Seiten (Steuergeräte, Untergeräte, Auslesungen, Verlauf) sprechen Polnisch, wenn die App es tut.

## 7 - 2026-12-02
### Neu
- Ein **Import**-Knopf für die Logs eines Diagnoseprogramms: Lege das Log in das Fenster (hineinziehen oder auswählen), und Car Assistant erkennt selbst, was es ist – ein Scan aller Steuergeräte oder ein Log von Codierungs- und Anpassungsänderungen – und füllt die Steuergeräte, ihre Untergeräte, die Auslesungen und den Verlauf. Geschrieben wird erst, wenn du alles durchgesehen hast. Ein Log, das es noch nicht kennt, kommt mit einer vorbereiteten Notiz für das Projekt, damit dafür ein Leser gebaut werden kann.
- Mehr an jedem Steuergerät: **Seriennummer**, **Datensatz**, **Betriebsnummer** und **Gelesen am** (der Tag der letzten Auslesung).
- Eine Seite **Untergeräte**: die Teile eines Steuergeräts, die eine eigene Codierung haben (Werkswert und aktueller Wert wie beim Steuergerät).
- Eine Seite **Auslesungen**: jeder Scan des Autos mit Tag, Werkzeug, Kilometerstand, Batteriespannung und den gefundenen Fehlercodes.
### Geändert
- Die Hilfe des Adressfelds nennt Beispiele, die zu jeder Marke passen (09, 09-01, 7D0).
- Das Formular für ein neues Steuergerät und **Daten bearbeiten** sind aufgeräumter: die Felder stehen in fünf kleinen Fenstern (Steuergerät, Teilenummern und Daten, Zuletzt ausgelesen, Codierung, Notizen und Zugang), nie mehr als zwei Spalten breit, auf einem kleinen Handy eine Spalte.
- Die Suchfelder auf den Seiten sind weg; die Liste der Steuergeräte behält **Nur geänderte**.

## 6 - 2026-11-25
### Geändert
- Der Wert, der einmal geschrieben wird, heißt jetzt **Werks-Codierung** (vorher *Original-Codierung*): das Feld und der Knopf **Neu = Werk**, der den Werkswert in die aktuelle Codierung setzt (gespeichert wird mit *Speichern*).

## 5 - 2026-11-25
### Neu
- Ein **Zugangscode** für jedes Steuergerät (sein Anmelde- oder Entsperrcode). Er bleibt verborgen, bis du *Anzeigen* drückst.
- Ein **Verlauf** der Änderungen auf einer eigenen Seite: Datum, Steuergerät, was geändert wurde, alter und neuer Wert und eine Notiz – das Neueste zuerst, mit Suche.

## 4 - 2026-11-17
### Geändert
- Jedes Steuergerät ist eine **aufklappbare Zeile** (Adress-Plakette, Name, geänderte Bytes). Die Bytes, der neue Wert und die Notizen werden gleich in der Zeile bearbeitet.
- Ein Knopf setzt den ersten Wert wieder in die aktuelle Codierung.

## 3 - 2026-11-16
### Neu
- Das Paket sagt, was es tut und welche Schnittstellen es anbietet: Ein Plugin, das das Auto ausliest, kann Steuergeräte über die Plugin-API **lesen, anlegen, ändern und löschen**. Ein Feld, das einmal geschrieben wird, behält seinen ersten Wert.

## 2 - 2026-11-15
### Neu
- Eine **Suche** über die Steuergeräte.

## 1 - 2026-11-15
- Die erste Version: zu jedem Steuergerät des Autos der Originalwert (festgehalten, sobald er geschrieben ist) neben dem aktuellen, geänderte Bytes markiert, und Notizen.
