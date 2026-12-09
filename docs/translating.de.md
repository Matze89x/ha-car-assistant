# Eine Sprache hinzufügen

[🇬🇧 English](translating.md) · 🇩🇪 Deutsch · [🇵🇱 Polski](translating.pl.md)

Eine Sprache ist **eine Datei**: `carassistant/app/carassistant/locales/<code>.json` (zum Beispiel `fr.json`, `es.json`, `pt-br.json`). Sonst muss nichts geändert werden – die Sprache erscheint von selbst in der Frage beim ersten Start und unter *Einstellungen → Sprache*.

```json
{
  "_name": "Français",
  "_date": "%d/%m/%Y",
  "_dir": "ltr",
  "nav.home": "Accueil",
  "nav.more": "Plus"
}
```

- `_name` – der Name der Sprache in ihr selbst (erscheint in den Listen). `_date` – Datumsformat ([strftime](https://strftime.org)). `_dir` – `ltr` (Standard) oder `rtl` für Schriften von rechts nach links.
- `_decimal`, `_group`, `_min_group` (alle optional) – wie Zahlen geschrieben werden: das Zeichen vor den Nachkommastellen (`","`), das Zeichen zwischen den Dreiergruppen (`"\u00a0"` ist ein geschütztes Leerzeichen, `"."`, `"'"`) und wie viele Ziffern vor dem ersten Gruppenzeichen stehen müssen (`1` schreibt 1,234 – der Standard; `2` schreibt 1234, aber 12 345, wie im Polnischen). Ohne diese Angaben werden Zahlen englisch geschrieben (1,234.5). Die Währung gehört nicht zur Sprache: Sie wird unter *Einstellungen → Region* gewählt (`PLN`, `CZK` ... gibt es; das Zeichen steht hinter der Zahl).
- Alle anderen Schlüssel sind die Texte. Schlüssel und englische Texte findest du in `EN` in `carassistant/app/carassistant/i18n.py`; Platzhalter wie `{n}` oder `{name}` bleiben genau so stehen.
- **Du musst nicht alles übersetzen.** Fehlt ein Schlüssel, gilt Englisch; eine teilweise Übersetzung funktioniert also schon.
- Der Code besteht aus 2–3 Kleinbuchstaben, optional mit Region (`pt-br`).

**Mengen.** Ein Text mit `{n}` kann eine eigene Form für eine Anzahl haben: `<schlüssel>_zero` (keine), `<schlüssel>_one` (1) und `<schlüssel>_other` (alles andere); der einfache `<schlüssel>` ist der Text für alle Anzahlen ohne eigene Form. Englisch und Deutsch brauchen nur `one` und `other`. Polnisch hat zusätzlich `<schlüssel>_few` (2–4, 22–24 ... – „2 pliki“) und nimmt den einfachen Text für „viele“ („5 plików“); `pl.json` ist ein vollständiges Beispiel. Die Regel einer Sprache steht in `PLURALS` in `carassistant/app/carassistant/i18n.py` (wenige Zeilen; eine Sprache, die dort nicht steht, kennt `one` und `other`). Wo ein Text für jede Anzahl passt („Einträge: {n}“), ist davon nichts nötig.

Prüfe deine Datei mit `pytest tests/test_i18n.py`: Es wird geprüft, dass jeder Schlüssel auch auf Englisch existiert und die Platzhalter übereinstimmen.

**Das Handbuch.** Das (?) hinter einer Überschrift oder am rechten Ende einer Kopfzeile öffnet die passende Stelle dieses Handbuchs in der Sprache des Systems. Eine Sprache ohne eigene Handbuchseiten öffnet die englischen, dafür ist also nichts nötig. Um auch das Handbuch zu übersetzen: `docs/<seite>.<code>.md` für jede Seite anlegen (eine Seite ohne Gegenstück bleibt auf der Website die englische Seite mit einem Hinweis – Deutsch und Polnisch gibt es schon; die Website baut `docs-site/build_site.py`, die Namen des Menüs stehen in `mkdocs.yml`), den Code in `DOCS_LANGUAGES` in `carassistant/app/carassistant/links.py` eintragen und in `carassistant/app/carassistant/helplinks.py` den Anker der übersetzten Überschrift neben den englischen schreiben (der Anker ist die Überschrift in Kleinbuchstaben, Leerzeichen als Bindestriche, ohne Satzzeichen); `pytest tests/test_help_links.py` sagt, welche Überschrift fehlt.
