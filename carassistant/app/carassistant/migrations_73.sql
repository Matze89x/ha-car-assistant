-- A job of the Workshop (Extra work) may be given a symbol of its own, chosen in the picker in front of its title (icons.JOB_ICONS). Empty = the symbol follows the
-- title as before (entities.task_icon). Part of the car backup like every column of the table.
ALTER TABLE tasks ADD COLUMN icon TEXT;
