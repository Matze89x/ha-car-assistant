"""Breakdown & accident - the integration of the standard source (``stdsource/integrations/emergency``) and its engine in the app (emergency.py,
emergency_web.py): the packs of regions in the package, the readiness of the card, the card itself, its image and PDF, the pages, the minimum version and the
backup. Nothing of it exists for a car that has not installed the integration."""

import io
import json
import zipfile
from pathlib import Path

import pytest
from tests.test_web import create_vehicle, slug

STD = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "stdsource" / "integrations" / "emergency"


def _t(key: str, **kw) -> str:
    from carassistant import i18n

    return i18n.translator("en")(key, **kw)


@pytest.fixture()
def new_app(monkeypatch):
    """An app that is new enough for the package (it asks for 0.7.22; the tests of the minimum itself set their own)."""
    from carassistant import config

    monkeypatch.setattr(config, "app_version", lambda: "0.7.22.1")


def _install(vid: int) -> int:
    from carassistant import addons, db

    with db.tx() as conn:
        return addons.add(conn, vid, addons.parse_package((STD / "plugin.json").read_bytes()))


def _module(vid: int) -> dict:
    from carassistant import db, pagemods

    with db.tx() as conn:
        return pagemods.module(conn, vid, "emergency")


def _row(vid: int, page: str, **data) -> None:
    from carassistant import db, pagemods

    with db.tx() as conn:
        mod = pagemods.module(conn, vid, "emergency")
        pagemods.add(conn, vid, "emergency", pagemods.page_of(mod, page), data)


def _contact(vid: int, role: str, name: str, phone: str = "", number: str = "", notes: str = "") -> None:
    _row(vid, "contacts", role=role, name=name, phone=phone, number=number, notes=notes)


def _vehicle(vid: int):
    from carassistant import db

    with db.tx() as conn:
        return conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()


def _settings(vid: int, **values) -> None:
    """What the person typed on the settings page of the integration."""
    from carassistant import db

    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE vehicle_id = ? AND addon_id = 'emergency'", (json.dumps(values), vid))


def _fill(vid: int) -> None:
    """Everything the card needs: the plate is there from the form, the VIN and the two required contacts are added."""
    from carassistant import db

    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = 'WXX00000000000001' WHERE id = ?", (vid,))
    _contact(vid, "person", "Alex Example", "+49 170 1234567")
    _contact(vid, "insurance", "Example Insurance", "0800 123 456", number="POL-1")


def _car(client, name="My Car", fuel="diesel") -> int:
    vid = create_vehicle(client, name, fuel)
    _install(vid)
    return vid


# ------------------------------------------------------------------ the package


def test_the_package_is_clean_and_asks_for_a_new_enough_app():
    from carassistant import addons

    manifest = addons.parse_package((STD / "plugin.json").read_bytes())
    assert manifest["kind"] == "integration" and manifest["min_app"] == "0.7.22" and manifest["nav"]
    assert [(p["id"], p.get("kind")) for p in manifest["pages"]] == [
        ("card", "emergency"),
        ("checklist", "checklist"),
        ("contacts", None),
        ("records", None),
    ]
    raw = json.loads((STD / "plugin.json").read_text(encoding="utf-8"))
    for before, after in zip(
        raw["emergency"]["regions"], manifest["emergency"]["regions"], strict=True
    ):  # nothing of the packs is dropped by the cleaner
        assert before["id"] == after["id"] and before.get("extends") == after.get("extends")
        assert [n["id"] for n in before["numbers"]] == [n["id"] for n in after["numbers"]]
        assert {k: len(v["steps"]) for k, v in (before.get("lists") or {}).items()} == {
            k: len(v["steps"]) for k, v in after["lists"].items()
        }
    assert [o["value"] for o in next(f for f in manifest["settings"] if f["key"] == "region")["options"]] == [
        "auto",
        *[r["id"] for r in manifest["emergency"]["regions"]],
    ]


def test_it_is_in_the_list_of_the_standard_source_and_not_installed(client):
    from carassistant import db

    index = json.loads((STD.parent / "index.json").read_text(encoding="utf-8"))
    entry = next(p for p in index["packages"] if p["id"] == "emergency")
    assert entry["min_app"] == "0.7.22" and entry["version"] == json.loads((STD / "plugin.json").read_text(encoding="utf-8"))["version"]
    vid = create_vehicle(client)
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM vehicle_addons WHERE vehicle_id = ?", (vid,)).fetchone() is None  # offered, never pre-installed
    for path in ("emergency", "emergency/checklist", "emergency/card.png"):
        assert client.get(f"/v/{slug(vid)}/{path}").status_code == 404  # no page of the area exists without the integration
    assert client.get(f"/v/{slug(vid)}/pages/emergency/card").status_code in (
        303,
        302,
    )  # a page of a package that is not there leads to the list


def test_a_package_that_is_too_new_for_the_app_is_refused(client, monkeypatch):
    from carassistant import addons, config, db

    monkeypatch.setattr(config, "app_version", lambda: "0.7.21")
    vid = create_vehicle(client)
    with db.tx() as conn, pytest.raises(addons.AddonError) as why:
        addons.add(conn, vid, addons.parse_package((STD / "plugin.json").read_bytes()))
    assert why.value.args[0] == "addon.err_min_app"
    monkeypatch.setattr(config, "app_version", lambda: "0.7.22.3")  # the Developer add-on counts further than its release
    assert _install(vid)


def test_a_card_page_without_regions_is_a_page_without_data(env):
    from carassistant import addons

    manifest = addons.parse_package(
        json.dumps(
            {
                "id": "no-data",
                "kind": "integration",
                "name": "N",
                "version": "1",
                "pages": [{"id": "card", "kind": "emergency", "title": "Card"}],
            }
        ).encode()
    )
    assert "emergency" not in manifest and manifest["pages"][0]["kind"] == "emergency"
    plugin = addons.parse_package(  # only an integration draws such pages: a plugin has none
        json.dumps(
            {
                "id": "no-data",
                "kind": "plugin",
                "name": "N",
                "version": "1",
                "pages": [{"id": "card", "kind": "emergency", "title": "Card"}],
                "emergency": {"regions": []},
            }
        ).encode()
    )
    assert "emergency" not in plugin


def test_the_cleaner_keeps_data_only(env):
    from carassistant import addons

    clean = addons.clean_emergency(
        {
            "regions": [
                {
                    "id": "ex",
                    "extends": "world",
                    "name": {"en": "Example", "<bad>": "x", "de": 5},
                    "numbers": [
                        {"id": "a", "number": "112", "label": {"en": "Emergency"}},
                        {"id": "b", "number": "call me", "label": {"en": "x"}},
                        {"id": "A", "number": "110"},
                    ],
                    "lists": {
                        "fire": {"title": {"en": "Fire"}, "steps": [{"en": "Get out"}, {}, "plain"], "only": "diesel"},
                        "Bad Key": {"steps": [{"en": "x"}]},
                        "empty": {"steps": []},
                    },
                },
                {"id": "ex", "name": {"en": "twice"}},
                {"name": {"en": "no id"}},
            ]
        }
    )
    assert [r["id"] for r in clean["regions"]] == ["ex"]
    region = clean["regions"][0]
    assert region["name"] == {"en": "Example"} and region["extends"] == "world"
    assert [n["id"] for n in region["numbers"]] == ["a"]  # a number is digits; an id is a key
    assert (
        list(region["lists"]) == ["fire"]
        and region["lists"]["fire"]["steps"] == [{"en": "Get out"}]
        and "only" not in region["lists"]["fire"]
    )
    assert addons.clean_emergency("nonsense") == {} and addons.clean_emergency({"regions": []}) == {}


def test_the_choices_of_a_select_speak_the_language_of_the_page(env):
    from carassistant import addons, pagemods

    manifest = addons.parse_package((STD / "plugin.json").read_bytes())
    mod = {"addon_id": "emergency", "pages": manifest["pages"], "name": "x"}
    role = next(f for f in pagemods.localize(mod, "de")["pages"][2]["fields"] if f["key"] == "role")
    assert [o["label"] for o in role["options"]] == ["Kontaktperson", "Pannendienst", "Versicherung", "Werkstatt", "Sonstige"]
    role = next(f for f in pagemods.localize(mod, "en")["pages"][2]["fields"] if f["key"] == "role")
    assert role["options"][0]["label"] == "Contact person" and role["options"][0]["value"] == "person"
    region = next(f for f in manifest["settings"] if f["key"] == "region")
    assert region["options"][3]["l10n"]["de"]["label"] == "Deutschland"


# ------------------------------------------------------------------ the packs


def test_packs_extend_each_other(client, new_app):
    from carassistant import emergency

    vid = _car(client)
    mod = _module(vid)
    de = emergency.pack(mod, "de")
    assert {"police", "emergency", "doctor"} <= {n["id"] for n in de["numbers"]}  # its own ...
    assert set(de["lists"]) == {"accident", "breakdown", "fire", "electric"}  # ... and what it builds on
    raw = {r["id"]: r for r in mod["emergency"]["regions"]}
    assert de["lists"]["accident"] is raw["de"]["lists"]["accident"]  # the pack asked for has the last word
    assert emergency.pack(mod, "eu")["lists"]["accident"] is raw["eu"]["lists"]["accident"]
    assert emergency.pack(mod, "nowhere")["id"] == "world"  # an unknown region is the base, not an error


def test_every_pack_is_well_formed(client, new_app):
    """A new country is a new pack: every list has steps and an English text (the fallback), every number has digits."""
    from carassistant import emergency

    for region in _module(_car(client))["emergency"]["regions"]:
        assert emergency.say(region["name"], "xx") and "en" in region["name"] and "de" in region["name"]
        for n in region["numbers"]:
            assert emergency.PHONE.fullmatch(n["number"]) and "en" in n["label"], n
        for lst in region["lists"].values():
            assert lst["steps"] and "en" in lst["title"], region["id"]
            assert all("en" in step and "de" in step for step in lst["steps"]), region["id"]


def test_texts_fall_back_to_english_then_to_the_first(env):
    from carassistant import emergency

    assert emergency.say({"en": "Hello", "de": "Hallo"}, "de") == "Hallo"
    assert emergency.say({"en": "Hello"}, "fr") == "Hello"
    assert emergency.say({"de": "Hallo"}, "fr") == "Hallo"
    assert emergency.say({"en": "Hello", "pt": "Ola"}, "pt-BR") == "Ola"
    assert emergency.say("plain", "de") == "plain" and emergency.say(None, "de") == ""


def test_the_region_follows_the_country_of_the_app_before_the_language(client, new_app, monkeypatch):
    """Home Assistant knows the country (or the person chose one in Settings -> System -> Region): English with Poland as the country gets the Polish pack."""
    from carassistant import config, countries, db, emergency, ha

    vid = _car(client)
    mod = _module(vid)
    monkeypatch.setattr(ha, "available", lambda: True)
    monkeypatch.setattr(ha, "country", lambda: "PL")
    assert emergency.default_region(mod, "en") == "pl"
    monkeypatch.setattr(ha, "country", lambda: "FR")  # a country without a pack of its own: Europe, whatever the language
    for lang in ("de", "pl", "en"):
        assert emergency.default_region(mod, lang) == "eu"
    with db.tx() as conn:
        db.set_setting(conn, countries.SETTING, countries.NONE)
    config.forget_settings()
    assert emergency.default_region(mod, "de") == "eu"  # "another country" is a choice, too: Europe, not the pack of the language
    with db.tx() as conn:
        db.set_setting(conn, countries.SETTING, "DE")
    config.forget_settings()
    assert emergency.default_region(mod, "en") == "de"  # the choice of the person wins over Home Assistant


def test_the_region_follows_the_language_until_one_is_chosen(client, new_app):
    from carassistant import db, emergency

    vid = _car(client)
    mod = _module(vid)
    assert emergency.default_region(mod, "de") == "de" and emergency.default_region(mod, "en") == "eu"
    assert emergency.default_region(mod, "pl") == "pl"  # the pack of Poland (997, 998, 999, 112) on top of the checklists of Europe
    numbers = {n["number"] for n in emergency.pack(mod, "pl")["numbers"]}
    assert {"997", "998", "999", "112"} <= numbers
    assert emergency.pack(mod, "pl")["lists"].keys() == emergency.pack(mod, "eu")["lists"].keys()
    with db.tx() as conn:
        assert emergency.settings(conn, vid, mod, "de")["region"] == "de" and emergency.settings(conn, vid, mod, "en")["region"] == "eu"
    _settings(vid, region="world", medical="  O positive \n\n  no allergies ", note="line one\n\n  line  two ")
    with db.tx() as conn:
        saved = emergency.settings(conn, vid, mod, "de")
    assert saved["region"] == "world" and saved["medical"] == "O positive no allergies" and saved["note"] == "line one\nline two"
    _settings(vid, region="bogus", medical="x" * 900, note="y" * 900)
    with db.tx() as conn:
        clean = emergency.settings(conn, vid, mod, "en")
    assert clean["region"] == "eu" and len(clean["medical"]) == emergency.MEDICAL_MAX and len(clean["note"]) == emergency.NOTE_MAX


def test_the_settings_page_of_the_integration_holds_the_three_choices(client, new_app):
    from carassistant import addons, db

    vid = _car(client)
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings")
    assert page.status_code == 200 and "O positive" not in page.text and "Medical note" in page.text and "Deutschland" not in page.text
    saved = client.post(
        f"/v/{slug(vid)}/plugins/{pk}/setup", data={"region": "de", "medical": "Allergic to penicillin", "note": "Dog in the car"}
    )
    assert saved.status_code == 303
    card = client.get(f"/v/{slug(vid)}/pages/emergency/card").text
    assert "Allergic to penicillin" in card and "Dog in the car" in card and "110" in card and "Germany" in card


def test_the_checklist_for_an_electric_car_is_left_out_for_others(client, new_app):
    from carassistant import db, emergency

    diesel = _car(client, "Diesel", "diesel")
    ev = _car(client, "Volt", "electric")
    with db.tx() as conn:
        keys_diesel = [x["key"] for x in emergency.checklists(conn, _vehicle(diesel), _module(diesel), "en")]
        keys_ev = [x["key"] for x in emergency.checklists(conn, _vehicle(ev), _module(ev), "en")]
    assert keys_diesel == ["accident", "breakdown", "fire"]
    assert keys_ev == ["accident", "breakdown", "fire", "electric"]


# ------------------------------------------------------------------ readiness and the card


def test_the_card_needs_plate_vin_a_person_and_the_insurer(client, new_app):
    from carassistant import db, emergency

    vid = _car(client)
    mod = _module(vid)
    with db.tx() as conn:
        ready = emergency.readiness(conn, _vehicle(vid), mod)
    assert not ready["ok"] and [m["key"] for m in ready["missing"]] == ["vin", "person", "insurance"]
    _contact(vid, "person", "Alex Example", "not a number")  # a phone number that is none does not count
    _contact(vid, "insurance", "Example Insurance", "0800 123 456")
    with db.tx() as conn:
        assert [m["key"] for m in emergency.readiness(conn, _vehicle(vid), mod)["missing"]] == ["vin", "person"]
    _fill(vid)
    with db.tx() as conn:
        ready = emergency.readiness(conn, _vehicle(vid), mod)
    assert ready["ok"] and not ready["missing"]
    assert [i["key"] for i in ready["items"] if not i["ok"]] == ["breakdown"]  # recommended, never keeps the card back


def test_the_card_is_made_from_what_is_there(client, new_app):
    from carassistant import db, emergency

    vid = _car(client)
    mod = _module(vid)
    _fill(vid)
    _contact(vid, "breakdown", "Example Rescue", "+49 800 111 222", notes="Member since 2020")
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fixed_costs (vehicle_id, title, cost_kind, cost, every, start_date, contract_no) VALUES (?, 'Cover', 'insurance', 40, 'month', '2026-01-01', 'FIX-77')",
            (vid,),
        )
    _row(vid, "contacts", role="insurance", name="Second Insurer", phone="0800 999 999")  # no number of its own: the fixed costs have one
    _settings(vid, region="de", medical="O positive", note="Child seat in the back")
    with db.tx() as conn:
        card = emergency.card(conn, _vehicle(vid), mod, _t, "en")
    assert card["plate"] == "B-XY 1" and card["vin"] == "WXX00000000000001"
    assert [s["role"] for s in card["rows"]] == ["person", "breakdown", "insurance"]  # the person first
    assert [i["number"] for i in card["rows"][2]["items"]] == [
        "POL-1",
        "FIX-77",
    ]  # nothing is typed twice: the policy number of the fixed costs
    assert card["rows"][1]["items"][0]["notes"] == "Member since 2020"
    assert card["region"] == "Germany" and {n["number"] for n in card["numbers"]} >= {"112", "110"}
    assert card["medical"] == "O positive" and card["note"] == "Child seat in the back"
    assert card["energy"]  # the kind of energy is written out


def test_a_phone_link_holds_digits_and_a_plus_only(env):
    from carassistant import emergency

    assert emergency.tel("+49 (170) 123-45 67") == "+491701234567" and emergency.tel(None) == ""


def test_the_image_and_the_pdf(client, new_app):
    from carassistant import db, emergency

    vid = _car(client)
    _fill(vid)
    with db.tx() as conn:
        card = emergency.card(conn, _vehicle(vid), _module(vid), _t, "en")
    png = emergency.png(card, _t)
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 5000
    assert emergency.pdf(card, _t)[:5] == b"%PDF-"


# ------------------------------------------------------------------ the pages


def test_the_pages_say_what_is_missing_and_hold_the_card_back(client, new_app):
    vid = _car(client)
    s = slug(vid)
    page = client.get(f"/v/{s}/pages/emergency/card")
    assert page.status_code == 200
    assert _t("em.not_ready_h") in page.text and _t("em.get_image") not in page.text  # no buttons while something is missing
    for kind in ("png", "pdf"):
        back = client.get(f"/v/{s}/pages/emergency/card/card.{kind}")
        assert (
            back.status_code == 303
            and f"/v/{s}/pages/emergency/card" in back.headers["location"]
            and "err_not_ready" in back.headers["location"]
        )


def test_a_complete_card_is_handed_out(client, new_app):
    vid = _car(client)
    _fill(vid)
    s = slug(vid)
    page = client.get(f"/v/{s}/pages/emergency/card")
    assert page.status_code == 200 and _t("em.ready_h") in page.text and f"/v/{s}/pages/emergency/card/card.png" in page.text
    assert 'href="tel:+491701234567"' in page.text  # a call button for the person to tell
    assert f"/v/{s}/pages/emergency/contacts" in client.get(f"/v/{s}/pages/emergency/card").text  # the way to the contacts
    png = client.get(f"/v/{s}/pages/emergency/card/card.png")
    assert png.status_code == 200 and png.headers["content-type"] == "image/png" and png.content[:4] == b"\x89PNG"
    assert png.headers["cache-control"] == "no-store"
    pdf = client.get(f"/v/{s}/pages/emergency/card/card.pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content[:5] == b"%PDF-"
    assert "attachment" in pdf.headers["content-disposition"] and "b-xy-1" in pdf.headers["content-disposition"]
    assert client.get(f"/v/{s}/pages/emergency/contacts/card.png").status_code == 404  # only the page of the card hands out the card


def test_the_checklist_page_shows_one_list_at_a_time(client, new_app):
    vid = _car(client, "Volt", "electric")
    s = slug(vid)
    first = client.get(f"/v/{s}/pages/emergency/checklist")
    assert first.status_code == 200 and 'type="checkbox"' in first.text and "tel:" in first.text
    assert _t("em.disclaimer") in first.text
    electric = client.get(f"/v/{s}/pages/emergency/checklist?show=electric")
    assert electric.status_code == 200 and "high-voltage" in electric.text.lower()
    assert "high-voltage" not in first.text.lower()  # the first list (after an accident) is another one
    other = client.get(f"/v/{s}/pages/emergency/checklist?show=nonsense")
    assert other.status_code == 200 and "high-voltage" not in other.text.lower()  # an unknown list is the first one


def test_the_contacts_and_the_records_are_pages_of_the_package(client, new_app):
    vid = _car(client)
    s = slug(vid)
    r = client.post(f"/v/{s}/pages/emergency/contacts", data={"role": "breakdown", "name": "Example Rescue", "phone": "+49 800 111 222"})
    assert r.status_code == 303
    page = client.get(f"/v/{s}/pages/emergency/contacts").text
    assert "Example Rescue" in page and "Breakdown service" in page  # the words of the choice, not its short name
    r = client.post(
        f"/v/{s}/pages/emergency/records",
        data={"date": "2026-11-01", "what": "accident", "place": "Main Street", "status": "reported", "claim_no": "C-1"},
    )
    assert r.status_code == 303
    page = client.get(f"/v/{s}/pages/emergency/records").text
    assert "Main Street" in page and "Accident" in page and "Reported" in page


def test_the_four_pages_are_one_tab_bar(client, new_app):
    vid = _car(client)
    s = slug(vid)
    for page in ("card", "checklist", "contacts", "records"):
        text = client.get(f"/v/{s}/pages/emergency/{page}").text
        for tab in ("Emergency card", "Checklist", "Contacts", "Records"):
            assert tab in text, (page, tab)  # every page names the others


def test_it_is_in_more_only_while_it_runs(client, new_app):
    from carassistant import addons, db

    vid = _car(client)
    s = slug(vid)
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    assert client.get(f"/v/{s}/pages/emergency/card").status_code == 200
    client.post(f"/v/{s}/plugins/{pk}/active", data={"on": "0"})
    assert client.get(f"/v/{s}/pages/emergency/card").status_code in (303, 302)  # switched off: no page
    assert client.get(f"/v/{s}/pages/emergency/card/card.pdf").status_code == 404


def test_the_data_goes_with_the_car_backup(client, new_app):
    from carassistant import db, vehiclebackup

    vid = _car(client)
    _fill(vid)
    _settings(vid, region="de", medical="O positive", note="")
    _row(vid, "records", what="accident", date="2026-11-01", place="Main Street")
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
    data = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("vehicle.json"))
    rows = [r["data"] for r in data["modules"] if r["addon_id"] == "emergency"]
    assert {r["name"] for r in rows if "name" in r} == {"Alex Example", "Example Insurance"}
    assert any(r.get("place") == "Main Street" for r in rows)
    assert (
        data["addons"][0]["settings"]["medical"] == "O positive"
    )  # the choices (region, medical note) are the settings of the integration
