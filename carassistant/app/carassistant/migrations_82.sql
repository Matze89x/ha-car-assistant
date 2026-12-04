-- When a person is told about a date or a job (notify.py): how many days before it is due the first message comes - per person and car, and the choice for cars added
-- later (NULL = 30 days, what has always counted as "coming") - and the hour of the day at which the dates and jobs of the day are told (one per person; NULL = 8).
ALTER TABLE user_notify ADD COLUMN lead_days INTEGER;
ALTER TABLE user_notify_vehicle ADD COLUMN lead_days INTEGER;
ALTER TABLE user_notify ADD COLUMN at_hour INTEGER;
