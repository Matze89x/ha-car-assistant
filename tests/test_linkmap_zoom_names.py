"""The connection map names every channel and interface in every language of the app, not only English and German (linkmap_names.py)."""

from carassistant import config, i18n, linkmap_names, linkmap_zoom


def test_every_field_and_interface_of_the_map_has_words_in_every_language(monkeypatch):
    others = set(i18n.CATALOGS) - {"en", "de"}
    assert set(linkmap_names.INTERFACES) == others == set(linkmap_names.FIELDS)  # a new language of the app brings the words of the map
    for language in others:
        catalog = i18n.CATALOGS[language]
        own = linkmap_names.FIELDS[language]
        # the name comes from the language itself, not from the English fallback
        assert [k for k in linkmap_zoom.FIELDS if not (k in own or f"iface.{k}" in catalog or f"hab.slot.{k}" in catalog)] == []
        words = linkmap_names.INTERFACES[language]
        assert set(words) == set(linkmap_zoom.INTERFACES), language
        assert all(label and explain for label, explain in words.values())
        monkeypatch.setattr(config, "language", lambda language=language: language)
        t = i18n.translator(language)
        assert [k for k in linkmap_zoom.FIELDS if linkmap_zoom.field_label(k, t) == k] == []
        assert linkmap_zoom.interface_words("track")[0] == words["track"][0]
