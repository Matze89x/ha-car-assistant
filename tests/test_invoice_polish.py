"""Polish documents: an invoice of a workshop, the receipt of a fuel station, a car insurance policy and a leasing contract, read from made-up text (no file
needed), and the language data the text recognition uses (carassistant/invoice*.py, receipt.py). Nothing here is the document of a real person or business."""

from datetime import date

from carassistant import countries, invoice, invoice_contract, invoice_insurance, receipt

TODAY = date(2026, 12, 9)

SERVICE = """
Warsztat Przykład Sp. z o.o. · ul. Przykładowa 1 · 00-001 Warszawa
NIP: 123-456-78-90

Faktura VAT nr FV/2026/0815
Data wystawienia: 12.03.2026
Data sprzedaży: 12.03.2026
Nabywca: Jan Przykładowy
Numer rejestracyjny: WA 12345
Przebieg: 86 020 km

Lp  Nazwa                               Ilość   Cena netto   Wartość netto
1   Przegląd okresowy - robocizna       1,00    450,00       450,00
2   Wymiana oleju silnikowego           1,00     89,00        89,00
3   Filtr oleju                         1,00     35,00        35,00
4   Klocki hamulcowe przód              1,00    280,00       280,00

Razem netto                                                  854,00
PTU 23%                                                      196,42
Razem brutto                                               1 050,42 zł
Do zapłaty: 1 050,42 PLN
Termin płatności: 26.03.2026
"""

FUEL = """
ORLEN Stacja Paliw nr 1234
ul. Przykładowa 5
00-001 Warszawa
NIP 123-456-78-90
PARAGON FISKALNY
Data: 2026-12-05 08:14
Pb95   42,31 l x 6,49   274,59 zł
Razem PTU                 274,59
SUMA PLN                  274,59
Karta płatnicza           274,59
"""

INSURANCE = """
Przykładowe Towarzystwo Ubezpieczeń S.A.
Polisa OC/AC nr PL-2026-123456
Ubezpieczenie komunikacyjne
Okres ubezpieczenia
Data rozpoczęcia: 01.04.2026
Data zakończenia: 31.03.2027
Zakres ubezpieczenia
OC odpowiedzialność cywilna
AC autocasco  udział własny 500
Składka roczna 1 684,00 zł
Płatność: rocznie
Roczny przebieg: 15 000 km
"""

LEASING = """
Przykład Leasing Sp. z o.o.
Umowa leasingu operacyjnego
Numer umowy: LS-123456
Data rozpoczęcia umowy: 01.02.2026
Okres umowy: 36 miesięcy
Roczny limit przebiegu: 15 000 km
Koszt dodatkowego kilometra: 0,45 zł
Opłata wstępna: 12 500,00 zł
Miesięczna rata leasingowa: 2 199,00 zł
Wartość wykupu: 39 800,50 zł
"""


def test_a_polish_workshop_invoice_is_read():
    r = invoice.parse(SERVICE, TODAY)
    assert r["amount"] == 1050.42  # a space between the thousands
    assert (r["net"], r["vat"], r["checked"]) == (854.0, 196.42, True)  # net + PTU = gross
    assert r["date"] == "2026-03-12"
    assert r["number"] == "FV/2026/0815"
    assert r["vendor"].startswith("Warsztat Przykład")
    assert r["odometer"] == 86020
    assert (r["kind"], r["work"]) == ("service", "inspection")


def test_the_date_written_out_in_polish_is_read():
    text = "Warsztat Przykład Sp. z o.o.\nFaktura VAT nr FV/7/2026\nData wystawienia: 5 listopada 2026\nRazem brutto 123,00 zł\n"
    assert invoice.parse(text, TODAY)["date"] == "2026-11-05"


def test_a_polish_fuel_receipt_is_a_refuel_with_the_price_per_litre_of_zloty():
    r = invoice.parse(FUEL, TODAY)
    assert r["kind"] == "fuel"
    assert r["fuel"]["amount"] == 42.31
    assert r["fuel"]["price_per_unit"] == 6.49  # a litre costs more than the 3.60 of the limit for euros
    assert r["fuel"]["price_total"] == 274.59
    pump = receipt.parse(FUEL, TODAY)
    assert pump["checked"] and not pump["derived"]
    assert pump["station"] == "Orlen"


def test_a_receipt_without_zloty_keeps_the_limits_of_euros():
    text = "Aral Tankstelle\n05.12.2026\nSuper E10 42,31 l 6,49 EUR 274,59\nSumme 274,59\n"
    r = receipt.parse(text, TODAY)
    assert not r["checked"]  # 6.49 euros a litre is no price: amount x price = total was not read, the price was only calculated
    assert r["derived"] == ["price_per_unit"]


def test_the_polish_word_on_is_diesel_only_on_a_receipt_in_zloty():
    """ "ON" (olej napędowy) is the Polish word for diesel; in English "on" is a word of every receipt and must not turn petrol into diesel."""
    polish = "ORLEN Stacja Paliw nr 1234\nPARAGON FISKALNY\nData: 2026-12-05 08:14\nON   35,00 l x 6,59   230,65 zł\nSUMA PLN   230,65\n"
    assert receipt.parse(polish, TODAY)["notes"] == "Diesel"
    for text in (
        "Example Fuel Station\nPrinted on 2026-12-01\nUnleaded 95\nLitres 40.12\nTotal 62.19 EUR\n",
        "EXAMPLE FUEL STATION\nPRINTED ON 2026-12-01\nUNLEADED 95\nLITRES 40.12\nTOTAL 62.19 EUR\n",
    ):
        assert receipt.parse(text, TODAY)["notes"] == "Super", text


def test_a_polish_insurance_policy_is_read():
    assert invoice_insurance.is_insurance(INSURANCE)
    r = invoice.parse(INSURANCE, TODAY)
    assert (r["kind"], r["fixed_kind"], r["every"]) == ("fixed", "insurance", "year")
    ins = r["insurance"]
    assert ins["contract_no"] == "PL-2026-123456"
    assert (ins["start"], ins["end"]) == ("2026-04-01", "2027-03-31")
    assert (ins["payment"], ins["annual"]) == (1684.0, 1684.0)
    assert ins["cover"] == "full"  # AC is the comprehensive cover
    assert ins["deductible_full"] == 500.0
    assert ins["annual_km"] == 15000
    assert r["odometer"] is None  # the yearly mileage of a policy is no reading of the odometer


def test_a_polish_leasing_contract_is_read():
    assert invoice_contract.is_contract(LEASING)
    r = invoice.parse(LEASING, TODAY)
    assert (r["kind"], r["fixed_kind"], r["every"]) == ("fixed", "leasing", "month")
    c = r["contract"]
    assert c["contract_no"] == "LS-123456"
    assert (c["start"], c["end"], c["months"]) == ("2026-02-01", "2029-01-31", 36)
    assert c["payment"] == 2199.0
    assert c["lease_km"] == 15000
    assert c["excess_km_price"] == 0.45  # zloty, not cents
    assert (c["down_payment"], c["final_payment"]) == (12500.0, 39800.5)


def test_a_plain_space_is_no_thousands_separator_without_a_currency():
    """A German table line "1 189,00" is the position 1 and the price 189,00 - only before zł / PLN a space joins the thousands."""
    assert invoice._amounts("1 189,00") == [189.0]
    assert invoice._amounts("Pos 1 189,00 EUR") == [189.0]
    assert invoice._amounts("1 189,00 zł") == [1189.0]


def test_the_text_recognition_reads_polish_only_where_it_is_needed(monkeypatch):
    monkeypatch.setattr(receipt, "_langs", ["deu", "eng", "pol"])  # what is installed
    monkeypatch.setattr("carassistant.config.language", lambda: "en")
    monkeypatch.setattr(countries, "current", lambda: "")
    assert receipt.languages() == ["deu", "eng"]
    monkeypatch.setattr("carassistant.config.language", lambda: "pl")
    assert receipt.languages() == ["deu", "eng", "pol"]
    assert receipt.languages(local=False) == ["deu", "eng"]  # the German registration certificate
    monkeypatch.setattr("carassistant.config.language", lambda: "en")
    monkeypatch.setattr(countries, "current", lambda: "PL")  # an English app in Poland
    assert receipt.languages() == ["deu", "eng", "pol"]


def test_without_the_polish_data_nothing_breaks(monkeypatch):
    monkeypatch.setattr(receipt, "_langs", ["deu", "eng"])
    monkeypatch.setattr("carassistant.config.language", lambda: "pl")
    assert receipt.languages() == ["deu", "eng"]
