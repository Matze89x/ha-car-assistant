# Pflege: von der Meldung zur Version

[🇬🇧 English](maintaining.md) · 🇩🇪 Deutsch

Wie Meldungen und Beiträge zur nächsten Version werden. Beitragende ändern nie die Version - die Maintainer bündeln sie.

## Der Weg einer Änderung

1. **Meldung oder Pull Request** kommt an (ein Issue mit Vorlage oder ein Pull Request aus einem Fork - auch einer, der mit einem KI-Assistenten entstanden ist).
2. **Sichten:** Es bekommt das Label `needs-triage`, dann `accepted`, `needs-info`, `needs-decision` oder `wontfix`. Fragen und Ideen gehören in die *Discussions*.
3. **Bündeln:** Angenommene Arbeit kommt in einen **Meilenstein**, der wie die nächste Version heißt, zum Beispiel `0.5.1 Beta`. Eine Fehler-Version sammelt etwa 4-5 Korrekturen oder kleine Verbesserungen.
4. **Mergen:** Die Pull Requests des Meilensteins kommen in `main` (die CI muss grün sein, der Code-Owner prüft).
5. **Version:** Der Maintainer führt je Bündel einmal `python tools/release.py fix "English line" "Deutsche Zeile"` aus (ein neues Feature: `feature`). Das zählt die Zahl hoch und schreibt sie überall hin und in beide Änderungsprotokolle.
6. **Tag und Release:** `git tag v0.5.1-beta`, dann *Releases → Draft a new release → Generate release notes* (nach Label sortiert, siehe `.github/release.yml`).

## Versionsnummern

`RELEASE.FEATURES.FEHLER` plus die Stufe (Alpha / Beta): Die erste Zahl zählt Releases, die zweite Features, die dritte Fehlerkorrekturen. Nur `release.json` hält den Wert; `tools/release.py` schreibt ihn überall hin. Siehe [CONTRIBUTING](community/contributing.de.md).

## Die Standardquelle kommt mit der App

Das Paket-Repository `ha-car-assistant-sources` wird nach `carassistant/app/carassistant/stdsource/` kopiert, damit ein frischer Start und die Demo-Autos weder eine Verbindung noch GitHub-Kontingent brauchen (docs/sources.de.md). Nach einer Änderung jenes Repositorys und **vor jedem Release**: `python tools/sync_stdsource.py <Ordner von ha-car-assistant-sources>` (es lässt zuerst `tools/check_source.py` laufen) und den Ordner committen; `python tools/sync_stdsource.py --check <Ordner>` vergleicht nur und endet mit Exit-Code 1, wenn die Kopie zurückliegt.

## Der Update-Check (vor einer größeren Version)
`python tools/upgrade_check.py` beantwortet eine Frage: *Was macht das Update mit den Daten von Leuten, die die App schon benutzen?* Die veröffentlichte Version (Standard `origin/main`, in einem vorübergehenden Worktree) macht mit ihrem eigenen Code einen Datenordner – erfundene Autos voller Daten, ein Auto mit Benzin und Gas, Arbeiten, eine angepasste Leiste und ein angepasstes Dashboard, gemischte Werkstatt-Schalter, ein Token der Plugin-API, eine Sicherung eines Autos und des ganzen Systems. Der neue Code dieses Checkouts startet auf einer KOPIE davon, und der Check prüft: die Migrationen (Schema, Unversehrtheit, jede Tabelle behält ihre Zeilen – nur was eine Migration mit Absicht entfernt, geht), jede Seite jedes Autos auf Deutsch und Englisch samt den alten Adressen, was anders gespeichert ist und was eine Person danach sieht, das Wiederherstellen der alten Sicherungen (ein Auto und das System) und dass die Plugin-API nur erweitert wird (jedes Feld, ein Token der alten Version geht weiter). `--big` fügt viele Zeilen hinzu, um die Migrationen zu messen, `--keep` behält den vorübergehenden Ordner. Ein gescheiterter Check hält die Veröffentlichung an.

## Die Developer-App

`carassistant-dev/` ist eine zweite App im selben Repository (*Car Assistant Developer*, Slug `carassistant_dev`, eigene Daten). Ihr Dockerfile lädt beim Bauen den Zweig `dev` herunter. Ihre Version ist die nächste Version plus ein Zähler (`0.5.1.3`) in `release.json` (`dev`): `python tools/release.py dev` für jeden Schritt, der als Update ankommen soll (`dev 0.5.2` beginnt eine neue Basis bei `.1`). Der Store liest die App-Liste aus `main`: nach `git push origin dev` also `tools/publish_dev.sh` ausführen, das legt nur den Ordner `carassistant-dev/` auf `main` (die veröffentlichte App dort bleibt unberührt). Geht ein Release nach `main` (`dev` mergen, `python tools/release.py set 0.5.1`), sofort die nächste Basis setzen: `python tools/release.py dev 0.5.2`. Beide Apps tragen die Markierung `stage` von Home Assistant (*stable*, *experimental*, *deprecated*): die veröffentlichte sagt `stable` – auch als Beta, denn die Beta ist UNSERE Bezeichnung in Version und Beschreibung –, und die Developer-App sagt `experimental`, damit Home Assistant bei ihr seinen Experimental-Hinweis (Badge) zeigt.

## Labels und Automatik

- Die Labels stehen in `.github/labels.yml`; *Actions → Sync labels → Run workflow* legt sie an.
- `.github/CODEOWNERS` lässt jeden Pull Request auf den Maintainer warten.
- `.github/dependabot.yml` schlägt Bibliotheks-Updates vor; `.github/workflows/ci.yml` lässt die Tests bei jedem Push und Pull Request laufen.

## Die Style-Sheets sauber halten

Das Aussehen der App steckt in zwei Dateien (`static/app.css`, darüber `static/pc-core.css`) und einer Regel: **eine Definition je Baustein** (siehe [design.de.md](design.de.md), „Die festen Bausteine“). Zwei kleine Werkzeuge halten sie ordentlich; lass sie ab und zu laufen und sieh danach jede Seite an (`python tools/make_screenshots.py`, vorher und nachher vergleichen):

- `python tools/css_tidy.py <datei.css> [--write]` entfernt Angaben, die eine spätere Regel mit demselben Selektor immer überschreibt.
- `python tools/css_prune.py <datei.css> [--write] [--list]` entfernt Selektoren, deren Klasse nirgends benutzt wird (Vorlagen, Skripte, Python); aus einem Präfix gebaute Klassen zählen als benutzt.

`tests/test_design_rules.py` bewacht den Rest: ausgeglichene Klammern (ein überzähliges `}` lässt den Browser still die nächste Regel überspringen), die Schriftgrößen-Skala, die Rundungen, eine Knopf-Regel, nur zwei Arten von Tab-Leisten.

## Die App im Browser und mit Übungsfotos prüfen

Vier kleine Werkzeuge in `tools/` (sie brauchen Google Chrome oder Chromium; das Foto-Werkzeug auch Tesseract) sehen sich die App an wie ein Mensch, auf einer vorübergehenden Installation mit ausgedachten Autos - von einer echten Installation wird nichts gelesen:

- `python tools/check_alignment.py` - öffnet jede Seite der *Weiteres*-Liste und misst, dass der erste Block, der Titel und der Abstand zur Liste auf einer Linie liegen (siehe [Design](design.de.md)); `tests/test_page_alignment.py` führt es aus.
- `python tools/check_headings.py` - öffnet jede Seite der *Weiteres*-Liste und prüft, dass jede allein stehende Überschrift die Abschnittsbeschriftung des [Design-Buchs](design.de.md) ist (11 px, Großbuchstaben, gedämpft, linksbündig); `tests/test_page_headings.py` führt es aus.
- `python tools/check_ui.py [--width 360] [--lang de]` - öffnet jede Seite (aufgeklappte Formulare inklusive) und misst die festen Regeln: kein Knopf bricht um, eine Knopfreihe ist eine Zeile und eine Höhe, eine Hauptaktion je Karte, Formularleisten unten rechts, Tippflächen ab 30 px, jeder Knopf hat einen Namen und jedes Feld eine Beschriftung, nichts ist breiter als der Bildschirm; `tests/test_page_ui.py` führt Deutsch bei 320 und 375 px und Englisch breit aus.
- `python tools/perf_sweep.py [--cars 15] [--scale 1]` - baut eine temporäre Installation mit 15 Autos und tausenden Zeilen je Auto (Stände, Tankungen, Fahrten mit Punkten, Spur, Signalverlauf ...), öffnet jede erreichbare Seite und listet die langsamsten; es schlägt fehl, wenn eine Seite mehr als `--limit` ms braucht (110), `--profile SEITE` zeigt, wohin die Zeit einer Seite geht. Zuletzt gemessen: jede Seite unter 76 ms bei `--scale 1`, die Fahrten-Seiten etwa 280 ms bei der fünffachen Datenmenge.
- `tools/check_all.sh` - die Prüfungen des CI auf dem eigenen Rechner (Stil und jeder Test, parallel und schonend: `CA_JOBS=2` für weniger gleichzeitig); die Push-Sperre `tools/hooks/pre-push` (eingeschaltet mit `git config core.hooksPath tools/hooks`) führt dasselbe Skript aus und überspringt einen Stand, der schon bestanden hat. Sie braucht ein venv mit den Anforderungen, `pytest`, `pytest-xdist` und `ruff` - standardmäßig `~/.venvs/car-assistant`, oder das in `CA_VENV` genannte. Ein Push einer langen Prüfung kann von GitHub abgebrochen werden (die Verbindung ruht derweil): `-o ServerAliveInterval=15` in den `ssh`-Befehl des Repositorys (`core.sshCommand`).
- `tools/ci_wait.sh [SHA]` - wartet auf das CI eines Commits und zeigt einen roten Lauf mit seinen fehlgeschlagenen Tests. Die anonyme GitHub-API erlaubt 60 Abfragen pro Stunde für alle hinter einer Internetadresse (die eigenen Quellen-Prüfungen der App zählen mit); ein Token für öffentliche Daten ohne jedes Recht (*Settings -> Developer settings -> Fine-grained tokens -> Public repositories, read-only*) in `GITHUB_TOKEN` oder in `~/.config/car-assistant/github-token` hebt das auf 5000 - nie ins Repository oder in einen Chat.
- Halte die Arbeitskopie aus iCloud (*Schreibtisch & Dokumente*) und aus der Reichweite eines Indexierers heraus, wo es geht: tausende kleine Dateien, die sich mit jedem Testlauf ändern, bremsen einen Rechner, und Datenbanken bekommen „Konfliktkopien" (`carassistant 2.db`). Ein Ordner namens `etwas.nosync` wird nicht synchronisiert (der Ordner `data/` dieses Repositorys ist einer, `data` ist ein Link darauf).
- Ein rotes CI: das Log ist nur angemeldet lesbar, aber jeder fehlgeschlagene Test steht auch als *Annotation*, die die öffentliche API zeigt (`curl https://api.github.com/repos/<Besitzer>/<Repo>/check-runs/<id>/annotations`) - siehe `pytest_terminal_summary` in `tests/conftest.py`.
- `python tools/smoke_crawl.py` - geht durch alle Seiten (ein paar Minuten) und meldet einen Serverfehler, einen Skriptfehler, eine fehlgeschlagene Anfrage oder eine verletzte Regel der Content Security Policy; ein kurzer Gang läuft als `tests/test_smoke_crawl.py`.
- `python tools/ocr_bench.py` - liest jedes Foto des **Übungssatzes** (`tools/practice_photos.py`: ausgedachte Tachos und Tankbelege in mehreren Stilen und Sprachen, jedes mit seiner richtigen Antwort) wie es ist und so schlecht, wie ein Handy es machen kann (unscharf, dunkel, schief, klein, stark komprimiert, mit Spiegelung) und zählt die richtigen Antworten. Vor und nach einer Änderung des Lesens ausführen: Die Zahl darf nicht sinken (saubere Fotos: `tests/test_ocr_practice.py`). `python tools/practice_photos.py <Ordner>` schreibt die Fotos und ihre Antworten, zum Üben von Hand.
- `python tools/practice_registration.py --bench [n]` macht dasselbe für den **Fahrzeugschein**: drei ausgedachte Fahrzeugscheine (Diesel, Benzin, Elektro; jeder Wert erfunden, der Halter ist der Standard-*Mustermann*) als Fotos mit jedes Mal anderem Rauschen, Licht und Unschärfe, gelesen mit der echten Texterkennung; gezählt werden die Felder, die richtig, falsch (und davon die, die die Seite sicher genannt hätte - die Zahl, auf die man achtet) und fehlend waren. `python tools/practice_registration.py <Ordner>` schreibt die Fahrzeugscheine und ihre Antworten (`answers.json`).
- `python tools/make_screenshots.py` - die Bilder der Dokumentation (siehe seine Beschreibung); `tools/cdp.py` ist der kleine DevTools-Client, den die Werkzeuge gemeinsam nutzen (`CA_CHROME_CPU_THROTTLE=6` macht Chrome sechsmal langsamer – so findet man die Zeitprobleme eines langsamen Rechners wie des CI, bevor er sie findet).

## Die Dokumentations-Webseite

Die Seiten in `docs/` sind auch eine Webseite (<https://matze89x.github.io/ha-car-assistant/de/>): mit Menü, Suche und Sprachumschalter, gemacht aus genau denselben Dateien - nichts wird doppelt geschrieben. `mkdocs.yml` (das Menü, die Farben, die Sprachen) und `docs-site/` (die genauen Versionen der Werkzeuge und das Skript `build_site.py`) bauen sie mit *Zensical*; `.github/workflows/docs.yml` baut sie bei jeder Änderung der Seiten auf `main` und veröffentlicht sie (GitHub Pages). Ein Pull Request baut sie nur, so wird ein kaputter Link gefunden, bevor er übernommen wird.

- Auf dem eigenen Rechner ansehen: `pip install -r docs-site/requirements.txt && python docs-site/build_site.py --serve`, dann `http://127.0.0.1:8000/ha-car-assistant/` öffnen (Englisch und Deutsch, der Sprachumschalter funktioniert). `python docs-site/build_site.py --strict` schlägt bei einem kaputten Link oder Anker fehl, wie der Workflow.
- Eine neue Seite: `docs/<name>.md` und `docs/<name>.de.md` schreiben, sie in das Verzeichnis `docs/README.md` / `README.de.md`, in die Startseite und in die `nav` von `mkdocs.yml` eintragen (mit ihrem deutschen Namen unter `nav_translations`); `tests/test_docs_site.py` prüft das alles.
- Ein Link auf eine andere Seite der Doku bleibt relativ (`guide.de.md`, auch mit Anker); ein Link auf alles andere im Repository (eine Quelldatei, die Beispielpakete, das Änderungsprotokoll) ist eine volle GitHub-Adresse - die Webseite enthält nur die Seiten und ihre Bilder.
- Vor einer Liste steht eine Leerzeile, und eine Liste in einer Liste ist um vier Leerzeichen eingerückt: Der Markdown-Leser der Webseite ist strenger als der von GitHub.
- Was nur im Repository Sinn hat, steht zwischen `<!-- repo-only:start -->` und `<!-- repo-only:end -->` (die Webseite lässt es weg). Die Sprachzeile oben auf einer Seite fehlt auf der Webseite ebenfalls: Ihre Kopfzeile hat einen Sprachumschalter.
- Die Webseite wurde bis 2026-11 mit *Material for MkDocs* gebaut; es bekommt nur noch bis Mai 2027 Sicherheitskorrekturen, deshalb ist sie zu seinem weiter gepflegten Nachfolger *Zensical* umgezogen (er liest dieselbe `mkdocs.yml`). Zensical baut jeweils eine Sprache und hat weder das Sprach-Plugin noch Haken, darum macht `docs-site/build_site.py` aus `docs/` ein englisches und ein deutsches Projekt (aus `seite.de.md` wird `seite.md` des deutschen), baut beide und lässt den Sprachumschalter auf dieselbe Seite der anderen Sprache zeigen. Zensical ist in der Beta (0.1.x) bis etwa Februar 2027: `docs-site/requirements.txt` wird erst geändert, nachdem ein Bau mit der neuen Version gut aussieht. Sein Theme bringt die Bibliothek für die Diagramme der Architektur-Seite selbst mit - die Webseite fragt keinen anderen Server nach etwas.

## Einstellungen des Repositorys (einmalig)

Eine kurze Liste steht in der Checkliste des Maintainers: eine Regel für `main` (Pull Request, CI muss grün sein, Code-Owner-Prüfung, kein Force-Push), Freigabe in *Actions* für Erstbeitragende und ein Nur-Lese-Token, *Discussions* an, private Meldung von Sicherheitslücken, Dependabot-Warnungen, Secret Scanning mit Push Protection und *Pages* mit der Quelle *GitHub Actions* für die Dokumentations-Webseite (Einstellungen → Pages).
