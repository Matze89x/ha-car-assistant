-- traffic_log: the request log (traffic.py) - one row per call of the Plugin API and per call of a plugin service: when, which car and plugin, the route TEMPLATE
-- (never a real id), method, status, bytes in and out, milliseconds. No body, no query string, no token, no position. Kept for 3 days and at most 5000 rows
-- (pruned when the counters are written); the switch is the server setting ``traffic.log``.
CREATE TABLE traffic_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ts         TEXT NOT NULL,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    addon_id   TEXT NOT NULL DEFAULT '',
    route      TEXT NOT NULL,
    method     TEXT NOT NULL,
    status     INTEGER NOT NULL DEFAULT 0,
    bytes_in   INTEGER NOT NULL DEFAULT 0,
    bytes_out  INTEGER NOT NULL DEFAULT 0,
    ms         INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_traffic_log_vehicle ON traffic_log(vehicle_id);
