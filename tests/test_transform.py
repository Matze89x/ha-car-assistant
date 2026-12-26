"""The conversion of a plugin's values (transform.py): one Jinja expression per field, in a sandbox, applied before the checks."""

import pytest
from tests.test_web import create_vehicle

from carassistant import connectors, db, i18n, transform


def test_an_expression_turns_a_raw_value_into_what_the_api_takes():
    rules = {
        "charge_power_kw": 'value | replace(" W", "") | float / 1000',
        "charging": '{{ value == "X" }}',
        "doors": "true if value == 1 else false",
        "outside_temp_c": 'none if value == "unavailable" else value',
        "speed_kmh": "value | float",
    }
    data = {
        "charge_power_kw": "11000 W",
        "charging": "X",
        "doors": {"front_left": 1, "hood": 0},
        "outside_temp_c": "unavailable",
        "speed_kmh": "abc",
    }
    made, left = transform.apply(data, rules)
    assert made == {"charge_power_kw": 11, "charging": True, "doors": {"front_left": True, "hood": False}}
    assert left["outside_temp_c"] == "rule" and left["speed_kmh"].startswith("rule: ")  # never a silent 0
    assert transform.apply(data, {}) == (data, {})


@pytest.mark.parametrize(
    "bad",
    [
        "value.__class__",
        "9 ** 9 ** 9",
        '"a" * 99999999',
        '"%099999999d" % 1',
        "range(9)",
        "value | center(99999999)",
        "{% for x in value %}{% endfor %}",
    ],
)
def test_nothing_but_a_small_calculation_can_be_written(bad):
    with pytest.raises(ValueError):
        transform.run(bad, "x")


def test_one_door_can_have_its_own_expression():
    data = {"doors": {"front_left": 1, "hood": 1}}
    made, _left = transform.apply(data, {"doors.hood": "value == 0"})
    assert made == {"doors": {"front_left": 1, "hood": False}}


@pytest.mark.parametrize(
    ("rule", "value", "made"),
    [
        ("value | byte(0)", 0x1AF8, 0xF8),
        ("value | byte(1)", "1A F8", 0x1A),
        ("value | bit(3)", 8, True),
        ("value | signed(2)", 0xFFFE, -2),
        ("value | text", 0x41423132, "AB12"),
    ],
)
def test_the_helpers_for_data_bytes(rule, value, made):
    assert transform.run(rule, value) == made


def test_every_reason_the_intake_refuses_a_value_for_is_said_in_the_language_of_the_app(client):
    """The Plugin API answers in English; the output box of a row and the raw data say the reason in the language of the app."""
    vid = create_vehicle(client)
    t = i18n.translator("de")
    bad = ["x" * 2000, True, -1e12, [1], {"a": 1}, {"front_left": 5}, {"a": "b"}, 7, "nope", {"lat": "x"}, {"lat": 1}]
    fields = [*connectors.NUMBERS, *connectors.TEXTS, *connectors.BOOLS, "doors", "windows", "lights", "tyre_pressure_bar"]
    fields += ["ignition", "locked", "warnings", "position", "vin", "odometer_km", "measured_at"]
    said: set[str] = set()
    for field in fields:
        for value in bad:
            with db.tx() as conn:
                try:
                    connectors._take(conn, vid, {field: value}, "test", None)
                except connectors.ApiError as exc:
                    said.add(exc.message)
    with db.tx() as conn:
        for warning in ({"text": 1}, {"nonsense": 1}, {"status": "?"}, {"count": 0}, {"first": "?"}, {"priority": 9}, {"odometer_km": "?"}):
            try:
                connectors._take(conn, vid, {"warnings": {"c": warning}}, "test", None)
            except connectors.ApiError as exc:
                said.add(exc.message)
    for named in ({"doors": {"Front": True}}, {"warnings": {"P0420": "x"}}, {"nope": 1}):
        with db.tx() as conn:
            try:
                connectors._take(conn, vid, named, "test", None)
            except connectors.ApiError as exc:
                said.add(exc.message)
    assert any(m.startswith("Unknown field") for m in said) and any("the code 'P0420'" in m for m in said)
    assert len(said) > 30
    assert [m for m in sorted(said) if transform.tr_refusal(m, t) == m] == []
    assert transform.tr_refusal("'ignition' must be true or false.", t) == "„ignition“ braucht true oder false (ja oder nein)"
    assert transform.tr_refusal("something new", t) == "something new"
