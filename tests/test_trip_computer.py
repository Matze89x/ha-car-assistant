"""The values of the car's own trip computer belong to a trip only when they can be its own: speed times duration is the length it drove."""

from carassistant import trips


def test_values_of_another_drive_do_not_fit():
    assert not trips.computer_fits(2.7, 11, 7.0)  # half a kilometre said, seven driven
    assert not trips.computer_fits(44, 36, 13.0)  # 26 km said, 13 driven
    assert trips.computer_fits(26, 16, 7.0)
    assert trips.computer_fits(30, 14, 7.8)


def test_without_both_there_is_nothing_to_compare():
    for avg, minutes, km in ((None, 11, 7.0), (2.7, None, 7.0), (None, None, 7.0), (2.7, 11, None)):
        assert trips.computer_fits(avg, minutes, km)
