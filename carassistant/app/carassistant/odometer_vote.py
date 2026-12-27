"""Which of all the numbers that were read is the odometer?

Every reading of every place is a vote. A number counts more when different ways of reading agree on it, when its unit stands next to it and when it has
as many digits as an odometer; it counts less when it looks like the scale of a dial, a trip counter or stripes. A value is only given when the evidence
is strong (``sure``): a wrong figure in the field is worse than an empty one."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_DIGITS = 7  # 9,999,999: more is no odometer
MIN_VALUE = 100  # a smaller number is a trip counter or noise
MAX_JUMP = 100_000  # since the last reading a car does not drive more than this

# a number with a unit behind it ("86020 km", "86.020 km", "53 450 mi") is the odometer; "24.5 km" has a decimal and is a trip counter
LABELLED = re.compile(
    r"(?<![\d.,])(\d{1,3}(?:[ .,'’]\d{3})+|\d{3,7})(?![\d])\s*(?:k\s?m|krn|kn|mi|kilometers?)\b(?!\s*/)", re.I
)  # not "km/h"; "krn" / "kn" / "k m": what the text recognition makes of a small "km"
CLOCK = re.compile(r"(?<![\d:])([0-2]?\d):([0-5]\d)(?![\d])")
THOUSANDS = re.compile(r"\d{1,3}(?:\.\d{3})+")
TENTHS = re.compile(r"(?<![\d.,])(\d{2,6})[.,](\d)(?![\d.,])")


def plausible(value: int, last: int | None) -> bool:
    """Not below the last reading and not impossibly far above it (without a last reading: any number that can be an odometer)."""
    if last is None:
        return MIN_VALUE <= value <= 10**MAX_DIGITS - 1
    return last <= value <= last + MAX_JUMP


def labelled(text: str) -> list[int]:
    """The numbers of a text that stand right before ``km`` / ``mi`` and have no decimals (thousands groups are joined): the odometer, not a trip counter."""
    return [int(digits) for digits in _labelled(text)]


def _labelled(text: str) -> list[str]:
    """The same as digits, the way they stand there: with the zeros an odometer fills its places with ("086020 km")."""
    text = re.sub(r"(?<=\d)[Oo](?=\d)|(?<=\d)[Oo](?=\s*km)", "0", text)  # a letter O inside a number
    found = []
    for match in LABELLED.finditer(text):
        digits = re.sub(r"\D", "", match.group(1))
        if len(digits) <= MAX_DIGITS and int(digits) >= MIN_VALUE:
            found.append(digits)
    return found


def dial_run(text: str) -> bool:
    """ "406080", "80100120": the numbers around a speedometer read in one go."""

    def follows(rest: str, value: int, step: int) -> bool:
        if not rest:
            return True
        following = str(value + step)
        return value + step >= 0 and rest.startswith(following) and follows(rest[len(following) :], value + step, step)

    for size in (2, 3):
        head, rest = text[:size], text[size:]
        if len(rest) < 2 or head.startswith("0"):
            continue
        if any(follows(rest, int(head), step) for step in (10, 20, 30, 40, -10, -20, -30, -40)):
            return True
    return False


def dial_pair(text: str) -> bool:
    """Two or three round numbers glued together ("220140", "16080"): the scales of two dials."""
    for cuts in ((2,), (3,), (2, 4), (3, 6), (2, 5), (3, 5)):
        parts = [text[a:b] for a, b in zip((0, *cuts), (*cuts, len(text)), strict=True)]
        if all(len(p) in (2, 3) and p[-1] == "0" and p[0] != "0" and int(p) <= 400 for p in parts):
            return True
    return False


def joined(line: str) -> str | None:
    """The digits of a line in which they stand apart one by one ("8 6 0 2 0": the drums of a counter). Longer groups are never joined: "100 160" are two
    labels of a dial."""
    words = line.split()
    single = sum(len(w) == 1 for w in words)
    if len(words) >= 3 and single >= len(words) - 1 and all(w.isdigit() and len(w) <= 2 for w in words):
        return "".join(words)
    return None


def numbers(text: str) -> list[tuple[str, float]]:
    """The odometer candidates of one reading: (digits, how much this reading of them counts)."""
    found = []
    for line in text.splitlines():
        line = line.strip(". ")
        whole = joined(line)
        for word in [*line.split(), *([whole] if whole else [])]:
            word = word.strip(".")
            factor = 1.0
            if "?" in word:
                continue
            if THOUSANDS.fullmatch(word):
                word = word.replace(".", "")  # "86.020": a decimal has one or two digits, never three
            if "." in word:
                head, _, tail = word.partition(".")
                if len(head) < 4 or len(tail) != 1:
                    continue  # a trip counter; an odometer that shows tenths has at least four digits before them
                word, factor = head, 0.5  # still more often a trip counter
            if not word.isdigit() or not 3 <= len(word) <= MAX_DIGITS or dial_run(word):
                continue
            if len(set(word)) == 1 and word[0] in "08":
                continue  # a ghost of all segments, or nothing
            if int(word) < MIN_VALUE and len(word) < 5:
                continue
            found.append((word, factor))
    return found


# ------------------------------------------------------------------ the vote


def _subsequence(short: str, long: str) -> bool:
    rest = iter(long)
    return all(char in rest for char in short)


@dataclass
class Number:
    """A number with everything that speaks for it."""

    digits: str
    score: float
    readings: dict[str, int]  # engine -> in how many different ways it read this number
    places: set
    unit: bool = False  # it stood right before its unit
    named: bool = False  # ... in two different views
    foreign: str | None = None  # the other unit, when the photo clearly shows it with this number (odometer_units)
    converted: int | None = None  # ... and the number in the unit of the app
    doubt: str | None = None  # the other unit was seen with it, but not clearly enough to convert

    @property
    def value(self) -> int:
        """The number as it stands on the photo."""
        return int(self.digits)

    @property
    def shown(self) -> int:
        """The number in the unit of the app: what is compared with the last reading and given to the person."""
        return self.value if self.converted is None else self.converted


@dataclass
class Vote:
    """The readings of one photo. ``engine``: "seg" (seven segments), "ocr" (Tesseract, digits only), "plain" (Tesseract, any letter allowed - it says
    "A21" where the other one says "421", and it sees units)."""

    reads: list = field(default_factory=list)  # (digits, place, engine, variant, weight)
    units: dict = field(default_factory=dict)  # digits -> the readings that saw a unit behind them
    decimals: set = field(default_factory=set)  # digits that were seen with a decimal point before their last one
    clocks: set = field(default_factory=set)  # digits (without leading zeros) that were seen with a colon: the time of day

    def named(self, digits: str) -> bool:
        """Two different views saw the unit behind the number: then round halves are no sign of two dials ("140 300 km")."""
        return len({place for place, _variant in self.units.get(digits, ())}) >= 2

    def add(self, text: str, place, engine: str, variant, weight: float) -> None:
        self.decimals.update(head + tail for head, tail in TENTHS.findall(text))
        self.clocks.update((hour + minute).lstrip("0") for hour, minute in CLOCK.findall(text))
        for digits, factor in numbers(text):
            self.reads.append((digits, place, engine, variant, weight * factor))

    def add_plain(self, text: str, place, variant) -> None:
        """A free reading of one row: only words that are a number on their own count ("A21" is none); a unit behind a number is a strong clue."""
        words = [w.strip("\"'.,:;|*()[]{}<>_-=~©®°!") for w in text.split()]
        for number, word in enumerate(words):
            match = re.fullmatch(r"(\d{3,7}(?:\.\d)?)(km|mi|mls|Km|KM)?", word)
            if not match:
                continue
            if match.group(2) or (number + 1 < len(words) and words[number + 1].lower() in ("km", "mi", "mls", "miles")):
                self.units.setdefault(match.group(1).partition(".")[0], set()).add((place, variant))
            self.add(match.group(1), place, "plain", variant, 0.6)

    def add_page(self, text: str, view: str) -> None:
        """A free reading of a whole view (the first, cheap look): the numbers, and those that stand before their unit."""
        place = f"page-{view}"
        self.clocks.update((hour + minute).lstrip("0") for hour, minute in CLOCK.findall(text))
        for digits in set(_labelled(text)):
            self.units.setdefault(digits, set()).add((place, view))
            self.reads.append((digits, place, "plain", (view, "unit"), 0.9))
        for line in text.splitlines():
            self.add(" ".join(w for w in line.split() if not re.search(r"[^\d.]", w)), place, "ocr", view, 0.5)

    def ranked(self, order: dict) -> list[Number]:
        """All numbers, the best first. ``order``: place -> its rank by shape (0 is the best); the views of the first look are not in it.

        The same place read many ways counts with diminishing weight."""
        by: dict[str, dict] = {}
        for digits, place, engine, variant, weight in self.reads:
            got = by.setdefault(digits, {}).setdefault(engine, {})
            got[variant, place] = max(weight, got.get((variant, place), 0))
        out: dict[str, Number] = {}
        for digits, engines in by.items():
            score = 0.0
            parts = []
            for got in engines.values():
                part = sum(w * 0.75**i for i, w in enumerate(sorted(got.values(), reverse=True)))
                parts.append(part)
                score += part
            places = {place for got in engines.values() for _variant, place in got}
            if "seg" in engines and len(engines) > 1 and min(parts) > 0.5:
                score *= 1.35  # two different ways of reading agree
            score *= {3: 0.45, 4: 0.75, 5: 1.1, 6: 1.3, 7: 0.7}[len(digits)]
            if len(set(digits)) == 1 and digits[0] == "1":
                score *= 0.6  # stripes and tick marks look like ones
            if len(digits) <= 4 and int(digits) % 10 == 0 and (int(digits) <= 400 or int(digits) == 1000):
                score *= 0.15  # the numbers on the dials ("x1000")
            if digits.lstrip("0") in self.clocks:
                score *= 0.2
            elif len(digits) == 4 and digits[0] == "0":
                score *= 0.4  # "0915": the clock without its colon (an odometer fills its leading zeros to six places)
            if digits in self.units:
                score *= 1.4
            if digits in self.decimals:
                score *= 0.35
            if dial_pair(digits) and not self.named(digits):
                score *= 0.35
            rank = min((order.get(place, 0) for place in places), default=99)
            score *= 1.15 if rank < 4 else 1.0 if rank < 12 else 0.85
            out[digits] = Number(digits, score, {e: len(g) for e, g in engines.items()}, places, digits in self.units, self.named(digits))
        # a shorter reading that is a part of a longer one (a digit got lost) supports the longer one
        parts_of_longer = set()
        for longer, a in out.items():
            for shorter, b in out.items():
                part = 0 < len(longer) - len(shorter) <= 2 and len(shorter) >= 3 and _subsequence(shorter, longer)
                if part and a.places & b.places and a.score > max(0.6, 0.55 * b.score):
                    a.score += 0.25 * min(b.score, a.score)
                    parts_of_longer.add(shorter)
        for digits in parts_of_longer:
            out[digits].score *= 0.55
        return sorted(out.values(), key=lambda n: (-n.score, -len(n.digits)))


def sure(top: Number, everything: list[Number], last: int | None) -> bool:
    """May the best plausible number be filled in without asking? It was read several times, far more often than anything else."""
    digits, size = top.digits, len(top.digits)
    seg = top.readings.get("seg", 0)
    plain = top.readings.get("plain", 0)
    ocr = top.readings.get("ocr", 0) + plain
    if (dial_pair(digits.lstrip("0")) and not top.named) or (size == 4 and digits[0] == "0") or (size == 7 and not (seg and ocr)):
        return False  # a dial, a clock
    if size == 4 and ((not seg and not plain) or (digits.endswith("00") and not seg)):
        return False  # "x1000", a sticker or a plate that names a distance
    if size == 4 and not ocr and int(digits[:2]) < 24 and int(digits[2:]) < 60:
        return False  # could be the time of day
    if not seg and not plain:
        return False  # the digits-only reading alone turns letters and ticks into digits: a free reading has to agree
    if set(digits) <= {"1"} or (set(digits) <= {"0", "1"} and size < 5):
        return False  # stripes, tick marks
    if not (seg >= 3 or ocr >= 3 or (seg and ocr)):
        return False
    for other in everything:
        if other.digits == digits:
            continue
        differs = len(other.digits) == size and sum(a != b for a, b in zip(other.digits, digits, strict=True))
        if differs == 1 and other.score > (0.7 if seg >= 4 and "seg" not in other.readings else 0.45) * top.score:
            return False  # one digit is in doubt
        if other.digits == digits[:-1] and other.places & top.places and sum(other.readings.values()) >= seg + ocr:
            return False  # the same place was often read without the last digit: a drum that is just turning
        longer_here = len(other.digits) == size + 1 and other.places & top.places and _subsequence(digits, other.digits)
        if longer_here and other.score > 0.4 * top.score:
            return False  # the same place was also read with one digit more, all these among them: one may have been lost
        if digits[0] == "1" and other.digits[0] == "0" and other.digits.lstrip("0") == digits[1:] and other.score > 0.45 * top.score:
            return False  # "002385" and "12385": the right half of a zero that was cut off looks like a 1
    # rivals: not stripes, not a dial, not a time of day with its leading zero
    rivals = [
        n
        for n in everything
        if n.digits != digits
        and plausible(n.shown, last)
        and set(n.digits) != {"1"}
        and not dial_pair(n.digits.lstrip("0"))
        and not (len(n.digits) == 4 and n.digits[0] == "0")
    ]
    longer = max((n.score for n in rivals if len(n.digits) >= size - 1), default=0.0)  # rivals that could be an odometer as well
    shorter = max((n.score for n in rivals if len(n.digits) < size - 1), default=0.0)  # a clock, a trip counter, a dial number
    lead = top.score / longer if longer else 9.0
    lead_short = top.score / shorter if shorter else 9.0
    if last is not None:  # a number right after the last reading is far less likely to be chance
        return top.score >= 1.2 and lead >= 1.3
    if size >= 5:
        return top.score >= 1.8 and lead >= 1.7 and lead_short >= 1.2
    if size == 4:
        return top.score >= 2.6 and lead >= 2.5 and lead_short >= 1.5
    return False
