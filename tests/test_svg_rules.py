"""A rule that sizes EVERY svg inside a box in percent also hits the symbols nested in that box.

``.sh-ring svg { width: 100%; height: 100% }`` was meant for the ring - but the check in its middle is an svg too, and Safari (every browser of an iPhone)
stretched it to the height of the ring: the check sat at the bottom of the ring instead of in the middle. Chrome did not show it, so no browser test of ours
could see it. The rule is written for the thing it means - a CHILD (``.ring > svg``) or a class of its own - and this test keeps it that way."""

import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static"
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
PERCENT_SIZE = re.compile(r"(?:^|;|\s)(?:min-|max-)?(?:width|height)\s*:[^;]*%")
DESCENDANT_SVG = re.compile(r"\S\s+svg(?::[\w-]+(?:\([^)]*\))?)*$")  # ... the last thing is the bare tag svg, after a space: a DESCENDANT
CHILD_SVG = re.compile(r">\s*svg(?::[\w-]+)*$")


def _descendant_svg_rules():
    for css in sorted(STATIC.glob("*.css")):
        text = re.sub(r"/\*.*?\*/", "", css.read_text(encoding="utf-8"), flags=re.S)
        for selector_list, body in RULE.findall(text):
            for selector in (s.strip() for s in selector_list.split(",")):
                if DESCENDANT_SVG.search(selector) and not CHILD_SVG.search(selector):
                    yield css.name, selector, body


def test_no_descendant_svg_rule_sizes_in_percent():
    bad = [f"{name}: {selector}" for name, selector, body in _descendant_svg_rules() if PERCENT_SIZE.search(body)]
    assert not bad, (
        "a rule on every svg in a box also hits the symbols nested in it (Safari stretches them) - write `.box > svg` or give the svg a class:\n"
        + "\n".join(bad)
    )


def test_the_guard_sees_the_old_ring_rule():
    """The pattern itself: the rule that put the check at the bottom of the ring on an iPhone is found, the child form is not."""
    old = ".sh-ring svg { display: block; width: 100%; height: 100%; }"
    new = ".sh-ring > svg { display: block; width: 100%; height: 100%; }"
    ((selector, body),) = RULE.findall(old)
    assert DESCENDANT_SVG.search(selector.strip()) and not CHILD_SVG.search(selector.strip()) and PERCENT_SIZE.search(body)
    ((selector, body),) = RULE.findall(new)
    assert CHILD_SVG.search(selector.strip())
