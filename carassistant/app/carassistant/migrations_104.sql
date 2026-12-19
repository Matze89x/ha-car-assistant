-- series_samples: measured values over time that a plugin sends for the big chart of a ``chart`` page (seriesdata.py): one row per series and second,
-- the drive it belongs to (a cut mark where it changes). Kept at most 50000 samples per series and 60 series per car (the oldest go first).
CREATE TABLE series_samples (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    series     TEXT NOT NULL,
    t          INTEGER NOT NULL,
    v          REAL NOT NULL,
    drive      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (vehicle_id, series, t)
) WITHOUT ROWID;
