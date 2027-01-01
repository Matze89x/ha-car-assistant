"""What a person types or brings along in a file stays what it was: an amount with a thousands mark, a fill-up in another money after a refused save,
a repeating appointment, tyre pressures, a part that is fitted later, the two CSV exports read back in every language and the reminder of a contract."""

import io
import re
from datetime import date, timedelta
from html.parser import HTMLParser

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, entities, fuelimport, i18n, invoice_book, money, status, tripimport, units


def _set(key, value):
    with db.tx() as conn:
        db.set_setting(conn, key, value)


def _row(table, where="1", args=()):
    with db.tx() as conn:
        return conn.execute(f"SELECT * FROM {table} WHERE {where} ORDER BY id DESC LIMIT 1", args).fetchone()


def _count(table):
    with db.tx() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


class _Forms(HTMLParser):
    """The forms of a page, each with what a browser would post if nothing were touched."""

    def __init__(self):
        super().__init__()
        self.forms: list[tuple[str, dict]] = []
        self.data = None
        self.area = None
        self.select = None
        self.template = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self.template += 1
        elif tag == "form":
            self.data = {}
            self.forms.append((a.get("action", ""), self.data))
        elif self.data is None:
            return
        elif tag == "input" and a.get("name"):
            kind = a.get("type", "text")
            if kind in ("checkbox", "radio"):
                if "checked" in a:
                    self.data[a["name"]] = a.get("value", "on")
            elif kind not in ("file", "submit", "button"):
                self.data[a["name"]] = a.get("value", "")
        elif tag == "textarea" and a.get("name"):
            self.area = a["name"]
            self.data[self.area] = ""
        elif tag == "select" and a.get("name"):
            self.select = a["name"]
        elif tag == "option" and self.select and ("selected" in a or self.select not in self.data):
            self.data[self.select] = a.get("value", "")

    def handle_endtag(self, tag):
        if tag == "textarea":
            self.area = None
        elif tag == "select":
            self.select = None
        elif tag == "form":
            self.data = None

    def handle_data(self, data):
        if self.area and self.data is not None:
            self.data[self.area] += data


def _form(page: str, action_end: str) -> dict:
    got = _Forms()
    got.feed(page)
    for action, data in got.forms:
        if action.endswith(action_end):
            return data
    raise AssertionError(f"no form for {action_end}: {[a for a, _ in got.forms]}")


# ------------------------------------------------------------------ an amount typed with a thousands mark


@pytest.mark.parametrize(
    ("lang", "typed", "stored"),
    [
        ("de", "1.200", 1200),
        ("de", "2.500", 2500),
        ("de", "1.000", 1000),
        ("de", "1.200,50", 1200.5),
        ("de", "1.234.567", 1234567),
        ("de", "88,8", 88.8),
        ("de", "1200,00", 1200),
        ("en", "1,200", 1200),
        ("en", "1,200.50", 1200.5),
        ("en", "88.80", 88.8),
        ("en", "0.125", 0.125),
        ("en", "1234.5", 1234.5),
        ("pl", "1 200,50", 1200.5),
        ("fr", "12\u202f500", 12500),
        ("en", "1'200.5", 1200.5),
    ],
)
def test_an_amount_with_a_thousands_mark_is_not_a_tiny_amount(client, lang, typed, stored):
    vid = create_vehicle(client)
    _set("language", lang)
    r = client.post(f"/v/{slug(vid)}/service", data={"date": "2026-01-05", "title": "Oil", "cost": typed})
    assert r.status_code == 303, r.text[:300]
    assert _row("service")["cost"] == stored
    r = client.post(f"/v/{slug(vid)}/service/{_row('service')['id']}", data={"date": "2026-01-05", "title": "Oil", "cost": typed})
    assert r.status_code == 303, r.text[:300]
    assert _row("service")["cost"] == stored


@pytest.mark.parametrize("typed", ["12 50", "1,200,50", "1.20.0"])
def test_a_text_that_is_no_amount_is_still_refused(client, typed):
    vid = create_vehicle(client)
    r = client.post(f"/v/{slug(vid)}/service", data={"date": "2026-01-05", "title": "Oil", "cost": typed})
    assert r.status_code == 400 and _count("service") == 0


def test_every_money_field_of_the_pages_reads_thousands(client):
    vid = create_vehicle(client)
    car = slug(vid)
    _set("language", "de")
    assert client.post(f"/v/{car}/mods", data={"date": "2026-01-05", "title": "Hitch", "cost": "1.200"}).status_code == 303
    assert client.post(f"/v/{car}/parts", data={"date": "2026-01-05", "name": "Roof box", "cost": "1.200"}).status_code == 303
    fixed = {
        "title": "Lease",
        "cost_kind": "leasing",
        "cost": "1.250",
        "every": "month",
        "start_date": "2026-01-01",
        "down_payment": "3.000",
        "final_payment": "12.500,50",
        "excess_km_price": "0,125",
    }
    r = client.post(f"/v/{car}/fixed", data=fixed)
    assert r.status_code == 303, r.text[:300]
    insured = {
        "title": "Cover",
        "cost_kind": "insurance",
        "cost": "1.000",
        "every": "year",
        "start_date": "2026-01-01",
        "deductible_partial": "1.500",
        "deductible_full": "2.500",
    }
    assert client.post(f"/v/{car}/fixed", data=insured).status_code == 303
    assert _row("mods")["cost"] == 1200 and _row("parts")["cost"] == 1200
    lease = _row("fixed_costs", "title = 'Lease'")
    assert (lease["cost"], lease["down_payment"], lease["final_payment"], lease["excess_km_price"]) == (1250, 3000, 12500.5, 0.125)
    page = client.get(f"/v/{car}/fixed?edit={lease['id']}").text
    assert 'name="excess_km_price" value="0,125"' in page  # saving it unchanged keeps the price as it was
    cover = _row("fixed_costs", "title = 'Cover'")
    assert (cover["cost"], cover["deductible_partial"], cover["deductible_full"]) == (1000, 1500, 2500)


@pytest.mark.parametrize("typed", ["1.072", "1,072"])
def test_the_total_of_a_fill_up_reads_thousands_and_a_price_per_litre_keeps_its_three_decimals(client, typed):
    vid = create_vehicle(client)
    r = client.post(f"/v/{slug(vid)}/fuel", data={"date": "2026-01-05", "amount": "40", "price_total": typed})
    assert r.status_code == 303, r.text[:300]
    row = _row("fuel")
    assert row["price_total"] == 1072 and row["price_per_unit"] == 26.8
    r = client.post(f"/v/{slug(vid)}/fuel", data={"date": "2026-01-06", "amount": "40", "price_per_unit": "1,679"})
    assert r.status_code == 303
    assert _row("fuel")["price_per_unit"] == 1.679 and _row("fuel")["price_total"] == 67.16


def test_a_refused_save_shows_the_amount_as_it_was_understood(client):
    vid = create_vehicle(client)
    _set("language", "de")
    r = client.post(f"/v/{slug(vid)}/service", data={"date": "2026-01-05", "title": "", "cost": "1.200"})
    assert r.status_code == 400
    assert 'name="cost" value="1200,00"' in r.text  # saving it again stores the same amount, not 1,20


def test_the_parser_the_assistant_tools_use_reads_a_point_as_before():
    assert entities.parse_form(entities.SERVICE, {"date": "2026-01-05", "title": "x", "cost": "1.125"})["cost"] == 1.125


def test_the_card_of_a_modification_holds_the_amount_with_two_decimals(client):
    vid = create_vehicle(client)
    # (an amount with three decimals can come from an assistant: the card must not turn it into a thousand times as much)
    with db.tx() as conn:
        entities.insert(conn, entities.MODS, vid, {"date": "2026-01-05", "title": "Hitch", "cost": 12.345})
    page = client.get(f"/v/{slug(vid)}/mods").text
    assert '"cost": "12.35"' in page or '"cost": "12.34"' in page


# ------------------------------------------------------------------ another money, after a refused save


def _abroad(client, monkeypatch, worth):
    _set(status.MAP_SETTING, "1")
    monkeypatch.setattr(money, "rate", lambda home, paid, day: worth.get("now"))
    monkeypatch.setattr(money, "of_car", lambda conn, vid: "EUR")
    vid = create_vehicle(client)
    car = slug(vid)
    assert client.post(f"/v/{car}/fuel", data={"date": "2026-01-05", "amount": "40", "price_total": "70"}).status_code == 303
    return car, _row("fuel")["id"]


def test_a_refused_save_in_another_money_does_not_convert_the_other_entries(client, monkeypatch):
    worth = {"now": None}
    car, old = _abroad(client, monkeypatch, worth)
    refused = client.post(f"/v/{car}/fuel", data={"date": "2026-02-01", "amount": "30", "price_total": "300", "cur": "PLN"})
    assert refused.status_code == 400
    assert _form(refused.text, "/fuel")["cur"] == "PLN" and _form(refused.text, "/fuel")["price_total"] == "300.00"
    card = _form(refused.text, f"/fuel/{old}")
    assert card["cur"] == "" and card["price_total"] == "70.00"
    worth["now"] = 0.23
    assert client.post(f"/v/{car}/fuel/{old}", data={**card, "station": "Example"}).status_code == 303
    row = _row("fuel", "id = ?", (old,))
    assert (row["price_total"], row["paid_total"], row["paid_cur"], row["station"]) == (70, None, None, "Example")


def test_a_refused_edit_in_another_money_keeps_what_was_typed_in_that_entry_only(client, monkeypatch):
    worth = {"now": None}
    car, old = _abroad(client, monkeypatch, worth)
    assert client.post(f"/v/{car}/fuel", data={"date": "2026-01-06", "amount": "20", "price_total": "35"}).status_code == 303
    other = _row("fuel")["id"]
    card = _form(client.get(f"/v/{car}/fuel").text, f"/fuel/{old}")
    card.pop("full_tank", None)  # switched off, too
    refused = client.post(f"/v/{car}/fuel/{old}", data={**card, "price_total": "300", "cur": "PLN", "station": "Far away"})
    assert refused.status_code == 400
    again = _form(refused.text, f"/fuel/{old}")
    assert (again["cur"], again["price_total"], again["station"], again.get("full_tank")) == ("PLN", "300.00", "Far away", None)
    second = _form(refused.text, f"/fuel/{other}")
    assert second["cur"] == "" and second["price_total"] == "35.00" and second["station"] == ""
    new = _form(refused.text, "/fuel")
    assert new["cur"] == "" and new["price_total"] == "" and new["station"] == "" and new["amount"] == ""
    worth["now"] = 0.23
    assert client.post(f"/v/{car}/fuel/{old}", data=again).status_code == 303
    row = _row("fuel", "id = ?", (old,))
    assert (row["price_total"], row["paid_total"], row["paid_cur"]) == (69, 300, "PLN")


def test_a_field_emptied_in_a_refused_edit_stays_empty(client):
    vid = create_vehicle(client)
    car = slug(vid)
    assert client.post(f"/v/{car}/fuel", data={"date": "2026-01-05", "amount": "40"}).status_code == 303
    old = _row("fuel")["id"]
    card = _form(client.get(f"/v/{car}/fuel").text, f"/fuel/{old}")
    refused = client.post(f"/v/{car}/fuel/{old}", data={**card, "date": ""})
    assert refused.status_code == 400
    assert _form(refused.text, f"/fuel/{old}")["date"] == ""  # not filled with today, as a new entry would be


# ------------------------------------------------------------------ a repeating appointment opened by ?edit=


def test_an_appointment_opened_from_the_calendar_keeps_its_repetition(client):
    vid = create_vehicle(client)
    car = slug(vid)
    data = {"title": "Check", "kind": "other", "due_date": "2027-05-03", "repeat_unit": "year", "repeat_every": "2"}
    data |= {"repeat_until": "2035-01-01", "repeat_from_done": "1"}
    assert client.post(f"/v/{car}/appointments", data=data).status_code == 303
    row_id = _row("appointments")["id"]
    card = _form(client.get(f"/v/{car}/appointments?edit={row_id}").text, f"/appointments/{row_id}")
    assert client.post(f"/v/{car}/appointments/{row_id}", data={**card, "notes": "bring the papers"}).status_code == 303
    row = _row("appointments", "id = ?", (row_id,))
    assert (row["repeat_unit"], row["repeat_every"], row["repeat_until"], row["repeat_from_done"]) == ("year", 2, "2035-01-01", 1)
    assert row["notes"] == "bring the papers"


# ------------------------------------------------------------------ tyre pressures


def _pressures(vid):
    row = _row_of_pressure(vid)
    return None if row is None else (row["front_bar"], row["rear_bar"], row["load_front_bar"], row["load_rear_bar"])


def _row_of_pressure(vid):
    with db.tx() as conn:
        return conn.execute("SELECT * FROM tire_pressure WHERE vehicle_id = ? AND season = 'summer'", (vid,)).fetchone()


@pytest.mark.parametrize("front, rear", [("24", "22"), ("2.4 bar", "2,2"), ("2,4,", "2..2"), ("24", "2.2")])
def test_a_typo_in_a_tyre_pressure_is_refused_and_keeps_what_was_stored(client, front, rear):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/tires"
    assert client.post(f"{base}/save", data={"view": "summer", "p_summer_front": "2,4", "p_summer_rear": "2,2"}).status_code == 303
    for route, data in (
        ("save", {"view": "summer", "p_summer_front": front, "p_summer_rear": rear}),
        ("pressure", {"season": "summer", "front": front, "rear": rear}),
    ):
        r = client.post(f"{base}/{route}", data=data)
        assert r.status_code == 400, route
        assert "not a possible tyre pressure" in r.text and front in r.text  # ... and what was typed is still there
        assert _pressures(vid) == (2.4, 2.2, None, None), route


def test_an_emptied_tyre_pressure_is_removed(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/tires"
    client.post(f"{base}/save", data={"view": "summer", "p_summer_front": "2,4", "p_summer_rear": "2,2"})
    assert client.post(f"{base}/save", data={"view": "summer", "p_summer_front": " ", "p_summer_rear": "2,2"}).status_code == 303
    assert _pressures(vid) == (None, 2.2, None, None)
    assert client.post(f"{base}/pressure", data={"season": "summer"}).status_code == 303
    assert _pressures(vid) is None


def test_a_refused_save_of_the_tyres_keeps_everything_typed_on_the_tab_that_was_open(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/tires"
    client.post(base, data={"name": "Summer set", "season": "summer"})
    sid = _row("tires")["id"]
    typed = {
        "view": "winter",
        f"t{sid}_name": "Summer set renamed",
        f"t{sid}_storage": "cellar",
        "p_summer_front": "2,3",
        "n_winter_name": "",
        "n_winter_size": "205/55 R16",
        "n_winter_storage": "garage",
        "n_winter_notes": "studded",
        "p_winter_front": "2,5",
        "p_winter_load_rear": "3,1",
    }
    r = client.post(f"{base}/save", data=typed)
    assert r.status_code == 400 and "Required field missing" in r.text
    form = _form(r.text, "/tires/save")
    for key, value in typed.items():
        assert form.get(key) == value, key
    assert re.search(r'data-panel="winter" *>', r.text) and re.search(r'data-panel="summer" +hidden', r.text)
    assert _row("tires")["name"] == "Summer set" and _row_of_pressure(vid) is None  # nothing was stored


# ------------------------------------------------------------------ a part that is fitted later


def test_a_new_part_does_not_carry_the_odometer_of_the_day_it_was_added(client):
    vid = create_vehicle(client)  # 50,000 km
    car = slug(vid)
    page = client.get(f"/v/{car}/parts").text
    add = _form(page, "/parts")
    assert add["installed_km"] == "" and "installed" not in add
    assert re.search(r'<form method="post" action="[^"]*/parts" class="grid" data-odo="50,000">', page)  # app.js fills it on fitting
    assert client.post(f"/v/{car}/parts", data={**add, "name": "Filter"}).status_code == 303
    assert _row("parts")["installed_km"] is None


# ------------------------------------------------------------------ the CSV exports of the app read back


@pytest.mark.parametrize("system", ["metric", "uk"])
@pytest.mark.parametrize("lang", sorted(i18n.CATALOGS))
def test_the_trip_export_of_every_language_is_read_back(client, lang, system):
    vid = create_vehicle(client)
    _set("language", lang)
    _set("region.units", system)
    with db.tx() as conn:
        for n, category in enumerate(entities.TRIP_CATEGORIES, 1):
            entities.insert(
                conn,
                entities.TRIPS,
                vid,
                {
                    "date": f"2026-03-0{n}",
                    "start_time": "08:05",
                    "end_time": "08:45",
                    "start_km": 1000 * n,
                    "end_km": 1000 * n + 100,
                    "start_place": "Home",
                    "end_place": "Office",
                    "category": category,
                    "purpose": "visit",
                },
            )
    got = client.get(f"/v/{slug(vid)}/trips-export.csv?start=2026-01-01&end=2026-12-31")
    assert got.status_code == 200
    table = tripimport.read(got.content)
    mapping = tripimport.guess(table.columns, table.rows)
    columns = dict(zip(tripimport.TARGETS, (0, 10, 1, 2, 5, 6, 7, 3, 4, 8, 9, None), strict=True))  # (no drive has a driver: no column)
    assert mapping == {k: v for k, v in columns.items() if v is not None} or mapping == columns, table.columns
    rows = tripimport.convert(table, mapping, {"dist": "km" if system == "metric" else "mi", "skip": False}).rows
    assert [r["category"] for r in rows] == list(entities.TRIP_CATEGORIES), (lang, [r[8] for r in table.rows])


@pytest.mark.parametrize("second", ["", "lpg"])
@pytest.mark.parametrize("lang", sorted(i18n.CATALOGS))
def test_the_fill_up_export_of_every_language_is_read_back(client, lang, second):
    vid = create_vehicle(client, "Car", "petrol", second)
    car = slug(vid)
    for n, (day, litres, full) in enumerate((("2026-01-05", "40", "1"), ("2026-01-12", "25", ""), ("2026-01-19", "55", "1"))):
        data = {"date": day, "odometer_km": str(50000 + 500 * n), "amount": litres, "price_per_unit": "1.5"}
        data |= {"full_tank": full, "station": "Example", "notes": "a note"}
        assert client.post(f"/v/{car}/fuel", data=data).status_code == 303
    _set("language", lang)
    got = client.get(f"/v/{car}/fuel-export.csv")
    assert got.status_code == 200
    table = fuelimport.read(got.content)
    mapping = fuelimport.guess(table.columns)
    shift = 1 if second else 0
    wanted = {"date": 0, "odometer_km": 1, "amount": 2, "price_per_unit": 3 + shift, "price_total": 4 + shift}
    wanted |= {"full_tank": 5 + shift, "station": 6 + shift, "notes": 7 + shift}
    assert mapping == wanted, table.columns
    rows = fuelimport.convert(table, mapping, {"skip": False}, "L").rows
    assert [(r["amount"], r["full_tank"], r["price_total"]) for r in rows] == [(40, 1, 60), (25, 0, 37.5), (55, 1, 82.5)]


def test_the_columns_of_other_apps_are_still_found():
    mapping = fuelimport.guess(["Data", "Odo (km)", "Fuel (litres)", "Full", "Price (optional)", "City (optional)", "VolumePrice"])
    assert (mapping["date"], mapping["odometer_km"], mapping["amount"], mapping["full_tank"]) == (0, 1, 2, 3)
    assert (mapping["price_total"], mapping["station"], mapping["price_per_unit"]) == (4, 5, 6)
    for word, category in (("Trajet domicile-travail", "commute"), ("Professionnel", "business"), ("Służbowa", "business")):
        assert tripimport.category_of(word) == category, word
    for word, category in (("dojazd", "commute"), ("Prywatna", "private"), ("Arbeitsweg", "commute"), ("work", "business")):
        assert tripimport.category_of(word) == category, word


@pytest.mark.parametrize(
    ("columns", "quantity"),
    [
        (["Date", "Litres", "Amount"], 1),  # "Amount" is the money in the file of many apps: it is the title of the quantity only here
        (["Date", "Quantity", "Total price", "Amount"], 1),
        (["Date", "Odometer", "Liters", "Amount", "Notes"], 2),  # titles this app uses too, but the file is not its export
        (["Datum", "Liter", "Menge", "Gesamtpreis"], 1),
    ],
)
def test_a_file_of_another_app_is_not_read_by_the_titles_of_this_one(columns, quantity):
    assert fuelimport.guess(columns)["amount"] == quantity, columns


def test_an_export_with_a_column_taken_out_still_finds_the_others():
    columns = ["Date", "Odometer", "Amount", "Price per unit", "Price total", "Filled up completely", "Station"]
    assert [fuelimport.guess(columns)[t] for t in ("date", "odometer_km", "amount", "price_per_unit", "price_total", "full_tank")] == [
        0,
        1,
        2,
        3,
        4,
        5,
    ]
    french = fuelimport.guess(["Date", "Kilométrage", "Quantité", "Prix unitaire", "Prix total", "Plein complet"])
    assert [french[t] for t in ("odometer_km", "amount", "price_per_unit", "price_total", "full_tank")] == [1, 2, 3, 4, 5]


# ------------------------------------------------------------------ the reminder of a contract booked from a paper


@pytest.mark.parametrize("kind", entities.END_KINDS)
def test_a_contract_booked_from_a_paper_is_reminded_of_like_one_typed_by_hand(kind):
    form = invoice_book.prefill("fixed", {"amount": 100.0}, {"doc_date": "2026-01-05", "amount": None}, units.of(), "L", None, str, kind)
    assert form["remind"] == "1"
    assert "remind" not in invoice_book.prefill_marks(form, {})  # not framed as read from the paper


def test_the_third_step_of_a_paper_shows_the_reminder_switched_on(client):
    vid = create_vehicle(client)
    car = slug(vid)
    client.post(
        f"/v/{car}/invoices", files={"file": ("lease.txt", io.BytesIO(b"Leasing\nDatum: 05.01.2026\nRate 199,00 EUR"), "text/plain")}
    )
    doc = _row("documents", "category = 'invoice'")
    assert doc is not None
    end = (date.today() + timedelta(days=400)).isoformat()
    page = client.get(f"/v/{car}/fixed?invoice={doc['id']}&kind=leasing").text
    form = _form(page, "/fixed")
    assert form.get("remind") == "1"
    assert client.post(f"/v/{car}/fixed", data={**form, "lease_end": end}).status_code == 303
    assert _row("fixed_costs")["remind"] == 1 and _row("appointments", "kind = 'contract'")["due_date"] == end
