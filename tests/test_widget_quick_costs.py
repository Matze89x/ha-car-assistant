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


def test_a_new_car_starts_with_quick_entry_first(client):
    from tests.test_web import create_vehicle

    from carassistant import db, widgets

    vid = create_vehicle(client)
    with db.tx() as conn:
        first = widgets.layout(conn, vid)[0]
    assert (first.key, first.on) == ("quick", True)


def test_quick_entry_follows_the_integrations_of_the_car(client, monkeypatch):
    from carassistant import modules, summary

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"

    def offered():
        page = client.get(base).text
        return {k for k, a in (("fuel", "#fuel-add"), ("trips", "#trip-add"), ("service", "#addcard")) if f"{base}/e/{k}{a}" in page}, page

    assert offered()[0] == {"fuel", "trips", "service"}
    for gone, left in (("fuel", {"trips", "service"}), ("trips", {"service"}), ("service", set())):
        with db.tx() as conn:
            modules.set_vehicle_enabled(conn, vid, gone, False)
        assert offered()[0] == left, gone
    assert 'data-k="quick"' in offered()[1]  # (the odometer is still typed by hand: one button stays)
    monkeypatch.setattr(summary, "odometer_from_car", lambda conn, vehicle_id: True)  # the car reports it: nothing is left to enter
    assert 'data-k="quick"' not in offered()[1]
