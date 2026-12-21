-- The route of a drive that is a few days old: ONE packed record instead of a row per point (routes.py). Rows and record never stand side by side.
CREATE TABLE trip_packed (
  trip_id INTEGER PRIMARY KEY REFERENCES trips(id) ON DELETE CASCADE,
  n       INTEGER NOT NULL,
  first_seq INTEGER NOT NULL DEFAULT 0,  -- (drives of older versions count from 1: the numbers come back as they were)
  data    BLOB NOT NULL
);
CREATE TRIGGER trip_points_not_while_packed BEFORE INSERT ON trip_points WHEN EXISTS (SELECT 1 FROM trip_packed WHERE trip_id = NEW.trip_id)
BEGIN SELECT RAISE(ABORT, 'the route of this trip is packed: unpack it first (routes.unpack)'); END;
