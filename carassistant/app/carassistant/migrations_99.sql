-- scan_requests: the log of what a person asked the car for on the Diagnosis tab (scanlog.py) - one row per request: who, when, in what state the car was, whether the
-- plugin took it up, how far it got and how it ended (outcome + reason). Kept for 90 days / the newest 200 per car. Only numbers, codes and short words - no position.
CREATE TABLE scan_requests (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id        INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    requested_at      TEXT NOT NULL,
    kind              TEXT NOT NULL DEFAULT 'full',
    requested_by_name TEXT NOT NULL DEFAULT 'system',
    car_context       TEXT NOT NULL DEFAULT '',
    accepted_at       TEXT,
    service_status    TEXT NOT NULL DEFAULT '',
    picked_up_at      TEXT,
    last_state        TEXT NOT NULL DEFAULT '',
    last_state_at     TEXT,
    finished_at       TEXT,
    outcome           TEXT NOT NULL DEFAULT '',
    reason            TEXT NOT NULL DEFAULT ''
);
CREATE INDEX idx_scan_requests_vehicle ON scan_requests(vehicle_id, id);
