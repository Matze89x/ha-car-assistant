"""Breakdown and accident: the emergency card, the checklists and what the car needs before the card can be handed out.

This is the engine of the integration *Breakdown & accident* (``plugin.json`` of that package, ``"kind": "emergency"`` and ``"kind": "checklist"`` pages). The
app has the engine, the package has the data and the words - the app shows nothing of it until the integration is installed for a car. Three parts, all about
ONE car:

* **The card** - everything somebody needs when the car stands still or has been in an accident: the car (plate, VIN, kind of energy, tyres), whom to call
  (the entries of the page *contacts* of the package), the emergency numbers of the country and, when the person wants them on it, a medical note. It is made
  from the vehicle pass and the contacts - nothing is typed twice - and handed out as a page, an image (for a lock screen) and a PDF (for the glove box) only
  when what matters is in (``readiness``): a card with holes in it is worse than none.
* **The checklists** - what to do after an accident, in a breakdown, at a fire, with an electric car. They are DATA, not code: one pack per region in the
  ``emergency`` key of the manifest, with its texts in as many languages as the author wrote (English is the fallback) and ``extends`` to build on another
  pack - *Germany* extends *Europe* extends *International*. A new country is a new pack in the package (docs/emergency.md); nothing in the app has to change.
* **The records** - the page *records* (the accident or the breakdown with the other party, the witnesses, the police number and the claim) and the page
  *contacts* (whom to call) are ordinary pages of the integration, written by a person; the settings (region, medical note, note) are its settings.
"""

from __future__ import annotations

import io
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

from . import energy, pagemods, rights

BASE = "world"  # the pack every other one builds on, and what a car without a choice gets when no better fit is known
MEDICAL_MAX = 400  # characters of the medical note
NOTE_MAX = 300  # characters of the free note
PHONE = re.compile(r"[+\d][\d\s()./-]{2,28}")
CONTACTS = "contacts"  # the id of the page of the package that holds the people and companies to call
ROLES = ("person", "breakdown", "insurance", "workshop", "other")


# ------------------------------------------------------------------ the packs of regions


def _raw(mod: dict) -> dict[str, dict]:
    """The packs the package carries (``emergency.regions`` of its manifest, already cleaned by ``addons.clean_emergency``), by id."""
    return {r["id"]: r for r in (mod.get("emergency") or {}).get("regions", []) if isinstance(r, dict) and r.get("id")}


def say(texts: object, lang: str) -> str:
    """A text of a pack in the language of the person: that language, else English, else the first the author wrote."""
    if isinstance(texts, str):
        return texts
    if not isinstance(texts, dict) or not texts:
        return ""
    return str(texts.get(lang) or texts.get(lang.split("-")[0]) or texts.get("en") or next(iter(texts.values())))


def pack(mod: dict, region: str) -> dict:
    """The pack ``region`` with everything it builds on: ``numbers`` by id and ``lists`` by key; what the pack names replaces what it builds on."""
    raw = _raw(mod)
    chain: list[dict] = []
    seen: set[str] = set()
    key: str | None = region if region in raw else (BASE if BASE in raw else next(iter(raw), None))
    while key and key in raw and key not in seen:
        seen.add(key)
        chain.append(raw[key])
        key = raw[key].get("extends")
    numbers: dict[str, dict] = {}
    lists: dict[str, dict] = {}
    for one in reversed(chain):  # the pack at the bottom first: the pack asked for has the last word
        for n in one.get("numbers", []):
            numbers[n["id"]] = n
        for k, v in (one.get("lists") or {}).items():
            lists[k] = v
    first = chain[0] if chain else {}
    return {
        "id": first.get("id", BASE),
        "name": first.get("name"),
        "note": first.get("note"),
        "numbers": list(numbers.values()),
        "lists": lists,
    }


def default_region(mod: dict, language: str) -> str:
    """The pack a car starts with: the pack of the country of the installation (Settings -> System -> Region: Home Assistant knows it, else the language does) when
    the package has one - Germany, Poland -, else Europe. A person who lives elsewhere chooses (one setting of the integration)."""
    from . import countries

    raw = _raw(mod)
    country = countries.current().lower()
    if country in raw:
        wanted = country
    elif country or countries.chosen() == countries.NONE:
        wanted = "eu"  # a country without a pack of its own, or "another country": Europe, whatever the language
    else:
        wanted = {"de": "de", "pl": "pl"}.get(language, "eu")  # no country known at all: the language
    return wanted if wanted in raw else "eu" if "eu" in raw else (BASE if BASE in raw else next(iter(raw), BASE))


# ------------------------------------------------------------------ what the person chose (the settings of the integration)


def settings(conn: sqlite3.Connection, vid: int, mod: dict, language: str) -> dict:
    """``{"region", "medical", "note", "pk"}`` of a car: the settings of the integration (``region`` is ``auto`` until chosen: by the language of the app).
    ``pk`` is the row of the installed integration (the address of its settings page)."""
    row = conn.execute(
        "SELECT id, settings FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ? AND kind = 'integration' ORDER BY id LIMIT 1",
        (vid, mod["addon_id"]),
    ).fetchone()
    try:
        raw = json.loads((row["settings"] if row else "") or "{}")
    except ValueError:
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    region = raw.get("region")
    return {
        "pk": row["id"] if row else None,
        "region": region if region in _raw(mod) else default_region(mod, language),
        "medical": " ".join(str(raw.get("medical") or "").split())[:MEDICAL_MAX],
        "note": "\n".join(" ".join(x.split()) for x in str(raw.get("note") or "").splitlines() if x.strip())[:NOTE_MAX],
    }


# ------------------------------------------------------------------ readiness: what the card needs


def contacts(conn: sqlite3.Connection, vid: int, mod: dict) -> list[dict]:
    """The entries of the page ``contacts``: ``{"role", "name", "phone", "number", "notes"}``, the persons first, then the breakdown service, the insurer, the workshop."""
    rows = []
    for r in pagemods.rows(conn, vid, mod["addon_id"], CONTACTS):
        d = r["data"]
        role = d.get("role") if d.get("role") in ROLES else "other"
        rows.append(
            {
                "role": role,
                "name": str(d.get("name") or "").strip(),
                "phone": str(d.get("phone") or "").strip(),
                "number": str(d.get("number") or "").strip(),
                "notes": str(d.get("notes") or "").strip(),
            }
        )
    return sorted(rows, key=lambda x: ROLES.index(x["role"]))  # (stable: the order of the page decides between equal roles)


def policy_number(conn: sqlite3.Connection, vid: int) -> str:
    """The number of the insurance contract of the fixed costs (when the contact of the insurer has none of its own): nothing is typed twice. Not there for
    who may not see the costs."""
    if not rights.may_now(conn, vid, "costs", "view"):
        return ""
    row = conn.execute(
        "SELECT contract_no FROM fixed_costs WHERE vehicle_id = ? AND cost_kind = 'insurance' AND contract_no IS NOT NULL AND contract_no != '' "
        "ORDER BY (end_date IS NULL OR end_date >= date('now')) DESC, id DESC LIMIT 1",
        (vid,),
    ).fetchone()
    return row["contract_no"] if row else ""


def readiness(conn: sqlite3.Connection, vehicle: sqlite3.Row, mod: dict) -> dict:
    """What the card needs before it is handed out. ``items``: ``{"key", "ok", "required", "where"}`` - ``where`` is ``edit`` (the vehicle pass) or ``contacts``;
    ``ok`` is True when every REQUIRED item is in (the plate, the VIN, a person to tell and the insurer with a phone number); the others (the breakdown
    service, a medical note) are recommended and never keep the card back."""
    rows = contacts(conn, vehicle["id"], mod)

    def has(role: str, phone: bool = False) -> bool:
        return any(r["role"] == role and (not phone or PHONE.fullmatch(r["phone"])) for r in rows)

    items = [
        {"key": "plate", "ok": bool((vehicle["plate"] or "").strip()), "required": True, "where": "edit"},
        {"key": "vin", "ok": bool((vehicle["vin"] or "").strip()), "required": True, "where": "edit"},
        {"key": "person", "ok": has("person", True), "required": True, "where": "contacts"},
        {"key": "insurance", "ok": has("insurance", True), "required": True, "where": "contacts"},
        {"key": "breakdown", "ok": has("breakdown", True), "required": False, "where": "contacts"},
    ]
    return {
        "ok": all(i["ok"] for i in items if i["required"]),
        "items": items,
        "missing": [i for i in items if i["required"] and not i["ok"]],
    }


# ------------------------------------------------------------------ the card


def _tyres(conn: sqlite3.Connection, vid: int) -> str:
    if not rights.may_now(conn, vid, "tires", "view"):
        return ""
    row = conn.execute(
        "SELECT size, rear_size FROM tires WHERE vehicle_id = ? AND mounted = 1 AND size IS NOT NULL AND size != '' ORDER BY id DESC LIMIT 1",
        (vid,),
    ).fetchone()
    if not row:
        return ""
    return f"{row['size']} / {row['rear_size']}" if row["rear_size"] and row["rear_size"] != row["size"] else row["size"]


def card(conn: sqlite3.Connection, vehicle: sqlite3.Row, mod: dict, t, lang: str, today: date | None = None) -> dict:
    """The card as plain data (the page, the image and the PDF are all made from it): ``plate``, ``name``, ``car`` (make, model, year, colour), ``vin``, ``energy``,
    ``tyres``, ``rows`` (``{"role", "title", "items": [{"name", "phone", "number", "notes"}]}`` - the persons first), ``numbers`` (``{"label", "number"}`` of the
    region), ``medical``, ``note``, ``region`` and ``updated``."""
    vid = vehicle["id"]
    chosen = settings(conn, vid, mod, lang)
    region = pack(mod, chosen["region"])
    contact_rows = contacts(conn, vid, mod)
    policy = policy_number(conn, vid)
    sections = []
    for role in ROLES:
        items = [
            {"name": r["name"], "phone": r["phone"], "number": r["number"] or (policy if role == "insurance" else ""), "notes": r["notes"]}
            for r in contact_rows
            if r["role"] == role
        ]
        if items:
            sections.append({"role": role, "title": t(f"em.sec.{role}"), "items": items})
    fuels = [t(f"fuel_type.{k['fuel']}") for k in energy.kinds(vehicle)]
    energy_text = " + ".join(fuels)
    if energy.electric_kind(vehicle):
        energy_text += " · " + t("em.high_voltage")
    return {
        "plate": (vehicle["plate"] or "").strip(),
        "name": vehicle["name"],
        "car": " · ".join(str(x) for x in (vehicle["make"], vehicle["model"], vehicle["year"], vehicle["color"]) if x),
        "vin": (vehicle["vin"] or "").strip(),
        "energy": energy_text,
        "tyres": _tyres(conn, vid),
        "rows": sections,
        "numbers": [{"label": say(n.get("label"), lang), "number": str(n.get("number", ""))} for n in region["numbers"]],
        "medical": chosen["medical"],
        "note": chosen["note"],
        "region": say(region["name"], lang),
        "updated": (today or date.today()).isoformat(),
    }


def tel(number: str) -> str:
    """The value of a ``tel:`` link: digits and a leading plus only."""
    return re.sub(r"[^\d+]", "", number or "")


# ------------------------------------------------------------------ the checklists


def checklists(conn: sqlite3.Connection, vehicle: sqlite3.Row, mod: dict, lang: str) -> list[dict]:
    """The lists of the pack of this car in the language of the person: ``{"key", "title", "steps": [text, ...]}``. One that is only for electric cars
    (``"only": "electric"``) is left out for a car that cannot be charged."""
    region = pack(mod, settings(conn, vehicle["id"], mod, lang)["region"])
    out = []
    order = ("accident", "breakdown", "fire", "electric")
    for key in sorted(region["lists"], key=lambda k: (order.index(k) if k in order else len(order), k)):
        one = region["lists"][key]
        if one.get("only") == "electric" and not energy.electric_kind(vehicle):
            continue
        out.append({"key": key, "title": say(one.get("title"), lang), "steps": [say(s, lang) for s in one.get("steps", [])]})
    return out


# ------------------------------------------------------------------ the image and the PDF


W, H = 1080, 1620  # the image: a phone screen's shape, big letters (it is read in a hurry)
RED, INK, MUTED, PAPER, LINE = (226, 0, 26), (24, 26, 32), (96, 100, 112), (255, 255, 255), (222, 224, 230)


def _font(size: int):
    from PIL import ImageFont

    return ImageFont.load_default(size)


def _wrap(draw, text: str, font, width: int) -> list[str]:
    lines: list[str] = []
    for para in str(text).split("\n"):
        words, line = para.split(), ""
        for word in words:
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=font) <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def png(c: dict, t) -> bytes:
    """The card as an image (a lock screen, a photo album, a wallet app that takes pictures). Pillow only; the letters are the default font of Pillow."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 190), fill=RED)
    d.text((60, 36), t("em.card_title").upper(), font=_font(44), fill=PAPER)
    d.text((60, 100), c["plate"] or c["name"], font=_font(72), fill=PAPER)
    y = 230
    pad = 60
    inner = W - 2 * pad

    def put(text: str, size: int, fill=INK, gap: int = 10, width: int = inner, x: int = pad) -> None:
        nonlocal y
        font = _font(size)
        for line in _wrap(d, text, font, width):
            d.text((x, y), line, font=font, fill=fill)
            y += int(size * 1.28)
        y += gap

    def head(text: str) -> None:
        nonlocal y
        y += 10
        d.text((pad, y), text.upper(), font=_font(28), fill=RED)
        y += 40
        d.line((pad, y - 6, W - pad, y - 6), fill=LINE, width=2)
        y += 6

    put(c["name"] + (f" · {c['car']}" if c["car"] else ""), 40, gap=6)
    if c["vin"]:
        put(f"{t('em.vin')}: {c['vin']}", 34, MUTED, gap=4)
    put(c["energy"], 34, MUTED, gap=4)
    if c["tyres"]:
        put(f"{t('em.tyres')}: {c['tyres']}", 34, MUTED, gap=4)
    for sec in c["rows"]:
        head(sec["title"])
        for it in sec["items"]:
            put(it["name"] + (f"  {it['phone']}" if it["phone"] else ""), 44, gap=2)
            extra = " · ".join(x for x in (it["number"], it["notes"]) if x)
            if extra:
                put(extra, 32, MUTED, gap=8)
    head(t("em.numbers") + " · " + c["region"])
    for n in c["numbers"]:
        put(f"{n['number']}   {n['label']}", 36, gap=4)
    if c["medical"]:
        head(t("em.medical"))
        put(c["medical"], 36, gap=4)
    if c["note"]:
        head(t("em.note"))
        put(c["note"], 34, gap=4)
    d.text((pad, H - 70), f"Car Assistant · {c['updated']}", font=_font(26), fill=MUTED)
    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


def pdf(c: dict, t) -> bytes:
    """The card as ONE page for the glove box (fpdf2; a system font when there is one, else the core font with Latin-1 letters)."""
    from fpdf import FPDF

    from . import trips

    doc = FPDF(format="A4")
    doc.set_auto_page_break(auto=True, margin=14)
    doc.add_page()
    regular = next((p for p in trips._FONT_CANDIDATES if Path(p).exists()), None)
    if regular:
        doc.add_font("body", "", regular)
        family = "body"

        def clean(text: str) -> str:
            return text

    else:
        family = "Helvetica"

        def clean(text: str) -> str:
            return text.encode("latin-1", "replace").decode("latin-1")

    doc.set_fill_color(*RED)
    doc.rect(0, 0, 210, 34, "F")
    doc.set_text_color(255, 255, 255)
    doc.set_font(family, size=11)
    doc.set_xy(14, 8)
    doc.cell(0, 6, clean(t("em.card_title").upper()), new_x="LMARGIN", new_y="NEXT")
    doc.set_font(family, size=26)
    doc.set_x(14)
    doc.cell(0, 14, clean(c["plate"] or c["name"]), new_x="LMARGIN", new_y="NEXT")
    doc.set_text_color(*INK)
    doc.set_y(40)

    def line(text: str, size: float, grey: bool = False) -> None:
        doc.set_font(family, size=size)
        doc.set_text_color(*(MUTED if grey else INK))
        doc.set_x(14)
        doc.multi_cell(182, size * 0.5, clean(text), new_x="LMARGIN", new_y="NEXT")

    def head(text: str) -> None:
        doc.ln(3)
        doc.set_font(family, size=9)
        doc.set_text_color(*RED)
        doc.set_x(14)
        doc.cell(0, 5, clean(text.upper()), new_x="LMARGIN", new_y="NEXT")
        doc.set_draw_color(*LINE)
        doc.line(14, doc.get_y(), 196, doc.get_y())
        doc.ln(1.5)

    line(c["name"] + (f" · {c['car']}" if c["car"] else ""), 13)
    if c["vin"]:
        line(f"{t('em.vin')}: {c['vin']}", 10.5, True)
    line(c["energy"], 10.5, True)
    if c["tyres"]:
        line(f"{t('em.tyres')}: {c['tyres']}", 10.5, True)
    for sec in c["rows"]:
        head(sec["title"])
        for it in sec["items"]:
            line(it["name"] + (f"   {it['phone']}" if it["phone"] else ""), 13)
            extra = " · ".join(x for x in (it["number"], it["notes"]) if x)
            if extra:
                line(extra, 10, True)
    head(t("em.numbers") + " · " + c["region"])
    for n in c["numbers"]:
        line(f"{n['number']}   {n['label']}", 11)
    if c["medical"]:
        head(t("em.medical"))
        line(c["medical"], 11)
    if c["note"]:
        head(t("em.note"))
        line(c["note"], 10.5)
    doc.set_y(-16)
    doc.set_font(family, size=8)
    doc.set_text_color(*MUTED)
    doc.cell(0, 5, clean(f"Car Assistant · {c['updated']}"))
    return bytes(doc.output())
