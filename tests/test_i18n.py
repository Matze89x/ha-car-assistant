import re
from pathlib import Path

from carassistant import entities, i18n

APP = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant"


def test_catalogs_have_identical_keys():
    assert set(i18n.EN) == set(i18n.DE), set(i18n.EN) ^ set(i18n.DE)


def test_every_used_key_exists():
    used = set()
    for tpl in (APP / "templates").glob("*.html"):
        used |= set(re.findall(r"_\('([a-z_]+\.[a-z_0-9]+)'", tpl.read_text(encoding="utf-8")))
    for name in ("web.py", "notify.py", "trips.py", "stations.py", "backup.py", "entities.py"):
        text = (APP / name).read_text(encoding="utf-8")
        used |= set(re.findall(r'"((?:err|msg|notify|exp|trips)\.[a-z_0-9]+)"', text))
        used |= set(re.findall(r'"(f\.[a-z_0-9]+)"', text))
    for e in entities.ENTITIES.values():
        used |= {e.title, *(f.label for f in e.fields)}
        if e.empty_hint:
            used.add(e.empty_hint)
        for f in e.fields:
            used |= {f"{f.name}.{c}" for c in f.choices}
    used |= {f"fuel_type.{x}" for x in entities.FUEL_TYPES} | {
        f"tab.{x}" for x in ("overview", "service", "appointments", "tasks", "tires", "mods", "fuel", "report", "trips", "edit")
    }
    used |= {"confirm.delete", "f.lat", "f.lon", "f.bind_odometer", "f.bind_fuel_level", "f.bind_range", "f.bind_tracker"}
    missing = sorted(k for k in used if k not in i18n.EN)
    assert not missing, missing


def test_formatting_and_fallback():
    t = i18n.translator("de")
    assert t("due.in_days", n=3) == "in 3 Tagen"
    assert t("does.not.exist") == "does.not.exist"
    assert i18n.translator("xx")("btn.save") == "Save"


def test_a_language_is_just_a_file(tmp_path, client):
    """locales/<code>.json adds a language: listed, selectable, partial translations fall back to English."""
    import json

    from carassistant import i18n

    (tmp_path / "xx.json").write_text(
        json.dumps({"_name": "Xish", "_date": "%d/%m/%Y", "_dir": "rtl", "nav.home": "Hoom"}), encoding="utf-8"
    )
    (tmp_path / "Bad Name.json").write_text("{}", encoding="utf-8")
    try:
        assert i18n.load_locales(tmp_path) == ["xx"]
        assert i18n.LANGUAGES["xx"] == {"name": "Xish", "date": "%d/%m/%Y", "dir": "rtl"}
        t = i18n.translator("xx")
        assert t("nav.home") == "Hoom" and t("nav.more") == i18n.EN["nav.more"]  # missing key -> English
        assert "Xish" in client.get("/setup/language").text  # offered without any other change
        assert client.post("/settings/language", data={"language": "xx"}).status_code == 303
        page = client.get("/").text
        assert 'lang="xx"' in page and 'dir="rtl"' in page
    finally:
        i18n.CATALOGS.pop("xx", None)
        i18n.LANGUAGES.pop("xx", None)


def _english_of(key: str) -> str | None:
    """The English text a key of a language file is checked against. ``<key>_few`` (a plural form English does not have) is checked against the
    plain / ``_other`` / ``_one`` text of its family."""
    if key in i18n.EN:
        return i18n.EN[key]
    if key.endswith("_few"):
        base = key[: -len("_few")]
        return i18n.EN.get(base) or i18n.EN.get(base + "_other") or i18n.EN.get(base + "_one")
    return None


def test_shipped_locale_files_match_english():
    import json
    import re

    for path in sorted(i18n.LOCALES_DIR.glob("*.json")):
        data = {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("_")}
        for key, text in data.items():
            english = _english_of(key)
            assert english is not None, f"{path.name}: unknown key {key}"
            assert sorted(re.findall(r"\{(\w+)\}", text)) == sorted(re.findall(r"\{(\w+)\}", english)), (
                f"{path.name}: placeholders of {key}"
            )


def test_a_language_file_sets_how_numbers_are_written(tmp_path):
    import json

    (tmp_path / "xy.json").write_text(
        json.dumps({"_name": "Xy", "_decimal": ",", "_group": "\u00a0", "_min_group": 2, "nav.home": "H"}), encoding="utf-8"
    )
    (tmp_path / "xz.json").write_text(json.dumps({"_name": "Xz", "_decimal": "toolong", "_min_group": 9}), encoding="utf-8")
    try:
        assert i18n.load_locales(tmp_path) == ["xy", "xz"]
        assert i18n.number_style("xy") == (",", "\u00a0", 2)
        assert i18n.number_style("xz") == i18n.NUMBER_DEFAULT  # nonsense is not taken over: written the English way
    finally:
        for code in ("xy", "xz"):
            i18n.CATALOGS.pop(code, None)
            i18n.LANGUAGES.pop(code, None)


def test_numbers_are_written_the_way_of_the_language():
    values = [(0, 0), (999, 0), (1234, 0), (12345.678, 1), (-1234567.891, 2), (-0.001, 2), (1234.5, 2)]
    assert [i18n.format_number(v, d, "en") for v, d in values] == ["0", "999", "1,234", "12,345.7", "-1,234,567.89", "0.00", "1,234.50"]
    assert [i18n.format_number(v, d, "de") for v, d in values] == ["0", "999", "1.234", "12.345,7", "-1.234.567,89", "0,00", "1.234,50"]
    assert i18n.decimal_text("12.5", "de") == "12,5" and i18n.decimal_text("12.5", "en") == "12.5"
    assert i18n.format_number(5, 1, "no-such-language") == "5.0"  # an unknown language is written the English way
    i18n.LANGUAGES["pl-test"] = {"name": "P", "date": "%d.%m.%Y", "dir": "ltr", "decimal": ",", "group": "\u00a0", "min_group": "2"}
    try:  # Polish: a no-break space between the groups, none in a four-digit number (1234, but 12 345)
        pl = [i18n.format_number(v, d, "pl-test") for v, d in values]
        assert pl == ["0", "999", "1234", "12\u00a0345,7", "-1\u00a0234\u00a0567,89", "0,00", "1234,50"]
    finally:
        i18n.LANGUAGES.pop("pl-test")


def test_polish_has_a_form_for_one_few_and_many():
    """1 day, 2 days (few), 5 days (many): the count 12-14 and 112 are "many", 22-24 are "few" again."""
    forms = {n: i18n.plural_form("pl", n) for n in (0, 1, 2, 3, 4, 5, 11, 12, 13, 14, 21, 22, 24, 25, 100, 101, 102, 112, 122)}
    assert [n for n, f in forms.items() if f == "one"] == [1]
    assert [n for n, f in forms.items() if f == "few"] == [2, 3, 4, 22, 24, 102, 122]
    assert i18n.plural_form("en", 2) == "other" and i18n.plural_form("de", 1) == "one" and i18n.plural_form("pl-PL", 3) == "few"
    catalog = {"x.days": "{n} dni", "x.days_one": "{n} dzień", "x.days_few": "{n} dni (few)", "x.days_zero": "dziś"}
    i18n.CATALOGS["pl-test"] = catalog
    try:
        t = i18n.translator("pl-test")  # (a language is chosen by its code: the rule of "pl" is the one of "pl-test"'s first part)
        assert [t("x.days", n=n) for n in (0, 1, 2, 5, 12, 22)] == ["dziś", "1 dzień", "2 dni (few)", "5 dni", "12 dni", "22 dni (few)"]
        del catalog["x.days_few"]  # a text without a form of its own for "few" takes the plain one
        assert t("x.days", n=3) == "3 dni"
    finally:
        i18n.CATALOGS.pop("pl-test")


def test_a_text_with_a_count_takes_the_word_for_none_one_or_many_by_itself():
    """German has no "3 T": a day is written out and the word follows the count - "in 1 Tag", "in 25 Tagen", "heute"; the same in English."""
    de, en = i18n.translator("de"), i18n.translator("en")
    assert [de("due.in_days", n=n) for n in (0, 1, 3, 25)] == ["heute", "in 1 Tag", "in 3 Tagen", "in 25 Tagen"]
    assert [de("due.overdue_days", n=n) for n in (1, 2, 50)] == ["1 Tag überfällig", "2 Tage überfällig", "50 Tage überfällig"]
    assert [en("due.in_days", n=n) for n in (0, 1, 3)] == ["today", "in 1 day", "in 3 days"]
    assert [en("cd.overdue_days", n=n) for n in (1, 4)] == ["1 day overdue", "4 days overdue"]
    assert de("ago.min", n=1) == "vor 1 Minute" and de("ago.hours", n=5) == "vor 5 Stunden" and de("lm.days", n=1) == "vor 1 Tag"
    assert en("lm.min", n=1) == "1 minute ago" and en("lm.hours", n=3) == "3 hours ago"
    assert (
        de("btn.save") == "Speichern" and de("due.in_km", n="5 km") == "in 5 km"
    )  # (a text without a count, or with a count that is no number, is as it was)


def test_no_day_hour_or_minute_is_abbreviated_in_the_texts_of_dates_and_ages():
    """The owner: "ich hasse diese Abkürzungen" - "T", "Min.", "Std.", "d", "h" are no words; days, hours and minutes are written out in every text of a due date or
    an age, in every language (the plain texts and the one / few / many forms)."""
    import re

    abbreviation = re.compile(
        r"(?<![A-Za-zÄÖÜäöüßĄĆĘŁŃÓŚŹŻąćęłńóśźż])(T|d|h|Min\.|Std\.|Tg\.|min|hrs|godz\.|dn\.)(?![A-Za-zÄÖÜäöüßĄĆĘŁŃÓŚŹŻąćęłńóśźż])"
    )
    keys = [
        f"{base}{suffix}"
        for base in (
            "due.in_days",
            "due.overdue_days",
            "cd.in_days",
            "cd.overdue_days",
            "ago.min",
            "ago.hours",
            "ago.days",
            "lm.min",
            "lm.hours",
            "lm.days",
        )
        for suffix in ("", "_zero", "_one", "_few", "_other")
    ]
    for lang in ("en", "de", "pl"):
        catalog = i18n.CATALOGS.get(lang, i18n.EN)
        for key in keys:
            if key in catalog:
                text = re.sub(r"\{[a-z]+\}", "", catalog[key])
                assert not abbreviation.search(text), (lang, key, catalog[key])


def test_polish_is_a_shipped_language_with_its_own_numbers_dates_and_money():
    """Polish is a file like any other (locales/pl.json): a comma for the decimals, a no-break space between the groups (but none in a four-digit number),
    day.month.year, and the zloty is written after the number."""
    from carassistant import units

    assert "pl" in i18n.LANGUAGES and i18n.LANGUAGES["pl"]["name"] == "Polski" and i18n.LANGUAGES["pl"]["date"] == "%d.%m.%Y"
    assert i18n.number_style("pl") == (",", " ", 2)
    values = [(999, 0), (1234, 0), (12345.678, 1), (-1234567.891, 2), (1234.5, 2)]
    assert [i18n.format_number(v, d, "pl") for v, d in values] == ["999", "1234", "12 345,7", "-1 234 567,89", "1234,50"]
    assert units.CURRENCY["PLN"] == ("zł", True)
    assert units.Units("metric", "PLN").cur == "zł"


def test_polish_counts_days_hours_and_minutes_in_its_three_forms():
    """1 dzień / 2 dni / 5 dni, 1 minutę / 2 minuty / 5 minut: the form follows the count (12-14 are "many", 22-24 are "few" again)."""
    pl = i18n.translator("pl")
    assert [pl("due.in_days", n=n) for n in (0, 1, 2, 5, 22)] == ["dzisiaj", "za 1 dzień", "za 2 dni", "za 5 dni", "za 22 dni"]
    assert [pl("due.overdue_days", n=n) for n in (1, 3, 12, 25)] == [
        "1 dzień po terminie",
        "3 dni po terminie",
        "12 dni po terminie",
        "25 dni po terminie",
    ]
    from carassistant.status import _count_text  # (the app asks for ago.min_one / ago.min_other, with a form of its own for 2-4)

    assert [_count_text(pl, "ago.min", n) for n in (1, 2, 5, 12, 22, 25)] == [
        "1 minutę temu",
        "2 minuty temu",
        "5 minut temu",
        "12 minut temu",
        "22 minuty temu",
        "25 minut temu",
    ]
    assert [_count_text(pl, "ago.hours", n) for n in (1, 3, 11, 24)] == [
        "1 godzinę temu",
        "3 godziny temu",
        "11 godzin temu",
        "24 godziny temu",
    ]
    assert [pl("rep.every_month_n", n=n) for n in (2, 5, 14, 22)] == ["Co 2 miesiące", "Co 5 miesięcy", "Co 14 miesięcy", "Co 22 miesiące"]
    assert [pl("za.every_months", months=m, n=m) for m in (1, 3, 12, 24)] == [
        "co miesiąc",
        "co 3 miesiące",
        "co 12 miesięcy",
        "co 24 miesiące",
    ]
    assert pl("za.every_both", km="15 000 km", months=24, n=24) == "co 15 000 km lub 24 miesiące"
    assert [pl("files.entries", n=n) for n in (0, 1, 3, 7, 12)] == ["Pusto", "1 wpis", "3 wpisy", "7 wpisów", "12 wpisów"]


def test_polish_is_translated_and_not_a_copy_of_english():
    """Most texts differ from English; what is the same is a name or a technical word (Token, VIN, CCS ...)."""
    import json

    data = {k: v for k, v in json.loads((i18n.LOCALES_DIR / "pl.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    assert len(data) > 3000
    same = [k for k, v in data.items() if v == i18n.EN.get(k)]
    assert len(same) < len(data) * 0.05, same[:20]
    assert all(" " not in data[k] or data[k] != i18n.EN[k] for k in same if len(data[k]) > 25), "a long text is left in English"


def test_the_app_can_be_used_in_polish_with_zloty(client):
    """Every page of the demo car opens in Polish; the money is written in zloty after the number, the date as day.month.year."""
    from tests.conftest import demo_car
    from tests.test_web import slug

    vid = demo_car(client)
    assert client.post("/settings/language", data={"language": "pl"}).status_code == 303
    assert client.post("/settings/units", data={"units": "metric", "currency": "PLN"}).status_code == 303
    queue, seen, text = [f"/v/{slug(vid)}", f"/v/{slug(vid)}/more", "/vehicles", "/about", "/settings/system"], set(), ""
    skip = (
        "logout",
        "delete",
        "export",
        "/api/",
        "/static",
        "/icon",
        "manifest",
        "download",
        "backup",
        "/docs/",
        "/media/",
        "/photo",
        "/video",
        ".ics",
    )
    while queue and len(seen) < 60:
        url = queue.pop(0)
        if url in seen or any(s in url for s in skip):
            continue
        seen.add(url)
        page = client.get(url)
        assert page.status_code < 500, url
        if "text/html" not in page.headers.get("content-type", ""):
            continue
        assert 'lang="pl"' in page.text, url
        text += page.text
        queue += [
            h
            for h in re.findall(r'href="(/[^"#]*)"', page.text)
            if h not in seen and h.startswith(("/v/", "/settings", "/vehicles", "/about"))
        ]
    assert len(seen) > 30
    assert "Pulpit" in text and "Tankowanie" in text  # the Polish words of the dashboard and of a refuel
    assert re.search(r"\d[\d ]*,\d\d ?zł|\d[\d ]*,\d\d zł", text), "no amount in zloty found"
    assert re.search(r"\b\d{2}\.\d{2}\.\d{4}\b", text), "no date as day.month.year found"


def test_the_month_names_come_from_the_language_and_fall_back_to_english():
    """The headings "November 2026", the bars of the odometer and the calendar take the month names from the texts of the language (month.1 ... month.12)."""
    assert i18n.month_names("en")[:2] == ["January", "February"] and i18n.month_names("de")[2] == "März"
    pl = i18n.month_names("pl")
    assert len(pl) == 12 and pl[0] == "Styczeń" and pl[9] == "Październik" and [m[:3].lower() for m in pl[8:11]] == ["wrz", "paź", "lis"]
    assert i18n.month_names("no-such-language") == i18n.month_names("en")


def test_the_week_of_the_trips_widget_names_its_days_in_the_language(client, monkeypatch):
    """The short weekdays are the texts of the language (Mo / Pn / Mon), not the ones of the machine that runs the app."""
    from datetime import date

    from tests.conftest import demo_car

    from carassistant import config, db
    from carassistant.web import _week_km

    vid = demo_car(client)
    for lang, names in (("en", "Mon Tue Wed Thu Fri Sat Sun"), ("de", "Mo Di Mi Do Fr Sa So"), ("pl", "Pn Wt Śr Cz Pt So Nd")):
        monkeypatch.setattr(config, "language", lambda lang=lang: lang)
        with db.tx() as conn:
            rows, _km = _week_km(conn, vid)
        shown = [label for label, _value in rows]
        assert len(shown) == 7 and all(label in names.split() for label in shown), (lang, shown)
        assert shown[-1] == names.split()[date.today().weekday()], (lang, shown)


def test_one_month_is_every_month_and_not_every_1_months():
    """The interval of a maintenance task: one month reads "every month" (a form of its own), 12 months stay "every 12 months"."""
    en, de = i18n.translator("en"), i18n.translator("de")
    assert en("za.every_months", months=1, n=1) == "every month" and en("za.every_months", months=12, n=12) == "every 12 months"
    assert en("za.every_both", km="15,000 km", months=1, n=1) == "every 15,000 km or month"
    assert (
        de("za.every_months", months=1, n=1) == "jeden Monat"
        and de("za.every_both", km="15.000 km", months=6, n=6) == "alle 15.000 km oder 6 Monate"
    )


def test_connection_map_texts_exist_in_every_shipped_language():
    """Every EN text of the connection map (lm.* and lmz.*) has a DE, PL and FR text.

    PL and FR were written by the assistant and may be improved by native speakers.
    """
    import json

    keys = sorted(k for k in i18n.EN if k.startswith(("lm.", "lmz.")))
    assert keys
    assert [k for k in keys if k not in i18n.DE] == []
    for code in ("pl", "fr"):
        data = json.loads((i18n.LOCALES_DIR / f"{code}.json").read_text(encoding="utf-8"))
        assert [k for k in keys if not str(data.get(k, "")).strip()] == [], code
