# Aplikacja na telefonie i dostęp z zewnątrz

[🇬🇧 English](web-app.md) · [🇩🇪 Deutsch](web-app.de.md) · 🇵🇱 Polski

Car Assistant możesz otworzyć na trzy sposoby. Który pasuje, zależy od tego, czego chcesz – ta strona przechodzi przez wszystkie, z krokami i zwykłymi sposobami doprowadzenia **https** do aplikacji.

| Sposób | Czego potrzebujesz | Link prosto do jednej strony (na przykład *Paliwo*) | Powiadomienia na telefonie (web push) |
|---|---|---|---|
| **1. Przez Home Assistant** (panel na pasku bocznym, aplikacja Companion) | niczego | nie | nie |
| **2. Własny adres** (port + https) | port, sposób dotarcia do niego przez https, użytkownik | **tak** | **tak** |
| **3. W sieci domowej** (`http://<IP>:<port>`) | port, użytkownik | tak (bez https) | nie (wymaga https) |

Jeśli chcesz tylko obejrzeć aplikację i raz dotknąć *Paliwo*, wystarczy sposób 1 i nie potrzebuje niczego. Jeśli chcesz mieć na ekranie głównym link, który od razu otwiera *Paliwo*, albo powiadomienia, potrzebujesz sposobu 2.

Które telefony i przeglądarki działają (stare Safari pokazuje strony zepsute): [Wymagania systemowe](install.pl.md#wymagania-systemowe).

## 1. Przez Home Assistant (nic do ustawiania)

Aplikacja jest częścią Home Assistant: ma własny panel na pasku bocznym. Adres panelu to

```
https://<adres, pod którym otwierasz Home Assistant>/<nazwa aplikacji>
```

**Na telefonie:** użyj panelu na pasku bocznym aplikacji Home Assistant Companion. Ikona na ekranie głównym zrobiona z tego adresu otwiera sam Home Assistant (jego własną stronę startową), a nie aplikację – dla aplikacji na ekranie głównym osobno dla każdego auta użyj sposobu 2. (Wersja 0.7.1 pokazywała adres w ustawieniach tak, jakby działał; to był błąd i już go nie ma.)

**Co dostajesz:** stronę startową aplikacji (pulpit); *Paliwo* jest jednym dotknięciem na pasku u dołu. Działa wszędzie tam, gdzie działa Home Assistant – także przez zdalny dostęp Home Assistant Cloud ([Nabu Casa](https://www.nabucasa.com/pricing/)), który daje jeden adres do samego Home Assistant (nie testowaliśmy każdej konfiguracji).

**Czego nie dostajesz:**

- **Linku prosto do strony.** Home Assistant pokazuje aplikację wewnątrz własnej strony, więc adresować można tylko stronę startową.
- **Powiadomień na telefonie.** Web push wymaga adresu samej aplikacji (sposób 2). *Ustawienia → Użytkownik → Powiadomienia* oferuje je tylko tam. Dla użytkownika Home Assistant jest inna droga, patrz koniec tej strony.
- **Kluczy dostępu (passkeys)** – one także wymagają adresu samej aplikacji.

## 2. Własny adres (linki do strony, powiadomienia)

Własny adres prowadzi **prosto do aplikacji**, nie przez Home Assistant. Daje `…/app/<auto>` (jedno auto jako aplikacja na ekranie głównym), `…/v/<auto>/e/fuel` (strona auta), powiadomienia i klucze dostępu. Potrzebne są trzy rzeczy: port, użytkownik i https.

### Krok 1 – port dla aplikacji

*Ustawienia → Aplikacje → Car Assistant → Konfiguracja → Sieć*: wpisz wolny port dla `8099`, na przykład `8321`, zapisz i uruchom aplikację ponownie. W twojej sieci domowej aplikacja jest teraz pod `http://<IP Home Assistant>:8321`.

### Krok 2 – użytkownik

W aplikacji: *Ustawienia → Użytkownik* → utwórz użytkownika (nazwa i hasło, opcjonalnie klucz dostępu). Aplikacja **nie pozwala zapisać adresu do dostępu z zewnątrz bez użytkownika**: kto zna adres, musi się zalogować.

### Krok 3 – https z internetu do tego portu

https musi się gdzieś kończyć: sama aplikacja mówi zwykłym http na swoim porcie, więc **coś przed nią** dodaje certyfikat. Który sposób pasuje, zależy od tego, co masz:

| Masz | Dobry sposób |
|---|---|
| Własną domenę, router z publicznym adresem IPv4, maszynę na proxy | **A** – reverse proxy |
| FRITZ!Box | **B** – MyFRITZ i proxy |
| Brak publicznego adresu IPv4 (DS-Lite) albo nie chcesz otwierać portu | **C** – tunel |
| Tylko ty i twoja rodzina macie mieć dostęp | **D** – VPN |

**A) Własna domena z reverse proxy** (zwykła droga)

1. Nazwa dla aplikacji, na przykład `car.example.com`, w DNS twojej domeny, wskazująca na twoje łącze domowe (nazwa dynamicznego DNS też działa).
2. Router przekierowuje port `443` (oraz `80` dla certyfikatu, jeśli twoje proxy tego chce) na maszynę z reverse proxy.
3. Reverse proxy odpowiada pod `https://car.example.com` z certyfikatem ([Let's Encrypt](https://letsencrypt.org/)) i przekazuje dalej do `http://<IP Home Assistant>:8321`:
   - [Nginx Proxy Manager](https://nginxproxymanager.com/): nowy *Proxy Host* – domena `car.example.com`, schemat `http`, host docelowy `<IP Home Assistant>`, port `8321`; na karcie *SSL* poproś o certyfikat i włącz *Force SSL*.
   - [Caddy](https://caddyserver.com/docs/quick-starts/reverse-proxy): `car.example.com { reverse_proxy <IP Home Assistant>:8321 }` – Caddy sam dostaje certyfikat.
   - [Traefik](https://doc.traefik.io/traefik/), nginx i inne działają tak samo: nazwa, certyfikat, przekazanie na port.

**B) FRITZ!Box z MyFRITZ**

- **MyFRITZ** daje twojemu FRITZ!Boxowi nazwę (`<coś>.myfritz.net`), która znajduje twoje łącze domowe także wtedy, gdy zmienia się jego adres IPv4 ([MyFRITZ](https://fritz.com/pages/myfritz)). Z własną domeną nie jest potrzebny: skieruj swoją nazwę na swoje łącze (dynamiczny DNS).
- **Udostępnienie portu** w FRITZ!Box (*Internet → Zezwolenia → Udostępnienia portów*) przekierowuje port z internetu na urządzenie w domu. Udostępnij port `443` swojemu **reverse proxy** (jak w A) – FRITZ!Box przekierowuje port, ale **nie** dodaje do niego https.
- **Brak publicznego adresu IPv4?** Wielu dostawców kablowych i światłowodowych dzieli jeden adres IPv4 między klientów (DS-Lite): przekierowany port IPv4 nie jest wtedy osiągalny z zewnątrz. Zapytaj dostawcę albo użyj IPv6 (w FRITZ!Box zezwalasz, żeby urządzenie było osiągalne przez IPv6) – albo sposobu C.

**C) Tunel** (bez otwierania portu w routerze; działa bez publicznego adresu IPv4)

Tunel, taki jak [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/), łączy mały program w domu z dostawcą; dostawca odpowiada za ciebie przez https. Potrzebujesz domeny w Cloudflare. W tunelu dodajesz publiczną nazwę hosta (na przykład `car.example.com`), której usługą jest `http://<IP Home Assistant>:8321` ([pierwsze kroki](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/get-started/)). Wszystko przechodzi przez dostawcę – pamiętaj o tym i zadbaj o mocnego użytkownika i hasło w aplikacji.

**D) Tylko dla ciebie, przez VPN**

Z VPN ([WireGuard](https://www.wireguard.com/), [Tailscale](https://tailscale.com/docs/how-to/set-up-https-certificates)) nic nie jest otwarte na internet: aplikacja jest osiągalna tylko wewnątrz VPN. `http://<IP>:8321` w VPN działa dla wszystkiego poza powiadomieniami, które wymagają https (Tailscale potrafi dać nazwę z certyfikatem).

### Krok 4 – powiedz aplikacji adres

*Ustawienia → System → Dostępne spoza Home Assistant* → *Własny adres aplikacji*: wpisz adres https **aplikacji** (`https://car.example.com` – sam host, bez ścieżki). **Nie adres Home Assistant** – ani ten, pod którym otwierasz Home Assistant, ani ten z Home Assistant Cloud (Nabu Casa: `<id>.ui.nabu.casa` albo własna domena, która tam prowadzi): wszystkie prowadzą do Home Assistant, nigdy do aplikacji. Od wersji 0.7.1 aplikacja odrzuca taki adres przy zapisie i sama go usuwa, jeśli został zapisany wcześniej (powie ci o tym raz w *Ustawienia → System*). Usuwa go tylko wtedy, gdy jest **dokładnie** tym adresem, pod którym otworzyłeś Home Assistant – host **i** port ten sam – albo gdy jego host to `nabu.casa`; adres aplikacji na innym porcie tego samego hosta albo pod własną nazwą nigdy nie jest ruszany.

### Krok 5 – korzystaj

- *Ustawienia → Użytkownik → Aplikacja internetowa dla jednego samochodu* pokazuje link dla każdego auta: `https://car.example.com/app/<auto>`. Otwórz go w Safari na telefonie, potem *Udostępnij → Dodaj do ekranu początkowego*. Użyj dokładnie tego linku.
- Tylko aplikacja uruchomiona z ekranu głównego jest aplikacją **jednego** auta: pokazuje to auto i nie ma znaku *Zmień pojazd*. W karcie przeglądarki i w Home Assistant ten znak jest zawsze – także na urządzeniu, na którym kiedyś otworzyłeś link w karcie. *Ustawienia → Użytkownik* ma *Pokaż wszystkie samochody*, żeby zdjąć z urządzenia ustawienie jednego auta.
- Link do strony, na przykład strony paliwa: `https://car.example.com/v/<auto>/e/fuel`.
- Powiadomienia: *Ustawienia → Użytkownik → Powiadomienia* → *Włącz na tym urządzeniu* (na iPhonie aplikacja musi najpierw być na ekranie głównym).

### Zadbaj o bezpieczeństwo

- Zawsze **https**: bez niego hasło wędruje niezaszyfrowane.
- Mocne hasło albo **klucz dostępu** (Face ID, odcisk palca). Aplikacja blokuje użytkownika po zbyt wielu błędnych próbach (*Ustawienia → Użytkownik*).
- Home Assistant zostaje za własnym logowaniem; oba adresy są niezależne. Więcej o zdalnym dostępie do samego Home Assistant: [Home Assistant: Remote access](https://www.home-assistant.io/docs/configuration/remote/).

## Błędy i co znaczą

**„App … does not exist”** po otwarciu linku do auta. Adres zapisany w *Ustawienia → System* to adres **samego Home Assistant**. Home Assistant odpowiada na `/app/<auto>` i szuka aplikacji o takiej nazwie. Użyj własnego adresu (sposób 2) albo panelu (sposób 1).

**Link pokazuje stronę startową, a nie stronę, którą chciałem.** Przez Home Assistant można otworzyć tylko stronę startową (sposób 1). Do linku do strony potrzebujesz własnego adresu (sposób 2).

**Brak przycisku powiadomień.** Web push działa tylko przez własny adres, z https i zalogowanym użytkownikiem. Panel Home Assistant nie może go odbierać.

## Powiadomienia bez web push (Home Assistant)

Z włączonymi czujnikami MQTT każde auto ma w Home Assistant czujnik **Ostatnie powiadomienie**. Pokazuje on, co aplikacja ogłasza dla auta, więc automatyzacja tam może wysłać to do aplikacji Companion na twoim telefonie. Przykład jest w [Podręczniku użytkownika](guide.pl.md) (*Bez push, przez Home Assistant*).
