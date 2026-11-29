"""A backup as the restore sees it: the bytes of a file (a source, a test, the safety copy) or a FILE (an upload that the web server keeps on disk, or a kept
file of the restore question) - the zip is read from there, member by member, instead of holding the whole file in memory (a backup can be 300 MB)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import BinaryIO

Source = bytes | bytearray | memoryview | str | Path | BinaryIO


def size_of(source: Source) -> int:
    """How large the file is, without reading it."""
    if isinstance(source, bytes | bytearray | memoryview):
        return len(source)
    if isinstance(source, str | Path):
        return Path(source).stat().st_size
    here = source.tell()
    source.seek(0, io.SEEK_END)
    size = source.tell()
    source.seek(here)
    return size


def open_zip(source: Source) -> zipfile.ZipFile:
    """The zip of ``source`` (raises ``zipfile.BadZipFile`` for a file that is none)."""
    if isinstance(source, bytes | bytearray | memoryview):
        return zipfile.ZipFile(io.BytesIO(source))
    return zipfile.ZipFile(source)


def keep(source: Source, destination: Path) -> None:
    """Put the file where it waits (a restore that needs an answer first): copied piece by piece, never as one block."""
    if isinstance(source, bytes | bytearray | memoryview):
        destination.write_bytes(source)
        return
    import shutil

    if isinstance(source, str | Path):
        shutil.copyfile(source, destination)
        return
    source.seek(0)
    with destination.open("wb") as out:
        shutil.copyfileobj(source, out, 1024 * 1024)
