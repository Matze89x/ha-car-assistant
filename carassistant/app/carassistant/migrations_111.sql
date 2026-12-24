-- The raw values a plugin sends for its rows (POST /api/v1/vehicles/<id>/rows, feature rows-raw): the last value per row, of one plugin of one car.
CREATE TABLE row_values (
  vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  addon_id   TEXT NOT NULL,
  row_id     TEXT NOT NULL,
  value      TEXT NOT NULL,
  updated    TEXT NOT NULL,
  PRIMARY KEY (vehicle_id, addon_id, row_id)
) WITHOUT ROWID;
