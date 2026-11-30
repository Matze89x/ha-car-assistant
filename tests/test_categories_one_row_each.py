"""Every place that lists the functions of a car shows a group ONCE, with ONE switch - never its parts as rows of their own.

The Workshop (service, extra work, parts, modifications) and the Documents (the manual first, then the papers) are ONE entry; the Trips (analysis, km counters, odometer
readings) and the Costs (overview, fixed costs, invoices) have their tabs behind ONE entry; the km counters and the station search are parts of the Trips and of Fuel.
The four lists - the introduction, Integrations > Navigation of a car, the system list of functions and More - name the same entries in the same (standard) order."""

import html
import re

from tests.test_web import create_vehicle, slug

from carassistant import db, modules

STANDARD = [
    "Trips",
    "Security",
    "Map",
    "Fuel",
    "Workshop",
    "Tyres",
    "Appointments",
    "Costs",
    "Documents",
]  # modules.DEFAULT_ORDER, by the names a person reads
PARTS = ("Service", "Extra work", "Parts", "Modifications", "Manual", "Km counters", "Fuel stations")  # what lives INSIDE an entry


def _text(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


def _guide_rows(client, vid) -> list[str]:
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")  # the guide is still going on
    page = client.get("/setup/functions").text
    return [_text(t) for t in re.findall(r'<span class="fn-t">(.*?)<small', page, re.S)]


def _editor_rows(client, vid) -> list[str]:
    page = client.get(f"/v/{slug(vid)}/integrations").text
    return [_text(t) for t in re.findall(r'<span class="nt">(.*?)</span>', page, re.S)]


def _system_rows(client) -> list[str]:
    page = client.get("/integrations").text
    return [_text(t) for t in re.findall(r'<div class="module[^"]*">\s*<div>\s*<h3>(.*?)</h3>', page, re.S)]


def _more_rows(client, vid) -> list[str]:
    page = client.get(f"/v/{slug(vid)}/more").text
    return [_text(t) for t in re.findall(r'<span class="mi-t">(.*?)</span>', page, re.S)]


def test_the_standard_order_names_each_entry_once_and_no_part_of_a_group():
    assert len(modules.DEFAULT_ORDER) == len(set(modules.DEFAULT_ORDER))
    for group in modules.GROUP_SWITCH:  # a group has ONE switch: its parts have none of their own anywhere
        assert modules.bundle_modules(group) and all(modules.GROUP_OF[m] == group for m in modules.bundle_modules(group))
    assert set(modules.GROUP_SWITCH) == {"service", "papers"}  # the Workshop and the Documents are the groups with ONE switch
    assert modules.FOLLOWS == {"counters": "trips"}  # the km counters are a tab of the Trips, no entry of their own


def test_the_introduction_lists_every_entry_once_in_the_standard_order(client):
    vid = create_vehicle(client, "One Row Car")
    rows = _guide_rows(client, vid)
    assert rows == STANDARD, rows
    assert not [p for p in PARTS if p in rows]  # no part of the Workshop, the Documents or the Trips as a row of its own


def test_the_navigation_editor_of_a_car_lists_every_entry_once_in_the_standard_order(client):
    vid = create_vehicle(client, "One Row Car")
    rows = _editor_rows(client, vid)
    assert [r for r in rows if r in STANDARD] == STANDARD, rows
    assert not [p for p in PARTS if p in rows], rows
    assert rows.count("Workshop") == 1 and rows.count("Documents") == 1


def test_the_system_list_of_functions_lists_every_entry_once_in_the_standard_order(client):
    rows = [r.removesuffix(" Core").strip() for r in _system_rows(client)]
    assert [r for r in rows if r in STANDARD] == STANDARD, rows
    assert not [p for p in PARTS if p in rows], rows
    assert rows.count("Workshop") == 1 and rows.count("Documents") == 1


def test_more_lists_the_entries_that_are_not_in_the_bar_in_the_standard_order(client):
    vid = create_vehicle(client, "One Row Car")
    rows = list(dict.fromkeys(_more_rows(client, vid)))  # (the page holds the list twice: the pane beside the content and the page itself)
    after_bar = STANDARD[4:]  # the bar holds the first four (Trips, Security, Map, Fuel): More has the rest, in the same order
    assert [r for r in rows if r in after_bar] == after_bar, rows
    assert not [p for p in PARTS if p in rows], rows


def test_the_workshop_and_the_documents_switch_as_a_whole(client):
    """ONE switch: switching a group off hides all of its pages, switching it on brings them all back - for a car, and for the whole system."""
    vid = create_vehicle(client, "One Row Car")
    with db.tx() as conn:
        for group in modules.GROUP_SWITCH:
            members = modules.bundle_modules(group)
            assert len(members) >= 2
            modules.set_group_vehicle_enabled(conn, vid, group, False)
            assert all(m in modules.disabled(conn, vid) for m in members)  # all of its pages go ...
            modules.set_group_vehicle_enabled(conn, vid, group, True)
            assert not any(m in modules.disabled(conn, vid) for m in members)  # ... and come back together
            modules.set_group_enabled(conn, group, False)
            assert all(m in modules.disabled(conn) for m in members)
            modules.set_group_enabled(conn, group, True)
            assert not any(m in modules.disabled(conn) for m in members)
