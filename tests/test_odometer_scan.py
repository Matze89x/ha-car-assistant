"""The reading of an odometer photo (odometer_scan.py and its parts). Only invented pictures, drawn with Pillow (tools/practice_photos.py); where the real
text recognition is needed the test is skipped without Tesseract, and it works with the English language data alone. Nothing here depends on how fast the
machine is: where a whole photo is read, the time budget is made generous."""

import io
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import practice_photos as pp

from carassistant import odometer_ocr, odometer_rows, odometer_scan, odometer_segments, receipt
from carassistant import odometer_vote as vote


def _png(img: Image.Image) -> bytes:
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def patient(monkeypatch):
    """No test depends on the speed of the machine."""
    monkeypatch.setattr(odometer_scan, "BUDGET", 120.0)


def _no_text(monkeypatch, pages: dict | None = None) -> list:
    """The text recognition is replaced: ``pages`` gives the text of a whole view by (psm, digits); every sheet of rows reads nothing."""
    asked = []

    def fake(image, psm, until, digits=False, tsv=False):
        asked.append((psm, digits, tsv))
        text = (pages or {}).get((psm, digits), "")
        if not tsv:
            return text
        return pp.table(text) if image.width == odometer_scan.PAGE_SIDE else ""  # (a whole view is that wide; a sheet is not)

    monkeypatch.setattr(odometer_ocr, "read_text", fake)
    return asked


# ------------------------------------------------------------------ what counts as a number


def test_neighbouring_groups_of_digits_are_never_joined_but_single_digits_are():
    found = [d for d, _f in vote.numbers("100 160")]
    assert found == ["100", "160"]  # two labels of a dial, not 100160
    assert "86020" in [d for d, _f in vote.numbers("8 6 0 2 0")]  # the drums of a counter, read one by one
    assert [d for d, _f in vote.numbers("86.020")] == ["86020"]  # a decimal never has three digits: this is a thousands point


def test_a_decimal_number_is_a_trip_counter_except_for_tenths_behind_four_digits():
    assert vote.numbers("318.4") == [] and vote.numbers("24.5") == []
    assert vote.numbers("86020.4") == [("86020", 0.5)]  # an odometer that shows tenths is still offered, weaker


def test_dials_ghosts_and_small_numbers_are_dropped():
    assert vote.numbers("80100120") == [] and vote.numbers("888888") == [] and vote.numbers("000000") == []
    assert vote.numbers("12") == [] and vote.numbers("1234567890") == []
    assert vote.dial_pair("220140") and vote.dial_pair("16080") and not vote.dial_pair("86020")


def test_a_thousands_gap_on_a_sheet_is_closed_and_a_wide_gap_is_not():
    def word(left, width, text, top=10):
        return f"5\t1\t1\t1\t1\t1\t{left}\t{top}\t{width}\t50\t90\t{text}"

    table = "\n".join([word(10, 60, "86"), word(100, 90, "020"), word(200, 60, "km"), word(10, 90, "100", 110), word(200, 90, "160", 110)])
    assert odometer_ocr.rows_of(table, [(0, 90), (90, 200)]) == ["86020 km", "100 160"]


def test_a_time_of_day_is_no_odometer():
    v = vote.Vote()
    v.add_page("09:15 am", "lower")
    for how in ("gray", "soft", "local"):
        v.add("0915", 0, "ocr", how, 0.6)
    v.add("000481", 1, "ocr", "gray", 0.6)
    ranked = v.ranked({0: 0, 1: 1})
    assert ranked[0].digits == "000481"  # read once, against a time of day read three times
    assert not vote.sure(next(n for n in ranked if n.digits == "0915"), ranked, None)


def test_a_value_is_only_sure_when_two_ways_of_reading_agree_and_nothing_rivals_it():
    v = vote.Vote()
    for how in ("a", "b", "c", "d"):
        v.add("62975", 0, "ocr", how, 0.6)
    ranked = v.ranked({0: 0})
    assert not vote.sure(ranked[0], ranked, None)  # the digits-only reading alone is never enough
    v.add("62975", 0, "seg", "otsu", 0.8)
    ranked = v.ranked({0: 0})
    assert vote.sure(ranked[0], ranked, None)
    for how in ("a", "b", "c"):
        v.add("62915", 0, "seg", how, 0.8)
    ranked = v.ranked({0: 0})
    best = next(n for n in ranked if n.digits == "62975")
    assert not vote.sure(best, ranked, None)  # one digit is in doubt


def test_a_one_that_may_be_the_half_of_a_cut_off_zero_is_not_filled_in():
    v = vote.Vote()
    for how in ("a", "b", "c", "d"):
        v.add("14725", 1, "seg", how, 0.8)
        v.add("004725", 0, "seg", how, 0.8)  # the whole row of the same display: a zero stands there
    ranked = v.ranked({0: 0, 1: 1})
    assert not vote.sure(next(n for n in ranked if n.digits == "14725"), ranked, 4000)


# ------------------------------------------------------------------ seven segments and rows


@pytest.mark.parametrize("text", ["0123456789", "86020", "7171", "404.7"])
def test_seven_segment_digits_are_decoded(text):
    height = odometer_rows.H
    img = Image.new("L", (int(pp.segments_width(text, height)) + 40, height + 24), 0)
    pp.seven_segments(ImageDraw.Draw(img), 20, 12, text, height, 255)
    got, confidence = odometer_segments.read(img)
    assert got.replace(" ", "") == text and confidence > 0.6


def test_the_row_of_a_segment_display_is_found_and_read_without_any_text_recognition():
    img = Image.new("RGB", (900, 600), (10, 11, 14))
    pp.seven_segments(ImageDraw.Draw(img), 260, 340, "074519", 80, (255, 186, 60))
    places, grey = odometer_rows.find(img, time.monotonic() + 120)
    cuts = odometer_rows.Cuts(places, grey)
    read = [(odometer_segments.read(cuts.mask(i, side, "otsu"))[0], p.box) for i, p in enumerate(places[:5]) for side in p.polarity]
    box = next(box for text, box in read if text == "074519")
    assert 240 < box[0] < 290 and 320 < box[1] < 360 and box[2] < 640 and box[3] < 440


def test_a_segment_display_is_offered_even_when_the_text_recognition_reads_nothing(monkeypatch, patient):
    _no_text(monkeypatch)
    got = odometer_scan.read(pp.display(143_852, unit="none"), 143_000)
    assert got["candidates"][0] == 143852 and got["value"] in (None, 143852)


# ------------------------------------------------------------------ the first look


def test_a_number_with_its_unit_read_twice_ends_the_reading_at_once(monkeypatch, patient):
    asked = _no_text(monkeypatch, {(6, False): "RANGE 450 km\n62975 km", (11, False): "62 975 km"})
    steps = []
    blank = _png(Image.new("L", (600, 600), 30))
    got = odometer_scan.read(blank, 62_000, progress=lambda phase, info: steps.append(phase))
    assert got == {"value": 62975, "plausible": True, "candidates": [62975]}
    assert len(asked) == 2 and steps == ["checking"]
    assert odometer_scan.read(blank, None)["value"] == 62975  # (the range is too short to be taken for it)


@pytest.mark.parametrize(("longer", "value"), [("", 4218), ("45210", None)])
def test_a_new_car_takes_four_digits_with_their_unit_only_when_nothing_longer_was_read(monkeypatch, patient, longer, value):
    _no_text(monkeypatch, {(6, False): f"4218 km\n{longer}", (11, False): f"4218 km\n{longer}", (11, True): f"4218\n{longer}"})
    got = odometer_scan.read(_png(Image.new("L", (600, 600), 30)), None)
    assert got["value"] == value and 4218 in got["candidates"], got


def test_one_reading_of_a_unit_or_two_different_numbers_do_not_end_it(monkeypatch, patient):
    blank = _png(Image.new("L", (600, 600), 30))
    _no_text(monkeypatch, {(6, False): "62975 km"})
    assert odometer_scan.read(blank, None) == {"value": None, "plausible": False, "candidates": [62975]}
    _no_text(monkeypatch, {(6, False): "62975 km", (11, False): "62915 km", (11, True): "62975"})
    got = odometer_scan.read(blank, None)
    assert got["value"] is None and set(got["candidates"]) == {62975, 62915}  # one digit is in doubt
    _no_text(monkeypatch, {(6, False): "2500 km", (11, True): "2500"})
    assert odometer_scan.read(blank, None)["value"] is None  # a round number of four digits: a new car needs the unit twice


def test_a_number_below_the_last_reading_is_shown_flagged_and_a_short_one_is_not(monkeypatch, patient):
    blank = _png(Image.new("L", (600, 600), 30))
    _no_text(monkeypatch, {(6, False): "86020 km", (11, False): "86020 km"})
    assert odometer_scan.read(blank, 86_500) == {"value": 86020, "plausible": False, "candidates": [86020]}
    _no_text(monkeypatch, {(6, False): "450 km", (11, False): "450 km"})
    got = odometer_scan.read(blank, 86_500)
    assert got["value"] is None and got["candidates"] == [450]


def test_no_more_than_four_candidates_and_those_that_fit_the_car_come_first(monkeypatch, patient):
    _no_text(monkeypatch, {(6, False): "1234\n52000\n61000\n70000\n80000\n90000"})
    got = odometer_scan.read(_png(Image.new("L", (600, 600), 30)), 51_000)
    assert got["value"] is None and len(got["candidates"]) == 4 and 1234 not in got["candidates"]


# ------------------------------------------------------------------ what is no photo, and the clock


def _png_of_size(width: int, height: int) -> bytes:
    """A PNG that says it is this large (and holds next to nothing)."""

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    return b"\x89PNG\r\n\x1a\n" + head + chunk(b"IDAT", zlib.compress(b"\0" * 100)) + chunk(b"IEND", b"")


@pytest.mark.parametrize(
    "data", [b"", b"not a photo", _png_of_size(9000, 9000), _png_of_size(60000, 60000), b"x" * (receipt.MAX_BYTES + 1)]
)
def test_what_is_no_photo_or_too_large_is_refused(data):
    with pytest.raises(ValueError):
        odometer_scan.read(data, None)


def test_a_number_read_with_one_digit_less_than_at_the_same_place_is_not_filled_in():
    found = vote.Vote()
    for way in range(3):
        found.add("20000", 0, "seg", way, 0.9)
    found.add("200000", 0, "seg", 9, 0.9)
    ranked = found.ranked({0: 0})
    assert ranked[0].digits == "20000" and not vote.sure(ranked[0], ranked, None)
    found = vote.Vote()
    for way in range(3):
        found.add("20000", 0, "seg", way, 0.9)
    found.add("200000", 1, "seg", 9, 0.9)  # read somewhere else: no lost digit
    assert vote.sure(found.ranked({0: 0, 1: 1})[0], found.ranked({0: 0, 1: 1}), None)


def test_dial_labels_and_specks_are_not_offered():
    def number(digits, score, unit=False):
        return vote.Number(digits, score, {"ocr": 1}, set(), unit)

    ranked = [number("40400", 1.0), number("200", 0.9), number("62975", 0.8), number("4711", 0.2), number("120", 0.8, unit=True)]
    assert odometer_scan._decide(ranked, None, "km")["candidates"] == [40400, 62975, 120]  # ("40400" looks like two dial scales: it stays)


def _jpeg(width: int, height: int, **how) -> bytes:
    out = io.BytesIO()
    Image.new("L", (width, height), 40).save(out, "JPEG", **how)
    return out.getvalue()


def test_the_photo_of_a_50_megapixel_camera_is_decoded_smaller_and_read():
    assert max(odometer_scan._load(_jpeg(8192, 6144)).size) <= odometer_scan.MAX_SIDE
    with pytest.raises(ValueError):  # a progressive one is held whole in memory: the limit stays
        odometer_scan._load(_jpeg(8192, 6144, progressive=True))
    with pytest.raises(ValueError):  # a strip that cannot be decoded smaller
        odometer_scan._load(_jpeg(40_000, 1_100))


def test_no_tesseract_run_starts_after_the_time_and_each_ends_with_it(monkeypatch):
    runs = []

    def fake(args, **kwargs):
        runs.append(kwargs["timeout"])
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr(receipt, "_langs", ["eng"])
    monkeypatch.setattr(odometer_ocr.subprocess, "run", fake)
    img = Image.new("L", (10, 10))
    assert odometer_ocr.read_text(img, 6, time.monotonic() - 1) == "" and runs == []
    assert odometer_ocr.read_text(img, 6, time.monotonic() + 5) == "" and len(runs) == 1 and 0 < runs[0] <= 5


def test_one_language_is_loaded_english_where_it_is_installed(monkeypatch):
    monkeypatch.setattr(receipt, "_langs", ["deu", "eng"])
    assert odometer_ocr.language() == "eng"
    monkeypatch.setattr(receipt, "_langs", ["deu"])
    assert odometer_ocr.language() == "deu"


# ------------------------------------------------------------------ with the real text recognition


@pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
def test_displays_with_and_without_a_unit_are_read_and_never_filled_wrong(patient):
    right = 0
    cases = pp.display_cases()
    for case in cases:
        got = odometer_scan.read(case.data, case.last)
        assert got["value"] in (None, case.truth["value"]), (case.name, got)
        assert case.truth["value"] in got["candidates"], (case.name, got)
        right += got["value"] == case.truth["value"]
    assert right >= len(cases) - 2, right  # (another version of Tesseract may leave one or two to be tapped)


def _two_lines(number: str, below: str, seed: int) -> bytes:
    """A display with a number and a second, smaller line under it that has no label."""
    img = Image.new("RGB", (1400, 900), (10, 11, 14))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((330, 480, 1070, 660), radius=20, fill=(12, 13, 16), outline=(90, 94, 100), width=3)
    d.text((700, 540), number, fill=(235, 235, 235), font=pp.dp.font(110, True), anchor="mm")
    d.text((700, 720), below, fill=(235, 235, 235), font=pp.dp.font(70, True), anchor="mm")
    return pp.dp._photo(img, angle=0.8, seed=seed, blur=0.9)


@pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
def test_a_new_car_is_not_given_a_short_range_with_its_unit_for_the_odometer(patient):
    """The first look sees "1085 km" and nothing else with a unit: it must not stop there, the longer bare number is looked for."""
    got = odometer_scan.read(_two_lines("45210", "1085 km", seed=2), None)
    assert got["value"] in (None, 45210) and 45210 in got["candidates"], got


@pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
def test_a_new_car_gets_the_number_or_the_choice_and_no_wrong_one(patient):
    for case in pp.display_cases()[:4]:
        got = odometer_scan.read(case.data, None)
        assert got["value"] in (None, case.truth["value"]), (case.name, got)
        assert case.truth["value"] in got["candidates"], (case.name, got)
