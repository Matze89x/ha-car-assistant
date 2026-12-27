"""The Tesseract runs of the odometer reader. Like ``receipt.py`` they use the installed program, one thread per process and no second try with
inverted colours - and unlike a receipt, **every run ends with the time the whole photo has** (``until``, a ``time.monotonic()`` time).

Starting Tesseract costs more than reading a small picture, above all on a small server. So the cut-out rows are not read one by one: many of them stand
below each other on one *sheet*, and one run reads several of them."""

from __future__ import annotations

import os
import subprocess
import tempfile
import time

from PIL import Image

from . import receipt

DIGITS = "0123456789."
ROWS_PER_SHEET = 8  # (with many more rows a sheet is read worse)
GAP = 36  # white pixels between the rows of a sheet
TOO_LATE = 0.2  # seconds: with less than this left no run is started
SPLIT = 1.0  # of the digit height: the widest gap inside a number ("86 020")


def language() -> str:
    """One language is enough for numbers and units, and one costs half the time of two: English where it is installed, else the first one."""
    installed = receipt.languages(local=False)
    return "eng" if "eng" in installed else installed[0]


def read_text(image: Image.Image, psm: int, until: float, digits: bool = False, tsv: bool = False) -> str:
    """The text Tesseract finds in a picture ('' when it fails or when there is no time left); ``digits`` lets it answer with digits and points only,
    ``tsv`` with a table of words and where they stand. The process is killed when the time is over."""
    left = until - time.monotonic()
    if left < TOO_LATE:
        return ""
    receipt.runs += 1
    with tempfile.TemporaryDirectory(prefix="ca-odometer-") as tmp:
        path = os.path.join(tmp, "o.pgm")  # (PGM: nothing has to be compressed)
        image.convert("L").save(path)
        options = ["-c", "tessedit_do_invert=0"]
        if digits:
            options += ["-c", f"tessedit_char_whitelist={DIGITS}"]
        if tsv:
            options += ["-c", "tessedit_create_tsv=1"]
        try:
            run = subprocess.run(  # noqa: S603 (a fixed program, a file of our own and fixed options)
                [receipt._binary() or "tesseract", path, "stdout", "-l", language(), "--psm", str(psm), *options],
                capture_output=True,
                timeout=left,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return ""
    return run.stdout.decode("utf-8", "replace") if run.returncode == 0 else ""


def rows_of(table: str, spans: list[tuple[int, int]]) -> list[str]:
    """The words of Tesseract's table put back to the rows of a sheet: ``spans`` is (top, bottom) of each row. A thousands split ("86 020": a narrow gap
    before exactly three digits) is joined; numbers that stand apart, like the labels of a dial, stay apart."""
    words: list[list[tuple[int, int, int, str]]] = [[] for _ in spans]  # per row: (left, right, height, word)
    for line in table.splitlines():
        part = line.split("\t")
        if len(part) < 12 or part[0] != "5" or not part[11].strip():
            continue
        left, top, width, height = (int(v) for v in part[6:10])
        for number, (above, below) in enumerate(spans):
            if above <= top + height / 2 < below:
                words[number].append((left, left + width, height, part[11].strip()))
    texts = []
    for found in words:
        text, end, head = "", 0, False  # head: the last word can be the start of a split number
        for left, right, height, word in sorted(found):
            bare = word.strip(".,'")  # (specks in front of or behind the number)
            split = head and len(bare) == 3 and bare.isdigit() and left - end <= SPLIT * height
            text += bare if split else f" {word}"
            head = split or (len(bare) <= 3 and bare.isdigit())
            end = right
        texts.append(text.strip())
    return texts


def read_sheet(images: list[Image.Image], until: float, digits: bool = True) -> list[str]:
    """Many rows (black on white) in ONE run -> the text of every row."""
    sheet = Image.new("L", (max(i.width for i in images) + 2 * GAP, sum(i.height + GAP for i in images) + GAP), 255)
    spans = []
    y = GAP
    for image in images:
        sheet.paste(image, (GAP, y))
        spans.append((y - GAP // 2, y + image.height + GAP // 2))
        y += image.height + GAP
    return rows_of(read_text(sheet, 6, until, digits=digits, tsv=True), spans)
