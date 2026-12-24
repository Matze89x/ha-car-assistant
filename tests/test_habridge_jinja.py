"""The older fields of a row of the Home Assistant plugin (attribute, unit, factor, yes words, above, invert, state words) written as ONE Jinja expression:
the row must read exactly what it read before - for every state such an entity says (a word about something else,
which the old fields refused, is not guarded)."""

import pytest

from carassistant import habridge, habridge_jinja

E = "sensor.example"


def _state(value, **attrs):
    return {E: {"entity_id": E, "state": value, "attributes": attrs}}


def _slot(kind=None, key=None, unit=None):
    for slot in habridge.cat.SLOTS:
        if (kind is None or slot.kind == kind) and (key is None or slot.key == key) and (unit is None or slot.unit == unit):
            return slot
    raise AssertionError((kind, key, unit))


@pytest.mark.parametrize(
    ("slot", "opts", "first", "others"),
    [
        (
            ("number", "odometer_km"),
            {"attribute": "total", "unit": "m"},
            ("home", {"total": 5000000}),
            [("away", {"total": 7250000}), ("unavailable", {"total": 9000})],
        ),
        (("number", "odometer_km"), {"scale": 0.001}, ("5000000", {}), [("123456", {}), ("unavailable", {})]),
        (("number", "odometer_km"), {"unit": "mi", "offset": 10.0}, ("100", {}), [("2500.5", {})]),
        (("bool", None), {"yes": ["Engine On", "running"]}, ("engine on", {}), [("Running", {}), ("off", {}), ("engine-on", {})]),
        (("bool", None), {"above": 0.0}, ("7,5", {}), [("0", {}), ("-1", {})]),
        (("bool", None), {"attribute": "ignition"}, ("x", {"ignition": True}), [("x", {"ignition": False}), ("x", {"ignition": "off"})]),
        (
            ("state", None),
            {"words": {"charging": ["Lädt jetzt"], "plugged": ["wartet"]}},
            ("lädt jetzt", {}),
            [("wartet", {}), ("charging", {}), ("disconnected", {})],
        ),
    ],
)
def test_the_expression_reads_what_the_old_fields_read(slot, opts, first, others):
    slot = _slot(*slot)
    new = habridge_jinja.migrated(slot, E, opts, _state(first[0], **first[1]))
    assert new.get("jinja") and set(new) <= {"jinja", *habridge_jinja.KEPT}, new
    for value, attrs in [first, *others]:
        before, after = (habridge.read(slot, E, o, _state(value, **attrs)) for o in (opts, new))
        assert (before.ok, before.value) == (after.ok, after.value), (value, attrs, new, before, after)


def test_what_cannot_be_said_as_an_expression_stays_as_it_is():
    slot = _slot("number", "odometer_km")
    assert habridge_jinja.migrated(slot, E, {}, _state("5")) == {}  # the unit of the entity is converted by itself
    opts = {"scale": 2.0}
    assert habridge_jinja.migrated(slot, E, opts, None) is opts  # nothing to check it against
    assert habridge_jinja.migrated(slot, E, {"scale": 2.0, "jinja": "value"}, _state("5")) == {"scale": 2.0, "jinja": "value"}
    assert habridge_jinja.hidden({"scale": 2.0, "yes": ["a", "b"], "invert": True, "words": {"charging": ["x"]}}) == {
        "scale": "2.0",
        "invert": "1",
        "yes": "a, b",
        "w_charging": "x",
    }


@pytest.mark.parametrize(
    "opts", [{"attribute": "x", "yes": ["on"]}, {"attribute": "x", "yes": ["on"], "invert": True}, {"attribute": "x", "above": 0.0}]
)
def test_an_attribute_that_says_nothing_stays_no_reading(opts):
    slot = _slot("bool")
    new = habridge_jinja.migrated(slot, E, opts, _state("s", x="1"))
    assert new.get("jinja"), new
    for attrs in ({"x": None}, {"x": "unavailable"}, {}):
        assert not habridge.read(slot, E, new, _state("s", **attrs)).ok, (attrs, new)


def test_what_would_read_differently_later_keeps_its_old_fields():
    slot = _slot("number", "odometer_km")
    scaled = {"offset": 100.0}
    assert habridge_jinja.migrated(slot, E, scaled, _state("5", unit_of_measurement="km")) is scaled  # the unit may be switched later
    typed = {"input_text.o": {"entity_id": "input_text.o", "state": "86010", "attributes": {}}}
    assert habridge_jinja.migrated(slot, "input_text.o", scaled, typed) is scaled  # a person types "86.010" another day


def test_an_attribute_alone_is_taken_as_it_is():
    slot = _slot("fault")
    new = habridge_jinja.migrated(slot, E, {"attribute": "code"}, _state("s", code="none"))
    assert new.get("jinja") == "attr['code']"
    assert habridge.read(slot, E, new, _state("s", code="0042")).value == "0042"


def test_a_turned_round_flag_stays_as_it_is():
    """ "Turned round" reads words ("locked", "open") in its own way: no expression says the same for every one of them, so the field stays."""
    opts = {"invert": True}
    assert habridge_jinja.migrated(_slot("bool"), E, opts, _state("on")) is opts
