import json

import pytest
from tests.test_web import allow_online

from carassistant import config, db, fuelproviders, stations

FR = {
    "results": [
        {
            "adresse": "2 RUE X",
            "cp": "75010",
            "ville": "Paris",
            "geom": {"lat": 48.879, "lon": 2.37},
            "gazole_prix": 2.162,
            "e10_prix": 1.941,
            "sp95_prix": None,
        },
        {"adresse": "far away", "cp": "1", "ville": "Y", "geom": {"lat": 49.9, "lon": 2.37}, "gazole_prix": 1.0},
        {"adresse": "broken", "geom": {}},
    ]
}


def test_the_shipped_french_provider_reads_a_real_shaped_answer():
    d = fuelproviders.load()["fr"]
    got = fuelproviders.parse(d, FR)
    assert len(got) == 2  # the one without coordinates is dropped
    assert got[0]["name"] == "2 RUE X" and got[0]["address"] == "75010 Paris" and got[0]["prices"] == {"e10": 1.941, "diesel": 2.162}
    params, headers = fuelproviders.request_parts(d, 48.8566, 2.3522, 5, "")
    assert params["where"] == "within_distance(geom, geom'POINT(2.35220 48.85660)', 5km)" and headers == {}


def test_a_definition_must_be_https_and_not_take_over_a_built_in_id():
    base = {"id": "xx", "url": "https://a.example.com/x", "fields": {"lat": "a", "lon": "b"}}
    assert fuelproviders.clean(base)["id"] == "xx"
    for bad in (
        {**base, "url": "http://a.example.com/x"},
        {**base, "id": "osm"},
        {**base, "id": "Bad Id"},
        {**base, "fields": {"lat": "a"}},
        "text",
    ):
        assert fuelproviders.clean(bad) is None


def test_a_file_in_the_data_folder_adds_a_provider_and_a_key_is_needed_when_asked(env, monkeypatch):
    folder = fuelproviders.user_dir()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "xx.json").write_text(
        json.dumps(
            {
                "id": "xx",
                "name": "Example land",
                "countries": ["xx", "ZZ"],
                "url": "https://prices.example.com/api",
                "key": {"header": "X-Key", "url": "https://prices.example.com/key"},
                "params": {"lat": "{lat}", "lon": "{lon}", "r": "{radius_m}"},
                "items": "stations",
                "fields": {"lat": "latitude", "lon": "longitude", "name": "brand"},
                "prices": {"diesel": "price.diesel"},
            }
        )
    )
    (folder / "broken.json").write_text("{not json")
    assert "xx" in fuelproviders.load() and "broken" not in fuelproviders.load()
    assert next(s["id"] for s in stations.sources("ZZ")) == "xx"  # the provider of the country first
    with pytest.raises(stations.StationsError):  # no key yet: nothing is asked
        stations.nearby(10.0, 20.0, 5, "diesel", "xx", "price")
    with db.tx() as conn:
        db.set_setting(conn, "int.fuelkey.xx", "k3y")
    config.forget_settings()
    seen = {}

    class Answer:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "stations": [
                    {"latitude": 10.01, "longitude": 20.0, "brand": "Near", "price": {"diesel": 1.5}},
                    {"latitude": 11, "longitude": 20, "brand": "Far", "price": {"diesel": 1}},
                ]
            }

    def fake(method, url, params=None, data=None, headers=None, timeout=None):
        seen.update(method=method, url=url, params=params, headers=headers)
        return Answer()

    monkeypatch.setattr(stations.requests, "request", fake)
    found, used = stations.nearby(10.0, 20.0, 5, "diesel", "xx", "price")
    assert used == "xx" and [s.name for s in found] == ["Near"] and found[0].price == 1.5  # the far one is outside the radius
    assert seen["headers"]["X-Key"] == "k3y" and seen["params"]["r"] and seen["url"].startswith("https://")


def test_a_service_asked_for_one_fuel_at_a_time_gets_the_code_and_the_price_of_that_fuel(env, monkeypatch):
    d = fuelproviders.load()["at"]
    params, _ = fuelproviders.request_parts(d, 48.2, 16.4, 25, "", "diesel")
    assert params["fuelType"] == "DIE" and fuelproviders.request_parts(d, 48.2, 16.4, 25, "", "e5")[0]["fuelType"] == "SUP"
    answer = [
        {
            "name": "A",
            "open": True,
            "location": {"latitude": 48.2, "longitude": 16.4, "address": "Weg 1", "postalCode": "1010", "city": "Wien"},
            "prices": [{"fuelType": "DIE", "amount": 1.979}],
        }
    ]
    got = fuelproviders.parse(d, answer, "diesel")
    assert got[0]["prices"] == {"diesel": 1.979} and got[0]["address"] == "Weg 1, 1010 Wien" and got[0]["is_open"] is True
    assert stations.fetch_provider(d, 48.2, 16.4, 5, "lpg") == []  # a fuel the service does not have


def test_a_service_with_ONE_price_field_is_a_price_source_too(env):
    """The Austrian service answers for the fuel that was asked for (``price`` + ``fuel_codes``), the French one has a field for every fuel (``prices``): both
    give prices. The pages decide on this flag whether they show a price column, the open sign and the order by price - the Austrian one was taken for a
    source WITHOUT prices, so E-Control users never saw a price."""
    loaded = fuelproviders.load()
    assert loaded["at"]["prices"] == {} and loaded["at"]["price"]  # one field, no map: the case that was missed
    assert fuelproviders.has_prices(loaded["at"]) and fuelproviders.has_prices(loaded["fr"])
    flags = {s["id"]: s["prices"] for s in stations.sources("AT")}
    assert flags["at"] is True and flags["fr"] is True and flags["osm"] is False
    for defn in loaded.values():
        assert fuelproviders.has_prices(defn) == bool(defn["prices"] or defn["price"])


def test_the_fuel_page_shows_the_prices_of_a_service_with_one_price_field(client, monkeypatch):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Diesel Price Car")
    allow_online()  # (the search loads from the internet: only with the permission)
    base = f"/v/{slug(vid)}/fuel"
    client.post("/settings/fuel-defaults", data={"source": "at", "back": base})

    def fake(defn, lat, lon, radius, fuel):  # what the service answers, as stations (one has no price for the fuel)
        return [
            stations.Station("Cheap", "", "Weg 1, 1010 Wien", lat, lon, 1.0, price=1.924, is_open=True),
            stations.Station("Dear", "", "Weg 2, 1010 Wien", lat, lon, 0.5, price=1.956, is_open=True),
            stations.Station("None", "", "Weg 3, 1010 Wien", lat, lon, 2.0, price=None, is_open=True),
        ]

    monkeypatch.setattr(stations, "fetch_provider", fake)
    page = client.get(f"{base}?go=1&lat=48.1&lon=16.3&sort=price").text
    assert (
        page.count('class="stn-p"') == 3 and "1.92<sup>4</sup>" in page and "<b>–</b>" in page
    )  # a price column on every row, a dash where there is no price
    assert page.count('class="stn best"') == 1 and page.index("Cheap") < page.index("Dear") < page.index(
        "None"
    )  # the cheapest marked, no price last
    assert "No price data available" not in page


def test_a_station_list_from_a_source_without_prices_has_no_price_column(client, monkeypatch):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "No Price Car")
    allow_online()  # (the search loads from the internet: only with the permission)
    base = f"/v/{slug(vid)}/fuel"
    monkeypatch.setattr(stations, "fetch_osm", lambda lat, lon, radius: [stations.Station("A", "", "Weg 1", lat, lon, 1.0)])
    page = client.get(f"{base}?go=1&lat=48.1&lon=16.3").text
    assert 'class="stn"' in page and 'class="stn-p"' not in page and "No price data available" in page


def test_fuel_settings_live_on_the_fuel_page_and_keys_work_from_there(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import config

    vid = create_vehicle(client, "Fuel Car")
    back = f"/v/{slug(vid)}/fuel"
    page = client.get(back).text
    assert 'id="fuel-settings"' in page and "settings/fuelkey" in page and "Tankerk" in page  # the cog panel with every source
    r = client.post("/settings/fuelkey", data={"id": "tankerkoenig", "api_key": "abc-123", "back": back}, follow_redirects=False)
    loc = r.headers["location"]
    assert r.status_code == 303 and back in loc and "fs=1" in loc and loc.endswith("#fuel-settings")  # back to the open panel
    assert config.tankerkoenig_key() == "abc-123"
    client.post("/settings/fuel-defaults", data={"source": "fr", "back": back})
    assert config.stored_setting("fuel.source") == "fr"
    client.post("/settings/fuelkey", data={"id": "tankerkoenig", "remove": "1", "back": back})
    assert config.tankerkoenig_key() == ""
    system = client.get("/settings/system").text
    assert "settings/fuelkey" not in system and "settings/tankerkoenig" not in system  # nothing about it any more under System
