"""The app does not get heavier by accident: what a first visit loads has a ceiling (``tools/weight_budget.json``, written by ``tools/weigh.py --budget``).

A release that really needs more raises the ceilings on purpose (``python tools/weigh.py --budget``) and says why in the commit.
"""

from __future__ import annotations

import json
from pathlib import Path

import weigh  # tools/weigh.py (the tools folder is on the path: conftest.py)

BUDGET = Path(weigh.BUDGET)


def test_every_number_stays_under_its_ceiling():
    ceilings = json.loads(BUDGET.read_text(encoding="utf-8"))
    now = weigh.static_weight()
    assert set(now) == set(ceilings), "a number was added or removed: run python tools/weigh.py --budget"
    over = {key: (now[key], ceilings[key]) for key in now if now[key] > ceilings[key]}
    assert not over, (
        f"heavier than allowed (now, ceiling): {over} - slim down, or raise the ceiling on purpose with python tools/weigh.py --budget"
    )


def test_the_ceilings_are_not_far_above_the_truth():
    """A ceiling that was never lowered would let the app grow by half again unnoticed: the margin stays small."""
    ceilings = json.loads(BUDGET.read_text(encoding="utf-8"))
    now = weigh.static_weight()
    loose = {key: (now[key], ceilings[key]) for key in now if ceilings[key] > now[key] * 1.15 + 1}
    assert not loose, f"the ceiling is far above today's number (now, ceiling): {loose} - lower it with python tools/weigh.py --budget"
