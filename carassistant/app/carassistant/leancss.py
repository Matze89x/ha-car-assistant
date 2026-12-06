"""The style sheets as they go to the browser: without their comments and without the blank space around the lines.

The sources keep their comments - they are the notes of the design (why a rule is there, what it must never do) - but a phone has no use for a quarter of the
file that is only text for people. ``lean`` takes them out when the file is served (once per file, kept in memory); the file on disk is never changed.

Only what cannot change a single rule is removed: comments (also inside a value: a comment between two words stays a space), the indentation and the empty
lines. A string ("...", '...') and an address without quotes (``url(data:...)``) are copied as they are, so a ``/*`` inside them is not taken for a comment.
"""

from __future__ import annotations

import re

REVISION = 1  # part of the fingerprint of the files: change it with the way ``lean`` works (a browser keeps an address for good)

_TOKEN = re.compile(
    r"""
      "(?:\\.|[^"\\])*"          # a string in double quotes
    | '(?:\\.|[^'\\])*'          # a string in single quotes
    | url\((?!\s*["'])[^)]*\)    # an address without quotes
    | /\*.*?\*/                  # a comment
    """,
    re.S | re.X,
)


def _keep(match: re.Match[str]) -> str:
    text = match.group(0)
    return " " if text.startswith("/*") else text


def lean(css: str) -> str:
    """The same style sheet, without comments, indentation and empty lines."""
    without = _TOKEN.sub(_keep, css)
    lines = (line.strip() for line in without.splitlines())
    return "\n".join(line for line in lines if line) + "\n"
