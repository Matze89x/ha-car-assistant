-- Who delivered a position: the plugin and its version, as one short text ("Example plugin 8.1"). A trip that is made from the points carries it (trips.via), so a
-- person can see which plugin - and after an update of the plugin which version - recorded a drive. NULL = not known: points and trips from before, a trip typed
-- by hand, an import.
ALTER TABLE vehicle_track ADD COLUMN src TEXT;
ALTER TABLE trips ADD COLUMN via TEXT;
