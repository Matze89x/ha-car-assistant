"""Every further car goes through the same step as the first car in the guide (*What do you want to use?*): the functions and - at the foot - the extras.
The extras are everything the official source offers, read from the internet when the step opens; what is switched on is fetched fresh and added. The step has
no Skip and no Back: it ends with *Continue*."""

import json

import pytest
from tests.test_web import create_vehicle

from carassistant import db, sources


def _pkg(pkg_id, name, description, version="1.0", min_app=""):
    entry = {"id": pkg_id, "name": name, "description": description, "version": version}
    if min_app:
        entry["min_app"] = min_app
    return entry


def _manifest(pkg_id, name, description, version="1.0"):
    return {"id": pkg_id, "name": name, "version": version, "description": description, "settings": []}


@pytest.fixture
def official(monkeypatch):
    """The official source on the internet, as a dict (path -> text): change it between two page views to see that the step reads it every time."""
    state = {"files": {}, "seen": [], "online": True}

    def publish(integrations=(), plugins=()):
        state["files"] = {
            "integrations/index.json": json.dumps({"packages": list(integrations)}),
            "plugins/index.json": json.dumps({"packages": list(plugins)}),
        }
        for kind, listed in (("integrations", integrations), ("plugins", plugins)):
            for p in listed:
                state["files"][f"{kind}/{p['id']}/plugin.json"] = json.dumps(_manifest(p["id"], p["name"], p["description"], p["version"]))

    def fake_http(url, headers, check_host, limit=0):
        state["seen"].append(url)
        if not state["online"]:
            raise sources.SourceError("err.src_net")
        for path, text in state["files"].items():
            if url.endswith("/" + path):
                return text.encode()
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    state["publish"] = publish
    publish(
        integrations=[
            _pkg("emergency", "Breakdown and accident", "The card for the glove box."),
            _pkg("brand-new", "Brand New", "Something the guide has never heard of."),
        ],
        plugins=[_pkg("home-assistant", "Home Assistant", "Entities come in.")],
    )
    return state


def _two_cars(client):
    create_vehicle(client, "First Car")  # the guide's own car
    r = client.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Second Car"}, follow_redirects=False)
    return r


def test_a_further_car_is_led_to_the_step_the_first_car_has(client, official):
    r = _two_cars(client)
    assert r.status_code == 303 and r.headers["location"].endswith("/v/second-car/setup")
    page = client.get("/v/second-car/setup").text
    assert "What do you want to use?" in page and 'action="/v/second-car/setup"' in page
    assert 'name="on" value="tires" checked' in page and 'name="group" value="service" checked' in page  # everything is on to begin with
    assert "Step 4 of 5" not in page and 'id="tabbar"' not in page  # (not a step of the first-start guide: the guide has five)


def test_the_first_car_still_goes_through_the_guide_and_not_through_this_step(client, official):
    r = client.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Only Car"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/functions")


def test_the_step_has_no_skip_and_no_back_only_cancel_at_the_left_and_continue(client, official):
    _two_cars(client)
    page = client.get("/v/second-car/setup").text
    nav = page[page.index('class="step-nav"') :]
    nav = nav[: nav.index("</form>")]
    assert "<a " not in nav and "Skip" not in page and "Back" not in nav  # no way round the step, no step back
    assert nav.count("<button") == 2 and nav.index("Cancel") < nav.index("Continue")  # Cancel at the left, Continue at the right
    assert 'formaction="/v/second-car/setup/cancel"' in nav


def test_cancel_takes_the_car_that_was_just_made_away_again_with_everything(client, official):
    _two_cars(client)
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = 'second-car'").fetchone()["id"]
        assert (
            conn.execute("SELECT value FROM settings WHERE key = ?", (f"setup.new.{vid}",)).fetchone() is not None
        )  # (it is in its first step)
    r = client.post("/v/second-car/setup/cancel", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith("/vehicles")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles WHERE slug = 'second-car'").fetchone()[0] == 0
        assert (
            conn.execute("SELECT COUNT(*) FROM settings WHERE key LIKE ?", (f"%.{vid}",)).fetchone()[0] == 0
        )  # nothing of it is left behind
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 1  # the first car is untouched
    assert client.get("/v/second-car/setup").status_code == 404


def test_cancel_never_touches_a_car_that_went_through_its_step_or_is_older(client, official):
    _two_cars(client)
    client.post("/v/second-car/setup", data={"on": ["fuel"]})  # Continue: the car stays ...
    page = client.get("/v/second-car/setup").text
    assert "Cancel" not in page[page.index('class="step-nav"') :]  # ... and its step has no Cancel any more
    r = client.post("/v/second-car/setup/cancel", follow_redirects=False)  # (somebody sends the cancel anyway)
    assert r.status_code == 303 and r.headers["location"].endswith("/v/second-car")
    first = client.post("/v/first-car/setup/cancel", follow_redirects=False)  # the first car was never made by the form of a further car
    assert first.status_code == 303 and first.headers["location"].endswith("/v/first-car")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 2


def test_an_old_unfinished_car_is_not_taken_away_by_a_late_cancel(client, official):
    _two_cars(client)
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = 'second-car'").fetchone()["id"]
        db.set_setting(conn, f"setup.new.{vid}", "1000")  # made long ago and never finished
    client.post("/v/second-car/setup/cancel")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles WHERE slug = 'second-car'").fetchone()[0] == 1


def test_the_extras_are_everything_the_official_source_offers_not_only_three_known_ones(client, official):
    _two_cars(client)
    page = client.get("/v/second-car/setup").text
    extras = page[page.index(">Extras<") :]
    for pkg in ("integration:emergency", "integration:brand-new", "plugin:home-assistant"):
        assert f'name="pkg" value="{pkg}"' in extras and f'value="{pkg}" checked' not in extras, pkg  # all there, all off
    assert (
        "Breakdown &amp; accident" in extras and "An emergency card for the glove box" in extras
    )  # the guide's own words for a package it knows
    assert "Brand New" in extras and "Something the guide has never heard of." in extras  # any other: what its list says
    assert "conn-who" in extras  # (the known ones say who they are for)


def test_the_step_reads_the_official_source_every_time_it_opens(client, official):
    _two_cars(client)
    client.get("/v/second-car/setup")
    asked = len(official["seen"])
    assert asked >= 2 and any(u.endswith("integrations/index.json") for u in official["seen"])  # it asked the internet
    official["publish"](
        integrations=[_pkg("emergency", "Breakdown and accident", "x"), _pkg("later-one", "Later One", "Published a minute ago.")]
    )
    page = client.get("/v/second-car/setup").text
    assert len(official["seen"]) > asked and 'value="integration:later-one"' in page  # the new package is there at once
    assert 'value="plugin:home-assistant"' not in page and 'value="integration:brand-new"' not in page  # and what left the list is gone


def test_sources_are_for_all_cars_so_a_source_somebody_added_is_read_and_offered_to_every_new_car(client, official, monkeypatch):
    """A source is server-wide (not a thing of one car): the one somebody entered is asked when the step opens, its packages stand with the official ones and
    say where they come from; the same package in two sources is offered once - from the official one."""
    own = {
        "integrations/index.json": json.dumps(
            {"packages": [_pkg("own-thing", "Own Thing", "From my own source."), _pkg("emergency", "Fake", "Not the real one.")]}
        ),
        "plugins/index.json": json.dumps({"packages": []}),
        "integrations/own-thing/plugin.json": json.dumps(_manifest("own-thing", "Own Thing", "From my own source.")),
    }
    inner = sources._http

    def both(url, headers, check_host, limit=0):
        if url.startswith("https://example.com/own/"):
            for path, text in own.items():
                if url.endswith("/" + path):
                    return text.encode()
            raise sources.SourceError("err.src_missing")
        return inner(url, headers, check_host, limit)

    monkeypatch.setattr(sources, "_http", both)
    client.post("/sources", data={"kind": "integration", "url": "https://example.com/own", "name": "My Own"})
    _two_cars(client)
    page = client.get("/v/second-car/setup").text
    extras = page[page.index(">Extras<") :]
    assert 'value="integration:own-thing"' in extras and "From the source My Own" in extras  # it is offered, and says where it comes from
    assert extras.count('value="integration:emergency"') == 1 and "Not the real one." not in extras  # one package, the official one wins
    assert "From the source" not in extras.split("Own Thing")[0]  # (the official packages do not say it)
    client.post("/v/second-car/setup", data={"on": ["fuel"], "pkg": ["integration:own-thing"]})
    with db.tx() as conn:
        row = conn.execute(
            "SELECT s.name FROM vehicle_addons a JOIN sources s ON s.id = a.source_id WHERE a.addon_id = 'own-thing'"
        ).fetchone()
    assert row is not None and row["name"] == "My Own"  # installed from the source that offered it
    create_vehicle(client, "Third Car")  # the source belongs to the app: the next car sees it as well
    assert 'value="integration:own-thing"' in client.get("/v/third-car/setup").text  # (it is not on that car: offered again)


def test_a_package_of_somebody_else_without_a_min_app_still_works_everywhere(client, official):
    """Compatibility: packages written before ``min_app`` existed (or by people who never give it) are offered, installed and kept like before - only a package
    that NAMES a newer app is held back."""
    from carassistant import addons

    official["publish"](integrations=[_pkg("old-style", "Old Style", "Written long ago.")])  # (no min_app in the list ...)
    assert addons.check_min_app(_manifest("old-style", "Old Style", "Written long ago.")) is None  # ... nor in the package itself
    _two_cars(client)
    assert 'value="integration:old-style"' in client.get("/v/second-car/setup").text
    client.post("/v/second-car/setup", data={"on": ["fuel"], "pkg": ["integration:old-style"]})
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_addons WHERE addon_id = 'old-style'").fetchone()[0] == 1


def test_a_package_for_a_newer_app_is_not_offered(client, official):
    official["publish"](
        integrations=[_pkg("too-new", "Too New", "Needs more.", min_app="99.0"), _pkg("fits", "Fits", "Runs here.", min_app="0.1")]
    )
    _two_cars(client)
    page = client.get("/v/second-car/setup").text
    assert 'value="integration:fits"' in page and "too-new" not in page


def test_without_a_connection_the_known_list_stays_and_a_notice_says_so(client, official):
    _two_cars(client)
    client.get("/v/second-car/setup")  # (read once: the list is known now)
    official["online"] = False
    page = client.get("/v/second-car/setup").text
    assert "The source could not be reached." in page and 'class="notice warn"' in page
    assert 'value="integration:brand-new"' in page  # what was known stays


def test_nothing_to_add_is_the_empty_card_with_one_sentence(client, official):
    official["publish"]()
    _two_cars(client)
    page = client.get("/v/second-car/setup").text
    extras = page[page.index(">Extras<") :]
    assert 'class="card empty-state"' in extras and "Nothing to add right now" in extras and 'name="pkg"' not in extras


def test_without_any_source_the_step_still_works(client, official):
    _two_cars(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM source_packages")
        conn.execute("DELETE FROM sources")
    page = client.get("/v/second-car/setup").text
    assert "Nothing to add right now" in page and 'name="pkg"' not in page and "Continue" in page


def test_continue_applies_the_functions_and_installs_what_was_switched_on(client, official):
    _two_cars(client)
    r = client.post(
        "/v/second-car/setup",
        data={"on": ["fuel"], "group": ["service"], "pkg": ["integration:emergency", "plugin:nonsense", "integration:home-assistant"]},
        follow_redirects=False,
    )
    assert r.status_code == 303 and r.headers["location"].endswith("/v/second-car?m=saved")
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE slug = 'second-car'").fetchone()["id"]
        have = {row["addon_id"] for row in conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (vid,))}
        from carassistant import modules

        off = modules.vehicle_off(conn, vid)
    assert have == {"emergency"}  # only what was on AND offered (a wrong kind or an unknown id is refused)
    assert "tires" in off and "fuel" not in off  # what was left off is off
    again = client.get("/v/second-car/setup").text
    assert (
        'value="integration:emergency"' not in again and 'value="integration:brand-new"' in again
    )  # what the car has is not offered again


def test_what_is_switched_on_is_fetched_fresh_when_continue_is_pressed(client, official):
    _two_cars(client)
    official["seen"].clear()
    client.post("/v/second-car/setup", data={"on": ["fuel"], "pkg": ["integration:brand-new"]})
    assert any(u.endswith("integrations/brand-new/plugin.json") for u in official["seen"])  # the package itself came from the internet


def test_a_package_with_its_own_code_waits_for_its_approval_and_the_step_says_so(client, official, monkeypatch):
    from carassistant import addons

    monkeypatch.setattr(addons, "needs_package", lambda manifest: manifest["id"] == "brand-new")
    _two_cars(client)
    r = client.post("/v/second-car/setup", data={"on": ["fuel"], "pkg": ["integration:brand-new"]}, follow_redirects=False)
    assert r.status_code == 303 and "m=setup.extras_review" in r.headers["location"]
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_addons WHERE addon_id = 'brand-new'").fetchone()[0] == 0
    assert "wait for your approval" in client.get(r.headers["location"]).text


def test_an_electric_car_is_not_offered_the_additive(client, official):
    official["publish"](integrations=[_pkg("additive", "Additive", "For the tank."), _pkg("emergency", "Breakdown and accident", "x")])
    create_vehicle(client, "First Car")
    client.post("/vehicles", data={"fuel_type": "electric", "fuel2_type": "", "name": "Volt"})
    page = client.get("/v/volt/setup").text
    assert 'value="integration:emergency"' in page and 'value="integration:additive"' not in page
