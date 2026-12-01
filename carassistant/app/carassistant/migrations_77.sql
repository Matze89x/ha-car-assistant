-- The trip computer of a plug-in hybrid says TWO consumptions of a drive: the fuel's (l/100 km, ``consumption_l100``) and the electric one (kWh/100 km).
ALTER TABLE trips ADD COLUMN consumption_kwh100 REAL;
ALTER TABLE trip_summaries ADD COLUMN consumption_kwh REAL;
