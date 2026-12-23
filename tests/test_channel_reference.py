"""The one-page channel reference is written from the code: it must be up to date, and name every channel (docs/channels.md)."""

import runpy
from pathlib import Path

from carassistant import connectors

ROOT = Path(__file__).resolve().parent.parent


def test_the_channel_reference_is_up_to_date_and_names_every_channel():
    tool = runpy.run_path(str(ROOT / "tools" / "channel_reference.py"))
    for lang, name in (("en", "channels.md"), ("de", "channels.de.md")):
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert text == tool["page"](lang), "run: python tools/channel_reference.py"
        for key in connectors.KNOWN:
            assert f"`{key}`" in text, key


def test_the_unit_column_says_what_a_value_is_counted_in():
    tool = runpy.run_path(str(ROOT / "tools" / "channel_reference.py"))
    want = {
        "consumption_kwh_100km": ("kWh/100 km", "kWh/100 km"),
        "consumption_l_100km": ("L or kWh/100 km", "L oder kWh/100 km"),
        "dpf_regen_h_since": ("h", "h"),
        "air_mass_g_s": ("g/s", "g/s"),
        "engine_rpm": ("rpm", "1/min"),
        "nox_ppm": ("ppm", "ppm"),
        "dpf_pressure_hpa": ("hPa", "hPa"),
        "dpf_regen_l_since": ("L", "L"),
        "fuel_amount": ("L, kg or kWh", "L, kg oder kWh"),
    }
    for at, lang in enumerate(("en", "de")):
        cells = [line.split("|") for line in tool["page"](lang).splitlines() if line.startswith("| `")]
        rows = {c[1].strip(): c[3].strip() for c in cells if len(c) > 4}
        for key, units in want.items():
            assert rows[f"`{key}`"] == units[at], (lang, key)


def test_every_number_bool_and_text_channel_reaches_home_assistant():
    """Car -> Home Assistant: no official channel is left out of the published sensors (add it to mqtt_ha.SENSORS and NAMES_DE)."""
    from carassistant import mqtt_ha

    missing = [k for k, v in connectors.NUMBERS.items() if v[0] not in mqtt_ha.BY_KEY]
    missing += [k for k in connectors.BOOLS if k not in mqtt_ha.BY_KEY]
    missing += [k for k, v in connectors.TEXTS.items() if v[0] not in mqtt_ha.BY_KEY]
    assert not missing, missing
    assert all(
        s.name in mqtt_ha.NAMES_DE for s in mqtt_ha.SENSORS if s.key in {v[0] for v in connectors.NUMBERS.values()} | set(connectors.BOOLS)
    ), "a German name is missing"
