"""The page Documents is gone: what a person put there lives in the explorer (the page Files), in the folder ``Documents`` of the car.

What stays is the row of ``documents`` for a paper that WAITS to be read and booked (the Scan of the fixed costs; the paper is deleted when its entry is saved); its file is an entry of
the explorer (``documents.file_id``), so a person finds, renames, moves, downloads and zips it with every other file. The rows of the other papers (insurance,
registration ...) are kept as they are - nothing is deleted, no date or note is lost - but nothing shows them any more; their files are in the explorer.

At every start ``adopt`` moves the files that still lie at the old place (``files/<car>/<id><ending>``) into the folder ``Documents`` - a paper with a title of its
own gets that title as the name of its file - and ``retire_page`` takes the old page out of the switches and the bars of the cars. The old place is understood
until then.

The folder a new invoice goes into is the one the newest paper lies in - so a person who renames or moves the folder ``Documents`` does not get a second one - and
else the folder ``Documents`` at the top (made when it is not there). A paper IS its file: deleting a file in the explorer deletes the paper (its row) with it, and
deleting an invoice deletes its file (``filestore.delete``; nothing is left half)."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sqlite3
from pathlib import Path
from typing import BinaryIO

from . import config, filestore

FOLDER = "Documents"


def legacy_path(vid: int, doc: sqlite3.Row) -> Path:
    """Where a paper kept its file before the explorer: ``files/<car>/<id><ending>``."""
    return config.files_dir() / str(vid) / f"{doc['id']}{Path(doc['filename']).suffix.lower()}"


def path(vid: int, doc: sqlite3.Row) -> Path:
    """The file of a paper, wherever it is."""
    file_id = doc["file_id"] if "file_id" in doc.keys() else None  # noqa: SIM118 (a Row has no ``in`` for its columns)
    return filestore.path_of(vid, file_id) if file_id else legacy_path(vid, doc)


def name_of(conn: sqlite3.Connection, vid: int, doc: sqlite3.Row) -> str:
    """The name a download carries: the name the file has in the explorer now (a person may have renamed it), else the one it was uploaded with."""
    file_id = doc["file_id"] if "file_id" in doc.keys() else None  # noqa: SIM118
    row = filestore.item(conn, vid, file_id) if file_id else None
    return row["name"] if row else doc["filename"]


def folder_id(conn: sqlite3.Connection, vid: int) -> int:
    """The folder the papers of this car go into (made at the top when there is none)."""
    row = conn.execute(
        """SELECT i.folder_id FROM documents d JOIN file_items i ON i.id = d.file_id
            WHERE d.vehicle_id = ? AND i.folder_id IS NOT NULL ORDER BY d.id DESC LIMIT 1""",
        (vid,),
    ).fetchone()
    if row:
        return row["folder_id"]
    row = conn.execute(
        "SELECT id FROM file_folders WHERE vehicle_id = ? AND parent_id IS NULL AND name = ? COLLATE NOCASE", (vid, FOLDER)
    ).fetchone()
    if row:
        return row["id"]
    name = filestore.unique_name(conn, vid, None, FOLDER, folder=True)  # (a FILE that is called so at the top: ``Documents (2)``)
    return conn.execute("INSERT INTO file_folders(vehicle_id, parent_id, name) VALUES(?,?,?)", (vid, None, name)).lastrowid


def add(conn: sqlite3.Connection, vid: int, name: str, data: bytes, **columns) -> int:
    """Store the bytes as a file of the explorer and enter the paper; ``columns`` are the other columns of ``documents`` (category, title, mime, notes ...).
    Raises ``filestore.FileError`` when the disk has no room."""
    tmp, size, digest = filestore.receive(vid, io.BytesIO(data))
    file_id, final = filestore.place(conn, vid, folder_id(conn, vid), name, tmp, size, digest)
    values = {"filename": final, "size": size, "sha256": digest, **columns, "file_id": file_id}
    marks = ",".join("?" * (len(values) + 1))
    return conn.execute(
        f"INSERT INTO documents(vehicle_id, {', '.join(values)}) VALUES({marks})",
        (vid, *values.values()),
    ).lastrowid


def attach(conn: sqlite3.Connection, vid: int, doc_id: int, name: str, source: BinaryIO) -> None:
    """Give a paper that has no file yet one: the bytes of ``source`` become an entry of the folder Documents (a restore of an older backup)."""
    tmp, size, digest = filestore.receive(vid, source)
    file_id, _ = filestore.place(conn, vid, folder_id(conn, vid), name, tmp, size, digest)
    conn.execute("UPDATE documents SET file_id = ? WHERE id = ?", (file_id, doc_id))


def drop(conn: sqlite3.Connection, vid: int, doc: sqlite3.Row) -> None:
    """Remove the file of a paper (and its entry in the explorer). ``filestore.delete`` takes the row of the paper with its file; a caller deletes it again (harmless)."""
    file_id = doc["file_id"] if "file_id" in doc.keys() else None  # noqa: SIM118
    if file_id:
        filestore.remove_files(vid, filestore.delete(conn, vid, [f"f{file_id}"], own=True))
    else:
        legacy_path(vid, doc).unlink(missing_ok=True)


def _digest(file: Path) -> str:
    h = hashlib.sha256()
    with open(file, "rb") as fh:
        while chunk := fh.read(filestore.CHUNK):
            h.update(chunk)
    return h.hexdigest()


def migrated_name(doc: sqlite3.Row) -> str:
    """The name a paper gets in the explorer: the title a person gave it (with the ending of its file), else the name it was uploaded with."""
    filename = filestore.clean_name(doc["filename"])
    ext = Path(filename).suffix
    title = filestore.clean_name(doc["title"], "")
    if not title or title == doc["filename"] or title == filename:
        return filename
    return title if ext and title.lower().endswith(ext.lower()) else filestore.clean_name(title + ext)


def adopt(conn: sqlite3.Connection) -> int:
    """Move the files of papers that still lie at the old place into the explorer (called at every start; a paper without a file at the old place is left as it is).
    The bytes are moved, not copied: nothing takes twice the room. Returns how many were moved."""
    moved = 0
    for doc in conn.execute("SELECT * FROM documents WHERE file_id IS NULL ORDER BY id").fetchall():
        vid = doc["vehicle_id"]
        old = legacy_path(vid, doc)
        if not old.is_file():
            continue
        folder = folder_id(conn, vid)
        name = filestore.unique_name(conn, vid, folder, migrated_name(doc))
        file_id = conn.execute(
            "INSERT INTO file_items(vehicle_id, folder_id, name, size, sha256) VALUES(?,?,?,?,?)",
            (vid, folder, name, old.stat().st_size, doc["sha256"] or _digest(old)),
        ).lastrowid
        target = filestore.path_of(vid, file_id)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(old), str(target))
        except OSError:  # the paper stays as it was and is tried again at the next start
            conn.execute("DELETE FROM file_items WHERE id = ?", (file_id,))
            continue
        conn.execute("UPDATE documents SET file_id = ? WHERE id = ?", (file_id, doc["id"]))
        moved += 1
    return moved


def retire_page(conn: sqlite3.Connection) -> None:
    """The page Documents is gone: a car that had its group switched off (the Documents, the manual and now the files are ONE switch) keeps it off - the stored
    ``docs`` becomes ``files``, also in the old list for all cars (``modules.disabled``) -, and a bar or an order that named ``docs`` names the manual (the entry of the group) instead. Safe to run again."""
    for row in conn.execute("SELECT key, value FROM settings WHERE key = 'modules.disabled' OR key LIKE 'modules.off.%'").fetchall():
        keys = [k for k in (row["value"] or "").split(",") if k]
        if "docs" in keys:
            keys = sorted({("files" if k == "docs" else k) for k in keys})
            conn.execute("UPDATE settings SET value = ? WHERE key = ?", (",".join(keys), row["key"]))
    for row in conn.execute("SELECT key, value FROM settings WHERE key = 'nav.slots' OR key LIKE 'nav.slots.%'").fetchall():
        try:
            pairs = json.loads(row["value"] or "")
        except ValueError:
            continue
        if not isinstance(pairs, list) or not any(isinstance(d, dict) and d.get("m") == "docs" for d in pairs):
            continue
        seen: set[str] = set()
        kept = []
        for d in pairs:
            if isinstance(d, dict) and d.get("m") == "docs":
                d = {**d, "m": "manual"}
            if isinstance(d, dict) and d.get("m") in seen:
                continue
            if isinstance(d, dict):
                seen.add(str(d.get("m")))
            kept.append(d)
        conn.execute("UPDATE settings SET value = ? WHERE key = ?", (json.dumps(kept), row["key"]))
