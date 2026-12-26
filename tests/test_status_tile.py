"""The status tile (docs/design.md): the ring, the tile of the due jobs on the Maintenance page and the tile of the doors and windows ON TOP of the Security page."""

import json
import math
import re
from datetime import date, timedelta

from tests.test_status import seed
from tests.test_web import create_vehicle, slug

from carassistant import db, statustile


def test_the_ring_gives_every_state_with_something_an_arc_that_runs_on_from_the_top():
    ring = statustile.ring([("overdue", 1), ("soon", 2), ("ok", 5), ("none", 0)])
    assert [a["state"] for a in ring["arcs"]] == ["overdue", "soon", "ok"] and ring["total"] == 8  # (a state without anything has no arc)
    circ = 2 * math.pi * ring["radius"]
    assert [round(float(a["offset"]) / -circ * 8) for a in ring["arcs"]] == [0, 1, 3]  # each starts where the one before it ended
    assert round(sum(float(a["dash"].split()[0]) for a in ring["arcs"]) + 3 * 4, 1) == round(circ, 1)  # a small gap between neighbours
    one = statustile.ring([("ok", 4)])
    assert len(one["arcs"]) == 1 and round(float(one["arcs"][0]["dash"].split()[0]), 1) == round(2 * math.pi * one["radius"], 1)  # closed
    assert statustile.ring([("ok", 0)])["arcs"] == []


def test_the_tile_of_the_due_jobs_leads_the_extra_work_page_and_lists_the_due_ones_first(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    today = date.today()
    jobs = (  # (title, months, last done): overdue by about 70 days, due in about 25 days, fine, and one that is muted
        ("Brake fluid", 24, today - timedelta(days=800)),
        ("Oil", 12, today - timedelta(days=340)),
        ("Wipers", 24, today - timedelta(days=30)),
        ("Muted job", 12, today - timedelta(days=400)),
    )
    for title, months, last in jobs:
        client.post(
            f"{base}/maintenance",
            data={
                "title": title,
                "interval_months": str(months),
                "last_date": last.isoformat(),
                **({"muted": "1"} if title == "Muted job" else {}),
            },
        )
    with db.tx() as conn:
        ids = {r["title"]: r["id"] for r in conn.execute("SELECT id, title FROM tasks WHERE vehicle_id = ?", (vid,))}
    page = client.get(f"{base}/maintenance").text
    tile = page[page.index('class="card sh st-warn') : page.index("</section>", page.index('class="card sh st-warn'))]
    assert "1 overdue" in tile and "1 due soon" in tile and "1 in order" in tile  # the headline and the small states
    assert (
        tile.index("Brake fluid") < tile.index("Oil") and "Wipers" not in tile and "Muted job" not in tile
    )  # overdue first; only what is due
    assert f'href="#job-{ids["Brake fluid"]}"' in tile and f'id="job-{ids["Brake fluid"]}"' in page  # a row leads to its card
    assert 'class="sh-ring"' in tile and "<b>2</b>" in tile  # the ring says how many are due
    assert (
        page.index('class="card sh') < page.index('class="za-grid"') and 'class="za-hero"' not in page
    )  # on top of the jobs; the odometer is no hero any more
    assert 'class="sh-foot"' in tile and "Current odometer" in tile  # only a small line
    with db.tx() as conn:  # nothing is due any more: the tile says so
        conn.execute("UPDATE tasks SET last_date = ? WHERE vehicle_id = ?", (today.isoformat(), vid))
    fine = client.get(f"{base}/maintenance").text
    assert 'class="card sh st-ok' in fine and "All in order" in fine and "sh-ring-c b" not in fine


def test_the_tile_of_the_due_jobs_puts_days_and_kilometres_in_one_order_at_the_pace_of_the_car(client):
    """A job in kilometres counts at the car's own pace: 500 km are ten days for a car that drives 50 km a day and fifty days for one that drives 10."""
    from carassistant import summary

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_km, last_km) VALUES(?, 'Oil', 15000, 10000)", (vid,))
        last = summary.add_months(date.today() + timedelta(days=16), -12).isoformat()
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, 'Wipers', 12, ?)", (vid, last))

    def order(first: int, now: int) -> list[str]:
        with db.tx() as conn:
            conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))
            summary.add_odometer(conn, vid, first, (date.today() - timedelta(days=100)).isoformat())
            summary.add_odometer(conn, vid, now, date.today().isoformat())
        page = client.get(f"{base}/maintenance").text
        tile = page[page.index('class="sh-list"') : page.index("</ul>", page.index('class="sh-list"'))]
        return sorted(("Oil", "Wipers"), key=tile.index)

    assert order(19500, 24500) == ["Oil", "Wipers"]  # 50 km a day: the oil is due in ten days, the wipers in sixteen
    assert order(23500, 24500) == ["Wipers", "Oil"]  # 10 km a day: the oil is fifty days away


def test_the_tile_of_the_doors_and_windows_stands_on_top_of_the_security_page_with_the_car_from_above(client):
    vid = create_vehicle(client)
    url = f"/v/{slug(vid)}/security"
    empty = client.get(
        url
    ).text  # the car reports nothing: the car from above stands there all the same (grey), but no tile of the doors (owner 2026-12-22)
    assert "car-top" in empty and "ct-zone open" not in empty and 'class="card sh st-warn' not in empty
    seed(
        vid,
        doors=json.dumps({"front_left": False, "trunk": False}),
        windows=json.dumps({"front_left": True, "sunroof": False}),
        locked="locked",
    )
    page = client.get(url).text
    start = page.index('class="card sh st-warn')
    assert (
        'class="tiles"' not in page and "ov-ic" not in page
    )  # ON TOP and alone: no row of figures after it (the sum of the rows below said nothing new)
    assert "closure-grid" not in page and "zn-card" not in page  # (the car from above shows every door and window: no second list of them)
    tile = page[start : page.index("</section>", start)]
    assert "Front left window open" in tile and "Locked" in tile  # the state in words, the lock is a small state of the tile
    assert 'class="sh-chips"' not in tile and "sh-list" not in tile  # ONE open part: the headline names it, neither a chip nor a list
    assert (
        '<svg class="car-top"' in tile and "ct-zone open" in tile and "ct-zone shut" in tile
    )  # the car from above: the open window red, the closed rest quiet
    assert "status-banner" not in page and "sec-hero" not in page  # (the old banner and the bare heading are gone)
    seed(vid, windows=json.dumps({"front_left": False, "sunroof": False}))
    closed = client.get(url).text
    assert 'class="card sh st-ok' in closed and 'class="sh-chips"' not in closed  # everything closed: nothing to name
    seed(vid, doors=json.dumps({"front_left": True, "front_right": True, "trunk": False}), windows=json.dumps({"front_left": False}))
    several = client.get(url).text.split('class="card sh')[1].split("</section>")[0]
    assert re.search(r"2 open", several)  # several: the count ...
    assert "sh-list" not in several  # the tile has no list of every part ...
    chips = several.split('class="sh-chips"')[1].split('class="sh-body"')[0]
    assert (
        "Front left door" in chips and "Front right door" in chips and "Trunk" not in chips
    )  # ... and every open one is a chip in ONE row under the words (the shut one is not), then the state of the locking
    other = create_vehicle(client, "Lock Only")
    seed(other, locked="unlocked")
    lock_only = client.get(f"/v/{slug(other)}/security").text
    assert (
        'class="card sh st-warn' in lock_only and "Unlocked" in lock_only and "car-top" in lock_only and "ct-zone open" not in lock_only
    )  # only the lock is known: the car from above stands there with grey doors


def _polygon(path: str) -> list[tuple[float, float]]:
    """The outline of a closed path of straight lines (M, H, V, L, Z) and quadratic curves (Q): every curve is cut into ten short straight pieces."""
    points: list[tuple[float, float]] = []
    x = y = 0.0
    for command, numbers in re.findall(r"([MHVLQZ])\s*([-\d. ]*)", path):
        values = [float(n) for n in numbers.split()]
        if command in "ML":
            x, y = values
        elif command == "H":
            x = values[0]
        elif command == "V":
            y = values[0]
        elif command == "Q":
            cx, cy, ex, ey = values
            for step in range(1, 11):
                t = step / 10
                points.append(((1 - t) ** 2 * x + 2 * (1 - t) * t * cx + t * t * ex, (1 - t) ** 2 * y + 2 * (1 - t) * t * cy + t * t * ey))
            x, y = ex, ey
            continue
        if command != "Z":
            points.append((x, y))
    return points


def _reach(points: list[tuple[float, float]], y: float) -> tuple[float, float]:
    """The leftmost and the rightmost x of the shape at the height y."""
    xs = [
        x1 + (y - y1) * (x2 - x1) / (y2 - y1)
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1], strict=True)
        if y1 != y2 and min(y1, y2) <= y <= max(y1, y2)
    ]
    return min(xs), max(xs)


def test_the_car_from_above_is_soft_short_and_its_tyres_stick_out_only_a_little(client):
    vid = create_vehicle(client)
    seed(
        vid,
        doors=json.dumps({"front_left": False, "trunk": False, "hood": False}),
        windows=json.dumps({"front_left": False}),
        locked="locked",
    )
    page = client.get(f"/v/{slug(vid)}/security").text
    start = page.index('<svg class="car-top"')
    svg = page[start : page.index("</svg>", start)]
    body = re.search(r'<path class="ct-body" d="([^"]+)"', svg).group(1)
    assert (
        re.fullmatch(r"[MHVLQZ0-9 .\-]+", body) and "Q" in body
    )  # straight edges and quadratic curves only, the corners ROUNDED (the owner chose the soft draft, 2026-12-07)
    assert 'viewBox="0 0 120 192"' in svg  # and SHORT: 2.4 : 1 like a real car (it was 3.1 : 1 and looked pulled apart)
    assert re.search(r'<mask id="ct-outside">.*?d="' + re.escape(body) + '"', svg, re.S)  # the tyres are drawn only OUTSIDE the body ...
    wheels = re.findall(
        r'<rect class="ct-wheel" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg.split('mask="url(#ct-outside)"')[1]
    )
    assert len(wheels) == 4 and svg.index('mask="url(#ct-outside)"') < svg.index('class="ct-body"')  # ... four of them, under the body
    corners = _polygon(body)
    for x, y, w, h in ((float(n) for n in wheel) for wheel in wheels):
        outer = []
        for step in range(11):  # along the height of the tyre: how far it reaches out of the body
            left, right = _reach(corners, y + h * step / 10)
            outer.append(left - x if x + w / 2 < 60 else x + w - right)
        assert 1 <= max(outer) <= 6, (x, y, outer)  # seen at all, but a sliver: the body stays the car
