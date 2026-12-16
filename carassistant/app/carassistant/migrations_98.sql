-- api_traffic: how much data went in and out for ONE car, per day and per channel (traffic.py): ``api`` = the Plugin API (what the plugins send, the answers), ``connector`` =
-- what the app fetches from a service for the car (a connector). ``bytes_in`` = received by the app, ``bytes_out`` = sent by the app.
CREATE TABLE api_traffic (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    day        TEXT NOT NULL,
    channel    TEXT NOT NULL DEFAULT 'api',
    bytes_in   INTEGER NOT NULL DEFAULT 0,
    bytes_out  INTEGER NOT NULL DEFAULT 0,
    calls      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (vehicle_id, day, channel)
) WITHOUT ROWID;
