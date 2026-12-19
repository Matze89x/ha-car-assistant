"""The inspection estimate follows the rule of a COUNTRY (Germany first after 3 years then every 2, Poland 3, 5, then every year, Great Britain 3 then yearly ...),
the country is a server setting (automatic = Home Assistant, else the country of the language) - and where none is known there is no estimate."""

from datetime import date

import pytest

from carassistant import countries, i18n, inspection

REG = "2019-05-17"


def edit_form(client) -> str:
    from tests.conftest import demo_car
    from tests.test_web import slug

    return f"/v/{slug(demo_car(client))}/vehicle?mode=form"


def test_every_country_has_a_rule_that_ends_in_one_steady_distance():
    for code, rule in inspection.RULES.items():
        ages = rule.ages()
        assert ages[0] == rule.first and ages == sorted(set(ages)), code
        assert ages[-1] == rule.steps[-1][0] or len(ages) == 1, code  # the walk arrives exactly where the last distance starts
        assert all(step > 0 for _, step in rule.steps), code
        assert i18n.EN[f"country.{code}"] and i18n.DE[f"country.{code}"], code


@pytest.mark.parametrize(
    ("code", "ages_up_to_12"),
    [
        ("DE", [3, 5, 7, 9, 11]),
        ("PL", [3, 5, 6, 7, 8, 9, 10, 11, 12]),
        ("AT", [3, 5, 6, 7, 8, 9, 10, 11, 12]),
        ("CH", [4, 7, 9, 11]),
        ("GB", [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
        ("FR", [4, 6, 8, 10, 12]),
        ("NL", [4, 6, 8, 9, 10, 11, 12]),
        ("ES", [4, 6, 8, 10, 11, 12]),
    ],
)
def test_the_rules_of_some_countries(code, ages_up_to_12):
    """Walking from one estimate to the next (the day after the date) gives the ages of the rule."""
    start = date.fromisoformat(REG)
    due, seen = inspection.estimate(REG, code, start), []
    while due and due.year - start.year <= 12:
        seen.append(due.year - start.year)
        due = inspection.estimate(REG, code, date.fromordinal(due.toordinal() + 1))
    assert seen == ages_up_to_12


def test_the_estimate_of_germany_stays_as_it_was():
    """3 years, then every 2: from 2019-05 the dates are 2022-05, 2024-05, 2026-05, 2028-05 (the day is taken at most as 28)."""
    assert inspection.estimate("2019-05-31", "DE", date(2021, 1, 1)) == date(2022, 5, 28)
    assert inspection.estimate(REG, "DE", date(2026, 12, 9)) == date(2028, 5, 17)
    assert inspection.estimate(REG, "DE", date(2026, 5, 17)) == date(2026, 5, 17)  # today counts: not yet overdue


def test_poland_goes_to_every_year_after_the_second_inspection():
    assert inspection.estimate(REG, "PL", date(2020, 1, 1)) == date(2022, 5, 17)
    assert inspection.estimate(REG, "PL", date(2022, 6, 1)) == date(2024, 5, 17)
    assert inspection.estimate(REG, "PL", date(2024, 6, 1)) == date(2025, 5, 17)  # 3, 5, then yearly
    assert inspection.estimate(REG, "PL", date(2026, 12, 9)) == date(2027, 5, 17)


def test_no_rule_no_date():
    assert inspection.estimate(REG, "US", date(2026, 1, 1)) is None
    assert inspection.estimate(None, "DE") is None
    assert inspection.estimate("not a date", "DE") is None


def test_the_next_appointment_comes_back_after_the_distance_of_the_age_of_the_car():
    """PL: the inspection of the 3rd year is followed by one after 2 years, from the 5th year on every year; without a rule it is 2 years as always."""
    assert inspection.repeat_years("2019-05-17", "2022-05", "PL") == 2
    assert inspection.repeat_years("2019-05-17", "2024-05", "PL") == 1
    assert inspection.repeat_years("2019-05-17", "2022-05", "DE") == 2
    assert inspection.repeat_years("2019-05-17", "2023-05", "GB") == 1
    assert inspection.repeat_years(None, "2023-05", "PL") == 2
    assert inspection.repeat_years("2019-05-17", "2023-05", "US") == 2


def test_the_country_follows_the_choice_then_home_assistant_then_the_language(client, monkeypatch):
    from carassistant import config, db, ha

    monkeypatch.setattr(ha, "available", lambda: False)
    assert inspection.country() == ""  # English, no Home Assistant: nobody knows
    with db.tx() as conn:
        db.set_setting(conn, "language", "de")
    config.forget_settings()
    assert inspection.country() == "DE"
    with db.tx() as conn:
        db.set_setting(conn, "language", "pl")
    config.forget_settings()
    assert inspection.country() == "PL"
    monkeypatch.setattr(ha, "available", lambda: True)
    monkeypatch.setattr(ha, "country", lambda: "GB")
    assert inspection.country() == "GB"  # Home Assistant knows better than the language
    monkeypatch.setattr(ha, "country", lambda: "US")
    assert inspection.country() == ""  # a country without a rule: no guess from the language
    with db.tx() as conn:
        db.set_setting(conn, countries.SETTING, "FR")
    config.forget_settings()
    assert inspection.country() == "FR"  # the person's choice wins
    with db.tx() as conn:
        db.set_setting(conn, countries.SETTING, countries.NONE)
    config.forget_settings()
    assert inspection.country() == ""
    assert inspection.estimate(REG, None, date(2026, 1, 1)) is None


def test_the_country_is_chosen_on_the_system_tab_and_the_form_names_the_rule(client):
    url = edit_form(client)
    assert client.post("/settings/country", data={"country": "XX"}).status_code == 303  # refused with a message, nothing saved
    assert countries.chosen() == ""
    assert client.post("/settings/country", data={"country": "PL"}).status_code == 303
    assert countries.chosen() == "PL"
    page = client.get("/settings/system").text
    assert 'name="country"' in page and 'value="PL" selected' in page and "Poland (badanie techniczne)" in page
    form = client.get(url).text
    assert "Poland (badanie techniczne): after 3 / 5 years, then every year" in form
    client.post("/settings/language", data={"language": "de"})
    assert "Polen (badanie techniczne): nach 3 / 5 Jahren, danach jedes Jahr" in client.get(url).text
    client.post("/settings/language", data={"language": "pl"})
    assert "Polska (badanie techniczne): po 3 / 5 latach, potem co rok" in client.get(url).text
    assert client.post("/settings/country", data={"country": ""}).status_code == 303  # automatic again
    assert countries.chosen() == ""


def test_without_a_country_the_form_says_where_to_choose_it(client):
    url = edit_form(client)
    form = client.get(url).text
    assert "Settings → System → Region" in form


def test_the_rule_in_words_uses_the_plural_forms_of_the_language():
    pl = i18n.translator("pl")
    assert inspection.rule_text("DE", pl) == "Niemcy (HU / TÜV): po 3 latach, potem co 2 lata"
    assert inspection.rule_text("CH", pl) == "Szwajcaria (MFK): po 4 / 7 latach, potem co 2 lata"
    assert inspection.rule_text("GB", i18n.translator("en")) == "United Kingdom (MOT): after 3 years, then every year"
    assert inspection.rule_text("DE", i18n.translator("de")) == "Deutschland (HU / TÜV): nach 3 Jahren, danach alle 2 Jahre"
