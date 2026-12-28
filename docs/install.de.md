# Installation

[🇬🇧 English](install.md) · 🇩🇪 Deutsch

Voraussetzung: Home Assistant OS oder Supervised (Apps). Eine reine „Home Assistant Container“-Installation kennt keine Apps. Genaueres: [Systemvoraussetzungen](#systemvoraussetzungen).

> Home Assistant nennt Add-ons jetzt **Apps**. Car Assistant läuft als eine davon; in dieser Dokumentation bedeuten *Add-on* und *App* in Bezug auf Home Assistant dasselbe (*die App* allein ist Car Assistant selbst).

## Systemvoraussetzungen

**Home Assistant**

- Home Assistant OS oder Supervised mit **Supervisor 2024.01 oder neuer** (das ist Home Assistant 2024.1 oder neuer; der Supervisor aktualisiert sich selbst). Ältere Versionen verstehen den Ordner-Eintrag der App-Datei (`map` mit einem `type`) nicht. Getestet mit Home Assistant 2026.11 und Supervisor 2026.12.
- Ein **64-Bit**-System: `aarch64` (zum Beispiel ein Raspberry Pi 3, 4 oder 5 mit 64-Bit-Home-Assistant-OS) oder `amd64`. 32-Bit-Systeme (`armv7`, `i386`) werden nicht angeboten.
- Internet, um die fertig gebaute App bei der Installation und bei jedem Update zu laden (und für die Dienste, die du selbst einschaltest). Auf deinem Gerät wird nichts gebaut.

**Browser und Handy** - Car Assistant ist eine Webseite, ihr Aussehen kommt also vom Browser, nicht von Home Assistant:

| Gerät und Browser | Funktioniert gut | Teilweise (manche Farben und Anordnungen fehlen) | Funktioniert nicht |
|---|---|---|---|
| iPhone und iPad: Safari, die Home-Assistant-App und jeder andere Browser dort (sie alle nutzen die Engine von Safari) | iOS / iPadOS **16.2** oder neuer | 15.4 bis 16.1 | 15.3 und älter |
| Mac: Safari | Safari **16.2** oder neuer | 15.4 bis 16.1 | älter |
| Android: Chrome, Edge, Samsung Internet, Opera, die Home-Assistant-App | Chromium **111** oder neuer | 105 bis 110 | älter als 105 |
| Windows, Mac, Linux: Chrome, Edge | **111** oder neuer | 105 bis 110 | älter als 105 |
| Firefox (alle Systeme) | **121** oder neuer | - | älter als 121 |

- Ein iPhone 8, X oder neuer kann iOS 16 bekommen; ein iPhone 6s, 7 oder SE (1. Generation) endet bei iOS 15 (*teilweise*), ein iPhone 6 oder älter bei iOS 12 (*funktioniert nicht*). Auf dem iPhone hilft ein anderer Browser nicht: alle nutzen die Engine von iOS.
- Benachrichtigungen auf dem iPhone (Web-Push) brauchen iOS **16.4** oder neuer und die App auf dem Home-Bildschirm ([Die App auf dem Handy](web-app.de.md)).
- Ein zu alter Browser sagt es: Car Assistant zeigt oben auf der Seite einen Hinweis (mit einem (?) zu dieser Tabelle); *Verstanden* schließt ihn in diesem Browser für immer. Der Hinweis erscheint, wenn der Browser nicht kann, was die Seiten brauchen (siehe unten).
- Nicht unterstützt: Internet Explorer, das alte Edge (vor 2020) und Browser, die Seiten auf einem Server umbauen (Opera Mini).
- Woher die Grenzen kommen: Sie folgen aus den Web-Funktionen, die die Seiten nutzen (`:has()` braucht Safari 15.4 / Chrome 105 / Firefox 121, Container-Abfragen Safari 16.0 / Chrome 105 / Firefox 110, `color-mix()` Safari 16.2 / Chrome 111 / Firefox 113, das Element `<dialog>` Safari 15.4), so wie die Unterstützungstabellen der Browser sie nennen. Die automatischen Tests des Projekts laufen in einem aktuellen Chromium; ältere Versionen werden nicht ausprobiert. Sieht eine Seite kaputt aus, hilft zuerst ein Update des Browsers oder von iOS.

## Aus dem Repository installieren
[![Repository zu meinem Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMatze89x%2Fha-car-assistant)

Oder manuell: App Store → ⋮ → Repositories → `https://github.com/Matze89x/ha-car-assistant`. Updates kommen dann automatisch, sobald die Versionsnummer steigt.

## Alternative: lokale App (zum Testen, oder ohne GitHub)
1. Den Ordner `carassistant` aus diesem Repository in die Freigabe `local_apps` von Home Assistant kopieren (Samba-Freigabe `local_apps`, oder per SSH `/local_apps/carassistant`).
2. Einstellungen → Apps → *App Store* (unten rechts) → ⋮ → *Nach Updates suchen*. Erscheint nichts, den Browser hart neu laden.
3. „Car Assistant“ erscheint oben im Bereich *Lokale Apps* → Installieren → Starten. Home Assistant lädt das fertige Image zur Version in `config.yaml` (Internet nötig). Wenn du den Code selbst geändert hast, entferne die Zeile `image:` aus `config.yaml`: dann wird er auf deinem Home Assistant gebaut.
4. *In Seitenleiste anzeigen* aktivieren.

Erscheint sie nicht, ist evtl. die `config.yaml` ungültig – prüfe Einstellungen → System → Protokolle → *Supervisor*.

**Updaten:** Den neuen Ordner `carassistant` über den alten kopieren (die Versionsnummer in `config.yaml` ist höher). Store neu laden; Home Assistant zeigt *Aktualisieren*. Deine Daten bleiben erhalten.

## Wege zur Oberfläche
- **Seitenleiste** (Ingress): immer da, kein Port, kein Login.
- **Eigener Port** (optional): App → Konfiguration → *Netzwerk*: der Host-Port für `8099` ist standardmäßig leer - trage einen beliebigen freien Port deiner Wahl ein; lege unter *Einstellungen → Benutzer* ein Konto an, um ihn freizuschalten (Login-Seite, optional Passkey). Ist der Port schon belegt, startet die App nicht und das App-Protokoll sagt es – dann einen anderen wählen.
- **Von außen:** Reverse-Proxy mit HTTPS auf diesen Port (siehe [DOCS.de.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.de.md)) oder einfach den normalen Home-Assistant-Fernzugriff nutzen – das Seitenleisten-Panel funktioniert auch dort. Schritt für Schritt, mit allen Wegen: [Die App auf dem Handy und von außen](web-app.de.md).

## Wie geht es weiter?
1. Öffne die App (*Car Assistant* in der Seitenleiste). Eine kurze Einführung in fünf Schritten zeigt dir alles und fragt nach deinem ersten Auto - ein Name genügt.
2. Trage den Kilometerstand und die erste Tankung ein: [Schnell eintragen im Benutzerhandbuch](guide.de.md#schnell-eintragen-kilometerstand-und-tanken). Das geht ganz ohne Anbindung.
3. Lass Werte von selbst ankommen: [Auto anbinden](connect.de.md) - vier Wege, vom „mit nichts“ bis zum eigenen Skript.
4. Öffne sie vom Handy und von außen: [Die App auf dem Handy und von außen](web-app.de.md).

## Unterstützung und Community
Fragen, Ideen und Neuigkeiten: [Telegram-Community](https://t.me/ha_car_assistant). Kostenlos und in der Freizeit gemacht – [Ko-fi](https://ko-fi.com/matze89x).

## Versionierung
`0.FEATURES.BUGFIXES` – `0.2.1` = zweite Feature-Version, erster Bugfix. Aus `0` wird `1` mit dem ersten offiziellen Release.
