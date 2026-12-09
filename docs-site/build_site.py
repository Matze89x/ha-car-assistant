"""Builds the documentation website (``docs/`` -> ``site/``) with Zensical - see docs/maintaining.md.

    python docs-site/build_site.py [--strict] [--out site] [--serve [port]]

*Zensical* (the maintained successor of Material for MkDocs) builds ONE language per project. The pages of this repository are written once per language
(``docs/<page>.md``, ``docs/<page>.de.md`` and ``docs/<page>.pl.md``, so that GitHub shows all of them), so this script makes one small project per language out
of ``docs/`` in a work folder - English, German and Polish -, builds them and puts the German site under ``site/de/`` and the Polish one under ``site/pl/``. The
structure stays where it always was, in ``mkdocs.yml`` (menu, the names of the menu in each language, theme, address): Zensical reads that format and so does this
script.

What the older tool chain did with a plugin and a hook is done here:

* a German page ``guide.de.md`` becomes ``guide.md`` of the German project (a Polish ``guide.pl.md`` that of the Polish one), and the links between the pages of
  a language (``other.de.md``) follow;
* a page that is not translated into Polish yet stays in the Polish project as the English page, with a short note under its title: the Polish menu and every
  link of the Polish pages work (a link of such a page to the anchor of a page that IS translated follows the heading: the n-th heading of the English page is
  the n-th of the Polish one), and the page appears in Polish the moment its ``.pl.md`` exists;
* the line at the top of a page that switches between the languages (GitHub needs it, the site has the language selector in its header) goes, and so does
  what is marked ``<!-- repo-only:start -->`` ... ``<!-- repo-only:end -->`` (a line that points to this very site);
* the menu of the German and the Polish project has the names of its language (``nav_translations``).

``--strict`` makes a broken link, a missing picture or a wrong anchor fail the build (the workflow does that on every change of the pages).
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import http.server
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

# The line at the top of every page that switches between the languages ("🇬🇧 English · [🇩🇪 Deutsch](guide.de.md) · [🇵🇱 Polski](guide.pl.md)"): GitHub needs it,
# the site has the language selector in its header - and in a language project the link to the file of ANOTHER language would find no file. Only links to
# another page of the docs go; the pages that point to the English file on GitHub (an address starting with https) keep theirs.
_NAMES = r"🇬🇧 English|🇩🇪 Deutsch|🇵🇱 Polski"
_ITEM = rf"(?:{_NAMES}|\[(?:{_NAMES})\]\((?!https?:)[^)]*\))"
SWITCH = re.compile(rf"^{_ITEM}(?: · {_ITEM})+[ \t]*\n+", re.M)

# What only makes sense in the repository (a line that points to this very site) stands between these two comments and does not go onto the site.
REPO_ONLY = re.compile(r"<!-- repo-only:start -->.*?<!-- repo-only:end -->[ \t]*\n*", re.S)

LANGUAGES = {"en": "English", "de": "Deutsch", "pl": "Polski"}
SUFFIX = {"de": ".de.md", "pl": ".pl.md"}  # the end of the file name of a page of that language (English: plain .md)

# What a Polish page that is not translated yet says under its title (the page itself is the English one); a blockquote reads the same on GitHub and on the site.
NOT_TRANSLATED = "> **Ta strona nie jest jeszcze przetłumaczona.** Poniżej znajdziesz wersję angielską. · *This page is not translated into Polish yet; the English version follows.*\n"


class _Loader(yaml.SafeLoader):
    """mkdocs.yml may name a Python function (``!!python/name``): it is not needed for the structure that is read here, so it is just read over."""


_Loader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)


def read_config(path: Path | None = None) -> dict:
    return yaml.load((path or ROOT / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_Loader)  # noqa: S506 - a SafeLoader that only reads over a tag


def menu_names(config: dict, lang: str) -> dict[str, str]:
    """The names of the menu in a language (``nav_translations`` of that language in ``mkdocs.yml``)."""
    for plugin in config["plugins"]:
        if isinstance(plugin, dict) and "i18n" in plugin:
            return next(entry for entry in plugin["i18n"]["languages"] if entry["locale"] == lang)["nav_translations"]
    raise ValueError(f"mkdocs.yml has no i18n block with the language {lang}")


def german_names(config: dict) -> dict[str, str]:
    return menu_names(config, "de")


def tidy(text: str, lang: str) -> str:
    """A page as the site shows it: without the language line and the repository-only lines; in the German (or Polish) project the links between the pages
    of that language point at ``page.md`` (the files lose their ``.de`` / ``.pl``)."""
    text = REPO_ONLY.sub("", SWITCH.sub("", text, count=1))
    if lang in SUFFIX:
        end = re.escape(SUFFIX[lang])
        text = re.sub(rf"(\]\([^)#\s]*?){end}", r"\1.md", text)
        text = re.sub(rf'(href="[^"#]*?){end}', r"\1.md", text)
    return text


def _heading_slugs(path: Path) -> list[str]:
    """The anchors of the headings of a page, in order (what the table of contents of the site makes of them; code blocks are skipped)."""
    from pymdownx.slugs import slugify

    make = slugify(case="lower")
    out: list[str] = []
    used: dict[str, int] = {}
    fenced = False
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        found = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if fenced or not found:
            continue
        heading = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", found.group(1))
        slug = make(re.sub(r"[`*_]{1,3}", "", heading).strip(), "-")
        count = used.get(slug, 0)
        used[slug] = count + 1
        out.append(slug if count == 0 else f"{slug}_{count}")
    return out


def follow_translated_anchors(text: str, page: Path) -> str:
    """A link in an English page (shown in the Polish project) to ``other.md#anchor`` where ``other`` IS translated names an English anchor: it becomes the
    anchor of the same heading of the Polish page. Without ``pymdownx`` or with a different number of headings the link stays as it is (a strict build says so)."""

    def follow(match: re.Match) -> str:
        prefix, name, anchor = match.groups()
        english, polish = page.parent / f"{name}.md", page.parent / f"{name}{SUFFIX['pl']}"
        if name.startswith(("http", "mailto")) or not (english.exists() and polish.exists()):
            return match.group(0)
        try:
            slugs_en, slugs_pl = _heading_slugs(english), _heading_slugs(polish)
        except ImportError:
            return match.group(0)
        if anchor in slugs_pl or anchor not in slugs_en or len(slugs_en) != len(slugs_pl):
            return match.group(0)
        return f"{prefix}{name}.md#{slugs_pl[slugs_en.index(anchor)]}"

    return re.sub(r'(\]\(|href=")([^)"#\s]+?)\.md#([^)"\s]+)(?=[)"])', follow, text)


def untranslated(text: str) -> str:
    """The English page for the Polish project: the note that it is not translated yet goes under the title."""
    title, _, rest = text.partition("\n")
    return f"{title}\n\n{NOT_TRANSLATED}{rest}" if title.startswith("# ") else text


def nav_of(items: list, names: dict[str, str] | None) -> list:
    """The menu with the names of the language (``names``: German names, or None for the English ones)."""
    out = []
    for item in items:
        for title, value in item.items():
            name = (names or {}).get(title, title)
            out.append({name: nav_of(value, names) if isinstance(value, list) else value})
    return out


def prepare(lang: str, work: Path, base_url: str, config: dict | None = None) -> Path:
    """The project of one language in ``work/<lang>``: its pages (``docs/``), its ``mkdocs.yml``. Returns the folder of the project."""
    config = config or read_config()
    root = work / lang
    docs = root / "docs"
    if root.exists():
        shutil.rmtree(root)
    docs.mkdir(parents=True)
    for path in sorted(DOCS.rglob("*")):
        rel = path.relative_to(DOCS)
        if path.is_dir() or any(part.startswith(".") for part in rel.parts):
            continue
        if rel.parts[0] == "examples" and path.name not in ("README.md", "README.de.md", "README.pl.md"):
            continue  # the example packages are code, not pages: they stay in the repository (the pages link to them there)
        if path.suffix == ".md":
            own = next((code for code, end in SUFFIX.items() if path.name.endswith(end)), "en")  # the language this file is written in
            fallback = lang == "pl" and own == "en" and not path.with_name(path.name[: -len(".md")] + SUFFIX["pl"]).exists()
            if own != lang and not fallback:
                continue
            name = str(rel)[: -len(SUFFIX[own])] + ".md" if own in SUFFIX else str(rel)
            target = docs / name
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = path.read_text(encoding="utf-8")
            text = tidy(follow_translated_anchors(raw, path) if fallback else raw, lang)
            target.write_text(untranslated(text) if fallback else text, encoding="utf-8")
        else:
            target = docs / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    base = base_url.rstrip("/")
    project = {
        "site_name": config["site_name"],
        "site_description": config["site_description"],
        "site_url": base + (f"/{lang}/" if lang != "en" else "/"),
        "docs_dir": "docs",
        "site_dir": "site",
        "use_directory_urls": config.get("use_directory_urls", True),
        "theme": {**{k: v for k, v in config["theme"].items() if k != "name"}, "variant": "classic", "language": lang},
        "nav": nav_of(config["nav"], menu_names(config, lang) if lang != "en" else None),
        "markdown_extensions": _extensions(config["markdown_extensions"]),
        "extra_css": config.get("extra_css", []),
        "extra": {
            **config.get("extra", {}),
            "alternate": [
                {"name": name, "link": base + (f"/{code}/" if code != "en" else "/"), "lang": code} for code, name in LANGUAGES.items()
            ],
        },
        "plugins": ["search"],
    }
    (root / "mkdocs.yml").write_text(yaml.safe_dump(project, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return root


def _extensions(extensions: list) -> list:
    """The Markdown extensions of ``mkdocs.yml`` in a form every reader can take: the two places that name a Python function by a YAML tag (the anchors of
    GitHub - the umlauts stay -, so the links between the pages work in both places - and the Mermaid fence) name it by a string."""
    out = []
    for ext in extensions:
        if ext == "toc" or (isinstance(ext, dict) and "toc" in ext):
            out.append({"toc": {"permalink": True, "slugify": {"object": "pymdownx.slugs.slugify", "kwds": {"case": "lower"}}}})
        elif isinstance(ext, dict) and "pymdownx.superfences" in ext:
            out.append(
                {
                    "pymdownx.superfences": {
                        "custom_fences": [{"name": "mermaid", "class": "mermaid", "format": "pymdownx.superfences.fence_code_format"}]
                    }
                }
            )
        else:
            out.append(ext)
    return out


def build(project: Path, strict: bool) -> Path:
    """Build one project with Zensical; returns the folder of the site it made."""
    command = [sys.executable, "-m", "zensical", "build", "--clean", "-f", "mkdocs.yml"] + (["--strict"] if strict else [])
    done = subprocess.run(command, cwd=project, capture_output=True, text=True, check=False)  # noqa: S603
    if done.returncode:
        sys.stderr.write(f"--- {project.name}: the build failed\n{done.stdout[-3000:]}\n{done.stderr[-3000:]}\n")
        raise SystemExit(done.returncode)
    return project / "site"


SELECTOR = re.compile(r'<a href="[^"]*" hreflang="(en|de|pl)" class="md-select__link">')
ALTERNATE = re.compile(r'<link rel="alternate" href="[^"]*" hreflang="(en|de|pl)">')


def _selector_link(links: dict, match: re.Match) -> str:
    return f'<a href="{links[match.group(1)][0]}" hreflang="{match.group(1)}" class="md-select__link">'


def _alternate_link(links: dict, match: re.Match) -> str:
    return f'<link rel="alternate" href="{links[match.group(1)][1]}" hreflang="{match.group(1)}">'


def point_the_selector(site: Path, base_url: str) -> int:
    """Every page of the merged site: the language selector (and the hint for search engines) names the SAME page in the other language, not its start page -
    Zensical knows only one address for each language, the older plugin knew every page. A page that has no counterpart points to the start page of the other
    language. The links of the selector are relative (they work on this computer too), those of the hint are full addresses. Returns the number of pages changed."""
    base = base_url.rstrip("/") + "/"
    changed = 0
    for page in sorted(site.rglob("*.html")):
        whole = page.relative_to(site).as_posix()
        if page.name == "404.html":
            continue  # it is shown at any address: relative links would lead astray
        rel = next((whole[3:] for code in ("de", "pl") if whole.startswith(f"{code}/")), whole)  # the page inside its own language
        to_root = "../" * whole.count("/")
        links = {}
        for lang, folder in (("en", ""), ("de", "de/"), ("pl", "pl/")):
            name = rel if (site / folder / rel).is_file() else ""
            links[lang] = (to_root + folder + name, base + folder + name)
        text = page.read_text(encoding="utf-8")
        new = SELECTOR.sub(functools.partial(_selector_link, links), text)
        new = ALTERNATE.sub(functools.partial(_alternate_link, links), new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def make_site(out: Path, strict: bool, base_url: str, work: Path | None = None) -> Path:
    """All languages, merged: English in ``out``, German in ``out/de``, Polish in ``out/pl``."""
    config = read_config()
    with tempfile.TemporaryDirectory() as tmp:
        folder = work or Path(tmp)
        sites = {lang: build(prepare(lang, folder, base_url, config), strict) for lang in LANGUAGES}
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(sites["en"], out)
        for code in LANGUAGES:
            if code != "en":
                shutil.copytree(sites[code], out / code)
    point_the_selector(out, base_url)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--strict", action="store_true", help="a broken link, picture or anchor fails the build")
    parser.add_argument("--out", default="site", help="the folder of the site (default: site)")
    parser.add_argument("--serve", nargs="?", const=8000, type=int, metavar="PORT", help="look at it on this computer (default port 8000)")
    args = parser.parse_args()
    config = read_config()
    out = (ROOT / args.out).resolve()
    if args.serve is None:
        make_site(out, args.strict, config["site_url"])
        print(f"the site is in {out} ({sum(1 for _ in out.rglob('*.html'))} pages, English, German and Polish)")
        return
    # for looking at it: the same address layout as on GitHub Pages (/ha-car-assistant/...), the language selector stays on this computer
    base = f"http://127.0.0.1:{args.serve}/" + config["site_url"].rstrip("/").rsplit("/", 1)[-1]
    with tempfile.TemporaryDirectory() as tmp:
        served = Path(tmp) / "served"
        site = make_site(Path(tmp) / "site", args.strict, base)
        served.mkdir()
        (served / base.rsplit("/", 1)[-1]).symlink_to(site)
        print(f"open {base}/ - Ctrl-C ends it")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(served))
        with http.server.ThreadingHTTPServer(("127.0.0.1", args.serve), handler) as httpd, contextlib.suppress(KeyboardInterrupt):
            httpd.serve_forever()


if __name__ == "__main__":
    main()
