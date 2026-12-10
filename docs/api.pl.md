# API wtyczek

[🇬🇧 English](api.md) · [🇩🇪 Deutsch](api.de.md) · 🇵🇱 Polski

Jak wtyczka albo integracja wysyła dane pojazdu do Car Assistant. Car Assistant nigdy sam nie rozmawia z samochodem: **robi to wtyczka** (w samochodzie, na Raspberry Pi, w moście w chmurze, …) i dostarcza wartości jednym żądaniem HTTP. Nic nie jest pobierane z internetu i nic nie jest wymyślane – strona pokazuje tylko to, co dostarczyła wtyczka. Chcesz, żeby nadawcę napisał asystent AI? [Napisz wtyczkę z asystentem AI](plugin-ai.pl.md) zawiera polecenie do skopiowania – z regułami dla jazd i zapłonu.

## Jeden token = jeden samochód
Wszystko jest dla każdego pojazdu osobne, bo każdy samochód może być połączony inaczej. Skonfiguruj wtyczkę w *Samochód → Więcej → Integracje* (patrz [plugins.md](plugins.pl.md)); **wtyczka** dostaje wtedy własny token (pokazywany raz, można go wymienić, unieważnia się go przez usunięcie wtyczki). Token działa **tylko dla swojego samochodu** – każdy inny identyfikator pojazdu odpowiada `403`.

API jest osiągalne pod adresem twojego bezpośredniego dostępu (port, który wybrałeś, albo twój reverse proxy, patrz [DOCS.md](https://github.com/Matze89x/ha-car-assistant/blob/main/carassistant/DOCS.md)). Token to jedyne poświadczenie: `Authorization: Bearer ca_…`. Z zewnątrz używaj HTTPS.

## Wysyłanie danych
```
POST /api/v1/vehicles/<id>/data
Authorization: Bearer ca_...
Content-Type: application/json

{"odometer_km": 52340, "ignition": false, "doors": {"front_left": false, "trunk": true}, "locked": true}
```
Wszystkie pola są opcjonalne – wyślij to, co wiesz. Nieznane pola są odrzucane (`422`). Treść: najwyżej 20 kB.

| Pole | Typ | Reguła | Pokazywane |
|---|---|---|---|
| `odometer_km` | liczba | 1 … 2 000 000; zapisywana tylko, jeśli wyższa niż znany odczyt | wszędzie (plakietka „z samochodu”) |
| `vin` | tekst | litery i cyfry, 5 … 20 (spacje i myślniki są usuwane, wielkie litery). **Tylko porównywany, nigdy zapisywany z wtyczki:** VIN wpisuje osoba w danych pojazdu. Jeśli się zgadza, strona pojazdu pokazuje *Potwierdzone przez samochód*; jeśli się różni, całe żądanie jest odrzucane (`409 vin_mismatch`, nic nie zapisano); jeśli jeszcze żaden nie jest wpisany, odpowiedź mówi `not checked` | strona pojazdu |
| `fuel_level_pct` | liczba | 0 … 100: poziom zbiornika paliwa (w samochodzie z dwoma rodzajami energii zawsze paliwo, nigdy bateria) | Pulpit |
| `range_km` | liczba | 0 … 3000 | Pulpit |
| `electric_range_km` | liczba | 0 … 3000: zasięg wyłącznie na baterii (hybryda plug-in, przedłużacz zasięgu); `range_km` zostaje zasięgiem, który zgłasza samochód | Pulpit: pod baterią |
| `fuel_amount` | liczba | 0 … 1000: litry w zbiorniku (kWh w baterii samochodu elektrycznego), gdy samochód sam zgłasza ilość. Z pojemnością zbiornika (dane pojazdu) aplikacja pokazuje też procent; z procentem i pojemnością wylicza ilość. W samochodzie z dwoma rodzajami energii to ilość w zbiorniku PALIWA (litry), nigdy kWh baterii: te są wyliczane z `battery_pct` i pojemności baterii | Pulpit |
| `position` | `{"lat": .., "lon": .., "street": "..", "place": ".."}` | prawidłowe współrzędne; `street` (z numerem domu) i `place` (miejscowość) to opcjonalny tekst, do 120 znaków: gdy samochód sam je zna, zastępują wyszukiwanie adresu dla tego miejsca (nic nie jest pytane na serwerze) i nazywają miejsce przejazdów | Pulpit: karta lokalizacji |
| `ignition` | wartość logiczna | `true` = włączony | Pulpit, plakietka „zaparkowany od” |
| `doors` | obiekt `nazwa → boolean/null` | `true` = otwarte, `false` = zamknięte, `null` = usuń nazwę | Pulpit, strona Bezpieczeństwo |
| `windows` | obiekt `nazwa → boolean/null` | tak samo jak `doors` | Pulpit, strona Bezpieczeństwo |
| `locked` | wartość logiczna | `true` = zamknięty | strona Bezpieczeństwo |
| `warnings` | obiekt `kod → tekst / obiekt / null` | komunikat z samochodu; `null` usuwa kod; kod to małe litery, cyfry i `_` (do 32), tekst do 120 znaków, najwyżej 16 kodów. Kod z cyfrą (`p0420`, `u0100`) jest pokazywany pod tekstem tak, jak pisze go narzędzie diagnostyczne (`P0420`), zwykły klucz słowny (`washer_fluid`) nie. **Historię prowadzi sama aplikacja:** od kiedy komunikat jest, ile razy wracał i przy jakim przebiegu; komunikat, który znika, zostaje jako *zapisany* (najnowsze 30 na samochód). Jest pokazywany jako *Stały* (jest teraz i nigdy nie znikał), *Sporadyczny* (przychodzi i odchodzi), *Oczekujący* albo *Zapisany* (znowu zniknął). Wtyczka, która wie więcej, wysyła **obiekt** zamiast tekstu – `{"text": "...", "status": "permanent", "count": 4, "first": "2026-11-20T08:15:00Z", "odometer_km": 41200, "priority": 2}`: wymagany jest tylko `text`; `status` to `permanent` (także `static`, `confirmed`, `active`), `sporadic` (`intermittent`), `pending` albo `stored` (`history`, `inactive`); `count` 1 … 99999; `first` to czas pierwszego wystąpienia; `priority` 1 … 3. To, co mówi wtyczka, wygrywa z tym, co policzyła aplikacja. Migawka (`GET …/data`) nadal daje `kod → tekst` | Pulpit: widżet „Komunikaty pojazdu”, strona Bezpieczeństwo |
| `speed_kmh` | liczba | 0 … 450 | Pulpit: dane samochodu |
| `outside_temp_c` | liczba | -60 … 70 | Pulpit: dane samochodu |
| `battery_12v_v` | liczba | 0 … 30 (wolty) | Pulpit: dane samochodu |
| `battery_pct` | liczba | 0 … 100 (bateria wysokiego napięcia samochodu elektrycznego, hybrydy plug-in albo przedłużacza zasięgu) | Pulpit: dane samochodu, bateria pod zbiornikiem |
| `charging` | wartość logiczna | `true` = ładuje | Pulpit: dane samochodu |
| `charge_power_kw` | liczba | 0 … 1000 | Pulpit: dane samochodu (podczas ładowania) |
| `tyre_pressure_bar` | obiekt `fl/fr/rl/rr → liczba/null` | 0 … 8 bar; `null` usuwa koło | Pulpit: dane samochodu |
| `coolant_temp_c`, `oil_temp_c` | liczba | -40 … 200 (°C) | Pulpit: dane samochodu |
| `cabin_temp_c` / `target_temp_c` | liczba | -40 … 80 / 5 … 40 (°C) | Pulpit: dane samochodu |
| `climate_on` | wartość logiczna | `true` = klimatyzacja działa | Pulpit: dane samochodu |
| `heading_deg` | liczba | 0 … 360 | (zapisywane, dla wtyczek i przejazdów) |
| `consumption_l_100km` | liczba | 0 … 100 (l albo kWh na 100 km, z samochodu) | Pulpit: dane samochodu |
| `consumption_kwh_100km` | liczba | 0 … 100 (kWh na 100 km, z samochodu): elektryczna część samochodu z dwoma rodzajami energii; jego paliwo to `consumption_l_100km` | Pulpit: dane samochodu |
| `service_due_days` / `service_due_km` | liczba | dni / km do własnego przeglądu serwisowego samochodu; wartość ujemna = zaległy | Pulpit: dane samochodu |
| `oil_change_due_days` / `oil_change_due_km` | liczba | dni / km do wymiany oleju; wartość ujemna = zaległa | Pulpit: dane samochodu, komunikaty pojazdu |
| `plugged` | wartość logiczna | `true` = kabel ładowania podłączony | Pulpit: dane samochodu |
| `charge_limit_pct` / `charge_minutes_left` | liczba | 0 … 100 / 0 … 5000 | Pulpit: dane samochodu |
| `charge_state` | tekst | jeden z `unplugged`, `plugged`, `waiting`, `charging`, `finished`, `fault`: to, co robi wallbox, w jednym słownictwie | Ładowanie: karta wallboxa |
| `charge_session_kwh` / `charge_session_minutes` | liczba | 0 … 5000 kWh / 0 … 100000 min: energia i czas trwającego albo ostatniego ładowania, tak jak liczy je wallbox | Ładowanie: karta wallboxa, dokładne kWh zaksięgowanego ładowania |
| `charge_voltage_v` / `charge_current_a` / `charge_phases` | liczba | 0 … 1000 V / 0 … 1000 A (płynący prąd) / 0 … 3 używane fazy | Ładowanie: karta wallboxa |
| `charge_current_limit_a` | liczba | 0 … 1000 A: limit ustawiony na wallboxie | Ładowanie: karta wallboxa |
| `charge_total_kwh` | liczba | 0 … 1 000 000 000 kWh: licznik wallboxa przez całe jego życie (tylko rośnie) | Ładowanie: karta wallboxa |
| `charge_temp_c` | liczba | -60 … 200 (°C): temperatura wallboxa | Ładowanie: karta wallboxa |
| `charge_mode` / `charge_fault` | tekst | do 40 / 120 znaków: tryb, w którym jest wallbox, jego własnym słowem / co jest nie tak, jego własnymi słowami (pusty tekst = nic nie jest nie tak) | Ładowanie: karta wallboxa |
| `parking_brake` | wartość logiczna | `true` = zaciągnięty | Pulpit: dane samochodu (gdy zaciągnięty) |
| `lights` | obiekt `nazwa → boolean/null` | `true` = włączone; nazwy `low_beam`, `high_beam`, `hazard`, `parking` (inne tak, jak napisano) | Pulpit: dane samochodu |
| `adblue_level_pct` / `adblue_range_km` | liczba | 0 … 100 / 0 … 50000 (płyn do spalin w dieslu) | Pulpit: dane samochodu |
| `oil_level_pct` / `oil_warning` | liczba / wartość logiczna | 0 … 100 / `true` = samochód prosi o sprawdzenie oleju | Pulpit: dane samochodu |
| `speed_limit_kmh` | liczba | 0 … 250, limit, który samochód aktualnie odczytuje | Pulpit: dane samochodu |

### Samochody z dwoma rodzajami energii (hybryda plug-in, przedłużacz zasięgu, benzyna i gaz)
Samochód, którego dane pojazdu nazywają drugi rodzaj energii, ma dwa poziomy, a każde pole oznacza JEDEN z nich: `fuel_level_pct` i `fuel_amount` to **zbiornik paliwa** (litry, kg), `battery_pct` to **bateria** (jej kWh są wyliczane z pojemności baterii). Pierwszy rodzaj energii samochodu to duża liczba na Pulpicie (z `range_km`), drugi to pasek pod nią, z `electric_range_km` dla baterii. Samochód z JEDNYM rodzajem energii czyta je jak dawniej (samochód elektryczny może dostarczać swoją baterię jako `fuel_level_pct` albo jako `battery_pct`). Ładowania i tankowania są rozróżniane: sesja ładowania zauważona z `charging` / `battery_pct` to wpis energii elektrycznej, tankowanie zauważone z `fuel_level_pct` to wpis zbiornika; w `POST …/refuel` opcjonalne `"energy": "electric"` (albo `"fuel"`) mówi, które to było – ilość jest wtedy w kWh – a bez niego jest to pierwszy rodzaj energii. `consumption_l_100km` to zużycie paliwa, `consumption_kwh_100km` elektryczne. Najpierw sprawdź `two-energies` w `features`.

### Drzwi i okna
- **Nazwy:** małe litery, cyfry i `_`, do 32 znaków, zaczynające się od litery; najwyżej 16 na obiekt. Zalecane nazwy dostają przetłumaczoną etykietę: drzwi `front_left`, `front_right`, `rear_left`, `rear_right`, `trunk`, `hood`; okna `front_left`, `front_right`, `rear_left`, `rear_right`, `sunroof`. Każda inna nazwa jest pokazywana tak, jak napisano.
- **Lewy/prawy** oznacza z perspektywy siedzenia kierowcy patrzącego do przodu, niezależnie od strony kierownicy.
- **Zmieniają się tylko nazwy, które wyślesz.** Wyślij jedne drzwi, gdy się zmieniają, albo cały zestaw – oba działają. `null` usuwa nazwę.
- Każda wartość zachowuje **czas, w którym samochód ją zgłosił**; strony pokazują „ostatni sygnał 5 min temu”. Wyślij `measured_at` (czas ISO, taki jak `2026-11-20T08:15:00Z`, albo sekundy od 1970) z żądaniem, gdy wiesz, kiedy samochód naprawdę zgłosił – wtedy ten czas jest zachowany, nigdy czas z przyszłości, a wartość nigdy nie dostaje starszego czasu niż miała. Bez niego liczy się przyjście, **ale wartość, która jest dokładnie tą już zapisaną, nie jest nowością**: ponowne wysłanie zapamiętanych wartości (na przykład po restarcie Car Assistant albo wtyczki) nie sprawia, że samochód wygląda, jakby właśnie się zgłosił. Wartości z powiązanych encji Home Assistant noszą czas, który podaje Home Assistant (`last_reported` / `last_updated`). Wartości nie wygasają: jeśli samochód nic nie zgłasza, gdy stoi, nic nie wysyłaj – ostatni stan zostaje ze swoim wiekiem.

## Większe dostawy
- **gzip:** każdy `POST` może wysłać `Content-Encoding: gzip`. Limity liczą rozmiar **po rozpakowaniu** (mały plik nie może się rozdąć); uszkodzony plik odpowiada `400 invalid_gzip`.
- **Ślad (jazdy)** – `POST /api/v1/vehicles/<id>/track`, do 500 punktów na żądanie, zachowywane najnowsze 50 000 na samochód:
  ```
  {"points": [{"ts": "2026-11-15T08:00:00Z", "lat": 52.5, "lon": 13.4, "speed_kmh": 30}]}
  ```
  `ts` jest opcjonalne (domyślnie: teraz); zegar samochodu może nie być ustawiony, więc wyślij czas, który znasz. Najnowszy punkt staje się też bieżącą pozycją i prędkością samochodu. Odczyt: `GET …/track?since=<czas ISO>&limit=200`. **Przejazdy:** seria punktów bez przerwy dłuższej niż dziesięć minut staje się przejazdem w dzienniku (data, godziny, miejsce startu/końca, dystans, trasa), gdy przez dziesięć minut nie przyszło nic nowego; dwa punkty wystarczą na odcinek (krótka droga z powrotem ze sklepu), seria poniżej 0,3 km albo z jednym punktem jest pomijana – nigdy przed upływem dziesięciu minut. Co wtyczka powinna wysyłać, żeby jazda była oceniona prawidłowo: [Jak jazda staje się przejazdem](#jak-jazda-staje-się-przejazdem).
- **Surowe sygnały** – `POST /api/v1/vehicles/<id>/signals` z `{"signals": {"kombi.odo_km": 52340, "pc.override": true, "old.name": null}}`. Dla wartości, które nie mają pola powyżej (flagi, diagnostyka, wszystko specyficzne dla twojego samochodu). Nazwy: małe litery, cyfry, `_` i `.`, do 64 znaków; wartości są przechowywane jako tekst (do 2000 znaków); `null` usuwa jedną; najwyżej 300 na samochód. Aplikacja **tylko je przechowuje i pokazuje** (strona *Debug i dziennik*) i ich nie interpretuje. Odczyt: `GET …/signals`.
- **Zdarzenia** – `POST /api/v1/vehicles/<id>/events` z `{"events": [{"type": "speed_sign", "ts": "2026-11-15T08:00:00Z", "text": "50", "value": 50, "lat": 52.5, "lon": 13.4}]}`: cokolwiek z czasem i być może miejscem (odczytane znaki drogowe, przekroczone granice miejscowości, ostrzeżenia). `type` to małe litery, cyfry, `_` i `.` (do 40); `text` do 200 znaków, `value` liczba, `lat`/`lon` razem; do 200 na żądanie, zachowywane najnowsze 2000 na samochód. Odczyt: `GET …/events?type=speed_sign&since=<czas ISO>&limit=200`.
- **Skan diagnostyczny** – `POST /api/v1/vehicles/<id>/scan`: raport z JEDNEGO skanu sterowników (OBD2 albo cokolwiek oferuje samochód); odczyt: `GET …/scans?since=<czas ISO>&limit=20`. Aplikacja nigdy nie rozmawia z samochodem – robi to wtyczka i dostarcza to, co odczytała:
  ```
  {"ts": "2026-12-06T09:30:00Z", "odometer_km": 52340, "vin": "…",
   "units": [{"id": "01", "name": "Engine", "codes": [
       {"code": "P0420", "text": "Catalyst efficiency below threshold", "status": "permanent", "count": 3, "freeze": {"rpm": 2100, "coolant_temp_c": 88}},
       "P0171"]},
     {"id": "03", "name": "Brakes", "codes": []}],
   "values": {"battery_12v_v": 12.4, "rpm": 780}}
  ```
  `units` jest wymagane (1 … 64 sterowniki): sterownik z pustym `codes` **odpowiedział i jest czysty** – sterownik, który nie odpowiedział, po prostu nie ma go na liście. Kod to tekst albo obiekt z `code` (litery, cyfry, `- . _`, do 16, pokazywany wielkimi literami) oraz opcjonalnymi `text` (120), `status` (`permanent` – także `confirmed`, `active` –, `sporadic`, `pending`, `stored` – także `history`, `inactive`: sterownik trzyma kod tylko w swojej pamięci, usterki teraz nie ma; słowa z `warnings`), `count` (1 … 99999) i `freeze` (do 12 `nazwa → liczba` z ramki zamrożonej). `values` (do 24 `nazwa → liczba`) to wartości na żywo z chwili skanu. Nazwy z jednostką na końcu – `rpm`, `speed_kmh`, `coolant_temp_c`, `intake_temp_c`, `oil_temp_c`, `ambient_temp_c`, `load_pct`, `throttle_pct`, `fuel_trim_pct`, `fuel_level_pct`, `map_kpa`, `baro_kpa`, `voltage_v`, `battery_12v_v`, `odometer_km` – dostają słowo w języku strony i jednostki osoby; każda inna nazwa jest pokazywana tak, jak napisano. `ts` jest opcjonalne (domyślnie: teraz, nigdy z przyszłości), `odometer_km` i `vin` działają jak w `…/data` (VIN jest tylko porównywany). **To samo `ts` to ten sam skan:** odpowiada `{"result": "duplicate"}` i jest zachowywany raz. Zachowywanych jest najnowszych 60 skanów na samochód. **Zakładka *Diagnostyka* strony Bezpieczeństwo to diagnostyka, którą osoba rozpoczyna:** przycisk twojej wtyczki z poleceniem `scan` ją uruchamia, zakładka czeka na skan zapisany PO tym zapytaniu (dziesięć minut, potem mówi, że samochód nie odpowiedział) i dopiero wtedy go pokazuje – każdą usterkę oznaczoną *nowa* albo *nadal jest* względem poprzedniego skanu, w oknie jej sterownika; wcześniejsze skany są wymienione jako historia. Liczą się tylko usterki, które są teraz (kafelek, kropka zakładki, wiadomość o nowym kodzie): kod ze statusem `stored` i taki, który miał poprzedni skan, a ten nie ma, stoi w **archiwum** swojego sterownika. Sterownik może nieść `info` (do 10 `nazwa → tekst`, po 60 znaków) z tym, co z niego odczytano – `model`, `part_number`, `software`, `hardware`, `odx`, `serial`, `coding`, `manufacturer`, `protocol` dostają słowo strony, każda inna nazwa jest pokazana tak, jak napisano. `name` ze standardowej listy (`Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive`; dowolna pisownia) jest pokazywane w języku strony z pasującym symbolem. Szukaj `scan-report` w `features`. Przycisk wtyczki może nieść polecenie `scan` (patrz [wtyczki](plugins.pl.md), *Polecenia do samochodu*): aplikacja je odrzuca, gdy samochód mówi, że jego zapłon jest wyłączony.

  **Aplikacja sama objaśnia kody** (możliwość `fault-catalog`): tytuły, opisy, możliwe przyczyny i objawy ogólnych kodów (`P0…`, `P2…`, `P3…`, `U0…`, `U3…`, `B0…`, `C0…`; angielski i niemiecki, inne języki pokazują tekst angielski) pochodzą z katalogu dostarczanego z aplikacją ([OBDex](https://github.com/foerbsnavi/obdex), CC0-1.0, patrz `NOTICE.md`) – w czasie działania nic nie jest pobierane. Katalog jest przeszukiwany po pierwszych pięciu znakach `code`, więc `P0420-11` znajduje `P0420`; kod producenta (`P1…`, `B1…`, pięciocyfrowe i podobne) jest pokazywany tylko z kodem i rodziną (oraz słowami *Brak opisu tego kodu*, gdy nie wysłano `text`), nic nie jest zgadywane. **Nie musisz wysyłać `text`:** jeśli go wyślesz, zostaje jako dodatkowy szczegół (*Szczegół*) obok tytułu z katalogu – chyba że już ten tytuł podaje; tam, gdzie katalog nie ma wpisu, twój `text` jest tytułem. Także wpis `warnings`, którego tekstem jest sam kod, dostaje tytuł z katalogu. **NOWY kod** – którego nie było w poprzednim skanie – jest zgłaszany raz (komunikat *Komunikaty z samochodu* w powiadomieniach osoby; ponownie dopiero gdy zniknął i wrócił); pierwszy skan samochodu jest punktem odniesienia i nie jest zgłaszany, skan starszy niż dwa dni nie jest nowiną.

  **Czyszczenie pamięci błędów** (możliwość `clear-faults`): przycisk z `"command": "clear_faults"` (patrz [wtyczki](plugins.pl.md), *Polecenia do samochodu*) pojawia się na zakładce *Diagnostyka* w oknie każdego sterownika, który ma kody w wyniku rozpoczętej diagnostyki. Aplikacja najpierw pyta – w oknie ostrzeżenia, którego przycisk *Tak* działa po trzech sekundach –, wysyła tylko gdy samochód nie mówi, że zapłon jest wyłączony, najwyżej 6 poleceń na minutę, i zapisuje linię w dzienniku wtyczki; twoja ścieżka dostaje `{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "pl", "unit": "7E0", "expect": 2}` – `unit` tak, jak nazwał go twój skan, `expect` to liczba kodów, które osoba widziała. Bezpieczeństwo zostaje przy wtyczce: odpowiedz `{"ok": false, "message": "…"}`, gdy `expect` nie zgadza się z tym, co sterownik zgłasza teraz, i potem dostarcz następny skan – zakładka na niego czeka.
  **Jak daleko jest diagnostyka** (możliwość `scan-state`): diagnostyka, którą osoba rozpoczyna, trwa minuty - najpierw samochód musi się odezwać, potem sterowniki są odczytywane jeden po drugim. Wtyczka może powiedzieć, jak to idzie: `POST /api/v1/vehicles/<id>/scan-state` (ten sam token co dla skanu), przy każdej zmianie i najwyżej co pięć sekund:
  ```
  {"state": "waiting", "expected_in_s": 72, "interval_s": 120}
  {"state": "reading", "phase": "dtc", "n": "3/11",
   "units": [{"id": "7E0", "name": "Engine", "state": "read", "codes": 2}, {"id": "7E1", "name": "Transmission", "state": "reading"}]}
  ```
  **Każdy klucz jest opcjonalny** (nieznane klucze i błędne typy są pomijane; odpowiedź to `{"ok": true}`, treść, która nie jest obiektem, dostaje `422`). Zachowywane jest tylko najnowsze słowo i liczy się ono tylko dla diagnostyki rozpoczętej PRZED jego nadejściem - słowo sprzed niej albo wysłane podczas czyszczenia pamięci błędów jest pomijane. `state`: `waiting` (żądanie jest, samochód jeszcze się nie odezwał: karta pokazuje zegar, *Czekam na samochód*), `reading` (samochód przyjął zadanie - tak aplikacja traktuje też brakujący lub nieznany stan: *Diagnostyka trwa*, ze sterownikami w miarę ich pojawiania się), `done` (wszystko odczytane, raport nadejdzie) oraz zakończenia bez wyniku - `no_contact`, `refused`, `aborted`, `cancelled`: karta od razu przestaje czekać, mówi dlaczego i znów oferuje przycisk. `expected_in_s` (0 … 3600): sekundy, po których samochód ma się odezwać, od chwili wysłania - przeglądarka odlicza od tej wartości (`"overdue": true`: kontakt nie nastąpił, zegar pokazuje kropki). `phase` (`ids` - szukanie sterowników, `dtc` - odczyt kodów usterek, `ident` - odczyt danych urządzeń) i `n` (`"3/11"` albo liczba) mówią, co się właśnie dzieje. `units` (do 64): `id` jak w skanie, `name` (angielska nazwa standardowa jest pokazywana w języku strony, z jej symbolem), `state` (`pending`, `reading`, `read`, `failed`) i `codes` (ile dotąd znaleziono). `since` i `interval_s` są przyjmowane i nie pokazywane. Wynikiem nadal jest skan: **raport z `POST …/scan` zawsze kończy oczekiwanie.** Wysyłaj to słowo tylko wtedy, gdy `scan-state` jest w `features`; *Rozpocznij diagnostykę* i *Powtórz diagnostykę* to dla wtyczki to samo żądanie.
- **Wartości komputera pokładowego** – `POST /api/v1/vehicles/<id>/trip-summary` z `{"ts": "2026-11-15T08:30:00Z", "distance_km": 12.5, "consumption_l_100km": 8.2, "avg_speed_kmh": 26, "minutes": 28}` (wszystkie opcjonalne, co najmniej jedno). Wartości własnego komputera pokładowego samochodu trafiają do przejazdu, który skończył się w ciągu 20 minut od `ts` (pokazywane na karcie przejazdu i na stronie przejazdu); gdy tego przejazdu jeszcze nie ma, czekają na niego do 3 dni. Wyślij je, gdy zapłon się wyłącza.
- **Tankowanie** – `POST /api/v1/vehicles/<id>/refuel` z `{"date": "2026-11-15", "odometer_km": 52340, "amount": 41.5, "price_total": 72.3, "full_tank": true}` (wszystkie opcjonalne; `amount` w litrach albo kWh; `energy`: `fuel` albo `electric` – dla samochodu z dwoma rodzajami energii, który to był). Użyj tego, gdy samochód zauważył, że zbiornik skoczył. Staje się wpisem dziennika paliwa oznaczonym `api:<nazwa wtyczki>`; jeśli dziennik ma już wpis z tego dnia i przebiegu (w granicach 5 km), nic nie jest dodawane. Nigdy nie wymyślaj ilości – pomiń ją, gdy jej nie znasz, osoba uzupełni wpis.
- **Wpisy strony integracji** – `POST /api/v1/vehicles/<id>/modules/<integration>/<page>` (integracja musi być zainstalowana i uruchomiona) z `{"rows": [{"values": {...}}, {"id": 5, "values": {...}}], "delete": [7]}`: wpis bez `id` jest dodawany, wpis z `id` jest zmieniany (pola oznaczone *once* zachowują pierwszą wartość), `delete` usuwa wpisy. Wartości są sprawdzane dokładnie tak jak w formularzu; jedna zła wartość odrzuca całe żądanie (`422`). Najwyżej 500 pozycji na żądanie. Tak wtyczka dostarcza na przykład sterowniki integracji *Kodowanie*.


## Jak jazda staje się przejazdem

Car Assistant sam robi przejazdy. Wtyczka dostarcza tylko **pozycje** (`POST …/track`) i, gdy wie, **zapłon** (`POST …/data` z `ignition`). Co aplikacja z nimi robi – i co wtyczka musi wysłać, żeby jazda została oceniona prawidłowo:

| | |
|---|---|
| **Punkt** | `lat`, `lon` i czas odczytu jako `ts` (czas ISO ze strefą, `2026-11-15T08:00:00Z`; czas bez strefy liczy się jako UTC); `speed_kmh`, gdy znana. Czas, w którym samochód **zmierzył** punkt, nie czas żądania. Wysyłaj każdy punkt **raz** (duplikaty nie są odsiewane). |
| **Jak często** | Gdy samochód jedzie, punkt co kilka sekund do raz na minutę w zupełności wystarczy. Przerwa dłuższa niż **dziesięć minut** kończy jazdę – tracker, który zgłasza się tylko co dziesięć minut albo rzadziej, nie robi przejazdów. |
| **Kolejność** | Punkty są układane w kolejności swoich czasów, więc mogą przychodzić partiami (do 500 na żądanie, najnowszy ostatni). Zebrałeś jazdę offline? Wyślij ją **za jednym razem**: jazda, którą żądanie zostawia starszą niż dziesięć minut, jest już przejazdem, a punkty, które przychodzą w następnym żądaniu, tworzą drugi. Przerzedź długą jazdę (punkt co 10 s w zupełności wystarczy), żeby się zmieściła. |
| **Koniec jazdy** | Dziesięć minut bez nowego punktu – albo **od razu**, gdy zapłon zostanie zgłoszony jako wyłączony po ostatnim punkcie (`ignition: false`, z `measured_at`, gdy wiesz, kiedy się wyłączył). |
| **Zapłon** | `true` = samochód jest włączony (pracuje albo gotowy do jazdy), `false` = wyłączony (kluczyk wyjęty, czuwanie). Wysyłaj go, **gdy się zmienia**, nie z każdą pozycją. Ustawia *zaparkowany od* na Pulpicie i zamyka jazdę od razu. Zgłaszaj więc **prawdziwy zapłon** (kluczyk), nigdy obrotów silnika, silnika start-stop (gaśnie na każdym czerwonym świetle) ani połączenia, które się urywa: każde `false` po punkcie kończy jazdę, a jedna jazda staje się kilkoma przejazdami. Zgłoś `false` dopiero, gdy samochód pozostał wyłączony przez minutę lub dwie – z `measured_at` = kiedy się wyłączył. |
| **Postój** | Raporty, które wciąż przychodzą z odległości do 250 m od jednego miejsca przez 15 minut lub dłużej (telefon zabrany do sklepu), to **postój**: droga tam i droga z powrotem to dwa przejazdy, czas pomiędzy nie należy do żadnego. |
| **Zaparkowany** | Nie wysyłaj pozycji zaparkowanego samochodu (albo wysyłaj z nimi `ignition: false`): drgania rzędu kilku metrów trzymałyby jazdę otwartą. |
| **Co jest pomijane** | Jazda krótsza niż 0,3 km albo z jednego punktu (dwa punkty wystarczą na krótki odcinek). |
| **Nie zgaduj** | Żadnej powtarzanej „ostatniej znanej” pozycji, żadnego odczytu bez sygnału GPS: nie wysyłaj nic zamiast czegoś błędnego. |

Przejazd pojawia się, gdy jego jazda się skończy. Nazwy miejsc pochodzą z wyszukiwania na mapie, gdy osoba na to pozwoliła; zużycie i średnia prędkość pochodzą z komputera pokładowego samochodu (`trip-summary`), nie z pozycji.

## Powiedz, kto wysyła (opcjonalnie)

Przejazd, który zapisała wtyczka, mówi, **kto go zapisał**: *Zapisane przez Example car 8.1 na podstawie pozycji samochodu*. Aplikacja zna wtyczkę po **tokenie**, a wersję po **zainstalowanym pakiecie** (to, co zmienia *Aktualizacja*) – wtyczka zainstalowana ze źródła nie ma nic do zrobienia.

Program, który jest aktualizowany **osobno od swojego pakietu** (program w samochodzie, skrypt na Raspberry Pi), może powiedzieć, którą wersję naprawdę uruchamia, w nagłówku żądania:

```
X-Plugin-Version: 8.1
```

- Litery, cyfry i `. _ + ~ -`, do 40 znaków. Wszystko inne jest **ignorowane** – zły nagłówek nigdy nie kosztuje dostawy, a starszy Car Assistant po prostu go nie czyta (szukaj `plugin-version` w `features` z `GET /api/v1`).
- Wersja, którą wysyła wtyczka, wygrywa z zainstalowaną. Token, który nie należy do żadnego pakietu (skrypt z tokenem zrobionym w *Połączeniach*), jest nazywany nazwą tokenu.
- Nazwa jest na każdym przejeździe, który wtyczka zapisuje **od tej chwili**: *wczoraj 8.0, dziś 8.1* można wyczytać z samych przejazdów. Przejazd zrobiony wcześniej zachowuje to, co mówił. Gdy wtyczka jest aktualizowana, gdy samochód jedzie, przejazd mówi oba (`Example car 8.0 → Example car 8.1`).
- Dziś nagłówek czyta tylko `…/track` (przejazdy to mówią); każde inne żądanie go ignoruje, więc program może wysyłać go ze **wszystkimi** żądaniami i nie musi pamiętać, gdzie.

## W stronę pojazdu: jeden przełącznik (pierwszy krok)
Wszystko powyżej płynie **od** wtyczki **do** Car Assistant. Jedyne, co płynie w drugą stronę, to mały zestaw przełączników, które ustawia pulpit, a wtyczka tylko **czyta**. Pierwszy to **debug**:
```
GET /api/v1/vehicles/<id>/control   →   {"ok": true, "control": {"debug": false, "interval_s": 120}}
```
Każde `POST …/data` odpowiada tym samym obiektem `control`, więc wtyczka, która zgłasza się regularnie, nie musi odpytywać osobno. Przełącznik ustawia osoba na pulpicie (*Samochód → Więcej → Wtyczki → Dzienniki wtyczki*). Ta sama strona ustawia `interval_s` (30, 60, 120, 180 albo 300; domyślnie 120): jak często osoba chciałaby, żeby wtyczka się zgłaszała. To prośba – wtyczka może zgłaszać się szybciej podczas jazdy i wolniej, gdy stoi.

Gdy **debug jest włączony**, wtyczka powinna wysyłać swoje linie dziennika:
```
POST /api/v1/vehicles/<id>/logs
{"lines": [{"level": "debug", "message": "CAN frame 0x3C0 decoded"}, "plain text lines work too"]}
```
`level` to `debug`, `info`, `warn` albo `error` (domyślnie `info`), `ts` jest opcjonalne (czas ISO), `message` do 500 znaków, do 50 linii na żądanie. **Gdy debug jest wyłączony, odpowiedź to `409 debug_off` i nic nie jest zachowywane** – wtyczka nie może wtedy wysyłać dzienników. Pulpit zachowuje najnowsze linie **dla każdej wtyczki** (domyślnie 1000; *Ustawienia → System → Dzienniki wtyczek* to ustawia, najstarsze odchodzą pierwsze), pokazuje je na stronie *Debug i dziennik* (filtr dla każdej wtyczki) i usuwa, gdy wtyczka zostanie usunięta.

## Odczyt
```
GET /api/v1/vehicles/<id>/data   →   {"ok": true, "data": {...}, "updated": {"doors": "2026-11-13T18:00:00+00:00", ...}}
```
Ten sam kształt co treść POST plus czas przyjścia każdej wartości – do testowania wtyczki.

## Inne punkty końcowe
- `GET /api/v1` – sprawdza token; zwraca `version`, `connector` i przyjmowane `fields`.
- `GET /api/v1/vehicles` – pojazd, którego może używać ten token.
- `GET /api/v1/vehicles/<id>/connection` – token dostępu do konta, którym osoba zalogowała się w kroku konfiguracji typu `oauth`, najpierw odnawiany przez aplikację, gdy wygasa w ciągu minuty (`?step=<id>`, `?renew=1`). Odpowiada `404 not_connected`, `409 login_required`, `502 provider_unreachable`. Patrz [plugins.md](plugins.pl.md#przepływ-konfiguracji-setupflow).

## Odpowiedzi i błędy
Sukces: `{"ok": true, "result": {"odometer_km": "stored", …}, "control": {"debug": false, "interval_s": 120}}`. Błędy mają postać `{"error": "<kod>", "message": "…"}`: `401` brak tokenu / nieprawidłowy, `403` token niedozwolony dla tego pojazdu, `404` nieznany pojazd, `400` treść nie jest JSON, `413` treść za duża, `422` nieprawidłowa wartość (komunikat nazywa pole), `409` dzienniki debug wysłane przy wyłączonym debugu.

## Dobra praktyka dla wtyczek
- Wysyłaj przy zmianie i nie częściej niż co kilka sekund. Nie powtarzaj w nieskończoność niezmienionych wartości.
- Wysyłaj tylko to, co samochód naprawdę zgłasza. Nigdy nie wysyłaj zgadniętych ani fałszywych wartości.
- Mapuj własne sygnały swojego samochodu na standardowe nazwy powyżej; szczegóły specyficzne dla samochodu zachowaj wewnątrz swojej wtyczki.
- Jedna wtyczka na samochód; użyj *Nowy token*, jeśli token został ujawniony.

## Przykład
[`docs/examples/push_data.py`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py) – tylko biblioteka standardowa Pythona. To samo działa z `curl`, Node, `rest_command` Home Assistant albo mikrokontrolerem.

## Stabilność i zgodność (obietnica dla każdego, kto pisze wtyczki)
Ludzie piszą własne wtyczki i integracje, więc **to, co działa dziś, nadal działa**. Reguły:

- **`/api/v1` jest zamrożone.** W obrębie `v1` istniejące pola, ich znaczenie i odpowiedzi istniejących punktów końcowych nie zmieniają się w sposób, który psuje wtyczkę. Dzieją się tylko **dodatki**: nowe opcjonalne pola żądań, nowe klucze w odpowiedziach, nowe punkty końcowe, nowe dozwolone wartości. Wtyczka musi **ignorować klucze, których nie zna** w odpowiedziach.
- **Jeden interfejs, jedna wtyczka.** Wtyczka może *zająć* pola dla siebie w samochodzie (robi tak wtyczka Home Assistant dla tego, co osoba powiąże; każda wtyczka może przez `claims` w swoim `plugin.json`). Dopóki ta wtyczka jest włączona, każde inne źródło tego samochodu jest dla tych pól ignorowane: odpowiedź `POST …/data` mówi `"range_km": "ignored (taken by <plugin>)"` dla każdego z nich, a reszta dostawy jest zapisywana jak zwykle. Nic nie jest zajmowane samo: pole, którego nikt nie zajął, jest otwarte dla każdej wtyczki.
- **Dwa źródła, jedno pole.** Kto wysyła pole z `measured_at`, jest oceniany po tym czasie: pomiar **starszy** niż zapisany nigdy go nie zastępuje (wolna wtyczka nie może cofnąć samochodu do starszego stanu), ten sam moment trafia do tego, który przyszedł ostatni. Bez `measured_at` liczy się przyjście.
- **Funkcje.** `GET /api/v1` zwraca też `features`, nazwy nowszych możliwości: `measured_at`, `plugin-settings`, `oil-change` (`oil_change_due_*`), `trip-summary`, `position-names` (`position.street` / `position.place`), `refuel-notify` (tankowanie bez ilości jest ogłaszane), `connection` (token dostępu do logowania kontem), `warning-details` (komunikat z `warnings` jako obiekt ze statusem, liczbą, pierwszym czasem i odczytem przebiegu). `two-energies` (pola `electric_range_km` i `consumption_kwh_100km` oraz `energy` w `refuel`: patrz *Samochody z dwoma rodzajami energii*), `plugin-version` (nagłówek `X-Plugin-Version`: patrz *Powiedz, kto wysyła*), `scan-report` (`POST …/scan`), `fault-catalog` (aplikacja sama objaśnia ogólne kody usterek), `clear-faults` (polecenie `clear_faults`), `scan-state` (`POST …/scan-state`: jak daleko jest diagnostyka). Sprawdź nazwę, zanim użyjesz możliwości.
- **Spójrz, zanim wyślesz.** `GET /api/v1` zwraca `version`, `api` i `fields` (co ten Car Assistant przyjmuje). Starszy Car Assistant odpowiada na nieznane pole żądania `422 unknown_field`, więc wtyczka, która chce użyć nowszego pola, najpierw sprawdza, czy jest ono wymienione w `fields` (przykład: `measured_at`).
- **Nic nie jest zmieniane ani usuwane po cichu.** Funkcja, która ma się zmienić, zostać zastąpiona albo zniknąć, jest najpierw **ogłaszana jako przestarzała**: w liście zmian, w tych dokumentach (notatka *Przestarzałe* z datą usunięcia i tym, czego użyć zamiast) i – tam, gdzie chodzi o żądanie – z nagłówkami odpowiedzi `Deprecation: true` i `Sunset: <data>`. Zamiennik istnieje **w chwili** ogłoszenia.
- **Okres wypowiedzenia.** Przestarzała funkcja działa dalej, bez zmian, **przez podany czas po ogłoszeniu** i dopiero wtedy jest usuwana. **Stałe okresy ustala się z oficjalnym wydaniem 1.0** (dopóki Car Assistant jest w Beta, 0.x, ogłaszamy każdą taką zmianę w liście zmian i utrzymujemy stary sposób tak długo, jak rozsądnie możemy, ale nie dajemy jeszcze stałej obietnicy). Poprawki bezpieczeństwa to jedyny wyjątek (krótsze, z podaną przyczyną).
- **Zmiany łamiące** przychodzą tylko w **nowej wersji API** (`/api/v2`); jak długo `v1` pozostaje wtedy dostępne, też ustala się z 1.0.
- **Plik pakietu (`plugin.json`)** podlega tym samym regułom: nowe klucze są opcjonalne, stare klucze nadal działają; klucze, których starszy Car Assistant nie zna, są ignorowane, więc jeden pakiet może obsługiwać kilka wersji.
- **Kopie zapasowe:** każdy starszy format kopii zapasowej pozostaje możliwy do przywrócenia ([kopia zapasowa](backup.pl.md)).
- **Beta (0.x):** już teraz trzymamy się powyższych zasad (nic po cichu, tylko dodatki, najpierw ogłoszenie), żeby wtyczek napisanych teraz nie trzeba było przepisywać przy 1.0. Stałe okresy następują z 1.0.

**Obecnie przestarzałe:** nic. Gdy coś zostanie ogłoszone, każda odpowiedź, która tego dotyka, niesie standardowe nagłówki HTTP `Deprecation: true`, `Sunset: <data>` (gdy data jest ustawiona) i `Link` do tej sekcji, a odpowiedź `POST`, która użyła przestarzałego pola, wymienia je w `deprecated` (`field`, `since`, `sunset`, `use`). Te nagłówki to tylko etykieta mówiąca „to się zmieni – patrz dokumentacja”; funkcja nadal działa. Przetestuj wtyczkę z aktualnym Car Assistant i spójrz na nagłówki odpowiedzi.

*Dla opiekunów:* każda zmiana API albo pliku pakietu jest sprawdzana z tą listą przed scaleniem (patrz `CLAUDE.md`).

- `GET /api/v1/vehicles/<id>/modules/<integration>/<page>` – wpisy strony zainstalowanej, działającej [integracji](integrations.pl.md) tego samochodu (na przykład stacje radia internetowego), w ich kolejności. Pola `secret` (kody dostępu) nigdy w nim nie występują.
