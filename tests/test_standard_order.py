"""ONE standard order of the pages, the same everywhere (the owner, 2026-11-29): the bar holds Trips, Security, Map and Fuel (Charging for an electric car); More lists
the Workshop, Tyres, Appointments, Costs and the Documents (the manual first). The list of the first-start guide, the navigation editor, the system list of functions,
the bar and More all follow it, and a page has the SAME name in every one of them. An update re-sorts every car once (migration 70); from then on each person arranges
their own again, and the reset button brings the standard back."""

import re
import sqlite3

from tests.test_web import create_vehicle, slug

from carassistant import db, i18n, modules, nav_web, navigation

# the standard order as the entries of a list show it: the Workshop and the Documents are ONE entry each
STANDARD = ["trips", "security", "map", "fuel", "service", "tires", "appointments", "report", "manual"]
MORE = ["Workshop", "Tyres", "Appointments", "Costs", "Documents"]


def _editor(client, vid):
    page = client.get(f"/v/{slug(vid)}/integrations").text
    start = page.index('id="navigation"')
    return page[start : page.index("</section>", start)]


def test_the_standard_order_is_the_one_the_owner_asked_for():
    assert list(modules.DEFAULT_ORDER) == [
        "trips",
        "security",
        "map",
        "fuel",
        "service",
        "tires",
        "appointments",
        "report",
        "manual",
        "docs",
    ]
    assert [key for key, _icon in navigation.DEFAULT_SLOTS] == list(modules.DEFAULT_ORDER)
    assert navigation.MAX_SLOTS == 4  # the bar holds four; the rest is More


def test_a_car_nobody_arranged_has_the_standard_in_the_bar_and_in_more(client):
    vid = create_vehicle(client, "Standard Car")
    with db.tx() as conn:
        assert [key for key, _icon in navigation.order(conn, vid)] == STANDARD  # (the Workshop and the Documents are one entry each)
        assert [key for key, _icon in navigation.slots(conn, vid)] == STANDARD[:4]  # the bar: Trips, Security, Map, Fuel
        groups = nav_web.more_groups(conn, vid, i18n.translator("en"))
    titles = [item["title"] for group in groups for item in group["items"]]
    assert titles[: len(MORE)] == MORE  # More, in that order


def test_the_guide_the_editor_and_the_system_list_follow_the_same_order(client):
    vid = create_vehicle(client, "Order Car")
    guide = client.get("/setup/functions").text
    assert re.findall(r'name="(?:on|group)" value="([a-z]+)"', guide) == [*STANDARD[:8], "papers"]  # the guide: one row per entry
    editor = _editor(client, vid)
    assert re.findall(r'<li class="navrow[^"]*" data-key="([a-z_-]+)"', editor) == STANDARD  # the editor: the same
    system = client.get("/integrations").text
    listed = [key for key in re.findall(r"integrations/module(?:-group)?/([a-z_]+)", system) if key not in ("overview", "edit")]
    assert listed == [
        *STANDARD[:4],
        "service",
        "tires",
        "appointments",
        "report",
        "papers",
    ]  # the system list: the same (the Documents are one switch)


def test_the_editor_has_no_sentence_under_a_group(client):
    """The Workshop and the Documents are one row each with their name and a symbol - no explanation line under it (the owner: that is nonsense)."""
    vid = create_vehicle(client, "Plain Car")
    editor = _editor(client, vid)
    rows = re.findall(r'<span class="nt">(.*?)</span>', editor)
    assert "Workshop" in rows and "Documents" in rows  # (a row is its name only)
    assert "all or nothing" not in editor and "<small>" not in editor


def test_a_page_has_the_same_name_everywhere_in_both_languages_and_both_energies():
    for lang in ("en", "de"):
        for charge in (False, True):
            t = i18n.translator(lang, charge=charge)
            for key in modules.DEFAULT_ORDER:
                assert t(f"mod.{key}.name") == t(f"tab.{key}"), (lang, charge, key)  # the list of functions and the tab say the same
                if key in navigation.SHORT:
                    assert t(navigation.SHORT[key]) == t(f"mod.{key}.name"), (lang, charge, key)  # and so does the short name in the bar


def test_fuel_is_called_charging_for_an_electric_car_everywhere(client):
    petrol = create_vehicle(client, "Petrol Car")
    assert client.post("/vehicles", data={"name": "Volt Car", "fuel_type": "electric"}).status_code == 303
    with db.tx() as conn:
        electric = conn.execute("SELECT id FROM vehicles WHERE name = 'Volt Car'").fetchone()["id"]
    for vid, name, other in ((petrol, "Fuel", "Charging"), (electric, "Charging", "Fuel")):
        page = client.get(f"/v/{slug(vid)}").text
        bar = page.split('id="tabbar"')[1].split("</nav>")[0]
        assert f'title="{name}"' in bar and f'title="{other}"' not in bar, (name, "the bar")
        editor = _editor(client, vid)
        assert f'<span class="nt">{name}</span>' in editor and f'<span class="nt">{other}</span>' not in editor, (name, "the editor")


def test_an_update_re_sorts_every_car_once_and_then_the_order_is_free_again(client):
    sql = (db.SCHEMA_DIR / "migrations_70.sql").read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")
    kept = {"modules.off.1": "tires", "ui.theme": "light", "nav.something": "else"}
    stored = {"nav.slots": "[]", "nav.slots.1": '[{"m": "service"}]', "nav.slots.2": "[]"}
    conn.executemany("INSERT INTO settings VALUES (?, ?)", [*kept.items(), *stored.items()])
    conn.executescript(sql)
    left = dict(conn.execute("SELECT key, value FROM settings").fetchall())
    assert left == kept  # the orders the cars had are gone, nothing else is touched
    vid = create_vehicle(client, "Arranged Car")  # from then on a person arranges their own again ...
    order = ["fuel", "tires", "security", "trips"]
    assert client.post(f"/v/{slug(vid)}/navigation", data={"m": order, "i": [""] * len(order)}).status_code == 303
    with db.tx() as conn2:
        assert [k for k, _i in navigation.slots(conn2, vid)] == order
    assert (
        client.post(f"/v/{slug(vid)}/navigation", data={"reset": "1"}).status_code == 303
    )  # ... and the reset button brings the standard back
    with db.tx() as conn2:
        assert [k for k, _i in navigation.order(conn2, vid)] == STANDARD
    assert "migrations_70.sql" in (db.SCHEMA_DIR / "db.py").read_text(encoding="utf-8")


def test_a_page_put_into_the_bar_takes_the_last_of_the_four_places(client):
    vid = create_vehicle(client, "Bar Car")
    with db.tx() as conn:
        navigation.put_in_bar(conn, vid, "tires", True)
        assert [k for k, _i in navigation.slots(conn, vid)] == ["trips", "security", "map", "tires"]
        navigation.put_in_bar(conn, vid, "tires", False)
        assert [k for k, _i in navigation.slots(conn, vid)] == ["trips", "security", "map", "fuel"]
