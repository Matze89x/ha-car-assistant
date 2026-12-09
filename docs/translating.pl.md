# Dodawanie języka

[🇬🇧 English](translating.md) · [🇩🇪 Deutsch](translating.de.md) · 🇵🇱 Polski

Język to **jeden plik**: `carassistant/app/carassistant/locales/<kod>.json` (na przykład `fr.json`, `es.json`, `pt-br.json`). Nic więcej nie trzeba zmieniać – język sam pojawia się w pytaniu przy pierwszym uruchomieniu i w *Ustawienia → Język*.

```json
{
  "_name": "Français",
  "_date": "%d/%m/%Y",
  "_dir": "ltr",
  "nav.home": "Accueil",
  "nav.more": "Plus"
}
```

- `_name` – nazwa języka w nim samym (pokazywana na listach). `_date` – format daty ([strftime](https://strftime.org)). `_dir` – `ltr` (domyślnie) albo `rtl` dla pism pisanych od prawej do lewej.
- `_decimal`, `_group`, `_min_group` (wszystkie opcjonalne) – jak zapisuje się liczby: znak przed częścią dziesiętną (`","`), znak między grupami trzech cyfr (`" "` to twarda spacja, `"."`, `"'"`) oraz ile cyfr musi stać przed pierwszym znakiem grupy (`1` zapisuje 1,234 – to wartość domyślna; `2` zapisuje 1234, ale 12 345, jak w polskim). Bez nich liczby zapisują się po angielsku (1,234.5). Waluta nie jest częścią języka: wybiera się ją w *Ustawienia → Region* (są tam `PLN`, `CZK` ...; symbol idzie za liczbą).
- Wszystkie pozostałe klucze to teksty. Klucze i angielskie teksty weź z `EN` w `carassistant/app/carassistant/i18n.py`; symbole zastępcze, takie jak `{n}` czy `{name}`, zostaw dokładnie takie, jakie są.
- **Nie musisz tłumaczyć wszystkiego.** Brakujący klucz wraca do angielskiego, więc tłumaczenie częściowe już działa.
- Kod pisze się małymi literami, 2–3 litery, ewentualnie z regionem (`pt-br`).

**Liczby mnogie.** Tekst z `{n}` może mieć własną formę dla liczby: `<klucz>_zero` (zero), `<klucz>_one` (1) i `<klucz>_other` (wszystko inne); zwykły `<klucz>` to tekst dla wszystkich liczb bez własnej formy. Angielski i niemiecki potrzebują tylko `one` i `other`. Polski ma dodatkowo `<klucz>_few` (2–4, 22–24 ... – „2 pliki”) i bierze zwykły tekst dla „wielu” („5 plików”); `pl.json` jest kompletnym przykładem. Reguła języka jest zapisana w `PLURALS` w `carassistant/app/carassistant/i18n.py` (kilka linijek; język, którego tam nie ma, zna `one` i `other`). Gdy jeden tekst pasuje do każdej liczby („Wpisy: {n}”), nic z tego nie jest potrzebne.

Sprawdź swój plik poleceniem `pytest tests/test_i18n.py`: test sprawdza, czy każdy klucz istnieje po angielsku i czy symbole zastępcze się zgadzają.

**Podręcznik.** Znak (?) za nagłówkiem albo na prawym końcu nagłówka strony otwiera odpowiednie miejsce tego podręcznika w języku systemu. Język bez własnych stron podręcznika otwiera angielskie, więc nic nie trzeba robić. Żeby przetłumaczyć też podręcznik: utwórz `docs/<strona>.<kod>.md` dla każdej strony (strona bez tłumaczenia zostaje na stronie internetowej jako strona angielska z uwagą – niemiecki i polski już tam są; stronę buduje `docs-site/build_site.py`, nazwy menu są w `mkdocs.yml`), dopisz kod do `DOCS_LANGUAGES` w `carassistant/app/carassistant/links.py` i zapisz kotwicę przetłumaczonego nagłówka obok angielskiej w `carassistant/app/carassistant/helplinks.py` (kotwica to nagłówek małymi literami, spacje jako myślniki, bez znaków interpunkcyjnych); `pytest tests/test_help_links.py` powie, którego nagłówka brakuje.
