"""The scripts as they go to the browser: without comment lines, indentation and empty lines.

Like ``leancss`` the sources keep their notes; the file on disk is never changed. Only what cannot change what a script does is removed, and only whole lines:
a line that is nothing but a ``//`` comment, a block comment that starts a line, the indentation, the empty lines. The line breaks themselves stay (a script
that leans on automatic semicolons reads the same), a trailing comment after code stays, and the lines inside a template literal (a text in backticks that
runs over several lines) are copied untouched - there the blank space is part of the text.
"""

from __future__ import annotations

REVISION = 1  # part of the fingerprint of the files (``web._asset_version``): change it with the way ``lean`` works


def _ticks(line: str) -> int:
    """How many backticks in this line open or close a template literal (a backslash in front makes one plain text)."""
    count, i = 0, 0
    while i < len(line):
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == "`":
            count += 1
        i += 1
    return count


def lean(js: str) -> str:
    """The same script without whole comment lines, indentation and empty lines."""
    out: list[str] = []
    in_template = in_block = False
    for line in js.split("\n"):
        if in_template:
            out.append(line)
            in_template = _ticks(line) % 2 == 0
            continue
        text = line.strip()
        if in_block:
            if "*/" not in text:
                continue
            in_block, text = False, text.split("*/", 1)[1].strip()
        if text.startswith("/*"):
            end = text.find("*/", 2)
            if end < 0:
                in_block = True
                continue
            text = text[end + 2 :].strip()
        if not text or text.startswith("//"):
            continue
        out.append(text)
        in_template = _ticks(text) % 2 == 1
    return "\n".join(out) + "\n"
