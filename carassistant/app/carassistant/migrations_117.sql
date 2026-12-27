-- Notifications: a person may have them sent as urgent (web push).
ALTER TABLE user_notify ADD COLUMN urgent INTEGER NOT NULL DEFAULT 0;
