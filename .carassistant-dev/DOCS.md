# Car Assistant Developer

Same app as **Car Assistant**, built from the `dev` branch. Everything in the Car Assistant documentation applies: https://github.com/Matze89x/ha-car-assistant

- Own data folder: a separate app, you can run both side by side.
- Version `0.5.1.N`: the next release plus the number of development steps. The *About* page, the System settings and the side bar show exactly this number.
- Updates: when a new dev version appears in the store, press *Update*; the app is then built again from the newest `dev` state.
- If the install or an update ends with *Unknown error, see supervisor logs*: that is only Home Assistant's own wording - the reason is in *Settings → System → Logs* (choose *Supervisor*, and also *Core*, at the top right; look for `Can't build`, `Docker build failed` or `Client error on /addons/`). The app is built on your device and fetches its parts from the internet, so a lost connection is a common reason: try again, and restart the host if it stays.
- Configuration options are the same as in Car Assistant.
- To move data in: make a backup of one car in Car Assistant and restore it here (or the other way round).
