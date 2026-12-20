"""``custom.css`` and ``custom.js`` of a package: styles and code for the package's OWN pages (docs/plugins.md, "Own styles and code of a page").

A package names the two files in its ``files`` like any other file (checksum, size - they are part of what the person approves) and the pages of that package
load them, and only them: never another page, never before the package is approved. The app hands the files out itself (``pagemods_web``).

The style sheet is not trusted. It is read the way a browser reads it (a tokenizer after the CSS syntax rules: strings, ``url()`` tokens, functions, blocks) and
WRITTEN OUT AGAIN from the tokens that passed - nothing is copied as it came. In what comes out

* every rule applies below the page of the package only (``main[data-int="<id>"]``; ``html`` / ``body`` / ``:root`` mean that page root, never a sibling of it),
* there is no ``@import``, no address except ``data:`` (an image inside the file) and no function that could load one (``image-set()``, ``src()``, ``image()``,
  ``cross-fade()``, ``element()``, ``paint()``, ``attr()``), ``position`` is only ``static`` / ``relative`` / ``absolute``, a ``z-index`` is at most 10 (it is set to 10),
  nothing runs (``expression()``, ``behavior``, ``-moz-binding``), there are no escapes (a backslash outside a string) and no ``var()`` in ``position`` /
  ``z-index`` and no ``all`` - a declaration like that is left out, the rest of the rule stays,
* a piece that is not closed in itself (a lone bracket, a string over a line break, a ``url(`` with a bracket in it - the places where a browser and a simple
  cutter read different things) is left out,
* a rule inside a rule (CSS nesting) is left out, so are ``@property``, ``@counter-style`` and ``@font-face`` (they would change the whole page, not only this one);
  the names of ``@keyframes`` get ``pkg--<id>--`` in front (the page has animations of its own with names of their own).

The script is handed out as it is (the person approved exactly these bytes, the CSP allows scripts of this address only) - see the notes in the docs.
"""

from __future__ import annotations

import re

NAMES = ("custom.css", "custom.js")
REVISION = (
    5  # the cleaning rules: part of the address of the style sheet, so a better cleaner is fetched at once (the answer is kept for a year)
)
MAX_Z = 10
_POSITIONS = ("static", "relative", "absolute")
_Z = re.compile(r"^[ \t\n\r\f]*(-?[0-9]+)[ \t\n\r\f]*(!important)?[ \t\n\r\f]*$", re.I | re.A)
_PROP = re.compile(r"-{0,2}[A-Za-z_][\w-]*")
_WORD = re.compile(r"[A-Za-z0-9_\-\u0080-\U0010ffff]+")
_KEYFRAMES = ("keyframes", "-webkit-keyframes")
_WRAPPERS = ("media", "supports", "container", "layer")
_FRAME = re.compile(r"[A-Za-z0-9%.,\t\n\r\f -]+")
_BAD_PROPS = (
    "behavior",
    "-moz-binding",
    "all",
)  # ``all`` resets position and z-index with a value from var(): the limits below would not see it
_BAD_TEXT = re.compile(r"javascript[ \t\n\r\f]*:|-moz-binding|behavior[ \t\n\r\f]*:", re.I | re.A)
# functions that take an address (as a string, or through var()) or run something: not in a package's style sheet
_BAD_FUNCS = frozenset(
    {
        "expression", "image-set", "-webkit-image-set", "src", "image", "cross-fade", "-webkit-cross-fade", "element", "-moz-element", "paint", "attr",
        "-moz-image-rect", "image-rect",
    }
)  # fmt: skip
_CLOSE = {"(": ")", "[": "]", "{": "}"}
_WS = " \t\n\r\f"  # the white space of CSS - nothing else: Python's strip() / \s / lower() know more (U+00A0 ...), CSS reads those as parts of a name
_LOWER = {c: c + 32 for c in range(65, 91)}


def _low(text: str) -> str:
    """Lower case as CSS means it: A-Z only."""
    return text.translate(_LOWER)


_CONTROL = frozenset({*range(0, 9), 0x0B, *range(0x0E, 0x20), 0x7F})


def root(addon_id: str) -> str:
    """The selector of the page root of a package (``<main data-int="...">``)."""
    return f'main[data-int="{addon_id}"]'


# --- the tokenizer ------------------------------------------------------------------------------------------------------------------------------------
# A token is ``(kind, text, extra)``. Kinds: ``ws`` (one space - comments are one too), ``word`` (letters, digits, ``-``, ``_``, non-ASCII), ``func`` (a word
# directly followed by ``(``; text is the word, ``extra`` its lower case), ``string``, ``url`` (an unquoted ``url(...)``; ``extra`` is the address), ``at`` (``@`` and a
# word; ``extra`` the lower case name), ``open`` / ``close`` (( ) [ ] { }), ``semi``, ``colon``, ``comma``, ``delim`` (any other single character), ``bad`` (a string
# that a browser ends at a line break, a ``url(`` that is no url token, an unterminated string, a control character) and ``esc`` (a backslash outside a string).


def _tokenize(css: str) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    i, n = 0, len(css)
    while i < n:
        ch = css[i]
        if ch in _WS:
            while i < n and css[i] in _WS:
                i += 1
            out.append(("ws", " ", ""))
        elif css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
            out.append(("ws", " ", ""))
        elif ch in "\"'":
            j, ok = i + 1, False
            while j < n:
                c = css[j]
                if c == ch:
                    ok = True
                    break
                if c in "\n\r\f":
                    break  # a string ends in front of a line break: the browser sees a bad string, then goes on
                j += 2 if c == "\\" else 1
            if ok:
                out.append(("string", css[i : j + 1], ""))
                i = j + 1
            else:
                out.append(("bad", css[i:j], ""))
                i = j
        elif css.startswith("<!--", i) or css.startswith(
            "-->", i
        ):  # CDO / CDC: tokens of their own that eat the start of a name; not in a package's sheet
            out.append(("bad", css[i : i + (4 if ch == "<" else 3)], ""))
            i += 4 if ch == "<" else 3
        elif (
            ch == "\\"
        ):  # an escape takes the next character with it (``\(`` is no bracket); a backslash in front of a line break is no escape at all
            nxt = css[i + 1] if i + 1 < n else ""
            out.append(("esc", ch + nxt, "") if nxt and nxt not in "\n\r\f" else ("bad", ch, ""))
            i += 2 if nxt and nxt not in "\n\r\f" else 1
        elif ch in "([{":
            out.append(("open", ch, ""))
            i += 1
        elif ch in ")]}":
            out.append(("close", ch, ""))
            i += 1
        elif ch == ";":
            out.append(("semi", ch, ""))
            i += 1
        elif ch == ":":
            out.append(("colon", ch, ""))
            i += 1
        elif ch == ",":
            out.append(("comma", ch, ""))
            i += 1
        elif ord(ch) in _CONTROL:
            out.append(("bad", ch, ""))
            i += 1
        elif ch == "@" and (m := _WORD.match(css, i + 1)):
            out.append(("at", css[i : m.end()], _low(m.group(0))))
            i = m.end()
        else:
            m = _WORD.match(css, i)
            if not m:
                out.append(("delim", ch, ""))
                i += 1
                continue
            word, i = m.group(0), m.end()
            if i < n and css[i] == "(":
                if _low(word) == "url":
                    j = i + 1
                    while j < n and css[j] in _WS:
                        j += 1
                    if j < n and css[j] in "\"'":  # url("...") is a function that holds a string
                        out.append(("func", word, "url"))
                        i += 1
                        continue
                    k = j
                    while k < n and css[k] not in ")" and css[k] not in _WS and css[k] not in "\"'(\\" and ord(css[k]) not in _CONTROL:
                        k += 1
                    end = k
                    while end < n and css[end] in _WS:
                        end += 1
                    if end < n and css[end] == ")":
                        out.append(("url", f"url({css[j:k]})", css[j:k]))
                        i = end + 1
                    else:  # a bad url: the browser reads on to the first ")" (an escape skips one character)
                        e = j
                        while e < n and css[e] != ")":
                            e += 2 if css[e] == "\\" else 1
                        out.append(("bad", css[i - 3 : min(n, e + 1)], ""))
                        i = min(n, e + 1)
                else:
                    out.append(("func", word, _low(word)))
                    i += 1
            else:
                out.append(("word", word, ""))
    return out


def _text(tokens: list[tuple[str, str, str]]) -> str:
    return "".join(t[1] if t[0] != "func" else t[1] + "(" for t in tokens).strip(_WS)


def _blocks(tokens: list[tuple[str, str, str]]) -> list[int]:
    """The way a browser pairs the brackets: a block ends at the closer of its own kind, any other closer inside is just a token, a block that never closes runs to the
    end. For every opening token (a bracket or a function) the index of its closer (``len(tokens)`` when it has none), else -1."""
    pairs = [-1] * len(tokens)
    stack: list[int] = []
    for i, (kind, text, _) in enumerate(tokens):
        if kind in ("open", "func"):
            stack.append(i)
        elif kind == "close" and stack:
            opener = "(" if tokens[stack[-1]][0] == "func" else tokens[stack[-1]][1]
            if _CLOSE[opener] == text:
                pairs[stack.pop()] = i
    for i in stack:
        pairs[i] = len(tokens)
    return pairs


def _nests(tokens: list[tuple[str, str, str]]) -> bool:
    """Do all brackets close, each by its own closer, and is there no stray closer? (what the cleaner needs of every piece it writes out)"""
    stack: list[str] = []
    for kind, text, _ in tokens:
        if kind in ("open", "func"):
            stack.append(")" if kind == "func" else _CLOSE[text])
        elif kind == "close" and (not stack or stack.pop() != text):
            return False
    return not stack


def _split(tokens: list[tuple[str, str, str]], kind: str) -> list[list[tuple[str, str, str]]]:
    """The tokens cut at every ``kind`` (``comma`` / ``semi``) that stands outside of any bracket."""
    parts, cur, depth = [], [], 0
    for tok in tokens:
        if tok[0] in ("open", "func"):
            depth += 1
        elif tok[0] == "close":
            depth -= 1
        if tok[0] == kind and depth == 0:
            parts.append(cur)
            cur = []
        else:
            cur.append(tok)
    parts.append(cur)
    return parts


def _closed(tokens: list[tuple[str, str, str]], blocks: bool = False) -> bool:
    """Is this piece one piece for a browser too? Nested brackets that close, no bad token, no escape, no ``;``; no ``{}`` block unless ``blocks``."""
    if any(t[0] in ("bad", "esc") or (t[0] == "semi") or (t[0] == "open" and t[1] == "{" and not blocks) for t in tokens):
        return False
    return _nests(tokens)


def _address_ok(address: str, quoted: bool) -> bool:
    return _low(address).startswith("data:") and "\\" not in address if quoted else _low(address).startswith("data:")


def _address_tokens_ok(tokens: list[tuple[str, str, str]]) -> bool:
    """Every address in these tokens is a ``data:`` one, and nothing that loads or runs something else is in them."""
    i, n = 0, len(tokens)
    while i < n:
        kind, _, extra = tokens[i]
        if kind == "url":
            if not _address_ok(extra, False):
                return False
        elif kind == "func":
            if extra in _BAD_FUNCS or re.sub(r"^-[a-z]+-", "", extra) in _BAD_FUNCS:
                return False
            if extra == "url":  # url("data:...") - one string and the closing bracket, nothing else (no modifiers)
                j = i + 1
                while j < n and tokens[j][0] == "ws":
                    j += 1
                if j >= n or tokens[j][0] != "string" or not _address_ok(tokens[j][1][1:-1], True):
                    return False
                j += 1
                while j < n and tokens[j][0] == "ws":
                    j += 1
                if j >= n or tokens[j][0] != "close" or tokens[j][1] != ")":
                    return False
        i += 1
    return True


# --- values, declarations, selectors, rules -------------------------------------------------------------------------------------------------------------


def _clean_value(prop: str, value: list[tuple[str, str, str]]) -> str | None:
    """The value written out again, or None when this declaration must go."""
    low = _low(prop.strip(_WS))
    if low in _BAD_PROPS or not _closed(value) or not _address_tokens_ok(value):
        return None
    text = _text(value)
    if _BAD_TEXT.search(text):
        return None
    if low == "position":
        word = _low(text).replace("!important", "").strip(_WS)
        return text if word in _POSITIONS else None
    if low == "z-index":
        match = _Z.match(text)
        if not match:
            return None
        digits = match.group(1).lstrip("-").lstrip("0")
        return f"{MAX_Z if len(digits) > 3 else min(int(match.group(1)), MAX_Z)}{' !important' if match.group(2) else ''}"
    return text


def _declarations(body: list[tuple[str, str, str]], names: dict[str, str] | None = None) -> str:
    out = []
    for item in _split(body, "semi"):
        if not item or any(t[0] == "open" and t[1] == "{" for t in item):  # a rule inside a rule
            continue
        colon = next((k for k, t in enumerate(item) if t[0] == "colon"), -1)
        if colon < 0:
            continue
        head = [t for t in item[:colon] if t[0] != "ws"]
        if len(head) != 1 or head[0][0] != "word" or not _PROP.fullmatch(head[0][1]):
            continue
        prop, value = head[0][1], item[colon + 1 :]
        if names and _low(prop) in ("animation", "animation-name", "-webkit-animation", "-webkit-animation-name"):
            value = [
                ("word", names.get(t[1], t[1]), "") if t[0] == "word" else t for t in value
            ]  # a name of a keyframes block of this sheet
        cleaned = _clean_value(prop, value)
        if cleaned:
            out.append(f"{prop}:{cleaned}")
    return ";".join(out)


def _scope_selector(sel: list[tuple[str, str, str]], scope: str) -> str | None:
    while sel and sel[0][0] == "ws":
        sel = sel[1:]
    while sel and sel[-1][0] == "ws":
        sel = sel[:-1]
    if not sel or not _closed(sel) or any(t[0] == "url" or (t[0] == "func" and t[2] == "url") for t in sel):
        return None
    first = sel[0]
    if first[0] in ("at", "comma") or (first[0] == "delim" and first[1] in ">+~"):
        return None
    k = 0
    if first[0] == "word" and _low(first[1]) in ("html", "body"):
        k = 1
    elif first[0] == "colon" and len(sel) > 1 and sel[1][0] == "word" and _low(sel[1][1]) == "root":
        k = 2
    if not k:
        return f"{scope} {_text(sel)}"
    rest = sel[k:]
    if not rest:
        return scope
    if not (
        rest[0][0] == "ws"
        or rest[0][0] == "colon"
        or (rest[0][0] == "open" and rest[0][1] == "[")
        or (rest[0][0] == "delim" and rest[0][1] in ".>#")
    ):
        return None  # ``html|x``, ``body-x(``... : not the page root
    # the combinator that follows the root compound (outside of brackets): ``+`` and ``~`` would reach the siblings of the page, never allowed
    depth = 0
    for t in rest:
        if t[0] in ("open", "func"):
            depth += 1
        elif t[0] == "close":
            depth -= 1
        elif depth == 0 and t[0] == "delim" and t[1] in "+~":
            return None
    return f"{scope}{_text(rest) if rest[0][0] != 'ws' else ' ' + _text(rest)}"


def _components(tokens: list[tuple[str, str, str]], pairs: list[int], i: int, stop: str) -> int:
    """Index of the first token from ``i`` on that is a ``{`` or (for ``stop`` = ``"{;"``) a ``;`` outside of any bracket; the end when there is none."""
    n = len(tokens)
    while i < n:
        kind, text, _ = tokens[i]
        if kind == "open" and text == "{" and "{" in stop:
            return i
        if kind == "semi" and ";" in stop:
            return i
        i = pairs[i] + 1 if kind in ("open", "func") else i + 1
    return n


def _rules(tokens: list[tuple[str, str, str]], scope: str, names: dict[str, str], depth: int = 0) -> str:
    pairs = _blocks(tokens)
    out: list[str] = []
    i, n = 0, len(tokens)
    while i < n:
        while i < n and tokens[i][0] in ("ws", "semi"):
            i += 1
        if i >= n:
            break
        at = tokens[i][0] == "at"
        end = _components(tokens, pairs, i, "{;")
        if end >= n:
            break
        if tokens[end][0] == "semi":  # @import, @charset, @namespace, @layer a; ... : gone (and a stray statement)
            i = end + 1
            continue
        close = pairs[end]
        head, inner = tokens[i:end], tokens[end + 1 : close]
        i = close + 1
        if at:
            name = head[0][2]
            if (
                name in _KEYFRAMES
            ):  # from / to / percentages; only the declarations are cleaned, the name gets the id of the package in front
                words = [t for t in head[1:] if t[0] != "ws"]
                if len(words) != 1 or words[0][0] != "word" or not _PROP.fullmatch(words[0][1]) or not _closed(inner, blocks=True):
                    continue
                frames = []
                sub = _blocks(inner)
                j = 0
                while j < len(inner):
                    while j < len(inner) and inner[j][0] == "ws":
                        j += 1
                    stop = _components(inner, sub, j, "{")
                    if stop >= len(inner):
                        break
                    frame_head = _text(inner[j:stop])
                    block = _declarations(inner[stop + 1 : sub[stop]])
                    j = sub[stop] + 1
                    if block and _FRAME.fullmatch(frame_head):
                        frames.append(f"{frame_head}{{{block}}}")
                label = words[0][1]
                out.append(f"@{name} {names.get(label, label)}{{{''.join(frames)}}}")
            elif (
                name in _WRAPPERS
                and depth < 3
                and _closed(head)
                and not any(t[0] == "url" or (t[0] == "func" and t[2] == "url") for t in head)
            ):
                body = _rules(inner, scope, names, depth + 1)
                if body:
                    out.append(f"{_text(head)}{{{body}}}")
            continue  # (@property, @counter-style, @font-face, @page and the rest: not for a package)
        selectors = [s for s in (_scope_selector(part, scope) for part in _split(head, "comma")) if s]
        body = _declarations(inner, names)
        if selectors and body:
            out.append(f"{','.join(selectors)}{{{body}}}")
    return "".join(out)


def scope_css(css: str, addon_id: str) -> str:
    """The style sheet of a package as it goes to the browser: scoped to the pages of the package, without what must not be in it (see the head of this module)."""
    tokens = _tokenize(css)
    prefix = re.sub(r"[^A-Za-z0-9_-]", "-", addon_id)
    names: dict[str, str] = {}
    for k, tok in enumerate(tokens):
        if tok[0] == "at" and tok[2] in _KEYFRAMES:
            nxt = next((t for t in tokens[k + 1 :] if t[0] != "ws"), None)
            if nxt and nxt[0] == "word" and _PROP.fullmatch(nxt[1]):
                names[nxt[1]] = (
                    f"pkg--{prefix}--{nxt[1]}"  # a name the app never uses (it has no double hyphen): no package can replace an animation of the app
                )
    return _rules(tokens, root(addon_id), names) + "\n"
