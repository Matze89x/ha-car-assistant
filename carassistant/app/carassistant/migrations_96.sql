-- fault codes a person has put aside. hidden_codes: for good ("never show this one"). done_codes: this occurrence is dealt with - one row each time,
-- never merged; the same code in a LATER scan shows again. Nothing of this happens in the car.
CREATE TABLE hidden_codes (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    unit_id    TEXT NOT NULL,
    code       TEXT NOT NULL,
    unit_name  TEXT NOT NULL DEFAULT '',
    text       TEXT NOT NULL DEFAULT '',
    hidden_at  TEXT NOT NULL,
    PRIMARY KEY (vehicle_id, unit_id, code)
);
CREATE TABLE done_codes (
    id         INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    unit_id    TEXT NOT NULL,
    code       TEXT NOT NULL,
    unit_name  TEXT NOT NULL DEFAULT '',
    text       TEXT NOT NULL DEFAULT '',
    scan_ts    TEXT NOT NULL,
    kind       TEXT NOT NULL DEFAULT 'done',  -- done | hushed (deleted, still dealt with) | gone, stored (a row the app made, deleted)
    done_at    TEXT NOT NULL
);
CREATE INDEX idx_done_codes_vehicle ON done_codes(vehicle_id);
