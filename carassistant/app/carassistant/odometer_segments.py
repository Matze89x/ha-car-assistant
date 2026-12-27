"""Seven-segment digits, which Tesseract cannot read: every digit of a black-and-white row (ink white, digits ``odometer_rows.H`` high) is cut into its
seven zones, and the zones that hold ink say which digit it is."""

from __future__ import annotations

import re

from PIL import Image

from .odometer_rows import H, components, dilate

#       a b c d e f g
PATTERNS = {
    "1111110": "0",
    "0110000": "1",
    "1101101": "2",
    "1111001": "3",
    "0110011": "4",
    "1011011": "5",
    "1011111": "6",
    "1110000": "7",
    "1111111": "8",
    "1111011": "9",
    "0011111": "6",  # a 6 without its top bar
    "1110010": "7",  # a 7 with a hook
    "1110011": "9",  # a 9 without its bottom bar
}


def _shear(mask: Image.Image, slant: float) -> Image.Image:
    return mask.transform(mask.size, Image.AFFINE, (1, -slant, slant * mask.height / 2, 0, 1, 0), resample=Image.NEAREST)


def _slant(mask: Image.Image) -> float:
    """How far the digits lean (they are often italic): the shear at which the ink stands in the narrowest columns."""
    best = (0.0, 0.0)
    for slant in (-0.04, 0, 0.04, 0.08, 0.12, 0.16, 0.2):
        columns = _shear(mask, slant).resize((mask.width, 1), Image.BOX).tobytes()
        value = sum(c * c for c in columns)
        if value > best[0]:
            best = (value, slant)
    return best[1]


def _cover(cell: Image.Image, box: tuple, axis: int) -> float:
    """The share of the columns (axis 0) or rows (axis 1) of a zone that hold ink."""
    zone = cell.crop(box)
    if zone.width < 1 or zone.height < 1:
        return 0.0
    if axis == 0:
        line, need = zone.resize((zone.width, 1), Image.BOX).tobytes(), 255 * 0.12
    else:
        line, need = zone.resize((1, zone.height), Image.BOX).tobytes(), 255 * 0.18
    return sum(v > need for v in line) / len(line)


def digit(cell: Image.Image, height: int) -> tuple[str, float]:
    """One cell -> (digit or "?", how sure: -0.1 ... 0.5)."""
    width = cell.width
    if width < height * 0.32:  # so narrow it can only be a 1
        upper = _cover(cell, (0, int(height * 0.08), width, int(height * 0.42)), 1)
        lower = _cover(cell, (0, int(height * 0.58), width, int(height * 0.92)), 1)
        fill = sum(cell.resize((width, 1), Image.BOX).tobytes()) / (255 * width)
        if upper > 0.6 and lower > 0.6 and fill > 0.4:
            return "1", min(upper, lower) - 0.5
        return "?", 0.0

    def zone(a: float, b: float, c: float, d: float, axis: int) -> float:
        return _cover(cell, (int(a * width), int(b * height), max(int(a * width) + 1, round(c * width)), round(d * height)), axis)

    for top in (0.24, 0.64):  # a segment digit is hollow in both halves: a solid blob is no 8
        left = int(width * 0.4)
        hole = cell.crop((left, int(height * top), max(left + 1, round(width * 0.6)), int(height * (top + 0.12))))
        if sum(hole.resize((1, 1), Image.BOX).tobytes()) > 255 * 0.45:
            return "?", 0.0
    zones = [
        zone(0.3, 0, 0.7, 0.2, 0),
        zone(0.66, 0.14, 1, 0.38, 1),
        zone(0.66, 0.62, 1, 0.86, 1),
        zone(0.3, 0.8, 0.7, 1, 0),
        zone(0, 0.62, 0.34, 0.86, 1),
        zone(0, 0.14, 0.34, 0.38, 1),
        zone(0.3, 0.4, 0.7, 0.6, 0),
    ]
    bits = "".join("1" if x > 0.5 else "0" for x in zones)
    if bits in PATTERNS:
        return PATTERNS[bits], min(abs(x - 0.5) for x in zones)
    weakest = min(range(7), key=lambda i: abs(zones[i] - 0.5))  # one zone that is neither here nor there may be turned
    turned = bits[:weakest] + ("0" if bits[weakest] == "1" else "1") + bits[weakest + 1 :]
    if turned in PATTERNS and abs(zones[weakest] - 0.5) < 0.2:
        return PATTERNS[turned], -0.1
    return "?", 0.0


def read(mask: Image.Image, join: int = 1) -> tuple[str, float]:
    """A black-and-white row -> (its text with "." and " ", confidence 0 ... 1). ``join``: how far the segments are grown so that they become one digit."""
    upright = _shear(mask, _slant(mask))
    ink = upright.getbbox()
    points = []  # decimal points: small, square, full, at the bottom
    if ink:
        for x0, y0, x1, y1, pixels in components(upright):
            w, h = x1 - x0, y1 - y0
            if H * 0.06 <= w <= H * 0.19 and H * 0.06 <= h <= H * 0.19 and pixels > 0.55 * w * h and y1 > ink[3] - H * 0.22:
                points.append((x0 + x1) / 2)
                upright.paste(0, (x0, y0, x1, y1))
    grown = dilate(upright, join, join + 1)
    columns = grown.resize((grown.width, 1), Image.BOX).tobytes()
    cells = []  # the boxes of what stands in the columns that have ink
    for run in re.finditer(rb"[^\x00]+", columns):
        a, b = run.span()
        box = grown.crop((a, 0, b, grown.height)).getbbox()
        if box:
            cells.append((a + box[0], box[1], a + box[2], box[3]))
    if not cells:
        return "", 0.0
    heights = sorted(c[3] - c[1] for c in cells)
    typical = heights[int(len(heights) * 0.75)]
    tall = [c for c in cells if 0.78 * typical <= c[3] - c[1] <= 1.22 * typical]
    if typical < H * 0.5 or not tall:
        return "", 0.0
    y0 = sorted(c[1] for c in tall)[len(tall) // 2]
    y1 = sorted(c[3] for c in tall)[len(tall) // 2]
    height = y1 - y0
    text = ""
    sureness: list[float] = []
    end = None
    for a, top, b, bottom in cells:
        if bottom - top < 0.7 * height:
            if text and top > y0 + 0.65 * height and b - a < 0.3 * height and text[-1] != ".":
                text += "."
            continue
        if abs(top - y0) > 0.22 * height or abs(bottom - y1) > 0.22 * height:
            continue
        char, sure = ("?", 0.0) if b - a > height * 0.95 else digit(grown.crop((a, y0, b, y1)), height)
        if text and text[-1] != "." and any(end - height * 0.1 < p < a + height * 0.1 for p in points):
            text += "."
        if end is not None and a - end > (1.4 if char == "1" else 0.85) * height:  # a gap; a "1" sits at the right of its place
            text += " "
        text += char
        sureness.append(sure)
        end = b
    if not sureness:
        return "", 0.0
    confidence = sum(max(0, min(1, 0.5 + s * 1.5)) for s in sureness) / len(sureness)
    if any(s < 0 for s in sureness):
        confidence *= 0.7
    return text.strip(". "), confidence
