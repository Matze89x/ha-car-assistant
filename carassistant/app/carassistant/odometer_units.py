"""Kilometres or miles? The app shows ONE distance unit (Settings -> Region) and that setting decides: a number on a photo is read in that unit and taken
as it stands. The only exception: the photo clearly shows the OTHER unit with that very number ("km" in an app set to miles, "mi" / "mls" / "miles" in
one set to km - right, left, above or below it). Then it is converted. Nothing is guessed from a speedometer, its dial or the last reading; "km/h" and
"mph" are speeds, never the unit of a number. A wrong conversion changes the figure, so it takes solid evidence: two readings that see that unit beside
the number, and hardly any that sees the app's own.

The units are words in Tesseract's table of a reading (its text AND where it stands). All boxes here are ``(left, top, right, bottom)`` in the pixels of
the photo."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageFilter, ImageOps

from .odometer_rows import components, otsu

MILE = 1.609344  # km
FLAT = 60  # grey levels: a strip whose darkest and lightest spot (a little blurred) differ by less holds no print, only the noise of the camera
CONFIDENT = 30  # one of the readings that see the OTHER unit beside a number has to be at least this sure of the word ...
MIN_SIGHTINGS = 2  # ... and so many readings have to see it there
# The readings of the neighbourhood of a number: (Tesseract's page layout, ((how it is prepared, the height the digits are scaled to), ...)).
CHECK = (11, (("gray", 40), ("gray", 96), ("local", 96)))
AGAIN = (11, (("gray", 40), ("gray", 80), ("local", 56)))  # read when exactly one reading so far saw the other unit
# What stands right of the number, below and above it, each strip on its own, cut down to the small print in it and scaled so that its letters are so
# many pixels high: a small unit beside large digits is misread or overlooked with them ("in", "kn"), and in a wide, mostly empty strip as well. These
# parts are read line by line (a picture of their own).
SIDE = (6, tuple((where, high) for where in ("right", "below", "above") for high in (24, 36)))
SIDE_AGAIN = (6, tuple((where, high) for where in ("right", "below", "above") for high in (30, 44)))  # with AGAIN
# Where a strip lies, in heights of the number: (left, top, right, bottom), each from an edge of its box (0: left / top, 1: right / bottom).
_STRIPS = {
    "right": ((1, 0.05), (0, -0.3), (1, 2.6), (1, 0.3)),
    "below": ((0, 0.0), (1, 0.02), (1, 0.0), (1, 1.0)),
    "above": ((0, 0.0), (0, -1.4), (1, 0.0), (0, -0.02)),
}

_EDGES = " .,:;|'\"`()[]{}<>_-=~*+©®°!?&@\\/«»‘’“”„…"
# "km" (also as it is often misread: "kn", "krn"), "mi" ...; alone or glued to its number: "86020km"
_UNIT = re.compile(r"(?:(\d[\d.,']*)\s?)?(km|krn|kn|mi|mls|miles)", re.I)
_SPEED = re.compile(r"mph|km/|kmh|km/h|/h$|^k?m\\", re.I)
_NAME = re.compile(r"^(odo|total)", re.I)  # a label of the odometer
_WORD = re.compile(r"[^\W\d_]{3,}")  # a word: "service", "range", "trip" - what a distance below or above the odometer is labelled with
SURE_WORD = 50  # a word is taken as a label from this confidence on (specks are read as letters, too)
_THOUSANDS = re.compile(r"\d{1,3}(?:[.,' ]\d{3})+")
_TENTHS = re.compile(r"(\d{4,6})[.,]\d")


def convert(value: int, unit: str, to: str) -> int:
    """A distance read in ``unit`` ("km" / "mi") as a whole number in ``to``."""
    if unit == to:
        return value
    return round(value * MILE) if unit == "mi" else round(value / MILE)


def other(unit: str) -> str:
    return "mi" if unit == "km" else "km"


@dataclass(frozen=True)
class Word:
    text: str
    confidence: float
    box: tuple[float, float, float, float]
    line: tuple  # (which line of the reading it stands in)


def words(table: str) -> list[Word]:
    """The words of Tesseract's table (TSV)."""
    found = []
    for row in table.splitlines():
        part = row.split("\t")
        if len(part) < 12 or part[0] != "5" or not part[11].strip():
            continue
        left, top, width, height = (int(v) for v in part[6:10])
        found.append(Word(part[11].strip(), float(part[10]), (left, top, left + width, top + height), tuple(part[1:5])))
    return found


def text_of(found: list[Word]) -> str:
    """The words as plain text, line by line (what the reading gives without the table)."""
    lines: dict[tuple, list[str]] = {}
    for word in found:
        lines.setdefault(word.line, []).append(word.text)
    return "\n".join(" ".join(line) for line in lines.values())


@dataclass(frozen=True)
class Figure:
    """A number (or what has digits) standing somewhere. ``value``: None for what can be no odometer (a trip counter, a clock)."""

    value: int | None
    box: tuple[float, float, float, float]


@dataclass(frozen=True)
class Mark:
    """A unit (or the label "ODO") seen somewhere by one reading. ``owner``: the figure of the same reading it belongs to."""

    unit: str  # "km", "mi", "speed" (km/h, mph), "name" (ODO, total), "other" (the line of this unit says something else: "service miles 150")
    box: tuple[float, float, float, float]
    confidence: float
    view: str
    owner: Figure | None = None


def _value(text: str) -> int | None:
    bare = text.strip(_EDGES)
    if _THOUSANDS.fullmatch(bare):
        bare = re.sub(r"\D", "", bare)
    elif match := _TENTHS.fullmatch(bare):
        bare = match.group(1)
    return int(bare) if bare.isdigit() and 3 <= len(bare) <= 7 else None


def _union(a: tuple, b: tuple) -> tuple:
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def _gap(a: tuple, b: tuple) -> float:
    """The room between two boxes, side by side (0 when they overlap)."""
    return max(0.0, b[0] - a[2], a[0] - b[2])


def beside(unit: tuple, box: tuple) -> float | None:
    """Does a unit with the box ``unit`` stand beside the number in ``box`` - right, left, above or below? How near (smaller is nearer, the same line
    before another one), else None."""
    tall = box[3] - box[1]
    if tall <= 0 or unit[3] - unit[1] > 1.5 * tall:
        return None
    x, y = (unit[0] + unit[2]) / 2, (unit[1] + unit[3]) / 2
    if box[1] - 0.3 * tall <= y <= box[3] + 0.3 * tall:
        gap = _gap(unit, box)
        return gap / tall + (0.2 if x < box[0] else 0) if gap <= 1.5 * tall else None
    if not box[0] - 0.6 * tall <= x <= box[2] + 0.6 * tall:
        return None
    if y < box[1]:
        return 2 + (box[1] - y) / tall if box[1] - y <= 2.6 * tall else None
    return 2 + (y - box[3]) / tall if y - box[3] <= 1.7 * tall else None


def _owns(figure: Figure, unit: tuple) -> bool:
    """Is the unit taken by this figure of its own line? A number before its unit is ("24.5 km"); one behind it only when it can be an odometer."""
    how = beside(unit, figure.box)
    return how is not None and how < 2 and (figure.box[0] < unit[0] or figure.value is not None)


def marks(found: list[Word], view: str, place: Callable[[tuple], tuple] = lambda box: box) -> tuple[list[Mark], list[Figure]]:
    """The units and labels of one reading, each with the figure it belongs to, and the figures. ``place`` turns a box of the reading into one of the
    photo."""
    lines: dict[tuple, list[Word]] = {}
    for word in found:
        lines.setdefault(word.line, []).append(word)
    figures: list[Figure] = []
    units: list[tuple[str, tuple, float, Figure | None]] = []
    for line in lines.values():
        line.sort(key=lambda w: w.box[0])
        numbers: list[tuple[str, tuple]] = []  # the numbers of this line, a thousands split joined
        before, labelled = len(units), False  # labelled: the line has a word of its own, or a figure behind its unit
        for index, word in enumerate(line):
            bare = word.text.strip(_EDGES)
            after = line[index + 1].text.strip(".,'") if index + 1 < len(line) else ""
            if _NAME.match(bare):
                units.append(("name", word.box, word.confidence, None))
                continue
            if _SPEED.search(word.text.strip(" .,:;()[]")):
                units.append(("speed", word.box, word.confidence, None))
                continue
            match = _UNIT.fullmatch(bare)
            if match and (after.startswith("/") or after.lower() == "h"):
                units.append(("speed", word.box, word.confidence, None))
                continue
            if match:
                glued = None
                if match.group(1):
                    glued = Figure(_value(match.group(1)), place(word.box))
                    figures.append(glued)
                units.append(("km" if match.group(2)[0] in "kK" else "mi", word.box, word.confidence, glued))
            elif sum(c.isdigit() for c in bare) >= 2:  # (a single figure is mostly a speck or a tick mark)
                labelled = labelled or any(unit in ("km", "mi") for unit, *_ in units[before:])
                previous = numbers[-1] if numbers else None
                tall = word.box[3] - word.box[1]
                split = previous and len(bare) == 3 and bare.isdigit() and previous[0].replace(" ", "").isdigit()
                if split and len(previous[0].split()[-1]) <= 3 and _gap(previous[1], word.box) <= tall:
                    numbers[-1] = (f"{previous[0]} {bare}", _union(previous[1], word.box))
                else:
                    numbers.append((bare, word.box))
            elif _WORD.fullmatch(bare) and word.confidence >= SURE_WORD:
                labelled = True
        figures.extend(Figure(_value(text), place(box)) for text, box in numbers)
        if labelled:
            units.extend([("other", box, confidence, None) for unit, box, confidence, _o in units[before:] if unit in ("km", "mi")])
    out = []
    for unit, box, confidence, owner in units:
        box = place(box)
        if unit in ("km", "mi") and owner is None:  # it belongs to the nearest figure, one of its own line first
            near = [(how, n, f) for n, f in enumerate(figures) if (how := beside(box, f.box)) is not None]
            owner = min(near)[2] if near else None
        out.append(Mark(unit, box, confidence, view, owner))
    return out, figures


def same_place(a: tuple, b: tuple) -> bool:
    """Is it the same place: does one box cover half of the smaller one?"""
    wide, high = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return wide > 0 and high > 0 and wide * high > 0.5 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))


@dataclass
class Seen:
    """What the readings of one photo saw of units."""

    marks: list[Mark] = field(default_factory=list)
    where: dict[int, tuple] = field(default_factory=dict)  # a number read on a whole view -> where it stands
    beside_value: dict[int, set] = field(default_factory=dict)  # a number -> {(unit, view, confident)}

    def page(self, found: list[Word], view: str, place: Callable[[tuple], tuple]) -> list[int]:
        """A reading of a whole view. Returns the numbers it saw with a unit of their own beside them."""
        got, figures = marks(found, view, place)
        self.marks.extend(got)
        for figure in figures:
            if figure.value is not None:
                self.where.setdefault(figure.value, figure.box)
        with_unit = []
        for mark in got:
            if mark.unit in ("km", "mi") and mark.owner is not None and mark.owner.value is not None and not _covered(mark, got, "speed"):
                if (beside(mark.box, mark.owner.box) or 0) >= 2 and _covered(mark, got, "other"):
                    continue  # "service miles" under the number: that line is about something else
                value = mark.owner.value
                self.beside_value.setdefault(value, set()).add((mark.unit, view, mark.confidence >= CONFIDENT))
                with_unit.append(value)
        return with_unit

    def near(self, box: tuple) -> bool:
        """Is a unit or the label of the odometer beside this place?"""
        units = (m for m in self.marks if m.unit in ("km", "mi", "name"))
        return any(beside(m.box, box) is not None or (m.unit == "name" and _below(m.box, box)) for m in units)

    def at(self, box: tuple, others: list = ()) -> set:
        """{(unit, view, confident)} of the units that stand beside a place and belong to no other: a unit on the line of another figure of its
        reading ("24.5 km") or of one of the ``others`` places is not the unit of a number above or below it."""
        found = set()
        for mark in self.marks:
            if mark.unit not in ("km", "mi") or (how := beside(mark.box, box)) is None:
                continue
            if mark.owner is not None and not same_place(mark.owner.box, box) and _owns(mark.owner, mark.box):
                continue
            if how >= 2 and any(not same_place(o, box) and (there := beside(mark.box, o)) is not None and there < 2 for o in others):
                continue
            if how >= 2 and _covered(mark, self.marks, "other"):
                continue
            if not _covered(mark, self.marks, "speed"):
                found.add((mark.unit, mark.view, mark.confidence >= CONFIDENT))
        return found


def _covered(mark: Mark, among: list[Mark], kind: str) -> bool:
    """Does a word of this kind ("speed": km/h, mph; "other": a labelled line) stand in the very place of this unit? Near it is not enough: a dash line
    "--- km/h" under the odometer must not take its "km" away."""
    x, y = (mark.box[0] + mark.box[2]) / 2, (mark.box[1] + mark.box[3]) / 2
    room = 0.25 * (mark.box[3] - mark.box[1])
    return any(o.unit == kind and o.box[0] - room <= x <= o.box[2] + room and o.box[1] - room <= y <= o.box[3] + room for o in among)


def _below(name: tuple, box: tuple) -> bool:
    """A label like "ODO" may stand a little further off: above and to the left of its number."""
    tall = box[3] - box[1]
    return box[0] - 3 * tall <= name[2] <= box[2] and 0 <= box[1] - name[1] <= 2.5 * tall


def counts(seen: set, unit: str) -> tuple[int, int]:
    """(how many readings saw the other unit, how many saw ``unit``, the app's own)."""
    them = {view for found, view, _confident in seen if found != unit}
    return len(them), len({view for found, view, _confident in seen if found == unit})


def foreign(seen: set, unit: str) -> str | None:
    """The other unit, when the readings show it clearly; None: the number is taken as it stands, in the app's unit."""
    them, us = counts(seen, unit)
    clear = any(found != unit and confident for found, _view, confident in seen)
    return other(unit) if clear and them >= MIN_SIGHTINGS and them > 2 * us else None


def doubt(seen: set, unit: str) -> bool:
    """A reading saw the other unit and none the app's own, but it is not clear yet: worth another look."""
    them, us = counts(seen, unit)
    return them > 0 and us == 0 and foreign(seen, unit) is None


# ------------------------------------------------------------------ a closer look at the neighbourhood of a number


def _light_ink(grey: Image.Image, box: tuple) -> bool:
    """Are the digits in ``box`` light on a dark ground? The ground is what lies around the box: bold digits can fill more than half of the box itself."""
    # (a box that was turned back may reach past an edge of the photo)
    x0, y0 = (min(max(0, int(v)), side - 1) for v, side in zip(box[:2], grey.size, strict=True))
    x1, y1 = (min(max(low + 1, int(v)), side) for v, low, side in zip(box[2:], (x0, y0), grey.size, strict=True))
    room = max(2, (y1 - y0) // 6)
    inner = grey.crop((x0, y0, x1, y1))
    outer = grey.crop((max(0, x0 - room), max(0, y0 - room), min(grey.width, x1 + room), min(grey.height, y1 + room)))
    ring = [a - b for a, b in zip(outer.histogram(), inner.histogram(), strict=True)]
    if sum(ring) <= 0:  # the box is the whole picture: the ground is what there is more of
        ring = inner.histogram()
    return 2 * sum(ring[: otsu(inner) + 1]) > sum(ring)


def _small_print(piece: Image.Image, tall: float) -> tuple[tuple, int] | None:
    """A strip beside a number (dark on light, as photographed) -> (the box around what could be small print in it, the height of its letters). None
    when it holds nothing of that size."""
    low, high = piece.filter(ImageFilter.GaussianBlur(1)).getextrema()
    if high - low < FLAT:  # an empty strip: its noise, stretched to black and white, would drown what the other strips show
        return None
    piece = ImageOps.autocontrast(piece, cutoff=1)
    threshold = otsu(piece)
    ink = piece.point(lambda v: 255 if v <= threshold else 0)
    shapes = [c for c in components(ink) if c[4] >= 6 and c[2] - c[0] <= 1.6 * tall and 0.12 * tall <= c[3] - c[1] <= 1.3 * tall]
    letters = [c for c in shapes if c[3] - c[1] <= 0.8 * tall]
    if not letters:
        return None
    # with what else stands on the lines of the small print: "0.0 km" says whose "km" it is, only with its figures
    line = [c for c in shapes if any(_one_line(c, small) for small in letters)]
    room = max(2, int(0.12 * tall))
    box = (
        max(0, min(c[0] for c in line) - room),
        max(0, min(c[1] for c in line) - room),
        min(piece.width, max(c[2] for c in line) + room),
        min(piece.height, max(c[3] for c in line) + room),
    )
    heights = sorted(c[3] - c[1] for c in letters)
    return box, heights[int(len(heights) * 0.7)]


def _one_line(a: list, b: list) -> bool:
    """Do two blobs stand on one line: is the middle of one within the height of the other?"""
    return a[1] < (b[1] + b[3]) / 2 < a[3] or b[1] < (a[1] + a[3]) / 2 < b[3]


def _view(piece: Image.Image, how: str, digits: int) -> Image.Image:
    """``gray`` / ``soft`` (blurred, so that dots run together) / ``local`` (black and white against the neighbourhood: faint displays)."""
    if how == "local":
        dark = ImageOps.invert(piece)
        diff = ImageChops.subtract(dark, dark.filter(ImageFilter.BoxBlur(max(2, digits // 3))))
        return diff.point(lambda v: 0 if v > 30 else 255)
    if how == "soft":
        return piece.filter(ImageFilter.GaussianBlur(digits / 50))
    return piece


def sheet(grey: Image.Image, box: tuple, ways: tuple) -> tuple[Image.Image, list[tuple]]:
    """The neighbourhood of the number in ``box``, prepared in several ``ways``, below each other on one picture for one run. Returns it and, per part,
    (the name of the way, top, bottom, left, scale, x, y of its cut in the photo). (One picture per number: Tesseract sets one black-and-white limit
    for a whole picture, so the surroundings of other numbers would change what it reads.)"""
    strips = ways[0][0] in _STRIPS
    gap = 32 if strips else 60
    tall = max(8.0, box[3] - box[1])
    # the recognition reads dark on light: decided by the number itself, what surrounds the display does not matter
    light = _light_ink(grey, box)

    def cut_out(x0: float, y0: float, x1: float, y1: float, stretch: bool = True) -> tuple[Image.Image, int, int] | None:
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(grey.width, int(x1) + 1), min(grey.height, int(y1) + 1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            return None  # (the photo ends there)
        piece = grey.crop((x0, y0, x1, y1))
        if stretch:
            piece = ImageOps.autocontrast(piece, cutoff=1)
        return (ImageOps.invert(piece) if light else piece), x0, y0

    around = cut_out(box[0] - 2.6 * tall, box[1] - 2.8 * tall, box[2] + 2.6 * tall, box[3] + 2.0 * tall)
    parts = []
    for how, high in ways:
        if how in _STRIPS:  # ``high``: the height of its letters
            found = cut_out(*(box[2 * edge + axis % 2] + by * tall for axis, (edge, by) in enumerate(_STRIPS[how])), stretch=False)
            text = found and _small_print(found[0], tall)
            if not text:
                continue
            (left, above, right, below), letters = text
            piece, x0, y0 = found[0].crop((left, above, right, below)), found[1] + left, found[2] + above
            piece = ImageOps.autocontrast(piece, cutoff=2)
            scale = min(high / letters, 1400 / max(1, piece.width), 260 / max(1, piece.height))
        elif around is None:
            continue
        else:  # ``high``: the height of the digits
            piece, x0, y0 = around
            scale = min(high / tall, 1500 / max(1, piece.width))
        size = (max(8, round(piece.width * scale)), max(8, round(piece.height * scale)))
        parts.append((f"{how}{high}", _view(piece.resize(size, Image.BICUBIC), how, high), scale, x0, y0))
    out = Image.new("L", (max((p[1].width for p in parts), default=8) + 2 * gap, sum(p[1].height + gap for p in parts) + gap), 255)
    layout = []
    top = gap
    for name, part, scale, x0, y0 in parts:
        out.paste(part, (gap, top))
        layout.append((name, top, top + part.height, gap, scale, x0, y0))
        top += part.height + gap
    return out, layout


def read_sheet(table: str, layout: list[tuple]) -> list[Mark]:
    """The table of the run over such a sheet -> the units and labels it shows, where they stand on the photo. One way of preparing the picture is one
    reading, whichever number it was prepared for."""
    found = words(table)
    out: list[Mark] = []
    for name, top, bottom, left, scale, x0, y0 in layout:
        mine = [w for w in found if top - 30 <= (w.box[1] + w.box[3]) / 2 < bottom + 30]

        def place(box, scale=scale, left=left, top=top, x0=x0, y0=y0):
            return (x0 + (box[0] - left) / scale, y0 + (box[1] - top) / scale, x0 + (box[2] - left) / scale, y0 + (box[3] - top) / scale)

        out.extend(marks(mine, name, place)[0])
    return out
