"""The pencil of a trip: its page holds the whole form; what cannot be right is refused, the list follows date and time."""

from datetime import date, datetime, time, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import db, entities, tripimport, trips


def _trip(conn, vid, day, start, end, **more):
    cols = {"vehicle_id": vid, "date": day, "start_time": start, "end_time": end, "category": "private", "source": "manual", **more}
    marks = ", ".join("?" * len(cols))
    return conn.execute(f"INSERT INTO trips({', '.join(cols)}) VALUES({marks})", list(cols.values())).lastrowid


def _row(tid):
    with db.tx() as conn:
        return dict(conn.execute("SELECT * FROM trips WHERE id = ?", (tid,)).fetchone())


def test_the_pencil_changes_date_and_times_and_nothing_else(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30", start_km=100, end_km=120, distance_km=20.0, start_place="A", end_place="B")
    page = client.get(f"/v/{slug(vid)}/trips/{tid}").text
    assert 'id="trip-when"' in page and f'action="/v/when-car/trips/{tid}"' in page
    res = client.post(
        f"/v/{vid}/trips/{tid}",
        data={
            "back": "trip",
            "date": "2026-11-19",
            "start_time": "08:05",
            "end_time": "08:40",
            "start_km": "100",
            "end_km": "120",
            "start_place": "A",
            "end_place": "B",
        },
        follow_redirects=False,
    )
    assert res.status_code == 303
    got = _row(tid)
    assert (got["date"], got["start_time"], got["end_time"], got["start_manual"], got["end_manual"]) == (
        "2026-11-19",
        "08:05",
        "08:40",
        1,
        1,
    )
    assert (got["distance_km"], got["start_km"], got["end_km"], got["start_place"], got["category"]) == (20.0, 100, 120, "A", "private")


def test_a_wrong_time_or_a_day_to_come_changes_nothing(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30")
    before = _row(tid)
    for data in ({"date": "2999-01-01", "start_time": "08:00"}, {"date": "2026-11-20", "start_time": "99:00"}, {"date": ""}):
        assert client.post(f"/v/{vid}/trips/{tid}", data={**data, "back": "trip"}, follow_redirects=False).status_code == 400
        assert _row(tid) == before


def test_the_list_follows_the_date_and_the_start_time(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        early = _trip(conn, vid, "2026-11-20", "07:00", "07:10", start_place="Early")
        _trip(conn, vid, "2026-11-20", "12:00", "12:10", start_place="Noon")

    def order():
        page = client.get(f"/v/{slug(vid)}/trips").text
        return sorted(("Early", "Noon"), key=page.index)

    assert order() == ["Noon", "Early"]
    client.post(
        f"/v/{vid}/trips/{early}",
        data={"back": "trip", "date": "2026-11-20", "start_time": "18:00", "end_time": "18:10", "start_place": "Early"},
    )
    assert order() == ["Early", "Noon"]


def test_a_drive_over_midnight_ends_on_the_next_day_and_a_longer_one_has_its_own_end_date(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "23:50", "00:20")
    page = client.get(f"/v/{slug(vid)}/trips/{tid}").text
    assert 'name="end_date" value="2026-11-21"' in page  # said by the times
    base = {"date": "2026-11-20", "start_time": "23:50", "end_time": "00:20"}
    client.post(f"/v/{vid}/trips/{tid}", data={**{**base, "end_date": "2026-11-21"}, "back": "trip"})
    assert _row(tid)["end_date"] is None  # what the times say anyway is not kept
    client.post(f"/v/{vid}/trips/{tid}", data={**{**base, "end_date": "2026-11-23"}, "back": "trip"})
    got = _row(tid)
    assert (got["end_date"], got["end_manual"]) == ("2026-11-23", 1)
    assert trips.minutes_between("23:50", "00:20", "2026-11-20", "2026-11-23") == 2 * 24 * 60 + 30
    for page in (f"/v/{slug(vid)}/trips", f"/v/{slug(vid)}/trips/{tid}"):
        got = client.get(page).text
        assert 'class="trip-over"' in got and "+3" in got, page
    for wrong in ({**base, "end_date": "2026-11-19"}, {**base, "end_date": "2027-06-01"}, {**base, "end_date": "2026-11-20"}):
        client.post(f"/v/{vid}/trips/{tid}", data={**wrong, "back": "trip"})
        assert _row(tid)["end_date"] == "2026-11-23", wrong


def test_the_trip_page_names_the_source_in_words(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30", source="track")
    page = client.get(f"/v/{slug(vid)}/trips/{tid}").text
    assert "<dd>track</dd>" not in page


def test_the_one_pencil_of_a_trip_leads_to_its_page_with_times_above_places(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30", source="track", start_place="A", end_place="B")
        conn.executemany(
            "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
            [(tid, i, 50.0 + i / 100, 10.0, "2026-11-20T09:00:00+00:00") for i in range(3)],
        )
    page = client.get(f"/v/{slug(vid)}/trips").text
    assert page.count('class="trip-pen"') == 1 and f"/trips/{tid}#trip-when" in page and f"/trips/{tid}#trip-names" in page
    one = client.get(f"/v/{slug(vid)}/trips/{tid}").text
    assert one.index('id="trip-when"') < one.index('id="trip-names"')  # the times are above the place names


def test_neither_start_nor_end_can_lie_in_the_future(client, monkeypatch):
    today, yesterday = date.today().isoformat(), (date.today() - timedelta(days=1)).isoformat()

    class Noon(datetime):  # (the test says what time it is: it must not depend on when it runs)
        @classmethod
        def now(cls, tz=None):
            return datetime.combine(date.today(), time(12, 0))

    monkeypatch.setattr(entities, "datetime", Noon)
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30")
    before = _row(tid)
    for start, end in (("12:30", "12:40"), ("11:00", "12:30"), ("12:30", None)):
        data = {"date": today, "start_time": start, "end_time": end or ""}
        client.post(f"/v/{vid}/trips/{tid}", data={**data, "back": "trip"})
        assert _row(tid) == before, data
        client.post(f"/v/{vid}/trips", data={**data, "category": "private", "start_place": "A", "end_place": "B"})
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1
    for day, start, end in ((today, "11:00", "11:30"), (today, "11:50", "12:04"), (yesterday, "23:50", "00:20")):  # (5 minutes of grace)
        client.post(f"/v/{vid}/trips/{tid}", data={"back": "trip", "date": day, "start_time": start, "end_time": end})
        assert (_row(tid)["date"], _row(tid)["start_time"], _row(tid)["end_time"]) == (day, start, end)
    assert f'max="{today}"' in client.get(f"/v/{slug(vid)}/trips/{tid}").text


def test_a_trip_that_cannot_be_saved_shows_its_form_with_what_was_typed(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "10:30")
    wrong = {"date": "2026-11-20", "start_time": "10:00", "end_time": "10:30", "start_km": "500", "end_km": "400", "purpose": "Typed"}
    for data in (wrong, {**wrong, "back": "trip"}):  # (a list page of before has no "back": it must not end on a page without the form)
        got = client.post(f"/v/{vid}/trips/{tid}", data=data)
        assert got.status_code == 400 and 'class="notice err"' in got.text, data
        assert 'id="trip-when"' in got.text and 'name="end_km" value="400"' in got.text and 'value="Typed"' in got.text, data
        assert _row(tid)["start_km"] is None


def test_the_form_knows_the_other_trips_of_the_days_around(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        one = _trip(conn, vid, "2026-11-20", "23:50", "00:20")
        two = _trip(conn, vid, "2026-11-22", "08:00", "08:30")
        _trip(conn, vid, "2026-08-01", "08:00", "08:30")  # (far off)
        assert entities.trip_windows(conn, vid, two, "2026-11-22") == [["2026-11-20T23:50", "2026-11-21T00:20"]]
    page = client.get(f"/v/{slug(vid)}/trips/{one}").text
    assert "data-trip-check" in page and "2026-11-22T08:00" in page and "data-trip-note" in page


def test_an_end_date_stays_without_an_end_time_and_goes_through_the_csv_file(client):
    vid = create_vehicle(client, "When Car")
    with db.tx() as conn:
        tid = _trip(conn, vid, "2026-11-20", "10:00", "11:00", distance_km=30.0, start_place="Far", end_place="Away", end_date="2026-11-22")
    text = client.get(f"/v/{vid}/trips-export.csv?start=2026-01-01&end=2026-12-31").content.decode("utf-8-sig")
    head, row = text.splitlines()[:2]
    assert head.endswith(";End date") and row.endswith(";2026-11-22"), text
    other = create_vehicle(client, "Other Car")
    table = tripimport.read(text.encode())
    result = tripimport.convert(table, tripimport.guess(table.columns, table.rows), {})
    assert [r["end_date"] for r in result.rows] == ["2026-11-22"] and not result.problem_count, result.problems
    with db.tx() as conn:
        tripimport.insert(conn, other, result.rows)
        assert conn.execute("SELECT end_date FROM trips WHERE vehicle_id = ?", (other,)).fetchone()["end_date"] == "2026-11-22"
    client.post(f"/v/{vid}/trips/{tid}", data={"back": "trip", "date": "2026-11-20", "end_date": "2026-11-23", "distance_km": "30"})
    assert _row(tid)["end_date"] == "2026-11-23"


def test_an_end_date_the_times_contradict_is_not_imported(client):
    table = tripimport.read(
        b"Date;End date;Start time;End time;Distance\n2026-11-20;2026-11-20;22:00;01:00;30\n2026-11-20;2026-11-21;22:00;01:00;31\n"
    )
    result = tripimport.convert(table, tripimport.guess(table.columns, table.rows), {})
    assert [r["end_date"] for r in result.rows] == [None, None] and not result.problem_count, (result.rows, result.problems)
