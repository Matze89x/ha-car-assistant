# Share your plugin

🇬🇧 English · [🇩🇪 Deutsch](publish.de.md)

You made a plugin or an integration and others could use it too - for the same car, the same charger, the same online service. This page shows how to hand it out so that anybody can install it from Car Assistant, and how to keep it up to date. You need a free GitHub account; you do not need to know git.

> **The short version:** put the package into a **source** of your own - a GitHub repository -, check it with `tools/check_source.py` and tell people the address. Nothing needs our approval, and it works with every Car Assistant. The layout of a source is in [Sources and packages](sources.md); how to write a package is in [Start here](start-here.md) and in [Write a plugin with an AI assistant](plugin-ai.md).

## Three ways to hand a package out

| Way | Good for | What the others need |
|---|---|---|
| **A public source** on GitHub | everybody; updates, a changelog, plugins with a service | the address of your repository |
| **A private source** | family, friends, your own cars | the address and a read-only *access key* from you |
| **A single file** | a plugin without a service or an integration, once | the file: *Add → Install a file* |

A plugin **with a service** (a program of its own) can only come from a source: the app checks its checksum against the list of the source, and an administrator has to read and approve it ([why](plugins.md#plugins-with-a-service)).

## Before you share it

1. It works: you tried it with `tools/plugin_dev.py` ([Start here](start-here.md)) - and a plugin that records drives has made trips you looked at ([drives and ignition](plugin-ai.md#drives-and-ignition)).
2. `python tools/check_plugin.py <folder>` finds nothing wrong.
3. **Nothing private is in the folder:** no password, token or key, no VIN, no position of your own car, no address. The person who installs the plugin types their own login on its settings page.
4. The `plugin.json` says in one sentence what the package does (`description`), who made it (`author`), where to find you (`homepage`: the address of your repository) and which `icon` it has ([icons](icons.md)). German texts of the tile go into `l10n`.

## Make the source on GitHub

**1. The repository.** On github.com: *New repository*, a name (for example `my-car-assistant-source`), **Public**, tick *Add a README file*.

**2. The folder of your source.** In a copy of this repository ([what you need](start-here.md#what-you-need)) `tools/new_plugin.py` lays out a package and writes its line into the list of the source:

```
python tools/new_plugin.py my-plugin --out my-source
```

A package you already have goes to the same place: `my-source/plugins/<id>/plugin.json` - the folder is named like the `id` - and a line in `my-source/plugins/index.json`. An integration goes under `integrations/` the same way ([the folder rule](sources.md#folder-rule)).

**3. A plugin with a service** is handed out as a zip. This builds `package.zip` (the same every time) and writes its checksum into the list:

```
python tools/build_plugin_package.py my-source my-plugin
```

**4. Check the whole source,** the way the app reads it. It has to end without an error:

```
python tools/check_source.py my-source
```

**5. Put the files into the repository.** For a small source the browser is enough: open your repository, *Add file → Upload files*, drag the folders `plugins` (and `integrations`) of `my-source` in, *Commit changes*. With git:

```
git clone https://github.com/<you>/<repository>.git
```

Copy the folders of `my-source` into the clone, then:

```
cd <repository>
git add .
git commit -m "My plugin 1.0"
git push
```

**6. Look at it the way the app does.** Open `https://raw.githubusercontent.com/<you>/<repository>/HEAD/plugins/index.json` in a browser. It has to show your list: the app reads exactly these addresses, from the **default branch** of the repository. A `404` means the file is not on that branch, the repository is private or the folder is named wrong.

## Tell people the address

The address of a source is the one of the repository, with nothing after its name - no branch, no folder: `https://github.com/<you>/<repository>`. In Car Assistant open *Plugins*, then *Add*: the tile **Add a source** takes it; then **Update list**, tap the plugin and *Install*. A plugin with a service waits for the approval of an administrator (*Manage → Review and approve*). Other `https` addresses that serve the same files work as well (for example GitHub Pages), as long as they are public.

A post in a forum is enough:

> Source for the Example car: `https://github.com/you/my-car-assistant-source` - in Car Assistant: *Plugins → Add → Add a source*.

What you push shows up after a few minutes: a file the app read in the last ten minutes is not asked for again, and GitHub keeps files for a moment as well.

## What belongs into the repository besides the package

- A **README** for people who find the repository: what each package does and for which car or service, what it sends to Car Assistant and what it reads, which addresses a service contacts (the same as `connects` in its `plugin.json`), how to set it up and whom to ask. Say plainly that it is not made or approved by a manufacturer.
- A **licence file** - choose one on purpose (GitHub offers a list when you add the file). The helper library `carassistant_sdk.py` that `tools/new_plugin.py` copies into a service comes from this repository and is under its licence, the GPL-3.0 ([LICENSE](https://github.com/Matze89x/ha-car-assistant/blob/main/LICENSE)).
- A **`CHANGELOG.md`** next to each `plugin.json`: the update window shows it ([how](sources.md#the-changelog-of-a-package)).

## Updates

1. Raise `version` in `plugin.json` **and** in the list `index.json` - a higher number than the installed one offers an *Update*; numbers are compared as numbers (`1.10` is newer than `1.9`).
2. Add a section `## 1.2.0 - 2026-12-04` to the `CHANGELOG.md`: people read it in the update window before they press *Update now*.
3. A plugin with a service: build `package.zip` again, so that its checksum in the list is the new one.
4. `python tools/check_source.py my-source`, commit, push.

The daily look for updates tells people about the new version (or they press *Check for updates*). Nothing updates on its own unless they switch on *Install found updates automatically* (off by default; only versions that ask for nothing new, never the app). Keep the `key` of a setting when you change a package: the value a person entered is stored under it.

## A private source

Use a private repository for family, friends or your own cars. A private repository is read through GitHub's interface, which needs an **access key** - a read-only token that stays on the server of the person who adds the source:

1. On GitHub: *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token* (GitHub moves these menus now and then).
2. **Repository access:** *Only select repositories* - your source. **Permissions:** *Contents: Read-only*. Set an expiry date.
3. Give the key to the person you trust. In Car Assistant they add the source and type the key into the field *Access key*; it is never shown again.
4. To take access away, delete the key at GitHub.

Treat the key like a password: it opens the whole repository for reading.

## A single file

For a plugin **without a service**, or an integration, the file itself is enough: send the `plugin.json` (or a `.zip` that holds it at its root, at most 100 kB). The person installs it with *Plugins → Add → Install a file*. There is no source behind such a package: no update list, no changelog, a new version is installed as a new file.

## Keep a source healthy

A source stays independent of the app - **not** a fork of it, which would drift away with every release ([why](sources.md#keeping-a-source-current)). Copy [`docs/examples/source-ci.yml`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/source-ci.yml) to `.github/workflows/check.yml` of your repository: on every change and every Monday the whole source is checked against the newest Car Assistant, so you hear about a package that no longer fits without having to look.

## What people expect of you

People install your package on their server, and a service runs inside their add-on. Earn that trust:

- **Keep the service small and readable.** The administrator reads it before approving. The files of a service have to be readable text; the app refuses programs (binaries) there.
- **Say what you reach.** List every address in `connects` and in the README.
- **An update keeps the approval.** When an administrator presses *Update*, the approval given when installing carries over to the new version. So never add to an update what the earlier version did not say; name a new address or a new Python package in the changelog.
- **No secrets in the repository.** The history of a repository is public: a token that was once in a file stays readable even after you delete the file - revoke it at once.
- **Check the terms of use of the provider** whose service your plugin talks to. Some forbid access except through their own app.
- **Do not pretend to be official.** Name the package for what it does ("Example car connection"), use no logo of a manufacturer and say that it is not affiliated.
- **Say when you stop.** A line in the README that the plugin is no longer maintained helps everybody.

## Be found

Tell people the address (a forum, a group of owners of the same car). On GitHub, add the topic **car-assistant-source** to the repository (the gear next to *About*): everybody can then find the sources of others at `github.com/topics/car-assistant-source`.

**The standard source.** [ha-car-assistant-sources](https://github.com/Matze89x/ha-car-assistant-sources) comes with every Car Assistant and is trusted from the first start, so it holds only what the project itself looks after: the demo, the Home Assistant plugin and a few generic packages. Packages of others are not taken into it at the moment, and a package for one specific car or device does not belong there - the same rule as for the app itself ([Contributing](https://github.com/Matze89x/ha-car-assistant/blob/main/CONTRIBUTING.md)). If you think yours is useful for everybody - generic, no brand, no private data - start a *Discussion* in the [project repository](https://github.com/Matze89x/ha-car-assistant) and say why. Whether and how packages of others are taken over is for the maintainers to decide; there is no fixed procedure yet.
