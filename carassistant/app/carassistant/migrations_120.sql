-- the role of a person is the app's own (users.is_admin): Home Assistant no longer decides it. Only its OWNER stays an administrator for good (ha_owner,
-- said by Home Assistant, hausers.py). Whoever was linked to a person of Home Assistant starts as an administrator with every car, and rights per person start
-- switched off: after the update everything is as before. Accounts without such a link keep their role.
ALTER TABLE users ADD COLUMN ha_owner INTEGER NOT NULL DEFAULT 0;
-- who was an ordinary user (developer versions only had rights per person before) does not become an administrator FROM OUTSIDE: that way closes first
DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE ha_id IS NOT NULL AND is_admin = 0 AND ha_admin = 0);
UPDATE users SET outside = 0 WHERE ha_id IS NOT NULL AND is_admin = 0 AND ha_admin = 0;
UPDATE users SET is_admin = 1, all_cars = COALESCE(all_cars, 'edit') WHERE ha_id IS NOT NULL;
DELETE FROM settings WHERE key = 'rights.on';
