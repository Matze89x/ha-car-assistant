# Die App auf dem Handy und von außen

[🇬🇧 English](web-app.md) · 🇩🇪 Deutsch

Car Assistant lässt sich auf drei Wegen öffnen. Welcher passt, hängt davon ab, was du willst – diese Seite geht alle durch, mit den Schritten und den üblichen Wegen, **https** an die App zu bekommen.

| Weg | Was du brauchst | Ein Link direkt auf eine Seite (zum Beispiel *Tanken*) | Benachrichtigungen aufs Handy (Web-Push) |
|---|---|---|---|
| **1. Über Home Assistant** (das Panel in der Seitenleiste, die Companion-App) | nichts | nein | nein |
| **2. Eine eigene Adresse** (ein Port + https) | einen Port, einen Weg zu ihm mit https, einen Benutzer | **ja** | **ja** |
| **3. Im Heimnetz** (`http://<IP>:<Port>`) | einen Port, einen Benutzer | ja (ohne https) | nein (braucht https) |

Willst du die App nur ansehen und einmal auf *Tanken* tippen, genügt Weg 1 und braucht nichts. Willst du einen Link auf dem Home-Bildschirm, der gleich *Tanken* öffnet, oder Benachrichtigungen, brauchst du Weg 2.

Welche Handys und Browser funktionieren (ein altes Safari zeigt die Seiten kaputt): [Systemvoraussetzungen](install.de.md#systemvoraussetzungen).

## 1. Über Home Assistant (nichts einzurichten)

Die App ist Teil von Home Assistant: Sie hat ein eigenes Panel in der Seitenleiste. Die Adresse des Panels ist

```
https://<die Adresse, mit der du Home Assistant öffnest>/<der Name der App>
```

**Auf dem Handy:** Nimm das Panel in der Seitenleiste der Home-Assistant-Companion-App. Ein Home-Bildschirm-Symbol aus dieser Adresse öffnet Home Assistant selbst (dessen Startseite), nicht die App – für eine Home-Bildschirm-App je Auto nimm Weg 2. (Version 0.7.1 zeigte die Adresse in den Einstellungen, als ginge es; das war falsch und ist entfernt.)

**Was du bekommst:** die Startseite der App (das Dashboard); *Tanken* ist ein Fingertipp in der Leiste unten. Es geht überall, wo Home Assistant geht – auch über den Fernzugriff von Home Assistant Cloud ([Nabu Casa](https://www.nabucasa.com/pricing/)), der dir eine Adresse für Home Assistant selbst gibt (nicht jede Anordnung haben wir getestet).

**Was du nicht bekommst:**

- **Einen Link direkt auf eine Seite.** Home Assistant zeigt die App in seiner eigenen Seite, deshalb lässt sich nur die Startseite ansprechen.
- **Benachrichtigungen aufs Handy.** Web-Push braucht die Adresse der App selbst (Weg 2). *Einstellungen → Benutzer → Benachrichtigungen* bietet es nur dort an. Für Home-Assistant-Nutzer gibt es einen anderen Weg, siehe das Ende dieser Seite.
- **Passkeys** – sie brauchen ebenfalls die Adresse der App selbst.

## 2. Eine eigene Adresse (Links auf eine Seite, Benachrichtigungen)

Eine eigene Adresse führt **direkt zur App**, nicht über Home Assistant. Sie gibt dir `…/app/<Auto>` (ein Auto als App auf dem Home-Bildschirm), `…/v/<Auto>/fuel` (eine Seite eines Autos), Benachrichtigungen und Passkeys. Gebraucht werden drei Dinge: ein Port, ein Benutzer und https.

### Schritt 1 – ein Port für die App

*Einstellungen → Apps → Car Assistant → Konfiguration → Netzwerk*: einen freien Port für `8099` eintragen, zum Beispiel `8321`, speichern und die App neu starten. Im Heimnetz ist die App jetzt unter `http://<IP von Home Assistant>:8321` erreichbar.

### Schritt 2 – ein Benutzer

In der App: *Einstellungen → Benutzer* → einen Benutzer anlegen (Name und Passwort, wahlweise ein Passkey). Die App **lässt keine Adresse für den Zugriff von außen zu, solange es keinen Benutzer gibt**: Wer die Adresse kennt, muss sich anmelden.

### Schritt 3 – https aus dem Internet zu diesem Port

https muss irgendwo enden: Die App selbst spricht auf ihrem Port einfaches http, deshalb setzt **etwas davor** das Zertifikat. Welcher Weg passt, hängt davon ab, was du hast:

| Du hast | Ein guter Weg |
|---|---|
| Eine eigene Domain, einen Router mit öffentlicher IPv4-Adresse, einen Rechner für einen Proxy | **A** – Reverse-Proxy |
| Eine FRITZ!Box | **B** – MyFRITZ und ein Proxy |
| Keine öffentliche IPv4-Adresse (DS-Lite) oder du willst keinen Port öffnen | **C** – ein Tunnel |
| Nur du und deine Familie sollen es erreichen | **D** – ein VPN |

**A) Eigene Domain mit Reverse-Proxy** (der übliche Weg)

1. Ein Name für die App, zum Beispiel `car.example.com`, im DNS deiner Domain, der auf deinen Internetanschluss zeigt (ein Dynamic-DNS-Name geht auch).
2. Dein Router leitet den Port `443` (und `80` für das Zertifikat, wenn dein Proxy ihn verlangt) an den Rechner deines Reverse-Proxys weiter.
3. Der Reverse-Proxy beantwortet `https://car.example.com` mit einem Zertifikat ([Let's Encrypt](https://letsencrypt.org/)) und reicht es an `http://<IP von Home Assistant>:8321` weiter:
   - [Nginx Proxy Manager](https://nginxproxymanager.com/): neuer *Proxy Host* – Domain `car.example.com`, Schema `http`, Weiterleitung an `<IP von Home Assistant>`, Port `8321`; im Reiter *SSL* ein Zertifikat anfordern und *Force SSL* einschalten.
   - [Caddy](https://caddyserver.com/docs/quick-starts/reverse-proxy): `car.example.com { reverse_proxy <IP von Home Assistant>:8321 }` – Caddy holt das Zertifikat selbst.
   - [Traefik](https://doc.traefik.io/traefik/), nginx und andere funktionieren genauso: ein Name, ein Zertifikat, eine Weiterleitung auf den Port.

**B) FRITZ!Box mit MyFRITZ**

- **MyFRITZ** gibt deiner FRITZ!Box einen Namen (`<irgendwas>.myfritz.net`), der deinen Anschluss findet, auch wenn sich seine IPv4-Adresse ändert ([MyFRITZ](https://fritz.com/pages/myfritz)). Mit einer eigenen Domain brauchst du es nicht: Richte stattdessen deinen Namen auf deinen Anschluss (Dynamic DNS).
- Eine **Portfreigabe** in der FRITZ!Box (*Internet → Freigaben → Portfreigaben*) leitet einen Port aus dem Internet an ein Gerät zu Hause weiter. Gib den Port `443` an deinen **Reverse-Proxy** frei (wie in A) – die FRITZ!Box leitet den Port weiter, sie setzt aber **kein** https davor.
- **Keine öffentliche IPv4-Adresse?** Viele Kabel- und Glasfaser-Anbieter teilen eine IPv4-Adresse unter Kunden (DS-Lite): Ein weitergeleiteter IPv4-Port ist dann von außen nicht erreichbar. Frag deinen Anbieter, oder nimm IPv6 (in der FRITZ!Box erlaubst du dem Gerät den Zugriff über IPv6) – oder Weg C.

**C) Ein Tunnel** (kein Port im Router offen; geht ohne öffentliche IPv4-Adresse)

Ein Tunnel wie [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/) verbindet ein kleines Programm zu Hause mit dem Anbieter; der Anbieter beantwortet https für dich. Du brauchst eine Domain bei Cloudflare. Im Tunnel fügst du einen öffentlichen Hostnamen hinzu (zum Beispiel `car.example.com`), dessen Dienst `http://<IP von Home Assistant>:8321` ist ([Erste Schritte](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/)). Alles läuft über den Anbieter – bedenke das, und halte Benutzer und Passwort der App stark.

**D) Nur für dich, über ein VPN**

Mit einem VPN ([WireGuard](https://www.wireguard.com/), [Tailscale](https://tailscale.com/docs/how-to/set-up-https-certificates)) ist nichts im Internet offen: Die App ist nur innerhalb des VPNs erreichbar. `http://<IP>:8321` im VPN geht für alles außer Benachrichtigungen, die https brauchen (Tailscale kann einen Namen mit Zertifikat geben).

### Schritt 4 – der App die Adresse sagen

*Einstellungen → System → Außerhalb von Home Assistant erreichbar* → *Eigene Adresse der App*: die https-Adresse **der App** eintragen (`https://car.example.com` – ein Host, kein Pfad). **Nicht die Adresse von Home Assistant** – weder die, mit der du Home Assistant öffnest, noch eine von Home Assistant Cloud (Nabu Casa: `<ID>.ui.nabu.casa`, oder deine eigene Domain, die dorthin zeigt): Sie führen alle zu Home Assistant, nie zur App. Ab Version 0.7.1 lehnt die App eine solche Adresse beim Speichern ab und nimmt sie von selbst heraus, wenn sie früher gespeichert wurde (sie sagt es dir einmal unter *Einstellungen → System*). Herausgenommen wird sie nur, wenn sie **genau** die Adresse ist, mit der du Home Assistant geöffnet hast – Host **und** Port gleich – oder wenn ihr Host ein `nabu.casa`-Host ist; eine Adresse der App auf einem anderen Port desselben Hosts oder unter einem eigenen Namen bleibt immer unberührt.

### Schritt 5 – benutzen

- *Einstellungen → Benutzer → Web-App für ein Auto* zeigt für jedes Auto einen Link: `https://car.example.com/app/<Auto>`. Auf dem Handy in Safari öffnen, dann *Teilen → Zum Home-Bildschirm*. Nimm genau diesen Link. Das Symbol trägt den Namen des Autos, und das Handy schreibt diesen Namen unter jede Benachrichtigung, die die App des Autos bekommt (*from <Auto>*). Soll dort *from Car Assistant* stehen: öffne zusätzlich `https://car.example.com/vehicles` und füge diese Seite als **Car Assistant** hinzu, schalte die Benachrichtigungen in dieser App ein und in den Auto-Apps aus (sonst kommt jede Nachricht doppelt).
- Nur die App, die vom Home-Bildschirm gestartet wird, ist die App für **ein** Auto: Sie zeigt dieses Auto und hat kein *Fahrzeug wechseln*-Zeichen. Im Browser-Tab und in Home Assistant ist das Zeichen immer da – auch auf einem Gerät, auf dem du den Link einmal in einem Tab geöffnet hast. Unter *Einstellungen → Benutzer* nimmt *Alle Autos zeigen* die Einstellung für ein Auto vom Gerät.
- Ein Link auf eine Seite, zum Beispiel die Tanken-Seite: `https://car.example.com/v/<Auto>/fuel`.
- Benachrichtigungen: *Einstellungen → Benutzer → Benachrichtigungen* → *Auf diesem Gerät aktivieren* (auf einem iPhone muss die App vorher auf dem Home-Bildschirm liegen).

### Sicher bleiben

- Immer **https**: Ohne läuft das Passwort unverschlüsselt.
- Ein starkes Passwort oder ein **Passkey** (Face ID, Fingerabdruck). Nach zu vielen falschen Versuchen sperrt die App für eine Weile den Benutzernamen **und die Adresse**, von der sie kamen (5 Versuche und 15 Minuten, solange du es unter *Einstellungen → System* nicht änderst).
- **Hinter einem Reverse-Proxy oder Tunnel teilen sich alle Besucher eine Adresse:** Die App sieht nur die Adresse des Proxys (sie liest `X-Forwarded-For` nicht). Ein paar falsche Passwörter von **irgendwem** sperren deshalb für diese Zeit **jede** neue Anmeldung über diese Adresse, auch deine - ebenso Passkeys. Bereits angemeldete Geräte bleiben angemeldet. **Der Weg hinaus:** Öffne die App über das Panel in Home Assistant (es fragt nach keinem Passwort) und drücke unter *Einstellungen → Benutzer → Gesperrte Anmeldungen* auf *Freigeben*; auch ein Neustart der App hebt die Sperre auf.
- Home Assistant bleibt hinter seiner eigenen Anmeldung; die beiden Adressen sind unabhängig. Mehr zum Fernzugriff auf Home Assistant selbst: [Home Assistant: Remote access](https://www.home-assistant.io/docs/configuration/remote/).

## Fehler und was sie bedeuten

**„App … does not exist“** beim Öffnen eines Auto-Links. Die unter *Einstellungen → System* gespeicherte Adresse ist die Adresse von **Home Assistant selbst**. Home Assistant beantwortet `/app/<Auto>` und sucht eine App mit diesem Namen. Nimm eine eigene Adresse (Weg 2) oder das Panel (Weg 1).

**Der Link zeigt die Startseite, nicht die gewünschte Seite.** Über Home Assistant lässt sich nur die Startseite öffnen (Weg 1). Für einen Link auf eine Seite brauchst du eine eigene Adresse (Weg 2).

**Kein Knopf für Benachrichtigungen.** Web-Push geht nur über eine eigene Adresse, mit https und einem angemeldeten Benutzer. Das Home-Assistant-Panel kann es nicht empfangen.

## Benachrichtigungen ohne Web-Push (Home Assistant)

Mit eingeschalteten MQTT-Sensoren hat jedes Auto in Home Assistant den Sensor **Letzte Benachrichtigung**. Er zeigt, was die App für das Auto ansagt, sodass eine Automation dort es an die Companion-App deines Handys schicken kann. Ein Beispiel steht im [Benutzerhandbuch](guide.de.md) (*Ohne Push, über Home Assistant*).
