# Car Assistant Developer

The same app as **Car Assistant**, built from the `dev` branch. Everything in the Car Assistant documentation applies: [github.com/Matze89x/ha-car-assistant](https://github.com/Matze89x/ha-car-assistant)

## How it differs from Car Assistant

- **A separate app** with its own data folder. You can run both side by side; nothing is shared.
- **Version `0.8.11.N`:** the release that comes next, plus the number of development steps. The *About* page, the System settings and the side bar show exactly this number.
- **Own names in Home Assistant:** if an MQTT broker (for example the Mosquitto app) is found, the sensors of this app carry their own names (`carassistant_dev ...`), so they do not mix with those of Car Assistant. Before you uninstall it, switch the sensors off (*Settings → System*) while the broker is running, or its devices stay in Home Assistant.
- **Configuration options** are the same as in Car Assistant (log detail, MQTT broker).

## Updates

When a new development version appears in the store, press *Update*. The app is then built again from the newest `dev` state on your device and fetches its parts from the internet.

If the install or an update ends with *Unknown error, see supervisor logs*, that is only Home Assistant's own wording. The reason is in *Settings → System → Logs*: choose *Supervisor* (and also *Core*) at the top right and look for `Can't build`, `Docker build failed` or `Client error on /addons/`. A lost internet connection is a common reason: try again, and restart the host if it stays.

If the store shows an old version, open the store, use the three dots at the top right and choose *Check for updates*.

## Move data between the apps

Make a backup of one car in one app (*Settings → Car → Back up & manage*) and restore it in the other.

## Manuals and links

- 📖 **Manual** - [English](https://matze89x.github.io/ha-car-assistant/) · [Deutsch](https://matze89x.github.io/ha-car-assistant/de/)
- 🚀 **Getting started** - [English](https://matze89x.github.io/ha-car-assistant/guide.html) · [Deutsch](https://matze89x.github.io/ha-car-assistant/de/guide.html)
- 📝 **Changelog** - [English](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.md) · [Deutsch](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/CHANGELOG.de.md)
- 💻 **Source code on GitHub** - [Matze89x/ha-car-assistant](https://github.com/Matze89x/ha-car-assistant)
- 🐞 **Report a problem** - [GitHub issues](https://github.com/Matze89x/ha-car-assistant/issues)

The app itself speaks English, German, Polish and French; the manual is in English and German.

## Report what you find

[Open an issue on GitHub](https://github.com/Matze89x/ha-car-assistant/issues)
