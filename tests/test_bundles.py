"""Pages that belong together are one entry of the More list with a tab for each page (modules.BUNDLES, nav_web.section_tabs)."""

import re

from tests.test_web import create_vehicle, slug

from carassistant import db, modules


def _tabs(client, url):
    """The links of the tab bar a page opens with (its section tabs), or [] when it has none of the bundle kind."""
    import re

    page = client.get(url).text
    if '<nav class="seg-tabs fold' not in page:
        return []
    nav = page.split('<nav class="seg-tabs fold')[1].split("</nav>")[0]
    return re.findall(r'href="([^"]+)" class="(on)?"', nav)


def _all_on(vid):
    with db.tx() as conn:
        for key in ("service", "tasks", "parts", "mods", "docs", "manual", "report"):
            modules.set_vehicle_enabled(conn, vid, key, True)


def test_each_bundle_is_one_line_in_more_and_every_page_of_it_has_the_tabs(client):
    vid = create_vehicle(client, "Bundle Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    more = client.get(f"{base}/more").text
    for title in ("Documents &amp; manual", "Costs"):
        assert title in more
    entries = re.findall(r'<span class="mi-t">(.*?)</span>', more)  # the lines of the More list
    assert "Workshop" not in entries  # Service sits in the bar and its tabs lead to the others: ONE link, not a second one in More
    assert 'title="Workshop"' in more  # (it is the bar item that carries the name of the group)
    for key in ("mods", "parts", "manual"):  # the pages are reached through the entry and its tabs, not one by one
        assert f'href="{base}/e/{key}"' not in more if key != "manual" else f'href="{base}/manual"' not in more
    for url, current in (
        (f"{base}/e/service", "/e/service"),
        (f"{base}/e/parts", "/e/parts"),
        (f"{base}/e/mods", "/e/mods"),
        (f"{base}/e/tasks", "/e/tasks"),
    ):
        tabs = _tabs(client, url)
        assert [href for href, _on in tabs] == [f"{base}/e/service", f"{base}/e/tasks", f"{base}/e/parts", f"{base}/e/mods"]
        assert [href for href, on in tabs if on] == [f"{base}{current}"]  # exactly the open page is marked
    docs = _tabs(client, f"{base}/docs")
    assert [href for href, _on in docs] == [f"{base}/docs", f"{base}/manual"]
    assert (
        len(_tabs(client, f"{base}/invoices")) == 3
        and len(_tabs(client, f"{base}/e/fixed")) == 3
        and len(_tabs(client, f"{base}/report")) == 3
    )


def test_a_switched_off_function_leaves_the_tabs_and_a_single_page_stands_alone(client):
    vid = create_vehicle(client, "Alone Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "parts", False)
        modules.set_vehicle_enabled(conn, vid, "mods", False)
    assert [href for href, _on in _tabs(client, f"{base}/e/service")] == [f"{base}/e/service", f"{base}/e/tasks"]
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "tasks", False)
    assert _tabs(client, f"{base}/e/service") == []  # one page left: no tab bar
    more = client.get(f"{base}/more").text
    assert "Workshop" not in more  # and no bundle entry: the page has its own
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "manual", False)
    assert _tabs(client, f"{base}/docs") == []
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "report", False)
    assert client.get(f"{base}/invoices").status_code == 404 and client.get(f"{base}/e/fixed").status_code == 404


def test_a_bundle_page_in_the_bar_keeps_its_tabs_and_has_no_second_link_in_more(client):
    vid = create_vehicle(client, "Bar Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        from carassistant import navigation

        navigation.put_in_bar(conn, vid, "parts", True)  # the Workshop is ONE entry of the order: its first function stands for all of them
        in_bar = {k for k, _i in navigation.slots(conn, vid)}
    assert in_bar & {"service", "parts"} and not {"service", "parts"} <= in_bar  # one bar item for the whole group, never two
    assert len(_tabs(client, f"{base}/e/parts")) == 4  # the page in the bar shows the tabs all the same
    more = client.get(f"{base}/more").text
    assert "Workshop" not in re.findall(r'<span class="mi-t">(.*?)</span>', more)  # ONE link: the bar item, not a second one in More
    assert f'href="{base}/e/tasks"' not in more and f'href="{base}/e/mods"' not in more


def test_a_bundle_page_whose_other_page_is_in_the_bar_is_a_tab_of_that_bar_item(client):
    """Extra work, Parts and Modifications are tabs of Service: while one of them is open the bar item Service stays marked (not More) and the page has the
    header of the Service page - no back arrow, no More list beside it - so switching between the tabs does not make the page jump."""
    from tests.test_navigation import active_tabs

    from carassistant import navigation

    vid = create_vehicle(client, "Tab Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        in_bar = {k for k, _i in navigation.slots(conn, vid)}
    assert "service" in in_bar and not ({"tasks", "parts", "mods"} & in_bar)
    for path in ("service", "tasks", "parts", "mods"):
        html = client.get(f"{base}/e/{path}").text
        assert active_tabs(html) == [f"{base}/e/service"], path  # the bar item of the bundle stays marked
        assert 'class="back-btn' not in html and 'class="more-pane"' not in html, path
    docs = client.get(f"{base}/docs").text  # a bundle with no page in the bar stays a page of More: a way back, the More list beside it
    assert active_tabs(docs) == [f"{base}/more"] and 'class="back-btn' in docs and 'class="more-pane"' in docs


def test_every_page_of_a_bundle_has_the_name_of_the_whole_group_as_its_title(client):
    """Switching between the tabs changes the tab, not the title: Workshop above Service, Extra work, Parts and Modifications - and the same for the costs and
    the papers. The item of the bar carries the name of the group, too."""
    vid = create_vehicle(client, "Title Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    for path in ("e/service", "e/tasks", "e/parts", "e/mods"):
        html = client.get(f"{base}/{path}").text
        assert "<span>Workshop</span></h1>" in html, path
    for path in ("report", "e/fixed", "invoices"):
        assert "<span>Costs</span></h1>" in client.get(f"{base}/{path}").text, path
    for path in ("docs", "manual"):
        assert "<span>Documents &amp; manual</span></h1>" in client.get(f"{base}/{path}").text, path
    assert 'title="Workshop"' in client.get(f"{base}/e/service").text  # the bar item carries the name of the group
    from carassistant import icons

    for path in ("e/service", "e/tasks", "e/parts", "e/mods"):
        html = client.get(f"{base}/{path}").text
        head = html.split("<h1>")[1].split("</h1>")[0]
        tabs = html.split('<nav class="seg-tabs')[1].split("</nav>")[0]
        assert icons.ICONS["toolbox"] in head, path  # the group has a symbol of its own: the toolbox ...
        assert icons.ICONS["wrench"] in tabs and icons.ICONS["toolbox"] not in tabs, path  # ... and its tab Service keeps the wrench
    assert icons.ICONS["toolbox"] in client.get(f"{base}/e/service").text.split('title="Workshop"')[1][:600]  # (so does the bar item)
    other = client.get(f"{base}/e/fuel").text  # a page that is in no bundle keeps its own title
    assert "<span>Workshop</span></h1>" not in other
