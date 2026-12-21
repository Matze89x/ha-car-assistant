"""Hero plaques (ignition, doors & windows) and the position card: only with data, map switchable."""

import json
import re
from datetime import UTC, datetime, timedelta

from tests.test_connectors import api, hdr, setup  # noqa: F401  (fixtures and helpers of the API tests)
from tests.test_web import create_vehicle, slug

from carassistant import db, i18n, status

T = i18n.translator("en")
NOW = datetime(2026, 11, 13, 12, 0, tzinfo=UTC)


def live(**values):
    """Live rows as status.rows() returns them: key -> (value, arrived)."""
    return {k: (v, NOW - timedelta(minutes=5)) for k, v in values.items()}


def seed(vid: int, **values):
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?) ON CONFLICT(vehicle_id, key) DO UPDATE SET value = excluded.value, updated = excluded.updated",
                (vid, key, value, datetime.now(UTC).isoformat(timespec="seconds")),
            )


def test_ignition_and_closures_parse():
    assert status.ignition(live(ignition="on")) is True
    assert status.ignition(live(ignition="off")) is False
    assert status.ignition(live(ignition="maybe")) is None and status.ignition({}) is None
    doors = json.dumps({"front_left": True, "rear_left": False, "bogus": "yes"})
    assert status.closures(live(doors=doors)) == {
        "doors": {"front_left": True, "rear_left": False},
        "windows": {},
    }  # non-booleans are dropped
    assert status.closures(live(doors="not json")) is None and status.closures({}) is None


def test_hero_badges_only_with_data():
    assert status.hero_badges({}, T) == {"left": [], "right": []}
    badges = status.hero_badges(live(ignition="on"), T)
    assert badges["left"][0]["value"] == "on" and badges["left"][0]["tone"] == "ok" and badges["right"] == []
    assert status.hero_badges(live(ignition="off"), T)["left"][0]["tone"] == "off"


def test_door_and_window_badge_states():
    closed = json.dumps({"front_left": False, "front_right": False})
    right = status.hero_badges(live(doors=closed), T)["right"][0]
    assert (right["title"], right["value"], right["tone"]) == ("Doors", "closed", "ok")
    one = status.hero_badges(live(doors=json.dumps({"front_right": True, "trunk": False}), windows=closed), T)["right"][0]
    assert (one["title"], one["value"], one["tone"]) == ("Doors & windows", "Front right door open", "warn")
    many = status.hero_badges(live(doors=json.dumps({"front_left": True}), windows=json.dumps({"sunroof": True})), T)["right"][0]
    assert many["value"] == "2 open" and many["tone"] == "warn"
    only_windows = status.hero_badges(live(windows=json.dumps({"sunroof": True})), T)["right"][0]
    assert only_windows["title"] == "Windows" and only_windows["value"] == "Sunroof open"
    unknown = status.hero_badges(live(doors=json.dumps({"side_flap": True})), T)["right"][0]
    assert unknown["value"] == "Side flap open"  # an unknown name is shown as written


def test_ago_wording():
    just, five, three_h, two_d = (
        NOW - timedelta(seconds=10),
        NOW - timedelta(minutes=5),
        NOW - timedelta(hours=3),
        NOW - timedelta(days=2),
    )
    assert [status.ago(s, T, NOW) for s in (just, five, three_h, two_d)] == ["just now", "5 minutes ago", "3 hours ago", "2 days ago"]
    assert status.ago(None, T, NOW) == ""


def test_the_time_since_is_written_out_with_one_and_many_forms():
    from datetime import timedelta

    from carassistant import i18n

    de = i18n.translator("de")
    one = [status.ago(NOW - d, de, NOW) for d in (timedelta(minutes=1), timedelta(hours=1), timedelta(days=1))]
    many = [status.ago(NOW - d, de, NOW) for d in (timedelta(minutes=5), timedelta(hours=3), timedelta(days=5))]
    assert one == ["vor 1 Minute", "vor 1 Stunde", "vor 1 Tag"]
    assert many == ["vor 5 Minuten", "vor 3 Stunden", "vor 5 Tagen"]
    from datetime import UTC, datetime

    live = {"speed": ("0", datetime.now(UTC) - timedelta(days=1, minutes=5))}
    assert status.freshness(live, de) == "Vor 1 Tag"  # on its own at the car: a capital letter
    assert status.freshness({}, de) == ""
    # a language file that only knows the short forms keeps them
    short = lambda key, **kw: {"ago.hours": "{n} h"}.get(key, key).format(**kw)  # noqa: E731
    short.has = lambda key: key == "ago.hours"  # type: ignore[attr-defined]
    assert status.ago(NOW - timedelta(hours=3), short, NOW) == "3 h"


def test_location_needs_a_valid_position():
    assert status.location({}, T) is None
    for bad in ("nonsense", "91.0,10.0", "10.0,181.0", "1,2,3", "a,b"):
        assert status.location(live(position=bad), T) is None, bad


def test_location_card_parked_and_links():
    card = status.location(live(position="52.516275,13.377704", ignition="off"), T, NOW)
    assert card["title"].startswith("Your car has been parked here since ") and card["coords"] == "52.51628, 13.37770"
    assert [c["text"] for c in card["chips"]][1] == "Last signal 5 minutes ago"
    assert card["chips"][0]["text"].startswith("Parked since ") and card["chips"][0]["tone"] == "ok"
    assert "links" not in card  # the way there is the button Start route (navproviders.py builds its address for the app of the person)
    moving = status.location(live(position="52.5,13.4", ignition="on"), T, NOW)
    assert moving["title"] == "Your car is driving here" and len(moving["chips"]) == 1
    assert status.location(live(position="52.5,13.4"), T, NOW)["title"] == "Last known position"  # no ignition reading


def test_api_accepts_ignition(api):  # noqa: F811
    token = setup(api)
    r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"ignition": True})
    assert r.status_code == 200 and r.json()["result"]["ignition"] == "stored"
    with db.tx() as conn:
        assert status.ignition(status.rows(conn, 1)) is True
    api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"ignition": False})
    with db.tx() as conn:
        assert status.ignition(status.rows(conn, 1)) is False
    for bad in ("on", 1, "true"):
        r = api.post("/api/v1/vehicles/1/data", headers=hdr(token), json={"ignition": bad})
        assert r.status_code == 422, bad


def test_home_shows_nothing_without_data(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}").text
    assert "hb-item" not in html and 'id="location"' not in html and "leaflet" not in html
    assert "has-hb" not in html


def test_home_with_data_shows_plaques_and_location(client):
    vid = create_vehicle(client)
    seed(vid, ignition="off", position="52.516275,13.377704", doors=json.dumps({"front_left": True}))
    html = client.get(f"/v/{slug(vid)}").text
    assert (
        'role="list" data-wbar' in html and "hero-row-top" not in html and "Zündung" not in html
    )  # English UI: the ignition and the doors are fields of the warning bar
    assert 'id="location"' in html and "52.51628, 13.37770" in html
    assert (
        'rel="noopener noreferrer"' in html
        and "google.com/maps/dir/?api=1&amp;destination=52.516275%2C13.377704" in html
        and "Start route" in html
    )  # one button: the app of the person (Google Maps until chosen)
    assert "<script>" not in html  # the CSP forbids inline scripts


def test_map_is_off_by_default_and_loads_nothing(client):
    """Nothing may go online unless the user switches the map on: no map element, no Leaflet, no tile host in the CSP."""
    vid = create_vehicle(client)
    seed(vid, position="52.5,13.4")
    response = client.get(f"/v/{slug(vid)}")
    html = response.text
    assert 'id="posmap"' not in html and "leaflet" not in html and "map.js" not in html
    assert "loads nothing from the internet" in html and "google.com/maps/dir" in html  # coordinates and the button Start route still work
    csp = response.headers["content-security-policy"]
    assert "openstreetmap" not in csp and "img-src 'self' data:;" in csp
    settings = client.get("/settings/system").text
    assert "checked" not in re.search(r'<input type="checkbox" name="tiles"[^>]*>', settings).group(0)


def test_map_can_be_switched_on_and_off_again(client):
    vid = create_vehicle(client)
    seed(vid, position="52.516275,13.377704")
    assert client.post("/settings/map", data={"tiles": "1"}).status_code == 303
    response = client.get(f"/v/{slug(vid)}")
    html = response.text
    assert 'id="posmap"' in html and 'data-lat="52.516275"' in html
    assert "/static/vendor/leaflet/leaflet.min.js" in html and "/static/map.js" in html
    assert 'data-tiles="/tiles"' in html
    assert "openstreetmap" not in response.headers["content-security-policy"]  # the browser never talks to OpenStreetMap itself
    assert "script-src" not in response.headers["content-security-policy"]
    assert "checked" in re.search(r'<input type="checkbox" name="tiles"[^>]*>', client.get("/settings/system").text).group(0)
    assert client.post("/settings/map", data={}).status_code == 303  # an unchecked box sends nothing
    again = client.get(f"/v/{slug(vid)}")
    assert 'id="posmap"' not in again.text and "openstreetmap" not in again.headers["content-security-policy"]


def test_static_assets_are_served(client):
    for path in ("/static/vendor/leaflet/leaflet.min.js", "/static/vendor/leaflet/leaflet.min.css", "/static/map.js"):
        assert client.get(path).status_code == 200, path


def test_api_doors_windows_locked_merge_and_read_back(api):  # noqa: F811
    token = setup(api)
    url = "/api/v1/vehicles/1/data"
    r = api.post(
        url, headers=hdr(token), json={"doors": {"front_left": False, "trunk": True}, "windows": {"sunroof": False}, "locked": True}
    )
    assert r.status_code == 200 and r.json()["result"] == {"doors": "stored", "windows": "stored", "locked": "stored"}
    api.post(url, headers=hdr(token), json={"doors": {"front_left": True, "trunk": None}})  # only these names change; null removes
    data = api.get(url, headers=hdr(token)).json()
    assert (
        data["data"]["doors"] == {"front_left": True} and data["data"]["windows"] == {"sunroof": False} and data["data"]["locked"] is True
    )
    assert set(data["updated"]) >= {"doors", "windows", "locked"}
    for bad in (
        {"doors": []},
        {"doors": {"Front": True}},
        {"doors": {"a": "open"}},
        {"locked": "yes"},
        {"doors": {f"d{i}": True for i in range(17)}},
    ):
        assert api.post(url, headers=hdr(token), json=bad).status_code == 422, bad
    assert "doors" in api.get("/api/v1", headers=hdr(token)).json()["fields"]


def test_security_page_names_the_open_door_in_its_tile(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}/security").text  # (owner 2026-12-22: the car stands there even without data, grey, and says so)
    assert "car-top" in page and "Not reported yet" in page
    seed(vid, doors=json.dumps({"front_left": True, "trunk": False}), locked="unlocked")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert "Front left door open" in page and "Unlocked" in page
    assert "closure-grid" not in page and "zn-card" not in page  # (the car from above shows every door: no second list of them)
    assert "/security" in re.search(r'href="([^"]+/security)" class="tab[^"]*" data-alert="1"', client.get(f"/v/{slug(vid)}").text).group(0)


def test_home_shows_range_if_the_car_reports_it_else_the_odometer(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db

    vid = create_vehicle(client, "Rangey")  # odometer 50000, no live data
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        'class="odo-card"' in page and "odo-drum" in page and 'aria-label="50,000 km"' in page
    )  # no range: the odometer is the big figure ...
    assert 'data-k="odometer"' in page and re.search(
        r'class="wd-slot [a-z]+ off" data-k="odometer"', page
    )  # the odometer widget is an extra look: off until it is switched on
    with db.tx() as conn:
        now = "2030-01-01T00:00:00+00:00"
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'range_km', '540', ?)", (vid, now))
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'fuel_level', '62', ?)", (vid, now))
    page = client.get(f"/v/{slug(vid)}").text
    assert 'class="range-km">540<' in page and "62 %" in page  # the range is the big figure with the tank level
    assert 'class="odo-card"' in page and "odo-drum" in page  # the plate stays under the car, below the range


def test_a_fault_code_stands_under_the_message_of_the_car_a_plain_word_key_does_not(client):
    """A plugin sends ``code -> text``: a code a mechanic can look up (P0420) is shown under its text on the Security page and in the widget on Home; the word a
    plugin names a message by (washer_fluid) adds nothing to its text and stays out."""
    vid = create_vehicle(client)
    seed(vid, warnings=json.dumps({"P0420": "Catalyst efficiency below threshold", "washer_fluid": "Washer fluid low"}))
    for url in (f"/v/{slug(vid)}/security", f"/v/{slug(vid)}"):
        page = client.get(url).text
        assert "Catalyst efficiency below threshold" in page and 'class="wd-code">P0420<' in page, url
        assert "Washer fluid low" in page and "washer_fluid</span>" not in page, url
    live = {"warnings": (json.dumps({"P0420": "x", "washer_fluid": "y"}), None)}
    shown = {m["code"]: m["show_code"] for m in status.car_messages(live, lambda key, **kw: key)}
    assert shown == {"P0420": True, "washer_fluid": False}
    assert status.is_fault_code("U0100") and status.is_fault_code("0x1A2B") and not status.is_fault_code("engine_fault")
    assert not status.is_fault_code("battery_12v") and not status.is_fault_code("tyre 2")  # (a word with a number in it is no code)


def test_the_security_page_is_the_car_itself_a_calm_tile_only_when_the_car_reports_and_never_a_date(client):
    """The page shows what the car reports: its locking, doors and windows, its messages. A car that sends nothing says nothing (the page is the empty card, no claim
    about its messages); a car that reports and has nothing to say gets a calm tile (a ring with a check); no date - the inspection neither - lives here."""
    vid = create_vehicle(client)
    url = f"/v/{slug(vid)}/security"
    quiet = client.get(url).text
    assert (
        "car-top" in quiet and "Not reported yet" in quiet and "does not report anything yet" not in quiet
    )  # said once, with the car (owner 2026-12-22)
    assert "sh-calm" not in quiet and "No messages" not in quiet and "Nothing due" not in quiet and "sec-pair" not in quiet
    seed(vid, doors=json.dumps({"front_left": False}), warnings="{}")  # now the car reports - and has nothing to say
    calm = client.get(url).text
    assert (
        calm.count("sh-calm") == 1 and "No messages" in calm and "The car reports nothing right now." in calm and "empty-state" not in calm
    )
    seed(vid, warnings=json.dumps({"P0420": "Catalyst efficiency below threshold"}))
    one = client.get(url).text
    assert "Catalyst efficiency below threshold" in one and "sh-calm" not in one
    with db.tx() as conn:
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, 'HU', '2000-01-01', 'inspection')", (vid,))
    seed(vid, warnings="{}")
    other = client.get(url).text
    assert "No messages" in other and other.count("sh-calm") == 1
    assert (
        "Inspection (TÜV / MOT)" not in other and "Everything due" not in other and "Nothing due" not in other
    )  # a date is the Appointments' business


def test_the_doors_and_the_calm_messages_are_one_pair_only_when_both_are_there(client):
    """Security: the tile of the doors and - the car having no message - the calm tile of its messages are ONE pair (`.sec-pair`: side by side from a tablet on, one under
    the other on a phone; the doors first). A car with messages to list has its tile alone and the cards below; a car that sends no doors and no locking has the calm tile alone."""
    vid = create_vehicle(client)
    url = f"/v/{slug(vid)}/security"
    seed(vid, doors=json.dumps({"front_left": False}), warnings="{}")
    both = client.get(url).text
    assert both.count('class="sec-pair"') == 1
    tiles = re.findall(r'<section class="card sh ([^"]*)"', both[both.index('class="sec-pair"') :])
    assert len(tiles) >= 2 and "sh-calm" not in tiles[0] and "sh-calm" in tiles[1], tiles  # the doors, and beside them the calm tile
    seed(vid, warnings=json.dumps({"P0420": "Catalyst efficiency below threshold"}))
    cards = client.get(url).text
    assert (
        "sec-pair" not in cards and "Catalyst efficiency below threshold" in cards
    )  # something to list: the tile alone, the cards below it
    other = create_vehicle(client, name="Only Messages")
    seed(other, warnings="{}")  # the car reports, but sends neither doors nor locking
    alone = client.get(f"/v/{slug(other)}/security").text
    assert alone.count("sh-calm") == 1 and "sec-pair" not in alone


def test_the_security_page_says_nothing_twice(client):
    """The owner: "alles doppelt gemoppelt". No tile that counts the rows below (under the title *Security*), a message of the car is a *Warning* (not "Car" on
    every row of *Vehicle messages*), what is past says HOW LONG next to its badge (not "overdue" a second time), and the next inspection is named where nothing
    else is due - once."""
    vid = create_vehicle(client)
    url = f"/v/{slug(vid)}/security"
    seed(
        vid,
        doors=json.dumps({"front_left": False}),
        warnings=json.dumps({"P0420": "Catalyst efficiency below threshold"}),
        service_due_days="-3",
    )
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, 'Inspection', '2000-01-01', 'inspection')", (vid,)
        )
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, 'Oil', 12, '2000-01-01')", (vid,))
    page = client.get(url).text
    assert 'class="tiles"' not in page and "Security</span>" not in page.split("</h1>")[1]  # no tile named like the page, no sum
    assert "Inspection (TÜV / MOT)" not in page  # (and no date: the inspection stands in the Appointments)
    assert (
        ">Car</span>" not in page and ">Permanent</span>" in page
    )  # a message of the car says what the car says about it (its status) - not "Car" on every one
    assert ">Overdue</span>" in page  # the service of the car, three days past: the badge says it ...
    cards = re.findall(
        r'<article class="rec[^"]*">(.*?)</article>', page, re.S
    )  # (the cards of the other pages: nothing of the Security page's own making)
    assert cards and all("overdue" not in re.sub(r"<span class=\"badge[^>]*>.*?</span>", "", card).lower() for card in cards), (
        cards
    )  # ... and the words in the card do not
    assert re.search(r"for \d+ days", page)  # it says how long
    with db.tx() as conn:
        conn.execute("DELETE FROM tasks WHERE vehicle_id = ?", (vid,))
        conn.execute("DELETE FROM appointments WHERE vehicle_id = ?", (vid,))
        conn.execute(
            "INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, 'Inspection', '2099-12-18', 'inspection')", (vid,)
        )
    calm = client.get(url).text
    assert (
        "Nothing due" not in calm and "Next inspection" not in calm and "2099" not in calm
    )  # the next inspection is the Appointments' to say


def test_live_values_use_the_decimal_sign_of_the_language(monkeypatch):
    from carassistant import config, i18n, status

    monkeypatch.setattr(config, "language", lambda: "de")
    rows = status.car_data({"battery_12v_v": ("14.98", None)}, i18n.translator("de"))
    assert [r["value"] for r in rows if r["id"] == "battery12"] == ["14,98 V"]
