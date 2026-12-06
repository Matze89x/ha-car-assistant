"""An insurance among the fixed costs: what a policy says is found (synthetic texts - never a real policy), fills the form, is kept with the cost, and the
details show only for the type Insurance. Fixed costs and invoices are ONE page: the upload is on it, what waits is under it."""

from datetime import date

import pytest

from carassistant import db, entities, invoice, invoice_book, invoice_insurance
from test_web import create_vehicle, slug

TODAY = date(2026, 12, 5)

POLICY = """Beispiel Versicherung AG
Versicherungsschein zur Kfz-Versicherung
Vertragsnummer XY12345678
Versicherungsbeginn 01.03.2027
Versicherungsablauf 28.02.2028
Versicherungsumfang
Kfz-Haftpflichtversicherung
Teilkasko mit Selbstbeteiligung 150 EUR
Vollkasko mit Selbstbeteiligung 500 EUR
14 SF 12 343,20
Fahrleistung 12.000 km
Stellplatz Garage
Nutzung privat
Produktlinie Komfort
Beitrag jährlich (inklusive Versicherungssteuer) 612,80
Gesamtbeitrag 612,80
Kündigung bis spätestens einen Monat vor Ablauf.
Rabattschutz ist vereinbart.
"""

LIABILITY_ONLY = """Beispiel Versicherung AG
Versicherungsschein
Versicherungsumfang
Kfz-Haftpflichtversicherung
Gesamtbeitrag 286,40
Beitrag halbjährlich 143,20
Hinweis: Eine Teilkasko oder Vollkasko ist nicht versichert. Die Teilkasko ersetzt Schäden durch Diebstahl.
"""


def test_a_policy_gives_the_values_a_change_of_the_insurer_needs():
    got = invoice_insurance.read(POLICY)
    assert got["contract_no"] == "XY12345678"
    assert (got["start"], got["end"]) == ("2027-03-01", "2028-02-28")
    assert (got["every"], got["payment"], got["annual"]) == ("year", 612.8, 612.8)
    assert got["cover"] == "full" and got["deductible_partial"] == 150 and got["deductible_full"] == 500
    assert got["sf_class"] == "12" and got["annual_km"] == 12000
    assert (got["parking"], got["usage"], got["tariff"]) == ("Garage", "privat", "Komfort")
    assert got["notice_months"] == 1 and got["cancel_by"] == "2028-01-28" and got["protected"] is True


def test_the_cover_comes_from_what_is_insured_not_from_the_explanations():
    got = invoice_insurance.read(LIABILITY_ONLY)
    assert got["cover"] == "liability"  # the text below explains the covers it does NOT have
    assert (got["every"], got["payment"], got["annual"]) == ("halfyear", 143.2, 286.4)


def test_a_text_that_is_no_policy_gives_nothing():
    assert invoice_insurance.read("Tankstelle\nDiesel 45,00 Liter\nSumme 81,08") == {}


def test_a_policy_is_a_fixed_cost_of_the_kind_insurance_with_the_premium_of_one_payment():
    got = invoice.parse(POLICY, TODAY)
    assert (got["kind"], got["fixed_kind"], got["every"], got["amount"]) == ("fixed", "insurance", "year", 612.8)
    assert got["number"] == "XY12345678"
    assert not got["odometer"]  # "Fahrleistung 12.000 km" is the mileage of the contract, not a reading of the odometer
    assert got["insurance"]["cover"] == "full"


def test_the_form_of_a_booked_policy_is_filled_in():
    class Units:
        @staticmethod
        def d(km):
            return km

    read = invoice.parse(POLICY, TODAY)
    form = invoice_book.prefill("fixed", read, {"doc_date": "2026-12-05", "amount": None}, Units(), "L", None, lambda key, **kw: key)
    assert form["cost_kind"] == "insurance" and form["cost"] == "612.80" and form["every"] == "year"
    assert form["start_date"] == "2027-03-01"  # the first payment is due when the contract begins
    assert (form["provider"], form["contract_no"], form["cover"]) == ("Beispiel Versicherung AG", "XY12345678", "full")
    assert (form["deductible_partial"], form["deductible_full"]) == ("150.00", "500.00")
    assert (form["sf_class"], form["annual_km"], form["contract_end"], form["notice_months"]) == ("12", "12000", "2028-02-28", "1")
    assert form["protected"] == "1" and "workshop_tie" not in form


def _post(client, vid, **fields):
    data = {"title": "Insurance", "cost_kind": "insurance", "cost": "612.8", "every": "year", "start_date": "2027-03-01", **fields}
    r = client.post(f"/v/{slug(vid)}/e/fixed", data=data)
    assert r.status_code == 303, r.text
    with db.tx() as conn:
        return conn.execute("SELECT * FROM fixed_costs ORDER BY id DESC LIMIT 1").fetchone()


def test_the_details_of_an_insurance_are_kept(client):
    vid = create_vehicle(client)
    row = _post(
        client,
        vid,
        provider="Beispiel Versicherung AG",
        cover="partial",
        deductible_partial="150,5",
        sf_class="12",
        annual_km="12000",
        contract_end="2028-02-28",
        notice_months="3",
        protected="1",
    )
    assert (row["provider"], row["cover"], row["deductible_partial"], row["sf_class"]) == (
        "Beispiel Versicherung AG",
        "partial",
        150.5,
        "12",
    )
    assert (row["annual_km"], row["contract_end"], row["notice_months"], row["protected"], row["workshop_tie"]) == (
        12000,
        "2028-02-28",
        3,
        1,
        0,
    )
    assert entities.cancel_by(row) == "2027-11-28"  # the end of the term, three months before


def test_another_kind_of_cost_keeps_none_of_the_insurance_details(client):
    vid = create_vehicle(client)
    row = _post(client, vid, cost_kind="parking", provider="Somebody", cover="full", sf_class="5", protected="1", contract_end="2028-01-01")
    assert (row["provider"], row["cover"], row["sf_class"], row["protected"], row["contract_end"]) == (None, None, None, 0, None)


def test_an_insurance_without_a_chosen_cover_has_none(client):
    vid = create_vehicle(client)
    assert _post(client, vid)["cover"] is None  # nothing is claimed that nobody said


def test_the_list_says_the_day_to_give_notice_by(client):
    vid = create_vehicle(client)
    _post(client, vid, contract_end="2028-02-28", notice_months="1", provider="Beispiel Versicherung AG")
    page = client.get(f"/v/{slug(vid)}/e/fixed").text
    assert "Cancel by" in page and "Beispiel Versicherung AG" in page


@pytest.mark.parametrize("language, word", [("en", "Insurance details"), ("de", "Versicherung im Detail")])
def test_the_form_has_the_insurance_fields_for_the_css_to_show_or_hide(client, language, word):
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(conn, "language", language)
    page = client.get(f"/v/{slug(vid)}/e/fixed").text
    assert word in page and page.count('name="sf_class"') == 1 and "fx-insurance" in page
    assert 'name="workshop_tie"' in page and 'name="cover"' in page


def test_the_page_of_the_fixed_costs_has_the_upload_and_what_waits_to_be_booked(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    page = client.get(f"{base}/e/fixed").text
    assert 'name="file"' in page and f'action="{base}/invoices"' in page and "All invoices" not in page
    r = client.post(f"{base}/invoices", files={"file": ("policy.txt", POLICY.encode(), "text/plain")}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get(f"{base}/e/fixed").text
    assert "1 waiting to be booked" in page and "612.80" in page and "All invoices" not in page
    booking = client.get(f"{base}/e/fixed?invoice=1").text
    assert (
        'value="XY12345678"' in booking and 'value="2027-03-01"' in booking and 'name="file"' not in booking
    )  # the form, nothing else in the way


def test_the_steps_of_a_policy_show_what_was_read_from_it(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    client.post(f"{base}/invoices", files={"file": ("policy.txt", POLICY.encode(), "text/plain")})
    one = client.get(f"{base}/invoices/1").text  # step 1: everything that was read, to look at - what only a policy has too
    assert "Step 1 of 3" in one and "Read from the policy" in one and "612.80" in one and "XY12345678" in one
    assert '<input type="text"' not in one  # (nothing to type here: the form of the last step has the fields)
    assert "Please compare the total" not in one  # the premium stands in the policy as such: nothing to compare with a net and a tax
    two = client.get(f"{base}/invoices/1/category").text  # step 2: the words on the paper point to the insurance
    assert "Step 2 of 3" in two and 'value="fixed:insurance" checked' in two
    three = client.get(f"{base}/e/fixed?invoice=1&kind=insurance").text  # step 3: the form of an insurance, with the policy's details in it
    assert "Step 3 of 3" in three and '<input type="hidden" name="cost_kind" value="insurance">' in three  # (the kind was chosen in step 2)
    for value in ('value="2027-03-01"', 'value="2028-02-28"', 'value="XY12345678"', 'value="12"', '<option value="full" selected>'):
        assert value in three, value
