# Architektura: jak wszystko do siebie pasuje

[🇬🇧 English](architecture.md) · [🇩🇪 Deutsch](architecture.de.md) · 🇵🇱 Polski

Trzy obrazki, od dużego do małego. Są rysowane wprost z tekstu (Mermaid).

## 1. Cały system

Car Assistant to **jedna** aplikacja wewnątrz Home Assistant. Wszystko, co rozmawia ze światem zewnętrznym (auto, chmura, usługa internetowa), to **wtyczka** i rozmawia z aplikacją tylko przez API wtyczek.

```mermaid
flowchart TD
  you["Ty: przeglądarka lub telefon"]
  ha["Home Assistant: panel na pasku bocznym (Ingress)"]
  direct["Dostęp bezpośredni: port + użytkownik, HTTPS przez proxy"]
  app["Car Assistant (FastAPI + SQLite)"]
  pages["Strony i listy dla każdego auta"]
  api["API wtyczek /api/v1 (token na auto)"]
  worker["Tło: przypomnienia, powiadomienia, porządki"]
  mqtt["Broker MQTT -> czujniki i lokalizacja w Home Assistant"]
  notify["Usługa notify Home Assistant i web push"]
  plugin["Wtyczka: łączy coś na zewnątrz"]
  outside["Auto, chmura, usługa internetowa, urządzenie"]
  you --> ha --> app
  you --> direct --> app
  app --> pages
  app --> api
  app --> worker
  worker --> notify
  app --> mqtt
  plugin -->|token| api
  plugin --> outside
```

## 2. Wtyczka: od zewnątrz do strony

Wtyczka zna tylko API wtyczek. Czyta na zewnątrz, wysyła wartości do aplikacji, a aplikacja pokazuje tylko to, co wtyczka dostarczyła – nic nie jest wymyślane.

```mermaid
flowchart LR
  car["Auto / chmura / usługa internetowa"]
  plugin["Wtyczka (własny kod, własne miejsce)"]
  api["POST /api/v1/vehicles/ID/data"]
  db[("Baza danych: bieżące wartości, historia, dziennik")]
  home["Pulpit: kafelki, lokalizacja, otwarte punkty"]
  more["Bezpieczeństwo, przejazdy, dane pojazdu"]
  rem["Przypomnienia i powiadomienia"]
  mqtt["Czujniki MQTT w Home Assistant"]
  car --> plugin
  plugin -->|"token Bearer, tylko to auto"| api
  api --> db
  db --> home
  db --> more
  db --> rem
  db --> mqtt
```

Interfejs opisuje [API wtyczek](api.pl.md); jak zbudować wtyczkę, jest w [przewodniku po wtyczkach](plugin-guide.pl.md) i w [Wtyczkach](plugins.pl.md).

## 3. Źródła, pakiety i usługi (wtyczki i integracje)

Wtyczki i integracje to **pakiety**: czytelny folder z `plugin.json`. Pochodzą ze *źródeł*, które dodajesz sam. Tylko pakiet z **usługą** uruchamia kod, i to dopiero po twoim zatwierdzeniu.

```mermaid
flowchart TD
  src["Źródło: repozytorium GitHub lub adres https z index.json"]
  pkg["Pakiet: plugin.json, pliki, package.zip (sprawdzony sha256)"]
  user["Ty: dodajesz, instalujesz, zatwierdzasz"]
  plug["Wtyczka: token, API wtyczek, tylko to auto"]
  integ["Integracja: strony, przypomnienia, kafelki, bez tokenu"]
  svc["Usługa (opcjonalna, obcy kod): własny proces, własny użytkownik, limity"]
  proxy["Proxy aplikacji: tylko zalogowani, trasy z pakietu"]
  page["Własna strona usługi w Więcej"]
  src --> pkg
  user --> pkg
  pkg --> plug
  pkg --> integ
  pkg -.->|"dopiero po zatwierdzeniu"| svc
  svc --> proxy --> page
  plug --> svc
  integ --> svc
```

Usługa nie dostaje ani tokenu Home Assistant, ani bazy danych; integracja nie dostaje tokenu i nigdy nie wywołuje API wtyczek. Zasady są w [Źródłach](sources.pl.md), [Integracjach](integrations.pl.md) i [Wtyczkach](plugins.pl.md#wtyczki-z-usługą).

## Zbuduj własne

1. Przeczytaj [przewodnik po wtyczkach](plugin-guide.pl.md) i [API wtyczek](api.pl.md).
2. Zobacz przykłady w [docs/examples](examples/README.pl.md): usługę ze stroną, skrypt, który wysyła wartości, i skrypt, który zapisuje plik pojazdu.
3. Umieść swój pakiet w repozytorium z `index.json` ([Źródła](sources.pl.md)), dodaj je jako źródło i zainstaluj.
