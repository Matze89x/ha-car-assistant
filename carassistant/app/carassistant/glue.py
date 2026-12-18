"""A number and its unit never part: ``650 km`` is written with a no-break space, so a line is never broken between the figure and the unit.

Done ONCE, on the finished page (``web.render``), in every language, for every text of the page - the templates, the translations and the figures of a plugin
alike. Only the text of the page is touched: never a tag or an attribute (a class list such as ``c4 s`` must stay as it is), never ``<script>``, ``<style>``,
``<textarea>`` or a comment. The figure and the unit may stand in two tags (``650 <span class="unit">km</span>``): the space between them is found as well,
when only plain inline tags (``span``, ``b``, ``small`` ...) lie in between.
"""

from __future__ import annotations

import re

NBSP = "\u00a0"
# the units that follow a figure in the app; a unit is a unit only when no letter follows it ("5 m" yes, "5 mal" no)
_UNIT = (
    r"(?:km/h|mph|km|mi|ml|mm|cm|mg|kg|kWh|kW|Wh|mΩ|MB|GB|kB|Nm|rpm|ppm|hPa|kPa|bar|psi|mpg|min|CHF|PLN|EUR|USD|GBP|zł|"
    r"[mglhsVL]|°C|°F|%|€|\$|£)"
)
_END = r"(?![A-Za-zÀ-ÖØ-öø-ÿĀ-ž])"
_INSIDE = re.compile(rf"(?<=\d) (?={_UNIT}{_END})")
_STARTS = re.compile(rf"^{_UNIT}{_END}")
_SPLIT = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<textarea\b.*?</textarea>|<!--.*?-->|<[^>]+>)", re.S | re.I)
_INLINE = re.compile(r"^</?(?:span|b|strong|i|em|small|sup|sub|a|abbr|bdi|code)\b", re.I)


def _only_inline_between(parts: list[str], i: int, j: int) -> bool:
    return all(_INLINE.match(parts[k]) for k in range(i + 1, j, 2))


def glue(html: str) -> str:
    """The page with a no-break space between every figure and its unit."""
    parts = _SPLIT.split(html)
    texts = range(0, len(parts), 2)
    for i in texts:
        if parts[i]:
            parts[i] = _INSIDE.sub(NBSP, parts[i])
    for i in texts:  # a figure at the end of one text and its unit at the start of the next (a tag in between)
        if not parts[i] or not ((parts[i].endswith(" ") and parts[i][-2:-1].isdigit()) or parts[i][-1:].isdigit()):
            continue
        j = i + 2
        while j < len(parts) and not parts[j].strip() and j - i < 8:  # a text of nothing but blanks between two tags
            j += 2
        if j >= len(parts) or not _only_inline_between(parts, i, j):
            continue
        if parts[i].endswith(" ") and _STARTS.match(parts[j]):
            parts[i] = parts[i][:-1] + NBSP
        elif parts[i][-1:].isdigit() and parts[j].startswith(" ") and _STARTS.match(parts[j][1:]):
            parts[j] = NBSP + parts[j][1:]
    return "".join(parts)
