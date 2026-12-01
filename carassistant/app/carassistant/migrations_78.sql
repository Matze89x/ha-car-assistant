-- The files of a car (the page Files, an explorer): folders and files of every kind, each folder inside another or at the top.
-- The bytes live on disk (files/<car>/explorer/<file id>); the name, the place and the size live here. A name is unique inside its folder (folders and files
-- together, upper / lower case alike) - the code asks for that too, the two indexes are the net under it.
CREATE TABLE file_folders (
    id         INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    parent_id  INTEGER REFERENCES file_folders(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_file_folders_name ON file_folders(vehicle_id, COALESCE(parent_id, 0), name COLLATE NOCASE);
CREATE INDEX idx_file_folders_parent ON file_folders(parent_id);

CREATE TABLE file_items (
    id         INTEGER PRIMARY KEY,
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    folder_id  INTEGER REFERENCES file_folders(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    size       INTEGER NOT NULL DEFAULT 0,
    sha256     TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_file_items_name ON file_items(vehicle_id, COALESCE(folder_id, 0), name COLLATE NOCASE);
CREATE INDEX idx_file_items_folder ON file_items(folder_id);
