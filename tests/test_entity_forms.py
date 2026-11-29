"""The form of an entry (a service, a part, a modification ...): the field that NAMES the entry stands first, and a name, a workshop, a shop, a manufacturer or a place
has a row of its own - they are not short - while dates and numbers pair up two to a row. (The owner, on the form of a part and of a service: "Teil ... das sollte
eine eigene Zeile bekommen", "Durchgeführte Arbeit" and "Werkstatt" likewise.)"""

import re

from tests.test_web import create_vehicle, slug

from carassistant import entities


def _fields(client, key: str) -> list[tuple[str, bool]]:
    """The inputs of the form of a new entry in the order the page shows them, each with: has it a row of its own?"""
    page = client.get(f"/v/{slug(create_vehicle(client))}/e/{key}").text
    form = page[page.index('id="addcard"') :]
    form = form[: form.index("</form>")]
    out: list[tuple[str, bool]] = []
    wide = False
    for token in re.finditer(r'<label class="(wide)?"|<(?:input|textarea|select)\b[^>]*\bname="(\w+)"', form):
        if token.group(0).startswith("<label"):
            wide = token.group(1) == "wide"
        elif token.group(2) != "invoice":
            out.append((token.group(2), wide))
    return out


def test_the_part_that_names_the_entry_comes_first_and_the_long_texts_have_a_row_of_their_own(client):
    parts = dict(_fields(client, "parts"))
    assert next(iter(parts)) == "name"  # the part first
    assert [parts[name] for name in ("name", "manufacturer", "shop", "notes")] == [True] * 4
    assert [parts[name] for name in ("date", "part_number", "quantity", "cost")] == [False] * 4  # a date, a code and numbers pair up


def test_the_work_done_comes_first_and_the_workshop_has_a_row_of_its_own(client):
    service = dict(_fields(client, "service"))
    assert next(iter(service)) == "title"  # the work done
    assert [service[name] for name in ("title", "workshop", "notes")] == [True] * 3
    assert [service[name] for name in ("date", "odometer_km", "cost")] == [False] * 3


def test_the_order_and_the_rows_follow_one_rule_for_every_entity():
    for key, entity in entities.ENTITIES.items():
        ordered = entities.form_fields(entity)
        assert sorted(f.name for f in ordered) == sorted(f.name for f in entity.fields), key  # nothing is lost or doubled
        names = [f for f in entity.fields if f.kind == "text" and f.name in entities.TITLE_FIELDS]
        if names:
            assert ordered[0] is names[0], key  # the field that names the entry is the first of its form
        assert all(entities.wide_field(f) for f in entity.fields if f.kind == "textarea"), key
