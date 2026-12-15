-- fault_catalog: the list of fault texts a plugin delivered for ONE car (faultcatalog.py): control unit + number -> display code + text in English / German.
-- fault_catalog_info: which version of the list it is, how many entries, and the token that delivered it (the list goes with that plugin).
CREATE TABLE fault_catalog (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    unit_id    TEXT NOT NULL,
    num        TEXT NOT NULL,
    code       TEXT NOT NULL DEFAULT '',
    en         TEXT NOT NULL DEFAULT '',
    de         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (vehicle_id, unit_id, num)
) WITHOUT ROWID;
CREATE TABLE fault_catalog_info (
    vehicle_id INTEGER PRIMARY KEY REFERENCES vehicles(id) ON DELETE CASCADE,
    version    TEXT NOT NULL DEFAULT '',
    n          INTEGER NOT NULL DEFAULT 0,
    updated    TEXT NOT NULL,
    token_id   INTEGER
);
