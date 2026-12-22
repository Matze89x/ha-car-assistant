# Connect your car - the simple way

🇬🇧 English · [🇩🇪 Deutsch](connect.de.md)

**You do not have to connect anything.** Car Assistant works for a car that is connected to nothing: you type the odometer, the fill-ups and the appointments - or take a photo of them (see [Quick entry](guide.md#quick-entry-the-odometer-and-fill-ups)). A *connection* only saves you the typing: the car, a charger or a service **tells Car Assistant** the odometer, the fuel level or the position by itself. This page shows the ways, from the easiest to the most demanding. Nothing here goes online unless you set it up.

## Which way fits me?

| I have ... | The way | Effort |
|---|---|---|
| nothing special, I type | [Way 0: no connection](#way-0-no-connection) | none |
| a car, a wallbox or a tracker that is **already in Home Assistant** | [Way 1: the Home Assistant plugin](#way-1-the-home-assistant-plugin) | about 10 minutes, no code |
| a plugin that somebody wrote for my car or service | [Way 2: a plugin from a source](#way-2-a-plugin-from-a-source) | about 5 minutes |
| my own box, script or service | [Way 3: your own box or script](#way-3-your-own-box-or-script) | for people who can program |
| the data of another app (Fuelio, a logbook, a GPX file) | [an import](#importing-is-not-connecting) | about 5 minutes |

## Words you will meet

- **Plugin** - the connection to a car, a charger or a web service. It brings values in and may carry commands back. A plugin belongs to **one car** and has its own *token*.
- **Integration** - an extra *page* or reminder inside the app (the additive plan, for example). It connects to nothing.
- **Source** - a list of packages (plugins, integrations) that you can install. The standard source comes with the app. Sources are read by the daily look for updates (until you switch it off) and when you use them.
- **Token** - a long secret word that says "this really is the plugin of this car". It is shown when it is made; the app keeps it encrypted, so an administrator can read it again on the plugin's settings page.
- **Connection file** - a small file with the address of Car Assistant, the token and the settings of a plugin, made for you in the set-up. You put it on the device that sends the data.

## Way 0: no connection

Type it or photograph it: the odometer on the dashboard, a fuel receipt on the *Fuel* page, an invoice on the cost page. Everything in the [guide](guide.md) works that way. You can connect later at any time - what you typed stays.

## Way 1: the Home Assistant plugin

Use it when **Home Assistant already knows your car**: the integration of the car maker, a tracker (for example the Companion App on your phone), a wallbox, a tyre sensor, a helper into which you type the odometer. For every value you tell Car Assistant which entity of Home Assistant delivers it. It works while Car Assistant runs as an app in Home Assistant, and only an administrator chooses the entities.

1. Open the car and open *Plugins* (the introduction at the first start also offers *Home Assistant* under *Extras*).
2. Tab *Add*: tap **Home Assistant**, read what it does and press *Allow*. If it starts switched off, switch it to *Active*.
3. Open its *Settings*. The values are listed in groups - *Vehicle*, *Fuel and range*, *Battery and charging*, *Wallbox*, *Position* ...
4. Click into a field, for example the odometer. A list of **likely entities** opens: type a part of the name to narrow it down and click one.
5. The line under the field says **what it delivers right now** (`64 %`, `86010 km`). If something is wrong it says so in words (*This entity does not exist*, *The unit does not fit*). Then *Save*.

From then on the values arrive at once, not every few minutes. Choose only the values you care about; the rest can stay empty.

**Typical choices.** Odometer: a sensor with the device class *distance*, or a helper you keep up to date. Position and trips: the *device tracker* of your phone or of the car and, if there is one, an *ignition* entity. Wallbox: its status, power and energy sensors. Everything else - units, special cases, recipes for a Traccar tracker - is in [The Home Assistant plugin](home-assistant.md).

## Way 2: a plugin from a source

A plugin that somebody wrote for **your car or service** is offered by a *source*.

1. *Plugins → Add*. The tiles show what the sources offer (press *Update list* if there is nothing).
2. Tap a tile. **What it does** says what the package sends to Car Assistant and reads from it. A package that brings **its own program** or **files** also shows what it may do: read it, then *Approve and install*. You approve exactly that description. An *Update* that you press yourself keeps this approval - nothing updates on its own.
3. Switch it to *Active*, then *Set up*. A guide in three steps follows: *Check* (is everything ready?), *Token* (a token is made and shown - copy it) and *Files* (the connection file for the device that sends the data, with instructions).
4. Put the file where the instructions say. The first values arrive when the device sends them.

**Only install packages from sources you trust** - a package with a program runs inside the add-on. How a source is added: [Sources and packages](sources.md).

## Way 3: your own box or script

Anything that can send an HTTPS request can report to Car Assistant: a box in the car, a script on a small computer, an automation. You need the **address** of the app from outside (see [outside access](web-app.md)), a **token** and the field names of the [Plugin API](api.md).

1. Install a plugin for the car (*Plugins → Add*, or *Install a file* with your own `plugin.json`) - it gives the car its token.
2. In its set-up (step *Token*) make the token. Copy it and give it to your program as `Authorization: Bearer <token>` (an administrator can read it again on the tab *General* of the plugin's settings).
3. Send values to the app - the [Plugin API](api.md) lists every field and gives examples. [Start here](start-here.md) gets a first plugin running in ten minutes. An AI assistant can write the script for you: [Write a plugin with an AI assistant](plugin-ai.md).

If you lose the token, make a new one: the old one stops working at once, and the new connection file replaces the old.

## Importing is not connecting

Data you already have in another app needs no connection: *Fuel → Export and import → Import CSV* (Fuelio and others), *Trips → Import* (GPX, a logbook CSV) and the backup of another Car Assistant (*Add vehicle → Restore from a backup*, see [Backups](backup.md)).

## Is it working?

- The **tile** of the plugin says when it last reported; the values it delivers show on the pages of the car (in the vehicle data they carry *from car*).
- The plugin's **Info** page lists what it really did (addresses and field names, never values); its **Logs** page shows what happened ([Logs](logs.md)). Switch the log on only while you look for a problem.
- Still stuck? *Settings → System → Diagnosis* records what goes in and out of the app, anonymised ([Diagnosis](diagnosis.md)).

## When something does not work

| What you see | Look at |
|---|---|
| The list of entities is empty | Home Assistant cannot be reached: the plugin works only while Car Assistant runs as an app inside Home Assistant |
| A value does not change | the line under the field (does the entity exist? does the unit fit?) and whether another plugin already took that value ([one interface, one plugin](home-assistant.md#one-interface-one-plugin)) |
| The odometer does not rise | a number *lower* than the highest known one is ignored on purpose - correct the wrong reading in [Odometer](guide.md#odometer) |
| A plugin from a source is missing in the list | press *Update*; the source must list it in its `index.json` ([Sources and packages](sources.md)) |
| The device gets *401* | the token is wrong or was replaced: load the new connection file from step 3 of the set-up |
