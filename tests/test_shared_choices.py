"""A settings page with many rows carries the choices of its channel fields once (addons_web._share_choices)."""

import re

from carassistant.addons_web import _share_choices

OPTIONS = '<option value="">Off</option><optgroup label="G"><option value="a" data-name="A">A</option><option value="b" disabled>B</option></optgroup>'


def _page(n, picked="a"):
    chosen = OPTIONS.replace('value="a" ', 'value="a" selected ')
    one = f'<select name="s0" data-pick data-on="on">{chosen if picked else OPTIONS}</select>'
    rest = "".join(f'<select name="s{i}" data-pick data-on="on">{OPTIONS}</select>' for i in range(1, n))
    return f"<html><body><main>{one}{rest}<select name='other'><option>x</option></select></main></body></html>"


def test_many_equal_lists_are_carried_once_and_the_choice_stays():
    out = _share_choices(_page(20))
    assert out.count('<optgroup label="G">') == 1 and out.count('<template data-opts-list="0">') == 1
    first = re.search(r'<select name="s0"[^>]*data-opts="0">(.*?)</select>', out)[1]
    assert first.count("<option") == 1 and 'value="a" selected' in first
    assert 'name="s1" data-pick data-on="on" data-opts="0"><option value="">Off</option></select>' in out
    assert "<select name='other'><option>x</option></select>" in out  # (a field of another kind stays)


def test_a_small_page_stays_as_it_is():
    page = _page(3)
    assert _share_choices(page) == page


def test_the_lists_stand_inside_the_part_that_is_swapped():
    out = _share_choices(_page(20))
    assert out.index("<template data-opts-list") < out.index("</main>")
    page = _page(20).replace("<main>", "").replace("</main>", "")
    assert _share_choices(page) == page  # (no place for the lists: nothing is taken out)
