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
