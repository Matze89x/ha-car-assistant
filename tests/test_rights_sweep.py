# ruff: noqa: F811  (the fixture ``world`` comes from the tests of the table and is named again by every test that asks for it)
"""The proof by sweep: every area of a car gets words of its own, one area at a time is hidden, and every page of the app is opened. What is hidden stands on
none of them. A new page is swept by itself (the addresses come from rights_table.py)."""

import re

import pytest

from test_rights_table import get, give, world  # noqa: F401  (``world`` is a fixture)

MARKS = {
    "trips": ("MARKtripfrom", "MARKtripto", "MARKpurpose", "MARKdriver"),
    "fuel": ("MARKstation",),
    "service": ("MARKservice", "MARKworkshop", "MARKmods", "MARKparts", "MARKtask"),
    "tires": ("MARKtyre",),
    "appointments": ("MARKappointment",),
    "costs": ("MARKfixed", "MARKcontract", "MARKinvoice"),
    "documents": ("MARKfile",),
    "map": ("MARKplace",),
}
QUERIES = (
    "",
    "?add=1",
    "?edit=1",
    "?q=MARK",
    "?mode=form",
    "?tab=odometer",
    "?tab=diagnosis",
    "?tab=fuel",
    "?tab=service",
    "?invoice={paper}",
    "?d={folder}",
)


def _seed(vid):
    from carassistant import db, docfiles

    with db.tx() as conn:

        def put(table, **values):
            values = {"vehicle_id": vid, **values}
            conn.execute(f"INSERT INTO {table}({', '.join(values)}) VALUES({','.join('?' * len(values))})", tuple(values.values()))

        for day, km in (("2026-11-01", 71000), ("2026-12-01", 71500)):
            put("fuel", date=day, odometer_km=km, amount=40, price_total=70, full_tank=1, station="MARKstation")
        put("service", date="2026-12-02", title="MARKservice", workshop="MARKworkshop", cost=10, odometer_km=71600)
        put("mods", date="2026-12-03", title="MARKmods", cost=11)
        put("parts", date="2026-12-04", name="MARKparts", cost=12)
        put("tasks", title="MARKtask", interval_months=1, last_date="2020-01-01")
        put("tires", name="MARKtyre", season="summer", size="205/55 R16", mounted=1)
        put("appointments", kind="other", title="MARKappointment", due_date="2026-12-30")
        put(
            "fixed_costs",
            title="MARKfixed",
            cost_kind="insurance",
            cost=5,
            every="month",
            start_date="2026-01-01",
            contract_no="MARKcontract",
        )
        put(
            "trips",
            date="2026-12-05",
            start_time="10:00",
            end_time="10:30",
            start_km=71600,
            end_km=71630,
            start_place="MARKtripfrom",
            end_place="MARKtripto",
            purpose="MARKpurpose",
            driver="MARKdriver",
            source="manual",
        )
        conn.execute(
            "INSERT INTO live (vehicle_id, key, value, updated) VALUES (?, 'place', 'MARKplace', '2026-12-05T10:00:00+00:00')", (vid,)
        )
        conn.execute(
            "INSERT INTO live (vehicle_id, key, value, updated) VALUES (?, 'position', '50.1,8.1', '2026-12-05T10:00:00+00:00')", (vid,)
        )
        paper = docfiles.add(conn, vid, "MARKinvoice.pdf", b"%PDF-1.4 a", category="invoice", title="MARKinvoice", mime="application/pdf")
        read = '{"vendor": "MARKinvoice", "amount": 99, "date": "2026-12-06"}'
        conn.execute("UPDATE documents SET extract = ? WHERE id = ?", (read, paper))
        docfiles.add(conn, vid, "MARKfile.pdf", b"%PDF-1.4 b", category="other", title="MARKfile", mime="application/pdf")
        item = conn.execute("SELECT id, folder_id FROM file_items WHERE name LIKE 'MARKfile%'").fetchone()
    return {"paper": paper, "doc_id": paper, "folder": item["folder_id"], "item_id": item["id"]}


def _addresses(vid, ids):
    from carassistant import entities, rights_table

    keys = [entities.url_name(k) for k in entities.ENTITIES]
    for (method, path), rule in sorted(rights_table.RULES.items()):
        if method != "GET" or rule == "public" or re.search(r"events|stream|/reset|logout", path):
            continue
        named = re.search(r"\{key(?::\w+)?\}", path)
        choices = keys if named else ["csv", "pdf", "xlsx"] if "{fmt}" in path else [""]
        for choice in choices:
            url = path.replace(named[0] if named else "{fmt}", choice).replace("{vid}", str(vid))
            for name in ("doc_id", "item_id"):
                url = url.replace("{" + name + "}", str(ids[name]))
            url = re.sub(r"\{(row_id|trip_id|entry_id)(:\w+)?\}", "1", url)
            if "{" in url:  # (a job, a token of an import, a page of a package: not part of this sweep)
                continue
            for query in QUERIES:
                yield url + query.format(**ids)


def _sweep(client_get, addresses, words):
    found, broken = {}, []
    for url in addresses:
        r = client_get(url)
        if r.status_code >= 500:
            broken.append(url)
        if r.status_code != 200:
            continue
        for word in words:
            if word.encode() in r.content:
                found.setdefault(word, []).append(url)
    return found, broken


def test_the_words_of_every_area_are_there_to_be_found(world):
    ids = _seed(world.a)
    words = [w for marks in MARKS.values() for w in marks]
    found, broken = _sweep(lambda u: world.get(u, headers=world.boss), list(_addresses(world.a, ids)), words)
    assert not broken, broken
    assert set(words) - set(found) == set(), "a word that shows nowhere proves nothing: seed it where a page reads it"


@pytest.mark.parametrize("area", sorted(MARKS))
def test_what_is_hidden_stands_on_no_page(world, area):
    ids = _seed(world.a)
    give(world.a, "edit", **{area: "hidden"})
    found, broken = _sweep(lambda u: get(world, u), list(_addresses(world.a, ids)), MARKS[area])
    assert not broken, broken
    assert not found, {word: urls[:6] for word, urls in found.items()}
