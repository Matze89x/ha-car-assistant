"""The live connection to the diagnostic plug (diagsession.py): one job at a time, a word of the plugin ends it, a dead connection holds nothing back."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from carassistant import diagsession as ds

VID, ADDON = 9001, "plug"


@pytest.fixture()
def sid():
    ds._SESSIONS.pop(VID, None)
    yield ds.open_session(VID, ADDON)
    ds._SESSIONS.pop(VID, None)


def say(sid, **more):
    return ds.post(VID, ADDON, {"session": sid, **more})


def test_one_job_at_a_time_and_a_heartbeat_does_not_free_a_job_that_was_just_sent(sid):
    say(sid, state="connected")
    assert ds.reserve(VID, "clear", ADDON) is True
    say(sid, busy="")  # the word every few seconds, sent before the plugin had the command
    assert ds.reserve(VID, "clear", ADDON) is False
    say(sid, busy="clear")
    say(sid, busy="")  # the plugin began and ended: free again
    assert ds.reserve(VID, "scan", ADDON) is True


def test_a_closed_connection_holds_nothing_back(sid):
    ds.close(VID)
    assert ds.reserve(VID, "scan", ADDON) is True and ds.reserve(VID, "scan", ADDON) is True
    assert say(sid, state="connected") == {"open": False}


def test_another_plugin_is_not_held_back_and_has_no_say(sid):
    say(sid, state="connected")
    assert ds.reserve(VID, "scan", ADDON) is True
    assert ds.reserve(VID, "scan", "other") is True
    assert ds.post(VID, "other", {"session": sid}) == {"open": False}


def test_the_end_of_a_connection_is_told_once(sid):
    assert ds.ended(VID) is None
    say(sid, state="failed", reason="lost")
    assert ds.ended(VID) is not None
    assert ds.ended(VID) is None


def test_text_that_cannot_be_written_to_a_page_is_cleaned(sid):
    say(sid, lines=[{"d": "rx", "t": "a\ud800b"}], adapter={"name": "x\ud800"})
    got = ds.get(VID)
    assert got is not None
    for text in [line["t"] for line in got["lines"]] + list(map(str, got["adapter"].values())):
        text.encode("utf-8")


@pytest.mark.parametrize("line", ["ATI", "at rv", "ATSH 7E0", "010C", "03", "19 02 AF", "22 F1 90", "0902"])
def test_a_typed_line_that_only_asks_goes_through(line):
    assert ds.read_only(line) == "".join(line.split()).upper()


@pytest.mark.parametrize(
    "line", ["04", "14 FF FF FF", "2E F1 90 00", "11 01", "27 01", "31 01", "10 03", "ATZ", "ATMA", "01 0C\r04", "", None, "22" * 40]
)
def test_a_typed_line_that_could_change_something_is_not_sent(line):
    assert ds.read_only(line) is None


def test_standard_answers_are_said_in_words():
    assert ds.explain("41 0C 1A F8") == ("dgs.v_rpm", "1726 /min")
    assert ds.explain("41 42 30 70") == ("dgs.v_volt", "12.4 V")
    assert ds.explain("43 01 01 71") == ("dgs.v_codes", "P0171")
    assert ds.explain("43 00") == ("dgs.v_nocodes", "")
    assert ds.explain("NO DATA")[0] == "dgs.plug_nodata" and ds.explain("41 0C 1A") is None


def test_a_typed_line_is_never_a_clearing_command():
    from carassistant import addons

    assert {"clear_faults", "clear_all"} == addons.CLEARING
    assert "send" in addons.SESSION and addons.COMMANDS["send"][0] is False


def test_the_command_line_leaves_upper_and_lower_case_to_the_person():
    """No forced capitals on the phone keyboard: what is typed is read either way (``read_only`` makes it upper case for the plug)."""
    page = (Path(__file__).resolve().parents[1] / "carassistant/app/carassistant/templates/_diag_session.html").read_text(encoding="utf-8")
    assert 'name="line"' in page and 'autocapitalize="none"' in page and 'autocapitalize="characters"' not in page
    assert ds.read_only("atrv") == ds.read_only("AT RV") == "ATRV"


@pytest.fixture()
def clock(monkeypatch):
    """The clock of the sessions, turned by hand."""
    at = [1000.0]
    monkeypatch.setattr(ds, "time", SimpleNamespace(monotonic=lambda: at[0]))
    return at


@pytest.fixture()
def timed(clock):
    ds._SESSIONS.pop(VID, None)
    sid = ds.open_session(VID, ADDON)
    say(sid, state="connected")

    def wait(seconds: float):
        """So long goes by, the plugin saying every few seconds that it is there."""
        while seconds > 0:
            step = min(seconds, 20)
            clock[0] += step
            seconds -= step
            say(sid)

    yield sid, wait
    ds._SESSIONS.pop(VID, None)


def test_a_connection_the_person_does_nothing_with_is_let_go_after_five_minutes(timed):
    sid, wait = timed
    wait(200)
    ds.get(VID)  # (the page stays open and asks all the time: that is nothing the person does)
    wait(99)
    assert ds.get(VID)["state"] == "connected"
    wait(2)
    assert ds.get(VID)["state"] == "closed" and say(sid) == {"open": False}


def test_a_press_or_a_typed_line_and_a_job_that_ends_begin_the_five_minutes_again(timed):
    sid, wait = timed
    wait(200)
    ds.acted(VID, "other")  # (another plugin's button says nothing about this connection)
    ds.acted(VID, ADDON)
    wait(299)
    assert ds.get(VID)["state"] == "connected"
    say(sid, busy="scan")
    wait(1000)  # never while something runs
    assert ds.get(VID)["state"] == "connected"
    say(sid, busy="")  # the job came to its end
    wait(299)
    assert ds.get(VID)["state"] == "connected"
    wait(2)
    assert ds.get(VID)["state"] == "closed"
    ds.acted(VID, ADDON)
    assert ds.get(VID)["state"] == "closed"  # what is over stays over


@pytest.mark.parametrize("how", ["failed", "disconnect", "lost"])
def test_five_minutes_after_a_connection_ended_its_messages_are_gone(timed, clock, how):
    sid, _wait = timed
    say(sid, lines=[{"d": "rx", "t": "OK"}])
    if how == "failed":
        say(sid, state="failed", reason="no_car")
    elif how == "disconnect":
        ds.close(VID)
    else:
        clock[0] += ds.LOST_S + 1  # the plugin is silent from now on
    before = ds.revision(VID)
    clock[0] += 250
    assert ds.get(VID)["lines"] and ds.get(VID)["state"] in ("failed", "closed")
    clock[0] += 60
    assert ds.get(VID) is None and ds.revision(VID) == "-" != before
    assert ds.ended(VID) is not None and ds.ended(VID) is None  # what was asked inside it still ends with it, once
    assert say(sid) == {"open": False}
    again = ds.open_session(VID, ADDON)
    assert again != sid and ds.get(VID)["state"] == "connecting"
