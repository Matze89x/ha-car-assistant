-- The pages of the navigation start in ONE standard order for every car (Trips, Security, Map, Fuel or Charging | Workshop, Tyres, Appointments, Costs, Documents).
-- Re-sorted ONCE by this update: the order a car had stored (the editor under Integrations saves the whole list) is dropped, so every car shows the standard.
-- From then on the order is each person's to change again - nothing is ever re-sorted a second time.
DELETE FROM settings WHERE key = 'nav.slots' OR key LIKE 'nav.slots.%';
