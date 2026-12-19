"""A plug-in hybrid: petrol, diesel or a hybrid PLUS electricity from a socket as the SECOND energy - the machinery of a bi-fuel car (every entry says which energy it was, each
energy has its own unit and consumption). The vehicle form accepts it only for those cars; the start page shows the battery next to the tank; the made-up demo hybrid has
fill-ups in litres AND charges in kWh."""

import pytest
from tests.conftest import demo_car
from tests.test_web import slug

from carassistant import db, entities
from carassistant import status as vehicle_status


def _second(client, fuel_type, second):
    """The second energy the car ended up with - or None when the form REFUSED the pair (then there is no car at all)."""
    name = f"Car {fuel_type} {second}"
    r = client.post("/vehicles", data={"name": name, "fuel_type": fuel_type, "fuel2_type": second})
    with db.tx() as conn:
        row = conn.execute("SELECT fuel2_type FROM vehicles WHERE name = ?", (name,)).fetchone()
    if r.status_code == 400:
        assert row is None, "a refused pair must not leave a car behind"
        return None
    assert r.status_code == 303, r.text
    return row[0]


NOT_ALLOWED = [  # nothing else is kept: a car cannot have the same energy twice, a hybrid is not a second energy
    ("petrol", "petrol"), ("petrol", "hybrid"), ("diesel", "diesel"), ("diesel", "petrol"), ("lpg", "electric"), ("lpg", "cng"), ("cng", "lpg"),
    ("cng", "electric"), ("hybrid", "lpg"), ("hybrid", "petrol"), ("electric", "electric"), ("electric", "diesel"), ("electric", "lpg"), ("electric", "cng"),
]  # fmt: skip


@pytest.mark.parametrize(
    ("first", "second", "kept"),
    [(f, s, True) for f, seconds in entities.SECOND_OF.items() for s in seconds] + [(f, s, False) for f, s in NOT_ALLOWED],
)
def test_the_form_takes_only_a_second_energy_that_the_first_one_allows(client, first, second, kept):
    assert (_second(client, first, second) == second) is kept  # a pair that does not exist is refused (400), not silently thinned out


def test_the_table_of_the_combinations_says_what_exists():
    assert entities.SECOND_OF["petrol"] == ("lpg", "cng", "electric")  # bi-fuel conversions and a plug-in hybrid
    assert entities.SECOND_OF["electric"] == ("petrol",)  # a range extender (petrol - there is no series car with a diesel one)
    assert entities.SECOND_OF["hybrid"] == ("electric",) and entities.SECOND_OF["lpg"] == ("petrol",)
    assert set(entities.SECOND_OF) == set(entities.FUEL_TYPES)  # every first energy has a row
    assert entities.SECOND_FUELS == ("petrol", "lpg", "cng", "electric")  # what the second row of the form shows, in the order of the first
    assert (
        entities.FUEL_CHOICES == ("petrol", "diesel", "lpg", "cng", "electric") and "hybrid" in entities.FUEL_TYPES
    )  # "hybrid": an older choice, valid but no longer offered


def test_the_form_marks_every_second_energy_with_the_firsts_it_belongs_to(client):
    import re

    form = client.get("/vehicles/new").text  # the choice is made here; a car that has its energy shows only that one (locked)
    for second in entities.SECOND_FUELS:
        classes = (
            re.search(rf'<label class="sp([^"]*)"><input form="vform" type="radio" name="fuel2_type" value="{second}"', form)
            .group(1)
            .split()
        )
        assert classes == [f"for-{first}" for first, seconds in entities.SECOND_OF.items() if second in seconds], second


def test_the_battery_of_a_hybrid_is_read_from_its_level_and_size():
    live = {"battery_pct": ("72", None)}
    assert vehicle_status.battery(live, 14.1) == {"pct": 72, "amount": 10.2}
    assert vehicle_status.battery(live) == {"pct": 72, "amount": None}
    assert vehicle_status.battery({}, 14.1) is None


def test_the_demo_hybrid_has_both_energies_and_the_start_page_shows_tank_and_battery(client):
    vid = demo_car(client, phev=True)
    with db.tx() as conn:
        car = conn.execute(
            "SELECT fuel_type, fuel2_type, tank_l, battery_kwh, plug_ac, plug_dc FROM vehicles WHERE id = ?", (vid,)
        ).fetchone()
        kinds = {
            r[0]: r[1]
            for r in conn.execute("SELECT COALESCE(fuel_kind, 'main'), COUNT(*) FROM fuel WHERE vehicle_id = ? GROUP BY 1", (vid,))
        }
    assert (car["fuel_type"], car["fuel2_type"], car["tank_l"], car["battery_kwh"], car["plug_ac"], car["plug_dc"]) == (
        "petrol",
        "electric",
        40,
        14.1,
        "type2",
        None,
    )
    assert kinds.get("main", 0) > 20 and kinds.get("second", 0) > 100  # fill-ups in litres AND charges in kWh
    home = client.get(f"/v/{slug(vid)}").text
    assert "48 % Fuel level" in home  # the tank
    assert "72 % battery" in home and "10.2 kWh" in home  # the second tank, under the first
    fuel = client.get(f"/v/{slug(vid)}/fuel").text
    assert "<dt>Fill-ups</dt>" in fuel and "<dt>Charges</dt>" not in fuel  # the first tab is the petrol ...
    charge = client.get(f"/v/{slug(vid)}/fuel?kind=second").text
    assert (
        'id="charge-stats"' in charge and "Cost per 100 km" in charge and "<dt>Charges</dt>" not in charge
    )  # ... the second tab the electricity: ONE card of figures (the charges and the log together), in its own words
    assert (
        "38 km on the battery alone" in home
    )  # what only a car with two energies reports: the range on the battery and the electric consumption
    form = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert 'name="fuel2_type" value="electric" checked' in form


def test_the_first_start_guide_asks_for_the_second_energy_the_same_way(client):
    """Step 3 of the guide is the same form (the basics only): the first energy, then the second one that depends on it - tank, battery and plugs are asked at the passport."""
    page = client.get("/setup/vehicle").text if client.get("/setup/vehicle").status_code == 200 else client.get("/vehicles/new").text
    assert "vform_energy.js" in page and 'class="sp sp-none"' in page and "for-petrol" in page and "for-electric" in page
    assert 'name="tank_l"' not in page and 'name="battery_kwh"' not in page  # the guide asks for the basics only


def test_hybrid_is_no_longer_offered_as_a_first_energy_except_to_a_car_that_has_it(client):
    new = client.get("/vehicles/new").text
    assert (
        'name="fuel_type" value="electric"' in new and 'name="fuel_type" value="hybrid"' not in new
    )  # a hybrid is petrol or diesel (plus electricity if it has a plug)
    r = client.post("/vehicles", data={"fuel2_type": "", "name": "Old hybrid", "fuel_type": "hybrid"})  # an older car: still valid ...
    assert r.status_code == 303
    with db.tx() as conn:
        vid = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
    assert (
        'name="fuel_type" value="hybrid"' in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    )  # ... and still shown to it, so that saving does not change it
