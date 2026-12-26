"""Every sensor the app publishes to Home Assistant has a name in every language of the app (mqtt_ha.NAMES_DE, mqtt_names.py)."""

from carassistant import config, i18n, mqtt_ha, mqtt_names


def test_every_sensor_has_a_name_in_every_language():
    assert set(mqtt_names.NAMES) == set(i18n.CATALOGS) - {"en", "de"}  # a new language of the app brings its sensor names
    wanted = {s.name for s in mqtt_ha.SENSORS} | {"Position"}
    for language in set(i18n.CATALOGS) - {"en"}:
        names = mqtt_ha.names_for(language)
        assert wanted - set(names) == set(), language
        assert set(names) - wanted == set(), language  # nothing left over
        shown = [names[s.name] for s in mqtt_ha.SENSORS]
        assert len(shown) == len(set(shown)), language  # two sensors of one name would share an entity ID
        assert all(language in nouns for nouns, _icon in mqtt_ha.SECOND_NOUN.values()) and language in mqtt_ha.GAS_WORD


def test_the_sensors_of_a_second_energy_are_named_by_it_in_every_language(monkeypatch):
    sensors = [s for s in mqtt_ha.SENSORS if s.key.endswith("_second")]
    for language in i18n.CATALOGS:
        monkeypatch.setattr(config, "language", lambda language=language: language)
        for sensor in sensors:
            gas, _icon = mqtt_ha.second_name(sensor, {"fuel2_type": "lpg"})
            for fuel, (nouns, _symbol) in mqtt_ha.SECOND_NOUN.items():
                name, _icon = mqtt_ha.second_name(sensor, {"fuel2_type": fuel})
                assert name != gas and nouns[language] in name, (language, sensor.key, fuel)
