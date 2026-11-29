-- The message of a refuel plan (a question to answer, an additive to have ready): the range under which a person wants to be told it, per person and car
-- (NULL = the range the plan itself shows under)
ALTER TABLE user_notify ADD COLUMN plan_km INTEGER;
ALTER TABLE user_notify_vehicle ADD COLUMN plan_km INTEGER;
