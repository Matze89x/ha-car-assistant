"""The fault texts of one car, delivered by its plugin (faultcatalog.py): control unit + number -> code and text; they explain a scan first, the generic catalog
is the fallback, and the list belongs to that car (and that plugin) only."""

import gzip
import json

import pytest
from fastapi.testclient import TestClient
from tests.test_connectors import hdr, setup
from tests.test_scans import _ts


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


LIST = {
    "version": "1",
    "entries": [
        {"unit": "01", "num": "12ab34", "code": "b1630-02", "en": "Short circuit to ground", "de": "Kurzschluss nach Masse"},
        {"unit": "03", "num": "12AB34", "code": "C1000-00", "en": "Pump relay"},  # (the same number in another unit: another meaning)
    ],
}


def _scan_with(codes: list) -> dict:
    return {"ts": _ts(), "units": [{"id": "01", "name": "Engine", "codes": codes}, {"id": "03", "name": "Brakes", "codes": []}]}


def test_the_feature_is_announced_and_the_state_is_empty_at_first(api):
    token = setup(api)
    assert "fault-catalog-plugin" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    got = api.get("/api/v1/vehicles/1/fault-catalog", headers=hdr(token)).json()
    assert got["version"] is None and got["entries"] == 0


def test_a_list_is_kept_replaced_and_removed(api):
    token = setup(api)
    r = api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    assert r.status_code == 200 and r.json()["entries"] == 2, r.text
    got = api.get("/api/v1/vehicles/1/fault-catalog", headers=hdr(token)).json()
    assert got["version"] == "1" and got["entries"] == 2 and got["updated"]
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json={"version": "2", "entries": LIST["entries"][:1]})
    assert api.get("/api/v1/vehicles/1/fault-catalog", headers=hdr(token)).json()["entries"] == 1
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json={"version": "3", "entries": []})
    got = api.get("/api/v1/vehicles/1/fault-catalog", headers=hdr(token)).json()
    assert got["version"] is None and got["entries"] == 0


def test_a_big_list_may_come_gzipped(api):
    token = setup(api)
    entries = [
        {"unit": "01", "num": f"{i:06X}", "code": f"B{i % 9000:04d}-00", "en": "Text " * 20, "de": "Text " * 20} for i in range(8000)
    ]
    body = gzip.compress(json.dumps({"version": "9", "entries": entries}).encode())
    r = api.post(
        "/api/v1/vehicles/1/fault-catalog",
        headers={**hdr(token), "Content-Encoding": "gzip", "Content-Type": "application/json"},
        content=body,
    )
    assert r.status_code == 200 and r.json()["entries"] == 8000, r.text


@pytest.mark.parametrize(
    "body",
    [
        {"entries": "x"},
        {"entries": [{"unit": "01", "num": "ZZ", "en": "x"}]},  # not hex
        {"entries": [{"unit": "", "num": "12AB34", "en": "x"}]},
        {"entries": [{"unit": "01", "num": "12AB34"}]},  # no text
        {"entries": [{"unit": "01", "num": "12AB34", "en": "x", "code": "no good!"}]},
        {"entries": [], "other": 1},
        [],
    ],
)
def test_a_wrong_list_stores_nothing(api, body):
    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    r = api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=body)
    assert r.status_code == 422
    assert api.get("/api/v1/vehicles/1/fault-catalog", headers=hdr(token)).json()["entries"] == 2  # the old list stays


def test_the_list_explains_a_fault_by_unit_and_number_in_the_language_of_the_page(api):
    from carassistant import db, faultcatalog, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    r = api.post(
        "/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with([{"code": "B1630-02", "num": "0x12ab34", "text": "read text"}])
    )
    assert r.status_code == 200, r.text
    with db.tx() as conn:
        v = scans.view(conn, 1)
        code = v["scan"]["units"][0]["codes"][0]
        assert code["num"] == "12AB34" and code["listed"]["en"] == "Short circuit to ground"
        assert (
            faultcatalog.title(code["listed"], "de") == "Kurzschluss nach Masse"
            and faultcatalog.title(code["listed"], "en-GB") == "Short circuit to ground"
        )
        text, detail, known = scans.listed_headline(code, "de")
        assert (text, detail, known) == ("Kurzschluss nach Masse", "read text", None)
        assert (
            scans.listed_headline({**code, "text": "short circuit to ground"}, "en")[1] == ""
        )  # (what the list says already is no detail)


def test_the_same_number_in_another_unit_is_another_fault_and_an_unknown_one_falls_back(api):
    from carassistant import db, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    body = {
        "ts": _ts(),
        "units": [
            {"id": "03", "codes": [{"code": "C1000-00", "num": "12AB34"}]},
            {"id": "01", "codes": [{"code": "P0420", "num": "FFFFFF"}, "P0171"]},
        ],
    }
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 200
    with db.tx() as conn:
        units = {u["id"]: u for u in scans.view(conn, 1)["scan"]["units"]}
    assert units["03"]["codes"][0]["listed"]["en"] == "Pump relay"
    assert all("listed" not in c for c in units["01"]["codes"])  # (not in the list: the generic catalog explains it as before)


def test_only_the_number_may_come_and_the_code_is_the_one_of_the_list(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    body = _scan_with([{"num": "12AB34"}, {"num": "AAAAAA"}])
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 200
    codes = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"][0]["units"][0]["codes"]
    assert [c["code"] for c in codes] == ["B1630-02", "AAAAAA"] and all("derive" not in c for c in codes)
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with([{"num": "xyz"}])).status_code == 422
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with([{"text": "only text"}])).status_code == 422


def test_the_page_shows_the_text_of_the_list_and_another_car_does_not_get_it(api):
    from tests.test_web import slug as slug_of

    from carassistant import db, faultcatalog

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with([{"code": "B1630-02", "num": "12AB34"}]))
    html = api.get(f"/v/{slug_of(1)}/security", follow_redirects=True).text
    assert "B1630-02" in html and "Short circuit to ground" in html
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles(name) VALUES('Second')")
        other = conn.execute("SELECT MAX(id) AS i FROM vehicles").fetchone()["i"]
        assert faultcatalog.lookup(conn, other, {("01", "12AB34")}) == {}
        assert faultcatalog.lookup(conn, 1, {("01", "12AB34")})


def test_removing_the_plugin_removes_its_list(api):
    from carassistant import db, faultcatalog

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    with db.tx() as conn:
        tid = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = 1").fetchone()["token_id"]
        faultcatalog.forget(conn, 1, tid + 1000)  # (another plugin is removed: the list stays)
        assert faultcatalog.state(conn, 1)["entries"] == 2
        faultcatalog.forget(conn, 1, tid)
        assert faultcatalog.state(conn, 1)["entries"] == 0


def test_every_fault_says_where_its_words_come_from_and_which_plugin_read_it(api):
    from tests.test_web import slug as slug_of

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    codes = [
        {"code": "B1630-02", "num": "12AB34"},  # the list of the plugin
        {"code": "P0420"},  # the general catalog
        {"code": "P1ABC", "text": "Own words of the plugin"},  # only what the plugin said
        {"code": "P1ABD"},  # nothing known
    ]
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with(codes))
    html = api.get(f"/v/{slug_of(1)}/security?tab=diagnosis", follow_redirects=True).text
    assert (
        "Plugin code" in html and "OBDex catalog" not in html
    )  # (the badge of a row only when the plugin brought the text; no word on the general catalog)
    assert "Fault list of the plugin my-plugin" in html and "General fault catalog (OBDex)" in html
    assert "Text sent by the plugin (no entry in a list)" in html and "No description known" in html
    assert "my-plugin" in html and "Read through" not in html  # (which plugin read the control units: its name only)


def test_the_card_of_a_plugin_says_it_reads_the_car_and_brought_a_list(api):
    from carassistant import db, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan_with([{"code": "P0420"}]))
    with db.tx() as conn:
        tid = conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = 1").fetchone()["token_id"]
        mine = {"m": {"name": "my-plugin"}, "token_id": tid}
        other = {"m": {"name": "other"}, "token_id": tid + 1}
        scans.mark_readers(conn, 1, [mine, other])
    assert mine["diag"]["scan_ts"] and mine["diag"]["list"]["entries"] == 2 and mine["diag"]["list"]["version"] == "1"
    assert "diag" not in other


def test_a_text_the_list_has_in_english_only_says_so_on_a_german_page(api):
    from carassistant import db, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/fault-catalog", headers=hdr(token), json=LIST)
    api.post(
        "/api/v1/vehicles/1/scan",
        headers=hdr(token),
        json={"ts": _ts(), "units": [{"id": "03", "name": "Brakes", "codes": [{"code": "C1000-00", "num": "12AB34"}]}]},
    )
    for lang, expected in (("de", "Originaltext (Englisch)"), ("en", "")):
        with db.tx() as conn:
            v = scans.view(conn, 1)
            scans.words(v, __import__("carassistant.i18n", fromlist=["x"]).translator(lang), {}, str, lang)
        assert v["scan"]["units"][0]["codes"][0]["meta"] == expected
