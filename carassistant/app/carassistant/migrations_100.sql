-- api_traffic_route: the same numbers as api_traffic, split by the CALL (traffic.py): ``route`` is the matched route template of the Plugin API with its method
-- (``POST /vehicles/{vehicle_id}/data``) - never a real id. Written with the counters of api_traffic and pruned with them. (The tab *Data traffic*, "By call".)
CREATE TABLE api_traffic_route (
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    day        TEXT NOT NULL,
    route      TEXT NOT NULL,
    channel    TEXT NOT NULL DEFAULT 'api',
    bytes_in   INTEGER NOT NULL DEFAULT 0,
    bytes_out  INTEGER NOT NULL DEFAULT 0,
    calls      INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (vehicle_id, day, route, channel)
) WITHOUT ROWID;
