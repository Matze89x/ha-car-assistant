-- raw data of a plugin: per field the last value it sent and what became of it (rawdata.py); one row per install, gone with it
CREATE TABLE IF NOT EXISTS plugin_raw (
  addon_pk INTEGER PRIMARY KEY REFERENCES vehicle_addons(id) ON DELETE CASCADE,
  data     TEXT NOT NULL
);
