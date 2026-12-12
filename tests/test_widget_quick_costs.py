"""The two widgets that are off until they are chosen: Quick entry and Costs."""

from datetime import date

from tests.test_web import create_vehicle, slug

from carassistant import db, widgets


def test_both_are_off_at_first_and_show_when_chosen(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    assert not widgets.BY_KEY["quick"].on and not widgets.BY_KEY["costs"].on
    client.post(f"{base}/e/fuel", data={"date": date.today().isoformat(), "amount": "40", "price_total": "70", "odometer_km": "1000"})
    order = [w.key for w in widgets.REGISTRY]
    client.post(f"{base}/widgets", data={"k": order, **{f"on_{k}": "1" for k in order}})
    with db.tx() as conn:
        assert all(w.on for w in widgets.layout(conn, vid) if w.key in ("quick", "costs"))
    page = client.get(base).text
    assert 'data-k="quick"' in page and f"{base}/e/fuel#fuel-add" in page
    assert 'data-k="costs"' in page and "70.00" in page
