"""The history of the messages of the car (messages.py): since when a message is there, how often it came back, at which reading, and what a plugin says besides
the text.

A plugin reports ``code -> text`` and takes a code back when the car does. What the fault memory of a diagnostic tool keeps, the app writes down itself: a new
message starts its history, a message that goes stays as a *stored* one, one that comes back counts another time. The words are those of such a tool: permanent,
sporadic, pending, stored. A plugin that knows more says it in the object form of ``warnings`` and what it says wins."""

import json
import re
from datetime import UTC, datetime, timedelta

import pytest
from tests.test_web import slug

from carassistant import connectors, db, i18n, messages, regional, status, summary

T = i18n.translator("en")
FIRST, SECOND, THIRD = ("2026-01-10T08:00:00+00:00", "2026-01-11T09:30:00+00:00", "2026-01-12T07:15:00+00:00")


def _row(conn, vid, code):
    return conn.execute("SELECT * FROM vehicle_messages WHERE vehicle_id = ? AND code = ?", (vid, code)).fetchone()


def test_a_new_message_starts_its_history_and_the_same_report_again_only_moves_the_time(conn, vehicle):
    summary.record_odometer(conn, vehicle, 41200, "test")
    messages.sync(conn, vehicle, {"P0420": "Catalyst efficiency below threshold"}, at=FIRST)
    row = _row(conn, vehicle, "P0420")
    assert (row["first_seen"], row["since"], row["last_seen"], row["cleared_at"], row["occurrences"], row["odometer_km"]) == (
        FIRST,
        FIRST,
        FIRST,
        None,
        1,
        41200,
    )
    messages.sync(conn, vehicle, {"P0420": "Catalyst efficiency below threshold (bank 1)"}, at=SECOND)
    row = _row(conn, vehicle, "P0420")
    assert (row["since"], row["last_seen"], row["occurrences"], row["cleared_at"]) == (FIRST, SECOND, 1, None)  # still the same occurrence
    assert row["text"].endswith("(bank 1)")  # the newest wording


def test_a_message_that_goes_stays_as_a_stored_one_and_one_that_comes_back_counts_another_time(conn, vehicle):
    summary.record_odometer(conn, vehicle, 41200, "test")
    messages.sync(conn, vehicle, {"P0420": "Catalyst efficiency below threshold", "washer_fluid": "Washer fluid low"}, at=FIRST)
    messages.sync(conn, vehicle, {"washer_fluid": "Washer fluid low"}, at=SECOND)  # the car took P0420 back
    gone = _row(conn, vehicle, "P0420")
    assert (gone["cleared_at"], gone["occurrences"]) == (SECOND, 1) and _row(conn, vehicle, "washer_fluid")["cleared_at"] is None
    summary.record_odometer(conn, vehicle, 41390, "test")
    messages.sync(conn, vehicle, {"P0420": "Catalyst efficiency below threshold", "washer_fluid": "Washer fluid low"}, at=THIRD)
    back = _row(conn, vehicle, "P0420")
    # another occurrence: it began again (since), the very first time stays, the reading is the one of the NEW occurrence
    assert (back["first_seen"], back["since"], back["cleared_at"], back["occurrences"], back["odometer_km"]) == (
        FIRST,
        THIRD,
        None,
        2,
        41390,
    )


def test_a_time_never_goes_backwards(conn, vehicle):
    messages.sync(conn, vehicle, {"P0420": "x"}, at=SECOND)
    messages.sync(conn, vehicle, {"P0420": "x"}, at=FIRST)  # a slow plugin reports an older moment
    assert _row(conn, vehicle, "P0420")["last_seen"] == SECOND
    messages.sync(conn, vehicle, {}, at=FIRST)
    assert _row(conn, vehicle, "P0420")["cleared_at"] == SECOND  # it did not go before it was last seen


def test_the_history_keeps_only_the_newest_thirty_gone_messages_and_never_drops_one_that_is_there(conn, vehicle):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    for i in range(35):  # every report names ONE code: the one before it is gone
        messages.sync(conn, vehicle, {f"c{i:02d}": "x"}, at=(start + timedelta(hours=i)).isoformat(timespec="seconds"))
    codes = [r["code"] for r in conn.execute("SELECT code FROM vehicle_messages WHERE vehicle_id = ? ORDER BY code", (vehicle,))]
    assert len(codes) == messages.KEEP_STORED + 1
    assert codes[0] == "c04" and codes[-1] == "c34"  # c00 - c03 (the oldest gone) are dropped, c34 is the one that is there
    assert _row(conn, vehicle, "c34")["cleared_at"] is None


@pytest.mark.parametrize(
    ("active", "occurrences", "detail", "expected"),
    [
        (True, 1, {}, "static"),  # there now and never gone: permanent
        (False, 1, {}, "stored"),  # gone again
        (True, 2, {}, "sporadic"),  # it came back: it comes and goes
        (False, 3, {}, "sporadic"),
        (True, 1, {"status": "pending"}, "pending"),
        (True, 9, {"status": "permanent"}, "static"),  # the plugin knows better than the count
        (False, 1, {"status": "intermittent"}, "sporadic"),
        (True, 1, {"status": "history"}, "stored"),
        (True, 1, {"status": "nonsense"}, "static"),  # (the interface refuses it before; here it is only ignored)
    ],
)
def test_the_status_is_what_the_plugin_says_else_what_the_history_says(active, occurrences, detail, expected):
    assert messages.status_of(active, occurrences, detail) == expected


def _live(warnings: dict, at: str = FIRST) -> status.Live:
    return {"warnings": (json.dumps(warnings), datetime.fromisoformat(at))}


def test_a_page_gets_each_message_with_its_status_and_facts_and_the_stored_ones_after_them(conn, vehicle):
    summary.record_odometer(conn, vehicle, 41200, "test")
    live = _live({"P0420": "Catalyst efficiency below threshold", "washer_fluid": "Washer fluid low"})
    # a message that was there before the history began (an older version, a restored backup) starts its history at the time its report is dated
    car, stored = messages.annotate(conn, vehicle, status.car_messages(live, T), T, live)
    by = {m["code"]: m for m in car}
    code = by["P0420"]
    assert (code["status"], code["badge"], code["tone"]) == ("static", "Permanent", "overdue")
    assert code["lead"] == f"since {regional.fdatetime(FIRST)}"
    assert dict(code["facts"]) == {"Code": "P0420", T("f.odometer"): "41,200 km"}  # a fault code is named, a counter does not exist yet
    assert dict(by["washer_fluid"]["facts"]) == {T("f.odometer"): "41,200 km"} and stored == []  # a word is no code a mechanic can look up
    messages.sync(conn, vehicle, {"washer_fluid": "Washer fluid low"}, at=SECOND)  # P0420 goes ...
    messages.sync(
        conn, vehicle, {"washer_fluid": "Washer fluid low", "P0420": "Catalyst efficiency below threshold"}, at=THIRD
    )  # ... and comes back
    live = _live({"P0420": "Catalyst efficiency below threshold", "washer_fluid": "Washer fluid low"}, THIRD)
    car, stored = messages.annotate(conn, vehicle, status.car_messages(live, T), T, live)
    again = {m["code"]: m for m in car}["P0420"]
    assert again["status"] == "sporadic" and again["badge"] == "Sporadic" and again["occurrences"] == 2
    assert ("Frequency", "2 times") in again["facts"] and again["lead"] == f"since {regional.fdatetime(THIRD)}"
    assert again["meta"][0] == again["lead"] and "occurred 2 times" in again["meta"]  # the short line of a widget
    messages.sync(conn, vehicle, {"washer_fluid": "Washer fluid low"}, at="2026-01-13T10:00:00+00:00")  # and goes again
    live = _live({"washer_fluid": "Washer fluid low"}, "2026-01-13T10:00:00+00:00")
    car, stored = messages.annotate(conn, vehicle, status.car_messages(live, T), T, live)
    assert [m["code"] for m in car] == ["washer_fluid"] and [m["code"] for m in stored] == ["P0420"]
    gone = stored[0]
    assert (gone["status"], gone["badge"], gone["kind"], gone["show_code"]) == (
        "sporadic",
        "Sporadic",
        "warning",
        True,
    )  # it came back before: it comes and goes
    assert gone["lead"] == f"last {regional.fdatetime(THIRD)}"  # when it was last reported there


def test_the_page_shows_at_most_ten_stored_messages_the_newest_first(conn, vehicle):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    for i in range(14):
        messages.sync(conn, vehicle, {f"c{i:02d}": "x"}, at=(start + timedelta(hours=i)).isoformat(timespec="seconds"))
    messages.sync(conn, vehicle, {}, at=(start + timedelta(hours=20)).isoformat(timespec="seconds"))
    live = _live({}, (start + timedelta(hours=20)).isoformat(timespec="seconds"))
    _car, stored = messages.annotate(conn, vehicle, [], T, live)
    assert [m["code"] for m in stored] == [f"c{i:02d}" for i in range(13, 3, -1)]  # c13 ... c04


def test_what_a_plugin_says_besides_the_text_wins_and_shows_as_facts(conn, vehicle):
    detail = {"status": "permanent", "count": 4, "first": "2026-01-02T08:00:00+00:00", "odometer_km": 40100, "priority": 2}
    messages.sync(conn, vehicle, {"P0420": "Catalyst efficiency below threshold"}, {"P0420": detail}, at=FIRST)
    messages.sync(
        conn, vehicle, {"P0420": "Catalyst efficiency below threshold"}, {"P0420": {"count": 5}}, at=SECOND
    )  # a later report adds / changes only what it says
    live = _live({"P0420": "Catalyst efficiency below threshold"}, SECOND)
    car, _stored = messages.annotate(conn, vehicle, status.car_messages(live, T), T, live)
    shown = car[0]
    assert shown["status"] == "static"  # five times, but the plugin said permanent
    facts = dict(shown["facts"])
    assert facts["Frequency"] == "5 times" and facts[T("f.odometer")] == "40,100 km" and facts["Priority"] == "2"
    assert facts["First seen"] == regional.fdatetime("2026-01-02T08:00:00+00:00")


def test_a_german_page_writes_the_kilometres_and_the_words_the_german_way(conn, vehicle, monkeypatch):
    from carassistant import config

    monkeypatch.setattr(config, "language", lambda: "de")
    de = i18n.translator("de")
    messages.sync(conn, vehicle, {"P0420": "Katalysator"}, {"P0420": {"odometer_km": 41200}}, at=FIRST)
    live = _live({"P0420": "Katalysator"})
    car, _stored = messages.annotate(conn, vehicle, status.car_messages(live, de), de, live)
    assert (de("f.odometer"), "41.200 km") in car[0]["facts"]  # the point of the thousands, not the comma
    assert car[0]["badge"] == "Dauerhaft" and car[0]["lead"].startswith("seit ")


# ---- through the interface and on the Security page


def _car(client, name="Msgs"):
    client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "petrol"})
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles WHERE name = ?", (name,)).fetchone()["id"]
        token = connectors.create_token(conn, "Plugin", vid)
    return vid, {"Authorization": f"Bearer {token}"}


def _cards(html: str) -> dict[str, str]:
    """The record cards of a page by their title (the whole card, as the page writes it)."""
    out = {}
    for card in re.findall(r'<article class="rec[^"]*">.*?</article>', html, re.S):
        out[re.search(r'<h3 class="rec-title">(.*?)</h3>', card, re.S).group(1)] = card
    return out


def test_a_plugin_can_say_more_about_a_message_and_what_it_reads_back_stays_code_to_text(client):
    vid, h = _car(client)
    body = {
        "p0420": {
            "text": "Catalyst efficiency below threshold",
            "status": "permanent",
            "count": 4,
            "first": "2026-01-02T08:00:00Z",
            "odometer_km": 40100,
            "priority": 2,
        },
        "washer_fluid": "Washer fluid low",  # the plain form still works - in the same report
    }
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"warnings": body}, headers=h).status_code == 200
    snap = client.get(f"/api/v1/vehicles/{vid}/data", headers=h).json()
    assert snap["data"]["warnings"] == {
        "p0420": "Catalyst efficiency below threshold",
        "washer_fluid": "Washer fluid low",
    }  # the contract of a reader is unchanged
    cards = _cards(client.get(f"/v/{vid}/security").text)
    card = cards["Catalyst efficiency below threshold"]
    assert ">Permanent<" in card and "4 times" in card and "40,100 km" in card and "Priority" in card and ">P0420<" in card
    assert regional.fdatetime("2026-01-02T08:00:00+00:00") in card  # first seen
    assert "Washer fluid low" in cards and ">Permanent<" in cards["Washer fluid low"]  # no word: it is there and never was gone
    assert "warning-details" in client.get("/api/v1", headers=h).json()["features"]


@pytest.mark.parametrize(
    "value",
    [
        {"status": "permanent"},  # no text
        {"text": "   "},
        {"text": "x", "colour": "red"},  # a key nobody knows
        {"text": "x", "status": "burning"},
        {"text": "x", "count": 0},
        {"text": "x", "count": True},
        {"text": "x", "count": "3"},
        {"text": "x", "count": 2.5},
        {"text": "x", "count": 100000},
        {"text": "x", "first": "yesterday"},
        {"text": "x", "first": ["2026-01-02"]},
        {"text": "x", "odometer_km": -1},
        {"text": "x", "odometer_km": "far"},
        {"text": "x", "odometer_km": True},
        {"text": "x", "priority": 4},
        {"text": "x", "priority": True},
        {"text": "x", "priority": "1"},
        {"text": {"a": 1}},
        ["x"],
        5,
        True,
        "",
        "   ",
    ],
)
def test_a_message_that_is_not_made_like_the_description_is_refused_and_stores_nothing(client, value):
    vid, h = _car(client)
    r = client.post(f"/api/v1/vehicles/{vid}/data", json={"warnings": {"p0420": value}}, headers=h)
    assert r.status_code == 422, (value, r.text)
    assert not client.get(f"/api/v1/vehicles/{vid}/data", headers=h).json()["data"].get("warnings")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_messages WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0


def test_the_security_page_follows_the_reports_of_the_car_present_gone_back(client):
    vid, h = _car(client)
    page = lambda: client.get(f"/v/{vid}/security").text  # noqa: E731
    post = lambda warnings, at: client.post(f"/api/v1/vehicles/{vid}/data", json={"warnings": warnings, "measured_at": at}, headers=h)  # noqa: E731
    assert post({"p0420": "Catalyst efficiency below threshold"}, "2026-01-10T08:00:00Z").status_code == 200
    first = page()
    assert ">Permanent<" in first and "Stored messages" not in first
    assert f"since {regional.fdatetime('2026-01-10T08:00:00+00:00')}" in first
    post({"p0420": None}, "2026-01-11T08:00:00Z")  # the car took it back
    gone = page()
    card = _cards(gone)["Catalyst efficiency below threshold"]
    assert "Stored messages" in gone and re.search(r'<span class="badge[^"]*">Stored</span>', card) and "muted-row" in card
    assert f"last {regional.fdatetime('2026-01-10T08:00:00+00:00')}" in card  # a stored one says when it was there last
    assert "No messages" in gone and gone.index("No messages") < gone.index(
        "Stored messages"
    )  # nothing is there NOW: a calm tile, the stored one under it
    post({"p0420": "Catalyst efficiency below threshold"}, "2026-01-12T08:00:00Z")  # and it is back
    back = page()
    card = _cards(back)["Catalyst efficiency below threshold"]
    assert ">Sporadic<" in card and "2 times" in card and "Stored messages" not in back
    assert f"since {regional.fdatetime('2026-01-12T08:00:00+00:00')}" in card


def test_an_older_report_does_not_overwrite_what_a_newer_one_said(client):
    vid, h = _car(client)
    post = lambda status_word, at: client.post(  # noqa: E731
        f"/api/v1/vehicles/{vid}/data",
        json={"warnings": {"p0420": {"text": "Catalyst", "status": status_word}}, "measured_at": at},
        headers=h,
    )
    assert post("permanent", "2026-01-12T08:00:00Z").status_code == 200
    assert post("pending", "2026-01-11T08:00:00Z").status_code == 200  # a slow plugin: this one is older than the one we have
    card = _cards(client.get(f"/v/{vid}/security").text)["Catalyst"]
    assert ">Permanent<" in card and ">Pending<" not in card


def test_the_security_page_lists_use_the_record_cards_of_the_other_pages(client):
    """The messages and the due jobs are record cards (the cards of Trips, Fuel ...) under the label of a group - not rows of their own making."""
    vid, h = _car(client)
    client.post(f"/api/v1/vehicles/{vid}/data", json={"warnings": {"p0420": "Catalyst efficiency below threshold"}}, headers=h)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, 'Inspection', '2000-01-01', 'inspection')", (vid,)
        )
    page = client.get(f"/v/{vid}/security").text
    assert page.count('class="rec-grid"') == 2 and 'class="vd-group-h"' in page
    assert 'class="wd-li"' not in page and "wd-list" not in page  # the rows are the ones of the widgets on Home
    cards = _cards(page)
    assert set(cards) == {"Catalyst efficiency below threshold", "Inspection"}
    due = cards["Inspection"]
    assert (
        "rec-actions md-acts" in due and f"/v/{slug(vid)}/e/appointments" in due and "days ago" in due
    )  # the way to it at the bottom right
    assert "rec-facts" in cards["Catalyst efficiency below threshold"]
