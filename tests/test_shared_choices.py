"""A settings page with many rows carries the choices of its channel fields once (addons_web._share_choices)."""

import json
import re

from tests.test_web import create_vehicle, slug

from carassistant import addons, config, db, glue, i18n, items
from carassistant.addons_web import _share_choices

OPTIONS = '<option value="">Off</option><optgroup label="G"><option value="a" data-name="A">A</option><option value="b" disabled>B</option></optgroup>'


def _page(n, picked="a"):
    chosen = OPTIONS.replace('value="a" ', 'value="a" selected ')
    one = f'<select name="s0" data-pick data-on="on">{chosen if picked else OPTIONS}</select>'
    rest = "".join(f'<select name="s{i}" data-pick data-on="on">{OPTIONS}</select>' for i in range(1, n))
    return f"<html><body><main>{one}{rest}<select name='other'><option>x</option></select></main></body></html>"


def test_many_equal_lists_are_carried_once_and_the_choice_stays():
    out = _share_choices(_page(20))
    assert out.count('<optgroup label="G">') == 1 and out.count('<template data-opts-list="0">') == 1
    first = re.search(r'<select name="s0"[^>]*data-opts="0">(.*?)</select>', out)[1]
    assert first.count("<option") == 1 and 'value="a" selected' in first
    assert 'name="s1" data-pick data-on="on" data-opts="0"><option value="">Off</option></select>' in out
    assert "<select name='other'><option>x</option></select>" in out  # (a field of another kind stays)


def test_a_small_page_stays_as_it_is():
    page = _page(3)
    assert _share_choices(page) == page


def test_the_lists_stand_inside_the_part_that_is_swapped():
    out = _share_choices(_page(20))
    assert out.index("<template data-opts-list") < out.index("</main>")
    page = _page(20).replace("<main>", "").replace("</main>", "")
    assert _share_choices(page) == page  # (no place for the lists: nothing is taken out)


def test_rows_with_different_channels_still_share_one_list(client):
    """The chosen option is written like the others: before, every row with a choice of its own kept the whole list inline (30 rows: 521 KB)."""
    vid = create_vehicle(client)
    catalog = [
        {"id": f"r{n}", "label": f"Row {n}", "fields": [{"key": "channel", "type": "interface", "label": "Channel"}]} for n in range(20)
    ]
    manifest = {
        "id": "rows-b",
        "kind": "plugin",
        "name": "Rows",
        "version": "1",
        "settings": [{"key": "q", "type": "items", "label": "Q", "catalog": catalog}],
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        addons.new_token(conn, vid, addons.get(conn, vid, pk))  # (the first save without one answers with the page that shows it)
    offered = [
        o["value"]
        for o in items._interface_choices("en", (), pk)
        if o["value"] not in ("doors", "windows", "lights", "tyre_pressure_bar", "warnings")
    ]
    form = {"q__items": "1"}
    for n in range(20):
        form |= {f"q__r{n}__at": "1", f"q__r{n}__on": "1", f"q__r{n}__channel": offered[n]}
    url = f"/v/{slug(vid)}/plugins/{pk}/setup"
    assert client.post(url, data=form).status_code == 303
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert page.count('<template data-opts-list="') == 1
    selects = re.findall(r"<select [^>]*data-pick[^>]*>(.*?)</select>", page, re.S)
    assert len(selects) == 20 and all(s.count("<option") == 1 for s in selects)  # each row carries its own choice only
    assert [re.search(r'value="([^"]*)" selected', s)[1] for s in selects] == offered[:20]


def test_a_channel_another_plugin_sends_does_not_unshare_the_lists():
    t = i18n.translator(config.language())
    options = [
        {"value": "", "label": "Off", "group": ""},
        {"value": "a", "label": "12 V", "group": "G"},
        {"value": "b", "label": "B", "group": "G"},
    ]

    def select(i: int, mine: str) -> str:  # "Other 2" sends both channels; each row has taken one, the other one is another row's
        row = [{**o, "filled": "Other 2"} if o["value"] else o for o in options]
        row = [{**o, "taken": "Row"} if o["value"] not in ("", mine) else o for o in row]
        return f'<select name="s{i}" data-pick data-on="on">{items.option_tags(row, mine, t)}</select>'

    page = "".join(select(i, "a" if i % 2 else "b") for i in range(12))
    out = _share_choices(glue.glue(f"<html><body><main>{page}</main></body></html>"))
    assert out.count("<template data-opts-list=") == 1 and out.count("<optgroup") == 2  # (the groups stand in the one list only)
    assert 'data-by="' in out.split("<template data-opts-list=")[1]
