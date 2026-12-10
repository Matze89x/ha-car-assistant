# Wtyczka Home Assistant

[🇬🇧 English](home-assistant.md) · [🇩🇪 Deutsch](home-assistant.de.md) · 🇵🇱 Polski

Twój Home Assistant prawdopodobnie już wiele wie o twoim samochodzie: integracja producenta samochodu, tracker, czujnik opon, **wallbox**, który go ładuje. Wtyczka Home Assistant wprowadza te encje do Car Assistant – **dla każdego samochodu osobno**. Dla każdego interfejsu [API wtyczek](api.pl.md) (przebieg, zbiornik, bateria, moc ładowania, drzwi, opony, pozycja ...) wybierasz encję Home Assistant, która go dostarcza; aplikacja ją czyta, przelicza jednostkę i przechowuje jak każdą inną wartość samochodu.

- **Dla każdego samochodu.** Każdy samochód ma własną instalację wtyczki i własny wybór. Wallbox w garażu należy do samochodu, który przy nim się ładuje – decydujesz, dla każdego samochodu, które interfejsy skąd pochodzą.
- **Na żywo.** Zmiany docierają od razu, bez ciągłego pytania (patrz [Na żywo i pytanie](#na-żywo-i-pytanie)).
- **Czysto.** Jednostki są przeliczane, tak / nie jest rozumiane według rodzaju encji, wartość niesie czas, który podaje Home Assistant, a jeden interfejs może pochodzić tylko od **jednej** wtyczki samochodu ([Jeden interfejs, jedna wtyczka](#jeden-interfejs-jedna-wtyczka)).
- **Dla każdego.** Pakiet to zwykły `plugin.json` z jednym kluczem, `bridge`; nie uruchamia żadnego kodu. Patrz [Dla autorów pakietów](#dla-autorów-pakietów).

Działa w **dodatku Home Assistant** (aplikacja rozmawia z Home Assistant przez Supervisor). Encje wybierają tylko administratorzy: encje Home Assistant należą do systemu, nie do samochodu.

## Konfiguracja

Nowy w tym temacie? [Połącz swój samochód](connect.pl.md#sposób-1-wtyczka-home-assistant) przeprowadza przez to początkujących. W skrócie:

1. *Samochód → Więcej → Wtyczki → Dodaj* i weź **Home Assistant** ze swojego źródła (albo wczytaj przykład [`examples/home-assistant/plugin.json`](https://github.com/Matze89x/ha-car-assistant/blob/main/docs/examples/home-assistant/plugin.json)).
2. Otwórz jej ustawienia. Strona wymienia interfejsy w grupach – *Pojazd*, *Paliwo i zasięg*, *Bateria i ładowanie* (samochód bez zbiornika widzi *Zasięg*, samochód, który nie jest ładowany, widzi *Akumulator*), *Wallbox*, *Drzwi, okna i zamek*, *Pozycja*, *Opony*, *Temperatury i klimatyzacja*, *Serwis i ostrzeżenia*.
   Strona oferuje tylko to, co ma **energia** samochodu: wiersze *AdBlue* tylko dla diesla, poziom baterii, ładowanie i całą grupę *Wallbox* tylko dla samochodu, który jest ładowany, zbiornik, paliwo i olej tylko dla samochodu ze zbiornikiem (akumulator 12 V, zasięg, drzwi, opony i tym podobne są dla każdego samochodu). Wiersz, który już powiązałeś, zawsze zostaje. (Energię wybiera się raz, przy dodawaniu samochodu: [Energia samochodu jest ustalona](guide.pl.md#energia-samochodu-jest-ustalona).)
3. Każdy interfejs ma **przełącznik pod swoją nazwą: Nie albo Tak**. Nowa wtyczka zaczyna ze wszystkimi przełącznikami na *Nie*: nic nie jest czytane, nic nie jest zajęte. Włącz (*Tak*) to, co ma dostarczać Home Assistant, a otworzy się pole na encję – z listą **prawdopodobnych encji**. Wpisz, żeby zawęzić, kliknij jedną: **strona zapisuje sama**, a wiersz na chwilę mówi *Zapisano*. Przełącznik na *Tak* bez encji albo encja, której nie ma, nie jest zapisywana i na razie nic nie mówi (a dopóki Home Assistant nie odpowiada, nowa encja czeka na *Zapisz*). Ustawienie na *Nie* zapisuje od razu i zwalnia interfejs.
4. Linia pod polem mówi, **co dostarcza w tej chwili** (`64 %`, `7.4 kW from 7400 W`, `Zamknięty`). *Zapisz* służy do reszty (jak często pytać Home Assistant) i mówi, co jest nie tak z wierszem.

Od tej chwili wartości płyną; kafelek wtyczki i jej strona *Dzienniki* mówią, co robi.

## Wybór encji

Lista jest zrobiona dla interfejsu, w który klikasz: encje właściwego rodzaju są pierwsze (zamek dla *Zamknięty*, czujnik z klasą urządzenia *distance* albo z jednostką długości dla *Zasięg*), potem reszta. To, co wpisujesz, jest szukane w **nazwie, identyfikatorze, urządzeniu i obszarze** – więc *garaż* znajduje wszystko z wallboxa w garażu, tak jak w samym Home Assistant. *Pokaż wszystkie encje* zdejmuje filtr według rodzaju. Każda linia pokazuje nazwę, identyfikator, urządzenie i obszar oraz bieżący stan.

Linia pod wybranym polem jest sprawdzana na żywo: *Ta encja nie istnieje*, *Jednostka „l” nie pasuje*, *Teraz niedostępne* mówią od razu, co jest nie tak.

**Wartość, która jest atrybutem.** Tracker GPS trzyma swój przebieg, napięcie i zapłon jako *atrybuty* jednej encji. Wybierz tę encję – identyfikator wpisany w całości jest oferowany bez względu na rodzaj (tracker nie jest przebiegiem, ale tutaj to jest to, czego chcesz) – a pole **Atrybut** pod nią wymienia atrybuty, które encja ma, z tym, co każdy mówi teraz; wybierz jeden albo wpisz jego nazwę. Gdy stan encji nie jest liczbą (albo nie ma znanego stanu), a encja ma atrybuty, linia pod wierszem mówi, gdzie szukać: *Może wartość jest w atrybucie encji*.

## Na żywo i pytanie

Car Assistant utrzymuje **połączenie na żywo** z Home Assistant (jego API WebSocket, przez Supervisor, jak dostęp REST). Śledzi **dokładnie encje, które wybrałeś** – nic więcej z twojego Home Assistant – a zmiana dociera od razu; seria zmian staje się najwyżej jednym odczytem na sekundę. Strona mówi *Połączenie na żywo z Home Assistant: zmiany docierają od razu.*, dopóki połączenie trwa.

Jeśli połączenie padnie (Home Assistant się restartuje, sieć mrugnie), aplikacja buduje je ponownie z rosnącymi czasami oczekiwania (od 1 do 60 sekund), po powrocie patrzy jeszcze raz na wszystko (żeby nic, co się w międzyczasie stało, nie umknęło) i **w międzyczasie pyta Home Assistant** co *Sprawdzaj co najmniej co* sekund (ustawienie wtyczki, domyślnie 30). Bez biblioteki albo poza dodatkiem po prostu nie ma połączenia na żywo, a wtyczka pyta. Dopóki połączenie trwa, ustawienie wyznacza tylko siatkę bezpieczeństwa: Home Assistant jest sprawdzany jeszcze raz co pięć minut (albo rzadziej, jeśli ustawisz dłuższy czas), żeby nic nie było błędne długo.

## Co jest robione po drodze

- **Jednostki.** Liczba jest przeliczana na jednostkę, którą przechowuje API wtyczek: mile, stopy, metry – km/h, mph, m/s, węzły – W, kW, MW – psi, kPa, hPa, mbar, mmHg, inHg – galony, mililitry, kWh – °F, K – mV – godziny, sekundy, dni – km/l, mpg, Wh/km, mi/kWh. Jednostka, która nie pasuje (litry dla procentu), **nie jest zgadywana**: wiersz o tym mówi, a w opcjach możesz wybrać jednostkę albo *Bez zmian*.
- **Daty i godziny.** Dla *Pozostały czas ładowania* i *Dni do serwisu* działa też encja, która przechowuje czas albo datę: używane są minuty albo dni do tego momentu.
- **Czas pomiaru.** Każda wartość niesie czas, który podaje Home Assistant (`last_reported` / `last_updated`), jako `measured_at`. Gdy dwa źródła dostarczają to samo pole, **wygrywa nowszy pomiar**; starszy nigdy nie zastępuje nowszego.
- **Wysyłane jest tylko to, co się zmieniło.** Encja, która jest *unavailable* albo *unknown*, jest pomijana (ostatnia wartość zostaje, ze swoim wiekiem) – śpiący samochód to nie błąd. Wartość, którą API wtyczek by odrzuciło (poziom zbiornika 250 %), jest odrzucana tylko dla tego wiersza; pozostałe idą dalej.
- **Przebieg** tylko rośnie, jak wszędzie w Car Assistant: odczyt niższy od najwyższego znanego (tankowanie albo wpis serwisowy wpisany z wyższą liczbą liczy się jako znany) nie jest przyjmowany i jest raz odnotowywany w dzienniku wtyczki; liczy się znowu, gdy tylko jest wyższy – albo gdy tylko wpis z wyższą liczbą zostanie poprawiony. Nic nie trzeba wyzwalać: gdy tylko encja jest wybrana dla przebiegu, każda zmiana dociera sama, a pulpit pokazuje liczbę zamiast o nią pytać. **Pomocnik dla przebiegu** (`input_number`) potrzebuje dość wysokiego *maksimum* – Home Assistant tworzy go ze 100, dopóki nie ustawisz inaczej, i odrzuca każdą wyższą wartość, więc pomocnik nigdy nie trzyma prawdziwego przebiegu – oraz jednostki `km` (albo `mi`; bez jednostki liczba liczy się jako kilometry).

### Tak i nie

Tak / nie jest odczytywane według tego, czym jest encja: **zamek** (`locked`), **czujnik binarny** według klasy urządzenia (*door*, *window* albo *opening* mówi „otwarte”; *plug* mówi „podłączony”; *battery charging* mówi „ładuje”; dla klasy *lock* Home Assistant rozumie `on` = otwarty – to jest za ciebie odwracane), **osłona** (`open`, `opening`, `closing` = otwarte), encja **climate** (wszystko poza `off` = włączone), **przełącznik** albo **światło**, albo **tekst** stanu (`locked`, `plugged_in`, `Charging` ...). Encja, która dotyczy czegoś innego niż interfejs (czujnik drzwi dla *Zamknięty*), jest odrzucana ze wskazówką.

Tam, gdzie encja nie mówi tego słowami, które zna Car Assistant, pomagają opcje wiersza: **Stany oznaczające „tak”** (dla czujnika stanu wallboxa: `Preparing, Charging, SuspendedEV` dla *Podłączony*, `Charging` dla *Ładowanie* – każdy inny stan to nie), **„Tak” powyżej** (moc ładowania powyżej 0 oznacza ładowanie) i **Odwróć**.

### Pozycja, opony, drzwi, ostrzeżenia

- **Pozycja.** Wybierz *tracker* albo *osobę* (albo dowolną encję z `latitude` i `longitude`), albo – niżej w grupie – dwa czujniki, po jednym dla każdej połowy. Pozycja 0, 0 (brak fixa) nie jest przyjmowana.
- **Przejazdy z trackera.** W *Opcjach* wiersza pozycji *Zapisuj przejazdy z tego trackera* zachowuje każdy ruch trackera jako punkt trasy, a zakończona jazda staje się przejazdem w dzienniku przejazdów – z trasą, dystansem i czasami, dokładnie jak jazda, którą wtyczka wysyła jako ślad. Jest wyłączone, dopóki go nie włączysz (trasa to coś więcej niż ostatnia pozycja). Punkt jest zachowywany tylko wtedy, gdy samochód jest co najmniej 40 m od poprzedniego (zaparkowany tracker drga o kilka metrów), nie gdy wybrana jest encja zapłonu i mówi „wyłączony”, i nie dla fixa, który tracker sam nazywa niedokładnym (`gps_accuracy` powyżej 100 m). Jazda zaczyna się tam, gdzie samochód stał przy ostatnim raporcie przed ruszeniem. Raport, który przychodzi po więcej niż dziesięciu minutach ciszy (noc, restart aplikacji), zaczyna jazdę z tego miejsca tylko wtedy, gdy jest w odległości do 3 km od niego – tracker, który zgłasza się tylko w ruchu, nic nie mówi, gdy samochód stoi, a czas startu jest wtedy domysłem z dystansu; dalszy nie jest startem, następny jest z nim porównywany. Jeden wyjątek: gdy samochód PRZYBYŁ w to miejsce (jego trasa kończy się tam), a cisza trwała krócej niż godzinę, liczy się do 20 km – droga powrotna ze sklepu z trackerem, który zgłasza się co kilka minut, to JEDEN raport i jest dalej niż 3 km. Jazda kończy się, gdy przez dziesięć minut nie przyszło nic nowego albo zapłon się wyłączy (wybierz interfejs *Zapłon włączony*, `input_boolean` albo `binary_sensor`, który jest włączony, gdy samochód jedzie, a przejazd jest zakończony 90 sekund po jego wyłączeniu); jazda krótsza niż 300 m albo jeden raport są odrzucane. **Postój przecina jazdę na dwie:** gdy raporty wciąż przychodzą z jednego miejsca (w promieniu 250 m) przez kwadrans – telefon zabrany do sklepu – droga tam jest przejazdem, gdy tylko ten czas minie, stanie w miejscu nie należy do żadnego przejazdu, a droga powrotna to osobny przejazd, który zaczyna się tam, gdzie telefon był ostatnio zgłoszony, zanim samochód ruszył. Postój krótszy niż kwadrans zostaje częścią przejazdu. **Jak drobna jest trasa, zależy od tego, jak często tracker się zgłasza:** aplikacja w telefonie, która zgłasza się co minutę lub dwie, robi dobre przejazdy, integracja samochodu, która zgłasza się co dziesięć minut, nie robi żadnych. Trasa zostaje na tym serwerze. To, co aplikacja przegapi, gdy jest wyłączona, jest potem odczytywane z historii Home Assistant, a strona i dziennik mówią, co jest nie tak, gdy nic nie jest zapisywane – patrz [Jak poprawnie dostać przebieg i przejazdy](#jak-poprawnie-dostać-przebieg-i-przejazdy).
- **Opony.** Cztery interfejsy, po jednym dla każdego koła; ciśnienie jest przeliczane na bary.
- **Drzwi, okna, światła, ostrzeżenia** to listy: jeden wiersz na każde drzwi (`front_left`, `trunk` ...), z nazwą, którą wybierasz, i encją. Ostrzeżenie pokazuje swój tekst (nazwę encji albo tekst, który wpiszesz), dopóki jego encja jest włączona, i znika, gdy jest wyłączona.

### Opcje wiersza

Gdy tylko wybierzesz encję, pod nią stoi otwarte pole **Atrybut** (odczytaj ten atrybut encji zamiast jej stanu – temperaturę encji climate, kurs trackera, przebieg trackera GPS). Jego przycisk otwiera listę atrybutów, które encja ma, z tym, co każdy mówi teraz; to, co wpiszesz, zawęża ją, jak listę encji. Atrybut nie ma własnej jednostki: liczba, która jest poza tym, co wiersz przyjmuje (dystans w metrach dla przebiegu), jest oznaczana, a linia mówi, żeby wybrać *Jednostkę* albo *Współczynnik*. Rzadko potrzebne, schowane za *Opcjami*: **Jednostka**, **Współczynnik** i **Przesunięcie** (`wartość × współczynnik + przesunięcie`, stosowane na końcu), **Stany oznaczające „tak”**, **„Tak” powyżej**, **Odwróć**, a dla ostrzeżenia **Wyświetlany tekst**.

### Wallbox

Grupa **Wallbox** przynosi to, co wallbox wie poza swoją mocą. Wszystko w niej jest opcjonalne – powiąż to, co ma twój Home Assistant:

| Interfejs | Encja ... | Do czego służy |
|---|---|---|
| *Stan wallboxa* | czujnik stanu albo pomocnik, który przechowuje słowo (`sensor`, `select`, `input_select`, `text`, `input_text`) | jedno słowo na to, co robi wallbox: **Brak samochodu, Podłączony, Oczekuje, Ładuje, Zakończono, Usterka** |
| *Energia tego ładowania*, *Licznik wallboxa* | `sensor`, `number`, `input_number` (Wh, kWh, MWh) | dokładna energia: zakończone ładowanie można nią zaksięgować |
| *Czas trwania tego ładowania*, *Napięcie*, *Natężenie prądu*, *Używane fazy*, *Temperatura wallboxa* | `sensor`, `number`, `input_number` | liczby karty wallboxa |
| *Ustawiony limit prądu* | `sensor`, `number`, `input_number`, `select`, `input_select` | limit na wallboxie (6, 10, 16 A ...) |
| *Tryb*, *Usterka* | `sensor`, `select`, `input_select`, `text`, `input_text`; usterka także `binary_sensor`, `switch`, `input_boolean` | tryb własnym słowem wallboxa; co jest nie tak (tekst – `none` oznacza nic – albo tak / nie klasy *problem*) |

**Słowa.** Zwykłe słowa popularnych wallboxów są rozumiane bez żadnej konfiguracji: OCPP (`Available`, `Preparing`, `Charging`, `SuspendedEV`, `SuspendedEVSE`, `Finishing`, `Faulted`), go-e (`Idle`, `Charging`, `WaitCar`, `Complete`, `Error`), Easee (`disconnected`, `awaiting_start`, `charging`, `completed`, `error`), stany od A do F normy IEC 61851 i zwykłe słowa (`plugged in`, `paused`, `charge complete`, `fault` ...), kilka z nich po niemiecku. Wielkie i małe litery, spacje, myślniki i kropki nie mają znaczenia. Słowo, które nie jest znane, jest pokazywane przy wierszu (*„Zapfen” nie jest znanym słowem wallboxa – nazwij je w opcjach*); w **Opcjach** nazywasz słowa TWOJEGO wallboxa dla każdego stanu, rozdzielone przecinkami – mają pierwszeństwo, nawet przed zwykłym słowem.

**Jedno słowo, trzy interfejsy.** *Stan wallboxa* robi też *Ładowanie* i *Podłączony* samochodu (usterka nic nie mówi o kablu) – chyba że powiążesz te dwa z własnymi encjami. Wtyczka zajmuje wtedy oba interfejsy dla samochodu, jak każdy interfejs, który wypełnia.

Pomocnicy i szablony to encje jak każde inne: `input_select` dla trybu, `input_number` dla limitu, czujnik szablonowy albo `utility_meter` dla energii. Car Assistant czyta to, co Home Assistant mówi, że jest stanem (albo atrybutem, który wybierzesz); sam niczego nie oblicza. Czujnik, który jest *unavailable* albo *unknown*, zostawia ostatnią wartość na miejscu.

### Sterowanie wallboxem

Karta wallboxa może też coś **zrobić** – gdy osoba naciśnie na niej przycisk, nigdy sama z siebie. Służą do tego ostatnie cztery wiersze grupy; powiąż to, co ma twój Home Assistant, a karta oferuje dokładnie to, co potrafi:

| Interfejs | Encja ... | Karta oferuje |
|---|---|---|
| *Ładowanie dozwolone (przełącznik)* | `switch`, `input_boolean` | **Wstrzymaj** i **Wznów**: przełącznik jest wyłączany albo włączany |
| *Rozpocznij ładowanie (przycisk)* | `button`, `input_button`, `script`, `switch`, `input_boolean` | **Ładuj teraz**, gdy samochód jest podłączony i czeka |
| *Wstrzymaj ładowanie (przycisk)* | to samo | **Wstrzymaj**, gdy ładuje (bez niego używany jest przełącznik powyżej) |
| *Potwierdź usterkę (przycisk)* | `button`, `input_button`, `script` | **Potwierdź usterkę**, gdy wallbox ją zgłasza |

**Limit prądu** i **tryb** nie potrzebują własnego wiersza: gdy *Ustawiony limit prądu* to `number`, `input_number`, `select` albo `input_select`, karta pokazuje **− 16 A +** i zmienia go o jeden krok (`min`, `max` i `step` encji albo następna z jej opcji); gdy *Tryb* to `select` albo `input_select`, karta pokazuje listę jego opcji.

- **Stała tabela, bez dowolnego wyboru.** Żądanie nigdy nie nazywa encji ani usługi: mówi *pause*, *limit* albo *mode*, z liczbą albo słowem. Car Assistant bierze encję z wierszy, które powiązałeś dla **tego samochodu**, a usługę ze stałej tabeli (`switch.turn_on` / `turn_off`, `button.press`, `input_button.press`, `script.turn_on`, `number.set_value`, `select.select_option`); wartość, której encja nie przyjmuje – limit poza `min` i `max`, tryb, którego nie ma wśród jej opcji – jest odrzucana.
- **Tylko dla administratorów,** jak wszystko, co coś zmienia.
- **Każde polecenie zostawia linię** w dzienniku wtyczki (usługa, encja, wartość), a samochód przyjmuje najwyżej 12 poleceń na minutę.
- **Nie jest pokazywane, gdy nie może działać.** Gdy Home Assistant jest nieosiągalny albo encji nie ma, karta nie oferuje dla niej przycisku.

## Przypadki szczególne: niech myśli Home Assistant

Każdy samochód, wallbox i integracja są trochę inne. Opcje wiersza obejmują to, co pojedyncza encja może powiedzieć inaczej (jednostka, współczynnik, atrybut, słowa „tak”); wszystko, co potrzebuje **logiki**, najlepiej zrobić tam, gdzie należy, w samym Home Assistant: czujnik szablonowy albo pomocnik to jedna encja więcej, a wtyczka czyta ją jak każdą inną. Pięć przepisów, które wracają raz po raz:

- **Zbiornik w litrach, interfejs chce procentu.** Szablon niepotrzebny: wybierz *Bez zmian* dla *Jednostki* wiersza i wpisz **Współczynnik** `100 ÷ pojemność zbiornika` (`1.818` dla zbiornika 55 l). To samo działa dla baterii w kWh (`100 ÷ pojemność`).
- **Jeden wallbox, dwa samochody.** Pomocnik (*Ustawienia → Urządzenia i usługi → Pomocnicy → Lista rozwijana*, nazwany `input_select.wallbox_car`) mówi, który samochód jest podłączony; każdy samochód dostaje własną parę encji szablonowych, a wtyczka tego samochodu czyta je zamiast samego wallboxa:

  ```yaml
  template:
    - binary_sensor:
        - name: "Car A charging"
          device_class: battery_charging
          state: "{{ is_state('sensor.wallbox_status', 'charging') and is_state('input_select.wallbox_car', 'Car A') }}"
        - name: "Car A plugged in"
          device_class: plug
          state: "{{ states('sensor.wallbox_status') in ['preparing', 'charging', 'suspended_ev'] and is_state('input_select.wallbox_car', 'Car A') }}"
  ```

- **Dwa źródła dla jednej wartości** (integracja producenta samochodu śpi, tracker nigdy): jeden czujnik szablonowy bierze pierwsze, które jest.

  ```yaml
  template:
    - sensor:
        - name: "Car range best"
          device_class: distance
          unit_of_measurement: "km"
          state: >
            {% set a = states('sensor.car_range') %}
            {{ a if a not in ['unknown', 'unavailable'] else states('sensor.car_range_estimate') }}
  ```

- **Liczba z jednostką w tekście** (`"12.5 km"`): wtyczka chce liczby, więc szablon odcina jednostkę: `{{ states('sensor.trip_text').split(' ')[0] | float(0) }}`.
- **Wszystko jest atrybutem JEDNEJ encji trackera** (Traccar i inne trackery GPS: przebieg, zapłon, napięcie akumulatora to atrybuty jednego `device_tracker`, nie osobne encje). Czujnik szablonowy niepotrzebny: dla każdego wiersza wybierz **tę samą encję** i wybierz atrybut w polu *Atrybut* (pole pojawia się, gdy tylko encja jest wybrana, a jego lista pokazuje nazwy, które encja ma). Atrybut nie ma własnej jednostki, więc *Jednostka* wiersza to jedyny sposób, żeby ją podać; bez niej liczba jest brana taka, jaka przychodzi (jako kilometry dla przebiegu – dystans w metrach byłby wtedy znacznie za duży, a wtyczka go odrzuca). Nazwy zależą od integracji (pokazuje je lista pola; pokazuje je też *Narzędzia deweloperskie → Stany*) – poniższe są tylko przykładami:
    - **Przebieg:** encja `device_tracker.my_car`, atrybut `totalDistance` (Traccar liczy w **metrach**) – wybierz *m* dla *Jednostki* wiersza, wtyczka zamieni to na kilometry. Albo zostaw jednostkę i wpisz *Współczynnik* `0.001`.
    - **Zapłon:** ta sama encja, atrybut `ignition`; `true` / `false` i `on` / `off` są rozumiane tak, jak są, każde inne słowo (na przykład `engine on`) trafia do *Stany oznaczające „tak”*.
    - **Pozycja i przejazdy:** wybierz sam tracker dla wiersza *Pozycja* (czyta `latitude` i `longitude`); atrybuty niczego tam nie potrzebują. Patrz [Przejazdy](#przejazdy).

Wtyczka czyta tylko to, co Home Assistant mówi, że jest wartością; sama nigdy nie wylicza szablonów, więc szablon nigdy nie może uruchomić niczego wewnątrz Car Assistant.

## Jak poprawnie dostać przebieg i przejazdy

Dwa pytania, które padają najczęściej: *dlaczego mój przebieg nie dociera?* i *dlaczego moje jazdy nie są zapisywane?* Oba sprowadzają się do tego samego: **która encja ma co powiedzieć i jak często.** Wszystko poniżej było sprawdzone z prawdziwym Home Assistant (2026.11) z prawdziwymi pomocnikami; testy, które to robią, to `tests/test_real_ha.py` (patrz [Contributing](https://github.com/Matze89x/ha-car-assistant/blob/main/CONTRIBUTING.md)).

### Przebieg

**Jedna encja, która przechowuje całkowity dystans samochodu jako liczbę.** Może to być

- **czujnik** integracji samochodu – najlepiej z klasą urządzenia *distance* i klasą stanu *total_increasing* (sposób Home Assistant na powiedzenie „to tylko rośnie”; nie ma klasy urządzenia o nazwie przebieg). Lista encji stawia takie czujniki na pierwszym miejscu, a licznik dzienny albo „dystans do następnego serwisu” po nich;
- **pomocnik** (*Ustawienia → Urządzenia i usługi → Pomocnicy → Liczba*), który sam aktualizujesz albo który wypełnia automatyzacja – ustaw **maksimum** wysoko (`1000000`; Home Assistant robi je 100, dopóki nie ustawisz inaczej, i odrzuca każdą wyższą wartość) i jednostkę na `km` (albo `mi`);
- **czujnik szablonowy**, który bierze liczbę z atrybutu albo wycina ją z tekstu;
- **pomocnik tekstowy** (`input_text`) też działa, a separator tysięcy wpisany przez kogoś (`86.010`, `86,010`, `86 010`) jest odczytywany jako 86 010 – tylko tutaj: encja liczbowa nigdy tak tego nie mówi. Pomocnik liczbowy jest czystszy.

Jednostką może być `km`, `mi` albo `m`; liczba bez jednostki liczy się jako kilometry. Car Assistant zachowuje pełne kilometry.

![Wiersz przebiegu wtyczki Home Assistant: encja i to, co dostarcza w tej chwili](screenshots/en/ha-odometer.png)

**Jak to idzie.** Wybierasz encję i zapisujesz → wtyczka czyta ją od razu → każda zmiana dociera w około sekundę (połączenie na żywo) → liczba jest **przyjmowana tylko wtedy, gdy jest wyższa** niż wszystko, co zna Car Assistant (najwyższy ze wszystkich odczytów, tankowań, serwisów i przejazdów) → pulpit pokazuje liczbę zamiast o nią pytać.

| Co widzisz | Powód | Co zrobić |
|---|---|---|
| *Teraz niedostępne* | samochód śpi albo integracja mówi `unavailable` / `unknown`: ostatnia liczba zostaje, to nie błąd | nic – dotrze, gdy samochód się obudzi |
| Liczba się nie zmienia | sama encja się nie zmienia (spójrz na *last updated* w Home Assistant, *Narzędzia deweloperskie → Stany*) | napraw to tam: Car Assistant może pokazać tylko to, co mówi Home Assistant |
| Dziennik mówi *Home Assistant zgłasza mniej niż przebieg, który Car Assistant już zna* | tankowanie, serwis albo przejazd został wpisany z **wyższą** liczbą (typowa jest jedna cyfra za dużo) | popraw ten wpis – liczba z Home Assistant liczy się przy następnym odczycie (w czasie *Sprawdzaj co najmniej co*), nic nie trzeba zmieniać w Home Assistant |
| Home Assistant odrzuca wartość, którą wpisujesz do pomocnika | maksimum pomocnika wynosi 100 | ustaw *Maksimum* na `1000000` w ustawieniach pomocnika |
| Liczba jest 1,6 razy za duża albo za mała | mile bez jednostki | nadaj pomocnikowi albo czujnikowi jednostkę `mi` albo wybierz jednostkę w *Opcjach* wiersza |
| *Zajęte przez ...* przy wierszu | inna wtyczka tego samochodu już dostarcza przebieg | jedno źródło na interfejs – patrz [Jeden interfejs, jedna wtyczka](#jeden-interfejs-jedna-wtyczka) |
| *Ta encja nie istnieje w Home Assistant* | literówka albo encja została usunięta (dziennik tego nie mówi, dopóki Home Assistant jeszcze startuje – jego pomocników jeszcze nie ma; patrzy ponownie przy następnym odczycie) | wybierz ją z listy |

### Przejazdy

**Co ma powiedzieć każda encja.**

| Interfejs | Potrzebny? | Co ma dostarczać |
|---|---|---|
| **Pozycja** (tracker albo osoba) z *Zapisuj przejazdy* | tak | `latitude` i `longitude` jako atrybuty (`device_tracker` aplikacji w telefonie albo integracji producenta samochodu, albo `person`) oraz nowy raport **co najmniej co jedną lub dwie minuty, gdy samochód jedzie**; najlepiej także `gps_accuracy` |
| **Zapłon** | nie, ale zalecany | `on`, gdy samochód jedzie, `off`, gdy stoi: `binary_sensor` (klasa urządzenia *running* albo *power*), `input_boolean`, cokolwiek, co mówi włączone / wyłączone. Kończy jazdę, gdy jest wyłączony przez **90 sekund** (krótsze wahnięcie – połączenie Bluetooth, które na chwilę się urywa, silnik układu start-stop na czerwonym świetle – się nie liczy) i niczego nie zachowuje, gdy jest wyłączony |
| Moduł **Przejazdy** | tak | włączony dla tego samochodu (*Więcej → Integracje*) – jazdy są zapisywane także wcześniej, ale nic ich nie pokazuje |

Tracker, który wie tylko, czy telefon jest w pobliżu routera (`source_type` `router` albo `bluetooth`), nie ma pozycji i nie jest do tego trackerem.

**Co aplikacja robi z każdym raportem**, w tej kolejności: fix, który tracker nazywa niedokładnym (`gps_accuracy` powyżej 100 m), jest pomijany → pierwszy raport po starcie jest tylko miejscem do porównania → raport, który przychodzi po więcej niż dziesięciu minutach od poprzedniego, zaczyna jazdę z tego miejsca tylko wtedy, gdy jest w odległości do 3 km od niego (samochód tam stał i ruszył krótko przed tym raportem; do 20 km, gdy samochód tam przybył, a cisza trwała krócej niż godzinę); dalszy sam w sobie *nie jest startem jazdy* (nic nie mówi, jak samochód się tam dostał) – ale gdy samochód przybył w miejsce, gdzie kończyła się trasa (do 20 km), a potem jedzie dalej z tego samego miejsca w ciągu godziny, droga tam staje się częścią trasy (telefon, który nic nie zgłasza na starcie i pierwszy raz zgłasza się na stacji paliw) → miejsce dalej niż 540 km/h od ostatniego jest skokiem (zły fix): trasa jest tam przerywana zamiast rysowania linii → gdy encja zapłonu jest wyłączona przez 90 sekund lub dłużej, nic nie jest zachowywane – z wyjątkiem tego, że samochód, który wyraźnie jedzie, gdy encja wciąż mówi „wyłączony”, zachowuje swój start przez sześć minut: gdy encja jednak się włączy (encja w chmurze spóźnia się o kilka minut), to był start jazdy; gdy zostaje wyłączona (telefon w autobusie), nic z tego nie jest zachowywane → punkt jest zachowywany, gdy samochód jest co najmniej 40 m od poprzedniego (miejsce, gdzie *stał*, jest pierwsze) → jazda kończy się, gdy przez dziesięć minut nie przyszło nic nowego, zapłon pozostał wyłączony przez 90 sekund albo raporty przychodzą z jednego miejsca przez kwadrans (postój) → krótsza niż 300 m albo pojedynczy raport jest odrzucana, wszystko inne to przejazd w dzienniku przejazdów z trasą, dystansem i czasami.

**Jazdy, które aplikacja przegapiła.** Aplikacja może być wyłączona (aktualizacja, restart), Home Assistant nieosiągalny albo połączenie na żywo przerwane, gdy samochód jedzie. Gdy następny raport przychodzi po więcej niż dziesięciu minutach od ostatniego, który widziała aplikacja, czyta, co **recorder** Home Assistant zachował z trackera (i z encji zapłonu) w międzyczasie – do 48 godzin wstecz – i przepuszcza to przez te same reguły; to, co już jest zapisane, nie jest zapisywane dwa razy, a dziennik mówi *nadrobiono z historii Home Assistant*. Jeśli recordera jeszcze nie można zapytać (Home Assistant właśnie wystartował), jest pytany ponownie przez dziesięć minut. Działa to dla samochodu, którego jazdy były zapisywane wcześniej (pierwsze powiązanie trackera nigdy nie importuje przeszłości) i tylko tak daleko, jak recorder trzyma encję: Home Assistant domyślnie trzyma stany przez dziesięć dni, a encja wykluczona z recordera nie ma historii. Pozycja podana jako dwa czujniki (szerokość, długość) nie ma żadnej do odczytania.

**Gdzie to idzie źle – i co mówią strona i dziennik.** Linia pod wierszem pozycji mówi, czy jazdy są zapisywane; dziennik wtyczki nazywa zwykłe kłopoty (raz, gdy to samo zdarzyło się kilka razy z rzędu):

| Co widzisz | Powód | Co zrobić |
|---|---|---|
| Linia mówi *nie są zapisywane* | opcja *Zapisuj przejazdy z tego trackera* jest wyłączona – jest, dopóki jej nie włączysz | włącz ją w *Opcjach* wiersza pozycji |
| Wiersz pozycji mówi *Brak użytecznych współrzędnych w tej encji* | aplikacja w telefonie wysyła tylko **nazwę strefy** (ustawienie *Wysyłana lokalizacja* ustawione na *Tylko nazwa strefy*), albo encja to tracker routera czy Bluetooth | niech aplikacja wysyła **dokładną** lokalizację (nazwa ustawienia różni się trochę między Androidem i iOS) – albo wybierz inny tracker |
| Linia mówi *moduł Przejazdy jest wyłączony* | moduł jest wyłączony dla tego samochodu | włącz go w *Więcej → Integracje* |
| *samochód się porusza, ale encja zapłonu mówi „wyłączony”* | encja wybrana jako zapłon nie podąża za samochodem (czujnik drzwi, ładowarka, telefon, którego nie ma w samochodzie) | wybierz właściwą – albo wyczyść wiersz |
| *tracker zgłasza się rzadziej niż co 10 min* | integracja samochodu, która odpytuje co 15 minut, albo iPhone (patrz niżej) | tracker, który zgłasza się co 1–2 minuty, gdy samochód jedzie |
| *tracker nazywa swoje pozycje niedokładnymi* | garaż albo aplikacja, która może używać tylko przybliżonej lokalizacji | pozwól aplikacji na dokładną lokalizację |
| Przejazdy wychodzą zgrubne | raporty przychodzą co 3–5 minut: każdy mieści się w regułach, ale punkty są daleko od siebie | trasa jest tak drobna jak raporty – szybszy tracker |

Linia, gdy jazdy są zapisywane, i gdy samochód się porusza, ale encja zapłonu mówi „wyłączony”:

![Wiersz trackera, gdy jazdy są zapisywane](screenshots/en/ha-trips-recording.png)

![Wiersz trackera, gdy samochód się porusza, ale encja zapłonu mówi „wyłączony”](screenshots/en/ha-trips-warning.png)

**Telefon jako tracker.** *Android:* aplikacja Companion zgłasza się w tle mniej więcej co jedną do trzech minut (co 30 sekund podczas nawigacji). Dla drobnej trasy włącz **tryb wysokiej dokładności** (*Aplikacja Companion → Zarządzaj czujnikami*) i ogranicz go do połączenia Bluetooth samochodu: zgłasza się wtedy co kilka sekund, tylko gdy jest połączony z samochodem, a poza tym nie zużywa baterii. *iPhone:* iOS zgłasza się przy *znaczącej zmianie lokalizacji* – gdy zmienia stacje bazowe, w najgorszym przypadku co kilka godzin – co jest znacznie za rzadko dla jazd. Użyj trackera producenta samochodu albo każ telefonowi podawać lokalizację, gdy samochód jedzie (ostatni przepis poniżej).

**Przepisy** (dla twojego `configuration.yaml`, albo utwórz to samo w interfejsie; nazwy encji telefonu się różnią – znajdź je w *Narzędzia deweloperskie → Stany*):

- **Pomocnik przebiegu** dla samochodu, który nic nie mówi Home Assistant (liczbę wpisujesz ty albo automatyzacja):

  ```yaml
  input_number:
    car_odometer:
      name: "Car odometer"
      min: 0
      max: 1000000
      step: 1
      mode: box
      unit_of_measurement: "km"
  ```

- **Zapłon bez szablonu** (najszybszy sposób). Wybierz czujnik **aktywności** aplikacji Companion w telefonie dla wiersza *Zapłon włączony* i nazwij słowo, które oznacza jazdę, w *Stany oznaczające „tak”* w opcjach wiersza: `in_vehicle` w telefonie z Androidem, `Automotive` w iPhonie (wielkie litery nie mają znaczenia; dokładne słowo znajdź w *Narzędzia deweloperskie → Stany* – aplikacja potrzebuje uprawnienia do rozpoznawania aktywności). Czujnik podąża za samochodem z lekkim opóźnieniem, co nie szkodzi: aplikacja i tak wierzy w *wyłączony* dopiero po 90 sekundach.

- **Zapłon z połączenia Bluetooth telefonu** (Android). Stan czujnika *połączenia Bluetooth* aplikacji to liczba; nazwy połączonych urządzeń są w jego atrybutach:

  ```yaml
  template:
    - binary_sensor:
        - name: "Car ignition"
          unique_id: car_ignition
          device_class: running
          state: "{{ 'My Car' in (state_attr('sensor.my_phone_bluetooth_connection', 'connected_paired_devices') | default([], true)) }}"
  ```

  (`My Car` to nazwa urządzenia Bluetooth samochodu.) Bez Bluetooth czujnik **aktywności** aplikacji robi prawie to samo, minutę później: `state: "{{ is_state('sensor.my_phone_activity', 'in_vehicle') }}"` w Androidzie, `'Automotive'` w iPhonie.

- **Pytaj telefon, gdzie jest, co minutę, gdy samochód jedzie** (iPhone – albo telefon z Androidem w tle; polecenie jest częścią aplikacji Companion):

  ```yaml
  automation:
    - alias: "Ask the phone where the car is while it runs"
      triggers:
        - trigger: time_pattern
          minutes: "/1"
      conditions:
        - condition: state
          entity_id: binary_sensor.car_ignition
          state: "on"
      actions:
        - action: notify.mobile_app_my_phone
          data:
            message: request_location_update
  ```

**Czego to nie obejmuje.** Żadnych przejazdów z czasu przed powiązaniem trackera; żadnej trasy z trackera, który nie zgłasza się, gdy samochód jedzie (recorder nie może zachować tego, czego nigdy nie zapisano); `person`, który przełącza się między dwoma telefonami, pokazuje skoki – wybierz zamiast niego tracker samochodu albo jednego telefonu; encja zapłonu, która jest wyłączona przez ponad 90 sekund, gdy samochód wciąż jedzie (połączenie Bluetooth, które zostaje nieobecne), kończy jazdę za każdym razem i tnie ją na kilka przejazdów – wybierz encję, która zostaje włączona tak długo, jak samochód pracuje; pozycja zaparkowanego samochodu jest tak dokładna, jak jego tracker.

**Home Assistant 2026.11.** Identyfikatory encji nie zmieniają się z nowymi zasadami nazewnictwa tego wydania – zmieniają się tylko pokazywane nazwy (nazwa, która zaczyna się od nazwy urządzenia, traci tę część, inne zyskują urządzenie jako kontekst); wybory zapisane w Car Assistant nadal działają, lista może brzmieć trochę inaczej. Trackery rodzaju skanera sieci (router, FRITZ!Box ...) są teraz domyślnie wyłączone i i tak nie mają pozycji. Atrybut `battery_level` trackera jest przestarzały; *Poziom baterii* w Car Assistant czyta, jak dawniej, czujnik z klasą urządzenia *battery*.

## Jeden interfejs, jedna wtyczka

Interfejs, który tu wybierzesz, **należy do tej wtyczki** dla tego samochodu: dopóki jest włączona, żadne inne źródło samochodu go nie wypełnia – inna wtyczka, konektor, starsze pola Home Assistant w formularzu pojazdu. Cokolwiek takie źródło wyśle, dostaje odpowiedź `ignored (taken by Home Assistant)` i nie jest zapisywane, więc wartość samochodu zawsze ma dokładnie **jedno pochodzenie**.

- Interfejs jest zajmowany, gdy zostanie **zapisany** (sam, gdy tylko wybierzesz jego encję). Jeśli inna wtyczka samochodu trzyma jeden z interfejsów, które wybrałeś, nic nie jest zapisywane, a strona to nazywa; przy wierszu stoi *Zajęte przez ...*.
- **Wyłączenie** wtyczki zwalnia wszystko, co trzyma (wraca razem z nią); wtyczki, której interfejsy trzyma inna, nie można włączyć, dopóki to nie zostanie rozstrzygnięte. Usunięcie oddaje je na stałe.
- Inne wtyczki też mogą zajmować interfejsy dla siebie (`claims` w ich `plugin.json`); strona *Interfejsy* pakietu je wymienia.

**Pół na pół jest zamierzone.** Home Assistant zajmuje tylko interfejsy, które włączysz i dla których wybierzesz encję (instalacja z czasów sprzed przełączników pokazuje *Tak* przy każdym wierszu z encją i *Nie* przy pozostałych – dla niej nic się nie zmienia); każdy inny interfejs zostaje wolny. Dzięki temu jedna część samochodu może pochodzić z wtyczki (na przykład z wtyczki w gnieździe auta), a reszta z aplikacji Home Assistant: wybierz we wtyczce tylko to, co wypełnia, a tutaj tylko resztę. Interfejs trzymany przez wtyczkę jest tu zablokowany (*Zajęte przez ...*); aby oddać go Home Assistant, najpierw odznacz go w tej wtyczce (jej menu interfejsów, patrz [plugins.pl.md](plugins.pl.md)), a potem wybierz tutaj encję - i na odwrót: wyczyść tutaj encję, a wtyczka będzie mogła go zająć.

Reguła nigdy nie dotyka innych samochodów i nigdy nie wymusza niczego na wtyczce, która o to nie prosi: wtyczka, która wysyła pole, którego nikt nie zajął, jest po prostu jednym ze źródeł, a wygrywa nowszy pomiar.

## Kilka samochodów, jeden wallbox

Zainstaluj wtyczkę w każdym samochodzie i wybierz, co ten samochód dostaje: wallbox, który ładuje rodzinny samochód, jako *Ładowanie*, *Podłączony* i *Moc ładowania* tego samochodu, własną integrację producenta samochodu dla przebiegu i opon. Inny samochód zachowuje własne encje. Wallbox, który już jest w Home Assistant, nie potrzebuje niczego więcej.

## Kopia zapasowa

Wybory należą do samochodu: są w [kopii zapasowej samochodu](backup.pl.md) (i w kopii całego systemu). Po przywróceniu wtyczka jest wyłączona, jak każda przywrócona wtyczka; jej włączenie ponownie zajmuje jej interfejsy. Plik, który nie został zrobiony przez Car Assistant, jest sprawdzany wiersz po wierszu – encja albo opcja, które nie są prawidłowe, są pomijane.

## Dla autorów pakietów

Pakiet, który to oferuje, to `plugin.json` bez usługi i bez konektora, z kluczem `bridge`:

```json
{ "id": "home-assistant", "kind": "plugin", "name": "Home Assistant", "version": "1.0.0",
  "bridge": { "type": "home_assistant" },
  "settings": [ { "key": "every", "type": "select", "label": "Look at least every", "default": "30",
                  "options": [ { "value": "10", "label": "10 s" }, { "value": "30", "label": "30 s" }, { "value": "300", "label": "5 min" } ] } ] }
```

| Klucz | Znaczenie |
|---|---|
| `type` | `home_assistant` (jedyny jak dotąd) |
| `slots` | opcjonalnie: oferowane są tylko te interfejsy, według klucza – na przykład `["charging", "plugged", "charge_power_kw"]` dla pakietu *wallbox* |
| `groups` | opcjonalnie: tylko te grupy (`vehicle`, `fuel`, `battery`, `wallbox`, `access`, `position`, `tyres`, `climate`, `service`); `slots` wygrywa, gdy podano oba |
| `every` | opcjonalnie: domyślna wartość *Sprawdzaj co najmniej co*, od 10 do 3600 sekund (domyślnie 30) |
| ustawienie `every` | opcjonalnie: gdy pakiet deklaruje ustawienie z kluczem `every`, strona je pokazuje i liczy się wybór osoby |

Pakiet **nigdy nie nazywa encji** i nigdy nie widzi tokenu Home Assistant: administrator wybiera encje, aplikacja je czyta. Pakiet z `bridge` nie ma tokenu (nikt nie wywołuje API wtyczek; robi to aplikacja). `bridge` oraz `service` albo `connector` wzajemnie się wykluczają. Sprawdź go przez `python tools/check_plugin.py <folder>`.

Każda inna wtyczka może zająć interfejsy dla siebie przez `"claims": ["fuel_level_pct", "range_km"]` (pola [API wtyczek](api.pl.md); nie `measured_at`; nie dla pakietu z `bridge`, który zajmuje to, co wybrano). Wtyczka, której interfejsy trzyma inna, jest zainstalowana, ale zostaje wyłączona, dopóki to nie zostanie rozstrzygnięte.

## Ograniczenia

- Wtyczka **czyta** – i wysyła tylko to, co osoba naciśnie na karcie wallboxa (patrz *Sterowanie wallboxem*). Polecenia do samego samochodu (zamek, klimatyzacja) przez usługi Home Assistant to późniejszy krok.
- Potrzebuje dodatku Home Assistant; w ustawieniu deweloperskim Car Assistant odpowiada *Home Assistant jest nieosiągalny* i nic nie jest czytane.
- Wartość samochodu może pochodzić z encji tylko jednego Home Assistant.

## Obserwowanie

Strona **Dzienniki** wtyczki (włącz dziennik na dzień) mówi, co czyta i co jest nie tak – raz dla każdego kłopotu, nie przy każdej próbie: *jednostka „l” nie pasuje*, *encja nie istnieje*, *Home Assistant jest nieosiągalny; próbuję ponownie*, *Home Assistant jest znowu osiągalny*, *Home Assistant zgłasza mniej niż przebieg, który Car Assistant już zna*, a dla przejazdów *samochód się porusza, ale encja zapłonu mówi „wyłączony”*, *tracker zgłasza się rzadziej niż co 10 min*, *nadrobiono z historii Home Assistant*. Strona jej ustawień pokazuje na żywo, czy połączenie trwa i co dostarcza każda encja. Te same linie są w dzienniku dodatku w Home Assistant (patrz [dzienniki](logs.pl.md)).
