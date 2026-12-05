"""An amount of money in a form always shows two decimals: 88.80, never 88.8 (reported 2026-12-05) - in English with a point, in German with a comma."""

import pytest

from carassistant import db
from test_web import create_vehicle, slug


def _fixed_cost(client, cost):
    vid = create_vehicle(client)
    r = client.post(
        f"/v/{slug(vid)}/e/fixed",
        data={"title": "Insurance", "cost_kind": "insurance", "cost": cost, "every": "year", "start_date": "2026-01-01"},
    )
    assert r.status_code == 303, r.text
    with db.tx() as conn:
        row_id = conn.execute("SELECT MAX(id) FROM fixed_costs").fetchone()[0]
    return f"/v/{slug(vid)}/e/fixed?edit={row_id}"


@pytest.mark.parametrize("typed, shown", [("88,8", "88.80"), ("88.80", "88.80"), ("1234.5", "1234.50"), ("7", "7.00"), ("0.1", "0.10")])
def test_the_edit_form_shows_an_amount_with_two_decimals(client, typed, shown):
    page = client.get(_fixed_cost(client, typed)).text
    assert f'name="cost" value="{shown}"' in page


def test_the_edit_form_uses_the_comma_in_german(client):
    url = _fixed_cost(client, "88.8")
    with db.tx() as conn:
        db.set_setting(conn, "language", "de")
    assert 'name="cost" value="88,80"' in client.get(url).text


def test_the_list_shows_two_decimals_too(client):
    url = _fixed_cost(client, "88.8")
    assert "88.80" in client.get(url.split("?")[0]).text
