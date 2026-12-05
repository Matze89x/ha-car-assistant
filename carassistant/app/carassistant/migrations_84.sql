-- Insurance (and other contracts) among the fixed costs: what a later comparison or a change of the insurer needs. All optional; they only mean something for a fixed cost of
-- the kind "insurance" (the form shows them only then) and are filled from a policy that was read (invoice_insurance.py).
ALTER TABLE fixed_costs ADD COLUMN provider TEXT;            -- who it is paid to (the insurer)
ALTER TABLE fixed_costs ADD COLUMN contract_no TEXT;         -- contract / policy number
ALTER TABLE fixed_costs ADD COLUMN cover TEXT;               -- liability | partial | full
ALTER TABLE fixed_costs ADD COLUMN deductible_partial REAL;  -- excess of the partial cover
ALTER TABLE fixed_costs ADD COLUMN deductible_full REAL;     -- excess of the fully comprehensive cover
ALTER TABLE fixed_costs ADD COLUMN sf_class TEXT;            -- no-claims class
ALTER TABLE fixed_costs ADD COLUMN annual_km INTEGER;        -- the yearly mileage the premium is based on (km)
ALTER TABLE fixed_costs ADD COLUMN contract_end TEXT;        -- the end of the current term (the contract renews by itself)
ALTER TABLE fixed_costs ADD COLUMN notice_months INTEGER;    -- the notice before that end
ALTER TABLE fixed_costs ADD COLUMN tariff TEXT;
ALTER TABLE fixed_costs ADD COLUMN parking TEXT;             -- where the car stands at night
ALTER TABLE fixed_costs ADD COLUMN usage TEXT;               -- private / business use
ALTER TABLE fixed_costs ADD COLUMN workshop_tie INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fixed_costs ADD COLUMN protected INTEGER NOT NULL DEFAULT 0;  -- no-claims protection
