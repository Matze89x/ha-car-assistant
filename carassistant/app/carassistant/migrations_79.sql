-- The file of a paper (the page Documents) is an entry of the explorer (the page Files): the link. A paper from before keeps its old file place until the next start
-- moves it (docfiles.adopt); a file that is deleted in the explorer leaves the paper without a file.
ALTER TABLE documents ADD COLUMN file_id INTEGER REFERENCES file_items(id) ON DELETE SET NULL;
CREATE INDEX idx_documents_file ON documents(file_id);
