"""Every channel of the Plugin API is in EVERY list that handles channels - in and out: what a plugin or Home Assistant sends in, what goes out to MQTT and
Home Assistant, the picture of the car, the channel picker, the connection map, the docs. One place says which list a new channel is missing from
(the owner's rule: "every channel in every list"). The lists with a guard of their own stay where they are; this one reads them all together."""

from pathlib import Path

from carassistant import connectors as c
from carassistant import habridge_slots, items, linkmap_zoom, mqtt_ha, status, transform

DOCS = Path(__file__).resolve().parents[1] / "docs"
# the official channels a list does not show on purpose (the reason is named here, not silently skipped)
NOT_IN_PICTURE = {"place", "position", "street", "vin"}  # the place and the position are a card of their own, the VIN is never shown
NOT_IN_MQTT = {
    "position",
    "warnings",
    "lights",
    "tyre_pressure_bar",
    "vin",
    "measured_at",
    "doors",
    "windows",
    "locked",
}  # the closures and the lock have their own binary sensors; the rest is a list or an object


def _base(name: str) -> str:
    return c.channel_parts(name)[0]


def _names() -> set[str]:
    return {_base(n) for n in c.CLAIMABLE} - {"measured_at"}


def _live_keys() -> set[str]:
    return {v[0] for v in c.NUMBERS.values()} | set(c.BOOLS) | {v[0] for v in c.TEXTS.values()}


def _missing(label: str, names, have) -> list[str]:
    return [f"{label}: {n}" for n in sorted(names) if n not in have]


def test_every_channel_is_in_every_list():
    problems: list[str] = []
    names = _names()
    grouped = {n for members in items.CATEGORY.values() for n in members}
    problems += _missing("channel picker (items.CATEGORY)", names - NOT_IN_PICTURE, grouped)
    problems += _missing("icon (status.CHANNEL_ICONS)", names, status.CHANNEL_ICONS)
    problems += _missing("example value (status.CHANNEL_SAMPLES)", names, status.CHANNEL_SAMPLES)
    problems += _missing("connection map (linkmap_zoom.FIELDS)", c.KNOWN - {"measured_at"}, linkmap_zoom.FIELDS)
    problems += _missing("out to MQTT (mqtt_ha.BY_KEY)", _live_keys() - NOT_IN_MQTT, mqtt_ha.BY_KEY)
    api_names = (
        set(c.NUMBERS) | set(c.BOOLS) | {v[0] for v in c.TEXTS.values()}
    )  # the names a plugin sends (Home Assistant reads them under these)
    problems += _missing("in from Home Assistant (habridge_slots)", api_names - NOT_IN_MQTT, {s.field for s in habridge_slots.SLOTS})
    problems += _missing("short texts (transform.TEXT_FIELDS)", {v[0] for v in c.TEXTS.values()}, transform.TEXT_FIELDS)
    api_en = (DOCS / "api.md").read_text()
    api_de = (DOCS / "api.de.md").read_text()
    channels = (DOCS / "channels.md").read_text()
    for name in sorted(names):
        for label, text in (("docs/api.md", api_en), ("docs/api.de.md", api_de), ("docs/channels.md", channels)):
            if f"`{name}`" not in text:
                problems.append(f"{label}: {name}")
    assert problems == [], "a channel is missing from these lists:\n" + "\n".join(problems)
