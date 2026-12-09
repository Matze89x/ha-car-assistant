# Instalacja

[🇬🇧 English](install.md) · [🇩🇪 Deutsch](install.de.md) · 🇵🇱 Polski

Wymaga Home Assistant OS lub Supervised (aplikacje). Zwykła instalacja „Home Assistant Container” nie ma aplikacji. Szczegóły: [Wymagania systemowe](#wymagania-systemowe).

> Home Assistant nazywa teraz dodatki (ang. *add-ons*) **aplikacjami** (ang. *apps*). Car Assistant działa jako jedna z nich; w tej dokumentacji *dodatek* i *aplikacja* znaczą w odniesieniu do Home Assistant to samo (samo *aplikacja* oznacza Car Assistant).

## Wymagania systemowe

**Home Assistant**

- Home Assistant OS lub Supervised z **Supervisorem 2024.01 lub nowszym** (czyli Home Assistant 2024.1 lub nowszy; Supervisor aktualizuje się sam). Starsze wersje nie rozumieją wpisu folderu w pliku aplikacji (`map` z `type`). Sprawdzone z Home Assistant 2026.11 i Supervisorem 2026.12.
- System **64-bitowy**: `aarch64` (na przykład Raspberry Pi 3, 4 lub 5 z 64-bitowym Home Assistant OS) albo `amd64`. Systemy 32-bitowe (`armv7`, `i386`) nie są obsługiwane.
- Internet jeden raz, gdy aplikacja jest budowana na twoim Home Assistant (oraz dla usług, które włączysz sam).

**Przeglądarka i telefon** – Car Assistant to strona internetowa, więc jej wygląd zależy od przeglądarki, nie od Home Assistant:

| Urządzenie i przeglądarka | Działa dobrze | Częściowo (brakuje niektórych kolorów i układów) | Nie działa |
|---|---|---|---|
| iPhone i iPad: Safari, aplikacja Home Assistant i każda inna przeglądarka tam (wszystkie używają silnika Safari) | iOS / iPadOS **16.2** lub nowszy | 15.4 do 16.1 | 15.3 i starsze |
| Mac: Safari | Safari **16.2** lub nowsze | 15.4 do 16.1 | starsze |
| Android: Chrome, Edge, Samsung Internet, Opera, aplikacja Home Assistant | Chromium **111** lub nowsze | 105 do 110 | starsze niż 105 |
| Windows, Mac, Linux: Chrome, Edge | **111** lub nowsze | 105 do 110 | starsze niż 105 |
| Firefox (wszystkie systemy) | **121** lub nowszy | - | starszy niż 121 |

- iPhone 8, X lub nowszy może mieć iOS 16; iPhone 6s, 7 lub SE (1. generacji) kończy na iOS 15 (*częściowo*), iPhone 6 lub starszy na iOS 12 (*nie działa*). Na iPhonie inna przeglądarka nie pomoże: wszystkie używają silnika iOS.
- Powiadomienia na iPhonie (web push) wymagają iOS **16.4** lub nowszego i aplikacji na ekranie głównym ([Aplikacja na telefonie](web-app.pl.md)).
- Zbyt stara przeglądarka mówi o tym: Car Assistant pokazuje u góry strony komunikat (ze znakiem (?) prowadzącym do tej tabeli); *Rozumiem* zamyka go na stałe w tej przeglądarce. Komunikat pojawia się, gdy przeglądarka nie potrafi tego, z czego korzystają strony (patrz niżej).
- Nieobsługiwane: Internet Explorer, stary Edge (sprzed 2020) oraz przeglądarki, które przebudowują strony na serwerze (Opera Mini).
- Skąd biorą się te granice: wynikają z funkcji sieciowych, z których korzystają strony (`:has()` wymaga Safari 15.4 / Chrome 105 / Firefox 121, zapytania kontenerowe Safari 16.0 / Chrome 105 / Firefox 110, `color-mix()` Safari 16.2 / Chrome 111 / Firefox 113, element `<dialog>` Safari 15.4), tak jak podają tabele wsparcia przeglądarek. Automatyczne testy projektu działają w aktualnym Chromium; starszych wersji nie sprawdzano. Jeśli strona wygląda na zepsutą, pierwszą rzeczą jest aktualizacja przeglądarki lub iOS.

## Instalacja z repozytorium
[![Dodaj repozytorium do mojego Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FMatze89x%2Fha-car-assistant)

Albo ręcznie: Sklep z aplikacjami → ⋮ → Repozytoria → `https://github.com/Matze89x/ha-car-assistant`. Aktualizacje przychodzą wtedy automatycznie za każdym razem, gdy numer wersji rośnie.

## Alternatywa: aplikacja lokalna (testy lub brak GitHuba)
1. Skopiuj folder `carassistant` z tego repozytorium do udziału `local_apps` Home Assistant (udział Samba `local_apps` albo ścieżka SSH `/local_apps/carassistant`).
2. Ustawienia → Aplikacje → *Sklep z aplikacjami* (w prawym dolnym rogu) → ⋮ → *Sprawdź dostępność aktualizacji*. Jeśli nic się nie pojawi, odśwież przeglądarkę z pominięciem pamięci podręcznej.
3. „Car Assistant” pojawia się w sekcji *Aplikacje lokalne* na górze → Zainstaluj → Uruchom. Obraz jest budowany na twoim Home Assistant (internet potrzebny jeden raz).
4. Włącz *Pokaż na pasku bocznym*.

Jeśli się nie pojawia, `config.yaml` może być nieprawidłowy – sprawdź Ustawienia → System → Dzienniki → *Supervisor*.

**Aktualizacja:** skopiuj nowy folder `carassistant` na stary (numer wersji w `config.yaml` jest wyższy). Przeładuj sklep; Home Assistant pokaże przycisk *Aktualizuj*. Twoje dane zostają.

## Sposoby otwierania
- **Panel na pasku bocznym** (Ingress): zawsze dostępny, bez portu, bez logowania.
- **Własny port** (opcjonalnie): Aplikacja → Konfiguracja → *Sieć*: port hosta dla `8099` jest domyślnie pusty – wpisz dowolny wolny port; załóż konto w *Ustawienia → Użytkownik*, żeby go odblokować (strona logowania, opcjonalnie klucz dostępu). Jeśli port jest już zajęty, aplikacja się nie uruchomi, a dziennik aplikacji to powie – wybierz inny.
- **Z zewnątrz:** reverse proxy z HTTPS do tego portu (patrz [DOCS.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.md)) albo po prostu zwykły zdalny dostęp do Home Assistant – panel na pasku bocznym działa tam też. Krok po kroku, ze wszystkimi sposobami: [Aplikacja na telefonie i dostęp z zewnątrz](web-app.pl.md).

## Co dalej?
1. Otwórz aplikację (*Car Assistant* na pasku bocznym). Krótkie wprowadzenie w pięciu krokach oprowadzi cię i zapyta o pierwsze auto – wystarczy nazwa.
2. Wpisz stan licznika i pierwsze tankowanie: [Szybki wpis w podręczniku użytkownika](guide.pl.md#szybki-wpis-przebieg-i-tankowania). Działa bez żadnego połączenia.
3. Pozwól wartościom przychodzić samym: [Podłączanie auta](connect.pl.md) – cztery drogi, od „bez niczego” do własnego skryptu.
4. Otwórz ją na telefonie i z zewnątrz: [Aplikacja na telefonie i dostęp z zewnątrz](web-app.pl.md).

## Wsparcie
Bezpłatna i tworzona w wolnym czasie – [Ko-fi](https://ko-fi.com/matze89x).

## Wersjonowanie
`0.FUNKCJE.POPRAWKI` – `0.2.1` = drugie wydanie z funkcjami, pierwsza poprawka. `0` zmieni się w `1` wraz z pierwszym oficjalnym wydaniem.
