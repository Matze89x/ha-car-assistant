# Roadmap

[🇬🇧 English](roadmap.md) · 🇩🇪 Deutsch · [🇵🇱 Polski](roadmap.pl.md)

- Fahrzeug-Integrationen für Automarken: Anmeldung mit dem Herstellerkonto, Kilometerstand, Serviceintervalle, Verriegelungsstatus auslesen
- ✅ Plugin-API für Integrationen und Plugins ([API](api.de.md)) mit Feldern für Zündung, Türen und Fenster, Reifendruck, Position, Servicedaten und mehr; die *Verbindungskarte* zeigt jeden Kanal, auch die offenen
- ✅ Community-Module: eine Integration bringt eigene Seiten, Widgets und Erinnerungen mit, ohne den Kern zu ändern ([Integrationen](integrations.de.md))
- Als Nächstes: weitere Sprachen - eine Sprache ist eine Datei, siehe [Übersetzen](translating.de.md)
- ✅ Einheiten und Währungen: Meilen / km, Gallonen / Liter, mpg, psi und die Währung des jeweiligen Landes (in Basiseinheiten gespeichert, in den Einheiten von *Einstellungen → System → Region* angezeigt)
- ✅ Einstellungen in drei Ebenen (Benutzer, Auto, System), eine Web-App je Auto, die Kostenseite und die Fahrten-Auswertung
- ✅ MCP-Zugriff: Claude kann deine Einträge lesen - und, wenn du es erlaubst, vervollständigen oder korrigieren ([MCP-Zugriff](mcp.de.md))
- Beta (0.5.x): die Community testet; Korrekturen und Verbesserungen werden zu Versionen gebündelt (siehe [Pflege](maintaining.de.md))
- ✅ Benachrichtigungen je Benutzer: eigener Notify-Dienst, eigene Ereignisse, Web-Push auf einer https-Seite
- ✅ Erinnerungen von Integrationen (Kraftstoff-Additiv) und Coding als Seiten einer Integration
- ✅ Jede Seite folgt dem Design-Buch, in einem echten Browser gemessen: Ausrichtung zur *Weiteres*-Liste, Abschnittsbeschriftungen, Knöpfe (eine Zeile, eine Höhe, eine Hauptaktion), Tippflächen, Namen und Beschriftungen; Temperaturen folgen dem Einheitensystem (°C / °F)
- ✅ Seiten des Autos im Stil des Originals: Fahrzeugpass mit Ausstattung, Fahrten mit Km-Zählern und Fahrtenkarten, Tanken mit Tankstellen, Reifen, Wartung, Umbauten, Handbuch (Import / Suche / EPUB-Export), Protokolle je Plugin, Pläne für Erinnerungen (Additiv-Plan), Coding als aufklappbare Zeilen
- ✅ Ladesäulensuche in der Nähe des Autos für E-Autos (OpenStreetMap, Open Charge Map mit eigenem Schlüssel, eigene JSON-Dateien - [Ladesäulen-Anbieter](charge-providers.de.md)); die Kosten des langsamen Ladens zu Hause aus deinem Preis je kWh
- ✅ Ein Knopf *Route starten* überall, wo die App auf einen Ort zeigt, er öffnet die Navigations-App, die jede Person wählt; die Stecker eines Elektroautos im Fahrzeugpass (die Ladesuche nutzt sie); Termine als Kalenderdateien und ein optionaler Kalender zum Abonnieren
- ✅ Plugins mit Dienst können die Dateien ihres Pakets schreibgeschützt lesen (`CA_FILES_DIR`), eine Datei lässt sich aus den Downloads ausblenden, und ein Paket ohne Quelle lässt sich mit einer Quelle verknüpfen, die seine Version anbietet ([Plugins](plugins.de.md), [Quellen](sources.de.md))
- Als Nächstes: weitere Integrationen für Automarken; ein Länderpaket für die Ladesäulen-Register; Live-Belegung je Land
