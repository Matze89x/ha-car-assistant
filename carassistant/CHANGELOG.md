# Changelog

🇬🇧 English · [🇩🇪 Deutsch](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.de.md)

Versioning: `RELEASE.FEATURES.FIXES` – the first number counts releases (it becomes `1` with the first official release), the middle one feature versions, the last one bug fixes and corrections. The stage (Alpha, Beta) stands next to the version.

## 0.8.10 Beta
- A plugin can deliver the fault texts of its car (feature fault-catalog-plugin); every fault says where its text comes from and which plugin read the car; fixes for the phone layout of own rows, fault badges and tiles; no more (?) and search window at the fields of own rows

## 0.8.9 Beta
- Plugin settings: own rows can run without a channel ('Disconnected') with a conversion of their own, fields inside a row can depend on a neighbour (show_if), new read endpoint GET /api/v1/vehicles/<id>/rows, tidier switch + help layout. Free signals without a row are noted once a day in the plugin's log (announced: a later API version accepts them only through a row). Raw data shows the VIN as it came with a plain comparison result. Fixes: a read that began before a save could keep an old saved address.

## 0.8.8 Beta
- New: soot filter values for a diesel (soot, last regeneration, aborted regenerations, oil ash) and a Soot filter tile with limits you choose yourself. Vehicle data: up to 30 values, sorted in groups. Calmer Home: position on one line, plain Quick entry buttons, the page no longer jumps to the top on live updates.

## 0.8.7 Beta
- French as a new language of the app, thanks to a contribution from the community (pull request 20) - also in the standard packages, and photos of French receipts are read. It has not been proofread by many yet: tell us when a word sounds wrong

## 0.8.6 Beta
- Diagnosis page is tidier on phones: every control unit folds as a whole, shows only part number and software, and the number above *Clear fault memory* counts the codes you see. The values of the scan stand in the tile at the top

## 0.8.5 Beta
- Home position card while driving: a green *Live* line with seconds, street and speed, and a bar *Recording your drive* (since when, from where, how far). Diagnosis: mark a fault code *done* or *hide it for good* - one list *Done / Hidden* per control unit, every row deletable; the unit data stands open with the names as read. Fixed: the map no longer goes blank when live values refresh, the side bar drops *Update(s)* at once after an update, and live values use your decimal sign

## 0.8.4 Beta
- Place (town) and street as two channels of the Plugin API. Own names for the start and end of trips (place alias), the street in the opened trip, a tidier trip card. Plugin settings show their values in small boxes; a long list shows its count once.

## 0.8.3 Beta
- Plugin settings, tidier: own rows with a name and the channel's icon (sortable, delete asks first), a tab can show separate windows with status in the head, a help window with links, a converter and examples for conversion rules, and a search for known values in a field.
- New page Raw data: what a plugin sent per field, with a conversion rule per field and a live preview. The approval page of a plugin is easier to read.
- Updates: one switch (on by default), install all updates, optional automatic installing of packages.

## 0.8.2 Beta
- New: **Two new widgets on Home - *Quick entry* and *Costs*** (off until you choose them). A new car starts with *Quick entry*. The widgets for appointments, Workshop, Security and fuel can show up only when it matters (*Show*).
- New: **Refuelling abroad** (off until you switch it on): a fill-up is typed in the money of the country your car is in and converted into yours at the day's rate. The fuel settings list every country the app knows, with its currency, its price source and the links to it. In Poland the app shows the official highest fuel price. Abroad the station search lists the stations of the map, without prices.
- Changed: **Entries are quicker** - a new entry already shows the current mileage, *86.020* is read as 86,020, and the empty fields show an example.
- Changed: **One card *Appearance* in the settings of a car** (design, icon, photo and video); every area adds its own picture and says *Uploading …* meanwhile.
- Changed: **Clearer lines and windows** - the last signal reads *today / yesterday*, the *Data* tile says what its numbers mean, the narrow side bar shows the version and waiting updates, *Get key* and *Save* stand on one line.
- New: **For plugin authors** - a row of a catalogue may suggest a Plugin API field (`default` on a field of the type `interface`); it is preselected while the field is free.
- New: **Thanks to OBDb** on the About page (open requests and formulas from the OBD2 adapter, CC BY-SA 4.0).

## 0.8.1 Beta
- New: **A Thanks window on the About page** - who gave us what (the fault codes in words come from OBDex; Home Assistant, OpenStreetMap, Overpass, GeoNames, Tankerkoenig, Open Charge Map, Leaflet, Material Design Icons and the fonts), each with the logo of the project, a link to its page and its licence. The *Built with* window now says plainly that Claude Code helped, and that the author checks every line of the source code himself.
- New: **Plugin workshop in the manual** - for people who write plugins: put the settings of a plugin together with buttons and fields (or write the `plugin.json`) and see the settings page in the look of the app, live, with examples to start from. It runs only on the manual page (English and German); nothing is saved or installed.
- Changed: **Every window of the vehicle pass has its own Save** at the bottom right, with a line above it - no more scrolling up. It saves the whole pass.
- Changed: **The message *Saved* goes away after one second**, and saving again several times shows only one message.
- Changed: **The Diagnosis tab says that you can leave the page** - the search goes on in the background and you see where it stands when you come back.
- Changed: **Settings pages of plugins in the design of the app** - every control (slider, round choice, colour, fields) looks like the rest of the app, with ONE line between rows. For plugin authors: a line to read per row, rows of your own without a name, fields declared once for every row, manifests up to 90 000 bytes, default values per row.
- Changed: **Interface switches say Connected / Disconnected**, and a row of your own may pick which Plugin API field it fills (taken ones are greyed out with the name of the holder).
- New: **Plugin API: channels for single doors and windows** next to the whole object; a group and its single ones exclude each other.
- New: **Choose what comes along in a car backup** - manual, trips, history, settings, plugins.
- Changed: **Calmer pages** - no endless animations on the connections map, a quieter VIN strip on the vehicle pass, no list of every door and window one by one on the Security page. The manual exists only in English and German (Polish stays a language of the app).
- Fixed: **Small things** - two cars with the same service package no longer disturb each other while the environment is built; rows of a catalogue that the author sets to *on* start on once in plugins that were installed before; the line *More* in the navigation settings no longer flashes while the page loads; the demo player tries once more at the start when the server is not ready yet.
- Updated: fastapi 0.166.0, uvicorn 0.56.0, pypdf 7.3.1, opentelemetry-api 1.46.1.

## 0.8.0 Beta
- New: **Polish is the third language** - choose it in the first-start question or in the settings. Money in złoty (the currency is not tied to the language: it follows Home Assistant, or you choose it under *Settings → System → Region → Currency*), numbers written the Polish way (12 345,7), the three Polish word forms for counts (one, a few, many), Polish month names and the Polish letters in the app's own fonts. The document scan also reads Polish invoices and receipts (so far tried on made-up texts only; a photo is read with Polish text recognition when the app or your country is Polish); the texts of the packages that come with the app are in Polish too (the manual stays English and German). It is a first version - please tell us when a word sounds wrong. The explanations of fault codes are not in Polish yet (they show in English). More languages follow, one at a time.
- Changed: **The next inspection follows your country** - the app estimates the date from the first registration by the rule of your country (13 European countries, for example 3 years and then every 2 in Germany) and shows it in the *Vehicle passport* as *Next inspection (estimate)*. Your country is the one of Home Assistant, else the one of your language (German: Germany, Polish: Poland, English: none); choose it under *Settings → System → Region → Country (inspection, emergency card)*, or *Other - no estimate* if yours is not in the list. English no longer means Germany: where the country is not known, the app estimates nothing and the form says where to set it. The emergency card starts with the region of your country, too (Germany, Poland), and with Europe for every other country. The estimate is only a guide - a date you enter always wins.
- New: **Fault codes in words** - for the common (generic) fault codes of a scan the app now shows a title, what the code means, possible causes and symptoms, without internet (data: OBDex, free to use, CC0). English and German; other languages show the English text. Codes that only one maker uses are not explained (the app does not guess). A fault code that is NEW since the scan before is announced once with a message, if you switched on *Messages from the car* in your notifications; so far this was tried with made-up scans only. The codes come from a plugin that reads the car - the app does not read the car itself.
- Changed: **The Security page has three tabs** - *Overview*, *Security* (doors, windows, lock and the car's own messages, one by one) and *Diagnosis*. The tabs show up only when the car reports something and a plugin has scanned it or can; otherwise the page shows just what there is. The *Security* tile on Home now also counts the fault codes of the newest scan (not older than 30 days; red when one of them is permanent), and the dot on *Security* in the bar lights for them, too. The car seen from above is calmer: no light behind it any more.
- New: **A diagnosis you begin yourself** - on the *Diagnosis* tab of the Security page the steps stand on top until you press *Start diagnosis*. Then a ring turns while the app waits for the car (with a clock counting down to the car's next contact, if the plugin says when that will be; after ten minutes at most the tab says the car did not answer). The result shows the values of that moment (if the plugin sends them) and a window of its own for every control unit that answered, with its codes and, where the plugin delivers them, its device data; a common code opens to what it means and its possible causes. Codes that a unit only keeps in its memory (stored) or that an earlier scan had and the newest lacks stand in an *Archive* at the foot of its window and do not count as a fault. If the plugin can clear a fault memory, the button *Clear fault memory* of a unit asks first in a warning window whose *Yes, clear it* button works only after three seconds. All this needs a plugin that can read the car on request - none of the packages that come with the app can; the demo car only plays made-up scans now and then and has no button. So far it is tested with made-up scans; a real car may answer differently.
- Changed: **For plugin authors: what a scan may say, and new abilities** - a code with the status `stored` (also `history` or `inactive`) no longer counts as a fault that is there now: like a code that an earlier scan had and the newest lacks, it stands in the *Archive* of its control unit. A code without a status counts as there. For a fault that is there now, send `confirmed`, `pending`, `permanent` or `sporadic` (OBD2: 03 → confirmed, 07 → pending, 0A → permanent). New and optional: `POST /api/v1/vehicles/<id>/scan-state` (how far the diagnosis is: a clock, the step, the units found so far, why it ended), the command `clear_faults`, and the features `fault-catalog`, `clear-faults` and `scan-state` in `GET /api/v1`. Details: *Plugin API* and *Plugins* in the manual.
- Changed: **The charts of the trip analysis look new** - the bars of the trip lengths are thicker and the longest bar (the length most trips fall into) glows; the heat map is turned (the weekdays run across, the four times of day run down) and shows, instead of filled squares, bubbles that grow with the number of trips (the busiest one with a ring around it); the number of trips is written only inside the big bubbles.
- Fixed: **Small things** - the tab *Interfaces* of a plugin shows a call it has seen in its own row (before, a call the package had declared always said *not seen yet*, even after it had been made, and the same call stood a second time below as *not declared by the package*); a page that updates itself also catches a change in its first seconds (before it showed it only with the next change); a long error text of a source on the tab *Sources* wraps inside its tile on a phone; a refused or failed command writes the reason in words into the plugin's log; a long note of a tyre set no longer squeezes its label; a fault code that came only once says *once*, and a scan with one code says *1 code*; a maintenance job that comes back every month says *every month*.
- New: **Plugin authors can build their settings pages in the look of the app** - new optional keys in `plugin.json`: two columns per tab (`columns: 2`), wide fields, folding groups (`type: "group"`) and folding hints, a segmented choice and chips for a choice, a copy button for a value, symbols at sections, groups and tabs, and an info tile at the top of a tab (`help` on the tab, also translatable). The lists were made to fit: an empty list shows its first row ready for typing, the delete button is a normal button as high as the input beside it, *Add* runs across the whole width, and the names of the two cells can be translated (`l10n`). The page *Plugin design* (English, German, Polish) lists the rules, every key and a complete example; `tools/check_plugin.py` now also notes a long hint, a section at the start of a tab, many fields without a group and unknown symbols (`--icons` lists the names), and the frame pages of a service get a kit of components (`/frame-kit.css`). Nothing changes for existing plugins, and an older app simply ignores the new keys. The Info page no longer lists a made-up *read the entries* row for a frame page.
- New: **Manage in the window *Switch vehicle*** - a button at the top right leads straight to the vehicles, to edit, delete or back up a car.
- New: **A menu of interfaces for every plugin** - what a plugin fills, you choose: everything it offers is on when it is installed, except what another plugin of the car holds already. Those are shown locked (*Taken by ...*, a tap leads to that plugin), and ticking an interface off frees it for the next plugin. So one part of a car can come from one plugin and the rest from another, or from Home Assistant (which still takes only what you choose an entity for). Plugins that name what they send get the menu by themselves; a package can offer its own (`type: interfaces`, see *Plugins* in the manual). Nothing changes for existing plugins until you tick something.
- Changed: **The connection map shows what is wired, and when data flows** - a channel a plugin has taken is drawn as *connected - no data yet* from the start (before, only channels with data counted), a write goes to the right and a read to the left, and while data flows the line turns green and a green dot travels slowly along it from the plugin through the channel to the place where it lands (a read the other way).
- Changed: **The Home Assistant plugin gets a switch for every interface** - No / Yes at the right of its name, each interface in a window of its own; on Yes the field for the entity opens and asks for it. A new install starts with everything on No, an install from before shows Yes where an entity was already chosen (nothing changes for it). The state of the connection and how often Home Assistant is asked moved to a window of its own at the end of the page.
- Fixed: the foot of the list of entities (*Show all entities*) had no space at its sides, and a command in the package preview of the Home Assistant plugin showed as an empty pill.
- Changed: **The Home Assistant page saves by itself** - a switch on Yes with an entity that exists is saved at once and the row says *Saved* for a moment; a switch without an entity, or an entity that does not exist, is left alone without a word; No saves at once and frees the interface. *Save* stays for the interval.
- New: **A catalogue setting for plugins** - a plugin can offer many things as rows with a No / Yes switch each and small fields of their own (a name, a number, a choice); the fields show only while the row says Yes, and a row may take an interface of the car (Yes takes it, No gives it back, like the menu of interfaces). The person may add rows of their own. A service reads the whole catalogue as one object. Described in the plugin manual (*Settings page*, type `items`); `tools/check_plugin.py` tells what was dropped.

## 0.7.24 Beta
- New: **The pages stay at 100 % on the phone until you allow zoom** - *Settings → User → Personal settings → Allow zooming* is a new switch, and it is off: as long as it is off, pinching with two fingers and tapping twice do not zoom the pages, in the browser and in a web app on the home screen alike (as far as the browser of the phone lets a page decide). The page follows the switch at once, a web app that is already on the home screen gets it with the update, and the sign-in page can always be zoomed. Where people sign in over a port, everybody chooses for themselves; inside Home Assistant alone the switch holds for everybody.
- Changed: **The search for charging points waits for its source, like the fuel search** - where Home Assistant knows the country, the card first asks for the free key of Open Charge Map (or for OpenStreetMap to be chosen under the cog): until then a yellow note says so, and the tabs, the address field and the search button cannot be pressed. A key you saved is used first from now on, the sources card names nothing *in use* while the search waits (the fuel search too), and choosing a source reloads the page so the note goes at once. A charging search that fails says *charging point service* instead of *station service*.
- Fixed: **Two rows of the Get started list opened at the same moment both stay away** - two clicks at the same moment, or a click and the visit of the page it leads to, could wipe out each other's mark, so one of the rows came back on the next visit.

## 0.7.23 Beta
- New: **A source can offer its packages in your language** - the entry of a plugin or integration in the index of a source may carry its name and description per language (`l10n`), and the app shows an offered package in the language of the app. The list of the standard source that comes with the app already holds the German texts, so they show before the online list has been loaded; a source without `l10n` shows what it always showed.
- Changed: **Adding a package is calmer** - under the list on the tab *Add* of Integrations and Plugins the two buttons and the help line are gone; a button *Upload package* stands in the page header next to *Update list* instead (a round symbol on a phone and a tablet, with its word from 1100 px). On the tab *Sources* the tile *Add source* no longer lies open at the foot: the button *Add source* in the page header opens its form.
- Changed: **Restoring a car is a window, and the car chooser leads to the vehicles** - on the page *Vehicles*, *Restore from a backup* is a light action in the page header, left of *Add vehicle* (a round upload symbol on a phone and a tablet, its word from 1100 px), and it opens a window instead of a card that unfolds; the passphrase is no longer asked there - the next page asks for it only when the file holds secrets. The car chooser (two or more cars) has a light button *Manage vehicles* at the top right. The German line under the title of the page is shorter, so it is no longer cut off on a phone.
- Changed: **One page width everywhere** - single pages, Home with its two columns and More with its page now share one maximum width (1280 px; it was 1000, 1240 and 1280). You notice it only from about 1000 px on, on a tablet in landscape or a laptop, where single pages are a little wider; a phone and a tablet held upright look as before. The notice of an old browser follows the same width.
- Changed: **The Security page is bigger on a tablet and on the web, and the car is softer** - when the car has no message to list, the tile of the doors and the calm tile of the messages are ONE pair: one under the other on a phone, side by side from 700 px, each with its picture above its words in the middle and everything one step bigger on a wide screen. The car from above is shorter and has soft corners, a little shading, bright front lights, door handles, an arc where an open door has swung out and a soft light behind it (green, red as soon as something is open).
- Changed: **Small things** - while you edit the dashboard, *Done* stands at the top of the widgets too, not only at the bottom; the two imports of the trips page (GPX and CSV) stand in one row of two equal columns, both with the arrow of an upload, and the German words are shorter (*GPX-Import*, *CSV-Import*).
- Fixed: **The name of the car is back in the web app of ONE car** - the web app on the home screen (opened from `/app/<car>`) hid the line with the name of the car under the title; it is shown again, only the sign to change the car stays hidden there.
- Fixed: **The sign to change the car was missing beside the name of the car on the Coding page and six more** - from two cars on, the Coding page and the other module pages, the dashboard editor, the odometer list and its confirmation, *Photo and video* and both *Breakdown & accident* pages gave the name of the car to the page header by hand and so lost the sign; they use the header of every other page now.

## 0.7.22 Beta
- New: **The driving style gets a name and a rating** - from the recorded drives the app works out HOW you drive: a rating from 0 to 100 and one of five names (*Glider*, *Composed*, *Brisk*, *Dynamic*, *Hotshot*), made of five parts - throttle, braking, bends, flow and speed - each with its own bar and a short tip for the weakest one. A tile *Driving style* on Home (the detail setting adds the five bars and the tip) and a block at the top of the evaluation of the trips (the parts with what they mean, the best drive, hard brakes per 100 km and - when the calm drives use clearly less than the hard ones - how much less). It needs 3 drives and 15 km with recorded times; until then it says what is missing instead of guessing. The four tiles of the driving style of one trip stand in columns again on a tablet and on the web (they were one long column).
- New: **A diesel is told when it is only driven short distances** - a diesel engine that never gets fully warm suffers, so for a car that burns diesel the app looks at the recorded trips of the last 30 days: how many were short (under 10 km or under 15 minutes), how many short ones came in a row and when the last long drive was. A window *Short trips* in the evaluation of the trips, a tile on Home and - if you want it - ONE message a week, only in the red state. It is a hint, never a diagnosis; it needs 5 trips in the window and is not shown for a petrol, hybrid-petrol or electric car.
- New: **A plugin can deliver a diagnostic scan, and the Security page shows it** - the app still never talks to a car: a plugin that reads the control units sends ONE report per scan (`POST /api/v1/vehicles/<id>/scan`) - the control units that answered, their fault codes with status, how often and the freeze frame, and a few live values of that moment. The Security page shows the newest scan as a tile, the codes of every control unit as cards, what is NEW, what is STILL THERE and what is GONE since the scan before, and the older scans to open. A plugin may offer a button with the command `scan`; the app refuses it while the car says its ignition is off. The newest 60 scans per car are kept and travel in the backup of the car.
- Changed: **The Security page shows only what the car itself reports** - no date is on it any more. The inspection and every other date (an overdue one too) live only in the Appointments, and the dot of the Security tab and the Security tile on Home no longer light for a date. What stays: the state of the doors, windows and locks, the messages of the car and the stored ones; a car that reports nothing shows the empty card.
- New: **Breakdown & accident is an integration you install and update yourself** - it is not installed with the app: under Integrations → Add the standard source offers it, and once installed (per car) it adds four tabs: the *Emergency card* (what a rescuer or a garage needs at a glance - the emergency number of the region, the car, the medical note and the contacts - as a screen, a PNG and a PDF to print for the glove box; it says what is still missing), the *Checklist* (what to do at a breakdown, an accident, a fire - in steps to tick), *Contacts* and *Records* (one entry per accident, breakdown, damage or theft). The region (automatic / world / Europe / Germany) decides the numbers and the steps; a new country is data in the package, not code.
- New: **A package can ask for a newer Car Assistant, and a new package is announced** - `min_app` (in the `index.json` of a source and in the `plugin.json`) names the oldest Car Assistant a plugin or integration runs on; an older installation does not show the update, does not count it and does not install the package (the *Install* button is dimmed and says *Needs Car Assistant 0.7.22 or newer.*). And besides *System vX* and *Plugins: n updates* the foot of the side bar now names packages that a source offers for the first time (*New: 1 package*) until you open the *Add* tab of that kind; only a package this Car Assistant can run counts.
- Changed: **Every further car goes through the same step as the first one** - right after you create a car, *What do you want to use?* opens: the functions (all on to begin with) and, at the foot, the extras - everything your sources offer, read from the internet when the step opens (the page says so), so a new package shows at once; what you switch on is fetched fresh and added to the car. There is no Skip and no Back, but *Cancel* at the left: it takes the new car away again with everything of it, as if it had never been made (only while the car is still in this step - an older car is never touched).
- Fixed: **Empty pages and lists look the same everywhere** - the counters tab, the odometer readings, the station search without a hit, the search in the manual, the logs and the traffic of an add-on, the notifications, the appointment calendar, an add-on without settings, the lists of plugins and integrations of a car, the additive choices of the plan, the changelog window of an update, the cost kinds of an invoice and the extras of the new car step now show the shared empty card: the symbol and ONE centred sentence (big on a page, small inside a window) instead of a bare grey line. A test refuses a sentence outside the card.
- Fixed: **Save is the red button with its word everywhere** - the new entry of the trips and counters, of the jobs, of the conversions and of the equipment (and an entry opened for editing) had a bare arrow or a light button. Now every one has the red *Save* button with the check at the bottom right, *Cancel* (light) beside it and, on an existing entry, *Delete*. A test refuses any Save button that is not the red one.
- Changed: **The top of a page is the same everywhere** - on a wide screen the buttons at the top say their word (from 1100 px every action, on a tablet the main one, the red one; only the (?) Help stays round), on a phone they stay round icons; the main action always stands last (in Documents: Help, *New folder*, *Upload files*); under the title of a page that belongs to no car stands ONE short sentence saying what it is for (a personal page names the person); the About page lost its author badge.
- Changed: **The vehicles page has its buttons on a card behind each car** - *Download backup* and *Delete* are no longer round discs in the corner of the picture: under every car lies a second card of the same width, in the colour of the contour, that looks out under the first like a card in a hand; the light buttons stand on it with their words. **Restoring a car from a backup** is one light button over the whole width with the arrow of an upload; it opens the form below it.
- Changed: **The day / night button of the map shows where it switches to** - the sun while the map is dark, the moon while it is light (it was one fixed moon before).
- Changed: **The app loads lighter** - the style sheets go out without their comments (about 97 KB gzipped before, about 67 KB now), a page asks for a file by a fingerprint that no longer changes with the version number (an update that did not touch a file does not make the browser load it again), 138 texts that nothing showed and a few dead functions are gone. A first visit loads about 133 KB, the start takes 1.1 s and the app needs 69 MB. And reading a receipt or an odometer photo does less work for the same answer: a view that was already read is not read again (in a bench of 53 photos all answers were the same and Tesseract ran 6 % less often).
- Changed: **Home does less work for the functions you have switched off** - the tiles of a function that is switched off (Fuel, Trips, the Workshop, Appointments, the wallbox) were never drawn, but their figures - the last fill-up, the charts of consumption and price, the last trip, the kilometres of the week, the jobs and the dates - were still worked out first. Now nothing is read for them, and with Fuel on the fill-ups are read once instead of twice. In a test with a car of 900 fill-ups and 2,500 trips Home needs about a quarter less time with Fuel off and about a third less with every optional function off; the page itself is the same.
- Changed: **The attribute of an entity is easier to find in the Home Assistant plugin** - a GPS tracker keeps its odometer, its voltage and its ignition as attributes of ONE entity, and the field *Attribute* only appears once an entity is chosen, so it was easy to miss. Now the page says it at the top (*if the value is one of its attributes ... choose the attribute under the entity*), an id typed in full is offered in the list whatever its kind (a tracker is no odometer), the field *Attribute* has the button of the entity field and lists the attributes the entity has with what each says now, and a row that cannot read the state says where to look (*Maybe the value is in an attribute of the entity*). A figure of an attribute that is outside what the row takes says that an attribute has no unit of its own (a distance in metres) and where to choose it - in full figures instead of 4.82e+07. The magnifier button of a field opens its list at the first click now (it closed the list again at once).
- Changed: **A repeating date says what it repeats** - the choice of the unit in the form of an appointment reads *Every ... days / weeks / months / years* (it said *Daily / Weekly / Monthly / Yearly* beside a field *Every*), and the inspection date read from the vehicle registration becomes an appointment that repeats every 2 years from the day it is done.
- Fixed: **A deleted entry takes what the car measured for it** - deleting a charge entry now also deletes the charge that the app noticed for it (with its power curve), and deleting a trip deletes the positions it was made from. Until now they stayed behind: the charge kept showing in the charges and counting in their totals, and because the number of a deleted entry is given out again, a leftover could even end up behind a NEW entry. What older versions left behind this way is removed once by this update. A restored car also keeps each position with its own trip now.
- Changed: **The manuals match in both languages again** - what was missing in one language is there in both: on the German add-on page the notes on running the Developer app next to this one, on secrets in a backup and on large files in a backup; the two provider pages show the same example in German as in English; the guide says in *Archive and delete* that deleting an entry is complete. In German a car that is plugged in is called *Angesteckt* everywhere (it was *Eingesteckt* in four places).

## 0.7.21 Beta
- Fixed: **A deleted entry stays deleted** - an entry that an older version had booked from a paper (the paper stayed next to it, out of sight) took that paper back to *To book* when it was deleted, so a paper you thought gone showed up again on the Fixed costs tab and in the card *Invoices* on the Costs overview. Now the paper goes with its entry, its file in the *Files* as well. Two more halves are gone: deleting a fixed cost also deletes the appointment of the end of its contract when it was already done, and deleting the file of a paper on the page *Files* takes the paper with it - it no longer stays on the Fixed costs tab without its file. A paper you read now is thrown away when you save the entry or cancel, as before.

## 0.7.20 Beta
- Changed: **A paper goes through three steps** - after a document is read, *Step 1 of 3 - What was read?* shows everything the reading found, to look at and with nothing to type (date, total with a check mark when net + VAT = total, net and VAT, sender, number, odometer, and a band for what a policy, a contract or a fuel receipt has in addition); *Step 2 of 3 - In which category should it be saved?* offers the one-time costs and every kind of fixed cost (*Other* included), the one the words point to tagged *Suggested*; *Step 3 of 3* is the ordinary form of that category with ALL its fields - the empty ones too, as when an entry is edited - filled in as far as the paper said (what was read is framed, a guessed total in yellow): a leasing has other fields than a vehicle tax, the kind is locked. On every step *Cancel* stands at the left (it asks, then throws the paper away and says so) and *Next* - on the last step *Save* - at the right; nothing is saved before the last step. *Read again*, *Open*, *Delete* and *Book as* are gone.
- New: **The station search says what it still needs** - where the country of the installation has a price source that needs a key of its own (Germany: Tankerkönig; any source of a file with `countries` and `key` the same way) and none is saved, the card of the search says so in a yellow note with a link to get the free key; the two buttons are not shown (neither could be pressed) and the field for an address stands there grey; the gear opens the place for it (or choose OpenStreetMap there to search at once). **An address instead of a position** - where the car has not reported a position and the device cannot tell its own (an address that is not secure, a frame that may not ask, a refusal), the two buttons go away and a field with its own button (Enter or the magnifier) takes an address; the stations around it are listed like any other search, with the place that was found named above them. The text of the address goes to the search service of the map (OpenStreetMap) only while *Show map info* is on; otherwise the card says so, with a link to the online services, and nothing is sent. What the search says after the field (no place for the address, the position could not be read) stands right under it; every other message stands above the buttons.
- New: **A browser that is too old says so** - a notice on top of every page (a warning tile with a (?) to the table of the browsers and a small *Understood* button, which closes it for good in that browser) when the browser cannot do what the pages use (Safari before 16.2, Chrome before 111, Firefox before 121); a current browser never sees it. Before, an old Safari showed the pages broken and said nothing.
- New: **System requirements** in the manual (Install page), the README and the add-on page: Supervisor 2024.01 or newer on a 64-bit system (the object form of `map` in `config.yaml` first exists in Supervisor 2024.01.0 - checked in the Supervisor source at the tags 2023.12.0 and 2024.01.0; every other option the file uses is older than 2022.08), and the browsers: Safari / iOS 16.2, Chrome / Edge 111, Firefox 121 (partly from Safari 15.4 and Chrome 105).
- Changed: **The field *Attribute* of a Home Assistant row stands open under the entity** - until now it hid in the folded *Options*, so people who keep the odometer, the ignition or the voltage as attributes of ONE tracker did not find it. It shows as soon as an entity is chosen; unit, factor, offset and the yes-words stay folded.
- Changed: **The groups of the Home Assistant settings say what the car has** - a car without a tank sees *Range* instead of *Fuel and range*, a car that is not charged sees *Battery* instead of *Battery and charging* (a car whose energy is not decided yet keeps the long names).
- Changed: **The window *Upload document* says it in two lines** - the hint was six lines long; now it says only what matters (the document is only read, on this server, and deleted when you save the entry), and the (?) to the manual stands behind the title of the window. The button of the card *Invoices* on the Costs overview says *Open the fixed costs*, which is where it leads.

## 0.7.19 Beta
- Changed: **The Developer add-on is available again** - the add-on store offers *Car Assistant Developer* again (the newest state of the *dev* branch, for testing; it runs next to *Car Assistant* with its own data).
- New: **Contract details for a leasing, a financing and a rent** - like the insurance, these three types of fixed costs have a block of their own, *Contract details*: the provider (leasing company, bank, rental company), the contract number, the kilometres per year that are included, the price per extra kilometre, the down payment, the final payment or residual value, and the day the contract ends. The block shows only for these three types; every other type keeps none of it.
- New: **A leasing, financing or rental document is read, too** – *Upload document* on the fixed costs reads the rate, the term (the end is worked out from the start), the kilometres per year, the price of an extra kilometre, the down payment and the final payment or residual value from a PDF, a picture or a text, and fills the form of the contract. Nothing is booked before you check and save.
- New: **The end of a contract is an appointment, with a reminder two months and one month before** – a fixed cost of the kind insurance, leasing, financing or rent has the switch *Remind me of the end of the contract* (on by default). It puts *End of the contract: …* (an insurance: *Last day to give notice: …*, when a notice date is given) into the Appointments and tells you 2 months before, 1 month before and on the day. Change the date, and the appointment follows; delete the cost, and an open appointment goes with it.
- Changed: **Upload a document from a window** - the card with the two buttons is gone; *Upload document* (with the upload symbol) at the top right of *Fixed costs* (next to the (?) and the plus button) opens a window that says in a few words what happens (a photo or a PDF of an invoice, a receipt, an insurance policy or a leasing contract is read on this server, nothing leaves your system, the details that are needed fill a form for you to check, nothing is booked by itself) and offers *Scan* (the camera) or *Upload* (a file).
- Changed: **A scanned paper is only read - it is not kept** – *Upload document* on the fixed costs reads the paper and fills the form; when you save the entry the paper is deleted, with its file. A paper that is not booked yet waits at the top of the tab (and can be deleted there). There is no list of all invoices any more. To keep a paper, put it into the *Documents* (the page *Files*) yourself. The invoices that were booked before stay as the files they already are in the folder *Documents*.
- New: **A Back arrow while an entry is open** - tap an entry of a list (the cost entries, the service book, the fuel and charging entries, the appointments, the parts, the jobs of the maintenance) and the header shows a Back arrow that closes it again - on the phone, the tablet and the wide screen. The arrow also leads back from a paper that waits to be booked to the *Fixed costs*.
- Changed: **The German name of the cost page is *Kosten*** (it was *Kostensicht*; in English it is *Costs* already) - in the tab bar, under *More*, in the introduction and in the manual (the (?) leads to the chapter *Kosten*).

## 0.7.18 Beta
- Fixed: **Installing and updating the app is more robust** - the app is built on your own device, and a single lost connection during that build ended in the message *the app could not be installed*. The build no longer fetches anything from Docker Hub (one place less that can fail), tries each download (system packages, Python packages) up to five times with a growing pause, and installs exactly the versions of **every** Python package the app was tested with, including the ones other packages bring along - before, some were only given a lower limit, so a new install could get newer versions than the tests had run with.
- Changed: **The Developer add-on is paused for now** - the add-on store offers only *Car Assistant*. A Developer add-on you have already installed stays installed with its data; it just gets no more updates until it is switched on again.
- Changed: **The energy of a car takes less room** - once it is chosen, the card shows only what the car has: two small columns *First energy* and *Second energy* with one tile each (side by side on a tablet and the web, one under the other on a phone) instead of all the tiles; a car that has not chosen yet keeps the full choice.
- Fixed: **The rows of *Get started* on Home go away for good** - the link of a row now goes through the server, which notes it as opened and sends you on (no longer a script that had to get a request out before the page was left), and a visit of the page itself (tab bar, *More*) takes its row off the list too; a page that comes back from the browser's memory shows the list as it is now.
- Fixed: **An amount in a form always has two decimals** - 88.80 (88,80 in German), never 88.8; the same for the excess, the cost fields and the amounts of the other forms.
- Changed: **Fixed costs and invoices are ONE tab** - *Fixed costs* (the costs have two tabs now: Overview, Fixed costs). The upload (*Photograph* / *Upload*) is at the top of the page, the invoices that wait to be booked stand right under it, then the fixed costs, and *All invoices (n)* leads to the full list. While an invoice is being booked, the form is the first thing on the page.
- New: **An insurance among the fixed costs has the details a change of the insurer needs, and a policy fills them in** - insurer, policy number, cover (liability / + partial / + fully comprehensive) with the excess, no-claims class, mileage per year, tariff, where the car stands at night, use, workshop tie, no-claims protection, the end of the current term and the notice; the card says *Cancel by*. The fields show only for the type *Insurance*. Uploading a policy (or a letter that changes it; up to 14 pages) finds the premium of ONE payment, how often it is paid, the term and all of the above; the invoice page lists what was read; nothing is booked before you save.
- Changed: **A cost you edit takes the whole row** - the form of a fixed cost opened inside the two-column card list and was squeezed into half of it; now the card being edited spans the row (tablet and web), so the fields stand in several columns. And: **the locked energy of a car is a folded card** like *Identification* (*Energy of the car*, the summary names the energy; open it to see the two tiles).
- Changed: **Fixed costs has ONE short hint instead of two** - *Photograph or upload a document - nothing is booked by itself.* The rules of an entry (first due date, how often, what to do when the amount changes) are in the manual behind the (?).
- Changed: **A fixed cost card shows only the date, the name, the type and the amount - everything else is behind *Details*** (an insurance has a dozen values; the end date and the notes are there too). New: **types for every way to have a car** - *Leasing*, *Financing*, *Rent / car subscription*, *Service plan / warranty*, *Services (app, charging card)* next to tax, insurance, parking, toll, membership and other; a special payment or a final instalment is an entry of the same type paid once; an invoice that says leasing, financing or rent is read as such (monthly by default).
- Changed: **Two libraries moved on** - FastAPI 0.165.2 and uvicorn 0.55.0 (both tried with every test first; the other packages stay at the exact versions they were tested with).

## 0.7.17 Beta
- New: **The energy of a car is chosen once and then fixed** - when you add a car you now choose its energy (petrol, diesel, gas, natural gas or electricity) and the second one (or *None*). Nothing is preselected, the second waits for the first, and the car is only created when both are answered. After that the tiles stay in the vehicle data, a little transparent and with a lock, but they cannot be changed any more: almost everything the app calculates (units, consumption, costs, the fuel or charging page, the levels that warn you) follows from the energy, and a change would put old entries under the wrong one. A **car from before** that only has the old standard *Petrol* with no second energy has to be confirmed once: Home and the vehicle data show a note, the choice is required, and after you save it is fixed. A (?) next to the tiles leads to the new chapter *The energy of a car is fixed* in the manual.
- New: **The Home Assistant plugin offers only what the energy of the car has** - the *AdBlue* rows only for a diesel, the battery level, charging and the whole *Wallbox* group only for a car that is charged, the tank, the fuel and the oil only for a car with a tank. A row you have already bound always stays, and a car whose energy is not decided yet shows everything.
- New: **User guide: the chapter *Notifications* is written anew** - a table says what each message tells you, when you hear it and what you can set for it; new parts explain the general messages (a new version of a plugin or an integration) and what to check when nothing arrives (send a test, a first account, the address of the app, the notify service of Home Assistant, the switches per car, the time of day). The warning that stays (low tank) is repeated at most every three days - now said in the manual.

## 0.7.16 Beta
- New: **The list *More* shows where something is open** - the red dot that *More* has in the bar now also stands on the symbol of the row of every page that has something open behind it: a job of the plan that is due, a date, a message of the car. So you see which page it is without opening them all. It is the same dot the bar uses, and it stands in the side list on wide screens as well. A page that sits in the bar keeps its dot on its own bar item, and a page that is switched off shows none. Screen readers hear *needs attention* after the name of the row.

## 0.7.15 Beta
- New: **Maintenance: *Done* writes the line into the *Service book* every time** - *Done* stands at the top of the window of *Edit* (the odometer and one button). It sets the job as done now, and a line with the title of the job, today's date and the odometer always goes into the *Service book* too, so that what was done stands in the book (there is no switch for it). If the *Service book* already has an entry of today for this job (a visit you entered first, a double press), that entry is the line and no second one is made. The cards of the plan now stand in the order of the status ring above them - overdue first, then due soon, then the rest, jobs with reminders off last - instead of the alphabet, and how long is left is said once on a card, in the badge, not twice.
- New: **User guide: the chapter *Workshop in daily use*** - how to use the Workshop sensibly, day by day, so that every service can be traced: what each of the four tabs answers (what is due, what was done, what was bought, what was changed), how to set the plan up once, what to do after each kind of job (done yourself, a workshop did it, parts bought, a modification, a fixed date), seven rules that keep it complete, how not to count a cost twice, what to look at regularly, and where to find the intervals of a car (the service booklet, the display of the car, the workshop - no single free, complete list for all makes in all languages is known). With the four Workshop pictures.
- Fix: **Clearer words in the Workshop** - the tab *Inspections* is now *Maintenance* (it holds the jobs of your plan, not inspections), the tab *Service* is now *Service book* (what was done), a card says *due on* / *due at* instead of *next on* / *next at*, and the button *Reset* (it enters a job as done now) is *Done*. The group keeps its name, *Workshop*; an inspection as a kind of appointment (MOT / TÜV) and the cost category *Service* keep theirs.

## 0.7.14 Beta
- New: **Notifications about appointments and maintenance: you choose how early, each stage comes once, and at what time of day** - under *Settings → User → Notifications* every car (and *More cars*) has a new choice *Before it is due*: the first message comes *1 day*, *3 days*, *1 week*, *2 weeks* or *30 days before* (30 days is what counted as coming so far, so nothing changes until you choose). Appointments and maintenance are then told in three stages, each ONCE for that due date: before it is due, on the day itself and one more time when it is a week late - then no more (until now a thing that stayed open was told again every three days, for ever). A thing that is first seen long overdue is told once, not three times; a date that is moved, or a job that is due again after it was done, starts again with the first stage. Maintenance in kilometres is counted in days at the pace of the car, like the Workshop tile; a repeating appointment has the stages for every date, and when its next date is never further away than the time you chose (a car wash every Saturday) the early message is left out. A new choice *Time of day* (6:00 to 22:00, it starts with 8:00) holds appointments and maintenance back until that hour - until now the app looked every six hours counted from its start, so a message could come at night. What happens right now (a trip that ends, a fill-up or a charge that was noticed, a low tank or battery) is still told at once; the other messages come at the next full hour. Right after the update every open date and job is told once more. The manual has a new section *When you are told*.

## 0.7.13 Beta
- New: **Repeating appointments** - under the date of an appointment, *Repeat* offers *Never*, *Daily*, *Weekly*, *Monthly* or *Yearly*, then *Every n* (1 to 99), an optional *Until* and the switch *Count from the day it is done* (for example a car wash every Saturday). It is a reminder, not a calendar full of dates: only the NEXT date is an appointment of its own, so Home, the reminders and the list work as before. When you mark it as done (the check button on its row, the switch *Done* in the form, or an appointment saved as done), the next one is made with the same title, kind, notes and rule. The rhythm stays (every Saturday, even when ticked off on Monday), and a series that is behind does not pile up. Months and years keep the day the series began on (the 31st: 28 February, 31 March again). The list says the rule under the title, the calendar draws the dates that follow in a lighter style, the calendar file carries a repeat rule (`RRULE`) where it says the same as the app, and the car backup carries the rule.
- New: **The list *Get started* on Home is a to-do list** - a line leaves for good the first time you open it (nothing has to be saved or finished) or as soon as its step is done: the odometer reading, the first fill-up, the first service entry, the first appointment. New lines: *Scan or complete the vehicle passport*, *Add an appointment - for example MOT / TÜV* (only while the page *Appointments* is on), *Write your own plugin - an AI assistant can help* and *Read the user guide* (both open the manual in a new window). *Connect the car* now says *install a plugin*. The list stays on Home while a step is left and is gone when every step is opened or done; there is no line of explanation above it any more.
- New: **Every kind of due thing has ONE place on Home** - before, a date such as a first aid kit that was long overdue stood in the tile *Service*, was counted in the tile *Security*, in the chip *Extra work* and in the list of cars. Now the **Workshop tile** (formerly *Service*) shows only what is coming of the plan, with its days or kilometres (kilometres are counted in days at the pace of the car, so both stand in one order); the **Appointments tile** shows only dates, three at most (what is coming first, what was missed a short time ago next, what has been late for more than 30 days last, as one line *n overdue*); the **Security tile** and the Security page list only the inspection (MOT / TÜV) among the dates. The list over everything is called *Everything due*, and every row leads to the page where the thing lives. The page *Extra work* is called *Inspections*, and the Workshop opens on it.
- New: **How much a tile says: the setting *Amount of information*** - the pencil of the tiles *Security*, *Workshop*, *Appointments* and *Everything due* offers *Standard* (as it was), *Simple* (the essentials) or *Detailed* (more rows: for example every open door and window, the first six jobs of the plan, up to six dates). It shows at once and is saved per car.
- New: **The settings page of a plugin is calmer** - ONE window *Token* instead of two cards, ONE line of information on the card *Log*, three lines for each file for the car (the title with its marks, one line of facts, the button at the bottom right) and the status lines in ONE list (two columns where there is room, their help folded away). For plugin authors: the `when` of a button or download knows `not`, `in`, `not_in` and `has` like `show_if` (an older Car Assistant drops such a button), and a download may carry an `icon`.
- Fix: **a new install or rebuild of the app could end in an app that answered every page with an error** - FastAPI needs a package called OpenTelemetry but names only a lower limit; a new version of it (1.46.0, published on 4 December 2026) changed a function FastAPI calls, so every request failed. The package is now fixed to the version the app was tried with, and the telemetry of FastAPI (which this app never uses) is switched off, so a change in that package cannot reach a request any more.

## 0.7.12 Beta
- New: **Trips say which plugin recorded them, and in which version** - the line *Source* of a recorded trip now reads "Recorded by Example plugin 8.1 from the position of the car" (before: "by a plugin"). The plugin is the package whose token delivered the positions; the version is the one that is installed (what an *Update* changes) or the one a program says it runs in the new optional header `X-Plugin-Version` (a wrong header is ignored, never an error). After an update the trips of the next drives carry the new version; trips recorded before keep saying "a plugin".
- New: **A manual for plugin authors and their AI assistants** - the new page *Plugin with an AI assistant* (a brief to copy, the rules for drives and the ignition, a table of the usual mistakes, how to check what an assistant wrote), the new page *Share your plugin* (a source on GitHub, updates, a private source, what people expect of an author, how to ask for a place in the standard source) and an index for assistants at `/llms.txt` on the website. The Plugin API page now says exactly how a drive becomes a trip and how the ignition is read: the real ignition (the key), never the engine speed, a start-stop engine or a connection that drops - a flickering ignition cuts one drive into several trips.
- New: **The user guide is written page by page, in simple words** - every chapter is about ONE page (nothing about tyres in the chapter on fuel, because many people switch other pages off), with short lists and numbered steps, and it no longer says where a page is (everybody can move pages to the bar or to Home). The page *Security* has a (?) and a section of its own; the new page *Connect your car* shows the four ways to connect a car, how to see that it works and what to do when it does not; the Home Assistant plugin page has a recipe for Traccar and other GPS trackers whose values are attributes of one tracker entity.
- Fix: **less explaining on the pages, more (?) to the manual - and the (?) stands at the right end of its row everywhere** - where the manual explains a thing, a page keeps one short line (or none) and a small (?) opens the exact place of the manual (sign-in, passkeys, notifications, the System cards, invoices, coding, the registration scan, archive and delete and more). The (?) of a heading, a hint, a small label and an info tile stands at the right end of its row, in the middle of its height, and is never a word of the text. The introduction of the first start stays as it was.
- Fix: **the field *Old password* no longer blocks the way when you forgot the password** and sit in the Home Assistant panel - it may stay empty there (a password that is given must still be right); a short line says so, and the line about the lock of a user says what the lock really does.

## 0.7.11 Beta
- Fix: **trips: the way there of a short errand is no longer lost** - (1) an ignition entity that says *on* only a few minutes after the drive began (a cloud) made the app drop the positions of the way there while it still read *off*: the way back was in the log book, the way there was not. A car that clearly drives while the entity still says off now keeps what it did for six minutes; when the entity turns on after all, that was the start of the drive (when it stays off, as with a phone on a bus, nothing is kept, as before). (2) A tracker that says nothing at the start and reports first at the petrol station (more than 3 km from where the car stood, after hours of rest) was taken for a jump and thrown away; that first report is now remembered and becomes the way there when the car drives on from that very place within an hour (a single far report is still no drive). (3) After a restart of the app the last stored point of the route is known again, so a car that arrived before the restart is still known to have arrived.
- Fix: **the diagnosis report says what it did with a position** - the trips part has a line *track: ...* when a position was taken in a special way (*rare*: far away after a long silence, *parked*: it moves while the ignition entity says off, *late ignition*, *far start*), once per kind every ten minutes.

## 0.7.10 Beta
- New: **Diagnosis report** (Settings > System > Diagnosis) - when something does not work, a report says what the app did, without any private data. The app can note, in a file of its own (never in the database of the cars, 48 hours at most), what goes in and out of it: the pages and calls with their time, slow or failed work on the database, warnings of the log and of the plugins, why a run of positions became a trip or not, the stages of an update and every request to a source or to Home Assistant. A report of the last 15 minutes to 48 hours can be read on a page first and downloaded as a text file. It is anonymous: no position, cars are car1, car2 ..., no names, plates, addresses, keys or entities, and times are counted back from now. Off in the release until you switch it on; the Developer add-on has it on. It costs next to nothing (a page about 0.07 ms more).
- Fix: **trips from a tracker: a stop of a quarter of an hour cuts a drive in two, and a way back longer than 3 km is kept** - a phone that is taken into a shop keeps reporting, and the way there, the time in the shop and the way back were ONE drive. Reports that keep coming from one place for a quarter of an hour are a stop now: the way there is a trip, the standing around is in no trip, the way back is a trip of its own (a stop under a quarter of an hour stays part of the trip). A tracker that reports only every few minutes no longer loses a way back longer than 3 km: the first report after a stop counts as the start of the drive, up to 20 km, when the car had arrived there and the silence was under an hour.
- Fix: **Home Assistant plugin: no false "this entity does not exist" while Home Assistant starts** - after a restart of Home Assistant (or the boot of the machine) its helpers are not there for a while; the log said that an entity does not exist, which was not true. While Home Assistant says it is still starting, such a reading is looked at again with the next one. A failed request to Home Assistant or the Supervisor writes a few words (connection refused, timed out, name not known, HTTP 503) instead of the whole chain of the library, so that the repeated lines of an outage fold into one.
- Fix: **the side list marks where a page belongs** - the diagnosis page keeps Settings marked, the debug page of a car keeps Plugins marked, the page to add a car keeps Vehicles marked (before, nothing was marked on these pages).
- Fix: **the (?) of a page is the first button of the page head** - the actions of a page (upload, new folder, add ...) keep the right edge, and the quiet (?) stands in front of them.

## 0.7.9 Beta
- Fix: **the way back after a stop is no longer lost in the trips** - a short leg for which the tracker gave only the start and the arrival is a trip now (before: three positions were needed), and a drive that the ignition closed early waits for the positions that follow instead of being thrown away as "too short"; only a hop under 300 m or a single position is left out, and only after ten quiet minutes.
- Fix: **the update window no longer holds the database while a package arrives** - everything else of the app (the readings of plugins, the poll of the bar itself) could wait for it; and a light runs over the bar while an update works, also in a stage that has no number to give (checking, saving, restarting).
- Fix: **a small (?) at the right end of the page head opens the place of the guide about that page** - in a new window and in the language of the app; the same (?) stands behind headings of the settings (backup, address from outside, web app, notifications, MCP access, sources). The guide got short sections for Costs, Workshop, Appointments, Tyres and Odometer.
- Fix: **the cost page offers better periods** - 1 / 3 / 7 / 14 / 30 / 60 / 90 days, 1 / 2 / 4 / 8 / 12 / 26 / 52 weeks and 1 / 3 / 6 / 12 / 24 / 36 / 60 months, with the unit in the field; switching between days, weeks and months keeps about the same span, and the page opens on the shortest of 3, 6 and 12 months that holds all your entries.
- Fix: **tyre sets: a clearer edit page** - a set that is not mounted has a button across the width, *The tyres were mounted*; *Clear* (it asks first) and *Save* sit at the bottom right; the old boxes *Delete* and *Mounted* are gone.

## 0.7.8 Beta
- Fix: **a safety copy of the database is kept before an update changes it** - the app makes a whole copy first (the two newest are kept; it is skipped with a note in the log when the disk is nearly full, and it never stops the update); the newest copy can be downloaded in Settings -> System -> Backup.
- Fix: **pages open faster** - the odometer page reads only the newest readings, the trips page no longer loads every point of a long drive, and the pages open fewer database connections.
- Fix: **the cards "Fuel stations nearby" and "Charging stations nearby" are now called "Fuel stations" and "Charging stations"**, so the sort tabs (Distance / Power / Price) sit at the top right in every variant - symbol and word on wide screens, the symbol alone on a phone.

## 0.7.7 Beta
- Fix: **a big picture of the car is scaled down before it is sent** - a picture of 15 MB or more no longer takes minutes to upload: the browser first scales it to 1920 px on the longest side (a PNG stays a PNG, transparency is kept), and the server does the same when the browser could not; a PNG up to 40 MB is accepted now (before: 10 MB).
- Fix: **photos of a receipt, an odometer or a registration certificate are scaled down before they are read** - a picture over 12 MB was refused by the server because the scaling in the browser never ran; now it does, and the text is read as well as before.

## 0.7.6 Beta
- Fix: **the sign to change the car is back on every page** - in the browser, in Home Assistant and in an installed app of all cars; only the app of one car (started at `/app/<car>`) hides it. The car card in More no longer breaks *Vehicle passport* into two lines.
- New: **Coding - import a log of a diagnostic program** - put a scan or a change log into one window; Car Assistant sees by itself what it is, shows what it found and writes it - control units, sub-units, readings and history - only after a check, in one run (all or nothing). A log it does not know yet comes with a prepared note for the project. More on every control unit: serial number, data set, shop code, read on; new pages *Sub-units* and *Readings* (package *Coding* 7, offered by the standard source).
- Improvement: **tidier forms on the pages of integrations** - fields can be grouped (`group`, `group_icon` in the `plugin.json`); every group is a small window, never more than two columns wide (one on a small phone). The search boxes on the Coding pages are gone.

## 0.7.5 Beta
- Fix: **the lists on the dashboard (messages of the car, due jobs) on a phone** - a status chip beside a row no longer squeezes its text so that words broke apart; the chip moves under the text when the tile is narrow. Widget titles break at syllables instead of in the middle of a word.
- Fix: **the devices of the notifications** (Settings -> User) - the list says whose device it is (*iPhone Anna*): a browser cannot tell the name its device carries, so the name of the person is added.

## 0.7.4 Beta
- Fix: **Files on a narrow phone screen** - the buttons of the header stay on one line (a folder is dropped onto the page; the extra button for choosing one is gone).
- Improvement: **uploads are more robust** - several files at once, also with the same name, all arrive (the second one becomes *name (2)*); a file that is refused after it came in, or an upload that is cut off, leaves nothing behind.
- Improvement: **faster lists of pictures** - the small pictures of the Files are made from a fraction of the photo and kept by the browser; a picture that cannot be read is not tried again and again.
- Improvement: **backups with many files** are built on the disk piece by piece and sent from there, so the app stays light while a big backup is made or restored; a system backup that a restore could not read any more is refused with a hint.
- Improvement: **smoother pages** - restoring a backup, importing a manual, reading the sources, looking for an update, the test message, a button of a plugin and the Home Assistant buttons no longer hold up the other pages while they work; styles, scripts, designs and fonts are kept by the browser until they change, and downloads that are packed already are not packed twice.

## 0.7.3 Beta
- **Files: one folder for everything of your car.** Papers, photos, texts, the logs of a diagnostic tool: put anything in folders of your own, from a computer or a phone, and open it right in the app. The old page Documents moved into it.
- New: **Files** - a tab of the *Documents* entry, next to the manual. Any kind of file in folders you make yourself: upload (also several at once, also whole folders dragged onto the page), rename, move (also by dragging), delete, download one file or a folder, or tick rows and download them as a **zip** (made while it is sent, so even gigabytes work). Always sorted by name, folders first. Files belong to the car: everyone who may open the car sees the same files.
- New: **a file opens in the app** - pictures (also the HEIC photos of an iPhone where the browser can show them), PDF, plain text (logs and CSV files, also in the Windows code page of diagnostic tools), video and sound, with its own **Download** button, *Open in a new tab* and arrows to the next file. Nobody is sent out of the app. A file is never run: a web page or any other kind is only ever a download.
- New: **upload from a phone is easy** - the upload button offers the photo library, *Take Photo* and the Files app; a **camera button** takes a photo and puts it in the folder you have open, named with the day and the time.
- Change: **the page Documents is gone - its files moved into the folder *Documents* of the Files** at the update (a paper with a title of its own keeps it as the name of its file). The invoices stay a function of their own (*Costs -> Invoices*), their files are in the folder *Documents*, too. Dates and notes of the other papers stay in the database but are not shown any more. The switch and the place in the bar of the old page are carried over.
- Change: **the backup of a car takes the files with it** (new backup format 3; older backups still restore, their papers come back as files of the folder *Documents*), and a switch *Include the files* leaves them out for a small backup. A restore of a backup without files never touches the files that are there.
- Fix: **in Integrations, tab Navigation, the switch of a page that a plugin shows no longer ends in an error page** - it asked for a plugin without a number; now it switches the plugin like the Plugins page does.
- Just for fun: somewhere in the app a typical Grand Theft Auto design is hidden - like an Easter egg :)

## 0.7.2 Beta
- **The old Home Assistant card makes room for the plugin, clickable windows light up, brighter colours, a logo in the colours of your design.** The card of four entities in the Car tab is gone - the Home Assistant plugin does it - and what you had entered moves with you. None of your entries is changed.
- Removed: **the card *Home Assistant entities* of the Car tab (odometer, tank level, range, position).** The *Home Assistant* plugin does the same - and more - with a live connection: install it for the car (*Plugins → Add*) and choose the same four entities there; it is the same list of fields, almost the same screen. **Nothing is lost:** when the update runs, a car that already has the plugin gets its old entities as bindings of the plugin (what the plugin already has stays); any other car shows a note on its Car tab, once, with the old entities, so you can enter them in the plugin (*Got it* removes the note). The old values are cleared in the database. Readings made by the old card can now be edited.
- Change: ***Read again* (System, sensors card) makes every Home Assistant plugin read its entities again, now** - the plugin reads by itself all the time; the button only asks for a reading at once.
- New: **clickable windows light up under the pointer** - one look for every card, record, trip and widget: lighter on dark designs, a little greyer with a visible contour on light ones.
- Change: **the colour choices of the design are the colours of the rainbow** - bright, in one row as wide as the brightness bar, and every part of the picker sits on the same lines and the same distances (the grey one is gone).
- Change: **the animated logo of the About page and the sign-in takes the colours of the design** (the dark tile and the moving lines stay; the frame and the lines use the colour of the design and its partner), and the frame of the logo in the side bar is made of the same colours as the app icon.
- Fix: **the home-screen icon of the iPhone has a frame of one thickness all round** - it is drawn as a full square and the phone cuts the corners, so the frame no longer vanishes in the curves. (Put the icon on the home screen again to see it.)
- Change: **the More list has no small grey hint texts any more and is a little narrower** - the page gets the room.
- Fix: **the web app card no longer offers the Home Assistant panel address** - a home-screen icon made from it opens Home Assistant itself, not the app (0.7.1 showed it as if it worked). A home-screen app per car needs an address of your own.
- Fix: **switching the design in the settings works live again and is calm:** *Like the system* follows the design that is really shown, the same design does not flash, and a page you move to afterwards does not keep the old colours.

## 0.7.1 Beta
- **Plug-in hybrids and cars with two energies, a calmer Charging page, a safer outside address.** A plug-in hybrid (or a range extender, or petrol plus gas) has a tab for each energy on the fuel page, a third demo car shows it, the Charging page is one search, one card of figures and one list, a saved address of Home Assistant itself is taken out of the settings, and the windows of the everyday pages stand evenly spaced. None of your entries is changed.
- New: **cars with two energies.** In the vehicle data (and in the guide at the first start) you choose the first energy and then a *second energy*; the second row offers only what the first one allows - petrol or diesel plus gas or plus electricity (a plug-in hybrid), gas plus petrol, an electric car plus petrol (a range extender). *Hybrid* is no longer a first energy (a car entered as *Hybrid* before keeps it). A new car asks for the basics only; the rest is filled in at the vehicle passport. (Asked in the forum: a plug-in hybrid could not log both.)
- New: **the fuel page of such a car has a tab for each energy** - *Fuel* and *Charging* (the page is called *Fuel & charging* then): its own list, its own figures, its own form with the words and the unit of its energy (kWh or litres), its own search (fuel stations, or charging points with the plugs of the car) and the wallbox on the charging tab; a refuel or a charge the car noticed on its own lands on the tab of its energy. Saving, deleting and the search keep the tab open. A car with one energy has the page as before.
- New: **the second energy has its own signals and costs.** Home shows it as a bar under the first (the battery of a plug-in hybrid with the range on the battery alone; for a range extender the battery is the big figure), each energy is read from its own value, the vehicle data have warning levels for each, the notifications a message for each; the cost page has *Electricity* as a category of its own; a trip shows both consumptions (litres and kWh per 100 km); Home Assistant gets *Electric range* and *Electric consumption*.
- Plugin API (additions only, check `two-energies` in `features`): the fields `electric_range_km` and `consumption_kwh_100km`, `consumption_kwh_100km` in `trip-summary`, `energy` (`fuel` / `electric`) in `refuel`; in a car with two energies `fuel_level_pct` / `fuel_amount` are the fuel tank, `battery_pct` the battery.
- New: **a third demo car, a plug-in hybrid.** *Add vehicle → Just want to look around?* offers three tiles: *Combustion*, *Electric*, *Hybrid*. The hybrid comes with the app (no connection needed): petrol tank and battery, the two tabs, a history of fill-ups and charges, trips with both consumptions; the scenario player drives on the battery first and lets the engine take over. The demo cars link every charge to its entry.
- New: **a photo of the odometer for a new car.** The *Odometer* field of the form that adds a car (and of step 3 of the introduction) has the camera inside the field, like the dashboard; the photo is read on the server and never stored. Only where the server has text recognition.
- Change: **the Charging page.** The search comes first (*Charging stations nearby*), then ONE card of figures over ALL the charges (sessions, energy, cost, price, peak power, loss, time, consumption, cost per 100 km - like the card of the fill-ups) and ONE list: a charge the car saw shows its time, levels and power in its card. The entries of the fuel and charging lists show their details as small chips; the sort of the search has a word next to every symbol; the two tabs of the search place look like the light buttons until one is chosen.
- New: **the web app card says how to reach the app through Home Assistant alone** - the address of the panel to copy and put on the home screen, and what an own link needs. A new page, *The app on your phone and from outside*, goes through every way step by step (panel, own domain with a proxy, FRITZ!Box, tunnel, VPN).
- Change: **the address of Home Assistant itself is no address of the app.** It cannot be saved as the address for outside access any more (the field is called *Own address of the app*), and one that was saved earlier is taken out by the app when a page comes through the Home Assistant panel and it is exactly the address the panel was opened by (host and port) or an address of Home Assistant Cloud (`*.nabu.casa`); *Settings → System* tells you once. A web-app link on such an address led to Home Assistant (*App … does not exist*), not to the app.
- Change: **one distance between the windows of every page, and a rule for headings.** Every window now stands 14 px from the next one - the cards of a stack and of a grid (rows and columns), the notice tile, the tab bar, the Fuel / Charging tab, the cost report, the upload card of the invoices, the sources and the connections of the plugins (before there were 8, 10, 14, 16 and 20 px) - and windows in windows follow it too (the sub-windows of a card, the panel of a new entry, the edit form of a card, the cards of the equipment, the tiles of a tyre card and of the About page). A heading (*Today*, *Yesterday*, *Vehicle*, the groups of the More list) has double that above it (28 px) and half below it (7 px), the same above every one, so it is always clear which windows it belongs to. The whole design has ONE value for it, so it can be changed later in one place; only the widgets of the dashboard keep their own spacing. Every cell of the figures is a label and one value, so the rows are even.
- Change: **Sensors in Home Assistant: four bare symbols became four clear rows.** *Check and maintenance* is a fold with *Check Home Assistant*, *Send again*, *Read again* and *Rebuild sensors*: every row says what it does and has its own button with a word (the dangerous one in red), instead of four icons and a list of what they mean far above them.
- Change: **About: what is installed is ONE window** (a sub-window per car - with a header band like the settings - and one for the services of the app, an (i) on top instead of the label). **Security: the picture of the car and its words are one pair in the middle of the tile**, what is open and the state of the central locking in one row of chips under the words.
- Fix: **every page shows the number the app really has.** The About page, the System settings, the side bar and the foot of the plugin pages said the version of the source (0.7.0) - also in the Developer add-on; both add-ons hand their own version to the app now.
- Fix: **on the iPhone (the web app on the home screen) the dashboard had a gap of about 100 pt between the range and the tiles under it** - the status bar was counted twice.
- Change: **every button looks the same on every surface** - the round buttons in the page header were darker than the buttons in a card, the tabs of a bar lighter; a tab that is not chosen gets a faint tint under the mouse; the settings symbol is two gears; the energy tiles of the vehicle form stand as a row of two and a row of three.
- New: **the packages that come with the app have changelogs** - Coding, the Home Assistant plugin and the Demo connector, in English and German - so the update window of a package says what is new.
- Fix: **stopping the app also stops the services of its plugins** - they stayed behind as processes when the app was ended with a signal.
- Fix: **More → Vehicles: deleting, archiving or reactivating a car keeps you on the list** - it jumped to Home every time; now you go on with the next car.
- Fix: **a widget of Home that is one column of the grid no longer breaks its list into single letters** - the columns of the lists of messages and due jobs follow the width of the tile, not that of the screen (it showed in the full-screen web view).

## 0.7.0 Beta
- **A tidy-up of the everyday pages.** One button *Start route* opens the navigation app you choose, the personal settings are one window, electric cars keep their plugs in the passport, appointments go into your calendar, and many texts that were cut off on a phone are fixed. None of your entries is touched (one small migration: two plug fields).
- New: **appointments in your calendar, one by one.** A small calendar button on every appointment gives a `.ics` file with everything the app knows about it - the car with its plate, the kind, the day (an appointment that names only a month is the last day of it and the text says so), whether it is done, your notes and, with an external address saved, a link back - and two reminders (14 days and a day before, at 9:00). Apple Calendar, Google Calendar, Outlook and the like offer to add it; adding it again after a change updates the event (the same identity; the Developer app has its own, so the two never overwrite each other). The button exists only while *Appointments* is on.
- New (optional, off by default): **a calendar to subscribe to** (*Settings → System → Calendar to subscribe to*, administrators): the open appointments of all cars - or of one car - as ONE calendar that Apple Calendar, Google Calendar or Outlook subscribe to and refresh by themselves. A secret address (kept sealed, never in a backup without a passphrase; *New address* ends the old one, switching off ends it for good) that works through the external address saved under *Reachable from outside Home Assistant*, no sign-in; it answers only while a user exists and *Appointments* is on, and a car that switched the function off is not in it.
- Fix: **the files with all appointments of a car or of all cars left nothing out for a car that had switched Appointments off** - such a car is now left out (it was a way to the appointments of a function that was off). Every event has an end day now (an all-day event ends on the day after it), says what kind of appointment it is and keeps its identity in every file.
- Change: **Integrations & Modules follows the design of the first steps.** The list of functions is the list of rows you know from the introduction - a symbol chip, the name (a core function with its badge), a small line under it saying what it is for, the switch at the right end - instead of a symbol on every line; the integrations below it fold open as boxes, and the cars are a list like the one of *More*.
- Fix: **texts that were cut off on a phone.** The titles of the half tiles on Home (*KILOMETER…*) - they have no arrow on a phone any more, the tile is the link; the second appointment in the Appointments tile (its name was squeezed to one letter: it has a line of its own); the choices of the Region card and of the navigation (*Automatically*), the category of a trip and the kind of a counter or appointment (a pair of fields with a choice stands one under the other on a phone, a choice with long words has a row of its own); a page title takes up to three lines before it ends in dots (*Fahrzeug hinzufügen*); the lines of the cost list and the small lines of the analysis wrap.
- Change: German *TÜV / HU* is the short name of the inspection (the long one did not fit the choice on a small phone); the clock choice says *Automatically* (the clock below it shows the result).
- Change: **ONE page for the integrations of a car.** The page *Integrations & modules* - a switch for ALL cars at once, and the settings of integrations that *Settings → System* shows as well - is gone; its address leads to the page of the car in use, and the way back from a function that is off leads to the page of THAT car. What had been switched off for all cars is switched off in every car now (nothing a person sees changes; a car made later starts with everything on, like every car of the guide). The calendar to subscribe to exists while at least one car has *Appointments* on.
- Change: **a message card writes its sentence out** - no info symbol on each copy of the card (*Refuel noticed*, the invoices to book): the one sentence stands in plain text under the title.
- Change: **the Odometer tile** has no second word *Odometer* above the plate (its head says it), and the figure of the plate grows with a wide tile (small or wide under *Customise dashboard*).
- Fix: **a number or a word is never broken in the middle** - the day count of the Appointments tile stood as 1 over 4 in a narrow tile, *gefunden* as *gefunde / n* in a status tile; the page header puts three round actions under the title where the title does not fit beside them.
- Change: **faster and safer in the background.** A page opens a third fewer database connections (the remembered settings are dropped only after something was written); the check of the odometer readings for one that does not fit is one pass for a history in order and quick for a broken one (the heaviest page of the measuring run: 146 → 104 ms); every migration runs in ONE transaction, so one that fails half way leaves the database exactly as it was.
- Fix: **on an iPhone the check in the green ring of the Security page stood at the bottom of the ring** (and the small symbol in the middle of the plan ring was stretched): a rule made for the ring's picture reached the symbol inside it, and Safari stretched that symbol to the height of the ring - Chrome did not, so no test saw it. The rule now names the ring only; a test keeps every such rule that way.
- Fix: **small phones (360 and 375 px).** A page header with three round buttons (the manual, the map) stays on one line - the buttons are 36 px there; the energy choice of *Add vehicle* shows *Automatisch* whole; the heading *Expenses* of the report writes its count as part of its text, so that the count wraps instead of the word.
- Fix: **E-Control prices (Austria) were never shown.** The Austrian price source answered with prices, but the app took it for a source WITHOUT prices (it asks for one fuel at a time: one price field instead of a field per fuel), so the list showed stations only - no price, no open sign, no order by price. It is a price source now: price column, open sign, the cheapest marked. (A station for which E-Control has no price for your fuel shows a dash.)
- Fix: **a list of fuel stations without prices (OpenStreetMap) looked broken** - the name was squeezed into a narrow column (*Turmöl / Quick*, *Wien-…*) next to a wide empty space. The name has the whole row now.
- Change: **the charging station search looks like the fuel station search.** One compact row (power on the left like the price, name, address, then the plugs and the small tags free / fee / out of order on ONE line), the fastest charger that is not out of order marked green like the cheapest fuel station, and the two filters (power, plug) fit a phone - *All* instead of *Any power* / *Any plug*, nothing cut off at the edge of the card.
- Change: **name and slogan of the brand (About page, side bar, sign-in) stand as close together as in the original logo** - the gap was about two and a half times as big (the About page had a hidden extra 6 px).
- New: **the button *Start route* everywhere the app points at a place** (the station rows of fuel and charging, the position card of the car, the map). One light button, the same everywhere; it opens the navigation app of the person who looks. The whole row of a station is its target, as before, but now you can see the button. The three fixed links of the position card (Waze, Google, Apple) are gone, and the fuel rows no longer open OpenStreetMap.
- New: **your navigation app in the personal settings** (*Settings → User → Personal settings → Start route with*, all 12 services of the list; Google Maps until you choose; *Like the system* follows *Settings → System → Navigation*, which stays for everybody who has not chosen). Without a login it is one setting for the whole system, like the list size.
- Change: **the personal settings are ONE window** - *Personal settings* holds the start car, the design, the soft tap, the list size and the navigation app (it were three windows: *Choose the start page*, *Look & touch*, *Lists*). Shorter page, same settings.
- New: **the plugs of an electric car are in its passport** (*Energy*: AC plug Type 2 / Type 1 / NACS, fast-charging plug CCS / CHAdeMO / NACS). The charging search shows only the points that have one of them - the row of plug filters is gone; a line says which plugs are used and where to change them (without an entry the search shows every plug and says where to enter it).
- Fix: **the content moved up by a few pixels when you paged through the car tabs of the notifications** (Settings → User). The first line of every tab starts at the same height now.
- Change: **the vehicle passport asks only for the energy a car has** (*Energy*): an electric car has no tank in litres (battery capacity and the plugs instead), a petrol, diesel or gas car has no battery capacity and no plugs, a hybrid has tank and battery. The fields follow the fuel you choose, live.
- Change: **the sort symbols of the station search** are money (cheapest first) and a ruler (nearest first), not a fuel pump and a pin.

## 0.6.1 Beta
- Fix: **the km counters stay visible when a car had them on and the Trips off.** An older version gave the counters a switch of their own, and whoever used them for the tax year but never the logbook had the counters on and the Trips off. Read as “the counters follow the Trips”, their entries would have been on no page at all (nothing was lost, only hidden). Like the Workshop, the pair is now on while either of the two was on: such a car shows the Trips, with the counters as a tab.
- Fix: **deleting a car or a person leaves nothing behind.** The settings of a deleted car (the switches of its functions, its order of pages, its dashboard), the sealed tokens of a login that nobody used any more and the notification rows of a deleted person stayed in the database - and a new car that was given the number of a deleted one came with the switches of the old one. All of it goes along now; one small migration (74) takes away what older versions left - only rows that point at a car or a person that does not exist - and drops two tables nothing used and that were empty.
- Fix: **the Developer app and the released app no longer take each other's entities out of Home Assistant.** Both numbered their cars 1, 2, ... under the same MQTT names and removed what the other had put there. The Developer add-on has names of its own now (`carassistant_dev…`, its devices are called “… (Developer)”); the released app keeps exactly the names it always had.
- Fix: **no link leads to a function a car has switched off.** Tiles on Home, the first steps, the switcher of cars, the list of odometer readings and the cost list led to a page that was not there (a 404). The odometer tile opens the list of the readings.
- Fix: **the tile of the Security page follows the doors while the page is open:** it stayed green with “Front left door open” - the page took over the words and the picture, but not the colour. The same goes for every chip and card that changes its state.
- Change: **tyres.** What is mounted NOW cannot be missed: a band “Currently mounted · since …” in its card, the card framed in green and a sign behind the name of its season in the tab. The unit stands between Front and Rear, a season that has pressures but no set has the same card as a set (the coloured edge, the big symbol), and a label without a size has no empty head.
- Change: **calendar of the appointments.** A day lights up under the pointer, and an appointment that is opened puts the calendar on its day (its month, for one that names only the month).
- Change: **one distance everywhere.** Under the page header and under every tab bar the space is the one of the design (the tyres and the extra work had values of their own), and an empty state is as wide as its page. The hint on the Modifications is gone (the name says it); the footnote of the extra work says what the page really does and shows only where there are jobs. An explanation hangs beside its symbol on every page - the first steps on Home, *Book as* of an invoice, the introduction, the note under the navigation of *Integrations*, the Region card, the empty manual, the About page - and no line of text runs under the symbol in front of it, on a phone, a tablet or the web.
- Change: the switch of a job says **“Activate reminders”** (yes / no) - it said *Switch reminders on* in 0.6.0 and *No reminders* before.
- Change: **Home Assistant's own flag `stage`:** the released app says `stable` (the Beta stays our label in the version and the description), the Developer app says `experimental`, so Home Assistant shows its experimental notice on it.
- Change: **the list of odometer readings loads three months at a time** (was six): the first page of a car with hundreds of readings a month is about a third smaller and quicker; the next block still loads while you scroll.

## 0.6.0 Beta
**A bigger update than usual - and some things moved.** Please give it a few minutes: pages you knew under several names now live together, the first-start introduction is new, and nearly every page got the same distances, symbols and cards. We are sorry for the re-learning. Why we did it: in the choice of functions one page needed the other - Service, Extra work, Parts and Modifications make little sense without each other - so they are ONE topic now, the **Workshop**, with one title, one link and one switch (all or nothing); the same goes for the analysis, the km counters and the odometer readings, which belong to the **Trips**. None of your entries is touched (four small migrations; tested with made-up data that 0.5.48 itself created, also a big database, and with its backups) - what changes is where you find things, and a bar or More order you made yourself is reset once. If something is in your way, please tell us.

- Change: **the Workshop is one topic.** Service, Extra work, Parts and Modifications are four tabs under ONE title (*Workshop*, the toolbox as its symbol), ONE link (the bar item, or one line in More) and ONE switch - in the introduction, under *Integrations* and in the navigation editor: all or nothing. If you had hidden only some of the four before, all four show again after the update (they read as on while any of them was on); switch the Workshop off under *Integrations* if you do not need it. The Documents (the manual and the papers) are one switch in the same way.
- Change: **the Trips are a page of tabs:** *Trips*, *Analysis*, *Km counters* and *Odometer readings* - one group at a time, nothing folded away; the last 30 days are one slim bar and the search is a magnifier in the header. The odometer readings left the vehicle passport and live under the Trips (a car with the trips switched off keeps a page of its own for them). A reading and a trip say where they came from (by hand, plugin, GPX or CSV import); the old addresses (`/e/counters`, `/odometer`, ...) still lead to the right tab.
- Change: **one standard order of the pages, everywhere:** the bar holds Trips, Security, Map and Fuel (Charging for an electric car); More lists the Workshop, Tyres, Appointments, Costs and the Documents - the same in the introduction, under *Integrations*, in the bar and in More, with the same names. **A bar or More order you made yourself is reset once by this update** (then it is free to change again and stays as you leave it).
- Change: **the Security page, rebuilt:** the car from above is the list of the doors and windows (open ones red, the rest quiet); *Vehicle messages* and *Maintenance & appointments* are cards like those of the other pages, a list without an entry is a calm tile with a green ring, and the two dashboard widgets lead here. Days and minutes are written out everywhere ("in 25 days", "5 minutes ago"), a distance follows the language (1.234 km).
- New: **vehicle messages have a history,** like the fault memory of a diagnostic tool: since when a message is there, how often it came back, at which odometer reading, and its status - *Permanent*, *Sporadic*, *Pending* or *Stored* (gone again; the newest ten are shown); a fault code (`P0420`) is shown in capitals. **Plugin API (optional):** `warnings` may carry an object per code - text, status, count, first time, odometer reading, priority - announced as `warning-details` in `features`; the plain text works unchanged.
- New: **a status tile on top of a page:** *Extra work* opens with the due jobs (a ring, the headline, the list), *Security* with the car from above; a tile without a list has its content in the middle.
- Change: **the introduction (first start) is new:** five steps - *Welcome*, *Overview*, *Your car* (the basics only), *What do you want to use?* (everything on to begin with; at the bottom three extras - Home Assistant, Coding and the Additive - off until you switch them on: plugins and integrations that are downloaded as extras, fetched fresh from the public source when you continue; without a connection the copy that came with the app answers) and *Who may open Car Assistant?*. Its explanations are the standard info tile, and the first step of the finish page leads to the right page now.
- New: **a calendar on the Appointments page** (a month as a grid, today ringed, the appointments as dots or names, a tap on a day shows them) and **an overview of the Additive plan** (the round as a ring with what the next refuel needs).
- Change: **lists load ten cards at a time and keep loading** - also inside the frame of Home Assistant, where a list used to stop after every batch (you can choose 10 / 25 / 50 / 100; whoever had 5 now has 10).
- New: **a symbol for every job of the Workshop:** a chip in front of the title opens a grid of 118 symbols about the car, its parts, fluids, electrics and tools; *Automatic* lets the title decide as before. The switch of the form says *Switch reminders on* (yes / no), and the forms of an entry put the long texts - the part, the work done, the workshop, the shop, a place - on a row of their own.
- Change: **one look everywhere:** a symbol stands the same distance from its text on every page; an explanation is the one info tile, above a list of rows on the grid of the rows; an empty page is the same empty state (a page without a car shows the neutral car from the side; the map, off in the factory setting, says why and where to switch it on); lines run through the whole window; the About page, its closing card and the settings page of a plugin are tidied.
- Fix: **bi-fuel cars (petrol and LPG / CNG):** the additive plan and a count *after N refuels* count only the refuels of the first fuel, and the price chart and the tile of the last fill-up no longer mix the two fuels.
- Fix: **a backup (or a manual, a video) larger than 16 MiB can be uploaded through Home Assistant;** the back arrow sits in the middle of the header on every page; the smallest phones (320 px) show the first-car page and the station search without cutting them off; the cost view leads Back to More; Extra work, Parts and Modifications keep the Workshop item of the bar marked.
- New: **the demo cars carry every kind of data** (every live field, eight documents, fixed costs, a manual, photos, 40 trips with tracks), so *Just have a look* shows the whole app.
- Docs: **new pictures for every page, the design book and the design contract (EN / DE) with the new standing rules, and a tool that checks an update before a release** (`tools/upgrade_check.py`: the new code on a copy of the data of the released version - migrations, every page in both languages, the old addresses, the backups of the old version, the Plugin API).

## 0.5.48 Beta
- New: **scan the registration certificate.** The *Scan* button in the header of the vehicle form (a new car and the vehicle passport) opens a window that reads a photo or a PDF of the German registration certificate (part I, the “Fahrzeugschein”) on your own server - nothing goes online, the picture is thrown away, the name and address of the holder are never read - and fills in plate, make, model, type, first registration, HSN, TSN, VIN, body, fuel (gas as the second fuel), power, displacement, seats, permitted weight and colour. Only EMPTY fields are filled, and marked; where the certificate says something else the window names the fields and one button takes the values over; a yellow mark says only one reading found a value. The next inspection can be added as an appointment. On a phone the *Scan* and the *Save* in the page header are round icons, on a tablet and the web they carry their words.
- New: **Additive plan, rebuilt (the integration *Additive*, version 5).** You make the plan yourself: up to four additives (a name and an amount in ml or l) and up to 24 refuel stops, shown as tiles - the next stop is outlined, a tap on another one makes it the next refuel (the page asks first). The page has three windows - *Additives*, *Refuel stops*, *Reminder* - each with its own *Edit* and *Save*; the (i) at the top right opens a short *How it works*. After a refuel at which an additive was planned the plan asks *Was it added?* - on the Fuel page, on the plan page and in the widget: only a *Yes* moves it on, a *No* keeps it on that stop and it asks again. The history keeps the day, the time of the answer, the odometer and what was planned. Needs the manifest key `plan: {"editable": true, ...}` (docs/integrations.md); version 5 comes with the standard source and shows as an update.
- New: **a widget on Home for the plan, and a message of its own.** The widget is wide, stands first until you move it, and shows only while it has something to say - the question (with *Yes* / *No* right in it), an additive to have ready when the range is under the limit, or - range low - *nothing to add*; while you arrange Home it is a dashed place so you can move it. *Settings → User → Notifications* has the switch *Refuel plan* with a range of its own per person and car (like the low tank; empty = the range of the plan, 0 = as soon as an additive is next): the question is told again every few days until you answered it, the heads-up once for each refuel.
- Change: **the settings page of an integration shows only its settings.** The cards *Log*, *Bottom bar* and *Uninstall* are gone for an integration without code (nothing runs, so there is no log; the bar is ordered under *Manage navigation*; it is uninstalled on its card in the list). Plugins keep all three.
- Change: **a title in a tile of the dashboard breaks its lines at the gaps only** - a word breaks inside only when it is wider than the tile itself (no more “Clea-/ner”).
- Fix: **no `ERROR: ... Service not enabled` line at every start** when no MQTT broker is installed (the add-on asks the Supervisor quietly).
- Fix: **an ignition entity that flickers** (a Bluetooth connection that drops for a moment) no longer cuts a drive into several trips: *off* has to last 90 seconds before the drive ends.
- Change: **wording:** Home Assistant says *apps* now - the texts of the app and the install notes say so.

## 0.5.47 Beta
- New: **the wallbox on the Charging page.** An electric car that charges at a wallbox (or just says it charges) gets a card: the battery as a ring with the target as a mark, the power in kW against what the wallbox may give, the figures of the charge (energy, time, cost, what reached the battery, the end), the curve of the power and a note for what is going on - plugged in, waiting, charging, finished, no car, fault. Only what is known is drawn. Home has a tile for it (a widget like any other). The page reads the card again while the values change.
- New: **Home Assistant plugin: group *Wallbox*.** State, energy and duration of the charge, voltage, current, phases, temperature, counter, current limit, mode and fault of a wallbox - sensors, helpers (`input_select`, `input_number`, `input_boolean`) and binary sensors. The usual words of OCPP, go-e and Easee wallboxes are understood; the words of your own wallbox can be named per state.
- New: **a charge at a wallbox that counts its energy is booked with the exact kWh** - and, with a home price, its cost - instead of an entry that waits for a bill. The power of the charge is kept as a curve for two weeks.
- New: **the wallbox can be controlled from its card:** pause and resume, charge now, acknowledge a fault, the current limit (by one step) and the mode - through the entities the administrator bound in the Home Assistant plugin, only by a person pressing a button, only for administrators; every command leaves a line in the log of the plugin.
- New: **the update window shows how far the update is.** *Update now* stays on the page; a bar with the step it is in (reading the new version, loading the package with the megabytes that have come, checking and unpacking, saving, starting) takes the place of the buttons, then the page is read again with its message. It shows what the update really does, never goes back, reaches 100 % only when the update is done, turns red when it fails, and the window cannot be closed while it works.
- Fix: **Home Assistant plugin: a change right after saving the settings is no longer missed.** A change of an entity in the first second or two after the plugin was saved (before its live connection followed the entity) arrived only at the next safety-net reading, minutes later; now the readers look at everything afresh as soon as the connection follows an entity. Found with a real Home Assistant.
- Fix: **Trips from a tracker: a position seen hours ago is no start of a drive - unless the first report comes from near it.** After a night without reports or a restart of the app, the first report was joined to the old position even when it was far away: the trip got a line of many kilometres and began at the old time. Now the old position is the start only when the first report is within 3 km of it (a tracker that reports only when it moves says nothing while the car stands, so the first leg of every drive would be missing otherwise); the start time is then a guess from the distance. A farther report is only the place the next one is compared with.
- New: **Home Assistant plugin: drives the app missed are caught up.** When a report of the tracker comes more than ten minutes after the last one the app saw (the app was off or being updated, Home Assistant could not be reached, the live connection was away), the app reads what the recorder of Home Assistant kept of the tracker (and of the ignition entity) in between - up to 48 hours - and records the drives from it by the same rules as a live report; nothing is stored twice, and a history that is not there yet (Home Assistant has just started) is asked for again for ten minutes. Only for a car whose drives were recorded before - binding a tracker never imports the past.
- New: **Home Assistant plugin: the page and the log say why a moving tracker makes no drive.** A line under the tracker row says whether the drives are recorded or what is in the way (the option *Record trips* is off - it is by default -, the Trips module is off, waiting for the ignition, the car moves but the ignition entity says off, the tracker reports less often than every ten minutes, inexact fixes); the log names the same after the same thing three times in a row. Somebody walking with a phone is not taken for a car, and a jump of more than 540 km/h between two reports (a bad fix) breaks the route instead of drawing a line.
- Fix: **Home Assistant plugin: an odometer reading held back by a figure that was typed with a digit too many counts again as soon as that entry is corrected** (at the next reading, with the live connection too). Before, it was never offered again and the odometer stayed where it was until the car drove on.
- Fix: **Home Assistant plugin: an odometer typed into a text helper with a thousands separator (`86.010`, `86,010`, `86 010`) is read as 86 010 kilometres** instead of 86 and a bit - only for text entities, a number entity never says it that way.
- New: **the list of entities to choose from knows more about an entity**: the state class (an odometer only grows - `total_increasing` -, a range does not), the words of its name (odometer, mileage, Kilometerstand point to it; trip, service, remaining speak against it) and the source of a tracker (GPS first, a router last).
- New: **documentation *Getting the odometer and the trips right*** (page of the Home Assistant plugin): what each entity has to deliver, how a drive is made, the usual mistakes with reason and remedy, recipes (a helper, the ignition from the Bluetooth connection or the activity of a phone, asking an iPhone for its location while the car runs).
- New: **tests against a real Home Assistant** (`tools/real_ha.py`, `tests/test_real_ha.py`, optional, for developers): the odometer (helpers, miles, template sensors, unavailable states, a figure typed higher and then corrected) and trips (tracker, person, ignition, inexact fix, a drive read from the recorder afterwards) with real helpers; the made-up Home Assistant of the tests keeps a history as well.
- Fix: a page that reads itself again (Home, Security, the wallbox card) no longer ends up with parts of the old and parts of the new state when several parts change at once, and words between elements (an icon and its label) are updated, too.

## 0.5.46 Beta
- **Update window for integrations and plugins:** tap *Update available* (or *Update*) on a tile and a window opens, like the update of Home Assistant: the installed and the available version, where the update comes from, **What's new** - the changelog of the package, scrolling inside the window - and *Cancel* / *Update now*. Nothing is read before the window opens and nothing updates on its own; a package without a changelog says so, and when the source cannot be reached the update stays possible.
- **A changelog for your package:** put a `CHANGELOG.md` (and a `CHANGELOG.<language>.md`) next to the `plugin.json`, in sections per version - the window shows only what is newer than the installed version, links and HTML show as text. `check_plugin.py` and `check_source.py` give hints; see *Sources*.

## 0.5.45 Beta
- **Every function explained at the first start** - step 3 (*What does this car need?*) says in one short sentence under every function what it is and what you get, and that you can take one function or all of them; the same lines show under *More → Integrations*, and an electric car reads the charging words. The first page of the project on GitHub is simpler and says the same: *use as much - or as little - as you need*, with a table of needs, three pictures and the documentation pages folded away; *Fuel* and *Charging* are named as one function. The page of the add-on in Home Assistant says it too.
- **Readable colours for everyone** - the dim grey of hints, counts and labels, the green / amber / red of the light design, the labels of the tab bar and the engraved VIN on the light design now reach 4.5 : 1 (WCAG AA); the design contract demands that of every design from now on. The accent as text (error lines, the On / Yes of a switch) takes its readable variant. Finished entries (for example a done appointment) stay faded, but their second line and their badge keep a readable contrast: the second line takes the full text colour, the *Done* badge is neutral instead of green.
- **A clean outline for screen readers, keyboard access to the file buttons** - month groups, analysis sections and card titles that stand directly under the page title are level-2 headings (the look of the pages is unchanged); buttons that choose a file (imports, icon, package) can be reached and used with the keyboard and show a focus ring.
- **Safer CSV files** - in the export of trips a place, a category or a purpose that starts with `=`, `+`, `-` or `@` is written as text, so a spreadsheet never takes it for a formula (the export of fill-ups did this already); in the imports a column number that is not a plain number is taken for *no column* instead of ending in an error page.
- **The odometer box** that is turned over to type a reading no longer lets the text below show through it.
- **Documentation** - new pictures of the Charging page of an electric car, of the Coding editor and of the first-start step (made-up data); the documentation website is built with Zensical, the successor of Material for MkDocs.

## 0.5.44 Beta
- **Trips from a Home Assistant tracker** - on the settings page of the Home Assistant plugin, the position row has a new option *Record trips from this tracker* (off until you switch it on): every move of the tracker becomes a point of the route and a drive that is over becomes a trip in the trip log, with route, distance and times. A parked tracker that jitters makes no points (a point only when the car is 40 m from the last one), nothing is kept while an ignition entity says off, and an inexact fix is ignored. How fine the route is depends on how often the tracker reports.
- **Import trips from a CSV file** - *Trips* → *Export / import* → *Import CSV* brings in the trips of a logbook app, a spreadsheet or an export of this app in three steps like the import of fill-ups (*File*, *Columns*, *Import*): Car Assistant guesses which column is the date, the times, the places, the odometer readings, the distance, the category (in English or German) and the purpose; a date and a distance - or both odometer readings - are needed; trips that are in the log already are skipped, so the same file twice adds nothing. The button of the GPX import now says *Import GPX*.
- **Small corrections in the texts and the pages** - found by a spell check of every English and German text and by looking at the pages: *Hard brakings* is now *Hard brakes* (German: *Starke Bremsungen*), the German button of a plugin's log page says *Protokoll* like everywhere else (and *Protokollzeilen* instead of *Log-Zeilen*), *dunkle Designs* instead of *Themes*, *Trackpunkte* instead of *Spurpunkte*, *Tankungen* instead of *Tankstopps*, the missing *the* before Dashboard in two hints, the navigation bar is announced in the language of the app, the description of Trips and Fuel in the list of functions is up to date, and on the page of a package the note after a list of field names stands on a line of its own.

## 0.5.43 Beta
- **The odometer from a Home Assistant plugin (or a connector) is shown as the car's** - the dashboard shows the figure as reported by the car, like for any other plugin, instead of offering it for typing (these plugins have no key, so the check did not find them). A reading of Home Assistant that is lower than the highest known odometer (for example a fill-up typed with a higher figure) is no longer dropped silently: the log of the plugin says so once, and the help under the odometer row mentions it.
- **The log of the add-on in Home Assistant is clean and complete at every level** - the default is now `warning` (errors and warnings; an app that was saved earlier keeps its level), the same warning is written once in five minutes, `info` adds what the app does (start, a database that moved on, the live connection, sources, the look for a newer version, backups, the lines the app writes for plugins) and `debug` adds one line for every page request and every delivery of values - never a value, a token, a name or a query. New documentation page *The logs*.

## 0.5.42 Beta
- **Import fill-ups from a CSV file (Fuelio and others)** - on the fuel page the arrows at the top right (*Export and import*) offer *Import CSV*: three steps like the set-up of a plugin - *File* (choose the CSV of the other app; in Fuelio: Export, CSV), *Columns* (Car Assistant guesses from the names which column is the date, the amount, the odometer, the prices, the full-tank flag, the station and the notes - a Fuelio file is set up completely - and you correct it; an example value stands beside every choice; *Date* and *Amount* are needed; the units of the file - kilometres or miles, litres or gallons - and the order of the date can be chosen) and *Import* (what is ready, what is skipped because it is in the log already, which rows could not be read; the first rows as they will be saved). Nothing is written before the last button; the same file twice adds nothing. Files with several tables (Fuelio), other delimiters, decimal commas, thousands separators and old Windows files are understood; the file is read on the server, kept for two hours at most and deleted when the rows are written. The CSV export of the fill-ups now writes a text that starts with = + - or @ as a text, so that the notes of an imported file cannot run as a formula in a spreadsheet.

## 0.5.41 Beta
- **The currency in the labels of money fields** - the *Total price* of a fill-up and the *cost* of a service, a modification, a part and a fixed cost now say what they are counted in - *Total price (€)* or the currency chosen under *Settings → System → Region* - like the amount and the price per unit already named their units.
- **A receipt whose station is read badly** - the town of the station is checked against the places the app already brings for the names of trips (offline, nothing is sent): a word that is no place (a misreading such as *Geshe*) stays out, a place read a letter off is corrected (*Friedrichshafcn* becomes *Friedrichshafen*), a word that stands on two lines of the address is kept. When only the brand could be read, other views of the photo are tried for the town first, and then the note under the buttons says *The station could only be read in part - please complete it.* A photo that the browser had saved again with less quality no longer loses the town so easily, and a first line that is only the name of a person (the one who runs the station) is no longer taken for the station.

## 0.5.40 Beta
- **Two layout slips on the fuel page, found by a picture** - the *Cancel* button in the form of a new fill-up was as wide as the whole bar and pushed the row out of the card to the left (worst on a phone); a light button in any form bar is now as wide as its word. The fuel settings (the cog) no longer grow wider than their card on a phone, the line between two price sources runs through the whole window, and the link to a provider's key page has its own line (*Get a key* - the old text always said tankerkoenig.de, also under Open Charge Map). On the narrowest phone *Cancel* keeps only its cross there (it has its name for screen readers), and the German coffee button on the About page is shorter (*Kaffee spendieren*): it was wider than its card. The page check now opens the panels of a new entry and measures that every button lies inside its box.
- **Documentation pictures renewed** - all 71 changed screenshots in English and German show the current app (tabs of the cost and service pages, message card, receipt cards, Help and GitHub in the side bar); new pictures and a section for *Invoices*, the texts of the fuel, cost and service sections follow.

## 0.5.39 Beta
- **Invoices** - a third tab *Invoices* on the cost page: *Photograph* an invoice or *Upload* a PDF, a picture or a scan (up to 10 files at once). Car Assistant reads it on this server - nothing is sent anywhere - from the text of the PDF or by text recognition (Tesseract) for a photo or a scan, German and English: date, total, sender, invoice number, odometer and what it looks like (service, parts, modification, fixed cost, refuel). Net + VAT = total is checked (a tick); a total that was only guessed says so; an estimate, a delivery note or a reminder is marked. *Check and book* opens the ordinary form of that kind of entry, filled in - nothing is booked before you save; the entry then points back at its invoice (new columns on `documents`, migration 66; kept in the backup of the car, links follow the new numbers on a restore; deleting the entry frees the invoice again). The same file twice is noticed; the cost overview says how many invoices wait to be booked. An invoice is a document of the category *Invoice* (also on the Documents page); the file is shown with its own type, never from its content.
- **Pages that belong together are one entry with tabs** - *Costs* (overview, fixed costs, invoices), *Service & parts* (service, extra work, parts, modifications) and *Documents & manual*: one line in *More* each, a bar of tabs with a symbol on every page of the bundle (on a phone only the open tab shows its name). A function that is switched off leaves the tabs; with one page left the page stands alone.
- **A refuel the car noticed can be completed in one go** - the card *Refuel noticed* on the fuel page opens the entry itself (it used to jump to the list and leave the entry shut). At the top of the form of every fill-up, new or existing, stand two buttons: *Scan* (the camera) on the left and *Load file* (a photo from the library, or a PDF receipt) on the right; the fields are filled in and marked, the odometer the car gave stays, nothing is saved before *Save*. The entry opens in its card like every other list (close, delete, save - the old second *Edit* button is gone). The reminder ends when the entry is saved, after three trips or after three days. A refuel the car noticed no longer writes a code (`auto:tank:+78%:...`) into the notes: the mark has its own columns (migration 67; entries from before and from older backups are moved), and an empty amount or price is empty, not `None`, in every edit form. The rough amount from the tank size is a hint in the amount field. The receipt reader calculates a price per litre that blurred from amount and total (and says so), drops a misread town and reads PDF receipts.
- **A fill-up is a till receipt, a notice is one card** - a fill-up looks like a purchase on *Parts* (date and station on top, the amount and its price in a line, the details below); the notice of a refuel to complete (and the three notices of the invoices) is one *message card* with the head of the station search - symbol, title, the date small, one sentence, the button bottom right. Both looks are written down in the design book (chapters 4d and 4e) and guarded by tests.
- **Messages lead to the thing they are about** - a tap on *Refuel noticed* opens that entry's card, one trip opens that trip, a door or car warning the status page, a low tank the fuel page; a web push carries the path of the app itself (it used to need a saved address, and without one every tap opened the start page), and the service worker takes the open window there or opens the page. The text of the refuel message says what to do: *Tap to scan the receipt.*
- **The same space above and below a message card** - *Refuel noticed* (and the invoice cards) stood 20 px under the notice tile but only 14 px above the next card; now both are 20 px. The pages are measured for it from now on: two blocks one under the other stand 14, 16 or 20 px apart and no other distance (an 18 px and a 22 px gap on the invoice page and the dashboard were found and fixed).
- **The documentation as a website** - <https://matze89x.github.io/ha-car-assistant/> (GitHub Pages): a menu, a search and a language switch (English / German), made from the very same pages in `docs/` - nothing is written twice. At the bottom left of the side bar, next to the version number, stand *Help* (it opens the website in the language of the app: German pages for German, English for every other language) and *GitHub* (the project) - plain links, nothing is fetched; the About page opens the same website, and the start page, the add-on page and the documentation index (now complete, with *Where do I start?*) link it. A change of the pages on `main` publishes the site by itself; a pull request only builds it, so a broken link is found before the merge. The pages were made readable for the site's Markdown reader too (lists, links to files outside the pages as full addresses), and tests keep it so.
- Home Assistant plugin: four recipes for special cases (the tank in litres, one wallbox for two cars, two sources for one value, a number with its unit in the text) in the docs - Home Assistant's own templates do the thinking.

## 0.5.38 Beta
- **Fixed costs** - a second tab *Fixed costs* on the cost page (vehicle tax, insurance, parking, membership, toll sticker, anything paid again and again or once): type, amount per payment, yearly / half-yearly / quarterly / monthly / once, first due date, optional end. The cost page counts every payment on the day it is due (never in advance) as a fifth category next to fuel, service, modifications and parts - in the chart, the share bar, the list (one line per payment) and the figures per period and per 100 km; it is part of the car's backup, MCP (`get_costs`) and the Home Assistant yearly cost sensor. New table (migration 65). The cost page has two tabs with symbols, Overview and Fixed costs, and the fixed costs have no entry of their own in the *More* list.
- **The update number in the header is right** - it counts only what really needs an update (a package that is not installed on a car no longer counts), its tooltip names the packages and the cars, it links to the page that lists them, and it follows an update at once (before, the old count stayed for up to a minute).
- **Trips** - a square lighter box showed behind the round corners of a trip card (and the grey tap flash of a phone was square): fixed; the hairline above the buttons of a card now runs from edge to edge, and the space below an opened trip is the card's padding. The page checker now looks for this kind of slip on every page (a thing with a background that fills a corner of a rounded box must have the same corners) and also visits the trips and fuel pages.
- **Clean-up** - unused code (three functions, the old umbrella sections) and 36 unused texts removed.

## 0.5.37 Beta
- **Home Assistant plugin: entities of Home Assistant as car values, per car, live** - a new plugin (offered under *Add* from the standard source) brings entities of your Home Assistant into a car, for each car on its own: 44 interfaces of the Plugin API in 8 groups (odometer, fuel, range, battery, charging, lock, doors / windows / lights, position, tyres, temperatures, service, warnings) can each be bound to one entity. Only the administrator chooses; the package never names an entity and never sees the token. The list to choose from is searched like in Home Assistant (name, id, device, area) and ranked by kind, device class and unit. Units are converted (miles, psi, °F, W, mpg ...), a yes / no is read by the kind of entity (lock, door sensor, cover, climate, status text), a date becomes the days until then, `measured_at` comes from Home Assistant and only what changed is sent. Changes arrive live through a WebSocket connection to Home Assistant (new library `websocket-client`): it is watched and rebuilt with growing waits, and while it is down the plugin asks every *Look at least every* seconds. The choices travel in the backup of the car (new tables `ha_bindings` and `field_claims`, migration 64). **Tried so far only against a made-up Home Assistant** (`tools/fake_ha.py`) - please tell what a real one does (docs/home-assistant.md).
- **One interface, one plugin** - an interface that a plugin takes (by saving its bindings, or by `claims` in its `plugin.json`) is filled only by that plugin on that car; every other source - another plugin, a connector, the older Home Assistant fields of the vehicle form - is told `ignored (taken by <plugin>)`. A plugin whose interface another one holds is installed off and cannot be switched on until that is settled; nothing is forced on a plugin that does not ask.
- **Two sources of one field: the newer measurement wins** - a value sent with a `measured_at` older than the stored one no longer replaces it (before, the older value overwrote the newer one and only the time stayed).
- **A restored car sets itself up** - the question page of a restore lists the packages the car had that are missing here; with *Fetch and set up the packages* Car Assistant adds the missing sources (a private one with its key from the backup's passphrase block), installs the packages, switches on what was running and approves a service again only when the package is byte for byte the one approved before. Everything else waits for your approval (docs/backup.md).
- **Backups: secrets with a passphrase, more of a car, old files stay restorable** - a backup holds no secret unless you type a passphrase; then the kept tokens, passwords of plugins, access keys of sources and access codes travel in one encrypted block (`secrets.enc`) and come back, also on another system. The backup of a car now also holds its charging sessions, trip summaries, events, positions and signals, every setting of the car (the price of electricity at home was missing) and where each plugin came from. Every older backup format stays restorable: golden files of each format are restored by the tests (docs/backup.md).
- **GitHub sources without the limit of 60 an hour** - a public GitHub source is read from raw.githubusercontent.com instead of the API (no quota); every file is kept with its ETag, so *Update list* again costs nothing, and when GitHub does not answer the list shows what was known and says so. The standard source (its packages and the demo cars) now comes with the app: a fresh start and *Just have a look* need no connection (docs/sources.md).
- **Logging in from a plugin** - for plugin authors: a `check` step may ask for a one-time code (SMS, e-mail, authenticator app) that goes to the service with that check and is never stored; a step of type `oauth` lets the person log in at the provider's own page (code exchange with PKCE, sealed tokens, renewal before they end; the plugin asks `GET /api/v1/vehicles/<id>/connection` for the current one and never sees a password, a code or a refresh token); `"grant": "device"` shows a code to type at the provider and goes on by itself, also behind Home Assistant. An expired login shows *Log in again* on the step and on the tile of the plugin. On a second car the page offers the login of a car that already has one: both installs share ONE connection, settings, data and plugin tokens stay per car. Only https, public addresses, no redirects, limits for size and time.
- **Commands to the car** - a button of a plugin may carry a `command` of a standard vocabulary (lock, unlock, climate on / off, charge start / stop, flash lights, honk, open trunk, close windows, wake). The ones that cannot be taken back lightly (unlock, climate on, open trunk) are asked by the server, every command leaves a line in the plugin's log, at most 6 a minute for one car. Nothing is sent on its own: always a person pressing a button.
- **Connectors without code** - a plugin without a service may describe where its values come from: https addresses to fetch (GET, JSON back) and a map from places in the answers to the fields of the Plugin API. Car Assistant fetches itself (every 60 s up to a day) and stores what the map finds through the same intake as a delivery. The host is written out in the package, a public address only (checked at every use), no redirect, 256 kB and 15 s, nothing of the package is run. A failing connector slows down and says why in the plugin's log; the package page names the hosts before installing.
- **Easier start for authors of plugins and integrations** - a new page *Start here* walks from nothing to a package running in a real Car Assistant on your computer; `tools/new_plugin.py` makes the folder (an integration, a plugin with a service and a login, or a plugin without a service); `tools/plugin_dev.py` runs it in a temporary Car Assistant with the service already approved, shows the log and every call to the Plugin API and starts again when you save; a one-file helper library (`docs/examples/sdk/carassistant_sdk.py`) goes into every new plugin. `tools/check_plugin.py` names a mistyped `kind` (`"integraton"` made a plugin silently) and knows `bridge` and `claims`.
- **A plugin service no longer meets a closed door when it starts** - services start only once the app answers on its port, so the first call to the Plugin API no longer fails (it used to cost a whole polling interval).
- **Trips page: two folded windows** - the trip analysis stays closed until you open it (its header says for example *90 days · 14 trips · 300 km*) and the km counters are ONE window with the plus at the right of its header; its explanation is rewritten with examples (leasing or insurance year, tax year, business use, a holiday trip). An address ending in `#analysis` / `#counters` opens that window; a failed save of a counter keeps what was typed.

## 0.5.36 Beta
- **Coding: groups of bits** - a group now joins its rows in the bit table (*Bit 1+2*, one note in the middle of its rows, no line inside the block); a byte can hold several groups; the group's value as a number and *Dissolve* stand in the block. The column *Old* is called *Factory*, *New = original* is *New = factory*. Opening a unit chooses its first byte. *New = factory* only puts the factory value into the field - nothing is saved before *Save*. *Save* and *Reset* stand with their words at the bottom right of the unit, a line says *Not saved yet*.
- **Times written out** - *1 hour ago*, *3 hours ago*, *1 day ago*, *5 days ago* (one and many forms) instead of *3 h ago* / *1 d ago*; on its own above the car with a capital letter. Language files without the new keys keep the short forms.
- **Dashboard charts** - the lines under *Fuel* and *Average consumption* say only what they show (*Price per L: 2.189 €*, *Per fill-up: 5.6–7.4*), without *last 7 fill-ups*.
- **Link a package without a source** - when a source offers exactly the same version of a package that was installed without one (for example from a file), its card shows *Link to source* and a line; it only links, nothing is downloaded or changed, and the next updates come from that source.
- **For plugin authors: a service that reads the files of its package, and hidden files** - `"service": {"files": "read"}` gives the service `CA_FILES_DIR`, a read-only folder with exactly the `files` of the package (part of the approval, listed with checksums on the approval page); `files[].hidden: true` keeps a file out of the downloads and the lists (it stays on the approval page and readable by such a service). Both optional; packages without them are unchanged (docs/plugins.md).
- **Long titles in a tile** - a long title (an appointment, a task) in a half-width tile gets a little smaller (down to 15 px) until its longest word fits, so words are no longer torn apart; only on the very smallest phone, when even that is not enough, it still breaks at a syllable.
- **Odometer in the web app on the home screen** - the roll-in of the odometer figures starts from "invisible"; if an animation never runs (a web app that starts in the background), the figures stayed missing and left a gap under the range text. A safety net switches the animation off after a moment and when the page comes back to the front. This is a guess at an iPhone gap that cannot be reproduced here: please report whether it helps.
- **Texts** - *Security* no longer says doors and windows come "later"; the fuel price hint names the gear symbol (not the app options); the trip check says *an unusually long trip* instead of a bare number without a unit. Old unused texts of the former *Integrations* page are gone.

## 0.5.35 Beta
- **Charging points nearby (electric cars)** - the charging page searches charging points around the car or around you: plugs and their power, sorted by distance or power, filtered by at least 22 / 50 / 150 kW and by plug (CCS, Type 2, CHAdeMO, NACS), a tap opens your navigation. Sources: OpenStreetMap (no key, ODbL, © shown) and Open Charge Map (a free key of your own under the cog; only open-licensed data is asked for and the data provider of each point is named under it); your own JSON files in `chargeproviders/` (docs/charge-providers.md). Whether a point is free right now is not known to any open source - the page says so. Nothing is requested before you press search.
- **Electricity at home** - the cog of the charging page holds your price per kWh; slow charging without a bill is counted with it and marked as an estimate (~).
- **Dashboard charts explained** - under the line chart of *Fuel* (price per litre / kWh) and *Average consumption* (every tank) a line says what it shows: the last price and the range of the last fill-ups.
- **Back arrow at full width** - the arrow of a page of one plugin or integration (settings, log, sources, set-up) stays visible next to the More list; it was hidden together with the others.
- **Notifications per car** - a car only gets the switches for messages it can really send (judged by what its plugins and entities delivered): a car without plugin or tank data shows only *Maintenance due* and *Appointments*; a switch that was on from the start value is hidden until a plugin or an entity delivers the value.
- **Packages without a source** - a package installed from a file (for example *Coding*) was shown as "not installed" under *Add* and never got updates. Now the tile says *Installed · no source*, the card says *no source*, and when a source offers a newer version the card shows *Update available: vX from <source>*; pressing it links the package to that source (settings stay). An older or equal version in the source changes nothing. Tiles also say *other source* when another source installed it.
- **Standard source** - the *Webradio* integration (a station list that did nothing on its own) is gone from the public sources; the web radio itself is a plugin of its own, not part of this source.
- **A plugin with a service can have no token** - `"service": {"token": false}` (docs/plugins.md, *A service without a token*): no token, no `CA_API_URL` / `CA_API_TOKEN`, no token card, no token step; an old token is revoked on update. It stays a plugin (start / stop, debug, approval, settings, downloads, pages). Anything that only works with a token (connection file with `{token}`, bundle with `connection_file_to`, `token_header`, tiles, `value` / `service_writable` settings, a guide step of type `token`) is refused when the package is read. - Also: a switch's `default` may be `true` / `false`; `downloads` carry `l10n` (label, note); the docs promise that *Open* opens `pages[0]` and now say that downloads with `place: settings` are shown in the card *Files for the car* (the old text said the opposite).

## 0.5.34 Beta
- **Settings → Car in the new look** - *Photo and video* (for the dashboard, as the car's photo, video background) and *Back up and manage* (back up, archive, delete) are sub-windows with a header band, one explanation on top and the button bottom right; *Home Assistant entities* has a shorter heading.
- **Dashboard range** - what the range is based on and when the car last said so stand in ONE row (*about 14.0 L left · as reported by the car* on the left, *last: 24.11 14:26* on the right); on a very narrow phone the second part drops below.
- **One explanation per window** - at the top of a window there is ONE sentence with the info symbol. *Account & sign-in* (the strict rules are part of it when they apply), *Web app for one car*, *Notifications for you* (it names the https address), *Online services* and *Backup* had two; so did installing a package (*Allow*), the package description, *Files for the car* and the token step of the set-up. A state such as *Needs an address under System* has its own line with the warning symbol. The UI check fails on a second explanation; the rule is in the design book.
- **Blocked sign-ins** - *Nothing is blocked.* is the centred empty state with a symbol.
- **A switch at the end of a card** (*Gentle tap on the bottom bar*) stands in the middle between its line and the card's edge (it had more air below); the UI check measures it.
- **Screenshots** - the settings (Car, User, System) and the dashboard in the documentation show the new look.

## 0.5.33 Beta
- **Windows with a header band** - the label of every sub-window is now a header band in the colour of the window's contour (full width, bright title, the symbol in the main colour); the design book and the UI check measure it.
- **Odometer widget** - the look *Tile* is called *Text* now and is the standard look (*Drums* and *Counter box* stay to choose).
- **Plugin lists: choice cells and old values** - for plugin authors: `value_options` makes the value cell of a `list` row a choice (the stored row stays `name | value`, the service still gets the value as text; an older app shows a text field). A stored cell that does not fit its column any more (an old text in a date, number or choice column) is shown as *old value* and stays stored - it is never emptied or dropped on the next save. A new entry that does not fit is still refused. See `docs/plugins.md`.
- **MCP: the pages of integrations** - new tools `list_pages`, `list_page_entries`, `add_page_entry`, `update_page_entry` and `delete_page_entry`. Claude can read the *Coding* page and - with write access - fill in the notes of single bits and group bits. Access codes are never shown or accepted, and the original of a coding stays once it is written. See `docs/mcp.md`.
- **Set up** - the same word on the button of a plugin's tile, on its settings card and in the heading of the set-up guide (a plugin may still name it itself).
- **Clearer texts** - the low tank / battery rule asks *When to tell me* (by level or by range), the Google search hint and the limit of sources are worded better, and every menu path uses the same arrow (→).
- **Fix** - a change of an entry through the Plugin API no longer switches a stored switch on again (a stored 0 counted as ticked).

## 0.5.32 Beta
- **Dashboard tiles** - a short fixed status such as "All good" in the tiles *Security* and *Service* now wraps at the gap and no longer splits inside a word ("Ord-/nung") on a phone; long titles (an appointment, a task) keep the syllable breaks.

## 0.5.31 Beta
- **Windows look the same everywhere** - a card with several areas is made of framed sub-windows with a symbol in the main colour in front of each label and fixed spacing; every line of a window runs from one edge to the other and never touches a field; every window of the settings begins with a short explanation (info symbol, one sentence) and the buttons that save stand bottom right.
- **Settings → User** - sign-in details, passkeys, passcode and users in sub-windows; *Manage*, *Add user* and the passcode open in a popup instead of unfolding in the row; "nothing here yet" is a compact centred state with a *Create* button; *Start page* and *Look & feel* are windows of their own; the web-app links are flat rows.
- **Notifications by car** - under *Settings → User* every car has a tab (the car you work with is open first, the tabs scroll sideways when there are many) and shows only the messages that car can really tell; the last tab, *More cars*, is what a car you add later starts with; the messages that are not about one car (*General*) have a window of their own. The notice about https is one short sentence now, without an address or a link.
- **Settings → System** - *Reachable from outside Home Assistant* in two steps (the port in your network, then the https address for notifications and the web app); the sensors for Home Assistant, online services, navigation, MCP access and region are rebuilt with the explanation on top; *Reinstall the system* instead of "reset to factory settings".
- **Plugins → Connections on the phone** - one standard card per plugin with flat rows (no framed tiles), the open row is marked square in the colour of the lines, the signal filter is gone and "no signals yet" is the compact empty state.
- **Fixes** - the small red buttons keep their word on a phone; a line never touches a field; lines between switches are back in every sub-window.

## 0.5.30 Beta
- **Notifications** - on a page that is not open through your https address (for example the Home Assistant app at home, which uses its http address) the card now says where the page is open right now and offers your saved https address as a link; it no longer reads as if no https address was saved. On such a page the switch and the test button are really hidden now (they stayed visible, although the switch could not work).

## 0.5.29 Beta
- **Plugins can do more** - a setting can be shown or hidden by several others (`show_if` with `not`, `in`, `not_in`, `has`, put together with `any` / `all`); a column of a list can be a number, a date or a choice, and a service gets the numbers as numbers; a value can show a stored time in the system's zone and put a green, amber or red dot in front of known texts. Packages that use none of it are unchanged.
- **Plugins with a service** - until you have approved the service, the buttons that call it, the pages it serves and its downloads are not offered (the set-up and *Review and approve* stay).
- **Back and side bar in plugins** - inside a plugin or integration *Back* leads to the list it came from, and on a tablet or computer that entry stays marked on every page of the package; a page with an entry of its own in *More* (like *Coding*) keeps it marked and leads back to *More*.
- **Coding page** - the opened byte editor fits every screen (it was wider than a phone), the bytes form an even grid, fields are 16 px so iPhone Safari does not zoom in, there are no spin arrows over numbers, and bytes can be reached by keyboard.
- **Odometer in the vehicle passport** - the reading is entered in a box at the top of the card *Odometer readings* (type it or read it from a photo), only while nobody reports the odometer; the dashboard shows the plate once.
- **Phones** - the tab bar of Plugins and Integrations fits the screen (only the open tab shows its word).
- **Home video** - when the phone's video player refuses the video's address although the file is fine, the page fetches the file itself and plays it from memory; when a video really cannot be played, a tap names what the server delivered.
- **Notifications** - a car only offers the messages it can really tell (no tyre message without tyre pressures, no open-door message without door data); what is switched on stays visible.
- **Charging sessions** - the length of a session is written in the language of the page.
- **Docs** - guide, design book and plugin documentation brought up to date in English and German; new screenshots.

## 0.5.28 Beta
- **Settings and lists tidied up** - *Settings* opens on the car, the cards of every settings tab balance in two columns by themselves, *Sort* is gone from the Integrations and Plugins pages, the passkey list and the login details no longer break letter by letter, the user has a driver pictogram, the web app of each car has *Open* (in a new page) instead of *Copy*, and the *About* page lost the *made by* line. Lists load 5 entries at a time (5, 10, 25, 50 or 100 to choose).
- **Odometer** - the readings in the vehicle passport are a proper group in the design of the others, load in batches like every list, and only show while nobody reports the odometer for the car (a plugin or a Home Assistant entity); the dashboard look *Zählwerk* sits in a tile with the six-month bars like the other two looks; the odometer photo also reads a number with a misread *km* behind it and gives figures with six or seven digits a little more weight.
- **Low tank / battery message** - you choose ONE way to be told per car, a level or a range, in one field.
- **Plugin log** - every plugin has a *Log* switch in its settings (tab *General*) for 1, 3 or 7 days counted from switching it on; then it goes off by itself. The plugin logs under *Settings → System* are gone.
- **Phones** - the Coding page (control units, original next to current coding) fits a phone screen; a long hex line scrolls inside its box.

## 0.5.27 Beta
- **Plugins: more freedom and a cleaner menu** - buttons and downloads can live in the new tab *General* of the settings page (`place`) instead of the one line of the tile, and show only while a condition holds (`when`: the set-up is done or open, a token, a setting filled or equal to a value, a package handed out); a plugin says when its set-up counts as done (`done_when`) and whether *Settings* waits for it; a button can reopen a step of the set-up flow. The first settings tab is always *General*: the actions, the connection token (readable for administrators, now kept for every plugin), the files for the car with their versions (*Ready 1.4 · On the car 1.2 · Update ready*), when each was last downloaded and whether the settings changed since.
- **Plugins without a token** - a plugin that never reports (a connection file with only settings, or `setup.token: false`) gets no token: the guide leaves the token part out and no token card shows; its package comes straight from the tab *General*. Versions such as `v8`, `Build 7` or `V1.23` are compared by their numbers.
- **An install page that says what a plugin does** - before it is installed the page lists what the plugin sends, reads, offers and brings along (read from its description, or *sends nothing*), and ends with *Deny* and *Allow*.
- **Plugin lists and service routes** - a `list` setting can have up to three more cells per row (`columns`), cells and values up to 500 characters (a longer text is refused with a message, never cut); a public route can ask for the plugin's token in a header (`routes[].token_header`) and the app answers 401 itself; refused calls are noted in the plugin log.
- **The plugin tile never overflows** - the bar counts the downloads too: symbols first, the main button shortened with "...", a second line only with three or more extra buttons on a phone; a browser check measures it on every page.
- **Low tank / battery message, rebuilt** - you set the level per car under *Settings → User → Notifications* (per cent and / or range). You are told once, right when the car reports a level at or below it, and again only after the level was back above it by a margin (5 percentage points, or a fifth of the range): no waiting for a regular check, no repeat every three days while the car stands, no hopping up and down. The text says *getting low* instead of *almost empty*.
- **Design book and home video** - switches are always on the right of their row, a fixed rule checked in a real browser; a tap on the home video after a refused start is a real new try, and a short line says why when it still does not play.

## 0.5.26 Beta
- **Plugins: a rebuilt tile, a log of their own, buttons of their own** - *Uninstall* is only a bin now, every plugin has *Logs* (a page of its own: all lines or only warnings and errors with their number, *Download as text*), *Settings* and - until it is set up - *Set up*; a package can add up to three buttons of its own that open a page of the plugin or trigger an action of its service and show the answer. The bar decides by the width of the tile and never wraps. Every plugin has its own log: lines, watched calls (*Traffic*, which used to be cut down per car) and usage belong to one plugin, are cut down for it alone and go with it when it is uninstalled - nothing of any other plugin.
- **Set up: a free flow for every plugin** - a plugin's `setup.flow` decides the steps and their order: text, requirements (what the app can check, settings that must be filled), a form (user name and password are just settings), a *check* (the app asks the plugin's service to test the input - OK or an error text; nothing wrong is stored; the service may store values such as a received token), the token (one option, not a must), files, a page of the plugin and a *download* (the service makes a file such as a ZIP for exactly this person's input). A package without a flow keeps the three fixed steps. The documentation (EN+DE) has the flow, the structure of a plugin at a glance and a checklist for rebuilding a plugin; `tools/check_plugin.py` names the buttons and steps the app would drop.
- **Plugin lists and documentation** - a `list` setting can offer ready-made rows (`templates`: a select and an *Add* button), keep a minimum (`min_rows`) and start with rows (`default`); `docs` keeps its paragraphs and can be translated per language; the rows of a list are put in order with the handle at the left (drag or arrow keys); the lengths of all texts are in the documentation.
- **Home video: the picture is waited for** - a phone that refused the video at once (low-power mode) before the poster or the last frame had arrived fell back to the car photo and then showed the picture on top of it; the video now waits for a picture that is on its way (four seconds at most) and keeps it.
- **Odometer widget: calmer** - under the six-month bars the widget shows nothing more (the average a day, the kilometres of this month and the way to the next service are gone; the odometer on the dashboard itself still shows the way to the next service).
- **For maintainers** - the whole test suite runs in parallel (about 4 instead of 6 minutes), the push guard skips a tree that has passed, the CI cancels a superseded run and caches its packages, `tools/ci_wait.sh` follows a CI run without the GitHub limit, and the browser checks measure the tile of a plugin, its log page and the set-up pages (two demo plugins) at 320, 375 and 1200 px.

## 0.5.25 Beta
- **Customise dashboard** - the button is called *Customise dashboard* now; a tap (or click) on the page beside the widgets, or Escape, ends the editing and saves what you changed - nothing else to press. The *Odometer* widget has three looks (drums, tile, counter box) and fills its tile, the *Appointments* tile shows its number of days in the colour of its state with the weekday and the next appointment, and an overdue tile is red like everywhere else. *Vehicle messages* and *Needs attention* let you choose the columns (automatic, one, two) in the widget's settings, like the look of the odometer.
- **Odometer: type it, photograph it, or let a plugin report it** - a tap on the counter box turns it over to the entry; the photo of the cluster is read on your server (the lower part first, the trip counter and the dial numbers are ignored), a fuel receipt that prints the odometer fills it in, and a receipt is tried again with another layout when the first reading does not add up. While a plugin (or a Home Assistant sensor) reports the odometer it is only shown - the dashboard has no counter box then, the *Odometer* widget is on by itself - and it is yours again as soon as that plugin is removed. Links `...#odometer` and `...#fuel-add` open the entry directly; the guide has a chapter *Quick entry*.
- **Home video: never an empty box** - after a long break the video sometimes did not start (the phone refused it, the page came back from the background) and Home showed an empty box. A picture now always stands in until the video really plays: the last frame of the last visit (kept on the device for good), else the video's own picture; it stays when the video cannot start (a tap plays it again), and at its end the video stands on its last frame.
- **Plugins -> Connections is a zoomable map of ALL channels** - every channel of the Plugin API, the open ones too: zoom with the wheel or a pinch, drag, click a channel for the explanation, the connections, the raw value and a small history with dates; on a phone the cards stay.
- **On a phone** - a tap on an entry no longer opens the date sheet over it (the cursor is only placed where there is a mouse), the buttons of an edit form never wrap (the card decides, not the window: Delete becomes a bin, then Cancel a cross), service cards have the same *Edit* button as the other lists, tab bars wider than the screen scroll to the active tab and fade out the edge, long words and addresses stay in their tile down to the smallest phone (320 px), everything you tap has at least 30 px, and sizes use the decimal comma in German (*472,0 KB*).
- **One look on every page** - headings that stand on their own are the section label of the design book (the About page had three looks of its own), the space below the last thing in a card equals its padding (46 of 142 cards had more room below than at the side, among them the live vehicle data tile), cards one under the other stand 14 px apart (a stray closing tag cut the right column of *Settings -> System* short and left a big hole), and the quiet labels of the light design are readable. The sensor buttons of *Settings -> System* no longer print over each other, and *no MQTT broker found* wraps inside its tile.
- **Gas and petrol everywhere, faster, tidier** - the CSV and PDF export of a bi-fuel car has a *Fuel* column and Home Assistant gets the sensors for the gas; the cost page and the Home Assistant values of a car with thousands of readings are about three times faster (every page stays below 76 ms with 15 cars and thousands of rows each); multi-choice settings are switch rows; the documents page offers *Open* only for a file that is there, and the unit of a plugin's value tile is translated.
- **Sources and robustness** - a source can be checked against the current app by itself (a reusable workflow, a caller example, documentation and a test); odd input can no longer bring a page down, and a service can never shadow a page of the app.
- **For maintainers** - browser checks measure the standing rules on every page (alignment with the *More* list, section labels, buttons in one line and one height, tap areas, names and labels, text that runs out of its box, the space inside cards and between them, sideways scrolling), a test parses every page for stray tags, `tools/perf_sweep.py` measures the speed with many cars and rows, a failed CI run shows its failed tests as annotations, and the roadmap is up to date.

## 0.5.24 Beta
- **Odometer: type it or photograph it** - a tap on the odometer on the dashboard (also for a car without a reading yet) turns it over to the entry: type the number, take a photo of the cluster or upload one. The photo is read on your server (text recognition, never stored), compared with the last reading and offered as a suggestion with a warning when it looks off; nothing is saved before the check mark. A number below the last reading or far above it asks first ("Save anyway"). The vehicle passport has a small "Change odometer" too (when no plugin reports it).
- **Odometer as a counter box** - the odometer on the dashboard is a dark box with the label above it: the digits roll down through it like a mechanical counter, a tap anywhere on it turns it over to the input (showing the last reading as a hint), a tap elsewhere turns it back; the box keeps its width and height and follows the theme (light included). While a plugin reports the odometer the box is fixed - nothing to edit. The odometer widget has a third look, *Counter box* (the same box without turning over, free of a tile frame, following the width of its slot) next to *Drums* and *Tile*.
- **All odometer readings in the vehicle passport** - a section "Odometer readings" shows every value of the car (readings, fill-ups, service, modifications, trips), marks the ones that do not fit and lets you delete a wrong plain reading; it opens by itself when something does not fit (the dashboard points at it, the old address lands there) and scrolls after about ten rows. It is no page of its own any more.
- **Bi-fuel cars (petrol and gas)** - choose a second fuel (LPG or CNG) in the vehicle data: each fill-up says which fuel it was (a receipt naming LPG is recognised), the list shows a badge and the right unit, and each fuel has its own average consumption and cost per 100 km. The first fuel's consumption is not changed by gas fill-ups. Home Assistant sensors and the CSV export do not tell the fuels apart yet.
- **Messages on Home float** - "Saved" and other messages on the dashboard (which has no header) appear as a small solid tile that floats in at the top and leaves by itself after a few seconds (a tap sends it away). The sort strip of the navigation list shows a lock on fixed rows and an empty strip on switched-off ones. While choosing a car the sidebar shows only the logo.

## 0.5.23 Beta
- **Plugins -> Connections** - one visual map of every connection of every plugin: plugins | Plugin API | integrations, a line per plugin and area in the plugin's colour (solid = sends, dashed = reads), green / yellow dots for how recent, a short explanation per integration (and whether it goes to Home Assistant). Click a plugin, an integration or a line to see the signals with the last value, its time and the last ten values; a click on a signal shows the raw value (administrators only). On a phone it is one card per plugin with a tile per integration (signals open under the card); integrations nobody talks to fold away and the explanations appear only in the detail. The app notes the calls itself (nothing to change in a plugin) and stays light with many connections: one line per plugin and area, a bounded history, signals loaded only when opened.
- **Tabs on the settings page of a plugin** - a plugin may put a `tab` element between its settings (`{"type": "tab", "id", "label", "icon"}`, translatable): every setting after it belongs to that tab, settings before the first tab form *General*. Switching loses nothing (one form, one Save); after a wrong entry the tab with the error opens. With tabs, the set-up guide, files, token, connection file and uninstall cards sit under the first tab. Without a `tab` nothing changes. Up to 8 tabs; they do not count towards the 40 fields.
- **List settings of a plugin can be sorted** - every `list` setting (for example news feeds with name and address) gets up / down arrows per row; the order shown is the order saved and handed to the plugin's service. Works for every plugin that already has a list, nothing to change in it.
- **one sort handle everywhere** - rows that can be put in order now have a strip on their left (as high as the row, with the dots in it): drag it with the mouse or a finger, or use the arrow keys on it. It replaces the up / down arrows in the navigation settings, on the pages of integrations (entries), the widget list and the list settings of plugins. The order is saved when you let go. It is one building block in the design rules; arrows for sorting are not used any more.
- **settings of a plugin** - the tab bar scrolls sideways with a soft edge and keeps the shown tab in view; up to 12 tabs. The settings page and the info page no longer hand out files: the connection file, files, bundles and their download cards are gone (the set-up guide is the one place for them). A plugin's `downloads` (for example the log of the car) are now a button on its tile under *Manage*. New optional `setup.title` (+ `l10n`) lets a plugin name its guide (button, card, heading).
- **one look for empty pages and equal corners** - a page with nothing on it (modifications, fill-ups, trips, the cost view, parts, ...) shows the same card with the symbol and one helpful sentence; groups of the vehicle passport that have no entry are no longer shown, the equipment search only when there are features. Notices and tab bars now have the same corner as cards and lists (one rule, tested), and the first block of a page starts level with the first card of the *More* list (the vehicle passport was 14 px lower).
- **Plugins / Integrations -> Sources and Add** use the same building blocks as the rest: a source is a tile like a plugin (symbol, name and address, state, one line of buttons: Delete left, Access key right), full width; the add page shows the empty card when no package is known yet.

## 0.5.22 Beta
- Home Assistant (MQTT) made simple: the main switch hides everything below it while it is off, and a new switch "Use the MQTT of Home Assistant" (on by default) hides host, port and login - they appear only when you switch it off to use an own broker. The sensors are on by default whenever a broker is found (new and existing installations); without a broker nothing happens and the System page says so. An installation that already uses an own broker keeps it.
- Many more sensors in Home Assistant, only with real data (no empty sensors): last fill-up (date, amount, price), last consumption, cost per 100 km, fuel cost total, costs this year, distance this month and year, days / distance to the next task, days to the next appointment (with its title), last trip distance, mounted tyres. Five switches under Settings -> System choose the groups (values from the car, maintenance and appointments, consumption and fuel cost, more statistics - off by default, position). Every sensor has a German name, and "Service in" / "Oil change in" now have clear names.
- New buttons "Check Home Assistant" (a test message goes all the way to Home Assistant, step by step, with the entity IDs it gave) and "Rebuild sensors" (new entity IDs from the current names and language; a renamed car is rebuilt by itself). The manual explains why Home Assistant keeps entity IDs.
- Settings: the rows with switches no longer "jump" - every switch row has the same space above and below its text (a test guards it). Navigation list: pages in "More" no longer look switched off; integrations have an On / Off switch on their card and no dead "Open" button. Map: the search is the same glass bar as the navigation bar.

## 0.5.21 Beta
- Fixed: a car without a model (or make) never appeared in Home Assistant under MQTT, although its messages reached the broker (for example in MQTT Explorer): Home Assistant refuses a discovery message with an empty model as a whole. Empty values are now left out of every message, so all sensors and the position of such a car show up (it is enough to update; sending the sensors again is not needed).
- Fixed: the new Map page showed the raw text "tab.map" instead of its name in the navigation settings; it is called "Map" / "Karte" everywhere now, and a test makes sure every page has its names in both languages.

## 0.5.20 Beta
- New: Scan receipt when adding a fill-up. A photo of the fuel receipt is read on your own server (text recognition, nothing goes online, the photo is not kept) and fills in the date, amount, price per unit, total, station and fuel; the marked fields are for you to check, and the app checks that amount x price = total.
- New integration **Map**: one full-area map with the car and - when you allow it in the browser - your own position, a place search and *Navigate*. A destination goes to the plugin of the car when it offers navigation (new optional plugin capability `navigate`, an addition to the interface, see docs/plugins.md), otherwise to a navigation service - Google Maps by default, or Apple Maps, Waze, Bing Maps, OpenStreetMap, Mapy.com, HERE WeGo, Yandex, Magic Earth, Sygic or a generic Android link (Settings -> System -> Navigation). Off by default for a new car.
- Home Assistant: every car gets the sensor "Last notification" that shows everything the app announces for it, without anybody having set up notifications, so an automation can pass it on as push or speech (switch in Settings -> System, on by default). The MQTT sensors are now on by default in a NEW installation when a broker is found.
- Fixed: an own (external) MQTT broker could not be connected - an add-on option left empty arrived as the word "null" and broke the start and the System page; the address may be typed as `192.168.1.5`, `192.168.1.5:1883` or `mqtt://host:1883`, port 8883 or `mqtts://` is encrypted, and every installation has its own client id. The MQTT card now says why the broker is not reached.
- Plugins: shorter package page ("Approve and install" bottom right), ONE start/stop switch and a highlighted update line on every installed plugin, real tabs on the Info page. A plugin with a set-up guide gets its token ONLY in step 2 (new, existing or kept) and the token can be read again in its settings.
- Pages: a faint count line at the bottom of pages with many entries, links are never underlined on hover, messages show their text instead of a raw key, cleaner design (two kinds of tab bars, about 9 % less CSS), stricter security headers (also HSTS over https), and the MCP manual says clearly that MQTT is not needed for Claude.

## 0.5.19 Beta
- Fuel station search: price and distance sorting is now one small round switch with two symbols in the top right of the card instead of a second tab bar.

## 0.5.18 Beta
- Fuel: a new station search - price large on the left, name and address, distance on the right, long names wrap, a switch between price and distance, closed stations dimmed and never marked cheapest, ten stations with a button for the rest. The page introduction sits in the info tile and the extra "Fuel (32)" heading is gone.

## 0.5.17 Beta
- Documentation and screenshots are new and show the full app: real maps (the route of a trip on a full-width 16:9 map, the location of the car), the one notice tile, the simple station search, tyres with their sets and modifications. The phone pictures are no longer cut off. A trip can be opened by a link (?open=<id>). Every linked Home widget shows its arrow at the top right, the tab icons sit closer to their text, and the station search card has even spacing.

## 0.5.16 Beta
- A calmer, more consistent design: one notice tile under every page header (info, saved, warning, error), round icon-only header buttons, the same spacing for all section labels, symbols in every tab bar, and trip maps in full width 16:9. Fuel: a new, simple station search (fuel type from the car, 15 km, price and distance) and the fill-up search is gone. Tyres: one set per season with a required name, a shield symbol for the mounted set. Modifications: add like on the other pages. Plugin tokens are always kept and travel in backups (keep backup files private). Pages of packages keep the maximum width and get a foot. Accessibility: one heading level one per page; demo documents without a file no longer show an Open button.

## 0.5.15 Beta
- Plugins can send street and place with the position, and the car's own names are used instead of an address lookup. A refuel sent without an amount becomes an unfinished entry with the push, and a tank filled in small steps counts as one refuel. New fields for the oil change, and the car's trip computer values (consumption, average speed, duration) are shown on the matching trip. `GET /api/v1` lists the new abilities in `features`.

## 0.5.14 Beta
- Setup guide for beginners: step 2 has three token boxes (saved, existing, new) with one choice and one Back/Next row, and no settings block when the plugin lists none. Step 3 shows the plugin's packages as equal download boxes, with no separate connection-file download when a package carries it.

## 0.5.13 Beta
- Plugins get freedom to shape their own set-up (all optional): the set-up guide can show only the settings a plugin lists per step, add steps that open a page of the plugin's service, and a plugin can name its own settings page.
- New field type "value" (a value only the plugin's service sets) and `GET` / `PUT /api/v1/vehicles/<id>/plugin-settings`, so a plugin's service can read and change its own settings: only keys the package marks `service_writable`, part of the administrator's approval, checked like the form, logged and rate limited; `GET /api/v1` lists `features`.

## 0.5.12 Beta
- Settings: Language, Date & time, Time zone and Units & currency are ONE "Region" card; the new time zone (automatic = Home Assistant's, summer / winter time follows) is used everywhere and the clock is shown. The System, Car and User pages are built as two fixed, evenly filling columns with much shorter texts; the MCP card shows only the last call.
- Fixed: times in plugin logs, traffic and "last used" were shown in UTC and now follow the system time zone; the video background choice no longer reloads the page; notifications never show raw coordinates as a place.
- Plugin set-up: optional "Remember plugin tokens" (Settings > System > Security, off by default) keeps an encrypted copy of the token of plugins with a connection file, so the set-up guide can offer it again (administrators only, never in backups or logs).
- Plugin API: announced changes will show in the answers (Deprecation / Sunset headers); the docs now carry a "Stability and compatibility" promise for plugin and integration authors.

## 0.5.11 Beta
- Fixed: the "last signal" no longer jumps to the moment the app was restarted. A value sent again unchanged is no news, the Plugin API takes `measured_at` (when the car really reported), values from Home Assistant carry the time Home Assistant gives. The dot beside it is green with contact (the car reported within 30 minutes) and red without; the time is the last report.

## 0.5.10 Beta
- Fixed: the "Car data live" widget cut off labels and values when the car reported long or many values; the columns now follow the room and labels and values wrap, nothing is cut off.

## 0.5.9 Beta
- The word "Assistant" in the name is shown in the main colour of the design (side bar, About, login); the slogan stays green.
- Colour of your own: a brightness slider under the colour wheel; whatever colour is chosen stays visible (3 : 1) and readable as text (4.5 : 1) on its design - a pale colour is deepened on the light design, a dark one lightened on the dark design (hue kept).

## 0.5.8 Beta
- Dashboard widgets share one look (icon and title left, note or arrow right, at most one line); charts keep their shape, status chips sit on the right; live car data as slim rows with the car's last signal; compact position widget ("parked here since" / "driving here").
- Appointments in one compact column with an Edit button each (Upcoming / Completed); Extra work without ready-made jobs, fitting icons, Reset inside Edit; Modifications by year with sums; Parts & purchases as till receipts; Documents as cards with Edit (title, category, date, valid until, note).
- New setting Date & time (date order, 12 / 24 hours) used everywhere; "Report" is now "Costs" (Kostensicht).
- Updates: optional daily look for a new Car Assistant and for package updates; the dot at the foot of the side bar turns amber and says why.
- Integrations have no on/off button any more (install / uninstall), lists can be sorted; GitHub's hourly limit is reported as such, not as a wrong access key.
- MCP: new read tools (plugins, documents, charging, tyres, settings) and tools to complete a car (vehicle data, documents, tyre pressure).
- Faster vehicle passport equipment list and Modifications page, a calmer logo, name and slogan always one unit (also in the side bar), switch rows with lines above and below, softer trip analysis colours, styles never stale.

## 0.5.7 Beta
- Tyres: the edit page looks exactly like the view (name, sizes front / rear, the four pressures, stored at, notes) with Save at the bottom right of each set; DOT / age and the rear axle name are gone as fields (what was typed there moved into the notes).
- The pressures the car reported are shown below the label as "received from the vehicle on <date>" and are not shown when the car reports none.
- Buttons at the bottom of a block share one size and one line.

## 0.5.6 Beta
- Fixed: the page change between Settings and a car no longer flashes, wobbles or plays its animation twice (instant, also in the installed web app); on screens 760-1000 px wide More shows its list instead of opening the vehicle passport with no way back.
- The vehicle passport columns run on by themselves (no gap under a short group).
- Settings tabs: Car, User, System (Car is the start page); lists can load 4 entries at a time.

## 0.5.5 Beta
- Notifications are now one system per person under Settings > User: choose a car, switch each kind of message on or off (Yes / No), the choice for new cars, general messages (new plugin versions), all devices in one place; nothing about notifications under Car or System any more, and the same message goes out only once.
- Refuels are noticed from the tank level and charging sessions from the battery (time, levels, power, cost, price per kWh, charging loss, 90-day summary); an unfinished entry with a Complete button waits for the bill.
- Fuel page: a cog opens all settings for stations and prices (sources, keys, start values); Austria added as a price source.
- Tyre pressure: every set shows a label like the one in the car, more compact; the location widget has no empty street line and a bigger place.
- Place names: a bigger offline list (172,000 places) with German names.
- Round-cornered Yes / No switches in the Settings (one shared component); sensors in Home Assistant: the own broker (optional) folds away and the switch saves by itself.
- German unit Tage for Home Assistant sensors; updated dependencies (FastAPI, pypdf and more).

## 0.5.4 Beta
- Place names come from an offline list of the world's cities (GeoNames, CC BY 4.0): worldwide, nothing is sent; Nominatim only when an address is set. Fuel prices: an open provider interface (one JSON file per country, docs/fuel-providers.md), France added; Tankerkönig and OpenStreetMap stay. Updated dependencies and CI actions.

## 0.5.3 Beta
- Map and data: map attribution reads © OpenStreetMap contributors with a link on every map; NOTICE lists the optional data services (Nominatim, Overpass, Tankerkönig) with their licences; the address used for place names can be changed under System > Map info (https only).

## 0.5.2 Beta
- Set-up guide, step 3: only the ZIP downloads (install / remove) with one shared token field; the single connection file is folded away; the texts of a bundle can be translated (l10n).

## 0.5.1 Beta
- Plugins: a bundle can carry the connection file (with the token) in step 3 of the set-up guide - one ZIP to install, one to remove, nothing to copy by hand (never stored, administrators only). The demo page is tidier.

## 0.5.0 Beta
- **0.5.0 Beta:** the Beta phase starts - the public test version. New since the Alpha: settings in three levels (User, Car, System), notifications and web apps per car, MCP access for Claude (one switch, one key), the trip analysis and the cost page, the own design and icon of a car. Documentation and screenshots of all pages are renewed with this version; please try it and report what you find (see CONTRIBUTING).

## 0.4.20 Alpha
- **Web app, top distance 30 px** (one number: --app-gap).

## 0.4.19 Alpha
- **Web app, top distance 28 px:** the soft blur iOS lays over the status bar still touched the top edge of the title and the plate at 18 px; the page now keeps 28 px (one number: --app-gap).

## 0.4.18 Alpha
- **Web app, top distance back to a safe value:** the page keeps 18 px below the status bar again (it was 4 px and fell into the soft blur iOS puts over the status bar area). The empty band below the title stays removed. The distance is one number in the stylesheet (--app-gap) in case it needs another step.

## 0.4.17 Alpha
- **Connector, safe and simple:** the key page now says exactly which entry to choose in Claude (*Add custom connector* / *Benutzerdefinierten Konnektor hinzufügen*, not one of the ready-made ones) and that the dialog has only two fields, Name and URL. New choice in the MCP card: *Allow the key in the address* (on = simplest way, only name and address; off = the key must come in an Authorization header and stays out of proxy logs). The app itself never writes an access log, so the key is never in its own log.

## 0.4.16 Alpha
- **Connector guide, simpler:** the key page now leads with the easiest way - name and the address that already contains the key, everything else left empty. The header way (plain address plus an Authorization header) is the second card, marked as the safer one for dialogs that have a request-header field.

## 0.4.15 Alpha
- **Web app, no empty band at the top:** in an installed web app (home screen) every page now starts right below the status bar - the extra distance above the title is gone, and a title without a second line (the car name is hidden there) is only as tall as the title itself. Earlier I only removed the car name and the change-car sign; this is the missing part.

## 0.4.14 Alpha
- **MCP, simpler: one switch, one key.** The level (off / read / read and write) is the only setting and holds for the whole system; there is one access key - *Create access key* once, later *Renew key* (a new one is made and the old one stops working at once) or *Delete*. The per-key level and the list of keys are gone; an existing key keeps working until you renew it.

## 0.4.13 Alpha
- **Values to copy, as fields:** the access key page (key, name, address, header name and value) and the card *Web app for one car* show every value in a read-only field with its own *Copy* button - a tap selects it all. The web-app addresses are now your own https address (never the Home Assistant panel path); without a saved address the card says to save it first. The key page also tells step by step how to add the connector in Claude, and offers the key in the address for connector dialogs without a header field.

## 0.4.12 Alpha
- **MCP card, tidier:** the level, the address for the client, the access keys (with a counter), a framed *New key* form and the latest calls are separate blocks with the same distance and a thin line between them; the address sits in its own box.

## 0.4.11 Alpha
- **MCP, for completing data from everywhere:** a new tool *data_gaps* lists what is missing for a vehicle (empty vehicle fields, refuels without odometer / amount / price, service without cost or odometer, tasks never done, trips without places) so Claude can ask you for the values and fill them in. The lookup an MCP client makes for an OAuth server now gets a plain 404 instead of the sign-in page. The MCP page explains how to add it as a connector in your Claude account (web chat, desktop, phone).

## 0.4.10 Alpha
- **Trip analysis (Trips page):** a new card with a choice of 30 days / 90 days / year / all: number of trips, distance, per trip, driving time, average speed and the longest trip; the share of commute / private / business; how long the trips are (length classes in the units shown); when you drive (weekday × time of day as a heat map); and the driving style over all recorded trips with time stamps - hard brakings per 100 km, average speed while moving, standing share, top speed.

## 0.4.9 Alpha
- **Notifications per car (Settings → Car):** turning notifications on for a device now happens on the *Car* tab of each car - the iPhone / iPad / computer you are using is switched on for that car (one device can serve several cars, and the web app of a car works the same way). *User* shows your devices with the cars they serve and lets you remove them; the test message is sent from the car's tab to that car's devices. **MCP:** the level now has its own *Save* button.

## 0.4.8 Alpha
- **Home video no longer disappears (iPhone):** when you leave Home while the video is still playing and come back, the page used to show an empty box until the video was loaded again. Now a picture of the moment you left is kept and shown at once, and the video goes on from there (a video that had finished still stands on its last frame, as before).

## 0.4.7 Alpha
- **Web app, more room at the top:** in a car's own web app the line with the car's name under every page title is gone on all pages, so every page starts directly (it only repeated what the app already is). In the normal browser nothing changes.

## 0.4.6 Alpha
- **More, tighter on a phone:** the empty band between the title *More* and the first list is gone.

## 0.4.5 Alpha
- **Web app, quieter:** in an installed web app (home screen) the little *change car* sign next to the car name is hidden everywhere - every car has its own web app; the card *This app shows only …* at the bottom of More is gone. The way back to all cars stays on Settings → User, in the card *Web app for one car*, and shows only while that device shows one car.

## 0.4.4 Alpha
- **Car tab and sensors, tidied:** photo and video no longer need a Save button - choosing what Home shows or the car's photo saves at once; the three choices of the video background wrap their explanation inside the tile instead of running out of it (phone: one under the other). In the card *Sensors in Home Assistant* (System): Save on its own line, below it a short text for each of the two actions and then one line with the buttons *Read again* (Home Assistant to the app: linked sensors such as odometer, tank, position) and *Send again* (app to Home Assistant: all car sensors; switched off while MQTT sensors are off).

## 0.4.3 Alpha
- **Settings tidied:** the general app icon is fixed (no icon card on System any more), the car's own icon is its own card at the top of the Car tab (before photo and video); *Read linked sensors again* (and *Send sensors again*) moved into the *Sensors in Home Assistant* card, the card *Update data* is gone; the line about one colour for everyone is removed from the colour wheel.

## 0.4.2 Alpha
- **Settings in three levels - User, Car, System:** the tabs are now *User* (what is personal), *Car* (everything that belongs to one car) and *System* (the whole app). *Design* and *Region* are cards of System now. The new *Car* tab is about the car shown under its title (change it with the switch next to the name) and holds: photo and video (moved from the passport), the car's own design with its own colour wheel, the car's icon, the Home Assistant entities, notifications for this car, and backup / archive / delete (rearranged as clear rows). Under *User* you choose per car whether you want to be notified at all, and say how; which events you get for a car is chosen on its Car tab. The passport no longer carries design, entities, photo or backup. Fixed on the way: a message after a save on a page address with an anchor was lost.

## 0.4.1 Alpha
- **Changelog links work in Home Assistant:** the language link and the documentation links in both changelogs are full addresses now, because the update dialog of Home Assistant shows the changelog without the repository and turned the relative links into a page that could not be opened. A test keeps it that way. The versioning note at the top describes the new scheme.

## 0.4.0 Alpha
- **0.4.0 Alpha:** the app is now in its Alpha phase. The version and the stage live in one file (`release.json`) and are written everywhere with `tools/release.py`. Scheme: release.features.fixes – a new feature raises the middle number, a bug fix the last one. Page documentation and new screenshots follow with the Beta.
- **MCP access (Settings → System):** Claude Code (or another MCP client) can read - and with the highest level correct - the records of your cars. Off by default and switchable only with a user, a saved external https address and an open port; own access keys per client (shown once, stored as a hash) with the level read or read + write that never exceeds the server level; no way in through the Home Assistant panel or from other websites; wrong keys are slowed down and blocked, calls are rate-limited and logged. Tools: app info, vehicles, vehicle data, records, costs, plugin logs, add / change / delete a record. See `docs/mcp.md`.

## 0.3.585
- **Links with an anchor keep their place:** on the Evaluation page the category links of the expense list (All / Fuel / Service / Modifications / Parts) no longer jump to the top of the page – the list stays in view. The same works for every other link with an anchor.

## 0.3.584
- **Web app for one car:** under Settings → User there is now “Web app for one car” with a start link per car. Add that link to the home screen and the app opens straight on that car and shows only that car – no car switch, no list of the others (under More a button brings all cars back on that device). The web app's scope is now the whole app, so no link opens the phone's little in-app browser any more – that was the odd, unclickable page after switching cars.
- **Notifications lead to the right page:** a message about one topic opens that page of that car (appointments, tasks, tyres, trips); about several topics, the car's overview. A device that turned notifications on inside a car's web app now only gets that car's messages (still per person and per car in the choices); the others get all, as before.
- **Demo cars:** much more data in every area (service, appointments, modifications, parts, documents) and every kind of message has something to say per car – low tank or battery, a soft tyre, an open door or boot, a car warning, an upcoming service, due tasks and appointments, a trip that just ended.

## 0.3.583
- **Evaluation is now the cost page:** on top the money spent in the chosen period (days / weeks / months) with the average per period, all costs per 100 km and the most expensive entry; “Where the money goes” splits it into fuel, service, modifications and parts (tap a category to filter); below the cost chart a list of every entry with a price – refuels, service jobs, modifications and parts – grouped by month with a subtotal, filterable by category, each row leading to its page. Consumption, price and kilometre charts follow underneath.

## 0.3.582
- **Dashboard widgets, new look:** every tile gets a tint and a colour line in its own colour and bigger figures; small charts show the trend – consumption and price per refuel as sparklines, the last seven days of driving as mini bars with the weekly total; the consumption tile shows how the last fill compares to the average; the next appointment shows a big countdown in days; the service tile a progress bar of the next due job; “Needs attention” as a clean list (title on top, the details in small text below, two columns on wide screens).

## 0.3.581
- **Buttons top right, everywhere:** the vehicle edit page has its Save in the page header (the extra Save bars inside the groups are gone), the modifications page has its Add in the header (the one next to the field is gone). Saving returns to the view page.

## 0.3.580
- **Tyres, one edit page:** the page opens on Summer; the tabs are always Summer / Winter / All-season in the usual design (no dots). The tyre pressure sits at the top of the set tile as “Tyre pressure”: the value the car measured, the recommended one in brackets. Edit is one page with one Save (top right) for the pressures, all sets, which one is mounted and removing sets – no Cancel, no Add; a blank set per season is always there.
- **Passport:** the two columns are separated cleanly again (a wide row no longer shifts the divider line); a single tile is paired with an empty one.
- **Documents:** the upload button in the header is the only one and works – it opens the file picker and uploads at once, the category is guessed from the file name (typing a title used to submit the form too early).
- **Extra work:** field, “Reset” and Edit in one line at the bottom of the tile, phone-friendly.
- **Integration pages:** the head bar runs over the whole width, its content keeps the maximum width of Car Assistant.

## 0.3.579
- **Report:** new chart “Price per unit” (price per litre / kWh over time with the trend line), following the same filter.

## 0.3.578
- **Tyres:** the recommended pressure now sits inside the tyre set tile (normal and loaded, front and rear in one tile). Saving the pressures returns straight to the page; in edit mode the header button is now “Cancel” instead of an extra “Done”.

## 0.3.577
- **Start page video, done properly:** when the video has played to its end, its last frame is kept as a picture; coming back to Home shows that picture at once and does not load or start the video again (it vanished on the phone when it had to be loaded and sought again). A tap plays it again.

## 0.3.576
- **Navigation list (More → Integrations):** no more drag & drop – the drag handle in every row is gone, the icon sits right at the edge of the row, and only the arrows move a page up and down. Lighter, and nothing gets in the way on a phone.

## 0.3.575
- **Report extended:** costs per period as stacked bars (fuel, service, modifications, parts, with totals), kilometres per period, and a dashed trend line (average of 5) in the consumption chart. All follow the days / weeks / months filter.

## 0.3.574
- **Tyres:** the read-only view uses the full width – every value (axle sizes, DOT, storage, pressures) on its own line instead of two columns.

## 0.3.573
- **Lighter on the GPU/CPU:** the endless pulsing dot and the large glow of running plugin tiles are gone (they repainted every tile all the time), the green start button has no big shadow, and the side bar blurs less (12 px, no colour boost). Looks the same, costs much less – especially on the Integrations and Plugins pages.

## 0.3.572
- **Vehicle passport:** fix – the choice tiles (fuel, energy view) pushed long names such as “Autogas (LPG)” over the edge of the card on a phone; the names now wrap inside the tile.

## 0.3.571
- **Start page video:** it plays once per visit; when you come back to Home it stands at its last frame instead of starting over or vanishing. A tap on it plays it again.

## 0.3.570
- **Dashboard:** “Needs attention” shows the four most urgent points and “+n more” as a link to the tasks, so the widget stays compact.

## 0.3.569
- **Google search helper (off by default):** under *Settings → System* you can switch on a magnifier next to the vehicle fields you may not know by heart (variant, engine code, oil specification, HSN/TSN and more). A click opens a Google search for your vehicle and that field in a new tab (e.g. “… 2.0 TDI - Engine oil specification”). The app sends nothing itself.

## 0.3.568
- **About page:** left-aligned and more compact, in two columns on wide screens (the app, the libraries and the credits on the left, what is installed per vehicle on the right); one column on a phone.
- **Dashboard:** the content has the same fixed width as the other pages.

## 0.3.567
- **Buttons:** fix – the tighter icon padding of 0.3.564 also hit round icon-only buttons (uneven padding on the left). It now applies only to buttons with a visible text and never overrides the round header buttons.

## 0.3.566
- **Position widget:** besides “Here is your car” it shows the place (like the trips) and, small below, the street – looked up once per spot when the map info is on. The map is lower, zoomed closer with the car in the middle, and the pin is a car in the accent colour.

## 0.3.565
- **Navigation rebuilt like a one-page app:** the bar (bottom bar on phones, side bar on wide screens) now stays in the page when you change pages; only the content is swapped and the bar just changes its active entry, so the marker glides once. No more page cross-fade (it made the bar flash), no layers, no second glide.

## 0.3.564
- **Buttons, one system:** the header buttons of all list pages (add) and the tyres page (Edit coloured, Done plain) now look like those of Integrations – icon plus text on wide screens, a round icon on phones. Buttons with an icon and a text have less padding on the icon side.

## 0.3.563
- **Vehicle passport:** fix – a car with a first registration but no inspection appointment gave a server error (500) because the estimated inspection date was handed over as a date object instead of text.

## 0.3.562
- **Report:** the period filter uses the usual tabs (Days / Weeks / Months) with the number of periods as a select on the right, in one row.

## 0.3.561
- **More:** on a tablet or a wide screen it opens the vehicle passport at once (no empty “Choose a page” screen); the phone shows the list. The version line at the bottom of More is gone.

## 0.3.560
- **Mobile navigation:** the glide of the marker no longer uses separate browser layers (they were drawn as rectangular pictures with a distorted edge around the round field while moving). The marker simply slides from the old to the new entry in the live bar; the layer tricks for the bar and its entries are removed.

## 0.3.559
- **Integrations page lighter:** the icon choices of the navigation list are no longer repeated in every row (the page was 270 KB with over 500 icons, now about a quarter of that); they appear when you open an icon.

## 0.3.558
- **Notifications per car:** under *Settings → User → Notifications* you pick a car (tabs, when there is more than one) and choose the events for that car on its own. Until you choose, a car uses your general choice.
- **“Trip finished” arrives at once:** the check only ran every six hours, so the message came late or not at all; now a finished drive is announced right away.

## 0.3.557
- **Report:** fix – the new period filter broke the links in 0.3.556 (a name clash); they work now.

## 0.3.556
- **Report:** choose the grouping – days, weeks or months – and how many periods to show (days 30 by default, up to 365; weeks 4, up to 52; months 6, up to 60). The chart follows the same window.

## 0.3.555
- **Tyres page redone:** it is now a clean read-only view with larger tiles – tabs (Summer/Winter/All-season) only for seasons that have a tyre set or pressures, the pressures as plain values, and “Measured values” only when the car reported some. **Edit** (top right, icon only on phones) opens the forms with all three seasons; **Done** returns.

## 0.3.554
- **Dashboard:** without a range reported by the car, the range is estimated from your refuelling (tank size ÷ average of the last five full-to-full intervals, minus the km since the last full tank) and marked “≈ … estimated from refuelling”. Needs a tank size and two full tanks; the car's own figure always wins; electric cars are not estimated.

## 0.3.553
- **Fuel page:** the additive card at the top is gone (the additive keeps its own page and the dashboard reminder). The additive package is now called *Additive* / *Additivzusatz* (source, version 4).

## 0.3.552
- **Folding groups in two columns:** in the equipment of the vehicle passport each column is its own stack. Opening a group on the left no longer pushes the groups on the right far down; they all stay where they are. On a phone it is one list in the original order.

## 0.3.551
- **Header buttons on every page, icon + text (a round icon on a phone), always at the top right:** *Documents*: one *Upload data* button (the second one is gone); *Manual*: *Export*, *Replace*, *Delete* (with a question before everything is removed); *Plugins* and *Integrations*: *Check for updates* and *Add*; the *Add* tab: *Update list*; *Sources*: *Add source*.
- **Coding:** the list is ONE column on every width; the chosen byte sits in one row, like in a diagnostic tool: *Byte N* at the left and its bits to type next to it (the extra original line is gone).

## 0.3.550
- **Web app name:** *Car Assistant* is no longer cut to *Car Assistan* when you add it to the home screen.
- **Navigation:** a second tap on the entry of the page you are on scrolls to the top, nothing reloads or jumps.
- **Vehicle passport:** in the navigation settings it is the fixed FIRST entry of *More* (not sortable, not hideable), no longer above Home.
- **Trips:** a drive is closed as soon as the ignition goes off (not ten minutes later), so its place names are ready when you open the trips; place names are only the **place** (no street): from place to place. Names kept earlier with a street become the place.

## 0.3.549
- **Set up on the tile:** a plugin with a set-up guide that is not set up yet shows **Set up** as the one main action on the right of its tile (it gives way to *Update* / *Open* once it is set up); the guide stays on its settings page, at the top.

## 0.3.548
- **Set-up guide on top:** on the settings page of a plugin that brings a set-up guide, its card is now the first one (it was below the settings fields).

## 0.3.547
- **Trip map:** the map of a trip is **square** (as wide as high) and the route sits in its **middle**; it is dark in a dark design and light in a light design (like the location map); below it a **legend** shows what the colours mean (a scale from slow to fast in your speed unit, the start and the end). The texts of the trip card (points, hard braking, average while moving) show up again.
- **Driving style:** two by two on a phone as before, **one column** on a tablet and on the web.
- **Place names for older trips:** with the map info on, up to 1500 of the latest trips and 100 lookups per run (the next visit goes on).

## 0.3.546
- **Map info with place names:** the switch under *Settings -> System* is now *Show map info (map and place names)*. Switched on, the app also asks OpenStreetMap (Nominatim) once for the street and place of the start and the end of each trip and writes the name into the log book instead of the coordinates; the answers are kept, a name you typed yourself is never touched, and nothing is asked while the switch is off.

## 0.3.545
- **Updates keep the approval:** a package (a service, files, bundles) you allowed when installing it stays allowed when you press *Update*; the new description is approved with that click. Nothing is updated on its own, and a package you never approved stays unapproved. No second approval step after an update any more.
- **Coding, new layout:** the original code is ONE line (it scrolls sideways); below it the current bytes stand free of it - only a changed byte shows its old value (*was 2A*); a tapped byte opens one under the other its original bits and its current bits (typed or ticked) and the eight bits, each with a **note**; bits that belong together can be **grouped** (a name and a value as a number, like in the old dashboard); a dot marks bytes with notes. Everything looser. The original value can be changed by a person at any time (only a plugin's write keeps it).
- **Plugin tile in ONE line:** *Start/Stop*, *Info* and *Settings* on the left and the one main action on the right - *Update* when a newer version is offered (its version as a badge in the head), otherwise *Open*. The *More* menu is gone: the set-up guide, *Show in the bar* and *Uninstall* are on the settings page.

## 0.3.544
- **One Info page per plugin:** *Interfaces*, *Logs* and the debug switch are now one page, *More* -> *Info*: overview, what the plugin offers and uses (interfaces, files), then its log with the debug switch; jump links at the top, empty interface groups are left out. The old addresses lead there. The tile's *More* menu is down to *Set-up guide*, *Show in the bar*, *Info* and *Uninstall*.

## 0.3.543
- **Docs for plugins:** the short guide names `setup` and `advanced` and points to the full description; the pages that spoke of the old tile buttons (*Logs*, *Debug* ...) now say *More*.

## 0.3.542
- **Set-up guide, tidied:** step 2 has ONE token box with the two choices side by side (keep the existing token / make a new one; on a phone one under the other) and the settings below it; short step names; in step 3 the connection file sits in its own line with a light *Download* button and *Finish* is the one main action; the same gaps and the same *Back* / main action row on every step.

## 0.3.541
- **Set-up guide, existing token:** when the app has no token yet, step 2 also offers *Use an existing token* (one that is already in the file on the device). It must look like a Car Assistant token and may not be in use elsewhere; only its fingerprint is stored, and from then on it is fixed - only *Make a new token* replaces it.

## 0.3.540
- **Set-up guide in three fixed steps:** 1 check (address and VIN read-only, *Next* shut until both are there), 2 token and settings (*Make a new token*, or - when one exists - its mark and *Keep using the existing token*, compared with the fingerprint; the settings with the advanced ones folded; *Next* saves), 3 files and instructions (the connection file, the packages, the text, *Finish*). The token only travels inside the pages and is never stored. A setting may be marked `advanced`.

## 0.3.539
- **More, narrower list:** on a tablet or desktop the list at the left of *More* is about 310 px wide (310 to 330 px) instead of a share of the screen (about 380 px); the page gets the rest.

## 0.3.538
- **Plugin card in order:** three buttons with words - *Stop/Start*, *Settings*, *More* - and the one main action *Open* on the right. Everything else (set-up guide, bar, interfaces, logs, debug, uninstall) sits under *More*, each with a line of explanation; no icon-only buttons, no hover tips.
- **Set-up guide for plugins:** a manifest may bring `setup` (steps with text, the token, the connection file and the downloads on one page, after a check that an https address and the VIN are there). `{vin}` is a new placeholder of the connection file; a service finds `external_url` and `vehicle_vin` in `settings.json`.

## 0.3.537
- **Fix: the order of the navigation editor now also rules *More*.** The bar followed the order, but in *More* the pages of integrations (Coding, ...) were always listed after all fixed pages. Fixed pages and integration pages are now one list in the order you set (per car).

## 0.3.536
- **Pages of integrations: date and access codes.** New field type `date` (date picker, validated) and page option `order` (list sorted by a field, e.g. a history newest first); new field type `secret` for access codes: hidden until *Show*, empty field keeps the saved code, never in the search text, never given to a plugin, left out of the plain vehicle backup (*Backup with access codes* makes a separate file), and the system backup now says it contains them. A second list is simply a second page (see `docs/integrations.md`).

## 0.3.535
- **One list for the pages:** the separate *Integrations* group in the navigation editor is gone. An integration with a page sits in the same sortable list as the other pages, with its own switch; one added later joins at the end. Switching it off or removing it takes it out of the saved order, so the others keep their places.
- **Coding:** below the byte grid a selected byte shows one row with two windows (the original, fixed - and the new value as bits you can type) and the bit rows *Bit 0 ... Bit 7* with tick boxes; every tick changes the new value in the field of the row. A person can now change the original value at any time (only a plugin's write still keeps it).
- **Coding:** every control unit row is one line (address, name, sub-line, changed bytes; too long is cut with ...), also the values inside a row.

## 0.3.534
- **VIN as a key:** the VIN is typed in by a person in the vehicle data. A plugin can send `vin` through the Plugin API and it is only compared: a match shows *Confirmed by the car*, a different VIN refuses the request (`409 vin_mismatch`, nothing stored). A plugin never writes it.

## 0.3.533
- **Tappable page references on the page image:** a package can carry the position of each "page 137" on a page (`t/NNN.json.gz`); the reader lays a faint red area over it (strong on hover) that jumps to the page, using the page offset. Optional and backward compatible (see `docs/manual-package.md`).
- **Docs:** the example of an integration without code now lives in the folder `example-stations` (folder name = identifier, the package checker accepts it).

## 0.3.532
- **Simple manual package:** a zip with only numbered page images (`001.avif`, ...) is enough; `meta.json` and the text index are optional.

## 0.3.531
- **Manual with page images:** a manual can be imported as a package (zip with `meta.json`, page images and an optional text index); the reader shows the page as an image or as text, chapters can have sections, and a reference like "page 137" jumps to the right page using the stored page offset. The images belong to the car and are included in the vehicle backup and the system backup (see `docs/manual-package.md`).

## 0.3.530
- **CI fix:** the design tests read the stored accent colour and failed on a clean checkout (GitHub) because no database existed; each test now gets its own empty database.

## 0.3.529
- **Mouse pointer like in Home Assistant:** a plain arrow over the page and its text, a hand only over buttons, links and other things you can click, the text cursor only in fields you type into.

## 0.3.528
- **Fix, notifications:** a notification was never sent: the sender address the push library checks was rejected, so every send stopped before it left the server. Now it is accepted, and a test sends one to a local test server and checks what leaves.

## 0.3.527
- **Tick boxes:** the colour gradient of a ticked box now covers the whole box including its border, so no light flashes appear at the top and bottom edge; the glow ring around ticked boxes is gone for real.

## 0.3.526
- **Account card:** *Add passkey* now looks like the other small buttons (*Change*, *Set passcode*, *Add user*), and on a phone these buttons show only their icon.

## 0.3.525
- Under the address in *Settings -> System* a line says that passkeys and notifications are only switched on once an address is saved.

## 0.3.524
- **Fix, notifications:** registering a device crashed on the server (the text lookup had no language), so every phone ended with a generic error after allowing notifications. Now the device is saved, and a test covers the whole way from the key to the card.

## 0.3.523
- **One place for the address:** the external address lives only under *Settings -> System* (no longer moving to *User* when a port is set). Under *User*, passkeys and notifications show up only once that address is saved.

## 0.3.522
- **System page:** without a user the external address shows only the notice and one link (no dead form, no repeated sentence); the broker host no longer says "optional" twice; fields one under the other keep a clear gap.

## 0.3.521
- **Notifications:** the permission is asked first, straight from the tap (iPhone refused it after other waiting); a failure now says the step and the real reason; on an iPhone or iPad outside the home-screen app the button is replaced by the plain instruction to add the app to the Home Screen.
- **Tidier settings:** the address appears once (the field), the tick boxes sit level with the first line of their text without a glow ring.

## 0.3.520
- **Direct access, short:** the row now reads *On* (or *Off*) followed by *Port: 8099*; the long wording is gone.

## 0.3.519
- **Address with a fixed `https://`:** in *Settings -> System* you only type the host (`auto.example.com`); `https://` stands in front and cannot be changed, `http://` is refused. The field is one piece that also fits a phone.

## 0.3.518
- **System page on a phone:** the port of the direct access (for example `:8099`) no longer sits tight on the status badge; they stand side by side and, when narrow, one under the other with a gap.

## 0.3.517
- **Security headers everywhere:** the refusals that never reach a page (wrong API token, locked direct access, redirect to the sign-in) now carry the same headers (`nosniff`, referrer policy, content security policy) as every other answer.

## 0.3.516
- **Ready for the public:** `SECURITY.md` (how to report a vulnerability, what the app protects), `CONTRIBUTING.md` (rules, tests), issue forms for bugs and ideas, a pull request checklist, and the CI and license badges on the start page. The install page now starts with *Install from the repository*; the local app is the alternative.
- **Cleaned up:** two doc examples named a real car-service address and a head-unit brand term; they are neutral now. The internal working notes and the write-guard script are no longer part of the repository.

## 0.3.515
- **Security review of the ways in from outside:** a signed-in user who is *not* an administrator could download the full system backup (every user, token and car) or restore over it from the direct address, and change system-wide settings. These routes - backup, restore, factory reset, external address, map, fuel key, logs, source updates, language, units, design and colour - are now for administrators only (inside Home Assistant nothing changes). Personal preferences, notifications and list size stay open to everyone. A test covers it.
- A GPX file is now read with the hardened XML parser (like the EPUB import).
- The *Back to the original* button of the design is gone again (it was meant for car icons, which have the bin next to them).

## 0.3.514
- **The app icon is fixed, the cars have their own:** the icon of the app itself can no longer be replaced - its coloured frame follows the colour of your design (Classic red keeps the original red-to-green). Every car keeps an icon of its own (logo or photo) that gets the same frame in the design's colours; it is the car in *More* and the favicon, iPhone and web-app icon of that car's pages. There is no icon per user.
- A car's own icon can be removed again in *Settings -> Design -> Icon* (the bin next to it): the car then wears the original icon.

## 0.3.513
- **Your own icon gets the coloured frame:** a logo or photo you upload for the app or for a car (Settings -> Design -> Icon, or the icon in *More*) is put into the frame of the real icon - dark tile, rounded corners, red-to-green edge - and from it the app makes every size: browser favicon, iPhone home-screen icon, web-app and Android icons. The same icon shows in *More* and everywhere else, so a car can wear its own brand logo.

## 0.3.512
- **One click for packages with code:** the page of a package with a service, files or a page of its own now shows *What this package will do* (program, requirements, addresses it answers on, what it connects to, files) **before** anything is installed, and its one button *I trust it - approve and install* installs and approves in one go. No second step afterwards. Only an administrator can do it; a package without code keeps the plain *Install*. A later update that changes the description still needs a new approval.
- **First start:** the first page now asks for the language **and the design** (with the colour wheel) before *Continue*.
- The *Auto* tile has a neutral grey edge now (the old edge flickered between dark and light designs).

## 0.3.511
- **Design page:** *Your colour* now sits inside the *Colours* card, right below the designs, and shows only while *Light*, *Dark* or *Auto* is chosen. The designs are simply called *Light*, *Dark* and *Auto* (*Classic red* stays).

## 0.3.510
- **Fewer, clearer designs:** *Classic red* stays exactly as it was. The other designs (Ocean, Sunset, Light blue, Light, Day / night) are replaced by three that take your colour: *Light + colour*, *Dark + colour* and *Light / dark + colour* (follows the device). A design you had chosen moves to the nearest one and keeps its colour (also per car and per user). The files of a theme of your own in the data folder keep working.

## 0.3.509
- **Colour presets:** the ready-made colours are real circles again (a general button height had stretched them) and larger on touch screens (phone, tablet). The wheel itself works with finger and mouse.

## 0.3.508
- **Your own colour:** two new designs, *Dark + colour* and *Light + colour*. Pick any colour on a colour wheel (or type a value, or tap a ready-made one): the whole app follows at once and the colour is kept for everyone. From the one colour the app works out the button gradient, the light shade for text and the text colour on a button (white or dark, whichever stays readable); the lightness is kept in a range that suits the background. Green, amber and red for done, soon and overdue never change. The pages a package shows (frames) take the colour too.
- **Plugin sources:** the closed *Add source* card had an extra strip below its row; now the space above and below is equal.
- In light designs the last odometer drum uses the accent colour with a readable text colour.

## 0.3.507
- **"Connector API" is now the "Plugin API"** in every text, page and doc (the address `/api/v1` and the file `docs/api.md` stay, so nothing breaks). The page about integrations now says clearly: an integration has no API and no token; only a plugin connects the outside and uses the Plugin API.

## 0.3.506
- **Start page with a documentation overview:** the README now lists every document in three groups (use it / connect your own / work on the app) with one line each, and `docs/README.md` is the same list inside the folder. English and German are kept in step; a test fails when a page has no German twin or is missing from the start page.

## 0.3.505
- **Architecture page** (`docs/architecture.md`): three diagrams that GitHub draws by itself - the whole system, the way of a plugin from the outside to the page, and sources / packages / services for plugins and integrations - plus the steps to build your own.
- **Examples:** a new example of an integration without code (`docs/examples/integration-pages`) and an overview page for all examples; a test keeps every relative link in the docs and every example package readable.
- **Checked the background connections:** the worker loop keeps going when one job (MQTT publish, reminder check) fails; two new tests prove it.

## 0.3.504
- **Documentation tab of the add-on rewritten:** first steps, what the app does, every option, who can reach it (port and user), MQTT, privacy (what is online only when you switch it on), foreign-code services, backup. Every link is a full address now (Home Assistant cannot follow relative ones). Doubled sections are gone, the old `external_url` / `access_password` hints too.
- **Screenshots page** (`docs/screenshots.md`, linked from the README): the app in use with the demo cars, desktop and phone, English and German pictures. A test keeps the links and pictures from breaking.

## 0.3.503
- **Vehicle passport:** the unit was shown twice (in the label and in the value); now only in the value. Tank size and oil amount follow the units of *Settings -> Region* (gallons for US / UK).

## 0.3.502
- **Quiet log:** with the log level *warning* or *error* the add-on no longer writes its "Starting Car Assistant" line. The few lines of the start-up system before it (s6) come from the Home Assistant base image and cannot be switched off.

## 0.3.501
- **Roadmap tidied:** units, notifications per user, reminders from integrations and Coding are marked as done; what is next is listed.

## 0.3.500
- **Trips:** the "more" button loaded further trips into the km counters; fixed. Adding a km counter is a plus in the heading of the counters (the panel opens right under it); the text button below the list is gone.

## 0.3.499
- **Trips:** the add panel is titled *Add a trip manually*, has more air below it and its save button on the right. A trip is checked for sense: not in the future, not more than 3000 per trip, the end time not before the start time. New km counters no longer offer the kind *Tax* (existing ones keep it).

## 0.3.497
- **Home, first steps:** *Connect the car* (no bracket text) opens the plugins of the car directly.

## 0.3.496
- **Fuel:** the button to the evaluation in the header is gone - the evaluation has its place in *More* (and may be switched off), and the header keeps export and add.

## 0.3.495
- **Notifications only on https:** the switch and the test button for browser notifications appear only when the page is opened through its https address; on any other address the card says where to go (your external address) instead of offering something that cannot work.

## 0.3.494
- **Service and Parts:** a period with only one card shows it across the whole row instead of leaving the right half empty.

## 0.3.493
- **Docs:** the plugin guide points to tools with a page of their own (`kind: "frame"`, also for integrations with a service).

## 0.3.492
- **MQTT sensors in the Home Assistant configuration of the add-on:** *Sensors in Home Assistant (MQTT)* is now an option under Settings -> Apps -> Car Assistant -> Configuration (switch on, and optionally the host, port, user and password of an own broker). The switch in the app still works; what is set there wins.

## 0.3.491
- **MQTT sensors can be set up in one go:** the switch *Create the sensors in Home Assistant* is always shown (Settings -> System), and the first own broker you enter switches the sensors on - no second visit to find the switch.
- **Saving the MQTT settings no longer fails** when the broker cannot be reached (switching the sensors off used to end in an error page).

## 0.3.490
- **Tyres like every other list:** the sets sit in two columns (one on a phone), a tap on a set opens it for editing in place (*Cancel*, *Delete*, *Save* under a line, right), the facts fit the half-width card and the list loads in batches with the chosen size. Tyre pressure: one row per load, heading left, front and rear next to it.

## 0.3.486
- **Tap a card to edit it in place:** on Service, Parts, Appointments, Mods and Tasks a tap on a record card turns its fields into inputs; underneath, below a line, *Cancel*, *Delete* and *Save* (right). Escape or *Cancel* closes it again. The *Edit* button is gone.

## 0.3.484
- **Vehicle passport:** every *Save* in edit mode saves everything that changed and falls back to the passport view. The VIN sits in an engraved slot - one unbroken line, scaled to fit, with the copy button inside the slot.
- **"Service book" is now simply "Service"** (tab, module, page title).

## 0.3.481
- **Pages of a package are pages of their own (no iframe):** the entry in *More* opens the page of the package's service as the whole window; Car Assistant only puts a head on top of its HTML - back to *More*, the name of the package and, at the right, its version (no script, not fixed, follows the design of the car). The page gets language, car, units, design and the addresses of the design variables, the kit and the OpenStreetMap tiles (`/tiles`). Replaces the embedded frame of 0.3.475.

## 0.3.480
- **Trips like in a logbook:** a trip card shows only the essentials (date and time, route, distance); tap it and the whole trip opens - facts, map, speeds, driving style, edit. On top three figures for the last 30 days (trips, distance, drive time).

## 0.3.479
- **Trips as cards:** every trip is a card (two columns, one on a phone) under a heading per period - *Today*, *Yesterday*, *This week*, *Last week*, then the month - with category, duration, average speed, odometer and purpose; the title of a recorded trip opens its map and driving style. Search runs over all trips, the next batch loads while scrolling. The km counters are cards, too. **Export** (download icon): choose everything, last 7 / 30 days, this or last month, this or last year or your own dates, as PDF or CSV; the GPX import sits there as well.

## 0.3.477
- **An integration may carry a service** (for tools with a page of their own, e.g. an editor): same approval as a plugin's service, but no token, no `CA_API_URL` / `CA_API_TOKEN` and no Connector API. Its `frame` pages and its entry in *More* exist only while the service runs; the version of the package is shown at the right of the header. Plugins with a service can show frame pages as before.

## 0.3.476
- **Design contract:** one page (`docs/design-contract.md`) says what stays the same in every design, page and package - identity (name, slogan, colours, fonts, logo, banner), the variables everyone can rely on, the rules a design must keep, the components and page patterns. Tests keep it true: every design has all the variables and is readable (contrast 4.5 : 1 for text, 3 : 1 for accent and status colours). The *Sunset* design now has dark text on its orange buttons (white was too faint).

## 0.3.475
- **Frame pages for packages with a service:** a package can show a page of its own service inside the app (`kind: "frame"`, docs/plugins.md): the usual header with the package's version on the right, the page below it growing with its content, an entry in *More* while the service runs. The page gets language, car, units and design; the service gets `X-CA-Vehicle` / `X-CA-User` (no cookies), changing requests need `X-Requested-With: frame`. The design goes along as variables (`/frame-theme.css`) and as a small kit (`/frame-kit.css`), so such a page matches every design. The approval page says that the package brings a page with its own code.

## 0.3.474
- **Lists, one way (step 1):** a person chooses under *Settings → User → Lists* how many cards a list loads at a time - 10, 25 or 50 (a page loads faster with fewer); the next batch loads while scrolling. Service book, parts and fuel put a heading above each period (*Today*, *Yesterday*, *This week*, *Last week*, then the month) and show their cards in two columns (one on a phone).

## 0.3.473
- **Package page, clearer:** who and what at a glance (kind, version, author, source as chips), the description as one lead sentence with *Read more* for the rest, the settings listed as rows - label on top, help text below - with headings and notes where the package has them, files likewise, and the install button docked on the right.

## 0.3.472
- **Fuel page:** the fill-ups are cards again (two columns, one on a phone) under a heading per month, ten at a time - the next ten load while you scroll; search works over all of them. **Export** (the download icon): choose what to export - everything, last 7 or 30 days, this or last month, this or last year, or your own dates - as CSV or PDF.

## 0.3.471
- **Compact record cards:** the thin divider and the *Edit* button stay at the bottom right, but with less space around them (about 14 px less height per card).
- **Buttons stand out more:** every button and icon button has a clearer edge (a new design value `--btn-edge`) and the small icons in the lists show it permanently; the icon is white, not grey. The *Edit* of a card is a real small button, docked on the right edge of the card.
- **Small icon buttons** (the pencil and cross in lists) always show their outline and fill like the other buttons, not only when you touch them.
- **Edit:** under every record card (appointments, service, parts, tyres, extra work) the pencil is followed by the word *Edit* again - a lone pencil got lost. The small rows of the lists (fuel, modifications, trips) keep the pencil only.

## 0.3.464
- **Appointments:** the *.ics* button is an export icon (arrow down, round like the other icon buttons); the label stays for screen readers.

## 0.3.463
- **Extra work and list cards (design step):** the cards of every list (appointments, service, parts, extra work) have the same inner space (18 px) and the same distance (14 px) like all other cards; the *reset* row of an extra job has a short fixed field for the odometer and a pencil for editing (like every other record) instead of three dots.

## 0.3.462
- **Documents page rebuilt:** instead of a table with red *Delete* buttons, one card with a row per document - a coloured chip for its category (manual, invoice, insurance, registration, inspection report, other), the title with category, date and size beneath, a delete icon. Uploading is one button: fill in title and category, choose the file, it is uploaded at once. Empty state like the other pages.

## 0.3.460
- **CSS tidy-up (design step 3, part 2):** unused style rules (about 50 selectors of removed features such as the old car menu, source rows and equipment category editor) are gone, neighbouring rules of the same selector are merged and 13 later rules moved up into their earlier twin - all provably without changing any result. Checked by rendering 26 pages at two widths (28,000 elements) before and after: no difference. `tools/css_tidy.py` does the mechanical part.

## 0.3.459
- **A function that is switched off is really off:** it raises no hints and no notifications, shows nothing on Home (inspection, tyres, next service) and creates no sensors in Home Assistant, and its queries are skipped. The data stays and is back when you switch the function on again.

## 0.3.458
- **Home with only a name:** without a model line the line under the name stays free, so the car keeps its distance from the name (before, the car was glued to it). Without a number plate nothing is left free above the name.

## 0.3.456
- Setup, step 3: the intro says what is true now - the recommended functions are on, the others are switched on when needed, any time under More → Integrations (English and German).

## 0.3.455
- **Setup, step 3:** one list again, without the headings *Recommended* / *When you need it*: the functions most people need come first and are on, the others follow below with their switches off.

## 0.3.454
- **A new car starts with what most people need:** service book, appointments, fuel, documents, safety and report are on; extra work, tyres, modifications, parts, km counters, trips, manual and fuel stations are off until you need them (More → Integrations, or step 3 of the guide, which now shows two groups: *Recommended* and *When you need it*). The demo cars always have everything on.

## 0.3.453
- Step 3: the hint that the functions can be changed later is part of the intro card on top now; the button row holds just *Back* and *Next*.

## 0.3.452
- Step 3: the intro text is short and sits in a card with an info icon; the hint beside the buttons is shorter too.
- **Guide buttons:** under every step *Back* is on the left and the one main action (*Next* / *Save*) on the right, always in one line; in step 3 the hint about switching functions later sits between them (on a phone above the buttons).

## 0.3.450
- **Setup, step 3:** on a wide screen the list of functions runs in two columns.

## 0.3.449
- **Setup, step 3 (*What does this car need?*):** each row is one line again - icon, name with its short text, switch - instead of centred, stacked and in capital letters.

## 0.3.448
- **Navigation bar (phone and tablet):** while switching pages the icon of the new page was shown light red for a moment and then turned dark red. The gliding marker is its own layer during the page change and was painted over the icons; now every entry of the bar is a layer above the marker, so the icon is the same red the whole time.

## 0.3.447
- Internal: a local settings backup file is no longer tracked and is ignored.

## 0.3.446
- **Navigation:** the icon of the active page no longer fades from grey through light red to dark red when you switch pages - it is the accent red from the first frame.
- **Icon buttons (design step 4):** where an icon says it all, the button shows only the icon - delete (bin), save (check), cancel (cross), add a line (+) and the pencil under each card. The text stays for screen readers, there are no hover tooltips. Texts of the one main action and of important deletions (a car, a user) stay.

## 0.3.444
- Internal: the CSS helper passes the lint check.

## 0.3.443
- **Vehicle passport:** the selected passport line in the More list is no longer red; it is marked like every other selected row (a lighter background).
- **CSS tidy-up (design step 3, part 1):** 181 dead declarations and 35 empty rules removed (a later rule of the same selector always overrode them), colours that were written as hex values inside rules now come from tokens (`--on-dark`, `--black`, `--on-ok`, `--retro`, the season colours), no change in how any page looks. New helper `tools/css_tidy.py`.

## 0.3.441
- The car drawing of a new car (no photo yet) keeps its distance from the name and the model line on Home.
- **Page layout (design step 2):** every page header now has the same height (title row plus the line for the car's name), so content starts on the same line on every page - also on the settings pages. Record cards (appointments, service, parts, ...) use the same gap as the rest and keep their *Edit* on the bottom line. The round icon buttons (back, plus, switch ...) have the same glass look as the other buttons.

## 0.3.439
- **One glass button everywhere (design step 1):** every button - save, add, edit, delete, links and file pickers - now has the same translucent glass look with a light edge: 44 px, or `small` 36 px. The one main action is red glass, delete is a red outline. Only design tokens are used, so all designs (dark, light, frost, ocean, sunset and your own theme files) recolour the buttons; light designs get a brighter edge.

## 0.3.438
- **Tyres: the earlier view is back** (recommended-pressure card with a tab per season, a card per set), with the newer functions built in: pressure when fully loaded, a rear axle of its own (size and name) and the rear axle on the set card.

## 0.3.436
- **MQTT sensors reworked:** still off by default, and the switch only appears when a broker is found (Home Assistant's or your own). When on, a car becomes a device with many more sensors - ignition, locking, doors, windows, tyre pressures, battery, charging, temperatures, AdBlue, service - created only once a plugin delivers the value; rarely useful ones start switched off or as diagnostics.
- **GPS position in Home Assistant:** the car appears on the map as a device tracker (with speed, heading and time of the fix).
- Nothing is sent twice (only changes), *Send sensors again* sends everything once more, and switching the sensors off removes them from Home Assistant.

## 0.3.435
- **README intro reworded:** says what makes the app special - every document and all data of a vehicle in one place, including the data of the car itself.

## 0.3.434
- **Add-on logo:** *Car Assistant* in one line like the banner, the green slogan below it, the whole block vertically centred on the icon.

## 0.3.433
- **Original logo in the navigation:** the side bar always shows the standard logo and the slogan, never a car's icon or name. The car (with its own icon) lives in the *More* list only.
- **New banner and add-on logo:** *DRIVE · LOG · GO* sits under the name in the app's font, spread exactly from the C to the t of *Car Assistant*; same lockup in the README banner and the Home Assistant logo.

## 0.3.432
- **Documentation brought up to date:** add-on description (no recovery codes any more, km counters and fuel stations on their pages), plugin docs (the *Logs* page of each plugin), the vehicle file format (equipment, manual, loaded tyre pressures, rear axle).
- **Demo cars** (only them) get their own icon: the demo car's picture on a dark tile (1024 px, the largest an icon can be, the picture at its own pixel size), in *More*, on the home screen and in the lists.
- **Demo cars:** both demo cars (and the built-in demo) carry made-up equipment in all twelve areas with every status (standard, special, retrofitted, not fitted), codes and notes, plus loaded tyre pressures and a separate rear axle.
- **Documentation:** the user guide describes the new pages, the plugin documentation describes page details, reminders and plans; README and roadmap are up to date.
- **Home widgets:** *Attention*, *Vehicle data* and *Position* are now always one full row and cannot be made small (no resize handle); the demo cars follow this.
- **Plans for reminders (additive plan):** a reminder can carry a rotation (for example clean - additive 1 - clean - additive 2) that moves on with every refuel; its own page shows the next refuel, the rotation, *Correct the plan*, and the history with *added / not added*. The reminder can wait until the range gets low.
- **Integration pages (Coding) like the original:** every entry is a collapsible row with a short code badge, name, subtitle and the count of changed bytes; inside the part numbers, notes, the byte grid (original / current, changed bytes marked, tap a byte for its bits), the new value and notes to edit right there, *Save* and *New = original*; the other data behind *Edit data*. Search and *Only changed* sit on top.
- **Manual:** a new page *Manual* for every car: import a PDF (with a text layer), an EPUB or a text / Markdown file; chapters grouped like the original, a search with hits marked on the page, "Continue reading", "page 137" references you can tap, and an **EPUB export**. The file stays on your server.
- **Extra work (formerly Maintenance) like the original:** the current odometer on top with a status pill, a card per job (icon, interval, progress bar, last / next, a km field with *Reset*, a menu to edit), and a button to add ready-made jobs with guideline intervals. *Maintenance* is now called *Extra work* everywhere.
- **Tyres like the original:** a card per tyre set (*Mounted now* or a *Mount* button, a pencil), the tyre pressure as big tiles for normal use and fully loaded (front / rear), the front and rear axle sizes (a separate rear axle is possible), notes. The pencil opens the set data and the pressures.
- **Modifications like the original:** a quick-add line on top (*e.g. Dashcam installed* + *Add*), a plain list with a dot, a pencil (edit date, odometer, cost, note) and a cross (delete) per entry, and a search.
- **Logs per plugin:** the *Logs* entry in More is gone. Every plugin and integration has its own, simple log page (button *Logs* on its card): the switch for more detail, only ITS log lines, the calls it made (folded) and *Clear*. The old common log page leads to the plugins.
- **Fuel + fuel stations on one page:** *Fuel* now holds the station search (collapsed) on top and the fill-ups below, grouped by month in collapsible areas with slim rows, search, a pencil per fill-up (edit, delete) and a **+** to add one. The separate *Fuel stations* page is gone (the old address leads here).
- **Trip card like the original:** times and a *Route* tag on top, the distance big with duration / average / top speed, consumption chips (an estimate from the car's average and price), the route map with its points line, the *Driving style* tiles (acceleration, braking with hard brakings, average while moving, standing share) worked out from the recorded positions, and the GPX download. Without recorded positions the duration and average come from the entered times.
- **Trip card:** tap a trip to open its card - the distance big, duration, average and top speed, and the route on the map coloured by speed (blue slow to red from 130 km/h; drawn without a map when online maps are off), plus the GPX download.
- **Trips + km counters on one page:** *Trips* now holds the km counters on top (rows with the driven distance, edit, add, delete) and the trips below, grouped by month in collapsible areas with slim rows, search, a pencil per trip (edit, delete) and a **+** to add a trip by hand. Export (PDF / CSV) and GPX import sit in one collapsed area at the end. The separate *Km counters* page is gone.
- **Car card in More:** the switch button only shows when there is more than one car.
- **Passport head:** name, plate and *make model variant* on top, then one row of chips with year, fuel, power, gearbox and odometer, then the VIN. Those values no longer repeat as tiles in the groups below.
- **Vehicle passport:** empty fields are no longer drawn as "-" tiles (only what you filled in shows), the key numbers row is gone from the passport (still in the form), and the grid lines are drawn cleanly - a tile that stands alone runs over the full width.
- **Vehicle passport:** one even rhythm - every block starts 20 px under the previous one and every heading sits 8 px above its content.
- **Equipment:** the heading lines up with the other headings and shows the number of features next to it; the extra count line is gone.
- **Vehicle passport:** *Notes* sit above the equipment. In the vehicle form *Back up* and *Manage* are one tidy card (backup, archive, delete as rows with a short text and a light button); the archive button says *Reactivate* in German again.
- **Equipment:** the areas (Comfort, Seats, Controls, Lights, Lines & packages, Interior, Wheels & tyres, Technology & safety, Exterior, Infotainment, Driver assistance, Glazing & roof - twelve, translated in every language) are the same fixed set for every car and always there; they can only be moved up and down (arrow buttons in the area). Nobody has to add or edit areas, and there is no ready-made feature list: everybody adds their own features per area.
- **Buttons:** secondary actions are light, outlined buttons everywhere (delete is outlined red, no filled block) and button rows stay on one line; only the one main action of a page is a filled primary button.
- **Equipment:** every area has *Add a feature* and a **+** next to the title adds an area; a feature is removed in its edit form. *Next inspection* and *Maintenance* chips on the dashboard got icons; they are laid out like the top chips (left chip left, right chip right, coloured icon).
- **Passport:** a value that stands alone on the left (for example the odometer) now runs over the full width; the equipment rows are slimmer.
- **Equipment rebuilt like the original:** a search box and a count on top, every area is a collapsed row (icon, name, *n of m*) that opens to the groups *Standard / Special equipment / Retrofitted / Not fitted* with green, blue and red marks. Every feature has its own edit button on the right (text, code, status, and the category it belongs to - this moves it). The legend sits at the bottom in one line.
- **Car card in More** is now ONE block with the list: the car's own icon (the home-screen icon of this car, a bit larger) with its name and the switch on top, the vehicle passport as the second line under the name (no separate row), then the pages. Tap the icon to upload your own picture for this car (centred and cut to a full square).

## 0.3.359
- **Vehicle passport:** the car card in *More* (and the side list) shows the car name with a *switch* button on top (with one car it leads to the vehicle list) and the **Vehicle passport** underneath as a row like all others; the icon is a car seen from the front. The same fixed first row sits in *Manage navigation*. The VIN stands on top of the passport with a copy button. New **Equipment** list (categories with an icon, status standard / special / retrofitted / not fitted with green, blue and red marks, optional code such as a PR number, a neutral starter list, edit per category). The page icons in *Manage navigation* now look exactly like in *More*.

## 0.3.356
- **Navigation:** the first card of a car in *More* is now one fixed two-line card: car name and plate on top, its **Vehicle passport** (formerly *Vehicle data*) underneath. *Manage navigation* now holds the on/off switch of every page and of every integration (the separate *Integrations* card is gone); switched-off pages stay listed. The page icons are coloured glass tiles, the same everywhere.
- *Settings > System* is single-column on phones again. *My preferences* is now *Personal settings*.

## 0.3.355
- **System page tidier:** the port line is short (*Port: Off / On, protected by users*), the long "how do I make it reachable" guide is gone (it lives in the docs; **About -> Help** opens them on GitHub). Passkeys and web push are greyed out with *The external URL must be set first.* until an external URL exists.
- **Own icon:** any picture (PNG, JPEG, WebP, GIF, BMP, TIFF) is padded to a square without cropping or stretching.
- *Restore a vehicle from a backup* now sits at the end of the vehicle list.
- A car's own design now also applies on its *More* page.

## 0.3.354
- **Settings -> User redesigned** in the app's own look: one compact card per topic, rows with a small *Change* button instead of folding arrows, the sign-out buttons at the end. Recovery codes are gone (a forgotten password is set again in the Home Assistant panel). The explaining text is short and hidden when you already use the page over the port. With a port set, status, address and lock rules, design and touch feedback live under User; without a port they stay under System. Checkboxes are drawn in the design's own colour.

## 0.3.351
- *Settings -> User*: the status no longer claims that direct access is active when no port is set. Without a port it says that Car Assistant is only reachable through Home Assistant and that the login applies once a port is set.

## 0.3.350
- The address of the built-in icon changes with every app version, so a phone (and any cache in between) fetches the new icon after an update instead of keeping the old one.

## 0.3.349
- iPhone icon: the ring now follows the exact smooth shape iOS cuts out of a home-screen icon, so it is equally thick everywhere and the corners fit perfectly. (Remove the old home-screen link and add it again: iOS keeps the old icon.)

## 0.3.348
- **The system and every car are web apps of their own:** each car's manifest has its own name, icon, colours (its design) and a scope that ends at that car's pages, so a car can be put on the iPhone home screen on its own. Inside one car or the system the pages change instantly; another car or the system is a page of its own.

## 0.3.347
- **Icons for a phone that is not signed in:** the two addresses iOS asks for on its own (`/apple-touch-icon.png`, `/apple-touch-icon-precomposed.png`) were behind the login, and the page that says "locked" (port set, no user yet) named no icon at all. Both fixed: icons are served without a login (they show nothing about the cars) and every page names them. A car's pages still use that car's own uploaded icon.

## 0.3.346
- Login lock: the message now shows the real minutes of the setting (it always said 15 for passkeys and password recovery). The passkey round trip (register, sign in, replayed or forged answers refused) is tested with a software authenticator.

## 0.3.345
- **New app icons in the new look for every device:** the iPhone home screen gets a full square (iOS rounds it itself, no black corners), Android gets a maskable icon in the safe zone, browser tabs get a sharp SVG favicon. Every size has the same contour and the same distance between car and contour. Your own uploaded icons keep working (also as maskable).

## 0.3.344
- The slogan "Drive · Log · Go" is shown in the green of the app everywhere (side bar, About, login, locked page).

## 0.3.343
- The login page has the same look: soft red / green light, glass card, the logo with its moving lines.

## 0.3.342
- The page shown for a direct visit without any user is designed now: logo with the moving lines, soft red / green gradient, a clear "locked" badge. It needs no file of the app.

## 0.3.341
- No port is suggested anywhere any more (neither 8321 nor 8099): the texts say the owner chooses any free port in Home Assistant.

## 0.3.340
- README (English and German) brought up to date: plugins as the connection to the outside, sources and plugin services, tyre pressures, backups, demo, port and user rule, link to the plugin guide.

## 0.3.339
- About page: more effects - very fine lines with glowing red-to-green light streaks running towards the car, a slow breathing glow behind it and a gleam that glides over the ring (all switched off for people who prefer less motion).

## 0.3.338
- The car in the logo at the top left is a little smaller again (as before).

## 0.3.337
- About page: the logo is exactly as wide as the name below it; the lines behind the car are thin colour gradients (red to green) that disappear completely behind the car, with a soft light running along them.

## 0.3.336
- **New logo as a real vector graphic** (the car redrawn from the large original: sharp at any size): in the sidebar and on the About page, where it is shown large with faint red / green signals running along the lines behind the car (animated, switched off for people who prefer less motion). GitHub logo, add-on icon and title picture follow the same look; `docs/logo.svg` is the source.

## 0.3.335
- The demo plugin of the standard source is no longer offered in the plugin list (it only belongs to the two demo cars, which still install it themselves). The demo cars now have every vehicle field filled and recommended tyre pressures.

## 0.3.334
- The two demo cars (diesel, electric) start with every Home widget small. `tools/make_demo_vehicles.py` builds them that way.

## 0.3.333
- The logo tile at the top left has a stronger contour (the ring grows inwards; the size is unchanged). The list next to the page (*More*) no longer shows a Back arrow of its own.

## 0.3.332
- The hints under *Settings -> System* no longer talk about the removed add-on options (external address option, default port 8321).

## 0.3.331
- **Instant page changes:** a click on a link of the app loads the next page in the background and swaps it in without a browser reload (nothing flashes, styles and scripts stay loaded; the browser fades between the pages). Forms, downloads and the login stay ordinary page loads. Every answer also carries a `Server-Timing` header so the browser's network tab shows how long the app itself needed.

## 0.3.330
- **Faster pages:** settings are read once and remembered for a moment (a page opened about 30 database connections, now about 5), the database mode is set once instead of on every connection. On wide screens the plain Back arrow to *More* is hidden because the More list stands next to the page.

## 0.3.329
- The last traces of the removed add-on options (notify service, language, external address, MQTT switch) are gone from the code too; all of it is set inside the app.

## 0.3.328
- **Home Assistant configuration: only the log level is left.** Language, reminders to your phone, MQTT sensors and the external address are set inside the app (Settings / Integrations), so the options are gone. MQTT sensors are off until you switch them on.

## 0.3.327
- **Tyres:** recommended pressures per season (summer / winter / all-season tabs, front and rear axle, editable); below them the pressures the car reported last, if a plugin offers them (a red dash while none does). The tile "Stored at" is hidden when empty. Included in the vehicle backup.

## 0.3.326
- **Pages load faster inside Home Assistant:** the answers of Home Assistant and the Supervisor (currency and country, mapped port, list of entities) are remembered for a short time instead of being asked again on every page view.

## 0.3.325
- **Configuration simplified:** the option *Who may open the port* is gone. The port is empty by default; enter one (suggestion 8321) to reach the website from outside - this works only with a user (name and password). Defaults are now empty/off, log level `error`.

## 0.3.324
- `tools/check_plugin.py` runs again with plain Python (the encryption library is loaded only when a secret is really stored).

## 0.3.323
- **The configuration in Home Assistant is tidied up:** the old shared-password option is gone (a direct visit needs a user of the app, nothing else); the remaining options have short, plain names and descriptions in German and English. Direct access without any user shows the page that explains it.

## 0.3.322
- **Value tiles on Home:** a plugin or integration can put small tiles on the Home page (`tiles` in `plugin.json`): the value comes from a raw signal it delivered or from a standard number of the API, with unit and decimals. A tile shows only while the plugin runs and a value exists; it can be moved, resized and hidden like any widget.

## 0.3.321
- **Secrets are encrypted in the database:** the passwords of a plugin's settings and the access key of a source are stored encrypted (key in `secret.key` in the data folder, readable by the app only, not part of a backup). Old plain values are still read and sealed the next time they are saved.
- **Menu entry *Logs*** under *More* leads to the logs, traffic and debug page of the car.
- The public packages (Coding, Webradio, Fuel additive) have an icon, a description text and their interfaces now (versions raised in the sources repository).

## 0.3.320
- **Who may open the port:** a new add-on option *Who may open the port* - `home_assistant` (only through the Home Assistant panel), `home_network` (also directly from your own network, VPN ranges included) or `everywhere` (also the internet); default `everywhere`. A user must always sign in, and without a user direct access stays locked. Home Assistant cannot publish a port "only to the home network", so the app looks at the address a connection comes from; behind a reverse proxy or tunnel it also reads the forwarded addresses and counts a request as internet when any of them is public. A direct connection that is refused now gets a friendly page that says why, not a bare line. *Settings -> System* shows the mode.
- **The configuration in Home Assistant is clearer:** the options are in a sensible order with plain names and descriptions (German and English), the old shared password is marked as such, the port has an explanation.

## 0.3.319
- **Files of a package:** a package may bring checked binary files (`files`: `.jar .zip .bin .json .txt .md .pdf`, at most 10, 8 MB each, 20 MB together, every file with sha256 and size - also named in `plugins/index.json`) that the app hands out itself, without a running service. They lie read-only in their own folder, are never opened or run, and go to signed-in people only (`/plugins/<id>/files/<name>`, `attachment`, `no-store`). They are listed with checksums on the approval page and the package page; a new version with other files needs a new approval; removing the plugin deletes them. **Bundles** build a zip on request from the package's files (fixed order and times, same bytes every time). Shown as the group *Files* on *Interfaces* and the settings page; `{file:name}` in `docs` becomes a link. `tools/build_plugin_package.py` and `tools/check_plugin.py` know about them.

## 0.3.318
- **Files for download:** a plugin lists files its service offers (`downloads` in `plugin.json`, under its routes); the app shows buttons on the settings page and the page *Interfaces*. Non-public routes also work for a signed-in person from outside (before: only from Home Assistant). Binary answers and `Content-Disposition` pass through the proxy (tested).
- **A plugin with a service AND a connection file has one token** (before, the file could not get one): shown once on setup, the same one goes to the service; *New token* updates both and restarts the service; *I already have the token* works for it, too.
- **New guide:** `docs/plugin-guide.md` - a plugin from nothing to a source in eight steps (folder, plugin.json, settings, Connector API, service, downloads, interfaces, check and publish).

## 0.3.317
- **A plugin is a connection to the outside:** the docs and the rules now say it plainly - to a car, a web service you log in to, a cloud account, a device, anything. The credentials are settings of the plugin (a `password` field); they are not part of a vehicle backup file. A service can state the hosts it talks to (`service.connects`), shown on the approval page (a change needs a new approval).

## 0.3.316
- **Interfaces page per package:** every tile has a button *Interfaces*: one page with everything a package offers or uses (sends to the app, reads from the app, offers itself, settings), declared in its `plugin.json` (`interfaces`, `docs`) and *seen* (really used: address, names of fields, how often, when - never values, always noted, removed with the package). The routes of a service, the pages of an integration and the connection file are listed by themselves. Also fixed: removing a plugin now also removes its watched traffic.

## 0.3.315
- **Existing token for the connection file:** on the settings page of a plugin with a connection file there is a second way next to *New token*: *I already have the token*. The typed token is compared with the stored fingerprint; if it matches, the connection file is downloaded again with this token - no new token is made. Wrong entries get a clear message and change nothing; the token is never shown or logged; administrator only; five wrong tries in 15 minutes stop further guessing.

## 0.3.314
- **Back is always there:** on wide screens the Back button was hidden on every page under *More* (the list at the left was meant to replace it). It now shows on every page that leads somewhere, on any screen size. The Logs page of a plugin always shows the plugin chips, also while it has no lines yet.

## 0.3.313
- **Settings of plugins are a page, with many more kinds of fields:** the pop-up is gone (also the access key of a source). *Settings* opens a page with a fixed *Back* to *Manage* (also on wide screens). New field types, rendered like the settings of Home Assistant: slider, radio buttons, checkbox group (`multiselect`), url, e-mail, time, date, colour, headings (`section`) and texts (`info`), plus `required`, `placeholder`, `unit`, and `show_if` (a field appears only while another setting has a value). Wrong entries are named and nothing is saved until they are fixed. A service gets typed values in `settings.json`. Up to 40 fields.
- *Manage* is one column again; the buttons *Install a file* and *Add a source* sit under the tiles of *Add*; *Sources* shows the add form last and the access key as a button.
- Pages that lead somewhere have a **fixed Back** (a package, the sources, debug, service approval, trip, report, library, widgets ...), never an address taken from a link.

## 0.3.312
- **Plugins and Integrations as tiles:** the three tabs are clearer. *Add* has the button *Update list*, *Manage* has *Check for updates* (it says what it found), *Sources* has no update button any more. Packages show as tiles with their icon (from the index of the source or the plugin), name, short text and state; "Install a file" and "Add a source" are tiles at the end. New (opt-in): *Settings -> System -> Package updates* reads the sources once a day.
- **Logs per plugin:** every tile has *Logs* and its own *Debug* button (more detail for that plugin only, until switched off); logs are kept for 1, 7 or 30 days (*Settings -> System*). Fixed the English tab name (*Manage* on both).
- **Range and tank:** the amount in the tank can be delivered (`fuel_amount`); an electric car reads its battery level for the per cent; litres / kWh show next to the per cent also without a range.
- **For plugin authors:** `tools/check_plugin.py` checks a package and names typos and wrong icons; `docs/icons.md` lists the icon names.

## 0.3.311
- **Watch plugins and services:** the *Debug & log* page has a *Traffic* view (while debug is on: every call of a plugin to the API and every request on a route of its service - time, status, address, size, duration, field names, never values) and shows what the add-on does with a service (install, pip errors, start, stop, crash with exit code and pause) - always, as lines of the plugin's own log, filterable per plugin and removed with the plugin.

## 0.3.310
- **Settings -> System tells the truth about direct access:** it showed *Off* whenever the old shared-password option was empty, even with a port set. Now it asks Home Assistant for the port and says: off (no port), on (protected by your users), on (old password), locked (port but no user yet) or unknown. A new text explains where what is set: the **port only in Home Assistant** (Apps -> Car Assistant -> Configuration -> Network), the **external address here or in the app options** (the option wins). The password option is marked as old - leave it empty and use users. The Home Assistant configuration texts say the same.

## 0.3.309
- **Plugin logs:** log lines now belong to their plugin (also the output of a plugin's service). *Settings -> System -> Plugin logs* sets how many lines each plugin may keep (200 to 20 000, default 1000; the oldest go first, one noisy plugin does not push out another) and can delete all of them. The *Debug & log* page can be filtered per plugin and shows who wrote a line. Removing a plugin deletes all its log lines.

## 0.3.308
- **Plugins with a service:** a plugin from a source may bring a program of its own that runs inside this add-on (no second container). Strict rules: readable text files only, sha256 of the index checked, an administrator approves a page that lists everything it does (a changed description needs a new approval), its own process, virtual environment and unprivileged user with limits, a clean environment (no Home Assistant token, no database), the Connector API as its only door to the app. Public routes (for example for the car) are passed on unchanged. Start / Stop on the plugin card; a crash restarts it with a growing pause; removing the plugin cleans everything. New: `tools/build_plugin_package.py` and the example `docs/examples/echo-service`. See docs/plugins.md.

## 0.3.307
- **Connection file for plugins:** a plugin manifest may carry `connection_file` (a file name and a text template with `{token}`, `{vehicle}`, `{url}` and its settings as `{key}`). When the token is shown (set-up or *New token*) there is a download button: the file already contains the token and the plugin's settings, so a device in the car only needs that file next to it. Lines with an empty value are left out. Nothing is stored or executed. The default of a setting may now be up to 200 characters (was 60).

## 0.3.307
- **Connector API:** events (`/events`, for example traffic signs read or town borders crossed, newest 2000 kept), a refuel a plugin noticed (`/refuel`, added to the fuel log, duplicates ignored) and the reporting interval (`interval_s` in `control`, set on the *Debug & log* page).
- **Vehicle file:** the file format is documented (`docs/vehicle-file.md`) with an example script - the way to bring a car in from another program.

## 0.3.306
- **Trips from the track:** positions a plugin sends to `/track` become trips of the log book on their own: a drive ends after ten minutes without a point; date, times, start/end place, distance and the route are filled in (marked as made from the track). Very short runs are dropped.

## 0.3.305
- **Preferences per user:** under *Settings -> User -> My preferences* every signed-in user chooses the car that opens first (or is asked); the touch-feedback switch is now saved per user as well. Everything not set follows the system settings.

## 0.3.304
- **Connector API, more connections:** gzip bodies; a track endpoint for drives (`/track`, many points, also sets the current position); raw signals (`/signals`) for anything without a standard field, shown on the Debug page; plugins can add, change and delete entries of an integration page (`POST /modules/<integration>/<page>`, for example the control units of Coding); new fields AdBlue level/range, oil level/warning and the current speed limit (also shown in the car data). Body limit 20 kB. See docs/api.md and docs/plugins.md.

## 0.3.303
- **Small things:** a round plus button (top right) on Integrations, Plugins and Sources; the offer *Add typical items* for maintenance tasks is gone (you enter your own); a video gets a stored preview picture (taken by the browser when you upload it), so the library no longer loads the videos just to show thumbnails. The preview is part of the car backup.

## 0.3.302
- Clean-up: the unused built-in package offer (code and page card) is removed.

## 0.3.301
- **Hidden widgets:** a widget switched off (eye) is really hidden on Home again; it only shows, dimmed, while you edit.

## 0.3.300
- **Webradio and Fuel additive in the list:** the built-in Webradio placeholder is gone - Webradio, Coding and Fuel additive now come only from the sources (tap *Refresh all sources* once). A package installed earlier from a file is taken over by its source when you install it from there; settings and entries stay.

## 0.3.299
- **Notifications per user:** under *Settings -> User* every signed-in user chooses their own Home Assistant notify service and which events they want: maintenance due, appointments, reminders of integrations (for example fuel additive), messages from the car, doors or windows open - plus a *Send a test* button. Everything is optional; nothing is sent until a service is entered and an event ticked. Each user is told about an item once in a few days. The general service of the add-on options keeps working as before.

## 0.3.298
- **Design per car:** in the vehicle data a car can choose *Like the system* or an own design (colour theme). It shows on the pages of that car; the system design stays the default everywhere else.

## 0.3.297
- **Pages of integrations:** an optional search box (`"search": true` on a page), a *Only changed* filter on pages with a hex comparison, and a tap on a byte shows its bits (old above, new below, changed bits marked). *Coding* and *Webradio* use the search (version 2 in the sources repository).

## 0.3.295
- **Reminders and dashboard widgets from integrations (first example: *Fuel additive*):** an integration can describe reminder rules - "again after N kilometres" or "after N refuels", with the numbers from its settings (setting defaults are new). The app counts from the odometer and the fuel entries; *Done* starts the count again. A running integration with a reminder gets a card on the *Fuel* page and a widget on the Dashboard (movable like every widget). Everything is optional: nothing happens until the integration is installed and running. The package *Fuel additive* is in the sources repository.

## 0.3.294
- The start page `/` (where a car is chosen) preselects no car any more: the side bar names none (name and slogan then sit centred next to the logo) and the bar has no car pages until you choose one.
- Side bar: under the name the slogan *Drive · Log · Go* always stands, and below it the car the navigation belongs to (with the change-car icon) in its own fixed line, so nothing jumps between pages any more; the logo is bigger in the wide side bar so the three lines sit next to it.

## 0.3.290
- *Report* (Auswertung) has its own colour (teal) in the menus; purple now belongs to integrations and plugins only.

## 0.3.289
- **One list of integrations:** *Fixed integrations* is now just *Integrations* and also holds the integrations you installed (Coding, Webradio, ...), each with its switch: off = stopped (page and navigation entry gone), on = running. The cards with the details (open, bar, settings, remove) stay below.
- **Integration pages in the navigation bar:** a running integration with pages can be put into the bar (button *Show in the bar* on its card under *Manage*, or in the *Navigation* editor) and taken out again; in the bar it shows its own icon and name, otherwise it is listed in *More*. The card of an integration shows its own icon and translated name, an *Open* button, and *Settings* only when it has settings; the buttons of integration and plugin cards are icons only (the name is in the tooltip).

## 0.3.286
- **Integrations can describe pages (page modules):** a package may bring pages with typed fields (text, number, yes/no, choice, web address, hex), an icon, translations and - for hex values - a byte-by-byte comparison with an original that is written once. The app draws and stores them per car (part of the vehicle backup); a running integration shows up in *More*, a stopped one disappears. A plugin of the car reads the entries via `GET /api/v1/vehicles/<id>/modules/<integration>/<page>`. Official examples in the sources repository: *Coding* and *Webradio*. See `docs/integrations.md`.

## 0.3.284
- **Package pages:** the links to a package and to the sources page no longer carry a `?back=` address in the query; *Back* is worked out from the page itself. (Opening a package page gave a *400 Bad Request* in Home Assistant for one setup.)
- **A video without a photo:** a first video can be uploaded without any photo; the car choice and lists then show the standard car until a photo is added.

## 0.3.283
- **Photo and video as a slider:** the library of the photo / video window (Dashboard and vehicle data) is no longer five small columns but one row of bigger pictures that you push left and right, to choose or delete the right one. *Save* stays at the very end of the page. The pictures fill their tile completely (no bars above and below). Up to **10** files per car instead of 5.
- **Dashboard icon:** the Dashboard tab and entries use a speedometer instead of the house.
- **Widgets with one more line:** *Service* shows how far it is to the next service (or how long it is overdue), *Fuel / Charging* the price of the last fill-up, *Last trip* its duration (when start and end time are known) and *Security* the first open door or window.

## 0.3.277
- **Add button at the top right:** on the list pages (service book, fuel, trips, counters, parts, tasks, appointments, tyres, documents) *Add* is now just a round plus button at the top right of the page header, always the last one on the right; it opens the add form (and closes it again). The extra *Add* card above the list is gone. *Add typical items* (tasks) moved out of the header: it appears in the empty task list.

## 0.3.275
- Widgets: less padding inside the tiles (10 / 12 px instead of 14 / 16 px, 8 px between title and value, a smaller icon chip of 28 px); the gap between the tiles stays.

## 0.3.273
- Live updates: when the car reports a new odometer value the drums just count on, without the roll-in effect (the effect plays only when the page opens).

## 0.3.272
- Video previews in the photo / video window show the middle of the video instead of its first frame (taken by the browser, nothing is stored or changed).

## 0.3.271
- **Photo / video window:** it is now a page of its own over the whole screen (no window in a window) in the theme's own background, readable in light and dark themes; the cards scroll like any page, the close button stays at the top right and *Save* is the last thing at the very bottom.

## 0.3.265
- **Big photos are compressed instead of refused:** JPEG / WebP photos from 2 MB on are shrunk when saved (scaled to 1920 px, upright, metadata removed, quality lowered step by step until it is below 10 MB); a photo of up to 40 MB is accepted for that. Smaller photos, every PNG and all videos are kept exactly as uploaded. JPEGs are decoded in a reduced size, so even a 100 MP photo needs little memory. Also: with a video picture the maintenance / inspection boxes no longer overlap the odometer below.

## 0.3.263
- **Widget settings:** while editing the page every widget that has settings gets a pencil button next to the eye. It opens a small window with its settings (the odometer: *Look* - drums or tile); changes apply and save at once. The mechanism is generic, so more widgets can offer settings later.

## 0.3.262
- **Odometer as a widget with two looks, both inside the normal tile, the drums over the full width with the unit on the digits' baseline in the same row (the drums scale with the size of the widget; no service line in the widget, that stays under the car picture):** as soon as the car reports a range (it takes the place under the car), the odometer moves into the widgets. While editing the page, a button on the widget switches between the *Drums* look (free, with the progress line, wide) and the *Tile* look (framed, small); the choice is saved per car and is also in the widget list (edit page).

## 0.3.255
- Odometer drums: the last three units now tick up while the drums roll in (done in about a second instead of two), and the roll-in itself is a little slower and smoother.

## 0.3.254
- The odometer drums now play the last three units of distance after the roll-in (e.g. 179,997 -> 180,000), a few text changes in about a second; off with *reduce motion*. The drums follow the server units (miles shown as miles).

## 0.3.253
- Odometer drums with a thin progress line and "to the next service" underneath (the task that is due first by kilometres; "overdue by" when past due). No frame around it.

## 0.3.252
- **Odometer as drums:** the odometer on the dashboard is now shown like a real car counter - one dark glass cell per digit, the last digit in the accent colour, with a short roll-in when the page opens (off with *reduce motion*).

## 0.3.251
- Home picture with a photo: one box alone in its row sits centred (and still reaches into the picture); more air between the boxes and the model line above and between the boxes and the odometer below. Checked with 0, 1 and 2 boxes above and below.

## 0.3.250
- Home picture: the status boxes above and below the photo reach into the picture again, with the glass effect (the 0.3.244 fix had removed that). The photo still never covers the name or the model line when there is no box above it, and the odometer card no longer docks into the boxes below a photo.

## 0.3.249
- Fixed: the *Edit photo / video* button on the dashboard picture jumped to the right when pressed (the press effect replaced its centring). It is now centred without a transform.

## 0.3.248
- **Photos are shrunk on upload:** JPEG and WebP photos are turned upright, scaled down to 1920 px on the longest side and stripped of metadata (GPS position, camera) when they are saved. PNG pictures (cut-outs with transparency) and videos stay untouched.

## 0.3.247
- The *change car* icon next to a car name (page title, dashboard, and now also the side bar under the logo) is just the symbol, without the round button.

## 0.3.246
- With two or more cars the *change car* button now sits right next to the car name under the page title on every page (not only on the dashboard).

## 0.3.245
- The project slogan **Drive · Log · Go** (the same in every language): under the name in the side bar when no car is chosen, on the About page, and in the READMEs and the add-on description.

## 0.3.244
- **Home with a photo:** an opaque photo no longer reaches over the model line under the name, and the maintenance / inspection boxes below it no longer overlap the odometer card (the overlap is only for cut-out pictures and the default car).

## 0.3.243
- The logo always leads to the start page `/` (no address of its own): the dashboard with one car, the choice of cars with several.

## 0.3.242
- **Home with little data:** a new car shows a *Get started* list (odometer, first fill-up, service entry, connect the car) instead of an empty page; a single small tile that would sit alone in its row now spans the full row; the fill-up tile no longer shows a lone unit when there is no amount.

## 0.3.241
- Vehicle list at the start (two or more cars) is only a choice. Adding, restoring, saving and deleting cars now live only under **More -> Vehicles**; the vehicle switcher no longer has an *Add vehicle* tile. Without any car the welcome page still offers *Add vehicle*.

## 0.3.240
- **One source, both kinds:** a source (one repository) now always serves Integrations and Plugins alike - it appears in both tabs, is read for `integrations/` and `plugins/` in one go, and is deleted as a whole. Existing sources were put into both lists.

## 0.3.239
- **Vehicle list** (several cars) is now just a choice: no plus button at the top, no restore box, no download/delete buttons on the cards and no hint at the bottom. Adding, restoring, saving and deleting live in the vehicle switcher, *Add vehicle* and the vehicle's edit page. With one car you still land on its dashboard.

## 0.3.238
- **Sources:** a source you did not name gets a clean name (`owner/repository` for GitHub, or the name from its root `index.json`) instead of "github.com". One tick adds it to both lists (Integrations and Plugins). The index files are read more leniently (`{"packages": [...]}`, a bare list, the kind's own key); entries that were left out (e.g. an invalid id) are shown on the source with the reason. The *Add* page now lists everything the sources offer, with already installed packages marked, plus the *Update* button and a hint.
- Vehicle form and data page: **HSN / TSN** now sit right next to *Type / generation*.

## 0.3.237
- **Units everywhere:** distances, volumes and prices per volume are now entered AND shown in the units of *Settings -> Region* in every list and form (service, fuel, trips, counters, parts, tasks), in the vehicle form (odometer, range levels), in the report (mpg, miles), in due texts and notifications, and in the station search (radius and distances). Everything is still stored in km / litres / price per litre; typing a value and saving it unchanged keeps the stored value. Electric cars keep kWh and money.

## 0.3.236
- **Settings -> System** reworked, more compact: one *System* card (version, data, Home Assistant, MQTT, reminders) with the test tools folded away; *Sign-in protection* with the two choices side by side; *Online services* (map, fuel prices) in one card; *Backup* with restore and reset folded away.
- New: **External address (URL)** - enter the address you reach the app from outside (an address set in the Home Assistant app option wins and is shown read-only). The field is locked until a user exists, with the reason and a link (otherwise anyone on the internet could read your cars), and a short how-to explains the port in Home Assistant, the user, the HTTPS reverse proxy and where to enter the address.

## 0.3.234
- Settings window: the fields first, then the token, and *Save* at the very end - it saves everything in the window at once and closes it. What you save lives in the plugin (per car) and is part of the vehicle backup (long notes included); only the package itself is not.

## 0.3.233
- Plugin and integration cards have exactly three buttons: *Start / Stop*, *Settings*, *Uninstall*. *Settings* opens a window with everything the plugin lets you change (text, text area, password, checkbox, number, choice - each with an optional help text) and its connection token; the values are saved with the plugin only after *Save* ([docs/plugins.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/plugins.md)).

## 0.3.232
- Plugin cards on a phone: the four buttons are icons only, equally wide in one row (the labels stay as tooltips and for screen readers), nothing overlaps on narrow screens; the source line wraps instead of being cut.

## 0.3.231
- The plugin cards show who made the package and which source it came from (*by Matze89x · from Car Assistant*, or *own upload*). The Debug card at the bottom of Plugins is gone: debug moves into the plugin that offers it.

## 0.3.226
- Plugin and integration cards redesigned: icon, name and a state pill (green and beating while it runs), the description, the settings, and ONE row of buttons - *Start / Stop* as a real button (green *Start*, plain *Stop*), *Save*, *New token*, *Uninstall* (icons only on a phone).

## 0.3.225
- The navigation stays on the first *Add vehicle* page (it was hidden there); only the guide's own `/setup` pages have none.

## 0.3.224
- About: the closing text now says what the app is - practical, handy, only the functions you really need.

## 0.3.223
- Fix: after a factory reset the standard source is back, like on a fresh install (it was missing); it can be removed again when nothing is installed from it.

## 0.3.222
- *Just have a look* is the single entry for the demo cars (no second list with the same cars). It shows only while the standard source is in your list: remove that source and the entry is gone - there is no connection, so no demo.

## 0.3.221
- **Just have a look, for real:** *Add vehicle -> Just have a look* asks once (it goes online), reads the standard source, restores the demo car from it, installs the *Demo connector* plugin from that source and switches it on. A generic scenario player then sends a report every 5 seconds through the normal interface (`/api/v1`, with the plugin's token): parked, get in, drive (position, odometer and level change), stop, get out, sometimes a fault; an electric car plugs in when its battery is low. Only a plugin installed from a source is played, never an uploaded one. *Start / Stop* on the plugin card parks the car for good - nothing is sent and its token is refused. The built-in demo code is gone; the made-up data lives in `tools/demo_data.py` and the two demo cars in the sources repository.
- *Add vehicle* offers the cars of your sources (`vehicles/index.json`, `vehicles/<id>.zip`) and restores them like an uploaded backup; it also shows the restore on the very first start.
- A vehicle backup now also carries the car's own app icon and its debug switch.
- Back leads to the page you came from when you open *Sources* or a package from *Add*.

## 0.3.220
- The car switcher and the confirmation dialogs have their own solid surface, so they are readable on the light designs too (the text was dark on a dark veil).

## 0.3.219
- Restoring a vehicle backup of a car that is already here (same identity or name) asks first: *Replace the data* (the car keeps its address; a copy of its current state is saved first) or *Add as a copy* (name and address get a number) or cancel.

## 0.3.218
- The *Back up* button on the vehicle cards is a solid green circle like the red bin next to it (it was almost invisible).

## 0.3.217
- The *Vehicles* page has a *Back up* button on every car and a *Restore a vehicle from a backup* row.

## 0.3.215
- *Fuel log* is now *Fuel* (and *Charging log* is *Charging* for electric cars). When the fuel stations function is on, the nearby stations with prices sit at the top of the Fuel page (search around the car or around you, online only after you press search); the fill-up history follows below.

## 0.3.214
- **Vehicle backup:** *Vehicle data -> Back up this vehicle* downloads everything of ONE car (data, files, settings, connection tokens, the settings of its integrations and plugins - not the packages); *Add vehicle -> Restore* creates a new vehicle from it. Integrations and plugins come back switched off; a missing package is shown as *needs the package* with an *Install* button or the hint which source to add first. Backups carry a format number; from 1.0 on every older format stays restorable ([docs/backup.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/backup.md)). The system backup (with users) is separate and now has a format number too.
- Two demo vehicles (diesel, electric) as vehicle backups for the sources repository (`tools/make_demo_vehicles.py`).

## 0.3.213
- *Add* of Integrations and Plugins ends with an *Add source* row that leads to the Sources tab.

## 0.3.212
- The "Under construction" notes are gone from the Add pages of Integrations and Plugins.

## 0.3.211
- Sources inside the tab strip: *Integrations* and *Plugins* each have their own *Sources* tab with their own list (server-wide, for every vehicle). One address can be in both lists; taking it out of one list is refused while something of that kind is installed from it.
- Fix: the update note showed on every card (a name clash in the template).

## 0.3.210
- Sources, for real: a source is a GitHub repository (or an https address) with a fixed folder rule - `integrations/` and `plugins/`, each with an `index.json` (id, name, description, version) and one folder per package with its `plugin.json` ([docs/sources.md](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/sources.md)). Nothing is requested on its own: only on *Update*, when adding, opening, installing or updating.
- *Add* (per vehicle) lists the packages of all sources; tap one to read it, then *Install*. Installed packages live under *Manage*: settings, *Update* when the source has a newer version, *Active* on/off (a switched-off plugin's token is refused), *Uninstall*.
- A source can only be deleted when nothing installed from it remains. Private repositories: optional read-only access key, stored on the server and never shown.
- Factory setting: the first source is the project's package repository `ha-car-assistant-sources` (*Restore the standard source* brings it back).

## 0.3.206
- Home-screen icon (built-in): a full square with a thin red-to-green ring just inside the corners iOS cuts, instead of a framed picture with a wide black margin. Favicon and sidebar logo are unchanged.

## 0.3.205
- iOS home screen: the 180 px icon has no transparency at all (iOS paints it black), the page names its size, and the two addresses iOS asks for by itself (`/apple-touch-icon.png`, `-precomposed`) are answered.

## 0.3.204
- Sources are one list for the whole server: the *Sources* tab of Integrations and Plugins opens it for every vehicle (add by https address, remove with confirmation). Only the address is stored, nothing is requested. *Add* and *Manage* stay per vehicle.
- Long lists load 5 at a time while scrolling (on every width; it keeps loading until the screen is full).

## 0.3.199
- Touch feedback: the invisible switch is fully transparent and clipped to the tab's rounded shape.

## 0.3.198
- Touch feedback, third try: an invisible system switch now lies over each tab (and the *Try it* button), so the finger itself toggles it - newer iOS versions ignore haptics triggered from script.
- Fix: the scroll loading of long lists had been dropped from the script in 0.3.191 - restored, and a test now guards the script's features.

## 0.3.197
- About: the story and the closing line are one short text; the coffee note is shorter.

## 0.3.196
- About: the story is now two short sentences.

## 0.3.195
- About: the story behind the app (spare-time project, built partly alone and partly with Claude Code, with love for detail and practical use).

## 0.3.193
- Car switcher: photos run edge to edge with the card's rounded corners and fade softly into the card; the default car stays centred.

## 0.3.192
- Spacing of multi-line values: the label sits at the first line (System), units like *L/100 km* never break apart.

## 0.3.191
- Touch feedback now fires from the real click on the label of the hidden switch (the way that works on iOS); a *Try it* button in Settings -> Design.
- Fixes: status badges on System no longer overlap, space above the currency field on Region.

## 0.3.190
- Long lists (service, fuel, trips, appointments, tasks, tyres, parts, counters, documents) show 10 entries and load the next 10 while you scroll; the count reads "10 of 134 entries". Without script the Next button stays.

## 0.3.189
- Touch feedback: on an iPhone (iOS 17.4+) the bottom bar gives a soft tap like the keyboard. Switch in Settings -> Design, on by default; other devices do nothing.

## 0.3.188
- One button, one definition: every button (also the ones in forms, system and tires) is 44 px / 15 px / 12 px radius from a single rule; the scattered overrides are gone. Tyre cards use the normal card padding.
- Type and corners follow a fixed scale (radii only as tokens, font sizes in 10 / 11 / 12 / 13 / 14 / 15 / 16 / 18 / 20 / 24 / 32 steps).
- One pattern each: the *Edit* link of every record (pencil + text, also on tyres), one `facts` list style (System page), report cards titled like all others, the navigation hint no longer says the same thing twice, plugin versions read `v1`.
- Faster and smaller: the default car picture is a 35 KB WebP instead of a 256 KB PNG, the sidebar logo is 9 KB instead of 25 KB, unused style rules removed.

## 0.3.186
- One size everywhere: fields 48 px, primary and danger buttons 44 px with the same type size and radius on every page.

## 0.3.185
- Design check of every page at phone, tablet and desktop width: only the System page pushed wider than the screen (a long status badge) - fixed.
- *Photo and video* is named the same everywhere; new user guide (docs/guide.md).

## 0.3.184
- Page changes: back to the short cross-fade (it ran for 80 versions without a white frame), now laid over a solid theme-coloured backdrop. The 0.3.178 variant let the old page vanish before the new one was drawn - a white flash.

## 0.3.183
- **System page in one readable column** (two only on very wide screens); duplicate rows removed.
- **About:** a new closing text - made with love for detail, free and without a subscription (EN and DE).

## 0.3.182
- **Integrations: both lists stay in sync live.** Switching a fixed integration off removes its page from *Manage navigation* at once (on adds it back); the order above still re-sorts the list below.

## 0.3.181
- **Photo and video has a Save button like every other box.** The two choices (Dashboard / car photo) are picked and saved together; adding and deleting files still act at once. The "saved right away" line is gone.

## 0.3.180
- Date and time fields no longer slide out of the screen on the iPhone (service book, from/to, every date).
- The odometer keeps proper air below the picture when there are no boxes under it.
- Car switcher: the close button's blue focus ring is no longer cut off.

## 0.3.179
- **Fuel prices (Tankerkönig) moved to Settings → System** as an optional, separate card with your own key. It is no longer an integration, there is no add-on option and no environment variable for it: nothing is built in, and nothing is sent to the service without your key.

## 0.3.178
- Page changes: the old page stays until the new one is ready and is replaced at once on a solid background - no cross-fade of the whole page any more (its additive blending can flash bright/white on glass surfaces).

## 0.3.177
- Fix: the sidebar jumped by one line on pages without a car (the version line was removed there); the title now always keeps its second line, so switching pages no longer flickers.

## 0.3.176
- Ground glow under the car only for the default car and PNG photos - never behind JPEG photos or videos.
- Fix: a photo on the Dashboard now shows the one picked *for the Dashboard* (it showed the car-choice photo).

## 0.3.175
- **At most 5 files per car, photos and videos together** - the oldest falls out (the last photo never does). The grids always show five tiles per row, so the page stays compact.

## 0.3.174
- Photo and video window tidied: four equal boxes (add, Dashboard, car photo, video background) with the same inner spacing, and clean small delete buttons on the tiles.

## 0.3.173
- Code formatting only.

## 0.3.172
- Dashboard edit mode: the button on the picture reads *Edit video or photo* and sits exactly in the middle of it.

## 0.3.171
- The Save button of each box starts exactly where its fields start (it was indented).

## 0.3.170
- Save buttons are normal buttons again (not full width), left aligned like on the other pages; Delete sits next to Save at the same height.

## 0.3.169
- Photo and video: no more double indent - the content lines up with the other boxes.

## 0.3.168
- **Every box of the vehicle form has its own Save** (the box stays open afterwards); Photo and video keeps saving live. Media tiles and the two choices are framed boxes, videos included.

## 0.3.167
- **Photo and video sits between *Energy* and *Papers & look*** on the vehicle page and offers two choices: *For the Dashboard* (photos and videos together) and *As the car's photo* (photos only - car choice, lists, everywhere a still picture is needed). A video still needs a photo first.
- **More vehicle data:** *First registration* (the next inspection is estimated from it - first after 3 years, then every 2 - until you enter an appointment), *engine oil* specification and amount, *seats* and *permitted gross weight*.

## 0.3.166
- **Vehicle edit page tidied up:** all groups start closed; *Photo and video* is a group of its own that saves right away (it says so); one Save for the form; compact fuel selection without the empty line.
- **One *Notes* field** instead of two: *Bulbs & spare parts* was merged into *Notes* (existing texts are appended, the old column is removed from the database).
- **Archive explained:** the manage card says what Archive and Delete do; archived cars sit greyed out at the bottom of the Vehicles page with a *Reactivate* button.

## 0.3.165
- **Photo and video is its own section** on the vehicle edit page (the same panel as the Dashboard editor).
- **A car always keeps a chosen photo; a video is optional on top of it.** Both stay chosen (lists and the car choice show the photo, the Dashboard plays the video). A video needs a photo first; tap the chosen video again to switch it off.
- Vehicle data page: the variant has its own row (it was glued to the model); the demo car's 12 V battery no longer holds traction-battery text.

## 0.3.164
- Vehicle photo fills the full width of the dashboard and keeps its proportions; the height follows (no empty space at the sides, nothing cropped).

## 0.3.163
- Narrow sidebar: the logo is as wide as the navigation tiles, and the tiles are square too.

## 0.3.162
- Sidebar: the logo now lines up exactly with the left edge of the navigation.

## 0.3.161
- Sidebar: logo flush left with the title right beside it; the version no longer shows under the title (it is at the bottom). The Dashboard shows the vehicle switch button next to the car name again.

## 0.3.160
- Fix: tyre icon outline uses the theme colour (light themes).

## 0.3.159
- **One action bar in every form:** *Save* fills the row and *Delete* sits right next to it, both the same height - at the bottom of each edit form (entries, tyre sets, vehicle, integrations, debug, account).
- **Tyres:** one column, season-tinted cards with a glowing icon and larger facts.
- **Fixed integrations follow the navigation order** and re-sort live when you move a page above.

## 0.3.158
- **Navigation order is live in More:** the order set under Integrations -> Management now decides the order in More as well, right away. The editor ends with two fixed rows, *Integrations* and *Plugins*, shown like the others with greyed, inactive arrows.

## 0.3.143
- **Settings are four tabs:** *Design* (colours, app icon, map), *Region*, *Navigation*, *System* - a segmented bar at the top instead of a list (the first tab is the start page).
- **Region: units and currency.** Besides the language there is a default system (*Metric*, *US*, *UK*) and a currency, and each vehicle can have its own (a car in another country). Everything stays stored in base units, so you can switch back and forth. Shown in the chosen units so far: Home (range, odometer, last trip, last fuel-up, consumption), the vehicle cards, the vehicle data page and the trip page. **Lists, entry forms and the report still show and take km / litres - they follow next.**
- **More only holds what the bar does not:** the "This vehicle" group lists each page that is not already in the bottom bar by its own name; entries of the bar are no longer repeated there.

## 0.3.142
- Settings: the *Map* switch moved into *Design* (the map follows the design anyway); the list is now Design, Region, Navigation, System.

## 0.3.141
- **The small trash icon on the vehicle cards is gone** (it was barely readable without text). Deleting a vehicle is a clearly red "Delete vehicle" button in the vehicle's edit page (archived vehicles keep a text button in their list).
- **Vehicle cards are easier to read:** instead of "Appointments: in 19 d" plus loose chips there are two labelled lines with an icon - *Next inspection* (date and how soon) and *Maintenance* (overdue / due soon / all good) - the same words as the boxes on Home. A line only appears when there is something to say.

## 0.3.140
- **Delete buttons are clearly red in every design:** they used the design's accent colour (blue in *Light blue*, barely visible in red designs); now they use the danger red of the design (a tint, a strong border, bold text; the round delete buttons of the vehicle list likewise).

## 0.3.139
- **Settings are a short list now** instead of one endless page: *Design* (colours and app icon), *Region* (language - units and currency are planned here), *Navigation*, *Map* and *System* (status, system services, backup, factory reset). Every entry opens its own page; *About* is its own entry in More only. The coffee link of the old settings page is gone (support is asked on the About page only). Navigation has its own icon (menu).

## 0.3.138
- The ground glow under the default car is a little stronger and sits right under the car.

## 0.3.137
- Home: the four boxes now float - they reach 12 px into the picture and stay 12 px in from its left and right edge (the same distance), so they no longer hang at the grid. The same for photo, default car and video.

## 0.3.134
- Home: the four boxes (ignition and doors above, inspection and maintenance below) reach a little more visibly into the picture - about 7 % of its width for photos and videos, 5 % for the default car - and show the picture through their glass. Checked with a cut-out car, a wide photo, a front view on white and a video.

## 0.3.133
- Home: less air around the default car (the car now fills 84 % of its picture instead of 70 %) and the old extra margins around the picture are gone; the overlap of the boxes is smaller (default car 4 %).

## 0.3.132
- Home: the four boxes always reach a little into the picture, in proportion to its size (default car 7 %, video 5 %, photo 3 % of the width - the default car has free space for it inside its picture). The ground glow of the default car sits right under the car.

## 0.3.131
- The default car picture now carries its free space inside the image (the car is smaller on a canvas of the same size, 15 % free on every side) and uses the full width; photos get the radius of a card.

## 0.3.129
- Home: an uploaded photo uses the **full width** the page offers (left and right as much as possible); only the cut-out default car keeps its room around it.

## 0.3.128
- Photos with their own background (not cut out) get rounded corners like a card.

## 0.3.127
- **A changed photo shows at once:** the picture's address now carries the name of the chosen file, so the browser no longer keeps showing the previous photo for an hour after you pick another one.

## 0.3.126
- Home video: its first frame shows as soon as it is loaded, so there is never an empty box or a photo before the video starts. A photo is only a stand-in when the video cannot play.

## 0.3.125
- Home: photos and the default car have **no fade** any more (only videos melt into the page) and sit with more room around them, so the boxes do not stick to the picture.

## 0.3.124
- Home: the default car and photos get room on all four sides (they were stretched over the full width and the boxes touched them); only a video reaches slightly under the boxes.

## 0.3.123
- Home boxes: each takes only the room it needs (never as tall as its neighbour) and they reach a few pixels into the faded edge of the picture - the car itself stays uncovered; still glass.

## 0.3.122
- **Home: the four boxes sit in the corners around the picture - for photo, default car and video alike.** Above it: ignition (left) and doors & windows (right); below it: next inspection (left) and maintenance (right). Compact glass boxes with left-aligned text (the right one of each pair right-aligned), no longer stretched. Each only exists with data; if a row has only one box it is centred. The picture takes the full width offered, the video keeps its soft fade.

## 0.3.119
- **Video: the boxes keep their distance from the car.** They no longer reach into the picture (0.3.116 let them touch the car); they sit above it with a clear gap. Tested with a real car video: the fade at the top, bottom and sides melts into the page without a visible frame, and nothing covers the car. (0.3.117 / 0.3.118: longer fades at the edges, fixed boxes being pushed down by a generic offset.)

## 0.3.116
- **Video: glass boxes reaching a little into the picture.** The two boxes and ignition / doors are glass again (blurred, see-through) and overlap the top of the video by a few pixels; the video keeps its natural width.

## 0.3.115
- **Video gradient is back ("Match"):** the video's own background is rebuilt from its edge colours as a band across the whole width that fades into the page at the top and bottom, and the video fades out at its sides - so it melts into the page like in the original dashboard. The layout stays as in 0.3.114 (natural width, boxes above, range below).
- **No picture behind a playing video:** the photo is no longer shown behind or before the video; it only stands in when the video cannot play.

## 0.3.114
- **Video on Home like the original dashboard** (correction of 0.3.113): the video takes the width the page offers - not wider - keeps its own proportions and fades softly into the page. Nothing lies on top of it any more: the two boxes and ignition / doors & windows sit above it (ignition left, doors right), the range below it. The next inspection / maintenance boxes still disappear when empty.

## 0.3.113
- **Video on Home, full width and in front:** a video now fills the whole width (a little beyond the screen edges, so nothing of it is lost), without fade or shadow around it. Plate, name, the two boxes, ignition / doors and the range lie in front of it and the picture reaches up behind them and down behind the range - a tall video no longer pushes the page down. On a wide screen it stays inside its column. Photos keep their soft edges.
- The video background choices are now *Natural* (as recorded), *Black* (black disappears) and *Transparent*; the old edge-colour rebuild ("Match") is gone.

## 0.3.111
- **Map follows the design:** with a light design (Light, Light blue, or Day / night during the day) the location map starts light and is tinted to the design's colours (a touch of blue in Light blue); with a dark design it starts dark. The sun / moon button still overrides this and is remembered. Before, light designs forced a light map and the button did nothing there.

## 0.3.110
- **About page centred:** the title, the section headings, the vehicle cards with their plugin rows, the credits and the author box are all centred now.

## 0.3.109
- **Own identity:** the About page and the READMEs no longer describe Car Assistant as "Home Assistant for your car". It is a logbook and dashboard of its own; Home Assistant is only where it runs.

## 0.3.108
- **Map shows "Access blocked" fixed:** OpenStreetMap refuses tile requests that come without an identifying Referer or User-Agent - exactly what a browser inside the Home Assistant app sends (we also told the browser to send no Referer). Now Car Assistant fetches the tiles itself: it identifies itself (`CarAssistant/<version> (+project address)`), uses at most two connections, keeps every tile for a week on disk (cache limited to 200 MB, a stale tile is used when there is no internet) and the browser only talks to the app. As a bonus OpenStreetMap no longer sees your phone or your Home Assistant address, and the page needs no exception for outside hosts any more (stricter content security policy). Still off by default.

## 0.3.107
- Roadmap and working notes: units (miles, gallons, mpg, °F, psi) and currencies per vehicle are planned; new code keeps values in base units and avoids hard-wired "km", "€" and "L".

## 0.3.106
- **"Edit page" on Home:** the button at the bottom (before: *Edit widgets*) now opens one window with everything: *Arrange widgets* (move, resize, hide) and *Photo & video* (upload, choose what Home shows, delete, how a video's background blends in). After an upload or delete the window opens again. The *Photos & videos* link in the vehicle form is gone; its photo field still works.
- **Fixed:** the "Match" background of a video reached beyond the screen and made the page wider than the phone (it zoomed out / scrolled sideways). It is now clipped.

## 0.3.104
- **Next inspection and maintenance only when there is something to show:** the two boxes above the car appear only if the car has an inspection date / maintenance tasks (and the page is switched on). With neither, they vanish and the space above the car is given back.

## 0.3.103
- **Home header on one line:** make · model · year and "just now" now sit side by side instead of on two lines (they only wrap on a really narrow screen).

## 0.3.102
- **Photos and videos per vehicle.** Vehicle → Edit → *Photos & videos*: upload PNG, JPG, WebP, MP4, MOV or WebM (photos up to 10 MB, videos up to 40 MB); the type is recognised from the file's content, not its name. Each car keeps its latest 5 photos and 5 videos - the 6th upload deletes the oldest one together with its file. Tap a picture to show it on Home; delete with the x.
- **A video plays once** when Home is visible, then stands still on its last frame (also after leaving and coming back); tap it to play again. It pauses while hidden and falls back to the photo when it cannot play (power saving, errors, "reduce motion"). Choose how its background blends into the page: *Match* (colours from the video's edges, recommended), *Black* or *Transparent* (video with real transparency).
- **Soft edges:** photos and videos fade into the background on all sides instead of ending in a hard frame.
- Existing photos move into the library automatically. Videos are served in ranges (iPhone needs that).

## 0.3.100
- **Demo cars report every 5 seconds** (was 10), so changes show up on Home faster.

## 0.3.99
- **Navigation marker glided twice on a page change:** the marker slid to its place with a script on top of the browser's own page-change fade, so it looked like a second bar arriving and gliding again. Now one mechanism does it: where the browser supports animated page changes, the marker is its own layer and glides once from the old to the new entry (the script only remains as fallback for older browsers).

## 0.3.98
- **Long press never opens a page by itself:** pressing and holding a navigation icon, widget or list row showed the system's link preview ("401: Unauthorized") and the Open / Copy / Share menu in the Home Assistant app. Links now behave like buttons on touch screens: no preview, no menu, no dragging of the link.
- **Long press on a widget opens the widget editor** (like on a phone's home screen, with a short vibration): move, resize or hide widgets right away; the release does not open the widget.

## 0.3.97
- **Doubled navigation bar after a page change (phone):** during the page-change fade the old and the new bar were shown on top of each other, and the glass lost its blur while it was only a picture. The bar (and the sidebar on tablets) is now its own layer: the old copy vanishes the moment the new page is ready and nothing is cross-faded.
- Versioned files are cached for a year, so a style change always comes with a new version number (the page address carries it).

## 0.3.96
- **Much faster with lots of data** (tested with 15 cars and thousands of entries each; every page now answers in about 0.1 s or less):
  - The maintenance check no longer reads the whole service book again for every task (home page of a big garage: 1.8 s → 0.08 s).
  - Long lists show 50 entries per page (Previous / Next, total count) instead of everything at once (fuel list: 2.7 s and 4 MB → 0.1 s).
  - A route with tens of thousands of GPS points was drawn in quadratic time (35 s) and is now instant; the picture uses at most 1,500 points, the GPX file keeps all.
  - A plugin reporting every few seconds now adds one odometer row per day instead of one per kilometre.
  - Indexes for every per-vehicle table, gzip for pages and styles (a page shrinks to about a fifth), long cache for versioned files, daily database housekeeping, safer SQLite settings (`synchronous=NORMAL`, busy timeout, cache).
- **Electric cars say "Charging stations"** instead of "Fuel stations" (a charging-point integration is still to come).
- Duplicate style rules between `app.css` and `pc-core.css` folded; design handbook got a speed/data-volume chapter and entries for the About page and the pager.

## 0.3.95
- **New page "About"** (More → General): version, database and file size, number of vehicles and entries, and for every vehicle which plugins and integrations are installed - with version, author and when a plugin last sent data - plus the app's own services, the libraries it is built with, the credits and a short note about the author with an optional coffee link. Only this page asks for support.
- The demo connector now names its author.

## 0.3.94
- **Logo in the sidebar:** the car is the original picture, cut free (transparent background, same pixels, same place); the frame is rebuilt: as big and as round as a navigation item, with a thin rim that follows the theme (accent to green) instead of the thick baked-in one. An uploaded icon is shown whole. Click: with one vehicle it leads back to the dashboard, with several to the list of all vehicles.

## 0.3.93
- **Fuel or charging - per vehicle.** Each vehicle has an "Energy view" (automatic / fuel / charging; vehicle form → Energy). Electric vehicles say *Charging* by default (charging log, charging point, energy in kWh, battery level), everything else says *Fuel*; a plug-in hybrid can be switched by hand. Only the wording changes, and it is chosen for each vehicle separately.
- **Warning levels per vehicle.** Set when the bar and the symbol under the car turn yellow and red - by level (default 25 % / 10 %) and/or by range in km. The worse of both counts.
- **Demo EV:** a second demo car (electric) that plugs in and charges when its battery is low - charging, plugged-in, power, minutes left, limit - all through the plugin interface.
- **Docs:** what a plugin is (every connection to a car, the only way, and what can be behind it) in the plugin docs and in `CLAUDE.md`.

## 0.3.92
- **What the car reports counts:** the car's own messages and a service that the car reports as due within 30 days / 1,000 km (or overdue) now count in the "Security" tile and the alert dot on the Security tab, and appear on the Security page ("Vehicle messages") and in the Home widget of the same name.

## 0.3.91
- **Connector API: the typical vehicle signals.** New read fields: coolant and oil temperature, cabin and target temperature, climate on/off, heading, consumption, the car's own service due (days / km), plugged-in, charge limit and minutes left, parking brake and lights (low beam, high beam, hazard, parking). They appear in the "Car data" widget on Home when a plugin sends them.

## 0.3.90
- **More read fields in the Connector API:** `speed_kmh`, `outside_temp_c`, `battery_12v_v`, `battery_pct`, `charging`, `charge_power_kw`, `tyre_pressure_bar` (per wheel) - shown on Home in a "Car data" widget that appears only when a plugin sends any of them.
- **First interface towards the vehicle: debug.** A person switches debug on or off per vehicle (Integrations & plugins → Debug & log). The plugin reads the switch (`GET /control`, also in every data answer) and, while it is on, sends log lines (`POST /logs`); while it is off they are refused (`409`) and nothing is kept. The *Debug & log* page shows the newest 1000 lines. The demo car's plugin does exactly this.
- API documentation extended (EN and DE).

## 0.3.89
- **Home shows what the car reports, live.** Home and Security update by themselves (no reload) for every vehicle that gets data from a plugin or has a connector token - doors, windows, range, fuel level, position, ignition, lock.
- **New: messages from the car.** The Connector API accepts `warnings` (`{"code": "text"}`, `null` removes a code), e.g. a tyre-pressure or engine warning; Home shows them in a "Vehicle messages" widget while they are active.
- **The demo car now talks through the real interface:** every 10 seconds it POSTs to `/api/v1/vehicles/<id>/data` with its own token - like a plugin in the car - including now and then a vehicle message that comes and goes.

## 0.3.88
- **Demo car: more happenings, less writing.** While parked, doors and windows of all kinds open and close at random; while driving, position, odometer, range and fuel level change every report. The odometer keeps one entry per drive that is updated while driving, instead of a new entry for every report.

## 0.3.87
- **Demo car: only what a connector sends, without reloads.** The demo car now only reports what a real plugin can send (position, odometer, fuel level, range, ignition, doors, windows, lock) - it no longer creates trips or fuel-log entries. Home and Security update just the parts that changed instead of reloading the page, so the navigation no longer flashes and the "Saved" notice no longer keeps coming back.

## 0.3.86
- **Demo car like a connected car:** new values every 10 seconds, and the car now has a "Demo connector" with its own token whose "last used" time updates with every report - the car lists it as an installed, set-up plugin under Integrations & plugins - it looks as if a plugin is installed and delivering data.

## 0.3.85
- **Demo car sends live data:** the demo car now behaves like a connected car - every few seconds it unlocks, opens a door, starts, drives a route (position, odometer, fuel level and range change), stops, saves the trip (with track), refuels when low, locks again, opens a window now and then. The data goes through the same path as a real connector (`connectors.ingest`), and Home and Security reload by themselves when something changes - ideal to watch every widget live. Only demo cars do this.

## 0.3.84
- **Colours in every theme:** the alert dot on a tab had a fixed dark ring (wrong on light themes), a few greens, the "soon" yellow and focus/drag outlines were fixed colours too - all follow the theme tokens now.

## 0.3.83
- **Flicker between pages:** a screen recording from the Home Assistant app showed one white frame at every page change on dark themes. Pages now change with a short cross-fade (`@view-transition`), which keeps the old page on screen until the new one is ready (needs a recent iOS / browser; older ones simply behave as before).

## 0.3.82
- **"Saved" notice floats:** the green confirmation no longer pushes the page down under the Home Assistant header (which squeezed the content); it floats at the top and fades away after a few seconds. Error notices stay in the page with proper spacing.

## 0.3.81
- **No more flicker in the Home Assistant app:** the "embedded" margins are set before the first paint (a tiny script in the page head instead of a deferred one), and the Day / night theme loads its light colours as a normal blocking stylesheet instead of an `@import`.

## 0.3.80
- **Day / night colours:** new theme "Day / night" (Settings → Colours): the original red look that follows the device automatically - light by day, dark by night - on every device that switches its appearance.

## 0.3.79
- **Lists on phones:** service log, fuel, trips, appointments, maintenance plan, parts etc. no longer run off the screen - every entry is a small card with labels above the values. The maintenance plan no longer shows "last done" twice; "Add typical items" collapses to an icon on small screens.

## 0.3.78
- **Light colours:** two new themes, "Light" (red accent) and "Light blue", under Settings → Colours. The whole app follows (cards, tab bar, chips, map without dark filter); the browser's own colours (`color-scheme`, status bar) follow too. A theme file marks itself light with `/* scheme: light */` on the first line.

## 0.3.77
- **Demo car:** on the new-vehicle page, "Create demo car" adds a made-up vehicle with two years of data in every area (service, fuel, trips with tracks, appointments in all states, tasks, parts, tyres, counters, live values) to try the whole app.
- **Home Assistant mobile:** inside the app the extra top and bottom margins are gone, so pages no longer waste space or look squeezed.

## 0.3.76
- **First start:** a language drop-down comes first; choosing a language reloads the page in that language (welcome text, the hint that it can be changed later in Settings, and the Continue button).
- **Create / edit vehicle:** icon cards instead of one long form - *Your vehicle* (name, plate, year, make, model, fuel as big icon tiles, odometer, photo, maintenance suggestions) is always open; identification, technology, energy, papers and the Home Assistant link are collapsible groups, closed when creating. A short welcome banner explains that only the name is needed.
- **Colours picker:** the theme names stay inside their tiles.

## 0.3.75
- **More has four umbrella entries** (Vehicle, Maintenance, Trips & fuel, Security) instead of a dozen single pages. Each umbrella page shows a segmented bar to switch between its pages (Vehicle: Data · Documents · Tyres; Maintenance: Appointments · Plan · Service log · Parts · Mods; Trips & fuel: Trips · Fuel · Odometer · Analysis). Addresses and functions are unchanged; functions hidden for a vehicle drop out of the bar.

## 0.3.74
- **Vehicle data, order and logic:** identity (make, model, year, build date, type, odometer, VIN last as a wide tile), technology (engine, the two codes side by side, drive and gearbox side by side, body), energy, papers (plate, HSN/TSN, colour and colour code as separate tiles, key numbers wide). The form follows the same order; the name takes the whole row.

## 0.3.73
- **Vehicle data in two columns,** also on phones: each value is a compact tile (small label with icon above, value below); long values (VIN, engine, key numbers) take the whole row.

## 0.3.72
- **Vehicle data:** tank size, battery capacity and the 12 V battery are three separate fields in their own group *Energy* (fuel, tank size in L, battery capacity in kWh, 12 V battery). The range line on Home shows the litres (or kWh for electric cars) left.

## 0.3.71
- **Colours are tokens:** every accent and status colour in the CSS is a token (`--accent`, `--accent-rgb`, `--ok-rgb` ...). A **theme** is one small CSS file in `static/themes/` that only overrides these tokens - layout and functions stay identical (Settings → Colours; *Ocean* and *Sunset* ship as examples). A test guards against fixed colours creeping back in.
- **One button system:** a single definition (radius `--r-m`, modern red gradient for primary, outlined red for danger) and one circle icon-button rule; old duplicate card, button and table rules removed.
- **Design handbook** in `docs/design.md` (EN) and `docs/design.de.md` (DE): tokens, breakpoints, components, behaviour rules and a checklist.
- **Page headers:** a calmer title size on all pages; the title shrinks before it can push the action button out of the screen.

## 0.3.70
- **Tyres:** each set is a card (season icon chip, mounted badge, tiles for size, season, DOT and storage, notes, mount button) - two side by side on wide screens. The add form is modern: a season picker with icons, big fields with example values and one clear save button.

## 0.3.69
- **Hide built-in functions per vehicle:** under *Extensions* of each vehicle a list of the shipped functions (tires, parts, documents, ...) with a switch each. A hidden function disappears from the navigation, Home, More and the alert dots of that vehicle only; other vehicles keep it. The system-wide switches stay under Settings → System services.

## 0.3.68
- **List pages** (service, trips, fuel, appointments, maintenance, tires, parts, mods, counters): the add form is collapsed behind one clear "+ Add" bar, an empty list shows a proper empty state instead of a loose line.

## 0.3.67
- **Live editing of the Home widgets:** *Edit widgets* now turns Home itself into the editor. Grab a widget by its grip: it is lifted with a white contour, a white dashed outline shows where it will land, the others slide aside (the page scrolls when you hold it near the top or bottom edge). Drag the red bar on its right edge to make it small or wide, tap the eye to hide it. Everything is saved immediately; hidden widgets stay visible (dimmed) while editing. The separate editor page stays as a fallback.

## 0.3.66
- **Home widgets:** the mixed tiles and cards are now uniform widgets in one two-column grid (small = half a row, wide = a full row; rows are always equally high). Widgets without data do not appear ("Needs attention" only when something is due).
- **Edit widgets** (button at the bottom of Home): show or hide, small or wide, move up and down - saved per vehicle - and a "+" entry that leads to the vehicle's integrations, where further widgets will come from. The inline odometer form is gone from Home (use the odometer page).
- The version line at the bottom now only appears in *More*.

## 0.3.65
- **Home hero, odometer only:** the icon is an odometer counter (not a speedometer) and green.

## 0.3.64
- **Home hero, odometer only:** label a little lower and closer to the number.

## 0.3.63
- **Home hero, odometer only:** docked to the car (the glow under the car sits behind the label) with the standard block gap below.

## 0.3.62
- **Home hero, odometer only:** no box any more - a small label with a speedometer icon and the big number below, centred under the car.

## 0.3.61
- **Home hero, range:** below the bar "about 38.1 L left in the tank · range as reported by the car" (litres only when the tank size is set) and "last: 13.11. 16:04" - instead of "just now".
- **Home hero, odometer only:** shown in a glass card with a speedometer icon chip (and the tank level with a fuel pump icon, when known).

## 0.3.60
- **Home hero:** the big figure under the car is the *range* the car reports, with the tank level (fuel pump icon, amber when nearly empty) and the time of the last report. Without a range it is the odometer; the odometer tile only appears when the range is the big figure, so nothing is shown twice.
- Under the name: the model line, and a separate "last signal" line with the green dot (only when the car has reported something).

## 0.3.59
- **Home on tablet / desktop:** car column and cards column are split 50 / 50.

## 0.3.58
- **Home on tablet / desktop:** the car column is no longer squeezed - the wide sidebar with labels now starts at 1280 px (icons only below), and Home uses the same edge (14 px), column gap (14 px) and top line (18 px) as *More*.

## 0.3.57
- **Delete a vehicle:** trash button on every card in *Vehicles* (also for archived ones) with an in-app confirmation dialog that lists what is deleted; everything that belongs to the vehicle is removed (data, files, photo, tokens, connections), other vehicles stay untouched.
- **Vehicles page:** even gaps between the cards and the car picture on every card.

## 0.3.56
- **New 404 page:** big gradient 404 with a car on a moving road, a short hint (renamed vehicles get a new address), the requested address, and buttons to Overview and Vehicles.

## 0.3.55
- **Home without model line:** more air between the name and the HU / maintenance chips, and the car sits closer to the chips.

## 0.3.54
- **Home on phones:** the top of the hero (plate or name) is 18 px from the top edge like the header of every other page (it was 14 px).

## 0.3.53
- **No plate, no plate chip:** without a licence plate Home shows nothing at the top (the dashed placeholder is gone).
- A lone dash in a text field (plate, make, …) counts as empty and is not saved.

## 0.3.52
- **Phones:** the primary button in a page header (Edit, Add vehicle) is an icon-only circle, so it can no longer be cut off at the right edge.

## 0.3.51
- **Vehicle data:** *Edit* is a button at the top right of the page header (instead of a small pencil inside the card).

## 0.3.50
- **More:** the vehicle entry is called *Vehicle data*.
- **Vehicle data form** is grouped like the page itself (Vehicle, Technical, Papers & look, Other) with neutral example values as placeholders.

## 0.3.49
- **Back button on phones:** the red "‹ More" line is replaced by a round glass button with an arrow in front of the page title (saves a row, matches the other round buttons).

## 0.3.48
- **Phone tab bar follows the radius tokens:** outer radius = tab radius + padding, so the bar and the highlighted tab are concentric again.

## 0.3.47
- **Changing the car in More keeps you in More:** you land on the More list (or the same page) of the other car instead of its start page.

## 0.3.46
- **Same line everywhere:** the page title sits in a fixed 44 px row on every page, and next to the More list the first card of the page starts on exactly the same line as the first card of the list (checked on vehicle data, vehicles, documents, tires, appointments, settings, integrations).

## 0.3.45
- **Switch-car icon is a real circle** (40 × 40 px, 9 px to the card edge on all sides): the global button rule had stretched it.

## 0.3.44
- **Less rounded corners everywhere:** radius tokens reduced (cards 22 → 16 px, medium 16 → 12 px, small 12 → 8 px); round chips and the floating tab bar stay round.

## 0.3.43
- **Fixed spacing tokens** (`--sp-edge`, `--sp-col`, `--sp-top`, `--sp-head`, `--sp-block`, `--head-h` in `pc-core.css`): edge, column gap, top edge and header height are defined once and used by the page layout, so list and page line up on the same grid (14 px to the edges, 14 px between columns, header 18 px from the top).

## 0.3.42
- **Tablet / desktop:** the page header next to the More list and the *More* title sit on exactly the same line, 18 px from the top like the header of every other page.

## 0.3.41
- **Tablet / desktop:** the page next to the More list fills its column with the same side margin as the list has on the left (it was shrunk and centred).

## 0.3.40
- **Tablet:** the More list no longer sticks to the sidebar (side margin), and it is narrower and more compact between 1000 and 1100 px.

## 0.3.39
- **More like the original:** list + page side by side only from 1000 px (below that the plain list, full width), list column 340–390 px with the *More* heading on top, type sizes of the list as in the original. *Change car* exists only in More, as an icon next to the current car, and only with more than one car (no plate, no button in page headers or the hero).

## 0.3.38
- **First-start pages have no navigation:** language and access pages no longer show the sidebar, tab bar or a "‹ More" link.

## 0.3.37
- **More is ordered for any number of cars:** on top the current car with *Change*, then everything that belongs to this car (pages, *Extensions* = its integrations and plugins), and at the bottom *General* with Account & login, Vehicles and Settings, which are always there. The global page "Services" is now "System services" and reached from Settings.

## 0.3.36
- **Account & login is its own page** (More → App → Account & login), separate from Settings.

## 0.3.35
- The chosen entry in the More list is only a little lighter now; its icons keep their colour (no red).

## 0.3.34
- **Fix: on tablets and desktops the "More" list was missing on the More page itself.** It now stands on the left next to the page, like on all pages under More.

## 0.3.33
- Project notes for contributors (`CLAUDE.md`) and the image scripts (`tools/`). No change to the app.

## 0.3.32
- Start-up tests: `run.sh` is run under unset-variable rules with every combination of optional options, and the real server is started on a fresh data folder (migrations, `/healthz`, first page). The 0.3.30 start failure would have been caught.

## 0.3.31
- **Fix: the add-on did not start in 0.3.30** ("CARASSISTANT_LANGUAGE: unbound variable" in `run.sh`). The optional `language` option is now handled safely, and a test checks that `run.sh` never reads a possibly unset variable.

## 0.3.30
- **Readable vehicle addresses:** `/v/my-golf` instead of `/v/1` (umlauts resolved, spaces become hyphens, a number is appended for equal names; a renamed car gets the new address; old numeric addresses keep working).
- **Vehicle switcher:** a switch button next to the car's name opens a dark overlay with every car (picture, name, plate). It replaces the top bar that pushed every page down with more than one car.
- **Licence plate** as a neutral chip that fits any country; a dashed placeholder until one is entered.
- **Tablet / desktop:** "More" is a second navigation on the left (with "Switch vehicle"), the chosen page opens on the right. Phones are unchanged.
- **Languages are extensible:** a language is one file in `locales/<code>.json` (see `docs/translating.md`); it appears in the first-start question and in Settings by itself, with its own date format and text direction. The add-on option `language` is now optional.
- The cross-fade between pages is removed (it made pages flash light).

## 0.3.29
- After the first vehicle the app now redirects to the access question without a query string (an attempt to avoid a "400: Bad Request" from the Home Assistant proxy seen after adding the first car).
- The first-start language page is always English, including the navigation, until you choose Deutsch.

## 0.3.28
- Home Assistant add-on page: English only, no image and no links (they cannot be used there).
- CI repaired: the tests find their import path in `pyproject` (the CI calls `pytest` directly), and `pyyaml` is installed.

## 0.3.27
- **Integrations and plugins per car:** *Car → More → Integrations*. Upload a package (`plugin.json` or zip; only the description is read, nothing is executed), set it up, change its settings, replace a plugin's token or remove it. Optional extras (e.g. Webradio) are offered, never added by themselves. The global page is now "Services" (Tankerkönig, MQTT, notifications).
- **A connection token belongs to exactly one car** ("all vehicles" is gone).
- **Connector API:** new fields `doors`, `windows` (merged by name, `null` removes) and `locked`, plus `GET /api/v1/vehicles/<id>/data` to read back. Complete developer docs (EN/DE) in `docs/api*.md` and `docs/plugins*.md`.
- **Security page:** lock banner, summary and door/window lists with their age; open doors and windows count as open points and light the Security tab dot.
- **First start asks for the language** (English or Deutsch); it can still be changed in Settings.
- **Every page except Home has the same header:** icon, title (and the car's name), actions on the right; the car hero with plate and mileage appears on Home only.
- **Settings → Reset to factory settings:** deletes all data and uploaded files after typing RESET; the app starts like new (for testing and a fresh start).
- **Favicon:** trimmed for small sizes plus a `/favicon.ico`; new app icon, add-on logo and banner everywhere.
- Default car picture for vehicles without a photo, home layout with floating inspection/maintenance chips.

## 0.3.26
- **Fix: adding a vehicle could end in "400 Bad Request".** Values typed by hand are now understood: power as `110`, `110 kW` or `150 PS`, displacement as `1968`, `1.968`, `2.0` or `1,6 l`, a VIN with spaces or hyphens, the build date as `03.05.2020`. A rejected form still shows what was wrong and keeps what you typed; it never creates a vehicle.
- **Fix: the start page is Home.** The navigation marked *More* (and showed "‹ More") on the start page while no vehicle existed.
- **Fix: in the narrow sidebar (tablet) the logo now sits exactly centred over the icons.**
- The two main fonts are preloaded to reduce flicker when changing pages.
- **Start page:** "Add vehicle" appears only once (it was shown twice while no vehicle existed). The vehicle switcher at the top right still appears only with more than one vehicle.
- **New app icon, add-on logo and banner**, cut out with a transparent background and matched to the site's colours (accent red to status green, the site's blue-black, Space Grotesk lettering).

## 0.3.25
- Housekeeping: neutral wording in the changelog and in code comments, neutral user name in a test. No functional change.

## 0.3.24
- **The location map is now off by default.** Car Assistant loads nothing from the internet until you switch the map on under Settings → Map. The tile host is allowed in the Content-Security-Policy only while the map is on. Without the map the card shows the coordinates and the navigation buttons.

## 0.3.23
- **Home status:** two plaques at the car picture – **Ignition** (on/off) and **Doors & windows** (closed / one open / n open). They appear only when data exists.
- **Location card** on Home: last known position, "parked since", "last signal", a map and navigation buttons (Waze, Google Maps, Apple Maps). The map is Leaflet (bundled) with OpenStreetMap tiles, dark by default with a sun/moon switch. **Settings → Map** turns the tiles off (OpenStreetMap otherwise sees your IP address and map area); the position is then shown as coordinates.
- Connector API: new field `ignition` (true/false).
- Content-Security-Policy now allows images from `*.tile.openstreetmap.org` and nothing else new; the map script is a separate file (no inline scripts).

## 0.3.22
- **Sidebar fixed:** the glass box around the navigation list is gone. That glass capsule belongs to the phone bar only; the sidebar list is flat again and only the active entry is highlighted. Logo (46 px, small rounding), sidebar width (84 px), subtitle font and the status dot are back to the intended values, and the late style overrides that drifted away from them are removed. A test guards against the box coming back.

## 0.3.21
- **Dots on the tabs:** a tab gets a small dot when the page behind it has an open point (overdue or due soon): Security for every open point, Service and Maintenance for due maintenance, Appointments for due appointments. More only gets a dot when the point sits on a page moved into More. Works in the bottom bar and in the narrow and wide sidebar; screen readers announce "needs attention".

## 0.3.20
- **Vehicle data** page completed: hero card with plate chip and engine line, three groups (Vehicle, Technical, Papers & look) in two columns on wide screens and one column on phones. New optional fields: build date, type, engine, power, displacement, engine and gearbox code, drivetrain, transmission, body, battery, paint code, registration codes (HSN/TSN), key numbers and a notes field for bulbs and spare parts.
- Green badges say where a value comes from: **from car** (pushed by an integration or plugin) and **from VIN** (model year read from the VIN while no year is entered).
- Development: the README now lists the missing test dependency (`pyyaml`).

## 0.3.19
- Navigation settings: no more drop-downs. Drag the handle or use the arrows to arrange all pages; the first four are the bar, the rest moves into More. Pages moved out of the bar head the More page.

## 0.3.18
- New **Vehicle data** page: grouped list (label left, value right in Space Mono, "from car" badge); the pencil opens the edit form.

## 0.3.17
- Pages opened from More now have a back button "‹ More" at the top.

## 0.3.16
- New look: transparent glass (the red glow shines through the tiles), tiles, tab bar and More page. Icons are the Material Design Icons set again (not Google's).

## 0.3.15
- New navigation: Home (fixed), four pages of your choice with your own icons (Settings → Navigation), More (fixed). Icon-only bar; labels only in the wide sidebar.
- New pages: **More** (grouped menu with coloured icon chips) and **Security**. Home tiles appear only when data exists.
- All icons are now Material Design Icons (Apache-2.0). Sidebar: app icon centred above the navigation icons.

## 0.3.14
- Foundation for the community: **Connector API** (`/api/v1`). Integrations and plugins connect with a token (*Integrations → Connections*) and push odometer, fuel level, range and position with one HTTP request. No third-party code runs inside the app. Docs, example script and tests added.

## 0.3.13
- License: GNU GPL v3.0 (`LICENSE`); license texts of Material Design Icons (Apache-2.0) and the fonts (OFL 1.1) added under `licenses/`.

## 0.3.12
- Sidebar: the app icon now lines up exactly with the navigation items (same width, centred). Credits for icons and fonts in README and Settings.

## 0.3.11
- No more white flash when moving between pages: dark colour scheme and cross-page view transition (the old page stays until the next one is ready).

## 0.3.10
- Documentation updated (login, passkeys, icons); "Add repository to my Home Assistant" button in README and install guide; Ko-fi support link (README, settings, GitHub sponsor button).

## 0.3.9
- Navigation: on a car's pages the bottom capsule shows the car's tabs plus a "More" sheet (other tabs, vehicles, filling stations, integrations, settings); the tab strip below the car is gone.
- Fixes the unstyled/white start in Home Assistant: dark background immediately, stylesheet and script are versioned and always revalidated.

## 0.3.8
- Logo: "Car" above "Assistant", set in the app's own font (Space Grotesk).

## 0.3.7
- Login for direct (external) access: users, passwords, passkeys (WebAuthn) and one-time recovery codes. Inside Home Assistant no login is needed; direct access stays locked until an account exists.
- After creating the first car a short setup step asks whether the app stays without login for now or is reachable from outside (account required).
- New *Account & login* card under Settings.

## 0.3.6
- Replace the icon for the whole app or per car under Settings → Icon; icons are used everywhere. Each car has its own web-app manifest (one home-screen app per car).

## 0.3.5
- Banner added to the README files.

## 0.3.4
- New app icon with a thick red-to-green gradient outline, used everywhere (sidebar, favicon, Home Assistant, GitHub banner).

## 0.3.3
- Icons now use the Material Design Icons paths unchanged.

## 0.3.2
- New design: filled Material icons, green status chips and segmented tabs, overview tiles with icon squares and tinted gradients, large light odometer, two-column home on wide screens.

## 0.3.1
- New navigation: sidebar on desktop, floating glass tab bar on phones, vehicle hero card and pill tabs with icons.
- New flat app icon, logo and banner (no gradients).

## 0.3.0
- The web UI is now also reachable on host port 8321 by default (change or switch off under Configuration → Network). Without `access_password` the port stays blocked; the sidebar panel works as before. Settings shows the published port.

## 0.2.2
- Fix: app failed to start with "Invalid configuration – expected a URL" (empty default for the optional `external_url`).

## 0.2.1
- First release as a standalone Home Assistant app (Ingress).
- Vehicles: service book, appointments, maintenance, tyres, modifications, parts, fuel (full-tank-to-full-tank stats), own km counters, trips (GPX/CSV), documents.
- Modular UI: modules and integrations can be switched on/off; "Switch vehicle" menu for several cars.
- MQTT discovery (automatic broker, no password), notifications, ICS calendar, PDF report, backup/restore, fuel stations (Tankerkönig/OpenStreetMap).
- Optional direct access: port, password protection, CSRF protection, `external_url`.
- Dark design with icons; English and German.
