"""Fault codes in words: the catalog of the generic OBD-II codes that ships with the app.

The app never talks to a car and fetches nothing at run time: a plugin reads the fault memory and delivers the codes (``scans.py``, ``warnings``). What a
code *means* is data, so it lives here - for every plugin and every source at once, in the language of the page, with the details a short text cannot hold
(description, common causes, symptoms, flags, a first hint on the repair).

The data is the OBD-II code data of OBDex (https://github.com/foerbsnavi/obdex, CC0-1.0): 9,533 generic codes (P0, P2, P3, U0, U3, B0, C0) in English and
German. ``tools/build_faultcodes.py`` shrinks the project's file to what the Security page shows and packs 32 neighbouring codes into one compressed block
of ``faultdata/obdex-generic.db``; this module only READS that file, one block at a time (a lookup costs one small decompression, nothing is loaded up
front). Manufacturer codes (P1xxx, U1xxx, five-digit numbers of a make) are not in it: nothing is guessed - such a code is shown as the code with its
family, as before. A language the data does not have (Polish) falls back to English.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import zlib
from functools import lru_cache
from pathlib import Path

DB = Path(__file__).parent / "faultdata" / "obdex-generic.db"
LANGS = {"en": 0, "de": 1}  # the order of the pairs in the file
# A code of the standard (P0420) with or without the fault-type byte of ISO 14229 behind it (P0420-11, P042011): it is found by its first five characters.
SHAPE = re.compile(r"([PCBU][0-9A-F]{4})(?:[-_. ]?[0-9A-F]{2})?")
LIKELY = {"h": "high", "m": "medium", "l": "low"}
FLAGS = ("mil", "emissions_relevant", "drive_cycle_required", "limp_mode_possible")  # the order the page tells them in

_lock = threading.Lock()
_conn: sqlite3.Connection | bool | None = None  # None: not opened yet, False: there is no usable file


def base(code: str) -> str | None:
    """The code the catalog is asked for: ``P0420-11`` -> ``P0420``; ``None`` for what is no standard code (P1A2B is not in the data either, but a
    manufacturer code never has an entry - the question is only the shape)."""
    found = SHAPE.fullmatch(code.strip().upper()) if isinstance(code, str) else None
    return found.group(1) if found else None


def _open() -> sqlite3.Connection | None:
    global _conn
    if _conn is None:
        try:
            _conn = sqlite3.connect(f"{DB.as_uri()}?mode=ro&immutable=1", uri=True, check_same_thread=False) if DB.is_file() else False
        except sqlite3.Error:
            _conn = False
    return _conn or None


@lru_cache(maxsize=48)
def _block(first: str) -> bytes:
    """One block of 32 codes, unpacked (about 80 kB): the next code of the same page is most likely in it."""
    with _lock:
        conn = _open()
        row = conn.execute("SELECT data FROM blocks WHERE first = ?", (first,)).fetchone() if conn else None
    return zlib.decompress(row[0]) if row else b""


def _find(code: str) -> dict | None:
    with _lock:
        conn = _open()
        row = (
            conn.execute("SELECT first FROM blocks WHERE first <= ? AND last >= ? ORDER BY first DESC LIMIT 1", (code, code)).fetchone()
            if conn
            else None
        )
    if not row:
        return None
    marker = b'{"k":"' + code.encode() + b'"'
    for line in _block(row[0]).split(b"\n"):
        if line.startswith(marker):
            try:
                return json.loads(line)
            except ValueError:
                return None
    return None


def available() -> bool:
    """Is the catalog file there (a build without it still works: the page then shows the code and its family)?"""
    with _lock:
        return _open() is not None


def _pick(pair: list, i: int) -> str:
    return (pair[i] if i < len(pair) else "") or pair[0]


def lookup(code: str, lang: str = "en") -> dict | None:
    """What the catalog knows about a code, in the language of the page: ``{"code", "title", "description", "causes": [{"likelihood", "text"}], "symptoms":
    [text], "flags": [name], "repair": {"difficulty", "diy", "hours": [from, to]} | None}``; ``None`` for a code that is not in it."""
    head = base(code)
    rec = _find(head) if head else None
    if rec is None:
        return None
    i = LANGS.get((lang or "en").split("-")[0].lower(), 0)
    repair = rec.get("r")
    return {
        "code": rec["k"],
        "title": _pick(rec["t"], i),
        "description": _pick(rec["d"], i),
        "causes": [{"likelihood": LIKELY.get(c[0], "medium"), "text": c[1 + i] or c[1]} for c in rec.get("c", [])],
        "symptoms": [_pick(s, i) for s in rec.get("s", [])],
        "flags": [f for f in FLAGS if f in rec.get("f", [])],
        "repair": {"difficulty": repair[0], "diy": bool(repair[1]), "hours": repair[2]} if repair else None,
    }


def title(code: str, lang: str = "en") -> str:
    """The short name of a code ('' when the catalog has none)."""
    found = lookup(code, lang)
    return found["title"] if found else ""


def info() -> dict[str, str]:
    """Where the data comes from (the ``meta`` table of the file): ``source``, ``license``, ``attribution``, ``codes``, ... - empty without the file."""
    with _lock:
        conn = _open()
        return dict(conn.execute("SELECT key, value FROM meta").fetchall()) if conn else {}
