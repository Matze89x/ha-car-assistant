-- Diagnostic scans (scans.py): a plugin that reads the control units of a car (OBD2 and the like) delivers ONE report per scan; the app only keeps and
-- shows it (the app never talks to a car). The findings of a scan are one JSON text: they are read as a whole, never searched, so no second table is needed
-- and the backup of a car carries them like any other list.
CREATE TABLE vehicle_scans (
  id          INTEGER PRIMARY KEY,
  vehicle_id  INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  ts          TEXT NOT NULL,             -- when the scan was made (UTC, ISO)
  odometer_km REAL,
  source      TEXT,                      -- who delivered it: "<plugin> <version>"
  n_units     INTEGER NOT NULL DEFAULT 0, -- control units that answered
  n_codes     INTEGER NOT NULL DEFAULT 0, -- fault codes in all of them
  report      TEXT NOT NULL              -- {"units": [{"id", "name", "codes": [{"code", "text", "status", "count", "freeze": {}}], "info": {}}], "values": {}}
);
CREATE INDEX idx_vehicle_scans ON vehicle_scans(vehicle_id, ts);
