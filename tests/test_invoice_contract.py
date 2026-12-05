"""The contract of a leasing, a financing or a rent, read from the text of the document (carassistant/invoice_contract.py): the rate and the term, the kilometres
that are included, the price of an extra kilometre, the down payment and the final payment or residual value. It only finds what it is sure of."""

from datetime import date

from carassistant import invoice, invoice_contract

LEASING_DE = """
Beispiel Leasing GmbH · Musterstraße 1 · 12345 Musterstadt
Leasingvertrag
Vertragsnummer: LS-123456
Fahrzeug: Beispielmodell
Vertragsbeginn: 01.02.2026
Laufzeit: 36 Monate
Fahrleistung pro Jahr: 10.000 km
Mehrkilometer: 0,12 EUR je km
Minderkilometer: 0,06 EUR je km
Leasingsonderzahlung: 2.500,00 EUR
Monatliche Leasingrate: 299,00 EUR
Kalkulierter Restwert: 9.800,50 EUR
"""

LEASING_EN = """
Example Leasing Ltd
Lease agreement
Contract number: LS-998877
Start date: 15.03.2026
End date: 14.03.2029
Annual mileage 12,000 km
Excess mileage: 8 pence
Excess mileage charge 0.08 EUR per km
Monthly payment 349.50 EUR
Down payment 3,000.00
Final payment 12,345.67
"""

TOTAL_KM = """
Leasingantrag
Vertragslaufzeit: 24 Monate
Vertragsbeginn: 01.05.2026
Gesamtlaufleistung: 20.000 km
Monatliche Rate 199,90 EUR
Mehrkilometer 15 Cent
"""


def test_a_german_leasing_contract_is_read():
    got = invoice_contract.read(LEASING_DE)
    assert got == {
        "contract_no": "LS-123456",
        "months": 36,
        "start": "2026-02-01",
        "end": "2029-01-31",  # (worked out: the day before the same day three years later)
        "every": "month",
        "payment": 299.0,
        "lease_km": 10000,
        "excess_km_price": 0.12,
        "down_payment": 2500.0,
        "final_payment": 9800.5,
    }


def test_an_english_contract_with_the_end_written_out():
    got = invoice_contract.read(LEASING_EN)
    assert (got["contract_no"], got["start"], got["end"], got["payment"]) == ("LS-998877", "2026-03-15", "2029-03-14", 349.5)
    assert (got["lease_km"], got["down_payment"], got["final_payment"]) == (12000, 3000.0, 12345.67)
    assert got["excess_km_price"] == 0.08


def test_the_kilometres_of_the_whole_term_become_kilometres_per_year_and_cents_become_money():
    got = invoice_contract.read(TOTAL_KM)
    assert got["lease_km"] == 10000 and got["excess_km_price"] == 0.15  # 20 000 km in 24 months; 15 Cent
    assert got["end"] == "2028-04-30" and got["payment"] == 199.9


def test_nothing_is_made_up():
    assert invoice_contract.read("Rechnung Nr. 4711\nInspektion 277,03 EUR") == {}
    assert invoice_contract.read("Mehrkilometer: 15 EUR") == {}  # (money for ONE kilometre is never that much)
    assert invoice_contract.read("Gesamtlaufleistung: 20.000 km") == {}  # (without a term there is no 'per year')
    assert not invoice_contract.is_contract("Rechnung Nr. 4711 Inspektion")
    assert invoice_contract.is_contract(LEASING_DE) and invoice_contract.is_contract(LEASING_EN)


def test_a_term_that_ends_in_a_shorter_month():
    assert invoice_contract.add_months("2026-01-31", 1) == "2026-02-27"
    assert invoice_contract.add_months("2026-02-01", 12) == "2027-01-31"


def test_the_invoice_reader_hands_a_leasing_contract_to_the_contract_reader():
    result = invoice.parse(LEASING_DE, date(2026, 2, 10))
    assert result["kind"] == "fixed" and result["fixed_kind"] == "leasing" and result["every"] == "month"
    assert result["amount"] == 299.0 and result["guess"] is False and result["number"] == "LS-123456"
    assert result["contract"]["lease_km"] == 10000 and result["contract"]["final_payment"] == 9800.5
    assert result["odometer"] is None  # ("10.000 km" is the kilometres of the contract, not a reading of the odometer)
