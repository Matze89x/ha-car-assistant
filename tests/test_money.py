"""Money of the country the car stands in (money.py)."""

import pytest

from carassistant import money


@pytest.mark.parametrize(
    ("lat", "lon", "code"),
    [
        (52.5200, 13.4050, "EUR"),  # Berlin
        (51.5074, -0.1278, "GBP"),  # London
        (47.3769, 8.5417, "CHF"),  # Zürich
        (52.3507, 14.5610, "PLN"),  # Słubice
        (52.3420, 14.5450, "EUR"),  # Frankfurt (Oder)
        (50.0755, 14.4378, "CZK"),  # Prague
        (40.7128, -74.0060, "USD"),  # New York
        (43.6532, -79.3832, "CAD"),  # Toronto
        (35.6762, 139.6503, "JPY"),  # Tokyo
        (-33.8688, 151.2093, "AUD"),  # Sydney
        (55.7558, 37.6173, None),  # Moscow: no money the app knows
    ],
)
def test_the_money_of_a_spot(lat, lon, code):
    assert money.at(lat, lon) == code


def test_the_list_of_a_price_field_and_the_cross_rate(monkeypatch):
    listed = money.choices("GBP", "EUR")
    assert [(c["code"], c["value"]) for c in listed[:2]] == [("GBP", ""), ("EUR", "EUR")]
    assert len({c["code"] for c in listed}) == len(listed) and money.label("SEK") == "SEK" and money.label("GBP") == "£"
    monkeypatch.setattr(money, "table", lambda day: {"PLN": 1.0, "EUR": 4.5, "GBP": 5.0})
    assert money.rate("GBP", "EUR", "2026-12-10") == 0.9 and money.rate("GBP", "CHF", "2026-12-10") is None


def test_the_settings_of_the_stations_list_every_country(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}/e/fuel").text
    assert page.count('data-cc="') == len(money.LANDS) and "https://www.naturalearthdata.com" in page
