-- from the registration papers: the empty weight and the towing weights (kg), the CO2 value (g/km) and the environmental badge of the windscreen
-- (green | yellow | red | none); NULL = not said
ALTER TABLE vehicles ADD COLUMN empty_weight_kg INTEGER;
ALTER TABLE vehicles ADD COLUMN tow_braked_kg INTEGER;
ALTER TABLE vehicles ADD COLUMN tow_unbraked_kg INTEGER;
ALTER TABLE vehicles ADD COLUMN co2_g_km INTEGER;
ALTER TABLE vehicles ADD COLUMN env_badge TEXT;
