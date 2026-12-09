# Adding a language

🇬🇧 English · [🇩🇪 Deutsch](translating.de.md) · [🇵🇱 Polski](translating.pl.md)

A language is **one file**: `carassistant/app/carassistant/locales/<code>.json` (for example `fr.json`, `es.json`, `pt-br.json`). Nothing else has to change – the language appears in the first-start question and under *Settings → Language* by itself.

```json
{
  "_name": "Français",
  "_date": "%d/%m/%Y",
  "_dir": "ltr",
  "nav.home": "Accueil",
  "nav.more": "Plus"
}
```

- `_name` – the language's name in itself (shown in the lists). `_date` – date format ([strftime](https://strftime.org)). `_dir` – `ltr` (default) or `rtl` for right-to-left scripts.
- `_decimal`, `_group`, `_min_group` (all optional) – how numbers are written: the sign before the decimals (`","`), the sign between groups of three digits (`"\u00a0"` is a no-break space, `"."`, `"'"`) and how many digits must stand in front of the first group sign (`1` writes 1,234 – the default; `2` writes 1234 but 12 345, as in Polish). Without them numbers are written the English way (1,234.5). The currency is not part of the language: it is chosen under *Settings → Region* (`PLN`, `CZK` ... are there; the symbol follows the number).
- All other keys are the texts. Take the keys and the English texts from `EN` in `carassistant/app/carassistant/i18n.py`; keep placeholders such as `{n}` or `{name}` exactly as they are.
- **You do not have to translate everything.** A missing key falls back to English, so a partial translation already works.
- The code is lower-case, 2–3 letters, optionally with a region (`pt-br`).

**Counts.** A text with `{n}` can have its own form for a count: `<key>_zero` (none), `<key>_one` (1) and `<key>_other` (everything else); the plain `<key>` is the text for all counts that have no form of their own. English and German need only `one` and `other`. Polish also has `<key>_few` (2–4, 22–24 ... – “2 pliki”) and uses the plain text for “many” (“5 plików”); `pl.json` is a complete example. The rule of a language is written in `PLURALS` in `carassistant/app/carassistant/i18n.py` (a few lines; a language that is not listed there knows `one` and `other`). Where one text is right for every count (“Entries: {n}”), nothing of this is needed.

Check your file with `pytest tests/test_i18n.py`: it verifies that every key exists in English and that the placeholders match.

**The manual.** The (?) behind a heading or at the right end of a page head opens the matching place of this manual in the language of the system. A language without manual pages of its own opens the English ones, so nothing is needed for it. To translate the manual too: make `docs/<page>.<code>.md` for every page (a page without a twin stays on the site as the English page with a note - German and Polish are there already; the site builder is `docs-site/build_site.py`, the names of the menu are in `mkdocs.yml`), add the code to `DOCS_LANGUAGES` in `carassistant/app/carassistant/links.py` and write the anchor of the translated heading next to the English one in `carassistant/app/carassistant/helplinks.py` (the anchor is the heading in lower case, spaces as hyphens, without punctuation); `pytest tests/test_help_links.py` says which heading is missing.
