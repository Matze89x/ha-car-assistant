-- the standing picture of what a plugin sent: ONE row per name with its last value and time (the block "Current state" of the log of a plugin)
CREATE TABLE plugin_state (
  vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  addon_id   TEXT NOT NULL,
  grp        TEXT NOT NULL,   -- where it came from: signals | data | settings | page:<page>[|<heading>]
  name       TEXT NOT NULL,
  value      TEXT NOT NULL,
  ts         TEXT NOT NULL,
  PRIMARY KEY (vehicle_id, addon_id, grp, name)
) WITHOUT ROWID;
