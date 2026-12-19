"""The head and the foot of a package's own page (``kind: "frame"``) on a phone: below the status bar of an installed web app, one slim line each."""

from pathlib import Path

CSS = (Path(__file__).parent.parent / "carassistant/app/carassistant/static/frame-head.css").read_text()


def test_the_head_keeps_clear_of_the_status_bar_in_an_installed_iphone_app_only():
    block = CSS.split("@media (display-mode: standalone), (display-mode: fullscreen) {")[1]
    assert "@supports (-webkit-touch-callout: none)" in block and "env(safe-area-inset-top" in block.split("}")[0] + block.split("}")[1]


def test_the_foot_is_one_line_on_a_phone_and_clears_the_home_bar():
    phone = CSS.split("@media (max-width: 640px) {")[1].split("\n}")[0]
    assert "#ca-foot { flex-wrap: nowrap" in phone and "#ca-foot .ca-fname { display: none; }" in phone
    assert "env(safe-area-inset-bottom" in phone


def test_a_table_is_a_list_of_cards_on_a_phone():
    css = (Path(__file__).parent.parent / "carassistant/app/carassistant/static/pc-core.css").read_text()
    rows = (Path(__file__).parent.parent / "carassistant/app/carassistant/templates/_table_rows.html").read_text()
    phone = css.rsplit("@media (max-width: 640px) {\n  .tbl-wrap", 1)[1]
    assert ".tbl thead { display: none; }" in phone and "attr(data-l)" in phone and ".tbl td:empty { display: none; }" in phone
    assert 'data-l="{{ cols[loop.index0].label }}"' in rows and "tbl-first" in rows
