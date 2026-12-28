"""The files of a car: an explorer (the page Files).

A car has a tree of folders and files of ANY kind - papers, photos, texts, logs of a diagnostic tool, scans. The names, the places and the sizes live in the
database (``file_folders``, ``file_items``, migration 78); the bytes live on disk as ``files/<car>/explorer/<file id>`` - without the ending of the name, so
that nothing can ever be served or run by what a file is called.

What is promised:

* a name is unique inside its folder (folders and files together, upper / lower case alike); an upload that meets a name takes ``name (2).ext``, a rename
  or a new folder that meets one is refused,
* a name is clean: no ``/`` ``\\`` ``:`` ``*`` ``?`` ``"`` ``<`` ``>`` ``|``, no control or direction characters, no dots or blanks at its ends, at most 150 signs,
* a folder never moves into itself or below itself, and the tree is at most ``MAX_DEPTH`` folders deep,
* only a few kinds are ever shown IN the browser (pictures, PDF, plain text, video, audio, ``media_type``); everything else - a web page, a vector
  graphic, a script - is only ever handed out as a download, so a file a person uploaded can never run in the origin of the app,
* a zip is made while it is sent (no copy on the disk); every name in it is a clean name.

Nothing here talks to the web: ``files_web.py`` does."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
import tempfile
import time
import unicodedata
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import BinaryIO

from . import config, rights

MAX_FILE = 500 * 1024 * 1024  # one file (bodylimit.MAX_MULTIPART stays above it: tests/test_bodylimit.py)
MAX_DEPTH = 12
MAX_NAME = 150
RESERVE = 256 * 1024 * 1024  # this much of the disk stays free: an upload that would eat it is refused
CHUNK = 1024 * 1024
THUMB = 160  # the longest side of a small picture in the list, in pixels
_BAD = re.compile(r'[\\/:*?"<>|]')


class FileError(Exception):
    """A request the store refuses; ``key`` is the text (``files.err_*``) the person reads."""

    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


# ---------------------------------------------------------------- kinds: what a file is, and what the browser may do with it

IMAGE = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".bmp": "image/bmp",
    ".heic": "image/heic",  # (the photos of an iPhone: Safari shows them, another browser may not - the viewer then offers the download)
    ".heif": "image/heif",
}
OTHER_IMAGE = (
    ".tif",
    ".tiff",
    ".svg",
    ".raw",
    ".dng",
    ".ico",
)  # a picture, but the browser may not (or must not) show it itself
TEXT = (
    ".txt", ".log", ".csv", ".tsv", ".json", ".xml", ".md", ".ini", ".cfg", ".conf", ".yaml", ".yml", ".gpx", ".kml", ".nmea", ".lst", ".rtf",
)  # fmt: skip
VIDEO = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}
OTHER_VIDEO = (".avi", ".mkv", ".3gp", ".wmv", ".mpg", ".mpeg")
AUDIO = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg", ".aac": "audio/aac", ".flac": "audio/flac"}
ARCHIVE = (".zip", ".gz", ".tar", ".tgz", ".7z", ".rar", ".bz2", ".xz")
PACKED = frozenset({*IMAGE, *VIDEO, *AUDIO, *ARCHIVE, ".pdf", ".heic", ".heif"})  # already compressed: a zip only stores them


def _ext(name: str) -> str:
    return os.path.splitext(name)[1].lower()


def zip_type(name: str) -> int:
    """How a file goes into a zip: what is packed already (a photo, a video, a PDF, a zip) is only stored - packing it again costs time and gains nothing."""
    return zipfile.ZIP_STORED if _ext(name) in PACKED else zipfile.ZIP_DEFLATED


def kind_of(name: str) -> str:
    """What a file is (for its symbol): image | pdf | text | video | audio | archive | other."""
    ext = _ext(name)
    if ext in IMAGE or ext in OTHER_IMAGE:
        return "image"
    if ext == ".pdf":
        return "pdf"
    if ext in TEXT:
        return "text"
    if ext in VIDEO or ext in OTHER_VIDEO:
        return "video"
    if ext in AUDIO:
        return "audio"
    if ext in ARCHIVE:
        return "archive"
    return "other"


def media_type(name: str) -> str | None:
    """The type a file may be shown in by the browser itself - or ``None``: a download only."""
    ext = _ext(name)
    if ext in IMAGE:
        return IMAGE[ext]
    if ext == ".pdf":
        return "application/pdf"
    if ext in VIDEO:
        return VIDEO[ext]
    if ext in AUDIO:
        return AUDIO[ext]
    if ext in TEXT:
        return "text/plain"
    return None


def view_of(name: str) -> str:
    """How the viewer of the page shows a file: image | pdf | text | video | audio, or ``none`` (a card with the download only)."""
    shown = media_type(name)
    if not shown:
        return "none"
    if shown == "application/pdf":
        return "pdf"
    return "text" if shown == "text/plain" else shown.split("/")[0]


def text_charset(path: Path) -> str:
    """The logs of a diagnostic tool are often written in the Windows code page, not in UTF-8: the first 256 kB tell."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(256 * 1024)
    except OSError:
        return "utf-8"
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as err:
        return "utf-8" if err.start >= len(head) - 4 else "windows-1252"  # (a sign cut by the 256 kB is no sign of another code page)
    return "utf-8"


def disposition(inline: bool, name: str) -> str:
    """``Content-Disposition`` with the name in both forms (plain ASCII for old programs, UTF-8 for the rest); the name is clean, so nothing can end the header."""
    ascii_name = re.sub(r"[^A-Za-z0-9._ \-()]", "_", name) or "file"
    from urllib.parse import quote

    return f"{'inline' if inline else 'attachment'}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(name)}"


# ---------------------------------------------------------------- names


def clean_name(raw: object, fallback: str = "file") -> str:
    """A name that is safe in every place it may land (a zip, a download, another system): see the module text."""
    name = unicodedata.normalize("NFC", str(raw or ""))
    name = "".join(c for c in name if unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co"))  # control, direction, private signs
    name = _BAD.sub("_", name).strip(" .")
    if len(name) > MAX_NAME:
        stem, ext = os.path.splitext(name)
        ext = ext[:20]
        name = stem[: MAX_NAME - len(ext)].rstrip(" .") + ext
    return name or fallback


def begin(conn: sqlite3.Connection) -> None:
    """Take the write lock of the database BEFORE anything is read. Two uploads of the same name at once would otherwise both see the name free, and the second one's
    entry would fail (the name is unique): this way one waits for the other and then takes the next free name. Call it first in a unit of work that changes files."""
    conn.execute("BEGIN IMMEDIATE")


def _taken(conn: sqlite3.Connection, vid: int, folder_id: int | None, name: str, ignore: tuple[str, int] | None = None) -> bool:
    where = folder_id or 0
    for table, column, kind in (("file_folders", "parent_id", "d"), ("file_items", "folder_id", "f")):
        row = conn.execute(
            f"SELECT id FROM {table} WHERE vehicle_id = ? AND COALESCE({column}, 0) = ? AND name = ? COLLATE NOCASE",
            (vid, where, name),
        ).fetchone()
        if row and ignore != (kind, row["id"]):
            return True
    return False


def unique_name(
    conn: sqlite3.Connection, vid: int, folder_id: int | None, name: str, folder: bool = False, ignore: tuple[str, int] | None = None
) -> str:
    """``name`` if it is free in the folder, else ``name (2).ext``, ``name (3).ext`` ..."""
    if not _taken(conn, vid, folder_id, name, ignore):
        return name
    stem, ext = (name, "") if folder else os.path.splitext(name)
    n = 2
    while True:
        tail = f" ({n}){ext}"
        candidate = stem[: MAX_NAME - len(tail)].rstrip(" .") + tail
        if not _taken(conn, vid, folder_id, candidate, ignore):
            return candidate
        n += 1


# ---------------------------------------------------------------- where the bytes live


def root(vid: int) -> Path:
    return config.files_dir() / str(vid) / "explorer"


def path_of(vid: int, item_id: int) -> Path:
    return root(vid) / str(int(item_id))


def thumb_path(vid: int, item_id: int) -> Path:
    return root(vid) / ".thumbs" / f"{int(item_id)}.jpg"


def _no_thumb(vid: int, item_id: int) -> Path:
    return thumb_path(vid, item_id).with_suffix(".none")


def clean_partials(max_age: float = 6 * 3600) -> int:
    """Upload leftovers: a file that was being received when the app stopped (``.up-*.part``) is never entered anywhere. Called at every start; returns how many went."""
    gone = 0
    now = time.time()
    for part in config.files_dir().glob("*/explorer/.up-*.part"):
        try:
            if now - part.stat().st_mtime > max_age:
                part.unlink()
                gone += 1
        except OSError:
            continue
    return gone


def remove_files(vid: int, ids: list[int]) -> None:
    """The bytes of files whose rows are gone (called AFTER the database commit: a failed delete never loses a file)."""
    for item_id in ids:
        path_of(vid, item_id).unlink(missing_ok=True)
        thumb_path(vid, item_id).unlink(missing_ok=True)
        _no_thumb(vid, item_id).unlink(missing_ok=True)


def make_thumb(vid: int, item_id: int) -> Path | None:
    """A small JPEG of a picture for the list (made once, kept next to the files); ``None`` where Pillow cannot read the picture."""
    out = thumb_path(vid, item_id)
    if out.is_file():
        return out
    if _no_thumb(vid, item_id).is_file():  # tried before and not readable (a HEIC photo, a broken file): not tried again at every page
        return None
    try:
        from PIL import Image, ImageOps

        with Image.open(path_of(vid, item_id)) as img:
            img.draft(
                "RGB", (THUMB * 2, THUMB * 2)
            )  # a JPEG is decoded at a fraction of its size: a photo of 12 megapixels takes a few milliseconds
            img = ImageOps.exif_transpose(img)
            img.thumbnail((THUMB, THUMB))
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".part")
            img.convert("RGB").save(tmp, "JPEG", quality=78)
            os.replace(tmp, out)
        return out
    except Exception:  # a picture that cannot be read is no reason for an error page: the symbol stays
        try:
            _no_thumb(vid, item_id).parent.mkdir(parents=True, exist_ok=True)
            _no_thumb(vid, item_id).touch()
        except OSError:
            pass
        return None


def receive(vid: int, source: BinaryIO) -> tuple[Path, int, str]:
    """Copy an upload to a temporary file next to the files (checking the size and the free disk while it comes); returns (path, size, sha256).
    The caller moves the file to its place with ``place`` or, when something fails, deletes it."""
    folder = root(vid)
    folder.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(folder).free
    fd, tmp_name = tempfile.mkstemp(dir=folder, prefix=".up-", suffix=".part")
    tmp = Path(tmp_name)
    digest, size = hashlib.sha256(), 0
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := source.read(CHUNK):
                size += len(chunk)
                if size > MAX_FILE:
                    raise FileError("files.err_big")
                if free - size < RESERVE:
                    raise FileError("files.err_disk")
                digest.update(chunk)
                out.write(chunk)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return tmp, size, digest.hexdigest()


def place(conn: sqlite3.Connection, vid: int, folder_id: int | None, name: str, tmp: Path, size: int, sha256: str) -> tuple[int, str]:
    """Enter a received file in the folder under a free name and move its bytes to their place; returns (id, the name it got)."""
    if folder_id is not None and folder(conn, vid, folder_id) is None:
        tmp.unlink(missing_ok=True)
        raise FileError("files.err_gone")
    final = unique_name(conn, vid, folder_id, clean_name(name))
    item_id = conn.execute(
        "INSERT INTO file_items(vehicle_id, folder_id, name, size, sha256) VALUES(?,?,?,?,?)", (vid, folder_id, final, size, sha256)
    ).lastrowid
    try:
        os.replace(tmp, path_of(vid, item_id))
    except OSError:
        tmp.unlink(missing_ok=True)
        raise
    return item_id, final


# ---------------------------------------------------------------- folders and the tree


def folder(conn: sqlite3.Connection, vid: int, folder_id: int | None) -> sqlite3.Row | None:
    if folder_id is None:
        return None
    return conn.execute("SELECT * FROM file_folders WHERE id = ? AND vehicle_id = ?", (folder_id, vid)).fetchone()


def item(conn: sqlite3.Connection, vid: int, item_id: int) -> sqlite3.Row | None:
    """A file as the person who looks has it (hidden_files)."""
    return None if item_id in hidden_files(conn, vid) else _item(conn, vid, item_id)


def _item(conn: sqlite3.Connection, vid: int, item_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM file_items WHERE id = ? AND vehicle_id = ?", (item_id, vid)).fetchone()


def _papers(conn: sqlite3.Connection, vid: int) -> set[int]:
    """The files that are a paper of the page Costs (an invoice that waits to be booked)."""
    sql = "SELECT file_id FROM documents WHERE vehicle_id = ? AND category = 'invoice' AND file_id IS NOT NULL"
    return {r["file_id"] for r in conn.execute(sql, (vid,))}


def hidden_files(conn: sqlite3.Connection, vid: int) -> set[int]:
    """The files that are not there for the person who looks: the papers of Costs for who may not see the costs (rights.py). None away from a request."""
    return set() if rights.may_now(conn, vid, "costs", "view") else _papers(conn, vid)


def _not(hidden: set[int], column: str = "id") -> str:
    return f" AND {column} NOT IN ({','.join(str(int(i)) for i in hidden)})" if hidden else ""


def trail(conn: sqlite3.Connection, vid: int, folder_id: int | None) -> list[sqlite3.Row]:
    """The folders from the top down to ``folder_id`` (itself last); empty for the top."""
    if folder_id is None:
        return []
    return conn.execute(
        """WITH RECURSIVE up(id, parent_id, name, depth) AS (
               SELECT id, parent_id, name, 0 FROM file_folders WHERE id = ? AND vehicle_id = ?
               UNION ALL
               SELECT f.id, f.parent_id, f.name, up.depth + 1 FROM file_folders f JOIN up ON f.id = up.parent_id WHERE f.vehicle_id = ? AND up.depth < ?
           ) SELECT id, parent_id, name FROM up ORDER BY depth DESC""",
        (folder_id, vid, vid, MAX_DEPTH + 2),
    ).fetchall()


def subtree(conn: sqlite3.Connection, vid: int, folder_id: int) -> list[tuple[int, int]]:
    """The folder and every folder below it, as (id, level): the folder itself is level 1."""
    rows = conn.execute(
        """WITH RECURSIVE down(id, level) AS (
               SELECT id, 1 FROM file_folders WHERE id = ? AND vehicle_id = ?
               UNION ALL
               SELECT f.id, down.level + 1 FROM file_folders f JOIN down ON f.parent_id = down.id WHERE f.vehicle_id = ? AND down.level < ?
           ) SELECT id, level FROM down""",
        (folder_id, vid, vid, MAX_DEPTH + 2),
    ).fetchall()
    return [(r["id"], r["level"]) for r in rows]


def create_folder(conn: sqlite3.Connection, vid: int, parent_id: int | None, name: str) -> int:
    if parent_id is not None and folder(conn, vid, parent_id) is None:
        raise FileError("files.err_gone")
    if len(trail(conn, vid, parent_id)) + 1 > MAX_DEPTH:
        raise FileError("files.err_depth")
    clean = clean_name(name, "")
    if not clean:
        raise FileError("files.err_name")
    if _taken(conn, vid, parent_id, clean):
        raise FileError("files.err_taken")
    return conn.execute("INSERT INTO file_folders(vehicle_id, parent_id, name) VALUES(?,?,?)", (vid, parent_id, clean)).lastrowid


def ensure_path(conn: sqlite3.Connection, vid: int, parent_id: int | None, segments: list[str]) -> int | None:
    """The folder at ``segments`` below ``parent_id`` - made where it does not exist yet (a dropped folder keeps its shape)."""
    current = parent_id
    for raw in segments:
        name = clean_name(raw, "")
        if not name:
            continue
        row = conn.execute(
            "SELECT id FROM file_folders WHERE vehicle_id = ? AND COALESCE(parent_id, 0) = ? AND name = ? COLLATE NOCASE",
            (vid, current or 0, name),
        ).fetchone()
        current = row["id"] if row else create_folder(conn, vid, current, name)
    return current


def rename(conn: sqlite3.Connection, vid: int, token: str, name: str) -> str:
    """Give a folder (``d12``) or a file (``f7``) another name; returns the clean name."""
    kind, ident = parse_token(token)
    clean = clean_name(name, "")
    if not clean:
        raise FileError("files.err_name")
    if kind == "d":
        row = folder(conn, vid, ident)
        parent = row["parent_id"] if row else None
        table = "file_folders"
    else:
        row = item(conn, vid, ident)
        parent = row["folder_id"] if row else None
        table = "file_items"
    if row is None:
        raise FileError("files.err_gone")
    if clean != row["name"] and _taken(conn, vid, parent, clean, (kind, ident)):
        raise FileError("files.err_taken")
    conn.execute(f"UPDATE {table} SET name = ? WHERE id = ?", (clean, ident))
    return clean


# ---------------------------------------------------------------- tokens: a selection is a list of ``d<id>`` and ``f<id>``


def parse_token(token: str) -> tuple[str, int]:
    if len(token) < 2 or token[0] not in "df" or not token[1:].isdigit():
        raise FileError("files.err_gone")
    return token[0], int(token[1:])


def split_tokens(tokens: list[str]) -> tuple[list[int], list[int]]:
    """(folder ids, file ids) of a selection; a token that is none is refused."""
    folders: list[int] = []
    files: list[int] = []
    for token in tokens:
        kind, ident = parse_token(token.strip())
        (folders if kind == "d" else files).append(ident)
    return folders, files


def delete(conn: sqlite3.Connection, vid: int, tokens: list[str], own: bool = False) -> list[int]:
    """Remove the selection with everything below it from the database; returns the ids of the files whose bytes are to go (``remove_files``, after the commit).
    ``own``: the app removes the file of a paper it deletes (docfiles.drop) - what the person may see of the explorer asks nothing about that."""
    folders, files = split_tokens(tokens)
    folder_ids: set[int] = set()
    for fid in folders:
        folder_ids.update(i for i, _ in subtree(conn, vid, fid))
    find = _item if own else item
    item_ids = {row["id"] for fid in files if (row := find(conn, vid, fid))}
    for chunk in _chunks(sorted(folder_ids)):
        marks = ",".join("?" * len(chunk))
        item_ids.update(
            r["id"] for r in conn.execute(f"SELECT id FROM file_items WHERE vehicle_id = ? AND folder_id IN ({marks})", (vid, *chunk))
        )
    if item_ids and not own and not rights.may_now(conn, vid, "costs", "edit") and item_ids & _papers(conn, vid):
        raise FileError("files.err_costs")  # (a paper IS its file: deleting it would delete what belongs to Costs)
    for chunk in _chunks(sorted(item_ids)):
        marks = ",".join("?" * len(chunk))
        # a paper IS its file (docfiles.py): when the file goes, the row of the paper goes with it - it must not stay behind as a paper that waits to be booked, without its file
        conn.execute(f"DELETE FROM documents WHERE vehicle_id = ? AND file_id IN ({marks})", (vid, *chunk))
        conn.execute(f"DELETE FROM file_items WHERE vehicle_id = ? AND id IN ({marks})", (vid, *chunk))
    for chunk in _chunks(sorted(folder_ids)):
        conn.execute(f"DELETE FROM file_folders WHERE vehicle_id = ? AND id IN ({','.join('?' * len(chunk))})", (vid, *chunk))
    return sorted(item_ids)


def move(conn: sqlite3.Connection, vid: int, tokens: list[str], target: int | None) -> int:
    """Put the selection into another folder (``None``: the top). A name that is taken there becomes ``name (2)``; a folder cannot go into itself or into
    one below it, and the tree stays within ``MAX_DEPTH``. Returns how many were moved."""
    if target is not None and folder(conn, vid, target) is None:
        raise FileError("files.err_gone")
    folders, files = split_tokens(tokens)
    depth = len(trail(conn, vid, target))
    above = {r["id"] for r in trail(conn, vid, target)}
    moved = 0
    for fid in folders:
        row = folder(conn, vid, fid)
        if row is None or fid in above:
            if row is not None:
                raise FileError("files.err_into_itself")
            continue
        if (row["parent_id"] or 0) == (target or 0):
            continue
        if depth + max(level for _, level in subtree(conn, vid, fid)) > MAX_DEPTH:
            raise FileError("files.err_depth")
        name = unique_name(conn, vid, target, row["name"], folder=True, ignore=("d", fid))
        conn.execute("UPDATE file_folders SET parent_id = ?, name = ? WHERE id = ?", (target, name, fid))
        moved += 1
    for fid in files:
        row = item(conn, vid, fid)
        if row is None or (row["folder_id"] or 0) == (target or 0):
            continue
        name = unique_name(conn, vid, target, row["name"], ignore=("f", fid))
        conn.execute("UPDATE file_items SET folder_id = ?, name = ? WHERE id = ?", (target, name, fid))
        moved += 1
    return moved


def _chunks(values: list[int], size: int = 500) -> Iterator[list[int]]:
    for start in range(0, len(values), size):
        yield values[start : start + size]


# ---------------------------------------------------------------- the lists


def listing(conn: sqlite3.Connection, vid: int, folder_id: int | None, limit: int = 50, offset: int = 0) -> tuple[list[sqlite3.Row], int]:
    """The entries of a folder, folders first (each with how many entries it holds); returns (rows of one batch, how many there are in all)."""
    where = folder_id or 0
    hidden = hidden_files(conn, vid)
    shown, inside = _not(hidden), _not(hidden, "i.id")
    total = (
        conn.execute("SELECT COUNT(*) FROM file_folders WHERE vehicle_id = ? AND COALESCE(parent_id, 0) = ?", (vid, where)).fetchone()[0]
        + conn.execute(
            f"SELECT COUNT(*) FROM file_items WHERE vehicle_id = ? AND COALESCE(folder_id, 0) = ?{shown}", (vid, where)
        ).fetchone()[0]
    )
    rows = conn.execute(
        f"""SELECT * FROM (
                SELECT 'd' AS kind, f.id, f.name, 0 AS size, f.created_at,
                       (SELECT COUNT(*) FROM file_folders c WHERE c.parent_id = f.id) + (SELECT COUNT(*) FROM file_items i WHERE i.folder_id = f.id{inside}) AS n,
                       '' AS v
                  FROM file_folders f WHERE f.vehicle_id = ? AND COALESCE(f.parent_id, 0) = ?
                UNION ALL
                SELECT 'f', id, name, size, created_at, 0, COALESCE(substr(sha256, 1, 8), '') FROM file_items WHERE vehicle_id = ? AND COALESCE(folder_id, 0) = ?{shown}
            ) ORDER BY kind, name COLLATE NOCASE, id LIMIT ? OFFSET ?""",
        (vid, where, vid, where, limit, offset),
    ).fetchall()
    return rows, total


def usage(conn: sqlite3.Connection, vid: int) -> tuple[int, int, int]:
    """(files, folders, bytes) of the whole car."""
    shown = _not(hidden_files(conn, vid))
    files, size = conn.execute(f"SELECT COUNT(*), COALESCE(SUM(size), 0) FROM file_items WHERE vehicle_id = ?{shown}", (vid,)).fetchone()
    folders = conn.execute("SELECT COUNT(*) FROM file_folders WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    return files, folders, size


def tree(conn: sqlite3.Connection, vid: int, skip: list[int] | None = None) -> list[dict]:
    """Every folder of the car, in the order of a tree, with its level and path - the list a person picks a target from (``skip``: folders - and
    what is below them - that are no target: the ones being moved)."""
    rows = conn.execute("SELECT id, parent_id, name FROM file_folders WHERE vehicle_id = ? ORDER BY name COLLATE NOCASE", (vid,)).fetchall()
    children: dict[int, list[sqlite3.Row]] = {}
    for row in rows:
        children.setdefault(row["parent_id"] or 0, []).append(row)
    out: list[dict] = []
    skipped = set(skip or [])

    def walk(parent: int, level: int, path: str) -> None:
        for row in children.get(parent, []):
            if row["id"] in skipped:
                continue
            here = f"{path}/{row['name']}" if path else row["name"]
            out.append({"id": row["id"], "name": row["name"], "level": level, "path": here})
            walk(row["id"], level + 1, here)

    walk(0, 1, "")
    return out


# ---------------------------------------------------------------- zip: made while it is sent


class _Sink:
    """What a zip writes into: collects the bytes; ``drain`` hands them on. It can say where it is but cannot seek, so the zip writes its sizes AFTER each file."""

    def __init__(self) -> None:
        self.parts: list[bytes] = []
        self.pos = 0

    def write(self, data: bytes) -> int:
        self.parts.append(bytes(data))
        self.pos += len(data)
        return len(data)

    def tell(self) -> int:
        return self.pos

    def flush(self) -> None:
        pass

    def drain(self) -> Iterator[bytes]:
        parts, self.parts = self.parts, []
        for part in parts:
            if part:
                yield part


def zip_entries(
    conn: sqlite3.Connection, vid: int, tokens: list[str] | None, folder_id: int | None, top: str
) -> list[tuple[str, Path | None]]:
    """What goes into a zip, as (name inside the zip, file on the disk - ``None`` for a folder). The selection (``tokens``), else the folder, else
    the whole car; everything lies inside ONE top folder named ``top``."""
    top = clean_name(top, "files")
    shown = _not(hidden_files(conn, vid))
    entries: list[tuple[str, Path | None]] = [(f"{top}/", None)]
    used: set[str] = set()

    def free(arc: str, dirs: bool = False) -> str:
        base, n = arc, 2
        while arc.lower() in used:
            arc = f"{base} ({n})"
            n += 1
        used.add(arc.lower())
        return arc + ("/" if dirs else "")

    def add_folder(folder_id_: int | None, arc: str) -> None:
        for row in conn.execute(
            "SELECT id, name FROM file_folders WHERE vehicle_id = ? AND COALESCE(parent_id, 0) = ? ORDER BY name COLLATE NOCASE",
            (vid, folder_id_ or 0),
        ).fetchall():
            here = f"{arc}/{row['name']}"
            entries.append((here + "/", None))
            add_folder(row["id"], here)
        for row in conn.execute(
            f"SELECT id, name FROM file_items WHERE vehicle_id = ? AND COALESCE(folder_id, 0) = ?{shown} ORDER BY name COLLATE NOCASE",
            (vid, folder_id_ or 0),
        ).fetchall():
            entries.append((f"{arc}/{row['name']}", path_of(vid, row["id"])))

    if tokens:
        folders, files = split_tokens(tokens)
        for fid in folders:
            row = folder(conn, vid, fid)
            if row:
                arc = f"{top}/{free(row['name'])}"
                entries.append((arc + "/", None))
                add_folder(fid, arc)
        for fid in files:
            row = item(conn, vid, fid)
            if row:
                entries.append((f"{top}/{free(row['name'])}", path_of(vid, fid)))
    else:
        add_folder(folder_id, top)
    return entries


def zip_stream(entries: list[tuple[str, Path | None]]) -> Iterator[bytes]:
    """The zip, in pieces, while it is written: a file is read a megabyte at a time, so a car with gigabytes never needs the memory or the disk for a copy."""
    sink = _Sink()
    with zipfile.ZipFile(sink, "w", allowZip64=True) as zf:  # type: ignore[arg-type]
        for arc, path in entries:
            if path is None:
                info = zipfile.ZipInfo(arc, date_time=time.localtime()[:6])
                info.external_attr = (0o40755 << 16) | 0x10
                zf.writestr(info, b"")
                yield from sink.drain()
                continue
            try:
                src = open(path, "rb")  # noqa: SIM115 (closed below)
                stat = os.fstat(src.fileno())
            except OSError:  # a file that has gone since the list was made is left out
                continue
            with src:
                stamp = time.localtime(stat.st_mtime)[:6]
                info = zipfile.ZipInfo(arc, date_time=stamp if stamp[0] >= 1980 else (1980, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                info.compress_type = zipfile.ZIP_STORED if _ext(arc) in PACKED else zipfile.ZIP_DEFLATED
                with zf.open(info, "w", force_zip64=stat.st_size > (1 << 30)) as dest:
                    while chunk := src.read(CHUNK):
                        dest.write(chunk)
                        yield from sink.drain()
            yield from sink.drain()
    yield from sink.drain()
