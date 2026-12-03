"""The foot of a tyre set on the edit page: a set that is NOT mounted has a button of its own ("The tyres were mounted"), a row, the whole width; a mounted set has
none. Under it, bottom right, *Clear* (asks first: it removes the set - and with it the tyre type, the pressures of the season and "mounted") and *Save*."""

import json
import re
import sys
from pathlib import Path

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))


def _sets(client):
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
            "p_winter_front": "2,7",
        },
    )
    with db.tx() as conn:
        ids = {r["season"]: r["id"] for r in conn.execute("SELECT id, season FROM tires WHERE vehicle_id = ?", (vid,))}
    return vid, base, ids


def _cards(page: str) -> dict:
    """The cards of the SETS of the edit page (not the blank card of a season without a set) by the heading typed in them -> the text of the card."""
    found = {}
    for card in re.findall(r"<article.*?</article>", page, re.S):
        title = re.search(r'class="tf-title" name="t\d+_name"[^>]*value="([^"]*)"', card)
        if title:
            found[title.group(1)] = card
    return found


def test_only_a_set_that_is_not_mounted_has_the_mount_button(client):
    _vid, base, ids = _sets(client)
    cards = _cards(client.get(f"{base}?edit=1").text)
    assert set(cards) == {"Summer set", "Winter set"}
    for (
        card
    ) in cards.values():  # nothing is mounted yet: both sets offer the button, in a row of their own and not in the row of Clear / Save
        assert card.count("mount-set") == 1 and "The tyres were mounted" in card
        assert card.index("mount-set") < card.index('class="nm-actions"')
    client.post(f"{base}/{ids['summer']}/mount")
    cards = _cards(client.get(f"{base}?edit=1").text)
    assert (
        "mount-set" not in cards["Summer set"] and "The tyres were mounted" not in cards["Summer set"]
    )  # the button goes when it is mounted
    assert cards["Winter set"].count("mount-set") == 1


def test_clear_is_asked_for_and_there_is_no_delete_box_any_more(client):
    _vid, base, ids = _sets(client)
    page = client.get(f"{base}?edit=1").text
    assert 'data-confirm-title="Clear tyre data?"' in page and 'data-confirm-ok="Clear"' in page  # the question of the dialog
    for card in _cards(page).values():
        clear = re.search(r'<button[^>]*name="clear"[^>]*>', card).group(0)
        assert "formnovalidate" in clear and 'data-confirm="Clear all data of these tyres, the tyre pressures too?' in clear
        assert ">Clear<" in card.replace(" ", "") or "Clear</span>" in card
    assert "_del" not in page and "te-check" not in page  # (the check box "Delete" is gone)
    assert f'name="clear" value="{ids["summer"]}"' in page and f'name="clear" value="{ids["winter"]}"' in page


def test_the_mount_button_saves_what_is_typed_and_mounts_the_set(client):
    _vid, base, ids = _sets(client)
    r = client.post(
        f"{base}/save",
        data={
            "mounted": str(ids["winter"]),
            f"t{ids['winter']}_name": "Winter 2026",
            f"t{ids['winter']}_size": "205/55 R16",
            f"t{ids['summer']}_name": "Summer set",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    with db.tx() as conn:
        winter = conn.execute("SELECT name, mounted, mounted_date FROM tires WHERE id = ?", (ids["winter"],)).fetchone()
        summer = conn.execute("SELECT mounted FROM tires WHERE id = ?", (ids["summer"],)).fetchone()
    assert (winter["name"], winter["mounted"]) == ("Winter 2026", 1) and winter["mounted_date"] and summer["mounted"] == 0


def test_clear_removes_the_set_its_pressures_and_its_mounted_state_and_nothing_else(client):
    vid, base, ids = _sets(client)
    client.post(f"{base}/{ids['summer']}/mount")
    # the page of a set that is mounted: Clear on it - the typed values of the form come along, the cleared set is not read again
    client.post(
        f"{base}/save",
        data={
            "clear": str(ids["summer"]),
            f"t{ids['summer']}_name": "",  # (typed empty: must not raise "name is a must" for a set that is thrown away)
            f"t{ids['winter']}_name": "Winter set",
            "p_summer_front": "2,4",
            "p_winter_front": "2,7",
        },
        follow_redirects=False,
    )
    with db.tx() as conn:
        left = [(x["season"], x["mounted"]) for x in conn.execute("SELECT season, mounted FROM tires WHERE vehicle_id = ?", (vid,))]
        pressure = [x["season"] for x in conn.execute("SELECT season FROM tire_pressure WHERE vehicle_id = ?", (vid,))]
    assert left == [("winter", 0)]  # the summer set is gone, and nothing on the car is mounted any more
    assert pressure == ["winter"]  # the pressures of the summer went with it, the winter ones stay
    page = client.get(f"/v/{slug(vid)}/e/tires?ps=summer").text
    assert "Currently mounted" not in page and "No tyre set for this season" in page


def test_clear_and_mount_of_the_same_set_in_one_request_only_clear(client):
    vid, base, ids = _sets(client)
    client.post(f"{base}/save", data={"clear": str(ids["winter"]), "mounted": str(ids["winter"]), f"t{ids['winter']}_name": "Winter set"})
    with db.tx() as conn:
        assert [x["season"] for x in conn.execute("SELECT season FROM tires WHERE vehicle_id = ?", (vid,))] == ["summer"]
        assert conn.execute("SELECT COUNT(*) FROM tires WHERE vehicle_id = ? AND mounted = 1", (vid,)).fetchone()[0] == 0


def test_clear_of_a_set_of_another_car_changes_nothing(client):
    _vid, _base, ids = _sets(client)
    other = create_vehicle(client, "Other")
    client.post(f"/v/{slug(other)}/e/tires/save", data={"clear": str(ids["summer"]), "n_summer_name": "Mine"})
    with db.tx() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM tires WHERE id = ?", (ids["summer"],)).fetchone()[0] == 1
        )  # (the id belongs to the first car)


LAYOUT = """JSON.stringify((function () {
  var r = function (e) { return e.getBoundingClientRect(); };
  return {over: document.documentElement.scrollWidth - innerWidth, cards: [].filter.call(document.querySelectorAll('.tire-form'), function (card) { return card.offsetWidth > 0; }).map(function (card) {
    var b = card.querySelector('.mount-set'), a = card.querySelector('.nm-actions'), cr = r(card), ar = r(a);
    var cs = getComputedStyle(card), inner = cr.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    var btns = [].map.call(a.querySelectorAll('button'), function (x) { var q = r(x); return {top: Math.round(q.top), right: Math.round(q.right), left: Math.round(q.left), height: Math.round(q.height)}; });
    return {mount: b ? {w: Math.round(r(b).width), inner: Math.round(inner), top: Math.round(r(b).top), bottom: Math.round(r(b).bottom), height: Math.round(r(b).height), text: b.textContent.trim(), cut: [].some.call(b.querySelectorAll('span'), function (s) { return s.scrollWidth > s.clientWidth + 1; })} : null,
            actionsTop: Math.round(ar.top), actionsRight: Math.round(ar.right), cardRight: Math.round(cr.right), btns: btns, mounted: card.classList.contains('mounted')};
  })};
})())"""


@pytest.mark.parametrize("width", [320, 390, 1100])
def test_the_mount_button_is_a_row_of_its_own_and_clear_and_save_stay_in_one_line(width):
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug_, _pk), Browser() as b:
        seen = 0
        for season in ("summer", "winter", "allseason"):
            b.open(f"{base}/v/{slug_}/e/tires?edit=1&ps={season}", width, 1000, 1, settle=1.0)
            b.wait_for("document.readyState === 'complete' && document.querySelector('.tire-form')", seconds=20)
            got = json.loads(b.run(LAYOUT))
            assert got["over"] <= 0, (width, season, got)
            for card in got["cards"]:
                seen += 1
                assert len(card["btns"]) >= 1 and len({x["top"] for x in card["btns"]}) == 1, (
                    "Clear and Save in ONE line",
                    width,
                    season,
                    card,
                )
                assert card["actionsRight"] <= card["cardRight"], (width, season, card)
                if card["mounted"]:
                    assert card["mount"] is None, (width, season, card)
                    continue
                m = card["mount"]
                assert m and m["text"] == "The tyres were mounted" and not m["cut"], (width, season, card)
                assert m["w"] >= m["inner"] - 2, ("the whole width of the card", width, season, card)  # 100 %
                assert m["height"] >= 44 and m["bottom"] <= card["actionsTop"], ("a row above Clear / Save", width, season, card)
        assert seen >= 1
