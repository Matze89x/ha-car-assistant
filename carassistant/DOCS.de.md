# Car Assistant

[🇬🇧 English](DOCS.md) · 🇩🇪 Deutsch

**Drive · Log · Go** – das Logbuch und Dashboard deiner Autos, komplett lokal.

## Erste Schritte
1. Öffne **Car Assistant** in der Seitenleiste von Home Assistant. Dafür ist nichts einzurichten.
2. Lege dein erstes Auto an (oder wähle ein Demo-Auto - **Verbrenner**, **Elektro** oder **Hybrid** -, um dich mit erfundenen Daten umzusehen; jederzeit löschbar).
3. Arbeite die Liste *Los geht's* auf Home ab: Kilometerstand, Fahrzeugpass (scannen oder vervollständigen), erste Tankung, ein Service-Eintrag, ein Termin, Auto verbinden. Eine Zeile verschwindet für immer, sobald du sie einmal öffnest oder ihr Schritt erledigt ist.

Weitere Autos: *Einstellungen → Fahrzeuge → Fahrzeug hinzufügen*; oben erscheint dann das Menü **Auto wechseln**.

## Voraussetzungen
- Home Assistant OS oder Supervised mit **Supervisor 2024.01 oder neuer** (Home Assistant 2024.1 oder neuer) auf einem **64-Bit**-System (`aarch64` oder `amd64`).
- Ein aktueller Browser, weil die Seiten aktuelle Web-Funktionen nutzen: **iPhone / iPad / Mac ab iOS oder Safari 16.2**, **Android und Desktop ab Chrome / Edge 111**, **Firefox ab 121**. Ältere Versionen zeigen die Seiten kaputt (ein iPhone 7 oder älter bleibt bei iOS 15 oder niedriger: teilweise oder gar nicht). Web-Push-Benachrichtigungen auf dem iPhone brauchen iOS 16.4 und die App auf dem Home-Bildschirm.
- Einzelheiten und die Tabelle: [Systemvoraussetzungen](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/install.de.md#systemvoraussetzungen).

## Was sie kann
- **Je Auto:** Fahrzeugpass mit Ausstattung, Tanken oder Laden, Service, Termine, Aufgaben, Teile, Reifen, Umbauten, Dokumente, Fahrten mit Km-Zählern, das Handbuch, Fotos und Videos. Alles funktioniert für Verbrenner, Hybride und Elektroautos.
- **Schnell eintragen:** Tippe auf den Kilometerstand im Dashboard, um die Zahl zu tippen oder den Tacho zu fotografieren; *Beleg scannen* auf der Tank-Seite füllt eine Tankung aus einem Foto des Belegs (Datum, Tankstelle, Sorte, Menge, Preis, Betrag, Kilometerstand). Auf deinem eigenen Server gelesen, nie gespeichert, kein Plugin nötig. *Fahrzeugschein scannen* im Fahrzeugformular füllt die leeren Felder des Fahrzeugpasses aus einem Foto der Zulassungsbescheinigung - was schon eingetragen ist, bleibt.
- **Erinnerungen:** Wartung, Termine und eigene Erinnerungen; offene Punkte zeigen sich als Punkt auf dem Reiter. Benachrichtigungen kommen aufs Handy über deinen eigenen Home-Assistant-Notify-Dienst, je Benutzer. **Was angeboten wird:** Unter *Einstellungen → Benutzer → Benachrichtigungen* bietet ein Auto nur die Meldungen an, die es wirklich liefern kann - beurteilt nach dem, was seine Plugins und Entitäten gemeldet haben (keine Reifendruck-Meldung ohne Reifendrücke, keine Meldung für offene Türen ohne Türdaten); was du selbst einträgst (Wartung, Termine), ist immer da. **Wenig Tank / Batterie:** Den Stand legst du je Auto unter *Einstellungen → Benutzer → Benachrichtigungen* fest (in Prozent und / oder als Reichweite; leer = die gelbe Stufe des Autos). Du wirst **einmal** informiert, sobald das Auto einen Stand auf oder unter diesem Wert meldet, und erst wieder, wenn der Stand um einen Abstand darüber war (5 Prozentpunkte oder ein Fünftel der Reichweite) - zum Beispiel nach dem Tanken.
- **Plugins und Integrationen:** Ein Plugin verbindet etwas von außen (ein Auto, ein Cloud-Konto, einen Webdienst) über die Plugin-API; eine Integration fügt Seiten hinzu (zum Beispiel Coding-Werte oder eine Kraftstoff-Additiv-Erinnerung). Beide kommen aus *Quellen*: Die Standard-Quelle ist von Anfang an da, eigene kannst du hinzufügen. Gelesen werden sie von der täglichen Suche nach Updates (bis du sie abschaltest) und wenn du sie benutzt; von allein aktualisiert sich nichts, außer du schaltest das ein.
- **Einheiten und Währung:** eine Wahl für die ganze App unter *Einstellungen → System → Region* (km / Meilen, Liter / Gallonen, mpg, psi, jede Währung). Gespeichert wird in Basiseinheiten, du kannst also hin- und herschalten.
- **Sprachen:** Deutsch, Englisch, Polnisch und Französisch eingebaut; weitere Sprachen sind einfache Dateien.
- **Benachrichtigungen und Web-Apps je Auto:** *Einstellungen → Auto* schaltet Benachrichtigungen für das Gerät ein, das du benutzt; *Einstellungen → Benutzer* hat je Auto einen Startlink für eine Web-App auf dem Home-Bildschirm.
- **MCP-Zugriff für Claude:** *Einstellungen → System → MCP-Zugriff* (standardmäßig aus) lässt Claude deine Einträge lesen und, wenn du es erlaubst, korrigieren. Einrichtung: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/mcp.de.md
- **Backup:** ein Auto oder das ganze System, jeweils für sich.

## Konfiguration
Öffne die App (*Einstellungen → Apps → Car Assistant*) und den Reiter *Konfiguration*.

| Option | Bedeutung |
|---|---|
| `log_level` | Wie viel die App in ihr Protokoll schreibt (der Reiter *Protokoll* in Home Assistant). `warning` (Standard) = Fehler und Warnungen, `error` = nur Fehler, `info` dazu, was die App tut (Start, Verbindungen, Updates, Sicherungen, die Zeilen, die sie für Plugins schreibt), `debug` eine Zeile für jede Seitenanfrage und jede Lieferung von Werten - nie ein Wert, ein Token oder ein Name. `info` oder `debug` nur, um ein Problem zu finden, danach zurückstellen. [Mehr zu den Protokollen](https://matze89x.github.io/ha-car-assistant/de/logs.html) |
| `rights_reset` | Der Ausweg, wenn mit den Benutzerrechten etwas schiefgegangen ist: einschalten und neu starten. Einmalig sind alle wieder Administrator, *Rechteverwaltung* ist aus, und von außen kann sich nur noch der Besitzer von Home Assistant anmelden. Standard: aus; danach wieder ausschalten. |
| `mqtt_sensors` | Nicht mehr nötig - bleibt nur, damit bestehende Konfigurationen gültig bleiben. Die Sensoren in Home Assistant (MQTT) sind standardmäßig an, sobald ein Broker gefunden wird, und werden in der App geschaltet (*Einstellungen → System*). |
| `mqtt_host`, `mqtt_port`, `mqtt_user`, `mqtt_password` | Nur für einen eigenen Broker. Leer = der Broker von Home Assistant (zum Beispiel die Mosquitto-App), wird automatisch gefunden. |

Alles andere (Sprache, Einheiten, Benachrichtigungen, die externe Adresse, Spritpreise) stellst du in der App unter *Einstellungen* ein.

Wenn der Browser das Feld *Benutzername* mit einem alten Login füllt, leere es vor dem Speichern: Diese Seite zeichnet Home Assistant, die App kann die Autofüllung nicht abschalten.

## Wer kann Car Assistant erreichen
- **Über Home Assistant** (das Panel in der Seitenleiste): geht immer, nichts einzurichten, keine Anmeldung nötig. Wer das Panel dort öffnen kann, hat in Car Assistant die Rechte des Administrators - bis du *Rechteverwaltung* einschaltest (*Einstellungen → System → Benutzerverwaltung*): Beim ersten Einschalten ist jeder schon angelegte Benutzer Administrator, der Besitzer von Home Assistant ist es immer, und wer nicht angelegt ist, sieht kein Auto, bis ihm eins gegeben wird.
- **Direkt** (ein Browser auf `http://<Adresse von Home Assistant>:<Port>`, ein Reverse-Proxy, ein Tunnel, ein Handy): braucht einen **Port** und einen **Benutzer**.
  - **Port:** standardmäßig leer, das heißt kein Direktzugriff. Trage unter *Netzwerk* im Reiter *Konfiguration* einen beliebigen freien Port ein. Wird er schon von etwas anderem benutzt, startet die App nicht: Wähle einen anderen.
  - **Benutzer:** Lege deinen eigenen unter *Einstellungen → Benutzer* an (oder im kurzen Einrichtungsschritt nach dem ersten Auto), alle weiteren unter *Einstellungen → System → Benutzerverwaltung*: Name und Passwort (bei eingeschalteten *Rechten je Person* braucht ein neues Konto auch den Schalter *Anmelden von außen* auf seiner Seite), optional ein **Passkey** (Face ID, Fingerabdruck, Sicherheitsschlüssel; füge ihn hinzu, während die App über deine https-Adresse geöffnet ist). Ohne Benutzer zeigt die Direktadresse eine Seite, die das sagt, sonst nichts.
  - Nach 5 falschen Versuchen wird eine Adresse 15 Minuten gesperrt. Ein vergessenes Passwort setzt der Administrator neu (*Einstellungen → System → Benutzerverwaltung*); sein eigenes setzt er im Home-Assistant-Panel, das nach keinem alten Passwort fragt.
- **Von außerhalb deines Netzwerks:** Das entscheiden dein Router (Portfreigabe) oder dein Reverse-Proxy / Tunnel (Nginx Proxy Manager, Caddy, Cloudflare Tunnel, ...). Immer **HTTPS** benutzen: ohne läuft ein Passwort unverschlüsselt. Richte den Proxy auf `http://<Adresse von Home Assistant>:<Port>`, lass ihn den `Host`-Header durchreichen und gib ihm eine eigene Subdomain (kein Unterpfad), dann trage die Adresse unter *Einstellungen → System → Externe Adresse* ein. Alle Wege, Schritt für Schritt: https://matze89x.github.io/ha-car-assistant/de/web-app.html
- Die öffentlichen Adressen des Dienstes eines Plugins (für Geräte ohne Anmeldung) fallen nicht darunter: Sie sind absichtlich öffentlich.

## Sensoren in Home Assistant (MQTT)
Standardmäßig an, **wenn ein Broker gefunden wird** (zum Beispiel die Mosquitto-App); ohne Broker passiert nichts, und *Einstellungen → System* sagt es. Es gibt EINE Stelle zum Schalten: die App. Dort heißt *MQTT von Home Assistant verwenden* (standardmäßig an): nichts einzutragen; nur wenn du es ausschaltest, erscheinen die Felder für einen eigenen Broker. Wenn an, wird jedes Auto zu einem Gerät in Home Assistant: Kilometerstand, Reichweite, Termine und - sobald ein Plugin sie liefert - Zündung, Verriegelung, Türen, Fenster, Reifendruck, Batterie, Laden und mehr. Die **GPS-Position** erscheint als Geräte-Tracker auf der Home-Assistant-Karte. Es werden nur Werte angelegt, die es gibt. Ein Auto, das du neu anlegst, zeigt eine kurze Liste (Position, letzte Fahrt, Kilometerstand, Tankfüllung, Reichweite, Verriegelung, Türen, Fenster, Zündung, Alarmanlage und fünf Diagnosen); alles Weitere ist ebenfalls da, aber ausgeschaltet, bis du es in Home Assistant einschaltest. Autos, die schon da waren, behalten, was sie hatten. Schaltest du die Sensoren aus, verschwinden sie wieder aus Home Assistant. **Vor dem Deinstallieren der App** schalte sie aus (*Einstellungen → System*), solange der Broker läuft; sonst bleiben die Geräte in Home Assistant.

**Namen der Entitäten.** Home Assistant bildet eine Entitäts-ID wie `sensor.mein_auto_kilometerstand` aus dem Namen des Autos und des Sensors **einmal, wenn es die Entität zum ersten Mal anlegt**, und ändert sie danach nie mehr. Damit die IDs den Namen folgen, **baut Car Assistant die Sensoren eines Autos von selbst neu auf, wenn das Auto umbenannt wird**, und *Einstellungen → System → Sensoren neu aufbauen* macht es für alle Autos (zum Beispiel nach einem Sprachwechsel: auf Deutsch heißen die Sensoren *Kilometerstand*, und die IDs werden `sensor.mein_auto_kilometerstand`). Das Neuaufbauen nimmt die Entitäten aus Home Assistant und legt sie ein paar Sekunden später neu an: ihr Verlauf und Automationen mit den alten IDs gehen verloren.

**Die Developer-App neben dieser betreiben.** Beide können denselben MQTT-Broker nutzen: Die App *Car Assistant Developer* hat eigene Topics, IDs und ein eigenes Verfügbarkeits-Topic (`carassistant_dev…`) und zeigt ihre Autos als eigene Geräte mit dem Namen „… (Developer)“, sodass keine die Entitäten der anderen aus Home Assistant nimmt.

**Was gesendet wird.** Nur, was die App wirklich kennt - es gibt keine leeren Sensoren. Unter *Einstellungen → System* wählen fünf Schalter die Gruppen: *Werte vom Auto* (was ein Plugin oder eine verknüpfte Entität liefert: Zündung, Türen, Verriegelung, Reifen, Batterie, Temperaturen ...), *Wartung, Termine und offene Punkte* (HU, nächste Aufgabe und nächster Termin, montierte Reifen), *Verbrauch und Tankkosten*, *Mehr Statistiken* (letzte Tankung, Kosten dieses Jahr und je 100 km, Strecke diesen Monat und dieses Jahr, Länge der letzten Fahrt; **aus**, bis du es willst) und die *Position* für die Karte von Home Assistant. Der Kilometerstand und *Letzte Fahrt* (von → nach; ohne Orte, wenn die Position aus ist) werden immer gesendet. Eine ausgeschaltete Gruppe nimmt ihre Sensoren wieder aus Home Assistant.

**Home Assistant prüfen.** Der Knopf *Home Assistant prüfen* (wie der Test-Push) schickt eine Testnachricht an den Sensor *Letzte Benachrichtigung* jedes Autos und sieht in Home Assistant nach, ob sie angekommen ist. Er sagt dir Schritt für Schritt, wo es hakt (Home Assistant erreichbar, Broker gefunden und verbunden, Nachricht angekommen), und listet die Entitäts-IDs, die Home Assistant den Sensoren gegeben hat.

**Benachrichtigungen als Sensor.** Jedes Auto bekommt auch den Sensor *Letzte Benachrichtigung* (Schalter unter *Einstellungen → System*, standardmäßig an): Er zeigt, was die App für das Auto meldet - Wartung, Termine, Erinnerungen, Meldungen des Autos, offene Türen oder Fenster, wenig Tank oder Ladung, Reifendruck, beendete Fahrten, Tankungen - **immer**, egal ob jemand in der App Benachrichtigungen eingerichtet hat. Seine Attribute enthalten den vollen Text (`message`, `lines`), die Zeit, einen Zähler und die letzten Meldungen (`history`). Eine Automation in Home Assistant kann ihn weitergeben, zum Beispiel als Push oder Sprachausgabe: als Auslöser eine *Zustandsänderung* des Sensors nehmen (die Attribute ändern sich mit jeder Meldung, deshalb löst auch ein gleicher Text aus).

Schalte es im Reiter *Konfiguration* oder unter *Einstellungen → System* ein. Die App fragt den Supervisor nach dem Broker und verbindet sich automatisch; für einen externen Broker trägst du Adresse, Port und Zugangsdaten an derselben Stelle ein.

## Datenschutz: deine Daten bleiben bei dir
- **Updates:** standardmäßig an. Einmal am Tag werden die Versionsnummer von Car Assistant und deine Paketquellen gelesen; ein Schalter unter *Einstellungen → System → Updates* stellt es ab.
- **Karten und andere Online-Dienste:** aus, bis du es erlaubst, mit *Karten und Tankpreise aus dem Internet laden* unter *Einstellungen → System → Online-Dienste* (Karte und Tankseite fragen auch einmal). Car Assistant holt dann die OpenStreetMap-Kacheln für dich und behält sie eine Woche, sucht Adressen und Tankstellen, holt Wechselkurse für eine andere Währung und in Polen den amtlichen Höchstpreis für Kraftstoff. Diese Dienste sehen die Adresse deines Servers und wohin du schaust oder was du suchst - nicht dein Handy oder deine Home-Assistant-Adresse. Ortsnamen der Fahrten brauchen nichts davon: Sie kommen aus einer Ortsliste in der App, außer du trägst eine eigene *Adresse für Ortsnamen (optional)* ein.
- **Spritpreise:** Die Tankstellensuche nutzt OpenStreetMap; für Live-Preise in Deutschland trägst du **deinen eigenen** kostenlosen Schlüssel von https://creativecommons.tankerkoenig.de ein (unter dem Zahnrad der Tanken-Seite). Es gibt keinen eingebauten Schlüssel. Daten: CC BY 4.0, tankerkoenig.de.
- **Quellen:** Eine Quelle wird nur gefragt, wenn du sie hinzufügst, *Liste aktualisieren* drückst oder etwas installierst, wenn die Seite *Was willst du nutzen?* aufgeht, und bei der täglichen Suche nach Updates.
- **Benachrichtigungen über das Web** (Browser-Push) werden nur auf einer über https geöffneten Seite angeboten.

## Plugins mit Dienst
Ein Plugin oder eine Integration kann ein kleines Programm mitbringen (einen *Dienst*), das in diesem Add-on läuft. **Das ist fremder Code.** Er läuft nur, wenn das Paket aus einer von dir hinzugefügten Quelle kommt, nur nachdem du ihn auf einer Seite freigegeben hast, die alles auflistet, was er tut, als eigenes Programm mit eigenem Benutzer und Grenzen, und nie mit dem Home-Assistant-Token oder der Datenbank. Gib nur Dienste aus Quellen frei, denen du vertraust.

## Backup
- **Ein Auto:** *Einstellungen → Auto → Sichern & verwalten* (alles von diesem Auto; die Wiederherstellung legt ein neues Auto an).
- **Alles:** *Einstellungen → System → Sichern* (alle Autos, Benutzer, Einstellungen). Eine Wiederherstellung macht vorher eine Sicherheitskopie.
- **Geheimnisse:** Ein Backup enthält keinen Token, kein Passwort, keinen Schlüssel und keinen Zugangscode - außer du gibst beim Erstellen eine Passphrase ein; dann reisen sie in einem verschlüsselten Block mit und kommen nach einer Wiederherstellung zurück, auch auf einem anderen System.
- Die App ist außerdem Teil jedes Home-Assistant-Backups (`backup: cold`).
- **Große Dateien:** Die App bittet den Supervisor, Uploads als Datenstrom durchzureichen (`ingress_stream`); so lässt sich ein Backup oder Handbuch über 16 MiB auch im Seitenpanel hochladen (ein Backup bis 500 MB). Meldet Home Assistant trotzdem *Maximum request body size 16777216 exceeded*, aktualisiere die App (ein Neustart genügt nicht) oder öffne sie über ihren eigenen Port.

## Weitere Dokumente auf GitHub
Die ausführlichen Beschreibungen liegen im Repository:
- Dokumentations-Webseite (Menü, Suche, Englisch und Deutsch): https://matze89x.github.io/ha-car-assistant/de/
- Benutzerhandbuch: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/guide.de.md
- Installation: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/install.de.md
- Quellen und Pakete: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/sources.de.md
- Plugins: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/plugins.de.md
- Integrationen: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/integrations.de.md
- Plugin-API: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/api.de.md
- Backup: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/backup.de.md
- Architektur (wie alles zusammenhängt): https://github.com/Matze89x/ha-car-assistant/blob/main/docs/architecture.de.md
- Beispiele für ein eigenes Plugin oder eine eigene Integration: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/README.de.md
- Screenshots: https://github.com/Matze89x/ha-car-assistant/blob/main/docs/screenshots.de.md
- Änderungsprotokoll: https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.de.md
- Ein Problem melden: https://github.com/Matze89x/ha-car-assistant/issues

## Community
Fragen, Ideen, Neuigkeiten und die neuesten Versionen (angeheftete Nachricht): https://t.me/ha_car_assistant

## Unterstützen
Kostenlos und in der Freizeit gemacht: https://ko-fi.com/matze89x
