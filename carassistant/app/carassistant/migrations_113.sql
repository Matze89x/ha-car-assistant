-- The limits of the log (lines per plugin, days kept) were ONE setting for all cars; every car has its own now. Each car that is there takes over what was set.
INSERT OR IGNORE INTO settings(key, value) SELECT 'loglines.' || v.id, s.value FROM vehicles v, settings s WHERE s.key = 'logs.max_lines' AND s.value IS NOT NULL;
INSERT OR IGNORE INTO settings(key, value) SELECT 'logdays.' || v.id, s.value FROM vehicles v, settings s WHERE s.key = 'logs.days' AND s.value IS NOT NULL;
DELETE FROM settings WHERE key IN ('logs.max_lines', 'logs.days');
