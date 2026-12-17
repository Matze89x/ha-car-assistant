-- traffic_plugin: the data of api_traffic split by PLUGIN (traffic.py): per car, day, plugin (``addon_id`` of the manifest; empty = a call with a token that belongs
-- to no plugin) and channel. ``bytes_in`` = received by the app, ``bytes_out`` = sent by the app. Never a token. (The window *Data traffic* under About, "By plugin".)
CREATE TABLE traffic_plugin (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    day        TEXT NOT NULL,
    addon_id   TEXT NOT NULL DEFAULT '',
    channel    TEXT NOT NULL DEFAULT 'api',
    bytes_in   INTEGER NOT NULL DEFAULT 0,
    bytes_out  INTEGER NOT NULL DEFAULT 0,
    calls      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (vehicle_id, day, addon_id, channel)
) WITHOUT ROWID;
CREATE INDEX idx_traffic_plugin_day ON traffic_plugin(day);
