-- battery12_days: the weakest reading of the 12 V battery per car and day (battery12.py), for the history on its tile on Home. Kept for 35 days.
CREATE TABLE battery12_days (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    day        TEXT NOT NULL,
    volts      REAL,
    pct        REAL,
    PRIMARY KEY (vehicle_id, day)
) WITHOUT ROWID;
