-- The day a trip ended, for one that is not said by its times: NULL = the day it started, or the next one when the end time is before the start time (trips.end_day).
ALTER TABLE trips ADD COLUMN end_date TEXT;
