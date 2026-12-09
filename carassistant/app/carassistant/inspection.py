"""The rule of the periodic technical inspection (HU / TÜV, MOT, contrôle technique, APK ...) of a country.

It serves ONE thing: to ESTIMATE the next date from the first registration, as long as nobody has entered an appointment (``summary.inspection_estimate``).
It is a guide for an ordinary passenger car - the real date is on the sticker and in the certificate, and an appointment entered by the person always wins.
The country is a server-bound choice (Settings -> System -> Region); left on *automatic* it is the country of Home Assistant, and without it the country the
language belongs to (German -> Germany, Polish -> Poland). Where none is known (English and no Home Assistant, or a country that is not in the table) there is
no estimate - a German rule for a car in another country would only be wrong.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from . import countries


@dataclass(frozen=True)
class Rule:
    """``first``: the age (years after the first registration) of the first inspection. ``steps``: ``(from this age, every n years)`` - the last step whose
    age has been reached holds. The terms are the names the country itself uses (a proper name, not translated)."""

    first: int
    steps: tuple[tuple[int, int], ...]
    term: str

    def every(self, age: int) -> int:
        """The distance to the NEXT inspection of a car that has the inspection at ``age`` years behind it."""
        years = self.steps[0][1]
        for start, step in self.steps:
            if age >= start:
                years = step
        return years

    def ages(self) -> list[int]:
        """The ages of the inspections up to the point where one distance is valid for good: PL -> [3, 5] (then every year), DE -> [3] (then every 2 years)."""
        out = [self.first]
        while out[-1] < self.steps[-1][0]:
            out.append(out[-1] + self.every(out[-1]))
        return out

    def last_every(self) -> int:
        return self.steps[-1][1]


RULES: dict[str, Rule] = {
    "DE": Rule(3, ((3, 2),), "HU / TÜV"),  # 3 years, then every 2
    "AT": Rule(3, ((3, 2), (5, 1)), "Pickerl"),  # 3, 5, then every year
    "CH": Rule(4, ((4, 3), (7, 2)), "MFK"),  # 4, 7, then every 2 years
    "PL": Rule(3, ((3, 2), (5, 1)), "badanie techniczne"),  # 3, 5, then every year
    "GB": Rule(3, ((3, 1),), "MOT"),  # 3 years, then every year
    "IE": Rule(4, ((4, 2), (10, 1)), "NCT"),  # 4, then every 2 years, from 10 years every year
    "FR": Rule(4, ((4, 2),), "contrôle technique"),  # 4 years, then every 2
    "BE": Rule(4, ((4, 1),), "contrôle technique"),  # 4 years, then every year
    "NL": Rule(4, ((4, 2), (8, 1)), "APK"),  # 4, 6, 8, then every year
    "IT": Rule(4, ((4, 2),), "revisione"),  # 4 years, then every 2
    "ES": Rule(4, ((4, 2), (10, 1)), "ITV"),  # 4, then every 2 years, from 10 years every year
    "CZ": Rule(4, ((4, 2),), "STK"),  # 4 years, then every 2
    "DK": Rule(4, ((4, 2),), "syn"),  # 4 years, then every 2
}
COUNTRIES = tuple(RULES)  # the order of the choice: the home countries of the languages first, then the neighbours, then the rest


def country() -> str:
    """The country whose rule counts (``countries.current``); '' where it has no rule: then there is no estimate - a rule of another country would only be wrong."""
    code = countries.current()
    return code if code in RULES else ""


def estimate(first_reg: str | None, code: str | None = None, ref: date | None = None) -> date | None:
    """The next inspection of a car first registered on ``first_reg`` ("2019-05-17") by the rule of the country; ``ref`` is today when omitted. None
    where the date is no date or the country has no rule."""
    rule = RULES.get((country() if code is None else code) or "")
    if rule is None or not first_reg:
        return None
    try:
        start = date.fromisoformat(first_reg[:10])
    except ValueError:
        return None
    ref = ref or date.today()
    age = rule.first
    due = date(start.year + age, start.month, min(start.day, 28))
    while due < ref:
        age += rule.every(age)
        due = date(start.year + age, start.month, min(start.day, 28))
    return due


def repeat_years(first_reg: str | None, due: str, code: str | None = None) -> int:
    """After an inspection that falls due in ``due`` ("2027-06"): in how many years the next one - for an appointment that comes back. The age of the car then
    decides (PL: 2 years after the first, 1 year after that); without a rule or a registration date 2 years, as it always was."""
    rule = RULES.get((country() if code is None else code) or "")
    if rule is None or not first_reg:
        return 2
    try:
        age = int(due[:4]) - int(first_reg[:4])
    except ValueError:
        return 2
    return rule.every(max(age, rule.first))


def rule_text(code: str, t) -> str:
    """The rule in words, in the language of ``t``: "Poland (badanie techniczne): after 3 / 5 years, then every year"."""
    rule = RULES[code]
    return t(
        "insp.rule",
        country=t(f"country.{code}"),
        term=rule.term,
        ages=" / ".join(str(age) for age in rule.ages()),
        every=t("insp.every", n=rule.last_every()),
    )


def first_reg_hint(t) -> str:
    """The small text under *First registration*: which rule the estimate follows - or where to choose the country when there is none."""
    code = country()
    return t("f.first_reg_hint", rule=rule_text(code, t)) if code else t("f.first_reg_hint_nocountry")


def choices(t) -> list[tuple[str, str]]:
    """The countries of the choice (Settings -> System -> Region) as ``(code, "Poland (badanie techniczne)")``, sorted by their name in the language of ``t``."""
    rows = [(code, f"{t(f'country.{code}')} ({rule.term})") for code, rule in RULES.items()]
    return sorted(rows, key=lambda row: row[1].casefold())


def auto_label(t) -> str:
    """What *automatic* finds right now, for the first entry of the choice."""
    code = countries.detected()
    return t(f"country.{code}") if code in RULES else t("region.country_unknown")
