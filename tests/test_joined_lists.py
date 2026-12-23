"""Two lists of rows drawn as ONE (``include``, items.py): the rows of a catalogue stand among the own rows, can be moved and cannot be removed. What is
stored for either list stays as it was - only ``_order`` of the including one says where the moved rows stand."""

from __future__ import annotations

import copy
import json
import re
from html.parser import HTMLParser

from tests.test_web import create_vehicle, slug

from carassistant import addons, db, items, transform

FIXED = {
    "key": "official",
    "type": "items",
    "label": "Official channels",
    "fields": [{"key": "last", "type": "value", "label": "Last"}],
    "catalog": [
        {"id": "km", "label": "Odometer", "icon": "car", "interface": "odometer_km"},
        {"id": "speed", "label": "Speed", "icon": "speedometer", "interface": "speed_kmh"},
        {"id": "rpm", "label": "Engine speed", "icon": "speedometer", "interface": "rpm", "help": "Turns."},
    ],
}
OWN = {
    "key": "own",
    "type": "items",
    "label": "Own values",
    "sortable": True,
    "include": "official",
    "custom": {
        "fields": [
            {"key": "label", "type": "text", "label": "Shown name"},
            {"key": "source", "type": "text", "label": "Source"},
            {"key": "target", "type": "interface", "label": "Channel"},
            {"key": "last", "type": "value", "label": "Last"},
        ]
    },
    "headers": {"label": "Heading"},
}


def _manifest(*, own=None, official=None, before=(), pid="joined", **more) -> dict:
    return {
        "id": pid,
        "kind": "plugin",
        "name": "Joined",
        "version": "1",
        "settings": [
            {"key": "note", "type": "text", "label": "Note"},
            {"type": "tab", "id": "values", "label": "Values"},
            {"key": "s_official", "type": "section", "label": "Official channels"},
            {**FIXED, **(official or {})},
            *before,
            {"key": "s_own", "type": "section", "label": "All values"},
            {**OWN, **(own or {})},
        ],
        **more,
    }


def _parsed(manifest: dict) -> dict:
    return {f["key"]: f for f in addons.parse_package(json.dumps(manifest).encode())["settings"]}


def _install(client, manifest: dict, values: dict | None = None):
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?", (json.dumps(values or {}), pk))
    return f"/v/{slug(vid)}/plugins/{pk}", pk


def _stored(pk: int) -> dict:
    with db.tx() as conn:
        return json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["settings"] or "{}")


class _Form(HTMLParser):
    """What a browser posts for the settings form, in the order of the page (templates hold no fields)."""

    def __init__(self, page: str, form_id: str = "aform"):
        super().__init__()
        self.form_id, self.inside, self.template = form_id, False, 0
        self.fields: dict[str, str] = {}
        self.select, self.area = "", ""
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form" and a.get("id") == self.form_id:
            self.inside = True
        if tag == "template":
            self.template += 1
        if not self.inside or self.template or "disabled" in a:
            return
        if tag == "input" and a.get("name") and (a.get("type") not in ("checkbox", "radio") or "checked" in a):
            self.fields[a["name"]] = a.get("value") or ""
        elif tag == "select":
            self.select = a.get("name") or ""
        elif tag == "option" and self.select and ("selected" in a or self.select not in self.fields):
            self.fields[self.select] = a.get("value") or ""
        elif tag == "textarea":
            self.area = a.get("name") or ""
            self.fields[self.area] = ""

    def handle_data(self, data):
        if self.area:
            self.fields[self.area] += data

    def handle_endtag(self, tag):
        if tag == "template":
            self.template -= 1
        elif tag == "form":
            self.inside = False
        elif tag == "select":
            self.select = ""
        elif tag == "textarea":
            self.area = ""


def _drawn(form: dict) -> list[str]:
    """The rows of the joined list in the order of the form: ``@id`` of the fixed ones, the id of the own ones."""
    ids = {m[1]: value for name, value in form.items() if (m := re.fullmatch(r"own__~(\d+)__id", name))}
    out: list[str] = []
    seen: set[str] = set()
    for name in form:
        if m := re.fullmatch(r"official__(\w+)__at", name):
            out.append(f"@{m[1]}")
        elif (m := re.match(r"own__~(\d+)__", name)) and m[1] not in seen:
            seen.add(m[1])
            out.append(ids[m[1]])
    return out


def _moved(form: dict, rows: list[str]) -> dict:
    """The form with its rows put into the order ``rows`` (the own ones numbered again, as static/fields.js does)."""
    ids = {m[1]: value for name, value in form.items() if (m := re.fullmatch(r"own__~(\d+)__id", name))}
    blocks: dict[str, list[tuple[str, str]]] = {}
    for name, value in form.items():
        if m := re.match(r"own__~(\d+)__", name):
            blocks.setdefault(ids[m[1]], []).append((name, value))
        elif m := re.match(r"official__(?!items)(\w+?)__", name):
            blocks.setdefault(f"@{m[1]}", []).append((name, value))
    moved = {n for part in blocks.values() for n, _ in part}
    out = {name: value for name, value in form.items() if name not in moved}
    own = 0
    for row in rows:
        for name, value in blocks[row]:
            out[re.sub(r"own__~\d+__", f"own__~{own}__", name)] = value
        own += not row.startswith("@")
    return out


def _saved(response) -> bool:
    return response.status_code in (200, 303) and 'class="flash err"' not in response.text


def _page(manifest: dict) -> dict:
    """The settings as the page has them: the choices of the channel fields are there."""
    fields = addons.parse_package(json.dumps(manifest).encode())["settings"]
    for f in fields:
        if f["type"] == "items":
            f.update(items.localize(f, "en"))
    return {f["key"]: f for f in fields}


def _values(rows: list[dict], on=("km",)) -> dict:
    """The two values as the app stores them when the lists are drawn on their own."""
    fields = _parsed(_manifest(own={"include": ""}))
    form = {"official__items": "1", "own__items": "1", **{f"official__{rid}__on": "1" for rid in on}}
    for n, row in enumerate(rows):
        form |= {f"own__~{n}__{k}": v for k, v in row.items()}
    return {k: items.dump(items.from_form(fields[k], form, "")) for k in ("official", "own")}


ROWS = [
    {"id": "head_1", "kind": "header", "title": "Engine"},
    {"id": "oil", "name": "oil", "label": "Oil", "source": "a", "target": ""},
    {"id": "water", "name": "water", "label": "Water", "source": "b", "target": ""},
]


def test_the_key_is_kept_only_where_the_two_can_be_one_list():
    got = _parsed(_manifest())["own"]
    assert got["include"] == "official" and got["include_ids"] == ["km", "speed", "rpm"]
    hidden = {"show_if": {"key": "note", "equals": "x"}}
    for wrong in (
        _manifest(own={"sortable": False}),
        _manifest(own={"include": "note"}),
        _manifest(own={"include": "own"}),
        _manifest(own=hidden),
        _manifest(official=hidden),
        _manifest(official={"sortable": True}),
        _manifest(official={"custom": {"fields": [{"key": "a", "type": "text"}]}}),
        _manifest(official={"catalog": [{"id": "km", "label": "Odometer", "group": "One"}]}),
        _manifest(before=[{"type": "tab", "id": "other", "label": "Other"}]),
        {**_manifest(), "settings": [*_manifest()["settings"][:-1], {"key": "g", "type": "group", "label": "G", **hidden}, OWN]},
    ):
        assert "include" not in _parsed(wrong)["own"], wrong["settings"]
    twice = _parsed(_manifest(before=[{**OWN, "key": "first"}]))
    assert twice["first"]["include"] == "official" and "include" not in twice["own"]
    again = _parsed({**_manifest(), "settings": list(_parsed(_manifest()).values())})  # (a restore cleans the cleaned manifest)
    assert again["own"]["include_ids"] == ["km", "speed", "rpm"]


def test_one_list_is_drawn_and_a_save_without_moving_changes_nothing(client):
    values = _values(ROWS)
    url, pk = _install(client, _manifest(), values)
    page = client.get(url + "/settings").text
    assert 'data-items="official"' not in page and "<h3>Official channels</h3>" not in page  # its place and its heading are gone
    assert page.count("data-it-fixed") == 3 and 'name="official__items"' in page
    form = _Form(page).fields
    assert _drawn(form) == ["@km", "@speed", "@rpm", "head_1", "oil", "water"]  # the fixed rows first, as before
    assert form["official__km__on"] == "1" and "official__speed__on" not in form
    fixed = page.split('name="official__km__at"')[1].split("data-it-row")[0]
    assert "it-del" not in fixed and 'class="it-fix"' in fixed  # a lock, no way to remove it
    assert _saved(client.post(url + "/setup", data=form))
    assert {k: v for k, v in _stored(pk).items() if k in values} == values


def test_a_moved_row_is_remembered_and_nothing_else_changes(client):
    values = _values(ROWS)
    url, pk = _install(client, _manifest(), values)
    order = ["head_1", "oil", "@speed", "water", "@km", "@rpm"]
    form = _moved(_Form(client.get(url + "/settings").text).fields, order)
    assert _saved(client.post(url + "/setup", data=form))
    got = _stored(pk)
    assert got["official"] == values["official"]
    own, before = json.loads(got["own"]), json.loads(values["own"])
    assert own["_order"] == order and own["_custom"] == before["_custom"] and set(own) == set(before)
    page = client.get(url + "/settings").text
    assert _drawn(_Form(page).fields) == order
    engine = json.loads(values["own"])["_custom"][0]
    assert engine["kind"] == "header"
    tones = re.findall(r'data-it-fixed data-tone="(\d)"', page)
    assert tones == ["1", "1", "1"]  # the colour of the heading above
    assert _saved(client.post(url + "/setup", data=_Form(page).fields))
    assert _stored(pk)["own"] == got["own"]
    back = _moved(_Form(page).fields, ["@km", "@speed", "@rpm", "head_1", "oil", "water"])
    client.post(url + "/setup", data=back)
    assert _stored(pk)["own"] == values["own"]  # moved back: as if it had never been moved


def test_a_row_the_plugin_takes_away_leaves_the_others_where_they_are():
    own = _page(_manifest())["own"]
    value = json.loads(_values(ROWS)["own"])
    value["_order"] = ["head_1", "oil", "@speed", "water", "@km", "@rpm"]
    value["_custom"] = [r for r in value["_custom"] if r["id"] != "water"]
    fixed = items.view(_page(_manifest())["official"], "")
    drawn = [(kind, row["id"]) for kind, _, row in items.entries(items.view(own, items.dump(value)), fixed, items.dump(value))]
    assert drawn == [("own", "head_1"), ("own", "oil"), ("fixed", "speed"), ("fixed", "km"), ("fixed", "rpm")]
    value["_order"] = ["@gone", "head_1", "@rpm"]  # a row of an older version: left out; one not named stands at the top
    drawn = [(kind, row["id"]) for kind, _, row in items.entries(items.view(own, items.dump(value)), fixed, items.dump(value))]
    assert drawn == [("fixed", "km"), ("fixed", "speed"), ("own", "head_1"), ("fixed", "rpm"), ("own", "oil")]


def test_the_own_rows_keep_their_numbers_below_the_fixed_ones(client):
    values = _values(ROWS)
    url, pk = _install(client, _manifest(own={"custom": {**OWN["custom"], "max_rows": len(ROWS)}}), values)
    form = _Form(client.get(url + "/settings").text).fields
    assert sorted({int(m[1]) for k in form if (m := re.match(r"own__~(\d+)__", k))}) == [0, 1, 2]
    client.post(url + "/setup", data=form)
    assert [r["id"] for r in json.loads(_stored(pk)["own"])["_custom"]] == ["head_1", "oil", "water"]


def test_a_refused_save_keeps_every_row_where_it_was_put(client):
    url, _ = _install(client, _manifest(), _values(ROWS))
    form = _Form(client.get(url + "/settings").text).fields
    form = _moved(form, ["head_1", "oil", "@speed", "water", "@km", "@rpm"])
    form |= {"own__~2__id": "", "own__~2__name": "oil"}  # the name typed twice
    got = client.post(url + "/setup", data=form)
    assert got.status_code == 400
    drawn = _drawn(_Form(got.text).fields)
    assert [d if d.startswith("@") else "own" for d in drawn] == ["own", "own", "@speed", "own", "@km", "@rpm"]


def test_a_wrong_field_of_a_fixed_row_is_marked_in_the_one_list(client):
    official = {"fields": [{"key": "every", "type": "number", "label": "Every", "min": 1, "max": 9}, *FIXED["fields"]]}
    url, _ = _install(client, _manifest(official=official), _values(ROWS))
    form = _Form(client.get(url + "/settings").text).fields
    got = client.post(url + "/setup", data={**form, "official__km__every": "500"})
    assert got.status_code == 400
    one_list = got.text.split('data-items="own"')[1].split("</fieldset>")
    assert 'class="it-f has-err">Every' in one_list[0] and 'class="field-err"' in one_list[1].split("</div>")[0]


def test_a_step_with_one_of_the_two_draws_it_alone_and_keeps_the_order(client):
    values = _values(ROWS)
    values["own"] = items.dump({**json.loads(values["own"]), "_order": ["head_1", "@rpm", "oil", "water", "@km", "@speed"]})
    steps = [{"id": k, "type": "form", "settings": [k]} for k in ("official", "own")]
    url, pk = _install(client, _manifest(setup={"flow": steps}), values)
    first = client.get(url + "/guide?step=1").text
    assert 'data-items="official"' in first and "data-it-fixed" not in first and "official__km__at" not in first
    second = client.get(url + "/guide?step=2").text
    assert 'data-items="own"' in second and "data-it-fixed" not in second and 'name="official__items"' not in second
    form = _Form(second, "flowform").fields
    got = client.post(url + "/guide/flow", data={**form, "do": "next"}, follow_redirects=False)
    assert got.status_code in (200, 303), got.text[:400]
    assert _stored(pk) == values


def test_the_holder_of_a_channel_is_named_by_its_row():
    manifest = copy.deepcopy(addons.parse_package(json.dumps(_manifest()).encode()))
    values = _values(ROWS)
    assert addons.taken_by_other_lists(manifest, values, "own", {}) == {"odometer_km": "Odometer"}


def test_a_fixed_row_keeps_its_conversion_field_and_what_is_stored(client):
    url, pk = _install(client, _manifest(), _values(ROWS))
    with db.tx() as conn:
        transform.save(conn, pk, {"odometer_km": "value - 40"})
    page = client.get(url + "/settings").text
    form = _Form(page).fields
    assert form["r__odometer_km"] == "value - 40" and "r__row.oil" in form
    assert _saved(client.post(url + "/setup", data=form))
    with db.tx() as conn:
        assert transform.read(conn, pk)["odometer_km"] == "value - 40"
