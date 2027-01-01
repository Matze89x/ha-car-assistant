# Changelog

🇬🇧 English · [🇩🇪 Deutsch](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.de.md)

Versioning: `RELEASE.FEATURES.FIXES` – the first number counts releases (it becomes `1` with the first official release), the middle one feature versions, the last one bug fixes and corrections. The stage (Alpha, Beta) stands next to the version.

## 0.9.24 Beta
- **Poland:** the official highest fuel price works again in the first days of a new year.
- **Quieter logs:** *settings changed by the plugin* lists only what really changed and stays in the log of the plugin; nothing a plugin sends is copied into the add-on log.
- **On the phone:** a field the browser filled in keeps the dark look, and *Switch vehicle* opens without a blue ring around *Manage*.

## 0.9.23 Beta
- **Notifications in the log data** (*More > Log data*): every notification about a car is written down there - sent or not, to which devices and with which result, the whole text with places, and where a tap leads; also when a refuel or a charge was noticed. Everybody who may see the log of the car reads it.
- **Fill-up form:** enter two of amount, price per unit and total and the third one fills itself; what you type is never overwritten.
- **Receipt photos:** card payment slips and shaken or dim photos are read better (sum, station); noise no longer becomes a station name.
- **Noticed refuel:** a red dot on the *Fuel* tab until the receipt is in, and the question about the additive comes in the same message, at once.
- **Add-on configuration:** the unused switch for the sensors via MQTT is gone (they are switched in the app under *Settings > System*).

## 0.9.22 Beta
- **Without *Rights management* everybody may do everything:** there are no administrators and no users any more, and no roles are shown. Before, an account from outside that was no administrator could not change the settings of the app. **Please check after updating:** if somebody with an account of their own should not be able to do everything, switch *Rights management* on (*Settings > System*) and make them a user under *User management* (the first time it is switched on, everybody who has an account starts as an administrator). Without a sign-in nobody gets in from outside, as before.
- **Without administrator rights** (with *Rights management*): buttons, notes and pages the server refuses are no longer offered. Who may only look sees nothing to add, change or delete and keeps every export and download.

## 0.9.21 Beta
- **Widget settings window:** only the settings scroll; the x above and *Cancel* / *Save* below stay where they are. A choice shows on the tile at once and is kept with *Save*; the x, *Cancel*, Escape and a tap beside the window put everything back, and a tap inside the window no longer closes it. The buttons *All* and *Automatic* are gone.
- **Fixed:** a refresh of live values waits while a window is open.

## 0.9.20 Beta
- Log book: a drive recorded through the Home Assistant connection now begins where the car stood, also when the tracker reports very often. Fixed too: the switch under the two buttons of the notification card keeps its distance.

## 0.9.19 Beta
- **Dashboard, redesigned:** a tile is as high as what it holds, shows more of what the car really reports and wastes less room.
- **Number tiles are now part of *Vehicle data*:** *Engine and gearbox* and the value tiles of plugins show there as lines. What you had shown stays shown, what you had hidden stays hidden. Plugins change nothing: the `tiles` key keeps working. A connected assistant (MCP) that still names one of the old tiles is not refused when it changes Home.
- **Plugin connections on a phone:** one row per place, all of them at once; the signals open in a window that scrolls, with a search, date and time and the last values.

## 0.9.18 Beta
- **Security for direct access (please update):** a missing page no longer shows car names and plates to somebody who is not signed in; strangers can send only little before signing in and no longer slow the app down with login attempts; requests from other web pages are refused more strictly; the passcode lock also engages while a live page is open; a passkey can be added only right after signing in, and a password set by an administrator removes the passkeys.
- **Vehicle passport:** a new data-sheet head with the key figures and, if you like, a picture of the car (none to begin with; choose it under *Edit → Picture*). Every value stands once, and HSN/TSN and the paint code can be copied.
- **New for a car:** emission class, CO₂ value, environmental badge, empty weight and towing weight (braked and unbraked). Enter them under *Edit → Technical*; they stand on the passport, and so does the date of your next inspection appointment.
- **12 V battery:** the tile shows the charge level too (new channel `battery_12v_pct`), keeps the lowest reading of each day, shows the last 7 days and comes in three views.
- **Dashboard:** small tiles have three even heights (simple, standard, detailed); fuel, last trip and average consumption got the views too.
- **Connections** (plugins): a search that leads to the place, and a tidier head.
- **Safer:** pages and changes about user accounts ask Home Assistant first, so somebody added there a moment ago is treated as what they are.
- **Fixed:** stopping the app no longer writes false “service stopped by itself” errors; with rights per person off, Home Assistant is asked about its users only once an hour where nothing depends on it, which keeps its log small.
- **Fixed:** the passport shows no dash when only one of HSN and TSN is entered, and shows the tank of an electric car with a second energy.

## 0.9.17 Beta
### 📦 New: ready-made packages
**Car Assistant is no longer built on your Home Assistant.** It is built once on GitHub, for both kinds of device (amd64 and aarch64), and your Home Assistant only downloads it. Installing and updating is much quicker, and a build can no longer fail on your device.

### Also new
- **Rights management** (off until you switch it on): people of Home Assistant are recognised and can be added as users. Each sees only the cars and areas they were given (hidden, view, edit). At the first switch-on every user already added is an administrator; the owner of Home Assistant always is.
- **User management** is now its own window under *Settings → System*, for administrators. Your own name and password stay under *Settings → User*.
- A user you create now signs in from outside only when *Sign in from outside* is switched on for them. Users you already have keep their access.
- **Users you created before** keep their password. To make one yours, enter its name and password under *Settings → User*; nothing is guessed by a name.
- **Locked out?** The add-on option *Reset the user rights* makes everybody an administrator again after a restart and switches the rights off. Signing in from outside then works only for the owner of Home Assistant, until you switch it on again for the others.
- **Fixed:** a delete button tapped right after changing pages could delete without asking first; two settings changed very quickly one after the other could store the older one.
- **Fixed:** the short-trip look of a diesel counted 31 days instead of 30; the made-up drivers of a demo car leave the driver list when the car is deleted.
- **Better:** three new demo cars with drivers on every drive, place names, repeating appointments and believable consumption.

## 0.9.16 Beta
- **Default driver and default category:** a star beside each entry in the two lists. New trips of the car get it; an administrator is asked once whether all earlier trips of the car get it too.
- **Home tile Driving style:** rates all drivers (standard), the signed-in person or one driver, and opens the analysis narrowed to them.
- **Users of the app** stay on the list of drivers: they can be renamed, not deleted.
- **Fixed:** *Blocked sign-ins* (names and network addresses) was shown to every signed-in person; it is now under *Settings → System* and for administrators only.
- **Fixed:** with the analysis filtered to one driver, the window Short trips and the bar of a running recording are hidden. On the Trips page the magnifier stands right beside the plus.

## 0.9.15 Beta
- **Trips and analysis can be filtered by driver:** tap the magnifier and choose in the field *Driver*; the cross beside it shows everybody again.
- **Log book:** your own categories (add, rename, delete in a window inside the field; Private, Business and Commute stay until you change them) and a driver for every trip, chosen or reported by the car (new channel Driver), with the distance per driver in the analysis. Accounts of the app are on the driver list, and on a trip typed by hand the person who is signed in is preselected. The field Purpose is now called Notes.
- **Odometer from a photo:** reads real instrument clusters and seven-segment displays, needs no unit behind the number and fills the field only when sure; otherwise it offers the likely numbers as buttons. A photo counts in the unit of your settings and is converted only when it clearly shows the other one (km or mi).
- **Inputs and choices** look the same everywhere, like the date field: height, buttons, symbols and units inside the field, values bold. On the trips, manual and integration table search the magnifier starts the search.
- **Notifications:** a switch *Send at once (urgent)* per person (web push), off unless you turn it on; the message about a finished drive says when it ended.
- **Fixed:** the distances around fields, switch rows and lines on many pages; the parking brake tile breaks between the two words.

## 0.9.14 Beta
- **Home Assistant:** a car you add from now on shows a short list there (ten sensors and five diagnostics), everything else is there too but switched off; cars you already have keep what they had. New sensor *Last trip* (from → to). *Place*, *Street* and *Speed* no longer disappear and come back while you drive. The lock sensor has a clearer name in German, French and Polish.
- **GPS:** leaps of the recorded position that no car can drive no longer count as top speed, hard braking or sporty driving; older drives are worked out again step by step.
- **Fixed:** why a value is refused is said in your language; natural gas in kg is written in kg; *Security* says how old an alarm state is; a saved choice in a plug-in's rows that is no longer offered is kept; what a diagnosis plug-in said about its plug goes with the plug-in; an old speed no longer stands on the car-data tile; a factory reset or a system restore takes the cars that are gone out of Home Assistant; the services of an archived car rest.
- **Updated:** five bundled libraries (pypdf, python-multipart, webauthn, starlette, idna); among other things they limit the memory a crafted PDF or upload can take.

## 0.9.13 Beta
- **Important bug fixes:** restoring an older backup keeps the DOT and rear axle name of tyre sets and no longer brings back the charges of deleted fill-ups; a new car or user that gets the number of a deleted one is told about everything again; the costs page shows its averages again. No security fixes in this version.
- **Trips:** start and end have a date and a time, also over midnight; a recording that began late suggests an estimated start; one page per trip edits everything and says what cannot be right; the list shows the way, the duration and a pencil. A trip over several days counts its distance, not its days, as driving time.
- **Trips:** the search finds your own place names, streets and dates; the analysis and the driving style are redrawn; trip computer values that cannot be this trip's are not shown; the odometer reading at a trip's end counts on the day it ended.
- **Security:** the overview is a cockpit with the car in the middle and the diagnosis beside it; a triggered alarm pulses under the car and says since when.
- **Diagnosis:** one row per fault in the archive, cleared faults filed as resolved; *Connect* says why when it cannot work; a live connection closes after 5 minutes without anything you do.
- **Design:** new date, time and address fields, the same 10 px between windows everywhere, symbols at the figures, the design choice shows each design as a small page.
- **Changed:** the warning bar is set up on the dashboard only; log data settings are chosen per car; backing up a car is one button.
- **New:** the map search suggests while you type, also without internet; sensor names in Home Assistant and on the connection map are in Polish and French too; both translations are corrected.
- **Home Assistant:** the MQTT switch *Location* now covers places and streets too; an old speed is no longer shown as current; a car deleted while the broker was away is removed later; the plugin shows electric consumption in kWh/100 km.
- **For plug-in authors:** Channel Builder, `diag-ready`, limits of 300 channels and rows, texts and single doors in the field map, history accepts on/off and locked/unlocked; MCP `list_documents` returns date, validity and note.

## 0.9.12 Beta
- **Log data:** new page under *More* with all logs of a car, one tab per plugin and integration, with download and clear; lines and days to keep are set under *Settings, Car*.
- **Tidier plugin pages:** the pages *Info*, *Interfaces* and *Raw data* are gone; raw data is a folding window on the plugin settings page, and a plugin can switch it off ("raw_data": false).
- **Fixed:** a refused save no longer answers *Saved*; a conversion on some rows without a channel was in effect but invisible. No security fixes in this version.

## 0.9.11 Beta
- **New:** The Home Assistant plugin page is a list of rows: name, entity, raw value, Jinja correction, output, channel. What was bound before is there as rows and reads the same.
- **Changed:** Home Assistant rows take one Jinja correction instead of the attribute and option fields; an older setting that cannot be written that way stays as it is.
- **Changed:** The channel list of every plugin says whether a channel is open or occupied; every channel is explained.
- **New:** Lights (all and each one), every single door and window and the plugins' own values are sensors in Home Assistant.
- **Important bug fixes:** kilometres of a month or year without an odometer; a noticed refuel or charge no longer takes an old mileage; trip computer values only go to the drive they belong to; an old speed or *parked since* no longer stays.
- **For testers:** the demo cars have every charging value.

## 0.9.10 Beta
- **New:** Single lights (low beam, high beam, hazard lights, parking lights, fog lights) are channels a plug-in can take and you can choose, like one door.
- **Fixed:** Diagnosis: the reason a plug-in gives shows while the search waits; a report from the offline time no longer counts as the answer; the mileage of a report updates the odometer; the live page is not empty after a search without a result; *Send again* no longer starts a full search after a quick one.
- **For plug-in authors:** Six official channels about the diagnostic plug (`car.diag.state`, `.adapter`, `.address`, `.firmware`, `.protocol`, `.error`; features `diag-channels`, `light-channels`). `technical_signals` is deprecated and keeps working.
- **For plug-in authors:** `POST …/rows` (feature `rows-raw`) sends the raw values of your own rows: kept per row, no free signal, the answer gives the converted value.

## 0.9.9 Beta
- **Important bug fix:** Leaving the dashboard while editing it and coming back no longer leaves it stuck in edit mode with a *Done* button that does nothing.
- **Changed:** The selection of the *Car data* tile no longer lists a value a second time when one of your rows already reads it.
- **Changed:** A saved passkey shows the device, your name and the date, like a device for notifications.
- **Changed:** After saving the settings of an integration you stay on the page.
- **For plug-in authors:** `"technical_signals"` names values a plug-in sends about itself; they are left out of the selection on Home.

## 0.9.8 Beta
- **Important bug fixes - recommended for everyone.**
- **New:** 13 more channels of the Plugin API for engine, gearbox, exhaust and particle filter (gear, engine speed, charge and rail pressure, gearbox oil, exhaust gas and filter temperatures and more). All are optional.
- **New:** A tile *Engine and gearbox* on Home; the particle filter tile draws the filter in the *Detailed* view.
- **New:** In the settings of a plug-in, *Save* (or *Add*) stands in the opened channel row, and only one row is open at a time. Under a window it appears only when something else was changed.
- **New:** The channel list shows free and taken as the page stands, also before saving.
- **New:** A plug-in gallery in the documentation shows every kind of setting and page as a picture with the lines of `plugin.json`.
- **Faster:** Settings pages of plug-ins with many channel rows open and react much faster.
- **Changed:** Every channel you make yourself needs a name; the *Car data* tile shows each value's channel and current value.
- **Changed:** The app icon and the side bar show the logo of the About page. On an iPhone, remove the web app and add it again.
- **Changed:** Without a range from the car, the estimate from refuelling also shows tank level, litres and distance since the full tank.
- **Improved:** Polish and French texts corrected; the test notification carries the car's name and can be sent again at once.
- **For plug-in authors:** two channel lists can be shown as one (`include`), `"once": true` fixes a row field after the first save, a page may carry up to three `"manage"` buttons.
- **Important bug fix:** Restarting a plug-in could leave a second copy of it running.
- **Important bug fix:** A set-up step shown again could show empty lists, and the next step then saved them empty.
- **Fixed:** Diagnosis: clearing fault codes is no longer refused as driving right after a drive; *Connect* keeps the last result; reading and quick search work with a hidden *Connect* button.
- **Fixed:** A trip no longer starts with minutes in which the car was still parked.
- **Fixed:** Conversion output while typing, the channel menu of plug-ins, dragged rows jumping back, hidden tiles that could not be switched on again, and small display faults.

## 0.9.7 Beta
- **New:** The tile *Car data* on Home offers every value your car reports: each door, window, wheel and light on its own, the figures of charging and of the particle filter, and the plug-ins' own channels under the name of the plug-in. In its settings *All* ticks everything, *Automatic* goes back to the usual set.
- **Improved:** The tile can be set up in *Customise dashboard* also while it has nothing to show.
- **Improved:** The warning for the coolant level is called *Coolant level*, so it no longer reads like the temperature.

## 0.9.6 Beta
- **Live diagnosis and important bug fixes - recommended for everyone.**
- **New:** A plug-in that can talk to the diagnostic plug gets a live Diagnosis page: connect, Quick or Full reading, clearing after a question, and an ELM Terminal with help. It needs a plug-in that offers it.
- **New:** The ELM Terminal explains every error answer of a control unit and of the plug in words.
- **New:** Plugin API: the call `diag-session` for a live connection, and `scan-aside` - reading the scans says which codes were marked done or hidden and how many are open.
- **Improved:** Only open fault codes are counted. The Home tile Security shows their number first.
- **Improved:** A fault code carries *Done* and *Hide for good* as two icons; a control unit shows its hardware version too.
- **Improved:** Each control unit keeps its own history (done, no longer there, hidden) with date and time, instead of a list of whole scans. The request log is no longer shown on the page.
- **Important bug fix:** After a diagnosis nobody answered, the Diagnosis page could take 30 seconds to open.
- **Important bug fix:** Installing or updating a package right after its source published a new version now reads the list and the description afresh.

## 0.9.5 Beta
- **Security:** A plugin's service could put a link into its own data folder, make the app write through it and so gain the rights of the app. The app no longer follows such links.
- **Security:** Only the administrator can add plugins and integrations in the setup step of a new car.
- **Security:** A device locked with the passcode now also locks the pages and actions of plugin services.
- **Security:** A crafted sign-in link could lead to another website after signing in with a passkey.
- **Security:** Users who are not the administrator no longer see the values a plugin sent in the tables of the Log, Debug and Raw data pages and in the rows of its settings.
- **Important bug fix:** A factory reset could take the right to run away from the system's Python; plugins, or the app, then did not start again until the add-on was rebuilt.
- **Important bug fix:** An amount typed with a thousands mark (1.200) was saved as 1.20; after a refused save in another currency, older fill-ups could be converted a second time.
- **Important bug fix:** A mistyped tyre pressure (24 instead of 2.4) deleted the stored values; it is now refused with a message.
- **Important bug fix:** One refused value dropped the other values too: resent data of the same moment, or everything a connector read.
- **Important bug fix:** A drive did not end at once when the car sent its position one more time just after the ignition went off; a stop of a few minutes then joined two drives and no message came.
- **Important bug fix:** A drive with more than ten minutes without signal no longer stays split in two: the positions delivered later join the same drive.
- **Important bug fix:** A message (also the alarm) that could not be sent was taken as sent when the same text came up again within three minutes.
- **Important bug fix:** After a refused save of a plugin's settings the typed conversions were lost, and with two boxes for one channel the unused one could win.
- **Fixed:** A tyre, door, window, light or warning measured earlier than the others is no longer lost. An outdated value is now answered `ignored (older than the stored value)` instead of `stored`.
- **Fixed:** A delayed delivery that removes a signal no longer overwrites or removes newer values.
- **Fixed:** A track no longer changes position or speed when another plugin holds them; when it moves the car, the old town and street go.
- **Fixed:** Home Assistant plugin: nothing is stored while the chosen VIN entity does not match the car; a chosen town or street stays after the car moves.
- **Fixed:** Values sent through `signals` reach the Home Assistant sensors at once, and a refused `history` entry is reported also with `return=minimal`.
- **Fixed:** Plugin services now receive the documented headers `X-CA-Vehicle` and `X-CA-User`, and find settings they write themselves in their settings file at once.
- **Fixed:** The app's own CSV files of trips and fill-ups are read back correctly in every language.
- **Fixed:** A repeating appointment opened from the calendar keeps its repetition, and a refused save on the tyre page keeps what was typed.
- **Fixed:** A contract booked from a scanned paper gets the end reminder; a part not yet fitted stores no odometer reading; the price per extra kilometre keeps its decimals.
- **Fixed:** Every update of a plugin or integration left its old copy on the disk; a factory reset left safety copies, uploads, imports, map pictures and deleted database rows. Now nothing unused stays.
- **Fixed:** Hints, texts and manuals that said something the app does not do (tokens, recovery codes, forgotten password, names of settings) are corrected.
- **Fixed:** No line is drawn above the first switch at the top of a settings window.
- **Fixed:** A table page shows yes / no as a mark and heads a group of choices with its words, not with the stored short name.
- **Fixed:** The sort handle of a row you can sort reaches over the whole row, its open fields included.
- **Fixed:** A plugin with nothing to fill in is no longer offered to be set up.
- **Improved:** Settings pages of large plugins are much smaller, each delivery of a plugin costs less, and saving without a change no longer restarts its service.
- **Improved:** On the trips page the button is now called *Export / Import*, so the import is found.
- **Improved:** File fields have a button in the look of the app, on every page.
- **Improved:** The sort handle of a row you can sort wears the colour of the row.
- **Improved:** After a car is restored, its old drives are compacted at once; an answer of a plugin's service that is too large is said in the plugin's log.
- **Improved:** Trips, *Export / Import*: saving, the GPX import and the CSV import each have their own part with a short explanation; *Manage place names* is now a button in the form of a trip.
- **Changed:** The note about the tax office is gone from the trips page and the PDF of the trips.
- **Changed:** A plugin no longer gets a link in *More* or a place in the bottom bar (its settings card for that is gone; the same pages no longer show twice); open its pages from its card. Integrations keep their links.

## 0.9.4 Beta
- **Important bug fix:** A parked car's drive became a trip, and "trip finished" was sent, only when new data arrived or the Trips page was opened. The app now closes it by itself about ten minutes after the last position.

## 0.9.3 Beta
- **Important bug fix:** With two lists of own rows in one plugin, the conversion of a new row could land on a row of the other list, and two new rows without a name could get the same id.
- **Important bug fix:** A new row started with a leftover formula. Conversions no row can use are removed once with this update; please check the conversions of rows you added with 0.9.2.

## 0.9.2 Beta
- **Security and important bug fixes - recommended for everyone.**
- **Security:** The vehicle identification number no longer appears in logs and histories, also not in older lines.
- **Security:** A backup without a passphrase holds no code and no key in readable form.
- **Security:** The station search no longer goes online while loading from the internet is switched off.
- **Important bug fix:** Restoring a car could leave out a large plugin without a word and cut long lists. Everything set in the app now comes back: notification choices per car, large cars in full, plugins set up and running again, your own price sources and the plugin tokens.
- **Important bug fix:** A link to one car could show another, and an address with a slash at the end showed the car's number instead of its name.
- **Important bug fix:** Large settings pages of a plugin could not be saved, and the list of channels could be empty after changing pages.
- **Important bug fix:** The switch that takes the next inspection from a scanned registration certificate saved nothing, and the lead time of dates was hidden while the low tank message was off.
- **New:** A **Delete** window on the log page of a plugin: you tick what goes - log lines and traffic, data points and history, raw data and connection map, the car's values only this plugin sent, the plugin's settings. The log and the raw data on the settings page each have their own *Clear* button.
- **New:** Nothing stays behind: deleting a row, choosing another channel or uninstalling a plugin also removes its data points, history, raw data, charts and the last value only it sent.
- **New:** **Database cleanup** (Settings, System) removes what is no longer needed, shows the room saved and runs weekly by itself.
- **New:** The car's **alarm system**: a new channel `alarm_state` (disarmed, armed, alarm, off) for plugins, Home Assistant and MQTT; the Security page shows it, and a message comes at once when the alarm goes off (on by default).
- **New:** While a drive is being recorded, its bar also stands on top of the Trips page.
- **New:** A button next to a received value lets a conversion send its result to the channel right away.
- **New:** Tiles look ahead: AdBlue, the next refuel in days, kilometres a year and about when the soot filter may regenerate next.
- **Improved:** The start page of a car and the Security page open faster, the settings page of a plugin is about half as big, and unchanged values are not sent again.
- **Improved:** Routes of older drives take about a fifth of the room, nothing is lost. Going back to an older version needs the backup made before the update.
- **Improved:** The add forms of the workshop already hold today's date and the current mileage, *Done* asks with what will be set anew, and the page about short trips says plainly how things stand.
- **Improved:** Loading maps and prices from the internet is asked once on the page itself; the switch *Refuelling abroad* is gone.
- **Improved:** A plugin's settings are calmer: *Files for the car* shows what is in the car, the latest version and the file to download, and the log settings are saved as you tap.
- **Improved:** The app shows new values by itself when it comes back from the background, the soft tap works on iPhone again, the driving style has seven names and a bar for each part, and buttons and spacing look the same everywhere.
- **For plugin makers:** a signal named exactly like a channel with one value (for example `alarm_state`) also fills that channel (not the odometer and the VIN), except for a row of the plugin of that name that is not connected to it; further an output box, rows named by channel or id, an own icon, one channel per field, no more limit of 60 fields or rows, and the new manual page *Convert values*.
- **Tested with real data:** large amounts of real vehicle data - hundreds of trips, thousands of positions and values, several plugins and integrations that deliver data all the time.

## 0.9.1 Beta
- **Speed:** pages of a car with several plugins and integrations were slow (about a second each) since 0.8.24; they open fast again.

## 0.9.0 Beta
- **Plugins and integrations get clean channels: own channels are named after their plugin, late values keep their time, and every mistake of a plugin is told in the log.**
- **Security:** An *Update* an administrator presses now keeps the approval given when the package was installed - also when the package's own styles or scripts (`custom.css` / `custom.js`) changed in the update. Installing a package IS the approval; nothing updates on its own. Foreign names are still checked: a plugin cannot write an official channel of the car under another plugin's name.
- **New:** Own channels: a value that has no official channel is named `<plugin id>.<name>` and only that plugin writes it. For now every other name is still taken (an older plugin keeps working) and the log says that it should be renamed; later such names will be refused, announced beforehand. Removing a plugin, or an update that no longer names a channel, removes those own channels with their values and chart samples.
- **New:** Late values keep their time. Everything a plugin delivers days late (up to 3 days: a `batch` with `history`, the signals, the chart series, the track points) is stored with the time it was MEASURED; an older value never overwrites a newer one. A tank jump or a charging session that is noticed late is dated by its measurement, and a late odometer reading belongs to its day (a figure a person typed stays the newest).
- **New:** Mistakes of a plugin are told: every refused call (a wrong field or value) and every field that is not stored because another plugin has taken its interface is written as a warning to the log of the plugin AND to the log of the add-on, with the reason (the same one at most every 10 minutes).
- **New:** The warning bar shows the ash of the oil filter (a warning from 90 % of its limit). New page *All channels on one page* (`docs/channels.md`) lists every channel with type, unit and limits.
- **Changed:** Old free signals that are a channel number or yes / no value (such as `power.clamp15`) are COPIED once into the official channel (with their time); the free signal stays, so a plugin that reads it back keeps working. Before that the app makes a copy of the database.
- **Improved:** The design pages package (plugin and integration) is offered in the normal add-on too, no longer only in the Developer add-on.
- **Fixed:** A late tank jump no longer swallows a real refuel made later; a late charging end is dated by its measurement.
- No other important bugs fixed in this release.

## 0.8.24 Beta
- **A warning bar under the picture of the car, built from icons you can switch on and off per car.**
- **Security:** No security changes in this release.
- **New:** The start page shows a **warning bar** under the picture of the car: only icons, green first, then yellow, then red. A tap opens a field with its title and value, a second tap opens its page, another field or 10 seconds closes it. Fields: ignition, diagnosis, messages, particle filter, fuel and charging (with percent and minutes left), refuel / enter fill-up, AdBlue, additive, 12 V battery, tyres, oil level and temperature, washer fluid, brake pads, brake fluid, coolant, doors and windows, not locked, handbrake, lights, ice risk, climate, charging fault, service due, maintenance, inspection, appointments, parked for long and old data. A field appears only when the car or the app has the value.
- **New:** *Edit dashboard* shows every field of the bar: tap one to switch it on or off for this car; fields the car has no channel for are grey and dotted and gathered under *Missing channels*. The settings of the car (tab Car) hold the same switches, the limits (for example days before an inspection) and a preview with made-up values.
- **New:** Five channels for the Plugin API, the Home Assistant bridge and MQTT: `washer_low`, `brake_pad_warning`, `coolant_low`, `brake_fluid_low` (yes / no) and `additive_level_pct` (diesel). They are in the car data, the channel pickers, the connection map and both API docs.
- **Changed:** The two rows above the picture (ignition, doors and windows) and the chips of the inspection and the maintenance under it are now fields of the warning bar. The diagnosis field shows an engine symbol only when a control unit of the engine or the drive has a fault.
- **Fixed:** In the dialog *Photo and video* the three choices of the video background are equally high again and no longer cover the line above them.
- No other important bugs fixed in this release.

## 0.8.23 Beta
- **Packages may bring their own look (approved by an administrator), three personal switches together, lighter pages, and the search for stations works again when the map server is down.**
- **Security:** The new own scripts and styles of a package (`custom.js` / `custom.css`) run only after an administrator approved exactly those bytes - the approval page shows the full checksum and a warning, a changed file needs a new approval (also on *Update*), and a script runs only on the package's own pages. The app cleans the style sheet before it is sent: it applies below the package's page only, and a selector, value or condition that is not closed in itself (which a browser could read differently) is left out. No other security fixes in this release.
- **New:** The personal settings (tab User) now hold three switches together: *Soft tap when using the bottom bar* and *Allow zooming* (moved there) and the new *Sweep animation on the start page* (off by default): the bars and marks of the tiles drive from 0 to their value once when the start page opens (then not again for 5 minutes for that car on that device) - not when values refresh, never if the device asks for less motion.
- **New:** A package with pages may bring **its own styles and code for those pages** (`custom.css` up to 40 KB, `custom.js` up to 60 KB, named in its `files`). They load only on the package's own pages, only after an administrator approved exactly these files (the approval page shows the full checksum and a warning; a changed file needs a new approval), the style sheet is scoped to the package's pages and cleaned by the app (no outside addresses, nothing fixed on the screen). The value cells of a display page carry `data-shape`, `data-pct` and `--v` for them, and a ring or bar may ask `"animate": "sweep"` - it drives 0 to 100 % to its value when the page opens, done by the app.
- **Faster:** scripts and style sheets are now sent without comment lines, indentation and blank space no browser needs (the files themselves are unchanged). A first visit loads about 13 KB less (166.6 to 153.6 KB, a script alone 54.1 to 43.0 KB).
- **New:** A field of a row in an `items` setting may ask for `"width": "half"` - two such fields stand side by side in one line (a plugin can put a choice next to another). A row may now carry up to 12 fields (10 before). Both are optional additions; older packages are not affected.
- **Changed:** The card of the price sources no longer shows an "in use" mark on a source - the key state of Tankerkönig (connected, rejected, ...) says what matters.
- **Fixed:** In the address field of the station search the round search button no longer sits right at the edge.
- **Changed:** A recorded trip names its source by the plugin only ("Example car"), without the version; the version stays stored with the trip.
- **Fixed:** The search for fuel stations and charging points no longer fails with "the station service does not answer" when the main server of the map data (Overpass) is down or overloaded: the same question (the area of the search: position and radius) goes on to three other public servers running the same software (overpass.openstreetmap.fr, overpass.kumi.systems, overpass.private.coffee - other operators than the main server), and a server that answers with an error page counts as no answer. Abroad (where only the map data is used) the search works again.
- **Improved:** The card of the price sources shows whether the Tankerkönig key works: *connected*, *key rejected*, *Tankerkönig reports an error*, *not reachable* or *not checked yet* (and when it was last seen). The key is looked at once with one small request when it is saved, and every search shows what it found. The key itself is never shown or logged.
- **Fixed:** The update note at the bottom left names every kind on its own line - system, plugins, integrations, new plugins, new integrations - and each opens its own page (an integration update no longer leads to the Plugins page).
- No other important bugs fixed in this release.

## 0.8.22 Beta
- **Improved and secured: plugins draw pages like integrations, links and buttons in text pages, and the libraries are up to date - security fixes included.**
- **Security:** urllib3 2.8.1 closes two issues of high severity in the library the app uses for its web requests: proxy headers disclosed through tunnels in low-level redirects, and gzip streams of several members that could repeat data and exhaust memory. Also updated: FastAPI 0.168.1, uvicorn 0.58.0, multidict 7.3.0, http-ece 1.2.2. The whole test suite ran against the new versions.
- **New:** A plugin may describe the same pages as an integration (values as rings, bars and numbers, tables, charts, texts, lists) and the app draws them in the same design. `reminders` of a plugin run like those of an integration.
- **New:** A text page may hold a link (`https` only) and a button of the package, next to headings, paragraphs and lists.
- **New:** A button on a table row answers with a small message of the plugin (info, warning or error) without leaving the page, then the table reads itself again.
- **Changed:** In the web app of ONE car on a phone the car's name under the page title is left out (more room at the top; the buttons stay centred on the header).
- **Fixed:** The head of a package's own page (for example the sound editor) lay under the clock and the island in the installed iPhone app; it now starts below the status bar. On a phone the head and the foot are one slim line each, the foot drops its slogan and clears the home bar.
- **New:** Security, Diagnosis: a line above the control units says how many were read and how many have faults (a chip for each unit with faults jumps to it), clean units are folded to one line, and a filter shows only the units with faults.
- **Improved:** Table pages on a phone are a list of cards: the first value as the title, every other value on its own line with its column name, empty values left out, the buttons along the bottom. The column that only holds the icon is no longer shown as a column.
- **New:** A switch on every row of a table page (`row_switch`) turns one yes / no setting of a package on or off, and asks before it goes off if wanted.
- **New:** Table pages: a note per group (`group_note`), the order of the groups (`group_order`), a row that opens a page (`row_page`), a small curve unfolding under a row (`series_field`); a row without its key gets no row buttons. A page may wait for a plugin (`needs_plugin`), and a tile from a row can be coloured by the row (`color_field`).
- **New:** A long table page comes in pieces of 50 rows; *Load more* fetches the next ones (search and sorting stay), so nothing waits for rows nobody scrolled to.
- **New:** A text page may hold a framed hint (`note`, level info, warn or error) and help that folds open (`more` with a `title`).
- **Faster:** The trips page measures the open GPS track again only when it changed (or after a minute), not at every visit - the pages of the log book with a long track opened about 100 ms faster.
- **New:** A button with `"place": "row"` stands only on the rows of a table page (not on the tile, not in the settings, counts in neither limit).
- **New:** A table row of an integration may carry a button of the plugin that belongs to it (`row_buttons`: `<package id>:<button id>`).
- **New:** A table page may sort by its column heads, filter by a search box, show a symbol in front of a row and carry buttons of the package on every row (the plugin gets the row it was pressed on).
- **New:** A switch of a package may ask before it goes off (`confirm_off`), for what cannot be undone.
- **Removed:** The button *Take over from an old package* is gone again; it was a one-time move of a package to its successor. The two-package move needs no feature of the app any more. A package that is switched off no longer holds the addresses of its service.
- **For package authors:** `tools/design_pages.py` is a made-up package with every kind of page, for a plugin and for an integration, to look at a new design in one go. `docs/building-blocks.md` says where this is going.
- No other important bugs fixed in this release.

## 0.8.21 Beta
- **New and improved: take over from an old package, names in the addresses and richer pages for integrations - no security fixes in this release.**
- **New:** *Take over from an old package* on the settings page of a plugin or integration: copies the settings, the connection token (it moves, so a file or card that holds it keeps working), the channel bindings, the rows of the pages, the log, the saved values, the limits and colours of the tiles and the files of the service's data folder from an older package of the same car. The old package stays, switched off. The approval of a service is never taken over.
- **New:** Addresses use names, not numbers: `/v/<car>/plugins/<package id>/...`, `/v/<car>/integrations/<package id>/...`, flat list pages (`/fuel`, `/maintenance`, `/trips`, ...) and `/costs`, `/vehicle`. Every old address is sent on to the new one (form and query kept); `/api/v1` and the addresses of services are untouched.
- **New:** Integrations draw pages of their own: tiles with rings, bars and numbers, inner tabs, tables, charts over the last drives (3 / 5 / 10 / 20) with zoom, read-only text pages, up to ten pages, hidden helper pages. The person sets limits and colours per tile in a small window.
- **New:** Every integration has a settings page with its log and the card to uninstall it; the plugin log shows the complete current state, traffic lines and what was sent, and loads itself.
- **New:** A package may use up to ten small fields per row of a catalogue (before eight). `POST /api/v1/vehicles/{id}/series` takes values over time. Every channel is reachable from every interface (picker, icon, example, documented).
- **Improved:** The window that asks before something is removed has one frame and the red button is the strong red of the app. Values use the decimal sign of the language.
- **Improved:** A package that is switched off holds no route of its service, so a replacement can be approved; it cannot be switched on again while the replacement holds the routes.
- **Improved:** What a service answers on its own routes is handed on byte for byte.
- **Note:** A draft of one building-block system for plugins and integrations is in the documentation (`building-blocks.md`); nothing in it changes how packages work yet.

## 0.8.20 Beta
- **New and improved: a clearer soot filter, a 12 V battery tile and calmer numbers - no security fixes in this release.**
- **New:** A page for the soot filter of a diesel (tap the tile): what the car reports now, what the values mean and your limits.
- **Improved:** The soot filter tile has a scale with your yellow and red zones and a mark where the soot is now, plus a bar for the oil ash. It is drawn again as soon as you choose a limit - before, the new limit only showed after a reload.
- **New:** A tile for the 12 V battery with the resting voltage. Below 11.9 V it turns yellow and says to charge the battery, because the car might not start safely.
- **Improved:** A figure and its unit (650 km, 4.9 g, 10 l/100 km) never part at a line break any more - on every page and in every language.
- **Improved:** The tyre page opens on the tab of the set that is mounted (summer if none is).
- **New:** Three optional channels (`dpf_soot_warn_g`, `dpf_soot_max_g`, `oil_ash_max_g`) let a car or plugin report the limits of its soot filter. The soot filter tile and page then use them instead of your own figures, one by one; what the car does not report stays your choice.

## 0.8.19 Beta
- **Security - this update is recommended for everyone who uses plugins with a service.**
- **Security:** Pages and answers of plugin services now carry safe default headers: the browser may not guess the type of a file, links leave only the address of this site as referrer, other sites may not embed a plugin page, and a plugin page cannot point its forms or its base address to a foreign site. A plugin that sets one of these headers itself keeps its own.
- **Stability:** Deliveries from plugins (data, logs, tracks, events, scans, trips, refuels, signals, batches, plugin settings) no longer hold up the rest of the app while they are written. The pages stay quick even while a plugin sends a lot at once; the deliveries are still stored one after the other, so a repeated delivery is never stored twice.
- **New:** A page with the names of your places (home, office, ...) under Trips: rename a place, change its radius or delete it.
- **New:** The About page has a window of its own for Ko-fi and for the Telegram chat, each with its logo, a short text and a button. The small info symbol now stands only at real explanations.
- **Improved:** "1 entry", "1 trip" instead of "1 entries" - in English, German, Polish and French.
- **Improved:** The Interfaces page of a package is translated.
- **Improved:** The trip export (CSV and PDF) now follows the units of the server (miles instead of kilometres, if you chose so).

## 0.8.18 Beta
- **Important bug fix - this update is recommended for everyone who connects a car through a plugin.**
- **Important bug fix:** After a plugin starts again (update or restart), the car no longer looks as if it had just been on. The warning list, the due dates (oil change, service) and the VIN no longer count as a sign of life; the "Last reported" chip and "Connected" follow the real signals (ignition, position, speed, measured values).
- **New:** The community chat on Telegram is linked everywhere: on the About page (button), in the readmes, on the add-on page, in the manual and in the issue form. The pinned message there always shows the latest release and the Developer version.
- **Improved:** This changelog is one flat list now, a bold word at the start of each line says what it is (Security, Important bug fix, Stability, New, Improved).

## 0.8.17 Beta
- **Security and important bug fixes - this update is recommended for everyone.**
- **Security:** System settings (time zone, date and time, navigation, MQTT broker, prices, Google) and the raw copy of the database can only be opened and changed by administrators. Before, any signed-in person could.
- **Security:** A plugin service that runs on the same machine can no longer reach the pages of the app (backup, passwords, reset). Services work through the Plugin API with their token, as intended.
- **Security:** The folder with documents and photos stays closed to plugin services after a restore from a backup.
- **Security:** The language of the app is one choice for the whole app and can only be changed by administrators.
- **Important bug fix:** A recorded trip keeps its distance when you only change its category or purpose. Before, the distance was erased and the trip dropped out of the totals and the logbook.
- **Important bug fix:** A position with a time in the future can no longer freeze the position of the car and hide the trip that is running.
- **Important bug fix:** Numbers like nan or inf are refused in forms. Stored, they could make a page fail for good.
- **Important bug fix:** Plug-in hybrid: a charge is no longer dropped because of a refuel on the same day, and the range uses only the main tank.
- **Important bug fix:** Miles per kWh were converted 2.6 times too high. Now correct.
- **Important bug fix:** Restoring a car backup keeps the appointment of a contract end (no more doubled reminders).
- **Important bug fix:** Trips from a GPX file use local time, like all other trips.
- **Stability:** The app no longer holds the database while it waits for the network (sources, update check). The Plugin API and the pages stay responsive.
- **Stability:** Taking back the approval of a plugin service no longer hangs for 30 seconds.
- **Stability:** A slow service in a set-up step no longer stops the whole app.
- **Stability:** A failed update check (no connection) is tried again after an hour, not at every pass. The track of a car is trimmed in steps, so deliveries are faster.
- **New:** Late deliveries of a car without a connection count up to 3 days (feature `history-3d`). Late first positions move the start of a trip back, so it keeps its real start.
- **New:** Web app on the home screen: after a minute or more in the background the page is read again and you stay where you were. Not while you type, put a list in order or play a video.
- **Improved:** The notes at the bottom of the side bar vanish at once after you opened the page.
- **Improved:** The name fields of a trip stay empty; the address is the hint inside.

## 0.8.16 Beta
- Late deliveries of a car without a connection count up to 3 days, and late first positions move the start of a trip back. The side bar notes vanish at once after you opened the page. The name fields of a trip stay empty, the address is the hint inside.

## 0.8.15 Beta
- New optional integration Tuning (stages, parts, tune versions with a hex comparison, measurements, gearbox changes, approvals), offered under Integrations and in the new car guide; the menu names integrations in the language of the page; demo cars come with two stored diagnostic scans; a conversion typed into a new plugin row is kept at the first save; the place names of a trip start with its address; the calls card follows the period; MCP deletes odometer readings and keeps the order of pages left out.

## 0.8.14 Beta
- New window Data traffic under About (all plugins, the app itself, request log, MB per 100 km); late data can be resent after a gap (history, duplicate check, per-sender count); more MCP tools (widgets, navigation, reminders, workshop, odometer, fuel, staged commands); one progress bar for scans of the receipt, odometer photo, registration certificate and documents, with real upload percent, faster reading and rotated receipts read.

## 0.8.13 Beta
- Data traffic as a Home tile and in the design of the function rows; plugin tab bar with five tabs.

## 0.8.12 Beta
- New tab Data traffic (Plugins): how much data goes in and out for the car, split by channel (plugins, connectors) and per 100 km, with a chart. Diagnosis: a clearing nobody confirms ends after 6 hours, a plugin can give a request back, and Discard throws it away. The Save button of the plugin settings always says Save; the add buttons are symbols on a phone.

## 0.8.11 Beta
- Diagnosis: quick and full search, read one control unit, partial reports, a cleaner scan tile, the page returns to the unit you worked on. Settings of plugins: headings between own rows, handles to put own entries in order, up to 60 own entries.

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

## Older versions

The changelog of every version before 0.8.0 (0.7.24 and older) is in the [archive](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.archive.md). The same in German: [Deutsch](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.archive.de.md).
