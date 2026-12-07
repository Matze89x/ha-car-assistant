"""A package that a source offers for the first time is shown at the foot of the side bar (``sources.new_offers``, ``appupdate.pending``) - once, and
only when this Car Assistant can run it (``min_app``): the start of the app takes the starting point (a page that is drawn never writes it), opening the Add tab clears it."""

import json
import time

import pytest

from carassistant import appupdate, config, db, sources


def _entry(pkg_id, name, min_app=""):
    return {"id": pkg_id, "name": name, "description": "A package", "version": "1.0", **({"min_app": min_app} if min_app else {})}


def _files(*packages):
    files = {
        "integrations/index.json": json.dumps({"packages": []}),
        "plugins/index.json": json.dumps({"packages": [_entry(*p) for p in packages]}),
    }
    for pkg in packages:
        files[f"plugins/{pkg[0]}/plugin.json"] = json.dumps({**_entry(*pkg), "kind": "plugin"})
    return files


@pytest.fixture()
def source(monkeypatch):
    state = {"files": _files(("demo-one", "Demo One"))}

    def fake_http(url, headers, check_host, limit=0):
        for path, text in state["files"].items():
            if url.endswith("/" + path):
                return text.encode()
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    return state


def _setup(client, source):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Offer Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
    client.post(f"/sources/{sid}/refresh", data={"kind": "plugin"})
    return row["id"], row["slug"], sid


def _new(conn):
    return [p["name"] for p in sources.new_offers(conn)]


def _more(source, sid, client, *packages):
    source["files"] = _files(("demo-one", "Demo One"), *packages)
    client.post(f"/sources/{sid}/refresh", data={"kind": "plugin"})
    appupdate.forget()


def test_a_new_installation_stays_calm_and_the_start_of_the_app_takes_the_starting_point(client, source):
    appupdate.forget()
    with db.tx() as conn:
        assert sources.new_offers(conn) == []  # what the lists offer from the start is not news
    page = client.get("/about").text
    assert "sb-upd" not in page
    _vid, _slug, _sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        assert _new(conn) == []  # (no starting point yet: nothing is news)
        sources.take_starting_point(conn)
        assert _new(conn) == []


def test_the_start_takes_the_starting_point_once_and_what_was_not_seen_stays_news(client, source):
    _vid, _slug, sid = _setup(client, source)
    with db.tx() as conn:
        assert db.get_setting(conn, sources.SEEN, "") == ""
        sources.take_starting_point(conn)
        first = db.get_setting(conn, sources.SEEN, "")
    assert "plugin/demo-one" in first
    _more(source, sid, client, ("demo-two", "Demo Two"))
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the next start: it is taken once, what has not been looked at stays news
        assert db.get_setting(conn, sources.SEEN, "") == first
        assert _new(conn) == ["Demo Two"]


def test_the_foot_of_the_side_bar_never_writes_while_a_page_is_drawn(client, source):
    """A page that has already written holds the write lock of the database while it is drawn; the foot of the side bar (every page asks for it) used to write
    the starting point on the very first look - and waited for that lock for 30 seconds, then the page said *Internal Server Error* (the Home of a car, the
    first page after an update)."""
    _vid, _slug, _sid = _setup(client, source)  # (the app was not started: no starting point is taken)
    appupdate.forget()
    holder = db.connect()
    holder.execute("BEGIN IMMEDIATE")  # another writer: the page that is drawn
    try:
        began = time.monotonic()
        with db.tx() as conn:
            assert sources.new_offers(conn) == []
        assert appupdate.pending()["new"] == 0
        assert time.monotonic() - began < 5
    finally:
        holder.rollback()
        holder.close()
    with db.tx() as conn:
        assert db.get_setting(conn, sources.SEEN, "") == ""  # nothing was written


def test_a_package_that_appears_later_is_shown_until_the_add_tab_is_opened(client, source):
    _vid, slug, sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
        assert _new(conn) == []  # the starting point
    _more(source, sid, client, ("demo-two", "Demo Two"))
    with db.tx() as conn:
        assert _new(conn) == ["Demo Two"]
    page = client.get("/about").text
    assert 'class="sb-upd"' in page and f'href="/v/{slug}/plugins/add" title="Demo Two"' in page and "1 package(s)" in page
    client.get(f"/v/{slug}/plugins/add")  # looked at
    assert f'href="/v/{slug}/plugins/add" title=' not in client.get("/about").text
    with db.tx() as conn:
        assert _new(conn) == []
    _more(source, sid, client, ("demo-two", "Demo Two"), ("demo-three", "Demo Three"))
    with db.tx() as conn:
        assert _new(conn) == ["Demo Three"]  # only what was not there before


def test_the_add_tab_of_the_other_kind_leaves_it_alone(client, source):
    _vid, slug, sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
    _more(source, sid, client, ("demo-two", "Demo Two"))
    client.get(f"/v/{slug}/integrations/add")
    with db.tx() as conn:
        assert _new(conn) == ["Demo Two"]  # it is a plugin: the Add tab of the integrations does not show it


def test_an_installed_package_is_not_news(client, source):
    vid, _slug, sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
    _more(source, sid, client, ("demo-two", "Demo Two"))
    client.post(f"/v/{vid}/packages/{sid}/plugin/demo-two/install")
    with db.tx() as conn:
        assert _new(conn) == []


def test_a_package_for_a_newer_app_is_not_shown_until_the_app_is_new_enough(client, source, monkeypatch):
    _vid, slug, sid = _setup(client, source)
    monkeypatch.setattr(config, "app_version", lambda: "0.7.21")
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
    _more(source, sid, client, ("demo-two", "Demo Two", "0.7.22"))
    with db.tx() as conn:
        assert _new(conn) == []
    assert 'class="sb-upd"' not in client.get("/about").text
    client.get(f"/v/{slug}/plugins/add")  # the tab shows it dimmed: still no news, it cannot be installed
    monkeypatch.setattr(config, "app_version", lambda: "0.7.22")  # the release came
    appupdate.forget()
    with db.tx() as conn:
        assert _new(conn) == ["Demo Two"]


def test_the_demo_plugin_is_never_an_offer(client, source):
    _vid, _slug, sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
    _more(source, sid, client, (sources.DEMO_PLUGIN, "Demo Connector"))
    with db.tx() as conn:
        assert _new(conn) == []


def test_the_dot_at_the_foot_turns_amber_for_a_new_package_too(client, source):
    _vid, _slug, sid = _setup(client, source)
    appupdate.forget()
    with db.tx() as conn:
        sources.take_starting_point(conn)  # the app starts
    assert 'class="dot "' in client.get("/about").text.replace("dot  ", "dot ")
    _more(source, sid, client, ("demo-two", "Demo Two"))
    page = client.get("/about").text
    assert 'class="dot warn"' in page and "New packages are available: New: 1 package(s)" in page
