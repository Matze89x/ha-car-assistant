"""Whose drives the Home tile of the driving style is about (the widget setting "who": everybody, the person who looks, one driver), where it leads, and that
the users of the app stay on the list of drivers."""

from datetime import date, timedelta

import pytest
from tests.test_drivestyle import _drive, calm_drive
from tests.test_trip_driver import _names
from tests.test_web import create_vehicle, slug

from carassistant import accounts, db, tripnames, vehiclebackup, widgets

PW = "a long password 1"


def _car(client, name="Style Car"):
    """Four drives of Driver A, three of Driver B."""
    vid = create_vehicle(client, name)
    with db.tx() as conn:
        for i, who in enumerate(["Driver A"] * 4 + ["Driver B"] * 3):
            _drive(conn, vid, (date.today() - timedelta(days=i + 1)).isoformat(), calm_drive(), driver=who)
        tripnames.add(conn, "driver", "Driver A")
        tripnames.add(conn, "driver", "Driver B")
    return vid


def _choose(vid, who):
    with db.tx() as conn:
        widgets.save(conn, vid, ["drivestyle"], {}, {"drivestyle"}, {"drivestyle": {"who": who}})


def _tile(client, vid):
    page = client.get(f"/v/{slug(vid)}").text
    slot = page[page.index('data-k="drivestyle"') :]
    return (
        slot[: slot.index('class="wd-slot')] if 'class="wd-slot' in slot else slot.split("</section>")[0]
    )  # (a tile without a link is no <a>)


def _option(vid):
    with db.tx() as conn:
        tile = next(w for w in widgets.layout(conn, vid) if w.key == "drivestyle")
    return dict(tile.options).get("who"), tile.opts.get("who")


def test_everybody_is_the_standard_and_the_names_are_those_on_the_drives(client):
    vid = _car(client)
    assert _option(vid) == (("all", "me", "d:Driver A", "d:Driver B"), "all")
    tile = _tile(client, vid)
    assert "7 " in tile and "Driver A" not in tile.split('class="wd-b"')[1]
    assert f'/v/{slug(vid)}/trips?tab=analysis&amp;ap=30&amp;who="' in tile  # the analysis shows everybody too
    plain = create_vehicle(client, "Nobody Named")
    with db.tx() as conn:
        _drive(conn, plain, date.today().isoformat(), calm_drive())
    assert _option(plain) == (None, None)


def test_one_driver_is_named_counted_and_preselected_behind_the_tile(client):
    vid = _car(client)
    _choose(vid, "d:Driver B")
    tile = _tile(client, vid)
    assert '<span class="ds-nw">Driver B</span>' in tile and "3 " in tile
    assert 'tab=analysis&amp;ap=30&amp;who=Driver%20B"' in tile
    behind = client.get(f"/v/{slug(vid)}/trips?tab=analysis&ap=30&who=Driver%20B").text
    assert '<option value="Driver B" selected>' in behind
    client.get(f"/v/{slug(vid)}/trips?tab=analysis&ap=30&who=")  # what the tile of everybody leads to: the filter is off again
    assert "selected>Driver B" not in client.get(f"/v/{slug(vid)}/trips?tab=analysis").text


def test_too_few_drives_keep_the_tile_and_say_so_never_the_figures_of_others(client):
    vid = _car(client)
    with db.tx() as conn:
        conn.execute(
            "UPDATE trips SET driver = 'Driver A' WHERE driver = 'Driver B' AND id NOT IN (SELECT MAX(id) FROM trips WHERE driver = 'Driver B')"
        )
    _choose(vid, "d:Driver B")
    tile = _tile(client, vid)
    assert "Not enough drives yet" in tile and "Driver B" in tile and "ds-meter" not in tile


def test_me_is_the_person_who_looks(client, monkeypatch):
    from carassistant import web

    vid = _car(client)
    _choose(vid, "me")
    for who, shown in (("Driver B", "Driver B"), ("", None), ("Somebody Else", "Somebody Else")):
        monkeypatch.setattr(web, "signed_in_name", lambda request, who=who: who)
        tile = _tile(client, vid)
        if shown is None:  # nobody knows who looks: everybody
            assert "ds-meter" in tile and 'ds-nw">Driver' not in tile
        elif shown == "Driver B":
            assert '<span class="ds-nw">Driver B</span>' in tile and 'who=Driver%20B"' in tile
        else:
            assert "Not enough drives yet" in tile and "ds-meter" not in tile
            assert "tab=analysis" not in tile  # no link: the page behind could only show everybody


def test_the_choice_follows_a_rename_and_falls_back_when_the_name_is_gone(client):
    vid = _car(client)
    _choose(vid, "d:Driver B")
    with db.tx() as conn:
        tripnames.rename(conn, "driver", "Driver B", "Driver C")
    assert _option(vid)[1] == "d:Driver C"
    with db.tx() as conn:
        conn.execute("UPDATE trips SET driver = 'Driver A'")
    assert _option(vid)[1] == "all"
    _choose(vid, "d:Nobody")  # a value that is not offered changes nothing
    assert _option(vid)[1] == "all"


def test_the_choice_holds_when_a_newer_drive_writes_the_name_in_another_case(client):
    vid = _car(client)
    _choose(vid, "d:Driver B")
    with db.tx() as conn:
        _drive(conn, vid, date.today().isoformat(), calm_drive(), driver="driver b")
    assert _option(vid)[1] == "d:driver b"
    assert "ds-meter" in _tile(client, vid)


def test_the_choice_is_saved_from_home_and_travels_in_the_backup(client, monkeypatch, tmp_path):
    from tests.test_trip_driver import _new_system

    vid = _car(client)
    r = client.post(f"/v/{vid}/widgets", data={"ajax": "1", "k": "drivestyle", "on_drivestyle": "1", "opt_drivestyle_who": "d:Driver A"})
    assert r.status_code == 200 and _option(vid)[1] == "d:Driver A"
    assert '<option value="d:Driver A" selected>Driver A</option>' in client.get(f"/v/{vid}/widgets").text
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        assert _option_in(conn, vehiclebackup.restore(conn, data)) == "d:Driver A"


def _option_in(conn, vid):
    return next(w for w in widgets.layout(conn, vid) if w.key == "drivestyle").opts.get("who")


def test_users_cannot_be_taken_off_the_list_of_drivers(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        accounts.create_user(conn, "boss.login", PW, "Driver A")
        tripnames.add(conn, "driver", "Driver B")
    r = client.post("/trip-names/driver", data={"action": "delete", "name": "driver a"})
    assert r.status_code == 400 and "stays on the list" in r.json()["message"]
    with db.tx() as conn:
        assert "Driver A" in _names(conn) and tripnames.fixed(conn, "driver") == ["Driver A"] and tripnames.fixed(conn, "category") == []
    window = client.get(f"/v/{vid}/trips").text
    window = window[window.index('<dialog id="tn-driver"') :]
    window = window[: window.index("</dialog>")]
    rows = {name: window[window.index(f'<li class="nm-row" data-value="{name}"') :].split("</li>")[0] for name in ("Driver A", "Driver B")}
    assert "data-tn-delete disabled" in rows["Driver A"] and "data-tn-delete disabled" not in rows["Driver B"]
    assert "Users of the app always stay on the list." in window

    got = client.post("/trip-names/driver", data={"action": "rename", "old": "Driver A", "name": "Driver Z"}).json()
    assert got["fixed"] == ["Driver Z"]  # renamed: still the user
    with db.tx() as conn, pytest.raises(tripnames.NameRefused, match=r"tn\.fixed"):
        tripnames.remove(conn, "driver", "Driver Z")
    assert client.post("/trip-names/driver", data={"action": "delete", "name": "Driver B"}).status_code == 200


def test_the_entry_of_a_user_survives_a_second_account_of_the_same_name(env):
    with db.tx() as conn:
        admin = accounts.create_user(conn, "boss.login", PW, "Driver A", admin=True)
        tripnames.rename(conn, "driver", "Driver A", "Driver Z")
        other = accounts.create_user(conn, "second.login", PW, "Driver Z")
        accounts.delete_user(conn, other, admin)
        assert "Driver Z" in _names(conn) and tripnames.fixed(conn, "driver") == ["Driver Z"]


def test_taking_off_a_leftover_old_name_keeps_the_user_under_the_new_one(env):
    with db.tx() as conn:
        accounts.create_user(conn, "boss.login", PW, "Driver A")
        tripnames.rename(conn, "driver", "Driver A", "Driver Z")
        tripnames.merge(conn, "driver", ["Driver A"])  # (a restored backup from before the rename)
        tripnames.remove(conn, "driver", "Driver A")
        assert tripnames.mine(conn, "Driver A") == "Driver Z" and tripnames.fixed(conn, "driver") == ["Driver Z"]
