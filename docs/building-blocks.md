# One set of building blocks for plugins and integrations

🇬🇧 English · [🇩🇪 Deutsch](building-blocks.de.md)

> **Draft (2026-12-19), not built yet.** This page says what we want to build and why; nothing here changes how existing plugins and integrations work. Every step is announced in the changelog, old manifests keep working (see [Stability and compatibility](api.md)).

## The goal

A package (a plugin or an integration) describes its pages in `plugin.json` with **building blocks that the app draws itself**: the same look, the same behaviour, **no CSS and no HTML from you**. Someone who writes a package with an AI assistant gets a page that looks like the rest of the app, and a plugin and an integration use exactly the same blocks.

## What we found

- Drawn pages (list, table, text, display with rings and bars, chart, plan) exist **only for integrations**. A plugin can only show the page of its own service (a frame).
- Two field vocabularies exist: 9 types for entries on a page, 23 for settings. They should be one.
- Buttons exist only on the tile of a package and in its settings, not on a page or a row.
- A page has exactly one kind; blocks cannot be mixed.
- The text page has only headings, paragraphs and lists; no links, no callouts, no buttons.
- A manual for a package is a page of its service. There is no block for it.

## Built so far

- **Step 1 (0.8.22): drawn pages for plugins.** `pagemods.active_modules` lists plugins and integrations with the same code; a plugin describes `display`, `table`, `chart`, `text` and list pages exactly like an integration.
- **Step 2 (0.8.22): link and button in a text page.** `{"link": {"url": "https://…", "label"}}` and `{"button": "<id>"}` next to headings, paragraphs and lists; the button is the one of the package's tile (same route, same question before a dangerous command).
- **A tester package** (`tools/design_pages.py`): every kind of page in one made-up package, drawn for a plugin and for an integration; `tests/test_design_pages.py` keeps it complete. Upload it to try a new look: `python tools/design_pages.py [plugin|integration] > plugin.json`. (The settings counterpart is `tools/design_variants.py`.) The Developer add-on offers it in the package lists as *Design pages* (plugin) and *Design pages (integration)*.
- **Step 3 (0.8.22): reminder rules for plugins.** `reminders` in the `plugin.json` of a plugin now run like those of an integration.
- **Step 4 (0.8.22): a switch asks before it goes off** (`confirm_off`).
- **Step 5 (0.8.22): tables** sort, filter, show a symbol per row and carry buttons per row (`sort`, `filter`, `icon_field`, `row_key`, `row_buttons`).

## The plan, in small steps

1. **Capabilities instead of `kind ==`.** What a package may do (token, Plugin API, claims, connector, bridge) stays tied to what it is. Everything that only *draws* (pages, reminders, tiles, popup) opens for both. A plugin can then draw a display page too.
2. **One field vocabulary** for entries and settings (`show_if`, `group`, `columns`, `unit`, `help_fold` everywhere).
3. **One action object** `{page | step | app | route | command | url, confirm, when, icon}` on the tile, in settings, in a page block and on a row. Only `route` and `command` need a service; a command always asks the person first and leaves a line in the log.
4. **A page is a list of blocks** (head, notice, text, fields, table, display items, chart, buttons, files, status line, map). The existing kinds become presets of it.
5. **A `help` block** (text and https links) for a manual and for the (?) link of a package, so a package does not need a service page just for a manual.
6. **Long lists work like everywhere in the app:** one batch (the person's choice of 10 / 25 / 50 / 100, ten to start with), the next one loads while scrolling.
7. **One reference generated from the blocks** (`docs/blocks.md`), and a test that fails when a block has no validator, no template, no text in every language or no example.

## What must not get lost

The history and charts of a package, the fault list and scan history, the rings with their lines, the person's own limits and colours per tile, and everything already saved. New pages may never break an old package; `min_app` stays the way to ask for a newer app.

## Open questions for the owner

- Should a plugin also be allowed to *draw* the pages (not only to feed them)? We propose yes, because a plugin is often the one that knows the data best.
- Which blocks first? We propose: the shared action object, the `help` block, mixed pages.
