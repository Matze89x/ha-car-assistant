-- the oldest Car Assistant a package of a source can run on (min_app of its index entry, docs/sources.md): an update or an install is only offered when this
-- installation is at least that new; an empty text = every version
ALTER TABLE source_packages ADD COLUMN min_app TEXT NOT NULL DEFAULT '';
