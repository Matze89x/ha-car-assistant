"""``custom.css`` / ``custom.js`` of a package (customassets.py): own styles and code for the package's OWN pages - approved, scoped, never anywhere else."""

import hashlib
import io
import json
import re
import zipfile

import pytest
from tests.test_pluginsvc import _serve, make_zip

from carassistant import addons, customassets, db, sources

CSS = (
    ":root { --v: 50; }\n.dsp-arc { stroke: red; position: fixed; z-index: 9999; background: url(http://evil.example/a.png); }\n"
    "@import url(http://evil.example/x.css);\n@media (prefers-reduced-motion: no-preference) { .dsp-arc { animation: go 1s; } }\n"
    "@keyframes go { from { stroke-dasharray: 0 100 } to { stroke-dasharray: 50 100 } }\nbody .x { color: blue; .inner { color: red } margin: 0 }\n"
)
JS = "(function () { document.addEventListener('ca:leave', function () {}); })();\n"
PAGES = [
    {
        "id": "values",
        "kind": "display",
        "title": "Values",
        "items": [{"id": "soot", "label": "Soot", "shape": "ring", "signal": "perf.soot", "unit": "g", "max": 100, "animate": "sweep"}],
    }
]


def _file(name, data, path=None):
    return {"name": name, "path": path or name, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def _manifest(css=None, js=None, version="1"):
    css = CSS.encode() if css is None else css
    js = JS.encode() if js is None else js
    files = ([_file("custom.css", css)] if css else []) + ([_file("custom.js", js)] if js else [])
    return {
        "id": "own-look",
        "kind": "integration",
        "name": "Own look",
        "version": version,
        "icon": "gauge",
        "pages": PAGES,
        "files": files,
    }


def _install(client, monkeypatch, manifest):
    raw, _ = make_zip({"plugin.json": json.dumps(manifest)})
    buf = io.BytesIO(raw)
    with zipfile.ZipFile(buf, "a") as z:
        for f in manifest["files"]:
            z.writestr(f["path"], CSS if f["name"] == "custom.css" else JS)
    raw = buf.getvalue()
    sha = hashlib.sha256(raw).hexdigest()
    listed = [{"name": f["name"], "sha256": f["sha256"], "size": f["size"]} for f in manifest["files"]]
    index = {"packages": [{"id": "own-look", "name": "Own look", "version": manifest["version"], "sha256": sha, "files": listed}]}
    _serve(
        monkeypatch,
        {
            "integrations/index.json": json.dumps(index).encode(),
            "integrations/own-look/plugin.json": json.dumps(manifest).encode(),
            "integrations/own-look/package.zip": raw,
        },
    )
    client.post("/vehicles", data={"fuel2_type": "", "name": "Look Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
    client.post(f"/v/{row['id']}/packages/{sid}/integration/own-look/install")
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, row["id"]) if a["addon_id"] == "own-look")
    return row["id"], row["slug"], item


@pytest.fixture()
def pkg(client, monkeypatch):
    return _install(client, monkeypatch, _manifest())


def test_the_two_files_are_the_only_css_and_js_a_package_may_name_and_they_are_never_a_download():
    ok = addons.clean_files(_manifest()["files"])
    assert [f["name"] for f in ok] == ["custom.css", "custom.js"] and all(f["hidden"] for f in ok)  # (forced: never offered, never listed)
    other = [_file("other.css", b"a{}")]
    with pytest.raises(addons.AddonError):
        addons.clean_files(other)
    with pytest.raises(addons.AddonError):
        addons.clean_files([_file("custom.js", b"x", path="assets/custom.js")])  # the file lies where its name says
    with pytest.raises(addons.AddonError):
        addons.clean_files([{**_file("custom.css", b"x"), "size": addons.CUSTOM_LIMITS["custom.css"] + 1}])


def test_the_style_sheet_is_scoped_and_cleaned():
    out = customassets.scope_css(CSS, "own-look")
    root = 'main[data-int="own-look"]'
    assert (
        out.startswith(f"{root}{{--v:50}}") and f"{root} .dsp-arc{{stroke:red;z-index:10}}" in out
    )  # position fixed / the outside address: gone, z-index held
    assert "evil.example" not in out and "@import" not in out and "fixed" not in out
    assert f"@media (prefers-reduced-motion: no-preference){{{root} .dsp-arc{{animation:pkg--own-look--go 1s}}}}" in out
    assert "@keyframes pkg--own-look--go{from{stroke-dasharray:0 100}to{stroke-dasharray:50 100}}" in out
    assert (
        f"{root} .x{{color:blue}}" in out and "inner" not in out
    )  # CSS nesting: the nested rule (and what follows it up to the next ;) is left out
    data = 'a { background: url("data:image/svg+xml;utf8,<svg/>"); } b { content: "url(http://x)"; }'
    assert "data:image/svg+xml" in customassets.scope_css(data, "own-look")


def test_nothing_is_handed_out_or_linked_before_the_person_approved_exactly_this_package(client, pkg):
    vid, slug, item = pkg
    assert client.get(f"/v/{slug}/pages/own-look/_pkg/custom.css").status_code == 404
    page = client.get(f"/v/{slug}/pages/own-look").text
    assert (
        "custom.css" not in page and "custom.js" not in page and 'data-int="own-look"' in page
    )  # the page knows whose it is, loads nothing
    review = client.get(f"/v/{vid}/integrations/{item['id']}/service").text
    for f in _manifest()["files"]:
        assert f["sha256"] in review  # the FULL checksum is on the approval page
    assert "CODE" in review or "code that runs" in review


def test_an_approved_package_loads_its_files_on_its_own_pages_only(client, pkg):
    vid, slug, item = pkg
    client.post(f"/v/{vid}/integrations/{item['id']}/service/approve")
    page = client.get(f"/v/{slug}/pages/own-look").text
    sha_css, sha_js = hashlib.sha256(CSS.encode()).hexdigest()[:16], hashlib.sha256(JS.encode()).hexdigest()[:16]
    assert f'href="/v/{slug}/pages/own-look/_pkg/custom.css?v={sha_css}.{customassets.REVISION}"' in page
    assert (
        f'src="/v/{slug}/pages/own-look/_pkg/custom.js?v={sha_js}.{customassets.REVISION}" defer' in page and 'data-int="own-look"' in page
    )
    css = client.get(f"/v/{slug}/pages/own-look/_pkg/custom.css?v={sha_css}.{customassets.REVISION}")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css") and "immutable" in css.headers["cache-control"]
    assert 'main[data-int="own-look"] .dsp-arc' in css.text and "evil.example" not in css.text
    assert css.headers["x-content-type-options"] == "nosniff"
    js = client.get(f"/v/{slug}/pages/own-look/_pkg/custom.js?v={sha_js}.{customassets.REVISION}")
    assert (
        js.status_code == 200 and js.text == f"(function () {{\n{JS}\n}})();\n" and js.headers["content-type"].startswith("text/javascript")
    )
    assert (
        "no-store" in client.get(f"/v/{slug}/pages/own-look/_pkg/custom.js?v=wrong").headers["cache-control"]
    )  # without the right fingerprint: never kept
    assert client.get(f"/v/{slug}/pages/own-look/_pkg/custom.php").status_code == 404
    assert client.get(f"/v/{slug}/pages/own-look/_pkg/series.json").status_code == 404
    for other in (f"/v/{slug}", f"/v/{slug}/trips", f"/v/{slug}/integrations", f"/v/{slug}/settings"):  # no other page loads them
        text = client.get(other).text
        assert "_pkg/custom" not in text and 'data-int="own-look"' not in text
    assert client.get("/plugins/own-look/files/custom.js").status_code == 404  # and they are no download


def test_a_changed_file_is_not_taken_over_by_an_update_the_person_approves_again(client, pkg, monkeypatch):
    vid, slug, item = pkg
    client.post(f"/v/{vid}/integrations/{item['id']}/service/approve")
    assert client.get(f"/v/{slug}/pages/own-look/_pkg/custom.js").status_code == 200
    changed = _manifest(js=b"(function () { /* new */ })();\n", version="2")
    raw, _ = make_zip({"plugin.json": json.dumps(changed)})
    buf = io.BytesIO(raw)
    with zipfile.ZipFile(buf, "a") as z:
        z.writestr("custom.css", CSS)
        z.writestr("custom.js", "(function () { /* new */ })();\n")
    raw = buf.getvalue()
    listed = [{"name": f["name"], "sha256": f["sha256"], "size": f["size"]} for f in changed["files"]]
    index = {
        "packages": [{"id": "own-look", "name": "Own look", "version": "2", "sha256": hashlib.sha256(raw).hexdigest(), "files": listed}]
    }
    _serve(
        monkeypatch,
        {
            "integrations/index.json": json.dumps(index).encode(),
            "integrations/own-look/plugin.json": json.dumps(changed).encode(),
            "integrations/own-look/package.zip": raw,
        },
    )
    client.post(f"/v/{vid}/integrations/{item['id']}/update")
    page = client.get(f"/v/{slug}/pages/own-look").text
    assert "custom.js" not in page and "custom.css" not in page  # the new code waits for a new approval: nothing of it runs
    assert client.get(f"/v/{slug}/pages/own-look/_pkg/custom.js").status_code == 404
    client.post(f"/v/{vid}/integrations/{item['id']}/service/approve")
    assert "custom.js" in client.get(f"/v/{slug}/pages/own-look").text


def test_a_ring_or_bar_carries_its_value_for_styles_and_code_and_may_ask_to_sweep(client, pkg):
    vid, slug, _item = pkg
    from datetime import UTC, datetime

    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,?,?)",
            (vid, "perf.soot", "40", datetime.now(UTC).isoformat(timespec="seconds")),
        )
    html = client.get(f"/v/{slug}/pages/own-look").text
    assert 'data-shape="ring"' in html and 'data-pct="40.0"' in html and 'data-animate="sweep"' in html and "--v: 40.0" in html
    bad = {**PAGES[0], "items": [{**PAGES[0]["items"][0], "shape": "number"}]}
    cleaned = addons.parse_package(json.dumps({**_manifest(), "files": [], "pages": [bad]}).encode())["pages"][0]["items"][0]
    assert "animate" not in cleaned  # a plain number does not sweep


def test_the_cleaner_holds_against_escapes_siblings_and_page_wide_rules():
    root = 'main[data-int="own-look"]'

    def clean(css):
        return customassets.scope_css(css, "own-look")

    assert (
        "html" not in clean("a\\(b, html{color:red}") or root in clean("a\\(b, html{color:red}").split("html")[0]
    )  # (an escaped bracket hides no comma)
    assert (
        clean("a\\(b, html{color:red}") == f"{root}{{color:red}}\n"
    )  # 'html' alone is the page root of the package, never the real <html>
    for sibling in ("html ~ footer{color:red}", "body+div{color:red}", "+ div{color:red}", "~ div{color:red}"):
        assert clean(sibling).strip() == ""
    assert "top:0" in clean("a{position:\\66 ixed;top:0}") and "position" not in clean("a{position:\\66 ixed;top:0}")
    assert "position" not in clean("a{--p:fixed;position:var(--p)}") and "position:absolute" in clean("a{position:absolute}")
    assert clean("a{background:\\75 rl(/x)}").strip() == "" and clean('a{background:-webkit-image-set("http://e/x" 1x)}').strip() == ""
    for page_wide in (
        '@property --accent-rgb{syntax:"<length>";inherits:false;initial-value:0px}',
        "@font-face{font-family:F;src:url(data:font/woff2;base64,AA)}",
    ):
        assert clean(page_wide).strip() == ""
    assert "pkg--demo-x--pop" in customassets.scope_css(
        "@keyframes pop{to{opacity:0}} a{animation:pop 1s}", "demo-x"
    )  # the names are the package's own


def test_a_file_name_that_is_not_text_refuses_the_package_the_normal_way():
    with pytest.raises(addons.AddonError):
        addons.clean_files([{"name": ["x"], "path": "x", "sha256": "0" * 64, "size": 1}])


def test_the_install_page_shows_own_code_with_the_full_checksum_and_not_as_a_download(client, monkeypatch):
    manifest = _manifest()
    _install(client, monkeypatch, manifest)  # (the package is installed from the source below; the review page is the one before)
    with db.tx() as conn:
        vid = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
    with db.tx() as conn:
        sources.refresh(conn, sid)
    page = client.get(f"/v/{vid['slug']}/packages/{sid}/integration/own-look").text
    for f in manifest["files"]:
        assert f["sha256"] in page
    assert "can do there whatever" in page or "alles tun kann" in page
    assert "for the service only" not in page and "nur für den Dienst" not in page


def test_the_start_page_sweep_zoom_and_touch_feedback_are_personal_switches_and_the_sweep_is_off_by_default(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Sweep Car", "fuel_type": "diesel"})
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()["slug"]
    page = client.get("/settings/user").text
    assert 'name="sweep"' in page and 'name="haptics"' in page and 'name="zoom"' in page  # all three live together in the personal settings
    assert "data-sweep" not in client.get(f"/v/{slug}").text  # off until somebody switches it on
    client.post("/settings/prefs", data={"sweep_set": "1", "sweep": "1", "haptics_set": "1", "haptics": "1"})
    assert 'data-sweep="1"' in client.get(f"/v/{slug}").text and 'data-haptics="1"' in client.get(f"/v/{slug}").text
    client.post("/settings/prefs", data={"sweep_set": "1", "haptics_set": "1"})  # the unticked switches send nothing
    after = client.get(f"/v/{slug}").text
    assert "data-sweep" not in after and 'data-haptics="1"' not in after


def test_a_value_over_several_lines_is_kept_as_one_line_and_an_escape_behind_a_line_break_is_still_refused():
    from carassistant import customassets

    css = ".a {\n  --arc: conic-gradient(from 0deg,\n      red 0,\n      transparent 0);\n  color: red;\n}"
    assert "--arc:conic-gradient(from 0deg, red 0, transparent 0)" in customassets.scope_css(css, "demo")
    hidden = '.a { content: "x\n y; position: \\66 ixed; color: blue; }'  # the line break ends the string in a browser: the escape behind it is real
    out = customassets.scope_css(hidden, "demo")
    assert "position" not in out and "color:blue" in out


# --- the cleaner against an independent reading of its result ------------------------------------------------------------------------------------------
# A small reader of CSS the way a browser tokenizes it (strings end at a line break, url( is a token of its own and ends at the first ")", blocks nest),
# written separately from customassets.py: whatever the cleaner writes must, read this way, stay below the page root of the package.

_IDENT = re.compile(r"[A-Za-z0-9_-]")


def _skip_unit(text, i):
    """The index behind the unit that starts at ``i``: a string, a comment, an escape, a url token or a whole block - or one character."""
    n, ch = len(text), text[i]
    if text.startswith("/*", i):
        j = text.find("*/", i + 2)
        return n if j < 0 else j + 2
    if ch in "\"'":
        j = i + 1
        while j < n and text[j] != ch and text[j] not in "\r\n\f":
            j += 2 if text[j] == "\\" else 1
        return min(n, j + 1) if j < n and text[j] == ch else j  # a bad string ends in front of the line break
    if ch == "\\":
        return min(n, i + 2)
    if ch in "uU" and text[i : i + 4].lower() == "url(" and (i == 0 or not _IDENT.match(text[i - 1])):
        j = i + 4
        while j < n and text[j] in " \t\r\n\f":
            j += 1
        if j < n and text[j] in "\"'":
            return _block_end(text, i + 3, ")")
        while j < n and text[j] != ")":  # a bad url swallows everything up to the first ")"
            j += 2 if text[j] == "\\" else 1
        return min(n, j + 1)
    if ch in "([{":
        return _block_end(text, i, {"(": ")", "[": "]", "{": "}"}[ch])
    return i + 1


def _block_end(text, i, closer):
    j, n = i + 1, len(text)
    while j < n and text[j] != closer:
        j = _skip_unit(text, j)
    return min(n, j + 1)


def _until(text, i, stops):
    """The index of the first of ``stops`` outside of any unit (the end of the text when there is none)."""
    n = len(text)
    while i < n and text[i] not in stops:
        i = _skip_unit(text, i)
    return i


def _parts(text, sep):
    out, i = [], 0
    while True:
        j = _until(text, i, sep)
        out.append(text[i:j])
        if j >= len(text):
            return out
        i = j + 1


def _browser_rules(css):
    """``[(name or None, prelude, body or None)]`` - the top level of a style sheet as a browser sees it."""
    rules, i, n = [], 0, len(css)
    while i < n:
        if css[i] in " \t\r\n\f" or css.startswith("/*", i):
            i = _skip_unit(css, i) if css.startswith("/*", i) else i + 1
            continue
        j = _until(css, i, "{;")
        prelude = css[i:j]
        name = None
        if prelude.startswith("@"):
            found = re.match(r"@([\w-]+)", prelude)
            name = found.group(1).lower() if found else ""
        if j >= n or css[j] == ";":
            rules.append((name, prelude, None))
            i = j + 1
            continue
        end = _block_end(css, j, "}")
        rules.append((name, prelude, css[j + 1 : end - 1 if css[end - 1 : end] == "}" else end]))
        i = end
    return rules


_CSS_WS = " \t\n\r\f"  # what CSS calls white space (Python's strip() and \\w know more: U+00A0 is a letter of a name to a browser)
_NOT_NAME = "(?<![A-Za-z0-9_\\-\u0080-\U0010ffff])"


def _check_declarations(body):
    for item in _parts(body, ";"):
        if ":" not in item:
            continue
        prop, value = item.split(":", 1)
        prop, low = prop.strip(_CSS_WS).lower(), value.strip(_CSS_WS).lower()
        if prop == "position":
            assert low.replace("!important", "").strip(_CSS_WS) in ("static", "relative", "absolute"), item
        if prop == "z-index":
            found = re.fullmatch(r"(-?\d+)\s*(!important)?", low)
            assert found and int(found.group(1)) <= 10, item
        for match in re.finditer(_NOT_NAME + r"url\([ \t\n\r\f]*[\"']?([^\"')]*)", low):
            assert match.group(1).strip(_CSS_WS).startswith("data:"), item
        assert "expression(" not in low and "javascript:" not in low, item
        for fn in ("image-set(", "src(", "image(", "cross-fade(", "element(", "paint(", "attr("):
            assert not re.search(_NOT_NAME + r"(-[a-z]+-)?" + re.escape(fn), low), item


def assert_confined(css, scope, wrapped=0):
    """Every rule below ``scope``, only allowed at-rules, no position / z-index / address / script that got through."""
    for name, prelude, body in _browser_rules(css):
        assert body is not None, f"a statement without a block got through: {prelude!r}"
        if name is None:
            for selector in _parts(prelude, ","):
                assert selector.strip().startswith(scope), f"not scoped: {selector!r} in {css!r}"
            _check_declarations(body)
        elif name in ("keyframes", "-webkit-keyframes"):
            for _, _, frame in _browser_rules(body):
                _check_declarations(frame or "")
        else:
            assert name in ("media", "supports", "container", "layer") and wrapped < 3, f"@{name} got through: {css!r}"
            assert_confined(body, scope, wrapped + 1)


_FRAGMENTS = [
    "a",
    ".b",
    "*",
    "body",
    "html",
    ":root",
    "{",
    "}",
    "(",
    ")",
    "[",
    "]",
    ";",
    ":",
    ",",
    "url(",
    "url(data:a",
    "url(data:image/png;base64,AA)",
    "data:",
    '"',
    "'",
    "\n",
    "\r\n",
    "/*",
    "*/",
    "position",
    "fixed",
    "sticky",
    "relative",
    "z-index",
    "99999",
    "5",
    "!important",
    "@media (min-width: 1px)",
    "@import 'x'",
    "@font-face",
    "@keyframes k",
    "@supports (display: grid)",
    "@layer",
    "\\",
    "\\66 ixed",
    "ixed",
    "expression(",
    "javascript:",
    "display:none",
    " ",
    "top:0",
    "background:",
    "--x:",
    "var(--x)",
    "conic-gradient(red 0, blue 0)",
    "\u00a0",
    "\u2028",
    "\u0085",
    "<!--",
    "-->",
    "\u212a",
    "ur\u0130l(",
    "x:(",
    "x:[",
    ")}",
    "}*{",
    "{}",
    "<!--",
    "-->",
    "u",
    "rl(",
    "URL(",
    "image-set(",
    "src(",
    "not(",
    ":not(",
    '"a\nb"',
    "'\\",
]
_VECTORS = [
    "a{x:(}\n)} *{display:none}",
    ".x{background:url(data:a(b);position:fixed;z-index:99999;top:0;left:0;width:100vw;height:100vh;)}",
    "a{x:[}] *{display:none} b{y:]}",
    'a{content:"x\n"} *{display:none} b{content:"y"}',
    "a{background:url(data:a b);position:fixed}",
    "a{background:URL( data:x'y );position:fixed}",
    "a:not(}){color:red} *{display:none}",
    "@media (x{ *{display:none} }",
    "@media (min-width:1px){ *{display:none} } @supports (a:(){ b{c:d} }",
    "a{x:y}} *{display:none} b{x:y}",
    "a{--p:{position:fixed}} *{display:none}",
    "a{x:url(data:a);}b{position:fixed;}",
    "a:is(url([)), b{color:red}",
    'a::before{content:"url(data:" url(http://127.0.0.1:18765/b.png)}',
    'i{background-image:image-set(var(--u) 1x);--u:"http://127.0.0.1:18765/c.png"}',
    "html[data-int] ~ b{color:red}",
    "html:not(.q) ~ footer{position:absolute;top:0;color:red}",
    "html.x + footer{color:red} body[x] ~ section{color:red} :root:not(.q)+footer{color:red}",
    'a::before{content:url("\u00a0data:/rel1.png")}',
    '.t{background-image:image-set(url(data:image/gif;base64,AA) 2x, "http://127.0.0.1:8765/second.png" 1x)}',
    '.t{background:-webkit-image-set(var(--u) 1x);--u:"http://x/y.png"} .u{content:image-set("http://x/z.png" 1x)} .v{background:src("http://x/y.png")}',
    ".t{behavior:url(data:text/x-component,<x/>);color:red}",
    '.t{background:url(data:a b);position:fixed} .u{background:URL( "data:x" crossorigin(anonymous) )} .w{background:url( http://x/y.png )}',
    "p{--y:fixed;all:var(--y);top:0} #a{--z:99999;all:var(--z);position:relative} a{z-index:"
    + "9" * 5000
    + "} @keyframes in{to{opacity:0}} .t{animation:in 1s}",
    ".t{content:attr(data-x url);background:paint(x);background:element(#y)}",
    "\u00a0~ #out{color:red} b,\u2003+ i{color:red} @media all{\u2028~ #hd{color:red}}",
    'b::before{content:\u00a0url(http://127.0.0.1:1/a);display:block} b{background-image:\u00a0image-set("http://x/b" 1x)} a{background:\u0085url(http://x/n)}',
    'a{x:<!--url(a"x);}h1{color:red}body{background:red}/*")}',
    "a{background:url(http://x/y.png)-->} b{color:red}<!--",
]


def test_nothing_the_cleaner_writes_leaves_the_page_of_the_package_when_read_like_a_browser_reads_it():
    import random

    from carassistant import customassets

    scope = customassets.root("demo")
    for css in _VECTORS:
        assert_confined(customassets.scope_css(css, "demo"), scope)
    rng = random.Random(20261220)
    for _ in range(6000):
        css = "".join(rng.choice(_FRAGMENTS) for _ in range(rng.randint(2, 14)))
        out = customassets.scope_css(css, "demo")
        try:
            assert_confined(out, scope)
        except AssertionError as err:  # say the input, not only the output
            raise AssertionError(f"input {css!r} -> {out!r}: {err}") from err
    # and what is meant to stay stays
    out = customassets.scope_css(
        ".a{background:url(data:image/png;base64,AA);--arc:conic-gradient(red 0,\n blue 0)} @media (min-width: 1px){.b{color:red}}", "demo"
    )
    assert "url(data:image/png;base64,AA)" in out and "conic-gradient(red 0, blue 0)" in out and "@media (min-width: 1px){" in out
