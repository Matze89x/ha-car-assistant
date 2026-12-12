"""The plugin workshop (workshop.py, workshop_web.py): every example is a package the app accepts, the preview draws what the real page draws, a text the app would
refuse shows the reason, and nothing is written."""

import json

from carassistant import addons, db, workshop
from conftest import demo_car


def test_every_example_is_a_package_the_app_accepts():
    for name in workshop.EXAMPLES:
        manifest = addons.parse_package(workshop.example_text(name).encode())
        assert manifest["settings"], name
        assert workshop.preview(workshop.example_text(name), "en")["ok"], name


def test_the_preview_says_why_a_text_is_refused():
    assert workshop.preview("", "en")["error"] == "ws.empty"
    broken = workshop.preview('{"id": ', "en")
    assert broken["error"] == "ws.not_json" and "line 1" in broken["detail"]
    assert workshop.preview('{"name": "x"}', "en")["error"] == "addon.err_id"
    assert workshop.preview("x" * (workshop.MAX_TEXT + 1), "en")["error"] == "addon.err_size"


def test_the_preview_takes_the_words_of_the_language_and_the_start_values():
    text = json.dumps(
        {
            "id": "wk-test",
            "kind": "plugin",
            "name": "T",
            "version": "1.0.0",
            "settings": [{"key": "a", "type": "text", "label": "Name", "default": "x", "l10n": {"de": {"label": "Bezeichnung"}}}],
        }
    )
    de = workshop.preview(text, "de")
    assert de["m"]["settings"][0]["label"] == "Bezeichnung" and de["shown"] == {"a": "x"}
    assert workshop.preview(text, "en")["m"]["settings"][0]["label"] == "Name"


def test_the_page_and_the_preview_route_draw_the_settings_and_write_nothing(client):
    vid = demo_car(client)
    page = client.get(f"/v/{vid}/workshop")
    assert page.status_code == 200 and "data-ws-text" in page.text and "Plugin workshop" in page.text
    assert 'name="notify"' in page.text  # the first example is drawn on the first look
    with db.tx() as conn:
        before = conn.execute("SELECT COUNT(*) AS n FROM vehicle_addons").fetchone()["n"]
    answer = client.post(f"/v/{vid}/workshop/preview", content=workshop.example_text("tabs"), headers={"Origin": "http://testserver"})
    assert answer.status_code == 200 and "data-ws-tabs" in answer.text and 'name="pass"' in answer.text
    bad = client.post(f"/v/{vid}/workshop/preview", content="{", headers={"Origin": "http://testserver"})
    assert bad.status_code == 200 and "not valid JSON" in bad.text
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) AS n FROM vehicle_addons").fetchone()["n"] == before


def test_a_text_is_escaped_in_the_preview(client):
    vid = demo_car(client)
    text = json.dumps(
        {
            "id": "wk-x",
            "kind": "plugin",
            "name": "<script>alert(1)</script>",
            "version": "1.0.0",
            "settings": [{"key": "a", "type": "text", "label": "<b>x</b>"}],
        }
    )
    answer = client.post(f"/v/{vid}/workshop/preview", content=text, headers={"Origin": "http://testserver"})
    assert "<script>alert(1)" not in answer.text and "&lt;script&gt;" in answer.text


def test_the_examples_of_the_page_can_be_read_by_its_script(client):
    import re

    vid = demo_car(client)
    page = client.get(f"/v/{vid}/workshop").text
    raw = re.search(r'<script type="application/json" id="ws-examples">(.*?)</script>', page, re.S).group(1)
    assert set(json.loads(raw)) == {
        "minimal",
        "tabs",
        "items",
        "status",
    }  # (no HTML escapes inside the script: JSON.parse gets it as it is)
    assert json.loads(json.loads(raw)["tabs"])["id"] == "my-tabs"
