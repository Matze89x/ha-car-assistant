"""Invoices and the cost entries: what the form of a new entry is filled with when an invoice is booked, and the link between the two.

An invoice is a document of the category ``invoice`` (documents.py of the pages: ``web.py``) that has been read (``invoice.py``). It goes through three
steps, each its own page: 1. *What was read?* - everything the reading found, to look at (no input fields: ``invoice_web.invoice_page``); 2. *In which
category should it be saved?* - one place out of the entries and the fixed costs (``categories``, ``choice_of``); 3. the ordinary form of that entry, filled
in from what the reading found (``prefill``) - ALL its fields, the empty ones too, like when an entry is edited; the person checks and changes them and saves,
and the paper is then deleted (``finish``): it was only READ. Nothing is booked without that save, and every step can be cancelled (the paper is thrown away).
"""

from __future__ import annotations

import json
import sqlite3

from . import docfiles, entities, invoice, invoice_contract, odometer_scan, units

TABLE_OF = {"service": "service", "mods": "mods", "parts": "parts", "fixed": "fixed_costs", "fuel": "fuel"}  # entity key -> table
KEY_OF = {table: key for key, table in TABLE_OF.items()}
_LEAD = {  # the columns that say when and what an entry is, to show a booked invoice's entry
    "service": ("date", "title"),
    "mods": ("date", "title"),
    "parts": ("date", "name"),
    "fixed_costs": ("start_date", "title"),
    "fuel": ("date", "station"),
}


def document(conn: sqlite3.Connection, vid: int, doc_id: int) -> sqlite3.Row | None:
    """An invoice of this car (None for another car's, or for a document of another category)."""
    return conn.execute("SELECT * FROM documents WHERE id = ? AND vehicle_id = ? AND category = 'invoice'", (doc_id, vid)).fetchone()


def extract_of(doc: sqlite3.Row) -> dict:
    try:
        got = json.loads(doc["extract"] or "{}")
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


# How often a kind of fixed cost is usually paid: the form of the third step starts with it when the paper did not say (the person chose the kind in the second step)
USUAL_EVERY = {"leasing": "month", "finance": "month", "rent": "month", "insurance": "year", "tax": "year"}


def finish(conn: sqlite3.Connection, vid: int, doc_id: int, table: str) -> bool:
    """The entry ``table`` was saved from this paper: the paper was only READ, so it goes now - its file (and its place in the explorer) and its row. Whoever wants
    to keep it puts it into the Documents himself. False for a paper that is not there or a table that has no papers."""
    doc = document(conn, vid, doc_id)
    if doc is None or table not in KEY_OF:
        return False
    docfiles.drop(conn, vid, doc)
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    return True


def unlink(conn: sqlite3.Connection, vid: int, doc_id: int) -> None:
    conn.execute("UPDATE documents SET booked_table = NULL, booked_id = NULL WHERE id = ? AND vehicle_id = ?", (doc_id, vid))


def booked(conn: sqlite3.Connection, vid: int, docs) -> dict[int, dict]:
    """For the invoices among ``docs`` that are booked and whose entry still exists: ``{doc id: {key, row, day, title}}``."""
    out: dict[int, dict] = {}
    for d in docs:
        table = d["booked_table"]
        if table not in _LEAD or d["booked_id"] is None:
            continue
        day, name = _LEAD[table]
        row = conn.execute(
            f"SELECT {day} AS day, {name} AS name FROM {table} WHERE id = ? AND vehicle_id = ?", (d["booked_id"], vid)
        ).fetchone()
        if row is not None:
            out[d["id"]] = {"key": KEY_OF[table], "row": d["booked_id"], "day": row["day"], "title": row["name"] or ""}
    return out


def sums(conn: sqlite3.Connection, vid: int) -> dict:
    """How many invoices wait to be booked and what they come to (an entry that was deleted does not count as booked)."""
    docs = conn.execute(
        "SELECT id, amount, booked_table, booked_id FROM documents WHERE vehicle_id = ? AND category = 'invoice'", (vid,)
    ).fetchall()
    done = booked(conn, vid, docs)
    open_ = [d for d in docs if d["id"] not in done]
    return {"total": len(docs), "open": len(open_), "open_amount": round(sum(d["amount"] or 0 for d in open_), 2)}


def waiting(conn: sqlite3.Connection, vid: int, limit: int = 5) -> dict:
    """What the page of the fixed costs shows of the invoices (it is also where they are uploaded): the newest ``limit`` that wait to be booked, with what was
    read from each, and the counts (``sums``) behind the link to all of them."""
    docs = conn.execute(
        "SELECT * FROM documents WHERE vehicle_id = ? AND category = 'invoice' ORDER BY COALESCE(doc_date, substr(created_at, 1, 10)) DESC, id DESC",
        (vid,),
    ).fetchall()
    done = booked(conn, vid, docs)
    open_ = [d for d in docs if d["id"] not in done][:limit]
    return {"docs": open_, "extracts": {d["id"]: extract_of(d) for d in open_}, "sums": sums(conn, vid)}


def _insurance_form(ins: dict, vendor: str, u: units.Units) -> dict[str, str]:
    """The fields of an insurance among the fixed costs (migration 84), as text for the form, from what the policy said (invoice_insurance.read)."""
    form: dict[str, str] = {"provider": vendor}
    if ins.get("start"):  # the first payment is due when the contract begins; without a start the date of the document stays
        form["start_date"] = ins["start"]
    for name in ("contract_no", "cover", "sf_class", "tariff", "parking", "usage"):
        form[name] = str(ins.get(name) or "")
    for name in ("deductible_partial", "deductible_full"):
        if ins.get(name) is not None:
            form[name] = f"{ins[name]:.2f}"
    if ins.get("annual_km"):
        form["annual_km"] = str(round(u.d(ins["annual_km"])))
    form["contract_end"] = ins.get("end") or ""
    if ins.get("notice_months"):
        form["notice_months"] = str(ins["notice_months"])
    for name in ("workshop_tie", "protected"):
        if ins.get(name):
            form[name] = "1"
    return form


def _contract_form(con: dict, vendor: str, u: units.Units) -> dict[str, str]:
    """The fields of a leasing, a financing or a rent among the fixed costs (migration 85), as text for the form, from what the contract said (invoice_contract.read)."""
    form: dict[str, str] = {"lessor": vendor, "lease_no": str(con.get("contract_no") or ""), "lease_end": con.get("end") or ""}
    if con.get("start"):  # the first rate is due when the contract begins; without a start the date of the document stays
        form["start_date"] = con["start"]
    if con.get("end"):
        form["end_date"] = con["end"]  # the last rate is paid by the end of the contract
    if con.get("lease_km"):
        form["lease_km"] = str(round(u.d(con["lease_km"])))
    for name in ("excess_km_price", "down_payment", "final_payment"):
        if con.get(name) is not None:
            form[name] = f"{con[name]:.2f}"
    return form


def prefill(
    key: str, extract: dict, doc: sqlite3.Row, u: units.Units, base: str, last_km: int | None, t, fixed_kind: str = ""
) -> dict[str, str]:
    """The fields of a new entry of kind ``key`` as text for the form (typed in the units shown), from what the reading found. Fields nothing was found
    for are left out: an empty form field says nothing is claimed. ``fixed_kind``: the kind of fixed cost the person chose in the second step (else the
    one the reading suggests)."""
    form: dict[str, str] = {}
    day = extract.get("date") or doc["doc_date"]
    if day:
        form["date" if key != "fixed" else "start_date"] = day
    km = extract.get("odometer")
    if key in ("service", "mods", "fuel") and km and odometer_scan.plausible(km, last_km):
        form["odometer_km"] = str(round(u.d(km)))
    vendor = extract.get("vendor") or ""
    amount = extract.get("amount") if extract.get("amount") is not None else doc["amount"]
    cost = f"{amount:.2f}" if amount else ""
    work = t(f"inv.w.{extract['work']}") if extract.get("work") else ""
    note = t("inv.note", n=extract["number"]) if extract.get("number") and not (extract.get("insurance") or extract.get("contract")) else ""
    # (the number of a policy or a contract is its contract number: it has a field of its own and is no invoice number)
    if key == "service":
        form.update(title=work or vendor, workshop=vendor, cost=cost)
    elif key == "mods":
        form.update(title=work or vendor, cost=cost)
    elif key == "parts":
        form.update(name=work or vendor, shop=vendor, cost=cost)
    elif key == "fixed":
        kind = next((k for k in (fixed_kind, extract.get("fixed_kind")) if k in entities.FIXED_KINDS), "other")
        form.update(
            title=" ".join(x for x in (t(f"cost_kind.{kind}"), vendor) if x),
            cost_kind=kind,
            cost=cost,
            every=_said_every(extract) or USUAL_EVERY.get(kind, "once"),
        )
        if kind in entities.END_KINDS:
            form["remind"] = "1"  # on at first, like a contract typed by hand (the form shows the switch as this says)
        if kind == "insurance":
            form.update(_insurance_form(extract.get("insurance") or {}, vendor, u))
        elif kind in invoice_contract.KINDS:
            form.update(_contract_form(extract.get("contract") or {}, vendor, u))
    elif key == "fuel":
        pump = extract.get("fuel") or {}
        if pump.get("amount") is not None:
            form["amount"] = f"{u.v(pump['amount'], base):.2f}"
        if pump.get("price_per_unit") is not None:
            form["price_per_unit"] = f"{u.price_vol(pump['price_per_unit'], base):.3f}"
        total = pump.get("price_total") if pump.get("price_total") is not None else amount
        if total:
            form["price_total"] = f"{total:.2f}"
        form["station"] = pump.get("station") or vendor
        form["notes"] = pump.get("notes") or ""
    if note and key != "fuel":
        form["notes"] = note
    elif note:
        form["notes"] = " · ".join(x for x in (form.get("notes"), note) if x)
    return {k: v for k, v in form.items() if v}


def _said_every(extract: dict) -> str | None:
    """How often it is paid, when the paper said so (a monthly rate, a yearly premium); the reading says "once" when it found nothing."""
    return extract["every"] if extract.get("every") not in (None, "", "once") else None


def prefill_marks(form: dict[str, str], extract: dict) -> dict[str, str]:
    """The class that frames a field of the third step as read from the paper (static/pc-core.css, ``.scan-hit``): every field ``prefill`` filled, except the
    ones that were not read - the kind the person chose (it is locked), the reminder of the contract's end and how often it is paid while the paper did not say. The total stands in yellow while
    it is only the biggest figure of the page (the first step said so): the person is asked to compare it."""
    skip = {"cost_kind", "remind"} | (set() if _said_every(extract) else {"every"})
    unsure = bool(extract.get("guess"))
    return {
        name: "scan-hit scan-unsure" if (unsure and name in ("cost", "price_total")) else "scan-hit" for name in form if name not in skip
    }


def categories(conn: sqlite3.Connection, vid: int, extract: dict) -> dict:
    """The places a paper can be saved in (the second step): ``once`` - the entries of the functions that are on - and ``fixed`` - every kind of fixed cost - and
    ``suggested``: the one the words on the paper point to (``"service"``, ``"fixed:leasing"``), None when it said nothing."""
    open_kinds = kinds_open(conn, vid)
    once = [k for k in invoice.KINDS if k != "fixed" and k in open_kinds]
    fixed = list(entities.FIXED_KINDS) if "fixed" in open_kinds else []
    kind = extract.get("kind")
    if kind == "fixed":
        suggested = "fixed:" + (extract["fixed_kind"] if extract.get("fixed_kind") in entities.FIXED_KINDS else "other")
    else:
        suggested = kind
    return {"once": once, "fixed": fixed, "suggested": suggested if suggested in (*once, *("fixed:" + k for k in fixed)) else None}


def choice_of(conn: sqlite3.Connection, vid: int, raw: str) -> tuple[str, str] | None:
    """What a radio button of the second step says -> (the key of the entry, the kind of fixed cost or ""); None for anything that is not offered."""
    offered = categories(conn, vid, {})
    if raw in offered["once"]:
        return raw, ""
    kind = raw.removeprefix("fixed:") if raw.startswith("fixed:") else ""
    return ("fixed", kind) if kind and kind in offered["fixed"] else None


def kinds_open(conn: sqlite3.Connection, vid: int) -> list[str]:
    """The kinds an invoice can be booked as on this car: the entries whose function is not switched off."""
    from . import modules

    off = modules.disabled(conn, vid)
    return [k for k in invoice.KINDS if (k if k != "fixed" else "report") not in off]
