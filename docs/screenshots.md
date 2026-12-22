# Screenshots

🇬🇧 English · [🇩🇪 Deutsch](screenshots.de.md)

This is what Car Assistant looks like in use. All pictures show a **demo car with made-up data** (a diesel and an electric car with two years of history, and a compact car with little data); no real vehicle, no real places. You can create the demo car yourself: *Add vehicle → Just want to look around?* (*Combustion*, *Electric* or *Hybrid*).

## Dashboard

The car at a glance: the odometer (with a *Change odometer* button), range, messages of the car, next inspection, open points and widgets such as the last trip, fuel and consumption.

![Dashboard](screenshots/en/dashboard.png)

### Location on a real map

Below the car data the **location card** shows where the car is parked (or that it is driving), on a map in the colours of your design, and a button *Start route* that opens the place in your navigation app (you choose it under *Settings → User → Personal settings*; Google Maps until you do). The map tiles come from OpenStreetMap only when you allow it (*Settings → System*); nothing is loaded before.

![Dashboard with the location map](screenshots/en/dashboard-map.png)

## Dashboard (electric)

The same page for an electric car: charging, battery and range instead of a tank.

![Dashboard (electric)](screenshots/en/dashboard-ev.png)

## Quick entry: the odometer from a photo

Tap the odometer on the dashboard: it turns over to a box. Type the number or tap the camera and photograph the lower part of the cluster - the server reads the number (the trip counter and the dial numbers are ignored), shows it for you to check and saves it only when you press the arrow. No plugin needed.

![The odometer turned over, a photo of the cluster read](screenshots/en/odometer-photo.png)

## Quick entry: a fill-up from a receipt

*Fuel → plus* (or *Complete* on the card of a refuel the car noticed): at the top of the form of every fill-up stand *Scan* (the camera) and *Load file* (a photo from the library, or a PDF receipt). Date, station, fuel, amount, price per unit, total and - when the receipt prints it - the odometer are filled in and marked; amount × price = total is checked. Nothing is saved before *Save*.

![A fuel receipt read: the form is filled in](screenshots/en/fuel-scan.png)

## The vehicle form: a registration certificate read

*Vehicle data → pencil*: the *Scan* button in the header opens the window *Scan registration certificate*, which reads a photo or a PDF of the certificate (the “Fahrzeugschein”) on your own server. Only the fields that are still empty are filled in and marked - what is written already stays; a yellow mark says the reading was not sure. The next inspection is offered as an appointment. Nothing is saved before *Save*. The certificate in the photo is made up.

![A registration certificate read: the card and the marked fields of the form](screenshots/en/registration-scan.png)

![The scan window with its answer](screenshots/en/registration-window.png)

## Import fill-ups from another app

*Fuel → the arrows at the top right → Import CSV*: choose the CSV file of Fuelio (or another app), check which column is what - Car Assistant has guessed from the names and shows an example value beside every choice - and look at what will be written before you press *Import*.

![The columns of the file assigned to the points of a fill-up](screenshots/en/import-columns.png)

![The check before the import](screenshots/en/import-check.png)

## Fuel

All fill-ups by month with consumption and prices - each one is a till receipt: date and station on top, the amount and its price in a line, the details below; tap it to correct it or to scan a receipt again. When the tank level of the car jumps, a **message card** *Refuel noticed* asks for the receipt with one button; it goes away when the entry is saved, after three trips or after three days. The **station search** on top is deliberately simple: the car decides the fuel, the radius is 15 km, each station is one line with name, distance and price, and the cheapest is marked in green.

![Fuel](screenshots/en/fuel.png)

## Charging (electric cars)

For an electric car the fuel page is the **Charging** page: the charging sessions by month and, above them, the **charging point search** - around the car or around you, with the plugs and their power, sorted by distance or by power, filtered by *at least 22 / 50 / 150 kW* and only with the points that have a plug your car uses (you enter the plugs in the [vehicle passport](#vehicle-passport) under *Energy*); every row has the button *Start route*. Nothing is asked before the search starts, and nothing goes anywhere but to the source you chose ([charging point providers](charge-providers.md)). Whether a point is free *right now* is not known to any open source, so the page does not say it. The charging points in the picture are made up.

![Charging: the search for charging points](screenshots/en/charging.png)

## Plug-in hybrid (two energies)

A car with two energies - a plug-in hybrid, a range extender, petrol plus gas - has a tab on the fuel page for each: *Fuel* and *Charging*, each with its own list, figures and form in the unit of its energy. The start page shows the second energy as a bar under the first (here the battery under the tank). The pictures show the third demo car, a plug-in hybrid.

![A plug-in hybrid: the start page with tank and battery](screenshots/en/dashboard-hybrid.png)

![The Charging tab of the plug-in hybrid](screenshots/en/fuel-hybrid.png)

## All connections of the plugins

*Plugins → Connections*: a zoomable map with the plugins on the left, **every channel of the Plugin API** in the middle - the open ones (hollow rings) too - and where it lands on the right. Zoom with the mouse wheel, drag to move; a click on a plugin, a channel, a place or a line opens the explanation, the connections, the raw value and the last values with date and time below.

![The connection map with one channel opened](screenshots/en/connections-map.png)

## Evaluation (costs)

What the car costs in the chosen period: the total, the share of fuel, service, modifications, parts and fixed costs, a chart per period and a list of every priced entry. The page has two tabs: *Overview* and *Fixed costs*.

![Evaluation](screenshots/en/report.png)

## Invoices

The button *Upload document* sits at the top right of the tab *Fixed costs* and opens a window: *Scan* a paper or *Upload* a PDF, a picture or a scan (up to ten files at once). Car Assistant reads it on this server - nothing is sent anywhere - and takes you through **three steps**. *Cancel* at the left of every step throws the paper away (after a question); *Next* - on the last step *Save* - stands at the right. Nothing is saved before the last step.

![The window of the button Upload document: what happens to a document, and the two ways in](screenshots/en/invoice-window.png)

**Step 1 of 3 - What was read?** Everything that was found, to look at - nothing to type: date, total (a check mark when net + VAT = total), net and VAT, sender, number, odometer - and what a policy, a contract or a receipt has in addition.

![Step 1 of 3: what was read from the invoice, to look at](screenshots/en/invoice.png)

**Step 2 of 3 - In which category should it be saved?** One of the one-time costs or one kind of fixed cost; the one the words on the paper point to is tagged *Suggested*.

![Step 2 of 3: the category the paper is saved in](screenshots/en/invoice-category.png)

**Step 3 of 3** is the ordinary form of that category with all its fields - the empty ones too - filled in from the paper (what was read is framed). *Save* stands at the right.

![Step 3 of 3: the form of a service entry, filled in from the invoice](screenshots/en/invoice-save.png)

## Trips and trip analysis

The page opens on the trips by month, with the last 30 days as one slim bar on top; the magnifier in the header opens the search. The other groups are tabs: **Analysis**, **Km counters** and **Odometer readings**.

![Trips](screenshots/en/trips.png)

**Analysis** (30 days, 90 days, year, all): trips by kind and length, a heat map of weekday and time of day, and the driving style.

![The analysis](screenshots/en/trip-analysis.png)

**Odometer readings** month by month - a chart of the history, the readings that do not fit on top, a reading a plugin reported says so and can still be deleted.

![Odometer readings](screenshots/en/trip-odometer.png)

### A trip on the map

Tap a trip and its card opens with the distance, duration, average speed, an estimate of consumption and cost, and the **route on a full-width map** - coloured by speed from blue (slow) over green and yellow to red (from 130 km/h), start and end marked. *Route as GPX* exports it. A link can open a trip directly: `…/trips?open=<id>`.

![A trip on the map](screenshots/en/trip-map.png)

## Service book

Workshop visits and repairs with odometer, costs and notes; the pencil on a card edits it. *Maintenance*, *service book*, *parts* and *modifications* are one entry in *More*, the *Workshop*, with a bar of tabs - like *Costs* (overview, fixed costs) and *Documents & manual*.

![Service book](screenshots/en/service.png)

## Maintenance and appointments

Jobs with interval, progress and *Done*; appointments with their countdown.

![Maintenance](screenshots/en/tasks.png)

![Appointments](screenshots/en/appointments.png)

The calendar above the list: a month as a grid of days (Monday first, today ringed), the appointments as coloured dots on a phone and with their names on a wide screen, the ones that name only the month as chips above the grid; a tap on a day shows its appointments, and *Add appointment* opens the form with that day.

![The calendar of the appointments with a day chosen](screenshots/en/appointments-calendar.png)

## Parts, tyres and files

![Parts](screenshots/en/parts.png)

![Tyres](screenshots/en/tires.png)

Tyres have one tab per season; the set carries its name as heading and, when it is on the car, a shield symbol. Modifications are cards by year, added with the plus button.

![Modifications](screenshots/en/mods.png)

## One notice tile on every page

Under every page header sits the same tile: the introduction of the page with an ⓘ - and the messages of the app: *Saved* (green), warnings (yellow) and errors (red), always in the same place and in the colours of your design.

![The notice tile](screenshots/en/notice.png)

![Files](screenshots/en/files.png)

The folder of a car: folders of your own, upload from a computer or a phone (also from the camera), open in the app, rename, move, download, zip - see [Files](files.md).

## Security

The page has three tabs: *Overview*, *Security* and *Diagnosis*. The picture shows the *Overview*: the car from above (an open door or window is red) with the state of the central locking, beside the tile of the diagnostic scan - a ring with the number of fault codes and chips for what is *new*, *still there* or *gone* since the scan before. *Security* adds every door and window one by one and the messages of the car; on the tab *Diagnosis* you start a diagnosis yourself (*Start diagnosis*) and get a window for every control unit with its fault codes.

![Security](screenshots/en/security.png)

## Vehicle passport

Everything about the car in groups, the VIN with a copy button and the equipment.

![Vehicle passport](screenshots/en/passport.png)

## More, plugins and About

![More](screenshots/en/more.png)

![Plugins](screenshots/en/plugins.png)

![About](screenshots/en/about.png)

## Coding: the control units

*More → Coding* (the integration *Coding*): one card per control unit with its address, name, part numbers and its coding as bytes. The factory coding is written once; the current one is compared byte by byte, and a changed byte shows what it was. Open a unit and its first byte is chosen already; tap a changed byte and it opens as eight bits (factory and new) with a note for each bit - and bits that belong together can be joined into one group with one name. The control units in the picture are made up.

![The Coding page: a changed byte open as eight bits](screenshots/en/coding.png)

## Plugin settings: the log and uninstalling

The settings page of a plugin has the card **Log settings** on its tab *General*, and the card **Uninstall** stands at the bottom. **Log settings:** the switch *Write debug logs* with the days (1, 3 or 7) in the same block - they wait there while the switch is off and go with it when it is turned on; below them the row *Log lines* with *Clear* (it asks first), and *View log* is the button at the bottom right. **Uninstall** is a danger zone: a red edge, what is lost said plainly, and a question that names the plugin before anything is removed.

![The log card of a plugin: the button that shows the log, the switch with its days](screenshots/en/plugin-log.png)

![The uninstall card](screenshots/en/plugin-uninstall.png)

![The question before a plugin is removed](screenshots/en/plugin-uninstall-dialog.png)

## Additive plan: your own plan for fuel additives

*More → Additive* (the integration *Additive*): the *(i)* at the top right (it opens *How it works* in a window), the question *Was it added?* after a refuel at which an additive was planned, the round as a ring with the next refuel beside it, the stops of the round as tiles across the whole width (the next one outlined, a tap makes another one the next refuel - the page asks first) and the history with the date, the odometer and *added / not added*. The three windows *Additives* (one line each: name, amount in ml or l), *Refuel stops* and *Reminder* each have their own *Edit* and *Save* (here all three are open) - (the range under which the widget on Home tells you what the next refuel needs, and the way to the message). The names in the pictures are made up.

![The Additive plan: the question, the stops as tiles, the history](screenshots/en/additive-plan.png)

![The Additive plan in edit mode: the stops as rows, the additives, the reminder](screenshots/en/additive-plan-edit.png)

![The window How it works, opened by the (i)](screenshots/en/additive-plan-info.png)

![The widget on Home with the open question](screenshots/en/additive-widget.png)

## First start: the introduction

Five steps show you around. **Step 2** is the overview of the six places and three promises; **step 4** asks what you want to use: every function has a one-line explanation and is on to begin with - switch off what you do not need, change it any time under *More → Integrations*, a function you switch off is only hidden. At the very bottom, under *Extras*, the plugin Home Assistant and the integration Coding wait, both off. A **finish** then offers the first steps.

| Overview | What do you want to use? | ... and at the very bottom | All set |
|---|---|---|---|
| <img src="screenshots/en/mobile-welcome.png" alt="First start: the overview" width="220"> | <img src="screenshots/en/mobile-functions.png" alt="First start: what do you want to use?" width="220"> | <img src="screenshots/en/mobile-functions-extras.png" alt="First start: the extras at the very bottom" width="220"> | <img src="screenshots/en/mobile-start-done.png" alt="First start: all set" width="220"> |

## Updating a package

Tap **Update available** on the tile of an integration or a plugin: the window names the installed and the available version, shows what is new (the changelog of the package, scrolling inside the window) and asks *Update now* or *Cancel*. The pictures show a made-up package.

<img src="screenshots/en/update-window.png" alt="The update window of a package" width="320">

## The wallbox card

On the Charging page of an electric car, as soon as a wallbox tells Car Assistant what it does ([the Home Assistant plugin](home-assistant.md#a-wallbox) or a plugin): the battery as a ring with the target as a mark, the power against what the wallbox may give, the figures of the charge and the curve of the power. The pictures show made-up values.

![The wallbox card of the Charging page](screenshots/en/wallbox.png)

<img src="screenshots/en/mobile-wallbox.png" alt="The wallbox card on a phone" width="260">

## Settings: User, Car, System

The settings have three tabs. **Car** is about the car shown under the title (icon, photo and video, design, backup); **User** is about you (login, your devices and notifications, ONE window *Personal settings* with the start car, the design, the list size and your navigation app, a start link per car for a web app); **System** is about the whole app (language, units, design, sensors, MCP access, sources, address, backup).

![Settings: User](screenshots/en/settings-user.png)

![Settings: Car](screenshots/en/settings-car.png)

![Settings: System](screenshots/en/settings-system.png)

## Designs

The classic red design and the designs with a colour of your own (light, dark, automatic) - for the whole app or just for one car.

| Classic red | Light | Dark | Automatic |
|---|---|---|---|
| <img src="screenshots/en/design-classic.png" alt="Classic red" width="220"> | <img src="screenshots/en/design-light.png" alt="Light" width="220"> | <img src="screenshots/en/design-dark.png" alt="Dark" width="220"> | <img src="screenshots/en/design-auto.png" alt="Automatic" width="220"> |

## On the phone

On a phone the sidebar becomes a bar at the bottom (Home, up to four pages of your choice, More); the cards stack in one column.

| Dashboard | Fuel | Trips |
|---|---|---|
| <img src="screenshots/en/mobile-dashboard.png" alt="Dashboard" width="260"> | <img src="screenshots/en/mobile-fuel.png" alt="Fuel" width="260"> | <img src="screenshots/en/mobile-trips.png" alt="Trips" width="260"> |

| Evaluation | More | Settings: Car |
|---|---|---|
| <img src="screenshots/en/mobile-report.png" alt="Evaluation" width="260"> | <img src="screenshots/en/mobile-more.png" alt="More" width="260"> | <img src="screenshots/en/mobile-settings-car.png" alt="Settings: Car" width="260"> |

| A trip on the map | Tyres | An invoice, step 1 |
|---|---|---|
| <img src="screenshots/en/mobile-trip-map.png" alt="A trip on the map" width="260"> | <img src="screenshots/en/mobile-tires.png" alt="Tyres" width="260"> | <img src="screenshots/en/mobile-invoice.png" alt="An invoice, step 1: what was read" width="260"> |

| An invoice, step 2 | An invoice, step 3 |
|---|---|
| <img src="screenshots/en/mobile-invoice-category.png" alt="An invoice, step 2: the category" width="260"> | <img src="screenshots/en/mobile-invoice-save.png" alt="An invoice, step 3: the form, filled in" width="260"> |

More: [User guide](guide.md) · [Install](install.md) · [MCP access](mcp.md)
