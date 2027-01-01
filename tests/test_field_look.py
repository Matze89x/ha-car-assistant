from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant"


def test_a_filled_field_stays_dark_and_the_car_window_opens_without_a_ring():
    css = (APP / "static" / "app.css").read_text(encoding="utf-8")
    assert "input:-webkit-autofill, " in css and "input:-webkit-autofill:focus" in css
    assert '<h2 tabindex="-1" autofocus>' in (APP / "templates" / "base.html").read_text(encoding="utf-8")
    assert ".vsw-head h2:focus { outline: none; }" in (APP / "static" / "pc-core.css").read_text(encoding="utf-8")
