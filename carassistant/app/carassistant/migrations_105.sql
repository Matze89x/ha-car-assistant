-- the body of a call, as the plugin sent it (names AND values, secrets masked), for the log of the plugin
ALTER TABLE vehicle_traffic ADD COLUMN body TEXT NOT NULL DEFAULT '';
