"""Kilometres or miles on a photo of the odometer (odometer_units.py). The unit of the app decides: a number is taken in it as it stands, and only a photo
that clearly shows the OTHER unit with that number is converted. The text recognition is faked here (its table of words with their places), so that every
combination of app unit and photo unit is checked; a few invented pictures are read for real where Tesseract is installed."""

import io
import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image
from tests.test_web import create_vehicle, slug

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import practice_photos as pp

from carassistant import db, odometer_ocr, odometer_scan, receipt, summary
from carassistant import odometer_units as units

LOCALES = Path(odometer_scan.__file__).parent / "locales"
KM, MILES = 86_020, 53_450  # the same distance, in both units


def _blank() -> bytes:
    out = io.BytesIO()
    Image.new("L", (600, 600), 30).save(out, "PNG")
    return out.getvalue()


def _table(*words) -> str:
    """Tesseract's table of one reading: ``words`` are (text, left, top, height) or (text, left, top, height, line)."""
    rows = []
    for text, left, top, height, *line in words:
        rows.append(f"5\t1\t1\t1\t{line[0] if line else top}\t1\t{left}\t{top}\t{24 * len(text)}\t{height}\t90\t{text}")
    return "\n".join(rows)


def _beside(number: str, unit: str | None, where: str) -> str:
    """The number, and the unit to its right, left, above or below it, or glued to it."""
    wide = 24 * len(number)
    spot = {"right": (400 + wide + 16, 400, 30, 400), "left": (320, 405, 30, 400), "above": (420, 355, 30), "below": (420, 452, 30)}
    if unit is None:
        return _table((number, 400, 400, 40))
    if where == "glued":
        return _table((number + unit, 400, 400, 40))
    left, top, height, *line = spot[where]
    return _table((number, 400, 400, 40), (unit, left, top, height, *line))


@pytest.fixture
def shows(monkeypatch):
    """``shows(table)``: both whole views of the next photo read this; a sheet (a row, the neighbourhood of a number) reads nothing."""
    said = {"page": "", "digits": ""}

    def fake(image, psm, until, digits=False, tsv=False):
        if image.width != odometer_scan.PAGE_SIDE:
            return ""
        return said["digits"] if digits else said["page"] if tsv else ""

    monkeypatch.setattr(odometer_ocr, "read_text", fake)
    monkeypatch.setattr(odometer_scan, "BUDGET", 120.0)

    def show(page: str, digits: str = "") -> None:
        said.update(page=page, digits=digits)

    return show


# ------------------------------------------------------------------ the arithmetic and the evidence


def test_a_mile_is_one_point_six_kilometres_and_the_result_is_a_whole_number():
    assert units.convert(62_975, "mi", "km") == 101_348 and units.convert(MILES, "mi", "km") == 86_019
    assert units.convert(KM, "km", "mi") == MILES and units.convert(KM, "km", "km") == KM
    assert units.other("km") == "mi" and units.other("mi") == "km"


def test_the_other_unit_needs_two_readings_one_of_them_sure_and_hardly_any_that_sees_the_own_one():
    assert units.foreign({("mi", "a", True), ("mi", "b", False)}, "km") == "mi"
    assert units.foreign({("mi", "a", True)}, "km") is None and units.doubt({("mi", "a", True)}, "km")
    assert units.foreign({("mi", "a", False), ("mi", "b", False)}, "km") is None  # neither is sure of the word
    assert units.foreign({("mi", "a", True), ("mi", "b", True), ("km", "c", True)}, "km") is None
    assert units.foreign({("km", "a", True), ("km", "b", True)}, "km") is None  # the app's own unit: nothing to convert


# ------------------------------------------------------------------ the matrix: unit of the app x unit on the photo x where it stands


@pytest.mark.parametrize("where", ["right", "left", "above", "below", "glued"])
@pytest.mark.parametrize("photo", ["km", "mi", None])
@pytest.mark.parametrize("app", ["km", "mi"])
def test_the_setting_decides_and_only_the_other_unit_on_the_photo_converts(shows, app, photo, where):
    number = KM if photo == "km" else MILES
    expected = units.convert(number, photo or app, app)
    shows(_beside(str(number), photo, where), digits=str(number))
    got = odometer_scan.read(_blank(), expected - 400, unit=app)
    if photo is None:  # nothing speaks for a unit: taken in the unit of the app, and only filled in when it is sure
        assert got["value"] in (None, number) and got["candidates"][0] == number and "photo" not in got
        return
    assert got["candidates"][0] == expected, got
    assert got["value"] == expected and got["plausible"] is True, got
    if photo == app:
        assert "photo" not in got and "candidates_photo" not in got
    else:
        assert got["photo"] == {"value": number, "unit": photo}
        assert got["candidates_photo"][0] == got["photo"]


@pytest.mark.parametrize(("app", "speed"), [("km", "mph"), ("mi", "km/h")])
@pytest.mark.parametrize("where", ["right", "below"])
def test_a_speed_is_never_the_unit_of_a_number(shows, app, speed, where):
    shows(_beside("62975", speed, where), digits="62975")
    got = odometer_scan.read(_blank(), 62_000, unit=app)
    assert got["candidates"][0] == 62_975 and "photo" not in got and "candidates_photo" not in got


def test_a_distance_on_another_line_of_its_own_is_not_the_unit_of_the_odometer(shows):
    """A trip counter in miles below the reading of a car that counts in kilometres: its "mi" belongs to it."""
    shows(_table(("62975", 400, 400, 40), ("318.4", 400, 452, 30), ("mi", 540, 452, 30)), digits="62975")
    got = odometer_scan.read(_blank(), 62_000, unit="km")
    assert got["candidates"][0] == 62_975 and "photo" not in got


@pytest.mark.parametrize(
    ("app", "text", "value", "photo"),
    [
        ("mi", "086020 km", MILES, {"value": KM, "unit": "km"}),  # was filled in as 86,020 miles and called plausible
        ("km", "053450 mi", 86_019, {"value": MILES, "unit": "mi"}),  # was taken as 53,450 km
    ],
)
def test_a_counter_with_its_zeros_and_the_other_unit_is_converted(shows, app, text, value, photo):
    number, unit = text.split()
    shows(_beside(number, unit, "right"), digits=number)
    got = odometer_scan.read(_blank(), value - 300, unit=app)
    assert got["value"] == value and got["plausible"] is True and got["photo"] == photo, got


def test_the_last_reading_is_compared_with_the_converted_number(shows):
    shows(_beside(str(KM), "km", "right"), digits=str(KM))
    assert odometer_scan.read(_blank(), MILES - 100, unit="mi")["plausible"] is True
    low = odometer_scan.read(_blank(), MILES + 5_000, unit="mi")  # 86,020 would "fit" as miles: it is not what stands there
    assert (low["value"], low["plausible"]) == (MILES, False) and low["photo"] == {"value": KM, "unit": "km"}


@pytest.mark.parametrize(("app", "photo", "speed"), [("mi", "km", "---km/h"), ("km", "mi", "---mph")])
def test_a_speed_line_close_under_the_number_does_not_take_its_unit_away(shows, app, photo, speed):
    """The dash line of an unused speed display: near the unit, but not in its place."""
    number = KM if photo == "km" else MILES
    wide = 24 * len(str(number))
    shows(_table((str(number), 400, 400, 40), (photo, 416 + wide, 400, 30, 400), (speed, 396 + wide, 440, 55)), digits=str(number))
    got = odometer_scan.read(_blank(), units.convert(number, photo, app) - 400, unit=app)
    assert got["value"] == units.convert(number, photo, app) and got["photo"] == {"value": number, "unit": photo}, got


@pytest.mark.parametrize(
    "line", [["service", "miles", "152.9"], ["miles", "152.9"], ["RANGE", "mi"], ["next", "oil", "service", "mi"]], ids=" ".join
)
def test_the_unit_of_a_labelled_line_under_the_number_is_not_the_unit_of_the_number(monkeypatch, shows, line):
    """Both whole views see the same place: a "miles" under the number that belongs to a line of its own, twice."""
    at = next(place for place, word in enumerate(line) if word in ("mi", "miles"))
    # the unit stands right under the number, the other words of its line around it
    start = 430 - sum(24 * len(word) + 16 for word in line[:at])

    def view(top: int) -> str:
        under = [(word, start + sum(24 * len(w) + 16 for w in line[:place]), top + 52, 30, 2) for place, word in enumerate(line)]
        return _table(("62975", 400, top, 40, 1), *under)

    def fake(image, psm, until, digits=False, tsv=False):
        if image.width != odometer_scan.PAGE_SIDE:
            return ""
        if digits:
            return "62975"
        return view(400 if image.height < odometer_scan.PAGE_SIDE else 400 + odometer_scan.PAGE_SIDE // 2) if tsv else ""

    monkeypatch.setattr(odometer_ocr, "read_text", fake)
    got = odometer_scan.read(_blank(), 62_000, unit="km")
    assert got["candidates"] == [62_975] and "photo" not in got and "candidates_photo" not in got, got


@pytest.mark.parametrize("last", [None, 62_000])
def test_the_other_unit_seen_clearly_only_once_offers_both_and_fills_nothing(monkeypatch, shows, last):
    """One reading says "mi", no other says anything: too little to convert, too much to fill the number in as kilometres."""

    def fake(image, psm, until, digits=False, tsv=False):
        if image.width != odometer_scan.PAGE_SIDE:
            return ""
        if digits:
            return "62975"
        return _beside("62975", "mi" if psm == 6 else None, "right") if tsv else ""  # psm 6: the lower half only

    monkeypatch.setattr(odometer_ocr, "read_text", fake)
    got = odometer_scan.read(_blank(), last, unit="km")
    converted = units.convert(62_975, "mi", "km")
    assert got["value"] is None and got["plausible"] is False and "photo" not in got, got
    assert got["candidates"][:2] == [62_975, converted], got  # as it stands first: the setting decides
    assert got["candidates_photo"][:2] == [None, {"value": 62_975, "unit": "mi"}]


@pytest.mark.parametrize("bold", [0.3, 0.75])
@pytest.mark.parametrize(("ground", "ink"), [(10, 240), (240, 10)])
def test_a_closer_look_is_dark_on_light_however_bold_the_digits_are(ground, ink, bold):
    """Bold digits can fill more than half of their own box: what lies around it tells the ground."""
    grey = Image.new("L", (600, 400), ground)
    grey.paste(ink, (200, 150, 200 + int(200 * bold), 210))
    picture, layout = units.sheet(grey, (200, 150, 400, 210), (("gray", 40),))
    _name, top, bottom, left, *_ = layout[0]
    assert picture.getpixel((left + 3, top + 3)) > 200 and bottom > top  # (a corner of the neighbourhood: the ground, light)


# ------------------------------------------------------------------ what the routes answer


def _set_units(system: str) -> None:
    with db.tx() as conn:
        db.set_setting(conn, "region.units", system)


@pytest.mark.parametrize(("system", "unit"), [("metric", "km"), ("us", "mi"), ("uk", "mi")])
def test_the_routes_and_the_jobs_read_in_the_unit_of_the_setting(client, monkeypatch, system, unit):
    from tests.test_odometer_choice import _job

    asked = []

    def fake(data, last=None, progress=None, unit="km"):
        asked.append((last, unit))
        return {"value": 1234, "plausible": True, "candidates": [1234]}

    monkeypatch.setattr(odometer_scan, "read", fake)
    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client)  # 50,000 km
    _set_units(system)
    last = 50_000 if unit == "km" else 31_069
    client.post(f"/v/{vid}/odometer/scan", content=b"x")
    _job(client, f"/v/{vid}/odometer/scan/job")
    client.post("/odometer/scan", content=b"x")
    _job(client, "/odometer/scan/job")
    assert asked == [(last, unit), (last, unit), (None, unit), (None, unit)]


def test_the_answer_says_what_stood_on_the_photo_only_when_it_was_converted(client, monkeypatch):
    from tests.test_odometer_choice import _job

    said = {}
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, progress=None, unit="km": dict(said))
    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client)
    photo = {"value": 31_100, "unit": "mi"}

    said.update(value=50_051, plausible=True, candidates=[50_051], photo=photo, candidates_photo=[photo])
    got = client.post(f"/v/{vid}/odometer/scan", content=b"x").json()
    assert got == {"odometer": "50051", "plausible": True, "last": 50_000, "photo": photo}
    assert _job(client, f"/v/{vid}/odometer/scan/job")["result"] == got

    # nothing sure: beside every offered number what stands on the photo, in step with the ones that were left out
    said.clear()
    said.update(value=None, plausible=False, candidates=[13, 50_051, 50_600], candidates_photo=[{"value": 8, "unit": "mi"}, photo, None])
    got = client.post(f"/v/{vid}/odometer/scan", content=b"x").json()
    assert got["candidates"] == [50_051, 50_600] and got["candidates_photo"] == [photo, None] and "photo" not in got

    said.update(candidates=[13, 50_600], candidates_photo=[photo, None])  # the converted one does not fit this car
    got = client.post(f"/v/{vid}/odometer/scan", content=b"x").json()
    assert got == {"odometer": "", "plausible": False, "last": 50_000, "candidates": [50_600]}


def test_a_photo_in_kilometres_in_an_app_in_miles_from_the_upload_to_the_answer(client, shows, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client)
    _set_units("us")
    with db.tx() as conn:
        summary.add_odometer(conn, vid, 85_900)  # km: about 53,380 miles
    shows(_beside(str(KM), "km", "right"), digits=str(KM))
    got = client.post(f"/v/{vid}/odometer/scan", content=_blank()).json()
    assert got == {"odometer": str(MILES), "plausible": True, "last": 53_376, "photo": {"value": KM, "unit": "km"}}


@pytest.mark.parametrize("language", ["en", "de", "pl", "fr"])
def test_the_pages_carry_the_words_for_a_converted_number(client, monkeypatch, language):
    from carassistant import config

    monkeypatch.setattr(receipt, "available", lambda: True)
    create_vehicle(client)
    monkeypatch.setattr(config, "language", lambda: language)
    page = client.get("/vehicles/new").text
    words = re.search(r'data-t-converted="([^"]*)"', page).group(1)
    assert "{photo}" in words and "{value}" in words and "odo." not in words
    if language in ("pl", "fr"):
        assert "odo.scan_converted" in json.loads((LOCALES / f"{language}.json").read_text())


def test_there_is_no_switch_of_the_unit_beside_the_photo(client, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client)
    for url in ("/vehicles/new", f"/v/{slug(vid)}", f"/v/{slug(vid)}/trips?tab=odometer"):
        page = client.get(url).text
        assert 'name="unit"' not in page and 'name="odometer_unit"' not in page, url


# ------------------------------------------------------------------ with the real text recognition (invented pictures)


@pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
def test_a_unit_drawn_beside_the_number_is_converted_and_the_own_unit_or_none_never(monkeypatch):
    monkeypatch.setattr(odometer_scan, "BUDGET", 120.0)
    converted = 0
    cases = [(app, photo, segments) for app, photo in (("km", "mi"), ("mi", "km")) for segments in (True, False)]
    for app, photo, segments in cases:
        number = KM if photo == "km" else MILES
        data = pp.display(number, segments=segments, unit="right", word=photo, seed=5)
        expected = units.convert(number, photo, app)
        got = odometer_scan.read(data, expected - 640, unit=app)
        # read right and converted; a unit that another version of Tesseract overlooks leaves the number as it stands, never a third one
        assert got["value"] in (None, expected, number), (app, photo, segments, got)
        converted += got["value"] == expected and got.get("photo") == {"value": number, "unit": photo}
    assert converted >= len(cases) - 1, converted
    # printed digits with the unit under or over them
    printed = [(app, photo, where) for app, photo in (("km", "mi"), ("mi", "km")) for where in ("below", "above")]
    converted = 0
    for app, photo, where in printed:
        number = KM if photo == "km" else MILES
        expected = units.convert(number, photo, app)
        got = odometer_scan.read(pp.display(number, segments=False, unit=where, word=photo, seed=1), expected - 640, unit=app)
        assert got["value"] in (None, expected, number), (app, photo, where, got)
        converted += got["value"] == expected and got.get("photo") == {"value": number, "unit": photo}
    assert converted >= len(printed) - 1, converted
    for app in ("km", "mi"):
        for where, word in (("right", app), ("none", app)):
            number = KM if app == "km" else MILES
            got = odometer_scan.read(pp.display(number, unit=where, word=word, seed=5), number - 640, unit=app)
            assert got["value"] == number and "photo" not in got, (app, where, got)
