-- Driving style (drivestyle.py): what one recorded drive says about HOW it was driven, worked out once from its positions and kept here, so that the Home tile and the
-- analysis do not read thousands of points on every visit. One row per drive that has positions; it is worked out again when a position is added or the way of
-- counting changes (``version``), and it goes with its trip. Nothing here is entered by a person and nothing is needed to restore a car (it comes back by itself).
CREATE TABLE trip_style (
    trip_id   INTEGER PRIMARY KEY REFERENCES trips(id) ON DELETE CASCADE,
    version   INTEGER NOT NULL,
    last_seq  INTEGER NOT NULL,            -- the last position the figures were made from (a drive that grows is worked out again)
    valid     INTEGER NOT NULL DEFAULT 0,  -- 1: long enough to say something (a few kilometres and minutes of driving)
    km        REAL NOT NULL DEFAULT 0,
    moving_s  REAL NOT NULL DEFAULT 0,     -- seconds in motion
    idle_s    REAL NOT NULL DEFAULT 0,     -- seconds standing
    acc_p90   REAL,                        -- strong end of the accelerations (m/s2)
    brk_p90   REAL,                        -- strong end of the brakings (m/s2)
    lat_p90   REAL,                        -- strong end of the sideways force in bends (m/s2)
    acc_n     INTEGER NOT NULL DEFAULT 0,  -- hard accelerations, brakings and bends (each counted once, not once per measuring point)
    brk_n     INTEGER NOT NULL DEFAULT 0,
    lat_n     INTEGER NOT NULL DEFAULT 0,
    calm_s    REAL NOT NULL DEFAULT 0,     -- seconds with an even speed
    swings    INTEGER NOT NULL DEFAULT 0,  -- speed up and down again by 10 km/h or more
    fast_s    REAL NOT NULL DEFAULT 0,     -- seconds above 130 km/h
    top_kmh   REAL,
    score     INTEGER                      -- 0 to 100 for this drive alone (None while it is too short)
);
