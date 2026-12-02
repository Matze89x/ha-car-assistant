"""A backup as a download: built on the DISK, sent from there, removed afterwards.

A backup used to be built in memory (a ``BytesIO`` and then a second copy of it for the answer): with many files that is twice the size of the backup in the working
memory of a small computer. Now the zip is written into a temporary file piece by piece (``backup.create(out=...)``, ``vehiclebackup.export(out=...)``) and
the answer reads it from there; the file goes when the answer is done."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

from starlette.background import BackgroundTask
from starlette.responses import FileResponse


def _drop(path: str) -> None:
    Path(path).unlink(missing_ok=True)


def respond(build: Callable[[BinaryIO], object], disposition: str) -> FileResponse:
    """``build(file)`` writes the zip into the file; what ``build`` raises (a too short passphrase, files too large) is raised on, nothing is left lying around."""
    fd, name = tempfile.mkstemp(prefix="ca-backup-", suffix=".zip")
    try:
        with os.fdopen(fd, "wb") as out:
            build(out)
    except BaseException:
        _drop(name)
        raise
    return FileResponse(
        name,
        media_type="application/zip",
        headers={"Content-Disposition": disposition, "Cache-Control": "no-store"},
        background=BackgroundTask(_drop, name),
    )
