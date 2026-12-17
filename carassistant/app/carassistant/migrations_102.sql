-- traffic_server: what the app ITSELF carries, per day and part (traffic.py): ``ui`` = pages and the calls of the pages, ``static`` = style sheets, scripts, pictures,
-- ``service`` = what passes the proxy to the service of a plugin, ``other`` = the rest (health check, MCP, calls of the Plugin API that belong to no car).
-- Server-wide: no car. ``bytes_in`` = received by the app, ``bytes_out`` = sent by the app.
CREATE TABLE traffic_server (
    day       TEXT NOT NULL,
    channel   TEXT NOT NULL,
    bytes_in  INTEGER NOT NULL DEFAULT 0,
    bytes_out INTEGER NOT NULL DEFAULT 0,
    calls     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, channel)
) WITHOUT ROWID;
