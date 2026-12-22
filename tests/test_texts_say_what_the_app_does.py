"""A few app texts describe what the app does. They have to be true, in all four built-in languages."""

import pytest

from carassistant import i18n

LANGUAGES = ("en", "de", "pl", "fr")


def text(lang: str, key: str, **values) -> str:
    return i18n.translator(lang)(key, **values)


@pytest.mark.parametrize(
    "lang,gone", [("en", "recovery"), ("de", "Wiederherstellungscode"), ("pl", "odzyskiwania"), ("fr", "codes de secours")]
)
def test_the_account_hint_of_the_setup_promises_no_recovery_codes(lang, gone):
    assert gone not in text(lang, "setup.account_hint")


@pytest.mark.parametrize("lang,who", [("en", "administrator"), ("de", "Administrator"), ("pl", "administrator"), ("fr", "administrateur")])
def test_a_forgotten_password_is_set_by_the_administrator(lang, who):
    assert who in text(lang, "login.forgot_where")


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_note_about_kept_log_lines_names_no_setting_that_does_not_exist(lang):
    note = text(lang, "dbg.keep", n=1000, d=7)
    assert "1000" in note and "7" in note and "→" not in note


@pytest.mark.parametrize(
    "lang,gone", [("en", "new approval"), ("de", "neue Freigabe"), ("pl", "nowego zatwierdzenia"), ("fr", "nouvelle approbation")]
)
def test_the_warning_about_custom_js_asks_for_no_second_approval(lang, gone):
    assert gone not in text(lang, "fil.custom_js_warn")


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_general_fault_catalog_is_named_obdex(lang):
    assert "OBDex" in text(lang, "fc.srcv.obdb") and "OBDex" in text(lang, "fc.src.obdb")
