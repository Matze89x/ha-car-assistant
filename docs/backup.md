# Backups

🇬🇧 English · [🇩🇪 Deutsch](backup.de.md)

Car Assistant has two separate backups. Each can be made and restored on its own.

## Secrets and the passphrase

A backup file is made to be carried around - to another system, into a cloud folder, to a friend - so **without a passphrase it holds no secret**: no kept connection token, no password of a plugin, no access key of a source, no key of a fuel price or charging point service, no access code of a page of a plugin or integration.

With a **passphrase** (at least 8 characters, chosen when the backup is made, never stored) all of them travel in one block of the file, `secrets.enc`. The block is encrypted with a key derived from the passphrase (scrypt with a fresh random salt) and authenticated: a wrong passphrase or a changed block is recognised, and nobody reads it without the passphrase. The passphrase is typed into a form - it is never part of an address, a log or the file.

- A file with secrets asks for its passphrase when it is restored. A wrong one stops before anything is touched. *Restore without the secrets* brings everything else back and leaves tokens, passwords, keys and codes empty.
- A lost passphrase loses only the secrets (set the plugins up again, enter the passwords again); the data is in the file anyway.
- The safety copy that Car Assistant makes before it replaces a car or the whole system stays on this system and keeps its secrets sealed with this system's key, so undoing a restore there needs no passphrase (what the app keeps readable in its database, such as access codes and the keys of price services, is in the system's safety copy as it is in the database; it never leaves the data folder by itself). Deleting a car removes its safety copies; a factory reset removes all copies, waiting uploads and map pictures.

## 1. Vehicle backup (one car)

The file format is described in [vehicle-file.md](vehicle-file.md) - it is also the way to import a car from another program.

**You choose what comes along.** The car and its lists are always in. Switches decide on the files, the **manual**, the **trips**, the **history of the car** (events, messages, diagnostic reports, the history of the values), the **settings of the car** and the **plugins, integrations and connections** (with their tokens; the passphrase protects their passwords and keys - without plugins in the file there is no secret block at all). The file says which parts it holds (`parts` in `vehicle.json`; an older file without the key held everything), and a restore brings back what is in it. The card *Vehicles* only leads to this card: there is one way to make a backup, not two.

*Settings → Car → Back up & manage*: the button *Back up* opens a window with the passphrase, the switches and *Download*. It saves one zip with everything that belongs to **that car only**:

- the vehicle and all its lists (service, fuel and charging, **charging sessions**, trips with their route and summaries, appointments, tasks, tyres, modifications, parts, counters, the **files** of the page [Files](files.md) with their folders, photos and videos - the switch *Include the files* leaves the files out for a small backup), its live values, and the events, positions, signals and raw row values its plugins reported
- the lists of **categories and drivers** to pick from (with the switch for the trips), with the names given to the three built-in categories. There is one of each for the whole installation, so the file holds all their names, also names used only for another car - think of that before you pass the file on. The name of an account of the app is in it only when a trip of this car carries it. A restore adds them to the lists that are there. The new names and deletions of the three built-in categories are taken over only by an installation that has no trip and no category of its own yet (a new system); anywhere else they stay as they are there, so that one car's file never changes them for the other cars
- the **manual** with its page images, when it was imported as a package (see [manual-package.md](manual-package.md); the images add their size to the file, up to the 500 MB limit)
- **every setting of that car** (navigation, Home widgets, hidden functions, the price of electricity at home, the default driver and default category, the log switch of the car and of each plugin, ...). The name of the default driver is therefore in the file
- **what each person chose for this car**: the notifications (events, levels, the range of a plan, the days before a date) and *start with this car* (part of the switch *Settings of the car*). The file holds **no user name**, only a checksum of a salt made for this file and the login name: the choices come back for the people who have the same login name on the system you restore to, and a start car a person has already is never overwritten
- **what each person may see and change of this car** (rights per person, with the same switch): kept like the choices above, without a user name in the file; a right already set on the system you restore to is never changed
- its **connection tokens** (the fingerprint the server keeps, so a plugin keeps working with the token it already has); with a passphrase also the kept token itself, so the set-up guide can offer it again
- its **integrations and plugins** with their settings, conversions and entries, **where each one came from** (its source, version and checksum) and whether it was running - but **not the packages themselves**; with a passphrase also the passwords of the plugins, the access keys of their sources and the access codes of the pages of plugins and integrations (also of those in entries that stayed when a package was removed)

**Not in the file: data that the service of a plugin or integration saved itself** (its own folder on this system). Such a folder can hold a sign-in or a token, and a file without a passphrase must hold no secret. Home Assistant's own backup holds it. Replacing a car on the same system leaves it where it is.

**Nothing is ever cut off, and no file is made that could not be restored.** A backup is limited to 500 MB: one that would be larger (a large manual, many files, photos and videos) is refused when it is made, with the switches to turn off. A list of a car that is longer than a backup takes (500,000 entries; the values over time of the charts up to all the app keeps, the points of the routes without a limit of their own; 500 entries per page of a package) is refused as a whole, never shortened.

**Plugins left out, history kept:** the history of the values is kept per package, so the file names the packages it belongs to (name and version only - no settings, no token) and the restored car lists them as *needs the package*. Their past values are there when the package is installed; removing the entry removes them.

*Add vehicle → Restore a vehicle from a backup* creates a **new** vehicle from such a file (the same name gets a number); a car that is already here is replaced or copied, as you choose. *Replace* overwrites only what the file holds: what was left out when it was made (the files, the manual, the trips, the history, the settings, the plugins) stays as it is. A package that is installed on this system is used at once, and one that was set up comes back as set up. It comes back switched off; when some were running, the page asks **Switch on what was running** (on by default; a service still needs its approval, as below). When the car had packages that are not installed on this system yet, the page lists them with their sources and asks - **Fetch and set up the packages** is on by default, and your click on *Restore* is the consent:

- the sources that are missing are added (a private source with its access key from the passphrase block) and read; each package is installed from its source - a package with a service or files only when the checksum of what the source offers fits what its index says, as always;
- what was running is switched on again, with its settings and its token;
- a service (or the files a package hands out) is **approved again only when the package is byte for byte the one you approved before** - the same checksum, the same description - and the backup says so inside its passphrase block; a file without it, or a package that changed since, waits for your approval on its own page, as always;
- a source that does not answer, or a package it no longer offers, leaves that package *needs the package* (its settings and token stay), and the page says so. With the switch off, everything starts **switched off**, and a missing package is asked for under Plugins / Integrations (an *Install* button when a source offers it, else the address to add under *Sources*);
- a token that this system already knows (a copy next to the original) is not duplicated: set the plugin up again for a new one.

## 2. System backup (everything)

*Settings → System → Back up* is the whole database plus all files: every vehicle, **users** and settings, and your own [fuel price](fuel-providers.md) and [charging point](charge-providers.md) sources (the JSON files of the folders `fuelproviders/` and `chargeproviders/`; a key written straight into such a file travels as it is written - enter keys in the app instead). With a passphrase, the secrets of the database - the kept tokens, the passwords of plugins, the access keys of sources, the keys of the fuel price and charging point services, the access codes, the logins with an account and the push key - leave the copy and travel in the encrypted block, so a restore on **another system** brings them back (sealed with that system's key). Without one they are sealed with this system's key in the copy: a restore here brings them back, anywhere else nobody can read them and they stay empty. The password hashes of all users are in the file either way: keep it safe. Restoring replaces everything (a safety copy of the current state is kept). The **files of the installed packages** (the code of a service, the files it hands out) are not in the backup - they are fetched again from their sources right after a restore, but only when they are exactly the package that was installed; a package that changed at its source is an update you press, and a package whose source does not answer shows *Fetch the files again* on its approval page. **Data that a plugin's service saved itself** is not in the system backup either, for the same reason as above; Home Assistant's own backup holds it. Nor is what you typed on the **Configuration tab of the add-on** in Home Assistant (for example an own MQTT broker entered there, or the log level): it belongs to Home Assistant, not to the app.

Not in the file: the app's short notes on what the MQTT broker still holds (the own channels it announced and deleted cars whose entities are still to be taken off). They belong to the running installation and its broker, not to your data.

While a restore runs, the services of the plugins are stopped; they start again with the restored settings and tokens, and the MQTT connection is made again with the restored settings.

**To set up again after a restore without the passphrase on another system:** passwords, keys and logins with an account; **notifications on phones** (the server key is a new one, so the listed devices are removed - register each phone again); the **calendar address** (switch it on again and subscribe again in the calendar app). The token a car holds in its connection file stays valid, but the plugin's service no longer has it: its card says so - choose the token again in the set-up guide, or make a new one (then the car needs the new file). A token only the service holds is simply made anew. A restore also brings back the tokens of the time of the backup: a car that got a newer one since needs its file again.

### The copy from before an update

When an update changes the database (a new version of Car Assistant brings a new schema), Car Assistant first keeps a **whole copy of the database as it was** next to it - the last two are kept. A migration is applied whole or not at all, but a migration that goes through and still does something wrong cannot be undone from inside; the copy is what the update started from. The newest one is offered under *Settings → System → Backup & restore → Copy from before the last update* (the file as it was, the secrets sealed with this system's key, so keep it as safe as a backup). A new database, or an update without a change to the database, makes no copy. If the disk has no room for it, the update goes on without one (the log says so).

## Large files through Home Assistant

A backup, a manual or a video can be larger than 16 MiB - a system backup of a car with many photos, documents and videos easily reaches 300 MB. Home Assistant's own door for add-ons (*ingress*, the panel in the sidebar) reads an upload into memory first and **refuses a body larger than 16 MiB** (*Maximum request body size 16777216 exceeded*) - before the request even reaches Car Assistant. The add-on therefore asks the Supervisor to **stream** what is posted (`ingress_stream: true` in its `config.yaml`): the upload then arrives in pieces, never as one block, and the limit of Home Assistant does not apply any more. This holds from the version that carries that line (the Developer add-on first); **update the add-on** (not just restart it) so that Home Assistant reads the new line.

A backup is built on the disk and sent from there - never as a whole in the working memory, so a big one is no strain on a small computer. What is packed already (photos, videos, PDF, zips) is only stored. A **system backup of more than 500 MB** (what a restore may read) is refused with a hint: Home Assistant's own backup holds the whole data folder, files of the page *Files* included.

- Car Assistant keeps its own ceilings, counted while a body arrives (a streamed body has no `Content-Length`): a backup up to **500 MB**, a manual up to 60 MB, a video or a photo up to 40 MB, a document up to 25 MB; a form or a call of a plugin is small by nature (8 MiB at most).
- With an older add-on, or if a restore is still refused: open Car Assistant through the **port** you map in the add-on's *Network* settings (`http://<your address>:<port>`, with an account - see [Install](install.md)); that path does not go through ingress and has no 16 MiB limit.
- To move **everything** to another Home Assistant, Home Assistant's own backup is the simplest way: the add-on is backed up with it (cold), data included.
- Memory: a restore reads the file into memory once - plan the size of the file as free memory while it runs.

## Compatibility

Every backup carries a `format` number (now **3** for the car and for the system; the system backup also the number of its database `schema`). **A newer Car Assistant restores every older format** - from now on, not only from 1.0:

- the *golden files* of [`tests/fixtures/backups/`](https://github.com/Matze89x/ha-car-assistant/blob/main/tests/fixtures/backups/README.md) - one backup of every format that ever existed, made by the code of that format and never changed - are restored by the test suite on every change; a new format brings its golden file first, or the tests fail;
- an older database is brought up to date by the migrations; the reader ignores columns it does not know and fills missing ones with their default, so small changes never break an old file;
- a backup from a **newer** app is refused with a hint to update;
- nothing of a car can be forgotten when the app grows: every table of the database is either part of the vehicle backup or named in `vehiclebackup.py` as left out, with the reason (logs and traffic views of the plugins, the people and devices of the whole system) - a test fails for a new table that is in neither list - and so is every setting the code keeps per car. Another test fills every column of a car's tables and every setting kept per car, restores into an empty system and compares.

What changed in the system backup: **format 3** (0.9.2) - your own price sources; without a passphrase the keys of the price services and the access codes are no longer readable in the file; with one, a login with an account that asked to be done again still asks.

What changed in the car backup: **format 3** (0.7.3) - the files of the page [Files](files.md): the tables `file_folders` and `file_items`, their bytes as `files/explorer/<id>`, and `with_files` (false when the person left the files out); the files of the old page *Documents* in a backup of an older format come back as files of the folder *Documents*; **format 2** (0.5.37) - charging sessions, trip summaries, events, positions and signals of a car, every setting of a car (the price of electricity at home was missing), where each package came from, and the secrets block; **format 1** - the first.

The demo cars of the [sources repository](https://github.com/Matze89x/ha-car-assistant-sources) are vehicle backups made this way (`tools/make_demo_vehicles.py`); to refresh one, restore it, adjust it and download its backup again.
