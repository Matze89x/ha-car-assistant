"""The speed of the paper scans: Tesseract without the second (inverted) try, the three pages of a reading read at the same time, two readings that agree are
enough (the slower ones stay the fallback of a poor photo), and a time budget. Made-up data only; the tests that really read a picture need Tesseract."""

import io
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from carassistant import receipt, registration

needs_tesseract = pytest.mark.skipif(not receipt.available(), reason="Tesseract is not installed")


class _Ran:
    stdout = "level\tpage_num\n"
    returncode = 0


def test_no_call_of_tesseract_tries_the_inverted_page_too(monkeypatch):
    from PIL import Image

    seen = []
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: seen.append(cmd) or _Ran())
    registration._words(Image.new("L", (40, 40), 255), 1.0, 11)
    buf = io.BytesIO()
    Image.new("L", (40, 40), 255).save(buf, "PNG")
    receipt._run(buf.getvalue(), 6, False)
    receipt._run(buf.getvalue(), 7, True)
    seen = [c for c in seen if "--psm" in c]  # (the first call may ask Tesseract for its languages)
    assert len(seen) == 3
    for cmd in seen:
        assert "tessedit_do_invert=0" in cmd and cmd[cmd.index("tessedit_do_invert=0") - 1] == "-c"
    assert "tessedit_char_whitelist=0123456789" in seen[2]  # the digits option is still there


def _page():
    from PIL import Image

    return Image.new("L", (900, 600), 255)


@pytest.mark.parametrize("workers", [1, 3])
def test_the_three_pages_are_read_in_parallel_only_with_several_cores(monkeypatch, workers):
    names, ident = [], set()

    def fake(img, scale, psm):
        ident.add(threading.get_ident())
        names.append(img.size)
        return []

    monkeypatch.setattr(registration, "WORKERS", workers)
    monkeypatch.setattr(registration, "_words", fake)
    monkeypatch.setattr(registration, "ink", lambda page, strength: page)
    monkeypatch.setattr(registration, "level", lambda p: p)
    monkeypatch.setattr(registration, "clean_page", lambda p: p)
    got = registration.read_once(_page(), (1.6, 11, 1.0))
    assert len(names) == 3 and isinstance(got, dict)
    assert (threading.get_ident() not in ident) if workers > 1 else (ident == {threading.get_ident()})  # one core: no threads at all


def test_the_workers_are_at_most_three_and_at_least_one():
    assert 1 <= registration.WORKERS <= 3


def _fields(n=12, **extra):
    return {"fields": {f"f{i}": "x" for i in range(n)} | extra, "unsure": [], "inspection": ""}


def test_two_readings_that_agree_on_what_identifies_the_car_are_enough(monkeypatch):
    made = []
    monkeypatch.setattr(registration, "paper", lambda img: _page())
    monkeypatch.setattr(registration, "_open", lambda data: None)
    monkeypatch.setattr(registration, "upright", lambda page, variant: (page, {"fields": {}}))
    monkeypatch.setattr(registration, "read_once", lambda page, variant: made.append(variant) or {"fields": {}})
    monkeypatch.setattr(registration, "merge", lambda rs: _fields())
    assert registration.scan(b"x")["readings"] == 2 and len(made) == 1


@pytest.mark.parametrize(
    ("unsure", "readings"),
    [([], 2), (["model_type", "color"], 2), (["vin"], 3), (["seats"], 3), (["tsn", "model"], 3), (["model", "color", "model_type"], 3)],
)
def test_a_field_that_only_one_of_two_readings_found_asks_for_a_third(monkeypatch, unsure, readings):
    made = []
    monkeypatch.setattr(registration, "paper", lambda img: _page())
    monkeypatch.setattr(registration, "_open", lambda data: None)
    monkeypatch.setattr(registration, "upright", lambda page, variant: (page, {"fields": {}}))
    monkeypatch.setattr(registration, "read_once", lambda page, variant: made.append(variant) or {"fields": {}})
    monkeypatch.setattr(
        registration,
        "merge",
        lambda rs: {"fields": {f"f{i}": 1 for i in range(13)}, "unsure": unsure if len(rs) < 3 else [], "inspection": ""},
    )
    assert registration.scan(b"x")["readings"] == readings


def test_a_poor_photo_goes_through_the_slow_variants_until_the_budget_is_over(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(registration.time, "monotonic", lambda: clock[0])
    made = []

    def read(page, variant):
        made.append(variant)
        clock[0] += 15.0  # a slow device
        return {"fields": {"plate": "AB 1"}}

    monkeypatch.setattr(registration, "paper", lambda img: _page())
    monkeypatch.setattr(registration, "_open", lambda data: None)
    monkeypatch.setattr(registration, "upright", lambda page, variant: (page, read(page, variant)))
    monkeypatch.setattr(registration, "read_once", read)
    monkeypatch.setattr(registration, "merge", lambda rs: {"fields": {"plate": "AB 1"}, "unsure": [], "inspection": ""})
    out = registration.scan(b"x")
    assert registration.BUDGET <= 60 and out["readings"] == len(made) < len(registration.VARIANTS)  # it ended honestly, with what was read
    assert out["found"] == ["plate"]


def test_the_waiting_for_another_scan_does_not_use_up_the_budget(monkeypatch):
    clock = [0.0]
    monkeypatch.setattr(registration.time, "monotonic", lambda: clock[0])
    seen = []
    monkeypatch.setattr(registration, "paper", lambda img: _page())
    monkeypatch.setattr(registration, "_open", lambda data: None)

    def upright(page, variant):
        seen.append(clock[0])
        return page, {"fields": {}}

    monkeypatch.setattr(registration, "upright", upright)
    monkeypatch.setattr(registration, "read_once", lambda page, variant: {"fields": {}})
    monkeypatch.setattr(registration, "merge", lambda rs: {"fields": {}, "unsure": [], "inspection": ""})
    clock[0] = 500.0  # the photo waited long for the scan before it
    registration.scan(b"x")
    assert seen == [500.0]


def test_a_receipt_stops_its_extra_tries_when_the_budget_is_over(monkeypatch):
    from PIL import Image

    out = io.BytesIO()
    Image.new("L", (300, 600), 255).save(out, "PNG")
    calls = []
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: calls.append(psm) or "nothing readable")
    monkeypatch.setattr(receipt, "SCAN_BUDGET", -1.0)
    receipt.scan(out.getvalue())
    assert calls == [6]  # the first reading is always made, the extra tries are not
    calls.clear()
    monkeypatch.setattr(receipt, "SCAN_BUDGET", 1000.0)
    receipt.scan(out.getvalue())
    assert len(calls) > 1  # (with time left the tries go on as before)


def test_the_browser_sends_a_big_photo_again_as_a_smaller_jpeg():
    static = (
        Path(registration.__file__).parent / "static"
    )  # (the one way to make a photo smaller is in scanup.js; the certificate says how far)
    assert "side: 2400" in (static / "registration.js").read_text() and "keep: 1536 * 1024" in (static / "registration.js").read_text()
    assert "'image/jpeg', 0.85" in (static / "scanup.js").read_text()


@needs_tesseract
def test_a_certificate_gives_the_same_fields_with_one_worker_and_with_three(monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import practice_registration as pr

    sample = next(s for s in pr.samples() if s.name == "petrol-hatchback")
    monkeypatch.setattr(registration, "WORKERS", 1)
    one = registration.scan(sample.data)
    monkeypatch.setattr(registration, "WORKERS", 3)
    three = registration.scan(sample.data)
    assert one["fields"] == three["fields"] and one["unsure"] == three["unsure"]
    wrong = {k: v for k, v in three["fields"].items() if sample.truth.get(k) != v}
    assert not wrong, wrong
