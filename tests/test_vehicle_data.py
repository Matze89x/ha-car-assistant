"""Vehicle data page: hero card, three groups, badges, new technical fields."""

import re
from datetime import date

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import vin


def test_model_year_from_vin():
    today = date(2026, 11, 13)
    # position 10 is the model-year code, repeating every 30 years; the latest cycle not later than next year wins
    assert vin.model_year("ABCDEFGH1K1234567", today) == 2019  # K = 1989 / 2019
    assert vin.model_year("ABCDEFGH1T1234567", today) == 2026  # T = 1996 / 2026
    assert vin.model_year("ABCDEFGH1V1234567", today) == 2027  # V = 1997 / 2027 (next year is still allowed)
    assert vin.model_year("ABCDEFGH1W1234567", today) == 1998  # W = 1998 / 2028 (too late)
    assert vin.model_year("ABCDEFGH1A1234567", today) == 2010  # A = 1980 / 2010 / 2040
    assert vin.model_year("ABCDEFGH191234567", today) == 2009  # 9 = 2009 / 2039
    assert vin.model_year("short", today) is None and vin.model_year(None, today) is None
    assert vin.model_year("ABCDEFGH1U1234567", today) is None  # U is not a model-year code
    assert vin.model_year("ABCDEFGH1K123456I", today) is None  # I, O and Q never appear in a VIN


def test_page_has_hero_four_groups_and_footnote(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert "vd-hero" in html and "plate-chip" in html and "B-XY 1" in html
    assert 'class="vd-g g' not in html  # a new car: everything known stands at the top, a group with nothing in it is not shown
    _set(vid, tank_l=50, paint_code="X1X1")
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert html.count('class="vd-g g') == 2 and html.count('class="vd-col"') == 2 and "Energy" in html  # energy and papers
    assert "Papers &amp; look" in html or "Papers & look" in html
    assert 'class="bk-note"' in html


def test_year_from_vin_badge_only_when_no_year_entered(client):
    vid = create_vehicle(client)
    client.post(f"/v/{slug(vid)}/vehicle", data={"name": "X", "fuel_type": "petrol", "vin": "ABCDEFGH1K1234567"})
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert "2019" in html and "from VIN" in html
    client.post(f"/v/{slug(vid)}/vehicle", data={"name": "X", "fuel_type": "petrol", "vin": "ABCDEFGH1K1234567", "year": "2020"})
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert "2020" in html and "from VIN" not in html  # a year entered by hand always wins


def test_new_fields_are_saved_shown_and_validated(client):
    vid = create_vehicle(client)
    data = {
        "name": "Daily",
        "fuel_type": "diesel",
        "engine": "2.0 diesel",
        "power_kw": "110",
        "displacement_ccm": "1968",
        "drivetrain": "awd",
        "transmission": "dct",
        "body_type": "wagon",
        "engine_code": "ABCD",
        "gearbox_code": "EFG",
        "battery": "AGM 70 Ah (2024)",
        "paint_code": "X1X1",
        "hsn": "0603",
        "tsn": "ABC",
        "key_numbers": "1: 123\n2: 456",
        "build_date": "2020-05-03",
        "model_type": "T1",
    }
    r = client.post(f"/v/{slug(vid)}/vehicle", data=data)
    assert r.status_code == 303
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    for needle in (
        "2.0 diesel",
        ">110 <small>kW</small>",
        "150 hp",
        "All-wheel drive",
        "Dual-clutch",
        "Wagon",
        "ABCD",
        "EFG",
        "0603 / ABC",
        "03.05.2020",
    ):
        assert needle in html or needle.replace("03.05.2020", "2020-05-03") in html, needle
    form = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert 'name="power_kw"' in form and 'value="110"' in form and "selected" in form
    bad = client.post(f"/v/{slug(vid)}/vehicle", data={**data, "drivetrain": "hamster"})
    assert bad.status_code == 400
    assert client.post(f"/v/{slug(vid)}/vehicle", data={**data, "power_kw": "abc"}).status_code == 400
    assert client.post(f"/v/{slug(vid)}/vehicle", data={**data, "build_date": "yesterday"}).status_code == 400


def test_typed_values_are_read_leniently():
    """A hand-typed value must not end in a 400: units, comma, spaces and the German date are understood."""
    from carassistant.web import parse_build_date, parse_displacement, parse_power_kw, parse_vehicle

    assert [parse_power_kw(v, "x") for v in ("110", "110 kW", "110kw", "150 PS", "150 hp")] == [110, 110, 110, 110, 110]
    assert [parse_displacement(v, "x") for v in ("1968", "1968 cm³", "1968 ccm", "1.968", "2.0", "1,6 l", "2 liter")] == [
        1968,
        1968,
        1968,
        1968,
        2000,
        1600,
        2000,
    ]
    assert parse_build_date("03.05.2020", "x") == parse_build_date("2020-05-03", "x") == "2020-05-03"
    assert parse_vehicle({"name": "T", "fuel_type": "petrol", "fuel2_type": "", "vin": "test 1234-abcd"})["vin"] == "TEST1234ABCD"


def test_nonsense_is_still_rejected_with_a_message():
    import pytest

    from carassistant.entities import FormError
    from carassistant.web import parse_build_date, parse_displacement, parse_power_kw, parse_vehicle

    for call, value in (
        (parse_power_kw, "abc"),
        (parse_power_kw, "0"),
        (parse_power_kw, "99999"),
        (parse_displacement, "x"),
        (parse_displacement, "30000"),
        (parse_build_date, "yesterday"),
    ):
        with pytest.raises(FormError):
            call(value, "x")
    with pytest.raises(FormError):
        parse_vehicle({"name": "T", "fuel_type": "petrol", "fuel2_type": "", "vin": "TEST$1234"})


def test_failed_creation_leaves_no_vehicle_behind(client):
    """A rejected form shows the message and must not create a vehicle (also not when the error comes after the insert)."""
    r = client.post("/vehicles", data={"fuel2_type": "", "name": "Broken", "fuel_type": "petrol", "odometer": "fifty"})
    assert r.status_code == 400 and "Broken" in r.text
    assert "fifty" in r.text  # what was typed stays in the form
    from carassistant import db

    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0


def test_the_passport_picture_can_be_chosen_left_out_and_comes_back_from_the_backup(client):
    """Edit -> Picture: none to begin with; automatic (a cut-out, else the drawn car), the drawn car or one of the car's photos; kept by the car backup under the new photo id."""
    from tests.test_media import _png

    from carassistant import db, media, vehiclebackup

    vid = create_vehicle(client)
    client.post(f"/v/{vid}/media", files={"file": ("a.png", _png(), "image/png")})
    with db.tx() as conn:
        mid = conn.execute("SELECT id FROM vehicle_media WHERE vehicle_id = ?", (vid,)).fetchone()["id"]
    page = lambda v: client.get(f"/v/{slug(v)}/vehicle").text.split('class="vd-tiles"')[0]  # noqa: E731
    save = lambda choice: client.post(f"/v/{slug(vid)}/vehicle", data={"name": "X", "fuel_type": "petrol", "pass_picture": choice})  # noqa: E731
    assert f'name="pass_picture" value="{mid}"' in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert "vd-pic" not in page(vid) and "nopic" in page(vid)  # the default: no picture
    assert 'value="none" checked' in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    save("auto")
    assert "car-default" in page(vid)  # (the uploaded photo has its own background)
    save(str(mid))
    assert f"/media/{mid}/file" in page(vid)
    save("drawn")
    assert "car-default" in page(vid) and "/media/" not in page(vid)
    save("none")
    assert "vd-pic" not in page(vid) and "nopic" in page(vid)
    for wrong in ("999999", "99999999999999999999", "x"):
        save(wrong)
        with db.tx() as conn:
            assert conn.execute("SELECT pass_picture FROM vehicles WHERE id = ?", (vid,)).fetchone()[0] is None
    for choice in ("auto", str(mid)):
        save(choice)
        with db.tx() as conn:
            raw = vehiclebackup.export(conn, vid)
        with db.tx() as conn:
            new = vehiclebackup.restore(conn, raw)
            kept = conn.execute("SELECT pass_picture FROM vehicles WHERE id = ?", (new,)).fetchone()[0]
            own = conn.execute("SELECT id FROM vehicle_media WHERE vehicle_id = ?", (new,)).fetchone()["id"]
        assert kept == ("auto" if choice == "auto" else str(own))
    with db.tx() as conn:
        media.delete(conn, vid, mid)
    assert "vd-pic" not in page(vid)  # the photo is gone: back to no picture
    client.post(f"/v/{vid}/media", files={"file": ("b.png", _png("blue"), "image/png")})  # (SQLite may give it the same id)
    assert "vd-pic" not in page(vid) and 'value="none" checked' in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text


def test_only_a_really_see_through_picture_is_a_cut_out(client, tmp_path, monkeypatch):
    """An alpha channel alone is not enough (a screenshot, an opaque export), rounded corners are not either; a damaged file is none and breaks nothing."""
    import io

    from PIL import Image

    from carassistant import media

    def is_cut(data: bytes) -> bool:
        path = tmp_path / "picture"
        path.write_bytes(data)
        monkeypatch.setattr(media, "path_of", lambda vid, row: path)
        return media.cut_out(1, {"kind": "photo"})

    def png(see_through: float, mode: str = "RGBA", kind: str = "PNG") -> bytes:
        image = Image.new(mode, (100, 100), (200, 0, 0, 255)[: len(mode)])
        if mode == "RGBA" and see_through:
            image.paste((0, 0, 0, 0), (0, 0, 100, int(100 * see_through)))
        buf = io.BytesIO()
        image.save(buf, kind)
        return buf.getvalue()

    assert is_cut(png(0.4)) and is_cut(png(0.4, kind="WEBP"))
    assert not is_cut(png(0)) and not is_cut(png(0.02)) and not is_cut(png(0, mode="RGB"))
    for damaged in (png(0.4)[:30], png(0.4, kind="WEBP")[:18], b"RIFF\x00\x00\x00\x00WEBPVP8X", b"nothing"):
        assert not is_cut(damaged)


def test_the_age_is_whole_on_the_day_and_says_what_it_counts(client):
    from carassistant import summary

    assert summary.age_years("2021-12-28", date(2026, 12, 28)) == 5 and int(summary.age_years("2021-12-28", date(2026, 12, 27))) == 4
    assert summary.age_years("2025-12-28", date(2026, 12, 28)) == 1 and int(summary.age_years("2024-02-29", date(2025, 2, 28))) == 1
    assert summary.age_years("2030-01-01", date(2026, 1, 1)) is None and summary.age_years("x") is None
    vid = create_vehicle(client)
    data = {"name": "X", "fuel_type": "petrol", "year": "2019", "first_reg": "2022-01-05"}
    client.post(f"/v/{slug(vid)}/vehicle", data=data)
    assert "registered" in client.get(f"/v/{slug(vid)}/vehicle").text.split('class="vd-groups"')[0]


def test_an_older_backup_over_a_car_keeps_the_word_but_no_photo_number(client):
    import io
    import json
    import zipfile

    from carassistant import db, vehiclebackup

    vid = create_vehicle(client)
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as old, zipfile.ZipFile(out, "w") as new:  # the file of an app without the column
        for name in old.namelist():
            data = old.read(name)
            if name.endswith("vehicle.json"):
                doc = json.loads(data)
                assert doc["vehicle"].pop("pass_picture", "?") is None
                data = json.dumps(doc).encode()
            new.writestr(name, data)
    for before, after in (("drawn", "drawn"), ("auto", "auto"), ("7", None)):
        with db.tx() as conn:
            conn.execute("UPDATE vehicles SET pass_picture = ? WHERE id = ?", (before, vid))
            vehiclebackup.replace(conn, out.getvalue(), vid)
            assert conn.execute("SELECT pass_picture FROM vehicles WHERE id = ?", (vid,)).fetchone()[0] == after


def test_a_drive_with_one_reading_counts_no_distance(client):
    vid = create_vehicle(client)
    from carassistant import db, web

    with db.tx() as conn:
        for start, end in ((1000, 1010), (1100, None), (None, 1200), (1300, 1320)):
            conn.execute(
                "INSERT INTO trips(vehicle_id, date, start_km, end_km) VALUES(?,?,?,?)", (vid, date.today().isoformat(), start, end)
            )
        assert web._week_km(conn, vid)[1] == 30


@pytest.mark.parametrize(
    "extra, rows",
    [
        ({}, "22"),
        ({"transmission": "manual"}, "333"),
        ({"transmission": "manual", "body_type": "wagon"}, "4444"),
        ({"transmission": "manual", "body_type": "wagon", "power_kw": 85}, "33322"),
        ({"transmission": "manual", "body_type": "wagon", "power_kw": 85, "drivetrain": "fwd"}, "333333"),
    ],
)
def test_the_tiles_fill_their_rows_however_much_is_known(client, extra, rows):
    from carassistant import db

    vid = create_vehicle(client)  # energy and mileage are known from the start
    with db.tx() as conn:
        for column, value in extra.items():
            conn.execute(f"UPDATE vehicles SET {column} = ? WHERE id = ?", (value, vid))
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert "".join(re.findall(r'<div class="vd-spec [^"]*of(\d)"', html)) == rows


def _set(vid, **columns):
    from carassistant import db

    with db.tx() as conn:
        for column, value in columns.items():
            conn.execute(f"UPDATE vehicles SET {column} = ? WHERE id = ?", (value, vid))


def test_a_value_that_is_not_there_leaves_no_dash_and_no_zero(client):
    vid = create_vehicle(client)
    page = lambda: client.get(f"/v/{slug(vid)}/vehicle").text  # noqa: E731
    _set(vid, hsn="0603")
    assert ">0603<" in page() and "0603 /" not in page()
    _set(vid, hsn=None, tsn="ABC")
    assert ">ABC<" in page() and "/ ABC" not in page()
    _set(vid, hsn="0603")
    assert "0603 / ABC" in page()

    from carassistant import db

    with db.tx() as conn:  # 120 km in four years: the yearly figure rounds to nothing, so it is not said
        conn.execute("UPDATE odometer SET odometer_km = 120 WHERE vehicle_id = ?", (vid,))
    _set(vid, first_reg=f"{date.today().year - 4}-01-01")
    tiles = page().split('class="vd-groups"')[0]
    assert ">120<" in tiles.replace("> 120 <", ">120<") or "120 <small>" in tiles
    assert "/year" not in tiles


def test_an_electric_car_with_a_second_energy_shows_its_tank(client):
    vid = create_vehicle(client, fuel="electric", second="petrol")
    _set(vid, tank_l=45)
    assert "45 L" in client.get(f"/v/{slug(vid)}/vehicle").text.split('class="vd-groups"')[1]


def test_the_tiles_use_labels_short_enough_for_half_a_phone(client):
    from carassistant import i18n

    vid = create_vehicle(client, fuel="electric")
    _set(vid, battery_kwh=42)
    tiles = client.get(f"/v/{slug(vid)}/vehicle").text.split('class="vd-groups"')[0]
    assert ">Battery</span>" in tiles.replace("</svg>Battery", ">Battery") and "Battery capacity" not in tiles
    for lang in ("en", "de", "fr", "pl"):
        word = i18n.translator(lang)
        assert all(len(word(key)) <= 12 and not word(key).startswith("vd.") for key in ("vd.battery", "vd.displacement")), lang


def test_a_vin_is_shown_in_one_piece(client):
    """Owner's order: a VIN is never split - not by spaces, not by elements with a gap, not over two lines."""
    from pathlib import Path

    import carassistant

    vid = create_vehicle(client)
    _set(vid, vin="ABCDEFGH1K1234567")
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    assert re.search(r'<code id="vin-val" class="vin-engraved">ABCDEFGH1K1234567</code>', html)
    css = (Path(carassistant.__file__).parent / "static" / "pc-core.css").read_text(encoding="utf-8")
    rule = re.search(r"^\.vin-engraved \{([^}]*)\}", css, re.M).group(1)
    assert "white-space: nowrap" in rule and "gap:" not in rule and "flex;" not in rule


def test_the_passport_shows_the_entered_inspection_date_not_only_an_estimate(client, monkeypatch):
    from datetime import timedelta

    from carassistant import db, inspection

    monkeypatch.setattr(inspection, "country", lambda: "DE")  # an estimate needs a country with a rule
    vid = create_vehicle(client)
    _set(vid, first_reg="2020-03-01")
    group = lambda: client.get(f"/v/{slug(vid)}/vehicle").text.split('class="vd-groups"')[1].split('class="vd-group-h eq-head"')[0]  # noqa: E731
    assert "Next inspection (estimate)" in group()
    coming = date.today() + timedelta(days=200)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO appointments(vehicle_id, title, kind, due_date, done) VALUES(?, 'MOT', 'inspection', ?, 0)",
            (vid, coming.isoformat()),
        )
    html = group()
    assert ">Next inspection</span>" in html.replace("</svg>Next inspection", ">Next inspection") and "(estimate)" not in html
    assert coming.strftime("%Y") in html and "overdue" not in html
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET due_date = ? WHERE vehicle_id = ?", ((date.today() - timedelta(days=4)).isoformat(), vid))
    assert '<span class="src late">4 days overdue</span>' in group()
    with db.tx() as conn:  # a month as the registration papers name it: no day is invented
        conn.execute("UPDATE appointments SET due_date = '2031-06-30', month_only = 1 WHERE vehicle_id = ?", (vid,))
    assert "2031-06" in group() and "2031-06-30" not in group()


def test_the_emission_class_is_chosen_from_a_list_and_stands_on_the_passport(client):
    vid = create_vehicle(client)
    address = f"/v/{slug(vid)}/vehicle"
    form = client.get(address + "?mode=form").text
    assert 'name="emission_class"' in form and ">Euro 6d-TEMP</option>" in form
    assert "Emission class" not in client.get(address).text  # nothing chosen: no row
    data = {"name": "My Car", "fuel_type": "diesel", "emission_class": "euro6d_temp"}
    assert client.post(address, data=data).status_code == 303
    assert "Euro 6d-TEMP" in client.get(address).text and 'value="euro6d_temp" selected' in client.get(address + "?mode=form").text
    assert client.post(address, data={**data, "emission_class": "euro99"}).status_code == 400
    _set(vid, emission_class="something-from-a-file")  # an unknown word from a restored file is no row and no crash
    page = client.get(address)
    assert page.status_code == 200 and "Emission class" not in page.text


def test_an_electric_car_is_not_asked_for_an_emission_class(client):
    vid = create_vehicle(client, fuel="electric")
    assert 'name="emission_class"' not in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    both = create_vehicle(client, name="Both", fuel="electric", second="petrol")
    assert 'name="emission_class"' in client.get(f"/v/{slug(both)}/vehicle?mode=form").text


def test_an_electric_car_keeps_and_shows_what_was_entered_for_its_engine(client):
    vid = create_vehicle(client, name="Extender", fuel="electric", second="petrol")
    _set(vid, displacement_ccm=647)
    assert "647 cm³" in client.get(f"/v/{slug(vid)}/vehicle").text  # no tile for a car that drives electric first: a row
    pure = create_vehicle(client, name="Pure", fuel="electric")
    _set(pure, co2_g_km=0, emission_class="euro6d")  # from a restored file, or entered while the energy was not chosen yet
    address = f"/v/{slug(pure)}/vehicle"
    form = client.get(address + "?mode=form").text
    assert 'name="co2_g_km"' in form and 'value="euro6d" selected' in form  # asked for while it holds a value ...
    data = {"name": "Pure", "fuel_type": "electric", "co2_g_km": "0", "emission_class": "euro6d"}
    assert client.post(address, data=data).status_code == 303  # ... so the next save keeps it
    page = client.get(address).text
    assert "Euro 6d" in page and "0 g/km" in page


def _passport(client, vid):
    """The page in two parts: the tiles at the top and the groups below (without the equipment)."""
    html = client.get(f"/v/{slug(vid)}/vehicle").text
    top, rest = html.split('class="vd-groups"')
    return top, rest.split('class="vd-group-h eq-head"')[0]


def _words(part):
    return re.sub(r"<[^>]+>", " ", part)


def test_the_weights_the_co2_value_and_the_badge_are_entered_checked_and_shown(client):
    vid = create_vehicle(client)
    address = f"/v/{slug(vid)}/vehicle"
    data = {
        "name": "My Car",
        "fuel_type": "diesel",
        "empty_weight_kg": "1590",
        "gross_weight_kg": "2120",
        "tow_braked_kg": "1800",
        "tow_unbraked_kg": "0",
        "co2_g_km": "0",
        "env_badge": "green",
    }
    assert client.post(address, data=data).status_code == 303
    groups = _words(_passport(client, vid)[1])
    for needle in (
        "Empty weight",
        "1,590 kg",
        "Towing, braked",
        "1,800 kg",
        "Towing, unbraked",
        "0 kg",
        "0 g/km",
        "Environmental badge",
        "Green",
    ):
        assert needle in groups, needle
    form = client.get(address + "?mode=form").text
    assert 'name="empty_weight_kg" inputmode="numeric" maxlength="5" value="1590"' in form and 'value="green" selected' in form
    for field, value in (
        ("empty_weight_kg", "heavy"),
        ("empty_weight_kg", "5"),
        ("tow_braked_kg", "-1"),
        ("tow_unbraked_kg", "1.5"),
        ("co2_g_km", "1000"),
        ("env_badge", "blue"),
    ):
        assert client.post(address, data={**data, field: value}).status_code == 400, (field, value)
    assert client.post(address, data={"name": "My Car", "fuel_type": "diesel"}).status_code == 303
    groups = _words(_passport(client, vid)[1])
    assert "Towing" not in groups and "g/km" not in groups and "badge" not in groups  # nothing entered: no row


def test_an_electric_car_has_a_badge_but_no_co2_value(client):
    vid = create_vehicle(client, fuel="electric")
    form = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert 'name="env_badge"' in form and 'name="co2_g_km"' not in form and 'name="empty_weight_kg"' in form


def test_the_passport_says_every_value_once(client):
    vid = create_vehicle(client)
    data = {
        "name": "My Car",
        "fuel_type": "diesel",
        "plate": "AB-CD 123",
        "engine": "2.0 Example",
        "power_kw": "110",
        "displacement_ccm": "1968",
        "drivetrain": "awd",
        "transmission": "dct",
        "body_type": "wagon",
    }
    assert client.post(f"/v/{slug(vid)}/vehicle", data=data).status_code == 303
    top, groups = _passport(client, vid)
    groups = _words(groups)
    for word in ("All-wheel drive", "Dual-clutch", "Wagon", "Diesel", "AB-CD 123", "2.0 Example", "110 kW", "1,968"):
        assert word not in groups, word
    for word in ("All-wheel drive", "Dual-clutch", "Wagon", "Diesel", "AB-CD 123", "2.0 Example", "110", "1,968"):
        assert word in top, word


def test_the_engine_name_keeps_its_row_where_no_tile_names_it(client):
    vid = create_vehicle(client, fuel="electric")
    data = {"name": "My Car", "fuel_type": "electric", "engine": "Example motor", "battery_kwh": "58"}
    assert client.post(f"/v/{slug(vid)}/vehicle", data=data).status_code == 303
    top, groups = _passport(client, vid)
    assert "Example motor" in _words(groups) and "58" in top and "58" not in _words(groups)


def test_the_numbers_one_types_elsewhere_can_be_copied(client):
    vid = create_vehicle(client)
    data = {"name": "My Car", "fuel_type": "diesel", "hsn": "0603", "tsn": "ABC", "paint_code": "X1X1"}
    assert client.post(f"/v/{slug(vid)}/vehicle", data=data).status_code == 303
    groups = _passport(client, vid)[1]
    assert 'data-copy="0603/ABC"' in groups and 'data-copy="X1X1"' in groups
    assert client.post(f"/v/{slug(vid)}/vehicle", data={"name": "My Car", "fuel_type": "diesel", "tsn": "ABC"}).status_code == 303
    groups = _passport(client, vid)[1]
    assert 'data-copy="ABC"' in groups and groups.count("data-copy=") == 1
