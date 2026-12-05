-- The contract of a leasing, a financing or a rent / car subscription among the fixed costs: what the end of the contract and a comparison need. All optional; they only mean
-- something for a fixed cost of one of these three kinds (the form shows them only then); another kind keeps none of it.
ALTER TABLE fixed_costs ADD COLUMN lessor TEXT;              -- who it is paid to (the leasing company, the bank, the rental company)
ALTER TABLE fixed_costs ADD COLUMN lease_no TEXT;            -- contract number
ALTER TABLE fixed_costs ADD COLUMN lease_end TEXT;           -- the end of the contract
ALTER TABLE fixed_costs ADD COLUMN lease_km INTEGER;         -- the kilometres per year that are included (km)
ALTER TABLE fixed_costs ADD COLUMN excess_km_price REAL;     -- the price of one kilometre above that (money per distance unit, as the contract says)
ALTER TABLE fixed_costs ADD COLUMN down_payment REAL;        -- the first big payment (leasing special payment, down payment)
ALTER TABLE fixed_costs ADD COLUMN final_payment REAL;       -- the last payment (balloon payment) or the residual value
