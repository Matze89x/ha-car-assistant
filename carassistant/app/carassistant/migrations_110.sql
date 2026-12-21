-- The alarm message (notify.py) is ON by default: every saved choice gets 'alarm' once. A car tells it only when its alarm system goes off.
UPDATE user_notify SET events = json_insert(events, '$[#]', 'alarm') WHERE events NOT LIKE '%"alarm"%';
UPDATE user_notify_vehicle SET events = json_insert(events, '$[#]', 'alarm') WHERE events NOT LIKE '%"alarm"%';
