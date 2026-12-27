"""The bar and the short-lived job for the photo of the odometer (scanjobs.py kind "odometer", receipt_web.py) and for the papers of the fixed costs (kind "invoice",
invoice_web.py), the faster reading of the odometer, and the one shared flow of the scripts (static/scanup.js). Made-up data only; the tests that really read a
picture need Tesseract."""

import io
import sys
import threading
import time
from datetime import date
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from carassistant import db, invoice, odometer_ocr, odometer_scan, receipt, scanjobs, summary, web

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import practice_photos as pp

STATIC = Path(receipt.__file__).parent / "static"
TODAY = date(2026, 11, 23)
JPEG = {"Content-Type": "image/jpeg"}


@pytest.fixture(autouse=True)
def _clean():
    scanjobs.clear()
    yield
    scanjobs.clear()


@pytest.fixture
def car(env):
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        summary.add_odometer(conn, vid, 52000)
    return vid


def _http():
    return TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})


def _until(client, url, phase, seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = client.get(url).json()
        if got["phase"] == phase:
            return got
        time.sleep(0.01)
    raise AssertionError(client.get(url).json())


# ------------------------------------------------------------------ the odometer job


def test_an_odometer_job_goes_from_reading_through_checking_to_done(car, monkeypatch):
    go = threading.Event()
    seen = {}

    def read(data, last=None, progress=None, unit="km"):
        seen.update(data=data, last=last)
        progress("checking", {})
        go.wait(5)
        return {"value": 52340, "plausible": True}

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(odometer_scan, "read", read)
    client = _http()
    began = time.monotonic()
    r = client.post(f"/v/{car}/odometer/scan/job", content=b"\xff\xd8\xff", headers=JPEG)
    assert r.status_code == 202 and time.monotonic() - began < 2 and r.headers["cache-control"] == "no-store"
    url = f"/v/{car}/odometer/scan/job/{r.json()['id']}"
    mid = _until(client, url, "checking")
    assert mid["readings"] == 1 and mid["result"] == {} and mid["found"] == []  # (a figure of one reading is never shown early)
    go.set()
    done = _until(client, url, "done")
    assert done["result"] == {"odometer": "52340", "plausible": True, "last": 52000} and done["found"] == ["odometer"]
    assert seen == {"data": b"\xff\xd8\xff", "last": 52000}
    assert client.get(f"/v/{car}/odometer/scan/job/nothing").status_code == 404


def test_a_reading_without_a_number_is_a_done_job_with_an_empty_answer(car, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, progress=None, unit="km": {"value": None, "plausible": False})
    client = _http()
    key = client.post(f"/v/{car}/odometer/scan/job", content=b"x", headers=JPEG).json()["id"]
    done = _until(client, f"/v/{car}/odometer/scan/job/{key}", "done")
    assert done["result"]["odometer"] == "" and done["found"] == []


def test_the_job_of_a_new_car_has_no_last_reading_and_a_file_that_is_no_photo_is_an_error(client, monkeypatch):
    seen = {}

    def read(data, last=None, progress=None, unit="km"):
        seen["last"] = last
        if data == b"not a photo":
            raise ValueError("not a photo")
        return {"value": 85432, "plausible": True}

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(odometer_scan, "read", read)
    key = client.post("/odometer/scan/job", content=b"\xff\xd8\xff", headers=JPEG).json()["id"]
    done = _until(client, f"/odometer/scan/job/{key}", "done")
    assert done["result"] == {"odometer": "85432", "plausible": True, "last": None} and seen["last"] is None
    bad = client.post("/odometer/scan/job", content=b"not a photo", headers=JPEG).json()["id"]
    assert _until(client, f"/odometer/scan/job/{bad}", "error")["error"] == "not_a_photo"
    assert client.get("/odometer/scan/job/nothing").status_code == 404


def test_the_odometer_job_needs_text_recognition_and_belongs_to_its_own_kind(car, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: False)
    client = _http()
    assert client.post(f"/v/{car}/odometer/scan/job", content=b"x").status_code == 501
    assert client.post("/odometer/scan/job", content=b"x").status_code == 501
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, progress=None, unit="km": {"value": 1234, "plausible": True})
    monkeypatch.setattr(receipt, "scan_file", lambda data, today=None, progress=None: receipt.parse("", TODAY))
    mine = client.post(f"/v/{car}/odometer/scan/job", content=b"x", headers=JPEG).json()["id"]
    other = client.post(f"/v/{car}/fuel/scan/job", content=b"x", headers=JPEG).json()["id"]
    time.sleep(0.3)
    assert client.get(f"/v/{car}/fuel/scan/job/{mine}").status_code == 404  # a counter job is no receipt job
    assert client.get(f"/v/{car}/odometer/scan/job/{other}").status_code == 404
    assert client.get(f"/v/{car}/odometer/scan/job/{mine}").status_code == 200
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, unit="km": {"value": 4321, "plausible": True})
    old = client.post(f"/v/{car}/odometer/scan", content=b"x", headers=JPEG)  # the synchronous route is as it was
    assert old.status_code == 200 and old.json() == {"odometer": "4321", "plausible": True, "last": 52000}


def test_an_odometer_job_of_one_person_is_not_found_by_another(car, monkeypatch):
    from carassistant import accounts, auth_web

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, progress=None, unit="km": {"value": 1234, "plausible": True})
    with db.tx() as conn:
        a = accounts.create_session(conn, accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True))
        b = accounts.create_session(conn, accounts.create_user(conn, "second", "another-long-pass-1", "Second", False))
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    origin = {"Origin": "https://car.example.com"}
    one = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: a})
    two = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: b})
    key = one.post(f"/v/{car}/odometer/scan/job", content=b"x", headers=JPEG).json()["id"]
    time.sleep(0.3)
    assert one.get(f"/v/{car}/odometer/scan/job/{key}").status_code == 200
    assert two.get(f"/v/{car}/odometer/scan/job/{key}").status_code == 404


# ------------------------------------------------------------------ the faster reading of the odometer


def _photo(ground: int) -> bytes:
    from PIL import Image, ImageDraw

    img = Image.new("L", (600, 400), ground)
    ImageDraw.Draw(img).rectangle((100, 250, 500, 330), fill=255 - ground)  # (a figure that stands out: the contrast is stretched anyway)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def _fake_reader(monkeypatch, seen):
    from PIL import ImageStat

    def read_text(image, psm, until, digits=False, tsv=False):
        seen.append((round(ImageStat.Stat(image.convert("L")).mean[0]), psm, digits))
        text = "86020\n" if digits else "86 020 km\n24.5 km\n"
        if not tsv:
            return text
        return pp.table(text) if image.width == odometer_scan.PAGE_SIDE else ""  # (a whole view is that wide; a sheet is not)

    monkeypatch.setattr(odometer_ocr, "read_text", read_text)


@pytest.mark.parametrize("workers", [1, 4])
def test_the_readings_of_a_view_give_the_same_answer_one_after_the_other_or_at_the_same_time(monkeypatch, workers):
    seen, steps = [], []
    _fake_reader(monkeypatch, seen)
    monkeypatch.setattr(odometer_scan, "WORKERS", workers)
    got = odometer_scan.read(_photo(30), 85000, progress=lambda phase, info: steps.append(phase))
    assert got == {"value": 86020, "plausible": True, "candidates": [86020]}
    assert steps and set(steps) == {"checking"}  # (a job is told after every view that was read)
    assert odometer_scan.read(_photo(30), 85000) == got  # (without a callback: the same answer)


def test_light_digits_on_dark_glass_are_read_inverted_first_and_dark_ones_as_they_are(monkeypatch):
    for ground in (30, 235):  # a dark cluster, a light one: the first reading is of a LIGHT picture with dark digits in both cases
        seen = []
        _fake_reader(monkeypatch, seen)
        monkeypatch.setattr(odometer_scan, "WORKERS", 1)
        assert odometer_scan.read(_photo(ground), 85000)["value"] == 86020
        assert seen[0][0] > 128, (ground, seen)
        assert len(seen) == 2  # the lower half and the whole photo show the number with its unit: that ends the reading


def test_ahead_gives_the_results_in_order_stops_early_and_makes_nothing_unasked_with_one_worker():
    made = []

    def work(n):
        made.append(n)
        time.sleep(0.01 * (5 - n))  # (the later ones finish first)
        return n * 10

    assert list(receipt.ahead([1, 2, 3, 4], work, workers=3)) == [10, 20, 30, 40]
    made.clear()
    one = receipt.ahead([1, 2, 3], work, workers=1)
    assert next(one) == 10 and made == [1]  # (one core: an ordinary loop, the next is not made before it is asked for)
    made.clear()
    early = receipt.ahead([1, 2, 3, 4, 5, 6], work, workers=2)
    assert next(early) == 10
    early.close()
    time.sleep(0.2)
    assert len(made) <= 3  # (the caller stopped: at most the ones already running were made)
    made.clear()
    assert (
        list(receipt.ahead([1, 2], work, workers=2, until=time.monotonic() - 1)) == [] and made == []
    )  # (the budget is over: nothing begins)


@pytest.mark.parametrize("workers", [1, 4])
def test_a_receipt_gives_the_same_answer_whether_the_extra_views_are_read_together_or_one_by_one(monkeypatch, workers):
    from PIL import Image

    out = io.BytesIO()
    Image.new("L", (300, 600), 255).save(out, "PNG")
    monkeypatch.setattr(receipt, "WORKERS", workers)
    sizes = {}

    def read_text(data, psm=6, digits=False):
        size = Image.open(io.BytesIO(data)).size
        sizes.setdefault(size, len(sizes))
        return "ARAL Tankstelle\nMusterstrasse 12\n69117 Heidelberg\nSuper E10      45,32 l\n" if psm == 4 else "nothing readable"

    monkeypatch.setattr(receipt, "read_text", read_text)
    got = receipt.scan(out.getvalue(), TODAY)
    assert got["amount"] == 45.32  # (the second layout found the litres: the same with one core and with four)


# ------------------------------------------------------------------ the papers of the fixed costs


def _pdf(lines):
    from tests.test_invoice import _pdf as make

    return make(lines)


WORKSHOP = [
    "Autohaus Beispiel GmbH",
    "Rechnung Nr. 2026-0815",
    "Rechnungsdatum: 12.03.2026",
    "km-Stand: 86020",
    "Gesamtbetrag    277,03 EUR",
]


def _post_paper(client, vid, data, name="rechnung.pdf", mime="application/pdf"):
    return client.post(f"/v/{vid}/invoices/scan/job", content=data, headers={"Content-Type": mime, "X-File-Name": quote(name)})


def test_a_paper_is_stored_read_in_a_job_and_the_page_of_the_result_is_named(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Paper Car")
    base = f"/v/{slug(vid)}"
    r = _post_paper(client, vid, _pdf(WORKSHOP))
    assert r.status_code == 202 and r.headers["cache-control"] == "no-store"
    done = _until(client, f"{base}/invoices/scan/job/{r.json()['id']}", "done")
    with db.tx() as conn:
        doc = conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()
    assert (
        doc["category"] == "invoice" and doc["amount"] == 277.03 and doc["doc_date"] == "2026-03-12" and doc["extract"]
    )  # the reading is kept
    assert (
        done["result"]["doc"] == doc["id"] and done["result"]["go"].endswith(f"/invoices/{doc['id']}") and done["result"]["again"] is False
    )
    assert "amount" in done["found"] and client.get(done["result"]["go"]).status_code == 200  # (the page of step 1 opens)
    again = _until(client, f"{base}/invoices/scan/job/{_post_paper(client, vid, _pdf(WORKSHOP)).json()['id']}", "done")
    assert again["result"]["again"] is True and "m=inv_again" in again["result"]["go"] and again["result"]["doc"] == doc["id"]
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1  # (nothing is stored twice)


def test_the_name_of_the_file_comes_in_a_header_and_may_have_any_letters(client):
    from tests.test_web import create_vehicle

    vid = create_vehicle(client, "Name Car")
    r = _post_paper(client, vid, b"Rechnungsdatum 12.03.2026\nGesamtbetrag 10,00", "Rechnung Müller ä.txt", "text/plain")
    assert r.status_code == 202
    time.sleep(0.5)
    with db.tx() as conn:
        assert conn.execute("SELECT filename FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()["filename"].startswith("Rechnung M")


def test_a_file_that_is_no_invoice_or_empty_or_for_no_car_is_refused(client):
    from tests.test_web import create_vehicle

    vid = create_vehicle(client, "Refuse Car")
    assert _post_paper(client, vid, b"data", "x.exe", "application/octet-stream").status_code == 415
    assert _post_paper(client, vid, b"", "x.pdf").status_code == 415
    assert _post_paper(client, 9999, b"data", "x.pdf").status_code == 404
    assert client.get(f"/v/{vid}/invoices/scan/job/nothing").status_code == 404


def test_the_reading_of_a_picture_tells_how_far_it_is(monkeypatch):
    texts = iter(
        [
            "Autohaus Beispiel GmbH\nGesamtbetrag 277,03 EUR\n",
            "Autohaus Beispiel GmbH\nRechnungsdatum 12.03.2026\nGesamtbetrag 277,03 EUR\n",
        ]
    )
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(receipt, "clean", lambda data, target=2000: data)
    monkeypatch.setattr(receipt, "deskew", lambda data: data)
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: next(texts))
    steps = []
    got = invoice.read(b"x", "scan.jpg", TODAY, progress=lambda phase, info: steps.append(phase))
    assert (
        steps == ["checking", "checking"] and got["amount"] == 277.03 and got["date"] == "2026-03-12"
    )  # (no date at first: a second layout)
    assert invoice.read(_pdf(WORKSHOP), "r.pdf", TODAY)["amount"] == 277.03  # (the callback is optional)


# ------------------------------------------------------------------ the pages and the scripts


def test_every_place_of_the_odometer_photo_has_the_bar_and_the_words_of_it(client, monkeypatch):
    from tests.test_web import create_vehicle, slug

    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client, "Bar Car")
    with db.tx() as conn:
        summary.add_odometer(conn, vid, 52000)
    for url, job in (
        (f"/v/{slug(vid)}", f"/v/{slug(vid)}/odometer/scan/job"),  # the plate of the dashboard and its back
        (
            f"/v/{slug(vid)}/trips?tab=odometer",
            f"/v/{slug(vid)}/odometer/scan/job",
        ),  # the list of the readings, a window of the trips page
        ("/vehicles/new", "/odometer/scan/job"),  # the form that adds a car
    ):
        page = client.get(url).text
        assert (
            f'data-scanjob="{job}"' in page and "data-scan-prog" in page and "data-t-p_interrupted" in page and "data-t-p_upload" in page
        ), url
        assert page.index("scanup.js") < page.index("receipt.js"), url
    monkeypatch.setattr(receipt, "available", lambda: False)
    for url in (f"/v/{slug(vid)}", f"/v/{slug(vid)}/trips?tab=odometer", "/vehicles/new"):
        page = client.get(url).text
        assert "data-scan-prog" not in page and "scanup.js" not in page, url


def test_the_window_of_the_papers_has_the_bar_and_loads_its_script_after_the_shared_one(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Window Car")
    page = client.get(f"/v/{slug(vid)}/fixed").text
    assert f'data-invscan="/v/{slug(vid)}/invoices/scan/job"' in page and "data-scan-prog" in page and "data-t-file_n" in page
    assert "data-t-inv_ok" in page and "data-t-inv_err" in page and "data-t-p_retry" in page
    assert page.index("scanup.js") < page.index("invoiceup.js")
    assert f'action="/v/{slug(vid)}/invoices"' in page and page.count("data-send") == 2  # (the form stays for a file the job does not take)
    assert "invoiceup.js" not in client.get(f"/v/{slug(vid)}/fuel").text


def test_the_scripts_share_one_flow_and_one_way_to_make_a_photo_smaller():
    texts = {name: (STATIC / name).read_text() for name in ("scanup.js", "receipt.js", "registration.js", "invoiceup.js")}
    for name, js in texts.items():
        assert "innerHTML" not in js and "eval(" not in js and "document.write" not in js, name
    assert (
        sum(js.count("new FileReader") for js in texts.values()) == 1 and "new FileReader" in texts["scanup.js"]
    )  # (one place makes a photo smaller)
    assert sum(js.count("XMLHttpRequest") for js in texts.values()) == texts["scanup.js"].count("XMLHttpRequest") >= 1
    assert "CAScan.run" in texts["receipt.js"] and "CAScan.run" in texts["invoiceup.js"] and "CAScan.shrink" in texts["registration.js"]
    assert "SIDE = 3000" not in texts["invoiceup.js"] and "side: 3000" in texts["invoiceup.js"]  # (a page of a paper is read from 3000 px)
