-- The energy of a car (vehicles.fuel_type, fuel2_type) is chosen ONCE, when the car is created, and cannot be changed afterwards: the fuel and charging pages, the
-- consumption and the costs, the units and the fields that a page offers all follow from it, and a change would put old entries under the wrong energy.
-- energy_locked = 1: decided (every new car; the form asks for it and preselects nothing). 0: the person still has to decide.
ALTER TABLE vehicles ADD COLUMN energy_locked INTEGER NOT NULL DEFAULT 1;
-- A car of before: the form used to preselect "petrol" and "no second energy", so a car that has exactly that may never have been decided (a diesel that was left on
-- the default would stay wrong for good). Any other energy was clicked on purpose and is locked as it is.
UPDATE vehicles SET energy_locked = 0 WHERE (fuel_type = 'petrol' AND fuel2_type IS NULL) OR COALESCE(fuel_type, '') = '';
