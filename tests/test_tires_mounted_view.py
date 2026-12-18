"""The tyres page (templates/tires_view.html): what is mounted NOW cannot be missed - a band in the card, the card framed, a check on the tab of its season - the
unit of the pressures stands between the front and the rear column, and the card of a season that has pressures but no set looks like the card of a set."""

import re
from datetime import date

from tests.test_web import create_vehicle, slug

from carassistant import db


def _two_sets(client):
    vid = create_vehicle(client, "Tyres")
    base = f"/v/{slug(vid)}/e/tires"
    client.post(
        f"{base}/save",
        data={
            "n_summer_name": "Summer set",
            "n_summer_size": "225/45 R17",
            "n_winter_name": "Winter set",
            "n_winter_size": "205/55 R16",
            "p_summer_front": "2,4",
            "p_summer_rear": "2.6",
        },
    )
    with db.tx() as conn:
        ids = {r["season"]: r["id"] for r in conn.execute("SELECT id, season FROM tires WHERE vehicle_id = ?", (vid,))}
    return vid, base, ids


def test_the_mounted_set_has_a_band_a_framed_card_and_a_check_on_its_tab(client):
    _vid, base, ids = _two_sets(client)
    assert client.post(f"{base}/{ids['summer']}/mount", follow_redirects=False).status_code in (200, 303)
    summer = client.get(f"{base}?ps=summer").text
    assert summer.count('class="tv-mount"') == 1 and "Currently mounted" in summer and f"since {date.today().isoformat()}" in summer
    assert re.search(r'class="card tire-card tv-card s-summer mounted"', summer)  # the card that is framed
    tabs = re.search(r'<nav class="seg-tabs tv-tabs".*?</nav>', summer, re.S).group(0)
    assert tabs.count('class="tv-now"') == 1 and tabs.index('class="tv-now"') < tabs.index(
        "ps=winter"
    )  # only the tab of the summer set has the check
    winter = client.get(f"{base}?ps=winter").text
    assert "tv-mount" not in winter.replace("tv-mounted", "") and "mounted" not in re.search(
        r'<article class="card tire-card[^"]*"', winter
    ).group(0)  # a set that is not mounted stays calm


def test_the_check_follows_the_set_that_is_mounted_now(client):
    _vid, base, ids = _two_sets(client)
    client.post(f"{base}/{ids['summer']}/mount", follow_redirects=False)
    client.post(f"{base}/{ids['winter']}/mount", follow_redirects=False)  # the set is changed
    page = client.get(f"{base}?ps=summer").text
    tabs = re.search(r'<nav class="seg-tabs tv-tabs".*?</nav>', page, re.S).group(0)
    assert tabs.count('class="tv-now"') == 1 and tabs.index('class="tv-now"') > tabs.index("ps=winter")
    assert 'class="tv-mount"' not in page  # (the summer set is no longer the one on the car)


def test_the_unit_stands_between_the_front_and_the_rear_column(client):
    _vid, base, _ids = _two_sets(client)
    page = client.get(f"{base}?ps=summer").text
    assert re.search(r"<i>Front</i><b class=\"tpl-unit\">bar</b><i>Rear</i>", page)
    rows = re.findall(r'<div class="tpl-row".*?</div>', page, re.S)
    assert rows and all(
        row.count("<span></span>") == 1 for row in rows
    )  # an empty cell between the two values, so that the columns line up
    assert "<b>bar</b>" not in re.search(r'<div class="tpl-head".*?</div>', page, re.S).group(
        0
    )  # (the head only keeps the picture of the car)
    edit = client.get(f"{base}?edit=1").text
    assert '<b class="tpl-unit">bar</b>' in edit


def test_a_season_with_pressures_but_no_set_is_a_card_of_that_season(client):
    vid = create_vehicle(client, "Tyres")
    base = f"/v/{slug(vid)}/e/tires"
    client.post(f"{base}/save", data={"p_allseason_front": "2.5", "p_allseason_rear": "2.7"})
    page = client.get(f"{base}?ps=allseason").text
    assert 'class="card tire-card tp-card tv-press s-allseason"' in page  # the coloured edge and the big symbol of every set card
    assert (
        'class="tpl-head"' not in page and 'class="tpl-cols"' in page
    )  # no size, no head: an empty half row with a car in the corner says nothing


def test_the_page_opens_on_the_tab_of_the_mounted_set(client):
    """The owner: the tyre page opens first on the tab where tyres are mounted (no ?ps=); with none mounted it opens on the summer tab as before; ?ps= still wins."""
    _vid, base, ids = _two_sets(client)
    opened = client.get(base).text
    assert "Summer set" in opened and "Winter set" not in opened  # nothing mounted: summer
    assert client.post(f"{base}/{ids['winter']}/mount", follow_redirects=False).status_code in (200, 303)
    opened = client.get(base).text
    assert "Winter set" in opened and "Summer set" not in opened  # the winter set is mounted: the page opens on the winter tab
    assert "Summer set" in client.get(f"{base}?ps=summer").text  # a chosen tab still wins
