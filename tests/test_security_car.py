"""The car from above stands on the security page even when nothing reports doors or windows; the ignition is shown on it."""

from tests.test_web import create_vehicle, slug

from carassistant import connectors, db


def test_the_car_from_above_is_there_without_any_door_channel_and_shows_the_ignition(client):
    vid = create_vehicle(client, "Diesel Car")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert (
        'class="car-top"' in page and "Not reported yet" in page and "Ignition" not in page
    )  # nothing reports the car: it stands there all the same
    with db.tx() as conn:
        connectors._store(conn, vid, "ignition", "on")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert 'class="car-top ign-on"' in page and "Ignition on" in page
    with db.tx() as conn:
        connectors._store(conn, vid, "ignition", "off")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert "Ignition off" in page and "ign-on" not in page


def test_a_car_with_only_an_alarm_system_says_how_old_that_is(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        connectors.ingest(conn, vid, {"alarm_state": "armed"}, "test")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert "Secured · updated just now" in page  # (the car reports no door and no lock, only its alarm system)
    with db.tx() as conn:
        connectors.ingest(conn, vid, {"alarm_state": "armed", "measured_at": "2026-01-05T08:00:00Z"}, "test")
        conn.execute("UPDATE live SET updated = '2026-01-05T08:00:00+00:00' WHERE key = 'alarm_state'")
        connectors.ingest(conn, vid, {"warnings": {"oil": "Oil level low"}}, "test")
    page = client.get(f"/v/{slug(vid)}/security").text
    tile = page[page.index("sh-calm") :]
    tile = tile[: tile.index("</section>")]
    assert "Secured · updated " in tile and tile.count("updated ") == 1  # the age is said of the alarm system, not of the message
