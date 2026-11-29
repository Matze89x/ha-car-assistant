-- The messages of the car with their history, like the fault memory of a diagnostic tool: since when a message is there, how often it came back, at which odometer
-- reading, and whether it is gone again (then it stays as a stored one). The app writes it down itself whenever a report touches the messages; a plugin that knows
-- more (status, count, first time, odometer reading, priority) says it and what it says wins. ``live.warnings`` stays the state of NOW (code -> text).
CREATE TABLE vehicle_messages (
    vehicle_id  INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    code        TEXT NOT NULL,
    text        TEXT NOT NULL DEFAULT '',
    first_seen  TEXT NOT NULL,            -- the first time it was reported (UTC)
    since       TEXT NOT NULL,            -- since when it is there now (the start of the present occurrence)
    last_seen   TEXT NOT NULL,            -- the last report that carried it
    cleared_at  TEXT,                     -- NULL = there now; else when it was taken back
    occurrences INTEGER NOT NULL DEFAULT 1,  -- how often it came up
    odometer_km INTEGER,                  -- the odometer reading when the present occurrence began (if the app knew it)
    detail      TEXT,                     -- what the plugin said besides the text (JSON: status, count, first, odometer_km, priority)
    PRIMARY KEY (vehicle_id, code)
);
CREATE INDEX idx_vehicle_messages_car ON vehicle_messages(vehicle_id, cleared_at);
