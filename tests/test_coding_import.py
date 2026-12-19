"""The import of a diagnostic log into the Coding integration: the reader of the file (codingimport.py) and the window with its three steps (codingimport_web.py).

Every log in here is made up (invented numbers, no vehicle number of a real car); the formats follow what the program writes.
"""

import json
import re
from pathlib import Path

import pytest

from carassistant import addons, codingimport, db, pagemods

PKG = json.loads(
    (Path(__file__).resolve().parents[1] / "carassistant/app/carassistant/stdsource/integrations/coding/plugin.json").read_text(
        encoding="utf-8"
    )
)

SCAN = """Montag,05,Oktober,2026,10:15:30:12345
ExampleScan -- Windows-basierter Emulator läuft auf Windows 10 x64
ExampleScan Version: DRV 22.3.1.0  Box-V2 CB: 22.3.1
Datenstand: 20260101 DS999.9


Fahrzeug-Ident.-Nr.: EXAMPLEVIN0000001   KFZ-Kennzeichen: XX-XX 000
Kilometerstand: 123456km   Reparaturauftrag:



--------------------------------------------------------------------------------
--------------------------------------------------------------------------------


Fahrzeugtyp: Example
Scan: 01 09 17 19 5F

01-Motorelektronik -- Status: i.O. 0000
09-Zentralelektrik -- Status: Fehler 0010
17-Schalttafeleinsatz -- Status: i.O. 0000
19-Diagnoseinterface -- Status: Fehler 0010
5F-Informationselek. I -- Status: Fehler 1100
-------------------------------------------------------------------------------
Adresse 01: Motorelektronik (J623)       Labeldatei:. DRV\\01L-000-000-V1.clb
   Teilenummer SW: 1A0 907 115 A    HW: 1A0 907 115 B
   Bauteil: R4 2.0l TDI   H01 0010
   Revision: B1H01---    CVN: 1234ABCD
   Codierung: 0004A0FF
   Betriebsnr.: WSC 00000 000 00000
   ASAM Datensatz: EV_ECMExample 001001
   ROD: EV_ECMExample.rod
   VCID: 0123456789ABCDEF01-1234
   VINID: 0123456789ABCDEF

Kein(e) Fehlercode(s) gefunden.
Readiness: 0 0 0 0 0

-------------------------------------------------------------------------------
Adresse 09: Zentralelektrik (J519)       Labeldatei:* Umleit. fehlgeschl.!
   Teilenummer SW: 1A0 937 087 C    HW: 1A0 937 087 C
   Bauteil: BCM1 Example   H02 0020
   Codierung: AABB0102
   Betriebsnr.: WSC 00000 000 00000
   ASAM Datensatz: EV_BCMExample 002002
   VCID: 1111111111111111-0001

   Steuergerät für Wischermotor:
   Subsystem 1 - Teilenummer SW: 1A0 955 119     HW: 1A0 955 119  Labeldatei: DRV\\01K-000-000.CLB
   Bauteil: WWS 12345  000 0001
   Seriennummer: SERIAL000000000000001
   Codierung: 9BC9F9

   Sensor für Regen- und Lichterkennung:
   Subsystem 2 - Teilenummer SW: 1A0 955 559    HW: 1A0 955 559
   Bauteil: G397_RLFSS  H03 0030
   Seriennummer: -----------

   Bedieneinheit für Komfortfunktionen:

1 Fehler gefunden:
0123456 - Energiemanagement aktiv
          U0000 00 [000] - -
          Sporadisch - bestätigt - geprüft seit letzter Löschung
             Umgebungsbedingungen:
                    Fehlerstatus: 00100000
                    Kilometerstand: 123400 km
                    Datum: 2026.09.01

-------------------------------------------------------------------------------
Adresse 17: Schalttafeleinsatz (J285)       Labeldatei:* Umleit. fehlgeschl.!
   Teilenummer SW: 1A0 920 900 D    HW: 1A0 920 900 D
   Bauteil: Cluster       H04 0040
   Codierung: 0001234

Kein(e) Fehlercode(s) gefunden.

-------------------------------------------------------------------------------
Adresse 19: Diagnoseinterface (J533)       Labeldatei:* Keine
   Teilenummer SW: 1A0 907 530 E    HW: 1A0 907 530 E
   Bauteil: Gateway       H05 0050
   Revision: 5W000000    Seriennummer: GATE0000000001
   Codierung: 0A0B0C0D
   Betriebsnr.: WSC 00000 000 00000

2 Fehlercodes gefunden:
9999 - Datensatz ungültig
          B1234 00 [128] - -
          [Control module - invalid data record]
          Sporadisch - bestätigt
             Umgebungsbedingungen:
                    Fehlerstatus: 00100000

0050000 - Datenbus gestört
          U0001 00 [000] - sporadische Unterbrechung
          Aktiv
             Umgebungsbedingungen:
                    Fehlerstatus: 00100001


-------------------------------------------------------------------------------
Adresse 5F: Informationselek. I
nicht erreichbar

Adresse 13: Fehlercodes gelöscht
-------------------------------------------------------------------------------

Ende--------(Dauer: 03:12, Batt.-Spannung Start/Ende: 12.4V/13.8V)---------

--------------------------------------------------------------------------------
--------------------------------------------------------------------------------


Adresse 09,1A0 937 087 C,Anpassungskanal IDE00001-Batterieanpassung-Batterienennkapazität,geändert von,60 Ah,auf,70 Ah,

"""

CODING_LOG = """Adresse 09,1A0 937 087 C,umcodiert (Lange Codierung),von,AABB0102,auf,AABB0103,(01357/011/00200),Samstag,09,Mai,2026,16:34:47:51397
Adresse 01,1A0 907 115 A,umcodiert (Lange Codierung),von,0004A0FF,auf,0004A0FE,(01357/011/00200),Samstag,09,Mai,2026,17:08:08:51397
"""

ADP_LOG = """Adresse 5F,8W5 035 036 ,Anpassungskanal ENG1-Car_Function-menu_display_Adblue,geändert von,nicht aktiviert ,auf,aktiviert ,Donnerstag,11,Juni,2026,01:01:49:51397
Adresse 13,8W0 907 561 B,Anpassungskanal IDE01949-Option Distanzgrundeinstellung,geändert von,aus ,auf,ein ,Mittwoch,24,Juni,2026,18:39:12:51397
"""

ENGLISH = """Saturday,12,March,2016,14:30:22:12345
ExampleScan Version: DRV 16.8.0
Vehicle Ident.-Nr.: unused
VIN: EXAMPLEVIN0000002   License Plate:
Mileage: 98765km-61372mi

Address 17: Instruments       Labels: 000-000-00.clb
   Part No SW: 2B0 920 900 X    HW: 2B0 920 900 X
   Component: KOMBI H09 0090
   Revision: 11H01---    Serial number: ENGSER000001
   Coding: 0002345A
   Shop #: WSC 00000 000 00000

No fault code found.

End---------(Elapsed Time: 00:30)---------
"""


def _bytes(text: str) -> bytes:
    return text.replace("\n", "\r\n").encode("cp1252")


# ------------------------------------------------------------------ the reader


def test_the_reader_finds_units_subunits_faults_and_the_header():
    log = codingimport.read("logs", _bytes(SCAN))
    assert (log.kind, log.tool, log.date, log.odometer, log.battery) == (
        "scan",
        "ExampleScan 22.3.1.0",
        "2026-10-05",
        "123456",
        "12.4 V / 13.8 V",
    )
    assert log.vin == "EXAMPLEVIN0000001"
    by = {u.addr: u for u in log.units}
    assert list(by) == ["01", "09", "17", "19", "5F"]
    motor = by["01"]
    assert (motor.name, motor.ident) == ("Motorelektronik", "J623")
    assert (motor.sw, motor.hw, motor.revision, motor.cvn) == ("1A0 907 115 A", "1A0 907 115 B", "B1H01---", "1234ABCD")
    assert (motor.coding, motor.shop_code, motor.dataset) == ("0004A0FF", "WSC 00000 000 00000", "EV_ECMExample 001001")
    assert (motor.label, motor.rod, motor.vcid) == ("DRV\\01L-000-000-V1.clb", "EV_ECMExample.rod", "0123456789ABCDEF01-1234")
    assert motor.component == "R4 2.0l TDI H01 0010" and not motor.subs and not motor.faults
    central = by["09"]
    assert central.label == "" and central.coding == "AABB0102"  # "Umleit. fehlgeschl." is no file
    assert [(s.name, s.sw, s.coding, s.serial) for s in central.subs] == [
        ("Steuergerät für Wischermotor", "1A0 955 119", "9BC9F9", "SERIAL000000000000001"),
        ("Sensor für Regen- und Lichterkennung", "1A0 955 559", "", ""),  # a serial of dashes is none
    ]
    assert len(central.faults) == 1 and central.faults[0].startswith("0123456 - Energiemanagement aktiv (U0000 00 [000]; Sporadisch")
    gateway = by["19"]
    assert gateway.serial == "GATE0000000001" and gateway.revision == "5W000000"
    assert len(gateway.faults) == 2  # "2 Fehlercodes gefunden:" (the plural)
    assert "Control module" not in gateway.faults[0]  # the English words under the German ones are left out
    assert gateway.faults[0].startswith("9999 - Datensatz ungültig (B1234 00 [128]; Sporadisch - bestätigt)")
    assert not by["5F"].reachable and by["5F"].name == "Informationselek. I"
    assert [(c.addr, c.what, c.channel, c.old, c.new, c.day) for c in log.changes] == [
        ("13", "cleared", "", "", "", "2026-10-05"),  # "Fehlercodes gelöscht" is something that was done, not a control unit
        ("09", "adaptation", "IDE00001-Batterieanpassung-Batterienennkapazität", "60 Ah", "70 Ah", "2026-10-05"),
    ]
    assert "13" not in by  # the line at the end of a scan has no date of its own: the day of the scan


def test_a_change_log_is_read_with_its_dates_and_shop_codes():
    coding = codingimport.read("logs", _bytes(CODING_LOG))
    assert coding.kind == "changes" and not coding.units
    first = coding.changes[0]
    assert (first.addr, first.what, first.old, first.new, first.day, first.time, first.shop) == (
        "09",
        "coding",
        "AABB0102",
        "AABB0103",
        "2026-05-09",
        "16:34:47",
        "01357/011/00200",
    )
    adp = codingimport.read("logs", _bytes(ADP_LOG))
    assert [(c.addr, c.what, c.old, c.new, c.day) for c in adp.changes] == [
        ("5F", "adaptation", "nicht aktiviert", "aktiviert", "2026-06-11"),
        ("13", "adaptation", "aus", "ein", "2026-06-24"),
    ]
    assert adp.changes[0].channel == "ENG1-Car_Function-menu_display_Adblue" and adp.changes[0].part == "8W5 035 036"


def test_the_english_labels_of_the_program_are_read_too():
    log = codingimport.read("logs", _bytes(ENGLISH))
    assert (log.date, log.odometer, log.vin) == ("2016-03-12", "98765", "EXAMPLEVIN0000002")
    (u,) = log.units
    assert (u.addr, u.name, u.sw, u.component, u.revision, u.serial, u.coding, u.shop_code) == (
        "17",
        "Instruments",
        "2B0 920 900 X",
        "KOMBI H09 0090",
        "11H01---",
        "ENGSER000001",
        "0002345A",
        "WSC 00000 000 00000",
    )


def test_a_file_that_is_no_log_is_refused():
    with pytest.raises(codingimport.FileError) as e:
        codingimport.read("logs", b"just some text\nnothing of a log\n")
    assert e.value.args[0] == "ci.err_unknown"
    with pytest.raises(codingimport.FileError) as e:
        codingimport.read("logs", b"x" * (codingimport.MAX_BYTES + 1))
    assert e.value.args[0] == "ci.err_size"
    with pytest.raises(codingimport.FileError):
        codingimport.read("nothing", b"")
    assert (
        codingimport.read("logs", SCAN.encode("utf-8")).units[0].name == "Motorelektronik"
    )  # a file in UTF-8 (the umlauts are right either way)
    assert codingimport.akey("09") == codingimport.akey("9") == "9" and codingimport.akey("7d0") == "2000"


# ------------------------------------------------------------------ the window


def _car(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Import Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
    return row["id"], row["slug"]


def _install(client, vid, pkg=PKG):
    r = client.post(f"/v/{vid}/integrations/upload", files={"package": ("plugin.json", json.dumps(pkg), "application/json")})
    assert r.status_code in (200, 303), r.status_code
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == pkg["id"])
    client.post(f"/v/{vid}/plugins/{item['id']}/active", data={"active": "1"})


def _rows(vid, page, addon="coding"):
    with db.tx() as conn:
        return [r["data"] for r in pagemods.rows(conn, vid, addon, page)]


def _check(client, vid, text, name="Log-test.txt", addon="coding"):
    """Step 1: the file is put into the window - nothing else is said, the app finds out what it is."""
    return client.post(
        f"/v/{vid}/data-import/{addon}/check",
        files={"file": (name, text if isinstance(text, bytes) else _bytes(text), "text/plain")},
    )


def _run(client, vid, token, **form):
    return client.post(f"/v/{vid}/data-import/coding/run", data={"token": token, **form})


def _token(html: str) -> str:
    return re.search(r'data-token="([^"]+)"', html).group(1)


def _import_all(client, vid, text, **form):
    """Step 1, 2 and 3 the way the window does them (every control unit ticked, the options on)."""
    page = _check(client, vid, text).text
    fields = {"sel": "1", "opt_subs": "1", "opt_readings": "1", "opt_history": "1"}
    for key in re.findall(r'name="u_([^"]+)"', page):
        fields[f"u_{key}"] = "1"
    return _run(client, vid, _token(page), **{**fields, **form})


def test_the_coding_page_shows_the_sign_to_change_the_car_beside_the_car_name(client):
    """The line under the title of every page of a car is the name with the sign to change the car (from two cars on); the Coding page once passed the name itself and had none."""
    vid, slug = _car(client)
    _install(client, vid)
    client.post("/vehicles", data={"fuel2_type": "", "name": "Other Car", "fuel_type": "petrol"})
    page = client.get(f"/v/{slug}/pages/coding/units").text
    main = page[page.index("<main") :]
    line = main.split('class="ph-s" data-car>', 1)[1].split("</div>")[0]
    assert line.startswith("Import Car") and 'class="cur-switch"' in line


def test_the_check_step_says_what_would_happen_and_writes_nothing(client):
    vid, _slug = _car(client)
    _install(client, vid)
    r = _check(client, vid, SCAN)
    assert r.status_code == 200 and 'data-imp="check"' in r.text
    for word in ("Motorelektronik", "Zentralelektrik", "Schalttafeleinsatz", "Diagnoseinterface", "did not answer", "Log-test.txt"):
        assert word in r.text, word
    assert "control units that answered: 4" in r.text and "sub-units: 2" in r.text and "fault entries: 3" in r.text
    assert "Did not answer, so not saved: 1." in r.text
    assert 'name="n_1"' in r.text  # the name of a new control unit can be corrected
    assert "an odd number of digits" in r.text  # the coding of 17 has 7 digits
    assert not _rows(vid, "units") and not _rows(vid, "history")  # nothing yet


def test_an_import_fills_every_page_and_a_second_run_adds_nothing(client):
    vid, _slug = _car(client)
    _install(client, vid)
    done = _import_all(client, vid, SCAN)
    assert done.status_code == 200 and 'data-ok="1"' in done.text
    units = {u["addr"]: u for u in _rows(vid, "units")}
    assert sorted(units) == ["01", "09", "17", "19"]  # 5F did not answer: not saved
    motor = units["01"]
    assert motor["name"] == "Motorelektronik" and motor["sw"] == "1A0 907 115 A" and motor["hw"] == "1A0 907 115 B"
    assert (motor["coding_old"], motor["coding_new"]) == ("0004A0FF", "0004A0FF")
    assert (motor["serial"], motor["revision"], motor["dataset"], motor["shop_code"]) == (
        "",
        "B1H01---",
        "EV_ECMExample 001001",
        "WSC 00000 000 00000",
    )
    assert motor["read_on"] == "2026-10-05" and "J623" in motor["info"] and "VCID: 0123456789ABCDEF01-1234" in motor["info"]
    assert "Example" not in motor.get("vin", "")  # the vehicle number is never stored
    assert units["19"]["serial"] == "GATE0000000001"
    odd = units["17"]
    assert not odd.get("coding_old") and "0001234" in odd["info"]  # an odd coding is no bytes: the information keeps it
    subs = _rows(vid, "subunits")
    assert [(s["unit"], s["name"], s["part"], s["serial"], s["coding_new"]) for s in subs] == [
        ("09", "Steuergerät für Wischermotor", "1A0 955 119", "SERIAL000000000000001", "9BC9F9"),
        ("09", "Sensor für Regen- und Lichterkennung", "1A0 955 559", "", ""),
    ]
    (reading,) = _rows(vid, "readings")
    assert (reading["date"], reading["tool"], reading["odometer"], reading["battery"]) == (
        "2026-10-05",
        "ExampleScan 22.3.1.0",
        "123456 km",
        "12.4 V / 13.8 V",
    )
    assert reading["faults"].count("\n") == 2 and "09 Zentralelektrik: 0123456 - Energiemanagement aktiv" in reading["faults"]
    assert "5F Informationselek. I" in reading["notes"]  # the one that did not answer is named
    cleared, hist = sorted(_rows(vid, "history"), key=lambda h: h["what"])[::-1]
    assert (cleared["date"], cleared["unit"], cleared["what"]) == ("2026-10-05", "13", "Fault codes cleared")
    assert (hist["date"], hist["unit"], hist["old"], hist["new"]) == ("2026-10-05", "09 Zentralelektrik", "60 Ah", "70 Ah")
    assert hist["what"].startswith("Adaptation: IDE00001-Batterieanpassung")
    before = {p: _rows(vid, p) for p in ("units", "subunits", "readings", "history")}
    again = _import_all(client, vid, SCAN)
    assert 'data-ok="1"' in again.text and "already there" in again.text and "Everything was imported" in again.text
    assert {p: _rows(vid, p) for p in before} == before  # nothing twice


def test_a_unit_that_is_saved_is_completed_never_emptied(client):
    vid, slug = _car(client)
    _install(client, vid)
    client.post(
        f"/v/{slug}/pages/coding/units",
        data={"addr": "01", "name": "My engine", "coding_old": "00AA", "coding_new": "00AB", "notes": "keep me", "access_code": "12345"},
    )
    done = _import_all(client, vid, SCAN)
    assert 'data-ok="1"' in done.text
    motor = next(u for u in _rows(vid, "units") if u["addr"] == "01")
    assert motor["name"] == "My engine" and motor["notes"] == "keep me" and motor["access_code"] == "12345"  # what the person wrote stays
    assert motor["coding_old"] == "00AA"  # the factory coding is written once
    assert motor["coding_new"] == "0004A0FF" and motor["sw"] == "1A0 907 115 A"  # the car says what it is NOW
    changes = [h for h in _rows(vid, "history") if h["what"] == "Coding changed"]
    assert [(h["unit"], h["old"], h["new"], h["date"]) for h in changes] == [("01 My engine", "00AB", "0004A0FF", "2026-10-05")]
    assert "Found when reading ExampleScan 22.3.1.0" in changes[0]["note"]


def test_leaving_a_unit_out_and_renaming_a_new_one(client):
    vid, _slug = _car(client)
    _install(client, vid)
    page = _check(client, vid, SCAN).text
    fields = {
        "sel": "1",
        "opt_history": "1",
        "n_1": "Engine (my name)",
        "u_1": "1",
        "u_9": "1",
    }  # 17 and 19 are left out; sub-units and reading not asked for
    done = _run(client, vid, _token(page), **fields)
    assert 'data-ok="1"' in done.text
    units = {u["addr"]: u["name"] for u in _rows(vid, "units")}
    assert units == {"01": "Engine (my name)", "09": "Zentralelektrik"}
    assert not _rows(vid, "subunits") and not _rows(vid, "readings")


def test_a_run_without_a_selection_imports_everything(client):
    vid, _slug = _car(client)
    _install(client, vid)
    r = _check(client, vid, SCAN)
    done = _run(client, vid, _token(r.text))  # no selection: everything
    assert 'data-ok="1"' in done.text
    assert len(_rows(vid, "units")) == 4 and len(_rows(vid, "subunits")) == 2 and len(_rows(vid, "readings")) == 1


def test_a_change_log_becomes_history_and_a_later_coding_a_change_of_the_unit(client):
    vid, _slug = _car(client)
    _install(client, vid)
    assert 'data-ok="1"' in _import_all(client, vid, SCAN).text
    done = _import_all(client, vid, CODING_LOG)
    assert 'data-ok="1"' in done.text
    coding = [h for h in _rows(vid, "history") if h["what"] == "Coding changed"]
    assert sorted((h["date"], h["unit"], h["old"], h["new"]) for h in coding) == [
        ("2026-05-09", "01 Motorelektronik", "0004A0FF", "0004A0FE"),
        ("2026-05-09", "09 Zentralelektrik", "AABB0102", "AABB0103"),
    ]  # the name of the unit is the one of the units page
    assert "16:34:47" in next(h for h in coding if h["unit"].startswith("09"))["note"] and "01357/011/00200" in coding[0]["note"]
    adp = _import_all(client, vid, ADP_LOG)
    assert 'data-ok="1"' in adp.text
    assert {h["unit"] for h in _rows(vid, "history") if h["what"].startswith("Adaptation")} == {"09 Zentralelektrik", "5F", "13"}
    n = len(_rows(vid, "history"))
    assert 'data-ok="1"' in _import_all(client, vid, ADP_LOG).text
    assert len(_rows(vid, "history")) == n  # the same file again: nothing twice
    assert len(_rows(vid, "units")) == 4  # a change log makes no control units


def test_an_older_scan_does_not_overwrite_what_a_newer_one_wrote(client):
    vid, _slug = _car(client)
    _install(client, vid)
    assert 'data-ok="1"' in _import_all(client, vid, SCAN).text
    older = (
        SCAN.replace("Montag,05,Oktober,2026", "Montag,05,Oktober,2025")
        .replace("1A0 907 115 A", "1A0 907 115 Z")
        .replace("0004A0FF", "0004A0AA")
        .replace("AABB0102", "AABB0100")
    )
    page = _check(client, vid, older).text
    assert "older reading: coding kept" in page
    _import_all(client, vid, older)
    motor = next(u for u in _rows(vid, "units") if u["addr"] == "01")
    assert motor["sw"] == "1A0 907 115 A" and motor["read_on"] == "2026-10-05"
    assert motor["coding_new"] == "0004A0FF"  # an older reading does not say what the coding is now
    assert not [h for h in _rows(vid, "history") if h["what"] == "Coding changed"]  # and is no change of it
    assert next(s for s in _rows(vid, "subunits") if s["name"].startswith("Steuergerät"))["coding_new"] == "9BC9F9"


def test_a_file_that_is_not_a_log_says_so_and_changes_nothing(client):
    vid, _slug = _car(client)
    _install(client, vid)
    r = _check(client, vid, b"hello")
    assert r.status_code == 422 and 'data-imp="unknown"' in r.text and "does not know this log yet" in r.text
    assert client.post(f"/v/{vid}/data-import/coding/check", data={}).status_code == 400  # no file
    assert _run(client, vid, "A" * 22).text.count("no longer there") == 1  # a token nobody knows
    assert _rows(vid, "units") == []


def test_a_failing_import_changes_nothing(client, monkeypatch):
    vid, _slug = _car(client)
    _install(client, vid)
    page = _check(client, vid, SCAN).text
    real, calls = pagemods.add, []

    def flaky(*args, **kwargs):
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("disk full")
        return real(*args, **kwargs)

    monkeypatch.setattr(pagemods, "add", flaky)
    done = _run(client, vid, _token(page), sel="1", u_1="1", u_9="1", u_23="1", u_25="1")
    assert 'data-ok="0"' in done.text and "Nothing was changed" in done.text
    assert _rows(vid, "units") == [] and _rows(vid, "readings") == []  # all or nothing


def test_the_import_is_only_for_the_car_and_the_integration_it_was_chosen_for(client):
    vid, _slug = _car(client)
    _install(client, vid)
    token = _token(_check(client, vid, SCAN).text)
    vid2, _ = _car(client)
    _install(client, vid2)
    r = client.post(f"/v/{vid2}/data-import/coding/run", data={"token": token, "sel": "1"})
    assert r.status_code == 404
    assert client.get(f"/v/{vid}/data-import/coding/{token}/status").json() == {"pct": 0.0, "done": False}
    assert client.get(f"/v/{vid}/data-import/coding/not-a-token/status").status_code == 404
    done = _run(client, vid, token)
    assert 'data-ok="1"' in done.text
    assert client.get(f"/v/{vid}/data-import/coding/{token}/status").json() == {"pct": 100.0, "done": True}
    assert "no longer there" in _run(client, vid, token).text  # the file is not kept: a second press finds nothing


def test_an_older_coding_without_the_new_pages_imports_the_units_and_says_what_is_missing(client):
    vid, _slug = _car(client)
    old = {**PKG, "version": "6", "pages": [p for p in PKG["pages"] if p["id"] in ("units", "history")]}
    _install(client, vid, old)
    page = _check(client, vid, SCAN).text
    assert "no page for sub-units yet" in page and "no page for readings yet" in page
    done = _import_all(client, vid, SCAN)
    assert 'data-ok="1"' in done.text
    assert len(_rows(vid, "units")) == 4 and _rows(vid, "subunits") == []


def test_a_page_that_is_full_leaves_the_rest_out_and_says_so(client, monkeypatch):
    vid, _slug = _car(client)
    _install(client, vid)
    monkeypatch.setattr(pagemods, "MAX_ROWS", 2)
    done = _import_all(client, vid, SCAN)
    assert 'data-ok="1"' in done.text and "a few things were left out" in done.text
    assert len(_rows(vid, "units")) == 2 and "left out (" in done.text


def test_a_log_of_another_car_is_a_warning_not_a_stop(client):
    vid, _slug = _car(client)
    _install(client, vid)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = ? WHERE id = ?", ("OTHERVIN000000009", vid))
    page = _check(client, vid, SCAN).text
    assert "not the one of this car" in page
    assert 'data-ok="1"' in _import_all(client, vid, SCAN).text  # the person decides


def test_the_button_is_only_on_pages_of_an_integration_that_offers_an_import(client):
    vid, slug = _car(client)
    _install(client, vid)
    for page in ("units", "subunits", "readings", "history"):
        html = client.get(f"/v/{slug}/pages/coding/{page}").text
        assert 'data-open="cimp"' in html and 'id="cimp"' in html and "codingimport.js" in html, page
    plain = {**PKG, "id": "plain-coding", "name": "Plain", "import": None}
    plain.pop("import")
    _install(client, vid, plain)
    html = client.get(f"/v/{slug}/pages/plain-coding/units").text
    assert 'data-open="cimp"' not in html and 'id="cimp"' not in html
    assert _check(client, vid, SCAN, addon="plain-coding").status_code == 404


def test_the_manifest_keeps_only_valid_import_names():
    assert addons.parse_package(json.dumps({**PKG, "import": ["logs", "LOGS", "x y", "logs", 5, "other-1"]}).encode())["import"] == [
        "logs",
        "other-1",
    ]
    assert "import" not in addons.parse_package(json.dumps({**PKG, "import": "logs"}).encode())
    assert "import" not in addons.parse_package(json.dumps({"id": "no-pages", "kind": "plugin", "import": ["logs"]}).encode())


# ------------------------------------------------------------------ the app finds out what a file is - and what it cannot read yet

# Made up from the SHAPE of files other tools write (a table of live values, a list of module values, a report, a document, a picture) - none of them is a
# file of a real car, and none of them is a log this reader may take for one.
OTHERS = {
    "a table of live values": "Time,Engine RPM (rpm),Vehicle Speed (km/h),Coolant (°C)\n0.1,812,0,78\n0.2,815,0,78\n".encode(),
    "a list of module values": b"726-01-01,AABB CCDD EEFF\n726-01-02,0011 2233 4455\n",
    "an xml report": b'<?xml version="1.0"?>\n<scan><module addr="01" name="Engine"/></scan>\n',
    "a web page": b"<html><body>Address 01: Home</body></html>",
    "a document": b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\n\x00\x01\x02 binary",
    "a picture": b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x00\x00",
    "nothing": b"",
    "lines that only look like it": b"Address 1A: Main Street\nAddress 2B: Second Street\n",
}


@pytest.mark.parametrize("name", sorted(OTHERS))
def test_a_file_of_another_kind_is_not_taken_for_a_log(name):
    with pytest.raises(codingimport.NotRecognised) as e:
        codingimport.read("logs", OTHERS[name])
    assert e.value.args[0] == "ci.err_unknown"
    assert isinstance(e.value, codingimport.FileError)  # (everything that handles a refused file handles this too)


def test_the_same_log_is_read_the_same_whatever_way_it_was_written():
    expected = [(u.addr, u.name, u.coding) for u in codingimport.read("logs", _bytes(SCAN)).units]
    assert len(expected) == 5
    for raw in (
        SCAN.encode("utf-8"),
        b"\xef\xbb\xbf" + SCAN.encode("utf-8"),
        b"\xff\xfe" + SCAN.replace("\n", "\r\n").encode("utf-16-le"),
        b"\xfe\xff" + SCAN.encode("utf-16-be"),
        SCAN.encode("cp1252"),
    ):
        assert [(u.addr, u.name, u.coding) for u in codingimport.read("logs", raw).units] == expected


def test_the_name_of_the_program_is_what_the_file_says_and_no_name_is_known_to_the_code():
    assert codingimport.read("logs", _bytes(SCAN)).tool == "ExampleScan 22.3.1.0"
    assert codingimport.tool_of(_bytes(SCAN)) == "ExampleScan 22.3.1.0" and codingimport.tool_of(b"\x00\x01") == ""
    root = Path(__file__).resolve().parents[1]
    app = root / "carassistant/app/carassistant"
    files = [
        *app.glob("codingimport*.py"),
        *app.glob("templates/_coding_import*.html"),
        app / "static/codingimport.js",
        *(app / "stdsource/integrations/coding").glob("*"),
        root / "docs/integrations.md",
        root / "docs/integrations.de.md",
    ]
    names = re.compile(
        "|".join(("vc" + "ds", "ross" + "-tech", "vag" + "-com", r"\bva" + "g/")), re.I
    )  # (written in pieces: this file is not looked at)
    for path in files:
        assert not names.search(path.read_text(encoding="utf-8")), f"{path.name}: a brand name (the owner's rule: none in the repo)"


def test_the_shape_of_a_file_keeps_its_form_and_loses_every_number_and_name():
    raw = (
        "Montag,05,Oktober,2026,10:15:30:12345\n"
        "Fahrzeug-Ident.-Nr.: WXY12345678901234   KFZ-Kennzeichen: AB-CD 123\n"
        "Kunde: Max Mustermann\n"
        "Mail: someone@example.org   Pfad C:\\Users\\Max\\Desktop\\log.txt\n"
        "Teilenummer SW: 1A0 907 115 A\n"
        "Serial ABCDEF123456 https://example.org/x\n"
    ).encode("cp1252")
    out = codingimport.shape(raw)
    for secret in ("WXY12345678901234", "AB-CD", "Mustermann", "someone@", "Max", "example.org", "ABCDEF123456", "2026", "10:15", "12345"):
        assert secret not in out, secret
    assert "Teilenummer SW: 0A0 000 000 A" in out and "Montag,00,Oktober,0000,00:00:00:00000" in out  # what the format looks like stays
    assert out.count("<removed>") >= 4
    assert codingimport.shape(b"\xff\xd8\xff\xe0\x00\x10JFIF") == "" and codingimport.shape(b"") == ""  # not text: nothing to show
    long = codingimport.shape(("word " * 60 + "\n").encode() * 200)
    assert len(long) <= 2000 and long.count("\n") < 40


def test_the_prepared_note_is_a_plain_link_that_fills_only_fields_of_its_form():
    from urllib.parse import parse_qs, urlsplit

    import yaml

    from carassistant import links

    root = Path(__file__).resolve().parents[1]
    form = yaml.safe_load((root / ".github/ISSUE_TEMPLATE" / "log_import.yml").read_text(encoding="utf-8"))
    ids = {item["id"] for item in form["body"] if item.get("id")}
    url = links.issue_url("log_import.yml", "Import: a log", version="0.7.5", program="Example 1.0", excerpt="a b\nc d", other="")
    parts = urlsplit(url)
    query = {k: v[0] for k, v in parse_qs(parts.query).items()}
    assert url.startswith(links.PROJECT_URL + "/issues/new?template=log_import.yml&title=") and parts.scheme == "https"
    assert query["excerpt"] == "a b\nc d" and "other" not in query  # an empty field is left out
    assert set(query) - {"template", "title"} <= ids, "the link names a field the form does not have"
    huge = links.issue_url("log_import.yml", "t", excerpt="line of text\n" * 3000, program="x" * 50)
    assert len(huge) <= links.ISSUE_URL_LIMIT and "program=" in huge  # the longest field gives way, not the short ones


def test_a_log_nobody_can_read_yet_gets_the_note_and_nothing_is_kept(client):
    from carassistant.fuelimport_web import _folder

    vid, _slug = _car(client)
    _install(client, vid)
    before = sorted(p.name for p in _folder().iterdir())
    secret = "WXY12345678901234"
    text = f"HelloScan Version: 3.1\nFahrzeug-Ident.-Nr.: {secret}\nKunde: Max Mustermann\nrow 1: 4711 4712\n"
    r = _check(client, vid, text)
    assert r.status_code == 422 and 'data-imp="unknown"' in r.text
    assert 'href="https://github.com/Matze89x/ha-car-assistant/issues/new?template=log_import.yml' in r.text
    assert 'target="_blank"' in r.text and "noopener" in r.text
    assert "Fahrzeug-Ident.-Nr.: &lt;removed&gt;" in r.text and "row 0: 0000 0000" in r.text  # the window shows what the note holds ...
    assert secret not in r.text and "Mustermann" not in r.text and "4711" not in r.text  # ... without the car or the person
    assert "program=HelloScan%203.1" in r.text  # what the file says about its program fills one field
    assert sorted(p.name for p in _folder().iterdir()) == before  # an unknown file is not kept
    binary = _check(client, vid, OTHERS["a picture"])
    assert binary.status_code == 422 and "not a text file" in binary.text and "<pre" not in binary.text


def test_the_form_of_a_new_control_unit_is_one_sub_window_per_group_and_a_page_without_groups_has_none(client):
    vid, slug = _car(client)
    _install(client, vid)
    units = client.get(f"/v/{slug}/pages/coding/units").text
    add = units[units.index('id="addcard"') : units.index("</details>", units.index('id="addcard"'))]
    bands = re.findall(r'<h3 class="sub-h"[^>]*>.*?<span>([^<]+)</span>', add, re.S)
    assert bands == ["Control unit", "Part numbers and data", "Last read", "Coding", "Notes and access"]
    assert add.count('class="grid pm-fields"') == 5 and "vd-group-h" not in add  # (no loose heading: the design book allows none in a card)
    assert [m for m in re.findall(r'name="([a-z_]+)"', add) if m != "csrf"][:4] == [
        "addr",
        "name",
        "component",
        "revision",
    ]  # in the order of the groups
    subs = client.get(f"/v/{slug}/pages/coding/subunits").text
    add = subs[subs.index('id="addcard"') : subs.index("</details>", subs.index('id="addcard"'))]
    assert "sub-card" not in add and add.count('class="grid pm-fields"') == 1  # one group: its fields stand in the card itself
