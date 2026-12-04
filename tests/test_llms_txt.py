"""``docs/llms.txt`` - the index of the manual for AI assistants (https://llmstxt.org): it is the first thing an assistant reads when a person says "write me a
plugin", so it has to keep its promises. The format is the one of the standard, every address leads to a file of the repository (or to the website), and the numbers
it states for drives are the numbers the code works with - a drift between the index, the pages for assistants and the code is exactly the mistake that makes an
assistant write a plugin that sends the wrong thing."""

import re
from pathlib import Path

import pytest

from carassistant import connectors, links, trips

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
RAW = "https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/"
TEXT = (DOCS / "llms.txt").read_text(encoding="utf-8")
ITEM = re.compile(r"^- \[[^\]]+\]\((https://[^)\s]+)\): \S.*$")
NUMBER_WORDS = {"ten": 10, "zehn": 10}


def _number(text: str) -> float:
    text = text.replace(",", ".")
    return float(NUMBER_WORDS[text]) if text in NUMBER_WORDS else float(text)


def test_the_index_has_the_format_of_the_standard():
    lines = TEXT.split("\n")
    assert lines[0] == "# Car Assistant" and [line for line in lines if line.startswith("# ")] == [
        "# Car Assistant"
    ]  # exactly one H1: the name
    assert lines[1] == "" and lines[2].startswith("> ") and not lines[2].startswith("> >")  # then the summary as one quote
    headings = [line for line in lines if line.startswith("##")]
    assert headings == [
        "## Start here",
        "## The contract",
        "## Share it",
        "## Examples",
        "## Optional",
    ]  # "Optional" last: it may be skipped
    first_section = lines.index(headings[0])
    for line in lines[first_section:]:
        assert line == "" or line.startswith("## ") or ITEM.match(line), line  # below the first heading only lists of links with a note
    assert TEXT.endswith("\n") and not TEXT.endswith("\n\n")
    assert TEXT.isascii(), "a file for machines: plain characters only"


def test_every_address_of_the_index_leads_to_a_file_of_the_repository_or_to_the_website():
    addresses = re.findall(r"\]\((https://[^)\s]+)\)", TEXT)
    assert len(addresses) == len(set(addresses)) >= 10  # every page once
    pages = set()
    for address in addresses:
        if address == links.SITE_URL:
            continue
        assert address.startswith(RAW), address
        path = address[len(RAW) :]
        assert (DOCS / path).is_file(), address
        assert not path.endswith(".de.md"), f"{address}: the index is English, the German pages are reached through the language line"
        pages.add(path)
    for must in (
        "plugin-ai.md",  # the brief and the rules for an assistant
        "start-here.md",
        "plugin-guide.md",
        "api.md",  # the contract
        "plugins.md",
        "sources.md",
        "publish.md",
        "examples/push_data.py",
    ):
        assert must in pages, f"{must} is missing in docs/llms.txt"


@pytest.mark.parametrize(
    ("page", "points", "gap", "short", "stop"),
    [
        (
            "llms.txt",
            r"at most (\d+) points per request",
            r"more than (\w+) minutes ends a drive",
            r"less than ([\d.]+) km",
            r"within (\d+) m for (\d+) minutes",
        ),
        (
            "plugin-ai.md",
            r"up to (\d+) per request",
            r"more than (\w+) minutes ends a drive",
            r"less than ([\d.]+) km",
            r"within (\d+) m for (\d+) minutes",
        ),
        (
            "plugin-ai.de.md",
            r"bis zu (\d+) je Anfrage",
            r"mehr als (\w+) Minuten beendet eine Fahrt",
            r"unter ([\d,]+) km",
            r"(\d+) Minuten lang aus einem Umkreis von (\d+) m",
        ),
    ],
)
def test_the_numbers_for_drives_are_the_numbers_of_the_code(page, points, gap, short, stop):
    text = (DOCS / page).read_text(encoding="utf-8")

    def found(pattern):
        match = re.search(pattern, text)
        assert match, f"{page}: nothing like {pattern}"
        return [_number(g) for g in match.groups()]

    assert found(points) == [connectors.MAX_TRACK_POINTS]
    assert found(gap) == [trips.TRIP_GAP.total_seconds() / 60]
    assert found(short) == [trips.TRIP_MIN_KM]
    values = found(stop)
    if page.endswith(".de.md"):  # "15 Minuten lang aus einem Umkreis von 250 m": the other way round
        values = values[::-1]
    assert values == [trips.STOP_RADIUS_M, trips.STOP_MIN.total_seconds() / 60]  # the radius, then the minutes
    for name in ("plugin-ai.md", "plugin-ai.de.md"):  # the table of mistakes names the same size of a request
        assert re.search(rf"(?:up to|bis) {connectors.MAX_TRACK_POINTS} (?:points|Punkte)", (DOCS / name).read_text(encoding="utf-8")), name


def test_the_rule_for_the_ignition_stands_everywhere_an_assistant_may_read_it():
    """A start-stop engine stops at every red light: an ignition worked out from the engine cuts one drive into several trips
    (tests/test_trip_source.py sends exactly that). The index, the API page and the page for assistants - in both languages - say so."""
    for page in ("llms.txt", "api.md", "api.de.md", "plugin-ai.md", "plugin-ai.de.md"):
        text = (DOCS / page).read_text(encoding="utf-8")
        assert re.search(r"start-stopp?", text, re.IGNORECASE), f"{page}: the start-stop engine is not named"
    for page in ("llms.txt", "api.md", "plugin-ai.md"):
        assert "X-Plugin-Version" in (DOCS / page).read_text(encoding="utf-8"), page


def test_the_pages_name_the_address_of_the_index():
    address = f"{links.SITE_URL}llms.txt"
    for page in ("plugin-ai.md", "plugin-ai.de.md"):
        assert address in (DOCS / page).read_text(encoding="utf-8"), page
