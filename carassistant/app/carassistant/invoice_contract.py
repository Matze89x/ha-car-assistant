"""What the contract of a leasing, a financing or a rent (a car subscription) says: the values that matter for the cost AND for the end of the contract - the
rate, the term, the kilometres per year that are included, the price of an extra kilometre, the down payment and the final payment or residual value.

It works on the plain text of the document (``invoice.parse`` calls it for a document that looks like such a contract), understands German, English and Polish, and
only *finds*: a value it is not sure of is left out - the person looks at the form and saves, nothing is booked by itself.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from .invoice_insurance import _DATE, _day, _money

_NUM = r"(\d{1,3}(?:,\d{3})+\.\d{2}|\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:[\u00a0\u202f]\d{3})+,\d{2}|\d{1,3}(?: \d{3})+,\d{2}(?=\s*(?:z[łl]|pln))|\d+,\d{2}|\d+\.\d{2})(?!\d)"  # 1,234.56 | 1.234,56 | 234,56 | 234.56 (the English writing first: 3,000.00 is not 3,00)

KINDS = ("leasing", "finance", "rent")  # the fixed costs that have a contract (entities.CONTRACT_KINDS)
_AMOUNT_AFTER = (
    r"[^\n\d]{0,40}(?:\n[^\n\d]{0,40})?" + _NUM
)  # the label, then (on the same or the next line) the figure with its two decimals
_KM = r"(?<!\d)(\d{1,3}(?:[.,\u00a0\u202f ]\d{3})+|\d{4,6})"

_NO = re.compile(
    r"(?:vertrags-?(?:nummer|nr\.?)|vertrag\s+nr\.?|kontonummer|contract\s+(?:number|no\.?)|agreement\s+(?:number|no\.?)|numer\s+umowy|umowa\s+(?:nr|numer)\.?|nr\s+umowy)\s*[:.]?\s*([A-Z0-9][A-Z0-9/-]{4,24})\b",
    re.I,
)
_START = re.compile(
    r"(?:vertragsbeginn|leasingbeginn|laufzeitbeginn|beginn\s+der\s+laufzeit|mietbeginn|lease\s+start|(?:contract\s+)?start\s+date|commencement\s+date|data\s+(?:rozpocz[ęe]cia|zawarcia|podpisania)(?:\s+umowy)?|pocz[ąa]tek\s+umowy)[^\n\d]{0,20}"
    + _DATE,
    re.I,
)
_END = re.compile(
    r"(?:vertragsende|laufzeitende|ende\s+der\s+laufzeit|leasingende|vertragsablauf|mietende|lease\s+end|(?:contract\s+)?end\s+date|expiry\s+date|data\s+zako[ńn]czenia(?:\s+umowy)?|koniec\s+umowy)[^\n\d]{0,20}"
    + _DATE,
    re.I,
)
_TERM = re.compile(
    r"(?:vertragslaufzeit|laufzeit|mindestlaufzeit|lease\s+term|(?:contract\s+)?term|okres\s+(?:umowy|leasingu|najmu|kredytowania|finansowania|trwania\s+umowy))[^\n\d]{0,25}(\d{1,3})\s*(?:monate|monaten|months?|miesi[ęe]cy|miesi[ąa]ce|m-cy|mies\.?)",
    re.I,
)
_RATES = re.compile(
    r"(?:anzahl\s+(?:der\s+)?(?:monats)?raten|number\s+of\s+(?:monthly\s+)?(?:instal+ments|payments)|liczba\s+rat)[^\n\d]{0,25}(\d{1,3})\b",
    re.I,
)
_PAYMENT = re.compile(
    r"(?:monatliche[rn]?\s+(?:leasing-?)?(?:rate|miete|zahlung)|leasing-?rate(?:\s+monatlich)?|monatsrate|abo-?rate|monthly\s+(?:lease\s+)?(?:payment|rental|rate|fee)|(?:miesi[ęe]czna\s+)?rata\s+(?:leasingowa|najmu|kredytu|po[żz]yczki)(?:\s+miesi[ęe]czna)?|miesi[ęe]czna\s+(?:rata|op[łl]ata|czynsz)|op[łl]ata\s+abonamentowa)"
    + _AMOUNT_AFTER,
    re.I,
)
_KM_YEAR = re.compile(
    r"(?:jahres-?fahrleistung|fahrleistung\s+(?:pro|je)\s+jahr|(?<!gesamt)(?<!gesamt-)(?:j[aä]hrliche\s+)?(?:fahr|lauf)leistung|jahreskilometer|annual\s+mileage|mileage\s+(?:allowance|per\s+year)|roczny\s+limit\s+(?:przebiegu|kilometr[óo]w)|limit\s+(?:roczny\s+)?(?:przebiegu|kilometr[óo]w)|przebieg\s+roczny)[^\n\d]{0,30}"
    + _KM,
    re.I,
)
_KM_UNIT = re.compile(
    _KM + r"\s*(?:km|kilometer|miles?)\s*(?:/\s*(?:jahr|year)|pro\s+jahr|p\.\s?a\.|j[aä]hrlich|per\s+year|a\s+year|rocznie|na\s+rok)", re.I
)
_KM_TOTAL = re.compile(
    r"(?:gesamt-?(?:fahr|lauf)leistung|vertragsleistung|gesamtkilometer|total\s+mileage|ca[łl]kowity\s+limit\s+(?:przebiegu|kilometr[óo]w)|limit\s+ca[łl]kowity)[^\n\d]{0,30}"
    + _KM,
    re.I,
)
_EXCESS = re.compile(
    r"(?:mehr-?kilometer|mehr-?km|excess\s+(?:mileage|km|kilometres)|extra\s+(?:mileage|km|kilometres)|nadwy[żz]ka\s+(?:przebiegu|kilometr[óo]w)|dodatkowy\s+kilometr|koszt\s+(?:dodatkowego\s+)?kilometra)[^\n\d]{0,60}(\d{1,2}(?:[,.]\d{1,4})?)\s*(cent|ct|€|eur|euro|gr|gro[szy]+|z[łl]|pln)",
    re.I,
)
_DOWN = re.compile(
    r"(?:leasing-?sonderzahlung|sonderzahlung|anzahlung|down\s+payment|initial\s+payment|op[łl]ata\s+wst[ęe]pna|wp[łl]ata\s+(?:w[łl]asna|wst[ęe]pna)|pierwsza\s+wp[łl]ata)"
    + _AMOUNT_AFTER,
    re.I,
)
_FINAL = re.compile(
    r"(?:schlussrate|schlusszahlung|abschlussrate|kalkulierter\s+restwert|restwert|balloon\s+payment|final\s+payment|residual\s+value|warto[śs][ćc]\s+(?:ko[ńn]cowa|wykupu|rezydualna)|op[łl]ata\s+ko[ńn]cowa|cena\s+wykupu|rata\s+ko[ńn]cowa)"
    + _AMOUNT_AFTER,
    re.I,
)
_IS = re.compile(
    r"leasing-?(?:vertrag|antrag|angebot|rate)|finanzierungs-?(?:vertrag|angebot)|darlehens-?vertrag|kreditvertrag|mietvertrag|abo-?vertrag|auto-?abo|"
    r"lease\s+(?:agreement|contract|offer)|finance\s+agreement|loan\s+agreement|rental\s+agreement|car\s+subscription|"
    r"umowa\s+(?:leasingu|leasingowa|najmu|wynajmu|kredytu|po[żz]yczki|abonamentu)|leasing\s+operacyjny|wynajem\s+d[łl]ugoterminowy|oferta\s+leasingu",
    re.I,
)


def is_contract(text: str) -> bool:
    """Whether the text is the contract (or the offer, or the letter about the rates) of a leasing, a financing or a rent."""
    return bool(_IS.search(text))


def add_months(iso: str, months: int) -> str:
    """The last day of a term that begins on ``iso`` and runs ``months`` months: 2026-02-01 + 36 -> 2029-01-31 (a shorter month gives its last day)."""
    year, month, day = (int(x) for x in iso.split("-"))
    month0 = month - 1 + months
    year, month = year + month0 // 12, month0 % 12 + 1
    for d in (day, 30, 29, 28):
        try:
            return (date(year, month, d) - timedelta(days=1)).isoformat()
        except ValueError:
            continue
    return iso


def _plain_km(token: str) -> int | None:
    value = int(re.sub(r"\D", "", token))
    return value if 1000 <= value <= 200000 else None


def read(text: str) -> dict:
    """The values of a contract that were found (nothing else is in the result): ``contract_no``, ``start`` / ``end`` (ISO dates; the end is worked out from the
    start and the term when the document names only those), ``months`` (the term), ``every`` (always ``month``) and ``payment`` (the rate), ``lease_km`` (the
    kilometres per year that are included), ``excess_km_price`` (money for one kilometre above), ``down_payment`` and ``final_payment`` (the last rate or the
    residual value)."""
    out: dict = {}
    for m in _NO.finditer(text):  # the first number that looks like one
        if re.search(r"\d", m.group(1)):
            out["contract_no"] = m.group(1)
            break
    start, end = _day(_START.search(text)), _day(_END.search(text))
    months = _TERM.search(text) or _RATES.search(text)
    if months and 1 <= int(months.group(1)) <= 120:
        out["months"] = int(months.group(1))
    if start:
        out["start"] = start
    if end:
        out["end"] = end
    elif start and out.get("months"):
        out["end"] = add_months(start, out["months"])
    m = _PAYMENT.search(text)
    if m:
        out["every"], out["payment"] = "month", _money(m.group(1))
    km = _KM_YEAR.search(text) or _KM_UNIT.search(text)
    if km and _plain_km(km.group(1)):
        out["lease_km"] = _plain_km(km.group(1))
    elif out.get("months"):  # only the kilometres of the whole term are named: a year of them
        total = _KM_TOTAL.search(text)
        if total and _plain_km(total.group(1)):
            out["lease_km"] = round(_plain_km(total.group(1)) * 12 / out["months"])
    m = _EXCESS.search(text)
    if m:
        price = float(m.group(1).replace(",", "."))
        price = price / 100 if m.group(2).lower() in ("cent", "ct") else price
        if 0 < price <= 2:  # money for ONE kilometre
            out["excess_km_price"] = round(price, 4)
    m = _DOWN.search(text)
    if m:
        out["down_payment"] = _money(m.group(1))
    m = _FINAL.search(text)
    if m:
        out["final_payment"] = _money(m.group(1))
    return out
