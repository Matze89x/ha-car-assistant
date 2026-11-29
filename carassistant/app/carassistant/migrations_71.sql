-- A list loads 10 cards at a time, not 5 (5 was too small: every screen asked for the next batch). Whoever had chosen 5 - for the whole system or as a person - gets 10.
UPDATE settings SET value = '10' WHERE key = 'ui.page_size' AND value = '5';
UPDATE user_prefs SET value = '10' WHERE key = 'page_size' AND value = '5';
