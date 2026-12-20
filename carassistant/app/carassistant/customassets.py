"""``custom.css`` and ``custom.js`` of a package: styles and code for the package's OWN pages (docs/plugins.md, "Own styles and code of a page").

A package names the two files in its ``files`` like any other file (checksum, size - they are part of what the person approves) and the pages of that package
load them, and only them: never another page, never before the package is approved. The app hands the files out itself (``pagemods_web``).

The style sheet is not trusted. It is rewritten on the way out so that

* every rule applies below the page of the package only (``main[data-int="<id>"]``; ``html`` / ``body`` / ``:root`` mean that page root),
* no ``@import``, no address except ``data:`` (an image inside the file), ``position`` only ``static`` / ``relative`` / ``absolute``, no ``z-index`` above 10, nothing that
  runs (``expression()``, ``behavior``, ``-moz-binding``), no escapes (a backslash outside a string) and no ``var()`` in ``position`` / ``z-index`` - a declaration like
  that is left out, the rest of the rule stays,
* a rule inside a rule (CSS nesting) is left out, so are ``@property``, ``@counter-style`` and ``@font-face`` (they would change the whole page, not only this one);
  the names of ``@keyframes`` get the id of the package in front (the page has animations of its own with names of their own).

The script is handed out as it is (the person approved exactly these bytes, the CSP allows scripts of this address only) - see the notes in the docs.
"""

from __future__ import annotations

import re

NAMES = ("custom.css", "custom.js")
REVISION = (
    3  # the cleaning rules: part of the address of the style sheet, so a better cleaner is fetched at once (the answer is kept for a year)
)
MAX_Z = 10
_BAD_VALUE = re.compile(r"expression\s*\(|javascript\s*:|-moz-binding|behavior\s*:", re.I)
_POSITIONS = ("static", "relative", "absolute")
_URL = re.compile(r"url\(\s*(?P<q>[\"']?)(?P<u>.*?)(?P=q)\s*\)", re.I | re.S)
_Z = re.compile(r"^\s*(-?\d+)\s*(!important)?\s*$", re.I)
_KEYFRAMES = ("keyframes", "-webkit-keyframes")
_WRAPPERS = ("media", "supports", "container", "layer")


def root(addon_id: str) -> str:
    """The selector of the page root of a package (``<main data-int="...">``)."""
    return f'main[data-int="{addon_id}"]'


def _strip_comments(css: str) -> str:
    out, i, n = [], 0, len(css)
    while i < n:
        ch = css[i]
        if ch in "\"'":
            j = i + 1
            while j < n and css[j] != ch:
                j += 2 if css[j] == "\\" else 1
            out.append(css[i : j + 1])
            i = j + 1
        elif ch == "\\":
            out.append(css[i : i + 2])
            i += 2
        elif css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(" ")
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _split(text: str, sep: str) -> list[str]:
    """Split at ``sep`` outside of strings and brackets."""
    parts, depth, cur, i, n = [], 0, [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "\"'":
            j = i + 1
            while j < n and text[j] != ch:
                j += 2 if text[j] == "\\" else 1
            cur.append(text[i : j + 1])
            i = j + 1
            continue
        if ch == "\\":  # an escaped character is never a bracket or a separator
            cur.append(text[i : i + 2])
            i += 2
            continue
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _block_end(css: str, start: int) -> int:
    """Index of the ``}`` that closes the ``{`` at ``start`` (strings skipped); the end of the text when it never closes."""
    depth, i, n = 0, start, len(css)
    while i < n:
        ch = css[i]
        if ch in "\"'":
            j = i + 1
            while j < n and css[j] != ch:
                j += 2 if css[j] == "\\" else 1
            i = j + 1
            continue
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return n


def _outside_strings(value: str) -> str:
    return re.sub(r"\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'", '""', value)


def _clean_value(prop: str, value: str) -> str | None:
    """The value, or None when this declaration must go."""
    value = re.sub(
        r"\s*[\r\n]+\s*", " ", value
    )  # a value over several lines is ONE line when it is served: what is checked below is what the browser reads
    bare = _outside_strings(value)
    if "\\" in bare:  # an escape could spell anything (``\66 ixed``, ``\75 rl(``)
        return None
    if _BAD_VALUE.search(value) or _BAD_VALUE.search(prop):
        return None
    for match in _URL.finditer(value):
        if not match.group("u").strip().lower().startswith("data:"):
            return None
    if re.search(
        r"(?<![\w])(?:-[a-z]+-)?(?:src|image-set|image|cross-fade)\s*\(\s*[\"']", value, re.I
    ):  # an address written as a plain string
        return None
    low = prop.strip().lower()
    if low == "position":
        word = value.strip().lower().replace("!important", "").strip()
        return value.strip() if word in _POSITIONS else None
    if low == "z-index":
        match = _Z.match(value)
        if not match:
            return None
        return f"{min(int(match.group(1)), MAX_Z)}{' !important' if match.group(2) else ''}"
    return value.strip()


def _declarations(body: str, names: dict[str, str] | None = None) -> str:
    out = []
    for item in _split(body, ";"):
        if "{" in item or "}" in item:  # a rule inside a rule
            continue
        if ":" not in item:
            continue
        prop, value = item.split(":", 1)
        prop = prop.strip()
        if not prop or not re.fullmatch(r"-{0,2}[A-Za-z_][\w-]*", prop):
            continue
        cleaned = _clean_value(prop, value)
        if cleaned and names and prop.lower() in ("animation", "animation-name", "-webkit-animation", "-webkit-animation-name"):
            cleaned = re.sub(
                r"[A-Za-z_][\w-]*", lambda m: names.get(m.group(0), m.group(0)), cleaned
            )  # a name of a keyframes block of this sheet
        if cleaned:
            out.append(f"{prop}:{cleaned}")
    return ";".join(out)


def _scope_selector(selector: str, scope: str) -> str | None:
    selector = selector.strip()
    if not selector or selector.startswith(("@", ">", "+", "~")) or "\\" in selector:
        return None
    match = re.match(r"^(html|body|:root)(?![\w-])", selector, re.I)
    if match:
        rest = selector[match.end() :]
        if not rest:
            return scope
        if (
            rest[0] in " >" or rest[0] in ".:[#"
        ):  # the root itself with a class / state, or a descendant / child of it (never a sibling: ``+`` / ``~``)
            stripped = rest.lstrip()
            if stripped[:1] in ("+", "~"):
                return None
            return f"{scope}{rest}"
        return None
    return f"{scope} {selector}"


def _rules(css: str, scope: str, names: dict[str, str], depth: int = 0) -> str:
    out: list[str] = []
    i, n = 0, len(css)
    while i < n:
        while i < n and css[i] in " \t\r\n;":
            i += 1
        if i >= n:
            break
        open_at = css.find("{", i)
        semi_at = css.find(";", i)
        if css[i] == "@" and (open_at < 0 or 0 <= semi_at < open_at):  # @import, @charset, @namespace: gone
            i = (semi_at if semi_at >= 0 else n) + 1
            continue
        if open_at < 0:
            break
        end = _block_end(css, open_at)
        head, inner = css[i:open_at].strip(), css[open_at + 1 : end]
        i = end + 1
        if head.startswith("@"):
            found = re.match(r"@([\w-]+)", head)
            name = found.group(1).lower() if found else ""
            if (
                name in _KEYFRAMES
            ):  # from / to / percentages; only the declarations are cleaned, the name gets the id of the package in front
                frames = []
                for frame, block in re.findall(r"([^{}]+)\{([^{}]*)\}", inner):
                    body = _declarations(block)
                    if body:
                        frames.append(f"{frame.strip()}{{{body}}}")
                label = head.split(None, 1)[1].strip() if len(head.split(None, 1)) > 1 else ""
                if re.fullmatch(r"[A-Za-z_][\w-]*", label):
                    out.append(f"@{name} {names.get(label, label)}{{{''.join(frames)}}}")
            elif name in _WRAPPERS and depth < 3:
                body = _rules(inner, scope, names, depth + 1)
                if body:
                    out.append(f"{head}{{{body}}}")
            continue  # (@property, @counter-style, @font-face, @page and the rest: not for a package)
        selectors = [s for s in (_scope_selector(s, scope) for s in _split(head, ",")) if s]
        body = _declarations(inner, names)
        if selectors and body:
            out.append(f"{','.join(selectors)}{{{body}}}")
    return "".join(out)


def scope_css(css: str, addon_id: str) -> str:
    """The style sheet of a package as it goes to the browser: scoped to the pages of the package, without what must not be in it (see the head of this module)."""
    text = _strip_comments(css)
    prefix = re.sub(r"[^A-Za-z0-9_-]", "-", addon_id)
    names = {m: f"{prefix}-{m}" for m in re.findall(r"@(?:-webkit-)?keyframes\s+([A-Za-z_][\w-]*)", text)}
    return _rules(text, root(addon_id), names) + "\n"
