"""The scan window of the vehicle pass in a real browser (it opens from the Scan button of the page header; only the pass of a car has it - a new car
asks for the basics only): a made-up certificate (tools/practice_registration.py) fills the EMPTY fields of a car that has just its basics and marks them,
a car that already has its values keeps every one of them (what differs is only named, and one button takes it over - except the energy: it is fixed), a picture
of something else changes nothing; the header buttons are round icons on a phone and carry their words on a tablet. Needs Chrome and Tesseract: skipped
without them."""

import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

FIELDS = [
    "plate", "make", "model", "model_type", "first_reg", "hsn", "tsn", "vin",
    "power_kw", "displacement_ccm", "seats", "gross_weight_kg", "color", "body_type",
]  # fmt: skip
READ = """JSON.stringify((function () {
  var f = document.getElementById('vform'), o = {values: {}, marked: [], yellow: []};
  __FIELDS__.forEach(function (n) { o.values[n] = f.elements[n] ? String(f.elements[n].value) : null; });
  o.values.fuel_type = f.elements['fuel_type'].value; o.values.fuel2_type = f.elements['fuel2_type'].value;
  o.values.name = f.elements['name'].value; o.values.year = f.elements['year'].value;
  Array.prototype.forEach.call(document.querySelectorAll('.scan-hit'), function (e) { o.marked.push(e.name || e.className); if (e.classList.contains('scan-unsure')) o.yellow.push(e.name || e.className); });
  var n = document.querySelector('[data-reg-note]'); o.note = n.hidden ? '' : n.textContent; o.tone = n.className;
  var a = document.querySelector('[data-reg-apply]'); o.apply = !a.hidden;
  var i = document.querySelector('[data-reg-insp]'); o.insp = i.hidden ? null : {text: i.querySelector('.nm-t').textContent.trim(), value: i.querySelector('input').value, on: i.querySelector('input').checked};
  var opened = Array.prototype.map.call(document.querySelectorAll('details.fgroup[open]'), function (d) { return d.querySelector('.fg-t').textContent.trim(); });
  o.opened = opened;
  return o;
})())""".replace("__FIELDS__", json.dumps(FIELDS))
SETTLED = (
    "document.querySelector('[data-reg-note]') && !document.querySelector('[data-reg-note]').hidden"
    " && !document.querySelector('[data-reg-note]').classList.contains('busy')"
)


@pytest.fixture(scope="module")
def card():
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant import receipt

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    if not receipt.available():
        pytest.skip("Tesseract is not installed")
    import practice_registration as pr

    sample = {s.name: s for s in pr.samples()}["diesel-wagon"]
    with running_app(None) as (base, slug, _pk), Browser() as b:
        yield b, base, slug, sample


def _add_car(b, base, name, fuel):
    """A car as the form for a new car makes it: the basics only (a name and the energy), everything else empty. Returns its slug."""
    b.open(f"{base}/vehicles/new", 390, 1500, 1, settle=1.0)
    b.run(
        "(function(){var f=document.getElementById('vform');f.elements['name'].value="
        + json.dumps(name)
        + ";Array.prototype.forEach.call(f.elements['fuel_type'],function(r){r.checked=(r.value==="
        + json.dumps(fuel)
        + ");});Array.prototype.forEach.call(f.elements['fuel2_type'],function(r){r.checked=(r.value==='');});f.requestSubmit();})()"
    )  # (nothing is preselected and both questions are required: the second is answered with "none")
    b.wait_for(
        "/^\\/v\\/[^/]+\\/setup$/.test(location.pathname) && !!document.querySelector('form.setup-form')", seconds=40
    )  # (a new car starts with its first step: /v/<its slug>/setup - the address changes before the page is built: wait for its form, too)
    b.run("document.querySelector('form.setup-form').requestSubmit()")  # Continue: the car stays as the form made it (every function on)
    b.wait_for("/^\\/v\\/[^/]+$/.test(location.pathname)", seconds=20)  # (the page of the new car: /v/<its slug>)
    return b.run("location.pathname.split('/')[2]")


@pytest.fixture(scope="module")
def basics_car(card):
    b, base, _slug, _sample = card
    return _add_car(b, base, "Scan car", "diesel")  # (the certificate of the sample says diesel, too)


@pytest.fixture(scope="module")
def petrol_car(card):
    b, base, _slug, _sample = card
    return _add_car(b, base, "Petrol car", "petrol")  # (the energy the person chose is not the one of the certificate)


def _scan(b, data, name="certificate.jpg", mime="image/jpeg"):
    from cdp import upload_script

    b.run(upload_script('[data-reg-file="file"]', data, name, mime))
    b.wait_for(SETTLED, seconds=150)
    return json.loads(b.run(READ))


def test_a_car_with_only_its_basics_is_filled_in_marked_and_nothing_else_is_touched(card, basics_car):
    b, base, _slug, sample = card
    b.open(f"{base}/v/{basics_car}/vehicle?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    got = _scan(b, sample.data)
    for name, want in sample.truth.items():
        if name in ("fuel_type", "seats"):
            continue
        assert got["values"][name] == want, name
    assert got["values"]["seats"] in (
        "",
        sample.truth["seats"],
    )  # (the lone digit of the seats is the weakest field: empty is allowed, wrong is not)
    assert (
        got["values"]["fuel_type"] == "diesel" and got["values"]["fuel2_type"] == ""
    )  # what the person chose when adding the car (the certificate says the same: nothing to fill in, nothing to mark)
    assert got["values"]["name"] == "Scan car" and got["values"]["year"] == ""  # nothing the certificate does not say
    assert len(got["marked"]) >= len(sample.truth) - 3  # every filled field carries the mark (the energy was chosen already)
    assert "Identification" in got["opened"] and "Technical" in got["opened"]  # the groups with filled fields are open
    assert got["insp"] is not None and "06/2027" in got["insp"]["text"] and got["insp"]["value"] == "2027-06"
    assert got["tone"].split()[-1] in ("ok", "warn") and "Filled in from the certificate" in got["note"]
    assert not got["apply"]
    assert (
        b.run("document.getElementById('regdlg').open") is True
    )  # the window opened by itself when the reading was over: the answer is not missed
    # the person changes a field: its mark goes
    b.run(
        "(function(){var e=document.getElementById('vform').elements['make'];e.value='Other';e.dispatchEvent(new Event('input',{bubbles:true}));})()"
    )
    assert "make" not in json.loads(b.run(READ))["marked"]


def test_a_car_with_values_keeps_every_one_and_the_certificate_only_names_what_differs(card):
    b, base, slug, sample = card
    b.open(f"{base}/v/{slug}/vehicle?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    before = json.loads(b.run(READ))["values"]
    got = _scan(b, sample.data)
    assert got["values"] == before  # not one value was replaced
    assert got["marked"] == [] and got["apply"]
    assert "something else" in got["note"] and "not changed" in got["note"]
    assert got["insp"] is None  # the demo car has an inspection appointment already: it stays, nothing is offered
    # one button takes the values of the certificate over
    b.run("document.querySelector('[data-reg-apply]').click()")
    after = json.loads(b.run(READ))
    assert after["values"]["vin"] == sample.truth["vin"] and after["values"]["model"] == sample.truth["model"]
    assert "vin" in after["marked"] and not after["apply"] and "taken over" in after["note"]


def test_an_energy_that_differs_from_the_certificate_is_only_named_because_the_energy_of_a_car_is_fixed(card, petrol_car):
    b, base, _slug, sample = card
    b.open(f"{base}/v/{petrol_car}/vehicle?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    got = _scan(b, sample.data)
    assert got["values"]["fuel_type"] == "petrol"  # what the person chose when adding the car stays: the tiles are locked ...
    assert got["values"]["vin"] == sample.truth["vin"] and "warn" in got["tone"]  # ... the empty fields are filled, the energy is named
    assert "First energy" in got["note"] and "not changed" in got["note"]
    assert not got["apply"]  # nothing is left that the button could take over: it stays away
    assert b.run("document.querySelectorAll('input[name=\"fuel_type\"]:disabled').length > 0") is True


def test_a_picture_of_something_else_changes_nothing(card, basics_car):
    from PIL import Image, ImageDraw

    b, base, _slug, _sample = card
    b.open(f"{base}/v/{basics_car}/vehicle?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    img = Image.new("RGB", (1600, 900), (225, 225, 225))
    ImageDraw.Draw(img).text((200, 400), "A letter from the garage, no certificate", fill=(20, 20, 20))
    out = io.BytesIO()
    img.save(out, "JPEG")
    got = _scan(b, out.getvalue())
    assert got["marked"] == [] and "Nothing could be read" in got["note"] and "warn" in got["tone"]
    assert got["values"]["plate"] == "" and got["insp"] is None


HEAD = """JSON.stringify((function () {
  var out = {buttons: []}, h = document.querySelector('.page-head h1 span');
  [].forEach.call(document.querySelectorAll('.page-head .actions .button.labelled'), function (b) {
    var l = b.querySelector('.lbl'), r = b.getBoundingClientRect();
    out.buttons.push({w: Math.round(r.width), h: Math.round(r.height), word: !!l && getComputedStyle(l).display !== 'none', name: b.getAttribute('aria-label')});
  });
  var help = document.querySelector('.page-head .actions .help-btn'), hr = help && help.getBoundingClientRect();
  out.help = hr ? {w: Math.round(hr.width), h: Math.round(hr.height)} : null;
  out.cut = h.scrollWidth > h.clientWidth + 1;
  out.over = document.documentElement.scrollWidth - innerWidth;
  return out;
})())"""


def test_the_header_buttons_are_round_icons_on_a_phone_and_carry_their_words_on_a_tablet(card):
    b, base, slug, _sample = card
    b.open(f"{base}/v/{slug}/vehicle?mode=form", 390, 900, 1, settle=1.0)
    phone = json.loads(b.run(HEAD))
    assert [x["word"] for x in phone["buttons"]] == [False, False]  # the Scan and the Save: icons only ...
    assert phone["help"] and phone["help"]["w"] in (36, 40)  # (three round actions on a phone are 36 px each, two are 40 px) ...
    assert all((x["w"], x["h"]) == (phone["help"]["w"], phone["help"]["h"]) for x in phone["buttons"]), (
        phone
    )  # ... and they are as big as the (?) beside them
    assert all(x["name"] for x in phone["buttons"])  # (the name stays for a screen reader)
    assert (
        phone["over"] <= 0
    )  # nothing sticks out (the longest English title may end in an ellipsis on the narrowest phones - it never pushes the buttons out)
    b.open(f"{base}/v/{slug}/vehicle?mode=form", 900, 900, 1, settle=1.0)
    tablet = json.loads(b.run(HEAD))
    assert [x["word"] for x in tablet["buttons"]] == [True, True] and all(x["w"] > 80 and x["h"] == 40 for x in tablet["buttons"])
    assert not tablet["cut"]


def test_the_scan_button_opens_the_window_and_the_close_button_shuts_it(card):
    b, base, slug, _sample = card
    b.open(f"{base}/v/{slug}/vehicle?mode=form", 390, 900, 1, settle=1.0)
    assert b.run("document.getElementById('regdlg').open") is False
    b.run("document.querySelector('[data-open=\"regdlg\"]').click()")
    assert b.run("document.getElementById('regdlg').open") is True
    assert b.run("document.querySelectorAll('#regdlg [data-reg-btn]').length") == 2  # Scan and Load file
    b.run("document.querySelector('#regdlg .form-bar [data-close]').click()")
    assert b.run("document.getElementById('regdlg').open") is False


@pytest.mark.parametrize("width", [320, 390, 1200])
def test_the_window_fits_the_screen_at_every_width(card, width):
    b, base, slug, sample = card
    b.open(f"{base}/v/{slug}/vehicle?mode=form", width, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    _scan(b, sample.data)  # the longest note and the button of the differing values are on show (the window opened by itself)
    box = json.loads(
        b.run(
            """JSON.stringify((function () {
  var c = document.getElementById('regdlg').getBoundingClientRect(), out = {card: [c.left, c.right], over: document.documentElement.scrollWidth - innerWidth, outside: []};
  Array.prototype.forEach.call(document.querySelectorAll('#regdlg *'), function (e) {
    var r = e.getBoundingClientRect();
    if (r.width && !e.hidden && (r.left < c.left - 1 || r.right > c.right + 1)) out.outside.push(e.className || e.tagName);
  });
  return out;
})())"""
        )
    )
    assert box["over"] <= 0, box  # no sideways scrolling
    assert box["outside"] == [], box  # nothing sticks out of the window
