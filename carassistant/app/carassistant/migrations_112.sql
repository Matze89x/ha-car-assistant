-- The times of a trip a person set by hand stay: late positions of a drive never write over them (trips.py).
ALTER TABLE trips ADD COLUMN start_manual INTEGER NOT NULL DEFAULT 0;
ALTER TABLE trips ADD COLUMN end_manual INTEGER NOT NULL DEFAULT 0;
-- The estimated start (UTC ISO) of a drive whose recording began late. Only a suggestion: a person takes or dismisses it (trips.answer_estimate).
ALTER TABLE trips ADD COLUMN start_est TEXT;
