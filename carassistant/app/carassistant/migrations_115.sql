-- Old data, put right ONCE.
-- (1) "DOT / age" and "rear axle name" of a tyre set are gone as fields since migration 54, but a restore of an older car backup wrote them back into the unused
-- columns, where nothing shows them (vehiclebackup.py moves them now). Into the notes, as then:
UPDATE tires SET notes = TRIM('DOT ' || dot || CASE WHEN notes IS NOT NULL AND notes != '' THEN char(10) || notes ELSE '' END) WHERE dot IS NOT NULL AND dot != '';
UPDATE tires SET notes = TRIM('Rear: ' || rear_name || CASE WHEN notes IS NOT NULL AND notes != '' THEN char(10) || notes ELSE '' END) WHERE rear_name IS NOT NULL AND rear_name != '';
UPDATE tires SET dot = NULL, rear_name = NULL;
-- (2) what was already told (notify_state) about a car or to a person that is gone - a new one may be given the number and would not be told. A key is
-- "<who>:<kind>:<car>..." with who = "ha" or "u<person>"; the kind "upd" names a package, no car. Deleting takes these along since this update.
DELETE FROM notify_state
 WHERE (key GLOB 'ha:*' OR key GLOB 'u[0-9]*:*')
   AND substr(key, instr(key, ':') + 1) NOT GLOB 'upd:*'
   AND instr(substr(key, instr(key, ':') + 1), ':') > 0
   AND substr(substr(key, instr(key, ':') + 1), instr(substr(key, instr(key, ':') + 1), ':') + 1) GLOB '[0-9]*'
   AND CAST(substr(substr(key, instr(key, ':') + 1), instr(substr(key, instr(key, ':') + 1), ':') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM notify_state WHERE key GLOB 'u[1-9]*:*' AND CAST(substr(key, 2, instr(key, ':') - 2) AS INTEGER) NOT IN (SELECT id FROM users);
-- (3) the settings of a car that is gone, for the keys that came after migration 74 (a car deleted before its key was known to the delete left it behind)
DELETE FROM settings WHERE key GLOB 'home.start_seen.[0-9]*' AND CAST(substr(key, length('home.start_seen.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'loglines.[0-9]*' AND CAST(substr(key, length('loglines.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'logdays.[0-9]*' AND CAST(substr(key, length('logdays.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'display.limits.[0-9]*' AND CAST(substr(key, length('display.limits.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'warnbar.[0-9]*' AND CAST(substr(key, length('warnbar.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'dpf.regens.[0-9]*' AND CAST(substr(key, length('dpf.regens.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'scan.cleared.[0-9]*' AND CAST(substr(key, length('scan.cleared.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'legacy_ha.[0-9]*' AND CAST(substr(key, length('legacy_ha.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'setup.new.[0-9]*' AND CAST(substr(key, length('setup.new.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'scan.asked.[0-9]*' AND CAST(substr(key, length('scan.asked.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'scan.state.[0-9]*' AND CAST(substr(key, length('scan.state.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'scan.withdrawn.[0-9]*' AND CAST(substr(key, length('scan.withdrawn.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
DELETE FROM settings WHERE key GLOB 'batchseq.[0-9]*' AND CAST(substr(key, length('batchseq.') + 1) AS INTEGER) NOT IN (SELECT id FROM vehicles);
