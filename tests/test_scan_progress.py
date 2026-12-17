"""The fuel receipt as a short-lived job (scanjobs.py kind "receipt", receipt_web.py), the orientation probe for receipts, and the bar of both scans (static/scanup.js).
Made-up data only; the tests that really read a picture need Tesseract."""

import io
import sys
import threading
import time
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from carassistant import db, receipt, registration, scanjobs, web

needs_tesseract = pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
TODAY = date(2026, 11, 23)
ARAL = "ARAL Tankstelle\nMusterstrasse 12\n69117 Heidelberg\nDatum: 21.11.2026\nSuper E10      45,32 l\nPreis/l        1,789 EUR/l\nGesamtbetrag   81,08 EUR\n"
STATIC = Path(receipt.__file__).parent / "static"


@pytest.fixture(autouse=True)
def _clean():
    scanjobs.clear()
    yield
    scanjobs.clear()


@pytest.fixture
def car(env):
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        return conn.execute("SELECT id FROM vehicles").fetchone()["id"]


def _until(client, url, phase, seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = client.get(url).json()
        if got["phase"] == phase:
            return got
        time.sleep(0.01)
    raise AssertionError(client.get(url).json())


# ------------------------------------------------------------------ the receipt job


def test_a_receipt_job_goes_from_reading_through_checking_to_done(car, monkeypatch):
    go = threading.Event()
    seen = []

    def scan_file(data, today=None, progress=None):
        seen.append(data)
        first = receipt.parse(ARAL, TODAY)
        first["odometer"] = None
        progress("checking", receipt._partial(first))
        go.wait(5)
        return receipt.parse(ARAL, TODAY)

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(receipt, "scan_file", scan_file)
    client = TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})
    began = time.monotonic()
    r = client.post(f"/v/{car}/fuel/scan/job", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 202 and time.monotonic() - began < 2 and r.headers["cache-control"] == "no-store"
    url = f"/v/{car}/fuel/scan/job/{r.json()['id']}"
    mid = _until(client, url, "checking")
    assert mid["result"]["amount"] == "45.32" and mid["result"]["price_total"] == "81.08" and mid["result"]["station"] == "Aral Heidelberg"
    assert (
        "odometer_km" not in mid["result"] and mid["readings"] == 1 and "amount" in mid["found"]
    )  # (a figure of one reading is not shown)
    go.set()
    done = _until(client, url, "done")
    assert done["result"]["amount"] == "45.32" and done["elapsed"] >= 0 and seen == [b"\xff\xd8\xff"]
    assert client.get(f"/v/{car}/fuel/scan/job/nothing").status_code == 404


def test_a_job_of_another_kind_is_not_found_and_the_old_route_is_unchanged(car, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(
        registration, "scan_file", lambda data, progress=None: {"fields": {}, "found": [], "unsure": [], "inspection": "", "readings": 1}
    )
    monkeypatch.setattr(receipt, "scan", lambda data, today=None: receipt.parse(ARAL, TODAY))  # (the old signature)
    client = TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})
    key = client.post("/registration/scan/job", content=b"\xff\xd8\xff").json()["id"]
    time.sleep(0.2)
    assert client.get(f"/v/{car}/fuel/scan/job/{key}").status_code == 404  # a certificate job is no receipt job
    mine = client.post(f"/v/{car}/fuel/scan/job", content=b"\xff\xd8\xff").json()["id"]
    assert client.get(f"/registration/scan/job/{mine}").status_code == 404
    old = client.post(f"/v/{car}/fuel/scan", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert old.status_code == 200 and old.json()["amount"] == "45.32" and "result" not in old.json()


def test_a_receipt_job_of_one_person_is_not_found_by_another(car, monkeypatch):
    from carassistant import accounts, auth_web

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(receipt, "scan_file", lambda data, today=None, progress=None: receipt.parse(ARAL, TODAY))
    with db.tx() as conn:
        a = accounts.create_session(conn, accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True))
        b = accounts.create_session(conn, accounts.create_user(conn, "second", "another-long-pass-1", "Second", False))
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    origin = {"Origin": "https://car.example.com"}
    one = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: a})
    two = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: b})
    key = one.post(f"/v/{car}/fuel/scan/job", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"}).json()["id"]
    time.sleep(0.3)
    assert one.get(f"/v/{car}/fuel/scan/job/{key}").status_code == 200
    assert two.get(f"/v/{car}/fuel/scan/job/{key}").status_code == 404


def test_receipt_jobs_expire_after_ten_minutes_and_are_bounded_like_the_others():
    now = [100.0]
    key = scanjobs.start(
        1, b"x", lambda d, p: {"result": {"amount": "1"}, "found": ["amount"], "readings": 1}, clock=lambda: now[0], kind="receipt"
    )
    end = time.monotonic() + 5
    while time.monotonic() < end and scanjobs.get(1, key, "receipt")["phase"] != "done":
        time.sleep(0.01)
    assert (
        scanjobs.get(1, key, "receipt")["result"] == {"amount": "1"} and scanjobs.get(1, key) is None
    )  # (asked as a certificate: not found)
    now[0] += scanjobs.TTL + 1
    assert scanjobs.get(1, key, "receipt") is None and scanjobs._jobs == {}
    go = threading.Event()
    slow = lambda d, p: go.wait(5) and {}  # noqa: E731
    for _ in range(scanjobs.PER_PERSON):
        scanjobs.start(1, b"x", slow, kind="receipt")
    with pytest.raises(scanjobs.Busy):  # (the certificate jobs of the same person count too: one person, three scans)
        scanjobs.start(1, b"x", slow)
    go.set()


def test_the_partial_answer_of_a_receipt_holds_no_odometer():
    first = receipt.parse(ARAL + "KM-Stand: 86020\n", TODAY)
    assert first["odometer"] and receipt._partial(first)["odometer"] is None and "odometer" not in receipt._partial(first)["found"]


def test_scan_reports_what_it_knows_after_the_first_reading(monkeypatch):
    texts = iter([ARAL])
    monkeypatch.setattr(receipt, "clean", lambda data: data)
    monkeypatch.setattr(receipt, "deskew", lambda data: data)
    monkeypatch.setattr(receipt, "_wide", lambda data: False)
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: next(texts, ARAL))
    calls = []
    out = receipt.scan(b"x", TODAY, lambda phase, partial: calls.append((phase, list(partial["found"]))))
    assert calls and calls[0][0] == "checking" and "amount" in calls[0][1] and out["amount"] == 45.32
    assert receipt.scan(b"x", TODAY)["amount"] == 45.32  # (the same answer without a callback)


# ------------------------------------------------------------------ the orientation probe for receipts


def _lying(case, turn: int) -> bytes:
    from PIL import Image

    img = Image.open(io.BytesIO(case.data)).convert("RGB").rotate(turn, expand=True)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


def _case():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import practice_photos as pp

    return next(c for c in pp.receipt_cases() if c.truth["amount"] and c.truth["odometer"])


def _right(case, got) -> bool:
    return (
        all(abs(got[k] - case.truth[k]) < 0.005 for k in ("amount", "price_per_unit", "price_total")) and got["date"] == case.truth["date"]
    )


@needs_tesseract
@pytest.mark.skipif(not receipt.osd_installed() if receipt.available() else True, reason="no orientation data installed")
@pytest.mark.parametrize("turn", [90, 180, 270])
def test_a_receipt_that_lies_on_its_side_or_upside_down_is_read_right(turn):
    case = _case()
    got = receipt.scan(_lying(case, turn), date(2026, 11, 24))
    assert _right(case, got), (turn, got)


@needs_tesseract
def test_an_upright_receipt_is_never_probed(monkeypatch):
    case = _case()
    asked = []
    real = receipt.orientation
    monkeypatch.setattr(receipt, "orientation", lambda data: asked.append(1) or real(data))
    assert _right(case, receipt.scan(case.data, date(2026, 11, 24))) and asked == []  # tall and read well: no probe at all


def test_an_unsure_probe_keeps_the_full_fallback_for_a_receipt(monkeypatch):
    from PIL import Image

    img = Image.new("L", (600, 900), 255)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    seen = []
    monkeypatch.setattr(receipt, "orientation", lambda data: None)
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: seen.append(Image.open(io.BytesIO(data)).size) or "")
    receipt.scan(buf.getvalue(), TODAY)
    first = seen[:4]
    assert first[0] == (1333, 2000) and first[1:] == [
        (2000, 1333),
        (2000, 1333),
        (1333, 2000),
    ]  # (as it is, then turned 270, 90 and 180 degrees; the photo is brought to 2000 px first)


def test_a_wide_photo_is_probed_before_the_first_reading(monkeypatch):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("L", (900, 600), 255).save(buf, "PNG")
    order = []
    monkeypatch.setattr(receipt, "orientation", lambda data: order.append("probe") or 90)
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: order.append(Image.open(io.BytesIO(data)).size) or ARAL)
    receipt.scan(buf.getvalue(), TODAY)
    assert order[0] == "probe" and order[1] == (1333, 2000)  # turned the way the probe said, then read once


# ------------------------------------------------------------------ the bar in the pages


def test_both_scans_use_the_one_bar_and_the_page_loads_it_first(car, client, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    fuel = client.get(f"/v/{car}/e/fuel").text
    assert f'data-scanjob="/v/{car}/fuel/scan/job' in fuel and "data-scan-prog" in fuel and "data-t-p_interrupted" in fuel
    assert fuel.index("scanup.js") < fuel.index("receipt.js")
    client.post("/vehicles", data={"fuel2_type": "", "name": "Scan Car", "fuel_type": "diesel"})
    form = client.get("/v/scan-car/edit?mode=form").text
    assert "data-reg-prog" in form and "data-t-p_upload" in form and form.index("scanup.js") < form.index("registration.js")
    css = (STATIC / "pc-core.css").read_text()
    assert ".scan-prog {" not in css and css.count(".scan-prog-acts {") == 1  # one definition of the bar


def test_the_scripts_are_plain(car):
    for name in ("scanup.js", "receipt.js", "registration.js"):
        js = (STATIC / name).read_text()
        assert "innerHTML" not in js and "eval(" not in js and "document.write" not in js, name
    assert "XMLHttpRequest" in (STATIC / "scanup.js").read_text()


def test_finished_scans_do_not_keep_a_person_from_the_next_one():
    for _ in range(
        scanjobs.PER_PERSON + 3
    ):  # a row of receipts at the till: every one is read, none waits for the ten minutes of the one before
        key = scanjobs.start(1, b"x", lambda d, p: {"result": {}, "found": [], "readings": 1}, kind="receipt")
        end = time.monotonic() + 5
        while time.monotonic() < end and scanjobs.get(1, key, "receipt")["phase"] != "done":
            time.sleep(0.01)
    assert len(scanjobs._jobs) == scanjobs.PER_PERSON + 3
    for _ in range(scanjobs.KEPT):
        scanjobs.start(1, b"x", lambda d, p: {}, kind="receipt")
        time.sleep(0.005)
    time.sleep(0.2)
    assert len(scanjobs._jobs) <= scanjobs.KEPT  # (the finished ones are bounded too)
