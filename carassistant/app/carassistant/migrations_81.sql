-- Repeating appointments (repeat.py): a rule on the appointment - every n days / weeks / months / years, optionally until a date, counted from the planned date or
-- from the day it was done. Marking such an appointment done makes the next one of the series; series_id is the number of the FIRST appointment of the series
-- (NULL = it never repeated). repeat_unit NULL = it does not repeat; the other columns are then empty.
ALTER TABLE appointments ADD COLUMN repeat_unit TEXT;
ALTER TABLE appointments ADD COLUMN repeat_every INTEGER;
ALTER TABLE appointments ADD COLUMN repeat_until TEXT;
ALTER TABLE appointments ADD COLUMN repeat_from_done INTEGER NOT NULL DEFAULT 0;
ALTER TABLE appointments ADD COLUMN series_id INTEGER;
CREATE INDEX IF NOT EXISTS idx_appointments_series ON appointments(vehicle_id, series_id);
