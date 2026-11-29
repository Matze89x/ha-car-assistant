"""The status tile (docs/design.md, "Status tile"): the ring that says how many things are in which state - a few arcs round a circle."""

from __future__ import annotations

import math


def ring(parts: list[tuple[str, int]], size: int = 120, stroke: int = 12) -> dict:
    """``parts``: (state, how many) in the order they run round the ring, starting at the top, clockwise. Returns what the template draws: the box ``size``,
    its middle, the ``radius`` of the ring and, for every state that has something, an arc (``dash`` and ``offset`` for ``stroke-dasharray`` /
    ``stroke-dashoffset`` of a circle). A ring of one state is closed; with several, a small gap keeps the arcs apart."""
    live = [(state, n) for state, n in parts if n > 0]
    total = sum(n for _, n in live)
    mid = size / 2
    radius = mid - stroke / 2 - 2
    circ = 2 * math.pi * radius
    gap = 4.0 if len(live) > 1 else 0.0
    arcs: list[dict] = []
    start = 0.0
    for state, n in live:
        length = circ * n / total
        arcs.append({"state": state, "n": n, "dash": f"{max(length - gap, 0.5):.2f} {circ:.2f}", "offset": f"{-start:.2f}"})
        start += length
    return {"size": size, "mid": round(mid, 2), "radius": round(radius, 2), "stroke": stroke, "arcs": arcs, "total": total}
