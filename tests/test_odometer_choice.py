"""An unsure photo of the odometer: the server says which numbers are likely (``candidates``) and the page offers them as buttons. The reading itself
(odometer_scan.read) is a fake here: what is tested is what the routes and the job answer, and what the pages carry."""

import re
import time

import pytest
from tests.test_web import create_vehicle, slug


@pytest.fixture()
def reading(monkeypatch):
    """What the next photo "reads": set ``reading["value"]`` and ``reading["candidates"]``."""
    from carassistant import odometer_scan, receipt

    said = {"value": None, "candidates": []}

    def fake(data, last=None, progress=None, unit="km"):
        said["last"] = last
        if progress:
            progress("checking", {})
        return {"value": said["value"], "plausible": said["value"] is not None, "candidates": list(said["candidates"])}

    monkeypatch.setattr(odometer_scan, "read", fake)
    monkeypatch.setattr(receipt, "available", lambda: True)
    return said


def _car(km=None):
    from carassistant import db, summary

    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        if km is not None:
            summary.add_odometer(conn, vid, km)
    return vid


def _job(client, url):
    started = client.post(url, content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert started.status_code == 202, started.text
    for _ in range(200):
        state = client.get(f"{url}/{started.json()['id']}").json()
        if state["phase"] in ("done", "error"):
            return state
        time.sleep(0.02)
    raise AssertionError("the job did not end")


def test_an_unsure_reading_offers_only_the_numbers_that_fit_this_car_at_most_four_best_first(client, reading):
    vid = _car(52000)
    reading["candidates"] = [
        52340,
        13,
        51000,
        52840,
        252001,
        52010,
        52011,
        52012,
    ]  # below the last reading, far above it, noise: not offered
    got = client.post(f"/v/{vid}/odometer/scan", content=b"x").json()
    assert got == {"odometer": "", "plausible": False, "last": 52000, "candidates": [52340, 52840, 52010, 52011]}
    assert _job(client, f"/v/{vid}/odometer/scan/job")["result"] == got  # the slow path says the same


def test_the_key_is_absent_when_there_is_a_number_or_nothing_to_choose_from(client, reading):
    vid = _car(52000)
    for value, candidates in ((52340, [52340, 52840]), (None, []), (None, [13, 51000])):
        reading.update(value=value, candidates=candidates)
        got = client.post(f"/v/{vid}/odometer/scan", content=b"x").json()
        assert set(got) == {"odometer", "plausible", "last"} and got["odometer"] == ("" if value is None else str(value))
        assert _job(client, f"/v/{vid}/odometer/scan/job")["result"] == got


def test_a_new_car_has_no_last_reading_any_number_that_can_be_an_odometer_is_offered(client, reading):
    reading["candidates"] = [85432, 50, 85482]
    got = client.post("/odometer/scan", content=b"x").json()
    assert got == {"odometer": "", "plausible": False, "last": None, "candidates": [85432, 85482]}
    assert _job(client, "/odometer/scan/job")["result"] == got


def test_both_places_of_the_photo_carry_the_question_the_unit_and_how_a_number_is_written(client, reading, monkeypatch):
    from carassistant import config

    vid = create_vehicle(client)
    for url in ("/vehicles/new", f"/v/{slug(vid)}", f"/v/{slug(vid)}/trips?tab=odometer"):
        page = client.get(url).text
        assert 'data-t-pick="Not sure about the number. Which one is it?"' in page, url
        assert 'data-unit="km"' in page and 'data-group=","' in page and 'data-group-from="1000"' in page, url
    for language, group, start in (("de", r"\.", "1000"), ("pl", r"\s", "10000")):  # (Polish writes a space, and 1000 in one piece)
        monkeypatch.setattr(config, "language", lambda code=language: code)
        page = client.get("/vehicles/new").text
        assert re.search(f'data-group="{group}" data-group-from="{start}"', page), language
