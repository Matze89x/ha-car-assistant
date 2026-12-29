-- the emission class of the car, chosen from a list (entities.EMISSION_CLASSES); NULL = not said
ALTER TABLE vehicles ADD COLUMN emission_class TEXT;
