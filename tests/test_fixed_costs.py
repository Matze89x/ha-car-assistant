"""Fixed costs (vehicle tax, insurance, ...): when a payment falls due, and what the cost page makes of it."""

from datetime import date, timedelta

from carassistant import db, entities, fuelstats


def add(conn, vid, title, cost, every, start, end=None, kind="tax"):
    return conn.execute(
        "INSERT INTO fixed_costs(vehicle_id, title, cost_kind, cost, every, start_date, end_date) VALUES(?,?,?,?,?,?,?)",
        (vid, title, kind, cost, every, start, end),
    ).lastrowid


def days(payments):
    return [p["date"] for p in payments]


def test_a_monthly_cost_falls_due_on_the_same_day_and_a_short_month_takes_its_last_day(conn, vehicle):
    add(conn, vehicle, "Parking", 50, "month", "2026-01-31")
    got = fuelstats.fixed_payments(conn, vehicle, date(2026, 1, 1), date(2026, 5, 31))
    assert days(got) == ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]


def test_quarterly_half_yearly_and_yearly_payments(conn, vehicle):
    add(conn, vehicle, "Insurance", 120, "quarter", "2025-11-15", kind="insurance")
    add(conn, vehicle, "Club", 30, "halfyear", "2025-12-01", kind="club")
    add(conn, vehicle, "Tax", 200, "year", "2024-03-10")
    got = fuelstats.fixed_payments(conn, vehicle, date(2026, 1, 1), date(2026, 12, 31))
    assert [(p["title"], p["date"]) for p in got] == [
        ("Insurance", "2026-02-15"),
        ("Tax", "2026-03-10"),
        ("Insurance", "2026-05-15"),
        ("Club", "2026-06-01"),
        ("Insurance", "2026-08-15"),
        ("Insurance", "2026-11-15"),
        ("Club", "2026-12-01"),
    ]  # oldest first


def test_a_payment_counts_only_inside_its_own_time(conn, vehicle):
    add(conn, vehicle, "Insurance", 100, "year", "2024-06-01", end="2025-06-01", kind="insurance")  # ended: the 2026 payment is not due
    add(conn, vehicle, "Sticker", 40, "once", "2026-02-01", end="2020-01-01", kind="toll")  # a single payment has no end
    add(conn, vehicle, "Later", 10, "month", "2026-09-01")  # starts in the future
    got = fuelstats.fixed_payments(conn, vehicle, date(2024, 1, 1), date(2026, 6, 30))
    assert [(p["title"], p["date"]) for p in got] == [("Insurance", "2024-06-01"), ("Insurance", "2025-06-01"), ("Sticker", "2026-02-01")]
    assert fuelstats.fixed_payments(conn, vehicle, date(2026, 7, 1), date(2026, 6, 1)) == []  # an upside-down window


def test_the_cost_page_counts_fixed_costs_per_period_and_never_the_future(conn, vehicle):
    add(conn, vehicle, "Parking", 50, "month", "2026-01-15")
    add(conn, vehicle, "Tax", 240, "year", "2026-03-20")
    today = date(2026, 5, 10)  # the May payment of the parking (15th) is not due yet
    rows = {r["key"]: r for r in fuelstats.costs(conn, vehicle, "month", 6, today)}
    assert [rows[k]["fixed"] for k in ("2026-01", "2026-02", "2026-03", "2026-04", "2026-05")] == [50, 50, 290, 50, 0]
    listed = fuelstats.expenses(conn, vehicle, "month", 6, "fixed", today)
    assert [e["date"] for e in listed] == ["2026-04-15", "2026-03-20", "2026-03-15", "2026-02-15", "2026-01-15"]  # newest first
    assert sum(e["cost"] for e in listed) == 440
    assert (
        sum(e["cost"] for e in fuelstats.expenses(conn, vehicle, "month", 6, "fuel", today)) == 0
    )  # another category: no fixed cost in it
    assert sum(e["cost"] for e in fuelstats.expenses(conn, vehicle, "month", 6, "", today)) == 440  # all of them


def test_the_form_checks_the_amount_and_the_dates_and_the_page_shows_the_payments(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Fixed Car")
    url = f"/v/{slug(vid)}/e/fixed"
    first = (date.today() - timedelta(days=40)).isoformat()
    good = {"title": "Vehicle tax", "cost_kind": "tax", "cost": "199,50", "every": "year", "start_date": first}
    assert client.post(url, data={**good, "cost": "0"}).status_code == 400  # nothing to pay
    assert client.post(url, data={**good, "end_date": "2001-01-01"}).status_code == 400  # ends before it starts
    assert client.post(url, data={**good, "title": ""}).status_code == 400
    assert client.post(url, data=good).status_code in (200, 303)
    page = client.get(url)
    assert page.status_code == 200 and "Vehicle tax" in page.text and "199.5" in page.text
    report = client.get(f"/v/{slug(vid)}/report")
    assert "Fixed costs" in report.text and "199" in report.text
    only = client.get(f"/v/{slug(vid)}/report?c=fixed")
    assert "Vehicle tax" in only.text and "Yearly" in only.text
    assert client.get(f"/v/{slug(vid)}/report?c=nonsense").status_code == 200  # an unknown category lists everything


def test_a_single_payment_ignores_an_end_date(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Once Car")
    data = {
        "title": "Toll sticker",
        "cost_kind": "toll",
        "cost": "11",
        "every": "once",
        "start_date": "2026-02-01",
        "end_date": "2026-03-01",
    }
    assert client.post(f"/v/{slug(vid)}/e/fixed", data=data).status_code in (200, 303)
    with db.tx() as conn:
        assert conn.execute("SELECT end_date FROM fixed_costs WHERE vehicle_id = ?", (vid,)).fetchone()[0] is None


def test_the_cost_page_has_two_tabs_with_symbols_and_the_fixed_costs_are_no_page_of_the_list(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db, modules

    vid = create_vehicle(client, "Tab Car")
    base = f"/v/{slug(vid)}"
    for url, current in ((f"{base}/report", "report"), (f"{base}/e/fixed", "fixed")):
        page = client.get(url).text
        tabs = page.split('<nav class="seg-tabs')[1].split("</nav>")[0]
        assert f'href="{base}/report"' in tabs and f'href="{base}/e/fixed"' in tabs and "Overview" in tabs and "Fixed costs" in tabs
        assert (
            tabs.count("<svg") == 2 and f'href="{base}/invoices"' not in tabs
        )  # a symbol on each tab; the invoices have no tab of their own
        assert tabs.count('aria-current="page"') == 1 and (f'href="{base}/e/fixed" class="on"' in tabs) == (current == "fixed")
    assert f"{base}/e/fixed" not in client.get(f"{base}/more").text  # one entry for the costs, not two
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "report", False)
    assert client.get(f"{base}/e/fixed").status_code == 404  # they follow the switch of the cost page


def test_a_card_shows_date_name_kind_and_amount_and_the_rest_sits_behind_details(client):
    """A fixed cost - an insurance has a dozen values - shows only what makes it recognisable; everything else is a spoiler ("Details") on the card."""
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Card Car")
    url = f"/v/{slug(vid)}/e/fixed"
    data = {
        "title": "Example insurance",
        "cost_kind": "insurance",
        "cost": "612.80",
        "every": "year",
        "start_date": "2026-03-01",
        "provider": "Example Insurer",
        "sf_class": "12",
        "notes": "A note of mine",
    }
    assert client.post(url, data=data).status_code in (200, 303)
    page = client.get(url).text
    card = page[page.index('<article class="rec') :]
    card = card[: card.index("</article>")]
    main, more = card.split('<details class="rec-more">')
    assert "Example insurance" in main and "Insurance" in main and "612.80" in main  # the kind and the amount stay in sight
    assert "Example Insurer" not in main and "A note of mine" not in main and "Yearly" not in main
    assert ">Details<" in more and "Example Insurer" in more and "A note of mine" in more and "Yearly" in more


def test_leasing_financing_and_rent_are_kinds_of_fixed_costs(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Lease Car")
    url = f"/v/{slug(vid)}/e/fixed"
    for kind in ("leasing", "finance", "rent", "plan", "services"):
        data = {"title": f"A {kind}", "cost_kind": kind, "cost": "299", "every": "month", "start_date": "2026-01-15"}
        assert client.post(url, data=data).status_code in (200, 303), kind
    page = client.get(url).text
    assert all(
        w in page for w in ("Leasing", "Financing", "Rent / car subscription", "Service plan / warranty", "Services (app, charging card)")
    )
    with db.tx() as conn:
        assert [r[0] for r in conn.execute("SELECT cost_kind FROM fixed_costs WHERE vehicle_id = ? ORDER BY id", (vid,))] == [
            "leasing",
            "finance",
            "rent",
            "plan",
            "services",
        ]


def test_the_scan_button_in_the_header_opens_a_window_that_says_what_happens_to_a_document(client):
    """Scan / upload is a button at the top right of the page (like the Scan button of the vehicle pass) that opens a window of its own: ONE short hint (the
    document is only read, on this server, and deleted when the entry is saved - the rest is in the manual, one (?) behind the title of the window) and the two
    ways in - photograph, or upload a file. There is no card with two buttons on the page itself any more."""
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Scan Car")
    base = f"/v/{slug(vid)}"
    for url in (f"{base}/e/fixed",):
        page = client.get(url).text
        assert 'data-open="invdlg"' in page and 'aria-haspopup="dialog"' in page, url
        from carassistant import icons

        button = page.split('data-open="invdlg"')[1].split("</button>")[0]
        assert "Upload document" in button and icons.ICONS["upload"] in button and icons.ICONS["camera"] not in button, (
            url
        )  # the word and the symbol
        assert "inv-up" not in page, url  # (the card is gone)
        dialog = page.split('<dialog id="invdlg"')[1].split("</dialog>")[0]
        hint = dialog.split('<p class="hint">')[1].split("</p>")[0]
        assert "only read, on this server" in hint and "deleted when you save the entry" in hint, url
        assert len(hint.split("</svg>")[1].strip()) < 120 and "help-link" not in hint, (
            url
        )  # one short line or two; the (?) is not in it ...
        assert "help-link" in dialog.split("</h2>")[0].split('<h2 id="invdlg-t">')[1], url  # ... but behind the title of the window
        assert "Scan" in dialog and "Upload" in dialog and dialog.count('type="file"') == 2, url
        assert 'capture="environment"' in dialog and f'action="{base}/invoices"' in dialog, url
        assert "Photograph or upload a document - nothing is booked" not in page, url  # (the second hint is gone: the window says it)


def test_a_leasing_a_financing_and_a_rent_have_a_contract_that_no_other_kind_keeps(client):
    """The contract of a leasing, a financing or a rent (migration 85): the provider, the number, the kilometres per year that are included, the price of an extra
    kilometre, the down payment, the final payment / residual value and the end. The form offers them (in a block of its own); only these three kinds keep
    them - a cost that is changed to another kind (or comes with them from another kind) has none of it."""
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Contract Car")
    url = f"/v/{slug(vid)}/e/fixed"
    page = client.get(url).text
    assert "Contract details - for the end of the contract and a comparison" in page and page.count("fx-contract") >= 8
    for name in ("lessor", "lease_no", "lease_km", "excess_km_price", "down_payment", "final_payment", "lease_end"):
        assert f'name="{name}"' in page, name
    contract = {
        "lessor": "Example Leasing GmbH",
        "lease_no": "LS-123456",
        "lease_km": "10000",
        "excess_km_price": "0.12",
        "down_payment": "2500",
        "final_payment": "9800.50",
        "lease_end": "2029-01-31",
    }
    base = {"title": "Car lease", "cost_kind": "leasing", "cost": "299", "every": "month", "start_date": "2026-02-01", **contract}
    assert client.post(url, data=base).status_code in (200, 303)
    with db.tx() as conn:
        row = conn.execute("SELECT * FROM fixed_costs WHERE vehicle_id = ?", (vid,)).fetchone()
    assert (row["lessor"], row["lease_no"], row["lease_km"], row["lease_end"]) == ("Example Leasing GmbH", "LS-123456", 10000, "2029-01-31")
    assert (row["excess_km_price"], row["down_payment"], row["final_payment"]) == (0.12, 2500, 9800.5)
    shown = client.get(url).text
    assert "Example Leasing GmbH" in shown and "LS-123456" in shown and "9,800.50" in shown
    # the same entry changed to a tax: the contract is gone; a tax saved with the fields keeps none of them
    assert client.post(f"{url}/{row['id']}", data={**base, "cost_kind": "tax"}).status_code in (200, 303)
    assert client.post(url, data={**base, "title": "Tax", "cost_kind": "tax"}).status_code in (200, 303)
    with db.tx() as conn:
        rows = conn.execute("SELECT * FROM fixed_costs WHERE vehicle_id = ?", (vid,)).fetchall()
    assert len(rows) == 2
    for r in rows:
        assert r["cost_kind"] == "tax" and all(r[name] is None for name in entities.CONTRACT_FIELDS), r["title"]
    # a financing and a rent keep theirs
    for kind in ("finance", "rent"):
        assert client.post(url, data={**base, "title": kind, "cost_kind": kind}).status_code in (200, 303)
    with db.tx() as conn:
        kept = conn.execute("SELECT lessor, final_payment FROM fixed_costs WHERE cost_kind IN ('finance', 'rent')").fetchall()
    assert [tuple(r) for r in kept] == [("Example Leasing GmbH", 9800.5)] * 2
