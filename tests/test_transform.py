"""The conversion of a plugin's values (transform.py): one Jinja expression per field, in a sandbox, applied before the checks."""

import pytest

from carassistant import transform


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
