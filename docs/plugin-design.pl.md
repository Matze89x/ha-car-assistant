# Wygląd wtyczki

[🇬🇧 English](plugin-design.md) · [🇩🇪 Deutsch](plugin-design.de.md) · 🇵🇱 Polski

Stronę ustawień wtyczki rysuje sam Car Assistant, więc **bez własnego CSS** wygląda jak reszta aplikacji. Ta strona podaje kilka zasad, pola nadające wygląd i pełny przykład. Jest dla ludzi i asystentów AI (zobacz [Wtyczka z asystentem AI](plugin-ai.pl.md)). Wszystko tu jest opcjonalne: wtyczka, która z tego nie korzysta, działa i wygląda jak dotąd.

## Zasady w skrócie

1. **Jedna krótka wskazówka.** Pole ma `label` i w razie potrzeby JEDNĄ krótką `help` (około 120 znaków, twardy limit 300). Wyjaśnienia należą na osobną stronę instrukcji (`kind: "frame"`), nie na stronę ustawień.
2. **Bez symbolu przy wierszu.** `help` pola pojawia się jako mały szary tekst; `help_fold: true` składa go za małą strzałką.
3. **Zakładki na tematy, sekcje na grupy.** Zakładka to temat (`label` do 40 znaków, opcjonalnie `icon`). `section` grupuje pola w zakładce; nie zaczynaj zakładki sekcją, która tylko powtarza jej nazwę.
4. **Rzadkie składaj.** Ustawienia dla ekspertów trafiają do `group` (złożona, chyba że `open: true`).
5. **Zapisz jest na dole po prawej, inne przyciski po lewej.** Robi to aplikacja.
6. **Symbole pochodzą z zestawu aplikacji** (`icon` przy wtyczce, zakładce, sekcji lub grupie). Nieznana nazwa jest odrzucana.
7. **Karta ma około sześciu pól albo jeden temat.** Więcej: podziel na zakładki lub grupy.

## Środki

| Klucz | Gdzie | Co robi |
|---|---|---|
| `icon` | wtyczka, `tab`, `section`, `group` | symbol z zestawu aplikacji (na przykład `settings`, `tools`, `bell-outline`, `ev-station`; wszystkie nazwy: `python tools/check_plugin.py --icons`) |
| `columns: 2` | `tab` | dwie kolumny pól od szerokości tabletu (jedna na telefonie); `section`, `group`, listy i pola tekstowe zajmują całą szerokość |
| `help` | `tab` | kafelka informacyjna na górze karty: jedno, dwa proste zdania, co tu robić (nie liczy się do 40 wpisów; tłumaczenie w `l10n`) |
| `l10n.<lang>.name_label` / `value_label` | `list` | nazwy dwóch komórek listy w innym języku |
| `wide: true` | pole | zajmuje całą szerokość w zakładce dwukolumnowej |
| `help_fold: true` | pole | wskazówka się składa (dotknięcie ją otwiera) |
| `type: "group"` | ustawienia | składana grupa: każde pole po niej należy do niej do następnej `group` lub `section`; `label`, `help`, `icon`, `open`, `show_if` |
| `style: "segmented"` | `select`, `radio` | opcje w jednym rzędzie (2 do 6), wybrana zaznaczona |
| `style: "chips"` | `multiselect` | opcje jako klikane znaczniki zamiast wierszy z przełącznikami |
| `copy: true` | `value` | przycisk *Kopiuj* obok wartości (adres, który trzeba wkleić gdzie indziej) |

Pierwsza karta wtyczki to zawsze *Ogólne* aplikacji (logowanie, token, dziennik i odinstalowanie), niezależnie od nazwy: Twoja pierwsza własna karta jest *drugą*, albo umieść pierwsze ustawienia przed każdym `tab`, wtedy też znajdą się w *Ogólne*.

Istniejące typy (`text`, `password`, `number`, `slider`, `bool`, `select`, `radio`, `multiselect`, `list`, `textarea`, `color`, `date`, `time`, `url`, `email`, `value`, `info`, `section`, `tab`) i `show_if` opisuje [Wtyczki](plugins.pl.md).

## Strony własnej usługi (`kind: "frame"`)

Strona usługi pojawia się w ramce. Załaduj zestaw aplikacji przez parametr `kit` (`/frame-kit.css?theme=<wygląd>`) i buduj z tych klas: `.stack` (kolumna okien z JEDNYM odstępem), `.card`, `.hint`, `.fields` / `.fields.cols` (dwie kolumny od 700 px), `.rows` (linie między wierszami, żadnej na brzegu), `.row` (nazwa po lewej, wartość po prawej), `.switch-row` z `input.switch` (okrągły przełącznik), `.seg` (przyciski wyboru), `.steps` z `li.done|run|err|wait` (postęp), `.fold` (składane), `.empty`, `.badge`, `.notice`, `.bar` (inne przyciski po lewej, główna akcja po prawej). Strona dostaje `lang` w adresie: pisz teksty dla niego, a w razie braku po angielsku.

## Pełny przykład

```json
{
  "id": "example-charger",
  "name": "Example charger",
  "version": "1.0",
  "kind": "plugin",
  "icon": "ev-station",
  "settings": [
    {"type": "tab", "id": "main", "label": "Charger", "icon": "ev-station", "columns": 2},
    {"key": "status", "type": "value", "label": "Status", "state": {"ok": ["Ready"], "warn": ["Waiting"]}},
    {"key": "address", "type": "value", "label": "Address", "copy": true},
    {"key": "mode", "type": "select", "style": "segmented", "label": "Mode", "default": "normal",
     "options": [{"value": "normal", "label": "Normal"}, {"value": "eco", "label": "Eco"}, {"value": "fast", "label": "Fast"}]},
    {"key": "limit", "type": "slider", "label": "Charging limit", "min": 50, "max": 100, "step": 5, "unit": "%", "default": "80"},
    {"type": "section", "label": "Messages", "icon": "bell-outline"},
    {"key": "notify", "type": "bool", "label": "Tell me when it is full", "help": "A message on your phone.", "help_fold": true},
    {"key": "services", "type": "multiselect", "style": "chips", "label": "Show", "options": [{"value": "a", "label": "Cost"}, {"value": "b", "label": "Power"}]},
    {"type": "group", "label": "Expert", "icon": "tools", "help": "Only change this if you know why."},
    {"key": "poll", "type": "number", "label": "Ask every (seconds)", "default": "60", "wide": true},
    {"type": "tab", "id": "more", "label": "More"},
    {"key": "note", "type": "textarea", "label": "Note"}
  ]
}
```

Sprawdź go poleceniem `python tools/check_plugin.py <folder>`: ostrzega przed długimi wskazówkami, zakładką zaczynającą się sekcją, więcej niż około sześcioma polami w zakładce bez grupy i nieznanymi symbolami.
