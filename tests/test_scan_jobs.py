"""The scan of a registration certificate as a short-lived job (scanjobs.py, registration_web.py, static/registration.js) and the orientation probe
(registration.orientation / upright). Made-up data only; the tests that really read a picture need Tesseract."""

import io
import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from carassistant import db, receipt, registration, scanjobs, web

needs_tesseract = pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")
FINAL = {"fields": {"plate": "AB-CD 123"}, "found": ["plate"], "unsure": [], "inspection": "2027-06", "readings": 3}


@pytest.fixture(autouse=True)
def _clean():
    scanjobs.clear()
    yield
    scanjobs.clear()


def _wait(person, key, phase="done", seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        got = scanjobs.get(person, key)
        if got and got["phase"] == phase:
            return got
        time.sleep(0.01)
    raise AssertionError(scanjobs.get(person, key))


# ------------------------------------------------------------------ the lifecycle


def test_a_job_goes_from_reading_through_checking_to_done_and_keeps_only_the_answer():
    step, go = threading.Event(), threading.Event()

    def work(data, progress):
        assert data == b"photo"
        progress("checking", {"fields": {"plate": "AB-CD 1"}, "found": ["plate"], "unsure": [], "inspection": "", "readings": 1})
        step.set()
        go.wait(5)
        return FINAL

    key = scanjobs.start(1, b"photo", work)
    assert step.wait(5)
    mid = scanjobs.get(1, key)
    assert mid["phase"] == "checking" and mid["fields"] == {"plate": "AB-CD 1"} and mid["readings"] == 1 and mid["elapsed"] >= 0
    go.set()
    done = _wait(1, key)
    assert done["fields"] == FINAL["fields"] and done["inspection"] == "2027-06" and "photo" not in repr(scanjobs._jobs)
    assert scanjobs.get(1, key)["elapsed"] == done["elapsed"]  # (a finished job does not keep counting)


def test_a_reading_that_fails_ends_as_an_error_not_a_crash():
    def bad(data, progress):
        raise ValueError("no picture")

    def worse(data, progress):
        raise RuntimeError("boom")

    assert _wait(1, scanjobs.start(1, b"x", bad), "error")["error"] == "not_a_photo"
    assert _wait(1, scanjobs.start(1, b"x", worse), "error")["error"] == "failed"


def test_a_job_is_forgotten_ten_minutes_after_it_began():
    now = [100.0]
    key = scanjobs.start(1, b"x", lambda d, p: FINAL, clock=lambda: now[0])
    _wait(1, key)
    now[0] += scanjobs.TTL - 1
    assert scanjobs.get(1, key) is not None
    now[0] += 2
    assert scanjobs.get(1, key) is None and scanjobs._jobs == {}


def test_a_job_that_was_forgotten_while_it_read_leaves_nothing_behind():
    go = threading.Event()
    now = [0.0]
    key = scanjobs.start(1, b"x", lambda d, p: go.wait(5) and FINAL, clock=lambda: now[0])
    now[0] += scanjobs.TTL + 1
    assert scanjobs.get(1, key) is None
    go.set()
    time.sleep(0.2)
    assert scanjobs._jobs == {}


def test_the_number_of_jobs_is_bounded_per_person_and_in_all():
    go = threading.Event()
    slow = lambda d, p: go.wait(5) and FINAL  # noqa: E731
    for _ in range(scanjobs.PER_PERSON):
        scanjobs.start(1, b"x", slow)
    with pytest.raises(scanjobs.Busy):
        scanjobs.start(1, b"x", slow)
    scanjobs.start(2, b"x", slow)  # another person is not held back by it
    for person in range(10, 10 + scanjobs.IN_ALL):
        try:
            scanjobs.start(person, b"x", slow)
        except scanjobs.Busy:
            break
    assert len(scanjobs._jobs) == scanjobs.IN_ALL
    go.set()


def test_another_person_cannot_read_a_job():
    key = scanjobs.start(1, b"x", lambda d, p: FINAL)
    _wait(1, key)
    assert scanjobs.get(2, key) is None and scanjobs.get(None, key) is None and scanjobs.get(1, "nonsense") is None


# ------------------------------------------------------------------ the routes


def test_the_job_routes_answer_at_once_and_poll(client, monkeypatch):
    go = threading.Event()
    seen = []

    def work(data, progress):
        seen.append(data)
        progress("checking", {"fields": {"plate": "AB-CD 1"}, "found": ["plate"], "unsure": [], "inspection": "", "readings": 1})
        go.wait(5)
        return FINAL

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(registration, "scan_file", work)
    began = time.monotonic()
    r = client.post("/registration/scan/job", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert (
        r.status_code == 202 and time.monotonic() - began < 2 and r.headers["cache-control"] == "no-store"
    )  # (the reading is still waiting)
    key = r.json()["id"]
    end = time.monotonic() + 5
    while time.monotonic() < end and client.get(f"/registration/scan/job/{key}").json()["phase"] != "checking":
        time.sleep(0.01)
    state = client.get(f"/registration/scan/job/{key}")
    assert state.json()["phase"] == "checking" and state.json()["found"] == ["plate"] and state.headers["cache-control"] == "no-store"
    go.set()
    end = time.monotonic() + 5
    while time.monotonic() < end and client.get(f"/registration/scan/job/{key}").json()["phase"] != "done":
        time.sleep(0.01)
    assert client.get(f"/registration/scan/job/{key}").json()["fields"] == FINAL["fields"] and seen == [b"\xff\xd8\xff"]
    assert client.get("/registration/scan/job/nothing").status_code == 404
    monkeypatch.setattr(receipt, "available", lambda: False)
    assert client.post("/registration/scan/job", content=b"x").status_code == 501


def test_a_job_of_one_signed_in_person_is_not_found_by_another(client, monkeypatch):
    from carassistant import accounts, auth_web

    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(registration, "scan_file", lambda data, progress=None: FINAL)
    with db.tx() as conn:
        a = accounts.create_session(conn, accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True))
        b = accounts.create_session(conn, accounts.create_user(conn, "second", "another-long-pass-1", "Second", False))
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    origin = {"Origin": "https://car.example.com"}
    one = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: a})
    two = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers=origin, cookies={auth_web.COOKIE: b})
    key = one.post("/registration/scan/job", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"}).json()["id"]
    time.sleep(0.3)
    assert one.get(f"/registration/scan/job/{key}").status_code == 200
    assert two.get(f"/registration/scan/job/{key}").status_code == 404


def test_the_old_route_is_unchanged_and_the_page_uses_the_new_one(client, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(registration, "scan_file", lambda data: FINAL)  # (the old signature: one argument)
    r = client.post("/registration/scan", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 200 and r.json() == FINAL
    client.post("/vehicles", data={"fuel2_type": "", "name": "Scan Car", "fuel_type": "diesel"})
    page = client.get("/v/scan-car/edit?mode=form").text
    assert 'data-regjob="/registration/scan/job"' in page
    js = (Path(registration.__file__).parent / "static" / "registration.js").read_text()
    assert "data-regjob" in js and "/registration/scan" not in js and "innerHTML" not in js and "eval(" not in js


def test_the_waiting_texts_exist_in_every_language():
    from carassistant import i18n

    for code in ("en", "de"):
        for key in ("regjob.reading", "regjob.checking", "regjob.found"):
            assert i18n.CATALOGS[code][key]


# ------------------------------------------------------------------ the partial answer of a scan


def test_scan_reports_what_it_knows_after_every_reading(monkeypatch):
    from PIL import Image

    page = Image.new("L", (900, 600), 255)
    monkeypatch.setattr(registration, "paper", lambda img: page)
    monkeypatch.setattr(registration, "_open", lambda data: None)
    monkeypatch.setattr(registration, "upright", lambda p, v: (p, {"fields": {"plate": "A"}, "inspection": ""}))
    monkeypatch.setattr(registration, "read_once", lambda p, v: {"fields": {"plate": "A"}, "inspection": ""})
    calls = []
    out = registration.scan(b"x", lambda phase, partial: calls.append((phase, partial["readings"], list(partial["found"]))))
    assert calls[0] == ("checking", 1, ["plate"]) and [c[1] for c in calls] == list(range(1, len(calls) + 1))
    assert out["readings"] == calls[-1][1] and registration.scan(b"x")["found"] == ["plate"]  # (without a callback it is the same answer)


# ------------------------------------------------------------------ the orientation probe


def test_a_page_that_the_probe_places_is_read_once_not_in_both_ways(monkeypatch):
    from PIL import Image

    tall = Image.new("L", (600, 900), 255)
    made = []
    monkeypatch.setattr(registration, "orientation", lambda page: 90)
    monkeypatch.setattr(registration, "read_once", lambda p, v: made.append(p.size) or {"fields": dict.fromkeys(registration.WEIGHT, "x")})
    best, _ = registration.upright(tall, registration.VARIANTS[0])
    assert made == [(900, 600)] and best.size == (900, 600)


def test_an_unsure_probe_keeps_the_full_fallback(monkeypatch):
    from PIL import Image

    tall = Image.new("L", (600, 900), 255)
    made = []
    monkeypatch.setattr(registration, "orientation", lambda page: None)
    monkeypatch.setattr(registration, "read_once", lambda p, v: made.append(p.size) or {"fields": {}})
    registration.upright(tall, registration.VARIANTS[0])
    assert len(made) == 2  # both ways, as before
    wide = Image.new("L", (900, 600), 255)
    made.clear()
    registration.upright(wide, registration.VARIANTS[0])
    assert len(made) == 2  # read as it lies, then turned round


def test_a_probe_that_is_wrong_costs_a_reading_not_a_wrong_answer(monkeypatch):
    from PIL import Image

    made = []

    def read(p, v):
        made.append(p)
        return {"fields": dict.fromkeys(registration.WEIGHT, "x")} if len(made) == 2 else {"fields": {}}  # only the second way reads

    monkeypatch.setattr(registration, "orientation", lambda page: 90)
    monkeypatch.setattr(registration, "read_once", read)
    best, reading = registration.upright(Image.new("L", (600, 900), 255), registration.VARIANTS[0])
    assert len(made) == 2 and best is made[1] and reading["fields"]  # it went on to the other way when the first gave nothing


def test_a_wide_page_is_never_probed(monkeypatch):
    from PIL import Image

    asked = []
    monkeypatch.setattr(registration, "orientation", lambda page: asked.append(1))
    monkeypatch.setattr(registration, "read_once", lambda p, v: {"fields": dict.fromkeys(registration.WEIGHT, "x")})
    registration.upright(Image.new("L", (900, 600), 255), registration.VARIANTS[0])
    monkeypatch.setattr(registration, "read_once", lambda p, v: {"fields": {}})  # gives little: turned round, still no probe
    registration.upright(Image.new("L", (900, 600), 255), registration.VARIANTS[0])
    assert asked == []


@needs_tesseract
@pytest.mark.skipif(not registration._osd_installed() if receipt.available() else True, reason="no orientation data installed")
@pytest.mark.parametrize("turn", [0, 90, 180, 270])
def test_the_probe_finds_the_turn_of_a_made_up_certificate(turn):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import practice_registration as pr

    sample = pr.samples()[0]
    page = registration.paper(registration._open(sample.data))
    lying = page.rotate(turn, expand=True)  # counter-clockwise: it has to go back clockwise by the same angle
    assert registration.orientation(lying) == turn


@needs_tesseract
def test_a_photo_that_lies_on_its_side_is_read_right_and_with_one_reading_of_the_first_way():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import practice_registration as pr
    from PIL import Image

    sample = next(s for s in pr.samples() if s.name == "petrol-hatchback")
    img = Image.open(io.BytesIO(sample.data)).convert("RGB").rotate(90, expand=True)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    got = registration.scan(buf.getvalue())
    wrong = {k: v for k, v in got["fields"].items() if sample.truth.get(k) != v}
    assert not wrong and len(got["found"]) >= 13, (wrong, got["found"])
