"""The settings page of a plugin (templates/addon_settings.html): the log card - showing the log is a button at the top right, writing more of it is the
switch with its days in one block - and the uninstall card, a danger zone whose question names the plugin and says what is lost. The list of the plugins
and integrations asks the same way."""

import re

from tests.test_plan_editable import _car, _install

from carassistant import connectors, db

PLUGIN = {
    "id": "plug-demo",
    "kind": "plugin",
    "name": "Plug demo",
    "version": "1",
    "settings": [{"key": "a", "label": "Setting A", "type": "text"}],
}
INTEGRATION = {
    "id": "int-demo",
    "kind": "integration",
    "name": "Int demo",
    "version": "1",
    "icon": "puzzle",
    "settings": [{"key": "a", "label": "Setting A", "type": "text"}],
    "pages": [{"id": "p", "title": "P", "item": "Entry", "fields": [{"key": "k", "label": "K", "type": "text", "role": "title"}]}],
}


def _card(page: str, name: str) -> str:
    start = page.index(f'class="card {name}"')
    return page[start : page.index("</section>", start)]


def test_the_log_card_shows_the_log_apart_from_writing_more_of_it(client):
    vid, slug = _car(client)
    pk = _install(vid, PLUGIN)
    card = _card(client.get(f"/v/{slug}/log/{pk}").text, "addon-log-set")
    head = card.split("<form", 1)[0]
    form = re.search(r'<form[^>]*id="als-form".*?</form>', card, re.S).group(0)
    assert 'class="als-head"' in head and "/log/" not in head
    assert "data-autosubmit" in form.split(">", 1)[0]  # the switch and the days save themselves: no Save button
    assert "<button" not in re.sub(r"<noscript>.*?</noscript>", "", form, flags=re.S)
    assert 'name="on"' in form and form.count('type="radio"') == 3  # the switch and its days: one block
    assert "1 day<" in form and "3 days<" in form and "7 days<" in form and "day(s)" not in card
    assert re.search(r'class="als-fold" data-show-with="#als-form input\[name=on\]" hidden', form)  # the days wait while the switch says No
    assert "/log/" not in form  # nothing of showing inside the block of writing
    settings = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    assert "addon-log-set" not in settings and 'id="log-set"' not in settings  # nothing about logs on the settings page


def test_the_days_and_the_end_follow_a_log_that_is_on(client):
    vid, slug = _car(client)
    pk = _install(vid, PLUGIN)
    with db.tx() as conn:
        connectors.set_plugin_debug(conn, vid, "plug-demo", True, 3)
    card = _card(client.get(f"/v/{slug}/log/{pk}").text, "addon-log-set")
    assert 'name="days" value="3" checked' in card and "Switches off by itself on" in card
    assert 'class="als-fold" data-show-with="#als-form input[name=on]" hidden' not in card  # the switch says Yes: the days are there
    assert 'name="days" value="1" checked' not in card


def test_the_uninstall_card_is_a_danger_zone_and_the_question_names_the_plugin(client):
    vid, slug = _car(client)
    pk = _install(vid, PLUGIN)
    page = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    card = _card(page, "addon-danger")
    assert (
        "Removes Plug demo from this car - with its settings, its token and its log data." in card
        and 'class="dz-act"' in card
        and 'class="danger"' in card
    )
    form = re.search(rf'<form[^>]*id="adel-{pk}"[^>]*>', page).group(0)
    assert 'data-confirm="Plug demo is removed from this car for good - with its settings, its token and its log data.' in form
    assert 'data-confirm-title="Uninstall Plug demo?"' in form and 'data-confirm-ok="Uninstall"' in form


def test_the_lists_ask_the_same_way_and_an_integration_has_no_token_to_lose(client):
    vid, slug = _car(client)
    plugin, integration = _install(vid, PLUGIN), _install(vid, INTEGRATION)
    for path, pk, text in (
        ("plugins", plugin, "with its settings, its token and its log"),
        ("integrations", integration, "with its settings and what it has noted"),
    ):
        page = client.get(f"/v/{slug}/{path}").text
        form = re.search(rf'<form[^>]*id="adel-{pk}"[^>]*>', page).group(0)
        assert text in form and 'data-confirm-ok="Uninstall"' in form and "data-confirm-title=" in form, (path, form)
    assert "token" not in re.search(rf'<form[^>]*id="adel-{integration}"[^>]*>', client.get(f"/v/{slug}/integrations").text).group(0)
