"""The web app of one car, on a phone: the car's name under the page title is left out (the style sheet says so, and only there)."""

from pathlib import Path

CSS = (Path(__file__).parent.parent / "carassistant/app/carassistant/static/pc-core.css").read_text()


def test_the_car_name_line_is_hidden_only_in_the_web_app_of_one_car_on_a_phone():
    rule = "html.is-app.car-app .ph-s[data-car] { display: none; }"
    assert CSS.count(rule) == 1
    before = CSS.split(rule)[0]
    assert before.rstrip().endswith("@media (max-width: 640px) {")  # phones only: wider screens keep the name
