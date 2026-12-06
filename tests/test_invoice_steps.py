"""The three steps of a paper (docs/design.md, "The steps of a paper"): 1. what was read - everything the reading found, to look at, 2. the category it is saved
in, 3. the form of that entry with all its fields, filled in as far as the paper said. Every step has Cancel at the left and Next (at the end Save) at the right;
nothing is saved before the last step."""

import re

from carassistant import db, entities, modules
from test_invoice import ARAL, INSURANCE, WORKSHOP
from test_web import create_vehicle, slug

GUESS = "Foo GmbH\nDatum 01.11.2026\nBremsen 10,00\nBelag 55,50\n"  # no label: the biggest figure is only a guess
LEASING = "Example Bank GmbH\nRechnungsdatum 01.11.2026\nLeasingrate November\nGesamtbetrag 299,00 EUR\n"


def _paper(client, text=WORKSHOP, vid=None):
    """A paper that was uploaded and read (on a new car, or on ``vid``) -> (car id, the address of the car, paper id)."""
    vid = vid or create_vehicle(client, "Steps Car")
    base = f"/v/{slug(vid)}"
    assert client.post(f"{base}/invoices", files={"file": ("paper.txt", text.encode(), "text/plain")}).status_code == 303
    return vid, base, _last(vid)


def _last(vid):
    with db.tx() as conn:
        return conn.execute("SELECT MAX(id) FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()[0]


def _row(doc_id):
    with db.tx() as conn:
        return conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()


def _input(page, name):
    """The first input (or select) of a form field, as it is written in the page ('' when there is none)."""
    hit = re.search(rf'<(?:input|select)[^>]*name="{name}"[^>]*>', page)
    return hit.group(0) if hit else ""


def _radios(page):
    """The radio buttons of the second step, as they are written in the page."""
    return re.findall(r'<input type="radio" name="choice"[^>]*>', page)


# ------------------------------------------------------------------ step 1: what was read


def _facts(page):
    """What the card of the first step shows: every label with its value (a value as it is written in the page, without its tags)."""
    card = re.search(r'<section class="card inv-doc">(.*?)</section>', page, re.S)[1]
    return {label: re.sub(r"<[^>]+>", "", value).strip() for label, value in re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", card, re.S)}


def _card(page):
    return re.search(r'<section class="card inv-doc">(.*?)</section>', page, re.S)[1]


def test_step_one_shows_everything_that_was_read_and_has_nothing_to_type(client):
    _, base, doc = _paper(client)
    page = client.get(f"{base}/invoices/{doc}").text
    assert "Step 1 of 3" in page and "What was read?" in page and "the figures add up" in page
    facts = _facts(page)
    assert facts["Sender"] == "Autohaus Beispiel GmbH" and facts["Number"] == "2026-0815"
    assert facts["Total"] == "277.03 €" and facts["Net"] == "232.80 €" and facts["VAT"] == "44.23 €"
    assert "2026" in facts["Date"] and "86" in facts["Odometer"] and facts["Looks like"] == "Service" and facts["Read from"] == "Text file"
    assert not re.search(r"<(?:input|select|textarea)\b", _card(page))  # nothing to type here: the fields are the ones of the last step
    assert f'<a class="button primary" href="{base}/invoices/{doc}/category">' in _card(page)  # Next is a link to the second step


def test_step_one_of_a_paper_with_nothing_read_says_so(client):
    vid = create_vehicle(client, "Blank Car")
    base = f"/v/{slug(vid)}"
    client.post(f"{base}/invoices", files={"file": ("photo.jpg", b"not really a picture", "image/jpeg")})
    page = client.get(f"{base}/invoices/{_last(vid)}").text
    facts = _facts(page)
    assert "Nothing could be read" in page
    assert [facts[k] for k in ("Date", "Total", "Sender", "Number")] == ["–"] * 4  # a dash where nothing was found
    assert "Net" not in facts and "VAT" not in facts and "Odometer" not in facts  # what nothing was found for stays away


def test_a_total_that_is_only_a_guess_says_so_and_stands_in_yellow_in_the_last_step(client):
    _, base, doc = _paper(client, GUESS)
    page = client.get(f"{base}/invoices/{doc}").text
    assert "the biggest figure on the page" in page and "the figures add up" not in page
    form = client.get(f"{base}/e/service?invoice={doc}").text
    assert 'class="scan-hit scan-unsure"' in _input(form, "cost")  # the person is asked to compare it ...
    assert 'class="scan-hit"' in _input(form, "date")  # ... and only that
    sure = client.get(f"{base}/e/service?invoice={_paper(client)[2]}").text
    assert "scan-unsure" not in sure


def test_the_first_step_has_no_form_and_changes_nothing(client):
    _, base, doc = _paper(client)
    before = tuple(_row(doc))
    assert client.post(f"{base}/invoices/{doc}", data={"vendor": "Typed", "amount": "1"}).status_code == 405
    client.get(f"{base}/invoices/{doc}")
    assert tuple(_row(doc)) == before  # looking at what was read keeps nothing and saves nothing


def test_step_one_of_a_refuel_receipt_shows_what_the_pump_said(client):
    _, base, doc = _paper(client, ARAL)
    page = client.get(f"{base}/invoices/{doc}").text
    assert "Read from the receipt" in page
    facts = _facts(page)
    assert facts["Looks like"] == "Refuel" and facts["Station"] and facts["Amount"].endswith(" L") and facts["Price per unit"]


def test_step_one_of_a_contract_shows_its_details_too(client):
    _, base, doc = _paper(
        client,
        "Beispiel Leasing GmbH\nLeasingvertrag\nVertragsnummer: LS-123456\nVertragsbeginn: 01.02.2026\nLaufzeit: 36 Monate\nFahrleistung pro Jahr: 10.000 km\n"
        "Mehrkilometer: 0,12 EUR je km\nLeasingsonderzahlung: 2.500,00 EUR\nMonatliche Leasingrate: 299,00 EUR\nKalkulierter Restwert: 9.800,50 EUR\n",
    )
    page = client.get(f"{base}/invoices/{doc}").text
    facts = _facts(page)
    assert "Read from the contract" in page
    assert facts["Rate"] == "299.00 €" and facts["Contract number"] == "LS-123456" and facts["Price per extra kilometre"] == "0.12 €"
    assert facts["Down payment / special payment"] == "2,500.00 €" and facts["Final payment / residual value"] == "9,800.50 €"


# ------------------------------------------------------------------ step 2: the category


def test_step_two_offers_every_place_and_marks_the_one_the_words_point_to(client):
    _, base, doc = _paper(client)
    page = client.get(f"{base}/invoices/{doc}/category").text
    assert "Step 2 of 3" in page and "Which category should it be saved in?" in page and "One-time costs" in page and "Fixed costs" in page
    values = [re.search(r'value="([^"]+)"', r)[1] for r in _radios(page)]
    assert values == ["service", "parts", "mods", "fuel"] + [
        f"fixed:{k}" for k in entities.FIXED_KINDS
    ]  # one of each, "Other" among the fixed costs
    assert [v for v, r in zip(values, _radios(page), strict=True) if " checked" in r] == ["service"] and page.count(
        "<small>Suggested</small>"
    ) == 1


def test_step_two_marks_what_a_policy_or_a_receipt_says(client):
    vid, base, doc = _paper(client, INSURANCE)
    assert 'value="fixed:insurance" checked' in client.get(f"{base}/invoices/{doc}/category").text
    _, _, receipt = _paper(client, ARAL, vid=vid)
    assert 'value="fuel" checked' in client.get(f"{base}/invoices/{receipt}/category").text


def test_a_paper_that_says_nothing_has_no_suggestion_and_asks(client):
    _, base, doc = _paper(client, "Foo GmbH\nDatum 01.11.2026\nGesamtbetrag 12,00\n")
    page = client.get(f"{base}/invoices/{doc}/category").text
    assert not [r for r in _radios(page) if " checked" in r] and "<small>Suggested</small>" not in page  # the person chooses ...
    assert all(" required" in r for r in _radios(page))  # ... and Next waits for it


def test_the_choice_made_in_step_three_stays_when_the_person_steps_back(client):
    _, base, doc = _paper(client)
    page = client.get(f"{base}/invoices/{doc}/category?pick=fixed%3Aleasing").text
    assert 'value="fixed:leasing" checked' in page and 'value="service" checked' not in page
    assert 'value="service" checked' in client.get(f"{base}/invoices/{doc}/category?pick=nonsense").text  # anything else: the suggestion


def test_a_function_that_is_switched_off_is_not_offered_as_a_place(client):
    vid, base, doc = _paper(client)
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "fuel", False)
    page = client.get(f"{base}/invoices/{doc}/category").text
    assert 'value="fuel"' not in page and 'value="service"' in page and 'value="fixed:other"' in page
    back = client.post(f"{base}/invoices/{doc}/category", data={"choice": "fuel"})
    assert (
        back.status_code == 303 and "err.required" in back.headers["location"] and "/category" in back.headers["location"]
    )  # (not offered, not opened)


def test_the_suggestion_is_dropped_when_its_function_is_switched_off(client):
    vid, base, doc = _paper(client)  # the words say Service ...
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "service", False)  # ... the Workshop (service, parts, modifications) is off
    page = client.get(f"{base}/invoices/{doc}/category").text
    assert [re.search(r'value="([^"]+)"', r)[1] for r in _radios(page)][:2] == ["fuel", "fixed:tax"]
    assert not [r for r in _radios(page) if " checked" in r] and "<small>Suggested</small>" not in page


def test_step_two_goes_to_the_form_of_the_chosen_entry(client):
    _, base, doc = _paper(client)
    go = lambda choice: client.post(f"{base}/invoices/{doc}/category", data={"choice": choice})  # noqa: E731
    assert go("service").headers["location"].endswith(f"/e/service?invoice={doc}")
    assert go("parts").headers["location"].endswith(f"/e/parts?invoice={doc}")
    assert go("fuel").headers["location"].endswith(f"/e/fuel?invoice={doc}")
    assert go("fixed:leasing").headers["location"].endswith(f"/e/fixed?invoice={doc}&kind=leasing")
    for wrong in ("", "fixed:", "fixed:nonsense", "nonsense", "fixed", "../etc"):
        got = go(wrong)
        assert got.status_code == 303 and "err.required" in got.headers["location"], wrong  # nothing that is not offered opens a form
    assert "err.required" in client.post(f"{base}/invoices/{doc}/category", data={}).headers["location"]


def test_nothing_is_saved_before_the_last_step(client):
    vid, base, doc = _paper(client)
    client.get(f"{base}/invoices/{doc}")
    client.post(f"{base}/invoices/{doc}/category", data={"choice": "service"})
    client.get(f"{base}/e/service?invoice={doc}")
    with db.tx() as conn:
        for table in ("service", "parts", "mods", "fixed_costs", "fuel"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0, table
    assert _row(doc) is not None  # the paper waits: only the save of the last step uses it up


# ------------------------------------------------------------------ step 3: the form of the entry


def test_step_three_is_the_form_of_the_entry_and_nothing_else(client):
    _, base, doc = _paper(client)
    client.post(f"{base}/e/service", data={"date": "2026-01-05", "title": "Old Oil Change", "cost": "99"})  # an entry that was there before
    page = client.get(f"{base}/e/service?invoice={doc}").text
    assert "Step 3 of 3" in page and "Filled in from the paper" in page and "Old Oil Change" not in page  # the list stays out of the way
    assert "data-add-toggle" not in page and f'<input type="hidden" name="invoice" value="{doc}">' in page
    assert 'value="277.03"' in _input(page, "cost") and 'class="scan-hit"' in _input(page, "cost")  # what was read is framed
    assert f'class="back-btn deep" href="{base}/invoices/{doc}/category?pick=service"' in page


def test_step_three_of_a_fixed_cost_has_the_chosen_kind_locked_and_fills_only_its_fields(client):
    _, base, doc = _paper(client, LEASING)
    page = client.get(f"{base}/e/fixed?invoice={doc}&kind=leasing").text
    assert '<select name="cost_kind" disabled>' in page and '<input type="hidden" name="cost_kind" value="leasing">' in page
    assert 'value="Leasing Example Bank GmbH"' in _input(page, "title") and 'value="299.00"' in _input(page, "cost")
    assert 'value="Example Bank GmbH"' in _input(page, "lessor")  # a leasing has a lessor ...
    assert f'href="{base}/invoices/{doc}/category?pick=fixed%3Aleasing"' in page  # Back: the step it comes from, with the kind kept
    tax = client.get(f"{base}/e/fixed?invoice={doc}&kind=tax").text  # ... a vehicle tax has none: the choice wins over what the words said
    assert '<input type="hidden" name="cost_kind" value="tax">' in tax and 'value="Vehicle tax Example Bank GmbH"' in _input(tax, "title")
    assert 'value="Example Bank GmbH"' not in _input(tax, "lessor")


def _selected(page, name):
    """The value that is selected in a choice of the form."""
    block = re.search(rf'<select name="{name}"[^>]*>(.*?)</select>', page, re.S)
    hit = re.search(r'<option value="([^"]*)" selected', block[1]) if block else None
    return hit[1] if hit else None


def test_a_kind_the_person_chose_starts_with_its_usual_interval_and_only_a_read_one_is_framed(client):
    _, base, doc = _paper(client, "Foo GmbH\nRechnungsdatum 01.11.2026\nGesamtbetrag 99,00 EUR\n")  # a paper that says nothing about it
    for kind, every in (
        ("leasing", "month"),
        ("finance", "month"),
        ("rent", "month"),
        ("insurance", "year"),
        ("tax", "year"),
        ("parking", "once"),
    ):
        page = client.get(f"{base}/e/fixed?invoice={doc}&kind={kind}").text
        assert _selected(page, "every") == every, kind
        assert "scan-hit" not in _input(page, "every"), kind  # the paper did not say it: nothing to frame
    _, base, doc = _paper(client, LEASING)  # a paper that does ("Leasingrate": monthly)
    page = client.get(f"{base}/e/fixed?invoice={doc}&kind=leasing").text
    assert _selected(page, "every") == "month" and "scan-hit" in _input(page, "every")


def test_the_number_of_a_contract_is_no_invoice_note(client):
    _, base, doc = _paper(
        client,
        "Beispiel Leasing GmbH\nLeasingvertrag\nVertragsnummer: LS-123456\nVertragsbeginn: 01.02.2026\nLaufzeit: 36 Monate\nMonatliche Leasingrate: 299,00 EUR\n",
    )
    page = client.get(f"{base}/e/fixed?invoice={doc}&kind=leasing").text
    assert (
        'value="LS-123456"' in _input(page, "lease_no") and "Invoice LS-123456" not in page
    )  # the contract number has its field; "Invoice ..." is for invoices
    _, base, doc = _paper(client, WORKSHOP, vid=None)
    assert "Invoice 2026-0815" in client.get(f"{base}/e/service?invoice={doc}").text  # an invoice keeps its number in the notes


def test_a_kind_that_does_not_exist_falls_back_to_what_the_paper_says(client):
    _, base, doc = _paper(client, INSURANCE)
    assert '<input type="hidden" name="cost_kind" value="insurance">' in client.get(f"{base}/e/fixed?invoice={doc}&kind=nonsense").text
    assert '<input type="hidden" name="cost_kind" value="other">' in client.get(f"{base}/e/fixed?invoice={doc}&kind=other").text


def test_step_three_saves_the_entry_with_the_locked_kind_and_uses_the_paper_up(client):
    vid, base, doc = _paper(client, INSURANCE)
    done = client.post(
        f"{base}/e/fixed",
        data={
            "invoice": str(doc),
            "title": "Insurance",
            "cost_kind": "insurance",
            "cost": "415.31",
            "every": "year",
            "start_date": "2026-01-02",
        },
    )
    assert done.status_code == 303 and "m=inv_booked" in done.headers["location"]
    assert _row(doc) is None
    with db.tx() as conn:
        row = conn.execute("SELECT cost_kind, cost FROM fixed_costs WHERE vehicle_id = ?", (vid,)).fetchone()
    assert (row["cost_kind"], row["cost"]) == ("insurance", 415.31)


def test_every_entry_opens_as_the_third_step(client):
    vid, base, doc = _paper(client)
    _, _, receipt = _paper(client, ARAL, vid=vid)
    for entry, paper in (("parts", doc), ("mods", doc), ("fixed", doc), ("fuel", receipt)):
        page = client.get(f"{base}/e/{entry}?invoice={paper}")
        assert page.status_code == 200 and "Step 3 of 3" in page.text and 'form="inv-cancel"' in page.text, entry
        assert f'<input type="hidden" name="invoice" value="{paper}">' in page.text, entry
        assert "data-add-toggle" not in page.text, entry  # no second way to add something while the paper is open


# ------------------------------------------------------------------ Cancel at the left, Next (Save) at the right - on every step


def test_every_step_has_cancel_at_the_left_and_next_or_save_at_the_right(client):
    _, base, doc = _paper(client)
    for url, main in (
        (f"{base}/invoices/{doc}", "Next"),
        (f"{base}/invoices/{doc}/category", "Next"),
        (f"{base}/e/service?invoice={doc}", "Save"),
    ):
        page = client.get(url).text
        bar = re.search(r'<div class="step-nav">(.*?)</div>', page, re.S)
        assert bar and page.count('<div class="step-nav">') == 1, url  # one row of buttons, at the end of the step
        cancel, primary = bar[1].find('form="inv-cancel"'), re.search(r'class="(?:button )?primary"', bar[1]).start()
        assert 0 <= cancel < primary, url  # Cancel first (left), the main button last (right)
        assert "<span>Cancel</span>" in bar[1] and f"<span>{main}</span>" in bar[1], url
        assert f'<form method="post" action="{base}/invoices/{doc}/delete" id="inv-cancel"' in page, url  # what Cancel submits
        for gone in ("Read again", "Book as", "<span>Open</span>", "<span>Delete</span>"):
            assert gone not in page, (url, gone)


def test_the_old_read_again_route_is_gone(client):
    _, base, doc = _paper(client)
    assert client.post(f"{base}/invoices/{doc}/read").status_code in (404, 405)


def test_cancel_asks_before_it_throws_the_paper_away(client):
    _, base, doc = _paper(client)
    page = client.get(f"{base}/invoices/{doc}").text
    assert 'data-confirm="Throw the paper away? Nothing is saved." data-confirm-ok="Throw away" hidden>' in page


def test_cancel_throws_the_paper_away_and_nothing_is_saved(client):
    vid, base, doc = _paper(client)
    thrown = client.post(f"{base}/invoices/{doc}/delete")
    assert thrown.status_code == 303
    assert thrown.headers["location"].endswith(
        "/e/fixed?m=deleted"
    )  # straight to the fixed costs, with the message (no detour that loses it)
    with db.tx() as conn:
        for table in ("documents", "file_items", "service", "fixed_costs"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0, table
    for url in (f"{base}/invoices/{doc}", f"{base}/invoices/{doc}/category"):
        assert client.get(url).status_code == 404, url


def test_a_paper_of_another_car_cannot_be_used_on_any_step(client):
    _, _, doc = _paper(client)
    foreign = f"/v/{slug(create_vehicle(client, 'Other Car'))}"
    for url in (f"{foreign}/invoices/{doc}", f"{foreign}/invoices/{doc}/category"):
        assert client.get(url).status_code == 404, url
    for url, data in (
        (f"{foreign}/invoices/{doc}/category", {"choice": "service"}),
        (f"{foreign}/invoices/{doc}/delete", {}),
    ):
        assert client.post(url, data=data).status_code == 404, url
    assert _row(doc) is not None  # still there
    assert 'name="invoice"' not in client.get(f"{foreign}/e/service?invoice={doc}").text  # and no form that claims it
