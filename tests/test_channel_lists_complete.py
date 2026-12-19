"""Every channel of the Plugin API must appear in every list that shows channels: a new channel that is forgotten in one list lands in the wrong group
(or nowhere). The lists with their own guard: icons (test_car_data_choice), Home Assistant slots (test_habridge), the connection map's catalogue
(test_linkmap_zoom). This one guards the groups of the channel picker (``items.CATEGORY``)."""

from carassistant import connectors, items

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
