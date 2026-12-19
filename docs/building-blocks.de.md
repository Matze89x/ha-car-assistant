# Ein Baukasten für Plugins und Integrationen

🇩🇪 Deutsch · [🇬🇧 English](building-blocks.md)

> **Entwurf (19.12.2026), noch nicht gebaut.** Diese Seite sagt, was wir bauen wollen und warum; nichts davon ändert, wie bestehende Plugins und Integrationen arbeiten. Jeder Schritt wird im Änderungsprotokoll angekündigt, alte Manifeste laufen weiter (siehe [Stabilität und Kompatibilität](api.de.md)).

## Das Ziel

Ein Paket (Plugin oder Integration) beschreibt seine Seiten in der `plugin.json` mit **Bausteinen, die die App selbst zeichnet**: gleiches Aussehen, gleiches Verhalten, **kein CSS und kein HTML von dir**. Wer ein Paket mit einem KI-Assistenten schreibt, bekommt eine Seite, die aussieht wie der Rest der App, und ein Plugin und eine Integration nutzen genau dieselben Bausteine.

## Was wir gefunden haben

- Gezeichnete Seiten (Liste, Tabelle, Text, Anzeige mit Ringen und Balken, Diagramm, Plan) gibt es **nur für Integrationen**. Ein Plugin kann nur die Seite seines eigenen Dienstes zeigen (einen Rahmen).
- Es gibt zwei Feld-Wortschätze: 9 Typen für Einträge auf einer Seite, 23 für Einstellungen. Es soll einer werden.
- Knöpfe gibt es nur auf der Kachel eines Pakets und in seinen Einstellungen, nicht auf einer Seite oder in einer Zeile.
- Eine Seite hat genau eine Art; Bausteine lassen sich nicht mischen.
- Die Textseite kennt nur Überschriften, Absätze und Listen; keine Links, keine Hinweiskästen, keine Knöpfe.
- Ein Handbuch für ein Paket ist eine Seite seines Dienstes. Es gibt keinen Baustein dafür.

## Bisher gebaut

- **Schritt 1 (0.8.22): gezeichnete Seiten für Plugins.** `pagemods.active_modules` listet Plugins und Integrationen mit demselben Code; ein Plugin beschreibt `display`-, `table`-, `chart`-, `text`- und Listen-Seiten genau wie eine Integration.
- **Schritt 2 (0.8.22): Link und Knopf in einer Textseite.** `{"link": {"url": "https://…", "label"}}` und `{"button": "<id>"}` neben Überschriften, Absätzen und Listen; der Knopf ist der von der Kachel des Pakets (gleiche Route, gleiche Rückfrage bei einem gefährlichen Befehl).
- **Ein Testpaket** (`tools/design_pages.py`): jede Art Seite in einem erfundenen Paket, für ein Plugin und für eine Integration gezeichnet; `tests/test_design_pages.py` hält es vollständig. Hochladen zum Ausprobieren eines neuen Aussehens: `python tools/design_pages.py [plugin|integration] > plugin.json`. (Das Gegenstück für die Einstellungen ist `tools/design_variants.py`.) Das Entwickler-Add-on bietet es in den Paketlisten an: *Seiten-Muster* (Plugin) und *Seiten-Muster (Integration)*.
- **Schritt 3 (0.8.22): Erinnerungsregeln für Plugins.** `reminders` in der `plugin.json` eines Plugins laufen jetzt wie die einer Integration.
- **Schritt 4 (0.8.22): ein Schalter fragt vor dem Ausschalten** (`confirm_off`).
- **Schritt 5 (0.8.22): Tabellen** sortieren, filtern, zeigen ein Symbol je Zeile und tragen Knöpfe je Zeile (`sort`, `filter`, `icon_field`, `row_key`, `row_buttons`).

## Der Plan in kleinen Schritten

1. **Fähigkeiten statt `kind ==`.** Was ein Paket darf (Token, Plugin-API, Ansprüche, Connector, Brücke), bleibt an das gebunden, was es ist. Alles, was nur *zeichnet* (Seiten, Erinnerungen, Kacheln, Fenster), geht für beide auf. Ein Plugin kann dann auch eine Anzeige-Seite zeichnen.
2. **Ein Feld-Wortschatz** für Einträge und Einstellungen (`show_if`, `group`, `columns`, `unit`, `help_fold` überall).
3. **Ein Aktions-Objekt** `{page | step | app | route | command | url, confirm, when, icon}` auf der Kachel, in den Einstellungen, in einem Seiten-Baustein und in einer Zeile. Nur `route` und `command` brauchen einen Dienst; ein Befehl fragt immer zuerst die Person und hinterlässt eine Zeile im Protokoll.
4. **Eine Seite ist eine Liste von Bausteinen** (Kopf, Hinweis, Text, Felder, Tabelle, Anzeigen, Diagramm, Knöpfe, Dateien, Statuszeile, Karte). Die bisherigen Arten werden Vorlagen davon.
5. **Ein `help`-Baustein** (Text und https-Links) für ein Handbuch und für den (?)-Link eines Pakets, damit ein Paket keine Dienst-Seite nur für ein Handbuch braucht.
6. **Lange Listen arbeiten wie überall in der App:** eine Gruppe (die Wahl der Person: 10 / 25 / 50 / 100, zu Beginn zehn), die nächste lädt beim Scrollen.
7. **Eine Referenz, aus den Bausteinen erzeugt** (`docs/blocks.md`), und ein Test, der fehlschlägt, wenn einem Baustein Prüfung, Vorlage, Text in jeder Sprache oder Beispiel fehlt.

## Was nicht verloren gehen darf

Verlauf und Diagramme eines Pakets, Fehlerliste und Scan-Verlauf, die Ringe mit ihren Linien, die eigenen Grenzen und Farben je Kachel und alles, was schon gespeichert ist. Neue Seiten dürfen ein altes Paket nie kaputt machen; `min_app` bleibt der Weg, eine neuere App zu verlangen.

## Offene Fragen an den Besitzer

- Soll ein Plugin Seiten auch *zeichnen* dürfen (nicht nur füttern)? Wir schlagen ja vor, denn oft kennt das Plugin die Daten am besten.
- Welche Bausteine zuerst? Wir schlagen vor: das gemeinsame Aktions-Objekt, den `help`-Baustein, gemischte Seiten.
