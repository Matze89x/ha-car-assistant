-- The plugs of an electric car, kept in its passport: the AC plug and the plug for fast (DC) charging. The charging search shows only the points that have one of
-- them, so nobody has to choose a plug in the search. Empty = not entered: the search then shows every plug.
ALTER TABLE vehicles ADD COLUMN plug_ac TEXT;
ALTER TABLE vehicles ADD COLUMN plug_dc TEXT;
