"""Where on a photo of an instrument cluster do digits stand? Found by their shape, with Pillow only - no text recognition is needed for this.

The photo is thresholded against its local average (light and dark ink), the ink is split into connected blobs, and blobs of one height that stand side
by side make a *row*. The same place found by several thresholds ranks higher. Every row can then be cut out, turned level, scaled to one digit height
(``H``) and made black and white, for the two readers: the seven-segment decoder (``odometer_segments``) and Tesseract (``odometer_ocr``).

All of this is plain Python on small masks. It takes its time on a small server, so the search looks at the clock and stops early when it must."""

from __future__ import annotations

import math
import re
import threading
import time
from dataclasses import dataclass

from PIL import Image, ImageChops, ImageFilter, ImageOps

SIDE = 1600  # long side (pixels) of the copy the rows are searched in, at most
MIN_SIDE = 1200  # a small photo is enlarged for the search, at most to this
H = 64  # the digit height (pixels) every cut-out row is scaled to
MAX_PLACES = 64  # places that are looked at further, the best first
BUSY = 2500  # blobs of one mask that are chained into rows, at most (a very busy picture: the smallest are noise)
RUN = re.compile(rb"\xff+")  # a run of ink in one line of a mask
# (polarity: 1 light ink, -1 dark ink; neighbourhood radius; contrast; how far the ink is grown in x and y). The passes that find the most come first:
# when time is short the later ones are left out.
PASSES = (
    (1, 8, 18, (1, 1)),
    (-1, 14, 9, (1, 1)),  # faint liquid crystals
    (-1, 8, 18, (3, 3)),
    (-1, 8, 18, (1, 1)),
    (1, 30, 30, (0, 0)),
    (1, 8, 18, (0, 0)),
    (1, 8, 18, (3, 3)),
    (1, 8, 18, (1, 5)),
    (-1, 30, 30, (3, 3)),
    (-1, 8, 18, (0, 0)),
    (1, 14, 9, (2, 6)),
    (-1, 14, 9, (2, 6)),
)
LARGE_AFTER = 4  # after so many passes the second look for large digits is taken


# ------------------------------------------------------------------ blobs and rows


def components(mask: Image.Image) -> list[list[int]]:
    """The connected blobs (8 neighbours) of the white pixels of a mode L mask, each ``[x0, y0, x1, y1, pixels]``. It works on runs of pixels, so plain
    Python is fast enough."""
    width, height = mask.size
    data = mask.tobytes()
    parent: list[int] = []
    boxes: list[list[int]] = []
    above: list[tuple[int, int, int]] = []  # the runs of the line above: (start, end, blob)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for y in range(height):
        current = []
        j = 0
        base = y * width
        for match in RUN.finditer(data, base, base + width):
            a, b = match.start() - base, match.end() - base
            while j < len(above) and above[j][1] < a:
                j += 1
            k = j
            label = None
            while k < len(above) and above[k][0] <= b:
                root = find(above[k][2])
                if label is None:
                    label = root
                elif root != label:  # this run joins two blobs: they are one
                    parent[root] = label
                    box, other = boxes[label], boxes[root]
                    box[:] = min(box[0], other[0]), min(box[1], other[1]), max(box[2], other[2]), max(box[3], other[3]), box[4] + other[4]
                k += 1
            if label is None:
                label = len(parent)
                parent.append(label)
                boxes.append([a, y, b, y + 1, b - a])
            else:
                box = boxes[label]
                box[:] = min(box[0], a), box[1], max(box[2], b), y + 1, box[4] + b - a
            current.append((a, b, label))
        above = current
    return [boxes[i] for i in range(len(parent)) if parent[i] == i]


@dataclass
class Row:
    """Blobs that stand side by side, with what their shapes say."""

    box: tuple[float, float, float, float]
    blobs: int
    unevenness: float  # how much the blob heights differ (0: all the same)
    digit_like: int  # blobs with the proportions of a digit
    blob_height: float  # the typical one
    slope: float  # of the base line (0: level)
    polarity: int  # 1: light ink, -1: dark ink


def rows(blobs: list[list[int]], height: int, polarity: int, min_height: int = 9, share: float = 0.3) -> list[Row]:
    """Blobs of similar height that stand side by side, chained into rows. A tilted row still chains (neighbours differ little in their y)."""
    usable = sorted(
        (c for c in blobs if min_height <= c[3] - c[1] <= height * share and c[2] - c[0] <= (c[3] - c[1]) * 5 and c[4] >= 12),
        key=lambda c: c[0],
    )
    if len(usable) > BUSY:
        usable = sorted(sorted(usable, key=lambda c: -c[4])[:BUSY], key=lambda c: c[0])
    parent = list(range(len(usable)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(usable):
        tall = a[3] - a[1]
        for j in range(i + 1, len(usable)):
            b = usable[j]
            if b[0] - a[2] > tall * 1.3:
                if b[0] - a[0] > tall * 8:
                    break
                continue
            other = b[3] - b[1]
            if not 0.7 * tall <= other <= 1.4 * tall:
                continue
            low = min(tall, other)
            if abs((a[1] + a[3]) - (b[1] + b[3])) > 0.6 * low or b[0] < a[2] - 0.3 * low:
                continue
            parent[find(j)] = find(i)
    groups: dict[int, list] = {}
    for i, blob in enumerate(usable):
        groups.setdefault(find(i), []).append(blob)
    found = []
    for members in groups.values():
        x0, y0 = min(c[0] for c in members), min(c[1] for c in members)
        x1, y1 = max(c[2] for c in members), max(c[3] for c in members)
        if len(members) < 3 and (x1 - x0) < 1.4 * (y1 - y0):
            continue
        heights = [c[3] - c[1] for c in members]
        typical = sorted(heights)[len(heights) // 2]
        uneven = sum(abs(h - typical) for h in heights) / (len(heights) * typical)
        digit_like = sum(0.08 <= (c[2] - c[0]) / (c[3] - c[1]) <= 0.95 and c[4] > 0.15 * (c[2] - c[0]) * (c[3] - c[1]) for c in members)
        slope = tilt([c for c in members if c[3] - c[1] >= 0.8 * typical])
        found.append(Row((x0, y0, x1, y1), len(members), uneven, digit_like, typical, slope, polarity))
    return found


def tilt(members: list[list[int]]) -> float:
    """The slope of the base line through the blobs of a row (0 when there are too few to tell, or when they do not lie on one line)."""
    if len(members) < 3:
        return 0.0
    xs = [(c[0] + c[2]) / 2 for c in members]
    ys = [c[3] for c in members]
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    spread = sum((x - mean_x) ** 2 for x in xs)
    if not spread:
        return 0.0
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / spread
    off = sum(abs(y - mean_y - slope * (x - mean_x)) for x, y in zip(xs, ys, strict=True)) / len(ys)
    height = sum(c[3] - c[1] for c in members) / len(members)
    return slope if 0.05 < abs(slope) < 0.35 and off < 0.08 * height else 0.0


def dilate(mask: Image.Image, rx: int, ry: int) -> Image.Image:
    """Grow the ink by rx / ry pixels (a box blur is far faster than a rank filter)."""
    return mask.filter(ImageFilter.BoxBlur((rx, ry))).point(lambda v: 255 if v else 0)


def _ink(gray: Image.Image, polarity: int, radius: int, contrast: int) -> Image.Image:
    """What stands out from its neighbourhood: lighter (polarity 1) or darker (-1) by more than ``contrast``."""
    around = gray.filter(ImageFilter.BoxBlur(radius))
    diff = ImageChops.subtract(gray, around) if polarity > 0 else ImageChops.subtract(around, gray)
    return diff.point(lambda v: 255 if v > contrast else 0)


def _large(light: Image.Image, dark: Image.Image, until: float) -> list[Row]:
    """A second look on a small copy, for large digits (a close-up of the display): their strokes are too thick, and their height too big a share of
    the picture, for the passes above."""
    scale = 520 / max(light.size)
    size = (max(1, round(light.width * scale)), max(1, round(light.height * scale)))
    found = []
    for polarity, gray in ((1, light), (-1, dark)):
        mask = _ink(gray.resize(size, Image.BOX), polarity, 24, 25)
        for grow in (0, 3):
            if time.monotonic() > until:
                return found
            grown = dilate(mask, grow, grow) if grow else mask
            for row in rows(components(grown), size[1], polarity, min_height=28, share=0.7):
                row.box = tuple(v / scale for v in row.box)
                row.blob_height /= scale
                found.append(row)
    return found


@dataclass
class Place:
    """One place of the photo where digits may stand: the best of the rows found there."""

    box: tuple[float, float, float, float]  # in the coordinates of the photo (not of the searched copy)
    slope: float
    looks: float  # how much the best row looks like a number in a display, from its shape alone
    polarities: dict[int, int]  # how often each polarity found it
    found: int = 1

    @property
    def polarity(self) -> list[int]:
        """The polarities that found it, the more frequent first."""
        return sorted(self.polarities, key=lambda k: -self.polarities[k])

    @property
    def rank(self) -> float:
        return self.looks + min(self.found, 8) * 0.35


def _looks(row: Row, height: int, width: int) -> float:
    x0, y0, x1, y1 = row.box
    tall = y1 - y0
    shape = (x1 - x0) / tall
    value = min(row.digit_like, 6) - max(0, row.blobs - 8) * 0.8
    value += 2.5 if 1.8 <= shape <= 6 else 1 if 1.2 <= shape <= 8 else -3
    value -= row.unevenness * 6
    value -= max(0, tall / row.blob_height - 1.35) * 3
    value += min(tall, 90) / 40
    value -= abs((x0 + x1) / 2 / width - 0.5) * 1.5
    return value + (1.0 if (y0 + y1) / 2 / height > 0.4 else 0)  # the odometer is rarely in the upper part


def _overlap(a: tuple, b: tuple) -> float:
    """Intersection over union of two boxes."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    both = ix * iy
    return both / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both) if both else 0.0


def _gather(found: list[Row], height: int, width: int) -> list[Place]:
    """One entry per place, the best first."""
    places: list[Place] = []
    for looks, row in sorted(((_looks(r, height, width), r) for r in found), key=lambda t: -t[0]):
        for place in places:
            if _overlap(row.box, place.box) > 0.6:
                place.polarities[row.polarity] = place.polarities.get(row.polarity, 0) + 1
                place.found += 1
                break
        else:
            if len(places) < 160:
                places.append(Place(row.box, row.slope, looks, {row.polarity: 1}))
    places.sort(key=lambda p: -p.rank)
    return places[:MAX_PLACES]


def find(img: Image.Image, until: float, stop: threading.Event | None = None) -> tuple[list[Place], dict[int, Image.Image]]:
    """The places of an RGB photo that may hold a number (the best first), and the two grey pictures in which the digits are light: ``[1]`` for places of
    light ink, ``[-1]`` (inverted) for places of dark ink. ``until`` (a ``time.monotonic()`` time) ends the search, ``stop`` does when it is set
    (the answer is known without it)."""
    red, green, blue = img.split()
    brightest = ImageChops.lighter(ImageChops.lighter(red, green), blue)  # amber and red digits are as light as white ones
    grey = img.convert("L")
    scale = min(SIDE, max(MIN_SIDE, max(img.size) * 1.6)) / max(img.size)
    size = (max(1, round(img.width * scale)), max(1, round(img.height * scale)))
    light, dark = brightest.resize(size, Image.BILINEAR), grey.resize(size, Image.BILINEAR)
    found: list[Row] = []
    masks: dict = {}
    for number, (polarity, radius, contrast, (rx, ry)) in enumerate(PASSES):
        if number == LARGE_AFTER:
            found.extend(_large(light, dark, until))
        if time.monotonic() > until or (stop is not None and stop.is_set()):
            break
        key = (polarity, radius, contrast)
        if key not in masks:
            masks[key] = _ink(light if polarity > 0 else dark, polarity, radius, contrast)
        mask = dilate(masks[key], rx, ry) if rx or ry else masks[key]
        found.extend(rows(components(mask), size[1], polarity))
    places = _gather(found, size[1], size[0])
    for place in places:
        place.box = tuple(v / scale for v in place.box)
    return places, {1: brightest, -1: ImageOps.invert(grey)}


# ------------------------------------------------------------------ one row, cut out


def otsu(img: Image.Image) -> int:
    """The grey value that separates the dark from the light pixels best (Otsu)."""
    histogram = img.histogram()
    total = sum(histogram)
    grand = sum(i * histogram[i] for i in range(256))
    count = weighted = 0
    best, threshold = 0.0, 128
    for i in range(256):
        count += histogram[i]
        if not count:
            continue
        if count == total:
            break
        weighted += i * histogram[i]
        between = count * (total - count) * (weighted / count - (grand - weighted) / (total - count)) ** 2
        if between > best:
            best, threshold = between, i
    return threshold


def cut(gray: Image.Image, box: tuple, slope: float = 0.0, margin: float = 0.45) -> Image.Image:
    """The row (digits light) with a margin, its height scaled to ``H``. A tilted row is turned level first."""
    x0, y0, x1, y1 = box
    if slope:
        wide, high = x1 - x0, y1 - y0
        tall = max(high - abs(slope) * wide, high * 0.4)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        half = int(wide / 2 + 2 * tall)
        area = gray.crop((int(cx) - half, int(cy) - half, int(cx) + half, int(cy) + half))
        gray = area.rotate(math.degrees(math.atan(slope)), resample=Image.BICUBIC)
        x0, y0, x1, y1 = half - wide / 2, half - tall / 2, half + wide / 2, half + tall / 2
    tall = max(1.0, y1 - y0)
    piece = gray.crop((int(x0 - margin * tall), int(y0 - 0.2 * tall), int(x1 + margin * tall) + 1, int(y1 + 0.2 * tall) + 1))
    scale = H / tall
    piece = piece.resize((max(8, min(1400, round(piece.width * scale))), max(8, round(piece.height * scale))), Image.BICUBIC)
    return ImageOps.autocontrast(piece, cutoff=1)


def binarise(piece: Image.Image, how: str) -> Image.Image:
    """Ink white. ``otsu`` / ``strict`` / ``loose``: one threshold for the row; ``local``: against the neighbourhood (uneven light, a faint display);
    ``dots``: blurred first, so that the dots of a dot matrix run together."""
    if how == "local":
        diff = ImageChops.subtract(piece, piece.filter(ImageFilter.BoxBlur(H // 3)))
        threshold = max(14, otsu(diff))
        return diff.point(lambda v: 255 if v > threshold else 0)
    if how == "dots":
        piece = piece.filter(ImageFilter.GaussianBlur(2.6))
    middle = piece.crop((piece.width // 12, piece.height // 7, piece.width - piece.width // 12, piece.height - piece.height // 7))
    threshold = otsu(middle)
    if how == "strict":
        threshold += 0.25 * (255 - threshold)
    elif how == "loose":
        threshold *= 0.78
    return piece.point(lambda v: 255 if v > threshold else 0)


def tidy(mask: Image.Image) -> Image.Image:
    """Without specks, frames and long lines."""
    out = Image.new("L", mask.size, 0)
    width, height = mask.size
    for x0, y0, x1, y1, pixels in components(mask):
        w, h = x1 - x0, y1 - y0
        if pixels < H * H * 0.004 or w > H * 2.5 or h > H * 1.3:
            continue
        if x0 <= 0 or x1 >= width or ((y0 <= 0 or y1 >= height) and h < H * 0.45):
            continue  # what is cut off by the edge of the piece
        if (h < H * 0.16 and w > H * 1.2) or (h > H * 0.95 and w < H * 0.09):
            continue  # an underline, the edge of a window, the line between two drums
        part = mask.crop((x0, y0, x1, y1))
        out.paste(part, (x0, y0), part)
    return out


def upright(mask: Image.Image) -> Image.Image:
    """A tilted row turned level: by the slope of the line through the middles of its digit-sized blobs."""
    big = [c for c in components(dilate(mask, 1, 3)) if H * 0.45 <= c[3] - c[1] <= H * 1.3 and c[2] - c[0] <= H * 1.2]
    if len(big) < 3:
        return mask
    points = [((c[0] + c[2]) / 2, (c[1] + c[3]) / 2) for c in big]
    mean_x = sum(p[0] for p in points) / len(points)
    mean_y = sum(p[1] for p in points) / len(points)
    spread = sum((p[0] - mean_x) ** 2 for p in points)
    if not spread:
        return mask
    slope = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points) / spread
    if not 0.035 < abs(slope) < 0.3:
        return mask
    return mask.rotate(math.degrees(math.atan(slope)), resample=Image.NEAREST, expand=True, fillcolor=0)


def level(mask: Image.Image) -> Image.Image:
    """Scaled once more so that the digits - not the cut-out, which a tilted row makes higher than its digits - are ``H`` high."""
    heights = sorted(c[3] - c[1] for c in components(dilate(mask, 1, 2)) if H * 0.25 <= c[3] - c[1] <= H * 1.25)
    if not heights:
        return mask
    digit = heights[int(len(heights) * 0.7)] - 4
    if digit <= 0 or 0.85 * H <= digit <= 1.15 * H:
        return mask
    scale = min(2.2, H * 0.95 / digit)
    size = (max(8, round(mask.width * scale)), max(8, round(mask.height * scale)))
    return mask.resize(size, Image.BILINEAR).point(lambda v: 255 if v > 127 else 0)


def redraw(mask: Image.Image) -> Image.Image | None:
    """The ink of the digit-high blobs as black on white, a little soft, for Tesseract: frames of drums, dots and dirt are gone, a decimal point stays.
    None when nothing is left."""
    keep = Image.new("L", mask.size, 0)
    blobs = [c for c in components(dilate(mask, 1, 2)) if c[3] - c[1] >= H * 0.5]
    if blobs:  # units ("km") and labels are lower than the digits beside them
        digit = sorted(c[3] - c[1] for c in blobs)[int(len(blobs) * 0.75)]
        blobs = [c for c in blobs if c[3] - c[1] >= digit * 0.74]
    for x0, y0, x1, y1, _pixels in blobs:
        keep.paste(255, (x0, y0, x1, y1))
    if blobs:
        base = sorted(c[3] for c in blobs)[len(blobs) // 2]
        left, right = min(c[0] for c in blobs), max(c[2] for c in blobs)
        for x0, y0, x1, y1, _pixels in components(mask):  # a decimal point: small, on the base line, between the digits
            small = H * 0.08 <= y1 - y0 <= H * 0.25 and H * 0.08 <= x1 - x0 <= H * 0.25
            if small and abs(y1 - base) < H * 0.15 and left < x0 < right:
                keep.paste(255, (x0, y0, x1, y1))
    ink = ImageChops.multiply(mask, keep)
    box = ink.getbbox()
    if not box:
        return None
    soft = ink.crop(box).filter(ImageFilter.GaussianBlur(1.6))
    return ImageOps.expand(ImageOps.invert(soft), border=24, fill=255)


class Cuts:
    """The cut-outs of the places of one photo, made when they are asked for and kept."""

    def __init__(self, places: list[Place], grey: dict[int, Image.Image]):
        self.places = places
        self.grey = grey
        self._pieces: dict = {}
        self._masks: dict = {}

    def piece(self, index: int, polarity: int, margin: float = 0.45) -> Image.Image:
        """The grey cut-out (digits light)."""
        key = (index, polarity, margin)
        if key not in self._pieces:
            place = self.places[index]
            self._pieces[key] = cut(self.grey[polarity], place.box, place.slope, margin)
        return self._pieces[key]

    def mask(self, index: int, polarity: int, how: str) -> Image.Image:
        """The tidied black-and-white row (ink white). ``wide`` / ``wide-local``: with more of what stands left and right - the row that was found may
        have lost a digit at an end (a "1" stands apart)."""
        key = (index, polarity, how)
        if key not in self._masks:
            margin, way = {"wide": (1.6, "otsu"), "wide-local": (1.6, "local")}.get(how, (0.45, how))
            self._masks[key] = level(upright(tidy(binarise(self.piece(index, polarity, margin), way))))
        return self._masks[key]
