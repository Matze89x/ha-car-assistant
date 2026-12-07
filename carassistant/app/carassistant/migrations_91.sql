-- the name and the description of a package of a source in other languages (the ``l10n`` of its index entry, docs/sources.md), as JSON; an empty text = only the one language
ALTER TABLE source_packages ADD COLUMN l10n TEXT NOT NULL DEFAULT '';
