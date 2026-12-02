"""Import a diagnostic log into the pages of an integration that offers it (the *Coding* integration: control units, sub-units, readings, history).

Nothing here talks to a car: a person puts a FILE that a diagnostic program wrote into the window (a scan log, a log of changes), the app finds out by the
CONTENT what kind of file it is (the person never says), the file is read into a neutral ``Log`` (units, sub-units, changes), and ``run`` writes it into the
pages of the integration - or only counts what it would write (``dry``), which is what the window shows before the person says yes. One function does both,
so what was shown is what is done. A file no reader knows is not an error to hide: the window offers a prepared note for the project (``shape`` blanks every
number and name of the first lines first), so the next reader can be written from it.

Rules of the import (the same for every reader):

* a control unit that is already saved is **completed, never emptied**: the name stays, the original (factory) coding stays, notes and the access code
  stay; the technical facts (part numbers, serial, data set, shop code) follow the NEWER reading;
* a coding that differs from the saved one becomes the new coding and a line in the history (dated like the reading);
* nothing is deleted, nothing is entered twice (a reading of the same day and mileage, a history line with the same day, unit, change and time are known);
* a control unit that did not answer is listed, not saved;
* the vehicle number of the log is only compared with the car (a warning), never stored.

The first reader was checked with German logs of a diagnostic program; its English labels follow the usual wording and are read the same way.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date

from . import pagemods

logger = logging.getLogger(__name__)

MAX_BYTES = 6 * 1024 * 1024  # an auto-scan log is a few hundred kilobytes; the change log of years of work is less than a megabyte
MAX_UNITS = 200
MAX_CHANGES = 3000

# What a package may offer (``"import": ["logs"]`` in its plugin.json): ONE id, ``logs`` - "the diagnostic logs the app can read". Which readers there are is the
# app's business (``FORMATS``): a new format reaches every package that offers ``logs`` with the next version of the app, nothing to update there.
IMPORTERS = {"logs": {"icon": "upload"}}


class FileError(ValueError):
    """The file cannot be used; ``args[0]`` is the i18n key of the reason."""


class NotRecognised(FileError):
    """No reader knows this file (``ci.err_unknown``): the window offers a prepared note instead of a plain error."""

    def __init__(self) -> None:
        super().__init__("ci.err_unknown")


@dataclass
class Sub:
    name: str
    sw: str = ""
    hw: str = ""
    component: str = ""
    serial: str = ""
    coding: str = ""


@dataclass
class Unit:
    addr: str
    name: str
    ident: str = ""  # the short code of the control unit in the program (J519)
    label: str = ""
    component: str = ""
    sw: str = ""
    hw: str = ""
    revision: str = ""
    serial: str = ""
    coding: str = ""
    shop_code: str = ""
    dataset: str = ""
    rod: str = ""
    vcid: str = ""
    cvn: str = ""
    reachable: bool = True
    answered: bool = False
    subs: list[Sub] = field(default_factory=list)
    faults: list[str] = field(default_factory=list)


@dataclass
class Change:
    addr: str
    part: str
    what: str  # "coding" | "adaptation" | "cleared"
    channel: str
    old: str
    new: str
    day: str  # ISO date of the change ("" = the day of the scan the line came from)
    time: str = ""
    shop: str = ""


@dataclass
class Log:
    kind: str  # "scan" | "changes"
    tool: str = ""
    date: str = ""
    odometer: str = ""
    battery: str = ""
    vin: str = ""
    units: list[Unit] = field(default_factory=list)
    changes: list[Change] = field(default_factory=list)


# ------------------------------------------------------------------ reading a scan log / a log of changes (text)

_MONTHS = {
    **{
        m: i
        for i, m in enumerate(
            ["januar", "februar", "märz", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "dezember"], 1
        )
    },
    **{
        m: i
        for i, m in enumerate(
            ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1
        )
    },
    "maerz": 3,
    "mär": 3,
    "mrz": 3,
    "okt": 10,
    "dez": 12,
    **{m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)},
}
_STAMP = re.compile(r"[^\W\d_]+,\s*(\d{1,2}),\s*([^\W\d_]+),\s*(\d{4}),\s*(\d{1,2}:\d{2}:\d{2})")
_UNIT = re.compile(r"^(?:Adresse|Address)\s+([0-9A-Fa-f]{2,4}):\s*(.*)$")
_DASHES = re.compile(r"^-{20,}\s*$")
_END = re.compile(r"^Ende-|^End-")
_LABELS = re.compile(r"\s+(?:Labeldatei|Label file|Labels?)\s*:\s*(.*)$", re.I)
_PART = re.compile(r"(?:Teilenummer|Part\s*No\.?)\s*SW:\s*(.*?)\s+HW:\s*(.*?)\s*(?:(?:Labeldatei|Label file|Labels?):.*)?$", re.I)
_SUBSYSTEM = re.compile(r"^\s*(?:Subsystem|Sub-?system)\s+\d+\s*-\s*(.*)$", re.I)
_TITLE = re.compile(r"^\s{2,}(\S.*?):\s*$")
_FAULTS = re.compile(r"^\d+\s+(?:Fehler(?:codes?)?\s+gefunden|Fault(?:\s+Codes?|\(s\))?\s+Found)", re.I)
_FAULT = re.compile(r"^(\d{4,8})\s+-\s+(.*?)\s*$")
_FOUND = re.compile(r"^(?:Kein\(e\)\s+Fehlercode|No\s+Fault\s+Code)", re.I)
_PAIRS = re.compile(r"(Revision|Seriennummer|Serial number|CVN)\s*:", re.I)
_UNREACHABLE = re.compile(r"^(?:nicht erreichbar|Cannot be reached|No response|Not responding)", re.I)
_CODING_LINE = re.compile(r"^\s*(?:Codierung|Coding)\s*:\s*(\S.*)?$", re.I)
_HEX = re.compile(r"^[0-9A-F]+$")
_KEYS = {
    "teilenummer sw",
    "part no sw",
    "part no. sw",
    "bauteil",
    "component",
    "revision",
    "seriennummer",
    "serial number",
    "codierung",
    "coding",
    "betriebsnr.",
    "betriebsnr",
    "shop #",
    "asam datensatz",
    "asam dataset",
    "rod",
    "vcid",
    "vinid",
    "gvl",
    "cvn",
    "readiness",
}
_CHANGE_CODING = re.compile(
    r"^(?:Adresse|Address)\s+([0-9A-Fa-f]{2,4}),(.*?),((?:umcodiert|recoded|coded)[^,]*),(?:von|from),(.*?),(?:auf|to),(.*?)(?:,(.*))?$",
    re.I,
)
_CHANGE_ADAPT = re.compile(
    r"^(?:Adresse|Address)\s+([0-9A-Fa-f]{2,4}),(.*?),(?:Anpassungskanal|Adaptation(?:\s+channel)?)\s+(.*),(?:geändert von|changed from),(.*?),(?:auf|to),(.*?)(?:,(.*))?$",
    re.I,
)
_CLEARED = re.compile(r"^(?:Fehlercodes gelöscht|Fault codes? cleared)", re.I)
_SHOP = re.compile(r"^\(([0-9/ ]{3,40})\)")


def _text(raw: bytes) -> str:
    """The text of a file: UTF-8 (with or without a mark), UTF-16 with its mark, or the Windows code page the programs write. A binary file (a picture, a
    PDF, an archive: zero bytes in it) is not text - no reader is asked about it."""
    if len(raw) > MAX_BYTES:
        raise FileError("ci.err_size")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = raw.decode("utf-16")
        except UnicodeDecodeError:
            raise NotRecognised from None
    else:
        raw = raw.removeprefix(b"\xef\xbb\xbf")
        if b"\x00" in raw[:8192]:
            raise NotRecognised
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", "replace")  # what the program writes
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _stamp(match: re.Match | None) -> tuple[str, str]:
    """``(ISO date, time)`` of a stamp like ``Saturday,09,May,2020,16:34:47`` - empty when it is not a date."""
    if not match:
        return "", ""
    month = _MONTHS.get(match.group(2).lower())
    try:
        return date(int(match.group(3)), month or 0, int(match.group(1))).isoformat(), match.group(4)
    except (ValueError, TypeError):
        return "", ""


def _one(line: str) -> str:
    return " ".join(line.split())


def _pairs(line: str) -> dict[str, str]:
    """``Revision: X    Seriennummer: Y CVN: Z`` -> the values by the name of what they are."""
    parts = _PAIRS.split(line)
    out: dict[str, str] = {}
    for i in range(1, len(parts) - 1, 2):
        key = parts[i].lower()
        key = {"serial number": "seriennummer"}.get(key, key)
        out[key] = _one(parts[i + 1])
    return out


def _coding_value(raw: str) -> tuple[str, str]:
    """``(hex, as shown)``: the coding as bytes (upper case, whole bytes); an odd number of digits (a decimal short coding) is not bytes - then only the text."""
    shown = (raw or "").split()[0] if (raw or "").split() else ""
    hexed = shown.upper()
    if hexed and _HEX.match(hexed) and len(hexed) % 2 == 0:
        return hexed, shown
    return "", shown


def _fill(target: Unit | Sub, line: str) -> None:
    """One indented line of a block into the control unit or sub-unit it describes."""
    stripped = line.strip()
    m = _PART.search(stripped.split(" - ", 1)[1] if _SUBSYSTEM.match(line) and " - " in stripped else stripped)
    if m:
        target.sw, target.hw = (_one(x) if _one(x).strip("-") else "" for x in m.groups())
        return
    key, _, rest = stripped.partition(":")
    key = key.strip().lower()
    if key in ("bauteil", "component"):
        target.component = _one(rest)
    elif key in ("seriennummer", "serial number"):
        target.serial = _one(rest) if _one(rest).strip("-") else ""
    elif key in ("revision",) and isinstance(target, Unit):
        pairs = _pairs(stripped)
        target.revision = pairs.get("revision", "")
        target.serial = pairs.get("seriennummer", target.serial)
        target.cvn = pairs.get("cvn", "")
    elif key in ("codierung", "coding"):
        target.coding = _coding_value(rest)[1]
    elif isinstance(target, Unit):
        if key in ("betriebsnr.", "betriebsnr", "shop #", "shop"):
            target.shop_code = _one(rest)
        elif key in ("asam datensatz", "asam dataset"):
            target.dataset = _one(rest)
        elif key == "rod":
            target.rod = _one(rest)
        elif key == "vcid":
            target.vcid = _one(rest)
        elif key == "cvn":
            target.cvn = _one(rest)


def _head(rest: str) -> tuple[str, str, str]:
    """``Zentralelektrik (J519)       Labeldatei:. DRV\\09K-xxx.clb`` -> (name, short code, label file)."""
    label = ""
    m = _LABELS.search(rest)
    if m:
        rest, label = rest[: m.start()], m.group(1)
        label = label.lstrip(".|* ").strip()
        label = label if label.lower().endswith(".clb") else ""
    rest = rest.strip()
    ident = ""
    m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", rest)
    if m:
        rest, ident = m.group(1), m.group(2)
    return _one(rest), ident.strip(), label


def _unit(addr: str, rest: str, lines: list[str]) -> Unit:
    name, ident, label = _head(rest)
    unit = Unit(addr=addr.upper(), name=name or addr.upper(), ident=ident, label=label)
    target: Unit | Sub = unit
    title = ""
    n = len(lines)
    i = 0
    while i < n:
        line = lines[i]
        i += 1
        if not line.strip():
            target = unit  # a sub-unit ends with an empty line
            continue
        if _UNREACHABLE.match(line.strip()):
            unit.reachable = False
            continue
        if _FAULTS.match(line):
            i = _faults(unit, lines, i)
            continue
        if _FOUND.match(line):
            continue
        if _SUBSYSTEM.match(line):
            target = Sub(name=title or f"{len(unit.subs) + 1}")
            unit.subs.append(target)
            _fill(target, line)
            title = ""
            continue
        tm = _TITLE.match(line)
        if (
            tm and tm.group(1).split(":", 1)[0].strip().lower() not in _KEYS
        ):  # "   Wiper motor control unit: " names the sub-unit that follows
            title = _one(tm.group(1))
            continue
        _fill(target, line)
    unit.answered = bool(unit.sw or unit.hw or unit.component or unit.coding or unit.revision or unit.dataset)
    if not unit.answered:
        unit.reachable = False
    return unit


def _faults(unit: Unit, lines: list[str], i: int) -> int:
    """The entries after ``N Fehler gefunden:``: a code and its text, then a detail line, maybe an explanation in brackets and the state. Returns the line
    the next thing starts on."""
    n = len(lines)
    while i < n:
        m = _FAULT.match(lines[i])
        i += 1
        if not m:
            continue
        shown = []
        while i < n and lines[i].strip() and not _FAULT.match(lines[i]) and not re.search(r"Umgebungsbedingungen|Environment", lines[i]):
            text = _one(lines[i])
            if not text.startswith("["):  # (the English words of the program under the German ones)
                shown.append(re.sub(r"(\s+-)+$", "", text))
            i += 1
        extra = "; ".join(dict.fromkeys(x for x in shown if x))
        unit.faults.append(f"{m.group(1)} - {_one(m.group(2))}" + (f" ({extra})" if extra else ""))
    return i


def _change(line: str) -> Change | None:
    """One line of a change log (or of the end of a scan log): a recoding or a changed adaptation channel."""
    m = _CHANGE_CODING.match(line)
    if m:
        addr, part, _, old, new, rest = m.groups()
        rest = rest or ""
        shop = _SHOP.match(rest.strip())
        day, time = _stamp(_STAMP.search(rest))
        return Change(
            addr.upper(),
            _one(part),
            "coding",
            "",
            _coding_value(old)[0] or _one(old),
            _coding_value(new)[0] or _one(new),
            day,
            time,
            shop.group(1) if shop else "",
        )
    m = _CHANGE_ADAPT.match(line)
    if m:
        addr, part, channel, old, new, rest = m.groups()
        rest = rest or ""
        day, time = _stamp(_STAMP.search(rest))
        return Change(addr.upper(), _one(part), "adaptation", _one(channel), _one(old), _one(new), day, time)
    return None


_TOOL = re.compile(r"^\s*([A-Za-z][A-Za-z0-9-]{1,24})\s+Version:?\s*(?:DRV\s*)?(\d[\d.]*)", re.M)


def read_scan_text(raw: bytes) -> Log:
    """The text log of a diagnostic program: a scan of all control units (blocks ``Address 09: …`` with part numbers and coding) or a log of changes (one
    line per change of a coding or an adaptation). The name of the program is not known to this code: it shows what the file says about itself."""
    text = _text(raw)
    lines = text.split("\n")
    head = "\n".join(lines[:40])
    log = Log(kind="changes")
    m = _TOOL.search(head)
    log.tool = f"{m.group(1)} {m.group(2)}" if m else ""
    log.date = _stamp(_STAMP.match(next((x.strip() for x in lines[:6] if x.strip()), "")))[0]
    m = re.search(r"(?:Fahrzeug-Ident\.-Nr\.|VIN):\s*([A-Za-z0-9]{11,17})", head)
    log.vin = m.group(1).upper() if m else ""
    m = re.search(r"(?:Kilometerstand|Mileage):\s*(\d+)\s*km", head)
    log.odometer = m.group(1) if m else ""
    m = re.search(r"Batt[^:\n]*Start/(?:Ende|End):\s*([\d.,]+)\s*V\s*/\s*([\d.,]+)\s*V", text)
    log.battery = f"{m.group(1)} V / {m.group(2)} V" if m else ""

    i, n = 0, len(lines)
    blocks: list[tuple[str, str, list[str]]] = []
    while i < n:
        m = _UNIT.match(lines[i])
        if not m:
            ch = _change(lines[i]) if lines[i].startswith(("Adresse", "Address")) else None
            if ch:
                log.changes.append(ch)
            i += 1
            continue
        i += 1
        if _CLEARED.match(m.group(2).strip()):  # "Adresse 13: Fehlercodes gelöscht": something that was done, not a control unit
            log.changes.append(Change(m.group(1).upper(), "", "cleared", "", "", "", ""))
            continue
        body = []
        while i < n and not _DASHES.match(lines[i]) and not _END.match(lines[i]) and not _UNIT.match(lines[i]):
            body.append(lines[i])
            i += 1
        blocks.append((m.group(1), m.group(2), body))
    if len(blocks) > MAX_UNITS or len(log.changes) > MAX_CHANGES:
        raise FileError("ci.err_size")
    for addr, rest, body in blocks:
        log.units.append(_unit(addr, rest, body))
    if any(u.answered for u in log.units) or (log.units and (log.tool or log.vin or log.date)):
        log.kind = "scan"  # (an ``Address 1A: Main Street`` in some other text has no part number, no coding and no header like a scan: not a scan)
    elif not log.changes:
        raise NotRecognised
    else:
        log.units = []
    for ch in log.changes:
        ch.day = ch.day or (log.date if log.kind == "scan" else "")
    return log


def summary(log: Log) -> dict:
    """What a log holds, in numbers (the window says it under the name of the file)."""
    reached = [u for u in log.units if u.reachable]
    return {
        "tool": log.tool,
        "date": log.date,
        "odometer": log.odometer,
        "scan": log.kind == "scan",
        "units": len(reached),
        "gone": len(log.units) - len(reached),
        "coding": sum(1 for u in reached if u.coding),
        "subs": sum(len(u.subs) for u in reached),
        "faults": sum(len(u.faults) for u in reached),
        "changes": len(log.changes),
    }


# The readers, one per kind of file, asked one after the other: the first that knows the file reads it. A new format is one more line here (and a test with a
# made-up example of it); every package that offers ``logs`` has it with the next version of the app.
FORMATS: tuple[tuple[str, Callable[[bytes], Log]], ...] = (("text", read_scan_text),)


def read(importer: str, raw: bytes) -> Log:
    """Find out by the content what kind of file this is and read it: ``NotRecognised`` when no reader knows it (a reader that fails on strange input
    counts as not knowing it - the person gets the offer of the note, never an error page)."""
    if importer not in IMPORTERS:
        raise FileError("ci.err_importer")
    if len(raw) > MAX_BYTES:
        raise FileError("ci.err_size")
    for name, reader in FORMATS:
        try:
            return reader(raw)
        except NotRecognised:
            continue
        except FileError:
            raise
        except Exception:
            logger.exception("The %s reader failed on a file", name)
    raise NotRecognised


# ------------------------------------------------------------------ the shape of a file nobody can read yet

_SHAPE_LINK = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?:https?://|www\.)\S+|[A-Za-z]:\\\S*|/(?:Users|home)/[^\s/]+\S*")
_SHAPE_VALUE = re.compile(
    r"((?:\b(?:kennzeichen|licen[sc]e plate|plate|kunde|customer|owner|halter|name|repair order|reparaturauftrag|werkstatt|workshop|dealer|händler|"
    r"ident\.?-?nr\.?|vin|e-?mail)\b)[^:\n]{0,24}:)[ \t]*\S.*$",
    re.I,
)
_SHAPE_MIXED = re.compile(r"\b(?=[A-Za-z0-9]*\d)(?=[A-Za-z0-9]*[A-Za-z])[A-Za-z0-9]{7,}\b")


def _blank(line: str) -> str:
    line = _SHAPE_LINK.sub("<removed>", line)
    line = _SHAPE_VALUE.sub(r"\1 <removed>", line)
    line = _SHAPE_MIXED.sub(
        lambda m: re.sub(r"\d", "0", re.sub(r"[A-Za-z]", "X", m.group())), line
    )  # a number of a vehicle, a serial number: only its shape
    return re.sub(r"\d", "0", line).rstrip()


def tool_of(raw: bytes) -> str:
    """What a file says about the program that wrote it (``Name Version: 1.2.3`` in its first lines) - or ``""``; it only fills a field of the note."""
    try:
        text = _text(raw[:65536])
    except FileError:
        return ""
    m = _TOOL.search("\n".join(text.split("\n")[:40]))
    return f"{m.group(1)} {m.group(2)}" if m else ""


def shape(raw: bytes, max_lines: int = 40, max_chars: int = 2000) -> str:
    """The first lines of a file with every number turned into zeros and every name, address and long code blanked - what a person may show the project
    so a reader can be written for the format, without showing the car or themselves. Not a promise that nothing private is left (a name in a free text
    cannot be found): the window shows it and the person reads it before anything goes anywhere. A file that is not text gives ``""``."""
    try:
        text = _text(raw[:65536])
    except FileError:
        return ""
    out: list[str] = []
    total = 0
    for line in text.split("\n")[:max_lines]:
        line = _blank(line)[:160]
        if total + len(line) + 1 > max_chars:
            break
        out.append(line)
        total += len(line) + 1
    return "\n".join(out).strip("\n")


# ------------------------------------------------------------------ writing into the pages

PAGES = ("units", "subunits", "readings", "history")
FACTS = ("component", "sw", "hw", "revision", "serial", "dataset", "shop_code")


def akey(addr: str) -> str:
    """The address of a control unit as one comparable word (``09`` = ``9``; ``7D0`` stays)."""
    a = (addr or "").strip().upper()
    return str(int(a, 16)) if re.fullmatch(r"[0-9A-F]{1,4}", a) else a


@dataclass
class Selection:
    """What the person chose in the window: the addresses left out, the names given to new units, what to import at all."""

    skip: set[str] = field(default_factory=set)
    names: dict[str, str] = field(default_factory=dict)
    subs: bool = True
    readings: bool = True
    history: bool = True


@dataclass
class UnitLine:
    addr: str
    name: str
    status: str  # new | update | same | unreachable | twice
    existing: str = ""  # the name it has already (the name of a saved unit is never changed)
    coding: str = ""  # "" | new | changed | same | odd
    subs: int = 0  # sub-units that would be added or changed

    @property
    def key(self) -> str:
        return akey(self.addr)


@dataclass
class Report:
    pages: dict[str, dict[str, int]] = field(default_factory=lambda: {p: {"added": 0, "updated": 0, "same": 0, "known": 0} for p in PAGES})
    units: list[UnitLine] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def changed(self) -> int:
        return sum(p["added"] + p["updated"] for p in self.pages.values())


class _Table:
    """The entries of one page while the import works: the stored ones plus what this run added (so that nothing is entered twice). With ``dry`` the
    database is not touched."""

    def __init__(self, conn, vid: int, addon_id: str, page: dict | None, dry: bool, report: Report, tr):
        self.conn, self.vid, self.addon_id, self.page, self.dry, self.report, self.tr = conn, vid, addon_id, page, dry, report, tr
        self.rows = pagemods.rows(conn, vid, addon_id, page["id"]) if page else []

    def __bool__(self) -> bool:
        return self.page is not None

    def _clean(self, values: dict, old: dict | None) -> dict:
        return pagemods.parse(self.page, pagemods.form_from(self.page, old, values), old)

    def add(self, values: dict, where: str) -> dict | None:
        try:
            data = self._clean(values, None)
            if len(self.rows) >= pagemods.MAX_ROWS:
                raise pagemods.PageError("err.limit", "")
            row = {"id": 0 if self.dry else pagemods.add(self.conn, self.vid, self.addon_id, self.page, data), "data": data}
        except pagemods.PageError as exc:
            self.report.problems.append(
                self.tr(
                    "ci.p_skipped",
                    where=where,
                    why=self.tr(exc.args[0]) + (f" ({exc.args[1]})" if len(exc.args) > 1 and exc.args[1] else ""),
                )
            )
            return None
        self.rows.append(row)
        self.report.pages[self.page["id"]]["added"] += 1
        return row

    def change(self, row: dict, values: dict, where: str) -> bool:
        """Put ``values`` on the stored entry; True when something is different."""
        try:
            data = self._clean(values, row["data"])
        except pagemods.PageError as exc:
            self.report.problems.append(
                self.tr(
                    "ci.p_skipped",
                    where=where,
                    why=self.tr(exc.args[0]) + (f" ({exc.args[1]})" if len(exc.args) > 1 and exc.args[1] else ""),
                )
            )
            return False
        if all(row["data"].get(k, "") == data.get(k, "") for k in set(data) | set(row["data"])):
            self.report.pages[self.page["id"]]["same"] += 1
            return False
        if not self.dry:
            pagemods.update(self.conn, row["id"], data)
        row["data"] = data
        self.report.pages[self.page["id"]]["updated"] += 1
        return True


def _info(u: Unit, tr) -> str:
    lines = []
    for label, value in (("ci.i_ident", u.ident), ("ci.i_label", u.label), ("ROD", u.rod), ("VCID", u.vcid), ("CVN", u.cvn)):
        if value:
            lines.append(f"{tr(label) if label.startswith('ci.') else label}: {value}")
    return "\n".join(lines)


def _part(sw: str, hw: str, tr) -> str:
    if sw and hw and sw != hw:
        return f"{sw} · {tr('ci.hw')} {hw}"
    return sw or hw


def _merge_coding(old: dict, coding: str) -> tuple[dict, str, str]:
    """The coding fields of an entry after the log: ``(values, kind, previous)``; kind is new (nothing saved yet), changed, same."""
    if not coding:
        return {}, "", ""
    if not old.get("coding_old"):
        return {"coding_old": coding, "coding_new": coding}, "new", ""
    current = old.get("coding_new") or old["coding_old"]
    if coding == current:
        return {}, "same", current
    return {"coding_new": coding}, "changed", current


def run(
    conn,
    vid: int,
    addon_id: str,
    mod: dict,
    log: Log,
    sel: Selection,
    tr: Callable[..., str],
    dry: bool,
    progress: Callable[[int, int], None] | None = None,
    vin: str = "",
) -> Report:
    """Write the log into the pages of ``mod`` (or, with ``dry``, only say what would happen). Raises FileError(key) when the integration has no page for it."""
    pages = {p["id"]: p for p in mod["pages"]}
    if "units" not in pages:
        raise FileError("ci.err_page")
    report = Report()
    units, subs, readings, history = (_Table(conn, vid, addon_id, pages.get(p), dry, report, tr) for p in PAGES)
    if log.kind == "scan" and not subs and any(u.subs for u in log.units) and sel.subs:
        report.warnings.append(tr("ci.w_no_subs"))
    if vin and log.vin and vin.strip().upper() != log.vin:
        report.warnings.append(tr("ci.w_vin"))
    if log.kind == "scan" and not readings and sel.readings:
        report.warnings.append(tr("ci.w_no_readings"))
    stamp = log.date or date.today().isoformat()

    total = (
        sum(1 + len(u.subs) for u in log.units if u.reachable and akey(u.addr) not in sel.skip) + len(log.changes) + (log.kind == "scan")
    )
    done = 0

    def tick():
        nonlocal done
        done += 1
        if progress:
            progress(done, max(total, 1))

    by_addr: dict[str, dict] = {}
    for row in units.rows:
        by_addr.setdefault(akey(row["data"].get("addr", "")), row)
    names = {akey(u.addr): u.name for u in log.units if u.reachable}
    names.update(
        {akey(r["data"].get("addr", "")): r["data"]["name"] for r in units.rows if r["data"].get("name")}
    )  # the name the person saved wins
    hist_keys = {_hist_key_of(r["data"]) for r in history.rows}
    seen: set[str] = set()

    def note_history(day, addr, label, what, old, new, note, time=""):
        if not history or not sel.history:
            return
        key = (day, akey(addr), what, old, new, time)
        if key in hist_keys:
            report.pages["history"]["known"] += 1
            return
        hist_keys.add(key)
        history.add({"date": day, "unit": label, "what": what, "old": old, "new": new, "note": note}, f"{tr('ci.history')}: {label}")

    for u in log.units:
        k = akey(u.addr)
        if k in seen:
            report.units.append(UnitLine(u.addr, u.name, "twice"))
            report.problems.append(tr("ci.p_twice", unit=f"{u.addr} {u.name}"))
            continue
        seen.add(k)
        if not u.reachable:
            report.units.append(UnitLine(u.addr, u.name, "unreachable"))
            continue
        line = UnitLine(u.addr, u.name, "same")
        report.units.append(line)
        if k in sel.skip:
            line.status = "skipped"
            continue
        coding, shown = _coding_value(u.coding)
        values = {
            "addr": u.addr,
            "name": sel.names.get(k) or u.name,
            "read_on": log.date,
            "info": _info(u, tr),
            **{f: getattr(u, f) for f in FACTS},
        }
        if shown and not coding:
            line.coding = "odd"
            values["info"] = (values["info"] + "\n" if values["info"] else "") + f"{tr('ci.i_coding')}: {shown}"
            report.warnings.append(tr("ci.w_odd", unit=f"{u.addr} {u.name}"))
        row = by_addr.get(k)
        newer = True  # a reading that is not older than what is saved (a new unit has nothing older)
        label = f"{u.addr} {(row['data'].get('name') if row else '') or sel.names.get(k) or u.name}"
        if row is None:
            new = {**values, **({"coding_old": coding, "coding_new": coding} if coding else {})}
            line.status, line.coding = "new", line.coding or ("new" if coding else "")
            if units.add(new, label):
                by_addr[k] = units.rows[-1]
        else:
            old = row["data"]
            line.existing = old.get("name", "")
            newer = not log.date or not old.get("read_on") or log.date >= old["read_on"]
            put = {}
            for f in FACTS:
                if values[f] and (not old.get(f) or (newer and old[f] != values[f])):
                    put[f] = values[f]
            if not old.get("name"):
                put["name"] = values["name"]
            if not old.get("info") and values["info"]:
                put["info"] = values["info"]
            if log.date and newer and old.get("read_on") != log.date:
                put["read_on"] = log.date
            cvalues, kind, previous = _merge_coding(old, coding)
            if kind == "changed" and not newer:  # an older reading does not say what the coding is NOW
                cvalues, kind = {}, "older"
            put.update(cvalues)
            line.coding = kind or line.coding
            if kind == "changed":
                note_history(stamp, u.addr, label, tr("ci.h_coding"), previous, coding, tr("ci.h_found", tool=log.tool or "log"))
            line.status = "update" if units.change(row, put, label) else "same"
        tick()

        if not sel.subs or not subs:
            for _ in u.subs:
                tick()
            continue
        count = {}
        for s in u.subs:
            count[s.name.lower()] = count.get(s.name.lower(), 0) + 1
            title = s.name if count[s.name.lower()] == 1 else f"{s.name} ({count[s.name.lower()]})"
            scoding = _coding_value(s.coding)[0]
            svalues = {"unit": u.addr, "name": title, "component": s.component, "part": _part(s.sw, s.hw, tr), "serial": s.serial}
            srow = next(
                (r for r in subs.rows if akey(r["data"].get("unit", "")) == k and r["data"].get("name", "").lower() == title.lower()), None
            )
            where = f"{u.addr} / {title}"
            if srow is None:
                if subs.add({**svalues, **({"coding_old": scoding, "coding_new": scoding} if scoding else {})}, where):
                    line.subs += 1
            else:
                put = {
                    f: v
                    for f, v in svalues.items()
                    if v and f != "unit" and srow["data"].get(f) != v and (newer or not srow["data"].get(f))
                }
                cvalues, kind, previous = _merge_coding(srow["data"], scoding)
                if kind == "changed" and not newer:
                    cvalues, kind = {}, "older"
                put.update(cvalues)
                if kind == "changed":
                    note_history(
                        stamp, u.addr, f"{label} / {title}", tr("ci.h_coding"), previous, scoding, tr("ci.h_found", tool=log.tool or "log")
                    )
                if subs.change(srow, put, where):
                    line.subs += 1
            tick()

    if log.kind == "scan" and sel.readings and readings:
        _reading(readings, log, stamp, report, tr)
        tick()

    for ch in log.changes:
        day = ch.day or stamp
        label = f"{ch.addr} {names.get(akey(ch.addr), '')}".strip()
        parts = [
            p for p in (ch.time, f"{tr('ci.part')} {ch.part}" if ch.part else "", f"{tr('ci.shop')} {ch.shop}" if ch.shop else "") if p
        ]
        if ch.what == "coding":
            note_history(day, ch.addr, label, tr("ci.h_coding"), ch.old, ch.new, " · ".join(parts), ch.time)
        elif ch.what == "cleared":
            note_history(day, ch.addr, label, tr("ci.h_cleared"), "", "", " · ".join(parts), ch.time)
        else:
            note_history(day, ch.addr, label, tr("ci.h_adapt", channel=ch.channel), ch.old, ch.new, " · ".join(parts), ch.time)
        tick()
    return report


def _hist_key_of(data: dict) -> tuple:
    m = re.match(r"^\s*(\d{1,2}:\d{2}:\d{2})", data.get("note", ""))
    unit = (data.get("unit", "").split() or [""])[0]
    return (data.get("date", ""), akey(unit), data.get("what", ""), data.get("old", ""), data.get("new", ""), m.group(1) if m else "")


def _reading(table: _Table, log: Log, stamp: str, report: Report, tr) -> None:
    odo = f"{log.odometer} km" if log.odometer else ""
    if any(r["data"].get("date") == stamp and r["data"].get("odometer", "") == odo for r in table.rows):
        report.pages["readings"]["known"] += 1
        return
    faults = [f"{u.addr} {u.name}: {f}" for u in log.units if u.reachable for f in u.faults]
    gone = [f"{u.addr} {u.name}" for u in log.units if not u.reachable]
    notes = tr("ci.r_note", n=sum(1 for u in log.units if u.reachable), m=len(log.units))
    if gone:
        notes += "\n" + tr("ci.r_gone") + ": " + ", ".join(gone)
    table.add(
        {"date": stamp, "tool": log.tool, "odometer": odo, "battery": log.battery, "faults": "\n".join(faults), "notes": notes},
        tr("ci.reading"),
    )
