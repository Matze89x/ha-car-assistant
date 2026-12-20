"""The style sheets as they go to the browser: without their comments and without the blank space around the lines.

The sources keep their comments - they are the notes of the design (why a rule is there, what it must never do) - but a phone has no use for a quarter of the
file that is only text for people. ``lean`` takes them out when the file is served (once per file, kept in memory); the file on disk is never changed.

Only what cannot change a single rule is removed: comments (also inside a value: a comment between two words stays a space), the indentation and the empty
lines. A string ("...", '...') and an address without quotes (``url(data:...)``) are copied as they are, so a ``/*`` inside them is not taken for a comment.
"""

from __future__ import annotations

import re

REVISION = 2  # part of the fingerprint of the files: change it with the way ``lean`` works (a browser keeps an address for good)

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


_BLANK = re.compile(r"\s+")
_AROUND = re.compile(r"\s*([{};,>])\s*")  # no blank space is needed around these (``>`` outside of ``calc()``, where only + and - need it)
_AFTER_COLON = re.compile(r":\s+")  # (a blank BEFORE a colon matters: ``a :hover`` is not ``a:hover``)


def _squeeze(text: str) -> str:
    """One stretch of plain css (no string, no address): blank space is one space, none around ``{ } ; , >`` and after ``:``, no ``;`` before ``}``."""
    text = _BLANK.sub(" ", text)
    text = _AROUND.sub(r"\1", text)
    text = _AFTER_COLON.sub(":", text)
    return text.replace(";}", "}")


def lean(css: str) -> str:
    """The same style sheet, without comments, indentation, empty lines and the blank space no browser needs. Strings and addresses are copied as they are."""
    out: list[str] = []
    last = 0
    for match in _TOKEN.finditer(css):
        out.append(_squeeze(css[last : match.start()]))
        out.append(_keep(match) if match.group(0).startswith("/*") else match.group(0))
        last = match.end()
    out.append(_squeeze(css[last:]))
    return "".join(out).replace("}", "}\n").strip() + "\n"
