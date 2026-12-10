"""The window *Switch vehicle* has a *Manage* button at the top right that leads to the page of the vehicles (edit, delete, backup)."""

from tests.test_web import create_vehicle, slug


def test_the_switch_window_has_a_manage_button_to_the_vehicles(client):
    create_vehicle(client, name="First Car")
    vid = create_vehicle(client, name="Second Car")
    page = client.get(f"/v/{slug(vid)}/more").text
    head = page.split('class="vsw-head"')[1].split('class="vsw-grid"')[0]
    assert 'href="/vehicles"' in head and "vsw-acts" in head and head.index('href="/vehicles"') < head.index("vsw-x")
