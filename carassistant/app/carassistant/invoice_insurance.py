"""What a car insurance document says: a policy, a change of the contract or a premium invoice - the values that matter for the cost AND for a later
comparison or a change of the insurer (the period and the notice, the cover and its excess, the no-claims class, the yearly mileage, the premium).

It works on the plain text of the document (``invoice.parse`` calls it for an invoice that looks like insurance), understands German, English and Polish, and only
*finds*: a value it is not sure of is left out - the person looks at the form and saves, nothing is booked by itself. The cover is read from the part of the
document that lists what is insured (a policy also explains every cover it does NOT have, which must not count).
"""

from __future__ import annotations

import re
from datetime import date

EVERY = (  # how often the premium is paid (entities.FIXED_EVERY)
    ("halfyear", r"halbj[aä]hrlich|half[- ]?year|semi[- ]?annual|p[óo][łl]rocznie|p[óo][łl]roczn[aey]"),
    ("quarter", r"viertelj[aä]hrlich|quarterly|kwartalnie|kwartaln[aey]"),
    ("month", r"monatlich|monthly|miesi[ęe]cznie|miesi[ęe]czn[aey]"),
    ("year", r"j[aä]hrlich|yearly|annual|rocznie|roczn[aey]"),
)
_PER_YEAR = {"year": 1, "halfyear": 2, "quarter": 4, "month": 12}
_EVERY_WORD = "|".join(p for _k, p in EVERY)
_NUM = r"(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:[\u00a0\u202f]\d{3})+,\d{2}|\d{1,3}(?: \d{3})+,\d{2}(?=\s*(?:z[łl]|pln))|\d+,\d{2}|\d{1,3}(?:,\d{3})+\.\d{2}|\d+\.\d{2})"  # 1.234,56 | 234,56 | 1,234.56 | 234.56
_DATE = r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})"
_CONTRACT = re.compile(
    r"(?:Vertragsnummer|Versicherungsschein-?(?:nummer|nr\.?)|Policennummer|Policy\s+(?:number|no\.?)|numer\s+polisy|polisa\s+(?:[A-Z]{2}(?:\s*/\s*[A-Z]{2})?\s+)?(?:nr|numer)\.?|nr\s+polisy)\s*[:.]?\s*([A-Z0-9][A-Z0-9/-]{5,24})\b",
    re.I,
)


def _money(token: str) -> float:
    token = re.sub(r"[\s\u00a0\u202f]", "", token)  # 1 234,56 (a Polish amount: a space between the thousands)
    if "," in token and "." in token:
        token = token.replace(".", "").replace(",", ".") if token.rfind(",") > token.rfind(".") else token.replace(",", "")
    elif "," in token:
        token = token.replace(",", ".")
    return float(token)


def _day(match: re.Match | None) -> str | None:
    if not match:
        return None
    try:
        return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
    except ValueError:
        return None


def _every(word: str) -> str | None:
    for key, pattern in EVERY:
        if re.search(pattern, word, re.I):
            return key
    return None


def before(iso: str, months: int) -> str:
    """The day ``months`` before ``iso`` (the last day of a shorter month when there is no such day)."""
    year, month, day = (int(x) for x in iso.split("-"))
    month -= months
    while month < 1:
        month, year = month + 12, year - 1
    for d in (day, 30, 29, 28):
        try:
            return date(year, month, d).isoformat()
        except ValueError:
            continue
    return iso


def is_insurance(text: str) -> bool:
    return bool(
        re.search(
            r"kfz-?versicherung|versicherungsschein|vertragsver[aä]nderung|haftpflicht|kasko|insurance\s+(?:policy|certificate)|"
            r"ubezpieczenie\s+(?:oc|ac|komunikacyjne|samochodowe|pojazdu)|polisa\s+(?:oc|ac|nr|komunikacyjna)|obowi[ąa]zkowe\s+ubezpieczenie|autocasco",
            text,
            re.I,
        )
    )


def _scope(text: str) -> str:
    """The part that lists what is insured and what it costs (between "Versicherungsumfang" and the total): the explanations of the other covers are not in it."""
    start = re.search(
        r"versicherungsumfang|versicherte\s+leistungen|cover(?:age)?\s+(?:details|summary)|zakres\s+ubezpieczenia|ochrona\s+ubezpieczeniowa",
        text,
        re.I,
    )
    body = text[start.start() :] if start else text[:8000]
    end = re.search(
        r"gesamtbeitrag|(?:beitrag|sk[łl]adka)\s+(?:" + _EVERY_WORD + r")|total\s+premium|sk[łl]adka\s+(?:og[óo][łl]em|ca[łl]kowita)",
        body,
        re.I,
    )
    if not end:
        return body[:3000]
    stop = body.find("\n", end.end())  # the line of the total and the one under it (the amount may stand there), no more
    stop = body.find("\n", stop + 1) if stop >= 0 else -1
    return body if stop < 0 else body[:stop]


def read(text: str) -> dict:
    """The values of a car insurance document that were found (nothing else is in the result): ``contract_no``, ``start`` / ``end`` (ISO dates),
    ``every`` and ``payment`` (what is paid each time), ``annual`` (the premium of a whole year), ``cover`` (``liability`` | ``partial`` | ``full``),
    ``deductible_partial`` / ``deductible_full``, ``sf_class`` (the no-claims class), ``class_liability`` / ``class_kasko`` (the type classes), ``annual_km``,
    ``parking``, ``usage``, ``tariff``, ``workshop_tie``, ``protected`` (no-claims protection), ``notice_months`` and ``cancel_by`` (the last day to give notice)."""
    out: dict = {}
    for m in _CONTRACT.finditer(text):  # the first number that looks like one ("Vertragsnummer ab Mai 2026" is not)
        if re.search(r"\d", m.group(1)):
            out["contract_no"] = m.group(1)
            break
    start = _day(
        re.search(
            r"(?:versicherungsbeginn|vertragsbeginn|policy\s+start|data\s+rozpocz[ęe]cia|pocz[ąa]tek\s+ochrony|pocz[ąa]tek\s+ubezpieczenia)(?:\s*\(\s*VB\s*\))?\s*[:.]?\s*"
            + _DATE,
            text,
            re.I,
        )
    )
    end = _day(
        re.search(
            r"(?:versicherungsablauf|vertragsablauf|vertragsende|policy\s+end|expiry|data\s+zako[ńn]czenia|koniec\s+ochrony|koniec\s+ubezpieczenia)\s*[:.]?\s*"
            + _DATE,
            text,
            re.I,
        )
    )
    if start:
        out["start"] = start
    if end:
        out["end"] = end
    # the premium: "Beitrag jährlich (inklusive Versicherungssteuer) 544,80" says it all; otherwise the total of the year and the way it is paid
    paid = re.search(r"(?:beitrag|sk[łl]adka)\s+(" + _EVERY_WORD + r")\b[^\n\d]*" + _NUM, text, re.I)
    total = re.search(r"(?:gesamtbeitrag|sk[łl]adka\s+(?:og[óo][łl]em|ca[łl]kowita))[^\n\d]*(?:\n[^\n\d]*)?" + _NUM, text, re.I)
    way = re.search(r"(?:zahlweise|spos[óo]b\s+p[łl]atno[śs]ci|p[łl]atno[śs][ćc])\s*[:.]?\s*(" + _EVERY_WORD + r")\b", text, re.I)
    if total:
        out["annual"] = _money(total.group(1))
    if paid:
        out["every"], out["payment"] = _every(paid.group(1)), _money(paid.group(2))
        out.setdefault("annual", round(out["payment"] * _PER_YEAR[out["every"]], 2))
    if way and not paid:
        out["every"] = _every(way.group(1))
    if out.get("every") and "payment" not in out and "annual" in out:
        out["payment"] = round(out["annual"] / _PER_YEAR[out["every"]], 2)
    scope = _scope(text)
    covers = [
        ("full", r"vollkasko|fully?\s+comprehensive|autocasco|\bAC\b"),
        ("partial", r"teilkasko|third[- ]party,?\s+fire\s+and\s+theft"),
        ("liability", r"haftpflicht|third[- ]party\s+liability|\bOC\b|odpowiedzialno[śs][ćc]\s+cywiln"),
    ]
    for key, pattern in covers:
        if re.search(pattern, scope, re.I):
            out["cover"] = key
            break
    for key, word in (("deductible_partial", r"teilkasko"), ("deductible_full", r"(?:vollkasko|autocasco|\bAC\b)")):
        m = re.search(
            word
            + r"[^\n]{0,40}?(?:selbstbeteiligung|SB|excess|deductible|udzia[łl]\s+w[łl]asny|franszyza)[^\n\d]{0,20}"
            + r"(\d[\d.]*(?:,\d{2})?)",
            scope,
            re.I,
        )
        if m:
            out[key] = _money(m.group(1) if "," in m.group(1) or "." not in m.group(1) else m.group(1).replace(".", ""))
    # "14 SF 18 343,20": type class, no-claims class, premium of the liability
    m = re.search(r"^\s*(\d{1,2})\s+SF\s*(\d{1,2}|S|M|0|1/2|½)\b", scope, re.I | re.M)
    if m:
        out["class_liability"], out["sf_class"] = int(m.group(1)), m.group(2).upper()
    m = re.search(r"kasko[^\n]*\n(?:[^\n]*\n){0,3}?\s*(\d{1,2})\s+" + _NUM + r"\s*$", scope, re.I | re.M)
    if m:
        out["class_kasko"] = int(m.group(1))
    m = re.search(
        r"(?:fahrleistung|laufleistung|annual\s+mileage|(?:roczny\s+)?przebieg(?:\s+roczny)?)[^\n\d]{0,30}(\d[\d. ]*\d|\d)", text, re.I
    )
    if m and 1000 <= int(re.sub(r"\D", "", m.group(1))) <= 200000:
        out["annual_km"] = int(re.sub(r"\D", "", m.group(1)))
    m = re.search(r"stellplatz\s*(?:\([^)]*\))?\s*([^\n]{3,40})", text, re.I)
    if m:
        out["parking"] = m.group(1).strip()
    m = re.search(r"^\s*nutzung\s+([^\n]{3,60})", text, re.I | re.M)
    if m:
        out["usage"] = m.group(1).strip()
    m = re.search(r"produktlinie\s*\n?\s*([^\n]{2,40})", text, re.I)
    if m:
        out["tariff"] = m.group(1).strip()
    if re.search(r"werkstattbindung", text, re.I):
        out["workshop_tie"] = True
    if re.search(r"nix-passiert|rabattschutz|no[- ]claims\s+protection", text, re.I):
        out["protected"] = True
    m = re.search(
        r"(?:bis\s+sp[aä]testens|sp[aä]testens)\s+(einen|zwei|drei|ein|1|2|3)\s+(?:monat|monate)\s+vor\s+(?:ablauf|ende)|(\d)\s+months?\s+before\s+(?:the\s+)?(?:end|expiry)",
        text,
        re.I,
    )
    if m:
        word = (m.group(1) or m.group(2)).lower()
        out["notice_months"] = {"einen": 1, "ein": 1, "zwei": 2, "drei": 3}.get(word) or int(word)
        if out.get("end"):
            out["cancel_by"] = before(out["end"], out["notice_months"])
    return out
