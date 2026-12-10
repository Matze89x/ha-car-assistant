# Wtyczki i integracje

[🇬🇧 English](plugins.md) · [🇩🇪 Deutsch](plugins.de.md) · 🇵🇱 Polski

> **Jesteś tu nowy?** Zacznij od [start-here.md](start-here.pl.md) – pierwsza integracja albo wtyczka działa na twoim komputerze w dziesięć minut. Przewodnik jako opracowanie: [plugin-guide.md](plugin-guide.pl.md).
>
> **Chcesz tylko połączyć swój samochód?** [Połącz swój samochód](connect.pl.md) to prosta droga – bez kodu, krok po kroku.

Wszystko tutaj należy do **jednego samochodu**: każdy samochód można połączyć inaczej, a to, które integracje są możliwe, może zależeć od wtyczki. Zarządzasz tym w *Samochód → Więcej → Integracje*.

- **Wtyczka** to połączenie z samochodem (czymś w samochodzie albo obok niego). Jej skonfigurowanie tworzy jej token dla [API wtyczek](api.pl.md); wtyczka używa go do wymiany danych między samochodem a Car Assistant.
- **Integracja** to opcjonalny dodatek do tego samochodu (na przykład radio internetowe). Ma ustawienia, ale nie ma tokenu, chyba że go potrzebuje.

## Czym jest wtyczka – połączeniem ze światem zewnętrznym
Car Assistant nigdy sam nie rozmawia z samochodem – ani z żadnym innym systemem zewnętrznym. **Każde połączenie ze światem zewnętrznym jest wtyczką**: z samochodem, z usługą internetową, do której się logujesz, z kontem w chmurze, z urządzeniem albo programem. Wtyczka rozmawia z aplikacją **tylko przez [API wtyczek](api.pl.md)** – ten sam interfejs dla wszystkich – i może robić wszystko, czego wymaga jej własna strona: gdzieś się zalogować (dane logowania to ustawienia wtyczki, pole `password`), pobierać informacje, udostępniać urządzeniu strony albo dane, przekazywać to, czego potrzebuje aplikacja. To, co jest za nią, nie ma znaczenia:

- urządzenie **w samochodzie** albo obok niego (mały komputer, adapter OBD, ...),
- **aplikacja producenta albo konto w chmurze** (most, który czyta własną aplikację / usługę online marki),
- **dowolna usługa internetowa** z logowaniem albo bez (pogoda, wiadomości, ruch drogowy, ceny paliw, ...),
- **sam Home Assistant**: wtyczka, która szuka encji już dostarczających tę informację (z zainstalowanej przez ciebie integracji) i przekazuje je dalej,
- albo cokolwiek innego, co potrafi wysłać żądanie HTTP.

*Integracja* nigdy nie wywołuje API wtyczek i nie ma tokenu. Może zapytać wtyczkę o informację (wtyczka oferuje interfejs); wtyczka pyta wtedy samochód, sieć albo to, z czym się łączy.

Najpierw jest odczyt (pozycja, drzwi, poziom paliwa / baterii, ładowanie, opony, komunikaty, ...). W stronę samochodu jak dotąd jest tylko jeden przełącznik: **debugowanie** (patrz strona API). Wszystko, co strony pokazują jako możliwości samochodu, musi przychodzić przez ten interfejs, więc samochody demo też przechodzą przez niego całe swoje życie.

## Przebieg, jak w Home Assistant
1. **Prześlij** pakiet (albo wybierz opcjonalny, oferowany na stronie). Jest wymieniony jako *przesłano*.
2. **Skonfiguruj** – wypełnij jego ustawienia. Wtyczka dostaje teraz swój token (pokazywany raz).
3. Gdy jest *skonfigurowany*, możesz **zmienić ustawienia**, **wymienić token** albo go **usunąć** (token jest unieważniany). Możesz go też usunąć przed skonfigurowaniem.

**Zanim cokolwiek zostanie zainstalowane**, strona pakietu (*Wtyczki → Dodaj*, potem jego kafelek) mówi, co pakiet robi – odczytane z jego opisu, nic z niego nie działa: co **wysyła** do aplikacji, co **odczytuje** z aplikacji, co **oferuje** (ścieżki jego usługi, strony, działania, cel dla mapy) i co **przynosi ze sobą** (pliki, pakiety danych, plik połączenia, token, ustawienia, które może sam zmieniać). Pakiet, który niczego nie deklaruje, mówi o tym. Na dole są dwa przyciski: **Odrzuć** (po lewej) i **Zezwól** (w prawym dolnym rogu); dla pakietu z własnym kodem albo plikami *Zezwól* zatwierdza też dokładnie to, co jest wymienione. Dlatego deklaruj `interfaces` w całości (kierunek, nazwa, ścieżka i nazwy pól): to właśnie czyta człowiek, zanim powie tak.

## Pakiet
`plugin.json` albo `.zip` z `plugin.json` w katalogu głównym (maks. 100 kB). Tylko ten opis jest odczytywany i zapisywany. **Nic w pakiecie nie jest wykonywane** – sama wtyczka działa gdzie indziej i rozmawia z API. Jedynym wyjątkiem jest wtyczka z [usługą](#wtyczki-z-usługą), która musi pochodzić ze źródła i zostać zatwierdzona przez administratora.

```json
{
  "id": "my-plugin",
  "kind": "plugin",
  "name": "My plugin",
  "version": "1.0.0",
  "description": "What it reads from the car.",
  "author": "Your name",
  "homepage": "https://github.com/you/my-plugin",
  "settings": [
    {"key": "host", "label": "Address of the car module", "type": "text", "help": "optional help text"},
    {"key": "account_key", "label": "Key", "type": "password"},
    {"key": "verbose", "label": "Detailed log", "type": "bool"}
  ]
}
```
| Pole | Reguła |
|---|---|
| `id` | wymagane; 2–41 znaków: małe litery, cyfry, `-`, `_` |
| `kind` | `plugin` (domyślnie) albo `integration` |
| `name`, `description`, `author`, `version` | tekst, skracany, jeśli za długi |
| `homepage` | zachowywane są tylko linki `https://` |
| `min_app` | opcjonalne: najstarszy Car Assistant, na którym pakiet działa (`"0.7.22"`); starsza instalacja ani nie oferuje aktualizacji, ani nie instaluje pakietu – podaj to też w `index.json` źródła ([sources.md](sources.pl.md)) |
| `settings` | do 12 pól: `key` (`a-z0-9_`), `label`, `type` `text` / `password` / `bool`, opcjonalnie `help` |

Pakiet można dodać raz na samochód. Hasła są zapisywane, ale nigdy więcej nie pokazywane; zostawienie pustego pola hasła zachowuje zapisane. Ustawienia są dostępne dla wtyczki tylko przez jej własną konfigurację – Car Assistant nie wydaje ich przez API.

## Pisanie wtyczki
1. Odczytaj wartości swojego samochodu w swojej wtyczce (ta część jest specyficzna dla samochodu i zostaje w twojej wtyczce).
2. Przypisz je do standardowych pól [API wtyczek](api.pl.md) i wyślij z tokenem wtyczki.
3. Opisz ją w `plugin.json` i udostępnij.

### Którędy jakie dane
| Masz | Wyślij jako | Gdzie trafia |
|---|---|---|
| Wartości standardowe (przebieg, zbiornik, pozycja, drzwi, opony, AdBlue, olej, ograniczenie prędkości, komunikaty, …) | `POST …/data` | Pulpit, Bezpieczeństwo, widżety, powiadomienia |
| Pozycje jazdy, wiele naraz (gzip) | `POST …/track` | bieżąca pozycja i prędkość; historia do odczytu przez API |
| Wszystko, co nie ma pola standardowego (flagi, diagnostyka) | `POST …/signals` | zachowywane i pokazywane na stronie *Dzienniki* wtyczki, do odczytu przez API |
| Wpisy strony integracji (na przykład sterowniki dla *Kodowania*) | `POST …/modules/<integration>/<page>` | strona integracji, z tymi samymi sprawdzeniami co formularz |
| Linie debugowania | `POST …/logs` (tylko gdy debugowanie jest włączone, patrz `control`) | własna strona *Dzienniki* wtyczki |
| To, o co dashboard prosi wtyczkę | czytaj `control` w każdej odpowiedzi albo `GET …/control` | pierwszy przełącznik: debugowanie |
| Wpisy, które człowiek prowadzi w integracji (na przykład lista stacji) | `GET …/modules/<integration>/<page>` | tylko do odczytu dla wtyczki |

Czego aplikacja celowo **nie** robi: nie pobiera dla samochodu wiadomości, ruchu ani pogody, sama nie rozmawia z żadnym samochodem, a wtyczka nie może tworzyć wpisów książki (tankowania, serwisy) – dostarcza odczyty, książkę prowadzą ludzie.

## Scenariusze (wtyczki demo)

Wtyczka zainstalowana **ze źródła** może nieść w swoim `plugin.json` obiekt `simulation`. Car Assistant odtwarza go wtedy, gdy wtyczka jest włączona (*Uruchom / Zatrzymaj* na jej karcie) i wysyła jeden raport co `interval_s` sekund przez zwykły interfejs (`POST /api/v1/vehicles/<id>/data` z tokenem wtyczki) – tak samo, jak zrobiłaby to prawdziwa wtyczka. Przesłany pakiet nigdy nie jest odtwarzany.

```json
"simulation": {
  "interval_s": 5, "timelapse": 12,
  "places": [ { "name": "Home", "lat": 52.52, "lon": 13.405 }, { "name": "Office", "lat": 52.50, "lon": 13.438 } ],
  "cycle": [["parked", 3], ["enter", 1], ["start", 1], ["drive", 8], ["stop", 1], ["leave", 1]],
  "fuel": { "pct_per_km": 0.1, "km_per_pct": 10 },
  "electric": { "pct_per_km": 0.27, "km_per_pct": 5.2, "charge_below_pct": 40, "charge_step_pct": 9, "charge_limit_pct": 80, "charge_kw": 11 },
  "warnings": [ { "code": "washer_fluid", "text": "Washer fluid low" } ]
}
```

Co najmniej dwa `places`; wszystko jest ograniczone, a nieznane klucze są odrzucane. Odtwarzacz dopasowuje się do samochodu, który odtwarza: samochód spalinowy opróżnia zbiornik, elektryczny baterię (i podłącza się do ładowania, gdy jest nisko); samochód z **dwiema energiami** – hybryda plug-in, range extender – jedzie najpierw na baterii, pozwala silnikowi przejąć, gdy bateria jest wyczerpana, i podłącza się do ładowania, gdy jest nisko, a zbiornik i baterię zgłasza każde osobno (`fuel_level_pct`, `battery_pct`, `electric_range_km`, zużycie każdego). Stawki `electric` są zrobione dla samochodu z dużą baterią; mała bateria napełnia się i opróżnia szybciej w procentach. Patrz *Demo connector* w [repozytorium źródeł](https://github.com/Matze89x/ha-car-assistant-sources).

Scenariusz może też nieść **`scan`**: samochód dostarcza wtedy od czasu do czasu zmyślony skan diagnostyczny, przez ten sam interfejs, którego używa prawdziwa wtyczka (`POST /api/v1/vehicles/<id>/scan`, zobacz [API wtyczek](api.pl.md)). Dzięki temu można wypróbować stronę Bezpieczeństwo, porównanie z poprzednim skanem i komunikat o nowym kodzie usterki.

```json
"scan": {
  "every": 6,
  "units": [
    { "id": "01", "name": "Engine", "only": "fuel", "info": { "model": "EX-ECM 4200", "odx": "EX_ECU_0042" },
      "script": [ [ { "code": "P0171", "status": "pending", "count": 1 } ], [ { "code": "P0171", "status": "stored", "count": 4 } ], [] ] },
    { "id": "08", "name": "Climate", "script": [ [] ] }
  ]
}
```

Na końcu każdej `every`-tej jazdy (1 - 50, domyślnie 6; pierwsza jazda się liczy) - samochód dojechał, a zapłon jest jeszcze włączony - odtwarzacz wysyła jeden skan: sterowniki, które odpowiadają, kilka wartości na żywo i przebieg. `script` to to, co sterownik zgłasza w pierwszym skanie, w drugim i tak dalej - lista kodów usterek zapisanych jak w prawdziwym skanie, `[]` dla czystego - i zaczyna się od nowa po ostatnim. `only` (`"fuel"` lub `"electric"`) zostawia sterownik tylko dla tego rodzaju samochodu: samochód elektryczny ma napęd tam, gdzie inny ma silnik; hybryda plug-in liczy się jako samochód z paliwem. Każdy krok skryptu podlega regułom prawdziwego skanu (id, `info`, kody, status, ramka zamrożona); to, co interfejs by odrzucił, jest pomijane przy czytaniu pakietu. Aplikacja, która nie zna `scan`, odtwarza jazdę jak dotąd.

## Pliki pakietu (pobrania bez usługi)
Pakiet może przynieść sprawdzone **pliki binarne**, które aplikacja sama wydaje – na przykład program dla urządzenia w samochodzie albo gotowy pakiet danych. Żadna usługa nie musi działać. Pakiet pozostaje czytelny; pliki binarne są tylko materiałem do pobrania i **nigdy nie są wykonywane**. Pobieraj tylko ze źródeł, którym ufasz.

```
"files": [{"name": "carassistant.jar", "path": "assets/carassistant.jar", "label": "Program for the car", "note": "...",
           "sha256": "<checksum>", "size": 125840}],
"bundles": [{"name": "install.zip", "label": "Data package",
             "entries": [{"from": "scripts/custom.sh", "to": "mod/custom.sh"},
                         {"from": "assets/carassistant.jar", "to": "mod/carassistant/carassistant.jar"}]}],
"docs": "Get {file:carassistant.jar} and put it on the card."
```

- **`files`** (najwyżej 10): dozwolone końcówki `.jar .zip .bin .json .txt .md .pdf` (stała lista, nic uruchamialnego), najwyżej 8 MB każdy i 20 MB razem. `sha256` i `size` są wymagane, a ta sama suma kontrolna i rozmiar stoją w indeksie (`plugins/index.json`, `"files": [{"name", "sha256", "size"}]`) obok sumy kontrolnej `package.zip`. Gdy jeden plik się nie zgadza, **nic** nie jest rozpakowywane ani oferowane.
- **Przechowywanie:** przy instalacji pliki trafiają, tylko do odczytu, do folderu aplikacji (`plugin-files`) – osobno od folderu z kodem i zamkniętego dla usługi. Nie są rozpakowywane ani otwierane.
- **Wydawanie:** `GET /plugins/<id>/files/<name>` tylko dla **zalogowanych osób**, z `Content-Disposition: attachment`, `Content-Type` według końcówki i `Cache-Control: no-store`. Działa, gdy usługa jest zatrzymana. Gdy wtyczka zostanie usunięta, pliki są usuwane.
- **Zatwierdzenie:** pliki są wymienione ze swoimi sumami kontrolnymi na stronie zatwierdzenia (tej samej co dla usługi) i na stronie pakietu przed instalacją; nic nie jest wydawane, zanim **administrator zatwierdzi** dokładnie tę listę. Nowa wersja z innymi plikami (albo innym opisem usługi) jest zatwierdzana przez *Aktualizuj*, które naciskasz, jeśli pakiet zatwierdziłeś wcześniej.
- **`bundles`** (najwyżej 5, do 40 wpisów): zip, który aplikacja **buduje na żądanie** z plików pakietu – jego plików tekstowych (także `.sh`, jako tekst; nigdy nie są uruchamiane) i jego `files`. Kolejność, ścieżki i czasy są stałe, więc ten sam pakiet zawsze daje te same bajty. Źródłem wpisu jest zawsze plik pakietu, nigdy coś z sieci; ścieżki bez `..`. Pakiet danych jest oferowany jak plik. **Wyjątek: `connection_file_to`** (ścieżka w zipie, tylko z `connection_file` w manifeście): aplikacja wkłada tam plik połączenia wypełniony tokenem tego uruchomienia. Taki pakiet danych nigdy nie jest oferowany jako zwykłe pobranie; jest budowany tylko w kroku 3 przewodnika konfiguracji (krok `setup` `files`, wymieniony w jego `bundles`) dla administratora, po porównaniu tokenu z zapisanym odciskiem, z `Cache-Control: no-store`, a nic z niego nie jest zapisywane. Strona ostrzega, że zip zawiera token jak hasło. Pakiety danych bez tego klucza nigdy nie zawierają tokenu. Pakiet danych może nieść `l10n` (`label`, `note` na język) jak ustawienia; przewodnik pokazuje tylko etykietę i notatkę pakietu danych, jego listę wpisów tylko na stronie informacyjnej, i jedno pole tokenu dla wszystkich takich pakietów (pojedynczy plik połączenia jest schowany za *Wczytaj sam plik*).
- **Gdzie to widać:** grupa *Pliki* na stronie *Informacje* i na stronie ustawień wtyczki: przycisk, nazwa, rozmiar, krótka suma kontrolna, notatka, a dla pakietu danych to, co do niego trafia. W `docs` `{file:carassistant.jar}` staje się linkiem do pliku.
- **Budowanie i sprawdzanie:** `tools/build_plugin_package.py` bierze pliki z `assets/`, wypełnia `sha256` i `size` w `plugin.json` i wpisuje pliki do indeksu; `tools/check_plugin.py` je sprawdza (rozmiary, sumy kontrolne, indeks, źródła pakietów danych, `{file:...}`).
- **`hidden: true`** na pliku: nie jest oferowany do pobrania (`GET /plugins/<id>/files/<name>` odpowiada 404), nie jest osobno wymieniony pod *Plikami dla samochodu* ani na stronie *Informacje*, a `{file:<name>}` w `docs` zostaje tekstem. Zostaje na stronie zatwierdzenia z nazwą, rozmiarem i sumą kontrolną (oznaczony *tylko dla usługi*), liczy się jako zatwierdzony jak każdy plik (zmiana `hidden` wymaga nowego zatwierdzenia), może być wpisem `bundle` i jest czytelny dla usługi z `"files": "read"` (patrz niżej). Cokolwiek poza tak / nie odrzuca pakiet.
- **Usługa, która czyta pliki swojego pakietu.** `"service": {"entry": "svc.py", "files": "read"}` daje usłudze zmienną środowiskową **`CA_FILES_DIR`**: folder z dokładnie `files` pakietu pod ich `name`, **tylko do odczytu** (usługa nie może ich zapisać ani zmienić; każdy plik jest sprawdzany względem swojej sumy kontrolnej i rozmiaru, gdy powstaje kopia). Typowe użycie: usługa, która buduje JEDEN zip z własnych plików binarnych (`hidden: true`) i wyborów człowieka. Klucz jest częścią zatwierdzenia – strona zatwierdzenia mówi *Czyta pliki pakietu* z listą i sumami kontrolnymi, a nowa wersja, która dodaje albo usuwa klucz, jest zatwierdzana przez *Aktualizuj*, które naciskasz (jeśli pakiet zatwierdziłeś wcześniej), w przeciwnym razie potrzebuje nowego zatwierdzenia. Bez klucza usługa nie widzi plików (leżą w folderze zamkniętym dla niej); każda inna wartość niż `"read"` odrzuca pakiet.
- Reguła „pakiet jest czytelny (tylko tekst i zwykłe obrazy)” obowiązuje dla wszystkiego oprócz `files`.

## Kafelki wartości na Pulpicie
Wtyczka albo integracja może, gdy działa, wstawić na Pulpit samochodu małe **kafelki wartości**:
```
"tiles": [
  {"id": "cabin", "label": "Cabin", "icon": "weather-cloudy", "signal": "climate.temp", "unit": "°C", "decimals": 1},
  {"id": "speed", "label": "Speed", "data": "speed_kmh", "unit": "km/h", "l10n": {"de": {"label": "Tempo"}}},
  {"id": "service_days", "label": "Service in", "data": "service_due_days", "unit": "days", "l10n": {"de": {"label": "Service in", "unit": "Tage"}}}
]
```
Kafelek bierze swoją wartość z surowego sygnału, który dostarczyła wtyczka (`signal`, patrz `POST …/signals`) **albo** ze standardowej liczby API wtyczek (`data`, na przykład `speed_kmh`). Najwyżej 8 kafelków; `icon` pochodzi z [icons.md](icons.pl.md); `unit` i `decimals` (0-3) są opcjonalne. `l10n` tłumaczy `label` **i `unit`** na język (jednostka z własnego tłumaczenia wtyczki wygrywa); bez przetłumaczonej jednostki aplikacja sama tłumaczy znane sobie słowa czasu – `days`, `hours`, `minutes`, `weeks`, `months`, `years` (także w liczbie pojedynczej) – na język aplikacji (*Tage*, *Std.* ...), każda inna jednostka jest pokazywana tak, jak napisano. Kafelek jest pokazywany tylko **gdy wtyczka działa i istnieje wartość**; człowiek może go przesuwać, zmieniać jego rozmiar i ukrywać jak każdy widżet.

## Strona Interfejsy pakietu
Każdy kafelek pod *Zarządzaj* ma przycisk **Informacje**, a jego sekcja **Interfejsy** to jedna strona, która pokazuje wszystko, co pakiet oferuje albo czego używa – więc każdy widzi, gdzie interfejs jest osiągalny i czego mógłby użyć inny pakiet. Ma trzy grupy (*Wysyła do Car Assistant*, *Odczytuje z Car Assistant*, *Oferuje*) i ustawienia, które czyta. Każdy wiersz jest albo **zadeklarowany** przez pakiet, albo **zobaczony** (pakiet naprawdę go użył: adres, **nazwy** pól, jak często, kiedy ostatnio – nigdy wartość; jest to notowane zawsze, nie tylko w debugowaniu, i odchodzi z pakietem, gdy ten zostanie usunięty).

Pakiet opisuje się w swoim `plugin.json` (oba klucze opcjonalne):
```
"docs": "A longer text for the page (up to 3000 characters).",
"interfaces": [
  {"direction": "sends", "name": "Vehicle data", "path": "/api/v1/vehicles/<id>/data", "fields": ["odometer_km", "position"], "note": "every 2 minutes"},
  {"direction": "reads", "name": "Control", "path": "/api/v1/vehicles/<id>/control", "note": "debug switch and interval"},
  {"direction": "offers", "name": "News for the vehicle display", "path": "/car/news/", "note": "called by the car, no login"}
]
```
`direction` to `sends` (do aplikacji), `reads` (z aplikacji) albo `offers` (adres, strona albo plik, który pakiet udostępnia). Najwyżej 40 wpisów. Strona sama dodaje: ścieżki usługi (z pełnym adresem), strony integracji (z ich adresem API), plik połączenia i wszystko, czego pakiet naprawdę użył, a czego nie zadeklarował (oznaczone *niezadeklarowane przez pakiet*).

**Kto może używać interfejsów?** Dziś tylko **wtyczka** rozmawia z API wtyczek (ma token). *Integracja* opisuje strony, przypomnienia i widżety i nie ma tokenu; nie może wywoływać API. Inne pakiety mogą używać tego, co pakiet **oferuje** (jego ścieżek, jego stron przez `GET /api/v1/vehicles/<id>/modules/<integration>/<page>`) – strona Interfejsy pokazuje, gdzie.

## Dane logowania wtyczki
Wtyczka, która loguje się do usługi internetowej, trzyma dane logowania w swoich ustawieniach (pole `password`: ukryte na stronie, puste = zachowaj). Wartości leżą w bazie danych aplikacji, są przekazywane usłudze wtyczki w `settings.json` i są częścią kopii zapasowej **tylko wtedy, gdy została zrobiona z hasłem** ([kopie zapasowe](backup.pl.md)): wtedy podróżują w jej zaszyfrowanym bloku i wracają po przywróceniu, także na innym systemie. Nigdy nie są pokazywane, zapisywane w dzienniku ani wkładane do widoku ruchu, a w bazie są przechowywane **zaszyfrowane** (klucz leży w `secret.key` w folderze danych i nigdy nie jest częścią pliku kopii zapasowej). Klucz dostępu źródła jest przechowywany tak samo.

## Strona ustawień

*Zarządzaj* pokazuje każdą wtyczkę jako kafelek z JEDNĄ linią przycisków na dole: *Uruchom / Zatrzymaj*, *Informacje* (przegląd, interfejsy, dziennik i przełącznik debugowania na jednej stronie) i *Ustawienia*, a po prawej jedna główna akcja: *Aktualizuj*, gdy jest oferowana nowsza wersja (otwiera okno aktualizacji z obiema wersjami i listą zmian, patrz [sources.md](sources.pl.md#aktualizacja-pakietu); wersja stoi jako plakietka w nagłówku), w przeciwnym razie *Otwórz* dla wtyczki ze stroną. **Pamiętanie tokenu (zawsze włączone):** token każdej wtyczki jest też przechowywany **zaszyfrowany** (klucz leży w `secret.key` w folderze danych; wtyczka z usługą dostaje swoją kopię przy następnym uruchomieniu), a przewodnik oferuje *Użyj zapisanego tokenu* zamiast pytać ponownie. Jest pokazywany tylko administratorowi – w tym przewodniku i w zakładce *Ogólne* strony ustawień – nigdy w dzienniku. Kopia zapasowa niesie zachowany token tylko wtedy, gdy została zrobiona z hasłem ([kopie zapasowe](backup.pl.md)), więc działa po przywróceniu na innym systemie. Przewodnik konfiguracji (gdy wtyczka go przynosi), *Pokaż na pasku* i *Odinstaluj* są na stronie ustawień. *Ustawienia* otwiera **osobną stronę** (Wstecz prowadzi do *Zarządzaj*) ze wszystkim, co użytkownik może zmienić: polami z `settings` w `plugin.json` i tokenem połączenia (*Nowy token*). Nic nie jest zapisywane przed *Zapisz*; błędne wpisy są nazywane i nic nie jest zapisywane, dopóki nie zostaną poprawione. Działa to jak ustawienia Home Assistant: opisujesz opcje jako JSON, a aplikacja zamienia je w przełączniki, wybory, suwaki i tak dalej.

**Strona ustawień** wtyczki utrzymuje każdą kartę krótką: mówi jedno w jak najmniejszej liczbie linii. **Dziennik:** przycisk *Pokaż dziennik* w jej prawym górnym rogu, JEDNA linia informacji (jak to działa, gdy przełącznik jest wyłączony, kiedy sam się wyłącza, gdy jest włączony) i przełącznik *Zapisuj więcej w dzienniku* z dniami (1, 3 albo 7) pod nim w tym samym bloku – czekają tam, gdy przełącznik jest wyłączony. **Token** to JEDNO okno: sam token (administrator go czyta i kopiuje przyciskiem; tam, gdzie aplikacja go nie przechowuje, stoi tylko jego odcisk) i przycisk *Nowy token*, obok siebie, gdzie jest miejsce, a na telefonie jeden pod drugim, z jedną krótką linią informacji. Żeby zainstalować wtyczkę ponownie i zachować jej token, zapisz najpierw token: przewodnik konfiguracji pozwala wpisać go jako istniejący token (krok 2). **Odinstaluj** to strefa niebezpieczna: mówi, co zostanie utracone (wtyczka z jej ustawieniami, jej tokenem i jej dziennikiem; to, co już dostarczyła, zostaje w samochodzie) i pyta jeszcze raz z nazwą wtyczki, zanim cokolwiek zostanie usunięte.

| `type` | co widzi użytkownik | dodatkowe klucze |
|---|---|---|
| `text` (domyślny) | jedna linia | `placeholder`, `unit`, `required` |
| `textarea` | kilka linii | `rows` (2-12), `placeholder`, `required` |
| `password` | ukryte; puste = zachowaj zapisany sekret | `required` |
| `number` | liczba, sprawdzana względem granic | `min`, `max`, `step`, `unit`, `required` |
| `slider` | suwak z pokazaną wartością | `min` (0), `max` (100), `step`, `unit` |
| `bool` | przełącznik, rysowany przez aplikację na prawym końcu swojego wiersza (jak na iPhonie; wtyczka nie może umieścić go gdzie indziej) | `default`: `true` / `false` (albo tekst `"1"` / `"0"`; bez niego zaczyna jako wyłączony) |
| `select` | lista rozwijana | `options`: `[{"value": "eco", "label": "Economy"}]` (najwyżej 30; wartość nie ma przecinka) |
| `radio` | wybierz jedno z kilku, wszystkie widoczne | `options` |
| `multiselect` | zaznacz dowolne z kilku (pola wyboru) | `options`; zapisywane jako `a,b` |
| `interfaces` | **menu interfejsów** API wtyczek, które wtyczka wypełnia: zaznacz, co dostarcza; to, co trzyma inna wtyczka samochodu, jest zablokowane (patrz niżej) | `offers` (nazwy pól [API wtyczek](api.md); brak = wszystkie, które mają nazwę), `default` (lista nazw zaznaczonych od początku, `[]` = żadne); zapisywane jako `a,b`, usługa dostaje listę |
| `items` | **katalog wierszy**, każdy z Nie / Tak i własnymi małymi polami, rysowany jako jedno okno na wiersz (patrz niżej) | `catalog`, `custom`; zapisywany jako JEDEN tekst (JSON) |
| `list` | wiersze nazwy i wartości (na przykład kanały wiadomości i ich adresy), dodawanie / usuwanie i ustawianie w kolejności **uchwytem po lewej stronie każdego wiersza** (przeciągnij go myszą albo palcem, albo naciśnij na nim klawisze strzałek), najwyżej 30; usługa dostaje je w pokazanej kolejności jako `[{"name", "value"}]` | `name_label`, `value_label`, `value_max`, `columns`, `min_rows`, `templates`, `default` (patrz niżej) |
| `url` | adres internetowy (http / https), sprawdzany | `required` |
| `email` | adres e-mail, sprawdzany | `required` |
| `time` | godzina `HH:MM` | |
| `date` | data `YYYY-MM-DD` | |
| `color` | wybór koloru; zapisywany jako `#rrggbb` | |

**Więcej o `list`.** `columns` (najwyżej 3): więcej komórek w wierszu niż nazwa i wartość – `[{"key": "second", "label": "Second line", "max": 80, "l10n": {"de": {"label": "Zweite Zeile"}}}, {"key": "logo", "label": "Logo address"}]`. `key` to nazwa małymi literami (`a-z`, cyfry, `_`, najwyżej 20 znaków; nie `name`, `value`, `label`, `l10n` i nie dwa razy), `max` to długość komórki (od 1 do 500, domyślnie 120). `value_max` (od 1 do 500, domyślnie 200) ustawia to samo dla `value` wiersza (długi adres strumienia); nazwa zostaje przy 80. Tekst dłuższy niż jego limit jest **odrzucany z komunikatem i nic nie jest zapisywane** – nigdy po cichu nie ucinany, bo adres ucięty w środku donikąd nie prowadzi; sama strona przestaje pisać na limicie. Kolumna, której nie da się użyć, jest pomijana; więcej niż trzy nie jest czytane. Strona pokazuje dodatkowe komórki pod nazwą i wartością, parami. Usługa dostaje każdy wiersz jako `{"name", "value", "second", "logo"}` – każda kolumna jako osobny klucz, pusta komórka to `""`. Zapisany (i podany do `{key}` w `env`) wiersz to jedna linia `name | value | second | logo`; `|` wewnątrz komórki jest zastępowane spacją. Lista bez `columns` zostaje taka, jaka była (nazwa i wartość, która bierze resztę linii). Wiersze `default` i `templates` mogą nieść te same klucze (`{"name": "Radio A", "value": "https://...", "second": "News"}`). `min_rows` liczy wiersz od razu, gdy jedna z jego komórek jest wypełniona. `min_rows` (od 1 do 30): zapis z mniejszą liczbą wierszy jest odrzucany zwykłym komunikatem, a ostatnich wierszy nie można usunąć. `templates` (najwyżej 30): `[{"label": "Comfort <-> Dynamic", "name": "ADS Comfort Dynamic", "value": "comfort_dynamic", "l10n": {"de": {"label": "..."}}}]` – strona pokazuje wybór gotowych wierszy i przycisk *Dodaj*, który dołącza wybrany wiersz; potem jest to zwykły wiersz, który człowiek może zmienić, usunąć i ustawić w kolejności. `default` listy może być wierszami, od których zaczyna nowa instalacja: `[{"name": "...", "value": "..."}]` (najwyżej 30; `|` w tekście jest zastępowane spacją). Aplikacje, które nie znają tych kluczy, ignorują je: lista zostaje zwykłą listą. **Kolumny z typem:** kolumna może mieć `"type": "number"` (pole liczbowe; usługa dostaje liczbę, pusta komórka to `null`, `3,5` jest zapisywane jako `3.5`), `"date"` (pole daty; zapisywane i podawane jako `YYYY-MM-DD`) albo `"select"` (wybór z `"options": [{"value": "pro", "label": "Professional"}]`, jak ustawienie wyboru, do 12; bez opcji jest tekstem). Komórka, która nie pasuje do swojego typu, jest odrzucana z komunikatem i nic nie jest zapisywane. Bez `type` kolumna jest tekstem, jak dotąd. **`value_options`** (najwyżej 30, opcjonalne): komórka `value` wiersza staje się wyborem – `[{"value": "comfort_dynamic", "label": "Comfort / Dynamic", "l10n": {"de": {"label": "Komfort / Dynamisch"}}}]` (wartość nie ma przecinka i ma najwyżej 40 znaków). Zapisany wiersz zostaje `name | value | ...`, usługa dostaje `value` jako tekst, dokładnie jak dotąd; aplikacja, która nie zna klucza, pokazuje zwykłe pole tekstowe. **Stare wartości są zachowywane.** Zapisana komórka, która już nie pasuje do swojej kolumny (stary tekst w `select` albo w wyborze `value_options`, stary tekst w kolumnie `date` albo `number`), jest pokazywana taka, jaka jest, oznaczona *stara wartość* z krótką notatką, i zostaje zapisana, gdy ustawienia są zapisane bez zmian; nigdy nie jest po cichu opróżniana ani odrzucana. **Nowy** wpis, który nie pasuje, jest odrzucany jak dotąd.

**`docs` i jego tłumaczenie.** `docs` (3000 znaków) zachowuje swoje akapity: linie są porządkowane, najwyżej jedna pusta linia z rzędu, podziały linii zostają i są pokazywane. `l10n.<language>.docs` to ten sam tekst w innym języku i jest pokazywany zamiast `docs`, gdy strona ma ten język.

**Długości tekstów – dłuższe są w aplikacji ucinane bez komunikatu.** `label` 60 znaków (etykieta zakładki 40), `help` 300 (w polach strony, `pages[].fields`: 200), wszystkie także w `l10n.<language>`; podziały linii stają się spacjami. `tools/check_plugin.py` ostrzega przed tekstem, który zostałby ucięty – tekst pomocy, który kończy się w połowie zdania, został ucięty.
| `section` | nagłówek (z `help` jako tekstem), który grupuje pola pod nim | |
| `tab` | zakładka strony ustawień: `id` (małe litery, `_`), `label`, opcjonalnie `icon` (ikona aplikacji) i `l10n`. Każde ustawienie po niej należy do tej zakładki, aż do następnego `tab`; ustawienia przed pierwszym `tab` tworzą zakładkę *Ogólne*. Bez `tab` (albo z tylko jednym) strona zostaje jedną listą. Wszystko wokół ustawień (przewodnik konfiguracji, pliki, token i plik połączenia, odinstalowanie) siedzi pod pierwszą zakładką. Zakładka nie trzyma żadnej wartości, `show_if`, `advanced` i klucz każdego ustawienia działają jak dotąd. Pierwsza zakładka na stronie zawsze nazywa się *Ogólne*, cokolwiek mówi jej `label` (patrz [Zakładka Ogólne](#kiedy-co-się-pokazuje-i-zakładka-ogólne)). | `id`, `label`, `icon` |
| `info` | tylko tekst (`label` pogrubiony, `help` jako tekst), nic nie jest zapisywane | |

Każde pole ma `key` (małe litery, `_`), `label` i opcjonalny tekst `help` (pokazywany pod polem), `default` i `l10n` (przetłumaczone `label` / `help`). `section`, `info` i `tab` nie potrzebują `key`. Najwyżej 40 pól i 12 zakładek (zakładki nie liczą się jako pola).

**Warunki:** `"show_if": {"key": "mode", "equals": "custom"}` pokazuje pole tylko wtedy, gdy inne ustawienie ma tę wartość (dla przełącznika: `"equals": true`). Ukryte pole nie jest sprawdzane i nie jest wymagane. Przykład:
```
{"key": "mode", "type": "radio", "label": "Mode", "options": [{"value": "auto", "label": "Automatic"}, {"value": "custom", "label": "Custom"}], "default": "auto"},
{"key": "address", "type": "url", "label": "Address", "required": true, "show_if": {"key": "mode", "equals": "custom"}}
```
Więcej niż jedno ustawienie i więcej niż „jest równe”: pojedynczy test to `{"key": ..., <jedno z poniższych>}` –

| Test | Pole jest pokazywane, dopóki ... |
|---|---|
| `"equals": "x"` | ustawienie jest dokładnie `x` (przełącznik: `true` / `false`) |
| `"not": "x"` | ustawienie jest czymkolwiek poza `x` (pusty wybór się liczy) |
| `"in": ["a", "b"]` | ustawienie jest jedną z tych wartości (do 12) |
| `"not_in": ["a", "b"]` | ustawienie nie jest żadną z nich |
| `"has": "x"` | pole `x` w `multiselect` jest zaznaczone |

Testy łączy się przez `{"any": [...]}` (wystarczy jeden) i `{"all": [...]}` (każdy); zwykła lista oznacza `all`. Zagnieżdżają się (trzy poziomy, najwyżej osiem testów):
```
"show_if": {"any": [{"key": "advanced", "equals": true},
                    {"all": [{"key": "mode", "in": ["custom", "expert"]}, {"key": "features", "has": "map"}]}]}
```
Warunek, którego nie da się użyć (zły klucz, pusta lista, zbyt wiele testów), jest odrzucany: ustawienie jest wtedy po prostu zawsze pokazywane, a `tools/check_plugin.py` ci o tym mówi. Test ustawienia, które nie istnieje, liczy się jako prawdziwy, więc literówka nigdy nie ukrywa pola. Pakiety, które używają tylko `equals`, nie potrzebują zmian.

**Co dostaje usługa** w `settings.json` (patrz niżej): liczby i suwaki jako liczby, przełączniki jako `true` / `false`, `multiselect` jako listę zaznaczonych wartości, `list` jako `[{"name": ..., "value": ...}]`, katalog (`items`) jako obiekt (patrz wyżej), wszystko inne jako tekst. W pliku połączenia wszystkie wartości są tekstem (przełącznik to `1` / `0`).

**Katalog wierszy (`type: "items"`).** Dla wtyczki, która oferuje wiele rzeczy włączanych przez osobę po kolei - odczyty, kontrole, zapytania - a każda potrzebuje kilku własnych danych. Strona rysuje **jedno okno na wiersz**: po lewej nazwa, po prawej **Nie / Tak**; notatka i pola wiersza pokazują się tylko, gdy ma on Tak. Aplikacja nie wie, co oznacza wiersz. Katalog liczy się jako **jedno** z 40 ustawień.

```json
{"key": "queries", "type": "items", "label": "Readings",
 "catalog": [
   {"id": "alpha", "label": "Alpha", "group": "First", "help": "What it is.", "default": true, "interface": "speed_kmh",
    "fields": [{"key": "address", "type": "text", "label": "Address", "required": true, "max_length": 40},
               {"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 100, "step": 0.1, "default": 1}],
    "l10n": {"de": {"label": "Eins", "group": "Erste", "help": "Was es ist."}}},
   {"id": "beta", "label": "Beta", "group": "Second", "fields": [{"key": "mode", "type": "select", "label": "Mode", "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}]}],
 "custom": {"label": "Own rows", "max_rows": 10, "fields": [{"key": "address", "type": "text", "label": "Address", "required": true}]}}
```

- **Wiersz** (`catalog`, najwyżej 60): `id` (`a-z`, cyfry, `_`, zaczyna się od litery, najwyżej 32 znaki, każde tylko raz), `label` (60 znaków), `group` (40; wiersze z tą samą grupą stoją razem pod nagłówkiem), `help` (200; pokazywany tylko, gdy wiersz ma Tak), `fields` (najwyżej 8), `l10n` (`label`, `help`, `group`) i opcjonalnie:
    - `default: true` - wiersz jest **włączony od początku NOWEJ instalacji**; późniejsze zmiany należą do osoby, aktualizacja nigdy nie włącza ani nie wyłącza wiersza. Wiersz, którego interfejs trzyma inna wtyczka samochodu, nie jest włączony.
    - `interface` - pole [API wtyczek](api.pl.md) (nie `measured_at`): **Tak zajmuje je dla tej wtyczki w tym samochodzie, Nie je oddaje** (jak menu interfejsów niżej, `claims.py`). Dopóki trzyma je inna wtyczka samochodu, wiersz jest zablokowany i mówi, kto je trzyma. Wiersze bez `interface` są w porządku.
- **Pole wiersza**: `key` (`a-z`, cyfry, `_`, najwyżej 24 znaki; nie `on` ani `id`), `type` (`text`, `number` lub `select`), `label` (40), `placeholder`, `unit`, `min` / `max` / `step` (liczba), `options` (wybór, najwyżej 16, jak w ustawieniu `select`), `max_length` (tekst: domyślnie 80, najwyżej 200), `default` (puste pole go przyjmuje), `required` (sprawdzane **tylko, gdy wiersz ma Tak**), `l10n`. Pola pokazują się tylko, gdy wiersz ma Tak.
- **`custom`** (opcjonalnie): osoba może dodawać własne wiersze - `label`, `max_rows` (najwyżej 30, bez podania 20) i `fields` (pola tego samego rodzaju). Własny wiersz ma własną nazwę (`a-z`, cyfry i `_`, każda tylko raz; aplikacja zamienia spacje na `_` i wielkie litery na małe).
- **Co jest zapisywane i co dostaje usługa** to JEDNO ustawienie, obiekt (`settings.json` oraz `GET /api/v1/vehicles/{id}/plugin-settings`): wiersz z Nie niesie tylko `{"on": false}`, wiersz, o którym nigdy nie zdecydowano, nie występuje, własne wiersze są w `_custom`, liczby są liczbami:

```json
{"alpha": {"on": true, "address": "22F40D", "factor": 1.5}, "beta": {"on": false}, "_custom": [{"id": "my_row", "address": "ABC"}]}
```

- Zapis jest odrzucany (a pola do poprawy są zaznaczone), gdy wierszowi z **Tak** brakuje wymaganego pola, liczba wykracza poza `min` / `max` albo wybór nie istnieje; wiersze z Nie nigdy nie są sprawdzane.
- Starsza aplikacja Car Assistant, która nie zna tego typu, rysuje zwykłe pole tekstowe: nadaj pakietowi `min_app` (patrz *Pakiet*). `tools/check_plugin.py` mówi, co z katalogu odrzucono.

## Plik połączenia

Na stronie ustawień wtyczki z plikiem połączenia są dwa sposoby na uzyskanie pliku: **Nowy token** (tworzy nowy token i daje plik) oraz **Mam już token** (wpisz token, który dostałeś wcześniej; aplikacja porównuje go z odciskiem, który przechowuje, i gdy się zgadza, daje plik jeszcze raz z tym tokenem – bez nowego tokenu, urządzenie nadal działa). Token nigdy nie jest pokazywany ani zapisywany w dzienniku, może to zrobić tylko administrator, a pięć błędnych prób w 15 minut zatrzymuje dalsze zgadywanie.

Urządzenie w samochodzie często potrzebuje małego pliku z adresem, pojazdem i tokenem. Manifest może go opisać, a Car Assistant oferuje go do pobrania **wtedy, gdy token jest pokazany** (konfiguracja albo *Nowy token*; token jest przechowywany tylko jako odcisk, więc to jedyna chwila, w której może trafić do pliku):

```json
"connection_file": { "name": "link.cfg", "template": "server={server}\nvehicle={vehicle}\ntoken={token}\ninterval={interval}\n" }
```
`{token}`, `{vehicle}` (id używane w `/api/v1/vehicles/<id>`), `{url}` (adres zewnętrzny, jeśli jest ustawiony) i każde ustawienie wtyczki pod jego `key`. Linia z pustą wartością jest pomijana, więc opcjonalne ustawienie nigdy nie zapisuje `key=`. Najpierw wypełnij ustawienia: trafiają do pliku. Nazwa pliku może zawierać litery, cyfry, `.`, `_`, `-`; szablon ma najwyżej 2000 znaków. Nic nie jest wykonywane ani zapisywane.

`{vin}` to VIN wpisany w dane pojazdu samochodu (ustawienie o tej samej nazwie z nim przegrywa); linia bez wartości jest pomijana. **Usługa** znajduje te same dwie wartości w `settings.json` jako stałe klucze: `external_url` (adres zewnętrzny albo `""`) i `vehicle_vin` (albo `""`), odczytywane przy starcie usługi – więc wtyczka nigdy nie musi pytać o nie ponownie.

### Przewodnik konfiguracji (`setup`)

**Jego nazwa (opcjonalnie):** `"setup": {"title": "Install & uninstall on the car", "l10n": {"de": {"title": "Am Auto installieren & deinstallieren"}}}` nazywa przewodnik na jego przycisku na kafelku, karcie na stronie ustawień i nagłówku przewodnika. Bez `title` zostaje własne słowo aplikacji: *Skonfiguruj* we wszystkich trzech miejscach (to samo słowo na przycisku, karcie i w nagłówku), co jest też zaleceniem: `"title": "Set up"` i `l10n.de.title` *Einrichten*. Najwyżej 60 znaków.

Wtyczka z plikiem połączenia może przynieść przewodnik, który Car Assistant pokazuje w **trzech stałych krokach** (na jej karcie pod *Więcej*: *Skonfiguruj*; można go przejść ponownie w każdej chwili):

```json
"setup": {
  "requires": ["external_https", "vehicle_vin"],
  "steps": [
    {"id": "token", "text": "Short text above the token."},
    {"id": "files", "bundles": ["install.zip", "uninstall.zip"], "text": "1. Put the card in ...\n2. Unpack the ZIP into the main folder\n3. Put the file into [the folder](https://example.com/notes)",
     "l10n": {"de": {"text": "1. Karte einlegen ...\n2. ZIP in den Hauptordner entpacken"}}}
  ]
}
```

**Wybór ustawień przewodnika (opcjonalnie).** Krok może wymienić ustawienia, które pokazuje: `{"id": "token", "settings": ["server", "interval"]}`. Gdy tylko **jakikolwiek** krok wymienia ustawienia, przewodnik pokazuje **tylko** wymienione (w kolejności `settings`; te z `advanced` zostają złożone), a każde inne ustawienie zachowuje swoją zapisaną albo domyślną wartość, gdy osoba naciśnie *Dalej* – przełącznik, którego nie ma na stronie, nie jest wyłączany. Pozostałe ustawienia zostają na zwykłej stronie ustawień. Nieznane klucze są ignorowane. Bez `settings` w żadnym kroku nic się nie zmienia: przewodnik pokazuje wszystkie ustawienia, jak dotąd.

1. **Sprawdzenie.** Przewodnik pokazuje adres zewnętrzny (zapisany w *Ustawienia -> System*, `https://`) i VIN (wpisany w dane pojazdu) tylko do odczytu, z linkiem do miejsca, gdzie się je ustawia. *Dalej* zostaje zamknięte, dopóki nie ma wszystkiego, co wymieniono w `requires` (`external_https`, `vehicle_vin`).
2. **Token i ustawienia.** Token: *Utwórz nowy token* (pokazywany raz) albo – gdy aplikacja jeszcze żadnego nie ma – *Użyj istniejącego tokenu* (token, który jest już w pliku na urządzeniu: musi wyglądać jak token Car Assistant, nie może być używany gdzie indziej i jest przechowywany tylko jako odcisk); gdy istnieje, znak zapisanego tokenu i *Używaj dalej istniejącego tokenu* (wpisz go; jest porównywany z zapisanym odciskiem, nigdy nie jest zapisywany). Poniżej ustawienia wtyczki; te z `"advanced": true` są złożone pod *Ustawienia zaawansowane*. *Dalej* zapisuje ustawienia.
3. **Pliki i instrukcje.** Plik połączenia (nazwany w `connection_file`) dla tokenu z kroku 2 – dla tokenu zachowanego wcześniej przewodnik prosi o niego jeszcze raz – i `bundles` wymienione w kroku `files` (dopóki pakiet jest zatwierdzony), potem instrukcje (`text` kroku `files`). *Zakończ* kończy.

Krok przynosi opcjonalny `text` (do 3000 znaków; kroki `check`, `token` i `files` to te, które przewodnik zna) i `l10n` dla kroku (`title`, `text`). Tekst to zwykły tekst z listami `1. ` / `- `, `**pogrubieniem**` i linkami `[label](https://...)` (tylko https); wszystko inne jest pokazywane tak, jak wpisano. `note` pakietu danych mówi, co robi (na przykład że najpierw zapisuje stary stan).

**Przyjazne początkującym kroki 2 i 3.** Krok 2 pokazuje trzy pola z wyborem na górze (wybrane jest dokładnie jedno): *Użyj zapisanego tokenu* (tylko gdy aplikacja ma możliwą do odszyfrowania zapisaną kopię; wstępnie wybrane), *Utwórz nowy token* (po lewej; stary staje się nieważny; pytane jeszcze raz przy *Dalej*, gdy taki istnieje) i *Używaj dalej istniejącego tokenu* (po prawej; wpisz ten z pliku na urządzeniu – Car Assistant nie musi go znać wcześniej, przechowywany jest tylko jego odcisk). *Dalej* wykonuje wybraną akcję i przechodzi do kroku 3. Z `"settings": []` w kroku blok ustawień (nagłówek i wskazówka) jest całkowicie pominięty. Krok 3 pokazuje `bundles` wtyczki jako równe pola (nazwa, `note`, rozmiar, jeden przycisk pobierania); pojedyncze pobranie pliku połączenia pojawia się tylko wtedy, gdy wtyczka **nie** ma pakietu danych z `connection_file_to`, bo ten plik jest już wewnątrz pakietu.

### Swoboda wtyczki: własne kroki, ustawienia i wartości
Wszystko poniżej jest **opcjonalne** i tylko dodatkiem; bezpieczeństwo zostaje przy aplikacji (sprawdzenie adresu i VIN, token, plik połączenia, pakiety, zatwierdzenie administratora).

- **Kroki ze stroną.** Krok `setup.steps` może nieść `"page": "<id of a frame page of the package>"` (oraz `title`, `text`): po trzech stałych krokach przewodnik pokazuje go jako dalszy krok z przyciskiem, który otwiera tę stronę własnej usługi wtyczki, oraz *Dalej* / *Wstecz* wokół niego. Można nazwać tylko stronę `kind: "frame"` tego samego pakietu (te same zabezpieczenia co dla każdej strony ramki); nieznane id jest odrzucane.
- **Własna strona ustawień.** `"settings_page": "<id of a frame page>"` nazywa stronę usługi jako stronę ustawień wtyczki: strona ustawień wtyczki dostaje do niej główny przycisk. Lista pól zostaje jako zapas.
- **Typ pola `value`.** `{"key": "status", "label": "Status", "type": "value"}` pokazuje wartość, której człowiek nie może edytować, a ustawia ją tylko usługa wtyczki (na przykład *Działa do 14:20*). Dwa opcjonalne wyglądy: `"format": "datetime"` (albo `"date"`) zapisuje czas, który usługa zapisała jako tekst ISO (`2026-11-22T10:20:00+00:00`, UTC, gdy nie ma strefy), w strefie czasowej i zapisie systemu; `"state": {"ok": ["connected"], "warn": ["waiting"], "bad": ["error", "lost"]}` stawia zieloną, bursztynową albo czerwoną kropkę przed dokładnie tymi tekstami (do 8 na poziom; sam tekst mówi nadal to samo). **Na stronie ustawień** linie statusu, które następują jedna po drugiej (żadnego innego ustawienia ani nagłówka między nimi), stoją razem w JEDNEJ liście – nazwa po lewej, wartość po prawej; dwie kolumny, gdzie jest miejsce, jedna pod drugą na telefonie. Tekst `help` jest złożony: stuknięcie linii go otwiera (linia statusu nie niesie symbolu informacji), więc zakładka z wieloma liniami pozostaje spokojna.
- **Usługa zmienia własne ustawienia.** Ustawienie oznaczone `"service_writable": true` (nie dla list i wyboru wielokrotnego) i każde pole `value` może zostać zmienione przez samą usługę:
    - `GET /api/v1/vehicles/<id>/plugin-settings` z tokenem wtyczki -> `{"ok": true, "settings": {...typed...}, "writable": [...]}`. Hasło nigdy nie jest do odczytu (`"***"`, gdy ustawione).
    - `PUT /api/v1/vehicles/<id>/plugin-settings` z `{"values": {"mode": "eco", "interval": 30, "status": "Running until 14:20"}}` -> `{"ok": true, "changed": [...]}`. Tylko klucze do zapisu (inaczej `403 not_writable`), sprawdzane jak formularz (`422 invalid_value` z kluczami, które są błędne – nic nie jest wtedy zapisywane; liczby są trzymane w swoich granicach), najwyżej 30 wywołań na minutę (`429`).
    - **Lista kluczy do zapisu należy do tego, co zatwierdza administrator:** nowa wersja, która ją zmienia, potrzebuje nowego zatwierdzenia. Zmiana jest notowana w dzienniku wtyczki (nazwy kluczy, nigdy wartości).
- `GET /api/v1` wymienia `features` (`measured_at`, `plugin-settings`), żeby wtyczka mogła sprawdzić, zanim ich użyje.

### Przepływ konfiguracji (`setup.flow`)
Trzy stałe kroki powyżej pasują do wtyczki z tokenem i plikiem połączenia. Wtyczka, która musi **gdzieś się zalogować, zapytać o szczegóły, sprawdzić je i na końcu coś wydać** (na przykład ZIP), potrzebuje więcej swobody – i dostaje ją z **przepływem**: *ty* decydujesz o krokach, ich kolejności i ich tekstach. Pakiet bez `flow` zachowuje trzy stałe kroki dokładnie jak dotąd; z `flow` przepływ zajmuje ich miejsce (`steps` mogą zostać dla starszych aplikacji).

```json
"setup": { "title": "Connect the account", "flow": [
  { "id": "intro",  "type": "text", "title": "Welcome", "text": "Log in with the account you use in the car app." },
  { "id": "login",  "type": "check", "action": "/priv/login", "settings": ["user", "password"], "label": "Check the login",
    "l10n": { "de": { "label": "Anmeldung prüfen" } } },
  { "id": "needs",  "type": "requirements", "requires": ["external_https"], "filled": ["user"] },
  { "id": "pack",   "type": "download", "action": "/priv/zip", "label": "Create the install ZIP" },
  { "id": "docs",   "type": "page", "page": "docs" }
] }
```
Każdy krok ma `id` (`a-z0-9_`), `type`, `title` (80 znaków; bez niego aplikacja nazywa typ), `text` (3000; akapity, listy, `**pogrubienie**`, linki https) i `l10n` (`title`, `text`, `label` na język); do **12 kroków**. Strona pokazuje ponumerowane kroki z *Wstecz* i *Dalej*; ostatni krok kończy się *Zakończ*, a wtyczka liczy się wtedy jako **skonfigurowana** (przycisk *Skonfiguruj* jej kafelka znika). Krok, który nie pasuje do swojego typu, jest odrzucany przy odczycie pakietu.

| `type` | Co widzi człowiek / co się dzieje | Pola |
|---|---|---|
| `text` | tylko tekst | - |
| `requirements` | lista tego, co musi być; **nic za tym krokiem się nie otwiera, dopóki wszystko nie jest spełnione** | `requires` (`external_https`, `vehicle_vin`: sprawdza aplikacja), `filled` (ustawienia, które potrzebują wartości) |
| `form` | wymienione ustawienia jako pola (nazwa użytkownika i hasło to po prostu ustawienia typu `text` / `password`); *Dalej* je zapisuje | `settings` |
| `check` | pola (opcjonalnie), potem główny przycisk: **aplikacja pyta usługę wtyczki**, żeby je sprawdziła | `action`, `settings`, `label`, `inputs` |
| `token` | *Utwórz nowy token* (pokazywany raz; stary staje się nieważny) – token to **jedna opcja, nie przymus** | - |
| `files` | `bundles` wtyczki i jej plik połączenia, jak krok 3 stałego przewodnika | `bundles`, `connection_file` |
| `page` | przycisk, który otwiera stronę `kind: "frame"` wtyczki (zaprojektowaną dowolnie: dokumentacja, własny kreator ...) | `page` |
| `oauth` | **zaloguj się kontem** u dostawcy (OAuth 2.0): aplikacja robi cały taniec i zachowuje tokeny | `oauth`, `label` |
| `download` | główny przycisk: **usługa tworzy plik** (ZIP zrobiony dokładnie dla danych tej osoby), a osoba go pobiera | `action`, `settings`, `label` |

**`check`** – `POST <action>` (ścieżka własnej usługi wtyczki, która **nie** jest publiczna, ta sama reguła co dla `capabilities`) z `{"vehicle": 3, "step": "login", "language": "en", "values": {"user": "max", "password": "..."}, "settings": {...all settings, with what was just typed...}}` i nagłówkami tożsamości. Usługa odpowiada w ciągu 10 sekund: **2xx** (albo `{"ok": true}`) = w porządku, wszystko inne albo `{"ok": false, "message": "Wrong password."}` = osoba zostaje na kroku i czyta `message` (najwyżej 200 znaków). **Nic, co osoba wpisała, nie jest zapisywane, gdy sprawdzenie się nie powiedzie.** Przy sukcesie wpisane ustawienia są zapisywane (hasła zapieczętowane), a odpowiedź może nieść `"settings": {"status": "Connected", "token": "..."}`: klucze, które usługa może zapisać sama (`service_writable` / `value`, patrz wyżej), są zapisywane – odrzucony klucz liczy się jako nieudane sprawdzenie. `message` sukcesu jest pokazywany w następnym kroku („Zalogowano jako Max.”).

**`oauth` – logowanie kontem.** Dla dostawcy, który loguje ludzi przez OAuth 2.0 (kod autoryzacji, z PKCE): osoba loguje się na własnej stronie dostawcy, **a Car Assistant robi wszystko inne** – zachowuje tokeny (zapieczętowane na serwerze), wymienia kod, odnawia token dostępu, zanim się skończy, i podaje twojej usłudze aktualny. Twoja usługa nigdy nie widzi hasła, kodu ani tokenu odświeżania.
```json
{ "id": "connect", "type": "oauth", "title": "Log in with your account", "label": "Log in at Example",
  "oauth": {
    "authorize_url": "https://login.example.com/oauth/authorize",
    "token_url": "https://login.example.com/oauth/token",
    "scopes": ["offline_access", "vehicle:read"],
    "client_id_setting": "client_id", "client_secret_setting": "client_secret",
    "redirect": "paste", "redirect_uri": "https://localhost/callback" } }
```
| Klucz `oauth` | Znaczenie |
|---|---|
| `authorize_url`, `token_url` | adresy dostawcy: **https**, nazwa hosta (żadnego numeru IP, żadnego `localhost`, żadnego logowania w środku), najwyżej 300 znaków. Aplikacja rozmawia z `token_url` sama – i z niczym innym |
| `client_id` **albo** `client_id_setting` | id aplikacji u dostawcy: stałe, albo klucz ustawienia `text`, które wypełnia osoba (ludzie rejestrują własną aplikację u dostawcy) |
| `client_secret_setting` | opcjonalnie: klucz ustawienia `password`, które trzyma sekret klienta |
| `client_auth` | `post` (domyślnie: w treści) albo `basic` (HTTP Basic) |
| `scopes` | do 20 słów zakresu |
| `pkce` | `true` (domyślnie): żądanie niesie wyzwanie PKCE (S256) |
| `grant` | `code` (domyślnie: przeglądarka wraca) albo `device` (osoba wpisuje kod u dostawcy: `device_url` zamiast `authorize_url`) |
| `redirect` | `paste` (domyślnie) albo `app` – jak wraca przeglądarka, patrz niżej |
| `redirect_uri` | z `paste`: adres, na który dostawca odsyła osobę (musi być zarejestrowany u dostawcy); https albo na `localhost` |
| `extra` | do 5 dalszych parametrów adresu logowania (`{"audience": "car"}`); tych, które aplikacja ustawia sama, nie można nadpisać |

Co robi osoba: *Zaloguj się w Example* zaczyna logowanie; strona pokazuje potem link, który otwiera logowanie dostawcy **w nowej karcie** (strona logowania nie może żyć wewnątrz ramki Home Assistant). Z `redirect: "paste"` przeglądarka kończy na `redirect_uri` (zwykle strona błędu): osoba kopiuje **cały adres** z paska adresu i wkleja go w pole – *Zakończ logowanie* robi resztę. Z `redirect: "app"` dostawca wysyła przeglądarkę na `<https address of the app>/oauth/callback` (zarejestruj dokładnie to u dostawcy; krok to pokazuje): nowa karta mówi *Zalogowano*, a pierwsza strona idzie dalej sama. To wymaga adresu https w *Ustawienia → System*; dodaj przed tym krok `requirements` z `external_https`. Krok **nie jest przepuszczany**, dopóki nie ma logowania; logowanie, które wygasło, pokazuje *Zaloguj się ponownie* na kroku i na kafelku wtyczki.

Co robi twoja usługa:
```python
api = ca.Api()  # the helper library: docs/examples/sdk
cars = ca.Http().get("https://api.example.com/cars", headers=api.bearer()).json()
```
`GET /api/v1/vehicles/<id>/connection` (``api.connection()`` w bibliotece) odpowiada `{"ok": true, "access_token": "...", "token_type": "Bearer", "scope": "...", "expires_at": "...", "expires_in": 3412}` – aplikacja odnawia token najpierw, gdy kończy się w ciągu minuty, więc pytaj, kiedy tylko go potrzebujesz. `?renew=1` mówi, że dostawca odrzucił token, który miałeś (najwyżej co 30 sekund). Błędy: `404 not_connected` (nikt się nie zalogował), `409 login_required` (osoba musi zalogować się ponownie – poczekaj, nie nalegaj), `502 provider_unreachable` (spróbuj później), `404 no_step` / `422 no_step` (wtyczka nie ma takiego kroku; `?step=<id>` nazywa jeden, gdy jest kilka).

**Dostawca bez adresu, na który można wrócić: `"grant": "device"`.** Niektórzy dostawcy (telewizory, samochody, narzędzia wiersza poleceń) logują **kodem, który osoba wpisuje u dostawcy na innym ekranie** (RFC 8628, „device code”). Podaj `device_url` i `token_url` zamiast `authorize_url`; żaden `redirect` ani `redirect_uri` nie jest potrzebny, a działa to za Home Assistant bez adresu https. Strona pokazuje kod i link do strony dostawcy (tej, którą nazywa dostawca, zwykłe https); pyta dostawcę **raz**, ilekroć jest wczytywana i pauza dostawcy się skończyła (`interval`, dłuższa po `slow_down`), i idzie dalej sama, gdy kod został wpisany. Jeśli osoba odmówi albo kod się skończy (dostawca mówi, jak długo liczy, najwyżej 30 minut), logowanie jest zakończone, a krok oferuje nowe. Po zalogowaniu wszystko jest jak przy drugim rodzaju zgody: tokeny są zachowywane i odnawiane przez aplikację, a wtyczka o nie prosi.

**Kilka samochodów, jedno konto.** Samochody tego samego konta potrzebują jednego logowania, nie jednego każdy: w kroku drugiego samochodu strona oferuje *Użyj logowania z <pierwszy samochód>* – tylko logowania tej samej wtyczki, tego samego kroku i tej samej aplikacji u dostawcy (to samo id klienta i adres tokenu), i tylko takiego, które jeszcze jest dobre. Obie instalacje używają wtedy JEDNEGO połączenia: tokeny są odnawiane raz, wygasłe logowanie pokazuje się na obu. Ustawienia, dane i token wtyczki zostają dla każdego samochodu osobno. *Przestań używać wspólnego logowania* je puszcza (drugi samochód je zachowuje). Kopia zapasowa przywraca wspólne logowanie jako osobne logowania.

Jak jest to zabezpieczone: żądanie logowania niesie losowy `state`, który jest dobry przez dziesięć minut i raz oraz należy do jednej instalacji i jednego kroku – strona pod `/oauth/callback` i wklejony adres oba go potrzebują; weryfikator PKCE jest nim zapieczętowany; żądanie tokenu idzie tylko do `token_url`, tylko przez https, tylko na adres publiczny, nigdy nie podąża za przekierowaniem, bierze najwyżej 64 kB i 15 sekund; tokeny są zapieczętowane na serwerze, nie występują w żadnym dzienniku ani kopii zapasowej bez hasła (z hasłem podróżują w zapieczętowanym bloku, patrz [backup.md](backup.pl.md)), a token odświeżania nigdy nie opuszcza aplikacji. **Zainstalowanie pakietu, który loguje, oznacza zaufanie mu z tym logowaniem:** krok i strona pakietu nazywają dwa hosty – ten, w którym osoba się loguje, i ten, z którym wymieniane są tokeny.

**Jednorazowe wpisy i pytania (`inputs`, `ask`).** Niektóre logowania potrzebują czegoś, co nie jest ustawieniem: kodu z SMS-a, e-maila albo aplikacji uwierzytelniającej. Krok `check` może wymienić `inputs` – pola tylko dla TEGO sprawdzenia:
```json
{ "id": "login", "type": "check", "action": "/priv/login", "settings": ["user", "password"],
  "inputs": [ { "key": "code", "label": "Code from the SMS", "type": "text", "required": true, "ask": true } ] }
```
Wpis jest typowany jak ustawienie (`text`, `password`, `number`, `email`, `url`; `label`, `help`, `placeholder`, `required`, `l10n`; do 6 na krok; jego klucz nigdy nie jest kluczem ustawienia) i trafia do usługi **wewnątrz `values` sprawdzenia** – i **nigdzie indziej**: nigdy nie jest zapisywany, nigdy wpisywany do `settings.json`, nigdy w kopii zapasowej ani dzienniku i nie ma go w `settings` żądania. Z `"ask": true` pole **nie ma go na stronie**, dopóki usługa o nie nie poprosi: odpowiada na pierwsze sprawdzenie `{"ok": false, "ask": ["code"], "message": "A code was sent by SMS."}` – krok wraca (to pytanie, nie błąd) z polem `code` i komunikatem, a osoba wpisuje kod i naciska główny przycisk jeszcze raz. Drugie żądanie niesie `user`, `password` i `code`; usługa trzyma to, czego potrzebuje, między dwoma wywołaniami (numer wyzwania: `State` [biblioteki pomocniczej](start-here.pl.md) jest do tego stworzony). Hasła wpisane w kroku są w tym czasie trzymane **w pamięci aplikacji** przez dziesięć minut, żeby trzeba było wpisać tylko kod; nic z tego nie jest zapisywane. `ask` może nazywać tylko wpisy tego kroku z `"ask": true`; wszystko inne jest ignorowane. Zły kod: odpowiedz `{"ok": false, "message": "Wrong code."}` – pole zostaje.

**`download`** – to samo żądanie; usługa odpowiada **plikiem**: najwyżej **8 MB**, 30 sekund; `Content-Type` `application/zip`, `application/octet-stream`, `text/plain`, `text/csv` albo `application/json` (wszystko inne jest wydawane jako `application/octet-stream` – nigdy jako strona), nazwa w `Content-Disposition` (oczyszczona do liter, cyfr, `.`, `_`, `-`). Odpowiedź z błędem (`{"ok": false, "message": "..."}`) jest pokazywana w kroku. Ponieważ usługa buduje plik, może on zawierać wszystko, co osoba wpisała – i token, który trzyma sama usługa. Aplikacja niczego z tego nie zapisuje.

Oba typy potrzebują **działającej, zatwierdzonej** usługi; krok mówi o tym, gdy jej nie ma. Hasło wpisane w kroku jest wysyłane tylko do własnej usługi wtyczki (która i tak czyta te same ustawienia). Token kroku `token` wędruje z kroku do kroku tylko wewnątrz strony (nigdy nie jest zapisywany), dokładnie jak w stałym przewodniku.

## Wtyczki z usługą
Niektóre wtyczki potrzebują własnego programu, na przykład do udostępniania stron albo danych urządzeniu w samochodzie. Mogą go przynieść jako **usługę**. Działa **wewnątrz tego dodatku** (nigdy w drugim kontenerze): instalujesz wtyczkę i to wszystko.

**To obcy kod.** Zatwierdzaj usługę tylko ze źródła, któremu ufasz, i najpierw przeczytaj, co robi. Aplikacja chroni cię tak, jak potrafi:

- Musi pochodzić ze **źródła**, nigdy z przesłanego pliku. Indeks źródła podaje **sha256** `package.zip`; plik, który się nie zgadza, nie jest rozpakowywany.
- Pakiet jest **czytelny**: tylko pliki tekstowe (`.py`, `.json`, `.md`, ...) i zwykłe obrazy. Żadnych plików binarnych, żadnego skompilowanego kodu, żadnych linków. Folder leży otwarty na GitHubie; strona zatwierdzenia wymienia każdy plik.
- Nic nie działa, zanim **administrator tego nie zatwierdzi** na stronie, która pokazuje źródło, sumę kontrolną, program, potrzebne mu pakiety Pythona, adresy, na których odpowiada, i ustawienia, które otrzymuje. Pakiet, który zezwoliłeś zainstalować, zostaje dozwolony, gdy **naciśniesz *Aktualizuj***: nowy opis jest zatwierdzany tym kliknięciem (strona nadal go pokazuje). Nic nie aktualizuje się samo, a pakiet, którego nigdy nie zatwierdziłeś, po aktualizacji nadal pozostaje niezatwierdzony. Cofnięcie zatwierdzenia go zatrzymuje.
- Działa jako **własny proces** we **własnym środowisku wirtualnym**, jako **własny nieuprzywilejowany użytkownik** (gdy dodatek działa jako root), z limitami pamięci (768 MB), otwartych plików i procesów. Może zapisywać tylko do własnego folderu `/data/plugins/<id>/<car>/`.
- Jego środowisko zawiera tylko to, co wymieniono poniżej – **nigdy** tokenu Home Assistant (Supervisor) i nigdy bazy danych. Baza danych i wszystkie inne dane aplikacji są dla niego zamknięte.
- Dociera do aplikacji tylko przez zwykłe [API wtyczek](api.pl.md) z własnym tokenem.
- Jego wyjście jest zachowywane tylko wtedy, gdy **debugowanie** jest włączone dla samochodu (strona *Dzienniki* wtyczki).
- *Uruchom / Zatrzymaj* na karcie wtyczki uruchamia i zatrzymuje ją; awaria restartuje ją z rosnącą pauzą (5 s ... 2 min). Usunięcie wtyczki zatrzymuje ją i usuwa jej folder danych, jej środowisko i – gdy żaden inny samochód nie używa pakietu – jej kod.

Pakiety Pythona, których potrzebuje (`requirements`), są instalowane **raz, gdy zatwierdzasz**, z indeksu pakietów Pythona (jedyny moment, gdy to idzie online; tylko gotowe koła, nic nie jest budowane). Pakiet nie może nieść własnych kół ani plików binarnych.

### Pakiet
W źródle: **czytelny folder** `plugins/<id>/` z `plugin.json` i plikami usługi oraz zbudowany z niego `package.zip` i `sha256` tego zipa w `plugins/index.json`:
```
plugins/echo-service/plugin.json
plugins/echo-service/service/main.py
plugins/echo-service/package.zip      <- built by tools/build_plugin_package.py
plugins/index.json                    <- {"packages": [{"id": "echo-service", ..., "sha256": "..."}]}
```
`tools/build_plugin_package.py <source folder> <id>` buduje zip za każdym razem tak samo i wpisuje sumę kontrolną do indeksu. Działający przykład jest w [`docs/examples/echo-service/`](https://github.com/Matze89x/ha-car-assistant/tree/main/docs/examples/echo-service).

`plugin.json` dostaje opcjonalną `service`:
```
"service": {
  "entry": "service/main.py",
  "python": ">=3.9",
  "requirements": ["fastapi", "uvicorn"],
  "routes": [{"prefix": "/svc/", "public": true}],
  "env": {"GREETING": "{greeting}"}
}
```

- `files` – opcjonalne, `"read"` = usługa może **czytać** pliki swojego pakietu (`CA_FILES_DIR`, patrz *Pliki* powyżej); wszystko inne odrzuca pakiet.
- `token` – opcjonalne, `false` = ta usługa **nie ma tokenu** i API wtyczek (patrz *Usługa bez tokenu* poniżej); `true` jest wartością domyślną i można je pominąć. Cokolwiek poza tak / nie odrzuca pakiet.
- `entry` – program (plik `.py` pakietu). `python` – najniższa wersja Pythona (`>=3.x`). `requirements` – nazwy z opcjonalnymi wersjami, najwyżej 30; żadnych linków, żadnych opcji.
- `routes` – adresy, na których usługa odpowiada **pod adresem tej aplikacji** (`https://<your address>/svc/...`). `public: true` = osiągalny **bez logowania** (samochód żadnego nie wysyła); `false` = tylko z Home Assistant. Prefiks zaczyna się i kończy `/`, nie może obejmować strony aplikacji (`/api/`, `/v/`, `/static/`, ...) i nie może nakładać się na prefiks innej wtyczki. Sprawdzenie jest robione ponownie przy każdym starcie usługi: strona, którą zajmie późniejsza wersja aplikacji, nigdy nie jest przesłaniana przez usługę – wygrywa aplikacja, a ścieżka po prostu nie jest przekazywana dalej. Aplikacja przekazuje żądanie **bez zmian** (metoda, zapytanie, nagłówki, treść – także pustą bez długości i `multipart/*` – oraz status i typ zawartości odpowiedzi), poza ciasteczkami i autoryzacją, które nigdy nie przechodzą. Limity: żądanie 8 MB, odpowiedź 16 MB, 30 s.
- `routes[].token_header` – opcjonalne, tylko na ścieżce `public: true`: nazwa nagłówka (`X-My-Token`, litery, cyfry i `-`; nie `Authorization`, `Cookie`, `Content-*`, `X-CA-*` i tym podobne). Aplikacja sprawdza wtedy ten nagłówek względem **tokenu wtyczki** *zanim* usługa cokolwiek zobaczy, i sama odpowiada `401`, gdy go brakuje albo jest błędny (porównywane według odcisku, w stałym czasie; wtyczka bez tokenu nic nie przepuszcza). Sprawdzenie używa tylko odcisku tokenu; usługa nadal dostaje nagłówek bez zmian i może sprawdzić go jeszcze raz. Liczy się tylko nagłówek, który nazwiesz (nie `Authorization`: ten nigdy nie przechodzi). Strona zatwierdzenia pokazuje *tylko z tokenem wtyczki w nagłówku X-My-Token* obok ścieżki. Manifest z `token_header`, którego nie da się użyć (ścieżka niepubliczna, zakazana albo źle zbudowana nazwa), jest odrzucany przy odczycie – zabezpieczenie po cichu odrzucone zostawiłoby ścieżkę otwartą. Starsze wersje aplikacji ignorują klucz, więc zachowaj też własne sprawdzenie w usłudze. Używaj tego dla żądań samochodu, który nie ma logowania i nie może wysłać `Authorization`. Wtyczka może zadeklarować kilka ścieżek publicznych, niektóre z `token_header`, a niektóre bez (na przykład `/webradio/` z nim i `/webradio-open/` albo ścieżka sprawdzenia stanu bez niego); gdy prefiksy leżą jeden w drugim, decyduje najdłuższy. Aplikacja notuje odrzucone żądania w dzienniku wtyczki jako jedno ostrzeżenie na minutę, z liczbą odrzuceń od ostatniej linii (nic o nadawcy, żadnej wartości); przy włączonym debugowaniu każde jest też w widoku ruchu. Nie dodaje żadnej pauzy przy powtarzanych niepowodzeniach: token ma 256 bitów, więc zgadywanie go jest beznadziejne.
- `downloads` (klucz `plugin.json`, nie `service`) – pliki, które oferuje usługa: `[{"label": "Data package", "path": "/svc/pack.zip", "note": "..."}]`, najwyżej 10; ścieżka musi leżeć pod jedną ze ścieżek `routes`. `place` to `tile` (domyślnie: przycisk na kafelku wtyczki pod *Zarządzaj*, tylko gdy wtyczka działa; ogranicz do jednego lub dwóch – na przykład dziennik samochodu) albo `settings` (przycisk w karcie *Pliki dla samochodu* zakładki *Ogólne* strony ustawień); na stronie informacyjnej nie ma żadnego. `icon` (opcjonalne, jeden z symboli aplikacji z [icons.md](icons.pl.md)) to symbol przycisku – na kafelku, gdzie stoją tylko symbole, odróżnia dwa pobrania; bez niego albo z nieznaną nazwą jest to strzałka w dół. `when` (patrz *Warunki*) mówi, kiedy przycisk się pokazuje. `l10n` przynosi `label` i `note` w innych językach (`{"de": {"label": "Datenpaket"}}`); brakujące tłumaczenie pokazuje oryginał. Plik połączenia, pliki i pakiety danych wydaje przewodnik konfiguracji i karta *Pliki dla samochodu*; usługa serwuje plik (binarny, `Content-Disposition` przechodzi, najwyżej 16 MB). Ścieżka publiczna jest otwarta dla każdego, niepubliczna tylko z Home Assistant albo dla zalogowanej osoby.
- `connects` – opcjonalne: hosty, z którymi usługa mówi, że rozmawia (`api.example.com`, `*.cloud.example.org`, najwyżej 10), pokazywane na stronie zatwierdzenia. To oświadczenie dla osoby, która zatwierdza; aplikacja nie blokuje innych adresów. Zmiana wymaga nowego zatwierdzenia.
- `env` – dodatkowe zmienne środowiskowe; `{key}` staje się wartością tego ustawienia wtyczki. Nazwy zaczynające się od `CA_`, `PYTHON`, `LD_` i kilka nazw systemowych są niedozwolone.

### Obserwowanie, co się dzieje
Dwie rzeczy są widoczne na stronie *Dzienniki* każdej wtyczki (*Informacje* na jej kafelku, sekcja *Dziennik*):

- **Co dodatek robi z usługą** (instalacja, błędy pip, start, stop, awaria z kodem wyjścia i pauzą przed następnym startem, zatwierdzenie) – zawsze, niezależnie od debugowania. Po awarii ostatnie linie wyjścia są dodawane, gdy debugowanie jest włączone.
- **Ruch**, tylko gdy debugowanie jest włączone: każde wywołanie API wtyczek przez wtyczkę i każde żądanie z zewnątrz na ścieżce jej usługi, z czasem, statusem, adresem, rozmiarem, czasem trwania i **nazwami** pól (nigdy ich wartościami). Jej wyjście i twoje własne linie `print` są zachowywane jako linie dziennika, gdy debugowanie jest włączone.

### Dzienniki i przycisk debugowania wtyczki
Każdy kafelek pod *Zarządzaj* (także zatrzymany) ma przycisk **Dzienniki**, a ustawienia każdej wtyczki (zakładka *Ogólne*, stała dla wszystkich) mają kartę **Dziennik**:

- **Dzienniki** otwierają własną stronę wtyczki (`/v/<car>/integrations/<id>/logs`): tylko JEJ linie dziennika – *Wszystkie* albo tylko *Problemy* (ostrzeżenia i błędy, z ich liczbą) –, to, co dodatek zrobił z jej usługą, i ruch (złożony), z *Wyczyść* i *Pobierz jako tekst* (`logs.txt`, ostatnie 1000 linii, do czytania offline albo wysłania razem ze zgłoszeniem błędu). To miejsce, w którym patrzy się najpierw, gdy coś nie działa.
- **Dziennik** (ustawienia, zakładka *Ogólne*) włącza więcej szczegółów **tylko dla tej wtyczki**, na **1, 3 albo 7 dni** liczone od chwili włączenia: dopóki jest włączony, wtyczka jest o tym informowana (`control.debug` ma wartość `true`, więc wysyła swoje linie dziennika), jej wywołania są notowane w widoku ruchu, a wyjście jej usługi jest zachowywane. Gdy czas się skończy, przełącznik wyłącza się sam; wybranie innego czasu uruchamia go ponownie; usunięcie albo ponowne zainstalowanie wtyczki też go wyłącza. Przełącznik dla całego samochodu na stronie *Debugowanie i dziennik* robi to samo dla każdej wtyczki samochodu.

Dzienniki są zachowywane przez 7 dni i najwyżej stałą liczbę linii na wtyczkę – **każda wtyczka ma własny dziennik**: jej linie, jej obserwowane wywołania i to, czego użyła, należą tylko do niej, są dla niej samej przycinane i nigdy nie wypychają linii innej wtyczki; starsze linie są usuwane same. Usunięcie wtyczki usuwa jej linie, jej wywołania i historię jej mapy połączeń – i nic z żadnej innej wtyczki.

### Co dostaje usługa
**Token:** wtyczka z usługą i **bez** `connection_file` dostaje od dodatku własny token (`CA_API_TOKEN`). Wtyczka z usługą **i** z `connection_file` ma **jeden** token: jest pokazywany raz przy konfiguracji (dla pliku, którego potrzebuje samochód; *Mam już token* i *Nowy token* działają jak dla każdej wtyczki), a ten sam token jest dawany usłudze – nowy token dociera do usługi sam i ją restartuje.

Zmienne środowiskowe: `CA_PORT` (nasłuchuj na `127.0.0.1:<port>`), `CA_API_URL` i `CA_API_TOKEN` (API wtyczek i własny token), `CA_VEHICLE_ID`, `CA_DATA_DIR` (jej folder; leży tam `settings.json` z ustawieniami wtyczki, przepisywany, gdy zapisujesz ustawienia – usługa jest wtedy restartowana). Nic więcej z aplikacji.

### Strona usługi jako osobna strona (`kind: "frame"`)
Pakiet z usługą może pokazać stronę własnej usługi jako **osobną stronę** – całe narzędzie z własnym kodem. Działa to dla **integracji** z usługą (zwykły przypadek narzędzia, takiego jak edytor: bez tokenu, bez `CA_API_URL` / `CA_API_TOKEN`, bez API wtyczek – tylko `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` i jej ustawienia) i dla wtyczki z usługą. Usługa potrzebuje w obu przypadkach tego samego zatwierdzenia.

```json
"pages": [{ "id": "editor", "kind": "frame", "title": "Editor", "route": "/ext/editor/", "icon": "settings",
            "l10n": { "de": { "title": "Editor" } } }]
```

- `route` musi leżeć pod **niepublicznym** prefiksem `routes` usługi tego samego pakietu (`public: false`); każdy inny adres jest odrzucany przy odczycie pakietu. Bez usługi nie ma strony ramki.
- Z `"nav": true` (domyślnie) pakiet ma swój wpis w *Więcej* każdego samochodu, na którym jest zainstalowany (pod *Integracje* albo *Wtyczki*, według jego `kind`) **i jego usługa działa**. Zatrzymany = wpis i strona znikają. Wpis otwiera `route`.
- **Która strona otwiera się pierwsza:** *Otwórz* na kafelku pakietu otwiera **pierwszą stronę** `pages` (`pages[0]`); to obietnica, umieść stronę, która ma otwierać się pierwsza, na górze listy.
- **Żadnego iframe, żadnej nawigacji aplikacji:** strona usługi to całe okno. Car Assistant tylko stawia **nagłówek** na górze HTML-a, który wysyła usługa: przycisk wstecz (do *Więcej* samochodu), nazwę pakietu i, po prawej, jego `version`. Nagłówek to zwykły HTML plus arkusz stylów, bez skryptu, jego zmienne mają ograniczony zasięg, więc nigdy nie dotykają twojej strony; nie jest przypięty – przewija się razem ze stroną. Jest dodawany tylko wtedy, gdy strona jest otwierana jako strona (nawigacja), nie przy `fetch`, `iframe` ani odpowiedzi, która nie jest HTML-em. Twoja strona powinna być zwykłym dokumentem HTML z `<body>`. Zawartość twojej strony jest twoja, także jej własne `Content-Security-Policy`.
- **Zatwierdzenie:** strona zatwierdzenia mówi *Ten pakiet pokazuje własną stronę, z własnym kodem, wewnątrz aplikacji.* `route` jest częścią tego, co jest zatwierdzane; naciśnięta aktualizacja zachowuje zatwierdzenie.

**Co dostaje strona** (parametry w jej adresie): `lang` (np. `de`), `car` (id samochodu), `units` (`metric`, `us`, `uk`), `theme` (wygląd tego samochodu) i gotowe adresy, które już zawierają ścieżkę aplikacji – używaj ich tak, jak są: `css`, `kit` (wygląd, patrz niżej) i `tiles` (kafelki mapy).

**Co dostaje usługa** od proxy dla takiej ścieżki (nigdy ciasteczek aplikacji): `X-CA-Vehicle` (id samochodu, tylko jeśli samochód istnieje) i `X-CA-User` (id zalogowanej osoby – bez nazwy – albo `ha` wewnątrz Home Assistant). To, co wywołujący wyśle pod tymi nazwami, jest odrzucane. Żądanie, które **zmienia** coś (POST / PUT / PATCH / DELETE), musi nieść `X-Requested-With: frame`, inaczej proxy odpowiada `403` (ochrona przed obcymi stronami). Limity: treść żądania do **8 MB** (małe wczytywania działają), odpowiedź do **16 MB**, **30 sekund** na żądanie. Do strony docierają tylko zalogowane osoby, nigdy publiczność.

**Wygląd:** strona pasuje do wyglądu samochodu, jeśli podlinkuje to, co wydaje aplikacja:

- `css` = `/frame-theme.css?theme=<design>`: tylko zmienne wyglądu (`--accent`, `--bg`, `--ok`, wartości szkła, promienie ...) i `color-scheme` wybranego wyglądu, także twojego własnego pliku motywu. Obiecana lista jest w [umowie projektowej](design-contract.pl.md).
- `kit` = `/frame-kit.css?theme=<design>`: te zmienne **plus** mały zestaw (`.card`, `.grid`, pola, `button` / `.primary` / `.danger`, `.icon-btn`, `.chip`, `.badge`, tabele, czcionki i te same stałe klocki co aplikacja: etykieta sekcji `.label`, kafelek powiadomienia `.notice` z `.ok` / `.warn` / `.err`, pasek zakładek `.seg-tabs` i okrągły przełącznik symboli `.seg-icons`; własny symbol SVG wstaw przed tekstem; `.on` oznacza aktywną zakładkę) zbudowany tylko z nich. Użyj klas, a strona wygląda jak aplikacja w każdym wyglądzie. Body jest przezroczyste; nadaj stronie `html { background: var(--bg) }` sam (nagłówek ustawia tło dla `html`, twój własny styl wygrywa).

**Mapy:** aplikacja ma własny adres kafelków dla OpenStreetMap, `tiles` + `/{z}/{x}/{y}.png`, ten sam, którego używają mapa lokalizacji i mapy przejazdów: ten sam origin, tylko dla zalogowanych osób, z buforem, i tylko gdy osoba włączyła mapy (*Ustawienia → System*, domyślnie wyłączone – wtedy odpowiada `404`). Przynieś własny skrypt mapy (na przykład Leaflet) i wskaż tam jego warstwę kafelków; twoja strona nie wczytuje niczego z internetu.

**Reguła:** integracja może nieść usługę tylko dla własnej strony wewnątrz aplikacji (narzędzie w dodatku); żeby połączyć urządzenie albo samochód, zostaje wtyczką.

## Konektory bez kodu (`connector`)

Dla usługi internetowej, która odpowiada JSON-em, wtyczka **nie potrzebuje programu**: opisuje, skąd pochodzą wartości, a **sam Car Assistant** je pobiera i zapisuje to, co wybierze mapa – przez to samo przyjmowanie co API wtyczek (`POST /data`). To jedyny przypadek, w którym aplikacja sama rozmawia ze światem zewnętrznym, i tylko jako *opis*, który wykonuje pod ścisłymi limitami: nic z pakietu nie jest uruchamiane.

```json
{ "id": "example-cloud", "kind": "plugin", "name": "Example cloud", "version": "1",
  "settings": [ { "key": "token", "type": "password", "label": "Access token" },
                { "key": "car",   "type": "text",     "label": "Car id" } ],
  "connector": {
    "every": 300,
    "requests": [ { "id": "car", "url": "https://api.example.com/v1/cars/{setting.car}/status", "auth": "bearer:token" } ],
    "map": [
      { "field": "odometer_km",    "from": "car", "path": "data.odometer.km" },
      { "field": "fuel_level_pct", "from": "car", "path": "data.fuel.ratio", "scale": 100 },
      { "field": "charging",       "from": "car", "path": "data.charge.state", "values": { "CHARGING": true, "IDLE": false } },
      { "field": "position",       "from": "car", "lat": "data.pos.lat", "lon": "data.pos.lon" } ] } }
```

| Klucz | Znaczenie |
|---|---|
| `every` | sekundy między dwoma uruchomieniami: od 60 do 86400, domyślnie 300 |
| `requests` | do 5: `id`, `url`, opcjonalnie `headers` (do 5), `auth` |
| `url` | **https**, host **wypisany** (żadnego numeru IP); `{setting.key}` i `{vin}` mogą wypełniać ścieżkę i zapytanie – w cudzysłowie, więc nie mogą dodać ukośnika; nigdy hosta, nigdy ustawienia z hasłem |
| `headers` | nazwa i wartość (wartości mogą zawierać `{setting.key}`); nagłówki, które aplikacja ustawia sama (`Authorization`, `Host`, `Cookie` ...), są odrzucane |
| `auth` | `none` (domyślnie), `bearer:<setting>` (token), `basic:<user setting>:<password setting>`, `header:<Name>:<setting>` (klucz API) albo `oauth` – token dostępu z logowania kroku konfiguracji typu `oauth` (patrz wyżej): aplikacja go odnawia |
| `map` | do 40 wpisów: `field` (dowolne pole wartości [API wtyczek](api.pl.md): liczby, pola tak / nie, `odometer_km`, `locked`, `ignition`, `vin`, `measured_at`, `position`), `from` (id żądania), `path`, a opcjonalnie `scale` i `offset` (`value * scale + offset`) albo `values` (tekst odpowiedzi staje się `true` / `false`) |
| `path` | `data.fuel.ratio`, `items[0].value`: nazwy i indeksy `[n]`, nic więcej (żadnych obliczeń, żadnego wyszukiwania) |
| `position` | bierze ścieżki `lat` i `lon` zamiast `path` |

**Co robi aplikacja.** Co `every` sekund, dla każdego samochodu, na którym wtyczka jest włączona i skonfigurowana, pobiera żądania (tylko GET), wybiera wartości i zapisuje je jak dostawę API wtyczek – obowiązują te same sprawdzenia i limity (wartość poza zakresem jest odrzucana, przebieg tylko rośnie). Miejsce, którego brakuje w odpowiedzi, albo wartość, która nie pasuje, pomija **tylko to pole**; dziennik wtyczki mówi które. **Konektor, który zawodzi, zwalnia** (every, 2 × every, 4 × ... do godziny) i zapisuje w dzienniku wtyczki dlaczego – *usługa odpowiedziała 401*, *ustawienie token jest puste*, *logowanie wygasło – zaloguj się ponownie* – i *znowu działa*, gdy się podniesie; pięć niepowodzeń z rzędu to błąd. Pokazuje się na mapie połączeń jak każda wtyczka, która wysyła, a strona pakietu nazywa hosty **zanim** cokolwiek zostanie zainstalowane.

**Limity, które utrzymują bezpieczeństwo.** Tylko GET; tylko https; host jest w pakiecie (ustawienie nie może wysłać aplikacji gdzie indziej); tylko adres publiczny – sprawdzany przy każdym użyciu, więc nazwa, która później wskazuje do twojej sieci, jest odrzucana; żadne przekierowanie nie jest śledzone; najwyżej 256 kB i 15 sekund na odpowiedź; dane logowania trafiają tylko do nagłówków żądania, dla którego są nazwane; nic nie jest uruchamiane. Konektor służy do **odczytu**; polecenie do samochodu wymaga wtyczki z usługą i [przycisku](#polecenia-do-samochodu-command-na-przycisku).

**Nie do wszystkiego.** Usługa, która potrzebuje logowania ze stroną własną, sesji, podpisu albo kilku kroków z rzędu, to zadanie dla wtyczki z usługą ([start-here.md](start-here.pl.md)); logowanie OAuth działa dla obu.

## Encje Home Assistant (`bridge`) i zajmowanie interfejsów (`claims`)

Wtyczka bez usługi i bez konektora może nieść **`bridge`**: `{ "type": "home_assistant" }`. Jej strona ustawień oferuje wtedy każdy interfejs [API wtyczek](api.pl.md) jako miejsce do wyboru **encji Home Assistant** – dla każdego samochodu, przez administratora, z przeliczonymi jednostkami i zmianami docierającymi na żywo. Pakiet nie nazywa żadnej encji i niczego nie uruchamia; aplikacja czyta Home Assistant. `slots` / `groups` zawężają to, co jest oferowane, `every` to domyślny odstęp, a ustawienie z kluczem `every` jest pokazywane na stronie. Wszystko o tym, z przykładem: [home-assistant.md](home-assistant.pl.md).

**`claims`** to lista pól API wtyczek (`"claims": ["fuel_level_pct", "range_km"]`), które wtyczka bierze dla siebie na każdym samochodzie, na którym jest włączona: żadne inne źródło tego samochodu ich wtedy nie wypełnia (odpowiedź mówi `ignored (taken by <plugin>)`). Wtyczka, której pola trzyma już inna, jest zainstalowana, ale zostaje wyłączona, dopóki to nie zostanie rozstrzygnięte. Pakiet z `bridge` nie ma `claims`: bierze to, co wiąże osoba.

**Menu interfejsów (`type: "interfaces"`).** Wtyczka, która wypełnia tylko część interfejsów samochodu - jedne z wtyczki w gnieździe, inne z aplikacji Home Assistant - pozwala wybrać: `{"key": "take", "type": "interfaces", "label": "Co dostarcza", "offers": ["fuel_level_pct", "range_km", "odometer_km"]}`. Tylko to, co jest **zaznaczone, jest zajęte dla tej wtyczki** w tym samochodzie (jak przy `claims`); to, co nie jest zaznaczone, zostaje wolne dla każdej innej wtyczki i źródła. To, co **trzyma inna wtyczka samochodu**, jest pokazane jako **zablokowane** („Zajęte przez ..." - dotknięcie prowadzi do tej wtyczki, gdzie zwalnia się je przez odznaczenie); nie da się tego zaznaczyć, nawet ręcznie zrobionym żądaniem. **Przy nowej instalacji włączone jest wszystko, co wtyczka oferuje, oprócz tego, co jest już zajęte** (pakiet może zacząć od mniej: `"default": ["range_km"]`, lub od żadnych: `"default": []`); aktualizacja ani przywrócona wtyczka nigdy nic nie zajmuje sama. **Każda wtyczka, która podaje, co wysyła, dostaje to menu bez pytania** - pola mapy jej `connector` i `fields` jej `interfaces` z `"direction": "sends"` (nie to, co na stałe zajmuje `claims`) - jako ostatnie ustawienie, na osobnej karcie, jeśli ustawienia mają karty; to ustawienie `app_interfaces`. Usługa czyta wybrane nazwy w swoich ustawieniach (lista) i może wysyłać tylko je. To, co nie jest zaznaczone, nie jest zabronione, tylko niechronione: jest przyjmowane, dopóki nikt inny tego nie trzyma. Wtyczka z `bridge` wybiera encje na swojej stronie i zajmuje tylko je.

## Kafelek wtyczki i jego przyciski (`buttons`)
Każda wtyczka ma **kafelek** pod *Wtyczki → Zarządzaj* z JEDNĄ linią przycisków na dole, zawsze w tej kolejności:

| Przycisk | Co to jest |
|---|---|
| **Odinstaluj** (kosz, bez tekstu) | usuwa wtyczkę po potwierdzeniu (jej token jest unieważniany) |
| **Dzienniki** | własna strona dziennika wtyczki (patrz [Dzienniki i przycisk debugowania](#dzienniki-i-przycisk-debugowania-wtyczki)) |
| **Ustawienia** | strona ustawień wtyczki |
| *twoje własne przyciski* | do **trzech**, patrz niżej |
| *pobrania* | każdy wpis `downloads` (dziennik, pakiet danych), dopóki wtyczka działa, a jej usługa jest zatwierdzona |
| **główny przycisk** (po prawej, czerwony) | to, co ma być zrobione dalej: *Sprawdź i zatwierdź*, *Aktualizuj*, *Skonfiguruj* (dopóki wtyczka ma `setup`, który nie jest ukończony) albo *Otwórz* |

**Przed zatwierdzeniem usługi** nie jest oferowane nic, co jej potrzebuje: przyciski z `action` (wywołują usługę), przyciski, które otwierają stronę `frame` (serwuje ją usługa), i `downloads`. Przycisk, który otwiera krok konfiguracji albo stronę samej aplikacji, zostaje, tak samo jak droga do zatwierdzenia (*Sprawdź i zatwierdź*).

Kafelek decyduje według własnej szerokości, nie okna: dopóki jest miejsce, przyciski niosą swoje słowa, potem tylko swoje symbole (nazwa zostaje w `aria-label` / `title`), a przy dwóch albo więcej dodatkowych przyciskach (własne przyciski plus pobrania) na najmniejszym kafelku główny przycisk też staje się symbolem; długa nazwa głównego przycisku jest skracana przez „...”. Nic nigdy nie jest ucinane na krawędzi kafelka. Tylko wtyczka z **trzema albo więcej dodatkowymi przyciskami** zajmuje na telefonie drugą linię – zostań przy jednym lub dwóch pobraniach i używaj własnych przycisków do tego, co ważne.

**Twoje własne przyciski.** Pakiet może wymienić do trzech własnych przycisków (`buttons`). Przycisk albo **otwiera stronę** pakietu, albo **wyzwala działanie** swojej usługi i pokazuje odpowiedź:

```json
"pages": [{ "id": "docs", "kind": "frame", "title": "Documentation", "route": "/priv/docs/" }],
"buttons": [
  { "id": "docs", "label": "Documentation", "icon": "file-document-outline", "page": "docs" },
  { "id": "wake", "label": "Wake the car", "icon": "power", "action": "/priv/wake",
    "confirm": "Wake the car now?", "l10n": { "de": { "label": "Auto wecken", "confirm": "Auto jetzt wecken?" } } }
]
```

- `id` (`a-z0-9_-`, unikalne), `label` (do 40 znaków), `icon` (jeden z symboli aplikacji; nieznane nazwy pokazują okrągły symbol *play*) i **dokładnie jedno z**:
    - `page`: `id` strony `kind: "frame"` tego samego pakietu. Przycisk otwiera ją jak wpis *Otwórz* – strona jest **zaprojektowana dowolnie przez wtyczkę** (dokumentacja, formularz zbierający dane, widok czytający informacje z usługi, ...). Może używać zestawu wyglądu aplikacji (`kit`, patrz wyżej).
    - `action`: ścieżka własnej usługi wtyczki, która leży pod **niepublicznym** prefiksem `routes` (ta sama reguła co dla `capabilities`). Naciśnięcie wysyła `POST <action>` z `{"vehicle": <id>, "button": "<id>", "language": "en"}` i dwoma nagłówkami tożsamości (`X-CA-Vehicle`, `X-CA-User`) i pokazuje stronę wyniku: **2xx** (opcjonalnie `{"ok": true, "message": "text for the person"}`) = zrobione, wszystko inne albo `{"ok": false, "message": "why"}` = powód, wzięty z `message` / `error` (najwyżej 200 znaków). Usługa ma 10 sekund. Wtyczka, która nie działa albo nie jest zatwierdzona, nigdy nie jest wywoływana; strona wyniku to mówi.
- `confirm` (opcjonalne, tylko `action`): pytanie, które osoba musi najpierw potwierdzić.
- `l10n`: `label` i `confirm` na język.
- Przyciski są pokazywane, dopóki wtyczka jest włączona; naciskać je mogą tylko osoby, które mogą zarządzać pakietami. Przycisk, który nie pasuje do tych reguł, jest odrzucany przy odczycie pakietu (bez błędu), a więcej niż trzy jest odcinane – resztę umieść na jednej ze swoich stron, która może linkować gdziekolwiek. Przyciski, które są rzadko używane, mogą stać zamiast tego w zakładce *Ogólne* strony ustawień (`place`), a `when` decyduje, kiedy przycisk się pokazuje: patrz [Kiedy co się pokazuje i zakładka Ogólne](#kiedy-co-się-pokazuje-i-zakładka-ogólne).

Jak wszystko w interfejsie, jest to dodatek: pakiet bez `buttons` ma ten sam kafelek z *Odinstaluj*, *Dzienniki* i *Ustawienia*.

### Polecenia do samochodu (`command` na przycisku)

Przycisk z `action` może nieść `command` ze słownika, który zna aplikacja: `lock`, `unlock`, `climate_on`, `climate_off`, `charge_start`, `charge_stop`, `flash_lights`, `honk`, `open_trunk`, `close_windows`, `wake`, `scan` (odczytaj sterowniki w poszukiwaniu kodów usterek: wtyczka dostarcza raport przez `POST /scan`, patrz [api](api.pl.md); aplikacja odrzuca przycisk, gdy samochód mówi, że jego zapłon jest wyłączony), `clear_faults` (wyczyść pamięć błędów JEDNEGO sterownika, patrz niżej).
```json
{ "id": "unlock", "label": "Unlock", "action": "/priv/unlock", "command": "unlock", "timeout": 30 }
```
Aplikacja nie wie, JAK twoja usługa dociera do samochodu – dba tylko o to, żeby polecenie było **wysłane świadomie i dawało się prześledzić**:

- ścieżka usługi jest wywoływana z `{"vehicle": 3, "button": "unlock", "command": "unlock", "language": "en"}` (i nagłówkami tożsamości); odpowiada w ciągu `timeout` sekund (od 5 do 60, domyślnie 20 – samochód w chmurze może potrzebować się obudzić): **2xx** = wysłano, wszystko inne albo `{"ok": false, "message": "The car is asleep."}` = nie udało się, a osoba czyta komunikat;
- polecenia, których nie da się lekko cofnąć – `unlock`, `climate_on`, `open_trunk`, `clear_faults` – są **pytane przez serwer**: kafelek linkuje do strony z pytaniem, a polecenie działa tylko z formularza tej strony; żądanie, które pomija stronę, dostaje w odpowiedzi stronę, nie polecenie. Twój własny tekst `confirm` zastępuje pytanie aplikacji;
- **każde polecenie zostawia linię w dzienniku wtyczki** – *polecenie unlock od <osoba>: wysłano* (albo *nie udało się – <dlaczego>*), ostrzeżenie dla tych, o które najpierw zapytano, i dla każdego niepowodzenia – więc każdy widzi, kto co wysłał i kiedy;
- najwyżej **6 poleceń na minutę dla jednego samochodu**: przycisk naciskany w pętli nie staje się burzą w stronę samochodu;
- jak każdy przycisk, tylko dla osób, które mogą zarządzać, tylko dla działającej wtyczki, której usługa została zatwierdzona, i tylko dopóki jej `when` obowiązuje – więc przycisk *Zamknij* może się pokazywać tylko wtedy, gdy samochód jest otwarty.

Przycisk bez `command` jest zwykłym przyciskiem i nie jest pytany, ograniczany ani notowany. Nic tutaj nie pozwala wtyczce wysłać polecenia na własną rękę: zawsze jest to osoba naciskająca przycisk.

**`clear_faults` potrzebuje sterownika**, więc jego przycisk **nie jest na kafelku**: zakładka *Diagnostyka* strony Bezpieczeństwo oferuje *Wyczyść pamięć błędów* w oknie każdego sterownika, który ma kody usterek w wyniku rozpoczętej diagnostyki (nigdy dla starszego skanu) – dla osób, które mogą zarządzać, dopóki działająca wtyczka samochodu ma taki przycisk (pakiet, który go deklaruje, nie zajmuje miejsca przycisków kafelka). Zadeklaruj go jak każdy przycisk: `{ "id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults" }`. Aplikacja najpierw pyta, w **oknie ostrzeżenia**: pytanie, sterownik z kodami, które osoba widziała, i cztery krótkie wiersze o tym, co się stanie – a jego przycisk *Tak, wyczyść* działa dopiero po **trzech sekundach** (odliczanie w jego etykiecie); bez skryptów to samo pytanie jest stroną serwera. Serwer sprawdza sterownik jeszcze raz, gdy przychodzi odpowiedź – okno nie jest osobną ochroną. Potem wywołuje twoją ścieżkę z

```json
{"vehicle": 3, "button": "clear_faults", "command": "clear_faults", "language": "pl", "unit": "7E0", "expect": 2}
```

`unit` to identyfikator sterownika dokładnie taki, jak dostarczył go twój skan (`POST /scan`), `expect` to liczba kodów usterek, które osoba tam widziała. Dla sterownika, którego nie ma w najnowszym skanie, który nie ma w nim kodów albo ma teraz inną liczbę, aplikacja nic nie wysyła (osoba dostaje prośbę, by spojrzeć jeszcze raz). Jak `scan`, polecenie jest **odrzucane, gdy samochód mówi, że jego zapłon jest wyłączony**. Aplikacja tylko je zapisuje (*command clear_faults (7E0) by <osoba>: sent*, linia ostrzeżenia); **bezpieczeństwo zostaje we wtyczce**: odczytaj sterownik jeszcze raz przed czyszczeniem, odpowiedz `{"ok": false, "message": "..."}`, gdy `expect` nie zgadza się z tym, co sterownik zgłasza teraz, albo samochód nie jest w stanie do czyszczenia, i dostarcz następny skan przez `POST /scan`, żeby strona pokazała, co zostało (usterka, która nadal istnieje, wróci). Zakładka *Diagnostyka* czeka potem właśnie na ten skan (patrz zasada 2).

### Kody usterek: co wtyczka dostarcza i co może wyczyścić

Zasady dla wtyczki, która czyta sterowniki samochodu (szczegóły: [api](api.pl.md), *Skan diagnostyczny*; polecenie: wyżej):

1. **Najpierw sprawdź.** `GET /api/v1` wymienia `fault-catalog` i `clear-faults` w `features`; aplikacja bez nich nie zna polecenia. Podaj `min_app` dla pierwszego wydania, które je ma.
2. **Czytaj przy włączonym zapłonie, raz na skan.** (Duży przycisk *Rozpocznij diagnostykę* na zakładce *Diagnostyka* strony Bezpieczeństwo to twój przycisk z poleceniem `scan` - to samo wywołanie, ta sama odmowa przy wyłączonym zapłonie.) Zapytanie diagnostyczne budzi magistralę zaparkowanego samochodu i może rozładować jego akumulator: aplikacja odrzuca przycisk `scan`, gdy samochód mówi, że zapłon jest wyłączony, a wtyczka, która skanuje sama, trzyma się tej samej zasady. Jeden raport na skan przez `POST /scan`; `ts` to czas odczytu samochodu (to samo `ts` to ten sam skan). **Zakładka *Diagnostyka* czeka na twój skan:** gdy osoba naciśnie *Rozpocznij diagnostykę* (albo wyśle czyszczenie), a twoja ścieżka odpowie *wysłano*, aplikacja to zapamiętuje, a zakładka pokazuje kręcący się pierścień, aż skan zostanie zapisany **po tej chwili** – najwyżej dziesięć minut, potem mówi, że samochód nie odpowiedział, i znów oferuje przycisk. Dostarcz więc skan, gdy tylko sterowniki zostaną odczytane; liczy się to, że przyjdzie po zapytaniu (twój zegar może różnić się od zegara aplikacji). Skan, który przychodzi, gdy nikt nie pytał, jest zachowywany i wymieniony w historii zakładki, ale nie jest podawany jako wynik diagnostyki. **Możesz powiedzieć, jak daleko jesteś** (możliwość `scan-state`, opcjonalnie): gdy zakładka czeka, `POST /api/v1/vehicles/<id>/scan-state` (zobacz [API](api.pl.md)) mówi jej, że polecenie czeka tylko na następny kontakt samochodu (`waiting`, z sekundami, których oczekujesz: zakładka pokazuje zegar), że właśnie czytasz (`reading`, z krokiem i dotąd znalezionymi sterownikami) – albo że nic już nie przyjdzie (`no_contact`, `refused`, `aborted`, `cancelled`: zakładka od razu przestaje czekać i mówi dlaczego). *Rozpocznij diagnostykę* i *Powtórz diagnostykę* docierają do twojej ścieżki jako to samo żądanie, więc drugi przebieg znów zaczyna się od `waiting`. Bez tego słowa zakładka zachowuje się jak dotąd; sam skan nadal kończy oczekiwanie.
3. **Dostarcz KOMPLETNY skan.** Sterownik, który odpowiedział bez kodów, to `"codes": []` (czysty); ten, który nie odpowiedział, jest pominięty. Nigdy nie wysyłaj połowy skanu tak, jakby był cały: kody brakującego sterownika wyglądają na *zniknęły*, a gdy następny skan znów je ma, są **nowe** – osoba dostaje drugą wiadomość. Jeśli sterownik zawiedzie, spróbuj jeszcze raz albo nie wysyłaj skanu.
4. **Powiedz aplikacji, który to sterownik.** Obok `id` (małym drukiem obok nazwy) i `name` sterownik może nieść `info` - do dziesięciu krótkich danych, które wtyczka z niego odczytała; pasek sterownika je otwiera (*Dane urządzenia*). Aplikacja pokazuje te nazwy własnymi słowami, w tej kolejności: `model`, `part_number`, `software`, `hardware`, `odx`, `serial`, `coding`, `manufacturer`, `protocol`; każda inna nazwa jest pokazana tak, jak została zapisana. **Nazwij standardowy sterownik po angielsku** - `Engine`, `Transmission`, `Brakes`, `Airbag`, `Steering`, `Instruments`, `Climate`, `Body`, `Gateway`, `Battery`, `Charger`, `Infotainment`, `Parking`, `Lighting`, `Doors`, `Seats`, `Tyres`, `Driver assistance`, `Drive` (w dowolnej pisowni, zwykłe skróty jak `ECU` czy `ABS` także): aplikacja pokazuje go w języku strony z pasującym symbolem i mówi go w tym języku w wiadomości o nowej usterce. Każda inna nazwa jest pokazana tak, jak ją napisano.
5. **Powiedz, czym jest usterka.** `status` mówi aplikacji, czy usterka jest TERAZ: `permanent` (także `confirmed`, `active`) - potwierdzona, kontrolka może świecić -, `pending` - widziana, jeszcze niepotwierdzona -, `sporadic` (`intermittent`) - przychodzi i znika -, oraz `stored` (`history`, `inactive`) - sterownik **trzyma ją tylko w swojej pamięci**, usterki teraz nie ma. Wtyczka czytająca według usług OBD2 wysyła 03 jako `confirmed`, 07 jako `pending`, 0A jako `permanent`. Kod `stored` - i kod, który miał starszy skan, a najnowszy nie ma - **nie jest teraz usterką**: stoi w **archiwum** swojego sterownika (dzień, w którym był widziany ostatnio, jak często), nie liczy się na kafelku ani przy kropce zakładki i nie jest zgłaszany.
6. **Wyślij kod, nie katalog.** Kod tak, jak podał go samochód (`P0420-11` jest w porządku). Aplikacja sama objaśnia ogólne kody (tytuł, znaczenie, przyczyny, objawy, po angielsku i niemiecku); nie kopiuj takich tekstów do `text`. Używaj `text` tylko dla tego, co samochód mówi dodatkowo – rodzaj usterki, podstatus – i nigdy go nie wymyślaj. Kod producenta nie potrzebuje tekstu od ciebie; bez tekstu aplikacja pokazuje tylko kod i obszar.
7. **Czyszczenie: jeden sterownik, tylko gdy osoba tego chciała.** Wywołanie niesie `unit` i `expect` (patrz wyżej). **Odrzuć wywołanie bez nich** – aplikacja, która nie zna polecenia, pokazuje przycisk jako zwykły, bez pytania i bez sterownika. Nigdy nie czyść wszystkich sterowników, nigdy nie czyść sama (ani po skanie, ani według czasu).
8. **Sprawdź przed czyszczeniem.** Odczytaj sterownik jeszcze raz: jeśli zgłasza inną liczbę kodów niż `expect` albo samochód nie jest w stanie, który pozwala czyścić (silnik pracuje, jazda trwa ...), odpowiedz `{"ok": false, "message": "..."}` i nic nie czyść. Aplikacja nie widzi samochodu; to sprawdzenie jest twoje.
9. **Bądź uczciwa co do wyniku.** Czyszczenie kasuje kody i ich zapisy oraz uruchamia od nowa testy gotowości badania spalin; usterka, która nadal istnieje, wróci. Odpowiedz *wysłano* tylko wtedy, gdy sterownik to potwierdził, i **od razu dostarcz świeży skan**, żeby strona pokazała, co zostało. Krótką wiadomość w `language` wywołania czyta osoba.
10. **Własny dziennik prowadź krótko i bez danych prywatnych:** sterownik i liczba kodów, nie numer VIN ani pozycja.

Źródło, które zna tylko kod, może nadal wysyłać go jako komunikat pojazdu (`"warnings": {"P0420": "P0420"}`): komunikat, którego tekstem jest sam kod, dostaje tytuł z katalogu.

## Kiedy co się pokazuje i zakładka *Ogólne*

**`place`.** Przyciski (`buttons`) i pobrania usługi (`downloads`) domyślnie stoją na kafelku, a kafelek ma miejsce na JEDNĄ linię. To, co jest rzadko używane, należy zamiast tego do zakładki *Ogólne* strony ustawień: `"place": "settings"` (do **sześciu** przycisków; dla pobrań ten sam limit co dotąd). Wylogowanie, zmiana logowania, usunięcie danych, pełny eksport – żadne z nich nie zajmuje miejsca na kafelku.

**`when`.** Przycisk albo pobranie pokazuje się tylko wtedy, gdy jego warunek obowiązuje – na kafelku i na stronie ustawień. Warunek to JEDEN test albo lista do pięciu (wszystkie muszą obowiązywać):

| test | obowiązuje, gdy |
|---|---|
| `{"setup": "done"}` / `{"setup": "open"}` | konfiguracja jest zakończona (patrz niżej) / wciąż otwarta |
| `{"token": true}` / `{"token": false}` | wtyczka ma token / go nie ma |
| `{"key": "account", "set": true}` | ustawienie jest wypełnione (przełącznik: włączony); `"set": false` = puste (przełącznik: wyłączony) |
| `{"key": "mode", "equals": "eco"}` | ustawienie ma dokładnie tę wartość (przełącznik: `true` / `false`) |
| `{"key": "mode", "not": "eco"}` | ustawienie jest czymkolwiek poza tą wartością (puste się liczy) |
| `{"key": "mode", "in": ["eco", "sport"]}` / `{"key": "mode", "not_in": [...]}` | ustawienie jest jedną z tych wartości (do 12) / żadną z nich |
| `{"key": "features", "has": "map"}` | pole `map` w `multiselect` jest zaznaczone |
| `{"downloaded": true}` / `{"downloaded": "install.zip"}` | aplikacja wydała pakiet albo plik tej wtyczki dla tego samochodu (jakikolwiek albo ten); `false` = jeszcze żaden |

Testy ustawienia (`equals`, `not`, `in`, `not_in`, `has`, `set`) są te same co w `show_if` (patrz *Warunki* powyżej); istniejące formy są bez zmian. Car Assistant, który nie zna `not`, `in`, `not_in` ani `has`, odrzuca taki przycisk jak każde `when`, którego nie umie odczytać – wtyczka, która ma działać także tam, zostaje przy `equals` i `set`.

Typowo: *Wyloguj* z `"when": {"key": "account", "set": true}` i *Zaloguj* z `"set": false` – wtyczka robi z `account` pole `value` i zapisuje je po zalogowaniu (`PUT .../plugin-settings`). `when`, którego nie da się odczytać (nieznany klucz, zły kształt), sprawia, że aplikacja **odrzuca przycisk** – nigdy nie jest pokazywany zamiast niego. Ukryty przycisk akcji też nie jest uruchamiany (strona mówi, że nie jest teraz dostępny).

**Kiedy konfiguracja liczy się jako zakończona (`setup.done_when`).** Bez niego konfiguracja jest zakończona, gdy przewodnik albo przepływ się skończył. `done_when` to `when` (testy `token` i `key`, nie `setup`), który musi obowiązywać **dodatkowo**: `"done_when": [{"token": true}, {"key": "status", "equals": "connected"}]`. Dopóki konfiguracja nie jest zakończona, głównym przyciskiem kafelka jest konfiguracja (nazwana przez `setup.title`, na język w `setup.l10n`); gdy tylko jest zakończona, przycisk znika; gdy warunek później przestaje obowiązywać (logowanie zawodzi), wraca. `"settings_after": true` (tylko z `flow`) ukrywa przycisk *Ustawienia* kafelka, dopóki konfiguracja nie jest zakończona. `done_when`, którego nie da się odczytać, jest ignorowane: konfiguracja liczy się wtedy jako zakończona na końcu przewodnika, jak dotąd.

**Zakładka *Ogólne*.** Na stronie ustawień z zakładkami pierwsza zakładka ZAWSZE nazywa się *Ogólne* – `label`, który nadał jej pakiet, nie jest używany (jej `id` zostaje, link do niej nadal działa). Jest domem wszystkiego wokół ustawień, od góry do dołu: przewodnika konfiguracji, **Działań** (przycisków z `place: "settings"`, które pokazują się teraz), ustawień pierwszej zakładki, **Plików dla samochodu** (`files`, `bundles` i pobrań z `place: "settings"`), **Dziennika**, wpisu na pasku, okna **Token** (token połączenia, do odczytu dla administratorów, i *Nowy token*) i *Odinstaluj*. Bez zakładek to jedna strona z tymi samymi kartami: jedna strona dla kilku ustawień, zakładki, gdy jest ich dużo.

**Wersje plików.** Wpis `files` albo `bundles` może nieść `version` (to, co oferuje wtyczka; do 20 znaków: litery, cyfry, `.`, `_`, `+`, `-`) i `installed` (`key` ustawienia `value` – albo oznaczonego `service_writable` – w którym wtyczka zgłasza, co leży w samochodzie). Aplikacja pokazuje *Gotowe 1.4* i *W samochodzie 1.2* oraz znak: *Aktualizacja gotowa*, *Aktualne* albo *Samochód ma nowszą wersję*; liczby są porównywane jako liczby (1.10 jest nowsze niż 1.9); to, co stoi przed pierwszą cyfrą, nie ma znaczenia (`v8` = `V8` = `Build 7` to 8 / 7; `V1.23` = `1.23`). `version` może zawierać pojedyncze spacje (`Build 7`), do 20 znaków. Bez `installed` pokazywana jest tylko wersja. Wersja nie jest częścią tego, co zatwierdza administrator. Każdy plik zajmuje na karcie trzy linie: swój tytuł ze znakami obok (ten powyżej i, dla pakietu, który niesie plik połączenia, *Ustawienia zmieniły się od tego czasu – pobierz ponownie*, gdy ustawienia zmieniły się po ostatnim pobraniu), JEDNĄ linię faktów (nazwa, rozmiar, *Gotowe*, *W samochodzie* i **kiedy został ostatnio wydany**: *Ostatnio pobrano 3 · 24.11.2026 14:03*; dla wtyczki, która nie potrafi zgłosić, co leży w samochodzie, następna wersja jest porównywana z tym) i przycisk w prawym dolnym rogu: *Pobierz* za pierwszym razem, *Pobierz ponownie* potem. Suma kontrolna i wpisy pakietu danych są na stronie zatwierdzenia, nie na tej karcie. Pakiet danych z plikiem połączenia (`connection_file_to`) jest robiony od razu na karcie, gdy plik nie zawiera tokenu albo gdy aplikacja przechowuje token (przechowuje token każdej wtyczki, zaszyfrowany); w przeciwnym razie robi go przewodnik konfiguracji, a karta o tym mówi.

**Wtyczka bez tokenu.** Wtyczka bez usługi, której plik połączenia nie ma `{token}` (tylko ustawienia, nic tajnego) albo która mówi `"setup": {"token": false}`, nie ma tokenu: stały przewodnik pomija część tokenu (krok 2 to tylko ustawienia), żaden token nie jest tworzony, zakładka *Ogólne* nie pokazuje karty tokenu, a strona instalacji nie pokazuje wiersza tokenu. Usługa też ma token (ta flaga jest dla niej ignorowana) – chyba że pakiet mówi **`"service": {"token": false}`** (patrz *Usługa bez tokenu* poniżej). Dla takiej wtyczki `done_when` nie może testować tokenu; `{"downloaded": true}` mówi, że konfiguracja jest zakończona, gdy tylko pakiet został wydany.

**Usługa bez tokenu (`service.token: false`).** Wtyczka z usługą, która nigdy nie rozmawia z Car Assistant – niczego nie czyta z API wtyczek i niczego do niego nie wysyła (na przykład usługa, która tylko odpowiada własną stroną i plikami z samochodu) – mówi `"service": {"token": false}`. Wtedy: aplikacja **nie tworzy dla niej tokenu** (stary jest unieważniany, gdy pakiet z `token: false` jest instalowany albo aktualizowany), usługa **nie** dostaje `CA_API_URL` / `CA_API_TOKEN` (tylko `CA_PORT`, `CA_DATA_DIR`, `CA_VEHICLE_ID` i swoje ustawienia – jak integracja z usługą), zakładka *Ogólne* nie pokazuje karty tokenu, przewodnik nie ma kroku tokenu, a strona instalacji nie ma wiersza tokenu (*Nie potrzebuje tokenu*). Zostaje **wtyczką**: *Uruchom / Zatrzymaj*, przełącznik debugowania, zatwierdzenie usługi, ustawienia, pobrania i strony działają jak dotąd. To, co działa tylko z tokenem, jest **odrzucane przy odczycie pakietu**: plik połączenia z `{token}`, pakiet danych z `connection_file_to`, ścieżka publiczna z `token_header`, `tiles`, krok przepływu typu `token` i ustawienia, które usługa zapisuje sama (pola `value`, `service_writable`). `capabilities` pozostają możliwe (aplikacja wywołuje tam usługę). Flaga należy do tego, co zatwierdza administrator: nowa wersja, która ją dodaje albo usuwa, potrzebuje nowego zatwierdzenia.

**Przycisk, który otwiera krok przepływu.** `{"id": "login", "label": "Change the login", "step": "login", "place": "settings"}` otwiera krok `login` z `setup.flow` jeszcze raz – naturalny sposób zmiany logowania bez własnej strony. Id kroku, którego przepływ nie ma, odrzuca przycisk.

**Co strona instalacji mówi o pakiecie, który nic nie mówi.** `"interfaces": []` (jawnie pusta lista) oznacza: *nic nie wysyła do Car Assistant i nic z niego nie czyta*; strona to mówi (a dla wtyczki bez tokenu: *Nie potrzebuje tokenu*). Pakiet, który w ogóle nie ma klucza `interfaces`, nic nie mówi, a strona mówi właśnie to.

## Możliwości (`capabilities`): co wtyczka potrafi zrobić dla aplikacji

Pakiet z `service` może powiedzieć, że oprócz wysyłania danych potrafi coś zrobić dla **aplikacji**. Klucz jest opcjonalny; bez niego nic się nie zmienia. Dziś jest jedna możliwość, **`navigate`**: wtyczka przyjmuje cel i przekazuje go swojemu samochodowi.

```json
"capabilities": { "navigate": { "path": "/mycar/navigate", "label": "Send to my car" } }
```

- **`path`** to ścieżka własnej usługi wtyczki i musi leżeć pod ścieżką, która **nie** jest `public` (żeby nikt z zewnątrz nie mógł jej wywołać); w przeciwnym razie możliwość jest ignorowana. `label` (opcjonalnie, do 40 znaków) to nazwa na liście strony *Mapa*; bez niej używana jest nazwa pakietu.
- Strona **Mapa** wymienia **najpierw** każdą działającą wtyczkę samochodu, która oferuje `navigate`, przed usługami nawigacji, i jest ona wybrana na początku, chyba że wybrano usługę w *Ustawienia -> System -> Nawigacja*.
- Gdy osoba naciśnie *Nawiguj*, aplikacja wysyła `POST <path>` do usługi (na `127.0.0.1`, z dwoma nagłówkami tożsamości `X-CA-Vehicle` i `X-CA-User`) i treść JSON:

```json
{ "vehicle": 3, "name": "Brandenburger Tor", "address": "Pariser Platz, Berlin", "lat": 52.516275, "lon": 13.377704, "language": "en" }
```

- Usługa odpowiada w ciągu 10 sekund: **2xx** (opcjonalnie `{"ok": true, "message": "text for the person"}`), gdy przyjęła cel, wszystko inne – albo `{"ok": false, "message": "..."}` – gdy nie; komunikat jest pokazywany na mapie.
- To, jak cel dociera do samochodu, jest sprawą samej wtyczki. Aplikacja tylko go przekazuje, i tylko po naciśnięciu przycisku, nigdy sama z siebie. Jest oferowane tylko wtedy, gdy usługa działa i jest zatwierdzona.

Jak wszystko w interfejsie, jest to dodatek: wtyczka bez `capabilities` działa dokładnie jak dotąd.

## Mapa połączeń (*Wtyczki → Połączenia*)

Jedna mapa z możliwością powiększania, pokazująca wszystko, co robią wtyczki samochodu. **Wtyczki po lewej, pośrodku każdy kanał API wtyczek, po prawej miejsce, w którym ląduje** (obszar aplikacji albo zainstalowana integracja i to, czy trafia też do Home Assistant jako czujniki).

![Mapa połączeń: wtyczki, kanały i miejsca, jeden kanał otwarty z jego surową wartością i historią](screenshots/en/connections-map.png)

- **Każdy kanał jest na mapie – także otwarte.** Każde pole danych, które wtyczka może wysłać (przebieg, drzwi, ciśnienie w oponach, bateria ...), każdy interfejs (trasa, tankowanie, zdarzenia, wolne sygnały, dzienniki, ustawienia ...) i każda strona zainstalowanej integracji to wiersz w grupie miejsca, w którym ląduje. Kanał, z którego nikt nie korzysta, jest **otwarty** (pusty, przerywany pierścień – można go połączyć); kanał, który wtyczka **zajęła, ale nie przeszła przez niego jeszcze żadna wartość** (menu interfejsów, powiązania wtyczki Home Assistant, `claims`), jest **podłączony** (pełny pusty pierścień, *jeszcze brak danych*); kanał z danymi ma kropkę (zieloną przed chwilą, żółtą w ciągu doby, szarą starszą) i mówi, jak dawno temu. Mała strzałka pokazuje, czy wtyczka może tam **zapisywać** (w prawo), czy **czytać** (w lewo). Na górze: *n kanałów używanych, n otwartych*.
- **Linie.** Jedna linia na wtyczkę, kanał i kierunek w kolorze wtyczki (strzałka w prawo = wtyczka **zapisuje**, *set*; strzałka w lewo = **czyta**, *get*). **Od pierwszego kontaktu linia jest ciągła; dopóki kontaktu jeszcze nie było** (kanał zajęty przez wtyczkę, przez który nic nie przeszło), **składa się z krótkich, oddzielnych kresek** - strzałka nadal pokazuje drogę, a kreski mówią: połączenie jeszcze nigdy naprawdę nie zaszło. **Gdy płyną dane** (wartość w ciągu ostatnich dwóch minut), linia robi się **zielona**, a **zielona kropka wolno po niej wędruje**: od wtyczki przez kanał do miejsca, w którym ląduje (przy odczycie w drugą stronę, od miejsca do wtyczki). Gdy w systemie włączono „ograniczenie ruchu”, kropka się nie pojawia, a zielona jest tylko linia. To, co jest połączone, idzie pierwsze; otwarte kanały następują poniżej.
- **Powiększanie i przesuwanie.** Kółko myszy powiększa przy wskaźniku, przeciągnięcie przesuwa, podwójne kliknięcie powiększa, dwa palce szczypią na ekranie dotykowym. Przyciski pomniejszają, pokazują wszystko, powiększają i używają **całego okna** (Escape wychodzi). Z klawiatury: `+` `-` powiększają, klawisze strzałek przesuwają, `0` pokazuje wszystko.
- **Kliknij cokolwiek** – wtyczkę, kanał, miejsce albo linię – a poniżej otwiera się wszystko o tym: **wyjaśnienie** (czym jest, gdzie ląduje, czy wtyczka wysyła, czy czyta), **połączenia** (kto, w którą stronę, jak często, kiedy) i **dane** z **ostatnią wartością, surową wartością i ostatnimi dziesięcioma wartościami z datą i godziną**. Otwarty kanał wyjaśnia, że jest otwarty i co wtyczka musiałaby zrobić, żeby go użyć. Drugie kliknięcie tego samego zamyka.

Na telefonie (wąski ekran) mapa staje się jedną kartą na wtyczkę z kafelkiem dla każdego miejsca, z którym rozmawia; sygnały otwierają się tuż pod kartą.

**Skąd pochodzą dane – wtyczka nie ma nic do zrobienia.** Aplikacja notuje każde udane wywołanie API wtyczek przez wtyczkę *dla każdego sygnału* (pole `POST /data`, wolny sygnał, interfejs taki jak `track`, `refuel` albo strona integracji): kierunek, miejsce, w którym ląduje, ostatnią surową wartość i czas oraz historię ostatnich **10** różnych wartości (odczyty zachowują tylko swój czas). Wartość jest zapisywana tylko wtedy, gdy się zmieniła (albo po 30 sekundach), wtyczka może mieć najwyżej 400 sygnałów na samochód, wartość jest ucinana na 2000 znakach, a wszystko z wtyczki jest usuwane razem z nią. Wartości widzą tylko administratorzy; nazwy i czasy są widoczne dla każdego, kto może widzieć wtyczkę. Wartości wcześniejszych wywołań nie są dostępne: mapa zaczyna się wypełniać, gdy działa ta wersja.
