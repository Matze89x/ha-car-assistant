# Dateien

[🇬🇧 English](files.md) · 🇩🇪 Deutsch

**Dateien** ist der Datenordner eines Autos: alles, was dazugehört, in Ordnern, die du selbst anlegst – Papiere, Fotos, Texte, die Logs und Scans eines Diagnosegeräts, Rechnungen, einfach alles. Es ist ein Reiter des Eintrags **Dokumente** unter *Weiteres* (neben dem Handbuch) und funktioniert wie der Dateimanager eines Computers.

## Etwas ablegen

- **Hochladen** (der runde Knopf im Seitenkopf) nimmt jede Art von Datei, auch mehrere auf einmal. Auf dem **Handy** bietet derselbe Knopf deine Fotomediathek, *Foto oder Video aufnehmen* und die Dateien-App an.
- **Foto aufnehmen** (der Kamera-Knopf, auf Handy und Tablet) öffnet gleich die Kamera; das Foto wird als *Foto 2026-12-01 10-15-30.jpg* – ein Name mit Tag und Uhrzeit – im geöffneten Ordner gespeichert.
- **Dateien ablegen:** zieh sie vom Computer auf die Seite. Ein abgelegter **Ordner** behält seine Form: seine Ordner werden angelegt, die Dateien kommen dorthin, wo sie waren. *Ordner hochladen* (am Computer) tut dasselbe.
- Ein Name, den es schon gibt, wird nicht überschrieben: die neue Datei heißt *Name (2).endung*.
- Eine Datei darf bis zu 500 MB groß sein; ein Upload, der den Datenträger füllen würde, wird abgelehnt (256 MB bleiben immer frei).

## Ordner und Ordnung

*Neuer Ordner* legt einen Ordner im geöffneten an; der Pfad über der Liste führt zurück (ein langer Pfad scrollt zur Seite). Ordner stehen zuerst, dann die Dateien, jeweils nach Name.

- **Umbenennen, verschieben, löschen:** auf einem breiten Bildschirm hat jede Zeile eigene Knöpfe (herunterladen, umbenennen, verschieben, löschen); auf dem Handy öffnen die drei Punkte dieselben Möglichkeiten. Hake Zeilen an für die Leiste über der Liste – *Als Zip*, *Verschieben nach*, *Umbenennen* (eine Zeile) und *Löschen*. Ein Rechtsklick auf eine Zeile öffnet die Möglichkeiten ebenfalls.
- **Verschieben:** zieh eine Zeile auf einen Ordner (oder auf einen Teil des Pfads) oder nimm *Verschieben nach*, das alle Ordner auflistet. Ein Ordner geht nie in sich selbst.
- **Löschen** fragt vorher; ein Ordner wird mit allem darin gelöscht.
- Ein Name hat kein `/ \ : * ? " < > |` (sie werden zu `_`), und ein Ordner liegt höchstens 12 Ebenen tief.

## Öffnen und herunterladen

Ein Klick auf eine Datei öffnet sie **in der App** – du verlässt sie nie: Bilder (auch die HEIC-Fotos eines iPhones, wo der Browser sie zeigen kann), PDF, einfacher Text (ein Log oder eine CSV; die Windows-Codepage von Diagnosegeräten wird verstanden), Video und Ton. Die Pfeile (oder die Pfeiltasten oder ein Wischen) gehen zur Datei davor und danach. Alles andere zeigt eine Karte mit dem Download. Der Knopf **Herunterladen** steht immer im Kopf der Ansicht; *In neuem Tab öffnen* daneben.

Auf einem iPhone lässt sich ein PDF nicht in einer Seite zeigen (es erschiene nur die erste Seite); dort bietet die Ansicht stattdessen *In neuem Tab öffnen* und *Herunterladen* an.

Eine Datei wird von der App **nie ausgeführt**: Der Browser zeigt nur Bilder, PDF, einfachen Text, Video und Ton; eine Webseite, eine Vektorgrafik oder alles andere ist immer ein Download – eine hochgeladene Datei kann in der App also nichts anrichten.

## Zip

Hake Zeilen an und tippe auf *Als Zip*, oder nimm den Download-Knopf einer Ordnerzeile: Das Zip entsteht beim Senden (keine Kopie auf dem Datenträger), auch ein Auto mit Gigabytes geht. Hake *alle* an für alles des Autos.

## Wer sieht es

Dateien gehören zum **Auto**, nicht zu einer Person: Alle, die das Auto öffnen dürfen, sehen und ändern dieselben Dateien, wie den Rest seiner Daten. Es gibt keine Links zum Teilen – eine Datei kann nur öffnen, wer angemeldet ist (oder über Home Assistant kommt). Eigene Ordner je Person können später mit der Benutzerebene kommen.

## Sicherung

Die Sicherung eines Autos (*Einstellungen → Auto → Sichern und verwalten*) nimmt die Dateien mit – der Schalter *Dateien mitnehmen* schaltet das für eine kleine Sicherung ab. Ein Auto, dessen Dateien größer sind, als eine Sicherungsdatei sein darf (500 MB), muss ohne sie gesichert werden: lade sie stattdessen von dieser Seite als Zip herunter. Eine Wiederherstellung einer Sicherung **ohne** Dateien rührt die vorhandenen Dateien nie an. Die Dateien liegen auch im Datenordner des Add-ons, also hat sie die Sicherung von Home Assistant selbst (siehe [Sicherungen](backup.de.md)).

## Was aus der Seite Dokumente wurde

Die Seite *Dokumente* gibt es nicht mehr. Beim Update ist jede Datei, die dort lag – Versicherung, Zulassung, Rechnungen –, in einen Ordner **Documents** hier gewandert (ein Papier mit eigenem Titel behält ihn als Dateinamen). Die **Rechnungen** bleiben eine eigene Funktion: *Kosten → Rechnungen* liest sie und bucht sie als Kosten; ihre Dateien liegen ebenfalls im Ordner **Documents**. Die Daten und Notizen der übrigen Papiere bleiben in der Datenbank erhalten, aber nichts zeigt sie mehr an.
