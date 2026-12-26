"""Pages that belong together are one entry of the More list with a tab for each page (modules.BUNDLES, nav_web.section_tabs)."""

import re

from tests.test_web import create_vehicle, slug

from carassistant import db, modules


def _tabs(client, url):
    """The links of the tab bar a page opens with (its section tabs), or [] when it has none of the bundle kind."""
    import re

    page = client.get(url).text
    found = re.search(
        r'<nav class="seg-tabs( fold| pair)?" aria-label="[^"]*">(.*?)</nav>', page, re.S
    )  # the tab bar of the page head (a page's own tabs have another label)
    if found is None:
        return []
    return re.findall(r'href="([^"]+)" class="(on)?"', found.group(2))


def _all_on(vid):
    with db.tx() as conn:
        for key in ("service", "tasks", "parts", "mods", "manual", "files", "report"):
            modules.set_vehicle_enabled(conn, vid, key, True)


def _workshop_in_the_bar(client, vid):
    """The tests of the bundles look at a Workshop that sits in the bar (the standard order keeps it in More): the order of a car that has it there."""
    order = ["security", "service", "trips", "fuel"]
    assert client.post(f"/v/{slug(vid)}/navigation", data={"m": order, "i": [""] * len(order)}).status_code == 303


def test_each_bundle_is_one_line_in_more_and_every_page_of_it_has_the_tabs(client):
    vid = create_vehicle(client, "Bundle Car")
    _all_on(vid)
    _workshop_in_the_bar(client, vid)
    base = f"/v/{slug(vid)}"
    more = client.get(f"{base}/more").text
    for title in ("Documents", "Costs"):
        assert title in more
    entries = re.findall(r'<span class="mi-t">(.*?)</span>', more)  # the lines of the More list
    assert "Workshop" not in entries  # Service sits in the bar and its tabs lead to the others: ONE link, not a second one in More
    assert 'title="Workshop"' in more  # (it is the bar item that carries the name of the group)
    for key in ("mods", "parts"):  # the pages are reached through the entry and its tabs, not one by one
        assert f'href="{base}/{key}"' not in more
    assert f'href="{base}/files"' not in more and f'href="{base}/manual"' in more  # Documents: the entry opens on its FIRST tab, the manual
    for url, current in (
        (f"{base}/service", "/service"),
        (f"{base}/parts", "/parts"),
        (f"{base}/mods", "/mods"),
        (f"{base}/maintenance", "/maintenance"),
    ):
        tabs = _tabs(client, url)
        assert [href for href, _on in tabs] == [
            f"{base}/maintenance",
            f"{base}/service",
            f"{base}/parts",
            f"{base}/mods",
        ]  # Maintenance FIRST
        assert [href for href, on in tabs if on] == [f"{base}{current}"]  # exactly the open page is marked
    docs = _tabs(client, f"{base}/files")
    assert [href for href, _on in docs] == [f"{base}/manual", f"{base}/files"]  # the manual is the FIRST tab (the entry opens on it)
    assert len(_tabs(client, f"{base}/fixed")) == 2 and len(_tabs(client, f"{base}/costs")) == 2  # the costs: Overview | Fixed costs


def test_a_switched_off_function_leaves_the_tabs_and_a_single_page_stands_alone(client):
    vid = create_vehicle(client, "Alone Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    assert len(_tabs(client, f"{base}/service")) == 4  # the four pages of the Workshop
    with db.tx() as conn:
        modules.set_vehicle_enabled(
            conn, vid, "parts", False
        )  # the Workshop is ONE integration: one of its functions off - all four are off
    assert all(client.get(f"{base}/{page}").status_code == 404 for page in ("service", "maintenance", "parts", "mods"))
    more = client.get(f"{base}/more").text
    assert "Workshop" not in more  # and no entry for it
    with db.tx() as conn:
        modules.set_vehicle_enabled(
            conn, vid, "manual", False
        )  # the Documents are ONE integration too: the manual off - the documents are off with it
    assert client.get(f"{base}/files").status_code == 404 and client.get(f"{base}/manual").status_code == 404
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "report", False)
    assert client.get(f"{base}/invoices").status_code == 404 and client.get(f"{base}/fixed").status_code == 404


def test_a_bundle_page_in_the_bar_keeps_its_tabs_and_has_no_second_link_in_more(client):
    vid = create_vehicle(client, "Bar Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        from carassistant import navigation

        navigation.put_in_bar(conn, vid, "parts", True)  # the Workshop is ONE entry of the order: its first function stands for all of them
        in_bar = {k for k, _i in navigation.slots(conn, vid)}
    assert in_bar & {"service", "parts"} and not {"service", "parts"} <= in_bar  # one bar item for the whole group, never two
    assert len(_tabs(client, f"{base}/parts")) == 4  # the page in the bar shows the tabs all the same
    more = client.get(f"{base}/more").text
    assert "Workshop" not in re.findall(r'<span class="mi-t">(.*?)</span>', more)  # ONE link: the bar item, not a second one in More
    listed = re.findall(
        r'<a class="mi[^"]*" href="([^"]+)"', more
    )  # the lines of the More list (the bar item leads to the first tab, Maintenance)
    assert f"{base}/maintenance" not in listed and f"{base}/mods" not in listed and f"{base}/service" not in listed


def test_a_bundle_page_whose_other_page_is_in_the_bar_is_a_tab_of_that_bar_item(client):
    """Service book, Parts and Modifications are tabs of the Workshop, like Maintenance: while one of them is open the bar item of the Workshop stays marked (not
    More) and the page has the same header - no back arrow, no More list beside it - so switching between the tabs does not make the page jump. The item
    opens on the FIRST tab, Maintenance."""
    from tests.test_navigation import active_tabs

    from carassistant import navigation

    vid = create_vehicle(client, "Tab Car")
    _all_on(vid)
    _workshop_in_the_bar(client, vid)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        in_bar = {k for k, _i in navigation.slots(conn, vid)}
    assert "service" in in_bar and not ({"tasks", "parts", "mods"} & in_bar)
    for path in ("service", "maintenance", "parts", "mods"):
        html = client.get(f"{base}/{path}").text
        assert active_tabs(html) == [f"{base}/maintenance"], path  # the bar item of the bundle stays marked - and leads to its first tab
        assert 'class="back-btn' not in html and 'class="more-pane"' not in html, path
    docs = client.get(f"{base}/files").text  # a bundle with no page in the bar stays a page of More: a way back, the More list beside it
    assert active_tabs(docs) == [f"{base}/more"] and 'class="back-btn' in docs and 'class="more-pane"' in docs


def test_every_page_of_a_bundle_has_the_name_of_the_whole_group_as_its_title(client):
    """Switching between the tabs changes the tab, not the title: Workshop above Maintenance, Service book, Parts and Modifications - and the same for the costs and
    the papers. The item of the bar carries the name of the group, too."""
    vid = create_vehicle(client, "Title Car")
    _all_on(vid)
    _workshop_in_the_bar(client, vid)
    base = f"/v/{slug(vid)}"
    for path in ("service", "maintenance", "parts", "mods"):
        html = client.get(f"{base}/{path}").text
        assert "<span>Workshop</span></h1>" in html, path
    for path in ("costs", "fixed"):
        assert "<span>Costs</span></h1>" in client.get(f"{base}/{path}").text, path
    for path in ("manual", "files"):
        assert "<span>Documents</span></h1>" in client.get(f"{base}/{path}").text, path
    assert 'title="Workshop"' in client.get(f"{base}/service").text  # the bar item carries the name of the group
    from carassistant import icons

    for path in ("service", "maintenance", "parts", "mods"):
        html = client.get(f"{base}/{path}").text
        head = html.split("<h1>")[1].split("</h1>")[0]
        tabs = html.split('<nav class="seg-tabs')[1].split("</nav>")[0]
        assert icons.ICONS["toolbox"] in head, path  # the group has a symbol of its own: the toolbox ...
        assert icons.ICONS["wrench"] in tabs and icons.ICONS["toolbox"] not in tabs, path  # ... and its tab Service keeps the wrench
    assert icons.ICONS["toolbox"] in client.get(f"{base}/service").text.split('title="Workshop"')[1][:600]  # (so does the bar item)
    other = client.get(f"{base}/fuel").text  # a page that is in no bundle keeps its own title
    assert "<span>Workshop</span></h1>" not in other


def test_two_tabs_keep_both_names_on_a_phone_and_three_or_more_fold_the_others_away(client):
    """The names of the tabs fold away on a phone (only the open one names itself) when there are three or more of them; two tabs always fit, so the manual and
    the files both stay readable."""
    vid = create_vehicle(client, "Tabs Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    papers = client.get(f"{base}/manual").text.split('<nav class="seg-tabs')[1].split("</nav>")[0]
    assert papers.startswith(' pair"')  # two tabs: no fold, each half of the bar ...
    assert papers.index("Manual") < papers.index("Files")  # ... the manual first, both names in the bar
    costs = client.get(f"{base}/costs").text.split('<nav class="seg-tabs')[1].split(">")[0]
    assert " pair" in costs and " fold" not in costs  # the costs have two tabs: both names fit
    bar = client.get(f"{base}/service").text.split('<nav class="seg-tabs')[1].split(">")[0]
    assert " fold" in bar  # four tabs (Workshop): the others fold away on a phone


def test_the_standard_order_shows_the_workshop_and_the_documents_as_one_entry_each_in_more(client):
    """A car that nobody has arranged: the bar holds Trips, Security, Map and Fuel; More lists the Workshop, Tyres, Appointments, Costs and the Documents - the
    Workshop and the Documents as ONE entry each, the manual leading the Documents."""
    vid = create_vehicle(client, "Standard Car")
    _all_on(vid)
    base = f"/v/{slug(vid)}"
    more = client.get(f"{base}/more").text
    entries = list(
        dict.fromkeys(re.findall(r'<span class="mi-t">(.*?)</span>', more))
    )  # (the list stands twice on a wide page: once is enough)
    shown = [e for e in entries if e in ("Workshop", "Tyres", "Appointments", "Costs", "Documents")]
    assert shown == ["Workshop", "Tyres", "Appointments", "Costs", "Documents"], entries  # THE order of More
    assert (
        f'href="{base}/maintenance"' in more and f'href="{base}/manual"' in more and f'href="{base}/files"' not in more
    )  # each entry opens on its FIRST tab
    bar = client.get(base).text.split('id="tabbar"')[1].split("</nav>")[0]
    assert [bar.index(page) for page in (f"{base}/trips", f"{base}/security", f"{base}/map", f"{base}/fuel")] == sorted(
        bar.index(page) for page in (f"{base}/trips", f"{base}/security", f"{base}/map", f"{base}/fuel")
    )  # the bar: in this order
