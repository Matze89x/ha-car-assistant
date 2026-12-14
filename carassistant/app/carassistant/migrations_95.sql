-- own names for places ("Home"): shown instead of the address of a trip's start or end; the trip itself keeps the address
CREATE TABLE place_aliases (
    id         INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    lat        REAL NOT NULL,
    lon        REAL NOT NULL,
    radius_m   INTEGER NOT NULL DEFAULT 25
);
CREATE INDEX idx_place_aliases_vehicle ON place_aliases(vehicle_id);
-- the street of a tracked trip's start and end, as far as the car or the map named it (shown in the opened trip)
ALTER TABLE trips ADD COLUMN start_street TEXT;
ALTER TABLE trips ADD COLUMN end_street TEXT;
