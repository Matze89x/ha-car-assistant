# User guide

🇬🇧 English · [🇩🇪 Deutsch](guide.de.md)

Car Assistant is a logbook and dashboard for your cars. Everything is explained on the page itself; this is the short tour.

## The three levels

Every setting lives on exactly one level, so you always know where to look. *Settings* has three tabs: the car first, then you, then the whole app.

- **Car** - only the car shown under the title. Switch the car with the sign next to its name.
    - the photo, the video, the design and the icon
    - the backup, archive and delete
- **User** - you.
    - your login: name, password, passcode and passkeys ([how it works](#sign-in-passkeys-and-passcode))
    - your devices and all your notifications (one list for every car)
    - *Personal settings*: the start car, the design, how many entries a list loads at a time (10, 25, 50 or 100), the **navigation app** that the button *Start route* opens everywhere (Google Maps until you choose another) and whether the pages may be [zoomed](#zoom-on-the-phone) (off: they stay at 100 %), the **soft tap** at the bottom bar (iPhone) and the **sweep animation** of the start page (off by default: the bars and marks of the tiles drive in once when the page opens, then not again for 5 minutes)
    - the start links for a [web app per car](#a-web-app-per-car)
- **System** - the whole app, for every car and every person ([card by card](#the-system-tab-card-by-card)).
    - one **Region** card: language, date and time (order of the date, 12 / 24 hours), **time zone** (automatic = the one of Home Assistant; summer and winter time follow), units and currency
    - design, map and fuel prices
    - sensors in Home Assistant
    - [MCP access](mcp.md)
    - sources and updates: a daily look for a new Car Assistant, for package updates and for new packages, on until you switch it off (the dot at the foot of the side bar turns amber when something is new)
    - the address of the app and the backup of everything

## Every page looks the same

Each page starts with the same header:

- the symbol and the name of the page, with the name of the car below it
- the buttons on the right (add, edit, export ...). On a phone they are round icons, on a tablet the main one (the red one) carries its word, on a wide screen every one does. Hold the pointer over one to read its name.
- the light grey **(?)** among them, always a round icon. It opens the place of this guide about the page, in a new window.

Right under the header, always in the same place, sits the *notice tile*. It holds the short introduction of the page (with an ⓘ) and, when needed, messages: *Saved* (green, fades away), warnings (yellow) and errors (red).

Everything else follows in the same order on every page, with the same spacing.

A small **(?)** behind many headings of the settings opens the matching place of this guide, also in a new window and in the language of the app.

**Buttons.** Less important actions are light, outlined buttons. A row of buttons stays on one line. Only the one main action of a page is a filled button.

## First start

A short introduction of **five steps** shows you around.

1. **Welcome** - choose the language and the design.
2. **Overview** - the six places of the bar (Dashboard, Trips, Security, Map, Fuel, More) and three promises: everything belongs to one car, your data stays with you, and you switch off what you do not need.
3. **Your car** - a name is enough. The plate, the fuel and the odometer are optional. You can also load a demo car for a first look. Everything else you can fill in later, any time: make, model, year, identification, technical data, energy and papers.
4. **What do you want to use?** - every function has a one-line explanation and is on to begin with. Switch off what you do not need.
    - The Workshop and the Documents are one row each.
    - At the very bottom, under *Extras*, stand the plugins and integrations your sources offer - the official one and the ones you added yourself (sources belong to the app, not to one car) - all off until you want them: for example **Home Assistant** (a plugin that brings the entities of the integrations you run there into the car quite simply), **Coding**, the **Additive** (your own plan for fuel additives; it is not offered to an electric car) and **Breakdown & accident** (the emergency card for the glove box). A package that needs a newer Car Assistant than yours is not offered.
    - The list is read from the internet **when this step opens**, so it is always current; without a connection the copy that came with the app (or the list known before) stays and a note says so, so the introduction never stops. What you switch on is fetched fresh when you continue. Nothing is installed before. A package with its own code waits for your approval on its own page (More → Integrations).
    - **Every further car** goes through the same step right after you create it - there is no way round it, only *Continue* - so each car gets exactly the functions and extras it needs. The car is saved before this step, so *Cancel* at the left takes it away again with everything of it, as if it had never been made (only while the car is still in this step).
5. **Who may open Car Assistant?** - only inside Home Assistant, or also from outside with a login.

At the end, a **finish** page suggests the first steps: enter the odometer reading, add a fill-up, note your last service, connect the car. The same steps wait on the dashboard in the list *Get started* - with the vehicle passport and an appointment besides.

You can change everything later. A function you switch off is only hidden - your entries stay.

## Dashboard

The dashboard is the start page of your car. It shows your widgets.

**The warning bar** sits under the picture of the car and shows only what needs a look, for example *Diagnosis - 3 faults found*, *Fuel - 6.5 L left*, *AdBlue - 1,900 km left*, *12 V battery - below 12.1 V*, *Particulate filter - 3 regenerations aborted*, *Inspection - in 34 days* (the inspection only from two months before its date) or *Alarm system - triggered* (red, the moment the car's alarm has gone off). With nothing to show there is no bar.

- The fields show only their icon: green on the left (something is on or running, or a step is offered, such as noting a refuel), yellow in the middle (due soon), red frame on the right (due now).
- Tap an icon to open it (name and one line), tap it again to open its page. Another field closes the first one, and after 10 seconds it closes by itself.
- When the car's alarm has gone off, the field *Alarm system* glows red and a ring runs out of it. No other field blinks. If your device asks for less motion, the field glows red without moving.
- You set the bar up on the dashboard itself, under *Customise dashboard*: it then shows ALL fields with example values. Tap a field to open its window. There you switch it on or off for this car and, where it has one, change its limit (days before the inspection, AdBlue range, battery voltage, ...) and press *Save*. Distances and temperatures are in your units; an empty limit means the default again.
- The limits of the fuel or charge level are those of the energy of the car (the window of that field leads there), and a value the car reports itself (for example the limits of the soot filter) wins over the figures of the bar.
- Fields that need a channel (washer fluid warning, brake pads, additive, coolant, doors and windows, charging, the alarm system) appear only when the car reports it.

**A look ahead.** From the pace of the last six months (that needs readings at least two weeks apart) some tiles say what is coming: the fuel tile *Next refuel in about n days* (when the car reports its range, no older than three days; not for an electric car; only up to 90 days ahead) and the odometer tile *about X km a year*. The Workshop tile says how far the AdBlue still lasts when that is the next job and the car reports it.

**Arrange it** with *Customise dashboard*:

- Move, hide and resize the widgets.
- The pencil of a widget opens its settings, for example the look of the odometer - or, for the tiles *Security*, *Workshop*, *Appointments* and *Everything due*, how much they say.
- The same window has *Show* for *Appointments*, *Workshop*, *Security* and the fuel widget: always, or only when it matters - an appointment from 90, 30, 14 or 7 days before, work that is nearly due or overdue, a security warning, or a low tank. While you edit, a widget that would be hidden is shown pale.
- *Edit video or photo* opens the picture window.
- Moving, hiding and resizing are saved at once. Tap on the page beside the widgets (or press Escape) and the editing is finished.
- In the settings window of a widget a choice shows on the tile at once and is kept with **Save**; the x, **Cancel**, Escape or a tap beside the window leave everything as it was.

A car you add starts with **Quick entry** at the top. Two widgets can be switched on or off with *Customise dashboard*: **Quick entry** (buttons for a fill-up - or a charge -, the odometer, a trip and a job in the Workshop) and **Costs** (what the car cost this month and this year).

**Every widget looks the same:**

- icon and title on the left
- a small note (the car's last signal) or an arrow on the right
- then the figure and at most one line. Status chips sit on the right, the text on the left.

*Attention*, *Vehicle data* and *Position* are always one full row. All other widgets can be small or a full row. Some widgets show only when they have something to say.

- *Car data* shows one slim line per value. In its settings (*Customise dashboard*, the pencil) you tick which values it shows: at least one, at most 500. Every value the car has reported can be chosen – also each door, window, wheel and light on its own, and the plugins' own channels, under the name of the plugin (those a plugin shows on a tile or page for everyone, the others for administrators only). In the selection each name has, small below it, the channel the value is sent under (that also tells two equal names apart) and, beside it, the current value. A state such as *closed* or *comfort* is written in your language. **Engine and gearbox** show here as far as the car reports them: gearbox oil temperature, gear, engine speed, clutch temperature, boost pressure and exhaust gas temperature. With the ignition off, or a car silent for half an hour, gear, engine speed and boost pressure are left out. **Values of plugins** (what a plugin declares for Home) show here too, with their label and unit. Until 0.9.19 both were tiles of their own: what you had shown stays shown, what you had hidden stays hidden.
- *12 V battery* shows what the car reports: the **charge level** (where it knows it) as the big figure with the voltage beside it, else the voltage. The tile turns yellow below **50 %** or below **11.9 V** and says the battery should be charged; both limits are yours to change in the warning bar's settings. *Simple* shows the figures and the verdict; the standard adds a scale and the last seven days as small bars; *Detailed* draws the battery and shows the seven days of both with their values. A day counts with its **lowest** reading, and the history starts with the day the car first reports. A car that reports neither has no such tile.
- *Position* shows the place, whether the car stands or drives here, the map and three navigation links. While you drive, the header says **Live** in green with the seconds since the last report, the card adds street and speed (when the car reports them) and a bar *Recording your drive* with start time, start place and distance. The same bar stands on top of the *Trips* page while you drive.

**Every due thing has ONE place on the dashboard** - a date is never a job, and a job is never a date:

- **Workshop** shows what is coming of your plan (the jobs of *Maintenance*): the job that comes first, with its days or kilometres and a bar for how much of its interval is used; when further jobs are near their limit too, one line says how many more are due (*Detailed* lists the next jobs). Kilometres are counted in days at the pace of your car, so days and kilometres stand in one order. Without a plan the tile names the last entry of the service book. A date never shows here.
- **Appointments** shows only dates: the next one as a big number of days with its title and day, then one line: how many are overdue, else what comes after it. *Detailed* lists up to six dates. What is coming in the next days comes first. What was missed a short time ago follows. What has been late for more than 30 days is set back: it is not hidden, it is one line *n overdue* at the end.
- **Security** shows first how many fault codes of its newest diagnostic scan are open (not marked done, not hidden, the scan not older than 30 days): the tile says *n fault codes*, red when one of them is *Permanent*, otherwise yellow. Without an open code it says what the car reports instead - *n open* (doors, windows, messages) or *All good*; below it, the standard names the first two open things or, with nothing open, the lock, and *Detailed* lists the lock and what is open. No date belongs to this tile - the inspection (MOT / TÜV) included: every date is on *Appointments*.
- **Everything due** is the one list that has everything that is due, in the same order. Every line leads to the page where the thing lives. A new dashboard does not show it - the tiles above say the same things; switch it on in *Customise dashboard* if you like a list over all of them.

**How much a tile says:** the pencil of a tile (*Security*, *Workshop*, *Appointments*, *Fuel*, *Last trip*, *Average consumption* and others) has the setting *Amount of information*. A change shows at once; *Standard* is what is described above. A tile is as high as what it holds: at *Simple* and *Standard* two small tiles share a row, at *Detailed* a tile takes the whole row for its list on a phone, and a small tile that would stand alone takes the row too.

- **Simple** - the essentials: *Security* the state (all good, n open or n fault codes), *Workshop* the job that comes first, *Appointments* the next date, *Everything due* two lines.
- **Detailed** - more rows: *Security* the central locking, every open door and window and every message of the car (four rows at most); *Workshop* the first six jobs of your plan, near their limit or not; *Appointments* up to six dates; *Everything due* eight lines. A line *+ n more* says what is still left out.

**The list *Get started*** is on the dashboard of a car that still has something to do. A line leaves for good the first time you open it - there is nothing to save or to finish - or as soon as its step is done, whichever comes first:

- *Enter the odometer reading* leaves when any reading is known.
- *Scan or complete the vehicle passport* leaves when the VIN, the first registration or the HSN / TSN is in the vehicle passport. Where the scan is not installed on your server, the line says *Complete the vehicle passport* only.
- *Add your first fill-up* (a car that is charged: *Add your first charging session*) and *Add a service entry* are there only while that page is on. Each leaves with its first entry.
- *Add an appointment - for example MOT / TÜV* is there only while the page *Appointments* is on. It leaves with the first appointment - the reminders come from that page.
- *Connect the car - install a plugin* leaves when a plugin is installed or live values arrive - and when you keep the log by hand (a fill-up or a service entry is in).
- *Write your own plugin - an AI assistant can help* opens the page for plugin authors in a new window. *Read the user guide* opens this guide. Both stand under the open lines and go with them; each also leaves when you open it.

When every step is opened or done, the whole list is gone - the two lines that teach go with it. There is nothing to switch off and nothing to save.

**A car with two energies:** the first energy is the big figure, with its range. The second energy is a bar under it: the battery of a plug-in hybrid (with *the range on the battery alone*, when the car reports it), or the petrol tank of a range extender - whose battery is the big figure.

## Quick entry: the odometer and fill-ups

The two things you enter most need **no plugin and no typing marathon**. Both work on a car that is connected to nothing.

Should the values arrive by themselves instead? [Connect your car](connect.md) explains the four ways step by step, also for beginners.

### Update the odometer in five seconds

1. Open the dashboard of your car and tap the odometer. It turns over to a box. (A link to `…/v/<car>#odometer` opens it at once - the *Get started* list of a new car uses it.)
2. Type the number and press the arrow. **Or** tap the camera button: take a photo of the odometer - straight and close, with the whole number readable - or pick a photo from your phone.
3. The server reads the photo and puts the number in the box. It says *Read from the photo - please check the number before you save*.
4. Look at the number and press the arrow. Nothing is saved before.

The number is compared with the last reading. A warning appears when it is lower or far higher.

- The photo is read **on your own server** (text recognition with Tesseract, nothing goes online) and is never stored.
- The same camera sits inside the *Odometer* field of the form that adds a car (and of step 3 of the introduction). The photo fills the field, which stays marked until you type over it.
- A new car has no last reading yet, so there is nothing to compare the number with. Check it before you press *Add vehicle*.
- The number may stand anywhere on the photo, with or without *km* or *mi* beside it. A photo of only the little display works as well.
- **Miles and kilometres:** your **Units** setting decides (*Settings → System → Region*). A number on the photo is taken in that unit, as it stands. Only when the photo clearly shows the **other** unit with that number - *mi* or *miles* while the app counts in kilometres, or *km* while it counts in miles - is it converted, and the page says both, for example *Photo: 53,450 mi = 86,019 km*, on the buttons too. *km/h*, *mph* and the numbers on the dials do not count as a unit. There is nothing to switch. When the other unit was read only once, too little to be sure, the box stays empty and both are offered: the number as it stands and the converted one. A unit printed very small or faint can be missed: look at the number before you save, and type the right one if it is wrong.
- When the reading is not sure which number is the odometer, it does not fill the box. It asks *Which one is it?* and shows the likely numbers that fit your last reading as buttons (four at the most). Tap the right one - it goes into the box - or type the number. Nothing is saved before you press the arrow.
- The photo of the odometer shows the same calm bar as a receipt (*Preparing the photo*, *Uploading the photo* with the real percent, *Reading the page*, *Checking the values*, *Cancel*, *Try again* when the connection drops); when it is done, the bar gives way to the note *Read from the photo - please check the number*. Where the instrument cluster is bright on dark glass, the reading starts with the view that suits it and uses the processor cores at the same time, so it is usually done within a few seconds.
- Tips for the photo: straight and close, the whole number readable, no reflections.
- While a plugin reports the odometer, the box is fixed. There is nothing to type.

![The odometer turned over: a photo of the cluster was read](screenshots/en/odometer-photo.png)

### Fill up in three taps

1. Open *Fuel* and tap the plus button. (Or use *Get started → Add your first fill-up*. The link `…/fuel#fuel-add` opens the form.)
2. Tap *Scan* (the camera opens) or *Load file* (a photo from the library, or a PDF receipt from a fuel app or an e-mail). The form fills in: **date, station, fuel, amount, price per unit, total** and - when the station printed it (*KM-Stand*, *Odometer*) - the **odometer**. The filled fields are marked.
3. Look at the marked fields and save. Amount × price = total is checked to the cent: a misread digit is found, a missing value is calculated, and the form says so.

- The photo is read **on your own server** (text recognition with Tesseract, nothing goes online) and is never stored. The add-on has the text recognition built in. On a manual install the buttons appear when Tesseract is installed (with the language data for German and English, and for Polish or French if the app or the country is Polish or French).
- The reading is patient. When the first try does not add up, it tries again: with another page layout, a sharper and bigger copy, black and white (faded thermal paper) and the photo turned back a little (a crooked receipt). It keeps the best.
- The odometer of a receipt is only offered when it fits the last reading of the car.
- While a receipt is read a calm bar shows each step: *Preparing the photo*, *Uploading the photo* (the real percent and how much has gone, for example 1.2 of 2.4 MB), *Reading the page* with the seconds and *Checking the values*. The fields appear one after the other, yellow until they are checked, and you can correct them meanwhile - what you typed is not overwritten. *Cancel* ends the waiting; when the connection drops, the bar says *Upload interrupted - try again* and *Try again* sends the same photo once more. A receipt that lies on its side or upside down is turned right first.
- A photo longer than 2600 px is made smaller in your browser before it is sent (the server brings every photo to 2000 px anyway). A big picture uploads fast and is read the same.

![A fuel receipt read: the form is filled in](screenshots/en/fuel-scan.png)

### Bring in fill-ups from another app

A CSV file of another app (Fuelio and others) can be imported in four steps.

1. Open *Fuel*, press the arrows at the top right (*Export and import*) and choose *Import CSV*.
2. **File:** choose the CSV file of the other app (in Fuelio: the menu of the car → *Export* → *CSV*). The file is read on your server. Nothing is saved yet.
3. **Columns:** the columns of the file are listed.
    - *Date* and *Amount* are needed. *Odometer*, *Total price*, *Price per unit*, *Full tank*, *Station* and *Notes* are optional.
    - For each point you choose the column that holds it, with an example value beside the choice.
    - Car Assistant has guessed from the names (a Fuelio file is set up completely). Change what is wrong.
    - Below, you say what the file counts in (kilometres or miles, litres or gallons - a Fuelio file says it itself), in which order its dates are written (found by itself) and whether entries that are in the log already are skipped (on).
4. **Import:** the page says how many fill-ups are ready, how many are skipped and which rows could not be read. It shows the first rows as they will be saved. *Import* writes them. The last page says that it worked.

- The same file can be imported twice. A row with the same day and the same amount (or the same odometer) as an entry that is in the log already is skipped.
- Several date formats, decimal commas and thousands separators, semicolons or tabs between the columns and old Windows files are understood.
- A file with several tables (Fuelio writes its vehicle, its fill-ups and its costs into one file) is read from its fill-up table.
- Everything is stored in the units of the app (kilometres, litres) and shown in the units of your settings.

## Vehicle data

The vehicle data is the passport of your car: everything you know about it, in one place.

**What you see**

- **The top** is the data sheet of the car: make, name, plate and *model variant*, a tile each for energy, gearbox, drive and body, and, if you like, a picture of the car. To begin with there is none; under *Edit → Picture* you choose one of the car's photos, the drawn car or *Automatic* (your dashboard picture when it has no background, else the drawn car). Below it the key figures: power, displacement (or battery size), odometer with the distance per year, and the year with the age. A figure you have not filled in is simply not there. The VIN stands on its own plate, with a button to copy it.
- **The data**, in groups. Only what you have filled in is shown, and every value once: what a tile at the top says has no row below. HSN/TSN and the paint code have a button to copy them. The **next inspection** is the date from your appointments (a date that has passed is marked with the days overdue); without an appointment it is an estimate from the first registration.
- **The notes.**
- **The equipment:** the list of what your car has. It has twelve fixed areas (Comfort, Seats, Controls, Lights, Lines & packages, Interior, Wheels & tyres, Technology & safety, Exterior, Infotainment, Driver assistance, Glazing & roof). You can move the areas up and down, but not change them.
    - Every feature has a status: *standard*, *special*, *retrofitted* (blue tick) or *not fitted* (red cross). You can add a code, for example a PR number.
    - The pencil changes one feature. There you can also move it to another area.

**Change the data.** The pencil opens the form. The form is split into boxes (*Your vehicle, Identification, Technical, Energy, Papers*) and has one **Save** in the page header.

### The boxes of the form

A new car only asks for the **basics**: the *name* (the one must), plate, energy and odometer. Everything else you add later, in boxes that fold open:

- **Your vehicle** - name, plate, year, make, model and the **fuel or energy**. If the car has two, you choose the *second energy* here, too (see [Cars with two energies](#cars-with-two-energies)).
- **Identification** - variant, build date, **first registration**, type or generation, HSN, TSN and the **VIN**.
    - From the first registration the app estimates the next inspection by the rule of your country (*Settings → System → Region → Country*): Germany the first after 3 years, then every 2; Poland the first after 3 and 5 years, then every year; Great Britain the first after 3 years, then every year; and so on. Where the country has no rule, no date is guessed. A date you enter yourself always wins.
    - Type the VIN yourself. If a plugin connects your car later, it has to report exactly this VIN.
- **Technical** - engine, power, displacement, engine and gearbox code, drive, gearbox, seats, body, empty and gross weight, towing weight braked and unbraked, oil specification and amount, the **emission class** (Euro 1 to Euro 7), the **CO₂ value** (a pure electric car is asked for neither) and the **environmental badge** (the sticker on the windscreen: green, yellow, red or none - not the same as the emission class).
- **Energy** - tank size, battery capacity, the AC and the DC plug, the 12 V battery, the *Energy view* and the **warning levels**.
- **Papers & look** - colour, paint code, key numbers and notes.

**Warning levels.** The bar and the symbol of the fuel or battery level turn yellow, then red.

- Empty fields mean the standard: **yellow at 25 %, red at 10 %**.
- The two *range* values only count when you fill them in. The worse of the two wins.
- The *Energy view* is *Automatic* (electric cars say "charging", everything else says "fuel" - only the words change) or your own choice.

### Scan the registration certificate

The **Scan** button at the top of the vehicle form reads the registration certificate of a German car (the *Zulassungsbescheinigung Teil I*, the “Fahrzeugschein”) and fills in what it says.

1. Press **Scan**. The window *Scan registration certificate* opens.
2. *Scan* takes a photo (the phone opens its camera). *Load file* takes a photo from the library or a PDF.
3. When the reading is over, the window says what was filled in.
4. *Close* brings you back to the form, at the first field that was filled.
5. Check the marked values and press **Save**. Nothing is saved before.

The file is read **on your own server** (text recognition with Tesseract, nothing goes online) and thrown away at once. The name and address of the holder are never read.

![The vehicle form after a certificate was read: the scan card and the marked fields](screenshots/en/registration-scan.png)

- **What it fills in:** licence plate, make, model, type (field D.2), first registration, HSN, TSN, VIN, body, fuel (and a second energy: gas or electricity), power, displacement, seats, permitted gross weight and colour.
- **Only empty fields.** What is written already stays. (The fuel of a new car counts as empty until you choose one.) Where the certificate says something else, the card names those fields (*not changed*). *Use the values of the certificate* takes them over when you want.
- **Marked fields.** What came from the certificate has the accent border, and the groups with filled fields open. A **yellow** mark says that only one of several readings found it - look at these twice.
- **The next inspection** (field X on the left page) is offered as an appointment. With the switch on, an *Inspection* appointment for that month is added when you save - only when the car has no open inspection appointment yet. A month that was read only once is offered with the switch off.

**For a good result**

- Take all three pages in one picture: flat, in good light, without reflections. A picture that lies on its side or upside down is turned by the app.
- The reading is an estimate. The table has ruling lines, the paper has a security print and a photo has uneven light. So each of the three pages is turned level, cleaned of lines and light, enlarged and read several times. What the readings agree on counts.
- A field may stay empty or have a digit wrong. **Always check the marked values.**
- A photo longer than 2400 px, or larger than about 1.5 MB, is made smaller in your browser before it is sent (the small print stays legible). A PDF and a small photo go as they are.
- A clear photo is read twice, in parallel on devices with several cores, and is done as soon as both readings agree. A poor photo gets more readings, but at most about 40 seconds: when that time is up, the app shows the best result so far (with the single-reading fields marked yellow) instead of waiting on.
- Without text recognition on the server the card is not shown.

**How fast, and why**

- The reading runs in the background: after you send the picture a calm bar shows the step (*Preparing the photo*, *Uploading the photo* with the real percent, *Reading the page* with the seconds, *Checking the values*; *Cancel* ends the waiting and a dropped connection offers *Try again*), and the fields found by the first reading appear in the form after a moment - yellow, because they are not checked yet. You can correct them while the rest is still read; what you changed is not overwritten. A finished scan keeps only its answer (never the picture) for ten minutes, and only you can ask for it.
- Most of the time goes to the text recognition: three pages, each read in 2 to 3 ways, and a result counts when the readings agree. A smaller first reading would be quicker, but the seats, the colour and the model type suffer (measured: 96.5 % of the fields right with the full size first, 92.8 % with a smaller one), so the first reading stays full size.
- A picture on its side is recognised by a quick check of the orientation (about half a second) and read once, not in both directions. If the check is not sure, or the language data for it is missing, both directions are tried as before.
- The reading stops at 40 seconds of its own work at the latest, with what it has found by then.

The certificate below is **made up** - every value is invented, as is the one in the picture above. It shows the kind of photo the reading is made for (`tools/practice_registration.py` writes such certificates, see [Maintaining](maintaining.md)):

![A made-up registration certificate, photographed](screenshots/en/registration-sample.jpg)

## Settings of a car

These cards belong to the car shown under the title. The card *Appearance* holds the design, the icon and the photo and video of the car.

### The design of a car

The car's own design, with its own colour wheel. *Like the system* follows the design of the system settings.

### The icon of a car

The car's own icon. It shows in the menu, in the browser tab and on the home screen. An iPhone keeps the icon a web app had when it was added: after a change of the icon, remove the web app from the home screen and add it again.

### Photo and video of a car

Up to **10 files per car**, photos and videos together. When you add an eleventh, the oldest drops out.

There are two areas. Each one has its own tile to add a file: what you add there is chosen there right away.

- **For the dashboard** - a photo or a video.
    - A video plays once at each visit and then stays on its last picture.
    - That picture is kept on the device. So a picture is always there, even when your phone does not start the video (for example in low power mode).
    - Tap the picture to play the video again. If it cannot be played, a tap tells you why.
- **As the car's photo** - a photo, used when you choose a car and in every list.

Tap a picture to choose it; the choice is saved at once. The cross on a picture deletes it (it asks first). While a file is sent, the tile says *Uploading …*.

**Big pictures are made smaller before they are stored.**

- Your browser does it while the picture is sent, so a big picture (a cut-out of 4000 px, for example) uploads fast.
- The longest side becomes at most **1920 px**. (The app shows a car about 500 px wide at most, 1500 px on a phone with a very sharp screen.)
- A PNG stays a PNG, with its transparency (a cut-out keeps its glow).
- A JPEG or WebP loses its position data (GPS, camera).
- A picture that is small already is kept exactly as it was.

### Back up and manage a car

Back up this car, archive it or delete it. *Back up* opens a window where you choose what comes along and download the file. See [Backups](backup.md) and [Archive and delete](#archive-and-delete).

## Pages of a car

Each part below explains one page, and only that page. If you switched a page off, you can skip its part.

### Trips

**Trips** lists the trips you drove. It has four tabs: *Trips*, *Analysis*, *Km counters* and *Odometer readings*. You see one tab at a time.

**How a trip is recorded**

- A plugin delivers positions (and, when it knows it, the ignition); the app makes the trips itself.
- A drive is over when the ignition goes off, or after about ten minutes without a new position. Then it appears in the list.
- Positions that arrive later are added to the drive they belong to, for example after a dead zone - not after the ignition was off and not after a restart of the app.
- A hop of less than 0.3 km is left out.
- **A recording that began late** (the car left an underground car park without reception, say): when the car was last seen clearly elsewhere (0.5 to 20 km away), the trip is marked *Earlier start?* and names an estimated start time. *Use time* takes over that time and nothing else (place and distance stay), *Dismiss* removes the suggestion. Nothing changes before you tap.

**The tab Trips**

- The trips are listed by month.
- At the top one slim bar shows the last 30 days: *30 days · 14 trips · 300 km · 10:30 h*.
- The **magnifier** at the top right opens the search. While a search is on, the box stays and the magnifier lights up. It looks at the addresses, your own names of places, the streets, the notes, the driver and the date as it is shown.
- Tap a trip to open its card:
    - distance, duration, average speed and top speed
    - consumption (an estimate from the average of the car; a car with two energies shows both, in litres and in kWh per 100 km)
    - the route on a map in full width, coloured by speed: blue = slow, green and yellow in between, red from 130 km/h. Start and end are marked.
    - your driving style (it needs recorded positions)
- A trip you typed by hand shows duration and average speed from the times you gave.
- You can set the start and end time when you add or edit a trip, also for a recorded one. A time or date you set yourself stays, even when positions arrive later.
- Start and end each have a **date and a time**. The end date fills itself and moves with the start date, until you type it yourself; an end before the start counts as the next day. A drive can last up to 30 days. Neither start nor end can lie in the future (5 minutes of grace for clocks that differ).
- Every trip in the list has one **pencil** in the top right corner: it opens the page of the trip. There the card *Edit trip* holds everything - dates and times, category, places, odometer readings, driver, notes - with *Delete* and *Save*; the place names are right below. The list is ordered by date and start time.
- **Category and driver.** Both are chosen from a list; the pencil inside the field opens it: enter a new entry, rename one or delete one. The categories begin with *Private*, *Business* and *Commute*; they follow the language of the app until you rename one. Renaming changes the name everywhere, also on the trips that carry it. Deleting only takes the entry off the list: every trip keeps it, it is still shown, exported and counted, and entering it again brings it back. The last category cannot be deleted. A category cannot be renamed to a name that trips still carry from a deleted one; enter that name again to use it. A new trip - recorded, imported or typed - gets the default category of its car, or without one *Private*; without *Private* in the list it gets the first category that is left. A CSV import recognises your own categories by their exact name. The lists are for all cars. When the car says who is driving (the channel *Driver*, for example a Home Assistant helper), a recorded drive gets that name; a driver you set yourself stays. An emptied helper, *None* or `-` says that nobody is named. Under *Analysis*, *Distance per driver* adds up the trips per driver as soon as one trip of the car has a driver. The *notes* of a trip are free text. Every account of the app is on the list of drivers and stays there (it can be renamed, not taken off), and on a trip typed by hand the person who is signed in is already chosen (a *default driver* of the car goes first, see below) - the account here, or in the Home Assistant panel the user signed in there. A name you rename or delete on the list is renamed or no longer chosen for them, too (the users of the app cannot be deleted). As soon as trips carry drivers, the **magnifier** of the log book and of its analysis also offers a field *Driver*: trips and analysis then show that driver only, until you press the cross beside the name. While filtered, the window *Short trips* (it always counts the whole car) and the bar of a drive being recorded (it has no driver yet) are hidden.
- **Default driver and default category.** Is this car mostly driven by one person, or mostly for one thing? Open the list (the pencil in the field *Driver* or *Category*) and tap the **star** beside an entry: the star is then filled. There is one driver and one category per car; tap the star again to take it back. From then on a new trip of this car gets them: a recorded one (a driver the car reports goes first), one typed by hand (already chosen, you can change it), one added through MCP that names none, and one made from a GPX file. A CSV row without a category gets the default category; a row without a driver stays without one. If the car has trips that say something else, the app asks an administrator once (anybody else sets the default for new trips only): **Yes, all** writes the choice on every trip the car already has, one by one, so it shows on the trip's page, in the list, in the analysis, in the search and the filter and in the exports. What a trip said before is overwritten - for the category that means private and business trips too - and this cannot be undone, so make a backup first if you are not sure. **New only** leaves the trips as they are; **Cancel** changes nothing. A drive that is still being recorded is not a trip yet and gets the default when it is made. Renaming an entry renames the default too; taking it off the list ends it.
- **What cannot be right is said while you type**, and *Save* stays grey until it is put right: a start or end in the future, an end before the start, more than 30 days, an end odometer below the start. What is only unlikely gets a hint and can be saved: longer than a day, an average above 250 km/h, another trip at the same time.
- *Source* says who made the trip: *Manual*, *Recorded by <plugin name> from the position of the car*, *GPX import* or *CSV import*.

**Bring trips in and take them out**

- The button *Export / Import* at the top of the page opens both: saving your trips to a file and reading a GPX or CSV file.
- *Export* writes a PDF or a CSV file.
- *Import GPX* reads a GPX file. One file is one trip.
- *Import CSV* brings in the trips of a logbook app, a spreadsheet or an export of this app. It takes three steps:
    1. **File:** choose the file. Nothing is written yet.
    2. **Columns:** Car Assistant guesses which column is the date, the end date (if the file has one), the times, the places, the odometer readings, the distance, the category, the notes and the driver. Change what is wrong. A date and a distance are needed - or the odometer at the start and at the end.
    3. **Import:** the page shows what is ready, what is skipped (it is in the trip log already) and which rows could not be read. Nothing is written before you press *Import*.
- The same file twice adds nothing.

**The tab Km counters**

- A km counter counts the kilometres from a start reading up to today's odometer - or up to an end reading you enter.
- Use it for everything that has its own kilometres: the leasing or insurance year, the tax year, business use since a date, a holiday trip.
- The plus at the top right starts a new counter, from today and today's odometer.

**The tab Analysis**

- The small tabs at its top choose the time span.
- It shows the number and the length of your trips and their share by kind.
- It shows a bar chart of the trip lengths and a heat map of weekday and time of day.
- It shows your **driving style**: a rating from 0 to 100 and a name (*Feather foot*, *Cruiser*, *Composed*, *Speedster*, *Sporty driver*, *Corner carver* or *Full-throttle hero*), made of five parts (throttle, braking, bends, flow and speed), each with its bar, a tip for the weakest one and the trend against the 30 days before. It needs recorded drives with times: until there are 3 drives and 15 km it says what is missing instead of guessing. The same ring is the tile *Driving style* on Home. In the settings of the tile (*Customise dashboard*, then its pencil) you choose whose drives it rates: *All drivers* (the standard), *Me* (whoever is signed in) or one driver. The tile then names that person, and a tap opens the analysis narrowed to them. With too few drives of that person it says so.
- For a **diesel** it also shows **short trips** in a window of its own: how many of the last 30 days' trips were short (under 10 km or under 15 minutes), how many were short one after the other and when the last long drive was (at least 25 minutes at a steady speed). The window leads with the state in words - *Mixed well*, *Recently warmed through* (many short trips, but a long drive in the last 7 days), *Take a longer drive soon*, *Time for a long drive* - with the share of short trips as a bar; how it is counted is folded at its foot. A diesel engine that is only driven short distances never gets fully warm - the block says so as a hint, never as a diagnosis, and gives a tip. It needs at least 5 trips in the window. The same figure is the tile *Short trips* on Home (only on a diesel), and you can ask for one message a week in *Settings → User → Notifications* (*Mostly short trips*) - it comes only in the red state.
- It also shows hard brakes per 100 km, the average speed while moving, the share of standing and the top speed.

**The tab Odometer readings**

- Every odometer value of the car, month by month. See [Odometer](#odometer).

**Own names for places (place alias).** Open a trip that has a recorded route and name its start or end, for example *Home*. Every trip that starts or ends within the radius (25 m, or 50 / 100 / 200 m) shows the name, older ones too; exports show the name with the address. Delete the name and the address is shown again. Trips without recorded points (entered by hand) cannot be named. The form of a trip has the button *Manage place names* with the list of all of them.

### Security

**Security** shows what your car says about itself right now. It only shows what your car reported. Nothing is guessed.

When the car reports something **and** a plug-in has scanned it (or can), the page has two tabs: **Overview** (the car with everything it reports around it, and the diagnostic scan - side by side on a wide screen, else one under the other; a tap on the scan leads to its tab) and **Diagnosis** (the scan of its control units). A car that has only one of the two shows the page without tabs. The tile *Security* on Home counts the fault codes of the newest scan (younger than 30 days) too, and the dot on the tab *Security* lights for them. The tab *Diagnosis* is the scan of the control units of your car; the card *Diagnosis* in *Settings → System* is something else, a report about the app itself ([Diagnosis](diagnosis.md)).

**A live connection to the plug.** When a plug-in of the car can talk to the diagnostic plug while you watch, *Diagnosis* is a page of its own. **Connect** first - with a plug-in that reports it, the button is grey while the OBD device is not reachable or the ignition is off, and says which; then **Quick** (only what the gateway reports) or **Full** (every control unit) reads, **Clear all** clears after a question, and each control unit has its own *Read* and *Clear*. The **ELM Terminal** is there while you are connected and shows what goes back and forth; type `help` for the commands you can enter there. On a phone a tap into it, or the button at its top, lets it fill the screen; the button, or a tap elsewhere, closes it again. Nothing that writes can be typed, and nothing of a connection is stored. Do nothing for 5 minutes and the connection is closed (never while something runs); 5 minutes after it ended, its messages and lines are gone. While a search waits, the tile says why, when the plug-in names a reason. A search that ends without a result shows here too. *Send again* appears for a full search that nothing came back for.

- **The car from above.** Around it stands one small field for each thing the car reports: locking, alarm system, doors, windows, ignition, parking brake and messages. What it does not report has no field.
    - An open door or window is red and swung out. The rest stays quiet.
    - The headline says what is open (*Window front left open*, or *3 open* with a chip for each part) or *All closed*.
    - *Central locking* says *Locked* or *Unlocked*.
    - *Updated 5 minutes ago* is the time the **car** reported it, not the time you opened the page. A parked car that sleeps keeps its last state. The age tells you how fresh that is.
    - This tile is there as soon as the car has reported a door, a window or the lock. The car from above stands on the page even before that, grey.
    - **Ignition**, when the car reports it: the headlights of the drawing shine while it is on.
    - **Alarm system** (channel `alarm_state`): a soft glow around the car, in its shape - green and breathing very slowly while armed, red and flashing once it has gone off (nothing moves if your device asks for less motion); the headline then says *Alarm*, also on a page that is already open. The words under the headline are *Secured* (armed), *Unsecured* (disarmed) or *Alarm off*. Below *Alarm* it says since when: *Since today, 14:32* (also in the *Security* tile on the Dashboard and in the message). It is the time the alarm was reported.
    - **Handbrake**: the rear wheels are green while it is applied and red when it is not and the ignition is off.
- **Vehicle messages.** What the car itself says needs attention. They stand under the car.
    - A fault code such as *P0420* is shown as a card.
    - The card shows the status that a diagnostic tool gives: *Permanent* (there now and never gone), *Sporadic* (it comes and goes) or *Pending*.
    - It also shows since when the message is there, how often it came and at which odometer reading. The app writes this history itself.
    - A **service** or an **oil change** that is due within 30 days or 1000 km, or overdue, is listed here too.
    - A message that goes away stays for a while under *Stored messages* (the newest ten).
    - *No messages* is shown only when the car reports something at all. A car that says nothing is not declared healthy.
- **Scans of the car** (tab *Diagnosis*). A plug-in that can read the control units (a plug in the diagnostic socket) sends a whole scan; the app keeps the newest ones. **A diagnosis is what you begin:** the tab shows what you asked for and never passes an old scan off as the state of the car now.
    - At the very top stand the steps, open: *1 Switch the ignition on, 2 Start the diagnosis, 3 See the result* (and, when the plug-in can clear, *4 After the repair: clear and check again*). Under them a tile with the button **Start diagnosis**. With the ignition off the button waits and says why.
    - You press it - the same button, whether it says *Start diagnosis* or *Run diagnosis again* - and the tab shows a ring that turns until the car has answered (ten minutes at most - if nothing comes, it says so and offers the button again). A plug-in that reports its progress adds to it: first a **clock** in the ring, *Waiting for the car* - the command reaches the car with its next contact, and the clock counts down to it -, then *Diagnosis running* with what the plug-in does (*Reading fault codes · 3/11*) and, under the tile, the control units it has found so far, as they appear. When the plug-in says that the diagnosis will bring nothing (no contact, refused, interrupted, cancelled), the tab stops waiting at once and says why. The steps are gone while it runs, and they stay gone once the result is there: you know the way by now.
    - The result: a tile says *2 fault codes* or *Nothing found*, with a chip for what is *new* since the scan before, and the button *Run diagnosis again*. In the tile, as chips, the **values of that moment** (battery voltage, engine speed ...) when the plug-in sent them.
    - Then ONE card, *Control units*: every control unit that answered has a window of its own, the ones with fault codes first; the box with the exclamation mark in its head shows only those with faults. The band names the unit and its ID; where the plug-in read its part number or software, they stand right under the band. A tap on the band folds the whole unit. Every code is a window of its own - its code, its title and its state at a glance; a tap opens the values at the moment of the fault and, in words, what it means. A unit without a fault says so with a green check.
    - What a unit only **keeps in its memory** (not a fault right now) stands in its list below the active faults, quieter and marked *Only stored*, so the number of codes and what you see add up. It raises no alarm: no message, no dot on the tab.
    - The app explains the common codes itself, in English or German, without any network: a title on the window of the code and, when you open it, what it means, what to know (does it light the warning lamp, does it matter for the emissions test), possible causes (most likely first), symptoms and how hard a repair is. A code of the manufacturer shows its code and the area only and says that it has no description - nothing is guessed. Whatever the plug-in says in words is kept as *Detail*. The explanations are a hint, not a repair manual: a fault code describes a symptom, not a sure fault.
    - Every code has two icons in its top right corner. **Done**: you have dealt with it - it leaves the list and waits in the archive (*Done / Hidden*) of its unit. **Hide for good**: this code of this unit never counts again; it is listed in the archive, where **Show again** brings it back. Nothing is cleared in the car, and the Plugin API still returns every code.
    - The band **Done / Hidden** at the foot of a control unit (closed) is its archive, **one row for each fault** that is not there now - what happened to it last: you marked it done, it was cleared in the car, a later search no longer had it, or you hid it. It is no history: **when a search reads such a fault again, it comes back into the list of its unit by itself**, marked *Back again*, and leaves the archive (a hidden one stays hidden). Every row can be deleted; deleting a hidden row lets the code count again, deleting a done row keeps it dealt with until it is read again.
    - A code that is **new** since the scan before is announced once with a message, if you switched on *Messages from the car* in your notifications.
    - If the plug-in can clear a fault memory, every control unit with fault codes in the result has the row *2 fault codes in memory* with the button *Clear fault memory* - also one that holds nothing but *Only stored* entries, which is still no alarm. A warning window asks first: the unit, its codes and what happens (the codes and their freeze frames are erased, a fault that is still there comes back, the readiness tests of the emissions inspection start over, it cannot be undone) - and its *Yes, clear it* button works only after three seconds. It only works with the ignition on and leaves a line in the log of the plug-in. Clear only while the car is standing: the question says so, the app itself does not check it. Then the tab waits for the next scan to show what is left. Until the unit is read again it says *Cleared, not read again*, and the tile does too; what the next reading no longer finds is filed as *Resolved - cleared*.
- A list with nothing in it is a calm tile with a green ring.

**Nothing there?** The page only shows what your car reports. If nothing reports the doors, the windows, the lock or messages, that part is missing. This is no fault of the car. [Connect your car](connect.md) explains how the data arrives.

### Breakdown and accident

**Breakdown and accident** is for the moment something goes wrong. It is an **integration you add yourself**: it is offered under *Integrations → Add* (it needs Car Assistant 0.7.22 or newer, the page says so) and is not installed until you press *Allow*. Once installed it is one entry in *More* with four tabs - *Emergency card*, *Checklist*, *Contacts* and *Records* - and it is updated like every integration.

**The tab Emergency card**

- The **emergency card** holds everything somebody needs when the car stands still or has been in an accident: plate, chassis number, kind of energy, tyres, the people to call and the emergency numbers of your country.
- Nothing is typed twice. The car comes from the vehicle data, the people from *Contacts*, the policy number from the fixed costs.
- The tile on top says what is still missing. The plate, the chassis number, **a person to tell** and **the insurer with a phone number** are required; the breakdown service is advised. A card with holes in it is worse than none, so the downloads appear only when the required parts are in.
- **Get image** gives a picture for your lock screen or your photos. **Get PDF** gives one page for the glove box. Both are made on your server; nothing is sent anywhere.
- Every phone number on the page is a button that calls it.
- *Region and notes* (the button at the top, the settings of the integration) holds the region (it decides the emergency numbers and the checklists), an optional **medical note** (blood group, allergies, medication) and a free note. The medical note stands only on the card you hand out, and only if you write one.

**The tab Checklist**

- *What to do now*: after an accident, in a breakdown, at a fire and, for an electric car, with a high-voltage battery. One list at a time, big steps you can tick off. A tick is for the moment only; nothing is stored.
- The numbers of your region are at the end of every list, and one button opens the record of what happened.
- These are general guidance, not legal advice. Rules differ by country; in doubt follow the police and the rescue service.

**The tab Contacts**

- Whom to call: the breakdown service, the insurer, the workshop and a person to tell. The people come first on the card.

**The tab Records**

- One record per accident, breakdown, damage or theft: date and place, what happened in your words, the other party with plate and insurer, witnesses, the police reference and the claim number. The status goes from *Open* over *Reported* to *Settled*.

**Regions are data of the package.** There are four: *International*, *Europe*, *Germany* and *Poland* (Germany and Poland build on Europe, Europe on International; what a region names replaces what it builds on), in as many languages as the author wrote, English as the fallback. A new country comes with an update of the package. See [Regions for the emergency card](emergency.md) to add yours. The entries of *Contacts* and *Records* are, like those of every integration, part of the vehicle backup and can be read by a plugin of the same car ([Integrations](integrations.md)).

### Map

The **Map** is one big map. It shows your car and, if you allow it, your own position.

- **The car** is drawn at its last position. It moves while the page is open.
- **Your position** is drawn only after you press the button and allow it in the browser. It stays in your browser and is never sent to the server. (It needs https.)
- **Search:** while you type, your own place names, places of your trips and towns are suggested (no internet needed, what you type goes nowhere else). For anything else press search. A long press on the map drops a point.
- **Start route** sends a destination to your car (if the car's plugin offers navigation) or opens your navigation app.
- **Nothing is loaded by default.** The map shows OpenStreetMap through this app only after you allowed it (*Load maps and fuel prices from the internet*, asked once, or in the online services of the system settings).

More details: [Map](integrations.md#map).

### Costs

**Costs** shows where your money goes. It has two tabs: the overview and *Fixed costs*.

**The overview**

- At the top: the total of the span, the average per day, week or month, *All costs per 100 km* and the most expensive entry.
- *Where the money goes* is one bar and a list by kind (for example fuel or electricity, service, modifications, parts, fixed costs). Tap a kind to list its entries under it.
    - The money of a second energy (electricity in a plug-in hybrid) is a kind of its own, in its own colour. Each fill-up shows in the unit of its energy.
- Then a chart per period and a list of every priced entry. Tap a category to filter it.
- Below them: consumption, price per litre and kilometres.

**The span.** Choose it next to the tabs: *Days*, *Weeks* or *Months* - and how many.

- Days: from 1, 3 or 7 up to 90. Weeks: from 1 up to 52. Months: from 1 up to 60.
- When you switch between them, about the same span stays.
- The page opens on the shortest of 3, 6 and 12 months that holds all your entries.

### Fixed costs

**Fixed costs** is the money you pay again and again (vehicle tax, insurance, **leasing**, a **financing** rate, **rent** or a car subscription, a service plan or warranty, parking, a membership, apps and charging cards - or, once, a toll sticker) and the paper that proves it - one tab. At the top you *Photograph* or *Upload* a document; what you have not booked yet waits right under it; the fixed costs come after.

1. Add an entry - or let a document fill it in (a policy, an invoice or a receipt: the button *Upload document* at the top right opens a window where you *Scan* it or *Upload* the file, see [Invoices](#invoices); it is read on this server and fills the form for you to check - **nothing is booked by itself**): a **type**, the **amount per payment**, **how often** it is paid (yearly, half-yearly, quarterly, monthly or once), the **first due date** (the first payment, then every month, quarter, half year or year) and, if you like, an **end**.
2. Every payment is counted on the day it is due, never in advance. A day that the month does not have (the 31st) falls on the last day of the month.
3. When the amount changes (a new insurance rate), start a new entry and give the old one an end date.
4. **A car that is leased, financed or rented:** enter the monthly rate as a fixed cost of the type *Leasing*, *Financing* or *Rent / car subscription* (with the end of the contract as the **end**). A special payment, a final instalment or the rental of a single trip is an entry of the same type paid **once**.

**A leasing, a financing and a rent** have a block of their own, *Contract details* - what the end of the contract and a comparison need: the **provider** (leasing company, bank, rental company) and the **contract number**, the **kilometres per year that are included** and the **price per extra kilometre**, the **down payment** (special payment), the **final payment** or **residual value**, and the day the **contract ends**. The block shows only while the type is one of these three; every other type keeps none of it. All of them are optional. A special payment, a final instalment or the rental of a single trip can also be an entry of the same type paid **once**.

Each card shows the date, the name, the type and the amount; everything else is behind **Details**.

**An insurance** has more fields - what you need to compare it or to change the insurer: the **insurer** and the **policy number**, the **cover** (liability only, with partial cover, with fully comprehensive) and its **excess**, the **no-claims class**, the **mileage per year** the premium is based on, the **tariff**, **where the car stands at night**, the **use**, a **workshop tie** and **no-claims protection**, the day the **current term ends** and the **notice** (months before the end). The card says *Cancel by* - the last day to give notice. The fields show only while the type is *Insurance*; every other type keeps none of them. All of them are optional.

**Remind me of the end of the contract** (insurance, leasing, financing and rent; on for a new entry) keeps an appointment for that day - for an insurance with a notice period it is the last day to cancel. With the messages for appointments switched on ([Notifications](#notifications)) you are told two months and one month ahead. Switch it off and the appointment goes again.

### Invoices

**Invoices** is for the paper that makes the costs. It starts with the button *Upload document* at the top right of the tab *Fixed costs*. A paper that is not booked yet waits at the top of that tab. **Car Assistant only reads the paper - it does not keep it:** when you have saved the entry, the paper is gone. Whoever wants to keep it puts it into the *Documents* (the page *Files*) himself. Everything is read **on your own server**. Nothing is sent anywhere.

1. Press *Upload document* at the top right. A window explains it in a few words and offers two ways: *Scan* a paper with the camera, or *Upload* a PDF, a picture or a scan. German, English and Polish invoices work; a photo of a French one is read with French text recognition.
   While a file is sent and read, the window shows the same calm bar as for a receipt (the real percent of the upload, the seconds of the reading, *Cancel*, *Try again*), and opens the result when it is done. Several files go one after the other. A photo of a page is made smaller in the browser to at most 3000 pixels (the size the reading uses anyway); a PDF goes as it is.
2. Car Assistant reads the text (the text of a PDF, or text recognition for a photo). Then it takes you through **three steps** - the dots under the header show where you are:
   1. **Step 1 of 3 - What was read?** Everything it found, to look at - there is nothing to type here: the sender, the invoice number, the date, the total (a small check mark says that net + VAT = total), net and VAT, the odometer, and what only a policy, a contract or a fuel receipt has. A total that could only be guessed is noted. Then *Next*.
   2. **Step 2 of 3 - In which category should it be saved?** One of the one-time costs (service, parts, modification, fill-up) or one kind of fixed cost (tax, insurance, leasing, financing, rent ... *Other* is there too). The one the words on the paper point to is tagged *Suggested* and already chosen - you can choose another. A function you have switched off is not offered. Then *Next*.
   3. **Step 3 of 3** - the ordinary form of that category with all its fields - the empty ones too, as when you edit an entry - filled in from the paper (what was read is framed). A leasing has other fields than a vehicle tax: the form has what its category has, nothing else. Check and change what is wrong here, then press *Save*.
3. On every step **Cancel** stands at the left (it asks first, then throws the paper away) and **Next** - on the last step **Save** - at the right. **Nothing is saved before the last step**, and the arrow at the top left of the page goes back one step; what you chose stays.

- A total that was only guessed (the biggest figure of the page) is noted in step 1 and framed in yellow in the form of step 3.
- The paper is read and then it goes: when you save the entry it is deleted, with its file. The same file uploaded twice is noticed while it waits.
- An estimate, a delivery note or a reminder is recognised and marked.
- **An insurance policy** (or a letter that changes the contract) is read whole, up to 14 pages: the premium of ONE payment and how often it is paid, the term, the policy number, the cover and its excess, the no-claims class, the mileage per year, where the car stands, the use, the notice and the day to cancel by. Step 1 shows all of it, the policy's values in a band of their own; **step 3** is the fixed cost *Insurance* with all of that filled in, so you can compare it with the paper and change it. What is not sure is left empty. A leasing, a financing or a rent contract is read the same way.
- Photos and scans need text recognition on the server (the add-on has it). A file that cannot be read waits as well. You can still go through the steps and type the values - or cancel.

### Workshop

The **Workshop** keeps what is coming for your car and everything that was done to it. It has four tabs, and each has a plus button for a new entry. The entry opens on the first tab, *Maintenance*.

- **Maintenance** is the plan of your car: jobs that come back again and again, for example *change the wiper blades*.
    - For each job you set how often it is due: every so many kilometres, every so many months, or both. You also enter when it was last done (date and odometer).
    - The tab opens with the jobs that need you: a ring (overdue, due soon, in order) and a headline such as *1 overdue*. A tap on a job opens it.
    - Each job is a card: the interval, a progress bar and *last* / *due*. The cards stand in the order of the ring on top: what is overdue first, then what is due soon, then the rest - in each group the job that comes first. Jobs whose reminders are off stand last.
    - The pencil (bottom right of the card) opens the card for editing: *Done now - at odometer* with the *Done* button on top, and the form of the job below it.
    - *Done* takes today's date and the odometer in the window as the last time and always writes a line for it into the *Service book* as well - without cost and workshop; you can add them to the line later. If the service book already has an entry of today for this job (it names a keyword of the job or carries its title), that entry is the line and no second one is written.
    - A job gets the symbol that fits its title (a brake job gets the brake symbol). To choose one yourself, tap the symbol in front of the title: a grid with more than a hundred symbols opens. *Automatic* lets the title decide again.
    - The switch at the bottom of the form, *Activate reminders*, says whether you are reminded of this job.
    - There are no ready-made jobs, because every car is different.
    - Days and kilometres are one order: a job in kilometres counts at the pace of your car (the kilometres it drove in the past six months), so the job that comes first is on top - on this tab and on the *Workshop* tile of the dashboard.
- **Service book** is the history of what was done: date, odometer, the work, the workshop and what it cost.
- **Parts** keeps what you bought: name, part number, shop, quantity, cost - and whether it is installed. The cards look like till receipts: date and shop, item and price, details.
- **Modifications** keeps what you changed on the car: date, odometer, the work and the cost. The cards are grouped by year, with the sum of the year.

The notes of an entry are written out under its facts.

How to use the Workshop day by day, so that no service is missing from the record: [Workshop in daily use](#workshop-in-daily-use).

### Appointments

**Appointments** are the dates that are coming: the next inspection, a service, the insurance, the tax or anything else.

- On the dashboard the tile *Appointments* shows the next date and one line under it (*Detailed*: up to six dates): what is coming first, what was missed a short time ago next, what has been late for long last. A date is shown only here - the inspection too: never on *Security* and never as a job of the *Workshop*.
- A **calendar** stands on top. It shows one month as a grid of days (Monday first). Today is ringed.
    - On a phone the appointments are coloured dots. On a wide screen they show their names. The colour tells how urgent they are.
    - A tap on a day shows its appointments. *Add appointment* starts a new one on that day.
- Below it, one compact list shows the appointments. Each has an *Edit* button. The groups *Upcoming* and *Completed* (marked done) show only when there is such an appointment.
- An appointment has a **kind**, a **title** and a **month or a day**. The date is written the way you set it in the region settings.
- **Repeat:** under the date, *Repeat* makes an appointment come back - *Every … days / weeks / months / years*: choose the unit, then the number (*every 2 years* for an inspection, *every 2 months* for a check), optionally *Until* a day. It stays a reminder, not a calendar full of dates: only the NEXT date is an appointment of its own, so the tile, the reminders and the list work as before. The check button on the row (*Mark as done*), the switch *Done* in the form or an appointment that is saved as done keep it under *Completed* and make the next one with the same title, kind, notes and rule. In the list the rule stands under the title (*Every 2 weeks*).
    - **The rhythm stays.** A weekly appointment on Saturday is on Saturday again, even when you ticked it off on Monday. A series that is behind does not pile up: the next date is the first one after today. The switch *Count from the day it is done* counts from the day you ticked it off instead (*three months after the service*).
    - **Months and years** keep the day the series began on: an appointment on the 31st is on 28 February and on 31 March again. An appointment that names only a month stays at the end of its month and repeats monthly or yearly, not daily or weekly.
    - The calendar draws the dates that follow the open one lighter (a ring instead of a dot, a dashed edge) - only drawn, not made yet. A series counted from the day it is done has none, because its future depends on the day you tick it off.
    - **To stop:** *Until* ends the series after that day; *Repeat → Never* on the open appointment ends it at once. The dates that are done stay in the list.
- **Reminders:** the app can remind you before an appointment is due. Switch the message on under *Settings → User → Notifications*. The next date of a series is an appointment of its own and so a message of its own.
- **Your own calendar:** the small calendar button hands over a file for your calendar. See [Appointments in your calendar](#appointments-in-your-calendar).

### Soot filter

A diesel with a soot filter gets the tile **Soot filter** on the dashboard (it appears as soon as the car or its plugin reports a value). Tap it: the page shows what the car reports now (soot in grams, time and distance since the last regeneration, interrupted regenerations, oil ash), what each value means and your limits.

- **Limits are yours.** Car Assistant knows no limit of its own, because every engine has its own. Write the figures from your manual or from the workshop into the settings of the tile (the pencil in *Customise dashboard*): *Yellow from*, *Red from* and *Ash limit*. Without limits the tile shows only the figures.
- **The drawing.** With *Detailed* the tile draws the filter, seen from the side: soot fills it from the left (green, yellow or red by your limits; without limits it stays empty and the grams stand above), the ash of the oil lies at the right (with an ash limit). Under it stand the temperature at the inlet, the pressure difference (Δ) and the temperature at the outlet, then the oil ash and the fuel used since the last regeneration - whatever the car reports. From 550 °C the filter glows.
- **The next regeneration.** The tile and the page estimate about when it may start, from the last five distances between regenerations of this car. It often starts earlier, depending on your drives. A regeneration is seen when the kilometres since the last one go back to a small figure; until one was seen, the figure you set under *Regeneration about every* is used.
- **A mirror, never a diagnosis.** The page shows what the car says. If a warning light is on, go to a workshop.

### Tyres

**Tyres** keeps one set per season: summer, winter and all-season. Each season has its own tab.

A set has:

- a name
- its sizes (front and rear)
- where it is stored
- notes
- the recommended pressures: normal and fully loaded, for the front and the rear axle

What you can do:

- The pencil opens one form for all three seasons, with one *Save*.
- *The tyres were mounted* (on a set that is not mounted): it saves what you typed and marks the set as the one on the car. The date and the odometer are noted, and its card is framed. The set that is mounted carries a shield symbol.
- *Clear* removes a set, after asking - with its pressures and the mark *mounted*.
- When your car reports its tyre pressure, the last measured value is shown beside the recommended pressures.

### Manual

The **Manual** keeps the manual of your car in the app. You can read it page by page - also without a connection to the internet.

1. Press *Import manual* and choose the file. It can be:
    - a **PDF** (with a text layer, not a scan - otherwise the search finds nothing)
    - an **EPUB**
    - a text or **Markdown** file
    - a [package with page images](manual-package.md)
2. The app reads the file **on your own server**. Nothing is sent anywhere. It builds the list of chapters.
3. The page lists the chapters. A tap opens a page.

While you read:

- The search box finds a word in the whole manual and shows it in its sentence.
- *Continue reading* leads back to where you stopped.
- Pages show as an image or as text.

You can also:

- *Export* writes an EPUB of the manual.
- *Replace* imports another file.
- The trash button removes the whole manual, with its pages, chapters and reading position.

### Fuel

**Fuel** keeps your fill-ups, by month. At the top it has a search for fuel stations.

**The fuel station search**

- It knows what your car needs (diesel or petrol) and looks within 15 km.
- It loads from the internet, so it works only once you have allowed that: the card asks you once, later you change it under *Settings → System → Online services*.
- While a search runs, the card says so with a turning symbol. When it cannot work, the same place says why: not allowed, your key is missing or not accepted, or the provider is overloaded, too slow or not reachable.
- Each station is one line: name, distance and price. The cheapest one is marked green.
- Two buttons choose *around the car* or *my position*. Both are grey until you press one. Then the chosen one lights up green.
- Where the country of your Home Assistant has a price source that needs a key of your own (Germany: Tankerkönig) and you have not saved it yet, the card says so where the results would stand, the two buttons are not shown and the field for an address stands there grey. Get the free key (the link in the card) and enter it under the cog - then the search is open. Under the cog you can also choose *OpenStreetMap* as the source (no prices) and search at once.
- Where the car has not reported a position and your device cannot tell its own (a connection that is not secure, a frame that may not ask), the two buttons go away and a field for an **address** stands alone: type it and press Enter or the magnifier. The text goes to the search service of the map (OpenStreetMap's, or the one set under *System*) - only when you press it, and nothing else of you.
- *Start route* on a station opens your navigation app.
- The cog at the top holds the settings of the fuel prices: price sources per country, your own keys, start values.

**Refuelling abroad**

- The Polish price and the conversion of another currency need the permission to load from the internet: the fuel page and the map ask you once (**Load maps and fuel prices from the internet?**), later you change it under *Settings → System → Online services*.
- While the car is in Poland, the fuel widget shows the official highest price, and the station search shows it at every station in Poland without a price of its own, in zloty and roughly in your currency. It is the most a station may ask, not the price of one station. The app reads it from the notice of the Polish Minister of Energy; when no new notice has appeared for 5 days, nothing is shown.
- While the car stands in a country with another currency, a fill-up is typed in that currency: it is chosen by itself inside the price field, and any other can be picked. It is converted with the rate of that day (Polish National Bank), the list shows both, and you can correct the amount to what your bank charged. The country is told from the car's position with simplified borders; close to a border, check the currency.
- The settings of the fuel stations (the cog) list every country with its currency, its price source and links to the sources.

**Scan a receipt**

- At the top of the form of a fill-up - a new one, or any existing one (the pencil on its card) - *Scan* takes a photo of the fuel receipt (the phone opens its camera). *Load file* takes a photo from the library or a PDF.
- The file is read **on your own server** (text recognition with Tesseract, nothing goes online) and is thrown away at once. It only fills in the form: date, amount, price per unit, total, name of the station, the product (for example *Super E10*) and the odometer - when the station printed it and the entry has none yet. An odometer that is there already stays.
- The filled fields are marked. Check them and save.
- The app checks that *amount × price = total*. This finds a misread digit and calculates one missing value - and tells you when it did.
- Without text recognition on the server the button is not there.
- *Amount × price = total* also works while you type: with two of the three fields there, the empty third one fills itself and is framed red. What you typed stays; you can type over the worked-out number or delete it.
- More in [Quick entry](#quick-entry-the-odometer-and-fill-ups).

**An electric car**

- The same page searches charging stations (*Charging station search*): around the car or around you.
- It shows the plugs and their power. You can sort by distance or power, and filter by *at least 22 / 50 / 150 kW* and by plug (CCS, Type 2, CHAdeMO, NACS). A tap opens the navigation you chose.
- The search waits for its source, like the fuel search: until the free key of Open Charge Map is saved at the cog (it is then used first) or you choose OpenStreetMap there (no key), the card says so in a yellow note and its buttons cannot be pressed. Whether a point is free right now is not known. See [Charging point providers](charge-providers.md).
- The cog also holds *Electricity at home*: your price per kWh. With it, slow charging without a bill is counted as an estimate (marked ~).

**The wallbox card.** On the charging page of an electric car, a card shows the charge as it happens - as soon as something tells Car Assistant what a wallbox does (a plugin, or the [Home Assistant plugin](home-assistant.md#a-wallbox)).

- A **ring** with the battery and the target as a mark. Dots run around it while power flows.
- The **power in kW**, against what the wallbox may give with the limit that is set. Volts and amperes. The **curve of the power**.
- The figures of the charge: the energy, how long, the cost at your price at home, when it will be done, the share that did not reach the battery.
- A state for every moment: *No car, Plugged in, Waiting, Charging, Finished, Fault*.
- A charge at a wallbox that counts its energy is **booked with the exact kWh** (and the cost at the home price) when it ends. There is nothing to type.
- Nothing is drawn that is not known. The fold-out *Where the values come from* names what is behind it.
- **Buttons** for what a person wants to do at a wallbox: pause or resume, charge now, acknowledge a fault, change the current limit by one step and choose the mode. They are only there for administrators, and only for what the wallbox of this car can do ([how it works](home-assistant.md#controlling-the-wallbox)).

**A car with two energies** (bi-fuel, plug-in hybrid, range extender)

- The page has **one tab for each energy**. A tab has a symbol and a word: *Fuel* and *Charging* for a plug-in hybrid or a range extender (the page is then called *Fuel & charging*), the names of the two fuels for a bi-fuel car. A car with one energy has no tabs.
- Everything on the page belongs to the tab that is open:
    - the list of its entries
    - a card with its own figures: the count, the average consumption and the cost per 100 km of that energy, from its own fill-ups. They are exact when the car ran on that energy between two full tanks. The kilometres on the other energy count, too - so for a plug-in hybrid it is the share of that energy in 100 km of driving.
    - the form, with the words and the unit of that energy (litres or kilowatt hours; a server in US units shows gallons for litres only)
    - the search: fuel stations on a tab with petrol or diesel, charging points (with the plugs of the car) on the charging tab. No open source knows the stations of gas, so its tab has no search.
    - a refuel or a charge that the car noticed on its own, each on the tab of its energy
- A receipt that names the gas is recognised.
- A plug-in hybrid: the wallbox card, the charging sessions and their figures are on its charging tab.
- The CSV and PDF export of the fill-ups gets a *Fuel* column after the amount (the gas in its own unit).

### Odometer

The **odometer** is the number of kilometres your car has driven. Car Assistant uses it for consumption, due dates and trips - so it has to be right.

**Enter a reading**

1. Tap the odometer. It is a dark counter box, and it turns over to the entry. The entry shows the last reading as a hint.
2. Type the number. Or take a photo of the instrument cluster (the camera button) or pick one (the upload button).
3. Press the check mark to save. A tap anywhere else turns the box back. Nothing is saved before the check mark.

- The photo is read on your own server, like a receipt, and is never stored.
- The number it finds is only a suggestion. It is compared with the last reading. A warning appears when it is lower or far higher.
- When the reading is not sure, the likely numbers appear as buttons. Tap the right one, then save.
- The number counts in the units of your app. A photo that clearly shows the other unit (kilometres or miles) is converted, and the page says so.
- A car without any reading yet gets the same entry for the first one.
- The plate sits under the car - also under a range. It is the place to change the odometer.
- The vehicle data has the same entry, as a box on top of the card *Odometer readings*.

**A reading that does not fit**

- A number below the last reading, or far above it (more than 100,000 km), is not saved before you confirm it. The page says why and offers *Save anyway*.
- A wrong reading throws off consumption, due dates and trips - also the ones entered before it. So when something does not fit, the app says so.

**When the car reports the odometer by itself**

- If a plugin reports the odometer, there is nothing to type. The counter box is not shown. The odometer widget shows the figure instead (it is on by default for such a car).
- This lasts only as long as the plugin exists. Remove it (or clear the Home Assistant sensor of the car) and the odometer is yours again. The last reading stays, and the counter box is back.
- The entry in the vehicle data is there only while no plugin reports the odometer.

**The list of all readings**

- Open it with the link *All readings* on the back of the counter box.
- It lists every odometer value of the car: readings, fill-ups, service entries, modifications and trips - **month by month**.
- At the top: a small chart of the whole history. Under it, first, the readings that do not fit the others (for example 52,000, 520,000, 52,500 marks the 520,000).
- Then one line per month with what was driven in it. A tap opens its readings. The months load six at a time.
- A reading you typed can be deleted there - **and so can one a plugin reported**. It says *Plugin: <name>*, so a wrong value can always be put right. For the others the pencil opens the entry.

**The Odometer widget**

- It only **shows** the number. It has no entry of its own.
- It is off to begin with. Choose one of three looks in its settings:
    - *Text* - the plain figure (the standard)
    - *Drums*
    - *Counter box* - the same box without turning over. It follows the width of its place. The plate then stands in the widget and is not shown a second time under the car.
- In the looks *Text* and *Drums* the tile also shows the kilometres of the last six months as small bars (this month marked). Nothing else, so the tile stays calm.

### Cars with two energies

Some cars use two kinds of energy: petrol and gas (bi-fuel), a plug-in hybrid or a range extender. Car Assistant keeps each energy apart.

**Choose the energies**

1. When you add the car, choose the **first energy**. Nothing is preselected, and the car is only created when both questions are answered. (The energy is fixed afterwards: see the next section.)
2. Choose the **second energy** - or *None* if the car has only one. The second row only offers what fits the first, and it waits until the first is chosen. When you choose another first energy, the choice of the second is cleared and you choose it again.

These pairs are possible:

- petrol or diesel plus **gas** (LPG, CNG) - a bi-fuel car
- petrol or diesel plus **electricity** - a plug-in hybrid
- gas plus **petrol** - the petrol tank of a car that runs on gas
- an electric car plus **petrol** - a range extender

A *hybrid* is a petrol or diesel car. Choose that, and electricity as the second energy if the car has a plug. (A car that was entered as *Hybrid* earlier keeps that choice.)

The introduction and a new car ask the same two questions and only the basics (name, plate, odometer). Everything else - tank, battery, plugs, identification, papers, a photo - you add in the vehicle data. A plug-in hybrid asks for the battery and the AC plug there.

**Warning levels.** The second energy has **levels of its own** (*Second energy: yellow / red at or below*).

- Yellow at 20 %, unless you set another level.
- Red only where you set a level. The battery of a plug-in hybrid is empty on purpose.

**Good to know**

- A charge of a plug-in hybrid is an entry of the second energy (kWh, price per kWh). It is noticed from the battery level and the charging signal, like the charge of an electric car.
- The consumption of the first fuel is not touched by the fill-ups of the other energy.

### The energy of a car is fixed

When you add a car you choose its **energy** - petrol, diesel, gas, natural gas or electricity - and the **second energy** (or *None*). Nothing is preselected: the car is only created when you have chosen both.

**After that the energy cannot be changed.** The vehicle data still show it - as a folded card *Energy of the car* (like *Identification*; open it to see it): small, in two columns (*First energy*, *Second energy*) with one tile each, a little transparent and with a lock - and the tile no longer reacts. Press the **(?)** next to it to come back to this page.

**Why?** Almost everything the app calculates and offers follows from the energy:

- the units (litres, kilograms, kWh), the consumption and the costs per 100 km,
- the fuel page and its tabs (*Fuel* or *Charging*), the prices and the levels that warn you,
- the fields a page offers: a tank or a battery, plugs, the AdBlue level only for a diesel, charging only for a car with a plug.

If the energy could be changed afterwards, old entries would be counted in the wrong unit and many choices could no longer be offered cleanly. So it is decided once, at the start.

**A car from before.** A car that was added with an older version and still has the standard *Petrol* with no second energy may never have been chosen on purpose. For such a car the vehicle data ask for the energy now: the car shows a note, the choice is required, and after you save, it is fixed. Until then everything is shown as before and nothing is hidden. A car that already has another energy, or a second one, keeps it as it is - it counts as chosen.

**Chosen wrong?** Add the car again with the right energy. You can bring the fill-ups over with the CSV export and import of the *Fuel* page.

### Additive plan

The **Additive plan** is a plan for fuel additives that you make yourself. It tells you which refuel gets which additive - and afterwards it asks: *Was it added?* Nothing is sold or recommended. It is off until you switch it on.

**The page**

- The **ring** at the top shows the round. The stops run clockwise from the top. The next stop is big, the ones behind it are checked, a line follows what is done.
    - Beside the ring: what the next refuel needs (*Before the refuel*) - or, right after a refuel with an additive, the question (*After the refuel*).
- Below the ring are three windows. Each has its own *Edit* and its own *Save*. Saving one window leaves the others as they were.
    1. **Additives** - up to four, one line each: name and amount (ml or l).
    2. **Refuel stops** - the stops of the round, as tiles across the whole width. When there are more than fit, the row scrolls. Each tile is one refuel: a plain refuel, or one of your additives. After the last tile the plan starts again. The next stop is marked.
    3. **Reminder** - on or off, and the range under which the plan says what the next refuel needs: an additive to have ready, or nothing.
- The **(i)** at the top right opens *How it works* in a short window.

**Change the stops**

- A tap on another tile makes it the next refuel. The page asks first.
- *Edit* turns the tiles into rows. The **number** of a stop is its handle: drag it to move the stop. The arrow keys move it one place. The position that is next stays on its number.

**The question after a refuel**

- After a refuel at which an additive was planned, the app asks *Was it added?*
- *Yes* moves the plan on. *No* keeps it on that stop, and the question comes again at the next refuel.
- The history lists every refuel with the date, the odometer and *added / not added* (with the time of the answer).

**The widget and the message**

- The widget shows only while it has something to say: the question *Was it added?*, an additive to have ready (the range is under the limit), or - range low, nothing planned - *nothing to add*. Otherwise it waits out of sight. While you arrange the home page it is there as a dashed place, so you can move it.
- The **message** to your phone is switched on under *Settings → User → Notifications* (the switch *Refuel plan*). It has a range of its own, like the low tank: empty means the range of the plan, *0* means as soon as an additive is next.

**Good to know.** The plan counts the refuels of the first fuel only. A gas fill-up neither moves it on nor asks the question.

![The Additive plan: the question, the stops as tiles, the history](screenshots/en/additive-plan.png)

### Coding (control units)

**Coding** shows the control units of your car. There is one card per control unit, with its address, name, part numbers and its coding as bytes.

- **Factory and current coding.** The *factory* coding (*Werk*) is written once and never changes. The current one is compared with it byte by byte. A changed byte shows what it was.
- **Change a byte.** Open a unit: its first byte is chosen already. Tap another byte and it opens as eight bits (factory and new), with a note for each bit.
- **Group bits.** Bits that belong together can be grouped. Choose them under the table and press *Group the chosen bits*. The rows of the group join into one block with ONE note (its name) in the middle. A byte can hold several groups. A group can also be set as one number, or dissolved.
- **Save and reset.** Nothing is saved before you press *Save* on the unit. *Reset* takes back everything you changed there. *New = factory* puts the factory value into the current coding (it is saved only when you press *Save*).
- **Find a unit.** The search finds a unit by address or name. *Only changed* shows the units whose coding differs.
- The page works on every screen: the bytes form one even grid, and the editor fits a small phone.

### Logs

A **log** is the diary of a plugin: what it did and which calls it made.

- Every plugin has one - and so has every integration that runs code of its own (one with a `service`). An integration that is only pages and settings has none.
- The *Logs* button on its tile shows the log.
- For more detail, switch on *Write debug logs* (*Logs* on the plugin, card *Log settings*). It goes off by itself after 1, 3 or 7 days.
- When you remove the plugin, its log goes too.

## Workshop in daily use

The Workshop only helps you when it is **complete**. This chapter shows what goes where, what to do after each kind of job and a short routine that lets no service slip through. What each tab shows is described under [Workshop](#workshop).

### The idea in one minute

There are four tabs and one rule: **every fact lives in one place.**

- **Maintenance** answers *What is due?* It is your plan: the jobs that come back again and again. It looks ahead.
- **Service book** answers *What was done?* One line for every visit or job: date, odometer, work, workshop and cost. It looks back, and it is your proof.
- **Parts** answers *What did I buy, and is it installed?*
- **Modifications** answers *What did I change on the car?* A tow bar, a dash camera - things that are neither wear nor maintenance.

The tabs work together. A job in the plan counts as *done* when the **service book says so** (an entry names one of the job's keywords) or when you press *Done* on its card - and *Done* writes its line into the service book. So **the service book is the record; the plan is the view of it.**

![Maintenance: the plan of the car, the jobs in the order of the ring](screenshots/en/tasks.png)

### Set up the plan once

1. Take the **owner's manual or the service booklet** of your car and pick the jobs that come back: oil and filter, brake fluid, air filter, cabin filter, spark plugs, coolant, gearbox oil, the belt, the battery, wiper blades, tyres ... Only what applies to *your* car. ([Where do I find the intervals for my car?](#where-do-i-find-the-intervals-for-my-car) says where to look.)
2. Open *Maintenance*, press the plus button and fill in one job after the other:
    - **Title** - what you call it, for example *Brake fluid*.
    - **Interval** in kilometres, **Interval (months)**, or both. With both, the job is due when the **first** of the two is reached - like *every 15,000 km or 12 months, whichever comes first*. If the manual names only one, enter only one.
    - **Last done (date)** and **Last done** (the odometer of that day). The counter starts from them: without the date a job in months cannot count, without the odometer a job in kilometres cannot. A job with no last time at all is never due.
    - **Keywords in service book** - the words by which the app knows *the work for this job is in the service book*. The more exact, the better: *brake fluid* finds work on the brake fluid, whereas *brake* would find the brake pads, too. Separate several with commas. Capital letters do not matter. **A job without keywords never reads the service book** - it can only be set with *Done* or by editing it.
    - Leave **Activate reminders** on for what you want to hear about ([Notifications](#notifications)).
3. Put **the past** into the *Service book*: the visits you still know, each with its real date and odometer. The jobs find them by their keywords, so the plan starts from the truth and not from a guess.

### What to do in each case

**You did the job yourself** (wiper blades, a bulb, washer fluid, tyre pressure):

1. In the Workshop, open *Maintenance*, find the job and press *Edit*.
2. At the top of the window (*Done now - at odometer*) look at the odometer (it offers the current one of the car) and press *Done*.

The job starts again from today, and the *Service book* gets its line at the same moment. Add what the line lacks later with *Edit*: the cost, a note such as the make of the oil. *Done* always means **today**: for work you did some days ago, add a line with its real date to the service book instead (as in the next case).

**A workshop did the job** (service, inspection, repair):

1. **The same day**, while the invoice is still in your hand, open the *Service book* and press the plus button. (Do you use [Invoices](#invoices)? Upload the invoice there: it fills in this form for you to check and is only read, not kept.)
2. Fill in **Date**, **Odometer**, **Work done**, **Workshop**, **Cost** (the total of the invoice) and, in the **Notes**, the details: makes, part numbers, what the workshop found or advised.
3. Write the **work in words your jobs know**: *Oil & filter service, cabin filter, brake fluid*. Every job whose keyword stands in the title or in the notes counts as done on that date and at that odometer. A visit is **one entry**, however many jobs it held.
4. Look at *Maintenance*: the jobs of the visit have started again. If one has not, its keyword is not in the line - put the word into the notes of the line, or the keyword into the job.

![Service book: one line for every visit, with date, odometer, workshop and cost](screenshots/en/service.png)

**You bought parts:**

1. Open *Parts* and press the plus button: **Purchased**, **Part**, **Part number**, **Shop / supplier**, **Quantity**, **Cost**.
2. When the part sits in the car, switch **Installed** on and enter **Installed at** (the odometer). Years later you know which part has been in since when, and what to order again.
3. **Count every euro once.** The costs of the *Service book*, *Parts* and *Modifications* are all added up in [Costs](#costs). So: parts that you bought and fitted yourself get their price in *Parts*, and the job is booked with *Done* (its line has no cost). When a part is on the invoice of a workshop, the **whole total goes into the service book entry**; you may still list the part under *Parts* (for the part number) - but without a price.

![Parts: what was bought, with price, quantity and where it sits](screenshots/en/parts.png)

**You changed the car** (a tow bar, a dash camera, other wheels):

Open *Modifications* and press the plus button: **Date**, **Odometer**, **Work done**, **Cost** and, in the **Notes**, what it is, where you bought it and who fitted it. A modification is not maintenance, so it does not belong in the service book.

![Modifications: what was changed on the car, grouped by year](screenshots/en/mods.png)

**A fixed date is coming** (the legal inspection, a booked workshop visit): that is an [appointment](#appointments), not a maintenance job. Keep it there. The Workshop is for what comes back and for what was done.

### Rules that keep it complete

1. **Enter it the same day.** The odometer, the details and the invoice are still at hand. Tomorrow they are not.
2. **Always with the odometer.** A line without it cannot move a job in kilometres, and the history has a hole. The odometer of an entry also counts as a reading of the car, so type the number with care.
3. **No work without an entry** - the small things, too: tyre pressure, washer fluid, a bulb. They take twenty seconds, and they make the book a proof.
4. **One visit, one entry.** Do not split a visit into several lines and do not enter the same work twice: when the service book already has an entry of today for the same job, *Done* writes no second line.
5. **Write the work with the words of the keywords** (see above).
6. **Keep the invoice** - on paper, or as a file in the *Documents* - so that every line has its proof. (The scan of [Invoices](#invoices) only reads a paper; it does not keep it.)
7. **Correct, do not delete.** Edit a wrong line. If you delete a line that *Done* wrote, the job keeps the date *Done* gave it: correct the job itself (*Edit* on its card, *Last done*).

### Keep an eye on it

- **At every fill-up, or once a month:** a look at the *Workshop* tile of the dashboard or at the *Maintenance* tab. The ring shows what is overdue and what is due soon (within 30 days or 1000 km). Plan the workshop for what is *soon*.
- **Reminders on.** Under *Settings → User → Notifications* the app tells you *before* a job is due (1 day to 30 days, as you choose), on the day and a week late - see [When you are told](#when-you-are-told).
- **Once a year**, for example at the inspection: lay the invoices and the service booklet next to the *Service book*. Is every visit in? The overview under [Costs](#costs) shows what service, parts and modifications cost in a period; the sums should match what you paid.
- **Before you sell the car:** the *Service book* with its invoices is the proof of a complete history. A [backup of the car](#back-up-and-manage-a-car) keeps the book and its documents.

### Where do I find the intervals for my car?

The app has no ready-made jobs, because every car is different. Look here:

- **In the service booklet or the owner's manual** of your car. They are the authoritative source - for your engine and your model year. Many manufacturers also put the manual on their website for free (often you need the vehicle identification number); search for the make, the model and *owner's manual*.
- **On the display of the car.** Many newer cars work out the next service themselves (from the way you drive, the oil quality, the trips) and show it in the instrument cluster. Then the interval in your plan is a guideline: follow what the car says.
- **At your workshop.** Ask for the service plan of your model, your engine and your year - the workshop has the tables of the manufacturer.
- **On websites that list maintenance schedules by make and model.** Handy for a quick comparison, but they describe a typical car: engine, gearbox, market and model year change the numbers. Check them against the booklet. We know of no single free and complete list for all makes in all languages.

The intervals in the plan are **guideline values**: the car and your workshop have the last word.

## Navigation

**The bar and *More***

- The bar holds *Dashboard*, up to four pages you choose and *More*. Everything else is under *More*.
- *Integrations → Manage navigation* sets the order: the first four pages sit in the bar, the rest in *More*, in the same order.
- Move a page and the order is yours. *Reset* brings the standard back.
- **The standard order** is the same everywhere (in the introduction, in the integrations, in the bar and in *More*): **Trips, Security, Map, Fuel** (*Charging* for an electric car) in the bar. **Workshop, Tyres, Appointments, Costs, Documents** in *More*. A page has the same name everywhere. Integrations and Plugins are always last.
- A page you switch off disappears from the navigation.
- A red dot on a page in the bar means that something is open on that page: a job that is due, a date, an open door or window, a message of the car, an alarm that has gone off or a fault code that is there now in its newest diagnostic scan (not older than 30 days), or a refuel the app noticed that still waits for its receipt. The dot on *More* means the same for the pages inside *More*. Open *More*: the same dot stands on the row of the page that has something open.

**Pages with tabs**

- *Costs* (overview, fixed costs), *Workshop* (maintenance, service book, parts, modifications) and *Documents* (the manual first, then your [files](files.md)) are one entry with tabs each.
- Each is ONE link. Every page of it carries the name of the whole group as its title. A bar of tabs, a symbol each, leads to the others. On a phone only the open tab shows its name.
- Each is ONE integration with ONE switch: all of it or none of it. There is no switch for a part. The km counters and the analysis belong to the Trips and have no switch of their own.

**The dot and updates**

- The side bar shows the name and the slogan as one unit.
- The dot at its foot is green when everything is current. It is amber when Car Assistant or a package has an update. Hover for the reason. On wide screens the lines *System vX* and *Plugins n updates* appear above it.
- On a package tile (*Integrations* or *Plugins*) tap **Update available**. A window shows the installed and the new version and what is new. Then press *Update now* or *Cancel* ([details](sources.md#updating-a-package)).

**Inside a plugin or an integration**

- *Back* in the header leads to the list the package belongs to (*Plugins* or *Integrations*).
- On a tablet or computer that entry stays marked in the side bar on every page of the package.
- A page that has its own entry in *More* (such as *Coding*) keeps that entry marked. *Back* leads to *More*.

## Sign-in, passkeys and passcode
*Settings → User* starts with the card **Account & login**: how you open the app - and how nobody else does.

**Do I need an account?** Not while you only open Car Assistant inside Home Assistant (from its side bar): Home Assistant has signed you in already, and the card says *Home Assistant only*. You need one when the app should open **directly** - by the IP address of your Home Assistant and a port in your home network, or by an https address of your own from outside (see [Phone and outside access](web-app.md)). Until the first account exists, that direct access stays locked.

### Create the first account

1. *Settings → User → Account & login*: type a **username**, a **password** and the password once more, then press *Create account*.
2. The badge now says *Login active*, and the direct address asks for the name and the password. You cannot delete the account you are signed in with.

**The rules.** A username has 3 to 32 characters - letters, digits, dot, underscore or hyphen - and starts with a letter or a digit. A password has at least 10 characters and does not start or end with a space. As soon as the app can be reached **from outside** (an https address is saved under *Settings → System*), strict rules apply: at least 12 characters, at least three of the four kinds (small letters, capital letters, digits, symbols) and nothing simple - no common word, not your name, not just a few different characters. The page tells you what is wrong.

### Name and password

The pencils beside *Username* and *Password* open a small window. A new password asks for the old one; from outside a new name asks for the password, too. *Sign out other devices* ends every other sign-in of yours and keeps this one; *Sign out* ends this one.

**Forgot the password?** Open Car Assistant **inside Home Assistant**, go to *Settings → User → Account & login*, press the pencil beside *Password* and leave the old password empty: Home Assistant has signed you in already, so nobody asks for it there. A new password for somebody else is set under *Settings → System → User management → Manage* (with *Rights management* on only by an administrator); at the next sign-in from outside the person chooses their own. The login page says the same.

### Passkeys

A passkey signs you in **without typing a password**: the phone or the computer checks that it is you (fingerprint, face or the device code). It is optional, you can have several, and the password keeps working.

1. Open Car Assistant **directly** by your own https address - a passkey cannot be made inside the Home Assistant panel.
2. *Settings → User → Account & login → Passkeys*: press the plus (*Create*) and answer what the device asks.
3. From now on the login page offers *Sign in with passkey*.

For your safety a passkey can be added only within 10 minutes after signing in: if the app says so, sign out and in again. A password that an administrator sets for you also removes your passkeys.

Each device gets its own entry; the cross beside an entry removes it. The administrator can remove all passkeys of a person (see *Users and the administrator*).

### Passcode

A passcode is a short number of **6 to 12 digits**. It locks **this device** after some idle minutes (1, 5, 15 or 60; 15 until you choose) and opens it again - quicker than the password. A new device still needs the password to sign in.

1. *Account & login → Passcode → Create*: type the number twice, choose the minutes and type your current password (to be sure it is you).
2. *Lock now* locks at once. The lock page says *Hello ... - enter your passcode*; *Sign in with the password instead* is the way out when you forget it.
3. *Change* changes the number or the minutes, *Remove the passcode* switches it off.

The passcode belongs to you and to the device. It exists only when you are signed in directly, not inside the Home Assistant panel.

### Users and the administrator

**Your own account** stands on top, under *Account & login*. The user name is filled in from Home Assistant and with *Rights management* on *Rights* shows what you are - *Administrator* or *User*. You only type a password (twice). It belongs to Car Assistant, **not** to Home Assistant, and is needed only for the app's own address from outside. The switch *Sign in from outside* is beside it. Afterwards name and password are changed with the pencil. *User in Home Assistant* says which person the account belongs to; if it passes to another person, its password, passkeys and sign-ins are removed (also when it stood without a person in between). With *Rights management* on, another administrator changes this for your own account. The account of the owner of Home Assistant keeps its person.

**Everybody** is listed under *Settings → System → User management*, which with *Rights management* on only administrators see: in front the users of the app, your own account first (*You*); people of Home Assistant who are no user here yet are folded under *Not added as users*; the users of Home Assistant are in it also while *Rights management* is off. The app keeps that list up to date - about once a minute and when you open *Settings → User*: a new name shows beside the account, and somebody deleted or switched off in Home Assistant is marked.

1. *Create user* (for people without Home Assistant): a name and a first password, with *Rights management* on also their rights. You can create them once your own account has a password. *Sign in from outside* is off until you switch it on. Tell the person - at their first sign-in from outside they have to choose a password of their own.
2. *Manage* beside a person opens their page: the account, the user of Home Assistant that belongs to it, with *Rights management* on the administrator switch, the switch *Sign in from outside*, a new password (every sign-in of that person ends), remove the passkeys or delete the person, and below it their rights.

**Sign in from outside** is a switch. For somebody you add it is off until it is switched on; on your own account it is already on when you create it (change it before you save if you do not want that). With *Rights management* on, only an administrator switches it on. With the switch off, or without an own password, there is no way in from outside - not by password, passkey or passcode.

**The owner of Home Assistant** is, with *Rights management* on, always an administrator. Nobody else can delete that account, make it a user or set its password.

### Rights management

Without the switch *Rights management* there are **no administrators and no users**: whoever opens the panel inside Home Assistant and everybody signed in from outside may see and change **everything** - all cars, the settings of the app, plugins, backups and accounts, deleting included. Give a sign-in from outside only to people you trust with all of it; without a sign-in nobody gets in.

**Switching it on** (*Settings → System → User management*, at the bottom): Home Assistant tells the app who is who, so it has to be done **inside Home Assistant** (from outside only with a user that belongs to a person of Home Assistant). Whoever switches it on is an administrator.

- **The first time, every user added here is an administrator.** People of Home Assistant who are not added stay that way: they see no car until you add them and give one. Then make those who should be into users: on their page, switch *Administrator* off. Several people can be administrators; one always remains.
- A user keeps the cars they had until you change them under *Rights*.
- **Who comes later** (a new user in Home Assistant) is a user without any car, until an administrator gives one. Car Assistant never sees a password of Home Assistant.
- **Users you created before** keep their password, and nothing is guessed by a name. If you already have a user, open *Settings → User* and enter **its name and password**: it becomes yours. A user that was made automatically and never set up (no password, no car of its own) makes way. Only when there is just one administrator in Home Assistant and just one such user is it taken as yours without asking. While users with a password belong to nobody and yours is not clear, switching the rights on says so and changes nothing. Did a second user come about by mistake? *Take over another user* on your own card does the same. Forgot that password? An administrator sets a new one under *User management*.
- An account and a user of Home Assistant are linked once.
- **From outside**, a person signs in with the account of the app, if an administrator has switched that on.

**What can be given** to a user, on their page under *Rights*:

- *All cars, also new ones*: *No access*, *View* or *Edit*.
- *This car*: the same for one car, or *As above*.
- *Single areas* of a car - trips, fuel and charging, service and parts, tyres, appointments, costs, manual and files, security and diagnosis, map - can each be *Hidden*, *View* or *Edit*. The overview and the vehicle passport cannot be hidden: who sees the car sees them.
- Each plugin and integration of the car: *Hidden*, *View* (the usual) or *Edit* - what its page sends can reach the car.

*Edit* includes adding, changing and deleting the entries and trips of that area. What a person does not have is not shown: no menu entry, no tile, no value of the car, no message. A page they may only look at has nothing to enter or delete.

**Only administrators** add, archive or delete cars, change the settings of a car (design, photo, tiles of the start page, functions) and of the app, manage plugins, integrations and their buttons (commands to the car included), sources, backups and users.

**Locked out, or the rights went wrong?** In Home Assistant open the app, tab *Configuration*, switch on *Reset the user rights*, save and restart the app. Everybody is an administrator again and *Rights management* is off. From outside only the owner of Home Assistant can still sign in - switch it on again for the others. It happens once; switch the option off afterwards.

Pages that a plugin serves with a public route of its own (for devices without a login) are not covered: they are public on purpose.

### Blocked sign-ins

For direct access every wrong password is counted - per address and per name. After **3, 5, 8 or 10** wrong tries (5 until you choose) the address or the name is blocked for **5, 15, 30, 60 or 240** minutes (15 until you choose). You set both under *Settings → System → Sign-in protection*.

*Settings → System → Blocked sign-ins* (administrators only) lists what is blocked with the minutes left. *Release* lets one go, *Release all* every one - the quickest way out when you locked yourself out.

## Notifications
Notifications are **one system per person**, under *Settings → User → Notifications for you* – nothing about them is set under *Car* or *System*. You decide two things: **where** the app may send them (once per device) and **what** you want to hear (for every car on its own). Everything is optional: nothing is sent until a device is set up and a message is switched on.

![Settings → User: on the right the card Notifications for you - the device, the tabs per car, the time of day and the general messages](screenshots/en/settings-user.png)

A notification carries the **name of the car** as its title and one line for everything it tells. A tap opens the page it is about - *Maintenance*, *Appointments*, *Tyres*, *Trips*, *Fuel* or *Security* - or the overview of the car when it is about several things. What belongs to no car comes with the title *Car Assistant*.

### Step 1: switch them on for your device

- **With a port or an address of your own** (direct access, see [Phone and outside access](web-app.md)): the https address has to be saved under *Settings → System* first. Open Car Assistant by that address **on the device**, go to *Settings → User → Notifications* and press *Enable on this device*; the browser asks once whether it may show messages - say yes. On an iPhone or iPad add the app to the home screen first (Safari: *Share → Add to Home Screen*) and open it from there. *Send a test* shows that it works; the list names your devices, the cross removes one. The switch *Send at once (urgent)* is for a phone that shows messages late: a phone that rests may hold an ordinary message back and show it much later, an urgent one is shown as it comes. It is off unless you switch it on.
- **Only inside Home Assistant** (no port set): type the name of the *notify service* of your phone - with the Companion App it is `mobile_app_` and the name of the phone, for example `mobile_app_my_phone` - and press *Send a test*.

### Step 2: choose what you hear

Below, **every car has a tab** (the car you are working with is open first; with many cars the tabs scroll sideways). Under it you switch every kind of message of that car on or off with round switches (*Yes* / *No*). The last tab, *More cars*, is what a car you add later starts with; a car you add gets its tab by itself, a removed one loses it. *General* is a window of its own for messages that are not about one car (a new version of a plugin, for example). An identical message reaches a person only once, and identical messages replace each other on a device.

What each message tells you, and what you can set for it, is in the table [below](#what-each-message-tells-you). Under the switch of a message that has a setting - the low tank, the refuel plan - its field appears while the switch is on; *Before it is due* appears under the switches of the appointments and of the maintenance.

### What each message tells you

| Message | When you hear it | What you can set |
| --- | --- | --- |
| *Maintenance due* | for every job of the plan, in stages: before it is due, on the day, a week late ([When you are told](#when-you-are-told)); opens *Maintenance* | *Before it is due* |
| *Appointments (inspection, insurance ...)* | the same stages for every date of the calendar; opens *Appointments* | *Before it is due* |
| *Reminders of integrations (for example fuel additive)* | when a reminder of an integration is due, and again every three days while it stays due | - |
| *Refuel plan* | the question *Was it added?* after a refuel, and what the next refuel needs ([Refuel plan](#refuel-plan)) | the range |
| *Messages from the car* | every message the car reports, each again at most every three days while it stays; once for every fault code that is new since the scan before, with the name of its control unit; opens *Security* | - |
| *Doors or windows open* | *2 doors or windows are open*, again at most every three days while something stays open; opens *Security* | - |
| *Alarm has gone off* | *The car alarm has gone off*, once for each alarm, sent at once; on by default; opens *Security* | - |
| *Tank is getting low* / *Battery is getting low* | once, when the value falls to your threshold ([Low tank or battery](#low-tank-or-battery)) | the level or the range |
| *Tyre pressure too low (against the recommended value)* | *2 tyres are under the recommended pressure* and which ones - again when another set of tyres is too low, otherwise at most every three days; opens *Tyres* | - |
| *A trip has ended* | once for every trip the app recorded by itself (a trip you typed in is not told); opens the trip | - |
| *A refuel or a charging session was noticed - complete the entry* | once for every refuel or charge the app noticed, with the rise of the tank or battery; the tap opens its card, where you scan the receipt or add the figures | - |

### When you are told
**Appointments and maintenance** follow the calendar, so they are told **once a day at an hour you choose**: *Time of day* under the messages (6:00 to 22:00, in the time zone of the system; it starts with 8:00). Nothing that happens right now is held back: a trip that ends, a fill-up or a charge that was noticed and a low tank or battery come at once; everything else the app notices by itself (warnings of the car, open doors, tyre pressure) comes at the next full hour. Before the hour you chose, appointments and maintenance are not told. A warning that stays - a message of the car, an open door, a tyre that is too soft, a reminder of an integration - is **not repeated more often than every three days**.

Every appointment and every maintenance job is told **in stages, each stage once**:

1. **Before it is due** - the first message comes when it is as near as you chose: *1 day*, *3 days*, *1 week*, *2 weeks* or *30 days before* (it starts with 30 days). Every person chooses it for each car on their own, under the messages of that car (and for the cars added later under *More cars*). Maintenance in kilometres is counted in days at the pace of the car, as the Workshop tile does.
2. **On the day** - one message on the day it is due.
3. **A week late** - one more message when it is seven days late. Then nothing more: a date that stays open for months does not remind you every few days. It stays on Home and in the list *Everything due* until you mark it as done.

A thing that is seen for the first time already late is told once, not three times. A **repeating appointment** has these stages for every date of the series, with one exception: when its next date is never further away than the time you chose (a car wash every Saturday with *30 days before*), the early message is left out - it would only say what the last one said - and it is told on the day.

### Only what a car can tell
A car offers only the messages its data can deliver: no tyre message before a plugin or an entity reports tyre pressures, no open-door message without door data, and so on. More appear as soon as the data arrives; what is switched on stays visible.

### Low tank or battery
*Tank is getting low* (*Battery is getting low* for an electric car) is told **once**, as soon as the car reports a value at or below your threshold - not every few hours while it stays low.

1. Switch the message on. Under the switch choose *By level* (a percentage) or *By range* (kilometres) and type the number. Left empty it is the yellow level of the car (see [Vehicle data](#vehicle-data)).
2. The next message comes only after the value was back above the threshold by a margin - for example after refuelling or charging: **5 percentage points** above a level, or - for a range - **a fifth of the range you set, at least 10 km**.

Every person sets the threshold for each car on their own.

**A car with two energies** has **two messages**: *Tank is getting low* and *Battery is getting low* (worded by the energy). Each has its own level and its own state: the fall of the battery does not use up the message about the tank. The message about the second energy is off until you switch it on, and it opens the tab of that energy.

### Refuel plan
*Refuel plan* (it appears for a car whose integration has a plan you make yourself, like the additive plan) tells you two things: the question *Was it added?* right after a refuel at which something was planned - and again every few days until you have answered (when the app noticed the refuel itself and you are told about that too, both are one message) - and, **once for each refuel**, what the next refuel needs when the range falls under your value (*Have it ready for the next refuel*). Under the switch you set that range in km; left empty it is the range the plan itself shows under (the grey number), *0* tells you as soon as an additive is next. A plan that has nothing to add says nothing. Every person sets the range for each car on their own.

### General messages
The window *General* holds what is not about one car. At the moment it has one message: *A new version of an installed plugin or integration is available* (*Example plugin: new version 1.2.0 available*). It comes when the source offers the new version - at the next full hour, not at your hour of the day - and once more after three days as long as you have not updated.

### If nothing arrives
1. Press **Send a test**. It is grey as long as no device (or no notify service) is set up. If the test arrives, the way is fine and the reason is in your choices (points 4 to 6).
2. The card says **Needs a login: create a user first**: notifications belong to a person with an account. Create the first account under *Settings → User → Account & login* ([Create the first account](#create-the-first-account)) and open the app with it.
3. **With an address of your own**: *Enable on this device* is grey until the https address is saved under *Settings → System*. Open the app by that address on the device. *This browser cannot receive notifications*: use Safari, Chrome or Edge. *Notifications are blocked for this site in the browser settings*: allow them for the site in the settings of the browser and press *Enable on this device* again. On an iPhone or iPad the app has to be opened from its icon on the home screen. *Too many devices - remove one first*: remove an old device with the cross in the list.
4. **Inside Home Assistant**: the name has to be a notify service that exists - look under *Developer tools → Actions* for `notify.mobile_app_...` and type the name without `notify.`.
5. **The test arrives, the messages do not**: open the tab of the car and look - is the message switched on *for that car*? Does the car offer it at all ([Only what a car can tell](#only-what-a-car-can-tell))? A car that is archived is not told about.
6. **Appointments and maintenance** wait for your *Time of day*, and a date or a job that is further away than *Before it is due* says nothing yet. A stage that was told is never told again.

### Without a push through Home Assistant
With the MQTT sensors on, every car also has the sensor **Last notification** in Home Assistant (*Settings → System → Sensors in Home Assistant*, on by default). It shows what the app announces for the car - always, without anybody having set up notifications - so an automation there can pass it on, for example:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.my_car_last_notification
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: My car
      message: "{{ state_attr('sensor.my_car_last_notification', 'message') }}"
```

The entity name depends on the name of your car (look for *last notification* under Developer tools → States).

## A web app per car
*Settings → User → Web app for one car* lists a start link per car. Open the link of a car in Safari, tap *Share* and *Add to Home Screen*: the app opens straight on that car and shows only that car - no car switch, no list of the others. It needs your own https address (*Settings → System*).

## Zoom on the phone
The pages stay at 100 %: pinching with two fingers and tapping twice do not zoom, so nothing slips out of place by accident - in the browser and in a web app on the home screen alike. Whoever wants to zoom switches *Allow zooming* on under *Settings → User → Personal settings*. The page follows at once, and it works in web apps that are already on the home screen - nothing has to be set up again. With a port the choice is yours alone, otherwise it is one setting for everybody.

- The sign-in page can always be zoomed.
- The magnifier of the phone itself keeps working (iPhone: *Settings → Accessibility → Zoom*; Android: *Settings → Accessibility → Magnification*), and so does the Chrome setting on Android that forces zoom on every page (*Settings → Accessibility*).
- The maps keep their own zoom buttons.

## The System tab, card by card
*Settings → System* holds what is the same for **every car and every person**. Inside Home Assistant everybody who opens the app may change it, with direct access (a port or an address of your own) whoever is signed in - with *Rights management* on, only an administrator, in both ways. A card saves at once - there is no *Save* - unless it has a button of its own.

- **System** (the tiles on top), **Region**, **Updates**, **Sensors in Home Assistant**, **Navigation app**, **Online services** and **Reinstall the system** - below.
- **Design** - the colours of the whole app. A car may have its own (*Settings → Car*), and with a port every person may (*Settings → User → Personal settings*); *Like the system* follows this one.
- **MCP access** - [MCP access](mcp.md).
- **Reachable from outside Home Assistant** - the port and the https address of the app: [Phone and outside access](web-app.md).
- **Calendar to subscribe to** - [Appointments in your calendar](#a-calendar-that-updates-itself).
- **Sign-in protection** - [Blocked sign-ins](#blocked-sign-ins).
- **Diagnosis** - a report for finding errors: [Diagnosis](diagnosis.md).
- **Database cleanup** - [what goes and what stays](#database-cleanup).
- **Backup & restore** - a .zip with everything of this server: [Backups](backup.md#2-system-backup-everything).

### The tiles on top
The version, the size of the data, the number of cars and entries, and whether Home Assistant and MQTT are connected.

### Region
Everything that depends on where you live. It applies to the whole app.

- **Language** - English, German or Polish (more languages are files: [Translating](translating.md)). The page reloads.
- **Country** - decides the rule of the periodic inspection (when the first one is due, how often the next ones) and the region of the emergency card. *Auto* is the country of Home Assistant, and without it the country of the language. The wording of an appointment stays general (*inspection / MOT / TÜV*). Where a country has no rule, no date is estimated.
- **Date** - the order of day, month and year, or *Auto* (the usual order of the language). **Clock** - 24 or 12 hours, or *Auto*.
- **Time zone** - *Auto* is the time zone of Home Assistant; summer and winter time follow by themselves. The line under it shows the time as the app has it now.
- **Units** - *Metric* (km, L, °C), *US* (mi, gal, °F) or *UK* (mi, gal, °C), and the **currency**. Everything is **stored** in kilometres, litres and plain numbers and only *shown* in your units - so you can switch at any time without converting or losing anything.

### Updates
The daily look for updates is on from the start; the switch turns it off.

- **Check Car Assistant and sources for updates** looks once a day: one small public file with the newest version number of Car Assistant, and your sources, whether a plugin or an integration has a new version ([Sources and packages](sources.md)).
- **Install found updates automatically** (off from the start, shown while the look is on) installs updates of plugins and integrations after each look. A new version that asks for more - another program or packages, addresses, files or fields - waits for your *Update*. Car Assistant itself is never installed this way.
- **Find updates** does both at once.
- **Install updates** (shown only when a plugin or an integration has one) updates all of them, for every car, one after the other. It shows no changelogs. A newer Car Assistant comes last: only when every package is updated and set up does the app ask Home Assistant to install it, with a backup of the app first. The app restarts and the page comes back by itself. If a package fails, the app is not touched.

The boxes above the buttons name the newest version known, when it was looked and which packages have an update. The dot at the foot of the side bar turns amber when something is new (see [Navigation](#navigation)). A package that a source offers for the first time - a new integration, say - is named there too (*New: 1 package*) until you open the *Add* tab; what is on offer when you start is not news, and a package that needs a newer Car Assistant (`min_app`) is announced only once yours is new enough. The copy of the standard source that came with the app needs no connection; any other source is read once a day while the switch is on. Car Assistant itself can also be updated in Home Assistant, like every app.

### Sensors in Home Assistant
**Optional.** Every car becomes a device in Home Assistant with sensors (odometer, fuel level, next appointment, costs ...) for your dashboards and automations. It needs an MQTT broker - in Home Assistant the app *Mosquitto broker*.

1. Switch on *Create the sensors in Home Assistant*.
2. Leave *Use the MQTT of Home Assistant* on: the broker is found by itself and the line says *Using the broker of Home Assistant*. When it says that none was found, install the *Mosquitto broker* app in Home Assistant - or switch the choice off and enter your **own broker**: the address alone is enough (`192.168.1.5`, or `mqtt://192.168.1.5:1883`); port 8883 or `mqtts://` is encrypted; without a login leave user and password empty.
3. *What is sent* (fold-out) chooses the groups: values from the car, maintenance and appointments, consumption and fuel cost, more statistics, the location (map, place, street). Only what the app really knows is sent; a group you switch off leaves Home Assistant again, and its values are taken off the broker (the messages there are retained, so they are replaced by empty ones).
4. *Notifications as a sensor* adds the sensor *Last notification* to every car - see [Notifications](#without-a-push-through-home-assistant).

**What is switched on for a new car.** So that a car does not fill Home Assistant with a hundred entries, a car you add shows a short list: *Position*, *Last trip* (from → to), *Odometer*, *Fuel level*, *Range*, *Unlocked*, *Doors*, *Windows*, *Ignition* and *Alarm system*, and under *Diagnostic* *Attention*, *Warnings*, *Days until service*, *Days until inspection*, *12 V battery* and *12 V battery charge level*. A car with a plug also gets *Battery*, *Charging*, *Plugged in* and *Electric range*; *Last notification* follows its own switch. Only what the app really knows is there. Everything else, the own values of the plugins included, is there too but switched off: open the car under *Settings → Devices & services → MQTT*, open its disabled entities and switch on what you want. **Cars that were there before keep what they had**: nothing of theirs is switched off.

**Where the car is:** with *Location* switched off nothing that says where the car is goes out: not the car on the map, not *Place* and *Street*, not the start and end place of the last trip, not the place in *Trip finished* of the sensor *Last notification*, and no own value of a plugin that is named like a place or that contains the town or street the car is in. Speed stays with the values from the car. The VIN is never sent. *Diagnostic plug address* (`car.diag.address`, the address of the plug in your network) is sent like every other value of the car; it belongs to the values from the car, and everybody who can read your broker can read it.

**When values leave the broker:** switching off a group, *Last notification*, a car (archived or deleted) or the sensors as a whole empties the retained messages. That needs a connection at that moment: a car deleted, or the sensors switched off, while the broker cannot be reached leaves its old messages there; delete them on the broker.

The names of the sensors follow the language of the app (English, German, Polish, French). Entity IDs that Home Assistant has already given stay as they are.

**A car with two energies:** the sensors of the second energy are named by what it is (*Average consumption electricity*, *Fuel cost total electricity*; the gas of a bi-fuel car keeps *... gas*). With the statistics group switched on there are also *Last consumption gas*, *Cost per 100 km gas* and *Fuel cost total gas*. *Electric range* and *Electric consumption* come when the car reports them. The sensors *Last fill-up* and *Last fill-up amount* always mean the first fuel.

**Doors, windows, lights and own values:** besides *Doors*, *Windows* and *Lights* (open or on as soon as any of them is) every door, window and light is a sensor of its own once the car reports it. The plugins' own values become sensors too, named as on the *Car data* tile; they belong to the group of the values from the car and go away when their plugin is removed or stopped.

*Check and maintenance* (fold-out) has four helpers, each with its explanation beside the button:

- *Check Home Assistant* sends a test message and looks whether it arrived, and shows the entity IDs that Home Assistant gave the sensors.
- *Send again* sends all sensors once more.
- *Read again* reads the live values of the [Home Assistant plugin](home-assistant.md) again now.
- *Rebuild sensors* takes all sensors out of Home Assistant and puts them back. **Careful:** Home Assistant makes **new entity IDs**, so the history of the old ones and every automation that uses their IDs are lost. A car that you rename is rebuilt by itself.

### Navigation app
Where a destination goes when you press *Start route* - on the map, at a fuel station, at a charging point: *Automatic* (the plugin of the car, if it navigates; otherwise Google Maps) or one of the apps in the list. Everybody can choose their own under *Settings → User → Personal settings*; this card is the choice for everybody who has not.

### Online services
**Off until you switch them on** - nothing on this card is loaded from the internet by itself (the daily look for updates has its own switch, under *Updates*).

- **Load maps and fuel prices from the internet** loads the map tiles from OpenStreetMap, the exchange rate for an amount in another currency and, in Poland, the official highest fuel price. The map and the fuel page ask once as long as you have not answered.
- **Address for place names** (optional) is a Nominatim-compatible server (https) that also gives the street of the car; empty means the offline list of cities only.
- **Offer a Google search next to vehicle fields** puts a link to a web search into fields you rarely know by heart (a magnifier at the right of the field).

The settings of the fuel prices are on the Fuel page, behind the cog.

### Database cleanup

**Clean up now** removes what nobody can use any more - traces of removed plugins and signals, log lines past their time - and makes the database file smaller. The card then says how big it was before and after and what went. Cars, trips, fuel entries, documents and settings stay.

- **Clean up every week** (on from the start) does the same by itself, in the background.
- **Also remove old signals** appears only when there are free signals that did not come for 30 days and that no plugin names. They are removed only when you tick it.

### Reinstall the system
*Reinstall the system* deletes **all data of this app for good** and starts over like new. **Download a backup first** (*Backup & restore*, above it). Then type `RESET` and press *Delete everything*; the browser asks once more.

## Appointments in your calendar

### One appointment
The small calendar button on an appointment hands over a `.ics` file with everything the app knows about it: the car with its plate, the kind, the day (an appointment that names only a month is the last day of that month, and the text says so), whether it is done, and your notes - with two reminders, 14 days and a day before, at 9:00. Open it on the phone or the computer and Apple Calendar, Google Calendar, Outlook or any other calendar offers to add it (Google Calendar on the web: *Settings → Import*). The appointment keeps its identity in the file, so adding it again after a change updates the event instead of adding a second one. The button at the top of the page downloads all open appointments of the car.

A repeating appointment carries its rule (`RRULE`), so the calendar app shows the dates that follow as well - but only where the rule says the same as the app does: counted from the planned rhythm (not from the day it is done), a day (not only a month) and, for months and years, no day after the 28th (a shorter month lacks it). Otherwise the file holds the one open date and the next one comes with the next download or update. The calendar app repeats such an event by itself: ticking an appointment off in Car Assistant does not change an event you already added.

### A calendar that updates itself
*Optional, off by default.* The open appointments of all your cars as ONE calendar that Apple Calendar, Google Calendar or Outlook subscribe to and keep up to date by themselves.

1. Save the https address of the app under *Settings → System → Reachable from outside Home Assistant* first ([how](web-app.md)). A calendar app cannot sign in, so it can only come through that address - without it nothing outside your home network reaches the app, and the card says so.
2. *Settings → System → Calendar to subscribe to* (administrators): switch on *Offer a calendar to subscribe to*. The address appears with a copy button; *Address per car* gives a calendar of just one car.
3. Subscribe with that address. Apple Calendar: *Settings → Calendar → Accounts → Add Account → Other → Add Subscribed Calendar*. Google Calendar on the web: *Other calendars → + → From URL*. Google fetches the address from the internet and looks again only every few hours; Apple Calendar fetches it from the device.

**The address holds a secret: whoever has it reads the appointments of every car, with their notes.** Do not post it. *New address* ends the old one (every calendar that subscribed has to subscribe again) and switching it off ends it for good. The secret is kept sealed like every other secret and travels in a backup only with a passphrase.

### Only while the function is on
The button and the files exist only while *Appointments* is on for the car: a car that switched it off is not in any file or calendar, and with the function off in every car the card is gone and the addresses answer *not found*.

## Claude and MCP
With the **MCP access** of *Settings → System* you can let Claude read - and, if you allow it, correct - your records from anywhere: see [MCP access](mcp.md).

## Archive and delete
*Settings → Car → Back up & manage*. **Archive** hides the car from the car choice and the Dashboard; it stays greyed out at the bottom of the *Vehicles* page, where **Reactivate** brings it back. **Delete** removes the car and all its data for good.

**Deleting an entry** is complete, too: it takes with it everything that was made for it - the paper it was booked from, the charge the car measured for a charging entry (with its power curve), the positions a trip was made from and, for a fixed cost, all the appointments of its contract; a file deleted in *Files* takes its paper. Nothing stays behind unseen, and nothing comes back by itself.

## Optional services (off by default)
Apart from the daily look for updates (*Settings → System → Updates*, on by default), nothing leaves your server unless you switch it on under *Settings*:

- **Load maps and fuel prices from the internet** (*System → Online services*): shows the location map with OpenStreetMap tiles, fetched through the app, searches addresses and fuel stations and gets exchange rates and, in Poland, the official highest fuel price. It is off until you allow it.
- **Place names**: they come from an offline list of the world's cities and need no internet. An address for place names (a Nominatim-compatible server, https only) is optional: it is asked only while loading from the internet is allowed, names places more exactly and also gives the street of the car.
- **Fuel prices**: set on the fuel page with the cog at the top (price sources per country, your own keys, start values). For Germany you need **your own** free key from tankerkoenig.de - there is no built-in key.

## Refuels and charging are noticed
For a car that reports its tank level or its battery, the app notices a refuel or a charge by itself.

### A refuel
When the tank level jumps by 15 points or more, an unfinished fuel entry appears (date, mileage and the rise are filled in) and a card on the fuel page with a *Complete* button.

1. Press *Complete*: the entry opens.
2. *Scan* the receipt or *Load file*, then look at the filled fields (the rough amount from the tank size is only a hint in the amount field).
3. Save - that is all, and the reminder is gone.

The reminder also goes by itself after three trips or three days; the entry stays and can be completed from its card at any time. The mark that an entry was noticed is kept in the entry's own data, never in your notes. You can be told about it in *Settings → User*: the message opens the entry directly (a message about a trip opens that trip, one about a door or a car warning the status page), and a web push needs no saved address for that.

### Charging (cars with a battery)
When the car starts charging, the app opens a *charging session* (time, battery level, strongest power). When it stops, the app adds an unfinished entry (energy and price from the bill are missing; a rough energy estimate comes from the battery size) and lists the sessions on the page. Complete the entry from the bill and the session shows the real energy, the cost, the price per kWh and the **charging loss** (billed against what reached the battery). A summary of the last 90 days adds up sessions, energy, cost, average price and peak power, and compares fast with slow charging.

## Backup
*Settings → System → Backup & restore* downloads a backup of everything and restores it; *Settings → Car → Back up & manage* backs up one car (see [Backups](backup.md)).
