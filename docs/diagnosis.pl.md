# Raport diagnostyczny

[🇬🇧 English](diagnosis.md) · [🇩🇪 Deutsch](diagnosis.de.md) · 🇵🇱 Polski

Coś nie działa, a przyczyny nie widać: przejazd, który nigdy nie powstał, pasek aktualizacji, który stoi w miejscu, wolna strona, wtyczka, która przestała czytać. **Diagnoza** jest właśnie do tego. Dopóki jest włączona, Car Assistant zapisuje – we własnym pliku – co **wchodzi do aplikacji i z niej wychodzi**, w krótkich wpisach. Gdy chcesz wiedzieć, co się stało, tworzysz **raport** z ostatnich od 15 minut do 48 godzin, **oglądasz go** i pobierasz jako plik tekstowy. Nic nie opuszcza aplikacji samo.

Jest *zrobiona tak, żeby była anonimowa*: nigdy nie zapisuje się pozycji, nazwiska, tablicy, adresu ani klucza (patrz [Jak zachowuje się anonimowość](#jak-zachowuje-się-anonimowość)). Taki raport możesz wysłać komuś, kto ci pomaga (forum, programista), bez czytania go najpierw linia po linii – ale możesz, a strona pokazuje dokładnie ten tekst, który zawiera pobranie.

*Gdzie:* **Ustawienia → System → Diagnoza** (przełącznik, okres, *Podgląd*, *Pobierz* i kosz, który usuwa to, co zapisano). Widzi to tylko administrator. Nie myl tego z zakładką *Diagnostyka* strony *Bezpieczeństwo* (przycisk *Rozpocznij diagnostykę*): tamta odczytuje sterowniki twojego samochodu pod kątem kodów usterek ([Bezpieczeństwo](guide.pl.md#bezpieczeństwo)).

## Co jest zapisywane

| Część | Co jest zapisywane | Czego nigdy nie zapisuje |
|---|---|---|
| **Strony i wywołania** (to, co wchodzi) | *wzorzec* trasy (`/v/{vid}/fuel`), metoda, status, jak długo trwało, ile bajtów wyszło, ile jednostek pracy wykonano w bazie danych i jak długo trwały, ile z nich zapisywało | adres w takiej postaci, w jakiej o niego zapytano, ciąg zapytania, nagłówki, ciasteczka, treść, kto pytał |
| **Baza danych** | każda jednostka pracy, która jest wolna (ponad 250 ms), zakończyła się błędem lub była zablokowana, z *miejscem w kodzie*, które o nią poprosiło; oraz, zsumowane według miejsca, liczba, czas i ile zapisywało | które wiersze, jakie wartości, słowa błędu (tylko jego rodzaj: `OperationalError:locked`) |
| **Dziennik dodatku** | każde ostrzeżenie i błąd, raz na minutę (powtórka tylko się liczy), z informacją, skąd pochodził błąd (ostatnie trzy miejsca w kodzie) | – (tekst jest czyszczony jak wszystko inne, patrz niżej) |
| **Wtyczki** | linie, które *aplikacja* zapisuje w dzienniku wtyczki (odczyty, uruchomienia, polecenia, życie usługi), ostrzeżenia i błędy, które wtyczka wysyła, oraz ile innych linii wysłała | słowa linii informacyjnych i debugowania wtyczki (tylko policzone) |
| **Przejazdy** | dla każdego ciągu pozycji: ile, ile minut, jak długo po poprzednim, kto go zamknął (dziesięć spokojnych minut albo zapłon) i co z niego wyszło – *przejazd*, *pominięty*, *postój* albo *oczekuje* (ciąg, który nie skończył się od pół godziny); a gdy aplikacja obsłużyła pozycję w szczególny sposób, linia *track: ...* (*rzadka*, *zaparkowany*, *późny zapłon*, *daleki start*) | każda pozycja, każde miejsce, każda pora dnia |
| **Aktualizacje** | etapy (odczyt, pobranie, sprawdzenie, zapis, restart) i na czym stanęła aktualizacja | pliki pakietu |
| **Co opuszcza aplikację** | dla żądań do źródła, Home Assistant, usługi konektora lub szukania nowej wersji: jaki rodzaj żądania, host jako *znak* (`github.com` zostaje, każdy inny host staje się `host-3dd4`), status, czas, bajty | adres, nagłówki, odpowiedź |

## Jak zachowuje się anonimowość

Rejestrator nigdy nie zapisuje miejsca: przejazdy mówią tylko, *ile* pozycji i *jak daleko*, nigdy *gdzie*. To, co może trafić do tekstu – linia dziennika, ostrzeżenie z nazwą – jest czyszczone **jeszcze raz przy tworzeniu raportu**, na podstawie tego, co aplikacja o tobie wie:

* **Auta** to `car1`, `car2` ... (w kolejności ich numerów); ich nazwa, tablica, VIN i krótka nazwa są zastępowane wszędzie, gdzie stoją. **Ludzie** to `user1` ...
* **Encje** Home Assistant, które wybrałeś, adres aplikacji z zewnątrz, wartości, które podałeś wtyczce jako ustawienia (nazwy użytkowników, hasła, adresy e-mail ...) oraz nazwy miejsc, które aplikacja wyszukała, są zastępowane.
* Według **kształtu**: pozycje (`52.52437`), adresy e-mail, adresy internetowe (zostaje tylko rodzaj hosta), numery sieciowe (IPv4 i IPv6), długie klucze i tokeny (`Bearer ...`), VIN, tablica zapisana w zwykły sposób, każda encja Home Assistant (`sensor.something`), ścieżka z nazwą użytkownika i liczby sześciocyfrowe lub dłuższe.
* Słowa **wtyczki** (może pisać cokolwiek) tracą dodatkowo każdą liczbę dziesiętną i każdą liczbę o więcej niż trzech cyfrach (`HTTP 401` i `after 3 tries` zostają, `odometer 54321.7` staje się `odometer #.#`).
* **Czasy** są liczone wstecz od chwili utworzenia raportu (`T-01:30:00` = 90 minut wcześniej). Nie ma w nim godziny zegarowej ani daty.

Co zostaje czytelne: *identyfikatory i wersje pakietów* (`demo-plugin 1.2.0`: to nazwy publiczne), rodzaj paliwa auta, nazwy własnych tras aplikacji i miejsc w kodzie. Słowo, którego żadna reguła nie zna, zawsze może prześliznąć się w swobodnym tekście – więc **najpierw obejrzyj raport**; po to jest przycisk *Podgląd*.

## Przełącznik i jak długo to jest przechowywane

* W **dodatku Developer** nagrywanie jest **włączone** od początku; w **wydaniu** jest **wyłączone**, dopóki go nie włączysz. Twój własny wybór zawsze wygrywa.
* Wpisy starsze niż **48 godzin** i wszystko ponad 200 000 wpisów jest porzucane. *Usuń zapisane dane* (kosz) usuwa plik od razu; **reset do ustawień fabrycznych** też go usuwa.
* Plik to `diag.db` w folderze danych aplikacji – **nie** w bazie danych twoich aut, więc **nie** jest częścią kopii zapasowej i nie może spowolnić bazy.

## Oglądanie i pobieranie

1. Wybierz **okres** (15 minut, 1, 3, 6, 12, 24 lub 48 godzin) – im krótszy, tym mniejszy raport.
2. **Podgląd** otwiera stronę z raportem; **Pobierz** daje `car-assistant-diagnosis.txt`.

Raport jest tworzony na twoją prośbę i nigdzie nie jest przechowywany. Ma takie części:

| Część | Co mówi |
|---|---|
| Nagłówek | wersja, okres, ile wpisów, auta z ich wtyczkami, starty aplikacji (tu widać ponowne uruchomienie) |
| Strony i wywołania według trasy | na trasę: ile, ile błędów (5xx, 4xx), mediana, 95. percentyl i najdłuższy czas, jednostki pracy w bazie na żądanie i ile żądań zapisywało – najpierw trasy, które zajęły najwięcej czasu w sumie – oraz dziesięć najwolniejszych żądań |
| Baza danych | na miejsce w kodzie: jednostki, czas łączny i średni, najdłuższy, ile zapisywało, ile się nie powiodło – oraz wolne lub nieudane jednostki jedna po drugiej |
| Ostrzeżenia i błędy | pogrupowane (ten sam tekst z innymi liczbami liczy się razem), z pierwszym i ostatnim czasem oraz miejscem, skąd pochodził błąd |
| Wtyczki | na auto i wtyczkę liczba linii według poziomu i według tego, kto je zapisał, oraz linie warte przeczytania |
| Przejazdy | jeden wiersz na decyzję: pozycje, kilometry, minuty, przerwa przed, kto zamknął ciąg, stan zapłonu; linia *track: ...* tam, gdzie aplikacja potraktowała pozycję w szczególny sposób |
| Aktualizacje, co opuszcza aplikację | etapy; na rodzaj żądania i host status, liczba, czas |
| Oś czasu | to, co nie jest rutyną, po kolei, najnowsze 300 linii |

## Ile to kosztuje

Zmierzone na komputerze z autem demo, przy stronach auta przełączanych na przemian między *wyłączone* i *włączone*:

| | Wyłączone | Włączone |
|---|---|---|
| miejsce, które mogło zapisywać (żądanie, jednostka pracy w bazie) | jedno porównanie, około **0,1–0,4 µs** | wpis do kolejki, około **1,5 µs** |
| jednostka pracy w bazie (około 0,9 ms sama w sobie) | – | **około 19 µs więcej** (2 %) |
| strona auta (10–13 ms) | – | **około 0,07 ms więcej** (0,6 %) |
| zapis do pliku | – | jedna transakcja co **5 sekund**, około **4 µs na wpis**; wpis zajmuje około **86 bajtów** (200 000 wpisów to co najwyżej około 17 MB) |

Strona ustawień systemu jest nieco wolniejsza z włączonym przełącznikiem (około 1 ms): liczy wpisy, żeby pokazać ci linię *zapisanych wpisów*. Wolniejszy komputer (Raspberry Pi) powiększa każdą liczbę bezwzględną, udział zostaje mniej więcej ten sam. Ponieważ zapis jest wsadowy, karta pamięci jest ruszana raz na kilka sekund, a nie raz na wpis.

Zobacz też: [Dzienniki](logs.pl.md) (dziennik dodatku i strony *Dzienniki* wtyczek – to, co diagnoza do nich dodaje, to całość obrazu w jednym miejscu, oczyszczona i policzona).
