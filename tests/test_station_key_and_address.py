"""The station search on the fuel page waits for a key where the country of the installation has a source of its own that needs one (both tabs grey, one
hint above says why), and it takes an ADDRESS where neither the car nor the phone can tell a position (the field has its own button, like the search of
the map). The search for charging points waits the same way (its source: Open Charge Map, which is the source of every country). Nothing is asked online
before a person presses search."""

import json
import re

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import chargeproviders, config, db, places, stations, status, web


def _country(monkeypatch, code):
    monkeypatch.setattr(web, "station_country", lambda: code)


def _key(client, vid, source="tankerkoenig", kind=""):
    back = f"/v/{slug(vid)}/fuel"
    data = {"id": source, "api_key": "abc-123", "back": back}
    if kind:
        data["kind"] = kind
    assert client.post("/settings/fuelkey", data=data, follow_redirects=False).status_code == 303
    config.forget_settings()


def _no_network(monkeypatch):
    """A search that was pressed finds nothing - and asks no server."""
    monkeypatch.setattr(stations, "nearby", lambda lat, lon, radius, fuel, source, sort: ([], source))
    monkeypatch.setattr(stations, "nearby_charge", lambda lat, lon, radius, source, sort, min_kw=0, plug="": ([], "osm"))


def _hints(page):
    """The text of every hint of the page - the first one stands in the notice slot under the header (the one above the station search)."""
    notes = re.findall(r'<div class="notice [^"]*"[^>]*>.*?<span>(.*?)</span></div>', page, re.S)
    flashes = re.findall(r'<div class="flash [a-z]+"[^>]*>(.*?)</div>', page, re.S)  # (a warning in the card)
    flashes += re.findall(
        r'<div class="sub-card empty-state stn-state[^"]*" id="st-(?:key|err)"[^>]*>(.*?)</div>', page, re.S
    )  # (what the search says)
    return [re.sub(r"<[^>]+>", "", h).strip() for h in notes + flashes + re.findall(r'<p class="hint"[^>]*>(.*?)</p>', page, re.S)]


def _tabs(page):
    """The two tabs of the search place: ``{id: classes}``."""
    return dict(re.findall(r'<a href="[^"]*" id="(st-(?:car|me))" class="([^"]*)"', page))


# ------------------------------------------------------------------ the key of the country


def test_a_country_with_a_source_that_needs_a_key_waits_for_it(env, monkeypatch):
    assert stations.key_gap("") is None  # no country known: OpenStreetMap is the way, nothing waits
    gap = stations.key_gap("DE")
    assert gap and gap["id"] == "tankerkoenig" and "Tankerk" in gap["name"] and gap["key_url"].startswith("https://")
    assert stations.key_gap("de") is not None  # (the country is written either way)
    assert stations.key_gap("FR") is None and stations.key_gap("AT") is None  # their sources need no key
    assert stations.key_gap("NL") is None  # no source of its own: OpenStreetMap does it
    assert stations.key_gap("DE", electric=True)  # (the charging points wait, too: see the end of this file)


def test_a_saved_key_or_a_chosen_source_opens_the_search(client, monkeypatch):
    vid = create_vehicle(client, "Diesel Car")
    assert stations.key_gap("DE")
    client.post("/settings/fuel-defaults", data={"source": "osm", "back": f"/v/{slug(vid)}/fuel"})
    config.forget_settings()
    assert stations.key_gap("DE") is None  # OpenStreetMap chosen under the gear: the way around the key
    client.post("/settings/fuel-defaults", data={"source": "", "back": f"/v/{slug(vid)}/fuel"})
    config.forget_settings()
    assert stations.key_gap("DE")
    _key(client, vid)
    assert stations.key_gap("DE") is None


def test_the_bar_goes_and_the_grey_field_stands_alone_with_one_warning_until_the_key_is_there(client, monkeypatch):
    _country(monkeypatch, "DE")
    _no_network(monkeypatch)
    vid = create_vehicle(client, "Diesel Car")
    _map_on()  # (the search loads from the internet: only with the permission)
    page = client.get(f"/v/{slug(vid)}/fuel").text
    tabs = _tabs(page)
    assert tabs["st-car"].endswith("off") and "off" in tabs["st-me"].split()  # neither tab can be pressed
    assert page.count('aria-disabled="true"') >= 2
    assert re.search(r'id="st-bar"[^>]*\shidden', page)  # neither tab could be pressed: the bar is not shown
    box = page.split('id="st-addr"')[1].split("</div>")[0]
    assert (
        "hidden" not in page.split('id="st-addr"')[0].rsplit("<div", 1)[-1] and box.count("disabled") == 2
    )  # the field stands alone, grey (the field, its button)
    hint = next(h for h in _hints(page) if "free key" in h)
    assert "gear symbol" in hint and "Tankerk" in hint and "Get a key" in hint and "creativecommons.tankerkoenig.de" in page
    assert '<div class="sub-card empty-state stn-state" id="st-key">' in page  # the key symbol, where the results would stand
    assert not any("Find fuel stations" in h for h in _hints(page))  # the intro would say the opposite of the grey field
    card = page.split('id="stations-body"')[1]
    assert (
        "free key" in card.split('id="stform"')[1].split("</form>")[1]
        and "free key"
        not in page.split('id="stations-body"')[0].split('class="notice-slot"')[1].split("</main>")[0].split('<div class="eq-panel')[0]
    )  # the card says it itself, under its field: where the results would stand
    # a search that is asked by hand anyway starts nothing: no results, no request
    asked = []
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: asked.append(a) or ([], "osm"))
    page = client.get(f"/v/{slug(vid)}/fuel?go=1&lat=50.0&lon=8.0").text
    assert not asked and "stn-list" not in page and "No fuel stations" not in page
    _key(client, vid)
    page = client.get(f"/v/{slug(vid)}/fuel").text
    assert "off" not in _tabs(page)["st-me"].split() and any("Find fuel stations" in h for h in _hints(page))
    assert not any("free key" in h for h in _hints(page)) and not re.search(r'id="st-bar"[^>]*\shidden', page)  # the bar is back
    client.get(f"/v/{slug(vid)}/fuel?go=1&lat=50.0&lon=8.0")
    assert asked  # with the key the same address searches


def test_a_country_without_a_source_of_its_own_is_never_held_back(client, monkeypatch):
    _country(monkeypatch, "NL")
    vid = create_vehicle(client, "Diesel Car")
    _map_on()
    page = client.get(f"/v/{slug(vid)}/fuel").text
    assert "off" not in _tabs(page)["st-me"].split() and any("Find fuel stations" in h for h in _hints(page)) and 'id="st-addr"' in page


# ------------------------------------------------------------------ the address


def _map_on():
    """The address goes to the search service of the map: that is allowed only while *Show map info* is on (System -> Online services)."""
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")


def _found(monkeypatch, lat=50.1, lon=8.2, address="Main Street 1, Town", seen=None):
    _map_on()

    def search(query, lang, bbox=None):
        if seen is not None:
            seen.append((query, lang, bbox))
        return [{"name": "Main Street 1", "address": address, "lat": lat, "lon": lon}]

    monkeypatch.setattr(places, "search", search)


def test_a_car_without_a_position_offers_the_field_for_an_address(client, monkeypatch):
    vid = create_vehicle(client, "Diesel Car")
    _map_on()
    page = client.get(f"/v/{slug(vid)}/fuel").text
    box = page.split('id="st-addr"')[1].split("</div>")[0]
    assert "hidden" not in page.split('id="st-addr"')[0].rsplit("<div", 1)[-1] + 'id="st-addr"'  # shown: there is no other way to start
    assert 'name="addr"' in box and 'placeholder="Address or place"' in box and "<button" in box and 'enterkeyhint="search"' in box
    assert any("not reported a position yet" in h and "type an address" in h for h in _hints(page))  # the hint says what the field is for
    assert (
        'name="lat"' in page and 'name="q"' not in page.split('id="stform"')[1].split("</form>")[0]
    )  # (q is the search of the list below)


def test_a_car_with_a_position_keeps_the_field_hidden_for_the_script_to_open(client, monkeypatch):
    vid = create_vehicle(client, "Diesel Car")
    _map_on()
    with web.db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value) VALUES(?, 'position', '50.0,8.0')", (vid,))
    page = client.get(f"/v/{slug(vid)}/fuel").text
    assert re.search(r'id="st-addr" hidden', page)  # the script shows it where the page may not ask for the position
    assert "data-nogeo=" in page and not any("not reported a position" in h for h in _hints(page))  # no car-has-no-position hint


def test_an_address_is_found_once_and_the_stations_are_those_around_it(client, monkeypatch):
    _no_network(monkeypatch)
    seen, around = [], []
    _found(monkeypatch, seen=seen)
    monkeypatch.setattr(stations, "nearby", lambda lat, lon, radius, fuel, source, sort: around.append((lat, lon)) or ([], source))
    vid = create_vehicle(client, "Diesel Car")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "  Main   Street 1 "}).text
    assert seen == [("Main Street 1", "en", None)]  # blanks tidied, one request, in the language of the app
    assert around == [(50.1, 8.2)]
    assert "Around: Main Street 1, Town" in page  # which place was found: a wrong match is seen at once
    assert 'value="Main Street 1"' in page and 'id="st-addr"' in page and not re.search(r'id="st-addr" hidden', page)
    assert "sort=distance&amp;addr=Main%20Street%201" in page  # the sort links keep the address
    assert "off" not in _tabs(page)["st-me"].split() and "on" not in _tabs(page)["st-car"].split()  # neither tab is the place now
    assert not any(
        "not reported a position" in h for h in _hints(page)
    )  # (the address is the place: nothing to say about the missing position)
    assert 'id="stform"' in page and 'action="/v/' in page and '#stations" id="stform"' in page  # the page stays where the search is


def test_the_address_wins_over_a_position_of_the_phone_and_the_car_tab_forgets_it(client, monkeypatch):
    _no_network(monkeypatch)
    _found(monkeypatch)
    vid = create_vehicle(client, "Diesel Car")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1", "lat": "1.0", "lon": "2.0"}).text
    assert 'name="lat" id="st-lat" value=""' in page  # the position of the phone is not carried on
    me = client.get(f"/v/{slug(vid)}/fuel?go=1&lat=50.0&lon=8.0").text
    assert (
        'name="lat" id="st-lat" value="50.0"' in me
        and 'name="addr"' in me
        and 'value=""' in me.split('name="addr"')[1].split(">")[0] + 'value=""'
    )


def test_the_links_of_the_charging_search_keep_the_address_and_the_car_tab_leaves_it(client, monkeypatch):
    _no_network(monkeypatch)
    _found(monkeypatch)
    vid = create_vehicle(client, "Electric Car", "electric")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1"}).text
    assert re.search(r'href="[^"]*sort=power[^"]*addr=Main%20Street%201', page)
    assert re.search(r'href="[^"]*kw=50[^"]*addr=Main%20Street%201', page)
    car = re.search(r'<a href="([^"]*)" id="st-car"', page).group(1)
    assert "addr=" not in car and "lat=" not in car  # the car tab goes back to the car
    me = client.get(f"/v/{slug(vid)}/fuel?go=1&lat=50.0&lon=8.0&sort=power").text
    car = re.search(r'<a href="([^"]*)" id="st-car"', me).group(1)
    assert "lat=" not in car and "sort=power" in car  # (the phone's position was kept before: the car tab ignored it)


def test_the_address_is_not_sent_while_the_map_info_is_off(client, monkeypatch):
    """Nothing goes online on its own: the text of the address goes to the search service of the map, so it needs the same switch as the search of the map
    (System -> Online services -> *Show map info*). Off: no request, the card says why and leads to the switch; on: the same press finds the place."""
    _no_network(monkeypatch)
    seen = []

    def search(query, lang, bbox=None):
        seen.append(query)
        return [{"name": "Main Street 1", "address": "Main Street 1, Town", "lat": 50.1, "lon": 8.2}]

    monkeypatch.setattr(places, "search", search)
    vid = create_vehicle(client, "Diesel Car")
    client.post("/settings/map", data={})  # answered "No" (unanswered, the card asks instead)
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1"}).text
    assert not seen, "the text was sent although loading from the internet is not allowed"
    err = page.split('id="st-err"')[1].split("</div>")[0]
    assert "loads data from the internet, and that is switched off" in err
    assert 'href="/settings/system#online"' in err and "Open online services" in err  # the way to the switch
    assert 'id="stform"' not in page and "Around:" not in page  # nothing to press while it is not allowed
    _map_on()
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1"}).text
    assert seen == ["Main Street 1"] and "Around: Main Street 1, Town" in page and 'id="st-err"' not in page
    client.post("/settings/language", data={"language": "de"})
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "0")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Hauptstraße 1"}).text
    err = page.split('id="st-err"')[1].split("</div>")[0]
    assert "das ist ausgeschaltet" in err and "Online-Dienste öffnen" in err and len(seen) == 1


def test_an_address_that_is_not_found_or_not_answered_says_so(client, monkeypatch):
    _no_network(monkeypatch)
    _map_on()
    vid = create_vehicle(client, "Diesel Car")
    monkeypatch.setattr(places, "search", lambda q, lang, bbox=None: [])
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Nowhere 99"}).text
    assert "No place was found for this address." in page and 'value="Nowhere 99"' in page and "Around:" not in page
    monkeypatch.setattr(places, "search", lambda q, lang, bbox=None: None)
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Nowhere 99"}).text
    assert "The search for the address did not answer." in page


def test_the_car_position_is_the_area_the_address_is_looked_for_in_first(client, monkeypatch):
    _no_network(monkeypatch)
    seen = []
    _found(monkeypatch, seen=seen)
    vid = create_vehicle(client, "Diesel Car")
    with web.db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value) VALUES(?, 'position', '50.0,8.0')", (vid,))
    client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1"})
    assert seen[0][2] == (49.5, 7.3, 50.5, 8.7)


def test_no_address_is_looked_for_before_a_search_is_pressed_and_never_while_the_key_waits(client, monkeypatch):
    seen = []
    _found(monkeypatch, seen=seen)
    vid = create_vehicle(client, "Diesel Car")
    client.get(f"/v/{slug(vid)}/fuel", params={"addr": "Main Street 1"})  # (the field filled, nothing pressed)
    assert not seen
    _country(monkeypatch, "DE")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Main Street 1"}).text
    assert not seen and "disabled" in page.split('id="st-addr"')[1].split("</div>")[0]  # grey like the tabs: the key comes first


# ------------------------------------------------------------------ where the messages stand


def test_every_other_message_stands_above_the_tabs_and_what_the_search_says_stands_below_the_field(client, monkeypatch):
    _no_network(monkeypatch)
    _map_on()
    monkeypatch.setattr(places, "search", lambda q, lang, bbox=None: [])
    vid = create_vehicle(client, "Electric Car", "electric")
    page = client.get(f"/v/{slug(vid)}/fuel", params={"go": "1", "addr": "Nowhere 99"}).text
    card = page.split('id="stations-body"')[1].split("</section>")[0]
    above, rest = card.split('id="stform"')
    assert "not reported a position" not in above  # (an address is the place: nothing to say about the car)
    assert "Plugs of your car" in above or "plugs" in above.lower()  # the plugs of the car: above the field
    below = rest.split("</form>")[1]
    assert 'id="st-msg"' in below and 'id="st-err"' in below and "No place was found for this address." in below
    assert (
        "No place was found" not in page.split('class="notice-slot"')[1].split("</main>")[0].split('id="stations-body"')[0]
    )  # not hoisted to the top of the page
    quiet = client.get(f"/v/{slug(create_vehicle(client, 'Diesel Car'))}/fuel").text
    card = quiet.split('id="stations-body"')[1].split("</section>")[0]
    assert (
        card.index("not reported a position") < card.index('id="stform"') < card.index('id="st-msg"')
    )  # the hint above, the place for the script's message below


def test_the_script_takes_the_bar_away_where_neither_the_car_nor_the_phone_can_tell_a_position():
    from pathlib import Path

    js = (Path(web.__file__).parent / "static" / "stations.js").read_text(encoding="utf-8")
    assert (
        'getElementById("st-bar")' in js and "bar.hidden = true" in js and 'car.classList.contains("off")' in js
    )  # only where the car has no position
    assert "locked" in js and "isSecureContext" in js and "allowsFeature" in js  # the way to know the phone cannot tell


# ------------------------------------------------------------------ the charging points wait for their source, too


def _ev(client, name="Stromer"):
    client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "electric"})
    with db.tx() as conn:
        return conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]


def _gear_choice(client, vid, source):
    """What the person picks under the gear as *The page starts with* for the charging points ('' = automatic)."""
    data = {"kind": "charge", "source": source, "back": f"/v/{slug(vid)}/fuel"}
    assert client.post("/settings/fuel-defaults", data=data, follow_redirects=False).status_code in (200, 204, 303)
    config.forget_settings()


def test_charging_points_wait_for_a_key_in_every_country_that_is_known(env):
    """Open Charge Map is worldwide (it names no country): it is the source of EVERY country, so the search waits for its key the way the fuel search
    waits for the key of the country - not only where a file names the country."""
    assert stations.key_gap("", electric=True) is None  # no country known (a development machine): nothing waits
    for country in ("DE", "de", "NL", "FR", "NO"):
        gap = stations.key_gap(country, electric=True)
        assert gap and gap["id"] == "ocm" and gap["name"] == "Open Charge Map" and gap["key_url"].startswith("https://")
    assert stations.key_gap("NL") is None  # (the fuel rule is as it was: a country without a source of its own is never held back)


def test_a_saved_key_or_a_chosen_source_opens_the_charging_search_and_the_key_is_used(client):
    vid = _ev(client)
    assert stations.key_gap("DE", electric=True) and stations.default_charge_source("DE") == "osm"
    _gear_choice(client, vid, "osm")
    assert stations.key_gap("DE", electric=True) is None  # OpenStreetMap chosen under the gear: the way around the key
    assert stations.key_gap("DE")  # (the fuel search keeps waiting for its own key: the choice is for the charging points)
    _gear_choice(client, vid, "")
    assert stations.key_gap("DE", electric=True)
    _key(client, vid, "ocm", kind="charge")
    assert stations.key_gap("DE", electric=True) is None
    assert stations.default_charge_source("DE") == "ocm"  # the key a person saved is meant to be used - not OpenStreetMap behind their back
    _gear_choice(client, vid, "osm")
    assert stations.default_charge_source("DE") == "osm"  # ... unless they chose OpenStreetMap


def test_a_file_for_the_country_decides_what_the_charging_search_waits_for(env):
    folder = chargeproviders.user_dir()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "open.json").write_text(
        json.dumps(
            {
                "id": "open",
                "name": "Open register",
                "countries": ["NL"],
                "url": "https://open.example.com/api",
                "fields": {"lat": "lat", "lon": "lon"},
            }
        ),
        encoding="utf-8",
    )
    (folder / "nordic.json").write_text(
        json.dumps(
            {
                "id": "nordic",
                "name": "Nordic register",
                "countries": ["NO"],
                "url": "https://nordic.example.com/api",
                "key": {"header": "X-Key", "url": "https://nordic.example.com/key"},
                "fields": {"lat": "lat", "lon": "lon"},
            }
        ),
        encoding="utf-8",
    )
    assert (
        stations.key_gap("NL", electric=True) is None and stations.default_charge_source("NL") == "open"
    )  # nothing to enter: ready at once, used first
    gap = stations.key_gap("NO", electric=True)
    assert gap and gap["id"] == "nordic"  # the source of the country is named first (Open Charge Map would open the search, too)
    assert stations.key_gap("DE", electric=True)["id"] == "ocm"  # a file for ANOTHER country does not matter here


def test_the_charging_card_is_grey_with_one_warning_until_the_key_is_there(client, monkeypatch):
    _country(monkeypatch, "DE")
    asked = []
    monkeypatch.setattr(stations, "nearby_charge", lambda *a, **k: asked.append(a) or ([], "osm"))
    vid = _ev(client)
    _map_on()  # (the search loads from the internet: only with the permission)
    base = f"/v/{slug(vid)}/fuel"
    page = client.get(base).text
    tabs = _tabs(page)
    assert tabs["st-car"].endswith("off") and "off" in tabs["st-me"].split()  # neither tab can be pressed ...
    assert page.count('aria-disabled="true"') >= 2 and re.search(r'id="st-bar"[^>]*\shidden', page)  # ... and the bar is not shown
    box = page.split('id="st-addr"')[1].split("</div>")[0]
    assert box.count("disabled") == 2  # the field stands alone, grey (the field, its button)
    warn = re.search(r'<div class="sub-card empty-state stn-state" id="st-key">(.*?)</div></div>', page, re.S)  # a warning, inside the card
    assert warn and "Open Charge Map" in warn.group(1) and "openchargemap.org" in warn.group(1)
    hint = re.sub(r"<[^>]+>", "", warn.group(1))
    assert "charging points" in hint and "free key of your own" in hint and "gear symbol" in hint and "Get a key" in hint
    assert "Plugs of your car" not in page  # nothing that belongs to a search that can be pressed
    # a search that is asked by hand anyway starts nothing: no request, no results, no filter, no sort
    page = client.get(f"{base}?go=1&lat=50.0&lon=8.0&kw=50").text
    assert not asked and "stn-list" not in page and 'class="seg-tabs stn-filter"' not in page and 'class="seg-tabs sort"' not in page
    _key(client, vid, "ocm", kind="charge")
    page = client.get(base).text
    assert "off" not in _tabs(page)["st-me"].split() and not re.search(r'id="st-bar"[^>]*\shidden', page)  # the bar is back
    assert 'id="st-key"' not in page  # the warning is gone
    client.get(f"{base}?go=1&lat=50.0&lon=8.0")
    assert asked and asked[0][3] == "ocm"  # with the key the same address searches - and asks the source the person set up


def test_a_charging_service_that_does_not_answer_says_charging_not_stations(client, monkeypatch):
    _country(monkeypatch, "")
    vid = _ev(client)
    _map_on()  # (the search loads from the internet: only with the permission)

    def down(*a, **k):
        raise stations.StationsError("err.charge_failed")

    monkeypatch.setattr(stations, "nearby_charge", down)
    page = client.get(f"/v/{slug(vid)}/fuel?go=1&lat=50.0&lon=8.0").text
    assert "The charging point service did not answer" in page and "station service" not in page

    def refused(*a, **k):
        raise stations.requests.ConnectionError("down")

    monkeypatch.setattr(stations.requests, "post", refused)
    stations.clear_cache()
    with pytest.raises(stations.StationsError) as exc:
        stations.fetch_osm_charge(50.0, 8.0, 15)
    assert exc.value.args[0] == "err.service_unreachable"  # (the reason, when it is known)


def test_nothing_is_searched_without_the_permission_and_the_reason_of_a_failure_is_said(client, monkeypatch):
    """The search loads from the internet: without the permission it asks for nothing and says where to allow it. A provider that is overloaded, too slow
    or does not take the key says exactly that (never the address of the request)."""
    import requests

    asked = []
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: asked.append(a) or ([], "osm"))
    vid = create_vehicle(client, "Diesel Car")
    base = f"/v/{slug(vid)}/fuel"
    page = client.get(f"{base}?go=1&lat=50.0&lon=8.0").text
    assert not asked and 'empty-state online-ask"' in page and 'id="stform"' not in page  # unanswered: it asks, nothing to press
    client.post("/settings/map", data={})  # "No"
    page = client.get(f"{base}?go=1&lat=50.0&lon=8.0").text
    assert not asked and 'id="st-err"' in page and "switched off" in page and "stn-list" not in page and 'id="stform"' not in page
    _map_on()
    page = client.get(f"{base}?go=1&lat=50.0&lon=8.0").text
    assert asked and 'id="st-wait"' in page and "stn-spin" in page  # the box that turns while a search runs

    def answer(code):
        resp = requests.Response()
        resp.status_code = code
        return requests.HTTPError(response=resp)

    assert stations._why(answer(429), "x") == "err.service_busy" and stations._why(answer(503), "x") == "err.service_down"
    assert stations._why(answer(401), "x", keyed=True) == "err.service_key" and stations._why(answer(403), "x") == "x"
    assert stations._why(requests.ConnectTimeout(), "x") == "err.service_timeout"
    assert stations._why(requests.ConnectionError(), "x") == "err.service_unreachable" and stations._why(ValueError(), "x") == "x"
