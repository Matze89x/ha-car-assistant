-- What a deleted car or a deleted person left behind, taken away ONCE (since this update the app takes it along when it deletes them). Only rows that point at a car
-- or a person who no longer exists, so nothing of what a person can see goes:
-- (1) the notification rows of a car or a person that is gone (user 0 is the notification of Home Assistant itself: it is no row of ``users`` and stays)
DELETE FROM user_notify_vehicle WHERE vehicle_id NOT IN (SELECT id FROM vehicles) OR (user_id <> 0 AND user_id NOT IN (SELECT id FROM users));
DELETE FROM notify_energy WHERE vehicle_id NOT IN (SELECT id FROM vehicles) OR (user_id <> 0 AND user_id NOT IN (SELECT id FROM users));
-- (2) the settings of a car that is gone (its switches, order and dashboard): a new car may be given its number and would inherit them
DELETE FROM settings WHERE key GLOB 'home.widgets.[0-9]*' AND CAST(substr(key, length('home.widgets.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'nav.slots.[0-9]*' AND CAST(substr(key, length('nav.slots.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'modules.off.[0-9]*' AND CAST(substr(key, length('modules.off.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'debug.[0-9]*' AND CAST(substr(key, length('debug.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'interval.[0-9]*' AND CAST(substr(key, length('interval.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'equipment.order.[0-9]*' AND CAST(substr(key, length('equipment.order.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'charge.home_price.[0-9]*' AND CAST(substr(key, length('charge.home_price.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'manual.last.[0-9]*' AND CAST(substr(key, length('manual.last.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'sim.token.[0-9]*' AND CAST(substr(key, length('sim.token.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'mqtt.notice.[0-9]*' AND CAST(substr(key, length('mqtt.notice.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
-- (3) the (sealed) tokens of a login that no install uses any more: deleting a car forgot to let them go
DELETE FROM connections WHERE id NOT IN (SELECT connection_id FROM connection_links);
-- (4) two tables nothing uses and nothing writes to: the car lists of a push device (migration 52 made them empty when the lists went away - the table stayed) and the
-- recovery codes (a feature that was never built). Both are empty.
DROP TABLE IF EXISTS push_device_cars;
DROP TABLE IF EXISTS recovery_codes;
