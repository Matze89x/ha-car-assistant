# User guide

🇬🇧 English · [🇩🇪 Deutsch](guide.de.md)

Car Assistant is a logbook and dashboard for your cars. Everything is explained on the page itself; this is the short tour.

## The three levels
Every setting lives on exactly one level, so you always know where to look. *Settings* has three tabs - the car first, then you, then the whole app:

- **Car** – only the car shown under the title (switch it with the sign next to its name): its photo, video, design and icon, backup, archive and delete.
- **User** – you: your login (name, password, passcode, passkeys - [how it works](#sign-in-passkeys-and-passcode)), your devices and all your notifications (one list for every car), and ONE window *Personal settings* with the start car, the design and the soft tap (only with a port), how many entries a list loads at a time (10, 25, 50 or 100) and the **navigation app** that the button *Start route* opens everywhere (Google Maps until you choose another); plus the start links for a [web app per car](#a-web-app-per-car).
- **System** – the whole app, for every car and every person ([card by card](#the-system-tab-card-by-card)): one **Region** card: language, date and time (order of the date, 12 / 24 hours), **time zone** (automatic = the one of Home Assistant; summer / winter time follows) and units and currency, design, map and fuel prices, sensors in Home Assistant, [MCP access](mcp.md), sources and updates (optionally a daily look for a new Car Assistant and for package updates - the dot at the foot of the side bar turns amber when something is new), logs, the address of the app, backup of everything.

## Every page looks the same
Each page starts with the same header: the page's symbol and name, the car's name below it, and at the right round icon buttons (add, edit, export ...; hold the pointer over one to read its name) - the last one, a light grey **(?)**, opens the place of this guide about the page in a new window. Directly under it, in **one fixed place**, sits the *notice tile*: the short introduction of the page with an ⓘ, and - when needed - the messages: *Saved* (green, fades away), warnings (yellow) and errors (red). Everything else follows in the same order on every page, with the same spacing. Behind many headings of the settings a small **(?)** opens the matching place of this manual in a new window, in the language of the app.

## First start
A short introduction of **five steps** shows you around: **1. Welcome** - language and design; **2. Overview** - the six places of the bar (Dashboard, Trips, Security, Map, Fuel, More) and three promises: everything belongs to one car, nothing goes online by itself, you switch off what you do not need; **3. Your car** - a name is enough, with the plate, the fuel and the odometer if you like (or a demo car for a first look); everything else - make, model, year, identification, technical data, energy and papers - you fill in completely any time under *More → Vehicle passport*; **4. What do you want to use?** - every function has a one-line explanation and is on to begin with: switch off what you do not need (the Workshop and the Documents are one row each); at the very bottom, under *Extras*, stand **Home Assistant** (a plugin that already brings entities of the integrations you run there into the car quite simply), **Coding** and the **Additive** (your own plan for fuel additives: which refuel gets which additive, and a question afterwards - was it added? - not offered to an electric car) - all off until you want them. These are plugins and integrations - extras that are downloaded separately: what you switch on is fetched fresh from the public source on the internet when you continue (without a connection the copy that came with the app is used, so the introduction never stops), and nothing is loaded before; **5. Who may open Car Assistant?** - only inside Home Assistant, or also from outside with a login. A **finish** then offers the first steps: enter the odometer reading, add a fill-up, note your last service, connect the car. You can change all of it later under *More → Integrations*; a function you switch off is only hidden, your entries stay.

## Dashboard
*Customise dashboard* lets you move, hide and resize the widgets (the pencil of a widget opens its settings: the look of the odometer, the columns of *Vehicle messages* and *Maintenance & appointments* - both widgets lead to the Security page, where the lists are shown in full), and *Edit video or photo* opens the picture window. Every change is saved at once: tap on the page beside the widgets (or press Escape) and the editing is finished - there is nothing to confirm.

## Quick entry: the odometer and fill-ups
The two things you enter most need **no plugin and no typing marathon**. Both work on a car that is connected to nothing.

**Update the odometer on the dashboard - five seconds.**

1. Open the dashboard of the car and tap the odometer: it turns over to a box. (A link to `…/v/<car>#odometer` opens it at once - the *Get started* list of a new car uses it.)
2. Type the number and press the arrow - **or** tap the camera button: take a photo of the instrument cluster (the *lower* part is enough, where the odometer and the trip counter sit) or pick a photo from your phone.
3. The server reads the photo, puts the number in the box and says *Read from the photo - please check the number before you save*. The number is compared with the last reading: a warning appears when it is lower or far higher. Nothing is saved until you press the arrow.

The same camera sits inside the *Odometer* field of the form that adds a car (and of step 3 of the introduction): the photo fills the field, which stays marked until you type over it. A new car has no last reading yet, so there is nothing to compare the number with - check it before you press *Add vehicle*.

The reading looks at the lower half of the photo first and trusts a number that stands right before *km* (or *mi*); a trip counter such as *24.5 km* (it has a decimal) and the numbers of the dials (0 ... 260) are not taken for the odometer. A photo of only the little display works as well. Tips: the display in the picture, no reflections, the unit visible. While a plugin reports the odometer the box is fixed - there is nothing to type.

![The odometer turned over: a photo of the cluster was read](screenshots/en/odometer-photo.png)

**Fill up - three taps.**

1. *Fuel* → the plus button (or *Get started → Add your first fill-up*; the link `…/e/fuel#fuel-add` opens the form).
2. *Scan* (the camera opens) or *Load file* (a photo from the library, or a PDF receipt from a fuel app or an e-mail) → the form fills in: **date, station, fuel, amount, price per unit, total** and - when the station printed it (*KM-Stand*, *Odometer*) - the **odometer**. The filled fields are marked.
3. Look at the marked fields and save. Amount × price = total is checked to the cent: a misread digit is found, a missing value is calculated and the form says so.

The reading is patient: when the first try does not add up, it tries again with another page layout, a sharper and bigger copy, black and white (faded thermal paper) and the photo turned back a little (a crooked receipt) - and keeps the best. The odometer of a receipt is only offered when it fits the last reading of the car. A photo longer than 2600 px is made smaller in your browser before it is sent (the server brings every photo to 2000 px anyway), so a big picture uploads fast and is read the same.

![A fuel receipt read: the form is filled in](screenshots/en/fuel-scan.png)

**Bring in the fill-ups of another app - Fuelio and others.**

1. *Fuel* → the arrows at the top right (*Export and import*) → *Import CSV*.
2. **File:** choose the CSV file of the other app (in Fuelio: the menu of the car → *Export* → *CSV*). The file is read on your server; nothing is saved yet.
3. **Columns:** the columns of the file are listed. For each point - *Date* and *Amount* are needed, *Odometer*, *Total price*, *Price per unit*, *Full tank*, *Station* and *Notes* are optional - you choose the column that holds it, with an example value beside the choice. Car Assistant has guessed from the names (a Fuelio file is set up completely); change what is wrong. Below you say what the file counts in (kilometres or miles, litres or gallons - a Fuelio file says it itself), in which order its dates are written (found by itself) and whether entries that are in the log already are skipped (on).
4. **Import:** the page says how many fill-ups are ready, how many are skipped and which rows could not be read, and shows the first rows as they will be saved. *Import* writes them; the last page says that it worked.

The same file can be imported twice: a row with the same day and the same amount (or the same odometer) as an entry that is in the log already is skipped. Several date formats, decimal commas and thousands separators, semicolons or tabs between the columns and old Windows files are understood; a file with several tables (Fuelio writes its vehicle, its fill-ups and its costs into one file) is read from its fill-up table. Everything is stored in the units of the app (kilometres, litres) and shown in the units of your settings.

Both photos are read **on your own server** (text recognition with Tesseract, nothing goes online) and are never stored. The add-on has the text recognition built in; on a manual install the buttons appear when Tesseract is installed.

**Should the values arrive by themselves?** Odometer, fuel level, position - a connection brings them without typing. [Connect your car](connect.md) explains the four ways step by step, also for beginners.

## Vehicle data
*More → Vehicle data* shows everything about the car; the pencil opens the form. The form is split into boxes (*Your vehicle, Identification, Technical, Energy, Papers*) and has one **Save** in the page header. Photo, video, design, icon and backup are not on this page: they sit on the **Car** tab of the settings.

### The boxes of the form
A new car asks only for the **basics**: the *name* (the one must), plate, energy and odometer. Everything else you add here, in boxes that fold open:

- **Your vehicle** - name, plate, year, make, model, the **fuel / energy** and, when the car has two, the *second energy* (see [Cars with two energies](#cars-with-two-energies)).
- **Identification** - variant, build date, **first registration** (from it the next inspection is estimated - the first after 3 years, then every 2 - until you enter an appointment), type / generation, HSN, TSN and the **VIN**. Type the VIN yourself: a plugin that connects later has to report exactly this VIN.
- **Technical** - engine, power, displacement, engine and gearbox code, drive, gearbox, seats, gross weight, oil specification and amount, body.
- **Energy** - tank size, battery capacity, the AC and the DC plug, the 12 V battery, the *Energy view* and the **warning levels**.
- **Papers & look** - colour, paint code, key numbers and notes.

**Warning levels.** The bar and the symbol of the fuel or battery level turn yellow, then red. Empty means the standard: **25 % yellow, 10 % red**. The two *range* values count only when you fill them in, and the worse of the two wins. The *Energy view* is *Automatic* (electric vehicles say charging, everything else fuel - only the words change) or your choice. A car with a second energy has levels for it, too: the battery of a plug-in hybrid is empty on purpose, so it turns yellow at 20 % and red only where you set a level.

### Scan the registration certificate
The **Scan** button in the header of the vehicle passport (*More → Vehicle data*, the pencil; a new car asks for the basics only) opens the window **Scan registration certificate**. It reads the *Zulassungsbescheinigung Teil I* (the “Fahrzeugschein”) of a German car and fills in what it says. *Scan* takes a photo (the phone opens its camera), *Load file* takes a photo from the library or a PDF. The file is read **on your own server** (text recognition with Tesseract, nothing goes online) and thrown away at once; the name and address of the holder are never read. When the reading is over, the window says what was filled in; *Close* brings you back to the form, at the first field that was filled. On a phone the *Scan* and the *Save* in the header are round icons; on a tablet and the web they carry their words. A photo longer than 3000 px is made smaller in your browser before it is sent (the small print stays legible); a PDF and a smaller photo go as they are.

![The vehicle form after a certificate was read: the scan card and the marked fields](screenshots/en/registration-scan.png)

- **What it fills in:** licence plate, make, model, type (field D.2), first registration, HSN, TSN, VIN, body, fuel (and a second energy: gas or electricity), power, displacement, seats, permitted gross weight and colour.
- **Only empty fields.** What is written already stays - the fuel of a new car counts as empty until you choose one. Where the certificate says something else, the card names those fields (*not changed*), and *Use the values of the certificate* takes them over when you want.
- **Marked fields.** What came from the certificate has the accent border, and the groups with filled fields open. A **yellow** mark says that only one of several readings found it - look at these twice. Nothing is saved before you press **Save**.
- **The next inspection** (field X on the left page) is offered as an appointment: with the switch on, an *Inspection* appointment for that month is added when you save - only when the car has no open inspection appointment yet. A month that was read only once is offered with the switch off.

Take all three pages in one picture, flat, in good light and without reflections (a picture that lies on its side or upside down is turned by the app). The reading is an estimate: the table has ruling lines the text is printed onto, the paper has a security print and a photo has uneven light - so each of the three pages is turned level, cleaned of lines and light, enlarged and read several times, and what the readings agree on counts. A field may stay empty or have a digit wrong, so always check the marked values. Without the text recognition on the server the card is not shown.

The certificate below is **made up** - every value is invented, as is the one in the picture above - and shows the kind of photo the reading is made for (`tools/practice_registration.py` writes such certificates, see [Maintaining](maintaining.md)):

![A made-up registration certificate, photographed](screenshots/en/registration-sample.jpg)

## Settings of a car
*Settings → Car* (the car shown under the title) has four cards.

### The icon of a car
The car's own icon for *More*, the browser tab and the home screen.

### Photo and video of a car
Up to **10 files per car**, photos and videos together; the oldest drops out when you add an eleventh. Two choices, saved at once:

- **For the Dashboard** - a photo or a video. A video plays once at each visit and then stands on its last frame. That frame is kept on the device, so the dashboard shows a picture even when the phone does not start the video (for example in low power mode); a tap plays it again. When the phone's video player refuses the video's address, the page loads the file itself and plays it from memory; when it still cannot play, a tap names the reason.
- **As the car's photo** - for the car choice and every list.

A video needs a photo first.

**Big pictures are scaled down** before they are stored - in the browser already while they are sent, so a cut-out of 4000 px does not take long to upload - to **1920 px on the longest side** (the app shows a car about 500 px wide at most, 1500 px on a phone with a very sharp screen). A PNG stays a PNG, lossless and with its transparency (a cut-out keeps its glow); a JPEG or WebP loses its position data (GPS, camera); a picture that is already small is kept exactly as it was.

### The design of a car
The car's own design with its own colour wheel; *Like the system* follows the design of System.

### Back up and manage a car
Back up this car, archive it or delete it - see [Backups](backup.md) and [Archive and delete](#archive-and-delete). Values of Home Assistant (odometer, fuel level, range, position, wallbox ...) are chosen in the [Home Assistant plugin](home-assistant.md), not here.

## Pages of a car
**Vehicle passport** (*More → first line of the car*). The head shows name, plate, *make model variant*, the facts you need all the time as chips (year, fuel, power, gearbox, odometer) and the VIN with a copy button. Below: the data in groups (only what you filled in shows), the notes, and the **Equipment** list. Equipment has twelve fixed areas (Comfort, Seats, Controls, Lights, Lines & packages, Interior, Wheels & tyres, Technology & safety, Exterior, Infotainment, Driver assistance, Glazing & roof); you can only move them up and down. Every feature gets a status - standard, special, retrofitted (blue tick) or not fitted (red cross) - and an optional code such as a PR number; the pencil edits one feature, also moving it to another area.

### Trips

**Trips** is a page of **tabs** - *Trips*, *Analysis*, *Km counters* and *Odometer readings* - one group at a time, nothing folded. It opens on the trips, by month, with the last 30 days as ONE slim bar on top (*30 days · 14 trips · 300 km · 10:30 h*); the **magnifier** at the top right of the header opens the search (a search that is on keeps its box and lights the magnifier). The **km counters** tab (the plus at the right of the header starts a new one, from today and today's odometer): a counter counts the kilometres from a start reading to today's odometer or an end reading you enter - for whatever has its own kilometres, such as the leasing or insurance year, the tax year, business use since a date or a holiday trip. Tap a trip for its card: distance, duration, average and top speed, consumption chips (an estimate from the car's average), the route on a **full-width 16:9 map** coloured by speed (blue slow, green and yellow between, red from 130 km/h; with the start and end marked) and the driving style (needs recorded positions; trips typed by hand show duration and average from the times). A trip a **plugin** recorded carries a plug and says so under *Source* (by hand, plugin, GPX or CSV import). *Export* writes PDF or CSV, *Import* reads a GPX file (one file is one trip) - and *Import CSV* brings in the trips of a logbook app, a spreadsheet or an export of this app in three steps like the import of fill-ups: *File*, *Columns* (Car Assistant guesses which column is the date, the times, the places, the odometer readings, the distance, the category and the purpose; a date and a distance - or the odometer at the start and at the end - are needed) and *Import* (what is ready, what is skipped because it is in the trip log already, which rows could not be read; nothing is written before you press *Import*). The same file twice adds nothing. The **Analysis** tab (the periods are the small tabs at its top) shows the number and length of the trips, their share by kind, a bar chart of the trip lengths, a heat map of weekday and time of day, and the driving style over all recorded drives (hard brakes per 100 km, average speed while moving, standing, top speed).

### Map

**Map** (*More → Map*, switched on under *Integrations*) is one full-area map with the car and - if you allow it in the browser - your own position, a search for places and addresses, and *Start route*, which sends a destination to the plugin of the car (if it offers navigation) or opens your navigation app. See [Integrations](integrations.md#map).

### Costs

The **cost page** (*More → Costs*) shows where the money goes. The overview has the total of a period - days, weeks or months, and how many of them - with the average per day, week or month, *All costs per 100 km* and the most expensive entry. *Where the money goes* is one bar and a list by kind (fuel or electricity, service, modifications, parts, fixed costs); a tap on a kind lists its entries under it. A chart per period and a list of every priced entry follow - tap a category to filter it; below them come consumption, price per litre and kilometres. Next to the overview are the tabs *Fixed costs* and *Invoices*. The span is chosen next to the tabs: *Days*, *Weeks* or *Months* and how many (from 1, 3 or 7 days up to 90, from 1 week up to 52, from 1 month up to 60). Switching between them keeps about the same span, and the page opens on the shortest of 3, 6 and 12 months that holds all your entries.

### Fixed costs

**Fixed costs** (the second tab of the cost page, next to the overview) is everything you pay again and again: vehicle tax, insurance, parking, a membership - or once, a toll sticker.

1. Add an entry: a **type**, the **amount per payment**, **how often** it is paid (yearly, half-yearly, quarterly, monthly, once), the **first due date** and, if you like, an **end**.
2. The cost page counts every payment on the day it is due - never in advance. A day of the month that the month does not have (the 31st) falls on its last day.
3. When the amount changes (a new insurance rate), start a new entry and give the old one an end date.

### Invoices

**Invoices** (the third tab of the cost page) are for the paper that makes the costs. Everything is read **on this server - nothing is sent anywhere**.

1. *Photograph* an invoice, or *Upload* a PDF, a picture or a scan (German and English invoices).
2. Car Assistant reads the text (the text of a PDF, or text recognition for a photo) and finds the date, the total, the sender, the invoice number, the odometer and what it is: service, parts, modification, fixed cost or a fuel receipt. Where the invoice shows net, VAT and total, the figures are checked against each other (a tick); a total that was only guessed says so.
3. *Check and book* opens the ordinary form of that kind of entry, filled in: you look, change what is wrong and save - **nothing is booked by itself**.

The invoice is kept as a document (the category *Invoice*, also in the [files](files.md) of the car) and the entry points back at it; the same file uploaded twice is noticed. An estimate, a delivery note or a reminder is recognised and marked. Photos and scans need text recognition on the server (the add-on has it); an unreadable file is kept and can still be booked by typing the values.

### Workshop

**Workshop** (*More → Workshop*) is one entry with four tabs. Every cost shows on the cost page.

- **Service** is the history of what was done to the car: date, odometer, the work, the workshop and what it cost.
- **Extra work** lists jobs that come back. A job has an interval in kilometres, in months or both and the date and odometer of the last time. A card per job (its icon follows the job) shows the interval, a progress bar and *last* / *next*, and the page shows what is overdue or due soon. *Done today* takes today's date and the odometer as the last time; *Edit* (bottom right of the card) opens *Done now - at odometer* with *Reset* on top and the form below. There are no ready-made jobs, because every car is different.
- **Parts** keeps what you bought - name, part number, shop, quantity, cost - and whether it is installed. The cards look like till receipts: date and shop, item and price, details.
- **Modifications** keeps what you changed on the car (date, odometer, the work, cost), as cards grouped by year with the sum of the year; the plus button opens the form like on every other page.

### Appointments

**Appointments** (*More → Appointments*) are the dates that are coming: the next inspection, a service, the insurance, the tax or anything else.

- A **calendar** stands on top: a month as a grid of days (Monday first), today ringed, the appointments as coloured dots on a phone and with their names on a wide screen, coloured by how urgent they are. A tap on a day shows its appointments, and *Add appointment* starts a new one on that day.
- Below it one compact column lists them, each with an *Edit* button. The groups *Upcoming* and *Completed* (marked done) show only when there is such an appointment.
- An appointment has a kind, a title and a month or a day, written as set under *Settings → System → Region*.
- The app reminds you before one is due (switch the messages on under *Settings → User → Notifications*), and the small calendar button hands over a file for your calendar - see [Appointments in your calendar](#appointments-in-your-calendar).

### Tyres

**Tyres** (*More → Tyres*) keeps one set per season - summer, winter, all-season - on three tabs. A set has a name, its sizes (front and rear), where it is stored and notes; the recommended pressures (normal and fully loaded, front and rear axle) belong to the season. The pencil opens one form for all three seasons with one *Save*. A set that is not mounted has the button *The tyres were mounted*: it saves what you typed and marks the set as the one on the car - the date and the odometer are noted and its card is framed. *Clear* removes a set after asking, with its pressures and the mark *mounted*. The set that is mounted carries a shield symbol, and what the car last measured is shown beside the recommended pressures.

### Manual

**Manual** (*More → Documents*, the tab *Manual*) keeps the manual of your car in the app, so that you can read it page by page - also without a connection to the internet.

1. Press *Import manual* and choose the file: a **PDF** (with a text layer, not a scan - otherwise the search finds nothing), an **EPUB**, a text or **Markdown** file, or a [package with page images](manual-package.md).
2. The app reads the file **on your own server** - nothing is sent anywhere - and builds the list of chapters.
3. The page lists the chapters; a tap opens the page. The search box finds a word in the whole manual and shows it in its sentence, and *Continue reading* leads back to where you stopped. Pages show as an image or as text.

*Export* writes an EPUB of it, *Replace* imports another file, and the trash button removes the whole manual with its pages, chapters and reading position.

### Fuel

**Fuel** holds the **fuel station search** on top and the fill-ups below, by month. The search is deliberately simple: it knows what your car needs (diesel or petrol), looks within 15 km and lists each station in one line - name, distance and price, the cheapest one marked in green; two buttons choose *around the car* or *my position* (both stand in grey until you press one, then the chosen one is lit in green); every station has the button *Start route*, which opens your navigation app. The settings of the fuel prices (price sources per country, your own keys, start values) are behind the cog at the top.

**For an electric car the same page searches charging stations** (*Charging station search*): around the car or around you, with the plugs and their power, sorted by distance or power and filtered by *at least 22 / 50 / 150 kW* and by plug (CCS, Type 2, CHAdeMO, NACS); a tap opens the navigation you chose. The source is OpenStreetMap (no key) or Open Charge Map (a key of your own, set with the cog); whether a point is free right now is not known - see [Charging point providers](charge-providers.md). The cog also holds *Electricity at home*: your price per kWh, with which slow charging without a bill is counted as an estimate (marked ~).

**The wallbox card.** On the Charging page of an electric car a card shows the charge as it happens - as soon as something tells Car Assistant what a wallbox does (a plugin, or the [Home Assistant plugin](home-assistant.md#a-wallbox)): a **ring** with the battery and the target as a mark, dots that run around it while power flows, the **power in kW** against what the wallbox may give with the limit that is set, volts and amperes, the **curve of the power** and the figures of the charge - the energy, how long, the cost at your price at home, when it will be done, the share that did not reach the battery. There is a state for every moment (*No car, Plugged in, Waiting, Charging, Finished, Fault*) and a tile on Home. A charge at a wallbox that counts its energy is **booked with the exact kWh** (and the cost at the home price) when it ends - nothing to type. Nothing is drawn that is not known, and the fold-out *Where the values come from* names the entities of Home Assistant behind it. When the Home Assistant plugin has entities for it, the card also has **buttons** for what a person wants to do at a wallbox: pause or resume, charge now, acknowledge a fault, change the current limit by one step and choose the mode - only for administrators and only what the entities bound for this car can do ([how it works](home-assistant.md#controlling-the-wallbox)).

**Scan a receipt.** At the top of the form of a fill-up - a new one, or any existing one (tap its card) - *Scan* takes a photo of the fuel receipt (the phone opens its camera) and *Load file* takes a photo from the library or a PDF. The file is read **on your own server** (text recognition with Tesseract, nothing goes online) and is thrown away at once; it only fills in the form: date, amount, price per unit, total, station name, the product (for example *Super E10*) and - when the station printed it and the entry has none yet - the odometer (an odometer that is already there, for example the car's own reading, stays). The fields it filled are marked; check them and save. The app checks that *amount x price = total*, finds a misread digit that way and calculates one missing value (and tells you when it did). Without the text recognition on the server the button is simply not there. More in *Quick entry* above.

### Odometer

**Odometer: a counter box you can turn over.** The odometer on the dashboard is a dark counter box with its label above it: the digits roll down through it like a mechanical counter. Tap anywhere on it and it turns over to the entry, which shows the last reading as a hint: type the number, or take a photo of the cluster (camera button) or pick one (upload button). The photo is read on your own server, like a receipt, and never stored. The number it finds is only a suggestion: it is compared with the last reading and a warning appears when it is lower or far higher. Nothing is saved until you press the check mark; a tap anywhere else turns the box back. While a plugin reports the odometer there is nothing to type: the counter box is not shown on the dashboard, the odometer widget (switched on by default for such a car) shows the figure instead. This lasts only as long as the plugin exists: remove it (or clear the Home Assistant sensor of the car) and the odometer is yours again - the last reading stays and the counter box is back on the dashboard. On a car without any reading yet the dashboard offers the same entry for the first one. The plate sits under the car - also under a range - and is the place to change the odometer on the dashboard. In the vehicle passport the card *Odometer readings* has the same entry as a box on top (type the number or use the camera button); like the plate it is there only while no plugin reports the odometer. The *Odometer* widget (off by default, switch it on under *Customise dashboard*) only **shows** the figure - it has no entry of its own - in three looks to choose from in its settings: *Text* (the plain figure, the standard), *Drums* and *Counter box* (the same box without turning over, following the width of its slot; the plate then stands in the widget and is not shown a second time under the car). In the *Text* and *Drums* looks the tile also shows the kilometres of the last six months as small bars (this month marked) - nothing else, so the tile stays calm.

**An odometer that runs backwards.** A number below the last reading, or far above it (more than 100,000 km), is not saved before you confirm it - the page says why and offers *Save anyway*. The tab *Odometer readings* on the Trips page (the *All readings* link on the back of the counter box leads there; for a car whose trips are switched off the same list opens on a page of its own) lists every odometer value of the car - readings, fill-ups, service entries, modifications and trips - **month by month**: a small chart of the whole history on top, the readings that do not fit the others listed first (for example 52,000, 520,000, 52,500 marks the 520,000), then one line per month - what was driven in it - that opens its readings; the months load six at a time. A reading typed by hand can be deleted there, and **so can one a plugin reported**: it says *Plugin: <name>*, so a wrong value can always be put right; for the others the pencil opens the entry. While a plugin reports the odometer there is no box to type in - the list stays. When something does not fit, the dashboard says so, because a wrong reading throws off consumption, due dates and trips - also the ones entered before it.

### Cars with two energies

**Cars with two energies (bi-fuel, plug-in hybrid, range extender).** In the vehicle data choose the first energy, then - if the car has one - a *second energy*; the second row offers only what the first one allows (choosing another first puts it back to *None*): petrol or diesel plus gas (LPG, CNG) or plus electricity (a plug-in hybrid), gas plus petrol (the petrol tank of a car that runs on gas), an electric car plus petrol (a range extender). A *hybrid* is a petrol or diesel car - choose that, and electricity as the second energy if it has a plug (a car that was entered as *Hybrid* before keeps that choice). The guide at the first start and a new car ask the same two questions and the basics only (name, plate, odometer); everything else - tank, battery, plugs, identification, papers, a photo - is filled in at the vehicle passport (a plug-in hybrid asks for the battery and the AC plug there). **The fuel page has a tab for each energy** (a symbol and a word: *Fuel* and *Charging* for a plug-in hybrid or a range extender - the page is then called *Fuel & charging* -, the names of the two fuels for a bi-fuel car); a car with one energy has no tabs. What stands on the page belongs to the tab that is open: the list of its entries, a card with its own figures (the count, the average consumption and the cost per 100 km of that energy, from its own fill-ups - exact when the car ran on that energy between two full tanks; the kilometres on the other energy count, too, so for a plug-in hybrid it is the share of that energy in 100 km of driving), the form with the words and the unit of that energy (litres or kilowatt hours; a server in US units shows gallons for litres only), the search (fuel stations on a tab with petrol or diesel, charging points with the plugs of the car on the charging tab - no open source knows the stations of gas, so its tab has no search), and a refuel or a charge the car noticed on its own, each on the tab of its energy. A receipt that names the gas is recognised. **Plug-in hybrid:** a charge is an entry of the second energy (kWh, price per kWh), noticed from the battery level and the charging signal like the charge of an electric car - so the wallbox card, the sessions and the figures of the charging are on its tab; the start page shows the battery under the tank. The consumption of the first fuel is not touched by the fill-ups of the other energy. The CSV and PDF export of the fill-ups get a *Fuel* column after the amount (the gas in its own unit). Home Assistant gets *Average consumption gas* and, with the statistics group switched on, *Last consumption gas*, *Cost per 100 km gas* and *Fuel cost total gas*; the sensors *Last fill-up* and *Last fill-up amount* always mean the first fuel. A plan or a count *after N refuels* of an integration (the additive, for example) counts the refuels of the first fuel only - a gas fill-up neither moves it on nor asks the question.

**The second energy on Home, in the messages, in the money and in Home Assistant.** Home shows the first energy as the big figure with its range and the second one as a bar under it: the battery of a plug-in hybrid (with *the range on the battery alone* when the car reports it), the petrol tank of a range extender, whose BATTERY is the big figure - each is read from its own value (`fuel_level_pct` is always the fuel tank, `battery_pct` the battery; see the [Plugin API](api.md)). The second energy has **warning levels of its own** in the vehicle data (*Second energy: yellow / red at or below*): yellow at 20 % unless you set one, red only where you set a level - the battery of a plug-in hybrid is empty on purpose. In *Settings → User → Notifications* a car with two energies has **two messages**, *Tank is getting low* and *Battery is getting low* (worded by the energy), each with its own level and its own state: the fall of the battery does not use up the message about the tank. The message about the second energy is off until you switch it on and opens the tab of that energy. The **cost page** shows the money of the second energy as a category of its own (*Electricity*, in its own colour; each fill-up in the unit of its energy) and the **trip** has both consumptions of the car's trip computer - litres and kWh per 100 km. Home Assistant names the sensors of the second energy by what it is (*Average consumption electricity*, *Fuel cost total electricity*; the gas of a bi-fuel car keeps *... gas*) and gets *Electric range* and *Electric consumption* when the car reports them.

### Additive plan

**Additive plan** is the page of the integration *Additive* (*More → Additive*) - in the editor of the stops the **number** of a stop is its handle: drag it to move the stop (the arrow keys move it one place; the position that is next stays on its number): a plan for fuel additives that you make yourself. The **(i)** at the top right opens *How it works* in a short window. On top a **ring** shows the round - the stops clockwise from the top, the next one big, the ones behind it checked, a line along what is done - with what the next refuel needs beside it (*Before the refuel*) or, right after a refuel with an additive, the question (*After the refuel*). Below it the page has three windows, each with its own *Edit* and its own *Save*: first the *Additives* (up to four, one line each: name, amount in ml or l), then the *Refuel stops* - the stops of the round stand as tiles across the whole width (more than fit: the row scrolls and shows the next stop), each tile is one refuel (a plain refuel, or one of your additives); after the last tile the plan starts again, the next stop is marked, *Edit* turns the tiles into rows - and the *Reminder* (on / off, and the range under which a widget on the home page says what the next refuel needs: an additive to have ready, or nothing). Saving one window leaves the others as they were. A tap on another tile makes it the next refuel - the page asks first. After a refuel at which an additive was planned the app asks *Was it added?* - on top of the Fuel page, on the page and in the widget: *Yes* moves the plan on, *No* keeps it on that stop and it asks again at the next refuel. The history lists every refuel with the date, the odometer and *added / not added* (with the time of the answer). Nothing is sold or recommended; the integration is off until you switch it on under *Integrations*.

The **widget on the home page** stands first until you move it (*Edit* on the home page, like every widget) and shows only while it has something to say: the question *Was it added?*, an additive to have ready (the range is under the limit), or - range low, nothing planned - *nothing to add*. Otherwise it waits out of sight; while you arrange the home page it is there as a dashed place, so you can move it. The **message** to your phone is switched on under *Settings → User → Notifications* (the switch *Refuel plan*, with a range of its own like the low tank - empty means the range of the plan, *0* means as soon as an additive is next).

![The Additive plan: the question, the stops as tiles, the history](screenshots/en/additive-plan.png)

### Coding (control units)

**Coding (control units)** is the page of the integration *Coding* (*More → Coding*): one card per control unit of the car with its address, name, part numbers and its coding as bytes. The *factory* coding (*Werk*) is written once and never changes; the current one is compared byte by byte, and a changed byte shows what it was. Open a unit and its first byte is chosen already; tap another byte and it opens as eight bits (factory and new) with a note for each bit. Bits that belong together are grouped: choose them under the table and press *Group the chosen bits* - the rows of the group join into one block with ONE note (its name) in the middle, and a byte can hold several groups. A group can also be set as one number or dissolved. Nothing is saved before you press *Save* on the unit; *Reset* takes back everything you changed there. *New = factory* puts the factory value into the current coding (it is saved only when you press *Save*), the search finds a unit by address or name, and *Only changed* shows the units whose coding differs. The page works on every screen: the bytes form one even grid and the editor fits a small phone.

### Logs

**Logs** belong to each plugin and to every integration that runs code of its own (a `service`); an integration that is only pages and settings has none. The *Logs* button on a tile shows the log (its lines, the calls it made). The switch for more detail is on the tab *General* of its settings and goes off by itself after 1, 3 or 7 days; removing the plugin removes its log.

### Widgets and buttons

**Home widgets.** *Attention*, *Vehicle data* and *Position* are always one full row; all others can be small or a full row.

**Widgets.** Every widget has the same look: icon and title on the left, a small note (the car's last signal) or the arrow on the right, then the figure and at most one line; status chips sit on the right, the text on the left. *Car data live* shows one slim line per value; *Position* shows the place, whether the car stands or drives here, the map and three navigation links.

**Buttons.** Secondary actions are light, outlined buttons and a row of buttons stays on one line; only the one main action of a page is a filled button.

## Navigation
The side bar shows the name and slogan as one unit (same width, size follows the bar). The dot at its foot is green when everything is current and amber when Car Assistant or a package has an update (hover for the reason; on wide screens the lines *System vX* / *Plugins n updates* appear above it). On a package tile (*Integrations* or *Plugins*) tap **Update available**: a window shows the installed and the new version and what is new, then *Update now* or *Cancel* ([details](sources.md#updating-a-package)).

Inside a plugin or integration - its settings, log, set-up guide or its own page - *Back* in the header leads to the list the package belongs to (*Plugins* or *Integrations*), and on a tablet or computer that entry stays marked in the side bar on every page of the package. A page that has its own entry in *More* (such as *Coding*) keeps that entry marked and leads back to *More*.

**Extra work - the symbol of a job:** a job gets the symbol that fits its title (a brake job the brake symbol, a battery the battery); the chip in front of the title in the form opens a grid of more than a hundred symbols about the car, its parts, fluids, electrics and tools - pick one, or *Automatic* to let the title decide again. The switch at the bottom of the form reads *Activate reminders* (yes / no).

**A status tile on top of a page:** *Extra work* opens with the due jobs - a ring (overdue, due soon, in order), the headline (*1 overdue*), the overdue and due ones listed (a tap leads to the job) and the odometer only as a small line; *Security* opens with the car from above - open doors and windows red and swung out, the rest quiet - the headline (*Window front left open*) and the lock as a small state. Under it stand two lists, each entry a card like on the other pages: **Vehicle messages** - what the car itself reports (a fault code such as *P0420* stands in the card), with the status a diagnostic tool gives: *Permanent* (there now and never gone), *Sporadic* (it comes and goes), *Pending* - since when it is there, how often it came and at which odometer reading. The app writes this history itself; a message that went stays for a while under **Stored messages** (the newest ten), and a plugin that knows more may say it itself (*Plugin API*, `warnings`). **Maintenance & appointments** lists the due jobs and appointments, each with WHEN it is due (*58 days ago*, *in 17 days*) and the way to it. A list without an entry is a calm tile with a green ring - two calm lists stand side by side.

**Files** is the folder of the car - every kind of file in folders of your own, uploaded from a computer or a phone (also straight from the camera), opened in the app, moved, downloaded or zipped: see [Files](files.md). The old page *Documents* moved into it: its files are in the folder *Documents*.

**Pages that belong together are one entry with tabs:** *Costs* (overview, fixed costs, invoices), *Workshop* (service, extra work, parts, modifications) and *Documents* (the manual first, then your [files](files.md)). Each is ONE link - the item in the bar when one of its pages sits there, else one line in *More* - and every page of it carries the name of the whole group as its title; a bar of tabs with a symbol each leads to the others (on a phone only the open tab shows its name). The Workshop and the Documents are ONE integration each: under *Integrations* and in the introduction each is ONE row with ONE switch - all of it or none of it, there is no switch for a part of it; the km counters and the analysis belong to the Trips and have no switch of their own. The **notes** of an entry (service, modifications, ...) are written out under its facts.

*More → Integrations → Manage navigation*: the first four pages sit in the bar, the rest in *More*, in the same order. **The standard order** is the same everywhere - the introduction, Integrations, the bar and More: **Trips, Security, Map, Fuel** (*Charging* for an electric car) in the bar; **Workshop, Tyres, Appointments, Costs, Documents** in *More*. A page has the same name in every one of them. Move a page and the order is yours; *Reset* brings the standard back. (The update that brought this order re-sorted every car once; after that nothing is re-sorted.) Integrations and Plugins are always last. Switching a fixed integration off removes its page from the navigation; the lists stay in sync.

## Sign-in, passkeys and passcode
*Settings → User* starts with the card **Account & login**: how you open the app - and how nobody else does.

**Do I need an account?** Not while you only open Car Assistant inside Home Assistant (from its side bar): Home Assistant has signed you in already, and the card says *Home Assistant only*. You need one when the app should open **directly** - by the IP address of your Home Assistant and a port in your home network, or by an https address of your own from outside (see [Phone and outside access](web-app.md)). Until the first account exists, that direct access stays locked.

### Create the first account

1. *Settings → User → Account & login*: type a **username**, a **password** and the password once more, then press *Create account*.
2. This first account is the **administrator**; it cannot be deleted. The badge now says *Login active*, and the direct address asks for the name and the password.

**The rules.** A username has 3 to 32 characters - letters, digits, dot, underscore or hyphen - and starts with a letter or a digit. A password has at least 10 characters and does not start or end with a space. As soon as the app can be reached **from outside** (an https address is saved under *Settings → System*), strict rules apply: at least 12 characters, at least three of the four kinds (small letters, capital letters, digits, symbols) and nothing simple - no common word, not your name, not just a few different characters. The page tells you what is wrong.

### Name and password

The pencils beside *Username* and *Password* open a small window. A new password asks for the old one; from outside a new name asks for the password, too. *Sign out other devices* ends every other sign-in of yours and keeps this one; *Sign out* ends this one.

**Forgot the password?** Open Car Assistant **inside Home Assistant**, go to *Settings → User → Account & login*, press the pencil beside *Password* and leave the old password empty: Home Assistant has signed you in already, so nobody asks for it there. The login page says the same.

### Passkeys

A passkey signs you in **without typing a password**: the phone or the computer checks that it is you (fingerprint, face or the device code). It is optional, you can have several, and the password keeps working.

1. Open Car Assistant **directly** by your own https address - a passkey cannot be made inside the Home Assistant panel.
2. *Settings → User → Account & login → Passkeys*: press the plus (*Create*) and answer what the device asks.
3. From now on the login page offers *Sign in with passkey*.

Each device gets its own entry; the cross beside an entry removes it. The administrator can remove all passkeys of a person (see *Users and the administrator*).

### Passcode

A passcode is a short number of **6 to 12 digits**. It locks **this device** after some idle minutes (1, 5, 15 or 60; 15 until you choose) and opens it again - quicker than the password. A new device still needs the password to sign in.

1. *Account & login → Passcode → Create*: type the number twice, choose the minutes and type your current password (to be sure it is you).
2. *Lock now* locks at once. The lock page says *Hello ... - enter your passcode*; *Sign in with the password instead* is the way out when you forget it.
3. *Change* changes the number or the minutes, *Remove the passcode* switches it off.

The passcode belongs to you and to the device. It exists only when you are signed in directly, not inside the Home Assistant panel.

### Users and the administrator

*Account & login → Users* lists everybody who may sign in, with their passkeys and the day of the last sign-in.

1. *Add user*: a name and a first password. Tell the person - they can change both under *Settings → User*.
2. *Manage* beside a person: set a **new password** (every sign-in of that person ends), **remove the passkeys** or **delete** the person. The administrator cannot be deleted.

A user works with the cars; only the administrator changes what is for the whole app from outside: the *System* settings, sources, plugins and their tokens, the backups of a car and the users.

### Blocked sign-ins

For direct access every wrong password is counted - per address and per name. After **3, 5, 8 or 10** wrong tries (5 until you choose) the address or the name is blocked for **5, 15, 30, 60 or 240** minutes (15 until you choose). You set both under *Settings → System → Sign-in protection*.

*Settings → User → Blocked sign-ins* lists what is blocked with the minutes left. *Release* lets one go, *Release all* every one - the quickest way out when you locked yourself out.

## Notifications
Notifications are **one system per person**, under *Settings → User* – nothing about them is set under *Car* or *System*. Two steps: first tell the app **where to send** (once per device), then choose **what you want to hear** (per car).

### Step 1: switch them on for your device

- **With a port or an address of your own** (direct access, see [Phone and outside access](web-app.md)): the https address has to be saved under *Settings → System* first. Open Car Assistant by that address **on the device**, go to *Settings → User → Notifications* and press *Enable on this device*; the browser asks once whether it may show messages - say yes. On an iPhone or iPad add the app to the home screen first (Safari: *Share → Add to Home Screen*) and open it from there. *Send a test* shows that it works; the list names your devices, the cross removes one.
- **Only inside Home Assistant** (no port set): type the name of the *notify service* of your phone - with the Companion App it is `mobile_app_` and the name of the phone, for example `mobile_app_my_phone` - and press *Send a test*.

### Step 2: choose what you hear

Below, **every car has a tab** (the car you are working with is open first; with many cars the tabs scroll sideways). Under it you switch every kind of message of that car on or off with round switches (*Yes* / *No*). The last tab, *More cars*, is what a car you add later starts with; a car you add gets its tab by itself, a removed one loses it. *General* is a window of its own for messages that are not about one car (a new version of a plugin, for example). An identical message reaches a person only once, and identical messages replace each other on a device.

The messages are: *Maintenance due*, *Appointments*, *Reminders of integrations*, *Refuel plan*, *Messages from the car*, *Doors or windows open*, *Tank is getting low* (*Battery is getting low* for an electric car), *Tyre pressure too low*, *A trip has ended* and *A refuel or a charging session was noticed*.

### Only what a car can tell
A car offers only the messages its data can deliver: no tyre message before a plugin or an entity reports tyre pressures, no open-door message without door data, and so on. More appear as soon as the data arrives; what is switched on stays visible.

### Low tank or battery
*Tank is getting low* (*Battery is getting low* for an electric car) is told **once**, as soon as the car reports a value at or below your threshold - not every few hours while it stays low.

1. Switch the message on. Under the switch choose *By level* (a percentage) or *By range* (kilometres) and type the number. Left empty it is the yellow level of the car (see [Vehicle data](#vehicle-data)).
2. The next message comes only after the value was back above the threshold by a margin - for example after refuelling or charging: **5 percentage points** above a level, or - for a range - **a fifth of the range you set, at least 10 km**.

Every person sets the threshold for each car on their own.

### Refuel plan
*Refuel plan* (it appears for a car whose integration has a plan you make yourself, like the additive plan) tells you two things: the question *Was it added?* right after a refuel at which something was planned - and again every few days until you have answered - and, **once for each refuel**, what the next refuel needs when the range falls under your value (*Have it ready for the next refuel*). Under the switch you set that range in km; left empty it is the range the plan itself shows under (the grey number), *0* tells you as soon as an additive is next. A plan that has nothing to add says nothing. Every person sets the range for each car on their own.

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

## The System tab, card by card
*Settings → System* holds what is the same for **every car and every person**. Inside Home Assistant everybody who opens the app may change it; with direct access (a port or an address of your own) only the administrator. A card saves at once - there is no *Save* - unless it has a button of its own.

- **System** (the tiles on top), **Region**, **Updates**, **Sensors in Home Assistant**, **Navigation app**, **Online services** and **Reinstall the system** - below.
- **Design** - the colours of the whole app. A car may have its own (*Settings → Car*), and with a port every person may (*Settings → User → Personal settings*); *Like the system* follows this one.
- **MCP access** - [MCP access](mcp.md).
- **Reachable from outside Home Assistant** - the port and the https address of the app: [Phone and outside access](web-app.md).
- **Calendar to subscribe to** - [Appointments in your calendar](#a-calendar-that-updates-itself).
- **Sign-in protection** - [Blocked sign-ins](#blocked-sign-ins).
- **Diagnosis** - a report for finding errors: [Diagnosis](diagnosis.md).
- **Backup & restore** - a .zip with everything of this server: [Backups](backup.md#2-system-backup-everything).

### The tiles on top
The version, the size of the data, the number of cars and entries, and whether Home Assistant and MQTT are connected.

### Region
Everything that depends on where you live. It applies to the whole app.

- **Language** - English or German (more languages are files: [Translating](translating.md)). The page reloads.
- **Date** - the order of day, month and year, or *Auto* (the usual order of the language). **Clock** - 24 or 12 hours, or *Auto*.
- **Time zone** - *Auto* is the time zone of Home Assistant; summer and winter time follow by themselves. The line under it shows the time as the app has it now.
- **Units** - *Metric* (km, L, °C), *US* (mi, gal, °F) or *UK* (mi, gal, °C), and the **currency**. Everything is **stored** in kilometres, litres and plain numbers and only *shown* in your units - so you can switch at any time without converting or losing anything.

### Updates
Nothing is fetched by itself unless you switch it on here.

- **Check the sources once a day** looks in your sources whether a plugin or an integration has a new version ([Sources and packages](sources.md)).
- **Look for a new Car Assistant once a day** reads one small public file with the newest version number.
- **Check now** does both at once.

The line under the switches names the newest version known, when it was looked and which packages have an update. The dot at the foot of the side bar turns amber when something is new (see [Navigation](#navigation)). Car Assistant itself is updated in Home Assistant, like every app.

### Sensors in Home Assistant
**Optional.** Every car becomes a device in Home Assistant with sensors (odometer, fuel level, next appointment, costs ...) for your dashboards and automations. It needs an MQTT broker - in Home Assistant the app *Mosquitto broker*.

1. Switch on *Create the sensors in Home Assistant*.
2. Leave *Use the MQTT of Home Assistant* on: the broker is found by itself and the line says *Using the broker of Home Assistant*. When it says that none was found, install the *Mosquitto broker* app in Home Assistant - or switch the choice off and enter your **own broker**: the address alone is enough (`192.168.1.5`, or `mqtt://192.168.1.5:1883`); port 8883 or `mqtts://` is encrypted; without a login leave user and password empty.
3. *What is sent* (fold-out) chooses the groups: values from the car, maintenance and appointments, consumption and fuel cost, more statistics, the position on the map of Home Assistant. Only what the app really knows is sent; a group you switch off leaves Home Assistant again.
4. *Notifications as a sensor* adds the sensor *Last notification* to every car - see [Notifications](#without-a-push-through-home-assistant).

*Check and maintenance* (fold-out) has four helpers, each with its explanation beside the button:

- *Check Home Assistant* sends a test message and looks whether it arrived, and shows the entity IDs that Home Assistant gave the sensors.
- *Send again* sends all sensors once more.
- *Read again* reads the live values of the [Home Assistant plugin](home-assistant.md) again now.
- *Rebuild sensors* takes all sensors out of Home Assistant and puts them back. **Careful:** Home Assistant makes **new entity IDs**, so the history of the old ones and every automation that uses their IDs are lost. A car that you rename is rebuilt by itself.

### Navigation app
Where a destination goes when you press *Start route* - on the map, at a fuel station, at a charging point: *Automatic* (the plugin of the car, if it navigates; otherwise Google Maps) or one of the apps in the list. Everybody can choose their own under *Settings → User → Personal settings*; this card is the choice for everybody who has not.

### Online services
**Off until you switch them on** - nothing is loaded from the internet by itself.

- **Show map info (map and place names)** loads the map tiles from OpenStreetMap.
- **Address for place names** (optional) is a Nominatim-compatible server (https) that also gives the street of the car; empty means the offline list of cities only.
- **Offer a Google search next to vehicle fields** puts a link to a web search beside fields you rarely know by heart.

The settings of the fuel prices are on the Fuel page, behind the cog.

### Reinstall the system
*Reinstall the system* deletes **all data of this app for good** and starts over like new. **Download a backup first** (*Backup & restore*, above it). Then type `RESET` and press *Delete everything*; the browser asks once more.

## Appointments in your calendar

### One appointment
The small calendar button on an appointment hands over a `.ics` file with everything the app knows about it: the car with its plate, the kind, the day (an appointment that names only a month is the last day of that month, and the text says so), whether it is done, and your notes - with two reminders, 14 days and a day before, at 9:00. Open it on the phone or the computer and Apple Calendar, Google Calendar, Outlook or any other calendar offers to add it (Google Calendar on the web: *Settings → Import*). The appointment keeps its identity in the file, so adding it again after a change updates the event instead of adding a second one. The button at the top of the page downloads all open appointments of the car.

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

## Optional services (off by default)
Nothing leaves your server unless you switch it on under *Settings*:

- **Map info** (*System*): shows the location map with OpenStreetMap tiles, fetched through the app, **and** names the start and the end of each trip, so the log book shows names instead of coordinates. The map is off by default.
- **Place names**: they come from an offline list of the world's cities and need no internet. An address for place names (a Nominatim-compatible server, https only) is optional: it is asked only while the map info is on, names places more exactly and also gives the street of the car.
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
