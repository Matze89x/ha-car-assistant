"""A photo of the odometer -> the number on it.

The result is a guess the person checks before saving. A photo of a cluster has many numbers on it - the scales of the dials, a trip counter, a clock,
a range - and often seven-segment digits that no text recognition can read, so the photo is read in two steps:

1. a first look at the lower half and at the whole photo (the installed text recognition, with where every word stands). It looks for the units and for
   "ODO" first: a number beside one of them that is read the same a second time ends the reading here;
2. else the rows of digit-like shapes are looked for (``odometer_rows``; meanwhile, on a machine with more than one core) and every row is read on its
   own - those beside a unit first - by a seven-segment decoder (``odometer_segments``) and by Tesseract (``odometer_ocr``). The reading ends as soon
   as the answer is sure.

All readings vote (``odometer_vote``). A ``value`` is only given when the evidence is strong; otherwise the likely numbers are offered as
``candidates`` for the person to tap. The number is given in the distance unit of the app; it is converted only when the photo clearly shows the other
unit with it (``odometer_units``). Nothing here is stored."""

from __future__ import annotations

import io
import math
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace

from . import odometer_ocr, odometer_rows, odometer_segments, odometer_units, receipt
from .odometer_vote import MAX_DIGITS, MAX_JUMP, Number, Vote, dial_pair, plausible, sure

__all__ = ["BUDGET", "MAX_DIGITS", "MAX_JUMP", "plausible", "read"]

BUDGET = 9.0  # wall clock seconds for one photo, about; every Tesseract run ends with it
FIRST_LOOK = 0.35  # of the budget: what the first look may take
FIND = 0.5  # of the budget: when the search for rows ends that runs beside the first look (more than one core)
# The row by row reading gets what is left. These are shares of THAT time (on a slow server the first look must not starve the search):
SEARCH = 0.3  # when this share is over the search for rows ends (one core: it starts after the first look)
SEGMENTS = 0.45  # ... the first round of the seven-segment reading
MORE_SEGMENTS = 0.7  # ... the further views for the seven segments
LAST_SEGMENTS = 0.8  # ... and those of the leading places
WORKERS = receipt.WORKERS  # Tesseract runs of one photo at the same time (one process each); on one core, one after the other
DARK = 110  # a view whose average grey is below this shows light digits on dark glass: it is inverted for Tesseract
LOWER = 0.5  # the odometer sits in the lower half of a cluster; the dial numbers (0 ... 260) are above it
MAX_SIDE = 3200  # pixels: a larger photo is made smaller first
PAGE_SIDE = 2000  # pixels: the long side of the views of the first look
MAX_CANDIDATES = 4
MIN_OFFER = 0.4  # a number without any unit that scored less than this is noise (specks, ticks): not worth a button
SHEET_PLACES = 24  # places Tesseract takes a first look at
CLOSER = 8  # places that are read in more ways (one sheet for every way)
CLOSER_KINDS = ("gray", "soft", "local")
BEST_KINDS = ("dots", "strict")  # further ways for the places of the best numbers
BEST_PLACES = 8
PROOF_PLACES = 4
PROOF_KINDS = ("gray", "blurred")  # read with every letter allowed
UNIT_NUMBERS = 6  # the unit is looked for beside this many of the leading numbers ...
UNIT_PLACES = 2  # ... at this many places at most (two runs each)
# The reading ends before all is read when the answer is sure AND stands this clearly above every other number that could be an odometer
EARLY_SCORE = 1.8
EARLY_LEAD = 1.7


def read(data: bytes, last: int | None = None, progress=None, unit: str = "km") -> dict:
    """A photo -> ``{"value": int | None, "plausible": bool, "candidates": [int, ...]}``. ``value`` is filled only when sure and then is the first
    candidate; ``candidates`` are at most four, the best first. ``unit``: the distance unit of the app ("km" / "mi") - the numbers are in it, and so is
    ``last``, the last reading of the car (None: a new car). When the photo clearly shows the OTHER unit with a number, that number is converted and the
    answer also says what stands on the photo: ``photo`` = ``{"value", "unit"}`` of ``value``; ``candidates_photo``, beside ``candidates``, the same per
    number (None where nothing was converted). Both keys are absent when nothing was converted. ValueError for a file that is no photo.
    ``progress("checking", {})`` (optional) is called after every step - a job tells the person how far it is."""
    if len(data) > receipt.MAX_BYTES:
        raise ValueError("too large")

    def tick() -> None:
        if progress:
            progress("checking", {})

    with receipt._one_at_a_time:
        start = time.monotonic()  # (waiting for another photo is not this one's time)
        return _Reading(_load(data), last, unit, start, tick).run()


def _load(data: bytes):
    """The photo upright and in colour, not larger than the reading needs. ValueError for anything that is no photo, or too large a one."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    Image.MAX_IMAGE_PIXELS = receipt.MAX_PIXELS
    try:
        img = Image.open(io.BytesIO(data))
        # From the head of the file, nothing is decoded yet. A large JPEG can be decoded smaller (the photo of a 50 megapixel camera); not a progressive
        # one, which is held whole in memory all the same.
        shrinks = img.format == "JPEG" and not img.info.get("progressive")
        if img.width * img.height > receipt.MAX_PIXELS * (2 if shrinks else 1):
            raise ValueError("too large")
        img.draft("RGB", (MAX_SIDE * 3 // 4, MAX_SIDE * 3 // 4))  # a large JPEG is decoded smaller
        if img.width * img.height > receipt.MAX_PIXELS:  # what is left to decode
            raise ValueError("too large")
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("not an image") from exc
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    return img


# ------------------------------------------------------------------ the views of the first look


def dark(image) -> bool:
    """Does the view show light digits on a dark ground (a cluster at night, a digital panel)? The recognition prefers dark on light."""
    from PIL import ImageStat

    return ImageStat.Stat(image).mean[0] < DARK


@dataclass
class _View:
    name: str
    image: object  # grey, dark on light
    psm: int
    place: Callable[[tuple], tuple]  # a box of this view -> the box in the photo


def _views(photo) -> list[_View]:
    """The lower part and the whole photo, grey, with the contrast stretched, at the size the recognition likes and turned back straight."""
    from PIL import Image, ImageOps, ImageStat

    grey = ImageOps.autocontrast(photo.convert("L"), cutoff=2)
    scale = 1.0
    if not PAGE_SIDE * 0.7 <= max(grey.size) <= PAGE_SIDE * 1.3:
        scale = PAGE_SIDE / max(grey.size)
        grey = grey.resize((max(1, round(grey.width * scale)), max(1, round(grey.height * scale))), Image.LANCZOS)
    width, height = grey.size
    small = grey.copy()
    small.thumbnail((520, 520))
    out = io.BytesIO()
    small.save(out, "PPM")
    angle = receipt.skew(out.getvalue())
    if angle:
        grey = grey.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=round(ImageStat.Stat(grey).mean[0]))
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    turned_width, turned_height = grey.size

    def place(top: int) -> Callable[[tuple], tuple]:
        def back(box: tuple) -> tuple:  # the middle turned back, the size kept
            dx, dy = (box[0] + box[2]) / 2 - turned_width / 2, (box[1] + box[3]) / 2 + top - turned_height / 2
            x, y = (dx * cos - dy * sin + width / 2) / scale, (dx * sin + dy * cos + height / 2) / scale
            half_wide, half_high = (box[2] - box[0]) / 2 / scale, (box[3] - box[1]) / 2 / scale
            return x - half_wide, y - half_high, x + half_wide, y + half_high

        return back

    top = min(max(int(turned_height * (1 - LOWER)), 0), turned_height - 1)
    parts = (("lower", grey.crop((0, top, turned_width, turned_height)), 6, place(top)), ("whole", grey, 11, place(0)))
    return [_View(name, ImageOps.invert(part) if dark(part) else part, psm, back) for name, part, psm, back in parts]


# ------------------------------------------------------------------ one photo


class _Reading:
    def __init__(self, photo, last: int | None, unit: str, start: float, tick):
        self.photo, self.last, self.unit, self.start, self.tick = photo, last, unit, start, tick
        self.deadline = start + BUDGET
        self.vote = Vote()
        self.seen = odometer_units.Seen()  # the units the readings saw, and where
        self.looked: list[tuple] = []  # the places whose neighbourhood was read once more for a unit
        self.places: list = []
        self.short: str | None = None  # a new car: four digits with their unit, good only when nothing longer turns up
        self.order: dict[int, int] = {}
        self._grey = None

    def run(self) -> dict:
        stop = threading.Event()
        pool = ThreadPoolExecutor(1) if WORKERS > 1 else None
        rows = pool.submit(odometer_rows.find, self.photo, self.start + BUDGET * FIND, stop) if pool else None
        try:
            found = self.first_look()
            if found is not None:
                return found
            if rows is not None:
                places, grey = rows.result()
            else:
                now = time.monotonic()
                places, grey = odometer_rows.find(self.photo, now + max(0.0, self.deadline - now) * SEARCH)
            found = self.search(places, grey)
            return found if found["value"] is not None else self.alone() or found
        finally:
            stop.set()  # (a search that is still running is not needed any more)
            if pool:
                pool.shutdown(wait=True)

    # ---- the first look

    def first_look(self) -> dict | None:
        """The lower half and the whole photo as words with their places, then the lower half for digits only. An answer when two readings agree on a
        number that stands beside its unit."""
        until = self.start + BUDGET * FIRST_LOOK
        views = _views(self.photo)

        def look(view: _View) -> list:
            return odometer_units.words(odometer_ocr.read_text(view.image, view.psm, until, tsv=True))

        for view, words in zip(views, receipt.ahead(views, look, WORKERS), strict=True):
            self.vote.add_page(odometer_units.text_of(words), view.name)
            for value in self.seen.page(words, view.name, view.place):  # the unit may stand above or below, too
                digits = next((read for read, *_ in self.vote.reads if int(read) == value), str(value))  # ("086020" stays as it was read)
                self.vote.units.setdefault(digits, set()).add((f"page-{view.name}", view.name))
        self.tick()
        found = self.confirmed()
        if found is None:
            self.vote.add_page(odometer_ocr.read_text(views[0].image, 11, until, digits=True), "digits")
            self.tick()
            found = self.confirmed()
        return found

    def confirmed(self) -> dict | None:
        """The one number that stands beside its unit AND was read in a second look as well - and that nothing speaks against. A range or a trip counter
        with a unit is short; so for a new car a number of four digits does not end the reading: the rows are searched for a longer one without a unit
        first (``alone``)."""
        vote, last = self.vote, self.last

        def shown(value: int) -> int:
            there = odometer_units.foreign(self.evidence(value), self.unit)
            return odometer_units.convert(value, there, self.unit) if there else value

        fitting = [d for d in vote.units if len(d) >= 4 and plausible(shown(int(d)), last)]
        if len(fitting) != 1:
            return None
        digits = fitting[0]
        seen = self.evidence(int(digits))
        if odometer_units.doubt(seen, self.unit):
            return None  # one reading saw the other unit: a closer look has to decide
        looks = {place for read, place, *_ in vote.reads if read == digits}
        if len(looks) < 2 or digits in vote.decimals or (dial_pair(digits) and not vote.named(digits)):
            return None
        if last is None and len(digits) == 4 and (not vote.named(digits) or digits.endswith("00")):
            return None
        for read, *_ in vote.reads:  # the same length and one digit different: that digit is in doubt
            if len(read) == len(digits) and sum(a != b for a, b in zip(read, digits, strict=True)) == 1:
                return None
        if last is None and len(digits) == 4:
            self.short = digits
            return None
        number = Number(digits, 0.0, {}, set())
        self.convert(number, seen)
        return _result(number, True, [number])

    def alone(self) -> dict | None:
        """A new car and nothing sure after all was read: the four digits with their unit of the first look are the answer - unless a number that is long
        enough for an odometer was read anywhere (then "1085 km" may be a range, and the person says which)."""
        if self.short is None:
            return None
        ranked = self.vote.ranked(self.order)
        if any(len(n.digits) > 4 and n.score >= MIN_OFFER and n.digits not in self.vote.decimals for n in ranked):
            return None
        number = Number(self.short, 0.0, {}, set())
        self.convert(number, self.evidence(number.value))
        return None if number.doubt else _result(number, True, [number])

    # ---- the unit of a number

    def box_of(self, number: Number) -> tuple | None:
        """Where the number stands: its best row, else where a whole view read it."""
        rows = sorted(p for p in number.places if p in self.order)
        return self.places[rows[0]].box if rows else self.seen.where.get(number.value)

    def evidence(self, value: int, places: set = frozenset()) -> set:
        """What the readings saw of units beside this number: {(unit, reading, confident)}."""
        found = set(self.seen.beside_value.get(value, ()))
        boxes = [self.places[p].box for p in places if p in self.order]
        if value in self.seen.where:
            boxes.append(self.seen.where[value])
        for box in boxes:
            found |= self.seen.at(box, self.looked)
        return found

    def convert(self, number: Number, seen: set) -> None:
        there = odometer_units.foreign(seen, self.unit)
        number.foreign = there
        number.converted = odometer_units.convert(number.value, there, self.unit) if there else None
        number.doubt = None
        if there is None and odometer_units.doubt({s for s in seen if s[2]}, self.unit):  # seen clearly, but not often enough:
            number.doubt = odometer_units.other(self.unit)  # too little to convert, too much to fill the number in as it stands

    def look_closer(self, ranked: list[Number], most: int = UNIT_PLACES) -> None:
        """The leading numbers whose unit no reading has settled: their neighbourhood is read once more, prepared in several ways, two runs for each
        of ``most`` places (all around, and the strips beside the number on their own) - and a second one for the leading place while it is still open (small units are easy to miss), and for another place when
        a reading saw the other unit there and it is not clear yet."""
        units = {m.unit for m in self.seen.marks if m.unit in ("km", "mi") and m.confidence >= odometer_units.CONFIDENT}
        if units == {self.unit}:
            return  # the photo shows the app's own unit and no other
        chosen: list[tuple[Number, tuple]] = []
        for number in ranked[:UNIT_NUMBERS]:
            seen = self.evidence(number.value, number.places)
            settled = odometer_units.foreign(seen, self.unit) or odometer_units.counts(seen, self.unit)[1] >= odometer_units.MIN_SIGHTINGS
            box = self.box_of(number)
            if settled or box is None:
                continue
            if any(odometer_units.same_place(box, b) for b in [*self.looked, *(b for _n, b in chosen)]):
                continue
            chosen.append((number, box))
            if len(chosen) == most:
                break
        for rounds in ((odometer_units.CHECK, odometer_units.SIDE), (odometer_units.AGAIN, odometer_units.SIDE_AGAIN)):
            if not chosen or time.monotonic() > self.deadline - 0.5:
                return
            if self._grey is None:
                self._grey = self.photo.convert("L")
            sheets = [(psm, *odometer_units.sheet(self._grey, box, ways)) for psm, ways in rounds for _n, box in chosen]
            sheets = [s for s in sheets if s[2]]  # (strips with nothing in them make no picture)

            def look(sheet: tuple) -> str:
                return odometer_ocr.read_text(sheet[1], sheet[0], self.deadline, tsv=True)

            for (_psm, _picture, layout), table in zip(sheets, receipt.ahead(sheets, look, WORKERS), strict=True):
                self.seen.marks.extend(odometer_units.read_sheet(table, layout))
            self.looked.extend(box for _n, box in chosen if box not in self.looked)
            chosen = [(n, b) for i, (n, b) in enumerate(chosen) if self.open(n, leading=i == 0)]
            self.tick()

    def open(self, number: Number, leading: bool) -> bool:
        """Is the unit of this number still to be settled?"""
        seen = self.evidence(number.value, number.places)
        if leading:
            return not odometer_units.foreign(seen, self.unit) and not odometer_units.counts(seen, self.unit)[1]
        return odometer_units.doubt(seen, self.unit)

    def answer(self, most: int = UNIT_PLACES) -> dict:
        """What the readings so far are worth, with the units settled."""
        ranked = self.vote.ranked(self.order)
        self.look_closer(ranked, most)
        for number in ranked:
            self.convert(number, self.evidence(number.value, number.places))
        return _decide(ranked, self.last, self.unit)

    def early(self) -> dict | None:
        """The answer, when nothing that is still to be read could well change it."""
        ranked = self.vote.ranked(self.order)
        for number in ranked:
            self.convert(number, self.evidence(number.value, number.places))
        if not _clear(ranked, self.last):
            return None
        best = next(n for n in ranked if plausible(n.shown, self.last))
        self.look_closer([best], 1)  # (its unit is looked at once more: a converted number has to be as clear)
        ranked = self.vote.ranked(self.order)
        for number in ranked:
            self.convert(number, self.evidence(number.value, number.places))
        if not _clear(ranked, self.last) or next(n for n in ranked if plausible(n.shown, self.last)).doubt:
            return None
        return _decide(ranked, self.last, self.unit)

    # ---- row by row

    def search(self, places: list, grey: dict) -> dict:
        """Finds the rows of digits and reads each one, those beside a unit or "ODO" first."""
        start, deadline, vote, tick = time.monotonic(), self.deadline, self.vote, self.tick
        span = max(0.0, deadline - start)
        cuts = odometer_rows.Cuts(places, grey)
        self.places = places
        order = self.order = {i: i for i in range(len(places))}  # the rank of every place by its shape (place -> 0, 1, ...)
        anchored = [i for i, place in enumerate(places) if self.seen.near(place.box)]
        turn = anchored + [i for i in range(len(places)) if i not in set(anchored)]  # the order the places are read in
        tick()

        def segments(plan: tuple, chosen, stop: float) -> None:
            """Seven segments: no Tesseract, so many places and views. ``plan``: (how the row is made black and white, how far segments are joined,
            places)."""
            for how, join, count in plan:
                for i in list(chosen)[:count]:
                    if time.monotonic() > stop:
                        return
                    for polarity in places[i].polarity[: 2 if i < 10 else 1]:
                        text, confidence = odometer_segments.read(cuts.mask(i, polarity, how), join)
                        if confidence > 0.55 and "?" not in text:
                            vote.add(text, i, "seg", (how, join, polarity), (confidence - 0.45) * 1.8)
                tick()

        def sheets(chosen, kinds: tuple, plain: bool = False) -> list[tuple[int, str]]:
            """Tesseract: the chosen places below each other, one run for several. Returns (place, text) of every row."""
            rows = []
            for kind in kinds:
                batch = []
                for i in chosen:
                    if time.monotonic() > deadline - 1.0:  # no run could be finished any more
                        break
                    image = _view(cuts, i, places[i].polarity[0], kind)
                    if image is not None and image.width < 1500:
                        batch.append((i, kind, image))
                rows += [batch[at : at + odometer_ocr.ROWS_PER_SHEET] for at in range(0, len(batch), odometer_ocr.ROWS_PER_SHEET)]
            read = []

            def one(batch: list) -> list[str]:
                return odometer_ocr.read_sheet([image for _i, _kind, image in batch], deadline, digits=not plain)

            for batch, texts in zip(rows, receipt.ahead(rows, one, WORKERS), strict=True):
                for (i, kind, _image), text in zip(batch, texts, strict=True):
                    if plain:
                        vote.add_plain(text, i, kind)
                    else:
                        vote.add(text, i, "ocr", kind, 0.6 if kind in ("gray", "soft") else 0.55)
                    read.append((i, text))
                tick()
            return read

        def leaders(count: int, most: int) -> list[int]:
            """The places that gave the best numbers so far."""
            chosen: list[int] = []
            for number in vote.ranked(order)[:count]:
                chosen.extend(i for i in sorted(p for p in number.places if p in order)[:3] if i not in chosen)
            return chosen[:most]

        segments((("otsu", 1, 32), ("wide", 1, 8), ("wide-local", 1, 8)), turn, start + span * SEGMENTS)
        if found := self.early():
            return found
        # a first look at many places; a place that shows several digits is looked at in more ways
        digits_at = [(sum(c.isdigit() for c in text), i) for i, text in sheets(turn[:SHEET_PLACES], ("otsu",))]
        promising = [i for n, i in sorted(digits_at, key=lambda t: (-min(t[0], 6), t[1])) if n >= 4]
        if found := self.early():
            return found
        segments(
            (("local", 1, 24), ("strict", 1, 16), ("otsu", 3, 16), ("loose", 2, 12), ("otsu", 1, 48)),
            turn,
            start + span * MORE_SEGMENTS,
        )
        chosen = leaders(5, 8)
        chosen += [i for i in [*promising, *turn[:12]] if i not in chosen]
        sheets(chosen[:CLOSER], CLOSER_KINDS)
        if found := self.early():
            return found
        # the places that gave the best numbers are read in more ways: a right number comes back, a chance one does not
        best = leaders(7, BEST_PLACES)
        segments(
            tuple(
                (how, join, BEST_PLACES)
                for how, join in (("wide", 1), ("wide-local", 1), ("dots", 1), ("loose", 1), ("local", 3), ("strict", 3))
            ),
            best,
            start + span * LAST_SEGMENTS,
        )
        sheets(best, BEST_KINDS)
        if found := self.early():
            return found
        # the proof: the places of the leading numbers are read once more with every letter allowed
        sheets(leaders(4, PROOF_PLACES), PROOF_KINDS, plain=True)
        return self.answer()


def _view(cuts, i: int, polarity: int, kind: str):
    """One row as Tesseract gets it (dark on white): ``gray`` / ``soft`` / ``blurred`` - the grey cut-out with a white ground (soft and blurred run the
    dots of a dot matrix together); any other kind - the digit-high ink of the black-and-white row, drawn anew."""
    from PIL import ImageFilter, ImageOps

    if kind not in ("gray", "soft", "blurred"):
        return odometer_rows.redraw(cuts.mask(i, polarity, kind))
    piece = ImageOps.invert(cuts.piece(i, polarity))
    if kind != "gray":
        piece = piece.filter(ImageFilter.GaussianBlur(1.8 if kind == "soft" else 2.2))
    threshold = odometer_rows.otsu(piece)
    piece = piece.point(lambda v: max(0, min(255, (v - threshold) * 4 + 160)))  # the ground white, the edges still soft
    return ImageOps.expand(piece, border=8, fill=255)


# ------------------------------------------------------------------ the answer


def _misfit(best: Number, last: int) -> bool:
    """A number that clearly stands before its unit but does not fit the last reading: it is shown all the same - the last entry may be the wrong one. A
    short or much smaller number is a trip counter or a range."""
    read_again = sum(best.readings.values()) >= 2
    return best.unit and read_again and len(best.digits) >= 5 and best.shown >= last * 0.5 and not plausible(best.shown, last)


def _clear(ranked: list[Number], last: int | None) -> bool:
    """Is the best number that fits the car sure, with a wide margin?"""
    top = next((n for n in ranked if plausible(n.shown, last)), None)
    if top is None or top.score < EARLY_SCORE or not sure(top, ranked, last):
        return False
    rivals = (n.score for n in ranked if n is not top and plausible(n.shown, last) and len(n.digits) >= len(top.digits) - 1)
    return top.score >= EARLY_LEAD * max(rivals, default=0.0)


def _decide(ranked: list[Number], last: int | None, unit: str) -> dict:
    """What the votes are worth: the value when sure, and the candidates - those that fit the car first."""

    def fits(number: Number) -> bool:
        return plausible(number.shown, last) or (last is None and number.shown > 0)  # (a new car may show a handful of kilometres)

    fitting = [n for n in ranked if fits(n)]
    top = next((n for n in fitting if plausible(n.shown, last)), None)
    chosen, ok = None, False
    if top is not None and not top.doubt and sure(top, ranked, last):
        chosen, ok = top, True
    elif last is not None and ranked and not ranked[0].doubt and _misfit(ranked[0], last):
        chosen = ranked[0]  # shown, flagged
    offered = [] if chosen is None else [chosen]
    for number in [*fitting, *(n for n in ranked if not fits(n))]:
        if _noise(number):
            continue
        both = [number]  # in doubt about its unit: as it stands, and converted - the person says which
        if number.doubt:
            both.append(replace(number, foreign=number.doubt, converted=odometer_units.convert(number.value, number.doubt, unit)))
            if not fits(number):
                both.reverse()
        for one in both:
            if all(one.shown != n.shown for n in offered):
                offered.append(one)
    return _result(chosen, ok, offered[:MAX_CANDIDATES])


def _noise(number: Number) -> bool:
    """Is this not worth a button: a round number of three digits (a label of a dial) or a number that hardly anything speaks for - both without a unit."""
    if number.unit or number.doubt or number.foreign:
        return False
    return number.score < MIN_OFFER or (len(number.digits) == 3 and number.value % 10 == 0 and number.value <= 400)


def _result(chosen: Number | None, ok: bool, offered: list[Number]) -> dict:
    """The answer of ``read``; what was converted says what stands on the photo."""

    def photo(number: Number) -> dict | None:
        return {"value": number.value, "unit": number.foreign} if number.foreign else None

    out = {"value": None if chosen is None else chosen.shown, "plausible": ok, "candidates": [n.shown for n in offered]}
    if chosen is not None and chosen.foreign:
        out["photo"] = photo(chosen)
    if any(n.foreign for n in offered):
        out["candidates_photo"] = [photo(n) for n in offered]
    return out
