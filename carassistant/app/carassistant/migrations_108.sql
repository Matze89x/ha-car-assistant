-- What the app still remembered of free signals that were removed long ago and of plugins that are no longer installed (data points,
-- connection map and history, usage). Only traces: no value of a car or of an installed plugin is touched.
DELETE FROM plugin_state WHERE grp = 'signals'
  AND NOT EXISTS (SELECT 1 FROM vehicle_signals s WHERE s.vehicle_id = plugin_state.vehicle_id AND substr(s.name, 1, 120) = plugin_state.name);
DELETE FROM signal_state WHERE name LIKE 'signals.%'
  AND NOT EXISTS (SELECT 1 FROM vehicle_signals s WHERE s.vehicle_id = signal_state.vehicle_id AND substr('signals.' || s.name, 1, 80) = signal_state.name);
DELETE FROM signal_history WHERE name LIKE 'signals.%'
  AND NOT EXISTS (SELECT 1 FROM vehicle_signals s WHERE s.vehicle_id = signal_history.vehicle_id AND substr('signals.' || s.name, 1, 80) = signal_history.name);
DELETE FROM plugin_state WHERE NOT EXISTS (SELECT 1 FROM vehicle_addons a WHERE a.vehicle_id = plugin_state.vehicle_id AND a.addon_id = plugin_state.addon_id);
DELETE FROM signal_state WHERE NOT EXISTS (SELECT 1 FROM vehicle_addons a WHERE a.vehicle_id = signal_state.vehicle_id AND a.addon_id = signal_state.addon_id);
DELETE FROM signal_history WHERE NOT EXISTS (SELECT 1 FROM vehicle_addons a WHERE a.vehicle_id = signal_history.vehicle_id AND a.addon_id = signal_history.addon_id);
DELETE FROM plugin_usage WHERE NOT EXISTS (SELECT 1 FROM vehicle_addons a WHERE a.vehicle_id = plugin_usage.vehicle_id AND a.addon_id = plugin_usage.addon_id);
-- Lists that were kept as one "data point" (chart samples, fault catalogues) and hand-out records of installs that are gone.
DELETE FROM plugin_state WHERE grp IN ('api:series', 'api:fault-catalog') OR (grp LIKE 'api:%' AND length(value) > 4000);
DELETE FROM addon_deliveries WHERE addon_pk NOT IN (SELECT id FROM vehicle_addons);
