# Installation

🇬🇧 English · [🇩🇪 Deutsch](install.de.md)

Requires Home Assistant OS or Supervised (apps). A plain "Home Assistant Container" install has no apps. Details: [System requirements](#system-requirements).

> Home Assistant now calls add-ons **apps**. Car Assistant runs as one; in this documentation *add-on* and *app* mean the same thing where Home Assistant is concerned (*the app* on its own is Car Assistant itself).

## System requirements

**Home Assistant**

- Home Assistant OS or Supervised with **Supervisor 2024.01 or newer** (that is Home Assistant 2024.1 or newer; the Supervisor updates itself). Older versions do not understand the folder entry of the app file (`map` with a `type`). Tested with Home Assistant 2026.11 and Supervisor 2026.12.
- A **64-bit** system: `aarch64` (for example a Raspberry Pi 3, 4 or 5 with 64-bit Home Assistant OS) or `amd64`. 32-bit systems (`armv7`, `i386`) are not offered.
- Internet to download the ready-made app at installation and with every update (and for the services you switch on yourself). Nothing is built on your device.

**Browser and phone** - Car Assistant is a web page, so its look comes from the browser, not from Home Assistant:

| Device and browser | Works well | Partly (some colours and layouts missing) | Does not work |
|---|---|---|---|
| iPhone and iPad: Safari, the Home Assistant app and every other browser there (they all use Safari's engine) | iOS / iPadOS **16.2** or newer | 15.4 to 16.1 | 15.3 and older |
| Mac: Safari | Safari **16.2** or newer | 15.4 to 16.1 | older |
| Android: Chrome, Edge, Samsung Internet, Opera, the Home Assistant app | Chromium **111** or newer | 105 to 110 | older than 105 |
| Windows, Mac, Linux: Chrome, Edge | **111** or newer | 105 to 110 | older than 105 |
| Firefox (all systems) | **121** or newer | - | older than 121 |

- An iPhone 8, X or newer can run iOS 16; an iPhone 6s, 7 or SE (1st generation) ends at iOS 15 (*partly*), an iPhone 6 or older at iOS 12 (*does not work*). On an iPhone another browser does not help: they all use the engine of iOS.
- Notifications on an iPhone (web push) need iOS **16.4** or newer and the app on the home screen ([The app on your phone](web-app.md)).
- A browser that is too old says so: Car Assistant shows a notice on top of the page (with a (?) to this table); *Understood* closes it for good in that browser. The notice is shown when the browser cannot do what the pages use (see below).
- Not supported: Internet Explorer, the old Edge (before 2020) and browsers that rebuild pages on a server (Opera Mini).
- Where the limits come from: they follow from the web functions the pages use (`:has()` needs Safari 15.4 / Chrome 105 / Firefox 121, container queries Safari 16.0 / Chrome 105 / Firefox 110, `color-mix()` Safari 16.2 / Chrome 111 / Firefox 113, the `<dialog>` element Safari 15.4), as the support tables of the browsers list them. The automatic tests of the project run in a current Chromium; older versions are not tried. If a page looks broken, the first thing to do is to update the browser or iOS.

## Install from the repository
[![Add the repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMatze89x%2Fha-car-assistant)

Or manually: App store → ⋮ → Repositories → `https://github.com/Matze89x/ha-car-assistant`. Updates then arrive automatically whenever the version number increases.

## Alternative: local app (testing, or no GitHub)
1. Copy the folder `carassistant` of this repository into the `local_apps` share of Home Assistant (Samba share `local_apps`, or SSH path `/local_apps/carassistant`).
2. Settings → Apps → *App store* (bottom right) → ⋮ → *Check for updates*. If nothing appears, hard-refresh the browser.
3. "Car Assistant" appears in the section *Local apps* at the top → Install → Start. Home Assistant downloads the ready-made image of the version in `config.yaml` (internet needed). If you changed the code yourself, remove the line `image:` from `config.yaml`: it is then built on your Home Assistant.
4. Enable *Show in sidebar*.

If it does not appear, `config.yaml` may be invalid – check Settings → System → Logs → *Supervisor*.

**Updating:** copy the new `carassistant` folder over the old one (the version number in `config.yaml` is higher). Reload the store; Home Assistant shows an *Update* button. Your data is kept.

## Ways to open it
- **Sidebar panel** (Ingress): always available, no port, no login.
- **Own port** (optional): App → Configuration → *Network*: the host port for `8099` is empty by default - enter any free port of your choice; create an account under *Settings → User* to unlock it (login page, optional passkey). If the port is already used, the app does not start and the app log says so – pick another one.
- **From outside:** reverse proxy with HTTPS to that port (see [DOCS.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.md)), or simply use your normal Home Assistant remote access – the sidebar panel works there too. Step by step, with every way: [The app on your phone and from outside](web-app.md).

## What next?
1. Open the app (*Car Assistant* in the side bar). A short introduction of five steps shows you around and asks for your first car - a name is enough.
2. Enter the odometer and your first fill-up: [Quick entry in the user guide](guide.md#quick-entry-the-odometer-and-fill-ups). It works without any connection.
3. Let values arrive by themselves: [Connect your car](connect.md) - four ways, from "with nothing" to your own script.
4. Open it from your phone and from outside: [The app on your phone and from outside](web-app.md).

## Support and community
Questions, ideas and news: [Telegram community](https://t.me/ha_car_assistant). Free and made in spare time – [Ko-fi](https://ko-fi.com/matze89x).

## Versioning
`0.FEATURES.BUGFIXES` – `0.2.1` = second feature release, first bug-fix. `0` becomes `1` with the first official release.
