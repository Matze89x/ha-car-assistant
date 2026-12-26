"""Every channel of the Plugin API must appear in every list that shows channels: a new channel that is forgotten in one list lands in the wrong group
(or nowhere). The lists with their own guard: icons (test_car_data_choice), Home Assistant slots (test_habridge), the connection map's catalogue
(test_linkmap_zoom). This one guards the groups of the channel picker (``items.CATEGORY``)."""

from pathlib import Path

from carassistant import connectors, items, status

DOCS = Path(__file__).resolve().parents[1] / "docs"

# the channels that really belong to the rest group "Position and vehicle" (not a forgotten group)
INFO = {"place", "position", "street", "vin"}


def test_every_channel_has_its_group_in_the_channel_picker():
    grouped = {n for names in items.CATEGORY.values() for n in names}
    forgotten = sorted(n for n in connectors.CLAIMABLE - {"measured_at"} if n not in grouped and n not in INFO)
    assert forgotten == [], f"a new channel needs its group in items.CATEGORY (or INFO here): {forgotten}"


def test_no_channel_is_in_two_groups():
    seen: dict[str, str] = {}
    for cat, names in items.CATEGORY.items():
        for n in names:
            assert n not in seen, f"{n} is in {seen[n]} and {cat}"
            seen[n] = cat


def test_every_channel_is_selectable_with_icon_example_and_documented():
    """A plugin must be able to take every channel: it is in the picker (CLAIMABLE), has an icon and an example value, and a row in both API docs
    (the single doors, windows and tyres are described with their object)."""
    en, de = (DOCS / "api.md").read_text(), (DOCS / "api.de.md").read_text()
    problems = []
    for n in sorted(connectors.CLAIMABLE - {"measured_at"}):
        base = connectors.channel_parts(n)[0]
        if n not in status.CHANNEL_ICONS:
            problems.append(f"{n}: no icon (status.CHANNEL_ICONS)")
        if not status.CHANNEL_SAMPLES.get(n):
            problems.append(f"{n}: no example (status.CHANNEL_SAMPLES)")
        for name, text in (("api.md", en), ("api.de.md", de)):
            if f"`{base}`" not in text:
                problems.append(f"{n}: not in docs/{name}")
    assert problems == [], problems


def test_a_menu_without_a_list_of_its_own_offers_every_channel_with_a_name():
    from carassistant import addons, habridge_slots

    named = {s.field for s in habridge_slots.SLOTS if s.field in connectors.KNOWN} - {"measured_at"}
    assert set(addons.clean_offers(None)) == named  # (never cut, however many there are)
    assert (
        addons.MAX_OFFERS >= 300 and set(addons.clean_offers(sorted(named))) == named
    )  # a list a package names is not cut below 300 (owner, 2026-12-25)
