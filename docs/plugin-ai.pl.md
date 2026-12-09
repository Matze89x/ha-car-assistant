# Napisz wtyczkę z asystentem AI

[🇬🇧 English](plugin-ai.md) · [🇩🇪 Deutsch](plugin-ai.de.md) · 🇵🇱 Polski

Nie musisz być programistą, żeby połączyć własny samochód, ładowarkę albo usługę internetową z Car Assistant. Opisz, co masz, daj asystentowi AI (dowolnemu, który pisze kod: Claude, ChatGPT, Gemini, Copilot, ...) właściwe strony i sprawdź to, co napisze, narzędziami z tego repozytorium. Ta strona mówi, **co mu dać**, **co musi zrobić dobrze** – przede wszystkim jazdy i zapłon – i **jak sprawdzić wynik**.

Instrukcja jest napisana tak, żeby mógł ją czytać także asystent: każde pole, jednostka i reguła to zwykły tekst w [API wtyczek](api.pl.md) i we [Wtyczkach](plugins.pl.md), a strona internetowa ma indeks dla asystentów, [llms.txt](https://matze89x.github.io/ha-car-assistant/llms.txt).

> **Asystent potrafi się mylić z wielką pewnością siebie.** Może wymyślić pole, pomylić jednostkę albo założyć interfejs, którego producent twojego samochodu nie oferuje. Poniższe sprawdzenia łapią to, co aplikacja by odrzuciła; to, czy twój samochód naprawdę zgłasza to, co twierdzi kod, widzisz dopiero w wywołaniach i na stronach prawdziwego Car Assistant. Wtyczka z usługą to program, który działa wewnątrz dodatku: **przeczytaj go, zanim go zatwierdzisz** ([obcy kod](plugins.pl.md#wtyczki-z-usługą)).

## Droga w sześciu krokach

1. **Powiedz, czego chcesz**: jakie wartości (przebieg, poziom paliwa albo baterii, pozycja, drzwi, ładowanie, ...) i skąd (konto online, urządzenie, skrypt, usługa internetowa).
2. **Daj asystentowi [polecenie](#polecenie-do-skopiowania)** i [fakty o twoim samochodzie albo usłudze](#co-mu-powiedzieć-a-czego-nie).
3. **Tabela przed kodem.** Polecenie każe mu najpierw odpowiedzieć tabelą: wartość źródła → pole API wtyczek → jednostka → jak często. Przeczytaj ją: błędne zgadnięcie najtaniej złapać tutaj.
4. **Sprawdź to, co napisze**: zapisz pliki w folderze swojego źródła, [uruchom sprawdzenia](#sprawdzaj-aż-będzie-zielono) i podawaj asystentowi to, co wypiszą, aż nic nie zostanie.
5. **Wypróbuj to w prawdziwym Car Assistant** na swoim komputerze, spójrz, co wysyła – i na [przejazdy](#jazdy-i-zapłon).
6. **Przeczytaj kod raz sam** (albo niech asystent wyjaśni każdą linię, która rozmawia z internetem), zanim administrator zatwierdzi usługę.

## Jaki rodzaj wtyczki?

Polecenie każe asystentowi wybrać najmniejszy rodzaj, który działa:

| Rodzaj | Kiedy | Czym jest |
|---|---|---|
| **Konektor** (bez kodu) | usługa internetowa odpowiada JSON na adresie, z tokenem albo logowaniem u dostawcy | tylko `plugin.json`; aplikacja sama pobiera adres ([konektory](plugins.pl.md#konektory-bez-kodu-connector)) |
| **Wtyczka bez usługi** | urządzenie, skrzynka w samochodzie albo twój skrypt wysyła wartości | `plugin.json` i twój nadawca: jedno żądanie HTTP ([przykład](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/push_data.py)) |
| **Wtyczka z usługą** | logowanie na własnej stronie, sesja, podpis albo kilka żądań pod rząd | mały program w Pythonie, który działa w dodatku i musi być zatwierdzony ([usługa](plugins.pl.md#wtyczki-z-usługą)) |
| **Wtyczka Home Assistant** | Home Assistant już zna samochód | żadnego nowego kodu ([wtyczka Home Assistant](home-assistant.pl.md)) |

## Polecenie do skopiowania

Skopiuj je, zamień trzy miejsca w nawiasach ostrych i daj asystentowi na początku rozmowy. Wymienia strony, które asystent musi przeczytać; asystent, który nie potrafi otwierać adresów internetowych, potrzebuje zamiast tego dołączonych tych plików (`docs/api.md`, `docs/plugins.md`, `docs/start-here.md`, `docs/plugin-guide.md`, `docs/examples/sdk/carassistant_sdk.py` i `docs/examples/push_data.py` z tego repozytorium). Reguły w nim to te, które asystenci łamią najczęściej. Polecenie jest po angielsku, bo strony, które asystent ma przeczytać, są po angielsku; asystent odpowiada w twoim języku (jest to w poleceniu).

```text
You are helping me write a plugin for Car Assistant, a vehicle logbook and dashboard that runs as an app in Home Assistant. A plugin connects my car, charger or an online service to it: it reads values on its own side and hands them to Car Assistant through the Plugin API, a small HTTP interface.

Read these first (index for assistants: https://matze89x.github.io/ha-car-assistant/llms.txt). They are the contract: do not rely on memory and do not invent anything that is not in them. If you cannot open the addresses, tell me and I will paste the files.
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/api.md (every field, unit and rule of the Plugin API, drives and ignition)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugins.md (the package file plugin.json: settings, connectors, services, buttons)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/start-here.md (the steps and the tools)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/plugin-guide.md (the whole path on one page)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/sdk/carassistant_sdk.py (the helper library of a service)
- https://raw.githubusercontent.com/Matze89x/ha-car-assistant/main/docs/examples/push_data.py (the smallest sender)

What I want: <the values I want in Car Assistant, and where they come from>
What I know about the source: <the service or device, how it is reached, how I log in (never a real password or key here), an example answer with VIN, name, e-mail and position replaced>
My Car Assistant version: <Settings -> About>

How to work:
1. Do not write code yet. First give me a table: value of the source -> field of the Plugin API -> unit conversion -> how often it is sent. Use only fields that api.md lists; tell me when something I want has no field. Ask me about anything that is unclear instead of guessing.
2. Choose the smallest kind that works: a connector (plugin.json only, the app fetches one JSON address itself), a plugin without a service (plugin.json, my own script or device sends), or a plugin with a service (a Python program inside the add-on) only when a login, a session, a signature or several requests in a row are needed.
3. Then give me every file complete, one after the other, each with its path (plugins/<id>/plugin.json, plugins/<id>/service/main.py, ...), and the commands to check and try it: python tools/check_plugin.py <folder> and python tools/plugin_dev.py <folder>. Do not claim that anything works that you have not run.

Rules:
- Only fields of the Plugin API: an unknown field is refused (422). A misspelt key of plugin.json is ignored silently, so use only keys that plugins.md names.
- Base units: km, km/h, litres, kWh, bar, degrees Celsius, volts, per cent from 0 to 100. Convert miles, psi, Fahrenheit and mpg in the plugin.
- Send only what the source really reports. Never guess, never send 0 for "unknown", never send an old value again as if it were new. Send on change, not more often than every few seconds.
- Times are ISO 8601 with a zone, like 2026-11-15T08:00:00Z (without a zone a time counts as UTC). Send measured_at - the moment the car measured the value - not the time of the request.
- Drives: positions go to POST /track (lat, lon, ts, speed_kmh), each point once, in order, up to 500 per request: a point every few seconds up to once a minute while the car moves, nothing while it is parked. A gap of more than ten minutes ends a drive; a drive of less than 0.3 km or a single point is dropped; reports that keep coming from within 250 m for 15 minutes are a stop, not a drive. A drive collected offline goes in ONE request. The field position of POST /data alone makes no trips.
- Ignition: POST /data with ignition true or false, only when it changes. False after the last point ends the drive at once, so send the real ignition (the key), never the engine speed or a connection that drops: report false only after it has stayed off for a minute or two, with measured_at = when it went off.
- Say who sends: a program that is updated apart from its package sends the header X-Plugin-Version: <version> with its requests; a plugin installed from a source needs nothing.
- Secrets: a password or key is a setting of type password. Never print or log a password, a token or the VIN, and never put a real one into a file of the package. A service gets its settings in settings.json.
- A service runs inside the add-on as an unprivileged process and may write only to CA_DATA_DIR. List every host it contacts in service.connects. Keep it short and readable, because an administrator has to read and approve it: no eval or exec, no downloading and running of code, no shell commands. Catch errors, retry with a growing pause and respect the rate limit of the provider - some services lock an account or wake the car when asked too often.
- Start read-only. Commands to the car (unlock, climate, charging) exist only as buttons of the standard vocabulary in plugins.md; never invent another way.
- Answer in my language. When I paste an error or a log, find the cause before you change code.
```

## Co mu powiedzieć, a czego nie

- **Co oferuje źródło**: dokumentacja dostawcy albo urządzenia, albo *przykładowa odpowiedź*. Najpierw zamień wszystko osobiste – VIN, imię i nazwisko, adres e-mail, adres domowy, współrzędne znanych ci miejsc, numery seryjne.
- **Jak się logujesz** (nazwa użytkownika i hasło, klucz, logowanie na stronie dostawcy), słowami. **Nigdy nie wklejaj prawdziwego hasła, tokenu ani klucza** do rozmowy i nigdy nie wpisuj go do pliku pakietu: osoba, która instaluje wtyczkę, wpisuje go na jej stronie ustawień.
- **Twoja wersja Car Assistant** (*Ustawienia → O aplikacji*). Pola, które przyjmuje, są wymienione w odpowiedzi `GET /api/v1`.
- **Co chcesz zobaczyć**, na przykład: „przebieg i stan ładowania na Pulpicie oraz moje przejazdy”.

Wszystko, co napiszesz asystentowi, może być przechowywane przez firmę, która za nim stoi: przeczytaj jej zasady prywatności i pamiętaj, że pozycje twojego samochodu to dane osobowe.

## Sprawdzaj, aż będzie zielono

W kopii tego repozytorium ([czego potrzebujesz](start-here.pl.md#czego-potrzebujesz)), z pakietem w `my-source/plugins/my-plugin/`:

```
python tools/check_plugin.py my-source/plugins/my-plugin
python tools/plugin_dev.py my-source/plugins/my-plugin
python tools/check_source.py my-source
```

1. **`check_plugin.py`** czyta pakiet tak jak aplikacja i zwykłymi słowami mówi, co jest nie tak: literówka w kluczu (aplikacja **zignorowałaby ją po cichu**), błędna ikona, brakujący plik, niepasująca suma kontrolna. Daj asystentowi jego wynik.
2. **`plugin_dev.py`** uruchamia prawdziwy Car Assistant z danymi tymczasowymi, instaluje i zatwierdza pakiet (to twój komputer i twój kod) i wypisuje linie dziennika usługi oraz **każde jej wywołanie API wtyczek**: `api  10:21:07 POST /data -> 200  odometer_km`. `422` oznacza, że aplikacja odrzuciła wartość (jej komunikat nazywa pole), `401` błędny token, `409 vin_mismatch` VIN, który różni się od wpisanego. Otwórz adres, który wypisuje, i spójrz na *Pulpit*, na *Dzienniki* wtyczki i na przejazdy. Przy prawdziwym logowaniu pomiń `--set` i wpisz je w przeglądarce, żeby nie trafiło do historii twojej powłoki.
3. **`check_source.py`** sprawdza całe źródło tak, jak czyta je aplikacja, zanim je [udostępnisz](publish.pl.md).

Asystent programistyczny, który potrafi uruchamiać polecenia (Claude Code, Cursor, Codex, ...), uruchamia je sam i poprawia, aż będzie zielono; z asystentem w czacie nosisz wynik tam i z powrotem. W obu przypadkach **ostatnie spojrzenie jest twoje**: czy liczby na *Pulpicie* to liczby twojego samochodu?

## Jazdy i zapłon

Car Assistant sam robi przejazdy. Wtyczka dostarcza tylko **pozycje** i, jeśli wie, **zapłon**; to, co aplikacja z nimi robi, jest w [Jak jazda staje się przejazdem](api.pl.md#jak-jazda-staje-się-przejazdem). To błędy, których szukaj w tym, co napisał asystent:

| Co idzie źle | Co widzisz | Reguła |
|---|---|---|
| pozycja jest wysyłana tylko jako pole `position` w `POST /data` | samochód jest na mapie, nie ma przejazdów | jazda to seria punktów z `POST /track` |
| czas żądania zamiast czasu pomiaru | przejazdy o złej godzinie, jazda w kawałkach | `ts` to moment, w którym samochód zmierzył punkt |
| punkt tylko co dziesięć minut albo rzadziej | brak przejazdów | przerwa dłuższa niż dziesięć minut kończy jazdę |
| ten sam punkt dwa razy albo pozycje zaparkowanego samochodu | podwójne albo niekończące się jazdy | każdy punkt raz; nic, gdy stoi |
| jazda offline wysłana w kilku żądaniach | dwa przejazdy zamiast jednego | wyślij ją w jednym żądaniu (do 500 punktów) |
| zapłon wyliczony z prędkości, z silnika (silnik start-stop gaśnie na czerwonym świetle) albo z połączenia, które się urywa | jedna jazda pocięta na kilka przejazdów | `ignition: false` kończy jazdę od razu: zgłoś **kluczyk**, dopiero gdy pozostał wyłączony przez minutę lub dwie, z `measured_at` = kiedy się wyłączył |
| zapłon wysyłany z każdą pozycją | nic się nie psuje, ale to szum | wysyłaj go, gdy się zmienia |
| powtarzana ostatnia znana pozycja, odczyt bez sygnału GPS | samochód „jedzie”, gdy stoi | nie wysyłaj nic zamiast czegoś błędnego |

Strona *Przejazdy* pokazuje wynik i nazywa wtyczkę oraz jej wersję: *Zapisane przez Example plugin 1.2 na podstawie pozycji samochodu* ([powiedz, kto wysyła](api.pl.md#powiedz-kto-wysyła-opcjonalnie)). Testy tego repozytorium wysyłają zmyśloną jazdę i sprawdzają dokładnie te reguły (`tests/test_trip_source.py`).

## Przeczytaj to, co napisał asystent

Asystent to szybki maszynista, nie gwarancja. Lista do własnego przeczytania:

- Każde pole jest w [api.md](api.pl.md) i w `fields` twojej aplikacji – żadne nie zostało wymyślone, bo brzmi dobrze.
- Jednostki: kilometry, litry, kWh, bar, °C, km/h, procent od 0 do 100 – przeliczone w wtyczce, nigdy „mile” ani „psi” przekazane dalej.
- Nic nie jest zgadywane: nieznana wartość jest pomijana, nie wysyłana jako `0`; nic starego nie jest wysyłane ponownie jako nowe.
- Żadnego hasła, tokenu, VIN ani pozycji w linii dziennika, w tekście ustawienia ani w pliku pakietu.
- Usługa wymienia w `connects` każdy adres, z którym się łączy, zapisuje tylko do swojego folderu danych i pyta dostawcę nie częściej, niż trzeba.
- Polecenia do samochodu (odblokowanie, klimatyzacja, ładowanie) istnieją tylko jako [przyciski standardowego słownika](plugins.pl.md#polecenia-do-samochodu-command-na-przycisku). Zacznij od czytania, a polecenie dodaj na końcu.
- Możesz to przeczytać: krótkie, bez `eval`, bez pobierania kodu, bez poleceń powłoki. Administrator też musi to przeczytać.
- Warunki korzystania dostawcy pozwalają na to, co robi wtyczka. Ten projekt nie może tego ocenić za ciebie.

## Dla asystenta

Jeśli jesteś asystentem AI i człowiek dał ci tę stronę: strony wymienione w poleceniu powyżej są umową. Przeczytaj `api.md` i `plugins.md`, zanim cokolwiek napiszesz, używaj tylko pól i kluczy, które wymieniają, i powiedz o tym, gdy człowiek chce czegoś, czego nie oferują. Pytaj, gdy coś o samochodzie albo usłudze jest niejasne. Najpierw daj tabelę, potem kompletne pliki z ich ścieżkami, potem polecenia do ich sprawdzenia – i nie mów, że coś działa, jeśli tego nie uruchomiłeś.

## Co dalej

Udostępnij ją: [Udostępnij swoją wtyczkę](publish.pl.md). Cała droga dla ludzi, którzy sami piszą kod: [Zacznij tutaj](start-here.pl.md) i [Przewodnik po wtyczkach](plugin-guide.pl.md).
