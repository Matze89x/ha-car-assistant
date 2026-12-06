-- Deleting an entry takes what the car measured for it: a charge entry its charge (and the power curve of it), a trip the positions it was made from. Older versions
-- took the entry and left the measurements behind - a charge that still named a deleted entry kept showing in the charges and counting in their totals, the positions
-- of a deleted trip stayed in the raw track. What names an entry that is not there (or not of the same car) goes once, here. Nothing else is touched: a charge that
-- has no entry at all (entered by hand) and positions that belong to no trip stay.
DELETE FROM charge_sessions
 WHERE fuel_id IS NOT NULL
   AND NOT EXISTS (SELECT 1 FROM fuel WHERE fuel.id = charge_sessions.fuel_id AND fuel.vehicle_id = charge_sessions.vehicle_id);
DELETE FROM charge_samples WHERE session_id NOT IN (SELECT id FROM charge_sessions);  -- (the foreign key takes the curve with its charge; this holds even if it did not)
DELETE FROM vehicle_track
 WHERE trip_id > 0
   AND NOT EXISTS (SELECT 1 FROM trips WHERE trips.id = vehicle_track.trip_id AND trips.vehicle_id = vehicle_track.vehicle_id);
