-- a fill-up paid in another money than the app counts in (zloty in Poland): what was paid and in which currency; price_total stays in the app's own
ALTER TABLE fuel ADD COLUMN paid_total REAL;
ALTER TABLE fuel ADD COLUMN paid_cur TEXT;
