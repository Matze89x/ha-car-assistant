"""A figure and its unit never part (glue.py): a no-break space, in the text of the page only."""

from carassistant.glue import NBSP, glue


def test_a_figure_and_its_unit_are_joined():
    assert glue("<p>651 km · 7,8 h</p>") == f"<p>651{NBSP}km · 7,8{NBSP}h</p>"
    assert glue("<b>4,9 g</b> und 50 %") == f"<b>4,9{NBSP}g</b> und 50{NBSP}%"
    assert glue("<p>1.270,16 € · 10 l/100 km</p>") == f"<p>1.270,16{NBSP}€ · 10{NBSP}l/100{NBSP}km</p>"
    assert glue("<p>3 °C</p>") == f"<p>3{NBSP}°C</p>"


def test_the_unit_in_its_own_tag_is_found_too():
    assert glue('<div>650 <span class="unit">km</span></div>') == f'<div>650{NBSP}<span class="unit">km</span></div>'
    assert glue("<div><b>650</b> km</div>") == f"<div><b>650</b>{NBSP}km</div>"
    assert glue("<td>5</td> <td>km</td>") == "<td>5</td> <td>km</td>"  # not across cells


def test_words_that_only_begin_like_a_unit_stay_alone():
    assert glue("<p>5 mal, 3 Tage, 2 Stationen, 7 lat, 4 hours</p>") == "<p>5 mal, 3 Tage, 2 Stationen, 7 lat, 4 hours</p>"


def test_tags_attributes_scripts_and_styles_are_never_touched():
    html = '<div class="wd s c4 s" title="650 km" data-x="5 g"><script>var a = "5 g";</script><style>.a { top: 5 m }</style></div>'
    assert glue(html) == html
