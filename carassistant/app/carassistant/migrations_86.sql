-- The end of a contract among the dates (Appointments): a fixed cost of an insurance, a leasing, a financing or a rent can keep an appointment for the end of its
-- contract (the last day to give notice, for an insurance that names it). The appointment follows the cost: its date and title are made again when the cost is saved.
ALTER TABLE fixed_costs ADD COLUMN remind INTEGER NOT NULL DEFAULT 0;  -- 1 = an appointment keeps the end of the contract
ALTER TABLE appointments ADD COLUMN fixed_id INTEGER;                  -- the fixed cost this appointment was made for (None = made by hand)
CREATE INDEX IF NOT EXISTS idx_appointments_fixed ON appointments(vehicle_id, fixed_id);
