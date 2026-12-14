-- vehicle_addons.rules: per field an expression that turns the value a plugin sends into the one the app takes (transform.py); JSON, goes with the plugin
ALTER TABLE vehicle_addons ADD COLUMN rules TEXT;
