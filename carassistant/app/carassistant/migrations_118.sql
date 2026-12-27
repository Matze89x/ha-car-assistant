-- the category and the driver of a drive: the VALUE stands on the trip (no link to a list, so a list entry can go and every trip keeps it). driver_manual = a
-- person set the driver on the trip: what a channel reports later never writes over it. vehicle_track.driver = who was reported when the position arrived ("" =
-- nobody was named, NULL = nothing was said; the trip is made later, the next driver may have been set by then). trip_names = the two lists a person picks from
-- (kind 'category' | 'driver'), for the whole installation. A row with builtin set says that one of the categories every installation begins with (private,
-- business, commute - its key stays on the trips) was renamed (name, empty = not) or taken off the choice (off).
ALTER TABLE trips ADD COLUMN driver TEXT;
ALTER TABLE trips ADD COLUMN driver_manual INTEGER NOT NULL DEFAULT 0;
ALTER TABLE vehicle_track ADD COLUMN driver TEXT;
CREATE TABLE trip_names (
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  name TEXT NOT NULL,
  builtin TEXT,
  off INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX trip_names_one ON trip_names(kind, name) WHERE builtin IS NULL;
CREATE UNIQUE INDEX trip_names_builtin ON trip_names(builtin) WHERE builtin IS NOT NULL;
