"""Poland's official highest fuel price (plprices.py)."""

import json
from datetime import date

from tests.test_web import create_vehicle, slug

from carassistant import db, plprices, status

NOTICE = """1) dla benzyny silnikowej bezołowiowej 95 (CN 2710 12 45): a) wynosi 5,50 zł za 1 dm3, b) powiększona o podatek od
towarów i usług wynosi 5,94 zł za 1 l; 2) dla benzyny silnikowej bezołowiowej 98 (CN 2710 12 49): a) wynosi 6,05 zł za 1 dm3,
b) powiększona o podatek od towarów i usług wynosi 6,53 zł za 1 l; 3) dla oleju napędowego (CN 2710 19 42): a) wynosi 6,47 zł za 1 dm3,
b) powiększona o podatek od towarów i usług wynosi 6,99 zł za 1 l."""


def test_the_notice_is_read():
    assert plprices.parse(NOTICE) == {"e95": 5.94, "e98": 6.53, "diesel": 6.99}
    assert plprices.parse("something else") == {}


def test_in_poland_and_beside_it():
    inside = {"Słubice": (52.3507, 14.561), "Zgorzelec": (51.149, 15.008), "Świnoujście": (53.91, 14.25), "Warsaw": (52.23, 21.01),
              "Szczecin": (53.43, 14.55), "Kraków": (50.06, 19.94)}  # fmt: skip
    outside = {"Frankfurt (Oder)": (52.347, 14.54), "Görlitz": (51.155, 14.989), "Berlin": (52.52, 13.40), "Schwedt": (53.06, 14.28),
               "Ostrava": (49.82, 18.27), "Lviv": (49.84, 24.03)}  # fmt: skip
    assert [n for n, p in inside.items() if not plprices.in_poland(*p)] == []
    assert [n for n, p in outside.items() if plprices.in_poland(*p)] == []


def test_shown_only_when_switched_on_and_recent(tmp_path, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_DATA", str(tmp_path))
    db.migrate()
    car = {"id": 1, "fuel_type": "diesel", "fuel2_type": None}
    monkeypatch.setattr(plprices, "kick", lambda: None)
    data = {"date": "2026-12-10", "prices": {"diesel": 6.99, "e95": 5.94}, "rates": {"EUR": 4.66, "PLN": 1.0}, "at": 0}
    with db.tx() as conn:
        db.set_setting(conn, plprices.CACHE, json.dumps(data))
        assert plprices.info(conn, car, "PL", date(2026, 12, 11)) is None  # off
        db.set_setting(conn, status.MAP_SETTING, "1")
        got = plprices.info(conn, car, "PL", date(2026, 12, 11))  # no position: the installation is in Poland
        assert [r["key"] for r in got["rows"]] == ["diesel"] and round(got["rows"][0]["home"], 2) == 1.5
        assert plprices.info(conn, car, "DE", date(2026, 12, 11)) is None
        assert plprices.info(conn, car, "PL", date(2026, 12, 30)) is None  # the notice is old
        assert plprices.info(conn, {**car, "fuel_type": "electric"}, "PL", date(2026, 12, 11)) is None


def test_a_fill_up_typed_in_zloty_is_kept_in_both(client, monkeypatch):
    from carassistant import db, money

    monkeypatch.setattr(money, "rate", lambda home, paid, day: 0.25)
    create_vehicle(client)
    typed = {"date": "2026-12-10", "amount": "40", "price_total": "280", "cur": "PLN"}
    assert client.post("/v/1/fuel", data=typed).status_code != 303  # the rate comes from the internet: not without the permission
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")
    got = client.post("/v/1/fuel", data={"date": "2026-12-10", "amount": "40", "price_total": "280", "cur": "PLN"})
    assert got.status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT price_total, price_per_unit, paid_total, paid_cur FROM fuel").fetchone()
    assert tuple(row)[:3] == (70.0, 1.75, 280.0) and row["paid_cur"] == "PLN"
    client.post("/v/1/fuel/1", data={"date": "2026-12-10", "amount": "40", "price_total": "71,5"})
    with db.tx() as conn:  # the bank's own rate: the zloty stay
        assert tuple(conn.execute("SELECT price_total, paid_total FROM fuel").fetchone()) == (71.5, 280.0)


def test_every_station_in_poland_shows_the_price_with_its_footnote(client, monkeypatch):
    from carassistant import db, plprices, stations

    vid = create_vehicle(client)
    monkeypatch.setattr(plprices, "kick", lambda: None)
    data = {"date": date.today().isoformat(), "prices": {"diesel": 6.99}, "rates": {"EUR": 4.66, "PLN": 1.0}, "at": 0}
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")
        db.set_setting(conn, plprices.CACHE, json.dumps(data))
        conn.execute(
            "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'position', '52.3507,14.561', '2026-12-10T00:00:00+00:00')",
            (vid,),
        )
    found = [
        stations.Station("Over there", "", "", 52.352, 14.57, 0.3),
        stations.Station("This side", "", "", 52.347, 14.54, 1.4),
    ]
    monkeypatch.setattr(stations, "nearby", lambda *a: (found, "osm"))
    page = client.get(f"/v/{slug(vid)}/fuel?go=1").text
    assert page.count("stn-p stn-cap") == 1 and "6.99" in page and "≈ 1.50" in page and "Polish National Bank" in page


def test_the_permission_is_asked_once_where_maps_and_fuel_are(client):
    """No switch of its own for fuel abroad: the one permission is asked on the fuel and the map page until it is answered; then everything is on."""
    vid = create_vehicle(client)
    name = slug(vid)
    for page in (f"/v/{name}/fuel", f"/v/{name}/map"):
        assert 'empty-state online-ask"' in client.get(page).text, page
    system = client.get("/settings/system").text
    assert "/settings/pl-price" not in system
    got = client.post("/settings/map", data={"back": f"/v/{name}/fuel"}, follow_redirects=False)  # "No"
    assert got.headers["location"].startswith(f"/v/{name}/fuel")  # (stays on the page where the question stood)
    for page in (f"/v/{name}/fuel", f"/v/{name}/map"):
        assert 'empty-state online-ask"' not in client.get(page).text, page
    with db.tx() as conn:
        assert plprices.enabled(conn) is False
    client.post("/settings/map", data={"tiles": "1", "back": "//evil.example.com"}, follow_redirects=False)
    with db.tx() as conn:
        assert plprices.enabled(conn) is True


def test_nobody_is_asked_without_need(client, monkeypatch):
    """With the permission given, a search with no station in Poland, the permission itself (elsewhere) and a fill-up without a price ask no Polish service."""
    from carassistant import countries, db, money, plprices, stations

    vid = create_vehicle(client)
    kicks, rates = [], []
    monkeypatch.setattr(plprices, "kick", lambda: kicks.append(1))
    monkeypatch.setattr(money, "rate", lambda home, paid, day: rates.append(paid) or 0.25)
    monkeypatch.setattr(countries, "current", lambda: "DE")
    client.post("/settings/map", data={"tiles": "1"}, follow_redirects=False)
    monkeypatch.setattr(stations, "nearby", lambda *a: ([stations.Station("Berlin", "", "", 52.52, 13.40, 0.3)], "osm"))
    with db.tx() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'position', '52.52,13.40', '2026-12-10T00:00:00+00:00')",
            (vid,),
        )
    assert "Berlin" in client.get(f"/v/{slug(vid)}/fuel?go=1").text
    client.post("/v/1/fuel", data={"date": "2026-12-10", "amount": "40", "cur": "PLN"})  # litres only: nothing to convert
    assert kicks == [] and rates == []
    monkeypatch.setattr(countries, "current", lambda: "PL")
    client.post("/settings/map", data={"tiles": "1"}, follow_redirects=False)
    assert kicks == [1]


def test_a_failed_look_is_not_repeated_on_every_page(tmp_path, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_DATA", str(tmp_path))
    db.migrate()
    car = {"id": 1, "fuel_type": "diesel", "fuel2_type": None}
    kicks = []
    monkeypatch.setattr(plprices, "fetch", lambda: None)  # the service is down
    monkeypatch.setattr(plprices, "kick", lambda: kicks.append(1))
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")
    plprices.refresh()
    with db.tx() as conn:
        assert plprices.info(conn, car, "PL") is None
    assert kicks == []  # asked again in an hour, not at once


def test_early_january_the_notice_of_the_year_before_is_taken(monkeypatch):
    asked = []

    class Answer:
        content = b"x" * (plprices.MAX_PDF + 1)  # (the reading of the file is not what this is about)

        def __init__(self, items):
            self.items = items

        def json(self):
            return {"items": self.items}

    def get(url, **params):
        if "year" not in params:
            asked.append(url.rsplit("/MP/", 1)[-1])
            return Answer([])
        asked.append(params["year"])
        return Answer([] if params["year"] == date.today().year else [{"year": params["year"], "pos": 7, "announcementDate": "x"}])

    monkeypatch.setattr(plprices, "_get", get)
    assert plprices.fetch() is None
    year = date.today().year
    assert asked == [year, year - 1, f"{year - 1}/7/text.pdf"]
