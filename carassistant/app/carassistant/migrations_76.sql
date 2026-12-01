-- The second energy of a car with two (the battery of a plug-in hybrid, the petrol tank of a range extender) has warning levels of its own and its own message
-- "it is getting low": the levels of the car (yellow, red) and, per person and car, the level at which they want to be told - and whether it was told already.
ALTER TABLE vehicles ADD COLUMN warn2_pct INTEGER;                  -- level (%) at or below which the bar of the second energy turns yellow (empty = 20)
ALTER TABLE vehicles ADD COLUMN crit2_pct INTEGER;                  -- ... red (empty = never red by itself)
ALTER TABLE user_notify_vehicle ADD COLUMN energy2_pct INTEGER;     -- the level a person wants the message at (empty = the yellow level of the car, 0 = not used)
ALTER TABLE notify_energy ADD COLUMN fired2 INTEGER NOT NULL DEFAULT 0;  -- 1 = this person was told about the current fall of the second energy
