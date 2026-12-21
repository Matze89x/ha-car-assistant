-- The points of a drive that is still running (trips.py: no trip yet). Without it every Home of a car that is live walked its whole track.
CREATE INDEX IF NOT EXISTS idx_vehicle_track_open ON vehicle_track (vehicle_id, ts) WHERE trip_id IS NULL;
