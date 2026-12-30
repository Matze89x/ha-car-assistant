"""What an ordinary person (rights per person, rights.py) is offered - in a real browser, with the style sheet and the script that leave things out. Somebody who
may only LOOK sees nothing to add, change or delete: every page is walked, and a control that stays must be on the short list of what only reads (deny by
default: a new button fails here until it is named or left out). Somebody who may EDIT is offered nothing that the server keeps for administrators: every link,
button and form of every page is held against the table of rights. Skipped without a Chrome / Chromium."""

import json
import re
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

NAME, SECRET = "onlylooks", "Only-Looks-2026!"
EDITOR = "mayedit"
BOSS = "incharge"
PREPARE = (
    "from carassistant import accounts, db, rights\n"
    "with db.tx() as conn:\n"
    f"    accounts.create_user(conn, '{NAME}', '{SECRET}', admin=False, outside=True, all_cars='view')\n"
    f"    accounts.create_user(conn, '{EDITOR}', '{SECRET}', admin=False, outside=True, all_cars='edit')\n"
    f"    accounts.set_admin(conn, accounts.create_user(conn, '{BOSS}', '{SECRET}', outside=True), True)\n"
    "    db.set_setting(conn, rights.SWITCH, '1')\n"
)

PAGES = (
    "",
    "/vehicle",
    "/fuel",
    "/trips",
    "/trips?tab=analysis",
    "/trips?tab=counters",
    "/trips/1",
    "/maintenance",
    "/service",
    "/parts",
    "/mods",
    "/tires",
    "/appointments",
    "/appointments?day=2026-01-15",
    "/costs",
    "/fixed",
    "/manual",
    "/files",
    "/map",
    "/security",
    "/security?tab=diagnosis",
    "/more",
)

# what stays for somebody who only looks: it reads, moves around the page or concerns their own sign-in
READS = ", ".join(
    (
        ".help-btn",
        ".cur-switch",
        ".rec-back",
        "[data-copy]",
        ".route-btn",
        ".pg-next",
        "[data-map-act]",
        "[data-toggle-panel='#trip-search']",
        "[data-toggle-panel='#trip-export']",
        "[data-toggle-panel='#fuel-export']",
        "[data-toggle-panel='#fuel-settings']",  # (the price sources and who to thank for them; nothing to change for them there)
        "a[href*='/trips/']",  # (the page of a drive)
        "a[href*='/invoices/']",  # (the paper that waits, to look at)
        "[data-open='plan-info']",
        "a[href*='export']",
        "a[href$='.ics']",
        "a[href$='.gpx']",
        "a[download]",
        ".fx-more",  # the menu of a file: for who only looks it holds Open and Download
        "a[href$='/fixed']",  # (from the costs to the list: moving on)
        "a[href*='month=']",
        "a[href*='page=']",
        "form:not([method='post' i]) button",  # a search
        "[data-tab]",
        ".tabs *",
        "#pm-only",
    )
)

LEFT = """JSON.stringify((function () {
  var seen = function (e) { var r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  var short = function (e) { return e.outerHTML.replace(/<svg[\\s\\S]*?<\\/svg>/g, '').replace(/\\s+/g, ' ').slice(0, 160); };
  var out = Array.prototype.filter.call(document.querySelectorAll('main button, main a.button, main a.ghost-btn, main a.icon-btn, main a.trip-pen, main input[type=file], main .wd-addtile'), function (e) {
    return seen(e) && !e.matches(__READS__);
  }).map(short);
  // what is left behind: a card of which only the heading stands, and a line of actions with no action on it
  Array.prototype.forEach.call(document.querySelectorAll('main section.card'), function (c) {
    var h = c.querySelector('h2');
    if (h && seen(c) && c.querySelector('form[method="post" i]') && c.innerText.trim() === h.innerText.trim()) { out.push('only a heading: ' + short(c)); }
  });
  Array.prototype.forEach.call(document.querySelectorAll('main .rec-actions'), function (row) {
    if (seen(row) && !Array.prototype.some.call(row.querySelectorAll('a, button'), seen)) { out.push('empty line of actions: ' + short(row)); }
  });
  return out;
})())""".replace("__READS__", json.dumps(READS))


REACH = """JSON.stringify((function () {
  var shown = function (e, top) { for (; e && e !== top && e !== document.body; e = e.parentElement) { if (getComputedStyle(e).display === 'none') { return false; } } return true; };
  var out = [];
  var take = function (root, top) {
    Array.prototype.forEach.call(root.querySelectorAll('a[href], form, button[formaction]'), function (e) {
      if (!shown(e, top)) { return; }
      if (e.tagName === 'A') { if (e.origin === location.origin) { out.push(['GET', e.pathname]); } return; }
      var post = (e.tagName === 'FORM' ? e.method : e.form && e.form.method) === 'post';
      if (e.tagName === 'FORM' && !Array.prototype.some.call(e.querySelectorAll('button, input, select, textarea'), function (c) { return c.type !== 'hidden' && shown(c, top); })) { return; }
      out.push([post ? 'POST' : 'GET', new URL(e.getAttribute(e.tagName === 'FORM' ? 'action' : 'formaction') || location.pathname, location.href).pathname]);
    });
  };
  take(document.body, null);
  Array.prototype.forEach.call(document.querySelectorAll('[data-open], [data-add-toggle], [data-toggle-panel], [data-eqpanel]'), function (b) {
    if (!shown(b, null)) { return; }
    var id = b.getAttribute('data-open') || b.getAttribute('data-add-toggle'), sel = b.getAttribute('data-toggle-panel');
    var target = id ? document.getElementById(id) : sel ? document.querySelector(sel) : null;
    if (target) { take(target, target); }
  });
  return out;
})())"""


def _rule(method: str, path: str) -> str:
    """What the table of rights asks for on this address (a route that is not named there is for administrators)."""
    from carassistant import entities, rights_table  # (the module registers the {key:entity} part of the addresses)

    exact = rights_table.RULES.get((method, path))
    if exact:
        return exact
    parts = {"int": "[0-9]+", "path": ".+", "entity": "|".join(entities.url_name(k) for k in entities.ENTITIES)}
    for (verb, route), rule in rights_table.RULES.items():
        pieces = re.split(r"(\{[^}]*\})", route)
        pattern = "".join(f"(?:{parts.get(x[1:-1].partition(':')[2], '[^/]+')})" if x.startswith("{") else re.escape(x) for x in pieces)
        if verb == method and re.fullmatch(pattern, path):
            return rule
    return "admin"


def _sign_in(b, base: str, name: str) -> None:
    b.call("Network.clearBrowserCookies")
    b.open(f"{base}/login", 1280, 900, 1, settle=1.0)
    b.run(
        f"var f = document.querySelector('form'); f.querySelector('[name=username]').value = '{name}';"
        f"f.querySelector('[name=password]').value = '{SECRET}'; f.requestSubmit()"
    )
    b.wait_for("!document.querySelector('[name=password]')", seconds=20)


@pytest.fixture(scope="module")
def looks():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    # without the development switch a request from this machine is one from outside: the sign-in page stands in front
    with running_app(extra_env={"CARASSISTANT_DEV": ""}, prepare=PREPARE) as (base, slug, _pk), Browser() as b:
        yield b, base, slug


@pytest.mark.parametrize("width", [390, 1280])
def test_nothing_to_enter_change_or_delete_is_left(looks, width):
    b, base, slug = looks
    _sign_in(b, base, NAME)
    left = {}
    for url in [f"{base}/vehicles", *(f"{base}/v/{slug}{page}" for page in PAGES)]:
        b.open(url, width, 1600, 1, settle=0.6)
        assert b.run("document.body.hasAttribute('data-limited')"), url  # (signed in as the person who only looks)
        found = json.loads(b.run(LEFT))
        if found:
            left[url.removeprefix(base)] = sorted(set(found))
    assert not left, json.dumps(left, indent=1)


@pytest.mark.parametrize("width", [390, 1280])
def test_who_may_edit_is_offered_nothing_of_the_administrators(looks, width):
    b, base, slug = looks
    _sign_in(b, base, EDITOR)
    offered = {}
    for page in ("/vehicles", "/about", "/settings/user", *(f"/v/{slug}{p}" for p in PAGES)):
        b.open(f"{base}{page}", width, 1600, 1, settle=0.6)
        assert b.run("document.body.hasAttribute('data-limited')"), page
        for method, path in {tuple(x) for x in json.loads(b.run(REACH))}:
            if not path.startswith("/static/") and _rule(method, path) == "admin":
                offered.setdefault(f"{method} {path}", []).append(page)
    assert not offered, json.dumps({k: v[:3] for k, v in offered.items()}, indent=1)


# every control of a page, also those in the panels and windows its buttons open - named by what it does, so two people's pages can be compared
CONTROLS = """JSON.stringify((function () {
  var shown = function (e, top) { for (; e && e !== top && e !== document.body; e = e.parentElement) { if (getComputedStyle(e).display === 'none') { return false; } } return true; };
  var main = document.querySelector('main'), out = [];
  var key = function (e) {
    var form = e.form || (e.tagName === 'FORM' ? e : null);
    var to = e.getAttribute('formaction') || e.getAttribute('href') || (e.type === 'submit' && form && form.getAttribute('action')) || '';
    var data = Array.prototype.filter.call(e.attributes, function (a) { return /^data-(open|add-toggle|toggle-panel|fx|tn-|eqpanel|za-|cal|odo|rec-)/.test(a.name); })
      .map(function (a) { return a.name + (a.value ? '=' + a.value : ''); }).join(' ');
    var verb = !to ? '' : e.tagName === 'A' || !form || (form.method !== 'post') ? 'GET' : 'POST';
    var url = to && to.charAt(0) !== '#' ? new URL(to, location.href) : null;
    return [e.tagName.toLowerCase(), verb, url ? (url.origin === location.origin ? url.pathname : url.hostname) : to, data,
      e.name ? e.name + '=' + (e.tagName === 'BUTTON' ? e.value : '') : '', to || data ? '' : e.id || e.className].join('|');
  };
  var take = function (root, top) {
    Array.prototype.forEach.call(root.querySelectorAll('a[href], button, input[type=file], input[type=submit]'), function (e) {
      if (shown(e, top)) { out.push([key(e), e.matches(__READS__)]); }
    });
  };
  take(main, null);
  Array.prototype.forEach.call(document.querySelectorAll('[data-open], [data-add-toggle], [data-toggle-panel], [data-eqpanel]'), function (b) {
    if (!shown(b, null)) { return; }
    var id = b.getAttribute('data-open') || b.getAttribute('data-add-toggle'), sel = b.getAttribute('data-toggle-panel');
    var target = id ? document.getElementById(id) : sel ? document.querySelector(sel) : null;
    if (target) { take(target, target); }
  });
  return out;
})())""".replace("__READS__", json.dumps(READS))


# what an ordinary person who may edit does not get although no address says so: each entry with the reason. A new line here needs one.
ADMINS_ONLY = {
    "button|||data-open=vrestore-dlg||": "restore a car (POST /vehicles/restore)",
    "input||||backup=|": "the file of that window",
    "button|||||wd-done-top": "arranging the start page (POST /widgets)",
    "button|||||wd-toggle": "arranging the start page",
    "button|||||button": "the Cancel of a widget's options, part of arranging",
    "button|||data-tn-rename||": "renaming a name for the whole app (POST /trip-names)",
    "button|||data-tn-delete||": "taking a name off the list of the whole app",
    "button|||data-fx=delete||": "deleting a file (POST /files/delete)",
}


def _controls(b, base: str, name: str, pages: list[str]) -> dict[str, dict[str, bool]]:
    _sign_in(b, base, name)
    out = {}
    for page in pages:
        b.open(f"{base}{page}", 1280, 1600, 1, settle=0.6)
        assert b.run("document.body.hasAttribute('data-limited')") == (name != BOSS), (name, page)  # (the comparison stands on this)
        out[page] = dict(json.loads(b.run(CONTROLS)))
    return out


def test_nothing_is_taken_from_an_ordinary_person_that_is_theirs(looks):
    """The other way round: what an administrator has on a page and an ordinary person does not must be explained - for the one who may only look no control
    that only reads is missing, and for the one who may edit only what the table of rights keeps for administrators."""
    b, base, slug = looks
    pages = ["/vehicles", "/settings/user", *(f"/v/{slug}{p}" for p in PAGES)]
    boss = _controls(b, base, BOSS, pages)
    missing = {}
    lost = {}  # places one may read that are linked for the administrator and nowhere for the other - by whatever element
    for name, level in ((NAME, "view"), (EDITOR, "edit")):
        theirs = _controls(b, base, name, pages)
        for page in pages:
            reached = {key.split("|")[2] for key in theirs[page]}
            for key in boss[page]:
                verb, to = key.split("|")[1:3]
                reads = verb == "GET" and to.startswith("/") and _rule("GET", to).rpartition(":")[2] in ("view", "signed")
                # (a row of Get started asks for an entry; the page of the place names only renames and deletes them, its link stands in the form of a new drive)
                asks = level == "view" and ("/start/" in to or to.endswith("/trip-places"))
                if reads and not asks and to not in reached:
                    lost.setdefault(f"{level}: {to}", []).append(page.removeprefix(f"/v/{slug}"))
            for key, reads in boss[page].items():
                if key in theirs[page]:
                    continue
                if level == "view" and not reads:
                    continue
                verb, to = key.split("|")[1:3]
                if level == "edit" and (key in ADMINS_ONLY or (to.startswith("/") and _rule(verb, to) == "admin")):
                    continue
                missing.setdefault(f"{level}: {key}", []).append(page.removeprefix(f"/v/{slug}"))
    assert not missing, json.dumps({k: v[:3] for k, v in missing.items()}, indent=1)
    assert not lost, json.dumps({k: v[:3] for k, v in lost.items()}, indent=1)


HOLD = """(function () {
  var slot = document.querySelector('#wgrid .wd-slot'), r = slot.getBoundingClientRect();
  slot.dispatchEvent(new PointerEvent('pointerdown', {pointerType: 'touch', bubbles: true, isPrimary: true, clientX: r.x + 5, clientY: r.y + 5}));
})()"""


def test_a_long_press_on_a_tile_opens_no_editor(looks):
    """Arranging the start page is for administrators (the server takes it from nobody else): neither a long press nor ?edit=1 opens the editor. Who may edit the
    car's passport still gets the window of its picture that way; who only looks gets nothing."""
    b, base, slug = looks
    editing, window = "document.getElementById('wgrid').classList.contains('editing')", "!!document.querySelector('dialog#pe[open]')"
    for name, arranges, pictures in ((BOSS, True, False), (EDITOR, False, True), (NAME, False, False)):
        _sign_in(b, base, name)
        b.open(f"{base}/v/{slug}", 390, 844, 1, settle=0.8)
        b.run(HOLD)
        time.sleep(0.9)
        assert (b.run(editing), b.run(window)) == (arranges, pictures), name
        b.open(f"{base}/v/{slug}?edit=1", 390, 844, 1, settle=0.8)
        assert b.run(editing) == arranges, name
        assert b.run(window) == (arranges or pictures), name  # (coming back from an upload: the window again)
