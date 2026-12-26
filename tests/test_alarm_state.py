"""The channel ``alarm_state`` (disarmed / armed / triggered) and the handbrake in the picture of the car: a shield around the car, coloured rear wheels, and a warning
while the alarm has gone off."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import connectors, db, habridge, i18n, status
from carassistant.habridge_slots import SLOTS


def _live(vid, **values):
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?) ON CONFLICT(vehicle_id, key) DO UPDATE SET value=excluded.value",
                (vid, key, value, now),
            )


def test_the_channel_takes_only_its_three_words():
    assert connectors.TEXTS["alarm_state"][2] == ("armed", "disarmed", "triggered", "off")
    assert "alarm_state" in connectors.CLAIMABLE and "alarm_state" in connectors.READABLE


@pytest.mark.parametrize(
    ("said", "word"),
    [
        ("disarmed", "disarmed"),
        ("gesichert", "armed"),
        ("ungesichert", "disarmed"),
        ("alarm", "triggered"),
        ("aus", "off"),
        ("off", "off"),
        ("arming", "disarmed"),
        ("armed_away", "armed"),
        ("armed_home", "armed"),
        ("pending", "armed"),
        ("triggered", "triggered"),
        ("Ausgelöst", "triggered"),
    ],
)
def test_an_alarm_panel_of_home_assistant_is_read(said, word):
    slot = next(s for s in SLOTS if s.key == "alarm_state")
    got = habridge.read(
        slot,
        "alarm_control_panel.car",
        {},
        {"alarm_control_panel.car": {"entity_id": "alarm_control_panel.car", "state": said, "attributes": {}}},
    )
    assert got.ok and got.value == word, (said, got)


def test_the_security_page_draws_the_shield_and_the_handbrake(client):
    vid = create_vehicle(client)
    url = f"/v/{slug(vid)}/security"
    _live(vid, alarm_state="armed", parking_brake="yes", ignition="off")
    page = client.get(url).text
    assert (
        'class="ct-shield armed"' in page
        and "al-armed" in page
        and "ct-wheel hb-on" in page
        and "Secured" in page
        and "Handbrake" not in page.split('class="card sh')[1].split("</section>")[0]  # applied: the green wheels say it, no chip
    )
    _live(vid, alarm_state="triggered", parking_brake="no")
    page = client.get(url).text
    assert (
        "al-triggered" in page
        and "ct-wheel hb-off" in page
        and 'class="sh-title">Alarm<' in page
        and "<small>Parking brake</small><b>Released</b>" in page
    )
    _live(vid, alarm_state="disarmed", ignition="on")  # driving with the brake released is nothing to colour
    page = client.get(url).text
    assert 'class="ct-shield' not in page and "hb-on" not in page and "hb-off" not in page and "Unsecured" in page


def test_a_triggered_alarm_is_warned_about_on_every_page(client):
    vid = create_vehicle(client)
    _live(vid, alarm_state="triggered")
    assert "Alarm" in client.get(f"/v/{slug(vid)}").text  # the warning bar of Home
    with db.tx() as conn:
        rows = status.security_tile(status.rows(conn, vid), i18n.translator("en"))["rows"]
    assert rows[0]["state"] == "Alarm"


def test_the_word_above_the_headline_fits_it(client):
    vid = create_vehicle(client)
    _live(vid, doors='{"front_left": true}', alarm_state="triggered", ignition="off")
    page = client.get(f"/v/{slug(vid)}/security").text
    tile = page[page.index('class="card sh') : page.index("</section>", page.index('class="card sh'))]
    head = tile[: tile.index('class="sh-body"')]  # (the words of the tile; under them its facts, the doors among them)
    assert "Alarm system" in head and ">Alarm<" in head and "Doors &amp; windows" not in head and ">Doors<" not in head


def test_the_home_tile_says_a_triggered_alarm_and_no_green_no_messages_stands_next_to_it(client):
    vid = create_vehicle(client)
    _live(vid, doors='{"front_left": false}', locked="locked", alarm_state="triggered")
    home = client.get(f"/v/{slug(vid)}").text
    at = home.index(f'href="/v/{slug(vid)}/security">', home.index('class="wd s st-'))  # the Security tile
    tile = home[home.rindex('class="wd ', 0, at) : at + 600]
    assert "st-warn" in tile and ">Alarm<" in tile and "All good" not in tile
    assert "No messages" not in client.get(f"/v/{slug(vid)}/security").text


def test_an_alarm_state_nobody_knows_is_told_as_an_alarm_not_as_a_wallbox():
    slot = next(s for s in SLOTS if s.key == "alarm_state")
    got = habridge.read(slot, "sensor.a", {}, {"sensor.a": {"entity_id": "sensor.a", "state": "on", "attributes": {}}})
    assert got.problem == "alarm_word" and "wallbox" not in i18n.translator("en")("hab.p." + got.problem, detail="on")


def test_home_assistant_gets_the_alarm_as_a_plain_status_sensor(client):
    """MQTT discovery: the alarm is a sensor with the words disarmed / armed / triggered, like the wallbox state."""
    from carassistant import mqtt_ha

    vid = create_vehicle(client)
    _live(vid, alarm_state="triggered")
    with db.tx() as conn:
        vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        values = mqtt_ha.compute_values(conn, vehicle)
        sensor = next(s for s in mqtt_ha.SENSORS if s.key == "alarm_state")
        payload = mqtt_ha.discovery_payload(vehicle, sensor)
    assert values["alarm_state"] == "triggered"
    assert "/alarm_state/state" in payload.get("state_topic", "") and payload.get("icon") == "mdi:shield-car"


def test_a_home_assistant_alarm_panel_with_its_words_is_read(client):
    slot = next(s for s in SLOTS if s.key == "alarm_state")
    for entity, state, word in (
        ("alarm_control_panel.car", "armed_away", "armed"),
        ("alarm_control_panel.car", "disarmed", "disarmed"),
        ("alarm_control_panel.car", "triggered", "triggered"),
        ("sensor.car_alarm", "triggered", "triggered"),
    ):
        got = habridge.read(slot, entity, {}, {entity: {"entity_id": entity, "state": state, "attributes": {}}})
        assert got.ok and got.value == word, (entity, state, got)
