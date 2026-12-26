-- Home Assistant: a car added from now on shows a short list there (mqtt_ha.SHOWN). The cars that are here already keep what they always had.
ALTER TABLE vehicles ADD COLUMN ha_full INTEGER NOT NULL DEFAULT 0;
UPDATE vehicles SET ha_full = 1;
