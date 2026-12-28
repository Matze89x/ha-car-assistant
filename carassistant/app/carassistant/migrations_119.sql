-- rights per person (rights.py). ha_id = the user of Home Assistant this account belongs to (linked by id, never by name); ha_admin / ha_name = what Home Assistant
-- said last about that user (hausers.py). outside = an administrator allows signing in from outside (and only with an own password). must_change = a password that
-- an administrator typed: the person chooses an own one at the next sign-in. all_cars = NULL | 'view' | 'edit' for every car, also later ones. user_cars /
-- user_areas = the right for one car, and for one area of it ('hidden' | 'view' | 'edit'). Accounts that exist keep what they had: every car, and from outside.
ALTER TABLE users ADD COLUMN ha_id TEXT;
ALTER TABLE users ADD COLUMN ha_admin INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN ha_name TEXT;
ALTER TABLE users ADD COLUMN outside INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN must_change INTEGER NOT NULL DEFAULT 0;
ALTER TABLE users ADD COLUMN all_cars TEXT;
CREATE UNIQUE INDEX users_ha ON users(ha_id) WHERE ha_id IS NOT NULL;
CREATE TABLE user_cars (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  level TEXT NOT NULL,
  PRIMARY KEY (user_id, vehicle_id)
);
CREATE TABLE user_areas (
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
  area TEXT NOT NULL,
  level TEXT NOT NULL,
  PRIMARY KEY (user_id, vehicle_id, area)
);
CREATE INDEX user_cars_vehicle ON user_cars(vehicle_id);
CREATE INDEX user_areas_vehicle ON user_areas(vehicle_id);
UPDATE users SET outside = 1, all_cars = 'edit' WHERE pw_hash IS NOT NULL AND pw_hash <> '';
