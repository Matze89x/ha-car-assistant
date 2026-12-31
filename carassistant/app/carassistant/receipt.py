"""Read a fuel receipt from a photo: text recognition on this server (Tesseract), then a parser that picks the refuel out of the text.

Nothing leaves the server: the photo is cleaned up, read and thrown away (it is never stored), and no online service is asked. The result only
*fills in* the form of a new refuel; the person looks at it and saves. When Tesseract is not installed the feature is simply not offered.

``parse`` works on plain text, so it can be tested without a photo. It looks for the amount, the price per litre and the total, and checks
that ``amount x price = total`` (to the cent): with that check a misread digit is found and a missing value is calculated.
"""

from __future__ import annotations

import contextlib
import difflib
import functools
import gzip
import hashlib
import io
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import date, timedelta
from itertools import product

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 40_000_000
TIMEOUT = 45
WIDE = 1.25  # a photo this much wider than high may be a receipt that lies on its side: it is probed before it is read
SCAN_BUDGET = 25.0  # seconds a receipt may spend on EXTRA tries after its first reading (the best reading so far counts when it is over)
_one_at_a_time = threading.Semaphore(1)  # a small device reads one photo at a time
_langs: list[str] | None = None  # the language data of Tesseract that is installed (German and English first)
# language of the app (or country of the installation) -> the data Tesseract needs to read receipts of that country
LOCAL = {"pl": "pol", "fr": "fra"}
_memo: dict[tuple[bytes, int, bool], str] | None = (
    None  # the texts of the photo that is being read now (only while ``remembering`` is open)
)
WORKERS = max(
    1, min(4, os.cpu_count() or 1)
)  # readings of one photo that may run at the same time (one Tesseract process each); on one core: one after the other
runs = 0  # how many times Tesseract really ran (the bench counts them: the fewer the better, the answers must stay the same)


@contextlib.contextmanager
def remembering():
    """While a photo is read (inside ``_one_at_a_time``): a view that was read before is not read again. Tesseract gives the same text for the same picture and
    the same options, so the answer is the same - only the minute of work is saved (the second round of tries often asks for views the first round has read)."""
    global _memo
    _memo = {}
    try:
        yield
    finally:
        _memo = None


def ahead[T, R](items: list[T], work: Callable[[T], R], workers: int | None = None, until: float | None = None) -> Iterator[R]:
    """``work(item)`` for every item - the results come in the order of the items, and the next ones are already being made while the caller looks at one (at most
    ``WORKERS`` at a time). The caller that stops early (the reading is good enough) leaves the rest unread: it is cancelled when it has not begun. With one worker (one core) it
    is an ordinary loop: nothing is made before it is asked for. After ``until`` (a ``time.monotonic()`` time: the end of the budget) no further reading is begun. The
    answers are those of the loop - only the waiting is shorter."""
    workers = min(WORKERS if workers is None else workers, len(items))
    if workers <= 1:
        for item in items:
            yield work(item)
        return
    pool = ThreadPoolExecutor(workers)
    pending: list[Future] = []
    try:
        for index in range(len(items) + workers):
            if index < len(items) and (until is None or time.monotonic() <= until):
                pending.append(pool.submit(work, items[index]))
            if index >= workers - 1 and pending:
                yield pending.pop(0).result()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


FIELDS = (
    "date",
    "amount",
    "price_per_unit",
    "price_total",
    "station",
    "notes",
    "odometer",
)  # what a receipt can fill in, in the order of the form
# the odometer, when the station printed it (typed at the pump, fleet and company cards): "KM-Stand: 86020", "Kilometerstand 86.020", "Odometer 86020"
ODOMETER_LABEL = re.compile(
    r"\b(?:km[\s.\-]*sta[a-z]{1,2}|kilometer[\s.\-]*sta[a-z]{1,2}|tachostand|odometer|mileage|fzg\.?[\s\-]*km|kilom[eé]trage|compteur|przebieg|chilometraggio|kilometraje|od[oó]metro)\b[\s.:=]*(\d{1,3}(?:[ .,'’]\d{3})+|\d{3,7})(?!\d)",
    re.I,
)

NUMBER = re.compile(r"(?<![\d.,])(\d{1,4})[.,](\d{1,3})(?![\d])")
LITRE_LABEL = re.compile(
    r"\b(menge|liter|litre|volumen|volume|quantity|qty|zapfmenge|getankt|kraftstoffmenge|kwh|ilo[śs][ćc]|litry|litr[óo]w|tankowanie)\b",
    re.I,
)
PRICE_LABEL = re.compile(
    r"(preis|price|literpreis|prix|/\s*l\b|/\s*ltr|/\s*liter|je\s*liter|pro\s*liter|eur\s*/|€\s*/|\bcena\b|z[łl]\s*/|pln\s*/|za\s+litr|[x×*]\s*\d+[.,]\d{2}\b)",
    re.I,
)
TOTAL_LABEL = re.compile(
    r"\b(summe|gesamt|gesamtbetrag|betrag|endbetrag|zahlbetrag|zu\s+zahlen|total|brutto|amount|sum|bar|ec|karte|visa|mastercard|razem|suma|do\s+zap[łl]aty|warto[śs][ćc]|nale[żz]no[śs][ćc]|got[óo]wka|karta|sprzeda[żz](?=\s*:(?!\s*\d+[.,]\d+\s*(?:l|ltr|litr\w*|dm3)\b)))\b",
    re.I,
)
SALE_LABEL = re.compile(
    r"\bsprzeda[żz]\s*:(?!\s*\d+[.,]\d+\s*(?:l|ltr|litr\w*|dm3)\b)", re.I
)  # the sale of a card slip, not a line in litres
# a balance or the change: what stands behind the word is not the sum (the sum may stand before it on the same line)
CHANGE = re.compile(r"\b(?:dost[eę]pn\w*|[śs]rodki|saldo|reszta|r(?:ü|ue?)ckgeld)\b.*", re.I)
SKIP_LINE = re.compile(
    r"\b(mwst|ust|steuer|netto|tax|vat|tel|fax|kundenkarte|punkte|bonus|iban|bic|kennzeichen|ptu|nip|regon|punkty|lojalno[śs][ćc]|podatek|fiskalny)\b",
    re.I,
)

BRANDS = (
    ("Aral", r"aral"),
    ("Shell", r"shell"),
    ("Esso", r"esso"),
    ("JET", r"jet\s*tankstelle|\bjet\b"),
    ("TotalEnergies", r"total\s*energies|\btotal\s+(?:tank|station|service|access|marketing)"),
    ("HEM", r"\bhem\b"),
    ("OMV", r"\bomv\b"),
    ("Avia", r"\bavia\b"),
    ("BP", r"\bbp\b"),
    ("star", r"\bstar\s+tankstelle|\bstar\b"),
    ("Eni", r"\beni\b|agip"),
    ("Orlen", r"orlen"),
    ("Lotos", r"\blotos\b"),
    ("Moya", r"\bmoya\b"),
    ("Amic", r"\bamic\b"),
    ("Bliska", r"\bbliska\b"),
    ("Tamoil", r"tamoil"),
    ("Hoyer", r"hoyer"),
    ("Sprint", r"\bsprint\b"),
    ("bft", r"\bbft\b"),
    ("Q1", r"\bq1\b"),
    ("Westfalen", r"westfalen"),
    ("Allguth", r"allguth"),
    ("Classic", r"\bclassic\s+tank"),
    ("Raiffeisen", r"raiffeisen"),
    ("Roth", r"\broth\b"),
    ("Markant", r"markant"),
    ("Supol", r"supol"),
    ("Turmöl", r"turm\s*[oö]l"),
    ("Genol", r"genol"),
    ("Avanti", r"avanti"),
    ("Migrol", r"migrol"),
    ("Agrola", r"agrola"),
    ("Coop", r"coop\s*pronto"),
    ("Repsol", r"repsol"),
    ("Cepsa", r"cepsa"),
    ("Galp", r"\bgalp\b"),
    ("Circle K", r"circle\s*k"),
    ("Statoil", r"statoil"),
    ("Gulf", r"\bgulf\b"),
    ("Texaco", r"texaco"),
    ("Lukoil", r"lukoil"),
    ("MOL", r"\bmol\b"),
)
PRODUCTS = (
    ("Super E10", r"super\s*e\s*1\s*[0oO@°]|\be\s*1\s*[0oO@°]\b|sans\s*plomb\s*98?\s*e10"),
    ("Super E5", r"super\s*e\s*5|\be5\b"),
    ("Super Plus", r"super\s*plus"),
    ("V-Power Diesel", r"v-?power\s*diesel|ultimate\s*diesel|diesel\s*ultimate"),
    ("V-Power", r"v-?power|ultimate\s*(?:95|100)|ultimate|verva\s*(?:95|98|100)?"),
    ("Premium Diesel", r"premium\s*diesel|diesel\s*premium|excellium|aral\s*ultimate|verva\s*on|efecta\s*(?:diesel|on)"),
    ("Diesel", r"diesel|\bdsl\b|gazole|gasoil|gas[oó]leo|olej\s*nap[eę]dowy|ekodiesel"),
    ("Super", r"\bsuper\b|benzin|unleaded|sans\s*plomb|gasolina|benzyna|\bsp\s*9[58]\b|\b95\b|\bpb\s*9[58]\b|\be\s*9[58]\b"),
    ("Autogas", r"autogas|\blpg\b"),
    ("Erdgas", r"erdgas|\bcng\b"),
    ("Strom", r"\bkwh\b|ladevorgang|charging"),
)
ZLOTY = re.compile(r"\bpln\b|\bz[łl]\b", re.I)  # a receipt in zloty
# "ON" (olej napędowy) is Diesel on a Polish receipt only: in English "on" is a word of every receipt ("Printed on 2026-12-01")
POLISH_PRODUCTS = {"Diesel": r"\bon\b"}
# the first line of a receipt is taken as the name of the station only when it names a business (it may just as well be the name of the person who runs it)
BUSINESS_WORD = re.compile(
    r"tank|station|autohof|fuel|energie|energy|\boil\b|\böl\b|mineral|service|garage|raststätte|raststaette|rasthof|markt|\bshop\b|center|centre|gmbh|\bkg\b|\bag\b|\bohg\b|\be\.?\s?k\b|stacja|paliw|sp\.?\s?z\s?o\.?\s?o",
    re.I,
)
NOT_A_NAME = re.compile(
    r"^(kassenbon|beleg|rechnung|quittung|tankbeleg|tank\s*quittung|kundenbeleg|kundenquittung|tax\s+invoice|receipt|invoice|danke|vielen dank|paragon|faktura|dow[óo]d\s+sprzeda[żz]y|dzi[ęe]kujemy)\b",
    re.I,
)


# the line that numbers the station ("Stacja Paliw nr 12 - Town"): the town on it is where the fuel was bought
# ("Paliv", "Paliiy": as the recognition reads it; never "paliwa" / "paliwo" - that is a pump line)
STATION_LINE = re.compile(
    r"(?:\bstac[jil]a(?:\s+pa[lt]\w{0,3})?|pal(?:iw|iv|iiy|in|ly|li|ie)\b)\s+n[rtec]\b\.?\s*\d+\b[\s\-=:~]*(.*)$", re.I
)
PUMP_LINE = re.compile(r"dystr|pistolet|stanowisko", re.I)
# two letters turn up in the noise of a photo: a brand like that counts in a shaken photo only where a receipt prints it as one
BRAND_IN_CONTEXT = re.compile(
    r"^[ \t]*bp(?:[ \t]+[^\W\d_]{2,}){0,3}[ \t]*$|\bbp[\s-]+(?:autohof|tankstelle|station|service|europa|polska|austria|deutschland|schweiz|stacja|shop|express|oil|tank\w*)\b"
    r"|\b(?:autohof|tankstelle|stacja(?:\s+paliw)?)[\s-]+bp\b",
    re.I | re.M,
)
COMPANY_FORM = re.compile(r"\bsp\.?\s?z\s?o\.?\s?o|\bs\.\s?a\.", re.I)


# ------------------------------------------------------------------ the text of a photo


def _binary() -> str | None:
    """The full path of Tesseract (a fixed program of this server, never anything that came with a request)."""
    return shutil.which("tesseract")


def available() -> bool:
    return _binary() is not None


def _local() -> str:
    """The extra language data the receipts of this installation need (``pol`` for a Polish app or a Polish installation), else ''."""
    from . import config, countries

    try:
        return LOCAL.get(config.language()) or LOCAL.get({"PL": "pl", "FR": "fr"}.get(countries.current(), "")) or ""
    except Exception:  # the settings are not readable (a start-up, a test without a database): German and English are enough
        return ""


def languages(local: bool = True) -> list[str]:
    """German and English when installed (one of them otherwise), and - for a Polish app or installation - Polish: the recognition is much better with
    the right language data, but every language added makes it slower, so only the ones this installation needs. ``local=False``: the certificate of a
    German registration (``registration.py``) is read with German and English only."""
    global _langs
    if _langs is None:
        try:
            out = subprocess.run([_binary() or "tesseract", "--list-langs"], capture_output=True, text=True, timeout=10, check=False).stdout  # noqa: S603
        except (OSError, subprocess.SubprocessError):
            out = ""
        have = {line.strip() for line in out.splitlines()[1:] if line.strip()}
        _langs = [x for x in ("deu", "eng", *LOCAL.values()) if x in have] or ([next(iter(sorted(have)))] if have else ["eng"])
    extra = _local() if local else ""
    base = [x for x in _langs if x not in LOCAL.values()]
    return [*base, extra] if extra in _langs and extra else base


def clean(data: bytes, target: int = 2000) -> bytes:
    """Upright, grey, with the contrast stretched and the size brought to what the recognition likes (``target`` pixels on the long side - a whole
    page of an invoice wants more than a narrow receipt). ValueError for anything that is no photo."""
    from PIL import Image, ImageOps, UnidentifiedImageError

    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as exc:
        raise ValueError("not an image") from exc
    img = ImageOps.exif_transpose(img).convert("L")
    img = ImageOps.autocontrast(img, cutoff=2)
    width = max(img.size)
    if width > target * 1.3 or width < target * 0.7:
        factor = target / width
        img = img.resize((max(1, round(img.width * factor)), max(1, round(img.height * factor))), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def skew(data: bytes) -> float:
    """How far a photo is turned: the angle (degrees, -14 ... 14) at which the lines of text are most clearly separate - the rows of a straight line of
    digits differ most from each other (the variance of the row means of the black-and-white middle of the photo). 0 when turning does not help clearly."""
    from PIL import Image, ImageOps, ImageStat

    img = Image.open(io.BytesIO(data)).convert("L")
    img.thumbnail((520, 520))
    w, h = img.size
    img = ImageOps.autocontrast(
        img.crop((int(w * 0.15), int(h * 0.25), int(w * 0.85), int(h * 0.95))), cutoff=2
    )  # the middle and lower part: digits, not dials or edges
    mean = ImageStat.Stat(img).mean[0]
    img = img.point(lambda v: 255 if v > mean else 0)
    fill = round(ImageStat.Stat(img).mean[0])

    def score(angle: float) -> float:
        turned = img.rotate(angle, resample=Image.BILINEAR, fillcolor=fill)
        return ImageStat.Stat(turned.resize((1, turned.height), Image.BOX)).var[0]

    base = score(0)
    best, best_score = 0.0, base
    for angle in range(-14, 15, 2):
        if angle and (s := score(angle)) > best_score:
            best, best_score = float(angle), s
    for angle in (best - 1, best + 1):
        if best and (s := score(angle)) > best_score:
            best, best_score = angle, s
    return best if abs(best) >= 2 and best_score > base * 1.15 else 0.0


def deskew(data: bytes) -> bytes:
    """The photo turned back straight (when it is clearly crooked), else as it is."""
    angle = skew(data)
    if not angle:
        return data
    from PIL import Image, ImageStat

    img = Image.open(io.BytesIO(data)).convert("L")
    out = io.BytesIO()
    img.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=round(ImageStat.Stat(img).mean[0])).save(out, "PNG")
    return out.getvalue()


def lower(data: bytes, fraction: float = 0.5) -> bytes:
    """The lower part of a cleaned photo: the odometer of a car sits in the lower half of the cluster, away from the dial numbers."""
    from PIL import Image

    img = Image.open(io.BytesIO(data))
    top = min(max(int(img.height * (1 - fraction)), 0), img.height - 1)
    out = io.BytesIO()
    img.crop((0, top, img.width, img.height)).save(out, "PNG")
    return out.getvalue()


def inverted(data: bytes) -> bytes:
    """The same cleaned photo with light and dark swapped (a cluster shows light digits on dark: the recognition prefers dark on light)."""
    from PIL import Image, ImageOps

    img = ImageOps.invert(Image.open(io.BytesIO(data)).convert("L"))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def variant(data: bytes, kind: str) -> bytes:
    """Another view of a cleaned photo for a second try: ``sharp`` (a soft photo: bigger and sharper), ``bin`` (faded thermal paper: black and white),
    ``left`` / ``right`` (a receipt held a little crooked: turned back by 5 and 10 degrees)."""
    from PIL import Image, ImageFilter, ImageOps

    img = Image.open(io.BytesIO(data)).convert("L")
    if kind == "sharp":
        img = img.resize((round(img.width * 1.5), round(img.height * 1.5)), Image.LANCZOS).filter(
            ImageFilter.UnsharpMask(radius=3, percent=220, threshold=2)
        )
    elif kind == "bin":
        img = ImageOps.autocontrast(img, cutoff=8).point(lambda v: 255 if v > 150 else 0)
    elif kind.startswith(("left", "right")):
        angle = {"left": 5, "right": -5, "left2": 10, "right2": -10}[kind]
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=255)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


OSD_SIDE = 1400  # pixels: the picture for the orientation probe is made this small (measured on the certificate: sure and right at this size, 0.3 s)
OSD_CONFIDENCE = 4.0  # Tesseract's own measure of how sure the orientation is; below it the probe says nothing
_osd: bool | None = None


def osd_installed() -> bool:
    """Is the language data for the orientation (``osd``) installed? Asked once; without it no probe is made and a page is turned the slow way."""
    global _osd
    if _osd is None:
        try:
            out = subprocess.run(  # noqa: S603 (a fixed program and fixed options)
                [_binary() or "tesseract", "--list-langs"], capture_output=True, text=True, timeout=10, check=False
            ).stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        _osd = "osd" in {line.strip() for line in out.splitlines()}
    return _osd


def osd_turn(img) -> int | None:
    """The cheap probe on a PIL picture: how far (0, 90, 180 or 270 degrees, clockwise) it has to be turned to stand upright, or None when it is not sure
    (or the language data is not installed). Tesseract's own orientation check (``--psm 0``) on the picture made smaller - about a third of a second, where
    one reading of a page lying the wrong way costs several seconds. It only decides which way is READ FIRST: a wrong answer costs a reading, never a wrong
    value, because the callers still try the other ways when the first one gives little."""
    if not osd_installed():
        return None
    small = img.copy()
    small.thumbnail((OSD_SIDE, OSD_SIDE))
    with tempfile.TemporaryDirectory(prefix="ca-osd-") as tmp:
        path = os.path.join(tmp, "o.png")
        small.save(path)
        try:
            run = subprocess.run(  # noqa: S603 (a fixed program, a file of our own and fixed options)
                [_binary() or "tesseract", path, "stdout", "--psm", "0", "-l", "osd"],
                capture_output=True,
                text=True,
                timeout=20,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
    found = {}
    for line in run.stdout.splitlines():
        key, _, value = line.partition(":")
        found[key.strip()] = value.strip()
    try:
        turn, confidence = int(found["Rotate"]), float(found["Orientation confidence"])
    except (KeyError, ValueError):
        return None
    return turn if turn in (0, 90, 180, 270) and confidence >= OSD_CONFIDENCE else None


def turned(data: bytes, clockwise: int) -> bytes:
    """A cleaned photo turned ``clockwise`` degrees (90, 180 or 270), as a PNG."""
    from PIL import Image

    img = Image.open(io.BytesIO(data)).rotate(-clockwise, expand=True)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def orientation(data: bytes) -> int | None:
    """The probe for a cleaned photo (see ``osd_turn``)."""
    from PIL import Image

    if not osd_installed():
        return None
    return osd_turn(Image.open(io.BytesIO(data)).convert("L"))


def read_text(data: bytes, psm: int = 6, digits: bool = False) -> str:
    """The text Tesseract finds in a cleaned photo ('' when it fails or takes too long); ``digits`` lets it answer with digits only."""
    key = (hashlib.blake2s(data, digest_size=16).digest(), psm, digits)
    if _memo is not None and key in _memo:
        return _memo[key]
    text = _run(data, psm, digits)
    if _memo is not None:
        _memo[key] = text
    return text


def _run(data: bytes, psm: int, digits: bool) -> str:
    global runs
    runs += 1
    with tempfile.TemporaryDirectory(prefix="ca-receipt-") as tmp:
        path = os.path.join(tmp, "r.png")
        with open(path, "wb") as fh:
            fh.write(data)
        env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
        try:
            run = subprocess.run(  # noqa: S603 (a fixed program, a file of our own and fixed options)
                [
                    _binary() or "tesseract",
                    path,
                    "stdout",
                    "-l",
                    "+".join(languages()),
                    "--psm",
                    str(psm),
                    "-c",
                    "tessedit_do_invert=0",  # the photos are cleaned to dark-on-light (views that need light-on-dark are inverted beforehand): no second try per line
                    *(["-c", "tessedit_char_whitelist=0123456789"] if digits else []),
                ],
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                env=env,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
    return run.stdout if run.returncode == 0 else ""


def _score(result: dict) -> int:
    """How much a reading is worth: the fields found; a lot more when amount x price = total holds (all three were read and fit); something more when a
    value was calculated from the other two (it fits by construction, but it was not read) - that still beats three values that do not fit together."""
    bonus = 8 if result["checked"] else (5 if result["derived"] else 0)
    return len(result["found"]) + bonus - 2 * len(result["derived"])


def _good(result: dict) -> bool:
    return result["checked"] and not result["derived"] and len(result["found"]) >= 5 and bool(result["date"])


def _poor(result: dict) -> bool:
    """A reading that is hardly one: a page lying the wrong way gives gibberish, and so does a photo that is too bad to read."""
    return len(result["found"]) < 3 and not result["checked"]


def _wide(data: bytes) -> bool:
    from PIL import Image

    width, height = Image.open(io.BytesIO(data)).size
    return width > height * WIDE


def _partial(best: dict) -> dict:
    """What a reading says so far, for a job that is still running: the fields, but no odometer (one reading of the digits is not trusted: it is voted on at the end)."""
    out = dict(best, odometer=None)
    out["found"] = [k for k in FIELDS if out.get(k)]
    return out


MONEY = ("price_total", "amount", "price_per_unit")
STATION_KEYS = ("station", "station_ok", "station_own", "brand", "brand_clear", "town")


def _fill_missing(best: dict, views: list[tuple[str | None, dict]]) -> None:
    """A number that another view of the same photo read is not thrown away just because that view was worse on the whole (a shadow across a
    receipt: one view reads its head, another one its sum). ``views`` are ``(which picture, its reading)``: the same picture read twice counts once.
    What most pictures say wins, a tie says nothing. Two pictures must agree - only a sum behind a word that names it is taken from one (unless a
    view read that very figure as the quantity). A number the best view has stays, unless it does not fit the others and at least two pictures, and
    more than for it, read another one. When the three numbers would be there and do not fit (amount x price = total), none of the new ones is taken."""
    found = {}
    for key in MONEY:
        if best[key] and best["checked"]:
            continue
        pictures = {(kind, r[key]) for kind, r in views if r[key] and key not in r["derived"]}
        counted = Counter(value for _kind, value in pictures)
        votes = counted.most_common(2)
        if not votes or (len(votes) > 1 and votes[1][1] == votes[0][1]):
            continue
        value, count = votes[0]
        if best[key]:
            labelled = (
                key != "price_total" or not best["total_labelled"] or any(r[key] == value and r["total_labelled"] for _kind, r in views)
            )
            if value != best[key] and count >= 2 and count > counted.get(best[key], 0) and labelled:
                found[key] = value
            continue
        lone = (
            key == "price_total"
            and any(r[key] == value and r["total_labelled"] for _kind, r in views)
            and not any(r["amount"] == value for _kind, r in views)
        )
        if count >= 2 or lone:
            found[key] = value
    if not found:
        return
    if any(best[k] for k in found):  # a number is replaced: what had been worked out from it goes with it (the form works it out again)
        for key in best["derived"]:
            best[key] = None
        best["derived"] = []
    trial = {**{k: best[k] for k in MONEY}, **found}
    if all(trial.values()):
        if not _fits(trial["amount"], trial["price_per_unit"], trial["price_total"]):
            return
        best["checked"] = not best["derived"]
    best.update(found)


def _vote_station(best: dict, views: list[tuple[str | None, dict]]) -> None:
    """The brand most pictures show and the town from the line of the station (else the town the best reading has). Two letters that stand in no view
    the way a receipt prints a brand are noise of a shaken photo."""
    brands = Counter(brand for _kind, brand in {(kind, r["brand"]) for kind, r in views if r["brand"]})
    if not brands:
        return
    brand = max(brands, key=lambda b: (brands[b], b == best["brand"], len(b)))
    own = Counter(r["town"] for _kind, r in views if r["station_own"] and r["town"])
    town = own.most_common(1)[0][0] if own else best["town"]
    noise = brand == "BP" and len(views) > 2 and not any(r["brand"] == brand and r["brand_clear"] for _kind, r in views)
    if noise and best["brand"] != brand:
        return
    if not best["brand"] and best["station"] and best["station_ok"] and brands[brand] < 2:
        return
    if noise:
        brand = ""
    elif brand == best["brand"] and town == best["town"]:
        return
    best["station"] = (f"{brand} {town}" if brand and town and town.lower() not in brand.lower() else brand or town)[:80]
    best["station_ok"], best["brand"], best["town"] = bool(brand and town), brand, town


def _station_rank(result: dict) -> tuple[bool, bool, bool]:
    """Which of two readings names the station better: the town from the line of the station itself, then a station read in full, then any."""
    name = bool(result["station"])
    return result["station_own"], name and result["station_ok"], name


def scan(data: bytes, today: date | None = None, progress=None) -> dict:
    """A photo -> the fields of a refuel. ValueError for a file that is no photo; an empty result (``found == []``) when nothing could be read.

    One reading first. When it is not complete and does not add up (amount x price = total), more tries follow with another page layout, a sharper
    and bigger copy, black and white (faded thermal paper) and the photo turned back a little (a crooked receipt); the best reading wins and
    what only another try found (date, product, odometer) is added.

    A receipt is usually held upright (tall and narrow) and read as it is. A photo that is WIDER than high, or one that gave next to nothing, may lie on its
    side or upside down: the cheap orientation probe (``osd_turn``) says which way to turn it, and without a sure answer the other ways are read too (the
    full fallback). ``progress(phase, partial)`` (optional) is called after every reading with ``"checking"`` and what is known so far (a job shows it)."""
    if len(data) > MAX_BYTES:
        raise ValueError("too large")
    base = clean(data)
    cleaned = deskew(base)
    seen: dict[int, int] = {}  # odometer readings found and how many readings found each

    def note(result: dict) -> dict:
        if result["odometer"]:
            seen[result["odometer"]] = seen.get(result["odometer"], 0) + 1
        return result

    with _one_at_a_time, remembering():
        deadline = time.monotonic() + SCAN_BUDGET
        probed = False
        if _wide(base):  # a photo that is wider than high may lie on its side: the probe is asked before the first reading
            probed, turn = True, orientation(base)
            if turn:
                base = turned(base, turn)
                cleaned = deskew(base)
        best = note(parse(read_text(cleaned, 6), today))
        if _poor(best):  # next to nothing: perhaps the photo is turned
            ways = [270, 90, 180]  # the full fallback, when the probe is not sure
            if not probed:  # (a tall photo is only probed when it gave nothing)
                turn = orientation(base)
                ways = [turn] if turn is not None else ways
            for clockwise in ways:
                if clockwise == 0 or time.monotonic() > deadline:
                    continue
                other_base = turned(base, clockwise)
                other_clean = deskew(other_base)
                other = note(parse(read_text(other_clean, 6), today))
                if _score(other) > _score(best):
                    best, base, cleaned = other, other_base, other_clean
                if not _poor(best):
                    break
        if progress:
            progress("checking", _partial(best))
        views = [(None, best)]  # (which picture, its reading) of every view: what only one of them found is not lost
        if not _good(best):
            tries = ((None, 4), ("sharp", 6), ("bin", 6), ("left", 6), ("right", 6), ("left2", 6), ("right2", 6))
            texts = ahead(  # (the next views are read while this one is judged)
                tries, lambda way: read_text(cleaned if way[0] is None else variant(cleaned, way[0]), way[1]), until=deadline
            )
            for text, (kind, _psm) in zip(texts, tries, strict=False):
                if time.monotonic() > deadline:
                    break
                other = note(parse(text, today))
                views.append((kind, other))
                better, worse = (other, best) if _score(other) > _score(best) else (best, other)
                for key in ("date", "notes"):  # what only the other reading found is kept
                    if not better[key] and worse[key]:
                        better[key] = worse[key]
                if _station_rank(worse) > _station_rank(better):  # a station only the other reading found, or one read better
                    better.update({k: worse[k] for k in STATION_KEYS})
                best = better
                if progress:
                    progress("checking", _partial(best))
                if _good(best):
                    break
        _fill_missing(best, views)
        if not best[
            "station_ok"
        ]:  # the station is only half read (a brand, a word that is no place): a few other views of the photo are tried for it
            again = [("sharp", 6), ("bin", 6), (None, 4)]
            for text, (kind, _psm) in zip(
                ahead(again, lambda way: read_text(cleaned if way[0] is None else variant(cleaned, way[0]), way[1]), until=deadline),
                again,
                strict=False,
            ):
                if time.monotonic() > deadline:
                    break
                other = parse(text, today)
                views.append((kind, other))
                if other["station"] and other["station_ok"]:
                    best.update({k: other[k] for k in STATION_KEYS})
                    break
        _vote_station(best, views)
        # one digit wrong in a kilometre figure would go unnoticed (a 0 read as a 9): a figure that was found is read once more in other views, and the
        # digits are voted on position by position; a figure that does not come out the same in at least two readings is not offered
        if seen:
            views = [(None, 4), ("sharp", 6), ("bin", 6), ("left", 6), ("right", 6)]
            for text in ahead(
                views, lambda way: read_text(cleaned if way[0] is None else variant(cleaned, way[0]), way[1]), until=deadline
            ):
                if max(seen.values()) >= 3 or sum(seen.values()) >= 4 or time.monotonic() > deadline:
                    break
                note(parse(text, today))
    forget_places()
    best["odometer"] = _vote_odometer(seen)
    best["found"] = [k for k in FIELDS if best.get(k)]
    return best


def _vote_odometer(seen: dict[int, int]) -> int | None:
    """The odometer the readings agree on: the figure found most often, with every digit decided by the vote of the figures of the same length that differ from it in at most
    one place. A figure found only once is not trusted (None)."""
    if not seen:
        return None
    top = max(seen.items(), key=lambda kv: (kv[1], len(str(kv[0])), kv[0]))[0]
    group = {
        n: c for n, c in seen.items() if len(str(n)) == len(str(top)) and sum(a != b for a, b in zip(str(n), str(top), strict=True)) <= 1
    }
    digits = []
    for pos in range(len(str(top))):
        votes: dict[str, int] = {}
        for n, c in group.items():
            votes[str(n)[pos]] = votes.get(str(n)[pos], 0) + c
        digits.append(max(votes.items(), key=lambda kv: (kv[1], kv[0] == str(top)[pos]))[0])
    value = int("".join(digits))
    return value if sum(group.values()) >= 2 else None


def scan_pdf(data: bytes, today: date | None = None, progress=None) -> dict:
    """A receipt that is a PDF (from a fuel app, an e-mail, a scanner): the text of the file, else the picture on its page. Never raises: an unreadable
    file is an empty result (``found == []``)."""
    from . import invoice

    best = None
    try:
        texts = invoice.pdf_texts(data)
    except Exception:
        texts = []
    for text in texts:
        if text and text.strip():
            got = parse(text, today)
            if best is None or _score(got) > _score(best):
                best = got
    if best is None or len(best["found"]) < 3:  # a scan has no text, only a picture per page
        try:
            pictures = invoice.pdf_pictures(data, pages=2, limit=2)
        except Exception:
            pictures = []
        for picture in pictures:
            try:
                got = scan(picture, today, progress)
            except ValueError:
                continue
            if best is None or _score(got) > _score(best):
                best = got
    forget_places()
    return best or parse("", today)


def scan_file(data: bytes, today: date | None = None, progress=None) -> dict:
    """A photo or a PDF -> the fields of a refuel. ValueError for a file that is neither. ``progress`` as in ``scan``."""
    if data[:5] == b"%PDF-":
        if len(data) > MAX_BYTES:
            raise ValueError("too large")
        return scan_pdf(data, today, progress) if progress else scan_pdf(data, today)
    return scan(data, today, progress) if progress else scan(data, today)


# ------------------------------------------------------------------ the text of a receipt


def _num(token: str) -> float:
    return float(token.replace(",", "."))


def _numbers(line: str) -> list[tuple[float, int]]:
    """Every decimal number of a line with the number of its decimals (1,789 has three, 81,12 two)."""
    return [(_num(f"{a}.{b}"), len(b)) for a, b in NUMBER.findall(line)]


def _clean_text(text: str) -> list[str]:
    fixed = []
    for raw in text.replace("\r", "").split("\n"):
        line = re.sub(r"[‐‑–—−]", "-", raw.strip())  # an en or em dash is a hyphen (EC—Karte, V—Power)
        if not line:
            continue
        # frequent misreadings inside a number: a letter O for a zero, l / I for a one, a space or a dot as the decimal comma
        line = re.sub(r"(?<=\d)[Oo](?=\d)|(?<=\d)[Oo](?=[.,]\d)|(?<=[.,])[Oo](?=\d)", "0", line)
        line = re.sub(r"(?<=\d)[lI](?=[.,]\d)|(?<=[.,]\d)[lI](?=\d)", "1", line)
        line = re.sub(r"(\d)\s+[,.]\s*(\d)", r"\1,\2", line)
        fixed.append(line)
    return fixed


def _dates(lines: list[str], today: date) -> str | None:
    found: list[tuple[int, date]] = []
    for line in lines:
        for m in re.finditer(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)|(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})(?!\d)", line):
            try:
                if m.group(1):
                    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                else:
                    year = int(m.group(6))
                    d = date(year + 2000 if year < 100 else year, int(m.group(5)), int(m.group(4)))
            except ValueError:
                continue
            if date(2000, 1, 1) <= d <= today + timedelta(days=1):
                found.append((0 if re.search(r"datum|date|am\b|data\b", line, re.I) else 1, d))
    return min(found, key=lambda x: x[0])[1].isoformat() if found else None


_ZIP_TOWN = re.compile(
    r"(?<!\d)(?:\d{4,5}|\d{2}-\d{3})\s+([A-ZÄÖÜĄĆĘŁŃÓŚŹŻ][A-Za-zÄÖÜäöüßąćęłńóśźżĄĆĘŁŃÓŚŹŻ.\-]*(?:\s+[A-Za-zÄÖÜäöüßąćęłńóśźżĄĆĘŁŃÓŚŹŻ.\-:]+){0,3})"
)
_SMALL_WORDS = {"am", "an", "im", "in", "ob", "bei", "der", "die", "den", "vor", "auf", "bad", "st", "sankt", "le", "la", "de", "du", "el"}


def _norm(text: str) -> str:
    """A name by its plain letters: no case, no accents (``ß`` is ``ss``), nothing but a-z - how a misread name is compared with a real one."""
    folded = unicodedata.normalize("NFKD", text.replace("ß", "ss").replace("ẞ", "ss")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", folded.lower())


@functools.lru_cache(maxsize=1)
def _places() -> tuple[dict[str, str], dict[tuple[str, int], list[str]]]:
    """The places of the world with more than 1,000 inhabitants that the app brings for the names of trips (citydb.py), offline: ``{plain letters:
    the name as it is written}`` (the German name too) and the same names sorted by first letter and length, so that a misread name is only compared
    with a few hundred names. About a second and 20 MB - ``forget_places`` lets go of it once a photo is read."""
    from . import citydb

    names: dict[str, str] = {}
    try:
        with gzip.open(citydb.DATA, "rt", encoding="utf-8") as fh:
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                for name in {parts[0], parts[4] if len(parts) > 4 else ""}:
                    key = _norm(name)
                    if len(key) >= 3:
                        names.setdefault(key, name)
    except OSError:
        pass
    buckets: dict[tuple[str, int], list[str]] = {}
    for key in names:
        buckets.setdefault((key[0], len(key)), []).append(key)
    return names, buckets


def forget_places() -> None:
    _places.cache_clear()


def _place(words: str) -> str:
    """The place that some words stand for: the name as it is written when they are one, the place that a reading one or two letters off stands for
    (``Friedrichshafcn`` is Friedrichshafen), else ``''`` - a short name must be exact, a reading that is no place at all (``Geshe``) is not one."""
    key = _norm(words)
    if len(key) < 4:
        return ""
    names, buckets = _places()
    if key in names:
        return names[key]
    if len(key) < 8:
        return ""
    longer = {
        names[k] for size in range(len(key) + 1, len(key) + 26) for k in buckets.get((key[0], size), ()) if k.startswith(key)
    }  # "Bad Homburg" begins "Bad Homburg vor der Höhe", "Mińsk Maz" begins "Mińsk Mazowiecki": it stands as written
    if longer:
        only = next(iter(longer)) if len(longer) == 1 else ""
        return only if only and len(_norm(only)) <= len(key) + 2 else words.strip()  # (only the last letters are missing)
    near = [k for size in range(len(key) - 2, len(key) + 3) for k in buckets.get((key[0], size), ())]
    hits = difflib.get_close_matches(key, near, n=2, cutoff=0.88)
    if len(hits) == 2 and difflib.SequenceMatcher(None, key, hits[0]).ratio() - difflib.SequenceMatcher(None, key, hits[1]).ratio() < 0.03:
        return ""  # two places are about as near: a guess is worse than no town
    return names[hits[0]] if hits else ""


def _town_words(raw: str) -> list[str]:
    """The words of a town after a postcode. A first word that is only a fragment (``Bj ldstoak ihe``) means the line was misread: no town. Words
    after the name that are fragments (two or three small letters) end it."""
    words: list[str] = []
    for token in raw.split():
        word = token.strip(" .,-:;")
        letters = re.sub(r"[^A-Za-zÄÖÜäöüßąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", "", word)
        small = word.lower().rstrip(".") in _SMALL_WORDS
        if not small and (len(letters) < 3 or (len(letters) == 3 and word.islower())):
            break
        words.append(word)
    return words


def _town(raw: str) -> str:
    """A town from the words after a postcode, but only one that is a real place (the longest name of one to three words)."""
    words = _town_words(raw)
    for size in (3, 2, 1):
        if len(words) >= size and (place := _place(" ".join(words[:size]))):
            return place
    return ""


def _joined_town(raw: str) -> str:
    """A town the recognition broke apart, "Czestocho! wa": the first two or three pieces put together, when that is nearly the name of a place."""
    words = raw.split()
    return next((place for size in (2, 3) if len(words) >= size and (place := _place(" ".join(words[:size])))), "")


def _station_line_town(rest: str) -> str:
    """The town behind the number of the station: before a comma or a street, without a brand name; a word with a house number is a street."""
    rest = re.split(r",|\bul\.", rest.strip(" .,;:/|()-"))[0]
    for _brand, pattern in (*BRANDS, ("", r"\bpolska\b|\bcaf[eé]\b")):
        rest = re.sub(pattern, " ", rest, flags=re.I)
    rest = rest.strip(" .,;:/|()-")
    if re.search(r"[^\W\d]\.?\s+\d+[A-Za-z]?\b", rest):
        return ""
    return _town(rest) or _joined_town(rest)


def _station(lines: list[str]) -> tuple[str, bool, bool, str, str]:
    """``(the station, whether it is complete, whether its town stood on the line of the station, the brand, the town)``: the brand and the town, the town only when it is
    a real place (or the same word on two lines of the address). A brand without a town is incomplete (``False``: the person is asked to complete it);
    the first line of a receipt that names no brand is taken as it is. Where a company prints its head office above a numbered station line, the
    addresses above that line are never taken for the station."""
    head = "\n".join(lines[:14])
    whole = "\n".join(lines)
    name = ""
    for brand, pattern in BRANDS:
        if re.search(pattern, head, re.I):
            name = brand
            break
    if not name:
        for brand, pattern in BRANDS[:12]:  # the well-known ones also when the name sits lower on the receipt
            if re.search(pattern, whole, re.I):
                name = brand
                break
    brand = name
    at, own, named, dashed, numbered = 0, "", False, False, False
    for index, line in enumerate(lines[:14]):
        if (m := STATION_LINE.search(line)) and not PUMP_LINE.search(line):
            at, own, numbered = index, _station_line_town(m.group(1)), True
            behind = re.sub(r"^\D*\d+", "", m.group(0))  # what follows the number of the station
            dashed = bool(re.match(r"\s*[-–=~,/:]\s*[^\W\d_]", behind))
            for _b, pattern in BRANDS:
                behind = re.sub(pattern, " ", behind, flags=re.I)
            behind = re.sub(r"\b(?:ul|al|os)\b\.?.*", "", behind, flags=re.I)
            named = bool(re.match(r"\s*[-–=~]\s*[^\W\d_]{2}", behind))  # "nr 12 - Town": a place is named, readable or not
            break
    # a company form above the numbered station line, and the station's own place or address at or below it: the addresses above are the head office
    head_office = any(COMPANY_FORM.search(line) for line in lines[:at]) and bool(
        own
        or named
        or any(_ZIP_TOWN.search(line) for line in lines[at:26])
        or any(re.search(r"\bul\.", line, re.I) for line in lines[at + 1 : 26])
    )
    known: dict[str, int] = {}  # real places
    plain: dict[str, int] = {}  # words that look like a town and stand on more than one line
    for line in lines[
        at if head_office else 0 : 26
    ]:  # the address of the station is printed more than once: the town that reads best (most often, then the longest) wins
        m = _ZIP_TOWN.search(line)
        if not m:
            continue
        if town := _town(m.group(1)):
            known[town] = known.get(town, 0) + 1
        elif words := _town_words(m.group(1)):
            first = words[0]
            if len(re.sub(r"[^A-Za-zÄÖÜäöüßąćęłńóśźżĄĆĘŁŃÓŚŹŻ]", "", first)) >= 5:
                plain[first] = plain.get(first, 0) + 1
    towns = known or {t: n for t, n in plain.items() if n >= 2}
    if own and not dashed and known and own not in known:
        own = ""  # a lone word behind the number that is not the town of the address: a street, a remark
    if own:  # cut short on the line of the station ("Ostrów Wlkp."): the address says it in full
        own = next((t for t in known if t != own and _norm(t).startswith(_norm(own))), own)
    town = own or (max(towns, key=lambda t: (towns[t], len(t))) if towns else "")
    if name and town and town.lower() not in name.lower():
        return f"{name} {town}"[:80], True, bool(own), brand, town
    if name:
        return name, bool(town), bool(own), brand, town
    above = lines[: min(at, 6) if numbered else 6]
    if numbered:
        # the line of the station was there, a brand was not: only a line above it that clearly names a business is taken (never a garbled one -
        # two letters like "ag" turn up in noise), and none when an address stands above (the head office); else the town alone, to be completed
        above = [line for line in above if COMPANY_FORM.search(line) or any(len(m.group(0)) >= 4 for m in BUSINESS_WORD.finditer(line))]
        if not above or (head_office and any(_ZIP_TOWN.search(line) or re.search(r"\b(?:ul|al)\.", line, re.I) for line in lines[:at])):
            return town, False, bool(own), "", town
    for line in above:
        letters = re.sub(r"[^A-Za-zÄÖÜäöüßąćęłńóśźżĄĆĘŁŃÓŚŹŻ ]", "", line).strip()
        if (
            len(letters) >= 4
            and not NOT_A_NAME.match(letters)
            and BUSINESS_WORD.search(letters)
            and len(letters.split()) <= 5
            and not re.search(r"\d{4,}", line)
        ):
            return letters[:60], True, False, "", ""
    return "", True, False, "", ""


def _product(lines: list[str]) -> str:
    text = "\n".join(lines)
    polish = bool(ZLOTY.search(text))
    for label, pattern in PRODUCTS:
        if re.search(pattern, text, re.I) or (polish and label in POLISH_PRODUCTS and re.search(POLISH_PRODUCTS[label], text, re.I)):
            return label
    return ""


def _odometer(lines: list[str]) -> int | None:
    """The odometer reading the station printed (only a labelled number: a receipt is full of other numbers), in kilometres."""
    for line in lines:
        m = ODOMETER_LABEL.search(re.sub(r"(?<=\d)[Oo](?=\d)", "0", line))
        if m:
            value = int(re.sub(r"\D", "", m.group(1)))
            if 100 <= value <= 9_999_999:
                return value
    return None


def _candidates(lines: list[str], price_max: float = 3.6, total_max: float = 500) -> tuple[list, list, list]:
    """Plausible amounts, prices per unit and totals: ``(value, weight)`` - the weight is higher when the line says what the number is. The limits of a
    price per litre and of a total are those of euros and francs; a receipt in zloty (a litre costs 5 to 8) has wider ones."""
    amounts: dict[float, int] = {}
    prices: dict[float, int] = {}
    totals: dict[float, int] = {}
    for line in lines:
        if SKIP_LINE.search(line) and not LITRE_LABEL.search(line):
            continue
        line = CHANGE.sub("", line)
        has_litre = bool(LITRE_LABEL.search(line)) or bool(re.search(r"\d\s*(l|ltr|liter|kwh)\b", line, re.I))
        has_price = bool(PRICE_LABEL.search(line))
        has_total = bool(TOTAL_LABEL.search(line)) or bool(re.search(r"(eur|€|pln|\bz[łl]\b)", line, re.I))
        for value, decimals in _numbers(line):
            if 2 <= decimals <= 3 and 2.0 <= value <= 160 and (decimals == 2 or has_litre):
                amounts[value] = max(amounts.get(value, 0), 3 if has_litre else 1)
            if 0.6 <= value <= price_max and (decimals == 3 or (decimals == 2 and (has_price or price_max > 3.6))):
                prices[value] = max(prices.get(value, 0), 3 if has_price else 1)
            if decimals == 2 and 3.0 <= value <= total_max:
                totals[value] = max(
                    totals.get(value, 0),
                    3
                    if re.search(r"(summe|gesamt|betrag|total|zu\s+zahlen|brutto|razem|suma|do\s+zap[łl]aty)", line, re.I)
                    else (2.5 if SALE_LABEL.search(line) else (2 if has_total else 1)),  # (a sale beats a figure with only a currency)
                )
    order = lambda d: sorted(d.items(), key=lambda kv: -kv[1])[:24]  # noqa: E731
    return order(amounts), order(prices), order(totals)


def _fits(amount: float, price: float, total: float) -> bool:
    """amount x price = total, to a cent or two."""
    err = abs(amount * price - total)
    return err <= 0.03 or err <= total * 0.0012


def _best_triple(amounts: list, prices: list, totals: list):
    """The amount, price and total that fit together (amount x price = total, to a cent or two); the labelled ones win."""
    best, best_score = None, 0.0
    for (a, wa), (p, wp), (t, wt) in product(amounts, prices, totals):
        if _fits(a, p, t):
            score = 10 + wa + wp + wt - abs(a * p - t) * 20
            if score > best_score:
                best, best_score = (a, p, t), score
    return best


def _one_digit_apart(a: str, b: str) -> bool:
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b, strict=True)) == 1


def parse(text: str, today: date | None = None) -> dict:
    """The refuel in the text of a receipt: ``date``, ``amount``, ``price_per_unit``, ``price_total`` (numbers), ``station``, ``notes`` (the
    product, for example *Super E10*), ``odometer`` (kilometres, only when the station printed it) and ``found`` - the names of the fields that were found (``derived`` says which of them were calculated from the other two, not read)."""
    today = today or date.today()
    lines = _clean_text(text)
    out: dict = {
        "date": None,
        "amount": None,
        "price_per_unit": None,
        "price_total": None,
        "station": "",
        "station_ok": True,
        "station_own": False,  # its town stood on the line of the station itself (not only on an address line)
        "brand": "",  # the two parts of the station, for the vote over several views
        "brand_clear": False,  # printed the way a receipt prints its brand (matters for a brand of two letters)
        "town": "",
        "total_labelled": False,  # the sum stood behind a word that says it is the sum (or it fits amount x price)
        "notes": "",
        "odometer": None,
        "found": [],
        "checked": False,
        "derived": [],
    }
    if not lines:
        return out
    zloty = bool(ZLOTY.search(text))  # a litre costs 5 to 8 zloty: the limits of the price and the total are wider
    amounts, prices, totals = _candidates(lines, 9.5, 900) if zloty else _candidates(lines)
    triple = _best_triple(amounts, prices, totals)
    if triple:
        out["amount"], out["price_per_unit"], out["price_total"] = triple
        out["checked"] = True
    else:
        top = lambda c, w: next((v for v, weight in c if weight >= w), None)  # noqa: E731
        a, p, t = top(amounts, 3), top(prices, 3), top(totals, 2)
        if a and p and not t:
            t = round(a * p, 2)
            out["derived"] = ["price_total"]
        elif a and t and not p and a > 0:
            p = round(t / a, 3)
            out["derived"] = ["price_per_unit"]
        elif p and t and not a:
            a = round(t / p, 2)
            out["derived"] = ["amount"]
        if a and p and t and not out["derived"]:
            calc = round(t / p, 2)
            if _one_digit_apart(f"{a:.2f}", f"{calc:.2f}"):  # the amount was misread by one digit: price and total agree with each other
                a, out["derived"] = calc, ["amount"]
            elif a > 0 and _one_digit_apart(
                f"{p:.3f}", f"{round(t / a, 3):.3f}"
            ):  # ... or the price (its small digits are the first to blur)
                p, out["derived"] = round(t / a, 3), ["price_per_unit"]
        out["amount"], out["price_per_unit"], out["price_total"] = a, p, t
    out["total_labelled"] = out["checked"] or any(v == out["price_total"] and weight >= 2.5 for v, weight in totals)
    out["date"] = _dates(lines, today)
    out["station"], out["station_ok"], out["station_own"], out["brand"], out["town"] = _station(lines)
    out["brand_clear"] = len(out["brand"]) > 2 or bool(out["brand"] and BRAND_IN_CONTEXT.search("\n".join(lines)))
    out["notes"] = _product(lines)
    out["odometer"] = _odometer(lines)
    out["found"] = [k for k in FIELDS if out[k]]
    return out
