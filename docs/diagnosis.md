# Diagnosis report

🇬🇧 English · [🇩🇪 Deutsch](diagnosis.de.md) · [🇵🇱 Polski](diagnosis.pl.md)

Something does not work, and the cause is not in front of you: a trip that was never made, an update bar that stands still, a page that is slow, a plugin that stopped reading. The **diagnosis** is for exactly that. While it is switched on, Car Assistant notes - in a file of its own - what goes **in and out** of the app, as short entries. When you want to know what happened, you build a **report** of the last 15 minutes up to 48 hours, **look at it**, and download it as a text file. Nothing leaves the app by itself.

It is *made to be anonymous*: no position, no name, no plate, no address, no key is ever noted (see [How it is kept anonymous](#how-it-is-kept-anonymous)). You can send such a report to somebody who helps you (a forum, a developer) without having to read it line by line first - but you can, and the page shows you exactly the text that the download contains.

*Where:* **Settings → System → Diagnosis** (the switch, the period, *Look*, *Download*, and the bin that deletes what was recorded). Only an administrator sees it. Do not confuse it with the tab *Diagnosis* of the page *Security* (button *Start diagnosis*): that one reads the control units of your car for fault codes ([Security](guide.md#security)).

## What is recorded

| Part | What is noted | What is never noted |
|---|---|---|
| **Pages and calls** (what comes in) | the *pattern* of the route (`/v/{vid}/fuel`), the method, the status, how long it took, how many bytes went out, how many units of work it did on the database and how long they took, how many of them wrote | the address as it was asked for, the query string, headers, cookies, the body, who asked |
| **The database** | every unit of work that is slow (over 250 ms), failed or was locked, with the *place in the code* that asked for it; and, summed up per place, the number, the time and how many wrote | which rows, which values, the words of an error (only its kind: `OperationalError:locked`) |
| **The log of the add-on** | every warning and error, once a minute (a repeat only counts), with where an error came from (the last three places in the code) | - (the text is cleaned like everything else, see below) |
| **Plugins** | the lines the *app* writes into a plugin's log (readings, runs, commands, the life of a service), the warnings and errors a plugin sends, and how many other lines it sent | the words of a plugin's information and debug lines (only counted) |
| **Trips** | for every run of positions: how many, how many minutes, how long after the one before, who closed it (ten quiet minutes, or the ignition), and what became of it - *trip*, *left out*, *stop*, or *waiting* (a run that has not ended for half an hour); and when the app handled a position in a special way, a line *track: ...* (*rare*, *parked*, *late ignition*, *far start*) | every position, every place, every time of day |
| **Updates** | the stages (read, download, check, save, restart) and where an update stood | the package's files |
| **What leaves the app** | for requests to a source, Home Assistant, a connector's service or the look for a new version: what kind of request, the host as a *mark* (`github.com` stays, any other host becomes `host-3dd4`), the status, the time, the bytes | the address, the headers, the answer |

## How it is kept anonymous

The recorder never writes a place: the trips only say *how many* positions and *how far*, never *where*. What can reach a text - a line of the log, a warning with a name in it - is cleaned **again when the report is made**, from what the app knows about you:

* **Cars** are `car1`, `car2` ... (in the order of their numbers); their name, plate, VIN and short name are replaced wherever they stand. **People** are `user1` ...
* The **entities** of Home Assistant that you chose, the address of the app from outside, the values you gave a plugin as settings (user names, passwords, e-mail addresses ...) and the names of places the app looked up are replaced.
* By their **shape**: positions (`52.52437`), e-mail addresses, web addresses (only the kind of host stays), network numbers (IPv4 and IPv6), long keys and tokens (`Bearer ...`), a VIN, a plate written in the usual way, any entity of Home Assistant (`sensor.something`), a path with a user's name, and numbers of six digits or more.
* The words of a **plugin** (it may write anything) lose in addition every decimal number and every number of more than three digits (`HTTP 401` and `after 3 tries` stay, `odometer 54321.7` becomes `odometer #.#`).
* **Times** are counted back from the moment the report was made (`T-01:30:00` = 90 minutes before). No clock time and no date is in it.

What stays readable: the *ids and versions of packages* (`demo-plugin 1.2.0`: they are public names), the kind of fuel of a car, the names of the app's own routes and places in the code. A word that no rule knows can always slip through in a free text - so **look at the report first**; that is what the *Look* button is for.

## The switch, and how long it is kept

* In the **Developer add-on** the recording is **on** from the start; in the **release** it is **off** until you switch it on. Your own choice always wins.
* Entries older than **48 hours**, and everything beyond 200 000 entries, are dropped. *Delete what was recorded* (the bin) removes the file at once; a **factory reset** removes it too.
* The file is `diag.db` in the data folder of the app - **not** in the database of your cars, so it is **not** part of a backup and cannot slow the database down.

## Looking at it, downloading it

1. Choose the **period** (15 minutes, 1, 3, 6, 12, 24 or 48 hours) - the shorter, the smaller the report.
2. **Look** opens the page with the report; **Download** gives `car-assistant-diagnosis.txt`.

The report is built when you ask and kept nowhere. It has these parts:

| Part | What it tells |
|---|---|
| Head | the version, the period, how many entries, the cars with their plugins, the starts of the app (a restart shows here) |
| Pages and calls by route | per route: how many, how many errors (5xx, 4xx), the median, the 95th percentile and the longest time, units of work on the database per request and how many requests wrote - the routes that took the most time altogether first - and the ten slowest requests |
| Database | per place in the code: units, total and average time, the longest, how many wrote, how many failed - and the slow or failed units one by one |
| Warnings and errors | grouped (the same text with other numbers counts together), with the first and last time and where an error came from |
| Plugins | per car and plugin the number of lines by level and by who wrote them, and the lines worth reading |
| Trips | one row per decision: positions, kilometres, minutes, the gap before, who closed the run, the state of the ignition; a line *track: ...* where the app took a position in a special way |
| Updates, what leaves the app | the stages; per kind of request and host the status, the number, the time |
| Timeline | what is not routine, in order, the newest 300 lines |

## What it costs

Measured on a computer with the demo car, the pages of a car switched between *off* and *on* in turns:

| | Off | On |
|---|---|---|
| a place that could record (a request, a unit of work on the database) | one comparison, about **0.1-0.4 µs** | an entry in a queue, about **1.5 µs** |
| a unit of work on the database (about 0.9 ms by itself) | - | **about 19 µs more** (2 %) |
| a page of a car (10-13 ms) | - | **about 0.07 ms more** (0.6 %) |
| writing to the file | - | one transaction every **5 seconds**, about **4 µs per entry**; an entry takes about **86 bytes** (200 000 entries are about 17 MB at most) |

The settings page of the system is a little slower with the switch on (about 1 ms): it counts the entries to show you the line *entries recorded*. A slower computer (a Raspberry Pi) makes every absolute number larger, the share stays about the same. Because the writing is batched, the memory card is touched once every few seconds, not once per entry.

See also: [Logs](logs.md) (the log of the add-on and the pages *Logs* of the plugins - what the diagnosis adds to them is the whole picture in one place, cleaned and counted).
