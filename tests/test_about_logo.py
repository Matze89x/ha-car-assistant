"""The animated logo of the About page takes the colours of the design (the moving lines stay): the classic design keeps the original, a design with a colour of its own recolours it."""


def test_the_logo_is_recoloured_for_a_design_with_a_colour_of_its_own(client):
    classic = client.get("/about-logo.svg")
    assert classic.status_code == 200 and "#e2001a" in classic.text and "@keyframes flow" in classic.text
    client.post("/settings/theme", data={"theme": "custom-light"}, headers={"Origin": "http://testserver"})
    client.post("/settings/accent", data={"accent": "#0a5ee0", "ajax": "1"}, headers={"Origin": "http://testserver"})
    mine = client.get("/about-logo.svg").text
    assert (
        "#e2001a" not in mine and "@keyframes flow" in mine and "#0a60e5" in mine.lower()
    )  # (the frame colour of the design colour, see themes.frame_colours)


def test_a_light_design_gets_a_white_tile_and_a_dark_car(client):
    light = client.get("/about-logo.svg?s=light").text
    assert "#171a21" not in light and "#ffffff" in light and "@keyframes flow" in light
