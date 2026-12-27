"""The category of a trip is a list of the person's own (carassistant/tripnames.py, the window inside the field): it begins with private, business and commute
- their keys stay on the trips whatever they are called -, takes own ones, and every place that shows, takes or counts a category knows both."""

import io
import json
import re
import zipfile
from datetime import UTC, date, datetime, timedelta

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import backup, config, connectors, db, i18n, mcp, mcp_ops, tripimport, tripnames, trips, tripstats, vehiclebackup

TODAY = date.today().isoformat()
EN, DE = i18n.translator("en"), i18n.translator("de")


def _trip(conn, vid, **values):
    row = {"vehicle_id": vid, "date": TODAY, "category": "private", "source": "manual", "distance_km": 10, **values}
    return conn.execute(f"INSERT INTO trips({', '.join(row)}) VALUES({', '.join('?' for _ in row)})", list(row.values())).lastrowid


def _choice(conn, say=EN):
    return tripnames.items(conn, "category", say)


def _categories(conn):
    return [r[0] for r in conn.execute("SELECT category FROM trips ORDER BY id")]


def _language(conn, code):
    db.set_setting(conn, "language", code)


# ------------------------------------------------------------------ the list


def test_the_list_begins_with_the_three_in_the_language_and_writes_nothing(conn):
    assert _choice(conn) == [("private", "Private"), ("business", "Business"), ("commute", "Commute")]
    assert _choice(conn, DE) == [("private", "Privat"), ("business", "Geschäftlich"), ("commute", "Arbeitsweg")]
    assert tripnames.default_category(conn) == "private"
    assert conn.execute("SELECT COUNT(*) FROM trip_names").fetchone()[0] == 0


def test_an_own_category_is_added_once_and_stored_by_its_name(conn, vehicle):
    assert tripnames.add(conn, "category", "  Club   trip ", EN) == "Club trip"
    assert _choice(conn)[-1] == ("Club trip", "Club trip")
    for taken in ("club TRIP", "Private", "BUSINESS", "commute", "Geschäftlich", "Arbeitsweg", "Privé"):
        with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):  # a key, or what a built-in is called in a language of the app
            tripnames.add(conn, "category", taken, EN)
    with pytest.raises(tripnames.NameRefused, match=r"err\.required"):
        tripnames.add(conn, "category", "  ", EN)


def test_renaming_a_built_in_changes_only_its_name(conn, vehicle):
    _trip(conn, vehicle, category="private")
    assert tripnames.rename(conn, "category", "private", "Family", EN) == ("private", 0)
    assert _choice(conn)[0] == ("private", "Family") and _categories(conn) == ["private"]
    assert _choice(conn, DE)[0] == ("private", "Family")  # a name of one's own does not follow the language
    for taken in ("family", "private"):
        with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
            tripnames.add(conn, "category", taken, EN)
    with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
        tripnames.rename(conn, "category", "business", "Family", EN)
    with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
        tripnames.rename(conn, "category", "business", "Commute", EN)
    tripnames.add(conn, "category", "Club", EN)
    with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
        tripnames.rename(conn, "category", "business", "club", EN)
    assert tripnames.rename(conn, "category", "private", "Private", EN) == (
        "private",
        0,
    )  # its own word again: it follows the language again
    assert _choice(conn, DE)[0] == ("private", "Privat")


def test_renaming_an_own_category_renames_it_on_the_trips_of_all_cars(conn, vehicle):
    other = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Other', 'petrol')").lastrowid
    tripnames.add(conn, "category", "Club", EN)
    tripnames.add(conn, "category", "Holiday", EN)
    _trip(conn, vehicle, category="Club")
    _trip(conn, other, category="Club", purpose="Club")
    _trip(conn, vehicle, category="business")
    assert tripnames.rename(conn, "category", "Club", "Sports club", EN) == ("Sports club", 2)
    assert _categories(conn) == ["Sports club", "Sports club", "business"]
    assert conn.execute("SELECT purpose FROM trips WHERE purpose IS NOT NULL").fetchone()[0] == "Club"  # only the column of the list
    for taken in ("holiday", "Commute", "business"):
        with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
            tripnames.rename(conn, "category", "Sports club", taken, EN)
    with pytest.raises(tripnames.NameRefused, match=r"tn\.gone"):
        tripnames.rename(conn, "category", "Club", "x", EN)


def test_deleting_takes_off_the_choice_only_and_the_last_one_stays(conn, vehicle):
    tripnames.add(conn, "category", "Club", EN)
    _trip(conn, vehicle, category="Club")
    _trip(conn, vehicle, category="private")
    tripnames.rename(conn, "category", "private", "Family", EN)
    tripnames.remove(conn, "category", "private")
    tripnames.remove(conn, "category", "Club")
    assert [v for v, _n in _choice(conn)] == ["business", "commute"] and _categories(conn) == ["Club", "private"]
    assert tripnames.category_labels(conn, EN)["private"] == "Family"  # the drives still show the name it was given
    assert tripnames.default_category(conn) == "business"  # without private, a new drive gets the first one left
    with pytest.raises(tripnames.NameRefused, match=r"tn\.gone"):
        tripnames.rename(conn, "category", "private", "x", EN)
    assert tripnames.add(conn, "category", "family", EN) == "private"  # entering its name again brings it back, as it was called
    assert _choice(conn)[0] == ("private", "Family") and tripnames.default_category(conn) == "private"
    for value in ("private", "business"):
        tripnames.remove(conn, "category", value)
    with pytest.raises(tripnames.NameRefused, match=r"tn\.last"):
        tripnames.remove(conn, "category", "commute")
    assert _choice(conn) == [("commute", "Commute")]
    tripnames.add(conn, "category", "Club", EN)
    tripnames.remove(conn, "category", "commute")
    assert tripnames.default_category(conn) == "Club"


# ------------------------------------------------------------------ new drives


def _without_private(conn):
    tripnames.add(conn, "category", "Club", EN)
    tripnames.remove(conn, "category", "private")
    tripnames.remove(conn, "category", "business")


def _gpx() -> bytes:
    points = "".join(f'<trkpt lat="{52.5 + i * 0.01}" lon="13.4"><time>2026-01-05T10:0{i}:00Z</time></trkpt>' for i in range(3))
    return f'<gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>{points}</trkseg></trk></gpx>'.encode()


def test_every_new_drive_gets_the_default_of_the_list(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _without_private(conn)
        assert tripnames.default_category(conn) == "commute"
        start = datetime.now(UTC) - timedelta(hours=2)
        points = [{"ts": (start + timedelta(minutes=i)).isoformat(), "lat": 52.5 + i * 0.004, "lon": 13.4} for i in range(5)]
        connectors.ingest_track(conn, vid, {"points": points})
        trips.from_track(conn, vid)
        assert _categories(conn) == ["commute"]  # (the recorded one)
        trips.import_gpx(conn, vid, _gpx())
        mcp.t_add_entry(conn, {"vehicle": slug(vid), "kind": "trips", "values": {"date": TODAY}})
    assert client.post(f"/v/{vid}/trips", data={"date": TODAY}).status_code == 303
    assert client.post(f"/v/{vid}/trips-import", files={"gpx": ("a.gpx", _gpx(), "application/gpx+xml")}).status_code == 303
    with db.tx() as conn:
        assert _categories(conn) == ["commute"] * 5
    page = client.get(f"/v/{slug(vid)}/trips").text
    for select in re.findall(r'<select (?:id="tn-f-category" )?name="category"[^>]*>(.*?)</select>', page, re.S):
        assert re.findall(r'value="([^"]+)" selected', select) == ["commute"]


# ------------------------------------------------------------------ the forms


def _options(page: str) -> tuple[list[tuple[str, str]], str]:
    select = re.search(r'<select id="tn-f-category" name="category"[^>]*>(.*?)</select>', page, re.S).group(1)
    found = re.findall(r'<option value="([^"]*)"( selected)?>([^<]*)</option>', select)
    return [(value, label) for value, _s, label in found], next((value for value, picked, _l in found if picked), "")


def test_the_trip_form_offers_the_list_and_keeps_what_was_deleted(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "category", "Club", EN)
        club = _trip(conn, vid, category="Club")
        work = _trip(conn, vid, category="business")
        tripnames.rename(conn, "category", "business", "Office", EN)
        tripnames.remove(conn, "category", "business")
        tripnames.remove(conn, "category", "Club")
    page = client.get(f"/v/{slug(vid)}/trips/{work}").text
    assert _options(page) == ([("private", "Private"), ("commute", "Commute"), ("business", "Office")], "business")
    assert "<dd>Office</dd>" in page and 'name="was_category" value="business"' in page
    assert 'data-open="tn-category"' in page and 'id="tn-category"' in page
    page = client.get(f"/v/{slug(vid)}/trips/{club}").text
    assert _options(page) == ([("private", "Private"), ("commute", "Commute"), ("Club", "Club")], "Club")
    form = {"date": TODAY, "category": "Club", "was_category": "Club", "back": "trip", "purpose": "Errand"}
    assert client.post(f"/v/{vid}/trips/{club}", data=form).status_code == 303  # saved as it was: it keeps it
    assert client.post(f"/v/{vid}/trips/{club}", data={"date": TODAY, "category": "Club", "back": "trip"}).status_code == 303
    with db.tx() as conn:
        assert _categories(conn) == ["Club", "business"]
    assert client.post(f"/v/{vid}/trips/{club}", data={**form, "category": "nonsense"}).status_code == 400
    assert client.post(f"/v/{vid}/trips", data={"date": TODAY, "category": "Club"}).status_code == 400  # a new drive: off the list
    assert client.post(f"/v/{vid}/trips", data={"date": TODAY, "category": "Club", "was_category": "Club"}).status_code == 400
    assert client.post(f"/v/{vid}/trips", data={"date": TODAY, "category": "business"}).status_code == 303  # the three keys stay valid
    assert client.post(f"/v/{vid}/trips/{club}", data={**form, "category": "commute"}).status_code == 303
    assert _options(client.get(f"/v/{slug(vid)}/trips/{club}").text)[0] == [("private", "Private"), ("commute", "Commute")]


def test_a_page_drawn_before_a_rename_does_not_write_the_old_category_back(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "category", "Club", EN)
        trip = _trip(conn, vid, category="Club")
    r = client.post("/trip-names/category", data={"action": "rename", "old": "Club", "name": "Sports"})
    assert r.status_code == 200 and (r.json()["value"], r.json()["changed"]) == ("Sports", 1)
    old_page = {"date": TODAY, "category": "Club", "was_category": "Club", "purpose": "Errand", "back": "trip"}
    assert client.post(f"/v/{vid}/trips/{trip}", data=old_page).status_code == 303
    with db.tx() as conn:
        assert tuple(conn.execute("SELECT category, purpose FROM trips").fetchone()) == ("Sports", "Errand")


def test_the_window_answers_with_values_and_names(client):
    create_vehicle(client)
    r = client.post("/trip-names/category", data={"action": "add", "name": "Club"}).json()
    assert r["value"] == r["name"] == "Club" and r["names"] == ["Private", "Business", "Commute", "Club"] and r["default"] == "private"
    r = client.post("/trip-names/category", data={"action": "rename", "old": "private", "name": "Family"}).json()
    assert (r["value"], r["name"], r["items"][0], r["message"]) == ("private", "Family", ["private", "Family"], EN("tn.renamed_label"))
    r = client.post("/trip-names/category", data={"action": "delete", "name": "private"}).json()
    assert r["default"] == "business" and r["names"] == ["Business", "Commute", "Club"]
    for name in ("business", "commute"):
        assert client.post("/trip-names/category", data={"action": "delete", "name": name}).status_code == 200
    r = client.post("/trip-names/category", data={"action": "delete", "name": "Club"})
    assert r.status_code == 400 and r.json()["message"] == EN("tn.last")
    assert client.post("/trip-names/category", data={"action": "add", "name": "club"}).json()["message"] == EN("tn.taken")
    assert client.post("/trip-names/purpose", data={"action": "add", "name": "x"}).status_code == 404


def test_the_purpose_of_a_trip_is_a_free_text_field_again(client):
    vid = create_vehicle(client)
    assert client.post(f"/v/{vid}/trips", data={"date": TODAY, "purpose": "Visit of a customer"}).status_code == 303
    listing = client.get(f"/v/{slug(vid)}/trips").text
    assert '<input type="text" name="purpose" maxlength="200" value="">' in listing and "tn-purpose" not in listing
    page = client.get(f"/v/{slug(vid)}/trips/1").text
    assert '<input type="text" name="purpose" maxlength="200" value="Visit of a customer">' in page and "was_purpose" not in page


# ------------------------------------------------------------------ where it shows


def test_the_list_the_analysis_and_the_exports_use_the_names(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "category", "total", EN)  # a name that must not be mistaken for the sum of the PDF
        tripnames.add(conn, "category", "=Club", EN)
        for category, km in (("private", 40), ("=Club", 30), ("total", 20), ("business", 10)):
            _trip(conn, vid, category=category, distance_km=km)
        tripnames.rename(conn, "category", "private", "Family", EN)
        rows = conn.execute("SELECT * FROM trips").fetchall()
        assert trips.per_category(rows) == {"private": 40, "=Club": 30, "total": 20, "business": 10} and trips.totals(rows)["private"] == 40
        got = tripstats.analyse(conn, vid, "all", lambda km: km)["cats"]
        assert [(c["key"], c["km"]) for c in got] == [("private", 40), ("=Club", 30), ("total", 20), ("business", 10)]
    listing = client.get(f"/v/{slug(vid)}/trips").text
    assert "<dd>Family</dd>" in listing and "<dd>=Club</dd>" in listing and "category." not in listing
    analysis = client.get(f"/v/{slug(vid)}/trips?tab=analysis&ap=all").text
    legend = analysis[analysis.index('class="rp-legend"') :]
    legend = legend[: legend.index("</div>")]
    assert all(name in legend for name in ("Family", "=Club", "total", "Business"))
    assert re.findall(r'<i class="(b\d)">', legend) == ["b1", "b3", "b4", "b2"]
    text = client.get(f"/v/{vid}/trips-export.csv?range=all").content.decode("utf-8-sig")
    assert sorted(line.split(";")[8] for line in text.splitlines()[1:]) == ["'=Club", "Business", "Family", "total"]
    assert client.get(f"/v/{vid}/trips-export.pdf?range=all").content.startswith(b"%PDF")


def test_an_import_knows_an_own_category_by_its_exact_name(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "category", "Work abroad", EN)
        tripnames.rename(conn, "category", "commute", "To the office", EN)
        known = tripnames.for_import(conn)
    words = ("work ABROAD", "Work", "Work abroad trip", "To the office", "Arbeitsweg", "")
    assert [tripimport.category_of(w, known) for w in words] == ["Work abroad", "business", "business", "commute", "commute", "private"]
    with db.tx() as conn:
        tripnames.remove(conn, "category", "private")
    csv = "Date;Distance;Category\n2026-01-05;5;Work abroad\n2026-01-06;6;something\n"
    r = client.post(f"/v/{vid}/trips-csv", files={"file": ("t.csv", csv.encode(), "text/csv")})
    address = r.headers["location"].replace("http://testserver", "")
    assert client.post(address, data={"col_date": "0", "col_distance_km": "1", "col_category": "2", "dist": "km"}).status_code == 303
    check = client.get(f"{address}/check").text
    assert "Work abroad" in check and "Business" in check
    assert client.post(f"{address}/run").status_code == 303
    with db.tx() as conn:
        assert _categories(conn) == ["Work abroad", "business"]


def test_mcp_takes_and_names_the_categories(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "category", "Club", EN)
        tripnames.rename(conn, "category", "private", "Family", EN)

        def add(category):
            values = {"date": TODAY, "category": category}
            return mcp.t_add_entry(conn, {"vehicle": slug(vid), "kind": "trips", "values": values})["id"]

        ids = [add("club"), add("Family"), add("business")]
        assert _categories(conn) == ["Club", "private", "business"]
        with pytest.raises(mcp.ToolError, match=r"err\.choice"):
            add("nonsense")
        tripnames.remove(conn, "category", "Club")
        mcp.t_update_entry(conn, {"vehicle": slug(vid), "kind": "trips", "id": ids[0], "values": {"purpose": "Errand"}})
        got = mcp_ops.t_list_trips(conn, {"vehicle": slug(vid)})
        assert sorted(t["category"] for t in got["rows"]) == ["Club", "business", "private"]
        assert got["categories"] == [
            {"key": "private", "name": "Family"},
            {"key": "business", "name": "Business"},
            {"key": "commute", "name": "Commute"},
        ]


# ------------------------------------------------------------------ backups


def _filled(client):
    vid = create_vehicle(client, name="Backup Car")
    with db.tx() as conn:
        tripnames.add(conn, "category", "Club", EN)
        tripnames.add(conn, "category", "Unused", EN)  # on the list, on no trip
        tripnames.add(conn, "category", "Gone", EN)
        _trip(conn, vid, category="Club")
        _trip(conn, vid, category="Gone")
        _trip(conn, vid, category="private")
        tripnames.remove(conn, "category", "Gone")
        tripnames.rename(conn, "category", "private", "Family", EN)
        tripnames.remove(conn, "category", "commute")
    return vid


SAVED_CHOICE = [("private", "Family"), ("business", "Business"), ("Club", "Club"), ("Unused", "Unused")]


def _new_system(monkeypatch, tmp_path):
    folder = tmp_path / "new-system"
    folder.mkdir()
    monkeypatch.setenv("CARASSISTANT_DATA", str(folder))
    config.forget_settings()
    config.forget_external()
    db.migrate()


def _saved(data: bytes) -> dict:
    return json.loads(zipfile.ZipFile(io.BytesIO(data)).read("vehicle.json"))


def test_a_vehicle_backup_brings_the_categories_to_another_installation(client, monkeypatch, tmp_path):
    vid = _filled(client)
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert _saved(data)["trip_names"] == {
        "category": ["Club", "Unused"],
        "driver": [],
        "builtin": {"private": {"name": "Family", "off": False}, "commute": {"name": "", "off": True}},
    }
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, data)
        assert _choice(conn) == SAVED_CHOICE  # what was deleted does not come back into the choice ...
        rows = conn.execute("SELECT category FROM trips WHERE vehicle_id = ? ORDER BY id", (new,)).fetchall()
        assert [r[0] for r in rows] == ["Club", "Gone", "private"]  # ... and the drives keep it


def test_a_restore_leaves_what_this_installation_changed_itself(client, monkeypatch, tmp_path):
    vid = _filled(client)
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        tripnames.rename(conn, "category", "private", "Home", EN)
        tripnames.add(conn, "category", "CLUB", EN)
        tripnames.add(conn, "category", "Family", EN)  # here that is a category of its own
        vehiclebackup.restore(conn, data)
        assert _choice(conn) == [
            ("private", "Home"),
            ("business", "Business"),
            ("commute", "Commute"),
            ("CLUB", "CLUB"),
            ("Family", "Family"),
            ("Unused", "Unused"),
        ]


def test_a_file_without_a_list_and_one_with_an_unknown_kind(client):
    vid = create_vehicle(client, name="Hand Made")
    with db.tx() as conn:
        _trip(conn, vid, category="Club")
        _trip(conn, vid, category="business")
        vehiclebackup._names_restore(conn, vid, {"purpose": ["x"], "something": 5})  # an unknown kind is left out
        assert _choice(conn)[-1] == ("Club", "Club") and len(_choice(conn)) == 4  # no list: the names on its drives
        assert conn.execute("SELECT COUNT(*) FROM trip_names").fetchone()[0] == 1
        for broken in (None, [], {"builtin": []}, {"builtin": {"private": "x", "nonsense": {"off": True}}, "category": [1, None]}):
            vehiclebackup._names_restore(conn, vid, broken)


def test_a_backup_carries_nothing_of_a_list_nobody_touched(client):
    vid = create_vehicle(client, name="Fresh Car")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert _saved(data)["trip_names"] == {"category": [], "driver": [], "builtin": {}}


def test_the_system_backup_brings_the_categories(client):
    _filled(client)
    data = backup.create()
    with db.tx() as conn:
        conn.execute("DELETE FROM trip_names")
        conn.execute("UPDATE trips SET category = 'private'")
    backup.restore(data)
    with db.tx() as conn:
        assert _choice(conn) == SAVED_CHOICE and _categories(conn) == ["Club", "Gone", "private"]


# ------------------------------------------------------------------ one car's file and the rest of the installation


def test_one_cars_file_never_renames_or_deletes_a_built_in_for_the_other_cars(client, monkeypatch, tmp_path):
    vid = _filled(client)  # private is "Family", commute is off
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:  # drives of another car, no list entry at all
        other = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Mine', 'petrol')").lastrowid
        _trip(conn, other, category="private")
        _trip(conn, other, category="commute")
        new = vehiclebackup.restore(conn, data)
        assert [v for v, _n in _choice(conn)] == ["private", "business", "commute", "Club", "Unused"]
        assert tripnames.category_labels(conn, EN)["private"] == "Private"
        vehiclebackup.replace(conn, data, new)  # nor does putting it into a car that is there
        assert _choice(conn)[0] == ("private", "Private") and _choice(conn)[2] == ("commute", "Commute")


def test_a_replace_does_not_undo_a_built_in_that_was_added_again(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _trip(conn, vid, category="private")
        tripnames.remove(conn, "category", "commute")
        data = vehiclebackup.export(conn, vid)
        tripnames.add(conn, "category", "Commute", EN)  # no row is left of the deletion
        vehiclebackup.replace(conn, data, vid)  # (the car's own drives are wiped before the file is read)
        assert [v for v, _n in _choice(conn)] == ["private", "business", "commute"]


def test_an_own_category_called_like_a_renamed_built_in_comes_along(client, monkeypatch, tmp_path):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.rename(conn, "category", "private", "Familie", DE)
        assert tripnames.add(conn, "category", "Privat", DE) == "Privat"
        _trip(conn, vid, category="Privat")
        _trip(conn, vid, category="private")
        data = vehiclebackup.export(conn, vid)
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        _language(conn, "de")
        vehiclebackup.restore(conn, data)
        assert _choice(conn, DE) == [("private", "Familie"), ("business", "Geschäftlich"), ("commute", "Arbeitsweg"), ("Privat", "Privat")]


def test_a_file_that_takes_off_all_three(client):
    vid = create_vehicle(client)
    off = {"builtin": {key: {"name": "", "off": True} for key in tripnames.BUILTIN}}
    with db.tx() as conn:
        vehiclebackup._names_restore(conn, vid, {**off, "category": ["Club"]}, fresh=True)
        assert _choice(conn) == [("Club", "Club")]
        conn.execute("DELETE FROM trip_names")
        vehiclebackup._names_restore(conn, vid, {**off, "category": []}, fresh=True)
        assert _choice(conn) == [("private", "Private")]  # never nothing to choose


# ------------------------------------------------------------------ the app's own CSV file


def test_the_own_export_is_read_back_also_for_names_like_a_formula(client):
    vid = create_vehicle(client)
    names = ["=Club", "+Kunde", "-x", "@home"]
    long = "D" * 190
    with db.tx() as conn:
        for name in names:
            tripnames.add(conn, "category", name, EN)
        for i, name in enumerate(names):
            _trip(conn, vid, category=name, driver=name, date=f"2026-01-0{i + 1}")
        _trip(conn, vid, category="business", driver=long, date="2026-01-09")
    data = client.get(f"/v/{vid}/trips-export.csv?range=all").content
    with db.tx() as conn:
        conn.execute("DELETE FROM trips")
    address = client.post(f"/v/{vid}/trips-csv", files={"file": ("t.csv", data, "text/csv")}).headers["location"]
    address = address.replace("http://testserver", "")
    table = data.decode("utf-8-sig").splitlines()[0].split(";")
    columns = {"date": 0, "distance_km": table.index("Distance"), "category": table.index("Category"), "driver": table.index("Driver")}
    form = {**{f"col_{target}": str(i) for target, i in columns.items()}, "dist": "km"}
    assert client.post(address, data=form).status_code == 303
    assert client.post(f"{address}/run").status_code == 303
    with db.tx() as conn:
        got = [tuple(r) for r in conn.execute("SELECT category, driver FROM trips ORDER BY date")]
    assert got == [*((name, name) for name in names), ("business", long)]


# ------------------------------------------------------------------ names that drives still carry


def test_no_rename_onto_the_name_drives_still_carry(conn, vehicle):
    for name in ("Holiday", "Work trip", "Society"):
        tripnames.add(conn, "category", name, EN)
    _trip(conn, vehicle, category="Holiday")
    _trip(conn, vehicle, category="Society")
    _trip(conn, vehicle, category="Work trip")
    tripnames.remove(conn, "category", "Holiday")
    tripnames.remove(conn, "category", "Society")
    for old, new in (("Work trip", "holiday"), ("private", "Society")):
        with pytest.raises(tripnames.NameRefused, match=r"tn\.carried"):
            tripnames.rename(conn, "category", old, new, EN)
    assert _categories(conn) == ["Holiday", "Society", "Work trip"]
    assert tripnames.rename(conn, "category", "Work trip", "WORK TRIP", EN) == ("WORK TRIP", 1)  # its own drives do not stand in the way
    assert tripnames.add(conn, "category", "Holiday", EN) == "Holiday"  # adding it again is how it comes back


def test_mcp_takes_the_names_it_hands_out(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        for say, names in ((EN, ("Private", "Business", "Commute")), (DE, ("Privat", "Geschäftlich", "Arbeitsweg"))):
            assert [tripnames.category_value(conn, n) for n in names] == list(tripnames.BUILTIN)
            assert [name for _key, name in _choice(conn, say)] == list(names)
        listed = mcp_ops.t_list_trips(conn, {"vehicle": slug(vid)})["categories"]
        for entry in listed:
            mcp.t_add_entry(conn, {"vehicle": slug(vid), "kind": "trips", "values": {"date": TODAY, "category": entry["name"]}})
        assert _categories(conn) == list(tripnames.BUILTIN)


def test_the_sum_of_the_pdf_counts_a_name_once_whatever_its_case(conn, vehicle):
    _trip(conn, vehicle, category="club", distance_km=10)
    _trip(conn, vehicle, category="Club", distance_km=5)
    rows = conn.execute("SELECT * FROM trips ORDER BY id").fetchall()
    assert trips.per_category(rows) == {"club": 15}
    assert [c["km"] for c in tripstats.analyse(conn, vehicle, "all", lambda km: km)["cats"]] == [15]


def test_the_pdf_tells_long_categories_apart(conn, vehicle, monkeypatch):
    from fpdf import FPDF

    written = []
    cell = FPDF.cell

    def note(self, w=None, h=None, text="", *args, **kwargs):
        written.append((w, text))
        return cell(self, w, h, text, *args, **kwargs)

    monkeypatch.setattr(FPDF, "cell", note)
    car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    labels = {k: k for k in ("title", "period", "total", "date", "start", "end", "from", "to", "start_km", "end_km", "distance")}
    labels |= {"category": "category", "purpose": "purpose", "driver": "driver"}

    def sheet(*categories, driver=None):
        written.clear()
        conn.execute("DELETE FROM trips")
        for category in categories:
            _trip(conn, vehicle, category=category, driver=driver)
        rows = conn.execute("SELECT * FROM trips ORDER BY id").fetchall()
        trips.pdf_bytes(car, rows, TODAY, TODAY, labels)
        columns = 11 if driver else 10
        return [w for w, _t in written[2 : 2 + columns]], [t for _w, t in written]

    plain, _texts = sheet("Club")
    assert plain == [22, 14, 17, 52, 52, 20, 20, 18, 24, 38]  # short names: the sheet as it always was
    for driver in (None, "Anna"):
        widths, texts = sheet("Client visit north A", "Client visit north B", driver=driver)
        assert sum(widths) == sum(plain) and {"Client visit north A", "Client visit north B"} <= set(texts)
