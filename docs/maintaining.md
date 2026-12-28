# Maintaining: from a report to a version

🇬🇧 English · [🇩🇪 Deutsch](maintaining.de.md)

How reports and contributions become the next version. Contributors never touch the version - the maintainers bundle it.

## The way of a change

1. **Report or pull request** comes in (an issue with a template, or a pull request from a fork - also one made with an AI assistant).
2. **Triage:** it gets the label `needs-triage`, then `accepted`, `needs-info`, `needs-decision` or `wontfix`. Questions and ideas go to *Discussions*.
3. **Bundle:** accepted work is put into a **milestone** named like the next version, for example `0.5.1 Beta`. A fix release collects about 4-5 corrections or small improvements.
4. **Merge** the pull requests of the milestone into `main` (CI must be green, the code owner reviews). Before a release, also run `CA_REAL_HA=1 tools/check_all.sh` once: the tests against a real Home Assistant (see below).
5. **Version:** the maintainer runs `python tools/release.py fix "English line" "Deutsche Zeile"` once per bundle (a new feature: `feature`). It counts the number up and writes it into every place and both changelogs.
6. **Tag and release:** `git tag v0.5.1-beta`, then *Releases → Draft a new release → Generate release notes* (sorted by label, see `.github/release.yml`).

## Version numbers

`RELEASE.FEATURES.FIXES` plus the stage (Alpha / Beta): the first number counts releases, the second features, the third fixes and corrections. Only `release.json` holds the value; `tools/release.py` writes it everywhere. See [CONTRIBUTING](https://github.com/Matze89x/ha-car-assistant/blob/main/CONTRIBUTING.md).

## The standard source comes with the app

The package repository `ha-car-assistant-sources` is copied into `carassistant/app/carassistant/stdsource/`, so a fresh start and the demo cars need no connection and no GitHub quota (docs/sources.md). After a change of that repository and **before every release**: `python tools/sync_stdsource.py <folder of ha-car-assistant-sources>` (it runs `tools/check_source.py` first) and commit the folder; `python tools/sync_stdsource.py --check <folder>` only compares and ends with exit code 1 when the copy is behind. The demo cars are built in the app repository (`python tools/make_demo_vehicles.py <folder>`): put the new files into the source repository **before** you sync, or the sync brings the old ones back (`tests/test_demo.py` then fails).

**Every version of a package brings its changelog.** The update window of a package shows what is new since the installed version (docs/sources.md, *The changelog of a package*). So a new `version` in a `plugin.json` of the standard source comes with a section for it - newest first, `## <version> - <date>` - in `CHANGELOG.md` **and** `CHANGELOG.de.md`, in the same commit of the sources repository. `tests/test_package_changelogs.py` guards the copy in the app: a package of `stdsource/` without both files, or whose newest section is not its version, fails the test.

## The upgrade check (before a bigger release)
`python tools/upgrade_check.py` answers one question: *what does the update do to the data of people who already use the app?* The released version (default `origin/main`, in a temporary worktree) makes a data folder with its own code - made-up cars full of data, a bi-fuel car, jobs, a customised bar and dashboard, mixed Workshop switches, a token of the Plugin API, a backup of a car and of the whole system. The new code of this checkout starts on a COPY of it and the check looks at: the migrations (schema, integrity, every table keeps its rows - only what a migration drops on purpose goes), every page of every car in German and English plus the old addresses, what is stored differently and what a person sees afterwards, the restore of the old backups (a car and the system), and that the Plugin API is only extended (every field, a token of the old release still works). `--big` adds a big amount of rows to time the migrations, `--keep` keeps the temporary folder. A failed check stops the release. **Nothing is left behind, nothing is hidden:** every value of every row is compared with what it was (a fingerprint per table, only what an update changes ON PURPOSE - the stored orders of the bar, a list size of 5 - is looked at on its own); the database must look like a fresh installation of the new release; no row may point at a car or a person that does not exist; every table and column must be used by the code; no function that a car had ON may be OFF afterwards (its pages would be hidden); and every entry of the lists of the Workshop and the appointments must be on a page. The check starts from any release (`--old <commit or tag>`): run it from the oldest release people may still have, from the one before and from the released one, and once with `--big`.

## The link check
`python tools/check_links.py` opens every link of every page of the demo cars (the widgets of Home, the tiles, the tabs, the More list), then the same with each function switched off one after the other, and says every address that does not answer with a page: a link to a function that is off is a 404 behind a tile. `--base http://localhost:8099` checks an app that runs already. `tests/test_links_everywhere.py` runs a shorter tour as part of the suite; `tools/check_ui.py` and `tools/pagecheck.py` open every tab of every group of pages and the lists of a car without data.

## The Developer add-on

*Pausing it:* a folder name with a dot (`.carassistant-dev/`) hides the add-on from the store (the Supervisor skips such paths); it was done for a day on 2026-12-05 while the install of the released app was repaired. `DEV_DIR` in `tools/release.py` holds the name and `tests/test_store_lists.py` checks what the store would find; an installed Developer add-on keeps its data but gets no updates while it is hidden. *Switching it on again:* `git mv .carassistant-dev carassistant-dev`, set `DEV_DIR`, `git push origin dev`, `tools/publish_dev.sh` (it also removes the hidden folder from `main`).

`carassistant-dev/` is a second add-on in the same repository (*Car Assistant Developer*, slug `carassistant_dev`, own data). Its Dockerfile downloads the `dev` branch when it is built. Its version is the next release plus a counter (`0.5.1.3`), kept in `release.json` (`dev`): run `python tools/release.py dev` for every step users should get as an update (`dev 0.5.2` starts a new base at `.1`). The store reads the add-on list from `main`, so after `git push origin dev` run `tools/publish_dev.sh`: it puts only the folder `carassistant-dev/` onto `main` (the released app there stays untouched). When a release goes to `main` (merge `dev`, `python tools/release.py set 0.5.1`), start the next base right away: `python tools/release.py dev 0.5.2`. Both add-ons carry the flag `stage` of Home Assistant (*stable*, *experimental*, *deprecated*): the released one says `stable` - even as a Beta, the Beta is OUR label in the version and the description - and the Developer add-on says `experimental`, so Home Assistant shows its experimental notice (badge) on that add-on. It also has its own names on the MQTT broker (`CARASSISTANT_INSTANCE=dev` in its Dockerfile: topics, IDs and the availability topic start with `carassistant_dev`, the device of a car is called `<name> (Developer)`): the released app and the Developer add-on may share one broker without taking each other's entities out of Home Assistant - they used to, because both numbered their cars 1, 2, ... under the same names. **The number every page shows is the number of the add-on** (the About page, the System settings, the side bar, the foot of the plugin pages, the devices in Home Assistant): both Dockerfiles hand `BUILD_VERSION` to the app as `CARASSISTANT_BUILD_VERSION` (`config.app_version()`), so the Developer add-on says `0.7.1.7` and not the release its source is made for (`__version__`, `0.7.0`); `python tools/release.py check` guards both Dockerfiles. What a plugin reads from `GET /api/v1` stays `__version__` (three numbers, the compatibility promise).

## Ready-made images

Both add-ons are **pulled instead of built**: with `image:` in its `config.yaml`, Home Assistant downloads exactly `image:version`. Each version is built by GitHub on a real ARM and a real Intel/AMD machine; each image is started and asked before it is pushed, and a tag that exists is never built again.

| | Released app | Developer add-on |
|---|---|---|
| `image:` in | `carassistant/config.yaml`: `ghcr.io/matze89x/carassistant` | `carassistant-dev/config.yaml`: `ghcr.io/matze89x/carassistant-dev` |
| Workflow | `.github/workflows/release-image.yml` | `.github/workflows/images.yml` |
| Built on a push that changes `config.yaml` or the workflow | to `dev`; to `main` only if the tag is still missing | to `dev` |
| Content | `carassistant/Dockerfile` as it is | the same, plus the mark of the Developer add-on |

The released app is pulled from the first release whose `carassistant/config.yaml` has the `image` line; older versions are built on the device.

**A release, in this order** (Home Assistant reads `main`: the number must not be there before its image):

1. On `dev`: merge `origin/main`, so that `main` can be moved forward to the release commit without a new commit.
2. The **release commit**: the version set by `tools/release.py`, the changelog texts and everything else under `carassistant/` (the `image` line too). **After the commit that sets the version, nothing under `carassistant/` changes**, else no image is built under that number. The next base of the Developer add-on (`python tools/release.py dev <next>`) may follow: it leaves `carassistant/` alone.
3. `git push origin dev`, then `tools/ci_wait.sh`: it waits for the CI **and** the image jobs.
4. `python3 tools/image_check.py carassistant` and `python3 tools/image_check.py carassistant-dev`: without a login, both architectures. Both must say the image is there.
5. Only now push **the same commit** to `main`: `git push origin <SHA>:refs/heads/main`.

A failed image job with a passing cause (network) is started again on GitHub (*Re-run failed jobs*). If the app itself has to be changed after the version was set, count the version up (`tools/release.py fix`) and start again at step 2.

**The Developer add-on between releases:** push `dev` → CI and the image jobs green → `tools/publish_dev.sh`. It asks `tools/image_check.py` first, and checks that nothing in `carassistant/` changed since the number was set - else the number does not go to `main`. `--number-only` publishes just the number and the `image` line.

- **Never delete old tags:** installing, restoring a backup and going back a version pull them.
- **Once, by hand:** a new package on GitHub starts **private** - `ghcr.io/matze89x/carassistant` too, at its first build. Make it public (GitHub → your profile → Packages → the package → Package settings → Change visibility), or nobody can pull it; step 4 fails until then.
- **Back to building on the device:** take the `image` line out and count the version up; the `Dockerfile` of each folder is still there for that.

## Labels and automation

- Labels are listed in `.github/labels.yml`; *Actions → Sync labels → Run workflow* creates them.
- `.github/CODEOWNERS` makes every pull request wait for the maintainer.
- `.github/dependabot.yml` proposes library updates; `.github/workflows/ci.yml` runs the tests on every push and pull request.

## Keeping the style sheets clean

The look of the app lives in two files (`static/app.css`, then `static/pc-core.css` on top) and one rule: **one definition per component** (see [design.md](design.md), "The fixed building blocks"). Two small tools keep them tidy; run them from time to time and look at every page afterwards (`python tools/make_screenshots.py`, compare before and after):

- `python tools/css_tidy.py <file.css> [--write]` drops declarations that a later rule with the same selector always overrides.
- `python tools/css_prune.py <file.css> [--write] [--list]` drops selectors whose class is used nowhere (templates, scripts, Python); classes built from a prefix count as used.

`tests/test_design_rules.py` guards the rest: braces balanced (a stray `}` makes the browser skip the next rule silently), the font scale, the radii, one button rule, only two kinds of tab bars.

## Checking the app in a browser and with practice photos

Four small tools in `tools/` (they need Google Chrome or Chromium; the photo tool also Tesseract) look at the app the way a person does, on a temporary installation with made-up cars - nothing of a real installation is read:

- `python tools/check_alignment.py` - opens every page of the *More* list and measures that the first block, the title and the gap to the list sit level (see [Design](design.md)); `tests/test_page_alignment.py` runs it.
- `python tools/check_headings.py` - opens every page of the *More* list and checks that each heading standing on its own is the section label of the [design book](design.md) (11 px, upper case, dim, left aligned); `tests/test_page_headings.py` runs it.
- `python tools/check_ui.py [--width 360] [--lang de]` - opens every page (folded forms opened) and measures the standing rules: no button wraps, a row of buttons is one line and one height, one main action per card, form bars bottom right, tap targets of 30 px at least, every button a name and every field a label, nothing wider than the screen; `tests/test_page_ui.py` runs German at 320 and 375 px and English wide.
- `python tools/perf_sweep.py [--cars 15] [--scale 1]` - builds a temporary installation with 15 cars and thousands of rows per car (readings, fill-ups, trips with points, track, signal history ...), opens every reachable page and lists the slowest; it fails when a page needs more than `--limit` ms (110), `--profile PAGE` shows where a page's time goes. Last measured: every page below 76 ms at `--scale 1`, the trip pages about 280 ms at five times the data.
- `tools/check_all.sh` - the checks of the CI on your own machine (style and every test, in parallel and gentle: `CA_JOBS=2` for fewer at a time); the push guard `tools/hooks/pre-push` (switched on with `git config core.hooksPath tools/hooks`) runs the same script and skips a tree that has passed already. It needs a venv with the requirements, `pytest`, `pytest-xdist` and `ruff` - by default `~/.venvs/car-assistant`, or the one named in `CA_VENV`. `CA_REAL_HA=1` adds the tests against a REAL Home Assistant (`tests/test_real_ha.py`: the odometer and the trips from its helpers, the live connection, the wallbox): it starts the test Home Assistant of `tools/real_ha.py` when none runs (set up once with `python tools/real_ha.py setup`, about 5 minutes) and stops it again; `CA_REAL_HA=only` runs just those tests. It takes about three minutes and needs Home Assistant Core on the machine, so it is not part of every push: run it before a release and after a change of the Home Assistant connection (`habridge.py`, `halive.py`, `ha.py`). The CI installs Zensical (`docs-site/requirements.txt`), so the strict build of the documentation site is a test of every push. A push of a long check can be cut off by GitHub (the connection is idle meanwhile): put `-o ServerAliveInterval=15` into the `ssh` command of the repository (`core.sshCommand`).
- `tools/ship.sh [--publish | --check-only]` - the way to publish: it pushes at once (the push guard is off, it would run the whole suite BEFORE the push) and runs the full local check in a worktree of its own while the CI runs on GitHub, so a publication takes about 10 minutes instead of 20 (check, then CI) - and this checkout stays free to work in. `--publish` adds `tools/publish_dev.sh` when both are green, `--check-only` is the local check alone (a tip before a release). A green local check is remembered for the same tree, like the check of `tools/check_all.sh`.
- `tools/ci_wait.sh [SHA]` - waits for the CI of one commit and shows a red run with its failed tests. The anonymous GitHub API allows 60 requests an hour for everybody behind one internet address (the app's own checks of its sources count too); a token for public data without any rights (*Settings -> Developer settings -> Fine-grained tokens -> Public repositories, read-only*) in `GITHUB_TOKEN` or in `~/.config/car-assistant/github-token` lifts that to 5000 - never put it into the repository or a chat.
- Keep the working copy out of iCloud (*Desktop & Documents*) and out of an indexer's reach where you can: thousands of small files that change with every test run slow a computer down and databases get "conflict copies" (`carassistant 2.db`). A folder named `something.nosync` is not synchronised (the folder `data/` of this repository is one, `data` is a link to it).
- A red CI run: its log can only be read signed in, but every failed test (and every error in a fixture, which makes a run red without a failed test) is also written as an *annotation* that the public API shows (`curl https://api.github.com/repos/<owner>/<repo>/check-runs/<id>/annotations`) - see `pytest_terminal_summary` in `tests/conftest.py`.
- `python tools/smoke_crawl.py` - walks through all pages (a few minutes) and reports a server error, a script error, a failed request or a broken rule of the Content Security Policy; a short walk runs as `tests/test_smoke_crawl.py`.
- `python tools/ocr_bench.py` - reads every photo of the **practice set** (`tools/practice_photos.py`: made-up instrument clusters, odometer displays and fuel receipts in several styles and languages, each with its right answer; the displays have seven-segment digits drawn as polygons, the unit above, below or left out, a range or trip line beside the number or a dial around it) as it is and as bad as a phone can make it (blurred, dim, crooked, small, over-compressed, with glare) and counts the right answers. Run it before and after a change of the reading: the number must not go down (clean photos: `tests/test_ocr_practice.py`). For the odometer it also counts the figures filled in **wrong** (the number that must stay at zero), those right or at least offered to tap, the time and the Tesseract runs; `--new-car` reads as for a car without a last reading, `--only display` takes one sort. `python tools/practice_photos.py <folder>` writes the photos and their answers, for practising by hand.
- `python tools/practice_registration.py --bench [n]` does the same for the **registration certificate**: three made-up certificates (diesel, petrol, electric; every value invented, the holder is the stock *Mustermann*) as photos with another noise, light and blur each time, read with the real text recognition; it counts the fields that were right, wrong (and of those the ones the page would have called sure - the number to watch) and missing. `python tools/practice_registration.py <folder>` writes the certificates and their answers (`answers.json`).
- `python tools/make_screenshots.py` - the pictures of the documentation (see its docstring); `tools/cdp.py` is the small DevTools client the tools above share (`CA_CHROME_CPU_THROTTLE=6` makes Chrome six times slower - the way to find the timing problems of a slow machine like the CI before it does).

## The documentation website

The pages in `docs/` are also a website (<https://matze89x.github.io/ha-car-assistant/>): a menu, a search and a language switch, made from the very same files - nothing is written twice. `mkdocs.yml` (the menu, the colours, the languages) and `docs-site/` (the exact versions of the tools and the script `build_site.py`) build it with *Zensical*; `.github/workflows/docs.yml` builds it on every change of the pages on `main` and publishes it (GitHub Pages). A pull request only builds it, so a broken link is found before it is merged.

- Look at it on your computer: `pip install -r docs-site/requirements.txt && python docs-site/build_site.py --serve`, then open `http://127.0.0.1:8000/ha-car-assistant/` (English and German, the language selector works). `python docs-site/build_site.py --strict` fails on a broken link or anchor, like the workflow.
- A new page: write `docs/<name>.md` and `docs/<name>.de.md`, add it to the index `docs/README.md` / `README.de.md`, to the start page and to the `nav` of `mkdocs.yml` (with its German name under `nav_translations`); `tests/test_docs_site.py` checks all of it.
- A link to another page of the docs stays relative (`guide.md`, also with an anchor); a link to anything else in the repository (a source file, the example packages, the changelog) is a full GitHub address - the site holds only the pages and their pictures.
- A list is preceded by a blank line, and a list inside a list is indented by four spaces: the Markdown reader of the site is stricter than GitHub's.
- What only makes sense in the repository stands between `<!-- repo-only:start -->` and `<!-- repo-only:end -->` (the site leaves it out). The language line at the top of a page is left out on the site too: its header has a language selector.
- The site was built with *Material for MkDocs* until 2026-11; it gets security fixes only until May 2027, so it moved to its maintained successor, *Zensical* (it reads the same `mkdocs.yml`). Zensical builds one language at a time and has neither the language plugin nor hooks yet, so `docs-site/build_site.py` makes an English and a German project out of `docs/` (the files `page.de.md` become `page.md` of the German one), builds both and points the language selector at the same page in the other languages. Zensical is in beta (0.1.x) until about February 2027: update `docs-site/requirements.txt` only after a build with the new version looks right. Its theme brings the diagram library of the architecture page itself - the site asks no other server for anything.

## Settings of the repository (once)

A short list lives in the maintainer's checklist: a branch rule for `main` (pull request, CI must pass, code owner review, no force push), *Actions* approval for first-time contributors and a read-only token, *Discussions* on, private vulnerability reporting, Dependabot alerts, secret scanning with push protection, and *Pages* with the source *GitHub Actions* for the documentation website (Settings → Pages).
