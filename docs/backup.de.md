# Sicherungen

[🇬🇧 English](backup.md) · 🇩🇪 Deutsch

Car Assistant hat zwei getrennte Sicherungen. Jede lässt sich einzeln anlegen und wiederherstellen.

## Zugangsdaten und die Passphrase

Eine Sicherungsdatei ist dazu gemacht, mitgenommen zu werden – auf ein anderes System, in einen Cloud-Ordner, zu einem Bekannten –, deshalb enthält sie **ohne Passphrase kein Geheimnis**: kein gemerktes Anbindungs-Token, kein Passwort eines Plugins, keinen Zugangsschlüssel einer Quelle, keinen Zugangscode einer Integrationsseite.

Mit einer **Passphrase** (mindestens 8 Zeichen, beim Sichern gewählt, nie gespeichert) liegen sie alle in einem Block der Datei, `secrets.enc`. Der Block ist mit einem Schlüssel verschlüsselt, der aus der Passphrase abgeleitet wird (scrypt mit frischem Zufallssalz), und beglaubigt: eine falsche Passphrase oder ein veränderter Block wird erkannt, und ohne die Passphrase liest ihn niemand. Die Passphrase wird in ein Formular getippt – sie ist nie Teil einer Adresse, eines Protokolls oder der Datei.

- Eine Datei mit Zugangsdaten fragt beim Wiederherstellen nach ihrer Passphrase. Eine falsche stoppt, bevor etwas angefasst wird. *Ohne die Zugangsdaten wiederherstellen* bringt alles andere zurück und lässt Tokens, Passwörter, Schlüssel und Codes leer.
- Eine vergessene Passphrase verliert nur die Zugangsdaten (Plugins neu einrichten, Passwörter neu eintragen); die Daten sind ohnehin in der Datei.
- Die Sicherheitskopie, die Car Assistant vor dem Ersetzen eines Autos oder des ganzen Systems anlegt, bleibt auf diesem System und hält ihre Zugangsdaten mit dem Schlüssel dieses Systems versiegelt: das Zurücknehmen eines Ersetzens braucht dort keine Passphrase.

## 1. Fahrzeug-Sicherung (ein Auto)

Das Dateiformat steht in [vehicle-file.de.md](vehicle-file.de.md) - es ist auch der Weg, ein Auto aus einem anderen Programm zu importieren.

**Du wählst, was mitkommt.** Das Auto und seine Listen sind immer dabei. Schalter entscheiden über die Dateien, das **Handbuch**, die **Fahrten**, den **Verlauf des Autos** (Ereignisse, Meldungen, Diagnose-Berichte, der Verlauf der Werte), die **Einstellungen des Autos** und die **Plugins, Integrationen und Anbindungen** (mit ihren Tokens; die Passphrase schützt ihre Passwörter und Schlüssel - ohne Plugins in der Datei gibt es gar keinen Block mit Geheimnissen). Die Datei sagt, welche Teile sie enthält (`parts` in `vehicle.json`; eine ältere Datei ohne den Schlüssel enthielt alles), und eine Wiederherstellung bringt zurück, was drin ist. Die Karte des Fahrzeugs in der Liste führt nur zu dieser Karte: es gibt einen Weg für eine Sicherung, nicht zwei.

*Einstellungen → Auto → Sichern & verwalten* lädt eine Zip mit allem, was **nur zu diesem Auto** gehört:

- das Fahrzeug und alle seine Listen (Service, Tanken und Laden, **Ladevorgänge**, Fahrten mit Strecke und Zusammenfassungen, Termine, Aufgaben, Reifen, Umbauten, Teile, Zähler, die **Dateien** der Seite [Dateien](files.de.md) mit ihren Ordnern, Fotos und Videos – der Schalter *Dateien mitnehmen* lässt die Dateien für eine kleine Sicherung weg), seine Live-Werte und die Ereignisse, Positionen und Signale, die seine Plugins gemeldet haben
- das **Handbuch** samt Seitenbildern, wenn es als Paket importiert wurde (siehe [manual-package.de.md](manual-package.de.md); die Bilder vergrößern die Datei, bis zur Grenze von 500 MB)
- **jede Einstellung dieses Autos** (Navigation, Home-Widgets, ausgeblendete Funktionen, der Strompreis zu Hause, ...)
- seine **Anbindungs-Token** (der Fingerabdruck, den der Server speichert – ein Plugin funktioniert danach mit seinem bisherigen Token weiter); mit Passphrase auch das gemerkte Token selbst, damit die Einrichtung es wieder anbieten kann
- seine **Integrationen und Plugins** mit ihren Einstellungen und Einträgen, **woher jedes kam** (seine Quelle, Version und Prüfsumme) und ob es lief – aber **nicht die Pakete selbst**; mit Passphrase auch die Passwörter der Plugins, die Zugangsschlüssel ihrer Quellen und die Zugangscodes der Integrationsseiten

*Fahrzeug hinzufügen → Fahrzeug aus einer Sicherung wiederherstellen* legt aus so einer Datei ein **neues** Fahrzeug an (gleicher Name bekommt eine Nummer); ein Auto, das schon da ist, wird ersetzt oder kopiert, wie du wählst. Hatte das Auto Pakete, die auf diesem System noch nicht installiert sind, listet die Seite sie mit ihren Quellen auf und fragt – **Pakete holen und einrichten** ist standardmäßig an, und dein Druck auf *Wiederherstellen* ist die Zustimmung:

- fehlende Quellen werden hinzugefügt (eine private Quelle mit ihrem Zugangsschlüssel aus dem Passphrase-Block) und gelesen; jedes Paket wird aus seiner Quelle installiert – ein Paket mit Dienst oder Dateien nur, wenn die Prüfsumme dessen, was die Quelle jetzt anbietet, zu dem passt, was ihr Index sagt, wie immer;
- was lief, wird wieder eingeschaltet, mit seinen Einstellungen und seinem Token;
- ein Dienst (oder die Dateien, die ein Paket herausgibt) wird **nur dann wieder freigegeben, wenn das Paket Byte für Byte das ist, das du früher freigegeben hast** – dieselbe Prüfsumme, dieselbe Beschreibung – und die Sicherung das in ihrem Passphrase-Block sagt; eine Datei ohne ihn oder ein inzwischen verändertes Paket wartet wie immer auf deine Freigabe auf seiner eigenen Seite;
- antwortet eine Quelle nicht oder bietet ein Paket nicht mehr an, bleibt dieses Paket *braucht das Paket* (Einstellungen und Token bleiben), und die Seite sagt es. Bei ausgeschaltetem Schalter starten alle **ausgeschaltet**, und ein fehlendes Paket wird unter Plugins / Integrationen angefordert (ein Knopf *Installieren*, wenn eine Quelle es anbietet, sonst die Adresse, die du unter *Quellen* eintragen musst);
- ein Token, das dieses System schon kennt (eine Kopie neben dem Original), wird nicht doppelt angelegt: richte das Plugin dann für ein neues neu ein.

## 2. System-Sicherung (alles)

*Einstellungen → System → Sichern* ist die ganze Datenbank mit allen Dateien: jedes Fahrzeug, die **Benutzer** und die Einstellungen. Mit Passphrase verlassen die Zugangsdaten der Datenbank – die gemerkten Tokens, die Passwörter der Plugins, die Zugangsschlüssel der Quellen, die Zugangscodes und der Push-Schlüssel – die Kopie und reisen im verschlüsselten Block mit; eine Wiederherstellung auf einem **anderen System** bringt sie dann zurück (mit dem Schlüssel jenes Systems versiegelt). Ohne bleiben sie mit dem Schlüssel dieses Systems versiegelt und sind anderswo nutzlos. Die Passwort-Prüfwerte aller Benutzer sind in beiden Fällen in der Datei: sicher aufbewahren. Das Wiederherstellen ersetzt alles (eine Sicherheitskopie des jetzigen Stands bleibt erhalten). Die **Dateien der installierten Pakete** (der Code eines Dienstes, die Dateien, die er herausgibt) sind nicht in der Sicherung – sie werden gleich nach einer Wiederherstellung erneut aus ihren Quellen geholt, aber nur, wenn es genau das installierte Paket ist; ein Paket, das sich an seiner Quelle geändert hat, ist ein Update, das du drückst, und bei einem Paket, dessen Quelle nicht antwortet, steht auf seiner Freigabeseite *Dateien erneut holen*.

### Die Kopie von vor einem Update

Wenn ein Update die Datenbank ändert (eine neue Version von Car Assistant bringt ein neues Schema), hebt Car Assistant zuerst eine **ganze Kopie der Datenbank, wie sie war,** neben ihr auf – die letzten zwei bleiben erhalten. Eine Migration wird ganz oder gar nicht angewendet, aber eine Migration, die durchläuft und trotzdem etwas Falsches tut, lässt sich von innen nicht zurücknehmen; die Kopie ist das, womit das Update begonnen hat. Die neueste wird unter *Einstellungen → System → Sicherung & Wiederherstellung → Kopie von vor dem letzten Update* zum Herunterladen angeboten (die Datei, wie sie war; die Zugangsdaten mit dem Schlüssel dieses Systems versiegelt – bewahre sie so sicher auf wie eine Sicherung). Eine neue Datenbank oder ein Update ohne Änderung an der Datenbank macht keine Kopie. Hat die Platte keinen Platz dafür, läuft das Update ohne eine weiter (das Protokoll sagt es).

## Große Dateien durch Home Assistant

Eine Sicherung, ein Handbuch oder ein Video kann größer als 16 MiB sein – eine System-Sicherung eines Autos mit vielen Fotos, Dokumenten und Videos erreicht leicht 300 MB. Die eigene Tür von Home Assistant für Add-ons (*Ingress*, das Feld in der Seitenleiste) liest einen Upload zuerst in den Speicher und **lehnt einen Inhalt über 16 MiB ab** (*Maximum request body size 16777216 exceeded*) – noch bevor die Anfrage bei Car Assistant ankommt. Das Add-on bittet den Supervisor deshalb, das Gesendete zu **streamen** (`ingress_stream: true` in seiner `config.yaml`): Der Upload kommt dann in Stücken an, nie als ein Block, und die Grenze von Home Assistant gilt nicht mehr. Das gilt ab der Version mit dieser Zeile (zuerst das Developer-Add-on); **aktualisiere das Add-on** (nicht nur neu starten), damit Home Assistant die neue Zeile liest.

Eine Sicherung wird auf dem Datenträger gebaut und von dort gesendet – nie als Ganzes im Arbeitsspeicher, auch eine große belastet einen kleinen Rechner nicht. Was schon gepackt ist (Fotos, Videos, PDF, Zips), wird nur abgelegt. Eine **System-Sicherung von mehr als 500 MB** (was eine Wiederherstellung lesen darf) wird mit einem Hinweis abgelehnt: Die Sicherung von Home Assistant selbst enthält den ganzen Datenordner, auch die Dateien der Seite *Dateien*.

- Car Assistant behält seine eigenen Grenzen, gezählt, während ein Inhalt ankommt (ein gestreamter hat keine `Content-Length`): eine Sicherung bis **500 MB**, ein Handbuch bis 60 MB, ein Video oder Foto bis 40 MB, ein Dokument bis 25 MB; ein Formular oder ein Aufruf eines Plugins ist von Natur aus klein (höchstens 8 MiB).
- Mit einem älteren Add-on, oder wenn eine Wiederherstellung trotzdem abgelehnt wird: öffne Car Assistant über den **Port**, den du in den *Netzwerk*-Einstellungen des Add-ons zuordnest (`http://<deine Adresse>:<Port>`, mit einem Konto – siehe [Installation](install.de.md)); dieser Weg geht nicht durch Ingress und hat keine Grenze von 16 MiB.
- Um **alles** zu einem anderen Home Assistant umzuziehen, ist die eigene Sicherung von Home Assistant am einfachsten: das Add-on wird mit gesichert (kalt), samt Daten.
- Speicher: Eine Wiederherstellung liest die Datei einmal in den Speicher – rechne die Größe der Datei als freien Speicher für die Dauer ein.

## Kompatibilität

Jede Sicherung trägt eine `format`-Nummer (jetzt **3**; die System-Sicherung dazu die Nummer ihres Datenbank-Schemas `schema`). **Ein neueres Car Assistant spielt jedes ältere Format ein** – ab sofort, nicht erst ab 1.0:

- die *goldenen Dateien* in [`tests/fixtures/backups/`](https://github.com/Matze89x/ha-car-assistant/blob/main/tests/fixtures/backups/README.md) – eine Sicherung jedes Formats, das es je gab, vom Code dieses Formats gemacht und nie verändert – spielt die Testsuite bei jeder Änderung ein; ein neues Format bringt seine goldene Datei zuerst mit, sonst scheitern die Tests;
- eine ältere Datenbank bringen die Migrationen auf den neuen Stand; der Leser ignoriert unbekannte Spalten und füllt fehlende mit ihrem Standardwert, kleine Änderungen machen eine alte Datei also nicht kaputt;
- eine Sicherung aus einer **neueren** App wird mit dem Hinweis abgelehnt, zu aktualisieren;
- nichts von einem Auto geht verloren, wenn die App wächst: jede Tabelle der Datenbank gehört entweder zur Fahrzeug-Sicherung oder steht in `vehiclebackup.py` als ausgelassen, mit Grund (Protokolle und Verkehrsansichten der Plugins, die Personen und Geräte des ganzen Systems) – für eine neue Tabelle, die in keiner Liste steht, scheitert ein Test –, und ebenso jede Einstellung, die der Code je Auto hält.

Was sich geändert hat: **Format 3** (0.7.3) – die Dateien der Seite [Dateien](files.de.md): die Tabellen `file_folders` und `file_items`, ihre Bytes als `files/explorer/<id>` und `with_files` (falsch, wenn die Dateien weggelassen wurden); die Dateien der alten Seite *Dokumente* kommen aus einer Sicherung eines älteren Formats als Dateien des Ordners *Documents* zurück; **Format 2** (0.5.37) – Ladevorgänge, Fahrtzusammenfassungen, Ereignisse, Positionen und Signale eines Autos, jede Einstellung eines Autos (der Strompreis zu Hause fehlte), woher jedes Paket kam, und der Block der Zugangsdaten; **Format 1** – das erste.

Die Demo-Autos der [Quellen-Repo](https://github.com/Matze89x/ha-car-assistant-sources) sind auf diese Weise gemachte Fahrzeug-Sicherungen (`tools/make_demo_vehicles.py`); zum Auffrischen: wiederherstellen, anpassen und die Sicherung neu herunterladen.
