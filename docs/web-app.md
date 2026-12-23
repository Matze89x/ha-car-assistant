# The app on your phone and from outside

🇬🇧 English · [🇩🇪 Deutsch](web-app.de.md)

You can open Car Assistant in three ways. Which one fits depends on what you want - this page goes through all of them, with the steps and the usual ways to get **https** to the app.

| Way | What you need | A link straight to one page (for example *Fuel*) | Notifications on the phone (web push) |
|---|---|---|---|
| **1. Through Home Assistant** (the panel in the sidebar, the Companion app) | nothing | no | no |
| **2. An address of your own** (a port + https) | a port, a way to reach it with https, a user | **yes** | **yes** |
| **3. In your home network** (`http://<IP>:<port>`) | a port, a user | yes (without https) | no (needs https) |

If you want to look at the app and tap *Fuel* once, way 1 is enough and needs nothing. If you want a link on the home screen that opens *Fuel* at once, or notifications, you need way 2.

Which phones and browsers work (an old Safari shows the pages broken): [System requirements](install.md#system-requirements).

## 1. Through Home Assistant (nothing to set up)

The app is part of Home Assistant: it has its own panel in the sidebar. The address of the panel is

```
https://<the address you open Home Assistant by>/<the name of the app>
```

**On the phone:** use the panel in the sidebar of the Home Assistant Companion app. A home-screen icon made from that address opens Home Assistant itself (its own start page), not the app - for a home-screen app per car use way 2. (Version 0.7.1 showed the address in the settings as if it worked; that was wrong and is gone.)

**What you get:** the start page of the app (the dashboard); *Fuel* is one tap in the bar at the bottom. It works wherever Home Assistant works - also through the remote access of Home Assistant Cloud ([Nabu Casa](https://www.nabucasa.com/pricing/)), which gives you one address for Home Assistant itself (we have not tested every setup).

**What you do not get:**

- **A link straight to a page.** Home Assistant shows the app inside its own page, so only the start page can be addressed.
- **Notifications on the phone.** Web push needs the address of the app itself (way 2). *Settings → User → Notifications* offers it only there. For a Home Assistant user there is another way, see the end of this page.
- **Passkeys** - they need the address of the app itself, too.

## 2. An address of your own (links to a page, notifications)

An address of your own leads **straight to the app**, not through Home Assistant. It gives you `…/app/<car>` (one car as an app on the home screen), `…/v/<car>/fuel` (a page of a car), notifications and passkeys. Three things are needed: a port, a user and https.

### Step 1 - a port for the app

*Settings → Apps → Car Assistant → Configuration → Network*: enter a free port for `8099`, for example `8321`, save and restart the app. In your home network the app is now at `http://<IP of Home Assistant>:8321`.

### Step 2 - a user

In the app: *Settings → User* → create a user (name and password, optionally a passkey). The app **does not let you save an address for outside access without a user**: whoever knows the address has to sign in.

### Step 3 - https from the internet to that port

https has to end somewhere: the app itself speaks plain http on its port, so **something in front of it** adds the certificate. Which way fits depends on what you have:

| You have | A good way |
|---|---|
| An own domain, a router with a public IPv4 address, a machine for a proxy | **A** - reverse proxy |
| A FRITZ!Box | **B** - MyFRITZ and a proxy |
| No public IPv4 address (DS-Lite), or you do not want to open a port | **C** - a tunnel |
| Only you and your family should reach it | **D** - a VPN |

**A) Your own domain with a reverse proxy** (the usual way)

1. A name for the app, for example `car.example.com`, in the DNS of your domain, pointing to your home connection (a dynamic DNS name works, too).
2. Your router forwards the port `443` (and `80` for the certificate, if your proxy asks for it) to the machine of your reverse proxy.
3. The reverse proxy answers `https://car.example.com` with a certificate ([Let's Encrypt](https://letsencrypt.org/)) and passes it on to `http://<IP of Home Assistant>:8321`:
   - [Nginx Proxy Manager](https://nginxproxymanager.com/): new *Proxy Host* - domain `car.example.com`, scheme `http`, forward host `<IP of Home Assistant>`, port `8321`; on the *SSL* tab request a certificate and switch on *Force SSL*.
   - [Caddy](https://caddyserver.com/docs/quick-starts/reverse-proxy): `car.example.com { reverse_proxy <IP of Home Assistant>:8321 }` - Caddy gets the certificate by itself.
   - [Traefik](https://doc.traefik.io/traefik/), nginx and others work the same way: a name, a certificate, a pass-on to the port.

**B) FRITZ!Box with MyFRITZ**

- **MyFRITZ** gives your FRITZ!Box a name (`<something>.myfritz.net`) that finds your home connection even when its IPv4 address changes ([MyFRITZ](https://fritz.com/pages/myfritz)). With a domain of your own you do not need it: point your name at your connection (dynamic DNS) instead.
- A **port sharing** in the FRITZ!Box (*Internet → Permit Access → Port Sharing*) forwards a port from the internet to a device at home. Share the port `443` to your **reverse proxy** (as in A) - the FRITZ!Box forwards the port, but it does **not** add https for it.
- **No public IPv4 address?** Many cable and fibre providers share one IPv4 address between customers (DS-Lite): a forwarded IPv4 port cannot be reached from outside then. Ask your provider, or use IPv6 (in the FRITZ!Box you allow the device to be reached over IPv6) - or way C.

**C) A tunnel** (no port opened in the router; works without a public IPv4 address)

A tunnel such as [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/) connects a small program at home with the provider; the provider answers https for you. You need a domain at Cloudflare. In the tunnel you add a public hostname (for example `car.example.com`) whose service is `http://<IP of Home Assistant>:8321` ([getting started](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/)). Everything passes through the provider - keep that in mind, and keep the user and password of the app strong.

**D) Only for you, through a VPN**

With a VPN ([WireGuard](https://www.wireguard.com/), [Tailscale](https://tailscale.com/docs/how-to/set-up-https-certificates)) nothing is open to the internet: the app is reachable only inside the VPN. `http://<IP>:8321` on the VPN works for everything except notifications, which need https (Tailscale can give a name with a certificate).

### Step 4 - tell the app the address

*Settings → System → Reachable from outside Home Assistant* → *Own address of the app*: enter the https address **of the app** (`https://car.example.com` - a host, no path). **Not the address of Home Assistant** - neither the one you open Home Assistant with nor one of Home Assistant Cloud (Nabu Casa: `<id>.ui.nabu.casa`, or your own domain that points there): all of them lead to Home Assistant, never to the app. From version 0.7.1 the app refuses such an address when you save it, and takes it out by itself when it was saved earlier (it tells you once under *Settings → System*). It is taken out only when it is **exactly** the address you opened Home Assistant by - host **and** port the same - or when its host is a `nabu.casa` one; an address of the app on another port of the same host, or under a name of its own, is never touched.

### Step 5 - use it

- *Settings → User → Web app for one car* shows a link for each car: `https://car.example.com/app/<car>`. Open it in Safari on the phone, then *Share → Add to Home Screen*. Use exactly this link. The icon carries the car's name, and the phone writes that name under every notification the car's app receives (*from <car>*). If you want to read *from Car Assistant* there: also open `https://car.example.com/vehicles` and add that page as **Car Assistant**, switch the notifications on in that app and off in the car apps (else every message comes twice).
- Only the app started from the home screen is the app of **one** car: it shows that car and has no *Change vehicle* sign. In a browser tab and in Home Assistant the sign is always there - also on a device where you once opened the link in a tab. *Settings → User* has *Show all cars* to take the one-car setting off the device.
- A link to a page, for example the fuel page: `https://car.example.com/v/<car>/fuel`.
- Notifications: *Settings → User → Notifications* → *Enable on this device* (on an iPhone the app must be on the home screen first).

### Keep it safe

- Always **https**: without it the password travels unencrypted.
- A strong password, or a **passkey** (Face ID, fingerprint). After too many wrong tries the app blocks the user name **and the address** they came from for a while (5 tries and 15 minutes unless changed under *Settings → System*).
- **Behind a reverse proxy or a tunnel all visitors share one address:** the app sees only the address of the proxy (it does not read `X-Forwarded-For`). So a few wrong passwords from **anybody** block **every** new sign-in through that address for that time, yours too - passkeys as well. Devices that are already signed in stay signed in. **The way out:** open the app through the Home Assistant panel (it asks for no password) and press *Release* under *Settings → User → Blocked sign-ins*; restarting the app lifts the block, too.
- Home Assistant stays behind its own sign-in; the two addresses are independent. More on remote access to Home Assistant itself: [Home Assistant: Remote access](https://www.home-assistant.io/docs/configuration/remote/).

## Mistakes and what they mean

**"App … does not exist"** when you open a car link. The address saved under *Settings → System* is the address of **Home Assistant itself**. Home Assistant answers `/app/<car>` and looks for an app of that name. Use an address of your own (way 2) or the panel (way 1).

**The link shows the start page, not the page I wanted.** Through Home Assistant only the start page can be opened (way 1). For a link to a page you need an address of your own (way 2).

**No button for notifications.** Web push works only through an address of your own, with https and a signed-in user. The Home Assistant panel cannot receive it.

## Notifications without web push (Home Assistant)

With the MQTT sensors on, every car has the sensor **Last notification** in Home Assistant. It shows what the app announces for the car, so an automation there can send it to the Companion app of your phone. An example is in the [User guide](guide.md) (*Without a push, through Home Assistant*).
