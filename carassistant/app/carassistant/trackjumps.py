"""Jumps of a recorded track: legs whose speed no car can have driven (a wrong or late position). Whoever takes a speed from the positions of a track asks
here first. Nothing stored is changed or removed - it is only left out of what is measured.

A leg is judged against its neighbours, not by a low speed limit (a long fast run on a motorway is real):

* **one wrong position** - the two legs to and from it change the way harder than any car can, and either turn round (**out and back**) or one of them
  is much faster than the legs on both sides of the pair (a position off to the side: the two legs must not back up each other). Both legs are wrong,
  unless one of them goes on as the leg on its other side does (that one is the real way). Between legs longer than ``BLUR_S`` both signs are
  needed for a smaller change,
* **a leap** - much faster than the car could have become from the legs before it AND could have slowed down from for the legs after it (at the first and
  the last leg: the one side there is),
* **faster than** ``MAX_MS`` - always.

Times kept in whole seconds (what the Plugin API stores) can cut up to a second off a leg: a sender every 1.5 s gives legs of 1 and 2 seconds in turn, and
every short one looks half as fast again. A short leg among legs of other lengths is therefore judged by the lowest speed it can have had, and a
change of speed alone - both legs the same way - is no turn.

The leaps are looked for again without the ones already found (several wrong positions in a row hide each other), ``PASSES`` times at most: the time
grows with the length of the track, not with its square.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from itertools import pairwise

MAX_MS = 250 / 3.6
TURN_ACC = 8.0  # m/s2: changing the way harder than this is not driving
LEAP_ACC = 4.0  # m/s2 between the middles of two legs: a one-off peak needs this much up AND down again
LEAP_MIN_MS = 12.0  # ... and at least this much more than the neighbour: positions a second apart scatter by several m/s
BLUR_S = 6.0  # a long leg next door says nothing about the speed longer than this ago: only so much of it counts as time to speed up
BACK_MS = 10.0  # an out-and-back is only looked for from this speed on (a standing car's position wanders to and fro)
BACK_COS = -0.5  # the two ways point more than 120 degrees apart
PASSES = 4  # how often the leaps are looked for
NEAR = 3  # how far to look for what shows that a time was cut to the second
SAME_COS = 0.9  # two ways less than 25 degrees apart: the same way
_EARTH_M = 6371008.8


def jumps(points: Sequence[tuple[float, float, datetime | None]]) -> set[int]:
    """``points``: ``(lat, lon, time or None)`` in order. The indexes ``i`` of the legs ``points[i - 1] -> points[i]`` that are a jump. A leg without two
    times in rising order has no speed: it is not judged and says nothing about its neighbours. Of several positions of one moment the first one is
    judged, the legs to the others share what is found for it."""
    firsts: list[int] = []  # the first position of every moment
    shared: set[int] = set()  # those (counted in ``firsts``) whose moment holds more than one
    was: float | None = None
    for i, (_lat, _lon, when) in enumerate(points):
        t = None if when is None else when.timestamp()
        if t is not None and t == was:
            shared.add(len(firsts) - 1)
        else:
            firsts.append(i)
        was = t
    found = _judge([points[i] for i in firsts], shared)
    return {j for k in found for j in range(firsts[k - 1] + 1, firsts[k] + 1)}


def _judge(points: list[tuple[float, float, datetime | None]], shared: set[int]) -> set[int]:
    """``jumps`` for positions of different moments; ``shared``: the positions whose moment held more than the one."""
    legs: list[tuple[int, float, float, float]] = []  # (index, seconds, m/s to the east, m/s to the north)
    for i in range(1, len(points)):
        (lat1, lon1, t1), (lat2, lon2, t2) = points[i - 1], points[i]
        if t1 is None or t2 is None:
            continue
        dt = t2.timestamp() - t1.timestamp()  # (seconds since 1970: a track may mix times with and without a zone)
        if dt <= 0:
            continue
        east = math.radians((lon2 - lon1 + 180) % 360 - 180) * math.cos(math.radians((lat1 + lat2) / 2)) * _EARTH_M
        legs.append((i, dt, east / dt, math.radians(lat2 - lat1) * _EARTH_M / dt))

    least: dict[int, float] = {}  # leg -> share of its measured speed that it has had at least (only where the time may have been cut)
    if all(t.timestamp().is_integer() for _lat, _lon, t in points if t is not None):
        for k, (i, dt, _x, _y) in enumerate(legs):
            near = legs[max(0, k - NEAR) : k + NEAR + 1]
            # other lengths next to it, or a second with two positions: the sender's times are not whole seconds
            if dt < BLUR_S and any(other[1] != dt or other[0] in shared or other[0] - 1 in shared for other in near):
                least[i] = dt / (dt + 1)

    found = {i for i, _dt, x, y in legs if math.hypot(x, y) * least.get(i, 1.0) >= MAX_MS}

    def outer(k: int, other: int) -> tuple[float, float] | None:
        """The way (east, north in m/s) of the leg next to leg ``k`` on side ``other``; None: there is none, or it is a jump itself."""
        if not 0 <= other < len(legs) or abs(legs[other][0] - legs[k][0]) != 1 or legs[other][0] in found:
            return None
        return legs[other][2], legs[other][3]

    def backed(k: int, other: int) -> bool:
        """Does leg ``k`` go on as the leg next to it on side ``other`` does?"""
        way = outer(k, other)
        return way is not None and math.hypot(way[0] - legs[k][2], way[1] - legs[k][3]) <= LEAP_MIN_MS

    turned: set[int] = set()
    for k, ((i, dt, x, y), (j, dt2, x2, y2)) in enumerate(pairwise(legs)):
        change, mean = math.hypot(x2 - x, y2 - y), (dt + dt2) / 2
        if j != i + 1 or change <= TURN_ACC * min(mean, BLUR_S):
            continue
        a, b = math.hypot(x, y), math.hypot(x2, y2)
        if (i in least or j in least) and x * x2 + y * y2 > SAME_COS * a * b:
            continue  # only the speed differs, and that may be the cut time: the look for leaps judges it
        back = min(a, b) > BACK_MS and x * x2 + y * y2 < BACK_COS * a * b
        around = [math.hypot(*way) for way in (outer(k, k - 1), outer(k + 1, k + 2)) if way]
        aside = bool(around) and max(a, b) > max(around) + LEAP_MIN_MS
        # between long legs the change no car makes would be out of reach: there it takes both signs
        if (back or aside) if change > TURN_ACC * mean else (back and aside):
            if not backed(k, k - 1):
                turned.add(i)
            if not backed(k + 1, k + 2):
                turned.add(j)
    found |= turned

    for _ in range(PASSES):
        more = _leaps([(i, dt, math.hypot(x, y)) for i, dt, x, y in legs if i not in found], least)
        if not more:
            break
        found |= more
    return found


def _leaps(rest: list[tuple[int, float, float]], least: dict[int, float]) -> set[int]:
    """The leaps among the legs ``(index, seconds, m/s)``; ``least``: see ``jumps``."""
    n = len(rest)
    if n < 2:
        return set()

    def gain(k: int, other: int) -> float:
        """How much faster leg ``k`` can be than what is known of its neighbour."""
        return max(LEAP_MIN_MS, LEAP_ACC * (rest[k][1] + min(rest[other][1], BLUR_S)) / 2)

    def reach(order: range, start: float) -> list[float]:
        """For each leg the speed the car can have had there, coming along ``order``."""
        out = [0.0] * n
        prev = order[0]
        out[prev] = start
        for k in order[1:]:
            out[k] = min(rest[k][2], out[prev] + gain(k, prev))
            prev = k
        return out

    ahead = reach(range(n), rest[0][2])
    back = reach(range(n - 1, -1, -1), ahead[-1])  # (the ends take what the other side allows: a leap there backs up nothing)
    ahead = reach(range(n), back[0])
    found: set[int] = set()
    for k, (i, _dt, measured) in enumerate(rest):
        v = measured * least.get(i, 1.0)
        too_fast_from_before = k == 0 or v > ahead[k - 1] + gain(k, k - 1)
        too_fast_for_after = k == n - 1 or v > back[k + 1] + gain(k, k + 1)
        if too_fast_from_before and too_fast_for_after:
            found.add(i)
    return found
