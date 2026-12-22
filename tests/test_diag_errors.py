"""The terminal says in words what an error answer means - of a control unit (7F ...) and of the adapter."""

from carassistant import diagsession, i18n


def test_every_error_answer_has_words_in_german_and_english():
    lines = [f"7F 14 {code}" for code in sorted(diagsession._NRC)] + list(diagsession._PLUG)
    for line in lines:
        key, value = diagsession.explain(line)
        for lang in ("en", "de"):
            assert i18n.translator(lang)(key, value=value) != key, (line, lang)


def test_which_answer_counts():
    assert diagsession.explain("7F 22 78 7F 22 31")[0] == "dgs.nrc_31"  # "answer follows", then the refusal
    assert diagsession.explain("7F 14 99") == ("dgs.nrc_other", "99")
    assert diagsession.explain("SEARCHING... UNABLE TO CONNECT")[0] == "dgs.plug_noconnect"
    assert diagsession.explain("NO DATA")[0] == "dgs.plug_nodata"
    assert diagsession.explain("BUS INIT: ...OK") is None and diagsession.explain("BUS INIT: ...ERROR")[0] == "dgs.plug_businit"
    assert diagsession.explain("OK") is None and diagsession.explain("12.4V") is None
