"""EVERY link of every page leads to a page - also when a car has switched functions off (tools/check_links.py).

The widgets of Home, the tiles, the first steps, the list of the readings, the cost list and the switcher of cars used to link to the page of a function the car
had switched off: a 404 behind a tile ("a lot of broken widget links"). A function that is off has no link anywhere."""

import sys
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import db, modules
from conftest import demo_car

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

VARIANTS = (
    ("everything on", ()),
    (
        "everything off",
        (
            "service",
            "tasks",
            "parts",
            "mods",
            "tires",
            "appointments",
            "fuel",
            "trips",
            "security",
            "map",
            "report",
            "manual",
            "files",
            "stations",
        ),
    ),
    ("Workshop off", ("service",)),
    ("Trips and fuel off", ("trips", "fuel")),
    ("Security off", ("security",)),
)


def test_no_link_leads_to_a_page_that_is_not_there(client):
    from check_links import crawl

    cars = [slug(demo_car(client)), slug(create_vehicle(client, "Second Car")), slug(create_vehicle(client, "Third Car"))]
    broken: list[str] = []
    for title, off in VARIANTS:
        with db.tx() as conn:
            for car in cars[
                :2
            ]:  # the first car (all data) and the second (none) switch the functions off, the third keeps them: the switcher sees both
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (car,)).fetchone()["id"]
                for key in off:
                    modules.set_vehicle_enabled(conn, vid, key, False)
        starts = ["/", "/vehicles", "/more"] + [f"/v/{car}{page}" for car in cars for page in ("", "/more")]
        found, pages = crawl(client, starts, 110)  # (the whole tour of every variant is tools/check_links.py)
        assert pages > 20, (title, pages)
        broken += [f"[{title}] {line}" for line in found]
        with db.tx() as conn:
            for car in cars[:2]:
                vid = conn.execute("SELECT id FROM vehicles WHERE slug = ?", (car,)).fetchone()["id"]
                for key in off:
                    modules.set_vehicle_enabled(conn, vid, key, True)
    assert not broken, "\n".join(broken[:25])
